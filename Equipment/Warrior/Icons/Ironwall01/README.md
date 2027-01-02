# 铁壁套 · 八件装备图标 01

[交互图录](铁壁套.html)　·　[八件总览](Review/Ironwall.png)　·　[源图](Source)　·　[制作提示和参考](图标制作记录.json)　·　[逐件 ID、GUID 与哈希](Ironwall.js)

## 试装

在游戏工作副本中，使用 Unity 2022.3.62f3c1 打开 `Assets/Game/Scenes/Maps/L_Wilderness.unity` 并 Play。角色与 HUD 出现后，从菜单选「SmallARPG → Art → 铁壁套图标试装」。

背包区保留全部八张图。点击格子试戴，右上角放大当前选择，点击对应的装备行模拟卸下。按 B、C 或「收起」离开。界面直接复用 FormalHud 抽屉、背包按钮、装备行和 CanvasScaler，读入实际导出的 Sprite。试装只控制展示，战斗、背包、套装效果和存档均不变，人物保持地图原有外观。八个试装行不占用大地图三槽背包。浏览器内的小图由源图缩放，实际滤镜和屏幕像素以 Unity 截图为准。

| Unity 画面 | Canvas 缩放 | 背包图标 | 装备栏图标 |
| --- | ---: | ---: | ---: |
| [1280 × 720](Review/ironwall-1280.png) | 0.8 | 51.2 px | 31.2 px |
| [1600 × 900](Review/ironwall-1600.png) | 1.0 | 64 px | 39 px |
| [1920 × 1080](Review/ironwall-1920.png) | 1.2 | 76.8 px | 46.8 px |

上表采用 Unity 图形模式下的场景相机、目标纹理和实际 Canvas 缩放值，图标列为缩放后的布局尺寸。图片保留完整画面。最小档下护腕的宽筒与指环的通孔仍能区分，坠饰依靠完整的绳圈和下垂盾牌识别。细小铆钉和缝线主要在放大图中可见。当前 HUD 没有新策划的品质框，尚未覆盖后续品质装饰遮挡。

## 制作与导出

- 本轮使用内置图像生成工具，依据项目现有铁壁战剑原画、战士配件稿、角色试装和透明铁剑试稿逐件重绘。没有引入外部商业图标。首版坠饰的绳圈上沿有白色半透明残留，[该稿](Review/NecklaceAlphaDraft.png)仅供追溯。二次透明底修正后的图用于交付。
- 遵循统一的左上光、冷钢、铜包边和深棕皮革。五边盾纹在剑格、额心、坠饰、扣件和戒面重复。重甲采用模型的双层圆肩及靛蓝内衬。四钉剑格和六边尾锤均沿用铁壁战剑。
- [原始透明 PNG](Source) 每件 1254 × 1254，文件名为物品稳定 ID。原始属性和部位来自游戏仓 `策划/装备数据.json`，不因 UI 试装改变。运行时图为 256 × 256 RGBA，Alpha ≥ 128 的有效范围长边约 88%。脚本只用 Pillow 读尺寸与透明范围，FFmpeg 预乘透明度后以 Lanczos 等比导出，留白对称。
- 在本目录运行 `./Export.ps1 -Destination <新目录>` 输出 PNG。游戏仓路径为 `Assets/Game/Art/UI/Ironwall/`。不放进旧 `Resources/Formal/Equipment`，避免旧十件图标校验冲突。首次导入可把 [ImportIronwall.cs](ImportIronwall.cs) 放入隔离工程的 Assets/Editor 并执行 `-executeMethod ImportIronwall.Run`。Unity 按单图 Sprite、sRGB、透明、Clamp、多级纹理、Trilinear、不压缩、不可读导入。以后更新就地替换 PNG，保留 Unity 生成的 .meta。
- [检查脚本](CheckIcons.py) 从同级游戏仓读取装备数据和导入结果。执行 `python -B CheckIcons.py` 核对来源、图鉴、透明通道、外框、哈希、Sprite 元数据和截图。确认新版本后用 `--index` 刷新图录数据。图录和原图相对路径可整体移动。

## 验证记录

[测试摘要](Review/Tests.json) 来自当前游戏仓的独立副本。首轮冷导入时 C1 资源还未就绪，按现有 CI 的 DeferredAssetImport.InitializeForBatch 重新导入 Hero.m06 后重跑。没有改动主角资源或地图。带图形的试装用例通过，另跑全量 EditMode 312/312、PlayMode 33/33，均无跳过。已检查八件的加载、卸下、试戴、详情名称、两种图标尺寸，离开后旧铜戒与背包版本号不变。地图原有十项主角行为测试通过。已有 Unity 场景没有被关闭。

GloomGateMedium 原字库缺「壁、腕、铠」。沿用游戏仓 `Assets/Game/Art/UI/FontLicense.txt` 对应的 Noto Sans SC Medium 2.004、SIL OFL 1.1 与原始 SHA-256，用 fontTools 4.69.1 重新生成同名字库，只增加 U+58C1、U+8155、U+94E0。原 1,126 个字符映射与 1,170 个字形的轮廓、水平度量保持一致，GUID 不变。捕获日志无缺字告警。

本轮 8 件待美术验收，余下 146 个物品 ID 还需制作或复核。早期铁剑、裁决和炼狱战斧仍为试稿。已确认道门九器的放大比例。非施法动作接触问题沿用[道门九器记录](../../../../Characters/Motion06_Armory/道门九器.md)。
