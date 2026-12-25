export function embedded(id){
 const str=document.getElementById('local-'+id).textContent
 if(typeof Uint8Array.fromBase64==='function')return Uint8Array.fromBase64(str)
 const result=new Uint8Array(Math.ceil(str.length*.75))
 let n=0
 for(let i=0;i<str.length;i+=262144){
  const chunk=atob(str.slice(i,i+262144))
  for(let j=0;j<chunk.length;j++)result[n++]=chunk.charCodeAt(j)
 }
 return result.subarray(0,n)
}
export function objectURL(id,type){
 return URL.createObjectURL(new Blob([embedded(id)],{type}))
}
let model='',table=''
export function updateLinks(id){
 if(model)URL.revokeObjectURL(model)
 if(table)URL.revokeObjectURL(table)
 model=objectURL(id+'-model','model/gltf-binary')
 table=objectURL(id+'-table','text/csv;charset=utf-8')
 document.getElementById('csv').href=table
 document.getElementById('download').href=model
 return model
}
