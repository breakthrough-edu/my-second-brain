#!/usr/bin/env python3
"""
step23-round8b-accept.py: the msb half of HCOS round 8b, Plan Q17 as changed in round 8b:
the backup app asks Lark for its own scopes the way it can, against the fakes (no network, no Lark).

Round 8's live run found the nightly scope check (R35) never ran: `lark-cli auth scopes` refuses credentials
passed in from outside, and it only ever names user scopes. The fake here answers the new call the way master's
live answer did (recorded on a test app of a real tenant).

WHAT IT CHECKS
    M1  `backup.py run`, as the backup app, first sends `api GET /open-apis/application/v6/scopes --as bot`
        (never `auth`). Only tenant entries are the app's own; grant_status 1 is granted, any other requested.
        T1 the live answer's five granted: checked, scopes_checked true, the run goes on.
        T2 the five plus base:record:update granted: refused before any base call, exit 2.
        T3 an extra with grant_status 2: refused, the Next says it waits for approval and is withdrawn.
        T4 an empty list, no `scopes`, a 99991672 answer, no answer: each "scopes not checked: <why>",
           scopes_checked false, the run goes on.
        T5 Lark's own offline_access (tolerated): no refusal.
        T6 the argv: exactly api GET /open-apis/application/v6/scopes plus --as bot, never auth.
    M2  T7 the words that claimed the old check (org.py's SHARE comment and WHY_NEVER, the schema's
        backup_scopes.about, both READMEs, backup.py's docstring) say the new route.
    M3  T7 a file refused with 403 on the company computer: the Next's rerun line runs as the backup's own user
        (`sudo -u <user> -H`, from the config's run_as or the user the run runs as), the share-to-app line does not.
        T8 (master, after the report) every company-computer line that names a rerun does the same: configure's
        first run line, every Next of a run, status, verify and last-run.json; a person's own computer has none.
        T9 (master, after the addendum) a missing lark-cli's configure line carries the app's identity flags on the
        company computer, so following it keeps the app's config; on a person's own computer it is as before.

    $ python3 dev/step23-round8b-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import importlib.util
import json
import os
import pwd
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
BACKUP = MSB / "scripts" / "backup" / "backup.py"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


R8 = load(REPO / "dev" / "step23-round8-accept.py", "round8_for_8b")
BA = R8.BA
SCHEMA = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))
FIVE = R8.FIVE.split(",")
ARGV = ["api", "GET", "/open-apis/application/v6/scopes"]

# The live answer, recorded on a test app of a real tenant (no ids in it), copied whole.
LIVE = {"ok": True, "identity": "bot", "data": {"scopes": [
    {"grant_status": 1, "scope_name": "base:field:read", "scope_type": "tenant"},
    {"grant_status": 1, "scope_name": "base:record:read", "scope_type": "tenant"},
    {"grant_status": 1, "scope_name": "base:record:retrieve", "scope_type": "tenant"},
    {"grant_status": 1, "scope_name": "base:table:read", "scope_type": "tenant"},
    {"grant_status": 1, "scope_name": "docs:document.media:download", "scope_type": "tenant"}]}}


def live_answer():
    """The live answer from the notes folder (MSB_ACCEPT_NOTES) when it is there, else the copy above; the two must agree."""
    p = Path(os.environ.get("MSB_ACCEPT_NOTES") or REPO / "dev" / "MSB_ACCEPT_NOTES-not-set").expanduser() / \
        "hcos-round8b-scopes-endpoint-live.json"
    try:
        got = json.loads(p.read_text())
    except (OSError, ValueError):
        return LIVE, "the copy in this suite"
    return got, "the notes folder's file" if got == LIVE else "the notes folder's file (differs from the copy!)"


def own(granted=(), pending=(), user=(), **more):
    return R8.own(granted, pending, user, **more)


def calls_of(env):
    path = env["FAKE_APP_CALLS"]
    return [json.loads(x) for x in Path(path).read_text().splitlines()] if os.path.exists(path) else []


def m1(tmp):
    url, seen, httpd = BA.token_server()
    try:
        env, state, ids, cfg, local, off = R8.app_setup(os.path.join(tmp, "m1"), url,
                                                        [("Order", "Source", True, 3, 1)])
        rt = env["R8_TMP"]

        def go(spec, **extra):
            Path(env["FAKE_APP_CALLS"]).write_text("")
            code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=spec, **extra), rt)
            stamps = BA.backups(local)
            return code, out, BA.last_run(local), R8.manifest(local, stamps[-1] if stamps else None), calls_of(env)

        # T1 the live answer, exactly.
        live, where = live_answer()
        code, out, lr, m, calls = go(json.dumps({"raw": live["data"]}))
        check("T1 the live answer's five granted (%s): checked, scopes_checked true in last-run.json and the "
              "manifest, the run goes on" % where,
              live == LIVE and code == 0 and "BACKED UP:" in out and "scopes not checked" not in out
              and lr.get("scopes") == "scopes checked: the app holds all of its 5 read scopes and nothing else"
              and lr.get("scopes_checked") is True and m.get("scopes_checked") is True
              and m.get("scopes") == lr.get("scopes"),
              "checked: %s" % lr.get("scopes"), "exit %s, last %s, manifest %s: %s" % (
                  code, {k: lr.get(k) for k in ("scopes", "scopes_checked")}, m.get("scopes_checked"), out[-300:]))
        code, out, lr, m, calls = go(own(FIVE, user=["drive:drive"]))
        check("T1 an entry that is not a tenant scope is recorded in the manifest and never judged",
              code == 0 and lr.get("scopes_checked") is True
              and m.get("scopes_not_tenant") == ["drive:drive (user, grant_status 1)"],
              "recorded", "exit %s, %s: %s" % (code, m.get("scopes_not_tenant"), out[-300:]))
        code, out, lr, m, calls = go(own(FIVE[:4]))
        check("T1 fewer than five granted: the run goes on, and the sentence names the one missing",
              code == 0 and "BACKED UP:" in out and lr.get("scopes_checked") is True
              and lr.get("scopes") == "scopes checked: the app holds 4 of its 5 read scopes and nothing else; "
              "missing: docs:document.media:download", "named", "exit %s, %s" % (code, lr.get("scopes")))

        # T2 a write scope granted.
        before = BA.backups(local)
        code, out, lr, m, calls = go(own(FIVE + ["base:record:update"]))
        check("T2 the five plus base:record:update granted: refused before any base call (the fake saw only the "
              "scope list), exit 2, the existing words and Next, scopes_checked false",
              code == 2 and [c["args"][:3] for c in calls] == [ARGV]
              and "FAILED: the backup refused to run: its app cli_TEST holds base:record:update, outside its 5 read "
              "scopes (backup_scopes). Nothing was read." in out
              and "Next: the backup app holds base:record:update, which can write; remove it in the developer "
              "console, the app > Permissions & Scopes, each row's Remove (and publish a new version if the console "
              "asks for one), then run the backup again." in out  # round 8c, M2
              and BA.backups(local) == before and lr.get("result") == "failed" and lr.get("scopes_checked") is False,
              "refused first", "exit %s, calls %s, last %s: %s" % (
                  code, [c["args"][:3] for c in calls], lr.get("scopes_checked"), out[-400:]))

        # T3 an extra only requested.
        code, out, lr, m, calls = go(own(FIVE, pending=["base:record:update"]))
        check("T3 an extra with grant_status 2: refused before any base call, exit 2, the Next says it waits for "
              "approval and must be withdrawn in the console",
              code == 2 and [c["args"][:3] for c in calls] == [ARGV]
              and "has requested base:record:update, waiting for approval," in out
              and "Next: the backup app has requested base:record:update, which is waiting for approval" in out
              and "withdraw the request in the developer console" in out and lr.get("scopes_checked") is False,
              "refused", "exit %s: %s" % (code, out[-400:]))
        code, out, lr, m, calls = go(own(FIVE, pending=["base:field:read"]))
        check("T3 a scope of the five still waiting for approval is not an extra: the run goes on",
              code == 0 and "BACKED UP:" in out and lr.get("scopes_checked") is True, "ran",
              "exit %s: %s" % (code, out[-300:]))

        # T4 a check that did not happen.
        for label, spec, why in (
                ("an empty list", json.dumps({"raw": {"scopes": []}}), "Lark's answer listed no scopes"),
                ("no `scopes` in the answer", json.dumps({"raw": {"items": []}}), "Lark's answer held no scope list"),
                ("an entry without scope_name", json.dumps({"raw": {"scopes": [{"scope_type": "tenant",
                                                                                "grant_status": 1}]}}),
                 "an entry without a scope_name"),
                ("a 99991672 answer", "refused", "Lark code 99991672"),
                ("Lark's whole body with a code", json.dumps({"code": 99991672}),
                 "Lark refused the app's scope list (Lark code 99991672)"),
                ("no answer (nothing printed)", "silent", "lark-cli api GET refused"),
                ("not set up", "", "fake: the scope list is not set up")):
            code, out, lr, m, calls = go(spec)
            code2, out2 = BA.run(["status", "--config", cfg], env, rt)
            check("T4 %s: 'scopes not checked: <why>' on the result line, status and the manifest, scopes_checked "
                  "false, the run goes on" % label,
                  code == 0 and "BACKED UP:" in out and ("scopes not checked: " in out.split("BACKED UP:")[1])
                  and why in out and lr.get("scopes", "").startswith("scopes not checked: ")
                  and lr.get("scopes_checked") is False and m.get("scopes_checked") is False
                  and (m.get("scopes") or "").startswith("scopes not checked: ")
                  and "Scopes: scopes not checked: " in out2 and code2 == 0,
                  "not checked: %s" % lr.get("scopes"), "exit %s/%s, last %s: %s" % (
                      code, code2, {k: lr.get(k) for k in ("scopes", "scopes_checked")}, out[-300:]))
        conf = json.loads(Path(cfg).read_text())
        Path(cfg).write_text(json.dumps(dict(conf, lark_timeout=3)))
        try:
            code, out, lr, m, calls = go("hang")
        finally:
            Path(cfg).write_text(json.dumps(conf))
        check("T4 no answer within the time limit: not checked, the run goes on",
              code == 0 and "BACKED UP:" in out and "did not answer within 3 seconds" in lr.get("scopes", "")
              and lr.get("scopes_checked") is False, "not checked: %s" % lr.get("scopes"),
              "exit %s, %s: %s" % (code, lr.get("scopes"), out[-300:]))

        # T5 Lark's own scope, tolerated.
        code, out, lr, m, calls = go(own(FIVE + ["offline_access"]))
        check("T5 offline_access (tolerated) present: no refusal, checked",
              code == 0 and "BACKED UP:" in out and lr.get("scopes_checked") is True, "ran",
              "exit %s: %s" % (code, out[-300:]))

        # T6 the argv.
        code, out, lr, m, calls = go(own(FIVE))
        first = calls[0] if calls else {}
        check("T6 the first call is exactly `api GET /open-apis/application/v6/scopes --as bot`, as the app (its "
              "token, the empty config folder, no profile), and no call is `auth`",
              first.get("args") == ARGV + ["--as", "bot"] and first.get("token") and first.get("app") == "cli_TEST"
              and first.get("config_dir") and not any(c["args"][:1] == ["auth"] for c in calls),
              "%s" % first.get("args"), "calls %s" % [c["args"] for c in calls][:3])
        src = BACKUP.read_text(encoding="utf-8")
        body = src.split("def own_scopes(self):")[1].split("def record_page(")[0]
        check("T6 own_scopes calls through registry.Lark.api and the run (no subprocess of its own), never `auth`",
              'self.api("GET", path)' in body and "subprocess" not in body
              and '"auth"' not in body, "through run", body[-400:])
    finally:
        httpd.shutdown()

    # A person's own login: no check, no scopes_checked.
    t2 = os.path.join(tmp, "m1p")
    os.makedirs(t2)
    env, state, ids = BA.build_fake(t2, [("Order", "Source", True, 2, 1)])
    wrap = R8.write_wrapper(t2, BA.DLFAKE)
    cfg, local, off = BA.configure(t2, dict(env), state, lark_bin=wrap)
    env = dict(env, FAKE_CALL_LOG=os.path.join(t2, "log"))
    code, out = BA.run(["run", "--config", cfg], env, t2)
    check("T6 a person's own login (end of day): no scope list asked, no scopes_checked written",
          code == 0 and "application/v6/scopes" not in Path(env["FAKE_CALL_LOG"]).read_text()
          and "scopes_checked" not in BA.last_run(local), "as before", "exit %s: %s" % (code, out[-300:]))


def m3(tmp):
    url, seen, httpd = BA.token_server()
    try:
        for label, run_as, want in (("the user the run runs as", None, pwd.getpwuid(os.geteuid()).pw_name),
                                    ("the config's run_as", "_zzbackupbot", "_zzbackupbot")):
            t = os.path.join(tmp, "m3-%s" % (run_as or "me"))
            env, state, ids, cfg, local, off = R8.app_setup(t, url, [("Order", "Source", True, 3, 2)])
            if run_as:
                conf = json.loads(Path(cfg).read_text())
                code, out = BA.run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite",
                                    off, "--lark-bin", conf["lark_bin"], "--app-id", "cli_TEST",
                                    "--keychain-account", "backup-test", "--security-bin", conf["security_bin"],
                                    "--token-url", url, "--run-as", run_as], env, env["R8_TMP"])
                assert code == 0, out
            toks = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])
            code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(FIVE),
                                                              FAKE_DL_REFUSE=json.dumps({toks[0]: "403"})), env["R8_TMP"])
            nxt = out.split("Next:")[1] if "Next:" in out else ""
            rerun = "`sudo -u %s -H python3 %s run --config %s`" % (want, BACKUP.resolve(), cfg)
            check("T7 M3 a 403 on the company computer (%s): the rerun line runs as that user, the share-to-app "
                  "line (the Chief's own machine) does not" % label,
                  code == 3 and "INCOMPLETE" in out and rerun in nxt and "`python3 org.py" in nxt
                  and "sudo -u %s -H python3 org.py" % want not in nxt and nxt.count("sudo") == 1,
                  "said", "exit %s: %s" % (code, out[-500:]))
            code2, out2 = BA.run(["status", "--config", cfg], env, env["R8_TMP"])
            check("T7 M3 status passes that same Next through (%s)" % label, rerun in out2, "same",
                  out2[-400:])
    finally:
        httpd.shutdown()
    # A person's own computer: no sudo.
    t = os.path.join(tmp, "m3p")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 3, 2)])
    wrap = R8.write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    toks = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])
    code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_DL_REFUSE=json.dumps({toks[0]: "403"})), t)
    check("T7 M3 a 403 on a person's own computer: no sudo in the Next",
          code == 3 and "Next:" in out and "sudo" not in out.split("Next:")[1], "none", out[-300:])
    src = BACKUP.read_text(encoding="utf-8")
    check("T7 M3 no bot user name is written into backup.py", "_bcosbot" not in src, "none", "found _bcosbot")


RERUN = re.compile(r"`([^`]*backup\.py run[^`]*)`")


def m4(tmp):
    """Every company-computer line that names a rerun of the backup runs it as the backup's own user."""
    me = pwd.getpwuid(os.geteuid()).pw_name
    url, seen, httpd = BA.token_server()
    try:
        outs = []
        env, state, ids, cfg, local, off = R8.app_setup(os.path.join(tmp, "m4"), url, [("Order", "Source", True, 3, 2)])
        rt = env["R8_TMP"]
        conf = json.loads(Path(cfg).read_text())
        e = dict(env, FAKE_OWN_SCOPES=own(FIVE), MSB_BACKUP_RETRY_SLEEP="0,0")
        code, out = BA.run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                            "--lark-bin", conf["lark_bin"], "--app-id", "cli_TEST", "--keychain-account",
                            "backup-test", "--security-bin", conf["security_bin"], "--token-url", url], e, rt)
        outs.append(("configure", out))
        for verb in ("status", "verify"):
            outs.append(("%s before any run" % verb, BA.run([verb, "--config", cfg], e, rt)[1]))
        tok = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])[0]
        for label, extra in (("a local copy that does not read back", {"MSB_BACKUP_TEST_FAULT": "local-corrupt"}),
                             ("an off-machine copy that does not read back", {"MSB_BACKUP_TEST_FAULT": "offsite-corrupt"}),
                             ("a Lark call that never answers", {"FAKE_DL_FAIL": tok}),
                             ("a 403", {"FAKE_DL_REFUSE": json.dumps({tok: "403"})})):
            outs.append(("run: " + label, BA.run(["run", "--config", cfg], dict(e, **extra), rt)[1]))
            for verb in ("status", "verify"):
                outs.append(("%s after %s" % (verb, label), BA.run([verb, "--config", cfg], e, rt)[1]))
            outs.append(("last-run.json next after " + label, BA.last_run(local).get("next") or ""))
    finally:
        httpd.shutdown()
    lines = [(where, c) for where, text in outs for c in RERUN.findall(text)]
    bare = [(where, c) for where, c in lines if not c.startswith("sudo -u %s -H python3 " % me)]
    named = sorted({where.split(":")[0].split(" after")[0].split(" before")[0] for where, c in lines})
    check("T8 no company-computer line prints a bare `python3 .../backup.py run`: every rerun line runs as the "
          "backup's own user (configure, run, status, verify and last-run.json; %d lines seen)" % len(lines),
          len(lines) >= 12 and not bare and {"configure", "run", "status", "verify"} <= set(named),
          "%d lines, all sudo -u %s -H, from %s" % (len(lines), me, named),
          "%d lines from %s; bare: %s" % (len(lines), named, bare[:4]))

    # The same paths on a person's own computer: no sudo anywhere.
    t = os.path.join(tmp, "m4p")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 3, 2)])
    wrap = R8.write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    pouts = [BA.run(["status", "--config", cfg], env, t)[1], BA.run(["verify", "--config", cfg], env, t)[1]]
    for f in ("local-corrupt", "offsite-corrupt"):
        pouts.append(BA.run(["run", "--config", cfg], dict(env, MSB_BACKUP_TEST_FAULT=f), t)[1])
        pouts.append(BA.run(["status", "--config", cfg], env, t)[1])
    plines = [c for text in pouts for c in RERUN.findall(text)]
    check("T8 on a person's own computer the same rerun lines carry no sudo (%d lines seen)" % len(plines),
          len(plines) >= 4 and not any("sudo" in c for c in plines), "none", str(plines[:4]))


def follow_configure(out, real_bin, env, cwd, extra=()):
    """Run the configure command a lark-cli Next printed, with the placeholder replaced by a real path."""
    import shlex
    # the placeholder holds backticks of its own, so the command runs up to it
    line = (re.findall(r"`([^`]*backup\.py configure [^`]*?--lark-bin <the path `command -v lark-cli` prints>)`",
                       out) or [""])[0]
    line = line.replace("<the path `command -v lark-cli` prints>", real_bin)
    argv = shlex.split(line)
    if "configure" not in argv:
        return line, 99, "no configure command in: " + out[-300:]
    code, said = BA.run(argv[argv.index("configure"):] + list(extra), env, cwd)
    return line, code, said


def m5(tmp):
    """lark_bin_stop's configure line keeps the run's identity (master, after the addendum)."""
    url, seen, httpd = BA.token_server()
    try:
        env, state, ids, cfg, local, off = R8.app_setup(os.path.join(tmp, "m5"), url, [("Order", "Source", True, 2, 1)])
        rt = env["R8_TMP"]
        conf = json.loads(Path(cfg).read_text())
        code, out = BA.run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                            "--lark-bin", conf["lark_bin"], "--app-id", "cli_TEST", "--keychain-account",
                            "backup-test", "--security-bin", conf["security_bin"], "--token-url", url,
                            "--run-as", "_zzbackupbot"], env, rt)
        assert code == 0, out
        conf = json.loads(Path(cfg).read_text())
        Path(cfg).write_text(json.dumps(dict(conf, lark_bin=os.path.join(rt, "gone", "lark-cli"))))
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(FIVE)), rt)
        line, fcode, said = follow_configure(out, conf["lark_bin"], env, rt, ("--config", cfg, "--token-url", url))
        after = json.loads(Path(cfg).read_text()) if os.path.exists(cfg) else {}
        check("T9 a missing lark-cli on the company computer: the configure line carries --app-id, --keychain-account, "
              "--security-bin and --run-as, and following it keeps the app's config (never a person's login)",
              code == 6 and "--app-id cli_TEST" in line and "--keychain-account backup-test" in line
              and "--security-bin %s" % conf["security_bin"] in line and "--run-as _zzbackupbot" in line
              and "--profile" not in line and fcode == 0 and after.get("identity") == "app"
              and after.get("app_id") == "cli_TEST" and after.get("keychain_account") == "backup-test"
              and after.get("security_bin") == conf["security_bin"] and after.get("run_as") == "_zzbackupbot"
              and not after.get("profile") and after.get("lark_bin") == conf["lark_bin"],
              line, "exit %s, line %r, configure exit %s, config %s: %s" % (
                  code, line, fcode, {k: after.get(k) for k in ("identity", "app_id", "profile", "run_as")},
                  said[-200:]))
    finally:
        httpd.shutdown()

    t = os.path.join(tmp, "m5p")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 2, 1)])
    wrap = R8.write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    conf = json.loads(Path(cfg).read_text())
    Path(cfg).write_text(json.dumps(dict(conf, lark_bin=os.path.join(t, "gone", "lark-cli"))))
    code, out = BA.run(["run", "--config", cfg], env, t)
    line, fcode, said = follow_configure(out, wrap, env, t, ("--config", cfg))
    after = json.loads(Path(cfg).read_text())
    check("T9 a missing lark-cli on a person's own computer: the configure line is as before (no app flags), and "
          "following it keeps a login config",
          code == 6 and line and "--app-id" not in line and "--keychain-account" not in line
          and "--run-as" not in line and fcode == 0 and after.get("identity") != "app" and not after.get("app_id"),
          line, "exit %s, line %r, configure exit %s: %s" % (code, line, fcode, said[-200:]))


def m2():
    org_src = (REG_DIR / "org.py").read_text(encoding="utf-8")
    comment = org_src.split("# [sharing a company machine")[1].split("SHARE = {")[0]
    org = R8.load(REG_DIR / "org.py", "org_r8b")
    why = org.WHY_NEVER.get("Backup", "")
    about = (SCHEMA.get("backup_scopes") or {}).get("about", "")
    reg_readme = (REG_DIR / "README.md").read_text(encoding="utf-8")
    bk_readme = (MSB / "scripts" / "backup" / "README.md").read_text(encoding="utf-8")
    bk_doc = BACKUP.read_text(encoding="utf-8").split("VERBS")[0]
    new = "asks Lark for its own scope list each night"
    for name, text in (("org.py's SHARE comment", comment), ("org.py WHY_NEVER['Backup']", why),
                       ("the schema's backup_scopes.about", about)):
        check("T7 M2 %s says the new route and no longer the old check" % name,
              new in text.replace("\n# ", " ") and "refuses with any extra" in text.replace("\n# ", " ")
              and "not checked" in text and "alarmed" in text and "checks them before every run" not in text
              and "lark-cli auth scopes" not in text, "reworded", text[:400])
    check("T7 M2 the registry README no longer says backup.py checks the scopes before every run",
          "`backup.py` checks them before every run" not in reg_readme and new in reg_readme, "reworded",
          reg_readme[:200])
    step4 = bk_readme.split("\n4. ")[1].split("\n5. ")[0]
    check("T7 M2 the backup README's step 4 names the new call, scopes_checked and the not-checked alarm, and the "
          "old route only as what round 8 found",
          "api GET /open-apis/application/v6/scopes" in step4 and "scopes_checked" in step4
          and "waiting for approval" in step4 and "it reads its own app's scopes with `lark-cli auth scopes`" not in step4,
          "reworded", step4[:300])
    check("T7 M2 backup.py's docstring says the new route",
          "application/v6/scopes" in bk_doc and "(`lark-cli auth scopes`)" not in bk_doc, "reworded", bk_doc[-600:])


def house_style():
    """The prose this round wrote: no em dash, no double dash, no spaced hyphen as a separator."""
    org = (REG_DIR / "org.py").read_text(encoding="utf-8")
    bk = BACKUP.read_text(encoding="utf-8")
    pieces = [("this suite", Path(__file__).read_text(encoding="utf-8").split('"""')[1]),
              ("org.py SHARE comment and WHY_NEVER", org.split("# [sharing a company machine")[1].split("def verb_share_to_app")[0]),
              ("backup.py docstring", bk.split("VERBS")[0]),
              ("backup.py own_scopes", bk.split("def own_scopes_code(")[1].split("def record_page(")[0]),
              ("backup.py again_cmd and run_as", bk.split("def again_cmd(")[1].split("def verb_run(")[0]),
              ("backup.py lark_bin_stop", bk.split("def lark_bin_stop(")[1].split("return Stop(")[0]),
              ("backup.py configure's first run line", bk.split("first = [me(), \"run\"")[1].split("# Said once, here")[0]),
              ("backup.py check_own_scopes", bk.split("def check_own_scopes(")[1].split("def backup(")[0]),
              ("registry README", (REG_DIR / "README.md").read_text(encoding="utf-8")),
              ("backup README", (MSB / "scripts" / "backup" / "README.md").read_text(encoding="utf-8")),
              ("schema backup_scopes", json.dumps(SCHEMA.get("backup_scopes") or {}, ensure_ascii=False))]
    bad = [name for name, text in pieces
           if "—" in text or re.search(r"[A-Za-z,.)] -- [A-Za-z(]", text) or re.search(r"[a-z,)] - [a-z(]", text)]
    check("house style: no em dash, double dash or spaced hyphen in the prose this round wrote", not bad, "clean", str(bad))


def main():
    tmp = tempfile.mkdtemp(prefix="r8b-accept-")
    try:
        BA.DLFAKE = BA.write_dl_wrapper(tmp)
        for part in (m1, m3, m4, m5, lambda _t: m2(), lambda _t: house_style()):
            try:
                part(tmp)
            except Exception as exc:  # a part that cannot run is a failure, never a pass
                import traceback
                failures.append((getattr(part, "__name__", "part"), "the part stopped: %s: %s\n%s" % (
                    type(exc).__name__, exc, traceback.format_exc()[-800:])))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, detail in passes:
        print("PASS %s: %s" % (name, detail))
    for name, detail in failures:
        print("FAIL %s: %s" % (name, detail))
    print("%d checks, %d passed, %d failed" % (len(passes) + len(failures), len(passes), len(failures)))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
