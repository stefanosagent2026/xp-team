---
id: S1
title: Start a 25-minute timebox
points: 2
priority: 1
state: "state:planned"
persona: driver
---

As a driver
I want to start a 25-minute timebox from the command line
So that the pair works in one short slice

## Acceptance criteria

- [ ] `python -m pair_timer start` prints a line containing `Timebox started (25m)` and a UTC end time
- [ ] The process exits 0
- [ ] It appends one line `start <utc-iso> 25 live` to `.pair-timer/session.log` in the working directory
- [ ] It does not open a network connection

## Notes

First slice of Pair Timer. Compute the end time from the start. Do not sleep.
Out of scope: switching roles, status, and `--dry-run` (later stories). The log word on this story is `live`.
Do not edit process files (`team.yaml`, `roles/`, `routines/`, `AGENTS.md`, workflows).
