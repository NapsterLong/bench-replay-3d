from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import re,os
class Range(SimpleHTTPRequestHandler):
 def do_GET(self):
  file=self.translate_path(self.path); match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
  try:
   if not match or not os.path.isfile(file):return super().do_GET()
   size=os.stat(file).st_size; start=int(match[1]); end=min(size-1,int(match[2] or size-1))
   self.send_response(206); self.send_header('Content-Type',self.guess_type(file));self.send_header('Content-Length',str(end-start+1));self.send_header('Content-Range',f'bytes {start}-{end}/{size}');self.end_headers()
   with open(file,'rb') as f:
    f.seek(start)
    while f.tell()<=end:
     data=f.read(min(512*1024,end+1-f.tell()))
     if not data:break
     self.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError):pass
 def end_headers(self):
  self.send_header('Accept-Ranges','bytes');self.send_header('Cache-Control','no-store')
  super().end_headers()
os.chdir(os.path.dirname(os.path.abspath(__file__)))
print('请打开 http://127.0.0.1:8765/打开回放.html ，按 Ctrl+C 退出。')
ThreadingHTTPServer(('127.0.0.1',8765),Range).serve_forever()
