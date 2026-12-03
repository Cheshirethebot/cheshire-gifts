# Notes for whoever edits this repo next

- Read README.md and docs/weekly-blog.md first.
- Public repo: never commit secrets, tokens, passwords or personal data.
- Facts about products come only from data/products.json (synced from Amazon) and data/product_copy.json. Do not invent ranks, ratings, delivery dates or reviews. Show a rank only when it is #1 (site.json max_rank_shown = 1).
- Home page wording: "US small business since 2020" (not "family business since").
- Domain: cheshire.gifts (apex). Mail stays on solutions@cheshire-gifts.com.
- Keep portable: settings in data/site.json, no hard-coded machine paths, no localhost links.
- Before committing: python tools/images.py && python build.py && python build.py --preview; check for broken links.
- public/ IS committed: the server mirrors public/ from main every 2 minutes, so every push to main goes live. Never commit public-preview/.
- All site and blog text goes through the humanizer pass in docs/writing-style.md before committing (owner's rule).
