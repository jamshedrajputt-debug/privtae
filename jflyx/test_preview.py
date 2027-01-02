import os, subprocess, tempfile, time, base64, json, urllib.request, urllib.error, unittest
from pathlib import Path
ROOT=Path(__file__).parent
V55_PHOTOS={"/assets/v55-"+name+".webp" for name in ("hero","wine","texture","film","jacket","tailoring","corset","back","architecture")}
class Preview(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(dir=ROOT);cls.proc=subprocess.Popen(['python','server.py'],cwd=ROOT,env={**os.environ,'PREVIEW_PASSWORD':'test-preview-only-1234','ADMIN_PASSWORD':'test-admin-only-5678','DB_PATH':cls.tmp.name+'/test.db','PORT':'8765'})
  time.sleep(.7)
 @classmethod
 def tearDownClass(cls): cls.proc.terminate();cls.proc.wait();cls.tmp.cleanup()
 def req(self,path,role='preview',body=None,cookie=None,csrf=True):
  headers={}
  if role:headers['Authorization']='Basic '+base64.b64encode((role+':'+('test-admin-only-5678' if role=='admin' else 'test-preview-only-1234')).encode()).decode()
  if cookie:headers['Cookie']=cookie
  if body is not None:
   headers['Content-Type']='application/json'
   if csrf:headers['X-MJ-Request']='1'
  req=urllib.request.Request('http://127.0.0.1:8765'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
  try:r=urllib.request.urlopen(req)
  except urllib.error.HTTPError as e:r=e
  with r:
   code,headers,data=r.status,r.headers,r.read()
  try:data=json.loads(data)
  except:pass
  return code,data,headers
 def test_01_auth(self):
  self.assertEqual(self.req('/index.html',None)[0],200);self.assertEqual(self.req('/admin.html')[0],401);self.assertEqual(self.req('/api/admin/inbox')[0],401);self.assertEqual(self.req('/index.html',role='preview')[0],200);self.assertEqual(self.req('/admin.html',role='admin')[0],200)
 def test_02_chat(self):
  _,_,h=self.req('/api/chat');cookie=h['Set-Cookie'].split(';')[0]
  self.assertEqual(self.req('/api/chat',body={'message':'test'},cookie=cookie,csrf=False)[0],403)
  self.assertEqual(self.req('/api/chat',body={'message':'Hello from test'},cookie=cookie)[0],201)
  inbox=self.req('/api/admin/inbox','admin')[1];v=inbox['messages'][0]['visitor']
  self.assertEqual(self.req('/api/admin/reply','admin',{'visitor':v,'message':'Reply from admin'})[0],201)
  self.assertEqual(len(self.req('/api/chat',cookie=cookie)[1]['messages']),2)
  self.assertEqual(self.req('/api/chat')[1]['messages'],[])
 def test_03_enquiry(self):
  d={'name':'Test','email':'test@example.com','service':'Shopify','message':'Test only','consent':True}
  self.assertEqual(self.req('/api/enquiry',body={**d,'honey':'spam'})[0],400)
  self.assertEqual(self.req('/api/enquiry',body=d)[0],201)
  self.assertEqual(len(self.req('/api/admin/inbox','admin')[1]['enquiries']),1)
 def test_04_booking(self):
  slot=self.req('/api/slots')[1]['slots'][0];d={'slot':slot,'name':'Test','email':'test@example.com','consent':True}
  self.assertEqual(self.req('/api/book',body=d)[0],201);self.assertEqual(self.req('/api/book',body=d)[0],409)
  self.assertNotIn(slot,self.req('/api/slots')[1]['slots'])
 def test_05_privacy(self):
  status,_,h=self.req('/index.html');self.assertEqual(h['X-Robots-Tag'],'noindex, nofollow');self.assertEqual(h['Cache-Control'],'no-store');self.assertEqual(self.req('/../server.py')[0],404)
 def test_06_customer_and_catalogue(self):
  d=self.req('/api/catalogue')[1];self.assertEqual(d['state'],'etsy');self.assertEqual(len(d['products']),256);self.assertEqual(sum(len(p['images']) for p in d['products']),2214);self.assertEqual(len({p['id'] for p in d['products']}),256)
  self.assertTrue(all(p['url']=='https://www.etsy.com/listing/'+p['id'] and p['currency']=='USD' and all(u.startswith('https://i.etsystatic.com/') for u in p['images']) for p in d['products']))
  self.assertEqual(self.req('/api/catalogue',None)[0],200)
  self.assertEqual(self.req('/api/checkout',body={'lines':[{'merchandiseId':'gid://shopify/ProductVariant/1','quantity':1}]})[0],503)
  d={'email':'customer@example.com','password':'test-password-123'}
  self.assertEqual(self.req('/api/account')[1]['email'],None)
  code,_,h=self.req('/api/register',body=d);self.assertEqual(code,200);cookie=h['Set-Cookie'].split(';')[0]
  self.assertEqual(self.req('/api/account',cookie=cookie)[1]['email'],d['email'])
  self.assertEqual(self.req('/api/enquiry',body={'name':'Test','email':d['email'],'service':'Leather jacket','message':'Test only','consent':True},cookie=cookie)[0],201)
  self.assertEqual(len(self.req('/api/account',cookie=cookie)[1]['requests']),1)
  self.assertEqual(self.req('/api/account')[1]['requests'],[])
  self.assertEqual(self.req('/api/logout',body={},cookie=cookie)[0],200)
  self.assertEqual(self.req('/api/account',cookie=cookie)[1]['email'],None)
  self.assertEqual(self.req('/api/login',body={**d,'password':'incorrect-password'})[0],401)
  self.assertEqual(self.req('/api/login',body=d)[0],200)
 def test_07_editorial_assets_and_measurements(self):
  from html.parser import HTMLParser
  from collections import Counter
  class Markup(HTMLParser):
   def __init__(self): super().__init__();self.ids=[];self.images=[]
   def handle_starttag(self,tag,attrs):
    a=dict(attrs)
    if "id" in a:self.ids.append(a["id"])
    if tag=="img":self.images.append(a)
  status,html,h=self.req('/index.html');self.assertEqual(status,200);html=html.decode()
  parser=Markup();parser.feed(html)
  self.assertFalse([k for k,v in Counter(parser.ids).items() if v>1])
  for element in ('collection-menu','custom-form','nav','catalogue','dialog'):self.assertIn(element,parser.ids)
  for name in ('chest','waist','hip','length','unit'): self.assertIn('name="'+name+'"',html)
  self.assertIn('The art of',html);self.assertIn('Editorial concept',html);self.assertIn('signature-products',parser.ids)
  self.assertIn('class="campaign-caption"',html)
  for img in parser.images:
   self.assertTrue(img.get("alt"))
   if img["src"].startswith("https://"):
    self.assertIn(img["src"],{u for p in self.req("/api/catalogue")[1]["products"] for u in p["images"]})
   else:
    self.assertEqual(self.req(img["src"])[0],200);self.assertEqual(self.req(img["src"],None)[0],200)
  self.assertEqual(self.req('/assets/app.js')[0],200)
  self.assertEqual(self.req('/assets/style.css')[0],200)
  d={'name':'Custom test','email':'test@example.com','service':'Leather jacket','message':'Optional measurements — chest: 100 cm; waist: 84 cm','consent':True}
  code,data,_=self.req('/api/enquiry',body=d);self.assertEqual(code,201)
  enquiries=self.req('/api/admin/inbox','admin')[1]['enquiries']
  entry=next(e for e in enquiries if e['id']==data['reference']);self.assertIn('chest: 100 cm',entry['data'])
 def test_08_protected_product_pages(self):
  product=self.req('/api/catalogue')[1]['products'][0]
  path='/product.html?id='+product['id']
  status,html,h=self.req(path);self.assertEqual(status,200)
  self.assertEqual(h['X-Robots-Tag'],'noindex, nofollow')
  self.assertIn(b'id="product-detail"',html);self.assertIn(b'id="buy-piece"',html)
  for asset in (path,'/assets/collection.js','/assets/product.js'):
   self.assertEqual(self.req(asset,None)[0],200)
   self.assertEqual(self.req(asset)[0],200)
  self.assertIn(b'id="wishlist-filter"',self.req('/index.html')[1])
  self.assertIn(b'id="material-filter"',self.req('/index.html')[1])
 def test_09_preferences(self):
  pid=self.req('/api/catalogue')[1]['products'][0]['id']
  first={'email':'first-v2@example.com','password':'test-password-123'}
  second={'email':'second-v2@example.com','password':'test-password-123'}
  def register(data):
   code,_,h=self.req('/api/register',body=data);self.assertEqual(code,200);return h['Set-Cookie'].split(';')[0]
  a,b=register(first),register(second)
  self.assertEqual(self.req('/api/wishlist',body={'id':pid,'saved':True})[0],401)
  self.assertEqual(self.req('/api/wishlist',body={'id':pid,'saved':True},cookie=a,csrf=False)[0],403)
  self.assertEqual(self.req('/api/wishlist',body={'id':'not-a-piece','saved':True},cookie=a)[0],400)
  self.assertEqual(self.req('/api/wishlist',body={'id':pid,'saved':True},cookie=a)[0],200)
  self.assertEqual(self.req('/api/account',cookie=a)[1]['saved'],[pid])
  self.assertEqual(self.req('/api/account',cookie=b)[1]['saved'],[])
  self.assertEqual(self.req('/api/measurements',body={'unit':'cm','chest':100,'consent':False},cookie=a)[0],400)
  self.assertEqual(self.req('/api/measurements',body={'unit':'in','chest':300,'consent':True},cookie=a)[0],400)
  self.assertEqual(self.req('/api/measurements',body={'unit':'cm','chest':100.5,'waist':80,'consent':True},cookie=a)[0],200)
  self.assertEqual(self.req('/api/account',cookie=a)[1]['measurements']['chest'],100.5)
  self.assertEqual(self.req('/api/account',cookie=b)[1]['measurements'],{})
  self.assertEqual(self.req('/api/logout',body={},cookie=a)[0],200)
  self.assertEqual(self.req('/api/wishlist',body={'id':pid,'saved':False},cookie=a)[0],401)
  code,_,h=self.req('/api/login',body=first);self.assertEqual(code,200);a=h['Set-Cookie'].split(';')[0]
  restored=self.req('/api/account',cookie=a)[1]
  self.assertEqual(restored['saved'],[pid]);self.assertEqual(restored['measurements']['waist'],80)
  self.assertEqual(self.req('/api/wishlist',body={'id':pid,'saved':False},cookie=a)[0],200)
  self.assertEqual(self.req('/api/measurements',body={'clear':True},cookie=a)[0],200)
  self.assertEqual(self.req('/api/account',cookie=a)[1]['saved'],[])
  self.assertEqual(self.req('/api/account',cookie=a)[1]['measurements'],{})
  for path in ('/account.html','/assets/account.js'):
   self.assertEqual(self.req(path,None)[0],200);self.assertEqual(self.req(path)[0],200)
  self.assertEqual(self.req('/api/measurements',body={'clear':True})[0],401)
 def test_10_catalogue_performance(self):
  import gzip
  auth='Basic '+base64.b64encode(b'preview:test-preview-only-1234').decode()
  def download(enc):
   start=time.perf_counter()
   with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8765/api/catalogue',headers={'Authorization':auth,'Accept-Encoding':enc})) as response:
    raw=response.read()
    return raw,response.headers,time.perf_counter()-start
  plain,h,t=download('identity')
  compact,ch,ct=download('gzip')
  self.assertEqual(ch['Content-Encoding'],'gzip')
  self.assertEqual(ch['Cache-Control'],'no-store')
  self.assertEqual(gzip.decompress(compact),plain)
  self.assertLess(len(compact),len(plain)*0.35)
  print(f"Catalogue transfer: {len(plain):,} bytes plain / {len(compact):,} gzip; local requests {t*1000:.1f} ms / {ct*1000:.1f} ms")
 def test_11_markup_accessibility(self):
  from html.parser import HTMLParser
  from collections import Counter
  class Parser(HTMLParser):
   def __init__(self):super().__init__();self.ids=[];self.stack=[];self.controls=[];self.images=[];self.h1=0
   def handle_starttag(self,tag,attrs):
    a=dict(attrs)
    if 'id' in a:self.ids.append(a['id'])
    if tag=='h1':self.h1+=1
    if tag=='label':self.stack.append(tag)
    if tag in ('input','select','textarea'):
     self.controls.append((a.get('name') or a.get('id'),tag in self.stack or bool(self.stack) or bool(a.get('aria-label'))))
    if tag=='img':self.images.append(a)
   def handle_endtag(self,tag):
    if tag=='label' and self.stack:self.stack.pop()
  for path in ('/index.html','/product.html','/account.html'):
   parser=Parser();parser.feed(self.req(path)[1].decode())
   self.assertEqual(parser.h1,1,path);self.assertFalse([k for k,v in Counter(parser.ids).items() if v>1],path)
   self.assertFalse([x for x in parser.controls if not x[1]],path)
   self.assertTrue(all(i.get('alt') for i in parser.images),path)
  css=self.req('/assets/style.css')[1].decode()
  self.assertIn('prefers-reduced-motion',css);self.assertIn('focus-visible',css)
 def test_12_editorial_v3(self):
  from html.parser import HTMLParser
  class Looks(HTMLParser):
   def __init__(self):super().__init__();self.slides=[];self.ids=[];self.links=[];self.images=[]
   def handle_starttag(self,tag,attrs):
    a=dict(attrs)
    if 'id' in a:self.ids.append(a['id'])
    if 'data-look-slide' in a:self.slides.append(('hidden' in a,a['data-look-slide']))
    if tag=='a' and a.get('href','').startswith('/product.html?id='):self.links.append(a['href'].split('=')[1])
    if tag=='img':self.images.append(a.get('src'))
  parser=Looks();parser.feed(self.req('/index.html')[1].decode())
  self.assertEqual(parser.slides,[(False,'0'),(True,'1'),(True,'2')])
  for control in ('header-wish-count','bag-count','look-prev','look-next','look-play','grid-compact','grid-editorial','active-filters'):
   self.assertIn(control,parser.ids)
  self.assertIn(b'class="masthead royal-masthead"',self.req('/index.html')[1])
  self.assertIn(b'Worldwide Shipping',self.req('/index.html')[1])
  self.assertNotIn(b'class="royal-crown-row"',self.req('/index.html')[1])
  products=self.req('/api/catalogue')[1]['products']
  self.assertTrue(set(parser.links)<=set(p['id'] for p in products))
  self.assertTrue(set(parser.images)<=({u for p in products for u in p['images']}|{'/assets/signature-campaign.webp','/assets/entrance-campaign-v51.webp'}|V55_PHOTOS))
  self.assertEqual(self.req('/assets/editorial.js',None)[0],200)
  js=self.req('/assets/editorial.js')[1].decode()
  for expression in ("prefers-reduced-motion","clearInterval","aria-pressed","document.hidden"):self.assertIn(expression,js)
  self.assertIn(b'data-chat-prompt',self.req('/index.html')[1])
 def test_13_private_destinations_and_links(self):
  from html.parser import HTMLParser
  from urllib.parse import urlsplit
  from collections import Counter
  class Page(HTMLParser):
   def __init__(self):super().__init__();self.ids=[];self.links=[];self.images=[];self.h1=0;self.view=None
   def handle_starttag(self,t,attrs):
    a=dict(attrs)
    if 'id' in a:self.ids.append(a['id'])
    if t=='a' and 'href' in a:self.links.append(a['href'])
    if t=='img':self.images.append(a)
    if t=='h1':self.h1+=1
    if t=='body':self.view=a.get('data-view')
  aliases={'/collection.html':'collection','/atelier.html':'atelier','/lookbook.html':'lookbook','/studio.html':'studio','/contact.html':'contact'}
  pages=['/index.html','/product.html','/account.html','/about.html','/client-care.html','/size-guide.html','/privacy.html',*aliases]
  photos={u for p in self.req('/api/catalogue')[1]['products'] for u in p['images']}
  targets=set()
  for path in pages:
   self.assertEqual(self.req(path,None)[0],200,path)
   code,body,headers=self.req(path);self.assertEqual(code,200,path)
   self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow');self.assertIn("frame-ancestors 'none'",headers['Content-Security-Policy'])
   page=Page();page.feed(body.decode());self.assertEqual(page.h1,1,path)
   self.assertFalse([x for x,n in Counter(page.ids).items() if n>1],path)
   if path in aliases:self.assertEqual(page.view,aliases[path]);self.assertIn(aliases[path] if aliases[path]!='collection' else 'shop',page.ids)
   for img in page.images:self.assertTrue(img.get('alt'));self.assertIn(img['src'],photos|{'/assets/signature-campaign.webp','/assets/entrance-campaign-v51.webp'}|V55_PHOTOS)
   for link in page.links:
    if link.startswith('/') and not link.startswith('//'):
     parts=urlsplit(link);targets.add(parts.path+('?' + parts.query if parts.query else ''))
  for path in targets:self.assertEqual(self.req(path)[0],200,path)
  self.assertEqual(self.req('/admin.html','preview')[0],401)
  self.assertEqual(self.req('/admin.html','admin')[0],200)
 def test_14_contact_and_route_headers(self):
  for path in ('/collection.html','/atelier.html','/lookbook.html','/studio.html','/contact.html'):
   code,body,h=self.req(path)
   auth=base64.b64encode(b'preview:test-preview-only-1234').decode()
   req=urllib.request.Request('http://127.0.0.1:8765'+path,headers={'Authorization':'Basic '+auth},method='HEAD')
   with urllib.request.urlopen(req) as r:self.assertEqual(r.status,200);self.assertEqual(int(r.headers['Content-Length']),len(body))
  contact=self.req('/contact.html')[1]
  self.assertIn(b'id="contact-form"',contact)
  data={'name':'Preview contact','email':'contact-test@example.com','service':'Product enquiry','message':'Test request only','consent':True}
  self.assertEqual(self.req('/api/enquiry',body={**data,'consent':False})[0],400)
  code,res,_=self.req('/api/enquiry',body=data);self.assertEqual(code,201)
  self.assertTrue(any(x['id']==res['reference'] for x in self.req('/api/admin/inbox','admin')[1]['enquiries']))
  self.assertEqual(self.req('/api/admin/inbox','preview')[0],401)
 def test_15_signature_home(self):
  html=self.req('/index.html')[1].decode()
  self.assertIn('class="hero campaign signature-campaign"',html)
  self.assertIn('Editorial concept',html)
  self.assertIn('id="signature-products"',html)
  self.assertIn('/assets/jflex-web.mp4',html)
  self.assertIn('/assets/J_Flex_20_Second_Cinematic_Leather_Ad.mp4',html)
  self.assertIn('autoplay muted loop playsinline',html)
  self.assertIn('Wear your<br><em>own rules.</em>',html)
  for asset in ('/assets/signature.css','/assets/signature-campaign.webp'):
   self.assertEqual(self.req(asset,None)[0],200)
   self.assertEqual(self.req(asset)[0],200)
  css=self.req('/assets/signature.css')[1].decode()
  for rule in ('#shop:not(:target)','#atelier:not(:target)','body[data-view] #home.signature-campaign{display:none}','max-width:480px','prefers-reduced-motion'):
   self.assertIn(rule,css)
  js=self.req('/assets/app.js')[1].decode()
  self.assertIn('renderSignatureEdit()',js)
  editids=('4594400427','4595892484','4599520689','4547798611')
  products={p['id'] for p in self.req('/api/catalogue')[1]['products']}
  self.assertTrue(set(editids)<=products)

 def test_16_v36_audit_guards(self):
  from html.parser import HTMLParser
  class Audit(HTMLParser):
   def __init__(self):super().__init__();self.images=[];self.videos=[];self.sources=[];self.links=[];self.meta=[]
   def handle_starttag(self,t,attrs):
    a=dict(attrs)
    if t in ('img','video','source','link','meta'):getattr(self,{'img':'images','video':'videos','source':'sources','link':'links','meta':'meta'}[t]).append(a)
  VIEWS=["/"+p+".html" for p in ("collection","atelier","lookbook","studio","contact","women","men","leather","pvc","dresses","accessories","jackets","trousers","tops","footwear","bags","gloves","belts","corsets","mini-dresses","midi-dresses","maxi-dresses","maid-styles","costumes")]
  for path in ['/index.html',*VIEWS,'/about.html','/client-care.html','/size-guide.html','/privacy.html','/account.html','/product.html']:
   code,data,headers=self.req(path,None);self.assertEqual(code,200,path)
   self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow')
   self.assertEqual(headers['Cache-Control'],'no-store')
   page=Audit();page.feed(data.decode())
   self.assertTrue(any(x.get('rel')=='icon' for x in page.links),path)
   self.assertTrue(any(x.get('name')=='robots' and 'noindex' in x.get('content','') for x in page.meta),path)
   for img in page.images:self.assertTrue(img.get('width') and img.get('height'),path)
   if path=='/index.html' or path in VIEWS:
    canonical='https://jflyx-leather-v1-private-preview.onrender.com'+path
    self.assertTrue(any(x.get('rel')=='canonical' and x.get('href')==canonical for x in page.links),path)
    self.assertTrue(all(v.get('preload')=='none' for v in page.videos),path)
    self.assertTrue(all('src' not in v for v in page.sources),path)
    self.assertEqual(len(page.videos),3)
  home=self.req('/index.html')[1].decode()
  self.assertIn('v8-film-pause',home)
  self.assertIn('class="menu-heading"',home)
  self.assertNotIn('id="dialog-title"></h2>',home)
  self.assertEqual(self.req('/assets/favicon.svg',None)[0],200)
  self.assertIn('Disallow: /',self.req('/robots.txt',None)[1].decode())


 def test_17_v37_normalized_routes(self):
  import http.client
  for path in ('/%61dmin.html','/assets/../admin.html','/assets/%2e%2e/admin.html','/api/%61dmin/inbox'):
   for method in ('GET','HEAD'):
    conn=http.client.HTTPConnection('127.0.0.1',8765)
    conn.request(method,path);resp=conn.getresponse()
    self.assertIn(resp.status,(401,404),path);resp.read();conn.close()
  status,_,headers=self.req('/index.html')
  self.assertEqual(headers['Cross-Origin-Opener-Policy'],'same-origin')
  self.assertIn('geolocation=()',headers['Permissions-Policy'])
  self.assertEqual(self.req('/assets/admin.js',None)[0],200)
 def test_18_session_expiry(self):
  import sqlite3
  d={'email':'expiry@example.com','password':'test-password-123'}
  status,_,h=self.req('/api/register',body=d);self.assertEqual(status,200)
  cookie=h['Set-Cookie'].split(';')[0]
  self.assertEqual(self.req('/api/account',cookie=cookie)[1]['email'],d['email'])
  with sqlite3.connect(self.tmp.name+'/test.db') as c:
   c.execute('UPDATE sessions SET expires=0 WHERE visitor=?',(cookie.split('=',1)[1],))
  self.assertIsNone(self.req('/api/account',cookie=cookie)[1]['email'])
  self.assertEqual(self.req('/api/measurements',body={'clear':True},cookie=cookie)[0],401)
 def test_19_v37_markup(self):
  from html.parser import HTMLParser
  class Audit(HTMLParser):
   def handle_starttag(self,tag,attrs):
    names=[k for k,v in attrs]
    if len(names)!=len(set(names)):raise AssertionError((tag,names))
  for path in ('/index.html','/collection.html','/about.html','/client-care.html','/size-guide.html','/privacy.html','/account.html','/product.html','/admin.html'):
   parser=Audit();parser.feed(self.req(path,'admin' if path=='/admin.html' else None)[1].decode())
 def test_20_v37_category_photos(self):
  self.assertIn("if(category&&validCategory(category))",self.req("/assets/app.js")[1].decode())
  self.assertIn(b"/assets/app.js?v=53", self.req("/index.html")[1])
  from html.parser import HTMLParser
  class Cards(HTMLParser):
   def __init__(self):super().__init__();self.path='';self.photos={}
   def handle_starttag(self,t,attrs):
    a=dict(attrs)
    if t=='a':self.path=a.get('href','')
    if t=='img' and self.path.endswith('#shop'):self.photos[self.path]=a['src']
  parser=Cards();parser.feed(self.req('/index.html')[1].decode())
  products={x['id']:x for x in self.req('/api/catalogue')[1]['products']}
  for category,pid in {'trousers':'4585700072','mini-dresses':'4642581016','maxi-dresses':'4606941123','footwear':'4628864397','gloves':'4575736338','costumes':'4643967624'}.items():
   self.assertEqual(parser.photos['/'+category+'.html#shop'],products[pid]['images'][0])
  self.assertEqual(parser.photos['/bags.html#shop'],'/assets/signature-campaign.webp')


 def test_21_v39_navigation_and_product_detail(self):
  from html.parser import HTMLParser
  class P(HTMLParser):
   def __init__(self): super().__init__();self.ids=set();self.hrefs=set();self.imgs=[]
   def handle_starttag(self,t,attrs):
    a=dict(attrs)
    if 'id' in a:self.ids.add(a['id'])
    if t=='a' and 'href' in a:self.hrefs.add(a['href'])
    if t=='img':self.imgs.append(a)
  home=self.req('/index.html')[1].decode();self.assertIn('v39-menu-columns',home);self.assertIn('v39-menu-edits',home)
  nav=P();nav.feed(home)
  for route in ('gloves','belts','maid-styles','costumes','footwear','bags','leather','dresses'):
   self.assertIn('/'+route+'.html',nav.hrefs)
   self.assertEqual(self.req('/'+route+'.html',None)[0],200)
  self.assertIn('v39-mega-panel',nav.ids)
  d=self.req('/product.html?id=4594400427',None);self.assertEqual(d[0],200)
  self.assertEqual(d[2]['X-Robots-Tag'],'noindex, nofollow')
  product=P();product.feed(d[1].decode())
  for required in ('detail-thumbs','zoom-photo','photo-dialog','enlarge-photo','save-piece','buy-piece','piece-options','related-grid','custom-piece'):
   self.assertIn(required,product.ids)
  self.assertIn('/atelier.html#atelier',product.hrefs)
  self.assertIn('/collection.html?wishlist=1#shop',product.hrefs)
  self.assertIn(b'View piece on Etsy',d[1])
  css=self.req('/assets/v39.css',None);self.assertEqual(css[0],200)
  for rule in (b'.v39-bag-drawer',b'.v39-gallery-layout',b'@media(max-width:800px)',b'@media(prefers-reduced-motion:reduce)'):
   self.assertIn(rule,css[1])
  robots=self.req('/robots.txt',None)[1].decode()
  self.assertIn('User-agent: *\nDisallow: /\n',robots)
  self.assertIn('User-agent: SiteAuditBot\nAllow: /\n',robots)
  self.assertIn('Disallow: /api/admin',robots)

 def test_22_v40_atelier_and_lookbook(self):
  atelier=self.req('/atelier.html')[1].decode();look=self.req('/lookbook.html')[1].decode()
  for key in ('name="material"','name="colour"','name="desired_date"','name="inspiration"','v40-atelier-photo','v40.css?v=48'):
   self.assertIn(key,atelier)
  for key in ('data-look-jump="0"','data-look-jump="1"','data-look-jump="2"','v40-look-caption'):
   self.assertIn(key,look)
  data={'name':'V40 test','email':'v40-test@example.com','service':'Leather jacket','message':'Test design brief','consent':True,'material':'Leather','colour':'Black','desired_date':'2027-02-01','budget':'GBP 250','inspiration':'Reference only','measurements':{'unit':'cm','waist':85.2}}
  for invalid in ({'desired_date':'2027-02-31'},{'measurements':{'unit':'in','waist':300}},{'measurements':{'unit':'cm','waist':True}},{'measurements':{'unit':'cm','unexpected':100}}):
   self.assertEqual(self.req('/api/enquiry',body={**data,**invalid})[0],400)
  code,res,_=self.req('/api/enquiry',body=data);self.assertEqual(code,201)
  row=next(e for e in self.req('/api/admin/inbox','admin')[1]['enquiries'] if e['id']==res['reference'])
  stored=json.loads(row['data']);self.assertEqual(stored['measurements']['waist'],85.2);self.assertEqual(stored['colour'],'Black');self.assertEqual(stored['desired_date'],'2027-02-01')
  self.assertEqual(self.req('/api/account')[1]['storage'],'temporary')
  for asset in ('app.js','account.js'):
   js=self.req('/assets/'+asset)[1].decode()
   self.assertIn('elements.namedItem(k)',js)
   self.assertNotIn('elements[k]',js)
 def test_23_v40_compressed_documents_and_assets(self):
  import gzip
  for path in ('/index.html','/atelier.html','/lookbook.html','/assets/v40.css','/assets/app.js'):
   url='http://127.0.0.1:8765'+path
   with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'gzip'})) as r:
    encoded=r.read();self.assertEqual(r.headers['Content-Encoding'],'gzip');self.assertEqual(r.headers['Vary'],'Accept-Encoding')
    self.assertEqual(gzip.decompress(encoded),self.req(path,None)[1])
    self.assertLess(len(encoded),len(gzip.decompress(encoded)))
   with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'gzip'},method='HEAD')) as r:
    self.assertEqual(int(r.headers['Content-Length']),len(encoded));self.assertFalse(r.read())
   with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'gzip;q=0'})) as r:
    self.assertIsNone(r.headers.get('Content-Encoding'))
 def test_24_v40_original_video_ranges(self):
  path='/assets/jflex-web.mp4';url='http://127.0.0.1:8765'+path
  local=(ROOT/'public/assets/jflex-web.mp4').read_bytes()
  for value,expected in [('bytes=0-99',local[:100]),('bytes=-100',local[-100:]),('bytes=100-199',local[100:200])]:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':value})) as r:
    self.assertEqual(r.status,206);self.assertEqual(r.headers['Accept-Ranges'],'bytes');self.assertEqual(r.read(),expected)
  with urllib.request.urlopen(urllib.request.Request(url,method='HEAD')) as r:
   self.assertEqual(r.headers['Content-Length'],str(len(local)));self.assertEqual(r.headers['Accept-Ranges'],'bytes')
  with self.assertRaises(urllib.error.HTTPError) as ctx:
   urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=999999999999-'}))
  with ctx.exception as r:
   self.assertEqual(r.status,416);self.assertEqual(r.headers['Content-Range'],'bytes */'+str(len(local)))
  for small,original in [('campaign-web-v40.mp4','J_Flex_20_Second_Cinematic_Leather_Ad.mp4'),('editorial-web-v40.mp4','leather Jacket Ad _ Made with AI🤖🔥 #leatherjacket  #ai #fashion #womensclothing #jacket #ads_1080p.mp4')]:
   self.assertLess((ROOT/'public/assets'/small).stat().st_size,(ROOT/'public/assets'/original).stat().st_size//3)
   self.assertIn(('data-mobile-src="/assets/'+small+'"').encode(),self.req('/index.html')[1])
  for asset in ('hero-description.vtt','campaign-description.vtt','editorial-description.vtt'):
   code,data,headers=self.req('/assets/'+asset,None);self.assertEqual(code,200);self.assertTrue(data.startswith(b'WEBVTT'));self.assertIn('text/vtt',headers['Content-Type'])
 def test_25_v40_verified_midi_image_and_noindex(self):
  from html.parser import HTMLParser
  class P(HTMLParser):
   def __init__(self):super().__init__();self.current='';self.image=None
   def handle_starttag(self,t,attrs):
    a=dict(attrs)
    if t=='a':self.current=a.get('href','')
    if t=='img' and self.current=='/midi-dresses.html#shop':self.image=a['src']
  page=P();page.feed(self.req('/index.html')[1].decode())
  products={x['id']:x for x in self.req('/api/catalogue')[1]['products']}
  self.assertEqual(page.image,products['4610399515']['images'][0])
  self.assertIn('Midi Dress',products['4610399515']['title'])
  self.assertEqual(self.req('/atelier.html')[2]['X-Robots-Tag'],'noindex, nofollow')
  self.assertEqual(self.req('/api/catalogue')[1]['state'],'etsy')

 def test_26_v44_editorial_motion(self):
  for path in ('/index.html','/collection.html','/women.html','/atelier.html','/lookbook.html','/studio.html','/contact.html','/about.html','/product.html','/client-care.html','/account.html','/size-guide.html','/privacy.html'):
   status,html,headers=self.req(path)
   self.assertEqual(status,200,path)
   self.assertIn(b'/assets/motion.js?v=49.3',html,path)
   self.assertIn(b'/assets/v40.css?v=48',html,path)
   self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow',path)
  _,css,_=self.req('/assets/v40.css');_,js,_=self.req('/assets/motion.js')
  for key in (b'maison-curtain',b'maison-frame-left',b'maison-frame-right',b'maison-frame-top',b'maison-text',b'prefers-reduced-motion:reduce'):
   self.assertIn(key,css)
  for key in (b'IntersectionObserver',b'prefers-reduced-motion: reduce',b'focusin',b'.piece-media .product-photo',b'.atelier-story :is(h1,h2)',b'.studio :is(h1,h2)',b'.contact-section :is(h1,h2)'):
   self.assertIn(key,js)
  self.assertNotIn(b'.signature-section img',js)
  self.assertNotIn(b'runway-visible',self.req('/assets/app.js')[1])
  self.assertNotIn(b'/assets/motion.js',self.req('/admin.html','admin')[1])

 def test_27_v48_default_maison(self):
  # Every storefront template and generated category receives the same
  # static last stylesheet; no query parameter or runtime CSS is needed.
  routes = ('collection','atelier','lookbook','studio','contact','women','men','leather','pvc','dresses','accessories','jackets','trousers','tops','footwear','bags','gloves','belts','corsets','mini-dresses','midi-dresses','maxi-dresses','maid-styles','costumes','about','product','client-care','account','size-guide','privacy')
  for path in ('/index.html', *('/'+route+'.html' for route in routes)):
   status, html, headers = self.req(path)
   self.assertEqual(status, 200, path)
   self.assertEqual(html.count(b'/assets/maison.css?v=52'),1,path)
   self.assertEqual(html.count(b'/assets/maison-v53.css?v=53'),1,path)
   self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow',path)
  status,css,_=self.req('/assets/maison.css')
  self.assertEqual(status,200)
  for key in (b'html:is(:not([data-palette-preview]),[data-palette-preview=signature])',b'--maison-paper:#F7F3EC',b'--maison-ink:#141210',b'.section-head>div::before',b'.wish-button[aria-pressed=true]',b'.quick-view:is(:hover,:focus-visible)',b'.collection-tools .grid-switch button[aria-pressed=true]'):
   self.assertIn(key,css)
  self.assertNotIn(b'/assets/maison.css',self.req('/admin.html','admin')[1])
  self.assertNotIn(b'/assets/maison-v53.css',self.req('/admin.html','admin')[1])
  for route in ('/index.html','/women.html','/collection.html'):
   _,page,_=self.req(route)
   for marker in (b'v53-search-launch',b'v53-shopping-layout',b'v53-refinement',b'v53-filter-toggle'):
    self.assertIn(marker,page,route)
  for route in ('/product.html','/account.html','/about.html','/client-care.html','/size-guide.html','/privacy.html'):
   self.assertIn(b'v53-detail-search',self.req(route)[1],route)
  status,css,_=self.req('/assets/maison-v53.css')
  self.assertEqual(status,200)
  for marker in (b'--v53-wine',b'100dvh',b'.v53-shopping-layout',b'prefers-reduced-motion'):
   self.assertIn(marker,css)

 def test_29_couture_home(self):
  code,html,headers=self.req('/index.html')
  self.assertEqual(code,200)
  for marker in (b'/assets/couture-v54.css?v=54',b'/assets/couture-v54.js?v=54',b'id="couture-motion"',b'Wear your',b'own rules.',b'data-couture-reveal'):
   self.assertIn(marker,html)
  self.assertLess(html.index(b'id="couture-motion"'),html.index(b'id="collections"'))
  self.assertLess(html.index(b'id="v8-campaign-film"'),html.index(b'id="signature-edit"'))
  self.assertEqual(html.count(b'<video '),3)
  self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow')
  for asset in ('couture-v54.css','couture-v54.js'):
   self.assertEqual(self.req('/assets/'+asset)[0],200)
  self.assertIn(b'prefers-reduced-motion:reduce',self.req('/assets/couture-v54.css')[1])
  self.assertIn(b'body[data-view] #couture-motion',self.req('/assets/couture-v54.css')[1])

 def test_30_v55_editorial_home(self):
  status,html,headers=self.req('/index.html')
  self.assertEqual(status,200)
  self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow')
  self.assertIn(b'<h1>Couture<br><i>in <em>Leather</em></i></h1>',html)
  sections=[b'class="v55-hero"',b'class="v55-category-strip"',b'class="v55-signature"',b'class="v55-atelier"',b'class="v55-curated"',b'class="v55-newsletter"',b'class="v55-bottom-nav"']
  positions=[html.index(x) for x in sections]
  self.assertEqual(positions,sorted(positions))
  for asset in V55_PHOTOS:
   self.assertEqual(self.req(asset,None)[0],200)
   self.assertLess((ROOT/'public'/asset.lstrip('/')).stat().st_size,100000)
  for asset in ('editorial-v55.css','editorial-v55.js','v55-bodoni.woff','v55-bodoni-italic.woff','v55-inter.woff','v55-inter-bold.woff'):
   self.assertEqual(self.req('/assets/'+asset,None)[0],200)
  self.assertEqual(self.req('/api/enquiry',body={'name':'Newsletter subscriber','email':'newsletter-test@example.com','service':'Atelier newsletter','message':'I agree to receive updates.','consent':False})[0],400)
  code,res,_=self.req('/api/enquiry',body={'name':'Newsletter subscriber','email':'newsletter-test@example.com','service':'Atelier newsletter','message':'I agree to receive updates.','consent':True})
  self.assertEqual(code,201)
  self.assertTrue(any(x['id']==res['reference'] for x in self.req('/api/admin/inbox','admin')[1]['enquiries']))
 def test_31_midnight_couture_home(self):
  code,html,headers=self.req('/index.html',None)
  self.assertEqual(code,200)
  self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow')
  for marker in (b'/assets/midnight-v59.css?v=59',b'MIDNIGHT COUTURE',b'class="midnight-lead"',b'class="midnight-secondary"',b'class="v55-wine-model v55-image"'):
   self.assertIn(marker,html)
  code,css,_=self.req('/assets/midnight-v59.css',None)
  self.assertEqual(code,200)
  for marker in (b'--champagne:',b'prefers-reduced-motion:reduce',b'@media(max-width:800px)',b'.royal-masthead',b'.signature-footer'):
   self.assertIn(marker,css)
  self.assertEqual(self.req('/healthz',None)[0],200)

 def test_28_cinematic_entrance(self):
  from html.parser import HTMLParser
  class Links(HTMLParser):
   def __init__(self):super().__init__();self.anchors=[];self.images=[];self.h1=0
   def handle_starttag(self,tag,attrs):
    a=dict(attrs)
    if tag=='a':self.anchors.append(a.get('href'))
    if tag=='img':self.images.append(a)
    if tag=='h1':self.h1+=1
  code,data,headers=self.req('/',None);self.assertEqual(code,200);self.assertEqual(headers['X-Robots-Tag'],'noindex, nofollow')
  self.assertEqual(data,self.req('/entrance.html',None)[1]);self.assertIn(b'Defined by you.',data);self.assertIn(b'SHOP NOW',data)
  parser=Links();parser.feed(data.decode());self.assertEqual(parser.anchors,['/index.html']);self.assertEqual(parser.h1,1);self.assertEqual(len(parser.images),1)
  photo=parser.images[0];self.assertEqual(self.req(photo['src'],None)[0],200);self.assertTrue(photo['width'] and photo['height'] and photo['alt'])
  self.assertLess((ROOT/'public/assets/entrance-campaign-v51.webp').stat().st_size,350000)
  with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8765/',method='HEAD')) as resp:self.assertEqual(resp.status,200);self.assertEqual(int(resp.headers['Content-Length']),len(data));self.assertEqual(resp.read(),b'')
  for route in ('/index.html','/women.html','/men.html','/dresses.html','/lookbook.html','/atelier.html','/account.html','/product.html','/about.html','/client-care.html'):
   status,body,_=self.req(route,None);self.assertEqual(status,200,route);self.assertNotIn(b'class="entrance"',body,route)
   p=Links();p.feed(body.decode());self.assertIn('/index.html',p.anchors,route);self.assertNotIn('/',p.anchors,route)
  self.assertIn(b'id="catalogue"',self.req('/index.html')[1]);self.assertIn(b"location.replace('/index.html'",self.req('/assets/entrance-v51.js')[1])
  self.assertEqual(len(self.req('/api/catalogue')[1]['products']),256)

if __name__=='__main__':unittest.main(verbosity=2)



