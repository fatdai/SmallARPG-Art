"""Original deterministic PBR base-color textures; no third-party image content.
Palette is selected to match the approved hand-painted fantasy direction.
Run with Python 3, Pillow and NumPy. No external downloads.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random, math
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Export'/'Textures'
OUT.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(82)
def periodic_noise(n, res):
    """Tileable low-frequency interpolated noise."""
    arr=rng.normal(0,1,(res,res))
    x=np.arange(n)*res/n; i=np.floor(x).astype(int); f=x-i; f=f*f*(3-2*f)
    a=arr[i[:,None]%res,i[None,:]%res]; b=arr[i[:,None]%res,(i[None,:]+1)%res]
    c=arr[(i[:,None]+1)%res,i[None,:]%res]; d=arr[(i[:,None]+1)%res,(i[None,:]+1)%res]
    return (1-f[:,None])*(a*(1-f[None,:])+b*f[None,:])+f[:,None]*(c*(1-f[None,:])+d*f[None,:])
# Swatches are indexed from top left row-major, UV padding avoids bleeding.
PALETTE=[
('stone_a',(111,101,86),'stone'),('stone_b',(134,120,101),'stone'),('stone_c',(92,93,79),'stone'),('cap',(143,126,104),'stone'),
('mortar',(82,78,63),'stone'),('moss_stone',(110,121,53),'moss'),('wood',(113,77,49),'wood'),('wood_light',(143,102,62),'wood'),
('iron',(77,73,64),'metal'),('brass',(164,119,54),'metal'),('bark',(91,65,43),'wood'),('bark_lite',(121,88,56),'wood'),
('pine_dark',(30,53,39),'pine'),('pine_mid',(47,75,43),'pine'),('pine_lite',(80,99,44),'pine'),('teal',(55,90,83),'stone')]
N=256
atlas=np.zeros((1024,1024,3),dtype='uint8')
xx,yy=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
for k,(name,color,kind) in enumerate(PALETTE):
    n=periodic_noise(N,5)*4.5+periodic_noise(N,15)*2.7+periodic_noise(N,35)*1.2
    if kind=='wood':
        n+=np.sin(2*np.pi*(16*xx+.21*np.sin(2*np.pi*yy*2)))*3
        n+=np.sin(2*np.pi*(7*xx+.09*np.cos(2*np.pi*yy*3)))*2
    if kind=='pine': n+=periodic_noise(N,9)*3.5
    if kind=='moss': n+=periodic_noise(N,20)*5
    if kind=='metal': n*=.55
    base=np.broadcast_to(np.array(color)[None,None,:],(N,N,3)).astype(float).copy()
    if kind=='moss':
        weight=np.clip((periodic_noise(N,4)+.42)*1.3,0,1)[...,None]
        base=base*weight+np.array((118,107,87))[None,None,:]*(1-weight)
    rgb=np.clip(base+n[:,:,None],0,255).astype('uint8')
    row,col=divmod(k,4); atlas[row*N:(row+1)*N,col*N:(col+1)*N,:]=rgb
Image.fromarray(atlas).quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(OUT/'T_M01_Atlas_BaseColor.png',optimize=True)
# Exact 1m seamless modular stone paving. The four boundaries finish in the
# same mortar color; intrinsic stone edge highlights are symmetric, not baked sun/shadows.
S=1024
field=Image.new('RGB',(S,S),(77,72,61))
draw=ImageDraw.Draw(field)
pr=random.Random(18)
# Repeating masonry, irregular but controlled pavers, no perspective.
rows=[0,300,675,1024]
cols=[[0,340,691,1024],[0,235,610,1024],[0,392,735,1024]]
for y0,y1,xs in zip(rows[:-1],rows[1:],cols):
    for x0,x1 in zip(xs[:-1],xs[1:]):
        gap=9
        # Broad bevel-like painted intrinsic edges, no directional illumination.
        a,b,c,d=x0+gap,y0+gap,x1-gap,y1-gap
        q=pr.randint(13,30)
        poly=[(a+q,b),(c-q,b+pr.randint(-3,6)),(c,b+q),(c-pr.randint(0,8),d-q),(c-q,d),(a+q,d-pr.randint(0,9)),(a,d-q),(a+pr.randint(0,7),b+q)]
        col=pr.choice([(126,114,97),(137,124,105),(114,107,91),(144,126,105),(123,115,98)])
        draw.polygon(poly,fill=tuple(max(0,v-22) for v in col))
        cx,cy=(a+c)/2,(b+d)/2
        p2=[(int(cx+(x-cx)*.95),int(cy+(y-cy)*.94)) for x,y in poly]
        draw.polygon(p2,fill=col)
        p3=[(int(cx+(x-cx)*.89),int(cy+(y-cy)*.88)) for x,y in poly]
        draw.polygon(p3,fill=tuple(min(255,v+3) for v in col))
        # Moss in restrained small interior crevices.
        if pr.random()<.44:
            gx=a+q; gy=d-10
            draw.polygon([(gx,gy),(gx+23,gy-11),(gx+42,gy+2),(gx+29,gy+7)],fill=(106,115,59))
f=np.asarray(field).astype(float)
noise=periodic_noise(S,12)*3.0+periodic_noise(S,37)*1.2
f=np.clip(f+noise[:,:,None],0,255).astype('uint8')
# Explicit identical tile edges (not a photographic tile approximation).
f[0,:,:]=f[-1,:,:]=(77,72,61);f[:,0,:]=f[:,-1,:]=(77,72,61)
Image.fromarray(f).quantize(colors=192,method=Image.Quantize.MEDIANCUT).save(OUT/'T_M01_Floor_Stone_BaseColor.png',optimize=True)
print('Generated two original, deterministic color textures:',OUT)
