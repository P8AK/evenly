-- Evenly v7: the split description is readable by the whole group, and "Equal, except" rows used to
-- name who paid less or more, and how much. Replace that text in rows saved before the app fix. Safe to run again.
update public.expenses set how = 'Equal, with a few differences'
 where mode = 'except' and how like 'Equal, except%';
update public.recurring set template = jsonb_set(template, '{how}', '"Equal, with a few differences"')
 where template->>'mode' = 'except' and template->>'how' like 'Equal, except%';
