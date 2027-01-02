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

