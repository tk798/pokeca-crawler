# crawl_cardrush.py（完全リライト版）

import os
import csv
import time
import random
import re
import io
import datetime
import requests
from utils import today_iso, to_int_price, guess_card_id
from selectolax.parser import HTMLParser

BASE_URL = "https://cardrush.media/pokemon/buying_prices"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PokePriceBot/1.0; +contact@example.com)"}
ROW_SELECTORS = ["li.card", "tr", "div.card-item"]

MODEL_PROMO_RE = re.compile(r"(\d{1,3})/([A-Z]{1,4}-P)", re.IGNORECASE)
MODEL_OTHER_RE = re.compile(r"(\d{1,3})/(\d{1,3})")
MODEL_NORMAL_RE = re.compile(r"([a-zA-Z0-9]{2,5})\s+\w+\s+(\d{1,3})/\d{1,3}")

def fetch_page(page: int, params=None, timeout=25) -> str:
    q = {
        "displayMode": "リスト",
        "limit": "100",
        "page": str(page),
        "sort[key]": "amount",
        "sort[order]": "desc",
    }
    if params:
        q.update(params)
    for i in range(4):
        try:
            r = requests.get(BASE_URL, params=q, headers=HEADERS, timeout=timeout)
            print(f"[DEBUG] Status code: {r.status_code}")
            if r.status_code == 200:
                return r.text
        except requests.RequestException:
            pass
        time.sleep(1.2 * (2 ** i) + random.random())
    return ""

def extract_from_node(node):
    tds = node.css("td")
    if len(tds) < 5:
        return None

    name = tds[0].text(strip=True)
    pack = tds[1].text(strip=True)
    rarity = tds[2].text(strip=True)
    model = tds[3].text(strip=True)
    price_str = tds[4].text(strip=True)

    price = to_int_price(price_str)
    if price <= 0:
        print(f"[DEBUG] skipped: price <= 0 from name = {name}")
        return None

    import re
    conditions = {
        "sealed": r"\(未開封\)",
        "psa10": r"PSA\s*10",
        "bgs10": r"BGS\s*10",
    }

    condition = ""
    for key, pattern in conditions.items():
        if re.search(pattern, name, re.IGNORECASE):
            condition = key
            break

    # カード名から condition 表記を除去してクリーンにする
    name_clean = name
    for pattern in conditions.values():
        name_clean = re.sub(pattern, "", name_clean, flags=re.IGNORECASE)
    name_clean = name_clean.strip("()（） ").replace("　", " ")



    card_id = guess_card_id(model, pack)
    if not card_id:
        print(f"[DEBUG] skipped: no card_id from name = {name}, model = {model}")
        return None

    return {
        "card_id": card_id,
        "name": name,
        "condition": condition, 
        "price": price,
        "pack": pack
    }

def parse_list(html: str) -> list:
    tree = HTMLParser(html)
    rows = []
    for sel in ROW_SELECTORS:
        nodes = tree.css(sel)
        print(f"[DEBUG] selector={sel} → {len(nodes)} nodes")
        if len(nodes) > 5:
            break
    for node in nodes:
        item = extract_from_node(node)
        if item:
            rows.append(item)
    return rows

def crawl_all() -> list:
    all_rows = []
    page = 1
    while page <= 200:
        html = fetch_page(page)
        if not html:
            break
        rows = parse_list(html)
        if not rows:
            break
        all_rows.extend(rows)
        page += 1
        time.sleep(0.6 + random.random())
    return all_rows

def write_csv_to_local(rows: list, path_daily: str, path_history: str):
    os.makedirs(os.path.dirname(path_daily), exist_ok=True)
    date = datetime.date.today().isoformat()

    with open(path_daily.format(date=date), mode='w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["card_id", "name_jp","condition", "price", "pack", "date"])
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "card_id": row["card_id"],
                "name_jp": row["name"],
                "condition": row["condition"],
                "price": row["price"],
                "pack": row["pack"],
                "date": date
            })
    print(f"[INFO] Wrote {len(rows)} rows to {path_daily.format(date=date)}")

def main():
    print("[INFO] Crawling cardrush...")
    rows = crawl_all()
    if not rows:
        print("[WARN] No rows scraped; exit.")
        return
    
    write_csv_to_local(
        rows,
        path_daily="output/daily_{date}.csv",
        path_history="output/price_history.csv"
    )

if __name__ == "__main__":
    main()
