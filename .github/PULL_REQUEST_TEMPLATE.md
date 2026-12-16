Story: #<issue number>

## What changed

## Tests

- [ ] A test was added or changed for this story
- [ ] The test failed before the production change, then passed
- [ ] `PYTHONPATH=src python -m unittest discover -s tests -v` is green

## Pair

- Driver: XP Driver
- Navigator: XP Navigator

## Sign-off

Tokens are exact comment lines on the **story issue**, not only on this pull request.

- [ ] `DESIGN: ok` from XP Navigator
- [ ] `ACCEPTANCE: pass` from XP Tester
- [ ] `CUSTOMER: accept` from XP Customer

Do not merge until those three lines are the latest of their kind, and `ci` and `pr-boundary` are green.
Do not write Fixes, Closes, or Resolves. Those words close the story early.
Do not edit `team.yaml`, `roles/`, `routines/`, `AGENTS.md`, or `.github/workflows/` in a product pull request.
