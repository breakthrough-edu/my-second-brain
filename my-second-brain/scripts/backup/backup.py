#!/usr/bin/env python3
"""backup.py: back up the Data Hub's Source tables, one copy here, one off this machine.

One script, two ways to call it: at end of day, and on a daily
schedule on a computer that has a Remote Port, a Pipe or a Watcher. Only tables the Table
Registry marks Source are backed up; Mirror tables are copies of another
system and are skipped. Their attachment files are backed up too,
each fetched once by its Lark file token and kept in a shared store.
Every run writes a copy in a folder on this
computer and a copy in a folder the owner named off this computer (for example
a synced cloud folder), then reads both back and compares them with what it
exported before it says done.

Two identities. On a person's own computer it runs as that person's lark-cli
login (--profile). On the company computer, where no person's Lark login
lives, it runs as its own app (configure --app-id): a tenant
token from the app's Secret, read through --security-bin, every call
`--as bot` with an empty lark-cli config. The app only reads; the Table
Registry's Row count is then left to the Chief's end-of-day run. Before it
reads anything it asks Lark for its own scope list each night (`api GET
/open-apis/application/v6/scopes`, as the app) and refuses with any extra,
granted or only requested; an
unanswered check is recorded as not checked (`scopes_checked` false in
last-run.json) and alarmed, never silent and never a pass.

A file Lark refuses (an answer with a code: HTTP 403, 99991672, ...) no longer
stops the run: every row and every other file is kept
in both copies, marked INCOMPLETE in the manifest with the refused files
listed, and the run is still a failed run: exit 3, last_good unmoved,
verify does not pass it, and the next scheduled run is not skipped.

It runs unattended: it never asks a question, every lark-cli
call and the off-machine copy have a time limit, the exit code says success or
failure, and a failure ends with a `Next:` line naming the command to run.

VERBS
  configure         Write the backup config once (Station 6): the registry
                    state file, the local folder, the off-machine folder, the
                    lark-cli profile and binary. Checks both folders first.
  run               Back up now. --if-due HOURS skips when the last good
                    backup is younger than that (the scheduled call).
                    --scheduled refuses any path in Documents, Desktop or
                    Downloads before it opens anything (macOS blocks
                    background jobs there and they hang without a word).
  verify            Read the newest backup (or --stamp) back from both
                    folders and compare with its manifest. No Lark call.
  status            Say when the last good backup was, from the local folder.
  prepare-schedule  Copy this script, the registry script and schema, the
                    state file and a config into a folder outside Documents,
                    and write the launchd plist there. Loads nothing.
  code-status       Read only, run from the skill's copy: does the schedule
                    folder hold this skill's code, file by file (current,
                    differs, missing, extra, changed by hand), and is its
                    copy of the registry state the Chief's?
  apply-code        On the owner's words "apply the new version to my
                    machines": refuse while a run is busy, build the new
                    copy beside the old, keep the old in code.previous, swap,
                    prove with one run of the scheduled copy, check again.
                    --rollback puts code.previous back. Loads nothing.

    python3 backup.py configure --config <path>/backup-config.json --state <path>/registry-state.json \\
        --local <folder> --offsite <folder> --profile <lark profile>
    python3 backup.py run --config <path>/backup-config.json

Exit codes: 0 backed up and both copies read back, or skipped (not due,
another run busy, no Source table yet) · 1 a read-back did not match, or a
Source table could not be backed up · 2 usage, config or state problem ·
3 lark-cli refused or did not answer, or Lark refused an attachment file (an
INCOMPLETE copy) · 4 schema version mismatch · 5 a backup
folder could not be written or did not answer.
"""
import argparse
import datetime
import errno
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY_DIR = os.path.join(os.path.dirname(HERE), "registry")
SCHEMA_PATH = os.path.join(REGISTRY_DIR, "registry-schema.json")

CONFIG_VERSION = 1
MANIFEST_VERSION = 2
FILE_VERSION = 1
PAGE = 200
LABEL = "com.my-second-brain.backup"
LAST_RUN = "last-run.json"
LOCK = ".backup.lock"
INCOMING = ".incoming-"
MANIFEST = "manifest.json"
# Attachment files: one shared store per backup folder, keyed by Lark's
# file token, so a file is fetched once and every later backup points at it.
ATTACH_DIR = "attachments"
INDEX = "index.json"
LANDING = ".landing"  # half-fetched or half-copied files; cleared at the start of a run
TOKEN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")

# The Table Registry columns this script reads. They are looked up in
# registry-schema.json at start; a name missing there stops the run, so a
# renamed column can never be guessed at (never guess column names).
READS = {"table": "Table", "table_id": "Table ID", "role": "Role", "backup": "Backup",
         "row_count": "Row count", "source_system": "Source system"}
ROLE_SOURCE, ROLE_MIRROR = "Source", "Mirror"
# Operations tables born nowhere else, exported every run beside the Data Hub (read with the backup app's view
# share on Operations). Machine Health is overwritten at every heartbeat, so it is never exported.
OPS_EXPORT = ("requests", "sweeps")
# Log files ride along with each good run: copied (never moved, renamed or cut) into logs/<computer>/ in both
# backup places. Only *.log: a log folder may hold other files (a model's unparsed output), never copied.
LOGS = "logs"
LOG_SUFFIX = ".log"
INFO_VERSION, INFO_HUB = "Schema version", "Data Hub base"

# macOS hangs a background job that opens these without a word.
# The scheduled run refuses them up front.
PROTECTED = ("Documents", "Desktop", "Downloads")

EXIT_OK, EXIT_MISMATCH, EXIT_USAGE, EXIT_LARK, EXIT_SCHEMA, EXIT_FOLDER = 0, 1, 2, 3, 4, 5
# lark-cli did not start on this computer (missing, cannot be run, or the program its
# first line needs, such as node, is not on PATH). Its own code: nothing reached Lark, so it is not 3,
# and the fix is on this computer, not in the config alone, so it is not 2.
EXIT_COMPUTER = 6

# The company computer's kit puts the line that reruns the backup the way the computer runs it
# (`sudo .../bcos-fixed restart 'Backup'`) into the backup's plist under this name. Every Next line that
# tells a person to run the backup again uses it when it is set; unset, the line is as before.
RERUN_ENV = "MSB_BACKUP_RERUN"


def rerun_env():
    """The kit's rerun line from the environment, or None when it is not set."""
    return (os.environ.get(RERUN_ENV) or "").strip() or None


def rerun_words(plain="run the backup again"):
    """'run `<MSB_BACKUP_RERUN>`' when the kit set it, else the plain words the line always had."""
    r = rerun_env()
    return "run `%s`" % r if r else plain


class Stop(Exception):
    """A run that cannot go on: plain words, the next command, the exit code."""

    def __init__(self, code, words, nxt):
        Exception.__init__(self, words)
        self.code, self.words, self.nxt = code, words, nxt


def now():
    return datetime.datetime.now().astimezone()


def iso(t):
    return t.isoformat(timespec="seconds")


def cmd(*parts):
    return "`%s`" % " ".join(parts)


def me():
    return "python3 %s" % shlex.quote(os.path.abspath(__file__))


def env_list(name, default):
    raw = os.environ.get(name)
    if raw is None:
        return default
    return [float(x) for x in raw.split(",") if x.strip()]


# [paths a background job must never open]

def protected_root(path):
    """The protected folder `path` lies in (after links), or None.

    Walks the path one part at a time and follows links with readlink, and
    stops the moment the path so far is inside a protected folder, so nothing
    inside one is ever opened or even looked at.
    """
    home = os.path.expanduser("~")
    # The home folder itself is not protected, so resolving its own links is
    # safe; a path reached through those links must still be caught.
    homes = {os.path.abspath(home), os.path.realpath(home)}
    roots = [os.path.join(h, p) for h in homes for p in PROTECTED]

    def inside(p):
        for r in roots:
            if p == r or p.startswith(r + os.sep):
                return r
        return None

    pending = os.path.abspath(os.path.expanduser(path)).split(os.sep)[1:]
    cur, hops = os.sep, 0
    while pending:
        part = pending.pop(0)
        if part in ("", "."):
            continue
        if part == "..":
            cur = os.path.dirname(cur)
            continue
        nxt = os.path.join(cur, part)
        hit = inside(nxt)
        if hit:
            return hit
        if os.path.islink(nxt):
            hops += 1
            if hops > 40:
                return None
            target = os.readlink(nxt)
            if os.path.isabs(target):
                cur = os.sep
            # a relative target resolves from the folder holding the link (cur)
            pending = target.split(os.sep) + pending
            continue
        cur = nxt
    return None


def refuse_protected(named, scheduled_cmd):
    """named: [(what, path)]. Stops before anything protected is opened."""
    hits = []
    for what, path in named:
        if not path:
            continue
        root = protected_root(path)
        if root:
            hits.append("%s (%s) is inside %s" % (what, path, root))
    if hits:
        raise Stop(EXIT_USAGE,
                   "the scheduled backup refuses to start: %s. macOS stops a background job that "
                   "opens that folder and it hangs without a word." % "; ".join(hits),
                   "run %s from the Session, then point the schedule at the copy it makes."
                   % scheduled_cmd)


# [config and the registry]

def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json_durable(path, obj):
    """Write, flush to disk, then rename into place: a reader never sees half a file."""
    data = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    return data


def read_config(path):
    if not path or not os.path.exists(path):
        raise Stop(EXIT_USAGE, "there is no backup config at %s: the backup has not been set up "
                   "on this computer." % path,
                   "set it up once (Station 6) with %s." % cmd(me(), "configure", "--state <registry-state.json>",
                                                                "--local <folder>", "--offsite <folder>",
                                                                "--profile <lark profile>"))
    try:
        cfg = load_json(path)
    except (ValueError, OSError) as exc:
        raise Stop(EXIT_USAGE, "the backup config %s does not read (%s)." % (path, exc),
                   "write it again with %s." % cmd(me(), "configure", "--config", shlex.quote(path), "..."))
    missing = [k for k in ("state", "local", "offsite") if not cfg.get(k)]
    if cfg.get("identity") == "app":
        missing += [k for k in ("app_id", "keychain_service", "keychain_account", "security_bin") if not cfg.get(k)]
    if cfg.get("backup_config_version") != CONFIG_VERSION or missing:
        raise Stop(EXIT_USAGE, "the backup config %s is not one this script wrote%s." % (
            path, (" (missing %s)" % ", ".join(missing)) if missing else ""),
            "write it again with %s." % cmd(me(), "configure", "--config", shlex.quote(path), "..."))
    return cfg


def default_config(state):
    """The backup config lives beside the registry state file it belongs to:
    registry-state-acme.json -> registry-state-acme.backup.json."""
    state = os.path.abspath(os.path.expanduser(state))
    stem = os.path.basename(state)
    stem = stem[:-5] if stem.endswith(".json") else stem
    return os.path.join(os.path.dirname(state), stem + ".backup.json")


def resolve(args):
    """-> the config for this call. --config names it; otherwise it is found beside
    --state. --profile and --lark-bin on the command line win for this run."""
    if not args.config and not args.state:
        raise Stop(EXIT_USAGE, "say which registry to back up: --state <registry state file> "
                   "(or --config <backup config>).",
                   "run %s." % cmd(me(), args.verb, "--state <registry-state.json>",
                                   "--profile <lark profile>"))
    args.config = os.path.abspath(args.config or default_config(args.state))
    cfg = read_config(args.config)
    if args.state and os.path.abspath(os.path.expanduser(args.state)) != cfg["state"]:
        raise Stop(EXIT_USAGE, "the backup config %s belongs to the registry %s, not %s."
                   % (args.config, cfg["state"], args.state),
                   "pass --state %s, or set this one up with %s." % (
                       shlex.quote(cfg["state"]), cmd(me(), "configure", "--state",
                                                      shlex.quote(args.state), "...")))
    cfg["_config_path"] = args.config
    if getattr(args, "profile", None):
        if is_app(cfg):
            raise Stop(EXIT_USAGE, "this backup runs as its app (the company computer), so --profile does not "
                       "apply to it.", "run it again without --profile.")
        cfg["profile"] = args.profile
    if getattr(args, "lark_bin", None):
        cfg["lark_bin"] = os.path.abspath(args.lark_bin)
        cfg["lark_bin_from"] = "command line"  # for this call only; resolve never writes the config
    return cfg


def who(args):
    """The flags that name this backup again, for Next lines."""
    if args.state:
        parts = ["--state", shlex.quote(args.state)]
        if getattr(args, "profile", None):
            parts += ["--profile", shlex.quote(args.profile)]
        if getattr(args, "lark_bin", None):
            parts += ["--lark-bin", shlex.quote(args.lark_bin)]
        return parts
    return ["--config", shlex.quote(args.config)]


def load_registry():
    """Import registry.py from its folder beside this one (never from Documents when scheduled)."""
    if REGISTRY_DIR not in sys.path:
        sys.path.insert(0, REGISTRY_DIR)
    try:
        import registry  # noqa: E402
    except ImportError:
        raise Stop(EXIT_USAGE, "the registry script is not beside this one (%s)." % REGISTRY_DIR,
                   "reinstall my-second-brain, or run prepare-schedule again for a scheduled copy.")
    return registry


def check_schema_columns(schema):
    """Every column this script reads must exist in registry-schema.json."""
    cols = {f["lark"]["name"]: f["lark"] for f in schema["registries"]["table"]["fields"]}
    gone = [c for c in READS.values() if c not in cols]
    opts = [o["name"] for o in cols.get(READS["role"], {}).get("options", [])]
    info = [f["lark"]["name"] for f in schema["registry_info"]["fields"]]
    if gone or ROLE_SOURCE not in opts or ROLE_MIRROR not in opts or \
            INFO_VERSION not in info or INFO_HUB not in info:
        raise Stop(EXIT_USAGE, "this backup script reads Table Registry columns %s, Role options "
                   "Source and Mirror, and Registry Info's two cells, but registry-schema.json "
                   "no longer has them all." % ", ".join(READS.values()),
                   "install a my-second-brain release whose backup script and registry schema "
                   "match.")


# [lark-cli, with a time limit and retries]

LARK_BIN_FIX = "<the path `command -v lark-cli` prints>"


def lark_bin_problem(path):
    """-> None if `path` is a lark-cli this process can run, else what is wrong with it."""
    if not path:
        return "is not on this PATH"
    if os.sep not in path:
        if not shutil.which(path):
            return "is not on this PATH"
        return None
    if not os.path.exists(path):
        return "is not there"
    if not os.path.isfile(path) or not os.access(path, os.X_OK):
        return "is there but cannot be run (not an executable file)"
    return None


def lark_bin_stop(cfg, path, why, run=True):
    """A lark-cli that is missing or cannot be run is not Lark
    failing to answer: running again changes nothing. It usually moved with an
    npm or Node upgrade. In a run it is lark-cli that could
    not start on this computer, exit 6; prepare-schedule, which starts nothing,
    keeps its config refusal, exit 2."""
    ident = []
    if is_app(cfg):
        # The app's own identity flags, so following this line on the company computer never writes a
        # person's login config over the app's.
        ident = ["--app-id", shlex.quote(cfg["app_id"])]
        if cfg.get("keychain_service") and cfg["keychain_service"] != "breakthrough-company-os":
            ident += ["--keychain-service", shlex.quote(cfg["keychain_service"])]
        ident += ["--keychain-account", shlex.quote(cfg["keychain_account"]),
                  "--security-bin", shlex.quote(cfg["security_bin"])]
        if cfg.get("run_as"):
            ident += ["--run-as", shlex.quote(cfg["run_as"])]
    elif cfg.get("profile"):
        ident = ["--profile", shlex.quote(cfg["profile"])]
    nxt = "run configure again with --lark-bin %s: %s." % (LARK_BIN_FIX, cmd(
        me(), "configure", "--state", shlex.quote(cfg["state"]), "--local", shlex.quote(cfg["local"]),
        "--offsite", shlex.quote(cfg["offsite"]), *ident, "--lark-bin", LARK_BIN_FIX))
    if cfg.get("lark_bin_from") == "command line":
        nxt += (" This command's own --lark-bin named the old path, so give the command that runs the "
                "backup the new path too.")
    if cfg.get("scheduled_run"):
        nxt += " Then run prepare-schedule again, so the scheduled copy gets the new path."
    if run:
        return Stop(EXIT_COMPUTER, "lark-cli could not start on this computer: %s %s, so nothing reached Lark. "
                    "Running again changes nothing: lark-cli moves when npm or Node is upgraded, and this "
                    "path is out of date." % (path, why), nxt)
    return Stop(EXIT_USAGE, "the lark-cli the backup was given, %s, %s, so the backup cannot reach Lark. "
                "Running again changes nothing: lark-cli moves when npm or Node is upgraded, and this "
                "path is out of date." % (path, why), nxt)


class LarkNoStart(Exception):
    """lark-cli is there and runnable, but did not start: the program its first line needs is not found
    (`env: node: No such file or directory` when node is not on PATH). Never retried
    (asking again changes nothing) and never Lark's fault; run_locked words it with this run's rerun line."""

    def __init__(self, said, needs, on_path):
        Exception.__init__(self, said)
        self.said, self.needs, self.on_path = said, needs, on_path


# `env` names the program it could not find: "env: node: No such file or directory" (macOS).
ENV_MISSING = re.compile(r"(?:^|\s)(?:/usr/bin/)?env: ([^:\s]+): No such file or directory")


def first_line_needs(path):
    """(the program lark-cli's first line runs, found on PATH?) or (None, True) when it names none.
    `#!/usr/bin/env node` -> ("node", True); `#!/opt/node/bin/node` -> ("/opt/node/bin/node", False)."""
    try:
        with open(shutil.which(path) or path, "rb") as fh:
            line = fh.readline(400).decode("utf-8", "replace").strip()
    except OSError:
        return None, True
    if not line.startswith("#!"):
        return None, True
    parts = line[2:].split()
    if not parts:
        return None, True
    if os.path.basename(parts[0]) == "env":
        rest = [p for p in parts[1:] if not p.startswith("-") and "=" not in p]
        return (rest[0] if rest else None), True
    return parts[0], False


def did_not_start(proc, parsed):
    """-> LarkNoStart when a finished lark-cli process never got going, else None. lark-cli always answers
    with JSON once it runs, so an answer with JSON is never this (a real Lark error keeps its words)."""
    if parsed:
        return None
    err = (proc.stderr or "").strip()
    said = err.splitlines()[0].strip() if err else ""
    m = ENV_MISSING.search(err)
    if m:
        return LarkNoStart(said, m.group(1), True)
    if proc.returncode in (126, 127) and said:
        return LarkNoStart(said, None, True)
    return None


def no_start_stop(cfg, exc, again):
    """lark-cli could not start on this computer, exit 6, never "once Lark answers".
    The Next names the fix: run the backup the way this computer runs it (the kit's MSB_BACKUP_RERUN), or
    put the missing program's folder on PATH."""
    needs = exc.needs or "node"
    words = "lark-cli could not start on this computer: %s; nothing reached Lark" % exc.said.rstrip(".")
    hand = ("put %s's folder on PATH (in a login shell, `command -v %s` prints where %s is)"
            % (needs, os.path.basename(needs), os.path.basename(needs)))
    if rerun_env():
        nxt = ("run the backup the way this computer runs it, `%s`: its schedule's PATH holds %s's folder. To "
               "run it by hand instead, first %s." % (rerun_env(), needs, hand))
    else:
        nxt = "%s, then run %s again: it is safe to repeat." % (hand, again)
        if cfg.get("scheduled_run"):
            nxt += (" This was the scheduled run, whose PATH comes from its plist: run prepare-schedule again "
                    "so the plist's PATH holds %s's folder." % needs)
    return Stop(EXIT_COMPUTER, words + ".", nxt)


# [app identity: the company computer]
#
# On the company computer no person's Lark login lives, so the backup runs as an app: its own
# tenant token, fetched with the app's Secret, which the backup reads through a `security`
# program (macOS's own, or the company computer's keyfile-security) and sends only to Lark's token
# endpoint. lark-cli then gets the token through its environment and an empty config folder, so
# no lark-cli profile on the computer can stand in for it, and runs every call `--as bot`.
# The app needs `view` on the Data Hub and on the registry Base, nothing more.

TOKEN_URL = "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal"
APP_ID = re.compile(r"^cli_[0-9A-Za-z]+$")


def is_app(cfg):
    return cfg.get("identity") == "app"


def app_key_next(cfg):
    s, a = cfg.get("keychain_service"), cfg.get("keychain_account")
    return ("the owner types the backup app's current App Secret again: `security add-generic-password -U -s %s "
            "-a %s -w` (on the company computer: `sudo bcos-fixed install-key --service %s --account %s`), then "
            "%s" % (s, a, s, a, rerun_words()))


class TokenUnreachable(Exception):
    """The token endpoint did not answer: retried like any Lark call, then exit 3."""


class AppToken:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cache = os.path.join(os.path.dirname(os.path.abspath(cfg["_config_path"])),
                                  ".backup-app-token.json")

    def secret(self):
        cfg = self.cfg
        try:
            p = subprocess.run([cfg.get("security_bin") or "/usr/bin/security", "find-generic-password", "-s",
                                cfg["keychain_service"], "-a", cfg["keychain_account"], "-w"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                               universal_newlines=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Stop(EXIT_LARK, "the backup app's key could not be read (%s)." % exc.__class__.__name__,
                       app_key_next(cfg))
        if p.returncode != 0 or not p.stdout.strip():
            raise Stop(EXIT_USAGE, "there is no key '%s / %s' for the backup app." % (
                cfg["keychain_service"], cfg["keychain_account"]), app_key_next(cfg))
        return p.stdout.strip()

    def get(self):
        cfg = self.cfg
        try:
            c = load_json(self.cache)
            if c.get("app_id") == cfg["app_id"] and c.get("expires", 0) > time.time() + 600:
                return c["token"]
        except (OSError, ValueError):
            pass
        import urllib.error
        import urllib.request
        body = json.dumps({"app_id": cfg["app_id"], "app_secret": self.secret()}).encode()
        req = urllib.request.Request(cfg.get("token_url") or TOKEN_URL, data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                answer = json.loads(r.read().decode())
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise TokenUnreachable("Lark did not answer the backup app's token request (%s)"
                                   % exc.__class__.__name__)
        if answer.get("code") != 0 or not answer.get("tenant_access_token"):
            raise Stop(EXIT_LARK, "Lark gave no token for the backup app %s (%s)." % (
                cfg["app_id"], answer.get("msg") or "no token"), app_key_next(cfg))
        tok = answer["tenant_access_token"]
        tmp = self.cache + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            json.dump({"app_id": cfg["app_id"], "token": tok,
                       "expires": time.time() + int(answer.get("expire") or 7200)}, fh)
        os.replace(tmp, self.cache)
        return tok


def own_scopes_code(ans):
    """The Lark code in an answer to the app's own scope list, or None when it holds none (or 0).

    lark-cli may put it in error.code ({ok: false}), or keep Lark's whole body whose code is not 0."""
    if not isinstance(ans, dict):
        return None
    err = ans.get("error") if isinstance(ans.get("error"), dict) else {}
    data = ans.get("data") if isinstance(ans.get("data"), dict) else {}
    for c in (err.get("code"), ans.get("code"), data.get("code")):
        if c not in (None, "", 0, "0"):
            return c
    return None


def make_lark(reg, cfg):
    token = AppToken(cfg) if is_app(cfg) else None
    empty = os.path.join(os.path.dirname(os.path.abspath(cfg.get("_config_path") or ".")), ".backup-lark-cli-empty")

    class TimedLark(reg.Lark):
        """registry.Lark, but no call may wait forever or read from a terminal."""
        timeout = float(cfg.get("lark_timeout") or 120)

        def run(self, args, as_user=True, timeout=None, cwd=None):
            timeout = timeout or self.timeout
            argv = [self.bin] + list(args)
            env = None
            if token is not None:
                try:
                    tok = token.get()
                except TokenUnreachable as exc:
                    raise reg.LarkError(str(exc))
                os.makedirs(empty, mode=0o700, exist_ok=True)
                env = dict(os.environ, LARKSUITE_CLI_APP_ID=cfg["app_id"], LARKSUITE_CLI_BRAND="lark",
                           LARKSUITE_CLI_TENANT_ACCESS_TOKEN=tok, LARKSUITE_CLI_CONFIG_DIR=empty,
                           LARKSUITE_CLI_NO_UPDATE_NOTIFIER="1", LARKSUITE_CLI_NO_SKILLS_NOTIFIER="1")
                env.pop("LARKSUITE_CLI_PROFILE", None)
                argv += ["--as", "bot"]
            else:
                if self.profile:
                    argv += ["--profile", self.profile]
                if as_user:
                    argv += ["--as", "user"]
            try:
                proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      stdin=subprocess.DEVNULL, universal_newlines=True,
                                      timeout=timeout, cwd=cwd, env=env)
            except (FileNotFoundError, PermissionError, NotADirectoryError) as exc:
                # gone or made unrunnable mid-run: the same problem the check before the first call
                # catches, never retried
                why = lark_bin_problem(self.bin)
                if why:
                    raise lark_bin_stop(cfg, self.bin, why)
                # there and runnable, yet the system could not start it: the program its first line
                # names is not there
                needs, on_path = first_line_needs(self.bin)
                said = "%s: %s" % (self.bin, exc.strerror or exc.__class__.__name__)
                if needs and not on_path:
                    raise lark_bin_stop(cfg, self.bin, "names %s on its first line, which is not there" % needs)
                raise LarkNoStart(said + ((" (it needs %s)" % needs) if needs else ""), needs, True)
            except subprocess.TimeoutExpired:
                raise reg.LarkError("lark-cli %s did not answer within %d seconds"
                                    % (" ".join(args[:2]), timeout))
            env = reg._parse_json(proc.stdout) or reg._parse_json(proc.stderr)
            nostart = did_not_start(proc, env)
            if nostart is not None:
                if nostart.needs is None:
                    nostart.needs = first_line_needs(self.bin)[0]
                raise nostart  # not Lark refusing, and not retried
            if proc.returncode == 0 and env and env.get("ok") is True:
                return env.get("data") if env.get("data") is not None else {}
            err = (env or {}).get("error") or {}
            msg = err.get("message") or (proc.stderr or proc.stdout).strip()[:400]
            exc = reg.LarkError("lark-cli %s refused: %s" % (" ".join(args[:2]), msg))
            exc.answer = env if isinstance(env, dict) else None  # read by refusal_code
            raise exc

        def own_scopes(self):
            """(what Lark says this backup's own app holds, None) or (None, why it could not be read).

            The app asks
            Lark itself, `api GET /open-apis/application/v6/scopes`, through
            registry.Lark.api and so the run's usual call (its token, the
            empty config folder, `--as bot`); Lark's docs say this call needs no scope of its own. The
            older route, `lark-cli auth scopes`, was refused with outside credentials,
            and it only ever named user scopes. The answer is read whether
            lark-cli hands back Lark's data alone ({ok, identity, data:
            {scopes}}, seen on a real tenant) or Lark's whole body.
            Each entry is {scope_name, scope_type, grant_status}: only tenant
            entries are the app's own; grant_status 1 is granted, any other is
            requested and not yet granted. Returns {"granted", "pending",
            "other"} (other: entries of any other type, recorded and never
            judged). Anything else is a check that did not happen, never a
            pass. Nothing is changed in Lark."""
            path = "/open-apis/application/v6/scopes"
            try:
                reply = self.api("GET", path)  # registry.Lark.api, through this class's run
            except reg.LarkError as exc:
                ans = getattr(exc, "answer", None)
                code = own_scopes_code(ans)
                if isinstance(ans, dict) and code is None and isinstance(ans.get("data"), dict) \
                        and "code" in ans and ans.get("code") in (0, "0"):
                    reply = ans  # lark-cli printed Lark's own body, without its {ok} wrapper
                else:
                    return None, "%s%s" % (str(exc)[:300], (" (Lark code %s)" % code) if code else "")
            code = own_scopes_code(reply)
            if code is not None:
                return None, "Lark refused the app's scope list (Lark code %s)" % code
            body = reg.api_body(reply)
            if not isinstance(body, dict) or "scopes" not in body:
                return None, "Lark's answer held no scope list"
            scopes = body["scopes"]
            if not isinstance(scopes, list):
                return None, "Lark's scope list was not a list"
            if not scopes:
                return None, "Lark's answer listed no scopes"
            if not all(isinstance(x, dict) and isinstance(x.get("scope_name"), str) and x["scope_name"].strip()
                       for x in scopes):
                return None, "Lark's scope list held an entry without a scope_name"
            out = {"granted": [], "pending": [], "other": []}
            for x in scopes:
                name = x["scope_name"].strip()
                if x.get("scope_type") != "tenant":
                    out["other"].append("%s (%s, grant_status %s)" % (name, x.get("scope_type"), x.get("grant_status")))
                elif x.get("grant_status") == 1:
                    out["granted"].append(name)
                else:
                    out["pending"].append(name)
            if not out["granted"] and not out["pending"]:
                return None, "Lark's scope list held no tenant scope, so it is not this app's own"
            for k in out:
                out[k] = sorted(set(out[k]))
            return out, None

        def record_page(self, base, table, offset):
            return self.run(["base", "+record-list", "--base-token", base, "--table-id", table,
                             "--limit", str(PAGE), "--offset", str(offset), "--format", "json"])

        def download(self, base, table, record, token, out, size):
            """One attachment file to `out`. The time limit grows with the file
            (two minutes plus a second per 256 KB), so a large photo or PDF is
            not cut off, and a stalled one is still stopped.

            lark-cli writes only under its working folder, /tmp or ~/files
            (else "unsafe output path"), so it runs inside
            the folder `out` goes to and is given the bare file name."""
            data = self.run(["base", "+record-download-attachment", "--base-token", base,
                             "--table-id", table, "--record-id", record, "--file-token", token,
                             "--output", os.path.join(".", os.path.basename(out)), "--overwrite"],
                            timeout=self.timeout + (size or 0) // 262144, cwd=os.path.dirname(out))
            got = [d for d in (data.get("downloaded") or []) if d.get("file_token") == token]
            if not got:
                raise reg.LarkError("+record-download-attachment returned nothing for %s" % token)
            return got[0]

    return TimedLark(None if token is not None else cfg.get("profile"), cfg.get("lark_bin"))


def retrying(reg, fn, *a):
    """Every Lark read is safe to repeat: try it up to three times."""
    sleeps = env_list("MSB_BACKUP_RETRY_SLEEP", [3, 10])
    for attempt in range(len(sleeps) + 1):
        try:
            return fn(*a)
        except reg.LarkError:
            if attempt == len(sleeps):
                raise
            time.sleep(sleeps[attempt])


def lark_stop(cfg, exc, again):
    text = str(exc)
    low = text.lower()
    login = any(w in low for w in ("token", "login", "logged", "auth", "expired", "unauthor"))
    nxt = "run %s again once Lark answers: it is safe to repeat." % again
    if login and is_app(cfg):
        nxt = ("if the message says the token or the app is refused, %s; if it says the app has no permission, the "
               "Chief shares the registry Base (view), the Operations Base (view) and the Data Hub (full access) "
               "with the backup app (`org.py share-to-app --kind Backup`)." % app_key_next(cfg))
    elif login:
        prof = (" --profile %s" % shlex.quote(cfg["profile"])) if cfg.get("profile") else ""
        nxt = ("if the message says the Lark login expired, log in again with `lark-cli auth "
               "login%s`, then run %s." % (prof, again))
    return Stop(EXIT_LARK, "Lark did not give the backup what it asked for: %s." % text, nxt)


# [what to back up]

def cell(reg, val):
    if isinstance(val, list) and len(val) == 1 and not isinstance(val[0], dict):
        val = val[0]
    return reg._cell_text(val)


def read_plan(reg, lark, state):
    """Table Registry -> (to back up, skipped, warnings, every row).

    Every row comes back too, Mirrors included, with the Row count it holds
    now, so the refresh after the run writes only the counts that moved."""
    rows = retrying(reg, lark.record_list, state["registry_base"]["token"], state["tables"]["table"])
    take, skipped, warnings, every = [], [], [], []
    for row in rows:
        name = cell(reg, row.get(READS["table"])) or row.get("_id")
        tid = (cell(reg, row.get(READS["table_id"])) or "").strip()
        role = cell(reg, row.get(READS["role"]))
        ticked = row.get(READS["backup"]) is True
        every.append({"table": name, "table_id": tid, "row_count": reg._row_count(row.get(READS["row_count"]))})
        if role == ROLE_MIRROR:
            skipped.append({"table": name, "table_id": tid, "reason": "Mirror",
                            "source_system": (cell(reg, row.get(READS["source_system"])) or "").strip()})
            if ticked:
                warnings.append("Table Registry '%s' is a Mirror with Backup ticked: Mirror tables are "
                                "copies of another system and are not backed up." % name)
            continue
        if role != ROLE_SOURCE:
            warnings.append("Table Registry '%s' has no Role (Source or Mirror): backed up as a "
                            "Source until its Role is filled in." % name)
        elif not ticked:
            warnings.append("Table Registry '%s' is a Source table with Backup not ticked: every "
                            "Source table is backed up; tick it." % name)
        take.append({"table": name, "table_id": tid})
    return take, skipped, warnings, every


def nothing_words(skipped):
    """The one line for a Table Registry with no Source table."""
    if not skipped:
        return "the Table Registry lists no table yet; nothing to back up yet"
    named = []
    for m in skipped:
        if m.get("source_system") and m["source_system"] not in named:
            named.append(m["source_system"])
    if not named:
        where = "the software each Mirror copies"
    else:
        where = named[0] if len(named) == 1 else "%s and %s" % (", ".join(named[:-1]), named[-1])
        if any(not m.get("source_system") for m in skipped):
            where += " (and wherever the Mirrors with no Source system come from)"
    return "everything here is a copy; the originals are in %s; nothing to back up yet" % where


def hub_counts(reg, lark, hub):
    """Data Hub tables by ID, with Lark's own row count (`+table-list` records_count)."""
    return {t["id"]: t for t in map(lambda t: dict(reg._table_entry(t), count=t.get("records_count")),
                                    retrying(reg, lark.table_list, hub))}


def export_table(reg, lark, hub, tid, counted):
    """Every record of one table, with its column definitions; read twice when counts disagree."""
    def once():
        records, seen, offset, meta = [], set(), 0, {}
        while True:
            data = retrying(reg, lark.record_page, hub, tid, offset)
            names = data.get("fields") or []
            ids = data.get("record_id_list") or []
            matrix = data.get("data") or []
            if not meta:
                meta = {"columns": names, "column_ids": data.get("field_id_list") or [],
                        "column_types": data.get("field_type_list") or [],
                        "timezone": data.get("timezone")}
            if len(ids) != len(matrix):
                raise reg.LarkError("+record-list page at %d carried %d ids for %d rows"
                                    % (offset, len(ids), len(matrix)))
            for rid, row in zip(ids, matrix):
                if rid in seen:
                    raise reg.LarkError("+record-list returned record %s twice" % rid)
                seen.add(rid)
                records.append({"record_id": rid, "values": dict(zip(names, row))})
            if not data.get("has_more") or not matrix:
                return records, meta
            offset += len(matrix)

    records, meta = once()
    note = None
    if counted is not None and counted != len(records):
        again, meta2 = once()
        if [r["record_id"] for r in again] != [r["record_id"] for r in records]:
            raise reg.LarkError("the table kept changing while it was read (%d rows, then %d)"
                                % (len(records), len(again)))
        records, meta = again, meta2
        note = ("Lark's table list counted %d rows; two full reads both gave %d, kept those"
                % (counted, len(records)))
    fields = retrying(reg, lark.field_list, hub, tid)
    return records, meta, fields, note


def safe_name(name):
    out = "".join(c if c not in '/\\:*?"<>|' and ord(c) >= 32 else "_" for c in name).strip(" .")
    return out[:80] or "table"


# [the copies]

def digest(data):
    return hashlib.sha256(data).hexdigest()


def fault(name):
    return os.environ.get("MSB_BACKUP_TEST_FAULT") == name


def flip_byte(path):
    with open(path, "r+b") as fh:
        fh.seek(10)
        b = fh.read(1)
        fh.seek(10)
        fh.write(bytes([b[0] ^ 1]))


def file_digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def attach_rel(token):
    return os.path.join(ATTACH_DIR, token[:2], token)


def check_attachments(root, manifest, full):
    """Every attachment the manifest lists is in root's store at its size; the
    ones in `full` ("all", or a set of tokens) also match their SHA-256."""
    problems = []
    for a in manifest.get("attachments", []):
        path = os.path.join(root, a["path"])
        try:
            size = os.path.getsize(path)
        except OSError:
            problems.append("attachment %s (%s) is not at %s" % (a["token"], a.get("name"), path))
            continue
        if size != a["size"]:
            problems.append("attachment %s at %s is %d bytes, the manifest says %d"
                            % (a["token"], path, size, a["size"]))
        elif (full == "all" or a["token"] in full) and file_digest(path) != a["sha256"]:
            problems.append("attachment %s at %s reads back different from what was saved"
                            % (a["token"], path))
    return problems


def read_back(folder, manifest, full=None):
    """Problems found reading every file of a backup folder back; [] when it matches.

    Attachments live in the store beside the backup folders. Their size is
    always checked; their SHA-256 for the tokens in `full` (default: the ones
    fetched in that run), or for all of them with full="all" (verify)."""
    if full is None:
        full = {a["token"] for a in manifest.get("attachments", []) if a.get("fetched")}
    problems = check_attachments(os.path.dirname(os.path.abspath(folder)), manifest, full)
    try:
        on_disk = load_json(os.path.join(folder, MANIFEST))
    except (OSError, ValueError) as exc:
        return ["%s does not read: %s" % (os.path.join(folder, MANIFEST), exc)]
    if on_disk != manifest:
        problems.append("%s differs from what was written" % os.path.join(folder, MANIFEST))
    for t in manifest["tables"] + manifest.get("operations", []):
        path = os.path.join(folder, t["file"])
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            problems.append("%s does not read: %s" % (path, exc))
            continue
        if digest(data) != t["sha256"]:
            problems.append("%s reads back different from what was written" % path)
            continue
        body = json.loads(data.decode("utf-8"))
        ids = [r["record_id"] for r in body["records"]]
        if len(ids) != t["records"] or len(set(ids)) != len(ids) or body["table_id"] != t["table_id"]:
            problems.append("%s holds %d records, the manifest says %d" % (path, len(ids), t["records"]))
    return problems


def copy_offsite(src, root, stamp, timeout):
    """Copy a finished local backup folder to the off-machine folder in a child
    process, and read it back there. A child, so a folder that never answers
    (a cloud drive waiting on a permission nobody can click) is killed and named
    instead of hanging the run."""
    argv = [sys.executable, os.path.abspath(__file__), "_copy-offsite", "--src", src,
            "--root", root, "--stamp", stamp]
    try:
        proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              stdin=subprocess.DEVNULL, universal_newlines=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "the off-machine folder %s did not answer within %d seconds" % (root, timeout)
    try:
        out = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None, "the off-machine copy stopped: %s" % (proc.stderr or proc.stdout).strip()[-300:]
    if not out.get("ok"):
        return None, out.get("error") or "the off-machine copy stopped"
    return out, None


def verb_copy_offsite(args):
    """Child side of copy_offsite: copy, flush, rename, read back. Prints one JSON line."""
    try:
        if fault("offsite-hang"):
            time.sleep(10 ** 6)
        if not os.path.isdir(args.root):
            raise OSError(errno.ENOENT, "the off-machine folder is not there (is the cloud drive "
                          "app running and signed in?)", args.root)
        for old in os.listdir(args.root):
            if old.startswith(INCOMING):
                shutil.rmtree(os.path.join(args.root, old), ignore_errors=True)
        shutil.rmtree(os.path.join(args.root, ATTACH_DIR, LANDING), ignore_errors=True)
        final = os.path.join(args.root, args.stamp)
        if os.path.exists(final):
            raise OSError(errno.EEXIST, "a backup with this stamp is already there", final)
        manifest = load_json(os.path.join(args.src, MANIFEST))
        src_root = os.path.dirname(os.path.abspath(args.src))
        # Attachments first: the backup folder gets its name only once every
        # file it points at is there.
        copied = set()
        landing = os.path.join(args.root, ATTACH_DIR, LANDING)
        for a in manifest.get("attachments", []):
            dst = os.path.join(args.root, a["path"])
            if not a.get("fetched") and os.path.isfile(dst) and os.path.getsize(dst) == a["size"]:
                continue
            os.makedirs(landing, exist_ok=True)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            part = os.path.join(landing, a["token"])
            with open(os.path.join(src_root, a["path"]), "rb") as fin, open(part, "wb") as fout:
                shutil.copyfileobj(fin, fout, 1 << 20)
                fout.flush()
                os.fsync(fout.fileno())
            if fault("offsite-attach-corrupt"):
                flip_byte(part)
            os.replace(part, dst)
            copied.add(a["token"])
        tmp = os.path.join(args.root, INCOMING + args.stamp)
        os.mkdir(tmp)
        names = sorted(os.listdir(args.src))
        for name in names:
            with open(os.path.join(args.src, name), "rb") as fh:
                data = fh.read()
            with open(os.path.join(tmp, name), "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
        if fault("offsite-corrupt"):
            flip_byte(os.path.join(tmp, [n for n in names if n != MANIFEST][0]))
        os.rename(tmp, final)
        full = copied | {a["token"] for a in manifest.get("attachments", []) if a.get("fetched")}
        problems = read_back(final, manifest, full)
        print(json.dumps({"ok": True, "folder": final, "problems": problems, "copied": len(copied)}))
    except Exception as exc:  # the parent turns this into a plain line and a Next
        print(json.dumps({"ok": False, "error": "the off-machine copy could not be written: %s" % exc}))
    return 0


# [last run]

def read_last(local):
    try:
        return load_json(os.path.join(local, LAST_RUN))
    except (OSError, ValueError):
        return {}


def write_last(local, result, words, nxt=None, good=None, scopes=None, incomplete=None, scopes_checked=None,
               logs=None):
    last = read_last(local)
    for k in ("row_count_warning", "scopes", "scopes_checked", "incomplete", "logs"):  # each belongs to one run
        last.pop(k, None)
    last.update({"last_run": iso(now()), "result": result, "message": words, "next": nxt})
    if scopes:
        last["scopes"] = scopes  # What the app's own scope check found, or why it did not run
    if scopes_checked is not None:
        # The boolean beside the sentence, for the heartbeat to alarm from. True only
        # when Lark's list came back and held nothing extra; False on the backup app otherwise, a run that
        # stopped before the check included. Absent on a person's own login, which makes no such check.
        last["scopes_checked"] = bool(scopes_checked)
    if incomplete:
        last["incomplete"] = incomplete  # This run left an INCOMPLETE copy; the skip rule ignores last_good
    if logs:
        last["logs"] = logs  # The log copy: what it copied, skipped, and a warning when it failed (never a failed run)
    if good:
        last["last_good"], last["last_good_stamp"] = good
    try:
        write_json_durable(os.path.join(local, LAST_RUN), last)
    except OSError:
        pass


def failed_run(last):
    """Verify's words for a last run that failed (None if it did not).

    Built from the same last-run.json fields status prints on its `Last run:`
    line (when, and why), so the two verbs agree; that run's Next line is
    last["next"], which both print."""
    if last.get("result") != "failed":
        return None
    return "the last run, at %s, failed: %s" % (
        last.get("last_run") or "an unknown time",
        (last.get("message") or "it kept no reason").rstrip(". "))


def take_lock(local):
    import fcntl
    fh = open(os.path.join(local, LOCK), "a+")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


# [verbs]

def verb_configure(args):
    args.config = os.path.abspath(args.config or default_config(args.state))
    for what, path in (("the registry state file", args.state),):
        if not os.path.isfile(path):
            raise Stop(EXIT_USAGE, "%s is not at %s." % (what, path),
                       "connect Lark first (Station 5), which writes it.")
    local, off = os.path.abspath(args.local), os.path.abspath(args.offsite)
    if not os.path.isdir(off):
        raise Stop(EXIT_FOLDER, "the off-machine folder %s is not there. It must already exist "
                   "(a synced cloud folder, for example): the backup never creates it, so an "
                   "unplugged drive cannot quietly become a plain folder on this disk." % off,
                   "create or sync that folder, then run configure again.")
    for a, b in ((local, off), (off, local)):
        if a == b or a.startswith(b + os.sep):
            raise Stop(EXIT_USAGE, "the local folder and the off-machine folder must be separate "
                       "(%s and %s)." % (local, off), "pick two folders that do not contain each other.")
    os.makedirs(local, exist_ok=True)
    lark_bin = args.lark_bin or shutil.which("lark-cli")
    if not lark_bin:
        raise Stop(EXIT_USAGE, "lark-cli is not on this PATH.",
                   "pass --lark-bin with its full path (Station 5 installed it).")
    why = lark_bin_problem(os.path.abspath(lark_bin))
    if why:
        # Never write a config that names a lark-cli that is not there
        raise Stop(EXIT_USAGE, "the lark-cli given, %s, %s; nothing was written." % (os.path.abspath(lark_bin), why),
                   "run configure again with --lark-bin %s." % LARK_BIN_FIX)
    cfg = {"backup_config_version": CONFIG_VERSION, "state": os.path.abspath(args.state),
           "local": local, "offsite": off, "profile": args.profile,
           "lark_bin": os.path.abspath(lark_bin)}
    if args.app_id:
        # The company computer: the backup runs as its own app, never a person's login.
        if args.profile:
            raise Stop(EXIT_USAGE, "--app-id and --profile name two different identities; nothing was written.",
                       "give --app-id on the company computer, or --profile on a person's own computer.")
        if not APP_ID.match(args.app_id):
            raise Stop(EXIT_USAGE, "--app-id is the App ID (cli_...), never the App Secret; nothing was written.",
                       "pass the App ID.")
        if not args.keychain_account:
            raise Stop(EXIT_USAGE, "the backup app needs --keychain-account, the key item its Secret is in.",
                       "run configure again with --keychain-account <account>.")
        cfg.update(identity="app", profile=None, app_id=args.app_id,
                   keychain_service=args.keychain_service or "breakthrough-company-os",
                   keychain_account=args.keychain_account,
                   security_bin=os.path.abspath(args.security_bin) if args.security_bin else "/usr/bin/security")
        if args.token_url:
            cfg["token_url"] = args.token_url
        if args.run_as:
            cfg["run_as"] = args.run_as  # the user Next lines name in `sudo -u <it> -H` (default: whoever runs it)
    try:
        old = read_config(args.config) if os.path.exists(args.config) else None
    except Stop:
        old = None  # an unreadable old config is simply replaced
    logs = [os.path.abspath(os.path.expanduser(d)) for d in (args.log_dir or [])] or (old or {}).get("log_dirs")
    if logs:
        cfg["log_dirs"] = logs  # read only: their .log files are copied, never moved or cut
    if old:
        if any(old.get(k) != cfg[k] for k in ("local", "offsite")):
            print("NOTE: the backup folders change from %s / %s to %s / %s; backups already made "
                  "stay where they are." % (old.get("local"), old.get("offsite"), local, off))
    write_json_durable(args.config, cfg)
    print("CONFIGURED: %s" % args.config)
    print("  Local copies: %s" % local)
    print("  Off-machine copies: %s" % off)
    if cfg.get("log_dirs"):
        print("  Log folders (each good run copies their .log files): %s" % ", ".join(cfg["log_dirs"]))
    if is_app(cfg):
        print("  Identity: the app %s (key %s / %s, read with %s)" % (
            cfg["app_id"], cfg["keychain_service"], cfg["keychain_account"], cfg["security_bin"]))
    first = [me(), "run", "--state", shlex.quote(args.state)] + (
        ["--profile", shlex.quote(args.profile)] if args.profile else [])
    if is_app(cfg):  # the company computer: run as the backup's own user, like every rerun line
        first = ["sudo", "-u", shlex.quote(run_as(cfg)), "-H"] + first
    print("  Run it now with %s; the first backup should read back before Station 6 closes." % cmd(*first))
    # Said once, here, and never a refusal: the end-of-day run works in
    # these folders; only a schedule cannot open them.
    inside = [(what, path, protected_root(path)) for what, path in
              (("local folder", local), ("off-machine folder", off))]
    inside = [(what, path, root) for what, path, root in inside if root]
    if inside:
        print("WARNING: the %s %s inside %s. The end-of-day backup works there, but a schedule "
              "cannot open Documents, Desktop or Downloads (macOS stops it without a word), so the "
              "day a schedule is added for a Remote Port, a Pipe or a Watcher these backups have to move. A "
              "folder outside them saves that move." % (
                  " and the ".join("%s %s" % (what, path) for what, path, _ in inside),
                  "are" if len(inside) > 1 else "is",
                  " and ".join(sorted({root for _, _, root in inside}))))
    return EXIT_OK


def again_cmd(args, cfg=None, here=True):
    """The command that runs this backup again. With cfg on the company computer (the backup app), it runs as the
    user the backup runs as (`sudo -u <that user> -H`): the admin who reads the Next cannot run it as himself
    (every rerun line does this). here: said by the run itself, whose own user is the
    backup's; verify and status pass False (whoever reads them may be someone else)."""
    if rerun_env():  # the company computer's kit says how this computer reruns its backup
        return "`%s`" % rerun_env()
    parts = [me(), "run"] + who(args)
    if getattr(args, "scheduled", False):
        parts.append("--scheduled")
    if cfg is not None and is_app(cfg):
        parts = ["sudo", "-u", shlex.quote(run_as(cfg, here)), "-H"] + parts
    return cmd(*parts)


def run_as(cfg, here=True):
    """The user the backup runs as on the company computer: the config's run_as (configure --run-as) if it names
    one; else, in a run, the user that run runs as; else (verify, status) the owner of the backup's own
    last-run.json or local folder, whoever reads them. Never a name written into this script."""
    if cfg.get("run_as"):
        return cfg["run_as"]
    try:
        import pwd
        if not here:
            for path in (os.path.join(cfg.get("local") or "", LAST_RUN), cfg.get("local") or ""):
                if path and os.path.exists(path):
                    return pwd.getpwuid(os.stat(path).st_uid).pw_name
        return pwd.getpwuid(os.geteuid()).pw_name
    except (ImportError, KeyError, OSError):
        return os.environ.get("USER") or os.environ.get("LOGNAME") or "<the backup's user>"


def verb_run(args):
    cfg = resolve(args)
    cfg["scheduled_run"] = bool(args.scheduled)  # for this call's Next lines only
    if args.scheduled:
        refuse_protected([("the backup config", args.config), ("this script", HERE),
                          ("the registry script", REGISTRY_DIR), ("the registry state file", cfg["state"]),
                          ("the local backup folder", cfg["local"]),
                          ("the off-machine folder", cfg["offsite"]), ("lark-cli", cfg.get("lark_bin")),
                          ("the key reader", cfg.get("security_bin") if is_app(cfg) else None),
                          ("the working folder", os.getcwd())]
                         + [("a log folder", d) for d in cfg.get("log_dirs") or []],
                         cmd(me(), "prepare-schedule", "--state", "<registry_state>",
                             "--home", "<a folder outside Documents>"))
    local = cfg["local"]
    if not os.path.isdir(local):
        raise Stop(EXIT_FOLDER, "the local backup folder %s is not there." % local,
                   "plug in or recreate that folder, or point the backup elsewhere with %s."
                   % cmd(me(), "configure", *(who(args) + ["..."])))
    lock = take_lock(local)
    if lock is None:
        print("SKIPPED: another backup run is busy in %s right now; it writes this backup." % local)
        return EXIT_OK
    try:
        return run_locked(args, cfg, local)
    except Stop as stop:
        write_last(local, "failed", stop.words, stop.nxt, scopes=cfg.get("_scopes"),
                   incomplete=getattr(stop, "incomplete", None), scopes_checked=scopes_checked_of(cfg))
        raise
    except KeyboardInterrupt:
        write_last(local, "failed", "the backup was stopped before it finished; nothing half-written "
                   "is kept as a backup", rerun_words("run it again") + ".", scopes_checked=scopes_checked_of(cfg))
        raise
    except Exception as exc:
        write_last(local, "failed", "%s: %s" % (type(exc).__name__, exc), rerun_words("run it again"),
                   scopes_checked=scopes_checked_of(cfg))
        raise


def scopes_checked_of(cfg):
    """last-run.json's scopes_checked for this run: None on a person's own login, else True only when the
    app's own scope check ran and found nothing extra (a run that stopped before it: False)."""
    if not is_app(cfg):
        return None
    return bool(cfg.get("_scopes_checked"))


def run_locked(args, cfg, local):
    started = now()
    last = read_last(local)
    # An INCOMPLETE copy is not a good backup, so the run after one is never skipped, however young
    # the last good backup before it is.
    if args.if_due is not None and last.get("last_good") and not last.get("incomplete"):
        try:
            age = (started - datetime.datetime.fromisoformat(last["last_good"])).total_seconds() / 3600
        except (ValueError, TypeError):
            age = None
        if age is not None and 0 <= age < args.if_due:
            print("SKIPPED: the last good backup is %.1f hours old (%s), under %s hours."
                  % (age, last["last_good"], args.if_due))
            return EXIT_OK
    for old in os.listdir(local):
        if old.startswith(INCOMING):
            shutil.rmtree(os.path.join(local, old), ignore_errors=True)
    shutil.rmtree(os.path.join(local, ATTACH_DIR, LANDING), ignore_errors=True)

    reg = load_registry()
    schema = reg.load_schema(SCHEMA_PATH)
    check_schema_columns(schema)
    if not os.path.isfile(cfg["state"]):
        raise Stop(EXIT_USAGE, "the registry state file %s is not there: Lark is not connected "
                   "on this computer." % cfg["state"], "connect Lark first (Station 5).")
    state = load_json(cfg["state"])
    missing = reg.build_missing(state)
    if missing:
        raise Stop(EXIT_USAGE, "the registry build is not finished (missing: %s); nothing is "
                   "backed up from a half-built registry." % ", ".join(missing),
                   "finish it from the Session with %s." % cmd(
                       "python3 registry.py", ("--profile %s" % shlex.quote(cfg["profile"])) if cfg.get("profile") else "",
                       "create --company", shlex.quote(state.get("company") or "<company>"),
                       "--state", shlex.quote(cfg["state"])))
    bin_path = cfg.get("lark_bin") or "lark-cli"
    why = lark_bin_problem(bin_path)
    if why:
        raise lark_bin_stop(cfg, bin_path, why)
    lark = make_lark(reg, cfg)
    again = again_cmd(args, cfg)  # on the company computer, as the backup's own user
    try:
        return backup(reg, lark, schema, cfg, state, local, started, again, args)
    except LarkNoStart as exc:
        raise no_start_stop(cfg, exc, again)
    except reg.LarkError as exc:
        raise lark_stop(cfg, exc, again)
    except reg.Mismatch as exc:
        raise Stop(EXIT_USAGE, "the registry does not read as it should: %s." % exc,
                   "run %s from the Session." % cmd("python3 registry.py", "check", "--state",
                                                    shlex.quote(cfg["state"])))


def human(n):
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d %s" % (n, unit)) if unit == "bytes" else ("%.1f %s" % (n, unit))
        n /= 1024.0


def read_index(local):
    try:
        return load_json(os.path.join(local, ATTACH_DIR, INDEX))
    except (OSError, ValueError):
        return {}


def write_index(local, attachments, stamp):
    index = read_index(local)
    for a in attachments:
        if a["token"] not in index:
            index[a["token"]] = {"size": a["size"], "sha256": a["sha256"], "name": a["name"],
                                 "first_backup": stamp}
    try:
        os.makedirs(os.path.join(local, ATTACH_DIR), exist_ok=True)
        write_json_durable(os.path.join(local, ATTACH_DIR, INDEX), index)
    except OSError as exc:
        raise Stop(EXIT_FOLDER, "the attachment index in %s cannot be written: %s." % (local, exc),
                   "free space or fix that folder's permissions, then %s." % rerun_words())


# Lark's answers that refuse a file outright: no retry, and three in a row stop the fetching.
REFUSED_HARD = ("403", "99991672")
EARLY_STOP = 3


def refusal_code(exc):
    """Lark's code for a refused download: "403", "99991672", another code or HTTP status, or None.

    None is a call Lark never answered with a code (a dropped connection, a time limit, a file that came
    down the wrong size): that still stops the run. Read from lark-cli 1.0.97's own
    answers: a 403 is data.code 403 with failed[].error "HTTP 403";
    a missing scope is data.code 400 with failed[].error "HTTP 400: {"code":99991672,...}",
    or error.code 99991672 on other verbs."""
    ans = getattr(exc, "answer", None)
    if not isinstance(ans, dict):
        return None
    text = json.dumps(ans)
    if "99991672" in text:
        return "99991672"
    data = ans.get("data") if isinstance(ans.get("data"), dict) else {}
    err = ans.get("error") if isinstance(ans.get("error"), dict) else {}
    codes = [data.get("code"), err.get("code")] + [f.get("code") for f in data.get("failed") or [] if isinstance(f, dict)]
    if 403 in codes or "403" in [str(c) for c in codes]:
        return "403"
    code = next((c for c in codes if c not in (None, "", 0)), None)
    return str(code) if code is not None else None


def refusal_next(cfg, code, again):
    """What the Next line says for one cause of refused files."""
    if code == "403":
        if is_app(cfg):
            return ("the Data Hub's download setting allows only full access, and the backup app's share is not "
                    "full access; share it full access: the Chief runs `python3 org.py --profile <their "
                    "profile> share-to-app --state <his state file> --app-id %s --kind Backup` on his own machine, "
                    "then run %s" % (cfg.get("app_id"), again))
        return ("the Data Hub's download setting allows only full access, and the login of profile %s does not hold "
                "full access on it; run the backup with the Chief's login (they own the Data Hub), then "
                "run %s"
                % (cfg.get("profile") or "<p>", again))
    if code == "99991672":
        return ("the app lacks `docs:document.media:download`; add it in the developer console, the app > Permissions "
                "& Scopes (and publish a new version if the console asks for one; `registry.py scopes --for backup` "
                "prints the whole list), then run %s" % again)
    return None


def fetch_attachments(reg, lark, hub, local, wanted, again):
    """Every attachment file the backed-up tables point at, in the local store.

    A token the index already holds, whose file is still there at its size,
    is not fetched again. Every other file is downloaded into a landing
    folder, its size checked against Lark's and its SHA-256 taken, then moved
    into the store. A file Lark refuses (an answer with a code) is listed
    and the fetching goes on, so every other file is kept; after three refusals
    in a row with the same 403 or 99991672 the rest are not tried. A call Lark
    never answers stops the whole run, as before.
    Returns (the manifest's attachment list, refused, not tried, why it stopped early or None)."""
    index = read_index(local)
    landing = os.path.join(local, ATTACH_DIR, LANDING)
    out, refused, untried, stopped = [], [], [], None
    run_code, run_len = None, 0
    for token in sorted(wanted):
        w = wanted[token]
        if not TOKEN.match(token):
            raise Stop(EXIT_MISMATCH, "attachment '%s' on '%s' has a file token this backup does not "
                       "trust as a file name (%r)." % (w["name"], w["table"], token[:40]),
                       "send this line to whoever looks after this computer.")
        rel = attach_rel(token)
        path = os.path.join(local, rel)
        known = index.get(token)
        entry = {"token": token, "name": w["name"], "path": rel, "table_id": w["table_id"],
                 "record_id": w["record_id"], "column": w["column"]}
        if known and os.path.isfile(path) and os.path.getsize(path) == known["size"]:
            entry.update(size=known["size"], sha256=known["sha256"], fetched=False)
            out.append(entry)
            continue
        where = {"table": w["table"], "table_id": w["table_id"], "record_id": w["record_id"], "token": token,
                 "name": w["name"]}
        if stopped:
            untried.append(where)
            continue
        try:
            os.makedirs(landing, exist_ok=True)
            os.makedirs(os.path.dirname(path), exist_ok=True)
        except OSError as exc:
            raise Stop(EXIT_FOLDER, "the local backup folder %s cannot be written: %s." % (local, exc),
                       "free space or fix that folder's permissions, then run %s." % again)
        part = os.path.join(landing, token)

        def one():
            if os.path.exists(part):
                os.remove(part)
            got = lark.download(hub, w["table_id"], w["record_id"], token, part, w.get("lark_size"))
            size = os.path.getsize(part) if os.path.isfile(part) else -1
            said = got.get("size_bytes", got.get("size"))
            if size < 0 or (said is not None and size != said) or \
                    (w.get("lark_size") is not None and size != w["lark_size"]):
                raise reg.LarkError("attachment %s came down as %d bytes; Lark says %s"
                                    % (token, size, said if said is not None else w.get("lark_size")))
            return size

        def refused_or_retried():
            # retrying()'s three tries, except that a 403 or a missing scope is Lark's answer, not a
            # blip: asked again it says the same, so it is not asked again.
            sleeps = env_list("MSB_BACKUP_RETRY_SLEEP", [3, 10])
            for attempt in range(len(sleeps) + 1):
                try:
                    return one()
                except reg.LarkError as exc:
                    if attempt == len(sleeps) or refusal_code(exc) in REFUSED_HARD:
                        raise
                    time.sleep(sleeps[attempt])

        try:
            size = refused_or_retried()
            sha = file_digest(part)
            os.replace(part, path)
        except reg.LarkError as exc:
            code = refusal_code(exc)
            if code is None:
                raise reg.LarkError("attachment '%s' (%s) on '%s' could not be fetched: %s"
                                    % (w["name"], token, w["table"], exc))
            refused.append(dict(where, code=code, why=str(exc)[:200]))
            run_len = run_len + 1 if code == run_code else 1
            run_code = code
            if code in REFUSED_HARD and run_len >= EARLY_STOP:
                stopped = "Lark refused %d files in a row with %s" % (run_len, "HTTP 403" if code == "403" else code)
            continue
        except OSError as exc:
            raise Stop(EXIT_FOLDER, "attachment '%s' could not be saved in %s: %s." % (w["name"], local, exc),
                       "free space or fix that folder's permissions, then run %s." % again)
        run_code, run_len = None, 0
        entry.update(size=size, sha256=sha, fetched=True)
        out.append(entry)
    return out, refused, untried, stopped


def check_own_scopes(lark, cfg, schema):
    """Before the backup app reads anything, it asks Lark for its own scopes.

    Returns (sentence, checked, other) or None on a person's own login (that is not the backup app, and its
    scopes are that person's). The sentence goes on the result line, last-run.json and the manifest:
    "scopes checked: ..." or "scopes not checked: <why>" (the run goes on, and never counts as checked).
    checked is the boolean beside it (`scopes_checked`, which the heartbeat alarms from): True only when
    Lark's list came back and held nothing outside backup_scopes. other: entries that are not tenant scopes,
    recorded in the manifest, never judged. Any tenant scope outside backup_scopes, granted or only requested,
    stops the run before any read; fewer than the five granted does not (the run may fail later on its own)."""
    if not is_app(cfg):
        return None
    want = list(schema["backup_scopes"]["app"])
    # Lark's own two, which it adds to logins unasked and never lets anyone remove; neither can write.
    tolerated = list(schema["scope_check"].get("tolerated") or [])
    held, why = lark.own_scopes()
    if held is None:
        return "scopes not checked: %s" % why, False, []
    extra = [x for x in held["granted"] if x not in want and x not in tolerated]
    waiting = [x for x in held["pending"] if x not in want and x not in tolerated]
    if extra or waiting:
        def names(xs):
            return " and ".join(xs) if len(xs) < 3 else ", ".join(xs[:-1]) + " and " + xs[-1]
        cfg["_scopes"] = "scopes refused: the app %s" % "; ".join(
            ([("holds %s" % ", ".join(extra))] if extra else []) +
            ([("has requested %s (waiting for approval)" % ", ".join(waiting))] if waiting else []))
        cfg["_scopes_checked"] = False
        said = ([("holds %s," % ", ".join(extra))] if extra else []) + (
            [("has requested %s, waiting for approval," % ", ".join(waiting))] if waiting else [])
        nxts = []
        if extra:
            # On a free tenant the removal took effect at once, with nothing to publish
            nxts.append("the backup app holds %s, which can write; remove %s in the developer console, the app > "
                        "Permissions & Scopes, each row's Remove (and publish a new version if the console asks "
                        "for one)"
                        % (names(extra), "them" if len(extra) > 1 else "it"))
        if waiting:
            nxts.append("the backup app has requested %s, which is waiting for approval and would let it write; "
                        "withdraw the request in the developer console (the app > Permissions & Scopes, or the "
                        "version that asks for it), and do not approve it" % names(waiting))
        raise Stop(EXIT_USAGE, "the backup refused to run: its app %s %s outside its %d read scopes "
                   "(backup_scopes). Nothing was read." % (cfg["app_id"], " and ".join(said), len(want)),
                   "%s, then %s." % ("; and ".join(nxts), rerun_words()))
    have = [x for x in want if x in held["granted"]]
    if len(have) == len(want):
        words = "scopes checked: the app holds all of its %d read scopes and nothing else" % len(want)
    else:
        words = ("scopes checked: the app holds %d of its %d read scopes and nothing else; missing: %s"
                 % (len(have), len(want), ", ".join(x for x in want if x not in have)))
    return words, True, held["other"]


def backup(reg, lark, schema, cfg, state, local, started, again, args):
    # 0. The backup app's own scopes, before it reads anything.
    own = check_own_scopes(lark, cfg, schema)
    scopes, scopes_checked, scopes_other = own if own else (None, None, [])
    cfg["_scopes"] = scopes  # for this run's last-run.json, a failure included
    cfg["_scopes_checked"] = scopes_checked
    also = "; %s" % scopes if scopes and scopes.startswith("scopes not checked") else ""
    # 1. The registry's schema version and Data Hub, before anything is read.
    info = retrying(reg, reg.read_info_row, lark, state)
    try:
        version = int(float(cell(reg, info.get(INFO_VERSION))))
    except (TypeError, ValueError):
        version = None
    mine = schema["schema_version"]
    if version != mine:
        if version is None:
            words, nxt = ("the registry has no readable Schema version cell",
                          "run `python3 registry.py check --state %s` from the Chief's Session."
                          % shlex.quote(cfg["state"]))
        elif version < mine:
            words = ("the registry is at schema %s and this backup script expects %s: update the "
                     "registry" % (version, mine))
            nxt = ("the Chief runs the newer my-second-brain's registry script from their "
                   "Session, then runs %s." % again)
        else:
            words = ("the registry is at schema %s and this backup script only knows %s: update "
                     "this side" % (version, mine))
            nxt = ("update my-second-brain on this computer%s, then run %s." % (
                " and say \"%s\" (%s) to a Session" % (WORDS_EN, WORDS_ZH) if args.scheduled else "", again))
        raise Stop(EXIT_SCHEMA, "backup refused: %s." % words, nxt)
    hub = state["data_hub_base"]["token"]
    if cell(reg, info.get(INFO_HUB)) != hub:
        raise Stop(EXIT_USAGE, "Registry Info names Data Hub %s but the state file says %s: the "
                   "backup does not guess which one holds the data."
                   % (cell(reg, info.get(INFO_HUB)), hub),
                   "run `python3 registry.py check --state %s` from the Chief's Session."
                   % shlex.quote(cfg["state"]))

    # 2. What the Table Registry says to back up.
    take, skipped, warnings, every = read_plan(reg, lark, state)
    ops, ops_take = ops_plan(schema, state)
    if not take and not ops_take:
        # A Data Hub of Mirrors only is a legitimate start, not a fault.
        # One plain line, no Next: the first Source table registered is backed
        # up by the next run with no extra step.
        words = nothing_words(skipped) + also
        print("NOTHING TO BACK UP: %s." % words)
        for w in warnings:
            print("  WARNING: " + w)
        logs = copy_logs(cfg, local)
        write_last(local, "nothing", words, scopes=scopes, scopes_checked=scopes_checked_of(cfg), logs=logs)
        # The Mirrors' counts still move with the software that feeds them.
        refresh_row_counts(reg, lark, cfg, state, every, local)
        return EXIT_OK
    # A Data Hub of Mirrors only, in a company: Requests and Sharing Sweeps are still born in Operations and
    # nowhere else, so they are backed up like any Source table.
    hub_tables = hub_counts(reg, lark, hub) if take else None

    # 3. Export each table into a folder no one reads as a backup yet.
    stamp, n = started.strftime("%Y-%m-%d_%H%M%S"), 1
    base_stamp = stamp
    # Only the local folder is looked at here: the off-machine folder is touched
    # only by the timed child process, since that is the one that can hang.
    while os.path.exists(os.path.join(local, stamp)):
        n += 1
        stamp = "%s-%d" % (base_stamp, n)
    work = os.path.join(local, INCOMING + stamp)
    final = os.path.join(local, stamp)
    try:
        os.mkdir(work)
    except OSError as exc:
        raise Stop(EXIT_FOLDER, "the local backup folder %s cannot be written: %s." % (local, exc),
                   "free space or fix that folder's permissions, then run %s." % again)
    tables, missing, wanted = [], [], {}
    for t in take:
        live = hub_tables.get(t["table_id"]) if t["table_id"] else None
        if live is None:
            missing.append({"table": t["table"], "table_id": t["table_id"],
                            "reason": "Table ID is blank" if not t["table_id"] else
                            "Table ID %s is not a table in the Data Hub" % t["table_id"]})
            continue
        records, meta, fields, note = export_table(reg, lark, hub, t["table_id"], live.get("count"))
        attach = [e["name"] for e in map(reg._field_entry, fields) if e["type"] == "attachment"]
        for r in records:
            for col in attach:
                for a in r["values"].get(col) or []:
                    if isinstance(a, dict) and a.get("file_token"):
                        wanted.setdefault(a["file_token"], {
                            "token": a["file_token"], "name": a.get("name"), "lark_size": a.get("size"),
                            "table": t["table"], "table_id": t["table_id"],
                            "record_id": r["record_id"], "column": col})
        body = {"backup_file_version": FILE_VERSION, "table": t["table"], "live_name": live["name"],
                "table_id": t["table_id"], "data_hub_base": hub, "exported_at": iso(now()),
                "timezone": meta.get("timezone"), "columns": meta["columns"],
                "column_ids": meta["column_ids"], "column_types": meta["column_types"],
                "fields": fields, "attachment_columns": attach,
                "record_count": len(records), "records": records}
        fname = "%s (%s).json" % (safe_name(t["table"]), t["table_id"])
        try:
            data = write_json_durable(os.path.join(work, fname), body)
        except OSError as exc:
            raise Stop(EXIT_FOLDER, "the local backup folder %s cannot be written: %s." % (local, exc),
                       "free space or fix that folder's permissions, then run %s." % again)
        entry = {"table": t["table"], "table_id": t["table_id"], "file": fname,
                 "records": len(records), "bytes": len(data), "sha256": digest(data)}
        if attach:
            entry["attachment_columns"] = attach
        if note:
            entry["note"] = note
        tables.append(entry)
    ops_files = export_operations(reg, lark, cfg, ops, ops_take, work, local, again)
    attachments, refused, untried, stopped = fetch_attachments(reg, lark, hub, local, wanted, again)
    if untried:
        stopped = "%s, so the other %d were not tried: Lark would refuse them the same way" % (stopped, len(untried))
    manifest = {"backup_manifest_version": MANIFEST_VERSION, "stamp": stamp,
                "started": iso(started), "company": state.get("company"),
                "registry_base": state["registry_base"]["token"], "data_hub_base": hub,
                "schema_version": version, "tables": tables, "skipped": skipped,
                "missing": missing, "warnings": warnings, "complete": not missing and not refused,
                "attachments": attachments}
    if ops_take:
        manifest["operations_base"] = ops
        manifest["operations"] = ops_files
    if scopes:
        manifest["scopes"] = scopes
        manifest["scopes_checked"] = bool(scopes_checked)
        if scopes_other:
            manifest["scopes_not_tenant"] = scopes_other  # Lark listed them; not the app's own, never judged
    if refused:
        # Every row and every file Lark gave is kept, and the copy says it is INCOMPLETE.
        manifest["status"] = "INCOMPLETE"
        manifest["refused"] = refused
        if untried:
            manifest["not_tried"] = untried
            manifest["stopped_early"] = stopped
        manifest["incomplete"] = "%d of %d attachment file(s) refused by Lark%s" % (
            len(refused), len(wanted), (", %d not tried" % len(untried)) if untried else "")
    write_json_durable(os.path.join(work, MANIFEST), manifest)
    if fault("local-corrupt") and tables:
        flip_byte(os.path.join(work, tables[0]["file"]))
    fetched = [a for a in attachments if a["fetched"]]
    if fault("local-attach-corrupt") and fetched:
        flip_byte(os.path.join(local, fetched[0]["path"]))

    # 4. Read the local copy back before it gets its real name.
    problems = read_back(work, manifest)
    if problems:
        raise Stop(EXIT_MISMATCH, "the local copy did not read back as written: %s. It is not "
                   "kept as a backup." % "; ".join(problems[:3]),
                   "check the disk of %s, then run %s." % (local, again))
    os.rename(work, final)

    # 5. The off-machine copy, read back there.
    timeout = float(os.environ.get("MSB_BACKUP_OFFSITE_TIMEOUT") or cfg.get("offsite_timeout") or 600)
    timeout += sum(a["size"] for a in fetched) / 2097152.0  # and a second per 2 MB of new files
    out, err = copy_offsite(final, cfg["offsite"], stamp, timeout)
    if err:
        raise Stop(EXIT_FOLDER, "%s. The local copy %s is good; the off-machine copy is not." % (err, final),
                   "make sure %s is there and syncing, then run %s." % (cfg["offsite"], again))
    if out["problems"]:
        raise Stop(EXIT_MISMATCH, "the off-machine copy did not read back as written: %s."
                   % "; ".join(out["problems"][:3]),
                   "check %s, then run %s." % (cfg["offsite"], again))

    # Both copies of every attachment read back: only now does the store's
    # index learn them, so the next run skips them (an INCOMPLETE run's too).
    write_index(local, attachments, stamp)
    rows = sum(t["records"] for t in tables)
    files = ("%d attachment file(s) (%d fetched this run, %s)" % (
        len(attachments), len(fetched), human(sum(a["size"] for a in fetched))))
    if refused:
        causes = []
        for r in refused:
            if r["code"] not in causes:
                causes.append(r["code"])
        named = "; ".join("'%s' (%s) on '%s' %s" % (r["name"], r["token"], r["table"],
                                                    "HTTP 403" if r["code"] == "403" else r["code"])
                          for r in refused[:3]) + ("; and %d more" % (len(refused) - 3) if len(refused) > 3 else "")
        words = ("the backup is INCOMPLETE: Lark refused %d of %d attachment file(s) (%s)%s. Every row of %d Source "
                 "table(s) and the %d file(s) Lark gave are in %s and %s, both read back, and the manifest lists each "
                 "file not kept. It is not a good backup%s%s" % (
                     len(refused), len(wanted), named, "; %s" % stopped if untried else "", len(tables),
                     len(attachments), final, out["folder"], (". Also not backed up: %s" % ", ".join(
                         "'%s' (%s)" % (m["table"], m["reason"]) for m in missing)) if missing else "", also))
        # On the company computer `again` already runs as the backup's own user;
        # the share-to-app line stays as it is: the Chief runs that on their own machine.
        here = again
        nxts = [refusal_next(cfg, c, here) for c in causes]
        nxt = "; and ".join(x for x in nxts if x) or None
        if not nxt or not all(nxts):
            other = lark_stop(cfg, reg.LarkError(refused[0]["why"]), here).nxt.rstrip(".")
            nxt = "; and ".join([x for x in nxts if x] + [other])
        for w in warnings:
            print("  WARNING: " + w)
        stop = Stop(EXIT_LARK, words + ".", nxt + ("." if not nxt.endswith(".") else ""))
        stop.incomplete = stamp
        raise stop
    if missing:
        words = ("backed up %d Source table(s) but not %s; the rest is in %s and %s, both read "
                 "back%s" % (len(tables), ", ".join("'%s' (%s)" % (m["table"], m["reason"]) for m in missing),
                             final, out["folder"], also))
        nxt = ("fix the Table ID in the Table Registry (`python3 registry.py check --state %s` names "
               "it), then run %s." % (shlex.quote(cfg["state"]), again))
        for w in warnings:
            print("  WARNING: " + w)
        raise Stop(EXIT_MISMATCH, words + ".", nxt)
    # The BACKED UP line names the scope check either way, in the one sentence `status`
    # prints after "Scopes:" ("scopes checked: ..." or "scopes not checked: <why>"), never a second wording.
    shown = "; %s" % scopes if scopes else ""
    hub_words = ("%d Source table(s), %d row(s), %s" % (len(tables), rows, files) if take else
                 "no Source table (%s)" % nothing_words(skipped).replace("; nothing to back up yet", ""))
    ops_words = ("; Operations' %s" % " and ".join("%s (%d row(s))" % (o["table"], o["records"]) for o in ops_files)
                 if ops_files else "")
    words = ("%s%s, to %s and %s; both read back%s."
             % (hub_words, ops_words, final, out["folder"], shown))
    print("BACKED UP: " + words)
    for s in skipped:
        print("  skipped '%s': Mirror, a copy of another system" % s["table"])
    for w in warnings:
        print("  WARNING: " + w)
    logs = copy_logs(cfg, local)
    write_last(local, "ok", words, good=(iso(now()), stamp), scopes=scopes, scopes_checked=scopes_checked_of(cfg),
               logs=logs)
    refresh_row_counts(reg, lark, cfg, state, every, local, tables, hub_tables)
    return EXIT_OK


def ops_plan(schema, state):
    """(Operations token, [(key, table id, table name)]) for the tables exported each run; (None, []) without an
    Operations Base (a company of one). Machine Health is never among them."""
    ops = (state.get("operations_base") or {}).get("token")
    tables = state.get("operations_tables") or {}
    if not ops:
        return None, []
    return ops, [(k, tables[k], schema["operations_tables"][k]["table_name"]) for k in OPS_EXPORT if tables.get(k)]


def export_operations(reg, lark, cfg, ops, take, work, local, again):
    """Export Operations' Requests and Sharing Sweeps into the backup folder, like a Source table; manifest entries.

    A refusal fails the run as any Lark refusal does, with a Next that names the Operations share."""
    out = []
    for key, tid, name in take:
        try:
            records, meta, fields, note = export_table(reg, lark, ops, tid, None)
        except reg.LarkError as exc:
            stop = lark_stop(cfg, exc, again)
            if is_app(cfg):
                stop = Stop(EXIT_LARK, "Lark did not give the backup Operations' %s: %s." % (name, exc),
                            "the Chief shares the Operations Base with the backup app as view, on their own "
                            "machine (`org.py share-to-app --kind Backup`, which also reads the share back), then "
                            "run %s." % again)
            raise stop
        body = {"backup_file_version": FILE_VERSION, "table": name, "table_id": tid, "operations_base": ops,
                "exported_at": iso(now()), "timezone": meta.get("timezone"), "columns": meta["columns"],
                "column_ids": meta["column_ids"], "column_types": meta["column_types"], "fields": fields,
                "record_count": len(records), "records": records}
        fname = "Operations %s (%s).json" % (safe_name(name), tid)
        try:
            data = write_json_durable(os.path.join(work, fname), body)
        except OSError as exc:
            raise Stop(EXIT_FOLDER, "the local backup folder %s cannot be written: %s." % (local, exc),
                       "free space or fix that folder's permissions, then run %s." % again)
        entry = {"table": name, "table_id": tid, "file": fname, "records": len(records), "bytes": len(data),
                 "sha256": digest(data)}
        if note:
            entry["note"] = note
        out.append(entry)
    return out


# [logs ride along]

def computer_name():
    """The folder a computer's logs go to: its short host name, made safe for a folder."""
    return safe_name((platform.node() or "").split(".")[0] or "this-computer").replace(" ", "-")


def log_sources(dirs):
    """([(source file, path under logs/<computer>/)], skipped names, missing folders) for the config's log_dirs.

    Only the files directly in each folder whose names end in .log are copied; every other file is named as
    skipped (a log folder may hold a model's unparsed output, which never leaves its computer)."""
    files, skipped, missing, used = [], [], [], {}
    for d in dirs or []:
        d = os.path.abspath(os.path.expanduser(d))
        if not os.path.isdir(d):
            missing.append(d)
            continue
        sub = safe_name(os.path.basename(d.rstrip(os.sep)) or "logs")
        if sub in used and used[sub] != d:
            sub = safe_name("%s-%s" % (os.path.basename(os.path.dirname(d.rstrip(os.sep))), sub))
        used[sub] = d
        for name in sorted(os.listdir(d)):
            full = os.path.join(d, name)
            if name.startswith(".") or not os.path.isfile(full):
                continue
            if name.endswith(LOG_SUFFIX):
                files.append((full, os.path.join(sub, name)))
            else:
                skipped.append(full)
    return files, skipped, missing


def copy_log_files(root, computer, files):
    """Copy each log into root/logs/<computer>/, the newer over the older, and read it back by size and SHA-256.

    Copy only: the source is never moved, renamed or cut. Returns (copied, problems)."""
    copied, problems = 0, []
    for src, rel in files:
        dst = os.path.join(root, LOGS, computer, rel)
        try:
            st = os.stat(src)
            if os.path.isfile(dst):
                dt = os.stat(dst)
                if dt.st_size == st.st_size and dt.st_mtime >= st.st_mtime:
                    continue  # already there, not newer
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            part, h, size = dst + ".part", hashlib.sha256(), 0
            with open(src, "rb") as fin, open(part, "wb") as fout:
                for chunk in iter(lambda: fin.read(1 << 20), b""):
                    h.update(chunk)
                    size += len(chunk)
                    fout.write(chunk)
                fout.flush()
                os.fsync(fout.fileno())
            os.replace(part, dst)
            os.utime(dst, (st.st_atime, st.st_mtime))
            if fault("log-corrupt"):
                flip_byte(dst)
            if os.path.getsize(dst) != size or file_digest(dst) != h.hexdigest():
                problems.append("%s did not read back as copied" % dst)
                continue
            copied += 1
        except OSError as exc:
            problems.append("%s could not be copied to %s: %s" % (src, dst, exc.strerror or exc))
    return copied, problems


def copy_logs(cfg, local):
    """The log copy at the end of a good run: into both backup places, read back. Never fails the run: a problem
    is one WARNING line and the `logs` entry of last-run.json. None when the config names no log folder."""
    dirs = cfg.get("log_dirs") or []
    if not dirs:
        return None
    computer = computer_name()
    files, skipped, missing = log_sources(dirs)
    problems = ["the log folder %s is not there" % d for d in missing]
    here, p1 = copy_log_files(local, computer, files)
    problems += p1
    there = 0
    if files:
        timeout = float(os.environ.get("MSB_BACKUP_OFFSITE_TIMEOUT") or cfg.get("offsite_timeout") or 600)
        try:
            proc = subprocess.run([sys.executable, os.path.abspath(__file__), "_copy-logs", "--root", cfg["offsite"],
                                   "--computer", computer, "--files", json.dumps(files)],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                  universal_newlines=True, timeout=timeout)
            res = json.loads(proc.stdout.strip().splitlines()[-1])
            there, p2 = res["copied"], res["problems"]
            problems += p2
        except subprocess.TimeoutExpired:
            problems.append("the off-machine folder %s did not answer within %d seconds" % (cfg["offsite"], timeout))
        except (ValueError, IndexError, KeyError):
            problems.append("the off-machine log copy stopped: %s" % (proc.stderr or proc.stdout).strip()[-200:])
    result = {"computer": computer, "files": len(files), "copied_local": here, "copied_offsite": there}
    if skipped:
        result["skipped"] = skipped
    where = os.path.join(LOGS, computer)
    print("  Logs: %d file(s) from %d folder(s) in %s of both places (%d copied here, %d off-machine; the rest "
          "unchanged), read back." % (len(files), len(dirs) - len(missing), where, here, there)
          if not problems else "  Logs: %d file(s) from %d folder(s) to %s of both places." % (
              len(files), len(dirs) - len(missing), where))
    if skipped:
        print("  Logs: not copied, not a .log file: %s" % ", ".join(skipped))
    if problems:
        warning = "the log copy did not finish (the data backup above is good): %s" % "; ".join(problems[:3])
        result["warning"] = warning
        print("  WARNING: " + warning)
    return result


def verb_copy_logs(args):
    """Child side of the off-machine log copy: prints one JSON line."""
    try:
        if fault("offsite-hang"):
            time.sleep(10 ** 6)
        if not os.path.isdir(args.root):
            print(json.dumps({"copied": 0, "problems": ["the off-machine folder %s is not there" % args.root]}))
            return 0
        copied, problems = copy_log_files(args.root, args.computer, [tuple(f) for f in json.loads(args.files)])
        print(json.dumps({"copied": copied, "problems": problems}))
    except Exception as exc:
        print(json.dumps({"copied": 0, "problems": ["the off-machine log copy stopped: %s" % exc]}))
    return 0


def refresh_row_counts(reg, lark, cfg, state, every, local, backed=(), hub_tables=None):
    """Write each Table Registry row's Row count, Mirrors included, through
    registry.py, read back.

    A table this run backed up gets the rows it backed up (read twice when
    Lark's count disagreed); every other table, Mirrors and all, gets Lark's
    own `+table-list` records_count. A row whose count already matches is not
    written. Runs after a good backup and after NOTHING TO BACK UP.

    The run's result is already recorded when this runs: a refresh that fails
    only warns, names what finishes it, and leaves the exit code at 0 and
    last_good where the run put it."""
    if is_app(cfg):
        # The backup app reads the registry only (view: an app with edit there could change who
        # approves money). The Chief's end-of-day backup, which runs as the Chief, keeps the
        # Row count current (that run stays even where a schedule exists).
        print("  Row count: left to the Chief's end-of-day backup (this run is the backup app, which only "
              "reads the registry).")
        return
    backed = {t["table_id"]: t["records"] for t in backed}
    misses, stray, done, current, seen = [], [], [], 0, set()
    listing_error = None
    if hub_tables is None and any(r["table_id"] and r["table_id"] not in backed for r in every):
        try:
            hub_tables = hub_counts(reg, lark, state["data_hub_base"]["token"])
        except Exception as exc:  # never let the count undo the run
            listing_error = str(exc)
    for r in every:
        tid = r["table_id"]
        if tid in seen:
            continue
        seen.add(tid)
        if tid in backed:
            count = backed[tid]
        elif not tid:
            stray.append((r, "its Table ID is blank"))
            continue
        elif listing_error is not None:
            stray.append((r, "Lark's table list did not answer: %s" % listing_error))
            continue
        else:
            live = (hub_tables or {}).get(tid)
            if live is None:
                stray.append((r, "Table ID %s is not a table in the Data Hub" % tid))
                continue
            try:
                count = int(live.get("count"))
            except (TypeError, ValueError):
                stray.append((r, "Lark's table list gave no row count for it"))
                continue
        if r.get("row_count") == count:
            current += 1
            continue
        try:
            retrying(reg, reg.set_row_count, lark, state, tid, count)
            done.append((r, count))
        except (reg.LarkError, reg.Mismatch) as exc:
            misses.append((r, count, str(exc)))
        except Exception as exc:  # never let the count undo the run
            misses.append((r, count, "%s: %s" % (type(exc).__name__, exc)))
    if done:
        print("  Row count refreshed in the Table Registry: %s%s." % (
            ", ".join("'%s' %d" % (r["table"], c) for r, c in done),
            "; %d already current" % current if current else ""))
    elif current and not misses:
        print("  Row count already current in the Table Registry for %d table(s)." % current)
    if not misses and not stray:
        return
    prof = (" --profile %s" % shlex.quote(cfg["profile"])) if cfg.get("profile") else ""
    if cfg.get("lark_bin"):
        prof += " --lark-bin %s" % shlex.quote(cfg["lark_bin"])
    registry = shlex.quote(os.path.join(REGISTRY_DIR, "registry.py"))
    for r, c, why in misses:
        print("  WARNING: the run is good, but the Table Registry's Row count for '%s' was not "
              "refreshed: %s." % (r["table"], why))
    for r, why in stray:
        print("  WARNING: the run is good, but the Table Registry's Row count for '%s' was not "
              "refreshed: %s." % (r["table"], why))
    steps = ["`python3 %s%s set-row-count --state %s --table-id %s --count %d`" % (
        registry, prof, shlex.quote(cfg["state"]), r["table_id"], c) for r, c, _ in misses]
    if any(not why.startswith("Lark's table list did not answer") for _, why in stray):
        steps.append("`python3 %s%s check --state %s` to find the Table ID to fix" % (
            registry, prof, shlex.quote(cfg["state"])))
    # A count Lark's table list could not give is refreshed by the next run on
    # its own; no Next line sends anyone back to `run` (no loop).
    later = ("the counts Lark's table list did not give refresh by themselves on the next backup run"
             if listing_error is not None else "")
    if steps:
        print("Next: %srun %s.%s" % ("once Lark answers, " if misses else "", " and ".join(steps),
                                      " " + later[0].upper() + later[1:] + "." if later else ""))
    else:
        print("Next: nothing to run; %s." % later)
    last = read_last(local)
    last["row_count_warning"] = "; ".join(["'%s': %s" % (r["table"], why) for r, _, why in misses] +
                                          ["'%s': %s" % (r["table"], why) for r, why in stray])
    try:
        write_json_durable(os.path.join(local, LAST_RUN), last)
    except OSError:
        pass


def newest_good(local):
    stamps = sorted(n for n in os.listdir(local)
                    if not n.startswith(".") and os.path.isfile(os.path.join(local, n, MANIFEST)))
    return stamps[-1] if stamps else None


def verb_verify(args):
    cfg = resolve(args)
    local = cfg["local"]
    if not os.path.isdir(local):
        raise Stop(EXIT_FOLDER, "the local backup folder %s is not there." % local,
                   "plug in or recreate it, then run verify again.")
    stamp = args.stamp or newest_good(local)
    last = read_last(local)
    if not stamp and last.get("result") == "nothing":
        # The last run found no Source table; that is clean, not a backup
        # still owed, so no Next line sends anyone back to `run`.
        print("NOTHING TO BACK UP: %s (as the run at %s found)." % (
            (last.get("message") or "nothing to back up yet").rstrip("."), last.get("last_run")))
        return EXIT_OK
    failed = failed_run(last)
    also = "; and %s" % failed if failed else ""
    if not stamp:
        raise Stop(EXIT_FOLDER, "there is no backup in %s yet%s." % (local, also),
                   last.get("next") if failed and last.get("next") else
                   "run %s." % again_cmd(args, cfg, here=False))
    folder = os.path.join(local, stamp)
    try:
        manifest = load_json(os.path.join(folder, MANIFEST))
    except (OSError, ValueError) as exc:
        raise Stop(EXIT_MISMATCH, "backup %s has no readable manifest (%s)%s." % (folder, exc, also),
                   "run a new backup with %s." % again_cmd(args, cfg, here=False))
    problems = read_back(folder, manifest, "all")
    off = os.path.join(cfg["offsite"], stamp)
    timeout = float(os.environ.get("MSB_BACKUP_OFFSITE_TIMEOUT") or cfg.get("offsite_timeout") or 600)
    try:
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "_read-back", "--folder", off,
                               "--manifest", os.path.join(folder, MANIFEST)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                              universal_newlines=True, timeout=timeout)
        problems += json.loads(proc.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        problems.append("the off-machine folder %s did not answer within %d seconds" % (off, timeout))
    except (ValueError, IndexError):
        problems.append("the off-machine read-back stopped: %s" % proc.stderr.strip()[-300:])
    rows = sum(t["records"] for t in manifest["tables"])
    if problems:
        raise Stop(EXIT_MISMATCH, "backup %s does not read back: %s%s." % (stamp, "; ".join(problems[:4]), also),
                   "run a new backup with %s." % again_cmd(args, cfg, here=False))
    if manifest.get("status") == "INCOMPLETE":
        # The copy is sound, but a run with a refused file is a failed run, so verify
        # never passes it (and so neither does Station 6's "the first backup reads back", which is verify).
        raise Stop(EXIT_MISMATCH, "backup %s is INCOMPLETE: %s; its %d table(s), %d row(s) and %d attachment "
                   "file(s) read back in %s and %s, but it is not a good backup." % (
                       stamp, manifest.get("incomplete") or "files were refused", len(manifest["tables"]), rows,
                       len(manifest.get("attachments", [])), folder, off),
                   last.get("next") if last.get("incomplete") == stamp and last.get("next") else
                   "fix what that run's Next line said, then run %s." % again_cmd(args, cfg, here=False))
    print("READ BACK: backup %s, %d table(s), %d row(s), %d attachment file(s), in %s and %s; every "
          "file matches its manifest%s." % (stamp, len(manifest["tables"]), rows,
                                            len(manifest.get("attachments", [])), folder, off,
                           "" if manifest.get("complete") else
                           " (this backup was marked incomplete: %s)" % ", ".join(
                               m["table"] for m in manifest.get("missing", []))))
    if failed:
        # The read-back is good, but it is of an older backup; say plainly
        # that the last run failed, when, and that run's own Next line (status
        # prints the same sentence and the same Next). Exit stays 0: what was
        # read back is sound.
        print("LAST RUN FAILED: %s. The backup read back above (%s) is older than that run, so "
              "anything changed in Lark since %s is not in it." % (
                  failed[0].upper() + failed[1:], stamp, last.get("last_good") or stamp))
        print("Next: %s" % (last.get("next") or "run %s." % again_cmd(args, cfg, here=False)))
    return EXIT_OK


def verb_read_back(args):
    """Child side of verify's off-machine read: prints a JSON list of problems."""
    try:
        if fault("offsite-hang"):
            time.sleep(10 ** 6)
        if not os.path.isdir(args.folder):
            print(json.dumps(["%s is not there" % args.folder]))
            return 0
        print(json.dumps(read_back(args.folder, load_json(args.manifest), "all")))
    except Exception as exc:
        print(json.dumps(["%s does not read: %s" % (args.folder, exc)]))
    return 0


def verb_status(args):
    cfg = resolve(args)
    last = read_last(cfg["local"]) if os.path.isdir(cfg["local"]) else {}
    if not last:
        print("NO BACKUP YET: nothing has run from %s." % args.config)
        print("Next: %s" % again_cmd(args, cfg, here=False))
        return EXIT_USAGE
    good = last.get("last_good")
    print("Last good backup: %s" % (good or "none yet"))
    print("Last run: %s, %s: %s" % (last.get("last_run"), last.get("result"), last.get("message")))
    if last.get("scopes"):
        print("Scopes: %s" % last["scopes"])  # Never silent, and "not checked" never counts as checked
    if failed_run(last):
        # The same run, time, reason and Next line verify prints. The
        # command base reads this verb's `Last run:` and `Next:` lines and exit 1.
        print("Next: %s" % (last.get("next") or "run %s." % again_cmd(args, cfg, here=False)))
        print_code_line(cfg)
        return EXIT_MISMATCH
    print_code_line(cfg)
    return EXIT_OK


def print_code_line(cfg):
    """One line when this skill's copy is run and the schedule on this Mac runs older code or an older registry
    state copy. Silent when current, when there is no schedule, and when the scheduled copy itself is run."""
    try:
        if cfg.get("state_from") or os.path.basename(cfg.get("_config_path") or "") == SCHED_CONFIG:
            return  # this is a scheduled copy's own config
        home, loaded = find_home(argparse.Namespace(home=None))
        if not os.path.isfile(os.path.join(home, "backup", "backup.py")) or \
                os.path.realpath(os.path.abspath(__file__)).startswith(os.path.realpath(home) + os.sep):
            return
        found, _ = code_findings(home, cfg["state"])
        n = len([f for f, v in found.items() if v != "current" and f != STATE_COPY])
        old_state = found.get(STATE_COPY) not in (None, "current")
        if n or old_state:
            print("Code: the scheduled backup is older than the skill (%s). Say: \"%s\" (%s)." % (
                ", ".join(([("%d file(s) differ" % n)] if n else []) + (["its registry state copy is older"]
                                                                          if old_state else [])), WORDS_EN, WORDS_ZH))
    except Exception:
        pass  # a status never fails on this line


def plist_text(python, script, config, home, path_dirs):
    args = [python, script, "run", "--config", config, "--scheduled", "--if-due", "20"]
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
             '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">',
             '<plist version="1.0">', "<dict>",
             "  <key>Label</key><string>%s</string>" % LABEL,
             "  <key>ProgramArguments</key>", "  <array>"]
    lines += ["    <string>%s</string>" % esc(a) for a in args]
    lines += ["  </array>",
              "  <key>StartInterval</key><integer>3600</integer>",
              "  <key>RunAtLoad</key><true/>",
              "  <key>WorkingDirectory</key><string>%s</string>" % esc(home),
              "  <key>StandardOutPath</key><string>%s</string>" % esc(os.path.join(home, "backup.log")),
              "  <key>StandardErrorPath</key><string>%s</string>" % esc(os.path.join(home, "backup.log")),
              "  <key>EnvironmentVariables</key>", "  <dict>",
              "    <key>PATH</key><string>%s</string>" % esc(":".join(path_dirs)),
              "  </dict>", "</dict>", "</plist>", ""]
    return "\n".join(lines)


# [installed code: one plan for prepare-schedule, code-status and apply-code]

# The schedule's own copy, file by file: where it sits in the schedule folder and where it comes from in this
# skill. prepare-schedule writes it, code-status compares it, apply-code swaps it. The registry state copy is
# compared the same way (ruled 2026-12-02: treat it like code): a copy older than the Chief's misses, for
# example, an Operations Base made after the schedule was prepared.
CODE_PLAN = (("backup/backup.py", os.path.abspath(__file__)),
             ("registry/registry.py", os.path.join(REGISTRY_DIR, "registry.py")),
             ("registry/registry-schema.json", SCHEMA_PATH))
STATE_COPY = "registry-state.json"
CODE_DIRS = ("backup", "registry")
INSTALLED = ".installed.json"
SCHED_CONFIG = "backup-config.json"
PREVIOUS, NEW = "code.previous", "code.new"
DEFAULT_HOME = "~/Library/Application Support/my-second-brain/backup"
WORDS_EN, WORDS_ZH = "apply the new version to my machines", "把新版套到我的机器上"


def plan_files(state):
    """[(path in the schedule folder, path it is copied from)]: the code, then the registry state copy."""
    return list(CODE_PLAN) + [(STATE_COPY, state)]


def fingerprint(path):
    try:
        return file_digest(path)
    except OSError:
        return None


def loaded_plist():
    return os.path.join(os.path.expanduser("~/Library/LaunchAgents"), LABEL + ".plist")


def find_home(args):
    """(schedule folder, loaded or not): --home; else the folder the loaded plist names; else the default."""
    if getattr(args, "home", None):
        home = os.path.abspath(os.path.expanduser(args.home))
    else:
        home = None
        try:
            import plistlib
            with open(loaded_plist(), "rb") as fh:
                home = plistlib.load(fh).get("WorkingDirectory")
        except Exception:
            pass
        home = os.path.abspath(home or os.path.expanduser(DEFAULT_HOME))
    return home, os.path.isfile(loaded_plist())


def chief_state(args, home):
    """The Chief's registry state file the copy came from: --state or --config, else the Chief's config the
    scheduled config recorded at install (none before v5.3.0), else None. Sets args.config to that config."""
    if not (getattr(args, "config", None) or getattr(args, "state", None)):
        try:
            args.config = load_json(os.path.join(home, SCHED_CONFIG)).get("config_from")
        except (OSError, ValueError):
            args.config = None
        if not args.config or not os.path.isfile(args.config):
            args.config = None
            return None
    return resolve(args)["state"]


def state_gap(chief, copy):
    """What the Chief's state holds that the copy lacks, in words the owner can act on."""
    try:
        a, b = load_json(chief), load_json(copy)
    except (OSError, ValueError):
        return []
    gap = []
    if (a.get("operations_base") or {}).get("token") and not (b.get("operations_base") or {}).get("token"):
        gap.append("the Operations Base (so Requests and Sharing Sweeps are not backed up)")
    else:
        for k in sorted((a.get("operations_tables") or {})):
            if k in OPS_EXPORT and not (b.get("operations_tables") or {}).get(k):
                gap.append("the Operations %s table (so it is not backed up)" % k)
    for k in ("registry_base", "data_hub_base"):
        if (a.get(k) or {}).get("token") != (b.get(k) or {}).get("token"):
            gap.append("the %s it names now" % k.replace("_", " "))
    return gap


def code_findings(home, state):
    """{file: finding} for every planned or found file, finding one of current, differs, missing, extra,
    changed by hand; plus the record's date (None before v5.3.0)."""
    try:
        rec = load_json(os.path.join(home, INSTALLED))
    except (OSError, ValueError):
        rec = {}
    was = rec.get("files") or {}
    out = {}
    for rel, src in plan_files(state) if state else list(CODE_PLAN):
        here = fingerprint(os.path.join(home, rel))
        want = fingerprint(src)
        if here is None:
            out[rel] = "missing"
        elif here == want:
            out[rel] = "current"
        elif rel in was and was[rel] != here:
            out[rel] = "changed by hand"
        else:
            out[rel] = "differs"
    planned = {rel for rel, _ in CODE_PLAN}
    for d in CODE_DIRS:
        for root, dirs, files in os.walk(os.path.join(home, d)):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), home)
                if rel not in planned and not f.endswith(".pyc"):
                    out[rel] = "extra"
    return out, rec.get("installed_at")


def code_report(home, state, loaded):
    """(behind: bool, lines) for code-status and the status line."""
    found, when = code_findings(home, state)
    code_bad = {f: v for f, v in found.items() if v != "current" and f != STATE_COPY}
    state_bad = found.get(STATE_COPY) not in (None, "current")
    lines = []
    if not code_bad:
        lines.append("CODE: current: the scheduled backup in %s runs the same code as this skill." % home)
    else:
        lines.append("CODE: older than the skill: %d file(s) in %s are not this skill's." % (len(code_bad), home))
        for f, v in sorted(code_bad.items()):
            lines.append("  %s: %s" % (f, v))
        if not when and any(v == "differs" for v in code_bad.values()):
            lines.append("  It was installed before installs kept a record, so a file that differs may be an older "
                         "version or your own edit; applying keeps the old folder either way.")
        if any(v == "changed by hand" for v in code_bad.values()):
            lines.append("  A file changed by hand is replaced by applying; the old one is kept in %s." % PREVIOUS)
    if state is None:
        lines.append("STATE COPY: not compared: say which registry state file is yours (--state).")
    elif state_bad:
        gap = state_gap(state, os.path.join(home, STATE_COPY))
        lines.append("STATE COPY: older than yours (%s)%s." % (
            state, ": it does not have %s" % "; ".join(gap) if gap else ""))
    else:
        lines.append("STATE COPY: the same as yours (%s)." % state)
    lines.append("Schedule: %s." % ("loaded" if loaded else "not loaded (nothing restarts it; applying only "
                                                             "replaces its files)"))
    reload = False
    if loaded:
        try:
            with open(os.path.join(home, LABEL + ".plist"), encoding="utf-8") as a, \
                    open(loaded_plist(), encoding="utf-8") as b:
                reload = a.read() != b.read()
        except OSError:
            reload = False
    if reload:
        lines.append("RELOAD PENDING: the launchd file in %s is not the one loaded, so the schedule still starts the old "
                     "way until the owner runs the three reload lines (apply-code prints them)." % home)
    behind = bool(code_bad) or bool(state_bad) or reload
    if behind:
        lines.append("Say: \"%s\" (%s). Nothing was changed." % (WORDS_EN, WORDS_ZH))
    return behind, lines


def write_install(cfg, target, home, python, lark_bin, node):
    """Write the schedule's files into target as they will sit in home (target is home, or home/code.new).
    The same plan prepare-schedule and apply-code use. Returns the plist text."""
    for sub in CODE_DIRS:
        os.makedirs(os.path.join(target, sub), exist_ok=True)
    for rel, src in plan_files(cfg["state"]):
        shutil.copy2(src, os.path.join(target, rel))
    sched = dict(cfg, state=os.path.join(home, STATE_COPY), state_from=cfg["state"], config_from=cfg.get("_config_path"),
                 lark_bin=lark_bin and os.path.abspath(lark_bin))
    sched.pop("lark_bin_from", None)
    sched.pop("_config_path", None)
    sched.pop("scheduled_run", None)
    write_json_durable(os.path.join(target, SCHED_CONFIG), sched)
    dirs = []
    for d in [lark_bin and os.path.dirname(os.path.abspath(lark_bin)), node and os.path.dirname(node),
              "/usr/local/bin", "/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]:
        if d and d not in dirs:
            dirs.append(d)
    text = plist_text(python, os.path.join(home, "backup", "backup.py"), os.path.join(home, SCHED_CONFIG), home, dirs)
    with open(os.path.join(target, LABEL + ".plist"), "w", encoding="utf-8") as fh:
        fh.write(text)
    write_json_durable(os.path.join(target, INSTALLED), {
        "installed_at": iso(now()),
        "files": {rel: fingerprint(os.path.join(target, rel)) for rel, _ in plan_files(cfg["state"])}})
    return text


def install_inputs(args, cfg, home):
    python = os.path.realpath(args.python or shutil.which("python3") or sys.executable)
    node = shutil.which("node")
    lark_bin = cfg.get("lark_bin") or shutil.which("lark-cli")
    refuse_protected([("the schedule folder", home), ("the local backup folder", cfg["local"]),
                      ("the off-machine folder", cfg["offsite"]), ("python3", python),
                      ("lark-cli", lark_bin), ("node", node and os.path.realpath(node))],
                     "prepare-schedule with --home outside Documents, Desktop and Downloads (and "
                     "backup folders outside them too, set with configure)")
    if not os.path.isfile(cfg["state"]):
        raise Stop(EXIT_USAGE, "the registry state file %s is not there." % cfg["state"],
                   "connect Lark first (Station 5).")
    why = lark_bin_problem(lark_bin and os.path.abspath(lark_bin))
    if why:
        raise lark_bin_stop(cfg, lark_bin or "lark-cli", why, run=False)
    return python, lark_bin, node and os.path.realpath(node)


def verb_prepare_schedule(args):
    cfg = resolve(args)
    home = os.path.abspath(os.path.expanduser(args.home))
    python, lark_bin, node = install_inputs(args, cfg, home)
    write_install(cfg, home, home, python, lark_bin, node)
    plist = os.path.join(home, LABEL + ".plist")
    print("PREPARED: %s holds a copy of the backup and registry scripts, the registry state file "
          "and a config; nothing is scheduled yet." % home)
    print("  launchd file: %s (hourly check, backs up when the last good backup is 20 hours "
          "old or more, and once at login)" % plist)
    print("  Try the scheduled copy by hand first: %s" % cmd(
        shlex.quote(python), shlex.quote(os.path.join(home, "backup", "backup.py")), "run",
        "--config", shlex.quote(os.path.join(home, SCHED_CONFIG)), "--scheduled"))
    print("  The Remote Port, Pipe or Watcher install step loads it; see scripts/backup/README.md.")
    return EXIT_OK


def verb_code_status(args):
    """Read only: is the scheduled copy this skill's code, and is its registry state copy the Chief's?"""
    home, loaded = find_home(args)
    if not os.path.isfile(os.path.join(home, "backup", "backup.py")):
        print("NOT INSTALLED: no scheduled backup in %s." % home)
        return EXIT_USAGE
    if os.path.realpath(os.path.abspath(__file__)).startswith(os.path.realpath(home) + os.sep):
        raise Stop(EXIT_USAGE, "this is the scheduled copy itself, which cannot tell whether it is old.",
                   "run code-status from the skill's own backup.py.")
    behind, lines = code_report(home, chief_state(args, home), loaded)
    print("\n".join(lines))
    return EXIT_MISMATCH if behind else EXIT_OK


def swap_in(home, staged, keep):
    """Move the schedule's files of home into keep, then the staged ones into home. backup.log, last runs and
    anything else in home stay where they are. Two renames per item; nothing is copied over a running file."""
    items = list(CODE_DIRS) + [STATE_COPY, SCHED_CONFIG, LABEL + ".plist", INSTALLED]
    os.makedirs(keep)
    for name in items:
        if os.path.lexists(os.path.join(home, name)):
            os.rename(os.path.join(home, name), os.path.join(keep, name))
    for name in items:
        if os.path.lexists(os.path.join(staged, name)):
            os.rename(os.path.join(staged, name), os.path.join(home, name))
    shutil.rmtree(staged, ignore_errors=True)


def repair_interrupted(home):
    """A session that died in the middle of a swap: finish it from code.new, else put back what code.previous kept."""
    if os.path.isfile(os.path.join(home, "backup", "backup.py")):
        return
    items = list(CODE_DIRS) + [STATE_COPY, SCHED_CONFIG, LABEL + ".plist", INSTALLED]
    for src, words in ((os.path.join(home, NEW), "finished a swap that was interrupted"),
                       (os.path.join(home, PREVIOUS), "put back the copy kept from before an interrupted swap")):
        if os.path.isfile(os.path.join(src, "backup", "backup.py")):
            for name in items:
                if os.path.lexists(os.path.join(src, name)) and not os.path.lexists(os.path.join(home, name)):
                    os.rename(os.path.join(src, name), os.path.join(home, name))
            print("REPAIRED: %s (%s)." % (words, home))
            return


def drop_folder(path):
    """Remove one of this script's own folders (code.new, code.previous); never through a link."""
    if os.path.islink(path):
        raise Stop(EXIT_USAGE, "%s is a link, not this script's own folder." % path, "look at it before applying.")
    if os.path.isdir(path):
        shutil.rmtree(path)


def prove(home, plist_text_now):
    """Run the scheduled copy once by hand, as launchd runs it. -> (good, first line)."""
    import plistlib
    pargs = plistlib.loads(plist_text_now.encode("utf-8"))["ProgramArguments"]
    if "--if-due" in pargs:  # a run by hand backs up now, as prepare-schedule's own try line does
        i = pargs.index("--if-due")
        pargs = pargs[:i] + pargs[i + 2:]
    env = dict(os.environ)
    env.update(plistlib.loads(plist_text_now.encode("utf-8")).get("EnvironmentVariables") or {})  # the schedule's PATH
    try:
        proc = subprocess.run(pargs, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                              universal_newlines=True, cwd=home, timeout=3600, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, "the scheduled copy did not run: %s" % exc
    first = (proc.stdout.strip().splitlines() or ["(no output)"])[0]
    good = proc.returncode == 0 and (first.startswith("BACKED UP:") or first.startswith("NOTHING TO BACK UP"))
    return good, first


def reload_lines(home):
    u = "$(id -u)"
    return ["launchctl bootout gui/%s/%s" % (u, LABEL),
            "cp %s ~/Library/LaunchAgents/" % shlex.quote(os.path.join(home, LABEL + ".plist")),
            "launchctl bootstrap gui/%s ~/Library/LaunchAgents/%s.plist" % (u, LABEL)]


def verb_apply_code(args):
    """Swap the scheduled copy for this skill's, keep the old one in code.previous, prove it with one run.
    --rollback swaps code.previous back and proves again. Never loads anything into launchd: the backup is an
    interval job, so the next hourly run picks up the new files on its own."""
    home, loaded = find_home(args)
    repair_interrupted(home)
    if not os.path.isfile(os.path.join(home, "backup", "backup.py")):
        raise Stop(EXIT_USAGE, "there is no scheduled backup in %s to apply to." % home,
                   "set the schedule up first (scripts/backup/README.md, the schedule).")
    if os.path.realpath(os.path.abspath(__file__)).startswith(os.path.realpath(home) + os.sep):
        raise Stop(EXIT_USAGE, "this is the scheduled copy itself.", "run apply-code from the skill's own backup.py.")
    if not chief_state(args, home):
        raise Stop(EXIT_USAGE, "this backup was installed before installs kept a record of the Chief's backup "
                   "config.", "run apply-code again with --state <your registry state file>.")
    cfg = resolve(args)
    previous = os.path.join(home, PREVIOUS)
    if args.rollback and not os.path.isdir(previous):
        raise Stop(EXIT_USAGE, "there is no earlier copy in %s to go back to." % previous,
                   "nothing to roll back; run code-status to see where the schedule stands.")
    if not args.rollback:
        behind, lines = code_report(home, cfg["state"], loaded)
        if not behind:
            print("CURRENT: the scheduled backup already runs this skill's code and your registry state; "
                  "nothing was changed.")
            return EXIT_OK
    if not args.python:  # keep the python the schedule runs, so an apply never moves the plist by itself
        try:
            import plistlib
            with open(os.path.join(home, LABEL + ".plist"), "rb") as fh:
                args.python = (plistlib.load(fh).get("ProgramArguments") or [None])[0]
        except Exception:
            args.python = None
    if not args.rollback:  # going back needs no lark-cli or python check: it only puts the kept copy back
        python, lark_bin, node = install_inputs(args, cfg, home)
    lock = take_lock(cfg["local"]) if os.path.isdir(cfg["local"]) else None
    if lock is None:
        raise Stop(EXIT_USAGE, "a backup run is busy right now (or the local folder %s is not there); nothing "
                   "was changed." % cfg["local"], "wait for it to finish, then say the words again.")
    try:
        staged = os.path.join(home, NEW)
        drop_folder(staged)
        if args.rollback:
            os.rename(previous, staged)
            keep = os.path.join(home, PREVIOUS + ".swap")
            drop_folder(keep)
            swap_in(home, staged, keep)
            os.rename(keep, previous)
            with open(os.path.join(home, LABEL + ".plist"), encoding="utf-8") as fh:
                text = fh.read()
        else:
            os.makedirs(staged)
            text = write_install(cfg, staged, home, python, lark_bin, node)
            drop_folder(previous)
            swap_in(home, staged, previous)
    finally:
        lock.close()
    print("%s: the scheduled backup in %s now runs %s; the copy it ran before is kept in %s." % (
        "ROLLED BACK" if args.rollback else "APPLIED", home,
        "the copy it ran before this apply" if args.rollback else "this skill's code and your registry state",
        previous))
    loaded_text = None
    try:
        with open(loaded_plist(), encoding="utf-8") as fh:
            loaded_text = fh.read()
    except OSError:
        pass
    plist_moved = loaded_text is not None and loaded_text != text
    good, first = prove(home, text)
    print("  Proof, one run of the scheduled copy as the schedule runs it: %s" % first)
    behind, lines = code_report(home, cfg["state"], loaded)
    print("  " + lines[0])
    print("  " + next(x for x in lines if x.startswith("STATE COPY")))
    if args.rollback:
        print("  It runs the earlier copy now, so code-status reads older again until the new version is applied.")
    if plist_moved:
        print("  RELOAD NEEDED: the launchd file changed, and the loaded schedule keeps the old one until you run "
              "these three lines yourself, in Terminal:")
        for line in reload_lines(home):
            print("    " + line)
    if not good:
        print("FAILED: the proof run did not back up (%s)." % first)
        print("Next: read its reason first (an expired login is fixed by logging in, not by going back); to go "
              "back to the previous copy, run %s." % cmd(me(), "apply-code", "--rollback", "--home", shlex.quote(home),
                                                          "--state", shlex.quote(cfg["state"])))
        return EXIT_MISMATCH
    print("Next: write one dated line in the vault's machine-installs note: \"%s: backup %s in %s, proof %s; "
          "previous copy in %s.\"" % (datetime.date.today().isoformat(),
                                       "rolled back" if args.rollback else "took the new version", home,
                                       first.split(":")[0], PREVIOUS))
    return EXIT_OK


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="verb")
    sub.required = True
    p = sub.add_parser("configure")
    p.add_argument("--state", required=True)
    p.add_argument("--config", help="default: beside the state file, <name>.backup.json")
    p.add_argument("--local", required=True)
    p.add_argument("--offsite", required=True)
    p.add_argument("--profile")
    p.add_argument("--lark-bin")
    p.add_argument("--app-id", help="the company computer: run as this app (cli_...), not a person's login")
    p.add_argument("--keychain-service", help="with --app-id: the key item's service (default breakthrough-company-os)")
    p.add_argument("--keychain-account", help="with --app-id: the key item's account")
    p.add_argument("--security-bin", help="with --app-id: the program that reads the key (default /usr/bin/security)")
    p.add_argument("--token-url", help=argparse.SUPPRESS)
    p.add_argument("--run-as", help="with --app-id: the user the backup runs as, for Next lines (default: the user "
                                    "each run runs as)")
    p.add_argument("--log-dir", action="append", help="a folder whose .log files each good run copies into "
                   "logs/<computer>/ in both places (repeat for several; default: the config's log_dirs, kept)")
    def naming(p, overrides=False):
        p.add_argument("--state", help="the registry state file; the backup config is found beside it")
        p.add_argument("--config", help="the backup config itself (the scheduled copy uses this)")
        if overrides:
            p.add_argument("--profile", help="lark-cli profile for this run")
            p.add_argument("--lark-bin", help="lark-cli's full path for this run")
    p = sub.add_parser("run")
    naming(p, overrides=True)
    p.add_argument("--if-due", type=float, metavar="HOURS")
    p.add_argument("--scheduled", action="store_true")
    p = sub.add_parser("verify")
    naming(p)
    p.add_argument("--stamp")
    naming(sub.add_parser("status"))
    p = sub.add_parser("prepare-schedule")
    naming(p)
    p.add_argument("--home", required=True)
    p.add_argument("--python")
    p = sub.add_parser("code-status")
    naming(p)
    p.add_argument("--home", help="the schedule folder (default: the one the loaded plist names, else %s)" % DEFAULT_HOME)
    p = sub.add_parser("apply-code")
    naming(p)
    p.add_argument("--home", help="the schedule folder (default: as code-status)")
    p.add_argument("--python")
    p.add_argument("--rollback", action="store_true", help="put the copy kept in code.previous back")
    p = sub.add_parser("_copy-offsite")
    p.add_argument("--src", required=True)
    p.add_argument("--root", required=True)
    p.add_argument("--stamp", required=True)
    p = sub.add_parser("_copy-logs")
    p.add_argument("--root", required=True)
    p.add_argument("--computer", required=True)
    p.add_argument("--files", required=True)
    p = sub.add_parser("_read-back")
    p.add_argument("--folder", required=True)
    p.add_argument("--manifest", required=True)
    args = ap.parse_args(argv)
    verbs = {"configure": verb_configure, "run": verb_run, "verify": verb_verify,
             "status": verb_status, "prepare-schedule": verb_prepare_schedule,
             "code-status": verb_code_status, "apply-code": verb_apply_code,
             "_copy-offsite": verb_copy_offsite, "_read-back": verb_read_back, "_copy-logs": verb_copy_logs}
    try:
        return verbs[args.verb](args)
    except Stop as stop:
        print("FAILED: %s" % stop.words)
        print("Next: %s" % stop.nxt)
        return stop.code
    except KeyboardInterrupt:
        print("FAILED: the backup was stopped before it finished; nothing half-written is kept "
              "as a backup.")
        print("Next: %s." % rerun_words("run it again"))
        return EXIT_MISMATCH
    except Exception as exc:  # unattended: never a bare traceback
        print("FAILED: the backup stopped on something it did not expect: %s: %s"
              % (type(exc).__name__, exc))
        print("Next: %s; if it stops the same way, send this line to whoever looks "
              "after this computer." % rerun_words("run it again"))
        return EXIT_MISMATCH


if __name__ == "__main__":
    sys.exit(main())
