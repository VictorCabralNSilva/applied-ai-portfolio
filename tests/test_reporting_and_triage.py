import unittest

from demos import media_reporting, request_triage


class ReportingTest(unittest.TestCase):
    def test_metrics_keep_source_and_distinguish_zero_from_missing(self):
        result = media_reporting.summarize(media_reporting.EXAMPLE, "2026-04-01", "2026-04-02")
        search, social = result["sources"]
        self.assertEqual((search["source"], search["cpl_brl"], search["missing_lead_rows"]),
                         ("Search Demo", "20.00", 0))
        self.assertEqual((social["source"], social["spend_brl"], social["missing_lead_rows"]),
                         ("Social Demo", "25.00", 1))
        self.assertIsNone(social["cpl_brl"])

    def test_duplicate_input_fails_and_out_of_period_rows_are_skipped(self):
        row = media_reporting.EXAMPLE[0]
        with self.assertRaises(ValueError):
            media_reporting.summarize([row, row], "2026-04-01", "2026-04-02")
        self.assertEqual(media_reporting.summarize([row], "2026-04-02", "2026-04-02")["sources"], [])


class TriageTest(unittest.TestCase):
    def test_incomplete_or_duplicate_items_keep_their_source_for_review(self):
        result = request_triage.triage(request_triage.EXAMPLE)
        self.assertEqual([item["source"] for item in result["drafts"]], ["meeting-demo/01"])
        self.assertEqual(result["review"], [
            {"source": "meeting-demo/02", "task": "Check the metrics",
             "issues": ["missing owner", "missing or invalid due date"]},
            {"source": "meeting-demo/03", "task": "draft the product brief",
             "issues": ["possible duplicate"]},
        ])
