import time,re
from datetime import date
import networkx as nx

def extract(c,data):
    fields=["promise_inr","promised_account","refund_ref","promise_date","due_date","statement_account","start_date","end_date","credit_ref","credit_inr","credit_date"]
    schema={"type":"object","properties":{k:{"type":"string","description":k.replace("_"," ")+(" as YYYY-MM-DD" if k.endswith("date") else " as digits with optional decimal paise" if k.endswith("inr") else "")} for k in fields}}
    import json
    job=c.doc_ai.extract(file=[("case.pdf",data,"application/pdf")],schema=json.dumps(schema),language="en-IN")
    for _ in range(30):
        status=c.doc_ai.get_status(job_id=job.job_id).status
        if status=="completed":break
        if status in {"failed","rejected","partially_completed"}:raise ValueError()
        time.sleep(2)
    else:raise TimeoutError()
    res=c.doc_ai.get_results(job_id=job.job_id)
    return build(res.model_dump() if hasattr(res,"model_dump") else res.dict())

def build(body):
    v,a=body["result"],body["annotations"]
    def fact(k):
        f=a[k]
        if f.get("confidence") is None or f["confidence"]<0.9 or not f.get("sources"):raise ValueError()
        if not str(v[k] or "").strip():raise ValueError()
        return str(v[k])
    def day(k):return date.fromisoformat(fact(k))
    def amount(k):
        x=fact(k)
        if not re.fullmatch(r"\d{1,10}(\.\d{1,2})?",x):raise ValueError()
        i,_,p=x.partition(".")
        return int(i)*100+int(p.ljust(2,"0"))
    g=nx.DiGraph()
    def add(id,label,k):
        amt=amount(k)
        if not amt:raise ValueError()
        g.add_node(id,label=label,amount=amt,source=f"{k} · {fact(k)} INR",annotation=a[k])
    add("promise","Refund promise","promise_inr")
    g.add_edge("promise","obligation",relation="CREATES")
    try:
        if (fact("promised_account")==fact("statement_account") and fact("refund_ref")==fact("credit_ref")
            and day("start_date")<=day("promise_date")<=day("credit_date")<=day("end_date")
            and day("promise_date")<=day("due_date")<=day("end_date")):
            add("credit","Statement credit","credit_inr")
            g.add_edge("credit","obligation",relation="SATISFIES")
    except (KeyError,ValueError,TypeError):pass
    return g