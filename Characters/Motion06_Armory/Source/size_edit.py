"""用 FFmpeg 为原尺寸和放大版装配并排审片，以及地图视角的定帧。"""
from pathlib import Path
import sys,subprocess,json
from encode import HEADER,at

REVIEW=Path(__file__).resolve().parents[1]/'Review'
BG='0x0d151d'


def caption(first,last,x,y,label,style='Arm',size=25):
    """文字在各自的镜头和版面区域居中。"""
    return f'Dialogue: 0,{at(first)},{at(last)},{style},,0,0,0,,{{\\an5\\pos({x},{y})\\fs{size}}}{label}'


def compose(folder,dest,dim,events,frames,effects,options):
    """将同一时点的两张原生渲染相邻送入 FFmpeg，不对单侧做裁切或缩放。"""
    header=HEADER.replace('1032',str(dim[0])).replace('850',str(dim[1]))
    (folder/'compare.ass').write_text(header+'\n'.join(events)+'\n',encoding='utf-8-sig')
    cmd=['ffmpeg','-loglevel','error','-nostdin','-y','-f','image2pipe','-framerate','50','-c:v','mjpeg','-i','pipe:0',
         '-vf','format=yuv420p,'+effects+',ass=compare.ass','-an',*options,str(REVIEW/dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,cwd=folder) as job:
        for num,frame in frames:
            for version in ('03','04'):
                job.stdin.write((folder/version/str(num)/(frame+'.jpg')).read_bytes())
        job.stdin.close()
        if job.wait():raise RuntimeError(dest)
    print('OK',dest,(REVIEW/dest).stat().st_size)


def compare(folder):
    """源片每秒取 50 帧，回放每秒 25 帧，送诀姿势多停 16 帧。"""
    items=json.loads((REVIEW/'RitualChecks04.json').read_text(encoding='utf8'))['items']
    names=dict(enumerate(items,19))
    times=[*range(30),*([29]*16),*range(30,56)]
    events=[];frames=[]
    for i,n in enumerate([22,25,27,19,20,21,23,24,26]):
        a=len(frames)
        frames.extend((n,f'{t:02d}') for t in times)
        b=len(frames)
        events.extend([caption(a,b,120,40,'03   原尺寸'),caption(a,b,688,26,names[n],'Main',32),
                       caption(a,b,1256,40,'04   放大版','Main',26),
                       caption(a,b,688,59,f'{i+1:02d} / 09     ·     0.5 倍速','Tag',19)])
    compose(folder,'法器尺寸对照.mp4',(1376,748),events,frames,
            f'tile=2x1,pad=1376:748:0:80:{BG},drawbox=x=687:y=80:w=2:h=668:c={BG}:t=fill',
            ['-r','25','-c:v','libx264','-threads','6','-crf','15','-preset','fast','-movflags','+faststart'])
    # 俯视图保留 1080p 像素比例，每行三组，每组两张 316 像素的原始渲染。
    events=[caption(0,1,217,47,'道门九器   /   俯视对照','Main',34),
            caption(0,1,1500,47,'Blender 模拟大地图镜头     ·     1080p 局部     ·     送诀 0.58 秒','Tag',24)]
    for i,n in enumerate(names):
        x=342+i%3*652
        y=114+i//3*388
        events.extend([caption(0,1,x-246,y,'原尺寸','Tag',22),
                       caption(0,1,x,y,names[n],'Arm',28),caption(0,1,x+246,y,'放大版','Main',22)])
    compose(folder,'法器俯视对照.jpg',(1988,1252),events,[(n,'map')for n in names],
            f'tile=2x1,pad=652:388:10:58:{BG},tile=3x3,pad=1988:1252:16:74:{BG}',
            ['-frames:v','1','-q:v','1','-update','1'])


if __name__=='__main__':
    compare(Path(sys.argv[1]).resolve())
