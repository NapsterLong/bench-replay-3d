import {gunzipSync} from 'three/addons/libs/fflate.module.js'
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
const sq=C.code==='s';const stage3d=stage({lift:true,labels:C.muscles,maxSignal:C.maxSignal})
let key,meta,d,rep,f=0,token=0,playing=false,ready=false,loop=true,whole=false,scenario=0,solo=-1
let mode=$('stagewrap').dataset.mode,tab='coach',movie='',unavailable=false,t0=0,raf=0
const severity=['n','g','r'],states=['暂不判','符合','复核']
const phaseName=()=>f<meta.reps[0].lo?'出杠':f>meta.reps.at(-1).hi?'回架':f===rep.b?'最低点':f===rep.lo||f===rep.hi?'高点':f<rep.b?'下放':'起身'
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
  demandFilm()
  live()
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
 $('readouts').innerHTML=['杠心高度','左膝屈角','右膝屈角','躯干前倾','杠身倾角'].map((label,i)=>
   `<div><span>${label}</span><b id="stat${i}">–</b><span>${i===0?'cm':'°'}</span></div>`).join('')
 $('musclelist').innerHTML=C.muscles.map((s,j)=>`<button data-muscle="${j}" aria-pressed="false">
 <div><b>${s}</b><small>${C.labels[j]}</small></div>${[0,1].map(i=>
 `<div id="m${j}${i}" class="mcell"><span></span><i class="track"><i class="fill"></i></i><small></small></div>`).join('')}</button>`).join('')
 for(const b of all('[data-muscle]'))b.onclick=()=>setSolo(solo===+b.dataset.muscle?-1:+b.dataset.muscle)
}
function setSolo(id){
 solo=id
 for(const b of all('[data-muscle]'))check(b,solo===+b.dataset.muscle)
 if(solo!==-1){
  if(mode==='film')setMode('model')
  $('muscles').checked=true
  stage3d.preset(solo===2?'foot':solo===3?'rear':'close')
 }
 stage3d.highlight(solo)
}
function changeScenario(id){
 scenario=id
 for(const b of all('[data-sc]'))check(b,+b.dataset.sc===id)
 text('momentText',id===0?'假设双侧各承受一半杠重。髋、膝两行是杠铃竖直载荷在关节产生的外力矩绝对值，按每千克总杠重归一化。其余两行是运动角度。':'这里只改变两侧分担的假设，实际分配未知。几何角度、动作评分和复核标色不变。')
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
 const measures=[fix(d.height[f]),...d.degrees[f].map(n=>d.blocked[f]?'—':fix(n,0)),fix(d.trunk[f],0),d.badTilt[f]?'—':fix(Math.abs(d.tilt[f]))]
 measures.forEach((s,j)=>text('stat'+j,s))
 if(mode!=='model'){
  text('cam1','机位 1 · '+fix(d.original[f][0],2)+' s')
  text('cam2','机位 2 · '+fix(d.original[f][1],2)+' s')
  paintClips(d,f)
 }
 if(tab==='map'){
  const role=d.blocked[f]?'当前估计对参数敏感，先核对实拍。':f>=rep.zone[0]&&f<=rep.zone[1]?'低位换向 · 杠铃短暂停留不代表肌肉放松。':sq?(f<rep.b?'下蹲时观察髋膝配合，髋、膝伸肌通常参与控制下放。':'起身时髋膝共同伸展，重点观察臀部与股四头肌对应的动作。'):(f<rep.b?'下放时髋部向后，关注臀部和大腿后侧对应的屈髋过程。':'站起时髋部回到支撑上方，观察髋伸展与躯干的配合。')
  text('phaseFunction',role)
  historyPlot()
  for(let j=0;j<C.muscles.length;j++)for(let i=0;i<2;i++){
   const val=d.moments[scenario][f][j][i],state=d.state[f][j][i],cell=$('m'+j+i)
   const code=val<0&&state===1?0:state
   cell.className='mcell '+severity[code]
   cell.firstChild.textContent=val<0||inactive?'—':fix(val,j%2?0:2)+(j%2?'°':'')
   cell.querySelector('.fill').style.width=(val<0||inactive?0:Math.min(100,val/C.maxSignal[j]*100))+'%'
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
 text('which',`第 ${r.num} 次 · 质量分`)
 text('quality',r.status==='常规'?'常规复核':r.status)
 $('quality').className=r.status==='常规'?'':'uncertain'
 text('band',`扰动范围 ${r.band.join('–')} 分 · 组均 ${fix(meta.avg)}`)
 const extra=`<button id="gofocus">看对照 </button>`
 const err=r.warn.length?`<div class="warning">${r.warn.map(escaped).join(' ')}${r.aided?'仅按可见部分计分，排除在组均分外。':''}</div>`:''
 const checks=r.quality.filter(m=>m.alert||m.key===r.focus)
 $('coach').innerHTML=err+line(r.aided?'可见的动作表现':'做得好的地方',r.good[0],'CircleCheck','toneG')+
  line(r.headline,r.check,'ScanSearch',metric.alert?'toneR':'toneN',extra)+
  line('下一次怎么调',r.cue,'Lightbulb','toneG','','cue')+
  (checks.length>1?`<div class="quick">${checks.map(m=>`<button data-check="${m.key}" aria-pressed="${m.key===r.focus}">${m.label}</button>`).join('')}</div>`:'')+
  `<p class="footnote">${escaped(r.target)}</p>`
 $('gofocus').onclick=()=>showEvidence(metric)
 for(const b of all('[data-check]'))b.onclick=()=>showEvidence(r.quality.find(q=>q.key===b.dataset.check))
 text('match',r.target)
 $('phaseEvidence').textContent=sq?`髋膝高差 ${fix(r.depth)} cm　低位 ${fix(r.lowTime,2)} 秒`:`髋后移 ${fix(r.back)} cm　后段屈膝 ${fix((r.travel[0]+r.travel[1])/2)}°`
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
 stage3d.preset(['side','level','drift','path'].includes(q.key)?'foot':['stack','rise','near','late','hinge'].includes(q.key)?'side':'close')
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
 const movieLink=online?'lower/movies/'+meta.uid+'.mp4':'视频/'+meta.name+'_肌群复盘.mp4'
 for(const item of all('[data-movie]'))item.href=movieLink
 for(const anchor of all('.liftsbar a:not([aria-current])'))anchor.href=anchor.getAttribute('href').split('#')[0]+'#'+key[0]+'1-1'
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
 video.play().catch(e=>{if(e.name!=='AbortError'&&playing){movieReset();$('vidError').hidden=false;t0=performance.now()-f/30*1000/video.playbackRate}})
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
 text('subsets',`${person().name} · 视频 ${meta.i} · 第 ${key[1]} 组 · ${meta.reps.length} 次，均分 ${fix(meta.avg)}${meta.reps.some(r=>r.aided)?'，已剔除保护待核次数':''}。选择一行定位到该次。`)
 $('table').innerHTML=`<table><thead><tr>${['次数','质量分','重算范围','下放','起身','行程','底部膝屈 · 左 / 右','本次重点','回放'].map(t=>'<th>'+t+'</th>').join('')}</tr></thead>
 <tbody>${meta.reps.map(r=>`<tr data-row="${r.num}"><td>第 ${r.num} 次</td><td><span class="key ${r.aided?'n':r.events.length?'r':'g'}">${r.score}${r.aided?' *':''}</span></td>
 <td>${r.band.join('–')}</td><td>${fix(r.down,2)} s</td><td>${fix(r.up,2)} s</td><td>${fix(r.span)} cm</td><td>${r.knee.map(n=>fix(n)+'°').join(' / ')}</td><td>${escaped(r.headline)}</td>
 <td><button>定位 </button></td></tr>`).join('')}</tbody></table>`
 for(const tr of all('[data-row]'))tr.onclick=()=>{const n=+tr.dataset.row;jump(n,meta.reps[n-1].seek);$('player').scrollIntoView({block:'center'})}
}
let request=null,waitingVideo=false
const online=!$('local-z1-motion')
const pathFor=(kind,k=key)=>'lower/'+kind+'/'+C.sets[k].uid+({models:'.glb',motion:'.json',films:'.mp4',tables:'.csv'}[kind])+(kind==='films'?'':'.bin')
const assetKey=(k,type)=>k+'-'+type
function movieReset(){
 video.onloadedmetadata=video.onerror=video.oncanplay=null
 video.pause();video.removeAttribute('src');video.load()
 if(movie)URL.revokeObjectURL(movie)
 movie='';waitingVideo=false;unavailable=true
 $('vidError').hidden=true;$('filmLoading').hidden=true
}
async function get(url,signal,kind){
 let response
 for(let attempt=0;attempt<2;attempt++){
  try{
   response=await fetch(url,{signal,credentials:'same-origin'})
   if(response.status<500||attempt)break
  }catch(error){if(signal.aborted||attempt)throw error}
  await new Promise(resolve=>setTimeout(resolve,280))
  if(signal.aborted)throw new DOMException('Cancelled','AbortError')
 }
 if(!response.ok||response.headers.get('content-type')?.includes('text/html'))throw Error('资源加载失败 '+url)
 if(url.endsWith('.bin')){
  const wire=new Uint8Array(await response.arrayBuffer())
  const raw=wire[0]===31&&wire[1]===139?gunzipSync(wire):wire
  if(kind==='json')return JSON.parse(new TextDecoder().decode(raw))
  return raw.byteOffset||raw.byteLength!==raw.buffer.byteLength?raw.slice().buffer:raw.buffer
 }
 return kind==='json'?response.json():response.arrayBuffer()
}
async function demandFilm(){
 if(!ready||mode==='model'||waitingVideo||movie)return
 const id=token,signal=request.signal
 waitingVideo=true;$('filmLoading').hidden=false;$('vidError').hidden=true
 const fail=()=>{
  if(id!==token)return
  if(!unavailable)t0=performance.now()-f/30*1000/video.playbackRate
  movieReset();$('vidError').hidden=false
 }
 try{
  const bytes=online?await get(pathFor('films'),signal):embedded(assetKey(key,'movie'))
  if(id!==token)return
  movie=URL.createObjectURL(new Blob([bytes],{type:'video/mp4'}))
  video.onerror=fail
  video.onloadedmetadata=()=>{
   if(id!==token)return
   video.currentTime=(f+.12)/30
  }
  video.oncanplay=()=>{
   if(id!==token||!waitingVideo)return
   waitingVideo=false;unavailable=false
   $('filmLoading').hidden=true
   if(Math.abs(video.currentTime*30-f)>.6)video.currentTime=(f+.12)/30
   if(playing)playVideo()
   paintClips(d,f)
  }
  video.src=movie;video.load()
  video.defaultPlaybackRate=video.playbackRate=+$('rate').value
 }catch(e){if(!signal.aborted)fail()}
}
function groupOptions(k){
 const choices=keys.filter(id=>id[0]===k[0])
 $('set').innerHTML=choices.map(id=>`<option value="${id[1]}">第 ${id[1]} 组 · 视频 ${String(C.sets[id].i).padStart(2,'0')}</option>`).join('')
 $('set').value=k[1]
}
async function choose(k,n=1,focus=false){
 if(!Object.hasOwn(C.sets,k))k=keys[0]
 if(!Number.isInteger(n)||n<1||n>C.sets[k].reps.length)n=1
 if(ready&&key===k){jump(n,focus?meta.reps[n-1].seek:null);return}
 request?.abort();request=new AbortController()
 const {signal}=request,ticket=++token
 pause();ready=false;whole=false;key=k;meta=C.sets[k];d=null
 movieReset()
 $('busy').hidden=false
 $('busy').replaceChildren(document.createTextNode('正在载入 '+meta.athlete+' 第 '+meta.set+' 组…'))
 groupOptions(k)
 for(const button of all('[data-person]'))check(button,button.dataset.person===k[0])
 $('reps').replaceChildren()
 $('player').setAttribute('aria-busy','true')
 for(const p of ['coach','map','plan','table','scoreline'])$(p).inert=true
 $('which').textContent='正在加载';$('score').textContent='…'
 text('quality','');text('band','');text('subsets','')
 try{
  stage3d.clear()
  if(ticket>1)await new Promise(resolve=>setTimeout(resolve,60))
  if(signal.aborted||ticket!==token)return
  const [next,raw]=online?await Promise.all([get(pathFor('motion',k),signal,'json'),get(pathFor('models',k),signal)]):
       [load(k+'-motion'),embedded(k+'-model').slice().buffer]
  if(ticket!==token)return
  if(next.pts.length!==meta.n||next.state.length!==meta.n||!next.moments)throw Error('逐帧数据不完整')
  const gltf=await stage3d.parse(raw)
  if(ticket!==token)return
  d=next;rep=meta.reps[n-1];f=focus?rep.seek:rep.b
  renderSet()
  stage3d.mount(gltf,d,f,rep)
  ready=true;selectRep(rep);seek(f)
  $('busy').hidden=true
  document.title=meta.athlete+' · '+C.name+'第 '+meta.set+' 组'
  $('player').setAttribute('aria-busy','false')
  $('plateControl').hidden=meta.i<=2
  for(const p of ['coach','map','plan','table','scoreline'])$(p).inert=false
  demandFilm()
 }catch(e){
  if(ticket!==token||signal.aborted)return
  ready=false
  $('busy').innerHTML='<div class="loadfailed">这组暂时未能载入。<button class="soft" id="reloadGroup">重试</button></div>'
  $('reloadGroup').onclick=()=>choose(k,n,focus)
  text('which','该组未载入')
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
  <p>${r.explanation}</p><span>满分 ${r.good<r.poor?'≤':'≥'} ${r.good}${r.unit}　 零分 ${r.good<r.poor?'≥':'≤'} ${r.poor}${r.unit}　 复核 ${r.good<r.poor?'≥':'≤'} ${r.signal}${r.unit}</span></div>`).join('')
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
 <p>视频 ${meta.i} · ${meta.plate} · 估计站距 ${fix(meta.feet)} cm · 估计握距 ${fix(meta.span)} cm</p>
 <p>底部左 / 右膝屈 ${rep.knee.map(n=>fix(n)+'°').join(' / ')}，左 / 右髋屈 ${rep.hip.map(n=>fix(n)+'°').join(' / ')}。${sq?'髋相对膝高差 '+fix(rep.depth)+' cm。':'髋部向后约 '+fix(rep.back)+' cm。'}低位区间 ${fix(rep.lowTime,2)} 秒。</p>
 <p>最低点在原片机位 1 的 ${fix(rep.times[0],2)} 秒、机位 2 的 ${fix(rep.times[1],2)} 秒。</p>
 ${rep.warn.length?'<div class="warning">'+rep.warn.map(escaped).join('。')+'</div>':''}
 <small>十种拟合下的分数</small><div class="quick">${C.variants.map((n,i)=>`<span>${n}　<b>${rep.variants[i]}</b></span>`).join('　')}</div>
 ${list}<p>原模型与九种扰动的差异反映模型参数敏感性，不能代表全部误差。单次分数不代表力量水平。</p>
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
 <p>每个数字是一次技术评分。浅红色表示出现需要复核的动作，点击数字即可回放。</p>
 ${groups.map(k=>`<div class="summarygroup"><b>第 ${k[1]} 组</b>${C.sets[k].reps.map(r=>`<button class="${r.events.length?'red':''}" data-link="${k}-${r.num}"><small>${r.num} 次</small>${r.score}${r.aided?'*':''}</button>`).join('')}</div>`).join('')}
 <div class="quick"><button id="groupPlan">${glyph('Route')} 查看三周复测计划和组间数据</button></div>
 <h3>哪些现象值得持续观察</h3>
 ${p.alerts.map(item=>`<div class="howrow"><b>${item.label}　${item.n} / ${item.total} 次，涉及 ${item.groups} 组</b>
 <p>${item.direction}${item.explain}</p><p>${item.plan}</p>
 <div class="quick">${item.clips.map(([k,i])=>`<button data-link="${k}-${i}">${k[1]} 组 · ${i} 次</button>`).join('')}</div></div>`).join('')}
 <h3>组末速度变化</h3>
 <p>${p.comparable} 组末次可比较，其中 ${p.slower} 组末次起身耗时比前半组中位数增加至少 25%。这个界线仅作检索，不扣分，也不能确认原因是疲劳。</p>
 <p>建议在接下来的两到三次训练中，保持机位、握距、训练目的与可控负荷一致，每次只改一项条件。先比较同一人相近负荷的录像，不能把当日表现推断为长期体态问题。</p>`)
 $('groupPlan').onclick=()=>planView(code)
 for(const b of all('[data-tabperson]'))b.onclick=()=>overview(b.dataset.tabperson)
 for(const b of all('[data-link]'))b.onclick=()=>{
   const [k,n]=b.dataset.link.split('-')
   dialog.close();tabs('coach');choose(k,+n,true)
   $('player').scrollIntoView({block:'center'})
 }
}
async function saveFile(id,address,mime,name){
 const a=document.createElement('a')
 let url=address
 if(!online)url=objectURL(id,mime)
 else if(address.endsWith('.bin')){
  try{
   const decoded=await get(address,new AbortController().signal)
   url=URL.createObjectURL(new Blob([decoded],{type:mime}))
  }catch{
   const el=$('dbody').querySelector('.file-error')||document.createElement('p')
   el.className='file-error';el.setAttribute('role','alert')
   el.textContent='文件未载入，请再次点击下载。'
   $('dbody').prepend(el);return
  }
 }
 a.href=url
 a.download=name;document.body.append(a);a.click();a.remove()
 if(url.startsWith('blob:'))setTimeout(()=>URL.revokeObjectURL(url),30000)
}
function exportCsv(){saveFile('details','lower/scores.csv','text/csv;charset=utf-8','117次动作评分与建议.csv')}
function exports(){
 if(!ready)return
 const action=(id,title,ico)=>`<button class="download" id="${id}">${glyph(ico)}<span>${escaped(title)}</span>${glyph('Download')}</button>`
 modal('报告与下载',`<h3>${pp(key,rep)} · 视频 ${meta.i}</h3>
 ${action('downloadModel','整组动态肌群动画 · GLB','Box')}
 ${action('singleCsv','逐帧坐标与肌群提示 · CSV','Activity')}
 ${action('singleFilm','双机位同步实拍 · MP4','ListVideo')}
 <div class="quick"><a id="filmReview" rel="noopener" target="_blank">直接打开本组分析视频</a></div>
 <h3>深蹲与罗马尼亚硬拉</h3>
 ${action('fullScore','117 次动作评分与改善建议 · CSV','ClipboardList')}
 ${action('detailCsv','702 项评分明细 · CSV','FileDown')}
 <div class="quick"><a href="${reportPath()}" rel="noopener" target="_blank">打开${C.name}逐次报告</a><a href="${methodPath()}" target="_blank" rel="noopener">查看精度说明</a><a href="${online?'lower/review.html':'打开训练复盘.html'}" target="_blank" rel="noopener">15 组总览与速览</a></div>
 <p>模型包含整组动作、四组双侧肌群的形变与标色。请使用支持节点动画和变形目标的 glTF 播放器。网页中的亮度和曲线为估算提示，未测量实际肌力。</p>
 <p>内容含训练者姓名和周围人员画面，转载前请征得相关人员同意。</p>`)
 $('downloadModel').onclick=()=>saveFile(key+'-model',pathFor('models'),'model/gltf-binary',meta.name+'.glb')
 $('singleCsv').onclick=()=>saveFile(key+'-table',pathFor('tables'),'text/csv;charset=utf-8',meta.name+'_逐帧.csv')
 $('filmReview').href=online?'lower/movies/'+meta.uid+'.mp4':'视频/'+meta.name+'_肌群复盘.mp4'
 $('singleFilm').onclick=()=>saveFile(key+'-movie',pathFor('films'),'video/mp4',meta.name+'_同步实拍.mp4')
 $('fullScore').onclick=exportCsv
 $('detailCsv').onclick=()=>saveFile('items','lower/itemized.csv','text/csv;charset=utf-8','702项评分明细.csv')
}
function reportPath(){return online?'lower/'+C.code+'-report.pdf':C.name+'_逐次复盘.pdf'}
function methodPath(){return online?'lower/method.html':'建模与精度说明.html'}
function planView(code){
 const p=C.people[code]
 modal(p.name+' · '+C.name+'复测计划',`<h3>跨组观察</h3>
 ${p.observations.map(note=>`<p>${escaped(note)}</p>`).join('')}
 <div class="tablewrap"><table><thead><tr><th>组</th><th>次数</th><th>站距</th><th>行程</th><th>膝屈</th><th>${sq?'髋膝高差':'后段屈膝'}</th><th>${sq?'低位停留':'髋后移'}</th><th>均分</th></tr></thead>
 <tbody>${p.comparison.map(row=>`<tr><td>${row.group}</td><td>${row.count}</td><td>${row.feet} cm</td><td>${fix(row.span)} cm</td><td>${fix(row.knee)}°</td><td>${sq?fix(row.depth)+' cm':fix(row.late)+'°'}</td><td>${sq?row.hold+' s':row.back+' cm'}</td><td>${fix(row.score)}</td></tr>`).join('')}</tbody></table></div>
 <p><small>关键读数取每组的中位数。站距按双踝间距估计。${sq?'髋膝高差为髋中心高度减膝中心高度，负值表示髋较低。低位停留指杠铃在最低点上方 1.5 cm 内的时间。':'后段屈膝指下放到全程 28% 后，双膝至底部平均继续屈曲的角度。'}</small></p>
 ${p.steps.map(([step,copy])=>`<div class="howrow"><b>${step}</b><p>${copy}</p></div>`).join('')}
 <p>周数按实际训练频率调整。不要为了分数强行加重或扩大幅度。如果出现疼痛、麻木或明显无力，请先暂停并咨询专业人员。</p>
 <button class="soft" id="returnSummary">返回个人总览</button>`)
 $('returnSummary').onclick=()=>overview(code)
}


function init(){
 $('people').innerHTML=Object.entries(C.people).map(([code,person])=>`<button data-person="${code}">${escaped(person.name)}</button>`).join('')
 $('retryFilm').onclick=demandFilm
 metrics();changeScenario(0)
 for(const b of all('[data-person]'))b.onclick=()=>{const x=b.dataset.person;choose(C.sets[x+key[1]]?x+key[1]:x+'1')}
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
  if(Object.hasOwn(C.sets,k)){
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
 const [c,w,h]=target, step=h/4
 const {lo,hi,b}=rep
 const x=i=>82+(w-88)*(i-lo)/(hi-lo)
 const stage=d.moments[scenario]
 const right='#7256ac',left='#03825f'
 c.lineCap='round';c.lineJoin='round'
 c.textBaseline='middle'
 for(let j=0;j<C.muscles.length;j++){
  const start=j*step+4
  let max=.05
  for(let i=lo;i<=hi;i++)max=Math.max(max,...stage[i][j])
  max=Math.ceil(max*10)/10
  const y=t=>start+(step-13)*(1-t/max)
  c.fillStyle='#f3f6f5';c.fillRect(82,start,w-88,step-13)
  c.fillStyle='#253d34';c.font='600 12px "PingFang SC",sans-serif'
  c.fillText(C.muscles[j],0,start+step*.26)
  c.fillStyle='#61706a';c.font='11px "Helvetica Neue",sans-serif'
  c.fillText('0 – '+fix(max,j%2?0:1)+C.units[j],0,start+step*.26+17)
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
 text('angular',`最低点左 / 右髋屈 ${fmtPair(rep.hip)}，膝屈 ${fmtPair(rep.knee)}。低位区间 ${fix(rep.lowTime,2)} 秒。`)

}
