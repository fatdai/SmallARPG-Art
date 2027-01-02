"""在 Motion06 的原 25 骨上制作一条可编辑的角色动作校验带。"""
from pathlib import Path
import gzip,struct,math,sys,json
import bpy
import numpy as np
from mathutils import Vector,Quaternion,Matrix
from math import radians,sin,cos,pi,sqrt
from catalog import GAME

V=Vector
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
IDENTITY=Quaternion()


def ease(t,a,b):
    """端点速度归零。"""
    x=min(1,max(0,(t-a)/(b-a)))
    return x*x*(3-2*x)


def rz(deg):
    """绕竖轴转动，正向为向角色左侧。"""
    return Quaternion(Z,radians(deg))


def pose_data():
    """只读 604 导出包的骨骼变换，保留原时间和采样顺序。"""
    path=GAME/'Assets/Game/Art/Characters/Motion06/Resources/Motion06/Hero.m06'
    with gzip.open(path,'rb') as f:
        def string():
            return f.read(f.read(1)[0]).decode()
        assert struct.unpack('<ii',f.read(8))==(604,468)
        names=[string() for _ in range(25)]
        takes={string():struct.unpack('<if',f.read(8))for _ in range(14)}
        raw=np.frombuffer(f.read(468*25*28),dtype='<f4').reshape(468,25,7)
    tracks={}
    start=0
    for name,(n,secs) in takes.items():
        tracks[name]=raw[start:start+n];start+=n
    return names,tracks


def along(keys,t):
    """用带平滑端点的三次曲线连接手写支点，保留连续速度。"""
    for j in range(len(keys)-1):
        a,b=keys[j],keys[j+1]
        if t<=b[0]:
            before,after=keys[max(0,j-1)],keys[min(len(keys)-1,j+2)]
            u=(t-a[0])/(b[0]-a[0])
            g=u*(1-u)*(b[0]-a[0])
            return [x+(y-x)*u*u*(3-2*u)+g*((1-u)*(y-pre)/(b[0]-before[0])*(j>0)-u*(post-x)/(after[0]-a[0])*(j+2<len(keys)))
                    for x,y,pre,post in zip(a[1:],b[1:],before[1:],after[1:])]
    return keys[-1][1:]


class Motion:
    """世界姿势先解关节，再转回母版的骨骼局部四元数。"""
    def __init__(self,sc,rig):
        self.names,self.raw=pose_data()
        self.sc,self.rig=sc,rig
        bones=[rig.data.bones[n]for n in self.names]
        self.rest=[b.head_local.copy()for b in bones]
        self.ori=[b.matrix_local.to_quaternion()for b in bones]
        self.parent=[self.names.index(b.parent.name)if b.parent else -1 for b in bones]
        self.palm=self.rest[15]-self.rest[14]+.008*X
        self.v2=[]
        for t in range(1,202):
            sc.frame_set(t)
            self.v2.append((rig.pose.bones['Hips'].head.copy(),[(rig.pose.bones[b.name].matrix@b.matrix_local.inverted()).to_quaternion() for b in bones]))
        self.reset(0)

    def reset(self,t):
        """取 v02 的实测姿势，不累加上一帧误差。"""
        self.h=self.v2[t][0].copy()
        self.q=[v.copy() for v in self.v2[t][1]]

    def joint(self,j):
        """用绑定长度向前计算关节坐标。"""
        if j==1:return self.h
        k=self.parent[j]
        return self.joint(k)+self.q[k]@(self.rest[j]-self.rest[k])

    def raw_pose(self,name,frame):
        """将导出包的世界变形分解为姿势和骨盆位置。"""
        raw=self.raw[name]
        k=min(len(raw)-2,int(frame))
        f=frame-k
        def rawq(v):
            return Quaternion((v[3],v[0],v[1],v[2])).normalized()
        self.q=[rawq(a).slerp(rawq(b),f) for a,b in zip(raw[k],raw[k+1])]
        self.h=self.q[1]@self.rest[1]+V(raw[k,1,4:]).lerp(V(raw[k+1,1,4:]),f)
        if name=='Death':
            # 侧放掌心，收住斧背和长杖。末端先转平再落地。
            f=ease(frame,3,21)
            self.h.z+=.049*ease(frame,27,45)
            self.q[14]=self.q[14].slerp(self.weapon(-21,3.85,-90),f)
            self.q[15]=self.q[15].slerp(self.weapon(-21,3.85,-90),f)
        else:self.q[15]=self.q[14].copy()

    def mix(self,h,qs,f):
        """连续过渡身体旋转和重心。"""
        self.h=self.h.lerp(h,f)
        self.q=[a.slerp(b,f)for a,b in zip(self.q,qs)]

    def world(self,j,q):
        """带动骨骼及其整条子链。"""
        for i in range(j,len(self.q)):
            k=i
            while k>j:k=self.parent[k]
            if k==j:self.q[i]=q@self.q[i]

    def hand(self,side,target,pole,wr,blend=1.0):
        """双连杆解算，弯曲平面由肘部引导，不改变骨长或缩放。"""
        a=self.names.index('RightUpperArm' if side>0 else 'LeftUpperArm')
        s=self.joint(a)
        v=target-s
        n=v.normalized()
        ab=(self.rest[a+1]-self.rest[a]).length
        bc=(self.rest[a+2]-self.rest[a+1]).length
        d=max(.085,min(v.length,ab+bc-.0012))
        dx=(ab*ab-bc*bc+d*d)/(2*d)
        h=sqrt(max(0,ab*ab-dx*dx))
        elbow=n*dx+(pole-n*pole.dot(n)).normalized()*h
        for j,delta in [(a,elbow),(a+1,d*n-elbow)]:
            old=self.q[j]
            v=old@(self.rest[j+1]-self.rest[j])
            self.q[j]=old.slerp(v.rotation_difference(delta)@old,blend)
        self.q[a+2]=self.q[a+2].slerp(wr,blend)
        if a==12:self.q[15]=self.q[14].copy()

    def weapon(self,yaw,pitch,twist=0):
        """指定兵器方向和开刃角。局部 +Z 为刃尖，+X 为刃口。"""
        return rz(yaw)@Quaternion(X,radians(pitch-90))@Quaternion(Z,radians(twist+90))

    def reach(self,x):
        """峰值伸展落在触地前一瞬，保留下劈路线和肘部微弯。"""
        self.reset(160+int(x))
        w=ease(x,9,16)*(1-ease(x,16,22))
        if w>0:
            socket=self.q[15].copy()
            s,e,h=(self.joint(j) for j in (12,13,14))
            n=(h-s).normalized()
            self.hand(1,h.lerp(s+n*.511,w),e-s,self.q[14])
            self.q[15]=socket
        # 命中之后短距离刹住，稍回弹，再接原收势。
        if 16<x<25:
            f=along([(16,0),(17,.19),(18,.38),(19,.29),(21,.22),(23,.09),(25,0)],x)[0]
            for j in (12,13,14,15):self.q[j]=self.q[j].slerp(self.v2[176][1][j],f)

    def charge(self,t):
        """Q 从后腿蹬地前冲，20 帧对正目标，第 24 帧进入收势。"""
        k=round(along([(0,0),(8,5),(15,10),(18,14),(20,16),(22,17),(28,22),(37,31),(45,40)],t)[0])
        self.reach(min(40,max(0,k)))
        a=ease(t,0,13)*(1-ease(t,13,20))
        b=ease(t,14,20)*(1-ease(t,22,36))
        self.world(3,rz(-24*a+4*b))
        self.h+=V((0,-.045*a+.07*b,-.035*a))
        # 后蹬时重心移动，双足用腿部 IK 恢复支撑。
        for j in (17,21):self.plant(j,self.v2[160+k])
        if b:
            hand=self.joint(14)
            target=self.joint(12)+V((-.08,.483,-.125))
            self.hand(1,hand.lerp(target,b),V((1,-.54,-.7)),self.weapon(2,1),b)

    def plant(self,j,original):
        """在髋部移动后回算膝与踝，足底维持原支点。"""
        hips,bones=original
        a,b,c=self.rest[j:j+3]
        goal=hips+bones[1]@(a-self.rest[1])+bones[j]@(b-a)+bones[j+1]@(c-b)
        begin=self.joint(j)
        n=(goal-begin).normalized()
        d=min((goal-begin).length,(b-a).length+(c-b).length-.0001)
        x=((b-a).length_squared-(c-b).length_squared+d*d)/max(.01,2*d)
        pole=bones[j]@(b-a)
        mid=x*n+(pole-n*pole.dot(n)).normalized()*sqrt(max(0,(b-a).length_squared-x*x))
        for k,dir0,desired in [(j,b-a,mid),(j+1,c-b,d*n-mid)]:
            old=self.q[k]
            self.q[k]=(old@dir0).rotation_difference(desired)@old

    def sweep(self,t):
        """E 旋转横扫。后脚抬起换支点，髋部先于胸口转动。"""
        self.reset(0)
        u=ease(t,0,14)*(1-ease(t,36,55))
        swing=along([(0,0),(9,-38),(16,-12),(24,84),(31,235),(39,337),(45,370),(55,360)],t)[0]
        lag=along([(0,0),(10,-23),(18,-44),(25,-30),(35,-17),(42,22),(50,7),(55,0)],t)[0]
        self.h.z-=.104*u
        for j in (17,21):self.plant(j,self.v2[0])
        self.world(1,rz(swing))
        self.world(3,rz(lag))
        self.world(5,rz(-lag*.63))
        ang=swing+lag
        release=ease(t,3,16)*(1-ease(t,40,55))
        pole=rz(ang)@V((.1,-.65,-1))
        thrust=rz(ang)@V((.458,.182,-.09+.12*sin(t*.15)))
        self.hand(1,self.joint(12)+thrust,pole,self.weapon(ang-76,-2+8*sin(.21*t),90),release)
        self.hand(-1,self.joint(8)+rz(ang)@V((-.13,.308,-.23)),rz(ang)@V((-.8,-.4,-.75)),rz(ang)@self.v2[0][1][10],release)

    def rise(self,t):
        """从实际倒地末姿撑起上身，再由单膝站稳，最后恢复原待机。"""
        x=along([(0,68),(4,65),(10,56),(18,43),(26,32),(34,19),(40,7),(46,0)],t)[0]
        self.raw_pose('Death',min(68,max(0,x)))
        u=ease(t,1,13)*(1-ease(t,17,32))
        carried=self.q[15].copy()
        self.world(3,Quaternion(X,radians(16*u)))
        self.q[14]=carried
        self.q[15]=carried
        self.h.z+=.066*u
        self.hand(-1,V((-.32,.88,.123)),V((-.93,-1,.98)),self.q[10],u)
        self.mix(*self.v2[0],ease(t,31,46))

    def spell(self,t,staff):
        """法杖直立聚力，左掌推出。道剑走引诀横挑再向前点出。"""
        self.reset(0)
        a=ease(t,0,16)*(1-ease(t,19,29))
        b=ease(t,19,29)*(1-ease(t,36,56))
        self.world(3,rz(-11*a+16*b))
        self.world(5,rz(8*a-12*b))
        if staff:
            yaw=-13+5*a-4*b
            wr=self.weapon(yaw,77+20*a-45*b,51)
            self.hand(1,V((.443+.055*a,.239+.12*a+.221*b,1.118+.331*a+.104*b)),V((.84,-1,-.6)),wr)
        else:
            wr=self.weapon(-4-31*a,12+101*a-3*b,-8)
            self.hand(1,V((.381+.066*a-.25*b,.304+.09*a+.223*b,1.04+.39*a+.175*b)),V((.9,-.8,-.45)),wr,min(1,a+b))
        self.hand(-1,V((-.18-.153*b,.343+.081*b,1.171+.093*a+.097*b)),V((-.8,-.9,-.61)),self.q[10]@Quaternion(Y,.76),min(1,a+b))

    def heavy(self,t):
        """重器双手共线。右手靠刃，左手握在离主握点 16 厘米的柄段。"""
        k=int(round(along([(0,0),(14,7),(21,12),(26,16),(32,20),(43,26),(61,40)],t)[0]))
        self.reach(min(40,max(k,0)))
        x,y,z,yaw,pitch=along([(0,.11,.385,1.052,-24,24),(12,.27,.264,1.315,-40,70),
                              (20,.24,.286,1.555,-28,103),(23,.211,.44,1.522,-20,79),
                              (26,.157,.828,1.089,-12,4),(29,.072,.715,1.009,-12,-14),
                              (34,.055,.652,.946,-16,-20),(43,.088,.537,.994,-21,-6),
                              (52,.124,.381,1.024,-42,20),(61,.11,.385,1.052,-24,24)],t)
        wr=self.weapon(yaw,pitch)
        goal=V((x,y,z));end=wr@Z
        # 同时约束两只手的可及距离，缩短握距不缩兵器。
        rel=wr@rz(180)
        lp=V((-self.palm.x,self.palm.y,0))
        for _ in range(8):
            for j,offset in [(12,wr@self.palm),(8,end*.16+rel@lp)]:
                a=self.joint(j)
                v=goal-offset-a
                if v.length>.51:goal-=v.normalized()*(v.length-.51)
        self.hand(1,goal-wr@self.palm,V((1,-.65,-.65)),wr)
        self.hand(-1,goal-end*.16-rel@lp,V((-1,-.65,-.75)),rel)

    def sample(self,name,t):
        """按片段生成绑定空间通道。常用动作保留既有实际姿势。"""
        if name=='Reach':self.reach(t)
        elif name=='Q':self.charge(t)
        elif name=='E':self.sweep(t)
        elif name=='Rise':self.rise(t)
        elif name=='Staff':self.spell(t,True)
        elif name=='Charm':self.spell(t,False)
        elif name=='Heavy':self.heavy(t)
        else:self.raw_pose(name,t)
        # 为新鞋的底厚和翻掌支点留余量，不改变空中和站立相位。
        if name=='Death':
            self.h.z+=along([(0,0),(17,0),(21,.009),(24,.012),(28,.012),(33,.003),(35,0),(68,0)],t)[0]
        elif name=='Rise':
            self.h.z+=along([(0,0),(27,0),(31,.012),(34,.017),(36,.024),(38,.019),(41,.009),(44,0),(46,0)],t)[0]
        loc=self.ori[1].inverted()@(self.h-self.rest[1])
        out=[]
        for j,q in enumerate(self.q):
            ori=self.ori[j]
            out.append(tuple(ori.inverted()@self.q[max(0,self.parent[j])].inverted()@q@ori))
        return out,tuple(loc)


# 区间的长度按50Hz间隔计算，末端另留回环姿势。
TAKES=[('Reach','普攻 · 展臂',40,16),('Run','移动 · 走跑共用',20,None),
       ('Stop','急停',30,None),('Hit','受击',20,None),('Death','倒地',68,None),
       ('Rise','复活',46,None),('Q','Q · 前压斩',45,20),('E','E · 旋身横扫',55,24),
       ('Staff','法杖 · 聚焰',56,29),('Charm','道剑 · 引诀',56,29),('Heavy','双手 · 重斩',61,26)]


def write_curve(bag,group,path,axis,values):
    """在实际帧点保存线性曲线，避免高速段过冲。"""
    channel=bag.fcurves.new(data_path=path,index=axis,group_name=group)
    points=channel.keyframe_points
    points.add(len(values))
    coords=np.column_stack([np.arange(len(values))+1,values]).astype('f4')
    points.foreach_set('co',coords.ravel())
    for v in points:v.interpolation='LINEAR'
    channel.update()


def compose(sc,rig,body):
    """原 NLA 后追加独立动作条，保留原两条动作和衣装修形。"""
    solver=Motion(sc,rig)
    tracks=[dict(code='Idle',name='站立待机',start=1,duration=160,impact=None),
            dict(code='Original',name='普攻 · v02',start=161,duration=40,impact=16)]
    current=202
    nl=rig.animation_data.nla_tracks.new()
    nl.name='演武 · 装备与动作复核'
    for code,label,count,impact in TAKES:
        frames=[solver.sample(code,j)for j in range(count+1)]
        q=np.asarray([f[0] for f in frames],float)
        loc=np.asarray([f[1] for f in frames],float)
        for j in range(1,len(q)):
            q[j,(q[j]*q[j-1]).sum(axis=1)<0]*=-1
        clip=bpy.data.actions.new(label)
        clip.use_fake_user=True
        slot=clip.slots.new(id_type=rig.id_type,name=rig.name)
        bag=clip.layers.new('Pose').strips.new(type='KEYFRAME').channelbags.new(slot)
        for j,name in enumerate(solver.names):
            b=rig.pose.bones[name]
            if j:
                for axis in range(4):
                    write_curve(bag,name,b.path_from_id('rotation_quaternion'),axis,q[:,j,axis])
            if j==1:
                for axis in range(3):
                    write_curve(bag,name,b.path_from_id('location'),axis,loc[:,axis])
        strip=nl.strips.new(label,current,clip)
        strip.action_slot=slot
        strip.extrapolation='NOTHING'
        sc.timeline_markers.new(label,frame=current)
        if impact:sc.timeline_markers.new('接触 · '+code,frame=current+impact)
        tracks.append(dict(code=code,name=label,start=current,duration=count,impact=impact))
        current+=count+1
    sc.frame_end=current-1
    sc['clips']=json.dumps(tracks,ensure_ascii=False)
    settles(sc,body)
    sc.frame_set(1)
    print('CLIPS',sc['clips'],flush=True)


def floor_group():
    """在蒙皮后把拖地软摆向后铺开，离地 25 mm 以上不动。"""
    tree=bpy.data.node_groups.new('衣摆 · 贴地回折','GeometryNodeTree')
    for side in ['INPUT','OUTPUT']:
        tree.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    def node(key,x,y):
        """整理可编辑节点的视图坐标。"""
        ob=tree.nodes.new(key)
        ob.location=(x,y)
        return ob
    source=node('NodeGroupInput',-990,360)
    target=node('NodeGroupOutput',560,360)
    position=node('GeometryNodeInputPosition',-1020,-30)
    split=node('ShaderNodeSeparateXYZ',-825,-30)
    tree.links.new(position.outputs[0],split.inputs[0])
    z=split.outputs[2]
    def op(tag,a,b,x,y):
        """建立两元算术节点，按需使用插口或常量。"""
        n=node('ShaderNodeMath',x,y)
        n.operation=tag
        for i,v in enumerate((a,b)):
            if isinstance(v,float):n.inputs[i].default_value=v
            else:tree.links.new(v,n.inputs[i])
        return n.outputs[0]
    low=op('SUBTRACT',.025,z,-650,0)
    penetration=op('MAXIMUM',low,0.,-478,0)
    shift=op('MULTIPLY',penetration,-.58,-295,60)
    raised=op('MULTIPLY',penetration,.972,-295,-130)
    corrected=op('MAXIMUM',raised,op('SUBTRACT',.003,z,-295,-335),-100,-130)
    delta=node('ShaderNodeCombineXYZ',90,40)
    tree.links.new(shift,delta.inputs[1]);tree.links.new(corrected,delta.inputs[2])
    out=node('GeometryNodeSetPosition',305,360)
    tree.links.new(source.outputs[0],out.inputs['Geometry'])
    tree.links.new(delta.outputs[0],out.inputs['Offset'])
    tree.links.new(out.outputs[0],target.inputs[0])
    return tree


def settles(sc,body):
    """补全肩甲滑动与披风伏地修正，控制双手握形。"""
    contact=floor_group()
    left=body.shape_key_add(name='副手 · 握柄',from_mix=False)
    for v in body.data.vertices:
        x,y,z=v.co
        if x>-.731:continue
        u=ease(-x,.739,.849)
        ang=-2.36*ease(y,-.009,.049)*ease(-x,.76,.836)
        dx=(x+.7959)*.78
        dy=(y-.012)*.88
        ex,ey=dx*cos(ang)-dy*sin(ang),dx*sin(ang)+dy*cos(ang)
        mag=max(.0001,math.hypot(ex,ey))
        scale=max(.022,mag)/mag
        left.data[v.index].co=Vector(v.co).lerp(V((-.7959+ex*scale,.012+ey*scale,1.3863+(z-1.3863)*.78)),u)
    left.driver_add('value').driver.expression='1 if frame>=648 else 0'
    for o in list(sc.objects):
        if 'look_id' not in o:continue
        if any(k in o.name for k in ('垂襟','开衩','前裾','披风','腰封与挂件','腰结与扣饰','衣袖','护膝','采药囊')):
            md=o.modifiers.new('贴地回折','NODES')
            md.node_group=contact
        if not o.data.shape_keys:continue
        shape=o.data.shape_keys.key_blocks
        if '抬臂 · 让肩' in shape:
            chan=shape['抬臂 · 让肩']
            for start,count,mid in [(202,40,12),(432,45,16),(478,55,21),(534,56,17),(591,56,17),(648,61,19)]:
                for f,v in [(0,0),(mid,1),(min(count,mid+10),0),(count,0)]:
                    chan.value=v
                    chan.keyframe_insert('value',frame=start+f)
        if '披风' in o.name:
            # 后摆伏落，再随躯干恢复。
            sk=o.shape_key_add(name='伏地',from_mix=False)
            for v in sk.data:
                v.co.y+=.154*ease(1.33-v.co.z,0,.99)
            for f,v in [(1,0),(339,0),(361,.55),(375,1),(389,1),(402,.61),(420,0),(709,0)]:
                sk.value=v
                sk.keyframe_insert('value',frame=f)
            for n,ph in enumerate((0,1.5,3)):
                curve=shape[n+1]
                for f,v in [(202,0),(213,.28),(219,.68),(226,.33),(242,0),(243,.46),(253,.73),(263,.46),(289,0),(431,0),(452,.67),(477,0),(490,.18),(505,.79),(512,.52),(533,0),(648,0),(674,.81),(695,.27),(709,0)]:
                    curve.value=v*(sin(ph+f*.08) if n==0 else .82 if n==1 else .31)
                    curve.keyframe_insert('value',frame=f)
