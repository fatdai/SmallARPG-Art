"""断钟古道 · 杖首、剑格、柄、剑脊分别打版，统一握点与竖轴。"""
from pathlib import Path
import sys,math,json
from math import pi,tau,sin,cos
import bpy
from mathutils import Vector,Matrix
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ART,ROOT,ARMS,WARRIOR,GROUPS,records
import tailor as tt
from craft import palette,leaf,line,drop,disk,gem,emboss

# 法杖按下握段和顶冠基准定长，道剑按刃根至剑尖定长。单位米。
SHAFT=[.774,.815,.859,.875,.929,.894,.923,.94,.966]
BLADE=[.706,.735,.744,.775,.792,.814,.854,.887,.906]


def cylinder(p,profile,material,n=12):
    """以握心为零点绕轴旋转一组纵剖线。"""
    p.loft([[(r*cos(j*tau/n),r*sin(j*tau/n),z)for j in range(n)]for z,r in profile],
           material,smooth=True,caps=True)


def collar(p,z,r,h,c):
    """切角的金属箍，固定杖身与镶口。"""
    cylinder(p,[(z-h*.5,r*.92),(z-h*.31,r),(z+h*.32,r),(z+h*.5,r*.92)],c,14)


def pommel(p,k,metal):
    """道剑的短缠柄和各自的剑首。"""
    grip=['bark','tea','sage','deepgreen','fir','coal','purple','chalk','deepgreen'][k]
    cylinder(p,[(-.122,.0165),(-.105,.018),(-.055,.0148),(.054,.0148),(.095,.017),(.109,.018)],grip)
    for z in (-.102,-.085,.076,.091):collar(p,z,.019,.009,metal)
    for j in range(2):
        pts=[]
        for n in range(64):
            t=tau*4*n/63+j*pi
            pts.append((.015*cos(t),.015*sin(t),-.084+.16*n/63))
        line(p,pts,.0018,grip if k in (0,5) else metal,4)
    if k==1:
        for z,r in [(-.142,.018),(-.18,.03)]:p.stud((0,0,z),(r,r,r),metal,12)
    elif k in (3,5,8):
        disk(p,(0,0,-.146),.027,.027,.011,metal,8 if k==5 else 16)
        if k!=5:
            for s in [-1,1]:
                line(p,[(.023*cos(t)*s,.002,.023*sin(t)*s-.146)for t in (j*pi/6 for j in range(7))],.005,metal)
                p.stud((.009*s,.001,-.145),(.009,)*3,'jade')
    elif k==4:
        emboss(p,[(-.028,0,-.112),(-.026,0,-.163),(.026,0,-.163),(.028,0,-.112)],metal,'steel',.018)
        gem(p,(0,.018,-.14),.018,.016,'jade',metal,4,.005)
    else:
        cylinder(p,[(-.175,.004),(-.169,.017),(-.15,.027),(-.126,.025),(-.108,.015)],metal,10)
        for j in range(6):
            t=j*tau/6
            line(p,[(r*cos(t),r*sin(t),z)for z,r in [(-.171,.008),(-.15,.027),(-.126,.025),(-.113,.019)]],.002,'trim' if k else 'walnut',4)


def sword(p,k):
    """九把道剑。各自的剑身中脊、分节、阴阳留白和护手轮廓。"""
    metals=['walnut','gold','whitejade','medal','silver','ambergold','silver','gold','medal']
    metal=metals[k]
    pommel(p,k,metal)
    width=[.032,.029,.031,.028,.032,.047,.029,.03,.033][k]
    c=['bark','saffron','sage','chalk','jade','agate','pewter','nacre','deepgreen'][k]
    edge=['walnut','braid','whitejade','silver','whitejade','steel','silver','gold','silver'][k]
    length=BLADE[k]
    rows=[]
    for t,r in [(0,.82),(.028,1),(.19,.978),(.43,.958),(.74,.9),(.908,.78),(.95,.65),(1,.015)]:
        pts=[]
        for x,y in [(-1,0),(-.78,.56),(0,1),(.78,.56),(1,0),(.78,-.56),(0,-1),(-.78,-.56)]:
            w=x
            if k in (3,8) and x==0:w=.58*sin(3.5*pi*t)
            pts.append((w*r*width,y*min(1,r*1.5)*.008,.11+t*length))
        rows.append(pts)
    def face(j,u):
        """不同刃面按护手方向对称配色。"""
        if u in (0,3,4,7):return edge
        if k in (3,8) and u in (1,5):return 'deepgreen' if k==3 else 'chalk'
        return c
    p.loft(rows,face,caps=True,reverse=True,smooth=False)
    if k==2:
        for t in [.22,.47,.72]:
            z=.11+t*length
            for s in [-1,1]:
                line(p,[(-width,s*.002,z),(0,s*.01,z+.003),(width,s*.002,z)],.003,'medal')
    if k==6:
        line(p,[(.008*sin(j*4),.008,.112+j*.068)for j in range(12)],.0028,'crystal')
    if k in (1,7):
        for s in (-1,1):
            line(p,[(.013*s*(1-j/12),.007,.121+.067*j)for j in range(12)],.0017,metal,4)
    collar(p,.105,.025,.031,metal)
    for side in [-1,1]:
        if k==0:
            disk(p,(side*.042,0,.107),.024,.018,.009,'bark')
            p.stud((side*.071,0,.105),(.017,.011,.015),'walnut')
        if k==1:
            line(p,[(0,0,.109),(.093*side,0,.109)],.014,metal,10)
            for j in range(3):
                leaf(p,(.024*side,0,.106),((.041+.033*j)*side,.001,.191-.023*j),.013,'tea','medal',bend=.014*side)
        if k in (2,6):
            line(p,[(0,0,.095),(.041*side,0,.106),(.079*side,0,.101),(.091*side,0,.116),
                    (.086*side,0,.132),(.073*side,0,.132),(.071*side,0,.12)],.009,metal,8)
            if k==6:leaf(p,(.026*side,0,.099),(.073*side,0,.163),.014,'purple','silver')
        if k==3:
            for j in range(5):
                leaf(p,(.014*side,.001,.124),((.096+.011*j)*side,.001,.094+.021*j),.014,
                     'chalk' if j>1 else 'deepgreen','medal',bend=-side*.013)
        if k in (4,5):
            emboss(p,[(side*x,0,z)for x,z in [(0,.094),(.067,.09),(.094,.11),(.073,.138),(.067,.122),(0,.122)]],
                   metal,'dull',.012)
        if k==7:
            for j in range(3):
                leaf(p,(.024*side,0,.112),((.118-j*.01)*side,0,.115+j*.018),.016,'gold','medal',bend=.014*side)
        if k==8:
            line(p,[(side*x,0,z)for x,z in [(.014,.089),(.065,.105),(.083,.13),(.101,.113),(.075,.097)]],.007,'gold')
    if k in (0,1,2,4,5,6,7):
        gem(p,(0,.004,.11),.045 if k in (5,7) else .031,.049 if k in (5,7) else .028,
            ['bark','saffron','sage','chalk','jade','basalt','crystal','gold'][k],metal,6 if k==5 else 8,.022)
        if k==5:
            disk(p,(0,.026,.11),.02,.019,.003,'trim',6)
        if k==7:
            disk(p,(0,.026,.11),.022,.022,.005,'medal',18)
            for j in range(12):
                a=j*tau/12
                drop(p,(.038*sin(a),.013,.11+.038*cos(a)),(.062*sin(a),.013,.11+.064*cos(a)),.006,'gold')
    elif k==3:
        p.stud((0,.014,.114),(.02,.016,.026),'snow')
        line(p,[(0,.02,.111),(-.019,.018,.145),(-.008,.019,.175),(.027,.012,.188)],.008,'chalk',9)
        p.stud((.029,.01,.188),(.012,.01,.009),'ruby')
        drop(p,(.03,.015,.186),(.061,.012,.196),.006,'ambergold')
    else:
        disk(p,(0,0,.11),.046,.046,.008,'gold')
        for s in [-1,1]:
            p.stud((0,.003,.11+s*.017),(.032,.013,.024),'cloud' if s>0 else 'deepgreen',16)
            p.stud((0,.017,.11+s*.017),(.007,.004,.007),'gold')
    if k in (2,3,8):
        line(p,[(-.072,0,.103),(-.081,0,.076),(-.098,.007,.042)],.0026,'sealred' if k==3 else metal)
        if k==2:
            emboss(p,[(-.086,.003,.057),(-.112,.003,.062),(-.132,.006,-.026),(-.108,.007,-.021)],'bone','medal',.001)
        elif k==3:
            for j in range(5):drop(p,(-.098,.007,.049),(-.115+j*.004,.009,-.031),.003,'sealred',5)
        else:
            for j in range(5):
                drop(p,(-.098,.007,.042),(-.098+.023*sin(j*tau/5),.01,.042+.023*cos(j*tau/5)),.009,'nacre')


def staff(p,k):
    """九柄法杖各有独立顶部结构，掌心同轴，法力核心采用切面实体。"""
    shaft=['bark','rust','bronze','water','silver','violet','black','azure','plum'][k]
    metal=['walnut','copper','ambergold','silver','silver','silver','trim','gold','gold'][k]
    z=SHAFT[k]
    cylinder(p,[(-.493,.007),(-.444,.014),(-.085,.0148),(.08,.0148),(z-.147,.019),(z-.046,.024),(z,.021)],shaft,16)
    cylinder(p,[(-.512,.003),(-.488,.019),(-.45,.016),(-.43,.019),(-.422,.016)],metal,10)
    for at in [-.431,-.18,.135,z-.119,z-.045,z-.024,z]:
        collar(p,at,.029 if at>z-.13 else .019,.012,metal)
    if k in (1,3,4,5,7,8):
        for start in [.187,z-.316]:
            line(p,[(.018*cos(tau*j/20),.018*sin(tau*j/20),start+.006*j)for j in range(27)],.0023,metal,4)
    if k in (3,6):
        # 托座插入冠部 15–25 mm，背光和俯冲时保持连续轮廓。
        cylinder(p,[(z-.02,.023),(z+.014,.027),(z+.042,.038),(z+.074,.031)],metal,10)
        collar(p,z+.035,.04,.009,'silver' if k==3 else 'trim')
        for s in (-1,1):
            leaf(p,(s*.016,.012,z+.018),(s*.06,.025,z+.127),.011,metal,metal,bend=.008*s)
    if k in (0,1,3,4,8):
        for s in [-1,1]:
            if k in (0,4):
                line(p,[(s*x,y,z+h) for x,y,h in [(0,0,0),(.031,.012,.058),(.086,.004,.115),(.069,-.018,.197),(-.009,-.021,.275),(.032,-.014,.352)]],
                     lambda t:.028*(1-.91*t),'bark' if k==0 else 'silver',10)
            elif k==1:
                leaf(p,(0,0,z),(.087*s,0,z+.24),.037,'copper','medal',bend=-.037*s)
            elif k==3:
                for j in range(3):
                    leaf(p,(.01*s,.008,z+.044),((.133-.021*j)*s,0,z+.165+.043*j),.024,'frost','silver',bend=-.019*s)
            if k==8:
                for j in range(7):
                    leaf(p,(s*.064,0,z+.115),(s*(.202-.012*j),-.02,z+.135+.043*j),.027,
                         'rose' if j%2 else 'red','ruby',bend=-.022*s)
                line(p,[(s*x,.015,z+h)for x,h in [(0,0),(.048,.081),(.093,.16),(.096,.251),(.052,.322)]],
                     lambda u:.028*(1-.94*u),'gold',10)
        if k in (0,4):
            p.stud((0,0,z+.152),(.057,.057,.062),'walnut' if k==0 else 'nacre',14)
            if k==4:line(p,[(0,0,z+.205),(0,-.021,z+.277)],.003,'medal')
            else:line(p,[(0,0,z+.009),(0,0,z+.103)],.011,'walnut')
        else:
            gem(p,(0,.001,z+.185),[0,.046,0,.053,0,0,0,0,.059][k],.145 if k==3 else .104,
                'ember' if k==1 else 'sky' if k==3 else 'crystal',metal,6,.064)
    if k==2:
        coords=[(-.064,.043),(.064,.043),(.064,.103),(.112,.103),(.112,.198),(.065,.198),(.065,.25),
                 (-.065,.25),(-.065,.198),(-.112,.198),(-.112,.103),(-.064,.103)]
        p.cord([(x,0,z+h)for x,h in coords],.026,'bronze',8,True)
        p.cord([(x,.024,z+h)for x,h in coords],.005,'medal',4,True)
        cylinder(p,[(z-.012,.024),(z+.046,.023)],metal)
    if k==5:
        for s in [-1,1]:
            pts=[(s*x,.003,z+h)for x,h in [(-.055,-.015),(.036,.094),(-.092,.214),(.087,.365),(-.013,.226),(.092,.14)]]
            emboss(p,pts,'indigo','silver',.025)
            line(p,pts,.006,'silver')
        cylinder(p,[(z-.01,.02),(z+.028,.029),(z+.092,.014)],'indigo',8)
        gem(p,(0,.041,z+.166),.058,.106,'sky','silver',4,.045)
    if k in (6,7):
        p.stud((0,0,z+.158),(.105,.087,.143) if k==6 else (.058,.058,.058),'basalt' if k==6 else 'sky',7 if k==6 else 14)
        if k==7:
            disk(p,(0,0,z+.158),.146,.146,.01,'gold',34)
            line(p,[(0,0,z),(0,0,z+.315)],.004,'medal')
        if k==6:
            collar(p,z+.156,.032,.021,'ambergold')
        for tilt in ([.53] if k==6 else [.28,-.49,1.28]):
            p.cord([(.162*cos(t)*cos(tilt)-.028*sin(t)*sin(tilt),.12*sin(t),
                     z+.158+.162*cos(t)*sin(tilt)+.028*sin(t)*cos(tilt))for t in [j*tau/36 for j in range(36)]],
                   .009,metal,7,True)
        if k==7:drop(p,(0,0,z+.29),(0,0,z+.366),.02,'gold')


def forge(col,mats,index):
    """将独立兵器建立于握点本地空间，不绑定第二副骨架。"""
    title=ARMS[index]
    p=tt.Part((None,col,mats),title,'Grip')
    if index<18:staff(p,index-9)
    else:sword(p,index-18)
    mesh=bpy.data.meshes.new(title)
    mesh.from_pydata(p.v,[],p.f)
    mesh.update()
    for key in p.keys:mesh.materials.append(mats[key])
    mesh.polygons.foreach_set('material_index',p.ids)
    mesh.polygons.foreach_set('use_smooth',p.smoothing)
    o=bpy.data.objects.new(title,mesh)
    col.objects.link(o)
    return o


def equip(sc,rig,m,data):
    """复用九件战士实件，独立绑定法器，试握件保留在已禁用集合。"""
    from build import visibility
    grip,=[o for o in sc.objects if o.parent_bone=='WeaponSocket_R']
    for c in sc.collection.children:
        if c.name.startswith(('03 ','04 ')):c.hide_render=c.hide_viewport=True
    iron=next(o for o in sc.objects if o.name.startswith('01  IronSword'))
    for part in iron.children:part['arm_id']=1
    rig.id_properties_ui('Weapon').update(min=1,max=27,soft_min=1,soft_max=27,default=1,
                                         description='1–9 战士，10–18 法师，19–27 道士。各职业按图录从左到右。')
    rack=bpy.data.collections.new('09 · 武器库')
    sc.collection.children.link(rack)
    for j,name in enumerate(ARMS[1:],1):
        col=bpy.data.collections.new(f'{j+1:02} · {name}')
        rack.children.link(col)
        col['item_id']=data[name]['id']
        if j<9:
            src,=(ART/'Equipment/Warrior/Weapons').rglob(WARRIOR[j]+'.blend')
            with bpy.data.libraries.load(str(src),link=False) as (record,local):
                local.objects=list(record.objects)
            group=[o for o in local.objects if o.type=='MESH']
            for obj in group:
                col.objects.link(obj)
                # 只在装配副本收窄握持段。长度、头部与源件均不改变。
                main={5:.16,6:.072,7:.134,8:.245}.get(j,0)
                for v in obj.data.vertices:
                    v.co.z-=main
                    x,y,z=v.co
                    dz=max(0,z,-z-(.16 if j>=5 else 0))
                    if dz<.112:
                        w=1-tt.ease((dz-.052)/.06)
                        dist=((x/.0165)**2+(y/.014)**2)**.5
                        if dist>1:
                            v.co.x*=1-w+w/dist
                            v.co.y*=1-w+w/dist
                obj.data.update()
        else:
            group=[forge(col,m,j)]
            if j<18:group[0].data.transform(Matrix.Rotation(pi,4,'Z'))
        for o in group:
            o['arm_id']=j+1
            o.parent=grip
            o.matrix_parent_inverse=Matrix.Identity(4)
            o.matrix_basis=Matrix.Identity(4)
            visibility(o,rig,'Weapon',j+1)
        print('ARM',j+1,name,len(group),sum(len(o.data.loop_triangles) for o in group),flush=True)
