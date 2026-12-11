from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import os, threading, webbrowser
os.chdir(Path(__file__).resolve().parent)
for port in range(8765, 8786):
 try:
  server=ThreadingHTTPServer(('127.0.0.1',port),SimpleHTTPRequestHandler)
  break
 except OSError: continue
else: raise RuntimeError('Нет свободного порта 8765–8785')
url=f'http://127.0.0.1:{port}/OPEN_BOOK.html'
print('Книга открывается:',url,'\nОставьте это окно открытым. Для выхода нажмите Ctrl+C.')
threading.Timer(.5,lambda:webbrowser.open(url)).start()
try: server.serve_forever()
except KeyboardInterrupt: pass
finally: server.server_close()
