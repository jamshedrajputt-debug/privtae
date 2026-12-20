"""Verified public Etsy listing snapshot, 2026-12-20; no order or customer data."""
import base64,gzip,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PRODUCTS=json.loads(gzip.decompress(base64.b64decode(''.join(p.read_text() for p in sorted((ROOT/'etsy_data').glob('*.b64'))))))
def etsy_catalogue():
    return {'state':'etsy','source':'Etsy listing export and public sale prices','captured':'2026-12-20','products':PRODUCTS}
