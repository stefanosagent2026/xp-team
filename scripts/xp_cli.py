#!/usr/bin/env python3
"""Commands for local checks and GitHub Actions guardrails."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import xpcheck  # noqa: E402


def _files(path: str) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]


def cmd_validate(_args: argparse.Namespace) -> int:
    errors = xpcheck.validate_repo()
    if errors:
        for error in errors:
            print(error)
        return 1
    print("ok")
    return 0


def cmd_check_pr(args: argparse.Namespace) -> int:
    config = xpcheck.load_config()
    if args.event:
        event = json.loads(Path(args.event).read_text(encoding="utf-8"))
        body = (event.get("pull_request") or {}).get("body") or ""
    else:
        body = Path(args.body_file).read_text(encoding="utf-8") if args.body_file else ""
    files = _files(args.files) if args.files else []
    errors = xpcheck.check_pr(body, files, config)
    numbers = xpcheck.linked_stories(body)
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    # Only the Actions path (an event payload) looks the issues up. A local
    # body-file check stays offline.
    if args.event and numbers and token and repo:
        client = xpcheck.GitHubClient(token, repo)
        issues = {}
        for number in numbers:
            data = client.get_issue(number)
            if data is None:
                issues[number] = None
            else:
                issues[number] = {
                    "labels": [item["name"] for item in data.get("labels") or []]
                }
        errors.extend(xpcheck.check_linked_issues(numbers, issues))
    if errors:
        for error in errors:
            print(error)
        return 1
    print("ok")
    return 0


def _load_event(path: str | None) -> dict:
    event_path = path or os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        raise SystemExit("GITHUB_EVENT_PATH is not set")
    return json.loads(Path(event_path).read_text(encoding="utf-8"))


def _client() -> xpcheck.GitHubClient:
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        raise SystemExit("GITHUB_TOKEN and GITHUB_REPOSITORY are required")
    return xpcheck.GitHubClient(token, repo)


def _context_from_issue(client: xpcheck.GitHubClient, issue: dict) -> xpcheck.IssueContext:
    number = issue["number"]
    comments = client.issue_comments(number)
    prs = {}
    for pr_number in xpcheck.mentioned_pulls(comments):
        prs[pr_number] = client.pull(pr_number)
    labels = [item["name"] for item in issue.get("labels") or []]
    return xpcheck.IssueContext(
        number=number,
        body=issue.get("body") or "",
        labels=labels,
        comments=comments,
        prs=prs,
    )


def _finish(client: xpcheck.GitHubClient, number: int, decision: xpcheck.Decision, comments, labels) -> int:
    if decision.ok:
        xpcheck.apply_decision(client, number, decision)
        print(decision.detail)
        return 0
    if xpcheck.already_flagged(comments, labels, decision.rule):
        # Drop the illegal label without a second comment.
        for name in decision.remove_labels:
            client.remove_label(number, name)
        print(f"already flagged {decision.rule}")
        return 0
    xpcheck.apply_decision(client, number, decision)
    print(decision.render_comment())
    return 1


def cmd_transition(args: argparse.Namespace) -> int:
    event = _load_event(args.event)
    label = (event.get("label") or {}).get("name") or ""
    if not label.startswith("state:"):
        print("ignored")
        return 0
    issue = event["issue"]
    client = _client()
    ctx = _context_from_issue(client, issue)
    # The event payload is the issue after the new label is applied.
    if label not in ctx.labels:
        ctx.labels.append(label)
    decision = xpcheck.decide_transition(xpcheck.load_config(), ctx, label)
    return _finish(client, issue["number"], decision, ctx.comments, ctx.labels)


def cmd_audit(args: argparse.Namespace) -> int:
    event = _load_event(args.event)
    issue = event["issue"]
    client = _client()
    ctx = _context_from_issue(client, issue)
    created = event.get("action") == "opened"
    decision = xpcheck.decide_audit(xpcheck.load_config(), ctx, created=created)
    return _finish(client, issue["number"], decision, ctx.comments, ctx.labels)


def cmd_sync_labels(_args: argparse.Namespace) -> int:
    config = xpcheck.load_config()
    client = _client()
    ops = xpcheck.plan_label_sync(client.list_labels(), config["labels"])
    for op in ops:
        if op["op"] == "create":
            client.create_label(op["name"], op["color"], op["description"])
            print(f"created {op['name']}")
        else:
            client.update_label(op["name"], op["color"], op["description"])
            print(f"updated {op['name']}")
    if not ops:
        print("labels already match")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="XP team guardrails")
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser("validate")
    validate.set_defaults(func=cmd_validate)

    check_pr = sub.add_parser("check-pr")
    check_pr.add_argument("--event")
    check_pr.add_argument("--body-file")
    check_pr.add_argument("--files")
    check_pr.set_defaults(func=cmd_check_pr)

    transition = sub.add_parser("transition")
    transition.add_argument("--event")
    transition.set_defaults(func=cmd_transition)

    audit = sub.add_parser("audit")
    audit.add_argument("--event")
    audit.set_defaults(func=cmd_audit)

    sync = sub.add_parser("sync-labels")
    sync.set_defaults(func=cmd_sync_labels)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
