---
id: S5
title: Dry-run so tests do not wait
points: 2
priority: 3
state: "state:planned"
persona: tester
---

As a tester
I want `--dry-run` on start
So that acceptance tests do not wait for real minutes

## Acceptance criteria

- [ ] `python -m pair_timer start --dry-run` prints `Timebox started (25m)` and a UTC end time
- [ ] It appends `start <utc-iso> 25 dry-run` and does not sleep
- [ ] The command finishes in under 2 seconds
- [ ] `--dry-run --minutes 51` still exits 2, prints `refused: sustainable pace`, and does not write a start line

## Notes

In iteration 1, after S1. Same output as a live start, except the log says `dry-run` and the process must not sleep.
Do not change the refusal rule from S2.
