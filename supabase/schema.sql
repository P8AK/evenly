-- Evenly beta schema. Paste into Supabase: SQL Editor -> New query -> Run.
-- Amounts are in paise (bigint). Every person is a row in members, per group.
-- Privacy rule: a share is visible only to the person who owes it and to the payer.

create extension if not exists pgcrypto;

create table if not exists public.groups(
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 1 and 40),
  invite text not null unique default substr(replace(gen_random_uuid()::text,'-',''),1,10),
  created_by uuid not null default auth.uid() references auth.users on delete set null,
  is_test boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists public.members(
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references public.groups on delete cascade,
  user_id uuid references auth.users on delete set null,
  name text not null check (char_length(name) between 1 and 24),
  upi text check (upi is null or char_length(upi) <= 60),
  added_by uuid default auth.uid(),
  joined_at timestamptz,
  created_at timestamptz not null default now(),
  unique (group_id, user_id)
);

create table if not exists public.expenses(
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references public.groups on delete cascade,
  descr text not null check (char_length(descr) between 1 and 60),
  amount bigint not null check (amount > 0 and amount <= 100000000),
  paid_by uuid not null references public.members on delete cascade,
  mode text not null default 'equal',
  how text check (how is null or char_length(how) <= 300),
  src text not null default 'app',
  created_by uuid not null default auth.uid(),
  created_at timestamptz not null default now(),
  deleted_at timestamptz
);

create table if not exists public.shares(
  expense_id uuid not null references public.expenses on delete cascade,
  member_id uuid not null references public.members on delete cascade,
  amount bigint not null check (amount >= 0),
  primary key (expense_id, member_id)
);

create table if not exists public.settlements(
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references public.groups on delete cascade,
  from_member uuid not null references public.members on delete cascade,
  to_member uuid not null references public.members on delete cascade,
  amount bigint not null check (amount > 0),
  method text not null default 'upi' check (method in ('upi','cash','other')),
  status text not null default 'claimed' check (status in ('claimed','confirmed','rejected')),
  created_by uuid not null default auth.uid(),
  created_at timestamptz not null default now(),
  confirmed_at timestamptz
);

-- Plan-to-pay day and "Let Evenly ask for me" reminders, private to the pair.
create table if not exists public.notes(
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references public.groups on delete cascade,
  from_member uuid not null references public.members on delete cascade,
  to_member uuid not null references public.members on delete cascade,
  kind text not null check (kind in ('plan','nudge','auto','tone')),
  plan_by date,
  tone text,
  created_at timestamptz not null default now()
);

create index if not exists members_user on public.members(user_id);
create index if not exists expenses_group on public.expenses(group_id);
create index if not exists shares_member on public.shares(member_id);
create index if not exists settle_group on public.settlements(group_id);

-- server-set timestamps, so nobody can backdate a payment to inflate the 7-day settlement rate
create or replace function public.stamp_settlement() returns trigger language plpgsql as $$
begin
  if tg_op = 'INSERT' then
    new.created_at := now(); new.created_by := auth.uid();
    new.confirmed_at := case when new.status = 'confirmed' then now() end;
  end if;
  return new;
end $$;
drop trigger if exists stamp_settlement on public.settlements;
create trigger stamp_settlement before insert on public.settlements for each row execute function public.stamp_settlement();
create or replace function public.stamp_note() returns trigger language plpgsql as $$ begin new.created_at := now(); return new; end $$;
drop trigger if exists stamp_note on public.notes;
create trigger stamp_note before insert on public.notes for each row execute function public.stamp_note();
create or replace function public.stamp_member() returns trigger language plpgsql as $$ begin new.created_at := now(); new.added_by := auth.uid(); return new; end $$;
drop trigger if exists stamp_member on public.members;
create trigger stamp_member before insert on public.members for each row execute function public.stamp_member();

-- helpers (security definer so policies don't recurse)
create or replace function public.is_member(g uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select exists(select 1 from members where group_id = g and user_id = auth.uid()) $$;

create or replace function public.mine(m uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select exists(select 1 from members where id = m and user_id = auth.uid()) $$;

create or replace function public.expense_visible_share(e uuid, m uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select exists(select 1 from members where id = m and user_id = auth.uid())
       or exists(select 1 from expenses x join members p on p.id = x.paid_by where x.id = e and p.user_id = auth.uid()) $$;

alter table public.groups enable row level security;
alter table public.members enable row level security;
alter table public.expenses enable row level security;
alter table public.shares enable row level security;
alter table public.settlements enable row level security;
alter table public.notes enable row level security;

drop policy if exists g_sel on public.groups;
create policy g_sel on public.groups for select to authenticated using (is_member(id));
drop policy if exists g_upd on public.groups;
create policy g_upd on public.groups for update to authenticated using (is_member(id)) with check (is_member(id));

drop policy if exists m_sel on public.members;
create policy m_sel on public.members for select to authenticated using (is_member(group_id));
drop policy if exists m_ins on public.members;
create policy m_ins on public.members for insert to authenticated with check (is_member(group_id) and user_id is null);
drop policy if exists m_upd on public.members;
create policy m_upd on public.members for update to authenticated using (user_id = auth.uid() or (user_id is null and is_member(group_id))) with check (user_id = auth.uid() or (user_id is null and is_member(group_id)));

drop policy if exists e_sel on public.expenses;
create policy e_sel on public.expenses for select to authenticated using (is_member(group_id));
drop policy if exists e_upd on public.expenses;
create policy e_upd on public.expenses for update to authenticated using (created_by = auth.uid() or mine(paid_by)) with check (created_by = auth.uid() or mine(paid_by));

drop policy if exists s_sel on public.shares;
create policy s_sel on public.shares for select to authenticated using (expense_visible_share(expense_id, member_id));

drop policy if exists st_sel on public.settlements;
create policy st_sel on public.settlements for select to authenticated using (mine(from_member) or mine(to_member));
drop policy if exists st_ins on public.settlements;
-- the person who owes says "I've paid" (claimed); the payer can record cash they got (confirmed)
create policy st_ins on public.settlements for insert to authenticated with check (
  is_member(group_id) and created_by = auth.uid() and (
    (mine(from_member) and status = 'claimed') or (mine(to_member) and status = 'confirmed')));
drop policy if exists st_upd on public.settlements;
create policy st_upd on public.settlements for update to authenticated using (mine(to_member)) with check (mine(to_member));

drop policy if exists n_sel on public.notes;
create policy n_sel on public.notes for select to authenticated using (mine(from_member) or mine(to_member));
drop policy if exists n_ins on public.notes;
create policy n_ins on public.notes for insert to authenticated with check (is_member(group_id) and mine(from_member));

-- create a group with me as the first member, plus friends by name
create or replace function public.create_group(p_name text, p_me text, p_friends text[] default '{}', p_test boolean default false)
returns uuid language plpgsql security definer set search_path = public as $$
declare g uuid; f text;
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  insert into groups(name, created_by, is_test) values (left(trim(p_name),40), auth.uid(), p_test) returning id into g;
  insert into members(group_id, user_id, name, joined_at) values (g, auth.uid(), left(trim(p_me),24), now());
  foreach f in array coalesce(p_friends,'{}') loop
    if char_length(trim(f)) > 0 then insert into members(group_id, name) values (g, left(trim(f),24)); end if;
  end loop;
  return g;
end $$;

-- what someone sees when they open an invite link, before joining
create or replace function public.invite_preview(p_invite text)
returns json language sql stable security definer set search_path = public as $$
  select json_build_object('id', g.id, 'name', g.name,
    'open', coalesce((select json_agg(json_build_object('id', m.id, 'name', m.name) order by m.created_at) from members m where m.group_id = g.id and m.user_id is null), '[]'::json),
    'joined', (select count(*) from members m where m.group_id = g.id and m.user_id is not null),
    'already', exists(select 1 from members m where m.group_id = g.id and m.user_id = auth.uid()))
  from groups g where g.invite = p_invite $$;

-- join through the invite: claim a name the payer already added, or join as someone new
create or replace function public.join_group(p_invite text, p_member uuid default null, p_name text default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare g uuid; m uuid;
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  select id into g from groups where invite = p_invite;
  if g is null then raise exception 'invite not found'; end if;
  select id into m from members where group_id = g and user_id = auth.uid();
  if m is not null then return g; end if;
  if p_member is not null then
    update members set user_id = auth.uid(), joined_at = now(), name = coalesce(nullif(left(trim(p_name),24),''), name)
      where id = p_member and group_id = g and user_id is null returning id into m;
  end if;
  if m is null then
    insert into members(group_id, user_id, name, joined_at) values (g, auth.uid(), coalesce(nullif(left(trim(p_name),24),''),'Friend'), now());
  end if;
  return g;
end $$;

-- log an expense with its shares in one step; shares must add up
create or replace function public.add_expense(p_group uuid, p_descr text, p_amount bigint, p_paid_by uuid, p_mode text, p_how text, p_src text, p_shares json)
returns uuid language plpgsql security definer set search_path = public as $$
declare e uuid; tot bigint; bad int;
begin
  if not is_member(p_group) then raise exception 'not in this group'; end if;
  if not exists(select 1 from members where id = p_paid_by and group_id = p_group) then raise exception 'payer not in group'; end if;
  select coalesce(sum((v->>'amount')::bigint),0), count(*) filter (where not exists(select 1 from members m where m.id = (v->>'member')::uuid and m.group_id = p_group))
    into tot, bad from json_array_elements(p_shares) v;
  if bad > 0 then raise exception 'share for someone outside the group'; end if;
  if tot <> p_amount then raise exception 'shares add up to % not %', tot, p_amount; end if;
  insert into expenses(group_id, descr, amount, paid_by, mode, how, src, created_by)
    values (p_group, left(coalesce(nullif(trim(p_descr),''),'Shared expense'),60), p_amount, p_paid_by, left(p_mode,20), left(p_how,300), left(coalesce(p_src,'app'),12), auth.uid())
    returning id into e;
  insert into shares(expense_id, member_id, amount)
    select e, (v->>'member')::uuid, (v->>'amount')::bigint from json_array_elements(p_shares) v where (v->>'amount')::bigint > 0;
  return e;
end $$;

-- payer confirms or says "not received yet"
create or replace function public.answer_settlement(p_id uuid, p_ok boolean)
returns void language plpgsql security definer set search_path = public as $$
begin
  update settlements set status = case when p_ok then 'confirmed' else 'rejected' end, confirmed_at = case when p_ok then now() end
   where id = p_id and status = 'claimed' and mine(to_member);
  if not found then raise exception 'cannot answer this'; end if;
end $$;

grant usage on schema public to anon, authenticated;
grant select on all tables in schema public to authenticated;
grant insert on public.members, public.settlements, public.notes to authenticated;
-- updates are limited to safe columns; money changes go through the functions above
grant update (name) on public.groups to authenticated;
grant update (name, upi) on public.members to authenticated;
grant update (descr, deleted_at) on public.expenses to authenticated;
revoke all on all tables in schema public from anon;
grant execute on function public.create_group, public.invite_preview, public.join_group, public.add_expense, public.answer_settlement to authenticated;
revoke execute on function public.create_group, public.join_group, public.add_expense, public.answer_settlement from anon;
