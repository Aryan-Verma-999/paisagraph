import pytest
from engine import choose,run,Request,Action
from documents import build
from pydantic import ValidationError

@pytest.mark.parametrize("text,expected",[
("Mera refund abhi tak kyun nahi aaya?", "investigate_refund"),
("कितने बाकी हैं?", "explain_outstanding_amount"),
("Show proof", "get_evidence_chain"),
("Follow up draft", "prepare_recovery_draft"),
("list all open", "list_open_obligations"),
("send message", "clarify"),
("दूसरा केस", "investigate_refund"),
("कितना मिला", "explain_outstanding_amount"),
("सबूत दिखाओ", "get_evidence_chain"),
("ड्राफ्ट बनाओ", "prepare_recovery_draft")])
def test_route(text,expected):
    assert choose(text).tool==expected

def test_balance():
    x=run(Request(text="kitna"),choose("kitna"))
    assert x["due"]==99900 and x["nodes"][0]["amount"]==249900
    assert [n["label"] for n in x["nodes"]]==["Refund promise PDF","Bank statement"]
    assert all(n["source"] for n in x["nodes"])

def test_abstain():
    x=run(Request(text="draft",case="PG-1043"),choose("draft"))
    assert x["due"] is None and not x["draft"] and "₹" not in x["answer"]

def test_invalid():
    with pytest.raises(ValidationError):Action(tool="send")
    with pytest.raises(ValidationError):Action(tool="investigate_refund",amount=0)

def test_provenance():
    from documents import mock
    g=build(mock("promise"))
    assert g.nodes["promise"]["annotation"]["sources"][0]["page_num"]==1
    assert run(Request(case="upload",text="draft"),choose("draft"),g)["due"] is None

def test_worker_tool_sequence(monkeypatch):
    import asyncio,json,httpx,agent,server
    from types import SimpleNamespace
    from livekit.agents import llm
    monkeypatch.setenv("SARVAM_API_KEY","offline-test")
    monkeypatch.setattr(server,"key",None)
    cli=httpx.AsyncClient
    monkeypatch.setattr(agent.httpx,"AsyncClient",lambda **kw:cli(transport=httpx.ASGITransport(app=server.app)))
    events=[]
    async def publish(data,**kw):events.append(json.loads(data))
    async def check():
        room=SimpleNamespace(local_participant=SimpleNamespace(publish_data=publish))
        a=agent.Investigator(room,{"case":"PG-1042"})
        ctx=llm.ChatContext()
        for q in ["Mera refund kyun nahi aaya?","haan","case 1043","draft"]:
            ctx.add_message(role="user",content=q)
            words=[w async for w in a.llm_node(ctx,[],None)]
            assert words==[agent.spoken(events[-1]["answer"])]
        assert events[0]["due"]==99900
        assert events[1]["draft"]
        assert events[-1]["case"]=="PG-1043" and not events[-1]["draft"]
    asyncio.run(check())

@pytest.mark.parametrize("text",["case १०४३","case one zero four three","case ten forty three","केस एक हज़ार तैंतालीस","केस एक शून्य चार तीन"])
def test_spoken(text):
    assert run(Request(text=text),Action(tool="investigate_refund"))["case"]=="PG-1043"

@pytest.mark.parametrize("text",["case 8888","case 1042 or 1043","case unclear"])
def test_unknown(text):
    import server
    for q in [text,"haan","draft"]:
        x=server.turn(Request(text=q,case="PG-1042" if q==text else "unresolved",offer=True))
        assert x["case"]=="unresolved" and not x["nodes"] and x["due"] is x["draft"] is None

def test_list():
    x=run(Request(text="list all open",case="PG-1043"),choose("list all open"))
    assert x["case"]=="PG-1043" and x["due"] is None and "₹999" in x["answer"] and x["summary"]["total"]==149900

def test_currency():
    from speech import spoken
    assert spoken("₹999.50")=="नौ सौ निन्यानवे रुपये और पचास पैसे"

@pytest.mark.parametrize("status",[401,429,0,None])
def test_ptt(monkeypatch,caplog,status):
    import server,io
    from types import SimpleNamespace as Obj
    from unittest.mock import Mock
    c=Mock()
    monkeypatch.setattr(server,"key","private-secret")
    monkeypatch.setattr(server,"client",lambda:c)
    server.synthesize.cache_clear()
    c.speech_to_text.transcribe.return_value.transcript="refund"
    msg=Obj(content='{"tool":"investigate_refund"}' if status is None else "private-secret")
    c.chat.completions_v2.return_value.choices=[Obj(message=msg)]
    if status:
        err=RuntimeError("private-secret")
        err.status_code=status
        c.chat.completions_v2.side_effect=err
    c.text_to_speech.convert.return_value.audios=["mock"]
    def call():
        return server.voice(Obj(file=io.BytesIO(b"clip"),filename="clip.wav",content_type="audio/wav"),"PG-1042")
    if status is None:
        first=call()
        assert first["model"] and first["route_ms"]>=0 and first["graph_ms"]>=0
        assert first["synthesis"]=="live" and first["tts_ms"]>=0
        repeat=call()
        assert repeat["synthesis"]=="cached"
        assert first["audio"]=="mock" and repeat["due"]==99900
        assert "निन्यानवे" in c.text_to_speech.convert.call_args.kwargs["text"]
        assert c.text_to_speech.convert.call_count==1
    else:
        with pytest.raises(server.HTTPException):call()
        assert "stage=route" in caplog.text and "private-secret" not in caplog.text
        assert c.chat.completions_v2.call_count==1
    server.synthesize.cache_clear()


def test_saaras_only(monkeypatch):
    import server
    from fastapi.testclient import TestClient
    from unittest.mock import Mock
    provider=Mock()
    monkeypatch.setattr(server,"client",lambda:provider)
    monkeypatch.setattr(server,"_clip_cache",{})
    stt=provider.speech_to_text.transcribe
    stt.return_value.transcript="Mera refund?"
    with TestClient(server.app) as api:
        def record(data):
            return api.post("/api/transcribe",files={"file":("voice.webm",data,"audio/webm")})
        assert record(b"").status_code==422
        assert record(b"synthetic").json()=={"text":"Mera refund?","origin":"live"}
        assert record(b"synthetic").json()["origin"]=="cached"
        assert stt.call_count==1 and stt.call_args.kwargs["request_options"]=={"max_retries":0}
        stt.return_value.transcript=" "
        assert record(b"silence").status_code==422
        provider.chat.completions_v2.assert_not_called()
        provider.text_to_speech.convert.assert_not_called()


@pytest.mark.parametrize("text,expected",[
    ("Case 1043.","PG-1043"),
    ("Case 8888.","unresolved"),
    ("Case. Ek shunya. Chatin.","unresolved"),
    ("Case number, E K, 0, char, Teen.","unresolved"),
    ("Case, E K, Shunya, Char, Teen.","unresolved"),
])
def test_saaras_case_replay(text,expected):
    """Offline replay of Dec 25 synthetic speech transcripts."""
    result=run(Request(text=text),choose(text))
    assert result["case"]==expected
    assert result["due"] is None and not result["nodes"] and not result["draft"]
    if expected=="unresolved":
        assert result["tool"]=="clarify"


def test_single_turn_guard(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from unittest.mock import Mock
    import single_turn, wave, io
    fake=Mock(return_value={"audio":"YWJj","due":99900})
    monkeypatch.setattr(single_turn,"voice",fake)
    monkeypatch.setattr(single_turn,"folder",tmp_path)
    clip=io.BytesIO()
    with wave.open(clip,"wb") as wav:
        wav.setparams((1,2,16000,0,"NONE",""))
        wav.writeframes(bytes(32000))
    url="http://127.0.0.1:8766"
    files={"file":("voice.wav",clip.getvalue(),"audio/wav")}
    with TestClient(single_turn.app,base_url=url) as client:
        assert client.post("/api/voice",files=files).status_code==403
        client.headers["origin"]=url
        assert client.post("/api/voice",files=files).status_code==200
        assert client.post("/api/voice",files=files).status_code==409
        assert fake.call_count==1 and (tmp_path/"reply.wav").read_bytes()==b"abc"
