#!/usr/bin/env python3
"""Generate realistic e-commerce logs (CSV + JSON) for the ELK mini-project.

Uses Faker when available; falls back to the standard library so the script
can also run on a machine without the Python dependencies installed.
"""
import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from faker import Faker

    fake = Faker("fr_FR")
    HAS_FAKER = True
except ImportError:  # pragma: no cover - fallback for local testing
    fake = None
    HAS_FAKER = False

FIELDS = [
    "@timestamp", "log_type", "level", "service", "message", "order_id",
    "user_id", "product_id", "payment_method", "amount", "status_code",
    "response_time_ms", "event", "fraud_score", "client_ip", "file_id",
]

LOG_TYPES = ["transaction", "error", "navigation", "performance", "fraud"]
SERVICES = ["payment-api", "checkout", "cart-api", "catalog", "auth", "search-api"]
LEVELS = ["INFO", "INFO", "INFO", "WARN", "ERROR"]
EVENTS = ["payment_ok", "payment_failed", "order_created", "cart_abandoned",
          "page_view", "add_to_cart", "slow_query", "suspicious_payment"]
PAYMENTS = ["card", "paypal", "apple_pay", "bank_transfer"]


def rid(prefix):
    if HAS_FAKER:
        return f"{prefix}-{fake.random_number(digits=5, fix_len=True)}"
    return f"{prefix}-{random.randint(10000, 99999)}"


def ip():
    return fake.ipv4() if HAS_FAKER else ".".join(str(random.randint(1, 254)) for _ in range(4))


def sentence():
    return fake.sentence(nb_words=8) if HAS_FAKER else "Evenement applicatif simule"


def make_log(index, start, file_id):
    ts = start + timedelta(seconds=index * random.randint(1, 20))
    log_type = random.choice(LOG_TYPES)
    level = random.choice(LEVELS) if log_type != "transaction" else "INFO"
    if log_type == "fraud":
        level = "WARN"
        fraud_score = round(random.uniform(0.7, 1.0), 3)
    else:
        fraud_score = round(random.uniform(0.0, 0.4), 3)
    status = 500 if log_type == "error" or level == "ERROR" else 200
    event = random.choice(EVENTS)
    service = random.choice(SERVICES)
    return {
        "@timestamp": ts.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "log_type": log_type,
        "level": level,
        "service": service,
        "message": f"{event} - {sentence()}",
        "order_id": rid("ORD") if log_type == "transaction" else "",
        "user_id": rid("USR"),
        "product_id": rid("PRD"),
        "payment_method": random.choice(PAYMENTS),
        "amount": round(random.uniform(10, 500), 2),
        "status_code": status,
        "response_time_ms": random.randint(40, 1500),
        "event": event,
        "fraud_score": fraud_score,
        "client_ip": ip(),
        "file_id": file_id,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-n", "--count", type=int, default=200, help="nombre de logs à générer")
    parser.add_argument("-o", "--outdir", default="data", help="dossier de sortie")
    parser.add_argument("--file-id", default="ELK-14", help="identifiant du fichier source")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    start = datetime.now(timezone.utc) - timedelta(minutes=args.count)

    logs = [make_log(i, start, args.file_id) for i in range(args.count)]

    csv_path = outdir / "logs_transactions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(logs)

    json_path = outdir / "logs_events.json"
    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(logs, fh, ensure_ascii=False, indent=2)

    print(f"Faker disponible : {HAS_FAKER}")
    print(f"CSV  : {csv_path} ({len(logs)} lignes)")
    print(f"JSON : {json_path} ({len(logs)} objets)")


if __name__ == "__main__":
    main()
