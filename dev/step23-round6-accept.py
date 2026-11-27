#!/usr/bin/env python3
"""
step23-round6-accept.py - the msb half of step 23 round 6: one check per finding the Pro top-up run
(2026-11-22, after round 5) left on my-second-brain, against fakes built from the replies that run recorded
($MSB_ACCEPT_RECORDINGS/pro-run-2/out). No network.

WHAT IT CHECKS
    R21  (T1) staff-roles remembers, in the Chief's state, whom the last --apply told the owner to put in each
         role; the put-back sequence of the run (a backup approver set, then set back) gives the line "Take <name>
         out of the role 'Approver' ..." on the next dry run and apply; the record is replaced only after an
         apply; nothing says a role "holds nobody", only "should hold nobody"; every run asks for the check by
         eye of every role's member list, Approver above all, and a state with no record says so; the role
         bodies the derivation writes do not change.
    R22  (T2) the sweep's NOT closed line names a page's owner from the Staff Roster row whose Person holds that
         open_id, the contact read answering with no name (out/s7-contact-read-owner.json); with no row and no
         name, the open_id once, plus "(not on the Staff Roster)".
    R23  (T7) login-check on a bot's profile (bot identity ready, no user, an app that cannot read its own
         scopes) says so in one line and prints no Next to log a user in; a Chief or a joiner with no user
         still gets the login.

    $ python3 dev/step23-round6-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
# The recorded replies of the live runs live outside the repo: set MSB_ACCEPT_RECORDINGS to their folder.
RECORDINGS = Path(os.environ.get("MSB_ACCEPT_RECORDINGS") or REPO / "dev" / "MSB_ACCEPT_RECORDINGS-not-set").expanduser()
RUN = RECORDINGS / "pro-run-2" / "out"
BASE_COMMIT = "e9cd7b3"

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


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept_r6")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup


def recorded_cells(name):
    """The Approver and Backup approver cells of the Payments row, as the run recorded it (+record-get, .md)."""
    cells = {}
    for line in (RUN / name).read_text(encoding="utf-8").splitlines():
        m = re.match(r"- `(Approver|Backup approver)`: (\[.*\])$", line.strip())
        if m:
            cells[m.group(1)] = json.loads(m.group(2))
    return cells


def table_ids(fx):
    st = fx.st()
    return {v["name"]: k for k, v in fx.lark()["bases"][st["data_hub_base"]["token"]]["tables"].items()}


def set_approvers(fx, cells):
    """Every gated Table Registry row gets the recorded cells, so one role named Approver, as in the top-up run."""
    s = fx.lark()
    st = fx.st()
    rows = s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"]
    for row in rows.values():
        if row.get("Approval"):
            row["Approver"] = cells["Approver"]
            row["Backup approver"] = cells["Backup approver"]
    fx.put(s)


def dry(fx, **env):
    out_file = os.path.join(fx.tmp, "roles-%d.json" % int(time.time() * 1000000))
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file, **env)
    return code, out, (json.loads(Path(out_file).read_text()) if code == 0 else {})


# [R21] T1: the money lock has no side door left by a former approver

def r21(tmp):
    if not RUN.exists():
        check("R21 the top-up run's recorded replies are on this computer", False, "", str(RUN))
        return
    seat = recorded_cells("s3-payments-row-backup-seat.md")
    back = recorded_cells("s3-payments-row-putback.md")
    founder = seat["Approver"][0]["id"]
    her = seat["Backup approver"][0]
    seat_name = her["name"]  # the seat's own Lark name, as the run recorded it
    check("R21 the fixture is the run's own rows: the backup approver set to the seat, then put back to the Chief",
          bool(seat_name) and back["Backup approver"][0]["id"] == founder,
          "recorded", json.dumps([seat, back])[:300])
    fx = Fx(os.path.join(tmp, "r21"))
    os.makedirs(fx.tmp)
    setup(fx)
    me = dict(FAKE_ME=founder)  # the Chief, as in the top-up run: the Base owner needs no role

    set_approvers(fx, back)
    code, out, before = dry(fx, **me)
    check("R21 an old state with no record: the dry run asks for the check by eye of the Approver role and says "
          "the state keeps no record of whom an earlier apply told him to put in it",
          code == 0 and "Check by eye, above all here" in out and "open the role 'Approver' in Lark" in out
          and "This state keeps no record" in out and "Take " not in out, "said", out[-900:])
    check("R21 no line says a role 'holds nobody': with only the owner named it 'should hold nobody'",
          "holds nobody" not in out and "The role 'Approver' should hold nobody: you, the Base owner" in out,
          "should", out[-600:])
    check("R21 every role gets its check by eye, Approver first: Manager and Staff against the Staff Roster's Role",
          out.find("role 'Approver' in Lark") < out.find("role 'Manager''s member list")
          < out.find("role 'Staff''s member list") and "Staff Roster Role is not Lead or Manager" in out
          and "Staff Roster Role is not Staff" in out, "all three", out[-900:])

    set_approvers(fx, seat)  # register-table --backup-approver <the seat> (out/s3-register-table-backup-seat.txt)
    code, out, _ = dry(fx, **me)
    check("R21 the backup approver set: the dry run names her for the Approver role (out/s3-staff-roles-dry2.txt)",
          code == 0 and "Put '%s' in the role 'Approver'; you, the Base owner, need no role." % seat_name in out,
          "named", out[-500:])
    check("R21 a dry run leaves the record alone (only an apply replaces it)", "staff_roles_told" not in fx.st(),
          "none yet", json.dumps(fx.st().get("staff_roles_told")))
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply", **me)
    told = fx.st().get("staff_roles_told")
    check("R21 the apply keeps, in the Chief's state, whom it told them to put in each role",
          code == 0 and told == {"Approver": [{"open_id": her["id"], "name": seat_name}]},
          "kept", "exit %s %s: %s" % (code, json.dumps(told), out[-400:]))
    check("R21 the first apply on a state with no record still says it has none (the record is written after)",
          "take out anyone but '%s'" % seat_name in out and "This state keeps no record" in out,
          "said", out[-700:])

    set_approvers(fx, back)  # the put back (out/s3-register-table-putback.txt)
    take = ("Take %s out of the role 'Approver' in Lark (Data Hub, Advanced permissions): the "
            "Table Registry no longer names them.") % seat_name
    code, out, after = dry(fx, **me)
    check("R21 the put back: the next dry run tells him to take her out (out/s3-staff-roles-dry3.txt said 'holds "
          "nobody' while Lark still listed her)",
          code == 0 and take in out and "holds nobody" not in out and "should hold nobody" in out, "take out",
          out[-900:])
    check("R21 with a record the check by eye still runs, without the no-record note",
          "open the role 'Approver' in Lark" in out and "take out anyone in it" in out
          and "This state keeps no record" not in out, "said", out[-700:])
    check("R21 the record is still hers after that dry run", fx.st().get("staff_roles_told") == told, "kept",
          json.dumps(fx.st().get("staff_roles_told")))
    code, out = fx.org("staff-roles", "--state", fx.state, "--apply", **me)
    # Round 7 (J5): the put-back apply keeps her, marked take_out, until the next apply after it.
    check("R21 and so does the apply (out/s3-staff-roles-apply-putback.txt), then the record is replaced",
          code == 0 and take in out and "holds nobody" not in out
          and fx.st().get("staff_roles_told") == {"Approver": [{"open_id": her["id"], "name": seat_name,
                                                                "take_out": True}]}, "take out, replaced",
          "exit %s %s: %s" % (code, json.dumps(fx.st().get("staff_roles_told")), out[-700:]))
    fx.org("staff-roles", "--state", fx.state, "--apply", **me)  # round 7 (J5): the last apply to name her
    code, out, _ = dry(fx, **me)
    check("R21 the run after names her no more, and still asks for the check by eye",
          code == 0 and "Take " not in out and "open the role 'Approver' in Lark" in out, "eye only", out[-600:])

    check("R21 nothing else in the derivation changes: the role bodies are the same with a record and without",
          before == after and before.get("Approver") and before.get("Manager") and before.get("Staff"),
          "same", "differ")
    st = fx.st()
    st["staff_roles_told"] = {"Approver (Payments)": [{"open_id": her["id"], "name": seat_name}]}
    Path(fx.state).write_text(json.dumps(st))
    code, out, _ = dry(fx, **me)
    check("R21 a split role the derivation no longer makes: its people in the record get the same take-out line",
          "Take %s out of the role 'Approver (Payments)'" % seat_name in out, "named", out[-600:])
    try:
        git_dir = REPO
        old = subprocess.run(["git", "-C", str(git_dir), "show", "%s:my-second-brain/scripts/registry/org.py" % BASE_COMMIT],
                             capture_output=True, text=True).stdout
    except OSError:
        old = ""
    now = (REG_DIR / "org.py").read_text(encoding="utf-8")

    def body(src, name):
        """The function's code, its words masked: comments, docstrings and string text may be reworded
        (the pre-release scrub did), the logic may not."""
        try:
            tree = ast.parse(src)
        except SyntaxError:
            return None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == name:
                for n in ast.walk(node):
                    if isinstance(n, ast.Constant) and isinstance(n.value, str):
                        n.value = ""
                return ast.dump(node)
        return None

    check("R21 derive_roles and the rules it writes are unchanged from %s (code, not words)" % BASE_COMMIT,
          old and all(body(old, f) == body(now, f) for f in ("derive_roles", "_approver_role", "_approver_ids",
                                                             "_rows_rule")),
          "same source", "changed (or %s not readable)" % BASE_COMMIT)
    check("R21 org.py nowhere says a role holds nobody", "holds nobody" not in now, "gone", "still there")
    go = text("references/go-organization.md")
    o9 = go[go.find("### Step O9"):go.find("### Step O10")]
    check("R21 O9 item 5: take out first whom a take-out line names, then the check by eye of every role, Approver "
          "above all; a role that should hold nobody may still hold someone",
          "Take <name> out of the role '<role>'" in o9 and "Approver above all" in o9
          and "never read it as holding nobody" in o9, "said", o9[-900:])
    schema = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))
    check("R21 the schema's staff_roles names the record (staff_roles_told) and the check by eye",
          "staff_roles_told" in schema["staff_roles"]["about"] and "by eye" in schema["staff_roles"]["about"],
          "named", schema["staff_roles"]["about"][-400:])


# [R22] T2: the sweep names the page's owner by name

OWNER = "ou_zzseat00000000000000000000000001"  # the seat, as the Chief's login sees her (a fake id)
TREE = {
    "WROOTF": {"space_id": "sp1", "title": "Lim · ZZ Co", "parent": ""},
    "WFOLD1": {"space_id": "sp1", "title": "03_SOP", "parent": "WROOTF"},
    "WHERS1": {"space_id": "sp1", "title": "Orders 2026", "parent": "WFOLD1", "owner": OWNER},
}


def r22(tmp):
    rec = json.loads((RUN / "s7-contact-read-owner.json").read_text(encoding="utf-8")) if RUN.exists() else {}
    user = ((rec.get("data") or {}).get("user")) or {}
    check("R22 the recorded contact read answers ok with no name (out/s7-contact-read-owner.json)",
          rec.get("ok") is True and str(user.get("open_id", "")).startswith("ou_") and "name" not in user, "no name", json.dumps(rec)[:300])

    def sweep_fx(name, owner):
        fx = Fx(os.path.join(tmp, name))
        os.makedirs(fx.tmp)
        setup(fx)
        code, out = fx.org("add-operations", "--state", fx.state)
        assert code == 0, out
        s = fx.lark()
        st = fx.st()
        tree = json.loads(json.dumps(TREE))
        tree["WHERS1"]["owner"] = owner
        s["wiki_tree"] = tree
        s["wiki_nodes"] = {t: {"link_share_entity": "closed"} for t in tree}
        s["wiki_nodes"]["WHERS1"] = {"link_share_entity": "tenant_readable"}
        s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["brain"]]["records"]["recB1"] = {
            "Brain": "Lim", "Subtree root": "https://fake/wiki/WROOTF"}
        fx.put(s)
        return fx

    fx = sweep_fx("r22a", OWNER)
    code, out = fx.org("people-add", "--state", fx.state, "--person", OWNER, "--name", "Siew Ling", "--role", "Staff")
    assert code == 0, out
    fake = subprocess.run([sys.executable, str(ORG_ACCEPT.FAKE), "api", "GET", "/open-apis/contact/v3/users/" + OWNER,
                           "--params", json.dumps({"user_id_type": "open_id"})], capture_output=True, text=True,
                          env=dict(fx.env, FAKE_CONTACT_NO_NAME="1"))
    got = (json.loads(fake.stdout or "{}").get("data") or {}).get("user") or {}
    check("R22 the fake's contact read under $FAKE_CONTACT_NO_NAME has the recorded keys and no name",
          sorted(got) == sorted(user) and "name" not in got, "same keys", json.dumps(got))
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close", FAKE_CONTACT_NO_NAME="1")
    check("R22 the NOT closed line names the owner from the Staff Roster row whose Person holds the open_id",
          code == 1 and "its Lark owner is Siew Ling (%s)" % OWNER in out  # round 7 (J4) wording
          and out.count(OWNER) == 1 + out.count("Request to %s" % OWNER), "named", out[-700:])
    check("R22 and so does the Request line", "Raised a Request to Siew Ling to close it" in out, "named", out[-400:])

    fx = sweep_fx("r22b", "ou_nobody01")
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close", FAKE_CONTACT_NO_NAME="1")
    line = next((x for x in out.splitlines() if "NOT closed" in x), "")
    check("R22 no roster row and no name from the contact read: the open_id once, and '(not on the Staff Roster)'",
          "its Lark owner is ou_nobody01 (not on the Staff Roster)" in line  # round 7 (J4) wording
          and line.count("ou_nobody01") == 1, "said", line[-400:])

    fx = sweep_fx("r22c", "ou_other01")
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close")
    check("R22 no roster row, and a contact read that names the person: that name, as before",
          "its Lark owner is Person other01 (ou_other01)" in out, "contact name", out[-500:])  # round 7 (J4)


# [R23] T7: a bot's profile is not a missing login

def r23(tmp):
    rec = next(iter(sorted(RUN.glob("s1-auth-status-*-gate.txt"))), RUN / "s1-auth-status-gate.txt")  # the Gate bot's profile
    if rec.exists():
        stub = Path(tmp) / "stub-lark.py"
        stub.write_text("import sys\nsys.stdout.write(open(%r).read())\n" % str(rec))
        bin_ = Path(tmp) / "stub-lark"
        bin_.write_text("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, stub))
        bin_.chmod(0o755)
        reg = load(REG_DIR / "registry.py", "registry_r6")
        lark = reg.Lark("zz-gate", str(bin_))
        got = lark.identities() if hasattr(lark, "identities") else None
        check("R23 the run's own auth status of the Gate bot's profile reads user missing, bot ready",
              got == ("missing", "ready") and lark.user_login() == "missing", "read", str(got))
    else:
        check("R23 the top-up run's recorded auth status is on this computer", False, "", str(rec))
    fx = Fx(os.path.join(tmp, "r23"))
    os.makedirs(fx.tmp)
    bot = dict(FAKE_NO_USER_LOGIN="1", FAKE_LOGIN_SCOPES="", FAKE_APP_SCOPES_REFUSED="99991672")
    code, out = fx.reg("--profile", "zz-gate", "login-check", **bot)
    lines = [x for x in out.splitlines() if x.strip()]
    check("R23 login-check on a bot's profile says so in one line, exit 0",
          code == 0 and len(lines) == 1
          and "this profile is a bot's: it holds no user login, and none is needed" in lines[0], "one line",
          "exit %s: %s" % (code, out[-600:]))
    check("R23 and prints no Next to log a user in, no MISSING", "auth login" not in out and "Next" not in out
          and "MISSING" not in out, "none", out[-400:])
    code, out = fx.reg("--profile", "zz-founder", "login-check", FAKE_NO_USER_LOGIN="1", FAKE_LOGIN_SCOPES="")
    check("R23 a Chief with no user yet, whose own app reads its scopes, still gets the login (round 5's line)",
          code == 1 and "No user is logged in on profile zz-founder at all" in out and "auth login" in out
          and "a bot's" not in out, "login", out[-500:])
    code, out = fx.reg("--profile", "hcos-j2", "login-check", "--for", "lead", **bot)
    check("R23 a joiner with no user yet (a joiner's app cannot read its scopes either) still gets the login",
          code == 1 and "auth login" in out and "a bot's" not in out, "login", out[-500:])
    code, out = fx.reg("--profile", "zz-founder", "login-check", FAKE_LOGIN_SCOPES="",
                       FAKE_APP_SCOPES_REFUSED="99991672")
    check("R23 a user logged in who lacks the scopes is not called a bot's",
          code == 1 and "MISSING" in out and "a bot's" not in out, "missing", out[-400:])


# [house style] the prose this round wrote

def style():
    bad = []
    for rel in ("references/go-organization.md",):
        for n, line in enumerate(text(rel).splitlines(), 1):
            if "—" in line or " -- " in line or re.search(r"\w - \w", line):
                bad.append("%s:%d" % (rel, n))
            if len(line) > 2000:
                bad.append("%s:%d long" % (rel, n))
    new = []
    for rel in ("scripts/registry/org.py", "scripts/registry/registry.py"):
        src = text(rel)
        for key in ("Take %s out of the role", "should hold nobody", "Check by eye", "this profile is a bot's",
                    "not on the Staff Roster", "This state keeps no record"):
            i = src.find(key)
            if i >= 0:
                new.append(src[max(0, i - 200):i + 700])
    for chunk in new:
        if "—" in chunk or " -- " in chunk:
            bad.append("a new string")
    about = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))["staff_roles"]["about"]
    if "—" in about or " -- " in about or re.search(r"\w - \w", about):
        bad.append("staff_roles.about")
    check("style no em dash, double dash or spaced hyphen, no line over 2000 characters, in what this round wrote",
          not bad, "clean", ", ".join(bad[:8]))


def group(fn, *args):
    """Run one group of checks; a group that crashes (code an older tree lacks) is one FAIL, and the rest run."""
    try:
        fn(*args)
    except Exception as exc:  # noqa: BLE001  (a crash is a finding, never a stop)
        check("%s ran to its end" % fn.__name__, False, "", "%s: %s" % (type(exc).__name__, str(exc)[:300]))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        group(r21, tmp)
        group(r22, tmp)
        group(r23, tmp)
        group(style)
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, str(detail)[:160]))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    print("\n%d checks, %d passed, %d failed" % (len(passes) + len(failures), len(passes), len(failures)))
    print("Green means each finding of the msb half holds against fakes built from the top-up run's live replies; "
          "the next live run is the only proof against Lark itself.")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
