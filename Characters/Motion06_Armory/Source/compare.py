"""原下劈与展臂并排，保留同一时间线并显示命中姿势。"""
import subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
D=Path(sys.argv[1]).resolve()
root=Path(__file__).resolve().parents[1]
filter_base='[0:v]format=yuv420p,tile=2x1'
prompt="""[Script Info]
ScriptType: v4.00+
PlayResX: 1584
PlayResY: 810
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Title,Microsoft YaHei,32,&H00BDD8F1,&H00FFFFFF,&H00101010,&H00000000,-1,0,0,0,100,100,2,0,1,0,0,4,0,0,0,1
Style: Mode,Microsoft YaHei,24,&H00F6EADB,&H00FFFFFF,&H00101010,&H00000000,0,0,0,0,100,100,1,0,1,0,0,6,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
Dialogue: 0,0:00:00.00,0:00:12.00,Title,,0,0,0,,{\\pos(32,40)}原版下劈
Dialogue: 0,0:00:00.00,0:00:12.00,Title,,0,0,0,,{\\pos(830,40)}展臂下劈
Dialogue: 0,0:00:00.00,0:00:12.00,Mode,,0,0,0,,{\\pos(758,40)}命中肘角 149.8°
Dialogue: 0,0:00:00.00,0:00:12.00,Mode,,0,0,0,,{\\pos(1546,40)}命中肘角 168.4°
"""
order=list(range(40))*2+[k for k in range(40)for _ in range(54 if k==16 else 4)]+list(range(40))*2
stream=b''.join((D/f'{k+off:03}.jpg').read_bytes() for k in order for off in [0,41])
with TemporaryDirectory() as tmp:
    Path(tmp,'pair.ass').write_text(prompt,encoding='utf-8-sig')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-f','image2pipe','-framerate','100','-c:v','mjpeg','-i','pipe:0',
        '-filter_complex',filter_base+',pad=1584:810:0:80:0x0e1923,ass=pair.ass','-r','50','-an','-c:v','libx264','-threads','6',
        '-preset','fast','-crf','15','-movflags','+faststart',str(root/'Review/下劈对照.mp4')],input=stream,cwd=tmp,check=True)
