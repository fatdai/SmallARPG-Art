"""战神胸甲 · 含焰虎印。局部尺寸用毫米，胸前为 +Y。"""
from math import sin, cos, pi, hypot

import bpy
import bmesh


def build(rig, collection, mats):
    """按实际试衣母版制作一件 Chest 刚性配件，保留母版对象与材质。"""
    if 'Chest' not in rig.data.bones:
        raise ValueError('需要试衣母版的 Chest 骨骼')
    keys = ('gold', 'trim', 'bronze', 'black', 'coal', 'ember')
    verts, faces, surfaces = [], [], []

    def loft(rings, colors, smooth=False, field=None):
        """闭合锻件各层。横向回弯 19mm，两端靠近胸甲。"""
        n = len(rings[0])
        start = len(verts)
        for ring in rings:
            for x, h, d in ring:
                curve = 19*(x/147.5)**2 + 2.4*(h/85.5)**2
                verts.append((x*.001, (168+d-curve)*.001, (1297+h)*.001))
        for j, color in enumerate(colors[:-1]):
            offset = start + n*j
            for i in range(n):
                a, b = offset+i, offset+(i+1)%n
                faces.append((a, b, b+n, a+n))
                surfaces.append((keys.index(color), smooth or (field is not None and j >= field)))
        for offset, color in ((start, colors[0]), (start+(len(rings)-1)*n, colors[-1])):
            faces.append(tuple(range(offset, offset+n)))
            surfaces.append((keys.index(color), field is not None and offset > start))

    def mirror(half):
        """以正中顶部到底部的右半轮廓补全左右对称面。"""
        return half + [(-x, z) for x, z in half[-2:0:-1]]

    def relief(poly, levels, colors, smooth=False, field=None):
        """沿锻件中心收边，层层形成包边、阴线及抛光亮面。"""
        x0, z0 = (sum(p[0] for p in poly)/len(poly), sum(p[1] for p in poly)/len(poly))
        rings = [[(x0+(x-x0)*k, z0+(z-z0)*k, d) for x,z in poly] for k,d in levels]
        loft(rings, colors, smooth, field)

    def rib(points, color, n=6, ratio=.75):
        """按切线逐截面挤出弧形眉骨、鬃毛和獠牙，末端半径保留微小钝面。"""
        rings = []
        for i, (x,z,d,r) in enumerate(points):
            a, b = points[max(0,i-1)], points[min(len(points)-1,i+1)]
            dx, dz = b[0]-a[0], b[1]-a[1]
            length = hypot(dx,dz)
            rings.append([(x-dz*r*cos(2*pi*j/n)/length,
                           z+dx*r*cos(2*pi*j/n)/length,
                           d+r*ratio*sin(2*pi*j/n)) for j in range(n)])
        loft(rings, [color]*len(rings), True)

    def oval(x,z,rx,rz,near,far,color,n=10,tilt=0):
        """圆铆钉、眼球和口鼻软垫使用低面数椭圆隆起。"""
        border = [(x+rx*cos(2*pi*j/n),z+rz*sin(2*pi*j/n)+tilt*cos(2*pi*j/n)) for j in range(n)]
        relief(border, [(.92,near),(1,near+(far-near)*.44),(.74,near+(far-near)*.84),(.28,far)],
               [color]*4,True)

    # 切角胸板四重边，正面逐层向心收拢以保持弧度。
    plate = mirror([(0,85.5),(52,84),(106,80),(126,77),(144,59),(147.5,19),
                    (145,-28),(138,-59),(121,-73),(72,-77),(28,-80),(0,-85.5)])
    relief(plate, [(.994,-6),(1,1),(.981,4),(.95,4.5),(.927,1),(.905,1),(.885,3),
                   (.855,3),(.83,1.5),(.61,3),(.29,4)],
           ['black','trim','gold','trim','coal','bronze','gold','trim','trim','trim','trim'], field=8)
    for side in (-1,1):
        # 四角铆钉和翼状护边，与护肩的卷尾呼应。
        for h in (-1,1):
            oval(side*114, h*49, 5.7,5.7, -1,5.5,'bronze',8)
            oval(side*114, h*49, 4,4, 3,8,'gold',8)
            rib([(side*x, h*z, 2.6, r) for x,z,r in
                 [(80,57,.4),(99,57,1.8),(108,53,2),(111,44,2),(119,37,1.9),(121,19,.5)]],'gold')

    # 以炼狱战斧方印的头骨宽颧、短额和低颌比例重塑浅浮雕。
    mask = mirror([(0,65),(25,61),(49,49),(65,31),(72,8),(69,-12),(56,-32),
                   (35,-44),(24,-57),(0,-65)])
    relief(mask, [(.95,0),(1,9),(.93,17),(.76,24),(.53,27),(.29,29)],
           ['bronze','bronze','trim','gold','gold','gold'], True)
    # 下颌深腔、唇缘与下巴分层，保留獠牙后的黑色负形。
    jaw = mirror([(0,-5),(25,-9),(38,-17),(34,-37),(26,-58),(19,-64),(0,-67)])
    relief(jaw, [(.94,10),(1,25),(.95,33),(.83,36),(.73,32),(.55,31)],
           ['bronze','trim','gold','bronze','coal','coal'],True)
    mouth = mirror([(0,-10),(24,-13),(31,-19),(25,-43),(16,-54),(0,-55)])
    relief(mouth,[(1,28),(.96,37),(.78,36)],['bronze','coal','coal'])
    oval(0,-47,14,6,35,38,'bronze')
    oval(0,-58,16,5.5,31,39,'gold')
    for side in (-1,1):
        # 在同一侧局部坐标下雕出对称五官。
        def cheek(poly, levels, colors, smooth=True):
            """单侧起伏面。"""
            relief([(side*x,z) for x,z in poly],levels,colors,smooth)

        def arc(points, color, n=6, ratio=.75):
            """单侧锻造曲线。"""
            rib([(side*x,z,d,r) for x,z,d,r in points],color,n,ratio)

        # 开口的倒三角耳窝。
        cheek([(37,46),(51,56),(67,63),(74,62),(76,53),(72,37),(64,22),(45,27)],
              [(.96,5),(1,17),(.87,26),(.6,23),(.4,20)],['bronze','gold','gold','bronze','black'])
        # 侧鬃，宽起、翻卷，尾端做向外的扳钩。
        cheek([(46,33),(65,33),(79,16),(84,-4),(80,-21),(75,-12),(63,-30),(43,-34)],
              [(1,1),(.99,11),(.79,18),(.44,21)], ['bronze','trim','gold','trim'])
        arc([(57,34,16,2),(68,23,19,5),(76,8,17,5),(78,-7,15,3),(82,-15,10,.45)],'gold')
        arc([(54,20,24,3),(66,4,22,6),(68,-12,24,7),(62,-26,22,5),(51,-35,18,.5)],'gold')
        arc([(51,8,22,3),(56,-6,24,9),(54,-20,24,8),(46,-32,22,6),(32,-44,15,.5)],'trim')
        # 深色斜眼、赤金瞳孔和上挑的双层眉弓。
        cheek([(8,18),(27,24),(47,27),(51,20),(42,6),(32,2),(19,4),(11,10)],
              [(1,20),(.98,31),(.65,33)],['bronze','black','coal'])
        oval(side*29,13,9.2,4.5,31,35.5,'ember',10,side*2.7)
        oval(side*29,13,1.8,3.9,34.5,36.3,'black',6)
        arc([(10,13,32,1),(20,22,34,8),(36,28,33,8),(49,34,28,6),(58,47,22,.5)],'gold',8,1)
        arc([(9,22,28,1),(20,33,29,5),(37,39,26,5),(50,47,21,.45)],'trim')
        arc([(12,9,31,1),(24,1,32,3.3),(37,3,31,4),(46,10,28,3.5),(51,18,26,.5)],'gold')
        # 颊部虎纹和外翻颧弓。
        arc([(38,1,30,.5),(50,5,29,4),(60,13,24,4),(63,23,21,.4)],'bronze')
        arc([(33,-9,29,1),(45,-6,31,6),(54,2,27,5),(59,11,26,.6)],'gold')
        arc([(38,-21,28,.6),(48,-16,29,3),(54,-8,25,.4)],'gold')
        # 上下犬齿不同长度，侧弯向口腔内收。
        arc([(22,-16,40,5),(21,-24,42,4.6),(20,-34,43,2.7),(17.5,-42,42,.4)],'gold',8)
        arc([(14,-51,37,3.4),(14,-46,39,2.5),(13,-40,39,.35)],'gold')
        for j in (3,8.5):
            arc([(j,-20,37,2.9),(j,-26,38,2.2),(j,-28,38,.6)],'trim')
            arc([(j,-51,37,2.7),(j,-47,38,2.1),(j,-46,38,.55)],'gold')
        # 口鼻垫及鼻翼外缘。
        oval(side*16,-12,19,12.3,26,48,'gold',12,side*1.3)
        arc([(1,-20,44,.6),(11,-23,43,2.5),(23,-22,42,2.1),(33,-16,38,.55)],'trim')
        arc([(10,6,34,2),(21,-1,38,4),(29,-4,35,3),(35,-10,29,.5)],'trim')

    # 鼻梁、额心王纹与鼻头嵌件。
    bridge = mirror([(0,31),(9,22),(10,10),(16,0),(12,-9),(0,-14)])
    relief(bridge, [(1,23),(.97,36),(.71,44),(.38,47)],['trim','gold','gold','gold'],True)
    for z,w,d in [(55,19,19),(45,23,25),(35,16,28)]:
        rib([(-w,z+3,d-2,.5),(-w*.51,z,d,2.2),(0,z-2,d+2,2.5),(w*.51,z,d,2.2),(w,z+3,d-2,.5)],'bronze')
    rib([(0,61,18,.6),(0,53,23,3.6),(0,42,29,3.2),(0,31,32,2.3),(0,25,35,.4)],'bronze')
    nose = mirror([(0,1),(11,2),(16,-1),(14,-7),(6,-14),(0,-16)])
    relief(nose,[(1,39),(.98,48),(.8,53),(.38,56)],['trim','gold','bronze','bronze'],True)
    for side in (-1,1):
        oval(side*8.2,-5.7,4.1,2.3,51,55,'black',8,side*1.1)

    mesh = bpy.data.meshes.new('WarGod | Tiger seal')
    mesh.from_pydata(verts, [], faces)
    for key in keys:
        mesh.materials.append(mats[key])
    for face, (slot, smooth) in zip(mesh.polygons, surfaces):
        face.material_index = slot
        face.use_smooth = smooth
    # 各层独立闭合，统一向外法线并固定三角划分。
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new('WarGod | Tiger seal', mesh)
    collection.objects.link(obj)
    obj.vertex_groups.new(name='Chest').add(list(range(len(verts))), 1.0, 'REPLACE')
    obj.modifiers.new('Chest', 'ARMATURE').object = rig
    return obj
