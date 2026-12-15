# Browser test of v3 (recall + play): the Table, passport and badges, evening one-tap, printed receipt, Wrapped.
# Run from the repo root: python3 tests/e2e_v3.py   (screenshots go to /tmp/ev3_*.png)
import re
from playwright.sync_api import sync_playwright
BASE=__import__('pathlib').Path('index.html').resolve().as_uri()
mock=open('tests/mock-api.js').read()
def T(*a):print(*a,flush=True)
# Seed: Goa trip with a month of history (Nov) plus things this month, all shares exact.
SEED="""(()=>{const db=JSON.parse(localStorage.getItem('evenly-mock-db'));const g=db.groups[0],ms=db.members.filter(m=>m.group_id===g.id),[a,p,r]=ms;
 const add=(d,amt,days,cat,payer)=>{const id=crypto.randomUUID(),t=new Date(Date.now()-days*864e5).toISOString(),per=Math.floor(amt/3),rest=amt-per*2;
  db.expenses.push({id,group_id:g.id,descr:d,amount:amt,paid_by:(payer||a).id,mode:'equal',how:'',src:'app',category:cat,receipt:null,pins:null,created_by:db.members.find(m=>m.id===(payer||a).id).user_id||'x',created_at:t,deleted_at:null});
  [[a,rest],[p,per],[r,per]].forEach(([m,v])=>db.shares.push({expense_id:id,member_id:m.id,amount:v,items:null}))};
 add('Pizza at Fat Lulu',180000,1,'food');add('Beers at Toit',240000,2,'drinks');add('Cab to airport',90000,3,'travel');add('Villa, 2 nights',900000,4,'stay');
 add('Biryani 1 kg',96000,5,'food');add('Chai and Maggi',18000,6,'food');add('Movie tickets',75000,8,'fun');add('Blinkit run',42000,9,'groceries');add('WiFi bill',99900,10,'bills');
 const nd=new Date();nd.setDate(1);nd.setHours(12);const back=Math.round((Date.now()-nd)/864e5);
 add('Dinner at Thalassa',360000,back+5,'food');add('Scooty rent',120000,back+7,'travel');add('Bowling',90000,back+7,'fun');add('Groceries',60000,back+12,'groceries');
 localStorage.setItem('evenly-mock-db',JSON.stringify(db))})()"""
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome'); ctx=b.new_context(viewport={'width':390,'height':844},timezone_id='Asia/Kolkata')
    ctx.add_init_script(mock); ctx.route(re.compile(r'.*jsdelivr.*'), lambda r: r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    # pretend it's 8:30 pm IST today so the evening card shows
    pg.clock.install(time=__import__('datetime').datetime.now().replace(hour=15,minute=0,second=0))  # 15:00 UTC = 20:30 IST
    def as_user(u): pg.evaluate(f"localStorage.setItem('evenly-mock-user','{u}');localStorage.setItem('evenly-onb','1')"); pg.wait_for_timeout(1500)
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user('u-a'); pg.goto(BASE); pg.wait_for_timeout(800)
    pg.fill('#wn','Aarav'); pg.fill('#wg','Goa trip'); pg.fill('#wf','Priya, Rohan'); pg.click('[data-a="wgo"]'); pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#sheet [data-a=close]').click()")
    T('empty table:', pg.inner_text('.tbl').replace('\n',' | '))
    pg.evaluate(SEED); pg.wait_for_timeout(1500); pg.goto(BASE); pg.wait_for_timeout(1500)
    T('home:', pg.inner_text('#app').replace('\n',' | ')[:700]); pg.screenshot(path='/tmp/ev3_home.png',full_page=True)
    T('badge pop:', pg.inner_text('#bpop').replace('\n',' ') if pg.locator('#bpop.on').count() else 'none')
    # evening one-tap: Pizza at Fat Lulu prefilled
    if pg.locator('[data-a=eveadd]').count():
        pg.locator('[data-a=eveadd]').first.click(); pg.wait_for_timeout(400)
        T('evening prefill:', pg.input_value('#fa'), pg.input_value('#fd'), pg.inner_text('.chipz.cats button.on'))
        pg.click('[data-a=saveexp]'); pg.wait_for_timeout(500); pg.screenshot(path='/tmp/ev3_print.png')
        T('print slip:', pg.inner_text('#prt').replace('\n',' | ') if pg.locator('#prt').count() else 'none')
        pg.wait_for_timeout(2600)
    # the table
    pg.click('[data-a=tab][data-k=groups]'); pg.click('[data-a=group]'); pg.wait_for_timeout(800)
    T('objects on table:', pg.locator('.tbl .tob').count(), '| meta:', pg.inner_text('.tmeta').replace('\n',' '))
    pg.screenshot(path='/tmp/ev3_table.png')
    pg.locator('.tbl .tob').first.click(); pg.wait_for_timeout(400); T('tap object ->', pg.inner_text('.sheet h3')); pg.evaluate("document.querySelector('#sheet [data-a=close]').click()"); pg.wait_for_timeout(300)
    # Wrapped for the group
    pg.click('[data-a=wrapg]'); pg.wait_for_timeout(500)
    for i in range(5):
        T('wrap card',i+1,':', pg.inner_text('.wcard').replace('\n',' | ')); pg.screenshot(path=f'/tmp/ev3_wrap{i+1}.png')
        if i<4: pg.click('.wz.r'); pg.wait_for_timeout(450)
    with pg.expect_download() as dl: pg.click('[data-a=wshare]')
    d=dl.value; d.save_as('/tmp/ev3_wrapped.png'); T('share image saved:', d.suggested_filename)
    pg.click('[data-a=wclose]'); pg.wait_for_timeout(300)
    # passport in the You tab
    pg.click('[data-a=tab][data-k=pool]'); pg.wait_for_timeout(500)
    T('passport:', pg.inner_text('.pp').replace('\n',' | ')[:600]); pg.screenshot(path='/tmp/ev3_passport.png',full_page=True)
    with pg.expect_download() as dl: pg.click('[data-a=ics]')
    p=dl.value.path(); T('ics:', open(p).read().replace('\r\n',' / ')[:260])
    # last month wrapped
    pg.click('[data-a=wrapm]'); pg.wait_for_timeout(400); T('month wrap:', pg.inner_text('.wcard').replace('\n',' | ')); pg.click('[data-a=wclose]')
    # settle everything so the table clears: Priya and Rohan pay, Aarav confirms
    for u,n in [('u-p','Priya'),('u-r','Rohan')]:
        link=pg.evaluate("JSON.parse(localStorage.getItem('evenly-mock-db')).groups[0].invite")
        as_user(u); pg.goto(BASE+'?j='+link); pg.wait_for_timeout(800); pg.click(f'[data-a="jp"] >> text={n}'); pg.click('[data-a="jgo"]'); pg.wait_for_timeout(900)
        pg.click('[data-a="tab"][data-k="home"]'); pg.click('[data-a="pair"] >> nth=0'); pg.wait_for_timeout(300); pg.click('[data-a="markpaid"]'); pg.wait_for_timeout(600)
    as_user('u-a'); pg.goto(BASE); pg.wait_for_timeout(1200)
    for _ in range(2):
        pg.locator('[data-a="confirm"]').first.click(); pg.wait_for_timeout(700)
        if pg.locator('#ov.on').count(): pg.click('[data-a="ovclose"]')
    pg.click('[data-a=tab][data-k=groups]'); pg.click('[data-a=group]'); pg.wait_for_timeout(900)
    T('cleared table:', pg.inner_text('.tbl').replace('\n',' | ')); pg.screenshot(path='/tmp/ev3_clear.png')
    pg.wait_for_timeout(800); T('badge pop after square:', pg.inner_text('#bpop').replace('\n',' ') if pg.locator('#bpop.on').count() else 'none')
    pg.click('[data-a=tab][data-k=pool]'); pg.wait_for_timeout(500); T('squared up with:', pg.inner_text('.sqs').replace('\n',' ') if pg.locator('.sqs').count() else 'none')
    T('errs', errs)
