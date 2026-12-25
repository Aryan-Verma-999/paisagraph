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

- **Answers by voice.** Record a question and hear the reply.
- **Shows its evidence.** Open the records behind each amount.
- **Says when it doesn't know.** Without a bank statement it gives no amount and no draft.
- **Drafts a follow-up.** You edit and send it yourself. PaisaGraph cannot send messages or move money.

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
| Document AI extraction | Built, not yet tested live |
| LiveKit real-time voice | Built, not yet tested live |

## Run it

You need Python 3.12, Node 22 and a Sarvam API key. These commands are for Windows PowerShell.

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    npm.cmd ci
    Copy-Item .env.example .env

Add `SARVAM_API_KEY` to `.env`, then start these in two terminals:

    .venv\Scripts\python -m uvicorn server:app --env-file .env --no-access-log
    npm.cmd run dev

Open the localhost URL that Vite prints. Voice calls use Sarvam credits.

## Test

    .venv\Scripts\python -m pytest -q
    npm.cmd test
    npm.cmd run build

Browser tests need Chrome.

## Privacy

Use synthetic data only. Voice and uploaded files are sent to external services when you use those features. Do not expose the development server publicly.

## Design

[Target architecture](docs/PaisaGraph-HLD.svg). The diagram shows the planned design, and not all of it is built.
