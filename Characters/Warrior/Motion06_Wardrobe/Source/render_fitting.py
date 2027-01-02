"""渲染同相位的三个款式。用 -- 输出目录 机位名 运行，A/B/T/M 分别为正斜、背、俯视、实机自动换装轨道。"""
from pathlib import Path
import sys
import bpy
import math
from mathutils import Vector

# 取景中心用相机本地坐标定义，给全程剑尖留白。
def camera(cam,key,t):
    if key in ('A','M'):
        u=min(1,max(0,(t-109)/52))
        u=u*u*(3-2*u)
        vec=Vector((2.75,8.9,2.9)).lerp(Vector((7.4,5.5,2.1)),u)
        x,y,h=-.028+.141*u,.794+.304*u,1.97+.644*u
    elif key=='B':
        vec=Vector((-6.9,-5.9,3))
        x,y,h=-.078,1.19,2.80
    elif key=='T':
        vec=Vector((10,10,12))
        x,y,h=.036,.69,2.4
    else:
        raise ValueError(key)
    rot=(-vec).to_track_quat('-Z','Y')
    cam.rotation_euler=rot.to_euler()
    cam.location=vec+rot@Vector((x,y,0))
    cam.data.ortho_scale=h*1.125


def shoot():
    """待机取样 25 Hz，攻击全帧 50 Hz。自动换装独立从源工程按 50 Hz 取样。"""
    args=sys.argv[sys.argv.index('--')+1:]
    target=Path(args[0])
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.refresh_devices()
    for d in pref.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in pref.devices):
        sc.cycles.device='GPU'
        sc.cycles.denoiser='OPTIX'
    sc.cycles.samples=10
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.render.resolution_x=864
    sc.render.resolution_y=768
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=96
    sc.render.image_settings.color_mode='RGB'
    sc.render.use_persistent_data=True
    for key in args[1:]:
        seq=list(range(1,201)) if key=='M' else list(range(1,161,2))+list(range(161,201))
        for i in ([3] if key=='M' else [0,1,2]):
            directory=target/(key+str(i))
            directory.mkdir(parents=True,exist_ok=True)
            rig['Outfit']=i
            rig.update_tag()
            for t in seq:
                img=directory/f'{t:03d}.jpg'
                if img.is_file():continue
                sc.frame_set(t)
                camera(sc.camera,key,t)
                sc.render.filepath=str(img)
                bpy.ops.render.render(write_still=True)
            print('FINISHED',key,i,len(seq),flush=True)


if __name__=='__main__':
    shoot()
