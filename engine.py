"""Case-scoped, read-only tools. Model output selects an operation, never facts."""
import re
from marathi_translate import reviewed
from ledger import ORDERS, reconcile, rows
from typing import Literal
import networkx as nx
from pydantic import BaseModel, ConfigDict, Field

class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1,max_length=600)
    offer: bool=False
    document: str=''
    choice: Literal["PG-1045","PG-1046"] | None=None
    case: Literal["PG-1042","PG-1043","PG-1044","PG-1045","PG-1046","upload","unresolved"]="PG-1042"

class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Literal["list_open_obligations","investigate_refund","get_evidence_chain",
                  "explain_outstanding_amount","prepare_recovery_draft","clarify"]

def money(p):
    return f"₹{p//100:,}"+(f".{p%100:02}" if p%100 else "")

def portfolio(graph):
    items=[]
    for case in ORDERS:
        order=graph.nodes[case]
        due=order["due"]
        items.append(dict(case=case,item=order["item"],due=due,
                          value=money(due) if due is not None else None,
                          pending=order["pending"],credits=order["credits"]))
    verified=[item for item in items if item["due"] is not None and item["due"]>0]
    total=sum(item["due"] for item in verified)
    return dict(items=items,total=total,value=money(total),duplicates=graph.graph["duplicates"])


def sample(case,ledger):
    order=ledger.nodes[case]
    g=nx.DiGraph()
    for key,label,detail in [("order","Order receipt","12 Oct 2026"),
                             ("promise","Refund promise","Approved 13 Oct · due 18 Oct 2026")]:
        g.add_node(key,label=label,amount=order["amount"],
                   source=f"{order['merchant']} · {case} · {order['item']} · {detail} · •4082")
    g.add_edge("promise","order",relation="REFERS_TO")
    g.add_edge("promise","obligation",relation="CREATES")
    if order["due"] is not None:
        for tx in order["credits"]:
            credit=ledger.nodes[tx]
            g.add_node(tx,label="Credit "+tx,amount=credit["amount"],
                       source=f"Demo bank · •4082 · {credit['record']['date']} · {tx} · {case} · CR")
            g.add_edge(tx,"obligation",relation="SATISFIES")
    if case=="PG-1042":
        g.remove_node("order")
        g.nodes["promise"].update(label="Refund promise PDF",pdf="promise")
        if "CR-01" in g:
            g.nodes["CR-01"].update(label="Bank statement",pdf="statement")
    return g

def choose(text):
    for pattern,tool in [
        ("send|भेज दो|bhej do|pay now","clarify"),
        ("total|कुल|all open|sab milakar","list_open_obligations"),
        ("draft|ड्राफ्ट|message|remind|follow.?up|मैसेज","prepare_recovery_draft"),
        ("proof|सबूत|evidence|source|दिखा|dikha|statement dik","get_evidence_chain"),
        ("kitn|कित|balance|amount|बाकी|baaki|baki|remaining|how much","explain_outstanding_amount"),
        ("list|सभी|saare|all open|who owes|kaun","list_open_obligations"),
        ("refund|रिफ|credit|pending|investigate|वापस|wapas|104[23]|missing|दूसर|dusra","investigate_refund")]:
        if re.search(pattern,text,re.I):return Action(tool=tool)
    if resolve(Request(text=text,case="unresolved"))!="unresolved":
        return Action(tool="investigate_refund")
    return Action(tool="clarify")

def run(req,action,upload=None,ledger=None):
    case=resolve(req)
    tool=action.tool
    if case=="unresolved" or tool=="clarify" or re.search("send|भेज दो|bhej do",req.text,re.I):
        return dict(case=case,tool="clarify",nodes=[],due=None,status="CLARIFY",
                    answer="कृपया सही केस नंबर बताइए।",draft=None,value=None,
                    mr=dict(answer="कृपया योग्य केस क्रमांक सांगा.",origin="Local"))
    ledger=ledger if ledger is not None else reconcile(rows(),req.choice)
    g=sample(case,ledger) if case!="upload" else upload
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
    summary=None
    if tool=="list_open_obligations":
        summary=portfolio(ledger)
        parts=[f"{item['case']} में {item['value']}" for item in summary["items"] if item["due"]]
        answer=f"कुल पुष्टि किया हुआ बकाया {summary['value']} है। "+", ".join(parts)+"। अधूरे केस शामिल नहीं हैं।"
    elif case in ORDERS and ledger.nodes[case]["pending"]:
        status="AMBIGUOUS"
        answer="क्रेडिट CR-04 किस ऑर्डर का है? PG-1045 के जूते या PG-1046 की जैकेट?"
    elif case in ORDERS and not verified and ledger.nodes[case]["covered"]:
        answer="इस ऑर्डर का मिलान नहीं हुआ। कृपया बैंक का रिफंड रेफ़रेंस दीजिए।"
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
    mr = marathi(case, tool, status, promise, paid, due, summary, draft)
    return dict(case=case,tool=tool,nodes=nodes,due=due,status=status,answer=answer,draft=draft,mr=mr,
                amounts=dict(promised=money(promise), credited=money(paid)) if verified and not summary else None,
                needs_match=case in ORDERS and not verified and ledger.nodes[case]["covered"],
                value=money(due) if due is not None else "Unknown",
                summary=summary)


def marathi(case, tool, status, promise, paid, due, summary, draft):
    origin = "Local"
    message = None
    example = case == "PG-1042" and (promise, paid, due) == (249900, 150000, 99900)
    if summary:
        parts = ", ".join(f"{row['case']} मध्ये {row['value']}" for row in summary["items"] if row["due"])
        answer = f"एकूण खात्रीशीर थकबाकी {summary['value']} आहे. {parts}. अपूर्ण प्रकरणे वगळली आहेत."
    elif status == "AMBIGUOUS":
        answer = "CR-04 कोणत्या ऑर्डरसाठी आहे? PG-1045 चे बूट की PG-1046 चे जॅकेट?"
    elif due is None:
        answer = ("कृपया बँकेचा परतावा संदर्भ क्रमांक द्या. ऑर्डर जुळलेली नाही."
                  if case in ("PG-1045", "PG-1046")
                  else "कृपया पूर्ण बँक स्टेटमेंट द्या. थकबाकी किंवा विलंबाची पुष्टी करता येत नाही.")
    elif not due:
        answer = "पूर्ण परतावा मिळाला आहे. थकबाकी नाही."
    elif draft:
        answer = f"{money(due)} साठी मसुदा तयार आहे. काहीही पाठवलेले नाही."
        message = f"नमस्कार, {money(promise)} पैकी {money(paid)} मिळाले. उर्वरित {money(due)} ची स्थिती आणि संदर्भ कृपया कळवा."
        if example:
            message, origin = reviewed("draft")
    elif tool == "get_evidence_chain":
        answer = f"परताव्याची पुष्टी {money(promise)} ची आहे. स्टेटमेंटमध्ये {money(paid)} जमा झाले आहेत. दोन्ही पुरावे पाहू शकता."
    else:
        answer = f"{money(promise)} पैकी {money(paid)} मिळाले. {money(due)} बाकी आहेत."
        if tool == "investigate_refund":
            answer += " विलंबाचे कारण नोंदीत नाही."
            if example:
                answer, origin = reviewed("answer")
            answer += " पाठपुराव्यासाठी मसुदा तयार करू का?"
    return dict(answer=answer, draft=message, origin=origin)


def resolve(req):
    text=req.text.lower().translate(str.maketrans("०१२३४५६७८९","0123456789"))
    text=re.sub(r"[-,।.?]+"," ",text).strip()
    text=" ".join(text.split())
    for digit,words in enumerate(["zero oh shunya शून्य जीरो ज़ीरो","one ek एक","two do दो","three teen तीन","four chaar char चार","five paanch पाँच","six chhe छह","seven saat सात","eight aath आठ","nine nau नौ"]):
        text=re.sub(r"(?<!\S)(?:"+"|".join(words.split())+r")(?!\S)",str(digit),text)
    text=re.sub(r"(?:1 thousand(?: and)?|1 हज़?ार|1 hazar|ten|दस|das) ","10 ",text)
    text=re.sub(r"forty ([23456])",r"4\1",text)
    text=re.sub("बयालीस|bayalis|bayaalis","42",text)
    text=re.sub("तैंतालीस|तिरतालीस|taintalis|taintaalis","43",text)
    text=re.sub(r"(?<=\d) (?=\d)","",text)
    ids=re.findall(r"\d+",text)
    if re.search(r"दूसर|dusra|second",text):ids.append("1043")
    if re.search(r"first case|पहला",text):ids.append("1042")
    if ids and (re.search(r"case|केस|pg|पीजी",text) or any(len(i)>=4 for i in ids) or text.isdigit()):
        return "PG-"+ids[0] if len(set(ids))==1 and "PG-"+ids[0] in ORDERS else "unresolved"
    if re.search(r"\bcase\b|केस|\bpg\b|पीजी",text):return "unresolved"
    return req.case
