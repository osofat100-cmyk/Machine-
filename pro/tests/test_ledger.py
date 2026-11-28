#!/usr/bin/env python3
"""
Ledger check (pro/PLAN.md, A2): the cash at the end of a harness run must be rebuilt, to the cent, from the run's
own trade list: 1000 - (bought + cost) + (sold - cost). (During the run the harness also checks every hour that its
local account equals the server's account in cash, in every holding and in total value.)

    python3 pro/tests/test_ledger.py dev      (or: sealed)
"""
import csv
import os
import sys

PRO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(tag):
    cash, costs, n = 1000.0, 0.0, 0
    for r in csv.DictReader(open(os.path.join(PRO, f"{tag}_trades.csv"))):
        d, c = float(r["dollars"]), float(r["cost"])
        cash += (d - c) if r["action"] == "SELL" else -(d + c)
        costs += c
        n += 1
    last = list(csv.DictReader(open(os.path.join(PRO, f"{tag}_hours.csv"))))[-1]
    print(f"{n} trades; cash rebuilt ${cash:.2f}, cash in the run ${float(last['cash']):.2f}; costs ${costs:.2f}")
    assert abs(cash - float(last["cash"])) < 0.01, "the trade list does not rebuild the cash"
    assert abs(float(last["cash"]) + float(last["coins"]) + float(last["spy"]) - float(last["value"])) < 0.02
    print("PASS")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
