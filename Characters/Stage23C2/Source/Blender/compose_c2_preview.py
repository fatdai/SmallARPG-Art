from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
P=Path(__file__).resolve().parents[2]/'Preview'
W,H=1640,1720;b=Image.new('RGB',(W,H),'#202824');d=ImageDraw.Draw(b)
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';font=lambda s:ImageFont.truetype(F,s)
d.text((28,20),'SMALL ARPG  /  C2 ENEMY & ARMOR PRODUCTION',fill='#F0DAB0',font=font(38))
d.text((30,74),'Actual Blender skinned meshes and actions • studio exposure lifted for inspection',fill='#BDC6B5',font=font(18))
lut=[min(255,round((v/255)**.77*255)) for v in range(256)]*3
def tile(path,x,y,w,h,title):
 im=Image.open(P/path).convert('RGB').point(lut);im=ImageOps.contain(im,(w,h),method=Image.Resampling.LANCZOS)
 b.paste(im,(x+(w-im.width)//2,y));d.rectangle((x,y+h-27,x+w,y+h),fill='#202824');d.text((x+8,y+h-26),title,fill='#F0DAB0',font=font(16))
for row,(n,desc) in enumerate([('Undead','1.85m • 2,620 tris • hooded skeletal sentinel'),('Guardian','2.05m • 3,480 tris • stone guardian'),('Boss','2.50m • 4,020 tris • crowned elite')]):
 y=119+row*410;d.text((30,y),desc,fill='#F0DAB0',font=font(24))
 for j,v in enumerate(['Idle','Front','Side','Back','Phase2' if n=='Boss' else 'Attack']):
  tile(n+'_'+v+'.png',26+j*322,y+37,308,354,v if v!='Phase2' else 'Phase 2 rune overlay')
y=1360;d.text((30,y),'Player-compatible equipment overlays • actual pinned C1 hero rig',fill='#F0DAB0',font=font(24))
tile('LeatherArmor.png',30,y+34,490,315,'Leather / 632 tris');tile('BronzeArmor.png',520,y+34,490,315,'Bronze / 844 tris')
d.text((1050,y+64),'Exact C1 rest-matrix match\nSingle skinned overlay\nNo duplicate player body\nOne equipped armor at a time\nBoss phase mesh separate',fill='#BDC6B5',font=font(21),spacing=9)
b.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(P/'C2_Overview.png',optimize=True)
