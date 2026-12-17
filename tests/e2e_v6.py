# Browser test of v6: your usual order is your face, and group nicknames that the person controls.
# Run from the repo root: python3 tests/e2e_v6.py   (screenshots go to /tmp/ev6_*.png)
import re, json
from playwright.sync_api import sync_playwright
BASE=__import__('pathlib').Path('index.html').resolve().as_uri()
mock=open('tests/mock-api.js').read()
def T(*a):print(*a,flush=True)
fails=[]
def ok(c,msg):
    T(('PASS ' if c else 'FAIL ')+msg)
    if not c: fails.append(msg)
def setup(pw,nofx=False):
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome'); ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2)
    ctx.add_init_script(("window.MOCK_NOFX=true;" if nofx else "")+mock); ctx.route(re.compile(r'.*jsdelivr.*'), lambda r: r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    return b,pg,errs
def as_user(pg,u): pg.evaluate(f"localStorage.setItem('evenly-mock-user','{u}');localStorage.setItem('evenly-onb','1')"); pg.wait_for_timeout(300)
def close(pg): pg.evaluate("document.querySelector('#sheet [data-a=close]')?.click()"); pg.wait_for_timeout(300)
def db(pg): return json.loads(pg.evaluate("localStorage.getItem('evenly-mock-db')"))
with sync_playwright() as pw:
    b,pg,errs=setup(pw)
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user(pg,'u-a'); pg.goto(BASE); pg.wait_for_timeout(800)
    ok(pg.locator('.ordrow .ordt').count()==12,'start form offers 12 usual orders')
    pg.fill('#wn','Aarav'); pg.fill('#wg','Goa trip'); pg.fill('#wf','Priya, Rohan')
    pg.click('.ordrow [data-k=chai]'); pg.screenshot(path='/tmp/ev6_start.png',full_page=True)
    pg.click('[data-a="wgo"]'); pg.wait_for_selector('.seats'); pg.wait_for_timeout(400)
    inv=db(pg)['groups'][0]['invite']; close(pg)
    ok([m.get('face') for m in db(pg)['members'] if m['user_id']=='u-a']==['chai'],'Aarav’s chai is saved as his face')
    ok(pg.locator('.seats .seat').count()==3,'group screen seats all 3 people')
    ok(pg.locator('.seats .seat').first.locator('.av.o svg').count()==1,'Aarav’s seat shows his chai, not initials')
    pg.screenshot(path='/tmp/ev6_group_a.png',full_page=True)
    # Priya joins with momos
    as_user(pg,'u-p'); pg.goto(BASE+'?j='+inv); pg.wait_for_timeout(900)
    pg.click('[data-a=jp][data-k]:has-text("Priya")'); pg.click('.ordrow [data-k=momos]'); pg.screenshot(path='/tmp/ev6_join.png',full_page=True)
    pg.click('[data-a="jgo"]'); pg.wait_for_timeout(1200); close(pg)
    ok(pg.locator('.seat .av.o').count()==2,'after Priya joins, two faces are orders (Rohan has not joined)')
    # Priya gives Aarav a nickname; a mean one is refused
    pg.locator('.seat').first.click(); pg.wait_for_timeout(300)
    s=pg.inner_text('#sheet'); ok('Usual order: Cutting chai' in s,'tapping Aarav shows his usual order')
    pg.fill('#nki','Kanjoos'); pg.click('[data-a=nksave]'); pg.wait_for_timeout(300)
    ok('Keep it kind' in pg.inner_text('#nkerr'),'a money-shaming nickname is refused')
    pg.fill('#nki','Chai Paglu'); pg.click('[data-a=nksave]'); pg.wait_for_timeout(600); pg.screenshot(path='/tmp/ev6_give.png')
    ok('Chai Paglu' in pg.inner_text('#sheet'),'sheet shows the new nickname'); close(pg)
    ok('Chai Paglu' in pg.inner_text('.seats'),'Aarav’s seat now reads Chai Paglu')
    # Aarav sees it as a quick thing, keeps it, then removes it
    as_user(pg,'u-a'); pg.goto(BASE); pg.wait_for_timeout(900)
    home=pg.inner_text('#app'); ok('Priya calls you “Chai Paglu” in Goa trip' in home,'Aarav is told about the nickname on Home')
    pg.screenshot(path='/tmp/ev6_home_a.png',full_page=True)
    pg.click('[data-a=nkkeep]'); pg.wait_for_timeout(400)
    ok('calls you' not in pg.inner_text('#app'),'Keep it clears the quick thing')
    pg.click('[data-a=tab][data-k=groups]'); pg.click('[data-a=group]'); pg.wait_for_timeout(600)
    pg.locator('.seat').first.click(); pg.wait_for_timeout(300); pg.screenshot(path='/tmp/ev6_me.png')
    ok('From Priya' in pg.inner_text('#sheet'),'Aarav sees who gave it')
    pg.click('[data-a=nkdel]'); pg.wait_for_timeout(500)
    ok('turned nicknames off' in pg.inner_text('#sheet'),'removing it turns nicknames off for him here'); close(pg)
    # Aarav nicknames Rohan (not joined yet)
    pg.locator('.seat').nth(2).click(); pg.wait_for_timeout(300); pg.fill('#nki','DJ'); pg.click('[data-a=nksave]'); pg.wait_for_timeout(500); close(pg)
    ok('DJ' in pg.inner_text('.seats'),'Rohan’s seat reads DJ')
    # add-expense faces use the nickname
    pg.click('.tabs .add'); pg.wait_for_timeout(400)
    ok('DJ' in pg.inner_text('.faces'),'the who-was-in faces use the group nickname'); pg.screenshot(path='/tmp/ev6_add.png'); close(pg)
    # Priya can no longer change Aarav's
    as_user(pg,'u-p'); pg.goto(BASE); pg.wait_for_timeout(800); pg.click('[data-a=tab][data-k=groups]'); pg.click('[data-a=group]'); pg.wait_for_timeout(600)
    pg.locator('.seat').nth(0).click(); pg.wait_for_timeout(300)
    s=pg.inner_text('#sheet'); ok('prefers no nickname' in s and pg.locator('#nki').count()==0,'Priya can’t re-nickname Aarav after he removed it'); close(pg)
    # Priya changes her order on the You tab
    pg.click('[data-a=tab][data-k=pool]'); pg.wait_for_timeout(400); pg.click('.ordg [data-k=beer]'); pg.wait_for_timeout(500)
    ok([m.get('face') for m in db(pg)['members'] if m['user_id']=='u-p']==['beer'],'Priya switches to a pint from the You tab')
    pg.screenshot(path='/tmp/ev6_you.png',full_page=True)
    ok(not errs,'no page errors '+str(errs[:3])); b.close()
    # Fallback: database not upgraded yet
    b,pg,errs=setup(pw,nofx=True)
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user(pg,'u-x'); pg.goto(BASE); pg.wait_for_timeout(800)
    pg.fill('#wn','Meera'); pg.fill('#wg','Flat 4B'); pg.fill('#wf','Kabir'); pg.click('.ordrow [data-k=dosa]'); pg.click('[data-a="wgo"]'); pg.wait_for_timeout(900); close(pg)
    ok(pg.locator('.seat').first.locator('.av.o').count()==1,'before the SQL upgrade, your order still shows on your own phone')
    pg.locator('.seat').nth(1).click(); pg.wait_for_timeout(300)
    ok('switch on after the next Evenly update' in pg.inner_text('#sheet'),'nicknames say they switch on after the update')
    ok(not errs,'no page errors (fallback) '+str(errs[:3])); b.close()
T('\n'+('ALL PASS' if not fails else str(len(fails))+' FAILED'))
