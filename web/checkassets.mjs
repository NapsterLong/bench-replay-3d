import {readFileSync,existsSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
import {strict as assert} from 'node:assert'
import {base} from './paths.mjs'
const root=base+'/交付/', dir=root+'资源/'
const read=f=>readFileSync(f,'utf8')
let box={window:{}}
runInNewContext(read(dir+'catalog.js'),box)
const catalog=box.window.BENCH
assert.equal(Object.keys(catalog).length,10)
const inline=read(root+'三维回放_无原片.html')
const src=inline.split('<script>').find(x=>x.startsWith('window.BENCH=')).split('</script>')[0]
const embedded={window:{}}
runInNewContext(src,embedded)
const local=embedded.window.SINGLE
assert(!/<(?:video|source|script|link|img)[^>]+(?:src|href)\s*=/.test(inline),'embedded external assets')
assert(!inline.includes('data:video/'))
let total=0,reps=0
for(const [id,set] of Object.entries(catalog)){
 const buf=readFileSync(root+'模型/'+set.name+'.glb')
 const data=local[id].data
 assert.deepEqual(Buffer.from(local[id].model,'base64'),buf)
 assert(!data.v1&&!data.v2)
 let clip,original
 runInNewContext(read(dir+id+'-model.js'),{window:{mountModel:(k,base64)=>{assert.equal(k,id);original=Buffer.from(base64,'base64')}}})
 runInNewContext(read(dir+id+'-data.js'),{window:{mountData:(k,d)=>{assert.equal(k,id);clip=d}}})
 assert.deepEqual(original,buf)
 const glb=JSON.parse(buf.subarray(20,20+buf.readUInt32LE(12)))
 assert.equal(set.n,glb.extras.frames)
 assert.equal(set.n,clip.v1.length);assert.equal(set.n,clip.v2.length)
 assert.equal(set.n,data.pts.length);assert.equal(set.n,data.degrees.length)
 assert.equal(set.n,read(root+'数据/'+set.name+'_逐帧.csv').trim().split('\n').length-1)
 for(let i=0;i<set.n;i++){
  assert.equal(clip.height[i],data.height[i])
  assert(Math.abs(data.height[i]-.1*data.pts[i][15][1])<=.06)
  assert.equal(data.pts[i].length,20)
  assert(data.degrees[i].every(e=>e>=0&&e<=180))
 }
 for(let [a,b,c] of set.range){assert(a<b&&c>b&&c<set.n)}
 assert(existsSync(dir+id+'.mp4'));assert(existsSync(root+'三视图/'+set.name+'.mp4'))
 total+=set.n;reps+=set.range.length
}
assert.equal(total,10736);assert.equal(reps,68)
console.log('OK: 10 standalone GLBs identical to both viewer versions, 20 video files, '+total+' frames and '+reps+' repetitions.')
