import os, subprocess, tempfile, time, base64, json, urllib.request, urllib.error, unittest
from pathlib import Path
ROOT=Path(__file__).parent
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
  data=r.read()
  try:data=json.loads(data)
  except:pass
  return r.status,data,r.headers
 def test_01_auth(self):
  self.assertEqual(self.req('/',None)[0],401);self.assertEqual(self.req('/admin.html')[0],401);self.assertEqual(self.req('/api/admin/inbox')[0],401);self.assertEqual(self.req('/',role='preview')[0],200);self.assertEqual(self.req('/admin.html',role='admin')[0],200)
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
  status,_,h=self.req('/');self.assertEqual(h['X-Robots-Tag'],'noindex, nofollow');self.assertEqual(h['Cache-Control'],'no-store');self.assertEqual(self.req('/../server.py')[0],404)
 def test_06_customer_and_catalogue(self):
  d=self.req('/api/catalogue')[1];self.assertEqual(d['state'],'etsy');self.assertEqual(len(d['products']),256);self.assertEqual(sum(len(p['images']) for p in d['products']),2214);self.assertEqual(len({p['id'] for p in d['products']}),256)
  self.assertTrue(all(p['url']=='https://www.etsy.com/listing/'+p['id'] and p['currency']=='USD' and all(u.startswith('https://i.etsystatic.com/') for u in p['images']) for p in d['products']))
  self.assertEqual(self.req('/api/catalogue',None)[0],401)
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
  status,html,h=self.req('/');self.assertEqual(status,200);html=html.decode()
  parser=Markup();parser.feed(html)
  self.assertFalse([k for k,v in Counter(parser.ids).items() if v>1])
  for element in ('collection-menu','custom-form','nav','catalogue','dialog'):self.assertIn(element,parser.ids)
  for name in ('chest','waist','hip','length','unit'): self.assertIn('name="'+name+'"',html)
  self.assertIn('Luxury without',html)
  self.assertIn('J.FLEX / COLLECTION 01',html)
  for img in parser.images:
   self.assertTrue(img.get("alt"))
   if img["src"].startswith("https://"):
    self.assertIn(img["src"],{u for p in self.req("/api/catalogue")[1]["products"] for u in p["images"]})
   else:
    self.assertEqual(self.req(img["src"])[0],200);self.assertEqual(self.req(img["src"],None)[0],401)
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
   self.assertEqual(self.req(asset,None)[0],401)
   self.assertEqual(self.req(asset)[0],200)
  self.assertIn(b'id="wishlist-filter"',self.req('/')[1])
  self.assertIn(b'id="material-filter"',self.req('/')[1])
if __name__=='__main__':unittest.main(verbosity=2)

