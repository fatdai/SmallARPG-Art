"""玄门引诀。25 骨关节、局部手形和手中器物共用原 50 Hz 时间线。"""
from math import sin,cos,pi,radians
from mathutils import Vector,Quaternion,Matrix
from actions import X,Y,Z,along,ease,rz

V=Vector


def seal_shape(body):
    """在无独立指骨的左手上作剑指。顺原指弯曲中心展开食、中指，余指收向掌心。"""
    key=body.shape_key_add(name='左手 · 剑指诀',from_mix=False)
    for i,v in enumerate(body.data.vertices):
        x,y,z=-v.co.x*1000,v.co.y*1000,v.co.z*1000-1386.3
        if x<754:continue
        if x<811 and z>38 and y>17:
            a=ease(y,17,48)*ease(x,754,793)*ease(z,38,47)
            q=-1.22*a
            x-=a*6
            y,z=24+(y-24)*cos(q)-(z-54)*sin(q)+19*a,54+(y-24)*sin(q)+(z-54)*cos(q)-14*a
        elif x>=815:
            t=ease(x,815,837)
            if z> -3.5:
                length=((x-797)**2+y*y)**.5
                q=-t*(.171*ease(length,24,41)+.61*ease(length,28,96))
                x,y=797+(x-797)*cos(q)-y*sin(q),(x-797)*sin(q)+y*cos(q)
                # 指尖依原拓扑稍作对齐，保留两根指骨的宽度。
                near=ease(length,28,80)*t
                is_index=z>20
                x+=near*(6 if is_index else -7)
                z+=near*(-9 if is_index else 3)
                y-=near*(6 if is_index else 3)
            else:
                length=((x-815)**2+y*y)**.5
                q=t*ease(length,8,53)*1.22
                x,y=815+(x-815)*cos(q)-y*sin(q),(x-815)*sin(q)+y*cos(q)
                y-=t*ease(length,18,56)*15
                z+=t*ease(length,10,45)*(8 if z<-30 else 0)
        key.data[i].co=(-x/1000,y/1000,1.3863+z/1000)
    # 低面手指只在折叠部位做一次相邻点切向松弛，腕部接缝保持原位。
    links={}
    for e in body.data.edges:
        a,b=e.vertices[:]
        for u,v in [(a,b),(b,a)]:
            if body.data.vertices[u].co.x<-.778:links.setdefault(u,[]).append(v)
    coords={k:key.data[k].co.copy() for k in links}
    for k,neighbors in links.items():
        center=sum((coords.get(j,key.data[j].co) for j in neighbors),V((0,0,0)))/len(neighbors)
        key.data[k].co=coords[k].lerp(center,.16 if coords[k].z>1.382 else .29)
    # 先收指，再挥出，另一段双手重斩继续使用自己的副手握形。
    data=body.data.shape_keys
    ramp='max(0,min(1,(frame-594)/12,(642-frame)/16))'
    key.driver_add('value').driver.expression=f'({ramp})**2*(3-2*({ramp}))'
    # NLA 上已有的握姿片段只覆盖至 201 帧。另开 57 帧的局部手形片段。
    for shape,value in zip(list(data.key_blocks)[1:3],(.10452846,.0054781)):
        for frame in (591,647):
            shape.value=value
            shape.keyframe_insert('value',frame=frame)
    ad=data.animation_data
    act=ad.action
    slot=ad.action_slot
    ad.action=None
    act.name='送诀 · 并指与握器'
    track=ad.nla_tracks.new()
    track.name=act.name
    strip=track.strips.new(act.name,591,act)
    strip.action_slot=slot
    strip.extrapolation='NOTHING'
    return key


# 右掌持器的位置、偏航、倾角和翻腕，左掌结印后划过胸前向前点出。
# 帧号是动作内索引，在母版中加 591。方向为人物 +Y 正前，+X 握器侧。
RIGHT=[
 (0,.456,.039,.927,-19,-16,0),
 (5,.473,.122,.973,-20,6,-2),
 (11,.464,.243,1.083,-24,41,-15),
 (16,.38,.367,1.187,-12,70,-23),
 (20,.346,.391,1.244,-3,87,-29),
 (23,.406,.329,1.253,-11,92,-23),
 (26,.519,.192,1.212,-18,82,-19),
 (29,.581,.018,1.161,-29,72,-8),
 (32,.593,-.041,1.112,-42,67,-4),
 (36,.564,-.067,1.077,-45,59,-5),
 (42,.518,-.006,1.054,-45,49,-14),
 (49,.499,.132,.991,-15,11,-7),
 (56,.456,.039,.927,-19,-16,0)]
LEFT=[
 (0,-.282,.083,.858),
 (5,-.343,.169,.91),
 (10,-.286,.319,1.051),
 (15,-.107,.35,1.231),
 (19,-.069,.353,1.293),
 (22,-.083,.345,1.302),
 (24,-.099,.399,1.287),
 (26,-.133,.581,1.279),
 (29,-.166,.862,1.246),
 (31,-.17,.872,1.229),
 (35,-.174,.829,1.225),
 (40,-.162,.597,1.19),
 (45,-.183,.436,1.133),
 (51,-.273,.23,.952),
 (56,-.282,.084,.858)]
# 髋移、髋高、髋角、胸角、俯仰、左脚前移、左脚抬起、后跟抬起。
STANCE=[
 (0,.009,-.009,.864,-8,-12,4,0,0,0),
 (6,.029,-.036,.837,-4,2,5,0,0,0),
 (12,.066,-.070,.802,6,14,5,.016,.023,0),
 (17,.076,-.058,.799,10,24,2,.079,.053,0),
 (21,.054,-.012,.782,4,17,1,.145,.021,0),
 (24,.024,.044,.768,-6,1,2,.18,0,0),
 (26,-.011,.092,.751,-17,-22,7,.18,0,3),
 (29,-.057,.149,.733,-26,-44,13,.18,0,13),
 (32,-.065,.153,.727,-26,-46,15,.18,0,16),
 (36,-.061,.14,.732,-25,-43,14,.18,0,12),
 (41,-.042,.099,.763,-21,-36,11,.18,0,4),
 (45,-.016,.044,.799,-15,-24,8,.151,.018,0),
 (48,.008,.005,.817,-10,-16,6,.094,.045,0),
 (53,.015,-.014,.852,-6,-9,4,.009,.009,0),
 (56,.009,-.009,.864,-8,-12,4,0,0,0)]


def leg(m,j,ankle,knee_dir):
    """从目标踝位反推膝，保留大腿、小腿长度和自然膝弯方向。"""
    a,b,c=m.rest[j:j+3]
    o=m.joint(j)
    delta=ankle-o
    n=delta.normalized()
    d=min(delta.length,(b-a).length+(c-b).length-.0003)
    x=((b-a).length_squared-(c-b).length_squared+d*d)/(2*d)
    mid=n*x+(knee_dir-n*n.dot(knee_dir)).normalized()*max(0,(b-a).length_squared-x*x)**.5
    for k,vec,new in [(j,b-a,mid),(j+1,c-b,d*n-mid)]:
        old=m.q[k]
        m.q[k]=(old@vec).rotation_difference(new)@old


def sign_rotation(t):
    """剑指先竖到颌下，再翻掌前送。掌心略侧，手腕与肘的折角分担在前臂。"""
    a,b,c=along([(0,17,5,-.46),(8,31,9,-.3),(15,65,-2,-.45),(20,76,-5,-.4),
                 (24,68,-7,-.36),(27,34,1,-.25),(29,3,6,-.1),(32,1,6,-.08),
                 (36,5,4,-.09),(44,39,3,-.27),(53,9,1,-.2),(56,0,1,-.3)],t)
    u=radians(a);r=radians(b)
    x=V((-sin(r)*cos(u),-cos(r)*cos(u),-sin(u)))
    y=V((.92,c,-.46))
    y=(y-x*x.dot(y)).normalized()
    return Matrix([x,y,x.cross(y)]).transposed().to_quaternion()


def cast(m,t):
    """后腿承重、收诀、前脚落地、转腰送诀、器物反摆、回中。"""
    m.reset(0)
    f=ease(t,0,7)*(1-ease(t,48,56))
    ankle0=m.joint(19);ankle1=m.joint(23)
    x,y,z,hip,chest,lean,step,up,heel=along(STANCE,t)
    m.h=m.h.lerp(V((x,y,z)),f)
    m.world(1,rz((hip+8)*f))
    upper=rz((chest+12-(hip+8))*f)
    bend=Quaternion(X,radians(-(lean-4)*f))
    m.world(2,upper@bend)
    m.world(5,rz(-(chest+12)*f*.86)@Quaternion(X,radians((lean-4)*f*.45)))
    # 起脚和后脚蹬地，鞋跟绕脚趾滚动。
    for j in (17,21):
        for n in range(j,j+4):m.q[n]=m.v2[0][1][n].copy()
    leg(m,17,ankle0+V((-.28*step,step,max(0,up)))*f,V((-.23,1,0)))
    angle=max(0,heel)*f
    rot=Quaternion(X,radians(-angle))
    pivot=m.q[23]@V((0,.195,-.134))
    leg(m,21,ankle1+pivot-rot@pivot,V((.49,1,0)))
    m.q[23]=rot@m.q[23]
    # 右手把法器托到视线外侧，释放时和左手分向展开。
    x,y,z,yaw,pitch,twist=along(RIGHT,t)
    grip=m.weapon(yaw,pitch,twist)
    m.hand(1,V((x,y,z)),V((.75,-1.64,-.89)),grip)
    fore=(m.joint(14)-m.joint(13)).normalized()
    up=grip@Z
    lateral=up-fore.dot(up)*fore
    shaft=(lateral.normalized()+.225*fore).normalized()
    palm=(fore-fore.dot(shaft)*shaft).normalized()
    pivot=Matrix([palm,shaft.cross(palm),shaft]).transposed().to_quaternion()
    # 保持握点与右手的实测相对旋转，弯肘时器柄不穿过前臂。
    m.q[15]=pivot
    m.q[14]=pivot@m.v2[0][1][15].inverted()@m.v2[0][1][14]
    left=V(along(LEFT,t))
    v=ease(t,0,12)*(1-ease(t,42,56))
    m.hand(-1,left,V((-.76,-.43,-1)),sign_rotation(t),v)
