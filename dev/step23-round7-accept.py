#!/usr/bin/env python3
"""
step23-round7-accept.py - the msb half of HCOS round 7: the company computer's two shares Fable found with no
verb (R28), and four nits the last Pro run left on my-second-brain (J4, J5, J6, J8), against the
fakes (no network, no Lark).

WHAT IT CHECKS
    R28  org.py share-to-app takes --kind Heartbeat (edit on the Operations Base, nothing else) and --kind Backup
         (view on the registry Base, and on the Data Hub full_access since round 8 R33, nothing else): each
         shares exactly its list, refuses an app
         that already holds a Base on its never list (or more than view where it gets view), reads every share
         back, and unshare-app takes them off again. The Backup needs no Operations Base. The schema names both.
    J4   the sweep's NOT closed line states only what was seen: "your login's close did not hold; its Lark owner
         is <name>", never that only the owner can change it.
    J5   the put-back apply keeps her in staff_roles_told (take_out), so the dry runs after it and the next apply
         still say "Take <name> out"; that next apply says it is the last and drops her; the run after says
         nothing more of her.
    J6   staff-roles names a person by the Staff Roster's Name where the roster holds them, the Table Registry
         cell's name only as the fallback.
    J8   after a full hand-over (every node held), the Lead's verify says it did not read their link sharing and
         names the Chief's weekly sweep as the check; it prints no "link sharing open 0". With some nodes
         read, the open count says how many it read.

    $ python3 dev/step23-round7-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import time
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
WIKI_DIR = MSB / "scripts" / "wiki-sync"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept_r7")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup


def members(fx, key, app):
    st = fx.st()
    if key not in st:
        return None
    return (fx.lark()["bases"][st[key]["token"]].get("members") or {}).get(app)


def grant(fx, key, app, perm):
    """Share a Base to an app behind the script's back, as a hand in Lark would."""
    fx.fake("drive", "+member-add", "--token", fx.st()[key]["token"], "--type", "bitable", "--member-type", "appid",
            "--member-id", app, "--perm", perm, "--yes")


KEYS = ("registry_base", "operations_base", "data_hub_base", "intake_base")


def holds(fx, app):
    return {k: members(fx, k, app) for k in KEYS}


# [R28] the heartbeat's and the backup's shares have a verb

def r28(tmp):
    fx = Fx(os.path.join(tmp, "r28"))
    os.makedirs(fx.tmp)
    setup(fx)

    # The Backup first, before any Operations Base: it needs none.
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback00", "--kind", "Backup")
    # Round 8 R33 (Plan Q17): the Backup's Data Hub share is full_access, so it can download under U31's lock.
    check("R28 the Backup needs no Operations Base: registry view and Data Hub full_access (round 8 R33) on a "
          "company with none yet",
          code == 0 and members(fx, "registry_base", "cli_zzback00") == "view"
          and members(fx, "data_hub_base", "cli_zzback00") == "full_access" and "no Operations Base" not in out,
          "shared", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbeat00", "--kind", "Heartbeat")
    check("R28 the Heartbeat with no Operations Base yet: refused, Next names add-operations, nothing shared",
          code == 2 and "no Operations Base" in out and "add-operations" in out
          and all(v is None for v in holds(fx, "cli_zzbeat00").values()), "refused", "exit %s: %s" % (code, out[-400:]))

    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    code, out = fx.reg("add-intake", "--state", fx.state)
    check("R28 fixture: the company also has an Intake Base, so the never lists can be tried on it",
          code == 0 and "intake_base" in fx.st(), "made", "exit %s: %s" % (code, out[-300:]))

    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbeat01", "--kind", "Heartbeat")
    check("R28 a Heartbeat's app gets exactly its list: Operations edit, never the registry, the Data Hub or Intake",
          code == 0 and holds(fx, "cli_zzbeat01") == {"registry_base": None, "operations_base": "edit",
                                                       "data_hub_base": None, "intake_base": None},
          "edit on Operations only", "exit %s %s: %s" % (code, holds(fx, "cli_zzbeat01"), out[-400:]))
    check("R28 the Heartbeat's last line reads its one share back", "The Heartbeat app cli_zzbeat01: ZZ Co Operations edit; "
          "never full access." in out, "said", out[-300:])
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback01", "--kind", "Backup")
    # Pre-release (Requests backed up): the Backup also reads Operations, view, so it can export Requests and
    # Sharing Sweeps; never Intake.
    check("R28 the Backup's app gets exactly its list: registry view, Operations view (pre-release) and Data Hub "
          "full_access (round 8 R33), never Intake",
          code == 0 and holds(fx, "cli_zzback01") == {"registry_base": "view", "operations_base": "view",
                                                       "data_hub_base": "full_access", "intake_base": None},
          "view, full_access", "exit %s %s: %s" % (code, holds(fx, "cli_zzback01"), out[-400:]))
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback01", "--kind", "Backup")
    check("R28 run again, the Backup's shares are already there and read back the same",
          code == 0 and out.count("the app already has view") == 2 and out.count("the app already has full_access") == 1
          and holds(fx, "cli_zzback01")["data_hub_base"] == "full_access", "same", "exit %s: %s" % (code, out[-400:]))

    for n, (kind, key, perm) in enumerate((("Heartbeat", "registry_base", "view"), ("Heartbeat", "data_hub_base", "view"),
                                           ("Heartbeat", "intake_base", "edit"), ("Backup", "operations_base", "edit"),
                                           ("Backup", "intake_base", "view"))):
        app = "cli_zznever%d" % n
        grant(fx, key, app, perm)
        before = holds(fx, app)
        code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", app, "--kind", kind)
        check("R28 a %s app that already holds %s (%s) is refused, nothing shared" % (kind, key, perm),
              code == 2 and "REFUSED, nothing was shared" in out and holds(fx, app) == before
              and "A %s's app" % kind in out, "refused", "exit %s %s: %s" % (code, holds(fx, app), out[-400:]))
    # Round 8 R33: on the registry, edit is more than view and refused; on the Data Hub the plan is now
    # full_access, so edit there is less and is raised (Lark's +member-add raises a share).
    app = "cli_zzmoreregistry"
    grant(fx, "registry_base", app, "edit")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", app, "--kind", "Backup")
    check("R28 a Backup app with edit on registry_base is refused: it gets view, never more",
          code == 2 and "more than view" in out, "refused", "exit %s: %s" % (code, out[-300:]))
    app = "cli_zzmoredata"
    grant(fx, "data_hub_base", app, "edit")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", app, "--kind", "Backup")
    check("R28 a Backup app with edit on data_hub_base is raised to full_access (round 8 R33: its plan there)",
          code == 0 and members(fx, "data_hub_base", app) == "full_access", "raised",
          "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "AbCdSecretValue123", "--kind", "Heartbeat")
    check("R28 an App Secret is never taken for a Heartbeat's App ID", code == 2 and "never the App Secret" in out,
          "refused", out[-200:])
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbeat09", "--kind", "Heartbeat",
                       FAKE_IGNORE_MEMBER_ADD="1")
    check("R28 a Heartbeat share Lark answers ok but never makes fails the read-back", code == 1 and "FAIL" in out
          and "should be edit" in out, "exit 1", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback09", "--kind", "Backup",
                       FAKE_IGNORE_MEMBER_ADD="1")
    check("R28 a Backup share Lark answers ok but never makes fails the read-back", code == 1 and "FAIL" in out
          and "should be view" in out and "should be full_access" in out, "exit 1", "exit %s: %s" % (code, out[-300:]))

    for app, kind in (("cli_zzbeat01", "Heartbeat"), ("cli_zzback01", "Backup")):
        code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", app, "--kind", kind)
        check("R28 unshare-app takes the %s's app off again and reads it back" % kind,
              code == 0 and "UNSHARED" in out and all(v is None for v in holds(fx, app).values()), "off",
              "exit %s %s: %s" % (code, holds(fx, app), out[-300:]))

    org = load(REG_DIR / "org.py", "org_r7")
    check("R28 SHARE and NEVER: the two lists, as ruled",
          org.SHARE.get("Heartbeat") == (("operations_base", "edit"),)
          and org.SHARE.get("Backup") == (("registry_base", "view"), ("operations_base", "view"), ("data_hub_base", "full_access"))
          and set(org.NEVER.get("Heartbeat") or ()) == {"registry_base", "data_hub_base", "intake_base"}
          and set(org.NEVER.get("Backup") or ()) == {"intake_base"},
          "as ruled", "%s / %s" % ({k: org.SHARE.get(k) for k in ("Heartbeat", "Backup")},
                                   {k: org.NEVER.get(k) for k in ("Heartbeat", "Backup")}))
    backup = (MSB / "scripts" / "backup" / "backup.py").read_text(encoding="utf-8")
    calls = sorted(set(re.findall(r'"(base|drive|wiki|im|contact)", "(\+[a-z-]+)"', backup)))
    check("R28 backup.py calls Lark only to list records and download attachments (what view gives), and never "
          "names the Intake Base (Operations it reads, pre-release: Requests and Sharing Sweeps)",
          calls == [("base", "+record-download-attachment"), ("base", "+record-list")]
          and "intake_base" not in backup, "reads only", str(calls))
    schema = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))
    writers = schema["bases"]["operations"]["writers"]
    check("R28 the schema names both kinds: the heartbeat writes Operations, the backup never does",
          "--kind Heartbeat" in writers and "--kind Backup" in writers, "named", writers[-400:])
    readme = (REG_DIR / "README.md").read_text(encoding="utf-8")
    check("R28 the README's share-to-app line takes the two kinds", "|Heartbeat|Backup" in readme
          and "`--kind Heartbeat`" in readme and "`--kind Backup`" in readme, "said", "not said")


# [J5, J6] staff-roles: the take-out stays one apply longer, and the Staff Roster's name

HER = "ou_seat01"
LARK_NAME = "ZZ Frontline Seat"
ROSTER_NAME = "Siew Ling"


def set_backup(fx, who):
    s = fx.lark()
    st = fx.st()
    for row in s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"].values():
        if row.get("Approval"):
            row["Approver"] = [{"id": "ou_founder01", "name": "Ada Chief"}]
            row["Backup approver"] = [who]
    fx.put(s)


def roles(fx, *extra, **env):
    out_file = os.path.join(fx.tmp, "roles-%d.json" % int(time.time() * 1000000))
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file, *extra, **env)
    return code, out


def j5_j6(tmp):
    me = dict(FAKE_ME="ou_founder01")
    take = ("Take %s out of the role 'Approver' in Lark (Data Hub, Advanced permissions): the Table Registry no "
            "longer names them." % ROSTER_NAME)
    last = "This apply is the second to say so and the last"

    # J6 first, with no roster row: the Table Registry cell's name, as before.
    fx = Fx(os.path.join(tmp, "j6a"))
    os.makedirs(fx.tmp)
    setup(fx)
    set_backup(fx, {"id": HER, "name": LARK_NAME})
    code, out = roles(fx, **me)
    check("J6 no Staff Roster row for her: the Table Registry cell's name is the fallback",
          code == 0 and "Put '%s' in the role 'Approver'" % LARK_NAME in out, "fallback", out[-500:])

    fx = Fx(os.path.join(tmp, "j5"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("people-add", "--state", fx.state, "--person", HER, "--name", ROSTER_NAME, "--role", "Staff")
    assert code == 0, out
    set_backup(fx, {"id": HER, "name": LARK_NAME})
    code, out = roles(fx, **me)
    check("J6 the Staff Roster holds her: staff-roles names her by its Name, as the sweep does, not by her Lark "
          "display name", code == 0 and "Put '%s' in the role 'Approver'" % ROSTER_NAME in out
          and LARK_NAME not in out and "take out anyone but '%s'" % ROSTER_NAME in out, "one name", out[-600:])
    code, out = roles(fx, "--apply", **me)
    told = fx.st().get("staff_roles_told")
    check("J6 the apply names her the same way, and so does the record",
          code == 0 and "Put '%s' in the role 'Approver'" % ROSTER_NAME in out
          and told == {"Approver": [{"open_id": HER, "name": ROSTER_NAME}]}, "same",
          "exit %s %s: %s" % (code, json.dumps(told), out[-400:]))

    # J5: the put back, then the runs after it.
    set_backup(fx, {"id": "ou_founder01", "name": "Ada Chief"})
    code, out = roles(fx, **me)
    check("J5 the put back: the dry run tells him to take her out", code == 0 and take in out and last not in out,
          "take out", out[-600:])
    code, out = roles(fx, "--apply", **me)
    told = fx.st().get("staff_roles_told")
    check("J5 the put-back apply says it, and keeps her in the record marked take_out (the Pro run's apply emptied it)",
          code == 0 and take in out and last not in out
          and told == {"Approver": [{"open_id": HER, "name": ROSTER_NAME, "take_out": True}]},
          "kept", "exit %s %s: %s" % (code, json.dumps(told), out[-600:]))
    code, out = roles(fx, **me)
    check("J5 a dry run after that still names her (she may still be in the role), and leaves the record alone",
          code == 0 and take in out and fx.st().get("staff_roles_told") == told, "still", out[-600:])
    code, out = roles(fx, "--apply", **me)
    check("J5 the next apply names her once more, says it is the last, and drops her from the record",
          code == 0 and take in out and last in out and fx.st().get("staff_roles_told") == {"Approver": []},
          "last, dropped", "exit %s %s: %s" % (code, json.dumps(fx.st().get("staff_roles_told")), out[-600:]))
    code, out = roles(fx, **me)
    check("J5 the run after names her no more, and the check by eye still runs",
          code == 0 and "Take " not in out and "open the role 'Approver' in Lark" in out, "eye only", out[-500:])

    # She is named again while a take-out is pending: the record holds her as put, with no take-out line.
    set_backup(fx, {"id": HER, "name": LARK_NAME})
    roles(fx, "--apply", **me)
    set_backup(fx, {"id": "ou_founder01", "name": "Ada Chief"})
    roles(fx, "--apply", **me)
    set_backup(fx, {"id": HER, "name": LARK_NAME})
    code, out = roles(fx, "--apply", **me)
    check("J5 named again before the second apply: put, not taken out, and the record holds her as put",
          code == 0 and "Take " not in out and "Put '%s'" % ROSTER_NAME in out
          and fx.st().get("staff_roles_told") == {"Approver": [{"open_id": HER, "name": ROSTER_NAME}]},
          "put", "exit %s %s: %s" % (code, json.dumps(fx.st().get("staff_roles_told")), out[-500:]))

    # A record from round 6 (no take_out key, her Lark name): read as put, and named by the roster.
    st = fx.st()
    st["staff_roles_told"] = {"Approver": [{"open_id": HER, "name": LARK_NAME}]}
    Path(fx.state).write_text(json.dumps(st))
    set_backup(fx, {"id": "ou_founder01", "name": "Ada Chief"})
    code, out = roles(fx, **me)
    check("J5 J6 a round 6 record: the take-out line names her by the Staff Roster", code == 0 and take in out,
          "roster name", out[-500:])

    go = (MSB / "references" / "go-organization.md").read_text(encoding="utf-8")
    o9 = go[go.find("### Step O9"):go.find("### Step O10")]
    check("J5 O9 item 5 says the take-out line runs through the next apply, which says it is the last",
          "through the apply after that one, which says it is the last" in o9 and "the Staff Roster's" in o9,
          "said", o9[-700:])
    about = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))["staff_roles"]["about"]
    check("J5 J6 the schema's staff_roles names take_out and the Staff Roster's Name",
          "take_out" in about and "Staff Roster's Name" in about, "named", about[-500:])


# [J4] the NOT closed line says only what was seen

OWNER = "ou_zzseat00000000000000000000000001"
TREE = {
    "WROOTF": {"space_id": "sp1", "title": "Lim · ZZ Co", "parent": ""},
    "WFOLD1": {"space_id": "sp1", "title": "03_SOP", "parent": "WROOTF"},
    "WHERS1": {"space_id": "sp1", "title": "Orders 2026", "parent": "WFOLD1", "owner": OWNER},
}


def j4(tmp):
    fx = Fx(os.path.join(tmp, "j4"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    s = fx.lark()
    st = fx.st()
    s["wiki_tree"] = json.loads(json.dumps(TREE))
    s["wiki_nodes"] = {t: {"link_share_entity": "closed"} for t in TREE}
    s["wiki_nodes"]["WHERS1"] = {"link_share_entity": "tenant_readable"}
    s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["brain"]]["records"]["recB1"] = {
        "Brain": "Lim", "Subtree root": "https://fake/wiki/WROOTF"}
    fx.put(s)
    code, out = fx.org("people-add", "--state", fx.state, "--person", OWNER, "--name", ROSTER_NAME, "--role", "Staff")
    assert code == 0, out
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close", FAKE_CONTACT_NO_NAME="1")
    line = next((x for x in out.splitlines() if "NOT closed" in x), "")
    check("J4 the NOT closed line: what Lark read back, then \"your login's close did not hold; its Lark owner is "
          "<name>\"", code == 1 and line.strip() == "NOT closed: reads back link sharing tenant_readable. Your "
          "login's close did not hold; its Lark owner is %s (%s)" % (ROSTER_NAME, OWNER), "said", line)
    check("J4 nothing printed claims that only the owner can change link sharing or close it",
          "only a page's owner" not in out and "only that owner" not in out and "only the owner" not in out,
          "no claim", out[-700:])
    check("J4 the Next line asks the owner, and still names the Request", "ask that owner to close it" in out
          and "Raised a Request to %s" % ROSTER_NAME in out, "said", out[-700:])
    src = (REG_DIR / "registry.py").read_text(encoding="utf-8")
    check("J4 registry.py nowhere says only a page's owner can change it", "only a page's owner" not in src
          and "only that owner can" not in src, "gone", "still there")


# [J8] the Lead's verify after a full hand-over

def j8():
    sys.path.insert(0, str(WIKI_DIR))
    sys.path.insert(0, str(WIKI_DIR / "tests"))
    import test_company as tc  # noqa: E402
    results = {}

    class Probe(tc.CompanyBase):
        def test_probe(self):
            code, out, err = self.push()
            self.assertEqual(code, 0, out + err)
            code, out, _ = self.run_cli(["verify", self.vault])
            results["all_held"] = (code, out)
            # Her own page again (owner back to her, opened): one node read, the rest held.
            pit = self.token_of("The pit")
            self.fake.nodes[pit]["owner"] = "ou_fake_self"
            self.fake.nodes[pit]["sharing"] = "tenant_readable"
            code, out, _ = self.run_cli(["verify", self.vault])
            results["mixed"] = (code, out)

    import unittest
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        res = unittest.TextTestRunner(stream=buf, verbosity=0).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Probe))
    if not res.wasSuccessful() or "all_held" not in results:
        check("J8 the wiki-sync fake ran the hand-over", False, "", buf.getvalue()[-600:])
        return
    code, out = results["all_held"]
    check("J8 every node held: verify prints no 'link sharing open 0' and says it read the sharing of none",
          code == 0 and "link sharing open" not in out and "link sharing not read on any node, held 12" in out,
          "not read", out[-500:])
    check("J8 and says plainly it did not check them, and that the Chief's weekly sweep is the check",
          "your login cannot read their link sharing, so this verify did not check it" in out
          and "The Chief's weekly sharing sweep" in out and "read by the Chief or the auditor" not in out,
          "said", out[-500:])
    code, out = results["mixed"]
    check("J8 some nodes read: the open count says how many it read",
          code == 2 and "link sharing open 1 of 1 read, held 11" in out, "of 1 read", out[-500:])
    skill = (MSB / "skills" / "breakthrough-wiki-sync" / "SKILL.md").read_text(encoding="utf-8")
    check("J8 the wiki-sync skill no longer says the auditor checks a held node's sharing",
          "and the auditor checks their sharing" not in skill and "weekly sharing sweep is the check" in skill,
          "said", "not said")


def house_style():
    files = [REPO / "dev" / "step23-round7-accept.py"]
    bad = [str(f.name) for f in files if chr(0x2014) in f.read_text(encoding="utf-8")]
    check("house style: no em dash in this suite", not bad, "none", ", ".join(bad))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for part in (lambda: r28(tmp), lambda: j5_j6(tmp), lambda: j4(tmp), j8, house_style):
            try:
                part()
            except Exception as exc:  # a part that crashes is a failure, never a skip
                check("a part ran to its end", False, "", "%s: %s" % (type(exc).__name__, exc))
    for name, detail in passes:
        print("PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("FAIL  %s  (%s)" % (name, detail))
    print("%d checks, %d passed, %d failed" % (len(passes) + len(failures), len(passes), len(failures)))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
