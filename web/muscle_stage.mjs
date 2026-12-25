import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
import {ctxFor} from './stage.mjs'
const V=(...v)=>new T.Vector3(...v), $=id=>document.getElementById(id)
const vec=p=>V(...p)
const colors=['#87959d','#04b57b','#f14e39']
const benchLabels=['胸大肌','三角肌前束','肱三头肌']
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
export function stage(options={}){
 const lift=!!options.lift,labels=options.labels||benchLabels
 const maxSignal=options.maxSignal||[1.16,.9,.54]
 const root=$('render'),gl=$('gl'),overlay=$('leaders')
 const scene=new T.Scene(), cam=new T.PerspectiveCamera(24,1,.035,60)
 const loader=new GLTFLoader()
 let renderer
 try{
  renderer=new T.WebGLRenderer({canvas:gl,alpha:true,antialias:true,powerPreference:'high-performance'})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.setClearColor(0x000000,0)
  renderer.outputColorSpace=T.SRGBColorSpace
  renderer.toneMapping=T.NeutralToneMapping
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap
  const p=new T.PMREMGenerator(renderer),room=new RoomEnvironment()
  scene.environment=p.fromScene(room,.035).texture
  scene.environmentIntensity=.56
  p.dispose();room.dispose()
 }catch(e){renderer=null;$('nogl').hidden=false}
 const controls=new OrbitControls(cam,root)
 controls.rotateSpeed=.65;controls.zoomSpeed=.84;controls.minDistance=.55;controls.maxDistance=12
 controls.maxPolarAngle=Math.PI*.719
 const key=new T.DirectionalLight(0xfff6ec,2.05)
 key.position.set(-1.15,3.65,-1.45);key.castShadow=true
 Object.assign(key.shadow.camera,{left:-1.65,right:1.65,top:1.6,bottom:-1.6,near:.3,far:8})
 key.shadow.mapSize.set(1536,1536);key.shadow.bias=-.00015;key.shadow.normalBias=.0018
 const fill=new T.DirectionalLight(0xe0f0ff,1.18);fill.position.set(1.5,2,1.5)
 scene.add(key,fill,new T.HemisphereLight(0xffffff,0xe6e4dd,.65))
 const floor=new T.Mesh(new T.PlaneGeometry(20,20),new T.ShadowMaterial({color:0x263a38,opacity:.22}))
 floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor)
 const grid=new T.GridHelper(12,44,0x7a9390,0x7a9390)
 grid.material.transparent=true;grid.material.opacity=.135;grid.material.depthWrite=false
 grid.position.y=.0005;scene.add(grid)
 const fade=new T.Fog(0xe9efed,3.8,10.5)
 scene.fog=fade
 let m=null,mixer,action,f=0,d,rep,view='close',lock=false,selected=-1,scenario=0
 let layers=[],frameNodes=[],fitted=true,origin=V(0,.64,-.195)
 const zColor=new T.Color()
 const ghostNodes=[],devices=[],visibleSurfaces=[],anchorCache=new WeakMap()
 const ray=new T.Raycaster()
 // The original GLB groups rack and plates by material. Isolate each piece with
 // a private index buffer so a camera aid never modifies the downloadable rig.
 function separate(node,equipment){
  for(const obj of [...node.children]){
   if(!obj.isMesh)continue
   const pos=obj.geometry.attributes.position,ids=obj.geometry.index.array
   const partitions=new Map()
   for(let j=0;j<ids.length;j+=3){
    const a=ids[j],b=ids[j+1],c=ids[j+2]
    const x=Math.abs((pos.getX(a)+pos.getX(b)+pos.getX(c))/3)
    const y=(pos.getY(a)+pos.getY(b)+pos.getY(c))/3
    const type=lift?(equipment==='rack'?'platform':(['plateBlack','plateGreen'].includes(obj.material.name)||x>.68&&x<.785&&['metalrim','bevel','dark','rubber','frame2'].includes(obj.material.name)?'disk':'rod')):equipment==='rack'?(x>.49 || y>.535?'post':'bench'):
       (x>.674&&x<.774&&['brushed','bevel','bolts','plate','barline'].includes(obj.material.name)?'disk':'rod')
    if(!partitions.has(type))partitions.set(type,[])
    partitions.get(type).push(a,b,c)
   }
   for(const [piece,index] of partitions){
    const geo=obj.geometry.clone();geo.setIndex(index)
    const material=obj.material.clone()
    const child=new T.Mesh(geo,material)
    child.name=piece+'_'+obj.name;child.userData.equipment=piece
    node.add(child);devices.push(child)
   }
   node.remove(obj);obj.geometry.dispose()
  }
 }
 function equipment(mode){
  const soft=$('soften').checked && mode!=='body'
  for(const obj of devices){
   const kind=obj.userData.equipment
   obj.visible=kind!=='disk'||$('plates').checked
   const opacity=lift?(soft&&mode==='side'&&kind==='disk'?.07:soft&&mode==='side'&&kind==='rod'?.38:soft&&mode==='close'&&kind==='disk'?.49:1):!soft?1:kind==='post'?.13:kind==='rod'?.62:
                 kind==='disk'?(mode==='side'?.10:.60):1
   const mat=obj.material,trans=opacity<1
   if(mat.transparent!==trans){
    mat.transparent=trans
    mat.depthWrite=!trans
    mat.needsUpdate=true
   }
   mat.opacity=opacity;obj.castShadow=!trans;obj.renderOrder=trans?1:0
  }
 }
 function anchor(obj,w,h){
  const geom=obj.geometry,cols=obj.userData.part===0?79:65,rows=geom.attributes.position.count/cols
  const normal=new T.Matrix3().getNormalMatrix(obj.matrixWorld)
  const camera=cam.position,points=[]
  const candidates=[[.5,.5],[.46,.7],[.55,.3],[.33,.8],[.6,.16],[.57,.86],[.36,.23],[.68,.66],[.32,.55],[.7,.89],[.45,.1],[.5,.93]]
  const old=anchorCache.get(obj)
  for(let k=0;k<candidates.length;k++){
   const [u,v]=candidates[k]
   const id=Math.round(u*(rows-1))*cols+Math.round(v*(cols-1))
   const pos=obj.getVertexPosition(id,V()).applyMatrix4(obj.matrixWorld)
   const facing=V().fromBufferAttribute(geom.attributes.normal,id).applyMatrix3(normal).normalize()
   const dir=pos.clone().sub(camera),dist=dir.length()
   const cos=-facing.dot(dir.normalize())
   if(cos<.11)continue
   const [x,y]=project(pos,w,h)
   if(x<12||y<51||x>w-12||y>h-46)continue
   points.push({dist,x,y,dir,score:cos*.9-.045*k+(old===k?.23:0),k})
  }
  points.sort((a,b)=>b.score-a.score)
  for(const p of points.slice(0,4)){
   ray.set(camera,p.dir);ray.far=p.dist-.0015
   const obstacles=visibleSurfaces.filter(node=>node!==obj)
   if(ray.intersectObjects(obstacles,false).length)continue
   anchorCache.set(obj,p.k)
   return p
  }
  return null
 }
 function preset(v='close'){
  const mode=(lift?{
   close:[[1.06,.355,-.76],1.85,1.83,[0,.83,0]],
   body:[[.84,.31,.98],2.52,2.89,[0,.97,0]],
   side:[[1,.012,.001],2.26,1.45,[0,.94,0]],
   foot:[[0,.095,1],2.38,2.68,[0,.93,0]],
   top:[[.001,1,.0001],1.85,2.80,[0,.85,0]],
   rear:[[.012,.12,-1],2.38,2.68,[0,.93,0]]
  }:{
   close:[[.32,.88,-.65],1.00,1.42,[0,.753,-.20]],
   body:[[.61,.48,-.82],2.06,2.75,[0,.64,-.415]],
   side:[[1,.08,-.003],1.25,1.85,[0,.735,-.35]],
   foot:[[0,.175,-1],1.26,1.68,[0,.73,-.25]],
   top:[[.00001,1,-.0001],1.25,1.77,[0,.68,-.218]],
   rear:[[-.59,.425,.76],1.11,1.64,[0,.73,-.19]]
  })[v]
  if(!mode)return
  view=v;fitted=true;lock=true
  const [a,h,w,c]=mode
  controls.target.copy(V(...c))
  if(!lift)controls.target.add(V(origin.x,origin.y-.64,origin.z+.195))
  const dist=Math.max(h,w/cam.aspect)/2/Math.tan(cam.fov*Math.PI/360)
  cam.position.copy(controls.target).addScaledVector(V(...a).normalize(),dist)
  controls.update();lock=false
  follow()
  $('view').value=v
  paint()
 }
 function follow(){
  if(!lift||!d||!fitted||view!=='close')return
  // Follow the figure only in the close preset. Fixed views are available for comparing paths.
  const p=d.pts[f],crown=Math.max(p[14][1]/1000+.121,p[15][1]/1000+.23)
  const unit=Math.max(1.55,crown+.54,(cam.aspect<1.24?1.64:2.13)/cam.aspect)
  const distance=unit/2/Math.tan(cam.fov*Math.PI/360)
  const center=p[14][2]*.00015
  lock=true
  controls.target.set(0,crown*.485,center)
  cam.position.copy(controls.target).addScaledVector(V(1,.32,-.72).normalize(),distance)
  controls.update();lock=false
 }
 function resize(){
  const w=root.clientWidth,h=root.clientHeight
  if(!w||!h)return
  cam.aspect=w/h;cam.updateProjectionMatrix()
  if(renderer)renderer.setSize(w,h,false)
  fitted?preset(view):paint()
 }
 const project=(p,w,h)=>{
  const v=p.clone().project(cam)
  return [(v.x+1)*w/2,(1-v.y)*h/2]
 }
 function overlayLine(c,points,color,width,dash=[]){
  c.save();c.beginPath();c.lineWidth=width;c.lineCap='round';c.lineJoin='round'
  c.setLineDash(dash);c.strokeStyle=color
  for(let i=0;i<points.length;i++)c[i?'lineTo':'moveTo'](...points[i])
  c.stroke();c.restore()
 }
 function skeleton(c,pp,states){
  for(let g of [[0,1,7,6,0],[6,8,10],[7,9,11],[0,2,4,12],[1,3,5,13],[16,17]]){
   overlayLine(c,g.map(i=>pp[i]),'#fff',5);overlayLine(c,g.map(i=>pp[i]),'#3b5961',2)
  }
  if(!renderer){
   for(let s=0;s<2;s++){
    const p=(a,b,x)=>pp[a].map((v,i)=>v+(pp[b][i]-v)*x)
    if(lift){
     overlayLine(c,[p(s,6+s,.2),pp[s+6]],colors[states[3][s]],7)
     overlayLine(c,[pp[s+6],p(6+s,8+s,.22)],colors[states[0][s]],14)
     overlayLine(c,[p(6+s,8+s,.22),pp[s+8]],colors[states[1][s]],11)
     overlayLine(c,[p(6+s,8+s,.24),pp[s+8]],colors[states[2][s]],5)
     continue
    }
    overlayLine(c,[p(s,1-s,.45),pp[s]],colors[states[0][s]],13)
    overlayLine(c,[pp[s],p(s,2+s,.30)],colors[states[1][s]],12)
    overlayLine(c,[p(s,2+s,.35),pp[s+2]],colors[states[2][s]],11)
   }
  }
  for(let i of [0,1,2,3,4,5,6,7,8,9,10,11,12,13,15]){
   c.beginPath();c.arc(...pp[i],3.8,0,2*Math.PI)
   c.fillStyle='#fff';c.fill();c.lineWidth=2;c.strokeStyle='#254a4a';c.stroke()
  }
 }
 function leaders(c,w,h,points){
  if(!$('tags').checked || !$('muscles').checked || w<370 || !fitted)return
  const compact=w<610
  const bump=compact?10.8:12.5,boxH=compact?23:27
  const bySide=[[],[]]
  for(let j=0;j<labels.length;j++){
   if(selected>=0 && j!==selected)continue
   // Pick the face-on muscle and prefer one that has a review flag.
   let candidates=points.filter(p=>p.region===j&&p.x>16&&p.x<w-16&&p.y>45&&p.y<h-45)
   if(!candidates.length)continue
   const sign=lift?[1,1,-1,-1][j]:(j===0?-1:1)
   const rank=p=>(p.status===2?10000:0)+sign*p.x-p.dist*40+p.score*58
   candidates.sort((a,b)=>rank(b)-rank(a))
   const p=candidates[0],side=lift?(sign<0?0:1):(p.x<w*.5)?0:1
   const dy=lift?[-33,53,35,-36][j]:j===0?32:j===1?-46:42
   bySide[side].push({...p,cy:clamp(p.y+dy,72,h-65),title:(p.status===2&&p.one?(p.side===0?'左':'右')+' · ':'')+labels[j]})
  }
  for(let i=0;i<2;i++){
   const items=bySide[i].sort((a,b)=>a.cy-b.cy),gap=boxH+8
   for(let n=1;n<items.length;n++)items[n].cy=Math.max(items[n].cy,items[n-1].cy+gap)
   for(let n=items.length-1;n>=0;n--)items[n].cy=Math.min(items[n].cy,h-65-(items.length-1-n)*gap)
   for(const {x,y,cy,title,status} of items){
    const col=colors[status]
    c.font='600 '+bump+'px "PingFang SC","Microsoft YaHei",sans-serif'
    const width=c.measureText(title).width+(compact?15:21),pad=compact?12:23
    const x0=i?w-width-pad:pad,edge=i?x0:x0+width
    if((edge-x)*(i?1:-1)<9)continue
    const pts=[[x,y],[x+(edge-x)*.52,cy],[edge,cy]]
    overlayLine(c,pts,'#ffffffaa',3.3)
    overlayLine(c,pts,status===2?'#cb412b':'#4c6663',1.05)
    c.beginPath();c.arc(x,y,3.6,0,Math.PI*2);c.fillStyle=col;c.fill()
    c.strokeStyle='#fff';c.lineWidth=1.45;c.stroke()
    c.fillStyle=status===2?'#a5281c':'#fdfefd'
    c.beginPath();c.roundRect(x0,cy-boxH/2,width,boxH,6);c.fill()
    c.lineWidth=1;c.strokeStyle=status===2?'#a5281c':'#c1cfcb';c.stroke()
    c.fillStyle=status===2?'#fff':'#20443e';c.textAlign='center';c.textBaseline='middle'
    c.fillText(title,x0+width/2,cy+.6)
   }
  }
 }
 function paint(){
  if(!d||!root.clientWidth)return
  const buf=ctxFor(overlay);if(!buf)return
  const [c,w,h]=buf
  cam.updateMatrixWorld()
  const current=d.pts[f].map(p=>vec(p).multiplyScalar(.001))
  const pp=current.map(p=>project(p,w,h)),states=d.state[f]
  const isBody=view==='body'
  const positions=[]
  if(renderer&&m){
   equipment(view)
   for(let obj of frameNodes)obj.visible=$('rack').checked
   for(let obj of ghostNodes)obj.visible=$('bar').checked
   const show=$('muscles').checked
   m.updateMatrixWorld(true)
   for(const obj of layers){
    const {part:j,side:s,indicator:tag}=obj.userData
    obj.visible=show && tag===states[j][s] && (selected<0 || selected===j)
    if(!obj.visible)continue
    const moment=d.moments[scenario][f][j][s]
    const scale=clamp(moment/maxSignal[j],0,1)
    const col=obj.material.color
    if(tag===0 || moment<0&&tag===1)col.set(0x94a5ab)
    else if(tag===2)col.set(0xd63321).lerp(zColor.set(0xff674b),scale)
    else col.set(0x068a62).lerp(zColor.set(0x26ef97),scale)
    obj.material.emissive.copy(col).multiplyScalar(tag===2?.13:.055)
   }
   visibleSurfaces.length=0
   if(fitted&&$('tags').checked && w>=370 && show){
    m.traverseVisible(o=>{if(o.isMesh&&o.material.opacity>.87)visibleSurfaces.push(o)})
    for(const obj of layers){
     if(!obj.visible)continue
     const {part:j,side:s,indicator:tag}=obj.userData
     const a=anchor(obj,w,h)
     if(a)positions.push({...a,region:j,status:tag,side:s,one:states[j][0]!==states[j][1]})
    }
   }
   renderer.render(scene,cam)
  }
  if($('trail').checked&&rep){
   const path=[]
   for(let i=rep.lo;i<=rep.hi;i++)path.push(project(vec(d.pts[i][15]).multiplyScalar(.001),w,h))
   overlayLine(c,path,'#fff9',4)
   overlayLine(c,path,'#eb9b1b',2.5)
   c.fillStyle='#a4560f';c.beginPath();c.arc(...pp[15],4.2,0,2*Math.PI);c.fill()
  }
  if(!renderer||$('bones').checked)skeleton(c,pp,states)
  leaders(c,w,h,positions)
 }
 function clear(){
  if(m){
   mixer.stopAllAction();mixer.uncacheRoot(m)
   m.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose()}})
   scene.remove(m)
  }
  m=null;d=null;rep=null;action=null;layers=[];frameNodes=[];ghostNodes.length=0;devices.length=0;visibleSurfaces.length=0
 }
 async function parse(buf){
  if(!renderer)return null
  return loader.parseAsync(buf,'')
 }
 function mount(gltf,data,frame,r){
  clear()
  d=data;rep=r;f=frame
  const S=d.pts[rep.b]
  origin.copy(vec(S[0]).lerp(vec(S[1]),.5).multiplyScalar(.001))
  origin.y+=.087
  if(gltf){
   m=gltf.scene
   separate(m.children.find(x=>x.userData.group==='rack'),'rack')
   separate(m.children.find(x=>x.userData.group==='bar'),'bar')
   m.traverse(o=>{
    const type=o.userData.group
    if(type==='rack')frameNodes.push(o)
    if(type==='bar')ghostNodes.push(o)
    if(!o.isMesh)return
    o.castShadow=true;o.receiveShadow=true
    if(type==='muscle'){
     o.material=o.material.clone()
     o.castShadow=false
     layers.push(o)
    }
    const mat=o.material
    if(['top','shirt'].includes(mat.name))mat.color.set(data.person==='z'?0x27363d:0x465454)
    if(['seam','seam2'].includes(mat.name))mat.color.set(0x526162)
   })
   scene.add(m)
   mixer=new T.AnimationMixer(m);action=mixer.clipAction(gltf.animations[0])
   action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play()
  }
  show(f,r);preset(view)
 }
 function show(frame,r){
  f=frame;rep=r
  follow()
  if(action){
   action.paused=false;action.enabled=true
   mixer.setTime(Math.min(f/30,action.getClip().duration-.000001))
  }
  paint()
 }
 function highlight(part){selected=part;paint()}
 function setScenario(n){scenario=n;paint()}
 controls.addEventListener('change',()=>{if(!lock)paint()})
 controls.addEventListener('start',()=>{if(!lock)fitted=false})
 root.ondblclick=()=>preset(view)
 new ResizeObserver(resize).observe(root)
 for(let id of ['tags','rack','bar','bones','muscles','trail','plates','soften'])$(id).addEventListener('change',paint)
 $('view').onchange=()=>preset($('view').value)
 resize()
 return {show,clear,parse,mount,paint,preset,resize,highlight,setScenario}
}
