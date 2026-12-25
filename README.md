# PaisaGraph voice workspace

Local development only. Synthetic cases use an in-memory NetworkX graph. The worker and browser use the same FastAPI process. No external message delivery is implemented.

## Run on Windows

Use Python 3.12 and Node 22. From this folder, for a fresh environment run:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd ci
```

The current workspace already has these dependencies. Copy .env.example to .env if needed. Keep keys server-side. Use a dedicated LiveKit project with only this automatic-dispatch worker. Start these in separate terminals:

```powershell
.venv\Scripts\python -m uvicorn server:app --env-file .env --no-access-log
.venv\Scripts\python agent.py dev
npm.cmd run dev
```

Without .env omit --env-file .env and skip the worker. Open the Vite localhost URL. Without credentials use text. With SARVAM_API_KEY alone use push-to-talk (record then finish, 28 seconds maximum, no automatic barge-in). With LIVEKIT_URL, LIVEKIT_API_KEY and LIVEKIT_API_SECRET also set, select LiveKit. Allow microphone access on localhost or HTTPS. Voice and uploaded content go to external services only when those features are used. Use synthetic data only. Do not expose the development API or token issuer publicly.

## Verification

1. Start conversation. Say “Mera refund abhi tak kyun nahi aaya?” Check investigate_refund, ₹2,499 promised, ₹1,500 credited, ₹999 remaining. Verify both audible Hindi and matching transcript.
2. Interrupt with “Kitna baaki hai?” Verify playback stops and explain_outstanding_amount keeps PG-1042. Ask “Saboot dikhao” and open the credit. Check get_evidence_chain.
3. Say “Draft banao”. Verify prepare_recovery_draft produces editable text only. Say “Case 1043” then “Draft banao”. Verify the missing statement request and no amount or draft. Ask “List all open” to test list_open_obligations.
4. Record expected and observed tool names for every turn including failures. Report exact matches / all turns. Browser console reports thinking-to-speaking state intervals and push-to-talk stop-to-playback. These are different from acoustic end-to-end latency. Measure microphone-end to first audible reply separately using a consented recording.
5. Test a single synthetic English PDF containing a refund promise and statement with matching references and account, coverage dates, credit amount and dates. Open each extracted source page. Uploaded data is review-only, limited to one credit. Confidence threshold 0.90 is a review heuristic. Page coordinates are displayed as metadata. At most ten uploads remain in memory until eviction or API shutdown.

Run .venv\Scripts\python -m pytest -q, npm.cmd test (Chrome required), npm.cmd run build. Browser tests force keyless mode. Screenshots are in output/playwright/voice-*.png.

## Boundaries

Saaras v4 transcribes clips or LiveKit audio. The custom LiveKit LLM node delegates tool selection to the API using Sarvam 105B-Conversations. Only validated operation names are accepted. Amounts and replies come from deterministic rules and Hindi templates, including a short affirmative follow-up. Bulbul v4 Flash uses aparna_hi_customer. The current implementation tracks the case and latest draft offer, not long-term history. Text routing without a key uses simple patterns. The graph, storage and security design in the HLD is a target, not a deployed system.