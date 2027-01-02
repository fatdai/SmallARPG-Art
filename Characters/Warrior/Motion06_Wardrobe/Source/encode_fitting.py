"""同帧合拍三身造型，保留每一个下劈采样。参数为帧目录和 A T B 机位名。"""
from pathlib import Path
import subprocess
import sys


def arrange(folder, key, out, width, crf):
    """把三路同步图像排在同一条视频中，播放时换衣无需重新解码或跳转。"""
    inputs = []
    for t in range(1,201):
        # 待机源按 25 Hz 取样，普攻逐帧 50 Hz。
        frame = t if t>160 else t-(t-1)%2
        for slot in range(3):
            path = folder / f'{key}{slot}' / f'{frame:03d}.jpg'
            if not path.is_file():raise FileNotFoundError(path)
            inputs.append(path)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y',
         '-f','image2pipe','-framerate','150','-c:v','mjpeg','-i','pipe:0','-an',
         '-vf',f'scale={width}:-2:flags=lanczos:out_range=tv,format=yuv420p,tile=3x1',
         '-r','50','-c:v','libvpx-vp9','-threads','6','-row-mt','1','-tile-columns','2',
         '-deadline','good','-cpu-used','3','-g','25','-crf',str(crf),'-b:v','0',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as job:
        for img in inputs:job.stdin.write(img.read_bytes())
    if job.returncode:raise RuntimeError(job.returncode)
    print(key, out, out.stat().st_size,flush=True)


if __name__=='__main__':
    folder=Path(sys.argv[1])
    for key in sys.argv[2:]:
        if key=='mini':
            arrange(folder,'A',folder/'mini.webm',540,34)
        else:
            arrange(folder,key,Path(__file__).resolve().parents[1]/'Review'/(key+'.webm'),864,23)
