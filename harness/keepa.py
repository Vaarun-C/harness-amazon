import time

import httpx

from .config import env


def _get(params):
    return httpx.get("https://api.keepa.com/search", timeout=120,
                     params={"key": env("KEEPA_API_KEY"), "domain": 10, "type": "product", "stats": 90, **params}).json()


def _rupees(paise):
    return round(paise / 100) if paise and paise > 0 else None


def demand(term):
    while True:
        data = _get({"term": term})
        if data.get("tokensLeft", 0) >= 0 and "error" not in data:
            break
        if data.get("tokensLeft", 0) >= 0:
            raise RuntimeError(f"Keepa: {data['error']}")
        time.sleep(data.get("refillIn", 60000) / 1000)
    top = []
    for p in data.get("products") or []:
        current = (p.get("stats") or {}).get("current") or []
        rank = current[3] if len(current) > 3 and current[3] > 0 else None
        top.append({"asin": p["asin"], "title": p.get("title", ""), "price": _rupees(current[1] if len(current) > 1 else None),
                    "monthly_sold": p.get("monthlySold") or 0, "rank": rank})
    top.sort(key=lambda t: -t["monthly_sold"])
    ranks = [t["rank"] for t in top if t["rank"]]
    return {"term": term, "sellers": len(top), "monthly_sold": sum(t["monthly_sold"] for t in top),
            "best_rank": min(ranks) if ranks else None, "prices": sorted(t["price"] for t in top if t["price"]),
            "top": top[:10], "tokens_left": data.get("tokensLeft")}
