"""Attach the verified, public site extension. The original replay and report remain intact."""
from pathlib import Path
import shutil,sys,re,json,gzip
site=Path(__file__).resolve().parents[1]
dist=site/'dist'
def hosted_replay(html):
    """Keep the first paint, selected button and JS player in the same mode."""
    html=html.replace('id="stagewrap" data-mode="model"','id="stagewrap" data-mode="compare"')
    html=html.replace('data-mode="model" aria-pressed="true"','data-mode="model" aria-pressed="false"')
    html=html.replace('data-mode="compare" aria-pressed="false"','data-mode="compare" aria-pressed="true"')
    html=html.replace('id="compareBones">','id="compareBones" checked autocomplete="off">')
    for bundle in ['assets/muscle-v110.js','lower/lifts.js']:
        html=html.replace(f'src="{bundle}"',f'src="{bundle}?view=compare"')
    return html

def attach_nav():
    bench=(dist/'index.html').read_text()
    if not (dist/'squat.html').exists():return
    source=(dist/'squat.html').read_text()
    navbar=source[source.index('<div class="liftsbar">'):source.index('<header class="mast">')].strip()
    navbar=navbar.replace(' aria-current="page"','').replace('<a href="./">','<a href="./" aria-current="page">')
    if '<div class="liftsbar">' in bench:
        start=bench.index('<div class="liftsbar">')
        bench=bench[:start]+bench[bench.index('<header class="mast">',start):]
    bench=bench.replace('<header class="mast">',navbar+'\n<header class="mast">',1)
    if 'href="lower/nav.css"' not in bench:
        bench=bench.replace('</head>','<link rel="stylesheet" href="lower/nav.css">\n</head>')
    bench=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="三维复盘卧推、深蹲和罗马尼亚硬拉的 25 组训练，逐次对照 185 次动作、双机位录像与肌群示意。">',bench)
    bench=bench.replace('卧推复盘 · 肌群与动作','力量训练复盘 · 卧推、深蹲与罗马尼亚硬拉')
    bench=bench.replace('v1.1.0　·　10 组训练　68 次动作','卧推　·　10 组训练　68 次动作')
    (dist/'index.html').write_text(hosted_replay(bench))
def add(folder):
    assert (folder/'lower/d-report.pdf').exists() and (folder/'lower/s-report.pdf').exists()
    for kind in ['deadlift','squat']:
        p=folder/(kind+'.html')
        (dist/p.name).write_text(hosted_replay(p.read_text()))
    shutil.copytree(folder/'lower',dist/'lower',dirs_exist_ok=True)
    # Remove only redundant uncompressed copies in this deploy tree after exact round-trip.
    for sub in ['tables','motion','models']:
        for packed in (dist/'lower'/sub).glob('*.bin'):
            decoded=gzip.decompress(packed.read_bytes())
            original=packed.with_suffix('')
            if original.is_file():
                if original.read_bytes()!=decoded:raise ValueError(f'Unexpected asset {original}')
                original.unlink()
    attach_nav()
def verify():
    assets=list(p for p in dist.rglob('*') if p.is_file())
    assert all(not f.is_symlink() and f.stat().st_size<25*1024**2 for f in assets)
    for page in ['index.html','deadlift.html','squat.html']:
        html=(dist/page).read_text()
        assert html.count('id="stagewrap" data-mode="compare"')==1
        assert html.count('id="compareBones" checked autocomplete="off"')==1
        assert re.findall(r'<button data-mode="([^"]+)" aria-pressed="true"',html)==['compare']
    for page,n,sets in [('deadlift',81,10),('squat',36,5)]:
        html=(dist/(page+'.html')).read_text()
        meta=json.loads(html.split('id="local-catalog">')[1].split('</script>')[0])
        assert len(meta['sets'])==sets and meta['total']==n
        for m in meta['sets'].values():
            assert 'bodyHeight' not in m
            for sub,suffix in [('models','.glb'),('motion','.json'),('films','.mp4'),('movies','.mp4'),('tables','.csv')]:
                file=dist/'lower'/sub/(m['uid']+suffix+('.bin' if sub in ('tables','motion','models') else ''))
                assert file.exists() and file.stat().st_size>100
    for f in dist.rglob('*.html'):
        for link in re.findall(r'(?:src|href)="([^"{}]+)"',f.read_text()):
            name=link.split('#')[0].split('?')[0]
            if not name or ':' in name or '<' in name:continue
            target=(f.parent/name).resolve()
            assert target.exists() and target.is_relative_to(dist.resolve()),(f,link)
    assert sum(p.stat().st_size for p in assets)<255*1024**2
    print(len(assets),'public files',sum(x.stat().st_size for x in assets),'bytes')
if __name__=='__main__':
    if len(sys.argv)>1:add(Path(sys.argv[1]).resolve())
    verify()
