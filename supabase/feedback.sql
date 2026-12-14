-- Tester feedback. Anyone signed in to the app can add a note; nobody can read notes through the app.
-- Read them in Supabase: Table Editor, then feedback (or the query at the bottom).
create table if not exists feedback (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  name text check (char_length(name) <= 60),
  rating smallint check (rating between 1 and 5),
  note text check (char_length(note) <= 2000),
  screen text check (char_length(screen) <= 100),
  created_at timestamptz not null default now()
);
alter table feedback enable row level security;
drop policy if exists feedback_insert on feedback;
create policy feedback_insert on feedback for insert to authenticated with check (user_id = auth.uid());
revoke all on feedback from anon, authenticated;
grant insert (name, rating, note, screen) on feedback to authenticated;

-- select created_at at time zone 'Asia/Kolkata' as at, name, rating, screen, note from feedback order by created_at desc;
