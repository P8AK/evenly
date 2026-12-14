# Evenly beta: tester kit

## 1. Message to forward (WhatsApp)

Hey! I'm building **Evenly** for my product management course: a simple way to split costs with friends and settle by UPI, without anyone having to chase. Could you and your group try it for a week?

👉 https://p8ak.github.io/evenly/

- Nothing to install. Open it on your phone, type your name, a group name and your friends' names.
- Tap **Share on WhatsApp** to send your group its invite link. Friends open it and tap their own name.
- Log real shared costs this week (food, cabs, groceries, rent). Try an uneven one too, e.g. "Equal, except Rohan only had a coke".
- When someone pays you back, they tap "I've paid", and you confirm.
- Something confusing or broken? Tap **Feedback** at the top of any screen. Even one line helps.

Evenly never touches your money. Payments open your own UPI app, and what you owe is visible only to you and the person you owe.

## 2. Day-3 check-in (send to each group's starter)

1. What did you use Evenly for so far?
2. On a scale of 1 to 5, how easy was it to add an expense?
3. Did everyone in your group join? If not, what stopped them?
4. Was there a moment you were confused, or nearly gave up?
5. Would you keep using it next month instead of what you use now? Why or why not?

## 3. Reading feedback

- In-app notes: Supabase, Table Editor, then `feedback` (rating 1 = Confusing … 5 = Love it, the screen they were on, their note).
- Scoreboard numbers: run `supabase/scoreboard.sql`. Mark your own test groups `is_test = true` first.
