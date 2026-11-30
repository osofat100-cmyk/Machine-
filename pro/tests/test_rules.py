#!/usr/bin/env python3
"""
Hand-worked examples for every formula of the professional-grade trader (pro/PLAN.md, check A2).

    python3 pro/tests/test_rules.py
"""
import os
import random
import sys
from math import inf, isclose, sqrt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import strategy as S  # noqa: E402
from account import Account  # noqa: E402
from trader import Coin, Pro, is_month_end  # noqa: E402


def test_donchian_step():
    # flat, today's close 3 is the 3-day high -> in; stop = middle of [1, 3] = 2
    assert S.donchian_step([1, 2, 3], 0, -inf) == (1, 2.0)
    # in; 2.5 is not the high and is above the stop 2 -> stays in; stop = max(2, middle of [2, 3] = 2.5)
    assert S.donchian_step([2, 3, 2.5], 1, 2.0) == (1, 2.5)
    # in; 2.4 <= stop 2.5 -> out
    assert S.donchian_step([3, 2.5, 2.4], 1, 2.5) == (0, -inf)
    # flat and not a new high -> stays out
    assert S.donchian_step([3, 2.5, 2.4], 0, -inf) == (0, -inf)
    # close exactly at the stop counts as out
    assert S.donchian_step([3, 2.6, 2.5], 1, 2.5) == (0, -inf)
    # the paper lists "new high" first: in, new high, yet at or below an old stop -> stays in, stop never moves down
    assert S.donchian_step([3, 3.5, 3.6], 1, 4.0) == (1, 4.0)
    # re-entry after an exit starts a fresh stop at today's middle (not the old one)
    assert S.donchian_step([2.4, 2.6, 3.0], 0, -inf) == (1, 2.7)


def test_trend_matches_path():
    rng = random.Random(7)
    closes, p = [], 100.0
    for _ in range(900):
        p *= 1 + rng.gauss(0.0005, 0.03)
        closes.append(p)
    tr, daily = S.Trend(), []
    for c in closes:
        tr.add(c)
        daily.append(tr.key())
    for k, n in enumerate(S.LOOKBACKS):
        path = S.donchian_path(closes, n)
        assert list(path) == [d[k] for d in daily], n
    assert 0 < sum(sum(d) for d in daily) < 9 * 900          # the rules are sometimes in, sometimes out


def test_coin_vol_and_weight():
    closes = [100.0]
    for i in range(90):                                      # returns alternate +1%, -1%: mean 0
        closes.append(closes[-1] * (1.01 if i % 2 == 0 else 0.99))
    want = 0.01 * sqrt(90 / 89) * sqrt(365)                  # sample standard deviation of 45 x +1% and 45 x -1%
    assert isclose(S.coin_vol(closes), want, rel_tol=1e-12)
    assert S.coin_vol(closes[1:]) is None                    # only 89 returns
    assert S.coin_vol([0.0] + closes[1:]) is None            # a price that is not positive
    assert isclose(S.coin_vol(closes + [closes[-1] * 1.01]), S.coin_vol(closes[1:] + [closes[-1] * 1.01]))  # last 90 only
    assert isclose(S.coin_weight(5 / 9, 0.5), 0.5 * 5 / 9)   # 25% / 50% = 0.5 per rule, 5 of 9 rules in
    assert isclose(S.coin_weight(1.0, 0.10), 2.0)            # capped at 200%
    assert S.coin_weight(0.0, 0.5) == 0.0 and S.coin_weight(1.0, None) == 0.0


def test_spy():
    flat_bill = [1.0] * 400
    up = [100 * 1.0005 ** i for i in range(400)]             # +0.05% a session, about 13% a year
    assert S.spy_score(up, flat_bill) == 1.0                 # beats a 1% T-bill at 21, 63 and 252 sessions
    assert S.spy_score(up, [50.0] * 400) == 0.0              # loses to a 50% T-bill at every horizon
    dip = up[:-21] + [up[-22] * 0.9998 ** (i + 1) for i in range(21)]  # the last 21 sessions fall 0.42% in all:
    assert isclose(S.spy_score(dip, flat_bill), 2 / 3)       # 1 month down; 3 months (+1.7%) and 12 months still up
    assert S.spy_score(up[:200], flat_bill) == 0.0           # no 252-session history
    # T-bill return over h sessions = sum of the last h daily rates / 100 / 252: 12-month return 2% vs 3% bill
    adj = [100.0] * 148 + [100.0 + 2.0 * i / 252 for i in range(253)]
    assert isclose(adj[-1] / adj[-253] - 1, 0.02, rel_tol=1e-9)
    assert S.spy_score(adj, [3.0] * len(adj)) == 0.0         # every horizon earns less than the 3% bill
    assert S.spy_score(adj, [1.0] * len(adj)) == 1.0         # every horizon earns more than the 1% bill
    # volatility: every return is +/-1% -> sqrt(252) x 1%, whatever the weights
    r = [100.0]
    for i in range(300):
        r.append(r[-1] * (1.01 if i % 2 == 0 else 1 / 1.01))
    assert isclose(S.spy_vol(r), sqrt(252 * (0.01 ** 2 + (1 / 1.01 - 1) ** 2) / 2), rel_tol=2e-3)
    assert S.spy_vol(r[:270]) is None and S.spy_vol(r[:271]) is not None      # needs 270 returns
    # half-life 20: the newest 20 returns carry half of the total weight
    quiet = [100.0] * 2001
    for i in range(20):
        quiet.append(quiet[-1] * 1.01)
    assert isclose(S.spy_vol(quiet), sqrt(252 * 0.5 * 0.01 ** 2), rel_tol=1e-6)
    w, score = S.spy_weight(r, [0.0] * len(r))
    assert score in (0.0, 1 / 3, 2 / 3, 1.0) and isclose(w, score * min(1.0, 0.10 / S.spy_vol(r)))


def test_combine():
    w = S.combine({"A": 0.45, "B": 0.9, "C": 0.0}, 0.7)
    assert w == {"A": 0.45 / 20, "B": 0.9 / 20, "SPY": 0.7}
    w = S.combine({"A": 2.0, "B": 2.0}, 1.0)                 # 0.1 + 0.1 + 1.0 = 1.2 -> scaled to 100%
    assert isclose(sum(w.values()), 1.0) and isclose(w["SPY"], 1 / 1.2) and isclose(w["A"], 0.1 / 1.2)
    assert S.combine({}, 0.0) == {}


def test_plan_orders():
    k, old = {"A": (1, 0), "SPY": 1.0}, {"A": (1, 0), "SPY": 1.0}
    assert S.plan_orders({"A": 0.05}, {}, 1000.0, k, old) == [{"symbol": "A", "action": "BUY", "dollars": 50.0}]
    assert S.plan_orders({}, {"A": 30.0}, 1000.0, k, old) == [{"symbol": "A", "action": "SELL", "fraction": 1.0}]
    assert S.plan_orders({"A": 0.05}, {"A": 55.0}, 1000.0, k, old) == []            # 10% over target: inside the band
    assert S.plan_orders({"A": 0.05}, {"A": 60.0}, 1000.0, k, old) == []            # exactly 20%: still inside
    o = S.plan_orders({"A": 0.05}, {"A": 70.0}, 1000.0, k, old)                     # 40% over: sell down to target
    assert o[0]["action"] == "SELL" and isclose(o[0]["fraction"], 1 - 0.05 / 0.07)
    o = S.plan_orders({"A": 0.05}, {"A": 30.0}, 1000.0, k, old)                     # 40% under: top up
    assert o[0]["action"] == "BUY" and isclose(o[0]["dollars"], 20.0)
    o = S.plan_orders({"A": 0.05}, {"A": 55.0}, 1000.0, {"A": (1, 1)}, old)         # signal changed: trade at once
    assert o[0]["action"] == "SELL" and isclose(o[0]["fraction"], 1 - 0.05 / 0.055)
    assert S.plan_orders({"A": 0.0005}, {}, 1000.0, k, old) == []                   # a $0.50 trade is skipped
    # signal changed but the holding is within $1 of target: nothing traded, the new signal state is noted
    assert S.plan_orders({"A": 0.0505}, {"A": 50.0}, 1000.0, {"A": (0, 1)}, old) == [{"symbol": "A", "action": "NONE"}]
    assert S.plan_orders({"A": 0.0505}, {"A": 50.0}, 1000.0, k, old) == []          # unchanged and inside the band
    # SPY score change moves SPY at once; an unchanged score inside the band does nothing
    assert S.plan_orders({"SPY": 0.60}, {"SPY": 650.0}, 1000.0, k, old) == []
    o = S.plan_orders({"SPY": 0.60}, {"SPY": 650.0}, 1000.0, {"SPY": 2 / 3}, old)
    assert o[0]["action"] == "SELL" and isclose(o[0]["fraction"], 1 - 0.60 / 0.65)


def test_account():
    a = Account(1000.0, 0.0005)
    assert a.buy("X", 100.0, 10.0)
    assert isclose(a.shares["X"], 100 / 1.0005 / 10) and isclose(a.cash, 900.0) and isclose(a.costs, 100 / 1.0005 * 0.0005)
    assert a.sell("X", 0.5, 12.0)
    got = 100 / 1.0005 / 10 / 2 * 12
    assert isclose(a.cash, 900 + got * 0.9995) and isclose(a.shares["X"], 100 / 1.0005 / 10 / 2)
    assert a.sell("X", 1.0, 12.0) and "X" not in a.shares
    z = Account(1000.0, 0.0005)
    assert z.buy("X", 100.0, 10.0) and z.sell("X", 1.0, 0.0) and isclose(z.cash, 900.0)   # a price of zero fills, for $0
    assert not z.buy("X", 100.0, 0.0) and not z.buy("X", 100.0, None) and not z.sell("Y", 1.0, None)
    assert not a.sell("X", 1.0, 12.0)                        # not owned
    b = Account(0.5, 0.0005)
    assert not b.buy("X", 100.0, 10.0)                       # less than $1 to spend
    c = Account(50.0, 0.0005)
    assert c.buy("X", 100.0, 10.0) and abs(c.cash) < 1e-12   # never spends more than the cash there is
    assert isclose(Account(1000.0).equity({}), 1000.0)


def test_universe():
    ok = [10.0 + 0.3 * ((i * 7) % 5) for i in range(400)]    # moves of a few % a day
    assert S.clean(ok[-366:])
    jump = ok[:-10] + [ok[-11] * 11] + ok[-9:]
    assert not S.clean(jump[-366:])                          # x11 in a day is a data break
    assert S.clean((ok[:-10] + [ok[-11] * 9] + [ok[-11] * 9] * 9)[-366:])       # x9 is allowed
    assert not S.clean((ok[:-5] + [0.0] + ok[-4:])[-366:])   # a zero price
    vol = [5e6] * 400
    coins = {"BIG": {"closes": ok, "volumes": [9e6] * 400}, "MID": {"closes": ok, "volumes": vol},
             "THIN": {"closes": ok, "volumes": [1.9e6] * 400}, "NEW": {"closes": ok[:365], "volumes": vol[:365]},
             "BAD": {"closes": jump, "volumes": vol}}
    assert S.pick_universe(coins) == ["BIG", "MID"]           # thin, new (365 closes < 366) and broken are left out
    assert S.pick_universe(coins, slots=1) == ["BIG"]
    half = dict(coins, MID={"closes": ok, "volumes": [5e6] * 384 + [1e5] * 16})   # median of the last 30 too low
    assert S.pick_universe(half) == ["BIG"]
    still = [10.0] * 400
    assert not S.still_eligible(still)                       # median daily move 0 < 0.5%: stale
    assert S.still_eligible(ok) and not S.still_eligible(ok, [5e5] * 400) and S.still_eligible(ok, vol)
    assert is_month_end("2026-02-28") and not is_month_end("2024-02-28") and is_month_end("2024-02-29")
    assert is_month_end("2026-12-31") and not is_month_end("2026-08-17")


def test_memory():
    c = Coin()
    c.add(None, None)
    assert c.closes == []                                    # nothing before the first real price
    c.add(5.0, 100.0)
    c.add(None, None)                                        # a missing day carries the close, with no volume
    c.add(float("nan"), 3.0)
    assert c.closes == [5.0, 5.0, 5.0] and c.volumes == [100.0, 0.0, 0.0]
    p = Pro(monthly=False)
    p.end_day("2026-01-01", {"A": (1.0, 1.0)})
    p.freeze(["A"])
    p.end_day("2026-01-02", {})                              # stale price -> dropped by the daily rule
    assert p.universe == []
    for d in range(3, 31):
        p.end_day(f"2026-01-{d:02d}", {"A": (1.0 + d / 100, 1.0)})
    assert p.universe == []
    p.end_day("2026-01-31", {"A": (1.4, 1.0)})               # month end: the frozen pick comes back if clean
    assert p.universe == ["A"]


def test_fill_timing():
    """Orders decided after one day's close fill at the NEXT day's open, in the daily simulator. One coin whose
    price rises every day (+2%, +0.5%, +2%, ...), so every rule with enough history is in. Worked by hand:
    volatility = 0.0075 x sqrt(90/89) x sqrt(365) = 14.4%, rule weight = min(25% / 14.4%, 200%) = 1.735,
    six of nine rules have enough history after 120 days -> Combo 1.157 -> capped at 100% of the account.
    So $1,000 is spent at the open of the first trading day: holding = 1000 / 1.0005 / open."""
    import pandas as pd
    import backtest as B
    days = list(B.days("2030-01-01", "2030-07-19"))          # 200 days
    close, opn, p = [], [], 100.0
    for i in range(len(days)):
        opn.append(p * 1.002)                                # the open is never equal to a close
        p *= 1.02 if i % 2 == 0 else 1.005
        close.append(p)
    coin = pd.DataFrame({"open": opn, "close": close, "volume": 1e9}, index=days)
    start = days[120]
    r = B.run({"X-USD": coin}, None, start, days[125], only=["X-USD"], slots=1)
    want = 1000.0 / 1.0005 / opn[120] * close[120]
    assert isclose(r["value"].iloc[0], want, rel_tol=1e-12), (r["value"].iloc[0], want)
    assert r.attrs["log"][0][0] == start and r.attrs["log"][0][2] == "BUY" and r["trades"].iloc[-1] == 1
    assert abs(r["cash"].iloc[0]) < 1e-9
    wrong_open = 1000.0 / 1.0005 / opn[119] * close[120]     # had it filled a day early, the money would differ
    wrong_close = 1000.0 / 1.0005 / close[119] * close[120]
    assert abs(wrong_open - want) > 5 and abs(wrong_close - want) > 1


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("PASS")
