# Browser test of v4 (gap-closers): reminders that reach friends outside the app, personal pay links,
# the Trip pass fake door, and the day-3 check-in.
# Run from the repo root: python3 tests/e2e_v4.py   (screenshots go to /tmp/ev4_*.png)
import re, json
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
BASE=__import__('pathlib').Path('index.html').resolve().as_uri()
mock=open('tests/mock-api.js').read()
def T(*a):print(*a,flush=True)
fails=[]
def ok(c,msg):
    T(('PASS ' if c else 'FAIL ')+msg)
    if not c: fails.append(msg)
# Seed: the group started 4 days ago; Aarav paid two things 3 days ago, split 3 ways.
SEED="""(()=>{const db=JSON.parse(localStorage.getItem('evenly-mock-db'));const g=db.groups[0];g.created_at=new Date(Date.now()-4*864e5).toISOString();
 const [a,p,r]=db.members.filter(m=>m.group_id===g.id);
 const add=(d,amt,days)=>{const id=crypto.randomUUID(),t=new Date(Date.now()-days*864e5).toISOString(),per=amt/3;
  db.expenses.push({id,group_id:g.id,descr:d,amount:amt,paid_by:a.id,mode:'equal',how:'',src:'app',category:'food',receipt:null,pins:null,created_by:a.user_id,created_at:t,deleted_at:null});
  [[a,per],[p,per],[r,per]].forEach(([m,v])=>db.shares.push({expense_id:id,member_id:m.id,amount:v,items:null}))};
 add('Dinner at Thalassa',270000,3);add('Cab to airport',90000,3);
 localStorage.setItem('evenly-mock-db',JSON.stringify(db))})()"""
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome'); ctx=b.new_context(viewport={'width':390,'height':844},timezone_id='Asia/Kolkata',accept_downloads=True)
    ctx.add_init_script(mock); ctx.route(re.compile(r'.*jsdelivr.*'), lambda r: r.abort()); ctx.route(re.compile(r'.*wa\.me.*'), lambda r: r.fulfill(body='ok'))
    opened=[]; ctx.on('page',lambda p: opened.append(p))
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.install(time=__import__('datetime').datetime.now().replace(hour=6,minute=0,second=0))  # 11:30 IST: no evening card
    def as_user(u): pg.evaluate(f"localStorage.setItem('evenly-mock-user','{u}');localStorage.setItem('evenly-onb','1')"); pg.wait_for_timeout(500)
    pg.goto(BASE); pg.evaluate("localStorage.clear()"); as_user('u-a'); pg.goto(BASE); pg.wait_for_timeout(800)
    pg.fill('#wn','Aarav'); pg.fill('#wg','Goa trip'); pg.fill('#wf','Priya, Rohan'); pg.click('[data-a="wgo"]'); pg.wait_for_timeout(600)
    sheet=pg.inner_text('#sheet'); ok('Or send each friend their own link' in sheet,'invite sheet offers personal links')
    pg.locator('[data-a=plink]').first.click(); pg.wait_for_timeout(800)
    u=unquote(opened[-1].url) if opened else ''; T('  personal link text:',u[-160:])
    ok('&to=' in u and '&m=' in u,'personal link carries the friend (m) and the payer (to)')
    pg.evaluate("document.querySelector('#sheet [data-a=close]').click()")
    pg.evaluate(SEED); pg.goto(BASE); pg.wait_for_timeout(1200)
    home=pg.inner_text('#app'); pg.screenshot(path='/tmp/ev4_home.png',full_page=True)
    ok('Evenly wrote Priya’s day-2 reminder' in home,'drafted day-2 reminder waits on Home')
    ok('Since your group started on Evenly' in home,'day-3 check-in shows after 3 days')
    # send the reminder: WhatsApp opens with Evenly's words and Priya's own link
    pg.locator('.qc').filter(has_text='Priya’s day-2').locator('[data-a=remsend]').click() if pg.locator('.qc').filter(has_text='Priya’s day-2').count() else None
    pg.wait_for_timeout(200)
    pg.wait_for_timeout(800); msg=unquote(opened[-1].url) if len(opened)>1 else ''
    T('  reminder text:',msg[:260])
    ok('quick note from Evenly' in msg and '&m=' in msg,'reminder text is Evenly’s, with Priya’s pay link')
    pg.wait_for_timeout(600); home2=pg.inner_text('#app')
    ok('Evenly wrote Priya’s day-2 reminder' not in home2,'sent reminder leaves the queue')
    plink=re.search(r'(\?j=[^\s]+)',msg).group(1)
    # check-in
    pg.locator('[data-a=ck]').nth(0).click(); pg.locator('[data-a=ck]').nth(1).click(); pg.fill('#ckn','Rohan paid before I asked'); pg.click('[data-a=cksend]'); pg.wait_for_timeout(500)
    ok('Since your group started on Evenly' not in pg.inner_text('#app'),'check-in disappears after sending')
    # trip pass
    pg.click('[data-a=tab][data-k=groups]'); pg.click('[data-a=group]'); pg.wait_for_timeout(700)
    ok(pg.locator('[data-a=tpass]').count()==1,'Trip pass card on the group screen'); pg.screenshot(path='/tmp/ev4_group.png',full_page=True)
    pg.click('[data-a=tpass]'); pg.wait_for_timeout(400); pg.screenshot(path='/tmp/ev4_tpass.png')
    ok('Tapping won’t charge you' in pg.inner_text('#sheet'),'Trip pass says nothing is charged')
    pg.click('[data-a=tpyes]'); pg.wait_for_timeout(500)
    ok(pg.locator('[data-a=tpass]').count()==0,'Trip pass card hides after answering')
    fb=json.loads(pg.evaluate("localStorage.getItem('evenly-mock-db')")).get('feedback',[])
    T('  feedback rows:',[(f['screen'],f.get('note')) for f in fb])
    ok([f['screen'] for f in fb]==['checkin:day3','trippass:view','trippass:yes'],'check-in and trip pass logged to feedback')
    # Priya opens her personal link: no name to pick, lands on her line with Aarav
    as_user('u-p'); pg.goto(BASE+plink); pg.wait_for_timeout(900); pg.screenshot(path='/tmp/ev4_join.png')
    ok('This link was made for Priya' in pg.inner_text('body'),'join screen knows it is Priya')
    pg.click('[data-a="jgo"]'); pg.wait_for_timeout(1200); pg.screenshot(path='/tmp/ev4_landed.png')
    s=pg.inner_text('#sheet') if pg.locator('#sheet.on').count() else ''
    T('  landed sheet:',s.replace('\n',' | ')[:200])
    ok('You owe Aarav' in s and '₹1,200' in s,'Priya lands straight on “You owe Aarav ₹1,200”')
    # plan to pay by Friday, then add it to her own calendar
    pg.click('[data-a=snooze][data-k=Fri]'); pg.wait_for_timeout(700)
    pg.click('[data-a=pair]') if pg.locator('[data-a=pair]').count() else None; pg.wait_for_timeout(500)
    ok(pg.locator('[data-a=planics]').count()==1,'Priya can put her plan date in her own calendar')
    with pg.expect_download() as dl: pg.click('[data-a=planics]')
    ics=open(dl.value.path()).read(); ok('SUMMARY:Pay Aarav Rs 1,200 on Evenly' in ics,'calendar file reads “Pay Aarav Rs 1,200 on Evenly”')
    pg.screenshot(path='/tmp/ev4_plan.png')
    ok(not errs,'no page errors '+str(errs[:3]))
    b.close()
T('\n'+('ALL PASS' if not fails else str(len(fails))+' FAILED'))
