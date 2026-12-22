---
name: get-paid
description: "A real checkout, tested in a sandbox first. Adds Stripe payments to an app."
disable-model-invocation: true
---

Fill each [BRACKET] from the conversation or the arguments. Ask me for any that are still missing before you start.

Add payments to this app: [WHAT I SELL AND THE PRICE].
1. Use Stripe Checkout in a sandbox. Live mode is only switched on by me.
2. Tell me which keys I need and which file they go in. I put them in myself, you never see or print them.
3. Build: the buy button, the success page, the cancel page and the webhook that gives access only after Stripe confirms the payment. Check the webhook signature.
4. Test with Stripe's test cards: paid, declined, closed halfway, refunded. Show me the result of each.
5. End with a checklist for going live that I can follow alone.
