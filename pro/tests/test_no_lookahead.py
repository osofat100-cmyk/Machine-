#!/usr/bin/env python3
"""
No-look-ahead check (pro/PLAN.md, A2): change every price after a cut day and run again. Every decision, trade and
dollar up to the cut day must be exactly the same, because the trader may only use days that have ended.

    python3 pro/tests/test_no_lookahead.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import backtest as B  # noqa: E402

COINS = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "BNB-USD", "DOGE-USD", "ADA-USD", "LTC-USD", "LINK-USD", "TRX-USD"]
START, CUT, END = "2024-01-01", "2024-06-30", "2024-12-31"


def scramble(df, rng):
    df = df.astype(float)
    late = df.index > CUT
    f = np.exp(np.cumsum(rng.normal(0, 0.08, late.sum())))
    for col in df.columns:
        if col != "bill":
            df.loc[late, col] = df.loc[late, col].values * (f if col != "volume" else rng.uniform(0.1, 3, late.sum()))
    return df


def main():
    coins, spy = B.load_daily(COINS), B.load_spy()
    a = B.run(coins, spy, START, END, record_weights=True)
    rng = np.random.default_rng(3)
    coins2 = {s: scramble(df, rng) for s, df in coins.items()}
    spy2 = scramble(spy, rng)
    b = B.run(coins2, spy2, START, END, record_weights=True)
    early = a.index <= CUT
    for col in ("value", "cash", "coins", "spy", "costs", "trades"):
        assert (a.loc[early, col].values == b.loc[early, col].values).all(), col
    assert list(a.loc[early, "weights"]) == list(b.loc[early, "weights"]), "targets decided before the cut changed"
    log_a = [x for x in a.attrs["log"] if x[0] <= CUT]
    log_b = [x for x in b.attrs["log"] if x[0] <= CUT]
    assert log_a == log_b and len(log_a) > 100
    assert a["value"].iloc[-1] != b["value"].iloc[-1], "the scramble changed nothing: the test is not testing"
    print(f"{early.sum()} days and {len(log_a)} trades before the cut are identical; after it the runs differ "
          f"(${a['value'].iloc[-1]:.2f} vs ${b['value'].iloc[-1]:.2f})")
    print("PASS")


if __name__ == "__main__":
    main()
