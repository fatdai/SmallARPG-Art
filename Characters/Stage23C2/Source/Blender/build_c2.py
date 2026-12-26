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
'goblin':(.32,.41,.11),'goblinLight':(.48,.53,.18),'goblinDark':(.18,.26,.055),'goblinEar':(.38,.27,.095),'rust':(.40,.19,.066),'tooth':(.78,.67,.40),'ochre':(.48,.27,.075),'black':(.025,.020,.016),'cloth':(.35,.27,.16),'bone':(.73,.67,.48),'boneShade':(.41,.39,.29),'boneLight':(.89,.82,.62),'hood':(.44,.31,.16),'hoodShade':(.23,.17,.09),'stone':(.27,.29,.29),'stoneLight':(.43,.44,.40),'stoneDark':(.14,.17,.17),'stoneMoss':(.27,.34,.12),'rune':(.08,.73,.59),'runeLite':(.31,.97,.71),'stoneGold':(.53,.39,.19),'ghost':(.08,.46,.40),'redRune':(.95,.27,.09)}
KEYS=list(PALETTE); N=8; CELL=64; SIZE=N*CELL; rng=random.Random(29)
im=bpy.data.images.new('T_C2_CharacterAtlas_BaseColor',width=SIZE,height=SIZE,alpha=False)
pixels=[]
for y in range(SIZE):
 for x in range(SIZE):
  k=(y//CELL)*N+x//CELL
  c=PALETTE[KEYS[k]] if k<len(KEYS) else (.1,.1,.1)
  t=(.90+.15*(y%CELL)/(CELL-1)+.03*sin(x*.62+y*.25)+.016*rng.random())
  pixels.extend((min(1,c[0]*t),min(1,c[1]*t),min(1,c[2]*t),1))
im.pixels.foreach_set(pixels);im.filepath_raw=str(TEX/'T_C2_CharacterAtlas_BaseColor.png');im.file_format='PNG';im.save(); im.pack()
mat=bpy.data.materials.new('MAT_C2_CharacterAtlas');mat.use_nodes=True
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
def pt(x,y,z):return (x,y,z)
def rescale(v,s):return tuple(t*s for t in v)
# C2 morphologies use one stable 25-bone Generic schema; source proportions distinct.
def skeleton(name,p):
 arm=bpy.data.armatures.new(name+'_Skeleton');rig=bpy.data.objects.new(name+'_Rig',arm);sc.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 bones={}
 def b(n,h,t,parent=None,deform=True):
  e=arm.edit_bones.new(n);e.head=h;e.tail=t;e.use_deform=deform;e.use_connect=False
  if parent:e.parent=bones[parent]
  bones[n]=e
 b('Root',(0,0,0),(0,0,.12),None,False);b('Hips',p['hip'],p['spine'],'Root');b('Spine',p['spine'],p['chest'],'Hips');b('Chest',p['chest'],p['neck'],'Spine');b('Neck',p['neck'],p['head'],'Chest');b('Head',p['head'],p['headtop'],'Neck')
 for side,s in [('Left',-1),('Right',1)]:
  def q(k):x,y,z=p[k];return (x*s,y,z)
  b(side+'Shoulder',p['chest'],q('shoulder'),'Chest');b(side+'UpperArm',q('shoulder'),q('elbow'),side+'Shoulder');b(side+'LowerArm',q('elbow'),q('wrist'),side+'UpperArm');b(side+'Hand',q('wrist'),q('hand'),side+'LowerArm')
  b(side+'UpperLeg',q('hipside'),q('knee'),'Hips');b(side+'LowerLeg',q('knee'),q('ankle'),side+'UpperLeg');b(side+'Foot',q('ankle'),q('toe'),side+'LowerLeg');k=q('toe');b(side+'Toes',k,(k[0],k[1]+p.get('toeLen',.055),k[2]),side+'Foot')
 h=p['wrist'];grip=(h[0]+p.get('gripOffset',.055),h[1]+.012,h[2]);b('WeaponSocket_R',grip,(grip[0],grip[1],grip[2]+.1),'RightHand',False)
 b('HeadSocket',p['headtop'],(0,p['headtop'][1],p['headtop'][2]+.07),'Head',False);b('BackSocket',(0,-p.get('backDepth',.12),p['chest'][2]),(0,-p.get('backDepth',.12),p['chest'][2]+.12),'Chest',False)
 bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False);rig.show_in_front=True;return rig
def q(p,k,s):x,y,z=p[k];return Vector((s*x,y,z))
# Jagged blade-shaped wedge, beveled polygon rough stone cap; metric ring and face normals fixed.
def shard(B,start,end,width,depth,color,bone,sides=6):
 P=Vector(start);Q=Vector(end);D=Q-P
 B.loft([(P,width*.64,depth*.64),(P+D*.25,width,depth),(P+D*.65,width*.72,depth*.88),(Q,width*.06,depth*.06)],D,sides,color,{bone:1})
def line(B,ax,bx,w,col,bone,depth=.01):
 # front-facing rune/trim segmented lozenge from XZ endpoint coordinates with Y plane depth
 x,y,z=ax;X,Y,Z=bx;D=Vector((X-x,0,Z-z));side=Vector((-D.z,0,D.x)).normalized()*w
 B.prism([(x+side.x,z+side.z),(X+side.x,Z+side.z),(X-side.x,Z-side.z),(x-side.x,z-side.z)],(y-depth,y+depth),col,bone)
def undead():
 p={'hip':(0,-.015,.94),'spine':(0,0,1.07),'chest':(0,.013,1.34),'neck':(0,.018,1.52),'head':(0,.029,1.61),'headtop':(0,.026,1.80),'shoulder':(.205,0,1.44),'elbow':(.46,0,1.44),'wrist':(.705,0,1.44),'hand':(.79,0,1.44),'hipside':(.091,-.015,.93),'knee':(.098,.012,.50),'ankle':(.103,.005,.125),'toe':(.103,.145,.070)}
 rig=skeleton('Undead',p);B=Builder(True);C=Builder();A=Builder(True)
 # narrow exposed bones and dark inner spine. Ribs sit under the tattered mantle.
 B.loft([((0,-.02,.91),.064,.105),((0,.0,1.00),.069,.094),((0,.013,1.11),.065,.061),((0,.015,1.34),.066,.063),((0,.016,1.47),.052,.047)],(0,0,1),8,['boneShade','bone','bone','boneShade'],[{'Hips':1},{'Hips':.4,'Spine':.6},{'Spine':1},{'Chest':1},{'Chest':1}])
 B.loft([((0,-.003,1.47),.046,.042),((0,.016,1.63),.046,.04)],(0,0,1),8,'bone',{'Neck':.6,'Head':.4})
 # skeletal pelvis and chest rib silhouette, actual closed rib plates rather than lines.
 B.ell((0,-.008,.95),(.137,.083,.105),'boneShade','Hips',9,5)
 for i in range(4):
  z=1.12+i*.065;w=.113+.017*i
  for s in [-1,1]:
   B.loft([((s*.025,.045,z+.020),.019,.023),((s*w,.050,z+.012),.023,.023),((s*(w+.008),.012,z-.016),.017,.019)],(s,.0,-.15),7,'bone',{'Chest':1})
 # skull mask with elongated jaw, sunken black eyes, cyan eye embers.
 skullz=1.55;hy=.025
 B.loft([((0,hy+.018,skullz),.051,.052),((0,hy+.028,skullz+.042),.073,.077),((0,hy+.006,skullz+.100),.086,.097),((0,hy,skullz+.151),.080,.092),((0,hy-.009,skullz+.190),.055,.065)],(0,0,1),12,['boneShade','bone','boneLight','bone'],{'Head':1})
 for s in [-1,1]:
  B.prism([(s*.010,skullz+.141),(s*.075,skullz+.147),(s*.065,skullz+.104),(s*.022,skullz+.096)],(.102,.124),'black','Head')
  B.ell((s*.043,.127,skullz+.120),(.018,.006,.009),'runeLite','Head',8,4)
  # brow blade and cheek edges
  B.prism([(s*.014,skullz+.151),(s*.078,skullz+.158),(s*.088,skullz+.143),(s*.026,skullz+.138)],(.105,.130),'boneLight','Head')
 B.prism([(-.020,skullz+.094),(0,skullz+.115),(.020,skullz+.094),(.012,skullz+.068),(-.012,skullz+.068)],(.116,.128),'black','Head')
 B.prism([(-.055,skullz+.051),(.055,skullz+.051),(.04,skullz+.034),(-.04,skullz+.034)],(.096,.120),'black','Head')
 for i in range(5):B.box((-.042+i*.021,.120,skullz+.05),(.008,.006,.013),'boneLight','Head')
 # Hood: open front, faceted pointed cowl, high crescent rim. No full solid sphere obstructing face.
 vs=[(-.112,-.093,1.57),(.112,-.093,1.57),(.112,.018,1.61),(-.112,.018,1.61),(-.093,-.070,1.75),(.093,-.070,1.75),(.084,.073,1.74),(-.084,.073,1.74),(0,-.015,1.86)]
 C.add(vs,[(0,4,5),(0,5,1),(1,5,6),(1,6,2),(3,7,4),(3,4,0),(4,8,5),(5,8,6),(6,8,7),(7,8,4),(0,1,2),(0,2,3)],['hoodShade','hood','hood','hoodShade','hood','hoodShade','hood','hood','hood','hood','hoodShade','hoodShade'],{'Head':1})
 for s in [-1,1]:
  C.prism([(s*.085,1.75),(s*.112,1.59),(s*.085,1.56),(s*.069,1.63),(s*.063,1.72)],(.063,.109),'hood','Head')
  A.prism([(s*.069,1.74),(s*.085,1.75),(s*.112,1.59),(s*.101,1.586)],(.112,.120),'trim','Head')
 # Ragged cloak shoulder shawl, angular tattered hanging ends front/back.
 C.loft([((0,0,1.43),.117,.223),((0,0,1.47),.113,.197),((0,.01,1.53),.089,.105)],(0,0,1),12,['hood','hoodShade'],{'Chest':1})
 for s,side in [(-1,'Left'),(1,'Right')]:
  C.prism([(s*.012,1.44),(s*.205,1.41),(s*.252,1.29),(s*.188,1.315),(s*.161,1.16),(s*.119,1.23),(s*.080,1.16)],(.077,.141),'hood','Chest')
  C.prism([(s*.022,1.43),(s*.20,1.40),(s*.184,1.10),(s*.149,.94),(s*.083,1.04),(s*.049,.88)],(-.103,-.063),'hoodShade','Chest')
  # torn skirt strips follow the appropriate upper leg. Taper rather than symmetric tunic.
  p2=[(s*.026,1.00),(s*.131,1.00),(s*.164,.76),(s*.11,.81),(s*.083,.60),(s*.045,.71),(s*.028,.64)]
  C.prism(p2,(.068,.092),'hood',side+'UpperLeg');C.prism(p2,(-.102,-.078),'hoodShade',side+'UpperLeg')
  # skeletal limbs, joints connected through caps and shared weights
  sh=q(p,'shoulder',s);el=q(p,'elbow',s);wr=q(p,'wrist',s);ha=q(p,'hand',s);D=el-sh
  B.chain(sh,el,wr,[.045,.039,.031,.036,.022],'bone',side+'UpperArm',side+'LowerArm',8)
  B.ell(el,(.040,.045,.042),'boneShade',side+'LowerArm',7,5)
  # second forearm bone thin ridge and tapered gauntlet
  A.loft([(el+(wr-el)*.44,.041,.038),(wr,.030,.031)],wr-el,8,'leatherDark',{side+'LowerArm':1})
  palm=(wr+ha)/2
  B.ell(palm,(.050,.030,.033),'bone',side+'Hand',8,5)
  for i in range(4):B.limb((palm.x,palm.y+.015,palm.z+(.022-i*.015)),(palm.x+s*.046,palm.y+.025,palm.z+(.023-i*.015)),.008,.007,'boneLight',side+'Hand',6)
  A.ell(sh+Vector((s*.015,-.008,.026)),(.093,.085,.059),'hood',side+'UpperArm',8,5)
  hip=q(p,'hipside',s);kn=q(p,'knee',s);an=q(p,'ankle',s);D=an-kn
  B.chain(hip,kn,an,[.056,.046,.038,.037,.029],'boneShade',side+'UpperLeg',side+'LowerLeg',8)
  B.ell(kn,(.044,.048,.047),'bone',side+'LowerLeg',8,5)
  B.loft([(kn+D*.30,.039,.043),(kn+D*.67,.034,.040),(an+D*.14,.038,.045)],D,8,'bone',[{side+'LowerLeg':1},{side+'LowerLeg':1},{side+'LowerLeg':.55,side+'Foot':.45}])
  A.loft([(kn+D*.74,.045,.047),(an+D*.05,.044,.044)],D,8,'leather',{side+'LowerLeg':1})
  x=an.x;B.box((x,.047,.025),(.055,.12,.025),'boneShade',side+'Foot')
  B.box((x,.063,.056),(.052,.11,.040),'bone',side+'Foot')
  for i in range(3):B.ell((x+(i-1)*.034,.14,.032),(.017,.045,.018),'boneLight',side+'Foot',8,4)
 # chest sash and waist buckle / relic stone
 A.loft([((0,0,.965),.093,.151),((0,0,1.035),.094,.148)],(0,0,1),10,'leatherDark',{'Hips':1})
 A.box((0,.109,1.001),(.045,.015,.032),'stoneGold','Hips')
 A.box((0,.124,1.001),(.028,.007,.018),'leatherDark','Hips')
 objs=[B.mesh('Undead_BodySkin',rig),C.mesh('Undead_RaggedCloth',rig),A.mesh('Undead_Armor',rig)]
 return rig,objs
def guardian(name,boss=False):
 # distinct broad body, chunky limb profile; boss built geometry crown, shoulder armor, phase runes rather than rescaling alone.
 p={'hip':(0,-.03,.98),'spine':(0,-.019,1.13),'chest':(0,.005,1.48),'neck':(0,.018,1.73),'head':(0,.037,1.83),'headtop':(0,.027,2.02),'shoulder':(.32,.0,1.64),'elbow':(.67,.005,1.64),'wrist':(.94,.012,1.64),'hand':(1.08,.012,1.64),'hipside':(.17,-.015,.97),'knee':(.181,.038,.51),'ankle':(.185,.016,.17),'toe':(.185,.19,.08),'gripOffset':.077,'toeLen':.07,'backDepth':.19}
 if boss:
  p={k:(tuple(x*1.16 for x in v) if isinstance(v,tuple) else v*1.16) for k,v in p.items()}
 rig=skeleton(name,p);B=Builder();A=Builder();R=Builder();P=Builder();fac=1.16 if boss else 1.0
 def v(x,y,z):return (x*fac,y*fac,z*fac)
 def sz(x,y,z):return (x*fac,y*fac,z*fac)
 # Dark continuous stone joints under large articulated armored plates.
 body=[(v(0,-.02,.95),.145*fac,.235*fac),(v(0,-.015,1.09),.155*fac,.245*fac),(v(0,.005,1.24),.183*fac,.271*fac),(v(0,.016,1.45),.225*fac,.33*fac),(v(0,.01,1.59),.21*fac,.31*fac),(v(0,.014,1.71),.12*fac,.15*fac)]
 B.loft(body,(0,0,1),12,['stoneDark','stoneDark','stone','stone','stoneDark'],[{'Hips':1},{'Hips':.55,'Spine':.45},{'Spine':1},{'Chest':1},{'Chest':1},{'Chest':1}])
 B.loft([(v(0,.014,1.65),.092*fac,.099*fac),(v(0,.036,1.86),.087*fac,.09*fac)],(0,0,1),10,'stoneDark',{'Neck':.5,'Head':.5})
 # Head: faceted helm-like boulder fitted around recessed dark face.
 B.loft([(v(0,.025,1.79),.091*fac,.095*fac),(v(0,.041,1.85),.128*fac,.13*fac),(v(0,.026,1.97),.118*fac,.122*fac),(v(0,.017,2.035),.085*fac,.091*fac)],(0,0,1),10,['stoneDark','stone','stoneLight'],{'Head':1})
 for s in [-1,1]:
  A.prism([(s*.016*fac,1.969*fac),(s*.118*fac,1.967*fac),(s*.125*fac,1.878*fac),(s*.052*fac,1.814*fac),(s*.035*fac,1.891*fac)],(.139*fac,.167*fac),'stone','Head')
  A.prism([(s*.019*fac,1.945*fac),(s*.097*fac,1.931*fac),(s*.092*fac,1.900*fac),(s*.038*fac,1.909*fac)],(.171*fac,.179*fac),'black','Head')
  R.prism([(s*.029*fac,1.934*fac),(s*.087*fac,1.922*fac),(s*.085*fac,1.911*fac),(s*.036*fac,1.918*fac)],(.180*fac,.186*fac),'runeLite','Head')
 A.prism([(-.026*fac,1.88*fac),(0,1.92*fac),(.026*fac,1.88*fac),(.018*fac,1.83*fac),(-.018*fac,1.83*fac)],(.165*fac,.185*fac),'stoneDark','Head')
 # Torso granite plates, copper rims and recessed rune core.
 for s,side in [(-1,'Left'),(1,'Right')]:
  x=s*.172
  A.prism([(s*.031*fac,1.59*fac),(s*.254*fac,1.61*fac),(s*.303*fac,1.48*fac),(s*.266*fac,1.31*fac),(s*.105*fac,1.26*fac),(s*.054*fac,1.42*fac)],(.173*fac,.246*fac),'stone','Chest')
  A.prism([(s*.076*fac,1.58*fac),(s*.25*fac,1.598*fac),(s*.293*fac,1.48*fac),(s*.269*fac,1.459*fac),(s*.23*fac,1.562*fac),(s*.07*fac,1.55*fac)],(.247*fac,.254*fac),'stoneGold','Chest')
  A.prism([(s*.035*fac,1.25*fac),(s*.23*fac,1.25*fac),(s*.214*fac,1.115*fac),(s*.079*fac,1.08*fac)],(.147*fac,.202*fac),'stoneDark','Spine')
  # hip basalt skirt plates fixed to UpperLeg and a tapered gap, no intersecting limb connection.
  A.prism([(s*.035*fac,1.108*fac),(s*.25*fac,1.111*fac),(s*.285*fac,.84*fac),(s*.151*fac,.76*fac),(s*.087*fac,.83*fac)],(.144*fac,.225*fac),'stone','Hips')
  A.prism([(s*.06*fac,1.095*fac),(s*.239*fac,1.095*fac),(s*.271*fac,.862*fac),(s*.25*fac,.827*fac),(s*.213*fac,1.06*fac),(s*.065*fac,1.06*fac)],(.226*fac,.234*fac),'stoneGold','Hips')
  A.prism([(s*.14*fac,1.62*fac),(s*.30*fac,1.59*fac),(s*.28*fac,1.43*fac),(s*.155*fac,1.46*fac)],(-.225*fac,-.176*fac),'stoneLight','Chest')
  sh=q(p,'shoulder',s);el=q(p,'elbow',s);wr=q(p,'wrist',s);ha=q(p,'hand',s)
  # continuous dark inner limb blends skin near elbow, thick shell rigid.
  B.chain(sh,el,wr,[.116*fac,.125*fac,.093*fac,.12*fac,.076*fac],'stoneDark',side+'UpperArm',side+'LowerArm',10)
  D=el-sh
  A.loft([(sh+D*.04,.137*fac,.14*fac),(sh+D*.29,.154*fac,.16*fac),(sh+D*.65,.126*fac,.13*fac),(sh+D*.84,.109*fac,.112*fac)],D,8,['stoneLight','stone','stoneDark'],{side+'UpperArm':1})
  A.ell(el,(.109*fac,.116*fac,.111*fac),'stoneDark',side+'LowerArm',8,5)
  F=wr-el
  A.loft([(el+F*.12,.122*fac,.13*fac),(el+F*.40,.166*fac,.167*fac),(el+F*.72,.15*fac,.15*fac),(wr+F*.08,.088*fac,.099*fac)],F,8,['stoneDark','stone','stoneLight'],[{side+'LowerArm':1},{side+'LowerArm':1},{side+'LowerArm':1},{side+'LowerArm':.6,side+'Hand':.4}])
  palm=(wr+ha)/2
  A.box(palm,(.101*fac,.101*fac,.102*fac),'stone',side+'Hand')
  for i in range(3):A.box((palm.x+s*.049*fac,palm.y+.09*fac,palm.z+(i-1)*.055*fac),(.068*fac,.036*fac,.025*fac),'stoneLight',side+'Hand')
  # oversized layered polygon pauldrons, gold edging and moss patch.
  x=sh.x
  A.ell(sh+Vector((s*.017*fac,0,.054*fac)),(.206*fac,.199*fac,.158*fac),'stoneDark',side+'UpperArm',10,6)
  A.ell(sh+Vector((s*.035*fac,.004*fac,.069*fac)),(.195*fac,.186*fac,.145*fac),'stoneGold' if boss else 'stone',side+'UpperArm',9,6)
  A.ell(sh+Vector((s*.039*fac,.009*fac,.105*fac)),(.168*fac,.171*fac,.117*fac),'stoneLight',side+'UpperArm',8,5)
  # rune etched front plate on shoulder, parent upper arm so it follows impact
  cy=.200*fac;z=sh.z+.065*fac
  line(R,(x-s*.055*fac,cy,z+.04*fac),(x+s*.05*fac,cy,z-.02*fac),.014*fac,'rune' if boss else 'stoneGold',side+'UpperArm')
  line(R,(x+s*.05*fac,cy,z-.02*fac),(x+s*.10*fac,cy,z+.03*fac),.014*fac,'rune' if boss else 'stoneGold',side+'UpperArm')
  if boss:
   shard(A,sh+Vector((s*.07*fac,-.015*fac,.12*fac)),sh+Vector((s*.24*fac,-.04*fac,.30*fac)),.09*fac,.085*fac,'stoneGold',side+'UpperArm')
   shard(A,sh+Vector((s*.12*fac,-.070*fac,.08*fac)),sh+Vector((s*.30*fac,-.14*fac,.23*fac)),.07*fac,.065*fac,'stoneDark',side+'UpperArm')
   line(P,(x-s*.04*fac,.216*fac,z+.07*fac),(x+s*.11*fac,.216*fac,z+.03*fac),.022*fac,'runeLite',side+'UpperArm')
  # legs: dark joint core + stone armor extend into foot with normalized blend (no gap).
  hip=q(p,'hipside',s);kn=q(p,'knee',s);an=q(p,'ankle',s);D=kn-hip
  B.chain(hip,kn,an,[.156*fac,.151*fac,.103*fac,.12*fac,.084*fac],'stoneDark',side+'UpperLeg',side+'LowerLeg',10)
  A.loft([(hip+D*.07,.153*fac,.156*fac),(hip+D*.30,.174*fac,.166*fac),(hip+D*.70,.141*fac,.139*fac),(kn-D*.06,.107*fac,.112*fac)],D,8,['stone','stoneLight','stone'],{side+'UpperLeg':1})
  A.ell(kn,(.125*fac,.136*fac,.113*fac),'stoneDark',side+'LowerLeg',9,6)
  A.prism([(s*.092*fac,.57*fac),(s*.242*fac,.57*fac),(s*.262*fac,.46*fac),(s*.179*fac,.407*fac),(s*.084*fac,.45*fac)],(.119*fac,.171*fac),'stoneLight',side+'LowerLeg')
  F=an-kn
  A.loft([(kn+F*.09,.118*fac,.131*fac),(kn+F*.40,.157*fac,.154*fac),(kn+F*.74,.138*fac,.134*fac),(an+F*.19,.126*fac,.125*fac)],F,8,['stoneDark','stone','stoneLight'],[{side+'LowerLeg':1},{side+'LowerLeg':1},{side+'LowerLeg':1},{side+'LowerLeg':.55,side+'Foot':.45}])
  x=an.x;A.box((x,.065*fac,.035*fac),(.155*fac,.205*fac,.035*fac),'stoneDark',side+'Foot')
  A.box((x,.073*fac,.119*fac),(.145*fac,.187*fac,.073*fac),'stone',side+'Foot')
  A.box((x,.179*fac,.106*fac),(.139*fac,.085*fac,.055*fac),'stoneLight',side+'Foot')
  if s<0:A.prism([(s*.093*fac,.38*fac),(s*.245*fac,.34*fac),(s*.222*fac,.23*fac),(s*.118*fac,.26*fac)],(.156*fac,.165*fac),'stoneMoss',side+'LowerLeg')
 # faceted central crystal and angular rune lines across armor shell
 A.prism([(-.074*fac,1.57*fac),(0,1.63*fac),(.074*fac,1.57*fac),(.067*fac,1.35*fac),(0,1.30*fac),(-.067*fac,1.35*fac)],(.181*fac,.249*fac),'stoneGold','Chest')
 R.prism([(-.042*fac,1.553*fac),(0,1.598*fac),(.042*fac,1.553*fac),(.036*fac,1.383*fac),(0,1.344*fac),(-.036*fac,1.383*fac)],(.252*fac,.268*fac),'rune','Chest')
 line(R,(-.017*fac,.272*fac,1.49*fac),(.016*fac,.272*fac,1.40*fac),.008*fac,'runeLite','Chest')
 for s in [-1,1]:
  line(R,(s*.105*fac,.251*fac,1.52*fac),(s*.188*fac,.251*fac,1.46*fac),.012*fac,'stoneGold','Chest')
  line(R,(s*.188*fac,.251*fac,1.46*fac),(s*.156*fac,.251*fac,1.38*fac),.012*fac,'stoneGold','Chest')
 # distinct boss crown, crest, elongated chest mantle, and extra separately toggled rune mesh.
 if boss:
  for s in [-1,1]:
   shard(A,v(s*.076,.025,1.96),v(s*.122,-.005,2.13),.046*fac,.052*fac,'stoneGold','Head')
   shard(A,v(s*.103,-.018,1.96),v(s*.19,-.04,2.08),.036*fac,.044*fac,'stoneDark','Head')
  shard(A,v(0,.003,1.99),v(0,-.024,2.17),.046*fac,.056*fac,'stoneGold','Head')
  P.prism([(-.036*fac,1.58*fac),(0,1.637*fac),(.036*fac,1.58*fac),(.027*fac,1.37*fac),(0,1.315*fac),(-.027*fac,1.37*fac)],(.272*fac,.287*fac),'runeLite','Chest')
  for s in [-1,1]:
   line(P,(s*.049*fac,.273*fac,1.52*fac),(s*.195*fac,.260*fac,1.48*fac),.017*fac,'rune','Chest')
   line(P,(s*.195*fac,.260*fac,1.48*fac),(s*.19*fac,.260*fac,1.33*fac),.017*fac,'runeLite','Chest')
  A.prism([(-.06*fac,1.12*fac),(.06*fac,1.12*fac),(.081*fac,.82*fac),(0,.70*fac),(-.081*fac,.82*fac)],(.219*fac,.246*fac),'stoneGold','Hips')
 objs=[B.mesh(name+'_BodySkin',rig),A.mesh(name+'_StoneArmor',rig),R.mesh(name+'_Runes',rig)]
 if boss:objs.append(P.mesh(name+'_PhaseRunes',rig))
 return rig,objs
# Player-compatible armor derived from known C1 metric landmarks, not a new avatar.
def armor_overlay(name,bronze=False):
 p={'hip':(.0,0,.89),'spine':(0,0,1.04),'chest':(0,0,1.27),'neck':(0,0,1.47),'head':(0,.014,1.54),'headtop':(0,.014,1.73),'shoulder':(.22,0,1.39),'elbow':(.49,0,1.39),'wrist':(.735,0,1.39),'hand':(.825,0,1.39),'hipside':(.112,0,.88),'knee':(.116,.004,.47),'ankle':(.117,0,.135),'toe':(.117,.145,.071)}
 rig=skeleton(name,p);A=Builder()
 # Chest surface protrudes slightly beyond C1 tunic, no duplicate body. Breastplate
 # shaped as closed front sections, back harness and two side straps. Left shoulder
 # existing copper pauldron deliberately not duplicated.
 color='copper' if bronze else 'leatherLight';rim='copperLight' if bronze else 'leatherDark'
 for s in [-1,1]:
  A.prism([(s*.019,1.417),(s*.175,1.393),(s*.192,1.25),(s*.150,1.158),(s*.036,1.136),(s*.018,1.245)],(.141,.179),color,'Chest')
  A.prism([(s*.031,1.406),(s*.17,1.382),(s*.181,1.25),(s*.149,1.175),(s*.14,1.182),(s*.166,1.253),(s*.154,1.367),(s*.026,1.393)],(.181,.187),rim,'Chest')
  for i in range(3):
   z=1.20+i*.055;A.ell((s*.116,.189,z),(.009,.006,.009),'copperLight','Chest',8,4)
  A.prism([(s*.04,1.40),(s*.155,1.38),(s*.169,1.21),(s*.057,1.17)],(-.159,-.138),'leatherDark' if bronze else 'leather','Chest')
  A.prism([(s*.033,1.12),(s*.146,1.14),(s*.137,1.069),(s*.041,1.045)],(.121,.154),color,'Spine')
 # Center clasp and copper/iron boss, visible contrast at game camera.
 A.box((0,.191,1.29),(.025,.011,.036),'stoneGold' if bronze else 'copper','Chest')
 A.box((0,.205,1.29),(.012,.005,.021),'tealLight' if bronze else 'leatherDark','Chest')
 if bronze:
  # Right shoulder cap overlays uncovered upper arm, left existing pauldron not duplicated.
  A.ell((.236,.002,1.432),(.115,.105,.077),'copperDark','RightUpperArm',11,6)
  A.ell((.241,.011,1.449),(.109,.104,.069),'copper','RightUpperArm',11,6)
  A.ell((.245,.018,1.479),(.083,.080,.041),'copperLight','RightUpperArm',9,5)
 else:
  for s,side in [(-1,'Left'),(1,'Right')]:
   A.loft([((s*.502,.0,1.39),.065,.066),((s*.566,.0,1.39),.069,.069)],(s,0,0),10,'leatherLight',{side+'LowerArm':1})
 obj=A.mesh(name+'_SkinnedOverlay',rig)
 # C1 uses exact uniform scale target1.75 measured before FBX; original source
 # Hips head .8876470923423767 after normalization. Match all rest bones.
 k=.8876470923423767/.89
 for x in obj.data.vertices:x.co*=k
 bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for b in rig.data.edit_bones:b.head*=k;b.tail*=k
 bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False);return rig,[obj]
# Animation pose utilities inherited and edited deliberately from verified C1 protocol.
def clearpose(rig):
 for b in rig.pose.bones:
  b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion();b.location=(0,0,0);b.scale=(1,1,1)
def rot(rig,n,worldaxis,deg):
 b=rig.pose.bones[n];R=b.bone.matrix_local.to_3x3().inverted() @ Vector(worldaxis);b.rotation_quaternion=b.rotation_quaternion @ Quaternion(R.normalized(),math.radians(deg))
def offset_world(rig,n,v):
 b=rig.pose.bones[n];b.location=b.bone.matrix_local.to_3x3().inverted() @ Vector(v)
def seat_body_on_floor(rig):
 # Root remains static. Correct only Hips local translation, evaluated against
 # the actual deformed mesh at this frame (no floating or sunk death pose).
 bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get()
 low=min((o.evaluated_get(dg).matrix_world @ v.co).z for o in rig.children if o.type=='MESH' for v in o.evaluated_get(dg).data.vertices)
 b=rig.pose.bones['Hips']
 dv=rig.matrix_world.to_3x3().inverted()@Vector((0,0,-low))
 b.location+=b.bone.matrix_local.to_3x3().inverted()@dv
 bpy.context.view_layer.update()
def export(path,objects,anim=False):
 bpy.ops.object.select_all(action='DESELECT')
 for o in objects:o.select_set(True)
 bpy.context.view_layer.objects.active=objects[0]
 path.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH','ARMATURE'},axis_forward='-Z',axis_up='Y',global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',bake_space_transform=False,add_leaf_bones=False,use_armature_deform_only=False,primary_bone_axis='Y',secondary_bone_axis='X',bake_anim=anim,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1,bake_anim_simplify_factor=0,mesh_smooth_type='FACE',path_mode='RELATIVE',embed_textures=False,use_mesh_modifiers=True)
 return str(path.relative_to(ROOT))
def digest(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def bounds(objs):
 pts=[o.matrix_world@v.co for o in objs for v in o.data.vertices];lo=[min(p[k] for p in pts) for k in range(3)];hi=[max(p[k] for p in pts) for k in range(3)]
 # native X,Y,Z -> Unity X,Z,Y (blender source +Y corresponds Unity +Z).
 return {'min':[lo[0],lo[2],lo[1]],'max':[hi[0],hi[2],hi[1]]}
def basepose(rig,profile):
 stone=profile!='Undead'
 for side,s in [('Left',-1),('Right',1)]:
  rot(rig,side+'UpperArm',(0,1,0),s*(63 if stone else 75))
  rot(rig,side+'LowerArm',(0,0,1),s*(14 if stone else 10))
  rot(rig,side+'UpperLeg',(1,0,0),-5 if stone else -7);rot(rig,side+'LowerLeg',(1,0,0),10 if stone else 13)
 rot(rig,'Spine',(1,0,0),-6 if stone else -8);rot(rig,'Head',(1,0,0),5 if stone else 8)
def pose_c2(rig,profile,clip,t):
 clearpose(rig);basepose(rig,profile);stone=profile!='Undead';boss=profile=='Boss';cy=sin(2*pi*t)
 if clip=='Idle':
  rot(rig,'Chest',(0,0,1),(1.5 if stone else 3)*cy);rot(rig,'Head',(0,1,0),2*cy)
  for side,s in [('Left',-1),('Right',1)]:rot(rig,side+'UpperArm',(1,0,0),s*(2 if stone else 4)*cy)
 elif clip=='Move':
  rot(rig,'Spine',(1,0,0),-5 if stone else -9)
  for side,s in [('Left',-1),('Right',1)]:
   w=sin(2*pi*t+(pi if s==-1 else 0));rot(rig,side+'UpperLeg',(1,0,0),(-18 if stone else -24)*w);rot(rig,side+'LowerLeg',(1,0,0),max(0,-w)*(26 if stone else 36));rot(rig,side+'Foot',(1,0,0),-4*w);rot(rig,side+'UpperArm',(0,0,1),s*(13 if stone else 18)*w);rot(rig,side+'LowerArm',(0,0,1),s*9*max(0,w))
 elif clip=='Attack':
  # deliberate windup, clear forward strike, settle at frame end.
  if t<=.30:k=t/.30;swing=-k;power=k
  elif t<=.48:k=(t-.30)/.18;swing=-1+2*k;power=1
  else:k=(t-.48)/.52;swing=1-k;power=1-k
  rot(rig,'Chest',(0,0,1),(-27 if stone else -34)*swing);rot(rig,'Hips',(0,0,1),-12*swing)
  rot(rig,'RightUpperArm',(0,1,0),(-48 if stone else -38)*power);rot(rig,'RightUpperArm',(0,0,1),(-64*swing+16*power));rot(rig,'RightLowerArm',(0,0,1),-35*power)
  rot(rig,'LeftUpperArm',(0,1,0),20*power);rot(rig,'LeftUpperArm',(0,0,1),-17*swing)
  rot(rig,'RightUpperLeg',(1,0,0),-11*power);rot(rig,'LeftLowerLeg',(1,0,0),12*power)
 elif clip=='Hit':
  k=sin(pi*t);rot(rig,'Chest',(1,0,0),(11 if stone else 17)*k);rot(rig,'Head',(1,0,0),10*k)
  rot(rig,'RightUpperArm',(0,1,0),-15*k);rot(rig,'LeftUpperArm',(0,1,0),15*k)
 elif clip=='Death':
  k=t*t*(3-2*t);rot(rig,'Hips',(1,0,0),-82*k);rot(rig,'Chest',(1,0,0),-8*k);rot(rig,'RightUpperArm',(0,1,0),-23*k);rot(rig,'LeftUpperArm',(0,1,0),23*k)
  offset_world(rig,'Hips',(0,-.10*k,-(.62 if stone else .72)*k))
 elif clip=='Telegraph':
  # Arms raised into recognizable charge pose; hold near peak, no displacement.
  k=sin(pi*min(1,t/.88)) if t<.88 else 0
  if t<.42:k=t/.42
  elif t<.76:k=1
  else:k=(1-t)/.24
  for side,s in [('Left',-1),('Right',1)]:
   rot(rig,side+'UpperArm',(0,1,0),-s*72*k);rot(rig,side+'LowerArm',(0,0,1),s*28*k)
  rot(rig,'Chest',(1,0,0),12*k);rot(rig,'Head',(1,0,0),-12*k)
 elif clip=='HeavyAttack':
  # Both fists overhead then smash forward / crouch, large readable boss silhouette.
  if t<.29:k=t/.29;raiseK=k;slam=0
  elif t<.49:k=(t-.29)/.20;raiseK=1-k;slam=k
  else:k=(t-.49)/.51;raiseK=0;slam=1-k
  for side,s in [('Left',-1),('Right',1)]:
   rot(rig,side+'UpperArm',(0,1,0),-s*(104*raiseK+30*slam));rot(rig,side+'UpperArm',(0,0,1),s*(-52*raiseK+69*slam));rot(rig,side+'LowerArm',(0,0,1),s*25*(raiseK+slam))
   rot(rig,side+'UpperLeg',(1,0,0),-16*slam);rot(rig,side+'LowerLeg',(1,0,0),29*slam)
  rot(rig,'Chest',(1,0,0),18*raiseK-28*slam);rot(rig,'Head',(1,0,0),-10*raiseK+12*slam)
 elif clip=='PhaseChange':
  k=sin(pi*t);rot(rig,'Chest',(1,0,0),-14*k);rot(rig,'Head',(1,0,0),-13*k)
  for side,s in [('Left',-1),('Right',1)]:
   rot(rig,side+'UpperArm',(0,1,0),-s*53*k);rot(rig,side+'UpperArm',(0,0,1),s*26*sin(2*pi*t));rot(rig,side+'LowerArm',(0,0,1),s*28*k)
 # All C2 clips use actual evaluated mesh-contact correction through Hips only.
 seat_body_on_floor(rig)
def key_c2(rig,profile,clip,dur):
 frames=round(dur*30)+1;ac=bpy.data.actions.new(profile+'_'+clip);rig.animation_data_create();rig.animation_data.action=ac;sc.frame_start=1;sc.frame_end=frames
 for frame in range(1,frames+1):
  sc.frame_set(frame);pose_c2(rig,profile,clip,(frame-1)/(frames-1))
  for b in rig.pose.bones:
   if b.name=='Root' or 'Socket' in b.name:continue
   b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name);b.keyframe_insert('location',frame=frame,group=b.name)
 ac.use_fake_user=True;return ac,frames
def normalize(rig,objs,height):
 bb=bounds(objs);fac=height/bb['max'][1]
 for o in objs:
  for v in o.data.vertices:v.co*=fac
 bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for b in rig.data.edit_bones:b.head*=fac;b.tail*=fac
 bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False);bpy.context.view_layer.update()
assets=[];models=[]
for nm,aid,target in [('Undead','chr.enemy.undead01',1.85),('Guardian','chr.enemy.stone_guardian01',2.05),('Boss','chr.boss.stone_guardian_elite01',2.50)]:
 rig,objs=undead() if nm=='Undead' else guardian(nm,nm=='Boss')
 clearpose(rig);normalize(rig,objs,target);models.append((nm,rig,objs))
 path=export(OUT/'Characters'/f'SK_C2_{nm}.fbx',[rig]+objs)
 a={'assetId':aid,'kind':'character','model':path,'source':'Source/Blender/Stage23_C2.blend','rootBone':'Root','avatarType':'Generic','frontAxisUnity':'+Z','heightMeters':target,'triangleCount':sum(len(o.data.polygons) for o in objs),'visualBoundsXYZ':bounds(objs),'parts':[{'name':o.name,'triangles':len(o.data.polygons)} for o in objs],'rigRoot':rig.name,'boneNames':list(rig.data.bones.keys()),'sockets':[{'name':'WeaponSocket_R','parent':'RightHand','bladeAxis':'socket +Y, Unity local blade +Y','gripPivot':'center'},{'name':'HeadSocket','parent':'Head'},{'name':'BackSocket','parent':'Chest'}],'materials':[{'name':mat.name,'baseColor':'Export/Textures/T_C2_CharacterAtlas_BaseColor.png'}],'clips':[],'sha256':digest(path),'weaponAssetId':'eq.weapon.sentinel_spear01' if nm=='Undead' else None,'presentationProfile':nm.lower()}
 if nm=='Boss':
  a['phaseMesh']={'name':'Boss_PhaseRunes','initialVisible':False,'phase2Visible':True,'toggleBy':'authoritative boss phase state','presentationOnly':True}
  a['phaseRunesMeshName']='Boss_PhaseRunes';a['phase2MeshParts']=['Boss_PhaseRunes']
 clips=[('Idle',2,True,None),('Move',1 if nm!='Undead' else .9,True,None),('Attack',1.1 if nm!='Undead' else .9,False,.44 if nm!='Undead' else .36),('Hit',.4 if nm!='Undead' else .35,False,None),('Death',1.35 if nm!='Undead' else 1.1,False,None)]
 if nm=='Boss':clips.extend([('Telegraph',1.2,False,None),('HeavyAttack',1.45,False,.68),('PhaseChange',1.25,False,None)])
 for clip,dur,loop,hint in clips:
  ac,frames=key_c2(rig,nm,clip,dur);sc.frame_set(1);bpy.context.view_layer.update()
  # Retain explicit bind-pose geometry in clips, do not instantiate animation FBX in Unity.
  p=export(OUT/'Animations'/nm/f'AN_C2_{nm}_{clip}.fbx',[rig,objs[0]],True)
  a['clips'].append({'name':clip,'take':'Scene','sourceAction':ac.name,'path':p,'duration':(frames-1)/30,'fps':30,'frameStart':1,'frameEnd':frames,'containsBindPoseSkin':True,'loop':loop,'rootMotion':False,'impactHintSeconds':hint,'sha256':digest(p)})
  rig.animation_data.action=None
 clearpose(rig);assets.append(a);print('C2_CHARACTER',aid,a['triangleCount'],len(a['clips']),flush=True)
for nm,aid,bronze in [('LeatherArmor','eq.armor.leather01',False),('BronzeArmor','eq.armor.bronze01',True)]:
 rig,objs=armor_overlay(nm,bronze);clearpose(rig);path=export(OUT/'Armor'/f'SK_C2_{nm}.fbx',[rig]+objs)
 assets.append({'assetId':aid,'kind':'armor','model':path,'source':'Source/Blender/Stage23_C2.blend','rootBone':'Root','avatarType':'Generic','frontAxisUnity':'+Z','bindRigAssetId':'chr.player.adventurer01','attachMode':'SkinnedOverlayRetargetByBoneName','rigRoot':rig.name,'boneNames':list(rig.data.bones.keys()),'visualBoundsXYZ':bounds(objs),'triangleCount':sum(len(o.data.polygons) for o in objs),'parts':[{'name':o.name,'triangles':len(o.data.polygons)} for o in objs],'materials':[{'name':mat.name,'baseColor':'Export/Textures/T_C2_CharacterAtlas_BaseColor.png'}],'sha256':digest(path),'replaceBaseParts':[],'exclusiveSlot':'Armor','iconAssetId':aid,'bindRigSha256':hashlib.sha256((ROOT.parent/'Stage23/Export/FBX/Characters/SK_C1_Adventurer.fbx').read_bytes()).hexdigest(),'rootPivotXYZ':[0,0,0]})
 print('C2_ARMOR',aid,assets[-1]['triangleCount'],flush=True)
im.filepath='//../../Export/Textures/T_C2_CharacterAtlas_BaseColor.png'
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C2.blend'),compress=True,relative_remap=False)
manifest={'schemaVersion':1,'kitVersion':'C2-0.1','unitMeters':1,'coordinate':'Same proven C1 export: source Blender +Y front Z-up, FBX -Z forward/Y-up; Unity +Z front Y-up intended','rootMotion':False,'textureHashes':{'Export/Textures/T_C2_CharacterAtlas_BaseColor.png':digest('Export/Textures/T_C2_CharacterAtlas_BaseColor.png')},'assets':assets}
(MAN/'c2_characters.json').write_text(json.dumps(manifest,indent=2));print('BUILD_C2',[(a['assetId'],a['triangleCount']) for a in assets],flush=True)
