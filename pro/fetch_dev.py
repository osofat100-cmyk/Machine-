#!/usr/bin/env python3
"""
Download the DEVELOPMENT data for the professional-grade trader (pro/PLAN.md). Everything here ends on 17 Aug 2026:
the sealed test period (18 Aug - 23 Nov 2026) is never downloaded by this program, it is only ever read by
mixed/hourly_server.py.

  - candidates: the 100 coins of the sealed test (symbols only, asked from the server's first answer);
  - daily bars (open, high, low, close, adjusted close, volume) from Yahoo, full history, for the 100 coins, SPY and
    the 3-month T-bill rate (^IRX);
  - hourly bars from 1 Dec 2024 for the symbols named on the command line (for the server-harness check).

    python3 pro/fetch_dev.py                      -> data/dev/{candidates.csv, daily/}
    python3 pro/fetch_dev.py hourly BTC-USD ...   -> data/dev/hourly/{crypto_1h/, stocks_1h/, universe_*.csv, news/}
"""
import http.client
import json
import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "crypto"))
import fetch_crypto as FC  # noqa: E402  (only its polite download helper `get`)

OUT = os.path.join(ROOT, "data", "dev")
END = datetime(2026, 8, 18, tzinfo=timezone.utc)          # first moment of the sealed data: nothing from here on
P2 = int(END.timestamp())
H1 = int(datetime(2024, 12, 1, tzinfo=timezone.utc).timestamp())   # Yahoo keeps hourly bars for about 730 days
URL = "https://query2.finance.yahoo.com/v8/finance/chart/"


def candidates():
    """The sealed test's coin list, asked from the server (symbols and size group only, no prices)."""
    path = os.path.join(OUT, "candidates.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "mixed", "hourly_server.py"), "--port", str(port)],
                            stdout=subprocess.PIPE, text=True)
    try:
        proc.stdout.readline()
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=300)
        conn.request("POST", "/next", json.dumps({"orders": {}}), {"Content-Type": "application/json"})
        uni = json.loads(conn.getresponse().read())["universe"]
    finally:
        proc.terminate()
    df = pd.DataFrame([{"symbol": u["symbol"], "group": u["group"]} for u in uni if u["kind"] == "crypto"])
    df.to_csv(path, index=False)
    return df


def chart(symbol, p1, interval):
    j = FC.get(URL + quote(symbol), params={"period1": p1, "period2": P2, "interval": interval,
                                             "includePrePost": "false", "events": "div,splits"}).json()
    x = j["chart"]["result"][0]
    q = x["indicators"]["quote"][0]
    df = pd.DataFrame({"ts": x["timestamp"], **{k: q[k] for k in ("open", "high", "low", "close", "volume")}})
    adj = x["indicators"].get("adjclose")
    df["adjclose"] = adj[0]["adjclose"] if adj else df["close"]
    df = df.drop_duplicates("ts").sort_values("ts").dropna(subset=["open", "close"])
    return df[df["ts"] < P2]


def daily(symbol):
    path = os.path.join(OUT, "daily", f"{symbol}.csv")
    if os.path.exists(path):
        return
    try:
        df = chart(symbol, 0, "1d")
    except (RuntimeError, KeyError, TypeError, IndexError):
        print(f"  no daily bars for {symbol}", flush=True)
        return
    t = pd.to_datetime(df["ts"], unit="s", utc=True)
    if symbol.endswith("-USD"):
        df["date"] = t.dt.strftime("%Y-%m-%d")                                   # a UTC day
    else:
        df["date"] = t.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")  # a New York session
    df = df[df["date"] < "2026-08-18"].drop_duplicates("date", keep="last")
    df[["date", "open", "high", "low", "close", "adjclose", "volume"]].to_csv(path, index=False, float_format="%.10g")


def hourly(symbol):
    stock = not symbol.endswith("-USD")
    path = os.path.join(OUT, "hourly", "stocks_1h" if stock else "crypto_1h", f"{symbol}.csv")
    if os.path.exists(path):
        return
    df = chart(symbol, H1, "1h")
    t = pd.to_datetime(df["ts"], unit="s", utc=True)
    if stock:                                              # New York time, regular hours only (as fetch_hourly.py)
        df["time"] = t.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d %H:%M")
        df = df[(df["time"].str[11:] >= "09:30") & (df["time"].str[11:] < "16:00")]
    else:
        df["time"] = t.dt.strftime("%Y-%m-%d %H:%M")
    df[["time", "open", "high", "low", "close", "volume"]].to_csv(path, index=False, float_format="%.8g")


def main():
    os.makedirs(os.path.join(OUT, "daily"), exist_ok=True)
    cand = candidates()
    if len(sys.argv) > 1 and sys.argv[1] == "hourly":
        syms = sys.argv[2:]
        for d in ("crypto_1h", "stocks_1h", "news"):
            os.makedirs(os.path.join(OUT, "hourly", d), exist_ok=True)
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(hourly, syms + ["SPY"]))
        coins = [s for s in syms if s.endswith("-USD")]
        pd.DataFrame({"symbol": coins, "coin": coins, "size": "dev"}).to_csv(
            os.path.join(OUT, "hourly", "universe_crypto.csv"), index=False)
        pd.DataFrame({"symbol": [], "company": [], "sector": []}).to_csv(
            os.path.join(OUT, "hourly", "universe_stocks.csv"), index=False)
        print(f"hourly: {len(os.listdir(os.path.join(OUT, 'hourly', 'crypto_1h')))} coins + SPY", flush=True)
        return
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(daily, list(cand["symbol"]) + ["SPY", "^IRX"]))
    got = sorted(os.listdir(os.path.join(OUT, "daily")))
    print(f"daily: {len(got)} files", flush=True)
    for s in ("BTC-USD", "ETH-USD", "SPY", "^IRX"):
        d = pd.read_csv(os.path.join(OUT, "daily", f"{s}.csv"))
        print(f"  {s}: {d['date'].iloc[0]} .. {d['date'].iloc[-1]}, {len(d)} days", flush=True)


if __name__ == "__main__":
    main()
