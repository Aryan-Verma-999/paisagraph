import hashlib
import os, json, time, secrets, base64, io, re
from datetime import timedelta
from fastapi import FastAPI,HTTPException,UploadFile
from fastapi.responses import Response
from sarvamai import SarvamAI
from livekit import api
from engine import Request, Action, choose, run
from documents import extract, mock, pdf, synthetic_case
from typing import Literal
from engine import resolve,portfolio
from ledger import ORDERS, STATEMENT, rows, reconcile
from speech import spoken
import logging
from functools import lru_cache

def log_error(stage, exc):
    status=getattr(exc,"status_code",None)
    headers=getattr(exc,"headers",None) or {}
    rid=headers.get("x-request-id","")
    if not re.fullmatch(r"[a-fA-F0-9-]{16,64}",str(rid)) or rid==key:
        rid="-"
    logging.getLogger("paisagraph").error("Sarvam stage=%s error=%s status=%s request_id=%s",
        stage,type(exc).__name__,status if isinstance(status,int) else "-",rid)

@lru_cache(maxsize=16)
def synthesize(text):
    return client().text_to_speech.convert(text=spoken(text),language_code="hi-IN",
        speaker="aparna_hi_customer",model="bulbul:v4-flash",request_options={"max_retries":0}).audios[0]


app=FastAPI(docs_url=None,redoc_url=None)
key=os.getenv("SARVAM_API_KEY")
lk=bool(key and all(os.getenv(k) for k in ("LIVEKIT_URL","LIVEKIT_API_KEY","LIVEKIT_API_SECRET")))
uploads={}
def client():
    if not key:raise HTTPException(503,"Set SARVAM_API_KEY on the server.")
    return SarvamAI(api_subscription_key=key)

@app.get("/api/config")
def config():return dict(voice=bool(key),realtime=lk)

@app.post("/api/token")
def token(req:Request):
    if not lk:raise HTTPException(503,"LiveKit is not configured.")
    room=secrets.token_hex(16)
    jwt=(api.AccessToken().with_metadata(req.model_dump_json(exclude={"text"})).with_identity("listener-"+room).with_ttl(timedelta(minutes=10))
         .with_grants(api.VideoGrants(room_join=True,room=room)).to_jwt())
    return dict(url=os.environ['LIVEKIT_URL'],token=jwt)

def route(req):
    if not key:return choose(req.text)
    if req.offer and re.fullmatch(r"(yes|haan|ha|हाँ|हां|sure|ok)[.!। ]*",req.text.strip(),re.I):
        return Action(tool="prepare_recovery_draft")
    result=client().chat.completions_v2(model="sarvam-105b-conversations",stream=False,request_options={"max_retries":0},max_tokens=80,messages=[
      {"role":"system","content":'Choose exactly one tool for this Hindi/Hinglish financial query. Return ONLY JSON {"tool":"name"}. Unknown requests, sending or unrelated topics: clarify. Never supply amounts or arguments. Ask why a refund is missing: investigate_refund. How much: explain_outstanding_amount. Proof: get_evidence_chain. Tools: '+str(Action.model_json_schema()['properties']['tool']['enum'])},
      {"role":"user","content":f"Active case {req.case}. Question: {req.text}"}])
    return Action.model_validate_json(result.choices[0].message.content)

@app.post("/api/turn")
def turn(req:Request):
    start=time.monotonic()
    try:
        selected=resolve(req)
        if selected!=req.case:
            req=req.model_copy(update=dict(case=selected,offer=False,document=""))
        if selected=="unresolved":
            return dict(**run(req,Action(tool="clarify")),ms=0,model=False)
        graph=uploads.get(req.document,(None,))[0]
        if req.case=="upload" and graph is None:raise HTTPException(404,"Document session expired.")
        before=time.perf_counter()
        action=route(req)
        routed=time.perf_counter()
        used_model=bool(key and not (req.offer and re.fullmatch(r"(yes|haan|ha|हाँ|हां|sure|ok)[.!। ]*",req.text.strip(),re.I)))
        if req.offer and re.fullmatch(r"(yes|haan|ha|हाँ|हां|sure|ok)[.!। ]*",req.text.strip(),re.I):
            action=Action(tool="prepare_recovery_draft")
        result=run(req,action,graph)
        return dict(**result,ms=round((time.monotonic()-start)*1000),model=used_model,route_ms=round((routed-before)*1000),graph_ms=round((time.perf_counter()-routed)*1000,3))
    except HTTPException:raise
    except Exception as exc:
        log_error("route",exc)
        raise HTTPException(502,"Tool selection or evidence validation failed. Please rephrase.")

# Local synthetic verification only. Retain one transcript, never the recording.
_clip_cache = {}

@app.post("/api/transcribe")
def transcribe(file:UploadFile):
    c=client()
    data=file.file.read(4000001)
    if len(data)>4000000:raise HTTPException(413,"Record a shorter question.")
    if not data:raise HTTPException(422,"Empty recording.")
    digest=hashlib.sha256(data).digest()
    if digest in _clip_cache:
        return dict(text=_clip_cache[digest],origin="cached")
    try:
        t=c.speech_to_text.transcribe(file=(file.filename,data,file.content_type),model="saaras:v4",mode="codemix",language_code="unknown",request_options={"max_retries":0}).transcript
        if not t or not t.strip():raise HTTPException(422,"No speech detected. Try again.")
        _clip_cache.clear()
        _clip_cache[digest]=t
        return dict(text=t,origin="live")
    except HTTPException:raise
    except Exception as exc:
        log_error("stt",exc)
        raise HTTPException(502,"Speech service failed. Try text input.")

@app.post("/api/voice")
def voice(file:UploadFile,case:str,offer:bool=False,document:str="",choice:Literal["PG-1045","PG-1046"]|None=None):
    start=time.perf_counter()
    clip=transcribe(file)
    stt_ms=round((time.perf_counter()-start)*1000)
    t=clip["text"]
    result=turn(Request(text=t,case=case,offer=offer,document=document,choice=choice))
    try:
        before=synthesize.cache_info().hits
        start=time.perf_counter()
        audio=synthesize(result["answer"])
        result.update(stt_ms=stt_ms,tts_ms=round((time.perf_counter()-start)*1000),
                      synthesis="cached" if synthesize.cache_info().hits>before else "live")
    except Exception as exc:
        log_error("tts",exc)
        return dict(**result,transcription=clip["origin"],audio=None,text=t)
    return dict(**result,transcription=clip["origin"],audio=audio,text=t)

@app.post("/api/documents")
def ingest(mode:Literal["mock","cached"],statement:bool=True):
    load=mock if mode=="mock" else extract
    try:
        graph=synthetic_case(load,statement)
    except FileNotFoundError:
        raise HTTPException(404,"Live Document AI results are not cached yet.")
    except (ValueError,KeyError,TypeError,AttributeError):
        raise HTTPException(422,"Check the source fields and confidence. Balance withheld.")
    token=secrets.token_hex(24)
    if len(uploads)>=10:uploads.pop(next(iter(uploads)))
    uploads[token]=(graph,statement)
    result=run(Request(case="upload",text="refund"),Action(tool="investigate_refund"),graph)
    return dict(**result,document=token,origin=mode)

@app.get("/api/source/{token}/{role}")
def source(token:str,role:Literal["promise","statement"]):
    if token not in uploads or (role=="statement" and not uploads[token][1]):
        raise HTTPException(404)
    return Response(pdf(role),media_type="application/pdf",headers={"Cache-Control":"no-store"})


@app.get("/api/ledger/statement")
def statement_csv():
    return Response(STATEMENT.read_bytes(),media_type="text/csv",
                    headers={"Content-Disposition":"attachment; filename=credits.csv"})


@app.post("/api/ledger")
def ledger_view(case:str="PG-1044",choice:Literal["PG-1045","PG-1046"]|None=None,
                file:UploadFile|None=None):
    if case not in ORDERS:
        raise HTTPException(422,"Unknown synthetic case")
    entries=rows()
    if file is not None:
        if file.file.read(4097)!=STATEMENT.read_bytes():
            raise HTTPException(422,"Only the supplied synthetic credits.csv is accepted.")
        entries.extend(rows())
    ledger=reconcile(entries,choice)
    result=run(Request(case=case,text="refund",choice=choice),Action(tool="investigate_refund"),ledger=ledger)
    result["summary"]=portfolio(ledger)
    return result


@app.get("/api/fixtures/{role}")
def fixture_pdf(role:Literal["promise","statement"]):
    return Response(pdf(role),media_type="application/pdf")
