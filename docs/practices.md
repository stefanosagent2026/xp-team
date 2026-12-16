# XP practices on this team

Each practice has one owner and one GitHub artifact. The bots do the practice. Actions only check the shape.

## Planning game

Monday at 9:00, or the first night, XP Customer runs the iteration-planning routine.

1. Customer presents stories in priority order.
2. Driver and Navigator ask questions. If a story is an 8, they ask the Customer to split it. The Customer writes the new stories.
3. Driver and Navigator each comment `ESTIMATE: #<n> = <points>` using 1, 2, 3, 5, or 8. The Customer does not change the number.
4. Tracker announces the budget. Iteration 1 is 5 points.
5. Customer selects the priority prefix that fits and adds `state:planned`.
6. Tracker comments the locked plan on the iteration issue.

## User stories

A story is a GitHub issue from `.github/ISSUE_TEMPLATE/user-story.yml`: one user, one want, one reason, and filled acceptance checkboxes. Only the Customer edits that text. A story is not ready until the checkboxes name a command and an observable result.

## Small releases

Iteration 1 ships three stories: start a timebox, refuse a long one, and `--dry-run`. Switch and status stay in the backlog. The release is those three pull requests merged to `main`, nothing else.

## Test-driven development

The Driver's cloud agent writes a failing test under `tests/`, then changes `src/` until it passes. `AGENTS.md` says the same thing. `pr-boundary` rejects a product pull request that does not touch a test. Actions cannot see which line was written first. The Navigator withholds `DESIGN: ok` when the pull request has no new or changed test.

## Pair programming

The pair is two bots, not two passes by one bot.

1. Driver sends `pair.start` to Navigator.
2. Navigator replies with the line `PAIR: go`, or refuses.
3. Driver launches **one** cloud coding agent with `templates/cloud-agent-brief.md`. That agent is the keyboard.
4. Navigator reviews the diff and posts `DESIGN: ok` or `DESIGN: change`.
5. The Driver does not launch the agent before `PAIR: go`, and does not review their own design token.

## Continuous integration

Workflow `ci` runs the template tests on every pull request, and the product tests when `tests/` exists. A red `ci` run wakes the Tracker, who hands it to the Driver. The Tester does not pass acceptance on a red run. The Driver does not merge on a red run.

## Collective ownership

Any planned story can be the pair's next story. There is no personal code ownership. Only one story is in progress, so "collective" does not mean parallel cloud agents. Process files (`team.yaml`, `roles/`, `routines/`, `AGENTS.md`, workflows) are not collectively edited by the product pair. A product pull request that touches them fails `pr-boundary`.

## Refactoring

A refactor is a pull request whose tests stay green and whose story says what behavior must not change. It still needs `Story: #<n>`, a test change, and the same sign-off. The Navigator asks for a smaller diff when a behavior change and a refactor are mixed and the story did not ask for both.

## Simple design

Pair Timer is a command-line module under `src/pair_timer/`. No network, no accounts, no GUI, until a story says otherwise. The Navigator's `DESIGN: ok` means the diff does only what the criteria say.

## Sustainable pace

One story at a time. One cloud agent at a time. Standup once a weekday. Planning once a week. Retro once a week. The timer's own 50-minute cap is the product expression of the same rule. Do not add tighter routines. Do not launch a second agent because the first is slow.

## Retrospectives

Friday at 16:00, the Coach opens one retro issue from `templates/retrospective.md`. The output is one process change. The Customer writes a story if that change needs code. The retro does not reprioritize the backlog by itself.
