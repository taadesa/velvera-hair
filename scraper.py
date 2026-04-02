"""
VELVÉRA Hair — AliExpress Scraper + Telegram Bot
=================================================
מה הסקריפט עושה:
1. שולף מוצרים לפי 8 קטגוריות מ-AliExpress
2. שומר products.json מחולק לקטגוריות
3. שולח לטלגרם את הכי נמכרות פעם ביום
4. רץ אוטומטית כל 6 שעות ב-Render
"""

import requests, json, time, random, re
from datetime import datetime
from bs4 import BeautifulSoup

# ═══════════════════════════════════════════
#   הגדרות — שנה רק כאן
# ═══════════════════════════════════════════
AFFILIATE_ID   = "tadesa_24_05_2025"
AFFILIATE_BASE = "https://s.click.aliexpress.com/e/_c36BDyO9"

TELEGRAM_TOKEN   = "6996025556:AAH1ia6-eYWzToTCkj310iLINRfzCRKSf1M"   # ← הכנס כאן
TELEGRAM_CHAT_ID = "568262522"     # ← הכנס כאן

MAX_PER_CATEGORY = 6    # מוצרים לכל קטגוריה
OUTPUT_FILE      = "products.json"

# 8 קטגוריות + מילות חיפוש לכל אחת
CATEGORIES = {
    "clip-in": {
        "label": "Clip-In Extensions",
        "emoji": "📎",
        "queries": [
            "clip in hair extensions human hair remy",
            "seamless clip in hair extensions",
        ]
    },
    "tape-in": {
        "label": "Tape-In Extensions",
        "emoji": "🩹",
        "queries": [
            "tape in hair extensions remy human hair",
            "invisible tape hair extensions",
        ]
    },
    "halo": {
        "label": "Halo Extensions",
        "emoji": "👑",
        "queries": [
            "halo hair extensions human hair",
            "halo wire hair extension invisible",
        ]
    },
    "ponytail": {
        "label": "Ponytail Extensions",
        "emoji": "🎀",
        "queries": [
            "ponytail hair extension clip wrap around",
            "drawstring ponytail human hair extension",
        ]
    },
    "straight": {
        "label": "Straight Hair",
        "emoji": "➖",
        "queries": [
            "straight hair extensions human hair bundles",
            "silky straight hair weave remy",
        ]
    },
    "curly": {
        "label": "Curly / Wavy",
        "emoji": "🌊",
        "queries": [
            "curly hair extensions human hair wavy",
            "body wave hair extensions remy bundles",
        ]
    },
    "colored": {
        "label": "Colored / Ombré",
        "emoji": "🌈",
        "queries": [
            "ombre hair extensions balayage human hair",
            "colored hair extensions blonde highlights clip in",
        ]
    },
    "afro": {
        "label": "Afro / Kinky",
        "emoji": "✊",
        "queries": [
            "afro kinky curly hair extensions clip in",
            "kinky coily hair extensions natural 4c",
        ]
    },
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ═══════════════════════════════════════════
#   Telegram
# ═══════════════════════════════════════════

def tg_send(text: str):
    """שולח הודעה לטלגרם"""
    if TELEGRAM_TOKEN == "DISABLED":
        print(f"[TG] {text}")
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=10
        )
    except Exception as e:
        print(f"[TG ERROR] {e}")

def tg_send_top_products(all_products: dict):
    """שולח את הכי נמכרות מכל קטגוריה"""
    now = datetime.utcnow().strftime("%d/%m/%Y %H:%M UTC")
    msg = f"🔥 <b>VELVÉRA Daily Top Sellers</b>\n📅 {now}\n\n"

    for cat_key, cat_data in CATEGORIES.items():
        products = all_products.get(cat_key, [])
        if not products:
            continue
        top = products[0]  # הכי נמכר בכל קטגוריה
        msg += (
            f"{cat_data['emoji']} <b>{cat_data['label']}</b>\n"
            f"├ {top['name'][:45]}...\n"
            f"├ 💰 ${top['price']}"
            + (f" <s>${top['was']}</s> {top['discount']}" if top.get('was') else "")
            + f"\n"
            f"├ ⭐ {top['rating']} · {top['orders']}\n"
            f"└ 🛒 {top['affiliate']}\n\n"
        )

    tg_send(msg)

# ═══════════════════════════════════════════
#   Scraper
# ═══════════════════════════════════════════

def build_affiliate_link(product_url: str) -> str:
    item_id = re.search(r"/item/(\d+)", product_url)
    if item_id:
        return (
            f"https://www.aliexpress.com/item/{item_id.group(1)}.html"
            f"?aff_platform=portals-deeplink"
            f"&aff_trace_key={AFFILIATE_ID}"
            f"&sk=_c36BDyO9"
        )
    return AFFILIATE_BASE

def parse_price(text: str):
    prices = re.findall(r"[\d]+\.?\d*", text.replace(",", ""))
    prices = [float(p) for p in prices if float(p) > 0.5]
    if len(prices) >= 2:
        return str(round(min(prices))), str(round(max(prices)))
    elif len(prices) == 1:
        return str(round(prices[0])), None
    return "29", None

def parse_orders(text: str):
    text = text.lower().replace(",", "")
    m = re.search(r"([\d]+\.?\d*)", text)
    if not m:
        return "100+ orders", 100
    val = float(m.group(1))
    if "k" in text:
        val *= 1000
    display = f"{int(val):,}+ orders"
    return display, int(val)

def parse_stars(text: str):
    m = re.search(r"(\d+\.?\d*)", text)
    if not m:
        return "★★★★☆", "4.0"
    rating = float(m.group(1))
    stars = round(rating)
    return "★" * stars + "☆" * (5 - stars), f"{rating:.1f}"

def scrape_query(query: str, cat_key: str) -> list:
    url = (
        f"https://www.aliexpress.com/wholesale"
        f"?SearchText={query.replace(' ', '+')}"
        f"&sortType=total_tranqnorm_desc"
    )
    try:
        resp = requests.get(url, headers=HEADERS, timeout=25)
        resp.raise_for_status()
    except Exception as e:
        print(f"  [!] Fetch failed: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    items = (
        soup.select("div[class*='product-snippet']") or
        soup.select("div[class*='item-card']") or
        soup.select("div[class*='SearchProductCard']") or
        soup.select("a[class*='card']")
    )

    products = []
    for item in items[:5]:
        try:
            name_el = (item.select_one("[class*='title']") or
                       item.select_one("h1,h2,h3") or
                       item.select_one("[class*='name']"))
            name = name_el.get_text(strip=True)[:80] if name_el else None
            if not name or len(name) < 5:
                continue

            link_el = item.find("a", href=True)
            link = link_el["href"] if link_el else ""
            if not link.startswith("http"):
                link = "https:" + link if link.startswith("//") else "https://www.aliexpress.com" + link

            price_el = item.select_one("[class*='price']")
            price, was = parse_price(price_el.get_text(" ", strip=True) if price_el else "29")

            star_el = item.select_one("[class*='star'],[class*='rating'],[class*='review']")
            star_str, rating = parse_stars(star_el.get_text(strip=True) if star_el else "4.5")

            orders_el = item.select_one("[class*='sold'],[class*='order'],[class*='trade']")
            orders_display, orders_raw = parse_orders(orders_el.get_text(strip=True) if orders_el else "500")

            img_el = item.select_one("img")
            img = ""
            if img_el:
                img = img_el.get("src") or img_el.get("data-src") or img_el.get("data-lazy-src", "")
                if img.startswith("//"):
                    img = "https:" + img

            discount = None
            if was and price and float(was) > float(price):
                pct = round((1 - float(price) / float(was)) * 100)
                discount = f"-{pct}%"

            # badges
            badges = []
            if orders_raw > 15000: badges.append("top")
            if orders_raw > 5000:  badges.append("hot")
            if orders_raw < 1000:  badges.append("new")
            if discount and int(discount.replace("%","").replace("-","")) >= 30:
                badges.append("sale")

            products.append({
                "id":         re.search(r"/item/(\d+)", link).group(1) if re.search(r"/item/(\d+)", link) else str(random.randint(10000,99999)),
                "name":       name,
                "category":   cat_key,
                "link":       link,
                "affiliate":  build_affiliate_link(link),
                "price":      price,
                "was":        was,
                "discount":   discount,
                "stars":      star_str,
                "rating":     rating,
                "orders":     orders_display,
                "orders_raw": orders_raw,
                "image":      img,
                "badges":     badges,
                "scraped_at": datetime.utcnow().isoformat(),
            })
        except Exception as e:
            print(f"    [parse error] {e}")
            continue

    return products

def deduplicate(products: list) -> list:
    seen = set()
    out = []
    for p in products:
        key = p["name"][:35].lower()
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out

# ═══════════════════════════════════════════
#   Main
# ═══════════════════════════════════════════

def run():
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    print(f"\n{'='*55}")
    print(f"VELVÉRA Scraper — {now_str}")
    print(f"{'='*55}\n")

    tg_send(f"🚀 <b>VELVÉRA Scraper Started</b>\n⏰ {now_str}\nScraping 8 categories...")

    all_by_category = {}
    total = 0

    for cat_key, cat_data in CATEGORIES.items():
        print(f"\n[→] Category: {cat_data['emoji']} {cat_data['label']}")
        cat_products = []

        for query in cat_data["queries"]:
            print(f"    Query: {query}")
            results = scrape_query(query, cat_key)
            print(f"    Got {len(results)} items")
            cat_products.extend(results)
            time.sleep(random.uniform(4, 8))

        cat_products = deduplicate(cat_products)
        cat_products = sorted(cat_products, key=lambda p: p["orders_raw"], reverse=True)
        cat_products = cat_products[:MAX_PER_CATEGORY]
        all_by_category[cat_key] = cat_products
        total += len(cat_products)
        print(f"    ✓ Kept {len(cat_products)} products")

    # flatten all for backward compat
    all_flat = []
    for prods in all_by_category.values():
        all_flat.extend(prods)

    output = {
        "updated_at": datetime.utcnow().isoformat() + "Z",
        "total":      total,
        "categories": {
            k: {
                "label":    CATEGORIES[k]["label"],
                "emoji":    CATEGORIES[k]["emoji"],
                "products": v
            }
            for k, v in all_by_category.items()
        },
        "all": all_flat,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✓ Saved {total} products across 8 categories")

    # שלח סיכום + top sellers לטלגרם
    tg_send(
        f"✅ <b>Scrape Complete!</b>\n"
        f"📦 {total} products across 8 categories\n"
        f"⏰ {datetime.utcnow().strftime('%H:%M UTC')}"
    )
    tg_send_top_products(all_by_category)

if __name__ == "__main__":
    run()
