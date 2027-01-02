"""输出含 154 个稳定 ID 的离线审阅包。源图按文件名归到同一个目录。"""
from pathlib import Path
import json,sys,zipfile,csv,io,hashlib

ROOT=Path(__file__).resolve().parents[1]


def package(output):
    """把首批铁壁和本次绘制的原图一起收录，便携包内的路径全部相对化。"""
    output.parent.mkdir(parents=True,exist_ok=True)
    data=json.loads((ROOT/'Catalog.js').read_text(encoding='utf8').split(' = ',1)[1].strip().rstrip(';'))
    rows=list(csv.DictReader((ROOT/'装备图标索引.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==len(data)==154
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_STORED)as z:
        for row,meta in zip(rows,data):
            key=meta['id']
            assert key==row['物品ID']
            for fn,sub,h in [(ROOT/meta['source'],'Source','sourceHash'),(ROOT/'Sprites'/(key+'.png'),'Sprites','spriteHash')]:
                assert hashlib.sha256(fn.read_bytes()).hexdigest()==meta[h]
                z.write(fn,f'{sub}/{key}.png')
            row['源图路径']=meta['source']='Source/'+key+'.png'
        buf=io.StringIO(newline='')
        writer=csv.DictWriter(buf,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        z.writestr('装备图标索引.csv',buf.getvalue().encode('utf-8-sig'))
        z.writestr('Catalog.js','const GEAR = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
        z.write(ROOT/'装备图标图鉴.html','装备图标图鉴.html')
        for f in sorted((ROOT/'Review').glob('*')):
            if f.is_file():z.write(f,'Review/'+f.name)
        z.writestr('打开说明.txt','解压整个目录后打开「装备图标图鉴.html」。Source 为高清透明原画，Sprites 为 Unity 使用的 256 像素图，文件名均为物品 ID。Review 内有 22 组试装截图和验证记录。属性来自策划，试装不会改变玩家存档。\n'.encode('utf-8-sig'))
    with zipfile.ZipFile(output)as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))
        for folder in ['Source','Sprites']:
            assert len([n for n in z.namelist() if n.startswith(folder+'/')])==154
        for i in range(1,23):assert f'Review/equipment-icons-{i:02}.png' in z.namelist()
    print(output,output.stat().st_size)


if __name__=='__main__':package(Path(sys.argv[1]))
