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
'goblin':(.32,.41,.11),'goblinLight':(.48,.53,.18),'goblinDark':(.18,.26,.055),'goblinEar':(.38,.27,.095),'rust':(.40,.19,.066),'tooth':(.78,.67,.40),'ochre':(.48,.27,.075),'black':(.025,.020,.016),'cloth':(.21,.17,.105)}
KEYS=list(PALETTE); N=8; CELL=64; SIZE=N*CELL; rng=random.Random(23)
im=bpy.data.images.new('T_C1_CharacterAtlas_BaseColor',width=SIZE,height=SIZE,alpha=False)
pixels=[]
for y in range(SIZE):
 for x in range(SIZE):
  k=(y//CELL)*N+x//CELL
  c=PALETTE[KEYS[k]] if k<len(KEYS) else (.1,.1,.1)
  t=(.90+.15*(y%CELL)/(CELL-1)+.03*sin(x*.62+y*.25)+.016*rng.random())
  pixels.extend((min(1,c[0]*t),min(1,c[1]*t),min(1,c[2]*t),1))
im.pixels.foreach_set(pixels);im.filepath_raw=str(TEX/'T_C1_CharacterAtlas_BaseColor.png');im.file_format='PNG';im.save(); im.pack()
mat=bpy.data.materials.new('MAT_C1_CharacterAtlas');mat.use_nodes=True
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
def skeleton(name,H,gob):
 # player skeleton landmarks, proportions in metres; goblin profile shorter with long arms.
 if not gob:
  p={'hip':(.0,0,.89),'spine':(0,0,1.04),'chest':(0,0,1.27),'neck':(0,0,1.47),'head':(0,.014,1.54),'headtop':(0,.014,1.73),'shoulder':(.22,0,1.39),'elbow':(.49,0,1.39),'wrist':(.735,0,1.39),'hand':(.825,0,1.39),'hipside':(.112,0,.88),'knee':(.116,.004,.47),'ankle':(.117,0,.135),'toe':(.117,.145,.071)}
 else:
  p={'hip':(0,-.012,.56),'spine':(0,-.005,.68),'chest':(0,.02,.84),'neck':(0,.048,.97),'head':(0,.061,1.04),'headtop':(0,.061,1.22),'shoulder':(.167,.02,.9),'elbow':(.36,.02,.90),'wrist':(.54,.02,.9),'hand':(.625,.02,.90),'hipside':(.094,-.01,.55),'knee':(.10,.015,.31),'ankle':(.106,0,.102),'toe':(.106,.115,.05)}
 arm=bpy.data.armatures.new(name+'_Skeleton');rig=bpy.data.objects.new(name+'_Rig',arm);sc.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 bones={}
 def b(n,head,tail,parent=None,deform=True):
  eb=arm.edit_bones.new(n);eb.head=head;eb.tail=tail;eb.use_deform=deform
  if parent:eb.parent=bones[parent]
  bones[n]=eb
 b('Root',(0,0,0),(0,0,.12),None,False);b('Hips',p['hip'],p['spine'],'Root');b('Spine',p['spine'],p['chest'],'Hips');b('Chest',p['chest'],p['neck'],'Spine');b('Neck',p['neck'],p['head'],'Chest');b('Head',p['head'],p['headtop'],'Neck')
 for s,sgn in [('Left',-1),('Right',1)]:
  def q(n):x,y,z=p[n];return (x*sgn,y,z)
  b(s+'Shoulder',p['chest'],q('shoulder'),'Chest')
  b(s+'UpperArm',q('shoulder'),q('elbow'),s+'Shoulder');b(s+'LowerArm',q('elbow'),q('wrist'),s+'UpperArm');b(s+'Hand',q('wrist'),q('hand'),s+'LowerArm')
  b(s+'UpperLeg',q('hipside'),q('knee'),'Hips');b(s+'LowerLeg',q('knee'),q('ankle'),s+'UpperLeg');b(s+'Foot',q('ankle'),q('toe'),s+'LowerLeg');k=q('toe');b(s+'Toes',k,(k[0],k[1]+.055,k[2]),s+'Foot')
 hand=p['wrist'];grip=(hand[0]+.055,hand[1]+.012,hand[2]);b('WeaponSocket_R',grip,(grip[0],grip[1],grip[2]+.10),'RightHand',False)
 b('HeadSocket',p['headtop'],(0,p['headtop'][1],p['headtop'][2]+.07),'Head',False)
 b('BackSocket',(0,-.12,p['chest'][2]),(0,-.12,p['chest'][2]+.12),'Chest',False)
 bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False);rig.show_in_front=True
 return rig,p
def create_body(name,gob):
 rig,p=skeleton(name,1.24 if gob else 1.75,gob);B=Builder(gob);C=Builder(gob);A=Builder(gob)
 S=.73 if gob else 1; skin='goblin' if gob else 'skin'; light='goblinLight' if gob else 'skinLight'; shadow='goblinDark' if gob else 'skinShadow'; cloth='ochre' if gob else 'teal'
 # Torso sculpted silhouette; weighted sections between spine and chest; pelvis separated for cloth.
 if not gob:
  prof=[((0,0,.855),.115,.158),((0,0,.96),.11,.145),((0,0,1.08),.118,.167),((0,.006,1.20),.145,.198),((0,.005,1.33),.135,.221),((0,0,1.417),.105,.199),((0,0,1.47),.083,.092)]
 else:
  prof=[((0,-.015,.52),.101,.125),((0,-.008,.62),.10,.127),((0,.005,.73),.112,.139),((0,.024,.84),.115,.164),((0,.04,.91),.085,.158),((0,.049,.964),.064,.09)]
 weights=[{'Hips':1},{'Hips':.65,'Spine':.35},{'Spine':1},{'Spine':.45,'Chest':.55},{'Chest':1},{'Chest':1},{'Chest':1}][:len(prof)]
 if gob:weights=[{'Hips':1},{'Hips':.6,'Spine':.4},{'Spine':1},{'Spine':.25,'Chest':.75},{'Chest':1},{'Chest':1}]
 C.loft(prof,(0,0,1),12,[cloth,'tealDark' if not gob else 'leather',cloth,cloth,cloth,cloth][:len(prof)-1],weights)
 # neck, cheek/jaw skull and forehead; deliberately asymmetrical face shape via horizontal profile widths/depths.
 neckz=p['neck'][2];hz=p['head'][2]
 B.loft([((0,p['neck'][1],neckz-.035*S),.064*S,.063*S),((0,p['neck'][1]+.017*S,hz+.027*S),.061*S,.06*S)],(0,0,1),10,skin,{'Neck':.65,'Head':.35})
 hy=p['head'][1]; zbase=hz-.025*S; hs=(.130 if not gob else .145); hr=1 if not gob else .82
 # detailed face rings incl chin, cheekbones, brow, forehead; nose bridge added separately
 headp=[((0,hy+.012*S,zbase),.062*S,.064*S),((0,hy+.016*S,zbase+.034*S),.079*S,.088*S),((0,hy+.005*S,zbase+.082*S),.098*S,.112*S),((0,hy,zbase+.135*S),.097*S,.110*S),((0,hy-.008*S,zbase+.180*S),.087*S,.104*S),((0,hy-.01*S,zbase+.202*S),.055*S,.070*S)]
 B.loft(headp,(0,0,1),12,[skin,skin,light,skin,skin],{'Head':1})
 # eye sockets, angled brows, bright eyes, pupils; eyes forward +Y
 for s in [-1,1]:
  sx=s*.048*S;ez=zbase+.113*S; fy=hy+.087*S
  B.ell((sx,fy,ez),(.041*S,.013*S,.023*S),shadow,'Head',8,4)
  B.ell((sx,fy+.010*S,ez),(.030*S,.011*S,.013*S),'gold' if gob else 'white','Head',10,4)
  B.ell((sx+s*.003*S,fy+.020*S,ez),(.011*S,.006*S,.010*S),'eye','Head',8,4)
  # brow angular slope outer upper; silhouette gives expression
  v=[(s*.017*S,ez+.019*S),(s*.082*S,ez+.032*S),(s*.086*S,ez+.014*S),(s*.037*S,ez+.010*S)]
  B.prism(v,(fy+.007*S,fy+.023*S),'goblinDark' if gob else 'hair','Head')
  # ears with inner folds
  if not gob:
   B.ell((s*.110*S,hy-.007*S,zbase+.092*S),(.025*S,.025*S,.039*S),skin,'Head',8,5)
   B.ell((s*.119*S,hy+.013*S,zbase+.092*S),(.012*S,.006*S,.024*S),shadow,'Head',7,4)
  else:
   vs=[(s*.052,hy,zbase+.07),(s*.063,hy-.018,zbase+.132),(s*.249,hy-.043,zbase+.184),(s*.15,hy+.012,zbase+.082),(s*.062,hy+.021,zbase+.091)]
   B.add(vs,[(0,1,2),(0,2,3),(0,3,4),(1,4,2),(2,4,3),(0,4,1)],['goblin','goblinLight','goblin','goblinEar','goblinEar','goblin'],{'Head':1})
 # angular nose with distinct nostrils
 ny=hy+.099*S;nz=zbase+.085*S
 vs=[(-.020*S,ny,nz+.042*S),(.020*S,ny,nz+.042*S),(-.026*S,ny+.012*S,nz-.012*S),(.026*S,ny+.012*S,nz-.012*S),(0,ny+(.075 if gob else .043),nz), (0,ny+.023*S,nz-.020*S)]
 B.add(vs,[(0,1,4),(0,4,2),(1,3,4),(2,4,5),(3,5,4),(2,5,3),(0,2,3),(0,3,1)],[skin,light,skin,shadow,shadow,shadow,skin,skin],{'Head':1})
 # mouth and lower lip angular and separate tusks for goblin
 mouthz=zbase+.040*S
 B.prism([(-.046*S,mouthz),(0,mouthz-.008*S),(.046*S,mouthz),(.035*S,mouthz+.010*S),(-.034*S,mouthz+.010*S)],(hy+.078*S,hy+.090*S),shadow if not gob else 'black','Head')
 B.ell((0,hy+.089*S,mouthz-.011*S),(.036*S,.010*S,.010*S),skin,'Head',8,4)
 if gob:
  for s in [-1,1]:
   B.loft([((s*.037,hy+.083,mouthz-.009),.012,.011),((s*.043,hy+.101,mouthz+.021),.003,.004)],(s*.006,.018,.03),5,'tooth',{'Head':1})
  # leather brow-band and back skull crest
  B.loft([((0,hy-.008,zbase+.159*S),.079,.092),((0,hy-.008,zbase+.177*S),.074,.085)],(0,0,1),12,'leatherDark',{'Head':1})
 else:
  # swept angular hair dome, sideburns, 5 crown clumps with visible tips
  B.loft([((0,hy-.025,zbase+.115),.095,.115),((0,hy-.018,zbase+.173),.105,.122),((0,hy-.024,zbase+.205),.086,.101),((-.024,hy-.030,zbase+.232),.065,.067)],(0,0,1),12,['hair','hair','hairLight'],{'Head':1})
  for i in range(5):
   x=-.096+i*.045; j=i/4; start=(x,hy+.055,zbase+.17+(.016*sin(j*pi)));end=(x-.025,hy+.040,zbase+.225+.010*sin(j*pi))
   B.loft([(start,.030,.040),(Vector(start).lerp(Vector(end),.58),.034,.040),(end,.006,.010)],Vector(end)-Vector(start),6,['hair','hairLight'],{'Head':1})
  for s in [-1,1]:
   B.ell((s*.105,hy-.043,zbase+.113),(.025,.032,.063),'hair','Head',8,5)
 # belt, buckle, cross-body strap, pouch, separate flaps of tunic
 hz0=p['hip'][2];beltz=hz0+.075*S
 C.loft([((0,0,beltz-.036*S),.124*S,.17*S),((0,0,beltz+.032*S),.126*S,.17*S)],(0,0,1),12,'leather',{'Hips':1})
 A.box((0,.126*S,beltz),(.052*S,.016*S,.039*S),'copper','Hips')
 A.box((0,.145*S,beltz),(.032*S,.008*S,.021*S),'leatherDark','Hips')
 A.box((-.003*S,.156*S,beltz),(.033*S,.005*S,.004*S),'copperLight','Hips')
 for s in [-1,1]:
  A.box((s*.143*S,.079*S,beltz-.051*S),(.054*S,.045*S,.073*S),'leather','Hips')
  A.box((s*.143*S,.123*S,beltz-.034*S),(.056*S,.011*S,.033*S),'leatherLight','Hips')
  A.box((s*.143*S,.139*S,beltz-.062*S),(.010*S,.005*S,.009*S),'copper','Hips')
 # diagonal chest strap with trim and shoulder plate single bone
 top=p['chest'][2]+.135*S;bottom=beltz+.045*S
 poly=[(-.141*S,bottom),(-.199*S,bottom+.030*S),(.135*S,top),(.179*S,top-.05*S)]
 A.prism(poly,(.123*S,.147*S),'leather','Chest')
 # collar left/right open teal/copper
 collarz=neckz-.027*S
 for s in [-1,1]:
  A.prism([(s*.031*S,collarz-.065*S),(s*.083*S,collarz+.019*S),(s*.12*S,collarz-.010*S),(s*.062*S,collarz-.084*S)],(.088*S,.109*S),'trim' if not gob else 'leatherLight','Chest')
 # Split skirt panels follow upper legs, gold trim separate angular border.
 for s,side in [(-1,'Left'),(1,'Right')]:
  y=.084*S;zt=hz0+.042*S;zb=hz0-(.215 if not gob else .125);x=s*.09*S
  poly=[(s*.012*S,zt),(s*.170*S,zt),(s*.205*S,zb+.027*S),(s*.051*S,zb-.02*S)]
  C.prism(poly,(y,y+.027*S),'tealDark' if not gob else 'leather',side+'UpperLeg')
  for j in [1,2]:
   a=poly[j];b=poly[(j+1)%4];d=.015*S
   A.prism([a,b,(b[0]-s*d,b[1]+d),(a[0]-s*d,a[1]+d)],(y+.027*S,y+.031*S),'trim' if not gob else 'leatherLight',side+'UpperLeg')
  C.prism(poly,(-y-.022*S,-y),cloth,side+'UpperLeg')
 # arms and leg continuous weights
 for side,s in [('Left',-1),('Right',1)]:
  def q(k):x,y,z=p[k];return Vector((x*s,y,z))
  shoulder=q('shoulder');elbow=q('elbow');wrist=q('wrist');hand=q('hand')
  # tunic sleeve to elbow, fitted bare forearm below bracer
  B.chain(shoulder,elbow,wrist,[.071*S,.080*S,.056*S,.058*S,.034*S],skin,side+'UpperArm',side+'LowerArm',10)
  # sleeve follows upper arm, profile thicker near shoulder; cuff copper cloth
  D=elbow-shoulder
  C.loft([(shoulder-D*.11,.082*S,.083*S),(shoulder+D*.37,.089*S,.087*S),(shoulder+D*.77,.064*S,.066*S)],D,12,cloth,{side+'UpperArm':1})
  C.loft([(shoulder+D*.72,.069*S,.072*S),(shoulder+D*.84,.066*S,.069*S)],D,10,'leatherLight' if gob else 'trim',{side+'UpperArm':1})
  f=wrist-elbow
  A.loft([(elbow+f*.30,.060*S,.061*S),(elbow+f*.47,.064*S,.063*S),(elbow+f*.93,.046*S,.048*S)],f,10,'leather',{side+'LowerArm':1})
  for qf in [.32,.77,.91]:
   A.loft([(elbow+f*qf,.057*S,.059*S),(elbow+f*(qf+.045),.057*S,.059*S)],f,10,'leatherLight',{side+'LowerArm':1})
  # clenched palm elongated along X with knuckles + thumb
  palm=(wrist+hand)/2
  B.ell(palm,(.055*S,.041*S,.045*S),skin,side+'Hand',10,6)
  for i in range(4):
   B.ell((palm.x+s*.014*S,palm.y+.023*S,palm.z+(.028-i*.018)*S),(.040*S,.018*S,.013*S),light,side+'Hand',7,4)
  B.ell((palm.x-s*.026*S,palm.y+.025*S,palm.z-.024*S),(.024*S,.025*S,.025*S),skin,side+'Hand',7,4)
  # shoulder armor only right on hero; leather layered shoulder on goblin.
  if side=='Left' or gob:
   A.ell(tuple(shoulder+Vector((s*.014*S,-.003*S,.034*S))),(.12*S,.104*S,.081*S),'leatherDark' if gob else 'copperDark',side+'UpperArm',10,6)
   A.ell(tuple(shoulder+Vector((s*.019*S,.006*S,.050*S))),(.112*S,.101*S,.076*S),'leatherLight' if gob else 'copper',side+'UpperArm',11,6)
   A.ell(tuple(shoulder+Vector((s*.025*S,.020*S,.079*S))),(.078*S,.083*S,.045*S),'leather' if gob else 'copperLight',side+'UpperArm',9,5)
   A.ell(tuple(shoulder+Vector((s*.035*S,.088*S,.030*S))),(.013*S,.013*S,.013*S),'copper',side+'UpperArm',7,4)
  # leg pants continuous skin weights with knees; boots wrap shin, broad stable heel
  hip=q('hipside');knee=q('knee');ankle=q('ankle');toe=q('toe')
  C.chain(hip,knee,ankle,[.104*S,.103*S,.079*S,.074*S,.055*S],('goblin' if gob else 'pants'),side+'UpperLeg',side+'LowerLeg',12)
  D=ankle-knee
  A.loft([(knee+D*.42,.085*S,.084*S),(knee+D*.50,.081*S,.081*S),(ankle+D*.17,.067*S,.064*S)],D,12,'leather',[{side+'LowerLeg':1},{side+'LowerLeg':1},{side+'LowerLeg':.55,side+'Foot':.45}])
  A.loft([(knee+D*.39,.089*S,.093*S),(knee+D*.49,.089*S,.092*S)],D,12,'leatherLight',{side+'LowerLeg':1})
  # boot sole exactly floor z=0 with toe cap and silhouette. Box beveled, low riser.
  xx=ankle.x;zz=.07*S;yy=.048*S
  A.box((xx,yy,.017*S),(.078*S,.125*S,.017*S),'leatherDark',side+'Foot',.26)
  A.box((xx,yy+.008*S,.063*S),(.074*S,.121*S,.044*S),'leather',side+'Foot',.25)
  A.box((xx,yy+.070*S,.068*S),(.072*S,.054*S,.037*S),'leatherLight',side+'Foot',.20)
  if gob:
   # stylized exposed toe claws
   for i in range(3):B.ell((xx+(i-1)*.035*S,.155*S,.043*S),(.018*S,.041*S,.018*S),light,side+'Foot',8,4)
 # head cloth/armor individual skin objects
 objects=[B.mesh(name+'_BodySkin',rig),C.mesh(name+'_Cloth',rig),A.mesh(name+'_ArmorLeather',rig)]
 # scale overall geometry max exact target height by translating hair/profile if needed? rig/mesh dims head target tolerance.
 # original modeled feet are z=0, hair is near 1.75; register actual height in manifest.
 return rig,objects
def weapon(name,gob):
 # Mesh in native +Z length, grip center world origin; blade axis maps Unity +Y.
 W=Builder();bone=None
 # handle central vertical (blade +Z)
 W.loft([((0,0,-.15),.023,.026),((0,0,-.12),.025,.027),((0,0,.095),.020,.023),((0,0,.11),.027,.028)],(0,0,1),10,'leatherDark',{bone:1})
 for i in range(6):
  z=-.115+i*.035;W.loft([((0,0,z),.026,.029),((0,0,z+.015),.026,.029)],(0,0,1),10,'leatherLight',{bone:1})
 W.ell((0,0,-.167),(.045,.034,.043),'copper' if not gob else 'steelDark',bone,9,5)
 W.box((0,0,.114),(.125 if not gob else .080,.039,.023),'copper' if not gob else 'steelDark',bone,.26)
 for s in [-1,1]:W.ell((s*(.119 if not gob else .071),0,.119),(.028,.037,.025),'copperLight' if not gob else 'rust',bone,8,4)
 # Blade cross-section diamond, edges and central ridge differentiated.
 if not gob:
  prof=[(.14,.057),(.225,.061),(.59,.043),(.78,.006)]
  vv=[];ff=[];cc=[]
  for z,w in prof:vv.extend([(-w,0,z),(0,.022 if z<.7 else .003,z),(w,0,z),(0,-.022 if z<.7 else -.003,z)])
  for j in range(len(prof)-1):
   for i in range(4):
    a=j*4+i;b=j*4+(i+1)%4;ff.extend([(a,b,b+4),(a,b+4,a+4)]);cc.extend(['steelLight' if i in [0,3] else 'steel']*2)
  ff.extend([(0,2,1),(0,3,2),(12,13,14),(12,14,15)]);cc.extend(['steelDark']*4)
  W.add(vv,ff,cc,{bone:1})
  W.prism([(-.009,.24),(-.005,.56),(.005,.56),(.009,.24)],(.022,.025),'steelDark',bone)
 else:
  W.prism([(-.062,.14),(.032,.14),(.075,.26),(.158,.48),(.123,.66),(.042,.69),(-.067,.43),(-.085,.28)],(-.021,.024),'rust',bone)
  W.prism([(.029,.15),(.075,.26),(.158,.48),(.123,.66),(.108,.631),(.128,.48),(.051,.28)],(.025,.029),'steelLight',bone)
  for x,z in [(-.025,.245),(.043,.48)]:W.ell((x,.027,z),(.018,.007,.018),'steelDark',bone,7,4)
 return W.mesh(name,None)
def clearpose(rig):
 for b in rig.pose.bones:
  b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion();b.location=(0,0,0);b.scale=(1,1,1)
def rot(rig,n,worldaxis,deg):
 b=rig.pose.bones[n];R=b.bone.matrix_local.to_3x3().inverted() @ Vector(worldaxis);b.rotation_quaternion=b.rotation_quaternion @ Quaternion(R.normalized(),math.radians(deg))
def offset_world(rig,n,v):
 b=rig.pose.bones[n];b.location=b.bone.matrix_local.to_3x3().inverted() @ Vector(v)
def basic(rig,gob=False):
 # downwards arms from T pose, forward elbows flex and slightly crouched goblin.
 for side,s in [('Left',-1),('Right',1)]:
  rot(rig,side+'UpperArm',(0,1,0),s*(69 if gob else 76))
  rot(rig,side+'LowerArm',(0,0,1),s*(17 if gob else 13))
  rot(rig,side+'Hand',(0,1,0),s*6)
  if gob:rot(rig,side+'UpperLeg',(1,0,0),-9);rot(rig,side+'LowerLeg',(1,0,0),17)
 if gob:rot(rig,'Spine',(1,0,0),-7);rot(rig,'Head',(1,0,0),7)
def pose(rig,gob,clip,t):
 clearpose(rig);basic(rig,gob);cyc=sin(2*pi*t)
 if clip=='Idle':
  offset_world(rig,'Hips',(0,0,(.008 if gob else .009)*(1-cos(2*pi*t))));rot(rig,'Chest',(0,0,1),2*cyc);rot(rig,'Head',(0,1,0),1.5*cyc)
  for side,s in [('Left',-1),('Right',1)]:rot(rig,side+'UpperArm',(1,0,0),3*cyc*s)
 elif clip=='Move':
  offset_world(rig,'Hips',(0,0,.018*(1-cos(4*pi*t))))
  rot(rig,'Spine',(1,0,0),-8)
  for side,s in [('Left',-1),('Right',1)]:
   phase=2*pi*t+(pi if s==-1 else 0);w=sin(phase)
   rot(rig,side+'UpperLeg',(1,0,0),-25*w)
   rot(rig,side+'LowerLeg',(1,0,0),max(0,-w)*38)
   rot(rig,side+'Foot',(1,0,0),-7*w)
   # arm swinging around lateral axis after lowering, local quaternion world-axis transform
   rot(rig,side+'UpperArm',(0,0,1),s*23*w)
   rot(rig,side+'LowerArm',(0,0,1),s*(10+10*max(0,w)))
 elif clip in ['Attack1','Attack','SkillStrike','SkillWhirl']:
  # explicit windup / strike / settle phases. Use direct upperarm rest rotations for stronger silhouettes.
  b0=0.25;b1=.46
  if t<=b0:k=t/b0; swing=-k; power=k
  elif t<=b1:k=(t-b0)/(b1-b0);swing=-1+2*k;power=1
  else:k=(t-b1)/(1-b1);swing=1-k;power=1-k
  if clip=='SkillWhirl':
   rot(rig,'Chest',(0,0,1),120*swing);rot(rig,'Hips',(0,0,1),48*swing)
   rot(rig,'RightUpperArm',(0,1,0),-56*power);rot(rig,'RightUpperArm',(0,0,1),-62*swing)
   rot(rig,'LeftUpperArm',(0,1,0),42*power);rot(rig,'LeftUpperArm',(0,0,1),-38*swing)
  else:
   mult=1.16 if clip=='SkillStrike' else 1
   rot(rig,'Chest',(0,0,1),-36*swing*mult);rot(rig,'Hips',(0,0,1),-14*swing)
   rot(rig,'RightUpperArm',(0,1,0),-44*power*mult);rot(rig,'RightUpperArm',(0,0,1),(-65*swing+17*power)*mult);rot(rig,'RightLowerArm',(0,0,1),-36*power)
   rot(rig,'LeftUpperArm',(0,1,0),26*power);rot(rig,'LeftUpperArm',(0,0,1),-23*swing)
  rot(rig,'RightUpperLeg',(1,0,0),-17*power);rot(rig,'LeftUpperLeg',(1,0,0),11*power);rot(rig,'RightLowerLeg',(1,0,0),17*power);offset_world(rig,'Hips',(0,0,-.035*power))
 elif clip=='Hit':
  k=sin(pi*t);rot(rig,'Chest',(1,0,0),17*k);rot(rig,'Head',(1,0,0),11*k);rot(rig,'RightUpperArm',(0,1,0),-20*k);rot(rig,'LeftUpperArm',(0,1,0),20*k);offset_world(rig,'Hips',(0,0,-.045*k))
 elif clip in ['Death','Respawn']:
  k=t*t*(3-2*t) if clip=='Death' else (1-t)*(1-t)*(1+2*t)
  # Death falls backward around Hips, feet clear grounded; root untouched. Actual body animation via mesh deformation.
  rot(rig,'Hips',(1,0,0),-82*k);offset_world(rig,'Hips',(0,-.13*k,-(.72 if not gob else .45)*k));rot(rig,'Chest',(1,0,0),-6*k);rot(rig,'RightUpperArm',(0,1,0),-22*k);rot(rig,'LeftUpperArm',(0,1,0),22*k)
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
def key_action(rig,gob,clip,dur):
 frames=round(dur*30)+1;action=bpy.data.actions.new(('Goblin' if gob else 'Adventurer')+'_'+clip);rig.animation_data_create();rig.animation_data.action=action
 sc.frame_start=1;sc.frame_end=frames
 # key at 30 fps, explicit, normalized quaternion continuity. Root has no curves.
 for frame in range(1,frames+1):
  sc.frame_set(frame);pose(rig,gob,clip,(frame-1)/(frames-1))
  if clip in ['Death','Respawn','Move']:seat_body_on_floor(rig)
  for b in rig.pose.bones:
   if b.name=='Root' or 'Socket' in b.name:continue
   b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name)
   b.keyframe_insert('location',frame=frame,group=b.name)
 action.use_fake_user=True
 return action,frames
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
assets=[];models=[]
for nm,gob,aid in [('Adventurer',False,'chr.player.adventurer01'),('Goblin',True,'chr.enemy.goblin01')]:
 rig,objs=create_body(nm,gob);models.append((nm,rig,objs,gob))
 clearpose(rig);bpy.context.view_layer.update()
 bb=bounds(objs); target=1.24 if gob else 1.75
 # proportion normalize exact height (all meshes and rest skeleton in editable source, no object scaling).
 fac=target/bb['max'][1]
 for o in objs:
  for v in o.data.vertices:v.co*=fac
 bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for b in rig.data.edit_bones:b.head*=fac;b.tail*=fac
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 p=export(OUT/'Characters'/f'SK_C1_{nm}.fbx',[rig]+objs)
 entry={'assetId':aid,'kind':'character','model':p,'source':'Source/Blender/Stage23_C1.blend','rootBone':'Root','avatarType':'Generic (Humanoid mapping candidate, requires Unity Avatar validation)','frontAxisUnity':'+Z','heightMeters':round(target,5),'visualBoundsXYZ':bounds(objs),'triangleCount':sum(len(o.data.polygons) for o in objs),'parts':[{'name':o.name,'triangles':len(o.data.polygons)} for o in objs],'boneNames':list(rig.data.bones.keys()),'rigRoot':rig.name,'sockets':[{'name':'WeaponSocket_R','parent':'RightHand','bladeAxis':'socket +Y, Unity local blade +Y','gripPivot':'center'},{'name':'HeadSocket','parent':'Head'},{'name':'BackSocket','parent':'Chest'}],'materials':[{'name':mat.name,'baseColor':'Export/Textures/T_C1_CharacterAtlas_BaseColor.png'}],'clips':[],'sha256':digest(p)}
 clips=[('Idle',2,True,None),('Move',.8,True,None),('Attack' if gob else 'Attack1',.8,False,.32),('Hit',.3,False,None),('Death',1,False,None)]
 if not gob:clips.extend([('SkillStrike',.9,False,.4),('SkillWhirl',1.1,False,.48),('Respawn',.6,False,None)])
 for clip,dur,loop,hint in clips:
  act,frames=key_action(rig,gob,clip,dur);sc.frame_set(1);bpy.context.view_layer.update()
  # Animation FBX includes rig plus minimal skin to preserve explicit bind pose in FBX. Import animation clips only in Unity, do not instantiate this model.
  path=export(OUT/'Animations'/nm/f'AN_C1_{nm}_{clip}.fbx',[rig,objs[0]],True)
  entry['clips'].append({'name':clip,'take':'Scene','sourceAction':act.name,'path':path,'duration':dur,'fps':30,'frameStart':1,'frameEnd':frames,'containsBindPoseSkin':True,'loop':loop,'rootMotion':False,'impactHintSeconds':hint,'sha256':digest(path)})
  rig.animation_data.action=None
 clearpose(rig);assets.append(entry)
for nm,gob,aid in [('IronSword',False,'eq.weapon.iron_sword01'),('RustCleaver',True,'eq.weapon.rust_cleaver01')]:
 obj=weapon('SM_C1_'+nm,gob);path=export(OUT/'Weapons'/f'SM_C1_{nm}.fbx',[obj]);assets.append({'assetId':aid,'kind':'weapon','model':path,'source':'Source/Blender/Stage23_C1.blend','socket':'WeaponSocket_R','gripPivotXYZ':[0,0,0],'bladeAxisUnity':'+Y','triangleCount':len(obj.data.polygons),'visualBoundsXYZ':bounds([obj]),'materials':[{'name':mat.name,'baseColor':'Export/Textures/T_C1_CharacterAtlas_BaseColor.png'}],'sha256':digest(path)})
 obj.hide_render=True;obj.hide_viewport=True
# portable texture path and source saved with rest pose plus independent Actions retained.
im.filepath='//../../Export/Textures/T_C1_CharacterAtlas_BaseColor.png'
for nm,rig,objs,gob in models:clearpose(rig);rig.hide_render=False
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C1.blend'),compress=True,relative_remap=False)
manifest={'schemaVersion':1,'kitVersion':'C1-0.1','unitMeters':1,'coordinate':'Blender +Y forward/Z-up, FBX -Z forward/Y-up; Unity +Z forward and Y-up intended; actual Unity validation pending','rootMotion':False,'textureHashes':{'Export/Textures/T_C1_CharacterAtlas_BaseColor.png':digest('Export/Textures/T_C1_CharacterAtlas_BaseColor.png')},'assets':assets}
(MAN/'c1_characters.json').write_text(json.dumps(manifest,indent=2))
print('BUILD_C1',[(a['assetId'],a['triangleCount']) for a in assets],flush=True)
