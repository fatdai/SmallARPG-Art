"""只读全帧换装核查。输出文件只写命令行指定的 JSON。"""
import bpy,json,sys,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import DRESS,ARMS,SUITED


def xyz(mesh):
    """逐帧读取包含修形的实际顶点。"""
    p=np.empty((len(mesh.vertices),3),'f4')
    mesh.vertices.foreach_get('co',p.ravel())
    return p


def audit():
    """逐帧对照换装后骨骼和握点，检查每件兵器净空及抽样的几何接触。"""
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    grip,=[o for o in sc.objects if o.parent_bone=='WeaponSocket_R']
    data=json.loads(sc['clips'])
    graph=bpy.context.evaluated_depsgraph_get()
    clothes=[[o for o in sc.objects if o.get('look_id')==i] for i in range(18)]
    weapons=[[o for o in sc.objects if o.get('arm_id')==i+1] for i in range(27)]
    labels=ARMS[:18]+[batch[0].name for batch in weapons[18:]]
    assert len(rig.data.bones)==25 and all(clothes) and all(weapons)
    frames=range(1,sc.frame_end+1)
    result=dict(blender=bpy.app.version_string,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
                clips=data,frames=len(frames),weapons={},outfits={},max_pose_delta=0,visibility_errors=[],floor={},checks=0)
    sample=set()
    for clip in data:
        first,n=clip['start'],clip['duration']
        sample.update([first,first+n//2,first+n])
        if clip['impact']:sample.update([first+clip['impact']+i for i in [-2,0,2]])
    sample=sorted(sample)
    # 逐帧调换兵器，检查法宝及历史试握件不会被错误启用。
    poses=[];offsets=[];elbow=[];left_error=[]
    for t in frames:
        w=(t-1)%27
        rig['Weapon']=w+1;rig['Outfit']=(t-1)%18
        rig.update_tag();sc.frame_set(t)
        poses.append([np.asarray(b.matrix).copy()for b in rig.pose.bones])
        offsets.append(np.asarray(grip.matrix_world).copy())
        pp=rig.pose.bones
        e=pp['RightLowerArm'].head
        elbow.append(np.degrees((pp['RightUpperArm'].head-e).angle(pp['RightHand'].head-e)))
        if t>=648:
            l=pp['LeftHand'].matrix@rig.data.bones['LeftHand'].matrix_local.inverted()
            contact=l@Vector((-.7959,.012,1.3863))
            left_error.append((contact-grip.matrix_world@Vector((0,0,-.16))).length)
        if any(o.hide_render!=(j!=w) or o.hide_viewport!=(j!=w)for j,parts in enumerate(weapons) for o in parts):
            result['visibility_errors'].append(['weapon',t,w])
    offsets=np.array(offsets)
    poses=np.array(poses)
    result['impact_elbow_degrees']={k:round(float(elbow[t-1]),3)for k,t in [('v02',177),('reach',218),('Q',452),('E',502)]}
    result['heavy_grip_center_max_error_mm']=round(max(left_error)*1000,3)
    # 刚性兵器和挂点共原点，矩阵乘积得到每帧所有刃部、镶件和尾端的高度。
    for j,parts in enumerate(weapons):
        assert all(np.allclose(np.array(o.matrix_basis),np.eye(4)) for o in parts)
        v=np.concatenate([xyz(o.data) for o in parts])
        h=np.array([(v@mat[2,:3]).min()+mat[2,3] for mat in offsets])
        result['weapons'][labels[j]]=dict(triangles=sum(len(o.data.loop_triangles) for o in parts),
            lowest_mm=round(float(h.min())*1000,3),frame=int(h.argmin()+1),below=int((h<-.0001).sum()))
    print('WEAPON LOW',min(o['lowest_mm'] for o in result['weapons'].values()),flush=True)
    # 同一时刻的 18 套试装仍使用同一套动作。每件衣服跑过全部时间线。
    for i,outfit in enumerate(clothes):
        rig['Outfit']=i;rig['Weapon']=1
        rig.update_tag()
        minima={};overlap=[];body_low=100
        for t in frames:
            sc.frame_set(t)
            m=np.asarray([np.asarray(b.matrix) for b in rig.pose.bones])
            delta=max(float(np.max(np.abs(m-poses[t-1]))),float(np.max(np.abs(np.asarray(grip.matrix_world)-offsets[t-1]))))
            result['max_pose_delta']=max(delta,result['max_pose_delta'])
            evalbody=body.evaluated_get(graph).data
            actual=len(evalbody.polygons)
            body_low=min(body_low,float(xyz(evalbody)[:,2].min()))
            if t==1:
                expected=actual
                triangles=sum(len(o.evaluated_get(graph).data.loop_triangles)for o in outfit)
            if actual!=expected or sum(m.show_render for m in body.modifiers if m.type=='MASK')!=1 or any(
                    o.hide_render or o.hide_viewport for o in outfit):
                result['visibility_errors'].append(['clothes',i,t])
            result['checks']+=1
            if t in sample:
                assert all(o.hide_render==(n!=i) and o.hide_viewport==(n!=i)for n,group in enumerate(clothes)for o in group)
                blade=next(o for o in weapons[0] if 'Blade' in o.name)
                wxyz=xyz(blade.data)@offsets[t-1,:3,:3].T+offsets[t-1,:3,3]
                tree=BVHTree.FromPolygons(wxyz.tolist(),[p.vertices[:] for p in blade.data.polygons])
                lo=wxyz.min(0);hi=wxyz.max(0)
            for o in outfit:
                ev=o.evaluated_get(graph)
                p=xyz(ev.data)
                h=float(p[:,2].min())
                if h<minima.get(o.name,[10])[0]:minima[o.name]=[h,t]
                if t in sample and np.all(p.max(0)>=lo) and np.all(p.min(0)<=hi):
                    if tree.overlap(BVHTree.FromObject(o,graph)):overlap.append([t,o.name])
        record=dict(triangles=triangles,body_faces=expected,body_low_mm=round(body_low*1000,3),
                    min_mm=round(min(t[0] for t in minima.values())*1000,3),
                    c_blade_contact_samples=overlap,below=[(n,t,round(v*1000,2))for n,(v,t)in minima.items()if v<-.001])
        result['outfits'][DRESS[i]]=record
        print(i,DRESS[i],record,flush=True)
    result['blade_sample_frames']=sample
    return result


if __name__=='__main__':
    result=audit()
    output=Path(sys.argv[sys.argv.index('--')+1])
    assert output.suffix=='.json'
    output.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    assert not result['visibility_errors'] and result['max_pose_delta']<.00001
    print('POSE SWITCH VERIFIED',result['checks'])
