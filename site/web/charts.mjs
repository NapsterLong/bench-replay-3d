import {$,ctxFor} from './stage.mjs'
export function newPlot(){
 const el=$('graph'),cr=$('cursor'),hit=$('seek')
 let dims,meta,data,chosen,f=0
 function draw(){
  if(!data)return
  const result=ctxFor(el);if(!result)return
  const [c,w,h]=result
  const big=w>780,fs=big?Math.min(15,Math.max(12,w*.0097)):12
  const l=big?fs*5:40,r=big?32:18,top=fs*.85,H=h-top-(big?3.1:3.45)*fs,W=w-l-r
  const metric=$('metric').value,dual=metric==='elbow'||metric==='arm'
  const series=metric==='height'?[data.height]:metric==='z'?[data.pts.map(row=>row[15][2]/10)]:[0,1].map(j=>metric==='elbow'?data.degrees.map(row=>row[j]):data.pts.map(row=>{
   const v=row[4+j].map((e,i)=>e-row[2+j][i])
   return Math.atan2(Math.hypot(v[0],v[2]),v[1])*180/Math.PI
  }))
  const colors=dual?['#d6721f','#00817a']:['#007c75']
  $('legend').innerHTML=dual?'<span class="ll">左</span>　<span class="rr">右</span>':metric==='z'?'正值朝头，负值朝脚':''
  const low=dual?0:Math.floor((Math.min(...series[0])-4)/10)*10
  const high=metric==='elbow'?180:metric==='arm'?Math.max(45,Math.ceil(Math.max(...series.flat())/15)*15):Math.ceil((Math.max(...series[0])+4)/10)*10
  const inc=metric==='elbow'?30:metric==='arm'?15:10
  const y=ht=>top+(high-ht)/(high-low)*H
  const x=i=>l+W*i/(meta.n-1)
  const font='px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif'
  dims={x,y,l,W,H,top,fs,series,colors}
  c.font=fs+font;c.textBaseline='middle'
  for(let i=low;i<=high;i+=inc){
   if(!big&&(i-low)%(2*inc)!==0&&i!==high)continue
   const u=y(i)
   c.strokeStyle=i===low?'#a6abae':'#d9dcdb'
   c.beginPath();c.moveTo(l-.2*fs,u);c.lineTo(w-r,u);c.stroke()
   c.fillStyle='#41484e';c.textAlign='right';c.fillText(String(i),l-7,u)
  }
  let ds=(meta.n-1)/30,unit=ds/(w>1100?11:w>730?7:4)
  let step=unit<2?2:unit<5.8?5:unit<10.5?10:15
  c.font=fs+font;c.fillStyle='#41484e';c.textAlign='center'
  for(let v=0;v<ds;v+=step){
   let xx=x(v*30)
   if(x(meta.n-1)-xx>fs*3.35)c.fillText(String(v),xx,h-2.03*fs)
  }
  c.fillText(ds.toFixed(2),w-r,h-2.03*fs)
  c.fillText('时间 (s)',l+W/2,h-.53*fs)
  if(big){c.save();c.translate(fs,top+H/2);c.rotate(-Math.PI/2);c.fillText(dual?'角度 (°)':metric==='z'?'位置 (cm)':'高度 (cm)',0,0);c.restore()}
  else{c.fillText(dual?'°':'cm',14,top+H+fs*1.48)}
  if(chosen>=0){
   const [a,bot,b]=meta.range[chosen]
   c.fillStyle='#00837b12';c.fillRect(x(a),top,x(b)-x(a),H)
   c.strokeStyle='#00837b78';c.setLineDash([3,4])
   for(let i of [a,b]){c.beginPath();c.moveTo(x(i),top);c.lineTo(x(i),top+H);c.stroke()}
   c.setLineDash([])
  }
  series.forEach((values,j)=>{
  let path=new Path2D()
  values.forEach((ht,i)=>i===0?path.moveTo(x(i),y(ht)):path.lineTo(x(i),y(ht)))
  let area=new Path2D(path);area.lineTo(x(meta.n-1),top+H);area.lineTo(l,top+H);area.closePath()
  const gradient=c.createLinearGradient(0,top,0,top+H);gradient.addColorStop(0,'#1a9c9039');gradient.addColorStop(1,'#1a9c9004')
  if(!dual){c.fillStyle=gradient;c.fill(area)}
  c.strokeStyle=colors[j];c.lineWidth=big?2.15:1.65;c.lineJoin='round';c.stroke(path)
  if(chosen>=0){let i=meta.range[chosen][1];c.beginPath();c.fillStyle=colors[j];c.arc(x(i),y(values[i]),3,0,Math.PI*2);c.fill()}
  })
  for(let [a,b] of meta.warn){
   const start=x(Math.max(0,(a-meta.t0)*30)),end=x(Math.min(meta.n-1,(b-meta.t0)*30))
   c.fillStyle='#da8b30';c.fillRect(start,top+H-3,Math.max(3,end-start),3)
  }
  hit.style.left=(l-6)+'px';hit.style.width=(W+12)+'px';hit.max=meta.n-1
  update(f)
 }
 function update(index){
  if(!data||!dims)return
  f=index
  const result=ctxFor(cr);if(!result)return
  const [c,w,h]=result,{x,y,H,top,fs}=dims
  const px=x(f)
  c.beginPath();c.moveTo(px,top-2);c.lineTo(px,top+H+2);c.lineWidth=1.7;c.strokeStyle='#292c30';c.stroke()
  dims.series.forEach((arr,j)=>{c.beginPath();c.arc(px,y(arr[f]),fs*.5,0,Math.PI*2);c.fillStyle=dims.colors[j];c.fill();c.lineWidth=1.5;c.strokeStyle='white';c.stroke()})
  hit.value=f
 }
 function set(m,d,r){meta=m;data=d;chosen=r;f=0;draw()}
 $('metric').onchange=draw
 new ResizeObserver(draw).observe(el)
 return {set,update,draw}
}
