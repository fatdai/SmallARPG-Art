"""将 Blender 主机位与同步俯视、背面拼成一段无声审片。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import subprocess

SRC=Path(sys.argv[1]).resolve()
DEST=Path(__file__).resolve().parents[1]/'Review'/'三衣试穿与换装.mp4'
NAMES=['归营常服','铁壁重甲','战神战甲']
events=[]
frames=[]


def when(f):
    """按五十帧每秒输出 ASS 的百分秒时间码。"""
    return f'0:00:{f//50:02d}.{(f%50)*2:02d}'


def label(start,end,x,y,style,txt):
    """为固定位置添加刻度或衣装名。"""
    events.append(f'Dialogue: 0,{when(start)},{when(end)},{style},,0,0,0,,{{\\pos({x},{y})}}{txt}')


def segment(look,first,last,speed,mode):
    """自动段读取真实的 Outfit=3 主镜，其余机位在对应帧取同款画面。"""
    start=len(frames)
    held=None
    for f in range(first,last+1):
        active=look if look<3 else 0 if f<54 else 1 if f<107 else 2 if f<165 else 0 if f<174 else 1 if f<184 else 2
        if held!=active:
            if held is not None:label(begin,len(frames),35,39,'Name',NAMES[held])
            held=active;begin=len(frames)
        t=f if f>=161 else f-(f-1)%2
        main=SRC/'M3'/f'{f:03d}.jpg' if look==3 else SRC/f'A{active}'/f'{t:03d}.jpg'
        triplet=main,SRC/f'T{active}'/f'{t:03d}.jpg',SRC/f'B{active}'/f'{t:03d}.jpg'
        frames.extend([triplet]*speed)
    label(begin,len(frames),35,39,'Name',NAMES[held])
    label(start,len(frames),235,39,'Mode',mode)
    label(start,len(frames),1262,39,'Tag','Motion06     /     C 版铁剑')
    if first<=177<=last and speed>1:
        start_hit=start+(177-first)*speed
        label(start_hit,start_hit+speed*3,35,119,'Cue','命中')


def export():
    """按同一时间码拼接多机位，保持原始像素比例。"""
    segment(3,1,200,1,'动作中换装     /     原速')
    segment(3,161,200,4,'动作中换装     /     下劈  0.25×')
    for i in range(3):
        segment(i,1,160,1,'站立待机     /     原速')
        segment(i,161,200,2,'举剑下劈     /     0.5×')
    label(0,len(frames),884,105,'Cue','俯视')
    label(0,len(frames),884,489,'Cue','背面')
    head="""[Script Info]
ScriptType: v4.00+
PlayResX: 1296
PlayResY: 844
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Name,Microsoft YaHei,34,&H00ACD2F4,&H00FFFFFF,&H00181818,&H00000000,-1,0,0,0,100,100,2,0,1,0,0,4,0,0,0,1
Style: Mode,Microsoft YaHei,23,&H00F8F5EE,&H00FFFFFF,&H00333333,&H00000000,0,0,0,0,100,100,1,0,1,0,0,4,0,0,0,1
Style: Tag,Microsoft YaHei,23,&H00DFD2C4,&H00FFFFFF,&H00333333,&H00000000,0,0,0,0,100,100,1,0,1,0,0,6,0,0,0,1
Style: Cue,Microsoft YaHei,21,&H00EEE7D6,&H00FFFFFF,&H530C1220,&H60000000,0,0,0,0,100,100,1,0,1,1,0,4,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    with TemporaryDirectory() as td:
        Path(td,'title.ass').write_text(head+'\n'.join(events)+'\n',encoding='utf-8-sig')
        filters=('[0:v]format=yuv420p,tile=3x1,split=3[a][b][c];'
                 '[a]crop=864:768:0:0[main];[b]crop=864:768:864:0,scale=432:384[top];'
                 '[c]crop=864:768:1728:0,scale=432:384[back];[top][back]vstack[side];'
                 '[main][side]hstack,pad=1296:844:0:76:0x0e1923,'
                 'drawbox=x=863:y=76:w=2:h=768:color=0x101922:t=fill,'
                 'drawbox=x=864:y=459:w=432:h=2:color=0x101922:t=fill,ass=title.ass[out]')
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-f','image2pipe','-framerate','150',
             '-c:v','mjpeg','-i','pipe:0','-filter_complex',filters,'-map','[out]','-an','-r','50',
             '-c:v','libx264','-threads','6','-crf','16','-preset','fast','-movflags','+faststart',str(DEST)]
        with subprocess.Popen(cmd,cwd=td,stdin=subprocess.PIPE) as proc:
            for group in frames:
                for frame in group:proc.stdin.write(frame.read_bytes())
        if proc.returncode:raise RuntimeError(proc.returncode)
    print(DEST,len(frames),len(frames)/50)


if __name__=='__main__':
    export()
