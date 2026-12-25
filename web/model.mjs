// Procedural geometry for the bench-press reconstructions. Units are metres; right-handed Y-up.
import * as T from 'three'
import {fileURLToPath} from 'node:url'
export {paint,blob,rod,tube,box,section,add,head,fore,palm,upper,calf,foot,writeGLB}
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {mergeGeometries,mergeVertices} from 'three/addons/utils/BufferGeometryUtils.js'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {resolve} from 'node:path'
import {base} from './paths.mjs'
const PI=Math.PI,V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),Y=V(0,1,0),Z=V(0,0,1),X=V(1,0,0)
const toV=p=>V(...p),qidentity=()=>new T.Quaternion(),mid=(a,b)=>a.clone().lerp(b,.5)
const rot=(x=0,y=0,z=0)=>new T.Quaternion().setFromEuler(new T.Euler(x,y,z))
const move=(x,y,z,q=qidentity(),s=V(1,1,1))=>[V(x,y,z),q,s]
const align=(axis,up=Y)=>{let z=axis.clone().normalize(),x=up.clone().cross(z).normalize(),y=z.clone().cross(x)
return new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,z))}
const paint={
 'skin':[0xc58d6c,.7], 'skin2':[0xd5a27c,.72],'hand':[0xcb936e,.65],'shading':[0xb37a5b,.75],
 'hair':[0x282729,.82],'brow':[0x513d32,.8],'lips':[0x995f53,.72],'dark':[0x151a21,.65],
 'top':[0x252a32,.83],'shirt':[0xa8aa90,.87],'seam':[0x535b61,.79],'seam2':[0x808574,.85],
 'short':[0x303139,.82],'trim':[0x44474f,.84],'shoe':[0xf3f0e9,.67],'soles':[0x9fa5a4,.78],
 'sock':[0xf6f3ee,.75],'sole2':[0x333840,.8],
 'frame':[0x343940,.38,.38], 'frame2':[0x272a30,.52,.42],'pad':[0x27292e,.8],'padline':[0x50545a,.6],
 'rubber':[0x161a1c,.8], 'bar':[0xc8cdd1,.25,.65],'plate':[0xb9bec5,.39,.53],
 'bevel':[0xdde1e5,.25,.64],'brushed':[0x949ba0,.55,.55],'bolts':[0x868b91,.3,.53],
 'band':[0x1d2226,.64], 'faceband':[0x385059,.24,.26],'thread':[0xe3e6e8,.92],
 'barline':[0x636c74,.43,.5]
}
function add(g,m,geo,x=0,y=0,z=0,r=null){
 if(r)geo.applyQuaternion(r)
 geo.translate(x,y,z)
 geo.deleteAttribute('uv')
 if(!geo.index)geo=mergeVertices(geo,.00001)
 if(!g[m])g[m]=[]
 g[m].push(geo)
}
function blob(g,m,x,y,z,rx,ry,rz,Q=null,N=18){
 let a=new T.SphereGeometry(1,N,Math.max(9,Math.floor(N*.68)))
 a.scale(rx,ry,rz);add(g,m,a,x,y,z,Q)
}
function box(g,m,x,y,z,w,h,d,r=.002,q=null){
 let a=r>0?new RoundedBoxGeometry(w,h,d,1,Math.min(r,w/2,h/2,d/2)):new T.BoxGeometry(w,h,d)
 add(g,m,a,x,y,z,q)
}
function rod(g,m,a,b,r,r1=r,n=20,open=false){
 let start=toV(a),end=toV(b),v=end.clone().sub(start),pos=mid(end,start)
 let geo=new T.CylinderGeometry(r1,r,v.length(),n,1,open)
 add(g,m,geo,pos.x,pos.y,pos.z,new T.Quaternion().setFromUnitVectors(Y,v.normalize()))
}
function tube(g,m,points,r,n=9){
 let c=new T.CatmullRomCurve3(points.map(toV),false,'centripetal')
 add(g,m,new T.TubeGeometry(c,Math.max(10,points.length*2),r,n,false))
}
// Smooth elliptical cross-sections, local Z along the segment, with anatomical offsets.
function section(g,m,profile,n=28,k=2,power=1){
 let curves=[]
 for(let j=0;j<5;j++)curves.push(new T.CatmullRomCurve3(profile.map((a,i)=>V(i,a[j]||0,0)),false,'catmullrom',.42))
 let vertices=[],idx=[],count=(profile.length-1)*k
 for(let i=0;i<=count;i++){
  let [z,rx,ry,dy,dx]=curves.map(c=>c.getPoint(i/count).y),pow=x=>Math.sign(x)*Math.pow(Math.abs(x),power)
  for(let j=0;j<n;j++){
   let th=2*PI*j/n
   vertices.push(dx+Math.max(.0002,rx)*pow(Math.cos(th)),dy+Math.max(.0002,ry)*pow(Math.sin(th)),z)
   if(i){let a=(i-1)*n+j,b=(i-1)*n+(j+1)%n;idx.push(a,b,b+n,a,b+n,a+n)}
  }
 }
 let l=n*(count+1)
 vertices.push(profile[0][4]||0,profile[0][3]||0,profile[0][0],profile.at(-1)[4]||0,profile.at(-1)[3]||0,profile.at(-1)[0])
 for(let i=0;i<n;i++){idx.push(l,(i+1)%n,i,l+1,count*n+i,count*n+(i+1)%n)}
 let geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));geo.setIndex(idx);geo.computeVertexNormals()
 add(g,m,geo)
}
function rack(c){
 const g={},post=.574,hy=c?1.01:.938,pad=.435
 // Bench, edge binding and welded steel sled
 box(g,'pad',0,pad-.036,-.425,.315,.072,1.20,.022)
 box(g,'padline',0,pad-.049,-.425,.317,.005,1.184,.002)
 box(g,'frame2',0,pad-.089,-.415,.247,.038,1.126,.005)
 box(g,'frame',0,.056,-.397,.081,.078,1.085,.005)
 box(g,'frame',0,.063,.114,1.21,.09,.085,.006)
 for(const z of [-.936,-.103]){
  box(g,'frame',0,.219,z,.086,.367,.091,.005)
  box(g,'rubber',0,.009,z,.113,.018,.13,.005)
  box(g,'frame2',0,.032,z,.112,.035,.125,.003)
 }
 box(g,'frame',0,.212,.108,1.13,.064,.06,.004)
 for(let h of [-1,1]){
  let x=h*post
  box(g,'frame',x,.396,.097,.082,.74,.09,.006)
  box(g,'brushed',x,.817,.097,.064,.37,.07,.004)
  box(g,'frame2',x,hy+.253,.108,.044,.496,.032,.004)
  box(g,'dark',x,hy+.502,.108,.046,.009,.035,.003)
  box(g,'frame',x,hy+.102,.104,.071,.404,.078,.004)
  box(g,'frame2',x,hy+.298,.102,.086,.042,.092,.006)
  for(let i=0;i<9;i++)rod(g,'rubber',[x,hy+.048+i*.027,.065],[x,hy+.048+i*.027,.062],.006,.006,12)
  for(let y of [.267,.35,.763,hy+.285]){
   rod(g,'bolts',[x-h*.046,y,.10],[x+h*.047,y,.10],.015,.015,8)
   rod(g,'bar',[x+h*.047,y,.10],[x+h*.05,y,.10],.010,.010,6)
  }
  box(g,'frame2',x,hy-.042,.033,.076,.043,.153,.006)
  box(g,'rubber',x,hy-.019,.021,.073,.011,.118,.003)
  box(g,'frame',x,hy-.019,-.045,.074,.057,.023,.004)
  box(g,'frame',x,.058,.254,.085,.082,.45,.005)
  let r=V(h*.325,0,-.67),q=align(r)
  box(g,'frame',x+h*.1625,.049,-.235,.084,.08,r.length()+.06,.006,q)
  for(const end of [[x,.424],[x+h*.326,-.571]])box(g,'rubber',end[0],.023,end[1],.099,.046,.115,.007,q)
  for(let i=0;i<4;i++)rod(g,'rubber',[x,hy+.34+i*.039,.093],[x,hy+.34+i*.039,.089],.006,.006,10)
 }
 return g
}
function shaft(p){
 const g={}
 rod(g,'bar',[-1.085,0,0],[1.085,0,0],.0143,.0143,48)
 for(let h of [-1,1]){
  function barMat(m,xA,xB,r,r2=r,n=52){rod(g,m,[h*xA,0,0],[h*xB,0,0],r,r2,n)}
  barMat('brushed',.155,.393,.0145)
  barMat('brushed',.407,.614,.0145)
  barMat('barline',.401,.404,.0146)
  barMat('bar',.651,1.1,.0245)
  barMat('brushed',.651,.687,.043,.043)
  barMat('bevel',.651,.658,.044)
  barMat('dark',1.1003,1.101,.0208)
  barMat('bolts',1.101,1.102,.009,.009,6)
  const multi=p[1]==='2',w=multi?.044:.023
  barMat('plate',.688,.688+w,.151,.151,88)
  barMat('brushed',.689,.687,.148,.146,88)
  for(let x of [.686,.689+w]){
   let q=rot(0,PI/2,0)
   add(g,'bevel',new T.TorusGeometry(.149,.0022,9,84),h*x,0,0,q)
   add(g,'bevel',new T.TorusGeometry(.119,.0013,8,76),h*x,0,0,q)
   barMat('plate',x-.001,x+.001,.116,.116,64)
   barMat('bevel',x-.002,x+.003,.046,.043,48)
   barMat('bolts',x-.003,x+.004,.032,.032,40)
  }
  if(multi)barMat('barline',.708,.711,.1514,.1514,88)
  for(let u of [.809,.922,1.075])barMat('bolts',u,u+.004,.0248)
 }
 return g
}
function chest(c,L,height){
 let g={},cloth=c?'shirt':'top',seam=c?'seam2':'seam'
 const front=c?.132:.108
 const p=[
 [-.135,.056,.055,-.019],[-.096,.13,.092,-.009],[-.04,.153,.104,-.003],[.032,.149,.104,-.002],[.073,.142,.093,-.003],[.1,.132,.089,-.004]]
 section(g,'short',p,36,3,.89)
 const body=[
 [.011,.154,.115,.002],[.041,.155,.116,.005],[.095,.15,.106,.008],[.17,.139,.099,.019],
 [.26,.145,.098,.032],[.34,.156,.103,.030],[.46,.164,.105,.027],[.60,.174,.109,.022],
 [.72,.18,front+.005,.012],[.79,.185,front+.004,.007],[.87,.189,front,.003],
 [.96,.192,.108,0],[1.02,.171,.092,-.003],[1.07,.126,.074,-.006],[1.095,.062,.059,-.008]]
 section(g,cloth,body.map(([z,x,y,d])=>[z*L,x,y,d]),42,3,.91)
 section(g,seam,[[.024*L,.157,.118,.005],[.035*L,.157,.118,.005]],32,1,.91)
 for(let side of [-1,1]){
  tube(g,seam,body.slice(2,-3).map(([z,rx,ry,dy])=>[side*rx*.961,dy+.29*ry,z*L]),.0019)
  tube(g,seam,[[side*.065,.06,L*1.048],[side*.092,.083,L*1.006],[side*.151,.074,L*.946],[side*.193,.014,L*.925]],.002)
 }
 let l=L*1.03
 blob(g,c?'skin2':'skin',0,-.006,l+.055,.067,.067,.104)
 blob(g,cloth,0,-.003,l-.003,.086,.078,.041)
 return g
}
function head(c){
 let g={},mat=c?'skin2':'skin'
 // stylized face, no attempt to reconstruct identity.
 section(g,mat,[[-.106,.027,.039,.030],[-.092,.049,.062,.024],[-.068,.067,.075,.015],[-.043,.074,.083,.007],[-.024,.076,.087,.003],[.006,.078,.09,-.001],[.038,.076,.088,-.002],[.071,.068,.078,-.006],[.094,.052,.060,-.008],[.108,.028,.036,-.009],[.112,.008,.012,-.009]],36,3,.96)
 for(let i of [-1,1]){
  blob(g,mat,.076*i,-.002,-.009,.014,.016,.029)
  blob(g,'shading',.082*i,.003,-.009,.007,.010,.020)
  blob(g,'brow',.031*i,.082,.014,.017,.002,.003,rot(0,.08*i,0))
  blob(g,'dark',.032*i,.082,.000,.012,.0028,.0019)
  if(!c){
   const xs=[.006,.012,.042,.060,.060,.041,.014,.006,.006],zz=[.009,.013,.014,.010,-.009,-.016,-.015,-.009,.009]
   tube(g,'band',xs.map((x,k)=>[i*x,.096-x*.10,zz[k]]),.0012)
   tube(g,'band',[[i*.059,.09,.004],[i*.072,.077,.006],[i*.079,.015,.003]],.0013)
  }
 }
 if(!c)rod(g,'band',[-.007,.095,.002],[.007,.095,.002],.0014)
 blob(g,mat,0,.088,-.010,.01,.014,.023,rot(.2,0,0))
 blob(g,mat,0,.095,-.023,.012,.010,.008)
 blob(g,'lips',0,.089,-.052,.017,.002,.0024)
 // A sculpted hair cap, with a shorter profile on Z.
 const cut=c?.013:.005
 section(g,'hair',[[.026,.079,.081,-.005],[.04,.08,.09,-.003],[.059,.079,.092+cut,-.001],[.082,.072,.081+cut,-.001],[.105,.057,.065+cut,-.001],[.118,.034,.040+cut,0],[.123+cut*.5,.007,.009,0]],36,3)
 blob(g,'hair',0,-.042,.019,.075,.057,.087)
 for(let side of [-1,1])blob(g,'hair',side*.068,.016,.03,.011,.037,.032)
 return g
}
function upper(c){
 let g={},m=c?'skin2':'skin',s=c?'shirt':'top',sl=c?.56:.42
 section(g,m,[[.07,.056,.051],[.20,.058,.056],[.41,.061,.058,.003],[.57,.058,.054,.003],[.75,.048,.045],[.91,.038,.038],[1.004,.038,.036],[1.09,.029,.024],[1.135,.008,.008]],26,3)
 section(g,s,[[-.195,.036,.042],[-.137,.064,.067],[-.041,.078,.08],[.075,.079,.076],[.20,.073,.072],[sl-.06,.065,.066],[sl,.064,.064]],28,3)
 section(g,c?'seam2':'seam',[[sl-.03,.065,.066],[sl-.016,.065,.065]],28,1)
 return g
}
function fore(c,left){
 let g={},m=c?'skin2':'skin'
 section(g,m,[[-.14,.013,.013],[-.105,.031,.029],[.0,.039,.039],[.14,.043,.042],[.28,.042,.04],[.45,.038,.036],[.63,.031,.03],[.8,.027,.025],[.9,.026,.021],[1.02,.029,.023],[1.09,.018,.017]],24,3)
 if(!c&&left){
  section(g,'band',[[.819,.030,.027],[.91,.03,.027]],24)
  // The watch is only a visual cue for the left side.
  blob(g,'faceband',0,.026,.865,.019,.006,.088)
 }
 return g
}
function palm(c,h){
 let g={},m=c?'skin2':'skin'
 blob(g,m,0,-.020,-.005,.045,.027,.034)
 for(let j=0;j<4;j++){
  let x=(j-1.5)*.0195
  tube(g,m,[[x,-.022,-.015],[x,-.009,-.024],[x,.012,-.022],[x,.024,-.009],[x,.024,.01],[x,.009,.023],[x,-.003,.024]],.0106,10)
  blob(g,m,x,-.004,.024,.0105,.011,.0106)
 }
 tube(g,m,[[h*.026,-.024,.005],[h*.038,-.014,.022],[h*.039,.008,.028],[h*.023,.019,.024]],.012,12)
 blob(g,m,h*.023,.019,.024,.012,.012,.012)
 return g
}
function thigh(c){
 let g={},t=c?.53:.61
 section(g,c?'skin2':'skin',[[.14,.082,.082],[.37,.085,.085],[.55,.079,.081,.005],[.68,.071,.075,.005],[.79,.063,.066],[.89,.055,.056],[1.0,.053,.053],[1.064,.047,.047],[1.108,.028,.029],[1.12,.012,.016]],30,3)
 section(g,'short',[[-.213,.044,.059],[-.15,.081,.087],[-.032,.099,.098],[.114,.102,.107],[.245,.099,.1],[t-.08,.09,.093],[t,.09,.091]],34,3,.93)
 section(g,'trim',[[t-.034,.091,.093],[t-.023,.091,.0925]],32)
 return g
}
function calf(c){
 let g={},m=c?'skin2':'skin'
 section(g,m,[[-.106,.026,.036],[-.07,.043,.044],[0,.051,.049],[.085,.048,.046],[.18,.052,.05,.003],[.34,.053,.06,.01],[.47,.048,.055,.012],[.56,.041,.047,.009],[.72,.029,.036,.004],[.91,.024,.034],[1,.028,.034],[1.05,.023,.025]],26,3)
 let col=c?'band':'sock'
 section(g,col,[[.671,.037,.043,.006],[.70,.037,.041,.006],[.835,.031,.038,.003],[.967,.032,.037],[1.044,.03,.034]],26,2)
 for(let z of [.705,.743])section(g,c?'trim':'dark',[[z,.037-.032*(z-.7),.042,.005],[z+.013,.037-.032*(z-.7),.042,.005]],26)
 return g
}
function foot(c,h){
 let g={},m=c?'dark':'shoe',base=c?'sole2':'soles',accent=c?'trim':'thread'
 // local origin at ankle height. Z negative points to the toes.
 const shape=[[-.198,.021,.011],[-.18,.046,.017],[-.137,.054,.018],[-.073,.048,.017],[-.02,.043,.017],[.042,.044,.018],[.066,.036,.016],[.073,.016,.012]]
 section(g,base,shape.map(([z,x,y])=>[z,x,y,-.076]),26,3,.73)
 section(g,m,[[-.194,.013,.009,-.059],[-.182,.043,.021,-.052],[-.152,.052,.024,-.051],[-.125,.051,.027,-.049],[-.083,.047,.035,-.04],[-.048,.042,.044,-.024],[.005,.043,.046,-.022],[.044,.043,.043,-.023],[.063,.036,.037,-.03],[.07,.01,.012,-.036]],30,3,.81)
 for(let s of [1,-1]){
  tube(g,accent,[[s*.044,-.055,-.147],[s*.046,-.043,-.104],[s*.041,-.016,-.059],[s*.039,.002,-.012],[s*.042,-.016,.032]],.004)
  tube(g,base,[[s*.047,-.057,-.109],[s*.045,-.046,-.067],[s*.043,-.03,-.013]],.003)
 }
 for(let j=0;j<5;j++){
  let z=-.102+j*.013, y=-.017+.0074*j
  tube(g,accent,[[-.023,y-.008,z-.002],[0,y,z+.004],[.023,y-.008,z+.008]],.0027)
 }
 return g
}
function segment(a,b,up=Y){
 const delta=b.clone().sub(a)
 return [a,align(delta,up),V(1,1,delta.length())]
}
function makeScene(info){
 const c=info.id[0]==='c'
 const body=info.pose.map(row=>row.map(toV))
 const bars=info.bar.map(([x,y,z,dy,dz])=>[V(x,y,z),new T.Quaternion().setFromUnitVectors(X,V(1,dy,dz).normalize()),V(1,1,1)])
 const normPos=body.map(row=>[mid(row[6],row[7]),mid(row[0],row[1])])
 const L=normPos[0][0].distanceTo(normPos[0][1])
 const mats=[],meshes=[]
 function part(name,category,g,frames){
  let primitives=[]
  for(const [mat,coll] of Object.entries(g)){
   if(!mats.includes(mat))mats.push(mat)
   const geo=mergeGeometries(coll)
   primitives.push({name:mat,geometry:geo,material:mats.indexOf(mat)})
  }
  meshes.push({name,category,primitives,frames})
 }
 part('Bench_and_rack','rack',rack(c),[move(0,0,0)])
 part('Barbell','bar',shaft(info.id),bars)
 part('Torso','body',chest(c,L),normPos.map(([a,b])=>[a,align(b.clone().sub(a)),V(1,1,a.distanceTo(b)/L)]))
 part('Head','body',head(c),body.map(row=>[row[14],qidentity(),V(1,1,1)]))
 for(let i=0;i<2;i++){
  let side=i===0?'Left':'Right',h=i===0?-1:1
  part(side+'_upper_arm','body',upper(c),body.map(x=>segment(x[i],x[i+2],Z)))
  part(side+'_forearm','body',fore(c,i===0),body.map(x=>segment(x[i+2],x[i+4],Z)))
  part(side+'_wrist','body',{},body.map(x=>[x[i+4],qidentity(),V(1,1,1)]))
  part(side+'_hand','body',palm(c,h),body.map((x,t)=>[x[12+i],bars[t][1],V(1,1,1)]))
  part(side+'_thigh','body',thigh(c),body.map(x=>segment(x[i+6],x[i+8])))
  part(side+'_lower_leg','body',calf(c),body.map(x=>segment(x[i+8],x[i+10],Z)))
  const walk=info.id==='c4'&&i===1?.18:c?.28:.40
  part(side+'_shoe','body',foot(c,h),body.map(x=>[V(x[10+i].x,.094,x[10+i].z),rot(0,-h*walk),V(1,1,1)]))
  // Short wrist/palm bridge, animated to keep both grip centres precisely on the bar
  let bridge={}
  section(bridge,c?'skin2':'skin',[[-.31,.021,.018],[.02,.027,.024],[.47,.036,.026],[.78,.037,.026],[1,.031,.018]],18)
  part(side+'_palm','body',bridge,body.map(x=>segment(x[4+i],x[12+i],Z)))
 }
 return {meshes,mats}
}
function writeGLB(info,scene){
 const doc={asset:{version:'2.0',generator:info.generator || 'Two-camera bench press study | local reconstruction'},scene:0,scenes:[{name:info.name,nodes:[]}],nodes:[],meshes:[],materials:[],accessors:[],bufferViews:[],buffers:[],animations:[]}
 doc.extras={units:'metres',fps:info.fps,frames:info.pose.length,view1StartSeconds:info.time,model:'Fitted human joints and rigid bar. Shape and rig are illustrative. Scale assumes 2.2 m bar.'}
 if(info.coordSystem)Object.assign(doc.extras,info.coordSystem)
 const align4=v=>(v+3)&~3,parts=[]
 let length=0
 function store(arr,type,n,target,range=false){
  if(arr.length%n!==0)throw Error('Invalid accessor count')
  const d=Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength),idx=doc.bufferViews.length
  const view={buffer:0,byteOffset:length,byteLength:d.length}
  if(target)view.target=target
  doc.bufferViews.push(view)
  const a={bufferView:idx,componentType:arr instanceof Float32Array?5126:arr instanceof Uint32Array?5125:5123,count:arr.length/n,type}
  if(range){
   let mn=new Array(n).fill(Infinity),mx=new Array(n).fill(-Infinity)
   for(let j=0;j<arr.length;j++){let i=j%n;mn[i]=Math.min(mn[i],arr[j]);mx[i]=Math.max(mx[i],arr[j])}
   a.min=mn;a.max=mx
  }
  parts.push(d,Buffer.alloc(align4(d.length)-d.length));length+=align4(d.length)
  doc.accessors.push(a);return doc.accessors.length-1
 }
 for(const mat of scene.mats){
  let [rgb,roughnessFactor,metallicFactor=0]=paint[mat]
  const c=new T.Color(rgb).toArray()
  doc.materials.push({name:mat,pbrMetallicRoughness:{baseColorFactor:[...c,1],roughnessFactor,metallicFactor}})
 }
 const anim={name:info.name+(info.suffix || ' · 杠铃卧推'),channels:[],samplers:[]}
 const clock=store(Float32Array.from(info.pose,(_,i)=>i/info.fps),'SCALAR',1,null,true)
 for(const piece of scene.meshes){
  let {name,category,primitives,frames}=piece
  const mesh={name,primitives:[]}
  for(const pr of primitives){
   const g=pr.geometry
   g.normalizeNormals()
   const pos=store(g.attributes.position.array,'VEC3',3,34962,true)
   let norms=g.attributes.normal.array
   for(let i=0;i<norms.length;i+=3){if(Math.hypot(norms[i],norms[i+1],norms[i+2])<.1)norms[i+1]=1}
   const norm=store(norms,'VEC3',3,34962)
   const idx=store(g.index.array,'SCALAR',1,34963)
   mesh.primitives.push({attributes:{POSITION:pos,NORMAL:norm},indices:idx,material:pr.material})
  }
  const node={name,extras:{group:category}}
  if(mesh.primitives.length){node.mesh=doc.meshes.length;doc.meshes.push(mesh)}
  let id=doc.nodes.length;doc.nodes.push(node);doc.scenes[0].nodes.push(id)
  for(let j=0;j<3;j++){
   const path=['translation','rotation','scale'][j]
   let A=frames.map(f=>f[j].toArray())
   if(j===1)for(let n=1;n<A.length;n++)if(A[n].reduce((s,e,i)=>s+e*A[n-1][i],0)<0)A[n]=A[n].map(v=>-v)
   node[path]=A[0]
   if(A.length===1||A.every(v=>v.every((z,m)=>Math.abs(z-A[0][m])<1e-6)))continue
   const output=store(Float32Array.from(A.flat()),j===1?'VEC4':'VEC3',j===1?4:3)
   anim.channels.push({sampler:anim.samplers.length,target:{node:id,path}})
   anim.samplers.push({input:clock,output,interpolation:'LINEAR'})
  }
 }
 doc.animations.push(anim);doc.buffers.push({byteLength:length})
 const json=Buffer.from(JSON.stringify(doc),'utf8'),jsLen=align4(json.length)
 const pad=Buffer.alloc(jsLen-json.length,32)
 let buf=Buffer.alloc(20),bin=Buffer.alloc(8)
 buf.write('glTF');buf.writeUInt32LE(2,4);buf.writeUInt32LE(28+jsLen+length,8)
 buf.writeUInt32LE(jsLen,12);buf.write('JSON',16);bin.writeUInt32LE(length);bin.writeUInt32LE(0x004e4942,4)
 return Buffer.concat([buf,json,pad,bin,...parts])
}
if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
const list=JSON.parse(readFileSync(base+'/cache/names.json','utf8'))
const keys=process.argv.slice(2).length?process.argv.slice(2):Object.keys(list)
for(let p of keys){
 const info=JSON.parse(readFileSync(base+'/cache/mesh'+p+'.json','utf8'))
 const scene=makeScene(info)
 const data=writeGLB(info,scene)
 const path=base+'/交付/模型/'+list[p]+'.glb'
 writeFileSync(path,data)
 writeFileSync(base+'/交付/资源/'+p+'-model.js','window.mountModel("'+p+'","'+data.toString('base64')+'");')
 console.log(info.name,data.length,info.pose.length,'samples')
}
}
