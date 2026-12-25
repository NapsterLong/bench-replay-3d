import {newStage,$,all,paintClips} from './stage.mjs'
import {newPlot} from './charts.mjs'
import {drawPath} from './path.mjs'
import {Layers2,StepBack,StepForward,Play,Pause,Repeat,Download,BookOpen,Maximize,Minimize,FileDown,ChevronDown,createElement} from 'lucide'
const icons={Layers2,StepBack,StepForward,Play,Pause,Repeat,Download,BookOpen,Maximize,Minimize,FileDown,ChevronDown}
const icon=name=>createElement(icons[name])
all('[data-icon]').forEach(el=>el.replaceWith(icon(el.dataset.icon)))
const catalog=window.BENCH
let key='',data=null,meta,frame=0,selected=-1,running=false,repeat=false,ready=false,speed=1,anim=0,controller,showingPath=false
let timeOrigin=0,sourceReady=false,currentBlob='',generation=0,busy=false,bufferTimer=null
const plot=newPlot(),stage=newStage(),video=$('video')
const pad=v=>String(v).padStart(2,'0')
function text(id,t){if($(id).textContent!==t)$(id).textContent=t}
function time(i){const n=Math.round(i/30*100);return pad(Math.floor(n/6000))+':'+pad(Math.floor(n/100)%60)+'.'+pad(n%100)}
function bounds(){return selected<0?[0,meta.n-1]:[meta.range[selected][0],meta.range[selected][2]]}
function reflect(){
 const hash='#'+key+(selected>=0?'-'+(selected+1):'')
 if(location.hash!==hash)history.replaceState(null,'',hash)
}
function selectAt(i){
 selected=i
 all('#reps button').forEach((b,j)=>b.setAttribute('aria-pressed',String(j-1===selected)))
 if(ready)plot.set(meta,data,selected)
 reflect()
}
function syncOverlay(){
 if(!ready||!data)return
 if(showingPath)drawPath(data,meta,frame,selected)
 else paintClips(data,frame)
}
function setPanel(show){
 showingPath=show
 $('paths').setAttribute('aria-pressed',String(show))
 $('footage').setAttribute('aria-pressed',String(!show))
 $('pathsel').hidden=$('pathplot').hidden=!show
 syncOverlay()
}
function setupReps(){
 const set=document.createDocumentFragment()
 for(let i=-1;i<meta.range.length;i++){
  let button=document.createElement('button')
  button.textContent=i<0?'全部':i+1
  button.title=i<0?'播放整组':'第 '+(i+1)+' 次 · 单击播放，双击查看最低点'
  button.setAttribute('aria-label',i<0?'整组':'第 '+(i+1)+' 次')
  button.onclick=()=>{if(!ready)return;selectAt(i);seek(i<0?0:meta.range[i][0]);start()}
  button.ondblclick=()=>{if(i<0||!ready)return;pause();selectAt(i);seek(meta.range[i][1])}
  set.append(button)
 }
 $('reps').replaceChildren(set)
}
function show(index,force=false){
 if(!ready||!data)return
 const i=Math.min(meta.n-1,Math.max(0,Math.round(index)))
 if(frame===i&&!force)return
 frame=i
 const part=data.phase[i]
 const r=selected>=0?meta.range[selected]:meta.range[part-1]
 const scope=r?[r[0],r[2]]:i<meta.range[0][0]?[0,meta.range[0][0]]:[meta.range.at(-1)[2],meta.n-1]
 stage.show(i,scope);syncOverlay()
 text('timer',time(i)+' / '+time(meta.n-1))
 text('leftVal',Math.round(data.degrees[i][0])+'°')
 text('rightVal',Math.round(data.degrees[i][1])+'°')
 text('barVal',String(Math.round(data.height[i])))
 const tm=meta.t0+i/30
 const warning=meta.warn.find(([a,b])=>tm>=a&&tm<=b)
 text('notice',warning?warning[2]:'')
 plot.update(i)
 all('#reps button').forEach((b,j)=>{const active=String(part>0&&part===j);if(b.dataset.current!==active)b.dataset.current=active})
 $('seek').setAttribute('aria-valuetext',time(i)+'，'+(part?'第 '+part+' 次':'出杠或回架')+'，杠铃高度约 '+Math.round(data.height[i])+' 厘米')
}
function seek(i){
 if(!ready)return
 const next=Math.max(0,Math.min(meta.n-1,Math.round(i)))
 if(selected>=0){let [a,b]=bounds();if(next<a||next>b)selectAt(-1)}
 if(sourceReady)video.currentTime=(next+.10)/30
 timeOrigin=performance.now()-next/30*1000/speed
 show(next,true)
}
function toggleRun(active){
 running=active
 $('play').replaceChildren(icon(active?'Pause':'Play'))
 $('play').setAttribute('aria-label',active?'暂停':'播放')
}
function pause(){
 if(anim)cancelAnimationFrame(anim)
 toggleRun(false);video.pause()
}
function animate(){
 if(!running||!ready)return
 const [a,b]=bounds()
 const secs=sourceReady?video.currentTime:(performance.now()-timeOrigin)*.001*speed
 const i=Math.floor(secs*30+.001)
 if(i>=b){
  if(repeat){seek(a);if(sourceReady&&video.paused)video.play().catch(()=>{})}
  else{pause();seek(b);return}
 }else if(i>=a)show(i)
 anim=requestAnimationFrame(animate)
}
function start(){
 if(!ready)return
 cancelAnimationFrame(anim)
 const [a,b]=bounds()
 if(frame>=b||frame<a)seek(a)
 toggleRun(true)
 timeOrigin=performance.now()-frame/30*1000/speed
 if(sourceReady){
  video.playbackRate=speed
  video.play().catch(e=>{if(e.name!=='AbortError'&&running)pause()})
 }
 anim=requestAnimationFrame(animate)
}
function showErr(t){$('verr').hidden=!t;if(t)text('verr',t)}
function prepVideo(src,seq,signal){
 sourceReady=false;busy=true
 if(currentBlob){URL.revokeObjectURL(currentBlob);currentBlob=''}
 clearTimeout(bufferTimer)
 video.onloadedmetadata=()=>{
  if(generation!==seq)return
  sourceReady=true;busy=false
  video.playbackRate=speed
  if(ready){
   video.currentTime=(frame+.1)/30
   if(running)video.play().catch(()=>pause())
  }
 }
 video.onloadeddata=()=>{if(generation===seq){clearTimeout(bufferTimer);showErr('')}}
 video.onended=()=>{if(!running||generation!==seq)return;if(repeat){seek(bounds()[0]);start()}else{pause();show(bounds()[1],true)}}
 video.onerror=async()=>{
  if(signal.aborted||seq!==generation)return
  sourceReady=false;timeOrigin=performance.now()-frame/30*1000/speed
  if(!currentBlob){
   try{
    showErr('正在重新载入双机位画面…')
    const file=await fetch(src,{signal})
    if(!file.ok||file.headers.get('Content-Type')?.includes('text/html'))throw Error()
    const content=await file.arrayBuffer()
    if(signal.aborted||seq!==generation)return
    currentBlob=URL.createObjectURL(new Blob([content],{type:'video/mp4'}))
    video.src=currentBlob;video.load();return
   }catch{}
  }
  if(!signal.aborted){busy=false;showErr('视频暂时无法播放，可继续查看三维模型。')}
 }
 showErr('')
 bufferTimer=setTimeout(()=>{if(!signal.aborted&&video.readyState<2)showErr('正在加载双机位画面…')},900)
 video.src=src;video.load()
}
async function load(url,signal,kind){
 const res=await fetch(url,{signal,credentials:'same-origin'})
 if(!res.ok||res.headers.get('content-type')?.includes('text/html'))throw Error('未能加载所选训练组')
 if(kind==='model')return stage.parse(await res.arrayBuffer())
 return res.json()
}
async function choose(id,rep=-1,again=false){
 if(!Object.hasOwn(catalog,id)||id===key&&!again)return
 controller?.abort();controller=new AbortController()
 const {signal}=controller,seq=++generation
 pause();key=id;meta=catalog[key];ready=false;data=null
 stage.unmount();$('viewer').classList.add('busy')
 $('loading').hidden=false;$('retry').hidden=true;text('loading','正在加载动作…')
 $('play').disabled=true
 text('leftVal','—');text('rightVal','—');text('barVal','—');text('notice','');text('timer','00:00.00 / '+time(meta.n-1))
 for(const name of ['sticks','skeleton','pathplot','graph','cursor']){let el=$(name);el.getContext('2d').clearRect(0,0,el.width,el.height)}
 document.title=meta.name.slice(0,-1)+' · 第 '+id[1]+' 组 · 卧推三维回放'
 all('[data-person]').forEach(b=>b.setAttribute('aria-pressed',String(id[0]===b.dataset.person)))
 $('group').value=id[1]
 const model='models/'+id+'.glb'
 $('download').href=model;$('download').download=meta.name+'.glb'
 $('csv').href='tables/'+key+'.csv';$('csv').download=meta.name+'_逐帧.csv'
 $('report').href='analysis.html#'+id
 setupReps();selectAt(Number.isInteger(rep)&&rep>=0&&rep<meta.range.length?rep:-1)
 prepVideo('recordings/'+key+'.mp4',seq,signal)
 try{
  const [readings,gltf]=await Promise.all([load('motion/'+key+'.json',signal,'data'),load(model,signal,'model')])
  if(signal.aborted||seq!==generation)return
  if(readings.pts.length!==meta.n)throw Error('采样数不同')
  data=readings;stage.mount(gltf,data);ready=true
  $('play').disabled=false;$('viewer').classList.remove('busy')
  $('loading').hidden=true;plot.set(meta,data,selected)
  const target=meta.range[0]
  seek(selected>=0?meta.range[selected][1]:target[0]+Math.floor((target[1]-target[0])*.36))
 }catch(e){
  if(signal.aborted)return
  text('loading','当前组加载失败，请重试。')
  $('retry').hidden=false
 }
}
$('play').onclick=()=>running?pause():start()
$('prev').onclick=()=>{pause();seek(frame-1)}
$('next').onclick=()=>{pause();seek(frame+1)}
$('retry').onclick=()=>choose(key,selected,true)
$('loop').onclick=()=>{repeat=!repeat;$('loop').setAttribute('aria-pressed',String(repeat))}
$('speed').onchange=()=>{speed=Number($('speed').value);video.playbackRate=speed;timeOrigin=performance.now()-frame/30*1000/speed}
$('compareBones').onchange=syncOverlay
$('seek').oninput=e=>{pause();seek(+e.target.value)}
$('group').onchange=()=>choose(key[0]+$('group').value)
all('[data-person]').forEach(b=>b.onclick=()=>choose(b.dataset.person+$('group').value))
$('paths').onclick=()=>setPanel(true)
$('footage').onclick=()=>setPanel(false)
$('expand').onclick=()=>{
 const on=document.body.classList.toggle('large'),label=on?'恢复对照':'放大模型'
 $('expand').replaceChildren(icon(on?'Minimize':'Maximize'));$('expand').setAttribute('aria-label',label);$('expand').title=label
 requestAnimationFrame(()=>{stage.paint();syncOverlay()})
}
document.addEventListener('keydown',e=>{
 if(!ready||e.altKey||e.ctrlKey||e.metaKey||e.target.tagName==='SELECT'||e.target.type==='checkbox')return
 if(e.code==='Space'){e.preventDefault();if(!e.repeat)$('play').click()}
 else if(e.code==='ArrowRight'||e.code==='ArrowLeft'){e.preventDefault();pause();seek(frame+(e.code==='ArrowRight'?1:-1))}
 else if(e.code==='Escape'&&document.body.classList.contains('large'))$('expand').click()
})
new ResizeObserver(syncOverlay).observe($('film'))
function openHash(){
 const [k,r]=location.hash.slice(1).split('-'),id=Object.hasOwn(catalog,k)?k:'z1',ii=Number(r)-1
 if(key!==id)choose(id,ii)
 else if(ready&&Number.isInteger(ii)&&ii>=0&&ii<meta.range.length){pause();selectAt(ii);seek(meta.range[ii][1])}
}
window.addEventListener('hashchange',openHash)
openHash()
