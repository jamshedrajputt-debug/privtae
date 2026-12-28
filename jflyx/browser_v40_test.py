"""Optional browser smoke suite. Requires a real Playwright Chromium binary.
Runs against an isolated temporary database; does not create live customer data.
"""
import os, subprocess, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=ROOT) as temp:
    proc=subprocess.Popen(["python","server.py"],cwd=ROOT,env={**os.environ,"PREVIEW_PASSWORD":"test-preview-only-1234","ADMIN_PASSWORD":"test-admin-only-5678","DB_PATH":temp+"/preview.db","PORT":"8767"})
    try:
        time.sleep(.6)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH","/usr/bin/chromium"),args=["--no-sandbox"])
            for w,h in [(320,720),(360,800),(390,844),(430,932),(768,1024),(1440,900)]:
                ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion="reduce",is_mobile=w<500,has_touch=w<500)
                page=ctx.new_page()
                errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                page.route("https://i.etsystatic.com/**",lambda r:r.abort())
                base="http://127.0.0.1:8767"
                def overflow(): assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(w,page.url)
                page.goto(base+"/atelier.html");expect(page.locator("#custom-form")).to_be_visible();overflow()
                form=page.locator("#custom-form")
                form.locator("[name=unit]").select_option("in")
                expect(form.locator("[name=length]")).to_have_attribute("max","118.1")
                form.locator("[name=unit]").select_option("cm")
                expect(form.locator("[name=length]")).to_have_attribute("max","300")
                for key,value in [("name","V40 browser test"),("email",f"test{w}@example.com"),("colour","Black"),("waist","85"),("message","Temporary test design brief")]:
                    form.locator(f"[name={key}]").fill(value)
                form.locator("[name=material]").select_option("Leather")
                form.locator("[name=consent]").check()
                form.locator("button[type=submit]").click();expect(form.locator(".feedback")).to_contain_text("Reference")
                page.goto(base+"/lookbook.html");expect(page.locator("[data-look-slide='0']")).to_be_visible();overflow()
                page.locator("[data-look-jump='2']").click();expect(page.locator("[data-look-slide='2']")).to_be_visible()
                expect(page.locator("[data-look-jump='2']")).to_have_attribute("aria-pressed","true")
                page.locator("#look-prev").click();expect(page.locator("[data-look-slide='1']")).to_be_visible()
                page.goto(base+"/collection.html");expect(page.locator("#catalogue .etsy-product").first).to_be_visible();overflow()
                page.locator("#product-search").fill("PVC dresses");expect(page.locator("#catalogue .etsy-product").first).to_be_visible()
                page.locator("[data-open=search]").first.click();page.locator("#dialog-body input[type=search]").fill("cognac leather")
                expect(page.locator(".v40-search-results .search-piece").first).to_be_visible()
                page.locator("#dialog-body .v40-search-form button").click();expect(page.locator("#product-search")).to_have_value("cognac leather")
                page.goto(base+"/product.html?id=4594400427");expect(page.locator("#product-detail")).to_be_visible();overflow()
                assert page.locator("#buy-piece").get_attribute("href")=="https://www.etsy.com/listing/4594400427"
                page.locator("#next-photo").click();expect(page.locator("#photo-count")).to_contain_text("2 /")
                ctx.close();assert not errors,errors
                print("V40 browser check passed:",w,h)
            browser.close()
    finally:
        proc.terminate();proc.wait()
