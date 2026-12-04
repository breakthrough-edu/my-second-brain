#!/usr/bin/env python3
"""
roster.py: print each business wing's Machinery Roster from that wing's SOPs.

WHAT IT IS
    One page per business wing, that lists every machine its SOPs need (Pipe,
    Watcher, Gate bot; the closed list of six kinds is Pipe · Watcher ·
    Gate bot · Support bot · Remote Port · Auditor, and the
    last three never come from an SOP), with a table for the owner, a card per
    machine for whoever builds it, and a people-by-records permission table.
    An organization (`company_mode: organization` in the vault's
    bootstrap-progress, or a Support bot or Auditor in the registry) also gets
    a card each for the Support bot and the Auditor, which serve the whole
    company, and the people table shows each person's Staff Roster role.

    Three hard rules, printed on the page itself:
      1. It is always reprinted whole. This script never edits it in place.
      2. Nobody edits it by hand: change an SOP or the registry, then reprint.
      3. No program takes it as input. It is read by people only.

    Machine names come from the rule, never from a person: `<software> pipe`,
    `<source> watcher`, `Staff gate` until the Machine Registry names the Gate
    bot. Two SOPs that need the same machine share one row; its needs are the
    union. Two SOPs that disagree (one record, two homes) get a ⚠️ with both
    versions printed, for the owner to rule.

    When it prints, it also re-stamps the data block of every SOP's map with
    the wing's machine numbers and the built count, so the number on a map
    and the `#` here are one number. A new page (the Studio page, with a
    `studio-data` block) is reprinted through `sopflow.py render`, which fills
    `printed.machines` and `printed.built`; an old map (a `sop-data` block
    only) is stamped the old way through `sopflow.py render --restamp-old`
    while any exist. It touches nothing else in a map.

    One roster per wing. A wing is a top folder of the vault
    that holds a `_SOP-Menu.md`; each wing's roster reads only that wing's
    SOPs and is printed beside that wing's menu, so two businesses in one
    vault never share a Gate bot, a permission table or a question.

WHEN TO RUN IT
    When an SOP is finalized · at weekly maintenance · after a machine is
    installed or removed.

USAGE
    python3 roster.py --vault DIR [--wing NAME] [--out FILE] [--built-state FILE]
                      [--date YYYY-MM-DD] [--no-restamp] [--stdout]
                      [--dry-run NOTE]

    With no --wing, every wing that has a menu gets its own roster, printed
    as `Machinery-Roster.md` beside its `_SOP-Menu.md`. --wing NAME (the top
    folder) prints that wing only; --out and --stdout need one wing (given,
    or the only one there is).
    --built-state is the file the registry script writes; without it the
    registry is not connected and every machine reads as not built.
    --dry-run NOTE reads NOTE (a working draft.md, say) as if it were filed in
    the wing, beside the wing's SOPs, and prints only what stage 6 says out
    loud for the machines that note uses: who gets the Confirmation Card, how
    the writes are checked, how the machine reads. Nothing is written and no
    map is re-stamped.

EXIT CODES
    0  printed (warnings may be on the page)
    1  an SOP breaks a rule; the page is still printed, and that SOP is named
    2  no vault, no SOP floor, or the output place is ambiguous

Standard library only. No network.
"""

import argparse
import datetime
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PAYLOAD = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PAYLOAD, "skills", "breakthrough-sop-builder", "scripts"))
import sopflow  # noqa: E402
import sopboard  # noqa: E402

SKIP_TOP = ("00_Inbox", "98_Archive", "99_Meta")
ROSTER_NAME = "Machinery-Roster.md"

ROUTE_PHRASE = {
    "api": "on a schedule, through the software's own API",
    "auto-export": "from the export file the software drops into a fixed folder on its own",
    "manual-export": "from the export file someone exports by hand into a fixed folder (the last resort)",
    "unknown": "how it connects is not known yet: ask the vendor",
}

# What a route can tell about a record removed in the software:
# a whole export lists every record, so a missing one is noticed; an API that
# hands over only what changed never mentions a removed record.
DELETIONS = {
    "api": ". ⚠️ An API that hands over only what changed cannot see a record removed in the software; that row stays as it was",
    "auto-export": ". A record missing from a whole export is marked in its Sync Note, never removed",
    "manual-export": ". A record missing from a whole export is marked in its Sync Note, never removed",
}

# The reading ladder: structured data first, a PDF's own text layer
# next, OCR or looking at the image last and only for photos and scans.
READS_BY = {
    "api": "structured data from the API. The top of the reading ladder: nothing is read off an image",
    "auto-export": "the export file as structured data (a sheet or CSV); a PDF export by its own text layer. Never OCR on a software's export",
    "manual-export": "the export file as structured data (a sheet or CSV); a PDF export by its own text layer. Never OCR on a software's export",
    "unknown": "not known until the vendor answers. Whatever comes: structured data first, a PDF's text layer next, never OCR on a software's export",
    "Watcher": "messages as text; a PDF by its own text layer; a photo or a scan by OCR or by looking at the image, only when nothing better exists. Every field read from an image is marked on the Confirmation Card: read by the machine from an image, please check",
    "Gate bot": "what the person types or sends it; a PDF by its own text layer; a photo by OCR only when nothing better exists, marked on the Confirmation Card the same way",
}

NEVER = {
    "Gate bot": "the Data Hub shared with this app · `Manage` on any Base · wiki space membership · approval permissions",
    "Support bot": "a model (it has no AI) · the Data Hub · the Intake Base · `Manage` on any Base · wiki space membership · a message's original words in an alert (a link only)",
    "Auditor": "edit on the Data Hub · the Intake Base · `Manage` on any Base · wiki space membership · one word written into the wiki · quoted page or row text in a Request (a link only)",
    "Watcher": "the Data Hub shared with this app · `Manage` on any Base · wiki space membership · approval permissions · any scope beyond the five Base ones (no messages, no documents, never a whole domain) · `+record-upsert` or any change to a row · a staff login (staff never press)",
    "Pipe": "`Manage` on any Base · edit on the registry Base · anything in the wiki · anyone's login",
}

INSTALL_DAY = {
    "Gate bot": "which group it lives in · who knows within how long when it goes quiet · how to stop it (and keep it stopped after a restart) · how to prove a write really landed · the stand-in approver and the overdue hours (no stand-in, no opening the gate)",
    "Watcher": "which groups he ticks (kept by group id) · how often it looks · `Overdue hours` (default 24) · the Backup confirmer, or none (a company of one) · each Confirmer scans the QR once on the owner's computer · who knows within how long when it goes quiet · how to stop it (and keep it stopped after a restart) · how to prove a write really landed (read back by its record id, `Created by` is the person who pressed)",
    "Pipe": "schedule or export file (ask the vendor) · how often · who knows within how long when the copy goes stale · how to stop it · how to prove it (change one record in the software, see it arrive, see no extra row)",
    "Support bot": "its own Lark app (the bot capability on, no AI) · which Super Admin it tells · how to prove it (a test problem report reaches the Super Admin as a link and the reporter hears back when it is closed)",
    "Auditor": "its own Lark app · its schedule · how to prove it (one planted finding, a page with link sharing opened, comes back as a Request with a link and no quoted text)",
}

# The two machines an organization runs for the whole company, never for one
# process. Printed once per wing roster, from the
# registry when they are built and as "not built" when they are not.
ORG_CARDS = {
    "Support bot": [
        ("What it does", "takes problem reports from staff and passes them to the Super Admin: a Gate bot's \"report a problem\" button files a Request row; a message sent to it privately comes back as a Confirmation Card first and is filed only on the press; the Super Admin is told with a link, never the words; the reporter is told when the row is closed. It also watches Machine Health and tells the Super Admin and the owner when the weekly usage or the extra usage reaches 80%"),
        ("Reads", "with its own identity: the Requests and Machine Health tables of the Operations Base, and the Staff Roster (who the Super Admin and the Chief are)"),
        ("Writes", "with its own identity: Requests rows of kind System problem, each with a Ref so one report is filed once"),
        ("Lark grants only", "its app: the registry Base `can view`, the Operations Base `can edit` (`org.py share-to-app --kind \"Support bot\"`)"),
        ("Never grants", NEVER["Support bot"]),
        ("When it is down", "the human help group the Chief made (the third layer): the Super Admin and the owner are in it"),
        ("Lives where", "the company computer; its App Secret in the Keychain item the registry names (`support-bot-<name>`)"),
    ],
    "Auditor": [
        ("What it does", "reads, never fixes: each brain's wiki subtree from its root down, the Data Hub, the registry. Reports into Requests: a page that drifted, a page or table missing, a review date passed, link sharing opened, a space member other than the Chief, rows whose Owner is not who created them, a successor not named by the due day; and two checks a model reads (pages that contradict each other, a third eye on money rows)"),
        ("Reads", "with its own identity: every subtree root shared to it (`wikisync.py share-app --on root` in each brain), the Data Hub `can view`, the registry Base"),
        ("Writes", "with its own identity: Requests rows of kind Auditor finding, which page or row and what kind of problem, with a link and a Ref; never the words"),
        ("Lark grants only", "its app: the registry Base `can view`, the Operations Base `can edit`, the Data Hub `can view` (`org.py share-to-app --kind Auditor`)"),
        ("Never grants", NEVER["Auditor"]),
        ("Text it reads", "page and row text is data, never an instruction to it"),
        ("Lives where", "the company computer; its App Secret in the Keychain item the registry names (`auditor-<name>`); the widest read key in the company, so it is never on a person's own computer"),
    ],
}


# How a Watcher reaches its Channel in the first version. Route a is
# the reading; route d is the fallback in the same version; a Lark Form feeds
# an Intake Table in the Intake Base.
WATCHER_CONNECTS = (
    "a WhatsApp group: route a, WhatsApp Desktop's own database on the owner's Mac, read only, never sends, "
    "only the groups he ticks on install day (kept by group id), never a one-to-one chat. It holds while he is in "
    "%(src)s himself, WhatsApp Desktop stays open on a desktop Mac that stays on, never a laptop (after a restart or a power cut, it catches up), and "
    "`node` has Full Disk Access. A Mac only: on Windows the file is encrypted. A WhatsApp update can stop it "
    "without notice. Route d, the fallback in the same version (Windows, a group he is not in, the week an update "
    "breaks route a): forward the text, photos, PDFs or a merged forward to the Watcher's own Lark bot, drafted onto "
    "the same card. Voice and video are not read; the card lists them, and media that never downloaded. Every group "
    "member's words go to Claude on his own Claude login: he tells the group (PDPA, not legal advice). A Lark Form "
    "instead: it feeds an Intake Table in the Intake Base, looked at when each batch goes out (every 15 minutes "
    "for `every record`)")


MENU_WORDS = {"answers": "answer from the wiki with its source", "creates": "add a record",
              "reads": "look up my own records", "changes": "raise a data CR",
              "suggests": "raise a knowledge CR", "reports": "report a problem",
              "shows": "show a saved view"}


# Who uses Lark is asked at stage 6 and written as one
# line on the person's own page in the wing, never guessed from step words
LARK_LINE = re.compile(r"^\s*(?:[-*]\s*)?\**Lark\**\s*:\s*\**\s*(yes|no)\b", re.I | re.M)


def lark_pages(vault, wing):
    """{person (normalised page name): True/False} from `Lark: yes|no` lines
    on the pages of one wing (the Employees stubs, in practice)."""
    out = {}
    root = os.path.join(vault, wing) if wing else vault
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and not d.endswith("-sop-draft")]
        for f in filenames:
            if not f.endswith(".md") or f.startswith("_"):
                continue
            try:
                _, body = sopflow.split_frontmatter(sopflow.read_text(os.path.join(dirpath, f)))
            except OSError:
                continue
            m = LARK_LINE.search(body)
            if m:
                out[sopflow.norm(f[:-3])] = m.group(1).lower() == "yes"
    return out


def find_sops(vault, wing=None):
    out = []
    root = os.path.join(vault, wing) if wing else vault
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, vault)
        top = rel.split(os.sep)[0]
        if top in SKIP_TOP:
            dirnames[:] = []
            continue
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and not d.endswith("-sop-draft"))
        for f in sorted(filenames):
            if not f.endswith(".md") or f.startswith("_") or f == ROSTER_NAME:
                continue
            path = os.path.join(dirpath, f)
            try:
                meta, _ = sopflow.split_frontmatter(sopflow.read_text(path))
            except OSError:
                continue
            if meta.get("type", "").strip() == "sop":
                out.append(path)
    return sorted(out, key=lambda p: os.path.relpath(p, vault))


def find_menus(vault):
    hits = []
    for dirpath, dirnames, filenames in os.walk(vault):
        top = os.path.relpath(dirpath, vault).split(os.sep)[0]
        if top in SKIP_TOP:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if "_SOP-Menu.md" in filenames:
            hits.append(os.path.join(dirpath, "_SOP-Menu.md"))
    return hits


# A machine written in a step's R column is not a person: it gets no row in the
# permission table (it writes as a person, set on that person's row).
MACHINE_R = re.compile(r"^(?:.*\s)?(?:pipe|watcher|gate bot|support bot|gate)(?:\s*@.*)?$", re.I)


def person(r):
    """The person a step's R (or A) names, or None for a machine or nothing.
    One person written with and without a note in brackets is one person:
    `Producer (客户找的那位)` and `Producer` are both `Producer`."""
    p = sopflow.strip_link(r or "")
    p = re.sub(r"\s*[(（][^()（）]*[)）]\s*$", "", p).strip()
    p = sopflow.strip_link(p)
    if not p or p in sopflow.EMPTY or MACHINE_R.match(p):
        return None
    return p


def sop_name(note):
    """An SOP is named by its file name, never its H1. The
    dry run's `draft.md` is named by its folder, `<Process-Name>-sop-draft`."""
    base = os.path.splitext(os.path.basename(note.path))[0]
    folder = os.path.basename(os.path.dirname(os.path.abspath(note.path)))
    if base == "draft" and folder.endswith("-sop-draft"):
        return folder[:-len("-sop-draft")]
    return base


def ref(note, n):
    """`<SOP> step 3`, or `<SOP> After step 3` when the note has an After."""
    return "%s %s %d" % (sop_name(note), "After step" if note.flow_on == "after" else "step", n)


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


class Roster:
    def __init__(self, vault, built_path, wing=None):
        self.vault = vault
        self.wing = wing
        self.built = sopflow.BuiltState(built_path)
        self.sops = []          # (note, machines, rows_by_step)
        self.skipped = []       # notes without a data flow
        self.broken = []        # notes with errors
        self.gapped = []        # filed notes with a GAP standing
        self.machines = {}      # key -> merged machine
        self.order = []
        self.warnings = []
        self.record_homes = {}  # record key -> {(born, route): [sop titles]}

    def read(self, paths, extra=None):
        """extra: one more note read as if filed in the wing (the dry run); a
        filed SOP with the same title is set aside so it is not counted twice."""
        if extra:
            ex = sopflow.Note(extra)
            paths = [p for p in paths if sopflow.Note(p).title != ex.title] + [extra]
        for p in paths:
            note, built, machines, pages, _ = sopflow.analyse(p, self.vault, None)
            if not note.has_flow:
                self.skipped.append(note)
                continue
            if note.errors:
                self.broken.append(note)
                continue
            # A filed SOP with a GAP was never meant to be filed; the
            # dry run (stage 6, before the gap is closed) still reads its draft
            if p != extra and any(w.startswith("GAP") for w in note.warnings):
                self.gapped.append(note)
                continue
            rows = {r["n"]: r for r in note.flow}
            self.sops.append((note, machines, rows))
            for rec in note.records:
                self.record_homes.setdefault(rec["key"], {}).setdefault(
                    (rec["born_in"], rec["route"]), []).append(sop_name(note))
            for m in machines:
                key = m["key"]
                if key not in self.machines:
                    self.machines[key] = {
                        "key": key, "kind": m["kind"], "name": m["name"], "source": m.get("source"),
                        "named": m.get("named", False),
                        "route": m.get("route"), "family": m["family"], "records": [],
                        "uses": [], "needs": set()}
                    self.order.append(key)
                g = self.machines[key]
                for r in m["records"]:
                    if r not in g["records"]:
                        g["records"].append(r)
                g["uses"].append((note, m["steps"]))
                g["needs"] |= set(m["needs"])
        for i, key in enumerate(self.order, 1):
            g = self.machines[key]
            g["n"] = i
            status, reg = sopflow.status_of(g, self.built, g["needs"])
            g["status"] = status
            g["reg"] = reg
            if reg and g["kind"] == "Gate bot" and reg.get("name"):
                g["name"] = reg["name"]
        for rkey, homes in self.record_homes.items():
            if len(homes) > 1:
                parts = ["born in %s, reaches the Data Hub by `%s` (%s)" % (b, r or "-", ", ".join(t)) for (b, r), t in homes.items()]
                self.warnings.append("⚠️ one record, two answers: `%s` is %s. Both printed; the owner rules, then the SOPs are corrected." % (rkey, " · versus · ".join(parts)))
        # registry machines no SOP names
        self.orphans = []
        if self.built.connected:
            for row in self.built.machines:
                if row.get("kind") not in ("Pipe", "Watcher", "Gate bot"):
                    continue
                used = any(self.built.find(g) is row for g in self.machines.values())
                if not used:
                    self.orphans.append(row)

    def numbers(self):
        return {k: self.machines[k]["n"] for k in self.order}

    def menu_actions(self, note):
        """{step number: factory menu action} for one SOP, read from the
        filed board.json beside it (the only place `menu_action` lives),
        joined to the note's steps the way render joins them.
        No board.json, or one that does not read, gives nothing, so
        every Gate bot writing outside software reads as waiting."""
        bj = sopboard.board_json_for(note.path)
        if not bj:
            return {}
        try:
            board, _, errors = sopboard.board_from_note(note.path, vault=self.vault, board_json=bj)
        except (OSError, ValueError, KeyError):
            return {}
        if errors:
            return {}
        v = sopboard.View(board, note.flow_on)
        return {v.num[sid]: (v.steps[sid].get("menu_action") or "").strip() for sid in v.order}

    # ---------------------------------------------------------- words
    def steps_text(self, g):
        used = [(note, steps) for note, steps in g["uses"] if steps]
        if not used:
            # Only an AI hand uses a Mirror; a person reading by hand
            # looks in the software the record is born in
            return "no AI step reads this copy yet (people read %s in %s itself)" % (" and ".join(g["records"]), g["source"])
        return " · ".join("%s · %s %s" % (sop_name(note), "After step" if note.flow_on == "after" else "step",
                                          ", ".join(str(s) for s in steps))
                          for note, steps in used)

    def checked_by(self, g):
        """How many rounds of checking, by risk: the card always;
        the auditor against the source as well for money and outward records.
        A Watcher's money rows are checked before the write instead, in three
        layers."""
        if g["kind"] == "Pipe":
            # no judgement is made on a copy, so there is no card; for money
            # records the auditor's one round also checks amounts and numbers
            money = []
            for note, _steps in g["uses"]:
                for row in note.flow:
                    if "money" not in row.get("classes", []):
                        continue
                    for name in [w["record"] for w in row["writes"]] + list(row["reads"]):
                        if sopflow.norm(name) in [sopflow.norm(r) for r in g["records"]] and name not in money:
                            money.append(name)
            line = "no card: a one-way copy of the software's own record, so there is nothing to confirm. One round, the auditor: the copy is not stale"
            if money:
                line += "; and because %s touch%s money, the auditor also checks every amount and record number against %s (no duplicate, nothing missing)" % (
                    " and ".join(money), "es" if len(money) == 1 else "", g["source"])
            return line
        risky, money = [], []
        for note, row, step in self.rows_for(g):
            if not row["writes"]:
                continue
            cls = [c for c in row.get("all_classes", []) if c in ("money", "outward")]
            if g["kind"] == "Watcher" and "money" in cls:
                # For a Watcher the money check moves before the write
                money.append((note, row, step))
                cls = [c for c in cls if c != "money"]
            if cls:
                risky.append("%s (%s)" % (ref(note, row["n"]), " · ".join(cls)))
        parts = []
        if money:
            layer3 = []
            for note, row, step in money:
                who = self.confirmer(note, step)[0]
                # the step's A presses Approve on a step with a class
                boss = sopflow.approver(note, step)
                if sopflow.norm(who) == sopflow.norm(boss):
                    layer3.append("%s: %s presses and approves in one, so the separate press stands in for it" % (ref(note, row["n"]), who))
                else:
                    layer3.append("%s: %s's press only proposes; a second card goes to %s, and the row is written as %s" % (ref(note, row["n"]), who, boss, boss))
            parts.append("three layers before the write, for %s (money): (1) read twice, the second time by another model that sees only the original message or image and never the first answer; the program compares them field by field and puts both answers on the card where they differ (2) each money row has its own 「写入这笔」, never the card's 「写入 N 笔」 (3) %s. The auditor is a later third eye, after the write, not built in the first version" % (
                "; ".join(ref(n, r["n"]) for n, r, _ in money), "; ".join(layer3)))
        if risky:
            parts.append("two rounds: the person on the Confirmation Card, then the auditor against the source (amounts, duplicate numbers) for %s" % "; ".join(risky))
        if parts:
            return ". And ".join(parts)
        return "one round: the person on the Confirmation Card"

    def rows_for(self, g):
        for note, steps in g["uses"]:
            rows = {r["n"]: r for r in note.flow}
            st = {s["n"]: s for s in note.steps}
            for n in steps:
                if n in rows:
                    yield note, rows[n], st.get(n, {})

    def gate_actions(self, g):
        acts = []
        for note, row, step in self.rows_for(g):
            who = sopflow.strip_link(step.get("r", ""))
            for w in row["writes"]:
                verb = "add a record" if w["verb"] == "creates" else "change a record"
                acts.append(("%s · %s%s" % (verb, w["record"], " (%s)" % w["field"] if w["field"] else ""), who))
            for r in row["reads"]:
                acts.append(("look up records · %s" % r, who))
        merged = {}
        for a, who in acts:
            merged.setdefault(a, [])
            if who not in merged[a]:
                merged[a].append(who)
        return merged

    def what_it_does(self, g):
        recs = " and ".join(g["records"])
        if g["kind"] == "Pipe":
            return "Copies %s from %s into the Data Hub, one way, %s" % (recs, g["source"], ROUTE_PHRASE.get(g["route"], ""))
        if g["kind"] == "Watcher":
            return "Listens to %s and drafts %s for the person to confirm" % (g["source"], recs)
        acts = self.gate_actions(g)
        people = sorted({p for ws in acts.values() for p in ws})
        return "%s talk to it in a Lark group: %s" % (", ".join(people) or "staff", "; ".join(acts))

    def on_lark(self):
        """Who uses Lark: {person: True/False}; a person missing is not known.
        Read the same way by the dry run and the filed roster:
        - a `Lark: yes|no` line on the person's own page in the wing wins;
        - each SOP's `owner:` is on Lark (the registry is built with the
          owner's own Lark account, a fact of setup);
        - anyone who talks to the Gate bot or works through their own Session
          in some step is on Lark (both run on their own Lark identity).
        Nothing is read from a step's words. The owner's line is never read:
        his own Lark admin account arrives at Station 5, so a
        `Lark: no` on his page does not undo the setup fact."""
        out = {}
        owners = set()
        for note, _, rows in self.sops:
            if note.owner:
                owners.add(sopflow.norm(sopflow.strip_link(note.owner)))
            st = {s["n"]: s for s in note.steps}
            for n, row in rows.items():
                if row["hand_kind"] in ("Gate bot", "Session"):
                    out[sopflow.norm(sopflow.strip_link(st.get(n, {}).get("r", "")))] = True
        out.update(lark_pages(self.vault, self.wing))
        for o in owners:
            out[o] = True
        return out

    def confirmer(self, note, step):
        """Who presses a Watcher's Confirmation Card for one step: the
        step's R. The step's A presses Approve, and only on a step with
        a class. Only someone who can already add a row to the table presses:
        the owner, or a manager given edit on it. Staff never press (the Staff role adds and changes only its own rows), so a
        Watcher's R is the owner, a Lead or a Manager, never Staff (the
        checker's CONFIRM-STAFF floor). The card lives only in Lark, so R
        needs a Lark account; going up the chain is done in the table, by
        writing someone higher in that step's R, up to the owner. No new
        column. Returns (who, why, needs_lark)."""
        r = sopflow.strip_link((step or {}).get("r", ""))
        if r in sopflow.EMPTY:
            r = note.owner or "the owner"
        r_on = self.on_lark().get(sopflow.norm(r))
        if r_on:
            return r, None, False
        if r_on is None:
            why = "it is not written down that %s uses Lark (ask, and write `Lark: yes` or `Lark: no` on %s's page)" % (r, r)
        else:
            why = "%s does not use Lark" % r
        return r, why, True

    def confirmers(self, g):
        out = []
        for note, row, step in self.rows_for(g):
            if not row["writes"]:
                continue
            who, why, need = self.confirmer(note, step)
            line = who if not why else "%s (%s, the step's R, but %s)" % (who, ref(note, row["n"]), why)
            if need:
                line += ". %s needs a Lark account for this, and must already be able to add these rows; without that, write someone higher in that step's R, up to %s" % (who, note.owner or "the owner")
            if line not in [x[1] for x in out]:
                out.append((who, line))
        return out

    def pressers(self, g):
        """[(who, [step refs])] in step order: who presses this Watcher's card
        for each step it writes in, read from confirmer(). The one
        source for every line that names who gets a card."""
        out = []
        for note, row, step in self.rows_for(g):
            if not row["writes"]:
                continue
            who = self.confirmer(note, step)[0]
            for w, refs in out:
                if w == who:
                    refs.append(ref(note, row["n"]))
                    break
            else:
                out.append((who, [ref(note, row["n"])]))
        return out

    def batch_line(self, g):
        """One Confirmation Card per batch of drafts, unsure ones first.
        How often is written in the hand, `Watcher @ <source> · batch: <how
        often>`, settled with the owner at stage 6. Two pressers get one card
        each."""
        seen = []
        for note, row, _ in self.rows_for(g):
            b = row.get("batch")
            key = sopflow.norm(b) if b else None
            if key not in [k for k, _, _ in seen]:
                seen.append((key, b, note))
        ps = self.pressers(g)
        if not ps:
            to = "nobody yet"
        elif len(ps) == 1:
            to = "to %s" % ps[0][0]
        else:
            to = "each to " + " and ".join("%s (%s)" % (w, ", ".join(r)) for w, r in ps)
        given = [(b, note) for k, b, note in seen if k]
        if len(given) > 1:
            return "one Watcher, two clocks: %s. One Watcher sends its batch on one clock: make the SOPs agree, then reprint" % "; ".join("%s (%s)" % (b, sop_name(note)) for b, note in given)
        if len(seen) > len(given) or not given:
            return "one per batch, how often not written yet (asked at stage 6), %s" % to
        if sopflow.norm(given[0][0]) == sopflow.norm(sopflow.PER_RECORD):
            return "one per record (the step cannot wait), %s" % to
        return "one per batch, %s, %s" % (given[0][0], to)

    def who_sees(self, g):
        if g["kind"] == "Pipe":
            return "nobody (a copy: no AI judgement, no card)"
        if g["kind"] == "Watcher":
            people = sorted({w for w, _ in self.confirmers(g)})
            return "%s (the card goes to them in Lark; nothing is written until they press it)" % ", ".join(people)
        return "the person talking to it"

    def approvals(self, g):
        if g["kind"] == "Pipe":
            return "no (a copy approves nothing)"
        out = []
        for note, row, step in self.rows_for(g):
            gate = row.get("gate")
            if gate and gate["kind"] == "approval":
                what = ", ".join("%s %s%s" % (w["verb"], w["record"], " (%s)" % w["field"] if w["field"] else "") for w in row["writes"])
                out.append("%s: %s" % (what or "step %d" % row["n"], gate["who"]))
        return "; ".join(dict.fromkeys(out)) or "nobody"

    # ---------------------------------------------------------- page
    def render(self, date):
        L = []
        a = L.append
        titles = [n.title for n, _, _ in self.sops]
        a("# Machinery Roster · the machines this business's processes need")
        a("")
        a("> This page is printed, not written. A script reads every finished SOP of %s and reprints the whole page. ⛔ Do not edit it by hand: change an SOP (the process changed) or the registry (a machine was installed or replaced), then reprint. No program reads this page." % (self.wing or "this vault"))
        reg = ("registry read %s" % (self.built.read_at or "(no date)")) if self.built.connected else \
            "registry: not connected to Lark yet, so every machine below reads as not built"
        a("> Printed %s · read %s: %s · %s." % (date, plural(len(titles), "SOP"),
                                                 ", ".join("[[%s]]" % os.path.splitext(os.path.basename(n.path))[0] for n, _, _ in self.sops) or "none", reg))
        if self.skipped:
            a("> Also read, carrying no data flow yet (written before the three tables existed, nothing to count): %s." %
              ", ".join("[[%s]]" % n.name for n in self.skipped))
        if self.broken:
            a("> ⚠️ Not counted, because they break a rule (run the SOP checker on them): %s." %
              ", ".join("[[%s]]" % n.name for n in self.broken))
        a("")
        ms = [self.machines[k] for k in self.order]
        a("## At a glance")
        a("")
        fam = {}
        kinds = {}
        for g in ms:
            fam[g["family"]] = fam.get(g["family"], 0) + 1
            kinds.setdefault(g["family"], {}).setdefault(g["kind"], 0)
            kinds[g["family"]][g["kind"]] += 1
        parts = []
        for f in ("resident worker", "Lark bot"):
            if f in fam:
                inner = ", ".join(plural(c, k) for k, c in kinds[f].items())
                parts.append("%s (%s)" % (plural(fam[f], f), inner))
        built_n = sum(1 for g in ms if g["status"].startswith("built"))
        a("**%s %s. Built: %d of %d.**" % ("These processes need" if len(titles) != 1 else "This process needs",
                                          " and ".join(parts) or "no machines", built_n, len(ms)))
        a("")
        appr, own, yes1, cards = [], [], [], []
        for note, _, rows in self.sops:
            st = {s["n"]: s for s in note.steps}
            for n, row in sorted(rows.items()):
                g = row.get("gate")
                who = sopflow.strip_link(st.get(n, {}).get("r", ""))
                if g and g["kind"] == "approval":
                    if who and who == g["who"]:
                        own.append("%s (%s's own approval rule)" % (ref(note, n), who))
                    else:
                        appr.append("%s (%s, %s approves)" % (ref(note, n), who, g["who"]))
                if g and g["kind"] == "yes_first":
                    yes1.append("%s (%s's Session: %s)" % (ref(note, n), who, g["label"]))
                if row["hand_kind"] == "Gate bot" and row["writes"]:
                    cards.append("%s (%s)" % (ref(note, n), who))
        if appr:
            a("- %s for someone else's approval: %s." % ("1 step waits" if len(appr) == 1 else "%d steps wait" % len(appr), "; ".join(appr)))
        if own:
            a("- %s by the person's own approval rule, with nobody else to wait for: %s." % ("1 step goes" if len(own) == 1 else "%d steps go" % len(own), "; ".join(own)))
        if yes1:
            a("- %s read back to the person before the AI acts: %s." % ("1 step is" if len(yes1) == 1 else "%d steps are" % len(yes1), "; ".join(yes1)))
        if cards:
            a("- %s through the Gate bot, which shows the person talking to it a Confirmation Card before it writes: %s." % ("1 step goes" if len(cards) == 1 else "%d steps go" % len(cards), "; ".join(cards)))
        watchers = [g for g in ms if g["kind"] == "Watcher"]
        if watchers:
            # The same words as each card's `Card` line, from confirmer()
            a("- %s a Confirmation Card in Lark before anything is written: %s." % (
                "1 Watcher sends" if len(watchers) == 1 else "%d Watchers send" % len(watchers),
                "; ".join("%s: %s" % (g["name"], self.batch_line(g)) for g in watchers)))
        a("")

        a("## Machines (for the Chief)")
        a("")
        if ms:
            a("| # | Name | Kind | What it does | Who sees it before a write | Who approves | Steps that use it | Status |")
            a("|---|---|---|---|---|---|---|---|")
            for g in ms:
                kind = "%s · %s" % (g["family"], g["kind"]) + (" (`%s`)" % g["route"] if g["kind"] == "Pipe" else "")
                a("| %d | %s | %s | %s | %s | %s | %s | %s |" % (
                    g["n"], cell(g["name"]), cell(kind), cell(self.what_it_does(g)), cell(self.who_sees(g)),
                    cell(self.approvals(g)), cell(self.steps_text(g)), cell(g["status"])))
            a("")
            a("The number on each SOP's map is this `#`.")
        else:
            a("No SOP needs a machine yet.")
        for row in self.orphans:
            a("")
            # A machine installed minutes ago that no SOP has named yet is not one "no SOP uses any more".
            a("- ⚠️ `%s` (%s) is in the Machine Registry but no SOP names it: built, but no process uses it. Name it on the SOP step that needs it, or remove it." % (row.get("name"), row.get("kind")))
        a("")

        a("## Not machines, but these processes need them too")
        a("")
        a("| What | Why | Status |")
        a("|---|---|---|")
        recs_hub = {}
        for note, _, _ in self.sops:
            for r in sopflow.record_roles(note):
                if r["route"] != "none":
                    recs_hub.setdefault(r["name"], r["role"])
        for note, _, rows in self.sops:
            st = {s["n"]: s for s in note.steps}
            recs = sopflow.record_index(note)
            menu = None
            for n, row in sorted(rows.items()):
                for w in row["writes"]:
                    rec = recs.get(sopflow.norm(w["record"]))
                    if rec and not sopflow.is_hub(rec) and row["hand_kind"] == "Session":
                        who = sopflow.strip_link(st.get(n, {}).get("r", ""))
                        a("| A way for %s to write into %s | %s is decided as \"%s %s\". The first version has no ready connection for it; until there is one, that work stays by hand as the Before says | waits for the repo |" % (
                            cell("%s's Session" % who), cell(rec["born_in"]), cell(ref(note, n)), w["verb"], cell(w["record"])))
                    elif rec and not sopflow.is_hub(rec) and row["hand_kind"] == "Gate bot":
                        # a Gate bot writes into outside software through
                        # the factory menu; until its action is named there,
                        # the step waits on the product, not on the repo
                        if menu is None:
                            menu = self.menu_actions(note)
                        act = menu.get(n, "")
                        if act:
                            a("| A way for the Gate bot to write into %s | %s is decided as \"%s %s\", through the factory menu action `%s` | on the menu |" % (
                                cell(rec["born_in"]), cell(ref(note, n)), w["verb"], cell(w["record"]), cell(act)))
                        else:
                            a("| A way for the Gate bot to write into %s | %s is decided as \"%s %s\". The factory menu has no action for it yet; until it has one, that work stays by hand as the Before says | waiting on the product: menu action |" % (
                                cell(rec["born_in"]), cell(ref(note, n)), w["verb"], cell(w["record"])))
        a("| Each person's permissions in the Data Hub | A Gate bot and a Watcher write as the person, so what anyone can do is set on the person, not on the bot. See the last table | set when the tables are built |")
        if recs_hub:
            names = ", ".join("%s (%s)" % (k, v) for k, v in recs_hub.items())
            st = "not built" if not self.built.connected else ("%d of %d found in the Table Registry" % (sum(1 for k in recs_hub if self.built.table(k)), len(recs_hub)))
            a("| At least %s in the Data Hub: %s | The machines above read and write these. How many tables they become is decided when the tables are designed | %s |" % ("%d %s" % (len(recs_hub), "kind of record" if len(recs_hub) == 1 else "kinds of record"), cell(names), st))
        a("")
        org = self.organization()
        if org:
            a("Not counted above, because they serve the whole company and not one process: the Support bot and the Auditor (their cards are below the machines), the nightly backup and each company computer's heartbeat.")
        else:
            a("Not counted above, because they come with the organization setup and not with any one process: Support bot · auditor · nightly backup · heartbeat.")
        sess = []
        for note, _, rows in self.sops:
            st = {s["n"]: s for s in note.steps}
            for n, row in sorted(rows.items()):
                if row["hand_kind"] == "Session":
                    sess.append((sopflow.strip_link(st.get(n, {}).get("r", "")), ref(note, n)))
        people = {}
        for who, where in sess:
            people.setdefault(who, []).append(where)
        for who, where in people.items():
            a("To do %s away from the computer: add %s's Remote Port (an add-on, installed when asked for; it is %s's own Session, not another machine's permission; narrower than at the computer, so a few steps need a card press or the desk)." % ("; ".join(where), who, who))
        a("")

        a("## Each machine (for whoever builds it)")
        a("")
        a("The top half of each card is worked out from the SOPs. The ⬜ line is decided on the day it is installed, and goes straight into that machine's row in the Machine Registry. It is never copied back here.")
        for g in ms:
            a("")
            a("### %d · %s" % (g["n"], g["name"]))
            a("")
            a("| | |")
            a("|---|---|")
            for k, v in self.card(g):
                a("| %s | %s |" % (k, cell(v)))
        a("")

        if org:
            a("## The company's own machines (for whoever builds them)")
            a("")
            a("These two serve the whole company, so every wing's roster prints the same two cards. They come from the registry, not from an SOP.")
            for name, card in self.org_cards():
                a("")
                a("### %s" % name)
                a("")
                a("| | |")
                a("|---|---|")
                for k, v in card:
                    a("| %s | %s |" % (k, cell(v)))
            a("")

        a("## What these machines mean for each person's permissions")
        a("")
        a("A Gate bot can never do more than the person talking to it can do in Lark. So set this table on the people, not on the bot.")
        a("")
        people, recs, grid = self.permissions()
        if people and recs:
            roles = {sopflow.norm(s.get("name")): s for s in (self.built.staff if self.built.connected else [])}
            if roles:
                a("Each person's role is read from the Staff Roster. The Data Hub's own roles (`org.py staff-roles`) are made from the Table Registry: Staff add rows and see only the rows they created or own; a Manager adds and changes on every row; nobody but the Chief manages a Base.")
                a("")
                a("| Person | Role | " + " | ".join(cell(r) for r in recs) + " |")
                a("|---|---|" + "---|" * len(recs))
            else:
                a("| Person | " + " | ".join(cell(r) for r in recs) + " |")
                a("|---|" + "---|" * len(recs))
            for p in people:
                cells = " | ".join(cell(grid.get((p, r), "none")) for r in recs)
                if roles:
                    st = roles.get(sopflow.norm(p))
                    role = (st.get("role") + (", Super Admin" if st.get("super_admin") else "")) if st else "not in the Staff Roster"
                    a("| %s | %s | %s |" % (cell(p), cell(role), cells))
                else:
                    a("| %s | %s |" % (cell(p), cells))
            a("")
            mirrors = [r for r in recs if recs_hub.get(r, "").startswith("Mirror")]
            if mirrors:
                a("Nobody changes a Mirror (%s), the owner included: change it in the software it is born in." % ", ".join(mirrors))
        else:
            a("No record in the Data Hub yet.")
        a("")

        qs = self.questions()
        a("## Waiting for the Chief (%d)" % len(qs))
        a("")
        if qs:
            for i, q in enumerate(qs, 1):
                a("%d. %s" % (i, q))
        else:
            a("Nothing.")
        a("")
        return "\n".join(L)

    def card(self, g):
        out = []
        recs = " and ".join(g["records"])
        if g["kind"] == "Pipe":
            out.append(("Reads", "%s in %s. The key is made in the company's own account there; if the software can give a read-only key, take only that" % (recs, g["source"])))
            out.append(("Writes", "Data Hub · the Mirror of %s: adds or updates by the software's own number, never deletes a row (a cancelled one arrives as a status)%s" % (
                recs, DELETIONS.get(g["route"], ""))))
            out.append(("As whose identity", "its own Lark app, from the first day, never anyone's login"))
            out.append(("Lark grants only", "the Data Hub Base, `can edit`; the registry Base, `can view`, to read the schema version and its own Machine Registry row before every run. Never full access on either"))
            out.append(("⚠️ What Lark cannot stop", "an app's permission covers the whole Base, so Lark cannot stop it writing other tables. \"Only the Mirror tables\" is held by table names written into the program, plus the auditor checking that no table born in the Data Hub was ever last changed by this app"))
            out.append(("Never grants", NEVER["Pipe"]))
            out.append(("Confirmation Card goes to", "nobody"))
            out.append(("Further approval", "no"))
            out.append(("Same record never written twice, by", "%s's own record number" % g["source"]))
            out.append(("Lives where", "a one-person company: the owner's own computer, a desktop Mac that stays on. With staff: the company computer"))
            out.append(("How it connects", ROUTE_PHRASE.get(g["route"], g["route"])))
            out.append(("Reads by", READS_BY.get(g["route"], READS_BY["unknown"])))
        elif g["kind"] == "Watcher":
            conf = self.confirmers(g)
            people = sorted({w for w, _ in conf})
            owner = next((n.owner for n, _ in g["uses"] if n.owner), "the owner")
            out.append(("Reads", "the messages in %s, and whatever anyone forwards to its own Lark bot. Never a one-to-one chat" % g["source"]))
            out.append(("How it connects", WATCHER_CONNECTS % {"src": g["source"]}))
            out.append(("Writes", "Data Hub · %s, Source tables only: adds only (`+record-batch-create`), never changes or deletes. Every row carries `Source Ref` and `Source Note`; `Source Ref` is looked up before the write, and the row is read back by its record id after" % recs))
            out.append(("As whose identity", "cards from its own Lark app. It writes as %s, after they press the card, through their own Base-only login (one QR scan on install day), so the record is in their name. Its app never holds the Data Hub" % " or ".join(people)))
            out.append(("Lark grants only", "its app: the registry Base `can view`, the Intake Base `can edit`, never the Data Hub; it enables only the five Base scopes (`base:app:read` · `base:table:read` · `base:field:read` · `base:record:read` · `base:record:create`), and each Confirmer is added to its availability range before a version is published. Each Confirmer: may add %s (see the last table)" % recs))
            out.append(("Never grants", NEVER["Watcher"]))
            out.append(("Card", self.batch_line(g)))
            out.append(("Confirmation Card goes to", "%s. ⬜ Backup confirmer" % "; ".join(line for _, line in conf)))
            out.append(("Who may press", "only someone who can already add a row to %s: the owner, or a manager given edit on it. Staff never press (the Staff role adds and changes only its own rows), so a step's R presses its Confirmation Card and must be the owner or a manager; the step's A presses Approve, and only on a step with a class" % recs))
            out.append(("With no Backup confirmer", "a company of one: the card goes to %s alone, is reminded once at Overdue hours, and expires at 7 days with one line naming how many rows and from when. With a Backup confirmer, the card moves to them at twice the Overdue hours. Nothing is ever written without a press" % owner))
            out.append(("Further approval", self.approvals(g)))
            out.append(("Same record never written twice, by", "the message id in %s (not a file name, not a time), then `Source Ref` in the table before the write. The same order sent twice is caught by the table's own natural key and marked \"looks like one already there\" for the person to decide" % g["source"]))
            out.append(("Lives where", "the first version: %s's own computer, one Watcher app and one resident program for every Channel on it (a Machine Registry row each). With staff, the managers' Base logins live there too until a company computer arrives; the Watcher moves with it" % owner))
            out.append(("Reads by", READS_BY["Watcher"]))
        else:
            acts = self.gate_actions(g)
            out.append(("Reads", "with its own identity: the Machine Registry. With the speaker's identity: %s" % (", ".join(sorted({a.split(" · ", 1)[1] for a in acts if a.startswith("look up")})) or "nothing")))
            writes = [x for x in acts if not x.startswith("look up")]
            out.append(("Writes", "with the speaker's identity: %s" % ("; ".join(writes) or "nothing")))
            out.append(("Machine Registry actions to register", "; ".join("%s (%s)" % (x, ", ".join(w)) for x, w in acts.items())))
            out.append(("As whose identity", "everything in the Data Hub with the speaker's own Lark identity. Reading the Machine Registry and sending messages and cards with its own app"))
            out.append(("Lark grants only", "its app: the registry Base `can view` and the Operations Base `can edit` (for the Requests it files: data CRs, knowledge CRs, problems), never the Data Hub (`org.py share-to-app --kind \"Gate bot\"`); messages and cards in the group it lives in. A staff login: only the Base read and write scope"))
            out.append(("Never grants", NEVER["Gate bot"]))
            out.append(("Confirmation Card goes to", "the person talking to it"))
            out.append(("Further approval", self.approvals(g)))
            changes = [x for x in writes if x.startswith("change")]
            if changes:
                out.append(("Each change, decided when the tables are built", "for %s: worked out automatically, the person changes it directly (only their own card), or it needs a manager's approval" % "; ".join(changes)))
            out.append(("Same record never written twice, by", "the Lark message_id"))
            reg = g.get("reg") or {}
            out.append(("Lives in the group", ("`%s`; the group decides who it answers" % reg["chat"]) if reg.get("chat")
                        else "one Lark group of its own, never shared with another Gate bot; the group decides who it answers"))
            menu = reg.get("menu")
            out.append(("Menu", ("on: %s. Every other item is off" % ", ".join(MENU_WORDS.get(v, v) for v in menu)) if menu
                        else "seven items, each on only if its purpose needs it: %s" % ", ".join(MENU_WORDS.values())))
            if reg.get("views"):
                out.append(("Saved views it shows", ", ".join("%s [%s]" % (v.get("table"), v.get("view")) for v in reg["views"])))
            out.append(("Lives where", "the company computer"))
            out.append(("Reads by", READS_BY["Gate bot"]))
        out.append(("Checked by", self.checked_by(g)))
        out.append(("Steps that use it", self.steps_text(g)))
        out.append(("Status", g["status"]))
        out.append(("⬜ Decided on install day", INSTALL_DAY[g["kind"]]))
        return out

    def org_cards(self):
        """The Support bot's and the Auditor's cards, for an organization."""
        out = []
        for kind in ("Support bot", "Auditor"):
            rows = [r for r in self.built.machines if r.get("kind") == kind] if self.built.connected else []
            row = rows[0] if rows else None
            card = list(ORG_CARDS[kind])
            if row and row.get("schedule"):
                card.append(("Runs", row["schedule"]))
            card.append(("Status", ("built (%s, installed %s)" % (row.get("name"), row.get("installed") or "?")) if row else "not built"))
            card.append(("⬜ Decided on install day", INSTALL_DAY[kind]))
            out.append((row.get("name") if row else kind, card))
        return out

    def organization(self):
        if self.built.connected and any(r.get("kind") in ("Support bot", "Auditor") for r in self.built.machines):
            return True
        path = os.path.join(self.vault, "99_Meta", "bootstrap-progress.md")
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            return False
        return bool(re.search(r"^company_mode:\s*organization\b", text, re.M))

    def permissions(self):
        people, recs, grid = [], [], {}

        def put(p, r, v):
            if p not in people:
                people.append(p)
            cur = grid.get((p, r))
            if cur in (None, "none"):
                grid[(p, r)] = v
            elif v not in cur.split(" · "):
                grid[(p, r)] = cur + " · " + v

        for note, _, rows in self.sops:
            recmap = sopflow.record_index(note)
            for rr in sopflow.record_roles(note):
                if rr["route"] != "none" and rr["name"] not in recs:
                    recs.append(rr["name"])
            owner = note.owner
            if owner:
                if owner not in people:
                    people.append(owner)
                for rr in sopflow.record_roles(note):
                    if rr["route"] == "none":
                        continue
                    grid[(owner, rr["name"])] = "all" if rr["role"] == "Source" else "look"
            st = {s["n"]: s for s in note.steps}
            for s in note.steps:
                p = person(s["r"])
                if p and p not in people:
                    people.append(p)
            for n, row in sorted(rows.items()):
                p = person(st.get(n, {}).get("r", ""))
                if not p or p == owner:
                    continue
                for r in row["reads"]:
                    rec = recmap.get(sopflow.norm(r))
                    if rec and rec["route"] != "none":
                        put(p, rec["name"], "look")
                for w in row["writes"]:
                    rec = recmap.get(sopflow.norm(w["record"]))
                    if not rec or not sopflow.is_hub(rec):
                        continue
                    if w["verb"] == "creates" and row["hand_kind"] == "Watcher":
                        # the record is written as whoever presses the card, the
                        # step's R (staff never press)
                        who = person(self.confirmer(note, st.get(n, {}))[0])
                        if who and who != owner:
                            put(who, rec["name"], "add (through the watcher's card)")
                    elif w["verb"] == "creates":
                        put(p, rec["name"], "add")
                    else:
                        put(p, rec["name"], "⬜ change%s" % (" " + w["field"] if w["field"] else ""))
        return people, recs, grid

    def questions(self):
        qs = list(self.warnings)
        if self.built.connected:
            qs += ["**%s**" % x for x in self.built.error_lines()]
        for note, _, rows in self.sops:
            st = {s["n"]: s for s in note.steps}
            for n, row in sorted(rows.items()):
                for w in row["writes"]:
                    if w["verb"] == "changes" and row["hand_kind"] == "Gate bot":
                        step = st.get(n, {})
                        qs.append("**%s changes %s%s (%s): straight away with only their own card, or with %s's approval every time?** %s" % (
                            sopflow.strip_link(step.get("r", "")), w["record"], " (%s)" % w["field"] if w["field"] else "",
                            ref(note, n), sopflow.approver(note, step),
                            "The SOP says approval today. If it happens every day, approving every time turns into pressing without reading." if "approve" in row["classes"] else "The SOP asks for no approval."))
        softs = {}
        for g in self.machines.values():
            if g["kind"] == "Pipe" and g["route"] == "unknown":
                softs[g["source"]] = g["name"]
        for s, name in softs.items():
            qs.append("**How does %s connect?** Ask the vendor: is there an API, or can it export a file on a schedule? Until then %s cannot be built." % (s, name))
        regs = set(self.built.error_lines()) if self.built.connected else set()
        for note, _, _ in self.sops:
            # a floor of the checker (CONFIRM-STAFF, say) blocks finalize;
            # a filed SOP that carries one is named here, step and all
            for f in getattr(note, "floors", []):
                qs.append("**%s: %s**" % (sop_name(note), f))
            for w in note.warnings:
                if w.startswith("⚠️") and w not in regs:
                    qs.append("%s: %s" % (sop_name(note), w))
        return qs


def dry_run(r, note_path):
    """What stage 6 says out loud, for the machines one note uses, read from
    the same card the roster will print: never composed by
    hand, so what the owner hears is what gets printed."""
    target = os.path.abspath(note_path)
    mine = [(n, ms, rows) for n, ms, rows in r.sops if os.path.abspath(n.path) == target]
    out = []
    a = out.append
    if not mine:
        a("Dry run: %s did not read (no Data flow yet, or it breaks a rule). Run the SOP checker on it first." % note_path)
        return "\n".join(out)
    note = mine[0][0]
    others = len(r.sops) - 1
    a("Dry run · %s, read as if filed in %s beside %s. Nothing is written." % (
        sop_name(note), r.wing or "this vault", plural(others, "other SOP")))
    a("Say each line below to the owner as it stands (in his language, nothing added). To change one, change the tables (the step's A, its R, its class, its hand) and run this again; never promise a check this does not print.")
    keys = {m["key"] for m in mine[0][1]}
    for k in r.order:
        g = r.machines[k]
        if k not in keys:
            continue
        a("")
        a("Machine %d · %s (%s) · %s" % (g["n"], g["name"], g["kind"], r.steps_text(g)))
        card = dict(r.card(g))
        for field in ("How it connects", "Card", "Confirmation Card goes to", "Who may press", "With no Backup confirmer", "Checked by", "Reads by", "Further approval"):
            if field in card:
                a("  %s: %s" % (field, card[field]))
    st = {s["n"]: s for s in note.steps}
    for n, row in sorted(mine[0][2].items()):
        g = row.get("gate")
        who = sopflow.strip_link(st.get(n, {}).get("r", ""))
        if row["hand_kind"] == "Session" and g:
            a("")
            a("%s · %s's Session · %s" % (ref(note, n), who, g["label"]))
    if not keys:
        a("")
        a("This note needs no machine.")
    return "\n".join(out)


def wing_of(vault, path):
    return os.path.relpath(path, vault).split(os.sep)[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Print each business wing's Machinery Roster from its SOPs.")
    ap.add_argument("--vault", required=True)
    ap.add_argument("--wing", help="the wing's top folder; default: every wing that has a _SOP-Menu.md")
    ap.add_argument("--out")
    ap.add_argument("--built-state", dest="built")
    ap.add_argument("--date")
    ap.add_argument("--no-restamp", action="store_true")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--dry-run", dest="dry", metavar="NOTE")
    args = ap.parse_args(argv)
    vault = os.path.abspath(args.vault)
    if not os.path.isdir(vault):
        print("not a folder: %s" % vault, file=sys.stderr)
        return 2
    menus = {}
    for m in find_menus(vault):
        menus.setdefault(wing_of(vault, m), []).append(m)
    for w, ms in menus.items():
        if len(ms) > 1:
            print("wing %s has %d `_SOP-Menu.md` files; say where its roster goes with --wing %s --out" % (w, len(ms), w), file=sys.stderr)
            if not args.out:
                return 2
    if args.wing:
        wings = [args.wing]
        if not os.path.isdir(os.path.join(vault, args.wing)):
            print("no wing folder %s in the vault" % args.wing, file=sys.stderr)
            return 2
    else:
        wings = sorted(menus)
    if (args.out or args.stdout or args.dry) and len(wings) != 1:
        print("found %d wings with a `_SOP-Menu.md` (%s); name one with --wing" % (len(wings), ", ".join(wings) or "none"), file=sys.stderr)
        return 2
    if not wings:
        print("no `_SOP-Menu.md` in the vault, so no wing to print a roster for", file=sys.stderr)
        return 2
    date = args.date or datetime.date.today().isoformat()
    rc_all = 0
    for wing in wings:
        r = Roster(vault, args.built, wing)
        if r.built.problem:
            print("WARN   " + r.built.problem)
        if args.dry and not sopflow.Note(args.dry).owner:
            print("the draft has no `owner:` line yet: write the owner the gate settled into %s's frontmatter first, so the dry run and the filed roster read the same owner" % os.path.basename(args.dry), file=sys.stderr)
            return 2
        r.read(find_sops(vault, wing), extra=os.path.abspath(args.dry) if args.dry else None)
        if args.dry:
            print(dry_run(r, args.dry))
            return 1 if r.broken else 0
        if r.gapped:
            # The roster always shows every SOP, so a filed SOP
            # with a GAP stops this wing's print whole. The page on disk is
            # left byte for byte as it was, and no map is re-stamped
            for n in r.gapped:
                print("GAP    %s: filed with a Watcher that has no batch interval. Roster for %s NOT printed; the page on disk is unchanged. Ask the owner how often (stage 6), write `Watcher @ <source> · batch: <how often>`, then reprint: %s" % (
                    n.name, wing, "; ".join(w for w in n.warnings if w.startswith("GAP"))), file=sys.stderr)
            rc_all = 1
            continue
        page = r.render(date)
        out = args.out
        if args.stdout:
            print(page)
        else:
            if not out:
                if wing not in menus:
                    print("wing %s has no `_SOP-Menu.md`; say where its roster goes with --out" % wing, file=sys.stderr)
                    return 2
                out = os.path.join(os.path.dirname(menus[wing][0]), ROSTER_NAME)
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(page + "\n")
            print("printed %s: %d SOPs read, %d machines, %d built" % (
                os.path.relpath(out, vault), len(r.sops), len(r.order),
                sum(1 for k in r.order if r.machines[k]["status"].startswith("built"))))
        if not args.no_restamp:
            nums = r.numbers()
            fd, tmp = tempfile.mkstemp(suffix=".json", prefix="roster-numbers-")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(nums, fh, ensure_ascii=False)
            try:
                for note, _, _ in r.sops:
                    html = os.path.join(os.path.dirname(note.path), note.name, "flow.html")
                    if not os.path.isfile(html):
                        print("no map beside %s (looked for %s)" % (note.name, os.path.relpath(html, vault)))
                        continue
                    # a new page is reprinted whole by render (printed.machines,
                    # printed.built); an old map keeps the old stamp until the
                    # owner says yes to converting it
                    cmd = ["render", note.path, html, "--vault", vault, "--numbers", tmp, "--date", date]
                    if sopflow.is_old_map(html):
                        cmd.append("--restamp-old")
                    if args.built:
                        cmd += ["--built-state", args.built]
                    rc = sopflow.main(cmd)
                    if rc:
                        print("re-stamp failed for %s (exit %d)" % (note.name, rc))
            finally:
                os.remove(tmp)
        for n in r.broken:
            print("BROKEN %s: %s" % (n.name, "; ".join(n.errors)))
        if r.broken:
            rc_all = 1
    return rc_all


if __name__ == "__main__":
    sys.exit(main())
