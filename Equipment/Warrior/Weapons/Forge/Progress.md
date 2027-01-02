# 战士武器 · Blender 制作进度

基准角色 175 cm。原点在握持中心，主轴向 +Z，正视从 −Y 看向原点。铁剑 C 版只读。优先按总长和指定宽度制作，其余比例参照原画。

| 顺序 | 名称 | 制作 | 回导 | 渲染复核 |
|---|---|---|---|---|
| 02 | 铁壁战剑 | 1760 三角面 | 通过 | 已复核 5 视图、36 帧 |
| 03 | 精钢战斧 | 2692 三角面 | 通过 | 已复核 5 视图、36 帧 |
| 05 | 裁决 | 4248 三角面 | 通过 | 已复核 5 视图、36 帧 |
| 06 | 镇岳巨斧 | 1864 三角面 | 通过 | 刃面下角已修正，5 视图、36 帧 |
| 04 | 虎啸战斧 | 16476 三角面 | 通过 | 已复核 5 视图、36 帧 |
| 07 | 寒铁重斩 | 11544 三角面 | 通过 | 已复核刀槽末端、5 视图、36 帧 |
| 08 | 赤霄战斧 | 22760 三角面 | 通过 | 已复核柄芯与祥云、5 视图、36 帧 |
| 09 | 炼狱战斧 | 24524 三角面 | 通过 | 背甲与颈甲已修正，5 视图、36 帧 |

**8/8 已完成制作与技术复核，待龙哥统一审美术。** 打开[九件模型验收页](../战士武器模型验收.html)可对照原画、查看单件、切换底色和旋转。另有[同尺预览](../九件武器同尺预览.png)。铁剑 C 版沿用原有模型、图片及历史转台帧，未改动原件。

## 文件与实测值

尺寸为 Blender 整件包围范围，按高 × 宽 × 厚排列，单位 cm。每件共用一个材质。各贴图均为 2048 × 2048，包括基础色、粗糙度与金属度合图、切线空间法线。06 至 09 多一张静态发光图。

| 兵器 | 整件尺寸 | 三角面 | 材质 / 贴图 | 制作文件 | 实际渲染 | 复核 |
|---|---|---:|---|---|---|---|
| 02 铁壁战剑 | 105 × 24.32 × 7.10 | 1760 | 1 / 3 | [源文件](../02_IronwallSword/Blender/IronwallSword.blend) · [GLB](../02_IronwallSword/Blender/IronwallSword.glb) · [脚本](../02_IronwallSword/Blender/Build.py) | [正视](../02_IronwallSword/Blender/Front.png) · [侧视](../02_IronwallSword/Blender/Side.png) · [斜视](../02_IronwallSword/Blender/Studio.png) · [装饰](../02_IronwallSword/Blender/Detail.png) · [握柄](../02_IronwallSword/Blender/Grip.png) · [转台](../02_IronwallSword/Blender/Preview.html) | [通过](../02_IronwallSword/Blender/Validation.json) |
| 03 精钢战斧 | 105 × 40.10 × 8.82 | 2692 | 1 / 3 | [源文件](../03_SteelAxe/Blender/SteelAxe.blend) · [GLB](../03_SteelAxe/Blender/SteelAxe.glb) · [脚本](../03_SteelAxe/Blender/Build.py) | [正视](../03_SteelAxe/Blender/Front.png) · [侧视](../03_SteelAxe/Blender/Side.png) · [斜视](../03_SteelAxe/Blender/Studio.png) · [装饰](../03_SteelAxe/Blender/Detail.png) · [握柄](../03_SteelAxe/Blender/Grip.png) · [转台](../03_SteelAxe/Blender/Preview.html) | [通过](../03_SteelAxe/Blender/Validation.json) |
| 04 虎啸战斧 | 122.50 × 57.29 × 20.93 | 16476 | 1 / 3 | [源文件](../04_TigerAxe/Blender/TigerAxe.blend) · [GLB](../04_TigerAxe/Blender/TigerAxe.glb) · [脚本](../04_TigerAxe/Blender/Build.py) | [正视](../04_TigerAxe/Blender/Front.png) · [侧视](../04_TigerAxe/Blender/Side.png) · [斜视](../04_TigerAxe/Blender/Studio.png) · [装饰](../04_TigerAxe/Blender/Detail.png) · [握柄](../04_TigerAxe/Blender/Grip.png) · [转台](../04_TigerAxe/Blender/Preview.html) | [通过](../04_TigerAxe/Blender/Validation.json) |
| 05 裁决 | 131.25 × 19.61 × 19.00 | 4248 | 1 / 3 | [源文件](../05_Judgment/Blender/Judgment.blend) · [GLB](../05_Judgment/Blender/Judgment.glb) · [脚本](../05_Judgment/Blender/Build.py) | [正视](../05_Judgment/Blender/Front.png) · [侧视](../05_Judgment/Blender/Side.png) · [斜视](../05_Judgment/Blender/Studio.png) · [装饰](../05_Judgment/Blender/Detail.png) · [握柄](../05_Judgment/Blender/Grip.png) · [转台](../05_Judgment/Blender/Preview.html) | [通过](../05_Judgment/Blender/Validation.json) |
| 06 镇岳巨斧 | 157.50 × 66.50 × 17.03 | 1864 | 1 / 4 | [源文件](../06_ZhenyueAxe/Blender/ZhenyueAxe.blend) · [GLB](../06_ZhenyueAxe/Blender/ZhenyueAxe.glb) · [脚本](../06_ZhenyueAxe/Blender/Build.py) | [正视](../06_ZhenyueAxe/Blender/Front.png) · [侧视](../06_ZhenyueAxe/Blender/Side.png) · [斜视](../06_ZhenyueAxe/Blender/Studio.png) · [装饰](../06_ZhenyueAxe/Blender/Detail.png) · [握柄](../06_ZhenyueAxe/Blender/Grip.png) · [转台](../06_ZhenyueAxe/Blender/Preview.html) | [通过](../06_ZhenyueAxe/Blender/Validation.json) |
| 07 寒铁重斩 | 157.50 × 46.53 × 21.90 | 11544 | 1 / 4 | [源文件](../07_FrostCleaver/Blender/FrostCleaver.blend) · [GLB](../07_FrostCleaver/Blender/FrostCleaver.glb) · [脚本](../07_FrostCleaver/Blender/Build.py) | [正视](../07_FrostCleaver/Blender/Front.png) · [侧视](../07_FrostCleaver/Blender/Side.png) · [斜视](../07_FrostCleaver/Blender/Studio.png) · [装饰](../07_FrostCleaver/Blender/Detail.png) · [握柄](../07_FrostCleaver/Blender/Grip.png) · [转台](../07_FrostCleaver/Blender/Preview.html) | [通过](../07_FrostCleaver/Blender/Validation.json) |
| 08 赤霄战斧 | 166.25 × 78.75 × 19.70 | 22760 | 1 / 4 | [源文件](../08_ChixiaoAxe/Blender/ChixiaoAxe.blend) · [GLB](../08_ChixiaoAxe/Blender/ChixiaoAxe.glb) · [脚本](../08_ChixiaoAxe/Blender/Build.py) | [正视](../08_ChixiaoAxe/Blender/Front.png) · [侧视](../08_ChixiaoAxe/Blender/Side.png) · [斜视](../08_ChixiaoAxe/Blender/Studio.png) · [装饰](../08_ChixiaoAxe/Blender/Detail.png) · [握柄](../08_ChixiaoAxe/Blender/Grip.png) · [转台](../08_ChixiaoAxe/Blender/Preview.html) | [通过](../08_ChixiaoAxe/Blender/Validation.json) |
| 09 炼狱战斧 | 183.75 × 87.50 × 37.19 | 24524 | 1 / 4 | [源文件](../09_InfernoAxe/Blender/InfernoAxe.blend) · [GLB](../09_InfernoAxe/Blender/InfernoAxe.glb) · [脚本](../09_InfernoAxe/Blender/Build.py) | [正视](../09_InfernoAxe/Blender/Front.png) · [侧视](../09_InfernoAxe/Blender/Side.png) · [斜视](../09_InfernoAxe/Blender/Studio.png) · [装饰](../09_InfernoAxe/Blender/Detail.png) · [握柄](../09_InfernoAxe/Blender/Grip.png) · [转台](../09_InfernoAxe/Blender/Preview.html) | [通过](../09_InfernoAxe/Blender/Validation.json) |

## 造型补全与人工验收

- **02 铁壁战剑**　盾格从正反两面包覆横向护手，保留各四枚铜钉。两侧铜壁收薄，握柄皮条交叉间距较原画大。检查护手边缘离手指的距离。
- **03 精钢战斧**　根据榫眼补足斧背厚度，弧刃在两面开锋。柄上皮革采用较宽的螺旋缠法。检查弧刃的亮度和木柄粗细。
- **04 虎啸战斧**　虎颅、耳廓、上下颚、獠牙和四束虎鬃有独立体积。背侧延续虎纹，斧面的装饰金筋较原画细。从刃口及后方看虎口和镶条的衔接，留意虎额纹。
- **05 裁决**　按四个角度确定六棱朝向。为留出约 10.71 cm 的净握区，将双珠略向末端集中，缩短部分铜环。优先看铜环到大珠之间的持握净长是否足够。
- **06 镇岳巨斧**　背侧补同形青铜构件，三层山印、琥珀嵌缝与主斧体分开。握柄中段内收。检查阶梯厚度、岩层纹理、青铜色和刃面接合。
- **07 寒铁重斩**　刀身最宽 21 cm，整体宽度含两侧龙角。龙额、龙须、獠牙、颈甲朝前后两面展开，冰纹较原画收敛。检查龙角扫掠范围和约 28.88 cm 双手净握区。
- **08 赤霄战斧**　四组祥云围绕日轮，背侧也有旋纹与独立云卷，月牙与云臂间保留实孔。云纹层次、刃面金边和柄箍花纹有调整。检查镂空、八道金芒及远看时的云纹密度。
- **09 炼狱战斧**　方印为前后双面虎首浮雕。左右各三层金翼，六枚虎爪沿尾锥环列，背甲向印座内收。检查虎印伸出厚度、回勾巨刃和尾锥与身体的距离。

## 验证范围

- 每件使用 Blender 5.0.0 后台执行独立脚本，保存工程后另起进程重开。握持原点以截面相对轴心的四向射线检查。指定尺寸按模型顶点复核，刀剑有延伸到护手内部的装配段。
- 检查每个网格的封闭边、绕序、有向体积、三角形面积、独立部件自相交、UV 面积和范围、法线、切线、贴图分辨率和材质连接。检测到的游离部件和单个部件内部自交均为零。铆钉、包边、虎首、榫眼等装配处有意嵌合，各部件可单独编辑。
- 导出时 Blender 提示金属度和粗糙度共用采样器。已检查两个通道来自同一张 ORM，GLB 内嵌图片逐字节比对一致。清空后台临时场景再导入 GLB，核对所有部件包围范围、原点、三角面数和贴图。
- 每件由 Cycles 渲染 1200 × 1800 透明正视、768 × 1600 侧视、2160 × 1440 斜视、1600 × 1200 装饰与 1440 × 960 握柄特写。转台来自同一网格绕握柄纵轴旋转，每 10° 一张，共 36 张透明 WebP。检查每帧尺寸、透明边界、文件差异和样本角度，单独目视核对五个固定视角。
- 使用隔离的本地浏览器验证九件图像、原画与渲染切换、等高和同尺显示、转台拖动及键盘切换、明暗底色、移动端和文件链接。原画及渲染图的留白不会计入武器总长。
- 未接入 Unity。握姿、挥砍穿插、动态特效与实机性能仍需后续验证。每个网格为独立可编辑部件，材质数不能直接等同于绘制调用数。

## 复现与维护

- 每件的 `Build.py` 与同目录工程内嵌的脚本内容一致。脚本前两行给出独立重建方法。以该件 Blender 目录为工作目录，指定新的空输出目录和上一级对应原画，使用本机 Blender 5.0 运行。工程中的材质贴图已经打包，单独查看模型无需原画。
- `Forge/` 内的 `base.py`、`surface.py`、`studio.py` 和各编号脚本是生成模板。若需精确复现这次成果，优先使用对应的独立 `Build.py`。原画只用于确定设计形状与抽取局部纹饰颜色，虎首、龙首等采用多截面实体塑形，细小雕纹、虎纹及冰纹等以局部颜色和凹凸表现。
- 在 `Forge/` 目录可用 `python -B run.py 02 check` 复查铁壁战剑，其他编号同理。报告记录原画、模型、导出文件的 SHA-256，便于后续确认版本。`python -B publish.py` 核对各件资产并刷新离线页面。保留原目录结构即可使用全部相对链接。

