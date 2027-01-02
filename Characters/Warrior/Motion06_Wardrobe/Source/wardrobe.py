"""同一副 Motion06 骨架上的三件试装。用 Blender 5.0 对试衣母版执行。"""
from pathlib import Path
import sys
import bpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
TEMPLATE=ROOT.parent/'Motion06_Template/Motion06_Fitting_v01.blend'
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
import tailor, legs, seal, mantle

LOOKS=['归营常服','铁壁重甲','战神战甲']
ITEMS=['','item.set.warrior.ironwall.armor','item.set.warrior.wargod.armor']


def drive(owner,path,rig,expression):
    """纯数字驱动器，禁用自动运行脚本也能换装。"""
    d=owner.driver_add(path).driver
    v=d.variables.new()
    v.name='fit'
    v.type='SINGLE_PROP'
    v.targets[0].id=rig
    v.targets[0].data_path='["Outfit"]'
    seq='(0 if frame<54 else 1 if frame<107 else 2 if frame<165 else 0 if frame<174 else 1 if frame<184 else 2)'
    d.expression=expression.replace('fit','('+seq+' if fit==3 else fit)')


def underlap(body,rig):
    """对隐藏于领口及护腕下的边带做局部修形，保留母版和原手形通道。"""
    neck=body.shape_key_add(name='领内搭接',from_mix=False)
    arm=body.shape_key_add(name='腕甲内搭接',from_mix=False)
    for i,vertex in enumerate(body.data.vertices):
        x,y,z=vertex.co
        if abs(x)<.17 and 1.33<z<1.497:
            # 后颈与锁骨内侧向领口下缘收，正面和下颌保持原轮廓。
            w=tailor.ease((1.49-z)/.056)
            neck.data[i].co=(x*(1-.39*w),y*(1-.38*w) if y<0 else y*(1-.29*tailor.ease((1.419-z)/.04)),z)
        if .517<abs(x)<.715:
            w=tailor.ease((abs(x)-.517)/.045)*tailor.ease((.715-abs(x))/.025)
            arm.data[i].co=(x,y*(1-.24*w),1.39+(z-1.39)*(1-.24*w))
    neck.value=1
    drive(arm,'value',rig,'fit > 0')


def keep_skin(body,rig,look):
    """非破坏式保留头颈和每件衣服袖口以下的露肤。"""
    stop=(.466,.394,.509)[look]
    verts=[]
    for v in body.data.vertices:
        x,y,z=v.co
        if z>1.483 or (z>1.341 and abs(x)<.15) or (abs(x)>stop and z>1.23):
            verts.append(v.index)
    tag='露肤 · '+LOOKS[look]
    g=body.vertex_groups.new(name=tag)
    g.add(verts,1,'REPLACE')
    mask=body.modifiers.new(tag,'MASK')
    mask.vertex_group=g.name
    for path in ('show_viewport','show_render'):drive(mask,path,rig,f'fit == {look}')
    print(tag,len(verts))


def create():
    """从模板制作三个独立衣装集合，保留角色、手形、挂点和时间线。"""
    bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE), load_ui=True, use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    rig,=[o for o in scene.objects if o.type=='ARMATURE']
    body,=[o for o in scene.objects if o.name.startswith('Motion06  |')]
    assert len(rig.data.bones)==25 and rig["Weapon"]==1
    rig["Outfit"]=1
    rig.id_properties_ui('Outfit').update(min=0,max=3,soft_min=0,soft_max=3,default=1,
                                        description="0 归营常服   1 铁壁重甲   2 战神战甲   3 动画中换装")
    rig.update_tag()
    bpy.context.view_layer.update()
    parent,=[c for c in scene.collection.children if c.name.startswith('08 ')]
    underlap(body,rig)
    mats=tailor.materials()
    for i,name in enumerate(LOOKS):
        scene.frame_set(1)
        group=bpy.data.collections.new(f'{i} · {name}')
        parent.children.link(group)
        group['item_id']=ITEMS[i]
        keep_skin(body,rig,i)
        tailor.build(rig,group,i,mats)
        legs.build(rig,group,i,mats)
        if i==2:
            seal.build(rig,group,mats)
            mantle.build(rig,group,mats)
        for obj in group.objects:
            obj["look_id"]=i
            obj.name=f'{i} / '+obj.name
            for path in ['hide_viewport','hide_render']:drive(obj,path,rig,f'fit != {i}')
        print('SEWN',i,name,len(group.objects),sum(len(o.data.loop_triangles) for o in group.objects))
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return scene,rig,body


def save_scene():
    """整理交互面板，保存独立母文件，重开作品检查显隐。"""
    path=ROOT/'Warrior_C_Wardrobe_v01.blend'
    if path.exists():raise FileExistsError(path)
    s,rig,body=create()
    rig['Outfit']=3
    rig.update_tag()
    s.frame_set(1)
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    for screen in bpy.data.screens:
        if screen.name!='Layout':continue
        for area in screen.areas:
            if area.type=='PROPERTIES':area.spaces.active.context='OBJECT'
    s.render.resolution_x=1440
    s.render.resolution_y=1200
    s.camera.data.ortho_scale=3.27
    for f,name in [(54,'→ 铁壁'),(107,'→ 战神'),(165,'→ 常服'),(174,'→ 铁壁'),(184,'→ 战神')]:
        s.timeline_markers.new(name,frame=f)
    s.render.filepath='//Review/Render/'
    bpy.data.texts.new('000  三衣试穿 · 操作').write("""战士 · 衣装试作 01 / C 版铁剑
空格播放。选中 Warrior 骨架，在物体属性底部的自定义属性中选择 Outfit。
0 归营常服　1 铁壁重甲　2 战神战甲　3 自动（默认）
固定服装时可以在不暂停动作的情况下更换编号。请保持 Weapon 为 1。
自动切换帧 54、107、165、174、184。1–160 待机，161–200 普攻，177 命中，201 为回环参考。
08 衣装下的三组网格共享原始 25 骨，每组有专属身体遮罩。肩甲和披风随本片时间轴修形。
本件承接 v02 的原有待机与下劈动作。其他机位 F1–F5 见母版说明。F1–F4 用于近景检查。
旧试握模型保留为隐藏参照。可在材质预览或渲染下检查颜色与光泽。
""")
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=True,use_scripts=False)
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    assert rig['Outfit']==3 and rig['Weapon']==1
    for f in range(1,202):
        sc.frame_set(f)
        i=0 if f<54 else 1 if f<107 else 2 if f<165 else 0 if f<174 else 1 if f<184 else 2
        for o in sc.objects:
            if 'look_id' in o:
                assert (o['look_id']!=i)==o.hide_render==o.hide_viewport,(o.name,f)
    print('AUTO 201 OK',path)


if __name__=='__main__':
    save_scene()
