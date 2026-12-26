"""Rebuild the online layer from a verified v1.1 offline export and the existing public site.

Usage: python3 tools/build.py /path/to/code/web /path/to/export
The web source directory needs its npm lockfile dependencies. No deployment credentials needed.
"""
from pathlib import Path
import json,shutil,sys,subprocess,base64
tools=Path(__file__).resolve().parent
site=tools.parent
dist=site/'dist'
web=Path(sys.argv[1]).resolve()
release=Path(sys.argv[2]).resolve()
catalog=json.loads((release/'分析索引.json').read_text())
blob=(release/'卧推肌群分析.html').read_bytes()
def read(id):
    prefix=f'id="local-{id}">'.encode()
    pos=blob.index(prefix)+len(prefix)
    return blob[pos:blob.index(b'</script>',pos)]
def change(s,a,b):
    if a not in s:
        raise ValueError(a[:70])
    return s.replace(a,b)
def splice(s,start,end,replacement):
    a=s.index(start);b=s.index(end,a+1)
    return s[:a]+replacement+'\n'+s[b:]
assert json.loads(read('catalog'))==catalog
assert len(catalog['sets'])==10 and sum(len(m['reps']) for m in catalog['sets'].values())==68
base=dist/'muscle';base.mkdir(exist_ok=True)
# Preserve the original player and the source-data routes. The new arrays add
# fields to the same frames. Existing links keep their group and repetition IDs.
old=dist/'classic.html'
if not old.exists():
    previous=(dist/'index.html').read_text()
    assert 'assets/bench.js' in previous
    previous=change(previous,'<div class="tools">','<div class="tools"><a href="./" id="newView" style="font-size:14px;white-space:nowrap;font-weight:600;color:#006758">肌群分析</a>')
    previous=change(previous,'</body>','<script>document.getElementById("newView").onclick=function(){this.href="./"+location.hash}</script></body>')
    old.write_text(previous)
for k,m in catalog['sets'].items():
    assert k in [a+str(i) for i in range(1,6) for a in 'zc']
    model=release/'模型'/(m['name']+'_肌群.glb')
    assert model.read_bytes()==base64.b64decode(read(k+'-model'))
    hosted_clip=dist/'recordings'/(k+'.mp4')
    if hosted_clip.read_bytes()!=base64.b64decode(read(k+'-movie')):
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames,r_frame_rate','-of','json',hosted_clip]))
        assert len(info['streams'])==1 and int(info['streams'][0]['nb_frames'])==m['n'] and info['streams'][0]['r_frame_rate']=='30/1'
    motion=read(k+'-motion')
    new=json.loads(motion);original=json.loads((dist/'motion'/(k+'.json')).read_bytes())
    assert all(new[attr]==original[attr] for attr in ['pts','v1','v2','degrees','height','phase','tilt'])
    assert len(new['state'])==m['n']
    (dist/'motion'/(k+'.json')).write_bytes(motion)
    shutil.copyfile(model,base/(k+'.glb'))
    shutil.copyfile(release/'逐帧数据'/(m['name']+'_肌群.csv'),dist/'tables'/('muscle-'+k+'.csv'))
assert base64.b64decode(read('details'))==(release/'68次动作评分与建议.csv').read_bytes()
(dist/'tables/coaching.csv').write_bytes(base64.b64decode(read('details')))
shutil.copyfile(release/'卧推逐次复盘.pdf',dist/'review.pdf')
if not (dist/'recordings/highlights.mp4').is_file():
    shutil.copyfile(release/'十组肌群速览.mp4',dist/'recordings/highlights.mp4')

html=(web/'muscle.html').read_text()
html=change(html,'<title>','''<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="description" content="两人十组卧推实拍与三维模型同步回放。逐次查看肌群运动、技术评分和复测建议。">
<meta name="theme-color" content="#0b3f34">
<link rel="icon" href="assets/bench.svg">
<title>''')
html=change(html,'<style>/*STYLE*/</style>','<link rel="stylesheet" href="assets/muscle-v110.css">')
html=change(html,'<button id="export" class="square" title="下载模型与评分" aria-label="下载模型与评分"><i data-icon="Download"></i></button>','<button id="export" class="square" title="查看报告与下载" aria-label="查看报告与下载"><i data-icon="Download"></i><span>报告与下载</span></button>')
html=change(html,'<div class="scoreline">','<div class="scoreline" id="scoreline">')
html=change(html,'<p id="vidError" hidden>未能解码原片。仍可回放模型。</p>', '''<div id="filmLoading" hidden role="status">正在载入双机位画面…</div>
       <div id="vidError" hidden>本组实拍加载失败，可继续查看模型。<button id="retryFilm" class="soft">重新加载视频</button></div>''')
html=change(html,'<section class="record">','''<div class="library" aria-label="更多复盘资料">
 <a id="classicLink" href="classic.html"><i data-icon="Route"></i>杠铃轨迹与肘角</a>
 <a href="review.pdf" target="_blank" rel="noopener"><i data-icon="BookOpen"></i>逐次报告 · 40 页</a>
 <a href="recordings/highlights.mp4" target="_blank" rel="noopener"><i data-icon="Play"></i>49 秒速览</a>
 <a id="previousMethod" href="analysis.html" target="_blank" rel="noopener"><i data-icon="ClipboardList"></i>重建方法</a>
 <small>v1.1.0　·　10 组训练　68 次动作</small></div>
 <section class="record">''')
html=change(html,'<!--DATA-->','<script type="application/json" id="local-catalog">'+read('catalog').decode().replace('</','<\\/')+'</script>')
html=change(html,'<script>/*APP*/</script>','<script src="assets/muscle-v110.js"></script>')
html=html.replace('preload="auto"','preload="none"')
(dist/'index.html').write_text(html)
css=(web/'muscle.css').read_text()+'\n'+(tools/'online.css').read_text()
(dist/'assets/muscle-v110.css').write_text(css)
js=(web/'muscle_app.mjs').read_text()
js=change(js,"import {embedded,objectURL} from '../site/web/portable.mjs'","")
js=splice(js,"async function choose(k","function modal(title,body)",(tools/'online.js').read_text())
js=splice(js,"function download(id","function init(){",(tools/'library.js').read_text())
js=change(js,'  stage3d.resize()\n  paintClips(d,f)','  stage3d.resize()\n  demandFilm()\n  paintClips(d,f)')
js=change(js,'rep=r;bounds();insights();updateHash()','rep=r;bounds();insights();updateHash();linkSet()')
js=change(js,' metrics();changeScenario(0)'," $('retryFilm').onclick=demandFilm\n metrics();changeScenario(0)")
js=change(js,'if(C.sets[k])','if(Object.hasOwn(C.sets,k))')
js=js.replace("${glyph('ArrowUpRight')}","").replace("${glyph('ChevronRight')}","")
js=js.replace("aided?'部分分':'质量分'","aided?'部分参考':'质量分'")
js=js.replace("unavailable=true;$('vidError').hidden=false;t0=","movieReset();$('vidError').hidden=false;t0=")
bundle=dist/'assets/muscle-v110.js'
subprocess.run([web/'node_modules/.bin/esbuild','--loader=js','--sourcefile=online.mjs','--bundle','--minify',
    '--format=iife','--target=safari16,chrome110','--outfile='+str(bundle)],cwd=web,input=js,text=True,check=True)
print(sum(p.stat().st_size for p in dist.rglob('*') if p.is_file()),'static bytes')


# Keep the three activity tabs when the bench page alone is rebuilt.
from lifts import attach_nav
attach_nav()
