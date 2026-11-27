#!/usr/bin/env python3
"""
step23-round8-accept.py: the msb half of HCOS round 8 (R33 to R38): what round C and the attach check found,
plus Plan Q17 (the backup's attachments), against the fakes (no network, no Lark).

WHAT IT CHECKS
    R33  org.py share-to-app --kind Backup gives view on the registry and full_access on the Data Hub. A share
         wider than its plan is refused on every Base, in org.py and in registry.py's Pipe and Watcher shares
         (view < edit < full_access), and never "shrunk" with +member-add. A share the fake reports unchanged
         after +member-add fails the read-back, perm for perm.
    R34  registry-schema.json holds heartbeat_scopes and backup_scopes (Bot on, with 1063001 as the reason),
         registered in scope_check.lists; `registry.py scopes --for heartbeat|backup` prints them, and
         --check compares an Export with them.
    R35  backup.py, as the backup app, asks Lark for its own scopes before it reads anything (since round 8b,
         `api GET /open-apis/application/v6/scopes`, Plan Q17 as changed 2026-11-23): a scope outside
         backup_scopes refuses the run; a check that cannot run says "scopes not checked: <why>" on the result
         line, in status and in the manifest; exactly the five passes. dev/step23-round8b-accept.py holds the rest.
    R36  a file Lark refuses no longer stops the run: every row and every other file is kept in both copies,
         the manifest says INCOMPLETE and lists each refused file; the run is FAILED (exit 3); verify does not
         pass it; the 20-hour skip does not skip the run after it; the next run fetches only what is still
         missing; three refusals in a row with the same 403 or 99991672 stop the fetching; each Next names
         the real cause.
    R37  every place msb makes a Base: the next Lark call after +base-create is the lock (permission.public
         patch), then its read-back, before any other step touches the Base.
    C-F16 (R45, msb's half) `registry.py check` gives each problem it names its own Next: round C's three
         (no Sharing Sweeps table, Registry Info without 'Lark plan', the plan empty) and the others it can name.
    Q8   registry-schema.json's Machine Health text follows Q8's re-ruling: usage from the bots' own
         rate_limit_event, no usage user; get_usage kept as a retired option; Usage read at is the event's time.
    R38  every sharing read is `drive +permission-get-setting`, which lark-cli 1.0.97 sends to
         GET /open-apis/drive/v2/permissions/<token>/public (its --dry-run, recorded in the report);
         sharing_read still raises when copy_entity is missing.

    $ python3 dev/step23-round8-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
BACKUP = MSB / "scripts" / "backup" / "backup.py"
NTH = REPO / "dev" / "fixtures" / "registry" / "nth-fail-lark-cli.py"
ORG_FAKE = REPO / "dev" / "fixtures" / "org" / "fake-lark-cli.py"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept_r8")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup
BA = load(REPO / "dev" / "backup-accept.py", "backup_accept_r8")
SCHEMA = json.loads((REG_DIR / "registry-schema.json").read_text(encoding="utf-8"))
KEYS = ("registry_base", "operations_base", "data_hub_base", "intake_base")


def members(fx, key, app):
    st = fx.st()
    if key not in st:
        return None
    return (fx.lark()["bases"][st[key]["token"]].get("members") or {}).get(app)


def grant(fx, key, app, perm):
    """Share a Base to an app behind the script's back, as a hand in Lark would."""
    fx.fake("drive", "+member-add", "--token", fx.st()[key]["token"], "--type", "bitable", "--member-type", "appid",
            "--member-id", app, "--perm", perm, "--yes")


def holds(fx, app):
    return {k: members(fx, k, app) for k in KEYS}


# [R33] the Backup gets full_access on the Data Hub; a share wider than its plan is refused everywhere

def r33(tmp):
    fx = Fx(os.path.join(tmp, "r33"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    code, out = fx.reg("add-intake", "--state", fx.state)
    assert code == 0, out

    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback80", "--kind", "Backup")
    check("R33 the Backup ends at full_access on the Data Hub and view on the registry and Operations (pre-release: "
          "Requests backed up), nothing else",
          code == 0 and holds(fx, "cli_zzback80") == {"registry_base": "view", "operations_base": "view",
                                                       "data_hub_base": "full_access", "intake_base": None},
          "view, full_access", "exit %s %s: %s" % (code, holds(fx, "cli_zzback80"), out[-400:]))
    check("R33 its last line says why full access, and never 'never full access'",
          "ZZ Co Data Hub full_access" in out and "full access on ZZ Co Data Hub only, so it can download under the "
          "download lock;" in out and "cannot write" in out and "never full access" not in out,
          "said", out[-400:])
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback80", "--kind", "Backup")
    check("R33 run again: both already there and read back the same",
          code == 0 and "the app already has view" in out and "the app already has full_access" in out
          and holds(fx, "cli_zzback80")["data_hub_base"] == "full_access", "same", out[-300:])

    grant(fx, "data_hub_base", "cli_zzback81", "view")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback81", "--kind", "Backup")
    check("R33 a Backup app at view on the Data Hub (round 7's share) is raised to full_access and read back",
          code == 0 and holds(fx, "cli_zzback81")["data_hub_base"] == "full_access"
          and "shared to cli_zzback81 as full_access" in out, "raised", "exit %s %s: %s" % (
              code, holds(fx, "cli_zzback81"), out[-300:]))

    grant(fx, "registry_base", "cli_zzback82", "edit")
    before = holds(fx, "cli_zzback82")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback82", "--kind", "Backup")
    check("R33 an app at edit where the plan says view (Backup, registry) is refused, nothing shared",
          code == 2 and "REFUSED, nothing was shared" in out and "as edit, more than view" in out
          and holds(fx, "cli_zzback82") == before and "remove the app cli_zzback82 (or lower it)" in out,
          "refused", "exit %s %s: %s" % (code, holds(fx, "cli_zzback82"), out[-400:]))

    grant(fx, "operations_base", "cli_zzgate83", "full_access")
    before = holds(fx, "cli_zzgate83")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzgate83", "--kind", "Gate bot")
    check("R33 an app at full_access where the plan says edit (Gate bot, Operations) is refused, nothing shared",
          code == 2 and "as full_access, more than edit" in out and holds(fx, "cli_zzgate83") == before,
          "refused", "exit %s %s: %s" % (code, holds(fx, "cli_zzgate83"), out[-400:]))
    grant(fx, "operations_base", "cli_zzbeat84", "full_access")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzbeat84", "--kind", "Heartbeat")
    check("R33 the same for a Heartbeat app at full_access on Operations", code == 2 and "more than edit" in out
          and members(fx, "operations_base", "cli_zzbeat84") == "full_access", "refused", out[-300:])

    # registry.py's own two shares (a Pipe; a Watcher)
    grant(fx, "data_hub_base", "cli_zzpipe85", "full_access")
    code, out = fx.reg("share-to-app", "--state", fx.state, "--app-id", "cli_zzpipe85", "--kind", "Pipe")
    check("R33 registry.py: a Pipe app at full_access on the Data Hub (plan edit) is refused, nothing shared",
          code == 2 and "more than edit" in out and holds(fx, "cli_zzpipe85")["registry_base"] is None
          and members(fx, "data_hub_base", "cli_zzpipe85") == "full_access", "refused",
          "exit %s %s: %s" % (code, holds(fx, "cli_zzpipe85"), out[-400:]))
    grant(fx, "registry_base", "cli_zzpipe86", "edit")
    code, out = fx.reg("share-to-app", "--state", fx.state, "--app-id", "cli_zzpipe86", "--kind", "Pipe")
    check("R33 registry.py: a Pipe app at edit on the registry (plan view) is refused",
          code == 2 and "as edit, more than view" in out and members(fx, "data_hub_base", "cli_zzpipe86") is None,
          "refused", "exit %s: %s" % (code, out[-300:]))
    grant(fx, "intake_base", "cli_zzwatch87", "full_access")
    code, out = fx.reg("share-to-app", "--state", fx.state, "--app-id", "cli_zzwatch87", "--kind", "Watcher")
    check("R33 registry.py: a Watcher app at full_access on the Intake Base (plan edit) is refused",
          code == 2 and "more than edit" in out and members(fx, "registry_base", "cli_zzwatch87") is None,
          "refused", "exit %s: %s" % (code, out[-300:]))

    # Lark's own rule modelled: +member-add answers ok to a lower perm and changes nothing (attach check, finding 1).
    grant(fx, "data_hub_base", "cli_zzpipe88", "full_access")
    code, out = fx.reg("share-to-app", "--state", fx.state, "--app-id", "cli_zzpipe88", "--kind", "Pipe",
                       FAKE_MEMBER_ADD_NO_DOWNGRADE="1")
    check("R33 never shrunk: with Lark's create-only-raises rule, the refusal comes before any +member-add",
          code == 2 and "REFUSED, nothing was shared" in out and "': shared to cli_zzpipe88" not in out
          and holds(fx, "cli_zzpipe88") == {"registry_base": None, "operations_base": None,
                                            "data_hub_base": "full_access", "intake_base": None},
          "refused before any write", "exit %s %s: %s" % (code, holds(fx, "cli_zzpipe88"), out[-400:]))

    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback89", "--kind", "Backup",
                       FAKE_IGNORE_MEMBER_ADD="1")
    check("R33 a share the fake reports unchanged after +member-add fails the read-back, naming the perm",
          code == 1 and "should be full_access" in out and "should be view" in out, "read-back failed",
          "exit %s: %s" % (code, out[-400:]))
    grant(fx, "data_hub_base", "cli_zzback90", "edit")
    code, out = fx.org("share-to-app", "--state", fx.state, "--app-id", "cli_zzback90", "--kind", "Backup",
                       FAKE_MEMBER_ADD_NO_DOWNGRADE="1", FAKE_IGNORE_MEMBER_ADD="1")
    check("R33 read back exactly: an edit share that +member-add did not raise reads 'edit', and fails",
          code == 1 and "reads ['edit'] for cli_zzback90, should be full_access" in out, "exact",
          "exit %s: %s" % (code, out[-400:]))

    org = load(REG_DIR / "org.py", "org_r8")
    check("R33 SHARE['Backup'] is as ruled", org.SHARE.get("Backup") == (("registry_base", "view"), ("operations_base", "view"),
                                                                         ("data_hub_base", "full_access")),
          "registry view, Data Hub full_access", str(org.SHARE.get("Backup")))
    why = org.WHY_NEVER.get("Backup", "")
    src = (REG_DIR / "org.py").read_text(encoding="utf-8")
    comment = src.split("SHARE = {")[0].rsplit("# [sharing", 1)[-1]
    check("R33 WHY_NEVER and the comment above SHARE say why: full access to download (U31), and it cannot write "
          "because its app holds only read scopes (R34, R35)",
          "full access" in why and "download" in why and "cannot write" in why and "read scopes" in why
          and "download lock" in comment and "403" in comment and "backup_scopes" in comment and "refuses with any extra" in comment,
          "said", why)
    reg = load(REG_DIR / "registry.py", "registry_r8")
    check("R33 the perms are ordered view < edit < full_access", reg.PERM_RANK["view"] < reg.PERM_RANK["edit"]
          < reg.PERM_RANK["full_access"], "ordered", str(getattr(reg, "PERM_RANK", None)))
    readme = (REG_DIR / "README.md").read_text(encoding="utf-8")
    check("R33 the registry README says the Backup gets full_access on the Data Hub and why",
          "`full_access` on the Data Hub" in readme and "never tries to lower it" in readme, "said", "not said")


# [R34] the heartbeat's and the backup's scope lists

def r34(tmp):
    hb, bk = SCHEMA.get("heartbeat_scopes") or {}, SCHEMA.get("backup_scopes") or {}
    check("R34 heartbeat_scopes: the six base scopes round C used, plus base:app:read",
          hb.get("app") == ["base:table:read", "base:field:read", "base:record:read", "base:record:retrieve",
                            "base:record:create", "base:record:update", "base:app:read"]
          and hb.get("events") == [], "seven", str(hb.get("app")))
    check("R34 backup_scopes: exactly the five read scopes of Q17",
          bk.get("app") == ["base:table:read", "base:field:read", "base:record:read", "base:record:retrieve",
                            "docs:document.media:download"] and bk.get("events") == [], "five", str(bk.get("app")))
    for name, b in (("heartbeat_scopes", hb), ("backup_scopes", bk)):
        check("R34 %s says in words that Bot is on, because without Bot the share is refused (1063001)" % name,
              b.get("bot_capability") is True and "1063001" in (b.get("bot_capability_why") or "")
              and "Bot on" in (b.get("about") or ""), "said", str(b)[:200])
    lists = (SCHEMA.get("scope_check") or {}).get("lists") or {}
    check("R34 both are registered in scope_check.lists under heartbeat and backup",
          lists.get("heartbeat") == "heartbeat_scopes" and lists.get("backup") == "backup_scopes", "registered",
          str(lists))
    writes = [x for x in bk.get("app") or [] if re.search(r":(create|update|delete|write|write_only|manage)\b", x)]
    check("R34 nothing on the backup's list can write", not writes, "none", str(writes))

    reg_py = REG_DIR / "registry.py"
    for which, want in (("heartbeat", hb.get("app")), ("backup", bk.get("app"))):
        proc = subprocess.run([sys.executable, str(reg_py), "scopes", "--for", which], capture_output=True, text=True)
        try:
            got = json.loads(proc.stdout)["scopes"]
        except (ValueError, KeyError):
            got = None
        check("R34 `registry.py scopes --for %s` prints the list as the console's batch import, and says to turn "
              "Bot on" % which, proc.returncode == 0 and got == {"tenant": want, "user": []}
              and "Turn Bot on" in proc.stderr and "1063001" in proc.stderr, "printed",
              "exit %s: %s %s" % (proc.returncode, proc.stdout[-200:], proc.stderr[-200:]))
    exp = os.path.join(tmp, "backup-export.json")
    Path(exp).write_text(json.dumps({"scopes": {"tenant": list(bk.get("app") or []) + ["base:record:update"],
                                                "user": []}}))
    proc = subprocess.run([sys.executable, str(reg_py), "scopes", "--for", "backup", "--check", exp],
                          capture_output=True, text=True)
    check("R34 `scopes --for backup --check` names a write scope on the backup app as EXTRA",
          proc.returncode == 1 and "EXTRA tenant: base:record:update" in proc.stdout, "EXTRA",
          "exit %s: %s" % (proc.returncode, proc.stdout[-300:]))
    Path(exp).write_text(json.dumps({"scopes": {"tenant": list(bk.get("app") or []), "user": []}}))
    proc = subprocess.run([sys.executable, str(reg_py), "scopes", "--for", "backup", "--check", exp],
                          capture_output=True, text=True)
    check("R34 `scopes --for backup --check` passes exactly the five", proc.returncode == 0 and "PASS" in proc.stdout,
          "PASS", "exit %s: %s" % (proc.returncode, proc.stdout[-300:]))
    reg = load(reg_py, "registry_r8b")
    cases = [c for c in SCHEMA["scope_check"]["cases"] if c["for"] in ("heartbeat", "backup")]
    bad = []
    for c in cases:
        extra, missing = reg.scope_check(SCHEMA, c["for"], reg.case_export(SCHEMA, c))
        if extra != c["extra"] or missing != c["missing"]:
            bad.append("%s: %s %s" % (c["for"], extra, missing))
    check("R34 the schema's scope_check cases for both kinds hold (both halves run them)",
          len(cases) == 2 and not bad, "%d cases" % len(cases), "; ".join(bad) or "%d cases" % len(cases))


# [R35, R36] the backup

SCOPES_WRAPPER = r'''#!%(python)s
import json, os, sys
args = sys.argv[1:]
if os.environ.get("FAKE_CALL_LOG"):
    with open(os.environ["FAKE_CALL_LOG"], "a") as fh:
        fh.write(" ".join(a for a in args if not a.startswith("--"))[:60] + "\n")
if args[:3] == ["api", "GET", "/open-apis/application/v6/scopes"]:
    # Plan Q17 as changed in round 8b: the app asks Lark for its own scopes. Built from a live answer
    # recorded on a test app of a real tenant:
    # {"ok": true, "identity": "bot", "data": {"scopes": [{"grant_status": 1, "scope_name": ..., "scope_type": "tenant"}]}}
    mode = os.environ.get("FAKE_OWN_SCOPES", "")
    if mode == "refused":
        # the attach check's live shape for a missing scope (out/if-a3-1-record-update.json)
        print(json.dumps({"ok": False, "identity": "bot", "error": {"type": "authorization",
              "subtype": "app_scope_not_applied", "code": 99991672, "message": "access denied: app cli_TEST has not "
              "applied for the required scope(s): application:application:self_manage"}}))
        sys.exit(1)
    if mode == "silent":
        sys.exit(1)
    if mode == "hang":
        import time
        time.sleep(30)
        sys.exit(1)
    if not mode:
        print(json.dumps({"ok": False, "error": {"message": "fake: the scope list is not set up"}}))
        sys.exit(1)
    spec = json.loads(mode)
    scopes = ([{"grant_status": 1, "scope_name": x, "scope_type": "tenant"} for x in spec.get("granted", [])]
              + [{"grant_status": 2, "scope_name": x, "scope_type": "tenant"} for x in spec.get("pending", [])]
              + [{"grant_status": 1, "scope_name": x, "scope_type": "user"} for x in spec.get("user", [])])
    data = {"scopes": scopes}
    if "raw" in spec:
        data = spec["raw"]
    if spec.get("code"):
        data = {"code": spec["code"], "msg": "fake Lark refusal"}
    elif spec.get("whole"):
        data = {"code": 0, "msg": "success", "data": data}
    print(json.dumps({"ok": True, "identity": "bot", "data": data}, indent=2))
    sys.exit(0)
if args[:2] == ["base", "+record-download-attachment"]:
    tok = args[args.index("--file-token") + 1]
    refuse = json.loads(os.environ.get("FAKE_DL_REFUSE") or "{}")
    code = refuse.get(tok)
    if code:
        if os.environ.get("FAKE_DL_LOG"):
            with open(os.environ["FAKE_DL_LOG"], "a") as fh:
                fh.write(tok + "\n")
        if code == "403":  # attach check, out/if-control-download.json
            failed = {"code": 403, "error": "HTTP 403", "file_token": tok, "type": "network", "subtype": "transport"}
            data = {"code": 403, "downloaded": [], "failed": [failed],
                    "message": "download failed after 0 attachment(s) succeeded and 1 failed: HTTP 403"}
        elif code == "99991672":  # round C, out/s5-backup-log-1.txt
            failed = {"code": 400, "file_token": tok, "error": "HTTP 400: {\"code\":99991672,\"msg\":\"Access denied. "
                      "One of the following scopes is required: [docs:doc, docs:document.media:download]\"}"}
            data = {"code": 400, "downloaded": [], "failed": [failed], "message": "download failed: HTTP 400"}
        else:
            failed = {"code": int(code), "error": "HTTP %%s" %% code, "file_token": tok}
            data = {"code": int(code), "downloaded": [], "failed": [failed], "message": "HTTP %%s" %% code}
        print(json.dumps({"ok": False, "identity": "bot", "data": data}, indent=2))
        sys.exit(1)
os.execv(%(wrapped)r, [%(wrapped)r] + args)
'''


def write_wrapper(folder, wrapped):
    path = os.path.join(folder, "r8-lark-cli")
    Path(path).write_text(SCOPES_WRAPPER % {"python": sys.executable, "wrapped": str(wrapped)})
    os.chmod(path, 0o755)
    return path


def manifest(local, stamp):
    try:
        return json.loads(Path(local, stamp, "manifest.json").read_text())
    except (OSError, ValueError, TypeError):
        return {}


def app_setup(tmp, url, rows):
    os.makedirs(tmp)
    env, state, ids = BA.build_fake(tmp, rows)
    env["R8_TMP"] = tmp
    wrap = write_wrapper(tmp, BA.DLFAKE)
    rec = os.path.join(tmp, "app-lark-cli")
    Path(rec).write_text(BA.APP_RECORDER % {"python": sys.executable, "wrapped": wrap})
    os.chmod(rec, 0o755)
    sec = os.path.join(tmp, "app-security")
    Path(sec).write_text(BA.APP_SECURITY)
    os.chmod(sec, 0o755)
    env = dict(env, FAKE_APP_CALLS=os.path.join(tmp, "calls.jsonl"), FAKE_CALL_LOG=os.path.join(tmp, "log"))
    local, off = os.path.join(tmp, "local"), os.path.join(tmp, "off")
    os.makedirs(off, exist_ok=True)
    cfg = os.path.join(tmp, "app.json")
    code, out = BA.run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                        "--lark-bin", rec, "--app-id", "cli_TEST", "--keychain-account", "backup-test",
                        "--security-bin", sec, "--token-url", url], env, tmp)
    assert code == 0, out
    return env, state, ids, cfg, local, off


# The ruling's five (R34, Plan Q17), written out so the suite also runs, and fails, on a tree without the list.
FIVE = ",".join(["base:table:read", "base:field:read", "base:record:read", "base:record:retrieve",
                 "docs:document.media:download"])


SCOPE_CALL = "api GET /open-apis/application/v6/scopes bot"  # the call log drops flags, keeps --as's value


def own(granted=(), pending=(), user=(), **more):
    """FAKE_OWN_SCOPES: what the fake's scope list answer holds (Plan Q17 as changed 2026-11-23)."""
    return json.dumps(dict(granted=list(granted), pending=list(pending), user=list(user), **more))


def r35(tmp):
    url, seen, httpd = BA.token_server()
    try:
        env, state, ids, cfg, local, off = app_setup(os.path.join(tmp, "r35"), url,
                                                     [("Order", "Source", True, 3, 1)])
        log = env["FAKE_CALL_LOG"]

        def calls():
            return Path(log).read_text().splitlines() if os.path.exists(log) else []

        five = FIVE.split(",")
        Path(log).write_text("")
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(five)), env["R8_TMP"])
        stamp = BA.backups(local)[-1] if BA.backups(local) else None
        m = manifest(local, stamp)
        first = calls()[:1]
        check("R35 the exact five: checked before anything else is read, and the run goes on",
              code == 0 and "BACKED UP:" in out and first == [SCOPE_CALL] and "scopes not checked" not in out
              and (m.get("scopes") or "").startswith("scopes checked: the app holds all of its 5 read scopes")
              and BA.last_run(local).get("scopes", "").startswith("scopes checked"),
              "checked first: %s" % m.get("scopes"), "exit %s, first call %s, manifest %s: %s" % (
                  code, first, m.get("scopes"), out[-300:]))
        apps = [json.loads(x) for x in Path(env["FAKE_APP_CALLS"]).read_text().splitlines()]
        sc = [c for c in apps if c["args"][:3] == ["api", "GET", "/open-apis/application/v6/scopes"]]
        check("R35 the scope read is the app's own (its token, the empty config folder, no profile, --as bot), "
              "and never `auth`",
              sc and all(c["token"] and c["app"] == "cli_TEST" and c["config_dir"] and "--profile" not in c["args"]
                         and c["args"][-2:] == ["--as", "bot"] for c in sc)
              and not any(c["args"][:1] == ["auth"] for c in apps), "as the app", str(sc)[:300])

        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(five, whole=True)), env["R8_TMP"])
        check("R35 Lark's whole body ({code, msg, data: {scopes}}) is read the same way", code == 0
              and "scopes not checked" not in out and BA.last_run(local).get("scopes", "").startswith("scopes checked"),
              "checked", "exit %s: %s" % (code, out[-300:]))

        before = BA.backups(local)
        Path(log).write_text("")
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(five + ["base:record:update"])),
                           env["R8_TMP"])
        lr = BA.last_run(local)
        check("R35 a scope outside backup_scopes: refused before any read, exit non-zero, FAILED, the ruled Next",
              code == 2 and "FAILED: the backup refused to run" in out and calls() == [SCOPE_CALL]
              and "Next: the backup app holds base:record:update, which can write; remove it in the developer "
              "console" in out and BA.backups(local) == before and lr.get("result") == "failed",
              "refused, %s" % calls(), "exit %s, calls %s: %s" % (code, calls(), out[-400:]))
        code, out = BA.run(["status", "--config", cfg], env, env["R8_TMP"])
        check("R35 status says FAILED for it and names the scope", code == 1 and "base:record:update" in out,
              "said", "exit %s: %s" % (code, out[-300:]))
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(
            five + ["drive:drive", "im:message:send_as_bot"])), env["R8_TMP"])
        check("R35 two extra tenant scopes: refused, both named, 'remove them'",
              code == 2 and "holds drive:drive and im:message:send_as_bot, which can write; remove them" in out,
              "refused", "exit %s: %s" % (code, out[-300:]))
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(five + ["offline_access"])),
                           env["R8_TMP"])
        check("R35 Lark's own offline_access (tolerated everywhere in scope_check) does not refuse the run",
              code == 0 and "BACKED UP:" in out, "ran", "exit %s: %s" % (code, out[-300:]))
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=own(
            ["base:table:read", "base:record:read"])), env["R8_TMP"])
        check("R35 fewer than the five is not outside the list: the run goes on, the manifest says how many",
              code == 0 and "2 of its 5 read scopes" in BA.last_run(local).get("scopes", ""), "ran",
              "exit %s: %s" % (code, out[-300:]))

        for mode, why in (("refused", "Lark code 99991672"), ("", "fake: the scope list is not set up")):
            code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_OWN_SCOPES=mode), env["R8_TMP"])
            stamp = BA.backups(local)[-1]
            m = manifest(local, stamp)
            code2, out2 = BA.run(["status", "--config", cfg], env, env["R8_TMP"])
            check("R35 the check cannot run (%s): the run goes on, and the result line, status and the manifest "
                  "say 'scopes not checked: <why>'" % (mode or "no answer"),
                  code == 0 and "BACKED UP:" in out and "scopes not checked: " in out.split("BACKED UP:")[1]
                  and why in out and (m.get("scopes") or "").startswith("scopes not checked: ")
                  and "Scopes: scopes not checked: " in out2 and code2 == 0,
                  "said in all three", "exit %s/%s, manifest %s: %s | %s" % (
                      code, code2, m.get("scopes"), out[-300:], out2[-200:]))
    finally:
        httpd.shutdown()

    # A person's own login is not the backup app: no scope read, nothing said about scopes.
    t2 = os.path.join(tmp, "r35p")
    os.makedirs(t2)
    env, state, ids = BA.build_fake(t2, [("Order", "Source", True, 2, 1)])
    wrap = write_wrapper(t2, BA.DLFAKE)
    cfg, local, off = BA.configure(t2, dict(env), state, lark_bin=wrap)
    env = dict(env, FAKE_CALL_LOG=os.path.join(t2, "log"))
    code, out = BA.run(["run", "--config", cfg], env, t2)
    log = Path(env["FAKE_CALL_LOG"]).read_text()
    check("R35 a person's own login (end of day): no scope read, no scopes line, the run as before",
          code == 0 and "auth scopes" not in log and "application/v6/scopes" not in log and "scopes" not in out.lower()
          and "scopes" not in manifest(local, BA.backups(local)[-1])
          and "scopes_checked" not in BA.last_run(local), "as before", "exit %s: %s" % (code, out[-300:]))


def r36(tmp):
    # Profile runs: three files, one refused.
    t = os.path.join(tmp, "r36a")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 4, 2), ("Customer", "Source", True, 2, 0)])
    wrap = write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    dl = os.path.join(t, "dl.log")
    env = dict(env, FAKE_DL_LOG=dl)
    lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
    toks = sorted(lark["attach_files"])
    fetched = lambda: Path(dl).read_text().split() if os.path.exists(dl) else []
    code, out = BA.run(["run", "--config", cfg], env, t)
    assert code == 0, out
    good = BA.last_run(local).get("last_good")
    good_stamp = BA.backups(local)[-1]

    new = ["ZZtokR8NEW0001", "ZZtokR8NEW0002", "ZZtokR8NEW0003"]
    for i, tok in enumerate(new):
        BA.add_attachment(env, state, ids["Order"], 2 + (i % 2), tok)
    n0 = len(fetched())
    e = dict(env, FAKE_DL_REFUSE=json.dumps({new[1]: "403"}))
    code, out = BA.run(["run", "--config", cfg], e, t)
    stamps = BA.backups(local)
    inc = stamps[-1] if len(stamps) > 1 else None
    m = manifest(local, inc)
    lr = BA.last_run(local)
    ref = m.get("refused") or []
    idx = json.loads(Path(local, "attachments", "index.json").read_text())
    check("R36 one refused among three: exit 3, FAILED, INCOMPLETE; the other two fetched and kept",
          code == 3 and out.startswith("FAILED: the backup is INCOMPLETE") and "1 of %d attachment file(s)"
          % (len(toks) + 3) in out and sorted(fetched()[n0:]) == sorted(new)
          and new[0] in idx and new[2] in idx and new[1] not in idx,
          "exit 3, 2 of 3 kept", "exit %s, fetched %s: %s" % (code, fetched()[n0:], out[-400:]))
    check("R36 both copies written and read back, the manifest INCOMPLETE with the refused file's table, record, "
          "token, name and code",
          inc and inc in BA.backups(off) and not BA.all_named_are_good(local) and not BA.all_named_are_good(off)
          and m.get("status") == "INCOMPLETE" and m.get("complete") is False and len(ref) == 1
          and {k: ref[0].get(k) for k in ("table", "token", "name", "code")} ==
          {"table": "Order", "token": new[1], "name": new[1] + ".pdf", "code": "403"} and ref[0].get("record_id")
          and sum(t["records"] for t in m.get("tables", [])) == 6 and new[1] not in [a["token"] for a in m["attachments"]],
          "both copies, refused listed", "stamp %s, manifest %s" % (inc, json.dumps(m.get("refused"))[:300]))
    check("R36 it is not a last good backup: last_good unchanged, last-run.json failed and marks the copy",
          lr.get("result") == "failed" and lr.get("last_good") == good and lr.get("incomplete") == inc,
          "unchanged", json.dumps(lr)[:300])
    check("R36 the 403 Next names the download setting and the share, not a Secret",
          "Next: the Data Hub's download setting allows only full access" in out and "full access" in out.split("Next:")[1]
          and "Secret" not in out.split("Next:")[1], "said", out[-400:])
    code, out = BA.run(["verify", "--config", cfg], env, t)
    check("R36 verify does not pass it: exit 1, no READ BACK line, names INCOMPLETE and that run's Next",
          code == 1 and "READ BACK:" not in out and "is INCOMPLETE" in out and "download setting" in out,
          "exit 1", "exit %s: %s" % (code, out[-400:]))
    code, out = BA.run(["verify", "--config", cfg, "--stamp", good_stamp], env, t)
    check("R36 the older good backup still verifies by its stamp", code == 0 and "READ BACK:" in out, "READ BACK",
          "exit %s: %s" % (code, out[-300:]))
    code, out = BA.run(["run", "--config", cfg, "--if-due", "20"], e, t)
    check("R36 the 20-hour skip does not skip the run after an INCOMPLETE one, though the last good is minutes old",
          "SKIPPED" not in out and code == 3 and "INCOMPLETE" in out, "ran", "exit %s: %s" % (code, out[-300:]))
    n1 = len(fetched())
    code, out = BA.run(["run", "--config", cfg, "--if-due", "20"], env, t)
    check("R36 once Lark gives it, the next run fetches only what is still missing, and is good again",
          code == 0 and "BACKED UP:" in out and fetched()[n1:] == [new[1]] and "(1 fetched this run" in out
          and not BA.last_run(local).get("incomplete"), "fetched %s" % fetched()[n1:],
          "exit %s, fetched %s: %s" % (code, fetched()[n1:], out[-300:]))
    code, out = BA.run(["verify", "--config", cfg], env, t)
    check("R36 and verify passes the good backup after it", code == 0 and "READ BACK:" in out, "READ BACK",
          "exit %s: %s" % (code, out[-200:]))
    code, out = BA.run(["run", "--config", cfg, "--if-due", "20"], env, t)
    check("R36 after a good run the 20-hour skip holds again", code == 0 and "SKIPPED" in out, "skipped", out[-200:])

    # All refused: rows still copied, the 99991672 Next.
    t = os.path.join(tmp, "r36b")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 3, 2)])
    wrap = write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    toks = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])
    code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_DL_REFUSE=json.dumps({x: "99991672" for x in toks})), t)
    m = manifest(local, BA.backups(local)[-1] if BA.backups(local) else None)
    check("R36 all refused: every row still copied in both copies, no attachment kept, INCOMPLETE",
          code == 3 and m.get("status") == "INCOMPLETE" and len(m.get("refused") or []) == len(toks) == 3
          and m.get("attachments") == [] and m["tables"][0]["records"] == 3 and BA.backups(off)
          and not BA.all_named_are_good(off), "rows kept", "exit %s %s: %s" % (code, json.dumps(m)[:300], out[-300:]))
    check("R36 the 99991672 Next: the app lacks docs:document.media:download",
          "Next: the app lacks `docs:document.media:download`" in out, "said", out[-300:])

    # The early stop: five files, all 403.
    t = os.path.join(tmp, "r36c")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 5, 4)])
    wrap = write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    toks = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])
    dl = os.path.join(t, "dl.log")
    code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_DL_LOG=dl, FAKE_DL_REFUSE=json.dumps(
        {x: "403" for x in toks})), t)
    m = manifest(local, BA.backups(local)[-1] if BA.backups(local) else None)
    tried = Path(dl).read_text().split() if os.path.exists(dl) else []
    check("R36 the early stop: after 3 refusals in a row with the same 403, no more are tried, and it says why",
          code == 3 and len(toks) == 5 and tried == toks[:3] and len(m.get("refused") or []) == 3
          and len(m.get("not_tried") or []) == 2 and "3 files in a row with HTTP 403" in (m.get("stopped_early") or "")
          and "3 files in a row with HTTP 403" in out and "3 of 5 attachment file(s) refused by Lark, 2 not tried"
          == m.get("incomplete"), "tried %d" % len(tried), "exit %s, tried %s, %s: %s" % (
              code, tried, json.dumps({k: m.get(k) for k in ("incomplete", "stopped_early")}), out[-300:]))
    t = os.path.join(tmp, "r36d")
    os.makedirs(t)
    env, state, ids = BA.build_fake(t, [("Order", "Source", True, 5, 4)])
    wrap = write_wrapper(t, BA.DLFAKE)
    cfg, local, off = BA.configure(t, dict(env), state, lark_bin=wrap)
    toks = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])
    dl = os.path.join(t, "dl.log")
    code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_DL_LOG=dl, FAKE_DL_REFUSE=json.dumps(
        {toks[0]: "403", toks[1]: "403", toks[2]: "99991672", toks[3]: "403"})), t)
    m = manifest(local, BA.backups(local)[-1] if BA.backups(local) else None)
    check("R36 refusals with different causes are not 'the same' in a row: all tried, both Nexts said",
          code == 3 and not m.get("not_tried") and len(m.get("refused") or []) == 4 and len(m["attachments"]) == 1
          and "download setting" in out and "docs:document.media:download" in out, "both causes",
          "exit %s %s: %s" % (code, json.dumps(m.get("refused"))[:200], out[-400:]))
    code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_DL_REFUSE=json.dumps({toks[0]: "404"})), t)
    check("R36 another code keeps the old wording (not the 403 or the scope sentence)",
          code == 3 and "INCOMPLETE" in out and "download setting" not in out
          and "docs:document.media:download" not in out.split("Next:")[1] and "Next: run" in out, "old wording",
          "exit %s: %s" % (code, out[-300:]))

    # The app identity's 403 Next names the app and the share verb.
    url, seen, httpd = BA.token_server()
    try:
        env, state, ids, cfg, local, off = app_setup(os.path.join(tmp, "r36e"), url, [("Order", "Source", True, 2, 1)])
        toks = sorted(json.loads(Path(env["FAKE_LARK_STATE"]).read_text())["attach_files"])
        code, out = BA.run(["run", "--config", cfg], dict(env, FAKE_AUTH_SCOPES="tenantScopes=" + FIVE,
                                                          FAKE_DL_REFUSE=json.dumps({toks[0]: "403"})), env["R8_TMP"])
        check("R36 as the backup app, the 403 Next: share it full access, with the Chief's share-to-app --kind Backup",
              code == 3 and "the backup app's share is not full access; share it full access:" in out
              and "--app-id cli_TEST --kind Backup" in out, "said", "exit %s: %s" % (code, out[-400:]))
    finally:
        httpd.shutdown()

    src = BACKUP.read_text(encoding="utf-8")
    check("R36 lark_stop's share wording is Q17's (registry view, Data Hub full access)",
          "the Data Hub (full access)" in src and "with the backup app (view)." not in src, "said", "not said")


# [R37] a new Base is locked straight after it is made

def r37(tmp):
    t = os.path.join(tmp, "r37")
    os.makedirs(t)
    log = os.path.join(t, "log")
    env = dict(os.environ, FAKE_LARK_STATE=os.path.join(t, "lark.json"), NTH_COUNTER=os.path.join(t, "n"),
               NTH_MODE="none", NTH_LOG=log, NTH_TARGET=str(ORG_FAKE))
    for k in ("FAKE_FAIL_BASE_CREATE", "FAKE_IGNORE_MEMBER_ADD"):
        env.pop(k, None)
    state = os.path.join(t, "registry-state.json")

    def run(script, *args):
        proc = subprocess.run([sys.executable, str(REG_DIR / script), "--lark-bin", str(NTH)] + list(args),
                              capture_output=True, text=True, env=env, cwd=t)
        return proc.returncode, proc.stdout + proc.stderr

    steps = [("registry.py create", run("registry.py", "create", "--company", "ZZ Lock", "--state", state))]
    for kind in ("machine", "brain", "staff"):
        run("registry.py", "add-registry", kind, "--state", state)
    steps.append(("org.py add-operations", run("org.py", "add-operations", "--state", state)))
    steps.append(("registry.py add-intake", run("registry.py", "add-intake", "--state", state)))
    lines = [x.split(" ", 1)[1] for x in Path(log).read_text().splitlines()] if os.path.exists(log) else []
    made = [i for i, x in enumerate(lines) if x.startswith("base +base-create")]
    after = [lines[i + 1:i + 3] for i in made]
    check("R37 every Base msb makes (registry, Data Hub, Operations, Intake): the next Lark call after "
          "+base-create is the lock, then its read-back",
          all(c == 0 for _, (c, _o) in steps) and len(made) == 4
          and all(len(a) == 2 and a[0] == "drive permission.public patch" and
                  a[1].startswith("drive +permission-get-setting") for a in after),
          "%d creates, each followed by lock and read-back" % len(made),
          "exits %s, creates %d, after %s" % ([c for _, (c, _o) in steps], len(made), after))
    lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
    want = SCHEMA["bases"]["sharing"]["set"]
    opened = [tok for tok, b in lark["bases"].items() if any(b.get(k) != v for k, v in want.items())]
    check("R37 and every one of them reads closed in the fake afterwards (born open, as Lark makes them)",
          not opened and len(lark["bases"]) == 4, "4 closed", "open: %s" % opened)


# [R38] the sharing read is the v2 read

def r38(tmp):
    reg_src = (REG_DIR / "registry.py").read_text(encoding="utf-8")
    org_src = (REG_DIR / "org.py").read_text(encoding="utf-8")
    product = reg_src + org_src + (MSB / "scripts" / "backup" / "backup.py").read_text(encoding="utf-8")
    reads = re.findall(r'"drive", "\+permission-get-setting"', reg_src + org_src)
    check("R38 sharing_read and the two wiki reads (registry.py) and org.py's wiki read use drive "
          "+permission-get-setting (lark-cli 1.0.97 --dry-run: GET /open-apis/drive/v2/permissions/<token>/public)",
          len(re.findall(r'"drive", "\+permission-get-setting"', reg_src)) == 3
          and len(re.findall(r'"drive", "\+permission-get-setting"', org_src)) == 1, "%d reads" % len(reads),
          "%d reads" % len(reads))
    check("R38 no product code reads sharing with the v1 permission.public get",
          '"permission.public", "get"' not in product and "drive/v1/permissions/%s/public" not in product,
          "none", "a v1 read is left")
    reg = load(REG_DIR / "registry.py", "registry_r8c")
    fake = os.path.join(tmp, "v1-shaped-lark-cli")
    Path(fake).write_text("#!%s\nimport json\nprint(json.dumps({'ok': True, 'data': {'permission_public': {"
                          "'link_share_entity': 'closed', 'external_access_entity': 'closed', "
                          "'manage_collaborator_entity': 'collaborator_full_access', "
                          "'security_entity': 'only_full_access'}}}))\n" % sys.executable)
    os.chmod(fake, 0o755)
    lark = reg.Lark(None, fake)
    try:
        lark.sharing_read("bascnZZ", list(SCHEMA["bases"]["sharing"]["read_back"]))
        raised = None
    except reg.LarkError as exc:
        raised = str(exc)
    check("R38 sharing_read still raises when copy_entity is missing (the Pro tenant's v1 answer)",
          raised and "carried no copy_entity" in raised, "raised", "did not raise")


# [C-F16] check names a Next for every problem

def cf16(tmp):
    fx = Fx(os.path.join(tmp, "cf16"))
    os.makedirs(fx.tmp)
    setup(fx)
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    code0, out0 = fx.reg("check", "--state", fx.state)
    st = fx.st()
    lark = fx.lark()
    reg, hub, ops = st["registry_base"]["token"], st["data_hub_base"]["token"], st["operations_base"]["token"]
    # Round C (out/s1-founder-check.txt): an Operations Base from before Sharing Sweeps, a Registry Info from
    # before 'Lark plan'.
    sweeps = st["operations_tables"].pop("sweeps")
    lark["bases"][ops]["tables"].pop(sweeps)
    info = lark["bases"][reg]["tables"][st["tables"]["info"]]
    info["fields"] = [f for f in info["fields"] if f["name"] != "Lark plan"]
    for rec in info["records"].values():
        rec.pop("Lark plan", None)
    # And others check names: an open Base, a column the schema does not name, a stale description, a missing
    # registry column, a wrong type.
    lark["bases"][hub]["link_share_entity"] = "tenant_readable"
    mt = lark["bases"][reg]["tables"][st["tables"]["machine"]]
    mt["fields"].append({"id": "fldZZextra", "name": "ZZ hand column", "type": "text"})
    mt["fields"] = [f for f in mt["fields"] if f["name"] != "Overdue hours"]
    bt = lark["bases"][reg]["tables"][st["tables"]["brain"]]
    bt["fields"][1]["description"] = "an old description"
    hl = lark["bases"][ops]["tables"][st["operations_tables"]["health"]]
    for f in hl["fields"]:
        if f["name"] == "Note":
            f["type"] = "number"
    fx.put(lark)
    Path(fx.state).write_text(json.dumps(st))
    code, out = fx.reg("check", "--state", fx.state)
    block = out.split("FAIL\n", 1)[1] if "FAIL\n" in out else ""
    items = re.split(r"\n(?=  - )", "\n" + block)
    items = [i.strip("\n") for i in items if i.strip().startswith("- ")]
    bare = [i.splitlines()[0][:120] for i in items if "Next:" not in i]
    check("C-F16 fixture: the registry checked clean before the damage", code0 == 0 and "PASS" in out0, "PASS",
          out0[-300:])
    check("C-F16 `check` gives every problem it names its own Next (round C: three problems, one Next)",
          code == 1 and len(items) >= 8 and not bare, "%d problems, each with a Next" % len(items),
          "exit %s, %d problems, without a Next: %s" % (code, len(items), bare))

    def nxt(start):
        hit = [i for i in items if i.lstrip("- ").startswith(start)]
        return hit[0] if hit else ""

    check("C-F16 a missing Sharing Sweeps table names `sharing-sweep`, the verb that makes it (the judge's fix)",
          "registry.py sharing-sweep --state" in nxt("Sharing Sweeps"), "named", nxt("Sharing Sweeps") or out[-300:])
    check("C-F16 Registry Info without 'Lark plan' names `plan --set`, which adds the column",
          "registry.py plan --state" in nxt("Registry Info: column 'Lark plan' missing"), "named",
          nxt("Registry Info: column") or out[-300:])
    check("C-F16 the empty plan keeps its own Next, said once", nxt("Registry Info 'Lark plan' is empty").count(
        "Next:") == 1, "once", nxt("Registry Info 'Lark plan'") or out[-300:])
    check("C-F16 an open Base names close-sharing with that Base's token",
          "close-sharing --token %s" % hub in nxt("ZZ Co Data Hub: link sharing"), "named",
          nxt("ZZ Co Data Hub") or out[-300:])
    check("C-F16 a missing registry column names add-registry for that table; a description, refresh-descriptions",
          "add-registry machine" in nxt("Machine Registry: column 'Overdue hours' missing")
          and "refresh-descriptions" in nxt("Brain Registry: column"), "named", out[-600:])
    check("C-F16 a column the schema does not name, and one of the wrong type, say check never rebuilds or deletes",
          "check never deletes" in nxt("Machine Registry: column 'ZZ hand column'")
          and "never rebuilds it" in nxt("Machine Health: column 'Note'"), "said", out[-600:])


def q8_schema():
    h = SCHEMA["operations_tables"]["health"]
    fields = {f["name"]: f["lark"] for f in h["fields"]}
    about, uf, ur = h["about"], fields["Usage from"], fields["Usage read at"]
    check("Q8 Machine Health's about: usage from the bots' own rate_limit_event, no usage user, overage as the "
          "heartbeat's Note words, no overage column",
          "usage reader" not in about and "third OS user" not in about and "rate_limit_event" in about
          and "extra usage has started; open claude.ai to see the amount" in about and "no overage column" in about,
          "re-ruled", about[:300])
    check("Q8 Usage from: rate_limit_event is the subscription route, get_usage kept but retired",
          [o["name"] for o in uf["options"]] == ["get_usage", "rate_limit_event", "cost file"]
          and "retired" in uf["description"] and "fallback" not in uf["description"]
          and "usage reader" not in uf["description"], "re-ruled", uf["description"])
    check("Q8 Usage read at: the event's time, empty with no reading",
          "usage reader" not in ur["description"] and "rate_limit_event" in ur["description"]
          and "Empty when there is no reading" in ur["description"], "re-ruled", ur["description"])


def house_style():
    """The prose this round wrote: no em dash, no double dash, no spaced hyphen as a separator."""
    org = (REG_DIR / "org.py").read_text(encoding="utf-8")
    bk = BACKUP.read_text(encoding="utf-8")
    pieces = [("this suite", Path(__file__).read_text(encoding="utf-8").split('"""')[1]),
              ("org.py SHARE comment and WHY_NEVER", org.split("# [sharing a company machine")[1].split("def verb_share_to_app")[0]),
              ("backup.py R35 and R36", (bk.split("REFUSED_HARD = ") + [""])[1].split("def backup(")[0]),
              ("registry README", (REG_DIR / "README.md").read_text(encoding="utf-8")),
              ("backup README", (MSB / "scripts" / "backup" / "README.md").read_text(encoding="utf-8"))]
    for b in ("heartbeat_scopes", "backup_scopes"):
        pieces.append(("schema " + b, json.dumps(SCHEMA.get(b) or {}, ensure_ascii=False)))
    bad = [name for name, text in pieces
           if "\u2014" in text or re.search(r"[A-Za-z,.)] -- [A-Za-z(]", text) or re.search(r"[a-z,)] - [a-z(]", text)]
    check("house style: no em dash, double dash or spaced hyphen in the prose this round wrote", not bad, "clean", str(bad))


def main():
    tmp = tempfile.mkdtemp(prefix="r8-accept-")
    try:
        BA.DLFAKE = BA.write_dl_wrapper(tmp)
        for part in (r33, r34, r35, r36, r37, r38, cf16, lambda _t: q8_schema()):
            try:
                part(tmp)
            except Exception as exc:  # a part that cannot run is a failure, never a pass
                import traceback
                failures.append((getattr(part, "__name__", "q8"), "the part stopped: %s: %s\n%s" % (
                    type(exc).__name__, exc, traceback.format_exc()[-800:])))
        try:
            house_style()
        except Exception as exc:
            failures.append(("house style", "could not run: %s: %s" % (type(exc).__name__, exc)))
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
