#!/usr/bin/env python3
"""
sopboard.py: the SOP board: its rules, its operations, the canvas, and the
printers between the board and the note's tables.

THE BOARD
    One JSON file holds the Before and the After board of one SOP
    (canvas/board.schema.json). During the sitting the board is the living
    draft; the note's tables are printed from it at each lock and at the
    finish. After the finish the note's tables are the source, and the filed
    board.json beside the note holds only what the tables do not carry
    (lane order, columns and their widths, slots, each hand-off's Via,
    lane sub-kinds).

WHAT IT DOES
    lint      the findings for one board: every rule in references/rules.json
    tables    board to the note's tables, written into draft.md (or a note):
              the region from **Trigger** to the end of ## Known unresolved
    board     a note (and its filed board.json, when there is one) to a board
    platform  the platforms.json entries for some software, or the fallback
              with the three questions for the vendor
    land      a landing rewrite, on the owner's yes: the Before step matching
              an After step is rewritten to read as it, or a Before step the
              After removed is deleted; board.json follows and the map is
              reprinted. Refused when nothing matches or the machine is not built
    buildpack <sop_home>/<Process-Name>/Build-Pack.md, whole, every time
    new       the working folder's first board.json, both boards empty
    canvas    <folder>/canvas.html, the page the owner plays on, from board.json
    apply     the session's own changes to board.json, as a JSON op list
    canvas-in the owner's Copy block: checked, replayed through apply_ops, taken
    lock      a board becomes view only (unlock opens it again); the session only

    Two calls other scripts use: lint(board, mode) -> [finding] and
    apply_ops(board, ops, actor) -> (board, changed_ids). sopflow.py check
    calls lint on the note; sopflow.py render calls render_page here.

USAGE
    python3 sopboard.py lint <board.json> [--mode vault|no-vault] [--json]
    python3 sopboard.py tables <board.json> <draft.md>
    python3 sopboard.py board <note.md> [<board.json>] -o <out.json> [--vault DIR]
    python3 sopboard.py platform <name> [<name> ...]
    python3 sopboard.py land <note.md> <After step number> [--vault DIR] [--built-state FILE]
    python3 sopboard.py land <note.md> --removed <Before step number> [--vault DIR]
    python3 sopboard.py buildpack <note.md> [--vault DIR] [--built-state FILE]
    python3 sopboard.py new <folder> --mode vault|no-vault
    python3 sopboard.py canvas <folder> [--open]
    python3 sopboard.py apply <folder> '<json ops>' [--pressed]
    python3 sopboard.py canvas-in <folder> [--file F]
    python3 sopboard.py lock <folder> before|after
    python3 sopboard.py unlock <folder> before|after

EXIT CODES
    0  done (findings may still be printed)
    1  the input breaks a rule (lint: a floor finding; board: the note has errors)
    2  the files could not be read
    canvas-in and apply only:
    3  the Copy block is cut off, mangled or fails its sum
    4  the block is from another SOP (uid)
    5  an older copy than the one already taken
    6  stale: Claude changed the board since that file was written
    7  a change the rules refuse
    8  the self-check: replaying the changes does not give the pasted board

Standard library only. No network.
"""

import argparse
import copy
import datetime
import heapq
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
RULES_PATH = os.path.join(SKILL, "references", "rules.json")
PLATFORMS_PATH = os.path.join(SKILL, "references", "platforms.json")
DUTY_PATH = os.path.join(SKILL, "references", "duty-labels.json")
PAGE_PATH = os.path.join(SKILL, "canvas", "template.html")
SCHEMA_PATH = os.path.join(SKILL, "canvas", "board.schema.json")
GENERATOR = "sopboard 1"

DATA_HUB = "Data Hub"
EMPTY = ("", "-")
NOWHERE = "nowhere written down"
PER_RECORD = "every record"
HANDS = ("-", "Session", "Gate bot", "Watcher")
MACHINE_HANDS = ("Session", "Gate bot", "Watcher")
CLASSES = ("money", "outward", "approve")
ROUTES = ("-", "api", "auto-export", "manual-export", "unknown", "none")
PIPE_ROUTES = ("api", "auto-export", "manual-export")
WIDTH_MIN, WIDTH_MAX = 244, 640  # a stage's sub-column width on the page, in px (layout.width)
NAME_BREAKERS = (",", ";", "，", "、", "(", ")", "[", "]", "|")  # a record name holding one cannot be read back
LANE_SYS = ("data-hub", "outside", "channel", "intake", "today")
ROLES = ("owner", "super-admin", "lead", "manager", "staff", "")
RANK = {"owner": 5, "super-admin": 3, "lead": 3, "manager": 2, "staff": 1, "": 1}
SEVERITY_ORDER = {"floor": 0, "warn": 1, "note": 2}

STEP_HEADER = "| # | Step | R | A | C | I | Done looks like | Read first |"
STEP_SEP = "|---|---|---|---|---|---|---|---|"
GAP_HEADER = "| Gap today | Noticed only when |"
GAP_SEP = "|---|---|"
FLOW_HEADER = {"vault": "| Step | Hand | Writes | Reads | Class |", "no-vault": "| Step | Writes | Reads | Class |"}
FLOW_SEP = {"vault": "|---|---|---|---|---|", "no-vault": "|---|---|---|---|"}
REC_HEADER = {"vault": "| Record | Born in | Reaches the Data Hub by |", "no-vault": "| Record | Born in |"}
REC_SEP = {"vault": "|---|---|---|", "no-vault": "|---|---|"}

# finalize.md section 3 and data-flow.md section 1, word for word
SENTENCE = {
    "vault": "The step table above is the Before: how the work is done today, and what staff follow until something lands. The After below is the decided new way; `## Data flow` and `## Records` belong to its steps. The day something lands (a machine is installed, or people really work the new way), the matching Before step is rewritten to read exactly as its After step.",
    "no-vault": "The step table above is the Before: how the work is done today, and what staff follow until something lands. The After below is the decided new way; the two tables after it belong to its steps and say where each record lives and which steps touch money or leave the company. The day people really work the new way, the matching Before step is rewritten to read exactly as its After step.",
}

SECTION_ORDER = ("when this runs", "after", "data flow", "records", "only the owner can do",
                 "special cases", "known unresolved", "company layer", "attachments")
SECTION_TITLE = {"when this runs": "When this runs", "after": "After", "data flow": "Data flow",
                 "records": "Records", "only the owner can do": "Only the owner can do",
                 "special cases": "Special cases", "known unresolved": "Known unresolved"}

# the three questions for a vendor
VENDOR_QUESTIONS = (
    "Is there an API a customer like me can switch on, and on which plan?",
    "Can it export a file on its own schedule, and in what format?",
    "Do your terms allow a program to read my own account?",
)

# chat apps a Gate bot step may keep a person on (sopflow.py CHAT_APPS, unchanged)
CHAT_APPS = ("WhatsApp", "Telegram", "WeChat", "微信", "LINE", "Messenger", "Signal", "Viber", "iMessage", "SMS", "短信")


def relay_re():
    """LINK-RELAY's closed word list, read from its rules.json entry."""
    words = rules()["LINK-RELAY"].get("words", [])
    parts = [(r"\b%s\b" % re.escape(w)) if w.isascii() else re.escape(w) for w in sorted(words, key=len, reverse=True)]
    return re.compile("|".join(parts) or r"(?!x)x", re.I)


class OpRefused(Exception):
    """An apply_ops call that lands nothing. kind is one of
    conflict, locked, needs-press or invalid (an op that does not read).
    payload is a dict: {"conflict": [{"id", "field", "current"}]},
    {"locked": "before"}, {"ids": [...]} or {"error": text}."""

    def __init__(self, kind, payload):
        Exception.__init__(self, "%s: %s" % (kind, json.dumps(payload, ensure_ascii=False)))
        self.kind = kind
        self.payload = payload


HISTORY_KEEP = 500  # entries of board["history"] kept


# ---------------------------------------------------------------- small helpers

def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip()).lower()


def strip_link(s):
    m = re.match(r"^\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]$", (s or "").strip())
    return m.group(1).strip() if m else (s or "").strip()


def same_person(a, b):
    return bool(norm(strip_link(a))) and norm(strip_link(a)) == norm(strip_link(b))


def idnum(x):
    m = re.match(r"^[A-Z](\d+)$", x or "")
    return int(m.group(1)) if m else 0


def _sf():
    """sopflow.py, the note parser, imported on first use (it imports this file)."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import sopflow
    return sopflow


_RULES = None


def rules():
    global _RULES
    if _RULES is None:
        _RULES = {}
        for r in json.loads(read_text(RULES_PATH)):
            _RULES[r["id"]] = r
    return _RULES


_DUTY = None


def duty_labels():
    """references/duty-labels.json: the words on a step's R and A pills."""
    global _DUTY
    if _DUTY is None:
        _DUTY = json.loads(read_text(DUTY_PATH))
    return _DUTY


def load_platforms(path=None):
    """The platforms.json entries, or [] when the file is not there yet."""
    path = path or PLATFORMS_PATH
    if not os.path.isfile(path):
        return []
    try:
        data = json.loads(read_text(path))
    except (OSError, ValueError):
        return []
    if isinstance(data, dict):
        data = data.get("entries", [])
    return [e for e in data if isinstance(e, dict) and e.get("name")]


def finding(rule_id, board, target, variant=None, severity=None, **kw):
    r = rules()[rule_id]
    src = r.get("variants", {}).get(variant, r) if variant else r
    return {"rule": rule_id, "severity": severity or src.get("severity") or r["severity"],
            "board": board, "target": target,
            "en": src["en"].format(**kw), "zh": src["zh"].format(**kw)}


# ---------------------------------------------------------------- reading a board

def stage_order(b):
    want = list(b.get("layout", {}).get("order", {}).get("stages", []) or [])
    have = [s["id"] for s in b.get("stages", [])]
    out = [x for x in want if x in have]
    return out + [x for x in have if x not in out]


def lane_order(b):
    want = list(b.get("layout", {}).get("order", {}).get("lanes", []) or [])
    have = [l["id"] for l in b.get("lanes", [])]
    out = [x for x in want if x in have]
    return out + [x for x in have if x not in out]


def flow_order(b):
    """Step ids in flow order: from the steps with no incoming link, along
    the links (a rework link does not count), ties broken by stage order,
    then slot. A loop that never comes free is cut at its earliest step."""
    sx = {sid: i for i, sid in enumerate(stage_order(b))}
    slot = b.get("layout", {}).get("slot", {}) or {}
    ids = [s["id"] for s in b.get("steps", [])]
    pos = {s["id"]: (sx.get(s.get("stage"), 10 ** 6), slot.get(s["id"], 0), idnum(s["id"])) for s in b.get("steps", [])}
    indeg = {i: 0 for i in ids}
    succ = {i: [] for i in ids}
    for k in b.get("links", []):
        if k.get("kind") == "rework" or k.get("from") not in succ or k.get("to") not in indeg or k["from"] == k["to"]:
            continue
        succ[k["from"]].append(k["to"])
        indeg[k["to"]] += 1
    heap = [(pos[i], i) for i in ids if indeg[i] == 0]
    heapq.heapify(heap)
    out, seen = [], set()
    while len(out) < len(ids):
        if not heap:
            rest = sorted((pos[i], i) for i in ids if i not in seen)
            heap = [rest[0]]
        _, i = heapq.heappop(heap)
        if i in seen:
            continue
        seen.add(i)
        out.append(i)
        for j in succ[i]:
            indeg[j] -= 1
            if indeg[j] <= 0 and j not in seen:
                heapq.heappush(heap, (pos[j], j))
    return out


class View:
    """One board, indexed."""

    def __init__(self, board, which):
        self.board = board
        self.which = which
        self.b = board["boards"][which]
        self.lanes = {l["id"]: l for l in self.b.get("lanes", [])}
        self.steps = {s["id"]: s for s in self.b.get("steps", [])}
        self.order = flow_order(self.b)
        self.num = {sid: i + 1 for i, sid in enumerate(self.order)}
        self.ins = {sid: [] for sid in self.steps}
        self.outs = {sid: [] for sid in self.steps}
        for k in self.b.get("links", []):
            if k.get("to") in self.ins:
                self.ins[k["to"]].append(k)
            if k.get("from") in self.outs:
                self.outs[k["from"]].append(k)

    def r_name(self, s):
        return self.lanes.get(s.get("lane"), {}).get("name", "")

    def r_role(self, s):
        return self.lanes.get(s.get("lane"), {}).get("role", "") or ""

    def person_lane(self, name):
        for l in self.b.get("lanes", []):
            if l.get("kind") == "person" and same_person(l.get("name"), name):
                return l
        return None


def all_lanes(board):
    out = {}
    for which in ("before", "after"):
        for l in board["boards"][which].get("lanes", []):
            out[l["id"]] = l
    return out


def owner_name(board):
    return all_lanes(board).get(board["meta"].get("owner_lane"), {}).get("name", "")


def record_index(board):
    return {r["id"]: r for r in board.get("records", [])}


def born_lane(board, rec):
    return all_lanes(board).get(rec.get("born_in"), {})


def born_outside(board, rec):
    return born_lane(board, rec).get("sys") == "outside"


def is_hub_record(board, rec):
    return born_lane(board, rec).get("sys") == "data-hub"


def home_routes(board, rec):
    """The routes that agree with a record's present home: `-` for the Data
    Hub, the other five elsewhere. ROUTE-HOME-MISMATCH and the page's route
    list (record_edit) both read it."""
    if is_hub_record(board, rec):
        return ["-"]
    return [r for r in ROUTES if r != "-"]


def born_label(board, rec, mode):
    lane = born_lane(board, rec)
    if lane.get("sys") == "data-hub":
        return DATA_HUB
    return lane.get("it_page") or lane.get("name", "")


def derived_external(board, s):
    """`external`, never stored: hand is not `-` and some write's record
    is born in an `outside` lane."""
    if s.get("hand", "-") == "-":
        return False
    recs = record_index(board)
    return any(born_outside(board, recs[w["record"]]) for w in s.get("writes", []) if w.get("record") in recs)


def hand_label(s, mode):
    hand = s.get("hand", "-") or "-"
    name = s.get("hand_name", "") or ""
    if hand == "Gate bot":
        return "Gate bot @ %s" % name if name else "Gate bot"
    if hand == "Watcher":
        out = "Watcher @ %s" % name
        if mode == "vault" and s.get("batch"):
            out += " · batch: %s" % s["batch"]
        return out
    return hand


def fmt_write(board, w):
    rec = record_index(board).get(w.get("record"), {})
    return "%s %s%s%s" % (w.get("verb"), rec.get("name", w.get("record")),
                          " (%s)" % w["field"] if w.get("field") else "",
                          " in %s" % w["in"] if w.get("in") else "")


def fmt_read(board, r):
    rec = record_index(board).get(r.get("record"), {})
    return "%s%s" % (rec.get("name", r.get("record")), " [%s]" % r["view"] if r.get("view") else "")


# ---------------------------------------------------------------- lint

def lint(board, mode=None, ctx=None):
    """Every rule of references/rules.json on one board file. ctx (optional,
    the server never passes it): `built` a sopflow BuiltState (FLOOR-LOOSER
    needs the Table Registry), `platforms` the entries (default: the shipped
    file), `from_note` True when the board was rebuilt from a filed note
    (LINK-ORPHAN and LINK-DEAD-END do not run then)."""
    ctx = ctx or {}
    mode = mode or board["meta"].get("mode", "vault")
    plats = ctx.get("platforms")
    if plats is None:
        plats = load_platforms()
    out = []
    before, after = View(board, "before"), View(board, "after")
    out += _lint_links(board, before, ctx)
    out += _lint_links(board, after, ctx)
    out += _lint_before(board, before)
    out += _lint_after(board, after, mode, ctx, plats)
    out += _lint_load(board, before, after, mode)
    out += _lint_novault(board, before, after)
    res, seen = [], set()
    for f in out:
        ap = rules()[f["rule"]]["applies"]
        if ap["mode"] != "both" and ap["mode"] != mode:
            continue
        if ap["board"] != "both" and f["board"] and ap["board"] != f["board"]:
            continue
        key = (f["rule"], f["board"], f["target"], f["en"])
        if key in seen:
            continue
        seen.add(key)
        res.append(f)
    return res


def hand_off_loops(v):
    """Groups of two or more steps that reach each other along hand-off
    lines (rework lines and a step's line to itself do not count): the
    strongly connected components, each as a list of step ids."""
    succ = {sid: [] for sid in v.steps}
    for k in v.b.get("links", []):
        if k.get("kind") != "rework" and k.get("from") in succ and k.get("to") in succ and k["from"] != k["to"]:
            succ[k["from"]].append(k["to"])
    index, low, on, stack, out, n = {}, {}, set(), [], [], [0]
    for root in v.order:
        if root in index:
            continue
        work = [(root, iter(succ[root]))]
        index[root] = low[root] = n[0]
        n[0] += 1
        stack.append(root)
        on.add(root)
        while work:
            node, it = work[-1]
            nxt = next(it, None)
            if nxt is None:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    comp = []
                    while True:
                        x = stack.pop()
                        on.discard(x)
                        comp.append(x)
                        if x == node:
                            break
                    if len(comp) > 1:
                        out.append(comp)
            elif nxt not in index:
                index[nxt] = low[nxt] = n[0]
                n[0] += 1
                stack.append(nxt)
                on.add(nxt)
                work.append((nxt, iter(succ[nxt])))
            elif nxt in on:
                low[node] = min(low[node], index[nxt])
    return out


def _lint_links(board, v, ctx):
    out = []
    w = v.which
    for sid in v.order:
        s = v.steps[sid]
        if not ctx.get("from_note"):
            if not v.outs[sid] and sid != v.order[-1]:
                out.append(finding("LINK-DEAD-END", w, sid, n=v.num[sid], bd=w.capitalize()))
            if not v.ins[sid] and sid != v.order[0]:
                out.append(finding("LINK-ORPHAN", w, sid, n=v.num[sid], bd=w.capitalize()))
        if w == "before":
            hand_ins = [k for k in v.ins[sid]]
            hand_outs = [k for k in v.outs[sid]]
            if (v.lanes.get(s.get("lane"), {}).get("kind") == "person" and len(hand_ins) == 1 and len(hand_outs) == 1
                    and not s.get("writes") and relay_re().search(s.get("text", ""))):
                out.append(finding("LINK-RELAY", w, sid, n=v.num[sid], who=v.r_name(s)))
    for loop in hand_off_loops(v):
        nums = sorted(v.num[x] for x in loop)
        first = min(loop, key=lambda x: v.num[x])
        en = ", ".join(str(n) for n in nums[:-1]) + " and %d" % nums[-1]
        out.append(finding("LINK-CYCLE", w, first, bd=w.capitalize(), steps=en, zsteps="、".join(str(n) for n in nums)))
    for k in v.b.get("links", []):
        a, b = v.steps.get(k.get("from")), v.steps.get(k.get("to"))
        if a and b and a.get("lane") != b.get("lane") and not (k.get("via") or "").strip():
            out.append(finding("LINK-NO-VIA", w, k["id"], bd=w.capitalize(), a=v.num[a["id"]], b=v.num[b["id"]],
                               src=v.r_name(a), dst=v.r_name(b)))
    return out


def _lint_before(board, v):
    out = []
    for sid in v.order:
        s = v.steps[sid]
        if norm(s.get("system", "")) == NOWHERE:
            out.append(finding("REC-NOWHERE", "before", sid, n=v.num[sid], who=v.r_name(s)))
    return out


def _rank_of_name(v, board, name):
    """(rank, known): the rank of the person lane named `name` on this board;
    a name with no lane is the owner's rank when it is the owner, else unknown."""
    lane = v.person_lane(name)
    if lane is not None:
        return RANK.get(lane.get("role", "") or "", 1), True
    if same_person(name, owner_name(board)):
        return RANK["owner"], True
    return 0, False


def _lint_after(board, v, mode, ctx, plats):
    out = []
    recs = record_index(board)
    lanes = all_lanes(board)
    owner = owner_name(board)
    watcher_sources = [s.get("hand_name", "") for s in v.steps.values() if s.get("hand") == "Watcher" and s.get("hand_name")]
    # records
    seen = {}
    for r in board.get("records", []):
        key = norm(r.get("name"))
        if key in seen and seen[key].get("born_in") != r.get("born_in"):
            out.append(finding("REC-TWO-HOMES", "after", r["id"], record=r.get("name"),
                               a=born_label(board, seen[key], mode), b=born_label(board, r, mode)))
        seen.setdefault(key, r)
        hub = is_hub_record(board, r)
        home = born_lane(board, r)
        if home.get("sys") == "channel":
            out.append(finding("BORN-IN-CHANNEL", "after", r["id"], record=r.get("name"), place=home.get("name", "")))
        elif r.get("route") not in home_routes(board, r) and hub:
            out.append(finding("ROUTE-HOME-MISMATCH", "after", r["id"], variant="hub", record=r.get("name")))
        elif r.get("route") not in home_routes(board, r):
            out.append(finding("ROUTE-HOME-MISMATCH", "after", r["id"], record=r.get("name"),
                               born=strip_link(born_label(board, r, mode))))
        if r.get("route") == "unknown":
            out.append(finding("ROUTE-UNKNOWN", "after", r["id"], record=r.get("name"), place=born_label(board, r, mode)))
    for l in v.b.get("lanes", []):
        if l.get("sys") != "outside":
            continue
        if any(r.get("born_in") == l["id"] for r in board.get("records", [])):
            continue
        if any(rd.get("lane") == l["id"] for s in v.steps.values() for rd in s.get("reads", [])):
            out.append(finding("REC-NO-BIRTH", "after", l["id"], place=l.get("name")))
    # steps
    for sid in v.order:
        s = v.steps[sid]
        n = v.num[sid]
        who = strip_link(v.r_name(s)) or "the person"
        role = v.r_role(s)
        hand = s.get("hand", "-") or "-"
        classes = [c for c in s.get("class", []) if c in CLASSES]
        ext = derived_external(board, s)
        allc = classes + (["external"] if ext else [])
        a = s.get("A", "") or ""
        r_is_owner = role == "owner" or same_person(v.r_name(s), owner)
        a_is_r = bool(a.strip()) and same_person(a, v.r_name(s))
        # P1: a write is made where the record is born (sopflow.py:598, :600 today)
        for w in s.get("writes", []):
            rec = recs.get(w.get("record"))
            if not rec or not w.get("in"):
                continue
            if is_hub_record(board, rec):
                out.append(finding("REC-MIRROR-WRITTEN", "after", sid, variant="hub", n=n, record=rec["name"], place=w["in"]))
            elif norm(strip_link(w["in"])) != norm(strip_link(born_label(board, rec, mode))) and \
                    norm(strip_link(w["in"])) != norm(born_lane(board, rec).get("name", "")):
                out.append(finding("REC-MIRROR-WRITTEN", "after", sid, n=n, record=rec["name"],
                                   born=strip_link(born_label(board, rec, mode)), place=strip_link(w["in"])))
        # P3 hands
        if hand == "Session" and role in ("staff", "manager", ""):
            out.append(finding("HAND-SESSION-STAFF", "after", sid, n=n, who=who, role=role or "staff (none written)"))
        if hand == "Gate bot":
            if owner and same_person(v.r_name(s), owner):
                out.append(finding("HAND-GATE-OWNER", "after", sid, n=n, who=who))
            else:
                text = s.get("text", "")
                if not re.search(r"gate bot|lark|飞书", text, re.I):
                    named = [x for x in CHAT_APPS if (re.search(r"\b%s\b" % re.escape(x), text) if x.isascii() else x in text)]
                    named += [src for src in watcher_sources if src and src in text and src not in named]
                    if named:
                        out.append(finding("HAND-GATE-CHAT", "after", sid, n=n, who=who, apps=" and ".join(named)))
            outside = [recs[w["record"]] for w in s.get("writes", []) if w.get("record") in recs and born_outside(board, recs[w["record"]])]
            if outside:
                places = ", ".join(sorted({strip_link(born_label(board, r, mode)) for r in outside}))
                r_is_owner = bool(owner and same_person(v.r_name(s), owner))
                if r_is_owner and (not a.strip() or a_is_r or same_person(a, owner)):
                    out.append(finding("GATE-EXT-NO-APPROVER", "after", sid, variant="owner", n=n, who=who, place=places, a=a or who))
                elif not a.strip():
                    out.append(finding("GATE-EXT-NO-APPROVER", "after", sid, n=n, who=who, place=places, a="nobody"))
                else:
                    ra, known = _rank_of_name(v, board, a)
                    if not known:
                        out.append(finding("GATE-EXT-NO-APPROVER", "after", sid, variant="unsure", n=n, who=who, place=places, a=a))
                    elif ra <= RANK.get(role, 1) or a_is_r:
                        out.append(finding("GATE-EXT-NO-APPROVER", "after", sid, n=n, who=who, place=places, a=a))
                if not (s.get("menu_action") or "").strip():
                    out.append(finding("GATE-EXT-NOT-ON-MENU", "after", sid, n=n, place=places))
        if hand == "Watcher":
            for w in s.get("writes", []):
                rec = recs.get(w.get("record"))
                if rec and w.get("verb") != "creates":
                    out.append(finding("HAND-WATCHER-CHANGES", "after", sid, n=n, hand=hand_label(s, "no-vault"),
                                       verb=w.get("verb"), record=rec["name"]))
            for w in s.get("writes", []):
                rec = recs.get(w.get("record"))
                if rec and w.get("verb") == "creates" and not is_hub_record(board, rec):
                    born = strip_link(born_label(board, rec, mode))
                    out.append(finding("WATCHER-CREATES-OUTSIDE", "after", sid, n=n, hand=hand_label(s, "no-vault"),
                                       record=rec["name"], born=born))
            if role in ("staff", ""):
                out.append(finding("CONFIRM-STAFF", "after", sid, n=n, who=who))
        # P4 approve
        if hand != "-" and allc and (not a.strip() or (a_is_r and not r_is_owner)):
            out.append(finding("APPROVE-SELF", "after", sid, n=n, who=who, classes=" + ".join(allc),
                               a=a.strip() or "nobody"))
        elif hand != "-" and allc and a.strip() and not r_is_owner:
            # A presses Approve and must be above R (one rank test, owner at the top)
            gate_outside = hand == "Gate bot" and any(born_outside(board, recs[w["record"]])
                                                      for w in s.get("writes", []) if w.get("record") in recs)
            ra, known = _rank_of_name(v, board, a)
            if known and not gate_outside and ra <= RANK.get(role, 1):
                out.append(finding("APPROVE-SELF", "after", sid, variant="rank", n=n, who=who,
                                   classes=" + ".join(allc), a=a.strip()))
        if hand == "-" and allc and a_is_r and not r_is_owner:
            out.append(finding("APPROVE-SELF-BY-HAND", "after", sid, n=n, who=who, classes=" + ".join(allc)))
        if allc and a.strip():
            al = v.person_lane(a)
            if al is not None and (al.get("role", "") or "") in ("staff", ""):
                out.append(finding("APPROVE-STAFF", "after", sid, n=n, a=a.strip(), classes=" + ".join(allc)))
        if hand == "Gate bot" and v.ins[sid]:
            srcs = [v.steps.get(k["from"]) for k in v.ins[sid]]
            if all(x is not None and x.get("hand") == "Watcher" and x.get("lane") != s.get("lane") for x in srcs):
                out.append(finding("SPEAKER-NONE", "after", sid, n=n, who=who,
                                   src=", ".join(str(v.num[x["id"]]) for x in srcs)))
    # P4: a step looser than the Table Registry (sopflow.py:1113 today)
    built = ctx.get("built")
    if built is not None and getattr(built, "connected", False):
        for sid in v.order:
            s = v.steps[sid]
            for w in s.get("writes", []):
                rec = recs.get(w.get("record"))
                if not rec or not is_hub_record(board, rec):
                    continue
                t = built.table(rec["name"])
                if not t:
                    continue
                for ap in t.get("approvals", []) or []:
                    if ap.get("action") != w.get("verb"):
                        continue
                    f = ap.get("field")
                    if f and w.get("field") and norm(f) != norm(w["field"]):
                        continue
                    if "approve" not in s.get("class", []):
                        out.append(finding("FLOOR-LOOSER", "after", sid, n=v.num[sid], verb=w["verb"], record=rec["name"],
                                           field=" (%s)" % w["field"] if w.get("field") else "",
                                           approver=ap.get("approver") or "approver not named",
                                           when=", when %s is true" % ap["when"] if ap.get("when") else ""))
    # P8 platform
    out += _lint_platform(board, v, mode, plats)
    # P9 least change
    if v.order:
        before = View(board, "before")
        today = {norm(s.get("text")) for s in before.steps.values()}
        changed = [sid for sid in v.order if norm(v.steps[sid].get("text")) not in today]
        moved = []
        for sid in v.order:
            s = v.steps[sid]
            if s.get("hand", "-") in MACHINE_HANDS:
                nm = strip_link(v.r_name(s))
                if nm and nm not in moved:
                    moved.append(nm)
        target = (v.person_lane(owner) or {}).get("id") or v.order[0]
        if changed:
            out.append(finding("CHANGE-COUNT", "after", target, changed=len(changed), total=len(v.order),
                           people=", ".join(moved) or "nobody"))
    return out


def match_platform(plats, name):
    """The entry for a software name: exact name or alias first, then the
    longest alias found as a word inside the name. None when unmatched."""
    key = norm(strip_link(name))
    if not key:
        return None
    for e in plats:
        if norm(e["name"]) == key or key in [norm(a) for a in e.get("aliases", [])]:
            return e
    best, blen = None, 0
    for e in plats:
        for a in [e["name"]] + list(e.get("aliases", [])):
            na = norm(a)
            if na and len(na) > blen and re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(na), key):
                best, blen = e, len(na)
    return best


def _lint_platform(board, v, mode, plats):
    out = []
    recs = record_index(board)
    for sid in v.order:
        s = v.steps[sid]
        n = v.num[sid]
        if s.get("hand") == "Watcher":
            soft = s.get("hand_name", "")
            e = match_platform(plats, soft)
            if e is not None and "Watcher" not in (e.get("fits") or []):
                out.append(finding("PLAT-NEVER", "after", sid, what="a Watcher", software=e["name"],
                                   hears=e.get("owner_hears", "")))
        if s.get("hand") in ("Gate bot", "Session"):
            for w in s.get("writes", []):
                rec = recs.get(w.get("record"))
                if not rec or is_hub_record(board, rec):
                    continue
                e = match_platform(plats, rec.get("platform") or born_label(board, rec, mode))
                if e is not None and str(e.get("write", "")).startswith("never"):
                    out.append(finding("PLAT-NEVER", "after", sid, what="a %s write" % s["hand"], software=e["name"],
                                       hears=e.get("owner_hears", "")))
    for r in board.get("records", []):
        if is_hub_record(board, r):
            continue
        e = match_platform(plats, r.get("platform") or born_label(board, r, mode))
        if r.get("route") in PIPE_ROUTES and e is not None and "Pipe" not in (e.get("fits") or []):
            out.append(finding("PLAT-NEVER", "after", r["id"], what="a Pipe", software=e["name"], hears=e.get("owner_hears", "")))
    checked = [e for e in plats if e.get("status") == "checked"]
    unver_lanes = set()
    for l in v.b.get("lanes", []):
        if l.get("sys") in ("outside", "channel") and match_platform(checked, l.get("it_page") or l.get("name")) is None \
                and match_platform(checked, l.get("name")) is None:
            out.append(finding("PLAT-UNVERIFIED", "after", l["id"], software=strip_link(l.get("name"))))
            unver_lanes.add(l["id"])
    for r in board.get("records", []):
        lane = v.lanes.get(r.get("born_in"))
        if not lane or lane.get("sys") not in ("outside", "channel"):
            continue
        named = match_platform(checked, r["platform"]) if r.get("platform") else None
        if r.get("unverified") or (named is None and lane["id"] in unver_lanes):
            out.append(finding("PLAT-UNVERIFIED", "after", r["id"], software=strip_link(r.get("platform") or lane.get("name"))))
    return out


BATCH_WORDS = [
    (re.compile(r"每天\s*(\d+|一|两|二|三|四|五|六)\s*次|一天\s*(\d+|一|两|二|三|四|五|六)\s*次"), None),
    (re.compile(r"(\d+|once|twice|three times|four times)\s*(?:a|per|each)\s*day", re.I), None),
    (re.compile(r"every\s+(\d+)\s+hours?", re.I), "hours"),
    (re.compile(r"每\s*(\d+)\s*(?:个)?小时"), "hours"),
]
CN_NUM = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}
EN_NUM = {"once": 1, "twice": 2, "three times": 3, "four times": 4}


def batches_per_day(words):
    """How many batches a day the batch words say, or None when they do not
    say (every record, or words this parser cannot read)."""
    w = (words or "").strip()
    if not w or norm(w) == PER_RECORD:
        return None
    for rx, kind in BATCH_WORDS:
        m = rx.search(w)
        if not m:
            continue
        g = next((x for x in m.groups() if x), "")
        if kind == "hours":
            h = int(g)
            return 24.0 / h if h else None
        if g.isdigit():
            return float(g)
        return float(CN_NUM.get(g, EN_NUM.get(g.lower(), 0))) or None
    if re.fullmatch(r"每天|daily|every day|once daily", w, re.I):
        return 1.0
    if re.search(r"hourly|每小时", w, re.I):
        return 24.0
    return None


def _lint_load(board, before, after, mode):
    out = []
    # LOAD-CARDS: Watcher cards per presser per day
    if mode == "vault":
        per = {}
        for sid in after.order:
            s = after.steps[sid]
            if s.get("hand") != "Watcher":
                continue
            per.setdefault(s.get("lane"), {}).setdefault(norm(s.get("hand_name")), (s.get("hand_name", ""), s.get("batch", "")))
        for lane_id, ws in per.items():
            who = strip_link(after.lanes.get(lane_id, {}).get("name", ""))
            total, unsure = 0.0, []
            for src, batch in ws.values():
                k = batches_per_day(batch)
                if k is None:
                    unsure.append("%s watcher (%s)" % (src, batch or "no batch yet"))
                else:
                    total += k
            if unsure:
                out.append(finding("LOAD-CARDS", "after", lane_id, variant="unsure", who=who, what="; ".join(unsure)))
            else:
                out.append(finding("LOAD-CARDS", "after", lane_id, who=who, count=("%g" % round(total, 1)),
                                   what=", ".join("%s watcher (%s)" % x for x in ws.values())))
    # LOAD-ONLY-OWNER: on the board its steps belong to
    oo = board.get("only_owner", []) or []
    if oo:
        for v in (before, after):
            mine = [x for x in oo if x.get("step") in v.steps]
            if mine:
                lane = v.person_lane(owner_name(board))
                out.append(finding("LOAD-ONLY-OWNER", v.which, (lane or {}).get("id") or mine[0]["step"],
                                   count=len(mine), steps=", ".join(str(v.num[x["step"]]) for x in mine)))
    # LOAD-BOTTLENECK: three or more other lanes hand off to one person
    for v in (before, after):
        fan = {}
        for k in v.b.get("links", []):
            if k.get("kind") == "rework":
                continue
            a, b = v.steps.get(k.get("from")), v.steps.get(k.get("to"))
            if not a or not b or a.get("lane") == b.get("lane"):
                continue
            if v.lanes.get(b.get("lane"), {}).get("kind") != "person":
                continue
            fan.setdefault(b["lane"], set()).add(a["lane"])
        for lane_id, src in fan.items():
            if len(src) >= 3:
                out.append(finding("LOAD-BOTTLENECK", v.which, lane_id, who=strip_link(v.lanes[lane_id].get("name")),
                                   count=len(src), lanes=", ".join(strip_link(v.lanes[x].get("name")) for x in sorted(src, key=idnum))))
    return out


def _lint_novault(board, before, after):
    out = []
    for v in (before, after):
        for sid in v.order:
            s = v.steps[sid]
            if s.get("hand", "-") not in ("-", ""):
                out.append(finding("NOVAULT-MACHINE-WORD", v.which, sid, what="step %d has the hand %s" % (v.num[sid], s["hand"])))
            if (s.get("menu_action") or "").strip():
                out.append(finding("NOVAULT-MACHINE-WORD", v.which, sid, what="step %d names a menu action" % v.num[sid]))
        for l in v.b.get("lanes", []):
            if l.get("sys") == "data-hub":
                out.append(finding("NOVAULT-MACHINE-WORD", v.which, l["id"], what="the row %s is a Data Hub" % l.get("name")))
    for r in board.get("records", []):
        if r.get("route") not in ("-", "none"):
            out.append(finding("NOVAULT-MACHINE-WORD", "after", r["id"], what="%s reaches somewhere by %s" % (r.get("name"), r.get("route"))))
    return out


def sort_findings(fs):
    return sorted(fs, key=lambda f: (SEVERITY_ORDER.get(f["severity"], 3), 0 if f["board"] == "before" else 1))


# ---------------------------------------------------------------- operations

TEXT_FIELDS = ("text", "done", "read_first", "name", "via", "title")
STEP_FIELDS = ("text", "A", "C", "I", "done", "read_first", "system", "lands_in", "reads_from", "hand", "hand_name", "batch",
               "writes", "reads", "class", "approve_rule", "menu_action")
LANE_FIELDS = ("name", "kind", "sys", "role", "it_page")
RECORD_FIELDS = ("name", "born_in", "route", "platform", "unverified")
META_FIELDS = ("process", "title", "trigger", "finished_when", "owner_lane", "stage", "mode")


def _bad(text):
    raise OpRefused("invalid", {"error": text})


def _locate(board, xid, want=None):
    """(kind, board name or None, object) for an id; `want` (the op's board)
    is searched first, so a person row present on both boards is found on
    the one the op names."""
    if xid == "meta":
        return "meta", None, board["meta"]
    for which in ((want,) if want in ("before", "after") else ()) + ("before", "after"):
        b = board["boards"][which]
        for key, kind in (("steps", "T"), ("lanes", "L"), ("stages", "S"), ("links", "K")):
            for o in b.get(key, []):
                if o.get("id") == xid:
                    return kind, which, o
    for r in board.get("records", []):
        if r.get("id") == xid:
            return "R", "after", r
    for g in board.get("gaps", []):
        if g.get("id") == xid:
            return "G", "before", g
    return None, None, None


def _new_id(board, kind):
    board["hi"][kind] = board["hi"].get(kind, 0) + 1
    return "%s%d" % (kind, board["hi"][kind])


LANE_LISTS = ("lands_in", "reads_from")  # Before only: system lane ids a step lands in / looks things up in
OPTIONAL_STEP = ("system", "lands_in", "reads_from", "hand_name", "batch", "approve_rule", "menu_action")


NAME_WS = re.compile("[\t\n\v\f\r \u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+")
NAME_LINK = re.compile(r"^\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]$")


def nname(s):
    """A row name as two names are compared (the page does exactly this,
    canvas/COPY-FORMAT.md): NFKC, runs of whitespace to one space, trimmed,
    [[link]] brackets off (and trimmed again), lower case."""
    s = NAME_WS.sub(" ", unicodedata.normalize("NFKC", s or "")).strip(" ")
    m = NAME_LINK.match(s)
    if m:
        s = m.group(1).strip(" ")
    return s.lower()


def _split_names(v):
    return [x.strip() for x in re.split(r"[,，、;；]", v or "") if x.strip() and x.strip() != "-"]


def _rename_in_raci(board, old, new, which_boards):
    """A person row renamed: every A, C, I naming it (normalized compare) on
    the given boards follows; new None removes the name (A becomes -)."""
    o = nname(old)
    if not o:
        return
    for which in which_boards:
        for s in board["boards"][which]["steps"]:
            if nname(s.get("A")) == o:
                s["A"] = new if new is not None else "-"
            for f in ("C", "I"):
                parts = _split_names(s.get(f))
                if any(nname(x) == o for x in parts):
                    keep = []
                    for x in parts:
                        if nname(x) == o:
                            if new is not None:
                                keep.append(new)
                        else:
                            keep.append(x)
                    s[f] = ", ".join(keep) if keep else "-"


def _sync_system(board):
    """A Before step with lands_in: its `system` words are made from the row
    names, joined with " + ". With lands_in empty `system` stays free text."""
    b = board["boards"]["before"]
    names = {l["id"]: l["name"] for l in b["lanes"]}
    for s in b["steps"]:
        if s.get("lands_in"):
            s["system"] = " + ".join(names.get(x, x) for x in s["lands_in"])


def _take_id(board, kind, want, other_lane=None):
    """The id an add op makes: its own `id` when above the counter (the
    counter moves up to it), else the next one."""
    if want is None:
        return _new_id(board, kind)
    if not isinstance(want, str) or not re.match(r"^%s[0-9]+$" % kind, want):
        _bad("an id for this add is %s followed by a number" % kind)
    if other_lane:
        return want
    n = idnum(want)
    if n <= board["hi"].get(kind, 0):
        _bad("id %s is not above the counter (%s%d); ids are never reused" % (want, kind, board["hi"].get(kind, 0)))
    board["hi"][kind] = n
    return want


def _check_lane_name(b, value, lid=None, other=None):
    if not isinstance(value, str) or not value.strip():
        _bad("a row has a name")
    if "|" in value or "\n" in value or "\r" in value:
        _bad("a row's name cannot hold a | or a line break")
    for l in b["lanes"]:
        if l["id"] != lid and nname(l["name"]) == nname(value):
            if other:
                _bad("the %s already has a row named `%s`, and this person's row is on both boards; two rows on one board cannot share a name"
                     % (other.capitalize(), l["name"]))
            _bad("a row named `%s` already exists on this board" % l["name"])


def _names_on(board, which, name):
    o = nname(name)
    return any(nname(s.get("A")) == o or any(nname(x) == o for f in ("C", "I") for x in _split_names(s.get(f)))
               for s in board["boards"][which]["steps"])


def _check_step_value(field, value, board=None):
    if field == "hand" and value not in HANDS:
        _bad("hand %r is not one of %s" % (value, ", ".join(HANDS)))
    if field == "class" and (not isinstance(value, list) or any(c not in CLASSES for c in value)):
        _bad("class is a list from money, outward, approve (external is worked out, never written)")
    if field in ("writes", "reads") and not isinstance(value, list):
        _bad("%s is a list" % field)
    if field in ("writes", "reads"):
        if any(not isinstance(x, dict) for x in value):
            _bad("%s is a list of objects, each naming a record" % field)
        have = {r.get("id") for r in (board or {}).get("records", [])}
        for x in value:
            if board is not None and x.get("record") not in have:
                _bad("no such record: %s" % x.get("record"))
    if field == "writes":
        for w in value:
            if w.get("verb") not in ("creates", "changes"):
                _bad("a write's verb is creates or changes")
            w.setdefault("field", "")
            w.setdefault("in", "")
    if field == "reads":
        for r in value:
            r.setdefault("view", "")
            r.setdefault("lane", "")
    if field in LANE_LISTS and (not isinstance(value, list) or any(not isinstance(x, str) or not re.match(r"^L[0-9]+$", x) for x in value)
                                or len(set(value)) != len(value)):
        _bad("%s is a list of system lane ids, each once" % field)
    if field not in ("writes", "reads", "class") + LANE_LISTS and not isinstance(value, str):
        _bad("%s is text" % field)


META_LISTS = ("special_cases", "only_owner", "unresolved", "gaps")


def _birth_lanes(board):
    homes = ("data-hub", "outside") if board.get("meta", {}).get("mode") == "vault" else ("outside", "channel")
    return {l["id"] for l in board["boards"]["after"]["lanes"]
            if l.get("kind") == "system" and l.get("sys") in homes}


def _check_list(board, field, value):
    """A whole list set on meta, checked."""
    if not isinstance(value, list):
        _bad("%s is a list" % field)
    if field in ("special_cases", "unresolved"):
        if any(not isinstance(x, str) for x in value):
            _bad("%s is a list of lines" % field)
        return list(value)
    if field == "only_owner":
        steps = {s["id"] for b in board["boards"].values() for s in b["steps"]}
        out = []
        for x in value:
            if not isinstance(x, dict) or x.get("step") not in steps or x.get("why") not in ("authority", "skill", "access"):
                _bad("an only_owner entry is {step: <a step id>, why: authority|skill|access, text}")
            out.append({"step": x["step"], "why": x["why"], "text": str(x.get("text", ""))})
        return out
    out = []
    for x in value:
        if not isinstance(x, dict):
            _bad("a gap is {what, noticed}")
        gid = x.get("id") if re.match(r"^G\d+$", str(x.get("id", ""))) else _new_id(board, "G")
        out.append({"id": gid, "what": str(x.get("what", "")), "noticed": str(x.get("noticed", ""))})
    return out


def _check_link_ends(b, frm, to, lid=None):
    ids = {s["id"] for s in b["steps"]}
    if frm not in ids or to not in ids:
        _bad("a link joins two steps of the same board")
    if frm == to:
        _bad("a link joins two different steps")
    for k in b["links"]:
        if k["id"] != lid and {k["from"], k["to"]} == {frm, to}:
            _bad("%s -> %s already has a line (%s); two steps have one line between them" % (frm, to, k["id"]))


def _seed_after(board):
    """seed-after: the After starts as a copy of the
    Before. Person lanes keep their ids; stages, steps and links get new ids.
    Once only, while the After is empty."""
    b, a = board["boards"]["before"], board["boards"]["after"]
    if a["steps"] or a["links"]:
        _bad("the After is not empty; seed-after runs once, on an empty After")
    have = {l["id"] for l in a["lanes"]}
    lanes = [dict(l) for l in b["lanes"] if l.get("kind") == "person" and l["id"] not in have]
    a["lanes"] = lanes + a["lanes"]
    smap, tmap = {}, {}
    for st in [x for x in b["stages"]]:
        smap[st["id"]] = _new_id(board, "S")
        a["stages"].append({"id": smap[st["id"]], "name": st.get("name", "")})
    for st in b["steps"]:
        tmap[st["id"]] = _new_id(board, "T")
        c = copy.deepcopy(st)
        c["id"], c["stage"], c["hand"] = tmap[st["id"]], smap.get(st["stage"], st["stage"]), "-"
        c.pop("system", None)
        c.pop("reads_from", None)
        c.pop("lands_in", None)
        a["steps"].append(c)
    for k in b["links"]:
        if k["from"] in tmap and k["to"] in tmap:
            a["links"].append({"id": _new_id(board, "K"), "from": tmap[k["from"]], "to": tmap[k["to"]],
                               "via": k.get("via", ""), "kind": k.get("kind", "handoff")})
    lay = a.setdefault("layout", {"order": {"lanes": [], "stages": []}, "slot": {}})
    order = lay.setdefault("order", {"lanes": [], "stages": []})
    order["lanes"] = [x for x in lane_order(b) if x in {l["id"] for l in lanes}] + \
        [x for x in order.get("lanes", []) if x not in {l["id"] for l in lanes}]
    order["stages"] = [smap[x] for x in stage_order(b) if x in smap]
    slot = lay.setdefault("slot", {})
    for old, nid in tmap.items():
        slot[nid] = (b.get("layout", {}).get("slot", {}) or {}).get(old, 0)


def _check_record_name(board, value, rid=None):
    """A record's name: not empty, readable back from the tables, and held by
    no other record (compared as `norm` compares)."""
    if not isinstance(value, str) or not value.strip():
        _bad("a record has a name")
    if value.strip() == "-" or any(c in value for c in NAME_BREAKERS):
        _bad("a record's name cannot hold a comma, a semicolon, brackets or a pipe, because the tables could not be read back")
    for r in board.get("records", []):
        if r.get("id") != rid and norm(r.get("name")) == norm(value):
            _bad("a record named `%s` already exists; one kind of record, one row, one home" % r.get("name"))


def _default_route(board, home):
    """The route a record takes when none is named: `-` in the Data Hub,
    `unknown` elsewhere with a vault, `none` without one."""
    if home.get("sys") == "data-hub":
        return "-"
    return "unknown" if board.get("meta", {}).get("mode") == "vault" else "none"


def record_users(board, rid):
    """The ids of the steps, on either board, that write or read a record."""
    return [s["id"] for b in board["boards"].values() for s in b["steps"]
            if any(w.get("record") == rid for w in s.get("writes", []))
            or any(r.get("record") == rid for r in s.get("reads", []))]


def record_edit(board):
    """What the page may offer when it edits records, so it decides nothing:
    the legal homes in lane order, and per record the routes that agree with
    its home (none without a vault). Never printed, never filed."""
    if not isinstance(board, dict) or "boards" not in board:
        return {"homes": [], "routes": {}}
    legal = _birth_lanes(board)
    homes = [x for x in lane_order(board["boards"]["after"]) if x in legal]
    homes += sorted((x for x in legal if x not in homes), key=idnum)
    routes = {}
    if board.get("meta", {}).get("mode") == "vault":
        for r in board.get("records", []):
            routes[r["id"]] = home_routes(board, r)
    return {"homes": homes, "routes": routes}


def apply_ops(board, ops, actor, rev=None, log=None, pressed=False):
    """Apply a list of operations, all or nothing.

    actor: owner (the canvas, through canvas-in) or session (apply). rev: the rev the
    caller read; when older than the board's, the call lands only if no op
    touches a field changed since then (per field). The history is the
    board's own `history` array, written into the board returned, so every
    process sees it; `log` (entries {"rev", "id", "field"}) overrides it in
    tests only. pressed: the owner's
    press on a waiting multi-step removal. Returns (new board with rev +1,
    changed ids), or the board unchanged and [] when nothing changed; raises
    OpRefused otherwise."""
    base_rev = rev
    if log is None:
        log = []
        for e in board.get("history", []) or []:
            for f in e.get("fields", []):
                xid, _, field = f.partition(".")
                log.append({"rev": e.get("rev", 0), "id": xid, "field": field or "*"})
        held = [e.get("rev", 0) for e in board.get("history", []) or []]
    else:
        held = [e.get("rev", 0) for e in log]
    if not isinstance(ops, list):
        _bad("ops is a list")
    if actor not in ("owner", "session"):
        _bad("actor %r is not owner or session" % actor)
    new = copy.deepcopy(board)
    meta = new["meta"]
    touched, changed = [], []

    # a removal of two or more steps waits for the owner's press
    removes = [o.get("id") for o in ops if o.get("op") == "remove" and str(o.get("id", "")).startswith("T")]
    if len(removes) >= 2 and len(ops) > len(removes) and not pressed:
        raise OpRefused("invalid", {"error": "send the removals of two or more steps on their own"})
    if len(removes) >= 2 and not pressed:
        raise OpRefused("needs-press", {"ids": removes})

    route_named = {o.get("id") for o in ops if o.get("op") == "set" and o.get("field") == "route"}
    for op in ops:
        kind = op.get("op")
        which = op.get("board")
        if kind in ("set", "move", "remove", "unlink"):
            k, which, obj = _locate(new, op.get("id"), op.get("board"))
            if obj is None:
                _bad("no such id: %r" % op.get("id"))
        if kind in ("lock", "unlock"):
            if actor != "session":
                _bad("only the session locks or unlocks a board")
            if op.get("board") not in ("before", "after"):
                _bad("lock names a board: before or after")
            meta["locked"][op["board"]] = bool(op.get("value", True)) if kind == "lock" else False
            touched.append(("meta", "locked"))
            changed.append("meta")
            continue
        # a lane's role is read from Company role and holds on both boards,
        # so it may be written while a board is locked; a lane's name may not
        # change while any board holding that lane id is locked (the A, C, I
        # cascade onto a locked board is checked where the rename happens)
        lane_role = kind == "set" and k == "L" and op.get("field") == "role"
        if kind == "set" and k == "L" and op.get("field") == "name":
            for wb in ("before", "after"):
                if meta.get("locked", {}).get(wb) and any(l["id"] == obj["id"] for l in new["boards"][wb]["lanes"]):
                    raise OpRefused("locked", {"locked": wb})
        if which and meta.get("locked", {}).get(which) and not lane_role:
            raise OpRefused("locked", {"locked": which})
        if kind == "seed-after":
            if actor != "session":
                _bad("only the session seeds the After")
            if meta.get("locked", {}).get("after"):
                raise OpRefused("locked", {"locked": "after"})
            _seed_after(new)
            touched.append(("after", "*"))
            changed.append("after")
            continue
        if which is None and kind not in ("set",) and kind not in ("add-record", "add-gap"):
            if op.get("board") not in ("before", "after"):
                _bad("op %r names a board: before or after" % kind)
            which = op["board"]
        if kind in ("add-record",):
            which = "after"
        if kind in ("add-gap",):
            which = "before"
        if which and meta.get("locked", {}).get(which) and not lane_role:
            raise OpRefused("locked", {"locked": which})
        b = new["boards"][which] if which else None

        if kind == "add-step":
            lanes = {l["id"]: l for l in b["lanes"]}
            if op.get("lane") not in lanes or lanes[op["lane"]].get("kind") != "person":
                _bad("a step sits in a person lane")
            if op.get("stage") not in {s["id"] for s in b["stages"]}:
                _bad("no such stage on the %s board: %r" % (which, op.get("stage")))
            f = dict(op.get("fields") or {})
            step = {"id": _take_id(new, "T", op.get("id")), "lane": op["lane"], "stage": op["stage"], "text": "",
                    "A": owner_name(new), "C": "-", "I": "-", "done": "", "read_first": "-",
                    "hand": "-", "writes": [], "reads": [], "class": []}
            for key, val in f.items():
                if key not in STEP_FIELDS:
                    _bad("a step has no field %r" % key)
                _check_step_value(key, val, new)
                if key in LANE_LISTS:
                    if which != "before":
                        _bad("%s is a Before field; an After step writes and reads records" % key)
                    syslanes = {l["id"] for l in b["lanes"] if l.get("kind") == "system"}
                    if any(x not in syslanes for x in val):
                        _bad("%s names a row that is not a system lane on the Before" % key)
                    if not val:
                        continue
                step[key] = val
            if which == "before" and step["hand"] != "-":
                _bad("a Before step's hand is always -")
            b["steps"].append(step)
            slots = b["layout"].setdefault("slot", {})
            prev = op.get("after")
            same = [s for s in b["steps"] if s["lane"] == step["lane"] and s["stage"] == step["stage"] and s is not step]
            if "slot" in op:
                at = int(op["slot"])
            elif prev and prev in slots and any(s["id"] == prev for s in same):
                at = slots[prev] + 1
                for s in same:
                    if slots.get(s["id"], 0) >= at:
                        slots[s["id"]] = slots.get(s["id"], 0) + 1
            else:
                at = max([slots.get(s["id"], 0) + 1 for s in same] or [0])
            slots[step["id"]] = at
            changed.append(step["id"])
        elif kind == "set":
            field, value = op.get("field"), op.get("value")
            if k == "meta":
                if field in META_LISTS:
                    if actor != "session":
                        _bad("only the session sets %s" % field)
                    if field == "gaps" and meta.get("locked", {}).get("before"):
                        raise OpRefused("locked", {"locked": "before"})
                    new[field] = _check_list(new, field, value)
                    touched.append(("meta", field))
                    changed.append("meta")
                    continue
                if field not in META_FIELDS:
                    _bad("meta has no settable field %r" % field)
                if field in ("stage", "mode") and actor != "session":
                    _bad("only the session sets meta %s" % field)
                if field == "stage" and (not isinstance(value, int) or not 3 <= value <= 7):
                    _bad("meta stage is a number from 3 to 7")
                obj[field] = value
            elif k == "T":
                if field not in STEP_FIELDS:
                    _bad("a step has no field %r" % field)
                _check_step_value(field, value, new)
                if which == "before" and field == "hand" and value != "-":
                    _bad("a Before step's hand is always -")
                if field in LANE_LISTS:
                    if which != "before":
                        _bad("%s is a Before field; an After step writes and reads records" % field)
                    syslanes = {l["id"] for l in b["lanes"] if l.get("kind") == "system"}
                    for x in value:
                        if x not in syslanes:
                            _bad("%s names %s, which is not a system lane on the Before" % (field, x))
                    if not value:
                        obj.pop(field, None)
                        touched.append((obj["id"], field))
                        changed.append(obj["id"])
                        continue
                obj[field] = value
            elif k == "L":
                if field not in LANE_FIELDS:
                    _bad("a lane has no field %r" % field)
                if field == "role" and actor == "owner":
                    _bad("a lane's role is read from Company role, never set on the page")
                if field == "kind" and value != obj.get("kind"):
                    _bad("a row's kind is fixed when it is made")
                if field == "name":
                    _check_lane_name(b, value, obj["id"])
                    value = value.strip()
                    if obj.get("kind") == "person" and nname(value) != nname(obj["name"]):
                        old = obj["name"]
                        for wb in ("before", "after"):
                            twin = any(l["id"] == obj["id"] for l in new["boards"][wb]["lanes"])
                            if wb != which and meta.get("locked", {}).get(wb) and (twin or _names_on(new, wb, old)):
                                _bad("the %s is locked, and %s is named there too (%s); renaming would change the locked board. "
                                     "Tell Claude, who can unlock it or leave the name as it is"
                                     % (wb.capitalize(), old, "a row of its own" if twin else "in A, C or I"))
                        for wb in ("before", "after"):
                            for l in new["boards"][wb]["lanes"]:
                                if l["id"] == obj["id"] and l.get("kind") == "person":
                                    if wb != which:
                                        _check_lane_name(new["boards"][wb], value, l["id"], other=wb)
                                    l["name"] = value
                        _rename_in_raci(new, old, value, ("before", "after"))
                        touched.append((op["id"], field))
                        changed.append(op["id"])
                        continue
                if field == "sys" and value not in LANE_SYS:
                    _bad("sys %r is not one of %s" % (value, ", ".join(LANE_SYS)))
                if field == "sys" and which == "after" and value == "today":
                    _bad("`today` is a Before place; an After lane is data-hub, outside, channel or intake")
                if field == "role":
                    if value not in ROLES or obj.get("kind") != "person":
                        _bad("a person lane's role is one of %s" % ", ".join(r or '""' for r in ROLES))
                    for bb in new["boards"].values():
                        for l in bb["lanes"]:
                            if l["id"] == obj["id"]:
                                l["role"] = value
                else:
                    obj[field] = value
            elif k == "R":
                if field not in RECORD_FIELDS:
                    _bad("a record has no field %r" % field)
                if field == "name":
                    _check_record_name(new, value, obj["id"])
                if field == "route" and value not in ROUTES:
                    _bad("route %r is not one of %s" % (value, ", ".join(ROUTES)))
                if field == "born_in" and value not in _birth_lanes(new):
                    _bad("a record is born in the Data Hub or an outside lane of the After, never a channel, intake or person lane; a chat is only where a record comes from, and the Watcher step that copies it in names the chat")
                if field == "unverified" and not isinstance(value, bool):
                    _bad("unverified is true or false")
                if field == "born_in" and obj["id"] not in route_named:
                    # the route follows a change of home, unless the call names one
                    lanes = {l["id"]: l for l in new["boards"]["after"]["lanes"]}
                    was = lanes.get(obj.get("born_in"), {}).get("sys") == "data-hub"
                    now = lanes.get(value, {}).get("sys") == "data-hub"
                    if was != now:
                        obj["route"] = _default_route(new, lanes.get(value, {}))
                        touched.append((op["id"], "route"))
                obj[field] = value
            elif k == "S" and field == "name":
                obj[field] = value
            elif k == "K" and field in ("via", "kind"):
                if field == "kind" and value not in ("handoff", "rework"):
                    _bad("a link's kind is handoff or rework")
                obj[field] = value
            elif k == "K" and field == "ends":
                if not isinstance(value, list) or len(value) != 2:
                    _bad("a link's ends are [from, to]")
                _check_link_ends(b, value[0], value[1], obj["id"])
                obj["from"], obj["to"] = value
            elif k == "G" and field in ("what", "noticed"):
                obj[field] = value
            else:
                _bad("%s has no settable field %r" % (op.get("id"), field))
            touched.append((op["id"], field))
            changed.append(op["id"])
        elif kind == "move":
            if k != "T":
                _bad("only a step moves; lanes and stages are reordered")
            lane = op.get("lane", obj["lane"])
            stage = op.get("stage", obj["stage"])
            lanes = {l["id"]: l for l in b["lanes"]}
            if lanes.get(lane, {}).get("kind") != "person":
                _bad("a step sits in a person lane")
            if stage not in {s["id"] for s in b["stages"]}:
                _bad("no such stage: %r" % stage)
            obj["lane"], obj["stage"] = lane, stage
            if "slot" in op:
                b["layout"].setdefault("slot", {})[obj["id"]] = int(op["slot"])
            touched += [(obj["id"], "lane"), (obj["id"], "stage"), (obj["id"], "slot")]
            changed.append(obj["id"])
        elif kind == "link":
            _check_link_ends(b, op.get("from"), op.get("to"))
            kd = op.get("kind", "handoff")
            if kd not in ("handoff", "rework"):
                _bad("a link's kind is handoff or rework")
            lk = {"id": _take_id(new, "K", op.get("id")), "from": op["from"], "to": op["to"], "via": op.get("via", "") or "", "kind": kd}
            b["links"].append(lk)
            changed.append(lk["id"])
        elif kind == "unlink":
            if k != "K":
                _bad("unlink names a link")
            b["links"] = [x for x in b["links"] if x["id"] != obj["id"]]
            touched.append((obj["id"], "*"))
            changed.append(obj["id"])
        elif kind == "add-lane":
            f = dict(op.get("fields") or {})
            if not (f.get("name") or "").strip():
                _bad("a lane has a name")
            _check_lane_name(b, f["name"])
            other = [l for wb in ("before", "after") if wb != which for l in new["boards"][wb]["lanes"]
                     if l["id"] == op.get("id") and l.get("kind") == "person" == f.get("kind", "person")]
            if any(l["id"] == op.get("id") for l in b["lanes"]):
                _bad("row %s is already on this board" % op.get("id"))
            lane = {"id": _take_id(new, "L", op.get("id"), other_lane=bool(other)), "name": f["name"].strip(), "kind": f.get("kind", "person")}
            if lane["kind"] == "system":
                if f.get("sys") not in LANE_SYS:
                    _bad("a system lane has sys: %s" % ", ".join(LANE_SYS))
                if which == "after" and f.get("sys") == "today":
                    _bad("`today` is a Before place; an After lane is data-hub, outside, channel or intake")
                lane["sys"] = f["sys"]
                if f.get("it_page"):
                    lane["it_page"] = f["it_page"]
            elif lane["kind"] == "person":
                lane["role"] = other[0].get("role", "") if other else (f.get("role", "") if actor != "owner" else "")
                if lane["role"] not in ROLES:
                    _bad("role %r is not one of %s" % (lane["role"], ", ".join(ROLES)))
            else:
                _bad("a lane's kind is person or system")
            b["lanes"].append(lane)
            order = b["layout"].setdefault("order", {"lanes": [], "stages": []})
            order.setdefault("lanes", []).append(lane["id"])
            changed.append(lane["id"])
        elif kind == "add-stage":
            st = {"id": _take_id(new, "S", op.get("id")), "name": (op.get("fields") or {}).get("name", "")}
            b["stages"].append(st)
            order = b["layout"].setdefault("order", {"lanes": [], "stages": []}).setdefault("stages", [])
            after_id = op.get("after")
            if after_id in order:
                order.insert(order.index(after_id) + 1, st["id"])
            else:
                order.append(st["id"])
            changed.append(st["id"])
        elif kind == "add-record":
            f = dict(op.get("fields") or {})
            _check_record_name(new, f.get("name"))
            if f.get("born_in") not in _birth_lanes(new):
                _bad("a record is born in the Data Hub or an outside lane of the After, never a channel, intake or person lane; a chat is only where a record comes from, and the Watcher step that copies it in names the chat")
            home = next(l for l in new["boards"]["after"]["lanes"] if l["id"] == f["born_in"])
            route = f["route"] if "route" in f else _default_route(new, home)
            if route not in ROUTES:
                _bad("route %r is not one of %s" % (route, ", ".join(ROUTES)))
            rec = {"id": _take_id(new, "R", op.get("id")), "name": f["name"], "born_in": f["born_in"], "route": route,
                   "platform": f.get("platform", ""), "unverified": bool(f.get("unverified", False))}
            new["records"].append(rec)
            changed.append(rec["id"])
        elif kind == "add-gap":
            f = dict(op.get("fields") or {})
            g = {"id": _new_id(new, "G"), "what": f.get("what", ""), "noticed": f.get("noticed", "")}
            new["gaps"].append(g)
            changed.append(g["id"])
        elif kind == "remove":
            xid = obj["id"]
            if k == "T":
                b["steps"] = [s for s in b["steps"] if s["id"] != xid]
                b["links"] = [x for x in b["links"] if x["from"] != xid and x["to"] != xid]
                b["layout"].get("slot", {}).pop(xid, None)
                new["only_owner"] = [x for x in new["only_owner"] if x.get("step") != xid]
            elif k == "L":
                if any(s["lane"] == xid for s in b["steps"]) or any(r.get("born_in") == xid for r in new["records"]):
                    _bad("lane %s still holds steps or records" % xid)
                if xid == meta.get("owner_lane") and obj.get("kind") == "person":
                    _bad("the owner's own row cannot be deleted")
                b["lanes"] = [x for x in b["lanes"] if x["id"] != xid]
                for s in b["steps"]:
                    for fl in LANE_LISTS:
                        if xid in s.get(fl, []):
                            s[fl] = [x for x in s[fl] if x != xid]
                            if not s[fl]:
                                s.pop(fl)
                if obj.get("kind") == "person":
                    elsewhere = [wb for wb in ("before", "after") if wb != which
                                 and not any(l["id"] == xid for l in new["boards"][wb]["lanes"])]
                    for wb in elsewhere:
                        if meta.get("locked", {}).get(wb) and _names_on(new, wb, obj["name"]):
                            _bad("the %s is locked, and %s is named there in A, C or I; removing the row would change the locked board. "
                                 "Tell Claude" % (wb.capitalize(), obj["name"]))
                    _rename_in_raci(new, obj["name"], None, [which] + elsewhere)
                b["layout"].get("order", {}).get("lanes", []).__iadd__([])
                b["layout"]["order"]["lanes"] = [x for x in b["layout"].get("order", {}).get("lanes", []) if x != xid]
            elif k == "S":
                if any(s["stage"] == xid for s in b["steps"]):
                    _bad("stage %s still holds steps" % xid)
                b["stages"] = [x for x in b["stages"] if x["id"] != xid]
                b["layout"]["order"]["stages"] = [x for x in b["layout"].get("order", {}).get("stages", []) if x != xid]
                widths = b["layout"].get("width")
                if isinstance(widths, dict):
                    widths.pop(xid, None)
                    if not widths:
                        b["layout"].pop("width")
            elif k == "K":
                b["links"] = [x for x in b["links"] if x["id"] != xid]
            elif k == "R":
                users = record_users(new, xid)
                if users and len(ops) > 1:
                    _bad("send the removal of a record that steps still use on its own")
                if meta.get("locked", {}).get("before") and \
                        any(s["id"] in users for s in new["boards"]["before"]["steps"]):
                    raise OpRefused("locked", {"locked": "before"})
                if users and not pressed:
                    raise OpRefused("needs-press", {"ids": [xid]})
                new["records"] = [x for x in new["records"] if x["id"] != xid]
                for bb in new["boards"].values():
                    for s in bb["steps"]:
                        s["writes"] = [w for w in s.get("writes", []) if w.get("record") != xid]
                        s["reads"] = [r for r in s.get("reads", []) if r.get("record") != xid]
            elif k == "G":
                new["gaps"] = [x for x in new["gaps"] if x["id"] != xid]
            else:
                _bad("cannot remove %r" % xid)
            touched.append((xid, "*"))
            changed.append(xid)
        elif kind == "reorder":
            what = op.get("what")
            if what not in ("lanes", "stages"):
                _bad("reorder what: lanes or stages")
            have = [x["id"] for x in b[what]]
            order = [x for x in op.get("order", []) if x in have]
            order += [x for x in have if x not in order]
            b["layout"].setdefault("order", {"lanes": [], "stages": []})[what] = order
            touched.append((which + ":" + what, "order"))
            changed.append(which)
        elif kind == "resize":
            sid, width = op.get("stage"), op.get("width")
            if sid not in {s["id"] for s in b["stages"]}:
                _bad("no such stage on the %s board: %r" % (which, sid))
            if width is not None and (not isinstance(width, int) or isinstance(width, bool)
                                      or not WIDTH_MIN <= width <= WIDTH_MAX):
                _bad("a stage's width is a whole number from %d to %d, or null for the default" % (WIDTH_MIN, WIDTH_MAX))
            widths = b["layout"].setdefault("width", {})
            if width is None:
                widths.pop(sid, None)
            else:
                widths[sid] = width
            if not widths:
                b["layout"].pop("width")
            touched.append(("%s:width:%s" % (which, sid), "width"))
            changed.append(which)
        else:
            _bad("unknown op %r" % kind)

    _sync_system(new)
    # merge by rev: an older base lands only when nothing it touches changed since
    if base_rev is not None and base_rev < board.get("rev", 0):
        since = [e for e in (log or []) if e.get("rev", 0) > base_rev]
        # older than the oldest entry still held: nothing can be proved safe
        blind = not held or base_rev + 1 < min(held)
        conflict = []
        for xid, field in touched:
            if blind:
                _, _, cur = _locate(board, xid)
                conflict.append({"id": xid, "field": field,
                                 "current": None if cur is None else (cur.get(field) if field != "*" else cur)})
                continue
            for e in since:
                if e.get("id") == xid and (e.get("field") == field or "*" in (e.get("field"), field)):
                    _, _, cur = _locate(board, xid)
                    conflict.append({"id": xid, "field": field,
                                     "current": None if cur is None else (cur.get(field) if field != "*" else cur)})
                    break
        if conflict:
            raise OpRefused("conflict", {"conflict": conflict})
    strip = lambda b: json.dumps({k: v for k, v in b.items() if k not in ("rev", "history")}, sort_keys=True, ensure_ascii=False)
    if not changed or strip(new) == strip(board):
        return board, []
    new["rev"] = board.get("rev", 0) + 1
    fields = []
    for xid, field in touched:
        if "%s.%s" % (xid, field) not in fields:
            fields.append("%s.%s" % (xid, field))
    for x in changed:
        if not any(f.startswith(x + ".") for f in fields):
            fields.append("%s.*" % x)
    hist = list(board.get("history", []) or []) + [{"rev": new["rev"], "actor": actor, "fields": fields}]
    new["history"] = hist[-HISTORY_KEEP:]
    out = []
    for x in changed:
        if x not in out:
            out.append(x)
    return new, out


# ---------------------------------------------------------------- note to board

ROLE_LINE = re.compile(r"^\s*(?:[-*]\s*)?\**Company role\**\s*:\s*\**\s*(owner|super[ -]?admin|lead|manager|staff)\b", re.I | re.M)


def role_pages(vault):
    """{person (normalised page name): role} from `Company role:` lines on the
    vault's pages (data-flow.md section 8)."""
    out = {}
    if not vault or not os.path.isdir(vault):
        return out
    for dirpath, dirnames, filenames in os.walk(vault):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and not d.endswith("-sop-draft")]
        for f in filenames:
            if not f.endswith(".md") or f.startswith("_"):
                continue
            try:
                text = read_text(os.path.join(dirpath, f))
            except OSError:
                continue
            m = ROLE_LINE.search(text)
            if m:
                role = re.sub(r"[ -]", "-", m.group(1).lower())
                out[norm(f[:-3])] = "super-admin" if role.startswith("super") else role
    return out


def note_mode(note, text):
    if note.flow_has_hand or getattr(note, "records_have_route", False):
        return "vault"
    if SENTENCE["no-vault"] in text:
        return "no-vault"
    if note.has_flow:
        return "no-vault"
    return "vault"


def _section_lines(text, name):
    out, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m and not line.startswith("###"):
            cur = m.group(1).strip().lower()
            continue
        if cur == name:
            out.append(line)
    return out


def _bullets(text, name):
    return [l[2:].strip() for l in _section_lines(text, name) if l.startswith("- ")]


OO_TAG = re.compile(r" ?\((authority|skill|access)\)")


def _parse_only_owner(line, before_ids, after_ids):
    """`text` is the whole line as the note prints it after `- `; `step` and
    `why` are read from it: `Step N` (or `Before step N`) is the Before's
    step N, `After step N` the After's, the first `(authority)`, `(skill)` or
    `(access)` is the reason."""
    t = OO_TAG.search(line)
    why = t.group(1) if t else "authority"
    step = None
    for bm in re.finditer(r"(Before |After )?step (\d+)", line, re.I):
        ids = after_ids if (bm.group(1) or "").strip().lower() == "after" else before_ids
        n = int(bm.group(2))
        if 0 < n <= len(ids):
            step = ids[n - 1]
            break
    if step is None:
        step = (before_ids or after_ids or ["T1"])[0]
    return {"step": step, "why": why, "text": line}


def _oo_line(entry, num):
    return "- " + entry.get("text", "")


def board_json_for(note_path, map_path=None):
    """The filed board.json for a note: beside the map, in the closet folder
    `<note dir>/<note name>/`, or (a draft) beside draft.md."""
    stem = os.path.splitext(os.path.basename(note_path))[0]
    d = os.path.dirname(os.path.abspath(note_path))
    cands = []
    if map_path:
        cands.append(os.path.join(os.path.dirname(os.path.abspath(map_path)), "board.json"))
    cands.append(os.path.join(d, stem, "board.json"))
    if stem == "draft":
        cands.append(os.path.join(d, "board.json"))
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def empty_board(mode="vault"):
    blank = lambda: {"lanes": [], "stages": [], "steps": [], "links": [], "layout": {"order": {"lanes": [], "stages": []}, "slot": {}}}
    return {"schema": 1, "rev": 0,
            "meta": {"process": "", "title": "", "trigger": "", "finished_when": "", "mode": mode,
                     "owner_lane": "L1", "stage": 3, "locked": {"before": False, "after": False}},
            "boards": {"before": blank(), "after": blank()},
            "records": [], "gaps": [], "special_cases": [], "only_owner": [], "unresolved": [],
            "hi": {"L": 0, "S": 0, "T": 0, "K": 0, "R": 0, "G": 0}}


def _blank_board():
    return {"lanes": [], "stages": [], "steps": [], "links": [],
            "layout": {"order": {"lanes": [], "stages": []}, "slot": {}}}


def _flow_into_step(step, row, rec_by_key, with_hand):
    if with_hand and row.get("hand_kind") and row["hand_kind"] != "-":
        step["hand"] = row["hand_kind"]
        nm = row.get("gate_name") or row.get("source") or ""
        if nm:
            step["hand_name"] = nm
        if row.get("batch"):
            step["batch"] = row["batch"]
    for w in row["writes"]:
        rec = rec_by_key.get(norm(w["record"]))
        if rec:
            step["writes"].append({"record": rec["id"], "verb": w["verb"], "field": w.get("field") or "", "in": w.get("in") or ""})
    views = {}
    for vv in row.get("views", []):
        views.setdefault(norm(vv["record"]), []).append(vv["view"])
    for rname in row["reads"]:
        rec = rec_by_key.get(norm(rname))
        if rec:
            vl = views.get(norm(rname), [])
            step["reads"].append({"record": rec["id"], "view": vl.pop(0) if vl else "", "lane": ""})
    step["class"] = [c for c in row["classes"] if c in CLASSES]
    if row.get("approve_rule"):
        step["approve_rule"] = row["approve_rule"]


class _Builder:
    """One board of a board rebuilt from a note, joined to its filed board."""

    def __init__(self, B, which, old, mode, role_of, findings, persons):
        self.B, self.which, self.mode, self.role_of, self.findings = B, which, mode, role_of, findings
        self.persons = persons  # one lane id per person, shared by both boards
        self.b = B["boards"][which]
        self.ob = (old or {}).get("boards", {}).get(which) if old else None
        self.olanes = {}
        for l in (self.ob or {}).get("lanes", []):
            self.olanes.setdefault((l.get("kind"), norm(l["name"])), l)
            if l.get("sys") == "data-hub":
                self.olanes.setdefault(("system", norm(DATA_HUB)), l)
        self.lane_ids = {}

    def lane(self, name, kind="person", sys_=None, it_page=""):
        key = (kind, norm(name))
        if key in self.lane_ids:
            return self.lane_ids[key]
        o = self.olanes.get(key)
        if kind == "person" and norm(name) in self.persons:
            lid = self.persons[norm(name)]
        else:
            lid = o["id"] if o else _new_id(self.B, "L")
        if kind == "person":
            self.persons[norm(name)] = lid
        lane = {"id": lid, "name": name, "kind": kind}
        if kind == "person":
            r = self.role_of(name)
            if self.mode == "vault" and not r and o is not None:
                r = o.get("role", "") or ""
            lane["role"] = r if self.mode == "vault" else ""
        else:
            lane["sys"] = o["sys"] if (o and o.get("sys") and sys_ in ("outside", "channel")) else sys_
            if it_page:
                lane["it_page"] = it_page
        self.b["lanes"].append(lane)
        self.lane_ids[key] = lid
        return lid

    def steps(self, steps_in, flow_rows, rec_by_key, with_hand):
        b, ob = self.b, self.ob
        cards, by_num, used = {}, {}, set()
        if ob:
            olane = {l["id"]: l["name"] for l in ob.get("lanes", [])}
            order = flow_order(ob)
            for i, sid in enumerate(order, 1):
                s = next(x for x in ob["steps"] if x["id"] == sid)
                r = norm(strip_link(olane.get(s.get("lane"), "")))
                cards.setdefault((norm(s.get("text")), r), []).append(s)
                by_num[(i, r)] = s
        ids, auto = [], []

        def take(key):
            for c in cards.get(key, []):
                if c["id"] not in used:
                    used.add(c["id"])
                    return c
            return None
        first = {}
        for st in steps_in:
            first[st["n"]] = take((norm(st["text"]), norm(strip_link(st["r"]))))
        for st in steps_in:
            if first[st["n"]] is None:
                c = by_num.get((st["n"], norm(strip_link(st["r"]))))
                if c is not None and c["id"] not in used:
                    used.add(c["id"])
                    first[st["n"]] = c
        for st in steps_in:
            lid = self.lane(st["r"])
            card = first[st["n"]]
            step = {"id": card["id"] if card else _new_id(self.B, "T"), "lane": lid,
                    "stage": card["stage"] if card else None, "text": st["text"],
                    "A": st["a"], "C": st["c"] or "-", "I": st["i"] or "-", "done": st["done"],
                    "read_first": st["read_first"] or "-", "hand": "-", "writes": [], "reads": [], "class": []}
            for extra in ("system", "lands_in", "reads_from", "menu_action"):
                if card and card.get(extra):
                    step[extra] = card[extra]
            row = flow_rows.get(st["n"]) if flow_rows is not None else None
            if row:
                _flow_into_step(step, row, rec_by_key, with_hand)
            if card is None:
                auto.append(step["id"])
            b["steps"].append(step)
            ids.append(step["id"])
        if ob:
            b["stages"] = [dict(s) for s in ob.get("stages", [])]
            b["layout"]["order"]["stages"] = stage_order(ob)
            oslot = (ob.get("layout") or {}).get("slot", {}) or {}
            known = {s["id"] for s in b["stages"]}
            owidth = (ob.get("layout") or {}).get("width", {}) or {}
            widths = {sid: w for sid, w in owidth.items() if sid in known and isinstance(w, int)
                      and not isinstance(w, bool) and WIDTH_MIN <= w <= WIDTH_MAX}
            if widths:
                b["layout"]["width"] = widths
            for st in b["steps"]:
                if st["id"] not in auto and st["stage"] in known:
                    b["layout"]["slot"][st["id"]] = oslot.get(st["id"], 0)
            for i, st in enumerate(b["steps"]):
                if st["id"] in auto or st["stage"] not in known:
                    if st["id"] not in auto:
                        auto.append(st["id"])
                    if not b["stages"]:
                        sid = _new_id(self.B, "S")
                        b["stages"].append({"id": sid, "name": ""})
                        b["layout"]["order"]["stages"].append(sid)
                        known.add(sid)
                    prev = b["steps"][i - 1] if i else None
                    st["stage"] = prev["stage"] if prev and prev.get("stage") in known else b["layout"]["order"]["stages"][0]
                    used = [b["layout"]["slot"][x["id"]] for x in b["steps"]
                            if x is not st and x["lane"] == st["lane"] and x["stage"] == st["stage"] and x["id"] in b["layout"]["slot"]]
                    b["layout"]["slot"][st["id"]] = (max(used) + 1) if used else 0
            for sid in auto:
                self.findings.append(finding("LAYOUT-AUTO-PLACED", self.which, sid, n=ids.index(sid) + 1,
                                             bd=self.which.capitalize()))
            for c in ob.get("steps", []):
                if c["id"] in used:
                    continue
                lost = [f for f in ("approve_rule", "menu_action") if (c.get(f) or "").strip()]
                if lost:
                    self.findings.append(finding("LAYOUT-STALE-DROPPED", self.which, c["id"], variant="fields",
                                                 text=c.get("text", ""), fields=" and ".join("`%s` (%s)" % (f, c[f]) for f in lost)))
                else:
                    self.findings.append(finding("LAYOUT-STALE-DROPPED", self.which, c["id"],
                                                 variant="step", text=c.get("text", "")))
        else:
            for st in b["steps"]:
                sid = _new_id(self.B, "S")
                b["stages"].append({"id": sid, "name": ""})
                st["stage"] = sid
                b["layout"]["order"]["stages"].append(sid)
                b["layout"]["slot"][st["id"]] = 0
        olinks = (ob or {}).get("links", [])
        for a, c, o in _handoffs(ids, (ob or {}).get("steps", []), olinks):
            b["links"].append({"id": o["id"] if o else _new_id(self.B, "K"), "from": a, "to": c,
                               "via": (o or {}).get("via", ""), "kind": "handoff"})
        for k in olinks:
            if k.get("kind") == "rework" and k["from"] in ids and k["to"] in ids:
                b["links"].append(dict(k))
        return ids

    def finish_lanes(self):
        b, ob = self.b, self.ob
        have = {l["id"] for l in b["lanes"]}
        if ob:
            names = {(l["kind"], norm(l["name"])) for l in b["lanes"]}
            for l in ob.get("lanes", []):
                if l["id"] not in have and (l.get("kind"), norm(l["name"])) not in names and l.get("kind") == "system":
                    b["lanes"].append(dict(l))
                    have.add(l["id"])
            want = lane_order(ob)
        else:
            want = []
        order = [x for x in want if x in have] + [l["id"] for l in b["lanes"] if l["id"] not in want]
        b["layout"]["order"]["lanes"] = order
        b["lanes"].sort(key=lambda l: order.index(l["id"]))


def _handoffs(ids, osteps, olinks):
    """[(from, to, old link or None)] for a board rebuilt from the note.
    The note's tables carry the steps in order but not the hand-off graph, so
    the filed board's hand-offs stand wherever both ends survive (a branch
    such as "price within RM10 / above RM10" is two hand-offs out of one
    step, never a chain through both). A step gone from the note is bridged
    (its senders hand to its receivers); a step new in the note is chained
    to its neighbours in table order. With no filed board, or none of its
    steps surviving, the steps chain in table order."""
    keep = set(ids)
    old_ids = {s["id"] for s in osteps}
    hand = [k for k in olinks if k.get("kind") != "rework"]
    if not hand or not (keep & old_ids):
        return [(a, c, None) for a, c in zip(ids, ids[1:])]
    out, seen = [], set()

    def add(a, c, o):
        if a != c and (a, c) not in seen:
            seen.add((a, c))
            out.append((a, c, o))
    succ = {}
    for k in hand:
        succ.setdefault(k["from"], []).append(k)

    def reach(sid, path):
        """The surviving steps a removed step hands on to."""
        res = []
        for k in succ.get(sid, []):
            t = k["to"]
            if t in keep:
                res.append(t)
            elif t not in path:
                res += reach(t, path | {t})
        return res
    for k in hand:
        a, c = k["from"], k["to"]
        if a not in keep:
            continue
        if c in keep:
            add(a, c, k)
        else:
            for t in reach(c, {c}):
                add(a, t, None)
    new = [i for i in ids if i not in old_ids]
    for n in new:
        i = ids.index(n)
        prev = ids[i - 1] if i else None
        nxt = ids[i + 1] if i + 1 < len(ids) else None
        if prev and nxt and (prev, nxt) in seen and prev not in new and nxt not in new:
            seen.discard((prev, nxt))
            out = [x for x in out if (x[0], x[1]) != (prev, nxt)]
        if prev:
            add(prev, n, None)
        if nxt:
            add(n, nxt, None)
    order = {sid: i for i, sid in enumerate(ids)}
    out.sort(key=lambda x: (order[x[0]], order[x[1]]))
    return out


def board_from_note(note_path, vault=None, board_json=None, mode=None):
    """(board, layout findings, note errors). The note's tables are the
    source; the filed board.json (when given) adds what they do not carry:
    lane ids and sub-kinds, stages, slots, each hand-off's Via, rework links,
    record ids and platforms. A step joins its card by
    step text plus R, a record by name."""
    sf = _sf()
    note = sf.Note(note_path)
    text = read_text(note_path)
    old = json.loads(read_text(board_json)) if board_json else None
    mode = mode or note_mode(note, text)
    roles = role_pages(vault) if (vault and mode == "vault") else {}
    owner = note.owner
    B = empty_board(mode)
    meta = B["meta"]
    ometa = (old or {}).get("meta", {})
    meta["process"] = note.name if note.name != "draft" else ometa.get("process", note.name)
    meta["title"] = note.title
    _, body = sf.split_frontmatter(text)
    tm = re.search(r"^\*\*Trigger\*\*:[ \t]*(.*)$", body, re.M)
    fm = re.search(r"^\*\*Finished when\*\*:[ \t]*(.*)$", body, re.M)
    meta["trigger"] = tm.group(1).rstrip() if tm else ""
    meta["finished_when"] = fm.group(1).rstrip() if fm else ""
    meta["stage"] = ometa.get("stage", 3 if note.name == "draft" else 7)
    meta["locked"] = dict(ometa.get("locked", {"before": False, "after": False}))
    if old:
        B["rev"] = old.get("rev", 0)
        B["hi"] = dict(old.get("hi", B["hi"]))
    findings = []

    def role_of(name):
        if mode != "vault":
            return ""
        if owner and same_person(name, owner):
            return "owner"
        return roles.get(norm(strip_link(name)), "")

    flow_rows = {r["n"]: r for r in note.flow}
    rec_by_key = {}
    has_after = note.after is not None
    persons = {}
    before = _Builder(B, "before", old, mode, role_of, findings, persons)
    after = _Builder(B, "after", old, mode, role_of, findings, persons)
    home = after if has_after else before
    # people first: the Before's, then the After carries the same lanes with
    # the same ids, plus anyone new; then the system rows
    for st in note.before:
        before.lane(st["r"])
    if owner and not any(same_person(st["r"], owner) for st in note.before + (note.after or [])):
        before.lane(owner)
    if has_after:
        for l in list(B["boards"]["before"]["lanes"]):
            if l["kind"] == "person":
                after.lane(l["name"])
        for st in note.after:
            after.lane(st["r"])
    sources = [r.get("source") for r in note.flow if r.get("hand_kind") == "Watcher" and r.get("source")]
    orecs = {norm(r["name"]): r for r in (old or {}).get("records", [])}
    for r in note.records:
        born = r["born_in"]
        if norm(born) == norm(DATA_HUB):
            lid = home.lane(DATA_HUB, "system", "data-hub")
        else:
            it = r["born_raw"].strip() if (mode == "vault" and r["born_raw"].strip().startswith("[[")) else ""
            kind = "channel" if any(norm(s) == norm(born) for s in sources) else "outside"
            lid = home.lane(born, "system", kind, it)
        o = orecs.get(r["key"])
        route = r["route"] if r["route"] is not None else "none"
        rec = {"id": o["id"] if o else _new_id(B, "R"), "name": r["name"], "born_in": lid, "route": route,
               "platform": (o or {}).get("platform", ""), "unverified": bool(r.get("unverified"))}
        B["records"].append(rec)
        rec_by_key[r["key"]] = rec
    if old:
        for key, o in orecs.items():
            if key not in rec_by_key:
                findings.append(finding("LAYOUT-STALE-DROPPED", "after", o["id"], variant="record", text=o.get("name", "")))
        for key, rec in rec_by_key.items():
            if key not in orecs:
                findings.append(finding("LAYOUT-AUTO-PLACED", "after", rec["id"], variant="record", record=rec["name"]))
    if mode == "vault":
        for s in sources:
            home.lane(s, "system", "channel")
    before.steps(note.before, None if has_after else flow_rows, rec_by_key, with_hand=False)
    if has_after:
        after.steps(note.after, flow_rows, rec_by_key, with_hand=True)
    before.finish_lanes()
    after.finish_lanes()
    olane = None
    for which in ("before", "after"):
        for l in B["boards"][which]["lanes"]:
            if olane is None and l.get("kind") == "person" and owner and same_person(l["name"], owner):
                olane = l["id"]
    if olane is None:
        olane = before.lane(owner or "owner")
        if olane not in B["boards"]["before"]["layout"]["order"]["lanes"]:
            B["boards"]["before"]["layout"]["order"]["lanes"].append(olane)
    meta["owner_lane"] = olane
    ogaps = {norm(g["what"]): g for g in (old or {}).get("gaps", [])}
    for g in note.gaps:
        o = ogaps.get(norm(g["gap"]))
        B["gaps"].append({"id": o["id"] if o else _new_id(B, "G"), "what": g["gap"], "noticed": g["noticed"]})
    b_ids = flow_order(B["boards"]["before"])
    a_ids = flow_order(B["boards"]["after"])
    for line in _bullets(text, "only the owner can do"):
        if norm(line).rstrip(".") == "none":
            continue
        B["only_owner"].append(_parse_only_owner(line, b_ids, a_ids))
    B["special_cases"] = _bullets(text, "special cases")
    B["unresolved"] = _bullets(text, "known unresolved")
    for k in ("L", "S", "T", "K", "R", "G"):
        used = [idnum(x) for x in _all_ids(B) if x.startswith(k)]
        B["hi"][k] = max([B["hi"].get(k, 0)] + used)
    return B, findings, note.errors


def _all_ids(B):
    out = []
    for which in ("before", "after"):
        b = B["boards"][which]
        for key in ("lanes", "stages", "steps", "links"):
            out += [x["id"] for x in b.get(key, [])]
    return out + [r["id"] for r in B.get("records", [])] + [g["id"] for g in B.get("gaps", [])]


# ---------------------------------------------------------------- board to tables

def cell(s):
    """A table cell: a pipe outside [[...]] is escaped."""
    s = (s or "").replace("\n", " ")
    out, depth, i = [], 0, 0
    while i < len(s):
        if s.startswith("[[", i):
            depth += 1
            out.append("[[")
            i += 2
            continue
        if s.startswith("]]", i) and depth:
            depth -= 1
            out.append("]]")
            i += 2
            continue
        out.append("\\|" if s[i] == "|" and not depth else s[i])
        i += 1
    return "".join(out)


def row(cells):
    return "| " + " | ".join(cell(c) for c in cells) + " |"


def print_blocks(board):
    """{name: [lines]} for every block the note carries from the board."""
    mode = board["meta"].get("mode", "vault")
    out = {}
    for which in ("before", "after"):
        v = View(board, which)
        lines = [STEP_HEADER, STEP_SEP]
        for sid in v.order:
            s = v.steps[sid]
            lines.append(row([str(v.num[sid]), s.get("text", ""), v.r_name(s), s.get("A", ""),
                              s.get("C") or "-", s.get("I") or "-", s.get("done", ""), s.get("read_first") or "-"]))
        out[which] = lines if v.order else []
    out["gaps"] = [GAP_HEADER, GAP_SEP] + [row([g.get("what", ""), g.get("noticed", "")]) for g in board.get("gaps", [])] \
        if board.get("gaps") else []
    out["sentence"] = [SENTENCE[mode]]
    # the Data flow rides on the After, or on the Before when there is no After yet
    v = View(board, "after") if board["boards"]["after"]["steps"] else View(board, "before")
    flow = [FLOW_HEADER[mode], FLOW_SEP[mode]]
    any_row = False
    for sid in v.order:
        s = v.steps[sid]
        hand = s.get("hand", "-") or "-"
        if not (s.get("writes") or s.get("reads") or s.get("class") or hand != "-"):
            continue
        any_row = True
        cells = [str(v.num[sid])]
        if mode == "vault":
            cells.append(hand_label(s, mode))
        cells += [", ".join(fmt_write(board, w) for w in s.get("writes", [])) or "-",
                  ", ".join(fmt_read(board, r) for r in s.get("reads", [])) or "-",
                  "+".join(("approve (%s)" % s["approve_rule"]) if (c == "approve" and (s.get("approve_rule") or "").strip()) else c
                           for c in s.get("class", [])) or "-"]
        flow.append(row(cells))
    recs = [REC_HEADER[mode], REC_SEP[mode]]
    for r in sorted(board.get("records", []), key=lambda r: idnum(r["id"])):
        cells = [r.get("name", ""), born_label(board, r, mode) + (" · unverified" if r.get("unverified") else "")]
        if mode == "vault":
            cells.append(r.get("route", "-"))
        recs.append(row(cells))
    has_data = any_row or bool(board.get("records"))
    out["data flow"] = flow if has_data else []
    out["records"] = recs if has_data else []
    bv = View(board, "before")
    av = View(board, "after")
    oo = []
    for e in board.get("only_owner", []):
        num = bv.num.get(e.get("step")) or av.num.get(e.get("step")) or 0
        oo.append(_oo_line(e, num))
    out["only the owner can do"] = oo
    out["special cases"] = ["- " + x for x in board.get("special_cases", [])]
    out["known unresolved"] = ["- " + x for x in board.get("unresolved", [])]
    return out


def tables_text(board):
    """The tables alone, as a fresh note body would carry them."""
    bl = print_blocks(board)
    meta = board["meta"]
    out = ["## When this runs", "", "**Trigger**: %s" % meta.get("trigger", ""),
           "**Finished when**: %s" % meta.get("finished_when", ""), ""]
    out += bl["before"] + [""]
    if bl["gaps"]:
        out += bl["gaps"] + [""]
    out += bl["sentence"] + [""]
    for name in ("after", "data flow", "records"):
        if bl[name]:
            out += ["## " + SECTION_TITLE[name], ""] + bl[name] + [""]
    for name in ("only the owner can do", "special cases", "known unresolved"):
        lines = bl[name] or (["None"] if name == "only the owner can do" else [])
        if lines:
            out += ["## " + SECTION_TITLE[name], ""] + lines + [""]
    return "\n".join(out)


def _sections(lines):
    """[(name, heading index, end index)] for every `## ` section."""
    heads = [(i, re.match(r"^##\s+(.+?)\s*$", l).group(1).strip().lower()) for i, l in enumerate(lines)
             if re.match(r"^##\s+(.+?)\s*$", l) and not l.startswith("###")]
    out = []
    for j, (i, name) in enumerate(heads):
        end = heads[j + 1][0] if j + 1 < len(heads) else len(lines)
        out.append((name, i, end))
    return out


def _find(lines, name):
    for n, i, e in _sections(lines):
        if n == name:
            return i, e
    return None


def _tables_in(lines, lo, hi, first_cell):
    """(start, end) of each table in lines[lo:hi] whose header's first cell is first_cell."""
    sf = _sf()
    out, i = [], lo
    while i < hi:
        if lines[i].lstrip().startswith("|") and i + 1 < hi and lines[i + 1].lstrip().startswith("|") \
                and sf.is_separator(sf.split_cells(lines[i + 1])):
            j = i + 2
            while j < hi and lines[j].lstrip().startswith("|"):
                j += 1
            if norm(sf.split_cells(lines[i])[0]) == first_cell:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def _insert_section(lines, name, body):
    """Put a new `## ` section where the canonical order wants it."""
    rank = SECTION_ORDER.index(name)
    at = len(lines)
    for n, i, _ in _sections(lines):
        if n in SECTION_ORDER and SECTION_ORDER.index(n) > rank:
            at = i
            break
    block = ["## " + SECTION_TITLE[name], ""] + body + [""]
    if at == len(lines):
        while lines and lines[-1] == "":
            lines.pop()
        lines += [""] + block
    else:
        lines[at:at] = block


def write_tables(text, board):
    """The note's text with the printed region (from the `**Trigger**` line to
    the end of `## Known unresolved`) replaced whole, the rest of the file
    left as it is. A file with no `**Trigger**` line
    yet gets each block in place instead."""
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith("**Trigger**:")), None)
    if start is not None:
        region = tables_text(board).split("\n")[2:]
        secs = _sections(lines)
        ku = [(i, e) for n, i, e in secs if n == "known unresolved" and i > start]
        if ku:
            end = ku[0][1]
        else:
            later = [i for n, i, e in secs if i > start and n not in SECTION_ORDER[:7]]
            end = later[0] if later else len(lines)
            if end == len(lines):
                region = region[:-1] if region and region[-1] == "" and lines and lines[-1] != "" else region
        foreign = _foreign_lines(lines[start:end])
        head = lines[:start]
        if foreign:
            head = head + foreign + [""]
        return "\n".join(head + region + lines[end:])
    return _write_blocks(text, board)


OWNED_HEADINGS = {"## " + SECTION_TITLE[n] for n in SECTION_ORDER[:7]}


def _foreign_lines(region):
    """The lines of the printed region the printer does not write: kept, in
    order, and moved above `**Trigger**` rather than erased."""
    out, sec = [], "when this runs"
    for i, line in enumerate(region):
        st = line.strip()
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m and not line.startswith("###"):
            sec = m.group(1).strip().lower()
            if line.strip() in OWNED_HEADINGS:
                continue
            out.append(line)
            continue
        if not st or st.startswith("|") or st.startswith(("**Trigger**:", "**Finished when**:")) or st in SENTENCE.values():
            continue
        if sec in ("only the owner can do", "special cases", "known unresolved") and \
                (st.startswith("- ") or norm(st).rstrip(".") == "none" or re.match(r"^\(.*\)$", st)):
            continue
        out.append(line)
    return out


def _write_blocks(text, board):
    """The note's text with every block the board carries printed in place.
    Words around the tables are kept; a section that is missing is added in
    its place."""
    bl = print_blocks(board)
    meta = board["meta"]
    mode = meta.get("mode", "vault")
    lines = text.split("\n")
    # When this runs
    sec = _find(lines, "when this runs")
    if sec is None:
        _insert_section(lines, "when this runs", ["**Trigger**: %s" % meta.get("trigger", ""),
                                                  "**Finished when**: %s" % meta.get("finished_when", ""), ""]
                        + bl["before"] + [""] + ((bl["gaps"] + [""]) if bl["gaps"] else []) + bl["sentence"])
    else:
        lo, hi = sec
        for key, label in (("trigger", "**Trigger**:"), ("finished_when", "**Finished when**:")):
            idx = next((i for i in range(lo, hi) if lines[i].startswith(label)), None)
            if idx is not None:
                lines[idx] = "%s %s" % (label, meta.get(key, ""))
            else:
                lines.insert(lo + 2 if lo + 1 < len(lines) and lines[lo + 1] == "" else lo + 1, "%s %s" % (label, meta.get(key, "")))
                hi += 1
        lo, hi = _find(lines, "when this runs")
        st = _tables_in(lines, lo, hi, "#")
        if st:
            a, e = st[0]
            lines[a:e] = bl["before"]
        else:
            fin = max(i for i in range(lo, hi) if lines[i].startswith(("**Trigger**", "**Finished when**")))
            lines[fin + 1:fin + 1] = [""] + bl["before"]
        lo, hi = _find(lines, "when this runs")
        bt = _tables_in(lines, lo, hi, "#")[0]
        gt = _tables_in(lines, lo, hi, "gap today")
        if gt:
            a, e = gt[0]
            if bl["gaps"]:
                lines[a:e] = bl["gaps"]
            else:
                del lines[a:e]
                if a < len(lines) and lines[a] == "" and a > 0 and lines[a - 1] == "":
                    del lines[a]
        elif bl["gaps"]:
            lines[bt[1]:bt[1]] = [""] + bl["gaps"]
        lo, hi = _find(lines, "when this runs")
        sidx = next((i for i in range(lo, hi) if lines[i] in SENTENCE.values()), None)
        if sidx is not None:
            lines[sidx] = SENTENCE[mode]
        else:
            tabs = _tables_in(lines, lo, hi, "#") + _tables_in(lines, lo, hi, "gap today")
            end = max(e for _, e in tabs)
            lines[end:end] = [""] + bl["sentence"]
    # After, Data flow, Records
    for name, first in (("after", "#"), ("data flow", "step"), ("records", "record")):
        sec = _find(lines, name)
        if not bl[name]:
            if sec is not None:
                a, e = sec
                del lines[a:e]
            continue
        if sec is None:
            _insert_section(lines, name, bl[name])
            continue
        lo, hi = sec
        t = _tables_in(lines, lo, hi, first)
        if t:
            a, e = t[0]
            lines[a:e] = bl[name]
        else:
            lines[lo + 1:lo + 1] = [""] + bl[name]
    # the three lists
    for name in ("only the owner can do", "special cases", "known unresolved"):
        new = bl[name] or (["None"] if name == "only the owner can do" else [])
        sec = _find(lines, name)
        if sec is None:
            if bl[name]:
                _insert_section(lines, name, new)
            continue
        lo, hi = sec
        idx = [i for i in range(lo + 1, hi) if lines[i].startswith("- ") or norm(lines[i]).rstrip(".") == "none"]
        if idx:
            first = idx[0]
            for i in reversed(idx):
                del lines[i]
            lines[first:first] = new
        elif new:
            at = lo + 1
            while at < hi and lines[at] == "":
                at += 1
            if at < hi and re.match(r"^\(.*\)$", lines[at].strip()):
                lines[at:at + 1] = new
            else:
                lines[lo + 1:lo + 1] = [""] + new
    return "\n".join(lines)


# ---------------------------------------------------------------- platforms

def platform_text(names, plats=None):
    plats = load_platforms() if plats is None else plats
    out = []
    if not plats:
        out.append("references/platforms.json is not there yet: every name below reads as not in the list.")
        out.append("")
    for name in names:
        e = match_platform(plats, name)
        if e is not None:
            out.append("## %s  (asked as `%s`, status %s%s)" % (e["name"], name, e.get("status", "?"),
                                                                ", checked %s" % e["checked"] if e.get("checked") else ""))
            out.append(json.dumps(e, ensure_ascii=False, indent=1))
        else:
            out.append("## %s: not in my list" % name)
            out.append("Nothing is guessed about it and nothing is refused because of it: the card is still drawn, "
                       "flagged unverified, and its route is `unknown` until the vendor answers. "
                       "The three questions for the vendor:")
            for i, q in enumerate(VENDOR_QUESTIONS, 1):
                out.append("%d. %s" % (i, q))
            out.append("The answer is written on that software's IT-Systems page, and the route changes then.")
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


# ---------------------------------------------------------------- printed (the page's data)

COPY_ROUTES = ("api", "auto-export", "manual-export", "unknown")
KIND_FAMILY = {"Pipe": "resident worker", "Watcher": "resident worker", "Gate bot": "Lark bot"}


def machines_of(board):
    """The machines the After needs, in first-use order, named by the rule
    (sopflow.py machine_keys, on the board): `<software> pipe`,
    `<source> watcher`, `Staff gate` or the Gate bot's own name."""
    if board["meta"].get("mode") != "vault":
        return []
    v = View(board, "after")
    recs = record_index(board)
    found, order = {}, []

    def add(key, data):
        if key not in found:
            found[key] = data
            order.append(key)
        return found[key]

    soft_routes = {}
    for r in board.get("records", []):
        if r.get("route") in COPY_ROUTES:
            soft_routes.setdefault(norm(strip_link(born_label(board, r, "vault"))), set()).add(r["route"])

    def pipe(r):
        soft = strip_link(born_label(board, r, "vault"))
        name = "%s pipe" % soft
        if len(soft_routes.get(norm(soft), ())) > 1:
            name += " · %s" % r["route"]
        return ("Pipe", norm(soft), r["route"]), {"kind": "Pipe", "name": name, "source": soft, "route": r["route"],
                                                   "named": False, "steps": [], "records": []}

    for sid in v.order:
        s = v.steps[sid]
        hand = s.get("hand", "-")
        if hand == "Watcher":
            m = add(("Watcher", norm(s.get("hand_name"))), {"kind": "Watcher", "name": "%s watcher" % s.get("hand_name", ""),
                                                           "source": s.get("hand_name", ""), "named": False, "steps": [], "records": []})
            m["steps"].append(sid)
            for w in s.get("writes", []):
                if w["record"] not in m["records"]:
                    m["records"].append(w["record"])
        elif hand == "Gate bot":
            nm = s.get("hand_name", "")
            m = add(("Gate bot", norm(nm) if nm else "staff gate"), {"kind": "Gate bot", "name": nm or "Staff gate", "source": None,
                                                                    "named": bool(nm), "steps": [], "records": []})
            m["steps"].append(sid)
            for x in [w["record"] for w in s.get("writes", [])] + [r["record"] for r in s.get("reads", [])]:
                if x not in m["records"]:
                    m["records"].append(x)
        if hand in MACHINE_HANDS:
            for rd in s.get("reads", []):
                r = recs.get(rd["record"])
                if r and r.get("route") in COPY_ROUTES and not is_hub_record(board, r):
                    key, data = pipe(r)
                    m = add(key, data)
                    if r["id"] not in m["records"]:
                        m["records"].append(r["id"])
                    if sid not in m["steps"]:
                        m["steps"].append(sid)
    for r in board.get("records", []):
        if r.get("route") in COPY_ROUTES and not is_hub_record(board, r):
            key, data = pipe(r)
            m = add(key, data)
            if r["id"] not in m["records"]:
                m["records"].append(r["id"])
    return [(k, found[k]) for k in order]


def _gate_tag(board, v, s):
    """The yellow tag (sopflow.py classify, on the board)."""
    hand = s.get("hand", "-") or "-"
    ai = hand != "-"
    ext = derived_external(board, s)
    classes = [c for c in s.get("class", []) if c != "approve"] + (["external"] if ext else [])
    wants = "approve" in s.get("class", [])
    a = strip_link(s.get("A", "")) if (s.get("A") or "").strip() not in EMPTY else (strip_link(owner_name(board)) or "the owner")
    r = strip_link(v.r_name(s)) or "the person"
    lead = (" · ".join(classes) + " · ") if classes else ""
    if ai and s.get("writes"):
        if hand == "Session":
            label = ""
            if classes:
                label = "%s · %s says yes first" % (" · ".join(classes), r)
            if wants or (classes and not same_person(a, r)):
                label = (label + " · approval · " + a) if label else "approval · %s" % a
            return label
        if classes or wants:
            return "%sapproval · %s" % (lead, a)
        return ""
    if wants:
        return "%sapproval · %s" % (lead, a)
    if classes:
        return "%s · by hand" % " · ".join(classes)
    return ""


def duty_of(board, s, mode):
    """The words on a step's pills, both languages, from duty-labels.json:
    r by the step's hand (by hand without a vault, so no machine word reaches
    that page), a by its classes (derived external included), the `none`
    row ("answers for it") when it has none, so an A pill always has words;
    c and i are the same for every step."""
    lab = duty_labels()
    hand = (s.get("hand") or "-") if mode == "vault" else "-"
    r = dict(lab["r"].get(hand, lab["r"]["-"]))
    cs = [c for c in CLASSES if c in (s.get("class") or [])] + (["external"] if derived_external(board, s) else [])
    a = dict(lab["a"]["none"])
    if cs:
        a = {}
        for lang in ("en", "zh"):
            head, tails = None, []
            for c in cs:
                h, _, t = lab["a"][c][lang].partition(" · ")
                head = head or h
                if t and t not in tails:
                    tails.append(t)
            a[lang] = " · ".join([head] + tails)
    return {"r": r, "a": a, "c": dict(lab["c"]), "i": dict(lab["i"])}


def printed(board, vault=None, built=None, numbers=None, date=None, note_name=None, findings=None):
    """What the page shows and does not compute.
    built: a sopflow BuiltState (None: registry not connected); numbers: the
    roster's {machine key: number}; findings: given, or lint's."""
    mode = board["meta"].get("mode", "vault")
    date = date or datetime.date.today().isoformat()
    bv, av = View(board, "before"), View(board, "after")
    recs = record_index(board)
    # machines and their numbers and built state
    machines = []
    for i, (key, m) in enumerate(machines_of(board), 1):
        k = "|".join(x for x in key if x is not None)
        n = (numbers or {}).get(k, i)
        row = built.find(m) if (built is not None and getattr(built, "connected", False)) else None
        name = row.get("name") if (row and m["kind"] == "Gate bot" and row.get("name")) else m["name"]
        machines.append({"n": n, "key": k, "name": name, "kind": m["kind"], "family": KIND_FAMILY[m["kind"]],
                         "built": "yes" if row else "no", "read": (getattr(built, "read_at", None) or "") if row else "",
                         "steps": m["steps"], "records": m["records"], "route": m.get("route")})
    hand_m = {}
    for m in machines:
        for sid in m["steps"]:
            if m["kind"] != "Pipe":
                hand_m[sid] = m
    # landing, by words and R, then held back for an unbuilt machine
    landed = {}
    free = {}
    for sid in bv.order:
        s = bv.steps[sid]
        free.setdefault((norm(s.get("text")), norm(strip_link(bv.r_name(s)))), []).append(sid)
    same_b = {}
    n_landed = 0
    for sid in av.order:
        s = av.steps[sid]
        hits = free.get((norm(s.get("text")), norm(strip_link(av.r_name(s)))), [])
        if not hits:
            landed[sid] = "changes"
            continue
        b = hits.pop(0)
        hand = s.get("hand", "-")
        wait = None
        if hand in ("Watcher", "Gate bot"):
            m = hand_m.get(sid)
            if not m or m["built"] != "yes":
                wait = "machine:%s" % (m["n"] if m else "?")
        elif hand == "Session" and not re.search(r"\bsession\b", s.get("text", ""), re.I):
            wait = "session:%s" % (strip_link(av.r_name(s)) or "the person")
        if wait:
            landed[sid] = landed[b] = "waiting " + wait
        else:
            landed[sid] = landed[b] = "same"
            n_landed += 1
        same_b[b] = sid
    if av.order:
        for sid in bv.order:
            landed.setdefault(sid, "changes")
    same_a = {v: k for k, v in same_b.items()}

    def records_of(s):
        out = []
        for x in [w["record"] for w in s.get("writes", [])] + [r["record"] for r in s.get("reads", [])]:
            nm = recs.get(x, {}).get("name", x)
            if nm not in out:
                out.append(nm)
        return out

    def rec_line(rid):
        r = recs.get(rid, {})
        if not r:
            return rid
        if is_hub_record(board, r):
            where = "born in the Data Hub"
        else:
            where = "born in %s" % strip_link(born_label(board, r, mode))
        tail = ""
        if mode == "vault" and r.get("route") not in (None, "-"):
            tail = " · " + ("not copied" if r["route"] == "none" else "%s into the Data Hub" % r["route"])
        return "%s · %s%s" % (r.get("name"), where, tail)

    def wait_words(w):
        kind, _, who = w.partition(":")
        return "same words, waiting on machine %s" % who if kind == "machine" else "same words, waiting on %s's Session" % who

    table = {"before": [], "after": []}
    for v in (bv, av):
        for sid in v.order:
            s = v.steps[sid]
            lv = landed.get(sid, "")
            moving = lv != "same" if av.order else False
            detail = []
            if v.which == "after" or not av.order:
                if s.get("writes"):
                    detail.append(["Writes", "; ".join("%s %s%s" % (w["verb"], rec_line(w["record"]), " (field: %s)" % w["field"] if w.get("field") else "") for w in s["writes"])])
                if s.get("reads"):
                    detail.append(["Reads", "; ".join(rec_line(r["record"]) for r in s["reads"])])
                if mode == "vault":
                    ms = [m for m in machines if sid in m["steps"]]
                    if ms:
                        detail.append(["Machines", "; ".join("%s %s · %s · %s" % (m["n"], m["name"], m["kind"], "built" if m["built"] == "yes" else "not built") for m in ms)])
            if v.which == "after":
                detail.append(["Today", "already done this way (Before step %d)" % bv.num[same_a[sid]] if lv == "same" else
                               (wait_words(lv[8:]) if lv.startswith("waiting ") else "not landed yet")])
            if (s.get("read_first") or "-") not in EMPTY:
                detail.append(["Read first", s["read_first"]])
            detail.append(["Done looks like", s.get("done", "")])
            detail.append(["Answers for it (A)", s.get("A", "")])
            if (s.get("C") or "-") not in EMPTY:
                detail.append(["Asked first (C)", s["C"]])
            if (s.get("I") or "-") not in EMPTY:
                detail.append(["Told after (I)", s["I"]])
            row = {"n": v.num[sid], "step": sid, "text": s.get("text", ""), "who": strip_link(v.r_name(s)),
                   "records": records_of(s), "moving": moving, "detail": detail}
            row.update({"hand": "", "tag": "", "after": "", "unbuilt": False})
            if v.which == "after":
                hand = s.get("hand", "-") or "-"
                row["hand"] = (hand_label(s, mode) if hand != "-" else "by hand") if mode == "vault" else ""
                row["tag"] = _gate_tag(board, v, s)
                row["unbuilt"] = any(m["built"] != "yes" for m in machines if sid in m["steps"])
                row["after"] = "same as Before step %d" % bv.num[same_a[sid]] if lv == "same" else \
                    (wait_words(lv[8:]) if lv.startswith("waiting ") else "not landed yet")
            else:
                if not av.order:
                    row["after"] = ""
                elif lv == "same":
                    row["after"] = "same as After step %d" % av.num[same_b[sid]]
                elif lv.startswith("waiting "):
                    row["after"] = wait_words(lv[8:])
                else:
                    row["after"] = "changes or goes away"
            table[v.which].append(row)
    labels = {}
    for r in board.get("records", []):
        lab = {"home": "born here · stays here, not copied" if r.get("route") == "none" else "born here",
               "chg": "changed here"}
        if mode == "vault":
            lab["copy"] = "copy · read only"
        labels[r["id"]] = lab
    nb = sum(1 for m in machines if m["built"] == "yes")
    connected = built is not None and getattr(built, "connected", False)
    final = note_name and os.path.splitext(os.path.basename(note_name))[0] != "draft"
    status = ("Final · the canonical SOP is the md next door: %s.md" % board["meta"].get("process", "")) if final \
        else "DRAFT · %s" % date
    out = {
        "generator": GENERATOR,
        "rendered": date,
        "status": status,
        "findings": sort_findings(findings if findings is not None else lint(board, mode)),
        "landed": landed,
        "landed_count": ("%d of %d" % (n_landed, len(av.order))) if av.order else "",
        "master_table": table,
        "record_labels": labels,
        "gaps": [{"what": g.get("what", ""), "noticed": g.get("noticed", "")} for g in board.get("gaps", [])],
        "duty": {s["id"]: duty_of(board, s, mode) for which in ("before", "after") for s in board["boards"][which]["steps"]},
    }
    if mode == "vault":
        out["machines"] = machines
        out["built"] = {"text": "%d of %d" % (nb, len(machines)),
                        "date": (getattr(built, "read_at", None) or "") if connected else ""}
        out["registry"] = {"connected": connected, "read_at": getattr(built, "read_at", None) if connected else None}
    return out


MARK_RE = {k: re.compile(r"/\*%s\*/.*?/\*/%s\*/" % (k, k), re.S) for k in ("live", "vault")}
def _strip_elems(html, shape):
    """Cut every element carrying data-shape="<shape>", children included."""
    rx = re.compile(r'<([a-zA-Z][a-zA-Z0-9]*)\b[^>]*\bdata-shape="%s"[^>]*>' % re.escape(shape))
    out, pos = [], 0
    while True:
        m = rx.search(html, pos)
        if not m:
            break
        tag = m.group(1)
        opener, closer = re.compile(r"<%s\b" % tag, re.I), re.compile(r"</%s\s*>" % tag, re.I)
        depth, i = 1, m.end()
        if m.group(0).endswith("/>"):
            depth = 0
        while depth:
            o, c = opener.search(html, i), closer.search(html, i)
            if not c:
                i = len(html)
                break
            if o and o.start() < c.start():
                depth, i = depth + 1, o.end()
            else:
                depth, i = depth - 1, c.end()
        out.append(html[pos:m.start()])
        pos = i if m.end() <= i else m.end()
    out.append(html[pos:])
    return "".join(out)


def strip_vault_only(html):
    """Cut the vault-only parts (`/*vault*/` blocks and data-shape="vault"
    elements) and nothing else: the live page of a board with no vault."""
    return MARK_RE["vault"].sub("", _strip_elems(html, "vault"))


def strip_marked(html, vault):
    """Every filed page loses its live-only parts (`/*live*/` blocks and
    data-shape="live" elements); without a vault it loses the vault-only
    parts too, so no vault word is left in the source."""
    html = _strip_elems(MARK_RE["live"].sub("", html), "live")
    if vault:
        return html
    return MARK_RE["vault"].sub("", _strip_elems(html, "vault"))


DATA_RE = re.compile(r'<script type="application/json" id="studio-data">.*?</script>\n?', re.S)
PAGE_SCRIPT = '<script id="studio-page">'


def page_html(board, pr, template=None):
    html = read_text(template or PAGE_PATH)
    html = DATA_RE.sub("", html)
    if PAGE_SCRIPT not in html:
        raise ValueError('the page has no <script id="studio-page">')
    html = strip_marked(html, board["meta"].get("mode") == "vault")
    blob = json.dumps({"mode": "read-only", "board": board, "printed": pr}, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    tag = '<script type="application/json" id="studio-data">\n%s\n</script>\n' % blob
    i = html.index(PAGE_SCRIPT)
    return html[:i] + tag + html[i:]


def render_page(note_path, map_path, vault=None, built=None, numbers=None, date=None, sop_errors=None):
    """sopflow.py render on a new page (or a map not yet written): the
    board rebuilt from the note plus the filed board.json, the page copied
    from canvas/template.html with its data block filled. Returns (html,
    findings, note errors)."""
    bj = board_json_for(note_path, map_path)
    board, layout, errors = board_from_note(note_path, vault=vault, board_json=bj)
    if errors:
        return None, [], errors
    fs = lint(board, board["meta"]["mode"], {"built": built, "from_note": True}) + layout
    pr = printed(board, vault, built=built, numbers=numbers, date=date, note_name=note_path, findings=fs)
    return page_html(board, pr), sort_findings(fs), []


# ---------------------------------------------------------------- build pack

def buildpack_text(board, process, built=None):
    mode = board["meta"].get("mode", "vault")
    bv, av = View(board, "before"), View(board, "after")
    pr = printed(board, built=built, findings=[])
    landed = pr["landed"]
    L = ["# Build Pack: %s" % process, "",
         "Printed by `sopboard.py buildpack` from the SOP's tables, whole, every time. Nobody edits it by hand; change the SOP and print it again.", ""]
    # pack 0
    L += ["## 0. Changes that need no %s" % ("machine" if mode == "vault" else "new tool"), ""]
    by = {}
    for sid in av.order:
        s = av.steps[sid]
        if landed.get(sid) == "changes" and (s.get("hand", "-") or "-") == "-":
            by.setdefault(strip_link(av.r_name(s)), []).append("After step %d: %s" % (av.num[sid], s.get("text", "")))
    gone = [sid for sid in bv.order if landed.get(sid) == "changes"]
    if not by and not gone:
        L.append("None: every change in the After is listed below." if mode == "vault" else "None.")
    for who in sorted(by):
        L.append("- **%s**" % who)
        for x in by[who]:
            L.append("  - %s" % x)
    if gone:
        L.append("- Before steps that change or go away: %s" % ", ".join(str(bv.num[x]) for x in gone))
    L += ["", "Done when: each Before step is rewritten to read exactly as its After step.", ""]
    if mode != "vault":
        return "\n".join(L).rstrip("\n") + "\n"
    # pack 1
    L += ["## 1. Vendor questions", ""]
    unk = [r for r in board.get("records", []) if r.get("route") == "unknown"]
    if not unk:
        L.append("None: no record has the route `unknown`.")
    for r in unk:
        L.append("- **%s**, born in %s. Ask the vendor:" % (r["name"], strip_link(born_label(board, r, mode))))
        for i, q in enumerate(VENDOR_QUESTIONS, 1):
            L.append("  %d. %s" % (i, q))
    L += ["", "Done when: each route is one of the other five words.", ""]
    L += ["## 2. Connect Lark", "", "Station 5, once per company.", "", "Done when: the registry exists.", ""]
    L += ["## 3. Tables", "", "At least these kinds of record, for the schema design sitting:"]
    for r in board.get("records", []):
        if r.get("route") != "none":
            L.append("- %s (%s)" % (r["name"], "Source" if is_hub_record(board, r) else "Mirror of %s" % strip_link(born_label(board, r, mode))))
    L += ["", "Done when: Table Registry rows exist and the names are aligned (Station 6).", ""]
    ms = pr.get("machines", [])
    recs = record_index(board)

    def stepnums(m):
        return ", ".join(str(av.num[s]) for s in m["steps"] if s in av.num) or "-"
    L += ["## 4. Pipes", ""]
    pipes = [m for m in ms if m["kind"] == "Pipe"]
    if not pipes:
        L.append("None.")
    for m in pipes:
        L.append("- %d. **%s**: route %s, records %s; %s" % (m["n"], m["name"], m["route"],
                 ", ".join(recs[x]["name"] for x in m["records"] if x in recs), "built" if m["built"] == "yes" else "not built"))
    L += ["", "Done when: built-state reads each one as installed.", ""]
    L += ["## 5. Watchers", ""]
    ws = [m for m in ms if m["kind"] == "Watcher"]
    if not ws:
        L.append("None.")
    for m in ws:
        whos = []
        for sid in m["steps"]:
            s = av.steps[sid]
            whos.append("%s (step %d, batch: %s)" % (strip_link(av.r_name(s)), av.num[sid], s.get("batch") or "not set yet"))
        L.append("- %d. **%s**: listens to %s; confirmer %s; %s" % (m["n"], m["name"], m["name"][:-len(" watcher")] if m["name"].endswith(" watcher") else m["name"],
                 "; ".join(whos), "built" if m["built"] == "yes" else "not built"))
    L += ["", "Done when: built-state reads each one, and its first batch card has been pressed.", ""]
    L += ["## 6. Gate bots", ""]
    gs = [m for m in ms if m["kind"] == "Gate bot"]
    if not gs:
        L.append("None.")
    for m in gs:
        L.append("- %d. **%s**: steps %s; %s" % (m["n"], m["name"], stepnums(m), "built" if m["built"] == "yes" else "not built"))
        for sid in m["steps"]:
            s = av.steps[sid]
            if any(born_outside(board, recs[w["record"]]) for w in s.get("writes", []) if w["record"] in recs) and not (s.get("menu_action") or "").strip():
                L.append("  - step %d: waiting on the product: menu action" % av.num[sid])
    L += ["", "Done when: built-state reads each one.", ""]
    L += ["## 7. Walk it again", "", "Run `sopflow.py check` on the SOP again and move `last_verified` to the day it was walked.", "",
          "Done when: the landed count equals the After (%s now)." % (pr.get("landed_count") or "nothing")]
    return "\n".join(L).rstrip("\n") + "\n"


# ---------------------------------------------------------------- land

class LandRefused(Exception):
    pass


def _step_tables(lines):
    """(before (start, end), after (start, end) or None) of the step tables."""
    secs = _sections(lines)
    after = next(((i, e) for n, i, e in secs if n == "after"), None)
    before = None
    for a, e in _tables_in(lines, 0, len(lines), "#"):
        if after and after[0] <= a < after[1]:
            continue
        before = (a, e)
        break
    at = _tables_in(lines, after[0], after[1], "#")[0] if after and _tables_in(lines, after[0], after[1], "#") else None
    if before is None:
        raise LandRefused("the note has no Before step table")
    return before, at


def _rows(lines, span):
    sf = _sf()
    return [(i, sf.split_cells(lines[i])) for i in range(span[0] + 2, span[1]) if lines[i].strip()]


def _key(cells):
    return (norm(cells[1]), norm(strip_link(cells[2])))


def _rerender(note_path, vault, built_path):
    stem = os.path.splitext(os.path.basename(note_path))[0]
    html = os.path.join(os.path.dirname(os.path.abspath(note_path)), stem, "flow.html")
    if not os.path.isfile(html):
        return "no map beside the note (looked for %s/flow.html): nothing reprinted" % stem
    cmd = ["render", note_path, html]
    if vault:
        cmd += ["--vault", vault]
    if built_path:
        cmd += ["--built-state", built_path]
    rc = _sf().main(cmd)
    return "map reprinted" if rc == 0 else "the map was not reprinted (render exit %d)" % rc


def land(note_path, after_n=None, removed=None, vault=None, built_path=None):
    """A landing rewrite, done by script: the Before step that matches After
    step `after_n` is rewritten to read as it (words and R), or Before step
    `removed`, which the After no longer has, is deleted. The filed board.json
    follows, so no card loses its place, and the map is reprinted. Returns a
    list of lines to print; raises LandRefused."""
    sf = _sf()
    text = read_text(note_path)
    lines = text.split("\n")
    bspan, aspan = _step_tables(lines)
    brows = _rows(lines, bspan)
    arows = _rows(lines, aspan) if aspan else []
    akeys = {_key(c) for _, c in arows}
    bj = board_json_for(note_path)
    board = json.loads(read_text(bj)) if bj else None
    out = []

    def card_for(cells, number):
        if not board:
            return None
        b = board["boards"]["before"]
        lanes = {l["id"]: l["name"] for l in b["lanes"]}
        order = flow_order(b)
        for sid in order:
            c = next(x for x in b["steps"] if x["id"] == sid)
            if (norm(c.get("text")), norm(strip_link(lanes.get(c["lane"], "")))) == _key(cells):
                return c
        if 0 < number <= len(order):
            c = next(x for x in b["steps"] if x["id"] == order[number - 1])
            if norm(strip_link(lanes.get(c["lane"], ""))) == norm(strip_link(cells[2])):
                return c
        return None

    if removed is not None:
        hit = [(i, c) for i, c in brows if c and c[0].strip() == str(removed)]
        if not hit:
            raise LandRefused("the Before has no step %d" % removed)
        li, cells = hit[0]
        if _key(cells) in akeys:
            raise LandRefused("Before step %d still has a matching After step (same words and R): it is not removed" % removed)
        card = card_for(cells, removed)
        del lines[li]
        for i, c in _rows(lines, (bspan[0], bspan[1] - 1)):
            if c[0].strip().isdigit() and int(c[0]) > removed:
                c[0] = str(int(c[0]) - 1)
                lines[i] = row(c)
        note = sf.Note(note_path)
        if note.after is None:
            secs = _sections(lines)
            df = next(((a, e) for n, a, e in secs if n == "data flow"), None)
            t = _tables_in(lines, df[0], df[1], "step") if df else []
            if t:
                for i in range(t[0][1] - 1, t[0][0] + 1, -1):
                    c = sf.split_cells(lines[i])
                    if c and c[0].strip().isdigit():
                        k = int(c[0])
                        if k == removed:
                            del lines[i]
                        elif k > removed:
                            c[0] = str(k - 1)
                            lines[i] = row(c)
                out.append("its Data flow row went with it; later rows renumbered")
        oo = _find(lines, "only the owner can do")
        if oo:
            for i in range(oo[0] + 1, oo[1]):
                if not lines[i].startswith("- "):
                    continue
                def renum(m):
                    if (m.group(1) or "").strip().lower() == "after":
                        return m.group(0)
                    k = int(m.group(3))
                    if k == removed:
                        out.append("NOTE  `Only the owner can do` names Before step %d, which is gone: say what it means now" % k)
                        return m.group(0)
                    return m.group(0) if k < removed else "%s%s%d" % (m.group(1) or "", m.group(2), k - 1)
                lines[i] = re.sub(r"(Before |After )?(\b[Ss]tep )(\d+)", renum, lines[i])
        if card is not None:
            b = board["boards"]["before"]
            order = flow_order(b)
            ix = order.index(card["id"])
            prev = order[ix - 1] if ix > 0 else None
            nxt = order[ix + 1] if ix + 1 < len(order) else None
            b["steps"] = [x for x in b["steps"] if x["id"] != card["id"]]
            b["links"] = [k for k in b["links"] if card["id"] not in (k["from"], k["to"])]
            b["layout"].get("slot", {}).pop(card["id"], None)
            board["only_owner"] = [x for x in board.get("only_owner", []) if x.get("step") != card["id"]]
            if prev and nxt and not any(k["from"] == prev and k["to"] == nxt for k in b["links"]):
                board["hi"]["K"] = board["hi"].get("K", 0) + 1
                b["links"].append({"id": "K%d" % board["hi"]["K"], "from": prev, "to": nxt, "via": "", "kind": "handoff"})
        out.insert(0, "Before step %d removed (the After no longer has it); later steps renumbered" % removed)
    else:
        hit = [(i, c) for i, c in arows if c and c[0].strip() == str(after_n)]
        if not hit:
            raise LandRefused("the note has no After step %d" % (after_n or 0))
        _, acells = hit[0]
        if any(_key(c) == _key(acells) for _, c in brows):
            raise LandRefused("After step %d has already landed: a Before step reads exactly as it" % after_n)
        note, _, _, _, _ = sf.analyse(note_path, vault, built_path)
        frow = next((r for r in note.flow if r["n"] == after_n), None)
        if frow and frow.get("hand_kind") in ("Watcher", "Gate bot") and not frow.get("hand_built"):
            raise LandRefused("After step %d waits on machine %s, which is not built: it has not landed"
                              % (after_n, frow.get("hand_machine") or "?"))
        free = [(i, c) for i, c in brows if _key(c) not in akeys]
        same_r = [(i, c) for i, c in free if norm(strip_link(c[2])) == norm(strip_link(acells[2]))]
        pick = None
        if len(same_r) == 1:
            pick = same_r[0]
        else:
            pool = same_r or free
            byn = [x for x in pool if x[1][0].strip() == str(after_n)]
            if len(byn) == 1:
                pick = byn[0]
        if pick is None:
            raise LandRefused("no single Before step can be matched to After step %d (%d still differ%s): rewrite it in a sitting"
                              % (after_n, len(same_r or free), " with the same R" if same_r else ""))
        li, bcells = pick
        number = int(bcells[0])
        card = card_for(bcells, number)
        bcells[1], bcells[2] = acells[1], acells[2]
        lines[li] = row(bcells)
        if card is not None:
            b = board["boards"]["before"]
            lane = next((l for l in b["lanes"] if l.get("kind") == "person" and same_person(l["name"], acells[2])), None)
            if lane is None:
                lane = next((l for l in board["boards"]["after"]["lanes"] if l.get("kind") == "person" and same_person(l["name"], acells[2])), None)
                if lane is None:
                    board["hi"]["L"] = board["hi"].get("L", 0) + 1
                    lane = {"id": "L%d" % board["hi"]["L"], "name": acells[2], "kind": "person", "role": ""}
                lane = dict(lane)
                b["lanes"].append(lane)
                b["layout"].setdefault("order", {"lanes": [], "stages": []}).setdefault("lanes", []).append(lane["id"])
            card["text"], card["lane"] = acells[1], lane["id"]
        out.insert(0, "Before step %d now reads as After step %d (words and R)" % (number, after_n))
    new = "\n".join(lines)
    with open(note_path, "w", encoding="utf-8") as fh:
        fh.write(new)
    if board is not None:
        with open(bj, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(board, ensure_ascii=False, indent=1) + "\n")
        out.append("board.json follows: the card keeps its place")
    out.append(_rerender(note_path, vault, built_path))
    return out


# ---------------------------------------------------------------- the canvas
#
# canvas <folder>     board.json -> canvas.html (template + one data block)
# apply <folder> ops  Claude's own changes, through apply_ops as the session
# canvas-in <folder>  the owner's Copy block -> checked, diffed, replayed as
#                     the owner through apply_ops, self-checked, written
#
# Files in <folder>/.canvas/: state.json (uid, rev written, last copy taken,
# whether apply ran since), issued.json (the board inside canvas.html),
# base.json (the last board taken from that file: issued.json until a copy
# is taken), issued-<rev>.json and base-<rev>.json (the same two for every
# file ever written, so a copy from an older file is compared with what was
# last taken from THAT file), taken/, stale/ and refused/ (every block kept).

CANVAS_FORMAT = "sop-canvas/1"
COPY_HEAD = "SOP-CANVAS-COPY 1"
COPY_END = "SOP-CANVAS-END"
COPY_WRAP = 1000
EXIT_DAMAGED, EXIT_WRONG_UID, EXIT_OLD_COPY, EXIT_STALE, EXIT_REFUSED, EXIT_MISMATCH = 3, 4, 5, 6, 7, 8
OWNER_META = ("process", "title", "trigger", "finished_when")
FROM_DISK = ("special_cases", "only_owner", "unresolved", "gaps")
LINE_BREAKS = re.compile(r"[\r\n]")
ID_RE = re.compile(r"^[LSTKRG][0-9]+$")
BIG_PAYLOAD = 60 * 1024


def refusal_words(exc):
    """An OpRefused in plain words, never raw JSON."""
    p = exc.payload or {}
    if exc.kind == "locked":
        b = "Before" if p.get("locked") == "before" else "After"
        return "the %s is locked, so nothing on it can change; tell Claude if it has to" % b
    if exc.kind == "needs-press":
        return "removing %s needs the owner's yes first (after he says so, run apply again with --pressed)" % ", ".join(p.get("ids", []))
    if exc.kind == "conflict":
        return "the same field was changed by someone else since: %s" % ", ".join("%s %s" % (c.get("id"), c.get("field")) for c in p.get("conflict", []))
    return str(p.get("error") or exc.kind)


class CopyRefused(Exception):
    def __init__(self, code, text):
        Exception.__init__(self, text)
        self.code = code
        self.text = text


def copy_sum(payload):
    """(sum) 32-bit FNV-1a, lowercase 8 hex, over the payload with its line
    breaks (CR and LF) removed and nothing else, so a space lost inside a
    card's words fails the sum. Char
    codes are taken one UTF-16 unit at a time, as JavaScript's charCodeAt;
    a valid payload is ASCII, so a unit is a byte."""
    h = 0x811c9dc5
    for ch in _utf16_units(LINE_BREAKS.sub("", payload)):
        h ^= ch
        h = (h * 0x01000193) & 0xffffffff
    return "%08x" % h


def _utf16_units(s):
    for c in s:
        o = ord(c)
        if o > 0xffff:
            o -= 0x10000
            yield 0xd800 + (o >> 10)
            yield 0xdc00 + (o & 0x3ff)
        else:
            yield o


def copy_chars(payload):
    return len(LINE_BREAKS.sub("", payload))


def ascii_escape(s):
    return "".join(c if ord(c) < 128 else "".join("\\u%04x" % u for u in _utf16_units(c)) for c in s)


def _unescape(s):
    try:
        return json.loads('"%s"' % s.replace('"', '\\"'))
    except ValueError:
        return s


LONE = re.compile(r"[\ud800-\udfff]")  # after json.loads a valid pair is one character, so any left is half of one


def _drop_lone_surrogates(x, count):
    if isinstance(x, str):
        n = len(LONE.findall(x))
        if n:
            count[0] += n
            return LONE.sub("", x)
        return x
    if isinstance(x, list):
        return [_drop_lone_surrogates(v, count) for v in x]
    if isinstance(x, dict):
        return {_drop_lone_surrogates(k, count): _drop_lone_surrogates(v, count) for k, v in x.items()}
    return x


def make_copy_block(uid, process, rev, copy_n, board, note="", view="before", at=None, changed=""):
    """The block the page's Copy button makes, in Python (tests, and the
    reference for canvas/COPY-FORMAT.md)."""
    payload = json.dumps({"board": board, "note": note, "view": view}, ensure_ascii=True, separators=(",", ":"))
    at = at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [COPY_HEAD,
             "uid: %s | process: %s | rev: %d | copy: %d | at: %s" % (uid, ascii_escape(process or ""), rev, copy_n, at),
             "changed: %s" % (changed or "-"),
             "sum: %s | chars: %d" % (copy_sum(payload), copy_chars(payload))]
    lines += [payload[i:i + COPY_WRAP] for i in range(0, len(payload), COPY_WRAP)] or [""]
    lines.append(COPY_END)
    return "\n".join(lines)


def _field(line, key):
    m = re.search(r"(?:^|[|·])\s*%s\s*:\s*(.*?)\s*(?=[|·]|$)" % key, line)
    return m.group(1).strip() if m else None


def parse_copy_block(text):
    """The last Copy block in some text, checked: frame, sum, chars, parse.
    Raises CopyRefused(EXIT_DAMAGED) on any of them."""
    lines = (text or "").replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    starts = [i for i, l in enumerate(lines) if l.strip() == COPY_HEAD]
    if not starts:
        raise CopyRefused(EXIT_DAMAGED, "no SOP-CANVAS-COPY block found. Press Copy on the canvas again.")
    rest = lines[starts[-1] + 1:]
    head = []
    while rest and len(head) < 3:
        l = rest.pop(0)
        if l.strip():
            head.append(l.strip())
    if len(head) < 3 or not head[0].startswith("uid:") or not head[1].startswith("changed:") or not head[2].startswith("sum:"):
        raise CopyRefused(EXIT_DAMAGED, "the block's header is cut off or mangled. Copy again.")
    ends = [i for i, l in enumerate(rest) if l.strip() == COPY_END]
    if not ends:
        raise CopyRefused(EXIT_DAMAGED, "the block is cut off (no SOP-CANVAS-END line). Copy again.")
    payload = "".join(l.strip("\r\n") for l in rest[:ends[0]])
    out = {"uid": _field(head[0], "uid") or "", "process": _unescape(_field(head[0], "process") or ""),
           "at": _field(head[0], "at") or "", "changed": head[1][len("changed:"):].strip(),
           "sum": (_field(head[2], "sum") or "").lower(), "block": "\n".join(lines[starts[-1]:starts[-1] + 4 + ends[0] + 1])}
    try:
        out["rev"], out["copy"] = int(_field(head[0], "rev")), int(_field(head[0], "copy"))
        want_chars = int(_field(head[2], "chars"))
    except (TypeError, ValueError):
        raise CopyRefused(EXIT_DAMAGED, "the block's header is mangled (rev, copy or chars unreadable). Copy again.")
    if any(ord(c) > 127 for c in payload):
        raise CopyRefused(EXIT_DAMAGED, "the payload holds non-ASCII characters, so something rewrote it on the way. Copy again.")
    if copy_chars(payload) != want_chars:
        raise CopyRefused(EXIT_DAMAGED, "the payload is %d characters, the header says %d: cut off or mangled. Copy again."
                          % (copy_chars(payload), want_chars))
    got = copy_sum(payload)
    if got != out["sum"]:
        raise CopyRefused(EXIT_DAMAGED, "the sum does not match (header %s, payload %s): the block was changed on the way. Copy again."
                          % (out["sum"], got))
    try:
        data = json.loads(payload)
    except ValueError as exc:
        raise CopyRefused(EXIT_DAMAGED, "the payload does not parse (%s). Copy again." % exc)
    if not isinstance(data, dict) or not isinstance(data.get("board"), dict):
        raise CopyRefused(EXIT_DAMAGED, "the payload holds no board. Copy again.")
    dropped = [0]
    out["payload"] = _drop_lone_surrogates(data, dropped)
    out["dropped"] = dropped[0]
    return out


# ---- comparing boards

def _canon_step(s):
    c = {}
    for k, v in s.items():
        if k in OPTIONAL_STEP and not v:
            continue
        c[k] = v
    c["writes"] = [dict({"field": "", "in": ""}, **w) for w in c.get("writes", []) or []]
    c["reads"] = [dict({"view": "", "lane": ""}, **r) for r in c.get("reads", []) or []]
    c.setdefault("class", [])
    return c


def _canon_lane(l):
    c = {k: v for k, v in l.items() if not (k == "it_page" and not v)}
    if c.get("kind") == "person":
        c.setdefault("role", "")
    else:
        c.pop("role", None)
    return c


def comparable(board):
    """A board as two are compared: rev, hi and history dropped, lists keyed
    by id, empty optional step fields dropped."""
    out = {k: copy.deepcopy(v) for k, v in board.items() if k not in ("rev", "hi", "history")}
    byid = lambda xs: sorted(xs, key=lambda x: (str(x.get("id", ""))[:1], idnum(x.get("id", ""))))
    for which in ("before", "after"):
        b = out.get("boards", {}).get(which)
        if not isinstance(b, dict):
            continue
        b["lanes"] = byid([_canon_lane(l) for l in b.get("lanes", [])])
        b["stages"] = byid(b.get("stages", []))
        b["steps"] = byid([_canon_step(s) for s in b.get("steps", [])])
        b["links"] = byid([dict({"via": "", "kind": "handoff"}, **k) for k in b.get("links", [])])
        lay = b.setdefault("layout", {})
        if not lay.get("width"):
            lay.pop("width", None)
        lay.setdefault("slot", {})
    out["records"] = byid([dict({"platform": "", "unverified": False}, **r) for r in out.get("records", [])])
    out["gaps"] = byid(out.get("gaps", []))
    return out


def take_owner_fields(pasted, disk):
    """The pasted board with every field the owner may not change read from
    disk. Returns (board, ignored lines) when asked through
    take_owner_fields_report; this form returns the board only."""
    return _take_owner(pasted, disk)[0]


def _take_owner(pasted, disk):
    t = copy.deepcopy(pasted)
    ignored = []
    t["schema"] = disk.get("schema", 1)
    pm = t.get("meta") if isinstance(t.get("meta"), dict) else {}
    meta = copy.deepcopy(disk["meta"])
    for k, v in pm.items():
        if k in OWNER_META:
            meta[k] = v
        elif v != disk["meta"].get(k):
            ignored.append("meta.%s %s -> %s" % (k, json.dumps(disk["meta"].get(k), ensure_ascii=False), json.dumps(v, ensure_ascii=False)))
    t["meta"] = meta
    for k in FROM_DISK:
        if k in t and comparable({k: t[k]}).get(k) != comparable({k: disk.get(k)}).get(k) and k != "only_owner":
            ignored.append(k)
        t[k] = copy.deepcopy(disk.get(k, []))
    steps = {s["id"] for b in (t.get("boards") or {}).values() if isinstance(b, dict) for s in b.get("steps", [])}
    t["only_owner"] = [x for x in t["only_owner"] if x.get("step") in steps]
    roles = {}
    for which in ("before", "after"):
        for l in disk["boards"][which]["lanes"]:
            if l.get("kind") == "person":
                roles.setdefault(l["id"], l.get("role", ""))
    for which in ("before", "after"):
        b = (t.get("boards") or {}).get(which)
        if not isinstance(b, dict):
            continue
        dl = {l["id"]: l for l in disk["boards"][which]["lanes"]}
        for l in b.get("lanes", []):
            if l.get("kind") == "person":
                want = dl[l["id"]].get("role", "") if l["id"] in dl else roles.get(l["id"], "")
                if (l.get("role") or "") != want:
                    ignored.append("role of row %s" % l["id"])
                l["role"] = want
    t["rev"] = disk.get("rev", 0)
    t["history"] = disk.get("history", [])
    hi = dict(disk.get("hi", {}))
    for k, v in (pasted.get("hi") or {}).items():
        if isinstance(v, int) and v > hi.get(k, 0):
            hi[k] = v
    t["hi"] = hi
    return t, ignored


def check_board(b):
    """The data check (PLAN D1): the shape first, then every reference.
    Returns a list of plain errors, empty when the board reads."""
    bad = check_board_shape(b)
    if bad:
        return [bad]
    errs = []
    recs = {r["id"] for r in b.get("records", [])}
    for which in ("before", "after"):
        bd = b["boards"][which]
        W = which.capitalize()
        lanes = {l["id"]: l for l in bd["lanes"]}
        stages = {st["id"] for st in bd["stages"]}
        steps = {s["id"] for s in bd["steps"]}
        for s in bd["steps"]:
            sid = s["id"]
            ln = lanes.get(s.get("lane"))
            if ln is None:
                errs.append("%s step %s sits in row %s, which is not on the %s" % (W, sid, s.get("lane"), W))
            elif ln.get("kind") != "person":
                errs.append("%s step %s sits in row %s (%s), which is not a person's row" % (W, sid, s.get("lane"), ln.get("name")))
            if s.get("stage") not in stages:
                errs.append("%s step %s sits in stage %s, which is not on the %s" % (W, sid, s.get("stage"), W))
            for fl, words in (("lands_in", "lands in"), ("reads_from", "reads from")):
                v = s.get(fl)
                if not v:
                    continue
                if which == "after":
                    errs.append("After step %s has %s, which only a Before step has" % (sid, words))
                    continue
                if not isinstance(v, list):
                    errs.append("Before step %s: %s is not a list" % (sid, words))
                    continue
                for x in v:
                    if lanes.get(x, {}).get("kind") != "system":
                        errs.append("Before step %s %s %s, which is not a system row on the Before" % (sid, words, x))
            for fl, words in (("writes", "writes"), ("reads", "reads")):
                for t in s.get(fl) or []:
                    if not isinstance(t, dict) or t.get("record") not in recs:
                        errs.append("%s step %s %s record %s, which does not exist" % (W, sid, words, t.get("record") if isinstance(t, dict) else t))
        for k in bd["links"]:
            for end in ("from", "to"):
                if k.get(end) not in steps:
                    errs.append("%s line %s: its %s end %s is not a step on the %s" % (W, k["id"], end, k.get(end), W))
    after_lanes = {l["id"] for l in b["boards"]["after"]["lanes"]}
    for r in b.get("records", []):
        if r.get("born_in") not in after_lanes:
            errs.append("record %s is born in row %s, which is not on the After" % (r["id"], r.get("born_in")))
    return errs


def check_board_shape(b):
    """The pasted board reads as a board: keys there, ids well formed and
    not doubled. Returns an error text or None."""
    if not isinstance(b.get("meta"), dict) or not isinstance(b.get("boards"), dict):
        return "the board has no meta or no boards"
    seen = set()
    for which in ("before", "after"):
        bd = b["boards"].get(which)
        if not isinstance(bd, dict):
            return "the board has no %s board" % which
        for key, kind in (("lanes", "L"), ("stages", "S"), ("steps", "T"), ("links", "K")):
            xs = bd.get(key)
            if not isinstance(xs, list) or any(not isinstance(x, dict) for x in xs):
                return "the %s board's %s is not a list of objects" % (which, key)
            mine = set()
            for x in xs:
                xid = x.get("id")
                if not isinstance(xid, str) or not ID_RE.match(xid) or xid[0] != kind:
                    return "a %s id on the %s board is malformed: %r" % (key[:-1], which, xid)
                if xid in mine or (kind != "L" and xid in seen):
                    return "id %s appears twice" % xid
                mine.add(xid)
            seen |= mine if key != "lanes" else set()
        lay = bd.get("layout")
        if not isinstance(lay, dict) or not isinstance(lay.get("order"), dict) or not isinstance(lay.get("slot", {}), dict):
            return "the %s board's layout is malformed" % which
    recs = b.get("records", [])
    if not isinstance(recs, list) or len({r.get("id") for r in recs}) != len(recs) or \
            any(not ID_RE.match(str(r.get("id", ""))) or not str(r.get("id")).startswith("R") for r in recs):
        return "the records are malformed or doubled"
    return None


def _diff_paths(a, b, path="", out=None):
    out = [] if out is None else out
    if len(out) >= 25:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if a.get(k, "<missing>") != b.get(k, "<missing>"):
                _diff_paths(a.get(k, "<missing>"), b.get(k, "<missing>"), "%s.%s" % (path, k) if path else str(k), out)
    elif isinstance(a, list) and isinstance(b, list) and all(isinstance(x, dict) and "id" in x for x in a + b):
        ia, ib = {x["id"]: x for x in a}, {x["id"]: x for x in b}
        for k in sorted(set(ia) | set(ib), key=lambda x: (x[:1], idnum(x))):
            if ia.get(k) != ib.get(k):
                _diff_paths(ia.get(k, "<missing>"), ib.get(k, "<missing>"), "%s[%s]" % (path, k), out)
    else:
        out.append("%s: script %s, page %s" % (path, json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False)))
    return out


# ---- the diff: two boards to ops in apply_ops's own vocabulary

def _sv(field, v):
    """A step field's value as two are compared."""
    if field in OPTIONAL_STEP and not v:
        return None
    if field == "writes":
        return [dict({"field": "", "in": ""}, **w) for w in v or []]
    if field == "reads":
        return [dict({"view": "", "lane": ""}, **r) for r in v or []]
    if field == "class":
        return list(v or [])
    return v


def _order_after(old_order, old_ids, new_ids, added):
    return [x for x in old_order if x in new_ids and x in old_ids] + [x for x in added if x not in old_order]


def diff_board(old, new):
    """Ops that turn `old` into `new` through apply_ops (actor owner, pressed).
    Order: lines removed; rows and stages added and changed; the board's
    words; records added and changed; steps added, changed and moved; lines
    added and changed; steps, records, stages, rows removed; order and widths."""
    ops = []
    W = ("before", "after")
    ob = {w: old["boards"][w] for w in W}
    nb = {w: new["boards"][w] for w in W}
    idx = lambda xs: {x["id"]: x for x in xs}
    # lines gone
    for w in W:
        nk = idx(nb[w]["links"])
        for k in ob[w]["links"]:
            if k["id"] not in nk:
                ops.append({"op": "unlink", "board": w, "id": k["id"]})
    # rows and stages
    added_lanes, added_stages = {w: [] for w in W}, {w: [] for w in W}
    for w in W:
        ol, os_ = idx(ob[w]["lanes"]), idx(ob[w]["stages"])
        for l in nb[w]["lanes"]:
            if l["id"] not in ol:
                f = {"name": l.get("name", ""), "kind": l.get("kind", "person")}
                if l.get("kind") == "system":
                    f["sys"] = l.get("sys")
                    if l.get("it_page"):
                        f["it_page"] = l["it_page"]
                ops.append({"op": "add-lane", "board": w, "id": l["id"], "fields": f})
                added_lanes[w].append(l["id"])
        for st in nb[w]["stages"]:
            if st["id"] not in os_:
                ops.append({"op": "add-stage", "board": w, "id": st["id"], "fields": {"name": st.get("name", "")}})
                added_stages[w].append(st["id"])
        for l in nb[w]["lanes"]:
            o = ol.get(l["id"])
            if o is None:
                continue
            for f in ("kind", "name", "sys", "it_page"):
                if (l.get(f) or "") != (o.get(f) or ""):
                    ops.append({"op": "set", "board": w, "id": l["id"], "field": f, "value": l.get(f) or ""})
        for st in nb[w]["stages"]:
            o = os_.get(st["id"])
            if o is not None and st.get("name", "") != o.get("name", ""):
                ops.append({"op": "set", "board": w, "id": st["id"], "field": "name", "value": st.get("name", "")})
    # the board's words
    for f in OWNER_META:
        if new["meta"].get(f, "") != old["meta"].get(f, ""):
            ops.append({"op": "set", "id": "meta", "field": f, "value": new["meta"].get(f, "")})
    # records
    orc = idx(old.get("records", []))
    for r in new.get("records", []):
        o = orc.get(r["id"])
        if o is None:
            f = {k: r[k] for k in ("name", "born_in", "route", "platform", "unverified") if k in r}
            ops.append({"op": "add-record", "id": r["id"], "fields": f})
            continue
        for f in ("name", "born_in", "route", "platform", "unverified"):
            changed_home = f == "route" and r.get("born_in") != o.get("born_in")
            if r.get(f) != o.get(f) or changed_home:
                ops.append({"op": "set", "id": r["id"], "field": f, "value": r.get(f)})
    # steps
    for w in W:
        os_ = idx(ob[w]["steps"])
        nslot = nb[w]["layout"].get("slot", {}) or {}
        oslot = ob[w]["layout"].get("slot", {}) or {}
        for s in nb[w]["steps"]:
            o = os_.get(s["id"])
            if o is None:
                f = {}
                for k in STEP_FIELDS:
                    v = _sv(k, s.get(k))
                    if v is None or (k == "system" and s.get("lands_in")):
                        continue
                    f[k] = v
                op = {"op": "add-step", "board": w, "id": s["id"], "lane": s["lane"], "stage": s["stage"], "fields": f}
                if s["id"] in nslot:
                    op["slot"] = nslot[s["id"]]
                ops.append(op)
                continue
            for k in LANE_LISTS + tuple(x for x in STEP_FIELDS if x not in LANE_LISTS):
                if k == "system" and s.get("lands_in"):
                    continue
                a, c = _sv(k, o.get(k)), _sv(k, s.get(k))
                if a != c:
                    empty = [] if k in LANE_LISTS + ("writes", "reads", "class") else ""
                    ops.append({"op": "set", "board": w, "id": s["id"], "field": k, "value": c if c is not None else empty})
            if (s["lane"], s["stage"]) != (o["lane"], o["stage"]) or nslot.get(s["id"]) != oslot.get(s["id"]):
                op = {"op": "move", "board": w, "id": s["id"], "lane": s["lane"], "stage": s["stage"]}
                if s["id"] in nslot:
                    op["slot"] = nslot[s["id"]]
                ops.append(op)
    # lines
    for w in W:
        ok = idx(ob[w]["links"])
        for k in nb[w]["links"]:
            o = ok.get(k["id"])
            if o is None:
                ops.append({"op": "link", "board": w, "id": k["id"], "from": k["from"], "to": k["to"],
                            "via": k.get("via", "") or "", "kind": k.get("kind", "handoff")})
                continue
            if (k["from"], k["to"]) != (o["from"], o["to"]):
                ops.append({"op": "set", "board": w, "id": k["id"], "field": "ends", "value": [k["from"], k["to"]]})
            for f, dflt in (("via", ""), ("kind", "handoff")):
                if (k.get(f) or dflt) != (o.get(f) or dflt):
                    ops.append({"op": "set", "board": w, "id": k["id"], "field": f, "value": k.get(f) or dflt})
    # removals: steps, records, stages, rows
    for w in W:
        ns = idx(nb[w]["steps"])
        for s in ob[w]["steps"]:
            if s["id"] not in ns:
                ops.append({"op": "remove", "board": w, "id": s["id"]})
    nr = idx(new.get("records", []))
    for r in old.get("records", []):
        if r["id"] not in nr:
            ops.append({"op": "remove", "id": r["id"]})
    for w in W:
        ns = idx(nb[w]["stages"])
        for st in ob[w]["stages"]:
            if st["id"] not in ns:
                ops.append({"op": "remove", "board": w, "id": st["id"]})
        nl = idx(nb[w]["lanes"])
        for l in ob[w]["lanes"]:
            if l["id"] not in nl:
                ops.append({"op": "remove", "board": w, "id": l["id"]})
    # order and widths
    for w in W:
        for what, added in (("lanes", added_lanes[w]), ("stages", added_stages[w])):
            new_ids = {x["id"] for x in nb[w][what]}
            old_ids = {x["id"] for x in ob[w][what]}
            got = _order_after(ob[w]["layout"].get("order", {}).get(what, []), old_ids, new_ids, added)
            want = list(nb[w]["layout"].get("order", {}).get(what, []))
            if got != want:
                ops.append({"op": "reorder", "board": w, "what": what, "order": want})
        ow, nw = ob[w]["layout"].get("width") or {}, nb[w]["layout"].get("width") or {}
        for sid in sorted(set(ow) | set(nw), key=idnum):
            if ow.get(sid) != nw.get(sid) and sid in {x["id"] for x in nb[w]["stages"]}:
                ops.append({"op": "resize", "board": w, "stage": sid, "width": nw.get(sid)})
    # ids only rise: the adds of one kind go in id order, across both boards
    for kind in ("add-lane", "add-stage", "add-step", "link", "add-record"):
        at = [i for i, op in enumerate(ops) if op["op"] == kind]
        for i, op in zip(at, sorted((ops[i] for i in at), key=lambda o: idnum(o.get("id")))):
            ops[i] = op
    return ops


# ---- the change list, in words

STEP_LABEL = {"text": "words", "A": "A", "C": "C", "I": "I", "done": "done looks like", "read_first": "read first",
              "system": "lands in (words)", "hand": "hand", "hand_name": "hand's name", "batch": "how often",
              "class": "approval class", "approve_rule": "approve rule", "menu_action": "menu action",
              "writes": "writes", "reads": "reads"}


def _q(v):
    return '"%s"' % ("" if v is None else v)


def describe_ops(ops, old, new):
    """{"BOARD"|"BEFORE"|"AFTER": {category: [lines]}}, and the layout lines
    apart. Categories: rows, stages, steps, lines, records, layout."""
    out = {sec: {c: [] for c in ("rows", "stages", "steps", "lines", "records", "layout")} for sec in ("BOARD", "BEFORE", "AFTER")}
    views = {("old", w): View(old, w) for w in ("before", "after")}
    views.update({("new", w): View(new, w) for w in ("before", "after")})

    def lane_name(w, lid, side="new"):
        b = (new if side == "new" else old)["boards"][w]
        for l in b["lanes"]:
            if l["id"] == lid:
                return l["name"]
        return lid

    def stage_name(w, sid, side="new"):
        b = (new if side == "new" else old)["boards"][w]
        for st in b["stages"]:
            if st["id"] == sid:
                return st.get("name") or sid
        return sid

    def num(w, sid, side="old"):
        n = views[(side, w)].num.get(sid)
        return " (step %d)" % n if n else ""

    def rec_name(rid):
        for r in new.get("records", []) + old.get("records", []):
            if r["id"] == rid:
                return r.get("name", rid)
        return rid

    def touches(v):
        return ", ".join("%s%s" % (rec_name(x.get("record")), (" " + x["verb"]) if x.get("verb") else "") for x in v or []) or "none"

    def find(w, key, xid, side):
        for x in (new if side == "new" else old)["boards"][w][key]:
            if x["id"] == xid:
                return x
        return {}

    for op in ops:
        kind, w = op["op"], op.get("board")
        sec = (w or "").upper() if w else ("AFTER" if kind in ("add-record",) or str(op.get("id", "")).startswith("R") else "BOARD")
        put = lambda cat, line: out[sec][cat].append(line)
        xid = op.get("id")
        if kind == "add-lane":
            f = op["fields"]
            put("rows", '+ row %s "%s" (%s)' % (xid, f["name"], "person" if f.get("kind") == "person" else "system: %s" % f.get("sys")))
        elif kind == "add-stage":
            put("stages", '+ stage %s "%s"' % (xid, op["fields"].get("name", "")))
        elif kind == "add-step":
            n = views[("new", w)].num.get(xid)
            tail = "".join("  %s: %s" % (lab, ", ".join(lane_name(w, x) for x in op["fields"][fl]))
                           for fl, lab in (("lands_in", "lands in"), ("reads_from", "reads from")) if op["fields"].get(fl))
            if not op["fields"].get("lands_in") and op["fields"].get("system") and w == "before":
                tail = "  lands in (words): %s%s" % (op["fields"]["system"], tail)
            put("steps", '+ step %s in %s / %s: "%s"%s%s' % (xid, lane_name(w, op["lane"]), stage_name(w, op["stage"]),
                                                          op["fields"].get("text", ""), tail, "   (will be step %d)" % n if n else ""))
        elif kind == "add-record":
            f = op["fields"]
            put("records", '+ record %s "%s", born in %s' % (xid, f.get("name"), lane_name("after", f.get("born_in"))))
        elif kind == "link":
            put("lines", "+ %s %s -> %s%s" % ("hand-off" if op.get("kind", "handoff") == "handoff" else "rework line",
                                              op["from"], op["to"], ", via %s" % op["via"] if op.get("via") else ""))
        elif kind == "unlink":
            k = find(w, "links", xid, "old")
            put("lines", "- %s %s -> %s" % ("hand-off" if k.get("kind", "handoff") == "handoff" else "rework line", k.get("from"), k.get("to")))
        elif kind == "remove":
            if xid.startswith("T"):
                s = find(w, "steps", xid, "old")
                put("steps", '- step %s%s in %s / %s: "%s"' % (xid, num(w, xid).replace("(step", "(was step"), lane_name(w, s.get("lane"), "old"),
                                                          stage_name(w, s.get("stage"), "old"), s.get("text", "")))
            elif xid.startswith("L"):
                put("rows", '- row %s "%s"' % (xid, lane_name(w, xid, "old")))
            elif xid.startswith("S"):
                put("stages", '- stage %s "%s"' % (xid, stage_name(w, xid, "old")))
            elif xid.startswith("R"):
                put("records", '- record %s "%s"' % (xid, rec_name(xid)))
        elif kind == "move":
            s = find(w, "steps", xid, "old")
            if (op["lane"], op["stage"]) != (s.get("lane"), s.get("stage")):
                line = "~ step %s%s moved: %s / %s -> %s / %s" % (xid, num(w, xid), lane_name(w, s.get("lane"), "old"), stage_name(w, s.get("stage"), "old"),
                                                                  lane_name(w, op["lane"]), stage_name(w, op["stage"]))
                if op["lane"] != s.get("lane"):
                    line += "        R: %s -> %s" % (lane_name(w, s.get("lane"), "old"), lane_name(w, op["lane"]))
                put("steps", line)
            else:
                oslot = (old["boards"][w]["layout"].get("slot") or {}).get(xid, 0)
                put("layout", "step %s slot %s -> %s" % (xid, oslot, op.get("slot")))
        elif kind == "reorder":
            put("layout", "%s reordered" % ("rows" if op["what"] == "lanes" else "stages"))
        elif kind == "resize":
            ow = (old["boards"][w]["layout"].get("width") or {}).get(op["stage"], WIDTH_MIN)
            put("layout", "stage %s width %s -> %s" % (op["stage"], ow, op["width"] if op["width"] is not None else WIDTH_MIN))
        elif kind == "set":
            f, v = op["field"], op["value"]
            if xid == "meta":
                put("rows", "~ %s: %s -> %s" % (f.replace("_", " "), _q(old["meta"].get(f)), _q(v)))
            elif xid.startswith("L"):
                o = find(w, "lanes", xid, "old")
                if f == "name":
                    put("rows", '~ row %s renamed: "%s" -> "%s"' % (xid, o.get("name"), v))
                else:
                    put("rows", "~ row %s %s: %s -> %s" % (xid, f, _q(o.get(f)), _q(v)))
            elif xid.startswith("S"):
                put("stages", '~ stage %s renamed: "%s" -> "%s"' % (xid, stage_name(w, xid, "old"), v))
            elif xid.startswith("K"):
                k = find(w, "links", xid, "old")
                if f == "ends":
                    put("lines", "~ line %s now %s -> %s (was %s -> %s)" % (xid, v[0], v[1], k.get("from"), k.get("to")))
                else:
                    put("lines", "~ line %s -> %s %s: %s -> %s" % (k.get("from"), k.get("to"), f, _q(k.get(f)), _q(v)))
            elif xid.startswith("R"):
                o = next((r for r in old.get("records", []) if r["id"] == xid), {})
                if f == "born_in":
                    put("records", "~ record %s born in: %s -> %s" % (xid, lane_name("after", o.get("born_in"), "old"), lane_name("after", v)))
                elif f == "route" and v == o.get("route"):
                    continue
                else:
                    put("records", "~ record %s %s: %s -> %s" % (xid, f, _q(o.get(f)), _q(v)))
            elif xid.startswith("T"):
                s = find(w, "steps", xid, "old")
                if f in LANE_LISTS:
                    was, now = s.get(f) or [], v or []
                    bits = ["+ %s" % lane_name(w, x) for x in now if x not in was] + ["- %s" % lane_name(w, x, "old") for x in was if x not in now]
                    put("steps", "~ step %s%s %s: %s" % (xid, num(w, xid), "lands in" if f == "lands_in" else "reads from", ", ".join(bits)))
                elif f in ("writes", "reads"):
                    put("steps", "~ step %s%s %s: %s -> %s" % (xid, num(w, xid), f, touches(s.get(f)), touches(v)))
                elif f == "class":
                    put("steps", "~ step %s%s approval class: %s -> %s" % (xid, num(w, xid), ", ".join(s.get(f) or []) or "none", ", ".join(v) or "none"))
                else:
                    put("steps", "~ step %s%s %s: %s -> %s" % (xid, num(w, xid), STEP_LABEL.get(f, f), _q(s.get(f)), _q(v)))
    return out


def change_lines(ops, old, new, marks=None):
    """The fixed change list (sections BOARD, BEFORE, AFTER; rows, stages,
    steps, lines, records, layout). Returns (lines, counted changes)."""
    d = describe_ops(ops, old, new)
    lines, n = [], 0
    for sec in ("BOARD", "BEFORE", "AFTER"):
        body = []
        for cat in ("rows", "stages", "steps", "lines", "records"):
            body += d[sec][cat]
        n += len(body)
        body += ["layout only (not counted): %s" % x for x in d[sec]["layout"]]
        if body:
            lines.append(sec)
            lines += body
    return lines, n


def _op_keys(op):
    kind = op["op"]
    if kind == "set":
        return {(op["id"], op["field"])}
    if kind == "move":
        return {(op["id"], "lane"), (op["id"], "stage"), (op["id"], "slot")}
    if kind in ("remove", "unlink"):
        return {(op["id"], "*")}
    if kind in ("add-step", "add-lane", "add-stage", "add-record"):
        return {(op["id"], "*")}
    if kind == "link":
        return {(op.get("id"), "*"), (op["from"], "links"), (op["to"], "links")}
    if kind == "reorder":
        return {("%s:%s" % (op["board"], op["what"]), "order")}
    if kind == "resize":
        return {("%s:width:%s" % (op["board"], op["stage"]), "width")}
    return set()


def _clashes(op, theirs):
    for xid, f in _op_keys(op):
        for yid, g in theirs:
            if xid == yid and (f == g or "*" in (f, g)):
                return True
    return False


# ---- folder files

def _canvas_paths(folder):
    c = os.path.join(folder, ".canvas")
    return {"board": os.path.join(folder, "board.json"), "html": os.path.join(folder, "canvas.html"), "dir": c,
            "file_base": lambda rev: os.path.join(c, "base-%d.json" % rev),
            "file_issued": lambda rev: os.path.join(c, "issued-%d.json" % rev), "stale": os.path.join(c, "stale"),
            "state": os.path.join(c, "state.json"), "issued": os.path.join(c, "issued.json"),
            "base": os.path.join(c, "base.json"), "taken": os.path.join(c, "taken"), "refused": os.path.join(c, "refused")}


def _write_atomic(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = text.encode("utf-8")  # fails here, before any file is touched
    tmp = "%s.tmp-%d" % (path, os.getpid())
    try:
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _write_json(path, obj):
    _write_atomic(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_state(P):
    if os.path.isfile(P["state"]):
        return json.loads(read_text(P["state"]))
    return None


def _keep_block(P, sub, name, text):
    d = P[sub]
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    i = 2
    while os.path.exists(path):
        path = os.path.join(d, "%s-%d" % (name, i))
        i += 1
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text if text.endswith("\n") else text + "\n")
    return path


def _counts(fs):
    return tuple(sum(1 for f in fs if f["severity"] == s) for s in ("floor", "warn", "note"))


def read_data_block(html):
    m = DATA_RE.search(html)
    if not m:
        raise ValueError("the page has no studio-data block")
    body = m.group(0)
    body = body[body.index(">") + 1:body.rindex("</script>")]
    return json.loads(body)


def _page_shell(html):
    return DATA_RE.sub("", html)


def canvas_html(board, data, template=None):
    """The template, its vault-only parts cut without a vault, with the
    one data block put in before the page script."""
    html = _page_shell(read_text(template or PAGE_PATH))
    if board["meta"].get("mode") != "vault":
        html = strip_vault_only(html)
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    tag = '<script type="application/json" id="studio-data">\n%s\n</script>\n' % blob
    for mark in (PAGE_SCRIPT, "</body>"):
        if mark in html:
            i = html.index(mark)
            return html[:i] + tag + html[i:]
    return html + tag


def cmd_canvas(folder, open_it=False, template=None):
    P = _canvas_paths(folder)
    board = _load_board(P["board"])
    bad = check_board(board)
    if bad:
        print("canvas: REFUSED, board.json does not pass the data check. Nothing was written.")
        for e in bad:
            print("  " + e)
        return 1
    fs = sort_findings(lint(board, board["meta"].get("mode", "vault")))
    pr = printed(board, findings=fs)
    st = _load_state(P) or {"uid": None, "rev": None, "last_copy": 0, "applied_since": False}
    if not st.get("uid"):
        import secrets
        st["uid"] = secrets.token_hex(4)[:8]
    data = {"format": CANVAS_FORMAT, "mode": "canvas", "uid": st["uid"], "rev": board.get("rev", 0),
            "copy_base": st.get("last_copy", 0), "written": _now_iso(), "board": board, "printed": pr}
    _write_atomic(P["html"], canvas_html(board, data, template))
    _write_json(P["issued"], board)
    _write_json(P["base"], board)
    # each file keeps its own record, so a copy from an older file is compared
    # with what was last taken from that file, never with today's board
    _write_json(P["file_issued"](board.get("rev", 0)), board)
    _write_json(P["file_base"](board.get("rev", 0)), board)
    st.update({"rev": board.get("rev", 0), "applied_since": False, "written": data["written"],
               "taken_rev": board.get("rev", 0)})
    _write_json(P["state"], st)
    nb, na = len(board["boards"]["before"]["steps"]), len(board["boards"]["after"]["steps"])
    print("canvas: %s · rev %d · Before %d steps · After %d steps · %d floor findings. Reload the tab."
          % (os.path.abspath(P["html"]), data["rev"], nb, na, _counts(fs)[0]))
    size = len(json.dumps(board, ensure_ascii=True, separators=(",", ":")))
    if size > BIG_PAYLOAD:
        print("note: the board is %d KB as a Copy block; prefer reading it from the clipboard over a pasted copy." % (size // 1024))
    if open_it:
        import subprocess
        cmd = {"darwin": ["open"], "win32": ["cmd", "/c", "start", ""]}.get(sys.platform, ["xdg-open"])
        subprocess.Popen(cmd + [os.path.abspath(P["html"])])
    return 0


def cmd_new(folder, mode):
    """The first board.json of a sitting: both boards empty, in the mode the
    folder question settled. Refused when a board is already there."""
    P = _canvas_paths(folder)
    if os.path.exists(P["board"]):
        print("new: REFUSED, %s already holds a board.json. Nothing was written." % folder)
        return 1
    os.makedirs(folder, exist_ok=True)
    board = empty_board(mode)
    process = os.path.basename(os.path.normpath(os.path.abspath(folder)))
    if process.endswith("-sop-draft"):
        process = process[: -len("-sop-draft")]
    board["meta"]["process"] = process
    _write_json(P["board"], board)
    print("new: %s (%s), both boards empty. Draw the Before with `apply`, then write the page with `canvas`."
          % (os.path.abspath(P["board"]), mode))
    return 0


def cmd_lock(folder, which, value):
    """lock and unlock: one lock op through apply_ops, as the session."""
    code = cmd_apply(folder, json.dumps([{"op": "lock", "board": which, "value": value}]))
    if code == 0:
        print("the %s is %s. On the page it is %s once you run `canvas` and he reloads."
              % ("Before" if which == "before" else "After", "locked" if value else "open again",
                 "view only" if value else "editable"))
    return code


def cmd_apply(folder, ops_text, pressed=False):
    P = _canvas_paths(folder)
    board = _load_board(P["board"])
    try:
        ops = json.loads(ops_text)
    except ValueError as exc:
        print("REFUSED  the ops do not parse: %s. Nothing was written." % exc)
        return EXIT_REFUSED
    if isinstance(ops, dict):
        ops = [ops]
    try:
        new, changed = apply_ops(board, ops, "session", pressed=pressed)
    except OpRefused as exc:
        print("REFUSED  %s. Nothing was written." % refusal_words(exc))
        return EXIT_REFUSED
    if not changed:
        print("apply: nothing changed; board.json is still rev %d." % board.get("rev", 0))
        return 0
    _write_json(P["board"], new)
    st = _load_state(P)
    if st is not None:
        st["applied_since"] = True
        _write_json(P["state"], st)
    lines, n = change_lines(diff_board(board, new), board, new)
    print("apply: rev %d -> %d. changed: %s" % (board.get("rev", 0), new["rev"], ", ".join(changed)))
    for l in lines:
        print(l)
    print("findings: %d floor, %d warn, %d note. Run `canvas` to rewrite the page." % _counts(lint(new, new["meta"].get("mode", "vault"))))
    return 0


def read_clipboard():
    import subprocess
    env = dict(os.environ, LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")
    if sys.platform == "darwin":
        tries = [["pbpaste"]]
    elif sys.platform == "win32":
        tries = [["powershell", "-NoProfile", "-Command",
                  "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; Get-Clipboard -Raw"]]
    else:
        tries = [["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "--clipboard", "--output"]]
    for cmd in tries:
        try:
            r = subprocess.run(cmd, capture_output=True, env=env, timeout=10)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            return r.stdout.decode("utf-8", errors="replace")
    raise OSError("the clipboard could not be read; save the pasted block to a file and pass --file")


def cmd_canvas_in(folder, file=None):
    P = _canvas_paths(folder)
    st = _load_state(P)
    if st is None or not os.path.isfile(P["base"]):
        print("canvas-in: no canvas was written in %s yet; run `canvas` first." % folder, file=sys.stderr)
        return 2
    text = read_text(file) if file else read_clipboard()
    try:
        blk = parse_copy_block(text)
    except CopyRefused as exc:
        print("canvas-in: REFUSED, %s Nothing was written." % exc.text)
        return exc.code
    head = "canvas-in: rev %d, copy %d" % (blk["rev"], blk["copy"])
    if blk["uid"] != st["uid"]:
        print("%s: REFUSED, this block is from another SOP (its uid is %s, this folder's is %s). Nothing was written."
              % (head, blk["uid"], st["uid"]))
        return EXIT_WRONG_UID
    if blk["copy"] <= st.get("last_copy", 0):
        print("%s: REFUSED, this is an older copy than the one I already have (copy %d taken). Nothing was written."
              % (head, st.get("last_copy", 0)))
        return EXIT_OLD_COPY
    disk = _load_board(P["board"])
    base = _load_board(P["base"])
    pasted = blk["payload"]["board"]
    note = blk["payload"].get("note") or ""
    stamp = "copy-%d-rev-%d.txt" % (blk["copy"], blk["rev"])
    if os.path.isfile(P["html"]) and os.path.isfile(PAGE_PATH):
        try:
            if _page_shell(read_text(P["html"])) != _page_shell(canvas_html(disk, {}, None)):
                print("warning: canvas.html differs from the template outside its data block (written by hand?). Run `canvas` to rewrite it.")
        except (OSError, ValueError):
            pass
    bad = check_board(pasted)
    if bad:
        kept = _keep_block(P, "refused", stamp, blk["block"])
        print("%s: REFUSED, the pasted board is damaged (it fails the data check). Copy again; if it repeats, "
              "the page has a bug. Nothing was written; the block is kept at %s." % (head, kept))
        for e in bad:
            print("  " + e)
        return EXIT_DAMAGED
    stale = []
    if blk["rev"] != st.get("rev"):
        stale.append("it was copied from the file of rev %d, and the file now on disk is rev %s" % (blk["rev"], st.get("rev")))
    if st.get("applied_since") or comparable(disk) != comparable(base):
        stale.append("Claude changed the board since that file was written")
    if stale:
        kept = _keep_block(P, "stale", stamp, blk["block"])
        fb = P["file_base"](blk["rev"])
        if not os.path.isfile(fb):
            print("%s: STALE, %s. Nothing was written; the block is kept at %s." % (head, "; ".join(stale), kept))
            print("No record of the file of rev %d was kept, so its changes cannot be told apart from what changed since. "
                  "Ask the owner what he changed, or have him reload and redo it." % blk["rev"])
            return EXIT_STALE
        base = _load_board(fb)
        taken, ignored = _take_owner(pasted, base)
        try:
            ops = diff_board(base, taken)
        except (KeyError, TypeError) as exc:
            print("%s: REFUSED, the board does not read (%s). Nothing was written." % (head, exc))
            return EXIT_REFUSED
        theirs = set()
        for op in diff_board(base, disk):
            theirs |= _op_keys(op)
        clean = [op for op in ops if not _clashes(op, theirs)]
        clash = [op for op in ops if _clashes(op, theirs)]
        print("%s: STALE, %s. Nothing was written; the block is kept at %s." % (head, "; ".join(stale), kept))
        print("What this copy changes, relative to the board last taken from the file of rev %d "
              "(marked: also changed on disk since, by Claude or by a later copy):" % blk["rev"])
        lines, n = change_lines(ops, base, taken)
        mark_ids = {k[0] for op in clash for k in _op_keys(op)}
        for l in lines:
            ids = set(re.findall(r"\b[LSTKR][0-9]+\b", l))
            print(l + ("   [Claude also changed this]" if ids & mark_ids and l[:1] in "+-~" else ""))
        if note:
            print("NOTE FROM OWNER: %s" % json.dumps(note, ensure_ascii=False))
        print("Ready ops that touch nothing Claude changed (apply with `apply`):")
        print(json.dumps(clean, ensure_ascii=False))
        print("Ops that touch what Claude also changed (ask the owner first):")
        print(json.dumps(clash, ensure_ascii=False))
        return EXIT_STALE
    taken, ignored = _take_owner(pasted, disk)
    try:
        ops = diff_board(disk, taken)
    except (KeyError, TypeError) as exc:
        kept = _keep_block(P, "refused", stamp, blk["block"])
        print("%s: REFUSED, the board does not read (%s). Nothing was written; the block is kept at %s." % (head, exc, kept))
        return EXIT_REFUSED
    try:
        result, changed = apply_ops(disk, ops, "owner", pressed=True) if ops else (disk, [])
    except OpRefused as exc:
        kept = _keep_block(P, "refused", stamp, blk["block"])
        print("%s: REFUSED, one change does not pass the rules: %s. Nothing was written; the block is kept at %s."
              % (head, refusal_words(exc), kept))
        lines, _ = change_lines(ops, disk, taken)
        print("What the copy asked for:")
        for l in lines:
            print(l)
        return EXIT_REFUSED
    if comparable(result) != comparable(taken):
        kept = _keep_block(P, "refused", stamp, blk["block"])
        print("%s: REFUSED, the self-check failed: replaying the changes does not give the pasted board. "
              "Nothing was written; the block is kept at %s. Fields that differ:" % (head, kept))
        for p in _diff_paths(comparable(result), comparable(taken)):
            print("  " + p)
        return EXIT_MISMATCH
    was = sort_findings(lint(disk, disk["meta"].get("mode", "vault")))
    now = sort_findings(lint(result, result["meta"].get("mode", "vault")))
    lines, n = change_lines(ops, disk, result)
    # the whole report is made before anything is written, so a failure
    # here leaves no copy recorded and no board half taken
    report = ["%s: clean. %d change%s, 0 refused. board.json is %s rev %d." % (
        head, n, "" if n == 1 else "s", "now" if changed else "still", result.get("rev", 0))]
    if blk.get("dropped"):
        report.append("dropped %d half characters (lone surrogates, half an emoji) from the pasted text." % blk["dropped"])
    if ignored:
        report.append("ignored (Claude's to change, read from board.json): %s" % "; ".join(ignored))
    report += lines
    if note:
        report.append("NOTE FROM OWNER: %s" % json.dumps(note, ensure_ascii=False))
    key = lambda f: (f["rule"], f["board"], f["target"])
    old_keys = {key(f) for f in was}
    fresh = [f for f in now if key(f) not in old_keys]
    report.append("findings: %d floor, %d warn, %d note (was %d floor, %d warn, %d note).%s" % (
        _counts(now) + _counts(was) + ((" New: " + "; ".join("%s %s %s" % key(f) for f in fresh[:8]) + (" ..." if len(fresh) > 8 else "")) if fresh else "",)))
    report.append("canvas.html not rewritten. Run `canvas` when you have answered.")
    "\n".join(report).encode("utf-8")
    st["last_copy"] = blk["copy"]
    st["taken_rev"] = result.get("rev", 0)
    for obj in (result, st):
        json.dumps(obj, ensure_ascii=False).encode("utf-8")
    if changed:
        _write_json(P["board"], result)
    _write_json(P["base"], result)
    _write_json(P["file_base"](blk["rev"]), result)
    _keep_block(P, "taken", stamp, blk["block"])
    _write_json(P["state"], st)
    for l in report:
        print(l)
    return 0


# ---------------------------------------------------------------- command line

def _load_board(path):
    return json.loads(read_text(path))


def main(argv=None):
    # Windows pipes default to the ANSI code page; Chinese card text would crash
    # the report after the board was already written (v5.6.0 review).
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="The SOP board: lint, print the tables, rebuild a board from a note, write and read the canvas.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lint", help="the findings for one board")
    p.add_argument("board")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("tables", help="print the board's tables into a note or draft.md, in place")
    p.add_argument("board")
    p.add_argument("draft")
    p = sub.add_parser("board", help="a note (and its filed board.json) to a board")
    p.add_argument("note")
    p.add_argument("board_json", nargs="?")
    p.add_argument("-o", "--out")
    p.add_argument("--vault")
    p = sub.add_parser("platform", help="the platforms.json entries for some software")
    p.add_argument("names", nargs="+")
    p = sub.add_parser("land", help="a step that really landed: the Before reads as the After")
    p.add_argument("note")
    p.add_argument("after_step", nargs="?", type=int)
    p.add_argument("--removed", type=int, help="a Before step the After no longer has: delete it")
    p.add_argument("--vault")
    p.add_argument("--built-state", dest="built")
    p = sub.add_parser("buildpack", help="write <sop_home>/<Process-Name>/Build-Pack.md")
    p.add_argument("note")
    p.add_argument("--vault")
    p.add_argument("--built-state", dest="built")
    p = sub.add_parser("new", help="the working folder's first board.json, both boards empty")
    p.add_argument("folder")
    p.add_argument("--mode", required=True, choices=("vault", "no-vault"))
    p = sub.add_parser("canvas", help="write <folder>/canvas.html from <folder>/board.json")
    p.add_argument("folder")
    p.add_argument("--open", action="store_true", help="open it in the default browser")
    p = sub.add_parser("apply", help="the session's own changes to <folder>/board.json, as a JSON op list")
    p.add_argument("folder")
    p.add_argument("ops")
    p.add_argument("--pressed", action="store_true", help="the owner said yes to removing two or more steps")
    p = sub.add_parser("canvas-in", help="take the owner's Copy block (clipboard, or --file)")
    p.add_argument("folder")
    p.add_argument("--file")
    for verb in ("lock", "unlock"):
        p = sub.add_parser(verb, help="%s one board (the session only)" % verb)
        p.add_argument("folder")
        p.add_argument("which", choices=("before", "after"))
    args = ap.parse_args(argv)
    try:
        if args.cmd == "new":
            return cmd_new(args.folder, args.mode)
        if args.cmd in ("lock", "unlock"):
            return cmd_lock(args.folder, args.which, args.cmd == "lock")
        if args.cmd == "canvas":
            return cmd_canvas(args.folder, args.open)
        if args.cmd == "apply":
            return cmd_apply(args.folder, args.ops, args.pressed)
        if args.cmd == "canvas-in":
            return cmd_canvas_in(args.folder, args.file)
        if args.cmd == "lint":
            board = _load_board(args.board)
            bad = check_board(board)
            if bad:
                for e in bad:
                    print("FLOOR  BOARD-DATA  %s" % e)
                return 1
            fs = sort_findings(lint(board, board["meta"].get("mode", "vault")))
            if args.json:
                print(json.dumps(fs, ensure_ascii=False, indent=1))
            else:
                for f in fs:
                    print("%-5s  %-22s %-6s %-4s %s" % (f["severity"].upper(), f["rule"], f["board"], f["target"], f["en"]))
                print("findings: %d floor, %d warn, %d note" % tuple(sum(1 for f in fs if f["severity"] == s) for s in ("floor", "warn", "note")))
            return 1 if any(f["severity"] == "floor" for f in fs) else 0
        if args.cmd == "tables":
            board = _load_board(args.board)
            text = read_text(args.draft) if os.path.isfile(args.draft) else "# %s\n" % (board["meta"].get("title") or board["meta"].get("process", ""))
            new = write_tables(text, board)
            if new != text:
                with open(args.draft, "w", encoding="utf-8") as fh:
                    fh.write(new)
            print("tables printed into %s (%s)" % (args.draft, "changed" if new != text else "unchanged"))
            return 0
        if args.cmd == "board":
            bj = args.board_json or board_json_for(args.note)
            board, layout, errors = board_from_note(args.note, vault=args.vault, board_json=bj)
            if errors:
                for e in errors:
                    print("ERROR  " + e, file=sys.stderr)
                return 1
            blob = json.dumps(board, ensure_ascii=False, indent=1) + "\n"
            if args.out:
                with open(args.out, "w", encoding="utf-8") as fh:
                    fh.write(blob)
            else:
                sys.stdout.write(blob)
            for f in layout:
                print("NOTE   %s  %s" % (f["rule"], f["en"]), file=sys.stderr)
            return 0
        if args.cmd == "platform":
            sys.stdout.write(platform_text(args.names))
            return 0
        if args.cmd == "land":
            if (args.after_step is None) == (args.removed is None):
                print("name one: an After step number, or --removed <Before step number>", file=sys.stderr)
                return 1
            try:
                for line in land(args.note, args.after_step, args.removed, args.vault, args.built):
                    print(line)
            except LandRefused as exc:
                print("REFUSED  %s. Nothing was written." % exc)
                return 1
            return 0
        if args.cmd == "buildpack":
            built = _sf().BuiltState(args.built) if args.built else None
            board, _, errors = board_from_note(args.note, vault=args.vault, board_json=board_json_for(args.note))
            if errors:
                for e in errors:
                    print("ERROR  " + e)
                return 1
            stem = os.path.splitext(os.path.basename(args.note))[0]
            folder = os.path.join(os.path.dirname(os.path.abspath(args.note)), stem)
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, "Build-Pack.md")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(buildpack_text(board, stem, built))
            print("wrote %s" % path)
            return 0
    except (OSError, ValueError) as exc:
        print("cannot read: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
