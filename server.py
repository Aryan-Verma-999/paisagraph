import os, json, time, secrets, base64, io, re
from datetime import timedelta
from fastapi import FastAPI,HTTPException,UploadFile
from fastapi.responses import Response
from sarvamai import SarvamAI
from livekit import api
from engine import Request, Action, choose, run
from documents import extract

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
    result=client().chat.completions_v2(model="sarvam-105b-conversations",stream=False,max_tokens=80,messages=[
      {"role":"system","content":'Choose exactly one tool for this Hindi/Hinglish financial query. Return ONLY JSON {"tool":"name"}. Unknown requests, sending or unrelated topics: clarify. Never supply amounts or arguments. Ask why a refund is missing: investigate_refund. How much: explain_outstanding_amount. Proof: get_evidence_chain. Tools: '+str(Action.model_json_schema()['properties']['tool']['enum'])},
      {"role":"user","content":f"Active case {req.case}. Question: {req.text}"}])
    return Action.model_validate_json(result.choices[0].message.content)

@app.post("/api/turn")
def turn(req:Request):
    start=time.monotonic()
    try:
        graph=uploads.get(req.document,(None,))[0]
        if req.case=="upload" and graph is None:raise HTTPException(404,"Document session expired.")
        action=route(req)
        if req.offer and re.fullmatch(r"(yes|haan|ha|हाँ|हां|sure|ok)[.!। ]*",req.text.strip(),re.I):
            action=Action(tool="prepare_recovery_draft")
        result=run(req,action,graph)
        return dict(**result,ms=round((time.monotonic()-start)*1000),model=bool(key))
    except HTTPException:raise
    except Exception:raise HTTPException(502,"Tool selection or evidence validation failed. Please rephrase.")

@app.post("/api/voice")
def voice(file:UploadFile,case:str,offer:bool=False,document:str=""):
    c=client()
    data=file.file.read(4000001)
    if len(data)>4000000:raise HTTPException(413,"Record a shorter question.")
    try:
        t=c.speech_to_text.transcribe(file=(file.filename,data,file.content_type),model="saaras:v4",mode="codemix",language_code="unknown").transcript
        if not t:raise HTTPException(422,"No speech detected. Try again.")
        result=turn(Request(text=t,case=case,offer=offer,document=document))
        audio=c.text_to_speech.convert(text=result["answer"],language_code="hi-IN",speaker="aparna_hi_customer",model="bulbul:v4-flash").audios[0]
        return dict(**result,audio=audio,text=t)
    except HTTPException:raise
    except Exception:raise HTTPException(502,"Speech service failed. Try text input.")

@app.post("/api/documents")
def ingest(file:UploadFile):
    c=client()
    data=file.file.read(8000001)
    if len(data)>8000000 or not data.startswith(b"%PDF"):raise HTTPException(400,"Choose a PDF up to 8 MB.")
    try:g=extract(c,data)
    except Exception:raise HTTPException(422,"Could not verify this PDF. Check the promise, account, reference and statement coverage.")
    token=secrets.token_hex(24)
    if len(uploads)>=10:uploads.pop(next(iter(uploads)))
    uploads[token]=(g,data)
    return dict(document=token)

@app.get("/api/source/{token}")
def source(token:str):
    if token not in uploads:raise HTTPException(404)
    return Response(uploads[token][1],media_type="application/pdf",headers={"Cache-Control":"no-store"})
