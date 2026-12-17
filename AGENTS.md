# Instructions for a cloud coding agent

You were launched by the XP Driver for one story. You are not the Customer, Coach, Tracker, Navigator, or Tester.

- Read the story linked from the prompt. Implement that story only.
- Write a failing test under `products/pair-timer/tests/` before you change `products/pair-timer/src/`. Then make it pass.
- Run `PYTHONPATH=products/pair-timer/src python -m unittest discover -s products/pair-timer/tests -v`.
- Open a pull request. The body starts with `Story: #<n>` and follows `.github/PULL_REQUEST_TEMPLATE.md`.
- Do not write `Fixes`, `Closes`, or `Resolves` next to an issue number. That would close the story before acceptance.
- Do not merge.
- Do not edit issues, labels, `team.yaml`, `roles/`, `routines/`, `AGENTS.md`, or `.github/workflows/`.
- Do not widen the story. If a criterion is unclear, stop and say what is unclear in the pull request.
- Keep the design small. No new service, network call, or account.

Product layout for Pair Timer:

```text
products/pair-timer/src/pair_timer/__init__.py
products/pair-timer/src/pair_timer/__main__.py
products/pair-timer/tests/test_*.py
```

Session notes, when a story asks for them, live in `.pair-timer/session.log` in the working directory. Do not commit that log.
