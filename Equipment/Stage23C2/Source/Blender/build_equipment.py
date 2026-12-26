"""C2 original rigid equipment meshes, same C1 local socket convention.
Native Blender +Y corresponds Unity +Z, native +Z -> Unity +Y.
No negative scale; every face explicitly triangulated and UV assigned."""
from pathlib import Path
exec((Path(__file__).resolve().parent/'common.py').read_text())
from io_scene_fbx import export_fbx_bin
orig_gen=export_fbx_bin._gen_vid_path
def relative_paths(img,scene_data):
 _,r=orig_gen(img,scene_data);return r,r
export_fbx_bin._gen_vid_path=relative_paths
# Reuse original Blender helper topology/UV projection, but own exact designs.
def segment(W,p,q,r0,r1,color,sides=8):
 p,q=Vector(p),Vector(q);W.loft([(p,r0,r0),(q,r1,r1)],q-p,sides,color,{None:1})
def torus(W,center,rx,rz,tube,color,angle=0,n=12,m=5,plane='front'):
 # Elliptical link in XZ or YZ plane, rotated about native Z.
 cx,cy,cz=center;vs=[];fs=[];cols=[]
 for i in range(n):
  a=2*pi*i/n
  for j in range(m):
   b=2*pi*j/m;x=(rx+tube*cos(b))*cos(a);z=(rz+tube*cos(b))*sin(a);y=tube*sin(b)
   xx=x*cos(angle)-y*sin(angle);yy=x*sin(angle)+y*cos(angle)
   vs.append((cx+xx,cy+yy,cz+z))
 for i in range(n):
  for j in range(m):
   a=i*m+j;b=((i+1)%n)*m+j;c=((i+1)%n)*m+(j+1)%m;d=i*m+(j+1)%m
   fs.extend([(a,b,c),(a,c,d)]);cols.extend([color,color])
 W.add(vs,fs,cols,{None:1})
def spear():
 W=Builder()
 # Dark wooden shaft, grip center at 0. Long blade points native Z+.
 W.loft([((0,0,-.4),.021,.021),((0,0,-.35),.026,.026),((0,0,.60),.023,.023),((0,0,.66),.025,.025)],(0,0,1),10,['leatherDark','leather','leatherLight'],{None:1})
 # Blunt metal butt cap, worn iron ferrule and grip bands, all game visual.
 W.loft([((0,0,-.4),.026,.027),((0,0,-.385),.032,.032),((0,0,-.34),.025,.025)],(0,0,1),10,['steelDark','steel'],{None:1})
 W.loft([((0,0,-.14),.029,.029),((0,0,-.12),.028,.028),((0,0,.13),.028,.028),((0,0,.145),.027,.027)],(0,0,1),10,'leatherDark',{None:1})
 for i in range(5):
  z=-.115+i*.053
  W.loft([((0,0,z),.031,.031),((0,0,z+.012),.031,.031)],(0,0,1),8,'leatherLight',{None:1})
 W.loft([((0,0,.57),.031,.031),((0,0,.59),.046,.046),((0,0,.665),.036,.036),((0,0,.68),.030,.030)],(0,0,1),10,['copperDark','copper','steelDark'],{None:1})
 # Broad diamond spear blade with physically broad beveled edges. Closed explicit geometry.
 prof=[(.665,.029,.016),(.73,.085,.021),(.82,.060,.018),(.95,.0035,.0028)]
 vv=[];ff=[];cc=[]
 for z,w,d in prof:vv.extend([(-w,0,z),(0,d,z),(w,0,z),(0,-d,z)])
 for j in range(len(prof)-1):
  for i in range(4):
   a=j*4+i;b=j*4+(i+1)%4;ff.extend([(a,b,b+4),(a,b+4,a+4)]);cc.extend(['steelLight' if i in [0,3] else 'steel']*2)
 ff.extend([(0,2,1),(0,3,2),(12,13,14),(12,14,15)]);cc.extend(['steelDark']*4)
 W.add(vv,ff,cc,{None:1})
 # Raised engraved copper mark on base socket (not an image-only prop).
 W.prism([(-.015,.68),(0,.715),(.015,.68),(0,.669)],(.016,.021),'copper',None)
 return W.mesh('SM_C2_SentinelSpear')
def amulet():
 W=Builder()
 # Necklace front chain, links sized for isometric read, pivot center upper chest.
 # Chain is curved U, with real oval links interlocking; does not fake a flat sprite.
 pts=[]
 for i in range(11):
  t=i/10;x=-.09+.18*t;z=.078- .073*(1-abs(2*t-1)**1.5);y=.018+.017*(1-abs(2*t-1));pts.append((x,y,z))
 for i,p in enumerate(pts):torus(W,p,.0175,.013,.0036,'copperLight' if i%2 else 'copper',angle=0 if i%2==0 else pi*.31,n=10,m=5)
 for a,b in zip(pts[:-1],pts[1:]):segment(W,a,b,.002,.002,'copperDark',6)
 # Copper setting around amber diamond. Construct explicit face facets and rim.
 torus(W,(0,.036,-.002),.009,.013,.003,'copperDark',angle=0,n=10,m=5)
 outline=[(-.038,-.029),(0,.002),(.038,-.029),(.034,-.069),(0,-.098),(-.034,-.069)]
 W.prism(outline,(.025,.045),'copperDark',None)
 inner=[(x*.86,-.045+(z+.045)*.87) for x,z in outline]
 W.prism(inner,(.046,.057),'copperLight',None)
 gem=[(x*.70,-.045+(z+.045)*.70) for x,z in outline]
 v=[(x,.058,z) for x,z in gem]+[(x*.46,.077,-.046+(z+.046)*.46) for x,z in gem]+[(0,.084,-.046)]
 ff=[];cs=[];L=len(gem)
 for i in range(1,L-1):ff.append((0,i+1,i));cs.append('amberDark')
 for i in range(L):
  j=(i+1)%L;ff.extend([(i,j,j+L),(i,j+L,i+L),(i+L,j+L,2*L)]);cs.extend(['amberDark' if i%2 else 'amber','amber','amberLight' if i%2 else 'amber'])
 W.add(v,ff,cs,{None:1})
 return W.mesh('SM_C2_CopperAmulet')
def jade():
 W=Builder()
 # Twined leather cord, draped, distinct from copper necklace.
 points=[(-.086,.013,.081),(-.074,.027,.048),(-.051,.042,.019),(-.020,.049,.004),(0,.051,-.004),(.030,.043,.014),(.058,.030,.048),(.085,.018,.079)]
 for a,b in zip(points[:-1],points[1:]):
  a,b=Vector(a),Vector(b);d=(b-a).normalized();segment(W,a-d*.004,b+d*.004,.0055,.0055,'leatherLight',7)
 torus(W,(0,.054,-.008),.010,.014,.0035,'copperDark',n=10,m=5)
 # Circular jade medallion, encased in old copper, 12-sided actual beveled disc.
 center=Vector((0,.054,-.053));ax=(0,1,0)
 W.loft([(center+Vector((0,-.010,0)),.039,.039),(center,.047,.047),(center+Vector((0,.010,0)),.047,.047)],ax,16,['copperDark','copper'],{None:1})
 W.loft([(center+Vector((0,.011,0)),.038,.038),(center+Vector((0,.018,0)),.034,.034),(center+Vector((0,.025,0)),.023,.023)],ax,14,['jadeDark','jade'],{None:1})
 # Raised top-face swirl from original hand-authored radial curve.
 spiral=[]
 for i in range(18):
  t=i/17;a=2*pi*1.1*t;radius=.003+.022*t;spiral.append((radius*cos(a),.081,-.053+radius*sin(a)))
 for p,q in zip(spiral[:-1],spiral[1:]):segment(W,p,q,.0023,.0023,'jadeLight',5)
 for x,z in [(-.037,-.053),(.037,-.053),(0,-.015),(0,-.091)]:
  W.ell((x,.068,z),(.0055,.0035,.006),'copperLight',None,7,4)
 return W.mesh('SM_C2_JadeCharm')
def bounds(o):
 coords=[o.matrix_world@v.co for v in o.data.vertices]
 lo=[min(v[i] for v in coords) for i in range(3)];hi=[max(v[i] for v in coords) for i in range(3)]
 return {'min':[lo[0],lo[2],lo[1]],'max':[hi[0],hi[2],hi[1]]}
records=[]
for fn,aid,kind,extra in [(spear,'eq.weapon.sentinel_spear01','weapon',{'socket':'WeaponSocket_R','gripPivotXYZ':[0,0,0],'bladeAxisUnity':'+Y','gripExtentY':[-.14,.145],'equipSlot':'weapon','forCharacter':'chr.enemy.undead01'}),(amulet,'eq.accessory.copper_amulet01','accessory',{'socket':'Chest','mountRule':'derive local from character root/rest transform','mountAnchorRootXYZ':[0,1.40,.215],'mountRotationRootQuaternion':[0,0,0,1],'equipSlot':'accessory','forCharacter':'chr.player.adventurer01'}),(jade,'eq.accessory.jade_charm01','accessory',{'socket':'Chest','mountRule':'derive local from character root/rest transform','mountAnchorRootXYZ':[0,1.40,.215],'mountRotationRootQuaternion':[0,0,0,1],'equipSlot':'accessory','forCharacter':'chr.player.adventurer01'})]:
 o=fn();bpy.context.view_layer.update();assert tuple(o.location)==(0,0,0) and tuple(o.scale)==(1,1,1)
 assert all(len(p.vertices)==3 and p.area>1e-10 for p in o.data.polygons),o.name
 assert all(math.isfinite(c) and 0<=c<=1 for uv in o.data.uv_layers.active.data for c in uv.uv)
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;path=OUT/(o.name+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',bake_space_transform=False,add_leaf_bones=False,bake_anim=False,mesh_smooth_type='FACE',path_mode='RELATIVE',embed_textures=False,use_mesh_modifiers=True)
 rec={'assetId':aid,'kind':kind,'model':str(path.relative_to(ROOT)),'source':'Source/Blender/Stage23C2_Equipment.blend','triangleCount':len(o.data.polygons),'visualBoundsXYZ':bounds(o),'materials':[{'name':mat.name,'baseColor':'Export/Textures/T_C2_EquipmentAtlas_BaseColor.png'}],'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),**extra};records.append(rec);print('EXPORTED',aid,rec['triangleCount'],rec['visualBoundsXYZ'],flush=True)
 bpy.context.collection.objects.unlink(o)
 coll=bpy.data.collections.new(o.name);sc.collection.children.link(coll);coll.objects.link(o)
 o.hide_render=True;o.hide_viewport=True
# Source scene preserves independent asset coordinates; unhide any collection mesh to edit.
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.hide_viewport=False;o.hide_render=False
texpath=TEX/'T_C2_EquipmentAtlas_BaseColor.png'
(MAN/'equipment.json').write_text(json.dumps({'schemaVersion':1,'kitVersion':'C2-Equipment-1.0','unitMeters':1,'coordinate':'C1 verified Blender(x,+logicalZ,logicalY) -> Unity X,Y,Z, root identity, blade +Y','textureHashes':{'Export/Textures/T_C2_EquipmentAtlas_BaseColor.png':hashlib.sha256(texpath.read_bytes()).hexdigest()},'assets':records},indent=2))
source=ROOT/'Source/Blender/Stage23C2_Equipment.blend';bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
for im in bpy.data.images:
 if im.source=='FILE':im.filepath='//../../Export/Textures/'+Path(im.filepath).name;im.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
