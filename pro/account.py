#!/usr/bin/env python3
"""
Account arithmetic, the same as mixed/hourly_server.py does it, so the daily simulator and a local mirror of the
server's account use one piece of code:

  BUY  with "dollars": pays min(dollars, cash) in total; of that, 1/(1+cost) buys the asset and the rest is the cost.
       Refused when less than $1 would be spent.
  SELL with "fraction": sells that fraction of the holding and receives the proceeds minus cost.
"""


class Account:
    def __init__(self, cash=1000.0, cost=0.0005):
        self.cash, self.cost = float(cash), float(cost)
        self.shares, self.trades, self.costs = {}, 0, 0.0
        self.log = []                                   # (when, symbol, action, dollars traded, cost paid)

    def buy(self, sym, dollars, px, when=None):
        spend = min(float(dollars), self.cash) / (1 + self.cost)
        if spend < 1.0 or px is None or px <= 0:
            return False
        self.shares[sym] = self.shares.get(sym, 0.0) + spend / px
        self.cash -= spend * (1 + self.cost)
        self.costs += spend * self.cost
        self.trades += 1
        self.log.append((when, sym, "BUY", spend, spend * self.cost))
        return True

    def sell(self, sym, fraction, px, when=None):
        if sym not in self.shares or px is None or px <= 0:
            return False
        f = min(1.0, max(0.0, float(fraction)))
        if f >= 1.0:
            qty = self.shares.pop(sym)
        else:
            qty = self.shares[sym] * f
            self.shares[sym] -= qty
        got = qty * px
        self.cash += got * (1 - self.cost)
        self.costs += got * self.cost
        self.trades += 1
        self.log.append((when, sym, "SELL", got, got * self.cost))
        return True

    def values(self, prices):
        return {s: q * prices[s] for s, q in self.shares.items()}

    def equity(self, prices):
        return self.cash + sum(q * prices[s] for s, q in self.shares.items())
