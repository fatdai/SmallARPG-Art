"""只读打开已保存的工程，所有画面由几何体和 Cycles 摄影棚渲染。"""
import bpy,sys,json,math
from pathlib import Path
from time import perf_counter
args=sys.argv[sys.argv.index('--')+1:]
d=Path(args[0])
task=args[1]
s=bpy.context.scene
cam={o.name[:2]:o for o in s.objects if o.type=='CAMERA'}
s.render.use_persistent_data=True
s.cycles.use_denoising=True
s.render.resolution_percentage=100
s.cycles.device='CPU'
if 'cpu' not in args:
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'
    p.refresh_devices()
    for gpu in p.devices: gpu.use=gpu.type=='OPTIX'
    if any(i.use and i.type=='OPTIX' for i in p.devices):
        s.cycles.device='GPU'
print('Cycles device',s.cycles.device,flush=True)
if task!='spin':
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    for key,name,w,h in [('02','Front',1200,1800),('01','Studio',2160,1440),('04','Detail',1600,1200),('05','Grip',1440,960),('03','Side',768,1600)]:
        s.camera=cam[key]
        s.render.filepath=str(d/(name+'.png'))
        s.render.resolution_x=w
        s.render.resolution_y=h
        s.render.film_transparent=name=='Front'
        s.cycles.samples=96 if name!='Side' else 48
        if task=='preview':
            s.render.resolution_percentage=45
            s.cycles.samples=24
            s.render.film_transparent=False
        bpy.ops.render.render(write_still=True)
if task in ('spin','all'):
    objects=[o for o in s.objects if o.type=='MESH']
    s.camera=cam['06']
    s.render.resolution_x=624
    s.render.resolution_y=936
    s.render.film_transparent=True
    s.render.image_settings.file_format='WEBP'
    s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.quality=92
    s.cycles.samples=28
    s.cycles.max_bounces=2
    spin=d/'Turntable'
    spin.mkdir(exist_ok=True)
    for i in range(36):
        for ob in objects:ob.rotation_euler.z=math.tau*i/36
        s.render.filepath=str(spin/f'{i:02d}.webp')
        bpy.ops.render.render(write_still=True)

