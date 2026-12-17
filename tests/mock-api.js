// In-memory stand-in for the Supabase API, applying the same privacy rules as schema.sql.
// Used only by tests: load it before index.html's script and set window.EVENLY_API.
(function(){
  const K='evenly-mock-db';
  const uuid=()=>crypto.randomUUID();
  const ts=()=>new Date().toISOString();
  let db;
  const fresh=()=>{try{db=JSON.parse(localStorage.getItem(K))}catch(e){db=null}db=db||{groups:[],members:[],expenses:[],shares:[],settlements:[],notes:[]}};
  const save=()=>localStorage.setItem(K,JSON.stringify(db));
  const uid=localStorage.getItem('evenly-mock-user')||(()=>{const u=uuid();localStorage.setItem('evenly-mock-user',u);return u})();
  const isMember=g=>db.members.some(m=>m.group_id===g&&m.user_id===uid);
  const mine=m=>db.members.some(x=>x.id===m&&x.user_id===uid);
  const fail=m=>{throw new Error(m)};
  const api={user:{id:uid},
    async loadAll(){const ex=db.expenses.filter(e=>isMember(e.group_id)&&!e.deleted_at);
      return {groups:db.groups.filter(g=>isMember(g.id)),members:db.members.filter(m=>isMember(m.group_id)),expenses:ex,
        shares:db.shares.filter(s=>mine(s.member_id)||db.expenses.some(e=>e.id===s.expense_id&&mine(e.paid_by))),
        settlements:db.settlements.filter(s=>mine(s.from_member)||mine(s.to_member)),notes:db.notes.filter(n=>mine(n.from_member)||mine(n.to_member)),recurring:(db.recurring||[]).filter(r=>r.created_by===uid&&isMember(r.group_id))}},
    async createGroup(name,me,friends){const g={id:uuid(),name,invite:uuid().slice(0,10),created_at:ts(),is_test:false};db.groups.push(g);
      db.members.push({id:uuid(),group_id:g.id,user_id:uid,name:me,upi:null,created_at:ts()});
      for(const f of friends)db.members.push({id:uuid(),group_id:g.id,user_id:null,name:f,upi:null,created_at:ts()});save();return g.id},
    async preview(inv){const g=db.groups.find(g=>g.invite===inv);if(!g)return null;
      return {id:g.id,name:g.name,open:db.members.filter(m=>m.group_id===g.id&&!m.user_id).map(m=>({id:m.id,name:m.name})),joined:0,already:isMember(g.id)}},
    async join(inv,member,name){const g=db.groups.find(g=>g.invite===inv)||fail('invite not found');if(isMember(g.id))return g.id;
      const m=member&&db.members.find(m=>m.id===member&&m.group_id===g.id&&!m.user_id);
      if(m){m.user_id=uid;if(name)m.name=name}else db.members.push({id:uuid(),group_id:g.id,user_id:uid,name:name||'Friend',upi:null,created_at:ts()});save();return g.id},
    async addMembers(gid,names){isMember(gid)||fail('not in group');for(const n of names)db.members.push({id:uuid(),group_id:gid,user_id:null,name:n,upi:null,created_at:ts()});save()},
    async addExpense(x){isMember(x.gid)||fail('not in this group');const tot=x.shares.reduce((a,s)=>a+s.amount,0);if(tot!==x.amount)fail('shares add up to '+tot+' not '+x.amount);
      const id=uuid();db.expenses.push({id,group_id:x.gid,descr:x.desc,amount:x.amount,paid_by:x.paidBy,mode:x.mode,how:x.how,src:x.src,created_by:uid,created_at:ts(),deleted_at:null});
      for(const s of x.shares)db.shares.push({expense_id:id,member_id:s.member,amount:s.amount});save();return id},
    async deleteExpense(id,undo){const e=db.expenses.find(e=>e.id===id);if(e)e.deleted_at=undo?null:ts();save()},
    async settle(rows){for(const r of rows){if(!((mine(r.from_member)&&r.status==='claimed')||(mine(r.to_member)&&r.status==='confirmed')))fail('row-level security');
      db.settlements.push({...r,id:uuid(),created_at:ts(),confirmed_at:r.status==='confirmed'?ts():null})}save()},
    async answer(id,yes){const s=db.settlements.find(s=>s.id===id&&s.status==='claimed'&&mine(s.to_member))||fail('cannot answer this');s.status=yes?'confirmed':'rejected';s.confirmed_at=yes?ts():null;save()},
    async note(row){mine(row.from_member)||fail('row-level security');db.notes.push({...row,id:uuid(),created_at:ts()});save()},
    async updateMe(name,upi){db.members.filter(m=>m.user_id===uid).forEach(m=>{m.name=name;m.upi=upi||null});save()},
    async ai(body){if(window.MOCK_AI)return window.MOCK_AI(body);throw new Error('AI not configured')},
    v2:true,
    async saveExpense(x){isMember(x.gid)||fail('not in this group');const tot=x.shares.reduce((a,s)=>a+s.amount,0);if(tot!==x.amount)fail('shares add up to '+tot+' not '+x.amount);
      let id=x.id;const f={group_id:x.gid,descr:x.desc,amount:x.amount,paid_by:x.paidBy,mode:x.mode,how:x.how,src:x.src,category:x.cat||'other',receipt:x.receipt||null,pins:x.pins||null};
      if(id){const e=db.expenses.find(e=>e.id===id&&!e.deleted_at)||fail('not found');mine(e.paid_by)||fail('only the person who paid can edit this');Object.assign(e,f,{updated_at:ts()});db.shares=db.shares.filter(s=>s.expense_id!==id)}
      else{id=uuid();db.expenses.push({id,...f,created_by:uid,created_at:ts(),deleted_at:null})}
      for(const s of x.shares)if(s.amount>0)db.shares.push({expense_id:id,member_id:s.member,amount:s.amount,items:s.items||null});save();return id},
    async uploadReceipt(gid,blob){isMember(gid)||fail('not in group');const r=await new Promise(res=>{const f=new FileReader();f.onload=()=>res(f.result);f.readAsDataURL(blob)});const k=gid+'/'+uuid()+'.jpg';(db.files=db.files||{})[k]=r;save();return k},
    async receiptUrl(path){return (db.files||{})[path]||''},
    async renameGroup(gid,name){isMember(gid)||fail('not in group');db.groups.find(g=>g.id===gid).name=name;save()},
    async addRecurring(row){isMember(row.group_id)||fail('not in group');(db.recurring=db.recurring||[]).push({id:uuid(),active:true,...row,created_by:uid});save()},
    async updRecurring(id,p){const r=(db.recurring||[]).find(r=>r.id===id&&r.created_by===uid);if(r)Object.assign(r,p);save()},
    async delRecurring(id){db.recurring=(db.recurring||[]).filter(r=>!(r.id===id&&r.created_by===uid));save()},
    fx:!window.MOCK_NOFX,
    async setFace(face){if(window.MOCK_NOFX)fail('column members.face does not exist');db.members.filter(m=>m.user_id===uid).forEach(m=>m.face=face);save()},
    async setNick(member,nick,open){if(window.MOCK_NOFX)fail('function set_nick does not exist');const t=db.members.find(m=>m.id===member)||fail('no such person');
      const c=db.members.find(m=>m.group_id===t.group_id&&m.user_id===uid)||fail('not in this group');const v=(nick||'').trim().replace(/\s+/g,' ').slice(0,20)||null;
      if(c.id!==t.id&&t.nick_by===t.id)fail('locked: they chose their own');
      if(v&&/(kanj(oo|u)s|chindi|cheap|freeload|mooch|\bbroke\b|beggar|defaulter|\bchor\b|thief|fraud|\bdebt|never pays|\bowes?\b|fat|ugly)/i.test(v))fail('kind: keep it kind');
      if(open&&c.id===t.id){t.nick=null;t.nick_by=null}else{t.nick=v;t.nick_by=c.id}t.nick_at=ts();save()},
    async linkEmail(){},async feedback(row){fresh();(db.feedback=db.feedback||[]).push({...row,user_id:uid,created_at:ts()});save()},async signOut(){localStorage.removeItem('evenly-mock-user')}
  };
  // read the stored database fresh before every call, so two pages never overwrite each other
  for(const k of Object.keys(api))if(typeof api[k]==='function'){const f=api[k];api[k]=(...a)=>{fresh();return f(...a)}}
  window.EVENLY_API=api;
})();
