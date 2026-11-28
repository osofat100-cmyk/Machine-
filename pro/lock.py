#!/usr/bin/env python3
"""
Lock the settings before the sealed run (pro/PLAN.md): writes pro/locked.json with the rule numbers, the 20 coins
picked on 31 Jul 2026 from development data, the development results, and a fingerprint of the code. The harness
refuses to run the sealed period if the code no longer matches the fingerprint.

    python3 pro/lock.py
"""
import hashlib
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import harness as H  # noqa: E402
import strategy as S  # noqa: E402

CODE = ["pro/strategy.py", "pro/trader.py", "pro/account.py", "pro/backtest.py", "pro/harness.py",
        "mixed/hourly_server.py"]


def fingerprint():
    h = hashlib.sha256()
    for name in CODE:
        with open(os.path.join(ROOT, name), "rb") as f:
            h.update(name.encode() + b"\0" + f.read() + b"\0")
    return h.hexdigest()


def main():
    cfg = H.RUNS["sealed"]
    _, picked, bill, left_out = H.warm_up(cfg["hist_end"], cfg["pick_day"])
    dev = json.load(open(os.path.join(HERE, "dev_results.json")))
    settings = {k: getattr(S, k) for k in ("LOOKBACKS", "VOL_DAYS", "COIN_TARGET", "COIN_CAP", "SLOTS", "BAND",
                                           "LIST_DAYS", "VOL_MIN", "VOL_EXIT", "MOVE_EXIT", "LIQ_DAYS", "JUMP",
                                           "SPY_HORIZONS", "SPY_TARGET", "SPY_HALFLIFE", "SPY_WARMUP")}
    lock = {"locked_on": date.today().isoformat(), "settings": settings, "cost_per_trade": 0.0005,
            "universe_picked_on": cfg["pick_day"], "universe": picked, "left_out_by_data_check": left_out,
            "tbill_rate_held": bill,
            "history_ends": cfg["hist_end"], "trading_starts": cfg["start_at"], "code_sha256": fingerprint(),
            "development": {"after_publication": dev["E1"]["results"]["Pro"],
                            "after_publication_random_timing": dev["E1"]["results"]["random_timing"],
                            "long_history": dev["E2"]["results"]["Pro"],
                            "long_history_random_timing": dev["E2"]["results"]["random_timing"]}}
    with open(os.path.join(HERE, "locked.json"), "w") as f:
        json.dump(lock, f, indent=1)
    print(f"locked: {len(picked)} coins (left out by the data check: {left_out}), code {lock['code_sha256'][:12]}")


if __name__ == "__main__":
    main()
