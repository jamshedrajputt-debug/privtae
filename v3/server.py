"""Isolated authenticated V3 preview. No production services or credentials."""
import os, json, sqlite3, secrets, hmac, base64, time, threading, re, smtplib, ssl
from pathlib import Path
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
DB=os.environ.get("DB_PATH",str(ROOT/"preview.sqlite3"))
PREVIEW=os.environ.get("PREVIEW_PASSWORD","")
ADMIN=os.environ.get("ADMIN_PASSWORD","")
if min(len(PREVIEW),len(ADMIN))<16 or PREVIEW==ADMIN:
    raise SystemExit("Set separate PREVIEW_PASSWORD and ADMIN_PASSWORD (min 16 characters).")
def db():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; return c
with db() as c:
    c.executescript("""CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,visitor TEXT NOT NULL,role TEXT NOT NULL,text TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS enquiries(id TEXT PRIMARY KEY,data TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS bookings(slot TEXT PRIMARY KEY,name TEXT NOT NULL,email TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);""")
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
    except Exception: return False
limits={}; lock=threading.Lock()
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/"public"),**kw)
    def log_message(self,fmt,*args): pass
    def end_headers(self):
        self.send_header("Cache-Control","no-store");self.send_header("X-Robots-Tag","noindex, nofollow");self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY");self.send_header("Referrer-Policy","no-referrer");self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        super().end_headers()
    def auth(self,admin=False):
        try:
            raw=base64.b64decode(self.headers.get("Authorization","").removeprefix("Basic "),validate=True).decode();u,p=raw.split(":",1)
            if u=="admin" and hmac.compare_digest(p,ADMIN): return True
            if not admin and u=="preview" and hmac.compare_digest(p,PREVIEW): return True
        except Exception: pass
        self.send_response(401);self.send_header("WWW-Authenticate",'Basic realm="V3 admin" ' if admin else 'Basic realm="V3 private preview"');self.end_headers();return False
    def json(self,status,data,cookie=None):
        b=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(b)))
        if cookie: self.send_header("Set-Cookie",f"mjvisitor={cookie}; Path=/; HttpOnly; SameSite=Strict"+("; Secure" if os.getenv("HTTPS_ONLY")=="1" else ""))
        self.end_headers();self.wfile.write(b)
    def visitor(self):
        m=re.search(r"(?:^|;\s*)mjvisitor=([a-f0-9]{64})(?:;|$)",self.headers.get("Cookie",""));return (m.group(1),None) if m else (v:=secrets.token_hex(32),v)
    def do_HEAD(self):
        if self.auth(self.path.startswith("/admin")): super().do_HEAD()
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/healthz": return self.json(200,{"ok":True})
        if not self.auth(path.startswith("/admin") or path.startswith("/api/admin")): return
        if path=="/api/chat":
            v,new=self.visitor()
            with db() as c: rows=c.execute("SELECT role,text,created FROM messages WHERE visitor=? ORDER BY id LIMIT 300",(v,)).fetchall()
            return self.json(200,{"messages":[dict(x) for x in rows]},new)
        if path=="/api/slots":
            with db() as c: taken={r[0] for r in c.execute("SELECT slot FROM bookings")}
            return self.json(200,{"slots":[s for s in slots() if s not in taken]})
        if path=="/api/admin/inbox":
            with db() as c:
                return self.json(200,{k:[dict(x) for x in c.execute(q)] for k,q in {"messages":"SELECT * FROM messages ORDER BY id DESC LIMIT 300","enquiries":"SELECT * FROM enquiries ORDER BY created DESC LIMIT 100","bookings":"SELECT * FROM bookings ORDER BY slot LIMIT 100"}.items()})
        if path.startswith("/api/"): return self.json(404,{"error":"Not found"})
        # Serve only regular public files; never enumerate directories.
        if path=="/": self.path="/index.html"
        target=Path(self.translate_path(self.path))
        if not target.is_file(): return self.json(404,{"error":"Not found"})
        super().do_GET()
    def do_POST(self):
        path=urlsplit(self.path).path; admin=path.startswith("/api/admin")
        if not self.auth(admin): return
        if self.headers.get("X-MJ-Request")!="1" or self.headers.get("Sec-Fetch-Site")=="cross-site": return self.json(403,{"error":"Invalid request origin"})
        with lock:
            now=time.monotonic(); key=self.client_address[0]
            prior=[x for x in limits.get(key,[]) if now-x<60]
            if len(prior)>=60: return self.json(429,{"error":"Please wait before trying again."})
            limits[key]=prior+[now]
        try:
            length=int(self.headers.get("Content-Length",0))
            if not 0<length<=16000: raise ValueError()
            d=json.loads(self.rfile.read(length))
            if not isinstance(d,dict): raise ValueError()
            def field(k,maxlen,required=True):
                v=d.get(k,"")
                if not isinstance(v,str) or len(v)>maxlen or (required and not v.strip()): raise ValueError()
                return v.strip()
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
                ref=secrets.token_hex(6)
                with db() as c: c.execute("INSERT INTO enquiries(id,data) VALUES(?,?)",(ref,json.dumps(data)))
                sent=notify("V3 preview enquiry "+ref,json.dumps(data,indent=2));return self.json(201,{"ok":True,"reference":ref,"email_notified":sent})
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
if __name__=="__main__": ThreadingHTTPServer((os.getenv("HOST","127.0.0.1"),int(os.getenv("PORT","8000"))),Handler).serve_forever()
