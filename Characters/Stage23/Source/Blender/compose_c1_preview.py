from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview'
W,H=1600,1080;b=Image.new('RGB',(W,H),'#202824');d=ImageDraw.Draw(b)
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';font=lambda s:ImageFont.truetype(F,s)
d.text((32,24),'SMALL ARPG  /  C1 CHARACTER SAMPLE',fill='#F0DAB0',font=font(36))
d.text((33,76),'Actual Blender skinned meshes • studio exposure lifted for inspection • not concept art',fill='#BDC6B5',font=font(18))
lut=[min(255,round((v/255)**.78*255)) for v in range(256)]*3
def tile(path,box,title):
 im=Image.open(P/path).convert('RGB').point(lut)
 im=ImageOps.fit(im,(box[2],box[3]),method=Image.Resampling.LANCZOS)
 b.paste(im,(box[0],box[1]));d.rectangle((box[0],box[1]+box[3]-28,box[0]+box[2],box[1]+box[3]),fill='#202824')
 d.text((box[0]+9,box[1]+box[3]-26),title,fill='#F0DAB0',font=font(17))
for row,(nm,desc) in enumerate([('Adventurer','1.75m / 4,840 tris / Teal adventurer'),('Goblin','1.24m / 2,620 tris / Goblin raider')]):
 y=130+row*460;d.text((28,y),desc,fill='#F0DAB0',font=font(24))
 for j,v in enumerate(['Front','Side','Back','Attack']):
  tile(nm+'_'+v+'.png',(30+j*393,y+36,380,415),v)
b.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(P/'C1_Overview.png',optimize=True)
