"""九器施法审片与旧版等速对照，输入是独立 Blender 帧目录。"""
from pathlib import Path
import sys,subprocess
from tempfile import TemporaryDirectory
from encode import HEADER
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
NAMES=['桃木敕令','青囊药葫芦','青竹拂尘','灵鹤羽扇','玄玉如意','玄龟八卦镜','紫霄雷铃','太乙七星灯','太虚阴阳仪']
LOOKS=['青囊道袍','灵鹤道袍','玄龟道袍','太虚道袍']


def stamp(tick):
    """50 帧时间线转换为厘秒。"""
    return f'0:00:{tick//50:02}.{tick%50*2:02}'


def title(text,style,x,t0,t1):
    """逐段标明器名与速度，停帧只用于评审。"""
    return f'Dialogue: 0,{stamp(t0)},{stamp(t1)},{style},,0,0,0,,{{\\pos({x},40)}}{text}'


def film(dest,paths,labels,pair):
    """双机位横排或分器物独立播放。"""
    w=1408 if pair else 1016
    h=848 if pair else 844
    header=HEADER.replace('PlayResX: 1032',f'PlayResX: {w}').replace('PlayResY: 850',f'PlayResY: {h}')
    with TemporaryDirectory() as td:
        Path(td,'cards.ass').write_text(header+'\n'.join(labels)+'\n',encoding='utf-8-sig')
        graph='format=yuv420p,'+('tile=2x1,' if pair else '')+f'pad={w}:{h}:0:80:0x0e1823,ass=cards.ass'
        command=['ffmpeg','-loglevel','error','-nostdin','-y','-f','image2pipe','-framerate','100' if pair else '50',
                 '-c:v','mjpeg','-i','pipe:0','-vf',graph,'-an','-r','50','-c:v','libx264','-crf','15','-threads','6',
                 '-preset','fast','-movflags','+faststart',str(dest)]
        with subprocess.Popen(command,cwd=td,stdin=subprocess.PIPE)as job:
            for f in paths:job.stdin.write(f.read_bytes())
        if job.returncode:raise RuntimeError(job.returncode)
    print(dest.name,dest.stat().st_size)


def comparison(frames):
    """原速、慢放并停在送诀姿势，再按原速复看。"""
    seq=list(range(56))*2+[t for t in range(56)for _ in range(54 if t==29 else 4)]+list(range(56))
    labels=[title('02  /  灵鹤符剑','Main',36,0,len(seq)),title('03  /  灵鹤羽扇','Main',735,0,len(seq)),
            title('原速','Tag',1370,0,112),title('0.25 倍速','Tag',1370,112,228),
            title('释放 · 0.58 秒','Tag',1370,228,282),title('0.25 倍速','Tag',1370,282,386),
            title('原速','Tag',1370,386,len(seq))]
    paths=[frames/o/f'{t:02}.jpg' for t in seq for o in ['old','new0']]
    film(ROOT/'Review/道士施法对照.mp4',paths,labels,True)


def showcase(frames):
    """九件、四服、两处补充机位。"""
    labels=[];paths=[]
    for i in [4,1,2,3,4,5,6,7,8,9,10,11]:
        start=len(paths)
        times=1 if start==0 else 2 if i<=10 else 4
        paths.extend(frames/f'new{i}'/f'{t:02}.jpg'for t in range(56)for _ in range(times))
        j=i-1 if i<=9 else 3 if i==10 else 8
        labels.extend([title(NAMES[j],'Main',30,start,len(paths)),
                       title(LOOKS[[0,0,1,1,2,2,3,3,3][j]],'Arm',290,start,len(paths)),
                       title('送诀 · 原速' if start==0 else '俯视 · 半速' if i==10 else '剑指特写 · 0.25 倍速' if i==11 else f'{i:02} / 09     半速','Tag',979,start,len(paths))])
    film(ROOT/'Review/道门九器试演.mp4',paths,labels,False)


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    comparison(root/'angle')
    showcase(root/'film')
