"""Guardrails for the XP bot team.

GitHub Actions call this module. It checks structure. It does not decide
priority, design, or acceptance.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

AC_HEADING = re.compile(r"(?im)^#{2,3}[ \t]+acceptance criteria[ \t]*$")
CHECKBOX = re.compile(r"(?m)^\s*[-*][ \t]+\[[ xX]\][ \t]+\S")
STORY_LINK = re.compile(r"(?i)\bstory:\s*#(\d+)\b")
AUTOCLOSE = re.compile(
    r"(?i)\b(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?)[ \t]+#(\d+)\b"
)
TOKEN_LINE = {
    "DESIGN": re.compile(r"^DESIGN:\s+(ok|change)$"),
    "ACCEPTANCE": re.compile(r"^ACCEPTANCE:\s+(pass|fail)$"),
    "CUSTOMER": re.compile(r"^CUSTOMER:\s+(accept|reject)$"),
}
PR_LINE = re.compile(r"^PR:\s+#(\d+)$")
MERGED_LINE = re.compile(r"^MERGED:\s+#(\d+)$")

REQUIRE_KEYS = {
    "type_story",
    "acceptance_criteria",
    "design_ok",
    "acceptance_pass",
    "customer_accept",
    "pull_request",
    "merged_pr",
}


@dataclass
class Decision:
    ok: bool
    rule: str
    detail: str
    from_state: str | None = None
    to_state: str | None = None
    remove_labels: list[str] = field(default_factory=list)
    add_labels: list[str] = field(default_factory=list)
    comment: str | None = None

    def render_comment(self) -> str | None:
        if self.ok:
            return None
        frm = self.from_state or "none"
        to = self.to_state or "none"
        return (
            "BOUNDARY-CHECK\n"
            f"rule: {self.rule}\n"
            "result: fail\n"
            f"from: {frm}\n"
            f"to: {to}\n"
            f"detail: {self.detail}\n"
        )


def load_config(path: Path | None = None) -> dict:
    raw = (path or ROOT / "team.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise ValueError("team.yaml must be a mapping")
    return data


def label_names(config: dict) -> set[str]:
    return {item["name"] for item in config["labels"]}


def role_ids(config: dict) -> list[str]:
    return [role["id"] for role in config["roles"]]


def state_labels(names: list[str]) -> list[str]:
    return [name for name in names if name.startswith("state:")]


def _fail(errors: list[str], message: str) -> None:
    errors.append(message)


def validate_config(config: dict) -> list[str]:
    errors: list[str] = []
    roles = role_ids(config)
    if len(roles) != len(set(roles)):
        _fail(errors, "duplicate role id")
    if set(roles) != {
        "customer",
        "coach",
        "tracker",
        "driver",
        "navigator",
        "tester",
    }:
        _fail(errors, f"unexpected roles: {roles}")

    names = label_names(config)
    if len(names) != len(config["labels"]):
        _fail(errors, "duplicate label name")
    for item in config["labels"]:
        color = item.get("color", "")
        if not re.fullmatch(r"[0-9A-Fa-f]{6}", color):
            _fail(errors, f"label {item.get('name')} has a bad color")

    known_requires = set(config["requires"])
    if known_requires != REQUIRE_KEYS:
        _fail(errors, f"requires keys drifted: {sorted(known_requires)}")

    edges = set()
    for edge in config["transitions"]:
        frm = edge["from"]
        to = edge["to"]
        key = (frm, to)
        if key in edges:
            _fail(errors, f"duplicate transition {frm} -> {to}")
        edges.add(key)
        if to not in names:
            _fail(errors, f"unknown target label {to}")
        if frm not in names and frm is not None:
            _fail(errors, f"unknown source label {frm}")
        for actor in edge["by"]:
            if actor not in roles:
                _fail(errors, f"transition actor {actor} is not a role")
        for need in edge["requires"]:
            if need not in known_requires:
                _fail(errors, f"unknown require {need}")

    perms = config["permissions"]
    for key, actors in perms.items():
        if key == "move_state_labels":
            for label, who in actors.items():
                if label not in names:
                    _fail(errors, f"move_state_labels uses unknown {label}")
                for actor in who:
                    if actor not in roles:
                        _fail(errors, f"label mover {actor} is not a role")
            continue
        for actor in actors:
            if actor not in roles:
                _fail(errors, f"permission {key} lists unknown role {actor}")

    if perms["launch_cloud_agent"] != ["driver"]:
        _fail(errors, "only the driver may launch a cloud agent")
    if perms["edit_production_code"] != ["driver"]:
        _fail(errors, "only the driver may edit production code")
    if perms["sign_off_acceptance"] != ["tester"]:
        _fail(errors, "only the tester may sign off acceptance")
    if perms["write_stories"] != ["customer"]:
        _fail(errors, "only the customer may write stories")
    if perms["prioritize_stories"] != ["customer"]:
        _fail(errors, "only the customer may prioritize")
    if perms["merge_pull_request"] != ["driver"]:
        _fail(errors, "only the driver may merge")
    if perms["write_retro"] != ["coach"]:
        _fail(errors, "only the coach writes the retro")
    if "coach" in perms["launch_cloud_agent"] or "coach" in perms["edit_production_code"]:
        _fail(errors, "the coach must not write code")

    routine_ids: list[str] = []
    for role in config["roles"]:
        brief = ROOT / role["brief"]
        if not brief.is_file():
            _fail(errors, f"missing brief {role['brief']}")
        for routine in role["routines"]:
            routine_ids.append(routine["id"])
            path = ROOT / routine["file"]
            if not path.is_file():
                _fail(errors, f"missing routine {routine['file']}")
            if routine["trigger"] not in {"schedule", "github"}:
                _fail(errors, f"bad trigger on {routine['id']}")
            if not routine.get("when"):
                _fail(errors, f"routine {routine['id']} has no when")
        for label in role["owns_labels"]:
            if label not in names:
                _fail(errors, f"{role['id']} owns unknown label {label}")
        for connector in role["connectors"]:
            known = {item["id"] for item in config["connectors"]}
            if connector not in known:
                _fail(errors, f"{role['id']} uses unknown connector {connector}")

    if len(routine_ids) != len(set(routine_ids)):
        _fail(errors, "duplicate routine id")

    if "driver" not in _connector_roles(config, "cloud_agents"):
        _fail(errors, "cloud_agents must include the driver")
    if _connector_roles(config, "cloud_agents") != ["driver"]:
        _fail(errors, "cloud_agents is only for the driver")

    handoff_types = []
    for handoff in config["handoffs"]:
        handoff_types.append(handoff["type"])
        if handoff["from"] != "any" and handoff["from"] not in roles:
            _fail(errors, f"handoff {handoff['type']} has a bad from")
        for dest in handoff["to"]:
            if dest not in roles:
                _fail(errors, f"handoff {handoff['type']} has a bad to")
    if len(handoff_types) != len(set(handoff_types)):
        _fail(errors, "duplicate handoff type")

    rule_ids = [rule["id"] for rule in config["rules"]]
    if len(rule_ids) != len(set(rule_ids)):
        _fail(errors, "duplicate rule id")

    for field_name in config["message"]["handoff_fields"]:
        if not field_name:
            _fail(errors, "empty handoff field")
    return errors


def _connector_roles(config: dict, connector_id: str) -> list[str]:
    for item in config["connectors"]:
        if item["id"] == connector_id:
            return list(item["required_for"])
    return []


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ValueError("missing frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("unterminated frontmatter")
    meta = yaml.safe_load(text[4:end]) or {}
    body = text[end + 5 :]
    return meta, body


def load_stories(directory: Path | None = None) -> list[dict]:
    folder = directory or ROOT / "sample" / "stories"
    stories = []
    for path in sorted(folder.glob("*.md")):
        meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
        meta["body"] = body
        meta["path"] = str(path.relative_to(ROOT))
        stories.append(meta)
    return stories


def has_acceptance_criteria(body: str) -> bool:
    return bool(AC_HEADING.search(body or "") and CHECKBOX.search(body or ""))


def validate_stories(config: dict, stories: list[dict] | None = None) -> list[str]:
    errors: list[str] = []
    stories = stories if stories is not None else load_stories()
    if not 3 <= len(stories) <= 5:
        _fail(errors, f"expected 3 to 5 sample stories, found {len(stories)}")
    names = label_names(config)
    seen = set()
    for story in stories:
        sid = story.get("id")
        if sid in seen:
            _fail(errors, f"duplicate story id {sid}")
        seen.add(sid)
        for key in ("id", "title", "points", "priority", "state", "persona"):
            if key not in story:
                _fail(errors, f"{story.get('path')} missing {key}")
        if story.get("state") not in names:
            _fail(errors, f"{sid} has unknown state {story.get('state')}")
        if story.get("points") not in config["pace"]["estimate_scale"]:
            _fail(errors, f"{sid} has a bad estimate")
        if not isinstance(story.get("priority"), int):
            _fail(errors, f"{sid} priority must be an integer")
    priorities = [story.get("priority") for story in stories]
    if len(priorities) != len(set(priorities)):
        _fail(errors, "sample story priorities must be unique")
        if not has_acceptance_criteria(story.get("body", "")):
            _fail(errors, f"{sid} is missing acceptance criteria")
        if not re.search(r"(?i)\bas a\b", story.get("body", "")):
            _fail(errors, f"{sid} is missing 'As a'")
    errors.extend(validate_iteration_slice(config, stories))
    return errors


def validate_iteration_slice(config: dict, stories: list[dict]) -> list[str]:
    """The seed slice is the priority prefix that fits in the point budget."""
    errors: list[str] = []
    capacity = config["pace"]["iteration_capacity_points"]
    ordered = sorted(stories, key=lambda item: item["priority"])
    taken = []
    total = 0
    for story in ordered:
        points = story["points"]
        if total + points > capacity:
            break
        taken.append(story["id"])
        total += points
    planned = {story["id"] for story in stories if story["state"] == "state:planned"}
    if planned != set(taken):
        _fail(errors, f"planned {sorted(planned)} != priority prefix {taken}")
    plan_path = ROOT / config["shared_state"]["seed_iteration_file"]
    if not plan_path.is_file():
        _fail(errors, f"missing {plan_path.relative_to(ROOT)}")
    else:
        plan = plan_path.read_text(encoding="utf-8")
        for sid in taken:
            if sid not in plan:
                _fail(errors, f"iteration seed does not mention {sid}")
    return errors


def validate_repo(config: dict | None = None) -> list[str]:
    config = config or load_config()
    errors = validate_config(config)
    errors.extend(validate_stories(config))
    errors.extend(validate_docs(config))
    return errors


def validate_docs(config: dict) -> list[str]:
    errors: list[str] = []
    setup = (ROOT / "docs" / "grok-bot-setup.md").read_text(encoding="utf-8")
    if "```mermaid" not in setup:
        _fail(errors, "setup guide is missing a mermaid diagram")
    for role in config["roles"]:
        if role["bot_name"] not in setup:
            _fail(errors, f"setup guide does not mention {role['bot_name']}")
    if "GitHub Actions" not in setup and "Actions" not in setup:
        _fail(errors, "setup guide does not mention Actions")
    coordination = (ROOT / "docs" / "coordination.md").read_text(encoding="utf-8")
    for field_name in config["message"]["handoff_fields"] + config["message"]["boundary_fields"]:
        if field_name not in coordination:
            _fail(errors, f"coordination.md missing message field {field_name}")
    required_paths = [
        "templates/acceptance-test.md",
        "templates/iteration-plan.md",
        "templates/retrospective.md",
        "templates/cloud-agent-brief.md",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/ISSUE_TEMPLATE/user-story.yml",
        ".github/ISSUE_TEMPLATE/config.yml",
        "docs/practices.md",
        "AGENTS.md",
    ]
    for rel in required_paths:
        if not (ROOT / rel).is_file():
            _fail(errors, f"missing {rel}")
    issue_form = ROOT / ".github" / "ISSUE_TEMPLATE" / "user-story.yml"
    if issue_form.is_file():
        form = yaml.safe_load(issue_form.read_text(encoding="utf-8"))
        if not isinstance(form, dict) or not form.get("body"):
            _fail(errors, "user story issue form is invalid")
    for role in config["roles"]:
        brief = (ROOT / role["brief"]).read_text(encoding="utf-8")
        if role["bot_name"] not in brief:
            _fail(errors, f"{role['brief']} does not name the bot")
        if "You do not" not in brief:
            _fail(errors, f"{role['brief']} has no 'You do not' boundary")
        if "team.yaml wins" not in brief:
            _fail(errors, f"{role['brief']} does not defer to team.yaml")
    return errors


def is_under(path: str, prefixes: list[str]) -> bool:
    normal = path.lstrip("./")
    return any(normal == prefix.rstrip("/") or normal.startswith(prefix) for prefix in prefixes)


def is_test_path(path: str, test_prefixes: list[str]) -> bool:
    normal = path.lstrip("./")
    name = normal.rsplit("/", 1)[-1]
    return is_under(normal, test_prefixes) or name.startswith("test_") or name.endswith("_test.py")


def linked_stories(body: str) -> list[int]:
    return [int(number) for number in STORY_LINK.findall(body or "")]


def check_pr(body: str, files: list[str], config: dict) -> list[str]:
    errors: list[str] = []
    product = config["product"]
    if AUTOCLOSE.search(body or ""):
        errors.append(
            "pr-no-autoclose: use Story: #n. Do not use Fixes, Closes, or Resolves."
        )
    touches_product = any(
        is_under(path, product["code_paths"]) or is_test_path(path, product["test_paths"])
        for path in files
    )
    touches_process = any(is_under(path, product["process_paths"]) for path in files)
    if not touches_product:
        return errors
    if touches_process:
        errors.append(
            "pr-scope: a product pull request must not change roles, routines, team.yaml, or workflows"
        )
    if not linked_stories(body or ""):
        errors.append("pr-story-link: body must contain Story: #n")
    if not any(is_test_path(path, product["test_paths"]) for path in files):
        errors.append("pr-tests: a product change must add or modify a test")
    return errors


def check_linked_issues(numbers: list[int], issues: dict[int, dict]) -> list[str]:
    errors = []
    for number in numbers:
        issue = issues.get(number)
        if issue is None:
            errors.append(f"pr-story-missing: #{number} does not exist")
            continue
        labels = set(issue.get("labels") or [])
        if "type:story" not in labels:
            errors.append(f"pr-story-type: #{number} is not a type:story issue")
    return errors


def _token_lines(comments: list[str]) -> list[str]:
    lines = []
    for comment in comments:
        if comment.lstrip().startswith("BOUNDARY-CHECK"):
            continue
        for line in comment.splitlines():
            lines.append(line.strip())
    return lines


def latest_token(comments: list[str], kind: str) -> str | None:
    pattern = TOKEN_LINE[kind]
    found = None
    for line in _token_lines(comments):
        match = pattern.match(line)
        if match:
            found = match.group(0)
    return found


def latest_pr_number(comments: list[str], pattern: re.Pattern[str]) -> int | None:
    found = None
    for line in _token_lines(comments):
        match = pattern.match(line)
        if match:
            found = int(match.group(1))
    return found


@dataclass
class IssueContext:
    number: int
    body: str
    labels: list[str]
    comments: list[str]
    prs: dict[int, dict | None]

    def pr(self, number: int) -> dict | None:
        return self.prs.get(number)


def _missing_require(ctx: IssueContext, need: str) -> str | None:
    if need == "type_story":
        if "type:story" not in ctx.labels:
            return "issue needs the type:story label"
        return None
    if need == "acceptance_criteria":
        if not has_acceptance_criteria(ctx.body):
            return "need a heading 'Acceptance criteria' and at least one filled checkbox"
        return None
    if need == "design_ok":
        if latest_token(ctx.comments, "DESIGN") != "DESIGN: ok":
            return "latest DESIGN line on the issue must be DESIGN: ok"
        return None
    if need == "acceptance_pass":
        if latest_token(ctx.comments, "ACCEPTANCE") != "ACCEPTANCE: pass":
            return "latest ACCEPTANCE line on the issue must be ACCEPTANCE: pass"
        return None
    if need == "customer_accept":
        if latest_token(ctx.comments, "CUSTOMER") != "CUSTOMER: accept":
            return "latest CUSTOMER line on the issue must be CUSTOMER: accept"
        return None
    if need == "pull_request":
        return _pr_problem(ctx, merged=False)
    if need == "merged_pr":
        return _pr_problem(ctx, merged=True)
    return f"unknown require {need}"


def _pr_problem(ctx: IssueContext, merged: bool) -> str | None:
    pattern = MERGED_LINE if merged else PR_LINE
    number = latest_pr_number(ctx.comments, pattern)
    word = "MERGED" if merged else "PR"
    if number is None:
        return f"issue comments need a line {word}: #n"
    pull = ctx.pr(number)
    if pull is None:
        return f"{word}: #{number} does not resolve to a pull request"
    if merged and not pull.get("merged"):
        return f"pull request #{number} is not merged"
    if not merged and pull.get("state") == "closed" and not pull.get("merged"):
        return f"pull request #{number} is closed and not merged"
    links = set(linked_stories(pull.get("body") or ""))
    if ctx.number not in links:
        return f"pull request #{number} must contain Story: #{ctx.number}"
    return None


def _edge(config: dict, frm: str | None, to: str) -> dict | None:
    for item in config["transitions"]:
        if item["from"] == frm and item["to"] == to:
            return item
    return None


def decide_transition(
    config: dict,
    ctx: IssueContext,
    new_label: str,
) -> Decision:
    states = state_labels(ctx.labels)
    others = [name for name in states if name != new_label]
    if new_label not in ctx.labels:
        return Decision(True, "noop", "label already gone", to_state=new_label)
    if len(others) > 1:
        return Decision(
            False,
            "multiple_state_labels",
            "leave only the previous state label in place, then add the next one",
            to_state=new_label,
            remove_labels=[new_label],
            add_labels=["boundary:violation"],
        )
    previous = others[0] if others else None
    edge = _edge(config, previous, new_label)
    if edge is None:
        hint = ""
        if previous is None and new_label != "state:inbox":
            hint = " Add the previous state label back, then add the new one without removing the old one."
        return Decision(
            False,
            "transition",
            f"no edge from {previous or 'none'} to {new_label}.{hint}",
            from_state=previous,
            to_state=new_label,
            remove_labels=[new_label],
            add_labels=["boundary:violation"],
        )
    for need in edge["requires"]:
        detail = _missing_require(ctx, need)
        if detail:
            return Decision(
                False,
                need,
                detail,
                from_state=previous,
                to_state=new_label,
                remove_labels=[new_label],
                add_labels=["boundary:violation"],
            )
    remove = [previous] if previous else []
    return Decision(
        True,
        "transition",
        "ok",
        from_state=previous,
        to_state=new_label,
        remove_labels=remove,
    )


def decide_audit(config: dict, ctx: IssueContext, created: bool) -> Decision:
    states = state_labels(ctx.labels)
    if len(states) > 1:
        return Decision(
            False,
            "multiple_state_labels",
            "a story can have only one state label",
            add_labels=["boundary:violation"],
        )
    current = states[0] if states else None
    if created and current not in (None, "state:inbox"):
        return Decision(
            False,
            "initial_state",
            "a new story starts at state:inbox. Move one label at a time.",
            to_state=current,
            add_labels=["boundary:violation"],
        )
    if current is None:
        return Decision(True, "audit", "no state label")
    # Preconditions of the current state are those of the edge that enters it,
    # except we do not know the previous label. Use the strictest incoming edge.
    incoming = [edge for edge in config["transitions"] if edge["to"] == current]
    if not incoming:
        return Decision(
            False,
            "transition",
            f"{current} is not a known state",
            to_state=current,
            add_labels=["boundary:violation"],
        )
    if current == "state:accepted":
        watch = ["type_story", "acceptance_criteria", "design_ok", "acceptance_pass", "customer_accept"]
    elif current == "state:done":
        watch = [
            "type_story",
            "acceptance_criteria",
            "design_ok",
            "acceptance_pass",
            "customer_accept",
            "merged_pr",
        ]
    elif current == "state:in-review":
        watch = ["type_story", "acceptance_criteria", "pull_request"]
    elif current in {"state:ready", "state:planned", "state:in-progress"}:
        watch = ["type_story", "acceptance_criteria"]
    else:
        watch = []
    for need in watch:
        detail = _missing_require(ctx, need)
        if detail:
            return Decision(
                False,
                need,
                detail,
                to_state=current,
                add_labels=["boundary:violation"],
            )
    return Decision(True, "audit", "ok", to_state=current)


def already_flagged(comments: list[str], labels: list[str], rule: str) -> bool:
    if "boundary:violation" not in labels:
        return False
    for comment in comments:
        if comment.lstrip().startswith("BOUNDARY-CHECK") and f"rule: {rule}" in comment:
            return True
    return False


def plan_label_sync(existing: list[dict], desired: list[dict]) -> list[dict]:
    """Return create and update operations. Never delete a label."""
    by_name = {item["name"]: item for item in existing}
    ops = []
    for item in desired:
        current = by_name.get(item["name"])
        if current is None:
            ops.append({"op": "create", **item})
            continue
        if current.get("color", "").lower() != item["color"].lower() or (
            current.get("description") or ""
        ) != item["description"]:
            ops.append({"op": "update", **item})
    return ops


class GitHubClient:
    def __init__(self, token: str, repo: str):
        self.token = token
        self.repo = repo

    def _request(self, method: str, path: str, payload: dict | None = None):
        url = f"https://api.github.com{path}"
        data = None if payload is None else json.dumps(payload).encode()
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", "xp-team-guardrail")
        if payload is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as response:
                raw = response.read().decode()
                if not raw:
                    return None
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            detail = exc.read().decode()
            raise RuntimeError(f"GitHub {method} {path} failed: {exc.code} {detail}") from exc

    def issue_comments(self, number: int) -> list[str]:
        comments = []
        page = 1
        while page <= 10:
            batch = self._request(
                "GET",
                f"/repos/{self.repo}/issues/{number}/comments?per_page=100&page={page}",
            )
            if not batch:
                break
            comments.extend(item.get("body") or "" for item in batch)
            if len(batch) < 100:
                break
            page += 1
        return comments

    def pull(self, number: int) -> dict | None:
        data = self._request("GET", f"/repos/{self.repo}/pulls/{number}")
        if data is None:
            return None
        return {
            "state": data.get("state"),
            "merged": bool(data.get("merged")),
            "body": data.get("body") or "",
        }

    def get_issue(self, number: int) -> dict | None:
        return self._request("GET", f"/repos/{self.repo}/issues/{number}")

    def issue_labels(self, number: int) -> list[str]:
        data = self.get_issue(number)
        if data is None:
            return []
        return [item["name"] for item in data.get("labels") or []]

    def add_labels(self, number: int, names: list[str]) -> None:
        if not names:
            return
        self._request(
            "POST",
            f"/repos/{self.repo}/issues/{number}/labels",
            {"labels": names},
        )

    def remove_label(self, number: int, name: str) -> None:
        quoted = urllib.parse.quote(name, safe="")
        self._request("DELETE", f"/repos/{self.repo}/issues/{number}/labels/{quoted}")

    def add_comment(self, number: int, body: str) -> None:
        self._request(
            "POST",
            f"/repos/{self.repo}/issues/{number}/comments",
            {"body": body},
        )

    def list_labels(self) -> list[dict]:
        labels = []
        page = 1
        while page <= 10:
            batch = self._request(
                "GET", f"/repos/{self.repo}/labels?per_page=100&page={page}"
            )
            if not batch:
                break
            labels.extend(
                {
                    "name": item["name"],
                    "color": item.get("color", ""),
                    "description": item.get("description") or "",
                }
                for item in batch
            )
            if len(batch) < 100:
                break
            page += 1
        return labels

    def create_label(self, name: str, color: str, description: str) -> None:
        self._request(
            "POST",
            f"/repos/{self.repo}/labels",
            {"name": name, "color": color, "description": description},
        )

    def update_label(self, name: str, color: str, description: str) -> None:
        quoted = urllib.parse.quote(name, safe="")
        self._request(
            "PATCH",
            f"/repos/{self.repo}/labels/{quoted}",
            {"new_name": name, "color": color, "description": description},
        )


def apply_decision(client: GitHubClient, number: int, decision: Decision) -> None:
    comment = decision.render_comment()
    if comment:
        client.add_comment(number, comment)
    for name in decision.remove_labels:
        client.remove_label(number, name)
    if decision.add_labels:
        client.add_labels(number, decision.add_labels)


def mentioned_pulls(comments: list[str]) -> list[int]:
    numbers = []
    for line in _token_lines(comments):
        for pattern in (PR_LINE, MERGED_LINE):
            match = pattern.match(line)
            if match:
                numbers.append(int(match.group(1)))
    return numbers


def reachable_states(config: dict) -> set[str]:
    seen = {None}
    changed = True
    while changed:
        changed = False
        for edge in config["transitions"]:
            if edge["from"] in seen and edge["to"] not in seen:
                seen.add(edge["to"])
                changed = True
    return {name for name in seen if name}
