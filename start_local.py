import os, sys, getpass, webbrowser, threading
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
key=os.getenv('OPENAI_API_KEY','').strip() or getpass.getpass('New API key (Enter = without AI): ').strip()
if key and not key.startswith('sk-'):sys.exit('Invalid API key format')
os.environ.update(OPENAI_API_KEY=key,ENABLE_PORTRAIT='1' if key else '0',OQULA_BIND='127.0.0.1',PORT='8080',OQULA_ACCESS_CODE='')
threading.Timer(1,lambda:webbrowser.open('http://localhost:8080')).start()
import runpy
runpy.run_path('mirror_server.py',run_name='__main__')
