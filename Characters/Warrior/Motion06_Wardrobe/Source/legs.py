"""Motion06 整套下装。按原骨架 T 姿打版，内部尺寸为毫米，成品为米。"""
from math import cos, sin, pi, tau, exp, radians
import bpy


def ease(lo, hi, z):
    """关节两侧用平滑曲线分配权重。"""
    t = min(1., max(0., (z-lo)/(hi-lo)))
    return t*t*(3-2*t)


def leg_weights(point):
    """胯部共用骨盆，膝弯连续过渡；鞋头末端才随趾骨翘起。"""
    x, y, z = point
    side = 'Right' if x > 0 else 'Left'
    if z > 625:
        # 内缝在接近裤裆前渐入骨盆，避免深蹲时两排折返重叠。
        tuck = ease(625, 754, z)*(1-ease(0, 70, abs(x)))
        upper = (1-ease(760, 927, z)) * (1-tuck)
        return [('Hips', 1-upper), (side+'UpperLeg', upper)]
    if z > 300:
        width = 87 + 72*ease(0, 74, -y)
        upper = ease(469-width, 469+width, z)
        return [(side+'LowerLeg', 1-upper), (side+'UpperLeg', upper)]
    shin = ease(74, 180, z)
    toe = ease(183, 225, y) * (1-shin)
    return [(side+'LowerLeg', shin), (side+'Foot', 1-shin-toe), (side+'Toes', toe)]


class Part:
    """同一个裁片的布面、滚边和针脚共用同一网格及骨骼权重规则。"""

    def __init__(self):
        """按相同三维点焊接裤裆与左右腿接缝。"""
        self.points, self.faces, self.colors = [], [], []
        self.lookup = {}

    def row(self, coords):
        """存一圈或一排顶点，返回索引。"""
        out = []
        for p in coords:
            p = tuple(round(c, 5) for c in p)
            if p not in self.lookup:
                self.lookup[p] = len(self.points)
                self.points.append(p)
            out.append(self.lookup[p])
        return out

    def face(self, indices, color, flip=False):
        """在镜像半边反转面序。"""
        poly = tuple(dict.fromkeys(indices))
        if len(poly) >= 3:
            self.faces.append(poly[::-1] if flip else poly)
            self.colors.append(color)

    def join(self, a, b, color, flip=False, closed=True):
        """缝合相邻两圈或开放的两排面。"""
        assert len(a) == len(b)
        for j in range(0 if closed else 1, len(a)):
            self.face((a[j-1], b[j-1], b[j], a[j]), color, flip)

    def skin(self, rows, palette, flip=False, closed=True):
        """按截面逐层改变面料，滚边可与主体一体成型。"""
        first = prev = self.row(rows[0])
        for i, coords in enumerate(rows[1:]):
            nxt = self.row(coords)
            self.join(prev, nxt, palette if isinstance(palette, str) else palette[i], flip, closed)
            prev = nxt
        return first, prev

    def finish(self, name, rig, collection, mats):
        """写入可编辑网格、材质、骨骼组与原骨架修改器。"""
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(k*.001 for k in p) for p in self.points], [], self.faces)
        keys = list(dict.fromkeys(self.colors))
        for key in keys:
            mesh.materials.append(mats[key])
        for poly, key in zip(mesh.polygons, self.colors):
            poly.use_smooth = True
            poly.material_index = keys.index(key)
        mesh.update()
        mesh.set_sharp_from_angle(angle=radians(78 if '褶裤' in name else 43))
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        groups = {}
        for i, p in enumerate(self.points):
            for bone, weight in leg_weights(p):
                if weight <= 0:
                    continue
                if bone not in groups:
                    groups[bone] = obj.vertex_groups.new(name=bone)
                groups[bone].add([i], weight, 'REPLACE')
        obj.modifiers.new('Motion06 · 肢体随动', 'ARMATURE').object = rig
        return obj


def trousers(look):
    """腰臀共一圈，裆下分叉。屈膝与扎口附近的斜褶由相邻截面形成。"""
    cloth = Part()
    n = 24
    cuff = (327, 379, 395)[look]
    # 从扎口到大腿的实际半径。膝外侧堆量略多，内侧收窄避免走动时擦腿。
    profile = [
        (cuff-17, 53, 55), (cuff, 57, 59), (cuff+12, 62, 63),
        (cuff+19, 76, 75), (cuff+31, 85, 81), (cuff+44, 87, 86),
        (cuff+55, 79, 78), (cuff+62, 83, 82), (cuff+75, 90, 86),
        (cuff+87, 87, 84), (cuff+102, 80, 80),
    ]
    profile += [(z, x, y) for z, x, y in [
        (446, 82, 84), (460, 86, 89), (473, 90, 91), (492, 87, 85),
        (511, 85, 85), (528, 89, 90), (548, 90, 90), (569, 89, 89),
        (588, 91, 94), (612, 92, 96), (636, 93, 97), (658, 94, 98),
        (680, 96, 98), (704, 96, 99), (736, 96, 102)] if z > cuff+117]

    def fold(side, i, row, inset=0.):
        """褶峰绕腿斜行，内外侧与左右膝的相位均不同。"""
        h, rx, ry = row
        t = tau*i/n
        gather = ease(cuff+2, cuff+58, h)*(1-ease(510, 647, h))
        thick = ease(cuff+8, cuff+28, h)*(1-ease(590, 738, h))
        theta = t - .71*ease(601, 755, h)*cos(t)
        wave = 1.4*sin(4*t+h*.017) + 2.1*sin(6*t-.009*h+side*.45)
        phase = (h-cuff)*.079 + 2.1*sin(2*t+.6*side)+.55*side
        crease = (3.6*cos(phase)-1.4*cos(2*phase)) * gather
        drape = (1-ease(665, 788, h))*ease(419, 538, h)
        pleat = 3.1*sin(7*t+.008*h+.62*side)+2.1*sin(4*t-.014*h)
        pleat -= 4.8*exp(-((cos(t+.004*h)+.05)*6)**2)
        shadow = exp(-((h-539-49*sin(t+.33*side))/12)**2)
        cinch = 8*(1-ease(399, 432, h)) if look else 0
        if look == 2:
            cinch += (1-ease(435, 488, h))*(4+7*max(0, cos(t)))
        radial = thick*wave + crease + inset + drape*pleat - shadow*4 - cinch
        x = 115-10*ease(485, 745, h) + (rx+radial)*sin(theta)
        y = (ry+radial)*cos(theta) - 6 + 9*ease(405, 489, h)
        z = h+gather*(16*sin(t+.014*h+side*.7)+10*sin(2*t-.015*h))
        return (side*x, y, z)

    waist = []
    for z, width, depth in [(849, 191, 116), (888, 182, 121), (922, 174, 124), (940, 172, 125)]:
        waist.append([(width*sin(tau*i/n), depth*cos(tau*i/n), z) for i in range(n)])
    for s in (-1, 1):
        rows = [[fold(s, i, item) for i in range(n)] for item in profile]
        # 将同一条裆缝的两侧焊接，并让胯下保有低垂弧度。
        seam = []
        for i in range(n):
            t = tau*i/n
            if i <= n//2:
                seam.append((s*195*sin(t), 110*cos(t), 809+8*sin(t)))
            else:
                seam.append((0., 110*cos(t), 809-55*abs(sin(t))**1.65))
        rows.append(seam)
        low, top = cloth.skin(rows, 'pants', s < 0)
        cloth.face(low, 'pants', s < 0)
        half = cloth.row([waist[0][(s*i)%n] for i in range(n//2+1)])
        cloth.join(top[:n//2+1], half, 'pants', s < 0, False)
        # 侧缝压出两条连续暗棱，细节不会在远处形成高亮锯齿。
        seamrows = [[fold(s, i, row, h) for i, h in [(5.76, -.6), (5.91, 2), (6, 1), (6.12, 2), (6.25, -.6)]]
                    for row in profile[2:]]
        cloth.skin(seamrows, 'pants', s < 0, False)
    _, top = cloth.skin(waist, 'pants')
    cloth.face(top, 'pants', True)
    return cloth


def shin_point(s, t, z, d=0):
    """踝内收、腓肠肌向外后隆起，胫骨前缘突出，鞋筒贴合小腿。"""
    calf = ease(204, 400, z)
    ankle = exp(-((z-174)/48)**2)
    rx = 47 - 5*ankle + 20*calf
    ry = 52 - 6*ankle + 20*calf
    return (s*(116+2*calf + (rx+d)*sin(t)), -4-8*calf+(ry+d)*cos(t), z)


def band(part, s, bottom, top, depth, material, edge, tilt=0, n=16):
    """包腿扣带的折返边缘压进底层，外缘包铜或本色布条。"""
    profile = [(bottom+1, min(depth-6, 0)), (bottom, depth), (bottom+3, depth+2),
               (top-3, depth+2), (top, depth), (top-1, min(depth-6, 0))]
    rows = []
    for z, d in profile:
        rows.append([shin_point(s, t, z+tilt*sin(t), d) for t in (tau*i/n for i in range(n))])
    part.skin(rows, [material, edge, material, edge, material], s < 0)


def cloth_wrap(s):
    """常服脚絣，底层叠裹的布幅外用两根窄带反向交叉收紧。"""
    part = Part()
    n = 16
    rows = []
    for z, expansion in [(67, -4), (101, 0), (121, 2), (136, 0), (150, 1), (165, 0),
                         (192, 0), (224, 0), (260, 0), (302, 0), (332, 0), (344, -1)]:
        rows.append([shin_point(s, tau*i/n, z, expansion) for i in range(n)])
    part.skin(rows, 'linen', s < 0)
    for direction, turns, lower, upper, width, distance in [
            (1, 6, 123, 318, 18, 1), (1, 2, 131, 319, 5.4, 4), (-1, 2, 131, 319, 5.4, 7)]:
        steps = turns*22
        rows = []
        for k, lift in [(-1, -1.5), (-.72, 1), (.72, 1.2), (1, -2)]:
            row = []
            for j in range(steps+1):
                t = (j/steps*turns*tau + pi*.78)*direction
                z = lower + (upper-lower)*j/steps + width*k
                row.append(shin_point(s, t, z, distance+lift))
            rows.append(row)
        part.skin(rows, 'linen' if turns == 6 else ['strap','linen','linen'], s*direction < 0, False)
    band(part, s, 108, 136, 6, 'linen', 'linen', -3)
    band(part, s, 304, 339, 8, 'linen', 'linen', 4)
    return part


def studs(part, s, positions, material, radius):
    """护胫上铆钉使用浅拱顶和一圈小斜面，随底层小腿同权重。"""
    for t, z, depth in positions:
        rows = []
        for scale, lift in [(1, -1.5), (1, 1.5), (.64, 3.5)]:
            rows.append([shin_point(s, t+cos(a)*scale*radius/69, z+sin(a)*scale*radius, depth+lift)
                         for a in (tau*j/8 for j in range(8))])
        _, top = part.skin(rows, material, s < 0)
        part.face(top, material, s > 0)


def greave(s, look):
    """铁壁为收腰立脊与皮束带，战神为玄铁甲叶与金色火羽冠边。"""
    part = Part()
    high = look == 2
    shell, piping = ('black', 'gold') if high else ('dark', 'bronze')
    n = 16
    # 内靴与踝部的屈伸折线。
    levels = [(65, -1), (93, 3), (109, 2), (115, 6), (125, 5), (131, 2),
              (143, 5), (154, 1), (166, 2), (218, 0), (268, 0), (332, 0), (396, 2), (416, -8)]
    part.skin([[shin_point(s, tau*i/n, z, w) for i in range(n)] for z, w in levels],
              'boot', s < 0)
    # 正面包到后侧，中央折脊两边有分片折线。
    facets = [(-2.42, -2), (-2.39, 4), (-2.33, 7), (-1.59, 6), (-1.23, 5), (-1.19, 7),
              (-.68, 7), (-.56, 10), (-.08, 13), (0, 17), (.08, 13),
              (.56, 10), (.68, 7), (1.19, 7), (1.23, 5), (1.59, 6), (2.33, 7), (2.39, 4), (2.42, -2)]
    levels = [(127, -9), (145, -3), (159, 1), (192, 0), (233, 0), (278, 0), (322, 0), (347, -4), (364, -7), (384, -8)]
    rows = [[shin_point(s, t, z+d*0.5, d+w) for t, d in facets] for z, w in levels]
    part.skin(rows, shell, s < 0, False)
    for margin, d, material in [(0, 17, 'trim' if high else 'steel'), (-1.2, 7, piping), (1.2, 7, piping)]:
        rows = [[shin_point(s, margin+t, z+d*.5, d+w+e) for t,e in [(-.029,-.6), (0, 1.7), (.029, -.6)]]
                for z,w in levels]
        part.skin(rows, material, s < 0, False)
    band(part, s, 107, 142, 14, 'boot', piping, 2)
    band(part, s, 103, 112, 15, 'boot', 'boot', 2)
    band(part, s, 348 if not high else 359, 397 if not high else 405, 15, 'boot', piping, -4)
    band(part, s, 355 if not high else 366, 361 if not high else 372, 17, 'boot', 'boot', -4)
    # 后面沿着跟腱方向将皮筒闭拢，两片压缝逐渐并到靴口。
    back = [[shin_point(s, pi+t, z, w) for t,w in [(-.09,-1),(-.07,3),(0,4),(.07,3),(.09,-1)]]
            for z in (131,165,192,230,278,321,371)]
    part.skin(back, 'boot', s < 0, False)
    if not high:
        # 外侧扣片、折边和两粒铆钉。
        rows = [[shin_point(s, t, z, d) for t,d in [(1.02, 13), (1.06, 19), (1.41, 19), (1.45, 13)]]
                for z in (346, 350, 390, 394)]
        part.skin(rows, ['bronze', 'strap', 'bronze'], s < 0, False)
        studs(part, s, [(1.23, 358, 19), (1.23, 382, 19), (.76, 370, 16), (1.71, 370, 16)], 'trim', 4)
    else:
        # 护踝冠口由中央主峰和两侧的次峰组成，金边下压深色隔线。
        def crown(t):
            """收尖的羽形高点与胫甲中脊对正。"""
            a = abs(t)
            return 149 + 10*cos(t) + max(0, 1-a/.49)**2*42 + max(0, 1-abs(a-.92)/.44)**2*29
        rows = []
        for h, d in [(0, 6), (0, 18), (.14, 21), (.27, 20), (.66, 17), (.89, 17), (1, 15), (1, 7)]:
            row = []
            for j in range(-14, 15):
                t = j*.153
                z0 = 117 + 17*cos(t)
                z = z0*(1-h)+crown(t)*h
                row.append(shin_point(s, t, z, d + 5*max(0, 1-abs(t)*2.2)))
            rows.append(row)
        part.skin(rows, ['bronze','gold','trim','gold','gold','trim','bronze'], s < 0, False)
        # 屈膝处悬覆盾片，用折面收束而非整圈箍住膝盖。
        rows = []
        for z, w, sag, distance in [(345,.92,33,15), (350,.94,33,21), (361,.95,33,23),
                                    (365,.9,33,21), (428,.81,18,20), (435,.85,18,21),
                                    (441,.85,18,19), (444,.84,18,13)]:
            rows.append([shin_point(s, a*w, z+sag*abs(a), distance+6+11*(1-abs(a)))
                         for a in [-1,-.93,-.66,-.12,0,.12,.66,.93,1]])
        part.skin(rows, ['bronze','gold','trim','black','trim','gold','bronze'], s < 0, False)
        studs(part, s, [(-.62, 422, 32), (.62, 422, 32)], 'gold', 4.8)
        # 护膝中心的尖棱顺接前胫，从正面读成一体。
        crest = [[shin_point(s, t, z, depth+w) for t,w in [(-r,-3),(0,3),(r,-3)]]
                 for z,r,depth in [(368,.015,37),(390,.07,38),(424,.07,38),(434,.01,38)]]
        part.skin(crest, 'trim', s < 0, False)
    return part


def shoe(s, look):
    """按鞋楦纵向放样，跖骨前宽，足弓内收。前掌着地，鞋尖微翘。"""
    part = Part()
    hard = look != 0
    trim = ('linen','bronze','gold')[look]
    upper = ('pants','boot','black')[look]
    # 纵向站位、半宽、鞋底高度、鞋面高度。软鞋圆尖，战靴方头。
    stations = [
        (-78, 15, 3, 58), (-74, 33, 1, 74), (-63, 43, 0, 93), (-49, 48, 0, 111),
        (-27, 49, 0, 126), (0, 49, 0, 137), (14, 48, 1, 133), (22, 47, 5, 129),
        (41, 46, 7, 119), (62, 46, 5, 105), (80, 48, 2, 93), (99, 50, 0, 83),
        (118, 52, 0, 76), (133, 55, 0, 71), (151, 56, 0, 67), (171, 55, 0, 64),
        (185, 52, 0, 61), (199, 48 if hard else 44, 3, 57),
        (210, 44 if hard else 31, 7, 51), (216, 40 if hard else 15, 10, 43),
        (218, 32 if hard else 6, 13, 35)]
    # 楦型沿脚轴向外偏，外侧小趾比足弓宽。
    def at(station, u, t, d=0):
        """鞋底到脚背的参数点，d 是该处包边厚度。"""
        y, width, base, height = station
        center = 117 + .104*max(0, y+2)
        sole = base + (21 if hard else 14)
        x = center + u*(width+(3 if hard else 0)+d)
        return (s*x, y, sole + t*(height-sole)+d*max(0,t))

    def outsole(station, u, z):
        """鞋底底面、足弓与沿条共用鞋楦。"""
        x, y, _ = at(station, u, 0)
        return (x, y, station[2]+z*(21 if hard else 14))

    outline = [(-.98,1), (-1,.85), (-1,.18), (-.94,0), (.94,0), (1,.18), (1,.85), (.98,1)]
    rows = [[outsole(st, u, h) for u,h in outline] for st in stations]
    low, high = part.skin(rows, 'sole', s < 0)
    part.face(low, 'sole', s < 0)
    part.face(high, 'sole', s > 0)
    # 滚沿有下折，压出深色鞋底与鞋面间的亮细线。
    for edge in (-1, 1):
        rows = [[outsole(st, edge*width, level) for width, level in [(1,.64),(1.028,.74),(1.028,.95),(.98,1.05)]]
                for st in stations]
        part.skin(rows, 'strap' if not hard else 'boot', s*edge < 0, False)
    shape = [(-1,0),(-.98,.36),(-.90,.66),(-.73,.82),(-.44,.95),(0,1),
             (.44,.95),(.73,.82),(.90,.66),(.98,.36),(1,0)]
    rows = [[at(st,u,t) for u,t in shape] for st in stations]
    low, high = part.skin(rows, upper, s > 0)
    part.face(low, upper, s > 0)
    part.face(high, upper, s < 0)
    if hard:
        # 金属鞋头从跖骨前缘开始，铆接处有台阶和两侧竖向折棱。
        facets = [(-1,0),(-1,.37),(-.91,.86),(-.84,.94),(-.72,1.01),
                  (0,1.09),(.72,1.01),(.84,.94),(.91,.86),(1,.37),(1,0)]
        cover = 'dark' if look == 1 else 'black'
        toe = [(stations[13],1), ((137,55,0,71),5), ((142,56,0,70),5),
               (stations[14],5),(stations[15],5), (stations[16],5), (stations[17],5),
               (stations[18],5), (stations[19],5), ((221,40,9,44),4), ((223,36,10,41),3)]
        for j in range(len(toe)-1):
            for i in range(len(facets)-1):
                color = trim if j in (1,8) or i in (2,7) else cover
                rows = [[at(st, u, t, d) for u,t in facets[i:i+2]] for st,d in toe[j:j+2]]
                part.skin(rows, color, s > 0, False)
        cap = part.row([at(toe[-1][0],u,t,toe[-1][1]) for u,t in facets])
        part.face(cap, cover, s < 0)
        welt = []
        for u, t in [(1.10, 1), (1.10,.73), (1.03,.66), (1.,.11)]:
            welt.append([(s*(139.5+u*45*r), 219+3.9*t, 10+21*t)
                         for r in (-1,-.88,0,.88,1)])
        part.skin(welt, ['boot',trim,'sole'], s < 0, False)
        # 足背分片，以包边和中央棱线连接踝甲。
        for k in (9,11):
            rowpairs = [(stations[k],1), (stations[k+1],4), (stations[k+2],4.5)]
            part.skin([[at(st,u,t,d) for u,t in shape] for st,d in rowpairs],
                      ['dark',upper], s > 0, False)
        part.skin([[at(st,u,t,5) for u,t in [(-.038,1),(0,1.025),(.038,1)]] for st in stations[9:14]],
                  'trim' if look == 2 else 'dark', s > 0, False)
    else:
        # 乌布鞋的浅口麻袜、压条和鞋头中缝。
        rows = [[at(st, u, t, 2) for u,t in shape[2:-2]] for st in stations[3:12]]
        part.skin(rows, 'linen', s > 0, False)
        part.skin([[at(st, u, t, d) for u,t in shape]
                   for st,d in [(stations[10],2),(stations[11],4),((104,51,0,81),3)]],
                  'pants', s > 0, False)
        part.skin([[at(st, u, t, d) for u,t,d in [(-.049,1,0),(0,1,2.5),(.049,1,0)]]
                   for st in stations[11:]], 'pants', s > 0, False)
    # 沿条的短针脚跟随脚尖弯折；同网格内不另建零散实例。
    for side in (-1, 1):
        for a, b in zip(stations[1:-2],stations[2:-1]):
            for t in (.20, .68):
                stitch = [tuple(x+(y-x)*(t+dt) for x,y in zip(a,b)) for dt in (-.135,.135)]
                rows = [[outsole(st, side*1.031, z) for z in [.775,.89]] for st in stitch]
                part.skin(rows, 'linen' if not hard else 'strap', s*side < 0, False)
    return part


def build(rig, collection, look, mats):
    """构建一条完整褶裤和两侧独立的腿饰、鞋靴，全部使用现有 Motion06 骨架。"""
    prefix = ('常服','铁壁','战神')[look]
    parts = [trousers(look).finish(prefix+' · 收口褶裤', rig, collection, mats)]
    for side, label in [(-1, '左'), (1, '右')]:
        leg = cloth_wrap(side) if look == 0 else greave(side, look)
        name = ('交叉麻绑腿','束带铁护胫','火羽冠胫甲')[look]
        parts.append(leg.finish(prefix+' · '+label+name, rig, collection, mats))
        name = ('乌布千层底','方首包铁靴','金嵌履甲')[look]
        parts.append(shoe(side,look).finish(prefix+' · '+label+name, rig, collection, mats))
    return parts
