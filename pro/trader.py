#!/usr/bin/env python3
"""
The trader's memory: it is told each finished day (the coins' daily closes and volumes, SPY's close on session
days) and answers with target weights for the next open. Used unchanged by the daily simulator (backtest.py) and
by the hourly-server harness (harness.py). It never sees a price before that price's day has ended.
"""
from datetime import date, timedelta

import strategy as S


def is_month_end(day):
    d = date.fromisoformat(day)
    return (d + timedelta(days=1)).month != d.month


class Coin:
    def __init__(self):
        self.closes, self.volumes, self.trend = [], [], S.Trend()

    def add(self, close, volume):
        if close is None or close != close:               # missing day: carry the last close, no volume
            if not self.closes:
                return
            close, volume = self.closes[-1], 0.0
        self.closes.append(float(close))
        self.volumes.append(float(volume) if volume is not None and volume == volume else 0.0)
        self.trend.add(close)


class Pro:
    def __init__(self, slots=S.SLOTS, monthly=True, use_spy=True, use_coins=True, band=S.BAND, only=None):
        self.slots, self.monthly, self.use_spy, self.use_coins, self.band = slots, monthly, use_spy, use_coins, band
        self.only = only                                  # optional fixed list of coins (e.g. Bitcoin only)
        self.coins, self.spy, self.bill = {}, [], []
        self.universe, self.last_keys, self.day = [], {}, None
        self.volumes_known = monthly
        self.frozen = None                                # a fixed pick (the sealed run): see freeze()

    def freeze(self, symbols):
        """Keep this pick from now on (no monthly re-pick, no volume rule: the sealed server hands out no volume).
        As with the paper's monthly pick, a coin dropped by the daily rule comes back at the next month end if its
        data is clean."""
        self.frozen = list(symbols)
        self.universe = list(symbols)
        self.monthly = self.volumes_known = False

    # ---- one finished day ----
    def end_day(self, day, coins, spy=None, bill=None):
        """`coins`: {symbol: (close, volume)} for coins with a bar today; `spy`: SPY's close if a session ended
        today (dividend-adjusted scale), with `bill` the T-bill rate in % a year."""
        self.day = day
        for sym in set(self.coins) | set(coins):
            c, v = coins.get(sym, (None, None))
            self.coins.setdefault(sym, Coin()).add(c, v)
        if spy is not None:
            self.spy.append(float(spy))
            self.bill.append(float(bill))
        if not self.use_coins:
            self.universe = []
        elif self.only is not None:
            self.universe = [s for s in self.only if s in self.coins and self.coins[s].closes]
        elif self.frozen is not None and is_month_end(day):
            self.universe = [s for s in self.frozen if S.clean(self.coins[s].closes[-(S.LIST_DAYS + 1):])]
        elif self.monthly and is_month_end(day):
            self.universe = S.pick_universe({s: {"closes": c.closes, "volumes": c.volumes}
                                             for s, c in self.coins.items()}, self.slots)
        else:
            self.universe = [s for s in self.universe if S.still_eligible(
                self.coins[s].closes, self.coins[s].volumes if self.volumes_known else None)]

    # ---- targets for the next open ----
    def targets(self):
        coin_w = {s: S.coin_weight(self.coins[s].trend.share(), S.coin_vol(self.coins[s].closes))
                  for s in self.universe}
        spy_w, score = S.spy_weight(self.spy, self.bill) if self.use_spy else (0.0, 0.0)
        keys = {s: self.coins[s].trend.key() for s in self.universe}
        keys["SPY"] = score
        return S.combine(coin_w, spy_w, self.slots), keys

    def orders(self, values, equity):
        """Orders toward the targets; each carries the signal state it was decided on (`key`)."""
        targets, keys = self.targets()
        out = S.plan_orders(targets, values, equity, keys, self.last_keys, self.band)
        for o in out:
            o["key"] = keys.get(o["symbol"])
        return out, targets

    def filled(self, order):
        """Call when an order has filled: its signal state becomes the 'last traded' state of that holding."""
        self.last_keys[order["symbol"]] = order["key"]
