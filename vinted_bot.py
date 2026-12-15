import os, json, random, time
from pathlib import Path
from urllib.parse import quote
import requests

DOMAIN = "www.vinted.it"

# >>> MODIFICA QUI le tue ricerche <<<
SEARCHES = [
    {"q": "raf simons archive", "max_price": 300, "exclude": ["replica", "fake"]},
    {"q": "undercover jun takahashi", "max_price": 250, "exclude": ["replica", "fake"]},
    {"q": "number nine takahiromiyashita", "max_price": 300, "exclude": ["replica", "fake"]},
    {"q": "helmut lang archive", "max_price": 200, "exclude": ["replica", "fake"]},
    {"q": "margiela artisanal", "max_price": 300, "exclude": ["replica", "fake"]},
    {"q": "yohji yamamoto vintage", "max_price": 200, "exclude": ["replica", "fake"]},
]

PHONE = os.getenv("WA_PHONE", "")
KEY = os.getenv("WA_APIKEY", "")
SEEN = Path("seen_items.json")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


def session():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "it-IT,it;q=0.9"})
    s.get(f"https://{DOMAIN}/", timeout=20)
    return s


def price(item):
    p = item.get("price")
    try:
        return float(p["amount"] if isinstance(p, dict) else p)
    except (TypeError, ValueError, KeyError):
        return 0.0


def wa(text):
    if not (PHONE and KEY):
        print("Mancano WA_PHONE/WA_APIKEY:\n", text)
        return
    try:
        requests.get(
            f"https://api.callmebot.com/whatsapp.php?phone={quote(PHONE)}"
            f"&text={quote(text)}&apikey={KEY}", timeout=20)
    except requests.RequestException as e:
        print("Errore WhatsApp:", e)


def main():
    first_run = not SEEN.exists()
    seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
    s = session()
    new_count = 0

    for cfg in SEARCHES:
        try:
            params = {"search_text": cfg["q"], "order": "newest_first",
                      "per_page": 30, "price_to": cfg["max_price"]}
            url = f"https://{DOMAIN}/api/v2/catalog/items"
            r = s.get(url, params=params, timeout=20)
            if r.status_code in (401, 403):
                s = session()
                r = s.get(url, params=params, timeout=20)
            r.raise_for_status()
            items = r.json().get("items", [])
        except Exception as e:
            print(f"Errore '{cfg['q']}':", e)
            continue

        for it in items:
            iid = str(it["id"])
            if iid in seen:
                continue
            seen.add(iid)
            title = (it.get("title") or "").lower()
            if first_run or any(w in title for w in cfg.get("exclude", [])):
                continue
            link = it.get("url") or f"https://{DOMAIN}/items/{iid}"
            msg = (f"🔎 {cfg['q']}\n{it.get('title')}\n💶 {price(it):.0f}€\n"
                   f"🏷 {it.get('brand_title') or '-'} | taglia {it.get('size_title') or '-'}\n"
                   f"{link}")
            wa(msg)
            new_count += 1
            time.sleep(2)
        time.sleep(random.uniform(2, 5))

    SEEN.write_text(json.dumps(sorted(seen)[-5000:]))
    if first_run:
        wa("✅ Vinted Archive Bot attivo. Ti avviso quando escono nuovi articoli.")
    print(f"Nuovi articoli notificati: {new_count}")


if __name__ == "__main__":
    main()
