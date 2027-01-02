"""在相同正交镜头、姿势和灯光下成对渲染 03 与 04 版道士法器。"""
from pathlib import Path
import sys,math,bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from catalog import ROOT

# 身份不因版本变化。俯视机位取自大地图的 (10,12,-10)。
ROBES=[14,14,15,15,16,16,17,17,17]
ANGLES=[(28,16),(25,13),(34,16),(31,17),(25,12),(25,14),(30,14),(29,15),(25,14)]
ORDER=[3,8,0,1,2,4,5,7,6]


def shoot(scene_file,dest,indices):
    """不改变角色高度、动作时间或手势。固定相机视野，报告显示时刻。"""
    bpy.ops.wm.open_mainfile(filepath=str(scene_file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    cam=sc.camera
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:device.use=device.type=='OPTIX'
    if any(v.use for v in prefs.devices):
        sc.cycles.device='GPU'
        sc.cycles.denoiser='OPTIX'
    sc.cycles.samples=10;sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.quality=96
    for k in indices:
        slot=dest/str(k+19)
        slot.mkdir(exist_ok=True,parents=True)
        rig['Outfit']=ROBES[k];rig['Weapon']=k+19
        rig.update_tag()
        for view in ['map','front']:
            if view=='front':
                az,el=ANGLES[k]
                vec=Vector((math.sin(math.radians(az)),math.cos(math.radians(az)),math.tan(math.radians(el))))
                target=Vector((.07,.095,.98))
                width,height,span=688,668,2.52
                times=range(56)
            else:
                vec=Vector((10,10,12)).normalized()
                target=Vector((0,0,.9))
                # 保留 1080p 原比例的局部画面。主相机垂直覆盖 8.4 m。
                width=height=316
                span=8.4*height/1080
                times=[29]
            sc.render.resolution_x=width;sc.render.resolution_y=height
            cam.location=target+vec*9
            cam.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
            cam.data.ortho_scale=span
            for f in times:
                path=slot/('map.jpg' if view=='map' else f'{f:02d}.jpg')
                if path.is_file():continue
                sc.frame_set(591+f)
                sc.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
        print('DONE',dest.name,k+19,flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    target=Path(args[0])
    for ver,filename in [('03',ROOT/'Motion06_Armory_v03.blend'),('04',Path(args[1]))]:
        chosen=[k for k in ORDER if len(args)==2 or str(19+k) in args[2:]]
        shoot(filename,target/ver,chosen)
