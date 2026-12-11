import os, sys, getpass, subprocess, webbrowser, threading, socket
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
with socket.socket() as s:
 if s.connect_ex(('127.0.0.1',8080))==0:
  print('Port 8080 is already in use. Stop the old server with Ctrl+C and restart.')
  sys.exit(1)
key=getpass.getpass('Paste NEW OpenAI API key (hidden), then Enter: ').strip()
if not key.startswith('sk-'):
 print('Invalid key format. Restart and paste a new key.')
 sys.exit(1)
os.environ['OPENAI_API_KEY']=key
os.environ['ENABLE_PORTRAIT']='1'
os.environ['PORT']='8080'
threading.Timer(2,lambda:webbrowser.open('http://localhost:8080')).start()
subprocess.run([sys.executable,'mirror_server.py'])
