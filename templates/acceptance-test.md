# Acceptance test

The Tester posts this on the pull request and copies the final token line onto the story issue.
The Tester does not change production code or the criteria to make this pass.

```text
## Acceptance

Story: #<issue>
Pull request: #<pr>
CI: green | red (<run url>)

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 |  | pass or fail | command and the output you observed |

Missing DESIGN: ok, or a red ci run, means stop. Do not post a token yet.

ACCEPTANCE: pass
```

Use `ACCEPTANCE: fail` on its own line when any row fails. That line must be the last acceptance line on the issue. A later `ACCEPTANCE: pass` replaces it.
