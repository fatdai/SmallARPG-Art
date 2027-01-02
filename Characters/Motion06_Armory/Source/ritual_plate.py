"""渲染同尺九器陈列板，原点仍在握心。使用独立临时场景，保留所有设计源。"""
import sys,bpy,math
from pathlib import Path
from mathutils import Vector
from math import tau,pi,sin,cos
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ROOT
import craft,instruments

def material(name,shade,emit=0):
    """底色与铭牌是陈列用材质，不接入武器。"""
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    n=m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value=(*shade,1)
    n.inputs['Roughness'].default_value=.84
    if emit:n.inputs['Emission Color'].default_value=(*shade,1);n.inputs['Emission Strength'].default_value=emit
    return m


def piece(name,points,faces,mat):
    """制作背景和细边。"""
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    obj=bpy.data.objects.new(name,mesh)
    mesh.materials.append(mat);bpy.context.scene.collection.objects.link(obj)
    return obj


def rule(x,z,w,h,ma):
    """使用局部几何作为分割线。"""
    piece('金线',[(x+u*w,-.228,z+v*h)for u,v in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]],[(3,2,1,0)],ma)


def text(value,x,z,font,size,color):
    """使用本机中文字体绘制正向可读的器名。"""
    word=bpy.data.curves.new(value,'FONT')
    word.body=value;word.font=font;word.size=size
    word.align_x='CENTER';word.align_y='CENTER'
    word.materials.append(color)
    o=bpy.data.objects.new(value,word);bpy.context.scene.collection.objects.link(o)
    o.location=(x,.24,z);o.rotation_euler=(pi/2,0,pi)
    o.visible_shadow=False


def plate():
    """固定相机、尺寸与灯光，便于审核九件的差别。"""
    s=bpy.context.scene
    for col in s.collection.children:
        if not col.name.startswith(('06 ','07 ')):col.hide_render=True
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for v in prefs.devices:v.use=v.type=='OPTIX'
    if any(v.use for v in prefs.devices):s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
    s.cycles.samples=18;s.cycles.max_bounces=3;s.cycles.use_denoising=True
    s.render.resolution_x=1840;s.render.resolution_y=2180;s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
    s.render.image_settings.color_mode='RGB'
    background=material('夜蓝',(.008,.016,.027))
    outline=material('描线',(.065,.078,.082))
    amber=material('金泥',(.57,.344,.14),.61)
    ink=material('米白',(.83,.78,.61),.56)
    font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf')
    sans=bpy.data.fonts.load('C:/Windows/Fonts/msyh.ttc')
    mats=craft.palette()
    piece('帷幕',[(-3,-.236,-3),(-3,-.236,4),(3,-.236,4),(3,-.236,-3)],[(0,1,2,3)],background)
    rule(0,2.343,2.18,.002,amber)
    for h in [.565,1.454]:rule(0,h,2.16,.0015,outline)
    text('道  门  九  器',0,2.492,font,.138,ink)
    text('断 钟 古 道',.857,2.468,sans,.052,amber)
    text('MOTION 06    /    03',-.887,2.468,sans,.044,amber)
    tags=['T1   普通','T1   青囊','T2   普通','T2   灵鹤','T3   普通','T3   玄龟','T4   普通','T5   普通','T5   太虚']
    for i,name in enumerate(instruments.NAMES):
        mesh=instruments.make_mesh(mats,i)
        item=bpy.data.objects.new(name,mesh)
        s.collection.objects.link(item)
        item.rotation_euler.z=.20 if i not in (2,6,8) else -.23
        verts=[item.rotation_euler.to_matrix()@v.co for v in mesh.vertices]
        center=(max(v.x for v in verts)+min(v.x for v in verts))*.5
        mid=(max(v.z for v in verts)+min(v.z for v in verts))*.5
        x=.756*(1-i%3);z=1.97-.88*(i//3)
        item.location=(x-center,0,z-mid)
        text(name,x,z-.389,sans,.064,ink)
        text(tags[i],x,z-.45,sans,.036,amber)
        # 单层细环为尺度参照，外径 58 厘米。
        pts=[(x+r*sin(t),-.23,z+r*cos(t)) for r in (.29,.2918) for t in [j*tau/160 for j in range(160)]]
        piece('尺度',pts,[(j,(j+1)%160,(j+1)%160+160,j+160) for j in range(160)],outline)
    s.camera.location=(0,6,1.158);s.camera.rotation_euler=(pi/2,0,pi)
    s.camera.data.ortho_scale=3.01
    s.render.filepath=str(Path(sys.argv[sys.argv.index('--')+1]).resolve())
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    plate()
