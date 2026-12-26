# MapKit02 · 幽林关隘正式地图模块（一轮生产候选）

在 MapKit01 v0.2（真实 Unity CI #17 已通过）的尺寸、Pivot、三角面规范基础上扩充。25 件原创可编辑模型，包括 8 种地表（草、泥、草泥直线/内外角、两种石砖、泥石过渡）、17件建筑/营地/自然/地标。原 MapKit01 文件与 ID 保持不变。此批在 Blender 真实导出/回读全部通过；**尚待新批次真实 Unity 导入验收，不能将 MapKit01 CI 结果代替 MapKit02。**

![地表](Preview/Terrain_Overview.png)
![环境模块](Preview/Environment_Overview.png)
![实际拼装预览](Preview/Assembly_Review.png)

## 文件
- `Source/Blender/MapKit02.blend`：25 独立可编辑场景 + 地表/营地/关隘拼装场景、打包纹理。
- `Export/FBX/`：25 个实际 FBX 7.4，1m网格，根恒等；所有显式三角面，适合真实 Unity 导入。
- `Export/Textures/`：原创地表图集 2048×1024，两像素以上保护区、地表角类型约定；共享 1024×1024 材质图集暖灰石/旧铜/棕木/松绿。新材质名 MAT_M02_Atlas、MAT_M02_Terrain，分别绑定相应 BaseColor。
- `Manifest/mapkit02.json`：资产 ID、源/模型路径、精确几何包围盒、根与部件 Pivot、允许 yaw、静/动态占地、连接家族、地表角类型、材质和贴图绑定、SHA256。
- `Manifest/validation.json`：Blender 4.3.2 真 FBX 重导入结果。25/25 通过尺寸、源导出顶点集合与带符号体积、正绕序、显式三角面、UV、材质贴图、四方向占地；门扇铰链/通道及新树冠净空独立验证。
- `Source/Blender/*.py`：独立原创建模、贴图、FBX校验、实际渲染可复现脚本。概念方向同 MapKit01，纹理与形状增加手绘笔触/地形变化。

## 接入
1. 仅同步审核好的 Export、Manifest 到 Game 运行时目录，保留旧 .meta。材质使用 URP/Lit；地表图集需 Clamp/合理 mip，生成纹理已有 guard band。不要使用模型自动生成材质来代替显式绑定。
2. `terrainCornerTypes` 以 Unity +Z = North，+X = East，旋转同根 yaw。纯草/泥/石地表和过渡均可走；石砖变体边缘使用同一砂浆色。草/泥交错用直边、内外角；不混搭有不匹配角类别的相邻边。地表 1×1、顶Y=0、底Y=-.12。
3. `connectorFamily` 区分石墙、木栅栏、尖木墙；端件与旧石墙截面兼容。新拱门 3×1，静格(0,0),(2,0)，动态(1,0)，Frame/DoorLeaf_L/DoorLeaf_R，通道净高 2.16m，1368 tris。
4. 松树2 Trunk/Canopy 分离，树干/根只占一格，整个 canopy >1.9m。草丛/矮灌木无静格、可叠在地表。营地篝火/Brazier 的 Flame 可独立赋暖色发光/特效；箱盖 Lid 可独立动画，基础静格不变。扶正 Prefab，不以负缩放补偿。
5. 25件均需真实 Unity import 报告，校验 actual triangles/mesh parts/occupied cells/yaw/no warnings，场景实际运行。渲染包不是完整正式玩法场景；地图布局、碰撞 Bake、传送、战斗程序由 Game 侧整合。

## 复现
Python3 + Pillow/NumPy、Blender4.3.2：
```
python Source/Blender/generate_textures.py
blender -b -t 6 --python-exit-code 9 --python Source/Blender/build_mapkit02.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/verify_mapkit02.py
blender -b -t 6 --python-exit-code 9 --python Source/Blender/render_previews.py
python Source/Blender/compose_previews.py
```
预算是首轮实测几何，不是性能实测；均原创、未引入第三方商业模型或截图。
