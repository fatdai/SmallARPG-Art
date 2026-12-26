"""Read actual exported FBX files in clean Blender; check geometry, skin, skeleton, action samples and hashes.
This is not a claim of Unity verification."""
import bpy, json, hashlib, math
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[2]; MAN=ROOT/'Manifest'
data=json.loads((MAN/'c2_characters.json').read_text()); checks=[]
def imp(path):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.scene.render.fps=30
 bpy.ops.import_scene.fbx(filepath=str(ROOT/path),automatic_bone_orientation=False,use_anim=True)
 return list(bpy.context.scene.objects)
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def cmp(a,b,tol=1e-4):return max(abs(x-y) for x,y in zip(a,b))<tol
def mesh_check(objects,a):
 meshes=[o for o in objects if o.type=='MESH']
 assert meshes,a['assetId']
 for o in meshes:
  assert o.data.uv_layers.active and o.data.materials
  assert not any(not math.isfinite(c) for v in o.data.vertices for c in v.co),o.name
  assert all(len(p.vertices)==3 and p.area>1e-10 for p in o.data.polygons), (o.name,min(p.area for p in o.data.polygons))
  assert all(0-1e-4<=x<=1+1e-4 for l in o.data.uv_layers.active.data for x in l.uv)
  assert o.data.materials[0].name.startswith('MAT_C2_CharacterAtlas'),o.data.materials[0].name
 assert sum(len(o.data.polygons) for o in meshes)==a['triangleCount'],a['assetId']
 pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
 lo=[min(p[k] for p in pts) for k in range(3)];hi=[max(p[k] for p in pts) for k in range(3)]
 bm={'min':[lo[0],lo[2],lo[1]],'max':[hi[0],hi[2],hi[1]]}
 assert cmp(bm['min'],a['visualBoundsXYZ']['min'],.002), (a['assetId'],bm)
 assert cmp(bm['max'],a['visualBoundsXYZ']['max'],.002),(a['assetId'],bm)
 return meshes,bm
for a in data['assets']:
 assert sha(a['model'])==a['sha256']
 objects=imp(a['model']);m,bm=mesh_check(objects,a);result={'id':a['assetId'],'triangles':a['triangleCount'],'boundsXYZ':bm,'meshParts':len(m),'modelReimport':True}
 if a['kind'] in ('character','armor'):
  arms=[o for o in objects if o.type=='ARMATURE'];assert len(arms)==1
  arm=arms[0]
  # Blender FBX importer can infer a connected Root->Hips bone when it
  # guesses Root tail from Hips head. The source EditBone has use_connect=False
  # and the FBX really carries Hips location curves. Blender would otherwise
  # suppress those true translations, unlike Unity Transform hierarchy.
  # Restore ONLY that inferred connection bit; rest matrices must remain exact.
  inferred=arm.data.bones['Hips'].use_connect
  if inferred:
   before={b.name:b.matrix_local.copy() for b in arm.data.bones}
   bpy.context.view_layer.objects.active=arm;bpy.ops.object.select_all(action='DESELECT');arm.select_set(True)
   bpy.ops.object.mode_set(mode='EDIT');arm.data.edit_bones['Hips'].use_connect=False;bpy.ops.object.mode_set(mode='OBJECT')
   assert all(max(abs(before[b.name][i][j]-b.matrix_local[i][j]) for i in range(4) for j in range(4))<1e-6 for b in arm.data.bones)
  result['blenderInferredHipsConnectionRestoredToSource']=inferred
  assert set(arm.data.bones.keys())==set(a['boneNames']);assert arm.data.bones['Root'].parent is None;assert arm.data.bones['WeaponSocket_R'].parent.name=='RightHand'
  assert all(abs(x-1)<1e-4 for x in arm.scale),arm.scale
  bones=set(arm.data.bones.keys())
  for o in m:
   assert any(q.type=='ARMATURE' for q in o.modifiers)
   for v in o.data.vertices:
    gs=[g for g in v.groups if g.weight>1e-6]
    assert 1<=len(gs)<=4,(o.name,v.index,len(gs))
    assert abs(sum(g.weight for g in gs)-1)<1e-4,(o.name,v.index,gs)
    assert all(o.vertex_groups[g.group].name in bones for g in gs)
  if a['kind']=='character':assert abs(bm['max'][1]-a['heightMeters'])<.003 and abs(bm['min'][1])<.003
  # Verify animation-only imported skeletons, and actual mesh deformation by
  # assigning those genuine imported Actions to independently imported skin.
  result['clips']=[]
  for c in a.get('clips',[]):
   assert sha(c['path'])==c['sha256'];prev=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(ROOT/c['path']),automatic_bone_orientation=False,use_anim=True)
   new=[o for o in bpy.context.scene.objects if o not in prev];assert len([o for o in new if o.type=='ARMATURE'])==1
   anim=next(o for o in new if o.type=='ARMATURE');assert set(anim.data.bones.keys())==bones
   for b in arm.data.bones:
    x=anim.data.bones[b.name]
    assert cmp(b.head_local,x.head_local,.002) and cmp(b.tail_local,x.tail_local,.002),(a['assetId'],c['name'],b.name)
   action=anim.animation_data.action;assert action is not None
   low,high=action.frame_range;assert abs((high-low)/30-c['duration'])<.07,(c['name'],action.frame_range)
   arm.animation_data_create();arm.animation_data.action=action
   sc=bpy.context.scene
   def snapshot(f):
    sc.frame_set(round(f));bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();v=[]
    for o in m:
     e=o.evaluated_get(dg);v.extend(e.matrix_world@x.co for x in e.data.vertices)
    return v,arm.pose.bones['Root'].matrix.copy(),arm.pose.bones['WeaponSocket_R'].matrix.copy()
   v0,r0,s0=snapshot(low);v1,r1,s1=snapshot(low+(high-low)*.37);v2,r2,s2=snapshot(high)
   delta=max((x-y).length for x,y in zip(v0,v1));assert delta>.003,(c['name'],'no deformation',delta)
   assert max(abs(r0[i][j]-r1[i][j]) for i in range(4) for j in range(4))<1e-3
   assert max(abs(r0[i][j]-r2[i][j]) for i in range(4) for j in range(4))<1e-3
   if c['loop']:assert max((x-y).length for x,y in zip(v0,v2))<.006,(c['name'],'loop',max((x-y).length for x,y in zip(v0,v2)))
   def ext(v):return {'width':max(p.x for p in v)-min(p.x for p in v),'height':max(p.z for p in v)-min(p.z for p in v),'depth':max(p.y for p in v)-min(p.y for p in v),'minFloorZ':min(p.z for p in v)}
   e0,e1,e2=ext(v0),ext(v1),ext(v2)
   assert action.name.split('|')[-1].split('.')[0]==c['take'],action.name
   assert all(abs(x['minFloorZ'])<.02 for x in (e0,e1,e2)),(a['assetId'],c['name'],e0,e1,e2)
   if c['name'] in ('Idle','Move'):
    # Wider stone monsters have explicitly wider visual envelopes; gameplay occupancy remains data-owned.
    limit=a['heightMeters']*.86 if 'guardian' in a['assetId'] else 1.02
    assert max(x['width'] for x in (e0,e1,e2))<limit,(a['assetId'],c['name'],e0,e1,e2)
    assert max(x['depth'] for x in (e0,e1,e2))<(1.5 if 'boss' in a['assetId'] else 1.15),(a['assetId'],c['name'],e0,e1,e2)
    assert all(x['minFloorZ']>-.09 for x in (e0,e1,e2)),(a['assetId'],c['name'],e0,e1,e2)
   # Bone local Y is the authored weapon blade axis. A weapon in native Blender
   # Z is mounted using -90 X to align the two coordinate systems.
   grip=arm.matrix_world@s1@Matrix.Rotation(-math.pi/2,4,'X')
   blade=(grip@Vector((0,0,1)))-(grip@Vector((0,0,0)))
   sockaxis=(arm.matrix_world@s1).to_3x3()@Vector((0,1,0))
   assert blade.normalized().dot(sockaxis.normalized())>.9999
   result['clips'].append({'sampleBoundsMeters':[e0,e1,e2],'socketBladeAlignmentDot':blade.normalized().dot(sockaxis.normalized()),'clip':c['name'],'importedAction':action.name,'actualFrames':[float(low),float(high)],'durationSeconds':(high-low)/30,'deformedVertexMaxMeters':delta,'rootUnchanged':True,'loopClosureMeters':max((x-y).length for x,y in zip(v0,v2)) if c['loop'] else None,'socketAnimatedDistance':(s1.translation-s0.translation).length})
   arm.animation_data.action=None
   for o in new:bpy.data.objects.remove(o,do_unlink=True)
  result['boneCount']=len(bones);result['normalizedSkinWeights']=True
  if 'boss' in a['assetId']:
   assert any(o.name==a['phaseMesh']['name'] for o in m),[o.name for o in m]
   result['independentPhaseMesh']=a['phaseMesh']['name']
  if a['kind']=='armor':
   # Use the actual pinned C1 baseline FBX, not a synthetic skeleton; exact
   # rest transforms and matching animated skin retargeting.
   original=set(bpy.data.objects);ref=ROOT.parent/'Stage23/Export/FBX/Characters/SK_C1_Adventurer.fbx'
   bpy.ops.import_scene.fbx(filepath=str(ref),automatic_bone_orientation=False,use_anim=True)
   hero=next(o for o in bpy.context.scene.objects if o not in original and o.type=='ARMATURE')
   assert set(hero.data.bones.keys())==bones
   maxerror=0
   for b in arm.data.bones:
    h=hero.data.bones[b.name]
    e=max(abs(b.matrix_local[i][j]-h.matrix_local[i][j]) for i in range(4) for j in range(4))
    maxerror=max(maxerror,e);assert e<.0001,(a['assetId'],b.name,e)
   # Explicit bind matrix of every weighted bone is identical to actual C1.
   result['actualC1PlayerRestMatrixMaxError']=maxerror
   result['skinnedOverlayNoDuplicateBody']=len(m)==1 and 'SkinnedOverlay' in m[0].name
 checks.append(result);print('VERIFIED',a['assetId'],flush=True)
(MAN/'c2_validation.json').write_text(json.dumps({'blenderVersion':bpy.app.version_string,'status':'Blender FBX reimport passed; actual Unity import/Avatar/animator/playmode pending','checks':checks},indent=2))
print('VERIFIED C2',len(checks),'assets,',sum(len(x.get('clips',[])) for x in checks),'clips')
