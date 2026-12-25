// Offline renderer only. A frame index drives the GLB and labels; FFmpeg joins
// the corresponding two-view clip without relying on playback wall-clock speed.
import {stage} from './muscle_stage.mjs'
const el=s=>document.getElementById(s)
document.body.innerHTML=`<div id="render" style="width:983px;height:604px;position:relative">
  <canvas id="gl"></canvas><canvas id="leaders" style="position:absolute;inset:0;width:100%;height:100%"></canvas>
  </div><p id="nogl" hidden></p><select id="view"><option value="close">close</option></select>`+
 ['muscles','tags','rack','bar','plates','soften','bones','trail'].map((id,n)=>`<input type="checkbox" id="${id}" ${n<6?'checked':''}>`).join('')
const model=stage({lift:true,labels:['臀大肌','腘绳肌群','股四头肌','竖脊肌'],maxSignal:[1.9,145,1.25,90]}),paper=document.createElement('canvas')
paper.width=1600;paper.height=900
const c=paper.getContext('2d',{alpha:false})
const green='#03795c',ink='#142e26',gray='#526b62',red='#b23924'
const lines=['#a2afa9','#08b578','#e15336']
const tags=['暂不判','符合','复核']
const light='#e3f4ec'
let meta,d,who,person
function box(x,y,w,h,fill,r=0){
 c.fillStyle=fill;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()
}
function label(t,x,y,px,col=ink,w=500,align='left'){
 c.font=w+' '+px+'px "PingFang SC","Microsoft YaHei",sans-serif'
 c.fillStyle=col;c.textAlign=align;c.textBaseline='middle';c.fillText(t,x,y)
}
function write(t,x,y,width){
 const size=t.length>60?19:21
 c.font='500 '+size+'px "PingFang SC",sans-serif'
 let line=''
 for(const ch of t){
  if(c.measureText(line+ch).width>width&&!/[，。、。！？]/.test(ch)){
   label(line,x,y,size);y+=size+10;line=''
  }
  line+=ch
 }
 if(line)label(line,x,y,size)
}
function ellipse(x,y,r,fill){
 c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fillStyle=fill;c.fill()
}
function labelChip(t,x,y,w,bg,col){
 box(x,y,w,39,bg,9);label(t,x+w/2,y+19,21,col,600,'center')
}
function clock(f){return(f/30).toFixed(2)+' s'}
const back=c.createRadialGradient(441,292,30,465,400,656)
back.addColorStop(0,'#fafcfb');back.addColorStop(1,'#e0e9e5')
function paint(f){
 const r=meta.reps.find(r=>f<r.hi)||meta.reps.at(-1)
 const moving=f>=meta.reps[0].lo&&f<=meta.reps.at(-1).hi
 const bottom=r.b
 const phase=f<meta.reps[0].lo?'出杠':f>meta.reps.at(-1).hi?'回架':
             f===bottom?'最低点':f===r.lo||f===r.hi?'高点':f<bottom?'下放':'起身'
 model.show(f,r)
 box(0,0,1600,900,'#fff')
 box(0,0,1600,88,'#0b3c33')
 label(meta.exercise,33,44,31,'white',650)
 box(247,25,1,38,'#70a598')
 label(`${who}    /    第 ${meta.id[1]} 组   ·   视频 ${meta.i}`,273,44,25,'#f8fffb',550)
 label(moving?`第 ${r.num} / ${meta.reps.length} 次`:phase,755,44,27,'white',600,'center')
 label('动作与肌群功能对应示意  ·  非实测肌电',1560,44,23,'#c4e7d9',500,'right')
 box(0,88,983,604,back)
 c.drawImage(el('gl'),0,88,983,604)
 c.drawImage(el('leaders'),0,88,983,604)
 labelChip(phase,30,110,100,'#ffffffef',green)
 label('杠高 '+d.height[f].toFixed(1)+' cm',150,131,22,ink)
 box(29,632,421,41,'#ffffffed',8)
 for(let j=0;j<3;j++){
  const x=51+j*136,st=[1,2,0][j]
  ellipse(x,652,6.8,lines[st]);label(['符合预期','动作复核','暂不判断'][j],x+16,652,19,ink)
 }
 label(clock(f),946,652,21,gray,500,'right')
 box(983,88,617,604,'#f2f5f3')
 label('机位 1',meta.i>=11?1052:1009,122,22,ink,600);label('机位 2',1300,122,22,ink,600)
 label(moving?'最低点 '+clock(r.b):'准备与回架不计分',1570,122,18,gray,500,'right')
 // 576 x 384 at 1004,154 is replaced by the synchronized video in FFmpeg.
 if(meta.i>=11)box(1052,154,480,384,'#1c312d');else box(1004,154,576,384,'#1c312d')
 label(moving?String(r.score):'—',1010,594,55,moving&&r.score<60?red:green,650)
 label(moving?(r.warn.length?'局部受限':'动作质量分'):'暂不评分',1135,583,21,ink,550)
 label(moving?`重算 ${r.band.join('–')} 分`:'',1135,614,18,gray)
 if(moving){
  label('下放 '+r.down.toFixed(2)+' s',1558,578,22,ink,500,'right')
  label('起身 '+r.up.toFixed(2)+' s',1558,611,22,ink,500,'right')
 }
 const flagged=person.rules.filter((q,j)=>d.flags[f]&(1<<j)).map(q=>q.label)
 const now=!moving?'本段不评判目标动作':d.blocked[f]?'画面受限，暂不判断':flagged.length?flagged.join(' · '):
            d.badTilt[f]?'杠身倾角受限':d.state[f].flat().includes(0)?'部分指标处于复核边界':'当前帧没有触发复核'
 label(now,1010,656,20,flagged.length?red:gray,550)
 box(0,692,1600,1,'#d6e4dd')
 for(let j=0;j<4;j++){
  const x=29+j*242
  label(person.muscles[j],x,729,23,ink,620)
  label(['髋力矩','髋屈角','膝力矩','前倾角'][j],x+201,729,17,gray,500,'right')
  for(let i=0;i<2;i++){
   const y=776+39*i
   const moment=d.moments[0][f][j][i]
   let st=d.state[f][j][i]
   if(moment<0&&st===1)st=0
   label(i?'右':'左',x,y,20,gray)
   box(x+30,y-5,111,10,'#e0eae5',5)
   const v=moving&&moment>=0?Math.min(1,moment/[1.9,145,1.25,90][j]):0
   if(v>0)box(x+30,y-5,Math.max(2,v*111),10,lines[st],5)
   label(tags[st],x+201,y,18,[gray,green,red][st],550,'right')
  }
 }
 label('条长示意运动角度或杠铃外力矩变化，不能据此判断各肌肉的出力比例。',35,861,19,gray)
 box(983,712,1,151,'#d9e3de')
 label(moving?'本次 · '+r.headline:'如何使用本视频',1010,734,23,moving&&r.events.length?red:green,620)
 write(moving?r.cue:'配合实拍观察髋膝与杠铃轨迹。需要定格、旋转视角或查看长期建议时，请打开同目录内的离线回放。',1010,778,552)
 box(0,890,1600,10,'#dbe9e2');box(0,890,1600*(f+1)/meta.n,10,green)
 return paper.toDataURL('image/jpeg',.938).split(',')[1]
}
window.renderSet=async({index,info,dat,model64})=>{
 const bytes=Uint8Array.from(atob(model64),v=>v.charCodeAt(0))
 person=index;meta=info;d=dat;who=index.name;d.person=meta.id[0]
 const g=await model.parse(bytes.buffer)
 if(!g)throw Error('WebGL 2 required to render clips')
 model.mount(g,d,0,meta.reps[0])
 return [meta.n,el('gl').width]
}
window.renderBatch=([lo,hi])=>{
 const out=[]
 for(let f=lo;f<hi;f++)out.push(paint(f))
 return out
}
