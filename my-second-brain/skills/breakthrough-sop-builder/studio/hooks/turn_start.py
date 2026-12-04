#!/usr/bin/env python3
"""SOP Studio UserPromptSubmit hook: marks the session busy when a person's turn starts.

Declared beside the Stop hook, same command form, script studio/hooks/turn_start.py.
The folder comes from the hook's stdin `cwd`, found the same way the Stop hook finds
it. It writes .studio/busy (the time), so the page and the server know the session is
working and the stand-in stays off. It prints nothing and never blocks the prompt.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

STUDIO_PY = Path(__file__).resolve().parent.parent / "studio.py"


def main():
    if os.environ.get("SOP_STUDIO_STANDIN") == "1":
        return
    try:
        data = json.loads(sys.stdin.read() or "{}")
        if not isinstance(data, dict):
            return
        spec = importlib.util.spec_from_file_location("sop_studio_bridge", STUDIO_PY)
        st = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(st)
        folder, _ = st.find_folder(data.get("cwd") or os.getcwd())
        if folder is not None:
            st.mark_busy(folder)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
