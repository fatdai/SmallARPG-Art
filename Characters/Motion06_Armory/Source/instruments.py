"""九件道门法器。沿用第 19 至 27 握点编号，原点固定在掌心，器物沿 +Z。"""
from math import pi,tau,sin,cos,exp
import json
from mathutils import Vector as V, Matrix
import bpy
import bmesh
import tailor
from arms import cylinder, collar
from craft import line, disk, gem, leaf, drop, emboss

NAMES=['桃木敕令','青囊药葫芦','青竹拂尘','灵鹤羽扇','玄玉如意','玄龟八卦镜','紫霄雷铃','太乙七星灯','太虚阴阳仪']
TYPES=['令牌','药葫芦','拂尘','羽扇','如意','八卦镜','法铃','莲灯','阴阳仪']
# 武器局部朝向由掌心轴与器物正面共同确定。对称器物不需要额外旋转。
ROLL=[-55,0,-44,-35,-52,-55,-45,0,-36]

def point(x,z,y=0):
    """按正视设计图以毫米定位。"""
    return V((x*.001,y*.001,z*.001))


def path(p,coords,r,col,n=6):
    """描出有厚度的锻线和绦绳。"""
    line(p,[point(*q)for q in coords],r*.001,col,n)


def knob(p,x,z,depth,r,col,stretch=1):
    """圆珠或点铆。"""
    p.stud(point(x,z,depth),(.001*r,.001*r,.001*r*stretch),col,12)


def scroll(p,x,z,y,r,phase,col,s=1):
    """卷云由盘心向外生长。"""
    path(p,[(x+s*r*(.14+.86*t)*cos(phase+tau*t),z+r*(.14+.86*t)*sin(phase+tau*t),y)
            for t in [i/18 for i in range(19)]],2.1,col)


def handle(p,body,edge,wrap,top=.135,bottom=-.112):
    """握持段截面受掌心约束，饰件避开拇指与食指。"""
    cylinder(p,[(bottom,.009),(bottom+.014,.018),(-.065,.0158),(-.042,.0146),
                (.045,.0146),(.065,.016),(top-.018,.017),(top,.021)],body,16)
    for z in (bottom+.018,-.063,.064,top-.019,top-.004):
        collar(p,z,.021 if z<.09 else .024,.009,edge)
    for s in [-1,1]:
        line(p,[(.015*cos(6*tau*t+s*.46),.015*sin(6*tau*t+s*.46),-.058+t*.117)
                for t in [i/80 for i in range(81)]],.0015,wrap,4)


def fringe(p,x,z,y,length,color,tip='gold',width=1.0):
    """一束有束腰的长缨，保留分叉丝线。"""
    knob(p,x,z,y,6*width,tip)
    knob(p,x,z-10*width,y,8*width,color,1.1)
    p.cord([point(x+8*width*cos(t),z-15*width,y+8*width*sin(t))for t in [j*tau/12 for j in range(12)]],.002,tip,5,True)
    start=len(p.v)
    for i in range(8):
        a=tau*i/8
        pts=[]
        for j in range(6):
            t=j/5
            w=width*(5+t*10)
            pts.append(point(x+w*cos(a)+.14*length*t*t,z-15*width-length*t+4*sin(a)*t,y+w*sin(a)))
        line(p,pts,lambda t:.001*width*(2.6-.8*t),color if i%3 else 'ruby' if color=='sealred' else color,5)
    p.springs.append((start,len(p.v),'silk',x,z-15*width,y))


def decree(p):
    """桃木令用宽窄阶肩和朱砂篆槽，北斗七个铆点贯通正背。"""
    handle(p,'walnut','bronze','umberred',.113)
    outline=[(-47,109),(-52,128),(-51,272),(-45,295),(-20,313),(0,329),(20,313),(45,295),(51,272),(52,128),(47,109)]
    emboss(p,[point(*u) for u in outline],'bark','walnut',.017)
    for s in (-1,1):
        path(p,[(x*.84,212+(z-212)*.88,s*16.7) for x,z in outline+[outline[0]]],2.4,'ambergold')
        for j in [-1,1]:
            path(p,[(j*40,141,s*17),(j*31,141,s*17),(j*31,155,s*17),(j*39,155,s*17)],1.7,'lining')
        for pts in [[(-26,248),(-6,259),(18,247),(29,251)],[(1,265),(1,226),(15,226),(15,235),(-23,235),(-23,219),(19,219)],
                    [(-19,205),(0,210),(24,202)],[(0,224),(0,166),(17,176)], [(-9,192),(-21,174),(-13,181)],[(12,191),(24,177)]]:
            path(p,[(x,z,17*s)for x,z in pts],3.0,'sealred',5)
        gem(p,point(0,280,16*s),.017,.017,'sealred','bronze',8,.006)
    for k in range(7):
        knob(p,(k-3)*10,129+abs(k-3)*2.4,16.5,3,'gold')
    path(p,[(0,-94),(15,-108),(32,-104),(43,-123)],2.7,'sealred')
    fringe(p,43,-123,0,71,'sealred','bronze',.8)


def flask(p):
    """双腹药葫芦设在托柄上，缠带、叶穗与塞头形成采药器轮廓。"""
    handle(p,'umber','ambergold','tea',.106)
    profile=[(96,23),(103,46),(117,68),(143,80),(174,82),(197,77),(222,62),(241,37),(253,30),
             (264,34),(277,51),(296,57),(317,51),(334,36),(343,19),(361,18)]
    cylinder(p,[(z*.001,r*.001)for z,r in profile],lambda j,i:'bronze' if j<2 else 'jade' if j<7 else 'tea' if j<9 else 'sage',26)
    for z,r in [(109,57),(249,37),(258,38),(349,23),(358,24)]:
        collar(p,z*.001,r*.001,.009,'gold' if z!=258 else 'sealred')
    cylinder(p,[(.353,.014),(.378,.021),(.391,.012)],'walnut',10)
    for s in (-1,1):
        for j in range(4):
            a=(j+.5)*tau/8
            line(p,[point(r*cos(a),z,r*sin(a)*s)for z,r in profile[1:9]],.0016,'ambergold',4)
        disk(p,point(0,172,s*81),.033,.035,.004,'bronze')
        for k in [-1,1]:
            leaf(p,point(0,152,s*86),point(21*k,181,s*85),.009,'leaf','medal',bend=k*.006)
        leaf(p,point(0,156,s*86),point(0,198,s*86),.008,'leaf','medal')
    for j in range(4):
        leaf(p,point(16,350,6),point(57+14*j,288+22*j,31),.012,'leaf' if j%2 else 'tea','medal',bend=-.017)
    path(p,[(0,252,34),(-41,254,15),(-88,242,9),(-94,204,4)],3,'sealred')
    fringe(p,-94,204,4,92,'sealred')


def whisk(p):
    """青竹节柄。外甩的马尾丝束分层收尖，根部有扎线。"""
    handle(p,'fir','bronze','tea',.113)
    cylinder(p,[(.104,.016),(.316,.013),(.344,.024),(.37,.027)],'jade',14)
    for z in [.151,.201,.251,.301]:
        collar(p,z,.0175,.011,'tea')
        collar(p,z+.006,.017,.0025,'medal')
    for z in [.344,.367]:collar(p,z,.03,.009,'gold')
    start=len(p.v)
    for i in range(23):
        a=i*2.399963
        r=(i/23)**.5
        pts=[]
        for j in range(15):
            u=j/14
            x=16*r*cos(a)+116*sin(u*1.75)**2+32*r*cos(a)*sin(2.2*u)+14*u
            z=367+122*sin(3.61*u)-140*u*u+u*(34*r*sin(a)-13*cos(a))
            y=18*r*sin(a)*(1+1.65*sin(pi*u))+.17*u*x
            pts.append(point(x,z,y))
        line(p,pts,lambda u:.0082*(1-u**2.7)+.0006,'snow' if i%4 else 'bone',6)
    p.springs.append((start,len(p.v),'whisk',0,367,0))
    for j in range(3):
        leaf(p,point(-5,320,-6),point(-78+16*j,326-27*j,13),.01,'sage','tea',bend=-.015)
    path(p,[(-11,345),(-45,332),(-61,296)],2.6,'bronze')
    fringe(p,-61,296,0,94,'deepgreen','bronze',.78)


def fan(p):
    """十一片鹤翎，分色墨梢、羽轴、外圈鎏金扇骨与结绳。"""
    handle(p,'deepgreen','medal','chalk',.115)
    for i in range(-5,6):
        t=i*.208
        r=302-12*abs(i)
        a=point(0,87,-9+abs(i)*2)
        b=point(r*sin(t),92+r*cos(t),-20+abs(i)*8)
        axis=(b-a).normalized();side=axis.cross(V((0,1,0))).normalized()
        rings=[]
        for u in [0,.12,.25,.49,.69,.78,.86,.94,.995]:
            c=a.lerp(b,u)+side*(.006*sin(pi*u)*i/5)+V((0,.009*sin(pi*u),0))
            w=.0375*(.12+.88*sin(u*pi)**.63)
            rings.append([c+side*(w*x)+V((0,y*w,0)) for x,y in [(-1,0),(-.84,.1),(-.09,.185),(0,.26),(.09,.185),(.84,.1),(1,0),(0,-.14)]])
        p.loft(rings,lambda j,k:'deepgreen' if j>=5 else 'medal' if k in (2,3) else 'cloud' if i%2 else 'snow',caps=True)
        line(p,[q[3]for q in rings],lambda u:.002*(1.02-u**3),'gold' if not i%2 else 'bone',4)
        if i%2==0:
            for sideIndex in (0,6):
                for j in (2,3,4):
                    line(p,[rings[j][3],rings[j+1][sideIndex]],.0009,'medal',4)
    for s in (-1,1):
        for i in range(4):
            a=(i+2)*.252*s
            leaf(p,point(0,109,21),point(152*sin(a),101+132*cos(a),31),.022,'deepgreen','medal',bend=.009*s)
        path(p,[(0,96,22),(47*s,121,26),(121*s,179,29),(198*s,219,28)],4,'medal')
    disk(p,point(0,129,34),.036,.036,.007,'bronze')
    gem(p,point(0,129,34),.028,.028,'sealred','gold',12,.019)
    disk(p,point(0,-112),.018,.02,.004,'gold')
    fringe(p,0,-134,0,83,'sealred','gold',.9)


def scepter(p):
    """玄玉如意，两弯柄身与三瓣云头。"""
    handle(p,'agate','medal','jade',.13)
    spine=[(0,102),(-10,148),(-31,207),(-27,257),(12,295),(43,316),(47,353)]
    path(p,spine,21,'jade',14)
    for s in [-1,1]:
        path(p,[(x,z,21*s)for x,z in spine],3.4,'gold')
    for x,z in spine[2:4]:gem(p,point(x,z,19),.019,.024,'whitejade','gold',8,.011)
    contour=[(-58,8),(-93,22),(-100,52),(-83,76),(-58,80),(-40,103),(0,115),(38,105),(51,80),(83,73),(101,46),(94,19),(70,8),(39,13),(0,-18),(-39,12)]
    shape=[point(x+38,z+303)for x,z in contour]
    emboss(p,shape,'jade','ambergold',.026)
    for sign in [-1,1]:
        line(p,[point(38+x*.93,354+(z-51)*.92,sign*24)for x,z in contour+[contour[0]]],.0032,'medal')
        for side in (-1,1):
            scroll(p,38+side*56,348,sign*26,22,-.9,'whitejade',side)
        gem(p,point(38,359,26*sign),.034,.047,'whitejade','gold',10,.014)
    disk(p,point(0,-114),.022,.023,.006,'jade')
    fringe(p,0,-138,0,64,'jade','medal',.72)


def mirror(p):
    """玄龟法镜，八方各三爻，镜背做六角甲片和龟钮。"""
    handle(p,'fir','bronze','jade',.137)
    z=270
    rings=[]
    for r,y in [(19,-33),(102,-22),(131,-15),(139,-9),(139,8),(132,16),(85,15),(79,22),(22,30)]:
        rings.append([point(r*cos(t),z+r*sin(t),y) for t in [j*tau/48 for j in range(48)]])
    p.loft(rings,lambda j,k:['basalt','bronze','trim','agate','gold','fir','medal','silver'][j],reverse=True,caps=True)
    for r,y,w,mat in [(131,16,4,'gold'),(85,16,3,'bronze'),(79,22,3,'gold'),(134,-16,3,'ambergold')]:
        disk(p,point(0,z,y),r*.001,r*.001,w*.001,mat,48)
    for i,pattern in enumerate([7,3,5,1,0,4,2,6]):
        t=i*pi/4
        for layer in range(3):
            r=95+layer*12
            spans=[(-21,-5),(5,21)] if not pattern&(1<<layer) else [(-21,21)]
            for a,b in spans:
                path(p,[(r*sin(t)+u*cos(t),z+r*cos(t)-u*sin(t),17) for u in [a,b]],3.7,'medal',6)
        theta=t+pi/8
        knob(p,111*sin(theta),z+111*cos(theta),18,5,'gold')
        knob(p,139*sin(t),z+139*cos(t),0,9,'bronze')
        path(p,[(37*sin(t),z+37*cos(t),-34),(111*sin(theta),z+111*cos(theta),-23)],3,'ambergold')
    gem(p,point(0,z,-28),.061,.067,'agate','ambergold',6,.042)
    knob(p,0,z,-62,23,'bronze')
    for side in (-1,1):
        leaf(p,point(side*3,103),point(side*95,165),.02,'ambergold','trim',bend=-side*.02)
    collar(p,-.081,.025,.017,'ambergold')


def bell(p):
    """雷铃。雷纹中空钟腹下垂，锤舌悬在唇内，柄端分成三道雷尖。"""
    handle(p,'purple','silver','indigo',.11,-.104)
    # 内、外壁连成一圈。反握时钟口仍与握柄同轴。
    rows=[]
    for z,r in [(-78,13),(-91,34),(-105,55),(-125,67),(-156,71),(-214,85),(-245,103),
                (-252,111),(-262,111),(-266,102),(-251,96),(-228,81),(-169,63),(-119,49),(-103,7)]:
        rows.append([point(r*cos(t),z+min(1,r/92)**4*5*cos(8*t),r*sin(t)) for t in [j*tau/48 for j in range(48)]])
    p.loft(rows,lambda j,k:['trim','gold','bronze','ambergold','night','indigo','trim','gold','silver','shadowgold','bronze','shadowgold','bronze','dark'][j],
           reverse=True,caps=True)
    cylinder(p,[(-.274,.007),(-.104,.007)],'dark')
    knob(p,0,-277,0,19,'gold',1.25)
    for j in range(8):
        t=tau*j/8
        path(p,[(r*cos(t+v),z,r*sin(t+v))for r,z,v in [(73,-153,0),(82,-190,.24),(82,-184,-.08),(101,-241,.15)]],3.9,
             'crystal' if j%2 else 'silver',5)
        knob(p,68*cos(t),-132,68*sin(t),6,'gold')
    for side in [-1,1]:
        path(p,[(side*x,z)for x,z in [(0,95),(33,115),(45,138),(37,167),(18,187)]],7,'silver',8)
        drop(p,point(18*side,187),point(5*side,209),.008,'medal')
    gem(p,point(0,155),.024,.063,'crystal','gold',5,.023)


def lamp(p):
    """七星灯。六柱围焰，斗拱、翘檐和七枚星钉分辨正背。"""
    handle(p,'rust','gold','saffron',.17)
    cylinder(p,[(.115,.022),(.154,.056),(.168,.092),(.184,.105),(.191,.098),(.203,.071),(.214,.068)],
             lambda j,k:['bronze','gold','cinder','medal','trim','gold'][j],12)
    for i in range(12):
        t=tau*i/12
        leaf(p,point(24*sin(t),134,24*cos(t)),point(131*sin(t),217,131*cos(t)),.031,
             'gold' if i%2 else 'ruby','medal',(sin(t),0,cos(t)),.007)
    for i in range(6):
        t=tau*i/6+pi/6
        x,y=92*sin(t),92*cos(t)
        path(p,[(x,183,y),(x*.93,251,y*.93),(x,367,y)],5,'gold')
        for h in (214,339):
            knob(p,x,h,y,8,'bronze')
    for i in range(7):
        t=tau*i/7
        knob(p,76*sin(t),202,76*cos(t),8,'ember')
    # 以三片错向火舌围成发光芯。
    start=len(p.v)
    for side in (-1,1):
        leaf(p,point(0,211),point(36*side,300,12*side),.026,'ember','ruby',bend=-side*.024)
    leaf(p,point(0,211),point(-11,340),.036,'ember','gold',bend=.03)
    p.springs.append((start,len(p.v),'flame',0,211,0))
    roof=[]
    for z,r in [(351,92),(358,128),(367,139),(374,124),(401,54),(432,16)]:
        roof.append([point(r*sin(t),z+17*(r/139)**3*cos(6*t),r*cos(t)) for t in [j*tau/36+pi/6 for j in range(36)]])
    p.loft(roof,lambda j,k:['ambergold','gold','trim','cinder','rust'][j],caps=True)
    for j in range(6):
        t=j*tau/6
        path(p,[(r*cos(t),z,r*sin(t))for z,r in [(426,24),(403,62),(387,104),(386,137),(402,153)]],4.8,'medal')
        if j in (0,3):fringe(p,139*cos(t),377,0,71,'sealred','gold',.65)
    knob(p,0,437,0,18,'medal',1.28)
    drop(p,point(0,451),point(0,486),.008,'gold')


def cosmic(p):
    """太虚阴阳仪。两道开口金环，黑白双鱼和偏轴星轨均有厚度。"""
    handle(p,'deepgreen','gold','medal',.151)
    z=326
    for s in (-1,1):
        leaf(p,point(0,116),point(155*s,243),.028,'bluejade' if s<0 else 'cloud','medal',bend=-s*.029)
        scroll(p,s*65,157,14,24,.61,'gold',s)
        line(p,[point(183*sin(t)*s,z+s*183*cos(t)) for t in [-.48+j*2.89/48 for j in range(49)]],
             lambda t:.003+.012*sin(pi*t)**.63,'gold',9)
        arc=[]
        for j in range(41):
            u=j/40;t=pi*.22+u*pi*1.17
            w=sin(pi*u)**.72
            arc.append([point((129+q*w)*sin(t)*s,z+(129+q*w)*cos(t)*s,dep*w)
                        for q,dep in [(-26,2),(-22,11),(-3,18),(19,14),(25,0),(11,-16),(-19,-9)]])
        p.loft(arc,lambda j,i:'medal' if i in (0,3) else 'cloud' if s>0 else 'jade',caps=True)
        # 互抱的两枚阴阳鱼，由不同半径的截面自然收尖。
        start=len(p.v)
        fish=[]
        for j in range(33):
            u=j/32;t=-.27+u*3.42
            r=43+29*u
            w=.3+49*(sin(pi*u)**.45)*((1-u)**.53)*1.42
            cx=s*r*sin(t);cz=z+s*r*cos(t)
            fish.append([point(cx+w*sin(t)*cos(a),cz+w*cos(t)*cos(a),.49*w*sin(a))for a in [tau*q/14 for q in range(14)]])
        p.loft(fish,'nacre' if s>0 else 'deepgreen',caps=True)
        for front in (-1,1):
            knob(p,s*31,z+s*42,23*front,10,'deepgreen' if s>0 else 'nacre')
        p.springs.append((start,len(p.v),'fish',0,z,0))
        for j in range(3):
            t=.19+j*.37
            knob(p,s*171*sin(t),z+s*171*cos(t),0,6,'gold')
    orbit=[point(196*cos(t),z+75*cos(t)+62*sin(t),113*sin(t))for t in [tau*i/56 for i in range(56)]]
    p.cord(orbit,.0046,'gold',6,True)
    for j in (0,17,28,45):
        p.stud(orbit[j],(.012,)*3,'medal')
    gem(p,point(0,154,17),.028,.036,'bluejade','gold',8,.019)
    disk(p,point(0,-121),.019,.017,.005,'medal')
    fringe(p,0,-133,0,54,'deepgreen','gold',.66)


MAKERS=[decree,flask,whisk,fan,scepter,mirror,bell,lamp,cosmic]


def make_mesh(mats,idx,equipped=False):
    """器身正面为 +Y，装配时只绕握持轴旋转，保留原点、长度与手掌间隙。"""
    title=NAMES[idx]
    p=tailor.Part((None,None,mats),title,'Grip')
    p.springs=[]
    MAKERS[idx](p)
    if idx==6:
        # 下垂钟腹保留钟舌外露，在原柄下方缩短收口，避开前臂和宽衣摆。
        for n,(x,y,z) in enumerate(p.v):
            if z<-.075:
                k=min(1,(-z-.075)/.046)
                p.v[n]=(x*(1-.17*k),y*(1-.17*k),-.075+(z+.075)*.785)
    mesh=bpy.data.meshes.new(title)
    mesh.from_pydata(p.v,[],p.f)
    mesh.update()
    for key in p.keys:mesh.materials.append(mats[key])
    mesh.polygons.foreach_set('material_index',p.ids)
    mesh.polygons.foreach_set('use_smooth',p.smoothing)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    if equipped:
        mesh.transform(Matrix.Rotation(ROLL[idx]*pi/180,4,'Z'))
        mesh['springs']=json.dumps(p.springs)
    mesh.update()
    return mesh


def sway(o,idx):
    """按施法甩动和回稳时点给穗、尘丝、灯焰、游鱼做延迟修形。柄和硬件保持原点。"""
    sections=json.loads(o.data['springs'])
    if not sections:return
    o.shape_key_add(name='Basis',from_mix=False)
    rot=Matrix.Rotation(ROLL[idx]*pi/180,3,'Z')
    inv=rot.inverted()
    for j,angle in enumerate((1.,-1.)):
        channel=o.shape_key_add(name=['随势 · 外荡','随势 · 回落'][j],from_mix=False)
        for first,last,mode,x,z,y in sections:
            anchor=point(x,z,y)
            for k in range(first,last):
                item=channel.data[k]
                d=inv@item.co-anchor
                if mode=='silk':
                    bend=Matrix.Rotation(angle*.49,3,'Y')@d
                elif mode=='whisk':
                    weight=min(1,d.length/.183)
                    bend=Matrix.Rotation(angle*.38*weight,3,'Y')@d
                    bend.y+=.042*weight*angle
                elif mode=='fish':
                    bend=Matrix.Rotation(angle*.53,3,'Y')@d
                else:
                    bend=d.copy()
                    bend.x+=angle*.021*(abs(d.z)/.13)**2
                    bend.z*=1+.09*angle
                item.co=rot@(anchor+bend)
        times=[(591,0),(597,.23),(603,0),(607,-.78),(612,.18),(615,0),(620,1),(624,.41),
               (630,-.53),(634,.21),(638,0),(641,-.26),(644,.12),(647,0)]
        for t,v in times:
            channel.value=max(0,v*angle)
            channel.keyframe_insert('value',frame=t)
    o.data.shape_keys.animation_data.action.name=o.name+' · 随动'
