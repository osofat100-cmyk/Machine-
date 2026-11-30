#!/usr/bin/env python3
"""
The rules of the professional-grade trader (pro/PLAN.md), as functions of PAST daily data only.

Crypto program: Zarattini, Pagani & Barbon (2025), "Catching Crypto Trends", sections 4 and 7.
Stock program:  signals from Hurst, Ooi & Pedersen (2017); sizing from Harvey et al. (2018).

Nothing here reads files or knows the date of "today" beyond the arrays it is given: the caller hands in the daily
closes known so far, oldest first, and gets back target weights for the next open.
"""
from math import inf, sqrt

import numpy as np

# ---- crypto program (paper values) ----
LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)   # Donchian look-backs, days
VOL_DAYS = 90            # volatility window: the last 90 daily returns
COIN_TARGET = 0.25       # each rule is sized to 25% yearly volatility
COIN_CAP = 2.0           # the paper's cap on one rule's weight (200%)
SLOTS = 20               # B: number of coins, each given 1/B of the account
BAND = 0.20              # resize only when more than 20% away from target
LIST_DAYS = 365          # listed at least 365 calendar days
VOL_MIN = 2e6            # median daily dollar volume over 30 days to be picked
VOL_EXIT = 1e6           # dropped below this
MOVE_EXIT = 0.005        # dropped when the median daily absolute move over 30 days is below 0.5%
LIQ_DAYS = 30
JUMP = 10.0              # data hygiene (ours): a one-day change by more than a factor of 10 is a data break

# ---- stock program (paper values) ----
SPY_HORIZONS = (21, 63, 252)   # 1, 3 and 12 months in sessions
SPY_TARGET = 0.10              # 10% yearly volatility
SPY_HALFLIFE = 20              # sessions
SPY_WARMUP = 270               # sessions of history before any position


# --------------------------------------------------------------------------------------------------------------
# Crypto: Donchian trend rule with a rising stop
# --------------------------------------------------------------------------------------------------------------
def donchian_step(window, pos, stop):
    """One day of one rule. `window` = the last n daily closes, today's last. Returns (position, stop for
    tomorrow). Paper: in (1) if today's close equals the n-day high; else out (0) if it was in and today's close
    is at or below the stop; else unchanged. The stop starts at the channel's middle on entry and afterwards is
    max(stop, today's middle)."""
    close = window[-1]
    up, down = max(window), min(window)
    mid = 0.5 * (up + down)
    if close >= up:
        new = 1
    elif pos == 1 and close <= stop:
        new = 0
    else:
        new = pos
    if new == 1:
        stop = max(stop, mid) if pos == 1 else mid
    else:
        stop = -inf
    return new, stop


class Trend:
    """The nine Donchian rules of one coin, advanced one daily close at a time."""

    def __init__(self):
        self.closes = []                                  # the last max(LOOKBACKS) closes
        self.pos = {n: 0 for n in LOOKBACKS}
        self.stop = {n: -inf for n in LOOKBACKS}

    def add(self, close):
        self.closes.append(float(close))
        if len(self.closes) > max(LOOKBACKS):
            self.closes.pop(0)
        for n in LOOKBACKS:
            if len(self.closes) >= n:
                self.pos[n], self.stop[n] = donchian_step(self.closes[-n:], self.pos[n], self.stop[n])

    def key(self):
        """Which rules are in: the coin's signal state (a change of it is a signal change)."""
        return tuple(self.pos[n] for n in LOOKBACKS)

    def share(self):
        return sum(self.pos.values()) / len(LOOKBACKS)


def donchian_path(closes, n):
    """Position of the n-day rule at the end of every day of `closes` (used for the replication check)."""
    out, pos, stop = [], 0, -inf
    closes = [float(c) for c in closes]
    for t in range(len(closes)):
        if t >= n - 1:
            pos, stop = donchian_step(closes[t - n + 1:t + 1], pos, stop)
        out.append(pos)
    return np.array(out)


def coin_vol(closes):
    """Yearly volatility from the last 90 daily returns (sample standard deviation x sqrt(365)); None without
    90 returns or when a price is not positive."""
    if len(closes) < VOL_DAYS + 1:
        return None
    c = np.asarray(closes[-(VOL_DAYS + 1):], dtype=float)
    if (c <= 0).any():
        return None
    r = c[1:] / c[:-1] - 1.0
    sd = r.std(ddof=1)
    return float(sd * sqrt(365)) if sd > 0 else None


def coin_weight(share_in, vol):
    """The coin's Combo weight inside its own slice: average over the nine rules of min(25%/vol, 200%) x position."""
    if vol is None or share_in <= 0:
        return 0.0
    return min(COIN_TARGET / vol, COIN_CAP) * share_in


# --------------------------------------------------------------------------------------------------------------
# Crypto: universe (paper section 7.1) and data hygiene
# --------------------------------------------------------------------------------------------------------------
def clean(closes_365):
    """Data hygiene: every close of the last 365 days is positive and no one-day change exceeds a factor of 10."""
    c = np.asarray(closes_365, dtype=float)
    if len(c) < 2 or (c <= 0).any() or not np.isfinite(c).all():
        return False
    ratio = c[1:] / c[:-1]
    return bool((ratio <= JUMP).all() and (ratio >= 1.0 / JUMP).all())


def median_move(closes):
    """Median absolute daily change over the last 30 days."""
    c = np.asarray(closes[-(LIQ_DAYS + 1):], dtype=float)
    return float(np.median(np.abs(c[1:] / c[:-1] - 1.0)))


def pick_universe(coins, slots=SLOTS):
    """Month-end pick. `coins`: {symbol: {"closes": [...all daily closes so far, gaps filled...],
    "volumes": [...same length, 0 on filled days...]}}. Returns the `slots` most liquid eligible symbols."""
    ranked = []
    for sym, d in coins.items():
        c, v = d["closes"], d["volumes"]
        if len(c) < LIST_DAYS + 1:                         # listed at least 365 days
            continue
        if not clean(c[-(LIST_DAYS + 1):]):
            continue
        med = float(np.median(np.asarray(v[-LIQ_DAYS:], dtype=float)))
        if med < VOL_MIN:
            continue
        ranked.append((-med, sym))
    return [s for _, s in sorted(ranked)[:slots]]


def still_eligible(closes, volumes=None):
    """Daily check on a universe member (paper's exit rule plus hygiene). `volumes` may be None (not known)."""
    if not clean(closes[-(LIST_DAYS + 1):]):
        return False
    if median_move(closes) < MOVE_EXIT:
        return False
    if volumes is not None and float(np.median(np.asarray(volumes[-LIQ_DAYS:], dtype=float))) < VOL_EXIT:
        return False
    return True


# --------------------------------------------------------------------------------------------------------------
# Stock program
# --------------------------------------------------------------------------------------------------------------
def spy_score(adj, bill):
    """Share of the 1-, 3- and 12-month signals that are up. `adj`: SPY daily closes (dividend-adjusted), oldest
    first; `bill`: the T-bill rate (% a year) on the same sessions. A signal is up when SPY's return over the
    horizon beats the T-bill's return over the same sessions."""
    adj = np.asarray(adj, dtype=float)
    bill = np.asarray(bill, dtype=float)
    ups = 0
    for h in SPY_HORIZONS:
        if len(adj) < h + 1:
            return 0.0
        ret = adj[-1] / adj[-1 - h] - 1.0
        cash = float(np.sum(bill[-h:]) / 100.0 / 252.0)
        ups += ret - cash > 0
    return ups / len(SPY_HORIZONS)


def spy_vol(adj):
    """Yearly volatility: exponentially weighted (half-life 20 sessions) average of squared daily returns, zero
    mean, x 252, square root. None before 270 sessions of returns."""
    adj = np.asarray(adj, dtype=float)
    r = adj[1:] / adj[:-1] - 1.0
    if len(r) < SPY_WARMUP:
        return None
    lam = 0.5 ** (1.0 / SPY_HALFLIFE)
    w = lam ** np.arange(len(r) - 1, -1, -1)
    return float(sqrt(252.0 * np.sum(w * r * r) / np.sum(w)))


def spy_weight(adj, bill):
    vol = spy_vol(adj)
    if vol is None or vol <= 0:
        return 0.0, 0.0
    score = spy_score(adj, bill)
    return score * min(1.0, SPY_TARGET / vol), score


# --------------------------------------------------------------------------------------------------------------
# Both programs on one account
# --------------------------------------------------------------------------------------------------------------
def combine(coin_weights, spy_w, slots=SLOTS):
    """Target weights on the whole account: each coin's Combo / slots, plus SPY; scaled down together if they add
    up to more than 100% (the account never borrows)."""
    w = {s: x / slots for s, x in coin_weights.items() if x > 0}
    if spy_w > 0:
        w["SPY"] = spy_w
    total = sum(w.values())
    if total > 1.0:
        w = {s: x / total for s, x in w.items()}
    return w


def plan_orders(targets, values, equity, keys, last_keys, band=BAND, min_trade=1.0):
    """Orders that move the account toward `targets` (weights), following the paper's trading rule: a position goes
    to target at once when its signal state changed since it was last traded (or it is opened or closed);
    otherwise only when it is more than `band` away from target. `values`: current dollars per holding.
    Returns a list of orders: {"symbol", "action": "SELL"/"BUY", "fraction" or "dollars"}; action "NONE" means the
    signal changed but the holding is within $1 of target, so nothing is traded."""
    orders = []
    for sym in sorted(set(targets) | set(values)):
        tgt = targets.get(sym, 0.0)
        cur = values.get(sym, 0.0) / equity
        if tgt <= 0.0:
            if cur > 0.0:
                orders.append({"symbol": sym, "action": "SELL", "fraction": 1.0})
            continue
        changed = keys.get(sym) != last_keys.get(sym)
        if cur <= 0.0:
            if tgt * equity >= min_trade:
                orders.append({"symbol": sym, "action": "BUY", "dollars": tgt * equity})
            continue
        if not changed and abs(cur - tgt) <= band * tgt:
            continue
        if abs(cur - tgt) * equity < min_trade:
            if changed:                                    # at target already: only note the new signal state
                orders.append({"symbol": sym, "action": "NONE"})
            continue
        if tgt < cur:
            orders.append({"symbol": sym, "action": "SELL", "fraction": 1.0 - tgt / cur})
        else:
            orders.append({"symbol": sym, "action": "BUY", "dollars": (tgt - cur) * equity})
    return orders
