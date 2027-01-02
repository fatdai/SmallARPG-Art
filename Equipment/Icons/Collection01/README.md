# 断钟古道 · 全装备图标 01

[浏览装备图鉴](装备图标图鉴.html)　·　[154 件总览](Review/全部图标.png)　·　[三职业终局套装](Review/三职业.png)　·　[22 组试装缩略图](Review/Unity-22.png)　·　[原图与 ID 索引](装备图标索引.csv)

铁壁套的 8 张图沿用已确认的原件和 Unity GUID。本次补齐 146 件，包含 143 件逐一重绘的装备，以及核对形制、透明度和小图表现后采用的铁剑、裁决、炼狱战斧三件既有武器试稿。14 套共 104 件，普通装备 50 件。普通装备的三档品质共用原图，合计覆盖 254 条图鉴。玩家的背包、属性、掉落规则和穿戴槽保持原状。

## 看图与验收

- 打开[图鉴](装备图标图鉴.html)，按原名、试装名、物品 ID、职业、档位或部位筛选。点单件查看高清图和基础属性，按左右键切换。品质与说明由界面显示。可选背包 64 或装备栏 39 观看小尺寸。
- 游戏工程为 `C:\codes\ARPG`，固定 Unity 2022.3.62f3c1。打开 `Assets/Game/Scenes/Maps/L_Wilderness.unity` 并 Play。正式 HUD 出现后选「SmallARPG → Art → 装备图标试装」，原铁壁菜单也可用。点「上一组」「下一组」翻页，点背包格显示或试戴，点装备行模拟卸下。切页会恢复整组展示。B、C、收起或退出 Play 可返回。
- 试装复用正式抽屉及两种控件。按页读取 Sprite。每套装备一页，共 14 页。普通防具首饰按 T1 至 T5 共 5 页，普通武器按职业共 3 页。地图没有新增穿戴槽。试装不改变人物模型、存档和物品归属。正式发布不显示试装菜单。
- [试装图例](Review/equipment-icons-12.png)使用 Unity 场景相机与 Canvas 实拍。22 组均为 1600 × 900，布局缩放 1。全屏截图保留在 Review 中，浏览器预览不代替引擎滤镜验证。

## 美术与数据

| 部位 | 武器 | 头盔 | 铠甲 | 项链 | 手镯 | 戒指 | 腰带 | 靴子 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 独立图标 | 27 | 19 | 17 | 19 | 19 | 19 | 17 | 17 |

- [本轮 Source](Source) 只收录新增的 146 个物品 ID。另 8 张保留在[铁壁原目录](../../Warrior/Icons/Ironwall01/Source)。153 张为 1254 方图，星火腰带由原生 1536 × 1024 画布等宽补透明留白，输出 1536 方图。所有交付图均为独立透明 PNG。
- [制作记录](图标制作记录.json)保存内置图像生成工具的逐件提示词、参考路径及原始文件摘要。[铁壁八件](../../Warrior/Icons/Ironwall01/图标制作记录.json)和[武器试稿](../../Warrior/Icons/Trial01/图标制作记录.md)沿用原制作记录。以本项目原画、套装设计、武器模型图版和已认可的铁壁试装为依据。没有引入外部商业图标。
- 法师的天魔噬魂杖沿用拟名。道士的武器改用 04 放大版九件法器的外观名，保留策划原名和稳定 ID。物品变化以美术索引和装配表为准，未改游戏数值文件。太虚戒按原设计留开口。星陨法杖和行者护符各修订一次透明边缘，初稿和非方形腰带原图留在 [Originals](Originals)。
- [Sprites](Sprites) 是 154 件游戏导出图的逐字节副本，供本地图录使用。[物品索引](装备图标索引.csv)按 ID 列出对应条目、原图、GUID、Unity 路径、试装页和摘要。

## 更新流程

在本目录运行，需 Python、Pillow 与 FFmpeg。保留同级 `ARPG` 和 `ARPG_Art` 两个仓库。先以稳定 ID 对照项目策划、单件造型索引及整合版 04 的兵器表。按铁壁套配色与光照规范和各装备自己的形制重绘，交付前检查轮廓、透明孔洞、相似装备差异和小图。

1. `python -B Tools/Export.py <新输出目录>` 按半透明边界等比归一到 88% 左右，预乘透明度后用 Lanczos 导出 256 方图。默认跳过已存在的导出，不覆盖原画。首次从原始输入目录接收时，第三个命令行参数可指向按 ID 命名的已选稿目录。只用 Pillow 读取图像尺寸与通道。
2. 146 个文件放到游戏仓 `Assets/Game/Art/UI/EquipmentIcons`，原铁壁套 8 张在同级 Ironwall。首次导入时可在验证副本的 Assets/Editor 下放入 [ImportCollection.cs](Tools/ImportCollection.cs)，由固定版本 Unity 批处理调用 `-executeMethod ImportCollection.Run`。复用 Sprite 单图、sRGB、透明、Clamp、Trilinear、mipmap、无压缩、不可读设置。更新图像时保留 .meta 和 GUID。旧 Resources/Formal/Equipment 清单保持不变。
3. `python -B Tools/Catalog.py --pages` 输出编辑器用的 22 组清单。`python -B Tools/Catalog.py --index` 刷新本地图录数据。两个命令均可用 `--project <Unity 工程>` 指定测试副本。导出图同步至 Sprites，核对索引和进度表。运行 `python -B Tools/Catalog.py` 检查 154 组源图与小图的尺寸、通道、哈希、ID、GUID 和 254 条图鉴。
4. 运行工程现有 EditMode、PlayMode 及有图形设备的 `EquipmentIconPagesCoverEveryItem`，从 Unity 临时目录 SmallARPG 取每页的实拍图。刷新 Review 后，`python -B Tools/Package.py <新文件名.zip>` 生成可独立解压浏览的图鉴，包含全部源图和全部游戏小图。

## 本轮检查

[验证摘要](Review/Verification.json)记录实际测试结果。隔离副本的 EditMode 312/312、PlayMode 34/34 均通过，另以图形模式逐件切换、卸下和试戴 154 件物品，验证背包修订号、短页残留和首尾翻页。工作工程与已测副本的 299 个相关文件哈希一致。已核对 154 个 Sprite GUID 与两个新目录或索引 GUID 在项目内唯一。

GloomGateMedium 使用原项目 FontLicense.txt 指定的 Noto Sans SC Medium 2.004 和 SIL OFL 1.1。以相同原始 SHA-256 和 fontTools 4.69.1 将试装文字缺少的 54 个字加入子集。保留内部名称、GUID 与原有 1,173 个字形的轮廓及字宽。带图形的全量试装日志没有缺字告警。

浏览器核对 154 个物品详情、254 条图鉴记录、22 张截图，五个窗口宽度覆盖 320 至 1570 像素。装备图标完成不代表 3D 换装、动画接触或新存档已完成，相关进度见[总进度](../../../ArtDirection/Audit/装备制作进度.csv)。
