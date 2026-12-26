"""Repair only affected action FBXs without changing already verified model FBX hashes.
Reproducible standalone corrective export; build_characters.py includes these same final rules."""
import bpy,math,json,hashlib
from math import sin,cos,pi
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Export/FBX';MAN=ROOT/'Manifest'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C1.blend'))
sc=bpy.context.scene
# Load the exact same authored action/FBX exporter functions, not source mesh construction.
src=(ROOT/'Source/Blender/build_characters.py').read_text()
exec(src[src.index('def clearpose('):src.index('def bounds(')])
m=json.loads((MAN/'c1_characters.json').read_text())
for a in m['assets']:
 if a['kind']!='character':continue
 nm='Goblin' if 'goblin' in a['assetId'] else 'Adventurer';gob=nm=='Goblin'
 rig=bpy.data.objects[a['rigRoot']];rig.animation_data.action=None
 for c in a['clips']:
  if c['name'] not in ('Death','Respawn','Move'):continue
  old=bpy.data.actions.get(nm+'_'+c['name'])
  if old:bpy.data.actions.remove(old)
  act,frames=key_action(rig,gob,c['name'],c['duration']);sc.frame_set(1);bpy.context.view_layer.update()
  path=ROOT/c['path'];new=export(path,[rig,bpy.data.objects[nm+'_BodySkin']],True);c['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();c['take']='Scene';c['sourceAction']=act.name
  rig.animation_data.action=None;clearpose(rig)
  print('REPAIRED',nm,c['name'],flush=True)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C1.blend'),compress=True,relative_remap=False)
(MAN/'c1_characters.json').write_text(json.dumps(m,indent=2))
