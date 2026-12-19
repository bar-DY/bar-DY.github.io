# Harbor Lane demo store

A demo online store for testing a Google Merchant Center catalog integration. It isn't a real shop: orders aren't processed or charged.

- Store: https://bar-dy.github.io/
- Product feed (tab-separated): https://bar-dy.github.io/feed.tsv

Products are real (brands, EAN barcodes, photos) and come from [Open Food Facts](https://world.openfoodfacts.org) and [Open Beauty Facts](https://world.openbeautyfacts.org), under the ODbL and CC BY-SA 3.0 licences. Prices (USD, for the US market) and stock levels are made up.

## Rebuild

```bash
python3 -m venv .venv && .venv/bin/pip install pillow
.venv/bin/python fetch_products.py   # downloads products into data/ and photos into images/
.venv/bin/python generate.py         # builds the pages, feed.tsv, and sitemap.xml
```

`fetch_products.py` only fetches categories that have fewer than 12 saved products. Delete `data/products.json` to start over. `generate.py` holds the brand and name fixes and the list of excluded barcodes.
