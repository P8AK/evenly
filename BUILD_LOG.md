# Build log

| Date | What | Tool | What broke / workaround |
|---|---|---|---|
| 2026-12-06 | Clickable prototype v0.1: private pairwise balances, UPI pay link, payer confirms, Evenly reminders | Claude (artifact) | Demo data only; localStorage |
| 2026-12-07 | v0.2-0.3: WhatsApp silent log, UPI "Split it?" prompt, trip pool (simulated) | Claude | Trip pool parked for v2: the brief says Evenly must not move money |
| 2026-12-08 | v0.4 receipt look; uneven-split concepts A-D; v picked "Equal, except" plus bill photo into claim-your-portion pictures | Claude | Splitwise case study showed uneven splits are buried under "More options" |
| 2026-12-09 | v0.5 split engine: whole-rupee rounding, Equal except, items with pizza/bowl/glasses/bites, Numbers | Claude | Percent prefill summed to 100.1% after rounding; fixed by putting the remainder on the largest share |
| 2026-12-09 | Beta: Supabase schema with row-level security, invite-link join, payer-confirmed settling, scoreboard SQL; AI edge function | Claude, Postgres 16 locally | Couldn't run Supabase locally, so the rules were tested on plain Postgres with a stub auth schema and the UI against an in-memory mock with the same rules |
| 2026-12-09 | Found while testing: typing an amount and then tapping the description lost focus, because the form re-rendered on change | Playwright | Re-render after the focus moves, and put the cursor back |

## 2026-12-14: live test on p8ak.github.io/evenly
- Connected to Supabase (publishable key only). Anonymous sign-in, create_group, invite link all work live.
- Logged ₹900 "Equal, except" (one friend double share) → 225 / 225 / 450, saved through add_expense; survives reload.
- Signed out, opened the invite link as a new person: the preview listed unclaimed names; joined as "Test Friend B". B saw only their own ₹450 line, not the other friend's share (privacy rule holds on the real database).
- B tapped "I've paid ₹450": settlement saved, line shows "waiting" for the payer.
- AI helper: edge function not deployed yet, so "Fill it in for me" shows the offline guess (amount and payer right, uneven part missed). Works as designed until the function and key are added.
- Fixed: for a brand-new user, the how-it-works overlay opened on top of the invite sheet. The welcome screen already explains it, so new users now skip the overlay.
- Not tested live: payer confirming (the test payer was signed out to act as the friend; confirm is covered by the SQL tests and the mock end-to-end test).

## 2026-12-14: ready for testers
- AI features off by default (`ai: false` in config.js): typed fill and bill photo hidden; "By items" uses manual items or the sample bill. v chose to leave AI off for now.
- Feedback button on Home, Groups, group and You screens: rating (Confusing … Love it), a note, and the screen they were on. Stored in `feedback`; testers can insert only, nobody can read through the app (checked on local Postgres: select denied, spoofed user denied, bad rating denied).
- New users no longer see the how-it-works overlay on top of the invite sheet (checked on a Pixel 5 sized screen).
- Tester kit (WhatsApp message + day-3 questions): TESTERS.md.

## 2026-12-15: v2, from beta to finished product
Testers asked for more features and a more finished feel. v picked the full upgrade and "attach photo only" for bills (AI stays off).
- **Design:** new landing page ("Split the bill. Not the friendship."), logo, loading screen, colour avatars per person, category icons, group header with stats, Balances / Expenses / Spend tabs, softer cards, motion on screen changes (off for reduced-motion users). Beta labels removed.
- **Bill photo, pinned:** snap or upload the bill, tap each item on the photo to drop a numbered pin, type its price, tap who had it. Unclaimed items and tax are shared in proportion. The photo is kept as a receipt in a private storage bucket; each person sees the pins they had highlighted. Who had what is stored on each person's own share row, so the privacy rule still holds.
- **Edit expenses:** the payer (the only person who sees every share) can edit amount, split, category and description. Server function `save_expense` re-checks that shares add up.
- **Categories + Spend view:** auto-guessed from the description (Swiggy → Food, Uber → Travel…), changeable with one tap. Group Spend tab shows this month / last month / all time by category, plus your own share by category.
- **Activity tab with search** (replaces Notes): notes from Evenly on top, then every expense and payment, grouped by day, searchable and filterable.
- **Group settings:** rename, see who joined, stop repeating costs, archive a group (only for you).
- **Repeating costs:** "Every week / Every month" when adding. Logged automatically the next time its owner opens Evenly on or after the due date.
- **Install as app:** service worker, PNG icons, install button on Android; instructions on iPhone.
- Bugs fixed: closing the add sheet right after typing an amount reopened it; items with no price produced an empty split.
- Checked: upgrade_v2.sql on local Postgres (only payer edits, receipt must be in the group's folder, storage limited to members, recurring visible only to its owner). Browser tests on a 390px phone screen: tests/e2e_mock.py and tests/e2e_v2.py.

## 2026-12-15 · v3: recall and play (the Table, passport, Wrapped)
Why: testers said v2 still didn't feel more "mine" than Splitwise. v picked concepts A + D + C from the concepts canvas.
- **The Table** (every group screen): this month's expenses sit on a wooden table as the real thing (pizza, biryani bowl, pints, cab ticket, villa key tag, bill slip, grocery bag, ticket stub, receipt). Tap one to open it. More than 8 makes a "+N" pile. When you're square with everyone in the group, the table clears and a SQUARE stamp thumps down once.
- **Passport** (You tab, plus a strip on Home): this week's days, a weekly streak, 7 stamps (First split, Pizza diplomat, Bill pinner, Same-day settler, 7-day logger, 4-week streak, Table cleared) and a "Squared up with" stamp per friend. A small pop-up shows when you earn a new stamp. Private: no rankings, no comparison with anyone.
- **Evening one-tap**: after 6 pm, if you've logged nothing today, Home asks "Anything shared today?" with your usual expenses as one-tap chips (opens the add sheet prefilled).
- **Printed receipt**: saving an expense prints a little slip with a LOGGED stamp.
- **9 pm nudge**: downloads a daily calendar reminder (.ics). Real push notifications need a server; this needs none.
- **Wrapped**: 5 story cards per group (things, top category, the big one, busiest day, all together + SQUARE) and per month (Home promo in the first week of a month, or You tab). Share as a 1080×1920 image or WhatsApp text. Totals only; nobody's debts.
- Tests: tests/e2e_v3.py (plus e2e_v2.py and e2e_mock.py) all pass with no page errors.

## 2026-12-16 · v4: closing the gaps against the brief
Why: checking the submission against the brief showed that "Let Evenly ask for me" notes only appeared inside the app, so a friend who never opened Evenly never saw them, and the payer was back to chasing. v picked four gap-closers.
- **Reminders that reach friends outside the app:** on day 2 and day 5, Evenly drafts a private note in the payer's chosen tone. It waits as a quick thing on Home: one tap sends it on WhatsApp, only to that friend, with their own pay link. Sent or skipped once per stage, and also recorded in the app. Nothing goes to the group.
- **Personal pay links:** every friend gets their own link (`?j=<invite>&to=<payer>&m=<friend>`). It knows who they are ("This link was made for Priya"), joins in one tap and opens straight to "You owe Aarav ₹1,200" with the pay button. The invite sheet can send each friend who hasn't joined their own link. A friend who picks a "plan to pay by" day can put it in their own phone calendar, so only they get reminded.
- **Trip pass fake door (willingness-to-pay test):** groups with 3+ people and 2+ expenses see "Evenly Trip Pass · ₹99". Views and answers are logged to `feedback` (`trippass:view`, `trippass:yes`, `trippass:no`). The sheet says plainly that it isn't live and nothing is charged.
- **Day-3 check-in:** 3 days after a person's first group, Home asks the brief's question, "what changed in how you handle money?", with tap answers and a note. Saved to `feedback` as `checkin:day3`.
- **Bug found and fixed:** the app's own `open()` (the bottom sheet) shadowed `window.open`, so "Share on WhatsApp" in Wrapped silently opened an empty sheet. Links now open through a small helper.
- Tests: `tests/e2e_v4.py` (17 checks, all pass). `e2e_mock.py` and `e2e_v3.py` pass. `e2e_v2.py` times out waiting for the bill image in this environment, both before and after this change.

Reading the results (Supabase SQL editor):
```sql
select screen, count(*), count(distinct user_id) people from feedback where screen like 'trippass:%' group by screen;
select created_at at time zone 'Asia/Kolkata' at, name, note from feedback where screen = 'checkin:day3' order by created_at desc;
```

## v5 (2026-12-16): the bill photo reads itself
v tried "Add the bill photo" on a real Punjabi Flavours bill and found pinning each item by hand too fiddly.
Now, with the `ai` function on, snapping the bill:
1. shows "Reading your bill…" (the AI reads items, qty, line totals, tax and the restaurant name);
2. fills the total and description, lists the items, and starts as an **even split** in a review card
   ("Read 7 items from Punjabi Flavours · ₹1,417.50 — Split evenly: ₹472 each for 3");
3. to make it uneven, tap only the items some people didn't share and pick who had them. Tax and service
   follow what each person had. "Back to even" undoes it. No pins on the photo.
Fallbacks: if the AI call fails, or AI is off, the photo is attached and the expense stays **Equally** on the
typed total; "Split by items" (manual items or pins) is one tap away.
Why AI here: reading a crumpled Indian restaurant bill (GST lines, Hinglish item names, qty × price) is exactly
the part people skip; without it, uneven splits mean typing every line.
Test: `python3 tests/e2e_v5.py` (mocked AI result, AI failure, AI off).
AI provider: v set up Groq, so the `ai` edge function calls Groq's OpenAI-compatible chat API with
`qwen/qwen3.8-27b` (vision + JSON mode) and checks/cleans the JSON before returning it. Secret: `GROQ_API_KEY`
(a `gsk_` key saved as `ANTHROPIC_API_KEY` also works). The function's URL name in Supabase is `swift-function`
(config.js `aiFunction`).

## v6 (17 Dec): your usual order is your face, and group nicknames
v asked for something more than Splitwise's avatar picker. Two ideas, combined:
- **Your usual order is your face.** Pick what you always get (cutting chai, cold coffee, filter kaapi, momos,
  biryani, pizza slice, a pint, masala dosa, vada pav, pani puri, samosa, Maggi), drawn in Evenly's line style.
  It replaces initials everywhere: the people row on each group's table, balances, quick things, the
  who-was-in faces, the top bar. Picked on the start form, the join screen, the You tab, or a Home nudge.
- **A nickname the group gives you.** Tap anyone at the table to give them a nickname that only that group sees
  ("Chai Paglu", "Captain"). The person is told on Home ("Priya calls you “Chai Paglu” in Goa trip") with Keep it
  or Change. They can change it or remove it; removing it turns nicknames off for them in that group until they
  reopen it. Nicknames about money, paying late or looks are refused (client and server), because the brief
  forbids shaming. Nicknames show on the table, in group balances and on the who-was-in faces; pay sheets and UPI
  keep real names.
DB: `supabase/upgrade_v6_faces.sql` (columns + `set_nick` security-definer RPC). Before it runs the app falls back.
Test: `python3 tests/e2e_v6.py` (21 checks, incl. the not-upgraded fallback).

## v7 (28 Dec): the split description no longer names anyone
Checking the privacy guardrail against the code showed a gap: `expenses.how` is readable by the whole group, and
"Equal, except" saved text like "Equal, except Rohan only ₹100". The shares table itself was private.
Now it saves "Equal, with a few differences", and older rows show that to everyone except the payer.
`supabase/upgrade_v7_private_how.sql` cleans the text already stored.
