import pytest
from fastapi.testclient import TestClient

from engine import Request, choose, run, portfolio
from ledger import reconcile, rows
from server import app


def test_split_and_total():
    graph = reconcile(rows())
    split = graph.nodes["PG-1044"]
    assert split["credits"] == ["CR-02","CR-03"]
    assert split["due"] == 50000
    assert portfolio(graph)["total"] == 149900
    assert graph.nodes["PG-1043"]["due"] is None
    assert run(Request(text="total outstanding"),choose("total outstanding"))["summary"]["total"]==149900


def test_ambiguity_abstains():
    for case in ["PG-1045","PG-1046"]:
        result = run(Request(text="draft",case=case),choose("draft"))
        assert result["status"]=="AMBIGUOUS" and "?" in result["answer"]
        assert result["due"] is result["draft"] is None and not result["nodes"]
        assert "₹" not in result["answer"]


@pytest.mark.parametrize("choice", [None,"PG-1045","PG-1046"])
def test_replay_and_order(choice):
    records=rows()
    graph=reconcile(records+records[::-1],choice)
    assert graph.graph["duplicates"]==4
    assert portfolio(graph)["items"]==portfolio(reconcile(records[::-1],choice))["items"]
    assert portfolio(graph)["total"]==(209900 if choice else 149900)
    for tx in records:
        edges=graph.out_edges(tx["transaction"],data="relation")
        assert sum(rel=="allocated" for _,_,rel in edges)<=1
    for case in ["PG-1045","PG-1046"]:
        assert graph.nodes[case]["due"]==(60000 if choice==case else None)


def test_conflicting_transaction():
    records=rows()
    with pytest.raises(ValueError):
        reconcile(records+[dict(records[0],amount_paise="1")])


def test_reupload():
    with TestClient(app) as api:
        blob=api.get("/api/ledger/statement").content
        for name in ["credits.csv","renamed.csv"]:
            response=api.post("/api/ledger",files={"file":(name,blob)})
            summary=response.json()["summary"]
            assert summary["duplicates"]==4 and summary["total"]==149900
        assert api.post("/api/ledger",files={"file":("other.csv",b"fake")}).status_code==422
