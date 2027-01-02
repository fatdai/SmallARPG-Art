"""核对图像输出、原稿 ID 和修订选择。保留生成工具的原生 Alpha，方图等比导出。"""
from pathlib import Path
from PIL import Image
import csv,sys,json,hashlib,shutil,subprocess

BASE=Path(__file__).resolve().parents[1]
ART=BASE.parents[2]
OLD=ART/'Equipment/Warrior/Icons'
TRIAL={'item.normal.warrior.weapon.t1','item.normal.warrior.weapon.t3','item.set.warrior.wargod.weapon'}
SAMPLE='item.set.warrior.ironwall.'
SOURCE=BASE/'Source'


def digest(path):
    """按文件内容检查是否重复或被意外覆盖。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame(image):
    """仅读取半透明轮廓，排除边缘不可见的残留像素。"""
    with Image.open(image) as im:
        assert im.mode=='RGBA' and im.format=='PNG' and min(im.size)>=1024,image
        alpha=im.getchannel('A')
        box=alpha.point(lambda v:255 if v>=128 else 0).getbbox()
        assert box and alpha.getextrema()[0]==0 and alpha.getextrema()[1]>=250,image
        return im.width,im.height,box


def export_png(path,out,filters):
    """用 FFmpeg 转换 PNG 规格，禁止覆盖已有输出。"""
    subprocess.run(['ffmpeg','-hide_banner','-nostdin','-v','error','-n','-i',str(path),'-vf',filters,'-frames:v','1',
                    '-update','1',str(out)],check=True)


def publish(path,key):
    """保留无损原图。长方形原画只在短边补同等透明留白。"""
    dest=SOURCE/(key+'.png')
    w,h,box=frame(path)
    if w==h:shutil.copyfile(path,dest)
    else:
        raw=BASE/'Originals'
        raw.mkdir(exist_ok=True)
        shutil.copyfile(path,raw/dest.name)
        side=max(w,h)
        export_png(path,dest,f'format=rgba,pad={side}:{side}:(ow-iw)/2:(oh-ih)/2:color=black@0')
    return dest


def small(path,directory):
    """沿用铁壁套的 88% 设计占幅。先预乘，再等比例缩小，保留细边。"""
    out=directory/path.name
    if out.exists():return
    w,h,(l,t,r,b)=frame(path)
    side=round(max(r-l,b-t)/.88)
    x=round((l+r-side)/2)+w
    y=round((t+b-side)/2)+h
    filters=(f'format=rgba,pad=iw*3:ih*3:iw:ih:color=black@0,crop={side}:{side}:{x}:{y},'
             'format=gbrap,premultiply=inplace=1,scale=256:256:flags=lanczos+accurate_rnd,format=gbrap,unpremultiply=inplace=1,format=rgba')
    export_png(path,out,filters)


def targets():
    """用审核表决定待交付主键，不重复导出已验收的铁壁八件。"""
    with (ART/'ArtDirection/Audit/装备制作进度.csv').open(encoding='utf-8-sig') as f:
        items=[row['稳定资源ID'] for row in csv.DictReader(f) if not row['稳定资源ID'].startswith(SAMPLE)]
    assert len(items)==len(set(items))==146 and TRIAL.issubset(items)
    return items


def process(intake,directory):
    """首次接收原画或从美术仓源图重复导出缺少的小图。"""
    directory.mkdir(parents=True,exist_ok=True)
    accepted=0
    hashes=set()
    for key in targets():
        image=SOURCE/(key+'.png')
        if not image.exists() and intake:
            if key in TRIAL:
                raw=OLD/'Trial01'/(key+'_Icon_01.png')
            else:raw=intake/image.name
            if raw.exists():publish(raw,key)
        if not image.is_file():continue
        unique=digest(image)
        assert unique not in hashes,key
        hashes.add(unique)
        small(image,directory)
        accepted+=1
    print('source and exported',accepted,'/ 146')
    if not intake:assert accepted==146


if __name__=='__main__':
    process(Path(sys.argv[2]) if len(sys.argv)>2 else None,Path(sys.argv[1]))
