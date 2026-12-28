# J.FLEX LEATHER V2 — Obsidian Gold private preview
Separate private preview from Portfolio V3. Run with Python 3.12, PREVIEW_PASSWORD and ADMIN_PASSWORD (different, 16 chars minimum). `python test_preview.py` tests auth, private inbox, chat, consultation, customer registration/login, request isolation, missing Shopify and privacy. `browser_test.py` is a Playwright desktop/mobile smoke test, requires actual Chromium installation. Set HOST=0.0.0.0 and HTTPS_ONLY=1 behind HTTPS. Preview login: /preview-login. Admin: Basic auth username admin. Database is preview-only SQLite: free Render filesystem may reset; use no sensitive or real customer data. 
## Shopify
This preview does not fabricate products. The connected Shopify Admin tool returned operation_not_allowed (billing/plan), so no live store actions occurred. Once reactivated, set SHOPIFY_DOMAIN to verified *.myshopify.com, SHOPIFY_STOREFRONT_TOKEN to a Storefront access token for published products and carts, and SHOPIFY_API_VERSION to a supported version. The adapter queries published catalogue and creates a hosted checkout via Storefront API. Not live-tested; do not enable production sales before credentials, products, prices, inventory, payment, market, shipping and legal policies are validated. Shopify customer/order history is not integrated; this local dashboard manages only preview custom/studio requests. No email notification unless SMTP configured. No reviews or products fabricated. Existing editorial concepts from portfolio are labeled. 
## Research
See AUDIT.md for 60 attempted public-entry website audits. Not a full comparative performance or transaction audit.

### Editorial redesign
The available approved direction (Royal Black & Champagne Gold, cinematic fashion photography, original luxury navigation) was applied; the exact previously selected screenshot was not recoverable. Previous editorial concept images were preserved and explicitly labeled. Collection menu, women/men/footwear search routes, optional custom measurements, and accessible mobile utilities have been added. No fabricated product cards, prices, reviews or fulfillment promises. The preview remains private; production and portfolio branches/services are not modified.

### Etsy catalogue import (20 December 2026)
J.FLEX branding and 256 verified public Etsy listings, 2,214 image URLs, current USD sale prices, original list prices, descriptions, material and variant fields. The extra CSV-only listing was excluded because it was not present in the public shop. Sale price and primary-image ordering were checked against all public shop cards. The source is a dated snapshot, not an Etsy API connection; actual transactions and variant selection occur on Etsy. Shopify is still optional and not configured. No customer, order or review records were imported. All preview authentication and noindex safeguards remain in effect.


## V2 upgrade
One consolidated responsive stylesheet, separate editorial text and photographs, clear type hierarchy, reduced-motion and keyboard focus states. The original Etsy catalogue is intact. Listing descriptions are formatted without inventing product claims. Real listed colors (with illustrative, not exact-product-color swatches), selectable preferences and a measurement guide do not imply variant-level availability or pricing. Website checkout links to Etsy for those products.

My J.FLEX is a dedicated account page. Guest wishlist stays in the browser; the signed-in wishlist is saved server-side and isolated per account. Import guest items explicitly. Optional measurements can be saved, cleared, or copied to an atelier enquiry. Requests are associated with the signed-in session. Use test information only: this preview uses local SQLite and the free Render filesystem may reset. No live orders, customer email verification, Shopify checkout or stock updates have been activated. Concierge retains its real admin inbox; it does not promise immediate replies.

Run `python test_preview.py` for API, authorization, account isolation, measurement validation, catalogue compression and static markup checks. Run `python browser_test.py` with Playwright and a real installed Chromium (set CHROMIUM_PATH if needed). In the edit environment, the Chromium shell wrapper existed but its executable was missing, so the automated viewport suite could not launch. The browser test deliberately aborts external image downloads, so it is not a live-image availability test.


## Five-round editorial refinement
1. Saint Laurent-inspired focus on original campaign-led identity: controllable announcement rotation and restrained translucent navigation.
2. LOEWE/Burberry editorial storytelling benchmark: interactive three-look still-photo slideshow (not filmed footage), asymmetric photography, original catalogue links, pause/manual controls.
3. NET-A-PORTER and AllSaints shopping benchmark: alternate catalogue density, active filter removal, photographic search, mobile touch gallery and keyboard arrow controls.
4. Client services: useful concierge templates that fill the draft without sending; account shortcuts, measurement guidance and saved-measurement status.
5. Regression: checked source references for genuine catalog images, unique markup IDs, protected routes, keyboard/readability styling and reduced motion, added editorial controls test. No production deployment or integrations fabricated. Automated responsive browser suite remains dependent on installed Chromium.

## Five-pass house redesign (December 20, 2026)

The preview adds independent authenticated collection, atelier, lookbook, studio and contact views through the shared frontend, plus dedicated story, client care, size guide and preview privacy pages. Existing legacy anchors and catalogue data remain available. The home places the wardrobe earlier; the default editorial ordering uses five known listing IDs, not invented new arrivals. The product cards expose original titles, genuine prices, variant hints, wishlist and quick view. Actual variants and purchase confirmation remain on Etsy. The account and admin inbox were restyled without changing their access rules.

Benchmark references: Saint Laurent UK leather collection (density controls and restrained product naming), AllSaints leather sizing guidance (fit information), and NET-A-PORTER leather product pages (size/fit and delivery detail separation). These are functional design benchmarks, not copies of their interfaces, products or photographs.

Each of five passes was checked with the local API/markup suite; the fifth adds protected-route/link/photo/header tests and contact-to-inbox verification. The actual mobile browser suite remains unavailable where the installed Chromium launcher lacks a binary; validate real photos and responsive behavior in an available browser. No production change, no fabricated product images, no real checkout or Shopify connection.

### V40 account and media readiness

The preview runs SQLite on the free Render service. Its local data is not durable across hosting deployments or restarts. Do not enter real customer details. A dedicated persistent data store, backup and recovery policy, account verification and an authorized migration are required before commercial launch. For a future mounted SQLite volume, configure DB_PATH to a secured existing mount (outside public assets), use a single instance, and arrange an operator-managed backup/restore workflow. Do not mark production storage as active just because SQLite opens.

Site prices are catalogue snapshots. Etsy remains the checkout, availability, delivery and return authority for imported pieces. The site does not collect payment details.
