"""只读核对装备清单、生产进度与图鉴。保留手工状态和备注，不生成、不改写文件。"""
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parents[2] / "ARPG"
DATA = json.loads((GAME / "策划/装备数据.json").read_text(encoding="utf-8-sig"))
TIERS = {r["key"]: r["level"].replace("-", "–") + "级" for r in DATA["rules"]["tiers"]}


def check(condition, reason):
    """打印首个不一致的位置，避免静默忽略冲突。"""
    if not condition:
        raise SystemExit("核对失败：" + str(reason))


def read_table(filename, key):
    """保留 CSV 原值并查重，检查已有绝对路径仍有效。"""
    rows = {}
    with (HERE / filename).open(encoding="utf-8-sig", newline="") as f:
        for line, row in enumerate(csv.DictReader(f), 2):
            where = f"{filename} 第 {line} 行"
            check(None not in row and None not in row.values(), where + " 字段缺失或多余")
            check(row[key] and row[key] not in rows, where + " 键为空或重复 " + row[key])
            rows[row[key]] = row
            for value in row.values():
                if ":/" in value[:3] or ":\\" in value[:3]:
                    check(Path(value).is_file(), where + " 路径不存在 " + value)
    return rows


items = [(i, {}) for i in DATA["ordinary"]] + [(i, s) for s in DATA["sets"] for i in s["items"]]
ids = {i["id"] for i, s in items}
check(len(ids) == len(items) == 154 and len(DATA["sets"]) == 14, "策划 ID 数量、重名或套装数")
check(Counter(i["slot"] for i, s in items) == dict(zip(
    "武器 头盔 铠甲 项链 手镯 戒指 腰带 靴子".split(), [27, 19, 17, 19, 19, 19, 17, 17])), "部位数量")
audit = read_table("装备资源审核.csv", "稳定资源ID")
progress = read_table("装备制作进度.csv", "稳定资源ID")
catalog = read_table("图鉴与图标映射.csv", "图鉴条目ID")
legacy = read_table("旧装备与图标对照.csv", "旧ID")
check(ids == audit.keys() == progress.keys(), "策划、审核或进度的 ID 集合不一致")
check(len(legacy) == 16 and not ids.intersection(legacy), "旧 ID 数量或新旧 ID 冲突")
grips = read_table("../Motion/九武器单手基线.csv", "装备ID")
check(set(grips) == {k for k, a in audit.items() if a["职业"] == "战士" and a["部位"] == "武器"}, "武器试挂覆盖")
expected = {}
for item, group in items:
    k = item["id"]
    name = "天魔噬魂杖" if k == "item.set.mage.demon.weapon" else item["name"]
    common = {"装备名称": name, "职业": item["class"], "部位": item["slot"], "档位": item["tier"],
              "所属套装": group.get("name", "普通装备")}
    fixed = {**common, "套装ID": group.get("id", "无"), "适用等级": TIERS[item["tier"]]}
    check(audit[k]["策划原名"] == item["name"], k + " 策划原名")
    for row in (audit[k], progress[k]):
        check(fixed.items() <= row.items(), k + " 物品属性")
        check(all(row[field].strip() for field in "设计状态 建模状态 动画适配状态 图标状态 Unity集成状态 验收状态".split()), k + " 缺少状态")
    for quality in (["set"] if group else ["white", "blue", "yellow"]):
        cid = k if group else k + "." + quality
        expected[cid] = {**common, "图标资源ID": k, "品质键": quality, "共享条目数": "1" if group else "3"}
    a = audit[k]
    if k in grips:
        check(sha256(Path(a["模型导出文件"]).read_bytes()).hexdigest() == grips[k]["文件SHA256"], k + " 试挂模型")
        check(a["试挂总帧数"] == grips[k]["总帧数"] and all(a[c] == grips[k][c] for c in
              ("右手相交帧数", "其他身体相交帧数", "低于地面帧数")), k + " 试挂数据")
    if a["模型核查记录"].endswith(".json"):
        report = json.loads(Path(a["模型核查记录"]).read_text(encoding="utf-8-sig"))
        check(report["item"] == k, k + " 武器报告 ID")
        for column, field in [("单件设计图", "source"), ("模型源文件", "blend"), ("模型导出文件", "glb")]:
            check(sha256(Path(a[column]).read_bytes()).hexdigest() == report[field + "_sha256"], k + column)
    if a["试稿SHA256"] != "不适用":
        check(sha256(Path(a["图标源文件或试稿"]).read_bytes()).hexdigest() == a["试稿SHA256"], k + " 试稿变化")
check(len(catalog) == 254 and catalog.keys() == expected.keys(), "图鉴条目数量或 ID")
for cid, fields in expected.items():
    check(fields.items() <= catalog[cid].items(), cid + " 图鉴关联")
for old, row in legacy.items():
    matches = [k for k, a in audit.items() if a["策划原名"] == row["旧名"]]
    check(matches == ([] if row["同名参考ID"] == "无同名项" else [row["同名参考ID"]]), old + " 同名参考")
    check(not matches or audit[matches[0]]["旧ID仅同名参考"] == old, old + " 反向引用")
    check("guid: " + row["旧图标GUID"] in Path(row["导入元数据"]).read_text(encoding="utf-8-sig"), old + " GUID")
print("只读核对通过。154 条审核与进度逐项匹配，254 个图鉴条目指向 154 个图标 ID，16 个旧 ID 单列。")
concept = HERE.parent / "01-Concept"
plates = json.loads((concept / "图稿制作记录.json").read_text(encoding="utf-8"))["prompts"]
check(len(plates) == len({p["plate"] for p in plates}) == 27, "概念图清单数量或重名")
for p in plates:
    check(p["prompt"].strip() and (concept / p["plate"]).is_file(), p["plate"])
    for src in p["reference"]:
        check((concept / src).is_file(), "缺少参考图 " + src)
index = read_table("../01-Concept/单件造型索引.csv", "物品ID")
check(index.keys() == ids, "图版索引与物品 ID 不一致")
places = set()
for k, row in index.items():
    place = (row["图版相对路径"], row["排"], row["列"])
    check((concept / place[0]).is_file() and place not in places, k + " 图版缺失或位置重复")
    check(row["美术展示名"] == audit[k]["装备名称"] and row["单件形制"].strip(), k + " 造型说明")
    places.add(place)
print("27 张新概念图及生成参考可读，154 个物品的图版位置均唯一。")
print("检查范围限于数据、文件及既有报告，不涵盖 Unity 运行或美术验收。")
