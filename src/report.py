from bench_config import CODE, fill_template
from lib import *
import csv
s=fill_template(CODE/'web/report.html')
rows=[]
with open('交付/数据/10组汇总.csv',encoding='utf-8-sig') as f:
 for row in list(csv.reader(f))[1:]:
  p=codes[names.index(row[0])]+row[1]
  person=row[0]+row[1]
  u='<a href="../打开回放.html#'+p+'">三维</a> <a href="../三视图/'+person+'.mp4">视频</a> <a href="../模型/'+person+'.glb" download>GLB</a> <a href="../数据/'+person+'_逐帧.csv" download>CSV</a>'
  cells=[row[0]+' '+row[1],row[2],f'{float(row[3]):.2f} – {float(row[4]):.2f}',f'{float(row[7]):+.3f}',row[9],row[10],u]
  rows.append((p,'<tr><td>'+'</td><td>'.join(cells)+'</td></tr>'))
s=s.replace('@@FILES@@',''.join(x for _,x in sorted(rows,reverse=False,key=lambda e:(0 if e[0][0]=='z' else 1,e[0]))))
s=s.replace('@@NAMES@@',json.dumps({p:cname(p) for p in sorted(pairs,key=lambda k:(k[0]=='c',k[1]))},ensure_ascii=False)).replace('@@REPS@@',json.dumps(read('cache/repdata.json'),ensure_ascii=False,separators=(',',':')))
Path('交付/方法/解决方案.html').write_text(s)
