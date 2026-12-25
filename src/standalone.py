from pathlib import Path
import json,re,base64
out=Path('交付')
assets=out/'资源'
catalog=json.loads((assets/'catalog.js').read_text().partition('=')[2][:-1])
def assemble():
 document=(out/'打开回放.html').read_text()
 css=(assets/'view.css').read_text()
 js=(assets/'view.js').read_text()
 models={}
 for p,d in catalog.items():
  info=json.loads((assets/(p+'-data.js')).read_text().partition(',')[2][:-2])
  info.pop('v1',None);info.pop('v2',None)
  body=base64.b64encode((out/'模型'/(d['name']+'.glb')).read_bytes()).decode()
  models[p]=dict(model=body,data=info)
 document=document.replace('<link rel="stylesheet" href="资源/view.css">','<style>'+css+"""
 #pathplot{width:100%;height:100%;display:block;position:absolute;inset:0}
 .film{width:100%;height:100%;aspect-ratio:auto}.film:before{display:none}
 #pathsel{font-size:1em;color:#067c75;font-weight:600}
 #help{border:1px solid #bbcbca;border-radius:14px;padding:26px;max-width:min(92vw,565px);line-height:1.7;color:#202829}
 #help::backdrop{background:#11272761}#closeHelp{color:white;background:#067c75;padding:8px 24px;border-radius:7px}
 @media(max-width:680px){#compare{grid-template-rows:47px minmax(240px,62vw) 80px}}
 </style>""")
 document=re.sub(r'<div class="sidehead">.*?<div class="numbers">','''<div class="sidehead"><h2>杠铃侧面轨迹</h2><span id="pathsel"></span></div>
 <div class="film" id="film"><canvas id="pathplot" aria-label="青线是当前重复，灰线是同组其他次"></canvas></div>
 <div class="numbers">''',document,flags=re.S)
 hidden='''<div hidden><input id="compareBones" type="checkbox"><span id="verr"></span><video id="video" muted playsinline></video></div>
 <dialog id="help"><h2>卧推 · 三维回放</h2>
 <p>10 组共 68 次，来自双机位卧推视频。此文件内嵌全部三维模型和曲线，不包含实拍画面。模型名保留训练者姓名。</p>
 <p>拖动旋转，滚轮缩放，双击画面恢复初始视角。点击次数播放一次，双击次数停在最低点。空格播放或暂停，左右键逐帧。</p>
 <p>左臂为橙色，右臂为青色。侧面轨迹图的青线代表选中次数，灰线代表其余次数。点下方指标名可选左右肘夹角、前臂偏角和杠铃前后位置。</p>
 <p>以 2.20 米杆长估计尺度。人体外形、被遮挡的关节和脚的位置含有模型假设。曲线下方的橙色线段需回到完整版核对原片。不可凭此判断精细左右差异或关节负荷。</p><button id="closeHelp">知道了</button></dialog>'''
 blob='window.SINGLE='+json.dumps(models,ensure_ascii=False,separators=(',',':'))+';'
 document=document.replace('<script src="资源/catalog.js"></script>',hidden+'<script>'+(assets/'catalog.js').read_text()+blob+'</script>')
 document=document.replace('<script src="资源/view.js"></script>','<script>'+js.replace('</script','<\\/script')+'</script>')
 document=document.replace('href="方法/解决方案.html"','href="#methods"').replace('href="模型/'+catalog['z1']['name']+'.glb"','href="#"').replace('href="数据/'+catalog['z1']['name']+'_逐帧.csv"','href="#"').replace('比较各次动作和查看方法','查看使用说明').replace('橙色标记处请对照原片。','橙色标记处建议用含原片版复核。')
 lic=(out/'方法/播放器开源许可.txt').read_text()
 document+='\n<!--\n'+lic.replace('--','—')+'\n-->\n'
 (out/'三维回放_无原片.html').write_text(document)
if __name__=='__main__':assemble()
