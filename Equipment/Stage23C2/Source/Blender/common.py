import bpy, math, random, json, hashlib, os, sys
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'Export/FBX'; TEX=ROOT/'Export/Textures'; PRE=ROOT/'Preview'; MAN=ROOT/'Manifest'
for p in [OUT,TEX,PRE,MAN]: p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=1; sc.render.fps=30
# palette from approved handpainted fantasy style; atlas generated below with procedural microvariation and gradients.
PALETTE={
'skin':(0.69,.39,.22),'skinShadow':(.49,.24,.13),'skinLight':(.82,.54,.34),'hair':(.075,.046,.035),'hairLight':(.16,.095,.060),
'teal':(.035,.15,.17),'tealLight':(.075,.24,.24),'tealDark':(.02,.09,.10),'trim':(.47,.28,.095),'copper':(.64,.38,.105),'copperLight':(.83,.55,.20),'copperDark':(.25,.13,.045),
'leather':(.23,.10,.045),'leatherLight':(.36,.18,.07),'leatherDark':(.10,.045,.023),'steel':(.28,.31,.31),'steelLight':(.56,.59,.55),'steelDark':(.12,.14,.14),
'pants':(.105,.12,.115),'pantsLight':(.16,.18,.16),'white':(.68,.63,.46),'eye':(.065,.043,.024),'gold':(.95,.59,.12),
'goblin':(.32,.41,.11),'goblinLight':(.48,.53,.18),'goblinDark':(.18,.26,.055),'goblinEar':(.38,.27,.095),'rust':(.40,.19,.066),'tooth':(.78,.67,.40),'ochre':(.48,.27,.075),'black':(.025,.020,.016),'cloth':(.21,.17,.105),'jade':(.08,.40,.26),'jadeLight':(.24,.68,.43),'jadeDark':(.04,.20,.13),'amber':(.98,.43,.035),'amberLight':(1,.72,.13),'amberDark':(.55,.16,.015),'ivory':(.68,.59,.41)}
KEYS=list(PALETTE); N=8; CELL=64; SIZE=N*CELL; rng=random.Random(23)
im=bpy.data.images.new('T_C2_EquipmentAtlas_BaseColor',width=SIZE,height=SIZE,alpha=False)
pixels=[]
for y in range(SIZE):
 for x in range(SIZE):
  k=(y//CELL)*N+x//CELL
  c=PALETTE[KEYS[k]] if k<len(KEYS) else (.1,.1,.1)
  t=(.90+.15*(y%CELL)/(CELL-1)+.03*sin(x*.62+y*.25)+.016*rng.random())
  pixels.extend((min(1,c[0]*t),min(1,c[1]*t),min(1,c[2]*t),1))
im.pixels.foreach_set(pixels);im.filepath_raw=str(TEX/'T_C2_EquipmentAtlas_BaseColor.png');im.file_format='PNG';im.save(); im.pack()
mat=bpy.data.materials.new('MAT_C2_EquipmentAtlas');mat.use_nodes=True
n=mat.node_tree.nodes;bs=n.get('Principled BSDF');bs.inputs['Roughness'].default_value=.79;tex=n.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear';tex.extension='CLIP';mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
def unit(v):return Vector(v).normalized()
def lerp(a,b,t):return a+(b-a)*t
def rgbkey(k):return k
class Builder:
 def __init__(self,low=False):self.v=[];self.f=[];self.c=[];self.w=[];self.low=low
 def add(self,verts,faces,col,weights):
  off=len(self.v);self.v.extend(tuple(v) for v in verts)
  self.f.extend(tuple(off+i for i in f) for f in faces)
  self.c.extend(col if isinstance(col,list) else [col]*len(faces))
  self.w.extend(weights if isinstance(weights,list) else [weights]*len(verts))
 def loft(self, profiles, axis, sides, color, weights, phase=0, cap=True):
  # profiles centered, elliptical cross sections; axis defines longitudinal tangent.
  sides=min(sides,7) if self.low else sides
  A=unit(axis); B=unit((0,1,0)) if abs(A.y)<.85 else unit((1,0,0)); B=(B-A*B.dot(A)).normalized(); C=A.cross(B).normalized()
  vs=[];fs=[];cs=[];ws=[]
  for idx,(center,r1,r2) in enumerate(profiles):
   for i in range(sides):
    a=2*pi*i/sides+phase; p=Vector(center)+B*(r1*cos(a))+C*(r2*sin(a))
    vs.append(p);ws.append(weights[idx] if isinstance(weights,list) else weights)
  for j in range(len(profiles)-1):
   for i in range(sides):
    a=j*sides+i;b=j*sides+(i+1)%sides;c=b+sides;d=a+sides
    fs.extend([(a,b,c),(a,c,d)]);cs.extend([color[j] if isinstance(color,list) else color]*2)
  if cap:
   vs.append(Vector(profiles[0][0]));ws.append(weights[0] if isinstance(weights,list) else weights);z=len(vs)-1
   for i in range(sides):fs.append((z,(i+1)%sides,i));cs.append(color[0] if isinstance(color,list) else color)
   vs.append(Vector(profiles[-1][0]));ws.append(weights[-1] if isinstance(weights,list) else weights);z=len(vs)-1;off=(len(profiles)-1)*sides
   for i in range(sides):fs.append((z,off+i,off+(i+1)%sides));cs.append(color[-1] if isinstance(color,list) else color)
  self.add(vs,fs,cs,ws)
 def ell(self,center,scale,color,bone,sides=10,rings=6,tilt=0):
  # Z-oriented faceted ellipse, no degenerate faces
  x,y,z=center;rx,ry,rz=scale;pr=[]
  if self.low:sides=min(sides,6);rings=min(rings,3)
  for j in range(1,rings):
   t=-pi/2+pi*j/rings
   pr.append(((x,y+tilt*sin(t),z+rz*sin(t)),ry*cos(t),rx*cos(t)))
  if len(pr)<2:return
  self.loft(pr,(0,0,1),sides,color,{bone:1})
 def limb(self,start,end,r0,r1,color,bone,sides=10):
  P=Vector(start);Q=Vector(end);d=Q-P
  self.loft([(P,r0*.72,r0*.8),(P+d*.15,r0,r0),(P+d*.65,r1*1.12,r1),(Q,r1*.83,r1*.85)],d,sides,color,{bone:1})
 def chain(self,start,mid,end,radii,color,b1,b2,sides=10):
  A=Vector(start);B=Vector(mid);C=Vector(end);axis=C-A
  p=[(A,radii[0],radii[0]),(A.lerp(B,.42),radii[1],radii[1]),(A.lerp(B,.84),radii[2],radii[2]),(B,radii[2],radii[2]),(B.lerp(C,.16),radii[2],radii[2]),(B.lerp(C,.54),radii[3],radii[3]),(C,radii[4],radii[4])]
  w=[{b1:1},{b1:1},{b1:.8,b2:.2},{b1:.5,b2:.5},{b1:.2,b2:.8},{b2:1},{b2:1}]
  self.loft(p,axis,sides,color,w)
 def box(self,center,scale,color,bone,bevel=.18):
  # beveled cuboid via 4 eight-corner rings; scale interpreted half extents
  x,y,z=center;rx,ry,rz=scale; b=min(rx,ry)*bevel
  q=[(-rx+b,-ry), (rx-b,-ry),(rx,-ry+b),(rx,ry-b),(rx-b,ry),(-rx+b,ry),(-rx,ry-b),(-rx,-ry+b)]
  vs=[];fs=[]
  rings=[(z-rz,1),(z+rz,1)] if self.low else [(z-rz,.86),(z-rz*.78,1),(z+rz*.78,1),(z+rz,.86)]
  for zz,fac in rings:
   vs.extend([(x+a*fac,y+c*fac,zz) for a,c in q])
  for j in range(len(rings)-1):
   for i in range(8):
    a=j*8+i;b=j*8+(i+1)%8;fs.extend([(a,b,b+8),(a,b+8,a+8)])
  off=(len(rings)-1)*8
  for i in range(1,7):fs.extend([(0,i+1,i),(off,off+i,off+i+1)])
  self.add(vs,fs,color,{bone:1})
 def prism(self,polygon,depth,col,bone,axis='Y'):
  # angular polygon x,z: front/back, coordinates x,z absolute and center depth y
  vs=[(x,depth[0],z) for x,z in polygon]+[(x,depth[1],z) for x,z in polygon];L=len(polygon);fs=[]
  for j in range(1,L-1):fs.extend([(0,j,j+1),(L,L+j+1,L+j)])
  for i in range(L):
   k=(i+1)%L;fs.extend([(i,k,k+L),(i,k+L,i+L)])
  self.add(vs,fs,col,{bone:1})
 def mesh(self,name,rig=None):
  me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(self.v,[],self.f);me.update()
  obj=bpy.data.objects.new(name,me);sc.collection.objects.link(obj);me.materials.append(mat)
  uv=me.uv_layers.new(name='UVMap')
  # per-face UVs occupy valid atlas subtiles; inset four texels for mip padding.
  # projection along largest two local extents, same layout for all faces.
  for p,col in zip(me.polygons,self.c):
   k=KEYS.index(col);tx=(k%N)*CELL;ty=(k//N)*CELL
   verts=[Vector(self.v[me.loops[i].vertex_index]) for i in p.loop_indices]
   normal=(verts[1]-verts[0]).cross(verts[2]-verts[0]); drop=max(range(3),key=lambda i:abs(normal[i])); axes=[i for i in range(3) if i!=drop]
   mn=[min(v[a] for v in verts) for a in axes];mx=[max(v[a] for v in verts) for a in axes]
   for l,v in zip(p.loop_indices,verts):
    a,b=[(v[i]-lo)/(hi-lo) if hi-lo>1e-7 else .5 for i,lo,hi in zip(axes,mn,mx)]
    uv.data[l].uv=((tx+5+a*(CELL-10))/SIZE,(ty+5+b*(CELL-10))/SIZE)
  if rig:
   groups={}
   for i,w in enumerate(self.w):
    assert abs(sum(w.values())-1)<1e-5
    for b,v in w.items():
     if not b:continue
     if b not in groups:groups[b]=obj.vertex_groups.new(name=b)
     groups[b].add([i],v,'REPLACE')
   obj.parent=rig;mod=obj.modifiers.new('Skin','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
  # Fix normals for all closed components, preserve intentionally shaped triangles
  bpy.context.view_layer.objects.active=obj;obj.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT');obj.select_set(False)
  return obj
