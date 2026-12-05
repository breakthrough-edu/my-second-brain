#!/usr/bin/env python3
"""SOP Studio server: serves the Studio page for one working folder on 127.0.0.1.

Run:  python3 server.py --dir <working folder> [--harness claude|codex] [--port 8840]

It binds the first free port from --port up and never touches a port something
already listens on. Every request carries the folder's key; the key never
reaches the log. The page's messages go into a file
queue that the session reads through the Stop hook or studio.py;
when the owner switches the stand-in on and nothing listens, the server runs
one headless turn to answer.
"""
import argparse
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import studio as st  # noqa: E402  (the shared file layer, same folder)

MAX_BODY = 512 * 1024
PORT_TRIES = 60
STANDIN_TIMEOUT = 600       # seconds one stand-in turn may take
TEXT_CAP = 4000             # characters of the owner's message quoted into the stand-in prompt


class StudioHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False   # never share a port with an existing listener
    daemon_threads = True


class Studio:
    def __init__(self, folder, harness):
        self.folder = folder
        self.harness = harness
        self.key = self._load_key()
        self.lock = threading.Lock()
        self.standin_running = False
        self.listen_state = None
        self.listen_since = st.now_iso()
        self.started = st.now_iso()
        self.port = None

    # Section: key and log
    def _load_key(self):
        f = self.folder
        f.ensure()
        try:
            k = f.key.read_text().strip()
            if len(k) >= st.KEY_MIN and re.fullmatch(r"[A-Za-z0-9_-]+", k):
                os.chmod(f.key, 0o600)
                return k
        except FileNotFoundError:
            pass
        k = secrets.token_urlsafe(24)
        fd = os.open(f.key, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(k)
        os.chmod(f.key, 0o600)
        return k

    def log(self, msg):
        line = "%s %s" % (st.now_iso(), msg)
        line = line.replace(self.key, "***")
        line = re.sub(r"(key=)[^&\s\"']+", r"\1***", line)
        with open(self.folder.log, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    # Section: state
    def listening(self):
        """yes, busy or no; since is when the value last changed."""
        state = st.listening(self.folder)
        with self.lock:
            if state != self.listen_state:
                self.listen_state = state
                self.listen_since = st.now_iso()
        return state

    def standin_on(self):
        try:
            return self.folder.standin.read_text().strip() == "on"
        except FileNotFoundError:
            return False

    def status(self):
        board = st.read_board(self.folder) or {}
        meta = board.get("meta") or {}
        return {"listening": self.listening(), "since": self.listen_since, "harness": self.harness,
                "stage": st.read_stage(self.folder), "locked": meta.get("locked") or {"before": False, "after": False},
                "standin": self.standin_on()}

    # Section: the watcher thread
    def watch(self):
        while True:
            try:
                back = st.sweep_leases(self.folder)
                for mid in back:
                    self.log("claim on %s expired; back to queued" % mid)
                self.listening()
                self.maybe_standin()
            except Exception as e:
                self.log("watcher error: %r" % e)
            time.sleep(2)

    def maybe_standin(self):
        if self.standin_running or not self.standin_on():
            return
        f = self.folder
        if self.listening() != "no" or st.heartbeat_age(f) < st.STANDIN_AFTER:
            return
        if st.read_stage(f) == 7:
            return
        queued = [r for r in st.rows(f) if r["state"] == "queued" and not r.get("standin_error")]
        if not queued:
            return
        row = st.claim(f, "standin", queued[0]["id"])
        if not row:
            return
        self.standin_running = True
        threading.Thread(target=self.run_standin, args=(row,), daemon=True).start()

    # Section: the stand-in
    def standin_prompt(self, row):
        text = row.get("text", "")
        more = ""
        if len(text) > TEXT_CAP:
            text = text[:TEXT_CAP]
            more = " (the rest is in .studio/queue/%s.claimed.json)" % row["id"]
        return (
            "You are standing in for the SOP Builder session that owns this folder, for one answer, while that "
            "session is not listening. Read _Draft-State.md, draft.md, board.json and .studio/chat.jsonl in this "
            "folder, and the skill at %s, to see where the sitting stands.\n\n"
            "The owner wrote from the Studio page (message %s)%s:\n\"%s\"\n\n"
            "Answer as the session would: briefly, in the owner's language, at most one question. "
            "Do not edit any file and do not run studio.py. Do not run the Resolve loop. "
            "You may propose board changes only as operations of these two kinds:\n"
            "{\"op\":\"set\",\"id\":\"<step, stage, link or record id, or meta>\",\"field\":\"text|done|read_first|name|via|title\",\"value\":\"...\"} "
            "(never a lane's name)\n"
            "{\"op\":\"move\",\"id\":\"<step id>\",\"lane\":\"<the step's own lane>\",\"stage\":\"<stage id>\",\"slot\":<number>}\n"
            "Anything else is refused. End your turn with exactly one JSON object as your final message and "
            "nothing after it: {\"reply\": \"<what you say to the owner>\", \"ops\": [<operations, or empty>]}"
        ) % (st.SKILL / "SKILL.md", row["id"], more, text)

    def standin_command(self, prompt, outfile):
        if self.harness == "codex":
            exe = shutil.which("codex")
            if not exe:
                return None
            return [exe, "exec", "--sandbox", "workspace-write", "--skip-git-repo-check", "-o", str(outfile), prompt]
        exe = shutil.which("claude")
        if not exe:
            return None
        return [exe, "-p", prompt, "--output-format", "json", "--tools", "Read,Glob,Grep",
                "--no-session-persistence"]

    @staticmethod
    def extract_json(text):
        text = (text or "").strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
        try:
            return json.loads(text)
        except Exception:
            pass
        start, end = text.rfind("{\"reply\""), text.rfind("}")
        if start == -1:
            start = text.find("{")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise ValueError("no JSON object in the stand-in's final message")

    def standin_filter(self, board, ops):
        """The stand-in's limits, enforced here as well as in apply_ops: set on text fields (never a lane's or a record's name), move in the own lane, reply."""
        allowed, refused, said = [], [], []
        meta = board.get("meta") or {}
        if meta.get("stage") == 5:
            return [], [dict(o, why="standin-refused") for o in ops if isinstance(o, dict)], said
        locks = meta.get("locked") or {}
        for op in ops:
            if not isinstance(op, dict):
                continue
            kind = op.get("op")
            if kind == "reply":
                if isinstance(op.get("text"), str):
                    said.append(op["text"])
                continue
            name = st.op_board(board, op)
            ok = False
            if kind == "set":
                oid = str(op.get("id", ""))
                ok = (op.get("field") in st.TEXT_FIELDS and isinstance(op.get("value"), str)
                      and not (oid.startswith(("L", "R")) and op.get("field") == "name"))
            elif kind == "move":
                _, k, it = st.find_item(board, str(op.get("id", "")))
                ok = k == "steps" and bool(it) and op.get("lane", it["lane"]) == it["lane"]
            if ok and name and locks.get(name):
                ok = False
            (allowed if ok else refused).append(op if ok else dict(op, why="standin-refused"))
        return allowed, refused, said

    def run_standin(self, row):
        f = self.folder
        mid = row["id"]
        outfile = f.s / ("standin-%s.txt" % mid)
        snap = {}
        for p in (f.draft, f.door):
            try:
                snap[p] = p.read_bytes()
            except FileNotFoundError:
                snap[p] = None
        run_start = time.time()
        board0 = st.read_board(f) or {}
        base_rev = int(board0.get("rev", 0))
        notes = []
        try:
            cmd = self.standin_command(self.standin_prompt(row), outfile)
            if not cmd:
                raise RuntimeError("no %s command on this computer" % self.harness)
            env = dict(os.environ)
            env[st.STANDIN_ENV] = "1"
            self.log("stand-in started for %s (%s)" % (mid, self.harness))
            proc = subprocess.Popen(cmd, cwd=str(f.d), env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                    start_new_session=True)
            t0 = time.time()
            out = err = ""
            while True:
                try:
                    out, err = proc.communicate(timeout=20)
                    break
                except subprocess.TimeoutExpired:
                    st.renew(f, "standin")
                    if time.time() - t0 > STANDIN_TIMEOUT:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.communicate()
                        raise RuntimeError("the stand-in took longer than %d seconds" % STANDIN_TIMEOUT)
            if self.harness == "codex":
                final = outfile.read_text(encoding="utf-8") if outfile.exists() else ""
            else:
                outer = json.loads(out)
                if outer.get("is_error"):
                    raise RuntimeError("the stand-in failed: %s" % str(outer.get("result"))[:300])
                final = outer.get("result", "")
            if proc.returncode != 0 and not final:
                raise RuntimeError("the stand-in exited %s: %s" % (proc.returncode, (err or "")[:300]))
            inner = self.extract_json(final)
            if not isinstance(inner, dict) or not isinstance(inner.get("reply"), str):
                raise ValueError("the stand-in's final message has no reply")
            ops = inner.get("ops") if isinstance(inner.get("ops"), list) else []
            notes += self.guard(snap, run_start)
            board = st.read_board(f) or {}
            allowed, refused, said = self.standin_filter(board, ops)
            applied = []
            if allowed:
                status, res = st.apply_call(f, base_rev, allowed, "standin")
                if status == 200:
                    applied = res.get("changed") or []
                else:
                    refused += [dict(o, why=json.dumps(res, ensure_ascii=False)[:200]) for o in allowed]
            reply = "\n".join([inner["reply"]] + said)
            if applied:
                notes.append("Changed on the board: %s." % ", ".join(applied))
            if refused:
                notes.append("Refused (the stand-in may not do this): %s."
                             % "; ".join("%s %s" % (o.get("op"), o.get("id", "")) for o in refused))
            text = reply + ("\n\n" + "\n".join(notes) if notes else "")
            r, e = st.answer(f, mid, text, "standin")
            if e:
                st.append_chat(f, "standin", mid, text)
            self.log("stand-in answered %s; applied %d, refused %d" % (mid, len(applied), len(refused)))
        except Exception as e:
            notes += self.guard(snap, run_start)
            msg = "The stand-in could not answer message %s: %s" % (mid, e)
            if notes:
                msg += " " + " ".join(notes)
            self.release(mid, {"text": msg, "at": st.now_iso()})
            st.append_chat(f, "standin", mid, msg)
            self.log(msg)
        finally:
            try:
                outfile.unlink()
            except FileNotFoundError:
                pass
            self.standin_running = False

    def clear_standin_errors(self):
        """The owner pressed the stand-in toggle again: rows that failed are offered once more."""
        f = self.folder
        with st.locked(f):
            for r in st.rows(f):
                if r["state"] == "queued" and r.get("standin_error"):
                    p = r.pop("_path")
                    r.pop("standin_error", None)
                    st.write_atomic(p, json.dumps(r, ensure_ascii=False))

    def release(self, mid, error=None):
        """Put a stand-in claim back to queued so the session still finds it, with the failure on the row.

        A row carrying standin_error is not offered to the stand-in again until the owner presses the
        stand-in toggle again."""
        f = self.folder
        with st.locked(f):
            r = next((x for x in st.rows(f) if x["id"] == mid and x["state"] == "claimed"), None)
            if not r:
                return
            src = r.pop("_path")
            r.update(state="queued", claimed_by="", claimed_at="")
            if error:
                r["standin_error"] = error
            st.write_atomic(src, json.dumps(r, ensure_ascii=False))
            try:
                os.rename(src, st._qpath(f, mid, "queued"))
            except FileNotFoundError:
                pass

    def guard(self, snap, run_start):
        """Restore board.json, draft.md and _Draft-State.md if changed by any path but a legitimate one.

        The board is compared with the copy every legitimate write leaves in .studio/board.last.json, so
        the owner's edits through /api/ops during the run are kept. draft.md and _Draft-State.md are
        restored only when the session showed no activity during the run; otherwise the session's
        version is kept and the log says so. A replaced version is saved in .studio/restored/.
        """
        f = self.folder
        notes = []
        stamp = time.strftime("%Y%m%d-%H%M%S")
        with st.locked(f):
            if f.board_last.exists() and st.sha(f.board) != st.sha(f.board_last):
                self._keep(f.board, stamp)
                st.write_atomic(f.board, f.board_last.read_bytes())
                notes.append("board.json was changed by another path during the stand-in's turn and is restored.")
            for p, before in snap.items():
                try:
                    now = p.read_bytes()
                except FileNotFoundError:
                    now = None
                if now == before:
                    continue
                if st.session_active_since(f, run_start):
                    self.log("%s changed during the stand-in's turn while the session was working; "
                             "kept the session's version" % p.name)
                    continue
                self._keep(p, stamp)
                if before is None:
                    p.unlink()
                else:
                    st.write_atomic(p, before)
                notes.append("%s was changed during the stand-in's turn and is restored." % p.name)
        if notes:
            self.log(" ".join(notes))
        return notes

    def _keep(self, p, stamp):
        if p.exists():
            self.folder.restored.mkdir(exist_ok=True)
            shutil.copy2(p, self.folder.restored / ("%s.%s" % (stamp, p.name)))


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        timeout = 30
        server_version = "SOPStudio"
        sys_version = ""

        def log_message(self, fmt, *args):
            app.log("%s %s" % (self.address_string(), fmt % args))

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _host_ok(self):
            host = (self.headers.get("Host") or "").lower()
            return host in ("127.0.0.1:%d" % app.port, "localhost:%d" % app.port)

        def _key_ok(self, allow_query=False):
            given = self.headers.get("X-Studio-Key") or ""
            if not given and allow_query:
                given = parse_qs(urlparse(self.path).query).get("key", [""])[0]
            if len(given) < st.KEY_MIN:
                return False
            return secrets.compare_digest(given.encode("utf-8"), app.key.encode("utf-8"))

        def _gate(self, allow_query=False):
            if not self._host_ok() or not self._key_ok(allow_query):
                self._send(403, {"error": "forbidden"})
                return False
            return True

        def _body(self):
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send(411, {"error": "Content-Length required"})
                return None
            if length > MAX_BODY:
                self._send(413, {"error": "body over 512 KB"})
                return None
            if length < 0:
                self._send(400, {"error": "bad Content-Length"})
                return None
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                self._send(415, {"error": "JSON only"})
                return None
            try:
                body = json.loads(self.rfile.read(length) or b"null")
            except Exception:
                self._send(400, {"error": "body is not JSON"})
                return None
            if not isinstance(body, dict):
                self._send(400, {"error": "body must be a JSON object"})
                return None
            return body

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/index.html"):
                if not self._gate(allow_query=True):
                    return
                page = HERE / "index.html"
                if not page.exists():
                    return self._send(404, {"error": "studio/index.html is missing"})
                html = page.read_text(encoding="utf-8")
                board = st.read_board(app.folder) or {}
                if (board.get("meta") or {}).get("mode") == "no-vault":
                    sb = st.sopboard()
                    if sb is None:
                        return self._send(503, {"error": "scripts/sopboard.py is not installed yet"})
                    html = sb.strip_vault_only(html)   # vault parts go, live parts stay
                return self._send(200, html.encode("utf-8"), "text/html")
            if not self._gate():
                return
            f = app.folder
            if u.path == "/api/board":
                board = st.read_board(f)
                return self._send(200, {"board": board, "rev": int((board or {}).get("rev", 0)),
                                        "findings": st.findings(board),
                                        "pending_press": st.pending_press(f),
                                        "printed": st.printed(board),
                                        "record_edit": st.record_edit(board),
                                        "standin": app.standin_on(),
                                        "listening": app.listening()})
            if u.path == "/api/inbox":
                since = parse_qs(u.query).get("since", [""])[0]
                if since and not st.ID_RE.match(since):
                    return self._send(400, {"error": "bad since"})
                return self._send(200, [st.public_row(r) for r in st.rows(f) if r["id"] > since])
            if u.path == "/api/status":
                return self._send(200, app.status())
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            if not self._gate():
                return
            body = self._body()
            if body is None:
                return
            f = app.folder
            path = urlparse(self.path).path
            try:
                if path == "/api/ops":
                    status, out = st.apply_call(f, body.get("rev"), body.get("ops"), "owner")
                    return self._send(status, out)
                if path == "/api/inbox":
                    text = body.get("text")
                    if not isinstance(text, str) or not text.strip():
                        return self._send(400, {"error": "need text"})
                    row = st.add_row(f, text.strip())
                    return self._send(200, {"id": row["id"], "state": row["state"]})
                if path == "/api/standin":
                    if not isinstance(body.get("on"), bool):
                        return self._send(400, {"error": "need on: true or false"})
                    st.write_atomic(f.standin, "on\n" if body["on"] else "off\n")
                    if body["on"]:
                        app.clear_standin_errors()
                    app.log("stand-in switched %s" % ("on" if body["on"] else "off"))
                    return self._send(200, {"on": body["on"]})
                if path == "/api/press":
                    return self._press(body)
            except Exception as e:
                app.log("error on %s: %r" % (path, e))
                return self._send(500, {"error": "server error: %s" % e})
            return self._send(404, {"error": "not found"})

        def _press(self, body):
            f = app.folder
            pid = body.get("id")
            waiting = st.pending_press(f)
            entry = next((e for e in waiting if e.get("id") == pid), None)
            if not isinstance(pid, str) or entry is None:
                return self._send(400, {"error": "nothing waits for a press with this id"})
            board = st.read_board(f) or {}
            here = [i for i in entry["ids"] if st.find_item(board, i)[2] is not None]
            gone = [i for i in entry["ids"] if i not in here]
            if here:
                status, out = st.apply_call(f, int(board.get("rev", 0)),
                                            [{"op": "remove", "id": i} for i in here], "owner", pressed=True)
            else:
                status, out = 200, {"rev": int(board.get("rev", 0)), "findings": st.findings(board), "changed": []}
            if status == 200:
                with st.locked(f):
                    st.write_atomic(f.pending, json.dumps([e for e in st.pending_press(f) if e.get("id") != pid],
                                                          ensure_ascii=False))
                if gone:
                    out["gone"] = gone
                    out["message"] = "already gone: %s" % ", ".join(gone)
            return self._send(status, out)

    return Handler


def port_taken(port):
    """True when anything already listens on this port, on 127.0.0.1 or on any other address."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            return True
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("", port))      # probe only, never listens; fails while another address holds the port
        except OSError:
            return True
    return False


def bind_first_free(start, handler):
    for port in range(start, start + PORT_TRIES):
        if port_taken(port):
            continue
        try:
            return StudioHTTPServer(("127.0.0.1", port), handler), port
        except OSError:
            continue
    raise SystemExit("no free port from %d to %d" % (start, start + PORT_TRIES - 1))


def main():
    ap = argparse.ArgumentParser(description="SOP Studio server")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--harness", choices=("claude", "codex"), default="claude")
    ap.add_argument("--port", type=int, default=8840)
    a = ap.parse_args()
    folder = st.Folder(a.dir)
    if not folder.d.is_dir():
        raise SystemExit("no such folder: %s" % folder.d)
    other = st.server_info(folder)
    if other and other.get("pid") != os.getpid():
        raise SystemExit("a Studio already runs for this folder on port %s" % other.get("port"))
    app = Studio(folder, a.harness)
    httpd, port = bind_first_free(a.port, make_handler(app))
    app.port = port
    st.write_atomic(folder.studio_json, json.dumps({"port": port, "pid": os.getpid(), "started": app.started,
                                                    "dir": str(folder.d), "server": str(Path(__file__).resolve()),
                                                    "harness": a.harness}))
    app.log("serving on 127.0.0.1:%d for %s (%s)" % (port, folder.d.name, a.harness))
    print("SOP Studio: http://127.0.0.1:%d/?key=%s" % (port, app.key), flush=True)
    print("Leave this window open while you work; close it to stop the Studio.", flush=True)

    def stop(*_):
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    threading.Thread(target=app.watch, daemon=True).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        info = st.read_json(folder.studio_json)
        if isinstance(info, dict) and info.get("pid") == os.getpid():
            folder.studio_json.unlink()
        app.log("stopped")


if __name__ == "__main__":
    main()
