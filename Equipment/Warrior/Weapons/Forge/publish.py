"""核对本地渲染和验收记录，生成离线展示页及逐件转台。"""
from pathlib import Path
import sys,re,json,hashlib,base64
from PIL import Image
import numpy as np
from run import ROOT,HERE,ITEMS,ORDER,config

NOTES={
 '01':('沿用原有铁剑 C 版。对称剑脊配黑色交叉编绳，握柄中心是全系列持握基准。','原始工程只读。转台沿用之前保存的 48 帧渲染，未重做铁剑。'),
 '02':('盾格前后都有铜框、四个凸铆钉；两翼向外收尖，六边形配重前后嵌铁。'.replace('；','。'),'重点看盾格厚度和手部空间。剑身按铁剑的 1.5 倍宽，铜框侧壁按装配厚度补全。'),
 '03':('斧面从厚实的斧眼向单侧圆弧开锋，砧背收成方头。木柄穿进斧眼，下设双箍。','留意圆弧边缘的亮度及皮柄粗细。背部依正面补成对称磨口，已减弱大斧面的重复磨纹。'),
 '04':('虎首以颅骨、耳、眉、眼、开口双颚与獠牙塑形，斧背分为四束锻金虎鬃。','两侧各有獠牙和琥珀眼。额纹、眉弓深度和鬃毛厚度根据侧面推定。请从斧背及刃尖方向看虎口与斧刃的衔接。'),
 '05':('以正、右、俯和透视图互相核对。六棱柱分三段收腰，银边接短颈铜环，两颗铜珠独立车削。','在最下方铜环与上珠之间留出约 10.7 cm 净握区，双珠向尾端集中。请确认这个持握空间和金属珠比例。'),
 '06':('斧背为方锤，顶缘逐级隆起，正反两面都做了独立青铜山印。仅在嵌缝处留琥珀色。','斧头实宽 66.5 cm。厚度与背面山印按结构补全，握柄在中段内收。留意台阶转折和磨口接合。'),
 '07':('实宽 21 cm 的双面槽重刀有独立斜切磨口，龙首、银角、须、獠牙和层甲环抱刀根。','表中宽度包含两侧龙角。握区约 28.9 cm，龙角弧度、护手背面和龙须离柄间距需结合双手持握再验收。'),
 '08':('左右月刃分别放样，以四支立体金云相连。八道金芒环绕凸起的日轮，云纹之间真实镂空。','后侧继续使用日轮与祥云。卷云的叠层和杆身装饰做了取舍，建议转到斜后方检查镂空与纹饰密度。'),
 '09':('主刃回勾、单侧背锥、立体虎印及两侧各三层金翼构成斧头。六爪包住柄尾，炽纹在金属内部。','虎印及翼甲正反双面，虎爪沿柄尾环列。请重点看虎印凸起、侧面体量和回勾区域，握姿和挥砍余量留待后续实机确认。')
}

# 读取可见范围，避免画布留白影响统一比例。
def footprint(file):
    with Image.open(file) as im:
        assert im.mode=='RGBA',file
        mask=np.asarray(im.getchannel('A'))>=128
        y,x=np.nonzero(mask)
        assert len(x)>500 and x.min()>2 and x.max()<im.width-3 and y.min()>2 and y.max()<im.height-3,file
        return [float((y.max()-y.min()+1)/im.height),float((im.height-1-y.max())/im.height)]

# 每件均可脱离总览页单独拖动旋转。
def spin_page(file,name,frames):
    s=(HERE/'SpinView.html').read_text(encoding='utf-8')
    s=s.replace('@@NAME@@',name).replace('@@N@@',str(len(frames)-1)).replace('@@FRAMES@@',json.dumps(frames))
    file.write_text(s,encoding='utf-8',newline='\n')

# 只引用既有的铁剑文件，未重建其模型或覆盖原画。
def iron():
    d=ROOT/'01_IronSword/Blender/C'
    stem=d/'IronSword_C'
    assert hashlib.sha256(stem.with_suffix('.blend').read_bytes()).hexdigest()=='4a4ee736ebe55ddb17b5a79008a82b810de616394d4900904f15c4fd94209fc3'
    viewer=HERE/'IronSwordPreview.html'
    if len(sys.argv)>1:
        frames=sorted(Path(sys.argv[1]).glob('view*.webp'))
        assert len(frames)==48
        spin_page(viewer,'铁剑',['data:image/webp;base64,'+base64.b64encode(f.read_bytes()).decode() for f in frames])
    assert viewer.is_file()
    entry=dict(num='01',name='铁剑',tier='T1',group='普通',form='古朴汉剑',len=96.25,
      width=14.44,depth=6.66,tris=786,maps=3,art='01_IronSword/item.normal.warrior.weapon.t1_C.png',
      spin='Forge/IronSwordPreview.html',script=None,report=None,side=None,desc=NOTES['01'][0],note=NOTES['01'][1])
    rel=stem.relative_to(ROOT).as_posix()
    entry.update(blend=rel+'.blend',glb=rel+'.glb',studio=rel+'_Studio.png',front=rel+'_Front.png',
                 detail=rel+'_Hilt.png',grip=rel+'_Hilt.png')
    return entry

# 检查每个本体、导出包、视图和转台均为本次模型输出。
def collect(i):
    num=i['num']
    art,d,asset,name,uid,L=config(num)
    q=json.loads((d/'Validation.json').read_text(encoding='utf-8'))
    assert q['item']==uid and q['glb_reimport']=='passed' and q['materials']==1
    assert q['length_cm']==round(100*L,3) and not q['gaps'] and not q['self_intersections'],num
    assert q['source_sha256']==hashlib.sha256(art.read_bytes()).hexdigest()
    for ext in ('blend','glb'):
        assert q[ext+'_sha256']==hashlib.sha256((d/(asset+'.'+ext)).read_bytes()).hexdigest()
    newest=(d/(asset+'.blend')).stat().st_mtime
    files={'blend':asset+'.blend','glb':asset+'.glb','spin':'Preview.html','script':'Build.py','report':'Validation.json'}
    for title,res in [('Front',(1200,1800)),('Side',(768,1600)),('Studio',(2160,1440)),('Detail',(1600,1200)),('Grip',(1440,960))]:
        f=d/(title+'.png')
        with Image.open(f) as im:
            assert im.size==res and f.stat().st_mtime>=newest
            im.verify()
        files[title.lower()]=f.name
    frames=[]
    for n in range(36):
        f=d/'Turntable'/f'{n:02d}.webp'
        assert f.stat().st_mtime>=newest
        with Image.open(f) as im:
            assert im.size==(624,936)
        footprint(f)
        frames.append('Turntable/'+f.name)
    spin_page(d/'Preview.html',name,frames)
    data={key:(d/file).relative_to(ROOT).as_posix() for key,file in files.items()}
    data.update(num=num,name=name,tier=i['tier'],group=i['group'],form=i['form'],art=i['src'],
                len=q['length_cm'],width=round(q['width_cm'],2),depth=round(q['depth_cm'],2),
                tris=q['triangles'],maps=len(q['textures']),desc=NOTES[num][0],note=NOTES[num][1])
    return data

selection=(ROOT/'战士武器选图.html').read_text(encoding='utf-8')
items=json.loads(re.search('^const items=(.+);$',selection,re.M).group(1))
assert [i['id'] for i in items]==[i[3] for i in ITEMS]
entries=[iron()]+[collect(i) for i in items]
for p in entries:
    p['a']=footprint(ROOT/p['art'])
    p['b']=footprint(ROOT/p['front'])
    assert .88<p['b'][0]<.9
    for field in ('art','front','studio','side','detail','grip','spin','blend','glb','script','report'):
        if p[field]:assert (ROOT/p[field]).is_file()
    print(p['num'],p['name'],p['len'],p['width'],p['depth'],p['tris'],p['maps'],round(p['b'][0]*100,3))
html=(HERE/'Hall.html').read_text(encoding='utf-8').replace('@@DATA@@',json.dumps(entries,ensure_ascii=False))
(ROOT/'战士武器模型验收.html').write_text(html,encoding='utf8',newline='\n')

