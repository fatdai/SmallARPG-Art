"""只更新 v02 里的道士施法、手形和武器位置 19–27，保留其他款式。"""
from pathlib import Path
import sys,json
import numpy as np
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ROOT,ARMS,records
from actions import Motion
import craft,mantra,instruments


def bake(sc,rig):
    """保留 NLA 片段边界与骨序，重写独立的 57 帧姿势。"""
    solver=Motion(sc,rig)
    poses=[]
    for j in range(57):
        mantra.cast(solver,j)
        q=[]
        for i,name in enumerate(solver.names):
            rest=solver.ori[i]
            q.append(tuple(rest.inverted()@solver.q[max(0,solver.parent[i])].inverted()@solver.q[i]@rest))
        poses.append((q,tuple(solver.ori[1].inverted()@(solver.h-solver.rest[1]))))
    q=np.array([item[0]for item in poses])
    location=np.array([item[1] for item in poses])
    for j in range(1,len(q)):
        q[j,(q[j]*q[j-1]).sum(axis=1)<0]*=-1
    strip,=[a for tr in rig.animation_data.nla_tracks for a in tr.strips if a.frame_start==591]
    assert strip.frame_end==647
    strip.action.name=strip.name='道门 · 结印送诀'
    curves=strip.action.layers[0].strips[0].channelbags[0].fcurves
    for curve in curves:
        assert len(curve.keyframe_points)==57
        j=solver.names.index(curve.data_path.split('"')[1])
        values=location[:,curve.array_index] if curve.data_path.endswith('.location') else q[:,j,curve.array_index]
        curve.keyframe_points.foreach_set('co',np.column_stack([np.arange(1,58),values]).astype('f4').ravel())
        curve.update()
    clips=json.loads(sc['clips'])
    for c in clips:
        if c['code']=='Charm':c['name']=strip.name
    sc['clips']=json.dumps(clips,ensure_ascii=False)
    for marker in sc.timeline_markers:
        if marker.frame==591:marker.name=strip.name
        if marker.frame==620:marker.name='送诀 · 0.58 秒'


def rebuild(sc):
    """沿用每个物品 ID、挂点与单选驱动，仅替换道士器物。"""
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    bake(sc,rig)
    mantra.seal_shape(body)
    mats=craft.palette()
    data=records()
    for j,title in enumerate(instruments.NAMES):
        item,=[o for o in sc.objects if o.get('arm_id')==19+j]
        collection,=item.users_collection
        key=data[ARMS[18+j]]['id']
        assert collection['item_id']==key
        item.data=instruments.make_mesh(mats,j,True)
        item.name=title
        instruments.sway(item,j)
        item['item_id']=key
        collection.name=f'{19+j:02} · {title}'
        print(item.name,len(item.data.loop_triangles),flush=True)
    rig['Outfit']=15;rig['Weapon']=22;rig.update_tag()
    rig.id_properties_ui('Weapon').update(description='1–9 战士，10–18 法师，19–27 道士法器')
    sc.use_preview_range=True;sc.frame_preview_end=647;sc.frame_preview_start=591
    sc.frame_set(591)
    sc.name='断钟古道 · 道士法器 03'
    sc.camera=next(o for o in sc.objects if o.name.startswith('F1 '))
    sc.camera.location=(-3.83,8.,3.24)
    from mathutils import Vector
    sc.camera.rotation_euler=(Vector((0,.1,1.007))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.ortho_scale=2.68
    txt=bpy.data.texts.new('000 · 道门 03 · 试装指南')
    txt.write('新施法在 591–647 帧，送诀为 620 帧。空格播放，选中 Warrior 骨架修改物体自定义属性。\n'
              'Outfit 14 青囊　15 灵鹤　16 玄龟　17 太虚。原 02 说明中旧道剑均改为下列法器。\n'
              +'\n'.join(f'Weapon {i+19}   {label}'for i,label in enumerate(instruments.NAMES)))
    return rig


if __name__=='__main__':
    dest=Path(sys.argv[sys.argv.index('--')+1])
    assert dest.resolve()!=Path(bpy.data.filepath).resolve()
    rebuild(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True)
