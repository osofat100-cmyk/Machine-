#!/usr/bin/env python3
"""
No-look-ahead check (pro/PLAN.md, A2): change every price after a cut day and run again. Every decision, trade and
dollar up to the cut day must be exactly the same, because the trader may only use days that have ended. Done for
three cut days (a Sunday that is a month end, a Wednesday mid-month, a Friday) and for both ways of choosing the
coins (the monthly pick, and a frozen list as in the sealed run).

    python3 pro/tests/test_no_lookahead.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import backtest as B  # noqa: E402

COINS = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "BNB-USD", "DOGE-USD", "ADA-USD", "LTC-USD", "LINK-USD", "TRX-USD"]
START, END = "2024-01-01", "2024-12-31"
CUTS = ["2024-06-30", "2024-08-14", "2024-10-18"]


def scramble(df, cut, rng):
    df = df.astype(float)
    late = df.index > cut
    f = np.exp(np.cumsum(rng.normal(0, 0.08, late.sum())))
    for col in df.columns:
        if col != "bill":
            df.loc[late, col] = df.loc[late, col].values * (f if col != "volume" else rng.uniform(0.1, 3, late.sum()))
    return df


def main():
    coins, spy = B.load_daily(COINS), B.load_spy()
    for label, kw in (("monthly pick", {}), ("frozen list", {"freeze": ("2023-12-31", COINS)})):
        a = B.run(coins, spy, START, END, record_weights=True, **kw)
        for cut in CUTS:
            rng = np.random.default_rng(3)
            b = B.run({s: scramble(df, cut, rng) for s, df in coins.items()}, scramble(spy, cut, rng), START, END,
                      record_weights=True, **kw)
            early = a.index <= cut
            for col in ("value", "cash", "coins", "spy", "costs", "trades"):
                assert (a.loc[early, col].values == b.loc[early, col].values).all(), (label, cut, col)
            assert list(a.loc[early, "weights"]) == list(b.loc[early, "weights"]), (label, cut, "targets changed")
            log_a = [x for x in a.attrs["log"] if x[0] <= cut]
            log_b = [x for x in b.attrs["log"] if x[0] <= cut]
            assert log_a == log_b and len(log_a) > 100, (label, cut)
            assert a["value"].iloc[-1] != b["value"].iloc[-1], "the scramble changed nothing: the test is not testing"
            print(f"{label}, cut {cut}: {early.sum()} days and {len(log_a)} trades before the cut are identical; "
                  f"after it the runs differ (${a['value'].iloc[-1]:.2f} vs ${b['value'].iloc[-1]:.2f})")
    print("PASS")


if __name__ == "__main__":
    main()
