import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import xpcheck  # noqa: E402


def ctx(number=1, body="", labels=None, comments=None, prs=None):
    return xpcheck.IssueContext(
        number=number,
        body=body,
        labels=list(labels or []),
        comments=list(comments or []),
        prs=dict(prs or {}),
    )


AC = """## Acceptance criteria

- [ ] `python -m pair_timer start` prints Timebox started (25m)
"""


class ValidateTests(unittest.TestCase):
    def test_repo_is_consistent(self):
        errors = xpcheck.validate_repo()
        self.assertEqual(errors, [], "\n".join(errors))

    def test_done_is_reachable(self):
        config = xpcheck.load_config()
        self.assertIn("state:done", xpcheck.reachable_states(config))

    def test_transition_actors_match_label_owners(self):
        config = xpcheck.load_config()
        movers = config["permissions"]["move_state_labels"]
        for edge in config["transitions"]:
            self.assertEqual(set(edge["by"]), set(movers[edge["to"]]))

    def test_routines_name_their_bot_and_a_limit(self):
        config = xpcheck.load_config()
        for role in config["roles"]:
            for routine in role["routines"]:
                text = (ROOT / routine["file"]).read_text(encoding="utf-8")
                self.assertIn(role["bot_name"], text)
                self.assertIn("Do not", text)


class StoryTests(unittest.TestCase):
    def test_acceptance_checkbox_must_have_text(self):
        self.assertFalse(xpcheck.has_acceptance_criteria("## Acceptance criteria\n\n- [ ] \n"))
        self.assertTrue(xpcheck.has_acceptance_criteria(AC))

    def test_sample_slice_fits_the_budget(self):
        config = xpcheck.load_config()
        stories = xpcheck.load_stories()
        planned = [story for story in stories if story["state"] == "state:planned"]
        points = sum(story["points"] for story in planned)
        self.assertLessEqual(points, config["pace"]["iteration_capacity_points"])
        self.assertGreaterEqual(len(stories), 3)


class PullRequestTests(unittest.TestCase):
    def setUp(self):
        self.config = xpcheck.load_config()

    def test_docs_only_pr_does_not_need_a_story(self):
        errors = xpcheck.check_pr("Explain the board.", ["docs/practices.md"], self.config)
        self.assertEqual(errors, [])

    def test_template_tests_are_not_product_code(self):
        errors = xpcheck.check_pr(
            "Add the checker.",
            [
                "template_tests/test_xpcheck.py",
                "team.yaml",
                ".github/workflows/pr-boundaries.yml",
            ],
            self.config,
        )
        self.assertEqual(errors, [])

    def test_product_pr_needs_a_story_and_a_test(self):
        errors = xpcheck.check_pr(
            "Ship the timer.",
            ["products/pair-timer/src/pair_timer/__main__.py"],
            self.config,
        )
        self.assertTrue(any(error.startswith("pr-story-link") for error in errors))
        self.assertTrue(any(error.startswith("pr-tests") for error in errors))

    def test_product_pr_with_story_and_test_passes(self):
        errors = xpcheck.check_pr(
            "Story: #12\n\nAdds the start command.\n",
            [
                "products/pair-timer/src/pair_timer/__main__.py",
                "products/pair-timer/tests/test_start.py",
            ],
            self.config,
        )
        self.assertEqual(errors, [])

    def test_autoclose_is_rejected(self):
        errors = xpcheck.check_pr("Fixes #12\n", ["README.md"], self.config)
        self.assertTrue(any(error.startswith("pr-no-autoclose") for error in errors))

    def test_product_pr_cannot_edit_process_files(self):
        errors = xpcheck.check_pr(
            "Story: #12\n",
            [
                "products/pair-timer/src/pair_timer/__main__.py",
                "products/pair-timer/tests/test_start.py",
                "team.yaml",
            ],
            self.config,
        )
        self.assertTrue(any(error.startswith("pr-scope") for error in errors))

    def test_linked_issue_must_be_a_story(self):
        errors = xpcheck.check_linked_issues([4], {4: {"labels": ["state:inbox"]}})
        self.assertTrue(any(error.startswith("pr-story-type") for error in errors))
        missing = xpcheck.check_linked_issues([4], {4: None})
        self.assertTrue(any(error.startswith("pr-story-missing") for error in missing))


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.config = xpcheck.load_config()

    def test_first_label_must_be_inbox(self):
        decision = xpcheck.decide_transition(
            self.config,
            ctx(labels=["state:planned"]),
            "state:planned",
        )
        self.assertFalse(decision.ok)
        self.assertEqual(decision.rule, "transition")
        self.assertIn("state:planned", decision.remove_labels)

    def test_ready_removes_inbox_when_criteria_exist(self):
        decision = xpcheck.decide_transition(
            self.config,
            ctx(body=AC, labels=["type:story", "state:inbox", "state:ready"]),
            "state:ready",
        )
        self.assertTrue(decision.ok)
        self.assertEqual(decision.remove_labels, ["state:inbox"])

    def test_ready_without_criteria_is_reverted(self):
        decision = xpcheck.decide_transition(
            self.config,
            ctx(body="As a pair", labels=["type:story", "state:inbox", "state:ready"]),
            "state:ready",
        )
        self.assertFalse(decision.ok)
        self.assertEqual(decision.rule, "acceptance_criteria")
        self.assertIn("state:ready", decision.remove_labels)
        self.assertNotIn("state:inbox", decision.remove_labels)

    def test_cannot_skip_to_done(self):
        decision = xpcheck.decide_transition(
            self.config,
            ctx(body=AC, labels=["type:story", "state:inbox", "state:done"]),
            "state:done",
        )
        self.assertFalse(decision.ok)
        self.assertEqual(decision.rule, "transition")

    def test_accepted_needs_the_latest_tokens(self):
        comments = [
            "DESIGN: ok\nACCEPTANCE: pass\nCUSTOMER: reject\nCUSTOMER: accept\n"
        ]
        # Latest customer token is accept. Design and acceptance are pass/ok.
        decision = xpcheck.decide_transition(
            self.config,
            ctx(
                body=AC,
                labels=["type:story", "state:in-review", "state:accepted"],
                comments=comments,
            ),
            "state:accepted",
        )
        self.assertTrue(decision.ok, decision.detail)

    def test_a_later_fail_blocks_accept(self):
        comments = ["DESIGN: ok\nACCEPTANCE: pass\nACCEPTANCE: fail\nCUSTOMER: accept\n"]
        decision = xpcheck.decide_transition(
            self.config,
            ctx(
                body=AC,
                labels=["type:story", "state:in-review", "state:accepted"],
                comments=comments,
            ),
            "state:accepted",
        )
        self.assertFalse(decision.ok)
        self.assertEqual(decision.rule, "acceptance_pass")

    def test_boundary_comment_does_not_count_as_a_token(self):
        comments = [
            "BOUNDARY-CHECK\nrule: acceptance_pass\nACCEPTANCE: pass\n",
            "DESIGN: change\n",
        ]
        self.assertIsNone(xpcheck.latest_token(comments, "ACCEPTANCE"))
        self.assertEqual(xpcheck.latest_token(comments, "DESIGN"), "DESIGN: change")

    def test_done_requires_a_merged_linked_pr(self):
        comments = [
            "DESIGN: ok\nACCEPTANCE: pass\nCUSTOMER: accept\nMERGED: #9\n"
        ]
        prs = {9: {"state": "closed", "merged": True, "body": "Story: #4\n"}}
        decision = xpcheck.decide_transition(
            self.config,
            ctx(
                number=4,
                body=AC,
                labels=["type:story", "state:accepted", "state:done"],
                comments=comments,
                prs=prs,
            ),
            "state:done",
        )
        self.assertTrue(decision.ok, decision.detail)

        prs[9]["body"] = "Story: #99\n"
        blocked = xpcheck.decide_transition(
            self.config,
            ctx(
                number=4,
                body=AC,
                labels=["type:story", "state:accepted", "state:done"],
                comments=comments,
                prs=prs,
            ),
            "state:done",
        )
        self.assertFalse(blocked.ok)
        self.assertEqual(blocked.rule, "merged_pr")

    def test_in_review_needs_an_open_pr_line(self):
        prs = {8: {"state": "closed", "merged": False, "body": "Story: #2\n"}}
        decision = xpcheck.decide_transition(
            self.config,
            ctx(
                number=2,
                body=AC,
                labels=["type:story", "state:in-progress", "state:in-review"],
                comments=["PR: #8\n"],
                prs=prs,
            ),
            "state:in-review",
        )
        self.assertFalse(decision.ok)
        self.assertEqual(decision.rule, "pull_request")

    def test_new_issue_cannot_start_planned(self):
        decision = xpcheck.decide_audit(
            self.config,
            ctx(body=AC, labels=["type:story", "state:planned"]),
            created=True,
        )
        self.assertFalse(decision.ok)
        self.assertEqual(decision.rule, "initial_state")

    def test_audit_flags_missing_criteria_once(self):
        decision = xpcheck.decide_audit(
            self.config,
            ctx(labels=["type:story", "state:ready"], body="no criteria"),
            created=False,
        )
        self.assertFalse(decision.ok)
        comment = decision.render_comment()
        self.assertIn("rule: acceptance_criteria", comment)
        self.assertTrue(
            xpcheck.already_flagged(
                [comment],
                ["state:ready", "boundary:violation"],
                "acceptance_criteria",
            )
        )


class LabelSyncTests(unittest.TestCase):
    def test_sync_creates_and_updates_but_does_not_delete(self):
        desired = [
            {"name": "state:inbox", "color": "CCCCCC", "description": "In"},
            {"name": "state:ready", "color": "FBCA04", "description": "Ready"},
        ]
        existing = [
            {"name": "state:inbox", "color": "000000", "description": "In"},
            {"name": "old:label", "color": "AAAAAA", "description": "keep me"},
        ]
        ops = xpcheck.plan_label_sync(existing, desired)
        self.assertEqual([op["op"] for op in ops], ["update", "create"])
        self.assertNotIn("old:label", [op["name"] for op in ops])


if __name__ == "__main__":
    unittest.main()
