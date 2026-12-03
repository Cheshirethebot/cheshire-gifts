# Cheshire Gifts site: monthly review (first Monday of the month, about 30 minutes)

| Step | Where | What to look for | Action |
|---|---|---|---|
| 1. Search Console | Performance, last 28 days | Queries with many impressions but position 8-20 | Add the phrase to that page's title, intro or a FAQ |
| 2. Buy clicks | n8n click counter (once switched on) | Pages with views but few Buy clicks | Move the Buy button up, change the hero photo or copy |
| 3. Amazon Attribution | Seller Central > Attribution | Orders and Brand Referral Bonus from the site | Keep tags in data/site.json "attribution" current |
| 4. Brand Analytics | bot database sp_ba_sqp | New top search phrases for our ASINs | Add a "Gifts for ..." page in data/landing.json if a new audience appears |
| 5. Seasons | data/site.json "seasons" | Next holiday within 6 weeks | Check dates, promo line, hero image, and that the collection has stock |
| 6. Catalog | data/products.json (hourly sync) | New or retired ASINs | Add copy in data/overrides.json and data/product_copy.json; hide retired ones |
| 7. Speed | PageSpeed Insights, phone, home + one product | LCP over 2.5 s or CLS over 0.1 | Check image sizes; rerun tools/images.py |
| 8. Content | data/guides.json | One new guide per month in season | Write from real questions customers ask |
