import os, sys, getpass, subprocess, shutil, socket, time, re, secrets, webbrowser
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
exe=shutil.which('cloudflared') or (str(Path.cwd()/'cloudflared.exe') if Path('cloudflared.exe').is_file() else None)
if not exe:
 print('Cloudflared не найден. Установите: winget install --id Cloudflare.cloudflared -e');sys.exit(1)
with socket.socket() as s:
 if s.connect_ex(('127.0.0.1',8080))==0:sys.exit('Порт 8080 занят. Остановите старый сервер Ctrl+C.')
code=secrets.token_hex(6);os.environ.update(OQULA_ACCESS_CODE=code,OQULA_BIND='127.0.0.1',PORT='8080')
key=os.getenv('OPENAI_API_KEY','').strip() or getpass.getpass('Новый API-ключ OpenAI (Enter = без AI): ').strip()
if key and not key.startswith('sk-'):sys.exit('Неверный формат ключа')
os.environ['OPENAI_API_KEY']=key;os.environ['ENABLE_PORTRAIT']='1' if key else '0'
if not os.getenv('OQULA_TURN_URLS'):
 urls=input('TURN URL (Enter = STUN, не все сети): ').strip()
 if urls and not all(x.strip().startswith(('turn:','turns:')) for x in urls.split(',')):sys.exit('TURN URL должен начинаться с turn: или turns:. API-ключ сюда не вставляйте.')
 if urls:
  os.environ['OQULA_TURN_URLS']=urls;os.environ['OQULA_TURN_USER']=input('TURN username: ');os.environ['OQULA_TURN_PASSWORD']=getpass.getpass('TURN password: ')
print('Доступ к школьному сайту: имя oq ula без пробела (oqula), пароль '+code,flush=True)
server=subprocess.Popen([sys.executable,'mirror_server.py']);tunnel=None
try:
 time.sleep(1)
 if server.poll() is not None:sys.exit('Сервер не запустился')
 tunnel=subprocess.Popen([exe,'tunnel','--url','http://127.0.0.1:8080'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
 opened=False;public_url=None
 for line in tunnel.stdout:
  print(line.rstrip(),flush=True)
  match=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com',line)
  if match:public_url=match.group()
  if public_url and not opened and 'Registered tunnel connection' in line:
   opened=True;print('\nОТКРОЙТЕ ЭТУ ССЫЛКУ НА ОБОИХ УСТРОЙСТВАХ: '+public_url+'\nЛогин: oqula | Пароль: '+code+'\nНе закрывайте это окно.',flush=True);webbrowser.open(public_url)
except KeyboardInterrupt:pass
finally:
 if tunnel and tunnel.poll() is None:tunnel.terminate()
 if server.poll() is None:server.terminate()
