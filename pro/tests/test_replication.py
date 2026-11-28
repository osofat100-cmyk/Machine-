#!/usr/bin/env python3
"""
Check A1 (pro/PLAN.md): our rules must reproduce Table 1 of Zarattini, Pagani & Barbon (2025) for Bitcoin,
1 Jan 2015 - 19 Mar 2025, in the paper's own accounting (weight at the close earns the next day's return, no costs).

    python3 pro/tests/test_replication.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import backtest as B  # noqa: E402
import strategy as S  # noqa: E402

PAPER = {5: (36, 19, 1.66, 25), 10: (32, 18, 1.55, 27), 20: (34, 18, 1.60, 26), 30: (34, 19, 1.61, 24),
         60: (28, 19, 1.30, 19), 90: (27, 20, 1.20, 24), 150: (21, 20, 0.99, 29), 250: (25, 20, 1.13, 33),
         360: (29, 20, 1.28, 34), "Combo": (30, 17, 1.58, 19)}     # CAGR %, volatility %, Sharpe, worst fall %


def table():
    c = B.load_daily(["BTC-USD"])["BTC-USD"]["close"]
    c.index = pd.to_datetime(c.index)
    c = c.asfreq("D").ffill()
    ret = c.pct_change()
    size = pd.Series([S.coin_weight(1.0, S.coin_vol(list(c.values[:i + 1]))) for i in range(len(c))], index=c.index)

    def stats(r):
        r = r["2015-01-01":"2025-03-19"].dropna()
        eq = (1 + r).cumprod()
        return (100 * (eq.iloc[-1] ** (365 / len(r)) - 1), 100 * r.std(ddof=1) * np.sqrt(365),
                r.mean() / r.std(ddof=1) * np.sqrt(365), -100 * (eq / eq.cummax() - 1).min())

    out, weights = {}, []
    for n in S.LOOKBACKS:
        w = size * pd.Series(S.donchian_path(c.values, n), index=c.index)
        weights.append(w)
        out[n] = stats(w.shift(1) * ret)
    out["Combo"] = stats((sum(weights) / len(weights)).shift(1) * ret)
    return out


def main():
    ours = table()
    print("rule     ours: growth  vol  Sharpe  worst fall | paper")
    for k, v in ours.items():
        print(f"{str(k):>5}    {v[0]:9.1f}% {v[1]:4.1f}% {v[2]:6.2f} {v[3]:9.1f}%  | {PAPER[k]}")
        assert abs(v[0] - PAPER[k][0]) <= 3 and abs(v[1] - PAPER[k][1]) <= 1.5 and abs(v[3] - PAPER[k][3]) <= 3, k
        assert abs(v[2] - PAPER[k][2]) <= 0.20, k
    c = ours["Combo"]
    assert abs(c[2] - 1.58) <= 0.20 and abs(c[3] - 19) <= 6            # the plan's pass mark
    print("PASS: every row within 3 points of growth, 1.5 of volatility, 0.20 of Sharpe and 3 of worst fall")


if __name__ == "__main__":
    main()
