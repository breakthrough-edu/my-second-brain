#!/usr/bin/env python3
"""
decisions.py: list the decisions a vault holds, on demand.

WHAT IT IS
    The doctrine says the ACTIVE decisions, filtered by lane, are the rulebook
    a session reads before it works in that lane. This prints that list: one
    line per decision note in `02_Command-Base/Decisions/`, grouped by lane,
    newest first.

READ-ONLY, AND IT KEEPS NOTHING
    It opens decision notes for reading and prints. It writes no index, no
    cache and no file of any kind, in the vault or anywhere else. The list is
    derived from the notes every time it is asked for, so it cannot go stale.

USAGE
    python3 decisions.py /path/to/vault
    python3 decisions.py /path/to/vault --lane build
    python3 decisions.py /path/to/vault --status all --since 2026-01-01
    python3 decisions.py /path/to/vault --project Storefront --json

    --lane LANE      only this lane (matched without regard to case)
    --status STATUS  active (the default), superseded, closed, or all
    --since DATE     only decisions dated YYYY-MM-DD or later
    --project TEXT   only decisions whose `project` value contains TEXT
    --json           the same list as JSON

    A note whose frontmatter is missing or cannot be read as a decision is
    never dropped and never stops the run: it is listed at the end under its
    own heading, with the reason. The filters do not hide those notes.

    Exit 0 on success. Exit 2 when the vault or its Decisions folder is not
    there, with a plain sentence saying which.

Python 3 standard library only. The frontmatter reader is checkup.py's, which
lives beside this file.
"""

import argparse
import json
import os
import re
import sys

# "Writes nothing" includes the interpreter's own bytecode cache: importing
# the sibling module must not leave a __pycache__ beside the installed skill.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checkup import parse_frontmatter, parse_date  # noqa: E402

DECISIONS_DIR = os.path.join("02_Command-Base", "Decisions")
STATUSES = ("active", "superseded", "closed")
NO_LANE = "(no lane)"
TITLE_MAX = 100

_FM_DELIM = re.compile(r"^---\s*$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_H1 = re.compile(r"^#\s+(\S.*)$")
_DECIDED = re.compile(r"^\*\*Decided:\*\*\s*(.*)$")


def _split(text):
    """(has_closed_frontmatter, body_lines)."""
    lines = text.splitlines()
    if not lines or not _FM_DELIM.match(lines[0]):
        return False, lines
    for i in range(1, len(lines)):
        if _FM_DELIM.match(lines[i]):
            return True, lines[i + 1:]
    return False, lines


def _trim(s, limit=TITLE_MAX):
    s = " ".join(s.split())
    if len(s) <= limit:
        return s
    return s[:limit - 3].rstrip() + "..."


def title_of(body_lines, filename):
    """The first `# ` heading; else the first `**Decided:**` line, trimmed;
    else the filename without its extension. Fenced code is not a heading."""
    decided = None
    fence = None
    for ln in body_lines:
        stripped = ln.lstrip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
            continue
        m = _H1.match(ln)
        if m:
            return _trim(m.group(1).strip().rstrip("#").strip() or filename[:-3])
        if decided is None:
            m = _DECIDED.match(ln.strip())
            if m and m.group(1).strip():
                decided = _trim(m.group(1).strip())
    return decided or filename[:-3]


def _scalar(v):
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v or "").strip()


def read_decision(path, rel):
    """Return (record, None) for a readable decision, (None, reason) for a note
    that is not one."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as e:
        return None, "could not be read (%s)" % e.__class__.__name__
    if text.startswith("\ufeff"):  # a byte order mark must not hide the frontmatter
        text = text[1:]
    closed, body = _split(text)
    if not closed:
        return None, "no frontmatter block (it must open and close with ---)"
    fm = parse_frontmatter(text)
    cb = _scalar(fm.get("cb")).lower()
    if cb != "decision":
        return None, ("`cb` is `%s`, not `decision`" % cb) if cb else "no `cb: decision` key"
    status = _scalar(fm.get("status")).lower()
    if status not in STATUSES:
        return None, (("`status` is `%s`; it must be one of %s" % (status, ", ".join(STATUSES)))
                      if status else "no `status` key")
    raw_date = _scalar(fm.get("date"))
    date = parse_date(raw_date) if _ISO_DATE.match(raw_date[:10]) else None
    if date is None:
        return None, ("`date` is `%s`, not a YYYY-MM-DD date" % raw_date) if raw_date else "no `date` key"
    name = os.path.basename(rel)
    return {
        "date": date.isoformat(),
        "title": title_of(body, name),
        "file": name,
        "path": rel.replace(os.sep, "/"),
        "status": status,
        "lane": _scalar(fm.get("lane")).lower() or NO_LANE,
        "domain": _scalar(fm.get("domain")),
        "project": _scalar(fm.get("project")),
        "supersedes": _scalar(fm.get("supersedes")),
    }, None


def collect(vault):
    """Every note under the Decisions folder, read once. Returns
    (decisions, unreadable). A `_*-Guide.md` is the folder's manual, not a
    decision, and is left out of both."""
    base = os.path.join(vault, DECISIONS_DIR)
    decisions, unreadable = [], []
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for f in sorted(files):
            if not f.endswith(".md") or f.startswith("."):
                continue
            if f.startswith("_") and f.endswith("-Guide.md"):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, vault)
            rec, reason = read_decision(full, rel)
            if rec is None:
                unreadable.append({"file": f, "path": rel.replace(os.sep, "/"), "reason": reason})
            else:
                decisions.append(rec)
    return decisions, unreadable


def select(decisions, lane=None, status="active", since=None, project=None):
    out = []
    for d in decisions:
        if status != "all" and d["status"] != status:
            continue
        if lane and d["lane"] != lane.strip().lower():
            continue
        if since and d["date"] < since:
            continue
        if project and project.lower() not in d["project"].lower():
            continue
        out.append(d)
    return out


def group_by_lane(decisions):
    """[(lane, [decisions newest first])], lanes sorted, no-lane last."""
    lanes = {}
    for d in decisions:
        lanes.setdefault(d["lane"], []).append(d)
    ordered = []
    for lane in sorted(lanes, key=lambda x: (x == NO_LANE, x)):
        rows = sorted(lanes[lane], key=lambda d: d["file"])
        rows.sort(key=lambda d: d["date"], reverse=True)
        ordered.append((lane, rows))
    return ordered


def print_text(vault, args, groups, total, unreadable):
    filters = ["status %s" % args.status]
    if args.lane:
        filters.append("lane %s" % args.lane.lower())
    if args.since:
        filters.append("since %s" % args.since)
    if args.project:
        filters.append("project contains \"%s\"" % args.project)
    print("Decisions: %d (%s)" % (total, ", ".join(filters)))
    print("Vault: %s" % vault)
    show_status = args.status == "all"
    for lane, rows in groups:
        print("\n%s (%d)" % (lane, len(rows)))
        for d in rows:
            tag = ("  [%s]" % d["status"]) if show_status else ""
            print("  %s  %s  (%s)%s" % (d["date"], d["title"], d["file"], tag))
    if not groups:
        print("\nNo decision matches.")
    if unreadable:
        print("\nNot readable as a decision (%d)" % len(unreadable))
        for u in unreadable:
            print("  %s: %s" % (u["path"], u["reason"]))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="List a vault's decisions, grouped by lane, newest first. "
                    "Prints only; writes nothing.")
    ap.add_argument("vault", help="path to the vault root")
    ap.add_argument("--lane", help="only this lane")
    ap.add_argument("--status", default="active", choices=STATUSES + ("all",),
                    help="active (default), superseded, closed, or all")
    ap.add_argument("--since", metavar="YYYY-MM-DD", help="only decisions dated on or after this day")
    ap.add_argument("--project", metavar="TEXT", help="only decisions whose project contains TEXT")
    ap.add_argument("--json", action="store_true", help="emit the list as JSON")
    args = ap.parse_args(argv)

    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if args.since:
        if not _ISO_DATE.match(args.since) or parse_date(args.since) is None:
            ap.error("--since takes a date written YYYY-MM-DD, for example 2026-01-31")

    vault = os.path.abspath(os.path.expanduser(args.vault))
    if not os.path.isdir(vault):
        sys.stderr.write("decisions: there is no vault folder at %s\n" % vault)
        return 2
    if not os.path.isdir(os.path.join(vault, DECISIONS_DIR)):
        sys.stderr.write("decisions: this vault has no %s folder, so there are no "
                         "decisions to list: %s\n"
                         % (DECISIONS_DIR.replace(os.sep, "/"), vault))
        return 2

    decisions, unreadable = collect(vault)
    chosen = select(decisions, args.lane, args.status, args.since, args.project)
    groups = group_by_lane(chosen)

    if args.json:
        print(json.dumps({
            "vault": vault,
            "filters": {"status": args.status, "lane": args.lane,
                        "since": args.since, "project": args.project},
            "total": len(chosen),
            "lanes": [{"lane": lane, "count": len(rows), "decisions": rows}
                      for lane, rows in groups],
            "unreadable": unreadable,
        }, ensure_ascii=False, indent=2))
    else:
        print_text(vault, args, groups, len(chosen), unreadable)
    return 0


if __name__ == "__main__":
    sys.exit(main())
