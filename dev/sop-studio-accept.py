#!/usr/bin/env python3
"""
sop-studio-accept.py: acceptance harness for the SOP board behind the canvas
(breakthrough-sop-builder): the board, the linter and the printers
(sopboard.py, sopflow.py), the session's verbs in their own process, the filed
read-only page, platforms.json and the build pack. The canvas page itself (its
gestures, its parts, its look, its words, its Copy block) is checked by
dev/sop-canvas-accept.py against goldens recorded from the approved page; the
canvas verbs' edge cases by dev/sop-canvas-unit.py.

The file keeps its old name so the sop-flow and station-6 harnesses, which
load its helpers (probe_page, strip_live, _block, validate,
board_ids_consistent), and every note that names it stay right.

WHAT IT RUNS AGAINST
    dev/fixtures/sop-studio/: board.json fixtures written by
    make-fixture-boards.py (the filter-cartridge trader's 接单到收款 with and
    without a vault, Station 6's Lim before and after alignment, and one
    tripping and one clean board per lint rule). The fixture notes are read
    from dev/fixtures/sop-flow/ and dev/fixtures/station-6/ and copied first.
    Every test that writes, writes into a throwaway folder.

v5.6.0: WHAT HAPPENED TO EACH CHECK OF THE STUDIO HARNESS (573 checks at 6ed5b37)
    section (checks then, now)                fate
    A schema, A example (5+2, 5+2)            kept; the files are canvas/board.schema.json and canvas/example-board.json
    1 rules (142, 146)                        kept; LINK-CYCLE (approved 19/12, a note) joins with its trip and clean fixtures
    3 single source (12, 12)                  kept; "no rule sentence in the page" reads canvas/template.html
    2 round trip x4, 2 printer pins,
      13.30 approve rule (35, 35)             kept as they were
    6 apply_ops (38, 27)                      kept; the stand-in's closed set (4 may, 11 may not) becomes the owner's
                                              4 and one refusal of actor standin; reply op refused; the lock and
                                              two-removals checks lose their standin row
    13.21 ops (23, 17)                        kept; the six standin rows and "stand-in refused at stage 5" leave
    13.21 hook command (2)                    replaced by 13.21 hooks retired (3): no hooks in the frontmatter, both
                                              hook files are stubs that print {} and exit 0
    4 server start, 4 server refusals,
      6 operations over HTTP (3+12+10)        retired with the server (no port, no key, no HTTP). The op merge and
                                              conflict rules stay in 6 apply_ops (6q, 6r, 6s); a page edit against a
                                              changed board is canvas-in exit 6, in sop-canvas-unit.py and the
                                              canvas harness's stale and two-tabs gestures
    13.18 history across processes (2, 1)     6u kept through `sopboard.py apply` in its own process; 6t (the page's
                                              409) retired with the server, covered as above
    7 locks (6, 4)                            kept through `sopboard.py lock` and `unlock`; 7a2 and 7b (the page's
                                              lock op and 423) became the canvas harness's locked-refuses gesture and
                                              sop-canvas-unit.py's "a Copy cannot unlock"
    studio.py verbs, 13.22 stale pid,
      studio.py first start (9+2+1)           retired with studio.py; `new`, `lock`, `unlock` are unit-tested in
                                              sop-canvas-unit.py (NewCommand, LockVerbs)
    5 queue and listening, 5 lease,
      H stop hook guards, delivery,
      strikes (13+3+5+10+5)                   retired with the live link (no inbox, no Stop hook, no listening)
    S stand-in, 13.30 codex stand-in (13+1)   retired with the stand-in
    8 no vault (1, 1)                         kept on the canvas `sopboard.py canvas` writes, not a served page
    9 platforms, 10 build pack, R render,
      R layout findings, 13.24 land, 13.30
      comment, R old map, 13.22 should-fix,
      R no-vault page, R lim page,
      FLOOR-LOOSER, 11 red lines (69, 69)     kept as they were; R10 compares the filed page with canvas/template.html
                                              less its /*live*/ parts; Q2 now expects a person's rename on both boards
                                              (the approved canvas cascades it, light d8dbf46)
    12 read-only page in Chrome (17, 17)      kept
    12 live page in Chrome (7)                moved to sop-canvas-accept.py: the real-mouse drag (P1 drag-other-
                                              person), the chips (findings leave the page, JW 19/12), the chat,
                                              busy line and standin_error (retired with the live link)
    13 v5.4.1 (6, 6)                          kept; 13f reads canvas/template.html
    PP prototype parity (91, 19 here)         the source and data checks stay here (PP source and data: 01a, 04a,
                                              06a, 53b, 49, 51b, 57, 26a, 26b, 27a to 27g, 50, 58a, 29a, plus the
                                              setup line); PP-10 (no confirm() in the page) is dropped: the approved
                                              canvas confirms a delete with the browser's dialog; PP-27e expects
                                              invalid; PP-58a reads the written canvas. Every browser PP check
                                              (look, layout, drag, lanes, language) moved to sop-canvas-accept.py
                                              P1 to P4, which hold the approved page's own behaviour, not the
                                              Studio's: where they differ the approved page wins (JW 19/12)
    E record editor (29)                      moved to sop-canvas-accept.py: the after-records, after-teal-to-record,
                                              after-delete-used-record and after-hand-and-class gestures, and P2's
                                              record panel parts; the op rules for records stay in 6 apply_ops (6w to 6z)

USAGE
    python3 dev/sop-studio-accept.py [--keep]
"""

import argparse
import contextlib
import copy
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sop_chrome import CHROME, PROBE, probe_page  # noqa: E402,F401  (sop-flow-accept reads probe_page through this module)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PAYLOAD = os.path.join(REPO, "my-second-brain")
SKILL = os.path.join(PAYLOAD, "skills", "breakthrough-sop-builder")
SCRIPTS = os.path.join(SKILL, "scripts")
SOPBOARD = os.path.join(SCRIPTS, "sopboard.py")
SOPFLOW = os.path.join(SCRIPTS, "sopflow.py")
STUDIO = os.path.join(SKILL, "canvas")
INDEX = os.path.join(STUDIO, "template.html")
SCHEMA = os.path.join(STUDIO, "board.schema.json")
EXAMPLE = os.path.join(STUDIO, "example-board.json")
REFS = os.path.join(SKILL, "references")
RULES = os.path.join(REFS, "rules.json")
PLATFORMS = os.path.join(REFS, "platforms.json")
METHOD = os.path.join(REFS, "resolve-method.md")
RESOLVE = os.path.join(REFS, "resolve.md")
QBANK = os.path.join(REFS, "question-bank.md")
FX = os.path.join(HERE, "fixtures", "sop-studio")
MAIN_VAULT = os.path.join(HERE, "fixtures", "sop-flow", "vault")
SOP_REL = os.path.join("04_Demo-Business-Wing", "03_SOP")
NOTE = "接单到收款"
LIM_DIRS = {"lim": os.path.join(HERE, "fixtures", "station-6", "lim"), "lim-r2": os.path.join(HERE, "fixtures", "station-6", "lim-r2")}
NV_NOTE = os.path.join(FX, "notes", "no-vault", NOTE + ".md")
DATE = "2026-12-04"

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
    "LINK-ORPHAN": "warn", "LINK-RELAY": "note", "LINK-CYCLE": "note", "LOAD-CARDS": "note", "LOAD-ONLY-OWNER": "note",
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

def make_folder(root, board, stage=3, name="Order-Desk"):
    d = os.path.join(root, name + "-sop-draft")
    b = copy.deepcopy(board)
    b["meta"]["stage"] = stage
    b["meta"]["locked"] = {"before": False, "after": False}
    dump(os.path.join(d, "board.json"), b)
    write(os.path.join(d, "_Draft-State.md"), "---\nstage: %d\n---\n\n# Draft state\n" % stage)
    write(os.path.join(d, "draft.md"), "# Draft\n")
    return d


DUTY = os.path.join(REFS, "duty-labels.json")
PP_ZH_WORDS = ["机器", "机器人", "确认卡", "批核卡", "飞书"]      # PP-58: the Chinese machine words the list gains


def pp(name, fn):
    """One PP check: fn returns ok or (ok, detail); an exception is a failure of that check only."""
    try:
        r = fn()
        ok, detail = r if isinstance(r, tuple) else (r, "")
    except Exception as exc:  # noqa: BLE001
        ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
    check(name, ok, detail)


def pp_leaks(text):
    return vault_leaks(text) + [w for w in PP_ZH_WORDS if w in text]


def pp_cjk(s):
    return bool(re.search(r"[一-鿿]", s or ""))


def pp_names(inst, schema, root=None, path="$"):
    """The `propertyNames` keyword, which validate() does not read: every key of an object must match it."""
    root = root or schema
    if not isinstance(schema, dict):
        return []
    if "$ref" in schema:
        node = root
        for part in schema["$ref"].lstrip("#/").split("/"):
            node = node[part]
        return pp_names(inst, node, root, path)
    errs = []
    if isinstance(inst, dict):
        if "propertyNames" in schema:
            errs += ["%s: key %r: %s" % (path, k, validate(k, schema["propertyNames"], root, path)) for k in inst
                     if validate(k, schema["propertyNames"], root, path)]
        props = schema.get("properties", {})
        for k, v in inst.items():
            if k in props:
                errs += pp_names(v, props[k], root, "%s.%s" % (path, k))
            elif isinstance(schema.get("additionalProperties"), dict):
                errs += pp_names(v, schema["additionalProperties"], root, "%s.%s" % (path, k))
    if isinstance(inst, list) and isinstance(schema.get("items"), dict):
        for i, v in enumerate(inst):
            errs += pp_names(v, schema["items"], root, "%s[%d]" % (path, i))
    for sub in schema.get("allOf", []):
        if "if" not in sub:
            errs += pp_names(inst, sub, root, path)
    return errs


def pp_render(dest, board, vault=True, convert=True):
    """A filed page from a copy of the fixture note plus `board` as its closet board.json; returns (rc, out, page path)."""
    if vault:
        shutil.copytree(MAIN_VAULT, dest)
        note = os.path.join(dest, SOP_REL, NOTE + ".md")
        page = os.path.join(dest, SOP_REL, NOTE, "flow.html")
        dump(os.path.join(dest, SOP_REL, NOTE, "board.json"), board)
        rc, out = run([SOPFLOW, "render", note, page, "--vault", dest, "--date", DATE] + (["--convert"] if convert else []))
    else:
        note = os.path.join(dest, NOTE + ".md")
        write(note, read(NV_NOTE))
        page = os.path.join(dest, NOTE, "flow.html")
        dump(os.path.join(dest, NOTE, "board.json"), board)
        rc, out = run([SOPFLOW, "render", note, page, "--date", DATE])
    return rc, out, page



def pp_part(tmp, boards):
    """The prototype-parity checks that read the source, the data and the filed page's block (no browser, no server).
    The browser ones moved to sop-canvas-accept.py; the live-only ones left with the live link (fate table above)."""
    P = os.path.join(tmp, "pp")
    os.makedirs(P, exist_ok=True)
    src = read(INDEX)
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", src, re.S))

    def media_block(feature):
        m = re.search(r"@media\s*\(\s*%s\s*:\s*reduce\s*\)\s*\{" % feature, css)
        if not m:
            return None
        depth, i = 1, m.end()
        while i < len(css) and depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        return css[m.end():i]

    # ---- the source -------------------------------------------------------------------------------
    def pp01a():
        toks = ["--blur", "--glass", "--glass-strong", "--glass-b", "--wash-a", "--wash-b", "--wash-c"]
        few = [t for t in toks if len(re.findall(r"(?<![\w-])%s\s*:" % re.escape(t), css)) < 2]
        g = re.search(r"\.glass\s*\{([^}]*)\}", css)
        body = g.group(1) if g else ""
        ok = (not few and re.search(r"@media\s*\(\s*prefers-color-scheme\s*:\s*dark\s*\)", css) and g
              and re.search(r"(?<![\w-])backdrop-filter\s*:\s*var\(--blur\)", body) and re.search(r"-webkit-backdrop-filter\s*:\s*var\(--blur\)", body)
              and re.search(r"background(-color)?\s*:", body))
        return bool(ok), {"defined fewer than twice (light and dark)": few, ".glass": body[:200]}
    pp("PP-01a [14.1] the style block defines --blur, --glass, --glass-strong, --glass-b, --wash-a to c for light and dark, and .glass with backdrop-filter var(--blur) and its -webkit- twin", pp01a)
    pp("PP-04a [14.1] the source holds @media (prefers-reduced-transparency: reduce)", lambda: (media_block("prefers-reduced-transparency") is not None, "no such media query"))

    def pp06a():
        blk = media_block("prefers-reduced-motion")
        return bool(blk and "animation-duration" in blk and "transition-duration" in blk), blk
    pp("PP-06a [14.1] the source holds @media (prefers-reduced-motion: reduce) setting both animation-duration and transition-duration", pp06a)

    def pp53b():
        sets = re.findall(r".{0,60}field\s*:\s*['\"]role['\"].{0,40}", src)
        return bool("data-role" in src and not sets), {"set role in source": sets, "data-role in source": "data-role" in src}
    pp("PP-53b [14.6] the page source draws [data-role] and holds no `set` of the field role", pp53b)

    # ---- the duty labels: file, printed, and none of them in the page -----------------------------------
    labels = {}

    def pp49():
        lab = load(DUTY)
        labels.update(lab)
        pair = lambda v: isinstance(v, dict) and set(v) == {"en", "zh"} and all(isinstance(v[x], str) and v[x].strip() for x in v)  # noqa: E731
        ok = (set(lab) == {"r", "a", "c", "i"} and set(lab["r"]) == {"-", "Session", "Gate bot", "Watcher"}
              and set(lab["a"]) == {"money", "outward", "approve", "external", "none"}
              and all(pair(v) for v in list(lab["r"].values()) + list(lab["a"].values())) and pair(lab["c"]) and pair(lab["i"]))
        return ok, {k: sorted(v) if isinstance(v, dict) else v for k, v in lab.items()}
    pp("PP-49 [14.5] references/duty-labels.json parses and holds exactly r (-, Session, Gate bot, Watcher), a (money, outward, approve, external, none), c and i, each with en and zh", pp49)

    def label_strings():
        out = []
        for grp in ("r", "a"):
            for v in labels.get(grp, {}).values():
                out += [v.get("en", ""), v.get("zh", "")]
        for grp in ("c", "i"):
            out += [labels.get(grp, {}).get("en", ""), labels.get(grp, {}).get("zh", "")]
        return [s for s in out if s]

    def pp51b():
        strs = label_strings()
        leaked = [s for s in strs if len(s) >= 6 and s in src]
        return bool(strs) and not leaked, {"labels read": len(strs), "in template.html": leaked}
    pp("PP-51b [14.5, 3e extended] no en or zh value of duty-labels.json of 6 characters or more appears in canvas/template.html", pp51b)

    def pp57():
        rj = load(RULES)
        entries = rj if isinstance(rj, list) else rj.get("rules", [])
        rules_leaked = [e["id"] for e in entries for s in (e.get("en", ""), e.get("zh", "")) if len(s) >= 12 and s in src]
        strs = label_strings()
        duty_leaked = [s for s in strs if len(s) >= 6 and s in src]
        return bool(strs) and "lang-toggle" in src and not rules_leaked and not duty_leaked, \
            {"rule sentences": rules_leaked, "duty labels": duty_leaked, "labels read": len(strs), "two language switch in source": "lang-toggle" in src}
    pp("PP-57 [14.7] the whole two language source holds no rule sentence and no duty label (3e as extended in PP-51)", pp57)

    # ---- schema, board(), resize --------------------------------------------------------------------
    schema = load(SCHEMA)

    def pp26a():
        good = copy.deepcopy(boards["main"])
        good["boards"]["after"]["layout"]["width"] = {"S6": 300, "S8": 640}
        good["boards"]["before"]["layout"]["width"] = {"S1": 244}
        bad100 = copy.deepcopy(good)
        bad100["boards"]["after"]["layout"]["width"] = {"S6": 100}
        badkey = copy.deepcopy(good)
        badkey["boards"]["after"]["layout"]["width"] = {"X1": 300}
        e_good = validate(good, schema) + pp_names(good, schema)
        e100 = validate(bad100, schema) + pp_names(bad100, schema)
        ekey = validate(badkey, schema) + pp_names(badkey, schema)
        return not e_good and bool(e100) and bool(ekey), {"good": e_good[:3], "width 100": e100[:2], "key X1": ekey[:2]}
    pp("PP-26a [14.3] a board with layout.width validates; a width of 100 or a key that is not a stage id does not", pp26a)

    def pp26b():
        d = os.path.join(P, "pp26")
        note = os.path.join(d, NOTE + ".md")
        write(note, read(os.path.join(MAIN_VAULT, SOP_REL, NOTE + ".md")))
        filed = copy.deepcopy(boards["main"])
        filed["boards"]["after"]["layout"]["width"] = {"S6": 300, "S9": 420, "S99": 500}
        filed["boards"]["before"]["layout"]["width"] = {"S1": 260}
        bpath = os.path.join(d, NOTE, "board.json")
        dump(bpath, filed)
        rc, b2, err = board_cli(note, bpath)
        aw = ((b2 or {}).get("boards", {}).get("after", {}).get("layout") or {}).get("width")
        bw = ((b2 or {}).get("boards", {}).get("before", {}).get("layout") or {}).get("width")
        return rc == 0 and aw == {"S6": 300, "S9": 420} and bw == {"S1": 260}, (rc, aw, bw, err if b2 is None else "")
    pp("PP-26b [14.3] board(note, filed board.json) carries layout.width for every stage that still exists and drops a stage that does not", pp26b)

    rb = copy.deepcopy(boards["main"])
    rb["meta"]["stage"] = 5
    rb["meta"]["locked"] = {"before": False, "after": False}
    rz = lambda st, w, board="after": {"op": "resize", "board": board, "stage": st, "width": w}  # noqa: E731
    width_of = lambda b, st, w="after": ((b["boards"][w]["layout"].get("width") or {}).get(st))  # noqa: E731
    # a refusal only counts when the same op, valid, is taken: an unknown op is refused too
    takes = lambda: apply_ops(rb, [rz("S6", 300)], "owner")[0] == "ok"  # noqa: E731

    def pp27a():
        out = {}
        for actor in ("owner", "session"):
            st_, res, mutated = apply_ops(rb, [rz("S6", 300)], actor)
            nb = res[0] if st_ == "ok" else None
            out[actor] = (st_, nb and width_of(nb, "S6"), nb and nb["rev"], nb and (nb.get("history") or [{}])[-1].get("fields"))
        ok = all(v[0] == "ok" and v[1] == 300 and v[2] == rb["rev"] + 1 and "after:width:S6.width" in (v[3] or []) for v in out.values())
        return ok, out
    pp("PP-27a [14.3] resize is open to owner and session: it sets layout.width, moves rev by one and records after:width:<stage>.width", pp27a)

    def pp27b():
        st_, res, _ = apply_ops(rb, [rz("S6", 300)], "owner")
        nb = res[0] if st_ == "ok" else None
        if not nb:
            return False, (st_, res)
        st2, res2, _ = apply_ops(nb, [rz("S6", None)], "owner")
        return st2 == "ok" and width_of(res2[0], "S6") is None, (st2, res2[0]["boards"]["after"]["layout"].get("width") if st2 == "ok" else res2)
    pp("PP-27b [14.3] a resize to null removes the stage's entry", pp27b)

    def pp27c():
        cases = {"a stage of the other board": rz("S1", 300), "width 100": rz("S6", 100), "width 641": rz("S6", 641),
                 "a string width": rz("S6", "300"), "a fraction": rz("S6", 300.5), "no such stage": rz("S99", 300)}
        got = {k: apply_ops(rb, [op], "owner")[:2] for k, op in cases.items()}
        return takes() and all(v[0] == "refused" and v[1] == "invalid" for v in got.values()), {"valid resize taken": takes(), "refusals": {k: v[1] for k, v in got.items()}}
    pp("PP-27c [14.3] resize refuses, invalid: a stage not on that board, a width outside 244 to 640, a width that is not an integer", pp27c)

    def pp27d():
        lk = copy.deepcopy(rb)
        lk["meta"]["locked"] = {"before": False, "after": True}
        st_, kind, payload = apply_ops(lk, [rz("S6", 300)], "owner")
        return takes() and st_ == "refused" and kind == "locked", (takes(), st_, kind, payload)
    pp("PP-27d [14.3] resize on a locked board is refused: locked", pp27d)

    def pp27e():
        st_, kind, payload = apply_ops(rb, [rz("S6", 300)], "standin")
        return takes() and st_ == "refused" and kind == "invalid", (takes(), st_, kind, payload)
    pp("PP-27e [14.3, v5.6.0] there is no stand-in actor: a resize as standin is refused, invalid", pp27e)

    def pp27f():
        st_, res, _ = apply_ops(rb, [rz("S6", 300)], "owner", rev=rb["rev"])
        b1 = res[0] if st_ == "ok" else None
        if not b1:
            return False, (st_, res)
        st2, res2, _ = apply_ops(b1, [rz("S7", 400)], "owner", rev=rb["rev"])
        st3, kind3, _ = apply_ops(b1, [rz("S6", 500)], "owner", rev=rb["rev"])
        ok = st2 == "ok" and width_of(res2[0], "S6") == 300 and width_of(res2[0], "S7") == 400 and st3 == "refused" and kind3 == "conflict"
        return ok, (st2, st3, kind3)
    pp("PP-27f [14.3] merge by field: two resizes of different stages from one rev both land; the same stage from the older rev conflicts", pp27f)

    def pp27g():
        st_, res, _ = apply_ops(rb, [rz("S6", 300)], "owner")
        b1 = res[0] if st_ == "ok" else None
        if not b1:
            return False, (st_, res)
        st2, res2, _ = apply_ops(b1, [rz("S6", 300)], "owner")
        return st2 == "ok" and res2[0]["rev"] == b1["rev"] and len(res2[0].get("history") or []) == len(b1.get("history") or []), (st2, res2[0]["rev"] if st2 == "ok" else res2)
    pp("PP-27g [14.3, 13.14 item 3] a resize to the width already held changes nothing and leaves rev as it was", pp27g)

    # ---- filed pages ----------------------------------------------------------------------------------
    rc, out, fmain = pp_render(os.path.join(P, "rv"), boards["main"])
    main_block = _block(read(fmain)) if os.path.isfile(fmain) else None
    rc2, out2, fnv = pp_render(os.path.join(P, "nv"), boards["no-vault"], vault=False)
    nv_block = _block(read(fnv)) if os.path.isfile(fnv) else None
    check("PP setup: the main and no-vault fixtures render into filed pages", main_block is not None and nv_block is not None, (out[-200:], out2[-200:]))
    if main_block is None or nv_block is None:
        return
    mb = main_block["board"]
    mpr = main_block["printed"]

    def pp50():
        duty = mpr.get("duty") or {}
        lab = labels or load(DUTY)
        pair = lambda v: isinstance(v, dict) and set(v) == {"en", "zh"}  # noqa: E731
        ids = [s["id"] for w in ("before", "after") for s in mb["boards"][w]["steps"]]
        bad = [i for i in ids if not isinstance(duty.get(i), dict) or set(duty[i]) != {"r", "a", "c", "i"} or not all(pair(duty[i][k]) for k in "raci")]
        w_ok = (duty.get("T10") or {}).get("r", {}).get("en") == lab["r"]["Watcher"]["en"]
        ci_ok = not bad and all(duty[i]["c"] == lab["c"] and duty[i]["i"] == lab["i"] for i in ids)
        none_ok = not bad and all(duty[s["id"]]["a"] == lab["a"]["none"] for s in mb["boards"]["after"]["steps"] if s["hand"] == "-" and not s.get("class"))
        cls_ok = not bad and all(duty[s["id"]]["a"] != lab["a"]["none"] for s in mb["boards"]["after"]["steps"] if s.get("class"))
        nduty = nv_block["printed"].get("duty") or {}
        nids = [s["id"] for w in ("before", "after") for s in nv_block["board"]["boards"][w]["steps"]]
        n_ok = bool(nduty) and all(i in nduty for i in nids) and not pp_leaks(json.dumps(nduty, ensure_ascii=False))
        return not bad and w_ok and ci_ok and none_ok and cls_ok and n_ok, \
            {"steps without r, a, c, i each en and zh": bad[:5], "watcher r.en": w_ok, "c and i are the file's": ci_ok,
             "no class: the none row": none_ok, "a class: not the none row": cls_ok, "no vault": n_ok}
    pp("PP-50 [14.5, lead ruling 2026-12-05] printed.duty holds r, a, c and i for every step of both boards, a never null (the none row without a class); a Watcher's r.en is the file's; no vault word without a vault", pp50)

    def pp58a():
        ND = make_folder(os.path.join(P, "nv-canvas"), fixture_board(os.path.join(FX, "rules", "BASE.no-vault.json")), stage=3)
        rc_, out_ = run([SOPBOARD, "canvas", ND])
        page = read(os.path.join(ND, "canvas.html")) if rc_ == 0 else ""
        filed = read(fnv)
        dictionary = pp_cjk(re.sub(r'<script type="application/json" id="studio-data">.*?</script>', "", page, flags=re.S))
        return rc_ == 0 and dictionary and not pp_leaks(page) and not pp_leaks(filed) and "data-machine-lane" not in page and "data-machine-lane" not in filed, \
            {"Chinese dictionary in the canvas": dictionary, "canvas": pp_leaks(page) or out_[-200:], "filed": pp_leaks(filed),
             "machine lane text": ["canvas"] * ("data-machine-lane" in page) + ["filed"] * ("data-machine-lane" in filed)}
    pp("PP-58a [14.7, 14.4, v5.6.0] the no-vault canvas carries its Chinese dictionary, and it and the filed no-vault file hold none of the vault words, Chinese ones (机器 机器人 确认卡 批核卡 飞书) included, and no data-machine-lane", pp58a)

    state = {}

    def pp29():
        wb = copy.deepcopy(boards["main"])
        wb["boards"]["after"]["layout"]["width"] = {"S7": 333}
        rc_, out_, page = pp_render(os.path.join(P, "width"), wb)
        one = read(page) if os.path.isfile(page) else ""
        blk = _block(one) if one else None
        aw = (((blk or {}).get("board") or {}).get("boards", {}).get("after", {}).get("layout") or {}).get("width")
        run([SOPFLOW, "render", os.path.join(P, "width", SOP_REL, NOTE + ".md"), page, "--vault", os.path.join(P, "width"), "--date", DATE])
        state["width_page"] = page
        return rc_ == 0 and aw == {"S7": 333} and read(page) == one, (rc_, aw, out_[-200:])
    pp("PP-29a [14.3] render writes layout.width into the filed page's data block, and rendering twice gives the same file", pp29)



class _OnlyDone(Exception):
    """`--only pp` or `--only editor` ran its part; the rest of the run is skipped."""


# ================================================================== the run

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="sop-studio-accept-")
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
                st_, res, mutated = apply_ops(base, ops, "owner")
                check("6c the owner may %s" % label, st_ == "ok" and not mutated, (st_, res))
            st_, kind, payload = apply_ops(base, ok_cases[0][1], "standin")
            check("6d [v5.6.0] the stand-in actor is gone: apply_ops refuses actor standin as invalid",
                  st_ == "refused" and kind == "invalid", (st_, kind, payload))
            st_, kind, payload = apply_ops(base, [{"op": "reply", "id": "m1", "text": "hi"}], "session")
            check("6d2b [v5.6.0] the reply op is gone: refused as an unknown op", st_ == "refused" and kind == "invalid", (st_, kind, payload))
            st_, res, _ = apply_ops(base, [{"op": "set", "id": "T3", "field": "class", "value": ["money"]}], "owner")
            check("6d2 [13.16 item 5] the owner may set class as an array", st_ == "ok" and step_of(res[0], "T3")["class"] == ["money"], (st_, res))
            for actor in ("owner",):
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
            for actor in ("session", "owner"):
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
                for actor in ("owner",):
                    st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": field, "value": value}], actor)
                    check("13.21a %s may not set meta %s" % (actor, field), st_ == "refused", (st_, kind))
            gaps = [{"id": "G1", "what": "DO 号码跳号, 没人对", "noticed": "客户自己说没收到货"}]
            st_, kind, payload = apply_ops(b0, [{"op": "set", "id": "meta", "field": "gaps", "value": gaps}], "session")
            check("13.21a gaps are refused once the Before is locked", st_ == "refused" and kind == "locked", (st_, kind, payload))
            st_, res, _ = apply_ops(_with(b0, lock_before=False), [{"op": "set", "id": "meta", "field": "gaps", "value": gaps}], "session")
            check("13.21a gaps are set while the Before is open", st_ == "ok" and res[0]["gaps"] == gaps, (st_, res if st_ != "ok" else ""))
            st_, res, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": "stage", "value": 5}], "session")
            check("13.21b the session sets meta.stage (the stage in progress)", st_ == "ok" and res[0]["meta"]["stage"] == 5, (st_, res if st_ != "ok" else ""))
            for actor in ("owner",):
                st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": "stage", "value": 5}], actor)
                check("13.21b %s may not set meta.stage" % actor, st_ == "refused", (st_, kind))
            st_, kind, _ = apply_ops(b0, [{"op": "set", "id": "meta", "field": "stage", "value": 9}], "session")
            check("13.21b meta.stage outside 3 to 7 is refused", st_ == "refused", (st_, kind))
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
            for actor in ("owner",):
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

        with section("13.21 hooks retired"):
            sk = read(os.path.join(SKILL, "SKILL.md"))
            fm = sk.split("\n---", 1)[0]
            check("13.21e [v5.6.0] SKILL.md's frontmatter carries no hooks (the canvas has no live link)",
                  "hooks:" not in fm and "stop_listen" not in fm and "turn_start" not in fm, fm[-300:])
            for name in ("stop_listen.py", "turn_start.py"):
                p_ = subprocess.run([sys.executable, os.path.join(SKILL, "studio", "hooks", name)], capture_output=True, text=True, timeout=30, input="{}")
                check("13.21f [v5.6.0] the retired hook file %s is a stub: prints {} and exits 0 (an old Codex hooks.json keeps working)" % name,
                      p_.returncode == 0 and p_.stdout.strip() == "{}" and not p_.stderr, (p_.returncode, p_.stdout, p_.stderr))

        # the session's verbs, through sopboard.py in its own process ------------------------------------
        D = make_folder(os.path.join(tmp, "cli-vault", "00_Inbox"), fixture_board(os.path.join(FX, "rules", "BASE.vault.json")))
        with section("13.18 history across processes"):
            rold = load(os.path.join(D, "board.json"))["rev"]
            rc, out = run([SOPBOARD, "apply", D, json.dumps([{"op": "set", "id": "T4", "field": "done", "value": "会话先改"}])])
            hist = load(os.path.join(D, "board.json")).get("history") or []
            check("6u [13.18] the board carries its own history: {rev, actor, fields} per accepted call, the session's last",
                  rc == 0 and hist and hist[-1].get("actor") == "session" and "T4.done" in (hist[-1].get("fields") or []) and len(hist) <= 500
                  and hist[-1].get("rev") == rold + 1, (out[-200:], hist[-2:]))

        with section("7 locks"):
            r0 = load(os.path.join(D, "board.json"))["rev"]
            rc, out = run([SOPBOARD, "lock", D, "before"])
            bj = load(os.path.join(D, "board.json"))
            check("7a [13.15] sopboard.py lock before marks meta.locked.before through the lock op, and rev moves by one",
                  rc == 0 and bj["meta"]["locked"]["before"] is True and bj["rev"] == r0 + 1, out[-200:])
            h = md5(os.path.join(D, "board.json"))
            rc, out = run([SOPBOARD, "apply", D, json.dumps([{"op": "move", "id": "T1", "lane": "L2", "stage": "S2", "slot": 0}])])
            check("7c the session's op on the locked Before is refused and writes nothing", rc != 0 and md5(os.path.join(D, "board.json")) == h, out[-200:])
            rc, out = run([SOPBOARD, "apply", D, json.dumps([{"op": "set", "id": "T3", "field": "done", "value": "后面还开着"}])])
            check("7d the After stays open", rc == 0, out[-200:])
            rc, out = run([SOPBOARD, "unlock", D, "before"])
            rc2, out2 = run([SOPBOARD, "apply", D, json.dumps([{"op": "set", "id": "T1", "field": "done", "value": "开了"}])])
            check("7e unlock: the Before takes ops again", rc == 0 and rc2 == 0, (out[-200:], out2[-200:]))

        # 8. no vault --------------------------------------------------------------------------------
        with section("8 no vault"):
            ND = make_folder(os.path.join(tmp, "nv-canvas"), fixture_board(os.path.join(FX, "rules", "BASE.no-vault.json")))
            rc, out = run([SOPBOARD, "canvas", ND])
            page = read(os.path.join(ND, "canvas.html")) if rc == 0 else ""
            check("8a [Plan 7.4 item 8] the canvas written for a no-vault board has no Session, bot, Lark, Data Hub, Watcher, Pipe in its source",
                  rc == 0 and page and not vault_leaks(page), vault_leaks(page) if page else out[-200:])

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
            check("Q2 [13.22 item 7, v5.6.0] a person is one name on both boards: renaming a shared lane id from either board renames both",
                  names == ["Mei Ling", "Mei Ling"], (st_, names))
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
            check("12  headless Chrome not found: read-only page checks SKIPPED (not passed)", True)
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

        with section("PP source and data"):
            pp_part(tmp, boards)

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
            with open(INDEX, encoding="utf-8") as fh:
                page = fh.read()
            check("13f the board row is pinned to the flexible grid track, so a hidden machine strip cannot collapse it",
                  re.search(r"#main\{grid-row:3;", page) is not None)

    except _OnlyDone:
        pass
    finally:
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
    print("Green means the code holds the contract's shape. A real sitting run by a clean session is the only proof the canvas can be used; this script is not that.")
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
