"""Build data.json from Nasdaq Trader's public symbol directory files."""
import json, sys, urllib.request
from datetime import datetime, timezone

BASE = "https://www.nasdaqtrader.com/dynamic/SymDir/"
EXCHANGES = {"A": "NYSE American", "N": "NYSE", "P": "NYSE Arca",
             "Z": "Cboe BZX", "V": "IEX"}
API = "https://api.nasdaq.com/api/screener/"
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
           "Accept": "application/json"}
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

def find_rows(node):
    """Return the first non-empty 'rows' list anywhere in the response."""
    if isinstance(node, dict):
        if isinstance(node.get("rows"), list) and node["rows"]:
            return node["rows"]
        for value in node.values():
            found = find_rows(value)
            if found:
                return found
    return []

def number(text):
    try:
        return float(str(text).replace("$", "").replace(",", "").replace("%", ""))
    except ValueError:
        return None

def quotes(kind, minimum):
    req = urllib.request.Request(f"{API}{kind}?download=true", headers=BROWSER)
    with urllib.request.urlopen(req, timeout=90) as r:
        found = find_rows(json.load(r))
    out = {}
    for q in found:
        price = number(q.get("lastsale") or q.get("lastSalePrice"))
        if price is None:
            continue
        sym = q["symbol"].strip().replace("/", ".").replace("^", "$")
        out[sym] = [price,
                    number(q.get("netchange", q.get("netChange"))),
                    number(q.get("pctchange", q.get("percentageChange"))),
                    number(q.get("volume")), number(q.get("marketCap")),
                    q.get("sector") or "", q.get("industry") or ""]
    if len(out) < minimum:
        sys.exit(f"Only {len(out)} {kind} prices; data.json left unchanged")
    return out

def main():
    rows = build(download("nasdaqlisted.txt"), download("otherlisted.txt"))
    if len(rows) < MINIMUM:
        sys.exit(f"Only {len(rows)} rows; data.json left unchanged")
    prices = {**quotes("etf", 1000), **quotes("stocks", 3000)}
    empty = [None] * 5 + ["", ""]
    rows = [r + prices.get(r[0], empty) for r in rows]
    print(f"Priced {sum(r[4] is not None for r in rows)} of {len(rows)}")
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "rows": rows}, f, separators=(",", ":"))
    print(f"Saved {len(rows)} securities")

if __name__ == "__main__":
    main()
