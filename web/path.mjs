import {$,ctxFor} from './stage.mjs'
const paths=new WeakMap()
function cache(d,meta,w,h){
 const c=document.createElement('canvas')
 c.width=w*2;c.height=h*2
 const o=c.getContext('2d');o.scale(2,2)
 const fontSize=Math.max(11,Math.min(14,w*.03))
 const skip=w<340
 const l=3.2*fontSize,r=w-1.36*fontSize,u=fontSize*2.04,b=h-fontSize*2.15
 const x=z=>l+(z+46)/56*(r-l),y=ht=>b-(ht-60)/60*(b-u)
 o.fillStyle='#f3f5f4';o.fillRect(0,0,w,h)
 o.font=fontSize+'px -apple-system, BlinkMacSystemFont, sans-serif';o.fillStyle='#515c62'
 o.textAlign='left';o.fillText('高度 (cm)',l,fontSize*1.35)
 o.textAlign='right'
 for(let a=60;a<=120;a+=h<258?20:10){
  let py=y(a);o.strokeStyle='#d5dcda';o.beginPath();o.moveTo(l,py);o.lineTo(r,py);o.stroke();o.fillText(a,l-7,py+4)
 }
 o.textAlign='center'
 for(let a=-40;a<=10;a+=10){
  const px=x(a);o.strokeStyle=a===0?'#92a4a1':'#d5dcda';o.beginPath();o.moveTo(px,u);o.lineTo(px,b);o.stroke();o.fillText(a,px,b+fontSize*1.44)
 }
 o.textAlign='right';o.fillText('脚侧  ←  前后位置 (cm)  →  头侧',r,fontSize*1.35)
 const lines=meta.range.map(([a,bot,b])=>{
  let l=new Path2D()
  for(let i=a;i<=b;i++)l[i===a?'moveTo':'lineTo'](x(d.pts[i][15][2]*.1),y(d.height[i]))
  return l
 })
 o.setLineDash([3,4]);o.lineWidth=1.35;o.strokeStyle='#8e9e9a99'
 for(let path of lines)o.stroke(path)
 const a={x,y,c,w,h,lines};paths.set(d,a);return a
}
export function drawPath(d,meta,f,selected){
 const c=$('pathplot'),size=ctxFor(c)
 if(!size||!d)return
 const [o,w,h]=size
 let tmp=paths.get(d)
 if(!tmp||w!==tmp.w||h!==tmp.h)tmp=cache(d,meta,w,h)
 const {x,y,lines}=tmp
 o.drawImage(tmp.c,0,0,w,h)
 const i=selected<0?d.phase[f]-1:selected
 if(i>=0){o.strokeStyle='#047f77';o.lineWidth=2.33;o.lineJoin='round';o.stroke(lines[i])}
 o.beginPath();o.arc(x(d.pts[f][15][2]*.1),y(d.height[f]),5.1,0,Math.PI*2)
 o.fillStyle='#00736e';o.fill();o.strokeStyle='white';o.lineWidth=1.6;o.stroke()
 const hint=i>=0?'第 '+(i+1)+' 次 / 共 '+meta.range.length+' 次':f<meta.range[0][0]?'出杠':'回架'
 if($('pathsel').textContent!==hint)$('pathsel').textContent=hint
}
