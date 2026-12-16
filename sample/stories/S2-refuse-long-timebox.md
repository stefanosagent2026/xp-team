---
id: S2
title: Refuse a timebox over 50 minutes
points: 1
priority: 2
state: "state:planned"
persona: customer
---

As a customer
I want the timer to refuse anything over 50 minutes
So that the team keeps a sustainable pace

## Acceptance criteria

- [ ] `python -m pair_timer start --minutes 51` exits 2 and prints `refused: sustainable pace`
- [ ] That command does not create or append to `.pair-timer/session.log`
- [ ] `--minutes 25` and `--minutes 50` still start a timebox and exit 0
- [ ] The default, with no `--minutes`, stays 25

## Notes

Depends on S1. Do not add a GUI or a config file.
50 is allowed. 51 is not.
