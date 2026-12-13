import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import MagicMock, patch

from demos import jev, onboarding


class JevTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(jev.CATALOG.read_text(encoding="utf-8"))

    def test_replay_after_restart_preserves_sources_and_skips_scoring(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.sqlite"
            with closing(sqlite3.connect(path)) as db:
                first = jev.search(db, self.data["briefing"], self.data["references"])
            scorer = MagicMock(side_effect=AssertionError("Replay called the scorer"))
            with closing(sqlite3.connect(path)) as db:
                second = jev.search(db, self.data["briefing"], self.data["references"], scorer=scorer)
            self.assertFalse(first["reused"])
            self.assertEqual(second, {**first, "reused": True})
            self.assertEqual(first["selected_count"], 3)
            self.assertEqual(first["references"][0]["source"], self.data["references"][0]["source"])
            self.assertFalse(first["references"][-1]["selected"])

    def test_invalid_classifier_result_is_not_persisted(self):
        with closing(sqlite3.connect(":memory:")) as db:
            scorer = lambda *_: [{"id": "invented", "score": 100, "reason": "Invalid"}]
            with self.assertRaises(ValueError):
                jev.search(db, self.data["briefing"], self.data["references"], scorer=scorer)
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 0)

    def test_sparse_results_require_review(self):
        with closing(sqlite3.connect(":memory:")) as db:
            brief = {**self.data["briefing"], "segmento": "cinema"}
            result = jev.search(db, brief, self.data["references"])
            self.assertTrue(result["needs_review"])

    @patch("demos.jev.urlopen")
    def test_model_adapter_parses_structured_response(self, urlopen):
        expected = jev.offline_scores(self.data["briefing"], self.data["references"])
        payload = {"output": [{"content": [
            {"type": "output_text", "text": json.dumps({"scores": expected})}
        ]}]}
        urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(payload)
        actual = jev.openai_scores(
            self.data["briefing"], self.data["references"], model="example-model", api_key="example"
        )
        self.assertEqual(actual, expected)
        request = urlopen.call_args.args[0]
        body = json.loads(request.data)
        self.assertFalse(body["store"])
        self.assertTrue(body["text"]["format"]["strict"])


class OnboardingTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        onboarding.init(self.db)
        self.first = {
            "external_id": "A", "name": "Café A", "segment": "cafeteria",
            "email": "agenda@example.org",
        }
        self.second = {**self.first, "external_id": "B", "name": "Café B"}

    def test_replay_and_booking_by_code_with_shared_email(self):
        records = [self.first, self.second]
        first = onboarding.import_batch(self.db, "north", "batch", records)
        self.assertEqual(
            onboarding.import_batch(self.db, "north", "batch", records),
            {**first, "reused": True},
        )
        with self.assertRaises(ValueError):
            onboarding.import_batch(self.db, "north", "batch", records[:1])
        code = first["advertisers"][1]["booking_code"]
        self.assertEqual(onboarding.link_booking(self.db, "north", code, "event")["id"], "B")
        self.assertEqual(onboarding.link_booking(self.db, "north", code, "event")["id"], "B")
        second_code = first["advertisers"][0]["booking_code"]
        with self.assertRaises(ValueError):
            onboarding.link_booking(self.db, "north", second_code, "event")
        with self.assertRaises(LookupError):
            onboarding.link_booking(self.db, "south", code, "event")

    def test_conflict_rolls_back_earlier_insert_in_same_batch(self):
        onboarding.import_batch(self.db, "north", "first", [self.first])
        with self.assertRaises(sqlite3.IntegrityError):
            onboarding.import_batch(self.db, "north", "second", [self.second, self.first])
        self.assertEqual(self.db.execute("SELECT external_id FROM advertisers").fetchall(), [("A",)])
        self.assertEqual(self.db.execute("SELECT request_id FROM imports").fetchall(), [("first",)])
