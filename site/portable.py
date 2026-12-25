from bench_config import CODE, WORK, fill_template
from pathlib import Path
import json,subprocess,base64,re
D=WORK/'网页/站点'
src=CODE/'site/web'
h=(D/'index.html').read_text()
h=h.replace('href="assets/bench.svg"','href="data:image/svg+xml;base64,'+base64.b64encode((D/'assets/bench.svg').read_bytes()).decode()+'"')
h=h.replace('<link rel="stylesheet" href="assets/bench.css">','<style>'+(D/'assets/bench.css').read_text()+"""
#help{color:#232b2b;background:#faf9f8;border:1px solid #b6c7c5;border-radius:15px;max-width:min(92vw,570px);line-height:1.65;padding:24px}
#help::backdrop{background:#10242470}#closehelp{min-height:44px;background:#057a73;color:#fff;border-radius:8px;padding:3px 18px}
</style>""")
h=h.replace('href="analysis.html" target="_blank"','href="#about"').replace('href="models/z1.glb"','href="#"').replace('href="tables/z1.csv"','href="#"')
app=(src/'app.mjs').read_text()
app="import {embedded,objectURL,updateLinks} from './portable.mjs'\n"+app
start=app.index('async function load(url')
end=app.index('async function choose(',start)
app=app[:start]+"""async function load(url,signal,kind){
 if(kind==='model'){
  const res=await fetch(url,{signal})
  return stage.parse(await res.arrayBuffer())
 }
 return JSON.parse(document.getElementById('local-'+key+'-motion').textContent)
}
"""+app[end:]
app=app.replace("const model='models/'+id+'.glb'","const model=updateLinks(id)").replace("$('csv').href='tables/'+key+'.csv';","").replace("$('report').href='analysis.html#'+id","")
app=app.replace("video.src=src;video.load()","currentBlob=objectURL(key+'-movie','video/mp4');video.src=currentBlob;video.load()")
app=app.replace("if(!ready||e.altKey","if($('help').open||!ready||e.altKey")
app+="""\n$('report').onclick=e=>{e.preventDefault();pause();$('help').showModal()}
$('closehelp').onclick=()=>$('help').close()
"""
bundle=WORK/'网页/portable.js'
subprocess.run([str(CODE/'web/node_modules/.bin/esbuild'),'--loader=js','--sourcefile=offline.mjs','--minify','--format=iife','--target=safari16,chrome110','--bundle','--outfile='+str(bundle)],input=app,text=True,cwd=src,check=True)
mainjs=bundle.read_text().replace('</script','<\\/script')
parts=[fill_template(CODE/'site/help.html')]
catalog=(D/'assets/sets.js').read_text()
for k in json.loads(catalog.partition('=')[2][:-1]):
 for ty,nm in [('model','models/'+k+'.glb'),('table','tables/'+k+'.csv'),('movie','recordings/'+k+'.mp4'),('motion','motion/'+k+'.json')]:
  p=D/nm
  data=p.read_text() if ty=='motion' else base64.b64encode(p.read_bytes()).decode()
  parts.append('<script type="application/octet-stream" id="local-'+k+'-'+ty+'">'+data+'</script>')
parts.append('<script>'+catalog+mainjs+'</script>')
parts.append('<!--'+(D/'assets/licenses.txt').read_text().replace('--','—')+'-->')
h=h.replace('<script src="assets/sets.js"></script>\n<script src="assets/bench.js"></script>','\n'.join(parts))
assert '<script src=' not in h
out=WORK/'卧推三维回放_含双机位.html'
out.write_text(h)
print('bytes',out.stat().st_size)
