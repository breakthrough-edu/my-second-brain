#!/usr/bin/env python3
"""
sop_intake.py - read one or more SOP notes and say what the design interview
no longer needs to ask.

WHAT THIS IS
    The design interview can start from an SOP made by breakthrough-sop-builder
    (with a second-brain vault it is Station 4, and this design is Station 6).
    That SOP has already settled a lot: which kinds of record the process
    writes, where each one is born and how it reaches the Base, who does each
    step, in what order. This script reads the SOP's tables and prints two
    lists:

      answered   what the SOP already says, to be said back to the owner once
                 so he can cut what is wrong. Never asked as a question.
      open       the questions still to ask, in order, one at a time: the fast
                 path's remaining questions, one line per copy from other
                 software (who notices when copies stop, how a copy is tied to
                 a row here), and the numbers part.

    It reads the note only. It never writes, never touches Lark, and never
    guesses a figure.

WHAT IT READS (the SOP Builder's note format)
    - the step tables: the Before under `## When this runs`, the After under
      `## After` (the After is used when there is one)
    - `## Data flow`: `| Step | Hand | Writes | Reads | Class |` (with a vault)
      or `| Step | Writes | Reads | Class |` (without one)
    - `## Records`: `| Record | Born in | Reaches the Data Hub by |` (with a
      vault) or `| Record | Born in |` (without one)
    An SOP with no `## Records` table says nothing about records: the script
    says so and the full interview runs.

USAGE
    python3 sop_intake.py <note.md> [<note.md> ...]          # plain words
    python3 sop_intake.py <note.md> [...] --json             # for scripts

EXIT CODES
    0  read; the lists are printed
    1  a note has no `## Records` table (the full interview runs instead)
    2  a note could not be read

Standard library only. No network.
"""

import argparse
import json
import os
import re
import sys

INTAKE_VERSION = 1
DATA_HUB = "data hub"
EMPTY = ("", "-")
COPY_ROUTES = ("api", "auto-export", "manual-export", "unknown")
CLASSES = ("money", "outward", "approve")


# ---------------------------------------------------------------- reading
# Same reading rules as the SOP Builder's sopflow.py (the format's owner).
# dev/station6-accept.py checks the two readers agree on the demo SOP.

def split_frontmatter(text):
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
                if m:
                    meta[m.group(1)] = m.group(2).strip().strip('"').strip("'")
            return meta, text[end + 4:].lstrip("\n")
    return meta, text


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
    return any(cells) and all(re.match(r"^:?-{1,}:?$", c.replace(" ", "")) for c in cells if c)


def tables_in(lines):
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) \
                and lines[i + 1].lstrip().startswith("|") and is_separator(split_cells(lines[i + 1])):
            header = split_cells(lines[i])
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                cells = split_cells(lines[j])
                if any(c.strip() for c in cells):
                    rows.append(cells)
                j += 1
            yield header, rows
            i = j
        else:
            i += 1


def sections(body):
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
    m = re.match(r"^\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]$", (s or "").strip())
    return m.group(1).strip() if m else (s or "").strip()


def split_list(cell):
    if (cell or "").strip() in EMPTY:
        return []
    return [p.strip() for p in re.split(r"[,;，、]", cell) if p.strip() and p.strip() not in EMPTY]


def people(cell):
    return [strip_link(p) for p in split_list(cell)]


def read_steps(lines):
    for header, rows in tables_in(lines):
        h = [norm(c) for c in header]
        if len(h) >= 2 and h[0] == "#" and h[1] == "step":
            col = {n: i for i, n in enumerate(h)}
            steps = []
            for cells in rows:
                def get(k):
                    i = col.get(k)
                    return cells[i].strip() if i is not None and i < len(cells) else ""
                if not re.match(r"^\d+$", get("#")):
                    continue
                steps.append({"n": int(get("#")), "text": get("step"), "r": get("r"), "a": get("a"),
                              "c": get("c"), "i": get("i"), "done": get("done looks like")})
            return steps
    return None


def read_records(lines):
    for header, rows in tables_in(lines):
        h = [norm(c) for c in header]
        if not h or h[0] != "record":
            continue
        col = {n: i for i, n in enumerate(h)}
        route_col = next((i for k, i in col.items() if k.startswith("reaches the data hub")), None)
        out = []
        for cells in rows:
            name = cells[0].strip() if cells else ""
            if name in EMPTY:
                continue
            born_raw = cells[col["born in"]].strip() if "born in" in col and col["born in"] < len(cells) else ""
            route = cells[route_col].strip() if route_col is not None and route_col < len(cells) else None
            out.append({"name": name, "born_in": strip_link(born_raw), "born_raw": born_raw,
                        "born_is_link": born_raw.startswith("[["), "route": route})
        return out, route_col is not None
    return None, False


WRITE_RE = re.compile(r"^(creates|changes)\s+(.+?)(?:\s*\(([^)]*)\))?$")


def parse_write(item, known):
    """Read the way sopflow.py reads it: an aligned SOP may say where a write is
    made (`changes Invoice Table (paid) in [[SQL-Account]]`), split off only
    where the words before `in` name a record."""
    m = WRITE_RE.match(item)
    if m and norm(m.group(2)) in known:
        return m
    for cut in reversed(list(re.finditer(r"\s+in\s+", item))):
        lm = WRITE_RE.match(item[:cut.start()])
        if lm and item[cut.end():].strip() and norm(lm.group(2)) in known:
            return lm
    return m


def split_view(item):
    """`Invoice Table [Late]` reads the Late view of Invoice Table."""
    if item.endswith("]]"):
        return item
    m = re.match(r"^(.*[^\[\s])\s*\[([^\[\]]+)\]$", item)
    return m.group(1).strip() if m else item


def read_flow(lines, known=()):
    known = set(known)
    for header, rows in tables_in(lines):
        h = [norm(c) for c in header]
        if not h or h[0] != "step":
            continue
        col = {n: i for i, n in enumerate(h)}
        out = []
        for cells in rows:
            def get(k):
                i = col.get(k)
                return cells[i].strip() if i is not None and i < len(cells) else ""
            if not re.match(r"^\d+$", get("step")):
                continue
            writes = []
            for item in split_list(get("writes")):
                m = parse_write(item, known)
                if m:
                    writes.append({"verb": m.group(1), "record": m.group(2).strip(),
                                   "field": (m.group(3) or "").strip() or None})
            classes = [w for w in re.split(r"[+,·/\s]+", get("class")) if w in CLASSES]
            out.append({"n": int(get("step")), "hand": get("hand") or None, "writes": writes,
                        "reads": [split_view(r) for r in split_list(get("reads"))], "classes": classes})
        return out
    return []


class Note:
    def __init__(self, path):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.path = os.path.abspath(path)
        meta, body = split_frontmatter(text)
        m = re.search(r"^#\s+(.+?)\s*$", body, re.M)
        self.title = m.group(1).strip() if m else os.path.splitext(os.path.basename(path))[0]
        self.owner = strip_link(meta.get("owner", ""))
        secs = sections(body)
        before = read_steps(lines_outside(body, ("after",))) or []
        after = read_steps(secs["after"]) if "after" in secs else None
        self.steps = after if after is not None else before
        self.steps_are = "After" if after is not None else "Before"
        self.records, self.has_route = read_records(secs.get("records", []))
        self.flow = read_flow(secs.get("data flow", []), {norm(r["name"]) for r in (self.records or [])})
        tr = re.search(r"\*\*Trigger\*\*:\s*(.+)", body)
        fw = re.search(r"\*\*Finished when\*\*:\s*(.+)", body)
        self.trigger = tr.group(1).strip() if tr else ""
        self.finished = fw.group(1).strip() if fw else ""


# ---------------------------------------------------------------- working out

def role_of(rec, has_route):
    """Source (born in the Data Hub), Mirror (a copy coming in), Outside
    (stays where it is, route none), or Undecided (an SOP without a vault)."""
    if not has_route:
        return "Undecided"
    if norm(rec["born_in"]) == DATA_HUB:
        return "Source"
    if rec["route"] == "none":
        return "Outside"
    return "Mirror"


def intake(notes):
    records, order = {}, []
    for note in notes:
        for r in note.records or []:
            k = norm(r["name"])
            if k not in records:
                r = dict(r, role=role_of(r, note.has_route), note=note.title,
                         created_at=[], changed_at=[], read_at=[])
                records[k] = r
                order.append(k)
        for f in note.flow:
            step = next((s for s in note.steps if s["n"] == f["n"]), None)
            for w in f["writes"]:
                k = norm(w["record"])
                if k in records:
                    (records[k]["created_at"] if w["verb"] == "creates" else records[k]["changed_at"]).append(
                        {"note": note.title, "step": f["n"], "field": w["field"], "classes": f["classes"],
                         "a": strip_link(step["a"]) if step else "", "r": strip_link(step["r"]) if step else "",
                         "reads": f["reads"], "text": step["text"] if step else ""})
            for rd in f["reads"]:
                k = norm(rd)
                if k in records:
                    records[k]["read_at"].append({"note": note.title, "step": f["n"]})

    answered, open_q = [], []

    def ans(qid, topic, answer):
        answered.append({"id": qid, "topic": topic, "answer": answer})

    def ask(qid, question, why):
        open_q.append({"id": qid, "ask": question, "why": why})

    in_base = [records[k] for k in order if records[k]["role"] in ("Source", "Mirror", "Undecided")]

    # the spine: the first record created in the earliest step, most touched on a tie
    def first_step(r):
        steps = [c["step"] for c in r["created_at"]] or [999]
        return min(steps)
    spine = None
    if in_base:
        spine = sorted(in_base, key=lambda r: (first_step(r), -(len(r["created_at"]) + len(r["changed_at"]) + len(r["read_at"]))))[0]
        ans("unit", "the unit of work (the spine)",
            "one row per %s: created at step %s and touched by %d steps; one run of the SOP starts when %s"
            % (spine["name"], first_step(spine) if first_step(spine) != 999 else "?",
               len(spine["created_at"]) + len(spine["changed_at"]) + len(spine["read_at"]),
               notes[0].trigger or "its first step happens"))

    # lifecycle and people come straight off the step table
    for note in notes:
        if note.steps:
            ans("stages:%s" % note.title, "the stages, in order (%s steps of %s)" % (note.steps_are, note.title),
                " -> ".join("%d %s (%s)" % (s["n"], s["text"], strip_link(s["r"]) or "?") for s in note.steps))
            who = []
            for s in note.steps:
                for p in people(s["r"]) + people(s["a"]):
                    if p not in who:
                        who.append(p)
            ans("people:%s" % note.title, "who touches it (R and A of %s)" % note.title, ", ".join(who))

    # where each record is born, and which way it flows
    systems = []
    for k in order:
        r = records[k]
        if r["role"] in ("Mirror", "Outside") and r["born_is_link"] and r["born_in"] not in systems:
            systems.append(r["born_in"])
        if r["role"] == "Source":
            ans("home:%s" % r["name"], "where %s is born" % r["name"], "born in the Base (Data Hub); the Base gives it its number")
        elif r["role"] == "Mirror":
            route = r["route"]
            ans("home:%s" % r["name"], "where %s is born" % r["name"],
                "born in %s, which gives it its number; a copy flows into the Base, nobody edits it there" % r["born_in"])
            ans("route:%s" % r["name"], "how %s travels" % r["name"],
                "not known yet, ask the vendor" if route == "unknown" else route)
        elif r["role"] == "Outside":
            ans("home:%s" % r["name"], "where %s is born" % r["name"],
                "stays in %s and is never copied: no table (goes under Deliberately not built)" % r["born_in"])
        else:
            ans("lives:%s" % r["name"], "where %s will live" % r["name"], r["born_in"])
    if systems:
        ans("systems", "software already in use for this process", ", ".join(systems))

    # money in: a money step that writes a record
    money_writes = [(r["name"], c) for r in records.values() for c in r["created_at"] if "money" in c["classes"]]
    if money_writes:
        ans("money_in", "how money comes in",
            "; ".join("%s is created at step %d (%s)" % (n, c["step"], c["text"] or "money step") for n, c in money_writes))
    else:
        ask("money_in", "How does money come in for one %s: one price, milestones, monthly, per unit? And where is the invoice number issued?"
            % (spine["name"] if spine else "piece of work"), "the SOP writes no money record")

    # money out is never in an SOP of one process
    ask("money_out", "For one %s, do you pay anyone: suppliers, freelancers, ad platforms, nobody?"
        % (spine["name"] if spine else "piece of work"),
        "fast path question 3; this SOP records no cost")

    # every copy from other software
    for k in order:
        r = records[k]
        if r["role"] == "Undecided" and not norm(r["born_in"]) == DATA_HUB:
            ask("home_kind:%s" % r["name"],
                "%s lives in %s: is that software that gives %s its number, or a file you keep yourselves?"
                % (r["name"], r["born_in"], r["name"]),
                "an SOP made without a vault names the place, not whether it issues the number")
        if r["role"] != "Mirror":
            continue
        if r["created_at"]:
            c = r["created_at"][0]
            ans("data_owner:%s" % r["name"], "who answers for %s being right in %s" % (r["name"], r["born_in"]),
                "%s (A of step %d, where it is created)" % (c["a"] or notes[0].owner, c["step"]))
            ans("request_route:%s" % r["name"], "how a new %s is asked for" % r["name"],
                "step %d: %s" % (c["step"], c["text"]))
        else:
            ans("data_owner:%s" % r["name"], "who answers for %s being right in %s" % (r["name"], r["born_in"]),
                "%s (the SOP's owner; no step creates it)" % (notes[0].owner or "the owner"))
            ask("request_route:%s" % r["name"], "When the team needs a new %s, where do they ask for it?" % r["name"],
                "no step of the SOP creates it")
        ask("sync_owner:%s" % r["name"],
            "If copies of %s stopped arriving in the Base, who would notice and get it fixed?" % r["name"],
            "every copy needs a named person (Sync Owner), never 'the system'")
        ties = sorted({rd for c in r["created_at"] for rd in c["reads"]
                       if norm(rd) in records and records[norm(rd)]["role"] == "Source"})
        if ties:
            ask("match_key:%s" % r["name"],
                "When %s is made in %s, is there a field where the team could type the %s code it belongs to?"
                % (r["name"], r["born_in"], " / ".join(ties)),
                "step %d makes %s from %s, so each copy must be tied to its row here"
                % (r["created_at"][0]["step"], r["name"], ", ".join(ties)))

    # No record born in the Data Hub. A Data Hub of copies only is a
    # legitimate start; say so once and ask once whether one kind of record
    # should be born in Lark from now on. Never pushed; "no" is a whole answer.
    with_route = all(n.has_route for n in notes)
    if with_route and order and not any(records[k]["role"] == "Source" for k in order):
        made = [records[k] for k in order if records[k]["created_at"]]
        cand = sorted(made, key=first_step)[0] if made else None
        places = []
        for k in order:
            b = records[k]["born_in"]
            if b and b not in places:
                places.append(b)
        if cand:
            who = []
            for c in cand["created_at"]:
                if c["r"] and c["r"] not in who:
                    who.append(c["r"])
            extra = ("%s would enter each %s in Lark instead of %s (step %s)"
                     % (" and ".join(who) or "whoever makes it", cand["name"], cand["born_in"],
                        ", ".join(str(c["step"]) for c in cand["created_at"])))
        else:
            extra = "someone would enter it in Lark where today it is made elsewhere"
        ask("born_in_lark",
            "Nothing in this SOP is born in your Data Hub: every record starts in %s, so the Data Hub will hold "
            "copies only. That is a fine start: it is a board to read, and today there is nothing of your own in it "
            "to back up. Should one kind of record%s be born in Lark from now on? %s. If not, we build the copies "
            "and I will not raise it again."
            % (", ".join(places), " (%s, say)" % cand["name"] if cand else "", extra[0].upper() + extra[1:]),
            "Said once and asked once, before the design; never pushed. Say it in the owner's own language, "
            "meaning for meaning: this English fixes what it means, it is never read out as it stands, and nothing is "
            "added. A yes makes that record's table a Source table (born in the Data Hub) and changes the process, so "
            "the SOP is revised with it; a no is a whole answer and is never raised again")
        open_q.insert(0, open_q.pop())  # first: its answer changes which tables are Source

    # the numbers part
    seeds = []
    for note in notes:
        for f in note.flow:
            if not f["writes"] and f["reads"]:
                step = next((s for s in note.steps if s["n"] == f["n"]), None)
                seeds.append("step %d reads %s (%s)" % (f["n"], ", ".join(f["reads"]), step["text"] if step else ""))
    ask("metrics", "What number do you want to see on Monday morning?",
        "the numbers part; the tables fall out of these. Steps that only read records may be one: %s"
        % ("; ".join(seeds) if seeds else "none in the SOP"))
    mirrors = [records[k]["name"] for k in order if records[k]["role"] == "Mirror"]
    if mirrors:
        ask("freshness", "For each number that reads %s: when you look at it on Monday, how old may it be?"
            % " or ".join(mirrors), "copies are as old as their last arrival; asked once per such number")

    return {
        "intake_version": INTAKE_VERSION,
        "notes": [{"path": n.path, "title": n.title, "owner": n.owner, "steps_are": n.steps_are,
                   "with_vault": n.has_route} for n in notes],
        "spine": spine["name"] if spine else None,
        "records": [{"name": records[k]["name"], "born_in": records[k]["born_in"],
                     "route": records[k]["route"], "role": records[k]["role"],
                     "created_at": [c["step"] for c in records[k]["created_at"]],
                     "changed": [{"step": c["step"], "field": c["field"]} for c in records[k]["changed_at"]],
                     "read_at": [x["step"] for x in records[k]["read_at"]]} for k in order],
        "answered": answered,
        "open": open_q,
    }


def print_plain(out):
    p = print
    p("From the SOP: %s" % ", ".join(n["title"] for n in out["notes"]))
    p("")
    p("Already answered (say this back once; he cuts what is wrong; never ask it):")
    for a in out["answered"]:
        p("  - %s: %s" % (a["topic"], a["answer"]))
    p("")
    p("Still to ask (in this order, one question per turn):")
    for i, q in enumerate(out["open"], 1):
        p("  %d. %s" % (i, q["ask"]))
        p("     (%s)" % q["why"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Say what an SOP already answered for the Base design interview.")
    ap.add_argument("notes", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    notes = []
    for path in args.notes:
        try:
            notes.append(Note(path))
        except (OSError, UnicodeDecodeError) as exc:
            print("cannot read %s: %s" % (path, exc), file=sys.stderr)
            return 2
    bare = [n.title for n in notes if n.records is None]
    if bare:
        print("no `## Records` table in: %s. This SOP says nothing about records; run the full interview."
              % ", ".join(bare), file=sys.stderr)
        return 1
    out = intake(notes)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print_plain(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
