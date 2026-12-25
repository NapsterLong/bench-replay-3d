"""Local, deterministic frame renderer. Needs Playwright, Chrome and FFmpeg."""
import base64
import json
import os
from pathlib import Path
from subprocess import run, Popen, PIPE, check_output
from tempfile import TemporaryDirectory
from time import monotonic

from bench_config import CODE, DELIVERED, WORK

ROOT=WORK/'肌群分析'
VIEWER=ROOT/'卧推肌群分析.html'
WEB=CODE/'web'
CLIPS=ROOT/'视频'


def verify(clip, frames):
    stream=json.loads(check_output([
        'ffprobe','-v','error','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_frames',
        '-of','json',clip]))['streams']
    assert len(stream)==1 and stream[0]['codec_name']=='h264'
    v=stream[0]
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1600,900,'30/1',frames)


def setup(browser,tmp):
    page=browser.new_page(viewport={'width':1100,'height':800})
    page.set_default_timeout(40000)
    js=tmp/'video.js'
    run([WEB/'node_modules/.bin/esbuild',WEB/'muscle_video.mjs','--bundle','--minify',
         '--format=iife','--target=chrome110','--outfile='+str(js)],check=True)
    page.add_script_tag(path=js)
    return page


def mount(page,key,catalog,app):
    meta=catalog['sets'][key]
    def part(name):
        tag=f'<script type="application/octet-stream" id="local-{key}-{name}">'.encode()
        start=app.index(tag)+len(tag)
        return app[start:app.index(b'</script>',start)]
    pkg=dict(index=dict(name=catalog['people'][key[0]]['name'],rules=catalog['rules'],muscles=catalog['muscles']),
             info=meta,dat=json.loads(part('motion')),model64=part('model').decode('ascii'))
    return page.evaluate('x=>window.renderSet(x)',pkg)


def video(page,key,meta,tmp,lo=0,hi=None):
    hi=hi or meta['n']
    ref=DELIVERED/'交付'/'资源'/(key+'.mp4')
    target=tmp/(key+'.mp4')
    filters=f'[1:v]trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS,scale=576:384:flags=lanczos[cam];[0:v]format=yuv420p[base];[base][cam]overlay=1004:154:shortest=1,format=yuv420p'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-filter_complex_threads','2',
         '-threads','2','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','pipe:0',
         '-threads','2','-i',ref,'-filter_complex',filters,'-an','-threads','3',
         '-c:v','libx264','-crf','18','-preset','fast','-movflags','+faststart',target]
    t=monotonic()
    with Popen(cmd,stdin=PIPE) as enc:
        try:
            for start in range(lo,hi,8):
                images=page.evaluate('x=>window.renderBatch(x)',[start,min(hi,start+8)])
                for jpeg in images:
                    enc.stdin.write(base64.b64decode(jpeg))
                if (start-lo+8)%400==0:
                    print(key,start-lo+8,'/',hi-lo,round(monotonic()-t,1),'s',flush=True)
        finally:
            enc.stdin.close()
    if enc.returncode:raise RuntimeError('FFmpeg 渲染失败')
    verify(target,hi-lo)
    print(key,hi-lo,'帧',round(monotonic()-t,2),'s',flush=True)
    return target


def preview(catalog):
    """One complete, cycle without an assistance flag per set, alternating typical and review examples."""
    inputs=[]
    segments=[]
    clips=[]
    total=0
    for i,(key,meta) in enumerate(catalog['sets'].items()):
        cases=[r for r in meta['reps'] if not r['aided']]
        # Include one clearly marked example when available; a stable one otherwise.
        choices=[r for r in cases if r['events']]
        if choices and i in (0,1,4,7,8):
            chosen=min(choices,key=lambda r:r['score'])
        else:
            chosen=max(cases,key=lambda r:r['score'])
        l,r=chosen['lo'],chosen['hi']
        inputs.extend(['-threads','1','-i',CLIPS/(meta['name']+'_肌群复盘.mp4')])
        segments.append(f'[{i}:v]trim=start_frame={l}:end_frame={r+1},setpts=PTS-STARTPTS[v{i}]')
        clips.append(f'[v{i}]')
        total+=r+1-l
    segments.append(''.join(clips)+f'concat=n={len(clips)}:v=1:a=0[out]')
    with TemporaryDirectory(dir=ROOT) as path:
        target=Path(path)/'overview.mp4'
        run(['ffmpeg','-v','error','-filter_complex_threads','2',*inputs,'-filter_complex',';'.join(segments),
             '-map','[out]','-an','-threads','4','-c:v','libx264','-preset','fast','-crf','18',
             '-movflags','+faststart',target],check=True)
        verify(target,total)
        os.replace(target,ROOT/'十组肌群速览.mp4')
    print('速览',total,'帧')


def main(keys=()):
    from playwright.sync_api import sync_playwright
    CLIPS.mkdir(exist_ok=True)
    catalog=json.loads((ROOT/'分析索引.json').read_text())
    app=VIEWER.read_bytes()
    with TemporaryDirectory(dir=CLIPS) as tmp,sync_playwright() as playwright:
        browser=playwright.chromium.launch(channel='chrome',headless=True,
            args=['--enable-unsafe-swiftshader','--disable-background-networking'])
        page=setup(browser,Path(tmp))
        for key in keys or catalog['sets']:
            meta=catalog['sets'][key]
            mount(page,key,catalog,app)
            source=video(page,key,meta,Path(tmp))
            os.replace(source,CLIPS/(meta['name']+'_肌群复盘.mp4'))
        browser.close()
    if not keys:
        preview(catalog)


if __name__=='__main__':
    import sys
    main(sys.argv[1:])
