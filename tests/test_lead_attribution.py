import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from demos.lead_attribution import Click, Lead, Sale, attribute_sales, demo


class LeadAttributionTest(unittest.TestCase):
    def setUp(self):
        first = datetime(2026, 4, 1, 15, tzinfo=timezone.utc)
        self.click = Click("agency-a", "click-1", first, "search-fixture")
        self.lead = Lead("agency-a", "lead-1", first + timedelta(days=1), "form-fixture", "click-1")
        self.sale = Sale("agency-a", "sale-1", first + timedelta(days=2), "crm-fixture", "lead-1", True)

    def result(self, *, clicks=None, leads=None, sales=None, window_days=7):
        return attribute_sales(
            [self.click] if clicks is None else clicks,
            [self.lead] if leads is None else leads,
            [self.sale] if sales is None else sales,
            window_days=window_days,
        )["sales"]

    def test_attribution_keeps_trace_and_collapses_exact_replays(self):
        replay = replace(self.click, occurred_at=self.click.occurred_at.astimezone(
            timezone(timedelta(hours=-3)),
        ))
        results = self.result(clicks=[self.click, replay], sales=[self.sale, self.sale])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "attributed")
        self.assertEqual([(row["kind"], row["source"]) for row in results[0]["trace"]], [
            ("click", "search-fixture"), ("lead", "form-fixture"), ("sale", "crm-fixture"),
        ])
        self.assertEqual(results[0]["trace"][0]["occurred_at"], self.click.occurred_at.isoformat())

    def test_matching_ids_never_cross_advertisers(self):
        wrong_advertiser = replace(self.lead, advertiser="agency-b")
        self.assertEqual(self.result(leads=[wrong_advertiser])[0]["status"], "missing_lead")
        results = self.result(clicks=[replace(self.click, advertiser="agency-b")])
        self.assertEqual(results[0]["status"], "missing_click")
        self.assertEqual([row["kind"] for row in results[0]["trace"]], ["lead", "sale"])

    def test_window_includes_the_boundary_and_rejects_old_clicks(self):
        self.assertEqual(self.result(window_days=2)[0]["status"], "attributed")
        self.assertEqual(self.result(window_days=1)[0]["status"], "outside_window")

    def test_bad_order_and_pending_sales_are_unattributed(self):
        late_lead = replace(self.lead, occurred_at=self.sale.occurred_at + timedelta(seconds=1))
        self.assertEqual(self.result(leads=[late_lead])[0]["status"], "invalid_event_order")
        pending = replace(self.sale, confirmed=False)
        self.assertEqual(self.result(sales=[pending])[0]["status"], "sale_not_confirmed")

    def test_conflicting_id_stays_ambiguous_after_further_retries(self):
        conflict = replace(self.click, source="social-fixture")
        results = self.result(clicks=[self.click, conflict, self.click])
        self.assertEqual(results[0]["status"], "ambiguous_click")
        leads = [self.lead, replace(self.lead, click_id="another-click")]
        self.assertEqual(self.result(leads=leads)[0]["status"], "ambiguous_lead")
        sales = [self.sale, replace(self.sale, confirmed=False)]
        self.assertEqual(self.result(sales=sales)[0]["status"], "ambiguous_sale")

    def test_demo_contains_one_complete_path(self):
        result = demo(7)
        self.assertEqual(result["click_to_sale_window_days"], 7)
        self.assertCountEqual([row["status"] for row in result["sales"]], [
            "attributed", "ambiguous_click", "missing_click", "sale_not_confirmed",
        ])
