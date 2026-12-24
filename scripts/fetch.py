"""Build data.json from Nasdaq Trader's public symbol directory files."""
import json, sys, urllib.request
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

def main():
    rows = build(download("nasdaqlisted.txt"), download("otherlisted.txt"))
    if len(rows) < MINIMUM:
        sys.exit(f"Only {len(rows)} rows; data.json left unchanged")
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "rows": rows}, f, separators=(",", ":"))
    print(f"Saved {len(rows)} securities")

if __name__ == "__main__":
    main()
