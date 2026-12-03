"""The root fence: a root reaches the manifest only when the vault's own
publishable-layers law names its layer before the private list.

Before v5.3.1, add-root searched the whole law for the room's name, so a room the
law keeps home (Employees, Clients, Vendors, Company-Docs, 02_Work) passed because
the private list names it; init --roots checked nothing at all.
"""
import os
import shutil
import tempfile
import unittest

from wikisync import manifest as manifest_mod
from wikisync.law import LawUnreadable, find_law, layer_lists, root_refusal

from tests.test_company import CompanyBase

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "..", "..", "templates", "structure-doctrine.template.md")
WING = "04_Acme-Business-Wing"
PUBLISHABLE = [WING + "/03_SOP", WING + "/04_Methodology", WING + "/01_Assets/IT-Systems",
               WING + "/01_Assets/Company-Policies", WING + "/01_Assets/Acme-Brand-Assets"]
PRIVATE = [WING + "/01_Assets/Employees", WING + "/01_Assets/Clients", WING + "/01_Assets/Vendors",
           WING + "/01_Assets/Company-Docs", WING + "/02_Work", WING + "/01_Assets",
           WING + "/02_Work/Run/Secret/03_SOP", "02_Command-Base", "03_Personal-Wing/Employees"]
FOUR_PART = ("7. **The publishable layers are written for the team to read.** Four parts of the business wing are "
             "the company's shared knowledge: `03_SOP/`, `04_Methodology/`, `01_Assets/IT-Systems/`, and each own "
             "brand's `<Brand>-Brand-Assets/`. Everything else is private by default and stays home: "
             "`02_Command-Base/`, `02_Work/`, the personal wing, `Clients/`, `Vendors/`, `Employees/`, "
             "`Company-Docs/`. So a page in a publishable layer carries nothing private.")


def shipped_doctrine():
    with open(TEMPLATE, encoding="utf-8") as fh:
        return fh.read()


def shipped_law():
    lines = [l for l in shipped_doctrine().splitlines() if l.startswith("7. **The publishable layers")]
    assert len(lines) == 1
    return lines[0]


class ParserTest(unittest.TestCase):

    def test_the_shipped_law_lists_its_five_layers_and_none_of_its_private_rooms(self):
        publishable, private = layer_lists(shipped_law())
        self.assertEqual(publishable, ["03_SOP", "04_Methodology", "01_Assets/IT-Systems",
                                       "01_Assets/Company-Policies", "<Brand>-Brand-Assets"])
        for room in ("Employees", "Clients", "Vendors", "Company-Docs", "02_Work", "02_Command-Base"):
            self.assertIn(room, private)

    def test_the_four_part_law_before_v5_reads_four_layers(self):
        publishable, _ = layer_lists(FOUR_PART)
        self.assertEqual(len(publishable), 4)
        self.assertIsNotNone(root_refusal(WING + "/01_Assets/Company-Policies", FOUR_PART))

    def test_a_law_without_a_private_list_or_without_folders_is_unreadable(self):
        with self.assertRaises(LawUnreadable):
            layer_lists("2. **The publishable layers are for the team.** `03_SOP/` and `04_Methodology/`.")
        with self.assertRaises(LawUnreadable):
            layer_lists("2. **The publishable layers are for the team.** SOPs. Everything else stays home: `Clients/`.")

    def test_a_folder_named_on_both_sides_is_unreadable(self):
        with self.assertRaises(LawUnreadable):
            layer_lists("2. **The publishable layers.** `03_SOP/`, `Employees/`. Everything else stays home: "
                        "`Employees/`.")

    def test_every_publishable_layer_and_a_folder_inside_one_pass(self):
        law = shipped_law()
        for root in PUBLISHABLE + [WING + "/03_SOP/Sales"]:
            self.assertIsNone(root_refusal(root, law), root)

    def test_private_rooms_parents_and_lookalikes_are_refused(self):
        law = shipped_law()
        for root in PRIVATE + [".", "../x", WING + "/../" + WING + "/03_SOP"]:
            self.assertIsNotNone(root_refusal(root, law), root)
        self.assertIn("keeps Employees/ home", root_refusal(WING + "/01_Assets/Employees", law))
        self.assertIn("keeps 02_Work/ home", root_refusal(WING + "/02_Work/Run/Secret/03_SOP", law))

    def test_an_amended_law_naming_a_sixth_layer_is_honoured(self):
        law = shipped_law().replace("`01_Assets/Company-Policies/`,",
                                    "`01_Assets/Company-Policies/`, `01_Assets/Training/`,")
        self.assertIsNone(root_refusal(WING + "/01_Assets/Training", law))


class FenceBase(CompanyBase):
    """A vault connected with SOP and methodology, holding the doctrine as shipped."""

    def setUp(self):
        super().setUp()
        self.write("99_Meta/structure-doctrine.md", shipped_doctrine())
        for root in PUBLISHABLE + PRIVATE:
            if not root.startswith("."):
                os.makedirs(os.path.join(self.vault, *root.split("/")), exist_ok=True)


class AddRootFenceTest(FenceBase):

    def test_the_shipped_law_is_found(self):
        self.assertEqual(find_law(self.vault)[0], 7)

    def test_a_private_room_is_refused_and_nothing_changes(self):
        before = self.m().roots
        for root in PRIVATE:
            code, out, err = self.run_cli(["add-root", self.vault, "--root", root])
            self.assertEqual(code, 1, root + out + err)
            self.assertIn("not publishable here", err)
        self.assertEqual(self.m().roots, before)

    def test_company_policies_and_an_own_brand_are_taken(self):
        for root in (WING + "/01_Assets/Company-Policies", WING + "/01_Assets/Acme-Brand-Assets"):
            code, out, err = self.run_cli(["add-root", self.vault, "--root", root])
            self.assertEqual(code, 0, root + out + err)
            self.assertIn(root, self.m().roots)


class InitFenceTest(unittest.TestCase):

    def setUp(self):
        self.vault = tempfile.mkdtemp(prefix="wikisync-fence-")
        os.makedirs(os.path.join(self.vault, "99_Meta"))
        with open(os.path.join(self.vault, "99_Meta", "structure-doctrine.md"), "w", encoding="utf-8") as fh:
            fh.write(shipped_doctrine())
        for root in PUBLISHABLE + PRIVATE:
            os.makedirs(os.path.join(self.vault, *root.split("/")), exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.vault, ignore_errors=True)

    def init(self, roots):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from wikisync.cli import main
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["init", self.vault, "--provider", "fake", "--space-id", "1", "--roots", roots,
                         "--owner-name", "Ann", "--chief-id", "ou_founder",
                         "--base-url", "https://example.larksuite.com"])
        return code, out.getvalue(), err.getvalue()

    def manifest_written(self):
        return os.path.exists(manifest_mod.manifest_path(self.vault))

    def test_the_five_layers_connect(self):
        code, out, err = self.init(",".join(PUBLISHABLE))
        self.assertEqual(code, 0, err)
        self.assertEqual(manifest_mod.load(self.vault).roots, PUBLISHABLE)

    def test_one_private_room_among_good_roots_writes_nothing(self):
        code, out, err = self.init(",".join(PUBLISHABLE[:2] + [WING + "/01_Assets/Employees"]))
        self.assertEqual(code, 1)
        self.assertIn("keeps Employees/ home", err)
        self.assertFalse(self.manifest_written())

    def test_dot_parent_and_overlapping_roots_are_refused(self):
        for roots in (".", "../x", WING + "/03_SOP," + WING + "/03_SOP/Sales"):
            if roots.endswith("Sales"):
                os.makedirs(os.path.join(self.vault, WING, "03_SOP", "Sales"), exist_ok=True)
            code, out, err = self.init(roots)
            self.assertEqual(code, 1, roots + err)
            self.assertFalse(self.manifest_written(), roots)

    def test_a_law_that_cannot_be_read_refuses_to_connect(self):
        with open(os.path.join(self.vault, "99_Meta", "structure-doctrine.md"), "w", encoding="utf-8") as fh:
            fh.write("# Doctrine\n\n## 4 · Laws\n\n1. **The publishable layers are for the team.** SOPs.\n")
        code, out, err = self.init(PUBLISHABLE[0])
        self.assertEqual(code, 5)
        self.assertIn("cannot be read as a list of folders", err)
        self.assertFalse(self.manifest_written())


if __name__ == "__main__":
    unittest.main()
