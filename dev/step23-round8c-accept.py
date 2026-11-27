#!/usr/bin/env python3
"""
step23-round8c-accept.py: the msb half of HCOS round 8c, the backup's words after the round 8b live run,
against the fakes (no network, no Lark).

Round 8b's live run (ACCEPTED 17 of 17) found the backup blames Lark when lark-cli cannot start (node not on
PATH: "env: node: No such file or directory", then "run ... again once Lark answers"), a scope Next that says
"then publish" where the free tenant removed the scope at once, and a BACKED UP line silent on the scope check.

WHAT IT CHECKS
    M1  T1 lark-cli that cannot start: a fake that exits 127 with `env: node: No such file or directory`, a
        real `#!/usr/bin/env <missing program>` script, a first line naming an interpreter that is not there,
        a lark-cli that is not there and one that cannot be run. Each says "lark-cli could not start on this
        computer: <its words>", exit 6, a Next naming the fix, never "once Lark answers" nor "Lark did not
        give", tried once. prepare-schedule, which starts nothing, keeps its exit 2 refusal.
        T2 a real Lark error (lark-cli answers, with JSON or plain words): the same words as before, exit 3.
        T3 MSB_BACKUP_RERUN set: every Next of a failed run that reruns the backup (and last-run.json, status,
        verify) says that line and no bare `backup.py run`; unset: today's `sudo -u <user> -H python3 ...`
        line, and on a person's own computer the plain command.
    M2  T4 the scope refusal says "each row's Remove (and publish a new version if the console asks for one)";
        the 99991672 Next and the schema's scope_check say the same; "then publish" is gone.
    M3  T5 the BACKED UP line carries the scope sentence, checked or not checked, in the words `status` prints
        after "Scopes:"; a person's own login has none.

    $ python3 dev/step23-round8c-accept.py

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
KIT_RERUN = "sudo /Library/BreakthroughCompanyOS/fixed/bcos-fixed restart 'Backup'"
NODE_WORDS = "env: node: No such file or directory"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


R8 = load(REPO / "dev" / "step23-round8-accept.py", "round8_for_8c")
BA = R8.BA
SCHEMA = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))
FIVE = R8.FIVE.split(",")
ME = pwd.getpwuid(os.geteuid()).pw_name


def own(granted=(), pending=(), user=(), **more):
    return R8.own(granted, pending, user, **more)


def clean(env):
    """The environment without the kit's rerun line (so 'unset' is unset, whatever the shell holds)."""
    e = dict(env)
    e.pop("MSB_BACKUP_RERUN", None)
    return e


def kit(env):
    return dict(env, MSB_BACKUP_RERUN=KIT_RERUN)


def write_exec(path, text):
    Path(path).write_text(text)
    os.chmod(path, 0o755)
    return path


# The fake the ruling names: lark-cli's own `#!/usr/bin/env node` failing on a PATH without node, as round 8b
# saw it (out/s4-backup-a.txt), counted so a retry would show.
NODE_FAKE = r"""#!%(python)s
import os, sys
with open(%(count)r, "a") as fh:
    fh.write(" ".join(sys.argv[1:3]) + "\n")
sys.stderr.write("env: node: No such file or directory\n")
sys.exit(127)
"""

# lark-cli answering, but refusing: Lark's JSON (code and message), or plain words with exit 1.
LARK_JSON_ERROR = r"""#!%(python)s
import json, sys
print(json.dumps({"ok": False, "error": {"code": 1254040, "message": "base not found", "type": "api_error"}}))
sys.exit(1)
"""
LARK_PLAIN_ERROR = r"""#!%(python)s
import sys
sys.stderr.write("Error: request failed: connection reset by peer\n")
sys.exit(1)
"""


def app_env(tmp, url, name, rows=(("Order", "Source", True, 3, 2),)):
    env, state, ids, cfg, local, off = R8.app_setup(os.path.join(tmp, name), url, list(rows))
    return clean(env), state, cfg, local, off, env["R8_TMP"]


def set_bin(cfg, path):
    conf = json.loads(Path(cfg).read_text())
    Path(cfg).write_text(json.dumps(dict(conf, lark_bin=path)))
    return conf["lark_bin"]


def nxt_of(out):
    return out.split("Next:")[1].strip() if "Next:" in out else ""


def m1(tmp):
    """T1, T2: lark-cli that did not start is this computer's, never Lark's."""
    url, seen, httpd = BA.token_server()
    try:
        env, state, cfg, local, off, rt = app_env(tmp, url, "m1")
        count = os.path.join(rt, "node-fake-calls")
        node_fake = write_exec(os.path.join(rt, "node-fake"), NODE_FAKE % {"python": sys.executable, "count": count})
        good = set_bin(cfg, node_fake)
        e = dict(env, FAKE_OWN_SCOPES=own(FIVE))
        rerun_plain = "`sudo -u %s -H python3 %s run --config %s`" % (ME, BACKUP.resolve(), cfg)

        for label, ee, rerun in (("MSB_BACKUP_RERUN unset", e, rerun_plain),
                                 ("MSB_BACKUP_RERUN set", kit(e), "`%s`" % KIT_RERUN)):
            Path(count).write_text("")
            code, out = BA.run(["run", "--config", cfg], ee, rt)
            nx = nxt_of(out)
            tries = Path(count).read_text().splitlines()
            check("T1 a lark-cli that exits 127 with '%s' (%s): 'lark-cli could not start on this computer: <its "
                  "words>', exit 6, never 'once Lark answers' nor 'Lark did not give', tried once" % (NODE_WORDS, label),
                  code == 6 and "FAILED: lark-cli could not start on this computer: %s; nothing reached Lark." % NODE_WORDS
                  in out and "once Lark answers" not in out and "Lark did not give" not in out and len(tries) == 1,
                  "said", "exit %s, %d tries: %s" % (code, len(tries), out[-500:]))
            check("T1 its Next names the fix (%s): node's folder on PATH, and the rerun %s" % (
                label, "the way this computer runs it" if "set" == label.split()[-1] else "line as today"),
                  "put node's folder on PATH" in nx and "`command -v node`" in nx and rerun in nx
                  and (("the way this computer runs it" in nx and "backup.py run" not in nx)
                       if label.endswith(" set") else ("sudo -u %s -H python3" % ME in nx and KIT_RERUN not in nx)),
                  nx, "Next: %r" % nx)
            lr = BA.last_run(local)
            code2, out2 = BA.run(["status", "--config", cfg], ee, rt)
            check("T1 last-run.json and status carry the same words and Next (%s)" % label,
                  lr.get("result") == "failed" and NODE_WORDS in (lr.get("message") or "")
                  and lr.get("next") == nx and code2 == 1 and ("Next: " + nx) in out2
                  and "Lark did not give" not in out2, "same", "last %s, status %s: %s" % (
                      {k: lr.get(k) for k in ("message", "next")}, code2, out2[-300:]))

        # a real `#!/usr/bin/env <program>` whose program is not on PATH: env's own words, the program named
        real_env = write_exec(os.path.join(rt, "env-fake"), "#!/usr/bin/env zz-hcos-no-such-node\nprint('never')\n")
        set_bin(cfg, real_env)
        code, out = BA.run(["run", "--config", cfg], e, rt)
        check("T1 a real `#!/usr/bin/env zz-hcos-no-such-node` script: env's own words, exit 6, the Next names that "
              "program's folder",
              code == 6 and "lark-cli could not start on this computer: " in out
              and "zz-hcos-no-such-node: No such file or directory" in out
              and "put zz-hcos-no-such-node's folder on PATH" in nxt_of(out) and "once Lark answers" not in out,
              "said", "exit %s: %s" % (code, out[-400:]))

        # a first line naming an interpreter path that is not there: the system cannot start it at all
        abs_fake = write_exec(os.path.join(rt, "abs-fake"), "#!/nonexistent/zz-hcos/bin/node\nprint('never')\n")
        set_bin(cfg, abs_fake)
        code, out = BA.run(["run", "--config", cfg], e, rt)
        check("T1 a first line naming /nonexistent/zz-hcos/bin/node: could not start, exit 6, names it, and the Next "
              "is configure with a lark-cli that runs",
              code == 6 and "lark-cli could not start on this computer: %s names /nonexistent/zz-hcos/bin/node on "
              "its first line, which is not there" % abs_fake in out and "configure" in nxt_of(out)
              and "once Lark answers" not in out, "said", "exit %s: %s" % (code, out[-400:]))

        # a lark-cli that is not there, and one that cannot be run
        gone = os.path.join(rt, "gone", "lark-cli")
        set_bin(cfg, gone)
        code, out = BA.run(["run", "--config", cfg], e, rt)
        check("T1 a lark-cli that is not there: 'lark-cli could not start on this computer: <path> is not there', "
              "exit 6, the Next is configure --lark-bin (with the app's identity), never 'once Lark answers'",
              code == 6 and "FAILED: lark-cli could not start on this computer: %s is not there" % gone in out
              and "run configure again with --lark-bin" in nxt_of(out) and "--app-id cli_TEST" in nxt_of(out)
              and "once Lark answers" not in out and "Lark did not give" not in out,
              "said", "exit %s: %s" % (code, out[-400:]))
        noexec = os.path.join(rt, "noexec-lark-cli")
        Path(noexec).write_text("#!/bin/sh\necho never\n")
        os.chmod(noexec, 0o644)
        set_bin(cfg, noexec)
        code, out = BA.run(["run", "--config", cfg], e, rt)
        check("T1 a lark-cli that cannot be run (not executable): could not start, exit 6",
              code == 6 and "lark-cli could not start on this computer: %s is there but cannot be run" % noexec in out,
              "said", "exit %s: %s" % (code, out[-300:]))
        code, out = BA.run(["prepare-schedule", "--config", cfg, "--home", os.path.join(rt, "home")], e, rt)
        check("T1 prepare-schedule, which starts nothing, keeps its config refusal: exit 2, its old words",
              code == 2 and "the lark-cli the backup was given, %s, is there but cannot be run" % noexec in out
              and "could not start on this computer" not in out, "as before", "exit %s: %s" % (code, out[-300:]))

        # T2 a real Lark error: lark-cli started and answered
        for label, text, said in (("Lark's JSON error", LARK_JSON_ERROR, "base not found"),
                                  ("plain words, exit 1", LARK_PLAIN_ERROR, "connection reset by peer")):
            fake = write_exec(os.path.join(rt, "lark-error-%d" % len(said)), text % {"python": sys.executable})
            set_bin(cfg, fake)
            code, out = BA.run(["run", "--config", cfg], e, rt)
            check("T2 a real Lark error (%s): the words as before, 'Lark did not give the backup what it asked for', "
                  "exit 3, 'once Lark answers'" % label,
                  code == 3 and "FAILED: Lark did not give the backup what it asked for: " in out and said in out
                  and "run %s again once Lark answers: it is safe to repeat." % rerun_plain in out
                  and "could not start" not in out, "as before", "exit %s: %s" % (code, out[-400:]))
        set_bin(cfg, good)
    finally:
        httpd.shutdown()

    # a person's own computer: the same words, the plain rerun, and a scheduled run names prepare-schedule
    t = os.path.join(tmp, "m1p")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 2, 1)])
    env = clean(env)
    count = os.path.join(t, "node-fake-calls")
    node_fake = write_exec(os.path.join(t, "node-fake"), NODE_FAKE % {"python": sys.executable, "count": count})
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=node_fake)
    code, out = BA.run(["run", "--config", cfg], env, t)
    nx = nxt_of(out)
    check("T1 on a person's own computer: the same words, exit 6, the plain rerun line (no sudo)",
          code == 6 and "lark-cli could not start on this computer: %s" % NODE_WORDS in out
          and "`python3 %s run --config %s`" % (BACKUP.resolve(), cfg) in nx and "sudo" not in nx
          and "prepare-schedule" not in nx, nx, "exit %s: %s" % (code, out[-400:]))
    # A scheduled run refuses this clone (it lives under ~/Documents), so its Next is read from the function.
    bk = load(BACKUP, "backup_8c_m1")
    old = os.environ.pop("MSB_BACKUP_RERUN", None)
    try:
        stop = bk.no_start_stop({"scheduled_run": True}, bk.LarkNoStart(NODE_WORDS, "node", True), "`X run --scheduled`")
    finally:
        if old is not None:
            os.environ["MSB_BACKUP_RERUN"] = old
    check("T1 a scheduled run that could not start lark-cli: its Next says the PATH comes from the plist and names "
          "prepare-schedule", stop.code == 6 and "run prepare-schedule again" in stop.nxt
          and "`X run --scheduled` again" in stop.nxt, stop.nxt, "%s: %s" % (stop.code, stop.nxt))


RERUN = re.compile(r"`([^`]*backup\.py run[^`]*)`")


def m3_rerun(tmp):
    """T3: every Next that reruns the backup uses MSB_BACKUP_RERUN when it is set."""
    seen_set, seen_unset = [], []
    url, seen, httpd = BA.token_server()
    try:
        for mode, wrap_env, store in (("set", kit, seen_set), ("unset", lambda x: x, seen_unset)):
            env, state, cfg, local, off, rt = app_env(tmp, url, "m3-%s" % mode)
            e = wrap_env(dict(env, FAKE_OWN_SCOPES=own(FIVE)))
            count = os.path.join(rt, "node-fake-calls")
            node_fake = write_exec(os.path.join(rt, "node-fake"),
                                   NODE_FAKE % {"python": sys.executable, "count": count})
            json_err = write_exec(os.path.join(rt, "lark-json-error"), LARK_JSON_ERROR % {"python": sys.executable})
            tok = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])[0]
            good = json.loads(Path(cfg).read_text())["lark_bin"]
            cache = os.path.join(os.path.dirname(cfg), ".backup-app-token.json")
            cases = [("a local copy that does not read back", {"MSB_BACKUP_TEST_FAULT": "local-corrupt"}, None),
                     ("an off-machine copy that does not read back", {"MSB_BACKUP_TEST_FAULT": "offsite-corrupt"}, None),
                     ("a Lark call that never answers", {"FAKE_DL_FAIL": tok}, None),
                     ("a 403", {"FAKE_DL_REFUSE": json.dumps({tok: "403"})}, None),
                     ("a 99991672", {"FAKE_DL_REFUSE": json.dumps({tok: "99991672"})}, None),
                     ("a write scope held", {"FAKE_OWN_SCOPES": own(FIVE + ["base:record:update"])}, None),
                     ("no key for the app", {"FAKE_NO_KEY": "1"}, "nokey"),
                     ("lark-cli could not start", {}, node_fake),
                     ("a real Lark error", {}, json_err)]
            for label, extra, how in cases:
                if how == "nokey" and os.path.exists(cache):
                    os.remove(cache)
                set_bin(cfg, how if how and how != "nokey" else good)
                code, out = BA.run(["run", "--config", cfg], dict(e, **extra), rt)
                lr = BA.last_run(local)
                code2, out2 = BA.run(["status", "--config", cfg], e, rt)
                code3, out3 = BA.run(["verify", "--config", cfg], e, rt)
                store.append((label, code, nxt_of(out), lr.get("next") or "", nxt_of(out2), out3))
            set_bin(cfg, good)
    finally:
        httpd.shutdown()

    want = "`%s`" % KIT_RERUN
    bad = [(label, code, nx[:160]) for label, code, nx, lrn, st, ve in seen_set
           if code == 0 or want not in nx or RERUN.search(nx) or "run the backup again" in nx
           or "run it again" in nx or lrn != nx or want not in st or want not in ve]
    check("T3 MSB_BACKUP_RERUN set: each of %d failed runs' Next reruns with `%s` (never a bare backup.py run nor "
          "'run the backup again'), and last-run.json, status and verify say the same" % (len(seen_set), KIT_RERUN),
          len(seen_set) == 9 and not bad, "%d runs" % len(seen_set), "bad: %s" % bad[:3])
    plain = "sudo -u %s -H python3 " % ME
    bad = []
    for label, code, nx, lrn, st, ve in seen_unset:
        lines = RERUN.findall(nx)
        ok = code != 0 and KIT_RERUN not in nx and KIT_RERUN not in st and lrn == nx
        if label in ("a write scope held", "no key for the app"):
            ok = ok and "run the backup again" in nx and not lines  # today's words, unchanged
        else:
            ok = ok and lines and all(c.startswith(plain) for c in lines)
        if not ok:
            bad.append((label, code, nx[:200]))
    check("T3 MSB_BACKUP_RERUN unset: the same %d runs keep today's line (`sudo -u %s -H python3 ...`, or 'run "
          "the backup again' where it said that)" % (len(seen_unset), ME),
          len(seen_unset) == 9 and not bad, "as today", "bad: %s" % bad[:3])

    # the paths no fake reaches (an interrupted run, an unexpected error, the attachment index): through one word
    src = BACKUP.read_text(encoding="utf-8")
    stray = [m.start() for m in re.finditer(r"run (the backup|it) again(?=[.\";])", src)]  # a Next's own end
    allowed = [m.start() for m in re.finditer(r'rerun_words\("run it again"\)|plain="run the backup again"', src)]
    stray = [i for i in stray if not any(a <= i < a + 40 for a in allowed)]
    check("T3 backup.py says 'run the backup again' or 'run it again' only through rerun_words, so the paths no "
          "fake reaches say MSB_BACKUP_RERUN too", not stray,
          "none stray", "at %s: %s" % (stray[:3], [src[i - 60:i + 30] for i in stray[:2]]))
    bk = load(BACKUP, "backup_8c")
    old = os.environ.get("MSB_BACKUP_RERUN")
    try:
        os.environ["MSB_BACKUP_RERUN"] = KIT_RERUN
        said_set = (bk.rerun_words("run it again"), bk.app_key_next({"keychain_service": "s", "keychain_account": "a"}))
        os.environ.pop("MSB_BACKUP_RERUN")
        said_unset = (bk.rerun_words("run it again"), bk.app_key_next({"keychain_service": "s", "keychain_account": "a"}))
    finally:
        if old is not None:
            os.environ["MSB_BACKUP_RERUN"] = old
        else:
            os.environ.pop("MSB_BACKUP_RERUN", None)
    check("T3 rerun_words and the key Next, set and unset", said_set[0] == "run %s" % want
          and said_set[1].endswith("then run %s" % want) and said_unset == ("run it again", said_unset[1])
          and said_unset[1].endswith("then run the backup again"), str(said_set), "%s / %s" % (said_set, said_unset))

    # a person's own computer, nothing set: the plain command, no sudo
    t = os.path.join(tmp, "m3p")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 3, 2)])
    env = clean(env)
    wrap = R8.write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    outs = [BA.run(["run", "--config", cfg], dict(env, MSB_BACKUP_TEST_FAULT=f), t)[1]
            for f in ("local-corrupt", "offsite-corrupt")]
    lines = [c for o in outs for c in RERUN.findall(o)]
    check("T3 a person's own computer, MSB_BACKUP_RERUN unset: the plain `python3 .../backup.py run` (%d lines)"
          % len(lines), len(lines) >= 2 and all(c.startswith("python3 ") for c in lines), "plain", str(lines[:3]))


def m2_m3(tmp):
    """T4 the scope Next's words; T5 the BACKED UP line names the scopes."""
    url, seen, httpd = BA.token_server()
    try:
        env, state, cfg, local, off, rt = app_env(tmp, url, "m45")
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(FIVE + ["base:record:update"])), rt)
        check("T4 the scope refusal's Next: each row's Remove (and publish a new version if the console asks for "
              "one), never 'then publish'",
              code == 2 and "Next: the backup app holds base:record:update, which can write; remove it in the developer "
              "console, the app > Permissions & Scopes, each row's Remove (and publish a new version if the console "
              "asks for one), then run the backup again." in out and "then publish" not in out,
              "said", "exit %s: %s" % (code, out[-400:]))
        tok = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])[0]
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(FIVE),
                                                          FAKE_DL_REFUSE=json.dumps({tok: "99991672"})), rt)
        check("T4 the 99991672 Next (add the download scope) says the same publish rule",
              code == 3 and "add it in the developer console, the app > Permissions & Scopes (and publish a new "
              "version if the console asks for one;" in out, "said", "exit %s: %s" % (code, out[-400:]))

        # T5 checked
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(FIVE)), rt)
        line = next((x for x in out.splitlines() if x.startswith("BACKED UP: ")), "")
        code2, out2 = BA.run(["status", "--config", cfg], env, rt)
        st = next((x[len("Scopes: "):] for x in out2.splitlines() if x.startswith("Scopes: ")), None)
        check("T5 BACKED UP, scopes checked: the line ends with the sentence status prints after 'Scopes:'",
              code == 0 and st == "scopes checked: the app holds all of its 5 read scopes and nothing else"
              and line.endswith("both read back; %s." % st), line[-120:], "exit %s, line %r, status %r" % (
                  code, line[-200:], st))
        # T5 not checked
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=json.dumps({"raw": {"scopes": []}})), rt)
        line = next((x for x in out.splitlines() if x.startswith("BACKED UP: ")), "")
        code2, out2 = BA.run(["status", "--config", cfg], env, rt)
        st = next((x[len("Scopes: "):] for x in out2.splitlines() if x.startswith("Scopes: ")), None)
        check("T5 BACKED UP, scopes not checked: the line ends with 'scopes not checked: <why>', the words status "
              "prints, once", code == 0 and st == "scopes not checked: Lark's answer listed no scopes"
              and line.endswith("both read back; %s." % st) and line.count("scopes not checked") == 1,
              line[-120:], "exit %s, line %r, status %r" % (code, line[-200:], st))
    finally:
        httpd.shutdown()
    t = os.path.join(tmp, "m45p")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 2, 1)])
    wrap = R8.write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, clean(env), state, lark_bin=wrap)
    code, out = BA.run(["run", "--config", cfg], clean(env), t)
    line = next((x for x in out.splitlines() if x.startswith("BACKED UP: ")), "")
    check("T5 a person's own login: no scope words on BACKED UP (there was no check)",
          code == 0 and line.endswith("both read back.") and "scopes" not in line, line[-80:], out[-300:])

    src = BACKUP.read_text(encoding="utf-8")
    about = (SCHEMA.get("scope_check") or {}).get("about", "")
    check("T4 'then publish' is gone from backup.py, and the schema's scope_check publishes only if the console asks",
          "then publish" not in src and "removes every scope not on the list, publishes," not in about
          and "publishes a new version if the console asks for one" in about, "reworded", about[:300])


def house_style():
    """The prose this round wrote: no em dash, no double dash, no spaced hyphen as a separator."""
    bk = BACKUP.read_text(encoding="utf-8")
    pieces = [("this suite", Path(__file__).read_text(encoding="utf-8").split('"""')[1]),
              ("backup.py round 8c constants", bk.split("EXIT_OK, EXIT_MISMATCH")[1].split("class Stop(")[0]),
              ("backup.py lark_bin_stop", bk.split("def lark_bin_stop(")[1].split("# [app identity")[0]),
              ("backup.py check_own_scopes", bk.split("def check_own_scopes(")[1].split("def backup(")[0]),
              ("backup.py refusal_next", bk.split("def refusal_next(")[1].split("def fetch_attachments(")[0]),
              ("backup README", (MSB / "scripts" / "backup" / "README.md").read_text(encoding="utf-8")),
              ("schema scope_check", json.dumps(SCHEMA.get("scope_check") or {}, ensure_ascii=False))]
    bad = [name for name, text in pieces
           if "—" in text or re.search(r"[A-Za-z,.)] -- [A-Za-z(]", text) or re.search(r"[a-z,)] - [a-z(]", text)]
    check("house style: no em dash, double dash or spaced hyphen in the prose this round wrote", not bad, "clean", str(bad))


def main():
    tmp = tempfile.mkdtemp(prefix="r8c-accept-")
    try:
        BA.DLFAKE = BA.write_dl_wrapper(tmp)
        for part in (m1, m3_rerun, m2_m3, lambda _t: house_style()):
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
