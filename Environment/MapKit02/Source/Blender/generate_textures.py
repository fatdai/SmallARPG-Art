"""Original grid-aligned terrain/material textures; all content generated from
seeded brush shapes, color/noise, and project-owned M01 stone reference.
Source terrain swatches are exact edge-compatible under quarter-turns:
corner labels NW NE SW SE in source image coordinates."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np, math, random
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Export/Textures'
N=480;T=512;PAD=16
rng=np.random.default_rng(2416)
Y,X=np.meshgrid(np.linspace(0,1,N),np.linspace(0,1,N),indexing='ij')
edge=np.minimum.reduce([X,Y,1-X,1-Y]);fade=np.clip(edge/.045,0,1)
fade=fade*fade*(3-2*fade)
def noise(n=15):
 a=rng.normal(0,1,(n,n)); return np.asarray(Image.fromarray(a.astype('float32')).resize((N,N),Image.Resampling.BICUBIC))
def strokes(base,colors,kind):
 f=Image.fromarray(np.uint8(np.clip(base,0,255)));d=ImageDraw.Draw(f,'RGBA');r=random.Random(108 if kind=='grass' else 127)
 for _ in range(1700 if kind=='grass' else 900):
  x,y=r.randrange(24,N-24),r.randrange(24,N-24);w=r.randrange(2,8);h=r.randrange(3,16 if kind=='grass' else 6)
  c=r.choice(colors)
  if kind=='grass':
   d.polygon([(x-w,y),(x+w,y+1),(x+r.randrange(-5,6),y-h)],fill=(*c,r.randrange(35,115)))
  else:
   d.ellipse((x-w,y-h,x+w,y+h),fill=(*c,r.randrange(25,95)))
 return np.asarray(f,dtype=float)
GRASS=np.array([83,102,58]);DIRT=np.array([121,96,67]);STONE=np.array([77,72,61])
def terrain(base,kind):
 a=np.broadcast_to(base,(N,N,3)).astype(float).copy();n=noise(7)*8+noise(23)*4+noise(49)*1.8
 a+=n[...,None]*np.array([1,.91,.65])
 if kind=='grass':a=strokes(a,[(60,76,41),(117,134,67),(94,111,53),(150,139,72)],kind)
 else:a=strokes(a,[(95,75,51),(161,135,93),(133,107,76),(183,152,109)],kind)
 return np.uint8(np.clip(base+(a-base)*fade[...,None],0,255))
grass=terrain(GRASS,'grass');dirt=terrain(DIRT,'dirt')
# hand-painted square-ish flagstones with mortar and subtle irregular edge nicks
def paving(seed,moss=False,broken=False):
 rr=random.Random(seed);im=Image.new('RGB',(N,N),tuple(STONE));d=ImageDraw.Draw(im)
 rows=[0,137,310,480];cols=[[0,174,331,480],[0,110,291,480],[0,196,369,480]]
 for r,(a,b) in enumerate(zip(rows[:-1],rows[1:])):
  for l,h in zip(cols[r][:-1],cols[r][1:]):
   q=rr.randint(7,14);l+=4;h-=4;t=a+4;bot=b-4
   pts=[(l+q,t),(h-q,t+rr.randint(-2,2)),(h,t+q),(h-rr.randint(0,4),bot-q),(h-q,bot),(l+q,bot-rr.randint(0,3)),(l,bot-q),(l+1,t+q)]
   col=rr.choice([(124,116,99),(139,125,103),(113,106,88),(145,130,109)])
   d.polygon(pts,fill=tuple(max(c-25,0) for c in col));cx=(l+h)/2;cy=(t+bot)/2
   d.polygon([(int(cx+(x-cx)*.96),int(cy+(y-cy)*.95)) for x,y in pts],fill=col)
   if broken and rr.random()<.70:
    x=rr.randint(l+10,h-10);y=t+4;path=[(x,y),(x+rr.randint(-16,15),int((t+bot)/2)),(x+rr.randint(-25,25),bot-4)]
    d.line(path,fill=(78,72,62),width=3);d.line([(x+2,y) for x,y in path],fill=(154,139,112),width=1)
   if moss:
    for k in range(10):
     x=rr.randint(l+2,h-2);y=rr.choice([t+rr.randint(0,17),bot-rr.randint(0,17)]);r2=rr.randint(3,12)
     d.ellipse((x-r2,y-r2*.6,x+r2,y+r2*.6),fill=rr.choice([(89,106,49),(108,119,61),(75,94,50)]))
 a=np.asarray(im,dtype=float);a+=(noise(8)*3+noise(27)*1.9)[...,None]
 # Same single-pixel mortar boundaries as MapKit01. Four border edges
 # constant so meshes can be freely rotated. Fade over 2 pixels only.
 fac=np.clip(edge*float(N)/2,0,1)
 return np.uint8(np.clip(STONE+(a-STONE)*fac[...,None],0,255))
stone=paving(312);moss=paving(41,True);broken=paving(92,False,True)
# Interpolate corner categories: 0=base grass/dirt, 1=dirt/stone.
# Edges depend only on endpoint types, not interior noise. Equal-type edges
# are constant, mixed-type edges use mirrored symmetrical smoothstep.
def blend(a,b,c):
 w=(1-X)*(1-Y)*c[0]+X*(1-Y)*c[1]+(1-X)*Y*c[2]+X*Y*c[3]
 w=np.clip((w-.34)/.32 + noise(8)*.085*fade,0,1);w=w*w*(3-2*w)
 return np.uint8(a*(1-w[...,None])+b*w[...,None])
tiles=[grass,dirt,blend(grass,dirt,[0,0,1,1]),blend(grass,dirt,[0,0,0,1]),blend(grass,dirt,[0,1,1,1]),moss,broken,blend(dirt,stone,[0,0,1,1])]
atlas=np.zeros((T*2,T*4,3),dtype=np.uint8)
for i,t in enumerate(tiles):
 r,c=divmod(i,4);atlas[r*T:(r+1)*T,c*T:(c+1)*T]=np.pad(t,((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')
# Avoid texture quantization changing exact edge relationship, use lossless RGB.
Image.fromarray(atlas).save(OUT/'T_M02_Terrain_BaseColor.png',optimize=True)
# Improved material atlas: texture-rich hand-painted strokes over 16 color groups,
# preserving v01 palette, independently owned colors. Surface details are
# lighting-neutral, UV cells padded.
pal=[(111,101,86),(134,120,101),(92,93,79),(143,126,104),(82,78,63),(100,116,57),(113,77,49),(148,111,67),(76,73,64),(173,127,59),(91,65,43),(121,88,56),(34,58,41),(49,78,45),(83,104,52),(53,88,81)]
M=256;A=np.zeros((M*4,M*4,3),dtype=np.uint8);rr=random.Random(95)
for k,col in enumerate(pal):
 n=np.array(Image.fromarray((noise(9)*5+noise(24)*3+noise(62)*1.1).astype('float32')).resize((M,M),Image.Resampling.BICUBIC))
 if k in(6,7,10,11):
  xx,yy=np.meshgrid(np.arange(M)/M,np.arange(M)/M);n+=np.sin(2*np.pi*(13*xx+.18*np.sin(yy*10)))*3
 arr=np.clip(np.array(col)[None,None,:]+n[...,None],0,255).astype(np.uint8);im=Image.fromarray(arr);d=ImageDraw.Draw(im,'RGBA')
 for j in range(300):
  x,y=rr.randrange(12,M-12),rr.randrange(12,M-12);w=rr.randrange(2,12);h=rr.randrange(2,8)
  q=rr.randrange(-25,24);c=tuple(max(0,min(255,v+q)) for v in col)
  if k in (6,7,10,11):d.line((x,y,x+rr.randrange(-3,4),y+h*3),fill=(*c,rr.randrange(20,65)),width=rr.randrange(1,3))
  elif k>=12 and k<=14:d.polygon([(x-w,y),(x+w,y),(x+rr.randrange(-5,6),y-h*2)],fill=(*c,rr.randrange(25,75)))
  else:d.ellipse((x-w,y-h,x+w,y+h),fill=(*c,rr.randrange(15,55)))
 r,c=divmod(k,4);A[r*M:(r+1)*M,c*M:(c+1)*M]=np.asarray(im)
Image.fromarray(A).quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(OUT/'T_M02_Atlas_BaseColor.png',optimize=True)
# Pure edges agree under rotations; mixed pairs compare with the same endpoint order.
for t in (grass,dirt,moss,broken):
 assert np.array_equal(t[0],t[-1]) and np.array_equal(t[:,0],t[:,-1])
assert np.array_equal(tiles[2][0],grass[0]) and np.array_equal(tiles[2][-1],dirt[-1])
assert np.array_equal(tiles[3][0],grass[0]) and np.array_equal(tiles[4][-1],dirt[-1])
print('Generated 8 exact-corner terrain swatches and 16 original material swatches')
