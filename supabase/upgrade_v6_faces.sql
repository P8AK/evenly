-- Evenly v6: your usual order as your face, and group nicknames.
-- Run once in the Supabase SQL editor (safe to run again). Until it is run, the app keeps working:
-- your order shows only on your own phone and nicknames stay switched off.

alter table public.members add column if not exists face text;
alter table public.members add column if not exists nick text;
alter table public.members add column if not exists nick_by uuid references public.members(id) on delete set null;
alter table public.members add column if not exists nick_at timestamptz;

do $$ begin
  alter table public.members add constraint members_face_ok check (face is null or face ~ '^[a-z]{2,16}$');
exception when duplicate_object then null; end $$;
do $$ begin
  alter table public.members add constraint members_nick_len check (nick is null or char_length(nick) between 1 and 20);
exception when duplicate_object then null; end $$;

-- You set your own order on all your member rows (the m_upd policy already limits updates to your own rows).
grant update (face) on public.members to authenticated;

-- Nicknames only change through this function, never by a direct update.
-- Anyone in the group can give someone a nickname. The person it is about can change it,
-- remove it, or turn nicknames off for themselves in that group (remove = locked until they reopen).
create or replace function public.set_nick(p_member uuid, p_nick text, p_open boolean default false)
returns void language plpgsql security definer set search_path = public as $$
declare t members; c uuid; v text;
begin
  select * into t from members where id = p_member;
  if not found then raise exception 'no such person'; end if;
  select id into c from members where group_id = t.group_id and user_id = auth.uid();
  if c is null then raise exception 'not in this group'; end if;
  v := nullif(left(regexp_replace(trim(coalesce(p_nick, '')), '\s+', ' ', 'g'), 20), '');
  if c <> t.id and t.nick_by = t.id then raise exception 'locked: they chose their own'; end if;
  if v is not null and v ~* '(kanj(oo|u)s|makh?h?ich(oo|u)s|chindi|cheap|freeload|mooch|\mbroke\M|bh?ikh?ari|beggar|udh?aar|defaulter|\mchor\M|thief|fraud|scam|\mdebt|karz|never pays|\mowes?\M|paisa|paise|fat|mota|moti|kala|kaali|ugly)' then
    raise exception 'kind: keep it kind';
  end if;
  if p_open and c = t.id then
    update members set nick = null, nick_by = null, nick_at = now() where id = t.id;
  else
    update members set nick = v, nick_by = c, nick_at = now() where id = t.id;
  end if;
end $$;
revoke all on function public.set_nick(uuid, text, boolean) from public, anon;
grant execute on function public.set_nick(uuid, text, boolean) to authenticated;

notify pgrst, 'reload schema';
