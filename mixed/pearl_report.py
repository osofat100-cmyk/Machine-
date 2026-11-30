#!/usr/bin/env python3
"""
The PEARL-only test: holding PEARL, the AI teams on PEARL (Team 1, Team 1b, the Super model) and Pro on PEARL, all cut
at the same last hour. PEARL prices are the BigONE hourly file (data/pearl/PEARL-USD.csv, not part of the sealed data).

For each AI run the trades are rebuilt from its saved decisions with the program's own two filters (buy only below the
24-hour average, never sell below break-even) and checked against the money the run recorded each hour. The same
trades are then priced again at PEARL's real cost of about 0.7% per trade.

    python3 mixed/pearl_report.py -> mixed/pearl_chart.png, mixed/pearl_report.md
"""
import csv
import json
import os
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

plt.rcParams["text.parse_math"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
FMT = "%Y-%m-%d %H:%M"
REAL_COST = 0.007                                  # about 1.4% for a buy and a sell on the thin token (earlier report)
LIQUID = "2026-10-01 00:00"                        # from October PEARL trades about $80,000 an hour (under $2,500 before)
RUNS = [("Team 1 on PEARL", "pearl_team1", "#2a78d6"), ("Team 1b on PEARL", "pearl_team1b", "#d4a017"),
        ("Super on PEARL", "pearl_super", "#1baf7a")]


def pearl():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "pearl", "PEARL-USD.csv"))))
    return [r["time"] for r in rows], {r["time"]: (float(r["open"]), float(r["close"])) for r in rows}


def rebuild(tag, times, px, cost):
    """Hourly money of an AI run, rebuilt from its saved decisions (all in PEARL or all in cash)."""
    dec = {r["time"]: json.loads(r["actions"]) for r in csv.DictReader(open(os.path.join(HERE, f"decider_{tag}.csv")))}
    hours = [r["time"] for r in csv.DictReader(open(os.path.join(HERE, f"watcher_{tag}.csv")))]
    at = {t: i for i, t in enumerate(times)}
    cash, qty, entry, pending, out, trades = 1000.0, 0.0, None, None, {}, 0
    for t in hours:
        o, c = px[t]
        if pending == "BUY" and qty == 0:              # fills at this hour's open
            spend = cash / (1 + cost)
            if spend >= 1.0:
                qty, cash, entry, trades = spend / o, cash - spend * (1 + cost), o, trades + 1
        elif pending == "SELL" and qty > 0:
            cash, qty, entry, trades = cash + qty * o * (1 - cost), 0.0, None, trades + 1
        pending = None
        out[t] = cash + qty * c
        acts = [a["action"] for a in dec.get(t, []) if a["symbol"] == "PEARL-USD"]
        i = at[t]
        avg = sum(px[x][1] for x in times[max(0, i - 23):i + 1]) / len(times[max(0, i - 23):i + 1])
        if "SELL" in acts and qty > 0 and c * 0.9995 >= entry * 1.0005:        # the program's filters, at the
            pending = "SELL"                                                     # run's own 0.05% cost
        elif "BUY" in acts and qty == 0 and c < avg:
            pending = "BUY"
    return out, trades


def stats(s, upto, since=None):
    t = sorted(k for k in s if k <= upto and (since is None or k >= since))
    v = [s[k] for k in t]
    peak, worst, top, top_t = v[0], 0.0, v[0], t[0]
    for k, x in zip(t, v):
        if x > top:
            top, top_t = x, k
        peak = max(peak, x)
        worst = min(worst, x / peak - 1)
    return {"start": v[0], "end": v[-1], "peak": top, "peak_time": top_t, "from_peak": v[-1] / top - 1, "worst": worst}


def main():
    times, px = pearl()
    pro_rows = list(csv.DictReader(open(os.path.join(ROOT, "pro", "pearl_hours.csv"))))
    lines = [("Holding PEARL", {r["time"]: float(r["coin_hold"]) for r in pro_rows}, "#eb6834", 2.4, None)]
    notes = []
    for name, tag, col in RUNS:
        path = os.path.join(HERE, f"watcher_{tag}.csv")
        if not os.path.exists(path):
            continue
        rec = {r["time"]: float(r["value"]) for r in csv.DictReader(open(path)) if r.get("value")}
        if len(rec) < 2:
            continue
        mine, trades = rebuild(tag, times, px, 0.0005)
        # the watcher file records the money at the hour's close BEFORE that hour's answer; same as `mine`
        worst = max(abs(mine[t] - rec[t]) for t in rec)
        real, _ = rebuild(tag, times, px, REAL_COST)
        lines.append((name, rec, col, 2.0, {"trades": trades, "real": real, "check": worst}))
    lines.append(("Pro on PEARL", {r["time"]: float(r["value"]) for r in pro_rows}, "#8a4fd3", 2.0, {"trades": 0}))
    lines.append(("Holding Bitcoin", {r["time"]: float(r["btc_hold"]) for r in pro_rows}, "#8f8d86", 1.4, None))
    common = min(max(s) for _, s, _, _, _ in lines)
    lines[-2][4]["trades"] = sum(1 for r in csv.DictReader(open(os.path.join(ROOT, "pro", "pearl_trades.csv")))
                                 if r["time"] <= common)
    first = pro_rows[0]["time"]
    L = [f"# PEARL-only test: {first} to {common}", "",
         "Every line started with $1,000 and can only be in PEARL or in cash (practice money, no real orders). "
         "PEARL prices: BigONE, hourly. Costs in the test: 0.05% per trade.", "",
         f"## Same hour for every line: {common}", "",
         "| Line | Money | Its peak | From its peak | Worst fall | Trades | Same trades at PEARL's real cost (0.7%) |",
         "|---|---|---|---|---|---|---|"]
    for name, s, _, _, x in lines:
        a = stats(s, common)
        real = f"${x['real'][max(k for k in x['real'] if k <= common)]:,.2f}" if x and "real" in x else "-"
        L.append(f"| {name} | ${a['end']:,.2f} | ${a['peak']:,.2f} ({a['peak_time'][5:10]}) | {100 * a['from_peak']:+.1f}% | "
                 f"{100 * a['worst']:.1f}% | {x['trades'] if x else 1} | {real} |")
    if common > LIQUID:
        L += ["", f"## Only the part where PEARL was liquid: {LIQUID} to {common}", "",
              "Before October PEARL traded under $2,500 an hour, so a $1,000 order could not really have been filled "
              "at the listed price. From October it traded about $80,000 an hour.", "",
              "| Line | Change over this part | Worst fall in this part |", "|---|---|---|"]
        for name, s, _, _, _ in lines:
            a = stats(s, common, LIQUID)
            L.append(f"| {name} | {100 * (a['end'] / a['start'] - 1):+.1f}% | {100 * a['worst']:.1f}% |")
    for name, _, _, _, x in lines:
        if x and "check" in x:
            notes.append(f"{name}: rebuilt money matches the run's record within ${x['check']:.2f}")
    L += ["", "Check of the rebuilt trades: " + "; ".join(notes) + "."]
    with open(os.path.join(HERE, "pearl_report.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    fig, ax = plt.subplots(figsize=(13, 6.6), facecolor=SURF)
    for name, s, col, lw, _ in lines:
        t = sorted(k for k in s if k <= common)
        ax.plot([datetime.strptime(k, FMT) for k in t], [s[k] for k in t], color=col, lw=lw,
                label=f"{name}: ${s[t[-1]]:,.0f}", zorder=4 if name != "Holding PEARL" else 2)
    ax.axvline(datetime.strptime(LIQUID, FMT), color=INK2, lw=1, ls="--", alpha=0.6)
    ax.text(datetime.strptime(LIQUID, FMT), 0.985, " from here PEARL trades about $80,000 an hour\n (before: under $2,500)",
            transform=ax.get_xaxis_transform(), fontsize=8.5, color=INK2, va="top")
    ax.axhline(1000, color=INK2, lw=1, alpha=0.5)
    ax.set_yscale("log")
    ax.set_yticks([700, 1000, 1500, 2000, 3000, 5000, 8000])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    ax.set_title(f"PEARL only, every line started at $1,000: {first[:10]} to {common[:16]} (log scale)", loc="left",
                 fontsize=12.5, color=INK, weight="bold")
    ax.legend(loc="center left", fontsize=9.5, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_facecolor(SURF)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=8.5)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "pearl_chart.png"), dpi=120, facecolor=SURF)


if __name__ == "__main__":
    main()
