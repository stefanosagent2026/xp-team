---
id: S3
title: Record a role switch
points: 2
priority: 4
state: "state:ready"
persona: navigator
---

As a navigator
I want a command that records a role switch
So that we remember who is driving

## Acceptance criteria

- [ ] `python -m pair_timer switch` prints `switch: navigator -> driver` on the first run and `switch: driver -> navigator` on the next
- [ ] Each run appends `switch <utc-iso> <from> <to>` to `.pair-timer/session.log`
- [ ] Two runs append two lines and do not rewrite earlier start lines
- [ ] The command does not change any file outside `.pair-timer/`

## Notes

Not in iteration 1. The log format from S1 stays. Start the switch state at navigator when the log has no switch line yet.
