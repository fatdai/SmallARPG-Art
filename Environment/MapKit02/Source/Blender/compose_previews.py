from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import json,os
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview';m=json.loads((ROOT/'Manifest/mapkit02.json').read_text())['assets']
font=os.environ.get('FONT_PATH','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def f(n):return ImageFont.truetype(font,n,index=2)
BG='#202928';BOX='#303c37';TEXT='#e7d9bc';GOLD='#d3a971'
for start,end,name,title,cols in [(0,8,'Terrain_Overview.png','地表及过渡模块 · 8 件',4),(8,25,'Environment_Overview.png','环境及地标 · 17 件',5)]:
 rows=(end-start+cols-1)//cols;w=cols*315+30;h=rows*320+100;im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im);d.text((25,17),'MAP KIT 02   |   '+title,font=f(34),fill=TEXT)
 for i,r in enumerate(m[start:end],start):
  k=i-start;x=18+k%cols*315;y=76+k//cols*320;d.rounded_rectangle((x,y,x+299,y+303),radius=7,fill=BOX)
  pic=Image.open(P/f'{i:02d}_iso.png').convert('RGB').resize((290,246),Image.Resampling.LANCZOS);im.paste(pic,(x+4,y+4))
  d.text((x+7,y+251),r['assetId'].split('mapkit02.')[1],font=f(16),fill=GOLD)
  d.text((x+7,y+276),f"{r['moduleExtentXZ'][0]}×{r['moduleExtentXZ'][1]} m  ·  {r['triangles']} tris",font=f(15),fill=TEXT)
 im.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(P/name,optimize=True)
p=Image.open(P/'Assembly.png').convert('RGB');im=Image.new('RGB',(p.width,p.height+80),BG);im.paste(p,(0,80));d=ImageDraw.Draw(im);d.text((28,15),'MAP KIT 02  |  营地 / 林地 / 石道模块拼装预览（Blender 实际网格）',font=f(31),fill=TEXT);im.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(P/'Assembly_Review.png',optimize=True)
