import { readFileSync,writeFileSync,readdirSync } from 'node:fs'
import { validateBytes } from 'gltf-validator'
import {base} from './paths.mjs'
const dir=base+'/交付/模型/'
const results={}
for(const name of readdirSync(dir).filter(k=>k.endsWith('.glb'))){
 const bytes=readFileSync(dir+name)
 const info=await validateBytes(new Uint8Array(bytes),{maxIssues:50})
 console.log(name,info.issues.numErrors,info.issues.numWarnings,info.info.animationCount,info.info.totalTriangleCount,...info.issues.messages.slice(0,2))
 results[name]=info
}
writeFileSync(base+'/cache/validation.json',JSON.stringify(results,null,2))
if(!Object.keys(results).length || Object.values(results).some(r=>r.issues.numErrors || r.info?.animationCount!==1)) process.exitCode=1
