# PaisaGraph voice workspace

Local development only. Synthetic cases use an in-memory NetworkX graph. The worker and browser use the same FastAPI process. No external message delivery is implemented.

## Run on Windows

Use Python 3.12 and Node 22. From this folder, for a fresh environment run:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd ci
```

### Free local text demo

In the first PowerShell window run the API with provider access disabled.

```powershell
$env:SARVAM_API_KEY=""
.venv\Scripts\python -m uvicorn server:app --no-access-log
```

In another window run `npm.cmd run dev`. Open the printed localhost URL. Ask “Mera refund abhi tak kyun nahi aaya?” and check the ₹999 balance. Switch to case 1043 and ask for a draft to see the missing-evidence response.

### Optional paid voice

Stop the keyless API. In a fresh terminal copy `.env.example` to `.env` if absent. Set only `SARVAM_API_KEY` for push-to-talk. Run the API below and keep Vite running. Select Push-to-talk explicitly. Transcript only stops before routing and speech. Typed questions can also spend credits.

```powershell
.venv\Scripts\python -m uvicorn server:app --env-file .env --no-access-log
```

For experimental LiveKit, also set `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`, restart the API and run `.venv\Scripts\python agent.py dev` separately with a dedicated LiveKit project. Use synthetic cases only. Keep the API local.

## Project timeline and scope

Local file timestamps place the React UI, initial Python graph, API, voice worker, document adapter, tests and architecture sketches on Dec 24, before the hackathon. Git history begins Dec 25 with that existing prototype. Earlier implementation details cannot be dated precisely from Git.

Dec 25 work included case safeguards, speech formatting, timing instrumentation and one verified microphone turn using Saaras, 105B and Bulbul on synthetic records. Two live Basic Extract jobs also reproduced ₹999 from separate synthetic PDFs. LiveKit interruption remains unverified. See [test results](PROJECT_STATUS.md), [target design diagrams](docs/README.md) and the [keyless demo screenshot](output/playwright/voice-case-1440.png).

## Verification scenarios (some require paid services)

1. Start conversation. Say “Mera refund abhi tak kyun nahi aaya?” Check investigate_refund, ₹2,499 promised, ₹1,500 credited, ₹999 remaining. Verify both audible Hindi and matching transcript.
2. In experimental LiveKit, interrupt with “Kitna baaki hai?” Verify playback stops and explain_outstanding_amount keeps PG-1042. Ask “Saboot dikhao” and open the credit. Check get_evidence_chain.
3. Say “Draft banao”. Verify prepare_recovery_draft produces editable text only. Say “Case 1043” then “Draft banao”. Verify the missing statement request and no amount or draft. Ask “List all open” to test list_open_obligations.
4. Record expected and observed tool names for every turn including failures. Report exact matches / all turns. Browser console reports thinking-to-speaking state intervals and push-to-talk stop-to-playback. These are different from acoustic end-to-end latency. Measure microphone-end to first audible reply separately using a consented recording.
5. Select Document AI → Mock extraction → Promise + statement to reproduce ₹999. Open the source links, then select Promise only to verify abstention. The mock supplies synthetic fields without reading the PDFs. Cached live extraction requires existing local results in `.cache/doc-ai/`. These are excluded from Git. Run `.venv\Scripts\python documents.py --cached` to replay them without network access. Arbitrary file uploads are disabled for this synthetic demo.

Run .venv\Scripts\python -m pytest -q, npm.cmd test (Chrome required), npm.cmd run build. Browser tests force keyless mode. Test screenshots go to `output/playwright/runs/`.

## Boundaries

Saaras v4 transcribes clips or LiveKit audio. The custom LiveKit LLM node delegates tool selection to the API using Sarvam 105B-Conversations. Only validated operation names are accepted. Amounts and replies come from deterministic rules and Hindi templates, including a short affirmative follow-up. Bulbul v4 Flash uses aparna_hi_customer. The current implementation tracks the case and latest draft offer, not long-term history. Text routing without a key uses simple patterns. The graph, storage and security design in the HLD is a target, not a deployed system.