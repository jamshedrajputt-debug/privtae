"""V44 motion smoke test using a temporary preview server and Chromium."""
import os, re, subprocess, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parent
BASE="http://127.0.0.1:8768"
with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
    proc=subprocess.Popen(["python","server.py"],cwd=ROOT,env={**os.environ,"PREVIEW_PASSWORD":"test-preview-local-only","ADMIN_PASSWORD":"test-admin-local-only","DB_PATH":tmp+"/preview.db","PORT":"8768"},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        time.sleep(.7)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH","/usr/bin/chromium"),args=["--no-sandbox"])
            for w,h in [(390,844),(1440,900)]:
                context=browser.new_context(viewport={"width":w,"height":h},is_mobile=w<500,has_touch=w<500,reduced_motion="no-preference")
                context.route("https://i.etsystatic.com/**",lambda r:r.abort())
                page=context.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                def overflow(): assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(w,page.url,page.evaluate("document.documentElement.scrollWidth"))
                def animated(selector):
                    loc=page.locator(selector).first
                    loc.scroll_into_view_if_needed()
                    page.wait_for_function("""s=>{const e=document.querySelector(s);return e&&['on','done'].includes(e.dataset.v44Run)}""",arg=selector,timeout=4000)
                    state=loc.get_attribute("data-v44-run")
                    if state=="on":
                        assert loc.evaluate("e=>getComputedStyle(e).animationName.startsWith('maison-')"),(w,selector)
                    overflow()
                    expect(loc).to_have_attribute("data-v44-run","done",timeout=4000)
                    assert loc.evaluate("e=>getComputedStyle(e).clipPath==='none'"),(w,selector)
                page.goto(BASE+"/",wait_until="domcontentloaded")
                expect(page.locator("#home")).to_have_attribute("data-v44-motion","hero")
                expect(page.locator("#home .signature-copy h1")).to_have_attribute("data-v44-motion", re.compile("text-"))
                page.wait_for_timeout(350)
                print("hero frame",w,page.locator("#home").evaluate("e=>[getComputedStyle(e).animationName,getComputedStyle(e).clipPath]"),flush=True)
                overflow()
                animated(".signature-category-image")
                animated(".v8-film-embed")
                animated(".editorial-full-film > video")
                animated(".v8-gallery-photo")
                animated(".signature-story-photo")
                page.goto(BASE+"/collection.html",wait_until="domcontentloaded")
                expect(page.locator("#catalogue .product-photo").first).to_be_visible(timeout=10000)
                animated("#catalogue .product-photo")
                alt=page.locator("#catalogue .piece-second").first
                if w>=500 and alt.count():
                    assert float(alt.evaluate("e=>getComputedStyle(e).opacity"))==0
                    alt.locator("..").hover();page.wait_for_timeout(600)
                    assert float(alt.evaluate("e=>getComputedStyle(e).opacity"))>.95
                page.goto(BASE+"/atelier.html");animated(".v40-atelier-photo");expect(page.locator("#custom-form")).to_be_visible()
                page.goto(BASE+"/lookbook.html");animated("[data-look-slide='0'] .look-primary")
                page.locator("#look-next").click();expect(page.locator("[data-look-slide='1']")).to_be_visible()
                animated("[data-look-slide='1'] .look-primary")
                page.goto(BASE+"/product.html?id=4594400427");expect(page.locator("#product-detail")).to_be_visible();animated(".detail-image")
                page.goto(BASE+"/about.html");expect(page.locator(".info-heading h1")).to_have_attribute("data-v44-motion","text-down");overflow()
                assert not errors,errors
                context.close()
                print("V44 motion passed",w,h,flush=True)
            context=browser.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
            context.route("https://i.etsystatic.com/**",lambda r:r.abort())
            page=context.new_page();page.goto(BASE+"/");assert page.locator("[data-v44-motion]").count()==0
            assert page.locator("body").evaluate("e=>!e.classList.contains('v44-page-intro')")
            expect(page.locator("#home h1")).to_be_visible()
            context.close()
            context=browser.new_context(java_script_enabled=False,viewport={"width":390,"height":844})
            page=context.new_page();page.goto(BASE+"/");expect(page.locator("#home h1")).to_be_visible();expect(page.locator(".signature-category-image").first).to_be_visible()
            context.close();browser.close()
            print("Reduced motion and JavaScript-off rendering passed",flush=True)
    finally:
        proc.terminate();proc.wait()
