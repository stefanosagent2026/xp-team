# Iteration 1 seed

This file is the seed plan. After bootstrap, the **iteration issue** is the live record. The Tracker comments there. Do not treat later edits to this file as the board.

Capacity: 5 points. Take the customer's priority prefix that fits. Do not skip a higher story to squeeze in a later one.

Dates: start the evening this team is bootstrapped. End when the three selected stories are done, or at the Friday retro, whichever comes first.

## Selected, in customer order

1. S1 — Start a 25-minute timebox (2 points)
2. S2 — Refuse a timebox over 50 minutes (1 point)
3. S5 — Dry-run so tests do not wait (2 points)

## Not this iteration

- S3 — Record a role switch (2 points). Useful, but the prefix already fills the budget.
- S4 — Status line for the Tracker (2 points). Depends on a log format S1 will set. Next iteration.

## Small release

After S1, S2, and S5, a pair can start a 25-minute box, get a refusal over 50 minutes, and a tester can run it with `--dry-run`.

## Risks

- S1 and S5 touch the same log line. Do them in order, one story at a time.
- Seed estimates are placeholders. The Driver and Navigator replace them if they disagree, and the Customer re-cuts the slice to 5 points.

## Out of scope

- No GUI, network, accounts, or notifications.
- No cloud agent that edits process files.
