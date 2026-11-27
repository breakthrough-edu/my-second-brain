#!/usr/bin/env python3
"""
step23-round3-accept.py - the msb half of step 23 round 3: one check per ruling the round 2 live
run (ACC23) left on my-second-brain, against fakes built from the replies that run
recorded ($MSB_ACCEPT_RECORDINGS/round2/out). No network.

WHAT IT CHECKS
    R5   (amended, R2-F2) every login line is the login's whole line, built by one function from the
         schema's logins: the shared cases, login-line, lark_next, login-check's Next and wiki-sync's
         remedy all ask for the whole list; no file or script promises a re-login keeps grants, and
         no documented login line asks only for missing scopes.
    R7   (R2-F1) Station 5 has the owner batch import founder_login into his own app and read it back;
         `scopes --for chief` prints it; login-check tells the app, the login and "cannot be granted"
         apart, each with its own Next, for the Chief and the joiner; a broader scope counts
         (scope_supersets: drive:drive covers drive:drive:readonly) and only proven pairs are there.
    R8   (R2-F3) `scopes --check <Export> --for <kind>` names every extra and missing scope by name on
         the schema's shared scope_check cases and on round 2's own exports; --check-app reads a
         profile's app; the files have the owner remove extras from the Export and paste it back.
    R9   (R2-F4) register-machine refuses a Gate bot's record lines on starter or an unknown plan with
         the free-plan sentence, writes nothing, takes answers/suggests/reports, and later adds the
         record lines to the same row on Pro; route 19 reads lark_plan.
    R13  (R2-F8) time-zone sets and reads all three Bases once Operations exists; O3 runs it; org.py
         writes Raised at and Closed at as epoch milliseconds and reads them back as local time.
    F11  (R2-F11) `scopes --for auditor` ends its Bot line with one full stop.

    $ python3 dev/step23-round3-accept.py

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
# The recorded replies of the live runs live outside the repo: set MSB_ACCEPT_RECORDINGS to their folder.
RECORDINGS = Path(os.environ.get("MSB_ACCEPT_RECORDINGS") or REPO / "dev" / "MSB_ACCEPT_RECORDINGS-not-set").expanduser()
ROUND2 = RECORDINGS / "round2" / "out"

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
FOUNDER = ["drive:drive:readonly", "wiki:wiki", "contact:contact.base:readonly"]
# The Chief's one login also carries the Remote Port's reads (logins.founder also_from logins.remote_port.also);
# a founder login-check fixture below holds them too, so each case tests what it tested before.
RP = ["im:message.p2p_msg:get_as_user", "im:message.group_msg:get_as_user", "im:message.reactions:read",
      "im:message:readonly"]
RPS = " " + " ".join(RP)
WHOLE = 'lark-cli auth login --profile acme --recommend --scope "%s" --no-wait --json' % " ".join(FOUNDER + RP)
LOGIN_FILES = ("modes/setup.md", "references/go-organization.md", "references/add-a-remote-port.md",
               "references/join-a-company.md", "references/add-a-gate-bot.md",
               "skills/breakthrough-wiki-sync/references/lark.md", "skills/breakthrough-wiki-sync/SKILL.md",
               "scripts/wiki-sync/README.md", "scripts/registry/README.md")


def reg_module():
    try:
        return load(REGISTRY, "registry_r3")
    except Exception as exc:  # noqa: BLE001
        failures.append(("registry.py imports", str(exc)))
        return None


# [R5 amended]

def r5_static(schema, reg):
    logins = schema.get("logins") or {}
    cases = logins.get("cases") or []
    built = [(c, reg.login_line(schema, c["login"], c["profile"], c["missing"]) if reg and hasattr(reg, "login_line")
              else None) for c in cases]
    bad = ["%s %s: %s" % (c["login"], c["missing"], got) for c, got in built if got != c["line"]]
    check("R5 the schema's logins cases: one builder makes every login's whole line (%d cases)" % len(cases),
          len(cases) >= 8 and not bad and {"founder", "joiner", "remote_port", "gate_person", "watcher_confirmer"}
          <= set(logins), "all match", "; ".join(bad) or "no logins block")
    fl = schema.get("founder_login") or {}
    check("R5 founder_login's whole line is logins.founder's (one list)",
          logins.get("founder", {}).get("scope_from") == "founder_login.scope" and fl.get("scope") == FOUNDER,
          "scope_from founder_login.scope", str(logins.get("founder"))[:200])
    promise = re.compile(r"keeping every grant|keeps every grant|without dropping|nothing the login holds is lost|"
                         r"add them while keeping|adds them while keeping", re.I)
    found = []
    for path in list(MSB.rglob("*.md")) + list((MSB / "scripts").rglob("*.py")) + [SCHEMA]:
        if "tests" in path.parts:
            continue
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if promise.search(line):
                found.append("%s:%d" % (path.relative_to(REPO), i))
    check("R5 no file, script or schema text promises a re-login keeps the login's grants", not found, "none",
          ", ".join(found))
    partial = []
    for rel in LOGIN_FILES:
        for m in re.finditer(r"`(lark-cli auth login[^`]*)`", text(rel)):
            line = m.group(1)
            if "--device-code" in line or "--scope" not in line:
                continue  # a first bare --recommend login (calendar, Step 7.5) asks for no company scope
            sc = re.search(r'--scope "([^"]*)"', line)
            names = sc.group(1).split() if sc else []
            whole = "--recommend" in line and names[:3] == FOUNDER
            if not whole or "<" in (sc.group(1) if sc else "<"):
                partial.append("%s: %s" % (rel, line))
    check("R5 every login line the files print is a whole line (--recommend and all of founder_login, nothing "
          "'<the missing ones>')", not partial, "none partial", "; ".join(partial))
    wiki = subprocess.run([sys.executable, "-m", "unittest", "tests.test_lark_profile"], cwd=str(WIKISYNC_DIR),
                          capture_output=True, text=True)
    check("R5 wiki-sync's missing-scope Next is the whole company line (tests/test_lark_profile.py)",
          wiki.returncode == 0, "OK", (wiki.stderr or wiki.stdout)[-500:])


def r5_runtime(fx, schema):
    for c in (schema.get("logins") or {}).get("cases") or []:
        # The cases keep the schema's keys; --for takes the role names (founder -> chief, joiner -> lead).
        args = ["login-line", "--for", {"founder": "chief", "joiner": "lead"}.get(c["login"], c["login"]),
                "--profile", c["profile"]]
        if c["missing"]:
            args += ["--missing", " ".join(c["missing"])]
        code, out = fx.reg(*args)
        if code != 0 or out.strip() != c["line"]:
            check("R5 `registry.py login-line` prints each case's line", False, "", "%s: exit %s %s" % (c, code, out[-200:]))
            break
    else:
        check("R5 `registry.py login-line` prints each case's line", bool((schema.get("logins") or {}).get("cases")),
              "all", "no cases")
    code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_newp01", "--name", "New", "--role", "Staff",
                       FAKE_CONTACT_SCOPE="1")
    check("R5 a missing scope's Next (lark_next) is the whole line, never the missing scope alone (R2-F2)",
          code == 3 and "does not cover the required scope(s)" in out and WHOLE.replace("acme", "<the lark_profile in "
          "bootstrap-progress>") in out and '--scope "contact:contact.base:readonly"' not in out,
          "whole line", out[-600:])
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES="drive:drive:readonly")
    check("R5 login-check's Next is the whole line: round 2's after2 case would have dropped drive:drive:readonly",
          code == 1 and WHOLE in out and '--scope "wiki:wiki contact:contact.base:readonly"' not in out,
          "whole line", "exit %s: %s" % (code, out[-600:]))


# [R7]

def r7(fx, schema):
    pairs = {(p["broader"], p["covers"]) for p in (schema.get("scope_supersets") or {}).get("pairs", [])}
    check("R7 scope_supersets holds only the two ruled pairs, each with its proof",
          pairs == {("drive:drive", "drive:drive:readonly"), ("wiki:wiki", "wiki:wiki:readonly")}
          and all(p.get("proof") for p in schema["scope_supersets"]["pairs"]), str(sorted(pairs)), str(pairs))
    code, out = fx.reg("scopes", "--for", "chief")
    try:
        printed = json.loads(out[:out.rindex("}") + 1])
    except ValueError:
        printed = {}
    check("R7 `scopes --for chief` prints founder_login as the Chief app's user scopes",
          code == 0 and printed == {"scopes": {"tenant": [], "user": FOUNDER + RP}} and "--check-app" in out,
          "3 user scopes", "exit %s: %s" % (code, out[-300:]))
    held = "drive:drive wiki:wiki contact:contact.base:readonly" + RPS
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES=held)
    check("R7 a login holding drive:drive passes login-check (round 2: it was MISSING drive:drive:readonly)",
          code == 0 and "PASS" in out and "through drive:drive" in out, "PASS", "exit %s: %s" % (code, out[-300:]))
    app_without = "drive:drive wiki:wiki contact:contact.base:readonly" + RPS
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES="wiki:wiki contact:contact.base:readonly" + RPS,
                       FAKE_APP_SCOPES=app_without)
    check("R7 the app has not enabled it: said, with the console step, `scopes --for chief` and the whole line "
          "(round 2 s1-founder-app-scopes.json)",
          code == 1 and "The app has not enabled drive:drive:readonly" in out and "Next (the app):" in out
          and "scopes --for chief" in out and "Batch import" in out and WHOLE in out
          and "Next (the login):" not in out, "app cause", "exit %s: %s" % (code, out[-700:]))
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES="drive:drive:readonly" + RPS,
                       FAKE_APP_SCOPES=" ".join(FOUNDER + RP))
    check("R7 the login has not been granted it: said, with the whole re-login line as its own Next",
          code == 1 and "the login has not been granted" in out and "Next (the login):" in out and WHOLE in out
          and "Next (the app):" not in out, "login cause", "exit %s: %s" % (code, out[-600:]))
    code, out = fx.reg("--profile", "acme", "login-check", "--not-granted", "drive:drive:readonly",
                       FAKE_LOGIN_SCOPES="wiki:wiki contact:contact.base:readonly" + RPS, FAKE_APP_SCOPES=" ".join(FOUNDER + RP))
    check("R7 Lark said it cannot be granted: its own line, the same Next as the app's",
          code == 1 and "cannot be granted" in out and "Next (cannot be granted):" in out and "scopes --for chief" in out
          and WHOLE in out, "cannot-be-granted cause", "exit %s: %s" % (code, out[-600:]))
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES="wiki:wiki contact:contact.base:readonly" + RPS,
                       FAKE_APP_SCOPES_REFUSED="1")
    check("R7 the app's list cannot be read: said with Lark's words, never guessed, the whole line as Next",
          code == 1 and "could not be read" in out and "app access token invalid" in out and WHOLE in out
          and "--not-granted" in out, "said", "exit %s: %s" % (code, out[-600:]))
    code, out = fx.reg("--profile", "j2", "login-check", "--for", "lead", FAKE_LOGIN_SCOPES="wiki:wiki",
                       FAKE_APP_SCOPES="wiki:wiki drive:drive:readonly")
    check("R7 the joiner's login-check: the app cause goes to the Chief with `scopes --for lead`, the login cause "
          "to the whole line",
          code == 1 and "the Chief enables it" in out and "scopes --for lead" in out
          and "contact:contact.base:readonly" in out.split("Next (the app):")[0]
          and "Next (the login):" in out and "--profile j2 --recommend" in out, "both causes",
          "exit %s: %s" % (code, out[-700:]))
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES=" ".join(FOUNDER + RP))
    check("R7 a scope outside founder_login (round 2: vc:meeting.realtime:read) is never flagged",
          code == 0 and "vc:meeting" not in out, "PASS", out[-300:])
    s5 = text("modes/setup.md")
    item3 = s5[s5.find("3. **Which login.**"):s5.find("4. **Log in.**")]
    check("R7 Station 5: right after the app, the owner batch imports founder_login into his own app, publishes, "
          "and reads it back", "scopes --for chief" in item3 and "Batch import" in item3 and "publish" in item3
          and "--check-app" in item3, "said", item3[-400:] or "no item 3")
    item5 = s5[s5.find("5. **Verify by reading.**"):s5.find("### Step 10.5")]
    check("R7 Station 5 item 5 names the three causes and --not-granted",
          all(w in item5 for w in ("the app has not enabled it", "cannot be granted", "the login has not been granted",
                                   "--not-granted")), "said", item5[:300])


# [R8]

def r8(fx, schema, reg):
    rule = schema.get("scope_check") or {}
    cases = rule.get("cases") or []
    bad = []
    for c in cases:
        try:
            extra, missing = reg.scope_check(schema, c["for"], reg.case_export(schema, c))
        except Exception as exc:  # noqa: BLE001
            bad.append("%s: %s" % (c["why"][:40], exc))
            continue
        if extra != c["extra"] or missing != c["missing"]:
            bad.append("%s: extra %s missing %s" % (c["why"][:50], extra, missing))
    check("R8 the schema's scope_check cases (the list both halves run): %d cases" % len(cases),
          len(cases) >= 12 and not bad, "all", "; ".join(bad) or "no cases")
    with tempfile.TemporaryDirectory() as d:
        def run_check(kind, export, name):
            path = os.path.join(d, name)
            with open(path, "w") as fh:
                fh.write(export if isinstance(export, str) else json.dumps(export))
            return fx.reg("scopes", "--for", kind, "--check", path)
        if (ROUND2 / "s0-gate-export-before.json").exists():
            before = json.loads((ROUND2 / "s0-gate-export-before.json").read_text())
            after = json.loads((ROUND2 / "s0-gate-export-after.json").read_text())
            code, out = run_check("gate", before, "gate-before.json")
            extras = [x.strip() for line in out.splitlines() if line.startswith("EXTRA tenant:")
                      for x in line.split(":", 1)[1].split(",")]
            check("R8 round 2's Gate Export before the hand removal: 27 extra tenant scopes, each named; FAIL with a "
                  "Next", code == 1 and len(extras) == 27 and "im:message:send_multi_users" in extras
                  and "Next:" in out and "Remove" in out, "27 named", "exit %s, %d: %s" % (code, len(extras), out[-400:]))
            code, out = run_check("gate", after, "gate-after.json")
            check("R8 round 2's Gate Export after: since Plan Q14 it FAILs on im:message.group_msg alone (offline_access "
                  "tolerated, no extra)", code == 1 and "MISSING tenant: im:message.group_msg" in out and "EXTRA" not in out,
                  "group_msg MISSING", "exit %s: %s" % (code, out[-300:]))
            for kind, name in (("support", "s0-support-export-before.json"), ("support", "s0-support-export-after.json")):
                code, out = run_check(kind, json.loads((ROUND2 / name).read_text()), name)
                want = 1 if "before" in name else 0
                check("R8 round 2's %s: exit %d" % (name, want), code == want, out.splitlines()[0][:80] if out else "",
                      "exit %s: %s" % (code, out[-300:]))
        else:
            check("R8 round 2's recorded Exports are readable", False, "", "no %s" % ROUND2)
        code, out = run_check("auditor", "not json", "bad.json")
        check("R8 a file that is not an Export stops plainly with how to get one", code == 2 and "Export" in out,
              "exit 2", out[-300:])
    code, out = fx.reg("--profile", "acme", "scopes", "--for", "chief", "--check-app",
                       FAKE_APP_SCOPES="drive:drive wiki:wiki contact:contact.base:readonly")
    check("R8 --check-app reads the Chief's own app with `lark-cli auth scopes` and names drive:drive:readonly",
          code == 1 and "MISSING user: drive:drive:readonly" in out, "named", "exit %s: %s" % (code, out[-300:]))
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "aud.json")
        # Pre-release docs pass: the Auditor's list no longer holds drive:drive:readonly (it reads no sharing), so the
        # cos writer's case runs on the Lead app's list, which still asks for it (user side).
        aud = reg.case_export(schema, {"for": "hod", "add": {"user": ["drive:drive"]},
                                       "drop": {"user": ["drive:drive:readonly"]}})
        with open(path, "w") as fh:
            json.dump(aud, fh)
        code, out = fx.reg("scopes", "--for", "lead", "--check", path)
    check("R8 a broader scope held instead of the listed one is named both ways, and said (cos writer's case)",
          code == 1 and "EXTRA user: drive:drive" in out and "MISSING user: drive:drive:readonly" in out
          and "instead of drive:drive:readonly" in out, "said", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("--profile", "acme", "scopes", "--for", "gate", "--check-app")
    check("R8 --check-app refuses a bot's app (no profile): paste its Export", code == 2 and "--check" in out,
          "refused", out[-300:])
    code, out = fx.reg("scopes", "--for", "gate")
    check("R8 `scopes --for` tells the owner Batch import only adds, then Export, Remove, --check",
          code == 0 and "only adds" in out and "Export" in out and "--check" in out, "said", out[-400:])
    gate_doc, join = text("references/add-a-gate-bot.md"), text("references/join-a-company.md")
    check("R8 route 19 (add-a-gate-bot.md): import, then the Export, remove what is not listed, publish, paste back, "
          "`scopes --for gate --check`", "and nothing else" not in gate_doc and "Export" in gate_doc
          and "Remove" in gate_doc and "scopes --for gate --check" in gate_doc, "said", "not said")
    check("R8 join Part 1: the Lead app's Export compared with `scopes --for lead --check`",
          "scopes --for lead --check" in join and "Export" in join and "nothing else, and save" not in join,
          "said", "not said")


# [R9]

def r9(fx, schema, ids):
    rule = (schema.get("line_grammar") or {}).get("gate_free_plan") or {}
    check("R9 the free-plan rule is data: starter and unknown wait for creates, reads, changes, shows",
          rule.get("plans") == ["starter", "unknown"] and set(rule.get("waits", [])) == {"creates", "reads", "changes", "shows"}
          and set(rule.get("offers", [])) == {"answers", "suggests", "reports"} and rule.get("why"), "data", str(rule)[:200])
    base = ["register-machine", "--state", fx.state, "--name", "Free gate", "--kind", "Gate bot", "--what", "x",
            "--key-account", "y", "--machine", "Office Mac mini", "--chat", "oc_free01"]
    mt = lambda: [v for v in fx.lark()["bases"][fx.st()["registry_base"]["token"]]["tables"][fx.st()["tables"]["machine"]]
                  ["records"].values() if v.get("Name") == "Free gate"]
    code, out = fx.reg(*base, "--actions", "answers\ncreates Orders\nreports", "--plan", "starter")
    check("R9 on starter a record line is refused with the free-plan sentence, and nothing is written",
          code == 2 and rule.get("why", "@") in out and "creates Orders" in out and not mt(), "refused",
          "exit %s: %s" % (code, out[-500:]))
    code, out = fx.reg(*base, "--actions", "answers\nshows Orders (Open orders)")
    check("R9 a plan not given reads as unknown: refused, and it says to pass --plan pro if the plan is Pro",
          code == 2 and "--plan pro" in out and not mt(), "refused", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.reg(*base, "--actions", "answers\nsuggests\nreports", "--plan", "starter")
    check("R9 on starter answers, suggests and reports are registered", code == 0 and len(mt()) == 1,
          "written", "exit %s: %s" % (code, out[-400:]))
    fx.org("stamp-gate-table", "--state", fx.state, "--table-id", ids["Orders"])
    code, out = fx.reg(*base, "--actions", "answers\nsuggests\nreports\ncreates Orders\nreads Orders", "--plan", "pro")
    rows = mt()
    check("R9 on Pro \"add the record lines\" updates the same row with the whole menu",
          code == 0 and len(rows) == 1 and "creates Orders" in rows[0].get("Actions", "") and "updated" in out,
          "updated", "exit %s: %s %s" % (code, out[-300:], rows))
    doc = text("references/add-a-gate-bot.md")
    check("R9 route 19 reads lark_plan, offers only what works on starter, says the sentence, and passes --plan",
          "lark_plan:" in doc and "add the record lines" in doc and rule.get("why", "@") in doc and "--plan <lark_plan>" in doc,
          "said", "not said")


# [R13]

def r13(fx):
    code, out = fx.reg("time-zone", "--state", fx.state, "--set", "Asia/Kuala_Lumpur")
    check("R13 time-zone sets and reads the Operations Base too: all three read back",
          code == 0 and re.search(r"Operations\s+Asia/Kuala_Lumpur", out)
          and "all three Bases read back Asia/Kuala_Lumpur" in out,
          "three", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.reg("time-zone", "--state", fx.state)
    check("R13 time-zone without --set reads all three", code == 0 and out.count("Asia/Kuala_Lumpur") == 3,
          "read", out[-300:])
    go = text("references/go-organization.md")
    o3 = go[go.find("### Step O3"):go.find("### Step O4")]
    check("R13 O3 sets the Operations Base to the company's zone and reads it back", "time-zone --state" in o3
          and "--set <lark_time_zone>" in o3 and "all three Bases read back" in o3, "said", o3[:300])
    code, out = fx.org("request-raise", "--state", fx.state, "--kind", "New table", "--request", "Need a stock table")
    st = fx.st()
    rows = fx.rows(st["operations_base"]["token"], st["operations_tables"]["requests"])
    new = [r for r in rows if r.get("Request") == "Need a stock table"]
    raised = new[0].get("Raised at") if new else None
    check("R13 request-raise writes Raised at as epoch milliseconds, never local wall-clock text (R2-F8)",
          code == 0 and isinstance(raised, int) and raised > 1_700_000_000_000, repr(raised),
          "exit %s, %r: %s" % (code, raised, out[-300:]))
    if new:
        code, out = fx.org("request-close", "--state", fx.state, "--id", new[0]["_id"], "--status", "Done",
                           "--outcome", "Made")
        rows = fx.rows(st["operations_base"]["token"], st["operations_tables"]["requests"])
        closed = [r for r in rows if r["_id"] == new[0]["_id"]][0].get("Closed at")
        check("R13 request-close writes Closed at as epoch milliseconds", code == 0 and isinstance(closed, int),
              repr(closed), "exit %s, %r: %s" % (code, closed, out[-300:]))
    org = load(REG_DIR / "org.py", "org_r3")
    import datetime
    iso = "2026-11-19T15:19:48.000+00:00"
    want = datetime.datetime.fromisoformat(iso).astimezone().strftime("%Y-%m-%d %H:%M")
    check("R13 a time read back, as epoch ms or as Lark's ISO text with its offset, shows on this computer's clock",
          hasattr(org, "_time_text") and org._time_text(iso) == want and org._time_text(1763565588000) ==
          datetime.datetime.fromtimestamp(1763565588).strftime("%Y-%m-%d %H:%M"), want, "not so")


# [Q14] catch-up on (round 3 addendum)

def q14(fx, schema):
    gate = schema.get("gate_bot_scopes") or {}
    g = "im:message.group_msg"
    check("Q14 the Gate app's list holds im:message.group_msg and its never list does not",
          g in (gate.get("app") or []) and g not in (gate.get("never") or []), "on the app, off never",
          "app %s, never %s" % (g in (gate.get("app") or []), g in (gate.get("never") or [])))
    about = gate.get("about", "")
    check("Q14 the about text cites Plan Q14 and says what the code keeps (only what @ it or replies to it, no text, "
          "no sender, 24 hours)", "Catch-up is on" in about and "Q14" in gate.get("plan", "") and "@ it or reply to it" in about
          and "no text and no sender" in about and "24 hours" in about and g in (gate.get("calls") or {}),
          "said", about[-300:])
    stale = re.compile(r"never (all|every) group message|receives? only (the )?messages that @|never holds group_msg|"
                       r"group messages that @ the bot only", re.I)
    found = [k for k, v in gate.items() if isinstance(v, str) and stale.search(v)]
    check("Q14 no Gate scope text still says the app never gets every group message", not found, "none", str(found))
    code, out = fx.reg("scopes", "--for", "gate")
    check("Q14 `scopes --for gate` lists group_msg and tells the owner, in one plain sentence, that the app reads the "
          "whole group and the bot keeps only what @ it", code == 0 and '"%s"' % g in out
          and "can read every message in its group" in out and "keeps only the messages that @ it" in out,
          "said", out[-400:])
    doc = text("references/add-a-gate-bot.md")
    check("Q14 route 19 says it to the owner once", "can read every message in its group" in doc,
          "said", "not said")


# [R2-F11]

def f11(fx):
    code, out = fx.reg("scopes", "--for", "auditor")
    bot = [line for line in out.splitlines() if line.startswith("Turn Bot on")]
    check("F11 `scopes --for auditor`: the Bot line ends with one full stop (round 2 printed '..')",
          code == 0 and bot and bot[0].endswith(".") and not bot[0].endswith(".."), bot[0][-40:] if bot else "",
          bot[0][-60:] if bot else out[-300:])


def house_style():
    bad = []
    for rel in LOGIN_FILES:
        for i, line in enumerate(text(rel).splitlines(), 1):
            if "—" in line or " -- " in line:
                bad.append("%s:%d" % (rel, i))
    check("house style: no em dash or double dash in the files touched", not bad, "none", ", ".join(bad[:8]))


def main():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    reg = reg_module()
    r5_static(schema, reg)
    house_style()
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        try:
            ids = setup(fx)
            code, out = fx.org("add-operations", "--state", fx.state)
            assert code == 0, out
            r5_runtime(fx, schema)
            r7(fx, schema)
            if reg is not None and hasattr(reg, "scope_check"):
                r8(fx, schema, reg)
            else:
                check("R8 registry.scope_check exists", False, "", "no scope_check")
            r9(fx, schema, ids)
            r13(fx)
            f11(fx)
            q14(fx, schema)
        except AssertionError as exc:
            failures.append(("setup against the fake", str(exc)[-600:]))
        except Exception as exc:  # noqa: BLE001  (a crash on an older tree is a failure, not a pass)
            failures.append(("the suite ran to its end", "%s: %s" % (type(exc).__name__, exc)))
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
    print("Green means each round 2 finding of the msb half holds against fakes built from the live replies; "
          "the live round 3 run is the only proof an owner can follow the files.")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
