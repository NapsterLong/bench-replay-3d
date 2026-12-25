from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import re, csv, json, base64, zipfile
class Links(HTMLParser):
 def __init__(self,f):
  super().__init__();self.f=f;self.links=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  for attribute in ['src','href']:
   if attribute not in a:continue
   s=urlsplit(a[attribute])
   if s.netloc or s.scheme:raise ValueError(('remote',self.f,s))
   if s.path:
    assert (self.f.parent/unquote(s.path)).exists(),(self.f,s.path)
    self.links+=1
for f in Path('交付').rglob('*.html'):
 l=Links(f);l.feed(f.read_text());l.close();print(f,'local OK',l.links)
for f in Path('交付').rglob('*.csv'):
 rows=list(csv.reader(f.open(encoding='utf-8-sig')))
 assert all(len(v)==len(rows[0]) for v in rows),f
assert sum(1 for _ in Path('交付/模型').glob('*.glb'))==10
assert sum(1 for _ in Path('交付/三视图').glob('*.mp4'))==10
assert sum(1 for _ in Path('交付/资源').glob('*.mp4'))==10
for f in Path('交付').rglob('*'):
 if f.is_file():assert f.stat().st_size>0
print('All local dependencies, tables and video/model counts passed')
