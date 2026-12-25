"""Reproducible, local-only packaging of the ten annotated three-dimensional recordings."""
import base64
import csv
import json
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from bench_config import CODE, DATA, DELIVERED, WORK, value
from muscle_metrics import evaluate, RULES, VARIANTS, LABELS, SIDES
from muscle_review import review, profile

ROOT = WORK / '肌群分析'
CACHE = DELIVERED / 'cache'
WEB = CODE / 'web'
DETAILS = '68次动作评分与建议.csv'
INDEX = '卧推肌群分析.html'


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def dump(obj):
    return json.dumps(obj, allow_nan=False, ensure_ascii=False, separators=(',',':'))


def csvfile(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as out:
        csv.writer(out).writerows(rows)


def refit(k):
    # Child processes only read the original data via a scratch copy.
    from consistency import consistency
    runs, diagnostics = consistency(k, return_poses=True)
    with np.load('cache/sensitivity'+k+'.npz') as known:
        for key, a in zip(('time_mm','angle','arm'),diagnostics):
            if not np.allclose(known[key],a,atol=.005,rtol=.0001):
                raise ValueError(f'{k}: {key} 未能复现原始扰动实验。')
    np.savez(k+'.npz',bar=np.array([s for s,x in runs]),joint=np.array([x for s,x in runs]))
    print(k, '四次重算已核对', flush=True)


def recompute(temp, keys):
    (temp/'cache').mkdir()
    for p in CACHE.iterdir():
        if p.suffix in ('.json','.npz'):
            shutil.copyfile(p, temp/'cache'/p.name)
    previous = Path.cwd()
    try:
        os.chdir(temp)
        with ProcessPoolExecutor(int(os.environ.get('WORKERS','3'))) as pool:
            list(pool.map(refit, keys))
    finally:
        os.chdir(previous)


def score_record(k, meta, temp):
    orig = np.load(CACHE/f'release{k}.npz')
    tests = np.load(temp/(k+'.npz'))
    bar = np.stack([orig['s'],*tests['bar']])
    poses = np.stack([orig['X'][:,[0,1,2,3,12,13]],*tests['joint']])
    clips = np.load(CACHE/f'clips{k}.npz')
    reps, kin = evaluate(meta,bar,poses,clips['pts'])
    raw = (DELIVERED/'交付/资源'/f'{k}-data.js').read_text(encoding='utf-8')
    data = json.loads(raw.partition(',')[2][:-2])
    if not np.allclose(data['degrees'],kin['extension'],atol=.006):
        raise ValueError(f'{k} 关节与原始三维帧不匹配。')
    data['reps'] = reps
    data.update({name:arr.round(3).tolist() if arr.dtype.kind=='f' else arr.tolist()
                 for name,arr in kin.items() if name not in ('tilt','extension')})
    data['original'] = clips['pts'].round(4).tolist()
    return data


def frame_csv(name, d):
    header=['帧号','模型秒','机位1秒','机位2秒','重复','阶段','杠心高度_cm','杠身倾角_度','画面受限','倾角受限']
    header += [s+x+'_度' for x in ('前臂偏角','上臂内收投影','肘夹角') for s in SIDES]
    header += [s+x+'关联提示' for x in LABELS for s in SIDES]
    header += [s+x+'外力矩绝对值_Nm每kg' for x in ('肩纵轴','肩横轴','肘屈伸轴') for s in SIDES]
    header += ['提示依据']
    rows=[header]
    for f, n in enumerate(d['phase']):
        phase = '出杠或回架'
        if n>0:
            bottom=d['reps'][n-1]['b']
            phase='下放' if f<bottom else '最低' if f==bottom else '推起'
        rows.append([f,round(f/30,4),*d['original'][f],n,phase,d['height'][f],d['tilt'][f],
                     int(d['blocked'][f]),int(d['badTilt'][f]),*d['fore'][f],*d['adduct'][f],*d['degrees'][f],
                     *(('灰·不判','绿·符合','红·复核')[i] for row in d['state'][f] for i in row),
                     *(m if m>=0 else '' for pair in d['moments'][0][f] for m in pair),
                     '、'.join(rule.label for j,rule in enumerate(RULES) if d['flags'][f]&(1<<j))])
    csvfile(ROOT/'逐帧数据'/(name+'_肌群.csv'),rows)


def make_catalog(temp):
    meta=read(CACHE/'index.json')
    names=value('lib','names')
    records={k:score_record(k,m,temp) for k,m in meta.items()}
    people={}
    for code, name in zip('zc',names):
        cases=[(k,r) for k,item in records.items() if k[0]==code for r in item['reps']]
        for _,r in cases:
            review(r,cases)
        people[code]={'name':name, **profile(cases)}
    summary=[['姓名','组号','次数','质量参考分','扰动最低分','扰动最高分','有效权重','复核状态',
              '下放秒','推起秒','下放行程_cm','起始高点与组中位差_cm','最低点高度与组中位差_cm','前后差_向头为正_cm','左前臂偏角_度','右前臂偏角_度',
              '左内收投影变化_度','右内收投影变化_度','左伸肘变化_度','右伸肘变化_度',
              '视角1最低秒','视角2最低秒','复核模型秒','红色提示','目标动作','优点','改进点','动作中调整',
              '其他解释','跨组观察','长期方向','节奏','数据限制',
              *[r.label+'得分上限'+str(r.weight) for r in RULES], *VARIANTS[1:]]]
    for k,d in records.items():
        m=meta[k]
        m['reps']=d['reps']
        frame_csv(m['name'],d)
        d.pop('reps')
        # Pack intensities, signals, angles and synchronized source video overlays per set.
        (temp/(k+'.json')).write_text(dump(d))
        m['avg']=round(float(np.mean([r['score'] for r in m['reps'] if not r['aided']])),1)
        for r in m['reps']:
            summary.append([people[k[0]]['name'],int(k[1]),r['num'],r['score'],*r['band'],r['weight'],r['status'],
                            r['down'],r['up'],r['span'],r['startDelta'],r['lowDelta'],r['land'],*r['stack'],*r['ad'],*r['ext'],*r['times'],
                            round(r['seek']/30,3),'、'.join(q['label'] for q in r['quality'] if q['alert']),
                            r['target'],' '.join(r['good']),r['check'],r['cue'],r['cause'],r['recurrence'],r['long'],
                            r['tempo'],' / '.join(r['warn']),
                            *(round(q['frac']*rule.weight,2) if q['eligible'] else ''
                              for q,rule in zip(r['quality'], RULES)), *r['variants'][1:]])
    if len(summary)!=69 or sum(m['n'] for m in meta.values())!=10736 or len(meta)!=10:
        raise ValueError('此流程需要完整的本批十组数据。')
    csvfile(ROOT/DETAILS,summary)
    catalog=dict(sets=meta, people=people, rules=[asdict(r) for r in RULES], variants=VARIANTS, muscles=LABELS)
    (temp/'catalog.json').write_text(dump(catalog))
    (ROOT/'分析索引.json').write_text(dump(catalog))
    print('完成 68 次评价和 10,736 帧肌群关联表。',flush=True)
    return catalog


def meshes(temp):
    subprocess.run(['node',WEB/'muscle_model.mjs',temp,DELIVERED,ROOT], check=True)
    result=read(temp/'glb-checks.json')
    if len(result)!=10 or any(x['errors'] or x['warnings'] for x in result.values()):
        raise RuntimeError('部分 GLB 未通过结构校验。')


def package(temp):
    catalog=read(temp/'catalog.json')
    bundler=WEB/'node_modules/.bin/esbuild'
    subprocess.run([bundler,WEB/'muscle_app.mjs','--bundle','--minify','--format=iife',
                    '--target=safari16,chrome110','--outfile='+str(temp/'review.js')],check=True)
    shell=(WEB/'muscle.html').read_text()
    styles=(WEB/'muscle.css').read_text()
    script=(temp/'review.js').read_text().replace('</script','<\\/script')
    licenses='\n\n'.join((WEB/'node_modules'/lib/'LICENSE').read_text() for lib in ('three','lucide'))
    page=shell.replace('/*STYLE*/',styles).replace('/*APP*/',script)
    start,end=page.split('<!--DATA-->')
    dst=ROOT/INDEX
    with (temp/'built.html').open('w',encoding='utf-8') as out:
        out.write(start)
        def embed(id_,data):
            out.write('<script type="application/octet-stream" id="local-'+id_+'">')
            out.write(data.replace('</script','<\\/script') if isinstance(data,str) else base64.b64encode(data).decode('ascii'))
            out.write('</script>\n')
        embed('catalog',dump(catalog))
        embed('details',(ROOT/DETAILS).read_bytes())
        for k,m in catalog['sets'].items():
            embed(k+'-motion',(temp/(k+'.json')).read_text())
            embed(k+'-model',(ROOT/'模型'/(m['name']+'_肌群.glb')).read_bytes())
            embed(k+'-movie',(DATA/'网页视频'/(k+'.mp4')).read_bytes())
        out.write('<!--'+licenses.replace('--','—')+'-->\n')
        out.write(end)
    shutil.move(temp/'built.html',dst)
    print('本地回放',dst,dst.stat().st_size,flush=True)


def main():
    ROOT.mkdir(exist_ok=True,parents=True)
    for f in ('模型','逐帧数据'):
        (ROOT/f).mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT) as inner:
        temp=Path(inner)
        recompute(temp,read(CACHE/'index.json'))
        make_catalog(temp)
        meshes(temp)
        package(temp)


if __name__=='__main__':
    main()
