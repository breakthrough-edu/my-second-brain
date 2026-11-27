"""Only one computer pushes the wiki: push_machine in the manifest.

A vault kept on two computers (Obsidian Sync) would push twice from two copies of the
manifest and make wiki pages nobody can remove. The first good push records this
computer's name; a push from any other computer prints one line and pushes nothing.
"""
from unittest import mock

from wikisync import cli
from wikisync import manifest as manifest_mod

from tests.test_company import CompanyBase, SOP


class PushMachineTest(CompanyBase):

    def on(self, name):
        return mock.patch.object(cli, "this_computer", return_value=name)

    def test_first_good_push_records_this_computer(self):
        with self.on("Office-Desktop"):
            code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.m().push_machine, "Office-Desktop")

    def test_dry_run_records_nothing(self):
        with self.on("Office-Desktop"):
            self.assertEqual(self.push("--dry-run")[0], 0)
        self.assertEqual(self.m().push_machine, "")

    def test_other_computer_pushes_nothing_and_says_so(self):
        with self.on("Office-Desktop"):
            self.assertEqual(self.push()[0], 0)
        self.write(SOP + "/Deliver/Onboarding.md", "---\ntype: sop\naudience: Whole company\n---\n# Onboarding SOP\n\nTwo.\n")
        for extra in ([], ["--if-due", "0"]):
            with self.on("Travel-Laptop"):
                code, out, err = self.push(*extra)
            self.assertEqual(code, 0, out + err)
            self.assertEqual(len(out.strip().splitlines()), 1, out)
            self.assertIn("Office-Desktop", out)
            self.assertIn("Travel-Laptop", out)
            self.assertIn("push_machine:", out)
            self.assertEqual(self.fake.calls, [])
        self.assertEqual(self.m().push_machine, "Office-Desktop")

    def test_same_computer_keeps_pushing(self):
        with self.on("Office-Desktop"):
            self.assertEqual(self.push()[0], 0)
            self.write(SOP + "/Deliver/Onboarding.md", "---\ntype: sop\naudience: Whole company\n---\n# Onboarding SOP\n\nTwo.\n")
            code, out, err = self.push()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pushed 1 (new 0, changed 1)", out)

    def test_key_round_trips_through_the_manifest(self):
        m = self.m()
        m.push_machine = "Office-Desktop"
        manifest_mod.save(m, self.vault)
        with open(manifest_mod.manifest_path(self.vault), encoding="utf-8") as fh:
            self.assertIn("\npush_machine: Office-Desktop\n", fh.read())
        self.assertEqual(self.m().push_machine, "Office-Desktop")
