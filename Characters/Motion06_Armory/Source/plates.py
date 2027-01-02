"""同焦距正视灯光下的装备形制实渲。输入源文件为已装配演武场。"""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector,Matrix

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ROOT
sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE')
cam=sc.camera
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for device in pref.devices:device.use=device.type=='OPTIX'
if any(d.use for d in pref.devices):sc.cycles.device='GPU';sc.cycles.denoiser='OPTIX'
sc.cycles.samples=18;sc.cycles.max_bounces=2;sc.cycles.use_denoising=True
sc.render.use_persistent_data=True;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=95
sc.render.image_settings.color_mode='RGB'
sc.render.resolution_x=1750;sc.render.resolution_y=1090
folder=ROOT/'Review'
d=Path(sys.argv[sys.argv.index('--')+1])
d.mkdir(exist_ok=True)
# 试装主体与报告对应，取无遮挡的正斜站姿，保持同一脚底和相机高度。
rig['Weapon']=1
cam.location=(2.6,8.9,3.1)
cam.rotation_euler=(Vector((0,0,.88))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=2
sc.render.resolution_x=476;sc.render.resolution_y=720
for i in range(18):
    rig['Outfit']=i;rig.update_tag();sc.frame_set(1)
    sc.render.filepath=str(d/f'look{i:02}.jpg')
    bpy.ops.render.render(write_still=True)
# 只在临时场景实例化兵器，保留真实长度。正面由 +Y 观察。
for col in sc.collection.children:
    if not col.name.startswith(('05 ','06 ','07 ')):col.hide_render=True
sc.render.resolution_x=1980;sc.render.resolution_y=1050
for role,idx,pitch,scale in [('法杖',10,.493,4.57),('道剑',19,.302,2.86)]:
    col=bpy.data.collections.new(role)
    sc.collection.children.link(col)
    for j in range(9):
        master,=[o for o in sc.objects if o.get('arm_id')==idx+j]
        ob=bpy.data.objects.new(role+str(j+1),master.data)
        col.objects.link(ob)
        ob.location=((4-j)*pitch,0,-min(v.co.z for v in ob.data.vertices)+.014)
        ob.rotation_euler[2]=(math.pi if idx==10 else 0)+.18
    target=Vector((0,0,.942 if idx==10 else .564))
    cam.location=target+Vector((0,8,1.33))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    sc.render.filepath=str(folder/(role+'同尺.jpg'))
    bpy.ops.render.render(write_still=True)
    col.hide_render=True
