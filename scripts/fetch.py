"""Build data.json from Nasdaq Trader's public symbol directory files."""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone

BASE = "https://www.nasdaqtrader.com/dynamic/SymDir/"
EXCHANGES = {"A": "NYSE American", "N": "NYSE", "P": "NYSE Arca",
             "Z": "Cboe BZX", "V": "IEX"}
MINIMUM = 5000  # fewer rows means a broken download; keep yesterday's file

def download(name):
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "us-stocks-list/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")

def parse(text):
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines or not lines[-1].startswith("File Creation Time"):
        raise ValueError("File is incomplete or not a symbol directory")
    header = lines[0].split("|")
    return [dict(zip(header, l.split("|"))) for l in lines[1:-1]]

def build(nasdaq_text, other_text):
    out = {}
    for text, key, exch in ((nasdaq_text, "Symbol", "Nasdaq"),
                            (other_text, "ACT Symbol", None)):
        for row in parse(text):
            if row["Test Issue"] == "Y":
                continue
            sym = row[key]
            out[sym] = [sym, row["Security Name"],
                        exch or EXCHANGES.get(row["Exchange"], row["Exchange"]),
                        "ETF" if row["ETF"] == "Y" else "Stock"]
    return [out[s] for s in sorted(out)]

def yahoo(sym):
    return sym.replace("$", "-P").replace(".", "-")

def prices(symbols):
    """Latest close, change, change % and volume from Yahoo, 200 symbols at a time."""
    import yfinance as yf
    out = {}
    for i in range(0, len(symbols), 200):
        chunk = symbols[i:i + 200]
        try:
            data = yf.download([yahoo(s) for s in chunk], period="5d", group_by="ticker",
                               auto_adjust=False, progress=False, threads=True, timeout=30)
        except Exception as e:
            print("Batch failed:", e)
            continue
        for sym in chunk:
            try:
                d = data[yahoo(sym)].dropna(subset=["Close"])
                close = float(d["Close"].iloc[-1])
                change = close - float(d["Close"].iloc[-2]) if len(d) > 1 else None
                volume = d["Volume"].iloc[-1]
                out[sym] = [round(close, 4),
                            None if change is None else round(change, 4),
                            None if change is None else round(change / (close - change) * 100, 3),
                            int(volume) if volume == volume else None]
            except (KeyError, IndexError, ZeroDivisionError):
                pass
        print(f"{min(i + 200, len(symbols))}/{len(symbols)} checked, {len(out)} priced")
        time.sleep(2)
    return out

def company(sym):
    """Market cap, sector and industry saved by earlier profiles.py runs."""
    path = f"profiles/{sym[0] if sym[0].isalpha() else '0'}.json"
    if not os.path.exists(path):
        return [None, "", ""]
    with open(path, encoding="utf-8") as f:
        p = json.load(f).get(sym, {})
    return [p.get("marketCap"), p.get("sector", ""), p.get("industry", "")]

def main():
    rows = build(download("nasdaqlisted.txt"), download("otherlisted.txt"))
    if len(rows) < MINIMUM:
        sys.exit(f"Only {len(rows)} rows; data.json left unchanged")
    found = prices([r[0] for r in rows])
    if len(found) < MINIMUM:
        sys.exit(f"Only {len(found)} prices; data.json left unchanged")
    rows = [r + found.get(r[0], [None] * 4) + company(r[0]) for r in rows]
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "rows": rows}, f, separators=(",", ":"))
    print(f"Saved {len(rows)} securities")

if __name__ == "__main__":
    main()
