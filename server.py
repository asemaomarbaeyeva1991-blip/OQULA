import os, json, sqlite3, secrets, time, re, hashlib, hmac, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('DATA_DIR',str(ROOT/'data'))); DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'app.db'
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
with db() as c: c.executescript('''CREATE TABLE IF NOT EXISTS groups(code TEXT PRIMARY KEY); CREATE TABLE IF NOT EXISTS users(token TEXT PRIMARY KEY, code TEXT, name TEXT); CREATE TABLE IF NOT EXISTS posts(id TEXT PRIMARY KEY, code TEXT, owner TEXT, title TEXT, author TEXT, kind TEXT, book INTEGER, ts INTEGER, mime TEXT, video BLOB); CREATE TABLE IF NOT EXISTS likes(post TEXT, token TEXT, PRIMARY KEY(post,token));''')
class H(BaseHTTPRequestHandler):
 def out(self,obj,status=200):
  b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
 def user(self,c): return c.execute('SELECT * FROM users WHERE token=?',(self.headers.get('X-Token',''),)).fetchone()
 def body(self,limit=1024*1024):
  n=int(self.headers.get('Content-Length','0')); assert 0<=n<=limit; return self.rfile.read(n)
 def do_GET(self):
  p=urlsplit(self.path).path
  if p=='/':
   b=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b); return
  with db() as c:
   u=self.user(c)
   if not u: return self.out({'error':'Войдите в закрытую группу'},401)
   if p=='/api/feed':
    rows=c.execute('SELECT id,title,author,kind AS type,book,ts AS time,(SELECT count(*) FROM likes WHERE post=posts.id) AS count,(SELECT count(*) FROM likes WHERE post=posts.id AND token=?) AS liked FROM posts WHERE code=? AND (kind<>\'story\' OR ts>?) ORDER BY ts DESC LIMIT 100',(u['token'],u['code'],int(time.time()*1000)-86400000)).fetchall(); return self.out([dict(r) for r in rows])
   if p.startswith('/api/video/'):
    r=c.execute('SELECT mime,video FROM posts WHERE id=? AND code=?',(p.split('/')[-1],u['code'])).fetchone()
    if r: self.send_response(200); self.send_header('Content-Type',r['mime']); self.send_header('Content-Length',str(len(r['video']))); self.end_headers(); self.wfile.write(r['video']); return
  self.out({'error':'Не найдено'},404)
 def do_POST(self):
  try: self.handle_post()
  except (ValueError,AssertionError,KeyError,json.JSONDecodeError): self.out({'error':'Некорректные данные или слишком большой файл'},400)
  except Exception as e: self.out({'error':'Сервис временно недоступен'},500)
 def handle_post(self):
  p=urlsplit(self.path).path
  with db() as c:
   if p=='/api/join':
    d=json.loads(self.body()); name=str(d['name']).strip()[:40]; assert name; code=str(d.get('code','')).strip().upper()
    if not code: code=secrets.token_hex(8).upper(); c.execute('INSERT INTO groups VALUES(?)',(code,))
    elif not c.execute('SELECT 1 FROM groups WHERE code=?',(code,)).fetchone(): return self.out({'error':'Группа не найдена'},404)
    token=secrets.token_urlsafe(32); c.execute('INSERT INTO users VALUES(?,?,?)',(token,code,name)); return self.out({'token':token,'code':code,'name':name})
   u=self.user(c)
   if not u: return self.out({'error':'Войдите в группу'},401)
   if p=='/api/publish':
    from urllib.parse import unquote
    mime=self.headers.get('Content-Type','').split(';')[0]; assert mime in ('video/webm','video/mp4','video/quicktime'); b=self.body(25*1024*1024); assert b; title=unquote(self.headers.get('X-Title',''))[:100]; kind=self.headers.get('X-Kind','feed'); assert kind in ('feed','story'); book=int(self.headers.get('X-Book','0')); assert 0<=book<1000
    id=secrets.token_hex(12); c.execute('INSERT INTO posts VALUES(?,?,?,?,?,?,?,?,?,?)',(id,u['code'],u['token'],title,u['name'],kind,book,int(time.time()*1000),mime,b)); return self.out({'id':id})
   d=json.loads(self.body())
   if p in ('/api/like','/api/delete'):
    r=c.execute('SELECT owner FROM posts WHERE id=? AND code=?',(d['id'],u['code'])).fetchone()
    if not r: return self.out({'error':'Не найдено'},404)
    if p=='/api/delete':
     if r['owner']!=u['token']: return self.out({'error':'Только автор может удалить видео'},403)
     c.execute('DELETE FROM posts WHERE id=?',(d['id'],)); c.execute('DELETE FROM likes WHERE post=?',(d['id'],))
    elif c.execute('SELECT 1 FROM likes WHERE post=? AND token=?',(d['id'],u['token'])).fetchone(): c.execute('DELETE FROM likes WHERE post=? AND token=?',(d['id'],u['token']))
    else: c.execute('INSERT INTO likes VALUES(?,?)',(d['id'],u['token']))
    return self.out({'ok':True})
   if p=='/api/ai':
    key=os.environ.get('OPENAI_API_KEY');
    if not key: return self.out({'error':'Администратор ещё не подключил AI API'},503)
    prompt=str(d.get('prompt',''))[:3500]; req=urllib.request.Request('https://api.openai.com/v1/chat/completions',data=json.dumps({'model':os.environ.get('OPENAI_MODEL','gpt-4o-mini'),'messages':[{'role':'system','content':'Ты доброжелательный школьный помощник по чтению. Отвечай кратко, безопасно, на русском или казахском. Не запрашивай личные данные. Не диагностируй характер по внешности. Не выдумывай содержание книг.'},{'role':'user','content':prompt}],'max_tokens':350}).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
     with urllib.request.urlopen(req,timeout=60) as r: result=json.load(r)
    except urllib.error.HTTPError as e:
     return self.out({'error':{401:'Недействительный API-ключ',403:'Нет доступа к модели AI',429:'Лимит или недостаточно средств API'}.get(e.code,'Ошибка OpenAI')+' (HTTP '+str(e.code)+')'},502)
    except (urllib.error.URLError,TimeoutError):return self.out({'error':'Нет ответа от OpenAI. Проверьте интернет.'},502)
    return self.out({'answer':result['choices'][0]['message']['content']})
  self.out({'error':'Не найдено'},404)
if __name__=='__main__': ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8000'))),H).serve_forever()
