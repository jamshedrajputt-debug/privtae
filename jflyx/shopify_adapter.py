"""Optional read-only published catalogue and Shopify-hosted cart handoff."""
import os,re,json,urllib.request
DOMAIN=os.getenv("SHOPIFY_DOMAIN","")
TOKEN=os.getenv("SHOPIFY_STOREFRONT_TOKEN","")
VERSION=os.getenv("SHOPIFY_API_VERSION","2026-10")
def configured(): return bool(re.fullmatch(r"[a-zA-Z0-9-]+\.myshopify\.com",DOMAIN) and TOKEN and re.fullmatch(r"20\d\d-(01|04|07|10)",VERSION))
def graphql(query,variables=None):
    if not configured(): raise RuntimeError("Shopify is not configured")
    req=urllib.request.Request(f"https://{DOMAIN}/api/{VERSION}/graphql.json",data=json.dumps({"query":query,"variables":variables or {}}).encode(),headers={"Content-Type":"application/json","X-Shopify-Storefront-Access-Token":TOKEN})
    with urllib.request.urlopen(req,timeout=8) as r: data=json.load(r)
    if data.get("errors"): raise RuntimeError("Shopify API unavailable")
    return data["data"]
def catalogue():
    if not configured():return {"state":"unconfigured","products":[]}
    try:
        data=graphql('''query Catalogue { products(first: 50) { nodes { id title description productType featuredImage { url altText } variants(first: 30) { nodes { id title availableForSale price { amount currencyCode } } } } } }''')
        return {"state":"connected","products":data["products"]["nodes"]}
    except Exception:return {"state":"unavailable","products":[]}
def checkout(lines):
    if not configured():raise RuntimeError("Shopify checkout is not configured")
    data=graphql('''mutation CreateCart($lines: [CartLineInput!]!) { cartCreate(input: {lines: $lines}) { cart { checkoutUrl } userErrors { message } } }''',{"lines":lines})
    result=data["cartCreate"]
    url=(result.get("cart") or {}).get("checkoutUrl","")
    if result.get("userErrors") or not url.startswith("https://"):raise RuntimeError("Shopify could not create the cart")
    return url
