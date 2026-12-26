from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview'
def f(n):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n,index=2)
im=Image.new('RGB',(1350,730),'#202928');d=ImageDraw.Draw(im);d.text((26,14),'SMALL ARPG   |   C2 武器与饰品',font=f(38),fill='#e9dbc2');d.text((29,66),'实际 Blender 模型渲染 · 独立网格 / 纹理 / 绑定点',font=f(22),fill='#d2a878')
for i,(n,sub) in enumerate([('亡灵守卫长枪','1.35m / WeaponSocket_R'),('铜制琥珀护符','Chest / 真实可见饰品'),('翡翠吊坠','Chest / 真实可见饰品')]):
 x=22+i*442;d.rounded_rectangle((x,108,x+424,700),radius=10,fill='#303c37')
 pic=Image.open(P/f'{i:02d}_iso.png').convert('RGB');im.paste(pic,(x+2,109))
 d.text((x+14,646),n,font=f(24),fill='#e9dbc2');d.text((x+14,676),sub,font=f(16),fill='#c5b08a')
im.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(P/'Equipment_Overview.png',optimize=True)
