#!/usr/bin/env python3
"""
rename-accept.py - acceptance for the Chief and Lead rename: old Role values still read.

WHAT IT CHECKS (no network: the org suite's fake lark-cli, throwaway folders)
    N1  role_name: Founder reads as Chief, HOD as Lead; the new values and
        Manager and Staff pass through; a blank stays blank.
    N2  the schema writes only the new names: Brain Registry Role Chief, Lead;
        Staff Roster Role Chief, Lead, Manager, Staff; the option colours kept;
        staff_roles' roster_roles name Lead, never HOD.
    N3  a Staff Roster row that still holds Founder reads as the Chief: a
        second Chief is refused, the row is never removed, people-add on it
        writes Chief, and built-state carries Chief.
    N4  a Brain Registry row that still holds HOD reads as a Lead: issue-ticket
        takes it; a Lead written now reads back Lead.
    N5  check passes on Role columns Lark still offers as Founder and HOD.
    N6  the CLI takes only the new words: scopes --for chief and lead,
        login-line --for chief and lead, org.py share-to-lead and --role Chief;
        the old words are refused.

    $ python3 dev/rename-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import importlib.util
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
REGISTRY = REG_DIR / "registry.py"
ORG = REG_DIR / "org.py"
FAKE = REPO / "dev" / "fixtures" / "org" / "fake-lark-cli.py"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load_registry():
    sys.path.insert(0, str(REG_DIR))
    spec = importlib.util.spec_from_file_location("registry_rename_accept", REGISTRY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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

    def lark(self):
        return json.loads(Path(self.env["FAKE_LARK_STATE"]).read_text())

    def put(self, s):
        Path(self.env["FAKE_LARK_STATE"]).write_text(json.dumps(s))

    def st(self):
        return json.loads(Path(self.state).read_text())

    def table(self, s, key):
        st = self.st()
        return s["bases"][st["registry_base"]["token"]]["tables"][st["tables"][key]]

    def rows(self, key):
        return [dict(v, _id=k) for k, v in self.table(self.lark(), key)["records"].items()]


def n1(reg):
    got = {v: reg.role_name(v) for v in ("Founder", "HOD", "Chief", "Lead", "Manager", "Staff", "", None)}
    check("N1 role_name: Founder reads as Chief, HOD as Lead, every other value as it is",
          got == {"Founder": "Chief", "HOD": "Lead", "Chief": "Chief", "Lead": "Lead", "Manager": "Manager",
                  "Staff": "Staff", "": "", None: None}, "as said", str(got))


def n2(schema):
    def role(key):
        f = {x["name"]: x["lark"] for x in schema["registries"][key]["fields"]}["Role"]
        return [(o["name"], o["hue"]) for o in f["options"]]
    check("N2 Brain Registry Role offers Chief and Lead, colours kept",
          role("brain") == [("Chief", "Purple"), ("Lead", "Blue")], "Chief, Lead", str(role("brain")))
    check("N2 Staff Roster Role offers Chief, Lead, Manager, Staff, colours kept",
          role("staff") == [("Chief", "Purple"), ("Lead", "Blue"), ("Manager", "Green"), ("Staff", "Gray")],
          "four", str(role("staff")))
    rr = {k: v.get("roster_roles") for k, v in schema["staff_roles"]["roles"].items()}
    words = json.dumps(rr)
    check("N2 staff_roles' roster_roles name Lead, never HOD or Founder",
          rr.get("Manager") == ["Lead", "Manager"] and "HOD" not in words and "Founder" not in words, "Lead", words)


def setup(fx):
    code, out = fx.reg("create", "--company", "ZZ Co", "--state", fx.state)
    assert code == 0, out
    for kind in ("brain", "staff"):
        code, out = fx.reg("add-registry", kind, "--state", fx.state)
        assert code == 0, out
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out


def seed(fx, key, values):
    """A row as a Base made before the rename holds it: written straight into Lark, old Role value and all."""
    s = fx.lark()
    recs = fx.table(s, key)["records"]
    rid = "recold%d" % (len(recs) + 1)
    recs[rid] = values
    fx.put(s)
    return rid


def n3(fx):
    seed(fx, "staff", {"Name": "Tan", "Person": [{"id": "ou_fixture"}], "Union ID": "on_fixture",
                       "Role": ["Founder"], "Status": ["Active"], "Super Admin": True})
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_zzbob01", "--name", "Bob", "--role", "Chief")
    check("N3 a Founder row reads as the Chief: a second Chief is refused",
          code == 2 and "already the Chief" in out and "Tan" in out, "refused", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("people-remove", "--state", fx.state, "--name", "Tan")
    check("N3 the Founder row is the Chief's: never removed", code == 2 and "is the Chief" in out, "refused",
          "exit %s: %s" % (code, out[-300:]))
    bsp = os.path.join(fx.tmp, "built-state.json")
    code, out = fx.reg("built-state", "--state", fx.state, "--out", bsp)
    staff = json.loads(Path(bsp).read_text()).get("staff") if code == 0 else None
    check("N3 built-state carries a Founder row as Chief", staff == [{"name": "Tan", "role": "Chief", "super_admin": True}],
          "Chief", "exit %s: %s %s" % (code, staff, out[-200:]))
    code, out = fx.org("people-add", "--state", fx.state, "--person", "me", "--name", "Tan", "--role", "Chief")
    tan = [r for r in fx.rows("staff") if r.get("Name") == "Tan"]
    check("N3 people-add on the Founder row writes Chief, the one row kept, no role change told",
          code == 0 and len(tan) == 1 and tan[0].get("Role") == ["Chief"] and "updated" in out
          and "changes from" not in out, "Chief", "exit %s: %s %s" % (code, out[-300:], tan))
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_zzlead01", "--name", "Lee", "--role", "Lead")
    lee = [r for r in fx.rows("staff") if r.get("Name") == "Lee"]
    check("N3 a Lead written now is written Lead", code == 0 and lee and lee[0].get("Role") == ["Lead"], "Lead",
          "exit %s: %s %s" % (code, out[-300:], lee))


def n4(fx):
    seed(fx, "brain", {"Brain": "Hana", "Person": [{"id": "ou_zzhana01"}], "Role": ["HOD"], "Status": ["Active"],
                       "Subtree root": "https://fake.larksuite.com/wiki/ROOThana"})
    ticket = os.path.join(fx.tmp, "hana.ticket.json")
    code, out = fx.org("issue-ticket", "--state", fx.state, "--brain", "Hana", "--out", ticket)
    check("N4 a Brain Registry row holding HOD reads as a Lead: issue-ticket writes the ticket",
          code == 0 and os.path.exists(ticket) and "not an active Lead" not in out, "ticket written",
          "exit %s: %s" % (code, out[-300:]))
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Tan", "--person", "me", "--role", "Chief")
    tan = [r for r in fx.rows("brain") if r.get("Brain") == "Tan"]
    check("N4 brain-add writes Chief", code == 0 and tan and tan[0].get("Role") == ["Chief"], "Chief",
          "exit %s: %s %s" % (code, out[-300:], tan))
    seed(fx, "brain", {"Brain": "Old", "Person": [{"id": "ou_zzold01"}], "Role": ["Founder"], "Status": ["Active"]})
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Kim", "--person", "ou_zzkim01", "--role", "Chief")
    check("N4 a Brain Registry row holding Founder reads as the Chief's brain: a second is refused",
          code == 2 and "already has the Chief's brain" in out, "refused", "exit %s: %s" % (code, out[-300:]))
    s = fx.lark()
    recs = fx.table(s, "brain")["records"]
    for k in [k for k, v in recs.items() if v.get("Brain") == "Old"]:
        del recs[k]
    fx.put(s)


def n5(fx):
    s = fx.lark()
    for key, old in (("brain", ["Founder", "HOD"]), ("staff", ["Founder", "HOD", "Manager", "Staff"])):
        fields = fx.table(s, key)["fields"]
        role = [f for f in fields if f.get("name") == "Role"][0]
        opts = role.get("options") if "options" in role else (role.get("property") or {}).get("options")
        for o, name in zip(opts, old):
            o["name"] = name
    fx.put(s)
    code, out = fx.reg("check", "--state", fx.state)
    check("N5 check passes on Role columns that still offer Founder and HOD",
          "offers" not in out, "no option complaint", "exit %s: %s" % (code, out[-600:]))


def n6(fx):
    code, out = fx.reg("scopes", "--for", "chief")
    code2, out2 = fx.reg("scopes", "--for", "lead")
    check("N6 scopes --for chief and --for lead print the two lists",
          code == 0 and code2 == 0 and "wiki:wiki" in out and "wiki:wiki" in out2, "both", out[-200:] + out2[-200:])
    bad = [w for w in ("founder", "hod") if fx.reg("scopes", "--for", w)[0] != 2]
    check("N6 scopes --for founder and --for hod are refused", not bad, "refused", str(bad))
    code, out = fx.reg("login-line", "--for", "chief", "--profile", "zz-p")
    code2, out2 = fx.reg("login-line", "--for", "lead", "--profile", "zz-p")
    # The Chief's line is the company line plus the Remote Port's reads (one login for the Chief's path).
    lead_scopes = re.search(r'--scope "([^"]*)"', out2)
    check("N6 login-line --for chief and --for lead print the company line (the Chief's with the Remote Port's reads)",
          code == 0 and code2 == 0 and "--profile zz-p --recommend" in out and "--profile zz-p --recommend" in out2
          and lead_scopes and out.strip().startswith(out2.strip().split(lead_scopes.group(1))[0] + lead_scopes.group(1))
          and "im:message.p2p_msg:get_as_user" in out and "im:message.p2p_msg:get_as_user" not in out2,
          "company line, Chief's with the reads", out + out2)
    bad = [w for w in ("founder", "joiner") if fx.reg("login-line", "--for", w, "--profile", "zz-p")[0] != 2]
    check("N6 login-line --for founder and --for joiner are refused", not bad, "refused", str(bad))
    code, out = fx.org("share-to-lead", "--help")
    code2, out2 = fx.org("share-to-hod", "--help")
    check("N6 org.py share-to-lead is a verb, share-to-hod is not", code == 0 and code2 == 2, "as said",
          "%s %s" % (code, code2))
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_zzx01", "--name", "X", "--role", "Founder")
    check("N6 --role Founder is refused, naming the new roles", code == 2 and "Chief" in out and "Lead" in out,
          "refused", "exit %s: %s" % (code, out[-200:]))
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "X", "--person", "ou_zzx01", "--role", "HOD")
    check("N6 brain-add --role HOD is refused: Chief or Lead", code == 2 and "--role is Chief or Lead" in out,
          "refused", "exit %s: %s" % (code, out[-200:]))


def main():
    n1(load_registry())
    n2(json.loads(SCHEMA.read_text(encoding="utf-8")))
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        try:
            setup(fx)
            n3(fx)
            n4(fx)
            n5(fx)
            n6(fx)
        except AssertionError as exc:
            failures.append(("setup", str(exc)[-600:]))
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
