---
id: S4
title: Status line for the Tracker
points: 2
priority: 5
state: "state:ready"
persona: tracker
---

As a tracker
I want `python -m pair_timer status` to print the session counts
So that I can report progress without asking the pair

## Acceptance criteria

- [ ] With no session log, it prints `timeboxes: 0`, `switches: 0`, and `open: no`, and exits 0
- [ ] After a live start, it prints `open: yes` and `timeboxes: 1`
- [ ] A `--dry-run` start counts as a timebox and leaves `open: no`
- [ ] It does not modify the log

## Notes

Not in iteration 1. `open: yes` means the last start line is `live`. Do not sleep to decide this.
S5 introduces `--dry-run`. Until that story is done, only the live path needs to pass.
