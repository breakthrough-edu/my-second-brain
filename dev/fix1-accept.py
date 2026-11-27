#!/usr/bin/env python3
"""
fix1-accept.py - acceptance for the fixes from the owner's first real Chief
setup walk (the code half).

WHAT THIS PINS
    G  the frontmatter guard: frontmatter with neither the type key nor the
       marker key is a machine's notepad and lands; inside an SOP Builder
       working folder (`*-sop-draft/`) the skill's own names land (draft.md,
       spill.md, resolve.md, _Draft-State.md); outside it the bare-noun rule
       and the section 8 gate still refuse. The checker reports none of them.
    Y  PyYAML ships in the payload (scripts/vendor/yaml): the section 8 reader,
       the guard and the checker read the law on a Python that has no PyYAML.
    P  a Lark column written with its own brackets, `Rate Card Table
       (便宜档 (RM))`, reads as table plus column in sopflow.py and
       align_records.py.
    R  the roster's permission table: one person written with and without a
       note in brackets is one row; a machine in the R column is no row.
    L  one login for the Chief: `registry.py scopes --for chief` prints one
       `auth login` line carrying the Remote Port's reads, read from the
       schema's logins.remote_port (not copied), and the shared cases hold.
    V  every table registry.py creates ends with its view named `Grid`, read
       back, even when Lark names it in another language.

RUN
    $ python3 dev/fix1-accept.py                 # this checkout
    $ python3 dev/fix1-accept.py --root <tree>   # another checkout (a base copy)

    Offline (a fake lark-cli). Writes only into temp dirs it deletes. Exit 0 =
    every check passed; 1 = a failure.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
ARGS = ap.parse_args()
ROOT = Path(ARGS.root).resolve()
PAY = ROOT / "my-second-brain"
SCRIPTS = PAY / "scripts"
HOOK = SCRIPTS / "fm-guard-hook.sh"
CHECKUP = SCRIPTS / "checkup.py"
DOCTRINE_T = PAY / "templates" / "structure-doctrine.template.md"
REGISTRY = SCRIPTS / "registry" / "registry.py"
SCHEMA = SCRIPTS / "registry" / "registry-schema.json"
ROSTER = SCRIPTS / "machinery-roster" / "roster.py"
SOPFLOW_DIR = PAY / "skills" / "breakthrough-sop-builder" / "scripts"
ALIGN_DIR = SCRIPTS / "station-6"
FAKE = ROOT / "dev" / "fixtures" / "registry" / "fake-lark-cli.py"
SOP_FIXTURE = ROOT / "dev" / "fixtures" / "sop-flow" / "vault"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  (" + str(detail)[:400] + ")") if (detail and not ok) else ""))


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)
    return p.returncode, p.stdout, p.stderr


def no_yaml_python():
    """A python3 on which `import yaml` fails: /usr/bin/python3 when it has none,
    else this interpreter with site-packages switched off (-S -s)."""
    for cmd in (["/usr/bin/python3"], [sys.executable, "-S", "-s"]):
        if not os.path.exists(cmd[0]):
            continue
        rc, _, _ = run(cmd + ["-c", "import yaml"])
        if rc != 0:
            return cmd
    return None


def make_vault(tmp):
    vault = tmp / "vault"
    (vault / "99_Meta").mkdir(parents=True)
    (vault / "00_Inbox").mkdir()
    text = DOCTRINE_T.read_text(encoding="utf-8")
    for a, b in (("{{BUSINESS_TAG}}", "acme"), ("{{BUSINESS}}", "Acme"), ("{{YOUR_NAME}}", "Test Owner"),
                 ("{{DATE}}", "2026-11-27"), ("{{VAULT_PATH}}", "/tmp/not-a-vault")):
        text = text.replace(a, b)
    (vault / "99_Meta" / "structure-doctrine.md").write_text(text, encoding="utf-8")
    return vault


def make_hook(tmp, vault):
    hook = tmp / "fm-guard.sh"
    src = HOOK.read_text(encoding="utf-8")
    src = src.replace('MSB_VAULT_PATHS="__MSB_VAULT_PATHS__"', 'MSB_VAULT_PATHS="%s"' % vault)
    src = src.replace('MSB_SKILL_DIR="__MSB_SKILL_DIR__"', 'MSB_SKILL_DIR="%s"' % PAY)
    hook.write_text(src, encoding="utf-8")
    hook.chmod(0o755)
    return hook


def guard(hook, path, content, env=None):
    payload = {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": content}}
    p = subprocess.run([str(hook)], input=json.dumps(payload), capture_output=True, text=True,
                       timeout=60, env=env)
    return p.returncode, p.stdout + p.stderr


NOTEPAD = "---\nstage: 1\nprocess_name: Quote-To-Invoice\nsop_home: 04_Acme-Business-Wing/03_SOP\n---\n\n# Draft state\n"


# ---------------------------------------------------------------------------
# G and Y: the guard, the reader, the checker
# ---------------------------------------------------------------------------
def block_g_y():
    tmp = Path(tempfile.mkdtemp(prefix="fix1-accept-"))
    try:
        vault = make_vault(tmp)
        hook = make_hook(tmp, vault)
        inbox = vault / "00_Inbox"

        rc, out = guard(hook, inbox / "Quote-Notepad.md", NOTEPAD)
        check("G1 frontmatter with neither type nor marker (a notepad) lands", rc == 0 and "BLOCKED" not in out,
              "rc=%s %s" % (rc, out[:300]))

        draft = inbox / "Untitled-sop-draft"
        draft.mkdir()
        rc, out = guard(hook, draft / "_Draft-State.md", NOTEPAD)
        check("G2 _Draft-State.md lands in an SOP Builder working folder", rc == 0, "rc=%s %s" % (rc, out[:300]))
        (draft / "_Draft-State.md").write_text(NOTEPAD, encoding="utf-8")
        for name in ("draft.md", "spill.md", "resolve.md"):
            rc, out = guard(hook, draft / name, "# %s\n\nworking notes\n" % name)
            check("G3 %s lands in an SOP Builder working folder" % name, rc == 0 and "BLOCKED" not in out,
                  "rc=%s %s" % (rc, out[:300]))
            ctx = out
            check("G4 %s gets no ask to add frontmatter there" % name, "no frontmatter" not in ctx, ctx[:200])

        rc, out = guard(hook, inbox / "draft.md", "---\ntype: guide\n---\n")
        check("G5 outside a working folder, draft.md is still a bare generic noun", rc == 2 and "bare generic noun" in out,
              "rc=%s" % rc)
        rc, out = guard(hook, inbox / "Probe.md", "---\ntype: not-a-family-at-all\nstatus: active\n---\n")
        check("G6 an undeclared type is still blocked", rc == 2, "rc=%s" % rc)
        rc, out = guard(hook, draft / "Probe-In-Draft.md", "---\ntype: not-a-family-at-all\n---\n")
        check("G7 the section 8 gate still runs inside a working folder", rc == 2, "rc=%s" % rc)

        # the checker reads the same vault with those files in it
        (inbox / "Quote-Notepad.md").write_text(NOTEPAD, encoding="utf-8")
        for name in ("draft.md", "spill.md", "resolve.md"):
            (draft / name).write_text("# x\n", encoding="utf-8")
        rc, out, err = run([sys.executable, str(CHECKUP), str(vault), "--json"])
        try:
            found = json.loads(out)["findings"]
        except Exception:
            found = [{"path": "?", "message": (out + err)[:300]}]
        named = [f for f in found if any(k in (f.get("path") or "") for k in ("Quote-Notepad", "sop-draft"))]
        check("G8 the checker reports nothing about the notepad or the working folder", rc == 0 and not named,
              str(named)[:300])

        # Y: no PyYAML on the interpreter
        vendor = SCRIPTS / "vendor" / "yaml"
        ver = re.search(r"__version__ = '([^']+)'", (vendor / "__init__.py").read_text()) if vendor.is_dir() else None
        check("Y1 PyYAML 6.0.x ships in scripts/vendor/yaml with its LICENSE",
              bool(ver) and ver.group(1).startswith("6.0.") and (vendor / "LICENSE").is_file()
              and not list(vendor.glob("*.so")), str(ver and ver.group(1)))
        py = no_yaml_python()
        if not py:
            check("Y2 a Python with no PyYAML found to test on", False, "every candidate imports yaml")
            return
        rc, out, err = run(py + [str(SCRIPTS / "doctrine_schema.py"), str(vault)])
        check("Y2 the section 8 reader reads the law on a Python with no PyYAML (%s)" % " ".join(py),
              rc == 0 and "families (" in out, "rc=%s %s" % (rc, (out + err)[-300:]))
        bindir = tmp / "bin"
        bindir.mkdir()
        wrapper = bindir / "python3"
        wrapper.write_text("#!/bin/sh\nexec %s \"$@\"\n" % " ".join(py), encoding="utf-8")
        wrapper.chmod(0o755)
        env = dict(os.environ, PATH="%s:%s" % (bindir, os.environ.get("PATH", "")))
        rc, out = guard(hook, inbox / "Probe-No-Yaml.md", "---\ntype: not-a-family-at-all\n---\n", env)
        check("Y3 the guard's section 8 gate refuses on that Python (the law was read)", rc == 2,
              "rc=%s %s" % (rc, out[:300]))
        rc, out, err = run(py + [str(CHECKUP), str(vault), "--json"])
        check("Y4 the checker reads section 8 on that Python", rc == 0 and "schema-unreadable" not in out,
              (out + err)[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# P: a Lark column with its own brackets
# ---------------------------------------------------------------------------
def load_module(name, folder):
    sys.path.insert(0, str(folder))
    try:
        sys.modules.pop(name, None)
        import importlib
        return importlib.import_module(name)
    finally:
        sys.path.pop(0)


def block_p():
    known = {"rate card table"}
    item = "changes Rate Card Table (便宜档 (RM))"
    sf = load_module("sopflow", SOPFLOW_DIR)
    got = sf.parse_write(item, known)
    check("P1 sopflow reads `%s` as the table plus its column" % item,
          got and got.get("record") == "Rate Card Table" and got.get("field") == "便宜档 (RM)", got)
    got = sf.parse_write(item + " in [[SQL-Account]]", known)
    check("P2 sopflow keeps `in <place>` after a bracketed column",
          got and got.get("record") == "Rate Card Table" and got.get("field") == "便宜档 (RM)"
          and got.get("in") == "[[SQL-Account]]", got)
    got = sf.parse_write("changes Invoice Table (paid)", {"invoice table"})
    check("P3 sopflow still reads a plain column", got and got.get("field") == "paid", got)
    al = load_module("align_records", ALIGN_DIR)
    got = al.parse_write(item, known)
    check("P4 align_records reads it the same", got and got[1] == "Rate Card Table" and got[2] == "便宜档 (RM)", got)


# ---------------------------------------------------------------------------
# R: the roster's permission table
# ---------------------------------------------------------------------------
def block_r():
    tmp = Path(tempfile.mkdtemp(prefix="fix1-roster-"))
    try:
        vault = tmp / "vault"
        shutil.copytree(SOP_FIXTURE, vault)
        sop = vault / "04_Demo-Business-Wing" / "03_SOP" / "接单到收款.md"
        text = sop.read_text(encoding="utf-8")
        after = text.index("## After")
        head, tail = text[:after], text[after:]
        tail = tail.replace("| 2 | 排明天的送货: 在群里跟 Gate bot 说每张订单的送货日期, Tan 批了才写进去 | Mei |",
                            "| 2 | 排明天的送货: 在群里跟 Gate bot 说每张订单的送货日期, Tan 批了才写进去 | Mei (客户找的那位) |")
        tail = tail.replace("| 8 | 对银行户口, 在会计软件把收到的款记到对应的 invoice | 记账员 |",
                            "| 8 | 对银行户口, 在会计软件把收到的款记到对应的 invoice | Pipe |")
        sop.write_text(head + tail, encoding="utf-8")
        rc, out, err = run([sys.executable, str(ROSTER), "--vault", str(vault), "--date", "2026-11-27", "--stdout",
                            "--no-restamp"])
        page = out
        sec = page[page.find("## What these machines mean for each person's permissions"):]
        sec = sec[:sec.find("## Waiting for the Chief")]
        rows = [ln.split("|")[1].strip() for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith("| Person")]
        check("R1 the permission table prints", bool(rows), (out + err)[-300:])
        check("R2 `Mei (客户找的那位)` and `Mei` are one person, one row", rows.count("Mei") == 1
              and not any("客户找的那位" in r for r in rows), rows)
        check("R3 a machine in the R column (Pipe) is no row", not any(r.lower() == "pipe" for r in rows), rows)
        r = load_module("roster", SCRIPTS / "machinery-roster")
        person = getattr(r, "person", None)
        ok = person is not None and [person(x) for x in (
            "Producer (客户找的那位)", "Producer", "[[Producer]] (客户找的那位)", "Watcher @ 订单群",
            "SQL-Account pipe", "Gate bot", "Staff gate", "-")] == [
            "Producer", "Producer", "Producer", None, None, None, None, None]
        check("R4 roster.person: brackets dropped, machines and blanks are no one", ok)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# L: one login for the Chief
# ---------------------------------------------------------------------------
RP_READS = ("im:message.p2p_msg:get_as_user", "im:message.group_msg:get_as_user", "im:message.reactions:read")


def block_l():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    rc, out, err = run([sys.executable, str(REGISTRY), "--profile", "acme", "scopes", "--for", "chief"])
    lines = [ln for ln in err.splitlines() if ln.startswith("lark-cli auth login ")]
    check("L1 `scopes --for chief` prints one auth login line", rc == 0 and len(lines) == 1, err[-300:])
    line = lines[0] if lines else ""
    check("L2 that line carries the Remote Port's three read scopes and --recommend",
          all(s in line for s in RP_READS) and "--recommend" in line and "--profile acme" in line, line)
    try:
        block = json.loads(out)["scopes"]["user"]
    except Exception:
        block = []
    check("L3 the batch import the app gets holds them too (so Lark can grant them)",
          all(s in block for s in RP_READS), block)
    reg = load_module("registry", SCRIPTS / "registry")
    probe = json.loads(json.dumps(schema))
    probe["logins"]["remote_port"]["also"] = list(probe["logins"]["remote_port"]["also"]) + ["im:zz.probe:read"]
    got = " ".join(reg.login_scopes(probe, "founder"))
    check("L4 the Chief's list reads the Remote Port's from logins.remote_port (a scope added there joins it)",
          "im:zz.probe:read" in got, got)
    bad = [c for c in schema["logins"]["cases"]
           if reg.login_line(schema, c["login"], c["profile"], c.get("missing") or []) != c["line"]]
    check("L5 every logins case still builds its line", not bad, [c["login"] for c in bad])
    rp = set(reg.login_scopes(schema, "remote_port"))
    check("L6 the Chief's one login holds everything the Remote Port's login asks for",
          rp <= set(reg.login_scopes(schema, "founder")), sorted(rp - set(reg.login_scopes(schema, "founder"))))


# ---------------------------------------------------------------------------
# V: English view names
# ---------------------------------------------------------------------------
def block_v():
    with tempfile.TemporaryDirectory() as tmp:
        fake_state = os.path.join(tmp, "lark.json")
        env = dict(os.environ, FAKE_LARK_STATE=fake_state, FAKE_DEFAULT_VIEW_NAME="グリッド")
        state = os.path.join(tmp, "registry-state.json")
        rc, out, err = run([sys.executable, str(REGISTRY), "--lark-bin", str(FAKE), "create", "--company",
                            "Fixture Co", "--state", state], env=env)
        check("V1 create builds with a Lark that names new views グリッド", rc == 0, (out + err)[-400:])
        fake = json.load(open(fake_state)) if os.path.exists(fake_state) else {"bases": {}}
        st = json.load(open(state)) if os.path.exists(state) else {}
        reg_tok = (st.get("registry_base") or {}).get("token")
        names = {}
        for tok, base in fake["bases"].items():
            if tok != reg_tok:
                continue
            for t in base["tables"].values():
                names[t["name"]] = [v["name"] for v in (t.get("views") or [{"name": "Grid"}])]
        check("V2 every registry table's view reads back as Grid", names and all(v == ["Grid"] for v in names.values()),
              names)
        env2 = dict(env, FAKE_IGNORE_VIEW_RENAME="1")
        state2 = os.path.join(tmp, "registry-state-2.json")
        env2["FAKE_LARK_STATE"] = os.path.join(tmp, "lark2.json")
        rc, out, err = run([sys.executable, str(REGISTRY), "--lark-bin", str(FAKE), "create", "--company",
                            "Fixture Co", "--state", state2], env=env2)
        check("V3 a rename Lark ignores is caught by the read-back, in one WARNING, and the build goes on",
              rc == 0 and "WARNING: the view of table" in out + err and "Grid" in out + err, (out + err)[-400:])
        org_fake = ROOT / "dev" / "fixtures" / "org" / "fake-lark-cli.py"
        rc, out, err = run([sys.executable, str(SCRIPTS / "registry" / "org.py"), "--lark-bin", str(org_fake),
                            "add-operations", "--state", state], env=env)
        fake = json.load(open(fake_state))
        ops = (json.load(open(state)).get("operations_base") or {}).get("token")
        names = {t["name"]: [v["name"] for v in (t.get("views") or [{"name": "Grid"}])]
                 for t in (fake["bases"].get(ops) or {"tables": {}})["tables"].values()}
        check("V4 every Operations table (its first one included) reads back as Grid, after the sharing lock",
              rc == 0 and names and all(v == ["Grid"] for v in names.values()), "rc=%s %s %s" % (rc, names, (out + err)[-300:]))


# ---------------------------------------------------------------------------
# O: a table's Data Owner is never Staff
# ---------------------------------------------------------------------------
def block_o():
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"))
        state = os.path.join(tmp, "registry-state.json")

        def reg(*a):
            rc, out, err = run([sys.executable, str(REGISTRY), "--lark-bin", str(FAKE)] + list(a), env=env)
            return rc, out + err

        def fake(*a):
            rc, out, err = run([sys.executable, str(FAKE)] + list(a), env=env)
            return json.loads(out or "{}")

        rc, out = reg("create", "--company", "Fixture Co", "--state", state)
        if rc != 0:
            check("O0 create", False, out[-300:])
            return
        st = json.load(open(state))
        hub = st["data_hub_base"]["token"]
        tid = fake("base", "+table-create", "--base-token", hub, "--name", "Orders",
                   "--fields", json.dumps([{"name": "Order", "type": "text"}]))["data"]["table"]["id"]
        rc, out = reg("stamp-source-table", "--state", state, "--table-id", tid)
        rc, out = reg("register-table", "--state", state, "--table-id", tid, "--role", "Source")
        check("O1 solo (no Staff Roster): the Chief as Data Owner passes", rc == 0, out[-300:])

        rc, out = reg("add-registry", "staff", "--state", state)
        st = json.load(open(state))
        staff_t = st["tables"].get("staff")
        if not staff_t:
            check("O2 add-registry staff", False, out[-300:])
            return
        for name, oid, role in (("Zz Staff", "ou_zzstaff", "Staff"), ("Zz Manager", "ou_zzmgr", "Manager"),
                                ("Zz Lead", "ou_zzlead", "HOD")):
            fake("base", "+record-upsert", "--base-token", st["registry_base"]["token"], "--table-id", staff_t,
                 "--json", json.dumps({"Name": name, "Person": [{"id": oid}], "Role": role, "Status": "Active"}))
        rc, out = reg("register-table", "--state", state, "--table-id", tid, "--role", "Source",
                      "--data-owner", "ou_zzstaff")
        check("O2 a Staff Data Owner is refused, in one line saying why and who may be one",
              rc == 2 and "REFUSED" in out and "never Staff" in out and "Manager" in out and "Zz Staff" in out,
              "rc=%s %s" % (rc, out[-300:]))
        lark = json.load(open(env["FAKE_LARK_STATE"]))
        rows = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"].values()
        check("O3 the refusal writes nothing (the row keeps the Chief)",
              not any("ou_zzstaff" in json.dumps(r) for r in rows), list(rows))
        rc, out = reg("register-table", "--state", state, "--table-id", tid, "--role", "Source",
                      "--data-owner", "ou_zzmgr")
        check("O4 a Manager Data Owner passes", rc == 0, out[-300:])
        rc, out = reg("register-table", "--state", state, "--table-id", tid, "--role", "Source",
                      "--data-owner", "ou_zzlead")
        check("O5 a Lead written the old way (HOD) passes", rc == 0, out[-300:])
        gate = ["register-table", "--state", state, "--table-id", tid, "--role", "Source", "--approval", "creates"]
        rc, out = reg(*(gate + ["--approver", "ou_zzstaff", "--backup-approver", "ou_zzmgr"]))
        check("O6 a Staff Approver is refused, saying why and who may be one",
              rc == 2 and "REFUSED" in out and "Approver is the Chief, a Lead or a Manager, never Staff" in out
              and "--approver me" in out, "rc=%s %s" % (rc, out[-300:]))
        rc, out = reg(*(gate + ["--approver", "ou_zzmgr", "--backup-approver", "ou_zzstaff"]))
        check("O7 a Staff Backup approver is refused the same way",
              rc == 2 and "Backup approver is the Chief, a Lead or a Manager, never Staff" in out
              and "--backup-approver me" in out, "rc=%s %s" % (rc, out[-300:]))
        lark = json.load(open(env["FAKE_LARK_STATE"]))
        rows = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"].values()
        check("O8 neither refusal wrote a Staff approver", not any(
            "ou_zzstaff" in json.dumps(r.get("Approver")) + json.dumps(r.get("Backup approver")) for r in rows), list(rows))
        rc, out = reg(*(gate + ["--approver", "ou_zzmgr", "--backup-approver", "ou_zzlead"]))
        check("O9 a Manager Approver with a Lead (HOD) backup passes", rc == 0, out[-300:])


def main():
    print("root: %s" % ROOT)
    for blk in (block_g_y, block_p, block_r, block_l, block_v, block_o):
        try:
            blk()
        except Exception as exc:  # a block that cannot run is a failure, never a skip
            check("%s ran" % blk.__name__, False, "%s: %s" % (type(exc).__name__, exc))
    failed = [n for n, ok in results if not ok]
    print("\n%d/%d passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
