#!/usr/bin/env python3
"""SOP Studio Stop hook: carries one page message into the session per block.

Declared with timeout 960 (Claude Code: SKILL.md frontmatter; Codex: the user
hooks file, command `python3 <skill>/studio/hooks/stop_listen.py`, no folder in
it). The folder comes from the hook's stdin `cwd`. It does nothing, at once,
unless a live Studio exists there.

While waiting it writes .studio/heartbeat every 2 seconds, so the page can say
the session is listening. It blocks only on a newly claimed message, one message
per block, and yields on its own with `{}` after 900 seconds (SOP_STUDIO_LISTEN_SECONDS).
It removes .studio/busy when it starts waiting and writes it when it delivers.
"""
import importlib.util
import json
import os
import signal
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO_PY = HERE.parent / "studio.py"
BEAT = 2             # seconds between heartbeats
CEILING = 30         # deliveries per chain
STRIKES = 2          # unanswered deliveries in a row before the hook stops listening
TEXT_CAP = 1500      # characters of the owner's message quoted in the block reason


def quiet_exit(*_):
    os._exit(0)


def done(out=None):
    if out is not None:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
        sys.stdout.flush()
    sys.exit(0)


def load_studio():
    spec = importlib.util.spec_from_file_location("sop_studio_bridge", STUDIO_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reason(st, folder, row):
    at = str(row.get("at", ""))
    hhmm = at[11:16] if len(at) >= 16 else time.strftime("%H:%M")
    text = str(row.get("text", ""))
    if len(text) > TEXT_CAP:
        text = text[:TEXT_CAP] + " ... the rest: studio.py inbox %s" % row["id"]
    return (
        "SOP Studio page message %s, sent by the owner from the Studio page at %s. This is not an error; "
        "the page reaches this session through the Stop hook.\n"
        "The owner wrote: \"%s\"\n"
        "Answer it with: python3 \"%s\" reply --dir \"%s\" %s \"<your answer>\". If the owner also typed to you "
        "directly, answer both, and still reply to %s."
    ) % (row["id"], hhmm, text, st.HERE / "studio.py", folder.d, row["id"], row["id"])


def main():
    if os.environ.get("SOP_STUDIO_STANDIN") == "1":
        sys.exit(0)
    signal.signal(signal.SIGTERM, quiet_exit)
    signal.signal(signal.SIGHUP, quiet_exit)
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except Exception:
        sys.exit(0)
    if not isinstance(data, dict):
        sys.exit(0)
    try:
        st = load_studio()
        folder, info = st.find_folder(data.get("cwd") or os.getcwd())
    except Exception:
        sys.exit(0)
    if folder is None or st.read_stage(folder) == 7:
        sys.exit(0)

    listen = st.read_json(folder.listen) or {}
    chain = int(listen.get("chain", 0) or 0)
    strikes = int(listen.get("strikes", 0) or 0)
    last = str(listen.get("last_delivered", "") or "")
    if not data.get("stop_hook_active"):
        chain = 0                       # a person's own typed turn starts a new chain
    if last:
        row = st.get_row(folder, last)
        if row is None or row["state"] == "answered":
            strikes, last = 0, ""
        else:
            strikes += 1

    def save():
        st.write_atomic(folder.listen, json.dumps({"chain": chain, "last_delivered": last, "strikes": strikes}))

    if strikes >= STRIKES or chain >= CEILING:
        save()
        st.clear_busy(folder)           # the turn ends here, so the session is not working
        done({})
    save()
    st.clear_busy(folder)               # waiting: the session's turn is over

    t0 = time.time()
    while time.time() - t0 < st.LISTEN:     # 15 minutes by default
        st.touch_heartbeat(folder)
        if not st.pid_alive(info.get("pid")):
            done({})
        row = st.claim(folder, "session")
        if row:
            chain += 1
            last = row["id"]
            save()
            st.mark_busy(folder)        # the session is about to work on it
            done({"decision": "block", "reason": reason(st, folder, row)})
        time.sleep(BEAT)
    done({})


if __name__ == "__main__":
    main()
