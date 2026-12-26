# C2 真实独立装备模型

3件原创可见装备网格，与 C1 已通过真实 Unity Generic Avatar/武器绑定规范一致。可编辑 Blender 源和独立 FBX，非概念图。实际 Blender FBX 回读 3/3 通过，独立饰品的 Chest 绑定原点已用 C1 源骨骼验证；待游戏侧真实 Unity 验收。

![真实模型预览](Preview/Equipment_Overview.png)

- `eq.weapon.sentinel_spear01`：亡灵哨兵武器，1.35m 长，握点原点，native Blender +Z 映射 Unity local +Y，`WeaponSocket_R` 绑定，500 tris。可调游戏动作姿态，但不得改变逻辑根或攻击距离。
- `eq.accessory.copper_amulet01`：铜制琥珀护符，实际环链、镶嵌围框、宝石棱面，1502 tris（完整连接链节；MVP 单角色饰品）。
- `eq.accessory.jade_charm01`：绳结/旧铜/翡翠吊坠，实际绳体与浮雕曲线，984 tris。
- 饰品都挂在 `Chest` 骨骼，**不是** BackSocket。局部绘制原点为饰品链中心；Manifest 的 `mountAnchorRootXYZ=[0,1.40,0.215]` 与 `mountRotationRootQuaternion=[0,0,0,1]` 是角色根空间静止姿势（Unity X,Y,Z），应在初始 T-pose/未运行动画实例中根据 Chest 的逆变换求出 localPosition/localRotation，然后沿用该 local Transform 跟随 Animator。不要直接把 root-space XYZ 用作骨骼 localPosition。在实际玩家与两种 armor 上验证无遮挡/严重穿插。两种饰品互斥装备槽。
- 材质共享 MAT_C2_EquipmentAtlas + 512²原创色纹图集；显式 UV、全部真实三角形，没有外部模型/贴图。打包纹理可编辑源文件三个独立集合（查看单个时隔离集合）。

`Manifest/equipment.json` 记录 stable ID、模型路径、素材哈希、三角面数、几何范围、绑定骨、安装原点。《validation.json》真实 Blender 4.3.2 回读严格检查根恒等、所有非退化三角面、实际 source/export 顶点与带符号体积一致、纹理/UV。Chest attachment 数学验证源真实 Attack1 状态随骨移动约0.05m。程序侧真实 Unity Import、挂载、换装与动作仍须通过。

复现（Blender4.3.2/Python3+Pillow）：
```
blender -b -t 4 --python-exit-code 9 --python Source/Blender/build_equipment.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/verify_equipment.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/render_equipment.py
python Source/Blender/compose_preview.py
```
