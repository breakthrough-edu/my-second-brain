#!/usr/bin/env python3
"""
org-accept.py - acceptance for the company layer's registry contract (HCOS build step 11).

WHAT IT CHECKS (no network: a fake lark-cli, throwaway folders)
    Part A, the contract in registry-schema.json:
      A1  the fourth Base, Operations (Q1): its tables, its writers, its token
          never a registry column (Registry Info keeps its cells, U22, and the Lark plan, R15).
      A2  Requests: columns, kinds, statuses; Machine Health: columns, routes,
          usage sources (F, Q8).
      A3  Staff Roster (Q2): columns, all Chief-only, roles, union_id.
      A4  Machine Registry: six kinds with the Auditor (Q3), a Chat column (B).
      A5  the Gate bot menu: the seven items of Q6 as verbs, verbs per kind.
      A6  Keychain rules for a Gate bot, the Support bot and the Auditor, and
          registry.py follows their examples.
      A7  the Gate bot stamp (Q7); the staff roles (K, M, U6, Q10), never manage;
          the join ticket (C), never a secret; Brain Registry's Successor due (R2).
      A9  the master contract batch in the schema: Wiki folders and App ID on
          the Machine Registry, gate_bot_scopes, the Confirmer narrowed to
          Pipes and Watchers (C3), a new-row Data CR leaves Record blank (C4),
          company_computer_keychain.
      A8  the line reader: a Gate bot's menu lines read, bad ones grant nothing,
          a Pipe still reads only creates and changes; schema_version is 1;
          every file of this step keeps its lines under 2000 characters.
    Part B, the verbs against the fake (registry.py and org.py):
      B1  add-operations: sharing closed before its tables, read back, rerun
          changes nothing, a lost answer is named on the rerun; check covers it.
      B2  share-to-app for the three company kinds, refusals, read-back.
      B3  stamp-gate-table; register-machine for a Gate bot, the Support bot and
          the Auditor, with every refusal; check and built-state read them.
      B4  people-add and people-remove; check reads the roster.
      B5  staff-roles: the derived rules, dry run, apply, read-back.
      B6  brain-add, mark-left, caretaker.
      B7  issue-ticket and read-ticket: join, refused, not found, wrong person.
      B8  requests, request-raise, request-close; not connected is exit 5.
      B9  the master contract batch: register-machine --app-id writes App ID
          (step 16 call 5); set-wiki-folders shares each folder and writes the
          Wiki folders cell (rulings C1); an older Machine Registry takes both
          columns through add-registry machine; unshare-app takes an app off
          its Bases and folders (C9); share-to-lead finds the Auditor's app on
          its row; my-second-brain's add-a-gate-bot.md names only real verbs
          and flags.

    $ python3 dev/org-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REG_DIR = REPO / "my-second-brain" / "scripts" / "registry"
SCHEMA = REG_DIR / "registry-schema.json"
REGISTRY = REG_DIR / "registry.py"
ORG = REG_DIR / "org.py"
FAKE = REPO / "dev" / "fixtures" / "org" / "fake-lark-cli.py"
GATE_DOC = REPO / "my-second-brain" / "references" / "add-a-gate-bot.md"

Q6_MENU = ["answer from the wiki with its source", "add a record", "look up my own records", "raise a data CR",
           "raise a knowledge CR", "report a problem", "show a saved view"]
REQUESTS_COLS = ["Request", "Kind", "Status", "Raised by", "Assigned to", "Raised through", "Link", "Table", "Record",
                 "Change", "Message ID", "Ref", "Outcome", "Raised at", "Closed at", "Closed by"]
REQUEST_KINDS = ["Knowledge CR", "Data CR", "System problem", "Re-home", "Auditor finding", "New table",
                 "New machine", "Approval change"]
HEALTH_COLS = ["Computer", "Last beat", "Running", "Stopped", "Login route", "Weekly usage %", "Five-hour usage %",
               "Extra usage spent", "Extra usage limit", "Key spend this month", "Key spend limit", "Usage from",
               "Usage read at", "Note"]
ROSTER_COLS = ["Name", "Person", "Union ID", "Role", "Super Admin", "Status", "Added on", "Left on"]
KINDS = ["Pipe", "Watcher", "Gate bot", "Support bot", "Remote Port", "Auditor"]

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def names(spec):
    return [f["lark"]["name"] for f in spec["fields"]]


def opts(spec, col):
    f = [x for x in spec["fields"] if x["lark"]["name"] == col]
    return [o["name"] for o in f[0]["lark"].get("options", [])] if f else None


def load_registry():
    import importlib.util
    spec = importlib.util.spec_from_file_location("registry", str(REGISTRY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# [part A]

def part_a(schema):
    ops = schema["bases"].get("operations", {})
    check("A1 the Operations Base is declared (Q1)",
          ops.get("name_suffix") == "Operations" and "Requests and Machine Health" in ops.get("holds", "")
          and "add-operations" in ops.get("created", "") and "app identity" in ops.get("writers", "")
          and "never by hand" in ops.get("writers", "") and "never a registry column" in ops.get("token", ""),
          "named, built by add-operations, written by machines' own apps, token never a registry column", str(ops)[:300])
    check("A1 Registry Info keeps its cells (U22), plus the Lark plan since step 23 round 4 (R15); never a Base token "
          "beyond the Data Hub's", names(schema["registry_info"]) == ["Schema version", "Data Hub base", "Lark plan"],
          "Schema version, Data Hub base, Lark plan", str(names(schema["registry_info"])))
    ot = schema.get("operations_tables", {})
    rq, hl = ot.get("requests", {"fields": []}), ot.get("health", {"fields": []})
    check("A2 Requests columns", names(rq) == REQUESTS_COLS and rq.get("table_name") == "Requests",
          "%d columns" % len(REQUESTS_COLS), str(names(rq)))
    check("A2 Requests kinds route every upward request (十三条 6, D, S6, R3, P, S8, Q10, M)",
          opts(rq, "Kind") == REQUEST_KINDS and opts(rq, "Status") == ["Open", "Done", "Declined", "Expired"],
          ", ".join(REQUEST_KINDS), "%s / %s" % (opts(rq, "Kind"), opts(rq, "Status")))
    req_desc = [f for f in rq["fields"] if f["lark"]["name"] == "Request"]
    check("A2 a machine's own Request never quotes a page or a record (P, S3, Q12)",
          req_desc and "never text quoted" in req_desc[0]["lark"]["description"] and "never text quoted" in rq.get("about", ""),
          "said in the column and the table", "not said")
    check("A2 Machine Health columns, one row per computer (Q8, F)",
          names(hl) == HEALTH_COLS and hl.get("table_name") == "Machine Health"
          and opts(hl, "Login route") == ["Subscription", "API key"]
          and opts(hl, "Usage from") == ["get_usage", "rate_limit_event", "cost file"] and "80%" in hl.get("about", ""),
          "%d columns, two routes, three usage sources, the 80%% line" % len(HEALTH_COLS), str(names(hl)))
    st = schema["registries"].get("staff", {"fields": []})
    check("A3 Staff Roster columns, every one Chief-only (Q2)",
          names(st) == ROSTER_COLS and all(f.get("owner_only") for f in st["fields"]) and st.get("table_name") == "Staff Roster",
          ", ".join(ROSTER_COLS), str(names(st)))
    uid = [f for f in st["fields"] if f["lark"]["name"] == "Union ID"]
    check("A3 roles and the union_id checked before the model (出厂硬闸)",
          opts(st, "Role") == ["Chief", "Lead", "Manager", "Staff"] and uid
          and "before the model" in uid[0]["lark"]["description"] and "never typed" in uid[0]["lark"]["description"],
          "Chief, Lead, Manager, Staff", str(opts(st, "Role")))
    mr = schema["registries"]["machine"]
    check("A4 Machine Registry: six kinds, the Auditor sixth (Q3), and a Chat column (B, Q6)",
          opts(mr, "Kind") == KINDS and "Chat" in names(mr), ", ".join(KINDS), "%s, Chat %s" % (opts(mr, "Kind"), "Chat" in names(mr)))
    a9(schema)
    g = schema["line_grammar"]
    menu = g.get("gate_menu", [])
    check("A5 the Gate bot menu is Q6's seven items, in order",
          [m["item"] for m in menu] == Q6_MENU and len({m["verb"] for m in menu}) == 7
          and all(m["takes"] in ("nothing", "table", "table_field", "table_view") for m in menu),
          ", ".join(m["verb"] for m in menu), str([m.get("item") for m in menu]))
    vk = g.get("verbs_by_kind", {})
    check("A5 verbs per kind: a Gate bot its menu, a Pipe creates and changes, a Watcher creates, the rest none",
          sorted(vk) == sorted(KINDS) and vk["Gate bot"] == [m["verb"] for m in menu]
          and vk["Pipe"] == ["creates", "changes"] and vk["Watcher"] == ["creates"]
          and vk["Support bot"] == vk["Auditor"] == vk["Remote Port"] == [] and g["verbs"] == ["creates", "changes"],
          "six kinds", str(vk))
    r = load_registry()
    wrong = {}
    for kind, key in (("Gate bot", "gate_bot_keychain"), ("Support bot", "support_bot_keychain"), ("Auditor", "auditor_keychain")):
        kc = schema.get(key, {})
        if kc.get("service") != "breakthrough-company-os" or not kc.get("examples"):
            wrong[key] = "missing"
            continue
        for n, want in kc["examples"].items():
            if r.company_keychain_item(schema, kind, n)[1] != want:
                wrong["%s %s" % (key, n)] = r.company_keychain_item(schema, kind, n)[1]
    check("A6 Keychain rules for a Gate bot, the Support bot and the Auditor; registry.py follows their examples",
          not wrong, "three rules", str(wrong))
    gs = schema.get("gate_source_stamp", {"fields": []})
    ws = {f["lark"]["name"]: f["lark"]["type"] for f in schema["watcher_source_stamp"]["fields"]}
    check("A7 the Gate bot stamp: Source Ref (the Watcher's own name and type) and Void (Q7)",
          [(f["lark"]["name"], f["lark"]["type"]) for f in gs["fields"]] == [("Source Ref", "text"), ("Void", "checkbox")]
          and ws.get("Source Ref") == "text" and "24 hours" in gs["fields"][1]["lark"]["description"],
          "Source Ref, Void", str(gs["fields"])[:200])
    sr = schema.get("staff_roles", {})
    rr = sum((v["roster_roles"] for v in sr.get("roles", {}).values()), [])
    text = json.dumps(sr)
    check("A7 staff roles: Staff and Manager, every roster role but the Chief's, and Approver held by the Table "
          "Registry's approvers (R17, Q16), never manage (Q10)",
          sorted(sr.get("roles", {})) == ["Approver", "Manager", "Staff"] and sorted(rr) == ["Lead", "Manager", "Staff"]
          and sr["roles"]["Approver"].get("members_from") == ["Approver", "Backup approver"]
          and sr.get("base") == "data_hub" and "Never manage" in text and "Created by" in sr.get("row_rule", ""),
          "two roles", str(sr)[:300])
    jt = schema.get("join_ticket", {})
    fields = jt.get("fields", {})
    check("A7 the join ticket names where the company is, never a key or a login (C)",
          jt.get("ticket_version") == 1 and {"registry_base", "operations_base", "union_id", "tenant_key"} <= set(fields)
          and not [k for k in fields if re.search(r"secret|password|token$|login", k)] and "no secret" in jt.get("about", ""),
          "%d fields" % len(fields), str(fields))
    check("A7 Brain Registry: Successor due (R2)", "Successor due" in names(schema["registries"]["brain"]),
          "present", "missing")
    gate_v, gate_t = r.kind_verbs(schema, "Gate bot")
    good = "answers\ncreates Orders\nreads Orders\nchanges Orders (Amount)\nsuggests\nreports\nshows Orders (Open orders)"
    grants, bad = r.read_actions(good, gate_v, gate_t)
    check("A8 a Gate bot's seven menu lines read, view and field kept",
          not bad and grants == [{"action": "answers"}, {"table": "Orders", "action": "creates"},
                                 {"table": "Orders", "action": "reads"},
                                 {"table": "Orders", "action": "changes", "field": "Amount"}, {"action": "suggests"},
                                 {"action": "reports"}, {"table": "Orders", "action": "shows", "view": "Open orders"}],
          "7 grants", "%s %s" % (grants, bad))
    leaked = []
    for line in ("answers Orders", "shows Orders", "shows Orders ()", "reads Orders (x)", "deletes Orders",
                 "suggests a page", "creates", "changes Orders (any)"):
        gr, b = r.read_actions(line, gate_v, gate_t)
        if gr or len(b) != 1:
            leaked.append((line, gr, b))
    check("A8 a Gate bot's lines that do not read grant nothing", not leaked, "8 cases", str(leaked))
    pv, pt = r.kind_verbs(schema, "Pipe")
    sv, stk = r.kind_verbs(schema, "Support bot")
    check("A8 a Pipe still reads only creates and changes; a Support bot reads nothing",
          r.read_actions("answers", pv, pt)[0] == [] and r.read_actions("creates X", pv, pt)[0] == [{"table": "X", "action": "creates"}]
          and r.read_actions("reports", sv, stk)[0] == [], "unchanged", "a Pipe or Support bot line read")
    check("A8 schema_version 1 is the released schema; any column change from here bumps it", schema["schema_version"] == 1, "1", str(schema["schema_version"]))
    long = []
    for p in (SCHEMA, ORG, REGISTRY, REG_DIR / "README.md", FAKE, GATE_DOC, Path(__file__)):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if len(line) >= 2000:
                long.append("%s:%d" % (p.name, i))
    check("A8 every line under 2000 characters", not long, "clean", str(long))
    prose = (REG_DIR / "README.md").read_text(encoding="utf-8") + ORG.read_text(encoding="utf-8")
    check("A8 no em dash or double hyphen in the README and org.py prose",
          "—" not in prose and not re.search(r"\s--\s", prose), "clean", "found")


def a9(schema):
    mr = schema["registries"]["machine"]
    f = {x["lark"]["name"]: x["lark"] for x in mr["fields"]}
    check("A9 Machine Registry: Wiki folders (C1) and App ID (step 16 call 5), text, written by their verbs, never "
          "typed by hand; add-registry machine names both for an older table",
          f.get("Wiki folders", {}).get("type") == "text" and "set-wiki-folders" in f.get("Wiki folders", {}).get("description", "")
          and f.get("App ID", {}).get("type") == "text" and "never the App Secret" in f.get("App ID", {}).get("description", "").replace("Never the App Secret", "never the App Secret")
          and "--app-id" in f.get("App ID", {}).get("description", "") and "Wiki folders, App ID" in mr.get("created", ""),
          "both columns", str({k: f.get(k) for k in ("Wiki folders", "App ID")})[:300])
    conf = f.get("Confirmer", {}).get("description", "")
    rec = [x["lark"] for x in schema["operations_tables"]["requests"]["fields"] if x["lark"]["name"] == "Record"]
    check("A9 the Confirmer is a Pipe's or a Watcher's, never a Gate bot's (C3); a new-row Data CR leaves Record blank (C4)",
          conf.startswith("Watcher (and a Pipe's change") and "For a Watcher, Staff never press (the Staff role adds and changes only its own rows)" in conf
          and "Not used by a Gate bot" in conf and rec and "leaves it blank: the row does not exist until the Approver presses" in rec[0]["description"],
          "narrowed", conf[:200])
    sc = schema.get("gate_bot_scopes", {})
    check("A9 gate_bot_scopes: person, lark_own, app, events, never; no scope both asked for and never held",
          all(isinstance(sc.get(k), list) and sc.get(k) for k in ("person", "lark_own", "app", "events", "never"))
          and not set(sc.get("never", [])) & set(sc.get("person", []) + sc.get("app", []))
          # Plan Q14 (catch-up on) moved im:message.group_msg from never to app.
          and "base:view:read" in sc.get("person", []) and "im:message.group_msg" in sc.get("app", [])
          and "Q14" in sc.get("plan", ""),
          "%d person, %d app" % (len(sc.get("person", [])), len(sc.get("app", []))), str(sc)[:300])
    ck = schema.get("company_computer_keychain", {})
    check("A9 company_computer_keychain: service, computer- prefix, pipe_keychain's slug rule (step 17)",
          ck.get("service") == schema["pipe_keychain"]["service"] and ck.get("account_prefix") == "computer-"
          and ck.get("slug") == "pipe_keychain", "computer-<slug>", str(ck))


# [part B]

class Fx:
    def __init__(self, tmp):
        self.tmp = tmp
        self.env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"))
        for k in ("FAKE_ME", "FAKE_TENANT", "FAKE_DENY_BASES", "FAKE_FREE_PLAN", "FAKE_IGNORE_ROLE_WRITE",
                  "FAKE_IGNORE_MEMBER_ADD", "FAKE_FAIL_BASE_CREATE", "FAKE_NO_USER"):
            self.env.pop(k, None)
        self.state = os.path.join(tmp, "registry-state.json")

    def run(self, script, *args, **env):
        e = dict(self.env, **env)
        proc = subprocess.run([sys.executable, str(script), "--lark-bin", str(FAKE)] + list(args),
                              capture_output=True, text=True, env=e)
        return proc.returncode, proc.stdout + proc.stderr

    def reg(self, *args, **env):
        return self.run(REGISTRY, *args, **env)

    def org(self, *args, **env):
        return self.run(ORG, *args, **env)

    def fake(self, *args, **env):
        e = dict(self.env, **env)
        proc = subprocess.run([sys.executable, str(FAKE)] + list(args), capture_output=True, text=True, env=e)
        return json.loads(proc.stdout or "{}")

    def lark(self):
        return json.loads(Path(self.env["FAKE_LARK_STATE"]).read_text())

    def put(self, s):
        Path(self.env["FAKE_LARK_STATE"]).write_text(json.dumps(s))

    def st(self):
        return json.loads(Path(self.state).read_text())

    def rows(self, base, table):
        t = self.lark()["bases"][base]["tables"][table]
        return [dict(v, _id=k) for k, v in t["records"].items()]


def setup(fx):
    """A built registry with Machine Registry, Brain Registry, Staff Roster,
    and a Data Hub holding a Source (Orders, Approval changes Amount), a
    second-level Source (Refunds, Approval creates) and a Mirror (Stock)."""
    code, out = fx.reg("create", "--company", "ZZ Co", "--state", fx.state)
    assert code == 0, out
    for kind in ("machine", "brain", "staff"):
        code, out = fx.reg("add-registry", kind, "--state", fx.state)
        assert code == 0, out
    hub = fx.st()["data_hub_base"]["token"]
    ids = {}
    for name, cols in (("Orders", [("Customer", "text"), ("Amount", "number"), ("Status", "text")]),
                       ("Refunds", [("Customer", "text"), ("Amount", "number")]),
                       ("Stock", [("Item", "text"), ("Qty", "number")])):
        d = fx.fake("base", "+table-create", "--base-token", hub, "--name", name,
                    "--fields", json.dumps([{"name": n, "type": t} for n, t in cols]))
        ids[name] = d["data"]["table"]["id"]
    for name in ("Orders", "Refunds"):
        fx.reg("stamp-source-table", "--state", fx.state, "--table-id", ids[name])
    fx.reg("stamp-mirror-table", "--state", fx.state, "--table-id", ids["Stock"])
    code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Orders"], "--role", "Source",
                       "--approval", "changes Amount", "--approver", "me", "--backup-approver", "ou_backup",
                       "--overdue-hours", "24")
    assert code == 0, out
    code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Refunds"], "--role", "Source",
                       "--approval", "creates", "--approver", "me", "--backup-approver", "ou_backup", "--overdue-hours", "24")
    assert code == 0, out
    code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Stock"], "--role", "Mirror",
                       "--source-system", "ZZ Shop")
    assert code == 0, out
    s = fx.lark()
    s["bases"][hub]["tables"][ids["Orders"]]["views"] = [{"id": "vew1", "name": "Grid", "type": "grid"},
                                                         {"id": "vew2", "name": "Open orders", "type": "grid"}]
    fx.put(s)
    return ids


def part_b():
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        ids = setup(fx)
        b_operations(fx)
        b_share(fx)
        b_machines(fx, ids)
        b_people(fx)
        b_roles(fx, ids)
        b_brain(fx)
        b_ticket(fx)
        b_requests(fx)
        b_batch(fx)
    with tempfile.TemporaryDirectory() as tmp:
        b_lost(Fx(tmp))


def b_operations(fx):
    code, out = fx.org("add-operations", "--state", fx.state)
    st = fx.st()
    ops = (st.get("operations_base") or {}).get("token")
    check("B1 add-operations makes the Base and its three tables (Sharing Sweeps since step 23 round 4, R14), read back",
          code == 0 and ops and sorted(st.get("operations_tables", {})) == ["health", "requests", "sweeps"] and "PASS" in out,
          "exit 0, Requests, Machine Health and Sharing Sweeps", "exit %s: %s" % (code, out[-500:]))
    if not ops:
        return
    closed = "sharing on 'ZZ Co Operations': link sharing closed"
    check("B1 its sharing is closed and read back before its second table exists",
          0 <= out.find(closed) < out.find("3. Requests, Machine Health"), "closed first", out[:600])
    lark = fx.lark()["bases"][ops]
    check("B1 Requests is the Base's first table; no Lark default 'Table' left",
          sorted(t["name"] for t in lark["tables"].values()) == ["Machine Health", "Requests", "Sharing Sweeps"],
          "three tables", str([t["name"] for t in lark["tables"].values()]))
    before = len(lark["tables"])
    code, out = fx.org("add-operations", "--state", fx.state)
    check("B1 add-operations again closes again and builds nothing new",
          code == 0 and len(fx.lark()["bases"][ops]["tables"]) == before and "already exists" in out,
          "exit 0, same tables", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("check", "--state", fx.state)
    check("B1 registry.py check reads the Operations Base and passes", code == 0 and "Requests: 16 columns" in out
          and "sharing on 'ZZ Co Operations'" in out, "exit 0", "exit %s: %s" % (code, out[-500:]))
    s = fx.lark()
    s["bases"][ops]["link_share_entity"] = "tenant_readable"
    tid = st["operations_tables"]["health"]
    s["bases"][ops]["tables"][tid]["fields"] = [f for f in s["bases"][ops]["tables"][tid]["fields"] if f["name"] != "Note"]
    fx.put(s)
    code, out = fx.reg("check", "--state", fx.state)
    check("B1 check names the Operations Base reopened and a missing Machine Health column",
          code == 1 and "ZZ Co Operations: link sharing is tenant_readable" in out and "Machine Health: column 'Note' missing" in out,
          "both named", "exit %s: %s" % (code, out[-500:]))
    fx.org("add-operations", "--state", fx.state)
    s = fx.lark()
    s["bases"][ops]["tables"][tid]["fields"].append({"id": "fldNOTE", "name": "Note", "type": "text",
                                                     "description": [f for f in json.loads(SCHEMA.read_text())["operations_tables"]["health"]["fields"] if f["name"] == "Note"][0]["lark"]["description"]})
    fx.put(s)
    code, out = fx.reg("check", "--state", fx.state)
    check("B1 close-sharing through add-operations again, and check passes", code == 0, "exit 0", out[-300:])


def b_lost(fx):
    """A create whose answer never came: the rerun names the Base to look for."""
    code, out = fx.reg("create", "--company", "ZZ Lost", "--state", fx.state)
    code, out = fx.org("add-operations", "--state", fx.state, FAKE_FAIL_BASE_CREATE="3")
    st = fx.st()
    check("B1 a refused Operations create stops with a Next line and leaves operations_requested",
          code == 3 and "Next:" in out and st.get("operations_requested") and "operations_base" not in st,
          "exit 3", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("add-operations", "--state", fx.state)
    check("B1 the rerun names the Base Lark may have made, then finishes",
          code == 0 and "NOTE: an earlier add-operations" in out and "close-sharing" in out
          and "operations_requested" not in fx.st(), "exit 0 with the NOTE", "exit %s: %s" % (code, out[-400:]))


def members(fx, key, app):
    st = fx.st()
    return (fx.lark()["bases"][st[key]["token"]].get("members") or {}).get(app)


def b_share(fx):
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzgate01", "--kind", "Gate bot")
    check("B2 a Gate bot's app: registry view, Operations edit, never the Data Hub",
          code == 0 and members(fx, "registry_base", "cli_zzgate01") == "view"
          and members(fx, "operations_base", "cli_zzgate01") == "edit" and members(fx, "data_hub_base", "cli_zzgate01") is None,
          "view, edit, none", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzaudit01", "--kind", "Auditor")
    check("B2 the Auditor's app also reads the Data Hub, view only (Q1, Q12)",
          code == 0 and members(fx, "data_hub_base", "cli_zzaudit01") == "view"
          and members(fx, "operations_base", "cli_zzaudit01") == "edit", "Data Hub view", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzsupp01", "--kind", "Support bot")
    check("B2 the Support bot's app: registry view, Operations edit", code == 0
          and members(fx, "data_hub_base", "cli_zzsupp01") is None, "no Data Hub", out[-300:])
    hub = fx.st()["data_hub_base"]["token"]
    fx.fake("drive", "+member-add", "--token", hub, "--type", "bitable", "--member-type", "appid", "--member-id",
            "cli_zzgate02", "--perm", "edit", "--yes")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzgate02", "--kind", "Gate bot")
    check("B2 a Gate bot app already on the Data Hub is refused, nothing shared",
          code == 2 and "REFUSED" in out and members(fx, "registry_base", "cli_zzgate02") is None, "refused", out[-300:])
    fx.fake("drive", "+member-add", "--token", hub, "--type", "bitable", "--member-type", "appid", "--member-id",
            "cli_zzaudit02", "--perm", "edit", "--yes")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzaudit02", "--kind", "Auditor")
    check("B2 an Auditor app with edit on the Data Hub is refused (it reads, never edits)",
          code == 2 and "more than view" in out, "refused", out[-300:])
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "AbCdSecretValue123", "--kind", "Auditor")
    check("B2 an App Secret is never taken for an App ID", code == 2 and "never the App Secret" in out, "refused", out[-200:])
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzgate03", "--kind", "Gate bot",
                       FAKE_IGNORE_MEMBER_ADD="1")
    check("B2 a share Lark answers ok but never makes fails the read-back", code == 1 and "FAIL" in out,
          "exit 1", "exit %s: %s" % (code, out[-300:]))


def machine(fx, *extra, **env):
    return fx.reg("register-machine", "--state", fx.state, *extra, **env)


GATE = ["--name", "Sales gate", "--kind", "Gate bot", "--what", "Answers the sales team and takes their orders",
        "--key-account", "Lark app Sales gate (owner: Chief)", "--machine", "Office Mac mini", "--chat", "oc_sales01",
        "--actions", "answers\ncreates Orders\nreads Orders\nchanges Orders (Amount)\nsuggests\nreports\nshows Orders (Open orders)",
        "--plan", "pro"]  # step 23 round 3 R9: record lines need the Pro plan said


def b_machines(fx, ids):
    def gate(**over):
        a = list(GATE)
        for k, v in over.items():
            flag = "--" + k.replace("_", "-")
            if flag in a:
                i = a.index(flag)
                if v is None:
                    del a[i:i + 2]
                else:
                    a[i + 1] = v
            elif v is not None:
                a += [flag, v]
        return machine(fx, *a)
    code, out = gate()
    check("B3 a Gate bot creating rows in a Source without the Gate bot's columns is refused, naming stamp-gate-table",
          code == 2 and "stamp-gate-table" in out and "Void" in out, "refused", out[-400:])
    code, out = fx.org("stamp-gate-table", "--state", fx.state, "--table-id", ids["Stock"])
    check("B3 stamp-gate-table refuses a Mirror", code == 2 and "Source tables only" in out, "refused", out[-200:])
    code, out = fx.org("stamp-gate-table", "--state", fx.state, "--table-id", ids["Orders"])
    code2, out2 = fx.org("stamp-gate-table", "--state", fx.state, "--table-id", ids["Orders"])
    hub = fx.st()["data_hub_base"]["token"]
    cols = {f["name"]: f["type"] for f in fx.lark()["bases"][hub]["tables"][ids["Orders"]]["fields"]}
    check("B3 stamp-gate-table gives Source Ref and Void, twice changes nothing",
          code == 0 and code2 == 0 and cols.get("Void") == "checkbox" and cols.get("Source Ref") == "text"
          and "nothing changed" in out2, "stamped once", "%s / %s" % (out[-200:], out2[-200:]))
    refusals = [
        ("no --chat", dict(chat=None), "needs --chat"),
        ("a chat that is not oc_", dict(chat="sales group"), "needs --chat"),
        ("no menu", dict(actions=None), "needs --actions"),
        ("a Mirror written", dict(actions="creates Stock"), "only its Pipe writes a Mirror"),
        ("a view the table lacks", dict(actions="shows Orders (Nope)"), "has no view 'Nope'"),
        ("a field the table lacks", dict(actions="changes Orders (Nope)"), "has no column 'Nope'"),
        ("a table not registered", dict(actions="reads Ghosts"), "not in the Table Registry"),
        ("a typed key location", dict(key_location="Office Mac, Keychain"), "leave --key-location out"),
        ("a confirmer", dict(confirmer="me"), "has no Confirmer"),
        ("a bad menu line", dict(actions="answers everything"), "takes nothing after it"),
    ]
    bad = [(w, o[-200:]) for w, over, want in refusals for c, o in [gate(**over)] if c != 2 or want not in o]
    check("B3 a Gate bot is refused, writing nothing, for each of %d faults" % len(refusals), not bad,
          "all refused", str(bad))
    code, out = gate()
    rows = [r for r in fx.rows(fx.st()["registry_base"]["token"], fx.st()["tables"]["machine"])]
    row = rows[0] if len(rows) == 1 else {}
    check("B3 a Gate bot row: Kind, Chat, menu as Actions, Key location from gate_bot_keychain, read back",
          code == 0 and row.get("Kind") == ["Gate bot"] and row.get("Chat") == "oc_sales01"
          and row.get("Key location") == "Office Mac mini, login Keychain item breakthrough-company-os / gate-bot-sales-gate"
          and row.get("Actions", "").startswith("answers\ncreates Orders"), "written", "exit %s: %s %s" % (code, out[-300:], row))
    code, out = machine(fx, "--name", "Ops gate", "--kind", "Gate bot", "--what", "x", "--key-account", "y",
                        "--machine", "Office Mac mini", "--chat", "oc_sales01", "--actions", "answers")
    check("B3 a second Gate bot in the same group is refused (one group, one Gate bot)",
          code == 2 and "already lives in the group" in out, "refused", out[-300:])
    code, out = machine(fx, "--name", "Refund gate", "--kind", "Gate bot", "--what", "x", "--key-account", "y",
                        "--machine", "Office Mac mini", "--chat", "oc_refund01", "--actions", "creates Refunds", "--plan", "pro")
    check("B3 a Gate bot writing a table its approvers have not been filled for is refused only when they are missing",
          code == 2 and "lacks the Gate bot's column" in out, "the stamp is asked first", out[-300:])
    base = fx.st()["registry_base"]["token"]
    s = fx.lark()
    trow = [k for k, v in s["bases"][base]["tables"][fx.st()["tables"]["table"]]["records"].items() if v.get("Table") == "Orders"][0]
    s["bases"][base]["tables"][fx.st()["tables"]["table"]]["records"][trow]["Backup approver"] = []
    fx.put(s)
    code, out = machine(fx, "--name", "Orders gate 2", "--kind", "Gate bot", "--what", "x", "--key-account", "y",
                        "--machine", "Office Mac mini", "--chat", "oc_orders02", "--actions", "changes Orders (Amount)", "--plan", "pro")
    check("B3 no gate opens on a table whose Approval lacks a Backup approver (G)",
          code == 2 and "Backup approver is empty" in out, "refused", out[-300:])
    s = fx.lark()
    s["bases"][base]["tables"][fx.st()["tables"]["table"]]["records"][trow]["Backup approver"] = [{"id": "ou_backup"}]
    fx.put(s)
    sup = ["--name", "Support bot", "--kind", "Support bot", "--what", "Takes problem reports and sends alerts",
           "--key-account", "Lark app Support bot (owner: Chief)", "--machine", "Office Mac mini"]
    code, out = machine(fx, *(sup + ["--actions", "reports"]))
    check("B3 a Support bot with Actions is refused", code == 2 and "has no Actions" in out, "refused", out[-200:])
    code, out = machine(fx, *sup)
    srow = [r for r in fx.rows(base, fx.st()["tables"]["machine"]) if r.get("Name") == "Support bot"]
    check("B3 a Support bot row, Key location from support_bot_keychain",
          code == 0 and srow and srow[0].get("Key location", "").endswith("breakthrough-company-os / support-bot-support-bot"),
          "written", "exit %s: %s" % (code, out[-300:]))
    code, out = machine(fx, *(["--name", "Support bot 2"] + sup[2:]))
    check("B3 a second Support bot is refused (one at a time)", code == 2 and "one at a time" in out, "refused", out[-200:])
    aud = ["--name", "Auditor", "--kind", "Auditor", "--what", "Reads every subtree and table at night, reports into Requests",
           "--key-account", "Lark app Auditor (owner: Chief)", "--machine", "Office Mac mini"]
    code, out = machine(fx, *aud)
    check("B3 an Auditor without a Schedule is refused", code == 2 and "needs --schedule" in out, "refused", out[-200:])
    code, out = machine(fx, *(aud + ["--schedule", "every night at 2"]))
    arow = [r for r in fx.rows(base, fx.st()["tables"]["machine"]) if r.get("Name") == "Auditor"]
    check("B3 an Auditor row (Q3), Key location from auditor_keychain",
          code == 0 and arow and arow[0].get("Kind") == ["Auditor"]
          and arow[0].get("Key location", "").endswith("/ auditor-auditor"), "written", "exit %s: %s" % (code, out[-300:]))
    code, out = machine(fx, "--name", "ZZ pipe", "--kind", "Pipe", "--what", "x", "--key-account", "y", "--machine", "m",
                        "--source", "ZZ Shop", "--route", "api", "--schedule", "hourly", "--actions", "creates Stock",
                        "--chat", "oc_pipe")
    check("B3 a Chat on anything but a Gate bot is refused", code == 2 and "only a Gate bot has a Chat" in out, "refused", out[-200:])
    code, out = fx.reg("check", "--state", fx.state)
    check("B3 check passes with a Gate bot, a Support bot and an Auditor", code == 0, "exit 0", out[-500:])
    out_file = os.path.join(fx.tmp, "built.json")
    code, out = fx.reg("built-state", "--state", fx.state, "--out", out_file)
    built = json.loads(Path(out_file).read_text()) if code == 0 else {}
    g = [m for m in built.get("machines", []) if m["kind"] == "Gate bot"]
    g = g[0] if g else {}
    check("B3 built-state: a Gate bot carries its group, its menu in Q6's order and its views; grants keep only "
          "what a process's needs are compared with",
          g.get("chat") == "oc_sales01" and g.get("menu") == ["answers", "creates", "reads", "changes", "suggests", "reports", "shows"]
          and g.get("views") == [{"table": "Orders", "view": "Open orders"}]
          and g.get("grants") == [{"table": "Orders", "action": "creates"}, {"table": "Orders", "action": "reads"},
                                  {"table": "Orders", "action": "changes", "field": "Amount"}],
          "chat, menu, views, grants", str(g))
    s = fx.lark()
    mt = s["bases"][base]["tables"][fx.st()["tables"]["machine"]]["records"]
    gid = [k for k, v in mt.items() if v.get("Name") == "Sales gate"][0]
    mt[gid]["Chat"] = "the sales group"
    aid = [k for k, v in mt.items() if v.get("Name") == "Auditor"][0]
    mt[aid]["Actions"] = "reads Orders"
    fx.put(s)
    code, out = fx.reg("check", "--state", fx.state)
    check("B3 check names a Gate bot whose Chat is not a chat ID and an Auditor with an Actions line",
          code == 1 and "Sales gate': a Gate bot's Chat" in out and "Auditor': Actions line reads Orders" in out,
          "both named", "exit %s: %s" % (code, out[-600:]))
    mt[gid]["Chat"] = "oc_sales01"
    mt[aid]["Actions"] = ""
    fx.put(s)


def roster(fx):
    st = fx.st()
    return fx.rows(st["registry_base"]["token"], st["tables"]["staff"])


def b_people(fx):
    code, out = fx.org("people-add", "--state", fx.state, "--person", "me", "--name", "Tan", "--role", "Chief")
    r = roster(fx)
    check("B4 the Chief joins the roster with union_id read from Lark, and is the Super Admin by default (S0)",
          code == 0 and len(r) == 1 and r[0].get("Union ID") == "on_fixture" and r[0].get("Super Admin") is True
          and r[0].get("Status") == ["Active"], "one row", "exit %s: %s %s" % (code, out[-300:], r))
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_amy01", "--name", "Amy", "--role", "Staff")
    check("B4 a staff member is added; the Chief's one manual step names the Data Hub role Staff",
          code == 0 and len(roster(fx)) == 2 and "the role 'Staff'" in out, "added", out[-300:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_amy01", "--name", "Amy Lim", "--role", "Staff")
    check("B4 adding the same person again updates their row, never a second",
          code == 0 and len(roster(fx)) == 2 and "updated" in out, "one row", out[-200:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_bob01", "--name", "Bob", "--role", "Chief")
    check("B4 a second Chief is refused", code == 2 and "already the Chief" in out, "refused", out[-200:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "Bob", "--name", "Bob", "--role", "Staff")
    check("B4 a person is me or an open_id, never a guessed name", code == 2 and "never guess" in out, "refused", out[-200:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_ghost", "--name", "Ghost", "--role", "Staff",
                       FAKE_NO_USER="ou_ghost")
    check("B4 a person Lark does not know: stopped, nothing written", code == 3 and len(roster(fx)) == 2, "exit 3", out[-200:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_hod01", "--name", "Hana", "--role", "Lead",
                       "--super-admin")
    admins = [x.get("Name") for x in roster(fx) if x.get("Super Admin") is True]
    check("B4 --super-admin moves the tick: exactly one Super Admin (S0, S5)", code == 0 and admins == ["Hana"],
          "Hana alone", "exit %s: %s %s" % (code, out[-300:], admins))
    code, out = fx.reg("check", "--state", fx.state)
    check("B4 check passes on the roster", code == 0, "exit 0", out[-400:])
    s = fx.lark()
    st = fx.st()
    recs = s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["staff"]]["records"]
    hid = [k for k, v in recs.items() if v.get("Name") == "Hana"][0]
    aid = [k for k, v in recs.items() if v.get("Name") == "Amy Lim"][0]
    recs[hid]["Super Admin"] = False
    recs[aid]["Union ID"] = "amy"
    fx.put(s)
    code, out = fx.reg("check", "--state", fx.state)
    check("B4 check names a roster with no Super Admin and a Union ID that is not a union_id",
          code == 1 and "nobody is ticked as Super Admin" in out and "Union ID reads 'amy'" in out, "both named", out[-500:])
    recs[hid]["Super Admin"] = True
    recs[aid]["Union ID"] = "on_amy01"
    fx.put(s)
    code, out = fx.org("people-remove", "--state", fx.state, "--name", "Hana")
    check("B4 the Super Admin cannot be removed until another is named", code == 2 and "Name another first" in out,
          "refused", out[-200:])
    code, out = fx.org("people-remove", "--state", fx.state, "--name", "Tan")
    check("B4 the Chief is never removed", code == 2 and "Chief" in out, "refused", out[-200:])
    before = [x for x in roster(fx) if x.get("Name") == "Amy Lim"][0]
    code, out = fx.org("people-remove", "--state", fx.state, "--person", "ou_amy01", "--on", "2026-11-20")
    after = [x for x in roster(fx) if x.get("Name") == "Amy Lim"][0]
    check("B4 people-remove marks Left and the date, the row stays, nothing else moves, and says what leaving means",
          code == 0 and after.get("Status") == ["Left"] and after.get("Left on", "").startswith("2026-11-20")
          and after.get("Union ID") == before.get("Union ID") and "delete their stored Base login" in out,
          "marked", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("people-remove", "--state", fx.state, "--name", "Amy Lim")
    check("B4 removing again changes nothing", code == 0 and "already marked Left" in out, "no change", out[-200:])


def b_roles(fx, ids):
    out_file = os.path.join(fx.tmp, "roles.json")
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file)
    roles = json.loads(Path(out_file).read_text()) if code == 0 else {}
    hub = fx.st()["data_hub_base"]["token"]
    s0 = fx.lark()["bases"][hub]
    check("B5 staff-roles without --apply changes nothing in Lark", code == 0 and "DRY RUN" in out and not s0.get("roles")
          and not s0.get("is_advanced"), "dry run", out[-300:])
    st = (roles.get("Staff") or {}).get("table_rule_map", {})
    o = st.get("Orders", {})
    fp = (o.get("field_rule") or {}).get("field_perms", {})
    rows_rule = (o.get("record_rule") or {}).get("edit_filter_rule_group", {})
    check("B5 Staff on a first-level Source: add, never delete, own rows only (Created by or Owner, K)",
          o.get("perm") == "edit" and o["record_rule"]["record_operations"] == ["add"]
          and o["record_rule"]["other_record_all_read"] is False and rows_rule.get("conjunction") == "or"
          and [r["filters"][0]["field_name"] for r in rows_rule.get("filter_rules", [])] == ["Created by", "Owner"],
          "add only, own rows", json.dumps(o)[:400])
    check("B5 Staff columns: Amount (under Approval), Owner and Source Ref fill-only, Customer and Status edit (U6), "
          "Void edit (Q7), system read",
          fp.get("Amount") == "create" and fp.get("Owner") == "create" and fp.get("Customer") == "edit"
          and fp.get("Status") == "edit" and fp.get("Void") == "edit" and fp.get("Created by") == "read"
          and fp.get("Source Ref") == "create"
          and fp.get("Last modified by") == "read", "as ruled", str(fp))
    rf = st.get("Refunds", {})
    check("B5 Staff on a second-level Source (Approval creates): read-only, own rows, adds nothing (M, K (1))",
          rf.get("perm") == "read_only" and rf["record_rule"]["record_operations"] == []
          and rf["record_rule"].get("read_filter_rule_group"), "read-only", json.dumps(rf)[:300])
    check("B5 Staff on a Mirror: no access", st.get("Stock") == {"perm": "no_perm"}, "no_perm", str(st.get("Stock")))
    mg = (roles.get("Manager") or {}).get("table_rule_map", {})
    check("B5 Manager: Source edit every row, add never delete; Mirror read-only; nowhere manage (Q10)",
          mg.get("Orders", {}).get("perm") == "edit" and mg["Orders"]["record_rule"]["other_record_all_read"] is True
          and mg["Orders"]["record_rule"]["record_operations"] == ["add"] and mg.get("Stock", {}).get("perm") == "read_only"
          and mg["Orders"]["field_rule"]["field_perms"].get("Source Ref") == "create"
          and "manage" not in json.dumps(roles), "as ruled", json.dumps(mg)[:300])
    # Step 23 round 5, R17 (Plan Q16): a third role, Approver, for the tables whose Approval needs a yes.
    check("B5 copying and downloading off for all three roles (U31; Approver by R17)",
          all(r.get("base_rule_map") == {"copy": False, "download": False} for r in roles.values())
          and sorted(roles) == ["Approver", "Manager", "Staff"],
          "off", str([r.get("base_rule_map") for r in roles.values()]))
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply", FAKE_FREE_PLAN="1")
    check("B5 --apply on a plan without advanced permissions stops, nothing made", code == 3 and "STOPPED" in out
          and not fx.lark()["bases"][hub].get("roles"), "exit 3", out[-300:])
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    lr = fx.lark()["bases"][hub]
    check("B5 --apply turns advanced permissions on, makes the three roles and reads them back (Approver by R17)",
          code == 0 and lr.get("is_advanced")
          and sorted(r["role_name"] for r in lr.get("roles", {}).values()) == ["Approver", "Manager", "Staff"],
          "three roles", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    check("B5 --apply again updates, never a second role", code == 0 and len(fx.lark()["bases"][hub]["roles"]) == 3
          and "updated the role" in out, "three roles", out[-300:])
    base = fx.st()["registry_base"]["token"]
    s = fx.lark()
    recs = s["bases"][base]["tables"][fx.st()["tables"]["table"]]["records"]
    oid = [k for k, v in recs.items() if v.get("Table") == "Orders"][0]
    recs[oid]["Approval"] = "changes"
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply", FAKE_IGNORE_ROLE_WRITE="1")
    check("B5 a role Lark answers ok but never changes fails the read-back", code == 1 and "role 'Staff', table 'Orders' reads" in out,
          "exit 1", "exit %s: %s" % (code, out[-400:]))
    recs[oid]["Approval"] = "changes Amount"
    recs[oid]["Table ID"] = "tblNOPE"
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state)
    check("B5 a table whose columns cannot be read: refused, nothing derived", code == 2 and "cannot be read" in out,
          "refused", out[-300:])
    recs[oid]["Table ID"] = ids["Orders"]
    fx.put(s)
    # Q13 (ruling C0): the Chief ticks 'Staff may read' on one Mirror at a time.
    sid = [k for k, v in recs.items() if v.get("Table") == "Stock"][0]
    recs[sid]["Staff may read"] = True
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file)
    roles = json.loads(Path(out_file).read_text()) if code == 0 else {}
    sk = ((roles.get("Staff") or {}).get("table_rule_map") or {}).get("Stock", {})
    check("B5 a Mirror ticked 'Staff may read' (Q13): Staff read it, every row, add nothing; copy and download stay off",
          code == 0 and sk.get("perm") == "read_only" and sk["record_rule"]["record_operations"] == []
          and sk["record_rule"]["other_record_all_read"] is True and sk["field_rule"]["field_perm_mode"] == "all_read"
          and roles["Staff"]["base_rule_map"] == {"copy": False, "download": False}, "read-only", json.dumps(sk)[:300])
    recs[sid]["Staff may read"] = False
    recs[oid]["Staff may read"] = True
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state)
    check("B5 'Staff may read' ticked on a Source table: refused, nothing derived (Mirror tables only)",
          code == 2 and "for Mirror tables only" in out, "refused", out[-300:])
    recs[oid]["Staff may read"] = False
    fx.put(s)


def brains(fx):
    st = fx.st()
    return fx.rows(st["registry_base"]["token"], st["tables"]["brain"])


def b_brain(fx):
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Tan", "--person", "me", "--role", "Chief",
                       "--subtree-root", "https://fake.larksuite.com/wiki/ROOTtan", "--person-app", "cli_zztan001")
    code2, out2 = fx.org("brain-add", "--state", fx.state, "--brain", "Hana", "--person", "ou_hod01", "--role", "Lead",
                         "--subtree-root", "https://fake.larksuite.com/wiki/ROOThana")
    b = {x.get("Brain"): x for x in brains(fx)}
    check("B6 brain-add writes the Chief's and a Lead's rows, read back", code == 0 and code2 == 0 and
          b.get("Hana", {}).get("Role") == ["Lead"] and b.get("Tan", {}).get("Person app") == "cli_zztan001",
          "two rows", "%s / %s" % (out[-200:], out2[-200:]))
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Kim", "--person", "ou_kim01", "--role", "Lead",
                       "--person-app", "SECRETabcdefghijklmnopqrstuvwxyz")
    check("B6 a Person app that is not an App ID is refused (U25)", code == 2 and "never the App Secret" in out, "refused", out[-200:])
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Hana 2", "--person", "ou_hod01", "--role", "Lead")
    check("B6 one person, one brain", code == 2 and "One person, one brain" in out, "refused", out[-200:])
    code, out = fx.org("mark-left", "--state", fx.state, "--brain", "Hana")
    check("B6 mark-left before edit rights are taken back is refused (R1)", code == 2 and "--edit-taken-back" in out
          and brains(fx) and [x for x in brains(fx) if x.get("Brain") == "Hana"][0].get("Status") == ["Active"],
          "refused, row unchanged", out[-200:])
    code, out = fx.org("mark-left", "--state", fx.state, "--brain", "Tan", "--edit-taken-back")
    check("B6 the Chief's brain is never marked Left", code == 2, "refused", out[-200:])
    code, out = fx.org("mark-left", "--state", fx.state, "--brain", "Hana", "--edit-taken-back", "--on", "2026-11-20")
    h = [x for x in brains(fx) if x.get("Brain") == "Hana"][0]
    check("B6 mark-left: Left, the date, the Chief as caretaker, a successor due 30 days on (R2)",
          code == 0 and h.get("Status") == ["Left"] and h.get("Left on", "").startswith("2026-11-20")
          and [c.get("id") for c in h.get("Caretaker", [])] == ["ou_fixture"] and h.get("Successor due", "").startswith("2026-12-20"),
          "marked", "exit %s: %s %s" % (code, out[-300:], h))
    code, out = fx.org("caretaker", "--state", fx.state, "--brain", "Hana", "--caretaker", "ou_hod02", "--due", "2027-01-10")
    h = [x for x in brains(fx) if x.get("Brain") == "Hana"][0]
    check("B6 caretaker changes the caretaker and the due date", code == 0 and h.get("Successor due", "").startswith("2027-01-10")
          and [c.get("id") for c in h.get("Caretaker", [])] == ["ou_hod02"], "changed", out[-200:])
    code, out = fx.org("caretaker", "--state", fx.state, "--brain", "Tan", "--due", "2027-01-10")
    check("B6 a caretaker holds a leaver's things only", code == 2, "refused", out[-200:])
    code, out = fx.reg("check", "--state", fx.state)
    check("B6 check passes on the Brain Registry", code == 0, "exit 0", out[-300:])


def b_ticket(fx):
    fx.org("brain-add", "--state", fx.state, "--brain", "Kim", "--person", "ou_kim01", "--role", "Lead",
           "--subtree-root", "https://fake.larksuite.com/wiki/ROOTkim")
    code, out = fx.org("groups", "--state", fx.state, "--management-group", "oc_mgmt01", "--help-group", "oc_help01")
    check("B7 groups keeps the two chat IDs in the state file", code == 0 and fx.st().get("management_group") == "oc_mgmt01"
          and fx.st().get("help_group") == "oc_help01", "kept", out[-200:])
    ticket = os.path.join(fx.tmp, "kim.ticket.json")
    code, out = fx.org("issue-ticket", "--state", fx.state, "--brain", "Hana", "--out", ticket)
    check("B7 no ticket for a leaver", code == 2 and not os.path.exists(ticket), "refused", out[-200:])
    code, out = fx.org("issue-ticket", "--state", fx.state, "--brain", "Kim", "--out", ticket)
    t = json.loads(Path(ticket).read_text()) if code == 0 else {}
    mode = stat.S_IMODE(os.stat(ticket).st_mode) if code == 0 else 0
    check("B7 issue-ticket writes where the company is, for Kim's union_id, readable by the owner only",
          code == 0 and t.get("union_id") == "on_kim01" and t.get("registry_base") == fx.st()["registry_base"]["token"]
          and t.get("operations_base") == fx.st()["operations_base"]["token"] and t.get("management_group") == "oc_mgmt01"
          and mode == 0o600, "written, 0600", "exit %s: %s %s" % (code, out[-200:], t))
    flat = json.dumps(t)
    check("B7 the ticket carries no key, secret or login", not re.search(r"(?i)secret|password|cli_|sk-|refresh", flat),
          "clean", flat[:300])
    joined = os.path.join(fx.tmp, "kim-state.json")
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", joined, FAKE_ME="ou_amy01")
    check("B7 read-ticket refuses a profile acting as someone else", code == 2 and "issued to someone else" in out
          and not os.path.exists(joined), "refused", out[-200:])
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", joined, FAKE_ME="ou_kim01", FAKE_TENANT="other")
    check("B7 read-ticket refuses a profile in another tenant", code == 2 and "tenant" in out and not os.path.exists(joined),
          "refused", out[-200:])
    lark_before = Path(fx.env["FAKE_LARK_STATE"]).read_text()
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", joined, FAKE_ME="ou_kim01",
                       FAKE_DENY_BASES=t.get("registry_base", ""))
    check("B7 Lark refuses the registry: stop, ask the Chief, create nothing (C)",
          code == 3 and "ask the Chief to share" in out and not os.path.exists(joined)
          and Path(fx.env["FAKE_LARK_STATE"]).read_text() == lark_before, "exit 3", out[-300:])
    wrong = dict(t, registry_base="basNOPE")
    wt = os.path.join(fx.tmp, "wrong.ticket.json")
    Path(wt).write_text(json.dumps(wrong))
    code, out = fx.org("read-ticket", "--ticket", wt, "--state", joined, FAKE_ME="ou_kim01")
    check("B7 a registry that is not there: stop, wrong ticket, create nothing", code == 2 and "not there" in out
          and not os.path.exists(joined) and Path(fx.env["FAKE_LARK_STATE"]).read_text() == lark_before, "exit 2", out[-300:])
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", joined, FAKE_ME="ou_kim01",
                       FAKE_DENY_BASES=t.get("operations_base", ""))
    js = json.loads(Path(joined).read_text()) if os.path.exists(joined) else {}
    check("B7 read-ticket joins: the state file is written from what Lark returned, nothing made in Lark; an "
          "Operations Base not shared yet is left out with a warning",
          code == 0 and js.get("complete") is True and js.get("data_hub_base", {}).get("token") == fx.st()["data_hub_base"]["token"]
          and sorted(js.get("tables", {})) == ["brain", "info", "machine", "staff", "table"] and "operations_base" not in js
          and "WARNING: the Operations Base could not be read" in out
          and Path(fx.env["FAKE_LARK_STATE"]).read_text() == lark_before, "joined", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", joined, FAKE_ME="ou_kim01")
    js = json.loads(Path(joined).read_text()) if os.path.exists(joined) else {}
    check("B7 reading the ticket again once Operations is shared adds its tables to the same state file",
          code == 0 and sorted(js.get("operations_tables", {})) == ["health", "requests"]
          and js.get("operations_base", {}).get("token") == t.get("operations_base"), "added", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("schema-version", "--state", joined, FAKE_ME="ou_kim01")
    check("B7 the joined state file serves schema-version (a joiner's machines can start)", code == 0, "exit 0", out[-200:])
    code, out = fx.reg("check", "--state", joined, FAKE_ME="ou_kim01")
    check("B7 registry.py check reads the joined state file (in the fake, which has no permission model)", code == 0,
          "exit 0", out[-300:])
    code, out = fx.org("requests", "--state", joined, "--mine", FAKE_ME="ou_kim01")
    check("B7 the joiner's Session reads Requests through the joined state file", code == 0 and "Requests:" in out,
          "read", out[-200:])
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", fx.state, FAKE_ME="ou_kim01")
    check("B7 read-ticket never writes over a state file", code == 0 and "already holds" in out, "kept", out[-200:])


def b_requests(fx):
    empty = os.path.join(fx.tmp, "none.json")
    code, out = fx.org("requests", "--state", empty)
    check("B8 requests with no state file: exit 5, nothing to say", code == 5, "exit 5", out[-200:])
    code, out = fx.org("request-raise", "--state", fx.state, "--kind", "Data CR", "--request", "change it")
    check("B8 a Session never files a Data CR (it comes from a Gate bot's card)", code == 2, "refused", out[-200:])
    code, out = fx.org("request-raise", "--state", fx.state, "--kind", "New table", "--request",
                       "A table for supplier quotes", "--assigned-to", "me", "--table", "Supplier Quotes", "--ref", "new-quotes")
    st = fx.st()
    rows = fx.rows(st["operations_base"]["token"], st["operations_tables"]["requests"])
    r = rows[0] if len(rows) == 1 else {}
    check("B8 request-raise: an Open row, raised by me through Session, read back (Q10)",
          code == 0 and r.get("Kind") == ["New table"] and r.get("Status") == ["Open"] and r.get("Raised through") == "Session"
          and [x.get("id") for x in r.get("Raised by", [])] == ["ou_fixture"] and r.get("Raised at"),
          "one row", "exit %s: %s %s" % (code, out[-200:], r))
    code, out = fx.org("request-raise", "--state", fx.state, "--kind", "New table", "--request", "again", "--ref", "new-quotes")
    check("B8 the same Ref never opens a second Open row", code == 0 and "already there" in out
          and len(fx.rows(st["operations_base"]["token"], st["operations_tables"]["requests"])) == 1, "one row", out[-200:])
    fx.org("request-raise", "--state", fx.state, "--kind", "Re-home", "--request", "Page Pricing, for Kim",
           "--assigned-to", "ou_kim01")
    code, out = fx.org("requests", "--state", fx.state, "--json")
    allopen = json.loads(out).get("open", []) if code == 0 else []
    code2, out2 = fx.org("requests", "--state", fx.state, "--mine", "--json")
    mine = json.loads(out2).get("open", []) if code2 == 0 else []
    check("B8 requests lists the open rows; --mine only mine (十三条 6)", len(allopen) == 2 and len(mine) == 1
          and mine[0]["kind"] == "New table", "2 open, 1 mine", "%s / %s" % (out[-200:], out2[-200:]))
    rid = r.get("_id", "")
    code, out = fx.org("request-close", "--state", fx.state, "--id", rid, "--status", "Declined")
    check("B8 a Declined Request says why", code == 2 and "says why" in out, "refused", out[-200:])
    code, out = fx.org("request-close", "--state", fx.state, "--id", rid, "--status", "Done", "--outcome", "Built it")
    r2 = [x for x in fx.rows(st["operations_base"]["token"], st["operations_tables"]["requests"]) if x["_id"] == rid][0]
    check("B8 request-close: Done, Closed at and by, the Outcome, read back",
          code == 0 and r2.get("Status") == ["Done"] and r2.get("Outcome") == "Built it" and r2.get("Closed at")
          and [x.get("id") for x in r2.get("Closed by", [])] == ["ou_fixture"], "closed", "exit %s: %s" % (code, out[-200:]))
    code, out = fx.org("request-close", "--state", fx.state, "--id", rid, "--status", "Done")
    check("B8 closing again changes nothing", code == 0 and "already Done" in out, "no change", out[-200:])
    nostate = os.path.join(fx.tmp, "solo-state.json")
    s = fx.st()
    for k in ("operations_base", "operations_tables"):
        s.pop(k)
    Path(nostate).write_text(json.dumps(s))
    code, out = fx.org("requests", "--state", nostate)
    check("B8 a company of one (no Operations Base): requests exit 5", code == 5, "exit 5", out[-200:])


def wiki(fx, node):
    return fx.lark().get("wiki_members", {}).get(node, {})


def gate_row(fx):
    st = fx.st()
    return [r for r in fx.rows(st["registry_base"]["token"], st["tables"]["machine"]) if r.get("Name") == "Sales gate"][0]


def b_batch(fx):
    """B9: the master contract batch (C1, C9, step 16 call 5)."""
    app = "cli_zzgate01"
    code, out = machine(fx, *(GATE + ["--app-id", "AbCdSecretValue1234567890xyz"]))
    check("B9 register-machine refuses a Secret where the App ID goes, writing nothing",
          code == 2 and "never the App Secret" in out and not gate_row(fx).get("App ID"), "refused", out[-300:])
    code, out = machine(fx, *(GATE + ["--app-id", app]))
    check("B9 register-machine --app-id writes the row's App ID and reads it back (step 16 call 5)",
          code == 0 and gate_row(fx).get("App ID") == app, "written", "exit %s: %s" % (code, out[-300:]))
    t1, t2 = "WIKItanAllStaff01", "WIKItanManagers01"
    good = ["--folder", "Tan | All staff | %s" % t1, "--folder", "tan | Management | %s" % t2]
    sw = lambda *a, **env: fx.reg("set-wiki-folders", "--state", fx.state, *a, **env)  # noqa: E731
    code, out = sw("--name", "Sales gate", "--app-id", app, "--folder", "Nobody | All staff | WIKInobody0001", *good)
    check("B9 set-wiki-folders refuses a line whose brain is not in the Brain Registry, sharing nothing",
          code == 2 and "Nobody | All staff" in out and not wiki(fx, t1) and not gate_row(fx).get("Wiki folders"),
          "refused", out[-300:])
    code, out = sw("--name", "Sales gate", "--app-id", app, "--folder", "Tan | All staff | short")
    check("B9 set-wiki-folders refuses a line that is not '<brain> | <audience> | <node token>'", code == 2
          and "is not '<brain" in out, "refused", out[-200:])
    code, out = sw("--name", "Auditor", "--app-id", app, *good)
    check("B9 set-wiki-folders refuses a row that is not a live Gate bot", code == 2 and "not one live Gate bot" in out
          and not wiki(fx, t1), "refused", out[-200:])
    code, out = sw("--name", "Sales gate", "--app-id", "cli_zzother01", *good)
    check("B9 set-wiki-folders refuses an app other than the one on the row, sharing nothing",
          code == 2 and "names the app cli_zzgate01" in out and not wiki(fx, t1), "refused", out[-200:])
    code, out = sw("--name", "Sales gate", "--app-id", "AbCdSecretValue1234567890xyz", *good)
    check("B9 set-wiki-folders never takes a Secret for an App ID", code == 2 and "never the App Secret" in out,
          "refused", out[-200:])
    code, out = sw("--name", "Sales gate", "--app-id", app, *good, FAKE_WIKI_SHARE_EDIT="1")
    check("B9 a folder share that reads back as edit fails, and the cell is not written",
          code == 3 and "edit/container" in out and not gate_row(fx).get("Wiki folders"), "exit 3", "exit %s: %s" % (code, out[-300:]))
    s = fx.lark()
    s.get("wiki_members", {}).pop(t1, None)
    s.get("wiki_members", {}).pop(t2, None)
    fx.put(s)
    code, out = sw("--name", "Sales gate", "--app-id", app, *good, FAKE_WIKI_NO_READBACK="1")
    check("B9 a folder share that does not read back fails, and the cell is not written",
          code == 3 and "reads nothing" in out and not gate_row(fx).get("Wiki folders"), "exit 3", "exit %s: %s" % (code, out[-300:]))
    code, out = sw("--name", "Sales gate", "--app-id", app, *good)
    w1, w2 = wiki(fx, t1).get(app, {}), wiki(fx, t2).get(app, {})
    check("B9 set-wiki-folders: each folder shared to the app as view on the folder and its pages, then the cell, "
          "read back (C1)",
          code == 0 and "WIKI FOLDERS SET" in out and (w1.get("perm"), w1.get("perm_type"), w1.get("member_type")) == ("view", "container", "appid")
          and w2.get("perm") == "view" and gate_row(fx).get("Wiki folders") == "Tan | All staff | %s\ntan | Management | %s" % (t1, t2),
          "two folders", "exit %s: %s %s" % (code, out[-300:], gate_row(fx).get("Wiki folders")))
    code, out = sw("--name", "Sales gate", "--app-id", app, "--folder", "Tan | All staff | %s" % t1)
    check("B9 run again with fewer folders: the cell follows, and the folder dropped is named as still shared, with unshare-app",
          code == 0 and gate_row(fx).get("Wiki folders") == "Tan | All staff | %s" % t1 and "NOTE" in out and t2 in out
          and "unshare-app" in out and wiki(fx, t2).get(app), "noted", out[-400:])
    st = fx.st()
    reg, mtab = st["registry_base"]["token"], st["tables"]["machine"]
    s = fx.lark()
    s["bases"][reg]["tables"][mtab]["fields"] = [x for x in s["bases"][reg]["tables"][mtab]["fields"]
                                                 if x["name"] not in ("Wiki folders", "App ID")]
    fx.put(s)
    code, out = sw("--name", "Sales gate", "--app-id", app, *good)
    code2, out2 = machine(fx, *(GATE + ["--app-id", app]))
    check("B9 on a Machine Registry made before the two columns, set-wiki-folders and register-machine --app-id "
          "refuse and name add-registry machine", code == 2 and code2 == 2 and "add-registry machine" in out
          and "add-registry machine" in out2, "refused", "%s / %s" % (out[-200:], out2[-200:]))
    code, out = fx.reg("add-registry", "machine", "--state", fx.state)
    have = {x["name"] for x in fx.lark()["bases"][reg]["tables"][mtab]["fields"]}
    code2, out2 = fx.reg("check", "--state", fx.state)
    check("B9 add-registry machine on the older table adds Wiki folders and App ID, and check passes",
          code == 0 and {"Wiki folders", "App ID"} <= have and "Wiki folders" in out and code2 == 0,
          "added", "exit %s/%s: %s %s" % (code, code2, out[-300:], out2[-300:]))
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", "AbCdSecretValue1234567890xyz", "--kind", "Gate bot")
    check("B9 unshare-app never takes a Secret for an App ID", code == 2 and "never the App Secret" in out, "refused", out[-200:])
    lines = ["--wiki-folder", "Tan | All staff | %s" % t1, "--wiki-folder", "tan | Management | %s" % t2]
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", app, "--kind", "Gate bot", *lines,
                       FAKE_IGNORE_MEMBER_REMOVE="1")
    check("B9 unshare-app: a removal Lark answers ok but never makes fails the read-back and names what is left",
          code == 3 and "still holds" in out and "wiki folder %s" % t1 in out and members(fx, "registry_base", app) == "view",
          "exit 3", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", app, "--kind", "Gate bot", *lines)
    check("B9 unshare-app takes the Gate bot's app off the registry, Operations and each wiki folder, read back (C9)",
          code == 0 and "UNSHARED" in out and members(fx, "registry_base", app) is None
          and members(fx, "operations_base", app) is None and not wiki(fx, t1).get(app) and not wiki(fx, t2).get(app),
          "taken off", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", app, "--kind", "Gate bot", *lines)
    check("B9 unshare-app again: nothing to take off, exit 0", code == 0 and "taken off" not in out and "UNSHARED" in out,
          "idempotent", out[-200:])
    code0, _ = sw("--name", "Sales gate", "--app-id", app, "--folder", "Tan | All staff | %s" % t1)
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", app, "--kind", "Gate bot")
    check("B9 unshare-app with no --wiki-folder still takes the app off the folders its row's Wiki folders cell names",
          code0 == 0 and code == 0 and "wiki folder %s" % t1 in out and not wiki(fx, t1).get(app), "taken off",
          "exit %s/%s: %s" % (code0, code, out[-300:]))
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", "cli_zzaudit01", "--kind", "Auditor")
    check("B9 unshare-app for the Auditor also takes its Data Hub view", code == 0
          and members(fx, "data_hub_base", "cli_zzaudit01") is None, "taken off", out[-200:])
    code, out = machine(fx, "--name", "Auditor", "--kind", "Auditor", "--what", "Reads every subtree and table at night, reports into Requests",
                        "--key-account", "Lark app Auditor (owner: Chief)", "--machine", "Office Mac mini",
                        "--schedule", "every night at 2", "--app-id", "cli_zzaudit09")
    fx.org("people-add", "--state", fx.state, "--person", "ou_kim01", "--name", "Kim", "--role", "Lead")
    root = "ROOTkimJoinsHere00001"
    code, out = fx.org("share-to-lead", "--state", fx.state, "--person", "ou_kim01", "--root", root)
    check("B9 share-to-lead with no --auditor-app finds the Auditor's app on its Machine Registry row and shares the root to it",
          code == 0 and "from its Machine Registry row: cli_zzaudit09" in out and wiki(fx, root).get("cli_zzaudit09", {}).get("perm") == "view",
          "found", "exit %s: %s" % (code, out[-400:]))
    doc_check()


def doc_check():
    """my-second-brain's add-a-gate-bot.md: every <registry> and <org> command names a real verb and real flags."""
    text = GATE_DOC.read_text(encoding="utf-8") if GATE_DOC.exists() else ""
    bad, seen = [], 0
    for script, path in (("registry", REGISTRY), ("org", ORG)):
        for m in re.finditer(r"python3 <%s> (?:--profile <p> )?([a-z-]+)([^`]*)`" % script, text):
            seen += 1
            verb, rest = m.group(1), m.group(2)
            proc = subprocess.run([sys.executable, str(path), verb, "--help"], capture_output=True, text=True)
            if proc.returncode != 0:
                bad.append("%s %s: no such verb" % (script, verb))
                continue
            bad += ["%s %s %s" % (script, verb, f) for f in re.findall(r"(--[a-z-]+)", rest) if f not in proc.stdout]
    check("B9 add-a-gate-bot.md (the Chief's half): each of its %d registry.py and org.py commands names a real verb and "
          "real flags" % seen, text and seen >= 6 and not bad, "%d commands" % seen, str(bad) if text else "the file is missing")
    words = ["share-to-app", "set-wiki-folders", "stamp-gate-table", "gate_bot_scopes", "unshare-app", "check --chief",
             "breakthrough-company-os"]
    miss = [w for w in words if w not in text]
    prose = re.sub(r"`[^`]*`", "", text)
    check("B9 add-a-gate-bot.md keeps the order's landmarks and no dash separators",
          not miss and "\u2014" not in prose and not re.search(r"\s--\s", prose), "clean", "missing %s" % miss)


def main():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    part_a(schema)
    try:
        part_b()
    except AssertionError as exc:
        failures.append(("B setup", str(exc)[-600:]))
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
