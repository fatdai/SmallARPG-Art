"""只读评估战士九把 GLB 在 Motion06 v02 单手握点上的风险。用 Blender 5.0.0 运行，不保存场景。"""
import csv
import io
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
SOURCE = ART / 'Characters/Warrior/Motion06_JianC/Motion06_OneHand_Idle_Smash_v02.blend'


def read_mesh(path):
    """读取本批原点已对齐的静态 GLB，转换回 Blender 米制坐标。"""
    data = path.read_bytes()
    magic, version, size, n, chunk = unpack_from('<5I', data)
    assert (magic, version, size, chunk) == (0x46546C67, 2, len(data), 0x4E4F534A)
    doc = json.loads(data[20:20+n])
    start = 28+n
    assert unpack_from('<I', data, start-4)[0] == 0x004E4942
    assert all(not set(node).intersection({'matrix','scale','rotation','translation','children'}) for node in doc['nodes'])
    assert sorted(node['mesh'] for node in doc['nodes']) == list(range(len(doc['meshes'])))

    def array(idx, code, dtype, dim):
        """仅支持本批紧密排列的浮点坐标和整型三角面。"""
        a = doc['accessors'][idx]
        b = doc['bufferViews'][a['bufferView']]
        assert a['componentType'] == code and b['buffer'] == 0 and 'sparse' not in a
        assert 'byteStride' not in b or b['byteStride'] == dim * np.dtype(dtype).itemsize
        offset = start + b.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(data, dtype, a['count']*dim, offset).reshape(-1,dim)

    verts, faces, offset = [], [], 0
    for m in doc['meshes']:
        for part in m['primitives']:
            assert part.get('mode', 4) == 4
            p = array(part['attributes']['POSITION'], 5126, '<f4', 3)
            pts = p[:, [0,2,1]] * np.array([1,-1,1])
            f = array(part['indices'], 5123, '<u2', 1).astype(int).reshape(-1,3)
            verts.append(pts)
            faces.append(f+offset)
            offset += len(pts)
    item = doc['nodes'][0]['extras']['item_id']
    vs, fs = np.concatenate(verts), np.concatenate(faces)
    digest = sha256(data).hexdigest()
    if path.stem != 'IronSword_C':
        valid = json.loads((path.parent/'Validation.json').read_text(encoding='utf-8-sig'))
        assert valid['item'] == item and valid['glb_sha256'].lower() == digest and valid['triangles'] == len(fs)
        assert abs(valid['length_cm'] - np.ptp(vs[:, 2])*100) < .005
    return item, vs, fs, digest


def spans(frames):
    """把连续命中帧记为闭区间。"""
    ranges=[]
    for t in frames:
        if ranges and t == ranges[-1][1]+1:
            ranges[-1][1]=t
        else:
            ranges.append([t,t])
    return ' '.join(str(a) if a==b else f'{a}-{b}' for a,b in ranges) or '无'


def audit():
    """以 v02 原握点为基准，检查每个整数帧的身体三角面相交与武器最低点。"""
    scene=bpy.context.scene
    assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()
    assert scene.render.fps==50 and len(bpy.data.armatures)==1
    skin=next(o for o in scene.objects if o.name.startswith('Motion06') and o.type=='MESH')
    grip=next(o for o in scene.objects if o.parent_bone=='WeaponSocket_R')
    slots={int(o['Slot']):o for o in grip.children}
    right=skin.vertex_groups['RightHand'].index
    is_hand=np.array([max(v.groups,key=lambda g:g.weight).group == right for v in skin.data.vertices])
    tris=np.array([p.vertices[:] for p in skin.data.polygons])
    fingers=is_hand[tris].all(axis=1)
    arms=ART/'Equipment/Warrior/Weapons'
    paths=sorted(arms.glob('*/Blender/**/*.glb'))
    assert len(paths)==9
    items=[]
    for path in paths:
        item,vertices,faces,digest=read_mesh(path)
        slot={'IronSword_C':1,'SteelAxe':2,'Judgment':3}.get(path.stem)
        basis=np.array(slots[slot].matrix_basis if slot else np.eye(4))
        assert np.allclose(np.linalg.norm(basis[:3,:3],axis=0),1)
        pts=vertices@basis[:3,:3].T+basis[:3,3]
        items.append(dict(id=item, src=path.relative_to(ART).as_posix(), digest=digest, slot=slot,
                          tree=BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True),
                          verts=pts, hand=[],other=[],floor=[],minframe=[]))
    for frame in range(1,202):
        scene.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        body=skin.evaluated_get(graph)
        xyz=np.empty(len(body.data.vertices)*3,dtype=np.float32)
        body.data.vertices.foreach_get('co',xyz)
        transform=np.array(grip.matrix_world.inverted() @ body.matrix_world)
        local=xyz.reshape(-1,3)@transform[:3,:3].T+transform[:3,3]
        body_tree=BVHTree.FromPolygons(local.tolist(),tris.tolist(),all_triangles=True)
        zm=np.array(grip.matrix_world)[2]
        for asset in items:
            pairs=body_tree.overlap(asset['tree'])
            if pairs:
                h=fingers[np.fromiter((pair[0] for pair in pairs),dtype=int)]
                if h.any(): asset['hand'].append(frame)
                if not h.all(): asset['other'].append(frame)
            minz=(asset['verts']@zm[:3]).min()+zm[3]
            asset['minframe'].append(minz)
            if minz<0: asset['floor'].append(frame)
    print('[MotionAudit] right elbow angle at 174,177,179')
    actor=next(o for o in scene.objects if o.type=='ARMATURE')
    for t in [174,177,179]:
        scene.frame_set(t)
        s,e,w=[actor.pose.bones[b].head.copy() for b in ('RightUpperArm','RightLowerArm','RightHand')]
        print('[MotionAudit]',t,round(np.degrees((s-e).angle(w-e)),2))
    output=HERE/'九武器单手基线.csv'
    with io.StringIO(newline='') as table:
        writer=csv.writer(table)
        writer.writerow(['装备ID','美术仓相对路径','文件SHA256','v02适配槽','总帧数','右手相交帧数','右手相交区间','其他身体相交帧数','其他身体相交区间','最低点米','最低帧','低于地面帧数','低于地面区间'])
        for a in items:
            row=[a['id'],a['src'],a['digest'],a['slot'] or '原点直挂',len(a['minframe']),
                 len(a['hand']),spans(a['hand']),len(a['other']),spans(a['other']),round(min(a['minframe']),5),
                 int(np.argmin(a['minframe']))+1,len(a['floor']),spans(a['floor'])]
            writer.writerow(row)
            print('[MotionAudit]',a['id'],row[4:])
        contents = table.getvalue().encode('utf-8-sig')
    if output.exists():
        if contents != output.read_bytes():
            raise RuntimeError('本次结果与已有基线不一致，已保留原文件。请先核实版本。')
        print('[MotionAudit] CSV matched.')
    else:
        with output.open('xb') as stream:
            stream.write(contents)


if __name__=='__main__':
    audit()
