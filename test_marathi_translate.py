import io
import json
import unittest
from unittest.mock import patch

from marathi_translate import translate_case

ANSWER = "PG-1042: ₹2,499 promised, ₹1,500 credited. ₹999 remains outstanding. The records do not explain the delay."
DRAFT = "Please confirm when the remaining ₹999 for PG-1042 will be credited."
MR = "PG-1042: ₹2,499 देण्याचे मान्य केले होते. ₹1,500 जमा झाले. ₹999 बाकी आहेत. नोंदींमध्ये विलंबाचे कारण नाही."
REMINDER = "कृपया उर्वरित ₹999 कधी जमा होतील ते कळवा (PG-1042)."


def reply(text):
    return io.BytesIO(json.dumps({"translated_text": text}).encode())


@patch("marathi_translate.urlopen")
class MarathiTests(unittest.TestCase):
    def test_pair(self, post):
        post.side_effect = [reply(MR), reply(REMINDER)]
        self.assertEqual(translate_case(ANSWER, DRAFT, api_key="mock"), (MR, REMINDER))
        self.assertEqual(post.call_count, 2)
        for call, source in zip(post.call_args_list, (ANSWER, DRAFT)):
            payload = json.loads(call.args[0].data)
            self.assertEqual(payload["target_language_code"], "mr-IN")
            self.assertEqual(payload["input"], source)

    def test_missing_statement(self, post):
        post.return_value = reply("PG-1043: खाते विवरणपत्र द्या.")
        self.assertIsNone(translate_case("PG-1043: Provide the statement.", None, api_key="mock")[1])
        post.assert_called_once()

    def test_reject_changes(self, post):
        for bad in [MR.replace("999", "990"), MR.replace("1042", "1043"),
                    MR + " ₹1", "", ANSWER, MR.replace("₹", ""),
                    MR.replace("2,499", "TEMP").replace("1,500", "2,499").replace("TEMP", "1,500")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                post.return_value = reply(bad)
                translate_case(ANSWER, DRAFT, api_key="mock")

    def test_date(self, post):
        post.return_value = reply("दिनांक 2026-12-24")
        with self.assertRaises(ValueError):
            translate_case("Date 2026-12-25", None, api_key="mock")

    def test_no_retry(self, post):
        post.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            translate_case(ANSWER, DRAFT, api_key="mock")
        post.assert_called_once()
