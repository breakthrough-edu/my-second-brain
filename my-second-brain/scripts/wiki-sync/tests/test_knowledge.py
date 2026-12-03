"""The knowledge map's reach into wiki-sync, against the fake provider.

push --if-due (due, not due, nothing to push); the assignment file: a page under a
topic handed to someone else is skipped, a page outside this person's topics goes up,
is named, and is raised once to the Chief (never blocking); the fifth publishable
root (add-root, Company-Policies); the push stamp on the subtree root.
"""
import datetime
import json
import os

from wikisync import cli
from wikisync import manifest as manifest_mod

from tests.test_company import CompanyBase, FOUNDER, METH, SOP

POLICIES = "04_Acme-Business-Wing/01_Assets/Company-Policies"
DOCTRINE5 = ("# Doctrine\n\n## 4 · Iron laws\n\n1. **Rows stay home.**\n"
             "2. **The publishable layers are written for the team to read.** `03_SOP/`, `04_Methodology/`, "
             "`01_Assets/IT-Systems/`, `01_Assets/Company-Policies/`, and each own brand's `<Brand>-Brand-Assets/`. Everything else is private by default and stays home: `02_Command-Base/`, `02_Work/`, `Clients/`, `Employees/`.\n")


def assignment(vault, mine, handed, state="", person="ou_hana"):
    path = os.path.join(vault, "99_Meta", "knowledge-assignment.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("---\ngenerated_by: knowledge_map.py pull\nperson: %s\nregistry_state: %s\nmy_folders: %s\n"
                 "handed_folders: %s\n---\n# My knowledge assignment\n" % (
                     person, state, json.dumps(mine), json.dumps(handed)))


class IfDueTest(CompanyBase):

    def test_never_pushed_with_changes_is_due(self):
        code, out, err = self.push("--if-due", "20")
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 3 (new 3", out)
        self.assertRegex(self.m().last_good_push, r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")

    def test_recent_good_push_is_not_due_and_calls_nothing(self):
        self.assertEqual(self.push()[0], 0)
        self.write(SOP + "/Deliver/Onboarding.md", "---\ntype: sop\naudience: Whole company\n---\n# Onboarding SOP\n\nTwo.\n")
        code, out, err = self.push("--if-due", "20")
        self.assertEqual(code, 0, out + err)
        self.assertTrue(out.startswith("NOT DUE: the last good push was"), out)
        self.assertIn("1 page(s) wait", out)
        self.assertEqual(self.fake.calls, [])

    def test_old_good_push_with_a_change_is_due(self):
        self.assertEqual(self.push()[0], 0)
        m = self.m()
        m.last_good_push = (datetime.datetime.now() - datetime.timedelta(hours=21)).strftime("%Y-%m-%d %H:%M")
        manifest_mod.save(m, self.vault)
        self.write(SOP + "/Deliver/Onboarding.md", "---\ntype: sop\naudience: Whole company\n---\n# Onboarding SOP\n\nTwo.\n")
        code, out, err = self.push("--if-due", "20")
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 1 (new 0, changed 1)", out)

    def test_nothing_to_push_is_not_due_even_when_old(self):
        self.assertEqual(self.push()[0], 0)
        m = self.m()
        m.last_good_push = "2020-01-01 00:00"
        manifest_mod.save(m, self.vault)
        code, out, err = self.push("--if-due", "20")
        self.assertEqual(code, 0, out + err)
        self.assertTrue(out.startswith("NOT DUE: nothing to push"), out)
        self.assertEqual(self.fake.calls, [])


class AssignmentTest(CompanyBase):

    def setUp(self):
        CompanyBase.setUp(self)
        self.requests = []
        self.saved = cli.file_request
        cli.file_request = lambda argv: (self.requests.append(argv) or (0, "Request rec01 (Knowledge CR) is open."))
        self.state = os.path.join(self.vault, "state.json")
        with open(self.state, "w") as fh:
            fh.write("{}")

    def tearDown(self):
        cli.file_request = self.saved
        CompanyBase.tearDown(self)

    def test_handed_over_folder_is_skipped_and_never_archived(self):
        self.assertEqual(self.push()[0], 0)
        assignment(self.vault, [SOP], [METH + "/Lessons"], self.state)
        self.write(METH + "/Lessons/Pit.md", "---\ntype: lesson\naudience: Sales\n---\n# The pit\n\nChanged.\n")
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 0 (new 0, changed 0)", out)
        self.assertIn("skipped   %s/Lessons/Pit.md" % METH, out)
        os.remove(os.path.join(self.vault, *(METH + "/Lessons/Pit.md").split("/")))
        code, out, err = self.push("--archive-removed")
        self.assertIn("removed 0 (archived 0)", out)
        self.assertEqual(self.fake.calls_of("move"), [])

    def test_outside_pages_go_up_are_named_and_raised_once_to_the_founder(self):
        assignment(self.vault, [SOP + "/Deliver"], [], self.state)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 3 (new 3", out)
        self.assertIn("outside   %s/_SOP-Guide.md" % SOP, out)
        self.assertIn("outside   %s/Lessons/Pit.md" % METH, out)
        self.assertNotIn("outside   %s/Deliver/Onboarding.md" % SOP, out)
        self.assertIn("WARNING: 2 page(s) went up outside your topics' home folders; Request to the Chief", out)
        self.assertEqual(len(self.requests), 1)
        argv = self.requests[0]
        self.assertEqual(argv[argv.index("--kind") + 1], "Knowledge CR")
        self.assertEqual(argv[argv.index("--assigned-to") + 1], FOUNDER)
        self.assertEqual(argv[argv.index("--state") + 1], self.state)
        self.assertEqual(argv[argv.index("--ref") + 1], "wiki-sync outside topics ou_hana")
        self.assertTrue(argv[1].endswith(os.path.join("registry", "org.py")))

    def test_a_refused_request_is_only_a_warning(self):
        cli.file_request = lambda argv: (3, "STOPPED: Lark refused")
        assignment(self.vault, [], [], self.state)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("no Request filed (it is only a warning): STOPPED: Lark refused", out)

    def test_plan_lists_skipped_and_outside(self):
        self.assertEqual(self.push()[0], 0)
        assignment(self.vault, [SOP], [METH], self.state)
        self.write(METH + "/Lessons/Pit.md", "---\ntype: lesson\naudience: Sales\n---\n# The pit\n\nChanged.\n")
        self.write(SOP + "/New.md", "---\ntype: sop\naudience: Sales\n---\n# New\n\nx\n")
        code, out, err = self.run_cli(["plan", self.vault])
        self.assertEqual(code, 0, err)
        self.assertIn("plan: new 1, changed 0", out)
        self.assertIn("skipped   %s/Lessons/Pit.md" % METH, out)
        self.assertNotIn("outside", out)

    def test_no_assignment_file_pushes_as_before(self):
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("outside", out)
        self.assertEqual(self.requests, [])


class StampTest(CompanyBase):

    def test_a_push_that_sent_pages_stamps_the_subtree_root_and_a_quiet_one_does_not(self):
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        root = self.m().subtree_root
        self.assertIn("Last good push: %s · 3 page(s)" % self.m().last_good_push, self.fake.nodes[root]["content"])
        self.fake.nodes[root]["content"] = "<p>untouched</p>"
        code, out, err = self.push()
        self.assertEqual(self.fake.nodes[root]["content"], "<p>untouched</p>")


class FifthRootTest(CompanyBase):

    def test_add_root_takes_company_policies_when_the_law_names_it_and_the_push_mirrors_it(self):
        self.write(POLICIES + "/Leave.md", "---\ntype: policy\nupdated: 2026-11-20\naudience: Whole company\n---\n# Leave\n\nTen days.\n")
        code, out, err = self.run_cli(["add-root", self.vault, "--root", POLICIES])
        self.assertEqual(code, 1, out + err)
        self.assertIn("does not name Company-Policies/", err)
        self.write("99_Meta/structure-doctrine.md", DOCTRINE5)
        code, out, err = self.run_cli(["add-root", self.vault, "--root", POLICIES])
        self.assertEqual(code, 0, out + err)
        self.assertIn(POLICIES, self.m().roots)
        self.assertEqual(len(self.m().roots), 3)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 4 (new 4", out)
        self.assertEqual(self.fake.ancestors(self.token_of("Leave"))[:2], ["Company-Policies", "Whole company"])
        self.assertIn("2026-11-20", self.fake.nodes[self.token_of("Leave")]["content"])
        code, out, err = self.run_cli(["add-root", self.vault, "--root", POLICIES])
        self.assertIn("already a root", out)

    def test_a_policy_page_pulled_back_at_hand_over_is_named_a_policy(self):
        from wikisync import pull as pull_mod
        self.assertEqual(pull_mod.family_from_folders(["Company-Policies", "Assets", "Whole company"]), "policy")

    def test_add_root_refuses_a_folder_inside_a_root(self):
        self.write("99_Meta/structure-doctrine.md", DOCTRINE5.replace("`03_SOP/`", "`03_SOP/`, `Deliver/`"))
        code, out, err = self.run_cli(["add-root", self.vault, "--root", SOP + "/Deliver"])
        self.assertEqual(code, 1)
        self.assertIn("hold each other", err)
