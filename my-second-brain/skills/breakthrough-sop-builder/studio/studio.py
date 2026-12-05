#!/usr/bin/env python3
"""SOP Studio bridge: the session's verbs, and the file layer the server and the Stop hook share.

Every verb works on files in the working folder, never on a socket, so all of
them run inside Codex's sandbox. The server (server.py) and the Stop hook
(hooks/stop_listen.py) import this file by path for the same file layer.

Folder state lives in <working folder>/.studio/.
The board lives beside it as <working folder>/board.json.

Verbs:
  start --dir D [--mode vault|no-vault] [--print-only] [--port N]
  status --dir D
  stop --dir D
  inbox --dir D [<id>]
  wait --dir D [--seconds 300]
  apply --dir D --rev N '<json list of ops>'
  reply --dir D <id> "<text>"
  lock --dir D before|after
  unlock --dir D before|after
  tables --dir D
"""
import argparse
import contextlib
import copy
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent          # <skill>/studio
SKILL = HERE.parent                              # <skill>
SOPBOARD = SKILL / "scripts" / "sopboard.py"
SERVER = HERE / "server.py"

STANDIN_ENV = "SOP_STUDIO_STANDIN"
HEARTBEAT_FRESH = 6          # seconds: listening while the heartbeat is younger


def knob(name, default):
    """A whole number of seconds from the environment, else the default."""
    try:
        v = int(os.environ.get(name, ""))
        return v if v > 0 else default
    except ValueError:
        return default


LEASE = knob("SOP_STUDIO_LEASE_SECONDS", 300)                 # no activity before a claim returns to queued
LISTEN = knob("SOP_STUDIO_LISTEN_SECONDS", 900)               # the Stop hook's self-exit
STANDIN_AFTER = knob("SOP_STUDIO_STANDIN_AFTER_SECONDS", 30)  # stale heartbeat before the stand-in may start
BUSY_MAX = 30 * 60           # seconds a busy file counts as the session working
ACTIVITY_FRESH = 2 * 60      # seconds a session verb counts as the session working
KEY_MIN = 16                 # a key shorter than this is refused
TEXT_FIELDS = ("text", "done", "read_first", "name", "via", "title")
ID_RE = re.compile(r"^m[0-9]{13}[0-9a-f]{4}$")
BOARDS = ("before", "after")


# Section: paths and small helpers

class Folder:
    """All paths of one working folder."""

    def __init__(self, d):
        self.d = Path(d).expanduser().resolve()
        self.s = self.d / ".studio"
        self.studio_json = self.s / "studio.json"
        self.key = self.s / "key"
        self.queue = self.s / "queue"
        self.heartbeat = self.s / "heartbeat"
        self.busy = self.s / "busy"
        self.activity = self.s / "activity"
        self.listen = self.s / "listen.json"
        self.chat = self.s / "chat.jsonl"
        self.standin = self.s / "standin"
        self.log = self.s / "log"
        self.lockfile = self.s / "lock"
        self.revs = self.s / "revs.jsonl"
        self.board_last = self.s / "board.last.json"
        self.pending = self.s / "pending-remove.json"
        self.restored = self.s / "restored"
        self.board = self.d / "board.json"
        self.draft = self.d / "draft.md"
        self.door = self.d / "_Draft-State.md"

    def ensure(self):
        self.s.mkdir(parents=True, exist_ok=True)
        self.queue.mkdir(exist_ok=True)


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())


def write_atomic(path, data):
    path = Path(path)
    tmp = path.with_name("." + path.name + ".tmp-" + secrets.token_hex(3))
    if isinstance(data, str):
        data = data.encode("utf-8")
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def sha(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


@contextlib.contextmanager
def locked(folder):
    """The one lock every writer of board.json and the queue takes (server, verbs, hook)."""
    folder.ensure()
    with open(folder.lockfile, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def pid_alive(pid):
    try:
        pid = int(pid)
        if pid <= 0:
            return False
        os.kill(pid, 0)
        return True
    except (ValueError, TypeError, ProcessLookupError):
        return False
    except PermissionError:
        return True


def is_our_server(pid, folder):
    """True when pid runs this skill's server.py for this folder. A stale pid reused by another program is not.

    Paths are compared resolved: the server writes its own resolved server.py and folder into studio.json,
    so a server started with a relative or differently spelled --dir is still recognised.
    """
    try:
        p = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], capture_output=True, text=True, timeout=5)
    except Exception:
        return pid_alive(pid)       # no ps available (a sandbox): fall back to the pid alone
    cmd = p.stdout.strip()
    if "server.py" not in cmd or "--dir" not in cmd:
        return False
    info = read_json(folder.studio_json) or {}
    try:
        same_dir = Path(info.get("dir", "")).resolve() == folder.d
        same_server = Path(info.get("server", "")).resolve() == SERVER
    except Exception:
        return False
    return same_dir and same_server


def server_info(folder):
    """studio.json when its server is alive and really is the Studio for this folder, else None."""
    info = read_json(folder.studio_json)
    if isinstance(info, dict) and pid_alive(info.get("pid")) and is_our_server(info.get("pid"), folder):
        return info
    return None


def find_folder(cwd):
    """The live Studio in cwd, cwd/*-sop-draft/ or cwd/*/*-sop-draft/; the most recently started wins."""
    base = Path(cwd)
    hits = [base / ".studio" / "studio.json"]
    hits += sorted(base.glob("*-sop-draft/.studio/studio.json"))
    hits += sorted(base.glob("*/*-sop-draft/.studio/studio.json"))
    live = []
    for p in hits:
        folder = Folder(p.parent.parent)
        info = server_info(folder)
        if info:
            live.append((str(info.get("started", "")), folder, info))
    if not live:
        return None, None
    live.sort(key=lambda x: x[0])
    return live[-1][1], live[-1][2]


def read_stage(folder):
    """The stage from _Draft-State.md frontmatter, else from board meta, else None."""
    try:
        text = folder.door.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---", text, re.S)
        if m:
            s = re.search(r"^stage:\s*([0-9]+)", m.group(1), re.M)
            if s:
                return int(s.group(1))
    except Exception:
        pass
    b = read_json(folder.board)
    try:
        return int(b["meta"]["stage"])
    except Exception:
        return None


def append_chat(folder, by, mid, text):
    line = json.dumps({"at": now_iso(), "by": by, "id": mid, "text": text}, ensure_ascii=False)
    with open(folder.chat, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def touch_heartbeat(folder):
    folder.ensure()
    with open(folder.heartbeat, "a"):
        pass
    os.utime(folder.heartbeat, None)


def age(path):
    try:
        return time.time() - Path(path).stat().st_mtime
    except FileNotFoundError:
        return float("inf")


def heartbeat_age(folder):
    return age(folder.heartbeat)


def touch(path, text=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if text is None:
        with open(path, "a"):
            pass
        os.utime(path, None)
    else:
        write_atomic(path, text)


def mark_busy(folder):
    touch(folder.busy, now_iso() + "\n")


def clear_busy(folder):
    with contextlib.suppress(FileNotFoundError):
        folder.busy.unlink()


def session_active_since(folder, t):
    """True when the session showed a sign of work at or after time t (a verb, or a turn starting)."""
    for p in (folder.activity, folder.busy):
        try:
            if p.stat().st_mtime >= t:
                return True
        except FileNotFoundError:
            pass
    return False


# Section: the queue
# queue/<id>.json          queued
# queue/<id>.claimed.json  claimed (the claim is the atomic rename); its mtime is the lease clock
# queue/<id>.answered.json answered

def new_id():
    return "m%013d%s" % (int(time.time() * 1000), secrets.token_hex(2))


def _qpath(folder, mid, state):
    return folder.queue / ("%s.json" % mid if state == "queued" else "%s.%s.json" % (mid, state))


def add_row(folder, text):
    folder.ensure()
    mid = new_id()
    row = {"id": mid, "text": text, "at": now_iso(), "state": "queued", "claimed_by": "",
           "claimed_at": "", "reply": "", "answered_at": ""}
    with locked(folder):
        write_atomic(_qpath(folder, mid, "queued"), json.dumps(row, ensure_ascii=False))
        append_chat(folder, "owner", mid, text)
    return row


def rows(folder):
    """Every row, oldest first, one per id (answered wins over claimed wins over queued)."""
    found = {}
    rank = {"queued": 0, "claimed": 1, "answered": 2}
    if not folder.queue.is_dir():
        return []
    for p in folder.queue.glob("m*.json"):
        parts = p.name.split(".")
        mid = parts[0]
        if not ID_RE.match(mid):
            continue
        state = parts[1] if len(parts) == 3 else "queued"
        if state not in rank:
            continue
        if mid in found and rank[found[mid][0]] >= rank[state]:
            continue
        found[mid] = (state, p)
    out = []
    for mid in sorted(found):
        state, p = found[mid]
        row = read_json(p)
        if not isinstance(row, dict):
            continue
        row["state"] = state
        row["_path"] = p
        out.append(row)
    return out


def get_row(folder, mid):
    for r in rows(folder):
        if r["id"] == mid:
            return r
    return None


def claim(folder, by, mid=None):
    """Claim one queued row (the oldest, or mid) by atomic rename. Returns the row or None."""
    with locked(folder):
        cands = [r for r in rows(folder) if r["state"] == "queued" and (mid is None or r["id"] == mid)]
        for r in cands:
            src = _qpath(folder, r["id"], "queued")
            dst = _qpath(folder, r["id"], "claimed")
            try:
                os.rename(src, dst)
            except FileNotFoundError:
                continue
            r.pop("_path", None)
            r.update(state="claimed", claimed_by=by, claimed_at=now_iso())
            write_atomic(dst, json.dumps(r, ensure_ascii=False))
            return r
    return None


def renew(folder, by):
    """Activity from the claimer renews its claims."""
    for r in rows(folder):
        if r["state"] == "claimed" and r.get("claimed_by") == by:
            with contextlib.suppress(FileNotFoundError):
                os.utime(r["_path"], None)


def sweep_leases(folder, lease=LEASE):
    """A claim with no activity for `lease` seconds returns to queued."""
    back = []
    with locked(folder):
        for r in rows(folder):
            if r["state"] != "claimed":
                continue
            try:
                age = time.time() - r["_path"].stat().st_mtime
            except FileNotFoundError:
                continue
            if age < lease:
                continue
            src = r.pop("_path")
            r.update(state="queued", claimed_by="", claimed_at="")
            dst = _qpath(folder, r["id"], "queued")
            write_atomic(src, json.dumps(r, ensure_ascii=False))
            with contextlib.suppress(FileNotFoundError):
                os.rename(src, dst)
                back.append(r["id"])
    return back


def live_claims(folder, lease=LEASE):
    out = []
    for r in rows(folder):
        if r["state"] == "claimed":
            try:
                if time.time() - r["_path"].stat().st_mtime < lease:
                    out.append(r)
            except FileNotFoundError:
                pass
    return out


def answer(folder, mid, text, by):
    """Mark a row answered (claiming it first when still queued) and append the chat."""
    with locked(folder):
        r = next((x for x in rows(folder) if x["id"] == mid), None)
        if r is None:
            return None, "no message %s" % mid
        if r["state"] == "answered":
            if by == "session" and r.get("claimed_by") == "standin":
                append_chat(folder, by, mid, text)
                return r, None
            return None, "message %s is already answered" % mid
        src = r.pop("_path")
        if r["state"] == "queued":
            r["claimed_at"] = now_iso()
        r.update(state="answered", reply=text, answered_at=now_iso(), claimed_by=by)
        r.pop("standin_error", None)
        write_atomic(_qpath(folder, mid, "answered"), json.dumps(r, ensure_ascii=False))
        with contextlib.suppress(FileNotFoundError):
            os.unlink(src)
        append_chat(folder, by, mid, text)
    return r, None


def public_row(r):
    by = r.get("claimed_by") or ""
    return {"id": r["id"], "text": r.get("text", ""), "state": r["state"], "reply": r.get("reply", ""),
            "by": by if by in ("session", "standin") else "", "at": r.get("at", ""),
            "standin_error": r.get("standin_error") or None}


def listening(folder):
    """yes: the heartbeat is fresh or a claim is inside its lease. busy: the session is working on a turn
    (busy file under 30 minutes old, or a session verb under 2 minutes ago). no: neither."""
    if heartbeat_age(folder) < HEARTBEAT_FRESH or live_claims(folder):
        return "yes"
    if age(folder.busy) < BUSY_MAX or age(folder.activity) < ACTIVITY_FRESH:
        return "busy"
    return "no"


# Section: the board and sopboard

_SB = {"mod": None, "mtime": None}


def sopboard():
    """sopboard imported by path from ../scripts/, or None while it does not exist."""
    try:
        mt = SOPBOARD.stat().st_mtime
    except FileNotFoundError:
        return None
    if _SB["mod"] is None or _SB["mtime"] != mt:
        spec = importlib.util.spec_from_file_location("sopboard", SOPBOARD)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _SB.update(mod=mod, mtime=mt)
    return _SB["mod"]


def findings(board):
    sb = sopboard()
    if sb is None or not isinstance(board, dict):
        return []
    try:
        return sb.lint(board, (board.get("meta") or {}).get("mode"))
    except Exception as e:  # a linter crash must never take the page down
        return [{"rule": "LINT-ERROR", "severity": "note", "board": "both", "target": "",
                 "en": "The checker failed: %s" % e, "zh": "检查程序出错: %s" % e}]


def printed(board):
    """sopboard.printed(board), or {} while sopboard or its printed() does not exist yet."""
    sb = sopboard()
    if sb is None or not hasattr(sb, "printed") or not isinstance(board, dict):
        return {}
    try:
        out = sb.printed(board)
        return out if isinstance(out, dict) else {}
    except Exception:
        return {}


def record_edit(board):
    """sopboard.record_edit(board): the homes and routes the page may offer; empty while sopboard lacks it."""
    sb = sopboard()
    if sb is None or not hasattr(sb, "record_edit") or not isinstance(board, dict):
        return {"homes": [], "routes": {}}
    try:
        return sb.record_edit(board)
    except Exception:
        return {"homes": [], "routes": {}}


def read_board(folder):
    b = read_json(folder.board)
    return b if isinstance(b, dict) else None


def write_board(folder, board, actor, changed):
    """Caller holds the lock. Writes board.json and the server's own copy, and logs the rev."""
    data = json.dumps(board, ensure_ascii=False, indent=1) + "\n"
    write_atomic(folder.board, data)
    write_atomic(folder.board_last, data)
    entry = {"rev": board.get("rev"), "actor": actor, "changed": list(changed), "at": now_iso(),
             "hash": hashlib.sha256(data.encode("utf-8")).hexdigest()}
    with open(folder.revs, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def find_item(board, item_id):
    """(board name, kind, item) for a lane, stage, step or link id; records are board-wide."""
    for name in BOARDS:
        b = board.get("boards", {}).get(name) or {}
        for kind in ("lanes", "stages", "steps", "links"):
            for it in b.get(kind) or []:
                if it.get("id") == item_id:
                    return name, kind, it
    for it in board.get("records") or []:
        if it.get("id") == item_id:
            return None, "records", it
    return None, None, None


def op_board(board, op):
    if op.get("board") in BOARDS:
        return op["board"]
    for key in ("id", "from", "lane"):
        if isinstance(op.get(key), str):
            name, _, _ = find_item(board, op[key])
            if name:
                return name
    return None


STATUS = {"conflict": 409, "locked": 423, "standin-refused": 403, "needs-press": 202}


def _refusal(sb, e):
    """sopboard.OpRefused(kind, payload) as (kind, payload), or None for any other exception."""
    cls = getattr(sb, "OpRefused", None)
    if cls is None or not isinstance(e, cls):
        return None
    kind = getattr(e, "kind", e.args[0] if e.args else "")
    payload = getattr(e, "payload", e.args[1] if len(e.args) > 1 else {})
    return kind, payload if isinstance(payload, dict) else {"detail": payload}


def pending_press(folder):
    p = read_json(folder.pending)
    return p if isinstance(p, list) else []


def apply_call(folder, rev, ops, actor, pressed=False):
    """Ops under the one lock: merge, locks and refusals are apply_ops's. Returns (status, payload)."""
    if not isinstance(ops, list) or not all(isinstance(o, dict) and isinstance(o.get("op"), str) for o in ops):
        return 400, {"error": "ops must be a list of objects with an op"}
    if not isinstance(rev, int):
        return 400, {"error": "rev must be an integer"}
    sb = sopboard()
    if sb is None:
        return 503, {"error": "scripts/sopboard.py is not installed yet"}
    with locked(folder):
        board = read_board(folder)
        if board is None:
            return 404, {"error": "no board.json in this folder yet"}
        try:
            new, changed = sb.apply_ops(copy.deepcopy(board), ops, actor, rev=rev, pressed=pressed)
        except Exception as e:
            ref = _refusal(sb, e)
            if ref is None:
                return 400, {"error": str(e)}
            kind, payload = ref
            if kind == "needs-press":
                ids = list(payload.get("ids") or [])
                entry = {"id": "p%s" % secrets.token_hex(4), "op": "remove", "ids": ids,
                         "kind": "record" if ids and all(str(i).startswith("R") for i in ids) else "steps",
                         "at": now_iso()}
                write_atomic(folder.pending, json.dumps(pending_press(folder) + [entry], ensure_ascii=False))
                return 202, {"pending_press": entry}
            return STATUS.get(kind, 400), payload
        changed = list(dict.fromkeys(changed or []))
        if changed:
            write_board(folder, new, actor, changed)
        else:
            new = board
        return 200, {"rev": int(new.get("rev", 0)), "findings": findings(new), "changed": changed}


def new_board(folder, mode):
    """The first board.json: the schema's shape with empty boards."""
    empty = {"lanes": [], "stages": [], "steps": [], "links": [],
             "layout": {"order": {"lanes": [], "stages": []}, "slot": {}}}
    process = folder.d.name
    if process.endswith("-sop-draft"):
        process = process[: -len("-sop-draft")]
    return {"schema": 1, "rev": 0,
            "meta": {"process": process, "title": "", "trigger": "", "finished_when": "", "mode": mode,
                     "owner_lane": "L1", "stage": 3, "locked": {"before": False, "after": False}},
            "boards": {"before": copy.deepcopy(empty), "after": copy.deepcopy(empty)},
            "records": [], "gaps": [], "special_cases": [], "only_owner": [], "unresolved": [],
            "hi": {"L": 0, "S": 0, "T": 0, "K": 0, "R": 0, "G": 0}}


# Section: CLI

def _standin_refuses(verb):
    if os.environ.get(STANDIN_ENV) == "1":
        print("refused: the stand-in may not run studio.py %s" % verb)
        sys.exit(3)


def cmd_start(a, folder):
    if not folder.board.exists():
        if not a.mode:
            print("no board.json yet: start once with --mode vault or --mode no-vault")
            return 2
        write_atomic(folder.board, json.dumps(new_board(folder, a.mode), ensure_ascii=False, indent=1) + "\n")
        print("board.json created (%s)" % a.mode)
    if a.print_only:
        print("Paste this into your own Terminal window and leave that window open while you work:")
        print('python3 "%s" --dir "%s" --harness codex' % (SERVER, folder.d))
        return 0
    info = server_info(folder)
    if not info:
        folder.ensure()
        logf = open(folder.log, "a")
        proc = subprocess.Popen([sys.executable, str(SERVER), "--dir", str(folder.d), "--harness", "claude",
                                 "--port", str(a.port)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=logf,
                                start_new_session=True, cwd=str(folder.d))
        deadline = time.time() + 15
        while time.time() < deadline:
            info = read_json(folder.studio_json)
            if isinstance(info, dict) and info.get("pid") == proc.pid:
                break
            if proc.poll() is not None:
                print("The Studio did not start; see .studio/log")
                return 1
            time.sleep(0.2)
        else:
            print("The Studio did not start in time; see .studio/log")
            return 1
    key = folder.key.read_text().strip()
    print("http://127.0.0.1:%s/?key=%s" % (info["port"], key))
    return 0


def cmd_status(a, folder):
    info = server_info(folder)
    unanswered = [r for r in rows(folder) if r["state"] != "answered"]
    print("server: %s" % ("running on port %s (pid %s, %s)" % (info["port"], info["pid"], info.get("harness", ""))
                          if info else "not running"))
    print("stage: %s" % read_stage(folder))
    print("listening: %s" % listening(folder))
    print("unanswered: %d" % len(unanswered))
    return 0


def cmd_stop(a, folder):
    _standin_refuses("stop")
    info = server_info(folder)
    if not info:
        print("the Studio is not running")
        return 0
    try:
        cmdline = subprocess.run(["ps", "-p", str(info["pid"]), "-o", "command="],
                                 capture_output=True, text=True).stdout
    except Exception:
        cmdline = ""
    if "server.py" not in cmdline:
        print("pid %s is not the Studio server; not stopped" % info["pid"])
        return 1
    os.kill(int(info["pid"]), signal.SIGTERM)
    for _ in range(50):
        if not pid_alive(info["pid"]):
            break
        time.sleep(0.1)
    print("the Studio is stopped")
    return 0


def cmd_inbox(a, folder):
    renew(folder, "session")
    if a.id:
        r = get_row(folder, a.id)
        if not r:
            print("no message %s" % a.id)
            return 1
        print(json.dumps(public_row(r), ensure_ascii=False, indent=1))
    else:
        open_rows = [r for r in rows(folder) if r["state"] != "answered"]
        for r in open_rows:
            text = r.get("text", "")
            short = text if len(text) <= 200 else text[:200] + " ..."
            print("%s  %s  %s  %s" % (r["id"], r["state"], r.get("at", ""), short.replace("\n", " ")))
        if not open_rows:
            print("no unanswered messages")
    print("answer each with studio.py reply <id>")
    return 0


def cmd_wait(a, folder):
    deadline = time.time() + max(1, a.seconds)
    while True:
        touch_heartbeat(folder)
        sweep_leases(folder)
        r = claim(folder, "session")
        if r:
            print("SOP Studio page message %s, sent at %s:" % (r["id"], r.get("at", "")))
            print(r.get("text", ""))
            print("answer it with studio.py reply %s" % r["id"])
            return 0
        if time.time() >= deadline:
            print("nothing yet")
            return 0
        time.sleep(2)


def cmd_apply(a, folder):
    _standin_refuses("apply")
    renew(folder, "session")
    try:
        ops = json.loads(a.ops)
    except Exception as e:
        print("ops are not JSON: %s" % e)
        return 2
    status, out = apply_call(folder, a.rev, ops, "session")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if status == 202:
        print("the removal of %s waits for the owner's press on the page" % ", ".join(out["pending_press"]["ids"]))
        return 0
    if status != 200:
        print("refused (%d)" % status)
        return 1
    print("rev %s, %d findings" % (out["rev"], len(out["findings"])))
    return 0


def cmd_reply(a, folder):
    by = "standin" if os.environ.get(STANDIN_ENV) == "1" else "session"
    r, err = answer(folder, a.id, a.text, by)
    if err:
        print(err)
        return 1
    renew(folder, by)
    if heartbeat_age(folder) < HEARTBEAT_FRESH:
        print("the Studio keeps listening after this turn")
    else:
        print("saved; the session picks up page messages when the owner types")
    return 0


def cmd_lock(a, folder, value):
    _standin_refuses("lock" if value else "unlock")
    renew(folder, "session")
    board = read_board(folder)
    if board is None:
        print("no board.json in this folder yet")
        return 1
    status, out = apply_call(folder, int(board.get("rev", 0)),
                             [{"op": "lock", "board": a.which, "value": value}], "session")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if status != 200:
        print("refused (%d)" % status)
        return 1
    print("%s board %s, rev %s" % (a.which, "locked" if value else "unlocked", out["rev"]))
    return 0


def cmd_tables(a, folder):
    _standin_refuses("tables")
    if not SOPBOARD.exists():
        print("scripts/sopboard.py is not installed yet")
        return 1
    with locked(folder):
        p = subprocess.run([sys.executable, str(SOPBOARD), "tables", str(folder.board), str(folder.draft)],
                           capture_output=True, text=True)
    sys.stdout.write(p.stdout)
    sys.stderr.write(p.stderr)
    return p.returncode


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio.py", description="SOP Studio verbs")
    sub = ap.add_subparsers(dest="verb", required=True)

    def verb(name):
        p = sub.add_parser(name)
        p.add_argument("--dir", required=True)
        return p

    p = verb("start"); p.add_argument("--print-only", action="store_true"); p.add_argument("--port", type=int, default=8840)
    p.add_argument("--mode", choices=("vault", "no-vault"))
    verb("status"); verb("stop")
    p = verb("inbox"); p.add_argument("id", nargs="?")
    p = verb("wait"); p.add_argument("--seconds", type=int, default=300)
    p = verb("apply"); p.add_argument("--rev", type=int, required=True); p.add_argument("ops")
    p = verb("reply"); p.add_argument("id"); p.add_argument("text")
    p = verb("lock"); p.add_argument("which", choices=BOARDS)
    p = verb("unlock"); p.add_argument("which", choices=BOARDS)
    verb("tables")
    a = ap.parse_args(argv)
    folder = Folder(a.dir)
    if not folder.d.is_dir():
        print("no such folder: %s" % folder.d)
        return 2
    if os.environ.get(STANDIN_ENV) != "1":
        touch(folder.activity)      # every verb the session runs shows it is working
    if a.verb == "lock":
        return cmd_lock(a, folder, True)
    if a.verb == "unlock":
        return cmd_lock(a, folder, False)
    return {"start": cmd_start, "status": cmd_status, "stop": cmd_stop, "inbox": cmd_inbox, "wait": cmd_wait,
            "apply": cmd_apply, "reply": cmd_reply, "tables": cmd_tables}[a.verb](a, folder)


if __name__ == "__main__":
    sys.exit(main())
