import {drawPath} from './path.mjs'
import {newStage,$,all,paintClips} from './stage.mjs'
import {newPlot} from './charts.mjs'
import {Layers2,StepBack,StepForward,Play,Pause,Repeat,Download,BookOpen,Maximize,Minimize,FileDown,ChevronDown,createElement} from 'lucide'
const icons={Layers2,StepBack,StepForward,Play,Pause,Repeat,Download,BookOpen,Maximize,Minimize,FileDown,ChevronDown}
const icon=name=>createElement(icons[name])
all('[data-icon]').forEach(el=>el.replaceWith(icon(el.dataset.icon)))
const single=!!window.SINGLE, catalog=window.BENCH
let glbURL=null
function overlay(){if(single){if(ready)drawPath(d,meta,f,selected)}else paintClips(d,f)}
let now='',d=null,meta=null,f=0,selected=-1,playing=false,looping=false,ready=false,videoErr=false,shadowStart=0,tempo=1,req=0,tracking=0
const stage=newStage(),plot=newPlot(),video=$('video')
const setText=(id,t)=>{if($(id).textContent!==t)$(id).textContent=t}
const label=i=>String(i).padStart(2,'0')
function fmt(i){const n=Math.max(0,Math.round(i/30*100));return label(Math.floor(n/6000))+':'+label(Math.floor(n/100)%60)+'.'+label(n%100)}
const waiting=new Map()
function part(key,type){
 if(single)return Promise.resolve(window.SINGLE[key][type])
 return new Promise((ok,fail)=>{
  const ref=key+'-'+type
  waiting.set(ref,ok)
  const sc=document.createElement('script')
  sc.src='资源/'+ref+'.js'
  sc.onload=()=>{sc.remove();if(waiting.has(ref)){waiting.delete(ref);fail(Error('未能解析 '+ref))}}
  sc.onerror=()=>{waiting.delete(ref);sc.remove();fail(Error('未能读取 '+ref))}
  document.body.append(sc)
 })
}
for(const type of ['data','model'])window['mount'+type[0].toUpperCase()+type.slice(1)]=(key,value)=>{
 let name=key+'-'+type
 const cb=waiting.get(name)
 if(cb){waiting.delete(name);cb(value)}
}
window.mountBench=window.mountModel
function activeRange(){return selected<0?[0,meta.n-1]:[meta.range[selected][0],meta.range[selected][2]]}
function markSelection(){
 all('#reps button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i-1===selected)))
 if(d)plot.set(meta,d,selected)
}
function setupReps(){
 const fragment=document.createDocumentFragment()
 for(let i=-1;i<meta.range.length;i++){
  const b=document.createElement('button')
  b.textContent=i<0?'全部':String(i+1)
  b.title=i<0?'播放整组':'第 '+(i+1)+' 次 · 点击从高点播放，双击看最低点'
  b.setAttribute('aria-label',i<0?'整组':'第 '+(i+1)+' 次')
  b.onclick=()=>{if(!ready)return;selected=i;markSelection();seek(i<0?0:meta.range[i][0]);start()}
  b.ondblclick=()=>{if(i>=0){pause();seek(meta.range[i][1])}}
  fragment.append(b)
 }
 $('reps').replaceChildren(fragment)
 markSelection()
}
function infoAt(i){
 const t=meta.t0+i/30
 const hint=meta.warn.find(([a,b])=>t>=a&&t<=b)
 setText('notice',hint?hint[2]:'')
}
function display(i,force=false){
 if(!d||!ready)return
 i=Math.min(meta.n-1,Math.max(0,Math.round(i)))
 if(f===i&&!force)return
 f=i
 const phase=d.phase[i]
 const view=selected>=0?meta.range[selected]:meta.range[phase-1]
 let rng=view?[view[0],view[2]]:i<meta.range[0][0]?[0,meta.range[0][0]]:[meta.range.at(-1)[2],meta.n-1]
 stage.show(f,rng);overlay()
 setText('timer',fmt(i)+' / '+fmt(meta.n-1))
 setText('leftVal',Math.round(d.degrees[i][0])+'°')
 setText('rightVal',Math.round(d.degrees[i][1])+'°')
 setText('barVal',String(Math.round(d.height[i])))
 plot.update(f);infoAt(i)
 all('#reps button').forEach((b,j)=>{b.dataset.current=String(phase>0&&phase===j)})
 $('seek').setAttribute('aria-valuetext',fmt(f)+'，'+(phase?'第 '+phase+' 次':'出杠或回架')+'，杠铃高度估计 '+Math.round(d.height[i])+' 厘米')
}
function seek(i){
 if(!ready)return
 const next=Math.min(meta.n-1,Math.max(0,Math.round(i)))
 if(selected>=0){let [a,b]=activeRange();if(next<a||next>b){selected=-1;markSelection()}}
 if(!videoErr)video.currentTime=(next+.12)/30
 shadowStart=performance.now()-next/30*1000/tempo
 display(next,true)
}
function showPlay(){
 $('play').replaceChildren(icon(playing?'Pause':'Play'))
 $('play').setAttribute('aria-label',playing?'暂停':'播放')
}
function pause(){
 playing=false;video.pause();showPlay()
 cancelAnimationFrame(req)
}
function frameStep(){
 if(!playing||!ready)return
 const [a,b]=activeRange()
 const elapsed=videoErr?(performance.now()-shadowStart)*.001*tempo:video.currentTime
 const ix=Math.floor(elapsed*30+.001)
 if(ix>=b){
  if(looping){seek(a);if(!videoErr&&video.paused)video.play().catch(()=>{})}
  else{pause();seek(b);return}
 }else if(ix>=a)display(ix)
 req=requestAnimationFrame(frameStep)
}
function start(){
 if(!ready)return
 cancelAnimationFrame(req)
 let [a,b]=activeRange()
 if(f>=b||f<a)seek(a)
 playing=true;showPlay()
 shadowStart=performance.now()-f/30*1000/tempo
 if(!videoErr){
  video.playbackRate=tempo
  video.play().catch(e=>{if(e.name!=='AbortError'&&playing)pause()})
 }
 req=requestAnimationFrame(frameStep)
}
function choose(key,rep=null){
 if(!catalog[key]||key===now)return
 const ticket=++tracking;now=key;meta=catalog[key]
 pause();selected=-1;ready=false;videoErr=false;d=null
 stage.unmount()
 $('loading').hidden=false;setText('loading','加载模型…');$('verr').hidden=true
 document.title=meta.name+' · 卧推三维回放'
 all('[data-person]').forEach(b=>b.setAttribute('aria-pressed',String(key[0]===b.dataset.person)))
 $('group').value=key[1]
 $('download').href='模型/'+meta.name+'.glb';$('download').download=meta.name+'.glb'
 $('csv').href='数据/'+meta.name+'_逐帧.csv';$('csv').download=meta.name+'_逐帧.csv'
 setupReps()
 const videoReady=new Promise(resolve=>{
  if(single){videoErr=true;resolve();return}
  video.onloadedmetadata=()=>{resolve()}
  video.onerror=()=>{if(ticket===tracking){videoErr=true;$('verr').hidden=false}resolve()}
  video.src='资源/'+key+'.mp4';video.load()
 })
 Promise.all([part(key,'data'),part(key,'model').then(stage.parse),videoReady]).then(([pack,gltf])=>{
  if(ticket!==tracking)return
  if(single){
   if(glbURL)URL.revokeObjectURL(glbURL)
   const bytes=Uint8Array.from(atob(window.SINGLE[key].model),ch=>ch.charCodeAt(0))
   glbURL=URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'}))
   $('download').href=glbURL
  }
  d=pack;stage.mount(gltf,d);plot.set(meta,d,-1);ready=true
  $('loading').hidden=true
  const target=meta.range[0],t=target[0]+Math.floor((target[1]-target[0])*.36)
  if(Number.isInteger(rep)&&rep>=0&&rep<meta.range.length){selected=rep;markSelection();seek(meta.range[rep][1])}
  else{seek(t);display(t,true)}
 }).catch(e=>{if(ticket===tracking){setText('loading','加载失败，请保留同目录的资源文件并重新打开。');console.error(e)}})
}
function step(dif){pause();seek(f+dif)}
$('play').onclick=()=>playing?pause():start()
$('prev').onclick=()=>step(-1)
$('next').onclick=()=>step(1)
$('loop').onclick=()=>{looping=!looping;$('loop').setAttribute('aria-pressed',String(looping))}
$('speed').onchange=()=>{tempo=Number($('speed').value);video.playbackRate=tempo;shadowStart=performance.now()-f/30*1000/tempo}
$('compareBones').onchange=()=>paintClips(d,f)
$('seek').oninput=e=>{pause();seek(+e.target.value)}
$('group').onchange=()=>choose(now[0]+$('group').value)
all('[data-person]').forEach(b=>b.onclick=()=>choose(b.dataset.person+$('group').value))
$('expand').onclick=()=>{
 const on=document.body.classList.toggle('large')
 $('expand').replaceChildren(icon(on?'Minimize':'Maximize'));$('expand').setAttribute('aria-label',on?'恢复双机位':'放大模型')
 setTimeout(()=>{stage.paint();overlay()},0)
}
video.onended=()=>{if(!playing)return;if(looping){seek(activeRange()[0]);start()}else{pause();display(activeRange()[1])}}
document.addEventListener('keydown',e=>{
 if(!ready||e.altKey||e.ctrlKey||e.metaKey||e.target.tagName==='SELECT')return
 if(e.code==='Space'){e.preventDefault();if(!e.repeat)$('play').click()}
 else if(e.code==='ArrowRight'||e.code==='ArrowLeft'){e.preventDefault();step(e.code==='ArrowRight'?1:-1)}
 else if(e.code==='Escape'&&document.body.classList.contains('large'))$('expand').click()
})
new ResizeObserver(()=>{if(ready)overlay()}).observe($('film'))
function openHash(){
 const [id,r]=location.hash.slice(1).split('-')
 const k=catalog[id]?id:'z1',ri=Number(r)-1
 if(k!==now){choose(k,ri)}
 else if(Number.isInteger(ri)&&ri>=0&&ri<meta.range.length&&ready){pause();selected=ri;markSelection();seek(meta.range[ri][1])}
}
if(single){
 $('report').onclick=e=>{e.preventDefault();$('help').showModal()}
 $('closeHelp').onclick=()=>$('help').close()
 $('csv').onclick=e=>{e.preventDefault();if(!d)return
  const head='帧,时间秒,杠铃高度cm,杠铃前后cm,左肘角度,右肘角度,重复序号'
  const file=[head,...d.height.map((h,i)=>[i,(i/30).toFixed(4),h,(d.pts[i][15][2]/10).toFixed(1),...d.degrees[i],d.phase[i]].join(','))].join(String.fromCharCode(10))
  const a=document.createElement('a'),u=URL.createObjectURL(new Blob([String.fromCharCode(65279),file],{type:'text/csv'}))
  a.href=u;a.download=meta.name+'_读数.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),4000)
 }
}
window.addEventListener('hashchange',openHash)
openHash()
