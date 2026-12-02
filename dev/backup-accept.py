#!/usr/bin/env python3
"""
backup-accept.py - acceptance for the backup script (HCOS build step 5).

WHAT IT CHECKS
    Part A, the script itself (no network):
      A1  Every Table Registry column the script reads (Table, Table ID, Role,
          Backup), Role's Source and Mirror options and Registry Info's two
          cells exist in registry-schema.json, and backup.py names them only
          through its READS table.
      A2  Unattended: no input() or other terminal read; every subprocess
          call has a time limit; lark-cli runs with stdin closed.
      A3  Every `backup.py <verb> --flag` the README shows is a real verb and
          flag of the script (block A's end-of-day line points at it).
      A4  No em dash and no spaced double hyphen in the README or the
          script's words.
      A5  The protected-folder walk: a path in Documents, Desktop or
          Downloads, one reached through a link (absolute or relative), and
          a look-alike name that is not one of them.

    Part B, the script against the fake lark-cli (no network): configure's
      refusals; a run with a Source table of 450 rows (pagination), a Mirror,
      a Source with Backup unticked, a row with no Role and a Mirror ticked;
      both copies equal byte for byte and equal to the fake's records; verify;
      --if-due; two runs in one second; schema version too new and too old
      (exit 4, which side to update, nothing written); Registry Info naming
      another Data Hub; a half-built registry, no state file, no config; a
      Source row whose Table ID names nothing (exit 1, the rest backed up,
      marked incomplete); an empty registry; the local copy corrupted before
      read-back; the off-machine copy corrupted, hanging, or missing; a
      second run while one holds the lock; a login that expired; a lark-cli
      that never answers; the scheduled run refusing Documents (directly and
      through a link); prepare-schedule's copy, plist and its own run.

    Part K, the scheduled copy taking a new version (no network): a schedule
      installed by the v5.0.0 tag and loaded; code-status says older file by
      file, names a registry state copy without the Operations Base, gives
      the words, changes nothing; status carries one Code line; apply-code
      refuses while a run holds the lock, swaps, keeps code.previous, proves
      with one run, loads nothing; a hand edit and an added file are named;
      --rollback; a failed proof offers --rollback and never goes back alone;
      an interrupted swap is finished; a launchd file not reloaded reads pending.

    Part S, every lark-cli call under failure (no network): the fault
      wrapper from dev/fixtures/registry/ fails one call position at a time,
      every position a clean run uses, as a blip (one call fails) and an
      outage (every call from N on fails). For each: no traceback; a blip is
      retried and the backup succeeds and reads back; an outage exits 3 with
      a FAILED line and a Next line; no folder that is not a complete,
      read-back backup carries a backup's name in either place; last-run.json
      says failed and moves no last_good; a clean run afterwards succeeds.

    Part P, the app identity (no network: a local token server and a stand-in
      `security`): configure's refusals (with --profile, a Secret as App ID,
      no key item); a run as the app with every lark-cli call `--as bot`,
      its token and an empty config folder; Row count left to the Chief;
      the Secret in no file or output; no key item; a refused token; --profile
      refused; prepare-schedule and the scheduled copy keep the identity.

    Part C, a real registry (only with --state and --profile; free test org):
      a copy of the state file, backup folders in a temporary folder outside
      Documents; run, verify, and compare each table file with an
      independent lark-cli read of the same table. Restores nothing, deletes
      nothing in Lark.

    $ python3 dev/backup-accept.py
    $ python3 dev/backup-accept.py --state <registry-state.json> --profile <lark profile>

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import argparse
import fcntl
import json
import os
import plistlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "my-second-brain" / "scripts"
BACKUP = SCRIPTS / "backup" / "backup.py"
README = SCRIPTS / "backup" / "README.md"
REGISTRY = SCRIPTS / "registry" / "registry.py"
SCHEMA = SCRIPTS / "registry" / "registry-schema.json"
FAKE = REPO / "dev" / "fixtures" / "registry" / "fake-lark-cli.py"
NTH = REPO / "dev" / "fixtures" / "registry" / "nth-fail-lark-cli.py"

passes, failures = [], []

# The shared fake (dev/fixtures/registry/) has no attachment download. This
# script writes its own small wrapper around it: +record-download-attachment
# is answered from files kept in the fake's state under "attach_files"
# (token -> hex), everything else goes to the shared fake. Test knobs:
# FAKE_DL_LOG (append each fetched token), FAKE_DL_FAIL (refuse that token),
# FAKE_DL_SHORT (deliver that token three bytes short), FAKE_UPSERT_FAIL
# (refuse every +record-upsert, so the Row count refresh fails).
DL_WRAPPER = r'''#!%(python)s
import json, os, sys
args = sys.argv[1:]
if args[:2] == ["base", "+record-upsert"] and os.environ.get("FAKE_UPSERT_FAIL"):
    print(json.dumps({"ok": False, "error": {"message": "fake refusal of +record-upsert"}}))
    sys.exit(1)
if args[:2] == ["base", "+record-download-attachment"]:
    def flag(n):
        return args[args.index(n) + 1] if n in args else None
    s = json.load(open(os.environ["FAKE_LARK_STATE"]))
    tok = flag("--file-token")
    if os.environ.get("FAKE_DL_LOG"):
        with open(os.environ["FAKE_DL_LOG"], "a") as fh:
            fh.write(tok + "\n")
    data = s.get("attach_files", {}).get(tok)
    if data is None or tok == os.environ.get("FAKE_DL_FAIL"):
        print(json.dumps({"ok": False, "error": {"message": "file not found: %%s" %% tok}}))
        sys.exit(1)
    out = flag("--output")
    # lark-cli 1.0.97 writes only under the working folder, /tmp or ~/files
    where = os.path.realpath(os.path.join(os.getcwd(), out))
    roots = [os.path.realpath(os.getcwd()), os.path.realpath("/tmp"), os.path.expanduser("~/files")]
    if not any(where == r or where.startswith(r + os.sep) for r in roots):
        print(json.dumps({"ok": False, "error": {"message": "unsafe output path: %%s is outside the "
              "built-in allowlist" %% out}}))
        sys.exit(1)
    raw = bytes.fromhex(data)
    if tok == os.environ.get("FAKE_DL_SHORT"):
        raw = raw[:-3]
    with open(out, "wb") as fh:
        fh.write(raw)
    print(json.dumps({"ok": True, "data": {"downloaded": [{"file_token": tok, "saved_path": out,
          "record_id": flag("--record-id"), "size_bytes": len(bytes.fromhex(data))}]}}))
    sys.exit(0)
os.execv(sys.executable, [sys.executable, %(fake)r] + args)
'''
DLFAKE = None  # path of the wrapper, written by main()


def write_dl_wrapper(folder):
    path = os.path.join(folder, "dl-fake-lark-cli")
    Path(path).write_text(DL_WRAPPER % {"python": sys.executable, "fake": str(FAKE)})
    os.chmod(path, 0o755)
    return path


def ok(name, detail=""):
    passes.append((name, detail))


def fail(name, detail):
    failures.append((name, detail))


def check(name, cond, detail_ok, detail_fail):
    (ok if cond else fail)(name, detail_ok if cond else detail_fail)


def load_backup_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("backup_under_test", str(BACKUP))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# [part A]

def part_a(schema):
    mod = load_backup_module()
    src = BACKUP.read_text(encoding="utf-8")
    cols = {f["lark"]["name"]: f["lark"] for f in schema["registries"]["table"]["fields"]}
    gone = [c for c in mod.READS.values() if c not in cols]
    opts = [o["name"] for o in cols.get(mod.READS["role"], {}).get("options", [])]
    info = [f["lark"]["name"] for f in schema["registry_info"]["fields"]]
    check("A1 columns read exist in registry-schema.json",
          not gone and mod.ROLE_SOURCE in opts and mod.ROLE_MIRROR in opts
          and mod.INFO_VERSION in info and mod.INFO_HUB in info,
          "%s; Role %s; Registry Info %s" % (", ".join(mod.READS.values()), opts, info),
          "missing %s, Role options %s, info %s" % (gone, opts, info))
    quoted = [c for c in mod.READS.values() if src.count('"%s"' % c) != 1]
    check("A1 column names written once, in READS", not quoted, "each once",
          "written more than once: %s" % quoted)

    reads_terminal = re.findall(r"\binput\(|sys\.stdin\.read|getpass", src)
    import ast
    runs, untimed = 0, []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
            runs += 1
            if node.func.attr != "run" or "timeout" not in [k.arg for k in node.keywords]:
                untimed.append("line %d subprocess.%s" % (node.lineno, node.func.attr))
    lark_stdin = "stdin=subprocess.DEVNULL" in src.split("class TimedLark")[1].split("def record_page")[0]
    check("A2 unattended: no terminal read, every subprocess timed, lark-cli stdin closed",
          not reads_terminal and runs and not untimed and lark_stdin,
          "%d subprocess calls, all subprocess.run with timeout" % runs,
          "terminal reads %s, untimed %s, lark stdin closed %s" % (reads_terminal, untimed, lark_stdin))

    readme = README.read_text(encoding="utf-8")
    shown = re.findall(r"backup\.py ([a-z-]+)((?:\s*\\?\n?\s*--[a-z-]+[^\n-]*)*)", readme)
    bad = []
    for verb, rest in shown:
        flags = re.findall(r"--([a-z-]+)", rest)
        proc = subprocess.run([sys.executable, str(BACKUP), verb, "--help"], capture_output=True, text=True)
        if proc.returncode != 0:
            bad.append("verb %s" % verb)
            continue
        bad += ["%s --%s" % (verb, f) for f in flags if "--%s" % f not in proc.stdout]
    check("A3 every README command is a real verb and flag", shown and not bad,
          "%d commands: %s" % (len(shown), sorted({v for v, _ in shown})), "unknown: %s" % bad)

    words = readme + "\n" + src
    dashes = [m for m in ("—", " -- ") if m in words]
    check("A4 no em dash or spaced double hyphen", not dashes, "README and script", "found %r" % dashes)

    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        for d in ("Documents/vault", "Desktop", "Downloads", "Documentsfoo", "Library/x"):
            os.makedirs(os.path.join(home, d))
        os.symlink(os.path.join(home, "Documents", "vault"), os.path.join(home, "abs-link"))
        os.symlink("Documents/vault", os.path.join(home, "rel-link"))
        os.symlink("../Desktop", os.path.join(home, "Library", "up-link"))
        old = os.environ.get("HOME")
        os.environ["HOME"] = home
        try:
            cases = {"Documents/vault/state.json": "Documents", "Desktop/a": "Desktop",
                     "Downloads": "Downloads", "abs-link/state.json": "Documents",
                     "rel-link/x": "Documents", "Library/up-link/y": "Desktop",
                     "Documentsfoo/x": None, "Library/x/y": None}
            got = {}
            for rel, want in cases.items():
                r = mod.protected_root(os.path.join(home, rel))
                got[rel] = os.path.basename(r) if r else None
        finally:
            if old is None:
                del os.environ["HOME"]
            else:
                os.environ["HOME"] = old
    wrong = {k: v for k, v in got.items() if v != cases[k]}
    check("A5 protected-folder walk", not wrong, "%d cases, links followed" % len(cases), "wrong: %s" % wrong)


# [fake registry helpers]

def fake(env, *args):
    proc = subprocess.run([sys.executable, str(FAKE)] + list(args), capture_output=True, text=True, env=env)
    return json.loads(proc.stdout)["data"]


def build_fake(tmp, rows, env=None):
    """A registry through registry.py create on the fake, plus Data Hub tables.

    rows: [(name, role or None, backup bool, n records or None for a bad Table ID
            [, k records carrying attachment files: the first carries two, the rest one])].
    Returns (env, state path, {name: table id}).
    """
    env = dict(env or os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"),
               MSB_BACKUP_RETRY_SLEEP="0,0")
    state = os.path.join(tmp, "registry-state.json")
    proc = subprocess.run([sys.executable, str(REGISTRY), "--lark-bin", str(FAKE), "create",
                           "--company", "Fixture Co", "--state", state],
                          capture_output=True, text=True, env=env, cwd=tmp)
    if proc.returncode != 0:
        raise RuntimeError("registry create on the fake failed: %s" % proc.stdout[-300:])
    st = json.loads(Path(state).read_text())
    hub, reg = st["data_hub_base"]["token"], st["registry_base"]["token"]
    ids = {}
    files = {}
    for row_spec in rows:
        name, role, backup, n = row_spec[:4]
        k = row_spec[4] if len(row_spec) > 4 else 0
        if n is None:
            tid = "tblDOESNOTEXIST"
        else:
            tid = fake(env, "base", "+table-create", "--base-token", hub, "--name", name, "--fields",
                       json.dumps([{"name": "Name", "type": "text"}, {"name": "Amount", "type": "number"},
                                   {"name": "Files", "type": "attachment"}]))["table"]["id"]
            lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
            recs = lark["bases"][hub]["tables"][tid]["records"]
            for i in range(n):
                recs["rec%s%05d" % (tid[-4:], i)] = {"Name": "%s %d" % (name, i), "Amount": i}
                if i < k:
                    cells = []
                    for j in range(2 if i == 0 else 1):
                        tok = "ZZtok%s%03d%d" % (tid[-4:], i, j)
                        raw = os.urandom(40 + 7 * i + j)
                        files[tok] = raw.hex()
                        cells.append({"file_token": tok, "name": "photo-%d-%d.png" % (i, j), "size": len(raw)})
                    recs["rec%s%05d" % (tid[-4:], i)]["Files"] = cells
            lark.setdefault("attach_files", {}).update(files)
            Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        ids[name] = tid
        row = {"Table": name, "Table ID": tid, "Backup": backup}
        if role:
            row["Role"] = [role]
        fake(env, "base", "+record-upsert", "--base-token", reg, "--table-id", st["tables"]["table"],
             "--json", json.dumps(row))
    return env, state, ids


def set_info(env, state, **cells):
    st = json.loads(Path(state).read_text())
    lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
    recs = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["info"]]["records"]
    for rec in recs.values():
        rec.update(cells)
    Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))


def row_counts(env, state):
    """Table Registry Row count by Table name, read straight from the fake's state."""
    st = json.loads(Path(state).read_text())
    lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
    recs = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"]
    return {r.get("Table"): r.get("Row count") for r in recs.values()}


def run(args, env, cwd, timeout=120):
    proc = subprocess.run([sys.executable, str(BACKUP)] + args, capture_output=True, text=True,
                          env=env, cwd=cwd, timeout=timeout)
    return proc.returncode, proc.stdout + proc.stderr


def configure(tmp, env, state, lark_bin=None, name="cfg.json"):
    lark_bin = lark_bin or DLFAKE
    local, off = os.path.join(tmp, "local"), os.path.join(tmp, "off")
    os.makedirs(off, exist_ok=True)
    cfg = os.path.join(tmp, name)
    code, out = run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                     "--lark-bin", str(lark_bin)], env, tmp)
    if code != 0:
        raise RuntimeError("configure failed: %s" % out[-300:])
    return cfg, local, off


def backups(folder):
    return sorted(n for n in os.listdir(folder) if not n.startswith(".") and n != "attachments" and
                  os.path.isdir(os.path.join(folder, n))) if os.path.isdir(folder) else []


def all_named_are_good(folder):
    """Every backup-named folder is complete: manifest present and every file matches it."""
    mod = load_backup_module()
    bad = []
    for stamp in backups(folder):
        path = os.path.join(folder, stamp)
        try:
            manifest = json.loads(Path(path, "manifest.json").read_text())
        except (OSError, ValueError):
            bad.append("%s has no manifest" % stamp)
            continue
        bad += mod.read_back(path, manifest, "all")
    return bad


def last_run(local):
    try:
        return json.loads(Path(local, "last-run.json").read_text())
    except (OSError, ValueError):
        return {}


def has_next(out):
    return "FAILED: " in out and "\nNext: " in out


STANDARD = [("Order", "Source", True, 450, 3), ("Invoice copy", "Mirror", False, 3),
            ("Customer", "Source", False, 2), ("Loose", None, False, 1), ("Bank feed", "Mirror", True, 2)]


# [part B]

def part_b(schema):
    # configure's refusals
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, STANDARD)
        c1, o1 = run(["configure", "--config", os.path.join(tmp, "c.json"), "--state", state, "--local",
                      os.path.join(tmp, "l"), "--offsite", os.path.join(tmp, "nope"), "--lark-bin", str(FAKE)], env, tmp)
        os.makedirs(os.path.join(tmp, "o", "inner"))
        c2, o2 = run(["configure", "--config", os.path.join(tmp, "c.json"), "--state", state, "--local",
                      os.path.join(tmp, "o", "inner"), "--offsite", os.path.join(tmp, "o"), "--lark-bin", str(FAKE)], env, tmp)
        c3, o3 = run(["configure", "--config", os.path.join(tmp, "c.json"), "--state", os.path.join(tmp, "x.json"),
                      "--local", os.path.join(tmp, "l"), "--offsite", os.path.join(tmp, "o"), "--lark-bin", str(FAKE)], env, tmp)
        check("B1 configure refuses a missing off-machine folder, nested folders, no state file",
              (c1, c2, c3) == (5, 2, 2) and all(has_next(o) for o in (o1, o2, o3))
              and not os.path.exists(os.path.join(tmp, "nope")),
              "exit 5, 2, 2, each with Next; the missing folder was not created",
              "exits %s: %s | %s | %s" % ((c1, c2, c3), o1[-150:], o2[-150:], o3[-150:]))

    # the main run
    with tempfile.TemporaryDirectory() as tmp:
        env, state, ids = build_fake(tmp, STANDARD)
        cfg, local, off = configure(tmp, env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        stamps = backups(local)
        check("B2 run backs up and says so", code == 0 and out.startswith("BACKED UP: 3 Source table(s), 453 row(s)")
              and len(stamps) == 1 and backups(off) == stamps,
              out.splitlines()[0][:90], "exit %s: %s" % (code, out[-500:]))
        if code != 0 or not stamps:
            return
        folder = os.path.join(local, stamps[0])
        manifest = json.loads(Path(folder, "manifest.json").read_text())
        got = {t["table"]: t["records"] for t in manifest["tables"]}
        check("B2 Source tables and the no-Role row backed up, both Mirrors skipped",
              got == {"Order": 450, "Customer": 2, "Loose": 1}
              and sorted(s["table"] for s in manifest["skipped"]) == ["Bank feed", "Invoice copy"],
              "backed up %s; skipped %s" % (got, [s["table"] for s in manifest["skipped"]]),
              "manifest tables %s skipped %s" % (got, manifest["skipped"]))
        warns = " ".join(manifest["warnings"])
        check("B2 warnings name the unticked Source, the no-Role row, the ticked Mirror",
              all(w in warns for w in ("'Customer' is a Source table with Backup not ticked",
                                       "'Loose' has no Role", "'Bank feed' is a Mirror with Backup ticked"))
              and "WARNING: " in out, "%d warnings, printed" % len(manifest["warnings"]), warns[:400])
        same = all(Path(folder, n).read_bytes() == Path(off, stamps[0], n).read_bytes()
                   for n in os.listdir(folder))
        check("B2 both copies equal byte for byte", same and sorted(os.listdir(folder)) ==
              sorted(os.listdir(os.path.join(off, stamps[0]))), "%d files" % len(os.listdir(folder)),
              "local and off-machine differ")
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        hub = json.loads(Path(state).read_text())["data_hub_base"]["token"]
        order = json.loads(Path(folder, [t["file"] for t in manifest["tables"] if t["table"] == "Order"][0]).read_text())
        live = lark["bases"][hub]["tables"][ids["Order"]]["records"]
        mine = {r["record_id"]: {k: v for k, v in r["values"].items() if v is not None} for r in order["records"]}
        check("B2 the Order file equals the fake's 450 records (three pages)",
              mine == live and order["record_count"] == 450 and order["columns"][:2] == ["Name", "Amount"]
              and order["fields"], "record IDs and values equal", "differs: %d vs %d" % (len(mine), len(live)))
        lr = last_run(local)
        check("B2 last-run.json records the good backup", lr.get("result") == "ok" and
              lr.get("last_good_stamp") == stamps[0], lr.get("last_good_stamp"), json.dumps(lr)[:300])

        code, out = run(["verify", "--config", cfg], env, tmp)
        check("B3 verify reads both copies back", code == 0 and out.startswith("READ BACK:"), out[:60],
              "exit %s: %s" % (code, out[-300:]))
        code, out = run(["status", "--config", cfg], env, tmp)
        check("B3 status names the last good backup", code == 0 and lr["last_good"] in out, "exit 0",
              "exit %s: %s" % (code, out[-200:]))
        code, out = run(["run", "--config", cfg, "--if-due", "20"], env, tmp)
        check("B3 --if-due skips a fresh backup", code == 0 and out.startswith("SKIPPED:") and
              len(backups(local)) == 1, "SKIPPED, exit 0", "exit %s: %s" % (code, out[-200:]))
        code1, out1 = run(["run", "--config", cfg], env, tmp)
        code2, out2 = run(["run", "--config", cfg], env, tmp)
        check("B3 back-to-back runs get their own folders", code1 == code2 == 0 and
              len(backups(local)) == 3 and backups(off) == backups(local), backups(local)[-2:],
              "exits %s %s, local %s off %s" % (code1, code2, backups(local), backups(off)))

        before = backups(local)
        for cellv, side in ((2, "update this side"), (0, "update the registry")):
            set_info(env, state, **{"Schema version": cellv})
            code, out = run(["run", "--config", cfg], env, tmp)
            check("B4 schema version %s refused" % cellv, code == 4 and side in out and has_next(out)
                  and backups(local) == before and backups(off) == before,
                  "exit 4, '%s', nothing written" % side, "exit %s: %s" % (code, out[-300:]))
        set_info(env, state, **{"Schema version": 1, "Data Hub base": "basSOMETHINGELSE"})
        code, out = run(["run", "--config", cfg], env, tmp)
        check("B5 Registry Info naming another Data Hub refused", code == 2 and "Registry Info names Data Hub"
              in out and has_next(out) and backups(local) == before, "exit 2",
              "exit %s: %s" % (code, out[-300:]))
        set_info(env, state, **{"Data Hub base": hub})

        st = json.loads(Path(state).read_text())
        half = dict(st, complete=False)
        Path(tmp, "half.json").write_text(json.dumps(half))
        cfg_half = os.path.join(tmp, "cfg-half.json")
        Path(cfg_half).write_text(json.dumps(dict(json.loads(Path(cfg).read_text()), state=os.path.join(tmp, "half.json"))))
        c1, o1 = run(["run", "--config", cfg_half], env, tmp)
        Path(cfg_half).write_text(json.dumps(dict(json.loads(Path(cfg).read_text()), state=os.path.join(tmp, "gone.json"))))
        c2, o2 = run(["run", "--config", cfg_half], env, tmp)
        c3, o3 = run(["run", "--config", os.path.join(tmp, "no-config.json")], env, tmp)
        check("B6 half-built registry, no state file, no config: exit 2 with Next",
              (c1, c2, c3) == (2, 2, 2) and "registry.py" in o1 and "create --company" in o1
              and "Station 5" in o2 and "configure" in o3 and all(has_next(o) for o in (o1, o2, o3)),
              "each names its next command", "exits %s: %s | %s | %s" % ((c1, c2, c3), o1[-150:], o2[-150:], o3[-150:]))

        with open(os.path.join(local, ".backup.lock"), "a+") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            code, out = run(["run", "--config", cfg], env, tmp)
        check("B12 a second run while one is busy", code == 0 and out.startswith("SKIPPED: another backup"),
              "SKIPPED, exit 0", "exit %s: %s" % (code, out[-200:]))

        # faults in the copies
        good = last_run(local).get("last_good")
        n0 = len(backups(local))
        code, out = run(["run", "--config", cfg], dict(env, MSB_BACKUP_TEST_FAULT="local-corrupt"), tmp)
        check("B9 local copy corrupted before read-back: not kept", code == 1 and has_next(out)
              and len(backups(local)) == n0 and any(n.startswith(".incoming-") for n in os.listdir(local))
              and last_run(local).get("last_good") == good and last_run(local).get("result") == "failed",
              "exit 1, only an .incoming folder left, last_good kept", "exit %s: %s" % (code, out[-300:]))
        code, out = run(["run", "--config", cfg], env, tmp)
        check("B9 the next run clears the .incoming leftover", code == 0 and
              not any(n.startswith(".incoming-") for n in os.listdir(local)), "cleared",
              "exit %s, %s" % (code, os.listdir(local)))
        good = last_run(local).get("last_good")
        code, out = run(["run", "--config", cfg], dict(env, MSB_BACKUP_TEST_FAULT="offsite-corrupt"), tmp)
        check("B10 off-machine copy corrupted: exit 1, last_good kept", code == 1 and "off-machine copy did not "
              "read back" in out and has_next(out) and last_run(local).get("last_good") == good,
              "exit 1", "exit %s: %s" % (code, out[-300:]))
        t0 = time.time()
        code, out = run(["run", "--config", cfg], dict(env, MSB_BACKUP_TEST_FAULT="offsite-hang",
                                                       MSB_BACKUP_OFFSITE_TIMEOUT="3"), tmp)
        took = time.time() - t0
        check("B10 off-machine folder that never answers: stopped and named", code == 5 and "did not answer within 3"
              in out and has_next(out) and took < 60 and last_run(local).get("last_good") == good,
              "exit 5 after %.0fs" % took, "exit %s after %.0fs: %s" % (code, took, out[-300:]))
        shutil.move(off, off + "-unplugged")
        code, out = run(["run", "--config", cfg], env, tmp)
        gone = not os.path.exists(off)
        shutil.move(off + "-unplugged", off)
        check("B10 off-machine folder missing: exit 5, not recreated", code == 5 and "not there" in out
              and has_next(out) and gone, "exit 5", "exit %s, recreated %s: %s" % (code, not gone, out[-300:]))
        check("B10 every backup-named folder in either place is complete", not all_named_are_good(local) and
              not [p for p in all_named_are_good(off) if "differs" not in p and "reads back" not in p],
              "local all good; off-machine only the deliberately corrupted one differs",
              "%s | %s" % (all_named_are_good(local)[:2], all_named_are_good(off)[:2]))

        # lark-cli that refuses with an expired login, and one that never answers
        expired = Path(tmp, "expired-lark-cli.py")
        expired.write_text("import json,sys\nprint(json.dumps({'ok': False, 'error': {'message': "
                           "'user access token expired, please login again'}}))\nsys.exit(1)\n")
        hang = Path(tmp, "hang-lark-cli.py")
        hang.write_text("import time\ntime.sleep(600)\n")
        for script, label in ((expired, "expired"), (hang, "hang")):
            wrapper = Path(tmp, label + "-lark-cli")
            wrapper.write_text("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, script))
            wrapper.chmod(0o755)
            c = json.loads(Path(cfg).read_text())
            c.update(lark_bin=str(wrapper), lark_timeout=2, profile="testprof")
            Path(tmp, label + ".json").write_text(json.dumps(c))
        code, out = run(["run", "--config", os.path.join(tmp, "expired.json")], env, tmp)
        check("B14 an expired login: exit 3, Next says log in again", code == 3 and
              "lark-cli auth login --profile testprof" in out and has_next(out), "exit 3",
              "exit %s: %s" % (code, out[-300:]))
        t0 = time.time()
        code, out = run(["run", "--config", os.path.join(tmp, "hang.json")], env, tmp)
        check("B15 a lark-cli that never answers: stopped", code == 3 and "did not answer within 2" in out
              and has_next(out) and time.time() - t0 < 60, "exit 3 after %.0fs" % (time.time() - t0),
              "exit %s: %s" % (code, out[-300:]))
        crashed = "Traceback" in out

    # block A's end-of-day shape: --state and --profile, the config found beside the state file
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 3)])
        named = os.path.join(tmp, "registry-state-acme.json")
        shutil.copy(state, named)
        os.makedirs(os.path.join(tmp, "off"))
        c0, o0 = run(["run", "--state", named, "--profile", "p1"], env, tmp)
        c1, o1 = run(["configure", "--state", named, "--local", os.path.join(tmp, "local"), "--offsite",
                      os.path.join(tmp, "off"), "--profile", "p1", "--lark-bin", str(FAKE)], env, tmp)
        beside = os.path.join(tmp, "registry-state-acme.backup.json")
        c2, o2 = run(["run", "--state", named, "--profile", "p2", "--lark-bin", str(FAKE)], env, tmp)
        c3, o3 = run(["verify", "--state", named], env, tmp)
        c4, o4 = run(["status", "--state", named], env, tmp)
        other = os.path.join(tmp, "other.json")
        Path(other).write_text(json.dumps(dict(json.loads(Path(beside).read_text()), state=state)))
        c5, o5 = run(["run", "--config", other, "--state", named], env, tmp)
        c6, o6 = run(["run"], env, tmp)
        check("B16 end-of-day shape: run --state --profile --lark-bin, config beside the state file",
              c0 == 2 and "Station 6" in o0 and "configure" in o0 and has_next(o0)
              and c1 == 0 and os.path.isfile(beside) and c2 == 0 and o2.startswith("BACKED UP: 1 Source table(s), 3 row(s)")
              and c3 == 0 and c4 == 0 and c5 == 2 and "belongs to the registry" in o5 and c6 == 2 and has_next(o6),
              "not set up: exit 2 naming configure; then backed up, verified; a config for another "
              "registry and no registry named both refused",
              "exits %s: %s | %s | %s | %s" % ((c0, c1, c2, c3, c4, c5, c6), o0[-150:], o2[-150:], o5[-150:], o6[-150:]))

    # a Source row naming nothing, and an empty registry
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 5), ("Ghost", "Source", True, None)])
        cfg, local, off = configure(tmp, env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        stamps = backups(local)
        man = json.loads(Path(local, stamps[0], "manifest.json").read_text()) if stamps else {}
        check("B7 a Source row whose Table ID names nothing: exit 1, the rest backed up, marked incomplete",
              code == 1 and has_next(out) and "'Ghost'" in out and man.get("complete") is False
              and [t["table"] for t in man.get("tables", [])] == ["Order"] and backups(off) == stamps
              and "last_good" not in last_run(local), "exit 1, Order kept, Ghost named",
              "exit %s: %s" % (code, out[-300:]))
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [])
        cfg, local, off = configure(tmp, env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        c2, o2 = run(["verify", "--config", cfg], env, tmp)
        check("B8 an empty Table Registry: run and verify both say nothing to back up, exit 0", code == 0 and
              out.startswith("NOTHING TO BACK UP: the Table Registry lists no table yet; nothing to back up yet.")
              and not backups(local) and c2 == 0 and o2.startswith("NOTHING TO BACK UP: the Table Registry lists no table")
              and "Next:" not in out + o2, "exit 0 twice, no Next",
              "exits %s %s: %s | %s" % (code, c2, out[-300:], o2[-300:]))

    # the scheduled run, Documents, and prepare-schedule
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        os.makedirs(os.path.join(home, "Documents", "vault"))
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 4)])
        env["HOME"] = home
        vault_state = os.path.join(home, "Documents", "vault", "registry-state.json")
        shutil.copy(state, vault_state)
        cfg, local, off = configure(tmp, env, vault_state)
        code, out = run(["run", "--config", cfg, "--scheduled"], env, tmp)
        check("B11 scheduled run refuses a state file in Documents", code == 2 and "inside" in out and
              "Documents" in out and "prepare-schedule" in out and not backups(local), "exit 2, Next names prepare-schedule",
              "exit %s: %s" % (code, out[-300:]))
        os.symlink(os.path.join(home, "Documents"), os.path.join(home, "docs-link"))
        c = json.loads(Path(cfg).read_text())
        c.update(state=state, offsite=os.path.join(home, "docs-link", "vault"))
        Path(tmp, "linked.json").write_text(json.dumps(c))
        code, out = run(["run", "--config", os.path.join(tmp, "linked.json"), "--scheduled"], env, tmp)
        check("B11 scheduled run refuses an off-machine folder reached through a link into Documents",
              code == 2 and "off-machine folder" in out and not backups(local), "exit 2",
              "exit %s: %s" % (code, out[-300:]))
        code, out = run(["run", "--config", cfg, "--scheduled"], env, os.path.join(home, "Documents"))
        check("B11 scheduled run refuses a working folder in Documents", code == 2 and "working folder" in out,
              "exit 2", "exit %s: %s" % (code, out[-200:]))
        code, out = run(["prepare-schedule", "--config", cfg, "--home", os.path.join(home, "Documents", "sched")],
                        env, tmp)
        check("B13 prepare-schedule refuses a home in Documents", code == 2 and not os.path.exists(
            os.path.join(home, "Documents", "sched")), "exit 2", "exit %s: %s" % (code, out[-200:]))
        sched = os.path.join(home, "Library", "Application Support", "my-second-brain", "backup")
        code, out = run(["prepare-schedule", "--config", cfg, "--home", sched], env, tmp)
        files = sorted(str(p.relative_to(sched)) for p in Path(sched).rglob("*") if p.is_file()) if os.path.isdir(sched) else []
        want = [".installed.json", "backup-config.json", "backup/backup.py", "com.my-second-brain.backup.plist",
                "registry-state.json", "registry/registry-schema.json", "registry/registry.py"]
        plist = {}
        if os.path.isfile(os.path.join(sched, "com.my-second-brain.backup.plist")):
            with open(os.path.join(sched, "com.my-second-brain.backup.plist"), "rb") as fh:
                plist = plistlib.load(fh)
        pargs = plist.get("ProgramArguments", [])
        scfg = json.loads(Path(sched, "backup-config.json").read_text()) if files else {}
        check("B13 prepare-schedule writes the copy and the plist, loads nothing",
              code == 0 and files == want and pargs[2:] == ["run", "--config", os.path.join(sched, "backup-config.json"),
                                                            "--scheduled", "--if-due", "20"]
              and plist.get("StartInterval") == 3600 and plist.get("RunAtLoad") is True
              and plist.get("WorkingDirectory") == sched
              and scfg.get("state") == os.path.join(sched, "registry-state.json")
              and not os.path.exists(os.path.join(home, "Library", "LaunchAgents")),
              "%d files, hourly with --if-due 20, nothing in LaunchAgents" % len(files),
              "exit %s, files %s, args %s: %s" % (code, files, pargs, out[-300:]))
        if files == want:
            proc = subprocess.run([sys.executable, os.path.join(sched, "backup", "backup.py"), "run", "--config",
                                   os.path.join(sched, "backup-config.json"), "--scheduled"],
                                  capture_output=True, text=True, env=env, cwd=sched, timeout=120)
            check("B13 the scheduled copy runs on its own", proc.returncode == 0 and
                  proc.stdout.startswith("BACKED UP: 1 Source table(s), 4 row(s)"), proc.stdout.splitlines()[0][:60],
                  "exit %s: %s" % (proc.returncode, (proc.stdout + proc.stderr)[-300:]))
    check("B no traceback in the lark-cli fault runs", not crashed, "none", "a traceback was printed")


# [part T: attachment files, U34]

def add_attachment(env, state, tid, rec_no, tok, size=55):
    st = json.loads(Path(state).read_text())
    lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
    raw = os.urandom(size)
    rec = lark["bases"][st["data_hub_base"]["token"]]["tables"][tid]["records"]["rec%s%05d" % (tid[-4:], rec_no)]
    rec["Files"] = (rec.get("Files") or []) + [{"file_token": tok, "name": tok + ".pdf", "size": size}]
    lark.setdefault("attach_files", {})[tok] = raw.hex()
    Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
    return raw


def flip(path):
    with open(path, "r+b") as fh:
        fh.seek(5)
        b = fh.read(1)
        fh.seek(5)
        fh.write(bytes([b[0] ^ 1]))


def part_attachments(schema):
    import hashlib
    with tempfile.TemporaryDirectory() as tmp:
        env, state, ids = build_fake(tmp, [("Order", "Source", True, 6, 3), ("Customer", "Source", True, 2, 1),
                                           ("Copy", "Mirror", False, 2, 1)])
        cfg, local, off = configure(tmp, env, state)
        # Run from a folder that is neither backup folder, as an end-of-day
        # run from the vault does: lark-cli's output-path rule must still hold.
        elsewhere = os.path.join(tmp, "elsewhere")
        os.makedirs(elsewhere)
        _run = run
        run_ = lambda a, en, cwd: _run(a, en, elsewhere)
        log = os.path.join(tmp, "dl.log")
        e = dict(env, FAKE_DL_LOG=log)
        fetched = lambda: Path(log).read_text().split() if os.path.exists(log) else []
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        raw = {t: bytes.fromhex(h) for t, h in lark["attach_files"].items()}
        mirror = [t for t in raw if ids["Copy"][-4:] in t]
        mine = sorted(t for t in raw if t not in mirror)

        code, out = run_(["run", "--config", cfg], e, tmp)
        stamp = backups(local)[-1] if backups(local) else None
        man = json.loads(Path(local, stamp, "manifest.json").read_text()) if stamp else {}
        att = {a["token"]: a for a in man.get("attachments", [])}
        def stored(root, t):
            path = os.path.join(root, "attachments", t[:2], t)
            return Path(path).read_bytes() if os.path.isfile(path) else None
        same = all(stored(local, t) == raw[t] and stored(off, t) == raw[t] for t in mine)
        sha_ok = all(att[t]["sha256"] == hashlib.sha256(raw[t]).hexdigest() and att[t]["size"] == len(raw[t])
                     and att[t]["path"] == os.path.join("attachments", t[:2], t) for t in mine if t in att)
        index = json.loads(Path(local, "attachments", "index.json").read_text()) if code == 0 else {}
        check("T1 attachment files saved in both copies, keyed by token, listed in the manifest",
              code == 0 and "6 attachment file(s) (6 fetched this run" in out and sorted(att) == mine
              and same and sha_ok and sorted(index) == mine and sorted(fetched()) == mine
              and not any(stored(local, t) for t in mirror),
              "6 files, both copies byte-equal to Lark's, SHA-256 and size in the manifest; the Mirror's not fetched",
              "exit %s, manifest %s, same %s, sha %s, index %s, fetched %s: %s" % (
                  code, sorted(att), same, sha_ok, sorted(index), fetched(), out[-300:]))

        n0 = len(fetched())
        code, out = run_(["run", "--config", cfg], e, tmp)
        check("T2 a second run fetches nothing again", code == 0 and "6 attachment file(s) (0 fetched this run"
              in out and len(fetched()) == n0, "0 fetched, no download call", "exit %s, downloads %d -> %d: %s"
              % (code, n0, len(fetched()), out[-300:]))

        new = "ZZtokNEWFILE001"
        add_attachment(env, state, ids["Order"], 4, new)
        code, out = run_(["run", "--config", cfg], e, tmp)
        check("T3 only the new file is fetched", code == 0 and "7 attachment file(s) (1 fetched this run" in out
              and fetched()[n0:] == [new], "1 fetched: %s" % new, "exit %s, fetched %s: %s"
              % (code, fetched()[n0:], out[-300:]))

        gone_local, gone_off = mine[0], mine[1]
        for path in (os.path.join(local, "attachments", gone_local[:2], gone_local),
                     os.path.join(off, "attachments", gone_off[:2], gone_off)):
            if os.path.exists(path):
                os.remove(path)
        n1 = len(fetched())
        code, out = run_(["run", "--config", cfg], e, tmp)
        check("T4 a file missing here is fetched again; one missing off-machine is copied, not fetched",
              code == 0 and fetched()[n1:] == [gone_local] and stored(local, gone_local) == raw[gone_local]
              and stored(off, gone_off) == raw[gone_off], "refetched %s, recopied %s" % (gone_local, gone_off),
              "exit %s, fetched %s: %s" % (code, fetched()[n1:], out[-300:]))

        code, out = run_(["verify", "--config", cfg], e, tmp)
        victim = os.path.join(off, "attachments", mine[2][:2], mine[2])
        if os.path.exists(victim):
            flip(victim)
        code2, out2 = run_(["verify", "--config", cfg], e, tmp)
        if os.path.exists(victim):
            flip(victim)
        check("T5 verify checks every attachment's SHA-256 in both copies", code == 0 and "7 attachment file(s)"
              in out and code2 == 1 and mine[2] in out2 and has_next(out2),
              "clean: exit 0; one flipped byte off-machine: exit 1 naming the token",
              "exit %s/%s: %s | %s" % (code, code2, out[-200:], out2[-200:]))

        good = last_run(local).get("last_good")
        before_l, before_o = backups(local), backups(off)
        index_path = Path(local, "attachments", "index.json")
        if not index_path.exists():
            fail("T6-T11 attachment failures", "no attachment index after the clean runs; skipped")
            return
        idx_before = json.loads(index_path.read_text())

        def unchanged(where, code, out, want_code, words):
            idx = json.loads(Path(local, "attachments", "index.json").read_text())
            lr = last_run(local)
            return (code == want_code and words in out and has_next(out) and backups(local) == before_l
                    and backups(off) == before_o and lr.get("last_good") == good and lr.get("result") == "failed"
                    and idx == idx_before and "Traceback" not in out)

        bad_tok = "ZZtokBADFILE0001"
        add_attachment(env, state, ids["Customer"], 1, bad_tok)
        code, out = run_(["run", "--config", cfg], dict(e, FAKE_DL_FAIL=bad_tok), tmp)
        check("T6 one file Lark never answers for with a code still fails the whole run (a refusal with a code keeps "
              "the rest since round 8 R36: dev/step23-round8-accept.py)", unchanged("T6", code, out, 3,
              "could not be fetched"), "exit 3, Next, no new backup, last_good and index unchanged",
              "exit %s: %s" % (code, out[-400:]))
        n2 = len(fetched())
        code, out = run_(["run", "--config", cfg], dict(e, FAKE_DL_SHORT=bad_tok), tmp)
        check("T7 a file that comes down short is retried, then fails the run", unchanged("T7", code, out, 3,
              "came down as") and fetched()[n2:] == [bad_tok] * 3, "three tries, exit 3, nothing kept",
              "exit %s, tries %s: %s" % (code, fetched()[n2:], out[-400:]))
        code, out = run_(["run", "--config", cfg], dict(e, MSB_BACKUP_TEST_FAULT="local-attach-corrupt"), tmp)
        check("T8 a fetched file changed before read-back: run fails, not kept as good",
              unchanged("T8", code, out, 1, "did not read back"), "exit 1", "exit %s: %s" % (code, out[-400:]))
        code, out = run_(["run", "--config", cfg], dict(e, MSB_BACKUP_TEST_FAULT="offsite-attach-corrupt"), tmp)
        lr = last_run(local)
        check("T9 the off-machine copy of a file differs: run fails, last_good and index unchanged",
              code == 1 and "off-machine copy did not read back" in out and has_next(out)
              and lr.get("last_good") == good and json.loads(Path(local, "attachments", "index.json").read_text())
              == idx_before, "exit 1", "exit %s: %s" % (code, out[-400:]))
        code, out = run_(["run", "--config", cfg], e, tmp)
        code2, out2 = run_(["verify", "--config", cfg], e, tmp)
        check("T10 the next clean run repairs it and both copies verify", code == 0 and "8 attachment file(s)"
              in out and code2 == 0 and stored(off, bad_tok) is not None and bad_tok in json.loads(
                  Path(local, "attachments", "index.json").read_text()),
              "8 files, verify exit 0", "exit %s/%s: %s | %s" % (code, code2, out[-300:], out2[-300:]))
        probs = all_named_are_good(local) + all_named_are_good(off)
        check("T11 every backup-named folder in either place is complete, attachments included", not probs,
              "%d backups each side" % len(backups(local)), "; ".join(probs[:3]))


# [part R: the Row count refresh after a good backup, ruling C3]

def registry_cli(args, env, cwd):
    proc = subprocess.run([sys.executable, str(REGISTRY), "--lark-bin", DLFAKE] + args,
                          capture_output=True, text=True, env=env, cwd=cwd, timeout=120)
    return proc.returncode, proc.stdout + proc.stderr


def part_rowcount(schema):
    with tempfile.TemporaryDirectory() as tmp:
        env, state, ids = build_fake(tmp, [("Order", "Source", True, 7, 2), ("Customer", "Source", False, 2),
                                           ("Copy", "Mirror", False, 4)])
        cfg, local, off = configure(tmp, env, state)
        def row(name):
            st = json.loads(Path(state).read_text())
            lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
            recs = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"]
            return next(r for r in recs.values() if r.get("Table") == name)
        before = {n: dict(row(n)) for n in ("Order", "Customer", "Copy")}
        code, out = run(["run", "--config", cfg], env, tmp)
        after = {n: dict(row(n)) for n in ("Order", "Customer", "Copy")}
        others_same = all({k: v for k, v in after[n].items() if k != "Row count"} ==
                          {k: v for k, v in before[n].items() if k != "Row count"} for n in after)
        c2, o2 = registry_cli(["tables", "--state", state], env, tmp)
        check("R1 after a good backup every row's Row count is refreshed, the Mirror's from Lark's own count",
              code == 0 and "Row count refreshed in the Table Registry: 'Order' 7, 'Customer' 2, 'Copy' 4." in out
              and row_counts(env, state) == {"Order": 7, "Customer": 2, "Copy": 4} and others_same
              and c2 == 0 and re.search(r"Order\s+Source\s+rows 7", o2) and re.search(r"Customer\s+Source\s+rows 2", o2)
              and re.search(r"Copy\s+Mirror\s+rows 4", o2),
              "Order 7, Customer 2, the Mirror Copy 4 (records_count), no other column moved; registry.py tables shows them",
              "exit %s, counts %s, others same %s: %s | %s" % (code, row_counts(env, state), others_same,
                                                               out[-300:], o2[-300:]))

        recs_path = env["FAKE_LARK_STATE"]
        lark = json.loads(Path(recs_path).read_text())
        hub = json.loads(Path(state).read_text())["data_hub_base"]["token"]
        recs = lark["bases"][hub]["tables"][ids["Order"]]["records"]
        recs["recADDED00001"] = {"Name": "added", "Amount": 1}
        Path(recs_path).write_text(json.dumps(lark))
        old_good = last_run(local).get("last_good")
        time.sleep(1.1)
        code, out = run(["run", "--config", cfg], dict(env, FAKE_UPSERT_FAIL="1"), tmp)
        lr = last_run(local)
        nxt = re.findall(r"`([^`]*set-row-count[^`]*)`", out)
        check("R2 a refresh Lark refuses: the good backup stays good, exit 0, a WARNING and a Next line",
              code == 0 and out.startswith("BACKED UP: 2 Source table(s), 10 row(s)")
              and "WARNING: the run is good, but the Table Registry's Row count for 'Order' was not refreshed" in out
              and "\nNext: " in out and len(nxt) == 1 and lr.get("result") == "ok"
              and lr.get("last_good") and lr.get("last_good") != old_good and lr.get("row_count_warning")
              and row_counts(env, state)["Order"] == 7 and not all_named_are_good(local),
              "exit 0, backup kept and recorded, Order still reads 7, one set-row-count command (only Order moved)",
              "exit %s, last-run %s, next %s: %s" % (code, json.dumps(lr)[:200], nxt, out[-400:]))
        if nxt:
            proc = subprocess.run(nxt[0], shell=True, capture_output=True, text=True, env=env, cwd=tmp, timeout=120)
            check("R3 the Next command finishes the refresh", proc.returncode == 0 and
                  "Row count is 8, read back" in proc.stdout and row_counts(env, state)["Order"] == 8,
                  "Order now 8", "exit %s: %s" % (proc.returncode, (proc.stdout + proc.stderr)[-300:]))
        code, out = run(["run", "--config", cfg], env, tmp)
        check("R4 the next good run clears the warning and writes nothing already current",
              code == 0 and "row_count_warning" not in last_run(local)
              and "Row count already current in the Table Registry for 3 table(s)." in out
              and row_counts(env, state) == {"Order": 8, "Customer": 2, "Copy": 4},
              "warning gone, 3 current", "exit %s, last-run %s: %s" % (code, json.dumps(last_run(local))[:200], out[-300:]))

        # F3: a Mirror's count follows the software that feeds it, backed up or not.
        lark = json.loads(Path(recs_path).read_text())
        lark["bases"][hub]["tables"][ids["Copy"]]["records"].update(
            {"recMIRROR%04d" % i: {"Name": "fed %d" % i} for i in range(3)})
        Path(recs_path).write_text(json.dumps(lark))
        time.sleep(1.1)
        code, out = run(["run", "--config", cfg], env, tmp)
        check("R6 a Mirror that grew gets its new count; the tables already current are not written",
              code == 0 and "Row count refreshed in the Table Registry: 'Copy' 7; 2 already current." in out
              and row_counts(env, state) == {"Order": 8, "Customer": 2, "Copy": 7}
              and "'Copy'" not in json.dumps(json.loads(Path(local, backups(local)[-1], "manifest.json").read_text())["tables"]),
              "Copy 7, not backed up", "exit %s, counts %s: %s" % (code, row_counts(env, state), out[-300:]))

        c1, o1 = registry_cli(["set-row-count", "--state", state, "--table-id", "tblNOPE00000", "--count", "3"], env, tmp)
        c2, o2 = registry_cli(["set-row-count", "--state", state, "--table-id", ids["Order"], "--count", "-1"], env, tmp)
        check("R5 set-row-count refuses a Table ID with no row and a negative count",
              c1 == 1 and "holds 0 rows" in o1 and "Next: " in o1 and c2 == 2 and "never negative" in o2
              and row_counts(env, state)["Order"] == 8, "exit 1 with Next; exit 2", "exits %s %s: %s | %s"
              % (c1, c2, o1[-200:], o2[-200:]))

    # F3: nothing to back up still refreshes the Mirrors
    with tempfile.TemporaryDirectory() as tmp:
        env, state, ids = build_fake(tmp, [("Shop orders", "Mirror", False, 3), ("Bank lines", "Mirror", False, 0)])
        cfg, local, off = configure(tmp, env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        lr = last_run(local)
        check("R7 nothing to back up: exit 0, no backup, and every Mirror's Row count refreshed",
              code == 0 and out.startswith("NOTHING TO BACK UP") and not backups(local)
              and "Row count refreshed in the Table Registry: 'Shop orders' 3, 'Bank lines' 0." in out
              and row_counts(env, state) == {"Shop orders": 3, "Bank lines": 0} and lr.get("result") == "nothing"
              and "row_count_warning" not in lr, "Shop orders 3, Bank lines 0",
              "exit %s, counts %s, last-run %s: %s" % (code, row_counts(env, state), json.dumps(lr)[:200], out[-300:]))
        code, out = run(["run", "--config", cfg], dict(env, FAKE_UPSERT_FAIL="1"), tmp)
        check("R8 nothing to back up, counts current: no write at all, even with Lark refusing writes",
              code == 0 and "Row count already current in the Table Registry for 2 table(s)." in out
              and "WARNING" not in out, "2 current", "exit %s: %s" % (code, out[-300:]))
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        hub = json.loads(Path(state).read_text())["data_hub_base"]["token"]
        lark["bases"][hub]["tables"][ids["Bank lines"]]["records"]["recBANK0001"] = {"Name": "fed"}
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        code, out = run(["run", "--config", cfg], dict(env, FAKE_UPSERT_FAIL="1"), tmp)
        lr = last_run(local)
        nxt = re.findall(r"`([^`]*set-row-count[^`]*)`", out)
        check("R8 nothing to back up, a refresh Lark refuses: exit 0, WARNING, Next names the exact command",
              code == 0 and out.startswith("NOTHING TO BACK UP") and "WARNING: the run is good, but the Table "
              "Registry's Row count for 'Bank lines' was not refreshed" in out and len(nxt) == 1
              and "--count 1" in nxt[0] and lr.get("result") == "nothing" and lr.get("row_count_warning"),
              "exit 0, one command", "exit %s, last-run %s: %s" % (code, json.dumps(lr)[:200], out[-300:]))

    # F3: a registry row the refresh cannot place warns, and never fails a good backup
    with tempfile.TemporaryDirectory() as tmp:
        env, state, ids = build_fake(tmp, [("Order", "Source", True, 2), ("Gone", "Mirror", False, None)])
        cfg, local, off = configure(tmp, env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        lr = last_run(local)
        check("R9 a Mirror whose Table ID names no table: backup good, exit 0, WARNING and Next naming check",
              code == 0 and out.startswith("BACKED UP") and "'Order' 2" in out
              and "Row count for 'Gone' was not refreshed: Table ID tblDOESNOTEXIST is not a table in the Data Hub" in out
              and re.search(r"\nNext: run `[^`]*registry\.py[^`]* check --state", out) is not None
              and "once Lark answers" not in out and lr.get("result") == "ok" and lr.get("last_good")
              and lr.get("row_count_warning") and row_counts(env, state)["Order"] == 2,
              "exit 0, Order 2, Gone named", "exit %s, last-run %s: %s" % (code, json.dumps(lr)[:200], out[-300:]))

# [part S]

def part_sweep(schema):
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 450, 2), ("Customer", "Source", True, 3, 1),
                                         ("Copy", "Mirror", False, 2)])
        cfg, local, off = configure(tmp, env, state, lark_bin=NTH)
        base_lark = Path(env["FAKE_LARK_STATE"]).read_text()
        base_state = Path(state).read_text()
        env = dict(env, NTH_COUNTER=os.path.join(tmp, "n"), NTH_MODE="none", NTH_TARGET=DLFAKE,
                   NTH_LOG=os.path.join(tmp, "log"))
        code, out = run(["run", "--config", cfg], env, tmp)
        calls = int(Path(env["NTH_COUNTER"]).read_text())
        log_lines = Path(env["NTH_LOG"]).read_text().splitlines()
        downloads = sum(1 for line in log_lines if "+record-download-attachment" in line)
        # The Row count refresh (C3) is every call after the last download.
        last_dl = max(int(l.split()[0]) for l in log_lines if "+record-download-attachment" in l)
        refresh_from = last_dl + 1
        counts = row_counts(env, state)
        check("S a clean run through the fault wrapper", code == 0 and downloads == 5
              and counts == {"Order": 450, "Customer": 3, "Copy": 2} and calls - last_dl == 9,
              "%d lark-cli calls, %d attachment downloads, the last %d the Row count refresh"
              % (calls, downloads, calls - last_dl),
              "exit %s, counts %s, refresh calls %d: %s" % (code, counts, calls - last_dl, out[-300:]))
        if code != 0:
            return
    for mode in ("blip", "outage"):
        bad = []
        for n in range(1, calls + 1):
            with tempfile.TemporaryDirectory() as tmp:
                lark_json = os.path.join(tmp, "lark.json")
                Path(lark_json).write_text(base_lark)
                st = os.path.join(tmp, "registry-state.json")
                Path(st).write_text(base_state)
                e = dict(os.environ, FAKE_LARK_STATE=lark_json, MSB_BACKUP_RETRY_SLEEP="0,0",
                         NTH_COUNTER=os.path.join(tmp, "n"), NTH_MODE=mode, NTH_AT=str(n),
                         NTH_TARGET=DLFAKE)
                cfg, local, off = configure(tmp, dict(e, NTH_MODE="none"), st, lark_bin=NTH)
                where = "%s N=%d" % (mode, n)
                code, out = run(["run", "--config", cfg], e, os.path.dirname(DLFAKE))
                outs = [out]
                refresh = n >= refresh_from
                if mode == "blip":
                    if code != 0 or not out.startswith("BACKED UP") or "WARNING: the run is good" in out:
                        bad.append("%s: a blip was not retried: exit %s: %s" % (where, code, out[-200:]))
                elif refresh:
                    lr = last_run(local)
                    if code != 0 or not out.startswith("BACKED UP") or "WARNING: the run is good, but" \
                            not in out or "\nNext: " not in out or "set-row-count" not in out \
                            or lr.get("result") != "ok" or not lr.get("last_good") or not lr.get("row_count_warning") \
                            or len(backups(local)) != 1:
                        bad.append("%s: a refresh outage should warn and keep the good backup: exit %s, "
                                   "last-run %s: %s" % (where, code, json.dumps(lr)[:150], out[-250:]))
                else:
                    if code != 3 or not has_next(out):
                        bad.append("%s: outage gave exit %s, Next %s: %s" % (where, code, has_next(out), out[-200:]))
                    lr = last_run(local)
                    if lr.get("result") != "failed" or "last_good" in lr:
                        bad.append("%s: last-run.json after the outage: %s" % (where, json.dumps(lr)[:200]))
                for folder in (local, off):
                    probs = all_named_are_good(folder)
                    if probs:
                        bad.append("%s: a backup-named folder is not complete: %s" % (where, probs[:2]))
                if mode == "outage" and not refresh and backups(local):
                    bad.append("%s: an outage still left a backup named %s" % (where, backups(local)))
                if mode == "outage" and not refresh and os.path.exists(os.path.join(local, "attachments", "index.json")):
                    bad.append("%s: an outage still wrote the attachment index" % where)
                code2, out2 = run(["run", "--config", cfg], dict(e, NTH_MODE="none"), tmp)
                outs.append(out2)
                if code2 != 0 or not out2.startswith("BACKED UP") or last_run(local).get("result") != "ok" \
                        or "5 attachment file(s)" not in out2 or "row_count_warning" in last_run(local) \
                        or row_counts(e, st) != {"Order": 450, "Customer": 3, "Copy": 2}:
                    bad.append("%s: the clean run afterwards: exit %s: %s" % (where, code2, out2[-200:]))
                if any("Traceback" in o for o in outs):
                    bad.append("%s: traceback" % where)
        check("S %s at every lark-cli call" % mode, not bad, "%d positions" % calls,
              "%d problems: %s" % (len(bad), " | ".join(bad[:3])))


def part_sweep_nothing(schema):
    """The NOTHING TO BACK UP path, where the refresh is the only Lark work after the plan (F3)."""
    rows = [("Shop orders", "Mirror", False, 3), ("Bank lines", "Mirror", False, 1)]
    want = {"Shop orders": 3, "Bank lines": 1}
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, rows)
        cfg, local, off = configure(tmp, env, state, lark_bin=NTH)
        base_lark = Path(env["FAKE_LARK_STATE"]).read_text()
        base_state = Path(state).read_text()
        env = dict(env, NTH_COUNTER=os.path.join(tmp, "n"), NTH_MODE="none", NTH_TARGET=DLFAKE,
                   NTH_LOG=os.path.join(tmp, "log"))
        code, out = run(["run", "--config", cfg], env, tmp)
        calls = int(Path(env["NTH_COUNTER"]).read_text())
        log_lines = Path(env["NTH_LOG"]).read_text().splitlines()
        listed = [int(l.split()[0]) for l in log_lines if "+table-list" in l]
        refresh_from = min(listed) if listed else calls + 1
        check("S2 a clean nothing-to-back-up run through the fault wrapper",
              code == 0 and out.startswith("NOTHING TO BACK UP") and row_counts(env, state) == want and listed,
              "%d lark-cli calls, from %d the Row count refresh" % (calls, refresh_from),
              "exit %s, counts %s: %s" % (code, row_counts(env, state), out[-300:]))
        if code != 0:
            return
    for mode in ("blip", "outage"):
        bad = []
        for n in range(1, calls + 1):
            with tempfile.TemporaryDirectory() as tmp:
                lark_json = os.path.join(tmp, "lark.json")
                Path(lark_json).write_text(base_lark)
                st = os.path.join(tmp, "registry-state.json")
                Path(st).write_text(base_state)
                e = dict(os.environ, FAKE_LARK_STATE=lark_json, MSB_BACKUP_RETRY_SLEEP="0,0",
                         NTH_COUNTER=os.path.join(tmp, "n"), NTH_MODE=mode, NTH_AT=str(n), NTH_TARGET=DLFAKE)
                cfg, local, off = configure(tmp, dict(e, NTH_MODE="none"), st, lark_bin=NTH)
                where = "%s N=%d" % (mode, n)
                code, out = run(["run", "--config", cfg], e, os.path.dirname(DLFAKE))
                lr = last_run(local)
                if mode == "blip":
                    if code != 0 or not out.startswith("NOTHING TO BACK UP") or "WARNING" in out \
                            or row_counts(e, st) != want:
                        bad.append("%s: a blip was not retried: exit %s: %s" % (where, code, out[-200:]))
                elif n >= refresh_from:
                    if code != 0 or not out.startswith("NOTHING TO BACK UP") or "WARNING: the run is good, but" \
                            not in out or "\nNext: " not in out or next_runs(out) \
                            or lr.get("result") != "nothing" or not lr.get("row_count_warning"):
                        bad.append("%s: a refresh outage should warn and exit 0: exit %s, last-run %s: %s"
                                   % (where, code, json.dumps(lr)[:150], out[-250:]))
                elif code != 3 or not has_next(out) or lr.get("result") != "failed":
                    bad.append("%s: outage gave exit %s: %s" % (where, code, out[-200:]))
                code2, out2 = run(["run", "--config", cfg], dict(e, NTH_MODE="none"), tmp)
                if code2 != 0 or not out2.startswith("NOTHING TO BACK UP") or "WARNING" in out2 \
                        or "row_count_warning" in last_run(local) or row_counts(e, st) != want:
                    bad.append("%s: the clean run afterwards: exit %s: %s" % (where, code2, out2[-200:]))
                if "Traceback" in out + out2:
                    bad.append("%s: traceback" % where)
        check("S2 %s at every lark-cli call of a nothing-to-back-up run" % mode, not bad, "%d positions" % calls,
              "%d problems: %s" % (len(bad), " | ".join(bad[:3])))


def next_runs(out):
    """Next lines that send the reader back to backup.py (U35 forbids that on a clean run)."""
    return [l for l in out.splitlines() if l.startswith("Next:") and "backup.py" in l]


def set_row_cells(env, state, table, **cells):
    """Write cells straight into one Table Registry row of the fake (a column the fixture has no flag for)."""
    st = json.loads(Path(state).read_text())
    lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
    recs = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["table"]]["records"]
    for rec in recs.values():
        if rec.get("Table") == table:
            rec.update({k.replace("_", " "): v for k, v in cells.items()})
    Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))


def part_mirrors_only(schema):
    """U35: a Table Registry with no Source table is clean, run and verify alike, with no loop."""
    with tempfile.TemporaryDirectory() as tmp:
        env, state, ids = build_fake(tmp, [("Shop orders", "Mirror", False, 3), ("Ledger", "Mirror", False, 2),
                                           ("Bank lines", "Mirror", False, 1)])
        set_row_cells(env, state, "Shop orders", Source_system="Shopify")
        set_row_cells(env, state, "Ledger", Source_system="Xero")
        set_row_cells(env, state, "Bank lines", Source_system="Shopify")
        cfg, local, off = configure(tmp, env, state)
        c0, o0 = run(["verify", "--config", cfg], env, tmp)
        check("U0 verify before any run still says to run first (not a loop: no run has looked yet)",
              c0 == 5 and has_next(o0) and "run" in o0.split("Next:")[1], "exit 5, Next run",
              "exit %s: %s" % (c0, o0[-300:]))
        outs, codes = [], []
        for verb in ("run", "verify", "run", "verify", "status"):
            c, o = run([verb, "--config", cfg], env, tmp)
            codes.append(c)
            outs.append(o)
        line = ("NOTHING TO BACK UP: everything here is a copy; the originals are in Shopify and Xero; "
                "nothing to back up yet.")
        check("U1 Mirrors only: run says one plain line naming where the originals are, exit 0, no Next",
              codes[0] == 0 and outs[0].splitlines()[0] == line and "Next:" not in outs[0] and not backups(local)
              and last_run(local).get("result") == "nothing", line,
              "exit %s: %s" % (codes[0], outs[0][-300:]))
        check("U2 Mirrors only: verify exits 0 with the same line, no Next back to run",
              codes[1] == 0 and len(outs[1].strip().splitlines()) == 1
              and outs[1].startswith("NOTHING TO BACK UP: everything here is a copy; the originals are in Shopify "
                                     "and Xero; nothing to back up yet (as the run at ")
              and "Next:" not in outs[1], outs[1].strip()[:90], "exit %s: %s" % (codes[1], outs[1][-300:]))
        check("U3 no loop: run, verify, run, verify, status all exit 0 and none names a Next step",
              codes == [0, 0, 0, 0, 0] and not any("Next:" in o for o in outs) and not any(next_runs(o) for o in outs),
              "exits %s" % codes, "exits %s: %s" % (codes, " | ".join(o[-120:] for o in outs)))

        # The first Source table: the schedule's own line backs it up, no extra step.
        st = json.loads(Path(state).read_text())
        hub = st["data_hub_base"]["token"]
        tid = fake(env, "base", "+table-create", "--base-token", hub, "--name", "Orders", "--fields",
                   json.dumps([{"name": "Name", "type": "text"}]))["table"]["id"]
        lark = json.loads(Path(env["FAKE_LARK_STATE"]).read_text())
        lark["bases"][hub]["tables"][tid]["records"].update({"recFIRST%04d" % i: {"Name": "o%d" % i} for i in range(4)})
        Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(lark))
        fake(env, "base", "+record-upsert", "--base-token", st["registry_base"]["token"], "--table-id",
             st["tables"]["table"], "--json", json.dumps({"Table": "Orders", "Table ID": tid, "Role": ["Source"],
                                                          "Backup": True}))
        c1, o1 = run(["run", "--config", cfg, "--if-due", "20"], env, tmp)
        c2, o2 = run(["verify", "--config", cfg], env, tmp)
        check("U4 the first Source table is backed up by the next run (even --if-due 20), no extra step",
              c1 == 0 and o1.startswith("BACKED UP: 1 Source table(s), 4 row(s)") and len(backups(local)) == 1
              and c2 == 0 and o2.startswith("READ BACK:") and last_run(local).get("last_good")
              and row_counts(env, state).get("Orders") == 4, "backed up, read back",
              "exits %s %s: %s | %s" % (c1, c2, o1[-300:], o2[-300:]))

    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Shop orders", "Mirror", False, 3), ("Bank lines", "Mirror", False, 1)])
        set_row_cells(env, state, "Shop orders", Source_system="Shopify")
        cfg, local, off = configure(tmp, env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        c2, o2 = run(["verify", "--config", cfg], env, tmp)
        check("U5 a Mirror with no Source system is still named plainly; verify stays clean",
              code == 0 and out.splitlines()[0] == "NOTHING TO BACK UP: everything here is a copy; the originals "
              "are in Shopify (and wherever the Mirrors with no Source system come from); nothing to back up yet."
              and c2 == 0 and "Next:" not in out + o2, out.splitlines()[0][:90] if out else "",
              "exits %s %s: %s | %s" % (code, c2, out[-300:], o2[-300:]))


def bad_lark(tmp, label, body):
    """A lark-cli stand-in: a wrapper around a small Python script."""
    script = Path(tmp, label + "-lark-cli.py")
    script.write_text(body)
    wrapper = Path(tmp, label + "-lark-cli")
    wrapper.write_text("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, script))
    wrapper.chmod(0o755)
    return str(wrapper)


def config_with(tmp, cfg, label, **changes):
    path = os.path.join(tmp, label + ".json")
    Path(path).write_text(json.dumps(dict(json.loads(Path(cfg).read_text()), **changes)))
    return path


def next_line(out):
    lines = [l for l in out.splitlines() if l.startswith("Next: ")]
    return lines[-1] if lines else None


NOT_CONFIGURED = ("import json,sys\nprint(json.dumps({'ok': False, 'error': {'message': 'not configured'}}))\n"
                  "sys.exit(1)\n")


def part_failed_last_run(schema):
    """F5: verify after a failed last run reads back the last good backup (exit 0) and says plainly
    that the last run failed, when, with that run's Next line; status agrees."""
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 3)])
        cfg, local, off = configure(tmp, env, state)
        c0, o0 = run(["run", "--config", cfg], env, tmp)
        good = last_run(local)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        check("F5a after a good run verify says nothing about a failure",
              c0 == 0 and cv == 0 and ov.startswith("READ BACK:") and "FAILED" not in ov and "Next:" not in ov,
              "exit 0, one READ BACK line", "exits %s %s: %s" % (c0, cv, ov[-300:]))

        # round 2's slip: lark-cli with no login on this HOME ("not configured")
        broken = config_with(tmp, cfg, "broken", lark_bin=bad_lark(tmp, "unset", NOT_CONFIGURED))
        cf, of = run(["run", "--config", broken], env, tmp)
        lr = last_run(local)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        cs, os_ = run(["status", "--config", cfg], env, tmp)
        stamp = good.get("last_good_stamp")
        want = ("LAST RUN FAILED: The last run, at %s, failed: %s. The backup read back above (%s) is older "
                "than that run, so anything changed in Lark since %s is not in it."
                % (lr.get("last_run"), (lr.get("message") or "").rstrip(". "), stamp, good.get("last_good")))
        check("F5b a failed run is recorded as failed, last_good kept",
              cf == 3 and lr.get("result") == "failed" and "not configured" in (lr.get("message") or "")
              and lr.get("last_good") == good.get("last_good") and next_line(of) == "Next: %s" % lr.get("next"),
              "exit 3, last_good kept", "exit %s, last-run %s: %s" % (cf, json.dumps(lr)[:300], of[-300:]))
        check("F5c verify after a failed run: reads the last good backup back, exit 0, and says plainly the "
              "last run failed, when, with that run's Next line",
              cv == 0 and ov.startswith("READ BACK: backup %s" % stamp) and want in ov
              and next_line(ov) == "Next: %s" % lr.get("next") and next_line(of) == next_line(ov),
              "READ BACK + LAST RUN FAILED + the failed run's Next",
              "exit %s: %s | want %s" % (cv, ov[-500:], want))
        check("F5d status agrees: same run, same time, same reason, same Next line",
              cs == 1 and ("Last run: %s, failed: %s" % (lr.get("last_run"), lr.get("message"))) in os_
              and ("Last good backup: %s" % good.get("last_good")) in os_
              and next_line(os_) == next_line(ov) and lr.get("last_run") in ov,
              "status exit 1 with the same Next as verify",
              "exit %s: %s | verify %s" % (cs, os_[-300:], ov[-300:]))

        # the next good run clears it, in both verbs
        c2, o2 = run(["run", "--config", cfg], env, tmp)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        cs, os_ = run(["status", "--config", cfg], env, tmp)
        check("F5e a good run after the failure clears it in verify and status",
              c2 == 0 and cv == 0 and cs == 0 and "FAILED" not in ov + os_ and "Next:" not in ov + os_
              and ov.startswith("READ BACK: backup %s" % last_run(local).get("last_good_stamp")),
              "both clean", "exits %s %s %s: %s | %s" % (c2, cv, cs, ov[-200:], os_[-200:]))

        # a SKIPPED run (busy lock) does not hide the failure: it is not a run that looked
        run(["run", "--config", broken], env, tmp)
        with open(os.path.join(local, ".backup.lock"), "a+") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            ck, ok_ = run(["run", "--config", cfg], env, tmp)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        check("F5f a run SKIPPED by the lock leaves the failure on record for verify",
              ck == 0 and ok_.startswith("SKIPPED:") and cv == 0 and "LAST RUN FAILED: " in ov,
              "still reported", "exits %s %s: %s" % (ck, cv, ov[-300:]))

        # stopped by Ctrl-C mid-run: a failed run too
        hang = config_with(tmp, cfg, "hang", lark_bin=bad_lark(tmp, "hang", "import time\ntime.sleep(600)\n"),
                           lark_timeout=300)
        run(["run", "--config", cfg], env, tmp)
        proc = subprocess.Popen([sys.executable, str(BACKUP), "run", "--config", hang], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, env=env, cwd=tmp)
        time.sleep(3)
        proc.send_signal(signal.SIGINT)
        try:
            oi = proc.communicate(timeout=60)[0]
        except subprocess.TimeoutExpired:
            proc.kill()
            oi = proc.communicate()[0] + " [had to be killed]"
        lr = last_run(local)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        cs, os_ = run(["status", "--config", cfg], env, tmp)
        check("F5g a run stopped with Ctrl-C is recorded as failed; verify and status both say so",
              proc.returncode == 1 and oi.startswith("FAILED: the backup was stopped") and lr.get("result") == "failed"
              and "stopped before it finished" in (lr.get("message") or "") and cv == 0
              and "LAST RUN FAILED: " in ov and cs == 1 and next_line(ov) == next_line(os_) == "Next: run it again.",
              "exit 1, recorded", "exit %s: %s | last-run %s | %s | %s"
              % (proc.returncode, oi[-200:], json.dumps(lr)[:200], ov[-200:], os_[-200:]))

    # failed before any backup existed: verify says both, and points at the failed run's Next
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 3)])
        cfg, local, off = configure(tmp, env, state)
        broken = config_with(tmp, cfg, "broken", lark_bin=bad_lark(tmp, "unset", NOT_CONFIGURED))
        cf, of = run(["run", "--config", broken], env, tmp)
        lr = last_run(local)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        cs, os_ = run(["status", "--config", cfg], env, tmp)
        check("F5h failed with no backup yet: verify exit 5 says there is none and the last run failed, "
              "with that run's Next; status agrees",
              cf == 3 and cv == 5 and ("there is no backup in %s yet; and the last run, at %s, failed: "
                                       % (local, lr.get("last_run"))) in ov and "not configured" in ov
              and next_line(ov) == next_line(of) == next_line(os_) and cs == 1
              and "Last good backup: none yet" in os_,
              "exit 5, the failed run's Next", "exits %s %s %s: %s | %s" % (cf, cv, cs, ov[-300:], os_[-300:]))


FIX_NEXT = "Next: run configure again with --lark-bin <the path `command -v lark-cli` prints>: `python3 "


def part_lark_bin(schema):
    """Round 3 F5: a lark-cli path that is missing or cannot be run is not Lark's fault, and the
    Next line says to run configure again with the path `command -v lark-cli` prints; never "once Lark
    answers". verify, status (the morning read) pass the same Next line through. Since round 8c (R8bJ-F7) a
    run says "lark-cli could not start on this computer", exit 6; configure and prepare-schedule keep exit 2."""
    with tempfile.TemporaryDirectory() as tmp:
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 3)])
        cfg, local, off = configure(tmp, env, state)
        c0, _ = run(["run", "--config", cfg], env, tmp)
        n0 = backups(local)
        gone = os.path.join(tmp, "old-node", "bin", "lark-cli")
        stale = config_with(tmp, cfg, "stale", lark_bin=gone)
        c1, o1 = run(["run", "--config", stale], env, tmp)
        lr = last_run(local)
        check("L1 a lark-cli path that is not there: exit 6 (round 8c), Next runs configure again with the path "
              "`command -v lark-cli` prints, never 'once Lark answers', nothing written",
              c0 == 0 and c1 == 6 and ("lark-cli could not start on this computer: %s is not there" % gone) in o1
              and (next_line(o1) or "").startswith(FIX_NEXT) and " configure --state " in o1
              and "--local " in o1 and "--offsite " in o1
              and "--lark-bin <the path `command -v lark-cli` prints>`." in o1
              and "once Lark answers" not in o1 and "Traceback" not in o1 and backups(local) == n0
              and lr.get("result") == "failed" and "Next: %s" % lr.get("next") == next_line(o1),
              "exit 6, configure again", "exit %s: %s" % (c1, o1[-500:]))

        cv, ov = run(["verify", "--config", cfg], env, tmp)
        cs, os_ = run(["status", "--config", cfg], env, tmp)
        check("L2 verify and status (the morning read) pass the same Next line through",
              cv == 0 and "LAST RUN FAILED: " in ov and gone in ov and next_line(ov) == next_line(o1)
              and cs == 1 and gone in os_ and next_line(os_) == next_line(o1) and "once Lark answers" not in ov + os_,
              "same Next in run, verify, status", "exits %s %s: %s | %s" % (cv, cs, ov[-300:], os_[-300:]))

        flat = Path(tmp, "not-runnable-lark-cli")
        flat.write_text("not a program\n")
        flat.chmod(0o644)
        c3, o3 = run(["run", "--config", config_with(tmp, cfg, "flat", lark_bin=str(flat))], env, tmp)
        check("L3 a lark-cli that is there but cannot be run: exit 6 (round 8c), the same Next",
              c3 == 6 and "cannot be run" in o3 and (next_line(o3) or "").startswith(FIX_NEXT)
              and "Traceback" not in o3 and "once Lark answers" not in o3, "exit 6",
              "exit %s: %s" % (c3, o3[-400:]))

        # the end-of-day shape names lark-cli on its own command line
        named = os.path.join(tmp, "registry-state-acme.json")
        shutil.copy(state, named)
        cc, oc = run(["configure", "--state", named, "--local", local + "-acme", "--offsite", off,
                      "--lark-bin", str(DLFAKE)], env, tmp)
        c4, o4 = run(["run", "--state", named, "--lark-bin", gone], env, tmp)
        check("L4 the end-of-day command's own --lark-bin is stale: exit 6 (round 8c), Next says to give that "
              "command the new path too", cc == 0 and c4 == 6 and (next_line(o4) or "").startswith(FIX_NEXT)
              and "This command's own --lark-bin named the old path" in o4, "exit 6",
              "exits %s %s: %s" % (cc, c4, o4[-400:]))

        before = Path(cfg).read_text()
        c5, o5 = run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                      "--lark-bin", gone], env, tmp)
        h = os.path.join(tmp, "sched-home")
        c6, o6 = run(["prepare-schedule", "--config", stale, "--home", h], env, tmp)
        check("L5 configure and prepare-schedule refuse a lark-cli that is not there (exit 2), nothing written",
              c5 == 2 and "is not there" in o5 and Path(cfg).read_text() == before
              and next_line(o5) == "Next: run configure again with --lark-bin <the path `command -v lark-cli` prints>."
              and c6 == 2 and (next_line(o6) or "").startswith(FIX_NEXT) and not os.path.exists(h),
              "both exit 2", "exits %s %s: %s | %s" % (c5, c6, o5[-300:], o6[-300:]))

        # lark-cli removed while a run is under way: the first call works, the next finds nothing
        vanish = Path(tmp, "vanishing-lark-cli")
        vanish.write_text("#!/bin/sh\nrm -f \"$0\"\nexec %s \"$@\"\n" % DLFAKE)
        vanish.chmod(0o755)
        c7, o7 = run(["run", "--config", config_with(tmp, cfg, "vanish", lark_bin=str(vanish))], env, tmp)
        check("L6 lark-cli gone in the middle of a run: exit 6 (round 8c), the same Next, not retried as an outage",
              c7 == 6 and not vanish.exists() and (next_line(o7) or "").startswith(FIX_NEXT)
              and "once Lark answers" not in o7 and "Traceback" not in o7 and backups(local) == n0,
              "exit 6", "exit %s: %s" % (c7, o7[-400:]))

        # following the Next line fixes it
        c8, o8 = run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                      "--lark-bin", str(DLFAKE)], env, tmp)
        c9, o9 = run(["run", "--config", cfg], env, tmp)
        cv, ov = run(["verify", "--config", cfg], env, tmp)
        cs, os_ = run(["status", "--config", cfg], env, tmp)
        check("L7 configure again with the right path, and the next run, verify and status are clean",
              c8 == 0 and c9 == 0 and cv == 0 and cs == 0 and "FAILED" not in ov + os_ and "Next:" not in ov + os_,
              "clean", "exits %s %s %s %s: %s | %s" % (c8, c9, cv, cs, o9[-200:], ov[-200:]))


def part_configure_warning(schema):
    """F6: configure warns once, never refuses, about folders a schedule cannot open."""
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        for sub_ in ("Documents", "Desktop", "elsewhere"):
            os.makedirs(os.path.join(home, sub_))
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 2)])
        env["HOME"] = home
        cases = [
            ("local in Documents", os.path.join(home, "Documents", "bk"), os.path.join(home, "elsewhere"),
             ["local folder", "Documents"], 1),
            ("both inside", os.path.join(home, "Documents", "bk"), os.path.join(home, "Desktop"),
             ["local folder", "off-machine folder", "Documents", "Desktop", "are inside"], 1),
            ("both outside", os.path.join(home, "bk"), os.path.join(home, "elsewhere"), [], 0),
        ]
        bad = []
        for i, (label, local, off, words, n_warn) in enumerate(cases):
            cfg = os.path.join(tmp, "cfg%d.json" % i)
            code, out = run(["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off,
                             "--lark-bin", DLFAKE], env, tmp)
            warns = [l for l in out.splitlines() if l.startswith("WARNING")]
            if code != 0 or not os.path.isfile(cfg) or len(warns) != n_warn \
                    or any(w not in " ".join(warns) for w in words) \
                    or (n_warn and "saves that move" not in warns[0]):
                bad.append("%s: exit %s, %d warning(s): %s" % (label, code, len(warns), out[-300:]))
        # a Documents folder reached through a link is still named
        link = os.path.join(home, "elsewhere", "docs-link")
        os.symlink(os.path.join(home, "Documents"), link)
        code, out = run(["configure", "--config", os.path.join(tmp, "cfg9.json"), "--state", state, "--local",
                         os.path.join(link, "bk"), "--offsite", os.path.join(home, "Desktop"), "--lark-bin", DLFAKE],
                        env, tmp)
        warns = [l for l in out.splitlines() if l.startswith("WARNING")]
        if code != 0 or len(warns) != 1 or "Documents" not in warns[0] or "Desktop" not in warns[0]:
            bad.append("through a link: exit %s: %s" % (code, out[-300:]))
        check("B17 configure warns once about a folder in Documents, Desktop or Downloads, and still configures",
              not bad, "one WARNING line per configure, none for folders outside, links followed",
              " | ".join(bad))


# [part P: the app identity, the company computer (HCOS step 17, U37 (6), E)]

APP_SECRET = "app-secret-TEST-not-a-key"
APP_RECORDER = r"""#!%(python)s
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_APP_CALLS"], "a") as fh:
    fh.write(json.dumps({"args": args, "token": os.environ.get("LARKSUITE_CLI_TENANT_ACCESS_TOKEN"),
                         "app": os.environ.get("LARKSUITE_CLI_APP_ID"),
                         "config_dir": os.environ.get("LARKSUITE_CLI_CONFIG_DIR")}) + "\n")
if "--profile" in args or ("--as" in args and args[args.index("--as") + 1] != "bot") \
        or not os.environ.get("LARKSUITE_CLI_TENANT_ACCESS_TOKEN"):
    print(json.dumps({"ok": False, "error": {"message": "fake: an app run used a person's identity"}}))
    sys.exit(1)
os.execv(%(wrapped)r, [%(wrapped)r] + args)
"""
APP_SECURITY = """#!/bin/sh
# find-generic-password -s S -a A -w: the secret for account backup-test only
acct=""
while [ $# -gt 0 ]; do case "$1" in -a) acct="$2"; shift ;; esac; shift; done
[ "$acct" = "backup-test" ] && [ -z "$FAKE_NO_KEY" ] && { echo "%s"; exit 0; }
echo "security: The specified item could not be found in the keychain." >&2
exit 44
""" % APP_SECRET


def token_server():
    import http.server
    import threading
    seen = {"n": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            seen["n"] += 1
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            good = body.get("app_secret") == APP_SECRET and body.get("app_id") == "cli_TEST"
            ans = {"code": 0, "tenant_access_token": "t-app-%d" % seen["n"], "expire": 7200} if good else \
                {"code": 10014, "msg": "app secret invalid"}
            data = json.dumps(ans).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    httpd = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d/token" % httpd.server_address[1], seen, httpd


def part_app(schema):
    tmp = tempfile.mkdtemp(prefix="backup-accept-app-")
    url, seen, httpd = token_server()
    try:
        env, state, ids = build_fake(tmp, STANDARD)
        rec = os.path.join(tmp, "app-lark-cli")
        Path(rec).write_text(APP_RECORDER % {"python": sys.executable, "wrapped": DLFAKE})
        os.chmod(rec, 0o755)
        sec = os.path.join(tmp, "app-security")
        Path(sec).write_text(APP_SECURITY)
        os.chmod(sec, 0o755)
        calls = os.path.join(tmp, "calls.jsonl")
        env = dict(env, FAKE_APP_CALLS=calls)
        local, off = os.path.join(tmp, "local"), os.path.join(tmp, "off")
        os.makedirs(off, exist_ok=True)
        cfg = os.path.join(tmp, "app.json")
        base = ["configure", "--config", cfg, "--state", state, "--local", local, "--offsite", off, "--lark-bin", rec]
        code, out = run(base + ["--app-id", "cli_TEST", "--keychain-account", "backup-test", "--profile", "p"], env, tmp)
        c1 = code == 2 and has_next(out) and not os.path.exists(cfg)
        code, out = run(base + ["--app-id", "sk-ant-TEST-not-a-key", "--keychain-account", "backup-test"], env, tmp)
        c2 = code == 2 and "never the App Secret" in out and not os.path.exists(cfg)
        code, out = run(base + ["--app-id", "cli_TEST"], env, tmp)
        c3 = code == 2 and "--keychain-account" in out and not os.path.exists(cfg)
        check("P1 configure refuses --app-id with --profile, a Secret as the App ID, and no key item; nothing written",
              c1 and c2 and c3, "three refusals, exit 2", "profile %s, secret %s, item %s" % (c1, c2, c3))
        code, out = run(base + ["--app-id", "cli_TEST", "--keychain-account", "backup-test", "--security-bin", sec,
                                "--token-url", url], env, tmp)
        conf = json.loads(Path(cfg).read_text()) if os.path.exists(cfg) else {}
        check("P2 configure records the app identity, never a profile or a secret",
              code == 0 and conf.get("identity") == "app" and conf.get("app_id") == "cli_TEST" and
              not conf.get("profile") and APP_SECRET not in Path(cfg).read_text(),
              "identity app, cli_TEST, key backup-test", "exit %s %s" % (code, out[-200:]))
        before = row_counts(env, state)
        code, out = run(["run", "--config", cfg], env, tmp)
        lines = [json.loads(x) for x in Path(calls).read_text().splitlines()] if os.path.exists(calls) else []
        # Round 8b (Plan Q17 as changed 2026-11-23): the run first asks Lark for its own scopes with
        # `api GET /open-apis/application/v6/scopes`, through the same call as every other, so every call,
        # that one included, ends `--as bot` and none is `auth`.
        every_bot = bool(lines) and all("--profile" not in c["args"] and c["args"][-2:] == ["--as", "bot"] and
                                        c["args"][:1] != ["auth"] and
                                        c["token"] and c["app"] == "cli_TEST" and c["config_dir"] for c in lines)
        check("P3 an app run backs up and reads back, every lark-cli call as the app (--as bot, its token, an empty "
              "config folder, no profile)", code == 0 and "BACKED UP:" in out and every_bot and not all_named_are_good(local)
              and not all_named_are_good(off), "%d calls, all as the app" % len(lines), "exit %s, %s" % (code, out[-300:]))
        check("P4 the app run leaves Row count to the Chief's end-of-day run and says so",
              row_counts(env, state) == before and "left to the Chief's end-of-day backup" in out and
              not any(c["args"][:2] == ["base", "+record-upsert"] for c in lines),
              "no registry write", "counts %s -> %s" % (before, row_counts(env, state)))
        cache = os.path.join(tmp, ".backup-app-token.json")
        leaks = [p for p in [cfg, cache, os.path.join(local, "last-run.json")]
                 if os.path.exists(p) and APP_SECRET in Path(p).read_text()]
        check("P5 the Secret is in no file and no output; the token cache is the owner's only (0600) and reused",
              not leaks and APP_SECRET not in out and os.path.exists(cache) and
              (os.stat(cache).st_mode & 0o777) == 0o600 and seen["n"] == 1,
              "one token request for %d calls" % len(lines), "leaks %s, requests %s" % (leaks, seen["n"]))
        os.unlink(cache)
        code, out = run(["run", "--config", cfg], dict(env, FAKE_NO_KEY="1"), tmp)
        check("P6 no key item: exit 2, the Next line names the key item and install-key, the run is marked failed",
              code == 2 and has_next(out) and "backup-test" in out and "install-key" in out and
              last_run(local).get("result") == "failed", "exit 2", "exit %s %s" % (code, out[-300:]))
        bad = dict(conf, keychain_account="backup-test", app_id="cli_OTHER")
        Path(cfg).write_text(json.dumps(bad))
        code, out = run(["run", "--config", cfg], env, tmp)
        check("P7 Lark refuses the token: exit 3 with a Next line about the Secret, nothing named a backup",
              code == 3 and has_next(out) and "App Secret" in out and not all_named_are_good(local),
              "exit 3", "exit %s %s" % (code, out[-300:]))
        Path(cfg).write_text(json.dumps(conf))
        code, out = run(["run", "--config", cfg, "--profile", "someone"], env, tmp)
        check("P8 --profile on an app backup is refused (exit 2)", code == 2 and has_next(out), "exit 2",
              "exit %s %s" % (code, out[-200:]))
        home = os.path.join(tmp, "sched")
        code, out = run(["prepare-schedule", "--config", cfg, "--home", home], env, tmp)
        sc = json.loads(Path(home, "backup-config.json").read_text()) if code == 0 else {}
        check("P9 prepare-schedule carries the app identity into the scheduled copy (and no path of this run)",
              code == 0 and sc.get("identity") == "app" and sc.get("security_bin") == sec and "_config_path" not in sc,
              "identity app in the copy", "exit %s %s" % (code, out[-300:]))
        proc = subprocess.run([sys.executable, os.path.join(home, "backup", "backup.py"), "run", "--config",
                               os.path.join(home, "backup-config.json"), "--scheduled", "--if-due", "0"],
                              capture_output=True, text=True, env=env, cwd=home, timeout=120)
        code, out = proc.returncode, proc.stdout + proc.stderr
        check("P10 the scheduled copy runs as the app too", code == 0 and "BACKED UP:" in out, "BACKED UP",
              "exit %s %s" % (code, out[-300:]))
    finally:
        httpd.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


# [part C]

def lark(profile, args, cwd=None):
    proc = subprocess.run(["lark-cli"] + args + ["--profile", profile, "--as", "user"],
                          capture_output=True, text=True, timeout=120, cwd=cwd)
    text = proc.stdout or proc.stderr
    env = json.loads(text[text.find("{"):]) if "{" in text else {}
    if not env.get("ok"):
        raise RuntimeError("%s: %s" % (" ".join(args[:3]), json.dumps(env.get("error"))[:300]))
    return env.get("data") or {}


def part_c(state_path, profile):
    if profile == "default" or not profile:
        fail("C profile", "Part C runs only against a named test profile")
        return
    tmp = tempfile.mkdtemp(prefix="backup-accept-live-")
    st = os.path.join(tmp, "registry-state.json")
    shutil.copy(state_path, st)
    os.makedirs(os.path.join(tmp, "off"))
    cfg = os.path.join(tmp, "backup-config.json")
    code, out = run(["configure", "--config", cfg, "--state", st, "--local", os.path.join(tmp, "local"),
                     "--offsite", os.path.join(tmp, "off"), "--profile", profile], dict(os.environ), tmp)
    check("C1 configure", code == 0, "config in %s" % tmp, "exit %s: %s" % (code, out[-300:]))
    if code != 0:
        return
    code, out = run(["run", "--config", cfg], dict(os.environ), tmp, timeout=600)
    print("    live run output:\n      " + "\n      ".join(out.strip().splitlines()))
    check("C2 run backs up and reads back", code == 0 and out.startswith("BACKED UP"), out.splitlines()[0][:100],
          "exit %s: %s" % (code, out[-400:]))
    if code != 0:
        return
    code, out = run(["verify", "--config", cfg], dict(os.environ), tmp)
    check("C3 verify", code == 0 and out.startswith("READ BACK"), out[:80], "exit %s: %s" % (code, out[-300:]))
    local = os.path.join(tmp, "local")
    stamp = backups(local)[-1]
    manifest = json.loads(Path(local, stamp, "manifest.json").read_text())
    hub = json.loads(Path(st).read_text())["data_hub_base"]["token"]
    diffs = []
    for t in manifest["tables"]:
        body = json.loads(Path(local, stamp, t["file"]).read_text())
        data = lark(profile, ["base", "+record-list", "--base-token", hub, "--table-id", t["table_id"],
                              "--limit", "200", "--format", "json"])
        live = {rid: dict(zip(data.get("fields") or [], row))
                for rid, row in zip(data.get("record_id_list") or [], data.get("data") or [])}
        mine = {r["record_id"]: r["values"] for r in body["records"]}
        if live != mine:
            diffs.append("%s: backup %d rows, Lark %d rows" % (t["table"], len(mine), len(live)))
    check("C4 each table file equals an independent read of Lark", not diffs,
          "; ".join("%s %d rows" % (t["table"], t["records"]) for t in manifest["tables"]), "; ".join(diffs))
    import hashlib
    att = manifest.get("attachments", [])
    bad = []
    dl = os.path.join(tmp, "independent")
    os.makedirs(dl, exist_ok=True)
    for a in att:
        out_path = os.path.join(dl, a["token"])
        lark(profile, ["base", "+record-download-attachment", "--base-token", hub, "--table-id", a["table_id"],
                       "--record-id", a["record_id"], "--file-token", a["token"], "--output",
                       "./" + a["token"], "--overwrite"], cwd=dl)
        want = hashlib.sha256(Path(out_path).read_bytes()).hexdigest()
        for root in (local, os.path.join(tmp, "off")):
            got = hashlib.sha256(Path(root, a["path"]).read_bytes()).hexdigest()
            if got != want or a["sha256"] != want:
                bad.append("%s in %s" % (a["token"], root))
    check("C5 every attachment in both copies equals an independent download from Lark", att and not bad,
          "%d file(s): %s" % (len(att), ", ".join("%s (%d bytes)" % (a["name"], a["size"]) for a in att)),
          "%d files, mismatched: %s" % (len(att), bad))
    code, out = run(["run", "--config", cfg], dict(os.environ), tmp, timeout=600)
    print("    second live run:\n      " + "\n      ".join(out.strip().splitlines()))
    check("C6 a second run fetches no attachment again", code == 0 and
          "%d attachment file(s) (0 fetched this run" % len(att) in out, "0 fetched",
          "exit %s: %s" % (code, out[-300:]))
    reg_py = str(REGISTRY)
    proc = subprocess.run([sys.executable, reg_py, "--profile", profile, "tables", "--state", st, "--json"],
                          capture_output=True, text=True, timeout=120)
    try:
        seen = {e["table"]: e["row_count"] for e in json.loads(proc.stdout)["tables"]}
    except (ValueError, KeyError):
        seen = {}
    stj = json.loads(Path(st).read_text())
    tl = lark(profile, ["base", "+table-list", "--base-token", hub])
    tl = tl if isinstance(tl, list) else next((tl[k] for k in ("tables", "items", "data")
                                               if isinstance(tl.get(k), list)), [])
    live_count = {t.get("table_id") or t.get("id"): t.get("records_count") for t in tl}
    rr = lark(profile, ["base", "+record-list", "--base-token", stj["registry_base"]["token"], "--table-id",
                        stj["tables"]["table"], "--limit", "200", "--format", "json"])
    regrows = [dict(zip(rr.get("fields") or [], row)) for row in rr.get("data") or []]
    def text(v):
        v = v[0] if isinstance(v, list) and v else v
        return (v.get("text") or v.get("name")) if isinstance(v, dict) else v
    want = {}
    for row in regrows:
        tid = (text(row.get("Table ID")) or "").strip()
        if tid in live_count:
            want[text(row.get("Table"))] = live_count[tid]
    want.update({t["table"]: t["records"] for t in manifest["tables"]})
    mirrors = [text(r.get("Table")) for r in regrows if text(r.get("Role")) == "Mirror"]
    check("C7 registry.py tables shows every table's Row count, Mirrors at Lark's own records_count",
          want and mirrors and all(seen.get(k) == v for k, v in want.items()),
          "; ".join("%s %s" % kv for kv in want.items()) + " (Mirrors: %s)" % ", ".join(mirrors),
          "tables says %s, want %s, mirrors %s: %s" % (seen, want, mirrors, (proc.stdout + proc.stderr)[-300:]))
    print("    live backup kept at %s" % tmp)


# [part K: the scheduled copy takes a new version (code-status, apply-code), 2026-12-02]

def tree_digest(folder):
    """{relative path: sha256} of every file under folder, for 'nothing changed' checks."""
    import hashlib
    out = {}
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file():
            out[str(p.relative_to(folder))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def old_skill(tmp, tag):
    """The backup and registry scripts as the tag shipped them, laid out as a skill's scripts/ folder."""
    root = os.path.join(tmp, "skill-" + tag, "scripts")
    for rel in ("backup/backup.py", "registry/registry.py", "registry/registry-schema.json"):
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        blob = subprocess.run(["git", "-C", str(REPO), "show", "%s:my-second-brain/scripts/%s" % (tag, rel)],
                              capture_output=True, check=True).stdout
        Path(root, rel).write_bytes(blob)
    return os.path.join(root, "backup", "backup.py")


def part_code(schema):
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        os.makedirs(os.path.join(home, "Library", "LaunchAgents"))
        env, state, _ = build_fake(tmp, [("Order", "Source", True, 4)])
        env["HOME"] = home
        cfg, local, off = configure(tmp, env, state)
        sched = os.path.join(home, "Library", "Application Support", "my-second-brain", "backup")
        old = old_skill(tmp, "v5.0.0")
        proc = subprocess.run([sys.executable, old, "prepare-schedule", "--config", cfg, "--home", sched],
                              capture_output=True, text=True, env=env, cwd=tmp)
        shutil.copy(os.path.join(sched, "com.my-second-brain.backup.plist"), os.path.join(home, "Library", "LaunchAgents"))
        Path(sched, "backup.log").write_text("an earlier scheduled run\n")
        check("K0 a backup schedule installed by v5.0.0, loaded", proc.returncode == 0 and
              not os.path.exists(os.path.join(sched, ".installed.json")), "no install record", proc.stdout[-200:])
        agents_before = tree_digest(os.path.join(home, "Library", "LaunchAgents"))

        # the Chief's state gains an Operations Base after the schedule was prepared
        st = json.loads(Path(state).read_text())
        st_ops = dict(st, operations_base={"token": "bascnOPSFAKE01", "name": "Fixture Co Operations"},
                      operations_tables={"requests": "tblREQ", "sweeps": "tblSWP"})
        Path(state).write_text(json.dumps(st_ops, indent=2))
        before = tree_digest(sched)
        code, out = run(["code-status", "--config", cfg], env, tmp)
        check("K1 code-status finds the schedule from the loaded plist and says it is older, file by file",
              code == 1 and "CODE: older than the skill" in out and "backup/backup.py: differs" in out
              and "before installs kept a record" in out and "Schedule: loaded" in out, "exit 1",
              "exit %s: %s" % (code, out[-500:]))
        check("K2 code-status names the stale registry state copy and what it costs",
              "STATE COPY: older than yours" in out and "the Operations Base" in out and
              "Requests and Sharing Sweeps are not backed up" in out, "Operations named", out[-400:])
        check("K3 code-status gives the words and changes nothing", "apply the new version to my machines" in out
              and "把新版套到我的机器上" in out and tree_digest(sched) == before, "nothing changed", out[-300:])
        run(["run", "--config", cfg], env, tmp)
        code, out = run(["status", "--config", cfg], env, tmp)
        check("K4 status from the skill carries one Code line", "\nCode: the scheduled backup is older than the skill"
              in "\n" + out and "registry state copy is older" in out, "one line", out[-300:])
        code, out = run(["status", "--config", os.path.join(sched, "backup-config.json")], env, tmp)
        check("K4 status of the scheduled copy's own config says nothing about code", "Code:" not in out,
              "silent", out[-300:])
        # an Operations Base the fake does not hold cannot be backed up: put the Chief's state back to one the
        # proof run can back up, still different from the copy (a new key)
        Path(state).write_text(json.dumps(dict(st, intake_base={"token": "bascnINTAKE01", "name": "Intake"}), indent=2))

        # busy: a run holds the lock
        lockfh = open(os.path.join(local, ".backup.lock"), "a+")
        fcntl.flock(lockfh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = tree_digest(sched)
        code, out = run(["apply-code", "--config", cfg], env, tmp)
        lockfh.close()
        check("K5 apply-code refuses while a backup run holds the lock, nothing changed",
              code == 2 and "busy" in out and tree_digest(sched) == before, "exit 2", "exit %s: %s" % (code, out[-300:]))

        code, out = run(["apply-code", "--config", cfg], env, tmp)
        prev = os.path.join(sched, "code.previous")
        check("K6 apply-code swaps in the new code and the new state copy, keeps the old in code.previous",
              code == 0 and out.startswith("APPLIED:") and
              Path(sched, "backup", "backup.py").read_bytes() == BACKUP.read_bytes() and
              Path(prev, "backup", "backup.py").read_bytes() == Path(old).read_bytes() and
              Path(sched, "registry-state.json").read_bytes() == Path(state).read_bytes() and
              os.path.isfile(os.path.join(sched, ".installed.json")) and
              not os.path.exists(os.path.join(sched, "code.new")), "swapped", "exit %s: %s" % (code, out[-600:]))
        check("K7 the proof is one run of the scheduled copy, and code-status then reads current",
              "Proof, one run of the scheduled copy as the schedule runs it: BACKED UP:" in out and
              "CODE: current" in out and "machine-installs" in out, "BACKED UP, current", out[-600:])
        check("K8 apply-code loads nothing and keeps the log and the backups",
              tree_digest(os.path.join(home, "Library", "LaunchAgents")) == agents_before and
              Path(sched, "backup.log").read_text().startswith("an earlier scheduled run") and
              "RELOAD NEEDED" not in out and len(backups(local)) == 1, "LaunchAgents untouched",
              "%s backups %s: %s" % (len(backups(local)), backups(local), out[-900:]))
        cfg_s = json.loads(Path(sched, "backup-config.json").read_text())
        check("K9 the scheduled config now records the Chief's state file",
              cfg_s.get("state_from") == state and cfg_s.get("state") == os.path.join(sched, "registry-state.json"),
              "state_from", str(cfg_s)[:200])
        code, out = run(["apply-code"], env, tmp)
        check("K10 apply-code again: current, nothing changed (and needs no --state now)",
              code == 0 and out.startswith("CURRENT:"), "CURRENT", "exit %s: %s" % (code, out[-300:]))
        with open(os.path.join(sched, "registry", "registry.py"), "a") as fh:
            fh.write("# an edit by hand\n")
        Path(sched, "backup", "notes.py").write_text("x = 1\n")
        code, out = run(["code-status"], env, tmp)
        check("K11 a file edited by hand and a file added are named as such",
              code == 1 and "registry/registry.py: changed by hand" in out and "backup/notes.py: extra" in out,
              "changed by hand, extra", "exit %s: %s" % (code, out[-400:]))
        proc = subprocess.run([sys.executable, os.path.join(sched, "backup", "backup.py"), "code-status", "--home", sched],
                              capture_output=True, text=True, env=env, cwd=sched)
        check("K12 the scheduled copy refuses to judge itself", proc.returncode == 2 and "scheduled copy itself" in proc.stdout,
              "exit 2", proc.stdout[-200:])

        # rollback, then a failed proof
        code, out = run(["apply-code", "--rollback"], env, tmp)
        check("K13 --rollback puts the earlier copy back and proves it",
              code == 0 and out.startswith("ROLLED BACK:") and
              Path(sched, "backup", "backup.py").read_bytes() == Path(old).read_bytes() and
              Path(prev, "backup", "backup.py").read_bytes() == BACKUP.read_bytes() and "BACKED UP:" in out,
              "old code back, new kept", "exit %s: %s" % (code, out[-500:]))
        os.rename(off, off + ".gone")
        code, out = run(["apply-code", "--config", cfg], env, tmp)
        os.rename(off + ".gone", off)
        check("K14 a failed proof says so, offers --rollback, never goes back by itself",
              code == 1 and out.startswith("APPLIED:") and "FAILED: the proof run did not back up" in out and
              "apply-code --rollback" in out and Path(sched, "backup", "backup.py").read_bytes() == BACKUP.read_bytes(),
              "exit 1, Next names --rollback", "exit %s: %s" % (code, out[-500:]))
        # an apply that died between its renames: the next apply finishes it
        os.makedirs(os.path.join(sched, "code.new"))
        for name in ("backup", "registry"):
            os.rename(os.path.join(sched, name), os.path.join(sched, "code.new", name))
        code, out = run(["apply-code", "--config", cfg], env, tmp)
        check("K16 an interrupted swap is finished by the next apply", "REPAIRED" in out and
              Path(sched, "backup", "backup.py").read_bytes() == BACKUP.read_bytes(), "repaired",
              "exit %s: %s" % (code, out[-400:]))
        agent = os.path.join(home, "Library", "LaunchAgents", "com.my-second-brain.backup.plist")
        keep = Path(agent).read_text()
        Path(agent).write_text(keep.replace("<integer>3600</integer>", "<integer>1800</integer>"))
        code, out = run(["code-status"], env, tmp)
        Path(agent).write_text(keep)
        check("K17 a launchd file not reloaded yet reads as pending, never current", code == 1 and "RELOAD PENDING" in out,
              "exit 1", "exit %s: %s" % (code, out[-300:]))
        code, out = run(["code-status", "--home", os.path.join(tmp, "nowhere")], env, tmp)
        check("K15 code-status with no schedule says not installed", code == 2 and out.startswith("NOT INSTALLED"),
              "exit 2", "exit %s: %s" % (code, out[-200:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="a real registry-state.json (Part C); it is copied, never edited")
    ap.add_argument("--profile", help="lark-cli profile for Part C (a test org, never the default)")
    args = ap.parse_args()
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    global DLFAKE
    wrapper_dir = tempfile.mkdtemp(prefix="backup-accept-wrapper-")
    DLFAKE = write_dl_wrapper(wrapper_dir)
    part_a(schema)
    part_b(schema)
    part_attachments(schema)
    part_configure_warning(schema)
    part_mirrors_only(schema)
    part_failed_last_run(schema)
    part_lark_bin(schema)
    part_app(schema)
    part_rowcount(schema)
    part_sweep(schema)
    part_sweep_nothing(schema)
    part_code(schema)
    shutil.rmtree(wrapper_dir, ignore_errors=True)
    if args.state:
        if not args.profile:
            print("FAIL - Part C needs --profile (never the default profile)")
            return 1
        part_c(args.state, args.profile)
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    if failures:
        print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
        return 1
    print("\n%d checks, %d passed, 0 failed%s" % (total, total, "" if args.state else " (Part C not run: no --state)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
