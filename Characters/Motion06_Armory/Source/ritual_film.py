"""同一影棚对照 v02 与 v03。灵鹤用相同机位，其他款式按器形选择观察角。"""
import sys,bpy,math
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ROOT
# 机位方位角与仰角独立。末两镜看俯视与手部。
CAMERAS=[
    (15,22,-26,14,1.142,2.755),(14,19,22,9,.96,2.24),(14,20,-14,12,.94,2.29),
    (15,21,33,9,.96,2.28),(15,22,54,14,.94,2.22),(16,23,9,16,.91,2.22),
    (16,24,32,13,.94,2.26),(17,25,-6,14,.92,2.23),(17,26,48,15,.96,2.26),
    (17,27,33,12,.95,2.35),(15,22,45,40.3,.84,2.16),(17,27,-16,9,1.286,1.86)]
# 对照采用同样构图，旧剑上举时也保留剑尖。



def shoot(dst,legacy):
    """逐帧取真实几何和相机。失败后可从同目录复跑。"""
    s=bpy.context.scene
    r=next(o for o in s.objects if o.type=='ARMATURE')
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for v in prefs.devices:v.use=v.type=='OPTIX'
    if any(v.use for v in prefs.devices):s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
    s.cycles.samples=10;s.cycles.max_bounces=2;s.cycles.use_denoising=True
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
    s.render.image_settings.color_mode='RGB'
    s.render.use_persistent_data=True
    for j,(outfit,weapon,az,el,height,span) in enumerate(CAMERAS):
        if (legacy or '--pair' in sys.argv) and j>0:break
        r['Outfit']=outfit;r['Weapon']=weapon;r.update_tag()
        w,h=(704,768) if not j else (1016,764)
        s.render.resolution_x=w;s.render.resolution_y=h
        angle=math.radians(az)
        v=Vector((math.sin(angle),math.cos(angle),math.tan(math.radians(el))))
        cam=s.camera;cam.data.ortho_scale=span*max(1,w/h)
        cam.location=Vector((0,.18,height))+v*9
        cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        target=dst/('old' if legacy else f'new{j}')
        target.mkdir(parents=True,exist_ok=True)
        for local in range(57):
            image=target/f'{local:02}.jpg'
            if image.exists():continue
            s.frame_set(591+local)
            s.render.filepath=str(image)
            bpy.ops.render.render(write_still=True)
        print('SHOT',target,flush=True)


if __name__=='__main__':
    folder=Path(sys.argv[sys.argv.index('--')+1])
    for rev in (3,2):
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/f'Motion06_Armory_v0{rev}.blend'),load_ui=False,use_scripts=False)
        shoot(folder,rev==2)
