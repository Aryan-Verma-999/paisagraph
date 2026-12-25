"""Local one-shot harness. Build the frontend first. Run on 127.0.0.1:8766 only."""
import base64, json, io
from pathlib import Path
import av
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.staticfiles import StaticFiles
from server import voice

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
folder=Path("recordings/turn")
folder.mkdir(parents=True,exist_ok=True)

@app.middleware("http")
async def local(request: Request,call_next):
    if request.headers.get("host")!="127.0.0.1:8766" or (
        request.method=="POST" and request.headers.get("origin")!="http://127.0.0.1:8766"):
        from fastapi.responses import Response
        return Response(status_code=403)
    return await call_next(request)

@app.get("/api/config")
def config():
    return dict(single=True,voice=True,realtime=False)

@app.post("/api/voice")
def once(file:UploadFile):
    data=file.file.read(4000001)
    if len(data)>4000000:raise HTTPException(413)
    with av.open(io.BytesIO(data)) as stream:
        seconds=sum(frame.samples/frame.sample_rate for frame in stream.decode(audio=0))
    if not 0<seconds<11:raise HTTPException(400)
    file.file.seek(0)
    try:
        (folder/"started").touch(exist_ok=False)
    except FileExistsError:
        raise HTTPException(409,"Turn already used.")
    result=voice(file,"PG-1042")
    (folder/"result.json").write_text(json.dumps({k:v for k,v in result.items() if k!="audio"}))
    if result["audio"]:
        (folder/"reply.wav").write_bytes(base64.b64decode(result["audio"]))
    return result

@app.post("/api/snapshot")
def snapshot(payload:dict):
    with (folder/"screen.json").open("x") as f:
        json.dump(payload,f)
    return {"saved":True}

app.mount("/",StaticFiles(directory="dist",html=True))
