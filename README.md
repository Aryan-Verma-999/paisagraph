# PaisaGraph

**Ask who owes you money, in Hindi or Hinglish, and see the proof.**

A refund is promised, part of it arrives, and the rest is easy to forget. PaisaGraph matches what you were promised against what reached your bank, tells you what is still outstanding, and shows the records behind the answer.

Built for the Sarvam Year-End Hackathon, track **Save More Money**.

## Example

> **You:** Mera refund abhi tak kyun nahi aaya?
>
> **PaisaGraph:** ₹2,499 में से ₹1,500 वापस आए हैं। ₹999 बाकी हैं। वजह रिकॉर्ड में नहीं है। क्या मैं फॉलो अप ड्राफ्ट बनाऊँ?

The data in this example is synthetic.

## What it does

- **Answers by voice.** Ask a question in Hindi or Hinglish and hear the reply.
- **Shows the total you're owed.** Only verified balances are counted.
- **Matches split refunds.** One refund can arrive as several credits.
- **Asks when unsure.** If a credit could belong to two orders, you choose.
- **Skips duplicates.** Uploading the same credit again doesn't count it twice.
- **Says when it doesn't know.** Without a bank statement it gives no amount and no draft.
- **Drafts a follow-up, in Marathi too.** You edit and send it. PaisaGraph cannot send messages or move money.

## Sarvam products used

| Product | Job in PaisaGraph | Tested live |
| --- | --- | --- |
| Saaras v4 | Hears the question | Yes |
| Sarvam 105B | Picks one allowed operation | Yes |
| Bulbul v4 Flash | Speaks the answer in Hindi | Yes |
| Document AI | Reads the refund promise and bank statement | Yes |
| Translate | Marathi answer and draft text for the demo refund | Yes |


## Synthetic refund ledger

Select **Open refund ledger**. PG-1044 has a ₹2,000 promise, ₹600 and ₹900 credits, and ₹500 outstanding. PG-1042 adds ₹999 for a verified total of ₹1,499. The Document AI example is another view of PG-1042 and is counted only once.

Select PG-1045 or PG-1046. CR-04 has no order reference. Leave it unmatched or explicitly confirm one order. The selected order then contributes ₹600, bringing the total to ₹2,099. Undo restores ₹1,499. The other order and missing-statement case stay excluded. Choices reset on page reload.

Download credits.csv and reimport it. Only the supplied synthetic file is accepted. Stable transaction IDs prevent duplicate allocations even if renamed. The ledger controls run locally without provider calls.

## How it works

    Your voice
      -> Saaras v4        speech to text
      -> Sarvam 105B      picks one allowed operation
      -> NetworkX graph   links promise, credit and evidence
      -> Python           calculates in integer paise
      -> Bulbul v4 Flash  speaks the answer

The model never calculates money.

## Status

| Part | State |
| --- | --- |
| Push-to-talk with Saaras, Sarvam 105B and Bulbul | Tested live |
| Refund and missing-statement cases | Working on synthetic data |
| Document AI extraction | Tested live on two synthetic PDFs, 15/15 fields matched |
| LiveKit real-time voice | Built, not yet tested live |

## Run it

You need Python 3.12, Node 22 and a Sarvam API key. These commands are for Windows PowerShell.

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    npm.cmd ci
    if (!(Test-Path .env)) { Copy-Item .env.example .env }

Add `SARVAM_API_KEY` to `.env`, then start these in two terminals:

    .venv\Scripts\python -m uvicorn server:app --env-file .env --no-access-log
    npm.cmd run dev

Open the localhost URL that Vite prints. Choose Push-to-talk for spoken answers. Voice and model-backed text use Sarvam credits.

For free local testing, omit the key and start the API without `--env-file .env`. Select Document AI → Mock extraction and compare Promise + statement with Promise only. Cached live extraction needs private local results that are excluded from Git.

## Project timeline

The React interface, Python graph, API, worker, document adapter, tests and early diagrams existed on Dec 24. Git history begins Dec 25 with that prototype. Dec 25 work included case safeguards, voice timing and live verification using synthetic cases.

## Test

    .venv\Scripts\python -m pytest -q
    npm.cmd test
    npm.cmd run build

Browser tests need Chrome.

## Privacy

Use synthetic data only. Live speech and extraction requests send audio or synthetic PDFs to Sarvam. Do not expose the development server publicly.

## Design

[Target architecture](docs/PaisaGraph-HLD.svg). The diagram shows the planned design, and not all of it is built.
