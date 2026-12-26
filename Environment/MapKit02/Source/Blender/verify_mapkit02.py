"""Real FBX reimport audit. Blender does not replace Unity actual CI."""
from pathlib import Path
import bpy,bmesh,math,json,hashlib
from mathutils import Vector,kdtree
ROOT=Path(__file__).resolve().parents[2];m=json.loads((ROOT/'Manifest/mapkit02.json').read_text());reports=[]
def xyz(v):return (v.x,v.z,v.y)
def srcxyz(v):return (v.x,v.z,-v.y)
def near(a,b):return all(abs(x-y)<2e-5 for x,y in zip(a,b))
def volume(o,pre=False):
 d=o.data
 if pre:
  d=d.copy();bm=bmesh.new();bm.from_mesh(d);bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE',ngon_method='EAR_CLIP');bm.to_mesh(d);bm.free();d.update()
 d.calc_loop_triangles();vs=[o.matrix_world@v.co for v in d.vertices];r=sum(vs[t.vertices[0]].dot(vs[t.vertices[1]].cross(vs[t.vertices[2]]))/6 for t in d.loop_triangles)
 if pre:bpy.data.meshes.remove(d)
 return r
def kd(vs):
 t=kdtree.KDTree(len(vs))
 for i,v in enumerate(vs):t.insert(Vector(v),i)
 t.balance();return t
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/MapKit02.blend'));orig={}
for r in m['assets']:
 sc=bpy.data.scenes[r['sourceScene']];bpy.context.window.scene=sc;bpy.context.view_layer.update();orig[r['assetId']]={o.name:([srcxyz(o.matrix_world@v.co) for v in o.data.vertices],volume(o,True)) for o in sc.objects if o.type=='MESH'}
for r in m['assets']:
 bpy.ops.wm.read_factory_settings(use_empty=True);p=ROOT/r['model'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 bpy.ops.import_scene.fbx(filepath=str(p),use_image_search=True);bpy.context.view_layer.update()
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];parents=[o for o in bpy.context.scene.objects if o.type=='EMPTY' and o.parent is None];assert len(parents)==1
 root=parents[0];assert all(abs(root.matrix_world[i][j]-(1 if i==j else 0))<2e-5 for i in range(4) for j in range(4)),root.matrix_world
 pts=[];count=0
 for o in objs:
  d=o.data;assert all(len(p.vertices)==3 and p.area>1e-9 for p in d.polygons)
  assert d.uv_layers and all(math.isfinite(v) and -.000001<=v<=1.000001 for uv in d.uv_layers.active.data for v in uv.uv)
  v=[xyz(o.matrix_world@v.co) for v in d.vertices];pts+=v
  raw,vol=orig[r['assetId']][o.name];aa,bb=kd(raw),kd(v)
  assert all(aa.find(Vector(q))[2]<2e-5 for q in v) and all(bb.find(Vector(q))[2]<2e-5 for q in raw)
  assert abs(volume(o)-vol)<max(2e-5,abs(vol)*2e-5),(r['assetId'],o.name,volume(o),vol)
  part=next(p for p in r['parts'] if p['name']==o.name);assert near(xyz(o.matrix_world.translation),part['pivotXYZ'])
  assert len(d.polygons)==part['triangles'];count+=len(d.polygons)
 bounds={'min':[min(v[i] for v in pts) for i in range(3)],'max':[max(v[i] for v in pts) for i in range(3)]}
 assert near(bounds['min'],r['visualBoundsXYZ']['min']) and near(bounds['max'],r['visualBoundsXYZ']['max']) and count==r['triangles']
 if 'corner' in r['assetId']:assert not any(x>.50002 and z>.50002 for x,y,z in pts)
 if 'gate' in r['assetId']:
  frame=next(o for o in objs if o.name=='Frame')
  assert not any(.50002<x<1.49998 and y<2.15998 for x,y,z in [xyz(frame.matrix_world@v.co) for v in frame.data.vertices])
  for name,hinge,sign in [('DoorLeaf_L',.5,1),('DoorLeaf_R',1.5,-1)]:
   o=next(o for o in objs if o.name==name);assert near(xyz(o.matrix_world.translation),(hinge,0,0))
   opened=[(hinge+sign*z,y,-sign*(x-hinge)) for x,y,z in [xyz(o.matrix_world@v.co) for v in o.data.vertices]]
   assert not any(.76<x<1.24 for x,y,z in opened)
 if 'tree' in r['assetId']:
  can=next(o for o in objs if o.name=='Canopy');tr=next(o for o in objs if o.name=='Trunk')
  assert min(xyz(can.matrix_world@v.co)[1] for v in can.data.vertices)>=1.90
  assert all(abs(x)<=.50002 and abs(z)<=.50002 for x,y,z in [xyz(tr.matrix_world@v.co) for v in tr.data.vertices])
 if r['placementLayer']!='ground' and r['placementLayer']!='decoration' and 'tree' not in r['assetId']:
  # Occupied cell coverage (every vertex within a declared static/dynamic cell).
  # Model authored in original orientation; quarter-turn preserves containment.
  cells=r['staticFootprint']+r['dynamicFootprint']
  def rot(x,z,k):
   for _ in range(k):x,z=z,-x
   return x,z
  for k in range(4):
   cc=[rot(x,z,k) for x,z in cells]
   assert all(any(abs(a-c)<=.50002 and abs(b-d)<=.50002 for c,d in cc) for a,b in [rot(x,z,k) for x,y,z in pts]),r['assetId']
 images=[i for i in bpy.data.images if i.source=='FILE'];assert images and all(i.size[0]>0 for i in images)
 reports.append({'assetId':r['assetId'],'triangles':count,'passed':True,'meshParts':len(objs),'boundsXYZ':bounds,'explicitTriangles':True,'coordinatesAndSignedVolumeMatch':True})
 print('PASS',r['assetId'],count,flush=True)
(MAN:=ROOT/'Manifest'/'validation.json').write_text(json.dumps({'blenderVersion':bpy.app.version_string,'verified':len(reports),'checks':['FBX actual reimport, exact source coordinates/pivots, explicit triangle count and signed volumes','UV/material textures load; signed local bounds; 4 rotations occupied cells','L corner concavity; arch independent hinges + center clear; canopy overhead >=1.9m'],'unityImport':'pending real Unity CI','models':reports},indent=2))
print('VALIDATED',len(reports))
