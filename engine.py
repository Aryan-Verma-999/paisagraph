"""Case-scoped, read-only tools. Model output selects an operation, never facts."""
import re
from typing import Literal
import networkx as nx
from pydantic import BaseModel, ConfigDict, Field

class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1,max_length=600)
    offer: bool=False
    document: str=''
    case: Literal["PG-1042","PG-1043","upload","unresolved"]="PG-1042"

class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Literal["list_open_obligations","investigate_refund","get_evidence_chain",
                  "explain_outstanding_amount","prepare_recovery_draft","clarify"]

def money(p):
    return f"₹{p//100:,}"+(f".{p%100:02}" if p%100 else "")

def sample(case):
    g=nx.DiGraph()
    g.add_node("order",label="Order receipt",amount=249900,source=f"Demo Store · {case} · 12 Oct 2026 · UPI debit · account •4082")
    g.add_node("promise",label="Refund promise",amount=249900,source=f"Demo Store · {case} · Refund approved 13 Oct · due 18 Oct 2026 · •4082")
    g.add_edge("promise","order",relation="REFERS_TO")
    g.add_node("obligation",label="Refund obligation")
    g.add_edge("promise","obligation",relation="CREATES")
    if case=="PG-1042":
        g.add_node("credit",label="Statement credit",amount=150000,source=f"Demo bank · account •4082 · 12–20 Oct 2026 · 16 Oct · {case} · CR")
        g.add_edge("credit","obligation",relation="SATISFIES")
    return g

def choose(text):
    for pattern,tool in [
        ("send|भेज दो|bhej do|pay now","clarify"),
        ("draft|ड्राफ्ट|message|remind|follow.?up|मैसेज","prepare_recovery_draft"),
        ("proof|सबूत|evidence|source|दिखा|dikha|statement dik","get_evidence_chain"),
        ("kitn|कित|balance|amount|बाकी|baaki|baki|remaining|how much","explain_outstanding_amount"),
        ("list|सभी|saare|all open|who owes|kaun","list_open_obligations"),
        ("refund|रिफ|credit|pending|investigate|वापस|wapas|104[23]|missing|दूसर|dusra","investigate_refund")]:
        if re.search(pattern,text,re.I):return Action(tool=tool)
    if resolve(Request(text=text,case="unresolved"))!="unresolved":
        return Action(tool="investigate_refund")
    return Action(tool="clarify")

def run(req,action,upload=None):
    case=resolve(req)
    tool=action.tool
    if case=="unresolved" or tool=="clarify" or re.search("send|भेज दो|bhej do",req.text,re.I):
        return dict(case=case,tool="clarify",nodes=[],due=None,status="CLARIFY",
                    answer="कृपया सही केस नंबर बताइए।",draft=None,value=None)
    g=sample(case) if case!="upload" else upload
    if g is None:raise ValueError("No upload")
    facts=nx.ancestors(g,"obligation") | nx.descendants(g,"promise") - {"obligation"}
    promise=g.nodes["promise"]["amount"]
    credits=[g.nodes[k]["amount"] for k in facts if g.edges.get((k,"obligation"),{}).get("relation")=="SATISFIES"]
    paid=sum(credits)
    verified=bool(credits) and paid<=promise
    due=promise-paid if verified else None
    status="INSUFFICIENT_EVIDENCE" if due is None else "PARTIALLY_SETTLED" if due else "SETTLED"
    nodes=[dict(id=k,**v,value=money(v["amount"])) for k,v in g.nodes(data=True) if k in facts and verified]
    draft=None
    if tool=="list_open_obligations" and case!="upload":
        result=run(Request(text="1042"),Action(tool="investigate_refund"))
        answer=f"केस 1042 में {money(result['due'])} बाकी हैं। केस 1043 की स्टेटमेंट चाहिए।"
    elif case=="upload":
        answer="निकाली गई जानकारी की पुष्टि के लिए मूल दस्तावेज़ जाँचें। अभी बकाया तय नहीं है।"
        status="AMBIGUOUS" if verified else "INSUFFICIENT_EVIDENCE"
        due=None
    elif not verified:
        answer="इस केस का पूरा बैंक स्टेटमेंट नहीं है। सही खाते का स्टेटमेंट दीजिए। अभी बकाया या देरी की पुष्टि नहीं कर सकती।"
    elif not due:
        answer="पूरा रिफंड मिल गया है। कोई बकाया नहीं है।"
    elif tool=="prepare_recovery_draft":
        draft=f"Namaste, {money(promise)} ke refund mein se {money(paid)} mile hain. Baaki {money(due)} ka status aur reference share kar sakte hain? धन्यवाद।"
        answer=f"{money(due)} के लिए ड्राफ्ट तैयार है। आप इसे पढ़ सकते हैं। मैंने कुछ भेजा नहीं है।"
    elif tool=="get_evidence_chain":
        answer=f"रिफंड की पुष्टि में {money(promise)} हैं और स्टेटमेंट में {money(paid)} का क्रेडिट है। दोनों स्रोत खोलकर देख सकते हैं।"
    else:
        answer=f"{money(promise)} में से {money(paid)} वापस आए हैं। {money(due)} बाकी हैं।"
        if tool=='investigate_refund':answer+=" वजह रिकॉर्ड में नहीं है। क्या मैं फॉलो अप ड्राफ्ट बनाऊँ?"
    return dict(case=case,tool=tool,nodes=nodes,due=due,status=status,answer=answer,draft=draft,
                value=money(due) if due is not None else "Unknown")


def resolve(req):
    text=req.text.lower().translate(str.maketrans("०१२३४५६७८९","0123456789"))
    text=re.sub(r"[-,।.?]+"," ",text).strip()
    text=" ".join(text.split())
    for digit,words in enumerate(["zero oh shunya शून्य जीरो ज़ीरो","one ek एक","two do दो","three teen तीन","four chaar char चार","five paanch पाँच","six chhe छह","seven saat सात","eight aath आठ","nine nau नौ"]):
        text=re.sub(r"(?<!\S)(?:"+"|".join(words.split())+r")(?!\S)",str(digit),text)
    text=re.sub(r"(?:1 thousand(?: and)?|1 हज़?ार|1 hazar|ten|दस|das) ","10 ",text)
    text=re.sub(r"forty ([23])",r"4\1",text)
    text=re.sub("बयालीस|bayalis|bayaalis","42",text)
    text=re.sub("तैंतालीस|तिरतालीस|taintalis|taintaalis","43",text)
    text=re.sub(r"(?<=\d) (?=\d)","",text)
    ids=re.findall(r"\d+",text)
    if re.search(r"दूसर|dusra|second",text):ids.append("1043")
    if re.search(r"first case|पहला",text):ids.append("1042")
    if ids and (re.search(r"case|केस|pg|पीजी",text) or any(len(i)>=4 for i in ids) or text.isdigit()):
        return "PG-"+ids[0] if len(set(ids))==1 and ids[0] in ("1042","1043") else "unresolved"
    if re.search(r"\bcase\b|केस|\bpg\b|पीजी",text):return "unresolved"
    return req.case
