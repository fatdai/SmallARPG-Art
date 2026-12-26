"""Independent actual FBX reimport and exact source geometry/pivot/UV checks,
plus root-space Chest attachment transform on the existing C1 source rig."""
from pathlib import Path
import bpy,json,hashlib,math
from mathutils import Vector,kdtree,Matrix
ROOT=Path(__file__).resolve().parents[2];m=json.loads((ROOT/'Manifest/equipment.json').read_text());report=[]
def xyz(v):return (v.x,v.z,v.y)
def kd(coords):
 t=kdtree.KDTree(len(coords))
 for i,v in enumerate(coords):t.insert(Vector(v),i)
 t.balance();return t
def volume(o):
 d=o.data;d.calc_loop_triangles();vs=[o.matrix_world@v.co for v in d.vertices]
 return sum(vs[t.vertices[0]].dot(vs[t.vertices[1]].cross(vs[t.vertices[2]]))/6 for t in d.loop_triangles)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/Stage23C2_Equipment.blend'))
source={o.name:([xyz(o.matrix_world@v.co) for v in o.data.vertices],volume(o)) for o in bpy.context.scene.objects if o.type=='MESH'}
for r in m['assets']:
 p=ROOT/r['model'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(p),use_image_search=True);bpy.context.view_layer.update()
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1;o=objs[0]
 assert all(abs(o.matrix_world[i][j]-(1 if i==j else 0))<2e-5 for i in range(4) for j in range(4)),o.matrix_world
 assert len(o.data.polygons)==r['triangleCount'] and all(len(p.vertices)==3 and p.area>1e-10 for p in o.data.polygons)
 assert o.data.uv_layers and all(math.isfinite(c) and 0<=c<=1 for uv in o.data.uv_layers.active.data for c in uv.uv)
 a,vol=source[p.stem];b=[xyz(o.matrix_world@v.co) for v in o.data.vertices];ka,kb=kd(a),kd(b)
 assert all(ka.find(Vector(v))[2]<.00002 for v in b) and all(kb.find(Vector(v))[2]<.00002 for v in a)
 assert abs(volume(o)-vol)<.00001
 lo=[min(v[i] for v in b) for i in range(3)];hi=[max(v[i] for v in b) for i in range(3)]
 assert all(abs(lo[i]-r['visualBoundsXYZ']['min'][i])<2e-5 and abs(hi[i]-r['visualBoundsXYZ']['max'][i])<2e-5 for i in range(3))
 assert all(img.size[0]>0 for img in bpy.data.images if img.source=='FILE')
 if r['kind']=='weapon':assert abs(lo[1]+.40)<2e-5 and abs(hi[1]-.95)<2e-5 and hi[1]-lo[1]>1.3
 else:assert hi[2]<.09 and lo[2]>=0 and hi[1]<.10 and lo[1]>-.11
 report.append({'assetId':r['assetId'],'triangles':len(o.data.polygons),'boundsXYZ':{'min':lo,'max':hi},'rootIdentity':True,'sourceGeometryExact':True,'UVAndTexture':True,'passed':True})
 print('PASS',r['assetId'],len(o.data.polygons),flush=True)
# Verify mount transform mathematically against real editable rig, if available.
# Does not claim actual Unity equip/unequip; program must validate rest reference
# and that local pose follows Chest without clipping on both armor styles.
rigfile=ROOT.parents[1]/'Characters/Stage23/Source/Blender/Stage23_C1.blend'
mount={}
if rigfile.exists():
 bpy.ops.wm.open_mainfile(filepath=str(rigfile));rig=bpy.data.objects['Adventurer_Rig'];rig.animation_data.action=None
 for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update();bone=rig.pose.bones['Chest']
 anchor=Vector((0,.215,1.40));parent=rig.matrix_world@bone.matrix
 local=parent.inverted()@anchor
 assert ((parent@local)-anchor).length<1e-6
 assert 'WeaponSocket_R' in rig.pose.bones
 # Sample actual source Action to demonstrate Chest-relative mount follows rig.
 rig.animation_data.action=bpy.data.actions['Adventurer_Attack1'];bpy.context.scene.frame_set(10);bpy.context.view_layer.update()
 after=(rig.matrix_world@rig.pose.bones['Chest'].matrix)@local
 assert (after-anchor).length>.001
 mount={'referenceRig':'C1 Adventurer_Rig','bone':'Chest','rootAnchorXYZ':[0,1.40,.215],'mountedPoseMotionMeters':(after-anchor).length,'restTransformRoundtrip':True,'unityRuntimeTest':'pending'}
(ROOT/'Manifest/validation.json').write_text(json.dumps({'blenderVersion':bpy.app.version_string,'verified':len(report),'models':report,'mountTransformBlender':mount,'unityImport':'pending actual integration'},indent=2))
print('VALIDATED C2 equipment',len(report),mount,flush=True)
