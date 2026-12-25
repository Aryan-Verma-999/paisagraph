# PaisaGraph | Project status and build plan

**25 December 2026 · Save More Money · Local development**

PaisaGraph helps people in India answer three questions by voice. Who owes me money? How much is still outstanding? What evidence can I show?

**Today, the synthetic refund investigation works through text.** The real-time voice worker, push-to-talk route and PDF extractor have code in place. We still need to verify them against live services. The next milestone is one uninterrupted recording of a real spoken question, a graph lookup and an audible, evidence-backed answer.

## What the user should experience

1. Ask “Mera refund abhi tak kyun nahi aaya?” in Hindi or Hinglish.
2. Hear that the merchant promised ₹2,499 and the statement shows a ₹1,500 credit. **₹999 remains outstanding.** The records do not explain the delay, so the agent should say that.
3. Interrupt with “Saboot dikhao.” The agent should stop speaking, keep the same case open and show the promise and matching credit.
4. Ask for a follow-up. Review the amount, edit the message and decide whether to share it. PaisaGraph cannot send it or move money.
5. Switch to a case without the relevant statement. The agent should request the missing evidence and withhold both the balance and recovery draft.

## What works today

| Area | Implemented | Current limit |
| --- | --- | --- |
| Conversation workspace | React and Vite interface with start/end controls, audio levels, transcript, text fallback, evidence panel and editable draft | Browser tests covered text mode. Microphone, playback and interruption still need live tests. |
| Case memory | The active case and most recent draft offer carry across turns | No durable conversation history or cross-device resume |
| Reconciliation | Python calculates integer paise from an in-memory NetworkX graph. PG-1042 gives ₹999. PG-1043 abstains. | Two synthetic cases. General matching and duplicate-allocation prevention remain open. |
| Evidence | Synthetic source details open from the case panel. The PDF path preserves returned confidence, page and bounding-box metadata. | Two separate synthetic PDFs, one credit. Live extraction pending. No region overlay yet. |
| Voice and text | FastAPI shares case logic between typed requests, recorded clips and a LiveKit worker | Keyless text uses pattern matching and templates. Push-to-talk records up to 28 seconds and requires manual turn-taking. |
| Architecture | One-page HLD, twelve-page LLD and combined PDF | These describe the target system. Most infrastructure is still planned. |

The five operations are implemented as validated choices in a shared dispatcher. They are not separately deployed services.

| Operation | Purpose |
| --- | --- |
| `list_open_obligations` | Summarize supported balances and flag incomplete cases |
| `investigate_refund` | Connect the refund promise to credited money |
| `get_evidence_chain` | Return the records behind the answer |
| `explain_outstanding_amount` | Explain the calculation or why the amount is unknown |
| `prepare_recovery_draft` | Prepare an editable reminder when the evidence supports it |

## Sarvam integration status

We are targeting ten products. Four have code paths awaiting live verification. Saaras REST has a recorded synthetic live run.

| Product | Status | Proof required |
| --- | --- | --- |
| Saaras v4 | Live REST, mixed results | Transcribe a real Hinglish question and correctly capture a case switch |
| Sarvam 105B-Conversations | Wired | Select the correct allowed operation across multiple turns. Python supplies the amounts. |
| Bulbul v4 Flash | Wired | Speak the correct Hindi answer and stop on interruption |
| Document AI | Wired | Extract the promise and statement credit from a synthetic PDF and open the cited pages |
| Prism | Planned | Classify promise versus acknowledgement and route uncertainty to review |
| Mayura / Sarvam Translate | Planned | Translate answers and drafts while preserving amounts, dates and reference IDs |
| Dictate | Planned | Turn spoken instructions into an editable message without treating the user's statements as verified facts |
| Token Factory | Planned | Use a separate open-weight model to flag unsupported claims in a draft |

**Additional targets** depend on access and a demonstrable use case. Managed Voice Agents would provide another conversation channel, Content Studio would dub consent-cleared tutorials, and Cowork would prepare authorized case summaries. LiveKit alone does not establish managed Voice Agents usage.

## What we will build next

The dates below are targets. Move live verification ahead of additional integrations whenever time or credits are constrained.

| Target | Work | Exit criterion |
| --- | --- | --- |
| Dec 25 | Push-to-talk first, then LiveKit | Verify spoken answer before starting LiveKit. |
| Dec 26 | Two synthetic PDFs | Extract fields separately and reproduce ₹999. |
| Dec 27 | NetworkX allocations and total | Split, ambiguity, replay and verified total tests pass. |
| Dec 28 | Synthetic hosted demo with rate limits | Verify limits locally and obtain deployment approval. |
| Dec 29 | Recording and submission preparation | Tutorial dubbing comes last. |

Keep React/Vite, FastAPI and NetworkX. Earlier architecture diagrams are historical proposals.

## How we will measure success

| Check | Last recorded result | Remaining work |
| --- | --- | --- |
| Python tests | 30 passed, including the offline worker handoff | Add multi-credit, replay, conflicting-source and tenant-isolation tests |
| Keyless routing | 10 of 10 labeled prompts passed, included in the offline suite | Measure live tool selection across all attempted turns, including errors |
| Playwright | Text fallback passed at 1440, 390 and 320 px | Test permission denial, interruption, reconnection, keyboard use and reduced motion |
| Frontend build | Passed with a LiveKit bundle-size warning | Check first-load performance and audio startup |
| End-to-end voice and Document AI | Unverified | Record provider versions, sample counts, failures and redacted evidence |

Report microphone-end to first audible reply at p50 and p95 separately from server processing time. Measure interruption stop time, tool accuracy, verified match precision and recall, exact amount accuracy, false positives and correct abstentions. Keep synthetic benchmarks separate from live results.

## Run and review

See the [setup guide](README.md) and [environment template](.env.example). Real-time operation requires `SARVAM_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` on the server. A Sarvam key alone enables the manual voice path. Local Sarvam key present but unverified. LiveKit settings absent.

- [Desktop investigation](output/playwright/voice-case-1440.png) · [Mobile investigation](output/playwright/voice-case-390.png)
- [Design system](DESIGN.md) · [Target design](docs/PaisaGraph-HLD.svg) · [Combined engineering reference](docs/PaisaGraph-Design.pdf)
- [Editable HLD](docs/PaisaGraph-HLD.drawio) · [Editable LLD](docs/PaisaGraph-LLD.drawio)
- [Financial tools](engine.py) · [API](server.py) · [LiveKit worker](agent.py) · [Document extraction](documents.py)

## Release checklist

- [x] Initialized local main and scanned selected baseline files. Document pre-kickoff work accurately and scan for credentials and private files.
- [ ] Keep genuine daily commits and a record of working integrations, tested languages, screenshots and evaluation results.
- [ ] Obtain approval before public pushes, deployment, social posts, progress updates or final submission.
- [ ] Confirm final submission instructions on Discord. The leaderboard update form is separate. The [official FAQ](https://www.sarvam.ai/year-end-hackathon/faq) gives a cutoff of **12:00 AM IST on Dec 30**, making Dec 29 the last full day.
## Dec 25 pre-live checkpoint

Local baseline initial commit. Offline pytest passed 29 tests including mocked voice, provider failures, Hindi speech formatting and case ambiguity. Keyless Chrome checks passed at 1440, 390 and 320 px including clearing after case 8888. Vite built with a 645.54 kB LiveKit chunk warning. Listing preserves the active case but still summarizes fixed demo records.

No paid calls. Push-to-talk SDK retries disabled and successful synthesis cached in process. Transcription and routing are not cached. Ask before the first paid turn and any repeat. Verify audio and Hindi pronunciation before LiveKit.

## Dec 25 · Saaras checkpoint

Pre-live fixes committed in the case safeguards commit. Test in order: Saaras, 105B, Bulbul, Document AI, Translate, Dictate, Prism, Token Factory, Voice Agents, Content Studio. This sequence supersedes the earlier integration schedule. Keep hosted demo preparation on Dec 28.

Saaras v4 · Transcript only posts one recording to /api/transcribe and places the text in the editable question field. Do not press Send during transcription verification. Only the latest successful clip digest and transcript are cached in local process memory. No automatic SDK retries. No live calls yet.

30 offline Python tests passed. Chrome passed keyless checks at 1440/390/320 px and a separate fake microphone test with mocked transcription. Production build passed with LiveKit size warning. Await approval for one real transcription.

## Dec 25 · Live Saaras v4 REST results

Six synthetic Windows Zira WAVs, codemix, automatic language detection. Six HTTP 200 responses with no retries, all en-IN. 26.754 seconds total, estimated ₹0.22 before tax. Cached locally under ignored .cache/saaras. Direct REST only. Browser microphone, native Hindi speech and 105B/Bulbul remain unverified.

| Input target | Raw transcript | Request ms |
|---|---|---:|
| Refund question | Mera refund Abhi tak nahi aaya. | 5933 |
| English 1043 | Case 1043. | 1050 |
| Hindi 1043 | Case. Ek shunya. Chatin. | 1528 |
| Unknown | Case 8888. | 501 |
| Mixed digits | Case number, E K, 0, char, Teen. | 831 |
| Hindi digits | Case, E K, Shunya, Char, Teen. | 974 |

The question lost kyun. Offline routing selected PG-1043 for the English number and withheld all financial data on the four unresolved cases. Keep asking for clarification on malformed IDs. No more paid calls until approval.

## Live 105B on cached synthetic question

One sarvam-105b-conversations call, 146 input and 9 output tokens. Returned investigate_refund in 1635 ms. NetworkX computed 99900 paise in 2.712 ms. No retries.

## Live Bulbul on synthetic answer

Bulbul v4 Flash, aparna_hi_customer, 163 characters, 2190 ms, 9.92 seconds of WAV saved locally. One request, no retries. Pronunciation awaits listening review. Combined provider and engine timings from separate runs total 9.761 seconds, excluding browser capture, playback startup and client initialization. Estimated 105B plus Bulbul ₹0.328 before taxes.

## Real microphone comparison · Saaras v4 codemix

Two local WebM recordings (7.68 s and 6.66 s), each submitted with unknown and hi-IN. Four HTTP 200 responses, zero retries. Estimated ₹0.234 before taxes. Raw clips and response caches excluded from Git.

| Prompt | Auto ms | Hindi hint ms | Result |
| --- | ---: | ---: | --- |
| Refund | 1104 | 966 | Identical transcripts, why retained |
| Case number | 802 | 1000 | Identical transcripts, correct ID but case word misheard |

Auto detected hi-IN for both. Keep unknown as default. Offline replay returned PG-1042 due 99900 paise for the question and PG-1043 with no balance, evidence or draft for the number. No new model routing or synthesis. Two clips cannot establish a speed advantage.

## One complete live push-to-talk turn

One real microphone turn on synthetic PG-1042. Saaras 1433 ms, 105B routing 1160 ms, NetworkX 6.313 ms, Bulbul 2293 ms. Correct investigate_refund and ₹999. Stop click to estimated first non-silent browser output 5246 ms using AudioContext output timestamp and amplitude threshold 0.005. This is one observation, not an acoustic measurement. No retries. Private screen state and 10.08 second reply WAV excluded from Git.

36 offline Python tests passed at the voice checkpoint, including one-use guard. Chrome keyless layouts and mocked capture passed. Production build passed with LiveKit chunk warning.

## Current handoff · Document AI (product 4 of 10)

**Mock only. No Document AI requests made.** Two one-page English PDFs are in [promise](fixtures/promise.pdf) and [statement](fixtures/statement.pdf). Separate schemas and jobs. Mock field responses give 249900 − 150000 = 99900 paise. The matching rule requires approved status, INR, identical account and reference, CR direction, date coverage and sourced fields at confidence ≥ 0.90. Promise only returns no amount, nodes or draft.

- Offline check with `.venv\Scripts\python documents.py` or use the Document AI mock controls. Browser actions never submit extraction jobs. Synthetic files replace arbitrary uploads.
- Next session must obtain explicit approval for two Basic Extract submissions (₹1/page, estimated ₹2 before tax). Only after approval run `.venv\Scripts\python documents.py --live` once. Uses SARVAM_API_KEY from .env. No automatic retries. Job IDs and responses stay in ignored .cache/doc-ai. Never remove job markers to retry an uncertain submission.
- Verify raw fields, page links, computed balance and promise-only abstention using Cached live extraction. Record actual cost and failures. No paid fallback. Do not push without approval.

44 Python tests passed. Chrome passed both mock paths at 1440, 390 and 320 px. Production build passed with LiveKit chunk warning.
