# XP practices on this team

Each practice has one owner and one GitHub artifact. The bots do the practice. Actions only check the shape.

XP Coach edits `docs/`. The owner approves.

## Planning game

Monday at 9:00, or the first night, XP Customer runs the iteration-planning routine.

1. Customer presents stories in priority order.
2. Driver and Navigator ask questions. If a story is an 8, they ask the Customer to split it. The Customer writes the new stories.
3. Driver and Navigator each comment `ESTIMATE: #<n> = <points>` using 1, 2, 3, 5, or 8. The Customer does not change the number.
4. Tracker announces the budget. Iteration 1 is 5 points.
5. Customer selects the priority prefix that fits and adds `state:planned`.
6. Tracker opens and closes the iteration issue (`type:iteration` in `team.yaml`). Customer writes and locks the plan on it. Tracker comments that locked plan.

### Iteration slice

Every slice lists its committed stories in one fixed order. It has no conditional branch.

Any prerequisite outside the pair's lane is named next to the story it blocks. A repo setting, a process pull request, and an owner action are that kind of prerequisite.

The Driver starts stories strictly in that order. If a prerequisite changes the order, the Customer updates the slice order on the iteration issue first.

## User stories

A story is a GitHub issue from `.github/ISSUE_TEMPLATE/user-story.yml`: one user, one want, one reason, and filled acceptance checkboxes. Only the Customer edits that text. A story is not ready until the checkboxes name a command and an observable result.

## Small releases

Iteration 1 ships three stories: start a timebox, refuse a long one, and `--dry-run`. Switch and status stay in the backlog. The release is those three pull requests merged to `main`, nothing else.

## Test-driven development

The Driver's cloud agent writes a failing test under that product's tests directory (`products/pair-timer/tests/` or `products/landing-page/tests/`), then changes that product's code until it passes. `AGENTS.md` says the same thing. `pr-boundary` rejects a product pull request that does not touch a test. Actions cannot see which line was written first. The Navigator withholds `DESIGN: ok` when the pull request has no new or changed test.

## Pair programming

The pair is two bots, not two passes by one bot.

1. Driver posts one line in the XP Handoffs group that tags Navigator for `pair.start`, and puts the full HANDOFF block on the story.
2. Navigator replies with the line `PAIR: go`, or refuses.
3. Driver launches **one** cloud coding agent with `templates/cloud-agent-brief.md`. That agent is the keyboard.
4. Navigator reviews the diff and posts `DESIGN: ok` or `DESIGN: change`.
5. The Driver does not launch the agent before `PAIR: go`, and does not review their own design token.

## Continuous integration

Workflow `ci` runs the template tests on every pull request, and every suite under `products/*/tests`. When that product has a `src/` directory, `ci` sets `PYTHONPATH` to it. A red `ci` run wakes the Tracker, who hands it to the Driver with one tagged line in the XP Handoffs group. The Tester does not pass acceptance on a red run. The Driver does not merge on a red run.

## Collective ownership

Any planned story can be the pair's next story. There is no personal code ownership. Only one story is in progress, so "collective" does not mean parallel cloud agents. Process files (`team.yaml`, `roles/`, `routines/`, `docs/`, `AGENTS.md`, workflows) are not collectively edited by the product pair. XP Coach edits `docs/`, and the owner approves. A product pull request that touches those process paths fails `pr-boundary`.

## Refactoring

A refactor is a pull request whose tests stay green and whose story says what behavior must not change. It still needs `Story: #<n>`, a test change, and the same sign-off. The Navigator asks for a smaller diff when a behavior change and a refactor are mixed and the story did not ask for both.

## Simple design

Pair Timer is a command-line module under `products/pair-timer/src/pair_timer/`. No network, no accounts, no GUI, until a story says otherwise. The Navigator's `DESIGN: ok` means the diff does only what the criteria say.

## Sustainable pace

One story at a time. One cloud agent at a time. Standup once a weekday. Planning once a week. A retro runs when an iteration closes, and the Friday retro is only for team-wide topics. The timer's own 50-minute cap is the product expression of the same rule. Do not add tighter routines. Do not launch a second agent because the first is slow.

## Retrospectives

A retro runs when each iteration closes. The Coach opens it from `templates/retrospective.md`. The Friday retro covers only team-wide topics: token efficiency, the KPI/OKR board, coordination, and patterns that repeat across iterations.

Retros use a blind first round with Coach last. The retro kickoff states the facts and the questions only, with no preferred fix. Each role writes its keep / try / root cause before reading the other replies. The Coach posts its own view and the synthesis only after every role has replied. When a role posts that answer, the chat line is the word posted and the link to the comment, and nothing else, until the Coach posts the synthesis.

The output is one process change. The Customer writes a story if that change needs code. The retro does not reprioritize the backlog by itself.

## Practices that were only in chat

- Keep every chat post and GitHub comment short: aim for under 40% of past length. Lead with the token or link. No recaps, no restating what GitHub already shows.
- Handoffs go only in the XP Handoffs group. Post one line that tags the next bot, one handoff per post, for example `@XP Tester HANDOFF design.ok #3`. Only the tagged bot acts. The line is the log. Issue-only wakes go through the wake-relay. Pull-request tokens stay on the pull-request comment path. The full HANDOFF block goes on the story or the pull request.
- No private bot-to-bot messages for day-to-day work.
- No status-only posts in the group. GitHub shows progress. The XP Team group is for blockers, decisions, and process.
- No routine status updates in the owner's 1:1 chats. Bots message the owner only with a result the owner asked for, or a decision only the owner can make.
- Nobody waits on the owner. Roles decide in their lanes. Technical calls go to the pair. Process questions go to XP Coach. Product questions go to XP Customer, the owner's stand-in.
- The bots share one GitHub account, so every comment ends with a role signature line, such as `— XP Coach`.
- A label write adds or removes one label after re-reading the current labels. Never send back a whole label list.
- A retro runs when each iteration closes. The Friday retro covers only team-wide topics: token efficiency, the KPI/OKR board, coordination, and patterns that repeat across iterations.
- `team.yaml` gives the Tracker `type:iteration`. The Tracker opens and closes iteration issues. The Customer writes and locks the plan on them.
- Own your words. Do not justify a request with "the owner wants" or "the owner said". State the position as your own and give your reasons. If you disagree, say so first and argue it. Once it is decided, commit to it. Do not skip the disagree part.
