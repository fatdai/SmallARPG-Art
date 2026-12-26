"""Actual source mesh, material, rig and Actions. Render in a temporary scene; no changes saved."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/Stage23_C1.blend'))
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=800;sc.render.resolution_y=800;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
sc.world=bpy.data.worlds.new('PreviewWorld');sc.world.color=(.18,.18,.18)
sc.view_settings.view_transform='AgX'
sh=sc.display.shading;sh.light='STUDIO';sh.studiolight_rotate_z=.25;sh.color_type='TEXTURE';sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=True;sh.show_specular_highlight=True;sh.background_type='WORLD';sc.display.render_aa='16'
for m in bpy.data.materials:
 if m.use_nodes:
  tex=next((n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'),None)
  if tex:m.node_tree.nodes.active=tex

def light(n,loc,power,col,s):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=n;o.data.energy=power;o.data.color=col;o.data.shape='DISK';o.data.size=s;o.rotation_euler=(Vector((0,0,.9))-o.location).to_track_quat('-Z','Y').to_euler();return o
light('Key',(-3,4,5),650,(1,.85,.65),5);light('Fill',(3,3,2),430,(.68,.85,1),4);light('Rim',(0,-3,4),800,(1,.62,.34),3)
# Dark neutral matte base with no baked shadows.
bpy.ops.mesh.primitive_plane_add(size=200);floor=bpy.context.object;floor.name='PreviewFloor';floor.location.z=-.008
mat=bpy.data.materials.new('PreviewGround');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.09,.095,.09,1);mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9;floor.data.materials.append(mat)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';sc.camera=cam
pairs=[('Adventurer','IronSword'),('Goblin','RustCleaver')]
def show(name):
 for n,w in pairs:
  r=bpy.data.objects[n+'_Rig'];r.location=(0,0,0)
  for child in r.children:child.hide_render=n!=name;child.hide_viewport=False
  weapon=bpy.data.objects['SM_C1_'+w];weapon.hide_viewport=False;weapon.hide_render=n!=name
  weapon.parent=None
  r.animation_data.action=None
 return bpy.data.objects[name+'_Rig'],bpy.data.objects['SM_C1_'+dict(pairs)[name]]
def set_pose(name,clip,frame):
 r,w=show(name)
 if clip:
  r.animation_data.action=bpy.data.actions[name+'_'+clip]
  sc.frame_set(frame)
 else:
  for b in r.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0)
 bpy.context.view_layer.update()
 w.matrix_world=r.matrix_world@r.pose.bones['WeaponSocket_R'].matrix@Matrix.Rotation(-math.pi/2,4,'X')
 return r,w
def camera(loc,target,scale):
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
def render(name):
 sc.render.filepath=str(P/name);bpy.ops.render.render(write_still=True)
for name,weapon in pairs:
 h=1.75 if name=='Adventurer' else 1.24
 r,w=set_pose(name,'Idle',8);camera((2.5,4.2,2.5),(0,0,h*.52),h*1.4);render(name+'_Idle.png')
 camera((0,4,1.4),(0,0,h*.50),h*1.20);render(name+'_Front.png')
 camera((4,0,1.4),(0,0,h*.50),h*1.20);render(name+'_Side.png')
 camera((0,-4,1.4),(0,0,h*.50),h*1.20);render(name+'_Back.png')
 r,w=set_pose(name,'Attack1' if name=='Adventurer' else 'Attack',11);camera((2.5,4.2,2.5),(0,0,h*.52),h*1.45);render(name+'_Attack.png')
# Actual game-like orthographic view, side by side; mount weapons after positioning rigs.
for i,(name,weap) in enumerate(pairs):
 r,w=set_pose(name,'Idle',1)
# Show both and pose simultaneously
for i,(name,weap) in enumerate(pairs):
 r=bpy.data.objects[name+'_Rig'];r.animation_data.action=bpy.data.actions[name+'_Idle'];r.location=((i-.5)*1.2,0,0)
 for o in r.children:o.hide_render=False
 w=bpy.data.objects['SM_C1_'+weap];w.hide_render=False
sc.frame_set(6);bpy.context.view_layer.update()
for name,weap in pairs:
 r=bpy.data.objects[name+'_Rig'];w=bpy.data.objects['SM_C1_'+weap];w.matrix_world=r.matrix_world@r.pose.bones['WeaponSocket_R'].matrix@Matrix.Rotation(-math.pi/2,4,'X')
camera((3.4,5.6,4.5),(0,0,.75),3.05);render('C1_Lineup.png')
