"""LiveKit worker. The LLM node returns only evidence-backed text to TTS."""
import json,asyncio
import httpx
from speech import spoken
from dotenv import load_dotenv
from livekit.agents import Agent,AgentSession,WorkerOptions,cli
from livekit.plugins import sarvam
load_dotenv()

class Investigator(Agent):
    def __init__(self,room,context):
        super().__init__(instructions="Use the case service for every financial claim.",
             stt=sarvam.STT(language="unknown",model="saaras:v4",mode="codemix",flush_signal=True),
             llm=sarvam.LLM(model="sarvam-105b-conversations"),
             tts=sarvam.TTS(target_language_code="hi-IN",model="bulbul:v4-flash",speaker="aparna_hi_customer"))
        self.room=room
        self.context=context

    async def llm_node(self,chat_ctx,tools,model_settings):
        text=next((m.text_content for m in reversed(chat_ctx.items) if getattr(m,"role",None)=="user"),None)
        if not text:return
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response=await client.post("http://127.0.0.1:8000/api/turn",json=dict(self.context,text=text))
                response.raise_for_status()
                result=response.json()
            self.context.update(case=result["case"],offer=result["answer"].endswith("बनाऊँ?"))
            if result["case"]!="upload":self.context["document"]=""
            data=dict(result,text=text)
        except (httpx.HTTPError,ValueError):
            data=dict(text=text,answer="अभी रिकॉर्ड नहीं खुल रहा। कृपया फिर कोशिश करें।")
        await self.room.local_participant.publish_data(json.dumps(data,ensure_ascii=False).encode(),reliable=True,topic="evidence")
        yield spoken(data["answer"])

async def entrypoint(ctx):
    await ctx.connect()
    participant=await ctx.wait_for_participant()
    info=json.loads(participant.metadata or "{}")
    session=AgentSession(turn_detection="stt",allow_interruptions=True,preemptive_generation=False)
    @session.on("user_input_transcribed")
    def transcript(event):
        asyncio.create_task(ctx.room.local_participant.publish_data(event.transcript.encode(),topic="partial",reliable=True))
    @session.on("agent_state_changed")
    def state(event):
        asyncio.create_task(ctx.room.local_participant.publish_data(str(event.new_state).encode(),topic="state",reliable=True))
    await session.start(agent=Investigator(ctx.room,info),room=ctx.room)
    await ctx.room.local_participant.publish_data(b"listening",topic="state",reliable=True)

if __name__=="__main__":cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))