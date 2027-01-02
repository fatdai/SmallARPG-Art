"""在隔离浏览器中抽查侧后图和背面，截图仅用于检查，原图不变。"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import base64
from run import config
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge', headless=True)
    p=browser.new_page(viewport={'width':1460,'height':1200})
    p.goto((Path(__file__).resolve().parents[1]/'战士武器模型验收.html').as_uri())
    for start in [2,6]:
        tags=[]
        for n in range(start,start+4):
            _,d,_,name,_,_=config(str(n).zfill(2))
            tags.append('<div style="width:58px;color:white">'+name+'</div>')
            tags.extend('<img style="height:295px" src="'+(d/'Turntable'/f'{k:02d}.webp').as_uri()+'">' for k in [3,8,12,16,18,22,29])
        p.evaluate('v=>document.body.innerHTML=v', '<section style="display:grid;grid-template-columns:60px repeat(7,1fr);align-items:center;background:#384350">'+''.join(tags)+'</section>')
        p.locator('img').evaluate_all('(imgs)=>Promise.all(imgs.map(i=>i.decode()))')
        print(base64.b64encode(p.screenshot(type='jpeg',quality=92)).decode())
    browser.close()

