#!/usr/bin/env python3
"""
Runs the professional-grade trader (pro/PLAN.md) against mixed/hourly_server.py, one hour at a time. The server is
the only program that opens the sealed data; this harness only sees what the server hands out, hour by hour.

  - Before the first hour, the trader is told the daily history that ends the day before the server's data starts
    (data/dev/daily, last day 17 Aug 2026 for the sealed run). The 20 coins are picked on the month end before.
  - Each hour it keeps the latest closes. After the 23:00 hour of a UTC day it tells the trader that day's closes,
    and the trader decides. Coin orders fill at the next hour's open. A SPY order waits until the server says the
    stock market is about to open. One extra decision is made at the first hour of trading.
  - A local copy of the account is rebuilt from every fill and must equal the server's account to the cent.

    python3 pro/harness.py dev      development check: 8 Feb - 17 Aug 2026 from data/dev/hourly
    python3 pro/harness.py sealed   the sealed test, once: needs pro/locked.json, refuses to run twice
    python3 pro/harness.py pearl    the coin rules on PEARL alone (BigONE prices, mixed/pearl_data.py), 25 Aug - 20 Nov
"""
import csv
import http.client
import json
import os
import socket
import subprocess
import sys
from datetime import datetime, timezone

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import backtest as B  # noqa: E402
import strategy as S  # noqa: E402
from account import Account  # noqa: E402
from trader import Pro  # noqa: E402

RUNS = {
    "sealed": {"folder": None, "hist_end": "2026-08-17", "pick_day": "2026-07-31", "start_at": "2026-08-25 00:00",
               "env": {"START": "2026-08-18 00:00", "END": "2026-11-23 21:00"}},
    "dev": {"folder": os.path.join(ROOT, "data", "dev", "hourly"), "hist_end": "2026-01-31", "pick_day": "2026-01-31",
            "start_at": "2026-02-08 00:00", "env": {"START": "2026-02-01 00:00", "END": "2026-08-18 00:00"}},
    # PEARL alone: the nine trend rules and the 25% risk sizing on one coin with the whole account. Pro's own pick
    # rules would not choose PEARL (listed 25 Jun 2026, under 365 days); this run sets them aside to see what happens.
    "pearl": {"folder": None, "hist_end": "2026-08-17", "start_at": "2026-08-25 00:00", "only": "PEARL-USD",
              "history": os.path.join(ROOT, "data", "pearl", "PEARL-USD.csv"),
              "env": {"START": "2026-08-18 00:00", "END": "2026-11-20 17:00", "EXTRA": os.path.join(ROOT, "data", "pearl")}},
}


class Server:
    def __init__(self, folder, env):
        self.env = {k: v for k, v in os.environ.items() if k not in ("FOLDER", "START", "END", "EXTRA")}
        self.env.update(env)
        if folder:
            self.env["FOLDER"] = folder

    def __enter__(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "mixed", "hourly_server.py"), "--port",
                                      str(port)], stdout=subprocess.PIPE, text=True, env=self.env)
        line = self.proc.stdout.readline()
        if not line.startswith("ready"):
            self.proc.kill()
            raise RuntimeError(line)
        print(line.strip(), flush=True)
        self.conn = http.client.HTTPConnection("127.0.0.1", port, timeout=300)
        return self

    def next(self, orders):
        self.conn.request("POST", "/next", json.dumps({"orders": orders}), {"Content-Type": "application/json"})
        return json.loads(self.conn.getresponse().read())

    def __exit__(self, *exc):
        self.conn.close()
        self.proc.terminate()
        self.proc.wait(timeout=30)


def spy_history(hist_end):
    """SPY sessions up to hist_end for the signals: dividend-adjusted closes rescaled so the last one equals the
    last unadjusted close (only dividends already paid are used), and the T-bill rate on the same sessions."""
    spy = B.load_spy()
    spy = spy[spy.index <= hist_end]
    k = spy["raw_close"].iloc[-1] / spy["sig"].iloc[-1]
    return list(spy["sig"] * k), list(spy["bill"])


def feed_check(symbols, hist_end, days=90, tol=S.MOVE_EXIT):
    """Data check before a run: a coin's daily history (Yahoo daily bars) must be on the same price grid as the
    hourly bars the server hands out, or the two cannot be joined. Compared on the last `days` days of development
    data: the coin passes when the median difference between the two daily closes is at most 0.5% (the smallest
    move the paper counts as real). Returns (coins that pass, coins left out)."""
    daily = B.load_daily(symbols)
    ok, out = [], []
    for s in symbols:
        path = os.path.join(ROOT, "data", "dev", "hourly", "crypto_1h", f"{s}.csv")
        if not os.path.exists(path):
            raise SystemExit(f"no hourly development file for {s}: run  python3 pro/fetch_dev.py hourly ... {s}")
        h = pd.read_csv(path)
        h = h[h["time"].str[:10] <= hist_end]
        hc = h.groupby(h["time"].str[:10])["close"].last().tail(days)
        diff = (hc / daily[s]["close"].reindex(hc.index) - 1).abs().dropna()
        (ok if len(diff) >= days // 2 and float(diff.median()) <= tol else out).append(s)
    return ok, out


def warm_up(hist_end, pick_day, universe=None):
    """A trader that has been told every day up to hist_end. The universe is picked at the end of pick_day
    (or given) and then kept; the volume rule is off from then on, as in the sealed run. A picked coin whose daily
    history does not match the hourly feed is left out (feed_check)."""
    coins = B.load_daily()
    pro = Pro(monthly=False)
    first = min(df.index[0] for df in coins.values())
    spy_sig, spy_bill = spy_history(hist_end)
    sessions = B.load_spy()
    sessions = list(sessions.index[sessions.index <= hist_end])
    early = [i for i, d in enumerate(sessions) if d < first]
    pro.spy, pro.bill = [spy_sig[i] for i in early], [spy_bill[i] for i in early]
    at = {d: i for i, d in enumerate(sessions)}
    closes = {s: df["close"].to_dict() for s, df in coins.items()}
    vols = {s: df["volume"].to_dict() for s, df in coins.items()}
    for day in B.days(first, hist_end):
        feed = {s: (closes[s][day], vols[s].get(day, 0.0)) for s in coins
                if day in closes[s] and closes[s][day] == closes[s][day]}
        i = at.get(day)
        pro.end_day(day, feed, spy_sig[i] if i is not None else None, spy_bill[i] if i is not None else None)
        if day == pick_day:
            if universe is not None:
                picked, left_out = list(universe), []
            else:
                picked, left_out = feed_check(S.pick_universe(
                    {s: {"closes": c.closes, "volumes": c.volumes} for s, c in pro.coins.items()}, pro.slots), hist_end)
            pro.freeze(picked)
    return pro, picked, spy_bill[-1], left_out


def warm_up_only(symbol, path, hist_end):
    """A one-coin trader (whole account, no SPY) that has been told the coin's daily closes up to hist_end. The daily
    close is the close of the day's last hourly bar in `path` (hourly layout)."""
    pro = Pro(monthly=False, use_spy=False, only=[symbol], slots=1)
    days = {}
    for r in csv.DictReader(open(path)):
        if r["time"][:10] <= hist_end:
            days[r["time"][:10]] = float(r["close"])
    for day in sorted(days):
        pro.end_day(day, {symbol: (days[day], 0.0)})
    return pro


def run(name, universe=None, out_tag=None):
    cfg = RUNS[name]
    tag = name if name == "sealed" else (out_tag or name)
    result_path = os.path.join(HERE, f"{tag}_result.json")
    marker = os.path.join(HERE, "sealed_started.json")
    if name == "sealed":
        lock = os.path.join(HERE, "locked.json")
        if not os.path.exists(lock):
            raise SystemExit("pro/locked.json is missing: lock the settings before the sealed run")
        if os.path.exists(result_path) or os.path.exists(marker):
            raise SystemExit("the sealed run has already been started or done (pro/sealed_started.json exists)")
        locked = json.load(open(lock))
        import lock as L                                    # the code must be the code that was locked
        if L.fingerprint() != locked["code_sha256"]:
            raise SystemExit("the code changed after pro/locked.json was written: lock again before the sealed run")
        universe = locked["universe"]
    only = cfg.get("only")
    if only:
        pro, picked, bill, left_out = warm_up_only(only, cfg["history"], cfg["hist_end"]), [only], None, []
    else:
        pro, picked, bill, left_out = warm_up(cfg["hist_end"], cfg["pick_day"], universe)
    names = picked                                          # the coins whose closes the trader is told each day
    print(f"universe ({len(picked)}): {', '.join(picked)}" + (f"; left out by the data check: {left_out}"
                                                               if left_out else ""), flush=True)
    if name == "sealed":                                    # from here on the sealed period counts as used
        with open(marker, "w") as f:
            json.dump({"started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "code_sha256": locked["code_sha256"]}, f)
    mirror = Account(1000.0, 0.0005)
    start_at = cfg["start_at"]
    orders, sent, pending_spy = {}, [], None
    session_days, hours, biggest = set(), [], {}
    btc_sent = spy_sent = started = False
    last_day, last_close, ended = None, {}, set()
    prev_close = {}
    with Server(cfg["folder"], cfg["env"]) as srv:
        while True:
            out = srv.next(orders)
            if out.get("done"):
                break
            st = out["step"]
            t, close, opn = st["time"], st["close"], st["open"]
            # ---- the orders sent last hour have filled (or were refused): rebuild the account locally ----
            for o in sorted(sent, key=lambda o: o["action"] != "SELL"):
                s = o["symbol"]
                px = opn.get(s)
                ok = (mirror.sell(s, o["fraction"], px, t) if o["action"] == "SELL" else
                      mirror.buy(s, o["dollars"], px, t)) if px is not None else False
                if ok:
                    pro.filled(o)
                elif s == "SPY" and px is None:
                    pending_spy = pending_spy or o          # market was closed after all: keep waiting
            acc = out["accounts"].get("pro", {"cash": 1000.0, "shares": {}, "value": 1000.0})
            assert abs(acc["cash"] - mirror.cash) < 1e-6, (t, acc["cash"], mirror.cash)
            assert set(acc["shares"]) == set(mirror.shares), (t, set(acc["shares"]) ^ set(mirror.shares))
            assert all(abs(acc["shares"][s] - mirror.shares[s]) <= 1e-9 * max(1.0, abs(mirror.shares[s]))
                       for s in mirror.shares), t
            assert abs(acc.get("value", 1000.0) - mirror.equity(close)) < 1e-6, t
            orders, sent = {}, []
            if st["stock_market_open"]:
                session_days.add(t[:10])
            for s in pro.universe:                           # data-quality note: biggest one-hour move per coin
                if s in prev_close and prev_close[s] > 0 and close.get(s, 0) > 0:
                    m = max(close[s] / prev_close[s], prev_close[s] / close[s])
                    biggest[s] = max(biggest.get(s, 1.0), m)
            prev_close = {s: close[s] for s in pro.universe if s in close}
            if out["last_step"]:
                hours.append(hour_row(t, out, mirror, close))
                break
            decide = False
            if last_day is not None and t[:10] != last_day and last_day not in ended:
                # the 23:00 hour of the day before was missing from the data: end that day now, one hour late
                ended.add(last_day)
                spy_day = pro.use_spy and last_day in session_days
                pro.end_day(last_day, {s: (last_close[s], None) for s in names if s in last_close},
                            last_close["SPY"] if spy_day else None, bill if spy_day else None)
                decide = t >= start_at
            last_day, last_close = t[:10], close
            if t[11:] == "23:00":                            # the UTC day has ended: tell the trader
                day = t[:10]
                ended.add(day)
                feed = {s: (close[s], None) for s in names if s in close}
                spy_day = pro.use_spy and day in session_days
                pro.end_day(day, feed, close["SPY"] if spy_day else None, bill if spy_day else None)
                decide = t >= start_at
            if not started and t >= start_at:                # the first trading hour: one extra decision
                decide = started = True
            if t >= start_at:
                if not btc_sent:
                    orders["btc_hold"] = [{"action": "BUY", "symbol": "BTC-USD", "all": True}]
                    if only:                                 # the plain comparison: buy the coin once and hold it
                        orders["coin_hold"] = [{"action": "BUY", "symbol": only, "all": True}]
                    btc_sent = True
                if not spy_sent and st["stock_market_open"]:
                    orders["spy_hold"] = [{"action": "BUY", "symbol": "SPY", "all": True}]
                    spy_sent = True
                hours.append(hour_row(t, out, mirror, close))
            if decide:
                values = mirror.values(close)
                planned, _ = pro.orders(values, mirror.cash + sum(values.values()))
                planned = [o for o in planned if o["action"] == "SELL" or close.get(o["symbol"], 0) > 0]
                spy_orders = [o for o in planned if o["symbol"] == "SPY"]
                pending_spy = spy_orders[0] if spy_orders else None
                sent = [o for o in planned if o["symbol"] != "SPY"]
            if pending_spy is not None and st["stock_market_open"] and t >= start_at:
                sent.append(pending_spy)
                pending_spy = None
            if sent:
                orders["pro"] = [{"action": o["action"], "symbol": o["symbol"],
                                  **({"fraction": o["fraction"]} if o["action"] == "SELL" else
                                     {"dollars": o["dollars"], "add": True})} for o in sent]
        final = out
    acc = final["accounts"]
    with open(os.path.join(HERE, f"{tag}_hours.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["time", "value", "cash", "coins", "spy", "btc_hold", "spy_hold"]
                           + (["coin_hold"] if only else []))
        w.writeheader()
        if only:
            for h in hours:
                h.setdefault("coin_hold", "1000.00")         # before its first fill the comparison account is cash
        w.writerows(hours)
    with open(os.path.join(HERE, f"{tag}_trades.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "symbol", "action", "dollars", "cost"])
        w.writerows([(a, b, c, f"{d:.6f}", f"{e:.8f}") for a, b, c, d, e in mirror.log])
    result = {"run": name, "universe": picked, "start_at": start_at, "last_hour": hours[-1]["time"],
              "final": {k: round(v.get("value", 0.0), 2) for k, v in acc.items()},
              "trades": mirror.trades, "costs": round(mirror.costs, 2),
              "biggest_one_hour_move": {s: round(m, 3) for s, m in sorted(biggest.items(), key=lambda kv: -kv[1])[:5]}}
    with open(result_path, "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result["final"]), f"trades {mirror.trades}, costs ${mirror.costs:.2f}", flush=True)
    return result


def hour_row(t, out, mirror, close):
    acc = out["accounts"]
    val = mirror.values(close)
    return {"time": t, "value": f"{mirror.cash + sum(val.values()):.2f}", "cash": f"{mirror.cash:.2f}",
            "coins": f"{sum(v for s, v in val.items() if s != 'SPY'):.2f}", "spy": f"{val.get('SPY', 0.0):.2f}",
            "btc_hold": f"{acc.get('btc_hold', {}).get('value', 1000.0):.2f}",
            "spy_hold": f"{acc.get('spy_hold', {}).get('value', 1000.0):.2f}",
            **({"coin_hold": f"{acc['coin_hold'].get('value', 1000.0):.2f}"} if "coin_hold" in acc else {})}


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "dev")
