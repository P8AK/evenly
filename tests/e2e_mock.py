# Browser test against tests/mock-api.js: three friends join, split, pay and confirm.
# Run from the repo root: python3 tests/e2e_mock.py (needs playwright and Chrome).
import re,sys
from playwright.sync_api import sync_playwright
BASE=''+__import__('pathlib').Path('index.html').resolve().as_uri()+''
mock=open('tests/mock-api.js').read()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome'); ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script(mock); ctx.route(re.compile(r'.*jsdelivr.*'), lambda r: r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    def as_user(u):
        pg.evaluate(f"localStorage.setItem('evenly-mock-user','{u}');localStorage.setItem('evenly-onb','1')")
        pg.wait_for_timeout(1500)  # let localStorage commit before the next page reads it
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user("u-aarav"); pg.goto(BASE); pg.wait_for_timeout(500)
    pg.fill('#wn','Aarav'); pg.fill('#wg','Goa trip'); pg.fill('#wf','Priya, Rohan, Meera'); pg.click('[data-a="wgo"]'); pg.wait_for_timeout(500)
    link=re.search(r'\?j=([\w-]+)',pg.inner_text('.sheet')).group(1); print('invite',link)
    pg.wait_for_timeout(400); pg.click('[data-a="close"]')
    # expense 1: 2400 equal
    pg.click('.tabs .add'); pg.wait_for_timeout(300); pg.fill('#fa','2400'); pg.fill('#fd','Villa'); pg.click('[data-a="saveexp"]'); pg.wait_for_timeout(400)
    # expense 2: 1000 except Rohan only 100
    pg.click('.tabs .add'); pg.wait_for_timeout(300); pg.fill('#fa','1000'); pg.press('#fa','Tab'); pg.fill('#fd','Dinner')
    pg.click('[data-a="smode"][data-k="except"]'); pg.click('.face >> nth=2'); pg.click('[data-a="adjk"][data-k="only"]'); pg.fill('#fadj','100'); pg.press('#fadj','Tab'); pg.wait_for_timeout(100)
    print('A faces', pg.inner_text('.faces').replace('\n',' ')); pg.click('[data-a="saveexp"]'); pg.wait_for_timeout(400)
    print('A group', pg.inner_text('#app').replace('\n',' | ')[:400])
    # Priya joins
    as_user('u-priya'); pg.goto(BASE+'?j='+link); pg.wait_for_timeout(600)
    print('join screen', pg.inner_text('.gate').replace('\n',' | ')[:200])
    pg.click('[data-a="jp"] >> text=Priya'); pg.click('[data-a="jgo"]'); pg.wait_for_timeout(600)
    print('url', pg.url)
    pg.click('[data-a="tab"][data-k="home"]'); pg.wait_for_timeout(200)
    print('B home', pg.inner_text('#app').replace('\n',' | ')[:300])
    pg.click('[data-a="tab"][data-k="groups"]'); pg.click('[data-a="group"]'); pg.click('[data-a="exp"] >> nth=0'); print('B exp', pg.inner_text('.sheet').replace('\n',' | ')); pg.click('[data-a="close"]')
    pg.click('[data-a="pair"] >> nth=0'); pg.wait_for_timeout(200); print('B pair', pg.inner_text('.sheet').replace('\n',' | ')[:250])
    pg.click('[data-a="markpaid"]'); pg.wait_for_timeout(400)
    # Aarav confirms
    as_user('u-aarav'); pg.goto(BASE); pg.wait_for_timeout(600)
    print('A home', pg.inner_text('#app').replace('\n',' | ')[:400])
    pg.click('[data-a="confirm"]'); pg.wait_for_timeout(500)
    print('overlay', pg.inner_text('#ov').replace('\n',' | ')[:120] if pg.locator('#ov.on').count() else 'none')
    pg.click('[data-a="ovclose"]') if pg.locator('#ov.on').count() else None
    print('A home2', pg.inner_text('#app').replace('\n',' | ')[:300])
    # nudge Rohan (not joined) and profile
    pg.click('[data-a="pair"] >> nth=0'); pg.wait_for_timeout(200); print('A pair', pg.inner_text('.sheet').replace('\n',' | ')[:300]); pg.click('[data-a="nudge"]'); pg.wait_for_timeout(300)
    pg.click('[data-a="tab"][data-k="pool"]'); pg.fill('#pu','aarav@okaxis'); pg.click('[data-a="saveme"]'); pg.wait_for_timeout(300)
    # Meera joins as new person, sees UPI link
    as_user('u-meera'); pg.goto(BASE+'?j='+link); pg.wait_for_timeout(500); pg.click('[data-a="jp"] >> text=Meera'); pg.click('[data-a="jgo"]'); pg.wait_for_timeout(500)
    pg.click('[data-a="tab"][data-k="home"]'); pg.click('[data-a="pair"] >> nth=0'); pg.wait_for_timeout(200)
    print('M pair', pg.inner_text('.sheet').replace('\n',' | ')[:250]); print('upi', pg.get_attribute('[data-a="upi"]','href'))
    pg.screenshot(path='/tmp/p6/m.png')
    print('errs',errs)
