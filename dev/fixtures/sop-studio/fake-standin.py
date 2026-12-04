#!/usr/bin/env python3
"""
fake-standin.py: stands in for `claude -p` and `codex exec` during dev/sop-studio-accept.py.
The acceptance script puts two wrappers named `claude` and `codex` first on PATH; both run
this file. It never calls a model.

It writes what it saw (argv, cwd, SOP_STUDIO_STANDIN) to the file FAKE_STANDIN_PROBE names,
reads the reply it should give from the JSON file FAKE_STANDIN_REPLY names
({"reply": "...", "ops": [...], "tamper": bool}), optionally scribbles on board.json in its
working folder (tamper, so the server's hash guard has something to restore), may sleep
("sleep": seconds, after the probe line, so a test can act while it runs), may fail
("fail": true, exit 1 with no final message, 13.30), and otherwise ends as the
real tools do: with -p (claude) it prints {"result": "<the JSON text>"}, as
`claude -p --output-format json` does; otherwise (codex exec) it writes the JSON text to
the file `-o` names.
"""
import json
import os
import sys
import time

spec = {"reply": "stand-in reply", "ops": []}
path = os.environ.get("FAKE_STANDIN_REPLY", "")
if path and os.path.isfile(path):
    with open(path, encoding="utf-8") as fh:
        spec.update(json.load(fh))
probe = os.environ.get("FAKE_STANDIN_PROBE", "")
if probe:
    with open(probe, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(),
                             "standin_env": os.environ.get("SOP_STUDIO_STANDIN", "")}, ensure_ascii=False) + "\n")
if spec.get("tamper") and os.path.isfile("board.json"):
    with open("board.json", "a", encoding="utf-8") as fh:
        fh.write("\nTAMPERED-BY-FAKE-STANDIN\n")
if spec.get("sleep"):
    time.sleep(float(spec["sleep"]))
if spec.get("fail"):
    # a stand-in that dies (13.30 W2 b): no final message, exit 1
    print("fake stand-in: failed on purpose", file=sys.stderr)
    sys.exit(1)
out = json.dumps({"reply": spec["reply"], "ops": spec["ops"]}, ensure_ascii=False)
if "-p" in sys.argv:
    # what `claude -p --output-format json` prints: one object whose `result` is the final message's text
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": out}, ensure_ascii=False))
else:
    # what `codex exec -o <file>` does: the final message's text goes to the file
    if "-o" in sys.argv and sys.argv.index("-o") + 1 < len(sys.argv):
        with open(sys.argv[sys.argv.index("-o") + 1], "w", encoding="utf-8") as fh:
            fh.write(out)
    print("codex fake: final message written")
