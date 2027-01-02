"""Motion06 三衣试作。以米为单位在母版绑定空间裁衣。"""
import math
from collections import defaultdict
from math import cos, sin, pi, sqrt, exp
import bpy
from mathutils import Vector, Quaternion

TAU=2*pi

# 漫反射基色采用 sRGB 色板。金属边、织线、皮革与面料按不同尺度出纹理。
PALETTE={
    'cloth':('9d8c7b',0,.78),'linen':('caaf8f',0,.81),'warm':('796355',0,.74),
    'pants':('403d45',0,.76),'sash':('343038',0,.68),'binding':('635344',0,.65),
    'blue':('202b45',0,.76),'blue2':('303e57',0,.72),'coal':('171721',0,.55),
    'sole':('211b1b',0,.57),'boot':('40302b',0,.48),'strap':('653e2c',0,.49),
    'edge':('aa7151',0,.55),'lining':('452922',0,.53),'bronze':('b67d48',.78,.33),
    'steel':('7c797a',.73,.4),'pewter':('bec3cc',.81,.29),'dark':('424756',.68,.41),
    'black':('262324',.56,.46),'gold':('f1b253',.78,.29),'trim':('bc7933',.82,.35),
    'braid':('dea45d',.38,.48),'crown':('ffe5a6',.8,.25),'shadowgold':('865024',.75,.36),
    'red':('802230',0,.71),'ruby':('b03933',0,.62),'shade':('490f20',0,.7),
    'ember':('ff5a12',.2,.25)
}

def materials():
    """给出各部件共用的着色板。使用原始坐标，动画时花纹贴在布上。"""
    mats={}
    for name,(color,metal,rough) in PALETTE.items():
        m=bpy.data.materials.new('M06 · '+name)
        m.use_nodes=True
        rgb=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))
        m.diffuse_color=(*rgb,1)
        nodes=m.node_tree.nodes
        link=m.node_tree.links.new
        bs=nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=(*rgb,1)
        bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=rough
        m.metallic=metal
        m.roughness=rough
        if name=='ember':
            bs.inputs['Emission Color'].default_value=(1,.086,.007,1)
            bs.inputs['Emission Strength'].default_value=5
        else:
            if rough>.6:bs.inputs['Sheen Weight'].default_value=.12
            noise=nodes.new('ShaderNodeTexNoise')
            noise.location=(-850,100)
            noise.inputs['Scale'].default_value=21 if metal>.5 else 94
            noise.inputs['Detail'].default_value=2.0
            ramp=nodes.new('ShaderNodeValToRGB')
            ramp.location=(-615,150)
            for e,at,factor in zip(ramp.color_ramp.elements,(.22,.79),((.947,1.06) if metal>.5 else (.81,1.15))):
                e.position=at
                e.color=(*(min(1,c*factor) for c in rgb),1)
            link(noise.outputs['Factor'],ramp.inputs['Factor'])
            link(ramp.outputs['Color'],bs.inputs['Base Color'])
            bump=nodes.new('ShaderNodeBump')
            bump.location=(-350,-180)
            bump.inputs['Strength'].default_value=.12 if metal>.5 else .24
            bump.inputs['Distance'].default_value=.0007
            link(noise.outputs['Factor'],bump.inputs['Height'])
            link(bump.outputs['Normal'],bs.inputs['Normal'])
        mats[name]=m
    return mats


def ease(t):
    """关节衔接采用平滑插值。"""
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def blend(first,second,w):
    """合并两处衣片的骨骼影响。"""
    if isinstance(first,str):first={first:1}
    if isinstance(second,str):second={second:1}
    return {n:first.get(n,0)*(1-w)+second.get(n,0)*w for n in first.keys()|second.keys()}


def trunk(p):
    """腰随髋转，肩胸共用上身空间。"""
    z=p[2]
    if z<1.06:return blend('Hips','Spine',ease((z-.933)/.127))
    return blend('Spine','Chest',ease((z-1.06)/.175))


class Part:
    """一件可独立编辑的部件。每个裁片沿环线连接，记录顶点绑定。"""
    def __init__(self,ctx,title,weights,transform=None):
        self.rig,self.col,self.mats=ctx
        self.title=title
        self.weights=weights
        self.transform=transform
        self.v=[];self.f=[];self.ids=[];self.smoothing=[];self.keys=[]
        self.bind=defaultdict(list)

    def ring(self,points):
        """按组件局部坐标生成一环。"""
        out=[]
        for point in points:
            v=Vector(point)
            wt=self.weights(v) if callable(self.weights) else self.weights
            if isinstance(wt,str):wt={wt:1.}
            if self.transform:v=self.transform(v)
            for n,w in wt.items():
                if w>1.e-6:self.bind[n,round(w,6)].append(len(self.v))
            out.append(len(self.v));self.v.append(tuple(v))
        return out

    def face(self,indices,mat,smooth=False):
        """每件只保留实际用到的材料槽。"""
        if mat not in self.keys:self.keys.append(mat)
        self.ids.append(self.keys.index(mat))
        self.smoothing.append(smooth);self.f.append(indices)

    def loft(self,rings,mat,loop=True,smooth=True,reverse=False,caps=False):
        """连接相邻轮廓，开口裁片可以单独指定边饰。"""
        a=None
        for j,r in enumerate(rings):
            b=self.ring(r)
            if a is not None:
                n=len(a)
                for i in range(n if loop else n-1):
                    q=(i+1)%n
                    face=(a[i],a[q],b[q],b[i])
                    key=mat(j-1,i) if callable(mat) else mat
                    self.face(face[::-1] if reverse else face,key,smooth)
            elif caps:self.face(b if reverse else b[::-1],mat(0,0) if callable(mat) else mat)
            a=b
        if caps:self.face(a[::-1] if reverse else a,mat(j-1,0) if callable(mat) else mat)

    def cord(self,path,radius,mat,segments=5,loop=False):
        """沿包边、滚绳或刺绣路径扫掠，保持截面连续。"""
        vs=list(map(Vector,path));rows=[]
        axis=None
        for i,v in enumerate(vs):
            d=vs[(i+1)%len(vs) if loop else min(i+1,len(vs)-1)]-vs[i-1 if loop else max(i-1,0)]
            d.normalize()
            if axis is None:axis=d.orthogonal()
            axis=(axis-d*axis.dot(d)).normalized()
            side=d.cross(axis)
            rad=radius(i/float(len(vs)-1)) if callable(radius) else radius
            rows.append([v+rad*(axis*cos(j*TAU/segments)+side*sin(j*TAU/segments)) for j in range(segments)])
        if loop:rows.append(rows[0])
        self.loft(rows,mat,caps=not loop)

    def stud(self,c,size,mat,n=7):
        """椭球钉头或织物结。"""
        x,y,z=c
        a,b,d=size
        self.loft([[(x+a*w*cos(i*TAU/n),y+b*w*sin(i*TAU/n),z+d*h)for i in range(n)]
                   for h,w in [(-.9,.43),(0,1),(.88,.48)]],mat,caps=True)

    def finish(self,volume=False):
        """绑定到唯一的人物骨架。"""
        mesh=bpy.data.meshes.new(self.title)
        mesh.from_pydata(self.v,[],self.f)
        mesh.update()
        for key in self.keys:mesh.materials.append(self.mats[key])
        mesh.polygons.foreach_set('material_index',self.ids)
        mesh.polygons.foreach_set('use_smooth',self.smoothing)
        obj=bpy.data.objects.new(self.title,mesh)
        self.col.objects.link(obj)
        for (name,w),ids in self.bind.items():
            group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
            group.add(ids,w,'REPLACE')
        mod=obj.modifiers.new('Motion06 · 着装','ARMATURE')
        mod.object=self.rig;mod.use_deform_preserve_volume=volume
        return obj


def interp(rows,t):
    """按高度取得衣片截面尺寸。"""
    if t<=rows[0][0]:return rows[0][1:]
    for a,b in zip(rows,rows[1:]):
        if t<=b[0]:
            k=(t-a[0])/(b[0]-a[0])
            return [u+(v-u)*k for u,v in zip(a[1:],b[1:])]
    return rows[-1][1:]


def tube(a,x,y,z,cy=0):
    """以人体朝前的 +Y 为起点的椭圆。"""
    return Vector((x*sin(a),y*cos(a)+cy,z))


def shell(part,rows,color,n=32,flat=False):
    """按给定的水平椭圆截面做封底筒。"""
    part.loft([[tube(TAU*i/n,*r[1:3],r[0],*r[3:]) for i in range(n)] for r in rows],color,reverse=True,caps=True,smooth=not flat)


def torso(ctx,look):
    """自然交领上衣、贴身绗衣和重甲内衬共用肩口与颈高。"""
    casual=look==0
    main=['cloth','blue','coal'][look]
    collar=['warm','blue2','shade'][look]
    p=Part(ctx,'01 衣身 · 叠襟' if casual else '01 衣身 · 甲下衬',trunk)
    rows=[(.879,.186,.139,-.005),(.931,.178,.133,0),(.977,.158,.119,0),
          (1.01,.161,.121,0),(1.024,.176,.132,0),(1.039,.181,.137,0),
          (1.052,.171,.131,0),(1.08,.175,.135,0),(1.125,.179,.141,0),
          (1.169,.184,.14,0),(1.222,.201,.148,-.004),(1.283,.213,.154,-.007),
          (1.33,.221,.156,-.011),(1.375,.226,.143,-.018),
          (1.401,.216,.13,-.022),(1.427,.191,.106,-.03),
          (1.444,.165,.091,-.036),(1.455,.126,.078,-.04),(1.464,.077,.067,-.04)]
    # 从低胸到束带逐渐收紧衣褶。
    def base(a,z,add=0):
        x,y,o=interp(rows,z)
        if not casual:
            fitted=ease((z-1.01)/.12)*(1-ease((z-1.36)/.080))
            x-=.014*fitted
            y-=.021*fitted
        if casual:
            pleat=exp(-((z-1.07)/.156)**2)
            add+=pleat*(.007*sin(a*9+z*10)+.004*cos(a*13-17*z))
            z+=.006*sin(a*3+.8)*pleat
        if casual:
            z-=.065*ease((z-1.303)/.155)*max(cos(a),0)**6
        return tube(a,x+add,y+add,z,o)
    p.loft([[base(i*TAU/40,z) for i in range(40)] for z,*_ in rows],main,reverse=True,caps=True)
    if casual:
        # 交叠襟边，从颈窝交叉到腰侧，外缘压线。
        for sign in [1,-1]:
            path=[]
            for i in range(24):
                t=i/23
                z=1.455-t*(.104 if sign==1 else .475)
                angle=sign*(1.01*exp(-t*(2.64 if sign==1 else 10))-t*(.169 if sign==1 else 1.44))
                w=.047/interp(rows,z)[0]
                path.append([base(angle+sign*w*u,z,(.003 if sign==1 else .014)+d)
                             for u,d in [(-.48,-.009),(-.42,.001),(-.28,.003),(.34,.002),(.46,0),(.49,-.007)]])
            p.loft(path,lambda j,i:'lining' if i==0 else 'linen' if i==1 else 'cloth',loop=False,reverse=sign<0)
            p.cord([v[4] for v in path],.0017,'warm',4)
    # 倾斜立领在后颈高、下颌下方低，内口向人体收边。
    bands=[(.144,.129,1.384),(.141,.121,1.434),(.111,.104,1.467),(.104,.10,1.478),(.095,.087,1.48),(.070,.068,1.45)]
    rings=[]
    for j,(x,y,z) in enumerate(bands):
        edge=[]
        for i in range(40):
            a=i*TAU/40
            lift=(.067 if casual else .032)*max(cos(a),0)**3
            edge.append(tube(a,x,y+(.024 if casual else 0)*max(cos(a),0),z-lift,-.029))
        rings.append(edge)
    p.loft(rings,lambda j,i:[main,collar,'linen' if casual else 'red' if look==2 else 'blue',collar,collar][j],reverse=True)
    p.finish()


def sleeves(ctx,look,side):
    """在上臂外侧叠出袖褶和卷口，战甲袖口缩进护腕。"""
    high=side+'UpperArm';low=side+'LowerArm'
    sign=1 if side=='Right' else -1
    base=['cloth','blue','coal'][look]
    edge=['linen','blue2','dark'][look]
    rows=[(.125,.056),(.161,.077),(.181,.092),(.224,.101),(.247,.103),(.296,.094),(.324,.088),(.336,.091),(.363,.083),(.383,.08)]
    if look==1:rows.extend([(.395,.086),(.405,.076),(.412,.083),(.421,.083),(.424,.078),(.453,.076),(.462,.069),(.462,.046)])
    else:rows.extend([(.413,.085),(.429,.074),(.439,.079),(.455,.074),(.47,.08),(.481,.072),(.492,.081),(.503,.071),(.509,.074),(.521,.075),(.531,.072),(.54,.076),(.55,.071),(.552,.049)])
    # 只在袖山内侧接胸，袖口渐变到前臂。
    def weights(v):
        x=abs(v.x)
        if x<.262:return blend(side+'Shoulder',high,ease((x-.175)/.087))
        return blend(high,low,ease((x-.446)/.078))
    p=Part(ctx,'02 '+side+' · 袖身与翻口',weights)
    rings=[]
    for j,(x,r) in enumerate(rows):
        row=[]
        for k in range(22):
            a=k*TAU/22;f=ease((x-.23)/.21)
            rad=r-(.015 if look==1 else .011 if look==2 else .014)*exp(-((x-.253)/.092)**2)+f*(.003*sin(a*6+x*30)+.002*cos(a*4+x*19))
            row.append((sign*(x+f*.007*cos(a*2+x*71)),rad*cos(a)-.004,1.3863+rad*sin(a)+.003*f))
        rings.append(row)
    p.loft(rings,lambda j,i:edge if j>=len(rows)-6 else base,reverse=sign<0)
    p.cord(rings[-3],.0018,'warm' if not look else 'braid' if look==2 else 'blue2',4,True)
    obj=p.finish(True)
    if not look:
        mod=obj.modifiers.new("柔化肩线","SUBSURF")
        mod.levels=1;mod.render_levels=1
        return
    # 前臂套甲收于腕骨前。外侧朝向以腕骨局部轴确定。
    q=Part(ctx,'03 '+side+' · 护腕',low)
    cols=['sole','boot','black'][look]
    rim='bronze' if look==1 else 'gold'
    face='steel' if look==1 else 'black'
    rr=[(.535,.041),(.539,.071),(.544,.073),(.55,.073),(.553,.07),(.556,.069),(.565,.066),(.62,.056),(.679,.05),(.691,.051),(.695,.053),(.702,.052),(.704,.045),(.702,.032)]
    # 形成铆接手甲和压金筋线。
    def cuff(a,x,r):
        return Vector((sign*x,r*cos(a),1.39+r*sin(a)))
    q.loft([[cuff(i*TAU/16,x,r)for i in range(16)]for x,r in rr],
           lambda j,i:rim if j in (2,10) else cols if j in (1,3,9,11,12) else face,reverse=sign<0)
    for a in [0,pi/2,pi,3*pi/2]:
        points=[cuff(a,x,r+.001)for x,r in rr[4:10]]
        q.cord(points,.0032,rim,5)
        if look==1:
            q.stud(points[2],(.0055,)*3,'bronze')
            q.stud(points[-2],(.0045,)*3,'bronze')
        else:
            for h in (-1,1):
                path=[cuff(a+h*.64*t,.61-.052*t,interp(rr,.61-.052*t)[0]+.002)for t in [0,.24,.5,.78,1]]
                q.cord(path,.0038,'trim',5)
    q.finish()


def cuirass(ctx,look):
    """盾形五棱胸甲和战神黑金腹甲。上胸接锁骨，腹部随躯干弯曲。"""
    iron=look==1
    p=Part(ctx,'04 五棱盾胸' if iron else '04 黑曜叠腹',trunk)
    # 胸甲中央折脊比两翼明亮，侧腋下收避免手臂摩擦。
    def plate(a,t,pad=0):
        c=cos(a);s=sin(a);u=abs(s)
        peak=abs(c)**4
        z=1.101-.078*peak+t*(.284+.091*peak)
        z-=.022*t*u**5
        x,y,off=interp([(.99,.17,.135,0),(1.15,.198,.159,0),
                        (1.26,.213,.174,-.003),(1.33,.222,.173,-.008),
                        (1.394,.216,.152,-.012),(1.407,.205,.139,-.021)],z)
        if not iron and c>0:y-=.017*ease((z-1.15)/.063)
        if iron:
            y+=max(c,0)**10*(.019-.008*t)
            if t>.69:y-=.04*(t-.69)
        return Vector(((x+pad)*s,(y+pad)*c+off,z))
    count=16 if iron else 24
    ang=[TAU*i/count for i in range(count)]
    rows=[(0,-.023),(0,-.003),(.012,.001),(.035,.001),(.045,0),(.36,0),(.62,.004),(.91,.001),(.968,.002),(.99,.002),(1,-.001),(1,-.02)]
    # 胸部折面与腹部侧向铰缝。
    p.loft([[plate(a,t,w)for a in ang]for t,w in rows],
           lambda j,i:('bronze' if iron else 'gold') if j in (2,8) else 'dark' if j in (0,1,3,9,10) else 'steel' if iron else 'black',
           reverse=True,smooth=False)
    if iron:
        for side in [1,-1]:
            for front in (0,pi):
                # 背带翻过锁骨到背板。
                band=[]
                for x,y,z in [(.164,.114,1.277),(.154,.127,1.329),(.148,.122,1.37),(.149,.084,1.43),(.15,.02,1.463),
                              (.15,-.048,1.463),(.151,-.113,1.442),(.15,-.151,1.393),(.154,-.155,1.338),(.16,-.13,1.28)]:
                    band.append([(side*(x+w),y-abs(y)*w*3,z)for w in (-.022,-.018,.018,.022)])
                if front==0:
                    p.loft(band,lambda j,i:'edge' if i!=1 else 'strap',loop=False,reverse=side>0)
                    for idx in [0,3]:p.cord([q[idx]for q in band],.0026,'boot',4)
                    p.stud((side*.149,.117,1.389),(.022,.012,.022),'bronze',6)
                    p.stud((side*.149,-.153,1.389),(.017,.012,.017),'bronze',6)
                p.cord([plate(front+side*.785,t,.003)for t in (.03,.35,.64,.97)],.0024,'dark',4)
        # 胸前横系带、两颗铜扣和小盾徽。
        p.loft([[plate(i*.105,t,.005)for i in range(-9,10)]for t in (.883,.898,.955,.969)],
               lambda j,i:'strap' if j==1 else 'edge',loop=False,reverse=True)
        for side in (-1,1):
            p.stud(plate(side*.64,.927,.009),(.015,.011,.015),'bronze',6)
        p.stud((0,.16,1.37),(.03,.011,.028),'bronze',6)
    else:
        for side in [-1,1]:
            for t in (.17,.318,.464):
                path=[plate(side*i/8*1.64,t+.08*i/8,.005)for i in range(9)]
                p.cord(path,.005,'dark',5)
                p.cord([v+Vector((0,0,.006))for v in path],.0018,'trim',4)
                p.stud(path[4],(.005,)*3,'gold')
            p.cord([plate(side*.524,t,.004)for t in (.018,.345,.625,.99)],.0038,'trim')
        p.cord([plate(0,i*.06,.006)for i in range(13)],.01,'shadowgold',7)
        p.cord([plate(0,i*.052,.014)for i in range(13)],lambda u:.002+.003*sin(pi*u),'ember')
    p.finish()


def belt(ctx,look):
    """在束腰上叠绕带和金属扣，常服领边在腰结处收住。"""
    p=Part(ctx,'06 束腰 · 腰结与扣饰',trunk)
    if not look:
        rows=[(.893,.19,.146),(.905,.195,.151),(.917,.194,.15),(.925,.19,.147),
              (.941,.193,.147),(.949,.19,.146),(.961,.19,.15),(.973,.187,.145),(.984,.18,.137),(.99,.164,.13)]
        p.loft([[tube(a,x+.003*cos(4*a+z*51),y+.004*sin(7*a+.2),z+.009*sin(a*2+z*19))for a in [i*TAU/36 for i in range(36)]]
                for z,x,y in rows],lambda j,i:'pants' if j in (1,2,6,7) else 'sash',reverse=True)
        for k in [0,1]:
            p.cord([tube(a,.194,.15,.916+.041*k+.012*sin(a*2+k))for a in [TAU*i/34 for i in range(34)]],.004,'sash',5,True)
        p.stud((-.021,.153,.949),(.036,.027,.037),'sash',9)
        for t in [0,1,2]:
            p.cord([(-.045+.019*t+.008*sin(a),.154+.026*cos(a),.948+.029*sin(a)) for a in [i*TAU/14 for i in range(14)]],.009,'pants',6,True)
    else:
        rim=['','bronze','gold'][look]
        rows=[(.893,.191,.147),(.899,.198,.154),(.906,.199,.154),(.916,.196,.152),(.945,.193,.151),(.972,.185,.143),(.984,.185,.145),(.992,.185,.145),(.996,.173,.137)]
        shell(p,rows,lambda j,i:rim if j in (1,6) and look==2 else 'edge' if j in (1,6) else 'boot' if look==1 else 'shade')
        hero=look==2
        for size in ([1.,.765] if hero else [1.]):
            w=.058*size;h=.036*size
            outline=[(-w+h*.22,-h),(w-h*.22,-h),(w,-h*.78),(w,h*.78),(w-h*.22,h),(-w+h*.22,h),(-w,h*.78),(-w,-h*.78)]
            p.cord([(x,.162-.075*z,.946+z) for x,z in outline],.009 if size==1 else .002,rim,7,True)
        if hero:
            p.stud((0,.162,.946),(.039,.016,.037),'trim',8)
            p.stud((0,.178,.946),(.021,.009,.021),'gold',4)
            for sign in [1,-1]:
                for k in [0,1]:
                    p.cord([(sign*(.048+t*.071),.16-.39*t*.071,.948+.032*(k-.5)+.012*t*t)for t in [0,.4,.7,1]],.006,'gold')
        else:
            p.cord([(0,.169,.946),(.058,.161,.946)],.005,'bronze',6)
        for a in [.865,-.865,2.32,-2.32]:
            pts=[tube(a,x+.002,y+.003,z)for z,x,y in rows]
            p.cord(pts,.013,'trim' if hero else 'strap',6)
            p.stud(pts[4],(.016,.016,.01),rim)
    p.finish()


def skirt(ctx,look):
    """下摆沿各侧大腿让步，前后中线连续过渡。"""
    def binding(v):
        t=ease((.93-v.z)/.185)
        right=ease((v.x+.09)/.18)
        return blend('Hips',blend('LeftUpperLeg','RightUpperLeg',right),t*.92)
    q=Part(ctx,'07 前裾与侧襟',binding)
    # 前后开片的领料沿大腿弯曲，底边以浅波收口。
    def skirtpoint(a,t,extra=0,down=0):
        x=.183+t*[.052,.067,.101][look]
        y=.142+t*[.042,.053,.063][look]
        z=.959-t*[.228,.296,.394][look]+down
        if look==0:
            z+=.012*cos(3*a)*t
            extra+=(.009*sin(9*a+.33)+.004*cos(17*a))*t+.003*sin(8*a+t*3)
        # 腰口收在束带下，避免活动时从外层织带穿出。
        taper=.023*(1-ease(t/.37))
        return tube(a,x+extra-taper,y+extra-taper,z)
    if not look:
        for start,end in [(-1.66,1.69),(1.54,4.8)]:
            rings=[[skirtpoint(start+(end-start)*i/30,t)for i in range(31)] for t in [0,.22,.42,.6,.77,.94,.995,1]]
            q.loft(rings,lambda j,i:'warm' if j in (5,6) else 'cloth',loop=False)
            q.cord(rings[-2],.0025,'warm',4)
        path=[skirtpoint(.79+.42*t,t,.004)for t in [0,.2,.4,.6,.8,.97]]
        q.cord(path,.005,'linen',5)
        for k in [0,1]:
            ribbons=[]
            for j in range(9):
                t=j/8
                z=.938-t*(.257 if k==1 else .172)
                cy=.152+.063*t+.013*sin(t*pi)
                cx=-.02+(.061 if k else -.067)*t
                ribbons.append([(cx+x,cy+d+.006*sin(t*7+x*31),z+x*.2)for x,d in [(-.024,0),(-.016,.004),(.008,.006),(.023,0)]])
            q.loft(ribbons,lambda j,i:'pants' if i==1 else 'sash',loop=False)
            q.cord(ribbons[-1],.003,'binding',5)
    else:
        # 裙片有两道沿边，左右独立，铁壁和战神分别按蓝皮、金属表现。
        hero=look==2
        col='black' if hero else 'blue'
        rim='gold' if hero else 'bronze'
        for k in range(8):
            a=k*pi/4
            center=k%4==0
            scale=(1.14 if center else 1.0 if k%2 else .805)if hero else (.82 if center else 1.04 if k%2 else .88)
            w=.43 if not center else .405
            us=[-1,-.934,-.78,-.50,0,.50,.78,.934,1]
            rows=[]
            for t in [0,.19,.39,.58,.76,.90,.964,1]:
                edge=[]
                for u in us:
                    drop=(.074*(abs(u)-.75)*t**3 if hero else 0)
                    fac=.007*(1-abs(u))+(.005 if center else 0)
                    edge.append(skirtpoint(a+u*w*(1-.1*t),t*scale,fac,drop))
                rows.append(edge)
            q.loft(rows,lambda j,i:('trim' if hero else 'strap') if i in (0,7) or j==6 else ('shade' if hero and center and i in (1,6) else col),loop=False,smooth=not hero)
            for idx in [0,-1]:
                q.cord([r[idx] for r in rows],.0034,rim if hero else 'boot',4)
            q.cord(rows[-1],.0042,rim,4)
            if hero:
                for idx in (1,6):
                    q.cord([r[idx]for r in rows[1:-1]],.0016,'trim',4)
                for t in [3,5]:
                    q.cord(rows[t],.0026,'trim',4)
                if center:
                    q.cord([rows[j][i]+Vector((0,.012*(1 if k==0 else -1),0)) for j,i in [(3,4),(4,3),(5,4),(4,5)]],.005,'gold',5,True)
                    q.stud(rows[4][4],(.023,.012,.023),'gold',4)
                    for s in [-1,1]:
                        # 正中金构件在软片外略抬高，避免弯腿时被吸进甲面。
                        q.cord([rows[j][i]+Vector((0,.009*(1 if k==0 else -1),0)) for j,i in [(2,4+s),(2,4+2*s),(3,4+2*s),(3,4+s)]],.003,'trim',5)
            elif k%2:
                for j in range(1,7):
                    q.stud(rows[j][1 if k in (1,5) else 7],(.008,)*3,'bronze')
    q.finish(True)


def pauldron(ctx,look,side):
    """以待机时的肩线定版。用双四元数将半随动甲片还原到 T 姿。"""
    sign=1 if side=='Right' else -1
    hero=look==2
    rig=ctx[0]
    top=side+'Shoulder'
    far=side+'UpperArm'
    t=.50 if hero else .64
    # 两骨在肩关节处具有相同支点。
    def rotation(b):
        return (rig.pose.bones[b].matrix @ rig.data.bones[b].matrix_local.inverted()).to_quaternion()
    qa=rotation(top);qb=rotation(far)
    if qa.dot(qb)<0:qb.negate()
    rot=Quaternion([(1-t)*a+t*b for a,b in zip(qa,qb)]).normalized()
    src=rig.data.bones[far].head_local
    # 局部左右镜像，正面保持 +Y。
    def to_rest(v):
        return src+rot.inverted()@Vector((sign*v.x,v.y,v.z))
    q=Part(ctx,'05 '+side+(' · 三层金翼' if hero else ' · 盾卫肩甲'),{top:1-t,far:t},to_rest)
    color='black' if hero else 'steel'
    gold='gold' if hero else 'bronze'
    # 半球肩碗压住下层甲片，双侧留出举臂余量。
    for level in range(3 if hero else 2):
        shift=.056*level
        rows=[]
        radius=.137 if hero else .139
        for j,(h,w) in enumerate([(-.036,.84),(-.034,.962),(-.027,1),(-.017,1.006),(.006,.98),(.043,.90),(.076,.73),(.1,.46),(.107,.24),(.11,.018)]):
            row=[]
            for k in range(25):
                a=(k/24-.5)*4.38
                c=cos(a)
                x=.016+.355*shift+(radius-.003*level)*w*c
                z=h*(1-.365*min(level,1))-shift*(.74+.26*max(0,c))-.009*c*w
                row.append((x,(radius-.007*level)*w*sin(a),z))
            rows.append(row)
        q.loft(rows,lambda j,i:'dark' if j==0 else ('gold' if hero else 'pewter') if j in (1,2) else color,loop=False,reverse=sign<0)
        q.cord(rows[2],.0035,'gold' if hero else 'dark',5)
        q.cord(rows[3],.002,'trim' if hero else 'pewter',5)
        for k in (0,-1):
            q.cord([r[k]for r in rows],.0035,gold,5)
        if level==0:
            # 偏向后颈一侧封住肩碗的弧面，避免从上方看见空壳。
            q.loft([[r[0],((r[0][0]+r[-1][0])*.5-.005,0,r[0][2]-.01),r[-1]]for r in rows],color,loop=False)
            q.face(q.ring(rows[-1]),color)
        for i in (2,7,16,22):
            q.stud(rows[4][i],(.0055,)*3,gold)
    if hero:
        # 三片锻造羽翼，沿肩向外掠。线路在正面抬高，末梢向后翻。
        for k in range(3):
            rows=[]
            tip=[.212,.235,.223][k]
            for j in range(17):
                u=j/16
                ctr=.101-.052*k+.014*cos(pi*u*1.21)-.061*(1-u)**4+.052*u**4
                span=(.04-.004*k)*(1-u**2.75)+.0007
                row=[]
                for v,depth in [(-1,.004),(-.88,.016),(-.73,.012),(-.58,.012),(-.24,.023),(.29,.024),(.68,.015),(.78,.011),(.91,.016),(1,.004)]:
                    x=-.04+(tip+.04)*u+(.012*v if u<.85 else .006*v)
                    y=.137+.014*sin(pi*u)-.158*u**2+.004*k-.018*v-depth*.08
                    z=ctr+v*span-.026*u+.007*k*u
                    row.append((x,y+depth*(1-.8*u),z))
                rows.append(row)
            q.loft(rows,lambda j,i:['trim','gold','shadowgold','trim','gold','gold','shadowgold','gold','crown'][i],loop=False,reverse=sign>0)
            # 翼背向肩胛收束，边缘为立体金箍。
            q.loft([[(r[-1]),(r[-1][0],r[-1][1]-.08*(1-(j/16)**2),r[-1][2]-.014),
                 (r[0][0],r[0][1]-.082*(1-(j/16)**2),r[0][2]-.008),r[0]]for j,r in enumerate(rows)],
                 lambda j,i:'gold' if i==0 else 'trim' if i==1 else 'shadowgold',loop=False,reverse=sign>0)
            for idx in [1,8]:
                q.cord([r[idx] for r in rows],.0025,'gold' if idx==1 else 'crown',4)
            q.cord([r[5] for r in rows[:14]],lambda s:.0035*(1-.8*s),'trim',4)
        q.cord([(-.048,.094,-.057),(-.054,.114,.004),(-.061,.113,.058),(-.055,.088,.092),(-.043,.041,.112),(-.041,-.011,.121),(-.041,-.085,.083)],.009,'gold',8)
    obj=q.finish(True)
    # 举臂时肩碗沿肩胛滑开。位移在绑定空间定义，跟随双四元数一起转动。
    if side=='Right':
        offset=Vector((.02,-.02,0) if hero else (0,-.040,0))
        keys=[(1,0),(161,0),(165,.85),(167,1),(174,1),(176,.63),(181,.05),(192,0),(201,0)]
    else:
        offset=Vector((0,0,.011))
        keys=[(1,0),(175,0),(180,1),(183,1),(189,.36),(193,.10),(196,0),(201,0)]
    obj.shape_key_add(name='Basis',from_mix=False)
    shift=obj.shape_key_add(name='抬臂 · 让肩',from_mix=False)
    for v in shift.data:v.co+=offset
    for frame,value in keys:
        shift.value=value
        shift.keyframe_insert('value',frame=frame)
    obj.data.shape_keys.animation_data.action.name=obj.name+' · 抬臂'


def build(rig,collection,look,mats):
    """衣身、腰与四肢独立分组，在同一副骨架上跟随。"""
    ctx=(rig,collection,mats)
    torso(ctx,look)
    belt(ctx,look)
    skirt(ctx,look)
    if look:cuirass(ctx,look)
    for side in ['Right','Left']:
        sleeves(ctx,look,side)
        if look:pauldron(ctx,look,side)
