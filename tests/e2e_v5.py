# Browser test of v5: snap the bill, Evenly reads the items (AI), shows an even split as a review,
# then the user taps an item to make it uneven. Also the fallbacks: AI fails, and AI switched off.
# Run from the repo root: python3 tests/e2e_v5.py   (screenshots go to /tmp/ev5_*.png)
import re, json
from playwright.sync_api import sync_playwright
BASE=__import__('pathlib').Path('index.html').resolve().as_uri()
mock=open('tests/mock-api.js').read()
def T(*a):print(*a,flush=True)
fails=[]
def ok(c,msg):
    T(('PASS ' if c else 'FAIL ')+msg)
    if not c: fails.append(msg)
# What the `ai` function returns for v's Punjabi Flavours bill (prices are line totals in rupees).
BILL={'place':'Punjabi Flavours','total':1417.5,'items':[
 {'name':'Dal Tadka','qty':1,'price':240},{'name':'Paneer Butter Masala','qty':1,'price':360},{'name':'Mix Veg','qty':1,'price':190},
 {'name':'Jeera Pulao','qty':1,'price':180},{'name':'Dahi Bhalla','qty':1,'price':140},{'name':'Tandoori Roti','qty':4,'price':160},
 {'name':'Masala Papad','qty':2,'price':80}]}  # items ₹1,350 + 5% GST ₹67.50
def cfg(ai): return "Object.defineProperty(window,'EVENLY_CONFIG',{configurable:true,get(){return this.__c},set(v){this.__c=Object.assign(v,{ai:%s})}});"%('true' if ai else 'false')
AI_OK="window.MOCK_AI=async b=>{await new Promise(r=>setTimeout(r,700));if(b.kind!=='bill'||!b.image)throw new Error('bad');return %s};"%json.dumps(BILL)
AI_FAIL="window.MOCK_AI=async b=>{await new Promise(r=>setTimeout(r,300));throw new Error('down')};"
def run(pw,ai,aiscript,tag):
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome'); ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2)
    ctx.add_init_script(cfg(ai)+aiscript); ctx.add_init_script(mock); ctx.route(re.compile(r'.*jsdelivr.*'), lambda r: r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    def as_user(u): pg.evaluate(f"localStorage.setItem('evenly-mock-user','{u}');localStorage.setItem('evenly-onb','1')"); pg.wait_for_timeout(500)
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user('u-a'); pg.goto(BASE); pg.wait_for_timeout(800)
    pg.fill('#wn','Aarav'); pg.fill('#wg','Dinner'); pg.fill('#wf','Priya, Rohan'); pg.click('[data-a="wgo"]'); pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#sheet [data-a=close]').click()"); pg.wait_for_timeout(300)
    pg.click('.tabs .add'); pg.wait_for_timeout(400)
    return b,pg,errs
with sync_playwright() as pw:
    # 1. AI on: photo -> items read -> even split review -> tap one item -> uneven -> save
    b,pg,errs=run(pw,True,AI_OK,'on')
    ok('Evenly reads the items and splits it evenly' in pg.inner_text('#sheet'),'bill row says Evenly reads the items')
    pg.set_input_files('#fphoto','tests/sample-bill.jpg'); pg.wait_for_timeout(250)
    s=pg.inner_text('#sheet'); ok('Reading your bill' in s,'shows “Reading your bill…” while the AI works'); pg.screenshot(path='/tmp/ev5_reading.png')
    ok(pg.locator('#board').count()==0,'no pin board to fiddle with')
    pg.wait_for_timeout(1200); s=pg.inner_text('#sheet'); pg.screenshot(path='/tmp/ev5_review.png')
    T('  review:',pg.inner_text('#rev').replace('\n',' | '))
    ok('Read 7 items from Punjabi Flavours' in s,'review lists 7 items from the bill')
    ok(pg.input_value('#fa')=='1417.5','total filled from the bill (₹1,417.50 with GST)')
    ok(pg.input_value('#fd')=='Punjabi Flavours','description filled with the restaurant')
    ok('Split evenly' in s and 'Split evenly between 3' in s,'starts as an even split for 3')
    ok(pg.locator('.itm').count()==7 and 'Everyone · tap if only some had it' in s,'items listed, each shared by everyone')
    faces=pg.inner_text('.faces'); T('  faces:',faces.replace('\n',' '))
    amts=sorted(int(x.replace(',','')) for x in re.findall(r'₹([\d,]+)',faces)); ok(sum(amts)>=1417 and max(amts)-min(amts)<=1,'each face shows an even share '+str(amts))
    # Uneven: only Rohan had the Dahi Bhalla
    pg.locator('.itm .ln').filter(has_text='Dahi Bhalla').click(); pg.wait_for_timeout(250)
    for _ in range(3): pg.locator('.itm.open [data-a=itw]').nth(2).click(); pg.wait_for_timeout(120)
    s=pg.inner_text('#sheet'); pg.screenshot(path='/tmp/ev5_uneven.png',full_page=True)
    ok('Split by who had what' in s,'review switches to “by who had what”')
    faces=pg.inner_text('.faces'); T('  faces after:',faces.replace('\n',' '))
    v=[int(x.replace(',','')) for x in re.findall(r'₹([\d,]+)',faces)]; ok(len(v)==3 and v[2]>v[0] and abs(sum(v)-1417.5)<=1,'Rohan pays more, total still adds up '+str(v))
    pg.click('[data-a=reveven]'); pg.wait_for_timeout(200); ok('Split evenly' in pg.inner_text('#sheet'),'“Back to even” undoes the claims')
    pg.locator('.itm .ln').filter(has_text='Dahi Bhalla').click(); pg.wait_for_timeout(200)
    for _ in range(3): pg.locator('.itm.open [data-a=itw]').nth(2).click(); pg.wait_for_timeout(120)
    pg.click('[data-a=saveexp]'); pg.wait_for_timeout(1000)
    db=json.loads(pg.evaluate("localStorage.getItem('evenly-mock-db')")); e=db['expenses'][-1]; sh=[x['amount'] for x in db['shares'] if x['expense_id']==e['id']]
    T('  saved:',e['descr'],e['amount'],e['mode'],sh)
    ok(e['amount']==141750 and sum(sh)==141750 and e['mode']=='items','saved ₹1,417.50 split by items, shares add up')
    ok(not errs,'no page errors '+str(errs[:3])); b.close()
    # 2. AI on but it fails: falls back to an even split on the typed total
    b,pg,errs=run(pw,True,AI_FAIL,'fail')
    pg.set_input_files('#fphoto','tests/sample-bill.jpg'); pg.wait_for_timeout(1000); s=pg.inner_text('#sheet'); pg.screenshot(path='/tmp/ev5_fail.png')
    T('  fail sheet:',s.replace('\n',' | ')[:400]); ok('Couldn’t read the bill right now' in s and pg.locator('[data-a=smode][data-k=equal].on').count()==1,'AI failure falls back to Equally with a clear note')
    pg.fill('#fa','900'); pg.press('#fa','Tab'); pg.wait_for_timeout(200)
    ok('₹300' in pg.inner_text('.faces'),'typed total splits evenly (₹300 each)')
    ok(not errs,'no page errors '+str(errs[:3])); b.close()
    # 3. AI off: photo is attached, split stays even, items are optional
    b,pg,errs=run(pw,False,'','off')
    pg.fill('#fa','1500'); pg.press('#fa','Tab'); pg.set_input_files('#fphoto','tests/sample-bill.jpg'); pg.wait_for_timeout(900); s=pg.inner_text('#sheet'); pg.screenshot(path='/tmp/ev5_off.png'); T('  off sheet:',s.replace('\n',' | ')[:500])
    ok('Bill photo added' in s and pg.locator('[data-a=smode][data-k=equal].on').count()==1 and '₹500' in pg.inner_text('.faces'),'AI off: photo attached, even split ₹500 each')
    ok(pg.locator('.billrow [data-a=smode][data-k=items]').count()==1,'AI off: “Split by items” is one tap away')
    ok(not errs,'no page errors '+str(errs[:3])); b.close()
T('\n'+('ALL PASS' if not fails else str(len(fails))+' FAILED'))
