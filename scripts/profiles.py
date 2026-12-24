"""Fill profiles/<letter>.json with company info, a batch per run."""
import json, os, time
from datetime import date, datetime, timedelta, timezone
import yfinance as yf

BATCH = int(os.environ.get("BATCH", 600))

def yahoo(sym):
    return sym.replace("$", "-P").replace(".", "-")

def key(sym):
    return sym[0] if sym[0].isalpha() else "0"

def profile(info):
    ceo = next((o.get("name") for o in info.get("companyOfficers", [])
                if "CEO" in o.get("title", "") or "Chief Executive" in o.get("title", "")), None)
    first = info.get("firstTradeDateMilliseconds")
    p = {"about": info.get("longBusinessSummary"), "sector": info.get("sector"),
         "industry": info.get("industry"), "website": info.get("website"), "ceo": ceo,
         "hq": ", ".join(filter(None, (info.get(k) for k in ("city", "state", "country")))),
         "employees": info.get("fullTimeEmployees"),
         "firstTrade": str((datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=first)).date()) if first else None,
         "family": info.get("fundFamily"), "category": info.get("category"),
         "assets": info.get("totalAssets"), "marketCap": info.get("marketCap")}
    return {k: v for k, v in p.items() if v}

def main():
    with open("data.json", encoding="utf-8") as f:
        rows = json.load(f)["rows"]
    os.makedirs("profiles", exist_ok=True)
    shards = {}
    for r in rows:
        k = key(r[0])
        if k not in shards:
            path = f"profiles/{k}.json"
            shards[k] = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    old = str(date.today() - timedelta(days=90))
    seen = lambda r: shards[key(r[0])].get(r[0], {}).get("checked", "")
    todo = [r for r in rows if seen(r) < old]
    todo.sort(key=lambda r: (seen(r), -(r[4] or 0) * (r[7] or 0)))  # new first, most traded first
    done = failures = 0
    for r in todo[:BATCH]:
        try:
            info = yf.Ticker(yahoo(r[0])).info
            shards[key(r[0])][r[0]] = {**profile(info), "checked": str(date.today())}
            done, failures = done + 1, 0
        except Exception as e:
            print(r[0], e)
            failures += 1
            if failures >= 15:
                print("Too many errors in a row (likely rate limited); stopping")
                break
        time.sleep(1)
    for k, shard in shards.items():
        with open(f"profiles/{k}.json", "w", encoding="utf-8") as f:
            json.dump(shard, f, separators=(",", ":"), sort_keys=True)
    print(f"Updated {done}; {len(todo) - done} still waiting")

if __name__ == "__main__":
    main()
