# Evenly beta

Split shared costs with friends, settle by UPI, and nobody has to chase. A capstone beta for a few real friend groups.

- `index.html`: the whole app (vanilla JS, no build step). It loads `config.js` and supabase-js from jsDelivr.
- `config.js`: your Supabase project URL and anon key. The anon key is meant to be public; `supabase/schema.sql` decides what each person can read.
- `supabase/schema.sql`: tables, row-level security and functions. Paste it into the Supabase SQL Editor and run it.
- `supabase/scoreboard.sql`: the three capstone numbers (users onboarded, repeat transaction groups, 7-day settlement rate).
- `supabase/functions/ai/index.ts`: the AI helper (Groq, Qwen vision model) that reads bill photos and turns "2400 dinner, Rohan only 300" into a draft.
- `tests/mock-api.js`: an in-memory stand-in for Supabase, used by the browser tests.

## Set up (about 15 minutes)

1. **Supabase project.** Create one at supabase.com (free). Open SQL Editor, paste `supabase/schema.sql`, and run it.
2. **Anonymous sign-ins.** In Authentication, open Sign In / Providers and turn on "Allow anonymous sign-ins". Friends then join from a link with no sign-up. They can add an email later in the You tab to keep their account.
3. **Config.** Project Settings, then API: copy the Project URL and the anon public key into `config.js`.
4. **AI helper (optional, off by default; set `ai: true` in config.js after deploying).** Edge Functions, then Deploy a new function, then Via Editor. Name it `ai` and paste `supabase/functions/ai/index.ts`. Add the secret `GROQ_API_KEY` (from console.groq.com). If the function's URL name isn't `ai`, put it in `aiFunction` in config.js. In Edge Functions, then Secrets, add `ANTHROPIC_API_KEY`. Without it, the app falls back to an offline guess for typed expenses and to typing bill items by hand.
4a. **v2 features (edit, categories, bill photos, repeating costs).** In the SQL editor, run `supabase/upgrade_v2.sql` once. It adds the columns, the `save_expense` function, the `recurring` table, a private `receipts` storage bucket and the feedback table. Until it runs, the app works and simply hides these features.
4b. **v6 faces and nicknames.** Run `supabase/upgrade_v6_faces.sql` once. It adds `face`, `nick`, `nick_by`, `nick_at` to `members` and the `set_nick` function. Until it runs, your usual order shows only on your own phone and group nicknames stay switched off.
4b. **Tester feedback.** In the SQL editor, run `supabase/feedback.sql`. The app's Feedback button then saves a rating, a note and the screen the tester was on. Testers can only add notes; read them in Table Editor, then `feedback`.
5. **Host.** Push to GitHub and turn on Pages (Settings, then Pages, then "Deploy from a branch", `main`, `/ (root)`). The link is `https://<user>.github.io/evenly/`.
6. **Your own test groups.** Mark them so they don't count on the scoreboard: `update groups set is_test = true where name = '...';`

## How privacy works

- Every person in a group is a row in `members`. Friends added by name are unclaimed until they open the invite link and tap their name.
- A share is readable only by the person who owes it and by the payer (`shares` policy).
- Payments are readable only by the two people involved. Only the payer can confirm one, through `answer_settlement`, so nobody can mark their own debt settled.
- The server sets payment timestamps (`stamp_settlement` trigger), so the 7-day settlement rate can't be backdated.
- Evenly never holds or moves money. "Pay" opens the friend's UPI app with the amount filled in.

## Scoreboard

Run `supabase/scoreboard.sql` in the SQL Editor. It reports:
- **Users onboarded:** people who joined through an invite or created a group, and who are part of at least one logged expense (as payer or sharer).
- **Repeat transaction groups:** groups with expenses logged on at least 2 different days (India time).
- **Settlement rate:** rupees owed per pair that were paid and confirmed by the payer within 7 days of the first amount, over rupees owed. "Closed windows" counts only amounts at least 7 days old.
It leaves out test groups and deleted expenses.
