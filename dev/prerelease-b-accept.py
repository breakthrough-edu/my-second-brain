#!/usr/bin/env python3
"""
prerelease-b-accept.py: the msb half of the pre-release build, writer B's items, against the fakes (no network,
no Lark).

WHAT IT CHECKS
    K   the knowledge map (skills/breakthrough-knowledge-map/scripts/knowledge_map.py): the Knowledge Map table
        made by add-registry knowledge; needs (the SOPs' Read first pages, missing ones ranked by steps); set
        (keep, assign, Not us as Dropped and kept, an Outside row, and the refusals: a home outside a publishable
        layer, two topics holding one folder, an Outside row carrying a key, a joiner's state); Needed by written
        from the SOPs; print (gaps: no owner, owner Left, missing pages ranked, each brain's last push from one
        fetch of its subtree root); pull (my topics, outside entries, handed to someone else, the frontmatter
        wiki-sync reads); move (one topic, every topic of one person) with Previous owner and the date; a company
        of one is told in one line.
    R   the registry: Machine Registry's Built by (register-machine --built-by, me by default, kept on an
        update) and Secret seen by (key-typed adds the person and reads the row back; a second time changes
        nothing; a registry made before the columns is refused, naming add-registry machine, which adds them).
    O   org.py share-to-app --kind Backup: registry view, Operations view, Data Hub full access; never Intake;
        before the company has Operations, registry and Data Hub only.
    B   the backup: Operations' Requests and Sharing Sweeps exported every run, kept in both places and read
        back, Machine Health never; a Data Hub of Mirrors only in a company still backs Requests up; verify reads
        the Operations files back. The log copy: *.log files of the config's log_dirs into logs/<computer>/ in
        both places, read back, other files named and skipped, the source never moved or cut, the newer copied
        over the older; a read-back mismatch and a missing folder are WARNINGs, never a failed run.

    $ python3 dev/prerelease-b-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
KM = MSB / "skills" / "breakthrough-knowledge-map" / "scripts" / "knowledge_map.py"
ORG_FAKE = REPO / "dev" / "fixtures" / "org" / "fake-lark-cli.py"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept_pb")
BA = load(REPO / "dev" / "backup-accept.py", "backup_accept_pb")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup

# A fake that answers `docs +fetch` (the subtree root's push stamp) and hands every other call to the org fake.
FETCH_FAKE = r'''#!%(python)s
import json, os, sys
args = sys.argv[1:]
if args[:2] == ["docs", "+fetch"]:
    url = args[args.index("--doc") + 1]
    pages = json.load(open(os.environ["FAKE_PAGES"])) if os.environ.get("FAKE_PAGES") else {}
    if url not in pages:
        print(json.dumps({"ok": False, "error": {"message": "document not found"}}))
        sys.exit(1)
    print(json.dumps({"ok": True, "data": {"document": {"content": pages[url]}}}))
    sys.exit(0)
os.execv(sys.executable, [sys.executable, %(fake)r] + args)
'''


def km(fx, *args, **env):
    e = dict(fx.env, **env)
    proc = subprocess.run([sys.executable, str(KM), "--lark-bin", fx.fetch] + list(args),
                          capture_output=True, text=True, env=e)
    return proc.returncode, proc.stdout + proc.stderr


SOP_A = """---
type: sop
owner: Chief
---
# Quote a customer

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 | Take the request | Sales | Sales | - | - | logged | [[Price list]], [[Quote template]] |
| 2 | Work out the price | Sales | Sales | - | - | priced | [[Price list]], [[SST rules]] |
| 3 | Send the quote | Sales | Sales | - | - | sent | [[Quote template]] |
"""
SOP_B = """---
type: sop
owner: Chief
---
# Apply for leave

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 | Ask | Staff | Staff | - | - | asked | [[Leave policy]] |
"""


def make_vault(root):
    wing = "04_ZZ-Business-Wing"
    files = {
        "%s/03_SOP/Quote-a-customer.md" % wing: SOP_A,
        "%s/03_SOP/Apply-for-leave.md" % wing: SOP_B,
        "%s/03_SOP/Sales/Price list.md" % wing: "---\ntype: sop\n---\n# Price list\n",
        "%s/01_Assets/Company-Policies/.keep" % wing: "",
        "99_Meta/structure-doctrine.md": "# Doctrine\n",
    }
    for rel, text in files.items():
        full = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        Path(full).write_text(text, encoding="utf-8")
    return wing


def km_rows(fx):
    st = fx.st()
    return {r.get("Topic"): r for r in fx.rows(st["registry_base"]["token"], st["tables"]["knowledge"])}


def ids_of(cell):
    return [v.get("id") for v in (cell or []) if isinstance(v, dict)]


# [K] the knowledge map

def part_k(tmp):
    fx = Fx(os.path.join(tmp, "k"))
    os.makedirs(fx.tmp)
    fx.fetch = os.path.join(fx.tmp, "fetch-lark-cli")
    Path(fx.fetch).write_text(FETCH_FAKE % {"python": sys.executable, "fake": str(ORG_FAKE)})
    os.chmod(fx.fetch, 0o755)
    setup(fx)
    vault = os.path.join(fx.tmp, "vault")
    wing = make_vault(vault)

    code, out = km(fx, "pull", vault, "--state", fx.state)
    check("K1 a company of one: pull says in one line that the map needs a second person, exit 5",
          code == 5 and "needs a second person" in out and not os.path.exists(os.path.join(vault, "99_Meta",
                                                                                           "knowledge-assignment.md")),
          "exit 5", "exit %s: %s" % (code, out[-300:]))
    assert fx.org("add-operations", "--state", fx.state)[0] == 0
    code, out = km(fx, "pull", vault, "--state", fx.state)
    check("K1 no Knowledge Map yet: pull says so and names add-registry knowledge, exit 5",
          code == 5 and "add-registry knowledge" in out, "exit 5", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("add-registry", "knowledge", "--state", fx.state)
    st = fx.st()
    check("K2 add-registry knowledge makes the Knowledge Map in the registry Base with the schema's columns",
          code == 0 and "knowledge" in st["tables"] and "PASS" in out, "made", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("check", "--state", fx.state)
    check("K2 registry check reads the Knowledge Map like every registry table", code == 0 and "Knowledge Map" in out,
          "check passes", "exit %s: %s" % (code, out[-400:]))

    code, out = km(fx, "needs", vault)
    lines = out.splitlines()
    check("K3 needs: every Read first page, missing ones named, most needed first, no Lark call",
          code == 0 and "4 Read first page(s) cited by the SOPs, 3 not written yet" in out
          and lines[1].split()[:3] == ["written", "Price", "list"] and "missing  SST rules" in out
          and "(2 steps: Quote-a-customer)" in out, "ranked", "exit %s: %s" % (code, out[-500:]))

    code, out = km(fx, "set", vault, "--state", fx.state, "--topic", "Pricing and quoting", "--home", "03_SOP/Sales",
                   "--audience", "Sales", "--want", "SST rules", "--want", "Quote template")
    rows = km_rows(fx)
    row = rows.get("Pricing and quoting") or {}
    check("K4 set: a topic kept, owner the Chief by default, Needed by worked out from the SOPs, read back",
          code == 0 and "PASS" in out and ids_of(row.get("Owner")) == ["ou_fixture"]
          and row.get("Home folder") == "03_SOP/Sales" and row.get("Needed by") == "Quote-a-customer (3 steps)"
          and row.get("Status") == ["Wanted"] and row.get("Wanted pages") == "SST rules\nQuote template",
          "written", "exit %s %s: %s" % (code, row, out[-300:]))
    code, out = km(fx, "set", vault, "--state", fx.state, "--topic", "People", "--home", "01_Assets/Company-Policies",
                   "--audience", "Whole company", "--owner", "ou_hod1", "--want", "Leave policy")
    check("K4 set: a topic given to a head (People, in Company-Policies)", code == 0 and ids_of(
        km_rows(fx)["People"].get("Owner")) == ["ou_hod1"] and km_rows(fx)["People"].get("Needed by")
          == "Apply-for-leave (1 step)", "written", "exit %s: %s" % (code, out[-300:]))
    code, out = km(fx, "set", vault, "--state", fx.state, "--topic", "Brand decks", "--kind", "Outside",
                   "--where", "Google Drive, Marketing/Decks https://drive.example.com/folders/zzFAKE",
                   "--who-may-see", "Sales and Marketing, shared by the owner", "--owner", "ou_hod1")
    check("K4 set: an Outside row is where and who may see, no home folder", code == 0 and
          km_rows(fx)["Brand decks"].get("Kind") == ["Outside"] and not km_rows(fx)["Brand decks"].get("Home folder"),
          "written", "exit %s: %s" % (code, out[-300:]))
    code, out = km(fx, "set", vault, "--state", fx.state, "--topic", "How we decide", "--status", "Dropped",
                   "--home", "04_Methodology/Decisions")
    check("K4 set: Not us is Dropped, the row kept", code == 0 and km_rows(fx)["How we decide"].get("Status")
          == ["Dropped"], "kept as Dropped", out[-300:])
    before = json.dumps(fx.lark())
    refusals = [
        (("--topic", "Clients", "--home", "01_Assets/Clients"), "not inside a publishable layer"),
        (("--topic", "Sales again", "--home", "03_SOP/Sales/Deep"), "hold each other"),
        (("--topic", "Secrets", "--kind", "Outside", "--where", "Dropbox https://dropbox.example.com/s?rlkey=zz1",
          "--who-may-see", "everyone"), "works as a key"),
        (("--topic", "Pw", "--kind", "Outside", "--where", "NAS, password zz", "--who-may-see", "x"), "works as a key"),
        (("--topic", "Odd", "--kind", "Outside", "--home", "03_SOP/Odd", "--where", "x", "--who-may-see", "y"),
         "has no home folder"),
    ]
    for extra, words in refusals:
        code, out = km(fx, "set", vault, "--state", fx.state, *extra)
        check("K5 set refuses (%s), nothing written" % words, code == 2 and words in out
              and json.dumps(fx.lark()) == before, "refused", "exit %s: %s" % (code, out[-300:]))
    joined = dict(fx.st(), joined_by_ticket="2026-11-01")
    jstate = os.path.join(fx.tmp, "joined.json")
    Path(jstate).write_text(json.dumps(joined))
    code, out = km(fx, "set", vault, "--state", jstate, "--topic", "Mine now", "--home", "03_SOP/Mine")
    check("K5 a joiner's state may not write the map", code == 2 and "only the Chief" in out, "refused", out[-200:])

    # print: an owner Left, a topic with no owner, each brain's last push.
    st = fx.st()
    reg = st["registry_base"]["token"]
    fx.fake("base", "+record-upsert", "--base-token", reg, "--table-id", st["tables"]["brain"], "--json", json.dumps(
        {"Brain": "Founder", "Person": [{"id": "ou_fixture"}], "Role": ["Founder"], "Status": ["Active"],
         "Subtree root": "https://example.larksuite.com/wiki/zzRootFounder"}))
    fx.fake("base", "+record-upsert", "--base-token", reg, "--table-id", st["tables"]["brain"], "--json", json.dumps(
        {"Brain": "Hod One", "Person": [{"id": "ou_hod1"}], "Role": ["HOD"], "Status": ["Left"],
         "Subtree root": "https://example.larksuite.com/wiki/zzRootHod"}))
    fx.fake("base", "+record-upsert", "--base-token", reg, "--table-id", st["tables"]["brain"], "--json", json.dumps(
        {"Brain": "Hod Two", "Person": [{"id": "ou_hod2"}], "Role": ["HOD"], "Status": ["Active"],
         "Subtree root": "https://example.larksuite.com/wiki/zzRootHod2"}))
    s = fx.lark()
    for rid, rec in s["bases"][reg]["tables"][st["tables"]["knowledge"]]["records"].items():
        if rec.get("Topic") == "Pricing and quoting":
            rec.pop("Owner", None)
    fx.put(s)
    pages = os.path.join(fx.tmp, "pages.json")
    Path(pages).write_text(json.dumps({"https://example.larksuite.com/wiki/zzRootFounder":
                                       "<p>Last good push: 2026-11-20 18:05 · 4 page(s) · written by wiki-sync</p>",
                                       "https://example.larksuite.com/wiki/zzRootHod2": "<p>Hod Two's brain</p>"}))
    code, out = km(fx, "print", vault, "--state", fx.state, FAKE_PAGES=pages)
    text = Path(vault, "99_Meta", "Knowledge-Map.md").read_text(encoding="utf-8") if \
        Path(vault, "99_Meta", "Knowledge-Map.md").exists() else ""
    check("K6 print: gaps first (no owner, an owner marked Left), missing pages ranked with their topic",
          code == 0 and "GAP: 'Pricing and quoting' has no owner" in out
          and "GAP: 'People' is kept by ou_hod1, who is marked Left" in out
          and "GAP: 'Brand decks' is kept by ou_hod1, who is marked Left" in out
          and "MISSING: Quote template, 2 steps, topic 'Pricing and quoting'" in out
          and "MISSING: Leave policy, 1 step, topic 'People'" in out and "MISSING: SST rules, 1 step" in out
          and out.index("MISSING: Quote template") < out.index("MISSING: Leave policy") < out.index("MISSING: SST"),
          "gaps named", "exit %s: %s" % (code, out[-900:]))
    check("K6 print: each brain's last push, one fetch of its subtree root",
          "LAST PUSH: Founder: 2026-11-20 18:05" in out and "LAST PUSH: Hod Two: no push stamp yet" in out,
          "read", out[-600:])
    check("K6 print writes 99_Meta/Knowledge-Map.md, generated, with gaps and every topic (Dropped last)",
          "## Gaps" in text and "| How we decide |" in text and text.index("| People |") < text.index("| How we decide |")
          and "generated_by: knowledge_map.py print" in text, "written", text[:400])

    # pull as the head, then move.
    s = fx.lark()
    for rid, rec in s["bases"][reg]["tables"][st["tables"]["knowledge"]]["records"].items():
        if rec.get("Topic") == "Pricing and quoting":
            rec["Owner"] = [{"id": "ou_hod2"}]
    fx.put(s)
    code, out = km(fx, "pull", vault, "--state", fx.state, FAKE_ME="ou_hod2")
    asg = Path(vault, "99_Meta", "knowledge-assignment.md").read_text(encoding="utf-8")
    check("K7 pull: the caller's own topics, home folders under the wing, the frontmatter wiki-sync reads",
          code == 0 and "1 topic(s) of yours (1 in your brain, 0 outside), 0 handed" in out
          and 'my_folders: ["%s/03_SOP/Sales"]' % wing in asg and "handed_folders: []" in asg
          and "registry_state: %s" % fx.state in asg and "| Pricing and quoting |" in asg
          and "People" not in asg, "pulled", "exit %s: %s / %s" % (code, out[-300:], asg[:600]))
    code, out = km(fx, "move", vault, "--state", fx.state, "--topic", "Pricing and quoting", "--to", "ou_hod3")
    row = km_rows(fx)["Pricing and quoting"]
    check("K8 move one topic: new owner, Previous owner, Handed over on, read back",
          code == 0 and "PASS" in out and ids_of(row.get("Owner")) == ["ou_hod3"]
          and ids_of(row.get("Previous owner")) == ["ou_hod2"] and row.get("Handed over on"),
          "moved", "exit %s %s: %s" % (code, row, out[-300:]))
    code, out = km(fx, "pull", vault, "--state", fx.state, FAKE_ME="ou_hod2")
    asg = Path(vault, "99_Meta", "knowledge-assignment.md").read_text(encoding="utf-8")
    check("K8 the old owner's next pull: the folder is handed to someone else, out of my folders",
          code == 0 and "my_folders: []" in asg and 'handed_folders: ["%s/03_SOP/Sales"]' % wing in asg
          and "Handed to someone else since the last pull" in asg, "handed", asg[:700])
    code, out = km(fx, "move", vault, "--state", fx.state, "--from", "ou_hod1", "--to", "ou_hod2")
    rows = km_rows(fx)
    check("K8 move --from: every topic of a leaver to the successor",
          code == 0 and ids_of(rows["People"].get("Owner")) == ["ou_hod2"]
          and ids_of(rows["Brand decks"].get("Owner")) == ["ou_hod2"]
          and ids_of(rows["People"].get("Previous owner")) == ["ou_hod1"], "moved", out[-300:])
    code, out = km(fx, "pull", vault, "--state", fx.state, FAKE_ME="ou_hod2")
    asg = Path(vault, "99_Meta", "knowledge-assignment.md").read_text(encoding="utf-8")
    check("K8 a handed folder stays skipped on later pulls; outside entries listed",
          'handed_folders: ["%s/03_SOP/Sales"]' % wing in asg and "## Outside entries I keep" in asg
          and "Brand decks" in asg and "%s/01_Assets/Company-Policies" % wing in asg, "kept", asg[:900])


# [R] the registry: Built by, Secret seen by

SUPPORT = ["--name", "Support bot", "--kind", "Support bot", "--what", "Tickets and alerts",
           "--key-account", "Lark app Support bot (owner: Chief)", "--machine", "Office Mac mini"]


def part_r(tmp):
    fx = Fx(os.path.join(tmp, "r"))
    os.makedirs(fx.tmp)
    setup(fx)
    st = fx.st()

    def mrow(name="Support bot"):
        return [r for r in fx.rows(st["registry_base"]["token"], st["tables"]["machine"]) if r.get("Name") == name][0]

    code, out = fx.reg("register-machine", "--state", fx.state, *SUPPORT)
    check("R1 register-machine writes Built by, the person running it by default, read back",
          code == 0 and ids_of(mrow().get("Built by")) == ["ou_fixture"], "written", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("register-machine", "--state", fx.state, *SUPPORT, FAKE_ME="ou_zzother")
    check("R1 an update by someone else keeps Built by", code == 0 and ids_of(mrow().get("Built by")) == ["ou_fixture"],
          "kept", "exit %s %s: %s" % (code, mrow().get("Built by"), out[-300:]))
    code, out = fx.reg("register-machine", "--state", fx.state, *SUPPORT, "--built-by", "ou_zzbuilder")
    check("R1 --built-by names another person", code == 0 and ids_of(mrow().get("Built by")) == ["ou_zzbuilder"],
          "written", out[-300:])
    code, out = fx.reg("register-machine", "--state", fx.state, *SUPPORT, "--built-by", "Zz Builder")
    check("R1 --built-by is never a name", code == 2 and "never a name" in out, "refused", out[-300:])

    code, out = fx.reg("key-typed", "--state", fx.state, "--machine", "Support bot", "--person", "me")
    check("R2 key-typed adds the person to Secret seen by and reads it back",
          code == 0 and ids_of(mrow().get("Secret seen by")) == ["ou_fixture"] and "read back" in out, "added",
          "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("key-typed", "--state", fx.state, "--machine", "Support bot", "--person", "ou_zzsa")
    check("R2 a second person is added beside the first, never in place of", code == 0 and
          sorted(ids_of(mrow().get("Secret seen by"))) == ["ou_fixture", "ou_zzsa"], "both", out[-300:])
    code, out = fx.reg("key-typed", "--state", fx.state, "--machine", "Support bot", "--person", "me")
    check("R2 the same person again changes nothing", code == 0 and "nothing changed" in out, "unchanged", out[-200:])
    code, out = fx.reg("key-typed", "--state", fx.state, "--machine", "No such bot", "--person", "me")
    check("R2 an unknown machine is refused", code == 2 and "0 rows named" in out, "refused", out[-200:])
    code, out = fx.reg("key-typed", "--state", fx.state, "--machine", "Support bot", "--person", "Zz Builder")
    check("R2 a person is me or an open_id", code == 2 and "open_id" in out, "refused", out[-200:])

    s = fx.lark()
    t = s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["machine"]]
    t["fields"] = [f for f in t["fields"] if f["name"] not in ("Built by", "Secret seen by")]
    fx.put(s)
    code, out = fx.reg("key-typed", "--state", fx.state, "--machine", "Support bot", "--person", "me")
    check("R3 a Machine Registry made before Secret seen by: refused, Next names add-registry machine",
          code == 2 and "add-registry machine" in out, "refused", out[-300:])
    code, out = fx.reg("register-machine", "--state", fx.state, *SUPPORT)
    check("R3 register-machine on one made before Built by: refused, Next names add-registry machine",
          code == 2 and "Built by column" in out and "add-registry machine" in out, "refused", out[-300:])
    code, out = fx.reg("add-registry", "machine", "--state", fx.state)
    check("R3 add-registry machine adds the two columns", code == 0 and "Built by" in out and "Secret seen by" in out,
          "added", out[-300:])


# [O] the Backup's shares

def part_o(tmp):
    fx = Fx(os.path.join(tmp, "o"))
    os.makedirs(fx.tmp)
    setup(fx)

    def holds(app):
        st = fx.st()
        return {k: (fx.lark()["bases"][st[k]["token"]].get("members") or {}).get(app) if k in st else None
                for k in ("registry_base", "operations_base", "data_hub_base", "intake_base")}

    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbk00", "--kind", "Backup")
    check("O1 before Operations exists: registry view and Data Hub full access",
          code == 0 and holds("cli_zzbk00") == {"registry_base": "view", "operations_base": None,
                                                "data_hub_base": "full_access", "intake_base": None},
          "shared", "exit %s %s: %s" % (code, holds("cli_zzbk00"), out[-300:]))
    assert fx.org("add-operations", "--state", fx.state)[0] == 0
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbk00", "--kind", "Backup")
    check("O2 with Operations: the run again adds Operations view and reads every share back",
          code == 0 and holds("cli_zzbk00") == {"registry_base": "view", "operations_base": "view",
                                                "data_hub_base": "full_access", "intake_base": None}
          and "shared to cli_zzbk00 as view" in out, "shared", "exit %s %s: %s" % (code, holds("cli_zzbk00"), out[-300:]))
    fx.fake("drive", "+member-add", "--token", fx.st()["operations_base"]["token"], "--type", "bitable",
            "--member-type", "appid", "--member-id", "cli_zzbk01", "--perm", "edit", "--yes")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbk01", "--kind", "Backup")
    check("O3 a Backup app with edit on Operations is refused: it reads there, never writes", code == 2
          and "REFUSED" in out, "refused", out[-300:])


# [B] the backup: Requests and Sharing Sweeps, logs

def ops_fixture(tmp, rows):
    env, state, ids = BA.build_fake(tmp, rows)
    proc = subprocess.run([sys.executable, str(MSB / "scripts" / "registry" / "org.py"), "--lark-bin", str(ORG_FAKE),
                           "add-operations", "--state", state], capture_output=True, text=True, env=env, cwd=tmp)
    assert proc.returncode == 0, proc.stdout[-400:]
    st = json.loads(Path(state).read_text())
    ops = st["operations_base"]["token"]
    sweeps = BA.fake(env, "base", "+table-create", "--base-token", ops, "--name", "Sharing Sweeps", "--fields",
                     json.dumps([{"name": "Swept at", "type": "datetime"}, {"name": "Open found", "type": "number"}]))
    st["operations_tables"]["sweeps"] = sweeps["table"]["id"]
    Path(state).write_text(json.dumps(st))
    for i in range(3):
        BA.fake(env, "base", "+record-upsert", "--base-token", ops, "--table-id", st["operations_tables"]["requests"],
                "--json", json.dumps({"Request": "zz request %d" % i, "Kind": ["System problem"], "Status": ["Open"]}))
    BA.fake(env, "base", "+record-upsert", "--base-token", ops, "--table-id", st["operations_tables"]["sweeps"],
            "--json", json.dumps({"Open found": 0}))
    BA.fake(env, "base", "+record-upsert", "--base-token", ops, "--table-id", st["operations_tables"]["health"],
            "--json", json.dumps({}))
    return env, state, ids, st


def part_b(tmp):
    t = os.path.join(tmp, "b1")
    os.makedirs(t)
    env, state, ids, st = ops_fixture(t, [("Order", "Source", True, 4)])
    cfg, local, off = BA.configure(t, env, state)
    code, out = BA.run(["run", "--config", cfg], env, t)
    stamp = BA.backups(local)[-1] if BA.backups(local) else None
    m = json.loads(Path(local, stamp, "manifest.json").read_text()) if stamp else {}
    ops = {o["table"]: o for o in m.get("operations", [])}
    check("B1 Requests and Sharing Sweeps are exported every run beside the Data Hub, in both places, read back",
          code == 0 and "BACKED UP: 1 Source table(s), 4 row(s)" in out
          and "Operations' Requests (3 row(s)) and Sharing Sweeps (1 row(s))" in out
          and ops.get("Requests", {}).get("records") == 3 and ops.get("Sharing Sweeps", {}).get("records") == 1
          and all(Path(d, stamp, o["file"]).is_file() for d in (local, off) for o in ops.values())
          and BA.all_named_are_good(local) == [] and BA.all_named_are_good(off) == [],
          "exported", "exit %s %s: %s" % (code, list(ops), out[-500:]))
    check("B1 Machine Health is never exported", not any("Machine Health" in n for n in os.listdir(os.path.join(local, stamp)))
          if stamp else False, "not there", str(os.listdir(os.path.join(local, stamp))) if stamp else "no backup")
    flip = Path(off, stamp, ops["Requests"]["file"]) if ops.get("Requests") else None
    if flip:
        data = bytearray(flip.read_bytes())
        data[20] ^= 1
        flip.write_bytes(bytes(data))
    code, out = BA.run(["verify", "--config", cfg], env, t)
    check("B2 verify reads the Operations files back too: a changed Requests file in the off-machine copy fails",
          code == 1 and "Operations Requests" in out, "caught", "exit %s: %s" % (code, out[-300:]))

    t = os.path.join(tmp, "b3")
    os.makedirs(t)
    env, state, ids, st = ops_fixture(t, [("Stock", "Mirror", False, 3)])
    cfg, local, off = BA.configure(t, env, state)
    code, out = BA.run(["run", "--config", cfg], env, t)
    stamp = BA.backups(local)[-1] if BA.backups(local) else None
    check("B3 a Data Hub of Mirrors only, in a company: Requests is still backed up and read back, a good backup",
          code == 0 and "BACKED UP: no Source table" in out and "Requests (3 row(s))" in out and stamp
          and BA.last_run(local).get("result") == "ok" and BA.last_run(local).get("last_good"),
          "backed up", "exit %s: %s" % (code, out[-400:]))
    code, out = BA.run(["verify", "--config", cfg], env, t)
    check("B3 verify passes on it", code == 0 and "READ BACK" in out, "read back", out[-300:])

    # logs
    t = os.path.join(tmp, "b4")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 2)])
    logs1, logs2 = os.path.join(t, "gate", "logs"), os.path.join(t, "watch", "logs")
    for d in (logs1, logs2):
        os.makedirs(d)
    Path(logs1, "gate.log").write_text("line 1\n")
    Path(logs1, "gate.err.log").write_text("")
    Path(logs1, "model-output.json").write_text('{"raw": "never copied"}')
    Path(logs2, "watcher.log").write_text("w 1\n")
    cfg, local, off = BA.configure(t, env, state)
    code, out = BA.run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                        "--lark-bin", BA.DLFAKE, "--log-dir", logs1, "--log-dir", logs2], env, t)
    conf = json.loads(Path(cfg).read_text())
    check("B4 configure --log-dir sets log_dirs", code == 0 and conf.get("log_dirs") == [logs1, logs2],
          "set", "exit %s %s: %s" % (code, conf.get("log_dirs"), out[-300:]))
    code, out = BA.run(["run", "--config", cfg], env, t)
    comp = BA.load_backup_module().computer_name()
    got = {d: sorted(str(p.relative_to(Path(d, "logs", comp))) for p in Path(d, "logs", comp).rglob("*") if p.is_file())
           if Path(d, "logs", comp).is_dir() else [] for d in (local, off)}
    want = sorted([os.path.join("logs", "gate.err.log"), os.path.join("logs", "gate.log"),
                   os.path.join("watch-logs", "watcher.log")])
    check("B5 every .log file of each folder lands in logs/<computer>/ in both places, read back",
          code == 0 and got[local] == want and got[off] == want and "Logs: 3 file(s) from 2 folder(s)" in out
          and BA.last_run(local).get("logs", {}).get("files") == 3, "copied",
          "exit %s %s: %s" % (code, got, out[-500:]))
    check("B5 a file that is not a .log is named and never copied; the sources stay where they were",
          "not copied, not a .log file: %s" % os.path.join(logs1, "model-output.json") in out
          and Path(logs1, "gate.log").read_text() == "line 1\n" and Path(logs1, "model-output.json").exists(),
          "skipped", out[-400:])
    Path(logs1, "gate.log").write_text("line 1\nline 2\n")
    os.utime(os.path.join(logs1, "gate.log"), None)
    code, out = BA.run(["run", "--config", cfg], env, t)
    check("B6 the newer log is copied over the older in both places",
          code == 0 and all(Path(d, "logs", comp, "logs", "gate.log").read_text() == "line 1\nline 2\n"
                            for d in (local, off)), "updated", out[-300:])
    Path(logs1, "gate.log").write_text("line 1\nline 2\nline 3\n")
    code, out = BA.run(["run", "--config", cfg], dict(env, MSB_BACKUP_TEST_FAULT="log-corrupt"), t)
    last = BA.last_run(local)
    check("B7 a log that does not read back is a WARNING, the run still backed up (exit 0, last_good moved)",
          code == 0 and "BACKED UP:" in out and "WARNING: the log copy did not finish" in out
          and "did not read back as copied" in out and last.get("result") == "ok"
          and "did not read back" in (last.get("logs") or {}).get("warning", ""), "warned",
          "exit %s %s: %s" % (code, last.get("logs"), out[-400:]))
    shutil.rmtree(logs2)
    code, out = BA.run(["run", "--config", cfg], env, t)
    check("B8 a log folder that is not there is a WARNING, never a failed run",
          code == 0 and "BACKED UP:" in out and "the log folder %s is not there" % logs2 in out
          and BA.last_run(local).get("result") == "ok", "warned", "exit %s: %s" % (code, out[-400:]))
    code, out = BA.run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                        "--lark-bin", BA.DLFAKE], env, t)
    check("B9 configure again without --log-dir keeps log_dirs", json.loads(Path(cfg).read_text()).get("log_dirs")
          == [logs1, logs2], "kept", out[-200:])


def main():
    tmp = tempfile.mkdtemp(prefix="prerelease-b-")
    wrapper_dir = tempfile.mkdtemp(prefix="prerelease-b-wrapper-")
    BA.DLFAKE = BA.write_dl_wrapper(wrapper_dir)
    try:
        for part in (part_k, part_r, part_o, part_b):
            try:
                part(tmp)
            except Exception as exc:  # noqa: BLE001  a part that crashes is a failure, not a stop
                import traceback
                failures.append((part.__name__, "crashed: %s\n%s" % (exc, traceback.format_exc()[-1500:])))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(wrapper_dir, ignore_errors=True)
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
