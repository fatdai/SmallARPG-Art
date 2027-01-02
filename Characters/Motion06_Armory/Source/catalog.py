"""衣装、武器与策划 ID 的固定次序。标记仅供制作与试装。"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT.parents[1]
GAME = ART.parent/'ARPG'
TRIAL = ROOT.parent/'Warrior/Motion06_Wardrobe'
sys.path.insert(0, str(TRIAL/'Source'))

# 保留三件样板 0、1、2 的编号，基础装不占用物品 ID。
DRESS = ['归营常服','铁壁重甲','战神战甲','布衣','皮甲','锁子甲','板甲','玄铁重甲',
         '虎啸战甲','镇岳重甲','星火法袍','霜华法袍','紫电法袍','天魔神甲',
         '青囊道袍','灵鹤道袍','玄龟道袍','太虚道袍']
ARMS = ['铁剑','铁壁战剑','精钢战斧','虎啸战斧','裁决','镇岳巨斧','寒铁重斩','赤霄战斧','炼狱战斧',
        '榆木法杖','星火法杖','青铜法杖','霜华法杖','秘银法杖','紫电法杖','星陨法杖','苍穹法杖','天魔噬魂杖',
        '桃木剑','青囊道剑','青竹符剑','灵鹤符剑','玄玉道剑','玄龟道剑','紫霄法剑','太乙神剑','太虚道剑']
SUITED = [1,2,9,1,3,5,7,8,4,6,11,13,15,18,20,22,24,27]
WARRIOR = ['IronSword_C','IronwallSword','SteelAxe','TigerAxe','Judgment','ZhenyueAxe','FrostCleaver','ChixiaoAxe','InfernoAxe']
GROUPS = ['单手剑']*2+['单手斧']*2+['钝器']+['双手重武']*4+['法杖']*9+['道剑']*9


def records():
    """重读 v1.5 数据，以稳定 ID 核对装备归属，保留未定名原值。"""
    data=json.loads((GAME/'策划/装备数据.json').read_text(encoding='utf-8-sig'))
    item={}
    for r in data['ordinary']+[o for s in data['sets'] for o in s['items']]:
        if r['slot'] not in ('铠甲','武器'):continue
        name='天魔噬魂杖' if r['id']=='item.set.mage.demon.weapon' else r['name']
        item[name]={k:r[k] for k in ['id','name','class','tier','slot']}
    assert len(item)==44 and set(item)==set(DRESS[1:]+ARMS)
    item[DRESS[0]]=dict(id='',name=DRESS[0],tier='',slot='基础',**{'class':'通用'})
    return item
