import re, time, json, secrets, hashlib, hmac, os, threading, urllib.request
from server import H, db, ThreadingHTTPServer, ROOT
import mimetypes
from collections import defaultdict
join_attempts=defaultdict(list)
join_lock=threading.Lock()
def allow_join(ip):
 with join_lock:
  now=time.monotonic(); a=[t for t in join_attempts[ip] if now-t<300]; join_attempts[ip]=a
  if len(a)>=15:return False
  a.append(now);return True
def new_code(c):
 for _ in range(100):
  code=str(100000+secrets.randbelow(900000))
  if c.execute("INSERT OR IGNORE INTO groups VALUES(?)",(code,)).rowcount:return code
 raise RuntimeError("Нет свободного кода")
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS accounts(phone TEXT PRIMARY KEY, token TEXT UNIQUE, salt TEXT, password TEXT, points INTEGER DEFAULT 0, telegram TEXT UNIQUE); CREATE TABLE IF NOT EXISTS achievements(token TEXT, event TEXT, PRIMARY KEY(token,event)); CREATE TABLE IF NOT EXISTS links(code TEXT PRIMARY KEY, token TEXT, expires INTEGER);''')
def stats(c,token):
 p=c.execute('SELECT points FROM accounts WHERE token=?',(token,)).fetchone(); points=p[0] if p else 0
 likes=c.execute('SELECT count(*) FROM likes JOIN posts ON likes.post=posts.id WHERE posts.owner=? AND likes.token<>posts.owner',(token,)).fetchone()[0]
 return {'points':points,'likes':likes,'bonus':points+min(likes,100)*2,'completed':[int(r[0].split(':')[1]) for r in c.execute("SELECT event FROM achievements WHERE token=? AND event LIKE 'book:%'",(token,))]}
def digest(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),300000).hex()
class Social(H):
 def do_GET(self):
  path=self.path.split("?")[0]
  if path in ('/reading-book/index.html','/reading-book/') or path in ('/literary-hands/index.html','/literary-hands/'):
   target='/academy/book-3d/OPEN_BOOK.html' if path.startswith('/reading-book') else '/academy/stem-3d/index.html'
   query=self.path.partition('?')[2]
   self.send_response(302);self.send_header('Location',target+('?' + query if query else ''));self.end_headers();return
  if path.startswith(('/academy/', '/reading-book/', '/literary-hands/')):
   from urllib.parse import unquote
   base=(ROOT/path.split('/')[1]).resolve()
   f=(ROOT/unquote(path).lstrip('/')).resolve()
   if f.is_dir(): f=(f/'index.html').resolve()
   if not f.is_relative_to(base) or not f.is_file(): return self.out({'error':'Not found'},404)
   kind={'.mjs':'text/javascript','.js':'text/javascript','.wasm':'application/wasm','.html':'text/html; charset=utf-8','.task':'application/octet-stream','.tflite':'application/octet-stream'}.get(f.suffix,mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
   self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(f.stat().st_size));self.end_headers()
   with f.open('rb') as stream:
    import shutil
    shutil.copyfileobj(stream,self.wfile)
   return
  if path in ("/reading-ar.js","/book-world.js","/book-scene.mjs","/three-book.mjs","/soft-site-voice.js") or path=="/classroom.js" or path=="/class-face.tflite" or path.startswith("/hands-lab/assets/"):
   f=(ROOT/path.lstrip("/")).resolve()
   if ROOT.resolve() not in f.parents or not f.is_file(): return self.out({"error":"Not found"},404)
   data=f.read_bytes(); self.send_response(200); self.send_header("Content-Type", "text/javascript" if f.suffix in (".js",".mjs") else "application/wasm" if f.suffix==".wasm" else "application/octet-stream"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data); return
  if self.path.split('?')[0]=='/api/me':
   with db() as c:
    u=self.user(c)
    if not u:return self.out({'error':'Войдите'},401)
    return self.out(stats(c,u['token']))
  return super().do_GET()
 def handle_post(self):
  path=self.path.split('?')[0]
  if path not in ('/api/register','/api/login','/api/reward','/api/telegram','/api/group','/api/join'):return super().handle_post()
  d=json.loads(self.body());
  with db() as c:
   if path in ('/api/register','/api/login'):return self.out({'error':'Регистрация отключена'},410)
   if path=='/api/join':
    if not allow_join(self.client_address[0]):return self.out({'error':'Слишком много попыток. Подождите 5 минут.'},429)
    name=str(d.get('name','')).strip()[:40]; assert name
    code=str(d.get('code','')).strip().upper()
    if code:
     if not c.execute('SELECT 1 FROM groups WHERE code=?',(code,)).fetchone():return self.out({'error':'Группа не найдена'},404)
    else:code=new_code(c)
    token=secrets.token_urlsafe(32);salt=secrets.token_hex(16)
    c.execute('INSERT INTO users VALUES(?,?,?)',(token,code,name));c.execute('INSERT INTO accounts(phone,token,salt,password) VALUES(?,?,?,?)',('guest:'+token,token,salt,digest(secrets.token_urlsafe(32),salt)))
    return self.out({'token':token,'code':code,'name':name})
   u=self.user(c)
   if not u or not c.execute('SELECT 1 FROM accounts WHERE token=?',(u['token'],)).fetchone():return self.out({'error':'Войдите в аккаунт'},401)
   token=u['token']
   if path=='/api/reward':
    kind=d.get('kind'); book=int(d.get('book',0)); assert 0<=book<1000
    if kind=='book': event=f'book:{book}';amount=100
    elif kind=='puzzle':event=f'puzzle:{book}';amount=20
    elif kind=='family':event=f'family:{int(time.time())//86400}';amount=50
    else:return self.out(stats(c,token))
    if c.execute('INSERT OR IGNORE INTO achievements VALUES(?,?)',(token,event)).rowcount:c.execute('UPDATE accounts SET points=points+? WHERE token=?',(amount,token))
    return self.out(stats(c,token))
   if path=='/api/group':
    if not allow_join(self.client_address[0]):return self.out({'error':'Слишком много попыток. Подождите 5 минут.'},429)
    code=str(d.get('code','')).strip().upper()
    if not c.execute('SELECT 1 FROM groups WHERE code=?',(code,)).fetchone():return self.out({'error':'Группа не найдена'},404)
    c.execute('UPDATE users SET code=? WHERE token=?',(code,token));return self.out(dict(c.execute('SELECT * FROM users WHERE token=?',(token,)).fetchone()))
   if path=='/api/telegram':
    code=secrets.token_hex(5);c.execute('DELETE FROM links WHERE token=?',(token,));c.execute('INSERT INTO links VALUES(?,?,?)',(code,token,int(time.time())+600));return self.out({'code':code,'bot':os.getenv('TELEGRAM_BOT_NAME','')})
def bot():
 token=os.getenv('TELEGRAM_BOT_TOKEN');
 if not token:return
 def call(method,data):
  req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'});return json.load(urllib.request.urlopen(req,timeout=40))
 menu={'keyboard':[['📚 Мои книги','🏆 Баллы и статус'],['👨‍👩‍👧 Семейное чтение','🎁 Бонусы'],['🌐 Открыть OQULA','❓ Помощь']],'resize_keyboard':True}
 offset=0
 while True:
  try:
   for upd in call('getUpdates',{'offset':offset,'timeout':25}).get('result',[]):
    offset=upd['update_id']+1;m=upd.get('message',{});chat=m.get('chat',{}); t=m.get('text','');cid=str(chat.get('id',''))
    if chat.get('type')!='private':continue
    with db() as c:
     if t.startswith('/start '):
      link=c.execute('SELECT * FROM links WHERE code=? AND expires>?',(t.split(' ',1)[1],int(time.time()))).fetchone()
      if link:
       c.execute('UPDATE accounts SET telegram=NULL WHERE telegram=?',(cid,));c.execute('UPDATE accounts SET telegram=? WHERE token=?',(cid,link['token']));c.execute('DELETE FROM links WHERE code=?',(link['code'],))
     a=c.execute('SELECT * FROM accounts WHERE telegram=?',(cid,)).fetchone();url=os.getenv('PUBLIC_URL','Адрес приложения предоставит администратор')
     if not a:reply='📚 OQULA LIVE AI\nОткройте профиль приложения → Telegram → привяжите аккаунт одноразовой ссылкой.'
     else:
      s=stats(c,a['token']);p=s['points'];rank='Легенда' if p>=1000 else 'Мастер' if p>=500 else 'Исследователь' if p>=200 else 'Читатель' if p>=100 else 'Новичок'
      reply={'📚 Мои книги':f'📚 Завершено книг: {len(s["completed"])}','🏆 Баллы и статус':f'🏆 {rank}\nБаллы: {p}\nЛайки: {s["likes"]}','🎁 Бонусы':f'🎁 {s["bonus"]} виртуальных монет. Откройте профиль для эффектов.','👨‍👩‍👧 Семейное чтение':'🌳 Пригласите близких в закрытую комнату семейного чтения: '+url,'🌐 Открыть OQULA':url,'❓ Помощь':'Читайте вместе, завершайте книги и получайте баллы. Поддержка: администратор вашей группы.'}.get(t,'✨ Добро пожаловать в OQULA LIVE AI! Выберите раздел в меню.')
    call('sendMessage',{'chat_id':cid,'text':reply,'reply_markup':menu})
  except Exception:time.sleep(5)
if __name__=='__main__':
 threading.Thread(target=bot,daemon=True).start();ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Social).serve_forever()
