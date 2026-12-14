# Build log

| Date | What | Tool | What broke / workaround |
|---|---|---|---|
| 2026-12-06 | Clickable prototype v0.1: private pairwise balances, UPI pay link, payer confirms, Evenly reminders | Claude (artifact) | Demo data only; localStorage |
| 2026-12-07 | v0.2-0.3: WhatsApp silent log, UPI "Split it?" prompt, trip pool (simulated) | Claude | Trip pool parked for v2: the brief says Evenly must not move money |
| 2026-12-08 | v0.4 receipt look; uneven-split concepts A-D; v picked "Equal, except" plus bill photo into claim-your-portion pictures | Claude | Splitwise case study showed uneven splits are buried under "More options" |
| 2026-12-09 | v0.5 split engine: whole-rupee rounding, Equal except, items with pizza/bowl/glasses/bites, Numbers | Claude | Percent prefill summed to 100.1% after rounding; fixed by putting the remainder on the largest share |
| 2026-12-09 | Beta: Supabase schema with row-level security, invite-link join, payer-confirmed settling, scoreboard SQL; AI edge function | Claude, Postgres 16 locally | Couldn't run Supabase locally, so the rules were tested on plain Postgres with a stub auth schema and the UI against an in-memory mock with the same rules |
| 2026-12-09 | Found while testing: typing an amount and then tapping the description lost focus, because the form re-rendered on change | Playwright | Re-render after the focus moves, and put the cursor back |
