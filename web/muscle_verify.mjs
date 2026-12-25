// Reopen the serialized file. Confirm the input animation bytes are untouched,
// then seek every frame in an independent loader and check all six color states.
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {deepStrictEqual,ok,equal} from 'node:assert/strict'

function split(bin){
 const len=bin.readUInt32LE(12)
 return [JSON.parse(bin.subarray(20,20+len)),bin.subarray(28+len)]
}
export async function verifyMotion(original,augmented,data){
 const [a,old]=split(original),[b,bytes]=split(augmented)
 ok(bytes.subarray(0,old.length).equals(old),'Source binary must be identical')
 for(const field of ['accessors','bufferViews','meshes','materials']){
  deepStrictEqual(a[field],b[field].slice(0,a[field].length))
 }
 for(const field of ['channels','samplers']){
  deepStrictEqual(a.animations[0][field],b.animations[0][field].slice(0,a.animations[0][field].length))
 }
 for(let i=0;i<a.nodes.length;i++){
  let item={...b.nodes[i]}
  if(!a.nodes[i].children)delete item.children
  deepStrictEqual(a.nodes[i],item)
 }
 const loader=new GLTFLoader()
 const gltf=await loader.parseAsync(Uint8Array.from(augmented).buffer,'')
 const scene=gltf.scene,mixer=new T.AnimationMixer(scene),clip=gltf.animations[0],action=mixer.clipAction(clip)
 action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play()
 const muscles=[]
 scene.traverse(o=>{if(o.userData.group==='muscle')muscles.push(o)})
 const n=data.state.length,regions=data.state[0].length*2
 let on=0,review=0,neutral=0,maximum=0
 for(let f=0;f<n;f++){
  action.paused=false;action.enabled=true;mixer.setTime(Math.min(f/30,clip.duration-.000001))
  const found=new Set()
  for(const obj of muscles){
   if(obj.scale.x<.5)continue
   const {part:j,side:s,indicator}=obj.userData
   equal(indicator,data.state[f][j][s],'wrong color on '+obj.name+'@'+f)
   const dist=Math.abs(data.shape[f][j][s]-obj.morphTargetInfluences[0])
   ok(dist<.0001,'Morph weight mismatch on '+obj.name+'@'+f)
   maximum=Math.max(maximum,dist)
   found.add(2*j+s)
   if(indicator===2)review++
   else if(indicator===1)on++
   else neutral++
  }
  equal(found.size,regions,'All paired muscle surfaces required @'+f)
 }
 equal(on+review+neutral,n*regions,'Overlapping muscle meshes')
 mixer.stopAllAction();mixer.uncacheRoot(scene)
 scene.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose()}})
 return {expected:on,review,neutral,maxWeightDelta:maximum}
}
