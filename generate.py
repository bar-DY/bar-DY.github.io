"""Generate a random Google Merchant Center test catalog: feed.tsv, product pages, and images."""
import json
import random
import shutil
import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_URL = "https://bar-dy.github.io"
CURRENCY = "ILS"
BRAND = "GMC Test Store"
SEED = 42
ROOT = Path(__file__).parent

COLORS = {
    "Black": (30, 30, 30), "White": (235, 235, 235), "Blue": (40, 90, 200), "Red": (200, 50, 50),
    "Green": (50, 150, 80), "Grey": (130, 130, 130), "Beige": (210, 190, 140), "Pink": (230, 130, 170),
}

APPAREL = [
    ("T-Shirt", "Clothing > Tops", 1604, ["S", "M", "L", "XL"], (49, 89)),
    ("Hoodie", "Clothing > Sweatshirts", 1604, ["S", "M", "L", "XL"], (149, 249)),
    ("Jeans", "Clothing > Pants", 1604, ["28", "30", "32", "34"], (179, 299)),
    ("Running Shoes", "Shoes > Sneakers", 187, ["40", "41", "42", "43", "44"], (249, 499)),
]
MATERIALS = ["Cotton", "Organic Cotton", "Linen", "Recycled Polyester", "Denim"]
FITS = ["Classic", "Slim", "Relaxed", "Oversized"]

OTHER = [
    ("Ceramic Mug", "Home > Kitchen > Mugs", 536, (29, 59)),
    ("Scented Candle", "Home > Decor > Candles", 536, (39, 89)),
    ("Throw Pillow", "Home > Decor > Pillows", 536, (59, 129)),
    ("Wooden Puzzle", "Toys > Puzzles", 1253, (49, 99)),
    ("Plush Bear", "Toys > Plush", 1253, (39, 79)),
    ("Dog Chew Toy", "Pets > Dog Toys", 2, (19, 49)),
    ("Cat Scratching Post", "Pets > Cat Furniture", 2, (89, 199)),
    ("Hand Cream", "Beauty > Personal Care", 2915, (25, 69)),
    ("Ground Coffee 500g", "Food > Coffee", 1868, (45, 85)),
]
ADJECTIVES = ["Everyday", "Premium", "Essential", "Urban", "Vintage", "Studio", "Weekend", "Nordic"]

COLUMNS = [
    "id", "item_group_id", "title", "description", "link", "image_link", "availability", "availability_date", "price",
    "sale_price", "condition", "brand", "identifier_exists", "google_product_category", "product_type",
    "color", "size", "gender", "age_group", "material",
]


def write_png(path, rgb, size=600):
    raw = b"".join(b"\x00" + bytes(rgb) * size for _ in range(size))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def price(rng, low, high):
    return round(rng.randint(low, high) - 0.1, 2)


def availability(rng):
    return rng.choices(["in_stock", "out_of_stock", "backorder"], weights=[85, 12, 3])[0]


def build_items(rng):
    items = []
    group_no = 0
    for name, ptype, category, sizes, price_range in APPAREL:
        for _ in range(3):
            group_no += 1
            group_id = f"GRP-{group_no:03d}"
            gender = rng.choice(["male", "female", "unisex"])
            material = rng.choice(MATERIALS)
            fit = rng.choice(FITS)
            base_price = price(rng, *price_range)
            on_sale = rng.random() < 0.3
            label = {"male": "Men's", "female": "Women's", "unisex": "Unisex"}[gender]
            for color in rng.sample(list(COLORS), 2):
                for size in sizes:
                    items.append({
                        "id": f"{group_id}-{color[:3].upper()}-{size}",
                        "item_group_id": group_id,
                        "title": f"{label} {fit} {material} {name} - {color}, Size {size}",
                        "description": f"{fit}-fit {name.lower()} made of {material.lower()}. Color: {color.lower()}.",
                        "price": base_price,
                        "sale_price": round(base_price * 0.8, 2) if on_sale else "",
                        "availability": availability(rng),
                        "google_product_category": category,
                        "product_type": f"{ptype}",
                        "color": color, "size": size, "gender": gender, "age_group": "adult", "material": material,
                        "rgb": COLORS[color],
                    })
    for n in range(1, 31):
        name, ptype, category, price_range = rng.choice(OTHER)
        color = rng.choice(list(COLORS))
        base_price = price(rng, *price_range)
        items.append({
            "id": f"SKU-{n:04d}",
            "item_group_id": "",
            "title": f"{rng.choice(ADJECTIVES)} {name} - {color}",
            "description": f"{name} in {color.lower()}. A test product for the Merchant Center integration.",
            "price": base_price,
            "sale_price": round(base_price * 0.85, 2) if rng.random() < 0.2 else "",
            "availability": availability(rng),
            "google_product_category": category,
            "product_type": ptype,
            "color": color, "size": "", "gender": "", "age_group": "", "material": "",
            "rgb": COLORS[color],
        })
    return items


def product_page(item, link, image):
    offer_price = item["sale_price"] or item["price"]
    schema = {
        "@context": "https://schema.org", "@type": "Product", "sku": item["id"], "name": item["title"],
        "description": item["description"], "image": image, "brand": {"@type": "Brand", "name": BRAND},
        "offers": {
            "@type": "Offer", "url": link, "price": f"{offer_price:.2f}", "priceCurrency": CURRENCY,
            "availability": "https://schema.org/" + {"in_stock": "InStock", "out_of_stock": "OutOfStock", "backorder": "BackOrder"}[item["availability"]],
        },
    }
    price_html = f"<p>Price: {item['price']:.2f} {CURRENCY}</p>"
    if item["sale_price"]:
        price_html = f"<p>Price: <s>{item['price']:.2f}</s> {item['sale_price']:.2f} {CURRENCY}</p>"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{item['title']} | {BRAND}</title>
  <script type="application/ld+json">{json.dumps(schema)}</script>
</head>
<body>
  <h1>{item['title']}</h1>
  <img src="../images/{item['id'].lower()}.png" alt="{item['title']}" width="300" height="300">
  <p>{item['description']}</p>
  {price_html}
  <p>{item['availability'].replace('_', ' ').capitalize()}</p>
</body>
</html>
"""


def main():
    rng = random.Random(SEED)
    for folder in ("products", "images"):
        shutil.rmtree(ROOT / folder, ignore_errors=True)
        (ROOT / folder).mkdir()

    backorder_date = (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%dT00:00Z")
    rows = ["\t".join(COLUMNS)]
    for item in build_items(rng):
        slug = item["id"].lower()
        link = f"{BASE_URL}/products/{slug}.html"
        image = f"{BASE_URL}/images/{slug}.png"
        write_png(ROOT / "images" / f"{slug}.png", item["rgb"])
        (ROOT / "products" / f"{slug}.html").write_text(product_page(item, link, image))
        values = {
            **item, "link": link, "image_link": image,
            "price": f"{item['price']:.2f} {CURRENCY}",
            "sale_price": f"{item['sale_price']:.2f} {CURRENCY}" if item["sale_price"] else "",
            "condition": "new", "brand": BRAND, "identifier_exists": "no",
            "availability_date": backorder_date if item["availability"] == "backorder" else "",
        }
        rows.append("\t".join(str(values[c]) for c in COLUMNS))
    (ROOT / "feed.tsv").write_text("\n".join(rows) + "\n")
    print(f"{len(rows) - 1} products written to feed.tsv")


if __name__ == "__main__":
    main()
