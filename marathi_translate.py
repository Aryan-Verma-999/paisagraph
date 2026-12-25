"""Explicit, single-attempt translation of verified English case text."""
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

CACHE = Path(__file__).parent / ".cache" / "translate"
SOURCES = {
    "answer": "PG-1042 (2026-10-18): ₹2,499 was due. ₹1,500 was credited. ₹999 remains unpaid. The records do not explain the delay.",
    "draft": "PG-1042 (2026-10-18): Of the ₹2,499 refund, I received ₹1,500. Please share the status and reference for the remaining ₹999.",
}


def translate(text: str, *, api_key: str, cache=None) -> str:
    if not text.strip() or not api_key.strip():
        raise ValueError("Text and key required")
    request = Request(
        "https://api.sarvam.ai/translate",
        data=json.dumps({
            "input": text,
            "source_language_code": "en-IN",
            "target_language_code": "mr-IN",
            "model": "sarvam-translate:v1",
            "numerals_format": "international",
        }).encode(),
        headers={"Content-Type": "application/json", "api-subscription-key": api_key},
    )
    with urlopen(request, timeout=15) as response:
        raw = response.read()
    if cache:
        cache.write_bytes(raw)
    return validate(text, json.loads(raw).get("translated_text"))


def validate(text, result):
    if not isinstance(result, str) or not re.search("[ऀ-ॿ]", result):
        raise ValueError("Missing Devanagari translation")
    if _facts(text) != _facts(result):
        raise ValueError("Translation changed case details")
    return result


def _facts(text):
    # Compare in order so swapping the promised and credited amounts fails.
    return re.findall(
        r"[A-Za-z]+[-_/]?[0-9][A-Za-z0-9_/-]*|₹\s*\d+(?:[,.]\d+)*|\d+(?:[.,/-]\d+)*|₹",
        text,
    )


def translate_case(answer, draft, *, api_key):
    return (translate(answer, api_key=api_key),
            translate(draft, api_key=api_key) if draft else None)


# Reviewed synthetic translations. Never apply these to other cases or uploads.
REVIEWED = {
    "answer": "PG-1042 (2026-10-18): ₹2,499 देय होते. ₹1,500 जमा झाले. ₹999 अजून बाकी आहेत. नोंदीमध्ये विलंबाचे कारण दिलेले नाही.",
    "draft": "PG-1042 (2026-10-18): ₹2,499 च्या परताव्यापैकी, मला ₹1,500 मिळाले. कृपया उर्वरित ₹999 ची स्थिती आणि संदर्भ सांगा.",
}


def reviewed(name):
    text = validate(SOURCES[name], REVIEWED[name])
    try:
        data = json.loads((CACHE / f"{name}.json").read_bytes())
    except FileNotFoundError:
        return text, "Sarvam Translate · saved example"
    except (OSError, ValueError):
        return text, "Saved example · cache unreadable"
    if not isinstance(data, dict) or data.get("translated_text") != text:
        return text, "Saved example · cache mismatch"
    return text, "Sarvam Translate · cached"
