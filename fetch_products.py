"""Fetch real products (real brands, EAN barcodes, photos) from Open Food Facts and Open Beauty Facts.

Writes data/products.json and images/<gtin>.jpg. Run with the local venv:  .venv/bin/python fetch_products.py

Data: Open Food Facts / Open Beauty Facts contributors, ODbL. Photos: CC BY-SA 3.0.
"""
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
USER_AGENT = "HarborLaneDemoStore/1.0 (catalog integration test)"
PER_CATEGORY = 12
MIN_IMAGE_SIDE = 600

# (store category slug, store category label, OFF/OBF host, OFF category tag, Google category ID, price range in ILS, converted to USD by generate.py)
SOURCES = [
    ("chocolate", "Chocolate", "world.openfoodfacts.org", "chocolates", 4748, (9, 35)),
    ("cookies", "Cookies & Biscuits", "world.openfoodfacts.org", "biscuits", 2229, (8, 25)),
    ("snacks", "Crisps & Snacks", "world.openfoodfacts.org", "crisps", 2392, (7, 19)),
    ("cereal", "Breakfast Cereal", "world.openfoodfacts.org", "breakfast-cereals", 4689, (15, 39)),
    ("spreads", "Spreads", "world.openfoodfacts.org", "spreads", 5740, (14, 39)),
    ("coffee", "Coffee", "world.openfoodfacts.org", "instant-coffees", 1868, (25, 69)),
    ("tea", "Tea", "world.openfoodfacts.org", "teas", 2073, (12, 35)),
    ("drinks", "Soft Drinks", "world.openfoodfacts.org", "sodas", 2628, (5, 15)),
    ("shampoo", "Shampoo", "world.openbeautyfacts.org", "shampoos", 543615, (15, 45)),
    ("toothpaste", "Toothpaste", "world.openbeautyfacts.org", "toothpastes", 1360, (9, 29)),
    ("deodorant", "Deodorant", "world.openbeautyfacts.org", "deodorants", 484, (12, 35)),
]

FIELDS = "code,product_name_en,product_name,brands,quantity,image_front_url,categories_tags,lang"


def get(url, attempts=4):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 502, 503, 504) or attempt == attempts - 1:
                raise
            time.sleep(15 * (attempt + 1))


def valid_gtin(code):
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    if code.startswith(("2", "02", "04", "98", "99")):
        return False
    digits = [int(c) for c in code]
    check = digits.pop()
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(digits)))
    return (10 - total % 10) % 10 == check


NAME_OK = re.compile(r"^[A-Za-z][A-Za-z0-9 &'%.,+()/-]{2,79}$")
QUANTITY_OK = re.compile(r"^\d+([.,]\d+)?\s?(g|kg|ml|l|cl|oz|fl oz|x\s?\d+.*)$", re.IGNORECASE)
BAD_BRAND = re.compile(r"\b(srl|ltd|inc|gmbh|services|s\.a\.|spa)\b", re.IGNORECASE)


def acceptable(raw, name, brand):
    if raw.get("lang") != "en" or not NAME_OK.match(name) or sum(c.isdigit() for c in name) > 4:
        return False
    if BAD_BRAND.search(brand) or not NAME_OK.match(brand):
        return False
    quantity = (raw.get("quantity") or "").strip()
    return not quantity or bool(QUANTITY_OK.match(quantity))


def clean_name(name):
    name = " ".join(name.split())
    if name.isupper() or name.islower():
        name = name.title()
    return name


def search(host, tag, page):
    params = {
        "action": "process", "json": 1, "page_size": 100, "page": page, "sort_by": "unique_scans_n",
        "tagtype_0": "categories", "tag_contains_0": "contains", "tag_0": tag,
        "fields": FIELDS,
    }
    return json.loads(get(f"https://{host}/cgi/search.pl?{urllib.parse.urlencode(params)}"))["products"]


def save_image(url, target):
    full = url.replace(".400.jpg", ".full.jpg")
    img = Image.open(io.BytesIO(get(full))).convert("RGB")
    if max(img.size) < MIN_IMAGE_SIDE:
        return False
    img.thumbnail((1000, 1000))
    side = max(img.size)
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    if side < 800:
        canvas = canvas.resize((800, 800), Image.LANCZOS)
    canvas.save(target, "JPEG", quality=85, optimize=True)
    return True


def main():
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "images").mkdir(exist_ok=True)
    saved = ROOT / "data" / "products.json"
    products = json.loads(saved.read_text()) if saved.exists() else []
    seen = {p["gtin"] for p in products}
    for slug, label, host, tag, gpc, price_range in SOURCES:
        picked = sum(1 for p in products if p["category"] == slug)
        if picked >= PER_CATEGORY:
            print(f"{label}: {picked} (already saved)")
            continue
        for page in (1, 2, 3, 4):
            if picked >= PER_CATEGORY:
                break
            try:
                results = search(host, tag, page)
            except urllib.error.HTTPError as error:
                print(f"  {label} page {page}: {error}, skipping")
                break
            for raw in results:
                if picked >= PER_CATEGORY:
                    break
                code = raw.get("code", "")
                name = raw.get("product_name_en") or (raw.get("product_name") if raw.get("lang") == "en" else "")
                brand = (raw.get("brands") or "").split(",")[0].strip()
                if not (valid_gtin(code) and name and brand and raw.get("image_front_url")) or code in seen:
                    continue
                if not acceptable(raw, name, brand):
                    continue
                target = ROOT / "images" / f"{code}.jpg"
                try:
                    if not target.exists() and not save_image(raw["image_front_url"], target):
                        continue
                except Exception as error:  # broken or missing image on the source site
                    print(f"  skip {code}: {error}")
                    continue
                seen.add(code)
                picked += 1
                products.append({
                    "gtin": code, "name": clean_name(name), "brand": brand.title() if brand.isupper() or brand.islower() else brand,
                    "quantity": (raw.get("quantity") or "").strip(), "category": slug, "category_label": label,
                    "google_product_category": gpc, "price_range": price_range,
                    "source_url": f"https://{host}/product/{code}",
                    "source": "Open Beauty Facts" if "beauty" in host else "Open Food Facts",
                })
            time.sleep(7)  # Open Food Facts asks for no more than 10 searches a minute
        print(f"{label}: {picked}", flush=True)
        (ROOT / "data" / "products.json").write_text(json.dumps(products, indent=1, ensure_ascii=False))
    order = [source[0] for source in SOURCES]
    products.sort(key=lambda p: order.index(p["category"]))
    (ROOT / "data" / "products.json").write_text(json.dumps(products, indent=1, ensure_ascii=False))
    keep = {f"{p['gtin']}.jpg" for p in products}
    for image in (ROOT / "images").glob("*.jpg"):
        if image.name not in keep:
            image.unlink()
    print(f"{len(products)} products saved")


if __name__ == "__main__":
    main()
