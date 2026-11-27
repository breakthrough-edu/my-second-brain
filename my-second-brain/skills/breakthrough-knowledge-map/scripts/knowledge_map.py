#!/usr/bin/env python3
"""knowledge_map.py: the company's knowledge map, one row per topic in the registry Base's Knowledge Map.

A topic is its home folder: a page belongs to the topic whose home folder holds it. The Chief's Session writes
the map through this script only (set, move, print); each Lead's Session pulls its own slice at Session open.
Every write is read back. Nothing here opens a key, a login file or a page's words beyond the one push stamp.

VERBS
  needs "<vault>"       Read only, no Lark: every Read first page the SOPs cite, written or missing, with the
                        SOPs and steps that need it, most needed first. The sitting starts here.
  set "<vault>"         Keep, assign or change one topic (found by name, made when new): --topic, and any of
                        --kind, --owner, --audience, --home, --status, --where, --who-may-see, --want. Needed by
                        is worked out from the SOPs and written with it. A row is never deleted: Not us is
                        --status Dropped.
  move "<vault>"        Hand topics to another person: --topic one, or --from <person> all of theirs, --to the
                        new owner. Writes Previous owner and Handed over on; reads back.
  pull "<vault>"        The caller's own slice, with the caller's own login, into 99_Meta/knowledge-assignment.md:
                        my topics, their home folders and default audience, wanted pages, my outside entries, and
                        the topics handed from me to someone else. Run at Session open.
  print "<vault>"       The Chief's view into 99_Meta/Knowledge-Map.md, gaps first: a topic with no owner, an
                        owner marked Left, missing Read first pages ranked by the steps that need them, and each
                        brain's last push. Refreshes Needed by where the SOPs moved it.

    python3 knowledge_map.py set "<vault>" --state <registry state> --topic "Pricing and quoting" \\
        --home 03_SOP/Sales --audience Sales --owner me
    python3 knowledge_map.py pull "<vault>" --state <registry state>

Global options: --profile (lark-cli profile), --lark-bin.

Exit codes: 0 done (and read back) · 1 a read-back did not match · 2 usage or refused, nothing written ·
3 Lark refused · 5 not connected (no state file, no organization, or no Knowledge Map yet: pull and print say
so in one line).
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAYLOAD = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REGISTRY = os.path.join(PAYLOAD, "scripts", "registry", "registry.py")
SOPFLOW = os.path.join(PAYLOAD, "skills", "breakthrough-sop-builder", "scripts", "sopflow.py")

ASSIGNMENT = os.path.join("99_Meta", "knowledge-assignment.md")
MAP_FILE = os.path.join("99_Meta", "Knowledge-Map.md")
KIND_BRAIN, KIND_OUTSIDE = "In a brain", "Outside"
WANTED, DROPPED = "Wanted", "Dropped"
# The push stamp wiki-sync writes on a brain's subtree root after a push that sent a page; print reads it back.
STAMP = re.compile(r"Last good push: (\d{4}-\d{2}-\d{2} \d{2}:\d{2})")
# Something in an Outside row's words that works as a key: never kept on the map.
KEYISH = re.compile(r"(?i)\b(password|passcode|passwd|pwd|pin code)\b|[?&](rlkey|key|token|access_token|sig|pwd)=")
EXIT_OK, EXIT_MISMATCH, EXIT_USAGE, EXIT_LARK, EXIT_NOT_CONNECTED = 0, 1, 2, 3, 5


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


reg = load(REGISTRY, "km_registry")


class Refused(Exception):
    pass


def today():
    return datetime.date.today().isoformat()


def text(val):
    return (reg._cell_text(val) or "").strip()


def ids(val):
    return reg._ids(val)


def names(val):
    return reg._people(val) or ids(val)


# [the vault]

def wing_of(vault):
    """The business wing folder (04_<Business>-Business-Wing), the root a home folder is relative to."""
    wings = sorted(d for d in os.listdir(vault) if re.match(r"^\d\d_.+-Business-Wing$", d)
                   and os.path.isdir(os.path.join(vault, d)))
    if len(wings) != 1:
        raise Refused("this vault holds %d business wings (%s); the map needs exactly one" % (
            len(wings), ", ".join(wings) or "none"))
    return wings[0]


def publishable(home):
    """A home folder must sit inside a publishable layer (the doctrine's publishable-layers law)."""
    h = home.strip().strip("/")
    return bool(re.match(r"^(03_SOP|04_Methodology|01_Assets/IT-Systems|01_Assets/Company-Policies|"
                         r"01_Assets/[^/]+-Brand-Assets)(/|$)", h))


def sop_needs(vault):
    """{page: {"path": vault path or None, "steps": {(sop, step n)}}} from every SOP's Read first."""
    flow = load(SOPFLOW, "km_sopflow")
    wing = wing_of(vault)
    sop_root = os.path.join(vault, wing, "03_SOP")
    index = flow.build_page_index(vault)
    pages = {}
    for dirpath, dirnames, filenames in os.walk(sop_root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for f in sorted(filenames):
            if not f.endswith(".md") or f.startswith(("_", ".")):
                continue
            try:
                note = flow.Note(os.path.join(dirpath, f))
            except Exception:  # noqa: BLE001  a note the SOP reader cannot read is the SOP Builder's to name
                continue
            if note.meta.get("type", "").strip() != "sop":
                continue
            for step in note.steps or []:
                for p in flow.links_in(step.get("read_first") or ""):
                    hits = index.get(p.lower())
                    e = pages.setdefault(p, {"path": hits[0] if hits else None, "steps": set()})
                    e["steps"].add((note.name, step["n"]))
    return pages, wing


def topic_of(path, wing, rows):
    for r in rows:
        home = text(r.get("Home folder")).strip("/")
        if home and (path + "/").startswith("%s/%s/" % (wing, home)):
            return r
    return None


def needed_by(row, pages, wing, rows):
    """'<SOP> (<n> steps)' lines for one topic: steps citing a written page under its home, or a page it wants."""
    wanted = {w.strip().lower() for w in text(row.get("Wanted pages")).splitlines() if w.strip()}
    steps = set()
    for name, e in pages.items():
        mine = (e["path"] and topic_of(e["path"], wing, [row])) or (not e["path"] and name.lower() in wanted)
        if mine:
            steps |= e["steps"]
    per = {}
    for sop, n in steps:
        per[sop] = per.get(sop, 0) + 1
    return "\n".join("%s (%d step%s)" % (s, c, "" if c == 1 else "s") for s, c in sorted(per.items()))


# [Lark]

def connect(args, need_founder=False):
    if not args.state or not os.path.exists(args.state):
        raise NotConnected("no registry state file at %s: Lark is not connected here" % args.state)
    state = reg.read_state(args.state)
    if not (state.get("operations_base") or {}).get("token"):
        raise NotConnected("this is a company of one: the knowledge map needs a second person, and starts the day "
                           "the company goes organization")
    if need_founder and state.get("joined_by_ticket"):
        raise Refused("this state file joined the company by ticket: only the Chief's Session writes the map")
    lark = reg.Lark(args.profile, args.lark_bin)
    return state, lark


class NotConnected(Exception):
    pass


def map_table(lark, state):
    tid = (state.get("tables") or {}).get("knowledge")
    if tid:
        return tid
    want = reg.load_schema()["registries"]["knowledge"]["table_name"]
    t = reg.find_table(lark.table_list(state["registry_base"]["token"]), name=want)
    if not t:
        raise NotConnected("there is no Knowledge Map yet: the Chief's first knowledge map sitting makes it "
                           "(`registry.py add-registry knowledge`)")
    return t["id"]


def map_rows(lark, state, tid):
    return lark.record_list(state["registry_base"]["token"], tid)


def same(a, b):
    return " ".join((a or "").split()).lower() == " ".join((b or "").split()).lower()


def write_row(lark, state, tid, values, record_id, topic):
    """Write, then read the row back column by column."""
    lark.record_upsert(state["registry_base"]["token"], tid, values, record_id)
    back = [r for r in map_rows(lark, state, tid) if same(text(r.get("Topic")), topic)]
    if len(back) != 1:
        return ["after the write the Knowledge Map holds %d rows named '%s'" % (len(back), topic)]
    row, problems = back[0], []
    for key, want in values.items():
        got = row.get(key)
        if key == "Handed over on":
            ok = reg._date10(got) == want[:10]
        elif isinstance(want, list) and want and isinstance(want[0], dict):
            ok = ids(got) == [w["id"] for w in want]
        elif isinstance(want, list):
            ok = text(got) == (want[0] if want else "")
        else:
            ok = text(got) == want.strip()
        if not ok:
            problems.append("column '%s' reads %r, wrote %r" % (key, got, want))
    return problems


def person(lark, who):
    try:
        return reg._person(lark, who)
    except reg.Refused as exc:
        raise Refused(str(exc))


# [verbs]

def verb_needs(args):
    vault = os.path.abspath(args.vault)
    pages, wing = sop_needs(vault)
    if not pages:
        print("NEEDS: no SOP in %s/03_SOP cites a Read first page yet." % wing)
        return EXIT_OK
    ranked = sorted(pages.items(), key=lambda kv: (-len(kv[1]["steps"]), kv[0].lower()))
    print("NEEDS: %d Read first page(s) cited by the SOPs, %d not written yet." % (
        len(pages), sum(1 for _, e in ranked if not e["path"])))
    for name, e in ranked:
        sops = sorted({s for s, _ in e["steps"]})
        print("  %-8s %s  (%d step%s: %s)%s" % ("missing" if not e["path"] else "written", name, len(e["steps"]),
                                             "" if len(e["steps"]) == 1 else "s", ", ".join(sops),
                                             "  in %s" % os.path.dirname(e["path"]) if e["path"] else ""))
    if args.json:
        print(json.dumps({n: {"path": e["path"], "steps": sorted([list(x) for x in e["steps"]])}
                          for n, e in pages.items()}, ensure_ascii=False))
    return EXIT_OK


def verb_set(args):
    vault = os.path.abspath(args.vault)
    state, lark = connect(args, need_founder=True)
    tid = map_table(lark, state)
    topic = " ".join((args.topic or "").split())
    if not topic:
        raise Refused("--topic is empty")
    rows = map_rows(lark, state, tid)
    mine = [r for r in rows if same(text(r.get("Topic")), topic)]
    if len(mine) > 1:
        raise Refused("the Knowledge Map holds %d rows named '%s'; one topic, one row: fix it in Lark first" % (
            len(mine), topic))
    row = mine[0] if mine else None
    kind = args.kind or (text(row.get("Kind")) if row else "") or KIND_BRAIN
    if kind not in (KIND_BRAIN, KIND_OUTSIDE):
        raise Refused("--kind is '%s' or '%s'" % (KIND_BRAIN, KIND_OUTSIDE))
    home = (args.home if args.home is not None else text(row.get("Home folder")) if row else "").strip().strip("/")
    where = args.where if args.where is not None else text(row.get("Where")) if row else ""
    may = args.who_may_see if args.who_may_see is not None else text(row.get("Who may see")) if row else ""
    refuse = []
    if kind == KIND_BRAIN:
        if not home:
            refuse.append("a topic in a brain needs --home, its folder relative to the business wing "
                          "(03_SOP/Sales, 01_Assets/Company-Policies)")
        elif not publishable(home):
            refuse.append("--home %s is not inside a publishable layer (03_SOP, 04_Methodology, 01_Assets/IT-Systems, "
                          "01_Assets/Company-Policies, an own <Brand>-Brand-Assets): the team could never read it" % home)
        if args.where or args.who_may_see:
            refuse.append("--where and --who-may-see belong to an Outside topic")
    else:
        if args.home:
            refuse.append("an Outside topic has no home folder: its pages are not in a brain")
        if not where.strip() or not may.strip():
            refuse.append("an Outside topic needs --where (the system and a link to the folder) and --who-may-see")
        if KEYISH.search(where) or KEYISH.search(may):
            refuse.append("--where or --who-may-see holds something that works as a key (a password, or a link "
                          "carrying a key): the map says where and who, never how to get in")
    for other in rows:
        oh = text(other.get("Home folder")).strip("/")
        if other is row or not home or not oh or text(other.get("Status")) == DROPPED:
            continue
        if (oh + "/").startswith(home + "/") or (home + "/").startswith(oh + "/"):
            refuse.append("--home %s and the topic '%s' (%s) hold each other: a page belongs to one topic" % (
                home, text(other.get("Topic")), oh))
    status = args.status or (text(row.get("Status")) if row else "") or WANTED
    spec = {f["name"]: f["lark"] for f in reg.load_schema()["registries"]["knowledge"]["fields"]}
    statuses = [o["name"] for o in spec["Status"]["options"]]
    if status not in statuses:
        refuse.append("--status is one of %s" % ", ".join(statuses))
    if refuse:
        print("REFUSED, nothing was written:")
        for r in refuse:
            print("  - %s" % r)
        return EXIT_USAGE
    values = {"Topic": topic, "Kind": [kind], "Status": [status]}
    owner = args.owner or (None if row and ids(row.get("Owner")) else "me")
    if owner:
        values["Owner"] = [{"id": person(lark, owner)}]
    if args.audience is not None or not row:
        values["Audience"] = (args.audience or "Management only").strip()
    if kind == KIND_BRAIN:
        values["Home folder"] = home
    else:
        values["Where"], values["Who may see"] = where.strip(), may.strip()
    if args.want:
        old = [w for w in text(row.get("Wanted pages")).splitlines() if w.strip()] if row else []
        for w in args.want:
            if not any(same(w, o) for o in old):
                old.append(w.strip())
        values["Wanted pages"] = "\n".join(old)
    probe = dict(row or {}, **{"Home folder": values.get("Home folder", home),
                                "Wanted pages": values.get("Wanted pages", text((row or {}).get("Wanted pages")))})
    try:
        pages, wing = sop_needs(vault)
        nb = needed_by(probe, pages, wing, rows)
        if nb != (text(row.get("Needed by")) if row else ""):
            values["Needed by"] = nb
    except Refused as exc:
        print("  NOTE: Needed by not worked out: %s." % exc)
    problems = write_row(lark, state, tid, values, row["_id"] if row else None, topic)
    reg.report(problems)
    if not problems:
        print("'%s' is on the Knowledge Map%s: %s, %s%s." % (
            topic, ", updated" if row else "", kind, status,
            ", home %s" % home if kind == KIND_BRAIN else ", outside"))
    return EXIT_OK if not problems else EXIT_MISMATCH


def verb_move(args):
    state, lark = connect(args, need_founder=True)
    tid = map_table(lark, state)
    if bool(args.topic) == bool(args.from_person):
        raise Refused("give --topic (one topic) or --from (every topic of one person), not both, not neither")
    to = person(lark, args.to)
    rows = map_rows(lark, state, tid)
    if args.topic:
        pick = [r for r in rows if same(text(r.get("Topic")), args.topic)]
        if len(pick) != 1:
            raise Refused("the Knowledge Map has %d rows named '%s'; exactly one is needed" % (len(pick), args.topic))
    else:
        old = person(lark, args.from_person)
        pick = [r for r in rows if old in ids(r.get("Owner"))]
        if not pick:
            print("No topic on the Knowledge Map is kept by %s; nothing to move." % old)
            return EXIT_OK
    problems, moved = [], []
    for r in pick:
        before = ids(r.get("Owner"))
        if before == [to]:
            print("'%s' is already kept by %s." % (text(r.get("Topic")), to))
            continue
        values = {"Owner": [{"id": to}], "Handed over on": today() + " 00:00:00"}
        if before:
            values["Previous owner"] = [{"id": before[0]}]
        problems += write_row(lark, state, tid, values, r["_id"], text(r.get("Topic")))
        moved.append(text(r.get("Topic")))
    reg.report(problems)
    if moved and not problems:
        print("Moved to %s: %s. Their Session pulls them at its next Session open; the old owner's push skips "
              "these folders from its next pull on, and the new owner takes each page over with wiki-sync's "
              "pull and adopt." % (to, ", ".join(moved)))
    return EXIT_OK if not problems else EXIT_MISMATCH


def _old_assignment(vault):
    path = os.path.join(vault, ASSIGNMENT)
    meta = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        if lines and lines[0].strip() == "---":
            for line in lines[1:]:
                if line.strip() == "---":
                    break
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
    def lst(key):
        try:
            v = json.loads(meta.get(key) or "[]")
            return v if isinstance(v, list) else []
        except ValueError:
            return []
    return meta, lst


def verb_pull(args):
    vault = os.path.abspath(args.vault)
    state, lark = connect(args)
    tid = map_table(lark, state)
    me = lark.whoami().get("open_id")
    if not me:
        raise reg.LarkError("could not read your own open_id from Lark")
    wing = wing_of(vault)
    rows = map_rows(lark, state, tid)
    meta, lst = _old_assignment(vault)
    mine = [r for r in rows if me in ids(r.get("Owner")) and text(r.get("Status")) != DROPPED]
    brain = [r for r in mine if text(r.get("Kind")) != KIND_OUTSIDE]
    outside = [r for r in mine if text(r.get("Kind")) == KIND_OUTSIDE]
    my_folders = sorted({"%s/%s" % (wing, text(r.get("Home folder")).strip("/")) for r in brain
                         if text(r.get("Home folder"))})
    handed = [r for r in rows if me in ids(r.get("Previous owner")) and me not in ids(r.get("Owner"))
              and text(r.get("Home folder"))]
    handed_folders = {"%s/%s" % (wing, text(r.get("Home folder")).strip("/")): r for r in handed}
    # Kept from earlier pulls: a folder once handed away stays skipped until it is handed back (a topic handed on
    # a second time no longer names this person as its previous owner).
    kept = [f for f in lst("handed_folders") if f not in handed_folders and f not in my_folders]
    last = meta.get("pulled_at", "")
    new = [r for r in handed if reg._date10(r.get("Handed over on")) >= last[:10]] if last else handed
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = ["---",
           "generated_by: knowledge_map.py pull (never edit by hand: the next Session open rewrites it)",
           "pulled_at: %s" % now,
           "person: %s" % me,
           "wing: %s" % wing,
           # wiki-sync files its one Request to the Chief through org.py with this state file
           "registry_state: %s" % os.path.abspath(args.state),
           "my_folders: %s" % json.dumps(my_folders, ensure_ascii=False),
           "handed_folders: %s" % json.dumps(sorted(list(handed_folders) + kept), ensure_ascii=False),
           "---", "",
           "# My knowledge assignment", "",
           "The topics of the company's knowledge map that are yours, pulled from the registry with your own "
           "login. Write a topic's pages in its home folder; the audience is the default for a new page. "
           "wiki-sync reads this file: a page outside these folders still goes up, and is named to the Chief; "
           "a page under a folder handed to someone else is skipped.", ""]
    if new:
        out += ["**Handed to someone else since the last pull:** %s." % "; ".join(
            "%s, handed to %s on %s" % (text(r.get("Topic")), ", ".join(names(r.get("Owner"))) or "nobody yet",
                                        reg._date10(r.get("Handed over on"))) for r in new), ""]
    out += ["## My topics", "", "| Topic | Home folder | Default audience | Status | Wanted pages | Needed by |",
            "|---|---|---|---|---|---|"]
    for r in sorted(brain, key=lambda r: text(r.get("Topic")).lower()):
        out.append("| %s | %s/%s | %s | %s | %s | %s |" % (
            text(r.get("Topic")), wing, text(r.get("Home folder")).strip("/"), text(r.get("Audience")),
            text(r.get("Status")), "<br>".join(text(r.get("Wanted pages")).splitlines()) or "",
            "<br>".join(text(r.get("Needed by")).splitlines()) or ""))
    if outside:
        out += ["", "## Outside entries I keep", "", "| Topic | Where | Who may see |", "|---|---|---|"]
        for r in outside:
            out.append("| %s | %s | %s |" % (text(r.get("Topic")), text(r.get("Where")), text(r.get("Who may see"))))
    if handed or kept:
        out += ["", "## Handed to someone else (my push skips these folders)", "", "| Folder | Topic | Kept by |",
                "|---|---|---|"]
        for f, r in sorted(handed_folders.items()):
            out.append("| %s | %s | %s |" % (f, text(r.get("Topic")), ", ".join(names(r.get("Owner")))))
        for f in kept:
            out.append("| %s | (handed on again) | |" % f)
    path = os.path.join(vault, ASSIGNMENT)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    os.replace(tmp, path)
    print("PULLED: %d topic(s) of yours (%d in your brain, %d outside), %d handed to someone else%s, into %s." % (
        len(mine), len(brain), len(outside), len(handed_folders) + len(kept),
        " (%d since the last pull)" % len(new) if new and last else "", ASSIGNMENT))
    return EXIT_OK


def last_push(lark, root):
    """One read per brain: the subtree root page, fetched once, for the stamp wiki-sync writes after a push."""
    url = root if root.startswith("http") else None
    if not url:
        return "not read: the Brain Registry gives no link for its subtree root"
    try:
        data = lark.run(["docs", "+fetch", "--doc", url, "--doc-format", "xml"])
    except reg.LarkError as exc:
        return "not read: %s" % str(exc)[:120]
    m = STAMP.search(json.dumps(data, ensure_ascii=False))
    return m.group(1) if m else "no push stamp yet (nothing pushed since this version)"


def verb_print(args):
    vault = os.path.abspath(args.vault)
    state, lark = connect(args, need_founder=True)
    tid = map_table(lark, state)
    rows = map_rows(lark, state, tid)
    base = state["registry_base"]["token"]
    left, brains = set(), []
    for key in ("brain", "staff"):
        if key in (state.get("tables") or {}):
            for r in lark.record_list(base, state["tables"][key]):
                if text(r.get("Status")) == "Left":
                    left |= set(ids(r.get("Person")))
                elif key == "brain":
                    brains.append(r)
    pages, wing = sop_needs(vault)
    live = [r for r in rows if text(r.get("Status")) != DROPPED]
    gaps = []
    for r in live:
        if not ids(r.get("Owner")):
            gaps.append("'%s' has no owner" % text(r.get("Topic")))
        elif set(ids(r.get("Owner"))) & left:
            gaps.append("'%s' is kept by %s, who is marked Left: move it (`knowledge_map.py move`)" % (
                text(r.get("Topic")), ", ".join(names(r.get("Owner")))))
    missing = sorted(((n, e) for n, e in pages.items() if not e["path"]), key=lambda kv: (-len(kv[1]["steps"]), kv[0]))
    wanted_where = {}
    for r in rows:
        for w in text(r.get("Wanted pages")).splitlines():
            if w.strip():
                wanted_where[w.strip().lower()] = text(r.get("Topic"))
    refreshed, problems = [], []
    for r in rows:
        nb = needed_by(r, pages, wing, rows)
        if nb != text(r.get("Needed by")):
            problems += write_row(lark, state, tid, {"Needed by": nb}, r["_id"], text(r.get("Topic")))
            refreshed.append(text(r.get("Topic")))
            r["Needed by"] = nb
    pushes = [(text(b.get("Brain")) or ", ".join(names(b.get("Person"))), last_push(lark, text(b.get("Subtree root"))))
              for b in brains]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = ["---", "generated_by: knowledge_map.py print (never edit by hand: the map lives in the registry Base)",
           "printed_at: %s" % now, "---", "", "# Knowledge Map", "",
           "The company's knowledge, one row per topic, as the registry's Knowledge Map holds it. Change it in the "
           "knowledge map sitting, never here.", "", "## Gaps", ""]
    out += ["- %s" % g for g in gaps] or ["- Every kept topic has an owner who is still here."]
    out += ["", "**Read first pages not written yet, most needed first:**", ""]
    out += ["- %s: %d step%s (%s), %s" % (n, len(e["steps"]), "" if len(e["steps"]) == 1 else "s",
                                         ", ".join(sorted({s for s, _ in e["steps"]})),
                                         "topic '%s'" % wanted_where[n.lower()] if n.lower() in wanted_where
                                         else "no topic yet") for n, e in missing] or ["- None: every cited page is written."]
    out += ["", "**Each brain's last push** (read from the stamp wiki-sync writes on the brain's subtree root):", ""]
    out += ["- %s: %s" % (b, p) for b, p in pushes] or ["- No brain in the Brain Registry yet."]
    out += ["", "## Topics", "", "| Topic | Kind | Owner | Audience | Home folder or where | Status | Needed by |",
            "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (text(r.get("Status")) == DROPPED, text(r.get("Topic")).lower())):
        place = text(r.get("Home folder")) or ("%s (%s)" % (text(r.get("Where")), text(r.get("Who may see"))))
        out.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            text(r.get("Topic")), text(r.get("Kind")), ", ".join(names(r.get("Owner"))) or "nobody",
            text(r.get("Audience")), place, text(r.get("Status")),
            "<br>".join(text(r.get("Needed by")).splitlines())))
    path = os.path.join(vault, MAP_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    os.replace(path + ".tmp", path)
    print("PRINTED: %d topic(s) (%d kept, %d dropped) into %s." % (len(rows), len(live), len(rows) - len(live), MAP_FILE))
    for g in gaps:
        print("  GAP: %s" % g)
    for n, e in missing:
        print("  MISSING: %s, %d step%s, %s" % (n, len(e["steps"]), "" if len(e["steps"]) == 1 else "s",
                                               "topic '%s'" % wanted_where[n.lower()] if n.lower() in wanted_where
                                               else "no topic yet"))
    for b, p in pushes:
        print("  LAST PUSH: %s: %s" % (b, p))
    if refreshed:
        print("  Needed by refreshed from the SOPs: %s." % ", ".join(refreshed))
    if problems:
        reg.report(problems)
    return EXIT_OK if not problems else EXIT_MISMATCH


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--profile", help="lark-cli profile (default: the active one)")
    ap.add_argument("--lark-bin", default=None)
    sub = ap.add_subparsers(dest="verb", required=True)
    p = sub.add_parser("needs")
    p.add_argument("vault")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("set")
    p.add_argument("vault")
    p.add_argument("--state", required=True)
    p.add_argument("--topic", required=True)
    p.add_argument("--kind", help="'%s' (default) or '%s'" % (KIND_BRAIN, KIND_OUTSIDE))
    p.add_argument("--owner", help="me (default on a new topic) or an open_id (ou_...)")
    p.add_argument("--audience", help="Whole company, a department by name, or Management only (default)")
    p.add_argument("--home", help="in a brain: its folder relative to the business wing (03_SOP/Sales)")
    p.add_argument("--status", help="Wanted (default), Being written, Live or Dropped (Not us)")
    p.add_argument("--where", help="outside: the system and a link to the folder, never a key")
    p.add_argument("--who-may-see", help="outside: who may see it and how access is given there")
    p.add_argument("--want", action="append", help="a Read first page not written yet, put under this topic")
    p = sub.add_parser("move")
    p.add_argument("vault")
    p.add_argument("--state", required=True)
    p.add_argument("--topic")
    p.add_argument("--from", dest="from_person", help="me or an open_id: move every topic this person keeps")
    p.add_argument("--to", required=True, help="me or an open_id (ou_...)")
    for verb in ("pull", "print"):
        p = sub.add_parser(verb)
        p.add_argument("vault")
        p.add_argument("--state", required=True)
    args = ap.parse_args(argv)
    verbs = {"needs": verb_needs, "set": verb_set, "move": verb_move, "pull": verb_pull, "print": verb_print}
    try:
        return verbs[args.verb](args)
    except NotConnected as exc:
        print("NOT CONNECTED: %s." % exc)
        return EXIT_NOT_CONNECTED
    except Refused as exc:
        print("REFUSED, nothing was written: %s." % exc)
        return EXIT_USAGE
    except reg.LarkError as exc:
        print("STOPPED: Lark refused: %s" % exc)
        print("Next: run the same command again once Lark answers; if it says the login expired, log in again "
              "with the company's lark-cli profile first.")
        return EXIT_LARK


if __name__ == "__main__":
    sys.exit(main())
