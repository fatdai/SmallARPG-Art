"""同一机位、铁壁重甲与 C 铁剑，对照 v02 原片和展臂版的全部 41 个采样。"""
import bpy,sys
from pathlib import Path
from mathutils import Vector

sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE')
rig['Outfit']=1;rig['Weapon']=1
rig.update_tag()
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.refresh_devices()
for v in p.devices:v.use=v.type=='OPTIX'
if any(v.use for v in p.devices):
    sc.cycles.device='GPU';sc.cycles.denoiser='OPTIX'
sc.cycles.samples=14;sc.cycles.max_bounces=2;sc.cycles.use_denoising=True
sc.render.use_persistent_data=True
sc.render.resolution_x=792;sc.render.resolution_y=730;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.quality=96
d=Path(sys.argv[sys.argv.index('--')+1])
d.mkdir(parents=True,exist_ok=True)
cam=sc.camera
offset=Vector((8.6,3.42,1.73))
cam.location=Vector((0,.44,1.133))+offset
cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=3.095
for f in range(82):
    sc.frame_set(f+161)
    sc.render.filepath=str(d/f'{f:03}.jpg')
    bpy.ops.render.render(write_still=True)
