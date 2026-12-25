"""Optional printable companion. Generate locally with Python Playwright and Chrome."""
from base64 import b64decode, b64encode
from html import escape
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bench_config import CODE, WORK

ROOT=WORK/'肌群分析'
VIEWER=ROOT/'卧推肌群分析.html'
OUTPUT=ROOT/'卧推逐次复盘'
CSS=CODE/'web/muscle_print.css'


def grab(browser, catalog, folder):
    page=browser.new_page(viewport=dict(width=1280,height=832))
    page.set_default_timeout(30000)
    page.goto(VIEWER.as_uri(),wait_until='domcontentloaded',timeout=60000)
    page.locator('#busy').wait_for(state='hidden')
    page.add_style_tag(content="""
    .mast,.strip,.note,.record,aside,.readouts,.transport,.vtoolbar,.vfoot{display:none!important}
    #leaders{opacity:0!important}
    #viewport,#player,#render{width:854px!important;height:480px!important;border:0!important;border-radius:0!important}
    main,.layout,#player{padding:0!important;margin:0!important;display:block!important}""")
    for key,meta in catalog['sets'].items():
        for rep in meta['reps']:
            frame=illustration(rep)
            name=key+'_'+str(rep['num'])
            page.evaluate('(x)=>location.hash=x',key+'-'+str(rep['num']))
            page.wait_for_function("""([name,num])=>document.title.startsWith(name+" ·")&&
                document.getElementById('busy').hidden&&
                document.querySelector('[data-num][aria-pressed=true]').dataset.num==num""",
                arg=[meta['name'],rep['num']])
            page.locator('#seek').evaluate(
                "(el,t)=>{el.value=t;el.dispatchEvent(new Event('input',{bubbles:true}))}", frame)
            page.wait_for_function("""f=>{const vid=document.querySelector('#video')
                return vid.readyState>=2&&!vid.seeking&&Math.abs(vid.currentTime*30-f)<.3}""",arg=frame)
            assert page.locator('#score').inner_text()==str(rep['score'])
            assert not page.locator('#nogl').is_visible()
            v=page.locator('#video').evaluate("""el=>{
                const c=document.createElement('canvas')
                c.width=el.videoWidth;c.height=el.videoHeight
                c.getContext('2d').drawImage(el,0,0)
                return c.toDataURL('image/jpeg',.87).split(',')[1]
            }""")
            (folder/(name+'v.jpg')).write_bytes(b64decode(v))
            page.locator('#render').screenshot(path=folder/(name+'a.jpg'),type='jpeg',quality=94)
            assert (folder/(name+'a.jpg')).stat().st_size>10000
        print(key,'模型与实拍配对完成',flush=True)
    page.close()


def illustration(rep):
    return rep['seek'] if rep['events'] else rep['b']


def header(heading, side):
    return (f'<header><span class="dot"></span><b>{heading}</b>'
            f'<span class="end">{side}</span></header>')


def image(folder, key):
    url=b64encode((folder/(key+'.jpg')).read_bytes()).decode()
    return '<img alt="卧推复核帧" src="data:image/jpeg;base64,'+url+'">'


def index_page(catalog,folder):
    people=catalog['people']
    quick=''.join(f'''<a href="#{k}"><b>{escape(person['name'])}</b>
          <span>{person['n']} 次记录　{person['count']} 次计入均分</span>
          <strong>{person['mean']:.1f} <small>分</small></strong></a>''' for k,person in people.items())
    records=[(k,r) for k,m in catalog['sets'].items() for r in m['reps']]
    n=sum(bool(r['events']) for _,r in records)
    limited=sum(r['aided'] for _,r in records)
    k,r=next((k,r) for k,r in records if r['events'] and not r['warn'] and r['focus']=='stack')
    title=escape(people[k[0]]['name'])+f"　第 {k[1]} 组 · 第 {r['num']} 次"
    return header('卧推复盘','双机位三维重建　/　阅读指南')+f'''
    <div class="intro"><small>10 组训练　 68 次动作　 10,736 帧</small>
    <h1>卧推时，肩和肘怎样配合？</h1>
    <p>先看上臂是否向内靠拢、肘是否伸展，再看杠铃落点和左右移动。技术分用于选择值得回看的动作，不用于比较两个人的力量。</p></div>
    <div class="hero">{image(folder,k+'_'+str(r['num'])+'a')}</div>
    <div class="caption"><b>{title}</b><span>示例　{r['headline']}</span></div>
    <div class="key"><span>● 绿　动作符合预期</span><span>● 红　相关动作需复核</span><span>● 灰　信息不足或不计分</span></div>
    <div class="pick">{quick}</div>
    <h3>怎样用这份报告</h3>
    <p>点击上方姓名进入个人总览，再点击每次分数跳到详情。每次优先展示复核帧，没有稳定红色提示时展示最低点。可在同目录的离线回放中旋转模型、逐帧对照实拍。</p>
    <p>有 {n} 次触发至少一项红色提示，{limited} 次涉及保护待核。红色定位到相关动作，不证明某块肌肉发力错误。肌群的形态变化为示意，无法从这些视频直接测得肌电或肌肉出力。</p>
    <a class="method" href="#rules">查看评分依据、适用范围与参考资料　↗</a>'''


def profile_page(catalog,k):
    person=catalog['people'][k]
    name=escape(person['name'])
    rows=''
    for code,m in catalog['sets'].items():
        if code[0]!=k:
            continue
        scorecards=''.join(f'''<a class="score {'signal' if r['events'] else ''}" href="#{code}-{r['num']}">
            <small>{r['num']} 次</small><b>{r['score']}{'*' if r['aided'] else ''}</b></a>''' for r in m['reps'])
        rows+=f'<div class="scores"><b>第 {code[1]} 组</b>{scorecards}<b class="end">{m["avg"]:.1f}</b></div>'
    issues=''
    for flag in person['alerts'][:2]:
        issues+=f'''<div class="finding"><h3>{flag['label']}　{flag['n']} / {flag['total']} 次，涉及 {flag['groups']} 组</h3>
         <p>{flag['direction']}{flag['explain']}</p><p>{flag['plan']}</p></div>'''
    return header('个人总览　/　'+name,'组内回看')+f'''
    <div class="intro compact"><small>训练记录　{person['n']} 次　 /　计入均分　{person['count']} 次</small>
    <h1>{name}　<span>{person['mean']:.1f} 分</span></h1></div>
    <div class="sheading"><b>各次动作分</b><span>浅红底表示有复核提示，* 表示保护待核</span><b class="end">组均</b></div>
    {rows}<h2>下次先观察什么　<a class="goPlan" href="#{k}plan">查看三周复测计划 ↗</a></h2>
    {issues}
    <div class="finding"><h3>组末速度变化</h3>
    <p>{person['comparable']} 组的末次可比较，其中 {person['slower']} 组推起耗时比前半组中位数增加至少 25%。这里的速度只作对比，不扣分，也不能确定是疲劳造成。</p></div>
    <div class="practice"><b>下一轮怎么验证</b>
    <p>在接下来两到三次训练中，固定机位和握距，用能控制的轻负荷复拍，再与平时同一负荷、同一目标的动作比较。每次只改一个条件。若始终同侧受限，带上录像请专业人员评估。</p></div>'''


def plan_page(catalog,code):
    p=catalog['people'][code]
    rows=''
    for row in p['comparison']:
        tempo='待核' if row['change'] is None else f"{row['change']:+d}%"
        rows+=f"""<tr><td>第 {row['group']} 组</td><td>{row['left']:.1f}° / {row['right']:.1f}°</td>
          <td>{row['drift']:.1f} cm</td><td>{row['start']:+.1f} cm</td><td>{row['low']:+.1f} cm</td><td>{tempo}</td></tr>"""
    notes=''.join('<p>'+escape(msg)+'</p>' for msg in p['observations'])
    steps=''.join(f'<div class="finding"><h3>{heading}</h3><p>{advice}</p></div>' for heading,advice in p['steps'])
    ref=header('复测计划　/　'+escape(p['name']), '组间比较　 ·　 下一阶段')
    return ref+f"""<div class="methodcopy testing">
    <h2>哪些变化需要再验证？</h2>{notes}
    <table><thead><tr><th>组别</th><th>底部偏角 · 左 / 右</th><th>横移</th><th>首次起点差</th><th>首次低点差</th><th>末次用时变化</th></tr></thead>{rows}</table>
    <p class="caption">偏角与横移取有效次数的中位数。首次起点、最低点与各自的组内中位高度相比，负值表示偏低。末次推起用时与前半组中位数比较，保护待核不作独立末次比较。</p>
    <h2>接下来的三周</h2>{steps}
    <div class="practice"><b>如何判断是否需要进一步评估</b>
    <p>录像无法确诊长期体态或功能问题。以上为复测建议，周数可根据训练频率调整。不要为了改变颜色勉强扩大活动范围。出现疼痛、麻木、明显无力或持续活动受限时，先暂停并寻求专业评估。</p></div>
    </div>"""


def rep_section(catalog,folder,k,r):
    tag=k+'_'+str(r['num'])
    f=illustration(r)
    status=r['outlook']
    rule=next(q for q in r['quality'] if q['key']==r['focus'])
    key='　'.join(x['label'] for x in r['quality'] if x['alert']) or '未触发稳定红色提示'
    details=' · '.join([f"下放 {r['down']:.2f} s",f"推起 {r['up']:.2f} s",f"行程 {r['span']:.1f} cm"])
    scoreTag='分 · 部分参考' if r['aided'] else '分'
    short=r['check']
    if r['warn'] and not r['aided']:
        short=rule['evidence']+'局部画面受限，详见回放。'
    lines=[('可见表现' if r['aided'] else '保持',r['good'][0]),(status,short),('当下调整',r['cue']),('持续练习',r['long'])]
    text=''.join(f'<div class="copy"><b>{a}</b><span>{escape(b)}</span></div>' for a,b in lines)
    tone='hot' if r['events'] else ''
    return f'''<section id="{k}-{r['num']}" class="rep {tone}">
     <div class="rtitle"><b>第 {r['num']} 次</b><strong>{r['score']} <small>{scoreTag}</small></strong>
     <span>重算 {r['band'][0]}–{r['band'][1]} 分</span><span class="end">{details}</span></div>
     <div class="pics">{image(folder,tag+'a')}{image(folder,tag+'v')}</div>
     <div class="caption"><b>模型 {f/30:.2f} 秒　{key}</b><span>最低点原片时间　{r['times'][0]:.2f} s　/　{r['times'][1]:.2f} s</span></div>
     {text}</section>'''


def methods(catalog):
    h=header('评分与边界','复核方法　/　研究依据')
    rules=''.join(f"""<tr><th>{r['label']}<br>{r['weight']} 分</th><td>{r['explanation']}</td>
          <td>{r['good']}{r['unit']}</td><td>{r['signal']}{r['unit']}</td><td>{r['poor']}{r['unit']}</td></tr>""" for r in catalog['rules'])
    links=(CODE/'web/muscle.html').read_text().split('<template id="methods">')[1].split('</template>')[0]
    links=links.split('<ul>')[-1].split('</ul>')[0]
    return h+f'''<div class="methodcopy"><h2>这是一份动作复盘，不能代替肌电测试</h2>
    <p>平板卧推涉及胸大肌、三角肌前束和肱三头肌。视频能核对上臂内收、伸肘和杠路，无法把关节运动唯一分配给某一块肌肉。绿色只表示相关动作没有触发复核，不能推断肌力、肌肉贡献百分比或长期体态。</p>
    <h3>动作评分</h3><p>每项在满分线与零分线之间线性递减，总分按有效权重折算到百分制。遮挡和保护影响观察时排除相关项目。分数是本工具的复盘规则，未经临床验证。重复性好也可能意味着重复同一偏差。</p>
    <table><thead><tr><th>项目</th><th>如何看</th><th>满分 ≤</th><th>复核 ≥</th><th>零分 ≥</th></tr></thead>{rules}</table>
    <h3>如何减少误判</h3>
    <p>同一批关节、杠铃观测按双机位同步偏移 ±1 帧、臂长变化 ±1 cm 单独重算。五个结果共同越线才考虑红色。杠身水平和横向移动另要求同方向持续至少 5 帧。重算范围没有覆盖机位、遮挡等全部误差。</p>
    <p>外力矩按每手承受一半竖直重力估算，以每千克杠铃总质量为单位，不含器械加速度或上肢自重。三行分别示意肩纵轴、肩横轴和肘屈伸轴的力矩分量绝对值。真实横向手力未知，详细假设见离线回放。</p>
    <h3>遇到疼痛或失控</h3>
    <p>确认保护到位。若杠铃朝颈面移动、失去控制或引起疼痛，请在保护下安全回架并停止这组。反复疼痛、麻木、明显无力或活动受限时，优先咨询运动医学或康复专业人员。</p>
    <h3>动作与测量参考</h3><ul>{links}</ul><p>上述资料用于说明运动和测量原理，不对本工具的评分阈值作背书。</p></div>'''


def compose(catalog,folder):
    pages=[('front',index_page(catalog,folder))]
    for code,person in catalog['people'].items():
        pages.append((code,profile_page(catalog,code)))
        pages.append((code+"plan",plan_page(catalog,code)))
        for k,m in catalog['sets'].items():
            if not k.startswith(code):
                continue
            for n in range(0,len(m['reps']),2):
                h=header(escape(person['name'])+f"　/　第 {k[1]} 组",f"组均 {m['avg']:.1f} 分　 ·　 数据来自两路实拍")
                h+=''.join(rep_section(catalog,folder,k,r) for r in m['reps'][n:n+2])
                pages.append(('pg'+k+str(n),h))
    pages.append(('rules',methods(catalog)))
    body=''
    for i,(id_,page) in enumerate(pages):
        link=id_[2] if id_.startswith('pg') else id_[0] if id_.endswith('plan') else 'front'
        foot='<a href="#'+link+'">卧推复盘　/　返回总览</a>'
        body+=f'''<article id="{id_}">{page}<footer>{foot}
         <span>颜色用于动作复核，不代表实测肌肉出力</span><b>{i+1:02d} / {len(pages)}</b></footer></article>'''
    html=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
      <title>卧推逐次复盘 | 10 组 68 次</title><style>{CSS.read_text()}</style></head><body>{body}</body></html>'''
    OUTPUT.with_suffix('.html').write_text(html,encoding='utf-8')
    return len(pages)


def searchable_pdf(source, destination):
    """Print-only fix for CJK compatibility radicals in Chromium's PDF ToUnicode map.

    The original glyphs, annotation destinations, images and content streams are
    left untouched. The two-column mappings affect text selection/search only.
    """
    import re
    import unicodedata
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject
    replacements = dict(zip('⻅⻆⻓⻬⻰⻚⻢⻣','见角长齐龙页马骨'))

    def regular_char(match):
        original = chr(int(match.group(2),16))
        mapped = replacements.get(original,unicodedata.normalize('NFKC',original))
        if len(mapped)!=1 or not 0x3400<=ord(mapped)<=0x9fff:
            return match.group(0)
        return match.group(1) + f'<{ord(mapped):04X}>'.encode()
    reader=PdfReader(source)
    writer=PdfWriter()
    writer.clone_document_from_reader(reader)
    writer.pdf_header=reader.pdf_header
    seen=set()
    for page in writer.pages:
        for ref in page['/Resources']['/Font'].values():
            font=ref.get_object()
            if '/ToUnicode' not in font or id(font) in seen:
                continue
            seen.add(id(font))
            # Normalize the y-inverted CJK Type 3 font boxes emitted by Chrome.
            # Leave all character streams unchanged and include space at the origin.
            if font.get('/Subtype')=='/Type3':
                from pypdf.generic import RectangleObject
                bounds=[tuple(map(float,font.get('/FontBBox',[0,0,0,0]))),(-1,-1,1,1)]
                for glyph in font.get('/CharProcs',{}).values():
                    tokens=glyph.get_object().get_data().splitlines()[0].split()
                    if len(tokens)==7 and tokens[-1]==b'd1':
                        bounds.append(tuple(map(float,tokens[2:6])))
                x_coords=[v for b in bounds for v in (b[0],b[2])]
                y_coords=[v for b in bounds for v in (b[1],b[3])]
                font[NameObject('/FontBBox')]=RectangleObject([
                    min(x_coords)-32,min(y_coords)-32,max(x_coords)+32,max(y_coords)+32
                ])
            data=font['/ToUnicode'].get_object().get_data()
            corrected=re.sub(rb'(?mi)^(<[0-9a-f]+>[ \t]+)<(2[ef][0-9a-f]{2})>$',regular_char,data)
            if corrected!=data:
                stream=DecodedStreamObject()
                stream.set_data(corrected)
                font[NameObject('/ToUnicode')]=writer._add_object(stream.flate_encode())
    writer.write(destination)
    checked=PdfReader(destination)
    assert len(checked.pages)==len(reader.pages)
    assert set(checked.named_destinations)==set(reader.named_destinations)
    print('选字与页内目录已检查。',flush=True)



def print_book(browser,n):
    page=browser.new_page(viewport={'width':920,'height':1240})
    page.goto(OUTPUT.with_suffix('.html').as_uri(),wait_until='load',timeout=60000)
    page.emulate_media(media='print')
    page.evaluate('document.fonts.ready')
    check=page.evaluate("""()=>[...document.querySelectorAll('article')].map(a=>{
        const f=a.querySelector('footer'),last=f.previousElementSibling
        return [a.id,Math.round(f.getBoundingClientRect().top-last.getBoundingClientRect().bottom),
        a.scrollWidth-a.clientWidth,
        Math.max(0,...[...a.querySelectorAll('.rep')].map(e=>e.scrollHeight-e.clientHeight)),
        [...a.querySelectorAll('img')].every(i=>i.naturalWidth>600)]})""")
    print('版式检查',len(check),'页，最小下方留白',min(c[1] for c in check))
    bad=[x for x in check if x[1]<0 or x[2]>1 or x[3]>1 or not x[4]]
    if bad or len(check)!=n:
        raise ValueError('版式或图片错误 '+str(bad[:8]))
    with TemporaryDirectory(dir=ROOT) as tmp:
        raw=Path(tmp)/'raw.pdf'
        ready=Path(tmp)/'checked.pdf'
        page.pdf(path=raw,prefer_css_page_size=True,print_background=True,outline=True,tagged=True)
        searchable_pdf(raw,ready)
        ready.replace(OUTPUT.with_suffix('.pdf'))
    page.close()


def main():
    from playwright.sync_api import sync_playwright
    catalog=json.loads((ROOT/'分析索引.json').read_text())
    with TemporaryDirectory() as tmp,sync_playwright() as playwright:
        browser=playwright.chromium.launch(channel='chrome',headless=True,
                    args=['--enable-unsafe-swiftshader','--disable-background-networking'])
        grab(browser,catalog,Path(tmp))
        n=compose(catalog,Path(tmp))
        print_book(browser,n)
        browser.close()


if __name__=='__main__':
    main()
