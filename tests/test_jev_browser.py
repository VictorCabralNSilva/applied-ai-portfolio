import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from demos import jev, jev_browser


class JevShowcaseTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((jev_browser.DOCS / "jev-data.json").read_text(encoding="utf-8"))

    def test_public_fixture_is_complete_and_comparable(self):
        self.assertEqual(self.data["criteria"], jev.CRITERIA)
        self.assertEqual(self.data["threshold"], jev.THRESHOLD)
        for case in self.data["cases"]:
            with self.subTest(case=case["id"]):
                model = jev.rank(case["briefing"], self.data["catalog"], lambda *_: case["scores"])
                offline = jev.rank(case["briefing"], self.data["catalog"], jev.offline_scores)
                self.assertEqual(len(model), len(self.data["catalog"]))
                self.assertNotEqual([row["id"] for row in model], [row["id"] for row in offline])
                self.assertTrue(all(row["source"].startswith("https://example.org/") for row in model))

    @patch("demos.jev_browser.jev.openai_scores")
    def test_live_endpoint_checks_origin_reuses_result_and_serves_offline_site(self, live):
        live.return_value = self.data["cases"][0]["scores"]
        with tempfile.TemporaryDirectory() as directory:
            handler = jev_browser.make_handler(
                self.data, model="test-model", api_key="fixture", database=Path(directory) / "test.sqlite",
            )
            with jev_browser.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                thread = Thread(target=server.serve_forever)
                thread.start()
                origin = f"http://127.0.0.1:{server.server_port}"
                try:
                    with urlopen(origin, timeout=3) as response:
                        self.assertIn(b"jev-app.mjs", response.read())
                    with urlopen(origin + "/jev-app.mjs", timeout=3) as response:
                        self.assertIn("javascript", response.headers.get_content_type())
                    with self.assertRaises(HTTPError) as blocked:
                        self.post(origin, b'{"case":"cafe-local"}', "http://example.org")
                    self.assertEqual(blocked.exception.code, 403)
                    blocked.exception.close()
                    data = b'{"case":"cafe-local"}'
                    first = self.post(origin, data, origin)
                    second = self.post(origin, data, origin)
                    self.assertFalse(first["reused"])
                    self.assertEqual(second, {**first, "reused": True})
                    live.assert_called_once()
                finally:
                    server.shutdown()
                    thread.join()

    @staticmethod
    def post(origin, data, request_origin):
        request = Request(
            origin + "/api/compare", data=data,
            headers={"Origin": request_origin, "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=3) as response:
            return json.load(response)
