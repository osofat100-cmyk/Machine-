#!/usr/bin/env python3
"""
Fast daily simulator for the development years (pro/PLAN.md). It walks the calendar one UTC day at a time:

  1. orders decided after yesterday's close fill at today's open (coins every day; SPY on session days);
  2. the day ends: the trader is told today's closes (pro/trader.py), the account is valued;
  3. the trader decides the orders for tomorrow's open.

Same rules, same account arithmetic and same costs as the hourly server harness (pro/harness.py).
"""
import os
from datetime import date, timedelta

import pandas as pd

import strategy as S
from account import Account
from trader import Pro

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAILY = os.path.join(ROOT, "data", "dev", "daily")


def load_daily(symbols=None, folder=DAILY):
    """{symbol: DataFrame indexed by 'YYYY-MM-DD'} for the coins in the folder (or the ones named)."""
    out = {}
    for name in sorted(os.listdir(folder)):
        sym = name[:-4]
        if not sym.endswith("-USD") or (symbols is not None and sym not in symbols):
            continue
        out[sym] = pd.read_csv(os.path.join(folder, name)).set_index("date")
    return out


def load_spy(folder=DAILY):
    """SPY sessions with total-return prices (dividends credited) and the T-bill rate on the same sessions.
    Columns: open, close = prices to trade at; sig = closes the signals are computed on; bill = % a year."""
    d = pd.read_csv(os.path.join(folder, "SPY.csv")).set_index("date")
    f = d["adjclose"] / d["close"]
    out = pd.DataFrame({"open": d["open"] * f, "close": d["adjclose"], "sig": d["adjclose"],
                        "raw_close": d["close"]})
    irx = pd.read_csv(os.path.join(folder, "^IRX.csv")).set_index("date")["close"]
    out["bill"] = irx.reindex(out.index.union(irx.index)).ffill().reindex(out.index).bfill()
    return out


def days(first, last):
    d, end = date.fromisoformat(first), date.fromisoformat(last)
    while d <= end:
        yield d.isoformat()
        d += timedelta(days=1)


def run(coins, spy, start, end, cost=0.0005, freeze=None, first_open=None, delay=0, record_weights=False, **pro_kw):
    """Trade from the open of `start` to the close of `end` (dates). `coins`: {symbol: DataFrame(open, close,
    volume)}; `spy`: DataFrame(open, close, sig, bill) or None. `freeze`: (day, [symbols]) fixes the universe from
    the end of that day on (no monthly pick, no volume rule), as in the sealed run. `first_open`: {symbol: price}
    used instead of the daily open for fills on the first trading day. `delay`: act on targets that many days old.
    Returns a DataFrame per day: value, cash, coins (dollars in coins), spy (dollars in SPY), costs, trades."""
    pro = Pro(monthly=freeze is None, use_spy=spy is not None, **pro_kw)
    acct = Account(1000.0, cost)
    first = min([df.index[0] for df in coins.values()] + [start])
    if spy is not None:                                     # sessions before the calendar starts: history only
        early = spy[spy.index < first]
        pro.spy, pro.bill = list(early["sig"]), list(early["bill"])
    day_before = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
    last_close, pending, pending_spy, lagged, rows = {}, [], None, [], []
    opens = {s: df["open"].to_dict() for s, df in coins.items()}
    closes = {s: df["close"].to_dict() for s, df in coins.items()}
    vols = {s: df["volume"].to_dict() for s, df in coins.items()}
    spy_rows = spy.to_dict("index") if spy is not None else {}
    for day in days(first, end):
        # 1. fills at today's open
        if day >= start:
            for o in sorted(pending, key=lambda o: o["action"] != "SELL"):
                s = o["symbol"]
                px = opens[s].get(day, last_close.get(s))
                if first_open is not None and day == start:
                    px = first_open.get(s, px)
                ok = acct.sell(s, o["fraction"], px, day) if o["action"] == "SELL" else acct.buy(s, o["dollars"], px, day)
                if ok:
                    pro.filled(o)
            pending = []
            if pending_spy is not None and day in spy_rows:
                o, px = pending_spy, spy_rows[day]["open"]
                ok = acct.sell("SPY", o["fraction"], px, day) if o["action"] == "SELL" else acct.buy("SPY", o["dollars"], px, day)
                if ok:
                    pro.filled(o)
                pending_spy = None
        # 2. the day ends
        feed = {}
        for s in coins:
            c = closes[s].get(day)
            if c is not None and c == c:
                feed[s] = (c, vols[s].get(day, 0.0))
                last_close[s] = c
        sp = spy_rows.get(day)
        if sp is not None:
            last_close["SPY"] = sp["close"]
        pro.end_day(day, feed, sp["sig"] if sp is not None else None, sp["bill"] if sp is not None else None)
        if freeze is not None and day == freeze[0]:
            pro.freeze(freeze[1])
        if day >= start:
            val = acct.values(last_close)
            rows.append({"date": day, "value": acct.cash + sum(val.values()), "cash": acct.cash,
                         "coins": sum(v for s, v in val.items() if s != "SPY"), "spy": val.get("SPY", 0.0),
                         "costs": acct.costs, "trades": acct.trades,
                         **({"weights": dict(pro.targets()[0])} if record_weights else {})})
        # 3. decide for tomorrow's open
        if day_before <= day < end:
            lagged.append(pro.targets())
            targets, keys = lagged[-1 - delay] if len(lagged) > delay else ({}, {})
            val = acct.values(last_close)
            orders = S.plan_orders(targets, val, acct.cash + sum(val.values()), keys, pro.last_keys, pro.band)
            for o in orders:
                o["key"] = keys.get(o["symbol"])
            pending = [o for o in orders if o["symbol"] != "SPY"]
            spy_orders = [o for o in orders if o["symbol"] == "SPY"]
            pending_spy = spy_orders[0] if spy_orders else None
    out = pd.DataFrame(rows).set_index("date")
    out.attrs["log"] = acct.log
    out.attrs["universe"] = list(pro.universe)
    return out
