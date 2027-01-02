"""输出带款式名、片段名和时长信息的 Blender 审片。"""
from pathlib import Path
import json,sys,subprocess
from tempfile import TemporaryDirectory

HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: 1032
PlayResY: 850
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Microsoft YaHei,33,&H00A2CCF2,&H00FFFFFF,&H00101010,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,4,0,0,0,1
Style: Arm,Microsoft YaHei,24,&H00EEE8DC,&H00FFFFFF,&H00101010,&H00000000,0,0,0,0,100,100,1,0,1,0,0,4,0,0,0,1
Style: Tag,Microsoft YaHei,21,&H00E6CDB5,&H00FFFFFF,&H00101010,&H00000000,0,0,0,0,100,100,1,0,1,0,0,6,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""


def at(n):
    """25 帧画面对应厘秒位置。"""
    return f'0:00:{n//25:02}.{n%25*4:02}'


def encode(folder):
    """转为 H.264，首尾不复制帧。"""
    shots=json.loads((folder/'shots.json').read_text(encoding='utf8'))
    assert len(shots)==22
    assert all((folder/f'{n:04}.jpg').is_file() for n in range(shots[-1]['last']))
    events=[]
    for k,row in enumerate(shots):
        for style,x,content in [('Main',32,row['outfit']),('Arm',222,row['arm']),('Tag',996,row['title'])]:
            events.append(f"Dialogue: 0,{at(row['first'])},{at(row['last'])},{style},,0,0,0,,{{\\pos({x},41)}}{content}")
    out=Path(__file__).resolve().parents[1]/'Review/演武场实录.mp4'
    with TemporaryDirectory() as td:
        Path(td,'review.ass').write_text(HEADER+'\n'.join(events)+'\n',encoding='utf-8-sig')
        subprocess.run(['ffmpeg','-loglevel','error','-nostdin','-y','-framerate','25','-i',str(folder/'%04d.jpg'),
                        '-vf','format=yuv420p,pad=1032:850:0:82:0x0d151d,ass=review.ass',
                        '-an','-c:v','libx264','-threads','8','-crf','15','-preset','fast','-movflags','+faststart',str(out)],
                       cwd=td,check=True)
    print('REVIEW',shots[-1]['last']/25,out.stat().st_size)


if __name__=='__main__':
    encode(Path(sys.argv[1]).resolve())
