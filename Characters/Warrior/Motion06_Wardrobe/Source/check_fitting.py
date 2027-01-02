"""只读检查三套试装和 C 铁剑。Blender 5.0 后台执行，例
blender.exe -b --factory-startup -Y --python-exit-code 1 --python check_fitting.py -- 试装.blend 验收.json
省略第二个参数时仅向控制台输出 JSON。不会保存 .blend。
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


LOOKS = ('归营常服', '铁壁重甲', '战神战甲')
PARTS = ('blade', 'guard', 'grip', 'pommel')
PHASES = {'idle': range(1, 161), 'strike': range(161, 202)}
FRAMES = range(1, 202)
NEAR = .010  # 米。只作近距复核提示，不能代替三角面相交测试。


def ranges(frames):
    """异常帧合并成闭区间，单帧仍保留首尾。"""
    result = []
    for f in sorted(set(frames)):
        if result and result[-1][1]+1 == f:
            result[-1][1] = f
        else:
            result.append([f, f])
    return result


def points(obj, graph):
    """取评估后的真实姿势顶点，含蒙皮、形态和世界变换。"""
    current = obj.evaluated_get(graph)
    mesh = current.data
    p = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', p.ravel())
    m = np.asarray(current.matrix_world)
    return p @ m[:3,:3].T + m[:3,3]


def tree(xyz, obj, graph):
    """按本帧评估后的三角面建树，包括细分和其他改变面数的修改器。"""
    mesh = obj.evaluated_get(graph).data
    indices = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get('vertices', indices.ravel())
    return BVHTree.FromPolygons(xyz.tolist(), indices.tolist(), all_triangles=True)


def mask_reference(body, mod):
    """由绑定空间顶点组独立推算完整保留的身体三角面数和顶点数。"""
    assert mod.mode == 'VERTEX_GROUP' and not mod.use_smooth, mod.name
    group = body.vertex_groups[mod.vertex_group].index
    keep = np.array([any(w.group == group and w.weight > mod.threshold
                         for w in v.groups) for v in body.data.vertices])
    if mod.invert_vertex_group:
        keep = ~keep
    idx = np.empty((len(body.data.loop_triangles), 3), np.int32)
    body.data.loop_triangles.foreach_get('vertices', idx.ravel())
    count = int(keep[idx].all(axis=1).sum())
    assert 0 < count < len(idx), mod.name
    return int(keep.sum()), count


def visible(obj, desired):
    """同时检查视口实际可见性、对象显示标志和渲染开关。"""
    return obj.visible_get() == desired and obj.hide_viewport != desired and obj.hide_render != desired


def state(rig, body, attachments, graph):
    """记录 25 根世界骨矩阵、握点和剑的刚体矩阵及手形值。"""
    ar = rig.evaluated_get(graph)
    bones = np.stack([np.array(ar.matrix_world @ b.matrix) for b in ar.pose.bones])
    sockets = np.stack([np.array(o.evaluated_get(graph).matrix_world) for o in attachments])
    # 领口和护腕搭接形态随衣服变化，握姿保持同一组手指通道。
    shapes = np.array([k.value for k in body.data.shape_keys.key_blocks if k.name.startswith('Grip')])
    assert shapes.size >= 2
    return bones, sockets, shapes


def phase_signature(scene, rig, frame):
    """校验两段 NLA 的单倍速、起止与实际帧，161 按普攻首帧算。"""
    active = [s for t in rig.animation_data.nla_tracks if not t.mute for s in t.strips
              if not s.mute and s.frame_start <= frame <= s.frame_end]
    strip = max(active, key=lambda s: s.frame_start)
    start, end = (1, 161) if frame < 161 else (161, 201)
    return (scene.frame_current_final == frame and strip.frame_start == start and strip.frame_end == end
            and strip.action_frame_start == 1 and strip.action_frame_end == end-start+1
            and strip.scale == 1 and strip.repeat == 1 and not strip.use_animated_time
            and not strip.use_reverse and strip.action is not None)


def footwear(objects):
    """按足部骨骼和静止鞋底识别左右鞋，不依赖中文款式名。"""
    shoes = []
    for side in ('LeftFoot', 'RightFoot'):
        shoe, = [o for o in objects if o.vertex_groups.get(side) and min(p[2] for p in o.bound_box) < .005]
        shoes.append(shoe)
    return shoes


class Phase:
    """每个衣装的一个动作阶段只保留极值、风险帧区间和实际相交件名。"""

    def __init__(self):
        """接地、穿插和佩剑近距离分别统计。"""
        self.low = defaultdict(list)
        self.hits = defaultdict(list)
        self.minima = {}
        self.near = {}

    def sample(self, frame, objects, shoes, sword, graph):
        """每个剑部件对所有服装做包围盒初筛，对候选配对执行三角面测试。"""
        weapons = {}
        for key, obj in sword.items():
            p = points(obj, graph)
            weapons[key] = (p, p.min(axis=0), p.max(axis=0), tree(p, obj, graph))
        lows = {}
        for ob in objects:
            p = points(ob, graph)
            lo, hi = p.min(axis=0), p.max(axis=0)
            lows[ob] = float(lo[2])*1000
            if ob.name not in self.minima or lows[ob] < self.minima[ob.name][0]:
                self.minima[ob.name] = (lows[ob], frame)
            surface = None
            for key, (wp, wlo, whi, swordtree) in weapons.items():
                if np.any(wlo-hi > NEAR) or np.any(lo-whi > NEAR):
                    continue
                if surface is None:
                    surface = tree(p, ob, graph)
                pairs = swordtree.overlap(surface)
                if pairs:
                    self.hits[key, ob.name].append((frame, len(pairs)))
                # 近距只抽查剑顶点到衣面。无近点不能推断实际间距大于阈值。
                limit = self.near.get(key, (NEAR,))[0]
                close = wp[((wp >= lo-limit) & (wp <= hi+limit)).all(axis=1)]
                for v in close:
                    _, _, _, gap = surface.find_nearest(v, limit)
                    if gap is not None and gap < limit:
                        self.near[key] = (gap, frame, ob.name)
                        limit = gap
        cloth = min((h, o.name) for o,h in lows.items() if o not in shoes)
        self.low['cloth'].append((cloth[0], frame, cloth[1]))
        for side, ob in zip(('left_shoe', 'right_shoe'), shoes):
            self.low[side].append((lows[ob], frame, ob.name))
        self.low['support'].append((min(lows[s] for s in shoes), frame, ''))

    def report(self):
        """按相交对象和剑部件列区间与最严重一帧，并独立列接地风险。"""
        result = {}
        for key, rows in self.low.items():
            height, t, name = min(rows)
            data = dict(min_mm=round(height, 3), frame=t)
            if name:
                data['object'] = name
            else:
                data['max_mm'] = round(max(rows)[0], 3)
                data['above_3mm'] = ranges(f for h,f,_ in rows if h > 3)
            data['below_ground'] = ranges(f for h,f,_ in rows if h < -.001)
            result[key] = data
        result['piece_min_mm_and_frame'] = {
            k:[round(h,3),frame] for k,(h,frame) in self.minima.items()}
        collisions = []
        for (part, name), rows in self.hits.items():
            peak, frame = max((n,f) for f,n in rows)
            collisions.append(dict(part=part, garment=name, frames=ranges(f for f,_ in rows),
                                   peak_pairs=peak, peak_frame=frame))
        result['intersections'] = collisions
        result['sword_vertex_under_10mm'] = {
            part:dict(gap_mm=round(g*1000,3), frame=t, garment=name) for part,(g,t,name) in self.near.items()}
        return result


def run(path):
    """交错换装播放一次，每个时刻原地再切 0→1→2，分别核对姿态、驱动和几何。"""
    with path.open('rb') as source:
        digest = hashlib.file_digest(source,'sha256').hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    body, = [o for o in scene.objects if o.name.startswith('Motion06  |')]
    mount, = [o for o in scene.objects if o.parent_bone == 'WeaponSocket_R']
    adapter, = [o for o in mount.children if 'IronSword' in o.name]
    sword = {key:next(o for o in adapter.children if key in o.name.lower()) for key in PARTS}
    extras = [o for c in mount.children if c != adapter for o in c.children if o.type=='MESH']
    outfits = [o for o in scene.objects if 'look_id' in o]
    assert len(rig.pose.bones) == 25 and len(sword) == len(adapter.children) == 4
    assert set(o['look_id'] for o in outfits) == {0,1,2}
    assert len([m for m in body.modifiers if m.type == 'MASK']) == 3
    parent, = [c for c in scene.collection.children if c.name.startswith('08 ')]
    graph = bpy.context.evaluated_depsgraph_get()
    rig['Weapon'] = 1
    masks, parts, shoes, metadata, groups = [], [], [], [], []
    for i, name in enumerate(LOOKS):
        mod = body.modifiers['露肤 · '+name]
        ref = mask_reference(body, mod)
        active = [o for o in outfits if o['look_id'] == i]
        group, = [c for c in parent.children if c.name.startswith(str(i)+' · ')]
        assert set(group.objects) == set(active), group.name
        groups.append(group)
        masks.append((mod,ref))
        parts.append(active)
        shoes.append(footwear(active))
        metadata.append(dict(look_id=i, name=name, item_id=group['item_id'], objects=len(active),
                             source_triangles=sum(len(o.data.loop_triangles) for o in active),
                             body_vertices=ref[0], body_triangles=ref[1],
                             focus=[o.name for o in active if '金翼' in o.name or '披风' in o.name]))
    errors = defaultdict(list)
    reference = {}
    max_diff = np.zeros(3)
    stats = [[Phase(),Phase()] for _ in LOOKS]

    def select(t, i, mode):
        """仅操作 Outfit 属性和场景时间，保留资产内原有驱动。"""
        rig['Outfit'] = i
        rig.update_tag()
        scene.frame_set(t)
        flags = []
        if (rig.get('Outfit') != i or any(not visible(o, o['look_id'] == i) for o in outfits)
            or parent.hide_render or groups[i].hide_render):
            flags.append('outfit_visibility')
        if (not visible(body, True) or any(m.show_viewport != (i==j) or m.show_render != (i==j)
                                        for j,(m,_) in enumerate(masks))):
            flags.append('body_mask')
        mesh = body.evaluated_get(graph).data
        if (len(mesh.vertices), len(mesh.loop_triangles)) != masks[i][1]:
            flags.append('body_geometry')
        if (rig.get('Weapon') != 1 or any(not visible(o, True) for o in sword.values())
            or any(not visible(o, False) for o in extras)):
            flags.append('weapon_visibility')
        if not phase_signature(scene, rig, t):
            flags.append('phase')
        pose = state(rig, body, [mount,adapter,*sword.values()], graph)
        if t in reference:
            difference = np.array([np.max(np.abs(a-b)) for a,b in zip(reference[t], pose)])
            np.maximum(max_diff, difference, out=max_diff)
            flags.extend(name for name,d in zip(('bones','grip','hand_shapes'),difference) if d>1e-6)
        else:
            reference[t] = pose
        for flag in flags:
            errors[f'{mode}:{i}:{flag}'].append(t)

    for t in FRAMES:
        select(t, (t-1)%3, 'alternating')
    for t in FRAMES:
        for i in range(3):
            select(t, i, 'same_frame')
            if t == 1:
                metadata[i]['evaluated_triangles'] = sum(len(o.evaluated_get(graph).data.loop_triangles) for o in parts[i])
            stats[i][int(t>=161)].sample(t, parts[i], shoes[i], sword, graph)
    review = False
    for i, record in enumerate(metadata):
        for key, phase in zip(PHASES, stats[i]):
            check = phase.report()
            record[key] = check
            review |= bool(check['intersections'] or check['support']['above_3mm']
                           or check['support']['below_ground'] or check['cloth']['below_ground'])
    return dict(file=path.name, sha256=digest, blender=bpy.app.version_string,
                fps=scene.render.fps/scene.render.fps_base, phases={k:[r.start,r.stop-1] for k,r in PHASES.items()},
                sword_parts=list(sword), alternating_frames=201, same_frame_samples=603,
                pose_max_abs_diff=dict(zip(('bone_matrices','grip_and_sword_matrices','hand_shapes'),max_diff.tolist())),
                switch_errors={k:ranges(v) for k,v in errors.items()}, geometry_review=review,
                looks=metadata)


def main():
    """仅显式指定 .json 目标时写入报告，输入文件始终只读。"""
    args = sys.argv[sys.argv.index('--')+1:]
    if len(args) not in (1,2) or Path(args[0]).suffix.lower() != '.blend':
        raise ValueError('用法 -- 试装.blend [验收.json]')
    result = run(Path(args[0]).resolve())
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if len(args) == 2:
        output = Path(args[1]).resolve()
        if output.suffix.lower() != '.json':
            raise ValueError('输出需为 JSON')
        output.write_text(text+'\n', encoding='utf-8')
        print('FITTING',output,'switch_errors',len(result['switch_errors']),'geometry_review',result['geometry_review'])
    else:
        print(text)
    if result['switch_errors']:
        raise RuntimeError('换装、驱动或动作状态异常，详见报告')


if __name__ == '__main__':
    main()
