#!/usr/bin/env python3
"""
Development evidence for the professional-grade trader (pro/PLAN.md, E1 - E3). Uses data/dev only (ends 17 Aug 2026).

  E1  after-publication test, 20 Mar 2025 - 17 Aug 2026 (data the crypto paper never saw)
  E2  long history from 2016: yearly results, 95% ranges (stationary bootstrap), random-timing test
  E3  sensitivity table (shown, never used to choose settings)

    python3 pro/evaluate.py -> pro/dev_results.json, pro/dev_long_report.md, pro/dev_long_chart.png
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.append(os.path.join(ROOT, "ml_etf"))               # after pro/, which has its own strategy.py and account.py
import backtest as B  # noqa: E402
import strategy as S  # noqa: E402
import stats as ST  # noqa: E402  (ml_etf/stats.py: stationary bootstrap, probabilistic Sharpe ratio)

E1 = ("2025-03-20", "2026-08-17")
E2 = ("2016-01-01", "2026-08-17")
YEAR = 365


def sharpe(r):
    r = np.asarray(r, dtype=float)
    sd = r.std(ddof=1)
    return 0.0 if sd == 0 else float(r.mean() / sd * np.sqrt(YEAR))


def summary(value):
    """Plain statistics of a daily value series that starts at $1,000 before its first day."""
    v = np.concatenate([[1000.0], np.asarray(value, dtype=float)])
    r = v[1:] / v[:-1] - 1
    peak = np.maximum.accumulate(v)
    return {"end": round(float(v[-1]), 2), "growth_per_year": float((v[-1] / 1000.0) ** (YEAR / len(r)) - 1),
            "volatility": float(r.std(ddof=1) * np.sqrt(YEAR)), "sharpe": sharpe(r),
            "worst_fall": float((v / peak - 1).min()), "days": int(len(r))}


def hold(prices, start, end):
    """$1,000 put into one price series at the open of `start` and held; daily values on the calendar."""
    cal = list(B.days(start, end))
    p = prices["close"].reindex(cal).ffill()
    first = prices["open"].reindex(cal).bfill().iloc[0]
    return (1000.0 / 1.0005 / first * p).bfill()


def hold_basket(coins, picks, start, end):
    cal = list(B.days(start, end))
    out = pd.Series(0.0, index=cal)
    for s in picks:
        out += hold(coins[s], start, end) / len(picks)
    return out


def pick_before(coins, start):
    """The 20 coins the paper's rule would pick at the last month end before `start`."""
    month_end = (pd.Timestamp(start).replace(day=1) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    data = {}
    for s, df in coins.items():
        d = df[df.index <= month_end]
        if len(d):
            cal = list(B.days(d.index[0], month_end))
            c = d["close"].reindex(cal).ffill()
            v = d["volume"].reindex(cal).fillna(0.0)
            data[s] = {"closes": list(c), "volumes": list(v)}
    return S.pick_universe(data)


def random_timing(run, coins, spy, reps=1000, seed=0):
    """Random-timing test. The run's daily target weights, earning the next day's close-to-close return (no costs),
    against the same weights shifted in time: each holding's weight history is rotated by a random number of days
    inside the period that holding has prices. The shifted versions keep how much of each thing is held on average
    and for how long; only the timing is destroyed. p = share of shifts that earn at least as much."""
    cal = list(run.index)
    w = pd.DataFrame(list(run["weights"]), index=cal).fillna(0.0)
    rets = {}
    for s in w.columns:
        if s == "SPY":
            p = spy["sig"].reindex(sorted(set(spy.index) | set(cal))).ffill().reindex(cal)
        else:
            p = coins[s]["close"].reindex(sorted(set(coins[s].index) | set(cal))).ffill().reindex(cal)
        rets[s] = p.pct_change().shift(-1)                   # the return earned on the weight set at this close
    R = pd.DataFrame(rets).reindex(columns=w.columns).replace([np.inf, -np.inf], np.nan)   # a zero price is no price
    live = R.notna().values
    Rv, Wv = R.fillna(0.0).values, w.values
    actual = (Wv * Rv).sum(axis=1)
    rng = np.random.default_rng(seed)
    means, sharpes = [], []
    for _ in range(reps):
        tau = int(rng.integers(30, len(cal) - 30))
        port = np.zeros(len(cal))
        for j in range(Wv.shape[1]):
            idx = np.where(live[:, j])[0]
            if len(idx) < 2:
                continue
            port[idx] += np.roll(Wv[idx, j], tau % len(idx)) * Rv[idx, j]
        means.append(port.mean())
        sharpes.append(sharpe(port))
    return {"actual_growth_per_year": float(actual.mean() * YEAR),
            "typical_shifted_growth_per_year": float(np.median(means) * YEAR),
            "p_profit": float((1 + sum(m >= actual.mean() for m in means)) / (1 + reps)),
            "p_sharpe": float((1 + sum(x >= sharpe(actual) for x in sharpes)) / (1 + reps)),
            "actual_sharpe": sharpe(actual), "typical_shifted_sharpe": float(np.median(sharpes))}


def variants(coins, spy, start, end):
    """E3: one change at a time. Shown only; the locked settings are the published ones whatever this says."""
    rows = {}

    def add(name, **kw):
        s_coins, s_spy = kw.pop("coins", coins), kw.pop("spy", spy)
        r = B.run(s_coins, s_spy, start, end, **kw)
        rows[name] = dict(summary(r["value"]), costs=round(float(r["costs"].iloc[-1]), 2),
                          trades=int(r["trades"].iloc[-1]),
                          invested=float(((r["coins"] + r["spy"]) / r["value"]).mean()))

    add("as planned (cost 0.05%)")
    for c in (0.0, 0.001, 0.0025, 0.005, 0.01):
        add(f"cost {100 * c:.2f}% per trade", cost=c)
    add("coins program only", spy=None)
    add("stock program only", use_coins=False)
    add("Bitcoin only, whole account (paper Table 1)", spy=None, only=["BTC-USD"], slots=1)
    for b in (5, 10, 30):
        add(f"{b} coins", slots=b)
    add("no 20% band", band=0.0)
    add("decisions one day late", delay=1)
    keep = S.LOOKBACKS
    try:
        S.LOOKBACKS = (5, 10, 20, 30)
        add("short rules only (5-30 days)")
        S.LOOKBACKS = (60, 90, 150, 250, 360)
        add("long rules only (60-360 days)")
    finally:
        S.LOOKBACKS = keep
    return rows


def main():
    coins, spy = B.load_daily(), B.load_spy()
    out = {}
    # ---- E1: after publication ----
    a, b = E1
    run1 = B.run(coins, spy, a, b, record_weights=True)
    picks = pick_before(coins, a)
    e1 = {"Pro": dict(summary(run1["value"]), costs=round(float(run1["costs"].iloc[-1]), 2),
                      invested=float(((run1["coins"] + run1["spy"]) / run1["value"]).mean())),
          "Holding Bitcoin": summary(hold(coins["BTC-USD"], a, b)),
          "Holding SPY (with dividends)": summary(hold(spy, a, b)),
          "Holding the 20 picked coins": summary(hold_basket(coins, picks, a, b))}
    r1 = np.diff(np.concatenate([[1000.0], run1["value"].values])) / np.concatenate([[1000.0], run1["value"].values[:-1]])
    e1["Pro"]["sharpe_95"] = ST.bootstrap(sharpe, r1, reps=2000, mean_block=21, seed=1)
    e1["random_timing"] = random_timing(run1, coins, spy)
    out["E1"] = {"period": E1, "results": e1}
    # ---- E2: long history ----
    a, b = E2
    run2 = B.run(coins, spy, a, b, record_weights=True)
    v2 = np.concatenate([[1000.0], run2["value"].values])
    r2 = v2[1:] / v2[:-1] - 1
    yearly = run2["value"].groupby(run2.index.str[:4]).last()
    e2 = {"Pro": dict(summary(run2["value"]), costs=round(float(run2["costs"].iloc[-1]), 2),
                      invested=float(((run2["coins"] + run2["spy"]) / run2["value"]).mean()),
                      sharpe_95=ST.bootstrap(sharpe, r2, reps=2000, mean_block=21, seed=1),
                      growth_95=ST.bootstrap(lambda x: float(np.mean(x) * YEAR), r2, reps=2000, mean_block=21, seed=2),
                      prob_sharpe_above_zero=ST.psr(r2, 0.0)),
          "Holding Bitcoin": summary(hold(coins["BTC-USD"], a, b)),
          "Holding SPY (with dividends)": summary(hold(spy, a, b)),
          "yearly": {y: round(float(x), 4) for y, x in (yearly / yearly.shift(1).fillna(1000.0) - 1).items()},
          "random_timing": random_timing(run2, coins, spy)}
    out["E2"] = {"period": E2, "results": e2}
    # ---- E3: sensitivity ----
    out["E3"] = {"period": E2, "results": variants(coins, spy, *E2)}
    out["E3_after_publication"] = {"period": E1, "results": variants(coins, spy, *E1)}
    with open(os.path.join(HERE, "dev_results.json"), "w") as f:
        json.dump(out, f, indent=1)
    run2[["value", "cash", "coins", "spy", "costs", "trades"]].to_csv(os.path.join(HERE, "dev_long_days.csv"),
                                                                     float_format="%.2f")
    report(out)
    chart(run2, coins, spy)


def pct(x):
    return f"{100 * x:+.1f}%"


def report(out):
    L = ["# Development results (data up to 17 Aug 2026 only)", "",
         "Made by `python3 pro/evaluate.py`. Every line started with $1,000. Cash earns nothing.", ""]
    for key, title in (("E1", "E1. After-publication test"), ("E2", "E2. Long history")):
        p = out[key]["period"]
        res = out[key]["results"]
        L += [f"## {title}: {p[0]} to {p[1]}", "", "| Line | Ends at | Growth a year | Volatility | Sharpe | Worst fall |",
              "|---|---|---|---|---|---|"]
        for name, s in res.items():
            if isinstance(s, dict) and "end" in s:
                L.append(f"| {name} | ${s['end']:,.2f} | {pct(s['growth_per_year'])} | {100 * s['volatility']:.1f}% | "
                         f"{s['sharpe']:.2f} | {100 * s['worst_fall']:.1f}% |")
        pro, rt = res["Pro"], res["random_timing"]
        L += ["", f"- Pro was invested {100 * pro['invested']:.0f}% of the time-weighted account on average and paid "
                  f"${pro['costs']:.2f} in costs.",
              f"- 95% range of Pro's Sharpe ratio (stationary bootstrap): {pro['sharpe_95'][0]:.2f} to {pro['sharpe_95'][1]:.2f}.",
              f"- Random-timing test (1,000 shifts): Pro's positions earned {pct(rt['actual_growth_per_year'])} a year "
              f"before costs; the same positions at shifted dates typically earned "
              f"{pct(rt['typical_shifted_growth_per_year'])}. p = {rt['p_profit']:.3f} (profit), "
              f"{rt['p_sharpe']:.3f} (Sharpe)."]
        if "yearly" in res:
            L += ["", "| Year | " + " | ".join(res["yearly"]) + " |", "|---|" + "---|" * len(res["yearly"]),
                  "| Pro | " + " | ".join(pct(x) for x in res["yearly"].values()) + " |",
                  f"- 95% range of growth a year: {pct(pro['growth_95'][0])} to {pct(pro['growth_95'][1])}. "
                  f"Probability the true Sharpe is above zero: {100 * pro['prob_sharpe_above_zero']:.1f}%."]
        L.append("")
    for key, title in (("E3", "E3. Sensitivity, long history"), ("E3_after_publication", "E3. Sensitivity, after publication")):
        p = out[key]["period"]
        L += [f"## {title}: {p[0]} to {p[1]}", "", "Shown for information. None of these was used to choose settings.", "",
              "| Change | Ends at | Growth a year | Volatility | Sharpe | Worst fall | Costs paid |", "|---|---|---|---|---|---|---|"]
        for name, s in out[key]["results"].items():
            L.append(f"| {name} | ${s['end']:,.2f} | {pct(s['growth_per_year'])} | {100 * s['volatility']:.1f}% | "
                     f"{s['sharpe']:.2f} | {100 * s['worst_fall']:.1f}% | ${s['costs']:,.2f} |")
        L.append("")
    with open(os.path.join(HERE, "dev_long_report.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L))


def chart(run2, coins, spy):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.ticker import FuncFormatter
    plt.rcParams["text.parse_math"] = False
    INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.2), facecolor=SURF, gridspec_kw={"width_ratios": [1.5, 1]})
    for ax, (a, b), title in zip(axes, (E2, E1), ("Long history, 2016 to 17 Aug 2026 (log scale)",
                                                  "After the paper's sample: 20 Mar 2025 to 17 Aug 2026")):
        if (a, b) == E2:
            pro = run2["value"]
        else:
            pro = B.run(coins, spy, a, b)["value"]
        lines = [("Pro", pro, "#eb6834", 2.4), ("Holding Bitcoin", hold(coins["BTC-USD"], a, b), "#8a4fd3", 1.6),
                 ("Holding SPY", hold(spy, a, b), "#16855c", 1.6)]
        for name, s, col, lw in lines:
            t = pd.to_datetime(s.index)
            ax.plot(t, s.values, color=col, lw=lw, label=f"{name}: ${s.iloc[-1]:,.0f}")
            ax.plot([t[-1]], [s.iloc[-1]], "o", color=col, ms=6, mec=SURF, mew=2)
        if (a, b) == E2:
            ax.set_yscale("log")
            ax.set_yticks([1000, 3000, 10000, 30000, 100000])
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))
            ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
        else:
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
        ax.axhline(1000, color=INK2, lw=1, alpha=0.5)
        ax.set_title(title, loc="left", fontsize=12, color=INK, weight="bold")
        ax.legend(loc="upper left" if (a, b) == E2 else "lower left", fontsize=9.5, frameon=False)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y" if (a, b) == E1 else "%Y"))
        ax.grid(axis="y", color=GRID, lw=1)
        ax.set_facecolor(SURF)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)
        ax.tick_params(colors=INK2, labelsize=8.5)
    axes[0].set_ylabel("Money ($, every line started at $1,000)", color=INK2, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "dev_long_chart.png"), dpi=120, facecolor=SURF)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "chart":         # redraw the picture from the saved long run
        chart(pd.read_csv(os.path.join(HERE, "dev_long_days.csv"), dtype={"date": str}).set_index("date"),
              B.load_daily(), B.load_spy())
    else:
        main()
