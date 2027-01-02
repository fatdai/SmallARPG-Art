"""只读审计 Motion06 v02、游戏 604 包与 9 件战士武器。用法见《技术美术基线》。
默认仅输出摘要。显式传入 -- --report 才在脚本旁更新报告，不写入任何受审资产。
"""
import gzip
import hashlib
import json
import math
import pathlib
import struct
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ART = HERE.parents[1]
GAME = ART.parent / 'ARPG'
V02 = ART / 'Characters/Warrior/Motion06_JianC/Motion06_OneHand_Idle_Smash_v02.blend'
BANK = GAME / 'Assets/Game/Art/Characters/Motion06/Resources/Motion06/Hero.m06'
WEAPONS = ART / 'Equipment/Warrior/Weapons'
# 序号沿用《战士武器外观设计》，避免误扫旧版本和美术试作。
PARTS = ('IronSword_C', 'IronwallSword', 'SteelAxe', 'TigerAxe', 'Judgment',
         'ZhenyueAxe', 'FrostCleaver', 'ChixiaoAxe', 'InfernoAxe')
RATIOS = (55,60,60,70,75,90,90,95,105)


def measure(data):
    """保留可复核的实测精度，统一输出 Python 数值。"""
    return np.round(np.asarray(data, dtype=float), 7).tolist()


def provenance(path):
    """用仓库相对路径、大小和 SHA-256 标识准确输入。"""
    with path.open('rb') as source:
        return dict(path=path.relative_to(ART.parent).as_posix(), bytes=path.stat().st_size,
                    sha256=hashlib.file_digest(source, 'sha256').hexdigest())


def bank_report():
    """按 Motion06Importer 604 格式读出骨序、片段、网格、遮挡索引及修正数据量。"""
    report = provenance(BANK)
    with gzip.open(BANK, 'rb') as f:
        # 本批骨名与片段名都是小于 128 字节的 BinaryWriter 字符串。
        def label():
            size = f.read(1)[0]
            assert size < 128
            return f.read(size).decode()

        # 读取精确数量的紧排小端数值，防止跳表或截断。
        def block(kind, rows, cols=1):
            size = np.dtype(kind).itemsize * rows * cols
            return np.frombuffer(f.read(size), dtype=kind).reshape(rows, cols)

        version, samples = struct.unpack('<ii', f.read(8))
        assert (version, samples) == (604, 468)
        names = [label() for _ in range(25)]
        takes = {label(): struct.unpack('<if', f.read(8)) for _ in range(14)}
        assert sum(t[0] for t in takes.values()) == samples
        motion = block('<f4', samples, 25*7)
        palette = block('<f4', int(block('<i4',1)[0,0]), 3)
        surfaces = {}
        for _ in range(4):
            name = label()
            n, count, covered, modes = struct.unpack('<4i', f.read(16))
            xyz = block('<f4', n, 3)
            block('<f4', n, 2)
            ids = block('u1', n, 4)
            weights = block('<f4', n, 4)
            assert ids.max() < 25 and np.max(abs(weights.sum(axis=1)-1)) < 1e-4
            faces = block('<u2', count, 3)
            keep = block('<u2', covered, 3)
            coef = block('<f4', samples, modes)
            offsets = f.read(modes*(4+6*n))
            assert len(offsets) == modes*(4+6*n) and faces.max() < n
            if name=='Body':
                body_data=(xyz,faces,keep,ids,weights)
            surfaces[name] = dict(vertices=n, triangles=count, remaining_triangles=covered or None,
                remaining_min_centroid_z_m=measure(xyz[keep].mean(axis=1)[:,2].min()) if covered else None,
                modes=modes, correction_bytes_unzipped=len(offsets)+coef.nbytes,
                min_m=measure(xyz.min(axis=0)), max_m=measure(xyz.max(axis=0)),
                max_influences=int((weights > 0).sum(axis=1).max()),
                weighted_bones=[names[k] for k in sorted(set(ids[weights>0]))])
        assert not f.read(1)
        report.update(format=version, samples=samples, bones=names, takes=takes, surfaces=surfaces,
                      unzipped_bytes=f.tell(), motion_bytes=motion.nbytes, palette_entries=len(palette))
    return report, body_data


def read_blend(path):
    """后台读取源件，禁用源文件脚本和自定义界面，不调用任何保存或渲染命令。"""
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    assert scene.unit_settings.scale_length == 1
    return scene


def vertices(mesh):
    """使用 Blender 的批量顶点访问，保留实际姿势后的蒙皮结果。"""
    points = np.empty((len(mesh.vertices),3), np.float32)
    mesh.vertices.foreach_get('co',points.ravel())
    return points


def triangles(mesh):
    """取 Blender 实际三角化后的顶点索引。"""
    mesh.calc_loop_triangles()
    cells = np.empty((len(mesh.loop_triangles),3), np.int32)
    mesh.loop_triangles.foreach_get('vertices',cells.ravel())
    return cells


def transform(points, matrix):
    """用完整仿射变换把模型坐标换到世界或握点坐标。"""
    m = np.array(matrix)
    return points @ m[:3,:3].T + m[:3,3]


def glb_report(path, xyz, cells):
    """只对本批无父级变换的 GLB 逐点比对轴向和边界，确认索引数量、纹理与材质。"""
    raw = path.read_bytes()
    magic, version, size, n, kind = struct.unpack_from('<4s4I',raw)
    assert (magic, version, size, kind) == (b'glTF', 2, len(raw), 0x4e4f534a)
    doc = json.loads(raw[20:20+n])
    assert all(set(node) <= {'extras','mesh','name'} for node in doc['nodes'])
    assert len(doc['nodes']) == len(doc['meshes'])
    points, counts, tangent = [], 0, True
    for node in doc['nodes']:
        for p in doc['meshes'][node['mesh']]['primitives']:
            assert p.get('mode',4) == 4
            tangent &= 'TANGENT' in p['attributes']
            counts += doc['accessors'][p['indices']]['count']
            acc = doc['accessors'][p['attributes']['POSITION']]
            view = doc['bufferViews'][acc['bufferView']]
            assert acc['componentType']==5126 and acc['type']=='VEC3' and view.get('byteStride',12)==12
            pos = 28+n+view.get('byteOffset',0)+acc.get('byteOffset',0)
            points.append(np.frombuffer(raw, '<f4', acc['count']*3, pos).reshape(-1,3))
    actual = np.concatenate(points)
    expected = xyz[:,[0,2,1]] * [1,1,-1]
    # 去除导出时沿法线和 UV 缝拆出的重复位置后，按 1 微米网格比较。
    src = np.unique(np.rint(expected*1e6).astype(np.int64), axis=0)
    dst = np.unique(np.rint(actual.astype(float)*1e6).astype(np.int64), axis=0)
    assert counts == len(cells)*3 and np.array_equal(src,dst), path
    return dict(**provenance(path), meshes=len(doc['meshes']), materials=len(doc['materials']),
                images=len(doc['images']), all_tangents=tangent, vertices=len(actual),
                triangles=counts//3, axis_xyz_to_xz_neg_y_matches=True,
                extensions=doc.get('extensionsUsed',[]), min_m=measure(actual.min(axis=0)),
                max_m=measure(actual.max(axis=0)))


def section(xyz, faces, z):
    """在握柄中心和两侧取截面，含缠绳外缘，不把柄长误作直径。"""
    a=xyz[faces.ravel()]
    b=xyz[np.roll(faces,1,axis=1).ravel()]
    mask=(a[:,2]<=z)&(b[:,2]>z)
    a,b=a[mask],b[mask]
    cross=a[:,:2]+(z-a[:,2:])/(b[:,2:]-a[:,2:])*(b[:,:2]-a[:,:2])
    return measure(1000*np.ptp(cross,axis=0))


def weapon_report(i, height):
    """合并各刚性部件到握柄空间，实际测量长度、截面和打击端极点。"""
    path, = (WEAPONS/f'{i+1:02}_{PARTS[i].removesuffix("_C")}').rglob(PARTS[i]+'.blend')
    sc = read_blend(path)
    meshes = [o for o in sc.objects if o.type=='MESH']
    item, = {o['item_id'] for o in meshes}
    pos, idx, count = [], [], 0
    for o in meshes:
        assert not o.modifiers and not o.hide_render
        pos.append(transform(vertices(o.data),o.matrix_world))
        idx.append(triangles(o.data)+count)
        count+=len(pos[-1])
    xyz, faces = np.concatenate(pos),np.concatenate(idx)
    end_axis = 0 if 'Axe' in PARTS[i] else 2
    contact=xyz[xyz[:,end_axis] >= xyz[:,end_axis].max()-1e-6].mean(axis=0)
    extent=np.ptp(xyz,axis=0)
    images = [dict(name=im.name, size=list(im.size), packed=bool(im.packed_files), space=im.colorspace_settings.name)
              for im in bpy.data.images if im.type=='IMAGE']
    meta = dict(**provenance(path), item_id=item, ratio_pct=RATIOS[i],
        extent_m=measure(extent), min_m=measure(xyz.min(axis=0)), max_m=measure(xyz.max(axis=0)),
        length_error_mm=measure(1000*(extent[2]-height*RATIOS[i]/100)),
        section_z_mm={str(z):section(xyz,faces,z/1000) for z in [-40,0,40]},
        clearance_metadata_m=sc.get('Grip_clearance_m'), axis_metadata=sc.get('Axis'),
        strike_extreme_axis='XZ'[end_axis//2], strike_extreme_center_m=measure(contact),
        vertices=len(xyz), triangles=len(faces), parts=len(meshes), images=images,
        glb=glb_report(path.with_suffix('.glb'),xyz,faces))
    return meta, (xyz, BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True), contact)


def ranges(frames):
    """把逐帧告警压缩成含首尾的闭区间。"""
    out=[]
    for f in frames:
        if out and out[-1][1]==f-1:
            out[-1][1]=f
        else:
            out.append([f,f])
    return out


def palm_clearance(points, tree):
    """对握区掌面顶点向内射线，估算距柄外表的最小径向余量，负值为侵入。"""
    gap=[]
    for x,y,z in points:
        d=math.hypot(x,y)
        if abs(z) > .04 or d > .07 or d < 1e-6:
            continue
        u,v=x/d,y/d
        _,_,_,dist=tree.ray_cast((.15*u,.15*v,z),(-u,-v,0),.15)
        if dist is not None:
            gap.append(1000*(d-.15+dist))
    return dict(samples=len(gap), inside_over_1mm=sum(k < -1 for k in gap), min_gap_mm=measure(min(gap)))


def stress_test(sc, rig, body, mount, geometry):
    """零附加旋转、零位移、等比挂九把正式武器，对整段 NLA 做接地和手外碰撞压力检查。"""
    names=list(body.vertex_groups.keys())
    groups=np.array([max(v.groups,key=lambda g:g.weight).group for v in body.data.vertices])
    faces=triangles(body.data)
    dominant=groups[faces]
    # 三角形三个顶点都以非右手为最高权重，才记入远离握掌的碰撞告警。
    outer=(dominant!=names.index('RightHand')).all(axis=1)
    trees=[g[1] for g in geometry]
    zvalues=[[] for _ in trees]
    collisions=[{} for _ in trees]
    contacts=[[] for _ in trees]
    states={}
    palm=[]
    graph=bpy.context.evaluated_depsgraph_get()
    for f in range(1,202):
        sc.frame_set(f)
        world=mount.matrix_world.copy()
        rel=world.inverted() @ body.matrix_world
        points=transform(vertices(body.evaluated_get(graph).data),rel)
        assert len(points)==len(groups)
        bvh=BVHTree.FromPolygons(points.tolist(),faces.tolist(),all_triangles=True)
        if f==177:
            hand=points[groups==names.index('RightHand')]
            palm=[palm_clearance(hand,t) for t in trees]
        plane=np.array(world)[2]
        for k,(weapon, tree, strike) in enumerate(geometry):
            zvalues[k].append(float((weapon @ plane[:3]).min()+plane[3]))
            pairs=tree.overlap(bvh)
            if any(not outer[j] for _,j in pairs):
                contacts[k].append(f)
            for _,j in pairs:
                if outer[j]:
                    for g in set(dominant[j]):
                        collisions[k].setdefault(names[g],set()).add(f)
        if f in (1,161,170,174,177,178,179,181,183,191,201):
            joints=[rig.pose.bones[n].head.copy() for n in ('RightUpperArm','RightLowerArm','RightHand')]
            a,b,c=joints
            states[f]=dict(right_elbow_deg=measure(math.degrees((a-b).angle(c-b))),
                grip_origin_m=measure(world.translation), grip_xyz_axes=measure(np.asarray(world)[:3,:3].T),
                strike_xyz_m=[measure(transform(hit,world)) for _,_,hit in geometry],
                body_min_z_m=measure(transform(points,world)[:,2].min()))
    for k,z in enumerate(zvalues):
        geometry_result=dict(palm_radial_at_177=palm[k], idle_min_z_m=measure(min(z[:160])),
            strike_min_z_m=measure(min(z[160:])), lowest_frame=int(np.argmin(z)+1),
            below_minus_1mm_frames=ranges([i+1 for i,d in enumerate(z) if d<-.001]),
            palm_region_intersection_frames=ranges(contacts[k]),
            outer_intersection_frames_by_bone={n:ranges(sorted(collisions[k][n])) for n in sorted(collisions[k])})
        yield geometry_result
    yield states


def correspondence(body, body_data):
    """按同一三角面角点序恢复 UV 拆点映射，逐个核对权重和静态位置差异。"""
    xyz,cells,keep,ids,weights=body_data
    base=vertices(body.data)
    faces=triangles(body.data)
    join=np.full(len(xyz),-1,dtype='<i4')
    join[cells.ravel()]=faces.ravel()
    assert join.min()==0 and np.array_equal(join[cells],faces) and len(np.unique(join))==len(base)
    retained=set(map(tuple,keep))
    assert sum(tuple(t) in retained for t in cells)==len(retained)==len(keep)
    packed=np.zeros((len(xyz),25))
    np.add.at(packed,(np.arange(len(xyz))[:,None],ids),weights)
    source=np.zeros((len(base),25))
    for v in body.data.vertices:
        for g in v.groups:
            source[v.index,g.group]=g.weight
    weight_error=abs(source[join]-packed).max()
    assert weight_error<1e-4
    difference=np.linalg.norm(base[join]-xyz,axis=1)
    changed=np.unique(join[difference>1e-6])
    major=source[changed].argmax(axis=1)
    return dict(split_vertices=len(join), welded_vertices=len(base),
                split_to_welded_int32le_sha256=hashlib.sha256(join.tobytes()).hexdigest(),
                triangles=len(cells), masked_remaining_triangles=len(retained),
                max_abs_weight_error=measure(weight_error), max_basis_delta_mm=measure(difference.max()*1000),
                changed_over_one_micron={body.vertex_groups[i].name:int((major==i).sum()) for i in sorted(set(major))})


def v02_report(bank, body_data, geometry, weapons):
    """检查基准 T 姿、骨序、NLA、握点和试装小样，不向源文件写入改动。"""
    scene=read_blend(V02)
    rig,=[o for o in scene.objects if o.type=='ARMATURE']
    body,=[o for o in scene.objects if o.type=='MESH' and len(o.vertex_groups)]
    mount,=[o for o in scene.objects if o.parent_bone=='WeaponSocket_R']
    bones=rig.data.bones
    basis=vertices(body.data)
    assert list(bones.keys())==list(body.vertex_groups.keys())==bank['bones']
    assert mount.parent==rig and mount.parent_type=='BONE' and rig.matrix_world.is_identity
    assert body.matrix_world.is_identity and np.allclose(np.ptp(basis,axis=0)[2],1.75)
    props={}
    for holder in mount.children:
        local=[transform(vertices(o.data),o.matrix_local) for o in holder.children if o.type=='MESH']
        props[holder.name]=dict(offset_m=measure(holder.location), euler_deg=measure(np.degrees(holder.rotation_euler)),
            extent_m=measure(np.ptp(np.concatenate(local),axis=0)),
            triangles=sum(len(triangles(o.data)) for o in holder.children if o.type=='MESH'))
    frames=list(stress_test(scene,rig,body,mount,geometry))
    for w,check in zip(weapons,frames[:-1]):
        w['v02_zero_adjustment_stress']=check
    return dict(**provenance(V02), correspondence=correspondence(body,body_data), fps=scene.render.fps, rig=rig.name, mesh=body.name,
        vertices=len(basis), triangles=len(triangles(body.data)), min_m=measure(basis.min(axis=0)),
        max_m=measure(basis.max(axis=0)), shapes=list(body.data.shape_keys.key_blocks.keys()),
        bones={b.name:dict(parent=b.parent and b.parent.name, head_m=measure(b.head_local),
                           rest_matrix=measure(b.matrix_local)) for b in bones},
        mount=dict(name=mount.name,parent_bone=mount.parent_bone,offset_m=measure(mount.location),
                   parent_bone_length_m=measure(bones[mount.parent_bone].length),
                   euler_deg=measure(np.degrees(mount.rotation_euler)),children=props),
        strips={s.action.name:[s.frame_start,s.frame_end] for t in rig.animation_data.nla_tracks for s in t.strips},
        markers={m.frame:m.name for m in scene.timeline_markers}, keyframes=frames[-1])


def main():
    """所有输入读检成功后才可生成独立实测表。"""
    bank,body_data=bank_report()
    height=bank['surfaces']['Body']['max_m'][2]-bank['surfaces']['Body']['min_m'][2]
    weapons,geometry=zip(*(weapon_report(i,height) for i in range(len(PARTS))))
    v02=v02_report(bank,body_data,geometry,weapons)
    result=dict(blender=bpy.app.version_string, bank=bank, v02=v02, weapons=weapons)
    if '--' in sys.argv and '--report' in sys.argv[sys.argv.index('--')+1:]:
        (HERE/'motion06-measurements.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    print(v02['mount'], v02['vertices'], v02['triangles'])
    print('hit',v02['keyframes'][177])
    for weapon in weapons:
        print(weapon['item_id'],weapon['triangles'],weapon['glb']['vertices'],weapon['v02_zero_adjustment_stress'])


if __name__=='__main__':
    main()
