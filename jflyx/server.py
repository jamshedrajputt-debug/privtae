"""Isolated authenticated V3 preview. No production services or credentials."""
import os, json, sqlite3, secrets, hmac, base64, time, threading, re, smtplib, ssl, gzip
from pathlib import Path
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs, unquote
import hashlib
import posixpath
import logging
import io
import math
from contextlib import contextmanager
SESSION_TTL=7*24*60*60
from shopify_adapter import catalogue, checkout
from etsy_catalogue import etsy_catalogue, PRODUCTS
PRODUCT_IDS={p["id"] for p in PRODUCTS}
ETSY_BYTES=json.dumps(etsy_catalogue(),ensure_ascii=False,separators=(",",":")).encode()
ETSY_GZIP=gzip.compress(ETSY_BYTES,compresslevel=6)
ROOT=Path(__file__).resolve().parent
VIEWS={"/collection.html":("collection","Collection"),"/atelier.html":("atelier","Custom Atelier"),"/lookbook.html":("lookbook","Lookbook"),"/studio.html":("studio","Digital Studio"),"/contact.html":("contact","Contact")}
CATEGORY_PAGES={"/women.html":("Women","Women","Individual silhouettes, statement finishes and considered details."),"/men.html":("Men","Men","Distinctive outerwear and confident everyday silhouettes."),"/leather.html":("Leather","Leather","Discover the character and texture of leather."),"/pvc.html":("PVC","PVC & high shine","Explore expressive high-shine silhouettes."),"/dresses.html":("Dress","Dresses & occasionwear","Discover mini, midi and maxi silhouettes."),"/accessories.html":("Accessories","Accessories","Complete your look with distinctive details.")}
CATEGORY_PAGES.update({"/jackets.html":["Jacket","Jackets & outerwear","Explore listed pieces and individual design details."],"/trousers.html":["Pants","Trousers & skirts","Explore listed pieces and individual design details."],"/tops.html":["Top","Tops & corsets","Explore listed pieces and individual design details."],"/footwear.html":["Footwear","Footwear","Explore listed pieces and individual design details."],"/bags.html":["Bag","Bags","Explore listed pieces and individual design details."],"/gloves.html":["Glove","Gloves","Explore listed pieces and individual design details."],"/belts.html":["Belt","Belts","Explore listed pieces and individual design details."],"/corsets.html":["Corset","Corsets","Explore listed pieces and individual design details."],"/mini-dresses.html":["Mini","Mini dresses","Explore listed pieces and individual design details."],"/midi-dresses.html":["Midi","Midi dresses","Explore listed pieces and individual design details."],"/maxi-dresses.html":["Maxi","Maxi dresses","Explore listed pieces and individual design details."],"/maid-styles.html":["Maid","Maid styles","Explore listed pieces and individual design details."],"/costumes.html":["Costume","Costumes","Explore listed pieces and individual design details."]})
VIEWS.update({path:("collection",info[1]) for path,info in CATEGORY_PAGES.items()})
DB=os.environ.get("DB_PATH",str(ROOT/"preview.sqlite3"))
PREVIEW=os.environ.get("PREVIEW_PASSWORD","")
ADMIN=os.environ.get("ADMIN_PASSWORD","")
if min(len(PREVIEW),len(ADMIN))<16 or PREVIEW==ADMIN:
    raise SystemExit("Set separate PREVIEW_PASSWORD and ADMIN_PASSWORD (min 16 characters).")
os.umask(0o077)
@contextmanager
def db():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
    try:
        with c: yield c
    finally: c.close()
with db() as c:
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,visitor TEXT NOT NULL,role TEXT NOT NULL,text TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS enquiries(id TEXT PRIMARY KEY,data TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS accounts(email TEXT PRIMARY KEY, salt TEXT NOT NULL, hash TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sessions(visitor TEXT PRIMARY KEY,email TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS account_requests(email TEXT NOT NULL,ref TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS wishlist(email TEXT NOT NULL, product_id TEXT NOT NULL, PRIMARY KEY(email,product_id));
    CREATE TABLE IF NOT EXISTS measurements(email TEXT PRIMARY KEY, data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS bookings(slot TEXT PRIMARY KEY,name TEXT NOT NULL,email TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);""")
    if "expires" not in {r[1] for r in c.execute("PRAGMA table_info(sessions)")}:
        c.execute("ALTER TABLE sessions ADD COLUMN expires INTEGER NOT NULL DEFAULT 0")
        c.execute("UPDATE sessions SET expires=?", (int(time.time())+SESSION_TTL,))
    c.execute("DELETE FROM sessions WHERE expires <= ?", (int(time.time()),))
def active_session(c, visitor):
    return c.execute("SELECT email FROM sessions WHERE visitor=? AND expires>?", (visitor,int(time.time()))).fetchone()
def slots():
    now=datetime.now(timezone.utc); return [(now+timedelta(days=d)).strftime("%Y-%m-%d")+f"T{h:02d}:00:00Z" for d in range(1,15) if (now+timedelta(days=d)).weekday()<5 for h in (10,14,16)]
def notify(subject, body):
    # Optional email to configured owner only; stored inbox is independent of SMTP.
    host=os.getenv("SMTP_HOST"); recipient=os.getenv("OWNER_EMAIL")
    if not host or not recipient: return False
    try:
        m=EmailMessage();m["Subject"]=subject;m["From"]=os.environ["SMTP_FROM"];m["To"]=recipient;m.set_content(body)
        with smtplib.SMTP_SSL(host,int(os.getenv("SMTP_PORT","465")),timeout=5,context=ssl.create_default_context()) as s:
            s.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"]);s.send_message(m)
        return True
    except Exception as exc:
        logging.warning("Enquiry notification failed: %s", type(exc).__name__)
        return False
limits={}; lock=threading.Lock()
def rate_allowed(key, maximum):
    now=time.monotonic()
    with lock:
        # Remove expired keys and bound memory even under distributed traffic.
        for k in list(limits):
            if not limits[k] or now-limits[k][-1]>=60: del limits[k]
        if key not in limits and len(limits)>=4096: return False
        prior=[x for x in limits.get(key,[]) if now-x<60]
        if len(prior)>=maximum:return False
        limits[key]=prior+[now]
        return True
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/"public"),**kw)
    def log_message(self,fmt,*args): pass
    def secure(self):
        return os.getenv("HTTPS_ONLY")=="1" or (os.getenv("RENDER")=="true" and self.headers.get("X-Forwarded-Proto","").split(",")[0].strip()=="https")
    def route(self):
        try: decoded=unquote(urlsplit(self.path).path,errors="strict")
        except (UnicodeError,ValueError): return None
        if any(x==".." or x=="." for x in decoded.split("/")) or "\\" in decoded or any(ord(x)<32 for x in decoded):
            return None
        return posixpath.normpath("/"+decoded.lstrip("/"))
    def end_headers(self):
        if self.secure(): self.send_header("Strict-Transport-Security","max-age=31536000")
        self.send_header("Cross-Origin-Opener-Policy","same-origin")
        self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
        self.send_header("Cache-Control","public, max-age=300, must-revalidate" if (self.route() or "").startswith("/assets/") and self.command in ("GET","HEAD") else "no-store");self.send_header("X-Robots-Tag","noindex, nofollow");self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY");self.send_header("Referrer-Policy","no-referrer");self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data: https://cdn.shopify.com https://i.etsystatic.com; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; connect-src 'self'; frame-src https://drive.google.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        super().end_headers()
    def auth(self,admin=False):
        if not admin: return True
        try:
            raw=base64.b64decode(self.headers.get("Authorization","").removeprefix("Basic "),validate=True).decode();u,p=raw.split(":",1)
            if u=="admin" and hmac.compare_digest(p,ADMIN): return True
            if not admin and u=="preview" and hmac.compare_digest(p,PREVIEW): return True
        except Exception: pass
        self.send_response(401);self.send_header("WWW-Authenticate",'Basic realm="J.FLEX admin" ' if admin else 'Basic realm="J.FLEX private preview"');self.end_headers();return False
    def json(self,status,data,cookie=None):
        b=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(b)))
        if cookie: self.send_header("Set-Cookie",f"mjvisitor={cookie}; Path=/; HttpOnly; SameSite=Strict"+("; Secure" if self.secure() else ""))
        self.end_headers();self.wfile.write(b)
    def visitor(self):
        m=re.search(r"(?:^|;\s*)mjvisitor=([a-f0-9]{64})(?:;|$)",self.headers.get("Cookie",""));return (m.group(1),None) if m else (v:=secrets.token_hex(32),v)
    def accepts_gzip(self):
        for item in self.headers.get("Accept-Encoding","").lower().split(","):
            parts=item.strip().split(";")
            if parts[0].strip()!="gzip": continue
            try:
                q=next((float(p.split("=",1)[1]) for p in parts[1:] if p.strip().startswith("q=")),1.0)
                if 0 < q <= 1: return True
            except (ValueError,IndexError): continue
        return False
    def text_payload(self,payload,mime):
        compressed=self.accepts_gzip() and len(payload)>512
        if compressed: payload=gzip.compress(payload,compresslevel=5,mtime=0)
        self.send_response(200); self.send_header("Content-Type",mime)
        self.send_header("Vary","Accept-Encoding")
        if compressed: self.send_header("Content-Encoding","gzip")
        self.send_header("Content-Length",str(len(payload))); self.end_headers()
        return io.BytesIO(payload)
    def send_head(self):
        # All callers have already gated access to existing public files.
        target=Path(self.translate_path(self.path))
        if target.is_file() and target.suffix.lower() in (".html",".css",".js",".svg",".vtt"):
            mime=self.guess_type(str(target))
            if target.suffix==".vtt": mime="text/vtt"
            return self.text_payload(target.read_bytes(),mime+"; charset=utf-8")
        if target.is_file() and target.suffix.lower()==".mp4":
            # Single byte ranges let supported clients progressively seek and stop
            # instead of downloading the complete source film on initial playback.
            f=target.open("rb"); size=target.stat().st_size; first=0; last=size-1
            raw=self.headers.get("Range","") if not self.headers.get("If-Range") else ""
            if raw:
                m=re.fullmatch(r"bytes=(\d*)-(\d*)",raw.strip())
                try:
                    if not m or not (m[1] or m[2]): raise ValueError()
                    if m[1]: first=int(m[1]);last=min(int(m[2]),size-1) if m[2] else size-1
                    else:
                        suffix=int(m[2])
                        if suffix<=0: raise ValueError()
                        first=max(0,size-suffix)
                    if first>=size or first>last: raise ValueError()
                except ValueError:
                    f.close();self.send_response(416);self.send_header("Content-Range",f"bytes */{size}");self.send_header("Content-Length","0");self.end_headers();return None
            count=last-first+1
            self.send_response(206 if raw else 200);self.send_header("Content-Type","video/mp4")
            self.send_header("Accept-Ranges","bytes");self.send_header("Content-Length",str(count))
            self.send_header("Last-Modified",self.date_time_string(target.stat().st_mtime))
            if raw: self.send_header("Content-Range",f"bytes {first}-{last}/{size}")
            self.end_headers();f.seek(first);self._video_remaining=count
            return f
        return super().send_head()
    def copyfile(self,source,outputfile):
        remaining=getattr(self,"_video_remaining",None)
        if remaining is None: return super().copyfile(source,outputfile)
        try:
            while remaining:
                chunk=source.read(min(65536,remaining))
                if not chunk: break
                outputfile.write(chunk);remaining-=len(chunk)
        except (BrokenPipeError,ConnectionResetError): pass
        finally: self._video_remaining=None
    def send_view(self,path,head=False):
        view,title=VIEWS[path]
        html=(ROOT/"public"/"index.html").read_text().replace("<body>",f'<body data-view="{view}">',1)
        html=re.sub(r"<title>[^<]*</title>",f"<title>{title} | J.FLEX LEATHER</title>",html,count=1)
        html=re.sub(r"<h1>(.*?)</h1>",r"<h2>\1</h2>",html,count=1,flags=re.S)
        headings={"collection":"The J.FLEX <em>collection.</em>","atelier":"Made for <em>you.</em>","lookbook":"A study in <em>silhouette.</em>","studio":"Beyond <em>fashion.</em>","contact":"Contact <em>J.FLEX.</em>"}
        heading=headings[view]
        html=html.replace(f"<h2>{heading}</h2>",f'<h1 class="view-title">{heading}</h1>',1)
        if view=="lookbook":
            html=html.replace(f'<h2 id="lookbook-title">{heading}</h2>',f'<h1 class="view-title" id="lookbook-title">{heading}</h1>',1)
        html=html.replace('fetchpriority="high"','loading="lazy"')
        if path in CATEGORY_PAGES:
            category,label,description=CATEGORY_PAGES[path]
            html=html.replace('data-view="collection"',f'data-view="collection" data-category-page="{category}"',1)
            html=html.replace('<h1 class="view-title">The J.FLEX <em>collection.</em></h1>',f'<p class="eyebrow">THE J.FLEX COLLECTION</p><h1 class="view-title">{label}</h1><p class="category-intro">{description}</p>',1)
        canonical="https://jflyx-leather-v1-private-preview.onrender.com"+path
        description=CATEGORY_PAGES[path][2] if path in CATEGORY_PAGES else {
            "collection":"Explore the J.FLEX LEATHER collection of distinctive leather, PVC and occasionwear.",
            "atelier":"Explore custom clothing and personalised design with J.FLEX LEATHER.",
            "lookbook":"Discover the editorial lookbook and individual silhouettes of J.FLEX LEATHER.",
            "studio":"Explore ecommerce and digital design services from the J.FLEX studio.",
            "contact":"Contact J.FLEX LEATHER for enquiries, fit guidance and client care."
        }[view]
        html=re.sub(r'(<link rel="canonical" href=")[^"]+(")',lambda m:m[1]+canonical+m[2],html,count=1)
        for attr,key,value in (("name","description",description),("property","og:description",description),("property","og:title",title+" | J.FLEX LEATHER"),("property","og:url",canonical)):
            pattern=rf'(<meta {attr}="{key}" content=")[^"]*(")'
            html=re.sub(pattern,lambda m:m[1]+value+m[2],html,count=1)
        with self.text_payload(html.encode(),"text/html; charset=utf-8") as response:
            if not head:self.copyfile(response,self.wfile)
    def do_HEAD(self):
        path=self.route()
        if path is None: self.send_error(404);return
        if self.auth(path.startswith("/admin") or path.startswith("/api/admin")):
            if path in VIEWS:return self.send_view(path,head=True)
            if path=="/":self.path="/entrance.html"
            target=Path(self.translate_path(self.path))
            if target.name.startswith("admin") and target.parent==ROOT/"public" and not path.startswith("/admin") and not self.auth(True):return
            if not target.is_file():self.send_error(404);return
            super().do_HEAD()
    def do_GET(self):
        path=self.route()
        if path is None: return self.json(404,{"error":"Not found"})
        if path=="/healthz": return self.json(200,{"ok":True})
        if path=="/preview-login":
            self.send_response(303);self.send_header("Location","/");self.end_headers();return
        if not self.auth(path.startswith("/admin") or path.startswith("/api/admin")): return
        if path=="/api/catalogue":
            data=catalogue()
            if data["state"]=="connected":return self.json(200,data)
            enc=[x.strip() for x in self.headers.get("Accept-Encoding","").lower().split(",")]
            compressed=any(x.split(";")[0].strip()=="gzip" and not re.search(r";\s*q=0(?:\.0+)?(?:;|$)",x) for x in enc)
            payload=ETSY_GZIP if compressed else ETSY_BYTES
            self.send_response(200);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Vary","Accept-Encoding");self.send_header("Content-Length",str(len(payload)))
            if compressed:self.send_header("Content-Encoding","gzip")
            self.end_headers();self.wfile.write(payload);return
        if path=="/api/account":
            v,new=self.visitor()
            with db() as c:
                user=active_session(c,v)
                records=[] if not user else [dict(r) for r in c.execute("SELECT e.id,e.data,e.created FROM enquiries e JOIN account_requests a ON e.id=a.ref WHERE a.email=? ORDER BY e.created DESC",(user[0],))]
                saved=[] if not user else [r[0] for r in c.execute("SELECT product_id FROM wishlist WHERE email=? ORDER BY rowid DESC",(user[0],))]
                measurements=None if not user else c.execute("SELECT data FROM measurements WHERE email=?",(user[0],)).fetchone()
                return self.json(200,{"email":user[0] if user else None,"requests":records,"saved":saved,"measurements":json.loads(measurements[0]) if measurements else {},"storage":"temporary"},new)
        if path=="/api/chat":
            v,new=self.visitor()
            with db() as c: rows=c.execute("SELECT role,text,created FROM (SELECT id,role,text,created FROM messages WHERE visitor=? ORDER BY id DESC LIMIT 300) ORDER BY id",(v,)).fetchall()
            return self.json(200,{"messages":[dict(x) for x in rows]},new)
        if path=="/api/slots":
            with db() as c: taken={r[0] for r in c.execute("SELECT slot FROM bookings")}
            return self.json(200,{"slots":[s for s in slots() if s not in taken]})
        if path=="/api/admin/inbox":
            with db() as c:
                return self.json(200,{k:[dict(x) for x in c.execute(q)] for k,q in {"messages":"SELECT * FROM messages ORDER BY id DESC LIMIT 300","enquiries":"SELECT * FROM enquiries ORDER BY created DESC LIMIT 100","bookings":"SELECT * FROM bookings ORDER BY slot LIMIT 100"}.items()})
        if path.startswith("/api/"): return self.json(404,{"error":"Not found"})
        if path in VIEWS:return self.send_view(path)
        # Serve only regular public files; never enumerate directories.
        if path=="/": self.path="/entrance.html"
        target=Path(self.translate_path(self.path))
        if target.name.startswith("admin") and target.parent==ROOT/"public" and not path.startswith("/admin") and not self.auth(True):return
        if not target.is_file(): return self.json(404,{"error":"Not found"})
        super().do_GET()
    def do_POST(self):
        path=self.route()
        if path is None:return self.json(404,{"error":"Not found"})
        admin=path.startswith("/api/admin") or path.startswith("/admin")
        if path=="/preview-login":
            if self.headers.get("Sec-Fetch-Site")=="cross-site":return self.json(403,{"error":"Invalid origin"})
            if not rate_allowed("preview:"+self.client_address[0],10):return self.json(429,{"error":"Try later"})
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<1024:raise ValueError()
                pw=parse_qs(self.rfile.read(n).decode()).get("password",[""])[0]
                if not hmac.compare_digest(pw,PREVIEW):return self.json(401,{"error":"Incorrect preview password"})
                token=hmac.new(PREVIEW.encode(),b"jflyx-preview",hashlib.sha256).hexdigest()
                self.send_response(303);self.send_header("Location","/");self.send_header("Set-Cookie",f"jflyxpreview={token}; Path=/; HttpOnly; SameSite=Strict"+("; Secure" if self.secure() else ""));self.end_headers();return
            except Exception:return self.json(400,{"error":"Invalid login"})
        if not self.auth(admin): return
        if self.headers.get("X-MJ-Request")!="1" or self.headers.get("Sec-Fetch-Site")=="cross-site": return self.json(403,{"error":"Invalid request origin"})
        if not rate_allowed("post:"+self.client_address[0],120):return self.json(429,{"error":"Please wait before trying again."})
        if path in ("/api/login","/api/register") and not rate_allowed("account:"+self.client_address[0],20):return self.json(429,{"error":"Please wait before trying to sign in again."})
        try:
            length=int(self.headers.get("Content-Length",0))
            if not 0<length<=16000: raise ValueError()
            d=json.loads(self.rfile.read(length))
            if not isinstance(d,dict): raise ValueError()
            def field(k,maxlen,required=True):
                v=d.get(k,"")
                if not isinstance(v,str) or len(v)>maxlen or (required and not v.strip()): raise ValueError()
                return v.strip()
            if path in ("/api/register","/api/login"):
                email=field("email",150).lower(); password=field("password",128)
                if len(password)<12 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError()
                v,new=self.visitor()
                with db() as c:
                    row=c.execute("SELECT salt,hash FROM accounts WHERE email=?",(email,)).fetchone()
                    if path=="/api/register":
                        if row:return self.json(409,{"error":"Account already exists. Sign in."})
                        salt=secrets.token_hex(16);hashed=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
                        c.execute("INSERT INTO accounts VALUES(?,?,?)",(email,salt,hashed))
                    else:
                        salt=row[0] if row else "0"*32
                        hashed=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
                        if not row or not hmac.compare_digest(row[1],hashed):return self.json(401,{"error":"Incorrect email or password"})
                    old=active_session(c,v);c.execute("DELETE FROM sessions WHERE visitor=?",(v,))
                    previous=v;v=secrets.token_hex(32);c.execute("DELETE FROM sessions WHERE expires <= ?",(int(time.time()),));c.execute("INSERT INTO sessions(visitor,email,expires) VALUES(?,?,?)",(v,email,int(time.time())+SESSION_TTL))
                    if not old or old[0]==email:c.execute("UPDATE messages SET visitor=? WHERE visitor=?",(v,previous))
                return self.json(200,{"ok":True},v)
            if path=="/api/logout":
                v,_=self.visitor()
                with db() as c:c.execute("DELETE FROM sessions WHERE visitor=?",(v,))
                return self.json(200,{"ok":True},secrets.token_hex(32))
            if path in ("/api/wishlist","/api/measurements"):
                v,_=self.visitor()
                with db() as c:
                    user=active_session(c,v)
                    if not user:return self.json(401,{"error":"Sign in to save to your account."})
                    email=user[0]
                    if path=="/api/wishlist":
                        pid=field("id",30)
                        if pid not in PRODUCT_IDS or type(d.get("saved")) is not bool:raise ValueError()
                        if d["saved"]:c.execute("INSERT OR IGNORE INTO wishlist(email,product_id) VALUES(?,?)",(email,pid))
                        else:c.execute("DELETE FROM wishlist WHERE email=? AND product_id=?",(email,pid))
                        c.commit();return self.json(200,{"saved":d["saved"]})
                    if d.get("clear") is True:
                        c.execute("DELETE FROM measurements WHERE email=?",(email,))
                        c.commit();return self.json(200,{"measurements":{}})
                    unit=field("unit",2)
                    if unit not in ("cm","in") or d.get("consent") is not True:raise ValueError()
                    measurements={"unit":unit}
                    for k in ("chest","waist","hip","length"):
                        value=d.get(k)
                        if value is None or value=="":continue
                        if type(value) not in (float,int) or not 1<=value<=(300 if unit=="cm" else 118.1):raise ValueError()
                        measurements[k]=round(value,1)
                    if len(measurements)==1:raise ValueError()
                    c.execute("INSERT INTO measurements VALUES(?,?) ON CONFLICT(email) DO UPDATE SET data=excluded.data",(email,json.dumps(measurements)))
                    c.commit();return self.json(200,{"measurements":measurements})
            if path=="/api/checkout":
                lines=d.get("lines")
                if not isinstance(lines,list) or not 1<=len(lines)<=30:raise ValueError()
                for line in lines:
                    if not isinstance(line,dict) or not re.fullmatch(r"gid://shopify/ProductVariant/\d+",str(line.get("merchandiseId",""))) or type(line.get("quantity")) is not int or not 1<=line["quantity"]<=20:raise ValueError()
                try:return self.json(200,{"url":checkout(lines)})
                except Exception:return self.json(503,{"error":"Shopify checkout is not available in this preview."})
            if path=="/api/chat" or path=="/api/admin/reply":
                v,new=self.visitor() if not admin else (field("visitor",64),None)
                msg=field("message",1500)
                with db() as c:
                    if admin and not c.execute("SELECT 1 FROM messages WHERE visitor=?",(v,)).fetchone(): return self.json(404,{"error":"Conversation not found"})
                    c.execute("INSERT INTO messages(visitor,role,text) VALUES(?,?,?)",(v,"admin" if admin else "visitor",msg))
                return self.json(201,{"ok":True},new)
            if path=="/api/enquiry":
                if d.get("honey") or d.get("consent") is not True: raise ValueError()
                data={k:field(k,n,k in ("name","email","service","message")) for k,n in {"name":90,"email":150,"service":120,"timeline":100,"budget":100,"website":500,"message":3000}.items()}
                if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",data["email"]): raise ValueError()
                for k,n in {"material":80,"colour":80,"desired_date":10,"inspiration":500}.items():
                    value=field(k,n,False)
                    if value:data[k]=value
                if "desired_date" in data:
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",data["desired_date"]):raise ValueError()
                    datetime.strptime(data["desired_date"],"%Y-%m-%d")
                if "measurements" in d:
                    m=d["measurements"]
                    if not isinstance(m,dict) or set(m)-{"unit","chest","waist","hip","length"} or m.get("unit") not in ("cm","in"):raise ValueError()
                    maximum=300 if m["unit"]=="cm" else 118.1
                    checked={"unit":m["unit"]}
                    for k in ("chest","waist","hip","length"):
                        if k not in m:continue
                        v=m[k]
                        if type(v) not in (float,int) or not math.isfinite(v) or not 1<=v<=maximum:raise ValueError()
                        checked[k]=round(v,1)
                    if len(checked)>1:data["measurements"]=checked
                ref=secrets.token_hex(6)
                v,new=self.visitor()
                with db() as c:
                    c.execute("INSERT INTO enquiries(id,data) VALUES(?,?)",(ref,json.dumps(data)))
                    user=active_session(c,v)
                    if user:c.execute("INSERT INTO account_requests VALUES(?,?)",(user[0],ref))
                sent=notify("V3 preview enquiry "+ref,json.dumps(data,indent=2));return self.json(201,{"ok":True,"reference":ref,"email_notified":sent},new)
            if path=="/api/book":
                if d.get("consent") is not True: raise ValueError()
                slot=field("slot",30);name=field("name",90);email=field("email",150)
                if slot not in slots() or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email): raise ValueError()
                try:
                    with db() as c: c.execute("INSERT INTO bookings(slot,name,email) VALUES(?,?,?)",(slot,name,email))
                except sqlite3.IntegrityError: return self.json(409,{"error":"Slot already reserved."})
                sent=notify("V3 preview consultation request",f"{slot}\n{name}\n{email}");return self.json(201,{"ok":True,"email_notified":sent})
            if path=="/api/analytics": return self.json(200,{"ok":True,"stored":False})
            return self.json(404,{"error":"Not found"})
        except (ValueError,KeyError,TypeError): return self.json(400,{"error":"Check your details and try again."})
        except sqlite3.IntegrityError: return self.json(409,{"error":"This request conflicts with an existing record. Please try again."})
        except sqlite3.OperationalError:
            logging.warning("Preview storage temporarily unavailable")
            return self.json(503,{"error":"Preview storage is temporarily unavailable. Please try again."})
if __name__=="__main__": ThreadingHTTPServer((os.getenv("HOST","127.0.0.1"),int(os.getenv("PORT","8000"))),Handler).serve_forever()

