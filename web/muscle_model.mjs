// Add anatomically placed schematic muscle surfaces to the original joint animation.
// No external glTF extensions. The pose clip remains intact and standard glTF STEP
// scale channels switch review colors, including in offline third-party viewers.
import * as T from 'three'
import {readFileSync,writeFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {verifyMotion} from './muscle_verify.mjs'
import {validateBytes} from 'gltf-validator'
const [temp,archive,out,...selected]=process.argv.slice(2)
const read=(...p)=>readFileSync(join(...p)), json=(...p)=>JSON.parse(read(...p))

const PI=Math.PI, vec=p=>new T.Vector3(...p)
const {sin,cos,abs,pow,sqrt,exp}=Math
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v))
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)}
function interp(table,z){
 let i=0
 while(i<table.length-2 && z>table[i+1][0])i++
 let a=table[i],b=table[i+1],v=clamp((z-a[0])/(b[0]-a[0]))
 return a.slice(1).map((x,j)=>x*(1-v)+b[j+1]*v)
}
function surface(fn,side,rows,cols,contraction){
 let g=new T.BufferGeometry(),p=[],idx=[]
 for(let i=0;i<=rows;i++){
  for(let j=0;j<=cols;j++){
   p.push(...fn(i/rows,j/cols,contraction))
   if(!i||!j)continue
   const d=i*(cols+1)+j,b=d-cols-1,c=d-1,a=b-1
   if(side>0)idx.push(a,b,c,c,b,d)
   else idx.push(a,c,b,c,d,b)
  }
 }
 g.setAttribute('position',new T.Float32BufferAttribute(p,3))
 g.setIndex(idx);g.computeVertexNormals()
 return g
}
function pectoral(h,c,L){
 // Sternum to the anterior axillary fold. Crest lines fan towards the humeral end.
 const front=c?.132:.108
 const torso=[[.34,.156,.103,.030],[.46,.164,.105,.027],[.60,.174,.109,.022],
              [.72,.18,front+.005,.012],[.79,.185,front+.004,.007],[.87,.189,front,.003],
              [.96,.192,.108,0],[1.02,.171,.092,-.003],[1.07,.126,.074,-.006]]
 return (u,v,a)=>{
  const lip=pow(Math.max(0,sin(PI*u)*sin(PI*v)),.48)
  const x0=.004+.005*pow(2*v-1,4)+.032*pow(v,9)
  const edge=.185+.012*sin(PI*v)-.008*a-.021*pow(v,6)
  const x=x0+(edge-x0)*u
  const low=.623-.035*sin(PI*u)+.220*pow(u,2.85)+a*.020*u
  const high=1.011-.028*pow(1-u,2)-.060*u*u+.006*a
  const z=low+(high-low)*v+.028*sin(PI*u)*pow(v,3)
  const [rx,ry,cy]=interp(torso,z)
  const base=cy+ry*pow(Math.max(.115,1-pow(x/rx,2/.91)),.91/2)
  const clavicular=exp(-(((v-.783)/.035)**2))
  const fan=cos(2*PI*(v*10+.08*sin(PI*v)*u))
  const ridge=pow((fan+1)/2,3)
  const scallop=.0026*ridge*lip
  const bulge=.0025+lip*(.013+.007*a+.004*cos(PI*(v-.4))-.006*clavicular)-scallop
  return [h*x,base+bulge,z*L]
 }
}
function armPatch(h,c,which){
 const sl=c?.56:.42
 const sleeve=[[-.195,.036,.042],[-.137,.064,.067],[-.041,.078,.080],[.075,.079,.076],[.20,.073,.072],[sl-.06,.065,.066],[sl,.064,.064]]
 const skin=[[.07,.056,.051],[.20,.058,.056],[.41,.061,.058],[.57,.058,.054],[.75,.048,.045],[.91,.038,.038],[1.004,.038,.036]]
 return (u,v,a)=>{
  const cap=which===1, t=2*v-1
  const lip=pow(Math.max(0,sin(PI*u)*sin(PI*v)),.56)
  const origin=cap?-.177+.116*t*t+.022*t:.065+.073*t*t-.038*t
  const end=cap?.495-.186*t*t-.099*t:1.005-.088*t*t-.042*pow(1-t*t,6)
  const z=origin+(end-origin)*u
  // Existing upper arm has +Z towards the elbow, +Y towards the head.
  // h*local X points into the flexor half-plane on both sides.
  const breadth=cap?.75+.37*sin(PI*u):1.07+.48*sin(PI*u)-.38*pow(u,3)
  const theta=(cap?.830-.434*u+.08*a:PI+.315-.065*u)+t*breadth
  const [rx,ry]=interp(skin,z)
  const [sx,sy]=interp(sleeve,z)
  const cloth=1-smooth((z-sl)/.112)
  const crease=cap?0:.007*exp(-(((v-.48-.065*u)/.048)**2))*sin(PI*u)
  const relief=.0026+lip*((cap?.012:.010)+.006*a-crease+.0013*cos(2*PI*(v*(cap?8:11)+.22*u)))
  return [h*(rx*(1-cloth)+sx*cloth+relief)*cos(theta),
          .003*(1-cloth)+(ry*(1-cloth)+sy*cloth+relief)*sin(theta),z]
 }
}
const groupNames=['Pectoralis_major','Anterior_deltoid','Triceps_brachii']
const palettes=[['Unrated',0x9ca9b2],['Expected',0x16bf7a],['Review',0xf04b39]]
export function addLayers(orig,k,m,data,custom=null){
 const names=custom?.names||groupNames
 const len=orig.readUInt32LE(12)
 const doc=JSON.parse(orig.subarray(20,20+len))
 const poses=custom?.poses||json(archive,'cache','mesh'+k+'.json').pose
 if(poses.length!==m.n||doc.extras.frames!==m.n)throw Error(k+' inconsistent frames')
 const first=poses[0].map(vec)
 const L=first[0].lerp(first[1],.5).distanceTo(first[6].lerp(first[7],.5))
 const c=k[0]==='c'
 const buffer=[orig.subarray(28+len)]
 let size=buffer[0].length
 const anim=doc.animations[0],clock=anim.samplers[0].input
 doc.extras.review={version:1,units:'metres',fps:30,
  meaning:'Movement correspondence, never measured muscle activation. Green expected motion, red review movement, grey uncertain or outside repetition. Illustrative deformation.',
  signals:m.reps.map(r=>({rep:r.num,low:r.b,check:r.events.map(e=>e.frame)}))}
 function store(arr,dim=1,target,bounds=false){
  const chunk=Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength)
  const v={buffer:0,byteOffset:size,byteLength:chunk.length}
  if(target)v.target=target
  let view=doc.bufferViews.push(v)-1
  const a={bufferView:view,componentType:arr instanceof Float32Array?5126:5123,
          count:arr.length/dim,type:dim===1?'SCALAR':'VEC3'}
  if(bounds){
   a.min=Array(dim).fill(Infinity);a.max=Array(dim).fill(-Infinity)
   for(let i=0;i<arr.length;i++){a.min[i%dim]=Math.min(a.min[i%dim],arr[i]);a.max[i%dim]=Math.max(a.max[i%dim],arr[i])}
  }
  const pad=(4-chunk.length%4)%4
  buffer.push(chunk,Buffer.alloc(pad));size+=chunk.length+pad
  return doc.accessors.push(a)-1
 }
 function channel(id,path,values,interpolation,input=clock){
  const output=store(Float32Array.from(values),path==='scale'?3:1)
  const sampler=anim.samplers.push({input,output,interpolation})-1
  anim.channels.push({target:{node:id,path},sampler})
 }
 const mat=palettes.map(([name,color])=>doc.materials.push({
  name:'Motion_'+name,doubleSided:true,
  pbrMetallicRoughness:{baseColorFactor:[...new T.Color(color).toArray(),1],roughnessFactor:.60,metallicFactor:0}
 })-1)
 for(let side=0;side<=1;side++){
  const prefix=side?'Right':'Left',h=side?1:-1
  for(let j=0;j<names.length;j++){
   const link=custom?custom.link(prefix,j):(j===0?'Torso':prefix+'_upper_arm')
   const parent=doc.nodes.find(n=>n.name===link)
   parent.children??=[]
   const root=prefix+'_'+names[j]
   const fn=custom?custom.shape(side,j,L):(j===0?pectoral(h,c,L):armPatch(h,c,j))
   // The arm's angular direction is the second parameter. Tangents are reversed
   // on opposite sides, matching both outward normals with one mirrored surface.
   const sample=a=>surface(fn,custom?custom.winding(side,j):h,j===0?40:32,j===0?78:64,a)
   const rest=sample(0),shortened=sample(1)
   const attr=(g,n)=>g.getAttribute(n).array
   const base={},delta={}
   for(const tag of ['position','normal']){
    const a=attr(rest,tag),b=attr(shortened,tag)
    base[tag.toUpperCase()]=store(a,3,34962,tag==='position')
    delta[tag.toUpperCase()]=store(b.map((v,i)=>v-a[i]),3,34962,tag==='position')
   }
   const indices=store(rest.index.array,1,34963)
   const tags=data.state.map(row=>row[j][side])
   const weights=data.shape.map(row=>row[j][side])
   const weightOutput=store(Float32Array.from(weights),1)
   const inputs=[]
   for(let f=0;f<m.n;f++)if(f===0||tags[f]!==tags[f-1])inputs.push(f)
   const times=inputs.length<2?null:store(Float32Array.from(inputs,t=>Math.max(0,t-.001)/30),1,null,true)
   for(const state of new Set(tags)){
    const name=root+'_'+palettes[state][0]
    const mesh=doc.meshes.push({name,primitives:[{attributes:base,indices,material:mat[state],targets:[delta]}],
                      weights:[weights[0]],extras:{targetNames:['Contraction_illustration']}})-1
    const scales=inputs.flatMap(f=>Array(3).fill(tags[f]===state?1:.00001))
    const index=doc.nodes.push({name,mesh,scale:scales.slice(0,3),
     extras:{group:'muscle',part:j,side,indicator:state}})-1
    parent.children.push(index)
    if(inputs.length>1)channel(index,'scale',scales,'STEP',times)
    const sampler=anim.samplers.push({input:clock,output:weightOutput,interpolation:'LINEAR'})-1
    anim.channels.push({target:{node:index,path:'weights'},sampler})
   }
  }
 }
 doc.buffers[0].byteLength=size
 const raw=Buffer.from(JSON.stringify(doc))
 const dataLen=(raw.length+3)&~3
 const header=Buffer.alloc(20),binary=Buffer.alloc(8)
 header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+dataLen+size,8)
 header.writeUInt32LE(dataLen,12);header.write('JSON',16)
 binary.writeUInt32LE(size);binary.writeUInt32LE(0x004e4942,4)
 return Buffer.concat([header,raw,Buffer.alloc(dataLen-raw.length,32),binary,...buffer])
}
if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
const catalog=json(temp,'catalog.json')
let checks={}
for(const k of (selected.length?selected:Object.keys(catalog.sets))){
 const m=catalog.sets[k],data=json(temp,k+'.json')
 const bin=addLayers(read(archive,'交付','模型',m.name+'.glb'),k,m,data)
 const result=await validateBytes(new Uint8Array(bin),{maxIssues:100})
 const {numErrors:errors,numWarnings:warnings,messages}=result.issues
 const motion=await verifyMotion(read(archive,'交付','模型',m.name+'.glb'),bin,data)
 checks[k]={errors,warnings,frames:m.n,bytes:bin.length,...motion}
 if(errors||warnings)console.log(messages.filter(x=>x.severity<2).slice(0,4))
 console.log(k,bin.length,errors,warnings)
 if(errors||warnings||result.info.animationCount!==1)throw Error('Invalid muscle GLB '+k)
 writeFileSync(join(out,'模型',m.name+'_肌群.glb'),bin)
}
writeFileSync(join(temp,'glb-checks.json'),JSON.stringify(checks,null,2))
}
