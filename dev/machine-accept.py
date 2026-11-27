#!/usr/bin/env python3
"""
machine-accept.py - acceptance for the Chief's half of installing a machine
(HCOS build step 8; Plan U37): registry.py stamp-mirror-table,
register-machine, share-to-app and remove-machine, and the readers that must
treat a dated Machine Registry row as removed.

WHAT IT CHECKS
    Part A (no network): the schema carries 'Schedule', 'Removed on' and the
      four Mirror receipt columns; station-6.md and the schema skill's CP3
      call stamp-mirror-table; the roster's Pipe card says edit on the Data
      Hub and view on the registry; add-a-pipe.md exists, holds the v1
      company-computer sentence, and no prose in it uses an em dash or a
      double hyphen; SKILL.md routes "加一条 Pipe" to it.

    Part B (fake lark-cli, no network): every verb's happy path, rerun and
      refusals; nothing is written by a refused call; every column read
      back; a removed row keeps every other column, is left out of
      built-state, refuses a second install under its name, and a second
      remove changes nothing.

    Part S (fault sweep, no network): for each of the four verbs, one
      lark-cli call fails at every position a clean run uses, in three modes
      (blip, outage, lost). Each faulted run ends without a traceback and,
      when it stops, with a Next line or a FAIL line; a clean rerun ends
      exit 0; the fake then holds exactly what a run with no fault leaves.

    Part C (only with --state and --profile, a test org): the verbs on a
      live registry. Never run against a real company.

    $ python3 dev/machine-accept.py
    $ python3 dev/machine-accept.py --state <registry-state.json> --profile hcos-founder --table-id <Mirror tbl>

EXIT
    0 every check passed · 1 a check failed
"""
import argparse
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
SCRIPT = REG_DIR / "registry.py"
SCHEMA = REG_DIR / "registry-schema.json"
FAKE = REPO / "dev" / "fixtures" / "registry" / "fake-lark-cli.py"
NTH = REPO / "dev" / "fixtures" / "registry" / "nth-fail-lark-cli.py"
APP = "cli_a1b2c3d4e5"
PIPE = "ZZ Shop pipe"

passes, failures = [], []


def ok(name, detail=""):
    passes.append((name, detail))


def fail(name, detail):
    failures.append((name, detail))


def check(name, cond, detail_ok, detail_fail):
    (ok if cond else fail)(name, detail_ok if cond else detail_fail)


# [part A]

def part_a(schema):
    machine = [f["name"] for f in schema["registries"]["machine"]["fields"]]
    check("A1 Machine Registry has Schedule (text) and Removed on (datetime)",
          "Schedule" in machine and "Removed on" in machine
          and {f["name"]: f["lark"]["type"] for f in schema["registries"]["machine"]["fields"]}.get("Removed on") == "datetime",
          "both", str(machine))
    stamp = schema.get("mirror_table_stamp", {}).get("fields", [])
    check("A2 mirror_table_stamp is the four receipt columns",
          [f["name"] for f in stamp] == ["Source Ref", "Sync Status", "Last Synced", "Sync Note"]
          and [o["name"] for o in stamp[1]["lark"]["options"]] == ["Imported by hand", "Synced", "Error"],
          "Source Ref, Sync Status, Last Synced, Sync Note", str([f["name"] for f in stamp]))
    st6 = (MSB / "references" / "station-6.md").read_text()
    cp3 = (MSB / "skills" / "breakthrough-base-schema-design" / "references" / "plan-sheet.md").read_text()
    check("A3 Station 6 and the schema skill's CP3 call stamp-mirror-table",
          "stamp-mirror-table" in st6 and "that step makes them and nobody types them." in cp3, "both", "a text is missing")
    roster = (MSB / "scripts" / "machinery-roster" / "roster.py").read_text()
    check("A4 the roster's Pipe card: edit on the Data Hub, view on the registry",
          "the Data Hub Base, `can edit`; the registry Base, `can view`" in roster, "fixed", "old card text")
    ref = MSB / "references" / "add-a-pipe.md"
    text = ref.read_text() if ref.exists() else ""
    bad = [i for i, l in enumerate(text.splitlines(), 1)
           if "—" in l or "–" in l or re.search(r"(?<![`\w-])--(?![\w`-])", l)]
    check("A5 add-a-pipe.md: exists, says v1 runs on the Chief's own computer, clean prose",
          bool(text) and "v1 puts the Pipe on your own computer" in text and not bad,
          str(ref.relative_to(REPO)), "missing, sentence missing, or dashes on lines %s" % bad)
    kc = schema.get("pipe_keychain", {})
    import importlib.util
    spec = importlib.util.spec_from_file_location("registry", str(SCRIPT))
    reg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reg)
    wrong = {n: reg.pipe_keychain_item(schema, n)[1] for n, want in kc.get("examples", {}).items()
             if reg.pipe_keychain_item(schema, n) != (kc["service"], want)}
    check("A7 the Keychain rule lives in the schema and registry.py follows its examples",
          kc.get("service") == "breakthrough-company-os" and kc.get("examples") and not wrong,
          "%d examples" % len(kc.get("examples", {})), "missing, or misread: %s" % wrong)
    sk = (MSB / "SKILL.md").read_text()
    check("A6 SKILL.md routes 加一条 Pipe to the reference", "加一条 Pipe" in sk and "references/add-a-pipe.md" in sk,
          "trigger and pointer", "missing")
    rk = schema.get("remote_port_keychain", {})
    wrong = {n: reg.remote_port_keychain_item(schema, n)[1] for n, want in rk.get("examples", {}).items()
             if reg.remote_port_keychain_item(schema, n) != (rk["service"], want)}
    check("A8 the Remote Port Keychain rule lives in the schema and registry.py follows its examples (U39 E7)",
          rk.get("service") == "breakthrough-company-os" and rk.get("account") == "remote-port-{slug}"
          and rk.get("examples") and not wrong,
          "%d examples" % len(rk.get("examples", {})), "missing, or misread: %s" % wrong)
    name_desc = next(f["lark"]["description"] for f in schema["registries"]["machine"]["fields"] if f["name"] == "Name")
    check("A9 the Machine Registry Name description quotes U5 for a Remote Port (U39 E22)",
          "'<人名> 的 Remote Port', written in the owner's own language" in name_desc, "quoted", name_desc)
    rp = MSB / "references" / "add-a-remote-port.md"
    rtext = rp.read_text() if rp.exists() else ""
    bad = [i for i, l in enumerate((re.sub(r"`[^`]*`", "`code`", x) for x in rtext.splitlines()), 1)
           if "—" in l or "–" in l or re.search(r"(?<![`\w-])--(?![\w`-])", l)]
    check("A10 add-a-remote-port.md: exists, hands over to breakthrough-company-os, checks the marker, clean prose",
          bool(rtext) and "three-kinds-rev:" in rtext and "breakthrough-company-os" in rtext
          and "--kind \"Remote Port\"" in rtext and "im:message.reactions:read" in rtext and "lark-cli auth check" in rtext and not bad,
          str(rp.relative_to(REPO)), "missing, a part missing, or dashes on lines %s" % bad)
    check("A11 SKILL.md routes 加我的 Remote Port to the reference",
          "加我的 Remote Port" in sk and "references/add-a-remote-port.md" in sk, "trigger and pointer", "missing")
    # the Watcher (U40)
    wk = schema.get("watcher_keychain", {})
    wrong = {n: reg.watcher_keychain_item(schema, n)[1] for n, want in wk.get("examples", {}).items()
             if reg.watcher_keychain_item(schema, n) != (wk["service"], want)}
    check("A12 the Watcher Keychain rule lives in the schema, one item per computer, and registry.py follows its examples (U40 (6), (8))",
          wk.get("service") == "breakthrough-company-os" and wk.get("account") == "watcher-{slug}" and wk.get("slug_from") == "Machine"
          and len(wk.get("examples", {})) >= 3 and not wrong, "%d examples" % len(wk.get("examples", {})), "missing, or misread: %s" % wrong)
    mf = {f["name"]: f["lark"] for f in schema["registries"]["machine"]["fields"]}
    check("A13 Machine Registry has Overdue hours (number); Confirmer says staff never press; Backup confirmer says the company-of-one rule",
          mf.get("Overdue hours", {}).get("type") == "number" and "Default 24" in mf.get("Overdue hours", {}).get("description", "")
          and "Staff never press (the Staff role adds and changes only its own rows)" in mf["Confirmer"]["description"]
          and "A company of one has none" in mf["Backup confirmer"]["description"]
          and "expires at 7 days" in mf["Backup confirmer"]["description"], "all three", str({k: mf.get(k) for k in ("Overdue hours",)}))
    ws = [(f["name"], f["lark"]["type"]) for f in schema.get("watcher_source_stamp", {}).get("fields", [])]
    it = schema.get("intake_table_stamp", {}).get("fields", [])
    check("A14 watcher_source_stamp is Source Ref and Source Note; intake_table_stamp is the four receipt columns (U40 (5), (6))",
          ws == [("Source Ref", "text"), ("Source Note", "text")]
          and [(f["name"], f["lark"]["type"]) for f in it] == [("Intake Status", "select"), ("Data Hub record", "text"),
                                                                ("Handled by", "user"), ("Handled at", "datetime")]
          and [o["name"] for o in it[0]["lark"]["options"]] == ["Drafted", "Written", "Returned", "Expired"],
          "both", "%s | %s" % (ws, [f["name"] for f in it]))
    intake = schema["bases"].get("intake", {})
    check("A15 the Intake Base is a third Base the schema names, never backed up (U40 (5))",
          intake.get("name_suffix") == "Intake" and "never backed up" in intake.get("holds", "") and "add-intake" in intake.get("created", ""),
          "named", str(intake))
    check("A16 schema_version 1 is the released schema; any column change from here bumps it", schema.get("schema_version") == 1, "1", str(schema.get("schema_version")))
    def prose_dashes(t):
        return [i for i, l in enumerate((re.sub(r"`[^`]*`", "`code`", x) for x in t.splitlines()), 1)
                if "—" in l or "–" in l or re.search(r"(?<![`\w-])--(?![\w`-])", l) or re.search(r"\s-\s", l)]
    aw = MSB / "references" / "add-a-watcher.md"
    atext = aw.read_text() if aw.exists() else ""
    need = ["The first version puts the Watcher on your own computer",                       # where it lives
            "Staff never press (the Staff role adds and changes only its own rows)",                                             # U40 (2)
            "each Confirmer scan a QR once",                                                   # U40 (2)
            "**Availability**: the owner, each Confirmer and each Backup confirmer",           # U40 (8) (4)
            "If the console then shows a version to publish, create it and publish it",  # publish rule (step 23 round 4, R3-F4)
            "`base:app:read`, `base:table:read`, `base:field:read`, `base:record:read`, `base:record:create`",  # U40 (8) (3)
            "security add-generic-password -U -s breakthrough-company-os -a watcher-<slug> -w",  # U40 (8) (2)
            "Never ask for the Secret in this chat",
            "--kind Watcher", "--confirmer", "stamp-watcher-table", "add-intake", "stamp-intake-table",
            "share-to-app --state <state> --app-id cli_... --kind Watcher",
            "A company of one has none", "Overdue hours", "natural key", "example messages",
            "route a", "route d", "PDPA", "Full Disk Access",
            "rewrite each Before step this Watcher serves to read exactly as its After step",  # U1
            "**The daily backup.**", "breakthrough-company-os", "references/add-a-watcher.md"]
    miss = [n for n in need if n not in atext]
    bad = prose_dashes(atext)
    check("A17 add-a-watcher.md: the Chief's half with every U40 install step, clean prose",
          bool(atext) and not miss and not bad, str(aw.relative_to(REPO)),
          "missing %s, or dashes on lines %s" % (miss, bad))
    rw = MSB / "references" / "remove-a-watcher.md"
    rtext = rw.read_text() if rw.exists() else ""
    need = ["remove-machine --state <state> --name", "resets the App Secret", "availability range", "deletes that person's login",
            "register-machine` again", "It never had the Data Hub", "rewrite that SOP's Before step back"]
    miss = [n for n in need if n not in rtext]
    bad = prose_dashes(rtext)
    check("A18 remove-a-watcher.md: a Channel, the last Watcher, a Confirmer leaving (login deleted, Secret reset), clean prose",
          bool(rtext) and not miss and not bad, str(rw.relative_to(REPO)), "missing %s, or dashes on lines %s" % (miss, bad))
    check("A19 SKILL.md routes 加一个 Watcher and a leaving Confirmer to the two references (route 16)",
          "加一个 Watcher" in sk and "references/add-a-watcher.md" in sk and "references/remove-a-watcher.md" in sk
          and "16. **Add or remove a Watcher, or a Confirmer**" in sk, "trigger and pointers", "missing")
    readme = (MSB / "scripts" / "registry" / "README.md").read_text()
    need = ["stamp-watcher-table", "add-intake", "stamp-intake-table", "--kind Pipe|Watcher", "--overdue-hours <n>, Watcher only",
            "A third Base, **Intake**", "watcher_keychain", "never the Data Hub"]
    miss = [n for n in need if n not in readme]
    check("A20 the registry README names the Watcher verbs and rules", not miss, "all named", "missing %s" % miss)
    check("A21 the roster's Watcher card no longer says there is no connection or that it lives on the company computer (draft A (7) 1, C8)",
          "the first version has no ready connection; ask first" not in roster and "the company computer; a one-person company" not in roster
          and "WATCHER_CONNECTS" in roster and "Who may press" in roster and "With no Backup confirmer" in roster, "replaced", "old card text")


# [fixture]

def run(args, env, lark_bin=FAKE):
    p = subprocess.run([sys.executable, str(SCRIPT), "--lark-bin", str(lark_bin)] + args,
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


class Fx:
    """A fake registry with a Machine Registry, a Mirror and a Source table."""

    def __init__(self, tmp, lark_bin=FAKE):
        self.tmp = Path(tmp)
        self.fake = self.tmp / "lark.json"
        self.state = str(self.tmp / "registry-state.json")
        self.env = dict(os.environ, FAKE_LARK_STATE=str(self.fake), NTH_COUNTER=str(self.tmp / "n"),
                        NTH_MODE="none")
        self.lark_bin = lark_bin
        code, out = run(["create", "--company", "ZZ Co", "--state", self.state], self.env, FAKE)
        assert code == 0, out
        st = json.loads(Path(self.state).read_text())
        self.reg, self.hub = st["registry_base"]["token"], st["data_hub_base"]["token"]
        s = self.lark()
        tabs = s["bases"][self.hub]["tables"]
        tabs["tblMIRROR"] = {"name": "ZZ Orders", "records": {}, "fields": [
            {"id": "fldo1", "name": "Order No", "type": "text"}, {"id": "fldo2", "name": "Amount", "type": "number"}]}
        tabs["tblSOURCE"] = {"name": "ZZ Quotes", "records": {}, "fields": [
            {"id": "fldq1", "name": "Quote", "type": "text"}]}
        tabs["tblBADMIR"] = {"name": "ZZ Bad", "records": {}, "fields": [
            {"id": "fldb1", "name": "Sync Status", "type": "text"}]}
        self.save(s)

    def lark(self):
        return json.loads(self.fake.read_text())

    def save(self, s):
        self.fake.write_text(json.dumps(s))

    def run(self, *args, lark_bin=None):
        return run(list(args), self.env, lark_bin or self.lark_bin)

    def machine_rows(self):
        st = json.loads(Path(self.state).read_text())
        if "machine" not in st["tables"]:
            return {}
        return self.lark()["bases"][self.reg]["tables"][st["tables"]["machine"]]["records"]

    def fields(self, tid):
        return self.lark()["bases"][self.hub]["tables"][tid]["fields"]

    def table_rows(self):
        st = json.loads(Path(self.state).read_text())
        return self.lark()["bases"][self.reg]["tables"][st["tables"]["table"]]["records"]

    def add_registry(self):
        code, out = run(["add-registry", "machine", "--state", self.state], self.env, FAKE)
        assert code == 0, out

    def register_tables(self):
        code, out = run(["register-table", "--state", self.state, "--table-id", "tblMIRROR", "--role", "Mirror",
                         "--source-system", "ZZ Shop", "--pipe", PIPE], self.env, FAKE)
        assert code == 0, out
        # A Source row written straight into the fake: stamping a Source is another test's job.
        st = json.loads(Path(self.state).read_text())
        s = self.lark()
        s["bases"][self.reg]["tables"][st["tables"]["table"]]["records"]["recSRC"] = {
            "Table": "ZZ Quotes", "Table ID": "tblSOURCE", "Role": ["Source"]}
        self.save(s)


MACHINE_ARGS = ["--name", PIPE, "--kind", "Pipe", "--what", "Copies ZZ Shop orders into ZZ Orders",
                "--source", "ZZ Shop", "--route", "manual-export",
                "--actions", "creates ZZ Orders\nchanges ZZ Orders",
                "--key-account", "Lark app ZZ Shop pipe (owner: Chief)", "--machine", "Chief's MacBook",
                "--schedule", "every hour", "--installed", "2026-11-14", "--confirmer", "me"]


def with_arg(args, flag_name, value):
    a = list(args)
    i = a.index(flag_name)
    if value is None:
        del a[i:i + 2]
    else:
        a[i + 1] = value
    return a


# [part B]

def part_b(schema):
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        code, out = fx.run("register-machine", "--state", fx.state, *MACHINE_ARGS)
        check("B1 register-machine before the Machine Registry exists: refused, Next names add-registry machine",
              code == 2 and "add-registry machine" in out and "Next:" in out, out.strip().splitlines()[0], out[-300:])
        fx.add_registry()

        code, out = fx.run("stamp-mirror-table", "--state", fx.state, "--table-id", "tblMIRROR")
        live = {f["name"]: f for f in fx.fields("tblMIRROR")}
        spec = schema["mirror_table_stamp"]["fields"]
        check("B2 stamp-mirror-table makes the four receipt columns as the schema says",
              code == 0 and all(live.get(f["name"], {}).get("type") == f["lark"]["type"] for f in spec)
              and [o["name"] for o in live["Sync Status"]["options"]] == ["Imported by hand", "Synced", "Error"],
              out.strip().splitlines()[-1], "exit %s: %s" % (code, out[-300:]))
        n = len(fx.fields("tblMIRROR"))
        code, out = fx.run("stamp-mirror-table", "--state", fx.state, "--table-id", "tblMIRROR")
        check("B2 a second stamp changes nothing", code == 0 and "nothing changed" in out
              and len(fx.fields("tblMIRROR")) == n, out.strip().splitlines()[-1], out[-300:])
        code, out = fx.run("stamp-mirror-table", "--state", fx.state, "--table-id", "tblBADMIR")
        check("B3 a receipt-named column of the wrong type: refused, nothing changed",
              code == 2 and len(fx.fields("tblBADMIR")) == 1 and "Next:" in out, out.strip().splitlines()[0], out[-300:])
        code, out = fx.run("stamp-mirror-table", "--state", fx.state, "--table-id", "tblNOPE")
        check("B3 a table not in the Data Hub: refused", code == 2, out.strip().splitlines()[0], out[-300:])

        fx.register_tables()
        before = copy.deepcopy(fx.machine_rows())
        refusals = {
            "no route": with_arg(MACHINE_ARGS, "--route", None),
            "a route on a Watcher": with_arg(MACHINE_ARGS, "--kind", "Watcher"),
            "no schedule": with_arg(MACHINE_ARGS, "--schedule", None),
            "an unknown kind": with_arg(MACHINE_ARGS, "--kind", "Robot"),
            "a table not in the Table Registry": with_arg(MACHINE_ARGS, "--actions", "creates ZZ Nowhere"),
            "a Source table": with_arg(MACHINE_ARGS, "--actions", "creates ZZ Quotes"),
            "an Actions line that does not read": with_arg(MACHINE_ARGS, "--actions", "deletes ZZ Orders"),
            "no Actions": with_arg(MACHINE_ARGS, "--actions", ""),
            "a Key location typed for a Pipe": MACHINE_ARGS + ["--key-location", "Air, login Keychain, pipe-zz-shop"],
            "an Installed that is not a date": with_arg(MACHINE_ARGS, "--installed", "14/11/2026"),
            "an empty Machine": with_arg(MACHINE_ARGS, "--machine", " "),
        }
        leaked = []
        for why, args in refusals.items():
            code, out = fx.run("register-machine", "--state", fx.state, *args)
            if code != 2 or "REFUSED" not in out or fx.machine_rows() != before or "Traceback" in out:
                leaked.append("%s: exit %s %s" % (why, code, out[-150:]))
        check("B4 register-machine refuses, writing nothing", not leaked, "%d cases" % len(refusals), " | ".join(leaked))

        code, out = fx.run("register-machine", "--state", fx.state, *MACHINE_ARGS)
        rows = list(fx.machine_rows().values())
        r = rows[0] if rows else {}
        check("B5 register-machine writes one row, every column read back",
              code == 0 and len(rows) == 1 and r.get("Kind") == ["Pipe"] and r.get("Route") == ["manual-export"]
              and r.get("Schedule") == "every hour" and str(r.get("Installed", "")).startswith("2026-11-14")
              and r.get("Actions") == "creates ZZ Orders\nchanges ZZ Orders" and not r.get("Removed on")
              and r.get("Confirmer"), out.strip().splitlines()[-1], "exit %s: %s | %s" % (code, out[-300:], r))
        check("B5 a Pipe's Key location is written from the schema's Keychain rule",
              r.get("Key location") == "Chief's MacBook, login Keychain item breakthrough-company-os / pipe-zz-shop-pipe",
              r.get("Key location"), str(r.get("Key location")))
        code, out = fx.run("register-machine", "--state", fx.state,
                           *with_arg(MACHINE_ARGS, "--what", "Copies ZZ Shop orders, hourly"))
        rows = list(fx.machine_rows().values())
        check("B6 a rerun updates the same row", code == 0 and len(rows) == 1
              and rows[0]["What it does"] == "Copies ZZ Shop orders, hourly" and "updated" in out,
              out.strip().splitlines()[-1], out[-300:])

        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", "abc_secret_value")
        check("B7 share-to-app refuses what is not an App ID", code == 2 and "App ID" in out,
              out.strip().splitlines()[0], out[-300:])
        s = fx.lark()
        # A wrong grant from before. Round 8 R33: it is refused, never lowered with +member-add (Lark answers ok to
        # a lower perm and changes nothing, attach check 2026-11-23); once it is removed in Lark the share goes on.
        s["bases"][fx.reg]["members"] = {APP: "edit"}
        fx.save(s)
        code0, out0 = fx.run("share-to-app", "--state", fx.state, "--app-id", APP)
        refused = (code0 == 2 and "more than view" in out0 and "remove the app" in out0
                   and fx.lark()["bases"][fx.reg]["members"] == {APP: "edit"} and not fx.lark()["bases"][fx.hub].get("members"))
        s = fx.lark()
        s["bases"][fx.reg]["members"] = {}  # the Chief removes it in Lark, as the Next says
        fx.save(s)
        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", APP)
        s = fx.lark()
        check("B8 share-to-app: a wider grant from before is refused untouched; then edit on the Data Hub, view on the "
              "registry, read back",
              refused and code == 0 and s["bases"][fx.hub]["members"] == {APP: "edit"}
              and s["bases"][fx.reg]["members"] == {APP: "view"}, out.strip().splitlines()[-1],
              "refused %s (exit %s: %s) | %s" % (refused, code0, out0[-200:], out[-300:]))
        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", APP)
        check("B8 a second share changes nothing", code == 0 and out.count("already has") == 2,
              out.strip().splitlines()[-1], out[-300:])
        env = dict(fx.env, FAKE_IGNORE_MEMBER_ADD="1")
        code, out = run(["share-to-app", "--state", fx.state, "--app-id", "cli_other"], env, FAKE)
        check("B9 a grant Lark did not keep is caught by the read-back", code == 1 and "should be edit" in out,
              out.strip().splitlines()[-1], "exit %s: %s" % (code, out[-300:]))

        bs = str(fx.tmp / "built.json")
        code, out = fx.run("built-state", "--state", fx.state, "--out", bs)
        m = json.loads(Path(bs).read_text())["machines"] if code == 0 else []
        check("B10 built-state lists the installed Pipe with its schedule",
              code == 0 and [x.get("name") for x in m] == [PIPE] and m[0].get("schedule") == "every hour",
              str(m), out[-300:])

        before = copy.deepcopy(fx.machine_rows())
        code, out = fx.run("remove-machine", "--state", fx.state, "--name", PIPE, "--on", "2026-11-20")
        after = fx.machine_rows()
        rid = next(iter(before))
        moved = [k for k in set(before[rid]) | set(after.get(rid, {})) if k != "Removed on"
                 and before[rid].get(k) != after.get(rid, {}).get(k)]
        check("B11 remove-machine dates the row and touches nothing else",
              code == 0 and len(after) == 1 and str(after[rid].get("Removed on", "")).startswith("2026-11-20")
              and not moved, out.strip().splitlines()[-1], "exit %s moved %s: %s" % (code, moved, out[-300:]))
        code, out = fx.run("remove-machine", "--state", fx.state, "--name", PIPE, "--on", "2026-11-21")
        check("B12 a second remove changes nothing", code == 0 and "nothing changed" in out
              and fx.machine_rows() == after, out.strip().splitlines()[-1], out[-300:])
        code, out = fx.run("built-state", "--state", fx.state, "--out", bs)
        m = json.loads(Path(bs).read_text())["machines"] if code == 0 else None
        check("B13 built-state leaves a removed machine out (the roster reads built-state)", m == [],
              "no machines", str(m))
        code, out = fx.run("register-machine", "--state", fx.state, *MACHINE_ARGS)
        check("B14 a removed name cannot be installed again: refused, row kept",
              code == 2 and "was removed on 2026-11-20" in out and fx.machine_rows() == after,
              out.strip().splitlines()[0], out[-300:])
        code, out = fx.run("remove-machine", "--state", fx.state, "--name", "nobody")
        check("B15 remove-machine on a name not there: refused", code == 2 and "Next:" in out,
              out.strip().splitlines()[0], out[-300:])
        code, out = fx.run("check", "--state", fx.state)
        check("B16 check passes with a dated row", code == 0, out.strip().splitlines()[-1], out[-400:])


def part_b_slugs(schema):
    """Two Pipes, one Keychain item: refused (ruled 2026-11-14)."""
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        fx.add_registry()
        fx.register_tables()
        reg = lambda n: fx.run("register-machine", "--state", fx.state, *with_arg(MACHINE_ARGS, "--name", n))
        code, out = reg("ZZ Shop pipe")
        assert code == 0, out
        before = copy.deepcopy(fx.machine_rows())
        code, out = reg("zz-shop  Pipe")
        check("B17 a second Pipe with the same slug: refused, names both, nothing written",
              code == 2 and "'zz-shop Pipe'" in out and "'ZZ Shop pipe'" in out and "rename one" in out
              and "pipe-zz-shop-pipe" in out and fx.machine_rows() == before,
              out.strip().splitlines()[0][:160], "exit %s: %s" % (code, out[-300:]))
        code, out = reg("账本 pipe")
        code2, out2 = reg("发票 pipe")
        locs = sorted(r.get("Key location", "") for r in fx.machine_rows().values() if "pipe-pipe-" in r.get("Key location", ""))
        check("B18 two Pipes named in Chinese get two Keychain items",
              code == 0 and code2 == 0 and len(locs) == 2 and locs[0] != locs[1]
              and any(l.endswith("/ pipe-pipe-79ec49") for l in locs), "; ".join(locs), "%s | %s" % (out[-200:], out2[-200:]))
        code, out = fx.run("remove-machine", "--state", fx.state, "--name", "ZZ Shop pipe")
        code, out = reg("zz-shop  Pipe")
        check("B19 a removed Pipe's slug no longer blocks a new one", code == 0, out.strip().splitlines()[-1], out[-300:])


RP = "Tan's Remote Port"
RP_ARGS = ["--name", RP, "--kind", "Remote Port", "--what", "Tan's own Session, reached from his Lark private chat",
           "--key-account", "Lark app Tan's Remote Port (owner: Tan)", "--machine", "Tan's MacBook Air",
           "--schedule", "listens while Tan's MacBook Air is awake; checks logins daily",
           "--installed", "2026-11-16", "--confirmer", "me"]


def part_b_remote_port(schema):
    """A Remote Port's row (U39 E7, E22, E23)."""
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        fx.add_registry()
        fx.register_tables()
        before = copy.deepcopy(fx.machine_rows())
        refusals = {
            "a typed Key location": RP_ARGS + ["--key-location", "somewhere"],
            "Actions": RP_ARGS + ["--actions", "creates ZZ Orders"],
            "a route": RP_ARGS + ["--route", "api"],
            "no key account": with_arg(RP_ARGS, "--key-account", ""),
        }
        leaked = []
        for label, args in refusals.items():
            code, out = fx.run("register-machine", "--state", fx.state, *args)
            if code != 2 or fx.machine_rows() != before:
                leaked.append("%s: exit %s" % (label, code))
        check("B20 a Remote Port row refuses a typed Key location, Actions, a route, a blank key account",
              not leaked, "%d cases" % len(refusals), " | ".join(leaked))
        code, out = fx.run("register-machine", "--state", fx.state, *RP_ARGS)
        rows = [r for r in fx.machine_rows().values() if r.get("Name") == RP]
        row = rows[0] if rows else {}
        check("B21 a Remote Port row: Kind Remote Port, Key location from remote_port_keychain, no Actions, no Route",
              code == 0 and len(rows) == 1 and _cell(row.get("Kind")) == "Remote Port"
              and row.get("Key location") == "Tan's MacBook Air, login Keychain item breakthrough-company-os / "
                                             "remote-port-tan-s-remote-port"
              and not row.get("Actions") and not row.get("Route"),
              row.get("Key location", ""), "exit %s: %s | %s" % (code, out[-300:], row))
        before = copy.deepcopy(fx.machine_rows())
        code, out = fx.run("register-machine", "--state", fx.state, *with_arg(RP_ARGS, "--name", "tan s  remote PORT"))
        check("B22 a second live Remote Port with the same slug: refused, one per person, nothing written",
              code == 2 and "one Remote Port per person" in out and fx.machine_rows() == before,
              out.strip().splitlines()[0][:160], "exit %s: %s" % (code, out[-300:]))
        code, out = fx.run("remove-machine", "--state", fx.state, "--name", RP)
        code2, out2 = fx.run("register-machine", "--state", fx.state, *with_arg(RP_ARGS, "--name", "tan s  remote PORT"))
        kept = [r for r in fx.machine_rows().values() if r.get("Name") == RP]
        check("B23 after remove-machine the old row stays, dated, and a new Remote Port may be registered",
              code == 0 and code2 == 0 and len(kept) == 1 and kept[0].get("Removed on"),
              out2.strip().splitlines()[-1], "%s | %s" % (out[-200:], out2[-200:]))


W = "订单群 watcher"
W_ARGS = ["--name", W, "--kind", "Watcher", "--what", "Turns orders in the WhatsApp order group into ZZ Quotes rows",
          "--source", "订单群", "--actions", "creates ZZ Quotes", "--key-account", "Lark app ZZ Watcher (owner: Chief)",
          "--machine", "Tan's MacBook Air", "--schedule", "twice a day, 11:00 and 17:00", "--installed", "2026-11-18",
          "--confirmer", "me"]


def _sharing_closed(fx, token):
    b = fx.lark()["bases"][token]
    return (b["link_share_entity"], b["external_access"], b["share_entity"], b["security_entity"]) == \
        ("closed", False, "only_full_access", "only_full_access")


def part_b_watcher(schema):
    """The Chief's half of a Watcher (U40 (2), (4), (5), (6), (8))."""
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        fx.add_registry()
        fx.register_tables()

        # the Intake Base
        code, out = fx.run("stamp-intake-table", "--state", fx.state, "--table-id", "tblSOURCE")
        check("W1 stamp-intake-table before the Intake Base exists: refused, Next names add-intake",
              code == 2 and "add-intake" in out and "Next:" in out, out.strip().splitlines()[0], out[-300:])
        bases_before = len(fx.lark()["bases"])
        code, out = fx.run("add-intake", "--state", fx.state)
        st = json.loads(Path(fx.state).read_text())
        intake = st.get("intake_base", {}).get("token")
        check("W1 add-intake makes '<company> Intake', closes all its sharing and records it",
              code == 0 and intake and fx.lark()["bases"][intake]["name"] == "ZZ Co Intake" and _sharing_closed(fx, intake)
              and len(fx.lark()["bases"]) == bases_before + 1 and "intake_requested" not in st,
              out.strip().splitlines()[-1][:120], "exit %s: %s" % (code, out[-300:]))
        code, out = fx.run("add-intake", "--state", fx.state)
        check("W1 add-intake again makes no second Base; it closes the sharing again and reads it back",
              code == 0 and len(fx.lark()["bases"]) == bases_before + 1 and "already exists" in out, out.strip().splitlines()[0], out[-300:])
        code, out = fx.run("check", "--state", fx.state)
        check("W1 check reads the Intake Base's sharing too", code == 0 and "ZZ Co Intake" in out, out.strip().splitlines()[-1], out[-400:])
        s = fx.lark()
        s["bases"][intake]["link_share_entity"] = "tenant_readable"
        fx.save(s)
        code, out = fx.run("check", "--state", fx.state)
        check("W1 an Intake Base whose link sharing was opened again fails check, by name",
              code == 1 and "ZZ Co Intake: link sharing is tenant_readable" in out, out.strip().splitlines()[-1], out[-400:])
        fx.run("close-sharing", "--token", intake)
        s = fx.lark()
        s["bases"][intake]["tables"]["tblINTAKE"] = {"name": "订单表单", "records": {}, "fields": [
            {"id": "fldi1", "name": "Customer", "type": "text"}]}
        s["bases"][intake]["tables"]["tblINBAD"] = {"name": "Bad form", "records": {}, "fields": [
            {"id": "fldi2", "name": "Intake Status", "type": "text"}]}
        fx.save(s)

        code, out = fx.run("stamp-intake-table", "--state", fx.state, "--table-id", "tblSOURCE")
        check("W2 stamp-intake-table refuses a table that is not in the Intake Base (a Data Hub table)",
              code == 2 and "not a table in the Intake Base" in out, out.strip().splitlines()[0], out[-300:])
        code, out = fx.run("stamp-intake-table", "--state", fx.state, "--table-id", "tblINTAKE")
        live = {f["name"]: f for f in fx.lark()["bases"][intake]["tables"]["tblINTAKE"]["fields"]}
        spec = schema["intake_table_stamp"]["fields"]
        check("W2 stamp-intake-table makes the four receipt columns as the schema says",
              code == 0 and all(live.get(f["name"], {}).get("type") == f["lark"]["type"] for f in spec)
              and [o["name"] for o in live["Intake Status"]["options"]] == ["Drafted", "Written", "Returned", "Expired"],
              out.strip().splitlines()[-1], "exit %s: %s" % (code, out[-300:]))
        code, out = fx.run("stamp-intake-table", "--state", fx.state, "--table-id", "tblINTAKE")
        check("W2 a second stamp changes nothing", code == 0 and "nothing changed" in out
              and len(fx.lark()["bases"][intake]["tables"]["tblINTAKE"]["fields"]) == 5, out.strip().splitlines()[-1], out[-300:])
        code, out = fx.run("stamp-intake-table", "--state", fx.state, "--table-id", "tblINBAD")
        check("W2 a receipt-named column of the wrong type: refused, nothing changed",
              code == 2 and len(fx.lark()["bases"][intake]["tables"]["tblINBAD"]["fields"]) == 1 and "Next:" in out,
              out.strip().splitlines()[0], out[-300:])

        # the Source table's two columns
        code, out = fx.run("stamp-watcher-table", "--state", fx.state, "--table-id", "tblMIRROR")
        check("W3 stamp-watcher-table refuses a Mirror (a Watcher writes Source tables only)",
              code == 2 and "Source tables only" in out and "Source Note" not in [f["name"] for f in fx.fields("tblMIRROR")],
              out.strip().splitlines()[0], out[-300:])
        s = fx.lark()
        s["bases"][fx.hub]["tables"]["tblLOOSE"] = {"name": "ZZ Loose", "records": {}, "fields": [{"id": "fldl", "name": "X", "type": "text"}]}
        fx.save(s)
        code, out = fx.run("stamp-watcher-table", "--state", fx.state, "--table-id", "tblLOOSE")
        check("W3 a table not in the Table Registry: refused, Next names register-table --role Source",
              code == 2 and "register-table" in out and "--role Source" in out and len(fx.fields("tblLOOSE")) == 1,
              out.strip().splitlines()[0], out[-300:])
        before = copy.deepcopy(fx.machine_rows())
        code, out = fx.run("register-machine", "--state", fx.state, *W_ARGS)
        check("W4 a Watcher on a Source table without its two columns: refused, Next names stamp-watcher-table, nothing written",
              code == 2 and "stamp-watcher-table" in out and "tblSOURCE" in out and fx.machine_rows() == before,
              out.strip().splitlines()[0], out[-300:])
        code, out = fx.run("stamp-watcher-table", "--state", fx.state, "--table-id", "tblSOURCE")
        live = {f["name"]: f["type"] for f in fx.fields("tblSOURCE")}
        check("W3 stamp-watcher-table gives a Source table Source Ref and Source Note (text)",
              code == 0 and live.get("Source Ref") == "text" and live.get("Source Note") == "text",
              out.strip().splitlines()[-1], "exit %s: %s" % (code, out[-300:]))
        code, out = fx.run("stamp-watcher-table", "--state", fx.state, "--table-id", "tblSOURCE")
        check("W3 a second stamp changes nothing", code == 0 and "nothing changed" in out, out.strip().splitlines()[-1], out[-300:])

        # register-machine for a Watcher
        before = copy.deepcopy(fx.machine_rows())
        refusals = {
            "no confirmer (U40 (2))": with_arg(W_ARGS, "--confirmer", None),
            "a typed Key location": W_ARGS + ["--key-location", "Air, somewhere"],
            "a changes line": with_arg(W_ARGS, "--actions", "creates ZZ Quotes\nchanges ZZ Quotes"),
            "a Mirror table": with_arg(W_ARGS, "--actions", "creates ZZ Orders"),
            "a table not in the Table Registry": with_arg(W_ARGS, "--actions", "creates ZZ Nowhere"),
            "no Actions": with_arg(W_ARGS, "--actions", ""),
            "a route": W_ARGS + ["--route", "api"],
            "no schedule": with_arg(W_ARGS, "--schedule", None),
            "the Backup confirmer is the Confirmer": W_ARGS + ["--backup-confirmer", "me"],
            "the Backup confirmer is the Confirmer, by open_id": W_ARGS + ["--backup-confirmer", "ou_fixture"],
            "Overdue hours of 0": W_ARGS + ["--overdue-hours", "0"],
        }
        leaked = []
        for why, args in refusals.items():
            code, out = fx.run("register-machine", "--state", fx.state, *args)
            if code != 2 or "REFUSED" not in out or fx.machine_rows() != before or "Traceback" in out:
                leaked.append("%s: exit %s %s" % (why, code, out[-150:]))
        code, out = fx.run("register-machine", "--state", fx.state, *(MACHINE_ARGS + ["--overdue-hours", "12"]))
        if code != 2 or "only a Watcher has Overdue hours" not in out or fx.machine_rows() != before:
            leaked.append("Overdue hours on a Pipe: exit %s %s" % (code, out[-150:]))
        check("W4 register-machine refuses a Watcher row that breaks U40, writing nothing", not leaked,
              "%d cases" % (len(refusals) + 1), " | ".join(leaked))

        code, out = fx.run("register-machine", "--state", fx.state, *W_ARGS)
        rows = [r for r in fx.machine_rows().values() if r.get("Name") == W]
        r = rows[0] if rows else {}
        check("W5 a Watcher row: Key location from watcher_keychain (one item per computer), Overdue hours 24, the Confirmer",
              code == 0 and len(rows) == 1 and _cell(r.get("Kind")) == "Watcher" and r.get("Actions") == "creates ZZ Quotes"
              and r.get("Key location") == "Tan's MacBook Air, login Keychain item breakthrough-company-os / watcher-tan-s-macbook-air"
              and r.get("Overdue hours") == 24 and r.get("Confirmer") == [{"id": "ou_fixture"}] and not r.get("Backup confirmer")
              and not r.get("Route"), r.get("Key location", ""), "exit %s: %s | %s" % (code, out[-300:], r))
        check("W5 with no Backup confirmer it says the company-of-one rule (G, U40 (4))",
              "company of one" in out and "expires at 7 days" in out and "nothing is ever written without a press" in out, "said", out[-400:])
        code, out = fx.run("register-machine", "--state", fx.state, *(with_arg(W_ARGS, "--name", "银行通知群 watcher")
                                                                      + ["--backup-confirmer", "ou_manager2", "--overdue-hours", "12"]))
        r2 = next((r for r in fx.machine_rows().values() if r.get("Name") == "银行通知群 watcher"), {})
        check("W5 a second Watcher on the same computer names the same Keychain item; backup and hours read back",
              code == 0 and r2.get("Key location") == r.get("Key location") and r2.get("Overdue hours") == 12
              and r2.get("Backup confirmer") == [{"id": "ou_manager2"}] and "company of one" not in out,
              r2.get("Key location", ""), "exit %s: %s | %s" % (code, out[-300:], r2))
        bank = with_arg(W_ARGS, "--name", "银行通知群 watcher")
        code, out = fx.run("register-machine", "--state", fx.state, *with_arg(bank, "--confirmer", "ou_manager3"))
        check("W5 a manager as Confirmer with no backup: the card goes to the Confirmer alone, never called a company of one (live run)",
              code == 0 and "The card goes to the Confirmer alone, with no backup" in out and "company of one" not in out, "said", out[-400:])
        code, out = fx.run("register-machine", "--state", fx.state, *(bank + ["--backup-confirmer", "ou_manager2", "--overdue-hours", "12"]))
        check("W5 and registered again as it was (the owner as Confirmer, a backup)", code == 0, "exit %s" % code, out[-300:])
        code, out = fx.run("check", "--state", fx.state)
        check("W6 check passes with two Watcher rows that keep the rules", code == 0, out.strip().splitlines()[-1], out[-400:])
        st = json.loads(Path(fx.state).read_text())
        s = fx.lark()
        recs = s["bases"][fx.reg]["tables"][st["tables"]["machine"]]["records"]
        rid = next(k for k, v in recs.items() if v.get("Name") == W)
        keep = copy.deepcopy(recs[rid])
        recs[rid]["Actions"] = "creates ZZ Quotes\nchanges ZZ Quotes\ncreates ZZ Orders"
        recs[rid]["Confirmer"] = []
        fx.save(s)
        code, out = fx.run("check", "--state", fx.state)
        check("W6 check names a Watcher row edited by hand: a changes line, a Mirror, no Confirmer",
              code == 1 and "'changes ZZ Quotes' on a Watcher" in out and "'ZZ Orders' is a Mirror table" in out
              and "a Watcher with no Confirmer" in out, "three named", out[-600:])
        s = fx.lark()
        s["bases"][fx.reg]["tables"][st["tables"]["machine"]]["records"][rid] = keep
        fx.save(s)
        bs = str(fx.tmp / "built.json")
        code, out = fx.run("built-state", "--state", fx.state, "--out", bs)
        m = json.loads(Path(bs).read_text())["machines"] if code == 0 else []
        check("W6 built-state lists both Watchers with their grants",
              code == 0 and sorted(x["name"] for x in m if x["kind"] == "Watcher") == sorted([W, "银行通知群 watcher"])
              and all(x["grants"] == [{"table": "ZZ Quotes", "action": "creates"}] for x in m if x["kind"] == "Watcher"),
              str([x["name"] for x in m]), str(m)[:300])

        # share-to-app for a Watcher's app
        s = fx.lark()
        s["bases"][fx.hub]["members"] = {APP: "view"}
        fx.save(s)
        regm = copy.deepcopy(s["bases"][fx.reg].get("members"))
        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", APP, "--kind", "Watcher")
        check("W7 a Watcher app that has the Data Hub: refused, nothing shared, Next says to remove it",
              code == 2 and "never given the Data Hub" in out and "Next:" in out and fx.lark()["bases"][fx.reg].get("members") == regm
              and fx.lark()["bases"][intake].get("members") is None, out.strip().splitlines()[0][:120], out[-300:])
        s = fx.lark()
        s["bases"][fx.hub]["members"] = {}
        fx.save(s)
        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", APP, "--kind", "Watcher")
        s = fx.lark()
        check("W7 share-to-app --kind Watcher: the registry view, the Intake Base edit, the Data Hub nothing; read back",
              code == 0 and s["bases"][fx.reg]["members"] == {APP: "view"} and s["bases"][intake]["members"] == {APP: "edit"}
              and not s["bases"][fx.hub].get("members"), out.strip().splitlines()[-1], out[-300:])
        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", APP, "--kind", "Watcher")
        check("W7 a second share changes nothing", code == 0 and out.count("already has") == 2, out.strip().splitlines()[-1], out[-300:])
        env = dict(fx.env, FAKE_IGNORE_MEMBER_ADD="1")
        code, out = run(["share-to-app", "--state", fx.state, "--app-id", "cli_other", "--kind", "Watcher"], env, FAKE)
        check("W7 a grant Lark did not keep is caught by the read-back", code == 1 and "should be view" in out,
              out.strip().splitlines()[-1], "exit %s: %s" % (code, out[-300:]))

    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        fx.add_registry()
        code, out = fx.run("share-to-app", "--state", fx.state, "--app-id", APP, "--kind", "Watcher")
        s = fx.lark()
        check("W7 with no Intake Base yet: the registry view only, and it names add-intake",
              code == 0 and s["bases"][fx.reg]["members"] == {APP: "view"} and not s["bases"][fx.hub].get("members")
              and "add-intake" in out, out.strip().splitlines()[-1], out[-300:])
        # a Machine Registry built before Overdue hours joined the schema
        st = json.loads(Path(fx.state).read_text())
        s = fx.lark()
        t = s["bases"][fx.reg]["tables"][st["tables"]["machine"]]
        t["fields"] = [f for f in t["fields"] if f["name"] != "Overdue hours"]
        t["records"]["recOLD"] = {"Name": "Old pipe", "Kind": ["Pipe"]}
        fx.save(s)
        code, out = fx.run("check", "--state", fx.state)
        check("W8 check names a Machine Registry that lacks Overdue hours", code == 1 and "Overdue hours" in out, "named", out[-300:])
        code, out = fx.run("add-registry", "machine", "--state", fx.state)
        t2 = fx.lark()["bases"][fx.reg]["tables"][st["tables"]["machine"]]
        check("W8 add-registry machine on the older table adds Overdue hours and changes nothing else",
              code == 0 and [f["name"] for f in t2["fields"]][-1] == "Overdue hours"
              and [f for f in t2["fields"] if f["name"] != "Overdue hours"] == t["fields"] and t2["records"] == t["records"]
              and "added the column(s)" in out, out.strip().splitlines()[-1], "exit %s: %s" % (code, out[-300:]))
        code, out = fx.run("check", "--state", fx.state)
        check("W8 check passes after it", code == 0, out.strip().splitlines()[-1], out[-300:])


def _cell(v):
    if isinstance(v, list):
        v = v[0] if v else ""
    if isinstance(v, dict):
        v = v.get("text") or v.get("name") or ""
    return v


# [part S]

def sweep(schema, label, prepare, verb_args, final):
    """prepare(fx) brings a fresh fake to the state before the verb; final(fx)
    is what to compare after a clean rerun."""
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp, NTH)
        prepare(fx)
        Path(fx.env["NTH_COUNTER"]).write_text("0")
        code, out = fx.run(*verb_args(fx))
        n = int(Path(fx.env["NTH_COUNTER"]).read_text())
        want = final(fx)
    if code != 0:
        fail("S %s clean run" % label, out[-300:])
        return
    bad = []
    for mode in ("blip", "outage", "lost"):
        for at in range(1, n + 1):
            with tempfile.TemporaryDirectory() as tmp:
                fx = Fx(tmp, NTH)
                prepare(fx)
                Path(fx.env["NTH_COUNTER"]).write_text("0")
                fx.env.update(NTH_MODE=mode, NTH_AT=str(at))
                c1, o1 = fx.run(*verb_args(fx))
                fx.env.update(NTH_MODE="none")
                c2, o2 = fx.run(*verb_args(fx))
                where = "%s N=%d" % (mode, at)
                if "Traceback" in o1 + o2:
                    bad.append("%s crashed: %s" % (where, (o1 + o2)[-200:]))
                if c1 != 0 and not ("Next:" in o1 or "FAIL" in o1):
                    bad.append("%s stopped (exit %s) saying nothing to do: %s" % (where, c1, o1[-150:]))
                if c2 != 0:
                    bad.append("%s rerun exit %s: %s" % (where, c2, o2[-200:]))
                if final(fx) != want:
                    bad.append("%s ends different from a run with no fault: %s" % (where, final(fx)))
    check("S %s: every call position, blip, outage and lost" % label, not bad, "%d positions" % n,
          "%d problems: %s" % (len(bad), " | ".join(bad[:3])))


def part_s(schema):
    def strip_ids(rows):
        return sorted(json.dumps({k: v for k, v in r.items()}, sort_keys=True) for r in rows.values())

    sweep(schema, "stamp-mirror-table", lambda fx: fx.add_registry(),
          lambda fx: ["stamp-mirror-table", "--state", fx.state, "--table-id", "tblMIRROR"],
          lambda fx: sorted((f["name"], f["type"]) for f in fx.fields("tblMIRROR")))

    def ready(fx):
        fx.add_registry()
        fx.register_tables()
    sweep(schema, "register-machine", ready,
          lambda fx: ["register-machine", "--state", fx.state] + MACHINE_ARGS,
          lambda fx: strip_ids(fx.machine_rows()))

    def installed(fx):
        ready(fx)
        code, out = fx.run("register-machine", "--state", fx.state, *MACHINE_ARGS, lark_bin=FAKE)
        assert code == 0, out
    sweep(schema, "remove-machine", installed,
          lambda fx: ["remove-machine", "--state", fx.state, "--name", PIPE, "--on", "2026-11-20"],
          lambda fx: strip_ids(fx.machine_rows()))
    sweep(schema, "share-to-app", lambda fx: None,
          lambda fx: ["share-to-app", "--state", fx.state, "--app-id", APP],
          lambda fx: [fx.lark()["bases"][b].get("members") for b in (fx.hub, fx.reg)])

    # the Watcher's verbs (U40)
    sweep(schema, "stamp-watcher-table", ready,
          lambda fx: ["stamp-watcher-table", "--state", fx.state, "--table-id", "tblSOURCE"],
          lambda fx: sorted((f["name"], f["type"]) for f in fx.fields("tblSOURCE")))

    def watcher_ready(fx):
        ready(fx)
        code, out = fx.run("stamp-watcher-table", "--state", fx.state, "--table-id", "tblSOURCE", lark_bin=FAKE)
        assert code == 0, out
    sweep(schema, "register-machine (Watcher)", watcher_ready,
          lambda fx: ["register-machine", "--state", fx.state] + W_ARGS,
          lambda fx: strip_ids(fx.machine_rows()))

    def intake_ready(fx):
        code, out = fx.run("add-intake", "--state", fx.state, lark_bin=FAKE)
        assert code == 0, out
        tok = json.loads(Path(fx.state).read_text())["intake_base"]["token"]
        s = fx.lark()
        s["bases"][tok]["tables"]["tblINTAKE"] = {"name": "订单表单", "records": {}, "fields": [
            {"id": "fldi1", "name": "Customer", "type": "text"}]}
        fx.save(s)

    def intake_fields(fx):
        tok = json.loads(Path(fx.state).read_text())["intake_base"]["token"]
        return sorted((f["name"], f["type"]) for f in fx.lark()["bases"][tok]["tables"]["tblINTAKE"]["fields"])
    sweep(schema, "stamp-intake-table", intake_ready,
          lambda fx: ["stamp-intake-table", "--state", fx.state, "--table-id", "tblINTAKE"], intake_fields)

    def intake_members(fx):
        st = json.loads(Path(fx.state).read_text())
        return [fx.lark()["bases"][b].get("members") for b in (fx.hub, fx.reg, st["intake_base"]["token"])]
    sweep(schema, "share-to-app (Watcher)", intake_ready,
          lambda fx: ["share-to-app", "--state", fx.state, "--app-id", APP, "--kind", "Watcher"], intake_members)
    sweep_add_intake()


def sweep_add_intake():
    """add-intake failed at every call: no traceback, a Next or FAIL line, a
    clean rerun ends with one closed Intake Base in the state file. A Base
    whose answer was lost is a second Base in Lark: allowed only when the
    rerun's NOTE names it and close-sharing, as create does."""
    def intakes(fx):
        return [k for k, b in fx.lark()["bases"].items() if b["name"] == "ZZ Co Intake"]
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp, NTH)
        Path(fx.env["NTH_COUNTER"]).write_text("0")
        code, out = fx.run("add-intake", "--state", fx.state)
        n = int(Path(fx.env["NTH_COUNTER"]).read_text())
    if code != 0:
        fail("S add-intake clean run", out[-300:])
        return
    bad, lost_named = [], []
    for mode in ("blip", "outage", "lost"):
        for at in range(1, n + 1):
            with tempfile.TemporaryDirectory() as tmp:
                fx = Fx(tmp, NTH)
                Path(fx.env["NTH_COUNTER"]).write_text("0")
                fx.env.update(NTH_MODE=mode, NTH_AT=str(at))
                c1, o1 = fx.run("add-intake", "--state", fx.state)
                fx.env.update(NTH_MODE="none")
                c2, o2 = fx.run("add-intake", "--state", fx.state)
                where = "%s N=%d" % (mode, at)
                st = json.loads(Path(fx.state).read_text())
                tok = st.get("intake_base", {}).get("token")
                found = intakes(fx)
                if "Traceback" in o1 + o2:
                    bad.append("%s crashed" % where)
                if c1 != 0 and not ("Next:" in o1 or "FAIL" in o1):
                    bad.append("%s stopped saying nothing to do: %s" % (where, o1[-150:]))
                if c2 != 0 or not tok or not _sharing_closed(fx, tok):
                    bad.append("%s rerun exit %s, recorded %s, closed %s" % (where, c2, tok, tok and _sharing_closed(fx, tok)))
                if len(found) == 2 and "close-sharing" in o2 and "never heard back" in o2:
                    lost_named.append(where)
                elif len(found) != 1:
                    bad.append("%s left %d Intake Bases, the rerun not naming the orphan" % (where, len(found)))
    check("S add-intake: every call position, blip, outage and lost", not bad,
          "%d positions; a lost Base named by the rerun: %s" % (n, ", ".join(lost_named) or "none"),
          "%d problems: %s" % (len(bad), " | ".join(bad[:3])))


# [part C]

def part_c(state, profile, table_id):
    if not profile or profile == "default":
        fail("C profile", "Part C runs only with a named test-org profile")
        return
    st = json.loads(Path(state).read_text())
    base = [sys.executable, str(SCRIPT), "--profile", profile]
    name = "ZZ-TEST-HCOS-PIPE-accept-%s" % os.getpid()

    def go(*args):
        p = subprocess.run(base + list(args), capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr
    code, out = go("stamp-mirror-table", "--state", state, "--table-id", table_id)
    check("C1 stamp-mirror-table on the live Mirror", code == 0, out.strip().splitlines()[-1], out[-300:])
    # A Pipe row on the given Mirror: a Watcher row now needs a stamped Source table and a Confirmer (U40),
    # which the live Part C does not set up; the Watcher's own live run is the master's.
    rc, tj = go("tables", "--state", state, "--json")
    mirror = next((t.get("table") for t in (json.loads(tj).get("tables", []) if rc == 0 else [])
                   if t.get("role") == "Mirror"), None)
    code, out = go("register-machine", "--state", state, "--name", name, "--kind", "Pipe",
                   "--what", "acceptance row, removed at once", "--source", "ZZ-TEST software", "--route", "manual-export",
                   "--actions", "creates %s" % (mirror or "<mirror not found>"), "--key-account", "none", "--machine", "Air",
                   "--schedule", "never")
    check("C2 register-machine live, read back", code == 0, out.strip().splitlines()[-1], out[-300:])
    code, out = go("remove-machine", "--state", state, "--name", name)
    check("C3 remove-machine live, read back", code == 0, out.strip().splitlines()[-1], out[-300:])
    with tempfile.TemporaryDirectory() as tmp:
        bs = os.path.join(tmp, "built.json")
        code, out = go("built-state", "--state", state, "--out", bs)
        names = [m["name"] for m in json.loads(Path(bs).read_text())["machines"]] if code == 0 else None
    check("C4 built-state live leaves the removed row out", code == 0 and names is not None and name not in names,
          "machines: %s" % names, out[-300:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state")
    ap.add_argument("--profile")
    ap.add_argument("--table-id")
    ap.add_argument("--skip-sweep", action="store_true")
    a = ap.parse_args()
    schema = json.loads(SCHEMA.read_text())
    part_a(schema)
    part_b(schema)
    part_b_slugs(schema)
    part_b_remote_port(schema)
    part_b_watcher(schema)
    if not a.skip_sweep:
        part_s(schema)
    if a.state and a.profile:
        part_c(a.state, a.profile, a.table_id)
    for n, d in passes:
        print("PASS - %s%s" % (n, (": " + d) if d else ""))
    for n, d in failures:
        print("FAIL - %s: %s" % (n, d))
    print("\n%d checks, %d passed, %d failed%s" % (len(passes) + len(failures), len(passes), len(failures),
                                                  "" if a.state else " (Part C not run: no --state)"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
