"""将同镜位、同尺度的 Blender 实渲序列排为带款式名的审阅页。"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ROOT,DRESS

def contact(folder):
    """首行放空槽常服与普通装，其余按职业和档位排序。"""
    order=[0,3,4,5,6,7,1,8,9,2,10,11,12,13,14,15,16,17]
    labels="""[Script Info]
ScriptType: v4.00+
PlayResX: 2592
PlayResY: 2130
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Look,Microsoft YaHei,36,&H00DAEBFA,&H00FFFFFF,&H00464646,&H00333333,0,0,0,0,100,100,2,0,1,0,0,5,0,0,0,1
Style: Main,Microsoft YaHei,48,&H00A7CAF3,&H00FFFFFF,&H00464646,&H00333333,-1,0,0,0,100,100,3,0,1,0,0,4,0,0,0,1
Style: Note,Microsoft YaHei,30,&H00D1C3AC,&H00FFFFFF,&H00464646,&H00333333,0,0,0,0,100,100,1,0,1,0,0,6,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
Dialogue: 0,0:00:00.00,0:00:03.00,Main,,0,0,0,,{\\pos(64,55)}断钟古道　 /　十八身衣装
Dialogue: 0,0:00:00.00,0:00:03.00,Note,,0,0,0,,{\\pos(2528,55)}Motion06　 ·　 C 版铁剑　 /　 Blender 实渲
"""
    with TemporaryDirectory() as tmp:
        for k,i in enumerate(order):
            x,y=64+(k%6)*414+197,116+(k//6)*666+628
            labels+=f'Dialogue: 0,0:00:00.00,0:00:03.00,Look,,0,0,0,,{{\\pos({x},{y})}}{DRESS[i]}\n'
        Path(tmp,'plates.ass').write_text(labels,encoding='utf-8-sig')
        cmd=['ffmpeg','-loglevel','error','-nostdin','-y','-f','image2pipe','-framerate','18','-c:v','mjpeg','-i','pipe:0',
             '-vf','scale=394:596:flags=lanczos,pad=414:666:0:0:0x0d151d,tile=6x3,pad=2592:2130:64:116:0x0d151d,ass=plates.ass',
             '-frames:v','1','-q:v','2',str(ROOT/'Review/十八身衣装.jpg')]
        subprocess.run(cmd,input=b''.join((folder/f'look{i:02d}.jpg').read_bytes()for i in order),cwd=tmp,check=True)

if __name__=='__main__':
    contact(Path(sys.argv[1]))
