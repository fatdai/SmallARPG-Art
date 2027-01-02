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


