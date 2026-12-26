let request=null,waitingVideo=false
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
  }catch(error){
   if(signal.aborted||attempt)throw error
  }
  await new Promise(resolve=>setTimeout(resolve,280))
  if(signal.aborted)throw new DOMException('Cancelled','AbortError')
 }
 if(!response.ok||response.headers.get('content-type')?.includes('text/html'))
   throw Error('资源加载失败 '+url)
 return kind==='json'?response.json():response.arrayBuffer()
}
async function demandFilm(){
 if(!ready||mode==='model'||waitingVideo||movie)return
 const id=token,signal=request.signal
 waitingVideo=true
 $('filmLoading').hidden=false;$('vidError').hidden=true
 const fail=()=>{
  if(id!==token)return
  if(!unavailable)t0=performance.now()-f/30*1000/video.playbackRate
  movieReset()
  $('vidError').hidden=false
 }
 try{
  const bytes=await get('recordings/'+key+'.mp4',signal)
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
function linkSet(){
 const fragment='#'+key+'-'+rep.num
 $('classicLink').href='classic.html'+fragment
 $('previousMethod').href='analysis.html#'+key
}
async function choose(k,n=1,focus=false){
 if(!Object.hasOwn(C.sets,k))k=keys[0]
 if(!Number.isInteger(n)||n<1||n>C.sets[k].reps.length)n=1
 if(ready&&key===k){jump(n,focus?meta.reps[n-1].seek:null);return}
 request?.abort()
 request=new AbortController()
 const {signal}=request,ticket=++token
 pause();ready=false;whole=false;key=k;meta=C.sets[k];d=null
 movieReset()
 $('busy').hidden=false
 $('busy').replaceChildren(document.createTextNode('正在载入 '+meta.name+' 的三维动作…'))
 $('set').value=k[1]
 for(const button of all('[data-person]'))check(button,button.dataset.person===k[0])
 $('reps').replaceChildren()
 $('player').setAttribute('aria-busy','true')
 for(const p of ['coach','map','plan','table','scoreline'])$(p).inert=true
 $('which').textContent='正在加载'
 $('score').textContent='…'
 text('quality','');text('band','');text('subsets','')
 try{
  stage3d.clear()
  if(ticket>1)await new Promise(resolve=>setTimeout(resolve,65))
  if(signal.aborted||ticket!==token)return
  const [next,raw]=await Promise.all([
   get('motion/'+k+'.json?v=110',signal,'json'),
   get('muscle/'+k+'.glb',signal)])
  if(ticket!==token)return
  if(next.pts.length!==meta.n||next.state.length!==meta.n||!next.moments)throw Error('逐帧数据不完整')
  const gltf=await stage3d.parse(raw)
  if(ticket!==token)return
  next.person=k[0];d=next;rep=meta.reps[n-1]
  f=focus?rep.seek:rep.b
  renderSet()
  stage3d.mount(gltf,d,f,rep)
  ready=true;selectRep(rep);seek(f)
  $('busy').hidden=true
  document.title=meta.name+' · 卧推复盘与肌群分析'
  $('player').setAttribute('aria-busy','false')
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
