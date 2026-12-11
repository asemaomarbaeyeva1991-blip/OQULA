import re, difflib, time, secrets, threading, json, hashlib
from server import db
rooms={}; lock=threading.RLock()
def room_request(handler, action):
 d=json.loads(handler.body()); now=time.time()
 with db() as c:
  u=handler.user(c)
  if not u:return handler.out({'error':'Гостевой профиль ещё не готов'},401)
  token=u['token']; name=u['name']
 with lock:
  for k,r in list(rooms.items()):
   if now-r['seen'].get(r['host'],0)>90 or now-r['updated']>7200:del rooms[k];continue
   for t in list(r['members']):
    if t!=r['host'] and now-r['seen'].get(t,0)>45:
     r['members'].pop(t,None);r['seen'].pop(t,None);r['messages'].clear()
  if action=='create':
   code=secrets.token_hex(3).upper()
   while code in rooms:code=secrets.token_hex(3).upper()
   book=int(d.get('book',0));assert 0<=book<10
   rooms[code]={'battle':{'round':0,'turn':token,'scores':{},'results':[],'finished':False},'host':token,'members':{token:name},'seen':{token:now},'book':book,'page':0,'messages':{},'reactions':[],'updated':now,'title':str(d.get('title','Читаем вместе'))[:80]}
   return handler.out({'code':code})
  code=str(d.get('code',''));r=rooms.get(code)
  if not r:return handler.out({'error':'Комната закрыта или ссылка неверна'},404)
  if action=='join':
   if token not in r['members'] and len(r['members'])>=2:return handler.out({'error':'В комнате уже два читателя'},409)
   r['members'][token]=name;r['seen'][token]=now;r['updated']=now
   return handler.out({'ok':True})
  if token not in r['members']:return handler.out({'error':'Сначала войдите в комнату'},403)
  r['updated']=now;r['seen'][token]=now
  if action=='leave':
   if token==r['host']:del rooms[code]
   else:r['members'].pop(token,None);r['seen'].pop(token,None);r['messages'].clear()
   return handler.out({'ok':True})
  b=r['battle']
  if action=='battle_reset':
   if token!=r['host']:return handler.out({'error':'Только ведущий'},403)
   r['battle']=b={'round':0,'turn':token,'scores':{},'results':[],'finished':False}
  if action=='battle_read':
   if b['finished'] or b['turn']!=token or len(r['members'])!=2:return handler.out({'error':'Дождитесь своей очереди и второго читателя'},409)
   passages=['Чтение помогает человеку понимать мир и открывать новые идеи. Каждый день мы можем узнавать что то новое и делиться знаниями с друзьями.','Герои книг учат нас замечать поступки людей и размышлять о последствиях решений. Важно понимать не только события но и причины этих событий.','Когда мы читаем вместе мы слушаем друг друга и учимся уважать разные мнения. Настоящее достижение начинается с терпения и ежедневной практики.']
   norm=lambda s:re.findall(r'\w+',s.lower().replace('ё','е'))
   expected=norm(passages[b['round']]); actual=norm(str(d.get('transcript',''))[:5000]); match=difflib.SequenceMatcher(None,expected,actual,autojunk=False); accuracy=round(100*sum(x.size for x in match.get_matching_blocks())/len(expected)); accuracy=min(accuracy,100)
   if accuracy<90:return handler.out({'error':f'Совпадение {accuracy}%. Попробуйте прочитать весь текст ещё раз.'},400)
   points=100+accuracy//2; b['scores'][token]=b['scores'].get(token,0)+points;b['results'].append({'name':name,'round':b['round']+1,'accuracy':accuracy,'points':points})
   if token==r['host']:b['turn']=next(t for t in r['members'] if t!=token)
   else:
    b['round']+=1;b['turn']=r['host'];b['finished']=b['round']>=3
  if action=='page':
   if token!=r['host']:return handler.out({'error':'Страницы меняет ведущий'},403)
   book=int(d['book']);page=int(d['page']);assert 0<=book<10 and 0<=page<1000;r.update(book=book,page=page)
  if action=='reaction':
   emoji=d.get('emoji');assert emoji in ('❤️','👏','📚','✨','👍')
   if not r['reactions'] or now-r['reactions'][-1]['time']>.25:r['reactions'].append({'id':secrets.token_hex(6),'emoji':emoji,'time':now});r['reactions']=r['reactions'][-30:]
  if action=='signal':
   others=[t for t in r['members'] if t!=token]
   if others:
    q=r['messages'].setdefault(others[0],[]);assert len(q)<256;msg=d['message'];assert isinstance(msg,dict);q.append(msg)
  return handler.out({'battle':{'round':b['round'],'myTurn':b['turn']==token,'finished':b['finished'],'scores':[{'name':n,'points':b['scores'].get(t,0)} for t,n in r['members'].items()],'results':b['results']},'host':token==r['host'],'title':r['title'],'book':r['book'],'page':r['page'],'reactions':r['reactions'],'peer_id':next((hashlib.sha256(t.encode()).hexdigest()[:16] for t in r['members'] if t!=token),None),'peer':next((n for t,n in r['members'].items() if t!=token),None),'signals':r['messages'].pop(token,[]) if action=='poll' else []})
