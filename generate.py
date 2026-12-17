"""Build the Harbor Lane demo store: product feed, product images, and every HTML page.

Run with the local venv, which has Pillow:  .venv/bin/python generate.py
"""
import html
import json
import random
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw

BASE_URL = "https://bar-dy.github.io"
STORE = "Harbor Lane"
CURRENCY = "ILS"
SYMBOL = "₪"
FREE_SHIPPING_FROM = 199
SHIPPING_COST = 29
SEED = 42
ROOT = Path(__file__).parent

COLORS = {
    "Black": (38, 38, 40), "White": (246, 246, 244), "Navy": (35, 55, 100), "Red": (190, 48, 48),
    "Olive": (98, 112, 60), "Grey": (140, 142, 146), "Sand": (214, 192, 150), "Rose": (226, 140, 160),
    "Sky": (110, 170, 220), "Mustard": (214, 166, 40),
}

CATEGORIES = {
    "clothing": "Clothing", "shoes": "Shoes", "home": "Home & Living", "toys": "Toys", "pets": "Pets",
    "beauty": "Beauty", "coffee": "Coffee",
}

APPAREL = [
    ("tshirt", "T-Shirt", "clothing", "Tops", 1604, ["S", "M", "L", "XL"], (59, 99)),
    ("hoodie", "Hoodie", "clothing", "Sweatshirts", 1604, ["S", "M", "L", "XL"], (169, 259)),
    ("jeans", "Jeans", "clothing", "Pants", 1604, ["28", "30", "32", "34"], (189, 299)),
    ("shoe", "Sneakers", "shoes", "Sneakers", 187, ["40", "41", "42", "43", "44"], (279, 459)),
]
MATERIALS = ["Cotton", "Organic Cotton", "Linen Blend", "Recycled Polyester", "Denim"]
FITS = ["Classic", "Slim", "Relaxed", "Oversized"]

OTHER = [
    ("mug", "Ceramic Mug", "home", "Kitchen", 536, (39, 69), "Stoneware mug, 350 ml. Dishwasher and microwave safe."),
    ("candle", "Scented Candle", "home", "Decor", 536, (49, 99), "Soy wax candle with a cotton wick. Around 40 hours of burn time."),
    ("pillow", "Throw Pillow", "home", "Decor", 536, (79, 139), "45 x 45 cm cushion with a removable, washable cover."),
    ("puzzle", "Wooden Puzzle", "toys", "Puzzles", 1253, (59, 109), "Chunky wooden puzzle for ages 3 and up. Non-toxic paint."),
    ("bear", "Plush Bear", "toys", "Plush", 1253, (49, 89), "Soft plush bear, 30 cm tall. Machine washable."),
    ("bone", "Dog Chew Toy", "pets", "Dog Toys", 2, (25, 49), "Durable rubber chew toy for medium and large dogs."),
    ("catpost", "Cat Scratching Post", "pets", "Cat Furniture", 2, (119, 219), "Sisal-wrapped post with a soft top platform. 70 cm tall."),
    ("cream", "Hand Cream", "beauty", "Skincare", 2915, (35, 69), "Shea butter hand cream, 75 ml. Fragrance-free."),
    ("coffee", "Ground Coffee 250g", "coffee", "Ground Coffee", 1868, (45, 79), "Medium roast, ground for filter and French press."),
]
ADJECTIVES = ["Everyday", "Signature", "Essential", "Coastal", "Studio", "Weekend", "Nordic", "Harbor"]

FEED_COLUMNS = [
    "id", "item_group_id", "title", "description", "link", "image_link", "availability", "availability_date",
    "price", "sale_price", "condition", "brand", "identifier_exists", "google_product_category", "product_type",
    "color", "size", "gender", "age_group", "material",
]


# ---------- images ----------

def shade(rgb, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in rgb)


def draw_product(kind, rgb, path, size=800):
    scale = 2
    s = size * scale
    img = Image.new("RGB", (s, s), (244, 242, 237))
    d = ImageDraw.Draw(img)
    outline = shade(rgb, 0.7) if sum(rgb) < 700 else (190, 190, 186)
    dark = shade(rgb, 0.82)
    u = s / 100

    def p(*pts):
        return [(x * u, y * u) for x, y in pts]

    d.ellipse(p((20, 84), (80, 92)), fill=(226, 223, 216))
    w = int(0.8 * u)

    if kind in ("tshirt", "hoodie"):
        sleeve_end = 58 if kind == "hoodie" else 42
        body = p((34, 22), (44, 18), (56, 18), (66, 22), (82, sleeve_end - 14), (74, sleeve_end), (66, 34),
                 (66, 82), (34, 82), (34, 34), (26, sleeve_end), (18, sleeve_end - 14))
        d.polygon(body, fill=rgb, outline=outline, width=w)
        if kind == "hoodie":
            d.chord(p((38, 8), (62, 34)), 180, 360, fill=dark, outline=outline, width=w)
            d.rectangle(p((40, 60), (60, 72)), fill=dark, outline=outline, width=w)
            d.line(p((47, 24), (46, 44)), fill=outline, width=w)
            d.line(p((53, 24), (54, 44)), fill=outline, width=w)
        else:
            d.arc(p((42, 12), (58, 26)), 0, 180, fill=outline, width=w * 2)
    elif kind == "jeans":
        d.polygon(p((32, 14), (68, 14), (72, 84), (56, 84), (50, 36), (44, 84), (28, 84)), fill=rgb, outline=outline, width=w)
        d.rectangle(p((32, 14), (68, 20)), fill=dark, outline=outline, width=w)
        d.line(p((50, 20), (50, 34)), fill=outline, width=w)
        d.arc(p((34, 20), (46, 30)), 0, 90, fill=outline, width=w)
        d.arc(p((54, 20), (66, 30)), 90, 180, fill=outline, width=w)
    elif kind == "shoe":
        d.polygon(p((14, 70), (16, 52), (34, 46), (48, 36), (58, 38), (62, 50), (84, 58), (88, 70)), fill=rgb, outline=outline, width=w)
        d.rectangle(p((13, 70), (89, 77)), fill=(250, 250, 248), outline=(190, 190, 186), width=w)
        for x in (40, 46, 52):
            d.line(p((x, 44), (x + 6, 50)), fill=(250, 250, 248), width=w * 2)
    elif kind == "mug":
        d.rounded_rectangle(p((26, 28), (66, 80)), radius=4 * u, fill=rgb, outline=outline, width=w)
        d.arc(p((58, 38), (82, 66)), 270, 90, fill=outline, width=int(5 * u))
        d.ellipse(p((26, 24), (66, 32)), fill=dark, outline=outline, width=w)
    elif kind == "candle":
        d.rounded_rectangle(p((32, 36), (68, 82)), radius=3 * u, fill=rgb, outline=outline, width=w)
        d.rectangle(p((32, 54), (68, 66)), fill=(250, 248, 240))
        d.line(p((50, 36), (50, 28)), fill=(40, 40, 40), width=w)
        d.ellipse(p((46, 14), (54, 29)), fill=(245, 180, 60))
        d.ellipse(p((48, 19), (52, 28)), fill=(255, 235, 150))
    elif kind == "pillow":
        d.rounded_rectangle(p((20, 24), (80, 80)), radius=12 * u, fill=rgb, outline=outline, width=w)
        d.rounded_rectangle(p((30, 34), (70, 70)), radius=8 * u, outline=dark, width=w)
    elif kind == "puzzle":
        for i, (x, y) in enumerate([(24, 26), (50, 26), (24, 52), (50, 52)]):
            fill = rgb if i % 3 == 0 else shade(rgb, 0.75 + 0.1 * i)
            d.rounded_rectangle(p((x, y), (x + 25, y + 25)), radius=2 * u, fill=fill, outline=outline, width=w)
        d.ellipse(p((44, 34), (54, 44)), fill=shade(rgb, 0.85), outline=outline, width=w)
    elif kind == "bear":
        for ex in (30, 62):
            d.ellipse(p((ex, 16), (ex + 12, 28)), fill=rgb, outline=outline, width=w)
        d.ellipse(p((28, 44), (72, 84)), fill=rgb, outline=outline, width=w)
        d.ellipse(p((32, 18), (68, 52)), fill=rgb, outline=outline, width=w)
        d.ellipse(p((43, 34), (57, 46)), fill=(240, 228, 210))
        for ex in (41, 55):
            d.ellipse(p((ex, 28), (ex + 4, 32)), fill=(30, 30, 30))
        d.ellipse(p((48, 36), (52, 39)), fill=(30, 30, 30))
    elif kind == "bone":
        d.rounded_rectangle(p((28, 44), (72, 58)), radius=4 * u, fill=rgb, outline=outline, width=w)
        for cx, cy in [(24, 42), (24, 60), (76, 42), (76, 60)]:
            d.ellipse(p((cx - 9, cy - 9), (cx + 9, cy + 9)), fill=rgb, outline=outline, width=w)
    elif kind == "catpost":
        d.rectangle(p((22, 76), (78, 84)), fill=(170, 140, 100), outline=(130, 105, 75), width=w)
        d.rectangle(p((42, 26), (58, 76)), fill=(205, 180, 135), outline=(150, 125, 90), width=w)
        for y in range(30, 76, 4):
            d.line(p((42, y), (58, y + 2)), fill=(170, 145, 105), width=w)
        d.rounded_rectangle(p((28, 16), (72, 26)), radius=3 * u, fill=rgb, outline=outline, width=w)
    elif kind == "cream":
        d.polygon(p((36, 22), (64, 22), (60, 78), (40, 78)), fill=(250, 250, 248), outline=(190, 190, 186), width=w)
        d.rectangle(p((38, 40), (62, 60)), fill=rgb)
        d.rounded_rectangle(p((42, 78), (58, 86)), radius=2 * u, fill=dark, outline=outline, width=w)
    elif kind == "coffee":
        d.polygon(p((30, 24), (70, 24), (74, 84), (26, 84)), fill=rgb, outline=outline, width=w)
        d.rectangle(p((30, 18), (70, 26)), fill=dark, outline=outline, width=w)
        d.rounded_rectangle(p((36, 44), (64, 66)), radius=2 * u, fill=(250, 248, 240))
        d.ellipse(p((44, 49), (56, 61)), fill=(110, 70, 40))
        d.line(p((50, 50), (50, 60)), fill=(250, 248, 240), width=w)

    img.resize((size, size), Image.LANCZOS).save(path, "PNG", optimize=True)


# ---------- catalog ----------

def price(rng, low, high):
    return rng.randint(low, high) - 0.1


def availability(rng):
    return rng.choices(["in_stock", "out_of_stock", "backorder"], weights=[86, 11, 3])[0]


def build_catalog(rng):
    items = []
    group_no = 0
    for kind, name, cat, ptype, gpc, sizes, price_range in APPAREL:
        for _ in range(3):
            group_no += 1
            group_id = f"HL-{group_no:03d}"
            gender = rng.choice(["male", "female", "unisex"])
            material = "Denim" if kind == "jeans" else rng.choice([m for m in MATERIALS if m != "Denim"])
            fit = rng.choice(FITS)
            label = {"male": "Men's", "female": "Women's", "unisex": "Unisex"}[gender]
            base = price(rng, *price_range)
            on_sale = rng.random() < 0.3
            colors = rng.sample(list(COLORS), 3)
            for color in colors:
                for size in sizes:
                    items.append({
                        "id": f"{group_id}-{color[:3].upper()}-{size}",
                        "group": group_id, "kind": kind, "category": cat, "ptype": ptype, "gpc": gpc,
                        "base_title": f"{label} {fit} {material} {name}",
                        "title": f"{label} {fit} {material} {name} - {color}, Size {size}",
                        "description": (
                            f"Our {fit.lower()}-fit {name.lower()} in {material.lower()}, cut for everyday wear. "
                            f"Colour: {color.lower()}. Pre-washed to limit shrinkage. Machine wash at 30°C."
                        ),
                        "price": base, "sale": round(base * 0.8, 1) if on_sale else None,
                        "availability": availability(rng),
                        "color": color, "size": size, "sizes": sizes, "colors": colors,
                        "gender": gender, "age_group": "adult", "material": material,
                    })
    used = set()
    for n in range(1, 37):
        while True:
            kind, name, cat, ptype, gpc, price_range, blurb = rng.choice(OTHER)
            color = rng.choice(list(COLORS))
            if (kind, color) not in used:
                used.add((kind, color))
                break
        base = price(rng, *price_range)
        title = f"{rng.choice(ADJECTIVES)} {name} - {color}"
        items.append({
            "id": f"HL-{n + 100:04d}", "group": "", "kind": kind, "category": cat, "ptype": ptype, "gpc": gpc,
            "base_title": title, "title": title, "description": f"{blurb} Colour: {color.lower()}.",
            "price": base, "sale": round(base * 0.85, 1) if rng.random() < 0.2 else None,
            "availability": availability(rng),
            "color": color, "size": "", "sizes": [], "colors": [], "gender": "", "age_group": "", "material": "",
        })
    for item in items:
        item["slug"] = item["id"].lower()
        item["url"] = f"{BASE_URL}/products/{item['slug']}.html"
        item["image"] = f"{BASE_URL}/images/{item['slug']}.png"
        item["image_kind_key"] = (item["kind"], item["color"])
    return items


# ---------- html ----------

def esc(text):
    return html.escape(str(text), quote=True)


def money(value):
    return f"{SYMBOL}{value:.2f}"


def price_html(item):
    if item["sale"]:
        return f'<span class="price"><s>{money(item["price"])}</s><span class="now">{money(item["sale"])}</span></span>'
    return f'<span class="price">{money(item["price"])}</span>'


def layout(title, body, depth=0, description=""):
    up = "../" * depth
    nav = "".join(f'<a href="{up}collections/{slug}.html">{label}</a>' for slug, label in CATEGORIES.items())
    year = datetime.now().year
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description or f'{STORE}: everyday clothing, home goods, and gifts.')}">
  <link rel="stylesheet" href="{up}assets/style.css">
  <script src="{up}assets/cart.js" defer></script>
  {{HEAD_EXTRA}}
</head>
<body>
  <div class="announcement">Free shipping on orders over {money(FREE_SHIPPING_FROM)} · 30-day returns</div>
  <header class="site">
    <div class="container">
      <a class="logo" href="{up}index.html">Harbor<span>Lane</span></a>
      <nav class="main">{nav}</nav>
      <a class="cart-link" href="{up}cart.html">Cart<span class="cart-count">0</span></a>
    </div>
  </header>
  <main>
{body}
  </main>
  <footer class="site">
    <div class="container">
      <div class="cols">
        <div><h4>{STORE}</h4><p>Everyday clothing, home goods, and gifts, shipped across Israel.</p></div>
        <div><h4>Shop</h4>{nav}</div>
        <div><h4>Help</h4>
          <a href="{up}pages/shipping.html">Shipping</a>
          <a href="{up}pages/returns.html">Returns and refunds</a>
          <a href="{up}pages/contact.html">Contact us</a>
          <a href="{up}pages/faq.html">FAQ</a>
        </div>
        <div><h4>Company</h4>
          <a href="{up}pages/about.html">About</a>
          <a href="{up}pages/terms.html">Terms of service</a>
          <a href="{up}pages/privacy.html">Privacy policy</a>
        </div>
      </div>
      <div class="legal">© {year} {STORE}. Demo store for catalog integration testing. Orders are not processed or charged.</div>
    </div>
  </footer>
</body>
</html>
"""


def render(title, body, depth=0, head_extra="", description=""):
    return layout(title, body, depth, description).replace("{HEAD_EXTRA}", head_extra)


def card(item, up):
    badge = ""
    if item["availability"] == "out_of_stock":
        badge = '<span class="badge oos">Sold out</span>'
    elif item["sale"]:
        badge = '<span class="badge">Sale</span>'
    return f"""<a class="card" href="{up}products/{item['slug']}.html">
  <img src="{up}images/{item['slug']}.png" alt="{esc(item['base_title'])}" loading="lazy" width="400" height="400">
  <div class="info"><p class="name">{esc(item['base_title'])}</p>{price_html(item)} {badge}</div>
</a>"""


def listing_items(items):
    """One card per variant group (first colour, first size); every standalone product."""
    seen, out = set(), []
    for item in items:
        key = item["group"] or item["id"]
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def product_page(item, by_id):
    stock = {
        "in_stock": ('<p class="stock in">In stock, ships in 1-3 business days</p>', ""),
        "out_of_stock": ('<p class="stock out">Sold out</p>', "disabled"),
        "backorder": (f'<p class="stock back">On backorder, ships from {item["availability_date_human"]}</p>', ""),
    }[item["availability"]]

    options = ""
    if item["group"]:
        prefix = item["group"]
        colour_links = []
        for color in item["colors"]:
            target = f"{prefix}-{color[:3].upper()}-{item['size']}".lower()
            active = "active" if color == item["color"] else ""
            swatch = "#%02x%02x%02x" % COLORS[color]
            colour_links.append(f'<a class="{active}" href="{target}.html"><span class="swatch" style="background:{swatch}"></span>{color}</a>')
        size_links = []
        for size in item["sizes"]:
            target = f"{prefix}-{item['color'][:3].upper()}-{size}".lower()
            active = "active" if size == item["size"] else ""
            size_links.append(f'<a class="{active}" href="{target}.html">{size}</a>')
        options = (
            f'<p class="option-label">Colour: {item["color"]}</p><div class="options">{"".join(colour_links)}</div>'
            f'<p class="option-label">Size: {item["size"]}</p><div class="options">{"".join(size_links)}</div>'
        )

    details = [("SKU", item["id"]), ("Brand", STORE)]
    if item["material"]:
        details += [("Material", item["material"]), ("Fit", item["base_title"].split()[1])]
    if item["gender"]:
        details.append(("Gender", item["gender"].capitalize()))
    details.append(("Colour", item["color"]))
    dl = "".join(f"<dt>{k}</dt><dd>{esc(v)}</dd>" for k, v in details)

    offer_price = item["sale"] or item["price"]
    schema = {
        "@context": "https://schema.org", "@type": "Product", "sku": item["id"], "name": item["title"],
        "description": item["description"], "image": item["image"], "brand": {"@type": "Brand", "name": STORE},
        "color": item["color"],
        "offers": {
            "@type": "Offer", "url": item["url"], "price": f"{offer_price:.2f}", "priceCurrency": CURRENCY,
            "itemCondition": "https://schema.org/NewCondition",
            "availability": "https://schema.org/" + {"in_stock": "InStock", "out_of_stock": "OutOfStock", "backorder": "BackOrder"}[item["availability"]],
        },
    }
    if item["size"]:
        schema["size"] = item["size"]
    if item["group"]:
        schema["inProductGroupWithID"] = item["group"]

    category_label = CATEGORIES[item["category"]]
    body = f"""<div class="container">
  <p class="breadcrumbs"><a href="../index.html">Home</a> / <a href="../collections/{item['category']}.html">{category_label}</a> / {esc(item['base_title'])}</p>
  <div class="product">
    <div class="gallery"><img src="../images/{item['slug']}.png" alt="{esc(item['title'])}" width="800" height="800"></div>
    <div>
      <h1>{esc(item['title'])}</h1>
      {price_html(item)}
      {stock[0]}
      {options}
      <div class="qty-row">
        <input id="qty" type="number" min="1" value="1" aria-label="Quantity">
        <button class="btn" data-add-to-cart {stock[1]} data-id="{esc(item['id'])}" data-title="{esc(item['title'])}"
          data-price="{offer_price:.2f}" data-image="../images/{item['slug']}.png" data-url="../products/{item['slug']}.html">{'Sold out' if stock[1] else 'Add to cart'}</button>
      </div>
      <ul class="perks">
        <li>Free shipping on orders over {money(FREE_SHIPPING_FROM)}</li>
        <li>Free returns within 30 days</li>
        <li>Prices include VAT</li>
      </ul>
      <div class="details"><p>{esc(item['description'])}</p><dl>{dl}</dl></div>
    </div>
  </div>
</div>"""
    head = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'
    return render(f"{item['title']} | {STORE}", body, depth=1, head_extra=head, description=item["description"])


def text_page(title, paragraphs):
    body = f'<div class="container page"><h1>{esc(title)}</h1>{paragraphs}</div>'
    return render(f"{title} | {STORE}", body, depth=1)


STATIC_PAGES = {
    "about": ("About us", f"""
<p>{STORE} is a small online shop for everyday clothing, home goods, and gifts. We pick a short range of products, keep prices fair, and ship from our warehouse in Tel Aviv.</p>
<p>This site is a demo store built to test product catalog integrations. Orders placed here are not processed or charged.</p>"""),
    "contact": ("Contact us", """
<p>Our customer service team answers Sunday to Thursday, 9:00 to 17:00.</p>
<h2>Email</h2><p>support@harborlane.example</p>
<h2>Phone</h2><p>+972-3-555-0100</p>
<h2>Address</h2><p>Harbor Lane Ltd., 10 Example Street, Tel Aviv, Israel</p>"""),
    "shipping": ("Shipping", f"""
<p>We ship to all addresses in Israel.</p>
<h2>Costs</h2><p>Standard shipping is {money(SHIPPING_COST)}. Orders over {money(FREE_SHIPPING_FROM)} ship free.</p>
<h2>Delivery times</h2><p>We dispatch in-stock orders within 1 business day. Delivery takes 2 to 5 business days. Backordered items ship from the date shown on the product page.</p>"""),
    "returns": ("Returns and refunds", """
<p>You can return any unused item in its original packaging within 30 days of delivery.</p>
<h2>How to return</h2><p>Email support@harborlane.example with your order number. We send a prepaid return label within 1 business day.</p>
<h2>Refunds</h2><p>We refund the original payment method within 14 days of receiving the return. Return shipping is free.</p>
<h2>Exceptions</h2><p>Opened beauty products and coffee can't be returned for hygiene reasons, unless they arrive damaged.</p>"""),
    "faq": ("FAQ", f"""
<h2>Do prices include VAT?</h2><p>Yes. All prices are in Israeli shekels and include VAT.</p>
<h2>How do I pick a size?</h2><p>Clothing sizes follow EU sizing. If you're between sizes, pick the larger one for relaxed and oversized fits.</p>
<h2>Can I change my order?</h2><p>Email us within 2 hours of ordering and we'll update it before dispatch.</p>
<h2>When is shipping free?</h2><p>On orders over {money(FREE_SHIPPING_FROM)}.</p>"""),
    "terms": ("Terms of service", f"""
<p>These terms apply to purchases from {STORE}. By placing an order you agree to them.</p>
<h2>Prices</h2><p>Prices are in Israeli shekels and include VAT. We may correct obvious pricing errors before dispatch.</p>
<h2>Payment</h2><p>We accept major credit cards. We charge your card when the order ships.</p>
<h2>Demo notice</h2><p>This is a demo store for catalog integration testing. No orders are processed or charged.</p>"""),
    "privacy": ("Privacy policy", f"""
<p>{STORE} collects only the information needed to process orders: name, address, email, and phone number.</p>
<h2>Cookies</h2><p>The site stores your cart in your browser's local storage. We don't use advertising cookies.</p>
<h2>Your rights</h2><p>Email support@harborlane.example to see or delete the data we hold about you.</p>"""),
}


def main():
    rng = random.Random(SEED)
    items = build_catalog(rng)
    backorder = datetime.now(timezone.utc) + timedelta(days=14)
    for item in items:
        item["availability_date"] = backorder.strftime("%Y-%m-%dT00:00Z") if item["availability"] == "backorder" else ""
        item["availability_date_human"] = backorder.strftime("%-d %B %Y")
    by_id = {i["id"]: i for i in items}

    for folder in ("products", "images", "collections", "pages"):
        shutil.rmtree(ROOT / folder, ignore_errors=True)
        (ROOT / folder).mkdir()

    drawn = {}
    for item in items:
        key = item["image_kind_key"]
        target = ROOT / "images" / f"{item['slug']}.png"
        if key in drawn:
            shutil.copyfile(drawn[key], target)
        else:
            draw_product(item["kind"], COLORS[item["color"]], target)
            drawn[key] = target
        (ROOT / "products" / f"{item['slug']}.html").write_text(product_page(item, by_id))

    listed = listing_items(items)
    for slug, label in CATEGORIES.items():
        cards = "\n".join(card(i, "../") for i in listed if i["category"] == slug)
        body = f'<div class="container"><p class="breadcrumbs"><a href="../index.html">Home</a> / {label}</p><h1>{label}</h1><div class="grid">{cards}</div></div>'
        (ROOT / "collections" / f"{slug}.html").write_text(render(f"{label} | {STORE}", body, depth=1))

    for slug, (title, content) in STATIC_PAGES.items():
        (ROOT / "pages" / f"{slug}.html").write_text(text_page(title, content))

    featured = [i for i in listed if i["availability"] == "in_stock"]
    rng.shuffle(featured)
    on_sale = [i for i in listed if i["sale"] and i["availability"] != "out_of_stock"][:8]
    tiles = "".join(f'<a href="collections/{s}.html">{l}</a>' for s, l in CATEGORIES.items())
    home = f"""<section class="hero"><div class="container">
  <h1>Everyday basics, made to last.</h1>
  <p>Clothing, home goods, and gifts at fair prices. Free shipping over {money(FREE_SHIPPING_FROM)} and free 30-day returns.</p>
  <a class="btn" href="collections/clothing.html">Shop clothing</a>
</div></section>
<section class="block"><div class="container"><h2>Shop by category</h2><div class="category-tiles">{tiles}</div></div></section>
<section class="block"><div class="container"><h2>New arrivals</h2><div class="grid">{''.join(card(i, '') for i in featured[:8])}</div></div></section>
<section class="block"><div class="container"><h2>On sale</h2><div class="grid">{''.join(card(i, '') for i in on_sale)}</div></div></section>"""
    verification = '<meta name="google-site-verification" content="Q5kXT0tfCAhO3V26Q2oP6H8tgqe0-rZKNG3lsnStoQI" />'
    (ROOT / "index.html").write_text(render(f"{STORE} | Everyday clothing and home goods", home, head_extra=verification))

    cart = f"""<div class="container page" style="max-width:980px"><h1>Your cart</h1>
<div id="cart-empty" hidden><p>Your cart is empty.</p><a class="btn" href="index.html">Continue shopping</a></div>
<div id="cart-filled" hidden>
  <table class="cart"><thead><tr><th></th><th>Product</th><th>Price</th><th>Qty</th><th>Total</th><th></th></tr></thead><tbody id="cart-body"></tbody></table>
  <div class="cart-summary">
    <p>Subtotal: <strong id="cart-subtotal"></strong></p>
    <p>Shipping: <strong id="cart-shipping"></strong></p>
    <p>Total: <strong id="cart-total"></strong></p>
    <a class="btn" href="checkout.html">Checkout</a>
  </div>
</div></div>"""
    (ROOT / "cart.html").write_text(render(f"Cart | {STORE}", cart))

    checkout = f"""<div class="container page"><h1>Checkout</h1>
<form id="checkout-form" class="checkout">
  <input required placeholder="Full name" autocomplete="name">
  <input required type="email" placeholder="Email" autocomplete="email">
  <input required placeholder="Street address" autocomplete="street-address">
  <input required placeholder="City" autocomplete="address-level2">
  <input required placeholder="Phone" autocomplete="tel">
  <button class="btn" type="submit">Place order</button>
</form>
<p id="checkout-result" class="notice" hidden>Thanks! This is a demo store for catalog integration testing, so no order was placed and nothing was charged.</p>
</div>"""
    (ROOT / "checkout.html").write_text(render(f"Checkout | {STORE}", checkout))

    rows = ["\t".join(FEED_COLUMNS)]
    for item in items:
        values = {
            "id": item["id"], "item_group_id": item["group"], "title": item["title"], "description": item["description"],
            "link": item["url"], "image_link": item["image"], "availability": item["availability"],
            "availability_date": item["availability_date"], "price": f"{item['price']:.2f} {CURRENCY}",
            "sale_price": f"{item['sale']:.2f} {CURRENCY}" if item["sale"] else "", "condition": "new", "brand": STORE,
            "identifier_exists": "no", "google_product_category": item["gpc"],
            "product_type": f"{CATEGORIES[item['category']]} > {item['ptype']}", "color": item["color"], "size": item["size"],
            "gender": item["gender"], "age_group": item["age_group"], "material": item["material"],
        }
        rows.append("\t".join(str(values[c]) for c in FEED_COLUMNS))
    (ROOT / "feed.tsv").write_text("\n".join(rows) + "\n")

    urls = [f"{BASE_URL}/"] + [f"{BASE_URL}/collections/{s}.html" for s in CATEGORIES] + [i["url"] for i in items]
    urls += [f"{BASE_URL}/pages/{s}.html" for s in STATIC_PAGES]
    sitemap = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap}</urlset>\n')
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")

    print(f"{len(items)} products, {len(drawn)} unique images, {len(listed)} listing cards")


if __name__ == "__main__":
    main()
