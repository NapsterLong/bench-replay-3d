import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
export const $=s=>document.getElementById(s)
export const all=s=>[...document.querySelectorAll(s)]
export function ctxFor(el){
 const w=el.clientWidth,h=el.clientHeight,r=Math.min(2,devicePixelRatio||1)
 if(!w||!h)return null
 if(el.width!==Math.round(w*r)||el.height!==Math.round(h*r)){
  el.width=Math.round(w*r);el.height=Math.round(h*r)
 }
 const ctx=el.getContext('2d')
 ctx.setTransform(r,0,0,r,0,0);ctx.clearRect(0,0,w,h)
 return [ctx,w,h]
}
function line(c,pts,color,width,alpha=1,round=true){
 if(pts.length<2)return
 c.beginPath();c.globalAlpha=alpha;c.strokeStyle=color;c.lineWidth=width;c.lineJoin='round';c.lineCap=round?'round':'butt'
 pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y))
 c.stroke();c.globalAlpha=1
}
function dot(c,[x,y],col,r,border=1.2){
 c.beginPath();c.fillStyle=col;c.arc(x,y,r,0,Math.PI*2);c.fill()
 if(border){c.lineWidth=border;c.strokeStyle='#ffffff';c.stroke()}
}
const theme=['#e78122','#049a8e']
function bones(c,P,unit,full,overlay=false){
 const [l,r]=theme
 if(full){
  let middle=[(P[0][0]+P[1][0])/2,(P[0][1]+P[1][1])/2]
  if(!overlay){
   line(c,[P[14],middle],'#3e565d',2.3*unit)
   dot(c,P[14],'#73888c',9*unit,1.3*unit)
  }
  for(let seg of [[0,1],[6,7],[0,6],[1,7]]){
   line(c,seg.map(i=>P[i]),'#f8ffff',1.6*unit,.83)
   line(c,seg.map(i=>P[i]),'#466269',1.1*unit,.78)
  }
 }
 for(let s of [0,1]){
  let legs=[P[6+s],P[8+s],P[10+s]]
  let arm=[P[s],P[s+2],P[s+4],P[s+12]]
  if(full){
   line(c,legs,'#ffffff',4*unit,.84)
   line(c,legs,theme[s],2.55*unit,.94)
   legs.forEach(p=>dot(c,p,theme[s],3.4*unit,unit))
  }
  line(c,arm,'#fff',4.4*unit,.87)
  line(c,arm,theme[s],2.7*unit,.98)
  arm.forEach((p,i)=>dot(c,p,theme[s],(i==1?5:i==2?4.2:3)*unit,1*unit))
 }
 if(overlay){
  line(c,[P[16],P[17]],'#fbf4a3',2.1*unit)
  for(let i of [15,16,17,18,19])dot(c,P[i],'#f8d74f',3.6*unit,.8*unit)
 }
}
export function paintClips(data,f){
 const loc=ctxFor($('sticks'));if(!loc||!$('compareBones').checked||!data)return
 const [c,w,h]=loc
 for(let i=0;i<2;i++){
  c.save()
  c.beginPath();c.rect(i*w/2,0,w/2,h);c.clip()
  let p=(i===0?data.v1:data.v2)[f]
  let projected=p.map(([x,y])=>[(x+720*i)*w/1440,y*h/960])
  bones(c,projected,Math.max(.6,w/745),true,true)
  c.restore()
 }
}
export function newStage(){
 const host=$('render'),scene=new T.Scene(),camera=new T.PerspectiveCamera(21,1,.03,55)
 const canvas=$('skeleton')
 let renderer=null,mesh=null,anim=null,act=null,frame=0,source=null,range=null,currentView='free',ignore=false
 const loader=new GLTFLoader()
 const tripod=V(0,.585,-.38)
 let gl= document.createElement('canvas')
 let context=null
 try{context=gl.getContext('webgl2',{antialias:true,alpha:true,preserveDrawingBuffer:false})
 if(context){
  renderer=new T.WebGLRenderer({canvas:gl,context,antialias:true,alpha:true})
  renderer.setClearColor(0,0)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2))
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap
  renderer.toneMapping=T.NeutralToneMapping;renderer.toneMappingExposure=1.0
  host.appendChild(renderer.domElement)
  const pmrem=new T.PMREMGenerator(renderer)
  const room=new RoomEnvironment()
  scene.environment=pmrem.fromScene(room,.035).texture
  scene.environmentIntensity=.68
  pmrem.dispose();room.dispose()
 }
 }catch(e){renderer=null}
 if(!renderer){$('message').textContent='当前设备使用三维骨架模式';$('human').disabled=true;$('rack').disabled=true}
 const controls=new OrbitControls(camera,host)
 controls.target.copy(tripod);controls.enableDamping=false;controls.enablePan=true;controls.zoomSpeed=.76
 controls.minDistance=.68;controls.maxDistance=12;controls.maxPolarAngle=Math.PI*.58;controls.rotateSpeed=.75
 const key=new T.DirectionalLight(0xfffaf1,2.1)
 key.position.set(2.1,4.6,-1.2);key.castShadow=true
 Object.assign(key.shadow.camera,{left:-2.15,right:2.15,top:2,bottom:-2,near:.25,far:9})
 key.shadow.mapSize.set(1536,1536);key.shadow.bias=-.00017;key.shadow.normalBias=.0028;key.shadow.radius=3
 const fill=new T.DirectionalLight(0xe4f3ff,.75);fill.position.set(-1.9,2,2.2)
 scene.add(key,fill,new T.HemisphereLight(0xffffff,0xf2ede5,.68))
 const pad=new T.Mesh(new T.PlaneGeometry(40,40),new T.ShadowMaterial({color:0x393337,opacity:.18}))
 pad.rotation.x=-Math.PI/2;pad.receiveShadow=true;scene.add(pad)
 const grid=new T.GridHelper(40,120,0x7b7d85,0x7b7d85);grid.material.opacity=.18;grid.material.transparent=true;grid.position.y=.0007;grid.material.depthWrite=false
 scene.add(grid)
 scene.fog=new T.Fog(0xe7e6e9,7.9,12.9)
 // Contact shading is visual only. Ground coordinates use the fitted floor.
 const tex=document.createElement('canvas');tex.width=tex.height=128
 const cx=tex.getContext('2d'),g=cx.createRadialGradient(64,64,0,64,64,64)
 g.addColorStop(0,'rgba(28,23,31,.48)');g.addColorStop(.6,'rgba(55,48,57,.22)');g.addColorStop(1,'rgba(62,52,64,0)')
 cx.fillStyle=g;cx.fillRect(0,0,128,128)
 const shadowtex=new T.CanvasTexture(tex)
 const blob=(x,z,w,d,opacity)=>{
  let sh=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:shadowtex,depthWrite:false,transparent:true,opacity}))
  sh.rotation.x=-Math.PI/2;sh.position.set(x,.001,z);scene.add(sh);return sh
 }
 let ground=[blob(0,-.31,2.25,2.85,.57),blob(0,-.14,1.7,1.69,.4)]
 let feet=[blob(0,0,.30,.4,.75),blob(0,0,.30,.4,.75)]
 function project(p){
  const u=V(...p).multiplyScalar(.001).project(camera)
  return [(u.x+1)*host.clientWidth/2, (1-u.y)*host.clientHeight/2]
 }
 function paint(){
  if(!host.clientHeight||!source)return
  let P=source.pts[frame]
  if(!P)return
  camera.updateMatrixWorld()
  let overlay=ctxFor(canvas);if(!overlay)return
  let [c,w,h]=overlay,pp=P.map(project)
  let unit=Math.max(.69,Math.min(1.4,w/830,h/465))
  if(renderer&&mesh){
   mesh.traverse(obj=>{const cat=obj.userData.group;if(cat)obj.visible=cat==='rack'?$('rack').checked:cat==='body'?$('human').checked:true})
   ground.forEach(o=>o.visible=$('rack').checked)
   feet.forEach((o,idx)=>{o.visible=$('human').checked;o.position.x=P[10+idx][0]*.001;o.position.z=P[10+idx][2]*.001-.06})
   renderer.render(scene,camera)
  }
  if($('trail').checked){
   let [a,b]=range||[0,source.pts.length-1],q=[]
   for(let i=a;i<=b;i++)q.push(project(source.pts[i][15]))
   line(c,q,'#fff',3.9*unit,.76);line(c,q,'#008c83',2.2*unit,.98)
   dot(c,pp[15],'#007d75',4.1*unit)
  }
  if(!renderer){
   line(c,[pp[16],pp[17]],'#414951',6*unit)
   for(let j=18;j<20;j++)dot(c,pp[j],'#667481',9*unit)

  }
  if($('bones').checked||!renderer)bones(c,pp,unit,!$('human').checked||!renderer)
 }
 controls.addEventListener('change',()=>{if(!ignore)paint()})
 controls.addEventListener('start',()=>{if(!ignore){currentView='free';activate()}})
 function activate(){for(let node of all('[data-v]'))node.setAttribute('aria-pressed',String(node.dataset.v===currentView))}
 function preset(view='free'){
  ignore=true
  currentView=view;activate()
  const angles={free:[.585,.311,-.817],side:[1,.001,0],foot:[0,.03,-1],top:[.000001,1,-.0001]}
  let dir=V(...angles[view]).normalize(),ratio=camera.aspect
  let hgt=view==='top'?2.45:view==='foot'?2.00:view==='side'?2.04:2.29
  let wid=view==='side'?2.32:view==='foot'?2.75:view==='top'?2.58:2.73
  let distance=Math.max(hgt,wid/ratio)/2/Math.tan(camera.fov*Math.PI/360)
  controls.target.copy(tripod);controls.target.y=.634
  if(view==='side'){controls.target.z=-.48;controls.target.y=.73}
  if(view==='foot')controls.target.y=.70
  camera.position.copy(controls.target).addScaledVector(dir,distance)
  controls.update();ignore=false
  paint()
 }
 function resize(){
  if(host.clientWidth<1||host.clientHeight<1)return
  const old=camera.aspect
  camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix()
  if(renderer)renderer.setSize(host.clientWidth,host.clientHeight)
  if((old<1.36)!=(camera.aspect<1.36))preset(currentView);else paint()
 }
 function unmount(){
  if(mesh){
   anim?.stopAllAction();anim?.uncacheRoot(mesh)
   mesh.traverse(obj=>{if(obj.isMesh){obj.geometry.dispose();if(Array.isArray(obj.material))obj.material.forEach(m=>m.dispose());else obj.material.dispose()}})
   scene.remove(mesh)
  }
  mesh=anim=act=source=null
 }
 async function parse(data){
  if(!renderer)return null
  let buf=Uint8Array.from(atob(data),ch=>ch.charCodeAt(0))
  return loader.parseAsync(buf.buffer,'')
 }
 function mount(gltf,modelData){
  unmount();source=modelData;frame=0;range=null
  if(gltf){
   mesh=gltf.scene
   mesh.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true}})
   scene.add(mesh);anim=new T.AnimationMixer(mesh)
   act=anim.clipAction(gltf.animations[0]);act.setLoop(T.LoopOnce,1);act.clampWhenFinished=true;act.play()
  }
  paint()
 }
 function show(f,r){
  frame=f;range=r
  if(anim){act.paused=false;act.enabled=true;anim.setTime(Math.min(f/30,act.getClip().duration-.000001))}
  paint()
 }
 new ResizeObserver(resize).observe(host)
 resize();preset()
 for(const node of all('[data-v]'))node.onclick=()=>preset(node.dataset.v)
 for(const id of ['rack','bones','trail','human'])$(id).onchange=()=>{
  if(!$('bones').checked&&!$('human').checked)$(id==='bones'?'human':'bones').checked=true
  paint()
 }
 host.ondblclick=()=>preset()
 return {parse,mount,show,paint,unmount,preset}
}
