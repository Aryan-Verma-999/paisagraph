"""Two independent one-page synthetic sources. Only the explicit CLI can submit."""
import hashlib
import json
import re
import time
from datetime import date
from pathlib import Path
import networkx as nx

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache" / "doc-ai"
FIELDS = {
    "promise": dict(account="Account ID", ref="Refund reference", approved="Status",
                    promised="Promise date", due="Due date", amount="Promised refund"),
    "statement": dict(account="Account ID", ref="Refund reference", direction="Direction",
                      start="Statement start", end="Statement end", posted="Posting date", amount="Credit amount"),
}
EXPECTED = {
    "promise": dict(account="DEMO-4082", ref="PG-1042", approved="APPROVED",
                    promised="2026-10-13", due="2026-10-18", amount="2499.00", currency="INR"),
    "statement": dict(account="DEMO-4082", ref="PG-1042", direction="CR", start="2026-10-12",
                      end="2026-10-20", posted="2026-10-16", amount="1500.00", currency="INR"),
}

def pdf(role):
    return (ROOT / "fixtures" / (role+".pdf")).read_bytes()

def schema(role):
    props={}
    for k,label in FIELDS[role].items():
        if k=="amount":
            label+=" as digits with two decimal places, no currency or commas"
        elif k in {"promised","due","posted","start","end"}:
            label+=" as YYYY-MM-DD"
        props[k]={"type":"string","description":label}
    props["currency"]={"type":"string","description":"Currency code printed beside amount"}
    return json.dumps({"type":"object","properties":props})

def mock(role):
    values=EXPECTED[role].copy()
    return {"result":values,"annotations":{k:{"confidence":.99,"sources":[
        {"filename":role+".pdf","page_num":1}]} for k in values}}

def extract(role,client=None):
    data=pdf(role)
    spec=schema(role)
    key=hashlib.sha256(b"basic-en-v1"+spec.encode()+data).hexdigest()
    path=CACHE/(key+".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf8"))
    if client is None:
        raise FileNotFoundError("No live result cached")
    CACHE.mkdir(parents=True,exist_ok=True)
    job=path.with_suffix(".job")
    options={"max_retries":0}
    if not job.exists():
        with job.open("x") as f:
            response=client.doc_ai.extract(file=[(role+".pdf",data,"application/pdf")],
                schema=spec,language="en-IN",mode="basic",idempotency_key=key,request_options=options)
            f.write(response.job_id)
    jid=job.read_text().strip()
    if not jid:
        raise RuntimeError("Submission uncertain. Check dashboard before resubmitting.")
    for _ in range(30):
        status=client.doc_ai.get_status(job_id=jid,request_options=options).status
        if status=="completed":
            body=client.doc_ai.get_results(job_id=jid,request_options=options).model_dump()
            path.write_text(json.dumps(body,default=str),encoding="utf8")
            return body
        if status in {"failed","rejected","partially_completed"}:
            raise ValueError(status)
        time.sleep(2)
    raise TimeoutError("Job saved for polling")

def synthetic_case(load, include_statement=True):
    """Check known test inputs before reconciliation. Never correct returned values."""
    def verified(role):
        body = load(role)
        for field, expected in EXPECTED[role].items():
            if body["result"].get(field) != expected:
                raise ValueError(f"Unexpected {role} field: {field}")
        return body

    return build(verified("promise"), verified("statement") if include_statement else None)


def build(promise,statement=None):
    g=nx.DiGraph()
    def read(role,body):
        fields=body["result"]
        annotations=body["annotations"]
        for k in [*FIELDS[role],"currency"]:
            a=annotations[k]
            if not (isinstance(fields[k],str) and fields[k].strip() and
                    type(a["confidence"]) in (float,int) and .9<=a["confidence"]<=1 and
                    a["sources"] and all(s["page_num"]==1 and s["filename"]==role+".pdf" for s in a["sources"])):
                raise ValueError(k)
        if fields["currency"]!="INR" or not re.fullmatch(r"[0-9]{1,10}(?:[.][0-9]{1,2})?",fields["amount"]):
            raise ValueError("amount")
        rupees,_,fraction=fields["amount"].partition(".")
        amount=int(rupees)*100+int(fraction.ljust(2,"0"))
        if not amount:raise ValueError("zero")
        node="promise" if role=="promise" else "credit"
        g.add_node(node,label="Refund promise PDF" if node=="promise" else "Bank statement",
            amount=amount,source=f"{role}.pdf · {fields['ref']} · {fields['account']}",
            role=role,annotation=annotations["amount"])
        return fields

    p=read("promise",promise)
    g.add_edge("promise","obligation",relation="CREATES")
    if statement is None:return g
    s=read("statement",statement)
    day=date.fromisoformat
    if (p["approved"]=="APPROVED" and s["direction"]=="CR" and
        p["ref"]==s["ref"] and p["account"]==s["account"] and
        day(s["start"])<=day(p["promised"])<=day(s["posted"])<=day(s["end"]) and
        day(p["promised"])<=day(p["due"])<=day(s["end"])):
        g.add_edge("credit","obligation",relation="SATISFIES")
    return g

if __name__=="__main__":
    import argparse
    from engine import Request,choose,run
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--live",action="store_true")
    mode.add_argument("--cached",action="store_true")
    args=parser.parse_args()
    load=extract if args.cached else mock
    if args.live:
        from dotenv import load_dotenv
        load_dotenv()
        from server import client
        api=client()
        def load(role):return extract(role,api)
    graph=synthetic_case(load)
    result=run(Request(case="upload",text="refund"),choose("refund"),graph)
    print("live/cache" if args.live else "cached" if args.cached else "mock",result["status"],result["due"],"paise")
