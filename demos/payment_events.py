"""Receive signed payment-state snapshots from a fictional provider."""

import hashlib
import hmac
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass


STATES = {"pending", "paid", "refunded", "failed"}


@dataclass(frozen=True)
class Event:
    event_id: str
    payment_id: str
    revision: int
    state: str


def signature_for(body: bytes, signing_key: bytes) -> str:
    return hmac.new(signing_key, body, hashlib.sha256).hexdigest()


def read_event(body: bytes) -> Event:
    try:
        values = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Expected a JSON payment event") from error
    if not isinstance(values, dict) or values.keys() != {"event_id", "payment_id", "revision", "state"}:
        raise ValueError("Expected event_id, payment_id, revision and state")
    for field in ("event_id", "payment_id"):
        if not isinstance(values[field], str) or not values[field].strip():
            raise ValueError(f"{field} must be a nonempty string")
    if type(values["revision"]) is not int or not 0 < values["revision"] < 2**63:
        raise ValueError("Revision must be a positive SQLite integer")
    if not isinstance(values["state"], str) or values["state"] not in STATES:
        raise ValueError("Unknown payment state")
    return Event(**values)


def init(db: sqlite3.Connection) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            payment_id TEXT NOT NULL,
            revision INTEGER NOT NULL,
            body_hash TEXT NOT NULL,
            UNIQUE (payment_id, revision)
        );
        CREATE TABLE IF NOT EXISTS payments (
            payment_id TEXT PRIMARY KEY,
            revision INTEGER NOT NULL,
            state TEXT NOT NULL
        );
    """)


def receive(
    db: sqlite3.Connection, body: bytes, signature: str, signing_key: bytes
) -> str:
    """Authenticate the exact bytes and apply the latest upstream snapshot."""
    expected = signature_for(body, signing_key).encode("ascii")
    if not hmac.compare_digest(expected, signature.encode("utf-8")):
        raise PermissionError("Invalid event signature")
    event = read_event(body)
    body_hash = hashlib.sha256(body).hexdigest()

    with db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT body_hash FROM events WHERE event_id = ?", (event.event_id,)
        ).fetchone()
        if previous is not None:
            if previous[0] != body_hash:
                raise ValueError("Event ID reused with a different body")
            return "duplicate"

        same_revision = db.execute(
            "SELECT event_id FROM events WHERE payment_id = ? AND revision = ?",
            (event.payment_id, event.revision),
        ).fetchone()
        if same_revision is not None:
            raise ValueError("Conflicting snapshots for the same payment revision")

        db.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?)",
            (event.event_id, event.payment_id, event.revision, body_hash),
        )
        applied = db.execute(
            """INSERT INTO payments VALUES (?, ?, ?)
               ON CONFLICT (payment_id) DO UPDATE
                 SET revision = excluded.revision, state = excluded.state
               WHERE excluded.revision > payments.revision""",
            (event.payment_id, event.revision, event.state),
        ).rowcount
    return "applied" if applied else "stale"


def main() -> None:
    signing_key = b"fictional-demo-key"
    payment_id = "payment-example"
    snapshots = [
        ("example-paid", 2, "paid"),
        ("example-pending", 1, "pending"),
        ("example-paid", 2, "paid"),
        ("example-refunded", 3, "refunded"),
    ]
    outcomes = []
    with closing(sqlite3.connect(":memory:")) as db:
        init(db)
        for event_id, revision, state in snapshots:
            body = json.dumps({
                "event_id": event_id, "payment_id": payment_id,
                "revision": revision, "state": state,
            }).encode()
            outcome = receive(db, body, signature_for(body, signing_key), signing_key)
            outcomes.append({"event_id": event_id, "outcome": outcome})
        revision, state = db.execute(
            "SELECT revision, state FROM payments WHERE payment_id = ?", (payment_id,)
        ).fetchone()
        event_count = db.execute("SELECT count(*) FROM events").fetchone()[0]
    print(json.dumps({
        "payment": {"payment_id": payment_id, "revision": revision, "state": state},
        "events_recorded": event_count,
        "deliveries": outcomes,
    }, indent=2))


if __name__ == "__main__":
    main()
