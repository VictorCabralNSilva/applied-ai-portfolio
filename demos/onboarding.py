"""Cadastro em lote e vínculo de reservas para agências fictícias."""

import argparse
import json
import sqlite3
import uuid
from contextlib import closing


def init(db):
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS advertisers (
            agency TEXT NOT NULL, external_id TEXT NOT NULL, name TEXT NOT NULL,
            email TEXT NOT NULL, segment TEXT NOT NULL, booking_code TEXT NOT NULL,
            PRIMARY KEY (agency, external_id), UNIQUE (agency, booking_code)
        );
        CREATE TABLE IF NOT EXISTS imports (
            agency TEXT NOT NULL, request_id TEXT NOT NULL, payload TEXT NOT NULL,
            result TEXT NOT NULL, PRIMARY KEY (agency, request_id)
        );
        CREATE TABLE IF NOT EXISTS bookings (
            agency TEXT NOT NULL, booking_code TEXT NOT NULL, event_id TEXT NOT NULL,
            PRIMARY KEY (agency, event_id), UNIQUE (agency, booking_code),
            FOREIGN KEY (agency, booking_code) REFERENCES advertisers (agency, booking_code)
        );
    """)


def import_batch(db, agency, request_id, advertisers):
    if not agency.strip() or not request_id.strip() or not advertisers:
        raise ValueError("Informe agência, identificador da solicitação e pelo menos um anunciante.")
    required = {"external_id", "name", "email", "segment"}
    for row in advertisers:
        if row.keys() != required or any(
            not isinstance(value, str) or not value.strip() for value in row.values()
        ):
            raise ValueError("Cada anunciante precisa de identificador, nome, e-mail e segmento.")
    if len({row["external_id"] for row in advertisers}) != len(advertisers):
        raise ValueError("O lote contém identificadores repetidos.")
    payload = json.dumps(advertisers, sort_keys=True)
    with db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT payload, result FROM imports WHERE agency = ? AND request_id = ?",
            (agency, request_id),
        ).fetchone()
        if previous:
            if previous[0] != payload:
                raise ValueError("O mesmo identificador de solicitação já foi usado com outros dados.")
            return {"reused": True, "advertisers": json.loads(previous[1])}
        result = []
        for row in advertisers:
            code = uuid.uuid4().hex
            db.execute(
                "INSERT INTO advertisers VALUES (?, ?, ?, ?, ?, ?)",
                (agency, row["external_id"], row["name"], row["email"], row["segment"], code),
            )
            result.append({"id": row["external_id"], "booking_code": code})
        db.execute(
            "INSERT INTO imports VALUES (?, ?, ?, ?)",
            (agency, request_id, payload, json.dumps(result)),
        )
    return {"reused": False, "advertisers": result}


def link_booking(db, agency, code, event_id):
    if not event_id.strip():
        raise ValueError("Informe o identificador do evento.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        advertiser = db.execute(
            """SELECT external_id, name, segment FROM advertisers
               WHERE agency = ? AND booking_code = ?""",
            (agency, code),
        ).fetchone()
        if advertiser is None:
            raise LookupError("Código de reserva não encontrado nesta agência.")
        db.execute(
            """INSERT INTO bookings VALUES (?, ?, ?)
               ON CONFLICT (agency, event_id) DO NOTHING""",
            (agency, code, event_id),
        )
        linked = db.execute(
            "SELECT booking_code FROM bookings WHERE agency = ? AND event_id = ?",
            (agency, event_id),
        ).fetchone()
        if linked[0] != code:
            raise ValueError("O evento já está vinculado a outro anunciante.")
    return {"id": advertiser[0], "name": advertiser[1], "segment": advertiser[2], "event_id": event_id}


def demo(db):
    init(db)
    agency_a, agency_b = "agencia-aurora", "agencia-horizonte"
    batch = [
        {"external_id": "A01", "name": "Café Exemplo A", "email": "agenda@example.org", "segment": "cafeteria"},
        {"external_id": "A02", "name": "Loja Exemplo B", "email": "agenda@example.org", "segment": "varejo"},
    ]
    imported = import_batch(db, agency_a, "lote-01", batch)
    replay = import_batch(db, agency_a, "lote-01", batch)
    import_batch(db, agency_b, "lote-01", batch[:1])
    code = imported["advertisers"][1]["booking_code"]
    linked = link_booking(db, agency_a, code, "evento-ficticio")
    try:
        link_booking(db, agency_b, code, "evento-ficticio")
    except LookupError:
        cross_agency_blocked = True
    else:
        cross_agency_blocked = False
    return {
        "advertisers_imported": len(imported["advertisers"]),
        "replay_reused_same_ids_and_codes": replay["reused"]
        and replay["advertisers"] == imported["advertisers"],
        "booking": linked,
        "cross_agency_blocked": cross_agency_blocked,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=":memory:")
    args = parser.parse_args()
    with closing(sqlite3.connect(args.db)) as db:
        print(json.dumps(demo(db), indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
