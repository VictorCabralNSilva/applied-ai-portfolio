import json
import sqlite3
import unittest

from demos import payment_events


KEY = b"fictional-test-key"


def event(event_id, revision, state):
    return json.dumps({
        "event_id": event_id, "payment_id": "payment-example",
        "revision": revision, "state": state,
    }).encode()


class PaymentEventsTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        payment_events.init(self.db)

    def deliver(self, body):
        signature = payment_events.signature_for(body, KEY)
        return payment_events.receive(self.db, body, signature, KEY)

    def test_signed_deliveries_record_one_event_and_project_latest_state(self):
        first = event("first", 1, "pending")
        self.assertEqual(self.deliver(first), "applied")
        self.assertEqual(self.deliver(first), "duplicate")
        self.assertEqual(self.deliver(event("second", 2, "paid")), "applied")
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT revision, state FROM payments").fetchone(), (2, "paid"))

    def test_out_of_order_delivery_is_recorded_without_regression(self):
        self.assertEqual(self.deliver(event("paid", 2, "paid")), "applied")
        self.assertEqual(self.deliver(event("pending", 1, "pending")), "stale")
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT revision, state FROM payments").fetchone(), (2, "paid"))

    def test_tampered_body_and_malformed_signature_leave_no_records(self):
        signature = payment_events.signature_for(event("example", 1, "pending"), KEY)
        body = event("example", 1, "paid")
        for supplied in (signature, "inválida"):
            with self.assertRaises(PermissionError):
                payment_events.receive(self.db, body, supplied, KEY)
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM payments").fetchone()[0], 0)

    def test_signed_reuse_of_id_or_revision_with_conflicting_body_fails(self):
        self.deliver(event("original", 1, "pending"))
        with self.assertRaisesRegex(ValueError, "Event ID reused"):
            self.deliver(event("original", 2, "paid"))
        with self.assertRaisesRegex(ValueError, "Conflicting snapshots"):
            self.deliver(event("different-id", 1, "paid"))
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT revision, state FROM payments").fetchone(), (1, "pending"))

    def test_projection_failure_rolls_back_event_and_can_be_retried(self):
        self.deliver(event("original", 1, "pending"))
        self.db.execute("""
            CREATE TRIGGER demo_failure BEFORE UPDATE ON payments
            BEGIN
                SELECT RAISE(ABORT, 'simulated projection failure');
            END
        """)
        paid = event("paid", 2, "paid")
        with self.assertRaises(sqlite3.IntegrityError):
            self.deliver(paid)
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT revision, state FROM payments").fetchone(), (1, "pending"))
        self.db.execute("DROP TRIGGER demo_failure")
        self.assertEqual(self.deliver(paid), "applied")

    def test_signed_invalid_payload_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive SQLite integer"):
            self.deliver(event("invalid", True, "paid"))
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 0)
