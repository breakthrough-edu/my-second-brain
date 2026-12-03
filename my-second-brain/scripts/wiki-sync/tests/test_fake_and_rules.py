"""The fake provider's permission and move hooks, the audience rules, the
reverse converter, and one real CLI process against a persisted fake wiki."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from wikisync import audience
from wikisync.convert import convert_note
from wikisync.manifest import Manifest
from wikisync.providers import ProviderError
from wikisync.providers.fake import FakeProvider
from wikisync import pull

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "wikisync.py")


def fake(dir=None):
    m = Manifest()
    m.base_url = "https://example.larksuite.com"
    return FakeProvider(m, log=lambda msg: None, dir=dir)


class FakeHooksTest(unittest.TestCase):

    def test_new_nodes_are_born_open_to_the_organization(self):
        f = fake()
        parent = f.create_node("Parent")["node_token"]
        f.close_link_sharing(parent)
        child = f.create_node("Child", parent)["node_token"]
        self.assertEqual(f.read_link_sharing(parent), "closed")
        # Lark's default, whatever the parent says (seen on a real tenant).
        self.assertEqual(f.read_link_sharing(child), "tenant_readable")

    def test_after_transfer_the_author_keeps_edit_and_loses_sharing(self):
        f = fake()
        t = f.create_node("Page")["node_token"]
        f.transfer_owner(t, "ou_founder")
        self.assertEqual(f.resolve(t)["owner"], "ou_founder")
        f.overwrite(t, None, "<p>still editable</p>")
        f.rename(t, None, "Renamed")
        for call in (lambda: f.read_link_sharing(t), lambda: f.close_link_sharing(t),
                     lambda: f.transfer_owner(t, "ou_other")):
            with self.assertRaises(ProviderError) as ctx:
                call()
            self.assertTrue(ctx.exception.denied)
            self.assertFalse(ctx.exception.fatal)

    def test_view_only_and_no_access(self):
        f = fake()
        v = f.seed_node("Viewable", owner="ou_founder", self_perm="view", content="<p>x</p>")
        n = f.seed_node("Hidden", owner="ou_founder", self_perm="none")
        self.assertEqual(f.read_back(v, None), "<p>x</p>")
        with self.assertRaises(ProviderError):
            f.overwrite(v, None, "<p>y</p>")
        with self.assertRaises(ProviderError) as ctx:
            f.resolve(n)
        self.assertTrue(ctx.exception.denied)

    def test_move_keeps_the_token_and_carries_children(self):
        f = fake()
        a = f.create_node("A")["node_token"]
        b = f.create_node("B")["node_token"]
        page = f.create_node("Page", a)["node_token"]
        sub = f.create_node("Sub", page)["node_token"]
        f.move(page, b)
        self.assertEqual(f.resolve(page)["parent"], b)
        self.assertEqual(f.ancestors(sub), ["Page", "B"])
        self.assertEqual(f.children(b), [page])
        with self.assertRaises(ProviderError):
            f.move(page, sub)

    def test_app_members_are_direct_only(self):
        f = fake()
        folder = f.create_node("Folder")["node_token"]
        page = f.create_node("Page", folder)["node_token"]
        f.share_app(folder, "cli_gate", "view")
        self.assertEqual(f.app_members(page), [])
        f.share_app(page, "cli_stray", "view")
        self.assertEqual(f.app_members(page), ["cli_stray"])
        f.unshare_app(page, "cli_stray")
        self.assertEqual(f.app_members(page), [])

    def test_state_persists_owner_sharing_members_and_registry(self):
        d = tempfile.mkdtemp(prefix="wikisync-fake-")
        try:
            f = fake(d)
            t = f.create_node("Page")["node_token"]
            f.close_link_sharing(t)
            f.share_app(t, "cli_gate", "view")
            f.transfer_owner(t, "ou_founder")
            f.registry["Brain Registry"] = [{"Status": "Active"}]
            f._save_state()
            g = fake(d)
            self.assertEqual(g.nodes[t]["sharing"], "closed")
            self.assertEqual(g.nodes[t]["owner"], "ou_founder")
            self.assertEqual(g.nodes[t]["members"], {"cli_gate": "view"})
            self.assertEqual(g.registry_rows("bascn", "Brain Registry"), [{"Status": "Active"}])
            with self.assertRaises(ProviderError):
                g.registry_rows("bascn", "Staff Roster")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_the_provider_has_no_public_delete(self):
        self.assertFalse(hasattr(FakeProvider, "delete"))


class AudienceRulesTest(unittest.TestCase):

    def test_normalize(self):
        n = audience.normalize
        self.assertEqual(n(""), "Management only")
        self.assertEqual(n("  "), "Management only")
        self.assertEqual(n("everyone"), "Whole company")
        self.assertEqual(n("全公司"), "Whole company")
        self.assertEqual(n("Management"), "Management only")
        self.assertEqual(n("仅管理层"), "Management only")
        self.assertEqual(n('"Sales"'), "Sales")
        self.assertEqual(n("Customer   Service"), "Customer Service")
        for bad in ("[Sales, Ops]", "Sales|Ops", "a/b", "<x>"):
            with self.assertRaises(audience.AudienceError):
                n(bad)

    def test_audience_of_missing_key_is_management_only(self):
        self.assertEqual(audience.audience_of({}), "Management only")

    def test_widening(self):
        w = audience.is_widening
        M, W = "Management only", "Whole company"
        self.assertFalse(w(M, M))
        self.assertFalse(w("Sales", M))
        self.assertFalse(w(W, "Sales"))
        self.assertFalse(w(W, M))
        self.assertTrue(w(M, "Sales"))
        self.assertTrue(w("Sales", W))
        self.assertTrue(w("Sales", "Ops"))


class PullTest(unittest.TestCase):

    def round_trip(self, md):
        xml, _ = convert_note("---\nowner: Ali\n---\n# T\n\n" + md, "T", "", "0123456789ab",
                              today="2026-11-19")
        return pull.to_markdown(xml)

    def test_header_and_footer_are_lifted_off(self):
        header, body, losses = self.round_trip("Hello **bold** and *em* and `code`.\n")
        self.assertEqual(header, {"page_author": "Ali", "reviewed": "not yet reviewed"})
        self.assertEqual(body, "Hello **bold** and *em* and `code`.")
        self.assertEqual(losses, [])

    def test_blocks_come_back(self):
        md = ("## Steps\n\n1. one\n2. two\n\n- a\n    - nested\n\n- [x] done\n- [ ] open\n\n"
              "```python\nprint(1 < 2)\n```\n\n> quoted\n\n> [!warning] Careful\n> body\n\n"
              "| h1 | h2 |\n|---|---|\n| c1 | c2 |\n\n---\n\n[link](https://x.y/z)\n")
        _, body, _ = self.round_trip(md)
        for piece in ("## Steps", "1. one\n2. two", "- a\n    - nested", "- [x] done", "- [ ] open",
                      "```python\nprint(1 < 2)\n```", "> quoted", "> [!note]", "> **Careful**",
                      "| h1 | h2 |\n|---|---|\n| c1 | c2 |", "---", "[link](https://x.y/z)"):
            self.assertIn(piece, body)
        self.assertNotIn("fingerprint", body)

    def test_family_and_audience_from_folders(self):
        self.assertEqual(pull.family_from_folders(["Lessons", "Methodology", "Sales"]), "lesson")
        self.assertEqual(pull.family_from_folders(["Deliver", "SOP"]), "sop")
        self.assertEqual(pull.family_from_folders(["Brand-Strategy"]), pull.TO_FILL)
        self.assertEqual(pull.audience_from_folders(["SOP", "Ops", "Ali's brain"], ["Ops"]), "Ops")
        self.assertEqual(pull.audience_from_folders(["SOP", "Whole company"], []), "Whole company")
        self.assertEqual(pull.audience_from_folders(["SOP"], []), pull.TO_FILL)


class CliProcessTest(unittest.TestCase):
    """The real entry point, two processes, one persisted fake wiki."""

    def test_two_processes_share_the_fake_wiki(self):
        vault = tempfile.mkdtemp(prefix="wikisync-vault-")
        wiki = tempfile.mkdtemp(prefix="wikisync-wiki-")
        try:
            os.makedirs(os.path.join(vault, "99_Meta"))
            os.makedirs(os.path.join(vault, "04_B-Business-Wing", "03_SOP"))
            with open(os.path.join(vault, "99_Meta", "structure-doctrine.md"), "w") as fh:
                fh.write("## 4 · Laws\n\n1. **The publishable layers are for the team.** `03_SOP/`. Everything else is private by default and stays home: `02_Command-Base/`, `02_Work/`, `Clients/`, `Employees/`.\n")
            with open(os.path.join(vault, "04_B-Business-Wing", "03_SOP", "One.md"), "w") as fh:
                fh.write("---\naudience: Sales\n---\n# One\n\ntext\n")
            env = dict(os.environ, WIKISYNC_FAKE_DIR=wiki)

            def run(*argv):
                return subprocess.run([sys.executable, SCRIPT] + list(argv), env=env,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      universal_newlines=True)

            r = run("init", vault, "--provider", "fake", "--roots", "04_B-Business-Wing/03_SOP",
                    "--owner-name", "Ann", "--chief-id", "ou_founder",
                    "--base-url", "https://example.larksuite.com")
            self.assertEqual(r.returncode, 0, r.stderr)
            r = run("push", vault)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("pushed 1 (new 1, changed 0)", r.stdout)
            r = run("verify", vault)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("held 4", r.stdout)
            with open(os.path.join(wiki, "state.json")) as fh:
                state = json.load(fh)
            self.assertEqual({n["sharing"] for n in state["nodes"].values()}, {"closed"})
            self.assertEqual({n["owner"] for n in state["nodes"].values()}, {"ou_founder"})
        finally:
            shutil.rmtree(vault, ignore_errors=True)
            shutil.rmtree(wiki, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
