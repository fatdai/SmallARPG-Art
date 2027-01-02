"""从已审母版装配新版角色，将所有衣装和兵器装在同一骨架上。"""
from pathlib import Path
import sys
import json
import bpy

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from catalog import ROOT,TRIAL,ART,ARMS,DRESS,records
import wardrobe,craft,dress


def bind(target,attr,owner,key,expr):
    """仅使用 Blender 原生简单表达式，禁用自动执行脚本也可换装。"""
    driver=target.driver_add(attr).driver
    driver.type='SCRIPTED'
    var=driver.variables.new()
    var.name='sel'
    var.type='SINGLE_PROP'
    var.targets[0].id=owner
    var.targets[0].data_path='["'+key+'"]'
    driver.expression=expr


def visibility(o,rig,attr,n):
    """渲染和视口共用同一个选择器。"""
    for prop in ('hide_viewport','hide_render'):
        bind(o,prop,rig,attr,'sel != '+str(n))


def prepare(rig,body):
    """按露肤边界分组，保留 UV 与已确认的握持差量。"""
    rig['Outfit']=8
    rig.id_properties_ui('Outfit').update(min=0,max=17,default=8,description='  '.join(f'{i} {n}' for i,n in enumerate(DRESS)))
    rig.update_tag()
    bpy.context.view_layer.update()
    wardrobe.underlap(body,rig)
    keys=body.data.shape_keys
    for f in keys.animation_data.drivers:
        if '腕甲内搭接' in f.data_path:
            f.driver.expression='fit!=0 and fit!=14'
    sleeves=[[0,14],[1,3,4,5,6,7,8,9],[2,10,11,12,13,15,16,17]]
    for n,ids in enumerate(sleeves):
        stop=(.466,.394,.509)[n]
        indices=[v.index for v in body.data.vertices for x,y,z in [v.co]
                 if z>1.483 or (z>1.341 and abs(x)<.15) or (abs(x)>stop and z>1.23)]
        g=body.vertex_groups.new(name=['卷袖 · 搭接','短袖 · 搭接','长袖 · 搭接'][n])
        g.add(indices,1,'REPLACE')
        md=body.modifiers.new(g.name,'MASK')
        md.vertex_group=g.name
        for prop in ['show_viewport','show_render']:
            bind(md,prop,rig,'Outfit',' or '.join(f'sel=={j}' for j in ids))


def build(output,task):
    """重建独立交付物，不改动母版或审过的三衣工程。"""
    bpy.ops.wm.open_mainfile(filepath=str(wardrobe.TEMPLATE), load_ui=True, use_scripts=False)
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    sc.frame_set(1)
    data=records()
    prepare(rig,body)
    m=craft.palette()
    clothes,=[c for c in sc.collection.children if c.name.startswith('08 ')]
    for i,name in enumerate(DRESS):
        group=bpy.data.collections.new(f'{i:02} · {name}')
        clothes.children.link(group)
        group['item_id']=data[name]['id']
        dress.sew(rig,group,i,m)
        for o in group.objects:
            o.name=f'{i:02} · '+o.name
            o['look_id']=i
            visibility(o,rig,'Outfit',i)
        print('OUTFIT',i,name,sum(len(o.data.loop_triangles) for o in group.objects),flush=True)
    if task!='clothes':
        import arms
        arms.equip(sc,rig,m,data)
    if task=='full':
        import actions
        actions.compose(sc,rig,body)
    if task=='full':
        rig['Weapon']=4
        rig.update_tag()
        rig.select_set(True)
        bpy.context.view_layer.objects.active=rig
        sc.use_preview_range=True
        sc.frame_preview_end=241
        sc.frame_preview_start=202
        note=bpy.data.texts.new('0000 · 演武场 · 先读我')
        clips=json.loads(sc['clips'])
        note.write('演武场 · Motion06　单骨架试装版 02\\n'
                   '默认循环展臂下劈。Alt P 关闭预览范围，时间轴上按标记查看其他片段。\\n'
                   '选中 Warrior 骨架，在物体属性下的自定义属性编辑 Outfit 和 Weapon。\\n'
                   '下方各片段用于独立试播。切换动作请跳到对应区间，播放同一段时随时可换衣。\\n'
                   '法杖选 10–18 配法杖聚焰，道剑 19–27 配引诀，双手试作选 6–9 配重斩。\\n\\n'
                   +'\\n'.join(str(c['start'])+'–'+str(c['start']+c['duration'])+'  '+c['name'] for c in clips)
                   +'\\n\\nOutfit\\n'+'\\n'.join(f'{i}  {n}'for i,n in enumerate(DRESS))
                   +'\\n\\nWeapon\\n'+'\\n'.join(f'{i}  {n}'for i,n in enumerate(ARMS,1)))
    sc.frame_set(202 if task=='full' else 1)
    sc.render.filepath='//Review/Render/'
    sc.render.resolution_x=1440;sc.render.resolution_y=1200
    sc.camera.data.ortho_scale=3.53
    sc.name='断钟古道 · 角色装备'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,copy=True)
    print('WROTE',output)


if __name__=='__main__':
    dest,task=sys.argv[sys.argv.index('--')+1:]
    build(Path(dest),task)
