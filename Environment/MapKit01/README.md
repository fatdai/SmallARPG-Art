# MapKit01 — 原创地图模块样板 v0.2

第一批实际 3D 美术资源，按 [地图美术制作规范 v0.1](MapArtStandard-v0.1.md) 制作。此版本修复 v0.1 Unity 实测发现的坐标反转、树冠非平面多边形丢失以及树冠净空不足，是待联合验收的试制资产，不是最终量产资源，也不是完整「幽林关隘」场景。视觉效果为原创的风格化中低多边形模型：暖灰/苔藓石、棕木、铜饰、低饱和青绿色。实际模型效果以 Blender 渲染为准，不等同于概念图的精雕程度。

![六类模型实际渲染](Preview/Boards/00_Six_Asset_Overview.png)
![11×7 拼装夹具实际渲染](Preview/Boards/Assembly_Review.png)

## 文件与使用

- `Source/Blender/MapKit01.blend`：可编辑源文件（Blender 4.3.2），独立资产场景 ×6、11×7 拼装场景、两张打包纹理。切换 Scene 查看和修改对应资产；拼装场景用 1.75m 参考体表示比例，参考体不在 FBX 内。
- `Export/FBX/`：真实 FBX 7.4 模型 ×6，单位米，逻辑根锚点为首格中心，Y-up 导出；源 Blender 采用 Z-up、逻辑 XZ 映射 (x,-z,y)；仅在临时导出副本中对 Blender Y 镜像，同时反转三角面绕序、校验法线/部件 Pivot。依据 v0.1 Unity 实测坐标关系修正，不通过逻辑根负缩放补偿。全部 FBX 面已显式三角化。门框/两门扇有独立网格和合页原点，松树树干/树冠独立网格。FBX 内的纹理引用均为可搬移相对路径。
- `Export/Textures/`：两张原创 1024×1024 base-color PNG（共享材质图集、可重复铺地石纹）。地砖纹理四边像素严格相等。没有直接烘焙方向性阳光/长阴影。此轮保持已审核材质及纹理不变，仅 BaseColor，Normal/Mask/LOD 暂不提供。
- `Preview/Boards/`：全部为实际模型的 Blender 正交渲染；含每件资产四视图和实测尺寸、占地示意、门开合示意、拼接图。
- `Concepts/`：经用户确认风格的概念图缩略版，仅作方向参考，非实际引擎渲染或资产导出。
- `Manifest/mapkit01.json`：稳定 ID、实测视觉 AABB、逻辑占地、根/部件 Pivot、三角面数、材质纹理、FBX SHA256。**这不是当前游戏 MapData JSON schema**，用于生产交接。逻辑数据在游戏工程的 Prefab/MapFootprint 上确定。
- `Manifest/validation.json`：Blender 真正重导入 6 个 FBX 的检查结果，保留了尺寸、UV、纹理和 Pivot 验证。
- `Source/Blender/*.py`：可复现的原创网格/UV/纹理/渲染板生成及校验脚本（未使用外部模型或未授权贴图）。

## 六类交付

| 资产 | FBX 三角面数 | 几何实测 X×Y×Z (m) | 静态占地 | 动态占地 |
|---|---:|---|---|---|
| 石质地面 1×1 | 12 | 1×0.12×1，顶面Y=0 | 无 | 无 |
| 直墙 2×1 | 772 | 2×1.3×0.75 | (0,0),(1,0) | 无 |
| L 型转角 2×2 | 1192 | 2×1.3×1.875（3格L型） | (0,0),(1,0),(0,1) | 无 |
| 木门 3×1 | 1548 | 3×2.48×0.83 | (0,0),(2,0) | (1,0) |
| 松树 | 820 | 约2.61×4.34×2.57 | (0,0) | 无 |
| 苔藓岩石 | 136 | 约1.80×1.09×0.85 | (0,0),(1,0) | 无 |

门体 1548 tris 略高于建议的 1500 tris 初始预算（3.2%），保留独立合页和可读铜饰细节；如实际 Unity 测试有性能需求，再简化饰件或做 LOD。松树悬空树冠不写入静态占地，整个树冠最低处 1.929783m，较 1.75m 角色参考高度净空约 0.18m。树冠的 8 个 18 边形封口明确三角化，预期 Canopy 704 + Trunk 116 = 820 tris，不能通过降低清单计数掩盖丢面。

## Unity 接入（待联合验证）

1. 原始仓库只保留设计与模型源文件。经美术审核后把 `Export/FBX`、`Export/Textures` 同步到 SmallARPG 私有游戏工程的美术目录，保持子文件夹相对结构及 Unity .meta；不直接从外部仓库运行代码或 Runner。
2. 实测 Unity 2022.3.62f3c1 导入 1×1 地砖模型及直墙长度、+Z 朝向、根 Transform；v0.2 必须用真实 Unity 验证 X/Z 方向、六个模型实际三角面数量、独立部件 Pivot；任何自交/丢面警告均为失败。不得用负缩放或额外旋转隐藏错误。FBX 内相对纹理路径供导入参考，建议项目中显式建立 URP/Lit 材质并绑定 BaseColor，之后统一共享实例。
3. 按本 Manifest 的静态局部格集合应用 MapFootprint；门的动态格由放置锚点及 90° 朝向转换成地图坐标，固定门柱不可误写为动态格。门扇开关可由当前 MapDoor 启停门扇 Visual，或以后采用合页动画；禁止改变基础静态格。
4. 用 1m 网格搭一小块图，验证直墙端点拼接、地砖重复、所有四方向转角、UV 接缝、占地预览和 Bake。以真实 Unity 的相机表现、角色遮挡/寻路与 PlayMode 为最终门槛，**本仓库 v0.2 Blender 回读 6/6 通过（全部显式三角面、原始坐标集合、带符号体积、正确绕序、四种旋转、门扇合页与开放通道、树冠净空），但不等于 Unity 已验收**。
5. 通过这六类样板联合验收后，再扩展草地、泥路、过渡地面、栅栏、营地及遗迹等正式地图模块。

## 复现

从本文件目录执行（Python 3 + Pillow + NumPy、Blender 4.3+）：

```bash
python Source/Blender/generate_textures.py
blender -b -t 6 --python-exit-code 9 --python Source/Blender/build_mapkit.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/verify_fbx.py
python Source/Blender/compose_previews.py
```

仅重新生成/导出模型，可给 build_mapkit.py 加 `-- --no-renders`。渲染中间图由脚本生成，Git 只保存最终交付板。预览字体使用 Noto Sans CJK；可通过 FONT_PATH 环境变量指定本机字体文件（需支持中文字符）。

**来源记录**：网格与 UV、材质纹理、渲染均为此项目的原创代码辅助制作；概念图为此项目此前原创生成的参考图。无第三方商业角色/模型、无图库贴图、无插件购买或账户密钥集成。

## v0.2 修复范围

参见 [v0.2 导出补充规范](MapArtStandard-v0.2-addendum.md)。本分支保留稳定 ID/目录/文件名称，v0.1 固定提交不变。美术批量生产须等待新版 Unity 实测联合验收。
