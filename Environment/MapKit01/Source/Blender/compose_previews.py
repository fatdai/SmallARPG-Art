"""Assemble review boards from actual Blender renders and validated metadata.
No fictitious AI geometry/dimension text; all labels from mapkit01.json.
Run after build_mapkit.py. Requires Pillow and Noto Sans CJK (or set FONT_PATH).
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import json,os
ROOT=Path(__file__).resolve().parents[2]; PRE=ROOT/'Preview'; CON=ROOT/'Concepts'; MAN=ROOT/'Manifest'
OUT=PRE/'Boards';OUT.mkdir(exist_ok=True)
FONT=os.environ.get('FONT_PATH','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def f(n):return ImageFont.truetype(FONT,n,index=2)
FONT_TITLE=f(34);FONT_SUB=f(20);FONT_BODY=f(21);FONT_TAG=f(18);FONT_TINY=f(15)
BG='#1b2323';BOX='#2b3331';LINE='#927449';TEXT='#f1e6d0';MUTED='#c1c2b4';GOLD='#e2bd7a';TEAL='#65b3a2';RED='#b36d57'
names=['石砖地面','直墙','L 型墙角','木门','松树','苔藓岩石']
short=['1×1 地砖','2×1 直墙','2×2 转角','3×1 动态门','1 格树干','2×1 岩石']
data=json.loads((MAN/'mapkit01.json').read_text())['assets']
def img(name):return Image.open(PRE/name).convert('RGB')
def png_save(im,path):
    im.convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(path,optimize=True)
def paste_fit(c,p,box):
    x,y,w,h=box
    im=ImageOps.contain(p,(w,h),Image.Resampling.LANCZOS)
    c.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
def footprint(d,rec,x,y,sz=40):
    nx,nz=rec['moduleExtentXZ'];static={tuple(v) for v in rec['staticFootprint']};dynamic={tuple(v) for v in rec['dynamicFootprint']}
    for iz in range(nz):
        for ix in range(nx):
            a=x+ix*sz; b=y+(nz-1-iz)*sz
            col=RED if (ix,iz) in static else GOLD if (ix,iz) in dynamic else '#425550'
            d.rectangle((a,b,a+sz-2,b+sz-2),fill=col,outline=TEXT,width=1)
            if (ix,iz)==(0,0):d.ellipse((a+sz/2-5,b+sz/2-5,a+sz/2+5,b+sz/2+5),fill=TEXT)
    d.text((x-6,y+nz*sz+4),'+X →',font=FONT_TINY,fill=MUTED)
    d.text((x+nx*sz+7,y+1),'+Z ↑',font=FONT_TINY,fill=MUTED)
def footer(c,d):
    d.line((30,c.height-49,c.width-30,c.height-49),fill=LINE,width=1)
    d.text((35,c.height-42),'SMALLARPG  •  MAP KIT 01 / v0.2    |    Blender 实际网格渲染 · 非 AI 概念图',font=FONT_TINY,fill=MUTED)
for i,rec in enumerate(data,1):
    c=Image.new('RGB',(1152,1152),BG);d=ImageDraw.Draw(c)
    d.text((30,18),f'{i:02d}  {names[i-1]}  /  {short[i-1]}',font=FONT_TITLE,fill=TEXT)
    d.text((34,67),rec['assetId'],font=FONT_SUB,fill=GOLD)
    d.line((30,102,1122,102),fill=LINE,width=2)
    for k,lab in enumerate(['iso','front','side','top']):
        x=30+(k%2)*553;y=118+(k//2)*429
        d.rounded_rectangle((x,y,x+535,y+412),radius=9,fill=BOX)
        paste_fit(c,img(f'{i:02d}_{lab}.png'),(x+10,y+7,515,369))
        d.text((x+16,y+377),{'iso':'三分之四视角','front':'正视 +Z','side':'侧视 +X','top':'俯视 +Y'}[lab],font=FONT_TAG,fill=TEXT)
    b=rec['visualBoundsXYZ']['size'];d.text((32,984),f'尺寸 X×Y×Z  {b[0]:.2f} × {b[1]:.2f} × {b[2]:.2f} m    |    {rec["triangles"]:,} tris',font=FONT_BODY,fill=TEXT)
    d.text((32,1021),'静态 / 动态格；白点 = 逻辑根锚点 (0,0)',font=FONT_TAG,fill=MUTED)
    footprint(d,rec,838,977,35)
    footer(c,d);png_save(c,OUT/f'{i:02d}_Review.png')
# Single page six-sample overview, 3 columns × 2 rows.
c=Image.new('RGB',(1536,1110),BG);d=ImageDraw.Draw(c)
d.text((30,18),'MAP KIT 01  |  六类地图样板',font=f(42),fill=TEXT)
d.text((34,77),'原创低面网格 · 1m 逻辑格 · 统一暖灰石材 / 棕木 / 青绿森林',font=FONT_SUB,fill=GOLD)
for i,rec in enumerate(data,1):
    x=28+((i-1)%3)*500;y=131+((i-1)//3)*442
    d.rounded_rectangle((x,y,x+480,y+425),radius=12,fill=BOX)
    paste_fit(c,img(f'{i:02d}_iso.png'),(x+8,y+6,464,342))
    d.text((x+16,y+355),f'{i:02d}  {names[i-1]}',font=f(24),fill=TEXT)
    d.text((x+17,y+390),f'{short[i-1]} · {rec["triangles"]:,} tris',font=FONT_TAG,fill=MUTED)
footer(c,d);png_save(c,OUT/'00_Six_Asset_Overview.png')
# Gate open/closed comparison.
c=Image.new('RGB',(1270,755),BG);d=ImageDraw.Draw(c)
d.text((29,20),'动态门  |  固定门框 + 独立门扇',font=FONT_TITLE,fill=TEXT)
for k,(file,label) in enumerate([('04_iso.png','关闭外观'),('04_open.png','开启示意')]):
    x=26+k*623;d.rounded_rectangle((x,85,x+598,666),radius=10,fill=BOX)
    paste_fit(c,img(file),(x+8,92,582,535));d.text((x+15,628),label,font=FONT_BODY,fill=TEXT)
d.text((32,684),'两侧门柱静态占地；中心格动态占地。Unity 可隐藏门扇或按独立合页实现动画。',font=FONT_TAG,fill=MUTED)
png_save(c,OUT/'Gate_Closed_Open.png')
# Actual assembled seam fixture; preserve full resolution before efficient palette conversion.
c=Image.new('RGB',(1440,1095),BG);d=ImageDraw.Draw(c)
d.text((34,18),'MAP KIT 01  |  拼接与视觉尺度验证',font=FONT_TITLE,fill=TEXT)
d.text((35,67),'11×7 单层拼接地面 · 两段直墙 · 动态门 · L 转角 · 树 / 岩石 · 1.75m 青绿参照体（含树冠净空）',font=FONT_SUB,fill=GOLD)
paste_fit(c,img('Assembly_Orthographic.png'),(12,105,1416,934));footer(c,d);png_save(c,OUT/'Assembly_Review.png')
print('Review boards:',len(list(OUT.glob('*.png'))))
