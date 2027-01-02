"""战神战甲的双幅披风。按 Motion06 试衣母版的 T 姿和 50 fps 展示时间轴制作。"""
from math import cos, sin, pi
from bisect import bisect_right
import bpy
from mathutils import Vector


def _ease(a, b, u):
    """让相邻骨骼的影响平滑交接。"""
    x = min(1., max(0., (u - a) / (b - a)))
    return x * x * (3 - 2 * x)


def _outer(u, t, side):
    """从颈肩收口向下放量，做出三道纵褶和下摆的反卷。"""
    fan = _ease(.06, 1., t)
    gap = .004 + .046 * _ease(.23, 1., t)
    span = .165 + .079 * _ease(0., .40, t) + .173 * fan
    x = gap + (span - gap) * u
    x += .012 * sin(2*pi*u) * t + .010 * sin(3*pi*u) * t*t
    fold = .63*cos(4*pi*u - .7*t) + .35*cos(7*pi*u + .8*t)
    width = .007 + .014 * _ease(0., .3, t) + .041 * fan
    y = -.125 - .071 * _ease(0., .124, t) - .127 * t - .095 * t*t
    y -= width * fold + (.031 + .057*fan) * (1 - u*u)
    y -= .030 * (1 - _ease(.04,.18,t)) * (1 - u*u)
    y += .062 * _ease(.82, 1., u) * fan
    top = 1.455 - .051 * (1 - u*u)
    hem = .335 - .142 * _ease(.27, .633, u) + .219 * _ease(.68, .98, u)
    hem += .016 * sin(pi*3*u + side*.35)
    z = top*(1 - t) + .237*t + (hem - .237)*t**3
    return Vector((side * x, y, z))


def _lining(u, t):
    """分衩内有一幅比外片更长的风琴褶，不会从背面直透双腿。"""
    width = .036 + .063 * _ease(.06, .47, t) + .193 * _ease(.41, 1., t)
    x = (u*2 - 1) * width
    y = -.187 - .029 * _ease(0., .14, t) - .124*t - .023*t*t
    y -= (.003 + .024*t*t) * cos(10*pi*u)
    return Vector((x, y, 1.314 - 1.121*t + (.008*cos(10*pi*u) + .014*cos(4*pi*u))*t**3))


def _collar(u, t):
    """围领沿后肩落成弧形，堆叠两层布褶。"""
    q = 2*u - 1
    if t < 0:
        edge = _collar(u,0.)
        neck = Vector((q*.133,-.143 + .032*q**4,1.459 + .003*q*q))
        p = edge.lerp(neck,-t)
        p.z += .005*sin(-t*pi)*(.7 + .3*cos(7*pi*u))
        return p
    if t > 1:
        edge = _collar(u,1.)
        under = Vector((q*.158,-.199 + .056*q*q,1.361+.052*q*q))
        p = edge.lerp(under,t-1.)
        p.z -= .007*sin((t-1.)*pi)
        return p
    x = q * (.146 + .018*t)
    y = -.147 + .030*q*q - .038*t - (.023 + .019*sin(3*pi*t)) * (1 - .24*q*q)
    y -= .041 * (1 - q*q)
    z = 1.481 - .042*(1 - q*q) - .084*t
    return Vector((x, y, z))


def _billow(co, t):
    """按布料离领口的距离分配横摆、掀起和余波，锁住肩部。"""
    x, y, z = co
    free = _ease(.13, .98, t)
    trail = _ease(.14, .71, t)
    return (
        Vector((.155*free, -.048*x*trail, .032*x*free)),
        Vector((.044*free, -.103*trail - .195*t*t, .211*t*t*t)),
        Vector((-.048*free, .080*free - .038*x*free, .063*free*(.5 + x))),
    )


# 修形挂在披风数据上。待机 1–160 帧，攻击 161–200 帧，末帧静止位置接回第一帧。
_CURVES = (
    ('拂风 · 横摆', [(1,0), (39,.105), (83,0), (121,-.105), (161,0),
                     (168,.38), (171,.21), (176,-.9), (179,-.65), (185,.87), (191,.25), (196,-.19), (200,0)]),
    ('下劈 · 扬起', [(1,0), (51,.036), (91,0), (131,.035), (161,0),
                     (170,.11), (175,.4), (181,1), (185,.91), (192,.14), (196,.02), (200,0)]),
    ('收势 · 回浪', [(1,0), (161,0), (169,.48), (174,.12), (179,0),
                     (184,.12), (191,.85), (196,.33), (200,0)]),
)


def _brocade(red):
    """在红布副本上以 UV 做菱花暗纹，随布褶变形，无外部贴图依赖。"""
    mat = red.copy()
    mat.name = '战神 · 绯云提花'
    nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    color = bs.inputs['Base Color']
    thread = nt.nodes.new('ShaderNodeMixRGB')
    thread.location = (-180,330)
    thread.blend_type = 'MULTIPLY'
    thread.inputs[0].default_value = 1
    if color.is_linked:
        nt.links.new(color.links[0].from_socket, thread.inputs[1])
    else:
        thread.inputs[1].default_value = color.default_value
    nt.links.new(thread.outputs[0], color)
    uv = nt.nodes.new('ShaderNodeTexCoord')
    uv.location = (-2150,680)
    axes = nt.nodes.new('ShaderNodeSeparateXYZ')
    axes.location = (-1950,680)
    nt.links.new(uv.outputs['UV'], axes.inputs[0])

    def wave(op, pos, *args):
        """建立织纹用的标量运算节点。"""
        node = nt.nodes.new('ShaderNodeMath')
        node.operation = op
        node.location = pos
        for socket, arg in zip(node.inputs,args):
            if isinstance(arg,float):
                socket.default_value = arg
            else:
                nt.links.new(arg,socket)
        return node.outputs[0]

    u = wave('MULTIPLY',(-1760,770),axes.outputs[0],7*pi)
    v = wave('MULTIPLY',(-1760,530),axes.outputs[1],26*pi)
    warp = wave('SINE',(-1560,770),u)
    weft = wave('SINE',(-1560,530),v)
    lozenge = wave('MULTIPLY',(-1360,690),warp,weft)
    motif = wave('ABSOLUTE',(-1160,690),lozenge)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-895,620)
    cr = ramp.color_ramp
    cr.elements.remove(cr.elements[-1])
    for i, (at,value) in enumerate(((0,.69),(.15,.58),(.22,.96),(.27,.60),
                                   (.65,.73),(.7,1.04),(.77,.62),(.95,.88),(1.,.66))):
        e = cr.elements.new(at) if i else cr.elements[0]
        e.color = (value, value*.92, value*.88, 1.)
    nt.links.new(motif,ramp.inputs[0])
    nt.links.new(ramp.outputs[0],thread.inputs[2])
    return mat


def build(rig, collection, mats):
    """在指定集合创建带骨骼蒙皮、滚边与刺绣的战神披风，返回单一网格。"""
    cloth = _Mantle()
    cloth.panel(_lining, [i / 32 for i in range(33)], [j / 22 for j in range(23)], 'lining')
    for side in (-1, 1):
        cloth.wing(side)
        cloth.strap(side)
    cloth.panel(_collar, [i / 32 for i in range(33)], [-1.,-.8,-.5,-.2,-.1] +
                [j / 15 for j in range(16)] + [1.12,1.35,1.63,2.], 'collar')
    return cloth.bind(rig, collection, mats)


class _Mantle:
    """共用一张带蒙皮的网格，纹样从布面插值，跟随大褶起伏。"""
    tones = ('red', 'ruby', 'trim', 'gold', 'braid', 'brocade')

    def __init__(self):
        """累计各裁片、缝边和绣线的数据。"""
        self.xyz, self.uv, self.depth = [], [], []
        self.faces, self.styles = [], []

    def vertex(self, co, u, t, depth):
        """记录纹理位置与从后颈到下摆的归一化距离。"""
        self.xyz.append(co)
        self.uv.append((u, 1-t))
        self.depth.append(depth)
        return len(self.xyz)-1

    def quad(self, ids, tone, flip=False):
        """让披风正面法线朝后，迎合母版的 +Y 前向。"""
        self.faces.append(ids[::-1] if flip else ids)
        self.styles.append(self.tones.index(tone))

    def panel(self, field, us, ts, kind, side=1):
        """裁片边缘直接织入金色双线，不额外叠放平面。"""
        grid = []
        for j, t in enumerate(ts):
            row = []
            grid.append(row)
            for i, u in enumerate(us):
                row.append(self.vertex(field(u, t), u, t, 0. if kind == 'collar' else t))
                if not i or not j:
                    continue
                tone = 'red'
                if kind == 'wing':
                    tone = 'brocade'
                    edge = min(i-1, len(us)-1-i, len(ts)-1-j)
                    if edge < 4:
                        tone = ('trim', 'gold', 'red', 'braid')[edge]
                if kind == 'collar' and j in (6, 8, 15, 20):
                    tone = 'ruby' if j != 6 else 'trim'
                self.quad((grid[j-1][i-1], row[i-1], row[i], grid[j-1][i]), tone, side < 0)
        return grid

    def strap(self, side):
        """锁骨上搭一道有厚度的折布，从后肩围领穿至胸甲沿下。"""
        path = [(.134,-.163,1.389),(.134,-.152,1.418),(.135,-.137,1.439),
                (.137,-.114,1.464),(.137,-.085,1.480),(.137,-.044,1.488),
                (.137,-.010,1.488),(.136,.028,1.480),(.135,.060,1.464),
                (.133,.086,1.443),(.131,.107,1.418),(.130,.119,1.399),
                (.130,.121,1.390),(.130,.118,1.385),(.130,.113,1.381)]
        pleats = [(-1,-.011),(-1,-.001),(-.95,.004),(-.83,.007),(-.76,.007),
                  (-.6,.004),(-.44,.009),(-.3,.009),(-.14,.003),(0,.006),(.22,.009),
                  (.38,.007),(.52,.003),(.68,.006),(.76,.007),(.88,.004),(1,-.004),(1,-.013)]
        rows = []
        for j,(x,y,z) in enumerate(path):
            a = Vector(path[max(j-1,0)])
            b = Vector(path[min(j+1,len(path)-1)])
            normal = Vector((0, a.z-b.z, b.y-a.y)).normalized()
            row = []
            rows.append(row)
            w = .022 + .003 * cos(j*pi/7)
            for i,(u,h) in enumerate(pleats):
                p = Vector((side*(x+u*w),y,z-.007*u)) + normal*h
                row.append(self.vertex(p, u*.5+.5, j/14, 0))
                if i and j:
                    tone = 'braid' if i in (3,15) else 'ruby' if i in (4,8) else 'red'
                    self.quad((rows[-2][i-1],rows[-2][i],row[i],row[i-1]),tone,side<0)

    def wing(self, side):
        """同一套对称云纹沿左右两幅下摆和开衩上行。"""
        us = [0, .011, .028, .041, .049] + [i/24 for i in range(2,23)] + [.951,.959,.972,.989,1]
        ts = [0,.023,.046,.071] + [i/30 for i in range(3,29)] + [.977,.985,.99,.996,1]
        grid = self.panel(lambda u,t: _outer(u,t,side), us, ts, 'wing', side)

        def stitch(u, t, layer):
            """在实际褶面求绣线位置，限制悬浮及穿帮。"""
            i, j = bisect_right(us,u)-1, bisect_right(ts,t)-1
            h = (u-us[i])/(us[i+1]-us[i])
            v = (t-ts[j])/(ts[j+1]-ts[j])
            a = self.xyz[grid[j][i]].lerp(self.xyz[grid[j][i+1]], h)
            b = self.xyz[grid[j+1][i]].lerp(self.xyz[grid[j+1][i+1]], h)
            p = a.lerp(b, v)
            p.y -= .0026 + layer
            return self.vertex(p, u, t, t)

        def line(cubics, width, edge=0, tone='braid', layer=0., scale=1.):
            """三次贝塞尔勾勒如意云头，沿线宽度两端收尖。坐标按毫米给出。"""
            prev = None
            for k in range(0,len(cubics)-1,3):
                a,b,c,d = map(Vector,cubics[k:k+4])
                steps = max(5, int(((a-b).length + (b-c).length + (c-d).length)/5))
                for n in range(int(k>0), steps+1):
                    h = n/steps
                    m = 1-h
                    point = a*m**3 + 3*b*h*m*m + 3*c*h*h*m + d*h**3
                    axis = ((b-a)*m*m + 2*(c-b)*m*h + (d-c)*h*h).normalized()
                    arc = (k + h*3) / (len(cubics)-1)
                    radius = width * (.075 + .425*sin(pi*arc)**.45)
                    pair = []
                    for sign in (-1,1):
                        x,y = (point + sign*radius*Vector((-axis.y, axis.x))) * scale
                        u = .055 + x/358
                        pair.append(stitch(1-u if edge else u, .975 - y/1130, layer))
                    if prev:
                        self.quad((prev[0],prev[1],pair[1],pair[0]), tone, (side < 0) == bool(edge))
                    prev = pair

        for edge, scale in [(0,1.), (1,.68)]:
            # 主涡、如意头、长焰尾和下摆回纹
            line([(2,4),(28,9),(9,38),(45,40),(88,43),(67,101),(32,79),
                  (8,63),(42,42),(49,61),(54,78),(32,68),(41,61)], 8, edge, scale=scale)
            line([(7,22),(21,9),(22,30),(40,29),(89,26),(91,93),(56,94),
                  (23,96),(14,116),(33,138),(51,157),(13,167),(6,216)], 4, edge,
                 'gold', .0005, scale)
            line([(11,53),(4,98),(48,89),(23,125),(1,159),(47,133),(12,188),
                  (8,195),(13,222),(4,260)], 7, edge, scale=scale)
            line([(5,109),(2,146),(23,147),(5,170)], 4, edge, 'gold', .0006, scale)
            line([(15,11),(62,2),(55,30),(87,28),(117,27),(109,4),(161,4)],
                 6, edge, scale=scale)
            line([(50,10),(96,31),(101,2),(128,7)], 3, edge, 'gold', .0004, scale)
            line([(2,83),(13,85),(26,58),(7,40)], 4, edge, 'trim', .0007, scale)
            line([(8,5),(7,22),(23,18),(8,5)], 3, edge, 'gold', .0005, scale)

    def bind(self, rig, collection, mats):
        """保留原骨架的三段随动，形态键只在披风上记录惯性。"""
        mesh = bpy.data.meshes.new('战神披风 · 绯云分衩')
        mesh.from_pydata(self.xyz, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(obj)
        obj.parent = rig
        for key in self.tones:
            mesh.materials.append(_brocade(mats['red']) if key == 'brocade' else mats[key])
        layer = mesh.uv_layers.new(name='UVMap')
        for poly, style in zip(mesh.polygons,self.styles):
            poly.material_index = style
            poly.use_smooth = True
            for li in poly.loop_indices:
                layer.data[li].uv = self.uv[mesh.loops[li].vertex_index]
        groups = [obj.vertex_groups.new(name=n) for n in ('Chest','Spine','Hips')]
        for i, t in enumerate(self.depth):
            a = _ease(.13,.38,t)
            b = _ease(.33,.58,t)
            for group, w in zip(groups,(1-a,a-b,b)):
                if w > 0.:
                    group.add([i], w, 'REPLACE')
        obj.modifiers.new('原骨架 · 后肩随动', 'ARMATURE').object = rig
        obj.shape_key_add(name='Basis', from_mix=False)
        offsets = [_billow(p, t) for p, t in zip(self.xyz, self.depth)]
        for index, (name, keys) in enumerate(_CURVES):
            key = obj.shape_key_add(name=name, from_mix=False)
            key.slider_min = -1. if index == 0 else 0.
            for i, (p, shift) in enumerate(zip(self.xyz, offsets)):
                key.data[i].co = p + shift[index]
            for frame, value in keys:
                key.value = value
                key.keyframe_insert('value',frame=frame)
        mesh.shape_keys.animation_data.action.name = '战神 · 绯云披风随动（试衣时间轴）'
        return obj
