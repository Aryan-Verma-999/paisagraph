"""Local-only capture for paired language tests. No provider credentials."""
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from typing import Literal

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
root=Path(__file__).resolve().parent

@app.post("/save/{name}")
async def save(name:Literal["refund","case"],request:Request):
    if request.headers.get("origin")!="http://127.0.0.1:8765" or request.headers.get("content-type")!="audio/webm":
        raise HTTPException(403)
    data=await request.body()
    if not 100<len(data)<1000000 or not data.startswith(bytes.fromhex("1a45dfa3")):
        raise HTTPException(400)
    folder=root/"recordings"
    folder.mkdir(exist_ok=True)
    (folder/(name+".webm")).write_bytes(data)
    return {"saved":True}

@app.get("/reply")
def reply():
    return FileResponse(root/"PaisaGraph-refund.wav",media_type="audio/wav")

@app.get("/",response_class=HTMLResponse)
def page():
    return """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>PaisaGraph · Mic check</title>
<style>body{background:#faf8f1;color:#183f36;max-width:620px;margin:5vh auto;padding:16px;font:17px/1.5 system-ui}
section{padding:18px 0;border-top:1px solid #ccc}button{background:#155542;color:white;border:0;padding:12px 20px;border-radius:25px;font:inherit}button:disabled{opacity:.5}audio{display:block;margin:12px 0;width:100%}h2{font-size:20px}</style>
<h1>PaisaGraph · Mic check</h1>
<p>Listen to the saved Bulbul reply.</p><audio controls src="/reply"></audio>
<p>Record each line once in Chrome or Edge. Stop within 10 seconds. Clips save on this computer only. Recording again replaces the clip. Nothing goes to Sarvam.</p>
<section id="refund"><h2>Mera refund abhi tak kyun nahi aaya?</h2></section>
<section id="case"><h2>केस १०४३ — केस एक शून्य चार तीन</h2></section>
<script>
for(const box of document.querySelectorAll("section")){
 box.innerHTML+="<button>Record</button> <span role=status></span><audio controls hidden></audio>"
 const b=box.querySelector("button"),msg=box.querySelector("span"),player=box.querySelector("audio")
 let rec,timer
 function ready(){document.querySelectorAll("button").forEach(x=>x.disabled=false);b.textContent="Record";rec=null}
 b.onclick=async()=>{
  if(rec){rec.stop();return}
  document.querySelectorAll("button").forEach(x=>x.disabled=true)
  let stream
  try{
   stream=await navigator.mediaDevices.getUserMedia({audio:true})
   rec=new MediaRecorder(stream,{mimeType:"audio/webm"})
   const chunks=[]
   rec.ondataavailable=e=>chunks.push(e.data)
   rec.onstop=async()=>{
    clearTimeout(timer);b.disabled=true;stream.getTracks().forEach(t=>t.stop())
    try{
     const clip=new Blob(chunks,{type:"audio/webm"})
     if(!(await fetch("/save/"+box.id,{method:"POST",body:clip})).ok)throw Error()
     URL.revokeObjectURL(player.src);player.src=URL.createObjectURL(clip);player.hidden=false
     msg.textContent="Saved locally · replay below"
    }catch{msg.textContent="Save failed. Try again."}finally{ready()}
   }
   rec.start();timer=setTimeout(()=>{if(rec?.state==="recording")rec.stop()},10000)
   b.disabled=false;b.textContent="Stop and save";msg.textContent="Recording…"
  }catch{stream?.getTracks().forEach(t=>t.stop());msg.textContent="Check microphone permission in Chrome or Edge.";ready()}
 }
}
</script>"""
