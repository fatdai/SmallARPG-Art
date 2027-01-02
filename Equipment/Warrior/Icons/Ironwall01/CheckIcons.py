"""从装备数据核对铁壁八件的源图、导出、Unity 导入配置与试装图录。"""
from pathlib import Path
from hashlib import sha256
import csv, json, re, sys
from PIL import Image

ROOT = Path(__file__).resolve().parent
ART = ROOT.parents[3]
GAME = ART.parent / "ARPG"
DESIGN = ART / "ArtDirection"
SPRITES = GAME / "Assets/Game/Art/UI/Ironwall"


def measure(file, source):
    """以半透明阈值量取主体，独立检查外边缘和中心镂空。"""
    with Image.open(file) as im:
        side = im.width
        assert im.format == 'PNG' and im.mode == 'RGBA' and side == im.height, file
        assert (side >= 1024 if source else side == 256), file
        a = im.getchannel('A')
        assert a.getextrema()[0] == 0 and a.getextrema()[1] >= 250, file
        assert max(a.crop(rect).getextrema()[1] for rect in [
            (0,0,side,1),(0,0,1,side),(0,side-1,side,side),(side-1,0,side,side)]) < 5, file
        if file.stem.endswith(('.ring','.necklace')):
            assert a.getpixel((side//2,side//2)) < 5, file
        l,t,r,b = a.point(lambda p: 255 if p >= 128 else 0).getbbox()
        w,h = r-l,b-t
        if not source:
            assert .85 <= max(w,h)/side <= .90 and min(l,t,side-r,side-b) >= 12, file
        return dict(size=side, bounds=[l,t,w,h], sha256=sha256(file.read_bytes()).hexdigest())


def verify():
    """逐一核对稳定 ID，不根据目录顺序或名称推断部位。"""
    data=json.loads((GAME/'策划/装备数据.json').read_text(encoding='utf-8-sig'))
    gear,=[s for s in data['sets'] if s['id']=='set.warrior.ironwall']
    with (DESIGN/'Audit/图鉴与图标映射.csv').open(encoding='utf-8-sig',newline='') as f:
        catalog=list(csv.DictReader(f))
    records=json.loads((ROOT/'图标制作记录.json').read_text(encoding='utf8'))['images']
    for spec in records:
        assert spec['prompt'].strip() and (ROOT/spec['output']).is_file()
        assert all((ROOT/p).is_file() for p in spec['references'])
    output=[]
    for item in gear['items']:
        key=item['id']
        entry,=[e for e in catalog if e['图标资源ID']==key]
        assert (entry['装备名称'],entry['部位'])==(item['name'],item['slot'])
        selected,=[s for s in records if s['accepted'] and s['item']==key]
        source=ROOT/selected['output']
        sprite=SPRITES/(key+'.png')
        assert source.name==sprite.name
        meta=Path(str(sprite)+'.meta').read_text(encoding='utf-8-sig')
        guid,=re.findall('^guid: ([0-9a-f]{32})$',meta,re.M)
        for tag in ('spriteMode: 1','textureType: 8','alphaIsTransparency: 1','enableMipMap: 1','filterMode: 2','isReadable: 0'):
            assert tag in meta,(sprite,tag)
        output.append(dict(id=key,name=item['name'],slot=item['slot'],stats=item['stats'],
            source=selected['output'],unity=sprite.relative_to(GAME).as_posix(),guid=guid,
            original=measure(source,True),runtime=measure(sprite,False)))
    assert len(output)==len({row['guid'] for row in output})==8
    for group in ('original','runtime'):
        assert len({row[group]['sha256'] for row in output})==8
    assert {p.stem for p in SPRITES.glob('*.png')}=={row['id'] for row in output}
    for w in [1280,1600,1920]:
        with Image.open(ROOT/'Review'/f'ironwall-{w}.png') as capture:
            assert capture.size==(w,w*9//16)
    return output


if __name__=='__main__':
    content='const IRONWALL = '+json.dumps(verify(),ensure_ascii=False,indent=2)+';\n'
    index=ROOT/'Ironwall.js'
    if sys.argv[1:]==['--index']:
        index.write_text(content,encoding='utf8')
    else:
        assert index.read_text(encoding='utf8')==content,'图录与实际资产不一致'
    print('通过铁壁套 8 个 ID、8 对 PNG、Unity 导入标记、图鉴映射和 3 档实拍尺寸检查。')
