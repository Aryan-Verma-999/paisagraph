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
    assert x["due"]==99900 and x["nodes"][1]["amount"]==249900
    assert all(n["source"] for n in x["nodes"])

def test_abstain():
    x=run(Request(text="draft",case="PG-1043"),choose("draft"))
    assert x["due"] is None and not x["draft"] and "₹" not in x["answer"]

def test_invalid():
    with pytest.raises(ValidationError):Action(tool="send")
    with pytest.raises(ValidationError):Action(tool="investigate_refund",amount=0)

def test_provenance():
    g=build({"result":{"promise_inr":"2499.00"},"annotations":{"promise_inr":{"confidence":.98,"sources":[{"page_num":2}]}}})
    assert g.nodes["promise"]["annotation"]["sources"][0]["page_num"]==2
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
            assert words==[events[-1]["answer"]]
        assert events[0]["due"]==99900
        assert events[1]["draft"]
        assert events[-1]["case"]=="PG-1043" and not events[-1]["draft"]
    asyncio.run(check())
