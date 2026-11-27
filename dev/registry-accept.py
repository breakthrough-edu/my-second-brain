#!/usr/bin/env python3
"""
registry-accept.py - acceptance for the registry script (HCOS build step 1).

WHAT IT CHECKS
    Part A, the field source (always runs, no network):
      A1  registry-schema.json parses and carries an integer schema_version.
      A2  Table Registry carries every column the Plan names (J2, G, M, T8,
          T10, U14), so solo is born with the company columns (T8).
      A3  Machine Registry carries every column the Plan names (U4, I, L, Q,
          several machines, Q6's Chat) and its Kind list is exactly U15's
          five plus Q3's Auditor.
      A4  Brain Registry and Registry Info carry their columns; Registry Info
          holds the Schema version cell.
      A5  The Source-table stamp is Owner (user) + Created by + Last modified
          by (system columns), as the data-hub decision item 2 says.
      A6  Every column has a Lark description, names are unique per table,
          and no prose uses an em dash or a double hyphen.
      A7  Every column name registry.py reads by name exists in the schema.
      A8  Route offers exactly U17's three Pipe routes (api, auto-export,
          manual-export), and the line grammar says Approval fails closed.
      A9  The line readers: Approval lines that read, lines that do not (a
          field that is not a real column, any/all/*, lists, empty brackets,
          the '<Table> (<field>)' form, a field that cannot be checked), and
          Actions grants that keep their field, bracket-matched from the end.
      A10 Person app says App ID only, never the App Secret (U25; S4).

    Part B, the script against a fake lark-cli (always runs, no network):
      create (tenant printed before the first write; each Base's five
      sharing settings set and read back before the next Base) -> check ->
      check catches each of the five reopened, close-sharing shuts them -> schema-version (match, then both mismatches) ->
      add-registry machine -> check catches a renamed select option ->
      stamp-source-table (twice, idempotent) -> built-state (grants keep
      their field; a bad Approval line makes the table need approval for
      every write; a bad Actions line grants nothing) -> check names the bad
      lines, empty approvers and a Person app that is not an App ID -> a
      second create refused -> a create whose Data Hub fails leaves the
      registry Base closed -> a stale column description is named by check
      and rewritten by refresh-descriptions, which leaves a column with
      other options alone -> a Table ID naming another table is named and
      its field lines fail closed (F10). The fake mimics the envelopes
      lark-cli 1.0.97 really returned in the 2026-11-12 run.

    Part S, create under failure (always runs, no network): a fault wrapper
      around the fake fails one call position at a time, every position a
      clean create uses, in three modes: blip (one call fails), outage
      (every call from N on fails) and lost (call N takes effect, its answer
      never arrives). For each: nothing crashes; a stop names the next
      command; check and schema-version on a half-built state name what is
      missing and the command that finishes it; running create again
      finishes (or, when the build itself had finished, is refused and points
      at check); a resumed create's first write closes sharing on the Bases
      already made; check then passes; and no Base the state file lists is
      left with any sharing setting open. In blip mode that last one holds
      right after the failed run too. Bases Lark made whose answer was lost
      are counted and named, since no state file lists them.

    Part C, a real registry (only with --state and --profile):
      read back with verbs registry.py does not use for the same question:
      C1 the two Bases are different tokens and both exist;
      C2 on both Bases, through `drive permission.public get` (drive v1, not
         the v2 read registry.py uses): link sharing closed, external access
         false, re-sharing only_full_access (U28), copy / download / export /
         print only_full_access (U31);
      C3 every registry table's columns equal the schema (names, types and
         select options);
      C4 the Schema version cell reads the schema file's number;
      C5 no registry table sits in the Data Hub.

    $ python3 dev/registry-accept.py
    $ python3 dev/registry-accept.py --state <registry-state.json> --profile <lark profile>

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REG_DIR = REPO / "my-second-brain" / "scripts" / "registry"
SCHEMA = REG_DIR / "registry-schema.json"
SCRIPT = REG_DIR / "registry.py"
FAKE = REPO / "dev" / "fixtures" / "registry" / "fake-lark-cli.py"
NTH = REPO / "dev" / "fixtures" / "registry" / "nth-fail-lark-cli.py"

PLAN_TABLE = ["Table", "Table ID", "Role", "Source system", "Pipe", "Staff may read", "Approval", "Approver",
              "Backup approver", "Overdue hours", "Data Owner", "Backup", "Row count"]
PLAN_TABLE_OWNER_ONLY = ["Staff may read", "Approval", "Approver", "Backup approver", "Overdue hours"]  # Q13 joined
PLAN_MACHINE = ["Name", "Kind", "What it does", "Actions", "Key location", "Key account",
                "Machine", "Installed", "Schedule", "Removed on", "Confirmer", "Backup confirmer", "Overdue hours",
                "Chat", "Wiki folders", "App ID"]  # rulings C1 and step 16 call 5 joined (master contract batch)
# U15's five, and Q3 made the Auditor the sixth.
U15_KINDS = ["Pipe", "Watcher", "Gate bot", "Support bot", "Remote Port", "Auditor"]
U17_ROUTES = ["api", "auto-export", "manual-export"]
# The drive v1 names of the sharing settings and their closed values (U28, U31).
SHARING_V1 = ["link_share_entity", "external_access", "share_entity", "security_entity"]
SHARING_CLOSED = ["closed", False, "only_full_access", "only_full_access"]
PLAN_BRAIN = ["Brain", "Person", "Role", "Subtree root", "Status", "Left on", "Caretaker", "Successor due"]
STAMP = [("Owner", "user"), ("Created by", "created_by"), ("Last modified by", "updated_by")]
# Columns registry.py reads by name in built-state and check.
READ_BY_NAME = {"table": ["Table", "Approval", "Approver"],
                "machine": ["Name", "Kind", "Source", "Route", "Installed", "Actions", "Schedule",
                            "Removed on", "What it does", "Key location", "Key account", "Machine",
                            "Confirmer", "Backup confirmer", "Overdue hours", "Chat", "Wiki folders", "App ID"],
                "info": ["Schema version", "Data Hub base"]}

passes, failures = [], []


def ok(name, detail=""):
    passes.append((name, detail))


def fail(name, detail):
    failures.append((name, detail))


def check(name, cond, detail_ok, detail_fail):
    (ok if cond else fail)(name, detail_ok if cond else detail_fail)


def names(spec):
    return [f["lark"]["name"] for f in spec["fields"]]


# [part A]

def part_a(schema):
    check("A1 schema_version", isinstance(schema.get("schema_version"), int),
          "schema_version %s" % schema.get("schema_version"), "schema_version is not an integer")
    regs = schema.get("registries", {})
    tr = regs.get("table", {})
    missing = [n for n in PLAN_TABLE if n not in names(tr)]
    check("A2 Table Registry columns", not missing, "%d columns" % len(names(tr)), "missing %s" % missing)
    owner_flags = [f["lark"]["name"] for f in tr["fields"] if f.get("owner_only")]
    check("A2 owner-only columns (approval, and Q13's Staff may read)", sorted(owner_flags) == sorted(PLAN_TABLE_OWNER_ONLY),
          ", ".join(owner_flags), "owner_only on %s, want %s" % (owner_flags, PLAN_TABLE_OWNER_ONLY))
    mr = regs.get("machine", {})
    missing = [n for n in PLAN_MACHINE if n not in names(mr)]
    check("A3 Machine Registry columns", not missing, "%d columns" % len(names(mr)), "missing %s" % missing)
    kind = [f for f in mr["fields"] if f["lark"]["name"] == "Kind"][0]["lark"]
    kinds = [o["name"] for o in kind.get("options", [])]
    check("A3 Kind is U15's closed list, six with Q3's Auditor", kinds == U15_KINDS and kind.get("multiple") is False,
          ", ".join(kinds), "Kind options %s" % kinds)
    br = regs.get("brain", {})
    missing = [n for n in PLAN_BRAIN if n not in names(br)]
    check("A4 Brain Registry columns", not missing, "%d columns" % len(names(br)), "missing %s" % missing)
    info = schema.get("registry_info", {})
    check("A4 Registry Info holds Schema version", "Schema version" in names(info),
          ", ".join(names(info)), "no Schema version column")
    papp = [f for f in br.get("fields", []) if f["lark"]["name"] == "Person app"]
    papp = papp[0] if papp else {"plan": "", "lark": {"description": ""}}
    check("A10 Person app is App ID only, never the App Secret",
          "App ID only" in papp["lark"]["description"] and "Never the App Secret" in papp["lark"]["description"]
          and papp.get("plan") == "U25; S4", "description and plan 'U25; S4'",
          "plan %r, description %r" % (papp.get("plan"), papp["lark"]["description"]))
    stamp = [(f["lark"]["name"], f["lark"]["type"]) for f in schema["source_table_stamp"]["fields"]]
    check("A5 Source-table stamp", stamp == STAMP, ", ".join(n for n, _ in stamp), "stamp is %s" % stamp)

    bad = []
    tables = [("Registry Info", info), ("stamp", schema["source_table_stamp"])] + \
             [(v["table_name"], v) for v in regs.values()]
    for label, spec in tables:
        ns = names(spec)
        if len(ns) != len(set(ns)):
            bad.append("%s has duplicate column names" % label)
        for f in spec["fields"]:
            if not f["lark"].get("description"):
                bad.append("%s.%s has no description" % (label, f["lark"]["name"]))
    text = SCHEMA.read_text(encoding="utf-8")
    prose = re.sub(r'"--[a-z-]+', "", text)
    if "\u2014" in prose or re.search(r"(?<![-\w])--(?![-\w])|\w--\w|\s--\s", prose):
        bad.append("em dash or double hyphen in schema prose")
    check("A6 descriptions, unique names, punctuation", not bad, "clean", "; ".join(bad))

    missing = []
    for key, cols in READ_BY_NAME.items():
        spec = info if key == "info" else regs[key]
        missing += ["%s.%s" % (key, c) for c in cols if c not in names(spec)]
    check("A7 columns read by name exist", not missing, "%d names" % sum(map(len, READ_BY_NAME.values())),
          "registry.py reads %s, absent from the schema" % missing)
    route = [f for f in mr["fields"] if f["lark"]["name"] == "Route"][0]["lark"]
    routes = [o["name"] for o in route.get("options", [])]
    check("A8 Route is U17's three Pipe routes", routes == U17_ROUTES and route.get("multiple") is False
          and all(w in route.get("description", "") for w in U17_ROUTES),
          ", ".join(routes), "Route options %s" % routes)
    check("A8 Approval fails closed in the grammar",
          schema["line_grammar"].get("approval_fail_closed") is True,
          "approval_fail_closed true", "line_grammar.approval_fail_closed is not true")
    part_a_readers(schema)


def load_registry_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("registry", str(SCRIPT))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def part_a_readers(schema):
    r = load_registry_module()
    verbs = schema["line_grammar"]["verbs"]
    cols = {"delivery date", "Amount (RM)", "送货日期", "amount"}
    good = {
        "creates": [{"action": "creates"}],
        "changes": [{"action": "changes"}],
        "changes delivery date": [{"action": "changes", "field": "delivery date"}],
        "changes (送货日期)": [{"action": "changes", "field": "送货日期"}],
        "changes Amount (RM)": [{"action": "changes", "field": "Amount (RM)"}],
        "Creates\n\nchanges": [{"action": "creates"}, {"action": "changes"}],
        "": [],
    }
    wrong = [s for s, want in good.items() if r.read_approval(s, cols) != (want, [])]
    check("A9 Approval lines that read", not wrong, "%d cases" % len(good), "misread %s" % wrong)
    # Every one of these must come back bad, so the table fails closed (U23).
    bad = {
        "creates Order": "not 'creates'",
        "approve all": "not 'creates'",
        "creates (x)": "not 'creates'",
        "需要批准": "not 'creates'",
        "changes ()": "empty brackets",
        "changes any": "is not a field",
        "changes all": "is not a field",
        "changes ALL": "is not a field",
        "changes *": "is not a field",
        "changes amount, delivery date": "not a list",
        "changes amount，送货日期": "not a list",
        "changes amount、送货日期": "not a list",
        "changes Amout": "no column 'Amout'",
        "changes Invoice (amount)": "no column 'Invoice (amount)'",
        "changes amount (RM)": "no column 'amount (RM)'",
    }
    leaked = []
    for s, why in bad.items():
        got = r.read_approval("creates\n" + s, cols)
        if got[0] != [{"action": "creates"}] or len(got[1]) != 1 or why not in got[1][0] \
                or not got[1][0].startswith(s + ": "):
            leaked.append((s, got[1]))
    check("A9 Approval lines that do not read come back with a reason", not leaked,
          "%d cases" % len(bad), "not reported right: %s" % leaked)
    got = r.read_approval("creates\nchanges\nchanges amount", None, "Table ID is blank")
    check("A9 a field that cannot be checked is a bad line, never a silent pass",
          got[0] == [{"action": "creates"}, {"action": "changes"}] and len(got[1]) == 1
          and "cannot be checked: Table ID is blank" in got[1][0],
          "creates and bare changes kept, the field line reported", "got %s" % (got,))
    check("A9 fail closed is every write", r.FAIL_CLOSED == [{"action": "creates"}, {"action": "changes"}],
          "creates + changes (any field)", "FAIL_CLOSED is %s" % r.FAIL_CLOSED)
    acts = {
        "creates Invoice": [{"table": "Invoice", "action": "creates"}],
        "changes Invoice": [{"table": "Invoice", "action": "changes"}],
        "changes Order (送货日期)": [{"table": "Order", "action": "changes", "field": "送货日期"}],
        "changes Sales Order (Amount (RM))": [{"table": "Sales Order", "action": "changes",
                                               "field": "Amount (RM)"}],
        "changes Orders (2024) (amount)": [{"table": "Orders (2024)", "action": "changes",
                                            "field": "amount"}],
    }
    wrong = [s for s, want in acts.items() if r.read_actions(s, verbs) != (want, [])]
    check("A9 Actions grants keep their field", not wrong, "%d cases" % len(acts), "misread %s" % wrong)
    bad_acts = ["creates Invoice (status)", "deletes Invoice", "changes", "creates", "changes Order ()",
                "changes Order (any)", "changes Order (a, b)", "changes Order (a))", "changes Order (a"]
    leaked = []
    for s in bad_acts:
        g = r.read_actions(s, verbs)
        if g[0] != [] or len(g[1]) != 1:
            leaked.append((s, g))
    check("A9 Actions lines that do not read grant nothing", not leaked, "%d cases" % len(bad_acts),
          "granted or unreported: %s" % leaked)


def run_script(args, env, lark_bin=FAKE):
    proc = subprocess.run([sys.executable, str(SCRIPT), "--lark-bin", str(lark_bin)] + args,
                          capture_output=True, text=True, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def part_b(schema):
    if not FAKE.exists():
        fail("B fake lark-cli", "%s missing" % FAKE)
        return
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"))
        state = os.path.join(tmp, "registry-state.json")

        code, out = run_script(["create", "--company", "Fixture Co", "--state", state], env)
        check("B1 create builds and reads back", code == 0 and "PASS" in out,
              "exit 0, PASS", "exit %s: %s" % (code, out[-600:]))
        at = out.find("Building in tenant fixture_tenant")
        check("B1 create prints the tenant before the first write",
              0 <= at < out.find("1. registry Base"), "tenant line comes first", "output: %s" % out[:300])
        closed_line = ("link sharing closed, external access (inviting people outside the company) closed, "
                       "re-sharing (who can add people) collaborator_full_access, making a copy only_full_access, "
                       "downloading, exporting and printing only_full_access")
        reg_line = "sharing on 'Fixture Co Registry': " + closed_line
        hub_line = "sharing on 'Fixture Co Data Hub': " + closed_line
        check("B1 each Base's sharing set right after its own create",
              0 <= out.find(reg_line) < out.find("2. Data Hub Base") < out.find(hub_line)
              < out.find("3. Registry Info"),
              "registry closed before the Data Hub exists, Data Hub before anything else",
              "output: %s" % out[:900])
        if code != 0:
            return
        st = json.loads(Path(state).read_text())
        check("B1 two Bases", st["registry_base"]["token"] != st["data_hub_base"]["token"],
              "registry %s, Data Hub %s" % (st["registry_base"]["token"], st["data_hub_base"]["token"]),
              "same token")
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        shares = [[lark["bases"][st[k]["token"]][f] for f in SHARING_V1] for k in ("registry_base", "data_hub_base")]
        check("B1 all sharing settings closed in the fake", shares == [SHARING_CLOSED] * 2,
              "%s on both" % SHARING_CLOSED, str(shares))

        code, out = run_script(["check", "--state", state], env)
        check("B2 check passes", code == 0, "exit 0", "exit %s: %s" % (code, out[-400:]))

        # Reopen each of the three behind the script's back: check must name it,
        # and close-sharing must shut it again.
        reopen = [("registry_base", "link_share_entity", "tenant_readable", "link sharing is tenant_readable"),
                  ("data_hub_base", "external_access", True, "external access (inviting people outside the "
                                                             "company) is open"),
                  ("registry_base", "share_entity", "anyone", "re-sharing (who can add people) is "
                                                               "collaborator_can_view"),
                  ("data_hub_base", "security_entity", "anyone_can_view",
                   "downloading, exporting and printing is anyone_can_view")]
        for key, setting, value, words in reopen:
            lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
            lark["bases"][st[key]["token"]][setting] = value
            Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
            code, out = run_script(["check", "--state", state], env)
            check("B3 check catches %s reopened" % setting, code == 1 and words in out
                  and st[key]["name"] in out, "exit 1, '%s'" % words, "exit %s: %s" % (code, out[-400:]))
            code, out = run_script(["close-sharing", "--token", st[key]["token"]], env)
            code2, out2 = run_script(["check", "--state", state], env)
            check("B3 close-sharing shuts %s again" % setting, code == 0 and code2 == 0,
                  "exit 0, check passes", "exit %s/%s: %s %s" % (code, code2, out[-200:], out2[-200:]))

        code, out = run_script(["schema-version", "--state", state], env)
        check("B4 schema-version matches", code == 0, "exit 0", "exit %s: %s" % (code, out))
        for cell, side in ((schema["schema_version"] - 1, "Update the registry"),
                           (schema["schema_version"] + 1, "Update this side")):
            lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
            rows = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["info"]]["records"]
            next(iter(rows.values()))["Schema version"] = cell
            Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
            code, out = run_script(["schema-version", "--state", state], env)
            check("B4 refuses registry at %s and names the side" % cell, code == 4 and side in out,
                  "exit 4, '%s'" % side, "exit %s: %s" % (code, out))
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        rows = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["info"]]["records"]
        next(iter(rows.values()))["Schema version"] = schema["schema_version"]
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))

        code, out = run_script(["add-registry", "machine", "--state", state], env)
        check("B5 add-registry machine", code == 0, "exit 0", "exit %s: %s" % (code, out[-300:]))
        st = json.loads(Path(state).read_text())
        check("B5 state records Machine Registry", "machine" in st["tables"],
              st["tables"].get("machine", ""), "state file has no machine table")
        if "machine" not in st["tables"]:
            return
        code, out = run_script(["check", "--state", state], env)
        check("B5 check covers Machine Registry", code == 0 and "Machine Registry" in out,
              "exit 0", "exit %s: %s" % (code, out[-300:]))

        # A registry still carrying the old Route words: check must name the column.
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        mfields = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["machine"]]["fields"]
        route = next(f for f in mfields if f["name"] == "Route")
        saved = route["options"]
        route["options"] = [{"name": "pull"}, {"name": "file"}, {"name": "hand"}]
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        code, out = run_script(["check", "--state", state], env)
        check("B5 check catches old Route options", code == 1 and "'Route' offers" in out,
              "exit 1, names Route", "exit %s: %s" % (code, out[-300:]))
        route["options"] = saved
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))

        hub = st["data_hub_base"]["token"]
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        default_tbl = next(iter(lark["bases"][hub]["tables"]))
        for n in (1, 2):
            code, out = run_script(["stamp-source-table", "--state", state, "--table-id", default_tbl], env)
            check("B6 stamp-source-table run %d" % n, code == 0, "exit 0", "exit %s: %s" % (code, out[-300:]))
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        cols = [f["name"] for f in lark["bases"][hub]["tables"][default_tbl]["fields"]]
        check("B6 stamp is idempotent", all(cols.count(n) == 1 for n, _ in STAMP),
              "each of the three once", "columns %s" % cols)

        # Table Registry rows against a real Data Hub table, one machine, one brain.
        code, out = run_script(["add-registry", "brain", "--state", state], env)
        check("B7 add-registry brain", code == 0, "exit 0", "exit %s: %s" % (code, out[-300:]))
        st = json.loads(Path(state).read_text())
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        # One Data Hub table per row; 'Note' is named with odd case and spacing
        # on purpose (T9: names compare with case and spacing ignored).
        hub_cols = [{"id": "fldDD", "name": "delivery date", "type": "datetime"},
                    {"id": "fldAM", "name": "amount", "type": "number"}]
        for tid, tname in (("tblORDER", "Order"), ("tblINVOICE", "Invoice"), ("tblPAYMENT", "Payment"),
                           ("tblQUOTE", "Quote"), ("tblNOTE", "  note "), ("tblRECEIPT", "Receipt")):
            lark["bases"][hub]["tables"][tid] = {"name": tname, "fields": [dict(c) for c in hub_cols],
                                                 "records": {}}
        base = lark["bases"][st["registry_base"]["token"]]["tables"]
        tan, lee, lim = ([{"id": "ou_%s" % n, "name": n}] for n in ("Tan", "Lee", "Lim"))
        rows = base[st["tables"]["table"]]["records"]
        rows["recT1"] = {"Table": "Order", "Table ID": "tblORDER", "Approval": "creates\nchanges delivery date",
                         "Approver": tan, "Backup approver": lee}
        rows["recT2"] = {"Table": "Invoice", "Table ID": "tblINVOICE",
                         "Approval": "changes amount\napprove everything", "Approver": lim, "Backup approver": lee}
        rows["recT3"] = {"Table": "Receipt", "Approval": "changes amount", "Approver": tan, "Backup approver": lee}
        rows["recT4"] = {"Table": "Payment", "Table ID": "tblPAYMENT", "Approver": tan, "Backup approver": lee,
                         "Approval": "changes amount, delivery date\nchanges any\nchanges Invoice (amount)\nchanges Amout"}
        rows["recT5"] = {"Table": "Quote", "Table ID": "tblQUOTE", "Approval": "creates"}
        rows["recT6"] = {"Table": "Note", "Table ID": "tblNOTE", "Approval": "changes amount",
                         "Approver": tan, "Backup approver": lee}
        # F10: the ID names another table that happens to have the column.
        rows["recT8"] = {"Table": "Shipment", "Table ID": "tblORDER", "Approval": "creates\nchanges amount",
                         "Approver": tan, "Backup approver": lee}
        rows["recT7"] = {"Table": "Refund", "Table ID": "tblNOWHERE", "Approval": "changes amount",
                         "Approver": tan, "Backup approver": lee}
        base[st["tables"]["machine"]]["records"]["recM1"] = {
            "Name": "Accounting app pipe", "Kind": ["Pipe"], "Source": "Accounting app",
            "Route": ["api"], "Installed": "2026-11-20 00:00:00",
            "Actions": "creates Invoice\nchanges Invoice\nchanges Order (送货日期)\ndeletes Invoice\nchanges Order ()"}
        base[st["tables"]["brain"]]["records"]["recB1"] = {"Brain": "Tan", "Person app": "cli_a1b2c3d4e5f6a7b8"}
        base[st["tables"]["brain"]]["records"]["recB2"] = {"Brain": "Lim", "Person app": "s3cr3tValueNotAnId"}
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        out_path = os.path.join(tmp, "built-state.json")
        code, out = run_script(["built-state", "--state", state, "--out", out_path], env)
        bs = json.loads(Path(out_path).read_text()) if code == 0 else {}
        closed = lambda who: [{"action": "creates", "approver": who}, {"action": "changes", "approver": who}]
        want_t = {
            "Order": {"name": "Order", "approvals": [{"action": "creates", "approver": "Tan"},
                      {"action": "changes", "approver": "Tan", "field": "delivery date"}]},
            "Invoice": {"name": "Invoice", "approvals": closed("Lim"),
                        "approval_errors": ["approve everything: not 'creates', 'changes' or 'changes <field>'"]},
            "Receipt": {"name": "Receipt", "approvals": closed("Tan"),
                        "approval_errors": ["changes amount: the field cannot be checked: Table ID is blank"]},
            "Payment": {"name": "Payment", "approvals": closed("Tan"), "approval_errors": [
                "changes amount, delivery date: one field per line, not a list",
                "changes any: 'any' is not a field: write 'changes' alone for any field",
                "changes Invoice (amount): no column 'Invoice (amount)' in this table "
                "(Approval names the field only: the row is already the table)",
                "changes Amout: no column 'Amout' in this table"]},
            "Quote": {"name": "Quote", "approvals": [{"action": "creates"}],
                      "approvers_missing": ["Approver", "Backup approver"]},
            "Note": {"name": "Note", "approvals": [{"action": "changes", "field": "amount", "approver": "Tan"}]},
            "Shipment": {"name": "Shipment", "approvals": closed("Tan"), "approval_errors": [
                "changes amount: the field cannot be checked: Table ID tblORDER is the Data Hub table "
                "'Order', not 'Shipment'"]},
            "Refund": {"name": "Refund", "approvals": closed("Tan"), "approval_errors": [
                "changes amount: the field cannot be checked: Table ID tblNOWHERE is not a table in the Data Hub"]},
        }
        got_t = {e["name"]: e for e in bs.get("tables", [])}
        want_m = [{"kind": "Pipe", "name": "Accounting app pipe", "source": "Accounting app",
                   "installed": "2026-11-20", "route": "api",
                   "grants": [{"table": "Invoice", "action": "creates"}, {"table": "Invoice", "action": "changes"},
                              {"table": "Order", "action": "changes", "field": "送货日期"}],
                   "action_errors": ["deletes Invoice: verb 'deletes' is not one of creates, changes",
                                     "changes Order (): empty brackets name no field"]}]
        check("B7 built-state runs", code == 0, "exit 0", "exit %s: %s" % (code, out[-300:]))
        check("B7 built-state version and schema", bs.get("built_state_version") == 1
              and bs.get("registry_schema") == schema["schema_version"], "1, schema %s" % schema["schema_version"],
              "got %s / %s" % (bs.get("built_state_version"), bs.get("registry_schema")))
        # role, fields and views are what align_records.py checks against (core r1 F2,
        # F7); they are checked on their own below, the approval reading here
        extra = ("role", "fields", "views", "formula_checkboxes")
        readable = [e for e in bs.get("tables", []) if e["name"] in ("Order", "Invoice")]
        check("B7 built-state carries each readable table's real columns and views; an unreadable one gets none",
              len(readable) == 2 and all(isinstance(e.get("fields"), list) and isinstance(e.get("views"), list)
                                         for e in readable)
              and not any("fields" in e or "views" in e for e in bs.get("tables", []) if e["name"] == "Receipt"),
              "fields and views on Order and Invoice, none on Receipt (its Table ID names no table)", json.dumps([{k: e.get(k) for k in ("name",) + extra}
                                                             for e in bs.get("tables", [])], ensure_ascii=False)[:300])
        got_t = {n: {k: v for k, v in e.items() if k not in extra} for n, e in got_t.items()}
        for name, want in want_t.items():
            check("B7 table %s" % name, got_t.get(name) == want, json.dumps(want, ensure_ascii=False)[:120],
                  "got %s" % json.dumps(got_t.get(name), ensure_ascii=False)[:500])
        check("B7 grants keep their field, bad lines grant nothing", bs.get("machines") == want_m,
              "changes Order (送货日期) kept; two bad lines reported",
              "got %s" % json.dumps(bs.get("machines"), ensure_ascii=False)[:500])
        check("B7 built-state says so out loud", all(w in out for w in (
              "approve everything", "Table ID is blank", "changes Amout", "deletes Invoice",
              "'Quote' has Approval set but no Approver or Backup approver")),
              "bad lines and missing approvers printed", "output: %s" % out[-500:])

        code, out = run_script(["check", "--state", state], env)
        musts = ["every write to Invoice needs approval", "every write to Receipt needs approval",
                 "Table ID is blank", "no column 'Amout'", "every write to Refund needs approval",
                 "'Quote': Approval is set but Approver is empty",
                 "'Quote': Approval is set but Backup approver is empty",
                 "deletes Invoice: verb", "changes Order (): empty brackets",
                 "Brain Registry 'Lim': Person app 's3cr...' is not an App ID",
                 "Table Registry 'Shipment': Table ID tblORDER is the Data Hub table 'Order'",
                 "Table Registry 'Refund': Table ID tblNOWHERE is not a table in the Data Hub"]
        missing = [m for m in musts if m not in out]
        check("B7 check names every bad line, missing approver and Person app", code == 1 and not missing,
              "exit 1, %d named" % len(musts), "exit %s, missing %s: %s" % (code, missing, out[-600:]))
        check("B7 check leaves the good rows alone", "Registry 'Order'" not in out and "'Note'" not in out
              and "'Tan'" not in out, "Order, Note, Tan not named", "output: %s" % out[-600:])

        # F9: a stale description in Lark is named by check and rewritten by
        # refresh-descriptions, which keeps the field's id and other settings.
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        regt = lark["bases"][st["registry_base"]["token"]]["tables"]
        papp = next(f for f in regt[st["tables"]["brain"]]["fields"] if f["name"] == "Person app")
        papp_id = papp["id"]
        papp["description"] = "App ID of this person's own Lark app. (old text)"
        route = next(f for f in regt[st["tables"]["machine"]]["fields"] if f["name"] == "Route")
        route["description"] = "old route text"
        route["options"] = [{"name": "pull"}, {"name": "file"}, {"name": "hand"}]
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        code, out = run_script(["check", "--state", state], env)
        check("B10 check names a stale description", code == 1 and
              "column 'Person app' description in Lark differs from registry-schema.json" in out,
              "exit 1, names Person app", "exit %s: %s" % (code, out[-400:]))
        code, out = run_script(["refresh-descriptions", "--state", state], env)
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        regt = lark["bases"][st["registry_base"]["token"]]["tables"]
        papp = next(f for f in regt[st["tables"]["brain"]]["fields"] if f["name"] == "Person app")
        route = next(f for f in regt[st["tables"]["machine"]]["fields"] if f["name"] == "Route")
        want_desc = next(f["lark"]["description"] for f in schema["registries"]["brain"]["fields"]
                         if f["name"] == "Person app")
        check("B10 refresh-descriptions rewrites only the description",
              papp["description"] == want_desc and papp["id"] == papp_id and papp["type"] == "text"
              and "rewrote the description of Brain Registry 'Person app'" in out,
              "Person app text now the schema's, same field id", "field %s: %s" % (papp, out[-300:]))
        check("B10 refresh-descriptions leaves a column with other options alone",
              route["description"] == "old route text" and "skipped Machine Registry 'Route'" in out
              and code == 1, "Route skipped, still old, exit 1",
              "exit %s, Route %s: %s" % (code, route, out[-300:]))
        # F12: the same rewrite on a user, a number, a checkbox and a datetime
        # column keeps everything but the description.
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        regt = lark["bases"][st["registry_base"]["token"]]["tables"]
        picks = [("table", "Approver"), ("table", "Overdue hours"), ("table", "Backup"),
                 ("machine", "Installed")]
        before = {}
        for kind, name in picks:
            f = next(f for f in regt[st["tables"][kind]]["fields"] if f["name"] == name)
            f["description"] = "stale"
            before[name] = {k: v for k, v in f.items() if k != "description"}
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        code, out = run_script(["refresh-descriptions", "--state", state], env)
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        regt = lark["bases"][st["registry_base"]["token"]]["tables"]
        drift = []
        for kind, name in picks:
            f = next(f for f in regt[st["tables"][kind]]["fields"] if f["name"] == name)
            spec = schema["registries"][kind]
            want = next(x["lark"]["description"] for x in spec["fields"] if x["name"] == name)
            if f["description"] != want or {k: v for k, v in f.items() if k != "description"} != before[name]:
                drift.append((name, f))
        check("B10 refresh-descriptions on user, number, checkbox and datetime columns", not drift
              and out.count("rewrote the description") == 4,
              "four rewritten, every other property the same", "drift %s: %s" % (drift, out[-300:]))
        route_spec = next(f["lark"] for f in schema["registries"]["machine"]["fields"] if f["name"] == "Route")
        route.update({"options": route_spec["options"], "description": route_spec["description"]})
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))

        code, out = run_script(["create", "--company", "Fixture Co", "--state", state], env)
        check("B8 second create refused", code == 2 and "REFUSED" in out, "exit 2", "exit %s: %s" % (code, out))

    # F6: the Data Hub create fails after the registry Base exists.
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"), FAKE_FAIL_BASE_CREATE="2")
        state = os.path.join(tmp, "registry-state.json")
        code, out = run_script(["create", "--company", "Fixture Co", "--state", state], env)
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        shares = [[b[f] for f in SHARING_V1] for b in lark["bases"].values()]
        check("B9 a failed Data Hub create leaves the registry Base closed",
              code == 3 and shares == [SHARING_CLOSED],
              "exit 3, the one Base closed on every setting",
              "exit %s, link sharing %s: %s" % (code, shares, out[-300:]))


# [part S]

WRITES = ("permission.public patch", "+base-create", "+table-create", "+record-upsert",
          "+field-create", "+field-update")


def _bases_open(fake_state, tokens):
    """Tokens among `tokens` whose sharing is not fully closed in the fake."""
    return [tok for tok in tokens
            if [fake_state["bases"][tok][f] for f in SHARING_V1] != SHARING_CLOSED]


def _load(path):
    return json.loads(Path(path).read_text()) if os.path.exists(path) else None


def _state_tokens(st):
    return [st[k]["token"] for k in ("registry_base", "data_hub_base") if st and k in st]


def part_sweep(schema):
    if not NTH.exists():
        fail("S fault wrapper", "%s missing" % NTH)
        return
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"),
                   NTH_COUNTER=os.path.join(tmp, "n"), NTH_MODE="none")
        code, out = run_script(["create", "--company", "Fixture Co", "--state",
                                os.path.join(tmp, "s.json")], env, NTH)
        calls = int(Path(env["NTH_COUNTER"]).read_text())
    check("S a clean create through the wrapper", code == 0, "%d lark-cli calls" % calls,
          "exit %s: %s" % (code, out[-300:]))
    if code != 0:
        return
    for mode in ("blip", "outage", "lost"):
        bad, orphans, resumed_first = [], [], 0
        for n in range(1, calls + 1):
            with tempfile.TemporaryDirectory() as tmp:
                state = os.path.join(tmp, "registry-state.json")
                env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"),
                           NTH_COUNTER=os.path.join(tmp, "n"), NTH_LOG=os.path.join(tmp, "log"),
                           NTH_MODE=mode, NTH_AT=str(n))
                ok_env = dict(env, NTH_MODE="none")
                where = "%s N=%d" % (mode, n)
                code1, out1 = run_script(["create", "--company", "Fixture Co", "--state", state], env, NTH)
                outs = [out1]
                st = _load(state)
                if code1 != 0 and "Next: " not in out1:
                    bad.append("%s: create stopped (exit %s) without a Next line: %s" % (where, code1, out1[-200:]))
                if mode == "blip":
                    still = _bases_open(_load(env["FAKE_LARK_STATE"]) or {"bases": {}}, _state_tokens(st))
                    if still:
                        bad.append("%s: Base(s) %s open right after the failed run" % (where, still))
                partial = st is not None and not all(
                    k in st for k in ("registry_base", "data_hub_base")) or (st or {}).get("complete") is False
                if st is not None:
                    c, o = run_script(["check", "--state", state], ok_env, NTH)
                    outs.append(o)
                    if partial and not (c == 1 and "Run `python3 registry.py create --company" in o):
                        bad.append("%s: check on a half-built state: exit %s: %s" % (where, c, o[-200:]))
                    c, o = run_script(["schema-version", "--state", state], ok_env, NTH)
                    outs.append(o)
                    if partial and not (c == 2 and "not finished" in o):
                        bad.append("%s: schema-version on a half-built state: exit %s: %s" % (where, c, o[-200:]))
                had = _state_tokens(st)
                mark = int(Path(env["NTH_COUNTER"]).read_text())
                code2, out2 = run_script(["create", "--company", "Fixture Co", "--state", state], ok_env, NTH)
                outs.append(out2)
                finished = st is not None and st.get("complete") is not False and all(
                    k in st for k in ("registry_base", "data_hub_base"))
                if code1 == 0 or finished:
                    if code2 != 2 or "registry.py check" not in out2:
                        bad.append("%s: re-run on a finished build: exit %s: %s" % (where, code2, out2[-200:]))
                elif code2 != 0:
                    bad.append("%s: re-run did not finish: exit %s: %s" % (where, code2, out2[-300:]))
                if code1 != 0 and not finished and had:
                    log = [line.split(" ", 1)[1] for line in Path(env["NTH_LOG"]).read_text().splitlines()
                           if int(line.split(" ", 1)[0]) > mark]
                    writes = [w for w in log if any(x in w for x in WRITES)]
                    first = writes[:len(had)]
                    if not first or not all("permission.public patch" in w for w in first[:1]):
                        bad.append("%s: resumed create's first write was %s, not a sharing patch" % (where, first[:1]))
                    else:
                        resumed_first += 1
                c, o = run_script(["check", "--state", state], ok_env, NTH)
                outs.append(o)
                if c != 0:
                    bad.append("%s: check after the re-run: exit %s: %s" % (where, c, o[-300:]))
                st = _load(state)
                fake = _load(env["FAKE_LARK_STATE"])
                still = _bases_open(fake, _state_tokens(st))
                if still:
                    bad.append("%s: Base(s) %s left open" % (where, still))
                extra = [tok for tok in fake["bases"] if tok not in _state_tokens(st)]
                if extra:
                    orphans.append("N=%d %s" % (n, ", ".join(fake["bases"][x]["name"] for x in extra)))
                    if mode != "lost" or "Lark made it before the connection dropped" not in out1:
                        bad.append("%s: Base(s) %s not in the state file" % (where, extra))
                crashed = [o for o in outs if "Traceback" in o]
                if crashed:
                    bad.append("%s: crashed: %s" % (where, crashed[0][-300:]))
        check("S %s at every call position" % mode, not bad,
              "%d positions; resumed builds that closed sharing first: %d%s" % (
                  calls, resumed_first, "; Bases Lark made whose answer was lost (named in the "
                  "Next line): %s" % "; ".join(orphans) if orphans else ""),
              "%d problems: %s" % (len(bad), " | ".join(bad[:4])))


# [part C]

def lark(profile, args):
    cmd = ["lark-cli"] + args + ["--profile", profile, "--as", "user"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    text = proc.stdout or proc.stderr
    env = json.loads(text[text.find("{"):]) if "{" in text else {}
    if not env.get("ok"):
        raise RuntimeError("%s: %s" % (" ".join(args[:3]), json.dumps(env.get("error"))[:300]))
    return env.get("data") or {}


def part_c(schema, state_path, profile):
    st = json.loads(Path(state_path).read_text())
    reg, hub = st["registry_base"]["token"], st["data_hub_base"]["token"]
    try:
        r = lark(profile, ["base", "+base-get", "--base-token", reg])
        h = lark(profile, ["base", "+base-get", "--base-token", hub])
        check("C1 two separate Bases", reg != hub and r and h,
              "%s and %s both read" % (reg, hub), "same token or unreadable")
    except RuntimeError as exc:
        fail("C1 two separate Bases", str(exc))
        return
    for label, tok in (("registry", reg), ("Data Hub", hub)):
        try:
            data = lark(profile, ["drive", "permission.public", "get", "--token", tok, "--type", "bitable"])
            pp = data.get("permission_public") or data
            got = [pp.get(k) for k in SHARING_V1]
            check("C2 %s sharing closed (U28, U31)" % label, got == SHARING_CLOSED,
                  "link closed, external access false, re-sharing and copy/print only_full_access",
                  "reads %s" % dict(zip(SHARING_V1, got)))
        except RuntimeError as exc:
            fail("C2 %s sharing" % label, str(exc))

    tables = lark(profile, ["base", "+table-list", "--base-token", reg]).get("tables", [])
    by_id = {t.get("table_id") or t.get("id"): t for t in tables}
    specs = {"info": schema["registry_info"], "table": schema["registries"]["table"]}
    for k in ("machine", "brain"):
        if k in st["tables"]:
            specs[k] = schema["registries"][k]
    for key, spec in specs.items():
        tid = st["tables"][key]
        if tid not in by_id:
            fail("C3 %s" % spec["table_name"], "table %s not in the registry Base" % tid)
            continue
        fields = lark(profile, ["base", "+field-list", "--base-token", reg, "--table-id", tid]).get("fields", [])
        live = {f.get("field_name") or f.get("name"): str(f.get("type")).lower() for f in fields}
        live_opts = {f.get("field_name") or f.get("name"): sorted(o.get("name") for o in f.get("options") or [])
                     for f in fields}
        want = {f["lark"]["name"]: f["lark"]["type"] for f in spec["fields"]}
        diff = []
        for n, t in want.items():
            if n not in live:
                diff.append("missing %s" % n)
            elif live[n] != t:
                diff.append("%s is %s not %s" % (n, live[n], t))
        for f in spec["fields"]:
            opts = f["lark"].get("options")
            n = f["lark"]["name"]
            if opts and n in live and live_opts[n] != sorted(o["name"] for o in opts):
                diff.append("%s offers %s" % (n, live_opts[n]))
        diff += ["extra %s" % n for n in live if n not in want]
        check("C3 %s columns equal the schema" % spec["table_name"], not diff,
              "%d columns" % len(want), "; ".join(diff))

    data = lark(profile, ["base", "+record-list", "--base-token", reg, "--table-id", st["tables"]["info"],
                          "--format", "json"])
    rows, cols = data.get("data") or [], data.get("fields") or []
    cell = rows[0][cols.index("Schema version")] if len(rows) == 1 and "Schema version" in cols else None
    try:
        cell = int(float(cell))
    except (TypeError, ValueError):
        pass
    check("C4 Schema version cell", cell == schema["schema_version"], "reads %s" % cell,
          "reads %r with %d rows, schema says %s" % (cell, len(rows), schema["schema_version"]))

    hub_tables = lark(profile, ["base", "+table-list", "--base-token", hub]).get("tables", [])
    hub_names = {t.get("table_name") or t.get("name") for t in hub_tables}
    stray = [s["table_name"] for s in specs.values() if s["table_name"] in hub_names]
    check("C5 no registry table in the Data Hub", not stray, "Data Hub tables: %s" % sorted(hub_names),
          "found %s" % stray)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="a real registry-state.json (Part C)")
    ap.add_argument("--profile", help="lark-cli profile for Part C")
    args = ap.parse_args()
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    part_a(schema)
    part_b(schema)
    part_sweep(schema)
    if args.state:
        if not args.profile:
            print("FAIL - Part C needs --profile (never the default profile)")
            return 1
        part_c(schema, args.state, args.profile)
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    if failures:
        print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
        return 1
    print("\n%d checks, %d passed, 0 failed%s" % (total, total, "" if args.state else " (Part C not run: no --state)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
