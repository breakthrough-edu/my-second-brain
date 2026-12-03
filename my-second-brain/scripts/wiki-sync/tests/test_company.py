"""The company layout end to end against the fake provider.

Subtree root, audience folders, link sharing closed and read back on every
node (the root first), the Lark owner moved to the Chief's account, no
index page, nothing ever deleted, the Brain Registry soft gate, share-app,
adopt with its timing, pull into the re-home folder, retire in place.
"""
import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from wikisync import manifest as manifest_mod
from wikisync.cli import main
from wikisync.convert import convert_note
from wikisync.providers.fake import FakeProvider

SOP = "04_Acme-Business-Wing/03_SOP"
METH = "04_Acme-Business-Wing/04_Methodology"
FOUNDER = "ou_founder"

DOCTRINE = ("# Doctrine\n\n## 4 · Iron laws\n\n1. **Rows stay home.**\n"
            "2. **The publishable layers are written for the team to read.** `03_SOP/` and `04_Methodology/`. Everything else is private by default and stays home: `02_Command-Base/`, `02_Work/`, `Clients/`, `Employees/`.\n")

NOTES = {
    SOP + "/Deliver/Onboarding.md": ("---\ntype: sop\nowner: Hana\naudience: Whole company\n"
                                     "last_verified: 2026-11-01\n---\n# Onboarding SOP\n\nStep one.\n"),
    SOP + "/_SOP-Guide.md": "---\ntype: guide\n---\n# How SOPs are kept\n\nThe door.\n",
    METH + "/Lessons/Pit.md": "---\ntype: lesson\naudience: Sales\n---\n# The pit\n\nNever again.\n",
    "99_Meta/structure-doctrine.md": DOCTRINE,
}


class CompanyBase(unittest.TestCase):
    founder_id = FOUNDER
    extra_init = []

    def setUp(self):
        self.vault = tempfile.mkdtemp(prefix="wikisync-vault-")
        self.wiki = tempfile.mkdtemp(prefix="wikisync-wiki-")
        for rel, text in NOTES.items():
            self.write(rel, text)
        argv = ["init", self.vault, "--provider", "fake", "--space-id", "123",
                "--base-url", "https://example.larksuite.com", "--roots", SOP + "," + METH,
                "--owner-name", "Hana Lead"]
        if self.founder_id:
            argv += ["--chief-id", self.founder_id]
        code, out, err = self.run_cli(argv + self.extra_init)
        self.assertEqual(code, 0, err)
        self.fake = FakeProvider(manifest_mod.load(self.vault), log=lambda m: None, dir=self.wiki)
        self.factory = lambda manifest, vault: self.fake

    def tearDown(self):
        shutil.rmtree(self.vault, ignore_errors=True)
        shutil.rmtree(self.wiki, ignore_errors=True)

    # [helpers]

    def write(self, rel, text):
        full = os.path.join(self.vault, *rel.split("/"))
        if not os.path.isdir(os.path.dirname(full)):
            os.makedirs(os.path.dirname(full))
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv, provider_factory=getattr(self, "factory", None))
        return code, out.getvalue(), err.getvalue()

    def push(self, *extra):
        self.fake.calls = []
        return self.run_cli(["push", self.vault] + list(extra))

    def m(self):
        return manifest_mod.load(self.vault)

    def token_of(self, title):
        found = [t for t, n in self.fake.nodes.items() if n["title"] == title]
        self.assertEqual(len(found), 1, "%r: %r" % (title, found))
        return found[0]

    def parent_title(self, token):
        return self.fake.nodes[self.fake.nodes[token]["parent"]]["title"]

    def assert_never_deleted(self):
        self.assertEqual(self.fake.calls_of("delete"), [])


class AudienceTreeTest(CompanyBase):

    def test_first_push_builds_the_tree_root_first_and_secures_every_node(self):
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 3 (new 3, changed 0), unchanged 0, removed 0 (archived 0), failed 0", out)

        # The tree: root, audience folders directly under it, mirrored folders below.
        root = self.token_of("Hana Lead's brain")
        self.assertEqual(self.fake.nodes[root]["parent"], "")
        for audience in ("Whole company", "Management only", "Sales"):
            self.assertEqual(self.fake.nodes[self.token_of(audience)]["parent"], root)
        onboarding = self.token_of("Onboarding · Onboarding SOP")
        self.assertEqual(self.fake.ancestors(onboarding),
                         ["Deliver", "SOP", "Whole company", "Hana Lead's brain"])
        self.assertEqual(self.fake.ancestors(self.token_of("How SOPs are kept")),
                         ["SOP", "Management only", "Hana Lead's brain"])
        self.assertEqual(self.fake.ancestors(self.token_of("The pit")),
                         ["Lessons", "Methodology", "Sales", "Hana Lead's brain"])

        # No company index page, nothing beyond the mirror.
        self.assertEqual(sorted(n["title"] for n in self.fake.nodes.values()), sorted([
            "Hana Lead's brain", "Whole company", "Management only", "Sales", "SOP", "SOP",
            "Deliver", "Methodology", "Lessons", "Onboarding · Onboarding SOP", "How SOPs are kept", "The pit"]))

        # The subtree root is the first node closed, before anything else is created.
        verbs = [c for c in self.fake.calls if c[0] in ("create", "close_sharing")]
        self.assertEqual(verbs[0], ("create", "Hana Lead's brain"))
        self.assertEqual(verbs[1], ("close_sharing", root))

        # Every node: link sharing closed (Lark's default was tenant_readable), the
        # Lark owner is the Chief's account, the pusher kept edit.
        for token, node in self.fake.nodes.items():
            self.assertEqual(node["sharing"], "closed", node["title"])
            self.assertEqual(node["owner"], FOUNDER, node["title"])
            self.assertEqual(node["self_perm"], "edit", node["title"])
        # Closed and read back before the transfer, for every node.
        for token in self.fake.nodes:
            seq = [c[0] for c in self.fake.calls if c[1] == token and c[0] in
                   ("close_sharing", "read_sharing", "transfer")]
            self.assertEqual(seq[-3:], ["close_sharing", "read_sharing", "transfer"], token)

        m = self.m()
        self.assertEqual(m.subtree_root, root)
        self.assertEqual((m.root.sharing, m.root.lark_owner), ("closed", "founder"))
        for node in list(m.audiences.values()) + list(m.folders.values()):
            self.assertEqual((node.sharing, node.lark_owner), ("closed", "founder"))
        for path, page in m.pages.items():
            self.assertEqual((page.sharing, page.lark_owner), ("closed", "founder"), path)
        self.assertEqual(m.pages[SOP + "/_SOP-Guide.md"].audience, "Management only")
        self.assertEqual(set(k[0] for k in m.folders), {"Whole company", "Management only", "Sales"})
        self.assert_never_deleted()

        # verify: content clean, every node held (the Chief's account owns them).
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 0, out)
        # Her login read none of their sharing, so no open count is printed.
        self.assertIn("verify: clean 3, drift 0, unreachable 0, link sharing not read on any node, held 12, "
                      "lark owner not the Chief 0", out)
        self.assertNotIn("link sharing open", out)
        self.assertIn("this verify did not check it. The Chief's weekly sharing sweep", out)

    def test_overwrite_of_a_founder_owned_page_records_held(self):
        self.push()
        self.write(SOP + "/_SOP-Guide.md", "---\ntype: guide\n---\n# How SOPs are kept\n\nRevised.\n")
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        self.assertIn("pushed 1 (new 0, changed 1)", out)
        token = self.token_of("How SOPs are kept")
        self.assertIn("Revised.", self.fake.nodes[token]["content"])
        # The page author can no longer read or change its sharing: no refused call is made.
        self.assertEqual(self.fake.calls_of("close_sharing"), [])
        self.assertEqual(self.fake.calls_of("transfer"), [])
        self.assertEqual(self.m().pages[SOP + "/_SOP-Guide.md"].sharing, "held")

    def test_a_sharing_close_that_did_not_hold_fails_the_page(self):
        self.fake.ignore_sharing_patch = True
        code, out, err = self.push("--only", SOP + "/_SOP-Guide.md")
        self.assertEqual(code, 2, out)
        self.assertIn("failed", out)
        self.assertIn("link sharing read back as 'tenant_readable'", err)
        # Not recorded as pushed, so the next push tries again; not transferred
        # while open; never deleted.
        page = self.m().pages[SOP + "/_SOP-Guide.md"]
        self.assertEqual(page.fingerprint, "")
        token = page.node_token
        self.assertEqual(self.fake.nodes[token]["owner"], "ou_fake_self")
        self.assert_never_deleted()
        self.fake.ignore_sharing_patch = False
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        for node in self.fake.nodes.values():
            self.assertEqual(node["sharing"], "closed", node["title"])
            self.assertEqual(node["owner"], FOUNDER, node["title"])
        self.assertEqual(self.m().pages[SOP + "/_SOP-Guide.md"].node_token, token)

    def test_an_owner_that_does_not_read_back_fails_the_page(self):
        self.fake.hide_owner = True
        code, out, err = self.push("--only", METH + "/Lessons/Pit.md")
        self.assertEqual(code, 2, out)
        self.assertIn("Lark owner read back as 'nothing'", err)
        self.assertEqual(self.m().pages[METH + "/Lessons/Pit.md"].fingerprint, "")

    def test_audience_change_moves_the_node_and_resets_its_app_shares(self):
        self.push()
        pit = self.token_of("The pit")
        self.fake.nodes[pit]["members"]["cli_stray"] = "view"
        code, out, _ = self.run_cli(["share-app", self.vault, "--app-id", "cli_mgmtgate",
                                     "--on", "Management only"])
        self.assertEqual(code, 0, out)
        self.write(METH + "/Lessons/Pit.md",
                   "---\ntype: lesson\naudience: management\n---\n# The pit\n\nNever again.\n")
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.token_of("The pit"), pit)
        self.assertEqual(self.fake.ancestors(pit),
                         ["Lessons", "Methodology", "Management only", "Hana Lead's brain"])
        self.assertEqual(self.fake.nodes[pit]["members"], {})
        mgmt = self.token_of("Management only")
        self.assertEqual(self.fake.nodes[mgmt]["members"], {"cli_mgmtgate": "view"})
        self.assertEqual(self.m().pages[METH + "/Lessons/Pit.md"].audience, "Management only")

    def test_removed_note_is_archived_out_of_the_audience_folders_never_deleted(self):
        self.push()
        pit = self.token_of("The pit")
        os.remove(os.path.join(self.vault, *(METH + "/Lessons/Pit.md").split("/")))
        code, out, _ = self.push()
        self.assertIn("removed 1 (archived 0)", out)
        self.assertEqual(self.fake.ancestors(pit)[0], "Lessons")
        code, out, _ = self.push("--archive-removed")
        self.assertEqual(code, 0, out)
        self.assertIn("removed 1 (archived 1)", out)
        self.assertEqual(self.fake.ancestors(pit), ["Archive", "Hana Lead's brain"])
        self.assertEqual(self.fake.nodes[pit]["title"], "Archived · The pit")
        self.assertEqual(self.fake.nodes[self.token_of("Archive")]["members"], {})
        self.assertIn(METH + "/Lessons/Pit.md", self.m().archived)
        self.assert_never_deleted()
        # verify still checks the archived page's sharing.
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 0, out)

    def test_a_bad_audience_fails_that_page_only(self):
        self.write(SOP + "/Deliver/Bad.md", "---\ntype: sop\naudience: [Sales, Ops]\n---\n# Bad\n\nx\n")
        code, out, err = self.push()
        self.assertEqual(code, 2, out)
        self.assertIn("pushed 3 (new 3, changed 0)", out)
        self.assertIn("failed    " + SOP + "/Deliver/Bad.md", out)
        self.assertIn("one value, not a list", err)
        self.write(SOP + "/Deliver/Bad.md", "---\ntype: sop\naudience: Archive\n---\n# Bad\n\nx\n")
        code, out, err = self.push()
        self.assertEqual(code, 2, out)
        self.assertIn("archive folder's name", err)

    def test_dry_run_touches_nothing(self):
        code, out, _ = self.push("--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("dry run: pushed 3 (new 3, changed 0)", out)
        self.assertEqual(self.fake.calls, [])
        self.assertEqual(self.fake.nodes, {})


class SoloFounderTest(CompanyBase):
    """The Chief's own brain: no transfer target; sharing is readable, so verify sees it."""
    founder_id = ""

    def test_founder_keeps_owner_and_verify_catches_reopened_sharing(self):
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fake.calls_of("transfer"), [])
        for node in self.fake.nodes.values():
            self.assertEqual((node["sharing"], node["owner"]), ("closed", "ou_fake_self"))
        self.assertEqual(self.m().pages[SOP + "/_SOP-Guide.md"].lark_owner, "self")
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 0, out)
        self.assertIn("link sharing open 0, held 0", out)
        # Someone opens one page and one folder to the organization.
        self.fake.nodes[self.token_of("The pit")]["sharing"] = "tenant_readable"
        self.fake.nodes[self.token_of("Sales")]["sharing"] = "tenant_editable"
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 2, out)
        self.assertIn("link sharing open 2", out)
        self.assertIn("sharing     " + METH + "/Lessons/Pit.md is tenant_readable, not closed", out)
        # The next overwrite closes the page again, and reads it back.
        self.write(METH + "/Lessons/Pit.md", "---\ntype: lesson\naudience: Sales\n---\n# The pit\n\nAgain.\n")
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fake.nodes[self.token_of("The pit")]["sharing"], "closed")


class GivenRootTest(CompanyBase):
    """A Lead's subtree root made by the Chief: owned by the Chief, Lead has edit."""

    def setUp(self):
        CompanyBase.setUp(self)
        self.root = self.fake.seed_node("Hana's brain", owner=FOUNDER, self_perm="edit",
                                        sharing="tenant_readable")
        m = self.m()
        m.subtree_root = self.root
        manifest_mod.save(m, self.vault)
        self.fake.manifest = m

    def test_given_root_is_used_and_recorded_held(self):
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.fake.nodes[self.token_of("Sales")]["parent"], self.root)
        self.assertNotIn("Hana Lead's brain", [n["title"] for n in self.fake.nodes.values()])
        m = self.m()
        self.assertEqual((m.root.sharing, m.root.lark_owner), ("held", "founder"))
        # The Chief made it and owns it: the page author could not close it,
        # so verify says held, and the Chief's own read decides (the auditor).
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 0, out)


class RegistryGateTest(CompanyBase):
    extra_init = ["--registry-base", "bascnREG"]

    def setUp(self):
        CompanyBase.setUp(self)
        self.root = self.fake.seed_node("Hana's brain", owner=FOUNDER, self_perm="edit")
        m = self.m()
        m.subtree_root = self.root
        manifest_mod.save(m, self.vault)
        self.fake.manifest = m

    def rows(self, status):
        self.fake.registry["Brain Registry"] = [
            {"Brain": "Somebody", "Subtree root": "https://example.larksuite.com/wiki/other",
             "Status": "Left"},
            {"Brain": "Hana", "Subtree root": [{"text": "root", "link":
                                               "https://example.larksuite.com/wiki/" + self.root}],
             "Status": status},
        ]

    def test_left_stops_the_push_before_any_write(self):
        self.rows("Left")
        code, out, err = self.push()
        self.assertEqual(code, 6, out + err)
        self.assertIn("Brain Registry marks this brain Left", err)
        self.assertEqual([c for c in self.fake.calls if c[0] != "read_back"], [])
        self.assertEqual(self.m().pages, {})

    def test_active_pushes(self):
        self.rows("Active")
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)

    def test_an_unreadable_registry_is_soft(self):
        code, out, err = self.push()
        self.assertEqual(code, 0, out)
        self.assertIn("could not read Brain Registry, pushing anyway", err)

    def test_no_row_for_this_root_is_soft(self):
        self.fake.registry["Brain Registry"] = []
        code, out, err = self.push()
        self.assertEqual(code, 0, out)
        self.assertIn("no Brain Registry row names this subtree root", err)


class ShareAppTest(CompanyBase):

    def test_share_root_and_audience_and_refusals(self):
        code, out, _ = self.run_cli(["share-app", self.vault, "--app-id", "cli_auditor", "--on", "root"])
        self.assertEqual(code, 0, out)
        code, out, _ = self.run_cli(["share-app", self.vault, "--app-id", "cli_salesgate",
                                     "--on", "Sales"])
        self.assertEqual(code, 0, out)
        m = self.m()
        self.assertEqual(m.app_shares, {("<subtree root>", "cli_auditor"): "view",
                                        ("Sales", "cli_salesgate"): "view"})
        self.assertEqual(self.fake.nodes[m.subtree_root]["members"], {"cli_auditor": "view"})
        self.assertEqual(self.fake.nodes[m.audiences["Sales"].node_token]["members"],
                         {"cli_salesgate": "view"})
        # The new audience folder was closed before anything else happened to it.
        self.assertEqual(self.fake.nodes[m.audiences["Sales"].node_token]["sharing"], "closed")
        code, _, err = self.run_cli(["share-app", self.vault, "--app-id", "secret-abc", "--on", "root"])
        self.assertEqual(code, 1)
        self.assertIn("never a secret", err)
        code, _, err = self.run_cli(["share-app", self.vault, "--app-id", "cli_x", "--on", "Archive"])
        self.assertEqual(code, 1)

    def test_a_refused_share_is_reported(self):
        self.push()
        self.fake.share_needs_owner = True
        code, out, err = self.run_cli(["share-app", self.vault, "--app-id", "cli_late", "--on", "Sales"])
        self.assertEqual(code, 2, out + err)
        self.assertNotIn(("Sales", "cli_late"), self.m().app_shares)


class HandoverTest(CompanyBase):
    """A leaver's frozen subtree; the successor adopts, pulls and retires pages."""

    def setUp(self):
        CompanyBase.setUp(self)
        self.push()
        f = self.fake
        self.leaver_root = f.seed_node("Ali's brain", owner=FOUNDER, self_perm="view")
        self.leaver_sales = f.seed_node("Sales", self.leaver_root, owner=FOUNDER, self_perm="view")
        self.leaver_sop = f.seed_node("SOP", self.leaver_sales, owner=FOUNDER, self_perm="view")
        old_xml, _ = convert_note("---\nowner: Ali\nlast_verified: 2026-09-01\n---\n# Quote SOP\n\n"
                                  "1. Ask for the brief.\n2. Price it.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n",
                                  "Quote SOP", "Ali", "abcdefabcdef", today="2026-09-02")
        self.old = f.seed_node("Quote SOP", self.leaver_sop, owner=FOUNDER, self_perm="edit",
                               content=old_xml)
        f.nodes[self.old]["members"]["cli_oldgate"] = "view"
        self.run_cli(["share-app", self.vault, "--app-id", "cli_salesgate", "--on", "Sales"])
        self.run_cli(["share-app", self.vault, "--app-id", "cli_auditor", "--on", "root"])

    def note(self, audience="Sales", name="Quote.md", body="Ask, price, send."):
        self.write(SOP + "/" + name,
                   "---\ntype: sop\nowner: Hana\naudience: %s\n---\n# Quote SOP\n\n%s\n" % (audience, body))

    def test_adopt_queues_and_the_next_push_moves_in_place(self):
        self.note()
        code, out, err = self.run_cli(["adopt", self.vault, "--node",
                                       "https://example.larksuite.com/wiki/" + self.old,
                                       "--as", SOP + "/Quote.md", "--from", "Ali"])
        self.assertEqual(code, 0, out + err)
        self.assertIn("moves into your subtree at your next closeout push", out)
        # Queued only: still frozen where it was.
        self.assertEqual(self.fake.nodes[self.old]["parent"], self.leaver_sop)
        claim = self.m().adopting[SOP + "/Quote.md"]
        self.assertEqual((claim.node_token, claim.came_from, claim.was_audience),
                         (self.old, "Ali", "Sales"))
        code, out, _ = self.run_cli(["plan", self.vault])
        self.assertIn("plan: new 0, changed 0, unchanged 3, removed 0, adopting 1", out)

        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("adopted 1 (waiting 0)", out)
        # Same node, same address, now under the successor's Sales/SOP.
        self.assertIn(self.old, self.fake.nodes)
        self.assertEqual(self.fake.ancestors(self.old), ["SOP", "Sales", "Hana Lead's brain"])
        page = self.m().pages[SOP + "/Quote.md"]
        self.assertEqual(page.node_token, self.old)
        self.assertEqual(page.url, "https://example.larksuite.com/wiki/" + self.old)
        self.assertEqual(page.lark_owner, "founder")
        self.assertEqual(page.sharing, "held")
        self.assertNotIn(SOP + "/Quote.md", self.m().adopting)
        # App shares reset: the leaver-era app on the page is gone, the
        # audience folder's and root's recorded shares are applied again.
        self.assertEqual(self.fake.nodes[self.old]["members"], {})
        self.assertIn(("unshare_app", self.old), self.fake.calls)
        sales = self.m().audiences["Sales"].node_token
        self.assertEqual(self.fake.nodes[sales]["members"], {"cli_salesgate": "view"})
        # The successor's note is now the page.
        self.assertIn("Ask, price, send.", self.fake.nodes[self.old]["content"])
        self.assertIn("fingerprint " + page.fingerprint, self.fake.nodes[self.old]["content"])
        self.assert_never_deleted()
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 0, out)

    def test_adopt_refuses_until_the_note_is_in_a_layer(self):
        code, _, err = self.run_cli(["adopt", self.vault, "--node", self.old, "--as", SOP + "/Quote.md"])
        self.assertEqual(code, 1)
        self.assertIn("approved into your layer", err)
        self.write("00_Inbox/re-home/Quote.md", "# Quote SOP\n")
        code, _, err = self.run_cli(["adopt", self.vault, "--node", self.old,
                                     "--as", "00_Inbox/re-home/Quote.md"])
        self.assertEqual(code, 1)

    def test_widening_needs_the_founders_yes(self):
        self.note(audience="Whole company")
        code, _, err = self.run_cli(["adopt", self.vault, "--node", self.old, "--as", SOP + "/Quote.md"])
        self.assertEqual(code, 1)
        self.assertIn("needs the Chief's yes.", err)
        self.assertEqual(self.m().adopting, {})
        # Narrowing needs nobody.
        self.note(audience="Management only")
        code, out, err = self.run_cli(["adopt", self.vault, "--node", self.old, "--as", SOP + "/Quote.md"])
        self.assertEqual(code, 0, err)
        # Widening the note after queueing is caught at the push.
        self.note(audience="Whole company")
        code, out, err = self.push()
        self.assertEqual(code, 2, out)
        self.assertIn("widening needs the Chief's yes", err)
        self.assertEqual(self.fake.nodes[self.old]["parent"], self.leaver_sop)

    def test_widening_with_the_founders_yes(self):
        self.note(audience="Whole company")
        code, _, err = self.run_cli(["adopt", self.vault, "--node", self.old, "--as", SOP + "/Quote.md",
                                     "--chief-approved-widening"])
        self.assertEqual(code, 0, err)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.fake.ancestors(self.old), ["SOP", "Whole company", "Hana Lead's brain"])

    def test_a_parent_moves_only_after_every_page_under_it_is_routed(self):
        child = self.fake.seed_node("Quote SOP, rush jobs", self.old, owner=FOUNDER, self_perm="edit",
                                    content="<p>rush</p>")
        self.note()
        self.run_cli(["adopt", self.vault, "--node", self.old, "--as", SOP + "/Quote.md"])
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("adopted 0 (waiting 1)", out)
        self.assertIn("a parent moves last", err)
        self.assertEqual(self.fake.nodes[self.old]["parent"], self.leaver_sop)
        # Route the child: it moves out on the next push, then the parent can move.
        self.note(name="Rush.md", body="Rush jobs.")
        code, _, err = self.run_cli(["adopt", self.vault, "--node", child, "--as", SOP + "/Rush.md"])
        self.assertEqual(code, 0, err)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.fake.ancestors(child)[:2], ["SOP", "Sales"])
        self.assertEqual(self.m().pages[SOP + "/Rush.md"].node_token, child)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.fake.ancestors(self.old), ["SOP", "Sales", "Hana Lead's brain"])
        self.assertEqual(self.m().adopting, {})

    def test_pull_writes_a_rehome_draft_and_nothing_else(self):
        before = self.m().render()
        code, out, err = self.run_cli(["pull", self.vault, "--node", self.old])
        self.assertEqual(code, 0, out + err)
        path = os.path.join(self.vault, "00_Inbox", "re-home", "Quote SOP.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("type: sop\n", text)
        self.assertIn("audience: Sales\n", text)
        self.assertIn("received_from: Ali\n", text)
        self.assertIn("last_verified: 2026-09-01\n", text)
        self.assertIn('owner: "TO FILL"\n', text)
        self.assertIn('source_wiki: "https://example.larksuite.com/wiki/%s"' % self.old, text)
        self.assertIn("1. Ask for the brief.\n2. Price it.", text)
        self.assertIn("| a | b |\n|---|---|\n| 1 | 2 |", text)
        self.assertIn("Inherited, not yet reviewed.", text)
        self.assertNotIn("fingerprint", text)
        self.assertNotIn("Page author:", text)
        self.assertEqual(self.m().render(), before)
        self.assertEqual(self.fake.nodes[self.old]["parent"], self.leaver_sop)
        code, _, err = self.run_cli(["pull", self.vault, "--node", self.old])
        self.assertEqual(code, 1)
        self.assertIn("already pulled", err)

    def test_retire_archives_in_place_never_deletes(self):
        code, out, err = self.run_cli(["retire", self.vault, "--node", self.old])
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.fake.nodes[self.old]["parent"], self.leaver_sop)
        self.assertEqual(self.fake.nodes[self.old]["title"], "Archived · Quote SOP")
        self.assertIn("Retired ", self.fake.nodes[self.old]["content"])
        self.assertIn("Ask for the brief.", self.fake.nodes[self.old]["content"])
        self.assertEqual(self.fake.nodes[self.old]["members"], {})
        self.assertIn("retired/" + self.old, self.m().archived)
        self.assert_never_deleted()
        own = self.m().pages[SOP + "/_SOP-Guide.md"].node_token
        code, _, err = self.run_cli(["retire", self.vault, "--node", own])
        self.assertEqual(code, 1)
        self.assertIn("belongs to this brain", err)


class FlatLayoutRefusals(CompanyBase):
    extra_init = ["--layout", "flat"]

    def test_company_verbs_need_the_audience_layout(self):
        self.write(SOP + "/Quote.md", "# Quote\n")
        code, _, err = self.run_cli(["adopt", self.vault, "--node", "x", "--as", SOP + "/Quote.md"])
        self.assertEqual(code, 1)
        code, _, err = self.run_cli(["share-app", self.vault, "--app-id", "cli_a", "--on", "root"])
        self.assertEqual(code, 1)

    def test_flat_still_closes_sharing_and_transfers(self):
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        for node in self.fake.nodes.values():
            self.assertEqual((node["sharing"], node["owner"]), ("closed", FOUNDER))
        self.assertEqual(self.fake.nodes[self.token_of("SOP")]["parent"], "")

    def test_flat_init_refuses_subtree_flags(self):
        code, _, err = self.run_cli(["init", self.vault, "--provider", "fake", "--force",
                                     "--layout", "flat", "--subtree-root", "wikX"])
        self.assertEqual(code, 1)


class DeniedSharingTest(CompanyBase):
    """A denied link-sharing read is "held" only when the Chief's account owns the node."""

    def given_root(self, owner):
        root = self.fake.seed_node("Hana's brain", owner=owner, self_perm="edit",
                                   sharing="tenant_readable")
        m = self.m()
        m.subtree_root = root
        manifest_mod.save(m, self.vault)
        self.fake.manifest = m
        return root

    def test_push_denied_and_founder_owned_is_held(self):
        root = self.given_root(FOUNDER)
        code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertEqual((self.m().root.sharing, self.m().root.lark_owner), ("held", "founder"))
        self.assertIn("held by the Chief's account", err)
        self.assertEqual(self.fake.nodes[self.token_of("Sales")]["parent"], root)

    def test_push_denied_and_not_founder_owned_fails(self):
        self.given_root("ou_somebody_else")
        code, out, err = self.push()
        self.assertEqual(code, 2, out + err)
        self.assertIn("failed    the subtree root", out)
        self.assertIn("denied, and the Lark owner is 'ou_somebody_else', not the Chief", err)
        root = self.m().root
        self.assertNotEqual(root.sharing, "held")
        self.assertNotEqual(root.lark_owner, "founder")
        # Retried, and failed again, at the start of the next push (resecure).
        code, out, err = self.push()
        self.assertEqual(code, 2, out + err)
        self.assertIn("subtree root", out)
        self.assertIn("not the Chief", err)

    def test_push_denied_with_no_founder_configured_fails(self):
        m = self.m()
        m.founder_open_id = ""
        manifest_mod.save(m, self.vault)
        self.given_root(FOUNDER)
        code, out, err = self.push()
        self.assertEqual(code, 2, out + err)
        self.assertIn("not the Chief", err)

    def test_verify_denied_page_held_only_when_founder_owned(self):
        code, out, _ = self.push()
        self.assertEqual(code, 0, out)
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 0, out)
        self.assertNotIn("link sharing unreadable", out)
        # The page's owner is no longer the Chief: the author is still refused
        # its sharing, and that is now a failure, not held.
        pit = self.token_of("The pit")
        self.fake.nodes[pit]["owner"] = "ou_somebody_else"
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 2, out)
        self.assertIn("held 11, lark owner not the Chief 1, link sharing unreadable 1", out)
        self.assertIn("sharing     " + METH + "/Lessons/Pit.md cannot be read by you", out)

    def test_verify_denied_folder_with_unreadable_owner_fails(self):
        self.push()
        sales = self.token_of("Sales")
        self.fake.hide_owner = True
        code, out, _ = self.run_cli(["verify", self.vault])
        self.assertEqual(code, 2, out)
        self.assertIn("link sharing unreadable 12", out)
        self.assertIn("audience folder> Sales cannot be read by you", out)
        self.assertIn(sales, self.fake.nodes)


if __name__ == "__main__":
    unittest.main()
