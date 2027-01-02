"""基于 v02 建独立试衣源文件。已有目标只复核，始终保护原件。"""
from pathlib import Path
import hashlib
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_motion06 import ART, V02, bank_report, correspondence, vertices

OUT = ART / "Characters/Warrior/Motion06_Template/Motion06_Fitting_v01.blend"
CAMERAS = {
    "F1  |  正面": (0, 9, 0),
    "F2  |  右侧": (9, 0, 0),
    "F3  |  背面": (0, -9, 0),
    "F4  |  俯角近景": (10, 10, 12),
    "F5  |  大地图等距": (10, 10, 12),
}


def load(path):
    """禁用文件脚本，取得标准人物和唯一骨架。"""
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True, use_scripts=False)
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == "ARMATURE"]
    body, = [o for o in scene.objects if o.name.startswith("Motion06  |")]
    assert rig["Weapon"] == 1 and scene.render.fps == 50 and len(bpy.data.actions) == 2
    assert not any(i.type == "IMAGE" and not i.packed_file for i in bpy.data.images)
    assert body.modifiers[0].object == rig
    return scene, rig, body


def snapshot(scene, rig, body):
    """录出全部 201 帧的骨骼世界矩阵、身体位置及铁剑握点，用于回读比对。"""
    grip, = [o for o in scene.objects if o.name.startswith("Weapon mount")]
    sword, = [o for o in scene.objects if o.type == "EMPTY" and o.name.startswith("01  IronSword")]
    signature = hashlib.sha256()
    for frame in range(1, 202):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        for bone in rig.pose.bones:
            signature.update(np.asarray(rig.matrix_world @ bone.matrix, dtype="<f4").tobytes())
        for mount in (grip, sword):
            signature.update(np.asarray(mount.matrix_world, dtype="<f4").tobytes())
        signature.update(vertices(body.evaluated_get(graph).data).tobytes())
    scene.frame_set(1)
    return signature.hexdigest()


def reference_fields(data):
    """给身体面和角点附上 604 原始文件序号。重甲保留表仅作参考。"""
    _, faces, keep, _, _ = data
    retained = set(map(tuple, keep))
    return [
        ("M06_BodyFace", "INT", "FACE", np.arange(len(faces), dtype=np.int32)),
        ("M06_BankVertex", "INT", "CORNER", faces.ravel().astype(np.int32)),
        ("M06_KeepHeavyReference", "BOOLEAN", "FACE",
         np.array([tuple(face) in retained for face in faces], dtype=bool)),
    ]


def prepare(scene, body, fields):
    """增加不参与变形的查找标记、独立工作集合、同尺度机位与说明。"""
    for label, kind, domain, values in fields:
        attr = body.data.attributes.new(label, kind, domain)
        attr.data.foreach_set("value", values)
    body.data.update()
    scene.collection.children.link(bpy.data.collections.new("08  衣装  |  Outfits"))
    cameras, = [c for c in scene.collection.children if c.name.startswith("07 ")]
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    for label, offset in CAMERAS.items():
        data = bpy.data.cameras.new(label)
        cam = bpy.data.objects.new(label, data)
        cameras.objects.link(cam)
        cam.location = Vector((0, 0, .90)) + Vector(offset)
        cam.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
        data.type = "ORTHO"
        data.ortho_scale = (8.40 if label.startswith("F5") else 2.16) * 16 / 9
        data.passepartout_alpha = 1
        cam.hide_set(True)
    bpy.data.texts.new("00  试衣台说明").write("""Motion06  ·  试衣母版 01
保留 v02 的单骨架、身体、NLA、握点、灯光与 C 版铁剑。尚未装入新服装。
另存款式副本后在 08 衣装集合制作。沿用现有骨架。不要改本体拓扑。
选用相机数据块 F1 至 F5 观察正面、侧面、背面、俯角近景和大地图等距。F5 是取景推算，不含 Unity 场景与画质。
身体的 M06_BodyFace 是游戏原包面号，M06_BankVertex 是角点对应的 UV 拆点号。
M06_KeepHeavyReference 的真值为旧重甲下仍显示的面。为每件新衣服另做独立遮挡。
1–160 待机，161–200 下劈，177 命中，201 回首姿。两条动作是原 v02，尚未修订。
自定义 Weapon 保持 1。其他两项为旧试握体，动态验收必须使用各自独立模型。
""")


def main():
    """新建或复核试衣母版，确保网格寻址与原动画保持一致。"""
    bank, data = bank_report()
    scene, rig, body = load(V02)
    assert list(rig.data.bones.keys()) == bank["bones"]
    base = correspondence(body, data)
    fields = reference_fields(data)
    original = snapshot(scene, rig, body)
    if not OUT.exists():
        prepare(scene, body, fields)
        OUT.parent.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True, copy=True, check_existing=False)
    scene, rig, body = load(OUT)
    assert list(rig.data.bones.keys()) == bank["bones"] and correspondence(body, data) == base
    for name, kind, domain, expected in fields:
        attr = body.data.attributes[name]
        read = np.empty_like(expected)
        attr.data.foreach_get("value", read)
        assert (attr.domain, attr.data_type) == (domain, kind) and np.array_equal(read, expected)
    assert all(name in scene.objects for name in CAMERAS)
    tested = snapshot(scene, rig, body)
    print("201 frames v02:", original, "template:", tested)
    assert original == tested
    print("FITTING TEMPLATE VERIFIED", OUT, base)


if __name__ == "__main__":
    main()
