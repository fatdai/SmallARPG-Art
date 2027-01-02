"""曲面裁片、镶边与浮雕。人物正面 +Y，兵器长轴 +Z。"""
from math import sin,cos,pi
from mathutils import Vector
import tailor

# 基色与材质区分。深色块承担造型，较亮的织边引出剪影。
COLORS={
    'ocher':'b28145','straw':'eed3a2','walnut':'74472e','umber':'493329','bark':'906347',
    'azure':'31537a','fir':'263d34','verdant':'3b5943','basalt':'363a40','blued':'242937',
    'dull':'615d53','tin':'868893','silver':'cbd4dc','ice':'c9e3fc','frost':'96b6e2',
    'water':'587ea6','snow':'e4eff5','ink':'151a2d','nacre':'fff4d7','bronzesilk':'bc8854',
    'cinder':'943c29','cochineal':'ba4134','rust':'612922','coalred':'451c26',
    'violet':'634489','purple':'3b2c58','plum':'271831','night':'271f39','amethyst':'ac6aaa',
    'copper':'ce8150','sky':'7dd6ff','indigo':'393c78','crystal':'b784ef','pink':'f8c1fb',
    'whitejade':'abcdba','moss':'728975','sage':'9daf8f','tea':'596e50','leaf':'659841',
    'bone':'e4d6b5','chalk':'f7e5cd','cloud':'e9dfc5','deepgreen':'163c43','bluejade':'286270',
    'sealred':'c93421','umberred':'761f20','rose':'b82543','saffron':'cc8335','fur':'b87036',
    'ambergold':'b48641','jade':'357966','agate':'162f30','twine':'8d6b43','medal':'ddb670'
}


def palette():
    """共享试衣台光照和着色，添加不同锻材、丝缎与玉色。"""
    for tag,col in COLORS.items():
        metal=tag in ('basalt','blued','dull','tin','silver','ambergold','copper','medal')
        stone=tag in ('whitejade','jade','agate','pink','sky','ice','crystal')
        tailor.PALETTE[tag]=(col,.77 if metal else .12 if stone else 0,.34 if metal else .22 if stone else .68)
    m=tailor.materials()
    for key in ('sky','crystal','pink'):
        bs=m[key].node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=m[key].diffuse_color
        bs.inputs['Emission Strength'].default_value=.46
    return m


def line(p,coords,width,mat,n=5):
    """圆截面金线和镶边。"""
    p.cord(coords,width,mat,n)


def emboss(p,outline,mat,edge=None,depth=.006,axis=(0,1,0)):
    """为轮廓做带倒角的镶片，原始外周为中层。"""
    vs=list(map(Vector,outline))
    c=sum(vs,Vector((0,0,0)))/len(vs)
    d=Vector(axis)*depth
    p.loft([[c+(v-c)*radius+z*d for v in vs]for z,radius in [(-1,.92),(-.46,1),(.35,1),(.92,.85)]],
           lambda j,k:edge if j==1 and edge else mat,caps=True,smooth=False)


def drop(p,a,b,radius,mat,n=8):
    """由粗转尖的线形角、喙和叶脉。"""
    a,b=Vector(a),Vector(b)
    line(p,[a.lerp(b,t) for t in (0,.24,.51,.77,1)],lambda t:radius*(1-.96*t),mat,n)


def gem(p,c,rx,rz,color,rim='gold',sides=6,depth=.016):
    """棱面珠宝及外侧金属镶口，正面朝向 +Y。"""
    x,y,z=c
    rings=[]
    for h,f in [(-.65,.84),(0,1),(.19,.94),(.2,.78),(.66,.67),(1,.26)]:
        rings.append([(x+rx*f*sin(2*pi*i/sides),y+depth*h,z+rz*f*cos(2*pi*i/sides)) for i in range(sides)])
    p.loft(rings,lambda j,i:rim if j<3 else color,caps=True,smooth=False)


def leaf(p,a,b,width,mat,accent,normal=(0,1,0),bend=0):
    """中脊两侧分别收面，根至梢沿弧线抬升。"""
    a,b=Vector(a),Vector(b)
    d=b-a
    n=Vector(normal).normalized()
    across=n.cross(d).normalized()
    n=d.cross(across).normalized()
    rings=[]
    for t in (0,.16,.39,.64,.84,1):
        mid=a+d*t+across*bend*sin(pi*t)
        w=width*(.02 if t==1 else .25 if t==0 else sin(pi*t)**.8)
        rings.append([mid+across*(w*k)+n*h*w for k,h in [(-1,0),(-.8,.11),(0,.29),(.8,.11),(1,0),(0,-.19)]])
    p.loft(rings,lambda j,i:accent if i in (0,3) else mat,caps=True)
    line(p,[row[2] for row in rings],lambda t:max(.0003,width*.07*(1-.78*t)),accent,4)


def disk(p,c,rx,rz,wire,mat,n=20):
    """垂直的闭合圆环。"""
    x,y,z=c
    p.cord([(x+rx*cos(2*pi*i/n),y,z+rz*sin(2*pi*i/n)) for i in range(n)],wire,mat,6,True)
