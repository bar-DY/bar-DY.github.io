"""Build the Harbor Lane demo store from real products in data/products.json.

Run fetch_products.py first, then:  .venv/bin/python generate.py
"""
import html
import json
import random
import shutil
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_URL = "https://bar-dy.github.io"
STORE = "Harbor Lane"
COUNTRY = "US"
CURRENCY = "USD"
SYMBOL = "$"
FREE_SHIPPING_FROM = 50
SHIPPING_COST = 5.99
ILS_PER_USD = 3.6  # data/products.json keeps price ranges in shekels
SEED = 42
ROOT = Path(__file__).parent
VERIFICATION = '<meta name="google-site-verification" content="Q5kXT0tfCAhO3V26Q2oP6H8tgqe0-rZKNG3lsnStoQI" />'
CREDIT = (
    'Product data and photos from <a href="https://world.openfoodfacts.org">Open Food Facts</a> and '
    '<a href="https://world.openbeautyfacts.org">Open Beauty Facts</a> contributors, under the ODbL and CC BY-SA 3.0 licences.'
)

# Open Food Facts is crowd-sourced, so a few entries need fixing before they look like a shop's catalog.
BRAND_FIXES = {
    "Lindt Sprungli Sas": "Lindt", "Kellogg S Produits Aliment Sas": "Kellogg's", "Pepsico France": "Quaker",
    "Carrefour France": "Carrefour", "Weetabix Limited": "Weetabix", "Pladis (UK) Limited": "Ritz",
    "L'Oreal Norge As": "L'Oréal Paris", "Galletas Gullon S.A.": "Gullón", "Shampoo": "TRESemmé",
    "Head Shoulders": "Head & Shoulders", "Schwarzkopf & Henkel": "Syoss", "Narta Homme": "Narta",
}
NAME_FIXES = {
    "Flouride Toothpaste": "Fluoride Toothpaste", "Tresemme Low Sulphate 200Ml": "Low Sulphate Shampoo",
    "Cruesli Chocolat noir": "Cruesli Dark Chocolate", "Schweppes citron 1l": "Schweppes Lemon",
}
NAMES_BY_GTIN = {
    "42105220": "Classic", "54491472": "Original Taste", "5449000008046": "Original Taste Slim Can",
    "5449000036919": "Hawai Pineapple", "5449000236623": "Peach Hibiscus", "8410376009392": "Fibre Biscuits, Sugar Free",
    "6111031005576": "Original", "5039303005004": "Smooth Medium Roast", "5900617002983": "Chocolate Granola",
}
BRANDS_BY_GTIN = {"5900617002983": "Nutrition & Santé"}
EXCLUDE = {
    # Wrong category or too vague to sell
    "5060482840209", "6111250477567", "0152143640831", "6111252422978", "6920354822193", "6111101001361",
    "3168930000020", "5449000133335",
    # Duplicate title
    "5059697684616",
    # Not in English
    "3564700257647", "3045140105106", "6111017047873", "3286010022042", "8480000512239", "4070765006520",
    "3560070614202", "3272770094412", "3451790988677", "3497917000136", "5449000334343", "7622300685782",
}

HANDLING_DAYS = (0, 1)
TRANSIT_DAYS = (2, 5)
FEED_HEADERS = {
    "shipping": "shipping(country:service:price:min_handling_time:max_handling_time:min_transit_time:max_transit_time)",
}
FEED_COLUMNS = [
    "id", "title", "description", "link", "image_link", "availability", "availability_date", "price", "sale_price",
    "condition", "brand", "gtin", "google_product_category", "product_type", "shipping",
]


def esc(text):
    return html.escape(str(text), quote=True)


def money(value):
    return f"{SYMBOL}{value:.2f}"


def tidy_name(name):
    name = NAME_FIXES.get(name, name)
    words = [w.capitalize() if w.isupper() and len(w) > 3 else w for w in name.split()]
    name = " ".join(words)
    return name[0].upper() + name[1:]


def build_catalog(rng, raw_products):
    backorder = datetime.now(timezone.utc) + timedelta(days=14)
    items = []
    for raw in raw_products:
        if raw["gtin"] in EXCLUDE:
            continue
        name = NAMES_BY_GTIN.get(raw["gtin"]) or tidy_name(raw["name"])
        brand = BRANDS_BY_GTIN.get(raw["gtin"]) or BRAND_FIXES.get(raw["brand"], raw["brand"])
        title = name if name.lower().startswith(brand.lower()) else f"{brand} {name}"
        if raw["quantity"] and raw["quantity"].lower().replace(" ", "") not in title.lower().replace(" ", ""):
            title = f"{title}, {raw['quantity']}"
        title = title[:150]
        low, high = raw["price_range"]
        base = round(rng.randint(low, high) / ILS_PER_USD, 1) - 0.01
        status = rng.choices(["in_stock", "out_of_stock", "backorder"], weights=[86, 10, 4])[0]
        item_id = f"HL-{raw['gtin']}"
        items.append({
            "id": item_id, "slug": item_id.lower(), "gtin": raw["gtin"], "brand": brand, "title": title,
            "description": (
                f"{title}. Genuine {brand} product, sold by {STORE} and shipped from our US warehouse. "
                f"See the packaging for ingredients, allergens, and usage instructions."
            ),
            "category": raw["category"], "category_label": raw["category_label"],
            "gpc": raw["google_product_category"], "price": base,
            "sale": round(base * 0.85, 2) if rng.random() < 0.2 else None,
            "availability": status,
            "availability_date": backorder.strftime("%Y-%m-%dT00:00Z") if status == "backorder" else "",
            "availability_date_human": backorder.strftime("%-d %B %Y"),
            "url": f"{BASE_URL}/products/{item_id.lower()}.html",
            "image": f"{BASE_URL}/images/{raw['gtin']}.jpg", "image_rel": f"images/{raw['gtin']}.jpg",
            "source_url": raw["source_url"], "source": raw["source"],
        })
    return items


def price_html(item):
    if item["sale"]:
        return f'<span class="price"><s>{money(item["price"])}</s><span class="now">{money(item["sale"])}</span></span>'
    return f'<span class="price">{money(item["price"])}</span>'


def render(title, body, categories, depth=0, head_extra="", description=""):
    up = "../" * depth
    nav = "".join(f'<a href="{up}collections/{slug}.html">{esc(label)}</a>' for slug, label in categories.items())
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description or f'{STORE}: snacks, drinks, coffee, and personal care, delivered across the US.')}">
  <link rel="stylesheet" href="{up}assets/style.css">
  <script src="{up}assets/cart.js" defer></script>
  {head_extra}
</head>
<body>
  <div class="announcement">Free shipping on orders over {money(FREE_SHIPPING_FROM)} · Delivery in 2-5 business days</div>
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
        <div><h4>{STORE}</h4><p>Snacks, drinks, coffee, and personal care from brands you know, delivered across the US.</p></div>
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
      <div class="legal">
        <p>© {datetime.now().year} {STORE}. Demo store for catalog integration testing. Orders are not processed or charged.</p>
        <p>{CREDIT}</p>
      </div>
    </div>
  </footer>
</body>
</html>
"""


def card(item, up):
    badge = ""
    if item["availability"] == "out_of_stock":
        badge = '<span class="badge oos">Sold out</span>'
    elif item["sale"]:
        badge = '<span class="badge">Sale</span>'
    return f"""<a class="card" href="{up}products/{item['slug']}.html">
  <img src="{up}{item['image_rel']}" alt="{esc(item['title'])}" loading="lazy" width="400" height="400">
  <div class="info"><p class="name">{esc(item['title'])}</p>{price_html(item)} {badge}</div>
</a>"""


def product_page(item, categories):
    stock_text, disabled = {
        "in_stock": ('<p class="stock in">In stock, ships in 1-3 business days</p>', ""),
        "out_of_stock": ('<p class="stock out">Sold out</p>', "disabled"),
        "backorder": (f'<p class="stock back">On backorder, ships from {item["availability_date_human"]}</p>', ""),
    }[item["availability"]]
    offer_price = item["sale"] or item["price"]
    schema = {
        "@context": "https://schema.org", "@type": "Product", "sku": item["id"], "gtin13": item["gtin"],
        "name": item["title"], "description": item["description"], "image": item["image"],
        "brand": {"@type": "Brand", "name": item["brand"]},
        "offers": {
            "@type": "Offer", "url": item["url"], "price": f"{offer_price:.2f}", "priceCurrency": CURRENCY,
            "itemCondition": "https://schema.org/NewCondition",
            "availability": "https://schema.org/" + {"in_stock": "InStock", "out_of_stock": "OutOfStock", "backorder": "BackOrder"}[item["availability"]],
        },
    }
    if len(item["gtin"]) != 13:
        schema.pop("gtin13")
        schema["gtin"] = item["gtin"]
    details = [("Brand", item["brand"]), ("Barcode (GTIN)", item["gtin"]), ("SKU", item["id"]), ("Category", item["category_label"])]
    dl = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in details)
    body = f"""<div class="container">
  <p class="breadcrumbs"><a href="../index.html">Home</a> / <a href="../collections/{item['category']}.html">{esc(item['category_label'])}</a> / {esc(item['title'])}</p>
  <div class="product">
    <div class="gallery"><img src="../{item['image_rel']}" alt="{esc(item['title'])}" width="800" height="800"></div>
    <div>
      <h1>{esc(item['title'])}</h1>
      {price_html(item)}
      {stock_text}
      <div class="qty-row">
        <input id="qty" type="number" min="1" value="1" aria-label="Quantity">
        <button class="btn" data-add-to-cart {disabled} data-id="{esc(item['id'])}" data-title="{esc(item['title'])}"
          data-price="{offer_price:.2f}" data-image="../{item['image_rel']}" data-url="../products/{item['slug']}.html">{'Sold out' if disabled else 'Add to cart'}</button>
      </div>
      <ul class="perks">
        <li>Free shipping on orders over {money(FREE_SHIPPING_FROM)}</li>
        <li>Unopened items can be returned within 14 days</li>
        <li>Prices exclude sales tax</li>
      </ul>
      <div class="details"><p>{esc(item['description'])}</p><dl>{dl}</dl>
        <p class="credit">Product data and photo: <a href="{item['source_url']}">{item['source']}</a> contributors (ODbL, CC BY-SA 3.0).</p>
      </div>
    </div>
  </div>
</div>"""
    head = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'
    return render(f"{item['title']} | {STORE}", body, categories, depth=1, head_extra=head, description=item["description"])


STATIC_PAGES = {
    "about": ("About us", f"""
<p>{STORE} is a small online grocery and personal care shop. We stock popular snacks, drinks, coffee, tea, and toiletries from brands you know, and ship them across the United States.</p>
<p>This site is a demo store built to test product catalog integrations. Orders placed here are not processed or charged.</p>
<p>{CREDIT}</p>"""),
    "contact": ("Contact us", """
<p>Our customer service team answers Sunday to Thursday, 9:00 to 17:00.</p>
<h2>Email</h2><p>support@harborlane.example</p>
<h2>Phone</h2><p>+1 555-010-0100</p>
<h2>Address</h2><p>Harbor Lane Inc., 10 Example Street, Springfield, USA</p>"""),
    "shipping": ("Shipping", f"""
<p>We ship to all addresses in the 50 US states.</p>
<h2>Costs</h2><p>Standard shipping is {money(SHIPPING_COST)}. Orders over {money(FREE_SHIPPING_FROM)} ship free.</p>
<h2>Delivery times</h2><p>We dispatch in-stock orders within 1 business day. Delivery takes 2 to 5 business days. Backordered items ship from the date shown on the product page.</p>"""),
    "returns": ("Returns and refunds", """
<p>You can return unopened items in their original packaging within 14 days of delivery.</p>
<h2>How to return</h2><p>Email support@harborlane.example with your order number. We send a prepaid return label within 1 business day.</p>
<h2>Refunds</h2><p>We refund the original payment method within 14 days of receiving the return.</p>
<h2>Damaged items</h2><p>If an item arrives damaged or past its best-before date, email us a photo within 7 days and we'll refund or replace it.</p>"""),
    "faq": ("FAQ", f"""
<h2>Do prices include sales tax?</h2><p>No. Prices are in US dollars. Sales tax is added at checkout based on your shipping address.</p>
<h2>Are the products genuine?</h2><p>Yes. We sell original branded products. Each product page shows the brand and barcode.</p>
<h2>When is shipping free?</h2><p>On orders over {money(FREE_SHIPPING_FROM)}.</p>"""),
    "terms": ("Terms of service", f"""
<p>These terms apply to purchases from {STORE}. By placing an order you agree to them.</p>
<h2>Prices</h2><p>Prices are in US dollars and exclude sales tax. We may correct obvious pricing errors before dispatch.</p>
<h2>Demo notice</h2><p>This is a demo store for catalog integration testing. No orders are processed or charged.</p>"""),
    "privacy": ("Privacy policy", f"""
<p>{STORE} collects only the information needed to process orders: name, address, email, and phone number.</p>
<h2>Cookies</h2><p>The site stores your cart in your browser's local storage. We don't use advertising cookies.</p>
<h2>Your rights</h2><p>Email support@harborlane.example to see or delete the data we hold about you.</p>"""),
}


def main():
    raw_products = json.loads((ROOT / "data" / "products.json").read_text())
    rng = random.Random(SEED)
    items = build_catalog(rng, raw_products)
    categories = OrderedDict((i["category"], i["category_label"]) for i in items)

    for folder in ("products", "collections", "pages"):
        shutil.rmtree(ROOT / folder, ignore_errors=True)
        (ROOT / folder).mkdir()

    for item in items:
        assert (ROOT / item["image_rel"]).exists(), item["image_rel"]
        (ROOT / "products" / f"{item['slug']}.html").write_text(product_page(item, categories))

    for slug, label in categories.items():
        cards = "\n".join(card(i, "../") for i in items if i["category"] == slug)
        body = f'<div class="container"><p class="breadcrumbs"><a href="../index.html">Home</a> / {esc(label)}</p><h1>{esc(label)}</h1><div class="grid">{cards}</div></div>'
        (ROOT / "collections" / f"{slug}.html").write_text(render(f"{label} | {STORE}", body, categories, depth=1))

    for slug, (title, content) in STATIC_PAGES.items():
        body = f'<div class="container page"><h1>{esc(title)}</h1>{content}</div>'
        (ROOT / "pages" / f"{slug}.html").write_text(render(f"{title} | {STORE}", body, categories, depth=1))

    in_stock = [i for i in items if i["availability"] == "in_stock"]
    featured = rng.sample(in_stock, min(8, len(in_stock)))
    on_sale = [i for i in items if i["sale"] and i["availability"] != "out_of_stock"][:8]
    tiles = "".join(f'<a href="collections/{s}.html">{esc(l)}</a>' for s, l in categories.items())
    first = next(iter(categories))
    home = f"""<section class="hero"><div class="container">
  <h1>The brands you love, delivered.</h1>
  <p>Snacks, drinks, coffee, and personal care at fair prices. Free shipping over {money(FREE_SHIPPING_FROM)}.</p>
  <a class="btn" href="collections/{first}.html">Start shopping</a>
</div></section>
<section class="block"><div class="container"><h2>Shop by category</h2><div class="category-tiles">{tiles}</div></div></section>
<section class="block"><div class="container"><h2>Popular now</h2><div class="grid">{''.join(card(i, '') for i in featured)}</div></div></section>
<section class="block"><div class="container"><h2>On sale</h2><div class="grid">{''.join(card(i, '') for i in on_sale)}</div></div></section>"""
    (ROOT / "index.html").write_text(render(f"{STORE} | Snacks, drinks, and personal care", home, categories, head_extra=VERIFICATION))

    cart = """<div class="container page" style="max-width:980px"><h1>Your cart</h1>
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
    (ROOT / "cart.html").write_text(render(f"Cart | {STORE}", cart, categories))

    checkout = """<div class="container page"><h1>Checkout</h1>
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
    (ROOT / "checkout.html").write_text(render(f"Checkout | {STORE}", checkout, categories))

    rows = ["\t".join(FEED_HEADERS.get(c, c) for c in FEED_COLUMNS)]
    for item in items:
        values = {
            "id": item["id"], "title": item["title"], "description": item["description"], "link": item["url"],
            "image_link": item["image"], "availability": item["availability"], "availability_date": item["availability_date"],
            "price": f"{item['price']:.2f} {CURRENCY}", "sale_price": f"{item['sale']:.2f} {CURRENCY}" if item["sale"] else "",
            "condition": "new", "brand": item["brand"], "gtin": item["gtin"], "google_product_category": item["gpc"],
            "product_type": item["category_label"],
            # Every product costs less than the free-shipping threshold, so each one ships at the standard rate.
            "shipping": f"{COUNTRY}:Standard:{SHIPPING_COST:.2f} {CURRENCY}:{HANDLING_DAYS[0]}:{HANDLING_DAYS[1]}:{TRANSIT_DAYS[0]}:{TRANSIT_DAYS[1]}",
        }
        rows.append("\t".join(str(values[c]).replace("\t", " ") for c in FEED_COLUMNS))
    (ROOT / "feed.tsv").write_text("\n".join(rows) + "\n")

    urls = [f"{BASE_URL}/"] + [f"{BASE_URL}/collections/{s}.html" for s in categories] + [i["url"] for i in items]
    urls += [f"{BASE_URL}/pages/{s}.html" for s in STATIC_PAGES]
    sitemap = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap}</urlset>\n')
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    print(f"{len(items)} products in {len(categories)} categories")


if __name__ == "__main__":
    main()
