-- Evenly scoreboard, as the capstone brief defines it. Run in Supabase SQL Editor.
-- Settlement rate: per pair (who owes whom in a group), payer-confirmed payments within 7 days of the first amount owed.
-- Excludes groups marked is_test and deleted expenses. Mark your own test groups with:
--   update groups set is_test = true where name = '...';
with g as (select id from groups where not is_test),
e as (select x.* from expenses x join g on g.id = x.group_id where x.deleted_at is null),
involved as (  -- people who joined through the product and were part of a logged expense
  select distinct m.user_id from members m
  join e on e.group_id = m.group_id
  left join shares s on s.expense_id = e.id and s.member_id = m.id
  where m.user_id is not null and (s.member_id is not null or e.paid_by = m.id)),
repeat_groups as (select group_id from e group by group_id having count(distinct (created_at at time zone 'Asia/Kolkata')::date) >= 2),
owed as (  -- each share owed to someone else, with its 7-day window
  select e.group_id, s.member_id as debtor, e.paid_by as creditor, s.amount, e.created_at
  from e join shares s on s.expense_id = e.id where s.member_id <> e.paid_by),
pair_owed as (select group_id, debtor, creditor, sum(amount) amt, min(created_at) first_at from owed group by 1,2,3),
pair_paid as (
  select p.group_id, p.debtor, p.creditor, least(p.amt, coalesce(sum(st.amount),0)) paid
  from pair_owed p left join settlements st on st.group_id = p.group_id and st.from_member = p.debtor and st.to_member = p.creditor
    and st.status = 'confirmed' and st.confirmed_at <= p.first_at + interval '7 days'
  group by p.group_id, p.debtor, p.creditor, p.amt)
select
  (select count(*) from involved) as users_onboarded,
  (select count(*) from repeat_groups) as repeat_transaction_groups,
  round(100.0 * (select coalesce(sum(paid),0) from pair_paid pp join pair_owed po using (group_id,debtor,creditor) where po.first_at <= now() - interval '7 days')
        / nullif((select sum(amt) from pair_owed where first_at <= now() - interval '7 days'),0), 1) as settlement_rate_pct_closed_windows,
  round(100.0 * (select coalesce(sum(paid),0) from pair_paid) / nullif((select sum(amt) from pair_owed),0), 1) as settlement_rate_pct_so_far,
  ((select sum(amt) from pair_owed)/100)::int as rupees_owed,
  ((select sum(paid) from pair_paid)/100)::int as rupees_settled_in_7_days;
