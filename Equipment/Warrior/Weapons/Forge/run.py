"""python run.py 02 [build/check/stills/spin/preview/all]。仅在当前美术仓库创建自己的产物。"""
from pathlib import Path
import sys,subprocess,json,hashlib,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ITEMS=[["02","铁壁战剑","02_IronwallSword/item.set.warrior.ironwall.weapon_01.png","item.set.warrior.ironwall.weapon",1.05],["03","精钢战斧","03_SteelAxe/item.normal.warrior.weapon.t2_01.png","item.normal.warrior.weapon.t2",1.05],["04","虎啸战斧","04_TigerAxe/item.set.warrior.tiger.weapon_01.png","item.set.warrior.tiger.weapon",1.225],["05","裁决","05_Judgment/item.normal.warrior.weapon.t3_01.png","item.normal.warrior.weapon.t3",1.3125],["06","镇岳巨斧","06_ZhenyueAxe/item.set.warrior.zhenyue.weapon_01.png","item.set.warrior.zhenyue.weapon",1.575],["07","寒铁重斩","07_FrostCleaver/item.normal.warrior.weapon.t4_01.png","item.normal.warrior.weapon.t4",1.575],["08","赤霄战斧","08_ChixiaoAxe/item.normal.warrior.weapon.t5_01.png","item.normal.warrior.weapon.t5",1.6625],["09","炼狱战斧","09_InfernoAxe/item.set.warrior.wargod.weapon_01.png","item.set.warrior.wargod.weapon",1.8375]]
ORDER=['02','03','05','06','04','07','08','09']

# 处理路径、生成脚本和带资源 ID 的可重放任务。
def config(number):
    num,name,src,uid,length=next(i for i in ITEMS if i[0]==number)
    image=ROOT/src
    model=image.parent.name[3:]
    return image,image.parent/'Blender',model,name,uid,length

# 仅对已经由本批次创建的目录进行重跑。
def run(num,task):
    img,d,model,name,uid,length=config(num)
    if d.exists() and not (d/'Build.py').exists() and any(d.iterdir()):
        raise FileExistsError(str(d))
    d.mkdir(exist_ok=True)
    generated=d/'Build.py'
    if generated.exists() and not generated.read_text('utf-8').startswith('# SmallARPG | Forge v1'):
        raise FileExistsError(str(generated))
    exe=shutil.which('blender')
    cmd=[exe,'-b','--factory-startup','-Y','-t','14','--python-exit-code','1']
    # 所有结果都由本机后台 Blender 独立执行。
    def launch(*args):
        subprocess.run(cmd+list(map(str,args)),cwd=HERE,check=True)
    if task in ['build','all','preview']:
        text='# SmallARPG | Forge v1 · '+name+'\n'
        text+=f'# blender -b --factory-startup -Y -P Build.py -- Output ../{img.name}\n'
        text+=f'KEY={int(num)}\nNAME={model!r}\nID={uid!r}\nL={length}\n'
        parts=(HERE/(num+'.py')).read_text(encoding='utf8')
        spec,body=parts.split('# BODY')
        text+=spec+'\n'+'\n'.join([(HERE/(s+'.py')).read_text('utf8') for s in ['base','surface']])
        text+='\n'+body+'\n'+(HERE/'studio.py').read_text('utf8')
        generated.write_text(text,encoding='utf-8',newline='\n')
        launch('-P',generated,'--',d,img)
    blend=d/(model+'.blend')
    if task in ['check','all','preview']:
        launch(blend,'-P','verify.py','--',d,img,length)
    if task in ['all','preview','stills','spin']:
        launch(blend,'-P','render.py','--',d,task,*sys.argv[3:])

if __name__=='__main__':
    run(sys.argv[1].zfill(2),sys.argv[2] if len(sys.argv)>2 else 'all')

