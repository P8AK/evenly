-- Evenly v2: edit expenses, categories, bill photos with pins, recurring costs, tester feedback.
-- Run once in the Supabase SQL editor after schema.sql. Safe to run again.
-- The app keeps working before this runs; it just hides the v2 features.

-- 1. New columns
alter table public.expenses add column if not exists category text not null default 'other';
alter table public.expenses drop constraint if exists expenses_category_check;
alter table public.expenses add constraint expenses_category_check
  check (category in ('food','drinks','groceries','travel','stay','rent','bills','fun','shopping','other'));
alter table public.expenses add column if not exists receipt text check (receipt is null or char_length(receipt) <= 200);
-- pins on the bill photo: [{x,y,name,price}], positions 0..1. Who had which pin lives in shares.items,
-- so each person still sees only their own claims (the payer sees all, as with shares).
alter table public.expenses add column if not exists pins jsonb check (pins is null or (jsonb_typeof(pins) = 'array' and jsonb_array_length(pins) <= 60));
alter table public.expenses add column if not exists updated_at timestamptz;
alter table public.shares add column if not exists items smallint[];

grant update (descr, deleted_at, category) on public.expenses to authenticated;

-- 2. Add or edit an expense in one call. p_id null = new. Only the payer can edit (they are the
-- only one who sees every share), and the shares must still add up to the total.
create or replace function public.save_expense(p_id uuid, p_group uuid, p_descr text, p_amount bigint, p_paid_by uuid,
  p_mode text, p_how text, p_src text, p_category text, p_receipt text, p_pins jsonb, p_shares json)
returns uuid language plpgsql security definer set search_path = public as $$
declare e uuid := p_id; tot bigint; bad int; cat text := coalesce(nullif(p_category,''),'other');
begin
  if not is_member(p_group) then raise exception 'not in this group'; end if;
  if not exists(select 1 from members where id = p_paid_by and group_id = p_group) then raise exception 'payer not in group'; end if;
  select coalesce(sum((v->>'amount')::bigint),0), count(*) filter (where not exists(select 1 from members m where m.id = (v->>'member')::uuid and m.group_id = p_group))
    into tot, bad from json_array_elements(p_shares) v;
  if bad > 0 then raise exception 'share for someone outside the group'; end if;
  if tot <> p_amount then raise exception 'shares add up to % not %', tot, p_amount; end if;
  if p_receipt is not null and p_receipt not like p_group::text || '/%' then raise exception 'receipt must be in this group''s folder'; end if;
  if e is null then
    insert into expenses(group_id, descr, amount, paid_by, mode, how, src, created_by, category, receipt, pins)
      values (p_group, left(coalesce(nullif(trim(p_descr),''),'Shared expense'),60), p_amount, p_paid_by, left(p_mode,20), left(p_how,300),
              left(coalesce(p_src,'app'),12), auth.uid(), cat, p_receipt, p_pins)
      returning id into e;
  else
    if not exists(select 1 from expenses x where x.id = e and x.group_id = p_group and x.deleted_at is null and mine(x.paid_by)) then
      raise exception 'only the person who paid can edit this'; end if;
    update expenses set descr = left(coalesce(nullif(trim(p_descr),''),'Shared expense'),60), amount = p_amount, paid_by = p_paid_by,
      mode = left(p_mode,20), how = left(p_how,300), category = cat, receipt = p_receipt, pins = p_pins, updated_at = now()
      where id = e;
    delete from shares where expense_id = e;
  end if;
  insert into shares(expense_id, member_id, amount, items)
    select e, (v->>'member')::uuid, (v->>'amount')::bigint,
           case when v->'items' is null or json_typeof(v->'items') <> 'array' then null
                else array(select x::smallint from json_array_elements_text(v->'items') x limit 60) end
      from json_array_elements(p_shares) v where (v->>'amount')::bigint > 0;
  return e;
end $$;
grant execute on function public.save_expense to authenticated;

-- 3. Recurring costs (rent, WiFi, a maid's salary). Each person sees and runs only their own;
-- the app logs the next one when its owner opens Evenly on or after the due date.
create table if not exists public.recurring(
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references public.groups on delete cascade,
  created_by uuid not null default auth.uid(),
  every text not null check (every in ('week','month')),
  next_on date not null,
  template jsonb not null check (octet_length(template::text) <= 8000),
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.recurring enable row level security;
drop policy if exists r_all on public.recurring;
create policy r_all on public.recurring for all to authenticated
  using (created_by = auth.uid() and is_member(group_id)) with check (created_by = auth.uid() and is_member(group_id));
grant select, insert, delete on public.recurring to authenticated;
grant update (next_on, active, template, every) on public.recurring to authenticated;

-- 4. Bill photos: private bucket, one folder per group. Only members of that group can add or open them.
create or replace function public.is_member_txt(t text) returns boolean
language sql stable security definer set search_path = public as
$$ select case when t ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then is_member(t::uuid) else false end $$;

insert into storage.buckets(id, name, public, file_size_limit, allowed_mime_types)
  values ('receipts', 'receipts', false, 3145728, array['image/jpeg','image/png','image/webp'])
  on conflict (id) do nothing;
drop policy if exists receipts_read on storage.objects;
create policy receipts_read on storage.objects for select to authenticated
  using (bucket_id = 'receipts' and public.is_member_txt((storage.foldername(name))[1]));
drop policy if exists receipts_add on storage.objects;
create policy receipts_add on storage.objects for insert to authenticated
  with check (bucket_id = 'receipts' and public.is_member_txt((storage.foldername(name))[1]));

-- 5. Tester feedback (same as feedback.sql; skipped if it already exists)
create table if not exists public.feedback (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  name text check (char_length(name) <= 60),
  rating smallint check (rating between 1 and 5),
  note text check (char_length(note) <= 2000),
  screen text check (char_length(screen) <= 100),
  created_at timestamptz not null default now()
);
alter table public.feedback enable row level security;
drop policy if exists feedback_insert on public.feedback;
create policy feedback_insert on public.feedback for insert to authenticated with check (user_id = auth.uid());
revoke all on public.feedback from anon, authenticated;
grant insert (name, rating, note, screen) on public.feedback to authenticated;
