"""用隔离的 Edge 会话检验相对链接、实物比例、转台与移动端。"""
from pathlib import Path
import base64
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1450,'height':890},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(5000)
    page.goto((root/'战士武器模型验收.html').as_uri())
    def snapshot():
        """内存中检视页面，保留渲染原件。"""
        print(base64.b64encode(page.screenshot(type='jpeg',quality=86)).decode())
    def images(selector):
        """等待屏幕上当前的每张图片完成解码。"""
        page.locator(selector).evaluate_all('(list)=>Promise.all(list.map(i=>i.decode()))')
    images('#rack img')
    assert page.locator('#rack img').count()==9
    page.locator('#board').screenshot(path=str(root/'九件武器同尺预览.png'))
    snapshot()
    for scale in ['life','even']:
        page.locator('#'+scale).click()
        for src in ['render','concept']:
            page.locator('#'+src).click()
            images('#rack img')
            heights=page.evaluate("all.map((a,i)=>document.querySelectorAll('.stage img')[i].height*(orig?a.a[0]:a.b[0])/(actual?a.len:1))")
            assert max(heights)-min(heights)<(.02 if scale=='life' else 1.1)
            if scale=='even' and src=='render':snapshot()
    page.locator('#tone').click()
    page.locator('#life').click()
    page.locator('#render').click()
    modes=page.locator('#modes button')
    for i in range(9):
        page.locator('.slot').nth(i).click()
        assert page.locator('#drawer').is_visible()
        images('#viewer img')
        for k in ['studio','side','detail','grip']:
            btn=page.locator('[data-key="'+k+'"]')
            if btn.is_visible():
                btn.click()
                images('#viewer img')
        page.locator('[data-key="spin"]').click()
        child=page.frame_locator('iframe')
        shot=child.locator('#weapon')
        shot.evaluate('i=>i.decode()')
        old=shot.get_attribute('src')
        child.locator('#angle').press('ArrowRight')
        shot.evaluate('i=>i.decode()')
        assert shot.get_attribute('src')!=old
        child.locator('#step').click()
        page.wait_for_timeout(220)
        child.locator('#step').click()
        assert float(child.locator('#deg').inner_text().strip('°'))>10
        for href in page.locator('#downloads a').evaluate_all('a=>a.map(x=>x.getAttribute("href"))'):
            assert (root/href).is_file()
        if i==3:
            page.locator('[data-key="compare"]').click()
            images('#viewer img')
            snapshot()
        page.locator('#close').click()
    page.set_viewport_size({'width':390,'height':844})
    page.locator('.slot').nth(3).click()
    images('#viewer img')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('PASS 9 weapons, 2 scales, 2 sources, stills, links, spin, mobile')
    browser.close()

