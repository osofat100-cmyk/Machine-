#!/usr/bin/env python3
"""
Report of a harness run (pro/PLAN.md, E4): Pro next to the AI teams, holding Bitcoin, holding SPY and the random
traders, all at the same hours; each line against its own peak; the worst fall of each.

    python3 pro/sealed_report.py [sealed|dev] [market]  -> pro/<run>_report.md, pro/<run>_chart.png
(`market` adds the whole-market line, asked from the server hour by hour and kept in memory only.)
"""
import csv
import json
import os
import sys
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

plt.rcParams["text.parse_math"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MIXED = os.path.join(ROOT, "mixed")
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
FMT = "%Y-%m-%d %H:%M"


def series(path, key="value"):
    if not os.path.exists(path):
        return {}
    return {r["time"]: float(r[key]) for r in csv.DictReader(open(path)) if r.get(key)}


def market_line():
    """The whole-market level the AI teams read (mixed/market_chart.py), as $1,000 on 25 Aug; memory only."""
    os.environ.update({"STEP_MIN": "60", "AVG_DAYS": "1", "MKT_AVGS": "1", "BLOCK": "DHN-USD",
                       "BLOCK_FROM": "2026-09-15 12:00", "TAG": "zz_market"})
    sys.path.insert(0, MIXED)
    import mixed_trader as M
    view, out = M.View(), {}
    with M.Server() as srv:
        while True:
            o = srv.next({})
            if o.get("done"):
                break
            view.add(o)
            out[o["step"]["time"]] = view.idx[-1]
    return out


def stats(s, upto):
    t = sorted(k for k in s if k <= upto)
    v = [s[k] for k in t]
    peak, worst, top, top_t = v[0], 0.0, v[0], t[0]
    for k, x in zip(t, v):
        if x > top:
            top, top_t = x, k
        peak = max(peak, x)
        worst = min(worst, x / peak - 1)
    return {"end": v[-1], "peak": top, "peak_time": top_t, "from_peak": v[-1] / top - 1, "worst_fall": worst}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "sealed"
    hours = list(csv.DictReader(open(os.path.join(HERE, f"{tag}_hours.csv"))))
    pro = {r["time"]: float(r["value"]) for r in hours}
    first, last = hours[0]["time"], hours[-1]["time"]
    lines = [("Pro", pro, "#eb6834", 2.6)]
    for name, f, col in (("Team 1", "watcher_team1.csv", "#2a78d6"), ("Team 1b", "watcher_team1b.csv", "#d4a017"),
                         ("Old 24-hour run", "watcher_hourly_3m_ultra_avg24.csv", "#8f8d86")):
        s = {k: v for k, v in series(os.path.join(MIXED, f)).items() if first <= k <= last}
        if s:
            lines.append((name, s, col, 1.5))
    lines.append(("Holding SPY", {r["time"]: float(r["spy_hold"]) for r in hours}, "#16855c", 1.6))
    lines.append(("Holding Bitcoin", {r["time"]: float(r["btc_hold"]) for r in hours}, "#8a4fd3", 1.6))
    if "market" in sys.argv:
        m = market_line()
        base = m[first]
        lines.append(("Whole market (a piece of everything)", {k: 1000 * v / base for k, v in m.items()
                                                               if first <= k <= last}, "#b8b5ad", 1.4))
    common = min(max(s) for _, s, _, _ in lines)             # the last hour every line has
    L = [f"# Pro, {tag} run: {first} to {last}", "",
         "Every line started with $1,000. Practice money, no real orders.", ""]
    tables = [(common, f"Same hour for every line: {common}")]
    if common != last:
        tables.append((last, f"Last hour of the run: {last}"))
    for upto, title in tables:
        L += [f"## {title}", "", "| Line | Money | Its peak | From its peak | Worst fall on the way |", "|---|---|---|---|---|"]
        for name, s, _, _ in lines:
            if max(s) < upto:
                continue
            x = stats(s, upto)
            L.append(f"| {name} | ${x['end']:,.2f} | ${x['peak']:,.2f} ({x['peak_time'][5:10]}) | "
                     f"{100 * x['from_peak']:+.1f}% | {100 * x['worst_fall']:.1f}% |")
        L.append("")
    rnd_path = os.path.join(MIXED, "random_test.json")
    if tag == "sealed" and os.path.exists(rnd_path):
        rnd = json.load(open(rnd_path))["0.2"]
        L += ["## Against the 1,000 random traders (Team 1's limits)", ""]
        for key, label in (("2026-11-20 23:00", "20 Nov 23:00"), ("end", "last hour")):
            xs = sorted(x for x in rnd[key] if x is not None)
            v = pro.get(key, pro[last])
            L.append(f"- {label}: Pro ${v:,.2f}; typical random trader ${xs[len(xs) // 2]:,.0f}; "
                     f"Pro is above {100 * sum(x < v for x in xs) / len(xs):.0f}% of them.")
        L.append("")
    res = json.load(open(os.path.join(HERE, f"{tag}_result.json")))
    inv = [1 - float(r["cash"]) / float(r["value"]) for r in hours]
    L += ["## How it traded", "",
          f"- Trades: {res['trades']}; costs paid: ${res['costs']:.2f}.",
          f"- Share of the account invested: {100 * sum(inv) / len(inv):.0f}% on average, "
          f"{100 * max(inv):.0f}% at most, {100 * inv[-1]:.0f}% at the end.",
          f"- Coins traded from: {', '.join(c.split('-')[0].rstrip('0123456789') or c for c in res['universe'])}.",
          f"- Biggest one-hour price moves among its coins (data check): {res['biggest_one_hour_move']}.", ""]
    with open(os.path.join(HERE, f"{tag}_report.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L))
    # ---- picture: left, every line; right, where Pro's money was ----
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6.4), facecolor=SURF, gridspec_kw={"width_ratios": [1.7, 1]})
    for name, s, col, lw in lines:
        t = sorted(s)
        a1.plot([datetime.strptime(k, FMT) for k in t], [s[k] for k in t], color=col, lw=lw,
                label=f"{name}: ${s[t[-1]]:,.0f}" + ("" if t[-1] == last else f" ({t[-1][5:10]})"),
                zorder=5 if name == "Pro" else 2)
    a1.axhline(1000, color=INK2, lw=1, alpha=0.5)
    a1.set_title(f"Every line started at $1,000: {first[:10]} to {last[:10]}", loc="left", fontsize=12.5, color=INK,
                 weight="bold")
    a1.set_ylabel("Money ($)", color=INK2, fontsize=9)
    a1.legend(loc="upper left", fontsize=9, frameon=False)
    t = [datetime.strptime(r["time"], FMT) for r in hours]
    spy = [100 * float(r["spy"]) / float(r["value"]) for r in hours]
    coin = [100 * float(r["coins"]) / float(r["value"]) for r in hours]
    a2.stackplot(t, spy, coin, colors=["#16855c", "#eb6834"], alpha=0.85, labels=["In SPY", "In coins"], lw=0)
    a2.set_ylim(0, 100)
    a2.set_title("Where Pro's money was (the rest is cash)", loc="left", fontsize=12.5, color=INK, weight="bold")
    a2.set_ylabel("% of the account", color=INK2, fontsize=9)
    a2.legend(loc="upper right", fontsize=9, frameon=False)
    for ax in (a1, a2):
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        ax.grid(axis="y", color=GRID, lw=1)
        ax.set_facecolor(SURF)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)
        ax.tick_params(colors=INK2, labelsize=8.5)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, f"{tag}_chart.png"), dpi=120, facecolor=SURF)


if __name__ == "__main__":
    main()
