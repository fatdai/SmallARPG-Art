"""Scoped production correction: extend each boot shaft into the foot and
blend the terminal ring to Foot; weld visual overlap at goblin ear roots.
Preserves all rig rest transforms, Actions, asset IDs and triangle counts.
Re-export only affected model files + goblin clip files containing its skin."""
import bpy,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
ROOT=Path(__file__).resolve().parents[2];MAN=ROOT/'Manifest';OUT=ROOT/'Export/FBX'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C1.blend'));sc=bpy.context.scene
src=(ROOT/'Source/Blender/build_characters.py').read_text()
exec(src[src.index('def clearpose('):src.index('assets=[];models=[]')])
m=json.loads((MAN/'c1_characters.json').read_text())
for a in m['assets']:
 if a['kind']!='character':continue
 nm='Goblin' if 'goblin' in a['assetId'] else 'Adventurer';gob=nm=='Goblin';rig=bpy.data.objects[a['rigRoot']]
 rig.animation_data.action=None;clearpose(rig);sc.frame_set(1);bpy.context.view_layer.update()
 armor=bpy.data.objects[nm+'_ArmorLeather'];body=bpy.data.objects[nm+'_BodySkin']
 fac=rig.data.bones['Hips'].head_local.z/(.56 if gob else .89)
 # End ring located on ankle plane perpendicular to lower-leg axis. Match by
 # plane dot product rather than an arbitrary Z cutoff. Authored leg shaft is
 # a closed loft, and cap-center is included in the terminal ring blend.
 for side in ['Left','Right']:
  lo=rig.data.bones[side+'LowerLeg'];ankle=lo.tail_local.copy();dist=lo.tail_local-lo.head_local;axis=dist.normalized()
  lg=armor.vertex_groups[side+'LowerLeg'];fg=armor.vertex_groups[side+'Foot'];indices=[]
  for v in armor.data.vertices:
   w=next((g.weight for g in v.groups if g.group==lg.index),0)
   if w>.99 and abs((v.co-ankle).dot(axis))<.0001:
    v.co+=dist*.17;indices.append(v.index)
  assert len(indices) in (8,13), (nm,side,len(indices))
  lg.add(indices,.55,'REPLACE');fg.add(indices,.45,'REPLACE')
  print('BOOT_OVERLAP',nm,side,len(indices),float(dist.length*.17),flush=True)
 armor.data.update()
 if gob:
  hy=.061;zbase=1.04-.025*.73
  for s in [-1,1]:
   for x,y,z,newx in [(.086,hy,zbase+.07,.052),(.103,hy-.018,zbase+.132,.063),(.105,hy+.021,zbase+.091,.062)]:
    old=Vector((s*x*fac,y*fac,z*fac));hits=[v for v in body.data.vertices if (v.co-old).length<.0001]
    assert len(hits)==1,(s,x,y,z,len(hits));hits[0].co.x=s*newx*fac
  body.data.update();print('EAR_ROOT_OVERLAP',nm,6,flush=True)
 bpy.context.view_layer.update()
 a['visualBoundsXYZ']=bounds([o for o in rig.children if o.type=='MESH'])
 a['sha256']=digest(export(ROOT/a['model'],[rig]+list(rig.children),False))
 if gob:
  for c in a['clips']:
   rig.animation_data.action=bpy.data.actions[c['sourceAction']];sc.frame_start=1;sc.frame_end=c['frameEnd'];sc.frame_set(1);bpy.context.view_layer.update()
   c['sha256']=digest(export(ROOT/c['path'],[rig,body],True))
  rig.animation_data.action=None;clearpose(rig)
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C1.blend'),compress=True,relative_remap=False)
(MAN/'c1_characters.json').write_text(json.dumps(m,indent=2))
print('JOINT_REPAIR_COMPLETE',flush=True)
