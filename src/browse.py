from lib import *
from PIL import Image,ImageDraw
from io import BytesIO
def contact(k,w=172,h=188,tmin=0,dt=2.,ncol=8):
 v=Video(k);ts=np.arange(tmin,v.ts[-1],dt)
 grid=Image.new('RGB',(w*ncol,h*((len(ts)+ncol-1)//ncol)))
 for j,t in enumerate(ts):
  ph=Image.open(BytesIO(v.raw(v.frame(t))))
  w0=int(720*h/w);y=580-w0//2
  ph=ph.crop((0,y,720,y+w0)).resize((w,h))
  ImageDraw.Draw(ph).text((3,4),'%g'%t,'white',stroke_width=2,stroke_fill='black')
  grid.paste(ph,((j%ncol)*w,j//ncol*h))
 grid.save('review/seq'+k+'.jpg',quality=87)
if __name__=='__main__':
 for p in sys.argv[1:] or pairs:
  contact(p+('1' if p[1] not in '12' else '2'))
