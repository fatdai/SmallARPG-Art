# SmallARPG | Forge v1 · 炼狱战斧
# blender -b --factory-startup -Y -P Build.py -- Output ../item.set.warrior.wargod.weapon_01.png
KEY=9
NAME='InfernoAxe'
ID='item.set.warrior.wargod.weapon'
L=1.8375
GUIDE=(67,1463,449,1058,448)
WIDTH=.875
WPX=675
FOCUS=(510,372,931)
GRIPDETAIL=(449,1140,886)

"""SmallARPG · 参数化兵器。用独立的 Blender 5.0 后台进程运行，尺寸单位为米。"""
import sys, json, math, hashlib
from pathlib import Path
from math import pi, sin, cos, radians, sqrt
import bpy, bmesh
from mathutils import Vector, Quaternion
from mathutils.geometry import tessellate_polygon, delaunay_2d_cdt
import numpy as np

if not bpy.app.background or '--' not in sys.argv:
    raise RuntimeError('请用 blender -b --factory-startup -Y -P Build.py -- 输出目录 原画路径 运行')
argv=sys.argv[sys.argv.index('--')+1:]
out=Path(argv[0]).resolve()
ref=Path(argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
assert ref.is_file() and ref.name.startswith(ID)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.name=NAME
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.0
scene.unit_settings.length_unit='CENTIMETERS'
parts=bpy.data.collections.new('01  '+NAME)
studio=bpy.data.collections.new('02  Studio')
for collection in [parts,studio]:
    scene.collection.children.link(collection)

# 在原画投影坐标里设定截面。第三轴为朝前的深度，持握中心为统一原点。
top,bot,ox,oy,griplength=GUIDE
sz=L/(bot-top)
sx=WIDTH/WPX if WIDTH else sz
sd=sz
scale=np.array([sx,sz,sd])
position=np.array([ox,oy,0.])
atlas=[]
geo=[]
N=2048
rng=np.random.default_rng(387+KEY)
art=None
scene['item_id']=ID
scene['Length_m']=L
scene['Grip_clearance_m']=griplength*sz
scene['Axis']='Grip at origin, tip +Z, front -Y'
scene['Source']=ref.name
scene['SourceSHA256']=hashlib.sha256(ref.read_bytes()).hexdigest()

# 仅读取局部装饰色彩和雕纹明度，器身轮廓和截面由各部件的独立参数定义。
def sample(x,y):
    global art
    if art is None:
        im=bpy.data.images.load(str(ref))
        w,h=im.size
        assert (w,h)==(1024,1536)
        f=np.empty(w*h*4,'f')
        im.pixels.foreach_get(f)
        art=f.reshape(h,w,4)[::-1].copy()
    return art[np.clip(np.rint(y).astype(int),0,1535),np.clip(np.rint(x).astype(int),0,1023)]

# 三次平滑过渡。
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

# 保形插值，多用于鬃毛、月牙、翼甲和龙角的方向线。
def path(keys,k=3):
    pts=np.array(keys,float)
    if k==1: return pts
    z=np.vstack([2*pts[0]-pts[1],pts,2*pts[-1]-pts[-2]])
    a,b,c,d=z[:-3],z[1:-2],z[2:-1],z[3:]
    t=np.arange(k)[None,:,None]/k
    q=b[:,None]+.5*t*((c-a)[:,None]+t*((2*a-5*b+4*c-d)[:,None]+t*(-a+3*b-3*c+d)[:,None]))
    return np.vstack([q.reshape(-1,pts.shape[1]),pts[-1]])

# 登记带边缘扩展的独立 UV 岛，权重优先给握柄、纹饰与刀面。
def chart(dim,paint,weight=1):
    size=np.maximum(np.array(dim)*weight,13)
    atlas.append((size,paint))
    return len(atlas)-1

# 闭合截面放样，沿弧长展开侧壁。端盖投影至自身主平面，拆成三角面以支持 glTF 切线。
def loft(name,rings,mat,angle=43,quality=1.,endm=None,roll=0,edge_cap=False):
    rr=np.array(rings,float)
    h,n,_=rr.shape
    assert np.isfinite(rr).all() and h>=2 and n>=3,(name,rr.shape)
    if roll: rr=np.roll(rr,roll,axis=1)
    v=rr.reshape(-1,3)
    tris=[]
    layout=[]
    # 周长按平均截面分配，纵向按母线长度分配。
    arc=np.linalg.norm(np.roll(rr,-1,axis=1)-rr,axis=2).mean(0)
    along=np.linalg.norm(np.diff(rr,axis=0),axis=2).mean(1)
    cu=np.r_[0,np.cumsum(arc)]
    cv=np.r_[0,np.cumsum(along)]
    w,t=cu[-1],cv[-1]
    cu/=w
    cv/=t
    assert arc.min()>1e-5 and along.min()>1e-5,name
    # 按 UV 坐标取截面上的位置，供烘焙纹理使用。
    def surface(u,v):
        i=np.clip(np.searchsorted(cu,u)-1,0,n-1)
        j=np.clip(np.searchsorted(cv,v)-1,0,h-2)
        a=((u-cu[i])/(cu[i+1]-cu[i]))[...,None]
        b=((v-cv[j])/(cv[j+1]-cv[j]))[...,None]
        k=(i+1)%n
        P=((rr[j,i]*(1-a)+rr[j,k]*a)*(1-b)+(rr[j+1,i]*(1-a)+rr[j+1,k]*a)*b)
        return P,mat,i,j
    side=chart((w,t),surface,quality)
    for j in range(h-1):
        for i in range(n):
            a=j*n+i
            b=j*n+(i+1)%n
            face=(a,b,b+n,a+n)
            layout.append((side,[(cu[i],cv[j]),(cu[i+1],cv[j]),(cu[i+1],cv[j+1]),(cu[i],cv[j+1])]))
            tris.append(face)
    for z in (0,h-1):
        ring=rr[z]
        c=ring.mean(0)
        basis=np.linalg.svd(ring-c,full_matrices=False)[2][:2]
        if edge_cap:basis=np.eye(3)[1:,:]
        xy=(ring-c)@basis.T
        low,dim=xy.min(0),np.ptp(xy,0)
        capmat=(endm or (mat if isinstance(mat,str) else 'steel'))
        # 盖面在投影前保留局部三维方位。
        def cover(u,v,c=c,low=low,dim=dim,basis=basis,capmat=capmat):
            return c+(np.stack((u,v),-1)*dim+low)@basis,capmat,None,None
        cid=chart(dim,cover,quality)
        coords=(xy-low)/dim
        if edge_cap:
            # 弯曲刃口沿弧线逐格闭合，切面不会穿过弯刃中部。
            fill=[tri for i in range(n//2-1) for tri in [(i,i+1,n-2-i),(i,n-2-i,n-1-i)]]
        else:
            poly=[Vector(p) for p in xy]
            fill=tessellate_polygon([poly])
            # 共线的凹槽底边需要约束三角划分，禁止生成零面积端盖。
            if len(fill)!=n-2 or any(abs((poly[j]-poly[i]).cross(poly[k]-poly[i]))<1e-3 for i,j,k in fill):
                _,_,ff,original,_,_=delaunay_2d_cdt(poly,[],[list(range(n))],1,1e-5)
                fill=[tuple(original[i][0] for i in f) for f in ff]
        assert len(fill)==n-2,(name,len(fill),n)
        for f in fill:
            tris.append(tuple(z*n+i for i in f))
            layout.append((cid,[tuple(coords[i]) for i in f]))
    world=((v-position)*scale)[:,[0,2,1]]*[1,-1,-1]
    geo.append((name,world,tris,layout,angle))

# 旋转件，可沿轴向变径并采用椭圆、多边形或倒角六棱截面。
def lathe(name,x,rows,m,n=20,ratio=1,offset=0,phase=0,corner=0,ang=45,quality=1,cap=None):
    a=np.arange(n)*2*pi/n+pi/2+phase
    q=np.stack((np.cos(a),np.sin(a)),axis=-1)
    if corner:
        q=np.stack([(1-corner)*q+corner*np.roll(q,k,0) for k in (1,-1)],axis=1).reshape(-1,2)
    rings=[]
    for r in rows:
        y,w=r[:2]
        deep=r[2] if len(r)>2 else ratio*w
        rings.append([[x+w*cx,y,offset+deep*cy] for cx,cy in q])
    loft(name,rings,m,ang,quality,cap)

# 车削带有抛光倒角的金属箍。
def band(name,x,y,r,h,m,n=24,ratio=1):
    b=min(h*.19,3.2,r*.09)
    lathe(name,x,[(y-h/2,r-b),(y-h/2+b,r),(y+h/2-b,r),(y+h/2,r-b)],m,n,ratio,ang=34)

# 沿正面深度的多层锻件，可为盾格或方印压出外沿、凹槽和凸面。
def die(name,poly,levels,metal,cap=None,angle=28,quality=1):
    p=np.array(poly,float)
    c=p.mean(0)
    rings=[np.column_stack((c+(p-c)*r, np.full(len(p),d))) for d,r in levels]
    loft(name,rings,metal,angle,quality,cap)

# 半径沿中心线变化的椭圆截面。截面法向取曲线平面内切线的垂线。
def sweep(name,keys,metal,n=10,k=3,ang=60,quality=1):
    p=path(keys,k)
    diff=np.gradient(p[:,:2],axis=0)
    nr=diff[:,[1,0]]*[-1.,1.]
    nr/=np.linalg.norm(nr,axis=1)[:,None]
    a=np.arange(n)*2*pi/n
    rad=np.maximum(.33,p[:,3])
    dep=np.maximum(.33,p[:,4] if p.shape[1]>4 else rad)
    xy=p[:,None,:2]+nr[:,None,:]*rad[:,None,None]*np.cos(a)[None,:,None]
    z=p[:,2,None]+dep[:,None]*np.sin(a)
    loft(name,np.concatenate((xy,z[:,:,None]),axis=2),metal,ang,quality)

# 沿深度轴构建圆台、圆盘、眼珠或铆钉。
def disc(name,x,y,rows,m,n=20,ratio=1,ang=44,cap=None,quality=1):
    a=np.arange(n)*2*pi/n
    rings=[np.stack((x+r*np.cos(a),y+ratio*r*np.sin(a),np.full(n,d)),axis=1) for d,r in rows]
    loft(name,rings,m,ang,quality,cap)

# 锻造厚片。主面有不同深度的曲面起伏，周边按几何形状切出连续倒角。
def panel(name,poly,depth,m,bevel=4,side=None,ang=30,quality=1):
    p=np.array(poly,float)
    d=np.full(len(p),depth) if np.isscalar(depth) else np.array(depth)
    vectors=np.roll(p,-1,0)-p
    lens=np.linalg.norm(vectors,axis=1)
    direction=vectors/lens[:,None]
    sign=np.sign((p[:,0]*vectors[:,1]-p[:,1]*vectors[:,0]).sum())
    normal=direction[:,[1,0]]*np.array([-1,1])*sign
    bisector=normal+np.roll(normal,1,0)
    inset=bisector/np.maximum(.25,(bisector*normal).sum(1))[:,None]
    b=np.minimum(np.minimum(lens,np.roll(lens,1))*.35,np.minimum(d*.66,bevel))
    front=p+inset*b[:,None]
    rings=[np.column_stack((front,-d)),np.column_stack((p,b-d)),np.column_stack((p,d-b)),np.column_stack((front,d))]
    loft(name,rings,side or m,ang,quality,m)

# 定义逐圈或逐面的材质区，交界线跟随截面。
def rings_mat(*names):
    return ('rows',names)

def faces_mat(*names):
    """定义沿环向的切面材质。"""
    return ('cols',names)

# 为薄刃曲面放样，首尾两边均有开锋，最小厚度防止刃口断开。
def broadblade(name,levels,field='iron',edge='silver'):
    rings=[]
    for x,y,r,deep in levels:
        f=[(-1,0),(-.7,.39),(-.012,1),(.012,1),(.7,.39),(1,0),(.7,-.39),(.012,-1),(-.012,-1),(-.7,-.39)]
        rings.append([(x+r*i,y,deep*j) for i,j in f])
    loft(name,rings,faces_mat(edge,field,'silver',field,edge,edge,field,'silver',field,edge),15,1.4,edge)

# 沿主轴用一组截线雕出护兽、流云与羽甲。局部明度只在既有体积之上压出浅浮雕细节。
def sculpt(name,sections,m,n=18,k=2,vertical=False,power=.79,relief=0,bumps=(),quality=1.15):
    rings=[]
    a=2*pi*np.arange(n)/n
    side=np.sign(np.cos(a))*np.abs(np.cos(a))**power
    crown=np.sign(np.sin(a))*np.abs(np.sin(a))**power
    for s in path(sections,k):
        axis,lo,hi,rad=s[:4]
        other=(lo+hi)*.5+max(.6,(hi-lo)*.5)*side
        u,v=(other,np.full(n,axis)) if vertical else (np.full(n,axis),other)
        d=np.full(n,max(.7,rad))
        for cx,cy,rx,ry,h in bumps:
            d+=h*np.exp(-((u-cx)/rx)**2-((v-cy)/ry)**2)
        if relief:
            light=np.mean([sample(u+dx,v+dy)[:,:3].mean(1) for dx,dy in
                             [(0,0),(-2,0),(2,0),(0,-2),(0,2)]],axis=0)
            d+=relief*(light-.46)*np.minimum(1,d/14)
        rings.append(np.stack([u,v,(s[4] if len(s)>4 else 0)+np.maximum(.48,d)*crown],-1))
    loft(name,rings,m,65,quality,m)

# 刃首体积由内缘、磨口线和外缘共同决定，左右两面共享同一条实刃。
def crescent(name,profile,body,edge,fillet=None,flip=False,mid=512):
    rings=[]
    for y,x,b,r,depth in profile:
        assert x<b<r and depth>0,(name,x,b,r)
        w=b-x
        e=r-b
        half=[(x,.24),(x+.045*w,.53),(x+.22*w,.86),(x+.62*w,1),
              (x+.955*w,.69),(b,.61),(b+e*.87,.14),(r,.037)]
        D=[(2*mid-X if flip else X,y,max(.32,t*depth)) for X,t in half]
        rings.append(D+[(X,y,-d) for X,y,d in D[::-1]])
    lip=fillet if fillet else body
    mats=[lip,body,body,body,lip,edge,edge]
    loft(name,rings,faces_mat(*(mats+[edge]+mats[::-1]+[body])),31,1.35,edge)



# 物理材质基色采用 sRGB，后两项为粗糙度与金属度。
palette={
 'iron':(85,89,99,.35,.87),'black':(60,62,70,.38,.83),'graphite':(50,54,67,.36,.85),
 'steel':(158,165,175,.33,.88),'silver':(203,210,221,.255,.95),'rim':(218,220,223,.23,.91),
 'copper':(213,124,85,.305,.84),'copperD':(148,75,46,.37,.85),'gold':(233,161,73,.315,.86),
 'lightgold':(255,212,121,.27,.87),'gilt':(190,115,39,.32,.86),'antique':(139,80,34,.394,.79),
 'brass':(183,125,46,.33,.86),'bronze':(159,134,86,.345,.81),'bronzeD':(108,88,55,.383,.82),
 'scroll':(215,144,57,.34,.83),
 'wood':(116,66,39,.52,0),'woodD':(86,51,34,.56,0),'wrap':(48,46,50,.59,0),
 'tan':(122,65,36,.55,0),'brown':(116,63,36,.56,0),'wine':(132,33,36,.54,0),
 'bluecord':(39,57,90,.59,0),'rope':(45,37,34,.55,0),'rock':(86,86,92,.411,.8),
 'amber':(252,164,42,.29,.52),'lacquer':(169,21,29,.275,.63),'sun':(255,187,56,.29,.71),
 'ruby':(245,54,20,.275,.52),'red':(175,27,26,.305,.68),'ember':(255,72,8,.305,.46),
 'cream':(249,215,169,.26,.84),'blue':(72,96,126,.34,.76),'ice':(125,150,183,.29,.8),
 'azure':(127,195,248,.24,.43),'coal':(47,45,53,.39,.74),'violet':(78,79,95,.35,.79),
 'dark':(33,25,23,.49,.17),'tongue':(136,62,43,.51,.48),'ivory':(250,210,159,.32,.69)}
opticals={'amber':(248,119,17),'sun':(191,83,1),'ruby':(252,20,0),'ember':(255,54,3),'azure':(57,144,224)}
leathers={'wrap','tan','brown','wine','bluecord','rope'}

# 沿圆周周期相连的皮条、编绳或斜缠皮革。
def wrapping(key,u,v,length,circ,grain):
    strand=key=='bluecord'
    turns={'wrap':4.25,'tan':7.45,'wine':5.5,'rope':4.8,'bluecord':12.5,'brown':4.15}[key]
    if key=='tan':
        a=(u+turns*v)%1
        h=smooth(.0,.072,a)*(1-.45*a)
        lip=np.exp(-((a-.087)/.037)**2)
        rough=.62-.12*h
        return .6+.49*h+.21*lip+.085*grain,rough,1.42*h+.023*grain
    n=5 if strand else 2
    s=u*n-.19
    t=v*turns
    p=s+t
    q=s-t
    # 编绳采用两上两下，宽皮条在交叠边缘压出阴影。
    def ribbon(a,b,sign):
        d=np.abs((a+.5)%1-.5)*2
        lift=np.tanh(4.3*np.sin(pi*.5*(np.floor(a+.5)+b+.5)))
        return (.54+.43*sign*lift-.17*d*d)*(1-smooth(.81,1,d)),d
    hp,cp=ribbon(p,q,1)
    hq,cq=ribbon(q,p,-1)
    h=np.maximum(hp,hq)
    c=np.where(hp>hq,cp,cq)
    cord=np.where(hp>hq,p,q)
    lip=np.exp(-((c-.775)/.04)**2)
    tex=.68*grain+.32*np.sin(2*pi*cord*(11 if strand else 43))
    line=smooth(.67,.88,h)
    return .21+.74*h+.23*line+.54*lip+.17*tex,.78-.31*h+.038*tex,(1.52 if strand else 3.5)*h+.26*lip+.043*tex

# 在已展开的曲面上绘制锻纹、打磨方向及材质的微小起伏。
def draw(rect,uv,dim,fn):
    u,v=uv
    P,kind,ii,jj=fn(u,v)
    x,y,z=np.moveaxis(P,-1,0).astype('f')
    grain=rng.standard_normal(x.shape,dtype=np.float32)
    drift=np.sin(x*.032+y*.021+z*.016)+.6*np.sin(y*.071-x*.147+z*.05)
    brushing=np.sin(1.21*x+.48*y+3*drift)+.56*np.sin(x*1.74+y*.751)
    val=1+.035*drift+.023*brushing+.021*grain
    bump=.0054*brushing+.006*grain
    if isinstance(kind,tuple):
        mode,colors=kind
        ind=jj if mode=='rows' else ii
        kinds=list(dict.fromkeys(colors))
        grid=np.array([kinds.index(t) for t in colors])[ind]
        if KEY==7 and 'ice' in kinds:
            # 斜切开锋在刀槽之前结束，第一圈横向扫出完整的亮刃。
            grid[(jj==1)&np.isin(grid,[kinds.index('graphite'),kinds.index('blue')])]=kinds.index('ice')
            grid[jj==0]=kinds.index('silver')
    else:
        kinds=[kind]
        grid=None
    rgb=np.zeros((*x.shape,3),'f')
    gloss=np.empty_like(x)
    metal=np.empty_like(x)
    em=np.zeros_like(rgb)
    for idx,k in enumerate(kinds):
        mask=(grid==idx) if grid is not None else np.s_[:]
        if k.startswith('@'):
            # 将原画局部的釉色和刻线用于有起伏的分件，亮度压缩为可受光的固有色。
            key=k[1:]
            col=sample(x[mask],y[mask])
            ink=col[...,:3]*255
            lum=ink.mean(-1)
            default=np.array(palette[key][:3])
            good=col[...,3]>.60
            dye=ink*.78+default*.32
            dye=np.where(good[...,None],dye,default)
            rgb[mask]=dye*val[mask][...,None]
            gloss[mask]=.445-.115*lum/255
            metal[mask]=.635
            bump[mask]+=.155*np.where(good,lum/255,.53)
            continue
        r,g,b,rough,mt=palette[k]
        cval=val[mask]
        X,Y,Z=x[mask],y[mask],z[mask]
        U,V=u[mask],v[mask]
        G=grain[mask]
        if k in leathers:
            cval,rough,dis=wrapping(k,U,V,dim[1],dim[0],G)
            bump[mask]=dis
        if k in ('wood','woodD'):
            ph=2*pi*U
            curve=np.sin(.014*Y+np.sin(ph*6)*1.3)+np.sin(.006*Y+4*ph)
            grainlines=ph*26+curve*2.45+.86*np.sin(.03*Y-5*ph)
            w=np.sin(grainlines)+.65*np.sin(2.56*grainlines+.25*Y)+.43*np.sin(4.1*grainlines+curve)
            cval=1+.09*G+.115*w+.15*np.sin(6*ph+curve)+.057*np.sin(.093*Y+ph*12)
            bump[mask]=.052*w+.021*G
        if k in ('silver','steel','iron','ice','graphite','rim','cream','blue'):
            t=Y+.765*X
            sweep=.12*np.cos(t*.049)+.064*np.cos(t*.116)+.117*np.exp(-((np.sin(t*.024)+.68)/.31)**2)
            # 大块平面只留柔和锻纹，避免刀剑的亮纹在宽幅斧面上重复。
            if KEY in (3,4,6,8,9):sweep=.26*sweep
            cval=cval+sweep
            rough=rough-.154*sweep
            if k=='ice':
                cval*=.70
                rough+=.05
            if KEY==3 and k=='steel':
                cval*=.77+.11*np.sin((X-Y*.28)*.015)
                rough+=.045
            if k in ('silver','cream') and KEY in (3,4,6,8,9):
                mt=.71
                rough+=.030
                cval*=1.12
        if k in ('rock','red','coal'):
            a=.114*(Y+.22*X)+.67*np.sin(X*.045+Y*.011)+.37*np.sin(.022*X-.01*Y)
            bed=.08*np.sin(a)+.065*np.sin(3.3*a+.2*np.sin(Y))+.04*np.sin(7*a+X*.01)
            if k=='rock':
                phase=Y+.18*X+np.sin(.015*X+.022*Y)*9+np.sin(.05*X-.02*Y)*1.4
                bed=.55*bed+.04*np.sin(.94*phase)+.034*np.cos(.4*phase)+.042*np.sin(.05*phase+drift[mask])
                cval*=.81
            cval+=bed
            bump[mask]+=.34*bed
            if k=='red':
                # 朱红钢内的金霞沿月刃弯折。
                phase=Y-.47*np.abs(X-512)+12*np.sin(X*.046)+.035*Y
                wave=np.cos(.066*phase)
                shine=np.exp(-((wave-.65)/.19)**2)
                cval+=.15*wave
                rgb[mask]+=shine[...,None]*np.array([58,58,4])
                em[mask]=shine[...,None]*np.array([115,32,0])
        if k in ('iron','black','graphite','rock','steel','coal','blue'):
            cval*=1+.038*np.sin(X*.188+Z*.39+.08*drift[mask])
        if k in ('ice','coal') and KEY in (7,9):
            cold=k=='ice'
            s=sample(X,Y)[...,:3]
            if cold:
                local=(sample(X-4,Y)[...,1]+sample(X+4,Y)[...,1]+sample(X,Y+4)[...,1]+sample(X,Y-4)[...,1])/4
                vein=smooth(.021,.16,s[...,1]-local)*smooth(.065,.22,s[...,2]-s[...,0])
                vein*=smooth(.36,.70,s[...,1])*smooth(0.,45.,Y-205)
                rgb[mask]+=vein[...,None]*np.array([68,80,102])
                em[mask]=vein[...,None]*np.array([76,161,231])
            else:
                # 熔岩边缘为暗红热晕，中心细窄的金橙光带由原画色带定位。
                heat=smooth(.27,.86,s[...,0])*smooth(.18,.56,s[...,0]-s[...,2])
                core=smooth(.23,.69,s[...,1])*heat
                em[mask]=np.stack((heat*210+core*45,heat*34+core*139,core*31),-1)
                cval*=1-.55*heat
        if k=='scroll':
            # 从金属套筒的局部经纬坐标刻出反复勾连的卷纹。
            theta=2*pi*U*6
            dy=(V-.5)*2
            ribbon=np.abs(.28*np.sin(theta)-dy)
            lines=np.minimum(ribbon,abs(abs(dy)-.62))
            lozenge=np.abs(np.hypot(.45*np.cos(theta),dy+.32*np.sin(theta))-.185)
            groove=1-smooth(.02,.075,np.minimum(lines,lozenge))
            cval*=1-.53*groove
            bump[mask]-=.51*groove
        if k in opticals: em[mask]=opticals[k]
        rgb[mask]+=cval[...,None]*np.array([r,g,b],np.float32)
        gloss[mask]=rough+.011*G
        metal[mask]=mt
    # 高度导数取沿各自 UV 轴的真实方向，旋转岛同时调整切线分量。
    dy,dx=np.gradient(bump,max(.01,float(np.max(np.abs(np.diff(v,axis=0))))*dim[1]+float(np.max(np.abs(np.diff(u,axis=0))))*dim[0]),
                              max(.01,float(np.max(np.abs(np.diff(u,axis=1))))*dim[0]+float(np.max(np.abs(np.diff(v,axis=1))))*dim[1]))
    inv=127.5/np.sqrt(1+dx*dx+dy*dy)
    normal[rect]=np.clip(np.stack([128-dx*inv,128-dy*inv,128+inv],axis=-1),0,255)
    base[rect]=np.clip(rgb,2,255)
    orm[rect][...,1]=np.clip(255*gloss,30,254)
    orm[rect][...,2]=np.clip(255*metal,0,255)
    emission[rect]=np.clip(em,0,255)

# 使用排序后的矩形货架打包 UV 岛。矩形尺寸和扩边同步写入校验数据。
def pack():
    def layout(f):
        wh=[]
        for i,(size,fn) in enumerate(atlas):
            w,h=np.maximum(5,np.ceil(size*f).astype(int))
            wh.append((max(w,h)+8,min(w,h)+8,i,w<h))
        bins=[]
        boxes={}
        bottom=0
        for w,h,i,rotate in sorted(wh,key=lambda v:-v[1]):
            if w>N:return None
            b=next((row for row in bins if row[0]+w<=N and row[2]<=1.35*h),None)
            if b is None:
                if bottom+h>N: return None
                b=[0,bottom,h]
                bottom+=h
                bins.append(b)
            boxes[i]=(b[0]+4,b[1]+4,w-8,h-8,rotate)
            b[0]+=w
        return boxes
    lo,hi=0.,9.
    for _ in range(16):
        f=(lo+hi)*.5
        if layout(f):lo=f
        else:hi=f
    result=layout(lo)
    assert result,'atlas full'
    print('UV islands:',len(atlas),'density:',round(lo,3))
    return result

# 打包原生 2K 贴图。非颜色通道保留线性数据。
def image_map(name,src,data):
    im=bpy.data.images.new(NAME+'_'+name,width=N,height=N,alpha=False,is_data=data)
    rgba=np.ones((N,N,4),np.float32)
    rgba[:,:,:3]=src.astype('f')/255
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()
    return im

# 同一件所有部件共享材质和不重叠图集。
def finish():
    global base,orm,normal,emission
    boxes=pack()
    base,orm,normal,emission=[np.empty((N,N,3),np.uint8) for _ in range(4)]
    base[:]=(82,84,88)
    orm[:]=(255,95,222)
    normal[:]=(128,128,255)
    emission[:]=0
    for i,(dim,fn) in enumerate(atlas):
        x,y,w,h,rot=boxes[i]
        v,u=np.mgrid[-4:h+4,-4:w+4].astype('f')
        u=(u+.5)/w
        v=(v+.5)/h
        # 在边缘延伸真实纹理，窄面也不会采样到旁边的部件。
        uc=np.clip(u,0,1)
        vc=np.clip(v,0,1)
        draw(np.s_[y-4:y+h+4,x-4:x+w+4],(vc,1-uc) if rot else (uc,vc),dim,fn)
    mat=bpy.data.materials.new(NAME+' | PBR')
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    bsdf=nodes.get('Principled BSDF')
    bsdf.location=(140,260)
    nodes.get('Material Output').location=(510,260)
    for i,(title,arr) in enumerate([('Base',base),('ORM',orm),('Normal',normal),('Emission',emission)]):
        if i==3 and not np.any(arr):continue
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=image_map(title,arr,i in (1,2))
        tex.location=(-620,455-310*i)
        tex.label=title
        if i==0:link(tex.outputs[0],bsdf.inputs['Base Color'])
        if i==1:
            sep=nodes.new('ShaderNodeSeparateColor')
            sep.location=(-265,80)
            link(tex.outputs[0],sep.inputs['Color'])
            link(sep.outputs['Green'],bsdf.inputs['Roughness'])
            link(sep.outputs['Blue'],bsdf.inputs['Metallic'])
        if i==2:
            nm=nodes.new('ShaderNodeNormalMap')
            nm.location=(-265,-175)
            link(tex.outputs[0],nm.inputs['Color'])
            link(nm.outputs['Normal'],bsdf.inputs['Normal'])
        if i==3:
            link(tex.outputs[0],bsdf.inputs['Emission Color'])
            bsdf.inputs['Emission Strength'].default_value={6:.82,7:1.2,8:.72,9:2.3}.get(KEY,0.)
    del base,orm,normal,emission
    for i,(name,world,faces,layout,angle) in enumerate(geo):
        # 按截面绕序统一外法线，并用 Blender 网格检查交叉边。
        mesh=bpy.data.meshes.new('%02d %s'%(i+1,name))
        mesh.from_pydata(world.tolist(),[],faces)
        mesh.update()
        assert not mesh.validate(verbose=True),name
        layer=mesh.uv_layers.new(name='Atlas')
        coords=[]
        for cid,points in layout:
            x,y,w,h,rot=boxes[cid]
            for a,b in points:
                if rot:a,b=1-b,a
                coords.append(((x+a*w)/N,(y+b*h)/N))
        layer.uv.foreach_set('vector',np.array(coords,'f').ravel())
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges),name
        assert bm.calc_volume(signed=True)>0,name
        bm.to_mesh(mesh)
        bm.free()
        for f in mesh.polygons:f.use_smooth=True
        mesh.set_sharp_from_angle(angle=radians(angle))
        mesh.update()
        mesh.calc_tangents(uvmap='Atlas')
        mesh.materials.append(mat)
        ob=bpy.data.objects.new(mesh.name,mesh)
        parts.objects.link(ob)
        ob['item_id']=ID
    bpy.context.view_layer.update()



# 非对称主刃横向起拱，最下端收成向斧柄回勾的细长楔尖。
crescent('Inferno | hooked cutting horn',[
 (67,746,747,748,1.2),(100,730,750,773,8),(148,683,772,804,17),
 (182,615,783,821,24),(210,528,787,834,31),(236,421,786,843,39),
 (262,384,777,848,45),(325,374,777,850,49),(376,382,767,844,48),
 (418,414,754,833,42),(449,514,739,821,38),(462,562,731,815,36),
 (476,596,723,809,34),(496,610,712,797,31),(531,613,691,775,28),
 (558,609,671,754,23),(589,600,645,730,19),(621,587,621,697,15),
 (661,565,588,640,11),(686,549,570,596,7),(709,530,538,550,4),
 (721,517,518.5,521,1.1)],'coal','steel','violet')
# 背锥横截面由四条立棱构成，高低起伏的背甲承托后端。
spike=[(168,324,411,12),(209,287,421,32),(248,255,407,50),(285,228,386,57),
       (329,200,350,53),(367,186,303,44),(407,179,248,34),(453,176,212,22),
       (498,175,191,12),(551,180,182,1)]
sculpt('Armor piercing beak',spike,'graphite',6,2,True,1,quality=1.4)
panel("Black crest",[(252,283),(319,219),(403,133),(390,196),(433,223),(514,148),
    (511,185),(562,203),(688,159),(634,269),(566,426),(503,436),(395,438),
    (346,395),(298,373),(252,391)],49,"coal",9,'violet',quality=1.1)
# 黑铁芯、带回纹的护圈与红褐色皮革。
lathe("Dark iron haft",449,[(305,32),(562,32),(625,30),(685,26),(770,26),(838,23),(1320,23)],'black',24,.95)
for y,h in [(645,37),(816,61),(1296,52)]:
    lathe('Gilded scrollwork',449,[(y-h*.6,29),(y-h*.5,40),(y-h*.3,36),
                (y+h*.3,36),(y+h*.5,40),(y+h*.6,31)],'scroll',28,ang=32,quality=1.6)
    for s in (-1,1):band('Turned gilt edge',449,y+s*h*.43,41,8,'gold')
lathe('Grip | oxblood hide',449,[(841,31),(863,35),(1058,33),(1255,36),(1275,33)],
      'wine',24,.88,quality=1.55)
# 双侧三层收尖翼甲。金面单独起脊，乌金底座承重，翼间有实缝。
wings=[
 [(0,215,298,50),(68,222,291,60),(113,209,280,62),(167,191,256,50),(211,158,217,30),(236,121,131,3)],
 [(0,274,331,49),(90,282,348,56),(135,269,321,55),(187,250,297,46),(224,231,267,26),(251,198,203,2)],
 [(0,325,395,40),(90,343,413,51),(144,327,387,45),(192,306,352,34),(224,280,312,24),(239,269,273,2)]]
for sign in (-1,1):
    for j,rib in enumerate(wings):
        prof=[(449+sign*(x*.84+55),y,b,d) for x,y,b,d in rib]
        # 叠金嵌入底座，前后面各自有连续凸脊与雕纹。
        sculpt('Obsidian pinion '+str(j+1),[(x,y+6,b+7,d) for x,y,b,d in prof],
               'black',14,3)
        for side in [-1,1]:
            sculpt('Wing plate '+str(j+1),[(x,y,b-3,max(1,d*.47),side*(d*.86)) for x,y,b,d in prof],
                   '@gold',18,3,relief=6,quality=1.42)
# 下方层叠金甲与折角棱线。
for j in range(3):
    w=52+j*24
    y=610-j*52
    panel('Throat | gold tier',[(449-w,y-103),(449,y-85),(449+w,y-103),
         (449+w*.62,y-58),(449,y),(449-w*.62,y-58)],36+10*j,'@gilt',6,'gold',quality=1.3)
# 方形虎印的四周起两道金边，中间留深底。古铜眼窝和眼珠用立体配件。
plate=[(341,224),(555,224),(555,421),(341,421)]
die('Winged tiger | square seal',plate,[(-67,.88),(-73,.93),(-72,.968),(-63,1),(63,1),(72,.968),(73,.93),(67,.88)],'gold','@antique',quality=1.4)
# 下角折线回纹在印面两侧起伏，铜色凹底和抛光顶面分开。
for side in (-1,1):
    corner=[(449+side*x,y) for x,y in [(85,360),(77,360),(77,389),(53,389),
             (53,383),(65,383),(65,377),(45,377),(45,397),(85,397)]]
    panel('Key fret | seal',corner,72,'gold',1.9,ang=22,quality=1.45)
panel('Heat slot | bezel',[(385,416),(512,416),(503,439),(394,439)],62,'antique',4)
panel('Heat slot | core',[(396,422),(502,422),(499,433),(399,433)],65,'ember',2)
# 头骨、眉弓、鼻梁与口鼻垫的体积沿前后轴镜像，暗纹只细化局部表面。
face=[(239,431,468,76),(244,408,492,86),(252,383,512,94),(277,370,528,97),
      (300,366,534,96),(324,364,534,93),(354,374,526,91),
      (368,390,509,86),(382,411,488,85),(399,425,474,82),(404,436,461,75)]
anatomy=[(448,327,18,44,22),(448,341,21,13,21),(448,384,28,12,12)]
for sign in [-1,1]:
    anatomy.extend([(449+sign*34,281,30,12,15),(449+sign*34,303,18,10,-15),
          (449+sign*25,353,19,15,25),(449+sign*63,328,15,31,11)])
sculpt('Tiger | sculpted mask',face,'@gold',72,5,True,.41,23,anatomy,2.2)
for sign in [-1,1]:
    sculpt('Tiger | ear',[(239,449+sign*76-9,449+sign*76+9,79),
        (249,449+sign*74-16,449+sign*74+16,99),
        (270,449+sign*72-16,449+sign*72+16,97),
        (285,449+sign*69-9,449+sign*69+9,80)],'@gold',18,3,True,.72,9)
    disc('Tiger | socket',449+sign*34,303,[(-97,9),(-90,14),(90,14),(97,9)],'dark',16,.57)
    disc('Tiger | cinnabar gaze',449+sign*34,303,[(-101,3),(-98,8),(-93,9),(93,9),(98,8),(101,3)],'ruby',16,.68)
    disc('Tiger | pupil',449+sign*34,303,[(-102,1.3),(-100,1.9),(100,1.9),(102,1.3)],'dark',10,1.8)
# 六个向内扣合的锻金虎爪，锁住黑铁尾锥。
lathe('Black heel spike',449,[(1312,37),(1355,51),(1393,42),(1463,2)],'black',8,ang=28)
for i in range(6):
    a=i*pi/3
    x=449+38*sin(a)
    d=38*cos(a)
    lathe('Talons | knuckle',x,[(1321,9),(1336,21),(1357,20),(1364,13)],'gold',12,offset=d,ang=39)
    sweep('Talons | curved nail',[(449+44*sin(a),1343,44*cos(a),15),
          (449+57*sin(a),1367,57*cos(a),14),(449+55*sin(a),1394,55*cos(a),10),
          (449+40*sin(a),1415,40*cos(a),.75)],'gold',12,3)


# 生成网格，再根据完整的包围尺寸计算相机的取景范围。
finish()
points=np.vstack([v for _,v,*_ in geo])
dims=np.ptp(points,axis=0)
print(NAME,'XYZ',dims,'TRIS',sum(len(o.data.loop_triangles) for o in parts.objects))
assert abs(dims[2]-L)<.00005,(NAME,dims[2])
if WIDTH and KEY!=7:assert abs(dims[0]-WIDTH)<.00005,(NAME,dims[0])
mid=(points[:,2].max()+points[:,2].min())/2

# 用柔光箱控制剑脊的反光，两侧窄条灯单独勾勒真实开锋。
def area(name,loc,aim,size,length,power,color,roll=0):
    scale_light=L/.9625
    loc=Vector(loc)*scale_light
    aim=Vector(aim)*scale_light
    data=bpy.data.lights.new(name,'AREA')
    data.shape='RECTANGLE'
    data.size=size*scale_light
    data.size_y=length*scale_light
    data.energy=power*scale_light**2
    data.color=color
    ob=bpy.data.objects.new(name,data)
    studio.objects.link(ob)
    ob.location=loc
    ob.rotation_mode='QUATERNION'
    ob.rotation_quaternion=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y') @ Quaternion((0,0,1),radians(roll))
    ob.hide_set(True)


area("Key | satin",(-.47,-1.32,.54),(0,0,.4),.43,1.42,9.2,(1,.98,.936),-9)
area("Blade | left",(-1.1,-.73,.45),(0,0,.32),.12,1.72,3.3,(.90,.949,1))
area("Blade | right",(1.12,-.68,.44),(0,0,.36),.12,1.60,3.5,(.85,.94,1))
area("Sky | upper left",(-.65,.12,1.16),(0,0,.18),.8,1.4,8,(1,.944,.875))
area("Fill | cold",(1.15,-1.38,.78),(0,0,.2),.80,1.86,.95,(.74,.845,1.0))
area("Rim | back",(.35,.89,.24),(0,0,.18),.28,1.82,6.8,(.82,.90,1))
area("Base | lower left",(-.59,-.23,-.75),(0,0,0),.65,.46,.78,(.95,.97,1.0))
area("Guard | silver edge",(.43,.33,1.56),(0,0,.11),.34,.95,5.4,(.96,.987,1))
area("Guard | reverse",(-.57,-.73,-.52),(0,0,.05),.4,.55,1.75,(.84,.925,1))
area("Polish | edge",(-1.32,-.38,.38),(0,0,.39),.135,1.37,4.9,(.90,.96,1))
area("Steel | narrow",(-.14,-1.41,.6),(0,0,.36),.035,1.8,1,(1,.99,.98))
area("Metal | broad",(.32,-1.66,.45),(0,0,.49),.67,1.75,2,(.8,.91,1))
area("Scroll | high",(.45,-.33,1.38),(0,0,.58),.74,.68,3.4,(1,.91,.79))
# 摄影棚环境使用相机独立的深灰背景，以免底色影响钢材反射。
world = bpy.data.worlds.new('Slate  |  Soft horizon')
scene.world=world
wn=world.node_tree.nodes
link=world.node_tree.links.new
env=wn.get("Background")
env.inputs['Color'].default_value=(.115,.134,.163,1)
env.inputs['Strength'].default_value=.43
env.location=(0,280)
path=wn.new("ShaderNodeLightPath")
path.location=(-235,600)
coords=wn.new('ShaderNodeTexCoord')
coords.location=(-780,-60)
distance=wn.new('ShaderNodeVectorMath')
distance.operation='DISTANCE'
distance.inputs[1].default_value=(.40,.52,0)
distance.location=(-555,-60)
link(coords.outputs['Window'],distance.inputs[0])
shades=wn.new('ShaderNodeValToRGB')
shades.location=(-340,-60)
shades.color_ramp.elements[0].color=(.108,.125,.155,1)
shades.color_ramp.elements[1].color=(.008,.012,.019,1)
shades.color_ramp.elements[1].position=.75
link(distance.outputs['Value'],shades.inputs[0])
bg=wn.new("ShaderNodeBackground")
bg.location=(0,10)
link(shades.outputs['Color'],bg.inputs[0])
mix=wn.new("ShaderNodeMixShader")
mix.location=(240,220)
link(path.outputs['Is Camera Ray'],mix.inputs[0])
link(env.outputs[0],mix.inputs[1])
link(bg.outputs[0],mix.inputs[2])
wn.get('World Output').location=(480,220)
link(mix.outputs[0],wn.get('World Output').inputs['Surface'])


# 以摄影机投影后的边界留出画框。细节镜头锁定到原画识别部位。
def camera(name,yaw,pitch,roll,aspect,detail=None,fit=.875):
    data=bpy.data.cameras.new(name)
    data.type='ORTHO'
    data.clip_start=.005
    data.clip_end=20
    cam=bpy.data.objects.new(name,data)
    studio.objects.link(cam)
    a,e=radians(yaw),radians(pitch)
    direction=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.rotation_mode='QUATERNION'
    rot=(-direction).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
    cam.rotation_quaternion=rot
    if detail:
        x,y,width=detail
        focus=Vector(((x-ox)*sx,0,(oy-y)*sz))
        span=width*sz
    else:
        pos=points@np.array(rot.to_matrix())
        focus=rot@Vector((pos.max(0)+pos.min(0))/2)
        extent=np.ptp(pos,0)
        span=max(extent[0]*max(1,1/aspect),extent[1]*max(1,aspect))/fit
    data.ortho_scale=span
    cam.location=focus+direction*4
    cam.hide_set(True)
    return cam

front=camera('02  Front',0,0,0,2/3,fit=.89)
sidecam=camera('03  Side',90,0,0,.48,fit=.89)
hero=camera('01  Studio',22 if KEY!=5 else 28,-12,60,1.5)
detail=camera('04  Signature',-16,12,8,4/3,FOCUS)
handle=camera('05  Grip',23,-10,62,1.5,GRIPDETAIL)
spin=camera('06  Turntable',0,0,0,2/3,(ox,(top+bot)*.5,(bot-top)/.89))
scene.render.engine='CYCLES'
scene.cycles.samples=96
scene.cycles.use_denoising=True
scene.cycles.preview_samples=24
scene.cycles.max_bounces=3
scene.cycles.sample_clamp_indirect=3.
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_percentage=100
scene.render.filter_size=1.1
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.camera=hero
scene.render.resolution_x=2160
scene.render.resolution_y=1440
scene.render.filepath='//Studio.png'
for obj in parts.objects:obj.select_set(True)
bpy.context.view_layer.objects.active=parts.objects[0]
bpy.context.view_layer.update()
for area_ui in bpy.context.screen.areas:
    if area_ui.type=='VIEW_3D':
        viewport=area_ui.spaces.active
        viewport.overlay.show_overlays=False
        viewport.clip_start=.001
        viewport.clip_end=50
        viewport.shading.type='MATERIAL'
        viewport.shading.studio_light='studio.exr'
        viewport.shading.studiolight_background_alpha=0
        viewport.shading.studiolight_intensity=1.25
        view=viewport.region_3d
        view.view_perspective='ORTHO'
        view.view_location=hero.location+hero.rotation_quaternion@Vector((0,0,-4))
        view.view_rotation=hero.rotation_quaternion
        view.view_distance=hero.data.ortho_scale*1.02
script=bpy.data.texts.new('Source - Build.py')
script.write(Path(__file__).read_text(encoding='utf-8'))
bpy.ops.export_scene.gltf(filepath=str(out/(NAME+'.glb')),export_format='GLB',use_selection=True,
        export_animations=False,export_tangents=True,export_yup=True,export_extras=True,
        export_image_format='AUTO',export_cameras=False,export_lights=False)
for obj in parts.objects:obj.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(out/(NAME+'.blend')),compress=True,check_existing=False)

