# Example acceptance comment for S1

The Tester posts this shape after CI is green and the issue has `DESIGN: ok`.
Replace the evidence with the output from the pull request. This file is an example, not a result.

```text
## Acceptance

Story: #S1
Pull request: #<pr>
CI: green

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | prints Timebox started (25m) and a UTC end time | pass | `python -m pair_timer start` |
| 2 | exits 0 | pass | exit code 0 |
| 3 | appends `start <utc-iso> 25 live` | pass | `.pair-timer/session.log` |
| 4 | no network | pass | no socket opened in the test |

ACCEPTANCE: pass
```

Copy the last line, alone, onto the story issue.
