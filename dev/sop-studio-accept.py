#!/usr/bin/env python3
"""
sop-studio-accept.py: acceptance harness for the SOP Studio (the next
breakthrough-sop-builder): the board, the linter and printers (sopboard.py), the
server and its CLI (studio/server.py, studio/studio.py), the Stop hook
(studio/hooks/stop_listen.py), the stand-in, the read-only page, platforms.json
and the build pack.

Written by agent V from the build contract (kept outside this repo) (section 13 wins over earlier
sections) and Plan section 7.4, BEFORE the code existed. It tests the contract's
interfaces only. Each section runs on its own, so a piece that has not landed yet
fails its own checks and leaves the rest running.

WHAT IT RUNS AGAINST
    dev/fixtures/sop-studio/: board.json fixtures written by
    make-fixture-boards.py (the filter-cartridge trader's 接单到收款 with and
    without a vault, Station 6's Lim before and after alignment, and one
    tripping and one clean board per lint rule), plus fake-standin.py.
    The fixture notes it pairs them with are read from dev/fixtures/sop-flow/
    and dev/fixtures/station-6/ and copied first. Every test that writes,
    writes into a throwaway folder; nothing in the repo is written.

WHAT IT CHECKS (Plan 7.4 items, and check map rows where they land here)
     1. Each rule: its tripping board trips that id, its clean twin does not, the
        two differ by that id alone, the clean twin has no floor or warn, and the
        base boards trip nothing at all. Rule fixtures for the fixture notes.
     2. Round trip: tables(board) is the fixture note's tables byte for byte;
        board(note) printed again is the same; board(tables(B)) equals B on
        every field the tables carry.
     3. Single source: no rule sentence in index.html; every id cited by
        resolve-method.md exists; every id (but the layout ones) is cited; every
        severity the method names equals rules.json (13.13); the gap probes are
        the same sentences in question-bank.md 2b and the method's section 5
        (13.13); the method's no-vault cut has no machine word.
     4. Server: a missing or short key, a broken body, a half body and an
        oversized body are refused; loopback only; the key never in the log.
     5. Queue: a claim abandoned past its lease returns to queued; two waiters
        never both get one row; a reply answers once.
     6. Operations: two edits to different cards from one revision both land;
        the same field conflicts; removing two steps waits for the owner's
        press. apply_ops: ids from the high-water marks; the stand-in's closed
        set (contract 3, 13.7, O6).
     7. Locks: a locked board refuses every operation, page and session alike.
     8. No vault: the served page, the printed tables and the build pack carry
        none of Session, bot, Lark, Data Hub, Watcher, Pipe.
     9. Platforms: closed values; every `checked` entry dated within 180 days and
        sourced (generic entries exempt from sources, 13.12; `snippet` entries
        are not held to the gate); an unknown name prints the fallback and the
        three vendor questions; PLAT-NEVER on a Gate bot writing into WhatsApp.
    10. Build pack: twice identical; packs in dependency order; no vault, pack 0 only.
    11. Red lines on shipped text: no em or en dash, no double dash in prose, no
        private names (MSB_PRIVATE_NAMES, MSB_PRIVATE_NAMES_FILE), no "travel",
        no path under a home directory, no old placeholder phrases.
    12. Headless Chrome (skipped, and said so, when Chrome is absent): the
        read-only page's DOM (contract 12.6, check map 7b) for the old map's
        rendered checks; on the live page, a real mouse drags a card and the
        linter's chip appears, and a typed chat message shows as queued.
    Also: the Stop hook (env guard, folder search two levels deep, dead pid,
    stage 7, strikes, the 30 ceiling, the self-exit, block reason shape and
    never the same twice), the stand-in run end to end against a fake model,
    studio.py's verbs and its refusals under SOP_STUDIO_STANDIN=1, render into
    the read-only page (LAYOUT-AUTO-PLACED, LAYOUT-STALE-DROPPED), FLOOR-LOOSER
    through `sopflow.py check --built-state`, a floor making `sopflow.py check`
    exit 1 (13.19), render refusing an old map unless --convert (13.17), the
    filed page's printed shape (13.16), the lock op (13.15), OpRefused kinds
    (13.14) and the board's own merge history seen across processes (13.18).

KNOBS THE WRITERS HONOUR (defaults in brackets; the script sets short values)
    studio.py start --port N            first port tried, scanning up [8840]; this script uses 8850 up
    SOP_STUDIO_LEASE_SECONDS            a claim's lease with no activity [300]
    SOP_STUDIO_LISTEN_SECONDS           the Stop hook's longest wait [900]
    SOP_STUDIO_STANDIN_AFTER_SECONDS    stale heartbeat before the stand-in starts [30]
    The stand-in is started as `claude` or `codex` found on PATH; this script
    puts fakes first on PATH, so no model is ever called.

CI
    With CI=1 nothing already running is reused, and the first port tried moves
    to 8850 plus ten times (pid mod 40), so parallel runs do not meet.

    Green means the code holds the contract's shape. Whether a clean session can
    run a real sitting in the Studio is a question only a clean session answers.

USAGE
    python3 dev/sop-studio-accept.py [--keep]
"""

import argparse
import base64
import contextlib
import copy
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PAYLOAD = os.path.join(REPO, "my-second-brain")
SKILL = os.path.join(PAYLOAD, "skills", "breakthrough-sop-builder")
SCRIPTS = os.path.join(SKILL, "scripts")
SOPBOARD = os.path.join(SCRIPTS, "sopboard.py")
SOPFLOW = os.path.join(SCRIPTS, "sopflow.py")
STUDIO = os.path.join(SKILL, "studio")
STUDIO_PY = os.path.join(STUDIO, "studio.py")
INDEX = os.path.join(STUDIO, "index.html")
HOOK = os.path.join(STUDIO, "hooks", "stop_listen.py")
SCHEMA = os.path.join(STUDIO, "board.schema.json")
EXAMPLE = os.path.join(STUDIO, "example-board.json")
REFS = os.path.join(SKILL, "references")
RULES = os.path.join(REFS, "rules.json")
PLATFORMS = os.path.join(REFS, "platforms.json")
METHOD = os.path.join(REFS, "resolve-method.md")
RESOLVE = os.path.join(REFS, "resolve.md")
SERVER_PY = os.path.join(STUDIO, "server.py")
QBANK = os.path.join(REFS, "question-bank.md")
FX = os.path.join(HERE, "fixtures", "sop-studio")
MAIN_VAULT = os.path.join(HERE, "fixtures", "sop-flow", "vault")
SOP_REL = os.path.join("04_Demo-Business-Wing", "03_SOP")
NOTE = "接单到收款"
LIM_DIRS = {"lim": os.path.join(HERE, "fixtures", "station-6", "lim"), "lim-r2": os.path.join(HERE, "fixtures", "station-6", "lim-r2")}
NV_NOTE = os.path.join(FX, "notes", "no-vault", NOTE + ".md")
DATE = "2026-12-04"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CI = os.environ.get("CI") == "1"
PORT_BASE = 8850 + (10 * (os.getpid() % 40) if CI else 0)
NEVER_PORT = 8840

# Names that must never appear in shipped text: from MSB_PRIVATE_NAMES (comma
# separated) and the file MSB_PRIVATE_NAMES_FILE names (one per line, # starts a
# comment), both kept outside the repo. The invented ones keep the check running.
FAKE_NAMES = ["Zz Example Trading", "Contoso Kopi"]

VAULT_WORDS = [r"\bSession\b", r"(?i)\bbot\b", r"\bLark\b", r"\bData Hub\b", r"\bWatcher\b", r"\bPipe\b"]

# contract section 4 as amended (13.4, 13.9, 12.3, 13.2): id -> severity
RULE_SEVERITY = {
    "REC-TWO-HOMES": "floor", "REC-NO-BIRTH": "warn", "REC-MIRROR-WRITTEN": "floor", "REC-NOWHERE": "note",
    "ROUTE-UNKNOWN": "note", "HAND-SESSION-STAFF": "floor", "HAND-GATE-OWNER": "warn", "HAND-GATE-CHAT": "warn",
    "GATE-EXT-NO-APPROVER": "floor", "GATE-EXT-NOT-ON-MENU": "note", "HAND-WATCHER-CHANGES": "warn",
    "CONFIRM-STAFF": "floor", "APPROVE-SELF": "floor", "APPROVE-SELF-BY-HAND": "warn", "APPROVE-STAFF": "floor",
    "SPEAKER-NONE": "floor", "FLOOR-LOOSER": "warn", "LINK-NO-VIA": "note", "LINK-DEAD-END": "warn",
    "LINK-ORPHAN": "warn", "LINK-RELAY": "note", "LOAD-CARDS": "note", "LOAD-ONLY-OWNER": "note",
    "LOAD-BOTTLENECK": "note", "PLAT-NEVER": "floor", "PLAT-UNVERIFIED": "note", "CHANGE-COUNT": "note",
    "NOVAULT-MACHINE-WORD": "floor", "WATCHER-CREATES-OUTSIDE": "warn", "ROUTE-HOME-MISMATCH": "floor", "BORN-IN-CHANNEL": "floor", "LAYOUT-AUTO-PLACED": "note", "LAYOUT-STALE-DROPPED": "note"}
LAYOUT_IDS = {"LAYOUT-AUTO-PLACED", "LAYOUT-STALE-DROPPED"}
NOT_LINT_FIXTURE = LAYOUT_IDS | {"FLOOR-LOOSER"}   # tested through render and `sopflow.py check` instead

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  [%s]" % str(detail)[:400]) if detail and not ok else ""))


@contextlib.contextmanager
def section(name):
    """A piece that has not landed yet fails here, once, and the run goes on."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        check("%s: the section ran to the end" % name, False, "%s: %s" % (type(exc).__name__, exc))


def private_names():
    names = list(FAKE_NAMES)
    names += [n.strip() for n in os.environ.get("MSB_PRIVATE_NAMES", "").split(",") if n.strip()]
    path = os.environ.get("MSB_PRIVATE_NAMES_FILE", "")
    if path:
        with open(os.path.expanduser(path), encoding="utf-8") as fh:
            names += [ln.split("#", 1)[0].strip() for ln in fh if ln.split("#", 1)[0].strip()]
    return names


def run(args, cwd=None, env=None, timeout=120, stdin=None):
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True, cwd=cwd, env=env, timeout=timeout, input=stdin)
    return p.returncode, p.stdout + p.stderr


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def load(path):
    return json.loads(read(path))


def dump(path, obj):
    write(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def md5(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def strip_live(html):
    """What render removes from every filed page (13.16 item 3, 13.27): /*live*/ blocks and data-shape="live" elements."""
    html = re.sub(r"/\*live\*/.*?/\*/live\*/", "", html, flags=re.S)
    pos = 0
    while True:
        m = re.compile(r'<([a-zA-Z][a-zA-Z0-9-]*)\b[^<>]*\bdata-shape="live"[^<>]*>').search(html, pos)
        if not m:
            return html
        tag = m.group(1).lower()
        if tag in VOID_TAGS or m.group(0).endswith("/>"):
            html = html[:m.start()] + html[m.end():]
            continue
        depth = 1
        for t in re.compile(r"<(/?)%s\b[^<>]*>" % re.escape(tag), re.I).finditer(html, m.end()):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                html = html[:m.start()] + html[t.end():]
                break
        else:
            pos = m.end()


def vault_leaks(text):
    return [w for w in VAULT_WORDS if re.search(w, text)]


# ------------------------------------------------------------------ JSON Schema, the subset board.schema.json uses

def validate(inst, schema, root=None, path="$"):
    root = root or schema
    errs = []
    if "$ref" in schema:
        node = root
        for part in schema["$ref"].lstrip("#/").split("/"):
            node = node[part]
        return validate(inst, node, root, path)
    t = schema.get("type")
    types = {"object": dict, "array": list, "string": str, "boolean": bool}
    if t == "integer" and (not isinstance(inst, int) or isinstance(inst, bool)):
        return ["%s: not an integer" % path]
    if t in types and not isinstance(inst, types[t]):
        return ["%s: not %s" % (path, t)]
    if "const" in schema and inst != schema["const"]:
        errs.append("%s: not %r" % (path, schema["const"]))
    if "enum" in schema and inst not in schema["enum"]:
        errs.append("%s: %r not in %s" % (path, inst, schema["enum"]))
    if isinstance(inst, str):
        if "pattern" in schema and not re.search(schema["pattern"], inst):
            errs.append("%s: %r does not match %s" % (path, inst, schema["pattern"]))
        if len(inst) < schema.get("minLength", 0):
            errs.append("%s: too short" % path)
    if isinstance(inst, int) and not isinstance(inst, bool):
        if "minimum" in schema and inst < schema["minimum"]:
            errs.append("%s: below minimum" % path)
        if "maximum" in schema and inst > schema["maximum"]:
            errs.append("%s: above maximum" % path)
    if isinstance(inst, dict):
        for k in schema.get("required", []):
            if k not in inst:
                errs.append("%s: missing %s" % (path, k))
        props = schema.get("properties", {})
        for k, v in inst.items():
            if k in props:
                errs += validate(v, props[k], root, "%s.%s" % (path, k))
            elif schema.get("additionalProperties") is False:
                errs.append("%s: extra key %s" % (path, k))
            elif isinstance(schema.get("additionalProperties"), dict):
                errs += validate(v, schema["additionalProperties"], root, "%s.%s" % (path, k))
    if isinstance(inst, list):
        if "items" in schema:
            for i, v in enumerate(inst):
                errs += validate(v, schema["items"], root, "%s[%d]" % (path, i))
        if schema.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in inst}) != len(inst):
            errs.append("%s: items not unique" % path)
    for sub in schema.get("allOf", []):
        if "if" in sub:
            if not validate(inst, sub["if"], root, path):
                errs += validate(inst, sub.get("then", {}), root, path)
        else:
            errs += validate(inst, sub, root, path)
    if "anyOf" in schema and not any(not validate(inst, s, root, path) for s in schema["anyOf"]):
        errs.append("%s: matches none of anyOf" % path)
    if "not" in schema and not validate(inst, schema["not"], root, path):
        errs.append("%s: matches a `not`" % path)
    return errs


def board_ids_consistent(b):
    """Cross-field sanity the schema cannot say: references resolve, ids unique, hi above every id."""
    errs, seen, person_lanes = [], {}, {}
    for w in ("before", "after"):
        bd = b["boards"][w]
        lanes = {x["id"]: x for x in bd["lanes"]}
        stages = {x["id"] for x in bd["stages"]}
        steps = {x["id"] for x in bd["steps"]}
        for coll, k in ((bd["lanes"], "L"), (bd["stages"], "S"), (bd["steps"], "T"), (bd["links"], "K")):
            for x in coll:
                shared = k == "L" and x.get("kind") == "person" and w == "after" and x["id"] in person_lanes \
                    and person_lanes[x["id"]] == x["name"]          # 13.17 item 4: one person, one lane id on both boards
                if x["id"] in seen and not shared:
                    errs.append("id %s used twice" % x["id"])
                seen[x["id"]] = k
                if k == "L" and x.get("kind") == "person" and w == "before":
                    person_lanes[x["id"]] = x["name"]
        for s in bd["steps"]:
            if lanes.get(s["lane"], {}).get("kind") != "person":
                errs.append("%s sits in %s, not a person lane" % (s["id"], s["lane"]))
            if s["stage"] not in stages:
                errs.append("%s: unknown stage" % s["id"])
        for k in bd["links"]:
            if k["from"] not in steps or k["to"] not in steps:
                errs.append("%s: end not on its board" % k["id"])
        if set(bd["layout"]["order"]["lanes"]) != set(lanes) or set(bd["layout"]["order"]["stages"]) != stages:
            errs.append("%s: layout order does not hold every lane and stage" % w)
    for r in b["records"]:
        seen[r["id"]] = "R"
    for g in b["gaps"]:
        seen[g["id"]] = "G"
    for i, k in seen.items():
        if int(i[1:]) > b["hi"][k]:
            errs.append("%s above hi.%s" % (i, k))
    return errs


# ------------------------------------------------------------------ the fixture boards

def platform_names():
    try:
        plats = load(PLATFORMS)
    except Exception:  # noqa: BLE001
        return "WhatsApp (personal or Business app)", "A spreadsheet on someone's computer"
    plats = plats if isinstance(plats, list) else plats.get("entries", [])
    wa = next((e["name"] for e in plats if "WhatsApp" in (e.get("aliases") or []) + [e.get("name")] and e.get("write") == "never"
               and e.get("kind") == "channel"), "WhatsApp (personal or Business app)")
    ck = next((e["name"] for e in plats if e.get("status") == "checked" and e.get("kind") != "generic"), None)
    ck = ck or next((e["name"] for e in plats if e.get("status") == "checked"), "A spreadsheet on someone's computer")
    return wa, ck


def relay_words():
    """LINK-RELAY's closed word list, from its own rules.json entry (13.17 item 7); never written here."""
    try:
        rj = load(RULES)
        entries = rj if isinstance(rj, list) else rj.get("rules", [])
        return list(next(e for e in entries if e["id"] == "LINK-RELAY").get("words") or [])
    except Exception:  # noqa: BLE001
        return []


def relay_text():
    ws = relay_words()
    w = next((x for x in ws if re.search(r"[\u4e00-\u9fff]", x)), ws[0] if ws else "RELAY-WORDS-MISSING")
    return "%s Mei 的讯息给 Tan" % w


def fixture_board(path):
    """A fixture board with its run-time placeholders filled from platforms.json and rules.json."""
    wa, ck = platform_names()
    return json.loads(read(path).replace("@WHATSAPP@", wa).replace("@CHECKED@", ck).replace("@RELAY@", relay_text()))


def step_of(b, sid):
    for w in ("before", "after"):
        for s in b["boards"][w]["steps"]:
            if s["id"] == sid:
                return s
    return None


def after_step(b, n):
    """The n-th After step in the fixture's own order (the fixtures list them in note order)."""
    return b["boards"]["after"]["steps"][n - 1]


def lane_by_id(b):
    return {x["id"]: x for w in ("before", "after") for x in b["boards"][w]["lanes"]}


# ------------------------------------------------------------------ sopboard: import and command line

_sopboard = None


def sopboard():
    global _sopboard
    if _sopboard is None:
        spec = importlib.util.spec_from_file_location("sopboard_under_test", SOPBOARD)
        mod = importlib.util.module_from_spec(spec)
        sys.path.insert(0, SCRIPTS)
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.path.remove(SCRIPTS)
        _sopboard = mod
    return _sopboard


def lint(board):
    """contract 1: sopboard.lint(board, mode) -> list[finding]; mode is the board's meta.mode (open question)."""
    return sopboard().lint(copy.deepcopy(board), board["meta"]["mode"])


def ids_of(findings):
    return {f["rule"] for f in findings}


def blocking(findings):
    return [f for f in findings if f.get("severity") in ("floor", "warn")]


def apply_ops(board, ops, actor, rev=None):
    """contract 13.14, 13.15: apply_ops(board, ops, actor, rev=None) -> (board, changed_ids), or raises
    sopboard.OpRefused(kind, payload). Returns ("ok", (board, changed), mutated_input) or ("refused", kind, payload)."""
    sb = sopboard()
    before = json.dumps(board, sort_keys=True)
    try:
        res = sb.apply_ops(copy.deepcopy(board), copy.deepcopy(ops), actor, rev)
    except sb.OpRefused as exc:
        kind = getattr(exc, "kind", None) or (exc.args[0] if exc.args else None)
        payload = getattr(exc, "payload", None) or (exc.args[1] if len(exc.args) > 1 else None)
        return "refused", kind, payload
    return "ok", res, json.dumps(board, sort_keys=True) != before


def tables_into(board_path, draft_path):
    """13.17 item 2: `sopboard.py tables <board.json> <draft.md>` replaces the printed region of draft.md."""
    return run([SOPBOARD, "tables", board_path, draft_path])


def board_cli(note_path, layout=None):
    """13.17 item 2: `sopboard.py board <note.md> [<board.json>] -o <out.json>`; the closet's board.json when absent."""
    out = note_path + ".board-out.json"
    if os.path.exists(out):
        os.remove(out)
    rc, txt = run([SOPBOARD, "board", note_path] + ([layout] if layout else []) + ["-o", out])
    try:
        return rc, load(out), txt
    except Exception:  # noqa: BLE001
        return rc, None, txt[-400:]


PLACEHOLDER_REGION = "**Trigger**: 待定\n\n## Known unresolved\n\n- 待定"


# ------------------------------------------------------------------ the note's tables region and the board's projection

def tables_region(note_text):
    """From the **Trigger** line through the end of `## Known unresolved` (the printed part, pinned)."""
    i = note_text.index("**Trigger**")
    k = note_text.find("\n## Known unresolved\n", i)
    ends = [m.start() for m in re.finditer(r"^## ", note_text, re.M) if m.start() > k + 2]
    j = ends[0] if ends else len(note_text)
    return note_text[i:j].rstrip("\n")


def flow_order(bd):
    """Contract 7: from the step with no incoming link, follow links, ties by stage order then slot; rework does not count."""
    stage_ix = {s: i for i, s in enumerate(bd["layout"]["order"]["stages"])}
    slot = bd["layout"]["slot"]
    key = lambda s: (stage_ix.get(s["stage"], 99), slot.get(s["id"], 0))  # noqa: E731
    by = {s["id"]: s for s in bd["steps"]}
    links = [k for k in bd["links"] if k["kind"] != "rework"]
    inc = {k["to"] for k in links}
    out = {}
    for k in links:
        out.setdefault(k["from"], []).append(k["to"])
    order, seen = [], set()

    def walk(sid):
        if sid in seen:
            return
        seen.add(sid)
        order.append(sid)
        for nx in sorted(out.get(sid, []), key=lambda x: key(by[x])):
            walk(nx)
    for s in sorted([s for s in bd["steps"] if s["id"] not in inc], key=key):
        walk(s["id"])
    for s in sorted(bd["steps"], key=key):
        walk(s["id"])
    return [by[i] for i in order]


def projection(b):
    """Every field the tables carry, with ids replaced by what the tables print."""
    lanes = lane_by_id(b)
    recs = {r["id"]: r for r in b["records"]}
    vault = b["meta"]["mode"] == "vault"

    def place(lid):
        ln = lanes.get(lid, {})
        if ln.get("sys") == "data-hub":
            return "Data Hub"
        return ln.get("it_page") or ln.get("name")
    out = {"trigger": b["meta"]["trigger"], "finished_when": b["meta"]["finished_when"],
           "gaps": [(g["what"], g["noticed"]) for g in b["gaps"]], "special": list(b["special_cases"]),
           "only": [o["text"] for o in b["only_owner"]], "unresolved": list(b["unresolved"]),
           "records": [(r["name"], place(r["born_in"])) + ((r["route"],) if vault else ()) for r in b["records"]]}
    for w in ("before", "after"):
        rows = []
        for s in flow_order(b["boards"][w]):
            row = [s["text"], lanes[s["lane"]]["name"], s["A"], s["C"] or "-", s["I"] or "-", s["done"], s["read_first"] or "-"]
            if w == "after":
                row += [s["hand"] if vault else "-", s.get("hand_name", "") if vault else "", s.get("batch", "") if vault else "",
                        [(recs[x["record"]]["name"], x["verb"], x["field"], x["in"]) for x in s["writes"]],
                        [(recs[x["record"]]["name"], x["view"]) for x in s["reads"]], list(s["class"])]
            rows.append(row)
        out[w] = rows
    return out


# ------------------------------------------------------------------ HTTP and the server

class Server:
    def __init__(self, folder, env, mode="vault"):
        self.folder, self.env, self.mode = folder, env, mode
        self.port = self.key = self.pid = None

    def start(self):
        mode = load(os.path.join(self.folder, "board.json"))["meta"]["mode"] if os.path.exists(os.path.join(self.folder, "board.json")) else self.mode
        rc, out = run([STUDIO_PY, "start", "--dir", self.folder, "--port", str(PORT_BASE), "--mode", mode], env=self.env, timeout=60)
        info = load(os.path.join(self.folder, ".studio", "studio.json"))
        self.port, self.pid = int(info["port"]), int(info["pid"])
        self.key = read(os.path.join(self.folder, ".studio", "key")).strip()
        last = out.strip().split("\n")[-1] if out.strip() else ""
        return rc, last

    def stop(self):
        try:
            run([STUDIO_PY, "stop", "--dir", self.folder], env=self.env, timeout=30)
        except Exception:  # noqa: BLE001
            pass
        if self.pid:
            with contextlib.suppress(Exception):
                os.kill(self.pid, 15)

    def req(self, method, path, body=None, key="__own__", raw=None, ctype="application/json"):
        url = "http://127.0.0.1:%d%s" % (self.port, path)
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(url, data=data, method=method)
        if data is not None:
            r.add_header("Content-Type", ctype)
        if key == "__own__":
            key = self.key
        if key is not None:
            r.add_header("X-Studio-Key", key)
        try:
            with urllib.request.urlopen(r, timeout=20) as resp:
                status, text = resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read().decode("utf-8", "replace")
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text

    def board(self):
        return self.req("GET", "/api/board")[1]


def wait_until(fn, seconds, step=0.25):
    end = time.time() + seconds
    while time.time() < end:
        v = fn()
        if v:
            return v
        time.sleep(step)
    return fn()


def quiet(folder):
    """13.22 item 2: no session work in flight, so listening can read `no`: no busy file, activity long ago."""
    st_dir = os.path.join(folder, ".studio")
    with contextlib.suppress(FileNotFoundError):
        os.remove(os.path.join(st_dir, "busy"))
    act = os.path.join(st_dir, "activity")
    if os.path.exists(act):
        old = time.time() - 600
        os.utime(act, (old, old))


def make_folder(root, board, stage=3, name="Order-Desk"):
    d = os.path.join(root, name + "-sop-draft")
    b = copy.deepcopy(board)
    b["meta"]["stage"] = stage
    b["meta"]["locked"] = {"before": False, "after": False}
    dump(os.path.join(d, "board.json"), b)
    write(os.path.join(d, "_Draft-State.md"), "---\nstage: %d\n---\n\n# Draft state\n" % stage)
    write(os.path.join(d, "draft.md"), "# Draft\n")
    return d


def fake_bin(tmp):
    """`claude` and `codex` first on PATH, both the fake stand-in."""
    bindir = os.path.join(tmp, "fakebin")
    os.makedirs(bindir, exist_ok=True)
    for name in ("claude", "codex"):
        p = os.path.join(bindir, name)
        write(p, '#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, os.path.join(FX, "fake-standin.py")))
        os.chmod(p, 0o755)
    return bindir


def hook(cwd, env, active=False, timeout=60):
    payload = json.dumps({"session_id": "accept", "transcript_path": "", "cwd": cwd,
                          "hook_event_name": "Stop", "stop_hook_active": active})
    t0 = time.time()
    p = subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True, env=env, timeout=timeout)
    return p.returncode, p.stdout.strip(), time.time() - t0


def block_id(out):
    try:
        d = json.loads(out)
    except ValueError:
        return None
    m = re.search(r"SOP Studio page message (\S+?),", d.get("reason", "")) if d.get("decision") == "block" else None
    return m.group(1) if m else None


# ------------------------------------------------------------------ headless Chrome: a probe for the read-only page, CDP for the live one

PROBE = """
<script>
setTimeout(function(){
  function q(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
  function t(s){var e=document.querySelector(s);return e?e.textContent.trim():null;}
  var out={};
  ['before','after'].forEach(function(w){
    var b=document.querySelector('[data-board="'+w+'"]'); var o={present:!!b};
    if(b){
      ['handoff','write','feed','copy'].forEach(function(k){o[k]=q('[data-link-kind="'+k+'"]',b).length;});
      o.steps=q('[data-step]',b).length;
      o.changes=q('[data-step][data-changes="yes"]',b).length;
      o.same=q('[data-step][data-landed="same"]',b).length;
      o.waiting=q('[data-step][data-landed="waiting"]',b).map(function(e){return e.getAttribute('data-waiting');});
      o.hands=q('[data-hand]',b).map(function(e){return [e.getAttribute('data-hand'),e.getAttribute('data-machine'),e.getAttribute('data-built')];});
      o.gaps=q('[data-gaps] [data-gap], [data-gap]',b).length;
      o.records=q('[data-record]',b).map(function(e){var l=e.querySelector('[data-record-label]');return [e.getAttribute('data-record'),e.getAttribute('data-box'),l?l.textContent.trim():''];});
      o.lanes=q('[data-lane]',b).map(function(e){return e.textContent.trim().slice(0,40);});
      o.findings=q('[data-finding]',b).map(function(e){return [e.getAttribute('data-finding'),e.getAttribute('data-target')];});
    }
    out[w]=o;
  });
  out.status=t('#flow-status'); out.built=t('#built-count'); out.landed=t('#landed-count');
  out.machines=q('#machine-strip [data-machine]').length;
  out.table=!!document.querySelector('#master-table'); out.rows=q('#master-table [data-row]').length;
  out.open=q('#master-table [data-open]').length; out.filters=q('[data-filter]').length;
  out.toggle=!!document.querySelector('#view-toggle'); out.fade=!!document.querySelector('#board-fade');
  out.chat=!!document.querySelector('#chat-input'); out.standin=!!document.querySelector('#standin-toggle');
  out.net=(performance.getEntriesByType('resource')||[]).map(function(e){return e.name;}).filter(function(n){return n.indexOf('file:')!==0;});
  var pre=document.createElement('pre'); pre.id='v-probe'; pre.textContent=JSON.stringify(out); document.body.appendChild(pre);
},1500);
</script>
"""


def probe_page(page, fragment, tmp):
    """Copy the page, add the probe at the end, dump the DOM in headless Chrome, return the probe's JSON."""
    copy_path = os.path.join(tmp, "probe-%s.html" % hashlib.md5((page + fragment).encode()).hexdigest()[:8])
    html = read(page)
    i = html.rfind("</body>")
    write(copy_path, (html[:i] + PROBE + html[i:]) if i >= 0 else html + PROBE)
    p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--window-size=1500,1400", "--virtual-time-budget=6000",
                        "--user-data-dir=" + os.path.join(tmp, "chrome-probe"), "--dump-dom", "file://" + copy_path + fragment],
                       capture_output=True, text=True, timeout=120)
    m = re.search(r'<pre id="v-probe">(.*?)</pre>', p.stdout, re.S)
    if not m:
        return None
    return json.loads(m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))


class CDP:
    """A minimal DevTools client on a raw socket (standard library only)."""

    def __init__(self, ws_url):
        m = re.match(r"ws://([^/:]+):(\d+)(/.*)", ws_url)
        self.sock = socket.create_connection((m.group(1), int(m.group(2))), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(("GET %s HTTP/1.1\r\nHost: %s:%s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (m.group(3), m.group(1), m.group(2), key)).encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.sock.recv(1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("no websocket: %r" % head[:200])
        self.n = 0

    def _send(self, text):
        data = text.encode()
        hdr = bytearray([0x81])
        ln = len(data)
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack(">H", ln)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack(">Q", ln)
        mask = os.urandom(4)
        hdr += mask
        self.sock.sendall(bytes(hdr) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise RuntimeError("socket closed")
            buf += chunk
        return buf

    def _recv(self):
        msg = b""
        while True:
            b1, b2 = self._exact(2)
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack(">H", self._exact(2))[0]
            elif ln == 127:
                ln = struct.unpack(">Q", self._exact(8))[0]
            payload = self._exact(ln)
            msg += payload
            if b1 & 0x80:
                return msg.decode("utf-8", "replace")

    def call(self, method, **params):
        self.n += 1
        self._send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            d = json.loads(self._recv())
            if d.get("id") == self.n:
                if "error" in d:
                    raise RuntimeError("%s: %s" % (method, d["error"]))
                return d.get("result", {})

    def js(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        return r.get("result", {}).get("value")

    def close(self):
        with contextlib.suppress(Exception):
            self.sock.close()


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


# ================================================================== the run

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="sop-studio-accept-")
    servers = []
    chrome_procs = []
    have_chrome = os.path.exists(CHROME)
    try:
        boards = {k: fixture_board(os.path.join(FX, "boards", "%s.board.json" % k)) for k in ("main", "no-vault", "lim", "lim-r2")}

        # A. fixtures and the schema --------------------------------------------------------------
        with section("A schema"):
            schema = load(SCHEMA)
            for name, b in sorted(boards.items()):
                errs = validate(b, schema) + board_ids_consistent(b)
                check("A1 fixture board %s validates against board.schema.json and its ids resolve" % name, not errs, errs[:5])
            rule_files = sorted(f for f in os.listdir(os.path.join(FX, "rules")) if f.endswith(".json"))
            bad = {}
            for f in rule_files:
                e = validate(fixture_board(os.path.join(FX, "rules", f)), schema) + board_ids_consistent(fixture_board(os.path.join(FX, "rules", f)))
                if e:
                    bad[f] = e[:3]
            check("A2 every rule fixture board (%d files) validates and its ids resolve" % len(rule_files), not bad, bad)
        with section("A example"):
            ex = load(EXAMPLE)
            errs = validate(ex, load(SCHEMA)) + board_ids_consistent(ex)
            check("A3 [SF-031] studio/example-board.json parses and validates against the schema", not errs, errs[:5])
            check("A4 [SF-031, U50] the example is the invented filter-cartridge trader, no travel board",
                  not re.search(r"(?i)travel|flight|hotel|itinerar", read(EXAMPLE)) and re.search(r"(?i)filter|滤芯|cartridge", read(EXAMPLE)))

        # 1. each rule ------------------------------------------------------------------------------
        with section("1 rules"):
            for name in ("BASE.vault", "BASE.no-vault"):
                f = lint(fixture_board(os.path.join(FX, "rules", name + ".json")))
                check("1a the base board %s trips nothing at all" % name, f == [], [(x["rule"], x["target"]) for x in f])
            ws = relay_words()
            clean_txt = " ".join(s_["text"] for s_ in fixture_board(os.path.join(FX, "rules", "LINK-RELAY.clean.json"))["boards"]["before"]["steps"])
            check("1l [13.17 item 7] LINK-RELAY's words come from its rules.json entry, and the clean twin's words hold none of them",
                  ws and not any(w_ in clean_txt for w_ in ws), ws)
            for rid in sorted(RULE_SEVERITY):
                if rid in NOT_LINT_FIXTURE:
                    continue
                trip = fixture_board(os.path.join(FX, "rules", rid + ".trip.json"))
                clean = fixture_board(os.path.join(FX, "rules", rid + ".clean.json"))
                ft, fc = lint(trip), lint(clean)
                mine = [x for x in ft if x["rule"] == rid]
                check("1b %s: its tripping board trips it, with severity %s" % (rid, RULE_SEVERITY[rid]),
                      mine and all(x["severity"] == RULE_SEVERITY[rid] for x in mine), [(x["rule"], x["severity"], x["target"]) for x in ft])
                check("1c %s: its clean twin does not, and has no floor or warn" % rid,
                      rid not in ids_of(fc) and not blocking(fc), [(x["rule"], x["severity"], x["target"]) for x in fc])
                check("1d %s: the two boards differ by that id alone" % rid, ids_of(ft) - ids_of(fc) == {rid},
                      sorted(ids_of(ft) - ids_of(fc)))
                shape = all(set(x) >= {"rule", "severity", "board", "target", "en", "zh"} and x["en"] and x["zh"] for x in ft + fc)
                check("1e %s: every finding has rule, severity, board, target, en, zh" % rid, shape, ft[:1])
            # the fixture notes' boards (SF-002, 12.1, 12.5, ST6-085)
            for name, b in sorted(boards.items()):
                f = lint(b)
                check("1f fixture board %s: no floor and no warn (notes allowed)" % name, not blocking(f),
                      [(x["rule"], x["target"]) for x in blocking(f)])
            m = boards["main"]
            v = copy.deepcopy(m)
            after_step(v, 2)["A"] = "Mei"
            f = lint(v)
            check("1g [SF-111, 12.10] main fixture, After step 2 (Gate bot, approve) with A = R = Mei trips APPROVE-SELF on that step",
                  ("APPROVE-SELF", after_step(v, 2)["id"]) in {(x["rule"], x["target"]) for x in f}, [(x["rule"], x["target"]) for x in f])
            v = copy.deepcopy(m)
            after_step(v, 7)["A"] = "Mei"
            f = lint(v)
            hit = [x for x in f if x["rule"] == "APPROVE-SELF-BY-HAND" and x["target"] == after_step(v, 7)["id"]]
            check("1h [12.10, O5] main fixture, After step 7 (by hand, outward) with A = R = Mei is a warn, APPROVE-SELF-BY-HAND, never a floor",
                  hit and hit[0]["severity"] == "warn" and "APPROVE-SELF" not in ids_of(f), [(x["rule"], x["severity"], x["target"]) for x in f])
            v = copy.deepcopy(m)
            mei = next(x for x in v["boards"]["after"]["lanes"] if x["name"] == "Mei")
            mei["role"] = "staff"
            f = lint(v)
            check("1i [12.1, SF-052, SF-122] the main fixture with Mei as staff trips CONFIRM-STAFF on After step 1, the Watcher",
                  ("CONFIRM-STAFF", after_step(v, 1)["id"]) in {(x["rule"], x["target"]) for x in f}, [(x["rule"], x["target"]) for x in f])
            v = copy.deepcopy(m)
            for x in v["boards"]["after"]["lanes"]:
                if x["kind"] == "person" and x["name"] != "Tan":
                    x.pop("role", None)
            f = lint(v)
            check("1j [13.4] a person lane with no role is treated as staff: the main fixture with no role lines trips CONFIRM-STAFF",
                  "CONFIRM-STAFF" in ids_of(f), sorted(ids_of(f)))
            # 13.30 W3 (g): the other side of ROUTE-HOME-MISMATCH, a record born outside with route -
            v = fixture_board(os.path.join(FX, "rules", "ROUTE-UNKNOWN.clean.json"))
            inv = next(r_ for r_ in v["records"] if r_["name"] == "Invoice")
            inv["route"] = "-"
            hit = [x for x in lint(v) if x["rule"] == "ROUTE-HOME-MISMATCH" and x["target"] == inv["id"]]
            check("1m [13.30 W3 g] a record born outside with route `-` trips ROUTE-HOME-MISMATCH, a floor",
                  hit and hit[0]["severity"] == "floor", [(x["rule"], x["severity"], x["target"]) for x in lint(v)])
            # 13.31: a parsed note whose Records row is born in the Watcher's chat (订单群): BORN-IN-CHANNEL replaces ROUTE-HOME-MISMATCH
            main_note = read(os.path.join(MAIN_VAULT, SOP_REL, "接单到收款.md"))
            for route_ in ("none", "-"):
                pn = os.path.join(tmp, "born-in-chat-%s.md" % ("none" if route_ == "none" else "dash"))
                write(pn, main_note.replace("| Order | Data Hub | - |", "| Order | 订单群 | %s |" % route_, 1))
                rc, bp, err = board_cli(pn)
                order = next((r_ for r_ in (bp or {}).get("records", []) if r_["name"] == "Order"), {})
                fo = [(x["rule"], x["severity"]) for x in (lint(bp) if bp else []) if x["target"] == order.get("id")]
                check("1q [13.31] a parsed note with Order born in the Watcher's chat (route `%s`) lints BORN-IN-CHANNEL, a floor, and no ROUTE-HOME-MISMATCH on it" % route_,
                      rc == 0 and ("BORN-IN-CHANNEL", "floor") in fo and not any(r_ == "ROUTE-HOME-MISMATCH" for r_, _ in fo), (rc, fo, err if bp is None else ""))
            # 13.30 W3 (c): the rank test also on a machine hand, by hand stays O5's warn
            v = copy.deepcopy(m)
            s1 = after_step(v, 1)
            s1["class"], s1["A"] = ["money"], "Raj"
            hit = [x for x in lint(v) if x["rule"] == "APPROVE-SELF" and x["target"] == s1["id"]]
            check("1n [13.30 W3 c] main fixture, After step 1 (Watcher) made money with A Raj (no role, below Mei the manager): APPROVE-SELF, a floor",
                  hit and hit[0]["severity"] == "floor", [(x["rule"], x["severity"], x["target"]) for x in lint(v)])
            v = copy.deepcopy(m)
            s8 = after_step(v, 8)
            s8["class"], s8["A"] = ["money"], "Raj"
            mine = [x for x in lint(v) if x["target"] == s8["id"]]
            check("1o [13.30 W3 c, O5] main fixture, After step 8 (by hand, 记账员) made money with A Raj below R: no APPROVE-SELF; the only floor is APPROVE-STAFF (Raj has no role, so counts as Staff)",
                  not [x for x in mine if x["rule"] == "APPROVE-SELF" or (x["severity"] == "floor" and x["rule"] != "APPROVE-STAFF")]
                  and [x for x in mine if x["rule"] == "APPROVE-STAFF"], [(x["rule"], x["severity"]) for x in mine])
            # 13.31 R2 F9: the owner's own Gate bot write into outside software, approved by himself, is a note, not a floor
            v = fixture_board(os.path.join(FX, "rules", "GATE-EXT-NO-APPROVER.trip.json"))
            g = next(st for st in v["boards"]["after"]["steps"] if st["hand"] == "Gate bot")
            g["lane"], g["A"] = v["meta"]["owner_lane"], "Tan"
            mine = [(x["rule"], x["severity"]) for x in lint(v) if x["target"] == g["id"] and x["rule"] == "GATE-EXT-NO-APPROVER"]
            check("1s [13.31 R2 F9] owner's own Gate bot write into outside software, A the owner: GATE-EXT-NO-APPROVER only as a note", mine == [("GATE-EXT-NO-APPROVER", "note")], mine)
            g["A"] = ""
            mine = [(x["rule"], x["severity"]) for x in lint(v) if x["target"] == g["id"] and x["rule"] == "GATE-EXT-NO-APPROVER"]
            check("1t [13.31 R2 F9] the same with A empty: a note, not a floor", mine == [("GATE-EXT-NO-APPROVER", "note")], mine)
            # 13.31: a Super Admin ranks level with a Lead, not above
            v = copy.deepcopy(m)
            s1 = after_step(v, 1)
            lanes = {l["id"]: l for l in v["boards"]["after"]["lanes"]}
            raj = next(l for l in lanes.values() if l.get("kind") == "person" and l["name"] == "Raj")
            s1["class"], s1["A"] = ["money"], "Raj"
            raj["role"], lanes[s1["lane"]]["role"] = "super-admin", "lead"
            hit = [x for x in lint(v) if x["rule"] == "APPROVE-SELF" and x["target"] == s1["id"]]
            check("1u [13.31] a Super Admin approving a Lead's Watcher step with money is not above the Lead: APPROVE-SELF, a floor",
                  hit and hit[0]["severity"] == "floor", [(x["rule"], x["severity"]) for x in lint(v) if x["target"] == s1["id"]])
            lanes[s1["lane"]]["role"] = "manager"
            hit = [x for x in lint(v) if x["rule"] in ("APPROVE-SELF", "APPROVE-STAFF") and x["target"] == s1["id"]]
            check("1v [13.31] a Super Admin approving a Manager's step is above: no APPROVE-SELF, no APPROVE-STAFF", not hit, hit)
            # 13.31: a paper home is a record and not unverified software
            v = fixture_board(os.path.join(FX, "boards", "lim.board.json"))
            paper = [l["id"] for l in v["boards"]["after"]["lanes"] if (l.get("name") or "").strip().lower() == "carbon book"]
            hitp = [x for x in lint(v) if x["rule"] == "PLAT-UNVERIFIED" and x["target"] in paper]
            check("1r [13.31] Lim's carbon book lane matches A paper book: no PLAT-UNVERIFIED on it", paper and not hitp, (paper, hitp))
            # 13.30 W3 (e): a Session step with a class and A not R names A in its tag
            v = copy.deepcopy(m)
            s6 = after_step(v, 6)
            s6["A"] = "记账员"
            pr6 = sopboard().printed(copy.deepcopy(v))
            tag6 = ((pr6.get("master_table") or {}).get("after") or [{}] * 6)[5].get("tag", "")
            check("1p [13.30 W3 e] main fixture, After step 6 (Session, money) with A 记账员: its tag reads `approval · 记账员`",
                  "approval · 记账员" in tag6, tag6)

        # 3. single source --------------------------------------------------------------------------
        with section("3 single source"):
            rj = load(RULES)
            entries = rj if isinstance(rj, list) else rj.get("rules", [])
            by_id = {e["id"]: e for e in entries}
            check("3a rules.json holds exactly the contract's ids (section 4 as amended; CONFIRM-NONE gone)",
                  set(by_id) == set(RULE_SEVERITY), "extra %s missing %s" % (sorted(set(by_id) - set(RULE_SEVERITY)), sorted(set(RULE_SEVERITY) - set(by_id))))
            wrong = {i: e.get("severity") for i, e in by_id.items() if i in RULE_SEVERITY and e.get("severity") != RULE_SEVERITY[i]}
            check("3b every rules.json severity is the contract's", not wrong, wrong)
            shape = [i for i, e in by_id.items() if not (e.get("en") and e.get("zh") and e.get("why")
                     and e.get("severity") in ("floor", "warn", "note")
                     and re.fullmatch(r"P[1-9]|layout", str(e.get("pass")))
                     and (e.get("applies") or {}).get("board") in ("before", "after", "both")
                     and (e.get("applies") or {}).get("mode") in ("vault", "no-vault", "both"))]
            check("3c every entry has en, zh, why, a closed severity, pass P1 to P9 (layout for the two layout ids) and applies", not shape, shape)
            check("3d the layout ids carry pass layout (13.4)", all(by_id.get(i, {}).get("pass") == "layout" for i in LAYOUT_IDS))
            page = read(INDEX)
            leaked = [i for i, e in by_id.items() for s in (e.get("en", ""), e.get("zh", "")) if len(s) >= 12 and s in page]
            check("3e no rule sentence in studio/index.html (the page draws chips from findings only)", not leaked, leaked)
            method = read(METHOD)
            cited = set(re.findall(r"\b[A-Z]{2,}(?:-[A-Z]{2,})+\b", method))
            check("3f every id resolve-method.md cites exists in rules.json", cited <= set(by_id), sorted(cited - set(by_id)))
            uncited = sorted(i for i, e in by_id.items() if e.get("pass") != "layout" and i not in cited)
            check("3g every rules.json id (but the layout ones) is cited by resolve-method.md", not uncited, uncited)
            # 13.13: every severity the method names equals rules.json
            named_floor, named_other = set(), set()
            for clause in re.split(r"(?<=[.;])\s+", method):
                ids = set(re.findall(r"\b[A-Z]{2,}(?:-[A-Z]{2,})+\b", clause))
                if not ids:
                    continue
                if re.search(r"(?i)\bfloors?\b\s*:", clause):
                    named_floor |= ids
                elif re.search(r"(?i)said once|shown as information|never a stop|\bflag\b|\bnote\b|\bwarn", clause):
                    named_other |= ids
            mism = sorted([i for i in named_floor if by_id.get(i, {}).get("severity") != "floor"]
                          + [i for i in named_other if by_id.get(i, {}).get("severity") == "floor"])
            check("3h [13.13] every severity resolve-method.md names for an id equals rules.json (%d named floor, %d named not floor)"
                  % (len(named_floor), len(named_other)), named_floor and not mism, mism)
            # 13.13: the gap probes are the same sentences
            def probes(text, head):
                i = text.index(head)
                j = text.find("\n## ", i + 3)
                part = text[i: j if j > 0 else len(text)]
                return [tuple(c.strip() for c in ln.strip().strip("|").split("|")[:3]) for ln in part.split("\n") if re.match(r"^\| G\d+ \|", ln)]
            qb = probes(read(QBANK), "## 2b ")
            mp = probes(method, "## 5 ")
            check("3i [13.13] the twelve gap probes in question-bank.md 2b and resolve-method.md 5 are byte identical", len(qb) == 12 and qb == mp,
                  [(a, b) for a, b in zip(qb, mp) if a != b][:2] or (len(qb), len(mp)))
            # 13.13: the no-vault cut of the method
            opens = re.findall(r"^<!-- (/?)(vault|no-vault) -->$", method, re.M)
            balanced, stack = True, []
            for close, kind in opens:
                if not close:
                    balanced &= not stack
                    stack.append(kind)
                else:
                    balanced &= bool(stack) and stack.pop() == kind
            check("3j [13.13] resolve-method.md's marker lines pair up, never nested", balanced and not stack and opens)
            cut = re.sub(r"^<!-- vault -->$.*?^<!-- /vault -->$\n?", "", method, flags=re.M | re.S)
            cut = re.sub(r"^<!-- /?no-vault -->$\n?", "", cut, flags=re.M)
            body = cut.split("\n## 2 ", 1)[1] if "\n## 2 " in cut else cut   # section 1 (how the file is used) is never pasted
            stage_lines = [l_ for l_ in read(RESOLVE).splitlines() if l_.startswith("Stage <")]
            check("3l [13.30 W4, R3 F1] resolve.md's Stage line carries the step's A and done",
                  stage_lines and all("| A: " in l_ and "| done: " in l_ for l_ in stage_lines), stage_lines)
            check("3k [13.13] the no-vault cut of resolve-method.md (past its never-pasted section 1) has no machine word",
                  not vault_leaks(body), vault_leaks(body))

        # 2. round trip -----------------------------------------------------------------------------
        notes = {"main": os.path.join(MAIN_VAULT, SOP_REL, NOTE + ".md"), "no-vault": NV_NOTE,
                 "lim": os.path.join(LIM_DIRS["lim"], "Order-to-Payment.md"), "lim-r2": os.path.join(LIM_DIRS["lim-r2"], "Order-to-Payment.md")}
        for name in ("main", "no-vault", "lim", "lim-r2"):
            with section("2 round trip %s" % name):
                d = os.path.join(tmp, "rt", name)
                src = read(notes[name])
                stem = os.path.splitext(os.path.basename(notes[name]))[0]
                region = tables_region(src)
                note = os.path.join(d, stem + ".md")
                write(note, src)
                bpath = os.path.join(d, stem, "board.json")
                dump(bpath, boards[name])
                # tables(B): print into a draft whose region is a placeholder; the whole file must come back as the note
                draft = os.path.join(d, "draft.md")
                write(draft, src.replace(region, PLACEHOLDER_REGION))
                rc, out = tables_into(bpath, draft)
                check("2a %s: tables(board.json) into a draft rebuilds the note byte for byte, the rest of the draft untouched (13.1, 13.17)" % name,
                      rc == 0 and read(draft) == src, out[-200:] if rc else _first_diff(read(draft), src))
                rc, b2, err = board_cli(note)
                check("2b %s: board(note) finds the closet's board.json and writes the board, exit 0" % name, rc == 0 and b2 is not None, err)
                rc, b2x, err = board_cli(note, bpath)
                check("2b %s: board(note, board.json) with the layout named gives the same board" % name, rc == 0 and b2x == b2, err)
                if b2 is not None:
                    p2 = os.path.join(tmp, "rt", name + "-rebuilt.json")
                    dump(p2, b2)
                    errs = validate(b2, load(SCHEMA)) + board_ids_consistent(b2)
                    check("2c %s: the rebuilt board validates against the schema and its ids resolve" % name, not errs, errs[:3])
                    draft2 = os.path.join(d, "draft2.md")
                    write(draft2, src.replace(region, PLACEHOLDER_REGION))
                    rc, out = tables_into(p2, draft2)
                    check("2d %s: tables(board(note)) is the note byte for byte" % name, rc == 0 and read(draft2) == src, _first_diff(read(draft2), src))
                    check("2e %s: board(note) equals board.json on every field the tables carry" % name,
                          projection(b2) == projection(boards[name]), _proj_diff(projection(b2), projection(boards[name])))
                    rb = {f["rule"] for f in lint(b2)}
                    check("2f %s: no LINK-ORPHAN or LINK-DEAD-END on a board rebuilt from a filed note (13.2)" % name,
                          not rb & {"LINK-ORPHAN", "LINK-DEAD-END"}, sorted(rb))
                    rc, b3, err = board_cli(draft, bpath)
                    check("2g %s: board(tables(B)) equals B on every field the tables carry" % name,
                          rc == 0 and b3 is not None and projection(b3) == projection(boards[name]),
                          err if b3 is None else _proj_diff(projection(b3), projection(boards[name])))
        with section("2 printer pins"):
            pn = os.path.join(tmp, "pins", "nv.md")
            write(pn, "# x\n\n" + PLACEHOLDER_REGION + "\n")
            tables_into(os.path.join(FX, "boards", "no-vault.board.json"), pn)
            t = read(pn)
            check("2h [13.1] no vault: Data flow has no Hand column, Records no third column, the no-vault sentence",
                  "| Step | Writes | Reads | Class |" in t and "| Record | Born in |\n" in t and "| Hand |" not in t
                  and "the two tables after it belong to its steps" in t, t[:300])
            check("2i [8] no vault: the printed tables carry no machine word", not vault_leaks(t), vault_leaks(t))
            pl = os.path.join(tmp, "pins", "lim.md")
            write(pl, "# x\n\n" + PLACEHOLDER_REGION + "\n")
            tables_into(os.path.join(FX, "boards", "lim.board.json"), pl)
            check("2j [13.1] the gaps table header is exactly `| Gap today | Noticed only when |`", "| Gap today | Noticed only when |\n|---|---|\n" in read(pl))
        with section("13.30 approve rule and unverified round trip"):
            d = os.path.join(tmp, "rt-1330")
            src = read(notes["main"])
            v = copy.deepcopy(boards["main"])
            s2_ = after_step(v, 2)
            s2_["approve_rule"] = "超过 RM5000 才要"
            inv = next(r_ for r_ in v["records"] if r_["name"] == "Invoice")
            inv["unverified"] = True
            bpath = os.path.join(d, NOTE, "board.json")
            dump(bpath, v)
            draft = os.path.join(d, NOTE + ".md")
            write(draft, src.replace(tables_region(src), PLACEHOLDER_REGION))
            rc, out = tables_into(bpath, draft)
            t = read(draft)
            check("2k [13.30 W3 f, U36] the owner's own condition prints in the Data flow Class cell as `approve (<rule>)`",
                  rc == 0 and re.search(r"^\| 2 \|.*\bapprove \(超过 RM5000 才要\) \|$", t, re.M) is not None, out[-200:])
            check("2l [13.30 W3 h, U51] an unverified record prints ` · unverified` after its Born in cell",
                  re.search(r"^\| Invoice \| [^|]*? · unverified \|", t, re.M) is not None, [l_ for l_ in t.splitlines() if l_.startswith("| Invoice")])
            rc, b3, err = board_cli(draft, bpath)
            s3_ = after_step(b3, 2) if b3 else {}
            inv3 = next((r_ for r_ in (b3 or {}).get("records", []) if r_["name"] == "Invoice"), {})
            check("2m [13.30 W3 f, h] and the parser reads both back: approve_rule and unverified survive board(note)",
                  rc == 0 and s3_.get("approve_rule") == "超过 RM5000 才要" and "approve" in (s3_.get("class") or []) and inv3.get("unverified") is True,
                  err if b3 is None else (s3_.get("approve_rule"), s3_.get("class"), inv3))

        # 6 (part). apply_ops, the stand-in's closed set ---------------------------------------------
        with section("6 apply_ops"):
            base = fixture_board(os.path.join(FX, "rules", "BASE.vault.json"))
            base["meta"]["stage"] = 3
            base["meta"]["locked"] = {"before": False, "after": False}
            new_id = "T%d" % (base["hi"]["T"] + 1)
            st_, res, mutated = apply_ops(base, [{"op": "add-step", "board": "after", "lane": "L2", "stage": "S3", "after": "T3",
                                                  "fields": {"text": "新的一步", "A": "Tan", "done": "看得到"}}], "owner")
            nb, changed = res if st_ == "ok" else (None, [])
            check("6a apply_ops add-step: the new step takes T<hi+1>, hi moves, rev +1, the input board untouched (13.14 item 3)",
                  st_ == "ok" and not mutated and step_of(nb, new_id) and nb["hi"]["T"] == base["hi"]["T"] + 1
                  and new_id in changed and nb["rev"] == base["rev"] + 1, (st_, res))
            st_, res, _ = apply_ops(base, [{"op": "set", "id": "T3", "field": "text", "value": step_of(base, "T3")["text"]}], "owner")
            h_ = (nb or {}).get("history") or []
            check("6a3 [13.18] apply_ops writes the call into the board's own history", h_ and h_[-1].get("rev") == nb["rev"]
                  and h_[-1].get("actor") == "owner", h_[-1:])
            check("6a2 [13.14 item 3, 13.27] an op that changes nothing leaves rev as it was and adds no history entry",
                  st_ == "ok" and res[0]["rev"] == base["rev"] and len(res[0].get("history") or []) == len(base.get("history") or []), (st_, res))
            if nb:
                st2, res2, _ = apply_ops(nb, [{"op": "remove", "id": new_id}], "owner")
                nb2 = res2[0] if st2 == "ok" else nb
                st3, res3, _ = apply_ops(nb2, [{"op": "add-step", "board": "after", "lane": "L2", "stage": "S3", "after": None,
                                               "fields": {"text": "再一步", "A": "Tan", "done": "看得到"}}], "owner")
                nb3 = res3[0] if st3 == "ok" else None
                check("6b ids are never reused: a step added after a removal takes a fresh number",
                      st2 == "ok" and step_of(nb2, new_id) is None and nb3 is not None and step_of(nb3, new_id) is None
                      and step_of(nb3, "T%d" % (base["hi"]["T"] + 2)) is not None, (st2, st3))
            ok_cases = [
                ("set a step's text", [{"op": "set", "id": "T3", "field": "text", "value": "把型号和数量打进订单簿"}]),
                ("set a step's done", [{"op": "set", "id": "T3", "field": "done", "value": "订单簿多一行"}]),
                ("set a link's via", [{"op": "set", "id": "K2", "field": "via", "value": "公司群"}]),
                ("move a card within its own lane", [{"op": "move", "id": "T3", "lane": "L2", "stage": "S4", "slot": 1}])]
            for label, ops in ok_cases:
                st_, res, mutated = apply_ops(base, ops, "standin")
                check("6c [U48, O6] the stand-in may %s" % label, st_ == "ok" and not mutated, (st_, res))
            no_cases = [
                ("set a lane's name (it changes R)", [{"op": "set", "id": "L2", "field": "name", "value": "Mei Ling"}], base),
                ("move a card to another lane (it changes R)", [{"op": "move", "id": "T3", "lane": "L3", "stage": "S3", "slot": 0}], base),
                ("remove a step", [{"op": "remove", "id": "T4"}], base),
                ("add a step", [{"op": "add-step", "board": "after", "lane": "L2", "stage": "S3", "after": None, "fields": {"text": "x"}}], base),
                ("link two steps", [{"op": "link", "board": "after", "from": "T4", "to": "T3", "via": "", "kind": "rework"}], base),
                ("reorder lanes", [{"op": "reorder", "board": "after", "what": "lanes", "order": ["L2", "L1", "L3", "L4", "L6"]}], base),
                ("set a field outside the text fields (A)", [{"op": "set", "id": "T3", "field": "A", "value": "Mei"}], base),
                ("set class (13.16 item 5)", [{"op": "set", "id": "T3", "field": "class", "value": ["money"]}], base),
                ("lock a board (13.15)", [{"op": "lock", "board": "after", "value": True}], base),
                ("set anything at stage 5", [{"op": "set", "id": "T3", "field": "text", "value": "x"}], _with(base, stage=5)),
                ("set anything on a locked board", [{"op": "set", "id": "T1", "field": "text", "value": "x"}], _with(base, lock_before=True))]
            for label, ops, b in no_cases:
                st_, kind, payload = apply_ops(b, ops, "standin")
                check("6d [contract 3, 13.7, 13.14, O6] the stand-in may not %s: OpRefused standin-refused" % label,
                      st_ == "refused" and kind == "standin-refused", (st_, kind, payload))
            st_, res, _ = apply_ops(base, [{"op": "set", "id": "T3", "field": "class", "value": ["money"]}], "owner")
            check("6d2 [13.16 item 5] the owner may set class as an array", st_ == "ok" and step_of(res[0], "T3")["class"] == ["money"], (st_, res))
            for actor in ("owner", "standin"):
                st_, kind, payload = apply_ops(base, [{"op": "lock", "board": "before", "value": True}], actor)
                check("6o [13.15] the lock op is the session's only: %s is refused" % actor, st_ == "refused", (st_, kind))
            st_, res, _ = apply_ops(base, [{"op": "lock", "board": "before", "value": True}], "session")
            check("6p [13.15] the session's lock op sets meta.locked.before and bumps rev", st_ == "ok" and res[0]["meta"]["locked"]["before"] is True
                  and res[0]["rev"] == base["rev"] + 1, (st_, res))
            st_, kind, payload = apply_ops(_with(base, lock_before=True), [{"op": "set", "id": "T1", "field": "text", "value": "x"}], "owner")
            check("6e [7, 13.14] a locked Before refuses the owner too: OpRefused locked, {locked: before}",
                  st_ == "refused" and kind == "locked" and (payload or {}).get("locked") == "before", (st_, kind, payload))
            st_, res, _ = apply_ops(_with(base, lock_before=True), [{"op": "set", "id": "T3", "field": "text", "value": "x"}], "session")
            check("6f [7] the After stays open while only the Before is locked", st_ == "ok", (st_, res))
            st_, kind, payload = apply_ops(base, [{"op": "set", "id": "T3", "field": "text", "value": "a"},
                                                  {"op": "set", "id": "T99", "field": "text", "value": "b"}], "owner")
            check("6g all or nothing: a call with one bad op is refused whole", st_ == "refused", (st_, kind, payload))
            # merge per field (section 3, 13.14 item 8, 13.15)
            st_, res, _ = apply_ops(base, [{"op": "set", "id": "T3", "field": "text", "value": "第一版"}], "owner", rev=base["rev"])
            b1 = res[0]
            st2, res2, _ = apply_ops(b1, [{"op": "set", "id": "T4", "field": "done", "value": "另一张卡"}], "owner", rev=base["rev"])
            check("6q [section 3] from an older rev, a change to another field lands", st_ == "ok" and st2 == "ok"
                  and step_of(res2[0], "T4")["done"] == "另一张卡", (st2, res2))
            st3, kind, payload = apply_ops(b1, [{"op": "set", "id": "T3", "field": "text", "value": "第二版"}], "owner", rev=base["rev"])
            conf = (payload or {}).get("conflict") or []
            check("6r [section 3, 13.14] the same field from the older rev: OpRefused conflict [{id, field, current}]",
                  st3 == "refused" and kind == "conflict" and conf and conf[0].get("id") == "T3" and conf[0].get("field") == "text"
                  and conf[0].get("current") == "第一版", (st3, kind, payload))
            st_, kind, payload = apply_ops(base, [{"op": "remove", "id": "T3"}, {"op": "remove", "id": "T4"}], "session")
            check("6s [section 3, 13.14] two step removals in one call: OpRefused needs-press with their ids",
                  st_ == "refused" and kind == "needs-press" and sorted((payload or {}).get("ids") or []) == ["T3", "T4"], (st_, kind, payload))
            for actor in ("session", "owner", "standin"):
                st_, kind, payload = apply_ops(base, [{"op": "remove", "id": "T3"}, {"op": "remove", "id": "T4"},
                                                      {"op": "set", "id": "T3", "field": "done", "value": "x"}], actor)
                check("6v [13.30 W3 a] two step removals plus another op (%s): refused whole, invalid, send the removals on their own" % actor,
                      st_ == "refused" and kind == "invalid" and "send the removals of two or more steps on their own" in json.dumps(payload or {}, ensure_ascii=False),
                      (st_, kind, payload))
            st_, res, _ = apply_ops(base, [{"op": "add-lane", "board": "after", "fields": {"name": "订单表单", "kind": "system", "sys": "intake"}}], "session")
            nb_i = res[0] if st_ == "ok" else None
            intake = nb_i and next((l_["id"] for l_ in nb_i["boards"]["after"]["lanes"] if l_.get("sys") == "intake"), None)
            for label, lid in (("an intake lane", intake), ("a person lane", "L2")):
                st_, kind, payload = apply_ops(nb_i or base, [{"op": "add-record", "fields": {"name": "Order", "born_in": lid, "route": "-"}}], "session")
                check("6w [13.30 W3 d] add-record born in %s is refused" % label, lid and st_ == "refused", (st_, kind, payload))
            st_, res, _ = apply_ops(base, [{"op": "add-record", "fields": {"name": "Order", "born_in": "L6", "route": "-"}}], "session")
            nb_r = res[0] if st_ == "ok" else None
            rid_ = nb_r and nb_r["records"][-1]["id"]
            st_, kind, payload = apply_ops(nb_r or base, [{"op": "set", "id": rid_ or "R1", "field": "born_in", "value": "L2"}], "session")
            check("6w2 [13.30 W3 d] set born_in to a person lane is refused (the record was born in the Data Hub first)", nb_r is not None and st_ == "refused", (st_, kind, payload))
            st_, kind, payload = apply_ops(base, [{"op": "add-lane", "board": "after", "fields": {"name": "旧本子", "kind": "system", "sys": "today"}}], "session")
            st2_, kind2, payload2 = apply_ops(base, [{"op": "set", "id": "L6", "field": "sys", "value": "today"}], "session")
            check("6x [13.30 W3 d] an After lane may not be `sys: today`, by add-lane or by set", st_ == "refused" and st2_ == "refused",
                  ((st_, kind, payload), (st2_, kind2, payload2)))
            # 13.31: with a vault a chat is never a record's home; without one, a chat still is
            for mode_ in ("vault", "no-vault"):
                b0_ = fixture_board(os.path.join(FX, "rules", "BASE.%s.json" % mode_))
                b0_["meta"]["stage"] = 3
                b0_["meta"]["locked"] = {"before": False, "after": False}
                st_, res, _ = apply_ops(b0_, [{"op": "add-lane", "board": "after", "fields": {"name": "WhatsApp 订单群", "kind": "system", "sys": "channel"}}], "session")
                nb_c = res[0] if st_ == "ok" else None
                ch = nb_c and next((l_["id"] for l_ in nb_c["boards"]["after"]["lanes"] if l_.get("sys") == "channel"), None)
                st_, kind, payload = apply_ops(nb_c or b0_, [{"op": "add-record", "fields": {"name": "Order", "born_in": ch or "L0", "route": "none"}}], "session")
                if mode_ == "vault":
                    check("6y [13.31] vault: add-record born in a channel lane is refused, invalid", ch and st_ == "refused" and kind == "invalid", (st_, kind, payload))
                else:
                    check("6z [13.31] no vault: add-record born in a channel lane is accepted (a chat is still a home)",
                          ch and st_ == "ok" and kind[0]["records"][-1]["born_in"] == ch, (st_, kind if st_ == "refused" else "", payload if st_ == "refused" else ""))

        # 13.21 items 2 to 4: meta lists, meta.stage, seed-after, a lane's role on both boards
        with section("13.21 ops"):
            b0 = fixture_board(os.path.join(FX, "rules", "BASE.vault.json"))
            b0["meta"]["stage"] = 4
            b0["meta"]["locked"] = {"before": True, "after": False}
            lists = {"special_cases": ["Raj 请假那天, Tan 自己送。"], "unresolved": ["还没定谁开 API key。"],
                     "only_owner": [{"step": "T2", "why": "authority", "text": "Step 2, 排送货 (authority): 只有 Tan 能定。"}]}
            for field, value in lists.items():
                st_, res, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": field, "value": value}], "session")
                check("13.21a the session sets meta %s as a whole value" % field, st_ == "ok" and res[0][field] == value, (st_, res if st_ != "ok" else ""))
                for actor in ("owner", "standin"):
                    st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": field, "value": value}], actor)
                    check("13.21a %s may not set meta %s" % (actor, field), st_ == "refused", (st_, kind))
            gaps = [{"id": "G1", "what": "DO 号码跳号, 没人对", "noticed": "客户自己说没收到货"}]
            st_, kind, payload = apply_ops(b0, [{"op": "set", "id": "meta", "field": "gaps", "value": gaps}], "session")
            check("13.21a gaps are refused once the Before is locked", st_ == "refused" and kind == "locked", (st_, kind, payload))
            st_, res, _ = apply_ops(_with(b0, lock_before=False), [{"op": "set", "id": "meta", "field": "gaps", "value": gaps}], "session")
            check("13.21a gaps are set while the Before is open", st_ == "ok" and res[0]["gaps"] == gaps, (st_, res if st_ != "ok" else ""))
            st_, res, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": "stage", "value": 5}], "session")
            check("13.21b the session sets meta.stage (the stage in progress)", st_ == "ok" and res[0]["meta"]["stage"] == 5, (st_, res if st_ != "ok" else ""))
            for actor in ("owner", "standin"):
                st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": "stage", "value": 5}], actor)
                check("13.21b %s may not set meta.stage" % actor, st_ == "refused", (st_, kind))
            st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": "stage", "value": 9}], "session")
            check("13.21b meta.stage outside 3 to 7 is refused", st_ == "refused", (st_, kind))
            st_, kind, _ = apply_ops(_with(b0, stage=5), [{"op": "set", "id": "T3", "field": "text", "value": "x"}], "standin")
            check("13.21b the stand-in is refused while meta.stage is 5", st_ == "refused" and kind == "standin-refused", (st_, kind))
            # seed-after: once, on an empty After, session only
            e = copy.deepcopy(b0)
            e["boards"]["after"].update(steps=[], links=[], stages=[], lanes=[l for l in e["boards"]["after"]["lanes"] if l["kind"] == "system"],
                                        layout={"order": {"lanes": [l["id"] for l in e["boards"]["after"]["lanes"] if l["kind"] == "system"], "stages": []}, "slot": {}})
            st_, res, _ = apply_ops(e, [{"op": "seed-after"}], "session")
            sb = res[0] if st_ == "ok" else None
            bsteps = e["boards"]["before"]["steps"]
            ok = sb is not None
            if ok:
                a_ = sb["boards"]["after"]
                plids = [l["id"] for l in e["boards"]["before"]["lanes"] if l["kind"] == "person"]
                ok = ([s_["text"] for s_ in a_["steps"]] == [s_["text"] for s_ in bsteps]
                      and not {s_["id"] for s_ in a_["steps"]} & {s_["id"] for s_ in bsteps}
                      and all(s_["hand"] == "-" and "system" not in s_ for s_ in a_["steps"])
                      and [l["id"] for l in a_["lanes"] if l["kind"] == "person"] == plids
                      and len(a_["stages"]) == len(e["boards"]["before"]["stages"])
                      and not {x["id"] for x in a_["stages"]} & {x["id"] for x in e["boards"]["before"]["stages"]}
                      and len(a_["links"]) == len(e["boards"]["before"]["links"])
                      and not validate(sb, load(SCHEMA)) and not board_ids_consistent(sb))
            check("13.21c seed-after copies the Before into the empty After: person lane ids kept, stages, steps and links with new ids, hands -", ok, st_)
            if sb is not None:
                st_, kind, _ = apply_ops(sb, [{"op": "seed-after"}], "session")
                check("13.21c seed-after runs once: on a non-empty After it is refused", st_ == "refused", (st_, kind))
            for actor in ("owner", "standin"):
                st_, kind, _ = apply_ops(e, [{"op": "seed-after"}], actor)
                check("13.21c %s may not seed the After" % actor, st_ == "refused", (st_, kind))
            # a lane's role: both boards, allowed while the Before is locked; its name is not
            st_, res, _ = apply_ops(b0, [{"op": "set", "id": "L3", "field": "role", "value": "manager"}], "session")
            both = st_ == "ok" and [l["role"] for w in ("before", "after") for l in res[0]["boards"][w]["lanes"] if l["id"] == "L3"] == ["manager", "manager"]
            check("13.21d a lane's role is set on both boards while the Before is locked", both, (st_, res if st_ != "ok" else ""))
            st_, kind, payload = apply_ops(b0, [{"op": "set", "id": "L3", "field": "name", "value": "Ali Bin"}], "session")
            check("13.21d a lane's name is refused while the Before is locked", st_ == "refused" and kind == "locked", (st_, kind, payload))
            st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "L3", "field": "role", "value": "manager"}], "owner")
            check("13.21d the page never sets a role (read from Company role)", st_ == "refused", (st_, kind))

        with section("13.21 hook command"):
            sk = read(os.path.join(SKILL, "SKILL.md"))
            fm = sk.split("\n---", 1)[0]
            line = ('for d in "$HOME/.claude/skills/breakthrough-sop-builder" "$CLAUDE_PROJECT_DIR/.claude/skills/breakthrough-sop-builder"; '
                    'do [ -f "$d/studio/hooks/stop_listen.py" ] && exec python3 "$d/studio/hooks/stop_listen.py"; done; echo \'{}\'')
            got = [ln.strip() for ln in fm.split("\n") if "stop_listen.py" in ln]
            check("13.21e SKILL.md's frontmatter Stop hook command is exactly the 13.21 item 1 line, timeout 960", got == [line] and "timeout: 960" in fm, got)
            empty_home, empty_proj = os.path.join(tmp, "hook-home"), os.path.join(tmp, "hook-proj")
            os.makedirs(empty_home, exist_ok=True)
            os.makedirs(empty_proj, exist_ok=True)
            p_ = subprocess.run(["/bin/sh", "-c", line], capture_output=True, text=True, timeout=30, input="{}",
                                env={"HOME": empty_home, "CLAUDE_PROJECT_DIR": empty_proj, "PATH": os.environ.get("PATH", "")})
            check("13.21e with neither skill path present the command prints {} and exits 0", p_.returncode == 0 and p_.stdout.strip() == "{}", (p_.returncode, p_.stdout, p_.stderr))

        # server, queue, operations over HTTP, locks, studio.py ---------------------------------------
        bindir = fake_bin(tmp)
        reply_spec = os.path.join(tmp, "standin-reply.json")
        probe_file = os.path.join(tmp, "standin-probe.jsonl")
        env = dict(os.environ)
        for k in ("SOP_STUDIO_STANDIN", "CLAUDECODE"):
            env.pop(k, None)
        env.update({"PATH": bindir + os.pathsep + env.get("PATH", ""), "SOP_STUDIO_STANDIN_AFTER_SECONDS": "1",
                    "FAKE_STANDIN_REPLY": reply_spec, "FAKE_STANDIN_PROBE": probe_file})
        live_root = os.path.join(tmp, "live-vault", "00_Inbox")
        D = make_folder(live_root, fixture_board(os.path.join(FX, "rules", "BASE.vault.json")))
        srv = Server(D, env)
        servers.append(srv)
        started = False
        with section("4 server start"):
            rc, last = srv.start()
            started = True
            check("4a studio.py start exits 0 and its last line is the URL with the key", rc == 0 and last.startswith("http://127.0.0.1:%d/" % srv.port) and srv.key in last, last)
            check("4b the port is from 8850 up, never 8840 (this harness)", srv.port >= PORT_BASE and srv.port != NEVER_PORT, srv.port)
            info = load(os.path.join(D, ".studio", "studio.json"))
            check("4c .studio/studio.json carries port, pid, started, harness; the key file is 0600",
                  {"port", "pid", "started", "harness"} <= set(info) and (os.stat(os.path.join(D, ".studio", "key")).st_mode & 0o777) == 0o600, info)
        if started:
            with section("4 server refusals"):
                st, _ = srv.req("GET", "/api/board", key=None)
                check("4d no key: 403", st == 403, st)
                st, _ = srv.req("GET", "/api/board", key="abc")
                check("4e a short key: 403", st == 403, st)
                st, _ = srv.req("GET", "/api/board", key=srv.key[:-1] + ("x" if srv.key[-1] != "x" else "y"))
                check("4f a wrong key of full length: 403", st == 403, st)
                st, d0 = srv.req("GET", "/api/board")
                check("4g [13.16 item 4] with the key: 200 and {board, rev, findings, listening, printed, standin, pending_press}", st == 200 and isinstance(d0, dict)
                      and {"board", "rev", "findings", "listening", "printed", "standin", "pending_press"} <= set(d0), d0 if st != 200 else sorted(d0))
                rev0 = d0["rev"]
                st, page = srv.req("GET", "/?key=%s" % srv.key, key=None)
                check("4h GET /?key= serves the page once with the key in the query (13.6)", st == 200 and isinstance(page, str) and "<html" in page.lower(), st)
                st, _ = srv.req("POST", "/api/ops", raw=b'{"rev": %d, "ops": [' % rev0 + b"x" * (600 * 1024) + b"]}")
                check("4i a body over 512 KB: 413", st == 413, st)
                st, _ = srv.req("POST", "/api/ops", raw=b'{"rev": 0, "ops": [{"op": "set", "id": "T3"')
                check("4j a broken body (cut off half way): refused 4xx", 400 <= st < 500, st)
                st, _ = srv.req("POST", "/api/ops", body={"rev": rev0})
                check("4k a half body (no ops): refused 4xx", 400 <= st < 500, st)
                st, _ = srv.req("POST", "/api/ops", raw=b"rev=0&ops=1", ctype="application/x-www-form-urlencoded")
                check("4l not JSON: refused 4xx", 400 <= st < 500, st)
                check("4m none of the refused bodies moved the board", srv.board()["rev"] == rev0)
                lsof = shutil.which("lsof")
                if lsof:
                    p = subprocess.run([lsof, "-nP", "-a", "-p", str(srv.pid), "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True)
                    addrs = re.findall(r"TCP (\S+) \(LISTEN\)", p.stdout)
                    check("4n the server listens on 127.0.0.1 only", addrs and all(a.startswith("127.0.0.1:") for a in addrs), addrs)
                else:
                    check("4n lsof not found: loopback-only check SKIPPED (not passed)", True)
                logs = ""
                for dp, dn, fn in os.walk(os.path.join(D, ".studio")):
                    for f in fn:
                        if f != "key":
                            with contextlib.suppress(Exception):
                                logs += read(os.path.join(dp, f))
                check("4o the key appears in no file under .studio but its own (the log masks it)", srv.key not in logs)

            with section("6 operations over HTTP"):
                rev0 = srv.board()["rev"]
                st, r1 = srv.req("POST", "/api/ops", body={"rev": rev0, "ops": [{"op": "set", "id": "T3", "field": "text", "value": "第一次改"}]})
                st2, r2 = srv.req("POST", "/api/ops", body={"rev": rev0, "ops": [{"op": "set", "id": "T4", "field": "done", "value": "第二张卡"}]})
                b = srv.board()
                check("6h two edits to different cards from one revision both land", st == 200 and st2 == 200
                      and step_of(b["board"], "T3")["text"] == "第一次改" and step_of(b["board"], "T4")["done"] == "第二张卡", (st, r1, st2, r2))
                check("6i every accepted call moves rev by one and returns {rev, findings, changed}", isinstance(r2, dict) and {"rev", "findings", "changed"} <= set(r2) and b["rev"] == rev0 + 2, r2)
                st, r3 = srv.req("POST", "/api/ops", body={"rev": rev0, "ops": [{"op": "set", "id": "T3", "field": "text", "value": "第三次改"}]})
                conf = (r3 or {}).get("conflict") if isinstance(r3, dict) else None
                check("6j the same field from the older revision: 409 with {conflict: [{id, field, current}]}",
                      st == 409 and conf and conf[0].get("id") == "T3" and conf[0].get("field") == "text" and conf[0].get("current") == "第一次改", (st, r3))
                check("6k the refused edit changed nothing", step_of(srv.board()["board"], "T3")["text"] == "第一次改")
                # removing two steps waits for the owner's press
                b = srv.board()
                ids0 = {s["id"] for s in b["board"]["boards"]["after"]["steps"]}
                for txt in ("要删的一", "要删的二"):
                    srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "add-step", "board": "after", "lane": "L4", "stage": "S4", "after": None,
                                                                                          "fields": {"text": txt, "A": "Tan", "done": "x"}}]})
                b = srv.board()
                new = sorted({s["id"] for s in b["board"]["boards"]["after"]["steps"]} - ids0)
                rc, out = run([STUDIO_PY, "apply", "--dir", D, "--rev", str(b["rev"]), json.dumps([{"op": "remove", "id": i} for i in new])], env=env)
                b = srv.board()
                pend = [x for x in b.get("pending_press") or [] if sorted(x.get("ids") or []) == new]
                check("6l [13.14 item 5] removing two steps in one call waits: both still on the board, one pending_press entry naming them",
                      len(new) == 2 and all(step_of(b["board"], i) for i in new) and len(pend) == 1 and pend[0].get("op") == "remove", (out[-200:], b.get("pending_press")))
                st, _ = srv.req("POST", "/api/press", body={"id": pend[0]["id"] if pend else "none"})
                b = srv.board()
                check("6m the owner's press (POST /api/press {id}) removes them and clears the entry", st == 200 and not any(step_of(b["board"], i) for i in new)
                      and not [x for x in b.get("pending_press") or [] if sorted(x.get("ids") or []) == new], st)
                ids1 = {s_["id"] for s_ in srv.board()["board"]["boards"]["after"]["steps"]}
                for txt in ("页面要删的一", "页面要删的二"):
                    srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "add-step", "board": "after", "lane": "L4", "stage": "S4", "after": None,
                                                                                          "fields": {"text": txt, "A": "Tan", "done": "x"}}]})
                two = sorted({s_["id"] for s_ in srv.board()["board"]["boards"]["after"]["steps"]} - ids1)
                st, r = srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "remove", "id": x} for x in two]})
                check("6m2 [13.14 item 1] two removals from the page's own call also wait: 202", st == 202 and len(two) == 2
                      and all(step_of(srv.board()["board"], x) for x in two), (st, r))
                pend = [x for x in srv.board().get("pending_press") or [] if sorted(x.get("ids") or []) == two]
                st, r = srv.req("POST", "/api/press", body={"id": pend[0]["id"] if pend else "none"})
                bb_ = srv.board()["board"]
                check("6m3 [13.22 item 1, F4 must-fix 1] the owner's press removes both steps", st == 200 and pend and not any(step_of(bb_, x) for x in two), (st, r))
                ids2 = {s_["id"] for s_ in srv.board()["board"]["boards"]["after"]["steps"]}
                for txt in ("先删一张", "按了才删"):
                    srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "add-step", "board": "after", "lane": "L4", "stage": "S4", "after": None,
                                                                                          "fields": {"text": txt, "A": "Tan", "done": "x"}}]})
                two = sorted({s_["id"] for s_ in srv.board()["board"]["boards"]["after"]["steps"]} - ids2)
                srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "remove", "id": x} for x in two]})
                pend = [x for x in srv.board().get("pending_press") or [] if sorted(x.get("ids") or []) == two]
                st1, _ = srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "remove", "id": two[0]}]}) if len(two) == 2 else (0, None)
                st, r = srv.req("POST", "/api/press", body={"id": pend[0]["id"] if pend else "none"})
                bb_ = srv.board()
                check("6o [13.30 W2 d] a press whose ids are partly gone removes the rest, drops the entry and says which were already gone",
                      len(two) == 2 and pend and st1 == 200 and st == 200 and not any(step_of(bb_["board"], x) for x in two)
                      and not [x for x in bb_.get("pending_press") or [] if x.get("id") == pend[0]["id"]]
                      and (r or {}).get("gone") == [two[0]] and "already gone: %s" % two[0] in ((r or {}).get("message") or ""), (st1, st, r))
                rev_n = srv.board()["rev"]
                rc, out = run([STUDIO_PY, "apply", "--dir", D, "--rev", str(rev_n), json.dumps([{"op": "set", "id": "T4", "field": "text", "value": "会话改的"}])], env=env)
                check("6n studio.py apply (actor session) lands and prints the new rev", rc == 0 and step_of(srv.board()["board"], "T4")["text"] == "会话改的"
                      and "rev %d" % (rev_n + 1) in out, out[-300:])

            with section("13.18 history across processes"):
                rold = srv.board()["rev"]
                rc, out = run([STUDIO_PY, "apply", "--dir", D, "--rev", str(rold), json.dumps([{"op": "set", "id": "T4", "field": "done", "value": "会话先改"}])], env=env)
                st, r = srv.req("POST", "/api/ops", body={"rev": rold, "ops": [{"op": "set", "id": "T4", "field": "done", "value": "页面后改"}]})
                check("6t [13.18] a session apply (its own process) then the page's edit of the same field from the older rev: 409",
                      rc == 0 and st == 409 and step_of(srv.board()["board"], "T4")["done"] == "会话先改", (out[-150:], st, r))
                hist = load(os.path.join(D, "board.json")).get("history") or []
                check("6u [13.18] the board carries its own history: {rev, actor, fields} per accepted call, the session's last",
                      hist and hist[-1].get("actor") == "session" and "T4.done" in (hist[-1].get("fields") or []) and len(hist) <= 500, hist[-2:])

            with section("7 locks"):
                r0 = srv.board()["rev"]
                rc, out = run([STUDIO_PY, "lock", "--dir", D, "before"], env=env)
                bj = load(os.path.join(D, "board.json"))
                check("7a [13.15] studio.py lock before marks meta.locked.before through the lock op, and rev moves by one",
                      rc == 0 and bj["meta"]["locked"]["before"] is True and bj["rev"] == r0 + 1, out[-200:])
                st, r = srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "lock", "board": "after", "value": True}]})
                check("7a2 [13.15] the page may not send the lock op", st >= 400 and srv.board()["board"]["meta"]["locked"]["after"] is False, (st, r))
                st, r = srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "set", "id": "T1", "field": "text", "value": "x"}]})
                check("7b the page's op on the locked Before: 423 {locked}", st == 423 and isinstance(r, dict) and "locked" in r, (st, r))
                h = md5(os.path.join(D, "board.json"))
                rc, out = run([STUDIO_PY, "apply", "--dir", D, "--rev", str(srv.board()["rev"]), json.dumps([{"op": "move", "id": "T1", "lane": "L2", "stage": "S2", "slot": 0}])], env=env)
                check("7c the session's op on the locked Before is refused and writes nothing", rc != 0 and md5(os.path.join(D, "board.json")) == h, out[-200:])
                st, r = srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "set", "id": "T3", "field": "done", "value": "后面还开着"}]})
                check("7d the After stays open", st == 200, (st, r))
                rc, out = run([STUDIO_PY, "unlock", "--dir", D, "before"], env=env)
                st, r = srv.req("POST", "/api/ops", body={"rev": srv.board()["rev"], "ops": [{"op": "set", "id": "T1", "field": "done", "value": "开了"}]})
                check("7e unlock: the Before takes ops again", rc == 0 and st == 200, (out[-200:], st))

            with section("studio.py verbs"):
                rc, out = run([STUDIO_PY, "tables", "--dir", D], env=env)
                check("V1 studio.py tables writes the note's tables into draft.md", rc == 0 and "| # | Step | R | A | C | I | Done looks like | Read first |" in read(os.path.join(D, "draft.md")), out[-200:])
                rc, out = run([STUDIO_PY, "status", "--dir", D], env=env)
                check("V2 studio.py status exits 0 and says listening", rc == 0 and "listening" in out.lower(), out[-200:])
                pid_before = load(os.path.join(D, ".studio", "studio.json"))["pid"]
                rc, out = run([STUDIO_PY, "start", "--dir", D, "--print-only"], env=env)
                lastl = out.strip().split("\n")[-1]
                check("V3 [O1] start --print-only prints one command for the student's own Terminal and starts nothing",
                      rc == 0 and "server.py" in lastl and D in lastl and load(os.path.join(D, ".studio", "studio.json"))["pid"] == pid_before, lastl)
                senv = dict(env, SOP_STUDIO_STANDIN="1")
                for verb in (["lock", "--dir", D, "after"], ["unlock", "--dir", D, "after"], ["tables", "--dir", D],
                             ["apply", "--dir", D, "--rev", str(srv.board()["rev"]), json.dumps([{"op": "set", "id": "T3", "field": "text", "value": "x"}])],
                             ["stop", "--dir", D]):
                    hb, hd = md5(os.path.join(D, "board.json")), md5(os.path.join(D, "draft.md"))
                    rc, out = run([STUDIO_PY] + verb, env=senv)
                    alive = srv.req("GET", "/api/status")[0] == 200
                    check("V4 [13.7] with SOP_STUDIO_STANDIN=1 studio.py %s is refused and changes nothing" % verb[0],
                          rc != 0 and hb == md5(os.path.join(D, "board.json")) and hd == md5(os.path.join(D, "draft.md")) and alive, out[-200:])
                alias = os.path.join(tmp, "alias-of-live")
                if not os.path.lexists(alias):
                    os.symlink(D, alias)
                sj = load(os.path.join(D, ".studio", "studio.json"))
                rc, out = run([STUDIO_PY, "status", "--dir", alias + "/"], env=env)
                check("V8 [13.30 W2 c] studio.json holds the resolved folder, and status through another spelling of it (a link, a trailing slash) finds the running server",
                      rc == 0 and os.path.realpath(D) in [str(x) for x in sj.values()] and re.search(r"(?i)not running|no studio|stopped", out) is None
                      and str(sj.get("pid")) in out, out[-200:])

            with section("13.22 stale pid"):
                PD = make_folder(os.path.join(tmp, "stale-pid"), fixture_board(os.path.join(FX, "rules", "BASE.vault.json")))
                os.makedirs(os.path.join(PD, ".studio"), exist_ok=True)
                dump(os.path.join(PD, ".studio", "studio.json"), {"port": 1, "pid": os.getpid(), "started": "x", "harness": "claude"})
                rc, out = run([STUDIO_PY, "status", "--dir", PD], env=env)
                check("V6 [13.22 item 5, F4 must-fix 5] a studio.json whose pid is some other live program reads as not running",
                      rc == 0 and re.search(r"(?i)not running|no studio|stopped", out) is not None, out[-200:])
                psrv = Server(PD, env)
                servers.append(psrv)
                rc, last = psrv.start()
                check("V7 [13.22 item 5] and start then starts a server of its own", rc == 0 and psrv.pid != os.getpid() and psrv.req("GET", "/api/status")[0] == 200, last)
                psrv.stop()

            with section("studio.py first start"):
                FD = os.path.join(tmp, "fresh", "Fresh-Process-sop-draft")
                os.makedirs(FD)
                fsrv = Server(FD, env, mode="no-vault")
                servers.append(fsrv)
                rc, last = fsrv.start()
                fb = load(os.path.join(FD, "board.json"))
                check("V5 [13.14 item 7] first start with --mode makes board.json: valid, empty boards, meta.mode from --mode, stage 3, process from the folder name",
                      rc == 0 and not validate(fb, load(SCHEMA)) and fb["meta"]["mode"] == "no-vault" and fb["meta"]["stage"] == 3
                      and fb["meta"]["process"] and fb["meta"]["process"] in "Fresh-Process-sop-draft"
                      and not fb["boards"]["before"]["steps"] and not fb["boards"]["after"]["steps"], (last, validate(fb, load(SCHEMA))[:3], fb.get("meta")))
                fsrv.stop()

            with section("5 queue and listening"):
                quiet(D)
                st, s = srv.req("GET", "/api/status")
                check("5a [13.16 item 4] /api/status: {listening, since, harness, stage, locked, standin}; listening no with no heartbeat",
                      st == 200 and {"listening", "since", "harness", "stage", "locked", "standin"} <= set(s) and s["listening"] == "no", s)
                hb = os.path.join(D, ".studio", "heartbeat")
                write(hb, "")
                os.utime(hb, None)
                check("5b a fresh heartbeat: listening yes", srv.req("GET", "/api/status")[1].get("listening") == "yes")
                old = time.time() - 60
                os.utime(hb, (old, old))
                check("5c a heartbeat 60 s old: listening no", srv.req("GET", "/api/status")[1].get("listening") == "no")
                # 13.22 item 2: busy is its own state
                write(os.path.join(D, ".studio", "busy"), str(time.time()))
                b1 = srv.req("GET", "/api/status")[1].get("listening")
                quiet(D)
                run([STUDIO_PY, "status", "--dir", D], env=env)
                b2 = srv.req("GET", "/api/status")[1].get("listening")
                quiet(D)
                b3 = srv.req("GET", "/api/status")[1].get("listening")
                check("5n [13.22 item 2] listening reads busy with a fresh .studio/busy or session activity under 2 minutes (a studio.py verb), no once both are old",
                      (b1, b2, b3) == ("busy", "busy", "no") and os.path.exists(os.path.join(D, ".studio", "activity")), (b1, b2, b3))
                old_busy = time.time() - 31 * 60
                write(os.path.join(D, ".studio", "busy"), str(old_busy))
                os.utime(os.path.join(D, ".studio", "busy"), (old_busy, old_busy))
                check("5o [13.22 item 2] a busy file over 30 minutes old no longer counts", srv.req("GET", "/api/status")[1].get("listening") == "no")
                quiet(D)
                st, row = srv.req("POST", "/api/inbox", body={"text": "第一句"})
                mid = row.get("id") if isinstance(row, dict) else None
                check("5d POST /api/inbox writes a queued row", st == 200 and mid and row.get("state") == "queued"
                      and os.path.isfile(os.path.join(D, ".studio", "queue", "%s.json" % mid)), row)
                rc, out = run([STUDIO_PY, "inbox", "--dir", D], env=env)
                check("5e studio.py inbox lists it and ends with the reply instruction", mid in out and out.strip().split("\n")[-1].startswith("answer each with studio.py reply"), out[-200:])
                ps = [subprocess.Popen([sys.executable, STUDIO_PY, "wait", "--dir", D, "--seconds", "4"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env) for _ in range(2)]
                outs = [p.communicate(timeout=30)[0] for p in ps]
                got = [o for o in outs if mid in o]
                check("5f two waiters at once: exactly one gets the row; the other says nothing yet", len(got) == 1
                      and any(o.strip().split("\n")[-1] == "nothing yet" for o in outs if mid not in o), outs)
                check("5g the winner's last line says how to answer", got and got[0].strip().split("\n")[-1].startswith("answer it with studio.py reply"), got)
                check("5h a live claim counts as listening (13.7)", srv.req("GET", "/api/status")[1].get("listening") == "yes")
                os.utime(hb, None)
                rc, out = run([STUDIO_PY, "reply", "--dir", D, mid, "第一个回答"], env=env)
                rows = srv.req("GET", "/api/inbox?since=")[1]
                me = next((r for r in rows if r["id"] == mid), {}) if isinstance(rows, list) else {}
                check("5i reply marks it answered by session and says the Studio keeps listening", rc == 0 and me.get("state") == "answered"
                      and me.get("by") == "session" and me.get("reply") == "第一个回答" and out.strip().split("\n")[-1].startswith("the Studio keeps listening"), (out[-200:], me))
                rc, out = run([STUDIO_PY, "reply", "--dir", D, mid, "第二个回答"], env=env)
                rows = srv.req("GET", "/api/inbox?since=")[1]
                me = next((r for r in rows if r["id"] == mid), {})
                chat = [json.loads(l) for l in read(os.path.join(D, ".studio", "chat.jsonl")).splitlines() if l.strip()]
                check("5j a reply answers once: the second changes nothing, chat.jsonl holds one session reply",
                      me.get("reply") == "第一个回答" and sum(1 for c in chat if c.get("id") == mid and c.get("by") == "session") == 1, (me, chat[-3:]))
                lasts = []
                for fresh in (True, False):
                    st, row = srv.req("POST", "/api/inbox", body={"text": "心跳%s" % ("新" if fresh else "旧")})
                    if fresh:
                        os.utime(hb, None)
                    else:
                        old = time.time() - 60
                        os.utime(hb, (old, old))
                    rc, out = run([STUDIO_PY, "reply", "--dir", D, row["id"], "好"], env=env)
                    lasts.append(out.strip().split("\n")[-1] if out.strip() else "")
                check("5p [13.30 W2 e] reply's last line follows the heartbeat: fresh, the Studio keeps listening; stale, saved until the owner types",
                      lasts == ["the Studio keeps listening after this turn", "saved; the session picks up page messages when the owner types"], lasts)
                quiet(D)

            # the Stop hook -------------------------------------------------------------------------
            henv = dict(env, SOP_STUDIO_LISTEN_SECONDS="4")
            vault_top = os.path.dirname(live_root)

            def queue(text):
                return srv.req("POST", "/api/inbox", body={"text": text})[1]["id"]

            def answer(i):
                run([STUDIO_PY, "reply", "--dir", D, i, "收到"], env=env)

            with section("H stop hook guards"):
                q1 = queue("守卫测试")
                rc, out, el = hook(vault_top, dict(henv, SOP_STUDIO_STANDIN="1"))
                check("H1 [6.3] SOP_STUDIO_STANDIN=1: exit 0, no output, at once; the row stays queued",
                      rc == 0 and out == "" and el < 3 and os.path.isfile(os.path.join(D, ".studio", "queue", "%s.json" % q1)), (rc, out, el))
                empty_dir = os.path.join(tmp, "nothing-here")
                os.makedirs(empty_dir, exist_ok=True)
                rc, out, el = hook(empty_dir, henv)
                check("H2 no .studio/studio.json under cwd: exit 0, no output, at once", rc == 0 and out == "" and el < 3, (rc, out, el))
                rc, out, el = hook(tmp, henv)
                check("H3 [13.7] three levels down is not searched: exit 0, no output, at once", rc == 0 and out == "" and el < 3, (rc, out, el))
                dead = subprocess.Popen([sys.executable, "-c", "pass"])
                dead.wait()
                fk = make_folder(os.path.join(tmp, "dead-pid"), fixture_board(os.path.join(FX, "rules", "BASE.vault.json")))
                os.makedirs(os.path.join(fk, ".studio", "queue"), exist_ok=True)
                dump(os.path.join(fk, ".studio", "studio.json"), {"port": 1, "pid": dead.pid, "started": "x", "harness": "claude"})
                rc, out, el = hook(fk, henv)
                check("H4 the server's pid is dead: exit 0, no output, at once", rc == 0 and out == "" and el < 3, (rc, out, el))
                s7 = make_folder(os.path.join(tmp, "stage-7"), fixture_board(os.path.join(FX, "rules", "BASE.vault.json")), stage=7)
                os.makedirs(os.path.join(s7, ".studio", "queue"), exist_ok=True)
                dump(os.path.join(s7, ".studio", "studio.json"), {"port": 1, "pid": os.getpid(), "started": "x", "harness": "claude"})
                rc, out, el = hook(s7, henv)
                check("H5 the folder's stage is 7: exit 0, no output, at once", rc == 0 and out == "" and el < 3, (rc, out, el))

            with section("H stop hook delivery"):
                for label, cwd in (("cwd is the working folder", D), ("one level down (cwd/*-sop-draft/)", live_root),
                                   ("two levels down (cwd/*/*-sop-draft/, the vault's Inbox)", vault_top)):
                    i = q1 if label.startswith("cwd is") else queue("层级 " + label)
                    rc, out, el = hook(cwd, henv)
                    check("H6 [13.7] found when %s: one row delivered" % label, rc == 0 and block_id(out) == i, (out[:200], el))
                    if block_id(out):
                        answer(block_id(out))
                i = queue("看形状")
                rc, out, el = hook(D, henv)
                d = json.loads(out) if out.startswith("{") else {}
                reason = d.get("reason", "")
                hhmm = r"\d{2}:\d{2}"
                shape = (d.get("decision") == "block"
                         and re.search(r"^SOP Studio page message %s, sent by the owner from the Studio page at %s\. This is not an error; the page reaches this session through the Stop hook\.$" % (re.escape(i), hhmm), reason, re.M)
                         and '\nThe owner wrote: "看形状"\n' in reason
                         and re.search(r'Answer it with: python3 "?\S*studio/studio\.py"? reply --dir "?(?:%s|%s)"? %s "<your answer>"\. If the owner also typed to you directly, answer both, and still reply to %s\.' % (re.escape(D), re.escape(os.path.realpath(D)), re.escape(i), re.escape(i)), reason))
                check("H7 [6.3] block reason: the three lines, word for word", bool(shape), reason)
                check("H8 the delivered row is claimed by atomic rename", os.path.isfile(os.path.join(D, ".studio", "queue", "%s.claimed.json" % i)))
                answer(i)
                long_text = "长" * 1499 + "尾" + "多" * 500
                i = queue(long_text)
                rc, out, el = hook(D, henv)
                reason = json.loads(out).get("reason", "") if out.startswith("{") else ""
                check("H9 a long message: the first 1,500 characters, then 'the rest: studio.py inbox <id>'",
                      ("长" * 1499 + "尾") in reason and "多" not in reason and "the rest: studio.py inbox %s" % i in reason, reason[-200:])
                answer(i)
                a, b_ = queue("一样的话"), queue("一样的话")
                r1 = hook(D, henv)[1]
                answer(block_id(r1) or a)
                r2 = hook(D, henv)[1]
                answer(block_id(r2) or b_)
                check("H10 never the same reason twice, even for the same words", r1 and r2 and r1 != r2 and {block_id(r1), block_id(r2)} == {a, b_}, (r1[:80], r2[:80]))
                # a row that arrives while the hook waits is delivered; the hook keeps the heartbeat while it waits
                p = subprocess.Popen([sys.executable, HOOK], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                     env=dict(env, SOP_STUDIO_LISTEN_SECONDS="10"))
                p.stdin.write(json.dumps({"cwd": D, "stop_hook_active": False, "hook_event_name": "Stop", "session_id": "accept"}))
                p.stdin.close()
                time.sleep(2.5)
                hb_age = time.time() - os.stat(os.path.join(D, ".studio", "heartbeat")).st_mtime
                lst = srv.req("GET", "/api/status")[1].get("listening")
                check("H11 [6.3] while the hook waits it writes the heartbeat every 2 s, and the page reads listening yes", hb_age < 3 and lst == "yes", (hb_age, lst))
                i = queue("等的时候来的")
                out = p.stdout.read().strip()
                p.wait(timeout=20)
                check("H12 a row that arrives while the hook waits is delivered", block_id(out) == i, out[:200])
                answer(i)
                rc, out, el = hook(D, dict(env, SOP_STUDIO_LISTEN_SECONDS="3"), timeout=60)
                check("H13 [O3] nothing comes: the hook waits SOP_STUDIO_LISTEN_SECONDS (900 by default), prints {} and exits 0",
                      rc == 0 and out == "{}" and 2.5 <= el < 12, (rc, out, el))

            with section("H strikes and ceiling"):
                lj = os.path.join(D, ".studio", "listen.json")
                a = queue("strike 一")
                ra = hook(D, henv)[1]
                b_ = queue("strike 二")
                rb = hook(D, henv)[1]
                c = queue("strike 三")
                rc, rc_out, el = hook(D, henv)
                st_ = load(lj)
                check("H14 [6.3] strikes: a delivered message left unanswered twice: the third Stop exits clean and leaves the next row queued",
                      block_id(ra) == a and block_id(rb) == b_ and block_id(rc_out) is None and el < 3 and st_.get("strikes", 0) >= 2
                      and os.path.isfile(os.path.join(D, ".studio", "queue", "%s.json" % c)), (rc_out[:100], st_))
                old = time.time() - 60
                os.utime(os.path.join(D, ".studio", "heartbeat"), (old, old))
                check("H15 [13.17 item 6] after the strike-out, listening stays yes while the unanswered claims' lease is live",
                      srv.req("GET", "/api/status")[1].get("listening") == "yes")
                answer(a)
                answer(b_)
                rd = hook(D, henv)[1]
                check("H16 an answered delivery resets the strikes: the next Stop delivers again, strikes 0",
                      block_id(rd) == c and load(lj).get("strikes") == 0, (rd[:100], load(lj)))
                answer(c)
                delivered = 0
                for k in range(31):
                    i = queue("链 %d" % k)
                    out = hook(D, henv, active=(k > 0))[1]
                    if block_id(out) == i:
                        delivered += 1
                        answer(i)
                    else:
                        break
                check("H17 [6.3] the ceiling: 30 deliveries in one chain, then one clean exit", delivered == 30 and load(lj).get("chain") == 30, (delivered, load(lj)))
                out = hook(D, henv, active=False)[1]
                check("H18 a person's own typed turn (stop_hook_active false) resets the chain and delivers", block_id(out) is not None and load(lj).get("chain") == 1, (out[:100], load(lj)))
                if block_id(out):
                    answer(block_id(out))

            with section("S stand-in"):
                hb = os.path.join(D, ".studio", "heartbeat")
                st, r = srv.req("POST", "/api/standin", body={"on": True})
                check("S1 POST /api/standin {on: true}: {on: true}, kept in .studio/standin", st == 200 and r.get("on") is True and os.path.exists(os.path.join(D, ".studio", "standin")), (st, r))
                dump(reply_spec, {"reply": "代答: 已改好第一步的字", "ops": [{"op": "set", "id": "T3", "field": "text", "value": "代班改的字"},
                                                                     {"op": "remove", "id": "T4"}]})
                i = queue("帮我改第一步的字")
                end = time.time() + 4
                while time.time() < end:
                    os.utime(hb, None)
                    time.sleep(0.5)
                check("S2 [13.7] while the heartbeat is fresh the stand-in does not start", not os.path.exists(probe_file)
                      and os.path.isfile(os.path.join(D, ".studio", "queue", "%s.json" % i)))
                old = time.time() - 120
                os.utime(hb, (old, old))
                # 13.22 item 2: while the session is busy the stand-in does not start either (F4 must-fix 2)
                write(os.path.join(D, ".studio", "busy"), str(time.time()))
                time.sleep(4)
                lst = srv.req("GET", "/api/status")[1].get("listening")
                check("S2b [13.22 item 2] stale heartbeat but the session busy: listening busy, the stand-in does not start",
                      lst == "busy" and not os.path.exists(probe_file) and os.path.isfile(os.path.join(D, ".studio", "queue", "%s.json" % i)), lst)
                quiet(D)
                row = wait_until(lambda: next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i and x["state"] == "answered"), None), 40)
                probe = [json.loads(l) for l in read(probe_file).splitlines()] if os.path.exists(probe_file) else []
                check("S3 [6.5] stale heartbeat, stand-in on: the row is answered, marked by standin, with the stand-in's reply",
                      row and row.get("by") == "standin" and "代答" in (row.get("reply") or ""), row)
                check("S4 [6.5] the stand-in ran in the working folder with SOP_STUDIO_STANDIN=1", probe and probe[-1]["standin_env"] == "1"
                      and os.path.realpath(probe[-1]["cwd"]) == os.path.realpath(D), probe[-1:])
                b = srv.board()["board"]
                check("S5 [U48] its set landed and its remove was refused (T4 still there), the refusal named in its reply",
                      step_of(b, "T3")["text"] == "代班改的字" and step_of(b, "T4") is not None and "refused" in ((row or {}).get("reply") or "").lower(), (row or {}).get("reply"))
                rc, out = run([STUDIO_PY, "reply", "--dir", D, i, "会话补一句"], env=env)
                chat = [json.loads(l) for l in read(os.path.join(D, ".studio", "chat.jsonl")).splitlines() if l.strip()]
                me = next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i), {})
                check("S5b [13.22 item 7] the session's reply to a message the stand-in already answered is appended to the chat; the row keeps the stand-in's answer",
                      any(c.get("id") == i and c.get("by") == "session" and c.get("text") == "会话补一句" for c in chat) and me.get("by") == "standin", (out[-150:], me))
                dump(reply_spec, {"reply": "代答: 没改", "ops": [], "tamper": True})
                quiet(D)
                i = queue("再来一句")
                row = wait_until(lambda: next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i and x["state"] == "answered"), None), 40)
                bt = read(os.path.join(D, "board.json"))
                said = "restor" in ((row or {}).get("reply") or "").lower() or "restor" in read(os.path.join(D, ".studio", "chat.jsonl")).lower()
                check("S6 [6.5, 13.7] the stand-in wrote board.json behind the server's back: the server restores it and says so",
                      row and "TAMPERED-BY-FAKE-STANDIN" not in bt and _parses(bt) and said, (row, said))
                # 13.22 item 2: a stand-in run that overlaps session work keeps the session's door stage and printed tables
                dump(reply_spec, {"reply": "代答: 慢慢来", "ops": [], "sleep": 5})
                quiet(D)
                os.utime(hb, (old, old))
                n0 = len(read(probe_file).splitlines())
                i = queue("慢的一句")
                started = wait_until(lambda: len(read(probe_file).splitlines()) > n0, 30)
                door = os.path.join(D, "_Draft-State.md")
                write(door, "---\nstage: 4\n---\n\n# Draft state\n\nThe session moved on to stage 4 while the stand-in ran.\n")
                rc, out = run([STUDIO_PY, "tables", "--dir", D], env=env)
                door_s, draft_s = read(door), read(os.path.join(D, "draft.md"))
                row = wait_until(lambda: next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i and x["state"] == "answered"), None), 40)
                check("S8 [13.22 item 2, F4 must-fix 2] session work during a stand-in run: the door's stage and the printed tables survive the run",
                      started and row and read(door) == door_s and read(os.path.join(D, "draft.md")) == draft_s
                      and "stage: 4" in read(door) and "| # | Step |" in read(os.path.join(D, "draft.md")), (started, row, out[-150:]))
                quiet(D)
                st, r = srv.req("POST", "/api/standin", body={"on": False})
                n_probe = len(read(probe_file).splitlines())
                quiet(D)
                i = queue("关了以后")
                time.sleep(5)
                check("S7 stand-in off: a queued row with a stale heartbeat waits for the session", len(read(probe_file).splitlines()) == n_probe
                      and os.path.isfile(os.path.join(D, ".studio", "queue", "%s.json" % i)))
                answer(i)
                # 13.30 W2 (b): a failed stand-in leaves standin_error on the row and is not tried again until the toggle is pressed again
                dump(reply_spec, {"reply": "不会出现", "ops": [], "fail": True})
                quiet(D)
                old = time.time() - 120
                os.utime(hb, (old, old))
                n0 = len(read(probe_file).splitlines())
                srv.req("POST", "/api/standin", body={"on": True})
                i = queue("代班会失败的一句")
                row = wait_until(lambda: next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i and x.get("standin_error")), None), 40)
                check("S9 [13.30 W2 b] a failed stand-in run: the row is queued again with standin_error, returned by /api/inbox",
                      row and row.get("state") == "queued" and len(read(probe_file).splitlines()) == n0 + 1, row)
                time.sleep(6)
                row2 = next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i), {})
                check("S10 [13.30 W2 b] the failed row is not offered to the stand-in again on its own", len(read(probe_file).splitlines()) == n0 + 1
                      and row2.get("state") == "queued" and row2.get("standin_error"), row2)
                dump(reply_spec, {"reply": "代答: 第二次好了", "ops": []})
                srv.req("POST", "/api/standin", body={"on": True})
                row3 = wait_until(lambda: next((x for x in srv.req("GET", "/api/inbox?since=")[1] if x["id"] == i and x["state"] == "answered"), None), 40)
                check("S11 [13.30 W2 b] the owner presses the toggle again: the row is offered once more and answered",
                      row3 and row3.get("by") == "standin" and not row3.get("standin_error"), row3)
                srv.req("POST", "/api/standin", body={"on": False})
                quiet(D)

        # 5. a claim's lease, on its own server -------------------------------------------------------
        with section("5 lease"):
            LD = make_folder(os.path.join(tmp, "lease"), fixture_board(os.path.join(FX, "rules", "BASE.vault.json")))
            lsrv = Server(LD, dict(env, SOP_STUDIO_LEASE_SECONDS="2"))
            servers.append(lsrv)
            lsrv.start()
            i = lsrv.req("POST", "/api/inbox", body={"text": "认领了不回"})[1]["id"]
            rc, out = run([STUDIO_PY, "wait", "--dir", LD, "--seconds", "3"], env=lsrv.env)
            claimed = i in out
            time.sleep(4)
            rows = lsrv.req("GET", "/api/inbox?since=")[1]
            me = next((r for r in rows if r["id"] == i), {})
            check("5k [13.6] a claim with no activity past its lease returns to queued", claimed and me.get("state") == "queued", (out[-100:], me))
            rc, out = run([STUDIO_PY, "wait", "--dir", LD, "--seconds", "3"], env=lsrv.env)
            check("5l and the next waiter gets it", i in out, out[-100:])
            old = time.time() - 60
            os.utime(os.path.join(LD, ".studio", "heartbeat"), (old, old))
            quiet(LD)
            yes = lsrv.req("GET", "/api/status")[1].get("listening")
            time.sleep(3.5)
            os.utime(os.path.join(LD, ".studio", "heartbeat"), (old, old))
            quiet(LD)
            no = lsrv.req("GET", "/api/status")[1].get("listening")
            check("5m [13.17 item 6] with a stale heartbeat, listening is yes while the claim's lease is live and no once it lapses", (yes, no) == ("yes", "no"), (yes, no))
            lsrv.stop()

        # 13.30 W2 (a): the Codex stand-in, on a server of its own started as Codex's owner would
        with section("13.30 codex stand-in"):
            XD = make_folder(os.path.join(tmp, "codex"), fixture_board(os.path.join(FX, "rules", "BASE.vault.json")))
            os.makedirs(os.path.join(XD, ".studio"), exist_ok=True)
            xprobe, xspec = os.path.join(tmp, "codex-probe.jsonl"), os.path.join(tmp, "codex-reply.json")
            dump(xspec, {"reply": "codex 代答", "ops": []})
            xenv = dict(env, FAKE_STANDIN_PROBE=xprobe, FAKE_STANDIN_REPLY=xspec)
            with open(os.path.join(tmp, "codex-server.log"), "w") as xlog:
                xp = subprocess.Popen([sys.executable, SERVER_PY, "--dir", XD, "--harness", "codex", "--port", str(free_port())],
                                      env=xenv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=xlog, cwd=XD, start_new_session=True)
            chrome_procs.append(xp)
            sjp = os.path.join(XD, ".studio", "studio.json")
            info = wait_until(lambda: os.path.isfile(sjp) and _parses(read(sjp)) and load(sjp).get("pid") == xp.pid and load(sjp), 15)
            xrow = None
            if info:
                xs = Server(XD, xenv)
                xs.port, xs.pid = int(info["port"]), int(info["pid"])
                xs.key = read(os.path.join(XD, ".studio", "key")).strip()
                servers.append(xs)
                quiet(XD)
                xs.req("POST", "/api/standin", body={"on": True})
                xi = xs.req("POST", "/api/inbox", body={"text": "codex 代班"})[1]["id"]
                xrow = wait_until(lambda: next((x for x in xs.req("GET", "/api/inbox?since=")[1] if x["id"] == xi and x["state"] == "answered"), None), 40)
            xargv = [json.loads(l_)["argv"] for l_ in read(xprobe).splitlines()] if os.path.exists(xprobe) else []
            check("X1 [13.30 W2 a, R6 F1] the Codex stand-in runs `codex exec` with --skip-git-repo-check, and its answer lands",
                  xargv and xargv[-1][:1] == ["exec"] and "--skip-git-repo-check" in xargv[-1] and xrow and xrow.get("by") == "standin"
                  and "codex 代答" in (xrow.get("reply") or ""), (info, xargv[-1:], xrow))

        # 8. no vault --------------------------------------------------------------------------------
        with section("8 no vault"):
            ND = make_folder(os.path.join(tmp, "nv-live"), fixture_board(os.path.join(FX, "rules", "BASE.no-vault.json")))
            nsrv = Server(ND, env)
            servers.append(nsrv)
            nsrv.start()
            st, page = nsrv.req("GET", "/?key=%s" % nsrv.key, key=None)
            check("8a [Plan 7.4 item 8] the page source served for a no-vault board has no Session, bot, Lark, Data Hub, Watcher, Pipe",
                  st == 200 and not vault_leaks(page), vault_leaks(page) if isinstance(page, str) else st)
            nsrv.stop()

        # 9. platforms -------------------------------------------------------------------------------
        with section("9 platforms"):
            plats = load(PLATFORMS)
            plats = plats if isinstance(plats, list) else plats.get("entries", [])
            keys = {"name", "aliases", "kind", "read", "write", "fits", "needs", "never", "owner_hears", "terms", "sources", "status", "checked", "product_note"}
            bad = [e.get("name") for e in plats if set(e) != keys]
            check("9a every entry has exactly the fields of Plan 3.1", not bad, bad)
            closed = [e["name"] for e in plats if e["kind"] not in ("channel", "accounting", "shop", "bank", "payment", "crm", "workspace", "generic")
                      or e["status"] not in ("checked", "snippet", "unverified") or not set(e["fits"]) <= {"Watcher", "Pipe"}
                      or not re.fullmatch(r"never|unverified|official-api: .+", e["write"])]
            check("9b closed values: kind, status, fits, write", not closed, closed)
            today = datetime.date.today()
            stale = [e["name"] for e in plats if e["status"] == "checked"
                     and (today - datetime.date.fromisoformat(e["checked"])).days > 180]
            check("9c every `checked` entry was checked within 180 days", not stale, stale)
            unsourced = [e["name"] for e in plats if e["status"] == "checked" and e["kind"] != "generic" and not e["sources"]]
            check("9d every `checked` entry has a source, generic ones exempt (13.12)", not unsourced, unsourced)
            gen = [e for e in plats if e["kind"] == "generic"]
            check("9e the three generic entries are there and `checked` (13.12)", len(gen) == 3 and all(e["status"] == "checked" for e in gen), [e["name"] for e in gen])
            check("9f every other entry is `snippet` or `checked`, never shipped as `unverified`",
                  all(e["status"] in ("snippet", "checked") for e in plats), [e["name"] for e in plats if e["status"] == "unverified"])
            rc, out = run([SOPBOARD, "platform", "Zz Unknown Books"])
            check("9g an unknown name prints the fallback and the three vendor questions (API, export, terms)",
                  rc == 0 and re.search(r"(?i)not in my list", out) and re.search(r"(?i)\bAPI\b", out) and re.search(r"(?i)export", out) and re.search(r"(?i)terms", out), out[-300:])
            wa, _ = platform_names()
            rc, out = run([SOPBOARD, "platform", "WhatsApp"])
            check("9h a known alias prints its entry", rc == 0 and wa in out, out[-200:])

        # 10. build pack -----------------------------------------------------------------------------
        PACKS = ["Changes that need no machine", "Vendor questions", "Connect Lark", "Tables", "Pipes", "Watchers", "Gate bots", "Walk it again"]

        def heads(text):
            return [ln for ln in text.split("\n") if ln.startswith("#")]
        with section("10 build pack"):
            vb = os.path.join(tmp, "bp-vault")
            shutil.copytree(MAIN_VAULT, vb)
            note = os.path.join(vb, SOP_REL, NOTE + ".md")
            bp = os.path.join(vb, SOP_REL, NOTE, "Build-Pack.md")
            rc, out = run([SOPBOARD, "buildpack", note, "--vault", vb])
            one = read(bp) if os.path.exists(bp) else ""
            run([SOPBOARD, "buildpack", note, "--vault", vb])
            check("10a buildpack writes <sop_home>/<Process-Name>/Build-Pack.md; printed twice is identical", rc == 0 and one and read(bp) == one, out[-300:])
            pos = [next((k for k, h in enumerate(heads(one)) if p.lower() in h.lower()), None) for p in PACKS]
            found = [p for p in pos if p is not None]
            check("10b the packs are in dependency order, pack 0 first and pack 7 last", pos[0] is not None and pos[7] is not None and found == sorted(found), list(zip(PACKS, pos)))
            write(note, read(note).replace("| Invoice | [[会计软件]] | api |", "| Invoice | [[会计软件]] | unknown |"))
            run([SOPBOARD, "buildpack", note, "--vault", vb])
            t = read(bp)
            h = heads(t)
            k1 = next((t.index(x) for x in h if "vendor questions" in x.lower()), -1)
            k2 = next((t.index(x) for x in h if "connect lark" in x.lower()), len(t))
            check("10c a record with route unknown lands in pack 1 with the vendor questions", k1 >= 0 and "Invoice" in t[k1:k2] and re.search(r"(?i)\bAPI\b", t[k1:k2]), t[k1:k1 + 300])
            nd = os.path.join(tmp, "bp-nv")
            nnote = os.path.join(nd, NOTE + ".md")
            write(nnote, read(NV_NOTE))
            rc, out = run([SOPBOARD, "buildpack", nnote])
            nbp = os.path.join(nd, NOTE, "Build-Pack.md")
            t = read(nbp) if os.path.exists(nbp) else ""
            check("10d no vault: pack 0 only, and no machine word", rc == 0 and t and not vault_leaks(t)
                  and not any(p.lower() in hd.lower() for p in PACKS[1:] for hd in heads(t)), (out[-200:], vault_leaks(t)))

        # render into the read-only page (check map KEEP-RETARGET and CHANGE rows) --------------------
        rv = os.path.join(tmp, "render-vault")
        shutil.copytree(MAIN_VAULT, rv)
        rnote = os.path.join(rv, SOP_REL, NOTE + ".md")
        rmap = os.path.join(rv, SOP_REL, NOTE, "flow.html")
        rboard = os.path.join(rv, SOP_REL, NOTE, "board.json")
        rendered = False
        with section("R render"):
            old_bytes = open(rmap, "rb").read()
            dump(rboard, boards["main"])
            rc, out = run([SOPFLOW, "render", rnote, rmap, "--vault", rv, "--date", DATE])
            check("R0 [13.17 item 5, J3] render onto an old map leaves it alone and exits non-zero, saying to convert on the owner's yes",
                  rc != 0 and "old map: convert with --convert on the owner's yes" in out and open(rmap, "rb").read() == old_bytes
                  and not os.path.exists(os.path.join(os.path.dirname(rmap), "flow.old.html")), out[-300:])
            rc, out = run([SOPFLOW, "render", rnote, rmap, "--vault", rv, "--date", DATE, "--convert"])
            oldp = os.path.join(os.path.dirname(rmap), "flow.old.html")
            check("R0b [13.17 item 5] with --convert it writes the new page and keeps the old one as flow.old.html, byte for byte",
                  rc == 0 and 'id="studio-data"' in read(rmap) and os.path.exists(oldp) and open(oldp, "rb").read() == old_bytes, out[-300:])
            rc, out = run([SOPFLOW, "render", rnote, rmap, "--vault", rv, "--date", DATE])
            check("R1 [SF-025, 13.17 item 5] render onto a new page overwrites it: exit 0, no MAP line", rc == 0 and "MAP" not in out and os.path.isfile(rmap), out[-300:])
            page1 = read(rmap)
            data = _block(page1)
            check("R2 [8] the page carries one studio-data block, mode read-only, board and printed", data is not None and data.get("mode") == "read-only"
                  and "board" in data and "printed" in data and page1.count('id="studio-data"') == 1)
            check("R2b [13.16 item 2] the data block sits immediately before <script id=\"studio-page\">",
                  re.search(r'<script type="application/json" id="studio-data">.*?</script>\s*<script id="studio-page">', page1, re.S) is not None)
            b, pr = data["board"], data["printed"]
            rendered = True
            check("R3 [SF-027] the block holds 9 Before steps, 9 After steps, 5 records, 3 machines",
                  len(b["boards"]["before"]["steps"]) == 9 and len(b["boards"]["after"]["steps"]) == 9 and len(b["records"]) == 5 and len(pr.get("machines", [])) == 3,
                  (len(b["boards"]["before"]["steps"]), len(b["boards"]["after"]["steps"]), len(b["records"]), len(pr.get("machines", []))))
            check("R4 [8, 13.5, 13.16 item 1] printed carries findings, machines, built, landed, landed_count, master_table, status",
                  {"findings", "machines", "built", "landed", "landed_count", "master_table", "status"} <= set(pr), sorted(pr))
            check("R5 [SF-002, 12.5] the filed page's findings hold no floor and no warn", not blocking(pr.get("findings", [])), [(x["rule"], x["target"]) for x in blocking(pr.get("findings", []))])
            landed = pr.get("landed") or {}
            av = [landed.get(st_["id"]) for st_ in b["boards"]["after"]["steps"]]
            bv = [landed.get(st_["id"]) for st_ in b["boards"]["before"]["steps"]]
            legal = lambda v: v in ("same", "changes") or re.fullmatch(r"waiting (machine:\d+|session:.+)", str(v))  # noqa: E731
            check("R6 [SF-009, 13.16 item 1] landed is keyed by step id on both boards: 3 After steps same, every value legal",
                  av.count("same") == 3 and all(legal(v) for v in av + bv), (av, bv))
            check("R6b [SF-034] the Before reads 6 steps that change in the After", bv.count("changes") == 6, bv)
            check("R6c [SF-039, 13.16 item 1] landed_count is \"3 of 9\"", pr.get("landed_count") == "3 of 9", pr.get("landed_count"))
            check("R7 [8] the status line is one of the two legal values",
                  re.fullmatch(r"DRAFT · \d{4}-\d{2}-\d{2}|Final · the canonical SOP is the md next door: %s\.md" % re.escape(NOTE), str(pr.get("status"))), pr.get("status"))
            bt = pr.get("built") or {}
            check("R8 [SF-008, 13.16 item 1] with no registry every machine reads as not built: built {text: ...0 of 3..., date}",
                  isinstance(bt, dict) and "0 of 3" in str(bt.get("text")) and "date" in bt, bt)
            check("R8b [13.16 item 1] every machine carries its steps and records", all({"steps", "records"} <= set(m_) for m_ in pr.get("machines", [])), pr.get("machines"))
            mt = pr.get("master_table") or {}
            keys_ = lambda rows: sorted(set().union(*[set(r_) for r_ in rows])) if rows else []  # noqa: E731
            check("R8c [SF-040, 13.16 item 1] master_table has 9 Before rows (each with who and what it becomes) and 9 After rows (each with who, hand, tag, unbuilt)",
                  len(mt.get("before", [])) == 9 and len(mt.get("after", [])) == 9
                  and all({"who", "after"} <= set(r_) for r_ in mt.get("before", []))
                  and all({"who", "hand", "tag", "unbuilt"} <= set(r_) for r_ in mt.get("after", [])), (keys_(mt.get("before", [])), keys_(mt.get("after", []))))
            run([SOPFLOW, "render", rnote, rmap, "--vault", rv, "--date", DATE])
            check("R9 [SF-028] rendering twice gives the same file", read(rmap) == page1)
            idx = read(INDEX)
            norm = lambda t: re.sub(r"\s+", " ", t).strip()  # noqa: E731
            page_code = re.sub(r'<script type="application/json" id="studio-data">.*?</script>', "", page1, flags=re.S)
            idx_code = strip_live(idx)
            check("R10 [SF-026, SF-030, 12.7, 13.16, 13.27] outside its data block the page is studio/index.html less its /*live*/ blocks and data-shape=\"live\" elements (whitespace at the cuts aside)",
                  "/*live*/" in idx and "/*live*/" not in page1 and not re.search(r'<[^<>]*\bdata-shape="live"', page_code) and norm(page_code) == norm(idx_code))
            net = (re.findall(r'(?:src|href)\s*=\s*["\'](?:https?:)?//', page1) + re.findall(r"@import|https?://(?!www\.w3\.org/)[\w.-]+\.[a-z]{2,}", page_code)
                   + re.findall(r"\bfetch\(|XMLHttpRequest|EventSource|WebSocket|sendBeacon", page_code))
            check("R11 [SF-032, 13.16 item 3] the filed page makes no network call: no remote src, href, import or URL, no fetch", not net, net[:5])
            check("R12 [SF-110, 12.8] a vault page keeps its vault parts (the markers are there)", "/*vault*/" in page1 and 'data-shape="vault"' in page1)
            check("R13 [J3, 12.4] the old map is told apart: the new page has no old sop-data block", 'id="sop-data"' not in page1)
        if rendered:
            with section("R layout findings"):
                def render_with(bd, label):
                    d = os.path.join(tmp, "layout", label)
                    shutil.copytree(MAIN_VAULT, d)
                    os.remove(os.path.join(d, SOP_REL, NOTE, "flow.html"))
                    dump(os.path.join(d, SOP_REL, NOTE, "board.json"), bd)
                    rc_, out_ = run([SOPFLOW, "render", os.path.join(d, SOP_REL, NOTE + ".md"), os.path.join(d, SOP_REL, NOTE, "flow.html"), "--vault", d, "--date", DATE])
                    pg = os.path.join(d, SOP_REL, NOTE, "flow.html")
                    return rc_, out_, (_block(read(pg)) if os.path.exists(pg) else None)
                f0 = [x for x in pr["findings"] if x["rule"] in LAYOUT_IDS]
                check("R14 the board.json that matches the note gives no layout finding", not f0, f0)
                for label, which, n, text in (("an After step", "after", 8, "对银行户口, 在会计软件把收到的款记到对应的 invoice"),
                                              ("a Before step", "before", 3, "问 Mei 今天要送哪几单, 照单捡货装车")):
                    bd = copy.deepcopy(boards["main"])
                    gone = bd["boards"][which]["steps"][n - 1]["id"]
                    _drop_step(bd, which, gone)
                    rc, out, dd = render_with(bd, "cut-%s-%d" % (which, n))
                    fl = dd["printed"]["findings"] if dd else []
                    auto = [x for x in fl if x["rule"] == "LAYOUT-AUTO-PLACED"]
                    placed = step_of(dd["board"], auto[0]["target"]) if dd and auto else None
                    check("R15 [SF-029, 12.3, 13.2] %s with no card in board.json: render exits 0 and places it, one note LAYOUT-AUTO-PLACED naming it" % label,
                          rc == 0 and len(auto) == 1 and auto[0]["severity"] == "note" and placed and placed["text"] == text
                          and len(dd["board"]["boards"][which]["steps"]) == 9, (out[-200:], auto))
                    check("R16 [SF-029, 12.5, 13.2] and nothing else: no floor, no warn, no LINK-ORPHAN or LINK-DEAD-END",
                          dd and not blocking(fl) and not ({x["rule"] for x in fl} & {"LINK-ORPHAN", "LINK-DEAD-END"}), [(x["rule"], x["target"]) for x in fl])
                bd = copy.deepcopy(boards["main"])
                for s in list(bd["boards"]["after"]["steps"]):
                    _drop_step(bd, "after", s["id"])
                rc, out, dd = render_with(bd, "no-after")
                auto = [x for x in (dd["printed"]["findings"] if dd else []) if x["rule"] == "LAYOUT-AUTO-PLACED"]
                check("R17 [SF-029] an After board with no cards: all 9 After steps placed, one LAYOUT-AUTO-PLACED each", rc == 0 and len(auto) == 9, (out[-200:], len(auto)))
                bd = copy.deepcopy(boards["main"])
                bd["hi"]["T"] += 1
                stale_id = "T%d" % bd["hi"]["T"]
                extra = copy.deepcopy(bd["boards"]["after"]["steps"][3])
                extra.update(id=stale_id, text="一张已经不在笔记里的卡", menu_action="accounting.create-invoice")
                bd["boards"]["after"]["steps"].append(extra)
                bd["boards"]["after"]["layout"]["slot"][stale_id] = 3
                rc, out, dd = render_with(bd, "stale")
                fl = dd["printed"]["findings"] if dd else []
                drop = [x for x in fl if x["rule"] == "LAYOUT-STALE-DROPPED"]
                check("R18 [ST6-011, ST6-032, 13.2] a card that matches no step is dropped, one note LAYOUT-STALE-DROPPED naming it",
                      rc == 0 and len(drop) == 1 and drop[0]["target"] == stale_id and drop[0]["severity"] == "note" and dd and step_of(dd["board"], stale_id) is None, (out[-200:], drop))
                check("R18b [13.22 item 7] the dropped card carried a board-only field: a note names menu_action",
                      any("menu_action" in (x.get("en") or "") and x.get("severity") == "note" for x in fl), [(x["rule"], x.get("en", "")[:80]) for x in fl if x["severity"] == "note"][:6])
                bd = copy.deepcopy(boards["main"])
                s8 = bd["boards"]["after"]["steps"][7]
                s8["text"] = "对银行户口 (旧的说法)"
                rc, out, dd = render_with(bd, "renamed-8")
                fl = dd["printed"]["findings"] if dd else []
                lay = [x for x in fl if x["rule"] in LAYOUT_IDS]
                kept = dd and step_of(dd["board"], s8["id"])
                check("R18c [13.22 item 7] a card whose text no longer matches falls back to step number plus R: no layout note, it keeps its id and place",
                      rc == 0 and not lay and kept and kept["text"] == "对银行户口, 在会计软件把收到的款记到对应的 invoice"
                      and dd["board"]["boards"]["after"]["layout"]["slot"].get(s8["id"]) == bd["boards"]["after"]["layout"]["slot"].get(s8["id"]), (out[-200:], lay))
                check("R19 [12.5] layout notes never count as warnings: sopflow check still reads 0 warnings",
                      json.loads(run([SOPFLOW, "check", rnote, "--vault", rv, "--json"])[1]).get("warnings") == [])

        with section("13.24 land"):
            row_re = re.compile(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \|", re.M)
            ld = os.path.join(tmp, "land-nv")
            lnote = os.path.join(ld, NOTE + ".md")
            write(lnote, read(NV_NOTE))
            lmap = os.path.join(ld, NOTE, "flow.html")
            dump(os.path.join(ld, NOTE, "board.json"), boards["no-vault"])
            run([SOPFLOW, "render", lnote, lmap, "--date", DATE])
            src = read(lnote)
            cut = lambda t: (t[:t.index("\n## After\n")], t[t.index("\n## After\n"):t.index("\n## Data flow\n")])  # noqa: E731
            before_rows, after_rows = row_re.findall(cut(src)[0]), row_re.findall(cut(src)[1])
            b2_id = boards["no-vault"]["boards"]["before"]["steps"][1]["id"]
            rc, out = run([SOPBOARD, "land", lnote, "2"])
            t = read(lnote)
            nb_ = row_re.findall(cut(t)[0])
            check("L1 [13.24] land 2 rewrites the matching Before step's words and R to After step 2's, and nothing else in the note",
                  rc == 0 and len(nb_) == len(before_rows) and nb_[1] == ("2",) + after_rows[1][1:]
                  and nb_[:1] + nb_[2:] == before_rows[:1] + before_rows[2:]
                  and t.replace("| 2 | %s | %s |" % nb_[1][1:], "| 2 | %s | %s |" % before_rows[1][1:], 1) == src, out[-200:])
            pd_ = _block(read(lmap)) if os.path.isfile(lmap) else None
            lay = [x for x in ((pd_ or {}).get("printed") or {}).get("findings", []) if x["rule"] in LAYOUT_IDS]
            card = step_of(pd_["board"], b2_id) if pd_ else None
            check("L2 [13.24] land keeps the card joined (same id, no layout note) and reprints the map with the new words",
                  card is not None and card["text"] == after_rows[1][1].strip() and not lay, (card, lay))
            lv = os.path.join(tmp, "land-vault")
            shutil.copytree(MAIN_VAULT, lv)
            vnote = os.path.join(lv, SOP_REL, NOTE + ".md")
            v0 = read(vnote)
            rc, out = run([SOPBOARD, "land", vnote, "1"])
            check("L3 [13.24] land refuses an After step whose machine is not built (step 1, the Watcher) and writes nothing", rc != 0 and read(vnote) == v0, out[-200:])
            rc, out = run([SOPBOARD, "land", vnote, "40"])
            check("L4 [13.24] land refuses when no Before step matches (there is no After step 40) and writes nothing", rc != 0 and read(vnote) == v0, out[-200:])

        esc_map = None
        with section("13.30 a comment and a script tag in a step's words"):
            ed = os.path.join(tmp, "render-esc")
            enote = os.path.join(ed, NOTE + ".md")
            nasty = "订单簿多一行 <!--<script>alert(1)</script>"
            write(enote, read(NV_NOTE).replace("订单簿多一行: 客户、型号、数量", nasty))
            esc_map = os.path.join(ed, NOTE, "flow.html")
            dump(os.path.join(ed, NOTE, "board.json"), boards["no-vault"])
            rc, out = run([SOPFLOW, "render", enote, esc_map, "--date", DATE])
            pe = read(esc_map) if os.path.isfile(esc_map) else ""
            m_ = re.search(r'<script type="application/json" id="studio-data">(.*?)</script>', pe, re.S)
            dd = _block(pe) if pe else None
            check("R24 [13.30 W3 b, R1 F5] `<!--<script>` in a step's words: the page renders, the data block holds no raw `<` and reads back the words",
                  rc == 0 and m_ and "<" not in m_.group(1) and dd and pe.count('<script id="studio-page">') == 1
                  and any(s_.get("done") == nasty for s_ in dd["board"]["boards"]["before"]["steps"]), out[-200:])

        with section("R old map without any data block"):
            od = os.path.join(tmp, "render-bare")
            shutil.copytree(MAIN_VAULT, od)
            omap = os.path.join(od, SOP_REL, NOTE, "flow.html")
            write(omap, "<!DOCTYPE html><html><body><p>a map drawn by hand, no data block</p></body></html>\n")
            bare = open(omap, "rb").read()
            dump(os.path.join(od, SOP_REL, NOTE, "board.json"), boards["main"])
            onote = os.path.join(od, SOP_REL, NOTE + ".md")
            rc, out = run([SOPFLOW, "render", onote, omap, "--vault", od, "--date", DATE])
            check("R24 [13.22 item 4, F4 must-fix 4] a flow.html with no data block of either kind is an old map: refused without --convert, left as it was",
                  rc != 0 and "old map: convert with --convert on the owner's yes" in out and open(omap, "rb").read() == bare, out[-200:])
            rc, out = run([SOPFLOW, "render", onote, omap, "--vault", od, "--date", DATE, "--convert"])
            check("R25 with --convert it is replaced by the Studio page and kept as flow.old.html", rc == 0 and _block(read(omap)) is not None
                  and open(os.path.join(od, SOP_REL, NOTE, "flow.old.html"), "rb").read() == bare, out[-200:])

        with section("13.22 should-fix: tables, board, comments"):
            # write_tables keeps lines it does not own, moved above **Trigger**
            src = read(os.path.join(MAIN_VAULT, SOP_REL, NOTE + ".md"))
            region = tables_region(src)
            foreign = "SESSION-SCRATCH: ask Tan about the API key on Monday"
            dpath = os.path.join(tmp, "foreign", "draft.md")
            write(dpath, src.replace(region, region.replace("\n## Records\n", "\n" + foreign + "\n\n## Records\n", 1)))
            dump(os.path.join(tmp, "foreign", "b.json"), boards["main"])
            rc, out = tables_into(os.path.join(tmp, "foreign", "b.json"), dpath)
            t = read(dpath)
            check("Q1 [13.22 item 7] tables keeps a line it does not own, moved above **Trigger**, and the region is the note's again",
                  rc == 0 and foreign in t and t.index(foreign) < t.index("**Trigger**") and tables_region(t) == region, out[-200:])
            # _locate honours the op's board: a person lane id on both boards
            b0 = fixture_board(os.path.join(FX, "rules", "BASE.vault.json"))
            b0["meta"]["locked"] = {"before": False, "after": False}
            st_, res, _ = apply_ops(b0, [{"op": "set", "id": "L2", "board": "after", "field": "name", "value": "Mei Ling"}], "owner")
            names = [l["name"] for w in ("before", "after") for l in res[0]["boards"][w]["lanes"] if l["id"] == "L2"] if st_ == "ok" else []
            check("Q2 [13.22 item 7] an op naming a board acts on that board's copy of a shared lane id", names == ["Mei", "Mei Ling"], (st_, names))
            # shipped scripts cite no contract, U, J or O numbers in comments or docstrings
            cites = []
            for dp, dn, fn in os.walk(SKILL):
                dn[:] = [x for x in dn if x != "__pycache__"]
                for f in fn:
                    if not f.endswith((".py", ".html", ".js")):
                        continue
                    t = read(os.path.join(dp, f))
                    notes_ = re.findall(r"#[^\n]*|\"\"\"[\s\S]*?\"\"\"", t) if f.endswith(".py") else re.findall(r"/\*[\s\S]*?\*/|//[^\n]*|<!--[\s\S]*?-->", t)
                    for c in notes_:
                        m = re.search(r"\bcontract\b|\b[UJO]\d{1,2}\b|\bF\d\b", c)
                        if m:
                            cites.append("%s: %s" % (os.path.relpath(os.path.join(dp, f), SKILL), c[max(0, m.start() - 20):m.end() + 20].strip()))
            check("Q3 [13.22 item 7] shipped scripts cite no contract, U, J, O or F numbers in comments or docstrings", not cites, cites[:5])
            doc = re.search(r'"""([\s\S]*?)"""', read(SOPFLOW)).group(1)
            check("Q4 [13.22 item 7] the sopflow.py docstring describes the new render (the Studio page, board.json, --convert)",
                  "board.json" in doc and "--convert" in doc and "sop-data" not in doc, doc[:200])

        with section("R no-vault page"):
            nd = os.path.join(tmp, "render-nv")
            nnote = os.path.join(nd, NOTE + ".md")
            write(nnote, read(NV_NOTE))
            nmap = os.path.join(nd, NOTE, "flow.html")
            dump(os.path.join(nd, NOTE, "board.json"), boards["no-vault"])
            rc, out = run([SOPFLOW, "render", nnote, nmap, "--date", DATE])
            nv1 = read(nmap) if os.path.exists(nmap) else ""
            check("R20 [SF-022] the no-vault page renders from note plus board.json with no MAP line", rc == 0 and nv1 and "MAP" not in out, out[-300:])
            check("R21 [SF-108, 8] the no-vault page has no vault word anywhere in its file, source included",
                  nv1 and not vault_leaks(nv1) and "/*vault*/" not in nv1 and 'data-shape="vault"' not in nv1, vault_leaks(nv1))
            run([SOPFLOW, "render", nnote, nmap, "--date", DATE])
            check("R22 [SF-109] stripping is stable: a second render gives the same file", read(nmap) == nv1)

        lim_page = None
        with section("R lim page"):
            ld = os.path.join(tmp, "render-lim")
            shutil.copytree(LIM_DIRS["lim"], ld)
            os.remove(os.path.join(ld, "Order-to-Payment", "flow.html"))
            dump(os.path.join(ld, "Order-to-Payment", "board.json"), boards["lim"])
            rc, out = run([SOPFLOW, "render", os.path.join(ld, "Order-to-Payment.md"), os.path.join(ld, "Order-to-Payment", "flow.html"), "--date", DATE])
            lim_page = os.path.join(ld, "Order-to-Payment", "flow.html")
            check("R23 [ST6-085] Lim's filed note renders with no MAP line and no floor or warn", rc == 0 and "MAP" not in out
                  and not blocking(_block(read(lim_page))["printed"]["findings"]), out[-300:])

        with section("FLOOR-LOOSER"):
            bs = os.path.join(tmp, "loose-built-state.json")
            dump(bs, {"built_state_version": 1, "read_at": DATE, "registry_schema": "test",
                      "tables": [{"name": "Order", "approvals": [{"action": "creates", "approver": "Tan"}]}], "machines": []})
            fv = os.path.join(tmp, "loose-vault")
            shutil.copytree(MAIN_VAULT, fv)
            fnote = os.path.join(fv, SOP_REL, NOTE + ".md")
            rc, out = run([SOPFLOW, "check", fnote, "--vault", fv, "--built-state", bs, "--json"])
            d = json.loads(out)
            w = " ".join(d.get("warnings", []))
            rules_seen = {f.get("rule") for f in d.get("findings", [])} if isinstance(d.get("findings"), list) else None
            check("1b FLOOR-LOOSER: a step looser than the Table Registry trips it (warn, Owner to rule)",
                  "never looser" in w and "Owner to rule" in w and (rules_seen is None or "FLOOR-LOOSER" in rules_seen), w[:300])
            write(fnote, read(fnote).replace("| 1 | Watcher @ 订单群 · batch: 每天两次 | creates Order | - | - |", "| 1 | Watcher @ 订单群 · batch: 每天两次 | creates Order | - | approve |"))
            rc, out = run([SOPFLOW, "check", fnote, "--vault", fv, "--built-state", bs, "--json"])
            fl = os.path.join(fv, SOP_REL, "floor-copy.md")
            write(fl, read(os.path.join(MAIN_VAULT, SOP_REL, NOTE + ".md")).replace(
                "| 2 | 排明天的送货: 在群里跟 Gate bot 说每张订单的送货日期, Tan 批了才写进去 | Mei | Tan |",
                "| 2 | 排明天的送货: 在群里跟 Gate bot 说每张订单的送货日期, Tan 批了才写进去 | Mei | Mei |"))
            rc2, out2 = run([SOPFLOW, "check", fl, "--vault", fv])
            check("1k [13.19 item 1] a floor (APPROVE-SELF, After step 2 with A = R = Mei) makes sopflow check exit 1", rc2 == 1, out2[-300:])
            check("1c FLOOR-LOOSER: its clean twin (the step carries approve) does not", "never looser" not in " ".join(json.loads(out).get("warnings", [])), out[-300:])

        # 11. red lines ------------------------------------------------------------------------------
        with section("11 red lines"):
            shipped = []
            for dp, dn, fn in os.walk(SKILL):
                dn[:] = [x for x in dn if x != "__pycache__"]
                for f in fn:
                    if f.endswith((".md", ".py", ".html", ".js", ".json", ".css")):
                        shipped.append(os.path.join(dp, f))
            dash, names, travel, home, old = [], [], [], [], []
            scrub = private_names()
            for f in shipped:
                t = read(f)
                rel = os.path.relpath(f, REPO)
                prose = re.sub(r"<!--.*?-->", "", re.sub(r"```.*?```", "", t, flags=re.S), flags=re.S) if f.endswith(".md") else t
                if "\u2014" in t or "\u2013" in t:
                    dash.append(rel)
                if f.endswith(".md") and re.search(r"(?<![-`|!<\w])--(?![-\w`])", prose):
                    dash.append(rel + " (double dash)")
                for n in scrub:
                    if re.search(r"\b%s\b" % re.escape(n), t):
                        names.append("%s in %s" % (n, rel))
                if re.search(r"(?i)travel agen|itinerar|tour package", t):
                    travel.append(rel)
                if re.search(r"/Users/[^/\s\"'<>]+/|/home/[^/\s\"'<>]+/", t):
                    home.append(rel)
                if f.startswith(STUDIO) and re.search(r"upper half only|is not decided yet|five beats|Step 5 of 5|of 5 ·|delete the whole After board|After · not decided yet", t):
                    old.append(rel)
            check("11a [SF-075] no em dash, no en dash, no double dash in prose, over the skill and studio/ (.md .py .html .js .json .css)", not dash, dash)
            check("11b [SF-076] no names from the author's own businesses (%d names, %d from outside the repo)" % (len(scrub), len(scrub) - len(FAKE_NAMES)), not names, names)
            check("11c [U50] no 'travel' in shipped text", not travel, travel)
            check("11d [U50] no path under a home directory in shipped text", not home, home)
            check("11e [SF-084] no upper-half-only or not-decided placeholder in studio/", not old, old)

        # 12. headless Chrome ------------------------------------------------------------------------
        if not have_chrome:
            check("12  headless Chrome not found: read-only page and live page checks SKIPPED (not passed)", True)
        else:
            with section("12 read-only page in Chrome"):
                pb = probe_page(rmap, "", tmp)
                check("12a the probe read the read-only page", pb is not None)
                pe_ = probe_page(esc_map, "", tmp) if esc_map and os.path.isfile(esc_map) else None
                check("12w [13.30 W3 b] the page with `<!--<script>` in a step's words still draws all 9 Before steps",
                      pe_ is not None and pe_["before"]["steps"] == 9, pe_ and pe_["before"])
                bb = pb["before"]
                check("12b [SF-033] the page opens on the Before: 8 hand-offs, no write, feed or copy lines, no hand badges, 9 steps",
                      (bb["handoff"], bb["write"], bb["feed"], bb["copy"], len(bb["hands"]), bb["steps"]) == (8, 0, 0, 0, 0, 9), bb)
                check("12c [SF-034] the Before marks the 6 steps that change in the After", bb["changes"] == 6, bb["changes"])
                pa = probe_page(rmap, "#after", tmp)
                ab = pa["after"]
                check("12d [SF-035] the After: 8 hand-offs, 5 writes, 1 Watcher feed, 2 Pipe copies", (ab["handoff"], ab["write"], ab["feed"], ab["copy"]) == (8, 5, 1, 2), ab)
                check("12e [SF-036] the After marks its 3 steps that are already today", ab["same"] == 3, ab["same"])
                hands = sorted("%s%s%s" % (h[0], h[1] or "", h[2]) for h in ab["hands"])
                check("12f [SF-037] hand badges: Watcher 1, Gate bot 2 four times, Session once with no number, none built",
                      hands == sorted(["Watcher1no", "Gate bot2no", "Gate bot2no", "Gate bot2no", "Gate bot2no", "Sessionno"]), hands)
                check("12g [SF-038] the machine strip shows 3 machines", pa["machines"] == 3, pa["machines"])
                check("12h [SF-039] built and landed counts printed", "0 of 3" in (pa["built"] or "") and "3 of 9" in (pa["landed"] or ""), (pa["built"], pa["landed"]))
                labels = {(r[0], r[1]): r[2] for r in ab["records"]}
                inv = next((v for (k, box), v in labels.items() if box == "copy" and k == after_rec(boards["main"], "Invoice")), "")
                bank = next((v for (k, box), v in labels.items() if box == "home" and k == after_rec(boards["main"], "Bank transaction")), "")
                check("12i [SF-041] record boxes labelled from Records: Invoice's copy read only, Bank transaction born here and stays",
                      "copy · read only" in inv and "born here · stays here, not copied" in bank, labels)
                check("12j [SF-033 to 042] Before and After switch, status line, fade, no chat or stand-in in read-only mode",
                      pa["toggle"] and pa["status"] and pa["fade"] and not pa["chat"] and not pa["standin"], pa)
                pt = probe_page(rmap, "#table", tmp)
                check("12k [SF-040] the Master Table opens with #table: one per board, 9 rows each (18), three filters on the Before and four on the After (7)", pt["table"] and pt["rows"] == 18 and pt["filters"] == 7, (pt["rows"], pt["filters"]))
                po = probe_page(rmap, "#table-open", tmp)
                check("12l [8] #table-open opens the rows", po["table"] and po["open"] >= 1, po["open"])
                check("12m [SF-032] the read-only page fetched nothing but its own file", not pa["net"], pa["net"])
                if lim_page:
                    pg = probe_page(lim_page, "", tmp)
                    pga = probe_page(lim_page, "#after", tmp)
                    check("12n [SF-171, SF-172] Gaps today sit under the Before board, never on the After", pg["before"]["gaps"] == 1 and pga["after"]["gaps"] == 0,
                          (pg["before"]["gaps"], pga["after"]["gaps"]))
                pn = probe_page(os.path.join(tmp, "render-nv", NOTE, "flow.html"), "#after", tmp)
                na = pn["after"]
                check("12o [SF-023] the no-vault After: no hand badges, no Data Hub, no machine strip, 6 same as today, landed 6 of 9",
                      not na["hands"] and not any("Data Hub" in x for x in na["lanes"]) and pn["machines"] == 0 and na["same"] == 6 and "6 of 9" in (pn["landed"] or ""), (na, pn["landed"]))
                # SF-101: every Before step rewritten as its After step, no machine built: machine steps wait
                wd = os.path.join(tmp, "waiting")
                shutil.copytree(rv, wd)
                wnote = os.path.join(wd, SOP_REL, NOTE + ".md")
                t = read(wnote)
                after_rows = re.findall(r"^\| \d \| .*$", t[t.index("\n## After\n"):t.index("\n## Data flow\n")], re.M)
                i0 = t.index("| # | Step |")
                b_rows = re.findall(r"^\| \d \| .*$", t[i0:t.index("\n## After\n")], re.M)
                for old_r, new_r in zip(b_rows, after_rows):
                    t = t.replace(old_r, new_r, 1)
                write(wnote, t)
                wmap = os.path.join(wd, SOP_REL, NOTE, "flow.html")
                run([SOPFLOW, "render", wnote, wmap, "--vault", wd, "--date", DATE])
                pw = probe_page(wmap, "#after", tmp)
                wt = pw["after"]["waiting"]
                check("12p [SF-101, F5] same words with an unbuilt machine wait: marked waiting on a machine or a Session, not counted as landed",
                      wt and all(re.fullmatch(r"machine:\d+|session:.+", x or "") for x in wt) and "9 of 9" not in (pw["landed"] or ""), (wt, pw["landed"]))

            with section("12 live page in Chrome"):
                CD = make_folder(os.path.join(tmp, "chrome-live"), fixture_board(os.path.join(FX, "rules", "LOAD-CARDS.trip.json")))
                csrv = Server(CD, env)
                servers.append(csrv)
                csrv.start()
                quiet(CD)
                udd = os.path.join(tmp, "chrome-live-profile")
                dport = free_port()
                url = "http://127.0.0.1:%d/?key=%s#after" % (csrv.port, csrv.key)
                cp = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--window-size=1500,1100", "--remote-debugging-port=%d" % dport,
                                       "--user-data-dir=" + udd, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                chrome_procs.append(cp)

                def targets():
                    with contextlib.suppress(Exception):
                        return json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % dport, timeout=5).read())
                    return None
                tg = wait_until(lambda: next((t for t in (targets() or []) if t.get("type") == "page" and "127.0.0.1:%d" % csrv.port in t.get("url", "")), None), 20)
                cdp = CDP(tg["webSocketDebuggerUrl"])
                try:
                    wait_until(lambda: cdp.js("!!document.querySelector('[data-board=\"after\"] [data-step=\"T3\"]')"), 15)
                    geo = cdp.js("""(function(){function c(e){var r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.top,r.bottom,r.left,r.right];}
                      var b=document.querySelector('[data-board="after"]'); var s=b.querySelector('[data-step="T3"]');
                      s.scrollIntoView({block:'center',inline:'center'});
                      var l=b.querySelector('[data-lane="L3"]'), g=b.querySelector('[data-stage="S3"]');
                      return JSON.stringify({step:c(s), lane:c(l), stage:c(g)});})()""")
                    geo = json.loads(geo)
                    x0, y0 = geo["step"][0], geo["step"][1]
                    x1, y1 = geo["stage"][0], geo["lane"][1]
                    cdp.call("Input.dispatchMouseEvent", type="mouseMoved", x=x0, y=y0)
                    cdp.call("Input.dispatchMouseEvent", type="mousePressed", x=x0, y=y0, button="left", buttons=1, clickCount=1)
                    for k in range(1, 13):
                        cdp.call("Input.dispatchMouseEvent", type="mouseMoved", x=x0 + (x1 - x0) * k / 12, y=y0 + (y1 - y0) * k / 12, button="left", buttons=1)
                        time.sleep(0.03)
                    cdp.call("Input.dispatchMouseEvent", type="mouseReleased", x=x1, y=y1, button="left", buttons=0, clickCount=1)
                    moved = wait_until(lambda: step_of(csrv.board()["board"], "T3")["lane"] == "L3", 8)
                    check("12q [Plan 7.4 item 12] a real mouse drags Mei's Watcher card into Ali's lane: the server takes the move", moved, step_of(csrv.board()["board"], "T3"))
                    chip = wait_until(lambda: cdp.js("!!document.querySelector('[data-finding=\"CONFIRM-STAFF\"][data-target=\"T3\"]')"), 8)
                    check("12r and the chip the linter returns (CONFIRM-STAFF on that card) appears on the page", chip)
                    rect = json.loads(cdp.js("(function(){var e=document.querySelector('#chat-input');e.scrollIntoView();var r=e.getBoundingClientRect();"
                                             "var s=document.querySelector('#chat-send').getBoundingClientRect();return JSON.stringify([r.left+r.width/2,r.top+r.height/2,s.left+s.width/2,s.top+s.height/2]);})()"))
                    for typ in ("mousePressed", "mouseReleased"):
                        cdp.call("Input.dispatchMouseEvent", type=typ, x=rect[0], y=rect[1], button="left", buttons=1 if typ == "mousePressed" else 0, clickCount=1)
                    cdp.call("Input.insertText", text="从页面打的一句话")
                    for typ in ("mousePressed", "mouseReleased"):
                        cdp.call("Input.dispatchMouseEvent", type=typ, x=rect[2], y=rect[3], button="left", buttons=1 if typ == "mousePressed" else 0, clickCount=1)
                    q = wait_until(lambda: cdp.js("!!document.querySelector('[data-msg-state=\"queued\"]')"), 8)
                    rows = csrv.req("GET", "/api/inbox?since=")[1]
                    check("12s typing in the chat and pressing send shows the message as queued, and the server holds the row",
                          q and any(r.get("text") == "从页面打的一句话" and r.get("state") == "queued" for r in rows), rows)
                    # 13.22 item 3 (F4 must-fix 3): a typed, unsent inspector field survives the page's polling and a new rev
                    cdp.js("(function(){var e=document.querySelector('#insp [data-f]'); if(e) e.scrollIntoView({block:'center'});})()")
                    fr = json.loads(cdp.js("(function(){var e=document.querySelector('#insp [data-f]'); if(!e) return 'null'; var r=e.getBoundingClientRect();"
                                           "return JSON.stringify([r.left+r.width/2, r.top+r.height/2, e.getAttribute('data-f')]);})()") or "null")
                    if fr:
                        for typ in ("mousePressed", "mouseReleased"):
                            cdp.call("Input.dispatchMouseEvent", type=typ, x=fr[0], y=fr[1], button="left", buttons=1 if typ == "mousePressed" else 0, clickCount=1)
                        cdp.call("Input.insertText", text="还没送出的字")
                        csrv.req("POST", "/api/inbox", body={"text": "让页面一直轮询"})
                        rc_, _o = run([STUDIO_PY, "apply", "--dir", CD, "--rev", str(csrv.board()["rev"]),
                                       json.dumps([{"op": "set", "id": "T4", "field": "done", "value": "会话在别处改了"}])], env=env)
                        time.sleep(10)
                        quiet(CD)   # the session apply above made it busy; 12t reads the nobody-listening wording
                        time.sleep(3)
                        kept = cdp.js("(function(){var e=document.querySelector('#insp [data-f=\"%s\"]'); return !!e && e === document.activeElement && e.value.indexOf('还没送出的字') >= 0;})()" % fr[2])
                    else:
                        kept = False
                    check("12u [13.22 item 3] a typed, unsent inspector field keeps its text and focus through 10 s of polling and a new rev", kept, fr)
                    words = cdp.js("document.body.innerText")
                    check("12t [5] queued with nobody listening: the page says the session stopped listening, the message is saved, with the stand-in button",
                          "Your session stopped listening. Your message is saved. Type anything in your session to pick it up." in (words or "")
                          and cdp.js("!!document.querySelector('#standin-toggle')"), (words or "")[-300:])
                    write(os.path.join(CD, ".studio", "busy"), str(time.time()))
                    busy_line = "Your session is busy. Your message is saved, and it will see it when it finishes what it is doing."
                    seen = wait_until(lambda: busy_line in (cdp.js("document.body.innerText") or ""), 10)
                    check("12v [13.26, O9] listening busy: the live page says the session is busy and the message is saved",
                          seen and csrv.req("GET", "/api/status")[1].get("listening") == "busy", (cdp.js("document.body.innerText") or "")[-300:])
                    quiet(CD)
                    # 13.30 W1: a stand-in failure shows beside its message
                    eid = csrv.req("POST", "/api/inbox", body={"text": "代班失败的那句"})[1]["id"]
                    qf = os.path.join(CD, ".studio", "queue", "%s.json" % eid)
                    qrow = load(qf)
                    qrow["standin_error"] = {"text": "stand-in failed: exit 1 (test)", "time": datetime.datetime.now().isoformat(timespec="seconds")}
                    dump(qf, qrow)
                    shown = wait_until(lambda: "stand-in failed: exit 1 (test)" in (cdp.js("document.body.innerText") or ""), 12)
                    check("12x [13.30 W1, R1 F2] the live page shows a row's standin_error beside its message", shown,
                          (cdp.js("document.body.innerText") or "")[-300:])
                finally:
                    cdp.close()
                    cp.terminate()
                    csrv.stop()

        # 13. v5.4.1 regressions found by the first full dry run ------------------------------------
        with section("13 v5.4.1"):
            H = sopboard()._handoffs
            st = lambda *ids: [{"id": i} for i in ids]
            hk = lambda a, c: {"id": "K%s%s" % (a, c), "from": a, "to": c, "via": "v", "kind": "handoff"}
            pairs = lambda out: sorted((a, c) for a, c, _ in out)
            # a branch: T2 hands to T3 (one case) and to T4 (the other); both go on to T5
            olinks = [hk("T1", "T2"), hk("T2", "T3"), hk("T2", "T4"), hk("T3", "T5"), hk("T4", "T5")]
            ids = ["T1", "T2", "T3", "T4", "T5"]
            got = H(ids, st(*ids), olinks)
            check("13a a board rebuilt from the note keeps the filed board's branching hand-offs, none chained by row order",
                  pairs(got) == sorted((k["from"], k["to"]) for k in olinks), pairs(got))
            check("13b a kept hand-off keeps its id and Via", all(o is not None and o["via"] == "v" for _, _, o in got))
            got = H(["T1", "T2", "T4", "T5"], st(*ids), olinks)
            check("13c a step gone from the note is bridged: its sender hands to its receivers",
                  pairs(got) == [("T1", "T2"), ("T2", "T4"), ("T2", "T5"), ("T4", "T5")], pairs(got))
            got = H(["T1", "T9", "T2"], st("T1", "T2"), [hk("T1", "T2")])
            check("13d a step new in the note is chained between its table neighbours, replacing the direct hand-off",
                  pairs(got) == [("T1", "T9"), ("T9", "T2")], pairs(got))
            got = H(["T1", "T2", "T3"], [], [])
            check("13e with no filed board the steps chain in table order", pairs(got) == [("T1", "T2"), ("T2", "T3")], pairs(got))
            with open(os.path.join(SKILL, "studio", "index.html"), encoding="utf-8") as fh:
                page = fh.read()
            check("13f the board row is pinned to the flexible grid track, so a hidden machine strip cannot collapse it",
                  re.search(r"#main\{grid-row:3;", page) is not None)
    finally:
        for s in servers:
            s.stop()
        for p in chrome_procs:
            with contextlib.suppress(Exception):
                p.kill()
        if args.keep:
            print("kept: %s" % tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in results if not r[1]]
    print("")
    print("%d checks, %d passed, %d failed" % (len(results), len(results) - len(failed), len(failed)))
    print("Green means the code holds the contract's shape. A real sitting run by a clean session is the only proof the Studio can be used; this script is not that.")
    return 1 if failed else 0


# ------------------------------------------------------------------ small helpers used above

def _with(board, stage=None, lock_before=None):
    b = copy.deepcopy(board)
    if stage is not None:
        b["meta"]["stage"] = stage
    if lock_before is not None:
        b["meta"]["locked"]["before"] = lock_before
    return b


def _drop_step(bd, which, sid):
    side = bd["boards"][which]
    side["steps"] = [s for s in side["steps"] if s["id"] != sid]
    side["links"] = [k for k in side["links"] if sid not in (k["from"], k["to"])]
    side["layout"]["slot"].pop(sid, None)
    bd["only_owner"] = [o for o in bd["only_owner"] if o["step"] != sid]


def _block(html):
    m = re.search(r'<script type="application/json" id="studio-data">(.*?)</script>', html, re.S)
    if not m or not m.group(1).strip():
        return None
    return json.loads(m.group(1).replace("<\\/", "</"))


def _outside(html):
    return re.sub(r'(<script type="application/json" id="studio-data">).*?(</script>)', r"\1\2", html, flags=re.S)


def _parses(text):
    try:
        json.loads(text)
        return True
    except ValueError:
        return False


def after_rec(b, name):
    return next((r["id"] for r in b["records"] if r["name"] == name), None)


def _first_diff(a, b):
    for k, (x, y) in enumerate(zip(a.split("\n"), b.split("\n"))):
        if x != y:
            return "line %d: got %r / want %r" % (k + 1, x[:120], y[:120])
    return "lengths %d / %d" % (len(a), len(b)) if a != b else ""


def _proj_diff(a, b):
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            av, bv = a.get(k), b.get(k)
            if isinstance(av, list) and isinstance(bv, list):
                for i, (x, y) in enumerate(zip(av, bv)):
                    if x != y:
                        return "%s[%d]: got %r / want %r" % (k, i, x, y)
                return "%s: %d items / %d" % (k, len(av), len(bv))
            return "%s: got %r / want %r" % (k, av, bv)
    return ""


if __name__ == "__main__":
    sys.exit(main())
