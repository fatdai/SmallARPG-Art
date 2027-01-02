"""按正式 ID 核对策划表、美术资产及 Unity 的只读试装组。"""
import argparse,csv,json,re,os
from pathlib import Path
from collections import Counter
from PIL import Image
from Export import BASE,ART,SOURCE,OLD,SAMPLE,digest,frame

GAME=ART.parent/'ARPG'
DESIGN=ART/'ArtDirection'
EDITOR='Assets/Game/Editor/Assets/Icons/EquipmentIconPages.json'
ORDER=['武器','头盔','铠甲','项链','手镯','戒指','腰带','靴子']


def read_csv(file):
    """读取带 BOM 的策划和美术索引。"""
    with file.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def path_for(item):
    """保留首批图标的导入路径和 GUID。"""
    folder='Ironwall' if item.startswith(SAMPLE) else 'EquipmentIcons'
    return f'Assets/Game/Art/UI/{folder}/{item}.png'


def inventory():
    """将 254 个图鉴条目归到 154 个图标 ID，另读 04 装配名称。"""
    data=json.loads((GAME/'策划/装备数据.json').read_text(encoding='utf-8-sig'))
    concepts={r['物品ID']:r for r in read_csv(DESIGN/'01-Concept/单件造型索引.csv')}
    names={r['策划ID']:r['显示名'] for r in read_csv(ART/'Characters/Motion06_Armory/Review/衣装与兵器04.csv') if r['骨架属性']=='Weapon'}
    mapping=read_csv(DESIGN/'Audit/图鉴与图标映射.csv')
    assert len(mapping)==len({m['图鉴条目ID'] for m in mapping})==254
    assert len(names)==27
    levels={r['key']:r['level'] for r in data['rules']['tiers']}
    items=[]
    for item in [i for s in data['sets'][2:]+data['sets'][:2] for i in s['items']]+data['ordinary']:
        key=item['id']
        design=concepts[key]
        refs=[m for m in mapping if m['图标资源ID']==key]
        assert len(refs)==(3 if item['type']=='ordinary' else 1)
        assert {m['部位'] for m in refs}=={design['部位']}=={item['slot']}
        assert {m['装备名称'] for m in refs}=={design['美术展示名']}
        title=names.get(key,design['美术展示名'])
        art=OLD/'Ironwall01/Source' if key.startswith(SAMPLE) else SOURCE
        items.append(dict(id=key,name=title,designName=design['美术展示名'],group=design['系列'],role=item['class'],
                          slot=item['slot'],tier=item['tier'],level=levels[item['tier']],stats=item['stats'],
                          source=os.path.relpath(art/(key+'.png'),BASE).replace('\\','/'),path=path_for(key),
                          variants=[dict(id=m['图鉴条目ID'],quality=m['品质键']) for m in refs]))
    assert len(items)==154 and {i['id'] for i in items}==set(concepts)
    assert [sum(i['slot']==k for i in items)for k in ORDER]==[27,19,17,19,19,19,17,17]
    return items


def pages(items):
    """每套一页。普通防具和首饰按级别排，武器按职业排。"""
    result=[]
    def add(title,rows):
        """沿用八格控件容量，禁止复制条目占位。"""
        group=[{k:r[k] for k in ('id','slot','name','path')}for r in rows]
        assert 0<len(group)<=8
        result.append(dict(title=title,items=group))
    sets=list(dict.fromkeys(r['group']for r in items if r['group']!='普通'))
    assert len(sets)==14 and sets[0]=='铁壁套'
    for title in sets:
        add(title,sorted((r for r in items if r['group']==title),key=lambda r:ORDER.index(r['slot'])))
    normal=[r for r in items if r['group']=='普通']
    for t in range(1,6):
        add('普通 T'+str(t),sorted((r for r in normal if r['tier']=='T'+str(t) and r['slot']!='武器'),key=lambda r:ORDER.index(r['slot'])))
    for role in ('战士','法师','道士'):
        add(role+'武器',sorted((r for r in normal if r['role']==role and r['slot']=='武器'),key=lambda r:r['tier']))
    assert Counter(x['id']for g in result for x in g['items'])==Counter(r['id']for r in items)
    return dict(pages=result)


def verify_images(items,game):
    """检验原图、正式小图、透明留白和实际 .meta，记录哈希和可见尺寸。"""
    seen=set()
    icons=game/'Assets/Game/Art/UI/EquipmentIcons'
    assert {i.stem for i in icons.glob('*.png')}=={i['id']for i in items if not i['id'].startswith(SAMPLE)}
    assert {i.stem for i in SOURCE.glob('*.png')}=={i.stem for i in icons.glob('*.png')}
    for row in items:
        src=BASE/row['source']
        out=game/row['path']
        w,h,b=frame(src)
        assert w==h and w>=1024,src
        meta=Path(str(out)+'.meta').read_text(encoding='utf-8-sig')
        guid,=re.findall('^guid: ([0-9a-f]{32})$',meta,re.M)
        for tag in ('spriteMode: 1','textureType: 8','alphaIsTransparency: 1','enableMipMap: 1','filterMode: 2','isReadable: 0'):
            assert tag in meta,(out,tag)
        with Image.open(out) as file:
            assert file.mode=='RGBA' and file.size==(256,256),out
            a=file.getchannel('A')
            assert a.getextrema()[0]==0 and a.getextrema()[1]>=245,out
            l,t,r,d=a.point(lambda n:255 if n>=128 else 0).getbbox()
            assert 216<=max(r-l,d-t)<=231 and min(l,t,256-r,256-d)>=11,(out,l,t,r,d)
            edge=max(a.crop(box).getextrema()[1]for box in [(0,0,256,1),(0,0,1,256),(255,0,256,256),(0,255,256,256)])
            assert edge<=10,(out,edge)
        row.update(res=w,guid=guid,sourceHash=digest(src),spriteHash=digest(out),bounds=[l,t,r-l,d-t])
        for tag in [guid,row['sourceHash'],row['spriteHash']]:
            assert tag not in seen,(tag,out)
            seen.add(tag)


def main():
    """仅在显式指定时写入试装清单或图录，默认执行只读验收。"""
    opt=argparse.ArgumentParser()
    opt.add_argument('--project',type=Path,default=GAME)
    opt.add_argument('--pages',action='store_true')
    opt.add_argument('--index',action='store_true')
    flags=opt.parse_args()
    items=inventory()
    groups=pages(items)
    ui=flags.project/EDITOR
    if flags.pages:
        ui.write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('编辑器分组',len(groups['pages']),len(items))
        return
    assert json.loads(ui.read_text(encoding='utf-8-sig'))==groups
    verify_images(items,flags.project)
    catalog=BASE/'Catalog.js'
    script='const GEAR = '+json.dumps(items,ensure_ascii=False,separators=(',',':'))+';\n'
    if flags.index:catalog.write_text(script,encoding='utf8')
    else:assert catalog.read_text(encoding='utf8')==script
    print('已核对 154 个 ID、254 条图鉴、22 组 UI 数据、每件图标及 .meta。')


if __name__=='__main__':
    main()
