#!/usr/bin/env python3
"""
PEARL for the hourly server: rewrites the BigONE hourly file (data/PEARL-USDT_hour1.csv, 25 Jun - 20 Nov 2026, not
part of the sealed data) into the server's hourly layout, as one extra coin called PEARL-USD.

    python3 mixed/pearl_data.py -> data/pearl/PEARL-USD.csv
Then start mixed/hourly_server.py with EXTRA=data/pearl to add it to the coins it hands out.
"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "PEARL-USDT_hour1.csv")
OUT = os.path.join(ROOT, "data", "pearl")


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = list(csv.DictReader(open(SRC)))
    with open(os.path.join(OUT, "PEARL-USD.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "open", "high", "low", "close", "volume"])
        for r in rows:
            w.writerow([r["time"][:10] + " " + r["time"][11:16], r["open"], r["high"], r["low"], r["close"], r["volume"]])
    print(f"PEARL-USD: {len(rows)} hours, {rows[0]['time']} .. {rows[-1]['time']}")


if __name__ == "__main__":
    main()
