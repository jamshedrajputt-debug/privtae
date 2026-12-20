"""Authenticated storefront interaction and responsive regression checks."""
import os, subprocess, tempfile, time
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
 proc=subprocess.Popen(['python','server.py'],cwd=ROOT,env={**os.environ,'PREVIEW_PASSWORD':'test-preview-only-1234','ADMIN_PASSWORD':'test-admin-only-5678','DB_PATH':tmp+'/test.db','PORT':'8766'})
 try:
  time.sleep(.5)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
   for width,height in [(1440,900),(768,1024),(390,844),(360,800)]:
    ctx=browser.new_context(viewport={'width':width,'height':height},http_credentials={'username':'preview','password':'test-preview-only-1234'})
    page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    # External photo retrieval can be blocked in the test environment. Test real
    # catalogue URLs and UI behaviour without assuming remote image availability.
    page.route('https://i.etsystatic.com/**',lambda route:route.abort())
    assert page.goto('http://127.0.0.1:8766/',wait_until='domcontentloaded').status==200
    grid=page.locator('#catalogue')
    first=grid.locator('.etsy-product').first
    first.wait_for();assert grid.locator('.etsy-product').count()==12
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
    page.locator('#load-more').click();assert grid.locator('.etsy-product').count()==24
    page.locator('#product-search').fill('biker');page.wait_for_timeout(250);assert first.is_visible()
    page.locator('#product-search').fill('');page.wait_for_timeout(250)
    page.locator('#refine-panel summary').click()
    page.locator('#material-filter').select_option('PVC');assert first.is_visible()
    page.locator('#price-filter').select_option('250')
    assert all(float(v.replace('$','').replace(',',''))<=250 for v in grid.locator('.price-line strong').all_text_contents())
    page.locator('#clear-filters').click()
    first.locator('.wish-button').click();expect(page.locator('#wishlist-count')).to_have_text('1')
    page.locator('#wishlist-filter').click();assert grid.locator('.etsy-product').count()==1
    page.locator('#wishlist-filter').click()
    first.locator('.quick-view').focus();first.locator('.quick-view').click()
    assert page.locator('.product-gallery').is_visible()
    page.get_by_role('button',name='Close dialog').click()
    href=first.locator('.product-photo').get_attribute('href')
    page.locator('#catalogue .product-photo').first.click()
    page.locator('#piece-title').wait_for();assert page.url.endswith(href)
    assert page.locator('#buy-piece').get_attribute('href')=='https://www.etsy.com/listing/'+href.split('=')[1]
    assert page.locator('#detail-thumbs button').count()>1
    choice=page.locator('.variant-choice').first
    choice.click();expect(choice).to_have_attribute('aria-pressed','true')
    expect(page.locator('.selection-summary')).to_contain_text('preferences only')
    assert page.locator('#buy-piece').is_enabled()
    assert page.locator('#photo-count').inner_text().startswith('1 /')
    page.locator('#next-photo').click();assert page.locator('#photo-count').inner_text().startswith('2 /')
    page.locator('#zoom-photo').click();assert page.locator('#photo-dialog').is_visible()
    page.keyboard.press('ArrowRight');assert page.locator('#zoom-count').inner_text().startswith('3 /')
    page.get_by_role('button',name='Close enlarged photo').click()
    assert page.locator('#related-grid .etsy-product').count()==4
    assert page.locator('#save-piece button').get_attribute('aria-pressed')=='true'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),('product',width)
    if width in (1440,390):page.screenshot(path=str(ROOT.parent/'tmp'/f'product-{width}.png'),full_page=True)
    page.get_by_text('Fit & customisation',exact=True).click()
    page.locator('#custom-piece').click()
    page.locator('#custom-form textarea').wait_for()
    assert href.split('=')[1] in page.locator('#custom-form textarea').input_value()
    page.locator('#recently-viewed').wait_for()
    if width<=800:
     page.get_by_role('button',name='Menu',exact=True).click();assert page.locator('#nav').is_visible()
    page.locator('#collection-menu summary').click();assert page.locator('.mega-panel').is_visible();page.keyboard.press('Escape');assert not page.locator('.mega-panel').is_visible()
    if width<=800:page.get_by_role('button',name='Menu',exact=True).click()
    page.get_by_role('button',name='Search catalogue').click();assert page.locator('#dialog-body input[type=search]').is_visible();page.get_by_role('button',name='Close dialog').click()
    page.get_by_role('button',name='Account',exact=True).click();page.locator('#account-form').wait_for()
    page.locator('#account-form input[name=email]').fill(f'view{width}@example.com');page.locator('#account-form input[name=password]').fill('test-password-123')
    page.get_by_role('button',name='Create account').click();expect(page.locator('#account-dashboard')).to_be_visible()
    page.locator('#import-guest').click();expect(page.locator('#saved-count')).to_have_text('1')
    page.locator('#measure-form input[name=chest]').fill('99');page.locator('#measure-form input[name=consent]').check()
    page.get_by_role('button',name='Save measurements').click();expect(page.locator('#measure-form .feedback')).to_contain_text('saved')
    page.reload();expect(page.locator('#saved-count')).to_have_text('1');expect(page.locator('#measure-form input[name=chest]')).to_have_value('99')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),('account',width)
    page.get_by_role('button',name='Sign out').click();expect(page.locator('#account-form')).to_be_visible()
    page.locator('#account-form input[name=email]').fill(f'view{width}@example.com');page.locator('#account-form input[name=password]').fill('test-password-123')
    page.get_by_role('button',name='Sign in',exact=True).click();expect(page.locator('#saved-count')).to_have_text('1');expect(page.locator('#measure-form input[name=chest]')).to_have_value('99')
    page.goto('http://127.0.0.1:8766/#atelier');expect(page.locator('#apply-measurements')).to_be_visible();page.locator('#apply-measurements').click();expect(page.locator('#custom-form input[name=chest]')).to_have_value('99')
    page.goto('http://127.0.0.1:8766/?open=chat');expect(page.locator('#chat-form')).to_be_visible()
    page.locator('#chat-form textarea').fill('Preview test concierge');page.locator('#chat-form button').click();expect(page.locator('#chat-log')).to_contain_text('Preview test concierge')
    page.get_by_role('button',name='Close dialog').click()
    
    assert not errors, errors
    print(f'{width}x{height}: filters, pagination, wishlist, product URL, photos/zoom, related, prefilled custom request, recent history, navigation, account wishlist/measurements, concierge and no overflow/JS errors PASS',flush=True)
    ctx.close()
   browser.close()
 finally:proc.terminate();proc.wait()
