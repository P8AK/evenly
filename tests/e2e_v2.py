# Browser test of the v2 features against tests/mock-api.js: bill photo pins, edit, search, spend, repeating costs, archive.
# Run from the repo root: python3 tests/e2e_v2.py
import re,json
from playwright.sync_api import sync_playwright
BASE=__import__('pathlib').Path('index.html').resolve().as_uri()
mock=open('tests/mock-api.js').read()
def T(*a):print(*a,flush=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome'); ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script(mock); ctx.route(re.compile(r'.*jsdelivr.*'), lambda r: r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    J=lambda sel: pg.evaluate("s=>document.querySelector(s).click()",sel)
    def as_user(u): pg.evaluate(f"localStorage.setItem('evenly-mock-user','{u}');localStorage.setItem('evenly-onb','1')"); pg.wait_for_timeout(600)
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user('u-a'); pg.goto(BASE); pg.wait_for_timeout(700)
    pg.fill('#wn','Aarav'); pg.fill('#wg','Toit crew'); pg.fill('#wf','Priya, Rohan'); pg.click('[data-a="wgo"]'); pg.wait_for_timeout(600)
    link=re.search(r'\?j=([\w-]+)',pg.inner_text('.sheet')).group(1); J('#sheet [data-a=close]'); pg.wait_for_timeout(300)
    # bill photo flow
    pg.click('.tabs .add'); pg.wait_for_timeout(300); pg.fill('#fa','3200'); pg.press('#fa','Tab'); pg.fill('#fd','Toit Brewpub')
    pg.set_input_files('#fphoto','tests/sample-bill.jpg'); pg.wait_for_timeout(900)
    pg.click('.billrow [data-a=smode][data-k=items]'); pg.wait_for_timeout(300)  # v5: with AI off a photo starts as an even split
    T('mode items?', pg.locator('[data-a=smode][data-k=items].on').count(), 'board', pg.locator('#board img').count(), 'cat on:', pg.inner_text('.chipz.cats button.on'))
    box=pg.locator('#board img').bounding_box()
    for i,(y,price,name) in enumerate([(0.215,'840','Pepperoni pizza'),(0.293,'960','Chicken biryani'),(0.37,'880','Pints')]):
        pg.locator('#board img').click(position={'x':box['width']*0.3,'y':box['height']*y}); pg.wait_for_timeout(250)
        nm=pg.locator('[data-a=itname]').last; nm.fill(name); pr=pg.locator('[data-a=itprice]').last; pr.fill(price); pr.press('Tab'); pg.wait_for_timeout(250)
        box=pg.locator('#board img').bounding_box(); T('pin',i,pg.locator('#board .pin').count(), pg.evaluate('document.elementFromPoint(%f,%f)?.outerHTML?.slice(0,80)'%(box['x']+box['width']*0.3, box['y']+box['height']*0.293)))
    T('pins on board', pg.locator('#board .pin').count())
    # claim pizza for Priya: open item 1 then cycle Priya to "most"
    pg.locator('.itm .ln').first.click(); pg.wait_for_timeout(200)
    for _ in range(3): pg.locator('.itm.open [data-a=itw]').nth(1).click(); pg.wait_for_timeout(120)
    pg.screenshot(path='/tmp/ev2_pins.png')
    T('faces', pg.inner_text('.faces').replace('\n',' '))
    J('[data-a=frep][data-k=""]') if pg.locator('[data-a=frep]').count() else None
    pg.click('[data-a=saveexp]'); pg.wait_for_timeout(900)
    T('after save err', pg.inner_text('#ferr') if pg.locator('#ferr').count() else '-')
    T('group', pg.inner_text('#app').replace('\n',' | ')[:300])
    # rent monthly
    pg.click('.tabs .add'); pg.wait_for_timeout(300); pg.fill('#fa','30000'); pg.press('#fa','Tab'); pg.fill('#fd','Flat rent'); pg.press('#fd','Tab')
    pg.click('[data-a=frep][data-k=month]'); pg.wait_for_timeout(150); T('rep note', pg.locator('.sheet .note').filter(has_text='every month').inner_text())
    pg.click('[data-a=saveexp]'); pg.wait_for_timeout(800)
    # open toit expense detail
    pg.click('[data-a=gtab][data-k=exp]'); pg.wait_for_timeout(300)
    pg.fill('#gq','toit'); pg.wait_for_timeout(200); T('search toit ->', pg.inner_text('#glist').replace('\n',' | '))
    pg.locator('#glist [data-a=exp]').first.click(); pg.wait_for_timeout(800)
    T('detail', pg.inner_text('.sheet').replace('\n',' | ')[:400]); pg.screenshot(path='/tmp/ev2_detail.png')
    pg.click('[data-a=editexp]'); pg.wait_for_timeout(700); T('edit title', pg.inner_text('.sheet h3'), 'mode', pg.inner_text('.seg [aria-pressed=true]'))
    pg.fill('#fd','Toit Brewpub, Friday'); pg.click('[data-a=saveexp]'); pg.wait_for_timeout(800)
    T('edited row', pg.inner_text('#glist').replace('\n',' | ')[:200])
    pg.click('[data-a=gtab][data-k=spend]'); pg.wait_for_timeout(300); pg.screenshot(path='/tmp/ev2_spend.png',full_page=True)
    T('spend', pg.inner_text('#app').replace('\n',' | ')[:350])
    # settings
    pg.click('[data-a=gset]'); pg.wait_for_timeout(300); T('settings', pg.inner_text('.sheet').replace('\n',' | ')[:400]); pg.screenshot(path='/tmp/ev2_settings.png')
    pg.fill('#gname','Toit gang'); pg.click('[data-a=grename]'); pg.wait_for_timeout(500); T('renamed', pg.inner_text('.ghero'))
    # make the rent due in the past and reload to trigger runDue
    pg.evaluate("(()=>{const db=JSON.parse(localStorage.getItem('evenly-mock-db'));db.recurring[0].next_on='2026-11-15';localStorage.setItem('evenly-mock-db',JSON.stringify(db))})()")
    pg.wait_for_timeout(400); pg.goto(BASE); pg.wait_for_timeout(1500)
    T('after runDue rent count', pg.evaluate("JSON.parse(localStorage.getItem('evenly-mock-db')).expenses.filter(e=>e.descr==='Flat rent').length"), pg.evaluate("JSON.parse(localStorage.getItem('evenly-mock-db')).recurring[0].next_on"))
    # activity
    pg.click('[data-a=tab][data-k=notes]'); pg.wait_for_timeout(300); pg.fill('#aq','rent'); pg.wait_for_timeout(200); T('activity rent', pg.inner_text('#alist').replace('\n',' | ')[:250]); pg.screenshot(path='/tmp/ev2_activity.png')
    # archive
    pg.click('[data-a=tab][data-k=groups]'); pg.click('[data-a=group]'); pg.wait_for_timeout(300); pg.click('[data-a=gset]'); pg.wait_for_timeout(200); pg.click('[data-a=garch]'); pg.wait_for_timeout(300)
    J('#sheet [data-a=close]'); pg.click('[data-a=tab][data-k=groups]'); pg.wait_for_timeout(300); T('groups', pg.inner_text('#app').replace('\n',' | ')[:250])
    pg.click('[data-a=tab][data-k=pool]'); pg.wait_for_timeout(300); pg.screenshot(path='/tmp/ev2_you.png',full_page=True)
    # Priya joins and opens Toit
    as_user('u-p'); pg.goto(BASE+'?j='+link); pg.wait_for_timeout(800); pg.click('[data-a="jp"] >> text=Priya'); pg.click('[data-a="jgo"]'); pg.wait_for_timeout(800)
    pg.click('[data-a=gtab][data-k=exp]'); pg.wait_for_timeout(300); pg.locator('#glist [data-a=exp]', has_text='Toit').first.click(); pg.wait_for_timeout(800)
    T('priya detail', pg.inner_text('.sheet').replace('\n',' | ')[:400]); T('edit btn for priya', pg.locator('[data-a=editexp]').count()); pg.screenshot(path='/tmp/ev2_priya.png')
    T('errs', errs)
