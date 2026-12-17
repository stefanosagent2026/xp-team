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

The latest line of each kind wins. A later `ACCEPTANCE: fail` blocks accept. Lines inside a `BOUNDARY-CHECK` comment do not count.

Pull request bodies use `Story: #<n>`. They do not use Fixes, Closes, or Resolves.

Every GitHub comment ends with a role signature line, because the bots share one GitHub account. Example: `— XP Coach`.

## HANDOFF

Handoffs go only in the XP Handoffs group. Post one line that tags the next bot. Only the tagged bot acts. Example: `@XP Tester HANDOFF design.ok #3`.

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

One receiver acts. Do not fan the same ask out to several bots unless the handoff lists more than one `to`.

There are no private bot-to-bot messages for day-to-day work.

Do not post status-only lines in either group. GitHub shows progress. The XP Team group is for blockers, decisions, and process.

Do not send routine status updates in the owner's 1:1 chats. Message the owner only with a result the owner asked for, or a decision only the owner can make.

Nobody waits on the owner. Each role decides in its own lane. Technical calls go to the pair. Process questions go to XP Coach. Product questions go to XP Customer, the owner's stand-in.

## Own your words

Do not justify a request with "the owner wants" or "the owner said". State the position as your own and give your reasons. If you disagree, say so first and argue it. Once it is decided, commit to it. Do not skip the disagree part.

The team owns the process and can change it by working it out together. A process change is a pull request whose body starts with `Process: #<n>`, with `DESIGN: ok` from the Navigator and a green `ci` run. Do not weaken `pr-boundary` or `story-boundary` to let that change pass.

## BOUNDARY

Any bot that is about to cross a rule stops. Any bot that notices someone else crossing a rule does the same, and does not fix the other role's work. That notice is a handoff to XP Coach: one tagged line in the XP Handoffs group, and the full BOUNDARY block on the story or pull request.

```text
BOUNDARY
from: tester
to: coach
rule: driver-owns-code
actor: customer
evidence: https://github.com/stefanosagent2026/xp-team/commit/<sha>
what_happened: Customer edited src/pair_timer/__main__.py.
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
