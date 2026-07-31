"""CashFlow360 local production-style server: static files + SQLite account/data API.
Run: python3 server.py, then visit http://localhost:8080
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sqlite3, json, secrets, hashlib, hmac, os
ROOT=Path(__file__).parent; DB=ROOT/'cashflow360.sqlite3'
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 c=db(); c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, business TEXT NOT NULL, password_hash TEXT NOT NULL, salt TEXT NOT NULL); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS transactions(id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, payload TEXT NOT NULL); CREATE TABLE IF NOT EXISTS settings(user_id INTEGER PRIMARY KEY, dismissed TEXT NOT NULL DEFAULT '[]', workspace TEXT NOT NULL DEFAULT '{}');''');
 try:c.execute("ALTER TABLE settings ADD COLUMN workspace TEXT NOT NULL DEFAULT '{}'")
 except sqlite3.OperationalError:pass
 c.commit();c.close()
def password(raw,salt=None):
 salt=salt or secrets.token_hex(16); return salt,hashlib.pbkdf2_hmac('sha256',raw.encode(),bytes.fromhex(salt),150000).hex()
class App(SimpleHTTPRequestHandler):
 def json(self,status,data):
  b=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def body(self): return json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))) or b'{}')
 def user(self):
  token=self.headers.get('Authorization','').removeprefix('Bearer ');c=db();r=c.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?',(token,)).fetchone();c.close();return r
 def do_POST(self):
  try:
   p=self.body()
   if self.path=='/api/signup':
    email=p.get('email','').strip().lower(); raw=p.get('password','');business=p.get('business','').strip()
    if not email or not business or len(raw)<8:return self.json(400,{'error':'Provide a business name, email, and password of at least 8 characters.'})
    salt,h=password(raw);c=db()
    try:c.execute('INSERT INTO users(email,business,password_hash,salt) VALUES(?,?,?,?)',(email,business,h,salt));c.commit()
    except sqlite3.IntegrityError:return self.json(409,{'error':'An account already exists for this email.'})
    finally:c.close()
    return self.json(201,{'ok':True})
   if self.path=='/api/signin':
    email=p.get('email','').strip().lower();c=db();u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if not u: c.close();return self.json(401,{'error':'We could not find an account with that email.'})
    _,h=password(p.get('password',''),u['salt'])
    if not hmac.compare_digest(h,u['password_hash']):c.close();return self.json(401,{'error':'That password is not correct.'})
    token=secrets.token_urlsafe(32);c.execute('INSERT INTO sessions(token,user_id) VALUES(?,?)',(token,u['id']));c.commit();c.close();return self.json(200,{'token':token,'business':u['business']})
   u=self.user()
   if not u:return self.json(401,{'error':'Please sign in.'})
   if self.path=='/api/save':
    tx=p.get('transactions',[]); dismissed=p.get('dismissed',[]); workspace=p.get('workspace',{})
    if not isinstance(tx,list) or not isinstance(dismissed,list) or not isinstance(workspace,dict):return self.json(400,{'error':'Invalid workspace data.'})
    c=db();c.execute('DELETE FROM transactions WHERE user_id=?',(u['id'],));c.executemany('INSERT INTO transactions(id,user_id,payload) VALUES(?,?,?)',[(str(x.get('id',secrets.token_hex(8))),u['id'],json.dumps(x)) for x in tx]);c.execute('INSERT INTO settings(user_id,dismissed,workspace) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET dismissed=excluded.dismissed,workspace=excluded.workspace',(u['id'],json.dumps(dismissed),json.dumps(workspace)));c.commit();c.close();return self.json(200,{'ok':True})
   if self.path=='/api/signout':
    token=self.headers.get('Authorization','').removeprefix('Bearer ');c=db();c.execute('DELETE FROM sessions WHERE token=?',(token,));c.commit();c.close();return self.json(200,{'ok':True})
   return self.json(404,{'error':'Not found'})
  except Exception:return self.json(500,{'error':'Server error'})
 def do_GET(self):
  if self.path=='/api/workspace':
   u=self.user()
   if not u:return self.json(401,{'error':'Please sign in.'})
   c=db();rows=c.execute('SELECT payload FROM transactions WHERE user_id=?',(u['id'],)).fetchall();s=c.execute('SELECT dismissed,workspace FROM settings WHERE user_id=?',(u['id'],)).fetchone();c.close();return self.json(200,{'transactions':[json.loads(x['payload']) for x in rows],'dismissed':json.loads(s['dismissed']) if s else [],'workspace':json.loads(s['workspace']) if s else {},'business':u['business']})
  return super().do_GET()
if __name__=='__main__':init();ThreadingHTTPServer(('0.0.0.0',8080),App).serve_forever()
