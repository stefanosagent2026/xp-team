# Cloud agent brief

The XP Driver fills this in and launches one cloud coding agent with it.
The agent opens a pull request. It does not merge. It does not edit the story.

```text
Repository: <owner/repo>
Base branch: main
Story: #<n> <title>
Issue URL: <url>

Acceptance criteria:
- <copy the filled checkboxes>

Implementation notes from the story:
- <copy the notes>

Constraints:
- Read AGENTS.md and follow it.
- Write a failing test under the product's tests directory first. Pair Timer tests live in products/pair-timer/tests/. Then change that product's src/ until it passes. Pair Timer code lives in products/pair-timer/src/.
- Run: PYTHONPATH=products/pair-timer/src python -m unittest discover -s products/pair-timer/tests -v
- Change only what this story needs.
- Do not edit team.yaml, roles/, routines/, AGENTS.md, docs/coordination.md, or .github/workflows/.
- Do not edit the story issue.
- Do not use Fixes, Closes, or Resolves.
- Pull request body starts with `Story: #<n>` and uses the repository pull request template.
- Open the pull request. Do not merge. Stop after the pull request URL exists.

Done when:
- The new test failed before the fix and passes after it.
- The pull request URL is the only result I need back.
```
