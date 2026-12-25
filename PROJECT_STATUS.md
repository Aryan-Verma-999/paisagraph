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
| Evidence | Synthetic source details open from the case panel. The PDF path preserves returned confidence, page and bounding-box metadata. | One combined English PDF and one credit. Uploaded results remain under review. No region overlay yet. |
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

We are targeting eight core products. Four have code paths awaiting live verification. None has a recorded live pass in this workspace.

| Product | Status | Proof required |
| --- | --- | --- |
| Saaras v4 | Wired | Transcribe a real Hinglish question and correctly capture a case switch |
| Sarvam 105B-Conversations | Wired | Select the correct allowed operation across multiple turns. Python supplies the amounts. |
| Bulbul v4 Flash | Wired | Speak the correct Hindi answer and stop on interruption |
| Document AI | Wired | Extract the promise and statement credit from a synthetic PDF and open the cited pages |
| Prism | Planned | Classify promise versus acknowledgement and route uncertainty to review |
| Mayura / Sarvam Translate | Planned | Translate answers and drafts while preserving amounts, dates and reference IDs |
| Dictate | Planned | Turn spoken instructions into an editable message without treating the user's statements as verified facts |
| Token Factory | Planned | Use a separate open-weight model to flag unsupported claims in a draft |

**Conditional integrations** depend on access and a demonstrable use case. Managed Voice Agents would provide another conversation channel, Content Studio would dub consent-cleared tutorials, and Cowork would prepare authorized case summaries. LiveKit alone does not establish managed Voice Agents usage.

## What we will build next

The dates below are targets. Move live verification ahead of additional integrations whenever time or credits are constrained.

| Target | Work | Exit criterion |
| --- | --- | --- |
| Dec 25 | Configure server credentials and run real-time voice first. Verify push-to-talk separately. | Capture input, transcript, selected operation, evidence, spoken answer and a successful interruption. Label any fallback explicitly. |
| Dec 26 | Verify Document AI, then extend ingestion across receipts, promises, statements and reimbursement approvals. | Reproduce ₹999 from extracted fields. Remove statement coverage and prove the agent refuses an unsupported claim. |
| Dec 27 | Persist the financial graph and implement multi-credit matching, duplicate protection, identity resolution and playbooks. | Refunds, reimbursements and suspected duplicate charges pass the financial test suite. Replaying a document changes no totals. |
| Dec 28 | Add the four remaining core integrations, multilingual review and accessible source highlighting. | Demonstrate each integration independently. Test Hindi, Tamil, Telugu, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi and Odia before claiming coverage. |
| Dec 29 | Finish security checks, evaluation, browser review, deployment preparation and demo recording. | Reproduce the demo from a clean setup, publish measured results in the project docs and prepare approval-ready submission materials. |

### Target architecture

- **Conversation** — migrate the React/Vite workspace to Next.js and TypeScript with contextual React Flow evidence views. Keep spoken interaction primary and the ledger keyboard-accessible.
- **Financial truth** — PostgreSQL owns transactions, obligations, verified allocations, evidence and audit records. Commit changes and outbox events together. Python owns all arithmetic.
- **Evidence retrieval** — project committed changes into Neo4j. Check the case revision before answering. Fall back to the authoritative ledger or abstain when the graph is stale.
- **Processing** — Celery and Redis coordinate extraction and projection jobs. Keep original documents in private S3-compatible storage. Resume known provider jobs without repeating uncertain billable submissions.
- **Privacy** — authenticate sessions, isolate tenants, restrict tool access, redact logs and expire uploads. Keep the API and token issuer local until those controls pass. Use synthetic records only.

## How we will measure success

| Check | Last recorded result | Remaining work |
| --- | --- | --- |
| Python tests | 15 passed, including the offline worker handoff | Add multi-credit, replay, conflicting-source and tenant-isolation tests |
| Keyless routing | 10 of 10 labeled prompts passed, included in the 15 tests | Measure live tool selection across all attempted turns, including errors |
| Playwright | Text fallback passed at 1440, 390 and 320 px | Test permission denial, interruption, reconnection, keyboard use and reduced motion |
| Frontend build | Passed with a LiveKit bundle-size warning | Check first-load performance and audio startup |
| Live voice and Document AI | Unverified | Record provider versions, sample counts, failures and redacted evidence |

Report microphone-end to first audible reply at p50 and p95 separately from server processing time. Measure interruption stop time, tool accuracy, verified match precision and recall, exact amount accuracy, false positives and correct abstentions. Keep synthetic benchmarks separate from live results.

## Run and review

See the [setup guide](README.md) and [environment template](.env.example). Real-time operation requires `SARVAM_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` on the server. A Sarvam key alone enables the manual voice path. No local `.env` was present at this review.

- [Desktop investigation](output/playwright/voice-case-1440.png) · [Mobile investigation](output/playwright/voice-case-390.png)
- [Design system](DESIGN.md) · [System architecture](docs/PaisaGraph-HLD.svg) · [Combined engineering reference](docs/PaisaGraph-Design.pdf)
- [Editable HLD](docs/PaisaGraph-HLD.drawio) · [Editable LLD](docs/PaisaGraph-LLD.drawio)
- [Financial tools](engine.py) · [API](server.py) · [LiveKit worker](agent.py) · [Document extraction](documents.py)

## Release checklist

- [ ] Prepare the new `paisagraph` repository. The current workspace has no Git history. Document pre-kickoff work accurately and scan for credentials and private files.
- [ ] Keep genuine daily commits and a record of working integrations, tested languages, screenshots and evaluation results.
- [ ] Obtain approval before public pushes, deployment, social posts, progress updates or final submission.
- [ ] Confirm final submission instructions on Discord. The leaderboard update form is separate. The [official FAQ](https://www.sarvam.ai/year-end-hackathon/faq) gives a cutoff of **12:00 AM IST on Dec 30**, making Dec 29 the last full day.