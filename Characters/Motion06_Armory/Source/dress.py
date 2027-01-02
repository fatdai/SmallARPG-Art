"""Motion06 衣装。衣襟、层甲、衣袖和肩饰在未变形的绑定空间打版。"""
from math import sin, cos, pi, exp, sqrt, tau
import bpy
from mathutils import Vector
import tailor as tt
import legs
import seal
import mantle
from craft import line, emboss, drop, gem, leaf, disk
from catalog import DRESS

# 衣身、内袍、包边、主饰、裤料。轮廓与版型由下方各部分单独定义。
FABRIC = {
    3:('ocher','bone','straw','blue','pants'),4:('walnut','coal','bark','boot','pants'),
    5:('dull','sash','tin','bronze','pants'),6:('silver','blue','pewter','tin','blue'),
    7:('blued','coal','tin','dull','sash'),8:('coal','rust','trim','gold','coal'),
    9:('basalt','fir','ambergold','gold','fir'),10:('cinder','umber','bronzesilk','copper','umber'),
    11:('frost','azure','snow','silver','blue'),12:('violet','purple','silver','sky','night'),
    13:('plum','coalred','trim','crystal','night'),14:('moss','bone','chalk','twine','bone'),
    15:('chalk','deepgreen','medal','sealred','deepgreen'),16:('tea','basalt','bronze','ambergold','fir'),
    17:('deepgreen','cloud','medal','nacre','deepgreen')
}
ARMOR={4,5,6,7,8,9,16}
ROBES={10,11,12,13,14,15,16,17}


def lower(ctx,i):
    """复用母版双腿，按衣长配软鞋、绑腿或胫甲。"""
    r,col,m=ctx
    outer,inner,rim,focus,pants=FABRIC[i]
    shoe=0 if i in (3,10,11,12,13,14,15,16,17) else 2 if i in (6,7,8,9) else 1
    leg=m.copy()
    leg['pants']=m[pants]
    if i in ROBES or i==3:
        leg['linen']=m[{3:'blue',10:'boot',11:'azure',12:'purple',13:'plum',14:'boot',
                        15:'deepgreen',16:'umber',17:'cloud'}[i]]
        leg['strap']=m[rim] if i in (11,12,13,15,17) else m['strap']
        leg['boot']=m[inner]
    else:
        leg['black']=leg['dark']=m[outer] if i!=8 else m['black']
        leg['steel']=m['walnut' if i==4 else outer]
        leg['gold']=leg['trim']=m[rim]
    for part in legs.build(r,col,shoe,leg):
        if '褶裤' in part.name:
            for v in part.data.vertices:
                # 腰口埋在束带内，避免裤料从衣下翻出。
                factor=1-.135*tt.ease((v.co.z-.774)/.116)
                v.co.x*=factor
                v.co.y*=factor
        part.name=DRESS[i]+' / '+part.name.split(' · ')[-1]


def trunk_point(a,z,extra=0):
    """按背侧和胸侧厚度作椭圆，留出颈口。"""
    x,y,o=tt.interp([(.945,.178,.132,0),(1.02,.173,.13,0),(1.1,.182,.138,0),
                     (1.19,.195,.15,0),(1.285,.213,.161,-.006),(1.353,.228,.153,-.013),
                     (1.394,.23,.136,-.024),(1.426,.194,.106,-.027),
                     (1.45,.141,.085,-.027),(1.471,.082,.076,-.027)],z)
    return tt.tube(a,x+extra,y+extra,z,o)


def undercoat(ctx,i):
    """衣身与交领。受力点和连接件按款式布置。"""
    a,b,c,d,_=FABRIC[i]
    cloth=b if i in (4,5,6,7,8,9) else a
    panel=tt.Part(ctx,'衣身 · 交襟',tt.trunk)
    rings=[]
    for z in (.913,.963,.997,1.017,1.036,1.059,1.096,1.151,1.216,1.264,1.306,1.364,1.401,1.425,1.448,1.467):
        row=[]
        for k in range(40):
            t=k*tau/40
            fold=(.006*sin(9*t+8*z)+.004*cos(14*t-6*z))*exp(-((z-1.06)/.123)**2)
            row.append(trunk_point(t,z,fold-(.019 if i in ARMOR and 1.05<z<1.4 else 0)))
        rings.append(row)
    panel.loft(rings,cloth,reverse=True,caps=True)
    # 竖领背高前低，内层向颈部折回。
    high={7:.036,9:.021,10:.027,11:.023,12:.064,13:.042,16:.015,17:.022}.get(i,0)
    neck=[]
    for j,(z,x,y) in enumerate([(1.379,.156,.145),(1.43,.132,.115),(1.473,.107,.098),(1.481,.104,.096),(1.484,.084,.083),(1.439,.062,.074)]):
        row=[]
        for n in range(32):
            t=tau*n/32
            e=(1-max(cos(t),0)**2)
            w=high*min(1,j/2)*e
            row.append(tt.tube(t,x+w*.48,y+w*.5,z-.035*max(cos(t),0)**3+w,-.026))
        neck.append(row)
    panel.loft(neck,lambda j,k:[cloth,b,c,b,b][j],reverse=True)
    if i in ROBES or i==3:
        # 两层斜襟。弧形太虚将月白裁片延伸至下裙。
        for side in (1,-1):
            rows=[]
            for j in range(25):
                t=j/24
                z=1.455-t*(.122 if side==1 else .482)
                theta=side*(.99*exp(-t*(2.8 if side==1 else 9.2))-t*(.33 if side==1 else 1.1))
                if i==17:theta=-.76+1.27*sin(5.48*t)
                if i==10:
                    z=1.455-.485*t
                    theta=side*(.84*exp(-t*7)+.34*t)
                w=(.095 if i==17 else .046)/.18
                offset=(.028 if i==17 else .014 if side==-1 else .008)
                rows.append([trunk_point(theta+w*u,z,offset+lift) for u,lift in [(-.5,-.007),(-.405,.001),(-.33,.003),(.38,.003),(.49,0),(.51,-.007)]])
            panel.loft(rows,lambda j,k:c if k==1 else b if k in (0,2,3) else a,loop=False,reverse=True)
            line(panel,[v[3]for v in rows],.0024,c,4)
            if i==17:break
    if i==11:gem(panel,(0,.121,1.394),.037,.04,'sky','silver',6,.024)
    if i in (3,14):
        for z in ([1.14,1.24,1.34] if i==3 else [1.208,1.308]):
            pts=[trunk_point(a0,z,.027)for a0 in [-.26,-.17,0,.17,.26]]
            line(panel,pts,.007,'bark' if i==3 else 'ambergold',7)
            for pt in (pts[0],pts[-1]):panel.stud(pt,(.01,.008,.011),'twine')
    if i==3:
        for k in range(14):
            t=tau*k/14
            line(panel,[trunk_point(t,z,.003)for z in [1.032,1.11,1.17,1.2,1.27,1.32,1.37,1.404]],.0014,'bronzesilk',4)
    if i==10:
        gem(panel,(0,.121,1.392),.04,.031,'ember','copper',12)
        for j in range(3):
            line(panel,[(-.06-.013*j-.061*t,.168-.045*t,1.233+.02*j+.104*t+.018*sin(5*t+j))for t in [v/14 for v in range(15)]],lambda u:.003*(1-u*.93),'braid',4)
    if i==12:
        line(panel,[(-.141,.138,1.38),(-.079,.166,1.313),(-.06,.172,1.32),(.002,.18,1.242),(-.024,.173,1.253),(.052,.16,1.197)],.005,'sky',5)
    if i==13:
        gem(panel,(0,.176,1.29),.052,.077,'crystal','gold',6,.036)
        for s in (-1,1):leaf(panel,(s*.024,.18,1.195),(s*.079,.157,1.36),.025,'trim','gold',bend=-s*.042)
    if i==17:
        for j in range(6):
            t=j/5
            v=trunk_point(-.53+.48*t,1.365-.198*t,.025)
            gem(panel,v,.008,.012,'medal','gold',4,.005)
    panel.finish()


def arms(ctx,i,side):
    """依衣袖裁出膨袖、束腕、软袄或革护臂。"""
    a,b,c,d,_=FABRIC[i]
    full=i in ROBES and i!=14
    # 短袖沿用母版经过抬臂验证的卷口。
    if not full:
        pal=ctx[2].copy()
        pal.update(cloth=pal[b if i!=14 else 'moss'],linen=pal['bone' if i in (3,14) else 'sash'],
                   blue=pal[b],blue2=pal['black'],steel=pal['boot' if i in (4,8) else a],bronze=pal[c])
        if i==3:pal.update(steel=ctx[2]['blue'],bronze=ctx[2]['blue2'])
        tt.sleeves((*ctx[:2],pal),0 if i==14 else 1,side)
        return
    sign=1 if side=='Right' else -1
    def wt(v):
        """袖山随肩、腕侧随前臂。"""
        x=abs(v.x)
        if x<.274:return tt.blend(side+'Shoulder',side+'UpperArm',tt.ease((x-.163)/.11))
        return tt.blend(side+'UpperArm',side+'LowerArm',tt.ease((x-.424)/.135))
    p=tt.Part(ctx,side+' · 衣袖',wt)
    loose={10:.013,11:.012,12:.009,13:.048,15:.061,16:.051,17:.06}[i]
    sleeve=[]
    for x,r in [(.139,.059),(.163,.081),(.188,.075),(.23,.068),(.272,.071),(.335,.088),(.377,.083),(.403,.08),(.441,.084),(.49,.079),(.503,.073),(.516,.081),(.549,.076),(.571,.066),(.589,.061),(.60,.055)]:
        row=[]
        for k in range(20):
            phi=k*tau/20
            v=loose*tt.ease((x-.248)/.285)
            h=r+v*(.52-.42*sin(phi))+.0035*sin(phi*7+x*44)
            row.append((x*sign,h*cos(phi)-.005,1.389+h*sin(phi)-v*.44))
        sleeve.append(row)
    p.loft(sleeve,lambda j,k:c if j==13 else b if j==14 else a,reverse=sign<0,caps=True)
    # 内袖收口留出活动的腕关节。
    cuff=[]
    for x,r in [(.552,.055),(.563,.074),(.589,.071),(.603,.067),(.661,.054),(.692,.046),(.702,.046),(.709,.042),(.709,.027)]:
        cuff.append([(sign*x,r*cos(t),1.389+r*sin(t)) for t in (tau*k/16 for k in range(16))])
    p.loft(cuff,lambda j,k:c if j in (2,6) else b,reverse=sign<0)
    if i!=10:
        for j in range(3):
            line(p,[(sign*(.606+t*.07),(.068-t*.016)*cos(j*2.094+t*1.4),1.389+(.068-t*.016)*sin(j*2.094+t*1.4)) for t in [k/9 for k in range(10)]],.0027,c,4)
    p.finish(True)


def trains(ctx,i):
    """侧搭片、云帛、日月褶和前后垂带。每款独立控制襟宽、落点与轮廓。"""
    a,b,c,d,_=FABRIC[i]
    def support(v):
        """长袍与短甲分别采用膝下和大腿支撑。"""
        if i in (9,11,12,13,15,16,17):return drape(v)
        x,y,z=v
        t=tt.ease((.941-z)/.21)
        lower=tt.ease((.513-z)/.22)
        def leg(side):
            """平分短摆牵引。"""
            return tt.blend(side+'UpperLeg',side+'LowerLeg',lower)
        return tt.blend('Hips',tt.blend(leg('Left'),leg('Right'),tt.ease((x+.109)/.218)),t)
    p=tt.Part(ctx,'垂襟 · '+DRESS[i],support)
    # 位置、摆宽、最低高度、末端斜率、弧线、面料。
    flaps={
        6:[(0,.094,.651,0,0,'steel')],
        7:[(0,.109,.55,0,0,'blued')],
        8:[(.027,.085,.585,.45,.019,'black')],
        9:[(0,.097,.396,0,0,'fir')],
        10:[(-.023,.095,.521,-.36,0,'umber')],
        11:[(.01,.156,.27,-.57,.062,'water'),(-.061,.086,.19,.8,.033,'frost'),(.113,.072,.34,-.8,.01,'ice')],
        12:[(-.011,.139,.157,.55,.036,'night'),(-.09,.081,.278,-.93,.03,'violet')],
        13:[(0,.184,.184,0,0,'shade'),(0,.10,.25,0,0,'plum'),(0,.049,.34,0,0,'coalred')],
        14:[(.032,.052,.65,.22,0,'moss')],
        15:[(.047,.102,.451,1.18,.051,'chalk'),(-.092,.069,.399,-.85,.03,'chalk')],
        16:[(0,.127,.294,0,0,'fir'),(0,.063,.391,0,0,'basalt')],
        17:[(0,.14,.174,-.06,.047,'cloud'),(.015,.119,.263,.91,.09,'deepgreen'),(.126,.04,.24,.45,.04,'chalk')]
    }[i]
    if i in (6,7,9):
        for s in [-1,1]:
            for k in range(3 if i!=9 else 4):
                rows=[]
                for t in [0,.42,.91,1]:
                    row=[]
                    for f in [v/8 for v in range(9)]:
                        phi=s*(.39+1.84*f)
                        z=.908-k*.068-.081*t+.032*abs(cos(phi))+.019*abs(f-.5)
                        row.append(tt.tube(phi,.234+k*.018+.018*t,.179+.021*t+.012*k,z))
                    rows.append(row)
                p.loft(rows,lambda j,n:c if j==2 else a,loop=False)
                line(p,rows[-1],.004,c)
                p.stud(rows[1][2],(.006,)*3,c)
    for facing in (1,-1):
        for layer,(cx,span,hem,slope,flow,cloth) in enumerate(flaps):
            if facing<0 and layer>0:break
            if facing<0 and i in (6,7,8,9,10,14):continue
            rows=[]
            for k in range(19):
                u=k/18
                row=[]
                for j in range(13):
                    v=(j-6)/6
                    point=.066*abs(v) if i not in (10,14,15,17) else 0
                    z=.952-(.952-hem)*u+(slope*v*span+point)*u**3
                    h=tt.ease((.976-z)/.243)
                    x=cx*(.54+.46*u)+span*(.62+.38*h)*v+flow*sin(6*u)
                    y=.143+h*.114+.045*u+.028*layer*min(1,u*6)-.91*x*x
                    if facing<0:y+=.043*h
                    y+=.005*h*cos(7*v+u*1.3)
                    row.append(Vector((x,y*facing,z)))
                rows.append(row)
            p.loft(rows,lambda j,k:c if j==17 else cloth,loop=False,reverse=facing<0)
            for j in [0,12]:
                line(p,[row[j] for row in rows],.0026,c,4)
            if i in (9,11,12,13,15,16,17):
                # 同一套装把可识别的主纹从胸口引向下摆。
                for s in [-1,1]:
                    nodes=[(3,16),(3,14),(1,13),(1,11),(0,10)]
                    if i in (9,16):nodes=[(4,16),(4,14),(1,14),(1,15),(3,15)]
                    elif i==12:nodes=[(4,15),(1,13),(3,13),(0,10)]
                    line(p,[rows[j][6+s*x]+Vector((0,facing*.01,0))for x,j in nodes],.0022,c,4)
    p.finish(True)
    if i in (11,12,13,15,17):
        # 叠肩别针和绶带嵌入主襟，不封死手腕。
        q=tt.Part(ctx,'领饰 · '+DRESS[i],'Chest')
        if i==11:
            gem(q,(0,.148,1.4),.036,.038,'sky','silver')
            for s in (-1,1):
                for j in range(3):
                    leaf(q,(s*(.015+.024*j),.145,1.395),(s*(.174+.06*j),.158,1.263+.035*j),.029,'frost','snow',bend=-s*.019)
        if i==12:
            for j in range(2):
                x=-.04-j*.066
                pts=[(x,.147,1.485-j*.026),(x-.154,.158,1.36-j*.04),(x-.092,.178,1.347-j*.027),(x-.105,.187,1.232-j*.056),(x,.181,1.308)]
                emboss(q,pts,'violet','silver',.008)
                line(q,pts,.003,'silver',4)
        if i==13:
            for s in [-1,1]:
                leaf(q,(s*.026,.182,1.202),(s*.1,.181,1.37),.022,'gold','trim',bend=-s*.043)
                for j in range(5):
                    t=j/4
                    leaf(q,(s*(.072+.058*t),.137,1.373-.052*t),(s*(.168+.178*t),.154,1.509-.115*t),.025,'rose','ruby',bend=-.03*s)
        if i==15:
            for j in (0,1,2):
                leaf(q,(-.092,.16,1.412),(-.24-.05*j,.165,1.221+.058*j),.035,'deepgreen','medal',bend=.018)
            gem(q,(-.101,.178,1.4),.026,.023,'sealred','gold',6)
        if i==17:
            points=[trunk_point(.92-.43*t,1.443-.478*t,.037)for t in [n/17 for n in range(18)]]
            band(q,points,.033,'chalk','medal')
            gem(q,(.125,.137,1.377),.028,.025,'gold','trim')
        q.finish()


def band(p,points,width,cloth,edge):
    """沿曲面作带状压襟，两侧单独嵌线。"""
    rows=[]
    for k,(x,y,z) in enumerate(points):
        t=Vector(points[min(len(points)-1,k+1)])-Vector(points[max(0,k-1)])
        h=Vector((t.z,0,-t.x)).normalized()*width
        rows.append([Vector((x,y,z))+u*h+Vector((0,.005*(1-abs(u)),0)) for u in [-1,0,1]])
    p.loft(rows,cloth,loop=False)
    for n in (0,-1):line(p,[r[n]for r in rows],.0026,edge,4)


def belts(ctx,i):
    """腰封、束结、药囊和各职业徽记。"""
    a,b,c,d,_=FABRIC[i]
    p=tt.Part(ctx,'腰封与挂件',tt.trunk)
    metal='bronze' if i in (3,4,5,10,14) else c
    cloth={3:'blue',4:'strap',5:'boot',6:'boot',7:'dull',8:'red',9:'fir',10:'boot',11:'azure',
           12:'night',13:'shade',14:'umber',15:'deepgreen',16:'boot',17:'deepgreen'}[i]
    z=.973
    width=.05 if i not in (10,14,4) else .036
    rings=[]
    for t in [-1,-.94,-.8,-.36,.31,.79,.91,1]:
        r=.003*cos(t*7)
        rings.append([tt.tube(h,.207+r-.01*t,.16+r-.006*t,z+t*width+.009*sin(2*h+t)) for h in [tau*k/36 for k in range(36)]])
    p.loft(rings,lambda j,k:metal if j in (1,5) and i not in (3,7,8,14) else cloth,reverse=True,caps=True)
    if i in (3,7,8,14,15):
        for t in [-1,0,1]:
            p.cord([tt.tube(u,.209-t*.004,.165,z+.013*sin(u*3+t)+.022*t)
                    for u in (j*tau/32 for j in range(32))],.009,cloth,7,True)
    if i in (4,5,6,7,10,14):
        p.cord([(x,.169,z+v)for x,v in [(-.041,-.025),(.041,-.025),(.041,.025),(-.041,.025)]],
               .006,'bronze' if i not in (7,6) else 'tin',5,True)
        line(p,[(0,.176,z),(.046,.174,z)],.004,'bronze')
    elif i in (8,16,9,12,13,17):
        gem(p,(0,.174,z),.067,.061,d,metal,8 if i==16 else 4 if i in (12,13,9) else 12,.024)
        if i==16:
            disk(p,(0,.19,z),.035,.035,.005,'trim',8)
            for k in range(8):
                u=tau*k/8
                line(p,[(.045*cos(u+v),.19,z+.045*sin(u+v))for v in [-.24,.24]],.003,'gold',4)
    if i in (3,7,8,15):
        clr='sealred' if i==15 else cloth
        x=-.106 if i in (3,7,15) else -.076
        p.stud((x,.144,z),(.022,.023,.027),clr)
        length=.331 if i in (8,15) else .174
        for j in [-1,1]:
            line(p,[(x+j*.017*sin(t*pi),.153+.11*t,z-length*t) for t in [k/10 for k in range(11)]],
                 lambda t:(.004 if i==15 else .008)*(1+.4*t),clr,6)
        if i==15:
            p.stud((x,.17,z-.048),(.013,.011,.017),'jade')
            leaf(p,(-.075,.16,z),(.124,.144,z+.01),.029,'chalk','medal')
        if i==8:
            for s in [-1,1]:
                row=[]
                for j in range(8):
                    t=j/7
                    row.append([(x+.032*s+.045*s*t+q,.172+.165*t,.952-.31*t+.027*s+q*.42)for q in (-.042,.0,.042)])
                p.loft(row,'red',loop=False)
                line(p,row[-1],.003,'medal')
    if i==11:
        for s in (-1,1):leaf(p,(0,.17,z),(.118*s,.134,z+.018*s),.025,'snow','silver',bend=s*.008)
    if i==14:
        # 肩带斜通腰侧。药囊放在非持剑侧，避开握柄。
        pts=[trunk_point(1.035-2.236*t,1.434-.529*t,.023) for t in [k/20 for k in range(21)]]
        band(p,pts,.018,'walnut','edge')
        bag=tt.Part(ctx,'采药囊与吊葫芦','Hips')
        center=Vector((-.201,.113,.874))
        shape=[(-.087,.087),(.064,.069),(.066,-.064),(.03,-.1),(-.052,-.091),(-.084,-.06)]
        emboss(bag,[center+Vector((x,.56*x,z)) for x,z in shape],'tea','strap',.048)
        line(bag,[center+Vector((x,.56*x+.048,z)) for x,z in shape],.005,'twine')
        for x in (-.055,-.03,-.006,.028):
            leaf(bag,center+Vector((x,0,.04)),center+Vector((x*1.7,.04,.163-abs(x))),.019,'leaf','sage',bend=.008)
        for h,r in [(.892,.034),(.935,.023)]:
            bag.stud((-.135,.192,h),(r,r,r*1.1),'saffron',12)
        line(bag,[(-.135,.192,.942),(-.135,.19,.968)],.008,'walnut')
        bag.finish()
    p.finish()


def lamellar(ctx,i):
    """按胸廓铺板甲、皮片、锁环、横向叠片或龟背六角片。"""
    a,b,c,d,_=FABRIC[i]
    p=tt.Part(ctx,'胸背 · '+DRESS[i],tt.trunk)
    if i==6:
        pal=ctx[2].copy()
        pal.update(steel=pal['silver'],bronze=pal['pewter'],strap=pal['steel'])
        tt.cuirass((*ctx[:2],pal),1)
    else:
        plate_color={4:'walnut',5:'dull',7:'blued',8:'black',9:'basalt',16:'basalt'}[i]
        rs=[]
        for z in [1.002,1.019,1.03,1.06,1.102,1.158,1.204,1.268,1.325,1.362,1.4,1.417]:
            rs.append([trunk_point(u,z-(.024 if i!=16 else .04)*abs(cos(u))**3,.002) for u in [j*tau/28 for j in range(28)]])
        p.loft(rs,lambda j,k:c if j in (0,10) else plate_color,smooth=i in (4,5),reverse=True)
    if i in (4,5,7,8):
        loops=[(1.416,1.085)] if i!=7 else [(1.40,1.175),(1.31,1.093)]
        if i==8:loops=[(1.10,1.427)]
        if i in (5,8):
            # 交错半环或鳞片成行，不用整体噪点代替结构。
            for j in range(14 if i==5 else 9):
                for k in range(20 if i==5 else 13):
                    t=(k+.5*(j%2))*(.117 if i==5 else .176)-1.17
                    z=1.07+j*(.022 if i==5 else .034)
                    if i==5:
                        coords=[trunk_point(t+.066*cos(u),z+.012*sin(u),.009) for u in [pi*k/5 for k in range(1,6)]]
                        line(p,coords,.0027,'tin' if j%2 else 'steel',3)
                    else:
                        pts=[trunk_point(t+u,z+v,.012) for u,v in [(-.089,.019),(.089,.019),(.079,-.006),(0,-.024),(-.079,-.006)]]
                        p.face(p.ring(pts),'blued' if j%2 else 'black')
                        line(p,pts[2:],.0025,'dull',4)
        for top,low in loops:
            path=[trunk_point(1-2*t,top+(low-top)*t,.021)for t in [k/22 for k in range(23)]]
            band(p,path,.027 if i!=8 else .044,'steel' if i==7 else 'fur' if i==8 else 'strap',c)
            for v in (path[0],path[-1]):p.stud(v,(.016,.013,.016),'bronze')
            if i==8:
                for j,v in enumerate(path[::2]):
                    leaf(p,v+Vector((.021,.005,.03)),v+Vector((-.019,.004,-.044)),.012,'coal','walnut',bend=.008)
            if i==5:
                for side in (-1,1):
                    p.stud(trunk_point(.69*side,1.374,.031),(.028,.014,.028),'bronze',12)
        if i==4:
            for s in (-1,1):
                path=[trunk_point(s*1.364,1.065+j*.034,.015)for j in range(7)]
                line(p,path,.005,'boot')
                for v in path:p.stud(v,(.004,)*3,'bronze')
    elif i==9:
        for j in range(5):
            z=1.057+j*.067
            panel=[[trunk_point(n*tau/18,z+h,f)for n in range(18)] for h,f in [(0,.026),(.005,.031),(.013,.030),(.069,.011)]]
            p.loft(panel,lambda k,n:'trim' if k==0 else 'dull' if k==1 else 'basalt',reverse=True,smooth=False)
        for j in range(-1,2):
            x=.083*j
            z=1.28+.038*(j==0)
            y=.206-.016*abs(j)
            emboss(p,[(x-.047,y,z-.02),(x,y,z+.037),(x+.047,y,z-.02)],'ambergold','gold',.009)
    elif i==16:
        for j in range(4):
            for k in range(5):
                t=(k-2+(j%2)*.5)*.402
                if abs(t)>.95:continue
                z=1.097+j*.077
                pts=[trunk_point(t+.238*sin(u),z+.05*cos(u),.014)for u in [n*tau/6 for n in range(6)]]
                emboss(p,pts,'black','bronze',.005)
                p.cord(pts,.0036,'bronze',4,True)
        for s in (-1,1):
            p.stud(trunk_point(.56*s,1.375,.021),(.02,.015,.02),'trim',8)
    if p.v:p.finish()


def shoulders(ctx,i,side):
    """肩侧叶片、兽首、玄铁台阶与披肩随肩关节转动。"""
    a,b,c,d,_=FABRIC[i]
    s=1 if side=='Right' else -1
    simple=i in (4,6,7,8)
    if i==4 and s==-1:return
    if simple:
        pal=ctx[2].copy()
        pal.update(steel=pal[{4:'walnut',6:'silver',7:'blued',8:'black'}[i]],pewter=pal[c],bronze=pal[c])
        tt.pauldron((*ctx[:2],pal),1,side)
    if i==8 and s==-1:
        # 铜虎以肩骨为根，外翻双牙。将胸印拆出独立立体虎面。
        pal=ctx[2].copy()
        pal.update(black=pal['walnut'],trim=pal['bronze'])
        tiger=seal.build(*ctx[:2],pal)
        tiger.name='左肩 · 啸虎'
        for v in tiger.data.vertices:
            x,y,z=v.co
            v.co=(-.272+.735*x,.104+1.6*(y-.168)-.12*x,1.387+.99*(z-1.297))
        tiger.vertex_groups[0].name=side+'Shoulder'
        p=tt.Part(ctx,'左肩 · 弯牙鬃簇',side+'Shoulder')
        for k in (-1,1):
            drop(p,(-.272+k*.027,.191,1.374),(-.272+k*.031,.182,1.307),.011,'nacre')
            leaf(p,(-.272+k*.024,.115,1.416),(-.272+k*.075,.124,1.492),.025,'bronze','gold')
        for k in range(8):
            t=k/7
            leaf(p,(-.315,.124,1.438-.097*t),(-.406-.031*sin(t*pi),.068,1.45-.171*t),.022,'bronze','trim',bend=.012)
        p.finish()
    if i in (6,7,9):
        p=tt.Part(ctx,side+' · 护膝',{side+'UpperLeg':.55,side+'LowerLeg':.45})
        center=Vector((.116*s,.091,.478))
        gem(p,center,.071,.068,'silver' if i==6 else 'basalt',c,8 if i!=9 else 4,.019)
        p.finish(True)
    if i not in (9,11,12,13,15,16,17):return
    p=tt.Part(ctx,side+' · 肩帔',side+'Shoulder')
    clr={9:a,11:'frost',12:'violet',13:'night',15:'chalk' if s>0 else 'deepgreen',16:'basalt',17:'deepgreen' if s<0 else 'cloud'}[i]
    # 方肩用折角截面，法袍用层叠起伏弧面。
    levels=3 if i in (9,11,12) else 2 if i in (15,16) else 1
    if i in (12,15) and s>0:levels=1
    for j in range(levels):
        rows=[]
        for f in (0,.23,.48,.75,.946,.99,1):
            row=[]
            for k in range(21):
                q=k/20
                t=(q-.5)*pi
                dy=sin(t)
                if i==9:dy=max(-1,min(1,1.72*dy))
                extent=cos(t)
                if i==9:extent=min(1,extent*1.79)
                rad=.095+f*.058
                x=.056+(.156+.106*extent)*f+.021*j
                y=-.016+rad*dy
                z=1.464+.049*sin(f*pi)-.047*f-.035*j+.024*extent
                if i==9:z+=.023-.024*f
                if i in (11,12,13,15,16,17):z+=.024*f
                if i in (11,12,15,17):z-=.035*f+.063*max(0,dy)*f
                if i==12:z-=.07*max(0,dy)*f*(1 if s<0 else .5)
                row.append(Vector((s*x,y,z)))
            rows.append(row)
        p.loft(rows,clr,loop=False,reverse=s>0,smooth=i!=9)
        line(p,rows[-1],.006 if i==9 else .0035,c)
        line(p,[r[-1] for r in rows],.004,c)
        if i==9:
            line(p,rows[-3],.003,'dull')
    if i==13 or (i==15 and s<0):
        for j in range(14):
            t=j/13
            x=.057+.125*t
            y=.164-.125*t
            delta=.104*sin(pi*t)
            start=(s*x,y,1.391+.045*t)
            end=(s*(x+.171+.024*t),y+.018,1.214+.251*t) if i==15 else (s*(.131+.248*t),y+.025,1.553-.293*t**1.56)
            leaf(p,start,end,.040 if i==13 else .039,('rose' if j%3 else 'red') if i==13 else 'deepgreen',
                 'ruby' if i==13 else 'medal',normal=(0,1,.46),bend=-.045*s)
    if i==15 and s<0:
        for j in [-1,1]:disk(p,(-.118+j*.015,.128,1.416),.018,.014,.005,'sealred',10)
    if i==17 and s<0:
        center=(-.19,.129,1.395)
        gem(p,center,.035,.035,'braid','gold',14,.009)
        for j in range(22):
            t=tau*j/22
            drop(p,(-.19+.04*cos(t),.134,1.395+.04*sin(t)),(-.19+.075*cos(t),.129,1.395+.075*sin(t)),.0035,'medal',5)
    p.finish()


def sew(rig,col,i,mats):
    """分组组装，同一人物只显示一套。旧三件直接用通过的打版源。"""
    ctx=(rig,col,mats)
    if i<3:
        tt.build(rig,col,i,mats)
        legs.build(rig,col,i,mats)
        if i==2:
            seal.build(rig,col,mats)
            mantle.build(rig,col,mats)
        return
    lower(ctx,i)
    undercoat(ctx,i)
    robe(ctx,i)
    if i in ARMOR:lamellar(ctx,i)
    if i in ROBES or i in (6,7,8,9):trains(ctx,i)
    for side in ['Right','Left']:
        arms(ctx,i,side)
        shoulders(ctx,i,side)
    belts(ctx,i)


def drape(v):
    """所有相邻衣层在同一空间遵循同一权重场，减少分层飘移。"""
    x,y,z=v
    t=tt.ease((.97-z)/.26)
    lower=tt.ease((.534-z)/.29)*.72
    f=tt.ease((x+.196)/.392)
    w=.82*t
    if lower>0:
        return tt.blend(tt.blend('LeftUpperLeg','LeftLowerLeg',lower),
                        tt.blend('RightUpperLeg','RightLowerLeg',lower),f)
    return tt.blend('Hips',tt.blend('LeftUpperLeg','RightUpperLeg',f),w+.18*tt.ease((.69-z)/.16))


def robe(ctx,i):
    """分别裁开前后裙摆，膝以下逐渐交给同侧小腿，便于迈步。"""
    base,inner,rim,_,_=FABRIC[i]
    lengths={3:.772,4:.678,5:.623,6:.643,7:.568,8:.50,9:.413,10:.481,11:.207,12:.146,13:.108,14:.674,15:.293,16:.246,17:.097}
    low=lengths[i]+(.052 if i in (13,17) else 0)
    long=low<.45
    def weights(v):
        """上摆由髋带动，侧片各自随腿。"""
        if long:return drape(v)
        x,y,z=v
        side='Right' if x>=0 else 'Left'
        w=tt.ease((.912-z)/.203)
        flex=tt.ease((.54-z)/.195)
        q=tt.blend(side+'UpperLeg',side+'LowerLeg',flex)
        if abs(x)<.08 and z>.52:
            t=tt.ease((x+.08)/.16)
            q=tt.blend('LeftUpperLeg','RightUpperLeg',t)
        return tt.blend('Hips',q,w)
    p=tt.Part(ctx,'裙裾 · 开衩',weights)
    for s in (-1,1):
        for layer in range(2):
            if i in (3,4,5,6,7,10,14) and layer:continue
            # 尝试把外襟的颜色、开口方向及长短与肩部呼应。
            clr=base if not layer else inner
            if i in (6,7,8,9):clr=inner if i!=8 else 'coal'
            if i==17:clr='cloud' if layer else 'deepgreen'
            if i==11:clr='azure' if not layer else 'frost'
            if i==13:clr='ruby' if not layer else 'plum'
            if i==15:clr='deepgreen' if not layer else 'chalk'
            if i==16:clr='fir' if not layer else 'tea'
            if i==12:clr='night' if not layer else 'violet'
            kmax=21 if long else 14
            rows=[]
            for t in [0,.09,.18,.27,.39,.51,.61,.68,.77,.86,.925,.966,.986,1]:
                row=[]
                for k in range(kmax+1):
                    u=k/kmax
                    gap=.018+.062*t
                    if layer:gap+=.21+.42*t
                    if i==15:gap+=.115*t
                    if i==17 and layer:gap+=.18*sin(t*8+s*.9)
                    phi=gap+u*(pi-gap-(.028+.07*t+(.14 if layer else 0)))
                    extent=low
                    if layer:
                        extent+=.09+.065*cos(5*phi+.6)
                        if i==11:extent+=.09*sin(phi*5)
                        if i==12:extent+=s*.07
                        if i in (8,9):extent+=.022
                    if i==10:extent+=.042*cos(phi*2)
                    if i==15:extent+=.11*cos(phi*2)
                    if i in (11,12,13,17):extent+=.05*max(0,cos(phi))**3
                    z=.961-(.961-max(.095,extent))*t
                    fall=tt.ease((.97-z)/.29)
                    fold=(.007*cos(9*phi+.8*t)+.009*cos(phi*5-.62*t)) * fall
                    flare=(.96-z)*.092 if long else 0
                    ex=.026*layer*fall+fold+flare+.012*exp(-((z-.887)/.035)**2)
                    x=(.18+.058*fall+ex)*sin(phi)
                    y=(.137+.048*fall+ex)*cos(phi)
                    if long:
                        # 用护腿各自的运动轴作摆心，外缘保留负空间。
                        x+=.018*tt.ease((.78-z)/.21)*(1-sin(phi))
                        y-=.015*t*t
                    row.append(Vector((s*x,y,z)))
                rows.append(row)
            p.loft(rows,lambda j,k:rim if j==11 or (layer and k in (0,kmax-1) and i not in (8,9,12,13,15,17)) else clr,loop=False,reverse=s<0)
            for edge in [0,-1]:
                line(p,[r[edge]for r in rows],.0034,rim,4)
            line(p,rows[-1],.0037,rim,4)
            if layer and i in (11,12,13,15,16,17):
                # 裙底叠一排回文，投影较小时只留下连续的亮边。
                for j in [2,7,13,17]:
                    line(p,[rows[y][j+x] for x,y in [(0,11),(0,9),(2,9),(2,10),(1,10)]],.0026,rim,4)
    p.finish(True)
