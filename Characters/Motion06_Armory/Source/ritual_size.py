"""道门九器 04。按器型修改器首的体量，保留原握柄和同一手势。"""
from pathlib import Path
import sys, json, math
import numpy as np
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from catalog import ROOT
import instruments

# 器首宽、厚、纵向增长率，装配绕柄角、上端倾角。以米计，掌心上下 65 mm 内原样保留。
PROFILES=[
    (2.04,1.75,1.90,-38,0),   # 敕令
    (1.78,1.58,1.74,0,16),     # 药葫芦
    (1.94,1.72,1.76,-44,0),   # 拂尘
    (1.67,1.53,1.70,-31,13),  # 鹤扇
    (1.96,1.68,1.78,-38,0),   # 如意
    (1.84,1.60,1.84,-40,10),   # 龟镜
    (1.60,1.47,1.30,-45,-15),  # 雷铃
    (1.70,1.59,1.61,0,15),    # 七星灯
    (1.70,1.46,1.68,-31,11),  # 阴阳仪
]


def roll(degrees):
    """把装配空间转回独立模型的器面坐标。"""
    a=math.radians(degrees)
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])


def vertices(part):
    """读出绑定空间或形态键坐标。"""
    p=np.empty((len(part),3),dtype='f4')
    part.foreach_get('co',p.ravel())
    return p.astype('f8')


def shape(p,idx,equipped):
    """掌心保持原截面，变宽从握柄压箍以外开始；钟腹位于握点下方。"""
    sx,sy,sz,new_roll,tilt=PROFILES[idx]
    mount=roll(instruments.ROLL[idx])
    if not equipped:
        # 独立源沿用 03 握柄轴向。新旧器面相对握柄的夹角差存入几何。
        result=shape(p@mount.T,idx,True)@mount
        hold=np.abs(p[:,2])<=.065
        result[hold]=p[hold]
        return result
    local=p@mount
    z=local[:,2].copy()
    a=np.abs(z) if idx==6 else z
    if idx==6:sz=np.where(z>0,1.86,sz)
    t=np.clip((a-.065)/.048,0,1)
    t=t*t*(3-2*t)
    local[:,0]*=1+(sx-1)*t
    local[:,1]*=1+(sy-1)*t
    local[:,2]+=np.sign(z)*np.maximum(0,a-.065)*(sz-1)
    # 在柄端形成轻微仰角。独立源和装配源采用同一几何。
    pos=local@roll(new_roll).T
    if idx==6:
        # 铃体悬于握柄下，错开袖缘，饰冠保持与原轴一致。
        pivot=np.array([0.,0.,-.065])
        c,s=math.cos(math.radians(14)),math.sin(math.radians(14))
        ry=np.array([[c,0,-s],[0,1,0],[s,0,c]])
        c,s=math.cos(math.radians(tilt)),math.sin(math.radians(tilt))
        rx=np.array([[1,0,0],[0,c,-s],[0,s,c]])
        pos+=((pos-pivot)@(ry@rx).T+pivot-pos)*(t*(z<0))[:,None]
        # 缩短柄下连接段，铃口、铃舌和外圈整体避开起势时的袍边。
        u=np.clip((-pos[:,2]-.065)/.06,0,1)
        pos+=(u*u*(3-2*u))[:,None]*np.array([0.,-.006,.017])
    elif tilt:
        pitch=np.radians(tilt)*t
        c,s=np.cos(pitch),np.sin(pitch)
        h=np.sign(z)*.065
        y=pos[:,1].copy()
        dz=pos[:,2]-h
        pos[:,1]=c*y-s*dz
        pos[:,2]=h+s*y+c*dz
    pos[t==0]=p[t==0]
    return pos


def resize(mesh,idx,equipped=False):
    """每个形态键使用同一裁切线，拂尘、灯焰和双鱼保留原动作时点。"""
    basis=vertices(mesh.vertices)
    raw=shape(basis,idx,equipped)
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            value=shape(vertices(key.data),idx,equipped)
            key.data.foreach_set('co',value.astype('f4').ravel())
    mesh.vertices.foreach_set('co',raw.astype('f4').ravel())
    mesh.update()
    hold=np.abs(basis[:,2])<=.065
    assert np.array_equal(vertices(mesh.vertices)[hold],basis[hold])
    return dict(grip_vertices=int(hold.sum()),base_mm=np.round(np.ptp(basis,axis=0)*1000,1).tolist(),
                current_mm=np.round(np.ptp(raw,axis=0)*1000,1).tolist())


def assemble(path):
    """只调整 19–27 号几何，使用原有骨架、相机、材质和动作。"""
    sc=bpy.context.scene
    assert sc.frame_end==709
    assert Path(bpy.data.filepath).resolve()==(ROOT/'Motion06_Armory_v03.blend').resolve()
    assert path.resolve()!=Path(bpy.data.filepath).resolve()
    summary={}
    for i,label in enumerate(instruments.NAMES):
        obj,=[o for o in sc.objects if o.get('arm_id')==19+i]
        assert obj.name==label
        summary[label]=resize(obj.data,i,True)
    sc.name='断钟古道 · 九器放大试装 04'
    sc['scale_review']=json.dumps(summary,ensure_ascii=False)
    bpy.data.texts.new('000 · 器型 04').write('沿用 03 版时序、骨架与挂点。19–27 号改为加大器首的试装版本。打开演武场可切回原尺寸。')
    sc.frame_set(591)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,copy=True)
    print('GRIP VERIFIED',sum(v['grip_vertices'] for v in summary.values()))


def web(path):
    """只发布 04 法器网格，动作、相机、人和其他 18 件兵器继续共用原资源。"""
    import pack
    sc=bpy.context.scene
    assert 'scale_review' in sc
    tools=[]
    names=next(o for o in sc.objects if o.type=='ARMATURE').data.bones.keys()
    for n,title in enumerate(instruments.NAMES):
        obj,=[o for o in sc.objects if o.get('arm_id')==19+n]
        rec=pack.group([obj],names,'weapon')
        rec.update(name=title,id=obj['item_id'],kind='道士法器',category=instruments.TYPES[n])
        tools.append(rec)
    path.write_text('const REGALIA='+json.dumps(tools,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if '--web' in args:web(Path(args[0]))
    else:assemble(Path(args[0]))
