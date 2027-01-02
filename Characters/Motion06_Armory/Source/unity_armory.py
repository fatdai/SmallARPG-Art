"""从 v04 原装配导出 Unity 试装资源。保留原骨序、修形通道、披风接地及武器握点。"""
from pathlib import Path
import sys, io, json, gzip, struct, math, hashlib
import numpy as np
import bpy
from mathutils import Quaternion, Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import pack,actions
from actions import V,X,Y,Z,ease
from catalog import DRESS,ARMS,records,ROOT

# Unity interleaved vertex: 位置、法线、颜色、UV、关节、权重、材质参数、四个修形向量。
VERT=np.dtype([('pos','<f4',3),('norm','<f4',3),('tint','u1',4),('uv','<f4',2),
               ('bone','u1',4),('weight','u1',4),('params','u1',4),('morph','<i2',12)])
assert VERT.itemsize==72


def save(folder,name,blob):
    """压缩独立部件，按需加载，每个稳定 ID 只对应一份网格。"""
    data=gzip.compress(blob,compresslevel=5,mtime=0)
    (folder/(name+'.bytes')).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def geometry(folder,objects,bones,mode,name,mask=-1):
    """合并不同材质与修形组到单网格，参数第二字节保存修形通道和保体积标记。"""
    parts=[]
    for obj in objects:
        data=pack.mesh_data(obj,bones,mode)
        channel=0
        if mode=='body':channel=1
        elif obj.data.shape_keys:
            channel=5 if mode=='weapon' else 4 if '披风' in obj.name else 2 if 'Right' in obj.name else 3
        data['params'][:,1]=channel*2+(data['params'][:,1]>0)
        parts.append(data)
    raw=np.concatenate(parts)
    if name.startswith('Bare'):
        # 三种露肤组的上臂都被衣服完整隔开。取自然左臂镜像到右侧，保留原角色 UV。
        tris=raw.reshape(-1,3)
        x=tris['geo'][:,:,0]
        left=(x<-.3).all(axis=1)
        right=(x>.3).all(axis=1)
        assert np.array_equal((np.abs(x)>.3).any(axis=1),left|right)
        mirrored=tris[left,::-1].copy()
        mirrored['geo'][:,:,[0,3]]*=-1
        mirrored['morph'][:,:,::3]*=-1
        ids=mirrored['bone']
        ids[(ids>=7)&(ids<=10)]+=4
        mirrored['params'][:,:,1]=12+(mirrored['params'][:,:,1]&1)
        raw=np.concatenate([tris[~right],mirrored]).ravel()
    _,indices,tri=np.unique(raw.view('V72').ravel(),return_index=True,return_inverse=True)
    src=raw[indices]
    result=np.empty(len(src),VERT)
    result['pos']=src['geo'][:,:3]
    result['norm']=src['geo'][:,3:6]
    result['tint']=src['color']
    result['uv']=src['geo'][:,6:]
    for k in ('bone','weight','params','morph'):result[k]=src[k]
    assert np.all(result['bone']<=25) and np.all(result['weight'].sum(1)>0)
    texture=b''
    if mode=='weapon':
        image=pack.texture(objects[0].data.materials[0])
        if image:
            # 原始 2K 武器底色按试装分辨率导出，原图不改写。
            reduced=image.copy()
            reduced.scale(512,512)
            reduced.file_format='PNG'
            reduced.filepath_raw=str(folder.parent/(name+'.png'))
            reduced.save()
            texture=Path(reduced.filepath_raw).read_bytes()
    header=struct.pack('<4i',len(src),len(tri),mask,len(texture))
    digest=save(folder,name,header+result.tobytes()+tri.astype('<i4').tobytes()+texture)
    print('MESH',name,len(src),len(tri)//3,mask,len(texture),flush=True)
    return dict(vertices=len(src),triangles=len(tri)//3,mask=mask,sha256=digest)


def empty_pose(m,frame):
    """空手沿用躯干、下盘与命中时点。改右臂为蓄拳、直拳、前冲和转身横击。"""
    strike=202<=frame<=242
    charge=432<=frame<=477
    sweep=478<=frame<=533
    if strike or charge:
        t=frame-(202 if strike else 432)
        at=16 if strike else 20
        end=40 if strike else 45
        guard=ease(t,0,at-6)*(1-ease(t,at+6,end))
        hit=ease(t,at-6,at)*(1-ease(t,at+1,at+10))
        start=m.joint(12)
        draw=V((.085,.174,-.162))
        reach=V((-.091,.496,-.058)) if charge else V((-.115,.491,-.076))
        m.hand(1,start+draw.lerp(reach,hit),V((.56,-.36,-.88)),m.q[14],guard)
        m.hand(-1,m.joint(8)+V((.092,.228,-.074)),V((-.6,-.32,-1)),m.q[10],guard*.94)
    elif sweep:
        guard=ease(frame,478,492)*(1-ease(frame,514,533))
    else:guard=0
    # 让拳面顺着前臂送出。松手时放平手腕，保留少量自然下垂。
    for j,axis in [(14,X),(10,-X)]:
        if j==10 and not guard:continue
        direction=(m.joint(j)-m.joint(j-1)).normalized()
        aligned=(m.q[j]@axis).rotation_difference(direction)@m.q[j]
        m.q[j]=m.q[j].slerp(aligned,.76+.24*guard if j==14 else guard)
    return guard


def avoid(rig,grip,t):
    """按宽袖和衣摆的扫掠范围调整手腕，握点、法器外形和掌心一起转动。"""
    arm=rig.pose.bones['RightHand']
    head=arm.head.copy()
    axis=Z
    angle=0.
    if 243<=t<=294:
        angle=17*(1-ease(t,273,288))
    elif 295<=t<=315:
        angle=-8*ease(t,295,297)*(1-ease(t,310,315))
    elif 316<=t<=431:
        axis=(head-rig.pose.bones['RightLowerArm'].head).cross(grip.matrix_world.to_3x3()@Z).normalized()
        angle=18*(ease(t,322,330)*(1-ease(t,353,361))+ease(t,396,404)*(1-ease(t,420,430)))
    rotation=Quaternion(axis,math.radians(angle))
    return head,rotation


def poses(folder,s,rig,body):
    """共享一条 50 Hz 时间轴。右臂变体与原样本逐帧对齐，切武器时不重启动作。"""
    m=actions.Motion(s,rig)
    names=m.names
    assert rig.data.bones.keys()==names and len(names)==25
    grip=next(o for o in s.objects if o.parent_bone=='WeaponSocket_R')
    cloth=[o for o in s.objects if o.get('look_id')==2 and o.data.shape_keys]
    fan=next(o for o in s.objects if o.get('arm_id')==22)
    groups=[body]+[next(o for o in cloth if k in o.name)for k in ('Right','Left','披风')]+[fan]
    inverse=[rig.data.bones[n].matrix_local.inverted() for n in names]
    result=[]
    for frame in range(1,710):
        s.frame_set(frame)
        transforms=[rig.pose.bones[n].matrix@inv for n,inv in zip(names,inverse)]
        row=[]
        def dq(q,pos):
            """单位四元数及对偶部，Shader 以原米制坐标计算。"""
            d=Quaternion((0,*pos))@q
            row.extend((q.x,q.y,q.z,q.w,d.x*.5,d.y*.5,d.z*.5,d.w*.5))
        for mat in transforms+[grip.matrix_world]:dq(mat.to_quaternion().normalized(),mat.translation)
        for o in groups:
            vals=[k.value for k in list(o.data.shape_keys.key_blocks)[1:]]
            if o==body:vals=vals[:2]+vals[4:]
            row.extend((vals+[0]*4)[:4])
        m.h=rig.pose.bones['Hips'].head.copy()
        m.q=[t.to_quaternion().normalized()for t in transforms]
        fist=empty_pose(m,frame)
        for j in (8,9,10,12,13,14):dq(m.q[j],m.joint(j)-m.q[j]@m.rest[j])
        row.extend((0.,0.,fist,0.))
        center,turn=avoid(rig,grip,frame)
        for mat in [transforms[14],transforms[15],grip.matrix_world]:
            dq(turn@mat.to_quaternion().normalized(),center+turn@(mat.translation-center))
        result.append(row)
    raw=np.asarray(result,dtype='<f4')
    assert raw.shape==(709,304) and np.isfinite(raw).all()
    return save(folder,'Poses',raw.tobytes())


def export(folder):
    """固定模板、三种露肤边界、十八身衣服和二十七件武器。"""
    s=bpy.context.scene
    assert s.frame_end==709 and 'scale_review' in s
    folder.mkdir(exist_ok=False,parents=True)
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    body,=[o for o in s.objects if o.name.startswith('Motion06  |')]
    bones=rig.data.bones.keys()
    data=records()
    metrics={'source':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'clips':json.loads(s['clips']),'meshes':{}}
    for i,label in enumerate(DRESS):
        rig['Outfit']=i;rig.update_tag();s.frame_set(1)
        if i<3:
            key='Body'+str(i)
            metrics['meshes'][key]=geometry(folder,[body],bones,'body',key)
            key='Bare'+str(i)
            metrics['meshes'][key]=geometry(folder,[body],bones,'body',key)
        key=data[label]['id'] or 'Base'
        parts=[o for o in s.objects if o.get('look_id')==i]
        mask=0 if i in (0,14) else 1 if i in (1,3,4,5,6,7,8,9) else 2
        metrics['meshes'][key]=geometry(folder,parts,bones,'cloth',key,mask)
    for i,label in enumerate(ARMS):
        key=data[label]['id']
        parts=[o for o in s.objects if o.get('arm_id')==i+1]
        metrics['meshes'][key]=geometry(folder,parts,bones,'weapon',key)
    rig['Outfit']=2;rig['Weapon']=22;rig.update_tag();s.frame_set(1)
    metrics['poses']=poses(folder,s,rig,body)
    (folder.parent/'ArmoryReport.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
    print('EXPORTED',len(metrics['meshes']),flush=True)


if __name__=='__main__':
    export(Path(sys.argv[sys.argv.index('--')+1]))
