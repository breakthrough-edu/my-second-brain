#!/usr/bin/env python3
"""
step23-round5-accept.py - the msb half of step 23 round 5: one check per finding the Pro run
(the first live run on a Pro tenant, 2026-11-22) left on my-second-brain, against fakes built from the replies
that run recorded ($MSB_ACCEPT_RECORDINGS/pro-run/out). No network.

WHAT IT CHECKS
    R17  (P3, Plan Q16) staff-roles: a column the table's Approval says needs a yes is read only for Manager;
         where a new row needs a yes, Manager adds none; a new Approver role holds only the table's approver
         and stand-in and may change exactly those columns; the Base owner needs no role; Staff unchanged;
         O9 says, in one sentence, that a manager changes money through a change request.
    R18  P1 no --yes on +advperm-enable, and a flag lark-cli itself refuses is a product fault, not an ID;
         P2 +role-list / +role-get decoded from the recorded string-wrapped replies, the read-back tolerant of
         what Lark normalises, a second --apply updates and never makes a second role, the untick (Q13)
         reaches Lark; P4 stamp-gate-table ends by re-deriving the roles, which then cover Source Ref and Void;
         P5 one data role per person: a role change names both steps and reads the roster back.
    R19  P11 O5's no-setting branch blames no plan and names the weekly sweep; P12 the sweep's NOT closed line
         names the page's owner and raises one Request to them (name and link only, never a second);
         P13 a push stopped on 131001 names the Frontline seat's monthly cap, and so does the Lead's J1.
    P9   request-close compares the instant it wrote with Lark's ISO text.
    P14  every wiki-sync provider error carries a Next and Lark's code.
    P24  the glued 'Then Before Export'; the Lead hint on a Chief row; `tables` reads the plan cell and live
         row counts; login-check says when no user is logged in at all; the roster's 'any more' and '80%%'.
    P26  add-a-gate-bot names the Gate app's two subscriptions as the only ones.
    P27  O6's chat search: a group Lark's search misses is searched once more after 20 seconds, nothing more.

    $ python3 dev/step23-round5-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
SCHEMA = REG_DIR / "registry-schema.json"
WIKI_DIR = MSB / "scripts" / "wiki-sync"
# The recorded replies of the live runs live outside the repo: set MSB_ACCEPT_RECORDINGS to their folder.
RECORDINGS = Path(os.environ.get("MSB_ACCEPT_RECORDINGS") or REPO / "dev" / "MSB_ACCEPT_RECORDINGS-not-set").expanduser()
PRO = RECORDINGS / "pro-run" / "out"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


def text(rel):
    p = MSB / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def recorded(name):
    """One reply the Pro run recorded, as lark-cli's `data` (what Lark.run returns)."""
    return json.loads((PRO / name).read_text(encoding="utf-8")).get("data")


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept_r5")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup
ORG = load(REG_DIR / "org.py", "org_r5")
REG = sys.modules.get("registry")


def roles_of(fx):
    st = fx.st()
    return fx.lark()["bases"][st["data_hub_base"]["token"]].get("roles") or {}


def role_named(fx, name):
    return next((v for v in roles_of(fx).values() if v.get("role_name") == name), None)


def table_ids(fx):
    st = fx.st()
    return {v["name"]: k for k, v in fx.lark()["bases"][st["data_hub_base"]["token"]]["tables"].items()}


def registry_rows(fx):
    st = fx.st()
    return fx.lark()["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"]


def add_payments(fx):
    """The Pro run's shape: Payments, where a new row and a change to Amount (RM) both need the Chief's yes."""
    hub = fx.st()["data_hub_base"]["token"]
    d = fx.fake("base", "+table-create", "--base-token", hub, "--name", "Payments",
                "--fields", json.dumps([{"name": "Order No", "type": "text"}, {"name": "Amount (RM)", "type": "number"},
                                        {"name": "Paid On", "type": "datetime"}]))
    tid = d["data"]["table"]["id"]
    fx.reg("stamp-source-table", "--state", fx.state, "--table-id", tid)
    code, out = fx.reg("register-table", "--state", fx.state, "--table-id", tid, "--role", "Source",
                       "--approval", "creates", "--approval", "changes Amount (RM)", "--approver", "me",
                       "--backup-approver", "ou_backup", "--overdue-hours", "24")
    assert code == 0, out
    return tid


def derived(fx, *env_args, **env):
    out_file = os.path.join(fx.tmp, "roles-%d.json" % int(time.time() * 1000000))
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file, **env)
    return code, out, (json.loads(Path(out_file).read_text()) if code == 0 else {})


# [R18 P2] the recorded replies, decoded

class StubLark(ORG.OrgLark):
    """OrgLark whose lark-cli answers are the run's own recorded replies."""

    def __init__(self, replies):
        ORG.OrgLark.__init__(self)
        self.replies = replies
        self.calls = []

    def run(self, args, as_user=True):
        self.calls.append(list(args))
        return self.replies[args[1]]


def p2_recorded():
    if not PRO.exists():
        check("P2 the Pro run's recorded replies are on this computer", False, "", str(PRO))
        return
    lark = StubLark({"+role-list": recorded("o9-role-list.json"), "+role-get": recorded("o9-role-get-rolffVCuLWP.json")})
    roles = lark.role_list("hub")
    check("P2 +role-list's recorded reply (data.data a JSON string of JSON strings) reads as its four roles",
          [(r.get("role_name"), r.get("role_id")) for r in roles] == [
              ("Manager", "rol1baLvmoX"), ("Staff", "rolffVCuLWP"), ("Reader", "rolT65kGjdv"), ("Editor", "rolyh7Ollno")],
          "Manager, Staff, Reader, Editor", str(roles)[:300])
    got = lark.role_get("hub", "rolffVCuLWP")
    check("P2 +role-get's recorded reply reads as the role's whole config: its three tables, copy and download off",
          sorted(got.get("table_rule_map") or {}) == ["Orders", "Orders Mirror", "Payments"]
          and got.get("base_rule_map") == {"copy": False, "download": False}, "three tables",
          str(got)[:300])
    lark = StubLark({"+role-get": recorded("o9-role-get-rol1baLvmoX.json")})
    check("P2 the recorded Manager reply reads too", "Payments" in (lark.role_get("hub", "rol1baLvmoX").get("table_rule_map") or {}),
          "read", "not read")
    # The read-back against what Lark echoes: the Staff role as the runner's hand update put it on the Data
    # Hub (out/g-role-staff-after-update.json), against the rule derive_roles writes for that table.
    live = (StubLark({"+role-get": recorded("g-role-staff-after-update.json")}).role_get("hub", "x")
            .get("table_rule_map") or {})
    row_rule = ORG._rows_rule()
    want_orders = {"perm": "edit", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                   "record_rule": {"record_operations": ["add"], "edit_filter_rule_group": row_rule,
                                   "other_record_all_read": False},
                   "field_rule": {"field_perm_mode": "specify", "field_perms": {
                       "Order No": "edit", "Owner": "create", "Created by": "read", "Order Date": "edit", "Void": "edit",
                       "Source Ref": "create", "Customer": "edit", "Amount (RM)": "edit", "Last modified by": "read"},
                       "allow_edit_and_modify_option_fields": []}}
    want_pay = {"perm": "read_only", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                "record_rule": {"record_operations": [], "other_record_all_read": False, "read_filter_rule_group": row_rule},
                "field_rule": {"field_perm_mode": "all_read"}}
    want_mirror = {"perm": "read_only", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                   "record_rule": {"record_operations": [], "other_record_all_read": True},
                   "field_rule": {"field_perm_mode": "all_read"}}
    diffs = [ORG._rule_differs(live.get(t), w) for t, w in (("Orders", want_orders), ("Payments", want_pay),
                                                            ("Orders Mirror", want_mirror))]
    check("P2 the read-back holds on Lark's own echo: null record_operations, no other_record_all_read, CreatedUser "
          "for Created by, read-only system columns dropped (the recorded Staff role)",
          diffs == [[], [], []], "holds", str(diffs)[:400])
    wrong = json.loads(json.dumps(want_orders))
    wrong["field_rule"]["field_perms"]["Amount (RM)"] = "create"
    off = json.loads(json.dumps(want_mirror))
    off["perm"] = "no_perm"
    check("P2 and still catches what matters: a column that reads edit where create was written, a Mirror that "
          "reads read only after the untick wrote no access",
          ORG._rule_differs(live.get("Orders"), wrong) and ORG._rule_differs(live.get("Orders Mirror"), off),
          "caught", "missed")
    mirror_off = (StubLark({"+role-get": recorded("s5-role-get-staff-mirror-off.json")}).role_get("hub", "x")
                  .get("table_rule_map") or {}).get("Orders Mirror")
    check("P2 the recorded untick reads back as no access (out/s5-role-get-staff-mirror-off.json)",
          ORG._rule_differs(mirror_off, {"perm": "no_perm"}) == [], "no_perm", str(mirror_off))


# [R18 P1, P2, P4] against the fake

def r18(tmp):
    fx = Fx(os.path.join(tmp, "r18"))
    os.makedirs(fx.tmp)
    ids = setup(fx)
    hub = fx.st()["data_hub_base"]["token"]
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    lr = fx.lark()["bases"][hub]
    check("P1 --apply turns advanced permissions on through a lark-cli that refuses --yes on +advperm-enable",
          code == 0 and lr.get("is_advanced") is True and "unknown flag" not in out, "on",
          "exit %s: %s" % (code, out[-400:]))
    check("P2 the first --apply makes the roles and reads them back PASS from the live-shaped answers",
          code == 0 and "made the role 'Staff'" in out and "made the role 'Manager'" in out
          and "is not on the Data Hub after the write" not in out and "PASS" in out, "PASS", out[-500:])
    first = {k: v["role_name"] for k, v in roles_of(fx).items()}
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    again = {k: v["role_name"] for k, v in roles_of(fx).items()}
    check("P2 a second --apply updates the same roles and never makes a second one",
          code == 0 and again == first and "made the role" not in out and out.count("updated the role") == len(first),
          "updated %d" % len(first), "exit %s, %s -> %s: %s" % (code, first, again, out[-400:]))
    # Q13's untick reaches Lark: tick Stock, apply, untick, apply
    recs = registry_rows(fx)
    sid = [k for k, v in recs.items() if v.get("Table") == "Stock"][0]
    s = fx.lark()
    s["bases"][fx.st()["registry_base"]["token"]]["tables"][fx.st()["tables"]["table"]]["records"][sid]["Staff may read"] = True
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    on = (role_named(fx, "Staff")["table_rule_map"].get("Stock") or {}).get("perm")
    s = fx.lark()
    s["bases"][fx.st()["registry_base"]["token"]]["tables"][fx.st()["tables"]["table"]]["records"][sid]["Staff may read"] = False
    fx.put(s)
    code2, out2 = fx.org("staff-roles", "--state", fx.state, "--apply")
    off = role_named(fx, "Staff")["table_rule_map"].get("Stock")
    check("P2 (Q13) the tick and the untick both reach Lark through --apply, each read back",
          code == 0 and on == "read_only" and code2 == 0 and off == {"perm": "no_perm"} and "updated the role 'Staff'" in out2
          and len(roles_of(fx)) == len(first), "read_only, then no_perm", "exit %s/%s, %s, %s: %s" % (
              code, code2, on, off, out2[-300:]))
    # a role list that reads empty must never lead to making the roles again
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply", FAKE_ROLE_LIST_EMPTY="1")
    check("P2 a role list that reads no role at all (not even Lark's Reader and Editor) stops: nothing is made twice",
          code == 1 and "read no role at all" in out and len(roles_of(fx)) == len(first), "stopped",
          "exit %s, %d roles: %s" % (code, len(roles_of(fx)), out[-300:]))
    # two roles of one name: refused, nothing written
    s = fx.lark()
    rr = s["bases"][hub]["roles"]
    rr["rolDUP001"] = dict(role_named(fx, "Staff"))
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    check("P2 two roles named Staff on the Data Hub: refused with the step in Lark, nothing written",
          code == 1 and "more than one role named 'Staff'" in out and "updated the role" not in out, "refused", out[-300:])
    s = fx.lark()
    s["bases"][hub]["roles"].pop("rolDUP001")
    fx.put(s)
    # a table taken out of the Table Registry: the role no longer gives it
    s = fx.lark()
    recs = s["bases"][fx.st()["registry_base"]["token"]]["tables"][fx.st()["tables"]["table"]]["records"]
    rid = [k for k, v in recs.items() if v.get("Table") == "Refunds"][0]
    gone = recs.pop(rid)
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    m = role_named(fx, "Manager")["table_rule_map"].get("Refunds")
    check("P2 a table that left the Table Registry is set to no access on update, never left as it was",
          code == 0 and m == {"perm": "no_perm"}, "no_perm", "exit %s, %s: %s" % (code, m, out[-300:]))
    s = fx.lark()
    s["bases"][fx.st()["registry_base"]["token"]]["tables"][fx.st()["tables"]["table"]]["records"][rid] = gone
    fx.put(s)
    # P1's Next: lark-cli refusing a flag of ours is a product fault
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply", FAKE_UNKNOWN_FLAG="+base-get")
    check("P1 when lark-cli itself refuses a flag, the Next says it is a product fault to report, not an ID or Bot",
          code == 3 and "unknown flag" in out and "a fault in the product to report" in out
          and "Check every ID" not in out and "Bot turned on" not in out, "product fault", out[-500:])
    kind, _ = REG.classify_lark("", "validation", 'unknown flag "--yes" for "lark-cli base +advperm-enable"',
                                "did you mean --as?")
    check("P1 the recorded refusal (out/o9-staff-roles-apply.txt's text) classifies as lark-cli's own, not Lark's",
          kind == "cli", "cli", kind)
    src = (REG_DIR / "org.py").read_text(encoding="utf-8")
    adv = re.search(r"def advperm_enable\(self, token\):.*?return self\.run\((\[.*?\])\)", src, re.S)
    check("P1 advperm_enable passes no --yes (org.py)", adv and "--yes" not in adv.group(1), "no --yes",
          adv.group(1) if adv else "not found")

    # P4: roles applied before the stamp, then stamp-gate-table, then derived again
    fx = Fx(os.path.join(tmp, "p4"))
    os.makedirs(fx.tmp)
    setup(fx)
    hub = fx.st()["data_hub_base"]["token"]
    orders = table_ids(fx)["Orders"]
    # Strip the stamp setup() made, so the roles predate it (as in the Pro run: O9 before route 19).
    s = fx.lark()
    t = s["bases"][hub]["tables"][orders]
    t["fields"] = [f for f in t["fields"] if f["name"] not in ("Source Ref", "Void")]
    fx.put(s)
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    before = (role_named(fx, "Staff")["table_rule_map"]["Orders"]["field_rule"]["field_perms"])
    code, out = fx.org("stamp-gate-table", "--state", fx.state, "--table-id", orders)
    check("P4 stamp-gate-table ends by telling the owner to derive the roles again: the dry run, then --apply on his yes",
          code == 0 and "Next: derive the Data Hub's roles again" in out and "staff-roles --state" in out
          and "--out" in out and "--apply" in out and "on his yes" in out, "said", "exit %s: %s" % (code, out[-500:]))
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    after = role_named(fx, "Staff")["table_rule_map"]["Orders"]["field_rule"]["field_perms"]
    check("P4 derived and applied again, the live Staff role fills Source Ref and edits Void (absent before)",
          "Source Ref" not in before and "Void" not in before and after.get("Source Ref") == "create"
          and after.get("Void") == "edit" and code == 0, "Source Ref create, Void edit", "%s -> %s: %s" % (
              before, after, out[-300:]))
    gate = text("references/add-a-gate-bot.md")
    check("P4 route 19 says the roles are derived again after the stamp, dry run first, --apply on his yes",
          "**the Data Hub's roles again**" in gate and "staff-roles --state <state> --out" in gate
          and "`stamp-gate-table` ends by saying so" in gate, "said", "not said")


# [R17] Q16: Manager, Approver

def r17(tmp):
    fx = Fx(os.path.join(tmp, "r17"))
    os.makedirs(fx.tmp)
    setup(fx)
    add_payments(fx)
    for name in ("Orders", "Payments"):
        code, out = fx.org("stamp-gate-table", "--state", fx.state, "--table-id", table_ids(fx)[name])
        assert code == 0, out
    code, out, roles = derived(fx)
    mg = (roles.get("Manager") or {}).get("table_rule_map", {})
    pay = mg.get("Payments", {})
    pf = (pay.get("field_rule") or {}).get("field_perms") or {}
    check("R17 Manager on Payments (a new row and Amount (RM) need a yes): no new rows, Amount (RM) read only, the "
          "other columns editable, the receipt column and Void read only",
          code == 0 and pay.get("perm") == "edit" and pay["record_rule"]["record_operations"] == []
          and pf.get("Amount (RM)") == "read" and pf.get("Order No") == "edit" and pf.get("Paid On") == "edit"
          and pf.get("Owner") == "edit" and pf.get("Source Ref") == "read" and pf.get("Void") == "read",
          "as ruled", json.dumps(pay)[:500])
    od = mg.get("Orders", {})
    of = (od.get("field_rule") or {}).get("field_perms") or {}
    check("R17 Manager on Orders (only 'changes Amount'): may add rows, Amount read only, Customer and Status edit",
          od.get("perm") == "edit" and od["record_rule"]["record_operations"] == ["add"] and of.get("Amount") == "read"
          and of.get("Customer") == "edit" and of.get("Status") == "edit" and of.get("Source Ref") == "create",
          "as ruled", json.dumps(od)[:400])
    rf = mg.get("Refunds", {})
    check("R17 Manager on Refunds (only 'creates'): no new rows, its columns still editable",
          rf.get("perm") == "edit" and rf["record_rule"]["record_operations"] == []
          and rf["field_rule"]["field_perms"].get("Amount") == "edit", "as ruled", json.dumps(rf)[:300])
    check("R17 Manager on a Mirror stays read only", (mg.get("Stock") or {}).get("perm") == "read_only", "read_only",
          str(mg.get("Stock")))
    ap = (roles.get("Approver") or {}).get("table_rule_map", {})
    apay, aord = ap.get("Payments", {}), ap.get("Orders", {})
    apf = (apay.get("field_rule") or {}).get("field_perms") or {}
    aof = (aord.get("field_rule") or {}).get("field_perms") or {}
    check("R17 one Approver role, only on the tables whose Approval needs a yes (not the Mirror)",
          sorted(ap) == ["Orders", "Payments", "Refunds"] and sorted(roles) == ["Approver", "Manager", "Staff"],
          "Orders, Payments, Refunds", str(sorted(ap)))
    check("R17 Approver on Payments: every row, may add the approved row (filling each column once), may change "
          "Amount (RM), Void read only",
          apay.get("perm") == "edit" and (apay.get("record_rule") or {}).get("record_operations") == ["add"]
          and (apay.get("record_rule") or {}).get("other_record_all_read") is True and apf.get("Amount (RM)") == "edit"
          and apf.get("Order No") == "create" and apf.get("Source Ref") == "create" and apf.get("Void") == "read"
          and apf.get("Created by") == "read", "as ruled", json.dumps(apay)[:500])
    check("R17 Approver on Orders: no new rows, changes Amount only, everything else read only",
          (aord.get("record_rule") or {}).get("record_operations") == [] and aof.get("Amount") == "edit"
          and aof.get("Customer") == "read" and aof.get("Status") == "read", "as ruled", json.dumps(aord)[:400])
    check("R17 no role gives full access, and copying and downloading stay off for all three",
          "manage" not in json.dumps(roles) and all(r["base_rule_map"] == {"copy": False, "download": False}
                                                    for r in roles.values()), "off", "not off")
    st_orders = roles["Staff"]["table_rule_map"]["Orders"]
    check("R17 Staff unchanged (K): Orders add own rows, Amount fill only; Payments read only, own rows",
          st_orders["record_rule"]["record_operations"] == ["add"]
          and st_orders["field_rule"]["field_perms"].get("Amount") == "create"
          and roles["Staff"]["table_rule_map"]["Payments"]["perm"] == "read_only"
          and roles["Staff"]["table_rule_map"]["Payments"]["record_rule"].get("read_filter_rule_group"),
          "unchanged", json.dumps(roles["Staff"])[:400])
    check("R17 the dry run names who goes in the Approver role; the Base owner needs none",
          "Put 'ou_backup' in the role 'Approver'; you, the Base owner, need no role." in out, "named", out[-400:])
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    live_ap = role_named(fx, "Approver")
    check("R17 --apply makes the Approver role on the Data Hub and reads it back, then names its people",
          code == 0 and live_ap and live_ap["table_rule_map"]["Payments"]["field_rule"]["field_perms"]["Amount (RM)"] == "edit"
          and "Put 'ou_backup' in the role 'Approver'" in out, "made", "exit %s: %s" % (code, out[-400:]))
    # two sets of approvers: one Approver role per set, the old one emptied
    s = fx.lark()
    recs = s["bases"][fx.st()["registry_base"]["token"]]["tables"][fx.st()["tables"]["table"]]["records"]
    rid = [k for k, v in recs.items() if v.get("Table") == "Refunds"][0]
    recs[rid]["Approver"] = [{"id": "ou_hana01"}]
    recs[rid]["Backup approver"] = [{"id": "ou_hana02"}]
    fx.put(s)
    code, out, roles = derived(fx)
    check("R17 tables with different approvers get one Approver role each, so nobody holds a money column they do "
          "not approve",
          sorted(roles) == ["Approver (Orders, Payments)", "Approver (Refunds)", "Manager", "Staff"]
          and sorted(roles["Approver (Refunds)"]["table_rule_map"]) == ["Refunds"], "two", str(sorted(roles)))
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
    old = role_named(fx, "Approver")
    check("R17 the Approver role no longer derived is set to no access on every table, and the owner is told to "
          "take its people out",
          code == 0 and old and all(v == {"perm": "no_perm"} for v in old["table_rule_map"].values())
          and "is no longer derived" in out, "emptied", "exit %s, %s: %s" % (code, old, out[-500:]))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    sr = schema["staff_roles"]["roles"]
    check("R17 the schema holds the Approver role (members from the Table Registry's approvers) and Manager's Q16 rule",
          sr.get("Approver", {}).get("members_from") == ["Approver", "Backup approver"]
          and sr["Approver"].get("roster_roles") == [] and any("A manager changes money through a change request" in r for r in sr["Manager"]["rules"])
          and "Q16" in schema["staff_roles"]["plan"], "held", str(sr.get("Approver"))[:300])
    go = text("references/go-organization.md")
    o9 = go[go.find("### Step O9"):go.find("### Step O10")]
    check("R17 O9 tells the owner in one plain sentence that a manager changes money through a change request, like staff",
          "a manager changes them through a change request, like staff" in o9 and "**Approver**" in o9
          and "Dry run first" in o9, "said", o9[:400])


# [R18 P5] one data role per person

def p5(tmp):
    fx = Fx(os.path.join(tmp, "p5"))
    os.makedirs(fx.tmp)
    setup(fx)
    fx.org("people-add", "--state", fx.state, "--person", "me", "--name", "Tan", "--role", "Chief")
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_siew01", "--name", "Siew Ling", "--role", "Staff")
    check("P5 a first role names one step, and says one data role per person",
          code == 0 and "the role 'Staff', and add Siew Ling" in out and "One data role per person" in out
          and "take Siew Ling out" not in out, "one step", out[-300:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_siew01", "--name", "Siew Ling", "--role", "Lead")
    st = fx.st()
    row = [r for r in fx.rows(st["registry_base"]["token"], st["tables"]["staff"]) if r.get("Union ID") == "on_siew01"]
    check("P5 Staff becoming Lead names both steps, out of Staff first, into Manager, and the proof of both",
          code == 0 and "(1) the role 'Staff': take Siew Ling out" in out and "(2) the role 'Manager': add Siew Ling" in out
          and "'Staff' no longer lists Siew Ling, and 'Manager' does" in out, "both", out[-600:])
    check("P5 and reads the roster back: the row reads Lead now, and the old role is named",
          "Read back: the Staff Roster row reads Role Lead; it read Staff before this run" in out
          and len(row) == 1 and row[0].get("Role") == ["Lead"], "read back", "%s: %s" % (row, out[-400:]))
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_siew01", "--name", "Siew Ling", "--role", "Manager")
    check("P5 Lead to Manager is the same data role: no step out", code == 0 and "take Siew Ling out" not in out,
          "no step", out[-300:])
    join = text("references/join-a-company.md")
    go = text("references/go-organization.md")
    check("P5 join-a-company item 7 takes a Staff member out of Staff before Manager, and both lists are read back",
          "the role **Staff**, take `<name>` out, save" in join and "one data role per person" in join
          and "Staff no longer lists them, Manager does" in join, "said", "not said")
    check("P5 O9 item 5 says one data role per person and points at people-add's two steps",
          "One data role per person" in go and "`people-add` prints both steps" in go, "said", "not said")


# [P9] request-close

def p9(tmp):
    fx = Fx(os.path.join(tmp, "p9"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    code, out = fx.org("request-raise", "--state", fx.state, "--kind", "System problem", "--request", "the typed lookup")
    rid = re.search(r"Request (\S+) \(", out).group(1)
    code, out = fx.org("request-close", "--state", fx.state, "--id", rid, "--status", "Done", "--outcome", "fixed",
                       FAKE_DATETIME_ISO="1")
    check("P9 request-close against Lark's ISO read-back ('...T14:41:31.163+08:00') of the epoch it wrote: PASS",
          code == 0 and "Closed at" not in out and "is Done" in out, "PASS", "exit %s: %s" % (code, out[-400:]))
    lark = StubLark({})
    rows = {"recA": {"_id": "recA", "Closed at": "2026-11-22T14:41:31.163+08:00"}}
    lark.record_upsert = lambda *a, **k: None
    lark.record_list = lambda base, table: list(rows.values())
    _, probs = ORG._write_row(lark, "b", "t", {"Closed at": 1795329691163}, "recA", lambda r: True)
    check("P9 the run's own pair (wrote 1795329691163, read '2026-11-22T14:41:31.163+08:00') is the same instant",
          probs == [], "same", str(probs))
    _, probs = ORG._write_row(lark, "b", "t", {"Closed at": 1795329691163 + 3600000}, "recA", lambda r: True)
    check("P9 an instant an hour off still fails the read-back", len(probs) == 1, "fails", str(probs))
    src = (REG_DIR / "org.py").read_text(encoding="utf-8")
    body = src[src.find("def verb_request_close"):src.find("def main(")]
    check("P9 a request-close whose read-back fails says Next", "print(\"Next: open the Request" in body, "Next", "none")


# [R19 P12] the sweep and a page staff own

STAFF_TREE = {
    "WROOTF": {"space_id": "sp1", "title": "Lim · ZZ Co", "parent": ""},
    "WFOLD1": {"space_id": "sp1", "title": "03_SOP", "parent": "WROOTF"},
    "WHERS1": {"space_id": "sp1", "title": "Orders 2026", "parent": "WFOLD1", "owner": "ou_siew01"},
    "WMINE1": {"space_id": "sp1", "title": "Chief note", "parent": "WFOLD1"},
}


def p12(tmp):
    fx = Fx(os.path.join(tmp, "p12"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    s = fx.lark()
    st = fx.st()
    s["wiki_tree"] = STAFF_TREE
    s["wiki_nodes"] = {t: {"link_share_entity": "closed"} for t in STAFF_TREE}
    s["wiki_nodes"]["WHERS1"] = {"link_share_entity": "tenant_readable"}
    brain = s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["brain"]]
    brain["records"]["recB1"] = {"Brain": "Lim", "Subtree root": "https://fake/wiki/WROOTF"}
    fx.put(s)

    def requests():
        st = fx.st()
        return fx.rows(st["operations_base"]["token"], st["operations_tables"]["requests"])

    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close")
    reqs = requests()
    # Round 7 (J4): the line states only what was seen; "only a page's owner can change it" is gone.
    check("P12 the NOT closed line names the page's Lark owner and says the Chief's close did not hold",
          code == 1 and "NOT closed: reads back link sharing tenant_readable" in out
          and "its Lark owner is Person siew01 (ou_siew01)" in out
          and "Your login's close did not hold" in out, "named", "exit %s: %s" % (code, out[-700:]))
    one = reqs[0] if len(reqs) == 1 else {}
    words = (one.get("Request") or "")
    check("P12 the sweep raises one Request to that owner, carrying the page's name and link only",
          len(reqs) == 1 and one.get("Assigned to") == [{"id": "ou_siew01"}] and one.get("Link") == "https://fake/wiki/WHERS1"
          and one.get("Kind") == ["System problem"] and one.get("Status") == ["Open"]
          and "'Orders 2026' (https://fake/wiki/WHERS1)" in words and "Raised a Request to Person siew01" in out,
          "one Request", "%s: %s" % (reqs, out[-400:]))
    check("P12 the Request names no other page and holds no page text (only its name, its link, and how to close it)",
          "Chief note" not in json.dumps(reqs) and "03_SOP" not in json.dumps(reqs)
          and re.sub(r"'Orders 2026' \(https://fake/wiki/WHERS1\)", "", words).count("http") == 0, "clean", words)
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close")
    check("P12 a second sweep while it is open raises no second Request, and says the open one",
          len(requests()) == 1 and "is already open" in out and "no second one was raised" in out, "one",
          "%d: %s" % (len(requests()), out[-400:]))
    s = fx.lark()
    s["wiki_nodes"]["WMINE1"] = {"link_share_entity": "tenant_readable"}
    fx.put(s)
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close", FAKE_WIKI_IGNORE_CLOSE="1")
    check("P12 a page the Chief owns that does not close raises no Request to themselves and says so",
          "You are its Lark owner" in out and len(requests()) == 1, "none", out[-500:])


# [R19 P11, P13] the files

def r19_files():
    go = text("references/go-organization.md")
    o5 = go[go.find("### Step O5"):go.find("### Step O6")]
    check("P11 go-organization.md:7 no longer promises the default closed by hand on every plan: where the console "
          "has it, else the per-object closing and the weekly sweep",
          "the tenant's default link sharing closed by hand where the Admin Console has that setting" in go[:3000]
          and "weekly sharing sweep" in go[:3000], "said", go[:200])
    check("P11 O5's no-setting branch blames no plan and names the weekly sweep as the fence",
          "On any plan the Docs page may hold no default" in o5 and "On Lark's free plan the Docs page" not in o5
          and "Your plan has no setting" not in o5 and "weekly sharing sweep" in o5 and "Never tick it as closed" in o5,
          "said", o5[o5.find("**When the page"):][:300])
    check("P11 the 8 G close's fence sentence names no plan", "Your plan has no default link-sharing setting" not in go
          and "the free-plan sentence" not in go, "plan-neutral", "still blames the plan")
    lark_md = text("skills/breakthrough-wiki-sync/references/lark.md")
    check("P11 wiki-sync's Lark notes say the same", "where the Admin Console has that setting" in lark_md
          and "weekly sharing sweep" in lark_md, "said", "not said")
    join = text("references/join-a-company.md")
    j1 = join[join.find("### Step J1"):join.find("### Step J2")]
    sentence = [s for s in re.split(r"(?<=[.!?])\s+", j1) if "Frontline" in s]
    check("P13 the Lead's J1 names the Frontline seat's monthly document cap in one sentence, with 131001 and the licence",
          len(sentence) == 1 and "131001" in sentence[0] and "monthly" in sentence[0] and "licence" in sentence[0],
          "one sentence", str(sentence))


# [P13, P14] wiki-sync's provider errors

def wiki_errors(tmp):
    sys.path.insert(0, str(WIKI_DIR))
    from wikisync import cli as wcli  # noqa: E402
    from wikisync.providers import ProviderError  # noqa: E402
    from wikisync.providers import lark as wlark  # noqa: E402
    reply = PRO / "s9-j1-create-by-hand.json"
    fake_bin = Path(tmp) / "fake-lark-131001.sh"
    fake_bin.write_text("#!/bin/sh\ncat '%s'\nexit 1\n" % reply)
    fake_bin.chmod(0o755)
    manifest = types.SimpleNamespace(lark_bin=str(fake_bin), lark_profile="zz-hod")
    prov = wlark.LarkProvider(manifest) if hasattr(wlark, "LarkProvider") else None
    if prov is None:
        cls = next(v for v in vars(wlark).values() if isinstance(v, type) and getattr(v, "name", "") == "lark")
        prov = cls(manifest)
    try:
        prov._run(["wiki", "+node-create", "--title", "SQL Account"])
        exc = None
    except ProviderError as e:
        exc = e
    check("P14 the recorded 131001 reply (out/s9-j1-create-by-hand.json) keeps Lark's code on the error",
          exc is not None and exc.code == "131001" and "(Lark code 131001)" in str(exc) and "rpc fail" in str(exc),
          "131001", str(exc))
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        wcli.provider_failed(exc, "push", "/vault")
    said = err.getvalue()
    check("P14 a push's provider error carries a Next: verify, then the same push again once later, and Lark's code",
          "provider error: " in said and "Next: what was made before it stopped is kept in the manifest" in said
          and "wikisync.py verify \"/vault\"" in said and "Lark's code: 131001." in said, "Next", said)
    check("P13 a push stopped on 131001 names the Frontline seat's monthly document cap and the seat's licence",
          "monthly document cap is one likely cause of 131001" in said and "checks that seat's licence" in said,
          "named", said)
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        wcli.provider_failed(ProviderError("lark-cli wiki +node-get failed (api): rpc fail (Lark code 131001)",
                                           code="131001"), "verify", "/vault")
    check("P13 the cap is named on a push only, never guessed on another verb",
          "Next:" in err.getvalue() and "Frontline" not in err.getvalue(), "push only", err.getvalue())
    src = (WIKI_DIR / "wikisync" / "cli.py").read_text(encoding="utf-8")
    check("P14 every provider error print in wikisync/cli.py goes through provider_failed (one print left, its own)",
          src.count('print("provider error: ') == 1 and src.count("provider_failed(exc, ") >= 7, "all",
          "%d prints, %d calls" % (src.count('print("provider error: '), src.count("provider_failed(exc, ")))


# [P24]

def p24(tmp):
    exp = PRO / "g-export-1.json"
    proc = subprocess.run([sys.executable, str(REG_DIR / "registry.py"), "scopes", "--for", "gate", "--check", str(exp)],
                          capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    check("P24 scopes --check on the run's own first Export: no 'Then Before Export', the search box step reads whole",
          proc.returncode == 1 and "Then Before" not in out and "Before Export, clear the scope search box" in out,
          "clean", out[-500:])
    fx = Fx(os.path.join(tmp, "p24"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("people-add", "--state", fx.state, "--person", "me", "--name", "Tan", "--role", "Chief")
    check("P24 people-add on a Chief row prints no Lead hint", code == 0 and "A Lead also needs" not in out,
          "none", out[-300:])
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_hod01", "--name", "Hana", "--role", "Lead")
    check("P24 a Lead row still gets it", code == 0 and "A Lead also needs a Brain Registry row" in out, "kept", out[-300:])
    fx.reg("plan", "--state", fx.state, "--set", "pro")
    hub = fx.st()["data_hub_base"]["token"]
    s = fx.lark()
    orders = table_ids(fx)["Orders"]
    for i in range(3):
        s["bases"][hub]["tables"][orders]["records"]["recO%d" % i] = {"Customer": "c%d" % i}
    fx.put(s)
    code, out = fx.reg("tables", "--state", fx.state)
    check("P24 `tables` without --plan reads Registry Info's plan cell: pro, 20000 rows",
          code == 0 and "plan pro, 20000 rows per table" in out, "pro", out[-300:])
    check("P24 and counts each table's rows as the Data Hub holds them now, not the stale Row count",
          re.search(r"Orders\s+Source\s+rows 3", out) is not None, "rows 3", out[-300:])
    code, out = fx.reg("login-check", FAKE_NO_USER_LOGIN="1", FAKE_LOGIN_SCOPES="")
    check("P24 login-check with no user logged in at all says so, beside the MISSING line and its Next",
          code == 1 and "No user is logged in on profile" in out and "MISSING:" in out and "Next (the login)" in out,
          "said", out[-500:])
    code, out = fx.reg("login-check", FAKE_LOGIN_SCOPES="")
    check("P24 a login that is there but lacks its scopes does not say nobody is logged in",
          code == 1 and "No user is logged in" not in out, "not said", out[-300:])
    roster = (MSB / "scripts" / "machinery-roster" / "roster.py").read_text(encoding="utf-8")
    check("P24 the roster no longer says 'any more' of a machine no SOP names, and prints 80% once",
          "no SOP uses it any more" not in roster and "80%%" not in roster and "no SOP names it" in roster,
          "fixed", "still there")


# [P27] the chat search that misses a group made seconds earlier

def p27():
    go = text("references/go-organization.md")
    o6 = go[go.find("### Step O6"):go.find("### Step O7")]
    item = next((line for line in o6.splitlines() if "im +chat-search" in line), "")
    check("P27 O6 item 3: when the search finds no such group, wait 20 seconds and search once more by the full name, "
          "and nothing more (no loop, no third search)",
          "wait 20 seconds and run the same search once more, by the group's full name, and nothing more" in item
          and "can miss a group made seconds earlier" in item and "third" not in item and "until" not in item
          and "again and again" not in item, "said", item[:400])
    others = [f for f in ("scripts/registry/org.py", "scripts/registry/registry.py") if "+chat-search" in text(f)]
    check("P27 no script runs the chat search (the retry lives in the step the session runs)", not others,
          "none", ", ".join(others))


# [P26]

def p26():
    gate = text("references/add-a-gate-bot.md")
    check("P26 route 19 names the Gate app's two subscriptions as the only ones and has the defaults deleted",
          "`im.message.receive_v1`" in gate and "`card.action.trigger`" in gate
          and "exactly two subscriptions, no others" in gate and "deletes every one but those two" in gate,
          "said", "not said")


# [house style] the prose this round wrote

def style():
    files = ["references/go-organization.md", "references/join-a-company.md", "references/add-a-gate-bot.md",
             "skills/breakthrough-wiki-sync/references/lark.md"]
    bad = []
    for rel in files:
        for n, line in enumerate(text(rel).splitlines(), 1):
            if "—" in line or " -- " in line or re.search(r"\w - \w", line):
                bad.append("%s:%d" % (rel, n))
            if len(line) > 2000:
                bad.append("%s:%d long" % (rel, n))
    check("style no em dash, double dash or spaced hyphen, no line over 2000 characters, in the files this round touched",
          not bad, "clean", ", ".join(bad[:8]))


def group(fn, *args):
    """Run one group of checks; a group that crashes (code an older tree lacks) is one FAIL, and the rest run."""
    try:
        fn(*args)
    except Exception as exc:  # noqa: BLE001  (a crash is a finding, never a stop)
        check("%s ran to its end" % fn.__name__, False, "", "%s: %s" % (type(exc).__name__, str(exc)[:300]))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        group(p2_recorded)
        group(r18, tmp)
        group(r17, tmp)
        group(p5, tmp)
        group(p9, tmp)
        group(p12, tmp)
        group(r19_files)
        group(wiki_errors, tmp)
        group(p24, tmp)
        group(p26)
        group(p27)
        group(style)
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, str(detail)[:160]))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    print("\n%d checks, %d passed, %d failed" % (len(passes) + len(failures), len(passes), len(failures)))
    print("Green means each finding of the msb half holds against fakes built from the Pro run's live replies; the "
          "next live run is the only proof against Lark itself.")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
