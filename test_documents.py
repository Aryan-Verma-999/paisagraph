from unittest.mock import Mock
import pytest
import documents as d
from engine import run,Request,choose

def check(g):
    return run(Request(case="upload",text="draft"),choose("draft"),g)

def test_jobs(tmp_path,monkeypatch):
    monkeypatch.setattr(d,"CACHE",tmp_path)
    c=Mock()
    api=c.doc_ai
    api.extract.side_effect=[Mock(job_id=r) for r in d.FIELDS]
    api.get_status.return_value.status="completed"
    api.get_results.side_effect=lambda job_id,**kw:Mock(model_dump=lambda:d.mock(job_id))
    p,s=[d.extract(r,c) for r in d.FIELDS]
    assert d.extract("promise")==p and d.extract("statement")==s
    assert api.extract.call_count==2
    for call,role in zip(api.extract.call_args_list,d.FIELDS):
        assert call.kwargs["file"]==[(role+".pdf",d.pdf(role),"application/pdf")]
        assert call.kwargs["mode"]=="basic" and call.kwargs["request_options"]["max_retries"]==0
    x=check(d.build(p,s))
    assert [n["amount"] for n in x["nodes"]]==[249900,150000]
    assert x["due"]==99900
    s["result"]["amount"]="1500.01"
    assert check(d.build(p,s))["due"]==99899

@pytest.mark.parametrize("field,value",[("ref","X"),("account","Y"),("direction","DR"),("end","2026-10-17"),("amount","2500")])
def test_mismatch(field,value):
    s=d.mock("statement")
    s["result"][field]=value
    for statement in (None,s):
        x=check(d.build(d.mock("promise"),statement))
        assert x["due"] is x["draft"] is None and not x["nodes"] and "₹" not in x["answer"]

def test_invalid():
    for field,value in [("currency","USD"),("amount","1500.001")]:
        s=d.mock("statement")
        s["result"][field]=value
        with pytest.raises(ValueError):d.build(d.mock("promise"),s)
    s=d.mock("statement")
    s["annotations"]["ref"]["confidence"]=.3
    with pytest.raises(ValueError):d.build(d.mock("promise"),s)

def test_uncertain(tmp_path,monkeypatch):
    monkeypatch.setattr(d,"CACHE",tmp_path)
    c=Mock()
    c.doc_ai.extract.side_effect=TimeoutError()
    with pytest.raises(TimeoutError):d.extract("promise",c)
    with pytest.raises(RuntimeError):d.extract("promise",c)
    assert c.doc_ai.extract.call_count==1


@pytest.mark.parametrize("role,field", [
    (role,field) for role,fields in d.EXPECTED.items() for field in fields
])
def test_fixture_validation(role, field):
    bodies={name:d.mock(name) for name in d.FIELDS}
    values=bodies[role]["result"]
    values[field]="1500.01" if field=="amount" else "incorrect"
    with pytest.raises(ValueError):
        d.synthetic_case(bodies.get)
    del values[field]
    with pytest.raises(ValueError):
        d.synthetic_case(bodies.get)
