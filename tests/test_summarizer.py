import unittest

from app import app
from textSummarizer import MAX_INPUT_LENGTH, summarize

ARTICLE = (
    "Public libraries lend tools and books. "
    "Libraries teach workshops on repairing household tools. "
    "The summer calendar starts in June. "
    "Tool lending helps library members finish repairs. "
    "Library volunteers maintain the tools."
)


class SummarizerTests(unittest.TestCase):
    def test_selects_relevant_sentences_in_source_order(self):
        result = summarize(ARTICLE)
        self.assertEqual(result.sentences, (
            "Public libraries lend tools and books.",
            "Tool lending helps library members finish repairs.",
        ))
        self.assertEqual(result.summary_words, 13)
        self.assertGreater(result.reduction_percent, 0)

    def test_length_options_use_a_sentence_budget(self):
        article = ARTICLE + " Residents can borrow equipment with their library cards."
        self.assertEqual([len(summarize(article, length).sentences) for length in (
            "brief", "balanced", "detailed"
        )], [2, 3, 4])

    def test_keeps_abbreviations_decimals_and_quotes_intact(self):
        result = summarize('Dr. Shah said, "The 3.5 km path is open." Picnic areas are closed.', "detailed")
        self.assertEqual(result.sentences, (
            'Dr. Shah said, "The 3.5 km path is open."',
            "Picnic areas are closed.",
        ))

    def test_repeated_sentences_are_removed_from_output(self):
        result = summarize("A garden opened. A garden opened. The library is nearby.", "detailed")
        self.assertEqual(result.sentences, ("A garden opened.", "The library is nearby."))
        self.assertEqual(result.input_words, 10)

    def test_handles_one_sentence_without_punctuation(self):
        result = summarize("  One simple note  ")
        self.assertEqual(result.text, "One simple note")
        self.assertEqual(result.reduction_percent, 0)

    def test_rejects_invalid_input(self):
        for text in ("", "   ", "…!!", None, "a" * (MAX_INPUT_LENGTH + 1)):
            with self.subTest(text=str(text)[:30]), self.assertRaises(ValueError):
                summarize(text)
        for length in ("short", [], True):
            with self.subTest(length=length), self.assertRaises(ValueError):
                summarize("A sentence.", length)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_page_and_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Text Summarizer", response.data)
        for path in ("/static/styles.css", "/static/app.js"):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)

    def test_summary_matches_core_result(self):
        response = self.client.post("/api/summarize", json={"text": ARTICLE})
        expected = summarize(ARTICLE)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "summary": expected.text,
            "sentences": list(expected.sentences),
            "input_words": expected.input_words,
            "summary_words": expected.summary_words,
            "reduction_percent": expected.reduction_percent,
        })

    def test_invalid_requests_return_json_errors(self):
        requests = (
            ({"data": "text"}, 415),
            ({"data": "{invalid", "content_type": "application/json"}, 400),
            ({"json": ["text"]}, 400),
            ({"json": {"text": " "}}, 400),
            ({"json": {"text": "a" * (MAX_INPUT_LENGTH + 1)}}, 400),
            ({"data": "a" * (app.config["MAX_CONTENT_LENGTH"] + 1),
              "content_type": "application/json"}, 413),
        )
        for payload, expected in requests:
            with self.subTest(status=expected):
                response = self.client.post("/api/summarize", **payload)
                self.assertEqual(response.status_code, expected)
                self.assertIn("error", response.get_json())
