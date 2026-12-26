"""Actual model+rig renders, original authored meshes only; no source modification."""
import bpy,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview';bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C2.blend'))
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=680;sc.render.resolution_y=680;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False;sc.world=bpy.data.worlds.new('PreviewWorld');sc.world.color=(.18,.18,.18);sc.view_settings.view_transform='AgX'
sh=sc.display.shading;sh.light='STUDIO';sh.studiolight_rotate_z=.25;sh.color_type='TEXTURE';sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=True;sh.show_specular_highlight=True;sh.background_type='WORLD';sc.display.render_aa='8'
def active_images():
 for m in bpy.data.materials:
  if m.use_nodes:
   tex=next((n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'),None)
   if tex:m.node_tree.nodes.active=tex
active_images()
bpy.ops.mesh.primitive_plane_add(size=200);floor=bpy.context.object;floor.name='PreviewFloor';floor.location.z=-.008
m=bpy.data.materials.new('PreviewGround');m.diffuse_color=(.23,.25,.23,1);floor.data.materials.append(m)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';sc.camera=cam
names=['Undead','Guardian','Boss','LeatherArmor','BronzeArmor']
def show(nm,clip,frame,phase=False):
 for n in names:
  r=bpy.data.objects[n+'_Rig'];r.animation_data_create();r.animation_data.action=None
  for o in r.children:o.hide_render=n!=nm or (o.name=='Boss_PhaseRunes' and not phase);o.hide_viewport=False
  for b in r.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0)
 r=bpy.data.objects[nm+'_Rig']
 if clip:r.animation_data.action=bpy.data.actions[nm+'_'+clip]
 sc.frame_set(frame);bpy.context.view_layer.update();return r
def camera(loc,target,scale):
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
def render(n):
 sc.render.filepath=str(P/n);bpy.ops.render.render(write_still=True)
for nm,h in [('Undead',1.85),('Guardian',2.05),('Boss',2.5)]:
 show(nm,'Idle',10);camera((2.5,4.2,2.7),(0,0,h*.51),h*1.24);render(nm+'_Idle.png')
 camera((0,5,1.6),(0,0,h*.51),h*1.15);render(nm+'_Front.png')
 camera((5,0,1.7),(0,0,h*.51),h*1.15);render(nm+'_Side.png')
 camera((0,-5,1.6),(0,0,h*.51),h*1.15);render(nm+'_Back.png')
 show(nm,'HeavyAttack' if nm=='Boss' else 'Attack',13,False);camera((2.8,4.5,3.1),(0,0,h*.51),h*1.40);render(nm+'_Attack.png')
 if nm=='Boss':
  show(nm,'PhaseChange',18,True);camera((2.8,4.5,3.2),(0,0,h*.51),h*1.42);render(nm+'_Phase2.png')
# Actual C1 baseline + real imported Idle clip. Overlay remapped to hero bones
# in memory by matching source names; no new avatar/renderer instantiated.
show('LeatherArmor',None,1)
for n in names:
 r=bpy.data.objects[n+'_Rig']
 for o in r.children:o.hide_render=True
orig=set(bpy.data.objects);ref=ROOT.parent/'Stage23'
bpy.ops.import_scene.fbx(filepath=str(ref/'Export/FBX/Characters/SK_C1_Adventurer.fbx'),automatic_bone_orientation=False,use_anim=True)
new=[o for o in bpy.context.scene.objects if o not in orig];hero=next(o for o in new if o.type=='ARMATURE');meshes=[o for o in new if o.type=='MESH'];orig=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(ref/'Export/FBX/Animations/Adventurer/AN_C1_Adventurer_Idle.fbx'),automatic_bone_orientation=False,use_anim=True)
new=[o for o in bpy.context.scene.objects if o not in orig];ar=next(o for o in new if o.type=='ARMATURE');act=ar.animation_data.action
for o in new:
 if o.type=='MESH':o.hide_render=True
hero.animation_data_create();hero.animation_data.action=act
for nm in ['LeatherArmor','BronzeArmor']:
 o=bpy.data.objects[nm+'_SkinnedOverlay'];o.parent=hero;o.matrix_parent_inverse.identity();o.modifiers[0].object=hero;o.hide_render=False
 other='BronzeArmor' if nm=='LeatherArmor' else 'LeatherArmor';bpy.data.objects[other+'_SkinnedOverlay'].hide_render=True
 active_images();sc.frame_set(8);bpy.context.view_layer.update();camera((1.6,4.5,1.9),(0,0,.95),1.8);render(nm+'.png')
print('C2 RENDERS COMPLETE',flush=True)
