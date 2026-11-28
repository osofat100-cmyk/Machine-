#!/usr/bin/env python3
"""
Check A3 (pro/PLAN.md): the hourly-server harness and the daily simulator, fed the same daily closes, must give the
same money every day. Needs data/dev and a finished `python3 pro/harness.py dev` (pro/dev_hours.csv).

    python3 pro/tests/test_same_answer.py
"""
import csv
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PRO = os.path.dirname(HERE)
ROOT = os.path.dirname(PRO)
sys.path.insert(0, PRO)
import backtest as B  # noqa: E402
import harness as H  # noqa: E402

HOURLY = os.path.join(ROOT, "data", "dev", "hourly")


def coin_days(sym, first):
    """Daily bars of a coin as the server would hand them out: close = last close known at the end of the 23:00
    hour; open = the 00:00 bar's open (the last close if that bar is missing); open1 = the same for 01:00."""
    d = pd.read_csv(os.path.join(HOURLY, "crypto_1h", f"{sym}.csv"))
    last, rows, day = None, {}, None
    for t, o, c in zip(d["time"], d["open"], d["close"]):
        if t[:10] != day:
            day = t[:10]
            rows[day] = {"open": o if t[11:] == "00:00" else last, "open1": None, "close": c, "volume": 0.0}
            if t[11:] == "01:00":
                rows[day]["open1"] = o
        if t[11:] == "01:00":
            rows[day]["open1"] = o
        elif t[11:] > "01:00" and rows[day]["open1"] is None:
            rows[day]["open1"] = last
        rows[day]["close"] = c
        last = c
    out = pd.DataFrame.from_dict(rows, orient="index")
    return out[out.index >= first]


def spy_days(first):
    d = pd.read_csv(os.path.join(HOURLY, "stocks_1h", "SPY.csv"))
    d["date"] = d["time"].str[:10]
    g = d.groupby("date")
    out = pd.DataFrame({"open": g["open"].first(), "close": g["close"].last()})
    return out[out.index >= first]


def main():
    cfg = H.RUNS["dev"]
    res = json.load(open(os.path.join(PRO, "dev_result.json")))
    universe, hist_end, start = res["universe"], cfg["hist_end"], cfg["start_at"][:10]
    first = cfg["env"]["START"][:10]
    daily = B.load_daily(universe)
    coins, first_open = {}, {}
    for s in universe:
        h = coin_days(s, first)
        old = daily[s][daily[s].index <= hist_end][["open", "close", "volume"]]
        coins[s] = pd.concat([old, h[["open", "close", "volume"]]])
        first_open[s] = h.loc[start, "open1"]
    sig, bill = H.spy_history(hist_end)
    spy_old = B.load_spy()
    spy_old = spy_old[spy_old.index <= hist_end]
    old = pd.DataFrame({"open": sig, "close": sig, "sig": sig, "bill": bill}, index=spy_old.index)
    new = spy_days(first)
    new["sig"], new["bill"] = new["close"], bill[-1]
    spy = pd.concat([old, new[["open", "close", "sig", "bill"]]])
    last_day = max(df.index[-1] for df in coins.values())
    r = B.run(coins, spy, start, last_day, freeze=(cfg["pick_day"], universe), first_open=first_open)
    hours = {row["time"]: float(row["value"]) for row in csv.DictReader(open(os.path.join(PRO, "dev_hours.csv")))}
    worst, n = 0.0, 0
    for day, v in r["value"].items():
        hv = hours.get(f"{day} 23:00")
        if hv is None:
            continue
        worst, n = max(worst, abs(hv - v)), n + 1
    print(f"days compared: {n}; harness final ${hours[max(hours)]:.2f}, daily simulator final ${r['value'].iloc[-1]:.2f}; "
          f"largest difference on any day: ${worst:.4f}")
    assert n > 150 and worst < 0.01, "the two simulators disagree"
    print("PASS: same money every day, to the cent")


if __name__ == "__main__":
    main()
