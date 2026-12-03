"""The Lark adapter's profile and the subtree root's address.

A fake lark-cli records every argv it is called with and answers in
lark-cli 1.0.97's envelope, so these run offline. The refusal texts and
answer shapes are the ones recorded on a real Lark tenant.
"""
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout

from wikisync import manifest as manifest_mod
from wikisync.cli import main, node_token_of
from wikisync.providers import ProviderError
from wikisync.providers.lark import LarkProvider, missing_scopes

DOCTRINE = ("# Doctrine\n\n## 4 · Iron laws\n\n1. **Rows stay home.**\n"
            "2. **The publishable layers are written for the team to read.** `03_SOP/`. Everything else is private by default and stays home: `02_Command-Base/`, `02_Work/`, `Clients/`, `Employees/`.\n")
SOP = "04_Acme-Business-Wing/03_SOP"
ROOT = "wikcnFAKEzzzzzzzzzzzzzzzzzz"
ROOT_URL = "https://example.larksuite.com/wiki/" + ROOT
WRAPPED = "[%s](%s)" % (ROOT_URL, ROOT_URL)

FAKE = textwrap.dedent('''\
    #!%s
    import json, os, sys
    with open(os.environ["FAKE_LARK_LOG"], "a") as fh:
        fh.write(json.dumps(sys.argv[1:]) + "\\n")
    mode = os.environ.get("FAKE_LARK_MODE", "ok")
    if mode == "scope":
        sys.stderr.write(json.dumps({"ok": False, "identity": "user", "error": {
            "type": "permission", "code": 99991679,
            "message": "unauthorized: user authorization does not cover the required scope(s): "
                       "drive:drive:readonly, wiki:wiki"}}))
        sys.exit(1)
    print(json.dumps({"ok": True, "identity": "user", "data": {"node": {
        "node_token": "%s", "title": "Root", "obj_type": "docx"}}}))
    ''') % (sys.executable, ROOT)


class LarkProfileTests(unittest.TestCase):
    def setUp(self):
        self.vault = tempfile.mkdtemp(prefix="wikisync-vault-")
        self.bin_dir = tempfile.mkdtemp(prefix="wikisync-fakelark-")
        os.makedirs(os.path.join(self.vault, "99_Meta"))
        os.makedirs(os.path.join(self.vault, SOP))
        with open(os.path.join(self.vault, "99_Meta", "structure-doctrine.md"), "w") as fh:
            fh.write(DOCTRINE)
        self.bin = os.path.join(self.bin_dir, "lark-cli")
        with open(self.bin, "w") as fh:
            fh.write(FAKE)
        os.chmod(self.bin, os.stat(self.bin).st_mode | stat.S_IEXEC)
        self.log = os.path.join(self.bin_dir, "calls.jsonl")
        os.environ["FAKE_LARK_LOG"] = self.log
        os.environ["FAKE_LARK_MODE"] = "ok"

    def tearDown(self):
        shutil.rmtree(self.vault, ignore_errors=True)
        shutil.rmtree(self.bin_dir, ignore_errors=True)
        os.environ.pop("FAKE_LARK_LOG", None)
        os.environ.pop("FAKE_LARK_MODE", None)

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def init(self, *extra):
        return self.run_cli(["init", self.vault, "--provider", "lark", "--space-id", "7709",
                             "--base-url", "https://example.larksuite.com", "--roots", SOP,
                             "--owner-name", "Siew Ling", "--lark-bin", self.bin] + list(extra))

    def calls(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as fh:
            return [json.loads(line) for line in fh if line.strip()]

    # The profile

    def test_init_without_profile_is_refused(self):
        code, _, err = self.init()
        self.assertEqual(code, 1)
        self.assertIn("--profile", err)
        self.assertFalse(os.path.exists(manifest_mod.manifest_path(self.vault)))

    def test_init_records_profile_and_every_call_carries_it(self):
        code, _, err = self.init("--profile", "acme-ops")
        self.assertEqual(code, 0, err)
        m = manifest_mod.load(self.vault)
        self.assertEqual(m.lark_profile, "acme-ops")
        back = manifest_mod.Manifest.parse(m.render())
        self.assertEqual(back.lark_profile, "acme-ops")
        LarkProvider(m, log=lambda _m: None).resolve(ROOT)
        calls = self.calls()
        self.assertTrue(calls)
        for argv in calls:
            i = argv.index("--profile")
            self.assertEqual(argv[i + 1], "acme-ops", argv)

    def test_manifest_without_profile_refuses_before_any_call(self):
        m = manifest_mod.Manifest()
        m.lark_bin = self.bin
        with self.assertRaises(ProviderError) as ctx:
            LarkProvider(m, log=lambda _m: None).resolve(ROOT)
        self.assertTrue(ctx.exception.fatal)
        self.assertIn("set-profile", str(ctx.exception))
        self.assertEqual(self.calls(), [])

    def test_set_profile_records_once_and_never_switches(self):
        manifest_mod.save(manifest_mod.Manifest(), self.vault)
        code, out, err = self.run_cli(["set-profile", self.vault, "--profile", "acme"])
        self.assertEqual(code, 0, err)
        self.assertEqual(manifest_mod.load(self.vault).lark_profile, "acme")
        code, _, err = self.run_cli(["set-profile", self.vault, "--profile", "other-co"])
        self.assertEqual(code, 1)
        self.assertEqual(manifest_mod.load(self.vault).lark_profile, "acme")

    # A missing scope names itself and an additive login

    def test_missing_scope_names_the_scope_and_an_additive_login(self):
        self.init("--profile", "acme")
        os.environ["FAKE_LARK_MODE"] = "scope"
        with self.assertRaises(ProviderError) as ctx:
            LarkProvider(manifest_mod.load(self.vault), log=lambda _m: None).resolve(ROOT)
        text = str(ctx.exception)
        self.assertIn("required scope(s): drive:drive:readonly, wiki:wiki", text)  # Lark's own words kept
        # The login's whole line, never the missing scopes alone
        # (the Chief's whole line: the company scopes, then the Remote Port's reads)
        self.assertIn("--recommend --scope \"drive:drive:readonly wiki:wiki contact:contact.base:readonly "
                      "im:message.p2p_msg:get_as_user", text)
        self.assertNotIn("--scope \"drive:drive:readonly wiki:wiki\"", text)
        self.assertIn("--profile acme", text)
        self.assertNotIn("once Lark answers", text)
        self.assertEqual(missing_scopes("token is invalid"), [])

    # The subtree root's address

    def test_subtree_root_accepts_url_token_or_wrapped_url(self):
        for given in (ROOT, ROOT_URL, WRAPPED, ROOT_URL + "?from=wiki"):
            self.assertEqual(node_token_of(given), ROOT, given)
        code, _, err = self.init("--profile", "acme", "--subtree-root", WRAPPED)
        self.assertEqual(code, 0, err)
        self.assertEqual(manifest_mod.load(self.vault).subtree_root, ROOT)

    def test_subtree_root_refuses_anything_else(self):
        for given in ("https://x.larksuite.com/docx/" + ROOT, "the root", "[a](b c)"):
            code, _, err = self.init("--profile", "acme", "--subtree-root", given, "--force")
            self.assertEqual(code, 1, given)
            self.assertIn("--subtree-root takes", err)
            self.assertFalse(os.path.exists(manifest_mod.manifest_path(self.vault)))


if __name__ == "__main__":
    unittest.main()
