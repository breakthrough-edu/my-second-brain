#!/usr/bin/env python3
"""
align_records.py - Station 6's closing step: make an SOP's record names the
real Data Hub table names.

WHY
    An SOP's `## Records` and `## Data flow` name records in the owner's
    words ("Order", "送货单"). The SOP scripts match those names against the
    Table Registry (through the built-state file) to say what is built; a
    name that is not a table reads as never built. After the tables exist,
    the Table Registry's names win: every time Station 6 builds
    tables, the SOP is aligned to them. One kind of record may have become
    one table under another name, two tables, a column on another table, or
    a view of another table (four shapes, the same four the schema skill's
    data-hub-roles.md names).

VERBS
    check   <note.md> [...] --built-state <file>
            For every record the Data Hub holds (route other than `none`),
            say whether a registered table carries its name. Then every write
            on a registered table: a person's write on a record born in other
            software must say `in <that software>` (only a Pipe writes a
            Mirror), and a `changes <table> (<field>)` made in Lark must name
            a real column of that table. And the other way round: every
            registered Source table must be a record in Records, and a record
            and the table of its name must agree on where it is born (a
            record the SOP says is born in WhatsApp cannot be a Source
            table). Exit 0 when all hold, 1 when some do not (each named with
            its way out).
    apply   <note.md> --built-state <file> --map <rule> [--map ...]
            [--field-map <rule> ...] [--dry-run]
            Rewrite the note's `## Records` and `## Data flow` by the rules,
            then run check on it. Every target must be a registered table:
            the Table Registry wins, so a rule never invents a name. Nothing
            outside those two tables changes. --dry-run prints the new tables
            and writes nothing. It refuses a map that would make the SOP
            false about where a record is born: a route `none` record into
            any table, a record born outside onto a Source table, a record
            born in the Data Hub onto a Mirror.
    born-in-data-hub <note.md> --record <name>
            (--step <n> [--step ...] | --insert-after <n> --row "<cells>")
            [--dry-run]
            The owner said yes to this record being born in Lark,
            so the SOP changes with the process: its Records row
            becomes `Data Hub` / `-`; the After step(s) given create it (a row
            is added to Data flow when the step has none); every other
            step's `creates <record>` goes, each printed as a FLAG line; and
            no write on it keeps an `in <place>`. The step that keys it in is
            either already in the After (--step), or new: --insert-after <n>
            --row inserts it as step n+1 and moves every later After step,
            its Data flow row, every `After step N` in the note and the After
            board's step boxes up one. Its words are the
            owner's and must say Lark. The Before is today: never touched.

RULES (--map)
    "Order=Orders"                 renamed: one record, one table
    "Order=Orders+Order Lines"     two tables: creates and changes (no field)
                                   and reads touch both; a change of a named
                                   field needs a --field-map saying which
    "Delivery=Orders (签收照片)"    a column on another table: the record's
                                   row leaves Records (it is no longer a kind
                                   of record), creates and changes become
                                   `changes Orders (签收照片)`, reads become
                                   `Orders`
    "Overdue list=Invoice Table [Late]"
                                   a view of another table: the record's row
                                   leaves Records (a view is a filter, not a
                                   kind of record), reads become
                                   `Invoice Table [Late]`, a `changes` becomes
                                   `changes Invoice Table (<field>)`, and a
                                   `creates` is dropped (nobody creates a
                                   view). Every step it touched is printed as
                                   a FLAG line, to read to the owner. The view
                                   must be one built-state lists.
    --field-map "Order.送货日期=Orders"
                                   for a two-table record: which table holds
                                   that field

    WHERE A WRITE IS MADE. A record born in other software (SQL Account, a
    shop) reaches the Data Hub as a Mirror, which only its Pipe writes. So
    when the record a write now names is born outside the Data Hub, the write
    keeps its place: `changes Invoice (paid)` becomes `changes Invoice Table
    (paid) in [[SQL-Account]]`, never a write onto the Mirror.

    The step tables (Before and After) are never touched: they are the
    owner's words for what people do, not table names.

    THE MAP. The SOP's map (`<note>/flow.html` beside the note) marks each
    record's box with `data-rec="<record>"`; the boxes are empty and the
    render fills them from the note. So apply renames those markers too, or
    the map would lose every box: a renamed record's boxes get the table's
    name; for two tables the boxes get the first table's name and a MAP line
    asks for a box for the second; for a column or a view the boxes are left
    and a MAP line asks for them to go. The layout itself is hand-drawn:
    apply never adds or removes a box. Run `sopflow.py render <note>
    <note>/flow.html --built-state <file>` afterwards; it names any box still
    missing and any box whose record is no longer in Records.

EXIT CODES
    0  aligned (check) or written and aligned (apply)
    1  some record still names no registered table
    2  a note, the built-state file or a rule could not be read; nothing written

Standard library only. No network: it reads the built-state file the
registry script writes (`registry.py built-state`).
"""

import argparse
import importlib.util
import json
import os
import re
import sys

# "This step keys the record into Lark" has one test, the SOP checker's, so a
# step born-in-data-hub accepts is never warned by sopflow.py as by-hand only
_SOPFLOW = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, os.pardir,
                        "skills", "breakthrough-sop-builder", "scripts", "sopflow.py")
_spec = importlib.util.spec_from_file_location("sopflow", _SOPFLOW)
sopflow = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sopflow)

EMPTY = ("", "-")


# ---------------------------------------------------------------- reading
# Table rows are split the way the SOP Builder's sopflow.py splits them.

def split_cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, depth, i = [], [], 0, 0
    while i < len(s):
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
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("\\|")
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
    return any(cells) and all(re.match(r"^:?-{1,}:?$", c.replace(" ", "")) for c in cells if c)


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip()).casefold()


def strip_link(s):
    m = re.match(r"^\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]$", (s or "").strip())
    return m.group(1).strip() if m else (s or "").strip()


def split_list(cell):
    if (cell or "").strip() in EMPTY:
        return []
    return [p.strip() for p in re.split(r"[,;，、]", cell) if p.strip() and p.strip() not in EMPTY]


def find_table(lines, section, first_header):
    """(header_index, header_cells, [row_index, ...]) of the first table in
    `## <section>` whose first header cell is first_header; or None."""
    cur = None
    i = 0
    while i < len(lines):
        m = re.match(r"^##\s+(.+?)\s*$", lines[i])
        if m and not lines[i].startswith("###"):
            cur = m.group(1).strip().lower()
        elif cur == section and lines[i].lstrip().startswith("|") and i + 1 < len(lines) \
                and is_separator(split_cells(lines[i + 1])):
            header = split_cells(lines[i])
            if header and norm(header[0]) == first_header:
                rows, j = [], i + 2
                while j < len(lines) and lines[j].lstrip().startswith("|"):
                    rows.append(j)
                    j += 1
                return i, header, rows
        i += 1
    return None


def join_row(cells):
    return "| " + " | ".join(cells) + " |"


class Note:
    def __init__(self, path, text=None):
        self.path = path
        if text is None:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        self.text = text
        self.lines = self.text.split("\n")
        self.rec = find_table(self.lines, "records", "record")
        self.flow = find_table(self.lines, "data flow", "step")

    def records(self):
        if not self.rec:
            return []
        _, header, rows = self.rec
        h = [norm(c) for c in header]
        born = h.index("born in") if "born in" in h else None
        route = next((i for i, k in enumerate(h) if k.startswith("reaches the data hub")), None)
        out = []
        for j in rows:
            cells = split_cells(self.lines[j])
            if not cells or cells[0] in EMPTY:
                continue
            out.append({"name": cells[0], "born_in": strip_link(cells[born]) if born is not None and born < len(cells) else "",
                        "route": cells[route] if route is not None and route < len(cells) else None})
        return out


class Tables(list):
    """The registered table names, plus what built-state knows of each:
    role, columns and views (absent in a file written before 2026-11-13)."""

    def __init__(self, entries):
        super().__init__(t["name"] for t in entries)
        self.info = {norm(t["name"]): t for t in entries}

    def role(self, name):
        return (self.info.get(norm(name)) or {}).get("role")

    def fields(self, name):
        return (self.info.get(norm(name)) or {}).get("fields")

    def views(self, name):
        return (self.info.get(norm(name)) or {}).get("views")


def load_tables(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if data.get("built_state_version") != 1:
        raise ValueError("built-state version %r, this script reads 1" % data.get("built_state_version"))
    return Tables([t for t in data.get("tables", []) if t.get("name")])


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
    """(verb, record, field or None, place or None), the way sopflow.py reads
    it: `in <place>` is split off only where the words before it name a
    known record. None when the item is not a write."""
    m = match_write(item)
    if m and norm(m[1]) in known:
        return m[0], m[1], m[2], None
    for cut in reversed(list(IN_RE.finditer(item))):
        left, place = item[:cut.start()], item[cut.end():].strip()
        lm = match_write(left)
        if lm and place and norm(lm[1]) in known:
            return lm[0], lm[1], lm[2], place
    if not m:
        return None
    return m[0], m[1], m[2], None


def split_view(item):
    if item.endswith("]]"):
        return item, None
    m = VIEW_RE.match(item)
    return (m.group(1).strip(), m.group(2).strip()) if m else (item, None)


def born_outside(born):
    b = strip_link(born or "")
    return b not in EMPTY and norm(b) != "data hub"


def fmt_write(verb, target, field, place):
    return "%s %s%s%s" % (verb, target, " (%s)" % field if field else "", " in %s" % place if place else "")


def in_hub(rec):
    """Does the Data Hub hold this record? Route `none` stays outside. A note
    without a route column (no vault) has no Data Hub."""
    return rec["route"] is not None and rec["route"] != "none"


# ---------------------------------------------------------------- check

def role_clash(rec, table, tables):
    """A record and the registered table of its name that cannot both be
    true: the SOP says it is born outside and the Table Registry has it as a
    Source table (born in the Data Hub), or the other way round."""
    role = tables.role(table)
    if role == "Source" and born_outside(rec["born_in"]):
        return ("the SOP says '%s' is born in %s (route %s), but the Table Registry has '%s' as a Source "
                "table, born in the Data Hub. If the owner said yes to it being born in Lark, the SOP was "
                "never revised: revise it first, `align_records.py born-in-data-hub <sop> --record \"%s\" "
                "--step <the After step that keys it in>` (station-6.md, Step 11 item 4), then check again. "
                "If not, the table is registered with the wrong role."
                % (rec["name"], rec["born_in"], rec["route"] or "?", table, rec["name"]))
    if role == "Mirror" and not born_outside(rec["born_in"]) and rec["route"] is not None:
        return ("the SOP says '%s' is born in the Data Hub, but the Table Registry has '%s' as a Mirror, a "
                "copy of other software. One of the two is wrong: ask the owner where it is born."
                % (rec["name"], table))
    return None


def check(notes, tables):
    names = {norm(t): t for t in tables}
    missing = []
    wrong = []
    clashes = []
    named = set()
    for note in notes:
        wrong.extend(check_writes(note, tables))
        for r in note.records():
            named.add(norm(r["name"]))
            hit = names.get(norm(r["name"]))
            clash = role_clash(r, hit, tables) if hit else None
            if clash:
                print("  %-22s = table '%s', but the two disagree" % (r["name"], hit))
                clashes.append(clash)
                continue
            if not in_hub(r):
                print("  %-22s stays in %s: no table expected" % (r["name"], r["born_in"] or "?"))
                continue
            if hit:
                print("  %-22s = table '%s'" % (r["name"], hit))
            else:
                print("  %-22s names no registered table" % r["name"])
                missing.append((note.path, r["name"]))
    # a Source table holds records born in the Data Hub: some record of the
    # SOP must be it, or the SOP no longer says how the work is done
    unnamed = [t for t in tables if tables.role(t) == "Source" and norm(t) not in named]
    for t in unnamed:
        print("  %-22s is a Source table in the Table Registry, and no record in Records names it" % t)
    if missing:
        print("")
        print("Not aligned: %d record name(s). For each, ask the owner which is true, then run apply:" % len(missing))
        print("  renamed       --map \"<record>=<table>\"")
        print("  two tables    --map \"<record>=<table>+<table>\"")
        print("  a column      --map \"<record>=<table> (<column>)\"")
        print("  a view        --map \"<record>=<table> [<view>]\"")
        print("Registered tables: %s" % (", ".join(sorted(tables)) or "none"))
    if wrong:
        print("")
        print("Writes that are not true of the tables: %d. Each says its way out:" % len(wrong))
        for line in wrong:
            print("  " + line)
    if clashes:
        print("")
        print("Records whose table says otherwise: %d. Each says its way out:" % len(clashes))
        for line in clashes:
            print("  " + line)
    if unnamed:
        print("")
        print("Source tables no record names: %d (%s). A Source table holds records born in the Data Hub, so the "
              "SOP must name each one. For each, find which is true:" % (len(unnamed), ", ".join(unnamed)))
        print("  a record of this SOP the owner said yes to having born in Lark: the SOP still says it is born "
              "where it was, so revise it first (`align_records.py born-in-data-hub <sop> --record \"<record>\" "
              "--step <the After step that keys it in>`, station-6.md, Step 11 item 4), then map it")
        print("  a record of this SOP under the owner's own name: map it with apply, "
              "`--map \"<record>=<table>\"`")
        print("  a table of another process: pass that process's SOP to check as well")
    if missing or wrong or clashes or unnamed:
        return 1
    print("Aligned: every record the Data Hub holds names a registered table, every Source table is a record of "
          "the SOP, and every write is made where it can be.")
    return 0


def check_writes(note, tables):
    """Writes on registered tables that cannot be true."""
    out = []
    if not note.flow:
        return out
    recs = {norm(r["name"]): r for r in note.records()}
    known = set(recs) | {norm(t) for t in tables}
    _, header, rows = note.flow
    h = [norm(c) for c in header]
    wi = h.index("writes") if "writes" in h else None
    if wi is None:
        return out
    for j in rows:
        cells = split_cells(note.lines[j])
        if wi >= len(cells):
            continue
        for item in split_list(cells[wi]):
            w = parse_write(item, known)
            if not w:
                continue
            verb, target, field, place = w
            if norm(target) not in {norm(t) for t in tables} or place:
                continue
            rec = recs.get(norm(target))
            if (rec and born_outside(rec["born_in"])) or tables.role(target) == "Mirror":
                where = rec["born_in"] if rec and born_outside(rec["born_in"]) else "the software it copies"
                out.append("step %s: `%s`: %s is a copy of %s, and only its Pipe writes it. The person makes "
                           "this write in %s: re-run apply with --map \"%s=%s\" and the write gains `in %s`."
                           % (cells[0], item, target, where, where, target, target, where))
                continue
            cols = tables.fields(target)
            if verb == "changes" and field and cols is not None and norm(field) not in {norm(c) for c in cols}:
                out.append("step %s: `%s`: %s has no column '%s' (it has: %s). Either the change is made in "
                           "other software (write it `in <that software>`), or write the column's real name "
                           "in the Data flow." % (cells[0], item, target, field, ", ".join(sorted(cols))))
    return out


# ---------------------------------------------------------------- apply

def parse_rules(maps, field_maps, tables):
    names = {norm(t): t for t in tables}
    rules = {}
    for m in maps:
        if "=" not in m:
            raise ValueError("--map %r: write <record>=<target>" % m)
        rec, target = (x.strip() for x in m.split("=", 1))
        view = re.match(r"^(.+?)\s*\[([^\[\]]+)\]$", target)
        if view:
            t = names.get(norm(view.group(1)))
            if not t:
                raise ValueError("--map %r: '%s' is not a registered table" % (m, view.group(1)))
            have = tables.views(t)
            if have is None:
                raise ValueError("--map %r: built-state does not list the views of '%s' (written before views "
                                 "were recorded). Write it again with `registry.py built-state`, then rerun."
                                 % (m, t))
            v = next((x for x in have if norm(x) == norm(view.group(2))), None)
            if not v:
                raise ValueError("--map %r: '%s' has no view '%s' (it has: %s). The view must exist in "
                                 "Lark first; never invent a name." % (m, t, view.group(2), ", ".join(have) or "none"))
            rules[norm(rec)] = {"kind": "view", "record": rec, "table": t, "view": v}
            continue
        col_table, col_field = split_paren(target)
        if col_field:
            t = names.get(norm(col_table))
            if not t:
                raise ValueError("--map %r: '%s' is not a registered table" % (m, col_table))
            rules[norm(rec)] = {"kind": "column", "record": rec, "table": t, "field": col_field}
            continue
        parts = [p.strip() for p in target.split("+")]
        real = []
        for p in parts:
            t = names.get(norm(p))
            if not t:
                raise ValueError("--map %r: '%s' is not a registered table (the Table Registry wins; "
                                 "never invent a name)" % (m, p))
            real.append(t)
        rules[norm(rec)] = {"kind": "split" if len(real) > 1 else "rename", "record": rec, "tables": real}
    fields = {}
    for fm in field_maps:
        m = re.match(r"^(.+?)\.(.+?)=(.+)$", fm)
        if not m:
            raise ValueError("--field-map %r: write <record>.<field>=<table>" % fm)
        t = names.get(norm(m.group(3)))
        if not t:
            raise ValueError("--field-map %r: '%s' is not a registered table" % (fm, m.group(3)))
        fields[(norm(m.group(1)), norm(m.group(2)))] = t
    return rules, fields


def rewrite_writes(cell, rules, fields, where, known, place_of, flags):
    """place_of(table, record) -> where a person makes a write that now names
    `table`: the software it is born in, or None for the Data Hub."""
    items = split_list(cell)
    if not items:
        return cell
    out = []
    for item in items:
        w = parse_write(item, known)
        if not w or norm(w[1]) not in rules:
            out.append(item)
            continue
        verb, rec, field, _ = w
        rule = rules[norm(rec)]
        if rule["kind"] == "rename":
            t = rule["tables"][0]
            out.append(fmt_write(verb, t, field, place_of(t, rec)))
        elif rule["kind"] == "column":
            t = rule["table"]
            out.append(fmt_write("changes", t, rule["field"], place_of(t, rec)))
        elif rule["kind"] == "view":
            t = rule["table"]
            if verb == "creates":
                flags.append("FLAG: %s: `%s` is dropped. %s is now the view %s [%s], and nobody creates a view. "
                             "Read the step's words to the owner: if the step still makes something of its own "
                             "(a printed report), it is a record of its own; keep it out of this rule."
                             % (where, item, rec, t, rule["view"]))
                continue
            new = fmt_write("changes", t, field, place_of(t, rec))
            flags.append("FLAG: %s: `%s` became `%s` (the view shows rows of %s). Read it to the owner."
                         % (where, item, new, t))
            out.append(new)
        else:
            if field:
                t = fields.get((norm(rec), norm(field)))
                if not t:
                    raise ValueError("%s: `%s` changes field '%s', and %s is now %s. Say which table "
                                     "holds it: --field-map \"%s.%s=<table>\""
                                     % (where, item, field, rec, " + ".join(rule["tables"]), rec, field))
                out.append(fmt_write("changes", t, field, place_of(t, rec)))
            else:
                out.extend(fmt_write(verb, t, None, place_of(t, rec)) for t in rule["tables"])
    seen, dedup = set(), []
    for x in out:
        if norm(x) not in seen:
            seen.add(norm(x))
            dedup.append(x)
    return ", ".join(dedup) or "-"


def rewrite_reads(cell, rules):
    items = split_list(cell)
    if not items:
        return cell
    out = []
    for item in items:
        rule = rules.get(norm(item))
        if not rule:
            out.append(item)
        elif rule["kind"] == "column":
            out.append(rule["table"])
        elif rule["kind"] == "view":
            out.append("%s [%s]" % (rule["table"], rule["view"]))
        else:
            out.extend(rule["tables"])
    seen, dedup = set(), []
    for x in out:
        if norm(x) not in seen:
            seen.add(norm(x))
            dedup.append(x)
    return ", ".join(dedup)


def apply(note, rules, fields, tables=(), flags=None):
    flags = [] if flags is None else flags
    lines = list(note.lines)
    if not note.rec:
        raise ValueError("%s has no `## Records` table" % note.path)
    records = note.records()
    known = {norm(r["name"]) for r in records}
    for k, rule in rules.items():
        if k not in known:
            raise ValueError("--map names '%s', which is not a record of %s" % (rule["record"], note.path))
    # A map never makes the SOP say something false about where a record is
    # born: `Order=Orders` on a record born in WhatsApp would
    # write `creates Orders in WhatsApp`, while Orders is born in Lark.
    by_key = {norm(r["name"]): r for r in records}
    for k, rule in rules.items():
        rec = by_key[k]
        revise = ("If the owner said yes to it being born in Lark, revise the SOP first: `align_records.py "
                  "born-in-data-hub %s --record \"%s\" --step <the After step that keys it in>` (station-6.md, "
                  "Step 11 item 4), then map it." % (note.path, rec["name"]))
        if rec["route"] == "none":
            raise ValueError("'%s' stays in %s and is never copied (route `none`), so no table can hold it. %s "
                             "Otherwise ask the owner what the table holds." % (rec["name"], rec["born_in"], revise))
        if rule["kind"] in ("rename", "split") and hasattr(tables, "role"):
            for t in rule["tables"]:
                if tables.role(t) == "Source" and born_outside(rec["born_in"]):
                    raise ValueError("the SOP says '%s' is born in %s, but '%s' is a Source table, born in the "
                                     "Data Hub; mapping it would write that it is made in %s. %s"
                                     % (rec["name"], rec["born_in"], t, rec["born_in"], revise))
                if tables.role(t) == "Mirror" and not born_outside(rec["born_in"]):
                    raise ValueError("the SOP says '%s' is born in the Data Hub, but '%s' is a Mirror, a copy of "
                                     "other software. Ask the owner where it is born." % (rec["name"], t))
    # Where each record is born, under the name it will carry after this run
    born = {norm(r["name"]): r["born_in"] for r in records}
    for k, rule in rules.items():
        for t in rule.get("tables", []):
            born.setdefault(norm(t), born.get(k))

    def place_of(table, rec):
        """A write that now names `table` is made where that table's record
        is born (the aligned record's own home when the table has no row)."""
        b = born[norm(table)] if norm(table) in born else born.get(norm(rec))
        if not born_outside(b):
            return None
        return next((r for r in raw_born(note) if norm(strip_link(r)) == norm(strip_link(b))), b)
    all_known = known | {norm(t) for t in tables}
    # Data flow first (row indexes stay put: it is rewritten in place)
    if note.flow:
        _, header, rows = note.flow
        h = [norm(c) for c in header]
        wi = h.index("writes") if "writes" in h else None
        ri = h.index("reads") if "reads" in h else None
        for j in rows:
            cells = split_cells(lines[j])
            if wi is not None and wi < len(cells):
                cells[wi] = rewrite_writes(cells[wi], rules, fields, "Data flow step %s" % cells[0],
                                           all_known, place_of, flags)
            if ri is not None and ri < len(cells):
                cells[ri] = rewrite_reads(cells[ri], rules)
            lines[j] = join_row(cells)
    # Records: rename, duplicate, or drop rows
    _, header, rows = note.rec
    new_rows = []
    taken = set()
    for j in rows:
        cells = split_cells(lines[j])
        rule = rules.get(norm(cells[0])) if cells else None
        if not rule:
            new_rows.append(cells)
            continue
        if rule["kind"] in ("column", "view"):
            continue
        for t in rule["tables"]:
            new_rows.append([t] + cells[1:])
    out_rows = []
    for cells in new_rows:
        key = norm(cells[0])
        if key in taken:
            continue  # two records aligned onto one table: one row
        taken.add(key)
        out_rows.append(join_row(cells))
    first, last = rows[0], rows[-1]
    lines[first:last + 1] = out_rows
    return "\n".join(lines)


# ---------------------------------------------------------------- born in the Data Hub

def after_steps(note):
    """{step number: (words, R)} of the After step table, or of the step
    table when the note has no After (its Data flow then hangs on it)."""
    t = find_table(note.lines, "after", "#") or find_table(note.lines, "when this runs", "#")
    if not t:
        return {}
    _, header, rows = t
    h = [norm(c) for c in header]
    si = h.index("step") if "step" in h else 1
    ri = h.index("r") if "r" in h else 2
    out = {}
    for j in rows:
        cells = split_cells(note.lines[j])
        if cells and cells[0].strip().isdigit():
            out[int(cells[0])] = (cells[si] if si < len(cells) else "", cells[ri] if ri < len(cells) else "")
    return out


# "After step 5", "After steps 3 and 4", "After steps 3, 4 and 7", "After steps 12 to 14"
STEP_REF = re.compile(r"\bAfter steps? \d+(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s+to\s+|\s*/\s*)\d+)*")


def insert_after_step(text, after_n, cells):
    """A new After step after step `after_n`: every later After
    step, its Data flow row and every `After step N` in the note's prose
    move up one. Returns (new text, the prose lines it renumbered)."""
    lines = text.split("\n")
    t = find_table(lines, "after", "#")
    if not t:
        raise ValueError("the note has no `## After` step table to insert into")
    _, header, rows = t
    if len(cells) != len(header) - 1:
        raise ValueError("--row has %d cells; the After table needs %d after the number (%s)"
                         % (len(cells), len(header) - 1, " | ".join(header[1:])))
    nums = [int(split_cells(lines[j])[0]) for j in rows if split_cells(lines[j])[0].strip().isdigit()]
    if after_n < 0 or after_n > (max(nums) if nums else 0):
        raise ValueError("--insert-after %d: the After has steps %s" % (after_n, ", ".join(map(str, nums)) or "none"))

    def bump(n):
        return n + 1 if n > after_n else n
    flow = find_table(lines, "data flow", "step")
    in_tables = set(rows) | (set(flow[2]) if flow else set())
    for j in in_tables:
        c = split_cells(lines[j])
        if c and c[0].strip().isdigit():
            c[0] = str(bump(int(c[0])))
            lines[j] = join_row(c)
    moved = []
    for j, line in enumerate(lines):
        if j in in_tables or "After step" not in line:
            continue
        new = STEP_REF.sub(lambda m: re.sub(r"\d+", lambda d: str(bump(int(d.group(0)))), m.group(0)), line)
        if new != line:
            lines[j] = new
            moved.append(new)
    at = next((j for j in rows if split_cells(lines[j])[0].strip().isdigit()
               and int(split_cells(lines[j])[0]) > after_n + 1), rows[-1] + 1)
    lines.insert(at, join_row([str(after_n + 1)] + [c.strip() for c in cells]))
    return "\n".join(lines), moved


def renumber_map(html, after_n):
    """The After board's step boxes move up one after `after_n`; the new
    step gets no box (the layout is drawn by hand: render names it)."""
    part = sopflow.board(html, "after")
    if part is None:
        return html
    i = html.find(part)
    new = re.sub(r'data-step="(\d+)"', lambda m: 'data-step="%d"' % (int(m.group(1)) + (int(m.group(1)) > after_n)), part)
    return html[:i] + new + html[i + len(part):]


def born_in_data_hub(note, record, steps, flags):
    """The owner said yes to `record` being born in Lark: its Records
    row becomes `Data Hub` / `-`, the After steps in `steps` create it, any
    other step's `creates <record>` goes (that step no longer makes it), and
    no write on it keeps an `in <place>`. Returns the new note text. The step
    tables are never touched: the After step's words are the owner's, written
    by hand, and the Before is today."""
    lines = list(note.lines)
    if not note.rec:
        raise ValueError("%s has no `## Records` table" % note.path)
    _, rheader, rrows = note.rec
    rh = [norm(c) for c in rheader]
    bi = rh.index("born in") if "born in" in rh else None
    ri = next((i for i, k in enumerate(rh) if k.startswith("reaches the data hub")), None)
    if bi is None or ri is None:
        raise ValueError("%s's Records has no `Born in` and `Reaches the Data Hub by` columns: it was written "
                         "without a vault, so there is no Data Hub to be born in" % note.path)
    recs = {norm(r["name"]): r for r in note.records()}
    rec = recs.get(norm(record))
    if not rec:
        raise ValueError("'%s' is not a record of %s (it has: %s)"
                         % (record, note.path, ", ".join(r["name"] for r in note.records())))
    if not born_outside(rec["born_in"]):
        raise ValueError("'%s' is already born in the Data Hub: nothing to revise" % rec["name"])
    after = after_steps(note)
    for n in steps:
        if n not in after:
            raise ValueError("step %d is not in the After step table (it has %s). Write the step that keys "
                             "each %s into Lark into the After first, by hand, then run this again"
                             % (n, ", ".join(str(x) for x in sorted(after)) or "none", rec["name"]))
        if not sopflow.keys_into_lark(after[n][0]):
            raise ValueError("After step %d reads `%s` (R %s): its words do not say the %s is keyed into "
                             "Lark. Write the After step first, by hand, in the owner's words: who keys each %s "
                             "into Lark, as its R; then run this again with that step"
                             % (n, after[n][0], after[n][1], rec["name"], rec["name"]))
    for j in rrows:
        cells = split_cells(lines[j])
        if cells and norm(cells[0]) == norm(record):
            cells[bi] = "Data Hub"
            cells[ri] = "-"
            lines[j] = join_row(cells)
    if not note.flow:
        raise ValueError("%s has no `## Data flow` table" % note.path)
    fhi, fheader, frows = note.flow
    fh = [norm(c) for c in fheader]
    wi = fh.index("writes") if "writes" in fh else None
    if wi is None:
        raise ValueError("%s's Data flow has no `Writes` column" % note.path)
    known = set(recs)
    seen = set()
    name = rec["name"]
    for j in frows:
        cells = split_cells(lines[j])
        if not cells or not cells[0].strip().isdigit():
            continue
        n = int(cells[0])
        out = []
        has_creates = False
        for item in split_list(cells[wi] if wi < len(cells) else ""):
            w = parse_write(item, known)
            if not w or norm(w[1]) != norm(record):
                out.append(item)
                continue
            verb, target, field, place = w
            if verb == "creates" and n not in steps:
                flags.append("FLAG: step %d no longer creates %s: it is born when step %s keys it into Lark. "
                             "Its `%s` is dropped; if the step still reads it, add it to Reads by hand."
                             % (n, name, " and ".join(str(s) for s in steps), item))
                continue
            if place:
                flags.append("FLAG: step %d: `%s` is now made in the Data Hub, so it loses `in %s`" % (n, item, place))
            if verb == "creates":
                has_creates = True
            out.append(fmt_write(verb, target, field, None))
        if n in steps:
            seen.add(n)
            if not has_creates:
                out.insert(0, "creates %s" % name)
        cells[wi] = ", ".join(out) if out else "-"
        # a step left touching nothing has no row (data-flow.md: "The step
        # touches no record | no row")
        lines[j] = None if all(c in EMPTY for c in cells[1:]) else join_row(cells)
    # a step that keys it in but has no Data flow row yet gets one, in step order
    gone = [j for j in frows if lines[j] is None]
    for j in reversed(gone):
        del lines[j]
    frows = [j - sum(1 for g in gone if g < j) for j in frows if j not in gone]
    for n in sorted(set(steps) - seen):
        row = ["-"] * len(fheader)
        row[0] = str(n)
        row[wi] = "creates %s" % name
        at = next((j for j in frows if split_cells(lines[j])[0].strip().isdigit()
                   and int(split_cells(lines[j])[0]) > n), frows[-1] + 1 if frows else fhi + 2)
        lines.insert(at, join_row(row))
        frows = [j if j < at else j + 1 for j in frows] + [at]
        frows.sort()
    return "\n".join(lines)


def raw_born(note):
    """The `Born in` cells as written (a [[link]] kept), for `in <place>`."""
    if not note.rec:
        return []
    _, header, rows = note.rec
    h = [norm(c) for c in header]
    if "born in" not in h:
        return []
    i = h.index("born in")
    out = []
    for j in rows:
        cells = split_cells(note.lines[j])
        if i < len(cells) and cells[i] not in EMPTY:
            out.append(cells[i])
    return out


def map_path(note_path):
    stem = os.path.splitext(note_path)[0]
    p = os.path.join(stem, "flow.html")
    return p if os.path.exists(p) else None


def apply_map(html, rules):
    """Rename data-rec markers; return (new html, MAP lines for the hand)."""
    notes = []

    def sub(m):
        rule = rules.get(norm(m.group(1)))
        if not rule:
            return m.group(0)
        if rule["kind"] in ("column", "view"):
            return m.group(0)
        return 'data-rec="%s"' % rule["tables"][0].replace('"', "&quot;")
    new = re.sub(r'data-rec="([^"]+)"', sub, html)
    for rule in rules.values():
        present = re.search(r'data-rec="%s"' % re.escape(rule["record"]), html, re.I) is not None
        if rule["kind"] == "split" and present:
            notes.append("MAP: draw a box for '%s' beside the '%s' box (one per row the record had)"
                         % ("', '".join(rule["tables"][1:]), rule["tables"][0]))
        if rule["kind"] == "column" and present:
            notes.append("MAP: '%s' is now the column %s (%s): remove its data-rec=\"%s\" box(es) from the map by hand"
                         % (rule["record"], rule["table"], rule["field"], rule["record"]))
        if rule["kind"] == "view" and present:
            notes.append("MAP: '%s' is now the view %s [%s]: remove its data-rec=\"%s\" box(es) from the map by hand"
                         % (rule["record"], rule["table"], rule["view"], rule["record"]))
    return new, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description="Align an SOP's record names with the Table Registry.")
    sub = ap.add_subparsers(dest="verb", required=True)
    c = sub.add_parser("check")
    c.add_argument("notes", nargs="+")
    c.add_argument("--built-state", required=True)
    a = sub.add_parser("apply")
    a.add_argument("note")
    a.add_argument("--built-state", required=True)
    a.add_argument("--map", action="append", default=[], required=True)
    a.add_argument("--field-map", action="append", default=[])
    a.add_argument("--dry-run", action="store_true")
    b = sub.add_parser("born-in-data-hub")
    b.add_argument("note")
    b.add_argument("--record", required=True)
    b.add_argument("--step", type=int, action="append",
                   help="the After step, already written, that now keys the record into Lark (repeat for each)")
    b.add_argument("--insert-after", type=int,
                   help="insert a new After step after this one (0 = first), renumbering the After, the Data flow, "
                        "the note's `After step N` and the map's After boxes")
    b.add_argument("--row", help="the new After step's cells after the number: \"<Step> | <R> | <A> | <C> | <I> | "
                                 "<Done looks like> | <Read first>\"")
    b.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.verb == "born-in-data-hub":
        return main_born(args)
    try:
        tables = load_tables(args.built_state)
    except (OSError, ValueError) as exc:
        print("cannot read the built-state file: %s" % exc)
        print("Next: write it with `registry.py built-state --state <registry-state.json> --out %s`" % args.built_state)
        return 2
    try:
        if args.verb == "check":
            notes = [Note(p) for p in args.notes]
            return check(notes, tables)
        note = Note(args.note)
        rules, fields = parse_rules(args.map, args.field_map, tables)
        flags = []
        new = apply(note, rules, fields, tables, flags)
    except (OSError, ValueError) as exc:
        print("REFUSED: %s" % exc)
        print("Nothing was written.")
        return 2
    if args.dry_run:
        for line in new.split("\n"):
            if line.lstrip().startswith("|"):
                print(line)
        for line in flags:
            print(line)
        mp = map_path(note.path)
        if mp:
            with open(mp, encoding="utf-8") as fh:
                for line in apply_map(fh.read(), rules)[1]:
                    print(line)
        print("(dry run: nothing written)")
        return 0
    mp = map_path(note.path)
    new_html, map_notes = (None, [])
    if mp:
        with open(mp, encoding="utf-8") as fh:
            old_html = fh.read()
        new_html, map_notes = apply_map(old_html, rules)
    with open(note.path, "w", encoding="utf-8") as fh:
        fh.write(new)
    print("wrote %s" % note.path)
    if mp and new_html != old_html:
        with open(mp, "w", encoding="utf-8") as fh:
            fh.write(new_html)
        print("renamed the record boxes in %s" % mp)
    for line in flags:
        print(line)
    for line in map_notes:
        print(line)
    if mp:
        print("Next: render the map, `sopflow.py render %s %s --built-state %s`, and delete by hand any box it "
              "names as not in Records." % (note.path, mp, args.built_state))
    return check([Note(note.path)], tables)


def main_born(args):
    if bool(args.step) == (args.insert_after is not None):
        print("REFUSED: give either --step <the After step that keys it in> (already written), or --insert-after <n> "
              "with --row (a new After step, which this script inserts and renumbers around)")
        print("Nothing was written.")
        return 2
    moved, mp, html = [], None, None
    try:
        note = Note(args.note)
        original = note
        if args.insert_after is not None:
            if not args.row:
                raise ValueError("--insert-after needs --row \"<Step> | <R> | <A> | <C> | <I> | <Done looks like> | "
                                 "<Read first>\": the new After step, in the owner's words")
            cells = split_cells(args.row)
            text, moved = insert_after_step(note.text, args.insert_after, cells)
            if not sopflow.keys_into_lark(cells[0]):
                raise ValueError("--row reads `%s`: its words do not say the %s is keyed into Lark. Say in them, in "
                                 "the owner's words, who keys each %s into Lark (and put that person as R); then run "
                                 "this again" % (cells[0], args.record, args.record))
            note = Note(args.note, text)
            steps = [args.insert_after + 1]
        else:
            steps = args.step
        flags = []
        new = born_in_data_hub(note, args.record, steps, flags)
        mp = map_path(original.path)
        if mp:
            with open(mp, encoding="utf-8") as fh:
                html = fh.read()
    except (OSError, ValueError) as exc:
        print("REFUSED: %s" % exc)
        print("Nothing was written.")
        return 2
    rec = next(r for r in note.records() if norm(r["name"]) == norm(args.record))
    after = after_steps(note)
    new_html = renumber_map(html, args.insert_after) if (html is not None and args.insert_after is not None) else html
    if args.dry_run:
        old = set(original.lines)
        for line in new.split("\n"):
            if line.lstrip().startswith("|") and line not in old:
                print(line)
        for line in moved:
            print("RENUMBERED: %s" % line.strip())
    else:
        with open(original.path, "w", encoding="utf-8") as fh:
            fh.write(new)
        if new_html is not None and new_html != html:
            with open(mp, "w", encoding="utf-8") as fh:
                fh.write(new_html)
        print("wrote %s: `%s` is born in the Data Hub (route `-`), created at step %s"
              % (original.path, rec["name"], " and ".join(str(s) for s in steps)))
        if args.insert_after is not None:
            print("inserted After step %d; every later After step, its Data flow row, %d prose line(s) naming an "
                  "After step%s moved up one" % (steps[0], len(moved),
                                                   " and the After board's step boxes" if new_html != html else ""))
    for line in flags:
        print(line)
    if html is not None:
        if re.search(r'data-rec="%s"' % re.escape(rec["name"]), html):
            print("MAP: on the After board, move the data-rec=\"%s\" home box into the Data Hub row: it is born "
                  "there now (render checks the row)" % rec["name"])
        if args.insert_after is not None:
            print("MAP: draw a box for After step %d (data-step=\"%d\") in %s's row of the After board"
                  % (steps[0], steps[0], after[steps[0]][1]))
    if args.insert_after is not None:
        print("Notes elsewhere in the vault that name an After step of this SOP (a Lesson's rule line) move with it: "
              "search the wing for this note's name and `After step`.")
    print("Read in the same item: After step%s %s, which says in the owner's words who keys each %s into Lark: %s. "
          "The Before is not touched: it is today, and it is rewritten to read as the After step the day the keying "
          "really starts (the SOP Builder's data-flow.md, section 7)."
          % ("s" if len(steps) > 1 else "", " and ".join(str(s) for s in steps), rec["name"],
             "; ".join("%d `%s` (R %s)" % (s, after[s][0], after[s][1]) for s in steps)))
    if args.dry_run:
        print("(dry run: nothing written)")
        return 0
    print("Next: `sopflow.py check %s`, then render the map and reprint the roster (station-6.md, Step 11 item 4)."
          % original.path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
