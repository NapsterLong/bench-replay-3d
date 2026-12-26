import {stage} from './muscle_stage.mjs'
import {ctxFor,paintClips} from './stage.mjs'
import {embedded,objectURL} from '../site/web/portable.mjs'
import {createElement,ChevronDown,ChevronRight,BookOpen,ChartNoAxesCombined,Download,FileDown,
  ListVideo,Box,RotateCcw,SlidersHorizontal,Maximize,Minimize,Orbit,ArrowDownToLine,Crosshair,
  Play,Pause,StepBack,StepForward,Repeat,Info,X,CircleCheck,ScanSearch,Lightbulb,Activity,
  Focus,Dumbbell,TriangleAlert,Target,ArrowUpRight,ClipboardList,Route} from 'lucide'
const icons={ChevronDown,ChevronRight,BookOpen,ChartNoAxesCombined,Download,FileDown,
 ListVideo,Box,RotateCcw,SlidersHorizontal,Maximize,Minimize,Orbit,ArrowDownToLine,Crosshair,
 Play,Pause,StepBack,StepForward,Repeat,Info,X,CircleCheck,ScanSearch,Lightbulb,Activity,
 Focus,Dumbbell,TriangleAlert,Target,ArrowUpRight,ClipboardList,Route}
const icon=k=>createElement(icons[k])
const glyph=k=>icon(k).outerHTML
const $=id=>document.getElementById(id), all=s=>[...document.querySelectorAll(s)]
const text=(id,s)=>{if($(id).textContent!==s)$(id).textContent=s}
const check=(el,active)=>el.setAttribute('aria-pressed',String(active))
const escaped=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const fix=(n,k=1)=>Number(n).toFixed(k), two=x=>String(x).padStart(2,'0')
const fmt=f=>two(Math.floor(f/1800))+':'+two(Math.floor(f/30)%60)+'.'+two(Math.round((f%30)*100/30))
const load=id=>JSON.parse($('local-'+id).textContent)
const C=load('catalog'), keys=Object.keys(C.sets), video=$('video'), dialog=$('dialog')
for(const el of all('[data-icon]'))el.replaceWith(icon(el.dataset.icon))
const stage3d=stage()
let key,meta,d,rep,f=0,token=0,playing=false,ready=false,loop=true,whole=false,scenario=0,solo=-1
let mode=$('stagewrap').dataset.mode,tab='coach',movie='',unavailable=false,t0=0,raf=0
const severity=['n','g','r'],states=['暂不判','符合','复核']
const phaseName=()=>f<meta.reps[0].lo?'出杠':f>meta.reps.at(-1).hi?'回架':f===rep.b?'最低点':f===rep.lo||f===rep.hi?'高点':f<rep.b?'下放':'推起'
const eventNames=()=>C.rules.filter((r,i)=>d.flags[f]&(1<<i)).map(r=>r.label)
const range=()=>whole?[0,meta.n-1]:[rep.lo,rep.hi]
const focusMetric=()=>rep.quality.find(q=>q.key===rep.focus)
const alertColor=r=>r.aided?'#d79731':r.events.length?'#ed694c':'#20bd89'
const person=()=>C.people[key[0]]
const pp=(k,r)=>C.people[k[0]].name+' · 第 '+k[1]+' 组 · 第 '+r.num+' 次'
function updateHash(){
 const next='#'+key+'-'+rep.num
 if(location.hash===next)return
 try{history.replaceState(null,'',next)}catch{location.hash=next}
}
function tabs(next){
 tab=next
 $('traces').hidden=next!=='map'
 for(const b of all('[data-tab]')){
  const active=b.dataset.tab===tab
  check(b,active);$(b.dataset.tab).hidden=!active
 }
 if(tab!=='map'&&(solo!==-1||scenario!==0)){
  setSolo(-1);changeScenario(0)
 }
 if(ready)live()
}
function setMode(next){
 mode=next
 $('stagewrap').dataset.mode=mode
 for(const b of all('[data-mode]'))if(b.tagName==='BUTTON')check(b,b.dataset.mode===mode)
 $('config').hidden=true;$('options').setAttribute('aria-expanded','false')
 if(ready){
  stage3d.resize()
  paintClips(d,f)
 }
}
function frameChart(){
 const a=ctxFor($('plot'))
 if(!a||!d)return
 const [c,w,h]=a
 const [l,r]=range(), pad=6
 const x=i=>pad+(i-l)/(r-l)*(w-pad*2),yy=d.height.slice(l,r+1)
 const mn=Math.min(...yy),mx=Math.max(...yy)
 const y=i=>7+(mx-d.height[i])/Math.max(1,mx-mn)*(h-18)
 const path=new Path2D()
 for(let i=l;i<=r;i++){path[i===l?'moveTo':'lineTo'](x(i),y(i))}
 const fill=new Path2D(path)
 fill.lineTo(x(r),h-4);fill.lineTo(x(l),h-4);fill.closePath()
 const grad=c.createLinearGradient(0,2,0,h)
 grad.addColorStop(0,'#21a08126');grad.addColorStop(1,'#36a98104')
 c.fillStyle=grad;c.fill(fill)
 c.strokeStyle='#dbe5e2';c.lineWidth=1;c.setLineDash([2,4]);c.beginPath()
 for(const t of meta.reps){
  const i=t.b;if(i<l||i>r)continue
  c.moveTo(x(i),1);c.lineTo(x(i),h-3)
 }
 c.stroke();c.setLineDash([])
 c.strokeStyle='#148864';c.lineJoin='round';c.lineWidth=2.2;c.stroke(path)
 const status=i=>d.blocked[i]?1:d.flags[i]?2:d.badTilt[i]?1:0
 let start=l
 for(let i=l+1;i<=r+1;i++){
  const state=status(start)
  if(i<=r&&status(i)===state)continue
  if(state){
   c.strokeStyle=state===2?'#db5139':'#93a49e'
   c.lineWidth=2.6;c.beginPath()
   for(let j=start;j<=Math.min(i,r);j++)c[j===start?'moveTo':'lineTo'](x(j),y(j))
   c.stroke()
   c.fillStyle=state===2?'#f5846d':'#bac5c0'
   c.fillRect(x(start),h-3,Math.max(x(i)-x(start),1),3)
  }
  start=i
 }
 c.fillStyle='#162e27'
 c.fillRect(x(f)-.75,1,1.5,h-1)
 c.beginPath();c.arc(x(f),y(f),5,0,2*Math.PI)
 c.fillStyle=status(f)===2?'#d7422b':'#0d4639';c.fill()
 c.strokeStyle='#fff';c.lineWidth=1.6;c.stroke()
}
function metrics(){
 $('readouts').innerHTML=['杠心高度','左肘夹角','右肘夹角','杠身倾角'].map((label,i)=>
   `<div><span>${label}</span><b id="stat${i}">–</b><span>${i===0?'cm':'°'}</span></div>`).join('')
 $('musclelist').innerHTML=C.muscles.map((s,j)=>`<button data-muscle="${j}" aria-pressed="false">
 <div><b>${s}</b><small>${['肩 · 水平内收','肩 · 前屈协同','肘 · 伸展'][j]}</small></div>${[0,1].map(i=>
 `<div id="m${j}${i}" class="mcell"><span></span><i class="track"><i class="fill"></i></i><small></small></div>`).join('')}</button>`).join('')
 for(const b of all('[data-muscle]'))b.onclick=()=>setSolo(solo===+b.dataset.muscle?-1:+b.dataset.muscle)
}
function setSolo(id){
 solo=id
 for(const b of all('[data-muscle]'))check(b,solo===+b.dataset.muscle)
 if(solo!==-1){
  if(mode==='film')setMode('model')
  $('muscles').checked=true
  stage3d.preset(solo===2?'rear':'close')
 }
 stage3d.highlight(solo)
}
function changeScenario(id){
 scenario=id
 for(const b of all('[data-sc]'))check(b,+b.dataset.sc===id)
 text('momentText',id===0?'假设每只手承担一半杠重。各行仅比较同一通道随时间的变化。读数是关节外力矩的绝对值，不能当作肌力或激活率。':'假设杠对每只手还施加相当于竖直力 15% 的横向力。轨迹相同，力矩仍会改变。这个假设只影响读数与亮度，不影响评分。')
 stage3d.setScenario(id)
 if(ready)live()
}
function live(){
 const alerts=eventNames(),inactive=f<meta.reps[0].lo||f>meta.reps.at(-1).hi
 const muted=d.blocked[f]||inactive
 const msg=muted?(inactive?'本段不计分':'画面受限 · 暂不判'):alerts.length?alerts.join(' · '):d.badTilt[f]?'杠身倾角受限':d.state[f].flat().includes(0)?'局部暂不判':'动作符合预期'
 text('event',msg)
 $('event').className='plain '+(muted||(!alerts.length&&msg!=='动作符合预期')?'muted':alerts.length?'alert':'')
 $('event').title=msg+'，查看本次明细'
 text('phase',phaseName())
 const [l,r]=range()
 text('time',fmt(f-l)+' / '+fmt(r-l))
 $('seek').value=f
 $('seek').setAttribute('aria-valuetext',phaseName()+'，模型第 '+f+' 帧')
 const measures=[fix(d.height[f]),...d.degrees[f].map(n=>d.blocked[f]?'—':fix(n,0)),d.badTilt[f]?'—':fix(Math.abs(d.tilt[f]))]
 measures.forEach((s,j)=>text('stat'+j,s))
 if(mode!=='model'){
  text('cam1','机位 1 · '+fix(d.original[f][0],2)+' s')
  text('cam2','机位 2 · '+fix(d.original[f][1],2)+' s')
  paintClips(d,f)
 }
 if(tab==='map'){
  const role=inactive?'此处在重复区间外，不判断肌群。':d.blocked[f]?'当前帧存在遮挡或可能有保护，暂不显示外力矩。':f===rep.b?'换向时刻 · 杠铃短暂停下不代表肌肉放松。':f<rep.b?'下放阶段 · 胸、肩前和上臂后侧可参与离心控制。':'推起阶段 · 胸大肌与肩前协助上臂靠拢，肱三头肌参与伸肘。'
  text('phaseFunction',role)
  historyPlot()
  for(let j=0;j<3;j++)for(let i=0;i<2;i++){
   const val=d.moments[scenario][f][j][i],state=d.state[f][j][i],cell=$('m'+j+i)
   const code=val<0&&state===1?0:state
   cell.className='mcell '+severity[code]
   cell.firstChild.textContent=val<0||inactive?'—':fix(val,2)
   cell.querySelector('.fill').style.width=(val<0||inactive?0:Math.min(100,val/[1.16,.9,.54][j]*100))+'%'
   cell.lastChild.textContent=states[code]
  }
 }
 frameChart()
}
function line(title,details,ico,tone='',extra='',style=''){
 return `<div class="point ${style}"><div class="infohead ${tone}">${glyph(ico)}${escaped(title)}${extra}</div><p>${escaped(details)}</p></div>`
}
function insights(){
 const r=rep,metric=focusMetric()
 text('score',String(r.score))
 $('dial').style.setProperty('--completion',r.score+'%')
 $('dial').style.setProperty('--progress',r.aided?'#ae771d':r.score<60?'#d65943':'#008865')
 text('which',`第 ${r.num} 次 · ${r.aided?'部分分':'质量分'}`)
 text('quality',r.status==='常规'?'完整评估':r.status)
 $('quality').className=r.status==='常规'?'':'uncertain'
 text('band',`扰动范围 ${r.band.join('–')} 分 · 组均 ${fix(meta.avg)}`)
 const extra=`<button id="gofocus">看对照 ${glyph('ArrowUpRight')}</button>`
 const err=r.warn.length?`<div class="warning">${r.warn.map(escaped).join('。')}。${r.aided?'仅按可见部分计分，排除在组均分外。':''}</div>`:''
 const checks=r.quality.filter(m=>m.alert||m.key===r.focus)
 $('coach').innerHTML=err+line(r.aided?'可见的动作表现':'做得好的地方',r.good[0],'CircleCheck','toneG')+
  line(r.headline,r.check,'ScanSearch',metric.alert?'toneR':'toneN',extra)+
  line('下一次怎么调',r.cue,'Lightbulb','toneG','','cue')+
  (checks.length>1?`<div class="quick">${checks.map(m=>`<button data-check="${m.key}" aria-pressed="${m.key===r.focus}">${m.label}</button>`).join('')}</div>`:'')+
  `<p class="footnote">${escaped(r.target)}</p>`
 $('gofocus').onclick=()=>showEvidence(metric)
 for(const b of all('[data-check]'))b.onclick=()=>showEvidence(r.quality.find(q=>q.key===b.dataset.check))
 text('match',r.target)
 $('plan').innerHTML=line('这批录像里是否反复出现',r.recurrence,'Route','toneN')+
  line('还有哪些可能',r.cause,'ScanSearch','toneN')+
  line('下一阶段的练习',r.long,'Target','toneG','','cue')+
  `<div class="quick"><button id="openPlan">${glyph('Route')} 查看${escaped(person().name)}的三周复测计划</button></div><p class="footnote">${escaped(r.tempo)} 这些录像不能确认长期体态或功能障碍。若有疼痛，请停下并咨询运动医学或康复专业人员。</p>`
 $('openPlan').onclick=()=>planView(key[0])
}
function showEvidence(q){
 pause()
 whole=false;bounds()
 if(mode==='model')setMode('compare')
 stage3d.preset(q.key==='land'?'side':q.key==='level'||q.key==='drift'?'foot':'close')
 seek(q.f)
 insights()
 if(q.key!==rep.focus){
  const row=$('coach').querySelectorAll('.point')[1]
  row.querySelector('p').textContent=q.evidence
  row.querySelector('.infohead').replaceChildren(icon('ScanSearch'),document.createTextNode(q.title))
  $('coach').querySelector('.footnote').textContent='红色标示相关动作需要复核，不能判断是哪块肌肉出力过多或不足。'
  const plan=$('plan').querySelectorAll('.point p')
  const summary=person().alerts.find(a=>a.key===q.key)
  plan[0].textContent=summary?q.label+'在 '+summary.total+' 次可比较的动作中触发了 '+summary.n+' 次复核，涉及 '+summary.groups+' 组。'+summary.direction:'这批录像没有这项稳定越线的证据，按细节练习处理。'
  plan[1].textContent=q.label+'方面，'+q.cause
  plan[2].textContent=q.long
  $('coach').querySelector('.cue p').textContent=q.cue
 }
 for(const b of all('[data-check]'))check(b,q.key===b.dataset.check)
 if(innerWidth<825)$('player').scrollIntoView({block:'start'})
}
function bounds(){
 const [l,r]=range()
 $('seek').min=l;$('seek').max=r
 check($('continuous'),whole)
 $('continuous').title=whole?'切回单次播放':'连播整组'
 $('continuous').querySelector('span').textContent=whole?'返回单次':'连播整组'
}
function selectRep(r){
 rep=r;bounds();insights();updateHash()
 for(const b of all('[data-num]')){
  check(b,+b.dataset.num===r.num)
  if(+b.dataset.num===r.num&&$('reps').scrollWidth>$('reps').clientWidth)
   $('reps').scrollLeft=b.offsetLeft-$('reps').offsetLeft-($('reps').clientWidth-b.offsetWidth)/2
 }
 for(const row of all('[data-row]'))row.classList.toggle('current',+row.dataset.row===r.num)
}
function display(frame,force=false){
 if(!ready)return
 const [l,r]=range()
 frame=Math.min(r,Math.max(l,Math.round(frame)))
 if(frame===f&&!force)return
 f=frame
 if(whole){
  const curr=meta.reps.find(v=>f<v.hi)||meta.reps.at(-1)
  if(curr!==rep)selectRep(curr)
 }
 stage3d.show(f,rep)
 live()
}
function seek(frame){
 if(!ready)return
 const [l,r]=range()
 const next=Math.max(l,Math.min(r,Math.round(frame)))
 if(!unavailable)video.currentTime=(next+.12)/30
 t0=performance.now()-next/30*1000/video.playbackRate
 display(next,true)
}
function statePlay(){
 $('play').replaceChildren(icon(playing?'Pause':'Play'))
 $('play').setAttribute('aria-label',playing?'暂停':'播放')
}
function pause(){
 playing=false;video.pause();cancelAnimationFrame(raf);statePlay()
}
function tick(){
 if(!playing||!ready)return
 const [l,r]=range()
 let i=Math.floor((unavailable?(performance.now()-t0)*.001*video.playbackRate:video.currentTime)*30+.001)
 if(i>=r||(!unavailable&&video.ended)){
  if(loop){seek(l);if(!unavailable&&video.paused)playVideo()}
  else{pause();seek(r);return}
 }else if(i>=l)display(i)
 raf=requestAnimationFrame(tick)
}
function playVideo(){
 video.play().catch(e=>{if(e.name!=='AbortError'&&playing){unavailable=true;$('vidError').hidden=false;t0=performance.now()-f/30*1000/video.playbackRate}})
}
function start(){
 if(!ready)return
 if(playing){pause();return}
 const [a,b]=range()
 if(f>=b)seek(a)
 playing=true;statePlay()
 if(!unavailable)playVideo()
 t0=performance.now()-f/30*1000/video.playbackRate
 raf=requestAnimationFrame(tick)
}
function jump(n,frame=null,shouldPlay=false){
 if(!ready)return
 pause();whole=false
 const r=meta.reps[n-1]||meta.reps[0]
 selectRep(r);seek(frame??(shouldPlay?r.lo:r.b))
 if(shouldPlay)start()
}

function renderSet(){
 for(const button of all('[data-person]'))check(button,button.dataset.person===key[0])
 $('set').value=key[1]
 text('setcount',meta.reps.length+' 次')
 $('reps').innerHTML=meta.reps.map(r=>`<button data-num="${r.num}" title="第 ${r.num} 次 · ${r.score} 分 · ${r.outlook}" style="--sign:${alertColor(r)}" aria-label="第 ${r.num} 次，${r.score} 分，${r.outlook}"><span>${two(r.num)} 次</span><b>${r.score}</b></button>`).join('')
 for(const b of all('[data-num]'))b.onclick=()=>jump(+b.dataset.num)
 text('subsets',`${person().name} · 第 ${key[1]} 组 · ${meta.reps.length} 次，均分 ${fix(meta.avg)}${meta.reps.some(r=>r.aided)?'，已剔除保护待核次数':''}。选择一行定位到该次。`)
 $('table').innerHTML=`<table><thead><tr>${['次数','质量分','重算范围','下放','推起','行程','底部偏角 · 左 / 右','本次重点','回放'].map(t=>'<th>'+t+'</th>').join('')}</tr></thead>
 <tbody>${meta.reps.map(r=>`<tr data-row="${r.num}"><td>第 ${r.num} 次</td><td><span class="key ${r.aided?'n':r.events.length?'r':'g'}">${r.score}${r.aided?' *':''}</span></td>
 <td>${r.band.join('–')}</td><td>${fix(r.down,2)} s</td><td>${fix(r.up,2)} s</td><td>${fix(r.span)} cm</td><td>${r.stack.map(n=>fix(n)+'°').join(' / ')}</td><td>${escaped(r.headline)}</td>
 <td><button>定位 ${glyph('ArrowUpRight')}</button></td></tr>`).join('')}</tbody></table>`
 for(const tr of all('[data-row]'))tr.onclick=()=>{const n=+tr.dataset.row;jump(n,meta.reps[n-1].seek);$('player').scrollIntoView({block:'center'})}
}
async function choose(k,n=1,focus=false){
 if(!C.sets[k])k=keys[0]
 if(ready&&key===k){jump(n,focus?meta.reps[n-1]?.seek:null);return}
 const ticket=++token
 pause();ready=false;whole=false;key=k;meta=C.sets[k];d=null
 $('busy').hidden=false;text('busy','正在加载三维模型…')
 try{
  stage3d.clear()
  video.removeAttribute('src')
  if(movie)URL.revokeObjectURL(movie)
  movie=''
  const next=load(k+'-motion')
  next.person=k[0]
  const raw=embedded(k+'-model')
  const gltf=await stage3d.parse(raw.byteLength===raw.buffer.byteLength?raw.buffer:raw.slice().buffer)
  if(ticket!==token)return
  d=next;rep=meta.reps[n-1]||meta.reps[0]
  f=focus?rep.seek:rep.b
  renderSet()
  unavailable=!$('local-'+k+'-movie')
  $('vidError').hidden=!unavailable
  if(!unavailable){
   movie=objectURL(k+'-movie','video/mp4')
   video.onerror=()=>{if(ticket===token){unavailable=true;$('vidError').hidden=false}}
   video.onloadedmetadata=()=>{if(ticket===token&&!playing)video.currentTime=(f+.12)/30}
   video.src=movie;video.load()
  }
  video.defaultPlaybackRate=video.playbackRate=+$('rate').value
  stage3d.mount(gltf,d,f,rep)
  ready=true;selectRep(rep);seek(f)
  $('busy').hidden=true
  document.title=meta.name+' · 卧推复盘'
 }catch(e){
  if(ticket!==token)return
  text('busy','无法加载当前组。请重新打开完整的回放文件。')
  console.error(e)
 }
}
function modal(title,body){
 pause()
 text('dtitle',title);$('dbody').innerHTML=body
 if(!dialog.open)dialog.showModal()
 dialog.scrollTop=0
}
function methods(){
 modal('评分依据与测量限制',$('methods').innerHTML)
 $('methodTable').innerHTML=C.rules.map(r=>`<div class="howrow"><b>${r.label} · ${r.weight} 分</b>
  <p>${r.explanation}</p><span>满分 ≤ ${r.good}${r.unit}　 零分 ≥ ${r.poor}${r.unit}　 复核 ≥ ${r.signal}${r.unit}</span></div>`).join('')
}
function details(){
 if(!ready)return
 const list=rep.quality.map((m,i)=>{
  const rule=C.rules[i]
  let v=m.eligible?fix(m.v)+rule.unit:'排除'
  return `<div class="howrow"><b class="key ${!m.eligible||m.borderline?'n':m.alert?'r':'g'}">${m.label}　${v}　${m.eligible?fix(m.frac*rule.weight)+' / '+rule.weight+' 分':'不计入'}</b>
   <p>${escaped(m.evidence)}</p>${m.eligible?`<span>重算范围 ${m.span.map(n=>fix(n)).join('–')}${rule.unit} · ${m.alert?'越过复核线':m.borderline?'未稳定越线':'没有触发复核'}</span>`:''}
   ${m.eligible?`<div class="quick"><button data-detail="${i}">${glyph('Focus')}定位画面</button><button data-suggest="${i}">调整建议</button></div>
   <div id="suggest${i}" hidden><p>${m.cue}</p><p>${m.cause}${m.long}</p></div>`:''}</div>`
 }).join('')
 modal(pp(key,rep),`<h3>动作质量 ${rep.score} 分，参与评分的权重为 ${rep.weight} / 100</h3>
 <p>${escaped(rep.target)}</p><p>${rep.good.map(escaped).join(' ')} ${escaped(rep.tempo)}</p>
 <p>最低点在原片机位 1 的 ${fix(rep.times[0],2)} 秒、机位 2 的 ${fix(rep.times[1],2)} 秒。</p>
 ${rep.warn.length?'<div class="warning">'+rep.warn.map(escaped).join('。')+'</div>':''}
 <small>五种拟合下的分数</small><div class="quick">${C.variants.map((n,i)=>`<span>${n}　<b>${rep.variants[i]}</b></span>`).join('　')}</div>
 ${list}<p>原模型与四种扰动的差异反映模型参数敏感性，不能代表全部误差。单次分数不代表力量水平。</p>
 <button class="soft" id="readRules">查看全部评分依据</button>`)
 $('readRules').onclick=methods
 for(const b of all('[data-detail]'))b.onclick=()=>{dialog.close();showEvidence(rep.quality[+b.dataset.detail])}
 for(const b of all('[data-suggest]'))b.onclick=()=>{const el=$('suggest'+b.dataset.suggest);el.hidden=!el.hidden}
}
function overview(code){
 const p=C.people[code]
 const groups=keys.filter(k=>k[0]===code)
 modal('训练总览',`<div class="quick">${Object.entries(C.people).map(([id,item])=>`<button data-tabperson="${id}" aria-pressed="${code===id}">${escaped(item.name)}</button>`).join('')}</div>
 <h3>${p.n} 次记录 · ${p.count} 次计入均分 · ${fix(p.mean)} 分</h3>
 <p>每个数字是一次技术评分。浅红色表示出现需要复核的动作，星号表示保护待核。点击数字即可回放。</p>
 ${groups.map(k=>`<div class="summarygroup"><b>第 ${k[1]} 组</b>${C.sets[k].reps.map(r=>`<button class="${r.events.length?'red':''}" data-link="${k}-${r.num}"><small>${r.num} 次</small>${r.score}${r.aided?'*':''}</button>`).join('')}</div>`).join('')}
 <div class="quick"><button id="groupPlan">${glyph('Route')} 查看三周复测计划和组间数据</button></div>
 <h3>哪些现象值得持续观察</h3>
 ${p.alerts.map(item=>`<div class="howrow"><b>${item.label}　${item.n} / ${item.total} 次，涉及 ${item.groups} 组</b>
 <p>${item.direction}${item.explain}</p><p>${item.plan}</p>
 <div class="quick">${item.clips.map(([k,i])=>`<button data-link="${k}-${i}">${k[1]} 组 · ${i} 次</button>`).join('')}</div></div>`).join('')}
 <h3>组末速度变化</h3>
 <p>${p.comparable} 组末次可比较，其中 ${p.slower} 组末次推起耗时比前半组中位数增加至少 25%。这个界线仅作检索，不扣分，也不能确认原因是疲劳。</p>
 <p>建议在接下来的两到三次训练中，保持机位、握距、训练目的与可控负荷一致，每次只改一项条件。先比较同一人相近负荷的录像，不能把当日表现推断为长期体态问题。</p>`)
 $('groupPlan').onclick=()=>planView(code)
 for(const b of all('[data-tabperson]'))b.onclick=()=>overview(b.dataset.tabperson)
 for(const b of all('[data-link]'))b.onclick=()=>{
   const [k,n]=b.dataset.link.split('-')
   dialog.close();tabs('coach');choose(k,+n,true)
   $('player').scrollIntoView({block:'center'})
 }
}
function download(id,type,name){
 const a=document.createElement('a')
 const u=objectURL(id,type)
 a.href=u;a.download=name;document.body.append(a);a.click();a.remove()
 setTimeout(()=>URL.revokeObjectURL(u),30000)
}
function exportCsv(){download('details','text/csv;charset=utf-8','68次动作评分与建议.csv')}
function exports(){
 if(!ready)return
 modal('导出到本机',`<button class="download" id="downloadModel">${glyph('Box')}${escaped(meta.name)} · 动态肌群模型 GLB ${glyph('Download')}</button>
 <button class="download" id="fullScore">${glyph('ClipboardList')}全部 68 次评分与建议 CSV ${glyph('Download')}</button>
 <p>模型包含整组动作、肌群形变与红绿灰切换。可在支持 glTF 2.0 变形目标和节点动画的软件中查看。亮度随受力假设的变化仅在本页显示。</p>
 <p>页面内包含姓名与双机位画面。文件保存在本机，转发前请确认分享范围。</p>`)
 $('downloadModel').onclick=()=>download(key+'-model','model/gltf-binary',meta.name+'_肌群.glb')
 $('fullScore').onclick=exportCsv
}
function init(){
 $('people').innerHTML=Object.entries(C.people).map(([code,person])=>`<button data-person="${code}">${escaped(person.name)}</button>`).join('')
 $('set').innerHTML=[1,2,3,4,5].map(n=>`<option value="${n}">第 ${n} 组</option>`).join('')
 metrics();changeScenario(0)
 for(const b of all('[data-person]'))b.onclick=()=>choose(b.dataset.person+key[1])
 $('set').onchange=()=>choose(key[0]+$('set').value)
 for(const b of all('button[data-mode]'))b.onclick=()=>setMode(b.dataset.mode)
 for(const b of all('[data-tab]'))b.onclick=()=>tabs(b.dataset.tab)
 for(const b of all('[data-sc]'))b.onclick=()=>changeScenario(+b.dataset.sc)
 $('compareBones').onchange=()=>{if(ready)paintClips(d,f)}
 $('sparkseek').oninput=()=>{pause();seek(+$('sparkseek').value)}
 new ResizeObserver(()=>{if(ready&&tab==='map')historyPlot()}).observe($('tracesPlot'))
 $('seek').oninput=()=>{pause();seek(+$('seek').value)}
 $('play').onclick=start
 $('restart').onclick=()=>{if(ready){pause();seek(range()[0]);start()}}
 const move=n=>{pause();seek(f+n)}
 $('next').onclick=()=>move(1);$('back').onclick=()=>move(-1)
 $('repeat').onclick=()=>{loop=!loop;check($('repeat'),loop)}
 $('rate').onchange=()=>{
  video.defaultPlaybackRate=video.playbackRate=+$('rate').value
  t0=performance.now()-f/30*1000/video.playbackRate
 }
 $('bottom').onclick=()=>{if(ready){pause();seek(rep.b)}}
 $('prevAlert').onclick=()=>{if(ready){pause();seek(rep.seek)}}
 $('continuous').onclick=()=>{
  if(!ready)return
  pause();whole=!whole;bounds()
  if(whole){seek(0);start()}else seek(rep.b)
 }
 $('reset').onclick=()=>stage3d.preset($('view').value)
 $('options').onclick=()=>{
   const menu=$('config');menu.hidden=!menu.hidden;$('options').setAttribute('aria-expanded',String(!menu.hidden))
 }
 document.addEventListener('click',e=>{if(!e.target.closest('#config,#options')){
  $('config').hidden=true;$('options').setAttribute('aria-expanded','false')
 }})
 $('expand').onclick=()=>{
  const wide=$('player').classList.toggle('wide')
  $('expand').replaceChildren(icon(wide?'Minimize':'Maximize'))
  $('expand').setAttribute('aria-label',wide?'缩小回放':'放大回放')
  $('expand').title=wide?'缩小回放':'放大回放'
  stage3d.resize()
 }
 $('detail').onclick=details;$('event').onclick=details
 $('how').onclick=$('more').onclick=$('hint').onclick=methods
 $('summary').onclick=()=>overview(key[0])
 $('export').onclick=exports;$('exportcsv').onclick=exportCsv
 $('close').onclick=()=>dialog.close()
 dialog.addEventListener('click',ev=>{
  if(ev.target!==dialog)return
  const r=dialog.getBoundingClientRect()
  if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)dialog.close()
 })
 document.addEventListener('keydown',e=>{
  if(!ready||dialog.open||e.altKey||e.metaKey||e.ctrlKey)return
  if(e.key==='Escape'&&$('player').classList.contains('wide'))$('expand').click()
  if(e.target.closest('select,input[type=checkbox]'))return
  if(e.code==='Space'&&!e.target.closest('button:focus-visible')){e.preventDefault();start()}
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();move(e.key==='ArrowRight'?1:-1)}
 })
 new ResizeObserver(()=>{if(ready){frameChart();if(mode!=='model')paintClips(d,f)}}).observe($('plot'))
 new ResizeObserver(()=>{if(ready&&mode!=='model')paintClips(d,f)}).observe($('frame'))
 function fromLocation(){
  const [k,n]=location.hash.slice(1).split('-')
  if(C.sets[k]){
   if(key!==k||rep?.num!==+n)choose(k,+n||1)
  }else choose('z1',1)
 }
 window.addEventListener('hashchange',fromLocation)
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing)pause()})
 fromLocation()
}
init()
function historyPlot(){
 const target=ctxFor($('tracesPlot'))
 if(!target||!d)return
 const [c,w,h]=target, step=h/3
 const {lo,hi,b}=rep
 const x=i=>82+(w-88)*(i-lo)/(hi-lo)
 const stage=d.moments[scenario]
 const right='#7256ac',left='#03825f'
 c.lineCap='round';c.lineJoin='round'
 c.textBaseline='middle'
 for(let j=0;j<3;j++){
  const start=j*step+4
  let max=.05
  for(let i=lo;i<=hi;i++)max=Math.max(max,...stage[i][j])
  max=Math.ceil(max*10)/10
  const y=t=>start+(step-13)*(1-t/max)
  c.fillStyle='#f3f6f5';c.fillRect(82,start,w-88,step-13)
  c.fillStyle='#253d34';c.font='600 12px "PingFang SC",sans-serif'
  c.fillText(C.muscles[j],0,start+step*.26)
  c.fillStyle='#61706a';c.font='11px "Helvetica Neue",sans-serif'
  c.fillText('0 — '+fix(max),0,start+step*.26+17)
  c.fillStyle='#b1c0b8'
  c.fillRect(x(b),start,1,step-13)
  for(let s=0;s<2;s++){
   c.setLineDash(s?[4,3]:[])
   c.strokeStyle=s?right:left;c.lineWidth=1.85;c.beginPath()
   let prev=false
   for(let i=lo;i<=hi;i++){
    const val=stage[i][j][s]
    if(val<0){prev=false;continue}
    c[prev?'lineTo':'moveTo'](x(i),y(val));prev=true
   }
   c.stroke();c.setLineDash([])
   if(f>=lo&&f<=hi&&stage[f][j][s]>=0){
    c.fillStyle=c.strokeStyle;c.beginPath();c.arc(x(f),y(stage[f][j][s]),3.4,0,Math.PI*2);c.fill();c.strokeStyle='#fff';c.lineWidth=1;c.stroke()
   }
  }
 }
 c.fillStyle='#122d23aa'
 if(f>=lo&&f<=hi)c.fillRect(x(f)-.5,1,1,h-8)
 $('sparkseek').min=lo;$('sparkseek').max=hi;$('sparkseek').value=f
 const fmtPair=a=>a.map(n=>fix(n,0)+'°').join(' / ')
 text('angular',rep.quality[0].eligible?`推起时左 / 右上臂内收投影变化 ${fmtPair(rep.ad)}，伸肘 ${fmtPair(rep.ext)}。`:'推起末段判断受限，本次肩肘配合不计分。')
}

function planView(code){
 const p=C.people[code]
 modal(p.name+' · 三周复测计划',`<h3>从这五组能观察到什么</h3>
 ${p.observations.map(note=>`<p>${escaped(note)}</p>`).join('')}
 <div class="tablewrap"><table><thead><tr><th>组</th><th>底部偏角 · 左 / 右</th><th>横移</th><th>首次起点差</th><th>首次低点差</th><th>末次用时变化</th></tr></thead>
 <tbody>${p.comparison.map(row=>`<tr><td>${row.group}</td><td>${fix(row.left)}° / ${fix(row.right)}°</td><td>${fix(row.drift)} cm</td><td>${fix(row.start)} cm</td><td>${fix(row.low)} cm</td><td>${row.change==null?'待核':(row.change>0?'+':'')+row.change+'%'}</td></tr>`).join('')}</tbody></table></div>
 <p><small>偏角与横移取有效次数的中位数。起点和低点分别比较首次与同组的对应高度，负值表示较低。末次用时与前半组推起中位数比较。保护待核不作独立末次比较。</small></p>
 ${p.steps.map(([step,copy])=>`<div class="howrow"><b>${step}</b><p>${copy}</p></div>`).join('')}
 <p>这是一份复测安排，周数可随训练频率调整。无需为了提高分数增加负荷或勉强改变动作范围。若有疼痛、麻木或明显无力，先停止相关训练并寻求专业评估。</p>
 <button class="soft" id="returnSummary">返回个人总览</button>`)
 $('returnSummary').onclick=()=>overview(code)
}
