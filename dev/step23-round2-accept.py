#!/usr/bin/env python3
"""
step23-round2-accept.py - the msb half of step 23 round 2: one check per finding the first live
run (ACC23, round 1) left on my-second-brain, against fakes built from the replies that run
recorded. No network.

WHAT IT CHECKS
    R1   no lark-cli api path in the scripts carries '?' or '#'; every raw api call goes through
         registry.Lark.api; unshare-app takes an app off its Base through --params, against a fake
         that refuses a query in the path exactly as lark-cli 1.0.97 does.
    F1   wiki-sync takes --profile at init and every call carries it (its own unit tests,
         tests/test_lark_profile.py); every documented `init --provider lark` carries --profile.
    F2   register-table keeps every --approval and reads each line back; a dropped line is a FAIL
         with a Next line, never a PASS; the files show the repeated flag.
    F5   founder_login is data; Station 5 logs in with --recommend plus exactly that list;
         login-check names each missing scope with an additive login line; no file prescribes a
         --scope-only login.
    F6   gate, support, auditor and Lead app lists are data, with the cos writer's lists, base:record:read
         on the Gate app, Bot on for the Auditor with Plan S4's reason; `scopes --for` prints the
         console's batch import; the Lead's app gets a real list, not "add no permissions now".
    F7   a missing scope, an Invalid parameter, a refused read and a 503 each get their own Next line,
         Lark's message kept; only the 503 says "once Lark answers"; brain-add's FAIL has a Next;
         read-ticket names the joiner's own missing scope, not the Staff Roster.
    F8   a url cell read back as '[url](url)' passes brain-add's read-back and reaches the ticket bare.
    F9   the bracket rule (R3): every case of the schema's line_grammar.bracket_rule reads as written.
    F12  O5's free-plan branch and the close's fence sentence.
    F13  the ticket's hand-over line names the Lead's profile, never the Chief's.
    F14  add-a-gate-bot.md sends the Secret to the machine's half, under the account configure prints.
    F15  join Step J2 checks the requests-read marker and adds step 6a to an older command base.
    F16  station-6.md offers 24 hours as a default the owner may change.

    $ python3 dev/step23-round2-accept.py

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
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
SCHEMA = REG_DIR / "registry-schema.json"
REGISTRY = REG_DIR / "registry.py"
WIKISYNC_DIR = MSB / "scripts" / "wiki-sync"
REF = MSB / "references"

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


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup


# [R1]

def r1_static():
    bad, raw = [], []
    for path in list((MSB / "scripts").rglob("*.py")) + list((MSB / "skills").rglob("*.py")):
        if "tests" in path.parts:
            continue
        src = path.read_text(encoding="utf-8")
        for m in re.finditer(r"""["'](/open-apis/[^"']*)["']""", src):
            if "?" in m.group(1) or "#" in m.group(1):
                bad.append("%s:%d %s" % (path.relative_to(REPO), src[:m.start()].count("\n") + 1, m.group(1)))
        for m in re.finditer(r"""\[\s*["']api["']\s*,""", src):
            line = src[:m.start()].count("\n") + 1
            if not (path.name == "registry.py" and "def api(" in src[max(0, m.start() - 1200):m.start()]):
                raw.append("%s:%d" % (path.relative_to(REPO), line))
    check("R1 no lark-cli api path in the scripts carries '?' or '#' (lark-cli 1.0.97 refuses it)", not bad,
          "none", "; ".join(bad))
    check("R1 every raw api call goes through registry.Lark.api (one helper, --params)", not raw, "one helper",
          "raw api lists at " + ", ".join(raw))


def r1_runtime(fx):
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_audit001", "--kind", "Auditor")
    reg = fx.st()["registry_base"]["token"]
    before = (fx.lark()["bases"][reg].get("members") or {}).get("cli_audit001")
    code, out = fx.org("unshare-app", "--state", fx.state, "--app-id", "cli_audit001", "--kind", "Auditor")
    after = (fx.lark()["bases"][reg].get("members") or {}).get("cli_audit001")
    check("R1 unshare-app takes the app off its Bases with --params (step 23: the path with ?type= was refused)",
          code == 0 and before and not after and "query string" not in out, "removed",
          "exit %s, before %r after %r: %s" % (code, before, after, out[-400:]))


# [F1]

def f1():
    proc = subprocess.run([sys.executable, "-m", "unittest", "tests.test_lark_profile"], cwd=str(WIKISYNC_DIR),
                          capture_output=True, text=True)
    tail = (proc.stderr or proc.stdout).strip().splitlines()[-1:] or [""]
    check("F1 wiki-sync: init takes --profile, records it, every call carries it, no profile refuses before any call "
          "(tests/test_lark_profile.py)", proc.returncode == 0, tail[0], (proc.stderr or proc.stdout)[-600:])
    lines = []
    for rel in ("skills/breakthrough-wiki-sync/SKILL.md", "skills/breakthrough-wiki-sync/references/lark.md",
                "scripts/wiki-sync/README.md"):
        for line in text(rel).splitlines():
            if re.search(r"wikisync\.py\"? init ", line) and "lark" in line:
                lines.append((rel, line))
    missing = [rel for rel, line in lines if "--profile" not in line]
    check("F1 every documented `init` for Lark carries --profile", lines and not missing,
          "%d lines" % len(lines), "missing in %s" % missing if lines else "no init line found")
    go, join = text("references/go-organization.md"), text("references/join-a-company.md")
    check("F1 go-organization and the join say wiki-sync takes --profile at init and refuses without it",
          "`<wikisync>` takes `--profile <p>`" in go and "refuses to connect without `--profile`" in go
          and "`<wikisync>` takes both once, at `init`" in join and "`--profile <p>` and `--lark-bin <bin>` (their own" in join,
          "said", "not said")


# [F2]

def f2(fx, ids):
    code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Refunds"], "--role", "Source",
                       "--approval", "creates", "--approval", "changes Amount", "--approver", "me",
                       "--backup-approver", "ou_backup", "--overdue-hours", "24")
    reg = fx.st()["registry_base"]["token"]
    treg = fx.st()["tables"]["table"]
    row = [r for r in fx.rows(reg, treg) if r.get("Table ID") == ids["Refunds"]]
    cell = (row[0].get("Approval") if row else "") or ""
    check("F2 two --approval flags: both lines kept, written and read back (round 1 kept only the last)",
          code == 0 and cell.splitlines() == ["creates", "changes Amount"] and "  - creates" in out
          and "  - changes Amount" in out, "both lines", "exit %s, cell %r: %s" % (code, cell, out[-400:]))
    code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Refunds"], "--role", "Source",
                       "--approval", "creates", "--approval", "changes Amount", "--approver", "me",
                       "--backup-approver", "ou_backup", "--overdue-hours", "24", FAKE_APPROVAL_KEEP_LAST="1")
    check("F2 a line Lark did not keep is a FAIL with a Next line, never a PASS",
          code == 1 and "FAIL" in out and "'creates' was given but the Approval cell does not read it back" in out
          and "Next:" in out and "PASS" not in out, "FAIL", "exit %s: %s" % (code, out[-500:]))
    st6, go = text("references/station-6.md"), text("references/go-organization.md")
    form = '--approval "creates" --approval "changes Amount (RM)"'
    check("F2 station-6.md and go-organization.md show the repeated flag for two lines", form in st6 and form in go,
          "both", "station-6 %s, go-organization %s" % (form in st6, form in go))


# [F5, F6, R5]

def scopes(fx, schema):
    gate, sup, aud = schema.get("gate_bot_scopes", {}), schema.get("support_bot_scopes", {}), schema.get("auditor_scopes", {})
    hod, fl = schema.get("hod_app_scopes", {}), schema.get("founder_login", {})
    lists = {"gate.app": gate.get("app"), "gate.person": gate.get("person"), "support.app": sup.get("app"),
             "auditor.app": aud.get("app"), "hod.user": hod.get("user"), "founder_login.scope": fl.get("scope")}
    empty = [k for k, v in lists.items() if not v or any(not re.match(r"^[a-z_]+(:[A-Za-z0-9_.]+)+$", x) for x in v)]
    check("R5 the five lists are in the schema as data, every entry a scope name, no placeholder", not empty,
          ", ".join("%s %d" % (k, len(v or [])) for k, v in lists.items()), "missing or bad: %s" % empty)
    # The cos writer's derivation, when MSB_ACCEPT_NOTES names the folder that holds it.
    notes = Path(os.environ.get("MSB_ACCEPT_NOTES") or REPO / "dev" / "MSB_ACCEPT_NOTES-not-set").expanduser() \
        / "scopes-for-schema.json"
    if notes.exists():
        cos = json.loads(notes.read_text(encoding="utf-8"))
        # Plan Q14 (round 3 addendum) moved im:message.group_msg from never to app; the rest is word for word.
        q14 = "im:message.group_msg"
        cos["gate_bot_scopes"]["app"] = [x for x in cos["gate_bot_scopes"]["app"] if x != q14]
        cos["gate_bot_scopes"]["never"] = [x for x in cos["gate_bot_scopes"]["never"] if x != q14]
        # Pre-release docs pass: the Auditor reads no link sharing any more, so its sharing scope left the list.
        cos["auditor_scopes"]["app"] = [x for x in cos["auditor_scopes"]["app"] if x != "drive:drive:readonly"]
        g0 = dict(gate, app=[x for x in gate.get("app") or [] if x != q14],
                  never=[x for x in gate.get("never") or [] if x != q14])
        same = (g0.get("app") == cos["gate_bot_scopes"]["app"] and g0.get("person") == cos["gate_bot_scopes"]["person"]
                and g0.get("never") == cos["gate_bot_scopes"]["never"] and sup.get("app") == cos["support_bot_scopes"]["app"]
                and aud.get("app") == cos["auditor_scopes"]["app"])
        check("R5 the gate, support and auditor lists are the cos writer's scopes-for-schema.json, word for word", same,
              "same", "differ")
    check("F6 the Gate app holds base:record:read (round 1: +record-list refused 99991672 without it)",
          "base:record:read" in (gate.get("app") or []), "held", str(gate.get("app")))
    clash = set(gate.get("app") or []) & set(gate.get("never") or [])
    check("F6 no Gate scope is both asked for and never held", not clash, "none", str(clash))
    check("F6 the Auditor's app: Bot on, with Plan S4's reason", aud.get("bot_capability") is True
          and "Invalid parameter" in aud.get("bot_capability_why", ""), "on, reason given", str(aud)[:200])
    want = ["drive:drive:readonly", "wiki:wiki", "contact:contact.base:readonly"]
    check("F5 founder_login: the drive permission read, the wiki and the contact read, on top of --recommend",
          fl.get("scope") == want and fl.get("recommend") is True and "--recommend --scope" in fl.get("login", ""),
          " ".join(want), str(fl)[:200])
    check("F6 the Lead's app enables every scope the Lead's login asks for beyond --recommend (founder_login)",
          set(want) <= set(hod.get("user") or []) and not hod.get("tenant") and len(hod.get("user") or []) > 100,
          "%d user scopes" % len(hod.get("user") or []), "missing %s" % (set(want) - set(hod.get("user") or [])))
    for which, block in (("gate", gate), ("support", sup), ("auditor", aud), ("lead", hod)):
        code, out = fx.reg("scopes", "--for", which)
        try:
            printed = json.loads(out[:out.rindex("}") + 1])
        except ValueError:
            printed = {}
        tenant = block.get("app", block.get("tenant", []))
        user = block.get("person", block.get("user", []))
        check("R5 `registry.py scopes --for %s` prints the console's batch import of exactly that list" % which,
              code == 0 and printed == {"scopes": {"tenant": tenant, "user": user}}, "%d + %d" % (len(tenant), len(user)),
              "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES="drive:drive:readonly")
    # Round 3 (R5 amended, R2-F2) replaced round 2's additive line: the remedy is the login's whole line.
    check("F5 login-check names each missing scope and the login's whole line, --recommend and --scope together",
          code == 1 and "MISSING" in out and "wiki:wiki, contact:contact.base:readonly" in out
          and 'lark-cli auth login --profile acme --recommend --scope "%s' % " ".join(want) in out
          and "im:message.p2p_msg:get_as_user" in out,  # the Chief's whole line carries the Remote Port's reads
          "MISSING with the whole line", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.reg("--profile", "acme", "login-check")
    check("F5 login-check passes on a login that holds them", code == 0 and "PASS" in out, "PASS", out[-300:])
    setup_md = text("modes/setup.md")
    # Setup names the command that prints the Chief's whole line (`scopes --for chief`) instead of spelling it;
    # the printed line itself is pinned by dev/fix1-accept.py (L1, L2).
    check("F5 Station 5 logs in with the line `scopes --for chief` prints, and reads it back with login-check",
          "scopes --for chief" in setup_md and "login-check" in setup_md, "said", "not said")
    scope_only = []
    for rel in ("modes/setup.md", "references/add-a-remote-port.md", "references/go-organization.md",
                "references/join-a-company.md"):
        for m in re.finditer(r"`(lark-cli auth login[^`]*)`", text(rel)):
            if "--scope" in m.group(1) and "--recommend" not in m.group(1):
                scope_only.append("%s: %s" % (rel, m.group(1)))
    check("F5 no file prescribes a --scope-only login (it replaces the login's grants)", not scope_only, "none",
          "; ".join(scope_only))
    go = text("references/go-organization.md")
    check("F5 go-organization's checks read the login with login-check", "five checks" in go and "`<registry> login-check`" in go,
          "said", "not said")
    join, gate_doc = text("references/join-a-company.md"), text("references/add-a-gate-bot.md")
    check("F6 the Lead's app gets the hod list by batch import, not 'add no permissions now'",
          "scopes --for lead" in join and "Add no permissions now" not in join, "said", "not said")
    check("F6 add-a-gate-bot points the console's batch import at `scopes --for gate`", "scopes --for gate" in gate_doc,
          "said", "not said")


# [F7]

def f7(fx, ids):
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_newp01", "--name", "New", "--role", "Staff",
                       FAKE_CONTACT_SCOPE="1")
    # Round 3 (R5 amended): the Next is the login's whole line, never the missing scope alone.
    check("F7 a missing scope: Lark's message kept, the scope named, the whole login line as Next, never 'once Lark answers'",
          code == 3 and "does not cover the required scope(s)" in out and "Next:" in out
          and '--recommend --scope "drive:drive:readonly wiki:wiki contact:contact.base:readonly im:message.p2p_msg' in out
          and "once Lark answers" not in out,
          "named", out[-500:])
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_nobot001", "--kind", "Auditor",
                       FAKE_MEMBER_ADD_INVALID="cli_nobot001")
    check("F7 'Invalid parameter': a configuration fault with its fix (Bot on), never 'once Lark answers'",
          code == 3 and "Invalid parameter" in out and "Bot turned on" in out and "once Lark answers" not in out,
          "named", out[-500:])
    mirror = ("register-table", "--state", fx.state, "--table-id", ids["Stock"], "--role", "Mirror",
              "--source-system", "ZZ Shop")
    code, out = fx.reg(*mirror, FAKE_TABLE_LIST_503="1")
    check("F7 only a 5xx (or a timeout) says 'again once Lark answers'",
          code == 3 and "HTTP 503" in out and "once Lark answers" in out, "said", out[-400:])
    code, out = fx.reg(*mirror, FAKE_DENY_BASES=fx.st()["data_hub_base"]["token"])
    check("F7 a refused read names who can share it, never 'once Lark answers'",
          code == 3 and "no permission" in out and "shares it with this account" in out and "once Lark answers" not in out,
          "said", out[-400:])
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Lee", "--person", "ou_lee01", "--role", "Lead",
                       "--person-app", "cli_lee00001", FAKE_DROP_FIELD="Person app")
    check("F7 brain-add's FAIL carries a Next line", code == 1 and "FAIL" in out and "Next:" in out, "Next given",
          "exit %s: %s" % (code, out[-400:]))


# [F8, F13, F7 read-ticket]

def f8_ticket(fx):
    url = "https://example.larksuite.com/wiki/ZZfakeWikiRootToken00000000"
    code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Kim", "--person", "ou_kim01", "--role", "Lead",
                       "--subtree-root", url, FAKE_URL_AS_MARKDOWN="1")
    check("F8 brain-add passes when Lark reads the url cell back as '[url](url)'", code == 0 and "FAIL" not in out,
          "PASS", "exit %s: %s" % (code, out[-400:]))
    fx.org("people-add", "--state", fx.state, "--person", "me", "--name", "Fixture Chief", "--role", "Chief")
    fx.org("people-add", "--state", fx.state, "--person", "ou_kim01", "--name", "Kim", "--role", "Lead")
    fx.org("groups", "--state", fx.state, "--management-group", "oc_mgmt01", "--help-group", "oc_help01")
    ticket = os.path.join(fx.tmp, "kim.ticket.json")
    code, out = fx.org("--profile", "hcos-founder", "issue-ticket", "--state", fx.state, "--brain", "Kim", "--out", ticket,
                       FAKE_URL_AS_MARKDOWN="1")
    t = json.loads(Path(ticket).read_text()) if code == 0 and os.path.exists(ticket) else {}
    check("F8 the ticket carries the subtree root bare, not '[url](url)'", t.get("subtree_root") == url,
          url, "exit %s, %r: %s" % (code, t.get("subtree_root"), out[-300:]))
    check("F13 the hand-over line names the Lead's own profile, never the Chief's",
          code == 0 and "--profile <their profile>" in out and "hcos-founder" not in out, "their profile", out[-400:])
    joined = os.path.join(fx.tmp, "kim-state.json")
    code, out = fx.org("read-ticket", "--ticket", ticket, "--state", joined, FAKE_ME="ou_kim01", FAKE_CONTACT_SCOPE="1")
    check("F7 read-ticket: the joiner's own missing contact scope is named with its login line, not the Staff Roster",
          "WARNING: the Chief's account could not be read" in out and "contact:contact.base:readonly" in out
          and "--recommend --scope" in out and "Staff Roster" not in out, "named", "exit %s: %s" % (code, out[-500:]))


# [F9]

def f9(schema):
    reg = load(REGISTRY, "registry_r2")
    rule = schema.get("line_grammar", {}).get("bracket_rule", {})
    cases, tables = rule.get("cases") or [], rule.get("tables") or []
    lines = [c.get("line") for c in cases]
    check("F9 the schema holds the one shared list (R3): the live run's line, an unpaired field bracket, every case "
          "with reads and why",
          rule.get("rule") and tables and "changes ZZ-TEST-HCOS-ACC23 Payments (Amount (RM))" in lines
          and "changes ZZ-TEST-HCOS-ACC23 Payments (Amount (RM)" in lines
          and all("reads" in c and c.get("why") for c in cases) and len(set(lines)) == len(lines),
          "%d cases, %d tables" % (len(cases), len(tables)), "missing or not one shape")
    verbs = schema["line_grammar"]["verbs"]
    wrong = []
    for c in cases:
        try:
            grants, bad = reg.read_actions(c["line"], verbs, tables=tables)
        except TypeError as exc:
            wrong.append("%s: %s" % (c["line"], exc))
            continue
        if not c.get("reads"):
            if grants or not bad:
                wrong.append("%s should not read (%s): %s" % (c["line"], c.get("why"), grants))
            continue
        want = {"table": c["table"], "action": c["line"].split()[0]}
        if c.get("field"):
            want["field"] = c["field"]
        if grants != [want] or bad:
            wrong.append("%s -> %s %s" % (c["line"], grants, bad))
    check("F9 every bracket_rule case reads as written (R3: the longest registered name, then the brackets, which pair)",
          cases and not wrong, "%d cases" % len(cases), "; ".join(wrong)[:600])
    t, f, why = reg.split_table_field("ZZ-TEST-HCOS-ACC23 Payments (Amount (RM)", tables) \
        if hasattr(reg, "split_table_field") else (None, "Amount (RM", None)
    check("F9 split_table_field itself refuses a field whose brackets do not pair, with a plain reason",
          f is None and why and "do not pair" in why, why or "", "field %r" % f)


# [docs: F12, F14, F15, F16]

def docs():
    go = text("references/go-organization.md")
    check("F12 O5 has a branch for a plan with no default link-sharing setting, recorded, never ticked as closed",
          "**When the page has no such setting.**" in go and "only what the scripts make is closed" in go
          and "Never tick it as closed" in go, "said", "not said")
    # Step 23 round 5, R19 P11: the no-setting sentence names no plan (Pro had no setting either).
    check("F12 the 8 G close says which fence is in force",
          "New documents made by hand open only to the people added" in go
          and "Lark gives your company no default link-sharing setting" in go,
          "said", "not said")
    gate = text("references/add-a-gate-bot.md")
    check("F14 the Secret is typed at the machine's half, under the account configure prints",
          "under the account the next command prints" not in gate and "its `configure` prints" in gate, "said", "not said")
    join = text("references/join-a-company.md")
    j2 = join[join.find("### Step J2"):join.find("### Step J3")]
    check("F15 Step J2 reads the requests-read marker and adds step 6a to an older command base",
          "<!-- requests-read-rev: 1 -->" in j2 and "**6a." in j2 and "requests --state <state> --mine" in j2, "said", "not said")
    st6 = text("references/station-6.md")
    check("F16 Station 6 offers 24 hours as a default the owner may change, and the two-times rule",
          "offer **24** as the default" in st6 and "at twice that, 48" in st6, "said", "not said")
    dashes = []
    for rel in ("references/go-organization.md", "references/join-a-company.md", "references/station-6.md",
                "references/add-a-gate-bot.md", "references/add-a-remote-port.md", "modes/setup.md"):
        prose = re.sub(r"`[^`]*`", "", text(rel))
        if "—" in prose or re.search(r"[^\s-]\s--\s[^\s-]", prose) or re.search(r"\w – \w", prose):
            dashes.append(rel)
    check("house style: no em dash, double dash or spaced dash separators in the files this round touched", not dashes,
          "clean", str(dashes))


def main():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    r1_static()
    f1()
    f9(schema)
    docs()
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        try:
            ids = setup(fx)
            code, out = fx.org("add-operations", "--state", fx.state)
            assert code == 0, out
            r1_runtime(fx)
            f2(fx, ids)
            scopes(fx, schema)
            f7(fx, ids)
            f8_ticket(fx)
        except AssertionError as exc:
            failures.append(("setup against the fake", str(exc)[-600:]))
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
    print("Green means each round 1 finding of the msb half holds against fakes built from the live replies; "
          "the live round 2 run is the only proof an owner can follow the files.")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
