function exportCsv(){
 const a=document.createElement('a')
 a.href='tables/coaching.csv';a.download='68次动作评分与建议.csv'
 document.body.append(a);a.click();a.remove()
}
function exports(){
 const file=(path,label,filename,ico,id='')=>`<a class="download" href="${path}" download="${escaped(filename)}" id="${id||'file-'+ico}">${glyph(ico)}<span>${escaped(label)}</span>${glyph('Download')}</a>`
 const current=!ready?'':`<h3>${escaped(person().name)} · 第 ${key[1]} 组</h3>
 ${file('muscle/'+key+'.glb','动态肌群模型 · GLB',meta.name+'_肌群.glb','Box','downloadModel')}
 ${file('tables/muscle-'+key+'.csv','逐帧肌群数据 · CSV',meta.name+'_肌群.csv','Activity','muscleFrame')}
 ${file('tables/'+key+'.csv','原始三维轨迹 · CSV',meta.name+'_逐帧.csv','Route','framePositions')}`
 modal('复盘资料',current+`<h3>全部 10 组</h3>
 ${file('review.pdf','40 页逐次报告与复测计划 · PDF','卧推逐次复盘.pdf','BookOpen','getPdf')}
 ${file('tables/coaching.csv','全部 68 次评分与建议 · CSV','68次动作评分与建议.csv','ClipboardList','fullScore')}
 <div class="quick"><a href="review.pdf" target="_blank" rel="noopener">打开报告</a><a href="recordings/highlights.mp4" target="_blank" rel="noopener">观看 49 秒速览</a></div>
 <p>独立模型保留整组动作、肌肉形变和红绿灰提示。请使用支持 glTF 动画与变形目标的播放器。网页亮度随外力矩假设变化。</p>
 <p>本页公开可见。资料含姓名和训练画面，转载前请先征得相关人员同意。</p>`)
}
