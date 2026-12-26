"""Stage 2 environment production. Real modular meshes, metric anchor, materials,
explicit triangles, proven v0.2 Unity axes, source + export validation.
Run Blender 4.3.2. All geometry original; no downloaded asset."""
from pathlib import Path
import sys
path=Path(__file__).resolve();exec((path.parent/'common.py').read_text().replace("Path(__file__).resolve().parents[2]","Path(__file__).resolve().parents[2]"))
meta={}
def make(name,id,static,dynamic,extent,layer='structure',family=None,**extra):
 a=new_asset('SM_M02_'+name,'env.mapkit02.'+id,static,dynamic,extent,None)
 meta[a['id']]={'placementLayer':layer,'connectorFamily':family,**extra};return a
def join_parts(a,objects,name='Mesh',pivot=(0,0,0)):return add_join(a,objects,name,pivot)
def boxa(a,n,b,sw,be=.015,transform=None):return box(a['col'],n,b,sw,be,transform)
def circ(a,n,center,radii,heights,sw,seed=3,sides=10):
 return rings_obj(a['col'],n,[(center[0],center[1],z,r) for z,r in zip(heights,radii)],sides,sw,seed,True)
def segment(a,n,p,q,r1,r2,sw,sides=8):
 """Tapered closed cylinder from p to q, metric coordinates."""
 p,q=Vector(p),Vector(q);d=(q-p).normalized();u=d.cross(Vector((0,0,1))) if abs(d.z)<.95 else d.cross(Vector((0,1,0)));u.normalize();w=d.cross(u)
 vs=[tuple(c+(u*math.cos(2*math.pi*i/sides)+w*math.sin(2*math.pi*i/sides))*r) for c,r in [(p,r1),(q,r2)] for i in range(sides)]
 fs=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]+[(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
 return custom(a['col'],n,vs,fs,sw)
# Terrain: 8 atlas swatches and exact 1m modular geometry.
tiles=[
 ('Ground_Grass_1x1','floor.grass01',['grass']*4),
 ('Ground_Dirt_1x1','floor.dirt01',['dirt']*4),
 ('Ground_GrassDirt_Edge_1x1','floor.grassdirt_edge01',['grass','grass','dirt','dirt']),
 ('Ground_GrassDirt_Outer_1x1','floor.grassdirt_outer01',['grass','grass','grass','dirt']),
 ('Ground_GrassDirt_Inner_1x1','floor.grassdirt_inner01',['grass','dirt','dirt','dirt']),
 ('Ground_Stone_Moss_1x1','floor.stone_moss01',['stone']*4),
 ('Ground_Stone_Broken_1x1','floor.stone_broken01',['stone']*4),
 ('Ground_DirtStone_Edge_1x1','floor.dirtstone_edge01',['dirt','dirt','stone','stone'])]
for k,(name,id,corners) in enumerate(tiles):
 a=make(name,id,[],[],[1,1],'ground','terrain_1m',terrainCornerTypes={'northWest':corners[0],'northEast':corners[1],'southWest':corners[2],'southEast':corners[3]},connectorFaces=['-X','+X','-Z','+Z'])
 v=[(-.5,-.5,-.12),(.5,-.5,-.12),(.5,.5,-.12),(-.5,.5,-.12),(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)]
 fs=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
 ob=mesh_obj('Ground',v,fs,['mortar']*5+['FLOOR'],a['col'],True)
 # Source +BlenderY points to logical -Z. Image top=N=+Z=-BlenderY.
 # UV high V corresponds image top, hence V=0.5-y.
 row,col=divmod(k,4);uv=ob.data.uv_layers.active.data;f=ob.data.polygons[-1]
 for li in f.loop_indices:
  x,y,z=ob.data.vertices[ob.data.loops[li].vertex_index].co
  uv[li].uv=((col+(16.5+479*(x+.5))/512)/4,(1-row+(16.5+479*(.5-y))/512)/2)
 ob.parent=a['root'];a['mesh'].append(ob)
# Continuation of M01 stone wall family. Existing source masonry exact endpoints.
a=make('Wall_End_1x1','wall.end01',[[0,0]],[],[1,1],'structure','stone_wall_v01',connectorFaces=['-X'])
parts=masonry(a,-.5,.5,0,seed=73)
# Terminating carved relief on the final face, within cell boundary.
parts.append(boxa(a,'EndCap',(.39,.5,-.365,.365,.1,1.2),'cap',.01))
join_parts(a,parts,'WallEnd')
a=make('Wall_Broken_2x1','wall.broken01',[[0,0],[1,0]],[],[2,1],'structure','stone_wall_v01',connectorFaces=['-X','+X'])
parts=[]
# Exact connectors at both ends, jagged missing top only in central section.
parts+=masonry(a,-.5,-.06,0,seed=33)+masonry(a,1.06,1.5,0,seed=31)
parts.append(boxa(a,'RubbleBacking',(-.06,1.06,-.323,.323,0,.68),'mortar',0))
for i,(x,w,h) in enumerate([(-.06,.33,.96),(.27,.39,.72),(.66,.4,.88)]):
 parts.append(boxa(a,'BrokenStone',(x,x+w,-.35,.35,.12,h),['stone_a','stone_c','moss_stone'][i],.025))
join_parts(a,parts,'BrokenWall')
# Rail fence exact 2m repeat cross-section, L corner uses matching rails.
def rails(a,x0,x1,transform=None):
 o=[]
 for h in [.30,.71]:
  o.append(boxa(a,'Rail',(x0,x1,-.065,.065,h,h+.11),'wood_light',.01,transform))
 for x in [x0+.10,(x0+x1)/2,x1-.10]:
  o.append(boxa(a,'Post',(x-.075,x+.075,-.08,.08,0,1.04),'wood',.018,transform))
  o.append(boxa(a,'PostCap',(x-.095,x+.095,-.1,.1,1.04,1.10),'wood_light',.018,transform))
 return o
a=make('Fence_Wood_2x1','fence.wood01',[[0,0],[1,0]],[],[2,1],'structure','rail_fence_v02',connectorFaces=['-X','+X'])
join_parts(a,rails(a,-.5,1.5),'Fence')
a=make('Fence_Corner_L_2x2','fence.corner01',[[0,0],[1,0],[0,1]],[],[2,2],'structure','rail_fence_v02',connectorFaces=['+X','+Z'])
join_parts(a,rails(a,-.5,1.5)+rails(a,.10,1.5,lambda v:Vector((v.y,-v.x,v.z))),'FenceCorner')
a=make('Palisade_2x1','palisade.wood01',[[0,0],[1,0]],[],[2,1],'structure','palisade_v02',connectorFaces=['-X','+X'])
parts=[]
for i in range(9):
 x=-.375+i*.21875;h=[1.28,1.41,1.35][i%3]
 o=circ(a,'Pale',(x,0),[.106,.103,.105,.015],[0,h-.25,h-.20,h],['wood','wood_light'],i,7);parts.append(o)
for h in [.28,.87]:parts.append(boxa(a,'Brace',(-.5,1.5,-.125,-.055,h,h+.09),'wood_light',.008))
join_parts(a,parts,'Palisade')
# Stone gate variant. Frame arch-like top (safe 2.16m lintel) + independent leaves.
a=make('Gate_Arch_3x1','gate.arch01',[[0,0],[2,0]],[[1,0]],[3,1],'structure','stone_wall_v01',connectorFaces=['-X','+X'],minimumPassageHeightMeters=2.16)
parts=[]
for x in [0,2]:
 parts.append(boxa(a,'PillarCore',(x-.46,x+.46,-.323,.323,.065,2.23),'mortar',0))
 parts.append(boxa(a,'PillarPlinth',(x-.5,x+.5,-.36,.36,0,.12),'stone_c',.012))
 for j in range(3):parts.append(boxa(a,'PillarLower',(x-.5,x+.5,-.346,.346,.125+j*.337,.446+j*.337),['stone_a','stone_b','stone_c'][j],0))
 parts.append(boxa(a,'WallJoinCap',(x-.5,x+.5,-.375,.375,1.15,1.30),'cap',.018))
 parts.append(boxa(a,'UpperPillar',(x-.46,x+.46,-.34,.34,1.30,2.18),'stone_b',.025))
 parts.append(boxa(a,'Capital',(x-.5,x+.5,-.375,.375,2.12,2.32),'cap',.025))
 parts.append(boxa(a,'Crest',(x-.38,x+.38,-.31,.31,2.32,2.56),'stone_b',.04))
 parts.append(boxa(a,'Banner',(x-.19,x+.19,-.382,-.35,1.53,2.0),'teal',.005))
# Arch crown angled blocks above uninterrupted opening.
parts.append(boxa(a,'Lintel',(.48,1.52,-.34,.34,2.16,2.40),'stone_a',.018))
for i in range(5):
 x=.48+i*.208;h=.13+(.18 if i==2 else .09 if i in(1,3) else 0)
 parts.append(boxa(a,'Voussoir',(x,x+.208,-.375,.375,2.40,2.40+h),'cap' if i==2 else 'stone_b',.008))
join_parts(a,parts,'Frame')
for l,h,piv,n in [(.50,1,.50,'DoorLeaf_L'),(1,1.50,1.50,'DoorLeaf_R')]:
 parts=[]
 for i in range(3):
  x=l+(h-l)*i/3
  parts.append(boxa(a,'Plank',(x+.006,x+(h-l)/3-.006,-.11,.11,.03,2.105),'wood_light' if i==1 else 'wood',.007))
 for z in [.38,1.36,1.92]:
  parts.append(boxa(a,'Band',(l+.013,h-.013,-.136,-.107,z,z+.055),'iron',0))
  for x in [l+.06,h-.06]:parts.append(boxa(a,'Rivet',(x-.018,x+.018,-.158,-.133,z+.008,z+.047),'brass',0))
 join_parts(a,parts,n,(piv,0,0))
# Tent: actual canvas panels, ridge, guy lines inside 2x2 blocked footprint.
a=make('Camp_Tent_2x2','camp.tent01',[[0,0],[1,0],[0,1],[1,1]],[],[2,2],'structure')
col=a['col'];x0,x1=-.45,1.45;y0,y1=-1.45,.45;cx=.5
parts=[]
# Canvas polygon closed double slopes; asymmetric flap visible at front.
def panel(n,vs,sw):return custom(col,n,vs,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],sw)
parts.append(panel('WestCanvas',[(x0,y0,.08),(x0,y1,.08),(cx,y1,1.67),(cx,y0,1.67),(x0+.02,y0,.08),(x0+.02,y1,.08),(cx+.02,y1,1.64),(cx+.02,y0,1.64)],'teal'))
parts.append(panel('EastCanvas',[(cx,y0,1.67),(cx,y1,1.67),(x1,y1,.08),(x1,y0,.08),(cx-.02,y0,1.64),(cx-.02,y1,1.64),(x1-.02,y1,.08),(x1-.02,y0,.08)],'teal'))
# Rear triangle, front flaps on sides with open dark triangular entry.
for y in [y1-.03]:
 parts.append(custom(col,'BackCanvas',[(x0,y,.08),(x1,y,.08),(cx,y,1.67),(x0,y-.025,.08),(x1,y-.025,.08),(cx,y-.025,1.67)],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],'teal'))
for xsign in [-1,1]:
 x=cx+xsign*.92;inn=cx+xsign*.33
 parts.append(custom(col,'EntryFlap',[(x,y0,.08),(inn,y0,.08),(cx,y0,1.67),(x,y0+.025,.08),(inn,y0+.025,.08),(cx,y0+.025,1.67)],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],'wood_light'))
for y in [y0+.04,y1-.04]:parts.append(segment(a,'RidgePost',(cx,y,0),(cx,y,1.69),.035,.028,'wood',8))
parts.append(segment(a,'RidgePole',(cx,y0,1.66),(cx,y1,1.66),.035,.035,'wood_light',8))
for y in [y0+.06,y1-.06]:
 for x in [x0+.03,x1-.03]:
  parts.append(segment(a,'Seam',(x,y,.09),(cx,y,1.66),.019,.019,'wood_light',6))
join_parts(a,parts,'Tent')
# Crate.
a=make('Camp_Crate_1x1','camp.crate01',[[0,0]],[],[1,1],'structure')
parts=[boxa(a,'Core',(-.36,.36,-.36,.36,0,.63),'wood',.025)]
for z in [.055,.27,.49]:
 for y in [-.36,.36]:
  parts.append(boxa(a,'Board',(-.36,.36,y-.022,y+.022,z,z+.13),'wood_light',.007))
for x in [-.34,.34]:
 for y in [-.34,.34]:parts.append(boxa(a,'Frame',(x-.035,x+.035,y-.035,y+.035,.02,.67),'wood_light',.01))
parts.append(boxa(a,'Lid',(-.39,.39,-.39,.39,.63,.69),'wood',.015))
for x in [-.28,.28]:parts.append(boxa(a,'LidBrace',(x-.045,x+.045,-.37,.37,.69,.73),'iron',.008))
join_parts(a,parts,'Crate')
# Campfire, actual stone ring/logs and separate tongues of flame (material can be animated).
a=make('Camp_Fire_1x1','camp.fire01',[[0,0]],[],[1,1],'structure')
col=a['col']
parts=[]
for i in range(8):
 t=i*math.pi/4;x=.31*math.cos(t);y=.31*math.sin(t)
 parts.append(boulder('FireStone',x,y,.12,.11,.13,20+i))
for i in range(3):
 t=i*math.pi/3;u=Vector((math.cos(t),math.sin(t),0))
 parts.append(segment(a,'Log',tuple(-u*.24+Vector((0,0,.09))),tuple(u*.24+Vector((0,0,.15))),.063,.050,'wood',7))
join_parts(a,parts,'FirePit')
fl=[]
for i,(x,y,h) in enumerate([(-.09,.02,.57),(.06,-.05,.46),(.10,.08,.41)]):
 fl.append(circ(a,'Flame',(x,y),[.065,.115,.068,.012],[.14,.23,h*.77,h],['brass','wood_light','brass'],48+i,6))
join_parts(a,fl,'Flame')
# Pine variant grows a much fuller asymmetric crown; minimum canopy >1.9m.
a=make('Tree_Pine02','tree.pine02',[[0,0]],[],[1,1],'structure')
col=a['col'];parts=[rings_obj(col,'TrunkMesh',[(0,0,0,.21),(.01,.02,.28,.17),(.07,-.02,1.5,.14),(-.02,.01,2.9,.10),(.05,.02,3.85,.04)],9,['bark','bark_lite','bark'],32)]
for i in range(5):
 t=i*2*math.pi/5+.4;u=Vector((math.cos(t),math.sin(t),0));q=Vector((-u.y,u.x,0));vv=[tuple(u*.11+q*.072),tuple(u*.40+q*.035),tuple(u*.44-q*.035),tuple(u*.10-q*.07),tuple(u*.16+Vector((0,0,.28)))]
 parts.append(custom(col,'Root',vv,[(3,2,1,0),(0,1,4),(1,2,4),(2,3,4),(3,0,4)],['bark','bark_lite','bark','bark_lite','bark']))
join_parts(a,parts,'Trunk')
parts=[pine_tier('Branches'+str(i),z,r,h,i*.28,101+i) for i,(z,r,h) in enumerate([(2.10,1.25,1.00),(2.61,1.10,.97),(3.12,.78,.87),(3.55,.52,.74)])]
join_parts(a,parts,'Canopy')
a=make('Rock_Moss02','rock.moss02',[[0,0],[1,0]],[],[2,1],'structure')
col=a['col']
join_parts(a,[boulder('MainRock',.61,0,.77,.40,.94,61),boulder('BrokenSlab',-.09,-.02,.33,.28,.60,60),boulder('Chip',.9,.25,.12,.09,.28,62)],'Rock')
# Low greenery: all visual-only, opaque faceted leaf mesh, no gameplay blockers.
a=make('Vegetation_Bush01','vegetation.bush01',[],[],[1,1],'decoration')
parts=[]
for i,(x,y,h,rx,ry) in enumerate([(-.13,.02,.46,.24,.22),(.13,-.10,.55,.23,.20),(.11,.13,.40,.18,.20),(-.02,-.19,.25,.18,.15)]):
 # Low rounded foliage using radial rings, then leaf ridge accents.
 parts.append(circ(a,'LeafMass',(x,y),[.09,rx,.18,.02],[0,.15,h*.75,h],['pine_dark','pine_mid','pine_lite'],90+i,8))
join_parts(a,parts,'Bush')
a=make('Vegetation_Grass01','vegetation.grass01',[],[],[1,1],'decoration')
r=random.Random(52);v=[];fs=[];sw=[]
for i in range(18):
 t=r.uniform(0,2*math.pi);x=r.uniform(-.28,.28);y=r.uniform(-.28,.28);h=r.uniform(.12,.37);w=r.uniform(.018,.042)
 dx,dy=math.cos(t),math.sin(t);q=len(v)
 v.extend([(x-dy*w,y+dx*w,0),(x+dy*w,y-dx*w,0),(x+dx*h*.24,y+dy*h*.24,h*.65),(x+dx*h*.52,y+dy*h*.52,h)])
 fs.extend([(q,q+1,q+2),(q,q+2,q+3),(q+1,q,q+2),(q+2,q,q+3)]);sw.extend([r.choice(['pine_mid','pine_lite'])]*4)
# Avoid overlapping oppositely wound triangulated sheets in game: solid folded blades.
# Use narrow triangular cross-section below and ridge line, no alpha.
v=[];fs=[];sw=[]
for i in range(14):
 t=r.uniform(0,2*math.pi);x=r.uniform(-.29,.29);y=r.uniform(-.29,.29);h=r.uniform(.12,.34);w=r.uniform(.02,.035);dx,dy=math.cos(t),math.sin(t);q=len(v)
 v.extend([(x-dy*w,y+dx*w,0),(x+dy*w,y-dx*w,0),(x-dx*.009,y-dy*.009,0),(x+dx*h*.43,y+dy*h*.43,h)])
 fs.extend([(q,q+1,q+3),(q+1,q+2,q+3),(q+2,q,q+3),(q+2,q+1,q)]);sw.extend([r.choice(['pine_mid','pine_lite'])]*4)
join_parts(a,[custom(a['col'],'GrassBlades',v,fs,sw)],'Grass')
# Brazier, chest, pillar, altar as reusable navigation landmarks.
a=make('Prop_Brazier01','prop.brazier01',[[0,0]],[],[1,1],'structure')
parts=[circ(a,'Pedestal',(0,0),[.29,.29,.18,.15,.19],[0,.10,.16,.62,.70],['stone_c','stone_a','cap'],91,10),circ(a,'Bowl',(0,0),[.14,.24,.35,.36],[.66,.72,.92,1.0],['iron','brass','iron'],91,12),circ(a,'Coals',(0,0),[.30,.27],[.96,1.015],['moss_stone','wood_light'],62,10)]
join_parts(a,parts,'Brazier')
join_parts(a,[circ(a,'Flame',(0,0),[.16,.23,.10,.02],[1.01,1.16,1.42,1.55],['brass','wood_light'],92,8)],'Flame')
a=make('Prop_Chest01','prop.chest01',[[0,0]],[],[1,1],'structure')
parts=[boxa(a,'Body',(-.37,.37,-.29,.29,0,.48),'wood',.025)]
for x in [-.31,.31]:
 parts.append(boxa(a,'Band',(x-.034,x+.034,-.305,.305,.015,.48),'iron',.008))
 for y in [-.305,.305]:parts.append(boxa(a,'Corner',(x-.06,x+.06,y-.021,y+.021,.025,.445),'brass',.006))
parts.append(boxa(a,'Lock',(-.08,.08,-.332,-.287,.30,.46),'brass',.014))
join_parts(a,parts,'ChestBase')
parts=[boxa(a,'Lid',(-.39,.39,-.31,.31,.48,.64),'wood_light',.03)]
for x in [-.31,.31]:parts.append(boxa(a,'LidBand',(x-.034,x+.034,-.315,.315,.49,.66),'iron',.008))
join_parts(a,parts,'Lid',(0,.29,.48))
a=make('Prop_Pillar01','prop.pillar01',[[0,0]],[],[1,1],'structure')
parts=[boxa(a,'Base',(-.46,.46,-.46,.46,0,.16),'stone_c',.035),boxa(a,'Plinth',(-.39,.39,-.39,.39,.16,.32),'cap',.025)]
for i in range(4):
 z=.32+i*.42;parts.append(boxa(a,'Stone',(-.29,.29,-.29,.29,z,z+.414),'stone_b' if i%2 else 'stone_a',.035))
parts.append(boxa(a,'Capital',(-.39,.39,-.39,.39,2.00,2.18),'cap',.035))
parts.append(boxa(a,'Crown',(-.45,.45,-.45,.45,2.18,2.29),'moss_stone',.030))
for z in [.72,1.57]:parts.append(boxa(a,'RuneTrim',(-.135,.135,-.31,-.28,z,z+.18),'teal',.01))
join_parts(a,parts,'Pillar')
a=make('Prop_Altar02','prop.altar01',[[0,0],[1,0],[0,1],[1,1]],[],[2,2],'structure')
parts=[boxa(a,'Foundation',(-.47,1.47,-1.47,.47,0,.17),'stone_c',.045),boxa(a,'MiddleStep',(-.30,1.30,-1.30,.30,.17,.32),'stone_a',.035),boxa(a,'Dais',(-.07,1.07,-1.07,.07,.32,.55),'stone_b',.04)]
parts.append(circ(a,'RuneDisk',(.5,-.5),[.48,.47,.40,.36],[.55,.58,.67,.72],['cap','teal','brass'],12,12))
for i in range(6):
 t=i*math.pi/3;x=.5+.63*math.cos(t);y=-.5+.63*math.sin(t)
 parts.append(circ(a,'Marker',(x,y),[.09,.07,.03],[.34,.60,.68],['stone_c','brass'],i,6))
join_parts(a,parts,'Altar')
# Export copies with proven v0.2 axis correction. Triangulate before reflection,
# reverse winding, keep authored scenes unchanged.
records=[]
for a in assets:
 scene=a['scene'];use_scene(scene);bpy.context.view_layer.update()
 lo,hi=bounds(a['mesh']);low=to_logical([lo[0],hi[1],lo[2]]);high=to_logical([hi[0],lo[1],hi[2]])
 parts=[];tri=0
 for o in a['mesh']:
  o.data.calc_loop_triangles();n=len(o.data.loop_triangles);tri+=n
  assert all(p.area>1e-9 for p in o.data.polygons),(a['name'],o.name)
  parts.append({'name':o.name,'pivotXYZ':to_logical(o.location),'triangles':n,'uvLayers':len(o.data.uv_layers)})
 assert low[1]>=-.120001 and high[1]>=0
 if meta[a['id']]['placementLayer']=='ground':assert low==[-.5,-.12,-.5] and high==[.5,0,.5]
 if 'tree.' in a['id']:
  l,h=bounds([a['mesh'][1]]);assert l[2]>=1.90 and high[1]<=4.5;meta[a['id']]['canopyMinimumHeightMeters']=round(l[2],6)
  l,h=bounds([a['mesh'][0]]);assert max(abs(l[0]),abs(l[1]),abs(h[0]),abs(h[1]))<=.5
 elif meta[a['id']]['placementLayer']!='ground':
  assert low[0]>=-.50002 and high[0]<=a['extent'][0]-.49998 and low[2]>=-.50002 and high[2]<=a['extent'][1]-.49998,(a['id'],low,high)
 bpy.ops.object.select_all(action='DESELECT')
 for o in [a['root']]+a['mesh']:o.select_set(True)
 bpy.context.view_layer.objects.active=a['root'];reflection=Matrix.Diagonal((1,-1,1,1));saved=[];target=OUT/(a['name']+'.fbx')
 try:
  for o in a['mesh']:
   old=o.data;loc=o.location.copy();new=old.copy();saved.append((o,old,loc,new));o.data=new;o.location=reflection@loc
   bm=bmesh.new();bm.from_mesh(new);bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE',ngon_method='EAR_CLIP');bm.to_mesh(new);bm.free();new.update()
   normals=[p.normal.copy() for p in new.polygons];new.transform(reflection);new.flip_normals();new.update()
   assert all(len(p.vertices)==3 and p.area>1e-9 and p.normal.dot(reflection.to_3x3()@n)>.999 for p,n in zip(new.polygons,normals)),(a['id'],o.name)
   assert len(new.polygons)==next(p['triangles'] for p in parts if p['name']==o.name)
   assert all(math.isfinite(c) and 0<=c<=1 for u in new.uv_layers.active.data for c in u.uv)
  bpy.context.view_layer.update();bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,object_types={'MESH','EMPTY'},apply_unit_scale=True,global_scale=1,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',bake_space_transform=False,add_leaf_bones=False,use_mesh_modifiers=True,mesh_smooth_type='FACE',path_mode='RELATIVE',embed_textures=False,bake_anim=False)
 finally:
  for o,m,loc,new in saved:o.data=m;o.location=loc;bpy.data.meshes.remove(new)
  bpy.context.view_layer.update()
 tex=['Export/Textures/T_M02_Atlas_BaseColor.png']
 if meta[a['id']]['placementLayer']=='ground':tex.append('Export/Textures/T_M02_Terrain_BaseColor.png')
 rec={'assetId':a['id'],'model':'Export/FBX/'+target.name,'source':'Source/Blender/MapKit02.blend','sourceScene':scene.name,'anchor':'center_of_first_cell','rootPivotXYZ':[0,0,0],'allowedYawDegrees':[0,90,180,270],'moduleExtentXZ':a['extent'],'staticFootprint':a['static'],'dynamicFootprint':a['dynamic'],'visualBoundsXYZ':{'min':low,'max':high,'size':[round(h-l,6) for l,h in zip(low,high)]},'triangles':tri,'parts':parts,'textures':tex,'materialBindings':{'MAT_M02_Atlas':tex[0],**({'MAT_M02_Terrain':tex[1]} if len(tex)>1 else {})},'textureHashes':{t:hashlib.sha256((ROOT/t).read_bytes()).hexdigest() for t in tex},'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'provenance':'Original deterministic Blender geometry/UV/texture',**meta[a['id']]}
 records.append(rec);print('EXPORTED',a['id'],tri,low,high,flush=True)
(MAN/'mapkit02.json').write_text(json.dumps({'schemaVersion':1,'kitVersion':'1.0-candidate','unitMeters':1,'unityAxes':'v0.2 verified XZ,Y-up, source Blender(x,-z,y); export-copy reflected Blender Y and corrected winding','exportTopology':'explicit triangles','notes':'MapKit02 production candidates; independent Unity integration gate required. MapKit01 unchanged.','assets':records},ensure_ascii=False,indent=2))
# Actual assembly scene: varied modular ground and sample camp/fence/altar, vegetation.
use_scene(assembly);assembly.name='MapKit02_Sample'
def inst(a,n,x,z,yaw=0):
 o=bpy.data.objects.new(n,None);o.instance_type='COLLECTION';o.instance_collection=a['col'];assembly.collection.objects.link(o);o.location=(x,-z,0);o.rotation_euler.z=math.radians(yaw)
idx={a['id'].split('mapkit02.')[1]:a for a in assets}
for z in range(12):
 for x in range(16):
  if x<5:key='floor.grass01'
  elif x==5:key='floor.grassdirt_edge01'
  elif x<11:key='floor.dirt01'
  elif x==11:key='floor.dirtstone_edge01'
  else:key=['floor.stone_moss01','floor.stone_broken01'][(x+z)%2]
  inst(idx[key],f'Ground{x}_{z}',x,z,270 if x in(5,11) else 0)
placements=[('camp.tent01',1,2,0),('camp.fire01',3,3,0),('camp.crate01',1,5,0),('tree.pine02',2,8,0),('rock.moss02',1,10,0),('vegetation.bush01',3,8,0),('vegetation.grass01',4,2,0),('vegetation.grass01',4,9,0),('fence.wood01',5,5,0),('fence.corner01',7,5,0),('palisade.wood01',6,10,0),('wall.broken01',10,3,0),('gate.arch01',12,3,0),('wall.end01',15,3,0),('prop.brazier01',12,6,0),('prop.chest01',14,6,0),('prop.pillar01',12,9,0),('prop.altar01',14,9,0)]
for k,x,z,y in placements:inst(idx[k],k,x,z,y)
source=ROOT/'Source/Blender/MapKit02.blend';bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
for im in bpy.data.images:
 if im.source=='FILE':im.filepath='//../../Export/Textures/'+Path(im.filepath).name;im.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
print('DONE',len(records),flush=True)
