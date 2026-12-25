// Mesh construction in actor coordinates. X to the athlete's left, Y up and Z forward.
// Segment origins are the optimized 3-D joint centres. Mesh dimensions are illustrations.
import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {join} from 'node:path'
import {validateBytes} from 'gltf-validator'
import {paint,blob,rod,tube,box,section,add,head,fore,palm,calf,foot,writeGLB} from './model.mjs'
import {addLayers} from './muscle_model.mjs'
import {verifyMotion} from './muscle_verify.mjs'
const [cache,output,...ids]=process.argv.slice(2)
const PI=Math.PI,V=(...p)=>new T.Vector3(...p),Q=()=>new T.Quaternion()
const norm=v=>v.clone().normalize(),mid=(a,b)=>a.clone().lerp(b,.5)
const X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1)
const {cos,sin,pow,abs,sqrt,exp}=Math
const rot=(x,y,z)=>Q().setFromEuler(new T.Euler(x,y,z))
const identity=()=>[V(),Q(),V(1,1,1)]
function axes(zaxis,xaxis=X){
 const z=norm(zaxis)
 const y=norm(z.clone().cross(xaxis))
 const x=norm(y.clone().cross(z))
 return Q().setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,z))
}
function seg(a,b,pole=X){
 const d=b.clone().sub(a)
 return [a,axes(d,pole),V(1,1,d.length())]
}
function safeSeg(a,b,pole){
 const d=norm(b.clone().sub(a))
 if(Math.abs(d.dot(pole))>.96)pole=abs(d.y)<.89?Y:Z
 return seg(a,b,pole)
}
function profile(tab,z){
 let n=0
 while(n<tab.length-2&&z>tab[n+1][0])n++
 const a=tab[n],b=tab[n+1],t=Math.min(1,Math.max(0,(z-a[0])/(b[0]-a[0])))
 return a.slice(1).map((v,i)=>v*(1-t)+b[i+1]*t)
}
Object.assign(paint,{
 mint:[0x8fb9ac,.81],sage:[0x9e9a84,.80],piping:[0x526e69,.78],ash:[0x716c5d,.8],
 shortsA:[0x35464e,.79],shortsB:[0x272e38,.8],belt:[0x242f33,.8],plateGreen:[0x2d714c,.68],
 plateBlack:[0x21282c,.67],metalrim:[0x8d9b9e,.35,.54],chalk:[0xb5cebf,.72],
 platform:[0xceaf8a,.84],boards:[0xb19370,.87],mat:[0x36413f,.84],guide:[0xd8e4dc,.78]
})
function platform(){
 const g={}
 box(g,'mat',0,-.039,0,2.48,.074,1.55,.029)
 box(g,'platform',0,-.008,0,1.08,.016,1.52,.006)
 for(let j=1;j<10;j++)box(g,'boards',0,.0001,-.76+1.52*j/10,1.073,.001,.002,.0003)
 for(let h of [-1,1]){
  box(g,'metalrim',.542*h,-.002,0,.006,.005,1.516,.001)
  for(let z of [-.722,.722]){
   box(g,'guide',.578*h,.0001,z,.048,.002,.004,0)
   box(g,'guide',.558*h,.0001,z-Math.sign(z)*.018,.004,.002,.036,0)
  }
 }
 return g
}
function barbell(index){
 let g={}
 rod(g,'bar',[-1.099,0,0],[1.099,0,0],.014,.014,44)
 for(const h of [-1,1]){
  const r=(m,a,b,t,t2=t,n=48)=>rod(g,m,[h*a,0,0],[h*b,0,0],t,t2,n)
  const ring=(m,x,r,t)=>add(g,m,new T.TorusGeometry(r,t,7,64),h*x,0,0,rot(0,PI/2,0))
  r('brushed',.20,.651,.01435)
  r('barline',.402,.406,.0147)
  r('bar',.652,1.1,.025)
  r('metalrim',.65,.681,.039)
  for(let a of [.652,.664,.677])r('bevel',a,a+.0028,.040)
  r('dark',1.1001,1.101,.0215)
  const disc=(xl,xr,m)=>{
   r(m,xl,xr,.222,.222,84)
   for(let i of [xl,xr]){
    ring(m,i,.220,.005);ring(m,i,.193,.0025)
    r('metalrim',i-.002,i+.002,.051,.051,40)
    ring('bevel',i,.048,.002)
    ring(m,i,.092,.0017)
   }
  }
  if(index>=3){
   disc(.682,.713,'plateGreen')
   if(index>=5&&index<=10)disc(.715,.747,'plateBlack')
   let a=(index>=5&&index<=10)?.75:.716
   r('dark',a,a+.037,.040)
   r('rubber',a+.037,a+.043,.036)
   box(g,'frame2',h*(a+.017),.039,0,.026,.018,.019,.003)
  }
 }
 return g
}
const body=[
 [-.012,.151,.103,-.005],[.056,.153,.109,-.004],[.11,.152,.105,-.003],[.19,.147,.104,-.002],
 [.29,.143,.102,-.006],[.4,.148,.102,-.008],[.52,.153,.106,-.006],[.66,.166,.110,-.005],
 [.78,.18,.112,-.007],[.88,.195,.11,-.009],[.96,.196,.093,-.006],[1,.179,.081,-.003],
 [1.044,.157,.069,-.004],[1.078,.115,.059,-.012],[1.105,.059,.041,-.021]
]
const pelvis=[[-.132,.076,.058,.018],[-.093,.139,.093,.021],[-.059,.158,.109,.025],
 [-.011,.165,.118,.018],[.052,.161,.119,.009],[.094,.152,.108,0],[.13,.14,.097,-.002]]
const thigh=[[-.169,.042,.040,.003],[-.065,.086,.085,-.002],[.033,.096,.102,-.005],
 [.19,.095,.099,.001],[.30,.091,.095,.003],[.42,.086,.088,.004],[.536,.077,.081,.005],
 [.66,.069,.073,.003],[.77,.061,.064,.001],[.92,.055,.055,.000],[1,.054,.055,.001],
 [1.081,.039,.036,.001],[1.127,.012,.014,0]]
function torso(c,L){
 const g={},shirt=c?'sage':'mint',edge=c?'ash':'piping'
 section(g,shirt,body.map(([a,b,d,e])=>[a*L,b*(c?1.035:1),d*(c?1.08:1),e]),48,3,.96)
 for(let h of [-1,1]){
  tube(g,edge,body.slice(1,11).map(([z,rx,ry,d])=>[h*rx*(c?1.032:.99),d-.145*ry,z*L]),.0016)
  tube(g,edge,[[h*.06,-.084,L*.984],[h*.123,-.073,L*.973],[h*.162,-.059,L*.939],[h*.188,-.029,L*.909]],.0025)
  blob(g,shirt,h*.087,-.018,1.028*L,.088,.059,.051,rot(0,.19*h,0))
 }
 section(g,edge,[[.053*L,.155,.112,-.005],[.069*L,.157,.112,-.004]],38,1)
 blob(g,shirt,0,-.028,1.057*L,.084,.063,.043)
 return g
}
function shorts(c){
 let g={}
 section(g,c?'shortsB':'shortsA',pelvis,42,4)
 section(g,'belt',[[.084,.158,.111],[.110,.152,.106]],40,1)
 return g
}
function arm(c){
 let g={},m=c?'skin2':'skin',shirt=c?'sage':'mint'
 section(g,m,[[-.145,.042,.035],[-.064,.064,.060],[.04,.069,.071],[.18,.064,.067,.003],[.33,.063,.059],[.51,.061,.057,-.002],[.72,.052,.049,0],[.89,.042,.042],[1,.038,.036],[1.086,.027,.027],[1.12,.007,.008]],26,3)
 if(c){
  section(g,shirt,[[-.165,.03,.031],[-.104,.066,.060],[.006,.079,.074],[.18,.074,.076],[.40,.069,.071],[.54,.065,.069]],28,3)
  section(g,'ash',[[.512,.066,.070],[.528,.066,.070]],28,1)
 }else{
  section(g,shirt,[[-.17,.039,.032],[-.11,.056,.058],[-.03,.071,.067],[.036,.071,.073]],28,3)
  section(g,'piping',[[.022,.072,.074],[.045,.071,.073]],28,1)
 }
 return g
}
function leg(c){
 const g={},m=c?'shortsB':'shortsA',end=c?.51:.61
 section(g,c?'skin2':'skin',thigh,36,3)
 const last=profile(thigh,end)
 section(g,m,[...thigh.filter(x=>x[0]<end-.052),[end-.05,...profile(thigh,end-.05)],[end,...last]].map(([a,b,d,e])=>[a,b+.004,d+.004,e]),36,3)
 section(g,'trim',[[end-.029,last[0]+.008,last[1]+.007,last[2]],[end-.01,last[0]+.006,last[1]+.006,last[2]]],32,1)
 blob(g,c?'skin2':'skin',0,.033,.966,.035,.03,.093)
 return g
}
function ankleFoot(c,h){
 const g=foot(c,h)
 // The existing foot is built with toes toward local −Z. The foot transform
 // uses its measured heading; a short sock bridge avoids a gap above the shoe.
 blob(g,c?'band':'sock',0,.003,0,.033,.036,.04)
 return g
}
const one=()=>V(1,1,1)
function makeScene(info){
 const c=info.c,sq=info.i>10
 const pose=info.pose.map(row=>row.map(p=>V(...p)))
 const frames=pose.map((row,i)=>{
  const H=mid(row[6],row[7]),S=mid(row[0],row[1])
  const U=norm(S.clone().sub(H)),R=norm(row[0].clone().sub(row[1])),A=norm(R.clone().cross(U))
  const hips=norm(row[6].clone().sub(row[7]))
  const spine=axes(U,R)
  const pelvisRot=axes(norm(Y.clone().lerp(U,sq?.46:.70)),hips)
  const t=info.s[i],B=V(...t.slice(0,3)),ax=norm(V(1,t[3],t[4]))
  const barRot=Q().setFromUnitVectors(X,ax)
  const neck=S.clone().addScaledVector(A,sq?.052:.014).addScaledVector(U,.022)
  const h=info.headPitch[i],tilt=info.headYaw[i]
  const dir=V(sin(tilt)*cos(h),sin(h),cos(tilt)*cos(h))
  const eyeY=norm(dir.clone().cross(R))
  const face=axes(eyeY,norm(dir.clone().cross(eyeY)))
  return {H,S,U,A,R,spine,pelvisRot,B,barRot,neck,face}
 })
 const L=frames[0].S.distanceTo(frames[0].H)
 const mats=[],meshes=[]
 function part(name,category,g,keys){
  const primitives=[]
  for(const [m,geos] of Object.entries(g)){
   if(!mats.includes(m))mats.push(m)
   primitives.push({name:m,geometry:mergeGeometries(geos),material:mats.indexOf(m)})
  }
  meshes.push({name,category,primitives,frames:keys})
 }
 part('Platform','rack',platform(),[identity()])
 part('Barbell','bar',barbell(info.i),frames.map(r=>[r.B,r.barRot,one()]))
 part('Torso','body',torso(c,L),frames.map(r=>[r.H,r.spine,V(1,1,r.H.distanceTo(r.S)/L)]))
 part('Pelvis','body',shorts(c),frames.map(r=>[r.H,r.pelvisRot,one()]))
 const neck={}
 section(neck,c?'skin2':'skin',[[-.32,.065,.059],[0,.062,.058],[.4,.056,.054],[.84,.052,.05],[1.04,.041,.039]],24,3)
 part('Neck','body',neck,frames.map((r,i)=>safeSeg(r.neck,pose[i][14],r.R)))
 part('Head','body',head(c),frames.map((r,i)=>[pose[i][14],r.face,one()]))
 for(let s=0;s<2;s++){
  const prefix=s?'Right':'Left',h=s?-1:1,theta=info.heading[s]
  const pole=V(cos(theta),0,-sin(theta))
  const thighframes=pose.map(x=>{
   const dir=norm(x[s+8].clone().sub(x[s+6]))
   const outward=Math.atan2(dir.x,Math.max(.15,dir.z))
   const flex=Math.max(0,Math.min(1,dir.z))
   const turn=theta*.62+outward*.38*flex
   return seg(x[s+6],x[s+8],V(cos(turn),0,-sin(turn)))
  })
  part(prefix+'_thigh','body',leg(c),thighframes)
  part(prefix+'_lower_leg','body',calf(c),pose.map(x=>seg(x[8+s],x[10+s],pole)))
  part(prefix+'_shoe','body',ankleFoot(c,h),pose.map(x=>[V(x[10+s].x,.094,x[10+s].z),rot(0,PI+theta,0),one()]))
  part(prefix+'_upper_arm','body',arm(c),pose.map(x=>safeSeg(x[s],x[s+2],X)))
  part(prefix+'_forearm','body',fore(c,!s),pose.map(x=>safeSeg(x[s+2],x[s+4],X)))
  const joiner={}
  section(joiner,c?'skin2':'skin',[[-.22,.026,.025],[.12,.027,.024],[.56,.035,.026],[.91,.034,.027],[1.1,.024,.017]],20,2)
  part(prefix+'_palm','body',joiner,pose.map(x=>safeSeg(x[4+s],x[12+s],X)))
  part(prefix+'_hand','body',palm(c,-h),pose.map((x,i)=>[x[12+s],frames[i].barRot.clone().multiply(rot(sq?.52:PI-.42,0,0)),one()]))
  part(prefix+'_wrist','body',{},pose.map(x=>[x[s+4],Q(),one()]))
 }
 return {mats,meshes}
}


function raised(p,h,shape){
 const [rx,ry,d]=p,angle=shape[0],grow=shape[1]
 return [(rx+grow)*cos(angle),(ry+grow)*sin(angle)+d,h]
}
function skin(side,part,L,c){
 const h=side?-1:1
 if(part===0){
  // Two convex fans over the left and right posterior pelvis.
  return (u,v,a)=>{
   const t=v*2-1
   const lo=-.124+.036*t*t+.020*v
   const hi=.115-.039*v*v-.009*t*t
   const z=lo+u*(hi-lo)
   const [rx,ry,dy]=profile(pelvis,z)
   const edge=.92+.064*sin(PI*u)
   const ratio=.035+.104*pow(2*u-1,4)+v*(edge-.037-.11*pow(2*u-1,4))
   const arch=pow(Math.max(0,sin(PI*u)*sin(PI*v)),.56)
   const ridges=.00165*cos(2*PI*(u*10+v*3.6))
   return [h*rx*ratio,dy+ry*sqrt(Math.max(.01,1-ratio*ratio))+.0028+arch*(.019+.012*a+ridges),z]
  }
 }
 if(part===3){
  // Paired paraspinal bands conform to the moving trunk, not individual vertebrae.
  return (u,v,a)=>{
   const offset=2*v-1
   const z=.176+.699*u+.028*offset*u-.04*offset*offset*u
   const [rx,ry,dy]=profile(body,z)
   const x=.009+(.021+.048*pow(sin(PI*u),.58)+.016*u)*v+.004*cos(PI*u)
   const base=dy+ry*(c?1.08:1)*sqrt(1-pow(x/(rx*(c?1.035:1)),2))
   const relief=.0034+pow(Math.max(0,sin(PI*u)*sin(PI*v)),.53)*(.007+.004*a+.0011*cos(PI*v*10))
   return [x*h,base+relief,z*L]
  }
 }
 return (u,v,a)=>{
  const quad=part===2,t=2*v-1
  const start=quad?.052+.116*t*t:.12+.04*t*t
  const tip=quad?.928-.06*t*t-.03*t*h:.952-.121*exp(-((t*t)/.081))-.068*t*t
  const z=start+u*(tip-start)
  const spread=quad?1.11+.28*sin(PI*u)-.27*u**4:1.00+.32*sin(PI*u)-.16*u**4
  const θ=(quad?PI/2:-PI/2)+t*spread+h*(quad?.04:-.065)
  const edge=quad?abs(t-.09*h*pow(u,2))-.31:t-.061*sin(PI*u)
  const groove=.0059*exp(-(edge*edge)/.009)
  const fibers=.0015*cos(2*PI*(v*12+.26*sin(PI*u)))
  const convex=pow(Math.max(0,sin(PI*v)*sin(PI*u)),.44)
  const hem=c?.51:.61
  const bulk=.0029+.0054*(1-Math.min(1,Math.max(0,(z-hem)/.06)))+convex*(.010+.009*a+fibers-groove)
  return raised(profile(thigh,z),z,[θ,bulk])
 }
}
const fields=['Gluteus_maximus','Hamstrings','Quadriceps','Erector_spinae']
function muscleRig(info){
 return {poses:info.pose,names:fields,
  link:(prefix,j)=>j===0?'Pelvis':j===3?'Torso':prefix+'_thigh',
  shape:(side,j,L)=>skin(side,j,L,info.c),
  winding:(side,j)=>j===0||j===3?(side?1:-1):1}
}
const inputs=JSON.parse(readFileSync(join(cache,'lift-index.json'),'utf8'))
mkdirSync(join(output,'模型'),{recursive:true})
for(const key of (ids.length?ids:Object.keys(inputs))){
 const info=JSON.parse(readFileSync(join(cache,'rig-'+key+'.json'),'utf8'))
 const data=JSON.parse(readFileSync(join(cache,'motion-'+key+'.json'),'utf8'))
 const meta=inputs[key]
 info.generator='Dual-view lifting study | local motion reconstruction'
 info.suffix=info.i>10?' · 深蹲':' · 罗马尼亚硬拉'
 info.coordSystem={axis:'Y up, +Z forward, +X athlete left. Centred at stance.',model:'Fitted joints and bar. Body and muscles schematic. Estimated scale, no EMG.'}
 const plain=writeGLB(info,makeScene(info))
 const model=addLayers(plain,key,meta,data,muscleRig(info))
 const check=await validateBytes(new Uint8Array(model),{maxIssues:120})
 const {numErrors:errors,numWarnings:warnings,messages}=check.issues
 if(errors||warnings)console.log(messages.filter(x=>x.severity<=1).slice(0,6))
 if(errors||warnings||check.info.animationCount!==1)throw Error('Invalid GLB '+key)
 const verified=await verifyMotion(plain,model,data)
 const report={key,bytes:model.length,n:meta.n,errors,warnings,triangles:check.info.totalTriangleCount,...verified}
 writeFileSync(join(cache,'verified-'+key+'.json'),JSON.stringify(report))
 writeFileSync(join(output,'模型',meta.name+'.glb'),model)
 console.log(key,model.length,meta.n,errors,warnings,verified.review)
}
