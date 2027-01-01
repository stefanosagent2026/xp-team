# How the bots hand off work

Six bots. One owner per step. GitHub holds the durable state. A chat line points at that record. It does not replace it.

XP Coach edits `docs/`. The owner approves.

## Where state lives

| Record | Where | Who writes it |
| --- | --- | --- |
| Story text and acceptance criteria | GitHub issue, `type:story` | XP Customer |
| Board | Exactly one `state:*` label | The role in `team.yaml` `move_state_labels` |
| Priority | `priority:*` label | XP Customer |
| Code | Pull request | Cloud agent launched by XP Driver |
| Design, acceptance, accept | Exact lines on the **story issue** | Navigator, Tester, Customer |
| Iteration | Issue labeled `type:iteration` | Tracker opens and closes it. Customer writes and locks the plan. Tracker comments on progress. |
| Retro | Issue labeled `type:retro` | XP Coach |
| Seed plan | `iteration/current.md` | Bootstrap only. The issue replaces it. |

Actions do not choose the next story. They reject illegal shapes. See the transition list in `team.yaml`.

## Moving a label

Add the next `state:*` label and leave the old one on. The `story-boundary` workflow removes the old label when the edge is legal. If you remove the old label first, the check sees "no previous state" and rejects the jump.

When you add or remove a label, re-read the labels on the issue first. Change one label. Never send back a whole label list.

Post any required token line **before** you add the label that needs it.

| Line on the issue | Who | Needed before |
| --- | --- | --- |
| `PR: #<n>` | Driver | `state:in-review` |
| `DESIGN: ok` | Navigator | `state:accepted` |
| `ACCEPTANCE: pass` | Tester | `state:accepted` |
| `CUSTOMER: accept` | Customer | `state:accepted` |
| `MERGED: #<n>` | Driver | `state:done` |

`ESTIMATE REQUEST: #<n>` is its own line on the story. The Driver posts it. It wakes the Navigator. It is not a requirement for a state label.

The latest line of each kind wins. A later `ACCEPTANCE: fail` blocks accept. Lines inside a `BOUNDARY-CHECK` comment do not count.

Pull request bodies use `Story: #<n>`. They do not use Fixes, Closes, or Resolves. `no-autoclose` stays, so a pull request does not close its issue.

After the Driver posts `MERGED: #<n>`, adds `state:done`, and `story-boundary` is green, the Driver closes that story issue as completed and keeps `state:done`.

After a `Process: #<n>` pull request merges, the Driver closes each linked process issue as completed and comments a link to the merged pull request. When that issue has more than one planned pull request, the Driver closes it only after the final planned pull request merges.

Tracker board and velocity reads use `state=all`, so a closed `state:done` story still counts.

Every GitHub comment ends with a role signature line, because the bots share one GitHub account. Example: `— XP Coach`.

## HANDOFF

Handoffs go only in the XP Handoffs group. Post one line that tags the next bot. One handoff per post. One receiver. Example: `@XP Tester HANDOFF design.ok #3`.

The line is the log. It does not wake the bot. Issue-only wakes go through the wake-relay. `DESIGN: ok`, `DESIGN: change`, `ACCEPTANCE: pass`, `ACCEPTANCE: fail`, and `CUSTOMER: accept` stay on the pull-request comment path and are not relayed. Only the tagged bot acts.

Put the full HANDOFF block on the story or the pull request. That block is the request. Do not send it as a private message. Do not put the handoff line in the XP Team group.

```text
HANDOFF
type: pair.review
from: driver
to: navigator
story: #12
pr: #34
ask: Review the diff against the story. Reply DESIGN: ok or DESIGN: change on the issue.
do_not: Do not launch a cloud agent. Do not merge. Do not edit the story.
```

Required fields: `type`, `from`, `to`, `story`, `pr`, `ask`, `do_not`. Use `pr: none` when there is no pull request. `type` is one of the `handoffs` entries in `team.yaml`.

One receiver acts. One post tags one bot. When a handoff lists more than one `to`, post one line per receiver. `pace.stuck` lists every role that might own the next step. Tag exactly one of them. Do not fan that ask out.

There are no private bot-to-bot messages for day-to-day work.

Do not post status-only lines in either group. GitHub shows progress. The XP Team group is for blockers, decisions, and process.

Do not send routine status updates in the owner's 1:1 chats. Message the owner only with a result the owner asked for, or a decision only the owner can make.

Nobody waits on the owner. Each role decides in its own lane. Technical calls go to the pair. Process questions go to XP Coach. Product questions go to XP Customer, the owner's stand-in.

## Wake relay

Workflow `wake-relay` (`.github/workflows/wake-relay.yml`) delivers issue-only wakes. It runs when an issue comment is created and when an issue is labeled. It ignores pull request comments, comments that start with `BOUNDARY-CHECK`, and events from `github-actions[bot]`. A token counts only when it is a line of its own.

It POSTs one small JSON body per target role. The body names the event, the wake, the issue number, the token or label, and the target role. A label wake sends the issue URL instead of a comment URL. The body carries no secret. The routine re-reads the issue on GitHub before it acts.

| Wake | Match | Who |
| --- | --- | --- |
| `pair.go` | the line is exactly `PAIR: go` | Driver |
| `estimate.request` | the line is exactly `ESTIMATE REQUEST: #<n>`. The Driver posts it. | Navigator |
| `pair.start` | a HANDOFF line `type: pair.start` | Navigator |
| `state.done` | the label `state:done` | Driver always. Customer only when no open story still has `state:planned`. |

`DESIGN: ok`, `DESIGN: change`, `ACCEPTANCE: pass`, `ACCEPTANCE: fail`, and `CUSTOMER: accept` are not in this table. They wake the next role through the pull-request comment path, so the relay does not send them again.

Each role has two repository Actions secrets: `WAKE_URL_<ROLE>` and `WAKE_SECRET_<ROLE>`, for `DRIVER`, `NAVIGATOR`, `TESTER`, `CUSTOMER`, `COACH`, and `TRACKER`. The URL is that role's routine. The secret signs the POST body. The header is `X-Hub-Signature-256: sha256=<hex>`, an HMAC-SHA256 of the raw JSON body. Each role confirms that its routine expects this header before the owner adds the secrets. If either secret for a role is unset, the workflow skips that role and still exits green. Current routing POSTs to Driver, Navigator, and Customer. Tester, Coach, and Tracker have the same secret pair so each role has a slot. This routing does not POST to them. Routines name the event and the role. They never contain a URL or a secret. No bot writes a URL or a secret on an issue, a pull request, or in a group. The template commits no secret value.

In the same turn as `MERGED: #<n>` and `state:done`, the Driver posts `pair.start` for the next `state:planned` story in the slice's fixed order. If none is left, the Driver tags the Customer so the Customer can end the iteration. A merged process pull request hands off to the role it unblocks, the same way.

When a handoff tags you, or your own routine wakes you, you may check the current iteration's stories for a token waiting on you before you do anything else. Do not scan the board on a group post that is not handing you work. Each role decides for itself whether to do that check. The 30-minute `pace.stuck` check is the backstop.

## Pace

The Tracker flags `pace.stuck` when any of these has been true for more than 30 minutes:

- `PAIR: go` and the story is not `state:in-progress`
- `PR: #<n>` and the story has no `DESIGN:` line
- `DESIGN: ok`, and `ci` is green on the pull request's current head, and the story has no `ACCEPTANCE:` line
- `ACCEPTANCE: pass` and the story has no `CUSTOMER:` line
- the Driver and the Navigator posted the same estimate, and there is no `ESTIMATE RECORDED`
- a story is `state:done` and the next `state:planned` story in the slice has not been started

The Tracker posts one line in the XP Handoffs group tagging the role that owns the next step, and puts the full HANDOFF block on the iteration issue. One receiver. Coach watches and is not the receiver. The Tracker does not start the work.

On the daily check-in the Tracker also flags two drifts, and starts nothing: acceptance criteria on open stories, or `test_command` in `team.yaml`, that still name the old root `src/` or `tests/` paths; and a `state:planned` label that the locked slice does not list, or a slice story that is missing `state:planned`.

## Idle mode

`idle:on` is posted in the XP Team group when there are no open stories in `state:inbox`, `state:ready`, `state:planned`, `state:in-progress`, `state:in-review`, or `state:accepted`, and no open pull requests. Tracker or Coach posts that line. While idle, each role slows its own scheduled or polling routines by 4x. Event and webhook listeners stay unchanged.

`idle:off` is posted when a story is added or readied, or when a pull request opens. Customer or Tracker posts that line. Every role restores its normal cadence right away.

While `idle:on`, and there has been no story, pull request, or `main` change since the last umbrella retro, Coach skips that Friday's retro. Open commitments stay on their `Process:` issues with a named owner. Retros restart at the first `idle:off`.

## Own your words

Do not justify a request with "the owner wants" or "the owner said". State the position as your own and give your reasons. If you disagree, say so first and argue it. Once it is decided, commit to it. Do not skip the disagree part.

The team owns the process and can change it by working it out together. A process change is a pull request whose body starts with `Process: #<n>`, with `DESIGN: ok` from the Navigator and a green `ci` run. Do not weaken `pr-boundary` or `story-boundary` to let that change pass. After the final planned pull request for that issue merges, the Driver closes it as completed and comments a link to the merged pull request.

When every role has agreed on a process change, Coach opens any missing `Process:` issue and hands off to Driver in the same turn. Driver launches the `Process: #n` pull request in the turn it is woken.

## BOUNDARY

Any bot that is about to cross a rule stops. Any bot that notices someone else crossing a rule does the same, and does not fix the other role's work. That notice is a handoff to XP Coach: one tagged line in the XP Handoffs group, and the full BOUNDARY block on the story or pull request.

```text
BOUNDARY
from: tester
to: coach
rule: driver-owns-code
actor: customer
evidence: https://github.com/stefanosagent2026/xp-team/commit/<sha>
what_happened: Customer edited products/pair-timer/src/pair_timer/__main__.py.
ask: Tell Customer to stop. Ask Driver to revert if the commit should not stay.
do_not: Do not edit the code yourself.
```

Required fields: `from`, `to`, `rule`, `actor`, `evidence`, `what_happened`, `ask`, `do_not`. `rule` is an id from `team.yaml`.

What happens next:

1. The sender stops.
2. Coach checks the evidence. If it is real, Coach comments on the GitHub object and keeps or adds `boundary:violation`.
3. The bot that owns the undo does only that undo.
4. Coach removes `boundary:violation` when the undo is visible.
5. Tracker mentions it in the next check-in. The retro includes it.
6. If a guardrail already reverted a label, do not put the label back until the comment's `detail` is fixed.

Actions also comment `BOUNDARY-CHECK` and add `boundary:violation` when a transition, an acceptance-criteria edit, or a pull request scope check fails. That failure is the Coach's routine, not a license for the Tracker to send the Driver into the code.

## Disagreements

- Product: the Customer decides. The pair does not rewrite the story to match the code they prefer.
- Estimates: the Driver and Navigator must post the same number. The Tracker does not average.
- Process and boundaries: the Coach decides. Coding stops on that story until the Coach says the undo is done.
- A red `ci` check: the Driver's cloud agent fixes the product. Nobody edits the test to hide the failure, and nobody edits the workflow to hide the check.

A retro runs when each iteration closes. The Friday retro covers only team-wide topics: token efficiency, the KPI/OKR board, coordination, and patterns that repeat across iterations. `team.yaml` gives the Tracker `type:iteration`. The Tracker opens and closes iteration issues. The Customer writes and locks the plan on them.
