import {gunzipSync, Zip, ZipPassThrough} from 'three/addons/libs/fflate.module.js'

// The catalog and the replay share one compressed copy of each file.
const message = document.querySelector('#downloadStatus')
const links = [...document.querySelectorAll('a[data-pack]')]
const allModels = document.querySelector('#allModels')
function showError() {
  message.textContent='下载暂时失败。请重试，或点本组分数，进入「报告与下载」。'
  message.hidden=false
  message.scrollIntoView({block:'nearest'})
}
async function unpack(link, signal) {
  const response = await fetch(link.dataset.pack, {signal})
  if (!response.ok) throw new Error('资源暂不可用')
  const data=gunzipSync(new Uint8Array(await response.arrayBuffer()))
  if (link.dataset.save.endsWith('.glb')) {
    const view=new DataView(data.buffer,data.byteOffset,data.byteLength)
    if (view.getUint32(0,true)!==0x46546c67 || view.getUint32(8,true)!==data.length) {
      throw new Error('模型不完整')
    }
  }
  return data
}
function save(blob, name) {
  const localURL=URL.createObjectURL(blob)
  const anchor=document.createElement('a')
  anchor.download=name
  anchor.href=localURL
  document.body.append(anchor)
  anchor.click()
  anchor.remove()
  setTimeout(()=>URL.revokeObjectURL(localURL),60000)
}
for (const link of links) {
  link.addEventListener('click', async event => {
    event.preventDefault()
    if (link.hasAttribute('aria-busy')) return
    const label = link.textContent
    link.setAttribute('aria-busy','true')
    link.textContent = '准备中'
    message.hidden=true
    try {
      const data=await unpack(link)
      const type=link.dataset.save.endsWith('.glb')?'model/gltf-binary':'text/csv;charset=utf-8'
      save(new Blob([data],{type}),link.dataset.save)
    } catch {
      showError()
    } finally {
      link.textContent=label
      link.removeAttribute('aria-busy')
    }
  })
}
// Stream one set at a time so model downloads also work without a GPU.
let request
allModels.addEventListener('click',async event=>{
  if (allModels.href.startsWith('blob:')) return
  event.preventDefault()
  if (request) {
    request.abort()
    return
  }
  const label=allModels.textContent
  request=new AbortController()
  message.hidden=true
  try {
    const models=links.filter(link=>link.dataset.save.endsWith('.glb'))
    if (models.length!==15) throw new Error('模型列表不完整')
    const parts=[]
    let ready=false
    const zip=new Zip((err,chunk,final)=>{
      if (err) throw err
      parts.push(chunk)
      ready=final
    })
    for (const [i,link] of models.entries()) {
      allModels.textContent='打包 '+(i+1)+' / '+models.length+' · 取消'
      const data=await unpack(link,request.signal)
      const file=new ZipPassThrough(link.dataset.save)
      zip.add(file)
      file.push(data,true)
    }
    zip.end()
    if (!ready) throw new Error('打包未完成')
    allModels.href=URL.createObjectURL(new Blob(parts,{type:'application/zip'}))
    allModels.download='深蹲硬拉_15个动态模型.zip'
    allModels.textContent='再次下载 15 个模型 ↓'
    allModels.click()
  } catch (error) {
    allModels.textContent=label
    if (!request.signal.aborted) showError()
  } finally {
    request=null
  }
})
