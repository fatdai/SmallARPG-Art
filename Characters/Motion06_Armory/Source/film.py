"""同一场景逐段切换装备，输出角色审片的高质量帧。"""
import sys,bpy,math,json
from pathlib import Path
from mathutils import Vector
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from catalog import DRESS,ARMS

# 款式、兵器、标注、帧号、相机方位和俯角。
def shots():
    """采样保留每个动作的关键帧，各衣服在真实片段中切换。"""
    return [
      (8,4,'虎首与鳞甲',range(1,94,3),23,16),
      (8,4,'展臂下劈 · 半速',range(202,242),49,14),
      (0,1,'归营待机',range(1,76,3),26,14),
      (3,1,'移动',list(range(243,263))+list(range(243,263)),62,16),
      (4,3,'急停',range(264,295),28,19),
      (5,5,'受击',range(295,316),41,11),
      (6,7,'双手重斩',range(648,710),63,13),
      (7,8,'旋身横扫',range(478,534),28,32),
      (1,2,'前压斩',range(432,478),64,10),
      (9,6,'双手重斩',range(648,710),33,14),
      (10,11,'聚焰',range(534,591),47,16),
      (11,13,'霜华',range(534,591),13,22),
      (12,15,'紫电',range(534,591),64,15),
      (13,18,'赤翎抱晶',range(534,591),16,14),
      (14,20,'引诀',range(591,648),22,12),
      (15,22,'鹤羽引诀',range(591,648),37,21),
      (16,24,'下劈',range(202,243),46,22),
      (17,27,'太虚引诀',range(591,648),18,19),
      (2,1,'倒地',range(316,385,2),108,25),
      (2,1,'复活',range(385,432),108,25),
      (2,9,'双手重斩',range(648,710),64,16),
      (2,1,'绯云披风',range(202,243),148,21)
    ]


def render(dest):
    """按剑尖、杖首和脚底的姿势包围盒自动留白。"""
    dest.mkdir(parents=True,exist_ok=True)
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    cam=sc.camera
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX';pref.refresh_devices()
    for d in pref.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in pref.devices):
        sc.cycles.device='GPU';sc.cycles.denoiser='OPTIX'
    sc.cycles.samples=9;sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True;sc.render.use_persistent_data=True
    sc.render.resolution_x=1032;sc.render.resolution_y=768;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=95;sc.render.image_settings.color_mode='RGB'
    index=0;chapters=[]
    graph=bpy.context.evaluated_depsgraph_get()
    for n,(cost,w,title,times,a,h) in enumerate(shots()):
        rig['Outfit']=cost;rig['Weapon']=w;rig.update_tag()
        vec=Vector((math.sin(math.radians(a)),math.cos(math.radians(a)),math.tan(math.radians(h))))
        q=(-vec).to_track_quat('-Z','Y')
        axes=np.asarray(q.to_matrix())[:,:2]
        objs=[body]+[o for o in sc.objects if o.get('arm_id')==w or o.get('look_id')==cost]
        projected=[]
        for t in times:
            sc.frame_set(t)
            for o in objs:
                ev=o.evaluated_get(graph)
                m=np.array(ev.matrix_world)
                projected.append((np.array(ev.bound_box)@m[:3,:3].T+m[:3,3])@axes)
        xy=np.concatenate(projected)
        lo=xy.min(0);hi=xy.max(0)
        center=(lo+hi)/2
        size=hi-lo
        scale=max(2.04,size[1]+.19,(size[0]+.25)*768/1032)
        if n in [18,19]:
            center=[.78,.67];scale=2.62
        cam.rotation_euler=q.to_euler()
        cam.location=vec*10+q@Vector((*center,0))
        cam.data.ortho_scale=scale*1032/768
        chapters.append(dict(first=index,last=index+len(times),outfit=DRESS[cost],arm=ARMS[w-1],title=title))
        (dest/'shots.json').write_text(json.dumps(chapters,ensure_ascii=False),encoding='utf8')
        for t in times:
            path=dest/f'{index:04}.jpg'
            index+=1
            if path.exists():continue
            sc.frame_set(t)
            sc.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
        print('SHOT',n,index,flush=True)


if __name__=='__main__':
    render(Path(sys.argv[sys.argv.index('--')+1]))
