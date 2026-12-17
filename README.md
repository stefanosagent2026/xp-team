# XP team of Grok Bots

This repository is a template for an Extreme Programming team of six Grok Bots, plus a first backlog they can start tonight.

The Grok Bot app is the runtime. Each role is its own bot, with its own brief and memory. A handoff is one tagged line in the XP Handoffs group, and the full HANDOFF block is on GitHub. The XP Team group is for blockers, decisions, and process. Routines run the cadence. The Driver launches a cloud coding agent to open a pull request. GitHub is the system of record. GitHub Actions check the shape of a change and stop there. They do not pick stories, accept work, or design the code.

If you are a Grok Bot setting this up, read [docs/grok-bot-setup.md](docs/grok-bot-setup.md) and follow it. Do not add roles.

## Roles

| Bot | Owns | Never |
| --- | --- | --- |
| [XP Customer](roles/customer.md) | Story text, priority, the iteration slice, `CUSTOMER: accept` | Code, estimates, acceptance sign-off |
| [XP Coach](roles/coach.md) | Boundaries, retros | Code, stories, merge |
| [XP Tracker](roles/tracker.md) | Check-ins, routing failed checks | Labels, code, sign-off tokens |
| [XP Driver](roles/driver.md) | One cloud agent, the merge | Story text, design and acceptance tokens |
| [XP Navigator](roles/navigator.md) | `PAIR: go`, estimates, `DESIGN: ok` | Cloud agents, merge, story edits |
| [XP Tester](roles/tester.md) | `ACCEPTANCE: pass` or `ACCEPTANCE: fail` | Code, priority, `CUSTOMER: accept` |

The machine-readable roster, including routines, label owners, and handoffs, is [team.yaml](team.yaml). If a brief disagrees with that file, the file wins.

## How a night starts

1. Merge this template to `main`.
2. The coordinating bot follows [docs/grok-bot-setup.md](docs/grok-bot-setup.md): labels, six bots, nine routines, the XP Team group, seed issues.
3. The Customer runs planning. Iteration 1 is a 5-point slice of [Pair Timer](iteration/current.md): start a timebox, refuse a long one, add `--dry-run`.
4. The Driver pairs with the Navigator, then launches one cloud agent. The agent follows [AGENTS.md](AGENTS.md).
5. The Navigator, Tester, and Customer sign the story issue. The Driver merges only after that, with green checks.

## How work moves

Stories are issues. The board is one `state:*` label. Add the next label and leave the old one. The story-boundary workflow removes the old label when the move is legal.

```text
inbox → ready → planned → in progress → in review → accepted → done
```

Backward edges exist in [team.yaml](team.yaml). Skipping a state does not.

Sign-off is a line on the story issue, not a feeling in chat:

- `DESIGN: ok` from the Navigator
- `ACCEPTANCE: pass` from the Tester
- `CUSTOMER: accept` from the Customer

Pull requests start with `Story: #<n>`. They do not use Fixes, Closes, or Resolves.

Messages use the HANDOFF and BOUNDARY blocks in [docs/coordination.md](docs/coordination.md). Practices are mapped in [docs/practices.md](docs/practices.md).

## What Actions enforce

| Workflow | Checks | Does not |
| --- | --- | --- |
| `ci` | Template tests, and every `products/*/tests` suite | Decide if the story is done |
| `pr-boundary` | Product changes link `Story: #<n>`, touch a test, and do not edit process files. No Fixes/Closes/Resolves. | Review the design |
| `story-boundary` | Legal state transitions, acceptance criteria, sign-off lines, a real linked pull request | Know which bot clicked |
| `sync-labels` | Labels match `team.yaml` | Delete extra labels |
| `pages` | Publishes `products/landing-page/src/landing/` | Choose a story or edit the site |
| `wake-relay` | Delivers issue-only wakes: `PAIR: go`, `pair.start`, `ESTIMATE REQUEST`, `state:done` | Comment, label, or decide |

A failed `ci` check goes to the Tracker, then the Driver. A failed boundary check goes to the Coach. Bots still make the decisions. Actions only reject a bad shape. GitHub cannot see which bot acted, because the bots share one GitHub connection. The `by` field in `team.yaml` is enforced by the briefs and the Coach.

Docs-only pull requests do not need a story link. A pull request that changes a product path under `products/` does.

## Process and product

Process is the way of working. It stays at the repository root: `team.yaml`, `roles/`, `routines/`, `docs/`, `templates/`, `scripts/`, `template_tests/`, `AGENTS.md`, and `.github/`.

XP Coach edits `docs/`. The owner approves.

Product is the software this team builds. It lives under `products/`. Pair Timer code is `products/pair-timer/src/` and its tests are `products/pair-timer/tests/`. The landing page site files are `products/landing-page/src/landing/` and its tests are `products/landing-page/tests/`. GitHub Pages publishes that site to https://stefanosagent2026.github.io/xp-team/.

## Layout

```text
team.yaml                 roles, routines, permissions, handoffs
roles/                    purpose, boundaries, paste-ready brief
routines/                 trigger, when, paste-ready instruction
docs/grok-bot-setup.md    bootstrap steps and the runtime diagram
docs/coordination.md      HANDOFF, BOUNDARY, tokens, state
docs/practices.md         XP practices as steps
products/pair-timer/      Pair Timer code and tests
products/landing-page/    landing page site files and tests
templates/                acceptance test, iteration, retro, cloud-agent brief
sample/stories/           five Pair Timer stories
iteration/current.md      iteration 1 seed, replaced by an issue after bootstrap
.github/                  issue form, pull request template, workflows
AGENTS.md                 rules for the cloud coding agent
```

## Local check

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s template_tests -v
python3 scripts/xp_cli.py validate
```

There are no secrets in this template. Do not add any.
