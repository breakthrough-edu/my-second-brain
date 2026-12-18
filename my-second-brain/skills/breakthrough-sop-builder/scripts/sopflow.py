#!/usr/bin/env python3
"""
sopflow.py: read an SOP note's tables, check them, count what they need, and
print the filed map beside the note: the canvas page, read-only, with the board inside.

WHAT IT READS
    One SOP note (markdown). Its tables, found by their headings and headers:

    1. The Before step table (under `## When this runs`): how the work is
       done TODAY.
           | # | Step | R | A | C | I | Done looks like | Read first |
       `Read first` is optional, so an SOP written before it existed still reads.
    2. The After step table (under `## After`), same columns: the decided new
       way. Absent until the lower half of the sitting has run, and absent for
       an SOP written without a vault.
    3. `## Data flow`, one row per AFTER step that touches a record (the
       Before steps when the note has no After):
           | Step | Hand | Writes | Reads | Class |
       Without a vault the `Hand` column is left out (nothing in that half talks
       about Sessions or bots), and the script reads the table the same way.
    4. `## Records`, one row per kind of record:
           | Record | Born in | Reaches the Data Hub by |
       Without a vault the last column is left out.

    Whether a machine is BUILT is never written in the note: it comes from the
    registry, through a built-state file (see --built-state below). With no
    built-state file, the registry is "not connected" and every machine reads
    as not built.

    The difference between Before and After is the list of what is still to
    land. An After step has landed when a Before step reads the same, with the
    same R, AND its hand is `-` or its machine reads as built: the rule is
    that the day something lands (a machine is installed, or people really
    work the new way), the Before step is rewritten to read exactly as its
    After step. A step with today's words whose machine is not built yet reads
    "same words, waiting on machine N". Nobody marks it by hand.

WHAT IT DOES
    check   Validate the closed vocabularies and cross references, then print
            the checklist: knowledge pages missing, the kinds of record the
            Data Hub needs at least, and the machines (with build status).
            The rules of references/rules.json come from sopboard.lint on the
            board the tables make: floor and warn findings count as
            warnings, note findings print in their own Notes list.
    render  Same reading, then write the filed map: the canvas page
            (canvas/template.html) copied whole, its live-only parts cut out
            (and its vault-only parts too without a vault), with one
            `<script type="application/json" id="studio-data">` block holding
            the board and everything printed for it (findings, machines and
            the built count, landed marks and count, the Master Table). The
            board is rebuilt from the note's tables; the filed board.json
            beside the map gives what the tables do not carry (lane order,
            columns, slots, each hand-off's Via). A step with no place there
            is placed automatically and named in a note. The page opens by
            double click, offline, read only. A map already there without a
            studio-data block is an old map: it is left alone unless
            --convert is given (the old one is kept as flow.old.html), and
            --restamp-old stamps an old map's own data block the old way.

USAGE
    python3 sopflow.py check  <note.md> [--vault DIR] [--built-state FILE] [--json]
    python3 sopflow.py render <note.md> <flow.html> [--vault DIR] [--built-state FILE]
                              [--numbers FILE] [--convert | --restamp-old]

    render writes the canvas page in read-only mode (canvas/template.html
    with its studio-data block filled from the note plus the filed
    board.json beside the map).
    An old map (any map with no studio-data block) is left alone and exit
    4 says "old map: convert with --convert on the owner's yes"; --convert
    writes the new page and keeps the old as flow.old.html; --restamp-old
    stamps an old map's data block the old way (the roster, while old maps
    exist).

    --numbers is passed by the roster printer: the wing's machine numbers,
    so the number on a map and the `#` in the Machinery Roster are one number.

EXIT CODES
    0  read and (for render) written; warnings may still be printed
    1  the note breaks a rule (vocabulary, a reference that does not resolve),
       or (check) a `floor` finding of sopboard.lint stands
    2  the files could not be read, or the map has no data block to replace
    3  check --final: a GAP stands
    4  render: the target is an old map (see above)

Standard library only. No network.
"""

import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sopboard  # noqa: E402  the rules live there (references/rules.json); this file reads the note

GENERATOR = "sopflow 2"
BUILT_STATE_VERSION = 1

DATA_HUB = "Data Hub"
KEYS_INTO_LARK = re.compile(r"lark|data hub", re.I)


def keys_into_lark(words):
    """Do a step's words say the record is keyed into Lark (the Data Hub)?
    The one test for it: Station 6's `align_records.py born-in-data-hub`
    imports this function, so a step it accepts as the one that keys a
    record in is never warned here as by-hand only."""
    return bool(KEYS_INTO_LARK.search(words or ""))
HANDS_FIXED = ("-", "Session", "Gate bot")
WATCHER_RE = re.compile(r"^Watcher\s*@\s*(.+?)(?:\s*·\s*batch\s*:\s*(.*))?$")
# One Gate bot per purpose: a step may name which one, the way a
# Watcher names its source. Bare `Gate bot` is the one Gate bot a company has.
GATE_RE = re.compile(r"^Gate bot\s*@\s*(.+)$")
PER_RECORD = "every record"
VERBS = ("creates", "changes")
CLASSES = ("money", "outward", "approve")
ROUTES = ("-", "api", "auto-export", "manual-export", "unknown", "none")
COPY_ROUTES = ("api", "auto-export", "manual-export", "unknown")
OLD_ROUTES = {"pull": "api", "file": "auto-export", "hand": "manual-export"}  # the old route words, renamed
EMPTY = ("", "-")

KIND_FAMILY = {"Pipe": "resident worker", "Watcher": "resident worker",
               "Gate bot": "Lark bot"}
KIND_ORDER = ("Pipe", "Watcher", "Gate bot")

DATA_BLOCK_RE = re.compile(
    r'(<script type="application/json" id="sop-data">)(.*?)(</script>)', re.S)


# ---------------------------------------------------------------- reading

def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def split_frontmatter(text):
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
                if m:
                    meta[m.group(1)] = m.group(2).strip().strip('"').strip("'")
            body = text[end + 4:]
            return meta, body.lstrip("\n")
    return meta, text


def split_cells(line):
    """Split one markdown table row. A pipe inside [[...]] or escaped as \\|
    belongs to the cell, not to the table."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, depth, i = [], [], 0, 0
    while i < len(s):
        ch = s[i]
        if s.startswith("[[", i):
            depth += 1
            cur.append("[[")
            i += 2
            continue
        if s.startswith("]]", i) and depth:
            depth -= 1
            cur.append("]]")
            i += 2
            continue
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if ch == "|" and not depth:
            cells.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def is_separator(cells):
    return all(re.match(r"^:?-{1,}:?$", c.replace(" ", "")) for c in cells if c) and any(cells)


def tables_in(lines):
    """Yield (start_line_index, header, rows) for every table in lines."""
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) \
                and lines[i + 1].lstrip().startswith("|") \
                and is_separator(split_cells(lines[i + 1])):
            header = split_cells(lines[i])
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                cells = split_cells(lines[j])
                if any(c.strip() for c in cells):  # a blank template row is not a row
                    rows.append((j + 1, cells))
                j += 1
            yield i, header, rows
            i = j
        else:
            i += 1


def sections(body):
    """{heading_lower: [lines]} for every `## ` section, plus '' for the top."""
    out, name = {"": []}, ""
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m and not line.startswith("###"):
            name = m.group(1).strip().lower()
            out.setdefault(name, [])
            continue
        out.setdefault(name, []).append(line)
    return out


def lines_outside(body, skip):
    """The body's lines, minus the `## ` sections named in skip (lower case)."""
    out, cur = [], ""
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m and not line.startswith("###"):
            cur = m.group(1).strip().lower()
        if cur not in skip:
            out.append(line)
    return out


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip()).lower()


def strip_link(s):
    """[[Page|alias]] -> Page ; [[Page#h]] -> Page ; plain stays plain."""
    m = re.match(r"^\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]$", s.strip())
    return m.group(1).strip() if m else s.strip()


def links_in(cell):
    return [m.group(1).strip() for m in re.finditer(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]", cell)]


def split_list(cell):
    if cell.strip() in EMPTY:
        return []
    return [p.strip() for p in re.split(r"[,;，、]", cell) if p.strip() and p.strip() not in EMPTY]


class Note:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.errors = []
        self.warnings = []
        text = read_text(path)
        self.meta, body = split_frontmatter(text)
        m = re.search(r"^#\s+(.+?)\s*$", body, re.M)
        self.title = m.group(1).strip() if m else self.name
        self.owner = self.meta.get("owner", "").strip()
        self.owner = strip_link(self.owner) if self.owner else ""
        self.last_verified = self.meta.get("last_verified", "").strip()
        secs = sections(body)
        self.before = self._read_steps(lines_outside(body, ("after",)), "step table", required=True)
        self.gaps = self._read_gaps(lines_outside(body, ("after",)))
        self.after = None
        if "after" in secs:
            self.after = self._read_steps(secs["after"], "After step table", required=False)
            if self.after is None:
                self.errors.append("`## After` has no step table (a table whose header starts `| # | Step |`)")
                self.after = []
        # the steps the Data flow and Records belong to: the After when there is one
        self.flow_on = "after" if self.after is not None else "before"
        self.steps = self.after if self.after is not None else self.before
        self.has_flow = "data flow" in secs or "records" in secs
        self.records = self._read_records(secs.get("records", []))
        self.flow = self._read_flow(secs.get("data flow", []))

    # step tables
    def _read_steps(self, lines, label, required):
        for _, header, rows in tables_in(lines):
            h = [norm(c) for c in header]
            if len(h) >= 2 and h[0] == "#" and h[1] == "step":
                col = {name: i for i, name in enumerate(h)}
                if "r" not in col:
                    self.errors.append("%s: no `R` column" % label)
                for need in ("a", "done looks like"):
                    if need not in col:
                        # a draft carries only # · Step · R; the finished note has all of them
                        self.warnings.append("%s: no `%s` column (fine in a draft, not in a finished SOP)" % (label, need))
                steps = []
                for lineno, cells in rows:
                    def get(key):
                        i = col.get(key)
                        return cells[i].strip() if i is not None and i < len(cells) else ""
                    n = get("#")
                    if not re.match(r"^\d+$", n):
                        self.errors.append("%s line %d: `#` is %r, not a number" % (label, lineno, n))
                        continue
                    a = get("a")
                    steps.append({
                        "n": int(n), "text": get("step"), "r": get("r"),
                        "a": a, "c": get("c"), "i": get("i"),
                        "done": get("done looks like"),
                        "read_first": get("read first"),
                    })
                nums = [s["n"] for s in steps]
                if len(set(nums)) != len(nums):
                    self.errors.append("%s: a step number appears twice" % label)
                return steps
        if required:
            self.errors.append("no step table (a table whose header starts `| # | Step |`)")
            return []
        return None

    # checks nobody does today: `| Gap today | Noticed only when |`
    def _read_gaps(self, lines):
        for _, header, rows in tables_in(lines):
            h = [norm(c) for c in header]
            if not h or h[0] != "gap today":
                continue
            if len(h) < 2 or h[1] != "noticed only when":
                self.errors.append("Gaps today: the header is `| Gap today | Noticed only when |`")
                return []
            out = []
            for lineno, cells in rows:
                gap = cells[0].strip() if cells else ""
                how = cells[1].strip() if len(cells) > 1 else ""
                if not gap:
                    continue
                if how in EMPTY:
                    self.errors.append("Gaps today line %d: say how it is noticed today, in their words (\"nobody notices\" is an answer)" % lineno)
                out.append({"gap": gap, "noticed": how})
            return out
        return []

    # records
    def _read_records(self, lines):
        out = []
        found = False
        for _, header, rows in tables_in(lines):
            h = [norm(c) for c in header]
            if not h or h[0] != "record":
                continue
            found = True
            col = {name: i for i, name in enumerate(h)}
            if "born in" not in col:
                self.errors.append("Records: no `Born in` column")
            route_col = None
            for k in col:
                if k.startswith("reaches the data hub"):
                    route_col = col[k]
            self.records_have_route = route_col is not None
            seen = set()
            for lineno, cells in rows:
                name = cells[0].strip() if cells else ""
                if name in EMPTY:
                    continue
                born_raw = cells[col["born in"]].strip() if "born in" in col and col["born in"] < len(cells) else ""
                route = cells[route_col].strip() if route_col is not None and route_col < len(cells) else None
                key = norm(name)
                if key in seen:
                    self.errors.append("Records line %d: `%s` has two rows; one kind of record, one row, one home" % (lineno, name))
                    continue
                seen.add(key)
                # a record whose software is not checked yet: `<Born in> · unverified`
                unv = re.search(r"\s*·\s*unverified\s*$", born_raw)
                if unv:
                    born_raw = born_raw[:unv.start()].rstrip()
                born = strip_link(born_raw)
                if born in EMPTY:
                    self.errors.append("Records line %d: `%s` has no `Born in`" % (lineno, name))
                if route is not None:
                    if route in OLD_ROUTES:
                        self.errors.append("Records line %d: route `%s` was renamed `%s`; the words are %s" % (lineno, route, OLD_ROUTES[route], " · ".join("`%s`" % r for r in ROUTES)))
                    elif route not in ROUTES:
                        self.errors.append("Records line %d: route %r is not one of %s" % (lineno, route, " · ".join("`%s`" % r for r in ROUTES)))
                    # a route that disagrees with Born in: ROUTE-HOME-MISMATCH in sopboard.lint
                out.append({"name": name, "key": key, "born_in": born, "born_raw": born_raw,
                            "route": route, "line": lineno, "unverified": bool(unv)})
            break
        if not found:
            self.records_have_route = False
            if self.has_flow:
                self.errors.append("`## Records` has no table whose header starts `| Record |`")
        return out

    # data flow
    def _read_flow(self, lines):
        self.flow_has_hand = False
        out = []
        for _, header, rows in tables_in(lines):
            h = [norm(c) for c in header]
            if not h or h[0] != "step":
                continue
            col = {name: i for i, name in enumerate(h)}
            for need in ("writes", "reads"):
                if need not in col:
                    self.errors.append("Data flow: no `%s` column" % need.capitalize())
            self.flow_has_hand = "hand" in col
            seen = set()
            for lineno, cells in rows:
                def get(key):
                    i = col.get(key)
                    return cells[i].strip() if i is not None and i < len(cells) else ""
                n = get("step")
                if not re.match(r"^\d+$", n):
                    self.errors.append("Data flow line %d: `Step` is %r, not a step number" % (lineno, n))
                    continue
                n = int(n)
                if n in seen:
                    self.errors.append("Data flow line %d: step %d has two rows; one step, one row" % (lineno, n))
                    continue
                seen.add(n)
                row = {"n": n, "line": lineno, "hand": None, "hand_kind": None,
                       "source": None, "batch": None, "writes": [], "reads": [], "classes": []}
                if self.flow_has_hand:
                    hand = get("hand") or "-"
                    m = WATCHER_RE.match(hand)
                    gm = GATE_RE.match(hand)
                    if hand in HANDS_FIXED:
                        row["hand"], row["hand_kind"] = hand, hand
                    elif gm:
                        row["hand_kind"], row["gate_name"] = "Gate bot", gm.group(1).strip()
                        row["hand"] = "Gate bot @ %s" % row["gate_name"]
                    elif m:
                        row["hand_kind"], row["source"] = "Watcher", m.group(1).strip()
                        row["hand"] = "Watcher @ %s" % row["source"]
                        row["batch"] = (m.group(2) or "").strip() or None
                    elif hand.startswith("Watcher"):
                        self.errors.append("Data flow line %d: a Watcher names what it listens to: `Watcher @ <source>`" % lineno)
                    else:
                        self.errors.append("Data flow line %d: hand %r is not one of `-` · `Session` · `Gate bot` (or `Gate bot @ <its name>`) · `Watcher @ <source>`" % (lineno, hand))
                for item in split_list(get("writes")):
                    w = parse_write(item, {r["key"] for r in self.records})
                    if not w:
                        self.errors.append("Data flow line %d: write %r is not `creates <Record>` or `changes <Record>`" % (lineno, item))
                        continue
                    row["writes"].append(w)
                row["reads"], row["views"] = [], []
                for item in split_list(get("reads")):
                    rec, view = split_view(item)
                    row["reads"].append(rec)
                    if view:
                        row["views"].append({"record": rec, "view": view})
                # the owner's own condition rides on approve: `approve (<his words>)`
                cls = get("class")
                am = re.search(r"\bapprove\s*\(((?:[^()]|\([^()]*\))*)\)", cls)
                if am:
                    row["approve_rule"] = am.group(1).strip()
                    cls = cls[:am.start()] + "approve" + cls[am.end():]
                for word in re.split(r"[+,·/\s]+", cls):
                    if not word or word in EMPTY:
                        continue
                    if word not in CLASSES:
                        self.errors.append("Data flow line %d: class %r is not one of `money` · `outward` · `approve` (`external` is worked out, never written)" % (lineno, word))
                    elif word not in row["classes"]:
                        row["classes"].append(word)
                out.append(row)
            break
        else:
            if any(l.strip() for l in lines):
                self.errors.append("`## Data flow` has no table whose header starts `| Step |`")
        return out


VERB_RE = re.compile(r"^(creates|changes)\s+(.+)$")

def split_paren(s):
    """`Name (field)` -> ("Name", "field"), (s, None) when s does not end in a
    bracket group. Balanced, so a Lark column that holds its own brackets reads
    whole: `Rate Card Table (便宜档 (RM))` -> ("Rate Card Table", "便宜档 (RM)")."""
    s = s.strip()
    if not s.endswith(")"):
        return s, None
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        if s[i] == ")":
            depth += 1
        elif s[i] == "(":
            depth -= 1
            if depth == 0:
                head = s[:i].rstrip()
                return (head, s[i + 1:-1].strip()) if head else (s, None)
    return s, None


def match_write(item):
    """(verb, record, field or None) for `creates <R>` / `changes <R> (<field>)`, else None."""
    m = VERB_RE.match(item.strip())
    if not m:
        return None
    record, field = split_paren(m.group(2))
    return m.group(1), record, field or None
IN_RE = re.compile(r"\s+in\s+")
VIEW_RE = re.compile(r"^(.*[^\[\s])\s*\[([^\[\]]+)\]$")


def parse_write(item, known):
    """`creates <Record>`, `changes <Record> (<field>)`, either one ending
    `in <place>` when the person makes that write in the software the record
    is born in (Station 6 alignment): `changes Invoice Table
    (paid) in [[SQL-Account]]`. `in` is split off only where the words before
    it name a record, so a record called `Check in log` still reads whole.
    None when the item is not a write."""
    m = match_write(item)
    if m and norm(m[1]) in known:
        return {"verb": m[0], "record": m[1], "field": m[2]}
    for cut in reversed(list(IN_RE.finditer(item))):
        left, place = item[:cut.start()], item[cut.end():].strip()
        lm = match_write(left)
        if lm and place and norm(lm[1]) in known:
            return {"verb": lm[0], "record": lm[1], "field": lm[2], "in": place}
    if not m:
        return None
    return {"verb": m[0], "record": m[1], "field": m[2]}


def split_view(item):
    """A read may name a view of a table: `Invoice Table [Late]` reads the
    Late view of Invoice Table (Station 6 alignment). Returns
    (record, view or None). A wiki link `[[X]]` is never a view."""
    if item.endswith("]]"):
        return item, None
    m = VIEW_RE.match(item)
    return (m.group(1).strip(), m.group(2).strip()) if m else (item, None)


# ---------------------------------------------------------------- deriving

def landing(note):
    """Before against After, by words and R only (the landing rule rewrites the
    Before step to match the day it lands). settle_landing then holds back the
    steps whose machine is not built. None when the note has no After."""
    if note.after is None:
        return None

    def key(s):
        return (norm(s["text"]), norm(strip_link(s["r"])))
    free = {}
    for s in note.before:
        free.setdefault(key(s), []).append(s["n"])
    same_after, same_before = {}, {}
    for s in note.after:
        hits = free.get(key(s), [])
        if hits:
            b = hits.pop(0)
            same_after[s["n"]] = b
            same_before[b] = s["n"]
    return finish_landing(note, same_after, same_before, {})


def finish_landing(note, same_after, same_before, waiting):
    pending = [s["n"] for s in note.after if s["n"] not in same_after]
    changing = [s["n"] for s in note.before if s["n"] not in same_before]
    return {"landed": len(same_after), "total": len(note.after), "pending": pending,
            "changing": changing, "done": not pending and not changing,
            "same_after": same_after, "same_before": same_before, "waiting": waiting}


def settle_landing(note, land, by_key):
    """Same words and R are not enough when the hand moved to a machine:
    an After step has landed only when its hand is `-` (or it
    touches no record) or its machine reads as built. The rest read the same
    as today but wait on the machine. A Session is no registry entry, so a
    Session step lands by its words: once they name the Session and the
    Before is rewritten to match. A Session step whose words never name it
    waits, and the checker says to write what the Session does."""
    if not land:
        return land
    rows = {r["n"]: r for r in note.flow}
    steps = {s["n"]: s for s in note.after}
    same_after, same_before, waiting = dict(land["same_after"]), dict(land["same_before"]), {}
    for n, b in sorted(land["same_after"].items()):
        row = rows.get(n)
        kind = row["hand_kind"] if row else None
        if kind in (None, "-"):
            continue
        if kind in ("Watcher", "Gate bot"):
            if row.get("hand_built"):
                continue
            label = "same words, waiting on machine %s" % row.get("hand_machine")
        else:
            # a Session is no registry entry: its landing signal is the words
            # themselves, once the Before step says the person uses the Session
            if re.search(r"\bsession\b", steps.get(n, {}).get("text", ""), re.I):
                continue
            who = strip_link(steps.get(n, {}).get("r", "")) or "the person"
            label = "same words, waiting on %s's Session" % who
            note.warnings.append("After step %d reads the same as today but its hand is Session. No registry reads a Session, so it can never show as landed: write in the After step what the Session does, and the Before is rewritten to match the day it lands" % n)
        del same_after[n]
        del same_before[b]
        waiting[n] = {"before": b, "label": label}
    return finish_landing(note, same_after, same_before, waiting)


def record_index(note):
    return {r["key"]: r for r in note.records}


def is_hub(rec):
    return norm(rec["born_in"]) == norm(DATA_HUB)


def cross_check(note):
    """References between the three tables, and the warnings that need all three."""
    steps = {s["n"]: s for s in note.steps}
    recs = record_index(note)
    touched = set()
    table = "After step table" if note.flow_on == "after" else "step table"
    for row in note.flow:
        if row["n"] not in steps:
            note.errors.append("Data flow line %d: step %d is not in the %s" % (row["line"], row["n"], table))
        for w in row["writes"]:
            if norm(w["record"]) not in recs:
                note.errors.append("Data flow line %d: `%s` is not in Records" % (row["line"], w["record"]))
            # where a write is made (REC-MIRROR-WRITTEN) is sopboard.lint's
            touched.add(norm(w["record"]))
        for r in row["reads"]:
            if norm(r) not in recs:
                note.errors.append("Data flow line %d: `%s` is not in Records" % (row["line"], r))
            touched.add(norm(r))
    for rec in note.records:
        if rec["key"] not in touched:
            note.warnings.append("record `%s` is in Records but no step reads or writes it" % rec["name"])
        if not any(w for row in note.flow for w in row["writes"] if norm(w["record"]) == rec["key"]):
            if is_hub(rec):
                note.warnings.append("record `%s` is born in the Data Hub but no step creates it" % rec["name"])
    for row in note.flow:
        ai = row["hand_kind"] not in (None, "-")
        for r in row["reads"]:
            rec = recs.get(norm(r))
            if rec and ai and rec["route"] == "none":
                note.warnings.append("step %d: %s reads `%s`, which stays in %s and is never copied into the Data Hub, so the AI cannot read it" % (row["n"], row["hand"], rec["name"], rec["born_in"]))
        for w in row["writes"]:
            rec = recs.get(norm(w["record"]))
            # a Gate bot writing outside software: GATE-EXT-NO-APPROVER and
            # GATE-EXT-NOT-ON-MENU in sopboard.lint
            # a Watcher creating a record born outside the Data Hub:
            # WATCHER-CREATES-OUTSIDE in sopboard.lint
            # a Watcher that changes a row: HAND-WATCHER-CHANGES in sopboard.lint
    if note.flow and not note.records:
        note.errors.append("Data flow has rows but Records is empty")
    if note.flow_has_hand:
        # A Watcher sends one card per batch; how often is the owner's call at stage 6
        clocks = {}
        for row in sorted(note.flow, key=lambda r: r["n"]):
            if row["hand_kind"] != "Watcher":
                continue
            if not row["batch"]:
                note.warnings.append("GAP step %d: `Watcher @ %s` has no batch interval yet. Ask the owner how often it sends its batch of drafts (stage 6) and write it after the source, `Watcher @ %s · batch: <how often>`; a step that cannot wait is `· batch: %s`, one card per record. Not filed without it" % (row["n"], row["source"], row["source"], PER_RECORD))
                continue
            k = norm(row["source"])
            if k in clocks and norm(clocks[k][1]) != norm(row["batch"]):
                note.errors.append("Data flow line %d: steps %d and %d name one Watcher (`%s`) with two batch intervals (%s · %s); one Watcher sends its batch on one clock" % (row["line"], clocks[k][0], row["n"], row["source"], clocks[k][1], row["batch"]))
            clocks.setdefault(k, (row["n"], row["batch"]))
        # A Data Hub record nobody's hand puts there
        for rec in note.records:
            if not is_hub(rec):
                continue
            writers = [row for row in note.flow for w in row["writes"] if norm(w["record"]) == rec["key"]]
            creators = [row for row in note.flow for w in row["writes"]
                        if norm(w["record"]) == rec["key"] and w["verb"] == "creates"]
            said = any(keys_into_lark(steps[row["n"]].get("text")) for row in creators if row["n"] in steps)
            if writers and all(row["hand_kind"] in (None, "-") for row in writers) and not said:
                note.warnings.append("record `%s` is born in the Data Hub but only by-hand (`-`) steps write it. If a person really types it into the Data Hub, say so in the step's words; if it stays where it lives today, write that place in `Born in` with route `none`. Never drop it from Records" % rec["name"])
        # A step that RECEIVES a reminder
        # or alert needs something before it that produces one. Producers: an
        # earlier step whose R does the check and sends the reminder to this
        # step's R (it names them), a Gate bot or Session (both talk to the
        # person in Lark), or the step naming the Support bot or Lark. A step
        # that sends or checks itself is never warned. Not a Pipe (it only
        # copies) and not a Watcher (its only output is its card)
        hands = {row["n"]: row["hand_kind"] for row in note.flow}
        seen = False
        senders = []
        for s in sorted(note.steps, key=lambda x: x["n"]):
            if hands.get(s["n"]) in ("Gate bot", "Session"):
                seen = True
            if RECEIVE_RE.search(s["text"]):
                me = strip_link(s.get("r", "")).strip()
                told = me and any(me in t for t in senders)
                if not seen and not told and not LARK_SOURCE_RE.search(s["text"]):
                    note.warnings.append("step %d gets a reminder or alert, but nothing on it or before it produces one. A Pipe only copies, and a Watcher only sends its Confirmation Card; no machine posts into WhatsApp or any chat app. Name what produces it: the person's own check written as an earlier step, or something in Lark (the Support bot's alert, or a Lark view of confirmed records the person opens)" % s["n"])
            elif ALERT_RE.search(s["text"]):
                senders.append(s["text"])  # this step sends a reminder, or is the person's own check


ALERT_RE = re.compile(r"remind|alert|notif|提醒|通知|警报|预警", re.I)
# receiving words only: gets / receives / sees a reminder, 收到 / 接到 / 看到 ... 提醒
RECEIVE_RE = re.compile(r"\b(?:gets?|got|receives?|received|sees?|saw)\b[^.;,]{0,30}?(?:remind|alert|notif)"
                        r"|(?:收到|接到|看到)[^，。,;；]{0,12}?(?:提醒|通知|警报|预警)", re.I)
LARK_SOURCE_RE = re.compile(r"support bot|lark|飞书", re.I)
CHAT_APPS = ("WhatsApp", "Telegram", "WeChat", "微信", "LINE", "Messenger", "Signal", "Viber", "iMessage", "SMS", "短信")


# The Gate bot on the owner's step (HAND-GATE-OWNER) and the Gate bot on a
# step whose words keep someone on a chat app (HAND-GATE-CHAT) are
# sopboard.lint's, with their words unchanged.


def approver(note, step):
    a = strip_link(step.get("a", "")) if step else ""
    return a if a not in EMPTY else (note.owner or "the owner")


def classify(note):
    """Attach to every flow row: external (worked out), and the gate tag."""
    steps = {s["n"]: s for s in note.steps}
    recs = record_index(note)
    for row in note.flow:
        step = steps.get(row["n"], {})
        ai = row["hand_kind"] not in (None, "-")
        external = False
        if ai:
            for w in row["writes"]:
                rec = recs.get(norm(w["record"]))
                if rec and not is_hub(rec):
                    external = True
        row["external"] = external
        classes = [c for c in row["classes"] if c != "approve"] + (["external"] if external else [])
        wants_yes = "approve" in row["classes"]
        who_a = approver(note, step)
        who_r = strip_link(step.get("r", "")) or "the person"
        gate = None
        if ai and row["writes"]:
            if row["hand_kind"] == "Session":
                if classes:
                    gate = {"kind": "yes_first", "label": "%s · %s says yes first" % (" · ".join(classes), who_r), "who": who_r}
                if wants_yes or (classes and norm(who_a) != norm(who_r)):
                    g2 = {"kind": "approval", "label": "approval · %s" % who_a, "who": who_a}
                    gate = g2 if gate is None else {"kind": "approval", "label": gate["label"] + " · approval · " + who_a, "who": who_a}
            else:
                if classes or wants_yes:
                    lead = (" · ".join(classes) + " · ") if classes else ""
                    gate = {"kind": "approval", "label": "%sapproval · %s" % (lead, who_a), "who": who_a}
        else:
            if wants_yes:
                lead = (" · ".join(classes) + " · ") if classes else ""
                gate = {"kind": "approval", "label": "%sapproval · %s" % (lead, who_a), "who": who_a}
            elif classes:
                gate = {"kind": "by_hand", "label": "%s · by hand" % " · ".join(classes), "who": None}
        row["gate"] = gate
        row["all_classes"] = row["classes"] + (["external"] if external else [])


def machine_keys(note):
    """The machines one note needs, as (key, data) in first-use order.

    Naming follows the rule, never a person: `<software> pipe` (one per
    software and route; the route is added to the name only when one software
    has two), `<source> watcher`, `Staff gate` for the Gate bot until the
    Machine Registry names it."""
    if not note.flow_has_hand:
        return []
    recs = record_index(note)
    found = {}
    order = []

    def add(key, data):
        if key not in found:
            found[key] = data
            order.append(key)
        return found[key]

    routes_by_soft = {}
    for rec in note.records:
        if rec["route"] in COPY_ROUTES:
            routes_by_soft.setdefault(norm(rec["born_in"]), set()).add(rec["route"])

    def pipe_for(rec):
        soft = rec["born_in"]
        name = "%s pipe" % soft
        if len(routes_by_soft.get(norm(soft), ())) > 1:
            name += " · %s" % rec["route"]
        key = ("Pipe", norm(soft), rec["route"])
        return key, {"kind": "Pipe", "name": name, "source": soft, "route": rec["route"],
                     "records": [], "steps": [], "people": []}

    for row in sorted(note.flow, key=lambda r: r["n"]):
        if row["hand_kind"] == "Watcher":
            key = ("Watcher", norm(row["source"]))
            m = add(key, {"kind": "Watcher", "name": "%s watcher" % row["source"], "source": row["source"],
                          "records": [], "steps": [], "people": []})
            m["steps"].append(row["n"])
            row.setdefault("machines", []).append(key)
            for w in row["writes"]:
                if w["record"] not in m["records"]:
                    m["records"].append(w["record"])
        elif row["hand_kind"] == "Gate bot":
            gname = row.get("gate_name")
            key = ("Gate bot", norm(gname) if gname else "staff gate")
            m = add(key, {"kind": "Gate bot", "name": gname or "Staff gate", "source": None,
                          "named": bool(gname), "records": [], "steps": [], "people": []})
            m["steps"].append(row["n"])
            row.setdefault("machines", []).append(key)
            for w in row["writes"]:
                if w["record"] not in m["records"]:
                    m["records"].append(w["record"])
            for r in row["reads"]:
                if r not in m["records"]:
                    m["records"].append(r)
        # a pipe is used by the AI steps that read its copy; writing the
        # original in the source software is not the pipe's work, and a person
        # reading by hand looks in the software itself
        for name in (row["reads"] if row["hand_kind"] not in (None, "-") else []):
            rec = recs.get(norm(name))
            if rec and rec["route"] in COPY_ROUTES:
                key, data = pipe_for(rec)
                m = add(key, data)
                if rec["name"] not in m["records"]:
                    m["records"].append(rec["name"])
                if row["n"] not in m["steps"]:
                    m["steps"].append(row["n"])
                if key not in row.setdefault("machines", []):
                    row["machines"].append(key)
    # a mirror nobody in this flow reads still needs its pipe
    for rec in note.records:
        if rec["route"] in COPY_ROUTES:
            key, data = pipe_for(rec)
            m = add(key, data)
            if rec["name"] not in m["records"]:
                m["records"].append(rec["name"])
    return [(k, found[k]) for k in order]


# ---------------------------------------------------------------- built state

class BuiltState:
    """What the registry says is built. The registry itself belongs to the
    registry script (payload `scripts/registry/`); this side only reads a
    built-state file that script writes. Its shape is in
    references/built-state.md. No file means not connected: every machine
    reads as not built."""

    def __init__(self, path=None):
        self.connected = False
        self.read_at = None
        self.source = None
        self.machines = []
        self.tables = []
        self.problem = None
        self.staff = []
        if not path:
            return
        try:
            data = json.loads(read_text(path))
        except (OSError, ValueError) as exc:
            self.problem = "built-state file unreadable (%s); treated as not connected" % exc
            return
        if data.get("built_state_version") != BUILT_STATE_VERSION:
            self.problem = ("built-state file is version %r, this script reads version %d; "
                            "treated as not connected (update whichever side is older)"
                            % (data.get("built_state_version"), BUILT_STATE_VERSION))
            return
        self.connected = True
        self.read_at = data.get("read_at")
        self.source = data.get("registry_schema")
        self.machines = data.get("machines", []) or []
        self.tables = data.get("tables", []) or []
        self.staff = data.get("staff", []) or []

    def gate_rows(self):
        return [r for r in self.machines if r.get("kind") == "Gate bot"]

    def find(self, machine):
        if machine["kind"] == "Gate bot":
            # One Gate bot per purpose: a step that names its Gate bot
            # (`Gate bot @ <name>`) matches that registry row by name; a bare
            # `Gate bot` matches only when the registry holds exactly one, and
            # with several it is not matched (the owner names it in the SOP).
            gates = self.gate_rows()
            if machine.get("named"):
                for row in gates:
                    if norm(row.get("name")) == norm(machine["name"]):
                        return row
                return None
            return gates[0] if len(gates) == 1 else None
        for row in self.machines:
            if row.get("kind") != machine["kind"]:
                continue
            if norm(row.get("source")) == norm(machine.get("source")):
                if machine["kind"] == "Pipe" and row.get("route") and row.get("route") != machine.get("route"):
                    continue
                return row
        return None

    def table(self, name):
        for t in self.tables:
            if norm(t.get("name")) == norm(name):
                return t
        return None

    def error_lines(self, tables=None, machines=None):
        """The registry lines that did not read, said for the owner. With
        tables and machines given (registry rows), only theirs; else all.
        A table whose Approval did not read was written as needing approval
        for every write (fail closed); an Actions line that did not read
        grants nothing; a table with Approval set and an approver missing
        opens no approval at all."""
        out = []
        for t in (self.tables if tables is None else tables):
            # each entry is "<line>: <reason>", printed as the registry wrote it
            for line in t.get("approval_errors", []) or []:
                out.append("⚠️ Table Registry `%s`: the Approval line does not read (%s), so until it is fixed in the registry every write to %s needs approval." % (
                    t.get("name"), line, t.get("name")))
            missing = t.get("approvers_missing", []) or []
            if missing:
                out.append("⚠️ Table Registry `%s`: Approval is set but %s %s empty, so no approval on %s can open until %s filled in the registry." % (
                    t.get("name"), " and ".join(missing), "is" if len(missing) == 1 else "are",
                    t.get("name"), "it is" if len(missing) == 1 else "both are"))
        for m in (self.machines if machines is None else machines):
            for line in m.get("action_errors", []) or []:
                out.append("⚠️ Machine Registry `%s`: the Actions line does not read (%s), so it grants nothing until it is fixed in the registry." % (
                    m.get("name"), line))
        return out


GATE_AMBIGUOUS = ("step %s: the hand is `Gate bot`, but the Machine Registry holds %d Gate bots (%s), one per purpose, "
                  "so it reads as not built until the SOP says which: write the hand as `Gate bot @ <its name>`")


def machine_needs(machine, note_rows_by_step):
    """(table, action, field) a machine needs, for the grants comparison.
    field None means any field: `changes Order` with no brackets may change
    any field; `creates` and `reads` never carry a field."""
    needs = set()
    for n in machine["steps"]:
        row = note_rows_by_step.get(n)
        if not row:
            continue
        if machine["kind"] == "Pipe":
            continue
        for w in row["writes"]:
            field = norm(w["field"]) if w["verb"] == "changes" and w["field"] else None
            needs.add((norm(w["record"]), w["verb"], field))
        for r in row["reads"]:
            needs.add((norm(r), "reads", None))
    if machine["kind"] == "Pipe":
        for r in machine["records"]:
            needs.add((norm(r), "creates", None))
            needs.add((norm(r), "changes", None))
    return needs


def grant_covered(grant, needs):
    """A grant is covered when some need asks for at least that much. A grant
    of any field (no field) is covered only by a need of any field; a grant of
    one field is covered by that field or by any field."""
    table, action, field = grant
    if (table, action, None) in needs:
        return True
    return field is not None and (table, action, field) in needs


def status_of(machine, built, needs):
    if not built.connected:
        return "not built", None
    row = built.find(machine)
    if row is None:
        return "not built", None
    extra = []
    for g in row.get("grants", []) or []:
        action = g.get("action")
        field = norm(g.get("field")) if action == "changes" and g.get("field") else None
        grant = (norm(g.get("table")), action, field)
        if not grant_covered(grant, needs):
            extra.append(grant)
    if extra:
        return "built, grants more than the processes need", row
    return "built", row


# ---------------------------------------------------------------- vault

def build_page_index(vault):
    index = {}
    for dirpath, dirnames, filenames in os.walk(vault):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for f in filenames:
            if f.endswith(".md"):
                index.setdefault(f[:-3].lower(), []).append(
                    os.path.relpath(os.path.join(dirpath, f), vault).replace(os.sep, "/"))
    return index


def wiki_roots(vault):
    """The publishable roots, read from wiki-sync's own manifest, the only
    machine-readable copy of the publishable layers. None when the wiki is not
    connected: the check is then skipped and says so, rather than carrying a
    second copy of the law's folder list here."""
    path = os.path.join(vault, "99_Meta", "wiki-sync.md")
    if not os.path.isfile(path):
        return None
    meta, _ = split_frontmatter(read_text(path))
    raw = meta.get("roots", "").strip()
    raw = raw.strip("[]")
    return [r.strip().strip("/") for r in raw.split(",") if r.strip()]


def pages_check(note, vault):
    out = {"cited": [], "missing": [], "unpublishable": [], "publish_check": None}
    for s in note.before + (note.after or []):
        for p in links_in(s["read_first"]):
            if p not in out["cited"]:
                out["cited"].append(p)
    if not vault:
        out["publish_check"] = "no vault: page existence not checked"
        return out
    index = build_page_index(vault)
    found = {}
    for p in out["cited"]:
        hits = index.get(p.lower())
        if not hits:
            out["missing"].append(p)
        else:
            found[p] = hits[0]
    roots = wiki_roots(vault)
    if roots is None:
        out["publish_check"] = "skipped: the wiki is not connected, so the publishable roots are not known yet"
        return out
    note_rel = os.path.relpath(note.path, vault).replace(os.sep, "/")
    published = any(note_rel.startswith(r + "/") for r in roots)
    if not published:
        out["publish_check"] = "this SOP is outside the publishable roots, so it may cite anything"
        return out
    for p, rel in found.items():
        if not any(rel.startswith(r + "/") for r in roots):
            out["unpublishable"].append(p)
    out["publish_check"] = "checked against wiki-sync roots: %s" % ", ".join(roots)
    return out


# ---------------------------------------------------------------- assembling

def analyse(note_path, vault=None, built_path=None, numbers=None):
    note = Note(note_path)
    built = BuiltState(built_path)
    if built.problem:
        note.warnings.append(built.problem)
    cross_check(note)
    classify(note)
    mk = machine_keys(note)
    rows_by_step = {r["n"]: r for r in note.flow}
    machines = []
    for i, (key, m) in enumerate(mk, 1):
        num = (numbers or {}).get("|".join(key), i)
        needs = machine_needs(m, rows_by_step)
        status, reg = status_of(m, built, needs)
        m = dict(m)
        m["key"] = "|".join(key)
        m["n"] = num
        m["family"] = KIND_FAMILY[m["kind"]]
        m["status"] = status
        m["needs"] = sorted(needs, key=lambda p: (p[0], p[1], p[2] or ""))
        if m["kind"] == "Gate bot" and not m.get("named") and len(built.gate_rows()) > 1:
            note.warnings.append(GATE_AMBIGUOUS % (", ".join(str(n) for n in m["steps"]), len(built.gate_rows()),
                                                   ", ".join("`%s`" % r.get("name") for r in built.gate_rows())))
        if reg:
            if m["kind"] == "Gate bot" and reg.get("name"):
                m["name"] = reg["name"]
            m["installed"] = reg.get("installed")
        machines.append(m)
    by_key = {m["key"]: m for m in machines}
    for row in note.flow:
        row["machine_nums"] = [by_key["|".join(k)]["n"] for k in row.get("machines", [])]
        hand_key = None
        if row["hand_kind"] == "Watcher":
            hand_key = "Watcher|%s" % norm(row["source"])
        elif row["hand_kind"] == "Gate bot":
            hand_key = "Gate bot|%s" % (norm(row["gate_name"]) if row.get("gate_name") else "staff gate")
        row["hand_machine"] = by_key[hand_key]["n"] if hand_key in by_key else None
        row["hand_built"] = (by_key[hand_key]["status"].startswith("built")) if hand_key in by_key else None
    note.landing = settle_landing(note, landing(note), by_key)
    # A machine installed after the SOP was last walked
    if note.last_verified:
        for m in machines:
            if m.get("installed") and str(m["installed"]) > note.last_verified:
                note.warnings.append("this process has not been walked again since %s was installed on %s (last_verified %s)" % (m["name"], m["installed"], note.last_verified))
    # An SOP step may be stricter than the Table Registry's baseline, never looser
    baseline_checked = False
    if built.connected:
        baseline_checked = True
        recs = record_index(note)
        for row in note.flow:
            for w in row["writes"]:
                rec = recs.get(norm(w["record"]))
                if not rec or not is_hub(rec):
                    continue
                t = built.table(rec["name"])
                if not t:
                    continue
                # a step looser than the registry: FLOOR-LOOSER in sopboard.lint
                # A condition must be a formula checkbox of that table; read
                # again here, so a built-state written by hand or by an older
                # registry script cannot pass one that gates nothing
                ok = t.get("formula_checkboxes")
                for ap in t.get("approvals", []) or []:
                    c = ap.get("when")
                    if c and (ok is None or norm(c) not in {norm(x) for x in ok}):
                        line = "⚠️ Table Registry `%s`: the Approval line `%s%s when %s` is written wrong: %s, so until it is fixed in the registry every write to %s needs approval." % (
                            t.get("name"), ap.get("action"), " " + ap["field"] if ap.get("field") else "", c,
                            "built-state does not say which columns are formula checkboxes (write it again with `registry.py built-state`)" if ok is None
                            else "`%s` is not a formula checkbox of %s (one that reads true or false; never one a person ticks, and never a formula that only wraps one)" % (c, t.get("name")),
                            t.get("name"))
                        if line not in note.warnings:
                            note.warnings.append(line)
    # registry lines that did not read, for the tables and machines this note touches
    if built.connected:
        recs = record_index(note)
        tabs = [t for t in (built.table(r["name"]) for r in note.records if is_hub(r) or r["route"] in COPY_ROUTES) if t]
        regs = [m for m in (built.find(x) for x in machines) if m]
        seen = []
        for line in built.error_lines(tabs, regs):
            if line not in seen:
                seen.append(line)
                note.warnings.append(line)
    lint_note(note, vault, built)
    pages = pages_check(note, vault)
    return note, built, machines, pages, baseline_checked


def lint_note(note, vault, built):
    """sopboard.lint on the board the note's tables make:
    floor findings in note.floors, warn findings in note.warnings, note
    findings in note.notes. Nothing runs while the note has errors."""
    note.findings, note.floors, note.notes = [], [], []
    if note.errors:
        return
    board, layout, errors = sopboard.board_from_note(note.path, vault=vault,
                                                     board_json=sopboard.board_json_for(note.path))
    if errors:
        return
    fs = sopboard.lint(board, board["meta"]["mode"], {"built": built, "from_note": True}) + layout
    note.findings = sopboard.sort_findings(fs)
    for f in note.findings:
        if f["severity"] == "floor":
            note.floors.append(f["en"])
        elif f["severity"] == "warn":
            note.warnings.append(f["en"])
        else:
            note.notes.append(f["en"])


def record_roles(note):
    out = []
    for r in note.records:
        if is_hub(r):
            role = "Source"
        elif r["route"] in ("api", "auto-export", "manual-export"):
            role = "Mirror"
        elif r["route"] == "unknown":
            role = "Mirror, connection not known yet"
        elif r["route"] == "none":
            role = "stays in %s, not copied" % r["born_in"]
        else:
            role = "where it is born today"
        out.append(dict(r, role=role))
    return out


def payload(note, built, machines, pages, rendered=None):
    steps = {s["n"]: s for s in note.steps}
    flow = {r["n"]: r for r in note.flow}
    out_steps = []
    for n in sorted(steps):
        s = steps[n]
        f = flow.get(n, {})
        out_steps.append({
            "n": n, "text": s["text"], "r": strip_link(s["r"]), "a": approver(note, s),
            "c": s["c"], "i": s["i"], "done": s["done"],
            "read_first": links_in(s["read_first"]) or ([s["read_first"]] if s["read_first"] not in EMPTY else []),
            "hand": f.get("hand"), "hand_kind": f.get("hand_kind"),
            "hand_machine": f.get("hand_machine"), "hand_built": f.get("hand_built"),
            "source": f.get("source"),
            "writes": f.get("writes", []), "reads": f.get("reads", []), "views": f.get("views", []),
            "classes": f.get("all_classes", []), "gate": f.get("gate"),
            "machines": f.get("machine_nums", []),
        })
    built_n = sum(1 for m in machines if m["status"].startswith("built"))
    land = getattr(note, "landing", None)
    if land:
        for st in out_steps:
            st["same_as_before"] = land["same_after"].get(st["n"])
            if st["n"] in land["waiting"]:
                st["waiting"] = land["waiting"][st["n"]]["label"]
    wait_before = {w["before"]: w["label"] for w in (land["waiting"].values() if land else [])}
    before = []
    for s in sorted(note.before, key=lambda x: x["n"]):
        b = {"n": s["n"], "text": s["text"], "r": strip_link(s["r"]), "a": approver(note, s),
             "c": s["c"], "i": s["i"], "done": s["done"],
             "read_first": links_in(s["read_first"]) or ([s["read_first"]] if s["read_first"] not in EMPTY else [])}
        if land:
            b["same_as_after"] = land["same_before"].get(s["n"])
            if s["n"] in wait_before:
                b["waiting"] = wait_before[s["n"]]
        before.append(b)
    shape = "vault" if note.flow_has_hand else ("record-only" if note.has_flow else "steps-only")
    if shape == "record-only":
        # no vault: the block carries nothing about hands, machines or a registry
        for st in out_steps:
            for k in ("hand", "hand_kind", "hand_machine", "hand_built", "source", "machines"):
                st.pop(k, None)
        return {
            "generator": GENERATOR, "note": os.path.basename(note.path), "process": note.title,
            "owner": note.owner, "rendered": rendered or datetime.date.today().isoformat(),
            "shape": shape, "flow_on": note.flow_on,
            "landing": ({k: land[k] for k in ("landed", "total", "pending", "changing", "done")} if land else None),
            "before": before, "steps": out_steps, "gaps": note.gaps,
            "records": [{"name": r["name"], "born_in": r["born_in"]} for r in note.records],
            "pages_missing": pages["missing"],
        }
    return {
        "generator": GENERATOR,
        "note": os.path.basename(note.path),
        "process": note.title,
        "owner": note.owner,
        "rendered": rendered or datetime.date.today().isoformat(),
        "shape": shape,
        "registry": {"connected": built.connected, "read_at": built.read_at},
        "flow_on": note.flow_on,
        "landing": ({k: land[k] for k in ("landed", "total", "pending", "changing", "done")} if land else None),
        "before": before,
        "gaps": note.gaps,
        "steps": out_steps,
        "records": [{"name": r["name"], "born_in": r["born_in"], "route": r["route"], "role": r["role"]}
                    for r in record_roles(note)],
        "machines": [{"n": m["n"], "kind": m["kind"], "family": m["family"], "name": m["name"],
                      "status": m["status"], "steps": m["steps"], "records": m["records"],
                      "route": m.get("route")} for m in machines],
        "built": {"built": built_n, "total": len(machines)},
        "pages_missing": pages["missing"],
    }


# ---------------------------------------------------------------- output

def print_check(note, built, machines, pages, baseline_checked):
    p = print
    p("SOP: %s  (%s)" % (note.title, os.path.basename(note.path)))
    if not note.has_flow:
        p("no `## Data flow` or `## Records`: an SOP written before the data flow existed. Steps only, nothing to count.")
    if built.connected:
        p("registry: built-state read %s" % (built.read_at or "(no date)"))
    elif not (note.has_flow and not note.flow_has_hand):
        # the record-only shape (no vault) never talks about machines
        p("registry: not connected, so every machine reads as not built")
    land = getattr(note, "landing", None)
    if land:
        if land["done"]:
            p("Before / After: the Before reads exactly as the After; everything has landed")
        else:
            p("Before / After: %d of %d After steps have landed (today already works that way)" % (land["landed"], land["total"]))
            p("  After steps still to land: %s" % (", ".join(str(n) for n in land["pending"]) or "none"))
            for n, w in sorted(land["waiting"].items()):
                p("    step %d: %s" % (n, w["label"]))
            p("  Before steps that change or go away: %s" % (", ".join(str(n) for n in land["changing"]) or "none"))
    elif note.has_flow and note.flow_has_hand:
        p("Before / After: no `## After` yet, so the Data flow belongs to today's steps")
    if note.gaps:
        p("Gaps today (checks nobody does, from the Before): %d" % len(note.gaps))
        for g in note.gaps:
            p("  %s · noticed only when %s" % (g["gap"], g["noticed"]))
    p("")
    p("Knowledge pages (Read first): %d cited, %d missing" % (len(pages["cited"]), len(pages["missing"])))
    for x in pages["missing"]:
        p("  missing: [[%s]]" % x)
    if pages["publish_check"]:
        p("  publishable pages: %s" % pages["publish_check"])
    for x in pages["unpublishable"]:
        p("  ⚠️ this SOP is published but [[%s]] is not: the link turns into plain text in the wiki" % x)
    if not note.has_flow:
        p("")
        for e in note.errors:
            p("ERROR  " + e)
        p("result: %d errors, %d warnings" % (len(note.errors), len(note.warnings)))
        return
    p("")
    roles = record_roles(note)
    hub = [r for r in roles if r["route"] != "none"]
    p("Records the Data Hub needs at least: %d kinds" % len(hub) if note.records_have_route else "Records: %d kinds" % len(roles))
    for r in roles:
        p("  %-22s born in %-18s %s" % (r["name"], r["born_in"], r["role"] if note.records_have_route else ""))
    p("  (at least these kinds; how many tables they become is decided when the tables are designed)")
    if note.flow_has_hand:
        p("")
        built_n = sum(1 for m in machines if m["status"].startswith("built"))
        p("Machines: %d of %d built" % (built_n, len(machines)))
        for m in machines:
            p("  %d  %-24s %-9s %-16s %s %s  %s" % (m["n"], m["name"], m["kind"], m["family"],
                                                     "After steps" if note.flow_on == "after" else "steps",
                                                     ", ".join(str(x) for x in m["steps"]) or "-", m["status"]))
        sess = sorted({strip_link(s["r"]) for s in note.steps for f in note.flow
                       if f["n"] == s["n"] and f["hand_kind"] == "Session"})
        for who in sess:
            p("  to do a Session step away from the computer: add %s's Remote Port (an add-on, said out loud)" % who)
        if not baseline_checked:
            p("  approval baseline (Table Registry): not checked, registry not connected")
    p("")
    for e in note.errors:
        p("ERROR  " + e)
    for f in getattr(note, "floors", []):
        p("FLOOR  " + f)
    for w in note.warnings:
        p("WARN   " + w)
    if getattr(note, "notes", []):
        p("Notes (information, never counted):")
        for n in note.notes:
            p("NOTE   " + n)
    p("result: %d errors, %d warnings" % (len(note.errors), len(note.warnings) + len(getattr(note, "floors", []))))


def render_into(html_path, data):
    html = read_text(html_path)
    if not DATA_BLOCK_RE.search(html):
        return None, 'no data block (<script type="application/json" id="sop-data">) in the map'
    blob = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    new = DATA_BLOCK_RE.sub(lambda m: m.group(1) + "\n" + blob + "\n" + m.group(3), html, count=1)
    return new, None


VAULT_ELEM_RE = re.compile(r'<([a-zA-Z][a-zA-Z0-9]*)\b[^>]*\bdata-shape="vault"[^>]*>')
VAULT_JS_RE = re.compile(r"/\*vault\*/.*?/\*/vault\*/", re.S)


def strip_vault(html):
    """A no-vault map carries no vault vocabulary at all, not even hidden:
    every element marked `data-shape="vault"` and every
    script part between `/*vault*/` and `/*/vault*/` is cut out of the file.
    Idempotent: a second pass finds nothing."""
    out, pos = [], 0
    while True:
        m = VAULT_ELEM_RE.search(html, pos)
        if not m:
            break
        tag = m.group(1)
        opener = re.compile(r"<%s\b" % tag, re.I)
        closer = re.compile(r"</%s\s*>" % tag, re.I)
        depth, i = 1, m.end()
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
        pos = i
    out.append(html[pos:])
    return VAULT_JS_RE.sub("", "".join(out))


def board(html, which):
    """The part of the map holding one board: `data-map="before"` or `"after"`."""
    i = html.find('data-map="%s"' % which)
    if i < 0:
        return None
    ends = [j for j in (html.find('data-map="', i + 10), html.find('<div class="mach"', i)) if j > 0]
    return html[i:min(ends)] if ends else html[i:]


def home_lanes(part):
    """{record key: [the Systems band row each of its `rec home` boxes sits
    in]}; key None lists every row name. A row is a `lane sys` div and the
    cells after it, up to the next row."""
    out = {None: []}
    lane = None
    pat = re.compile(r'class="lane sys[^"]*">([^<]*)|<div[^>]*class="rec home[^"]*"[^>]*>|<div[^>]*data-rec="[^"]*"[^>]*class="rec home[^"]*"[^>]*>')
    for m in pat.finditer(part or ""):
        if m.group(1) is not None:
            lane = m.group(1).strip()
            out[None].append(lane)
            continue
        rec = re.search(r'data-rec="([^"]+)"', m.group(0))
        if rec and lane is not None:
            out.setdefault(norm(rec.group(1).replace("&quot;", '"').replace("&amp;", "&")), []).append(lane)
    return out


def map_check(html, note, data):
    """The hand-drawn layout and the tables must name the same things."""
    probs = []
    boards = {"before": board(html, "before"), "after": board(html, "after")}
    wanted = [("before", note.before, "step table", "Before")]
    if note.after is not None:
        wanted.append(("after", note.after, "After step table", "After"))
    for which, steps, label, name in wanted:
        part = boards[which]
        if part is None:
            probs.append("the map has no %s board (a `.boardwrap` with data-map=\"%s\")" % (name, which))
            continue
        on_map = set(int(x) for x in re.findall(r'data-step="(\d+)"', part))
        in_table = {s["n"] for s in steps}
        for n in sorted(in_table - on_map):
            probs.append("%s step %d is in the %s but has no box on the %s board (data-step=\"%d\")" % (name, n, label, name, n))
        for n in sorted(on_map - in_table):
            probs.append("the %s board has a box for step %d, which is not in the %s" % (name, n, label))
    part = boards[note.flow_on] or ""
    recs = {norm(x) for x in re.findall(r'class="rec home[^"]*"[^>]*data-rec="([^"]+)"', part)}
    recs |= {norm(x) for x in re.findall(r'data-rec="([^"]+)"[^>]*class="rec home', part)}
    where = "After" if note.flow_on == "after" else "Before"
    for r in note.records:
        if r["key"] not in recs:
            probs.append("record `%s` has no `rec home` box in the %s board's Systems band" % (r["name"], where))
        if r["route"] in COPY_ROUTES and not re.search(r'class="rec copy[^"]*"[^>]*data-rec="%s"' % re.escape(r["name"]), part):
            probs.append("record `%s` is copied into the Data Hub but has no `rec copy` box in the %s board's Data Hub row" % (r["name"], where))
    # a home box sits in the row where its record is born: a
    # record born in the Data Hub in the Data Hub row, a record born
    # elsewhere never there. Only a board with a Data Hub row is checked.
    lanes = home_lanes(part)
    if any(norm(l) == norm(DATA_HUB) for l in lanes.get(None, [])):
        for r in note.records:
            for lane in lanes.get(r["key"], []):
                hub_row = norm(lane or "") == norm(DATA_HUB)
                if is_hub(r) and not hub_row:
                    probs.append("record `%s` is born in the Data Hub, but its `rec home` box on the %s board sits in the "
                                 "`%s` row: move it into the Data Hub row" % (r["name"], where, lane))
                elif not is_hub(r) and hub_row:
                    probs.append("record `%s` is born in %s, but its `rec home` box on the %s board sits in the Data Hub "
                                 "row: move it into the row of %s" % (r["name"], r["born_in"], where, r["born_in"]))
    # a box whose record left Records (a column or a view at Station 6, or a
    # record renamed by hand) is drawn but filled by nothing
    keys = {r["key"] for r in note.records}
    stale = []
    for x in re.findall(r'data-rec="([^"]+)"', html):
        name = x.replace("&quot;", '"').replace("&amp;", "&")
        if norm(name) not in keys and name not in stale:
            stale.append(name)
    for name in stale:
        n = len(re.findall(r'data-rec="%s"' % re.escape(name), html))
        probs.append("the map has %d box(es) for record `%s`, which is not in Records: delete each element carrying data-rec=\"%s\" from the map by hand, then render again" % (n, name, name))
    for row in note.flow:
        if row["hand_kind"] == "Watcher" and ('data-source="%s"' % row["source"]) not in part:
            probs.append("step %d listens to `%s` but the %s board has no channel box with data-source=\"%s\"" % (row["n"], row["source"], where, row["source"]))
    return probs


def is_old_map(path):
    """Any existing map without a studio-data block is an old map (the old
    template's, or one drawn by hand): never overwritten without --convert."""
    if not os.path.isfile(path):
        return False
    return 'id="studio-data"' not in read_text(path)


def render_new(args, note, built, numbers):
    """The filed page: canvas/template.html with its data block filled from the
    note's tables plus the filed board.json."""
    try:
        html, findings, errors = sopboard.render_page(args.note, args.html, vault=args.vault, built=built,
                                                      numbers=numbers, date=getattr(args, "date", None))
    except (OSError, ValueError) as exc:
        print("cannot read: %s" % exc, file=sys.stderr)
        return 2
    if errors:
        for e in errors:
            print("ERROR  " + e)
        print("not rendered: fix the note first")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(args.html)), exist_ok=True)
    with open(args.html, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("rendered %s: %d Before steps, %d After steps, %d records" % (
        os.path.basename(args.html), len(note.before), len(note.after or []), len(note.records)))
    for w in getattr(note, "floors", []):
        print("FLOOR  " + w)
    for w in note.warnings:
        print("WARN   " + w)
    for n in getattr(note, "notes", []):
        print("NOTE   " + n)
    return 0


def main(argv=None):
    # Windows pipes default to the ANSI code page; Chinese card text would crash
    # the report after the board was already written (v5.6.0 review).
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Check an SOP note's three tables, or stamp them into its map.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "render"):
        sp = sub.add_parser(name)
        sp.add_argument("note")
        if name == "render":
            sp.add_argument("html")
            sp.add_argument("--numbers", help="JSON {machine key: number} from the roster printer")
            sp.add_argument("--date", help="date to stamp (default today)")
            sp.add_argument("--convert", action="store_true",
                            help="an old map: write the new page, keep the old one as flow.old.html (on the owner's yes)")
            sp.add_argument("--restamp-old", dest="restamp_old", action="store_true",
                            help="an old map: stamp its sop-data block the old way and nothing else (the roster)")
        sp.add_argument("--vault")
        sp.add_argument("--built-state", dest="built")
        sp.add_argument("--json", action="store_true")
        if name == "check":
            # finalize section 4 runs this; a GAP standing is a refusal
            sp.add_argument("--final", action="store_true",
                            help="finalize: exit 3 while any GAP stands (plain check keeps a draft before stage 6 error-free)")
    args = ap.parse_args(argv)
    try:
        numbers = json.loads(read_text(args.numbers)) if getattr(args, "numbers", None) else None
        note, built, machines, pages, bchk = analyse(args.note, args.vault, args.built, numbers)
    except OSError as exc:
        print("cannot read: %s" % exc, file=sys.stderr)
        return 2
    data = payload(note, built, machines, pages, getattr(args, "date", None))
    if args.cmd == "check":
        if args.json:
            data["errors"], data["warnings"] = note.errors, getattr(note, "floors", []) + note.warnings
            data["findings"] = getattr(note, "findings", [])
            print(json.dumps(data, ensure_ascii=False, indent=1))
        else:
            print_check(note, built, machines, pages, bchk)
        if note.errors or getattr(note, "floors", []):
            return 1
        gaps = [w for w in note.warnings if w.startswith("GAP")]
        if args.final and gaps:
            if not args.json:
                print("FINAL  not filed: %d `GAP` standing. Ask the owner how often each Watcher sends its batch, write it in the hand, and check again" % len(gaps))
            return 3
        return 0
    if note.errors:
        for e in note.errors:
            print("ERROR  " + e)
        print("not rendered: fix the note first")
        return 1
    if not is_old_map(args.html):
        return render_new(args, note, built, numbers)
    if getattr(args, "convert", False):
        # on the owner's yes the old map is kept beside the new page
        old = os.path.join(os.path.dirname(os.path.abspath(args.html)), "flow.old.html")
        os.replace(args.html, old)
        rc = render_new(args, note, built, numbers)
        if rc:
            os.replace(old, args.html)
        else:
            print("the old map is kept as %s" % os.path.basename(old))
        return rc
    if not getattr(args, "restamp_old", False):
        print("old map: convert with --convert on the owner's yes")
        return 4
    try:
        new, problem = render_into(args.html, data)
    except OSError as exc:
        print("cannot read: %s" % exc, file=sys.stderr)
        return 2
    if problem:
        print(problem)
        return 2
    if data["shape"] == "record-only":
        new = strip_vault(new)
    # an unconverted old map is never edited by hand: its data block is
    # stamped (machine numbers, built count) and no MAP line is printed
    with open(args.html, "w", encoding="utf-8") as fh:
        fh.write(new)
    if "built" in data:
        print("rendered %s: %d steps, %d records, machines %d of %d built" % (
            os.path.basename(args.html), len(data["steps"]), len(data["records"]),
            data["built"]["built"], data["built"]["total"]))
    else:
        print("rendered %s: %d steps, %d records" % (
            os.path.basename(args.html), len(data["steps"]), len(data["records"])))
    for w in note.warnings:
        print("WARN   " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
