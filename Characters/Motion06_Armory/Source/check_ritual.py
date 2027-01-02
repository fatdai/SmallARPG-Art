"""道士施法逐帧复核。每一帧以实际形态键和挂点测试九件法器。"""
import sys,bpy,hashlib,json,math
import numpy as np
from mathutils.bvhtree import BVHTree as BVH
from pathlib import Path
from collections import defaultdict
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from audit import xyz
from catalog import DRESS,ARMS
from instruments import NAMES


def intervals(values):
    """相邻采样合并为帧范围，便于回到制作时间轴确认。"""
    out=[]
    for t in sorted(set(values)):
        if out and t==out[-1][-1]+1:out[-1][-1]=t
        else:out.append([t,t])
    return out


def points(obj,frame):
    """将带有随动修形的法器转至人体局部空间。"""
    mesh=obj.data
    p=xyz(mesh)
    if mesh.shape_keys:
        for block in list(mesh.shape_keys.key_blocks)[1:]:
            if block.value:
                q=np.empty_like(p)
                block.data.foreach_get('co',q.ravel())
                p+=(q-xyz(mesh))*block.value
    return p@frame[:3,:3].T+frame[:3,3]


def audit():
    """全动作查地面，新施法查所有衣服和法器三角面接触。"""
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    grip,=[o for o in sc.objects if o.parent_bone=='WeaponSocket_R']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    weapons=[next(o for o in sc.objects if o.get('arm_id')==i)for i in range(19,28)]
    assert [o.name for o in weapons]==NAMES
    assert sc.frame_end==709 and len(rig.data.bones)==25
    graph=bpy.context.evaluated_depsgraph_get()
    metrics=dict(source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
                 release=620,local_seconds=.58,weapon_frames=len(weapons)*709,cast_frames=57,clothes=len(DRESS),
                 max_matrix_difference=0,items={},contact_ranges={},sample_count=0)
    faceids=[[f.vertices[:] for f in o.data.polygons] for o in weapons]
    lows=np.empty((9,709))
    # 先获取全部帧的驱动值，包括早期动作中的默认值。
    reference={}
    for t in range(1,710):
        w=(t-1)%9
        rig['Weapon']=19+w;rig.update_tag()
        sc.frame_set(t)
        M=np.asarray(grip.matrix_world)
        assert all(o.hide_render==o.hide_viewport==(j!=w) for j,o in enumerate(weapons))
        assert body.data.shape_keys.key_blocks['左手 · 剑指诀'].value==0 or 591<=t<=647
        for i,obj in enumerate(weapons):
            p=points(obj,M)
            lows[i,t-1]=p[:,2].min()
        if t in range(591,648):
            reference[t]=np.array([*([b.matrix[:] for b in rig.pose.bones]),grip.matrix_world[:]])
    for i,name in enumerate(NAMES):
        metrics['items'][name]=dict(original_name=ARMS[i+18],id=weapons[i]['item_id'],
            min_mm=round(float(lows[i].min())*1000,2),lowest_frame=int(lows[i].argmin())+1,
            below=intervals((np.where(lows[i]<0)[0]+1).tolist()),triangles=len(weapons[i].data.loop_triangles))
    # 逐时点复用法器包围盒与三角树，精确测试所有服装和显肤。
    wardrobe=[[o for o in sc.objects if o.get('look_id')==n]for n in range(18)]
    collisions=defaultdict(list)
    outfit_min=10
    for t in range(591,648):
        sc.frame_set(t)
        M=np.asarray(grip.matrix_world)
        refs=[]
        for i,prop in enumerate(weapons):
            v=points(prop,M)
            refs.append((v.min(0),v.max(0),BVH.FromPolygons(v.tolist(),faceids[i],all_triangles=True)))
        for k,parts in enumerate(wardrobe):
            rig['Outfit']=k;rig.update_tag();sc.frame_set(t)
            assert sum(mod.show_render for mod in body.modifiers if mod.type=='MASK')==1
            assert all(o.hide_render==o.hide_viewport==(o['look_id']!=k)for batch in wardrobe for o in batch)
            current=np.array([*([b.matrix[:] for b in rig.pose.bones]),grip.matrix_world[:]])
            metrics['max_matrix_difference']=max(metrics['max_matrix_difference'],float(abs(current-reference[t]).max()))
            for ob in [body,*parts]:
                p=xyz(ob.evaluated_get(graph).data)
                lo=p.min(0);hi=p.max(0)
                outfit_min=min(outfit_min,float(lo[2]))
                tree=None
                for j,(a,b,tool) in enumerate(refs):
                    if (lo>b).any() or (hi<a).any():continue
                    if tree is None:tree=BVH.FromObject(ob,graph)
                    hits=tool.overlap(tree)
                    if not hits:continue
                    if ob==body:
                        # 掌心握把的接触与远离握把的接触分开统计。
                        if all(abs(weapons[j].data.polygons[x].center.z)<.065 and
                               math.hypot(*weapons[j].data.polygons[x].center[:2])<.022 for x,_ in hits):continue
                    collisions[f'{DRESS[k]} / {NAMES[j]} / {ob.name}'].append(t)
            metrics['sample_count']+=9
        if t%10==0:print('checked',t,metrics['sample_count'],flush=True)
    metrics['outfit_floor_min_mm']=round(outfit_min*1000,3)
    for key,ts in collisions.items():metrics['contact_ranges'][key]=intervals(ts)
    return metrics


if __name__=='__main__':
    output=Path(sys.argv[sys.argv.index('--')+1])
    assert output.suffix=='.json'
    data=audit()
    output.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('CHECKED',data['sample_count'],'cases, contacts',len(data['contact_ranges']))
    assert data['max_matrix_difference']<1e-5 and data['outfit_floor_min_mm']>=0
    assert not data['contact_ranges'] and all(v['min_mm']>=0 for v in data['items'].values())
