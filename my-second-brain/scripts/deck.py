#!/usr/bin/env python3
"""
deck.py: the Command Deck generator.

WHAT IT IS
    Two subcommands over one vault:

      build   read the vault, render 02_Command-Base/Command-Deck.html
      doctor  read the vault, print the dark-cell case notes and fix nothing

    The deck is a GENERATED file. It holds zero hand-written state, every
    rebuild rewrites the whole thing, and nothing on the page is authoritative
    about anything: the vault is. That is the entire reason it may be
    overwritten without asking, and the reason a drag on the deck produces a
    proposal rather than a write.

READ-ONLY ON THE VAULT, ALWAYS
    The one file this script writes is the deck itself, and it writes it
    ATOMICALLY: a temp file beside the target, then os.replace. A failed or
    half-finished run therefore leaves the PREVIOUS deck intact and honest,
    still carrying its own generation stamp, rather than a truncated page that
    looks current. Nothing else in the vault is ever touched, moved, renamed,
    or deleted. `doctor` writes nothing at all.

ZERO CONFIG FILE, ON PURPOSE
    There is no deck config to keep in sync with the vault, because the vault
    IS the config and it is re-derived on every run:

      wings    top-level folders (`03_Personal-Wing/`, `*-Business-Wing/`)
      lanes    the subfolders of a wing's `02_Work/`, ordered by doctrine
      brands   the `<Brand>-Brand-Assets/` folders under `01_Assets/`

    A stored copy of any of those is a second thing to keep true, and the day
    it disagrees with the folders the deck starts lying quietly.

SHARED READING LAYER, NOT A SECOND DIALECT
    Frontmatter parsing and the markdown walk come from `checkup.py` by import,
    never re-implemented here. Two hand-rolled parsers over the same files are
    two dialects that grow their own bugs and eventually give two answers about
    one note. `checkup.py` judges whether a note is LEGAL; this file only asks
    whether it is FED. Those are different questions, which is why they are two
    commands, and the shared layer is where they must not differ.

    ⛔ Consequence worth stating: every key a DARK CELL is about is an OPTIONAL
    key in doctrine section 8 (`due`, `started`, `stage`, `priority`,
    `depends_on`, `hide_on_deck`, `milestone` on a Brief; `start`, `due`, `waiting_on` on a
    task). The deck also reads required keys to know what a note IS (`cb:`,
    `status:`, and on a decision `date:` and `lane:`), and a note missing one of
    those is the checker's business, not this file's.
    A project with none of them is perfectly legal, so the checker will never
    mention it and the frontmatter guard will never stop it. It is simply a dark
    row on the deck. `doctor` exists because that failure is in no other
    enforcement's jurisdiction, and it reports rather than repairs: the fix is a
    key in the owner's own file, which is the owner's call and the session's
    hands.

FAIL-SOFT IS THE CALLER'S CONTRACT
    This runs at the start of a session, so it must never be the thing that
    stops a morning brief. Exit codes: 0 built (or doctored), 2 could not run at
    all (no vault, no template). Any single unreadable note is counted and
    skipped, never fatal.

PYTHON ONLY, NO THIRD-PARTY IMPORTS
    Standard library only, so a machine with python3 can always run it. Unlike
    the schema reader this file does not need PyYAML: it reads a handful of
    scalar frontmatter keys, and `checkup.parse_frontmatter` already covers
    exactly that surface.

    ⭐ One question is still put to the schema reader, and only when it can
    answer: which task statuses this vault's own section 8 lists. The deck knows
    which statuses it can DRAW; whether a status it cannot draw is legal is the
    vault's ruling, and no list of legal values is kept in this file. With no
    PyYAML, or a section 8 that will not parse, the deck still builds, judges a
    status against the ones it can draw, and `doctor` says the law went unread.
"""

import argparse
import datetime as _dt
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

try:
    from checkup import parse_frontmatter, iter_markdown_files, parse_date
except ImportError as exc:  # pragma: no cover - packaging accident, not a vault state
    sys.stderr.write(
        "deck.py could not import its reading layer from checkup.py (%s).\n"
        "Both files ship in the same scripts/ folder; a copy that separated them "
        "is the bug, not the vault.\n" % exc
    )
    sys.exit(2)


# The section 8 reader. Optional here, unlike in checkup.py: see the docstring.
try:
    import doctrine_schema
except ImportError:  # the payload was split up; the deck still builds without it
    doctrine_schema = None


TEMPLATE_NAME = "deck-template.html"
DECK_RELPATH = os.path.join("02_Command-Base", "Command-Deck.html")
META_DIR = "99_Meta"
PROGRESS = "bootstrap-progress.md"

# Doctrine section 1 states the lane ladder, and it is CLOSED: every project
# lives in exactly one of these four. This list is therefore the whole set, not
# just a reading order. ⛔ A fifth lane folder is not shipped quietly at the end:
# the display layer does not get to widen a rule the doctrine wrote, and a lane
# the deck has no name, no question line and no colour for would draw as a hole.
# `doctor` names the folder instead, which is what `doctor` is for.
LANE_ORDER = ["Deliver", "Grow", "Run", "Build"]

# Skipped for the same reason checkup skips them: templates are shapes, not
# records, and archive is retired. `99_Meta/Templates` in particular would
# otherwise put a `{{DATE}}` brief on the deck as a real project.
# `99_Meta/Skills` is neither a shape nor retired, and belongs here for the
# third reason the checker states at its `scan_skip_dirs`: a generated skill
# package carries a skill's own frontmatter, not a doctrine family, so the deck
# has nothing true to draw from one. ⛔ The reason is written once, there.
SKIP_DIRS = ["98_Archive", os.path.join("99_Meta", "Skills"),
             os.path.join("99_Meta", "Templates"),
             os.path.join("99_Meta", "memory-archive")]

PULSE_DAYS = 56  # eight weeks, the width of the sparkline in the template
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def _read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def _fm_looks_broken(text):
    """True when a file opens a frontmatter block and never closes it.

    This is the one YAML failure the shared parser cannot report by itself: it
    returns {} both for "no frontmatter" and for "frontmatter that never ended",
    and only the second is a broken file. To the deck a broken file does not
    exist, which is the hardest kind of absence for an owner to notice on their
    own, so doctor names them.
    """
    if not text:
        return False
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return False
    for ln in lines[1:]:
        if ln.strip() == "---":
            return False
    return True


def _slug(name):
    return re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").lower()


def _int_or_none(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def _truthy(v):
    return str(v).strip().lower() in ("true", "yes", "1")


def _listify(v):
    if v in (None, ""):
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [p.strip() for p in str(v).split(",") if p.strip()]


def _link_target(raw):
    """`[[_Acme-Rebrand-Brief]]` or `Acme Rebrand` -> a comparable key."""
    raw = str(raw).strip().strip("'\"")
    m = WIKILINK_RE.search(raw)
    if m:
        raw = m.group(1)
    raw = raw.strip().lstrip("_")
    raw = re.sub(r"-Brief$", "", raw, flags=re.IGNORECASE)
    return _slug(raw)


def _title_from(text, fallback):
    if text:
        for ln in text.splitlines():
            if ln.startswith("# "):
                return ln[2:].strip()
    return fallback


def _body_lines(text):
    """The note's lines with any frontmatter block removed."""
    lines = text.splitlines() if text else []
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[i + 1:]
        return []          # never closed: there is no body to speak of
    return lines


def _first_body_line(text, fallback):
    if not text:
        return fallback
    lines = text.splitlines()
    i = 0
    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() != "---":
            i += 1
        i += 1
    while i < len(lines):
        ln = lines[i].strip()
        if ln and not ln.startswith("<!--") and not ln.startswith("#"):
            return ln.lstrip("-* ").strip()
        if ln.startswith("# "):
            return ln[2:].strip()
        i += 1
    return fallback


def _pretty(name):
    return name.replace("-", " ").replace("_", " ").strip()


# --------------------------------------------------------------------------
# Vault shape (all derived, nothing stored)
# --------------------------------------------------------------------------

class VaultShape(object):
    __slots__ = ("root", "personal_wing", "business_wings", "brands", "lanes",
                 "extra_lanes", "business_name", "business_slug")

    def __init__(self):
        self.root = None
        self.personal_wing = None
        self.business_wings = []
        self.brands = []
        self.lanes = []
        self.extra_lanes = []
        self.business_name = ""
        self.business_slug = ""


def read_shape(vault):
    shape = VaultShape()
    shape.root = vault

    for entry in sorted(os.listdir(vault)):
        full = os.path.join(vault, entry)
        if not os.path.isdir(full):
            continue
        if entry.endswith("_Personal-Wing") or entry == "03_Personal-Wing":
            shape.personal_wing = entry
        elif entry.endswith("-Business-Wing"):
            shape.business_wings.append(entry)

    lanes = []
    for wing in shape.business_wings:
        work = os.path.join(vault, wing, "02_Work")
        if os.path.isdir(work):
            for lane in sorted(os.listdir(work)):
                if os.path.isdir(os.path.join(work, lane)) and lane not in lanes:
                    lanes.append(lane)
        assets = os.path.join(vault, wing, "01_Assets")
        if os.path.isdir(assets):
            for room in sorted(os.listdir(assets)):
                if room.endswith("-Brand-Assets") and os.path.isdir(os.path.join(assets, room)):
                    brand = room[: -len("-Brand-Assets")]
                    if brand not in shape.brands:
                        shape.brands.append(brand)
    shape.lanes = [l for l in LANE_ORDER if l in lanes]
    # ⛔ Not appended to shape.lanes: doctrine section 1 closes the ladder at
    # four. Kept so `doctor` can name the folder rather than the deck drawing a
    # lane it has no name for.
    shape.extra_lanes = [l for l in lanes if l not in LANE_ORDER]

    progress = os.path.join(vault, META_DIR, PROGRESS)
    fm = parse_frontmatter(_read(progress) or "")
    shape.business_name = str(fm.get("business_name", "")).strip()
    shape.business_slug = str(fm.get("business_tag", "")).strip()
    if not shape.business_name and shape.business_wings:
        w = shape.business_wings[0]
        shape.business_name = _pretty(re.sub(r"^\d+_", "", w).replace("-Business-Wing", ""))
    return shape


# --------------------------------------------------------------------------
# Scan
# --------------------------------------------------------------------------

class Scan(object):
    def __init__(self):
        self.projects = []
        self.decisions = []
        self.renewals = []
        self.pulse = {"touched": 0, "days": [], "top": [], "silent": []}
        self.scanned = 0
        self.unreadable = []      # (relpath, why): frontmatter that will not parse
        self.off_list = []        # (relpath, why): a task status section 8 does not allow
        self.undrawn = {}         # status -> count: allowed by section 8, no column here
        self.task_law = None      # section 8's task status list, or None (see below)
        self.task_law_unread = None   # why section 8 could not be asked, or None
        self.notes = []           # doctor observations, (kind, subject, detail)


def _project_dirs(vault, shape):
    """Yield (wing_kind, lane_or_None, project_dir) for every project folder.

    A project folder is any folder directly under `Personal-Projects/` or under
    one lane of a business wing's `02_Work/`. Doctrine section 1: lanes hold
    projects, never loose materials.
    """
    if shape.personal_wing:
        pp = os.path.join(vault, shape.personal_wing, "Personal-Projects")
        if os.path.isdir(pp):
            for name in sorted(os.listdir(pp)):
                full = os.path.join(pp, name)
                if os.path.isdir(full) and not name.startswith("."):
                    yield ("personal", None, full)
    for wing in shape.business_wings:
        work = os.path.join(vault, wing, "02_Work")
        if not os.path.isdir(work):
            continue
        for lane in sorted(os.listdir(work)):
            lane_dir = os.path.join(work, lane)
            if not os.path.isdir(lane_dir):
                continue
            for name in sorted(os.listdir(lane_dir)):
                full = os.path.join(lane_dir, name)
                if os.path.isdir(full) and not name.startswith("."):
                    yield ("business", lane, full)


def _find_brief(project_dir):
    base = os.path.basename(project_dir)
    exact = os.path.join(project_dir, "_%s-Brief.md" % base)
    if os.path.isfile(exact):
        return exact
    for name in sorted(os.listdir(project_dir)):
        if name.startswith("_") and name.endswith("-Brief.md"):
            return os.path.join(project_dir, name)
    return None


# The statuses the template can draw (its ST table). ⛔ This is NOT the list of
# legal statuses: that list is section 8 of the vault's own doctrine, read live
# by `_read_task_law`, and a vault may list a value the deck has no column for.
# `cancelled` is drawable, beside `done` and hidden with it unless Show done, so
# a vault whose section 8 lists it sees those tasks and counts them; a vault
# whose section 8 does not list it still gets the task reported, not drawn.
TASK_STATUSES = ("not-started", "in-progress", "waiting", "blocked", "done", "cancelled")
TASK_MARKER = "cb: task"

# A meeting record, named the way meeting summaries are named and linked from a
# task's body: `[[YYYY-MM-DD-<slug>-meeting-summary]]`. Read from the BODY, never
# from a frontmatter key: the link is already written once, so the deck derives
# the card's meetings from it rather than asking for a second copy (link once,
# derive the rest). A task body that links no meeting simply has none.
MEETING_LINK_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-.+-meeting-summary$")
# A dated progress line in a task body: a line that opens with a date, after
# any quote, bullet or bold markup. A date later in the line does not count.
DATED_LINE_RE = re.compile(r"^[\s>*\-•]*\**\s*(\d{4}-\d{2}-\d{2})")
LEADING_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[\s:·\-]*")
MD_NOISE_RE = re.compile(r"[*`>]+|\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]")
MEETING_PAREN_RE = re.compile(
    r"\s*\(\s*\[\[\d{4}-\d{2}-\d{2}-[^\]]*meeting-summary[^\]]*\]\]\s*\)")


def _task_meetings(body_lines):
    """Every meeting the task body links, one entry per meeting, newest first."""
    seen = {}
    for ln in body_lines:
        for m in WIKILINK_RE.finditer(ln):
            target = m.group(1).strip()
            mm = MEETING_LINK_RE.match(target)
            if mm and target not in seen:
                seen[target] = {"date": mm.group(1), "slug": target}
    return sorted(seen.values(), key=lambda d: (d["date"], d["slug"]), reverse=True)


def _task_last_note(body_lines, limit=170):
    """The newest dated line in the body, markup stripped and shortened.

    This is what a card shows as its latest note. The body is the task's own
    history already, so nothing new is asked of the owner: a reason staged on
    the deck and applied by the assistant is appended as a dated line, and it
    is this line on the next rebuild.
    """
    best = None
    for ln in body_lines:
        m = DATED_LINE_RE.match(ln)
        if not m:
            continue
        if best is None or m.group(1) > best[0]:
            # The meeting itself is shown as a chip, so drop a bracketed meeting
            # link from the sentence rather than print the slug.
            clean = MEETING_PAREN_RE.sub("", ln)
            text = MD_NOISE_RE.sub(lambda k: k.group(1) or "", clean).strip(" -•:·")
            # The card prints the date beside the sentence, so it is not repeated.
            text = LEADING_DATE_RE.sub("", text, count=1)
            best = (m.group(1), text)
    if best is None:
        return None
    text = best[1]
    if len(text) > limit:
        text = text[:limit - 1].rstrip() + "…"
    return {"date": best[0], "text": text}


def _vault_rel(path, vault):
    """A vault-relative path with forward slashes, the form a pasted edit names."""
    return os.path.relpath(path, vault).replace(os.sep, "/")


def _read_task_law(scan, vault):
    """Ask the vault's own section 8 which task statuses it lists.

    Leaves `scan.task_law` as that closed list, or None when section 8 was read
    and closes no list on a task's status (every value is then the owner's to
    use). When the law cannot be read at all, `scan.task_law_unread` says why
    and the deck falls back to the statuses it can draw. Never fatal.
    """
    if doctrine_schema is None:
        scan.task_law_unread = "the section 8 reader (doctrine_schema.py) is not beside deck.py"
        return
    try:
        schema = doctrine_schema.load_schema(vault, meta_dir=META_DIR)
    except doctrine_schema.SchemaUnavailable:
        scan.task_law_unread = "PyYAML could not be loaded for this python3 (neither installed nor the shipped copy)"
        return
    except doctrine_schema.SchemaError as exc:
        scan.task_law_unread = str(exc)
        return
    spec = schema.by_marker.get(TASK_MARKER)
    listed = spec.enums.get("status") if spec is not None else None
    scan.task_law = tuple(str(v) for v in listed) if listed else None


def _read_tasks(scan, project_dir, vault):
    tasks = []
    tdir = os.path.join(project_dir, "Tasks")
    if not os.path.isdir(tdir):
        return tasks
    for name in sorted(os.listdir(tdir)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(tdir, name)
        text = _read(path)
        scan.scanned += 1
        rel = os.path.relpath(path, vault)
        if _fm_looks_broken(text):
            scan.unreadable.append((rel, "frontmatter block never closes"))
            continue
        fm = parse_frontmatter(text or "")
        if str(fm.get("cb", "")).strip() != "task":
            continue
        status = str(fm.get("status", "")).strip() or "not-started"
        # A status with no column used to crash every view the template draws it
        # in (ST[status] is undefined), so it never reaches the page. Whether it
        # is also a mistake is section 8's ruling, not this file's: a value the
        # vault's law lists stays off the board quietly, and only a value the
        # law does not list is reported.
        if status not in TASK_STATUSES:
            if scan.task_law_unread:
                scan.off_list.append((rel, "status: %s has no column on the deck (%s), and "
                                           "section 8 could not be read to say whether this "
                                           "vault lists it" % (status, ", ".join(TASK_STATUSES))))
            elif scan.task_law is None or status in scan.task_law:
                scan.undrawn[status] = scan.undrawn.get(status, 0) + 1
            else:
                scan.off_list.append((rel, "status: %s is not on the task list section 8 "
                                           "declares (%s)" % (status, ", ".join(scan.task_law))))
            continue
        # The deck can draw `cancelled`, and a vault's section 8 may not list it.
        # Drawing it there would put an illegal value on the board as if it were
        # fine, so the law, when it was read, still decides. Only `cancelled` is
        # judged this way: the five original columns behave exactly as before.
        if (status == "cancelled" and not scan.task_law_unread
                and scan.task_law is not None and status not in scan.task_law):
            scan.off_list.append((rel, "status: %s is not on the task list section 8 "
                                       "declares (%s)" % (status, ", ".join(scan.task_law))))
            continue
        body = _body_lines(text)
        tasks.append({
            "id": "t-" + _slug(rel),
            "title": _title_from(text, _first_body_line(text, _pretty(name[:-3]))),
            "status": status,
            "start": str(fm.get("start", "")).strip() or None,
            "due": str(fm.get("due", "")).strip() or None,
            "waiting_on": str(fm.get("waiting_on", "")).strip() or None,
            "priority": _int_or_none(fm.get("priority")),
            # The note's real vault-relative path reaches the page, so a staged
            # edit names the file that exists. A path rebuilt from the title
            # names a file that often does not.
            "file": _vault_rel(path, vault),
            # Both derived from the body (see MEETING_LINK_RE, _task_last_note).
            "meetings": _task_meetings(body),
            "last": _task_last_note(body),
            "_path": rel,
        })
    return tasks


def scan_vault(vault, shape):
    scan = Scan()
    _read_task_law(scan, vault)

    # ---- projects -------------------------------------------------------
    for kind, lane, pdir in _project_dirs(vault, shape):
        name = _pretty(os.path.basename(pdir))
        brief = _find_brief(pdir)
        rel_dir = os.path.relpath(pdir, vault)
        fm = {}
        brief_broken = False
        if brief:
            text = _read(brief)
            scan.scanned += 1
            if _fm_looks_broken(text):
                brief_broken = True
                scan.unreadable.append((os.path.relpath(brief, vault),
                                        "frontmatter block never closes"))
                # The project still ships onto the deck, with every key at its
                # default. A project that silently vanished would be the one
                # failure an owner could never spot from the page itself.
                name = _title_from(text, name)
            else:
                fm = parse_frontmatter(text or "")
                name = _title_from(text, name)
        else:
            scan.notes.append(("no-brief", rel_dir,
                               "folder sits in a lane with no _<Project>-Brief.md, "
                               "so the deck cannot see it as a project at all"))
            continue

        tasks = _read_tasks(scan, pdir, vault)
        proj = {
            "id": "p-" + _slug(rel_dir),
            "name": name,
            "wing": kind,
            "lane": lane.lower() if lane else None,
            "brand": str(fm.get("brand", "")).strip() or None,
            "status": str(fm.get("status", "")).strip() or "active",
            "stage": str(fm.get("stage", "")).strip() or None,
            "started": str(fm.get("started", "")).strip() or None,
            "due": str(fm.get("due", "")).strip() or None,
            "priority": _int_or_none(fm.get("priority")),
            # A Brief may carry renew_by. It then belongs to What expires rather
            # than to Countdown, and the template routes it there.
            "renew_by": str(fm.get("renew_by", "")).strip() or None,
            "depends_on": [_link_target(x) for x in _listify(fm.get("depends_on"))],
            "hide_on_deck": _truthy(fm.get("hide_on_deck")),
            # A declared override beside the derived shape rule. `milestone: true`
            # makes the project a swimlane diamond and puts it in Countdown even
            # when it also carries `started`; the template draws the diamond on
            # `started` (falling back to `due`) and shows the started-due span in
            # the pill. A project with `due` and no `started` is still a milestone
            # on its own, with no flag, so this only adds a path, it removes none.
            "milestone": _truthy(fm.get("milestone")),
            "tasks": tasks,
            # The Brief's real path and the project folder, for the edits a drag
            # stages on a project (dates, stage, depends_on).
            "file": _vault_rel(brief, vault),
            "dir": _vault_rel(pdir, vault),
            "_path": os.path.relpath(brief, vault),
            "_key": _slug(os.path.basename(pdir)),
            "_broken": brief_broken,
        }
        scan.projects.append(proj)

    # depends_on carries names or brief links; the template wants ids.
    by_key = {}
    for p in scan.projects:
        by_key[p["_key"]] = p["id"]
        by_key[_slug(p["name"])] = p["id"]
    for p in scan.projects:
        resolved, missing = [], []
        for dep in p["depends_on"]:
            if dep in by_key and by_key[dep] != p["id"]:
                resolved.append(by_key[dep])
            else:
                missing.append(dep)
        p["depends_on"] = resolved
        if missing:
            scan.notes.append(("dep-unresolved", p["_path"],
                               "depends_on names nothing the deck can find: %s"
                               % ", ".join(missing)))

    # ---- decisions ------------------------------------------------------
    dec_dir = os.path.join(vault, "02_Command-Base", "Decisions")
    if os.path.isdir(dec_dir):
        for name in sorted(os.listdir(dec_dir)):
            if not name.endswith(".md"):
                continue
            path = os.path.join(dec_dir, name)
            text = _read(path)
            scan.scanned += 1
            rel = os.path.relpath(path, vault)
            if _fm_looks_broken(text):
                scan.unreadable.append((rel, "frontmatter block never closes"))
                continue
            fm = parse_frontmatter(text or "")
            if str(fm.get("cb", "")).strip() != "decision":
                continue
            scan.decisions.append({
                "date": str(fm.get("date", "")).strip(),
                "title": _title_from(text, _pretty(name[:-3])),
                "lane": str(fm.get("lane", "")).strip() or "",
                "domain": str(fm.get("domain", "")).strip() or "",
                "status": str(fm.get("status", "")).strip() or "active",
                "supersedes": str(fm.get("supersedes", "")).strip() or None,
                "_path": rel,
            })

    # ---- renewals (any family that carries renew_by) --------------------
    for path in iter_markdown_files(vault, SKIP_DIRS):
        text = _read(path)
        rel = os.path.relpath(path, vault)
        if _fm_looks_broken(text):
            if not any(r == rel for r, _ in scan.unreadable):
                scan.unreadable.append((rel, "frontmatter block never closes"))
            continue
        fm = parse_frontmatter(text or "")
        renew = str(fm.get("renew_by", "")).strip()
        if not renew:
            continue
        parts = rel.split(os.sep)
        room = parts[-2] if len(parts) >= 2 else ""
        wing = "personal"
        if parts and parts[0].endswith("-Business-Wing"):
            wing = "business"
        scan.renewals.append({
            "name": _title_from(text, _pretty(os.path.basename(path)[:-3])),
            "room": room,
            "wing": wing,
            "renew_by": renew,
            "_path": rel,
        })

    # ---- pulse (01_Daily backlinks) -------------------------------------
    scan.pulse = _read_pulse(vault, scan)
    return scan


def _read_pulse(vault, scan):
    today = _dt.date.today()
    days = [0] * PULSE_DAYS
    mentions = {}
    last_seen = {}
    daily = os.path.join(vault, "01_Daily")
    if os.path.isdir(daily):
        for name in sorted(os.listdir(daily)):
            if not name.endswith(".md"):
                continue
            d = parse_date(name[:-3])
            if not d:
                continue
            offset = (today - d).days
            text = _read(os.path.join(vault, "01_Daily", name)) or ""
            scan.scanned += 1
            # Journal lines only: "- something" in the BODY. ⛔ The frontmatter
            # delimiters are `---`, which starts with a dash, so a naive dash
            # test scores every daily note two lines it does not have and the
            # whole sparkline reads high.
            lines = [l for l in _body_lines(text)
                     if re.match(r"^\s*[-*]\s+\S", l)]
            if 0 <= offset < PULSE_DAYS:
                days[PULSE_DAYS - 1 - offset] = len(lines)
            for m in WIKILINK_RE.finditer(text):
                target = m.group(1).strip()
                key = _link_target(target)
                kind = "brief" if "Brief" in target else "guide"
                mentions[key] = mentions.get(key, 0) + 1
                if key not in last_seen or d > last_seen[key]:
                    last_seen[key] = d
                mentions.setdefault("_kind:" + key, kind)

    names = {}
    for p in scan.projects:
        names[p["_key"]] = p["name"]
        names[_slug(p["name"])] = p["name"]

    top = []
    for key, n in sorted(((k, v) for k, v in mentions.items() if not k.startswith("_kind:")),
                         key=lambda kv: -kv[1])[:5]:
        top.append({"name": names.get(key, _pretty(key)),
                    "kind": mentions.get("_kind:" + key, "brief"), "n": n})

    week_ago = today - _dt.timedelta(days=7)
    touched = 0
    silent = []
    for p in scan.projects:
        if p["status"] == "done" or p["hide_on_deck"]:
            continue
        seen = last_seen.get(p["_key"]) or last_seen.get(_slug(p["name"]))
        if seen and seen >= week_ago:
            touched += 1
        elif seen:
            silent.append({"name": p["name"], "days": (today - seen).days})
        # ⛔ A project no daily note has EVER named has no "days since" to sort
        # or print by, so it is not in this list at all. That is why the panel's
        # label reads LAST MENTIONED and not "not mentioned": what this list
        # holds is projects with a date, just an old one.
    silent.sort(key=lambda s: -s["days"])
    return {"touched": touched, "days": days, "top": top, "silent": silent[:4]}


# --------------------------------------------------------------------------
# Payload for the template
# --------------------------------------------------------------------------

def _strip_private(obj):
    if isinstance(obj, dict):
        return {k: _strip_private(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [_strip_private(x) for x in obj]
    return obj


def build_payload(shape, scan, now):
    # ⛔ One wing reaches the page: its name in the title bar, and its folder as
    # the root of every file path the deck offers back. Doctrine section 8
    # pre-approves a second wing and the scan reads all of them, so this line
    # picks the first and `doctor` names the ones it did not pick.
    wing = shape.business_wings[0] if shape.business_wings else ""
    setup = {
        "business": {
            "name": shape.business_name or _pretty(wing) or "Second Brain",
            "slug": shape.business_slug,
            "wing": wing,
        },
        "brands": list(shape.brands),
        "lanes": [l.lower() for l in shape.lanes],
        "personalWing": shape.personal_wing or "",
        # The vault folder's name, which is what Obsidian calls the vault unless
        # the owner renamed it, so a meeting chip can offer an
        # `obsidian://open?vault=...&file=<note>` link.
        "vaultName": os.path.basename(os.path.normpath(shape.root)) if shape.root else "",
        # The task statuses the board offers as columns: every one it can draw,
        # `cancelled` only where this vault's section 8 lists it (the same rule
        # `_read_tasks` applies), so a drag cannot stage a value the law refuses.
        "taskStatuses": [s for s in TASK_STATUSES
                         if s != "cancelled" or scan.task_law_unread
                         or scan.task_law is None or s in scan.task_law],
    }
    data = {
        "meta": {
            "generated": now.strftime("%Y-%m-%d %H:%M"),
            "generatedDate": now.strftime("%Y-%m-%d"),
            "scanned": scan.scanned,
            "briefs": len(scan.projects),
            "tasks": sum(len(p["tasks"]) for p in scan.projects),
            "unreadable": len(scan.unreadable),
            "offList": len(scan.off_list),
        },
        "projects": _strip_private(scan.projects),
        "decisions": _strip_private(scan.decisions),
        "renewals": _strip_private(scan.renewals),
        "pulse": scan.pulse,
    }
    return setup, data


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------

def _json_for_script(obj):
    """JSON safe to paste inside a <script> block.

    ⛔ Every `<` becomes the escape `\\u003c`. The HTML tokenizer ends a script
    at the literal text `</script>` wherever it appears, quoted or not, so one
    note titled `</script>` would otherwise cut the page in half and the whole
    deck would render blank. The escape is invisible to the JSON parser: the
    string that reaches the page is byte-for-byte the title the owner wrote.
    """
    return json.dumps(obj, ensure_ascii=False, indent=2).replace("<", "\\u003c")


def render(template_text, setup, data, shape, now):
    out = template_text
    out = out.replace("{{TODAY}}", now.strftime("%Y-%m-%d"))
    out = out.replace("{{THIS_MONTH}}", now.strftime("%Y-%m"))
    out = out.replace("{{SETUP_JSON}}", _json_for_script(setup))
    out = out.replace("{{DATA_JSON}}", _json_for_script(data))
    return out


def cmd_build(vault, args):
    template = os.path.join(_HERE, TEMPLATE_NAME)
    if not os.path.isfile(template):
        sys.stderr.write("deck.py: display template missing at %s\n" % template)
        return 2
    template_text = _read(template)
    if template_text is None:
        sys.stderr.write("deck.py: display template unreadable at %s\n" % template)
        return 2

    now = _dt.datetime.now()
    shape = read_shape(vault)
    scan = scan_vault(vault, shape)
    setup, data = build_payload(shape, scan, now)
    html = render(template_text, setup, data, shape, now)

    target = os.path.join(vault, DECK_RELPATH)
    parent = os.path.dirname(target)
    if not os.path.isdir(parent):
        sys.stderr.write("deck.py: %s does not exist in this vault\n"
                         % os.path.dirname(DECK_RELPATH))
        return 2

    # Atomic: a failed write leaves the previous deck standing, stamp and all.
    tmp = target + ".tmp-%d" % os.getpid()
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(html)
        os.replace(tmp, target)
    except OSError as exc:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        sys.stderr.write("deck.py: could not write the deck (%s)\n" % exc)
        return 2

    if args.json:
        print(json.dumps({"deck": DECK_RELPATH, "generated": data["meta"]["generated"],
                          "scanned": scan.scanned, "briefs": data["meta"]["briefs"],
                          "tasks": data["meta"]["tasks"],
                          "unreadable": len(scan.unreadable),
                          "off_list": len(scan.off_list)}, ensure_ascii=False))
        return 0

    line = "Command Deck rebuilt: %d projects, %d tasks, %d notes scanned." % (
        data["meta"]["briefs"], data["meta"]["tasks"], scan.scanned)
    # Two different failures, counted apart: a file the deck could not read, and
    # a task it read fine whose status the vault's law does not list.
    if scan.unreadable:
        line += " %d file(s) the deck could not read." % len(scan.unreadable)
    if scan.off_list:
        line += " %d task(s) left off the board for a status %s." % (
            len(scan.off_list),
            "the deck has no column for (section 8 went unread)" if scan.task_law_unread
            else "section 8 does not list")
    if scan.unreadable or scan.off_list:
        # ⛔ Printed so it can be typed back verbatim: the interpreter, the
        # script's real path and the vault, and no backticks (a shell would run
        # what is between them). The file carries no execute bit on purpose.
        line += " To see them, run: python3 \"%s\" doctor \"%s\"" % (
            os.path.abspath(__file__), vault)
    print(line)
    return 0


# --------------------------------------------------------------------------
# doctor
# --------------------------------------------------------------------------

def _dark_cells(scan, shape):
    """One row per dark cell: which cell, why, which key lights it.

    Every rule below is about an OPTIONAL key. Nothing here is a violation and
    nothing here should make anybody blush; the checker's findings are the ones
    that should.
    """
    out = []
    projects = [p for p in scan.projects
                if p["status"] != "done" and not p["hide_on_deck"]]

    # `due` with no `started` is a MILESTONE (a diamond on the
    # swimlane, and the only thing Countdown holds). `started` with `due` is a
    # runway (a bar). `milestone: true` is the declared override: it forces the
    # diamond (on `started`, falling back to `due`) even when a runway's two dates
    # are present, so a fixed-date event can count down to its go-live day and
    # still show its span in the pill. Those are complete shapes, so none is dark.
    # What IS dark is a project carrying no date at all: it is not a point and not
    # a span, and the swimlane has to invent both edges to draw it at all. A
    # milestone flag with no date is dark for the same reason and named separately.
    for p in projects:
        if p.get("_broken"):
            # One cause, not eight symptoms. Every key on this project reads as
            # missing because none of them can be read at all, and listing each
            # cell separately would bury the one fix under its own consequences.
            out.append({"cell": "Everything on this project", "subject": p["name"],
                        "path": p["_path"],
                        "why": "its Brief opens a frontmatter block and never closes it, so "
                               "the deck reads no keys from it and draws it at every default",
                        "fix": "close the frontmatter with a --- line; the other cells will "
                               "report themselves once it parses"})
            continue
        if p["milestone"] and not p["due"] and not p["started"]:
            out.append({"cell": "The whole timeline", "subject": p["name"],
                        "path": p["_path"],
                        "why": "the Brief declares milestone: true but carries neither started nor "
                               "due, so there is no date to place the diamond on. It falls out of the "
                               "swimlane and Countdown entirely and stays on the kanban, the grid and "
                               "the health ring",
                        "fix": "started: YYYY-MM-DD (the diamond sits here) or, failing that, due:"})
        elif not p["due"] and not p["started"]:
            out.append({"cell": "The whole timeline", "subject": p["name"],
                        "path": p["_path"],
                        "why": "the Brief carries neither started nor due, so this project is "
                               "neither a milestone (a diamond) nor a runway (a bar) and the "
                               "swimlane leaves it off entirely. It is still on the kanban, the "
                               "grid and the health ring",
                        "fix": "due: YYYY-MM-DD alone if it is a deadline, or started: plus due: "
                               "if it is a stretch of work, or milestone: true to count down to a "
                               "date it already carries"})
        if p["priority"] is None:
            out.append({"cell": "Top Priority", "subject": p["name"], "path": p["_path"],
                        "why": "no priority, so its open tasks can never reach the priority 1 and 2 list",
                        "fix": "priority: 1 to 5 in the Brief"})
        if p["renew_by"]:
            out.append({"cell": "The whole timeline", "subject": p["name"], "path": p["_path"],
                        "why": "its Brief carries renew_by, which is the expiry key and belongs "
                               "to What expires and nothing else. Section 8 declares that key on "
                               "the entity family, not on brief, so the deck shows this project "
                               "only under What expires and leaves it off the swimlane and "
                               "Countdown entirely",
                        "fix": "move renew_by onto the entity note that owns the expiring thing "
                               "(the licence, the lease, the policy) and leave the Brief to the "
                               "work: started, due, stage, priority"})
        if p["due"] and not p["started"] and not p["milestone"] and any(t["start"] or t["due"] for t in p["tasks"]):
            out.append({"cell": "Swimlane shape", "subject": p["name"], "path": p["_path"],
                        "why": "it reads as a milestone (due, no started) so the swimlane draws a "
                               "diamond, yet its tasks carry dates that stretch out beside it. If "
                               "it is really a stretch of work, it is drawn as a point",
                        "fix": "started: YYYY-MM-DD in the Brief turns it into a bar; leaving it "
                               "out is legal and keeps the diamond; milestone: true keeps the "
                               "diamond on purpose and silences this note"})
        if not p["stage"]:
            out.append({"cell": "Kanban by stage", "subject": p["name"], "path": p["_path"],
                        "why": "no stage, so it lands in the No stage yet column",
                        "fix": "stage: pending / planning / pursuing / executing / closed "
                               "(legal to leave unset; doctrine section 1 only expects it on client work)"})
        if not p["tasks"]:
            out.append({"cell": "Every task view", "subject": p["name"], "path": p["_path"],
                        "why": "the project has no Tasks/ notes, so nothing of it appears in "
                               "kanban, grid or the health ring",
                        "fix": "one cb: task note in <Project>/Tasks/"})
        for t in p["tasks"]:
            # A cancelled task is closed for good; it needs no date to land on.
            if not t["due"] and t["status"] != "cancelled":
                out.append({"cell": "Calendar", "subject": "%s / %s" % (p["name"], t["title"]),
                            "path": t["_path"],
                            "why": "the task carries no due date, so it never lands on a day",
                            "fix": "due: YYYY-MM-DD in the task note"})
            if t["status"] == "waiting" and not t["waiting_on"]:
                out.append({"cell": "Waiting on", "subject": "%s / %s" % (p["name"], t["title"]),
                            "path": t["_path"],
                            "why": "status is waiting but nothing names who or what is being waited on",
                            "fix": "waiting_on: <person or thing> in the task note"})

    # A depends_on entry that resolves to nothing is dropped during the scan, so
    # the arrow it asked for is simply absent. ⛔ Silently absent is the failure:
    # the owner wrote the key and the deck owes them the reason it did nothing.
    unresolved = dict((n[1], n[2]) for n in scan.notes if n[0] == "dep-unresolved")
    for p in scan.projects:
        if p["_path"] in unresolved:
            out.append({"cell": "Dependency arrows", "subject": p["name"], "path": p["_path"],
                        "why": unresolved[p["_path"]],
                        "fix": "spell the other project the way its own Brief titles it, or "
                               "drop the name if that project is gone"})

    # Doctrine section 1 closes the lane ladder at four. A fifth folder is a
    # doctrine question, not a display one, so the deck neither draws it nor
    # hides it: it says the folder's name and leaves the call to the owner.
    for lane in getattr(shape, "extra_lanes", []):
        out.append({"cell": "Swimlane lanes", "subject": lane, "path": None,
                    "why": "02_Work/%s is not one of the four lanes doctrine section 1 "
                           "allows (Deliver, Grow, Run, Build), so the deck gives it no "
                           "lane of its own. Projects inside it are still counted, still "
                           "on the kanban, the grid and the calendar" % lane,
                    "fix": "move those projects into one of the four lanes and remove the "
                           "folder, or decide the ladder itself should change and amend "
                           "doctrine section 1 first"})

    # A second business wing is pre-approved by doctrine section 8 and the scan
    # reads every wing it finds, so both wings' projects are on every panel. The
    # PAGE, though, carries one business name and one wing folder (build_payload
    # takes the first), and every file path the deck offers is built from that
    # one folder. So the second wing's projects wear the first wing's name and
    # are handed out under a path they do not live at. Nothing in the vault is
    # broken, so no checker and no guard has anything to say about it, and the
    # page cannot show what it left out: doctor says it instead of swallowing it.
    for wing in shape.business_wings[1:]:
        out.append({"cell": "Wing names and paths", "subject": wing, "path": None,
                    "why": "this vault has %d business wings and the deck draws one: %s. The "
                           "projects in %s are counted and on every panel, but they carry the "
                           "drawn wing's name, and the file path the deck prints for their "
                           "notes points into %s, where those notes are not"
                           % (len(shape.business_wings), shape.business_wings[0],
                              wing, shape.business_wings[0]),
                    "fix": "take the path off the project's own folder rather than off the "
                           "deck when you hand one of this wing's notes to a session; the "
                           "vault is right and this is the page's edge"})

    if projects and not any(p["depends_on"] for p in projects):
        out.append({"cell": "Dependency arrows", "subject": "(vault-wide)", "path": None,
                    "why": "no Brief carries depends_on, so the swimlane view draws no arrows",
                    "fix": "depends_on: [<other project>] in a Brief that really waits on another"})
    if not scan.decisions:
        out.append({"cell": "Standing rules", "subject": "(vault-wide)", "path": None,
                    "why": "no cb: decision notes yet, so the sidebar's rulebook is empty",
                    "fix": "say \"log a decision\" once and the panel fills itself"})
    if not scan.renewals:
        out.append({"cell": "What expires", "subject": "(vault-wide)", "path": None,
                    "why": "nothing in the vault carries renew_by",
                    "fix": "renew_by: YYYY-MM-DD on any document that expires"})
    if not any(scan.pulse["days"]):
        out.append({"cell": "What is moving", "subject": "(vault-wide)", "path": None,
                    "why": "no daily notes in the last %d days, so the pulse has nothing to plot" % PULSE_DAYS,
                    "fix": "say \"compile\" at the end of a day"})
    return out


def cmd_doctor(vault, args):
    template = os.path.join(_HERE, TEMPLATE_NAME)
    blockers = []
    if not os.path.isfile(template):
        blockers.append("display template missing at %s" % template)
    if not os.path.isdir(os.path.join(vault, "02_Command-Base")):
        blockers.append("02_Command-Base/ does not exist in this vault, "
                        "so there is nowhere to write the deck")

    shape = read_shape(vault)
    scan = scan_vault(vault, shape)
    dark = _dark_cells(scan, shape)
    deck_path = os.path.join(vault, DECK_RELPATH)
    stamp = None
    if os.path.isfile(deck_path):
        stamp = _dt.date.fromtimestamp(os.path.getmtime(deck_path)).isoformat()

    if args.json:
        print(json.dumps({
            "blockers": blockers,
            "unreadable": [{"path": p, "why": w} for p, w in scan.unreadable],
            "off_list": [{"path": p, "why": w} for p, w in scan.off_list],
            "undrawn": scan.undrawn,
            "task_law_unread": scan.task_law_unread,
            "dark": dark,
            "deck_exists": os.path.isfile(deck_path),
            "deck_stamp": stamp,
            "projects": len(scan.projects),
            "no_brief": [{"path": s, "why": d} for k, s, d in scan.notes if k == "no-brief"],
        }, ensure_ascii=False, indent=2))
        return 0

    print("Command Deck doctor: %s" % vault)
    print("")

    print("1 · Can it run")
    if blockers:
        for b in blockers:
            print("   BLOCKED  %s" % b)
    else:
        print("   ok       generator, template and 02_Command-Base/ are all in place")
        print("   deck     %s" % ("%s, stamped %s" % (DECK_RELPATH, stamp)
                                  if stamp else "not built yet"))
    print("")

    print("2 · Can it read")
    if scan.unreadable:
        print("   %d file(s) whose frontmatter the deck cannot read. Every key in them is"
              % len(scan.unreadable))
        print("   invisible to it (a task note like this does not reach the deck at all;")
        print("   a Brief still ships its project, drawn at every default):")
        for path, why in scan.unreadable:
            print("   - %s  (%s)" % (path, why))
    else:
        print("   ok       every note scanned parsed cleanly (%d scanned)" % scan.scanned)
    for kind, subject, detail in scan.notes:
        if kind == "no-brief":
            print("   - %s  (%s)" % (subject, detail))
    if scan.off_list:
        print("   %d task(s) the deck read and left off every board, because the status is"
              % len(scan.off_list))
        if scan.task_law_unread:
            print("   not one the deck has a column for. The file is fine; the value is the question,")
            print("   and section 8 is what answers it once it can be read (see the last lines here):")
        else:
            print("   not one section 8 lists. The file is fine; the value is the question. Either")
            print("   change it to a listed one, or add it to section 8 (an amendment to the law):")
        for path, why in scan.off_list:
            print("   - %s  (%s)" % (path, why))
    if scan.undrawn:
        print("   %d task(s) carry a status section 8 allows and the deck has no column for"
              % sum(scan.undrawn.values()))
        print("   (%s). They stay off every board. Nothing to fix." % ", ".join(
            "%s: %d" % (k, scan.undrawn[k]) for k in sorted(scan.undrawn)))
    if scan.task_law_unread:
        print("   Section 8 was not read for task statuses (%s)," % scan.task_law_unread)
        print("   so each status was judged against the ones the deck can draw.")
    print("")

    print("3 · Dark cells")
    if not dark:
        print("   Nothing dark. Every panel has something to draw.")
    else:
        by_cell = {}
        for row in dark:
            by_cell.setdefault(row["cell"], []).append(row)
        for cell in by_cell:
            rows = by_cell[cell]
            print("   %s (%d)" % (cell, len(rows)))
            for row in rows:
                print("     · %s" % row["subject"])
                print("       why: %s" % row["why"])
                print("       fix: %s" % row["fix"])
                if row["path"]:
                    print("       in : %s" % row["path"])
        print("")
        print("   Almost nothing above is a law the vault broke. Nearly every key named here is")
        print("   OPTIONAL in doctrine section 8, which is exactly why no other check mentions")
        print("   them. Four rows are not about an optional key: an unparseable file (a typo,")
        print("   not a ruling), a depends_on that names nothing, a lane folder outside the four")
        print("   of doctrine section 1 (that one IS a doctrine question), and a business wing")
        print("   the deck does not draw (that one is this page's edge, not the vault's).")
        print("   This report proposes; it changes nothing.")
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="deck.py",
        description="Build the Command Deck from a My Second Brain vault, or "
                    "diagnose why part of it is dark.")
    ap.add_argument("command", choices=["build", "doctor"])
    ap.add_argument("vault", help="path to the vault root")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    vault = os.path.abspath(os.path.expanduser(args.vault))
    if not os.path.isdir(vault):
        sys.stderr.write("deck.py: no such vault: %s\n" % vault)
        return 2

    if args.command == "build":
        return cmd_build(vault, args)
    return cmd_doctor(vault, args)


if __name__ == "__main__":
    sys.exit(main())
