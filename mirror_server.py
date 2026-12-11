from reading_rooms import room_request
import json, os, re, secrets, time, hmac, base64, urllib.request, urllib.error, socket
from social import Social, db, digest, stats, ThreadingHTTPServer, ROOT
from urllib.parse import urlsplit, unquote
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS profiles(token TEXT PRIMARY KEY, invite TEXT UNIQUE); CREATE TABLE IF NOT EXISTS friends(sender TEXT, receiver TEXT, relation TEXT, accepted INTEGER DEFAULT 0, PRIMARY KEY(sender,receiver)); CREATE TABLE IF NOT EXISTS reading_invites(id TEXT PRIMARY KEY, sender TEXT, receiver TEXT, book INTEGER, ts INTEGER);''')
def visible(c,a,b):
 return a==b or c.execute('SELECT 1 FROM friends WHERE accepted=1 AND ((sender=? AND receiver=?) OR (sender=? AND receiver=?))',(a,b,b,a)).fetchone() is not None
class Mirror(Social):
 def access(self):
  password=os.getenv('OQULA_ACCESS_CODE','')
  if not password:return True
  expected='Basic '+base64.b64encode(('oq ula'.replace(' ','')+':'+password).encode()).decode()
  if hmac.compare_digest(self.headers.get('Authorization',''),expected):return True
  self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="OQULA school"');self.send_header('Cache-Control','no-store');self.end_headers();return False
 def do_POST(self):
  if not self.access():return
  return super().do_POST()

 def do_GET(self):
  p=urlsplit(self.path).path
  if p=='/healthz':return self.out({'ok':True})
  if p=='/favicon.ico':
   self.send_response(204);self.end_headers();return
  if not self.access():return
  if p=='/api/live-config':
   with db() as c:
    if not self.user(c):return self.out({'error':'Гостевой профиль не готов'},401)
   servers=[{'urls':'stun:stun.l.google.com:19302'}]
   urls=os.getenv('OQULA_TURN_URLS','').split(','); user=os.getenv('OQULA_TURN_USER',''); pwd=os.getenv('OQULA_TURN_PASSWORD','')
   urls=[x.strip() for x in urls if x.strip().startswith(('turn:','turns:'))]
   if urls and user and pwd:servers.append({'urls':urls,'username':user,'credential':pwd})
   return self.out({'iceServers':servers,'relay':len(servers)>1})
  if p in ('/quest.mjs','/quest-world.mjs','/aisana.js','/covers/aisana-avatar.jpg','/covers/aisana-gestures.png'):
   f=ROOT/p.lstrip('/'); b=f.read_bytes(); kind={'.mjs':'text/javascript','.js':'text/javascript','.jpg':'image/jpeg','.png':'image/png'}[f.suffix]; self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  if p in ('/premium.js','/dashboard.js','/full-library.js') or re.fullmatch(r'/covers/(?:[0-9]|m[0-4]|kaz|challenge|family)\.webp',p):
   b=(ROOT/p.lstrip('/')).read_bytes();self.send_response(200);self.send_header('Content-Type','text/javascript' if p.endswith('.js') else 'image/webp');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  if p=='/api/portrait-status':
   key=os.getenv('OPENAI_API_KEY','').strip()
   return self.out({'enabled':os.getenv('ENABLE_PORTRAIT')=='1','key_configured':key.startswith('sk-'),'model':os.getenv('OPENAI_IMAGE_MODEL','gpt-image-1')})
  if p in ('/mirror.js','/index.html','/reading-rooms.js'):
   b=(ROOT/p.lstrip('/')).read_bytes(); self.send_response(200); self.send_header('Content-Type','text/javascript' if p.endswith('.js') else 'text/html; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b); return
  if p not in ('/api/friends','/api/feed','/api/invitations','/api/me') and not p.startswith('/api/video/'): return super().do_GET()
  with db() as c:
   u=self.user(c)
   if not u:return self.out({'error':'Войдите в аккаунт'},401)
   t=u['token']
   if p=='/api/me':return self.out({**stats(c,t),'name':u['name'],'invite':c.execute('SELECT invite FROM profiles WHERE token=?',(t,)).fetchone()[0]})
   if p=='/api/friends':
    rows=c.execute('SELECT f.relation,f.accepted, f.sender=? AS outgoing, p.invite,u.name FROM friends f JOIN users u ON u.token=CASE WHEN f.sender=? THEN f.receiver ELSE f.sender END JOIN profiles p ON p.token=u.token WHERE f.sender=? OR f.receiver=?',(t,t,t,t));return self.out([dict(x) for x in rows])
   if p=='/api/invitations':return self.out([dict(x) for x in c.execute('SELECT r.id,r.book,u.name FROM reading_invites r JOIN users u ON u.token=r.sender WHERE r.receiver=? AND r.ts>? ORDER BY r.ts DESC',(t,int(time.time())-86400))])
   if p=='/api/feed':
    rows=c.execute('SELECT id,owner,title,author,kind AS type,book,ts AS time,(SELECT count(*) FROM likes WHERE post=posts.id) AS count,(SELECT count(*) FROM likes WHERE post=posts.id AND token=?) AS liked FROM posts WHERE (kind<>\'story\' OR ts>?) ORDER BY ts DESC LIMIT 200',(t,int(time.time()*1000)-86400000));return self.out([{**{k:r[k] for k in r.keys() if k!='owner'},'mine':r['owner']==t} for r in rows if visible(c,t,r['owner'])])
   r=c.execute('SELECT * FROM posts WHERE id=?',(p.split('/')[-1],)).fetchone()
   if not r or not visible(c,t,r['owner']) or (r['kind']=='story' and r['ts']<int(time.time()*1000)-86400000):return self.out({'error':'Нет доступа'},403)
   self.send_response(200);self.send_header('Content-Type',r['mime']);self.send_header('Content-Length',str(len(r['video'])));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(r['video'])
 def handle_post(self):
  p=urlsplit(self.path).path
  if p.startswith('/api/room/'):
   return room_request(self,p.rsplit('/',1)[-1])
  if p=='/api/my-book':
   with db() as c:
    if not self.user(c):return self.out({'error':'Обновите страницу для гостевого доступа.'},401)
   key=os.getenv('OPENAI_API_KEY','').strip()
   if not key.startswith('sk-'):return self.out({'error':'Подключите API-ключ.'},503)
   d=json.loads(self.body());assert d.get('consent') is True
   hero=str(d.get('hero','')).strip()[:40] or 'Читатель'; genre=str(d.get('genre',''))[:60]; idea=str(d.get('idea',''))[:500]; interests=str(d.get('interests',''))[:600]; previous=str(d.get('previous',''))[:1800]; lang='kk' if d.get('lang')=='kk' else 'ru'
   system='Ты автор оригинальных добрых школьных приключений. Напиши вымышленную историю, не утверждай факты о реальном человеке, не используй личные данные кроме выбранного псевдонима. Безопасно для детей. Не копируй существующие книги. Верни только JSON объект с title, subtitle и chapters (массив ровно из 4 объектов с title и text). Каждая глава 90–130 слов, связный сюжет, завершение. Язык: '+('казахский' if lang=='kk' else 'русский')+'.'
   payload={'model':os.getenv('OPENAI_MODEL','gpt-4o-mini'),'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps({'hero':hero,'genre':genre,'idea':idea,'interests':interests,'previous_story_for_sequel':previous},ensure_ascii=False)}],'response_format':{'type':'json_object'},'max_tokens':3000}
   req=urllib.request.Request('https://api.openai.com/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
   try:
    with urllib.request.urlopen(req,timeout=120) as r: raw=json.load(r)
    b=json.loads(raw['choices'][0]['message']['content']); assert isinstance(b['chapters'],list) and len(b['chapters'])==4
    result={'title':str(b['title'])[:150],'subtitle':str(b.get('subtitle',''))[:250],'chapters':[{'title':str(ch['title'])[:150],'text':str(ch['text'])[:3500]} for ch in b['chapters']]}
    assert result['title'] and all(ch['text'].strip() for ch in result['chapters'])
    return self.out(result)
   except urllib.error.HTTPError as e:
    try: detail=str(json.loads(e.read()).get('error',{}).get('message',''))[:500];detail=re.sub(r'sk-[A-Za-z0-9_-]+','[hidden]',detail)
    except Exception: detail=''
    return self.out({'error':'OpenAI HTTP '+str(e.code)+' — '+detail},502)
   except (urllib.error.URLError,TimeoutError):return self.out({'error':'Нет ответа от AI. Попробуйте позже.'},504)
   except (ValueError,KeyError,AssertionError,TypeError,IndexError):return self.out({'error':'AI вернул неполную книгу. Повторите запрос.'},502)
  if p=='/api/portrait':
   with db() as c:
    if not self.user(c):return self.out({'error':'Войдите'},401)
   key=os.getenv('OPENAI_API_KEY','').strip()
   if not key.startswith('sk-'):return self.out({'error':'API-ключ не настроен. Перезапустите через START_AI.bat.'},503)
   if os.getenv('ENABLE_PORTRAIT')!='1':return self.out({'error':'Генерация выключена. Запустите START_AI.bat.'},503)
   d=json.loads(self.body());assert d.get('consent') is True
   photo=base64.b64decode(d['photo'],validate=True);assert len(photo)<600000 and photo.startswith(b'\xff\xd8')
   themes=['исторический путешественник по степи','смелый горный путешественник','пилот','герой семейной истории','садовник','исследователь будущего','сказочный путешественник','исторический рассказчик','юный философ','изобретатель']
   i=int(d.get('theme',0));assert 0<=i<len(themes)
   prompt='Create an age-appropriate illustrated storybook portrait using this photo as reference. Preserve the person’s general likeness and age. Costume theme: '+themes[i]+'. Fully clothed, friendly, magical library background, no text. A fictional reading avatar, not a claim about personality.'
   payload={'model':os.getenv('OPENAI_IMAGE_MODEL','gpt-image-1'),'prompt':prompt,'size':'1024x1024','quality':'low','images':[{'image_url':'data:image/jpeg;base64,'+base64.b64encode(photo).decode('ascii')}]}
   req=urllib.request.Request('https://api.openai.com/v1/images/edits',data=json.dumps(payload).encode('utf-8'),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
   try:
    with urllib.request.urlopen(req,timeout=240) as r:out=json.load(r)
    return self.out({'image':out['data'][0]['b64_json']})
   except urllib.error.HTTPError as e:
    try:
     detail=json.loads(e.read()).get('error',{})
     code=detail.get('code')
     diagnostic=str(detail.get('message','')).replace(key,'[hidden]')
     diagnostic=re.sub(r'sk-[A-Za-z0-9_-]+','[hidden]',diagnostic)
     diagnostic=re.sub(r'data:image/[^\s\"\']+','[image hidden]',diagnostic)[:700]
    except Exception: code=None; diagnostic=''
    print('Portrait API details:',code,diagnostic,flush=True)
    msg={400:'OpenAI отклонил изображение или параметры модели.',401:'API-ключ недействителен. Создайте новый ключ.',403:'Нет доступа к модели. Проверьте разрешения и верификацию организации.',429:'Лимит запросов или недостаточно средств API. Проверьте Billing.'}.get(e.code,'Ошибка сервиса OpenAI.')
    if code=='insufficient_quota':msg='Недостаточно средств API. Проверьте Billing.'
    print('Portrait API HTTP',e.code,flush=True)
    return self.out({'error':msg+' (HTTP '+str(e.code)+')'+(' — '+diagnostic if diagnostic else '')},502)
   except (TimeoutError,socket.timeout):return self.out({'error':'OpenAI не ответил за 240 секунд. Попробуйте позже.'},504)
   except urllib.error.URLError:return self.out({'error':'Нет соединения с OpenAI. Проверьте интернет.'},502)
   except Exception as e:
    print('Portrait error:',type(e).__name__,flush=True)
    return self.out({'error':'Не удалось обработать ответ генерации.'},502)
  if p=='/api/guest':
   with db() as c:
    t=secrets.token_urlsafe(32);g=secrets.token_hex(8);invite=secrets.token_hex(6).upper();salt=secrets.token_hex(16);name='Читатель '+invite[:6]
    c.execute('INSERT INTO groups VALUES(?)',(g,));c.execute('INSERT INTO users VALUES(?,?,?)',(t,g,name));c.execute('INSERT INTO accounts(phone,token,salt,password) VALUES(?,?,?,?)',('guest:'+t,t,salt,digest(secrets.token_urlsafe(32),salt)));c.execute('INSERT INTO profiles VALUES(?,?)',(t,invite));return self.out({'token':t,'name':name,'invite':invite})
  if p in ('/api/register','/api/login'):return self.out({'error':'Вход по телефону отключён'},410)
  if p in ('/api/join','/api/group'):return self.out({'error':'Используйте друзей'},410)
  if p not in ('/api/register','/api/login','/api/friend','/api/friend-response','/api/friend-remove','/api/reading-invite','/api/invite-dismiss','/api/like','/api/delete'):return super().handle_post()
  d=json.loads(self.body());
  with db() as c:
   if p in ('/api/register','/api/login'):
    phone=re.sub(r'\D','',str(d.get('phone','')));phone='7'+phone[1:] if len(phone)==11 and phone[0]=='8' else phone;password=str(d.get('password',''));assert 10<=len(phone)<=15 and 8<=len(password)<=128
    if p=='/api/register':
     name=str(d.get('name','')).strip()[:40];assert name and d.get('consent') is True
     if c.execute('SELECT 1 FROM accounts WHERE phone=?',(phone,)).fetchone():return self.out({'error':'Номер уже зарегистрирован'},409)
     t=secrets.token_urlsafe(32);salt=secrets.token_hex(16);g=secrets.token_hex(8);invite=secrets.token_hex(6).upper();c.execute('INSERT INTO groups VALUES(?)',(g,));c.execute('INSERT INTO users VALUES(?,?,?)',(t,g,name));c.execute('INSERT INTO accounts(phone,token,salt,password) VALUES(?,?,?,?)',(phone,t,salt,digest(password,salt)));c.execute('INSERT INTO profiles VALUES(?,?)',(t,invite));return self.out({'token':t,'name':name,'invite':invite})
    a=c.execute('SELECT a.*,u.name,p.invite FROM accounts a JOIN users u ON u.token=a.token JOIN profiles p ON p.token=a.token WHERE phone=?',(phone,)).fetchone()
    if not a or not hmac.compare_digest(a['password'],digest(password,a['salt'])):return self.out({'error':'Неверный номер или пароль'},401)
    return self.out({'token':a['token'],'name':a['name'],'invite':a['invite']})
   u=self.user(c)
   if not u:return self.out({'error':'Войдите'},401)
   t=u['token']
   if p in ('/api/like','/api/delete'):
    r=c.execute('SELECT owner FROM posts WHERE id=?',(d['id'],)).fetchone()
    if not r or not visible(c,t,r['owner']):return self.out({'error':'Нет доступа'},403)
    if p=='/api/delete':
     if r['owner']!=t:return self.out({'error':'Нет доступа'},403)
     c.execute('DELETE FROM likes WHERE post=?',(d['id'],));c.execute('DELETE FROM posts WHERE id=?',(d['id'],))
    elif c.execute('DELETE FROM likes WHERE post=? AND token=?',(d['id'],t)).rowcount==0:c.execute('INSERT INTO likes VALUES(?,?)',(d['id'],t))
    return self.out({'ok':True})
   if p=='/api/invite-dismiss':c.execute('DELETE FROM reading_invites WHERE id=? AND receiver=?',(d['id'],t));return self.out({'ok':True})
   other=c.execute('SELECT token FROM profiles WHERE invite=?',(str(d.get('invite','')).strip().upper(),)).fetchone()
   if not other or other[0]==t:return self.out({'error':'Код не найден или это ваш код'},404)
   o=other[0]
   if p=='/api/friend':
    rel=d.get('relation','friend');assert rel in ('friend','family')
    if c.execute('SELECT 1 FROM friends WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?)',(t,o,o,t)).fetchone():return self.out({'error':'Заявка уже существует'},409)
    c.execute('INSERT INTO friends VALUES(?,?,?,0)',(t,o,rel))
   elif p=='/api/friend-response':
    if d.get('accept') is True:c.execute('UPDATE friends SET accepted=1 WHERE sender=? AND receiver=?',(o,t))
    else:c.execute('DELETE FROM friends WHERE sender=? AND receiver=?',(o,t))
   elif p=='/api/friend-remove':c.execute('DELETE FROM friends WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?)',(t,o,o,t))
   elif p=='/api/reading-invite':
    if not visible(c,t,o):return self.out({'error':'Сначала добавьте в друзья'},403)
    b=int(d['book']);assert 0<=b<1000;c.execute('INSERT INTO reading_invites VALUES(?,?,?,?,?)',(secrets.token_hex(10),t,o,b,int(time.time())))
   return self.out({'ok':True})
if __name__=='__main__':
 print('OQULA: http://localhost:8080',flush=True);ThreadingHTTPServer((os.getenv('OQULA_BIND','127.0.0.1'),int(os.getenv('PORT','8080'))),Mirror).serve_forever()
