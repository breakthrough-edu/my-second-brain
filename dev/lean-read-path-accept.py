#!/usr/bin/env python3
"""
lean-read-path-accept.py: acceptance for the two read-only tools a session
uses to read a vault without walking it by hand.

WHAT THIS PINS
    L  the wikilink check in scripts/checkup.py. Links resolve the way Obsidian
       resolves them (bare name, path suffix, alias, heading, block id, embed,
       an escaped pipe in a table, a link in a frontmatter value, an attachment
       with its extension, case), a dead link is a WARN and never an ERROR, a
       dead target linked from several notes is ONE finding that counts them,
       dead links whose source sits under 98_Archive/ are ONE summary finding
       kept apart from the live ones, and links inside code, placeholders and
       template folders are not judged at all. --json carries every target and
       every source for both groups.
    D  scripts/decisions.py. Active decisions by default, grouped by lane with
       a count, newest first; the title falls back from the first heading to
       the `**Decided:**` line to the filename; --lane, --status, --since,
       --project and --json; a note with broken frontmatter is listed at the
       end instead of crashing the run or vanishing; exit 2 with a plain
       sentence when the vault or its Decisions folder is not there.
    R  both tools are read-only. Every file of the throwaway vault is hashed
       before and after all of the runs above; the hashes must be identical
       and no file may have appeared, in the vault or beside the scripts.

    The fixture is an invented bakery. It is built in a temp directory this
    script deletes; nothing is written to the repo or to any real vault.

RUN
    $ python3 dev/lean-read-path-accept.py

    Offline, standard library only (checkup.py loads PyYAML from the payload's
    own scripts/vendor/ for its schema checks, as it always does). Prints the
    repo's commit id and whether the working tree is clean, then one PASS or
    FAIL line per check. Exit 0 = every check passed; 1 = a failure.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "my-second-brain" / "scripts"
CHECKUP = SCRIPTS / "checkup.py"
DECISIONS = SCRIPTS / "decisions.py"

results = []
SYMLINKS = False  # set by build_vault: whether this machine could create one


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name,
                        ("  (" + str(detail) + ")") if (detail and not ok) else ""))


def git(*args):
    try:
        r = subprocess.run(["git", "-C", str(ROOT)] + list(args),
                           capture_output=True, text=True, encoding="utf-8")
    except OSError as e:
        return 1, str(e)
    return r.returncode, r.stdout.strip()


def print_provenance():
    code, head = git("rev-parse", "HEAD")
    print("commit: %s" % (head if code == 0 else "unknown (git not available)"))
    code, dirty = git("status", "--porcelain")
    if code != 0:
        print("working tree: unknown (git not available)")
    elif dirty:
        print("working tree: NOT clean (%d path(s) changed or untracked)" % len(dirty.splitlines()))
        for ln in dirty.splitlines():
            print("    %s" % ln)
    else:
        print("working tree: clean")
    print()


def run(script, *args):
    # ⛔ The tools run as an owner runs them: with the interpreter free to
    # write its bytecode cache. R4 is only a proof if nothing here stops it.
    env = dict(os.environ)
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env.pop("PYTHONPYCACHEPREFIX", None)
    r = subprocess.run([sys.executable, str(script)] + [str(a) for a in args],
                       capture_output=True, text=True, encoding="utf-8", env=env)
    return r.returncode, r.stdout, r.stderr


def snapshot(base):
    out = {}
    for root, dirs, files in os.walk(str(base)):
        for d in dirs:
            out[os.path.relpath(os.path.join(root, d), str(base)) + os.sep] = "dir"
        for f in files:
            p = os.path.join(root, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, str(base))] = hashlib.sha256(fh.read()).hexdigest()
    return out


# --------------------------------------------------------------------------
# The fixture: an invented bakery's vault.
# --------------------------------------------------------------------------
def write(vault, rel, text, binary=False):
    p = Path(vault) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if binary:
        p.write_bytes(text)
    else:
        p.write_text(text, encoding="utf-8", newline="\n")


def decision(date, status, lane, title=None, body="", project=None, supersedes=None):
    fm = ["---", "cb: decision", "date: %s" % date, "status: %s" % status,
          'domain: "#bakery"', "lane: %s" % lane]
    if project:
        fm.append('project: "[[%s]]"' % project)
    if supersedes:
        fm.append('supersedes: "[[%s]]"' % supersedes)
    fm.append("---")
    out = "\n".join(fm) + "\n\n"
    if title:
        out += "# %s\n\n" % title
    return out + body + "\n"


LONG_DECIDED = ("The morning bake starts at four so the first trays are out before the "
                "school run, and the second oven stays off until the weekend order count "
                "passes sixty loaves.")


# Launch-1 sits beside a named Launch-12: a prefix must not pass for a name.
HOME_LOST = ("03_Personal-Wing/Personal-Projects/Tax-Papers",
             "04_Bakery-Wing/02_Work/Grow/Launch-1",
             "04_Bakery-Wing/02_Work/Run/Oven-Service")


def build_vault(vault):
    D = "02_Command-Base/Decisions/"
    # --- targets that exist
    write(vault, "02_Command-Base/Home.md",
          "# Home\n\nThe directory.\n\n- `02_Work/Build/Storefront/`: the shop\n"
          "- `02_Work/Grow/Launch-12/`: the twelfth launch\n- 项目Night-Market夹\n"
          "- the garden ([[_Garden-Brief|brief]])\n")
    # --- projects: named in Home, missing from it, and folders that are not projects
    for named in ("04_Bakery-Wing/02_Work/Grow/Launch-12", "04_Bakery-Wing/02_Work/Grow/Night-Market",
                  "03_Personal-Wing/Personal-Projects/Garden"):
        write(vault, named + "/note.md", "# Note\n")
    for lost in HOME_LOST:
        write(vault, lost + "/note.md", "# Note\n")
    write(vault, "03_Personal-Wing/Personal-Projects/Garden/_Garden-Brief.md", "# Garden\n")
    write(vault, "04_Bakery-Wing/02_Work/Build/Storefront/Drawings/sketch.md", "# Sketch\n")
    write(vault, "04_Bakery-Wing/02_Work/Build/.cache/x.md", "# x\n")
    write(vault, "98_Archive/02_Work/Build/Closed-Stall/note.md", "# Note\n")
    write(vault, "04_Bakery-Wing/02_Work/Build/Storefront/_Storefront-Brief.md",
          "---\ncb: project\n---\n# Storefront\n\n## Opening hours\n\nSeven to three. ^hours\n")
    write(vault, "04_Bakery-Wing/02_Work/Build/Storefront/Tasks/Paint-The-Door.md",
          '---\ncb: task\nproject: "[[_Storefront-Brief]]"\n---\n# Paint the door\n')
    write(vault, "04_Bakery-Wing/03_SOP/Daily-Bake.md", "# Daily bake\n\n## Proofing\n\nTwo hours.\n")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/_Recipes-Guide.md", "# Recipes guide\n")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/Sourdough-Loaf.md", "# Sourdough loaf\n")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/oven-layout.png", b"\x89PNG not really", binary=True)
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/Price-List.pdf", b"%PDF not really", binary=True)
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/Recipes.base", "views: []\n")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/Shop-Floor.canvas", "{}\n")
    write(vault, "02_Command-Base/Deck.html", "<html></html>\n")
    write(vault, "98_Archive/2024/Old-Menu.md", "# Old menu\n\nRetired. See [[Vanished-Supplier]].\n")
    write(vault, "98_Archive/2024/Old-Prices.md",
          "# Old prices\n\n[[Vanished-Supplier]] and [[Closed-Branch|the branch]] and [[Sourdough-Loaf]].\n")

    # --- a live note whose every link resolves
    write(vault, "01_Daily/2026-03-02.md", """---
cb: journal
project: "[[_Storefront-Brief]]"
related:
  - "[[Daily-Bake]]"
---
# Monday

Bare name: [[Sourdough-Loaf]].
By path: [[04_Bakery-Wing/03_SOP/Daily-Bake]] and [[03_SOP/Daily-Bake.md]].
Short path: [[Recipes/_Recipes-Guide]].
Alias: [[Daily-Bake|the bake]].
Heading: [[Daily-Bake#Proofing]] and with both [[Daily-Bake#Proofing|proofing time]].
Block: [[_Storefront-Brief#^hours]].
Same note: [[#Monday]].
Embed: ![[oven-layout.png]] and ![[Sourdough-Loaf]].
Attachments: [[Price-List.pdf]], [[Deck.html]], [[Recipes.base]], [[Shop-Floor.canvas]].
Case: [[sourdough-loaf]] and [[OVEN-LAYOUT.PNG]] and [[recipes/_recipes-guide]].
Into the archive: [[Old-Menu]].
Relative: [[../02_Command-Base/Home]] and a stale one [[../../Recipes/Sourdough-Loaf]].

| Item | Where |
| --- | --- |
| Loaf | [[Sourdough-Loaf\\|the loaf]] |
| Bake | [[Daily-Bake#Proofing\\|proofing]] |

Inline code is not a link: `[[Not-A-Note-Inline]]` and ``[[Not-A-Note-Double]]``.

```
[[Not-A-Note-Fenced]]
```

~~~text
[[Not-A-Note-Tilde]]
~~~

Placeholders are not links: [[<Project>-Brief]], [[{{CLIENT}}-Guide]], [[]], [[ ]], [[...]], [[..]].

Not links either: a shell test [[ -f Shell-Test-File ]] and [[ -z Shell-Test-Var ]], an index
rows[[0]] and [[12345]], a footnote marker [[^1]]. A number that IS a note resolves: [[2026]].
Composed spelling of a file stored decomposed: [[Caf\u00e9-Menu]]; and the other way: [[Cre\u0300me-Menu]].

<!-- [[Not-A-Note-Html-Comment]] -->
<!--
[[Not-A-Note-Html-Multiline]]
-->
%% [[Not-A-Note-Obsidian-Comment]] %%
%%
[[Not-A-Note-Obsidian-Multiline]]
%%

````markdown
```
[[Not-A-Note-Nested-Inner]]
```
[[Not-A-Note-Nested-After]]
````

After the nested fence a link is judged again: [[Sourdough-Loaf]].
""")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/2026.md", "# The year's recipes\n")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/Cafe\u0301-Menu.md", "# Stored decomposed\n")
    write(vault, "04_Bakery-Wing/01_Assets/Recipes/Cr\u00e8me-Menu.md", "# Stored composed\n")
    write(vault, "01_Daily/2026-03-05.md",
          "# Thursday\n\nAfter a comment the check still looks: <!-- quiet --> [[Dead-After-Comment]].\n"
          "A note behind a linked folder: [[Linked-Supplier-Sheet]].\n")

    # --- dead links in live notes
    write(vault, "01_Daily/2026-03-03.md",
          "# Tuesday\n\n[[Missing-Recipe]] twice: [[Missing-Recipe|again]]. Also [[Ghost-Note#Part]].\n")
    write(vault, "01_Daily/2026-03-04.md",
          "---\ncb: journal\nproject: \"[[_Missing-Brief]]\"\n---\n# Wednesday\n\n"
          "[[missing-recipe]] and ![[lost-photo.png]] and [[Nowhere/Daily-Bake]] and [[Price-List]].\n")
    write(vault, "04_Bakery-Wing/03_SOP/Weekend-Bake.md",
          "# Weekend bake\n\n| Step | Note |\n| --- | --- |\n| 1 | [[Missing-Recipe\\|recipe]] |\n")
    write(vault, "00_Inbox/Scrap.md", "# Scrap\n\n[[Missing-Recipe]] [[Missing-Recipe]] [[Missing-Recipe]]\n")
    write(vault, "00_Inbox/Scrap-Two.md", "# Scrap two\n\n[[Missing-Recipe]]\n")

    # --- folders the content checks skip: dead links here are never reported
    write(vault, "99_Meta/Templates/Task.md", "# Task\n\n[[Template-Only-Target]]\n")
    write(vault, "99_Meta/auto-memory/note.md", "[[Memory-Only-Target]]\n")
    write(vault, ".obsidian/hidden.md", "[[Hidden-Only-Target]]\n")

    # --- a folder outside the vault, linked into it, and a link that loops
    global SYMLINKS
    outside = Path(vault).parent / "outside-supplier-files"
    outside.mkdir()
    (outside / "Linked-Supplier-Sheet.md").write_text("# Supplier sheet\n", encoding="utf-8")
    try:
        os.symlink(str(outside), str(Path(vault) / "04_Bakery-Wing" / "01_Assets" / "Suppliers"),
                   target_is_directory=True)
        os.symlink(str(Path(vault) / "04_Bakery-Wing"),
                   str(Path(vault) / "04_Bakery-Wing" / "01_Assets" / "Loop"),
                   target_is_directory=True)
        SYMLINKS = True
    except (OSError, NotImplementedError, AttributeError):
        SYMLINKS = False

    # --- decisions
    write(vault, D + "_Decisions-Guide.md", "# Decisions guide\n\nHow this room works.\n")
    write(vault, D + "2026-01-10-open-on-sundays.md",
          decision("2026-01-10", "active", "run", "Open on Sundays", "**Decided:** yes.",
                   project="_Storefront-Brief"))
    write(vault, D + "2026-02-20-two-ovens.md",  # saved with a byte order mark
          "\ufeff" + decision("2026-02-20", "active", "build", "Buy the second oven"))
    write(vault, D + "2026-03-01-new-counter.md",
          decision("2026-03-01", "active", "build", "Rebuild the counter in oak ##",
                   project="_Storefront-Brief"))
    write(vault, D + "2026-03-01-awning.md",
          decision("2026-03-01", "active", "build", "Green awning"))
    write(vault, D + "2026-02-01-bake-at-four.md",
          decision("2026-02-01", "active", "deliver", None, "**Decided:** " + LONG_DECIDED))
    write(vault, D + "2026-02-05-no-heading-no-decided.md",
          decision("2026-02-05", "active", "deliver", None,
                   "```\n# not a heading, this is code\n```\nJust prose."))
    write(vault, D + "2025-11-11-flyers.md",
          decision("2025-11-11", "superseded", "grow", "Print flyers"))
    write(vault, D + "2026-01-15-instagram-first.md",
          decision("2026-01-15", "active", "grow", "Instagram first", supersedes="2025-11-11-flyers"))
    write(vault, D + "2025-12-01-christmas-stall.md",
          decision("2025-12-01", "closed", "grow", "Christmas market stall"))
    write(vault, D + "2026-02-10-no-lane.md",
          "---\ncb: decision\ndate: 2026-02-10\nstatus: active\n---\n# A decision with no lane\n")
    # malformed, five ways
    write(vault, D + "2026-02-11-no-frontmatter.md", "# No frontmatter at all\n")
    write(vault, D + "2026-02-12-unclosed.md", "---\ncb: decision\nstatus: active\n\n# Never closed\n")
    write(vault, D + "2026-02-13-bad-status.md",
          "---\ncb: decision\ndate: 2026-02-13\nstatus: maybe\nlane: run\n---\n# Bad status\n")
    write(vault, D + "2026-02-14-bad-date.md",
          "---\ncb: decision\ndate: next week\nstatus: active\nlane: run\n---\n# Bad date\n")
    write(vault, D + "2026-02-15-not-a-decision.md",
          "---\ncb: task\ndate: 2026-02-15\nstatus: active\nlane: run\n---\n# A task in the wrong room\n")


# --------------------------------------------------------------------------
# L: the wikilink check
# --------------------------------------------------------------------------
def block_l(vault):
    code, out, err = run(CHECKUP, vault, "--json")
    check("L1 checkup --json runs and exits 0", code == 0, err[-300:])
    try:
        rep = json.loads(out)
    except ValueError as e:
        check("L2 checkup --json is JSON", False, e)
        return
    check("L2 checkup --json is JSON", True)
    f = rep["findings"]
    crashed = [x for x in f if x["check"] == "check-crashed"]
    check("L3 no check crashed", not crashed, crashed)
    live = [x for x in f if x["check"] == "wikilinks"]
    arch = [x for x in f if x["check"] == "wikilinks-archive"]
    by = {x["detail"]["target"].lower(): x for x in live}
    row = [c for c in rep["checks"] if c["label"] == "Wikilinks"]
    check("L4 the check is wired into run() as its own row", len(row) == 1, rep["checks"])
    check("L5 every wikilink finding is WARN, none ERROR",
          (live + arch) and all(x["severity"] == "WARN" for x in live + arch))

    expected = {"missing-recipe", "ghost-note", "_missing-brief", "lost-photo.png",
                "nowhere/daily-bake", "price-list", "dead-after-comment"}
    if not SYMLINKS:
        expected.add("linked-supplier-sheet")
    check("L6 the live dead targets are exactly the seven planted", set(by) == expected,
          sorted(set(by) ^ expected))
    resolved = ["sourdough-loaf", "daily-bake", "_storefront-brief", "oven-layout.png",
                "price-list.pdf", "deck.html", "recipes.base", "shop-floor.canvas",
                "old-menu", "recipes/_recipes-guide", "03_sop/daily-bake.md",
                "04_bakery-wing/03_sop/daily-bake", "../02_command-base/home",
                "../../recipes/sourdough-loaf"]
    wrongly = [t for t in resolved if t in by]
    check("L7 bare name, path, alias, heading, block, embed, attachment, case, relative all resolve",
          not wrongly, wrongly)
    all_sources = {s["path"] for x in live for s in x["detail"]["sources"]}
    check("L8 the all-live note has no finding against it (escaped pipes and frontmatter included)",
          "01_Daily/2026-03-02.md" not in all_sources, sorted(all_sources))
    blob = json.dumps(rep)
    code_links = [t for t in ("Not-A-Note-Inline", "Not-A-Note-Double", "Not-A-Note-Fenced",
                              "Not-A-Note-Tilde") if t in blob]
    check("L9 links in inline code and fenced blocks are ignored", not code_links, code_links)
    placeholders = [t for t in ("<Project>", "{{CLIENT}}") if t in blob]
    check("L10 placeholders and empty links are ignored",
          not placeholders and not any(t in by for t in ("", " ", "...", "..")), placeholders)
    skipped = [t for t in ("Template-Only-Target", "Memory-Only-Target", "Hidden-Only-Target") if t in blob]
    check("L11 template, machine and dot folders are not judged", not skipped, skipped)

    shell = [t for t in ("Shell-Test-File", "Shell-Test-Var") if t in blob]
    check("L29 a shell test written in prose is not a link", not shell, shell)
    check("L30 a bare number and a footnote marker are not links when no file answers",
          not any(t in by for t in ("0", "12345", "^1")), sorted(by))
    check("L31 a bare number that is a note's name still resolves (2026.md exists)", "2026" not in by)
    comments = [t for t in ("Not-A-Note-Html-Comment", "Not-A-Note-Html-Multiline",
                            "Not-A-Note-Obsidian-Comment", "Not-A-Note-Obsidian-Multiline") if t in blob]
    check("L32 links inside HTML and Obsidian comments are ignored, a link after one is not",
          not comments and "dead-after-comment" in by, comments)
    nested = [t for t in ("Not-A-Note-Nested-Inner", "Not-A-Note-Nested-After") if t in blob]
    check("L33 a three-backtick block inside a four-backtick fence stays code", not nested, nested)
    check("L34 a composed link finds a decomposed file name, and the other way round",
          not any("menu" in t for t in by), [t for t in by if "menu" in t])
    if SYMLINKS:
        check("L35 a note behind a linked folder is a live target, and a link loop does not hang the walk",
              "linked-supplier-sheet" not in by)
    else:
        print("SKIP  L35 (a note behind a linked folder): this machine cannot create a symlink")

    mr = by.get("missing-recipe", {}).get("detail", {})
    check("L12 one dead target from several notes is ONE finding",
          sum(1 for x in live if x["detail"]["target"].lower() == "missing-recipe") == 1)
    check("L13 it counts five notes and eight links, case folded together",
          mr.get("notes") == 5 and mr.get("links") == 8, (mr.get("notes"), mr.get("links")))
    check("L14 --json names every source of that target",
          {s["path"] for s in mr.get("sources", [])} ==
          {"00_Inbox/Scrap.md", "00_Inbox/Scrap-Two.md", "01_Daily/2026-03-03.md",
           "01_Daily/2026-03-04.md", "04_Bakery-Wing/03_SOP/Weekend-Bake.md"})
    msg = by.get("missing-recipe", {}).get("message", "")
    check("L15 its report line names the first few sources and counts the rest",
          "5 note(s)" in msg and "and 2 more" in msg and msg.count(".md") == 3, msg)
    check("L16 a dead link in a frontmatter value is found",
          by.get("_missing-brief", {}).get("detail", {}).get("sources", [{}])[0].get("path")
          == "01_Daily/2026-03-04.md")
    check("L17 a dead embed and a path that ends nowhere are found; a heading is not validated",
          "lost-photo.png" in by and "nowhere/daily-bake" in by
          and by.get("ghost-note", {}).get("detail", {}).get("target") == "Ghost-Note")
    check("L18 an attachment linked without its extension is dead (only markdown drops it)",
          "price-list" in by)
    check("L19 the most linked dead target comes first", live and live[0] is by.get("missing-recipe"))

    check("L20 archive dead links are ONE summary finding", len(arch) == 1, len(arch))
    ad = arch[0]["detail"] if arch else {}
    check("L21 it counts three dead links in two source notes",
          ad.get("dead_links") == 3 and ad.get("source_notes") == 2 and ad.get("dead_targets") == 2, ad)
    check("L22 --json carries every archive target and source",
          {t["target"]: {s["path"] for s in t["sources"]} for t in ad.get("targets", [])} ==
          {"Vanished-Supplier": {"98_Archive/2024/Old-Menu.md", "98_Archive/2024/Old-Prices.md"},
           "Closed-Branch": {"98_Archive/2024/Old-Prices.md"}})
    check("L23 archive sources stay out of the live group, and archive targets too",
          not any(p.startswith("98_Archive") for p in all_sources)
          and "vanished-supplier" not in by and "closed-branch" not in by)
    check("L24 the live findings come before the archive summary",
          f.index(live[-1]) < f.index(arch[0]) if (live and arch) else False)

    code, text, err = run(CHECKUP, vault)
    check("L25 the text report runs and exits 0", code == 0, err[-300:])
    check("L26 the text report has one line per dead target and one archive line",
          text.count("[wikilinks] dead link [[") == len(by) and text.count("[wikilinks-archive]") == 1)
    order = [ln.split("[[")[1].split("]]")[0].lower() for ln in text.splitlines()
             if "[wikilinks] dead link [[" in ln]
    check("L36 the text report lists dead targets most linked first, the same order as --json",
          order == [x["detail"]["target"].lower() for x in live] and order[:1] == ["missing-recipe"], order)
    check("L27 the archive line says the count and that history is not repaired",
          "3 dead link(s) to 2 target(s) in 2 note(s) under 98_Archive/" in text
          and "not repaired" in text)
    check("L28 the report still ends on its read-only line",
          "Report-only: nothing in the vault was changed." in text)


# --------------------------------------------------------------------------
# D: the decisions list
# --------------------------------------------------------------------------
def block_h(vault, empty):
    """Projects that Home.md does not name."""
    code, out, err = run(CHECKUP, vault, "--json")
    rep = json.loads(out)
    got = [x for x in rep["findings"] if x["check"] == "home-directory"]
    row = [c for c in rep["checks"] if c["label"] == "Projects named in Home"]
    check("H1 the check is wired in as its own row", len(row) == 1, rep["checks"])
    check("H2 exactly the three planted projects are reported, and a prefix is not a name",
          sorted(x["path"] for x in got) == sorted(HOME_LOST), [x["path"] for x in got])
    check("H3 every one is WARN", bool(got) and all(x["severity"] == "WARN" for x in got), got)
    code, out, err = run(CHECKUP, empty, "--json")
    rep = json.loads(out)
    check("H4 a vault with no Home.md gets a note, not a finding and not a crash",
          code == 0 and not [x for x in rep["findings"] if x["check"] in ("home-directory", "check-crashed")]
          and any("projects not checked" in str(c.get("note")) for c in rep["checks"]), rep["checks"])


def block_d(vault, empty):
    code, out, err = run(DECISIONS, vault)
    check("D1 decisions.py runs and exits 0", code == 0, err[-300:])
    lines = out.splitlines()

    def lane_block(name):
        got, on = [], False
        for ln in lines:
            if ln and not ln.startswith(" "):
                on = ln.startswith(name + " (")
                continue
            if on and ln.strip():
                got.append(ln)
        return got

    heads = [ln for ln in lines if ln and not ln.startswith(" ") and ln.endswith(")")
             and not ln.startswith("Decisions:") and not ln.startswith("Not readable")]
    check("D2 default is the active decisions, eight of them", lines and lines[0].startswith("Decisions: 8 (status active)"),
          lines[:1])
    check("D3 grouped by lane, lanes sorted, each with its count, no-lane last",
          heads == ["build (3)", "deliver (2)", "grow (1)", "run (1)", "(no lane) (1)"], heads)
    build = lane_block("build")
    check("D4 newest first inside a lane, filename settling a tie",
          [ln.split("(")[-1].rstrip(")") for ln in build] ==
          ["2026-03-01-awning.md", "2026-03-01-new-counter.md", "2026-02-20-two-ovens.md"], build)
    check("D5 one line per decision: date, title, filename",
          "  2026-02-20  Buy the second oven  (2026-02-20-two-ovens.md)" in lines)
    check("D26 a note that starts with a byte order mark reads as a normal decision",
          any("(2026-02-20-two-ovens.md)" in ln for ln in build))
    check("D6 closing hashes of a heading are not part of the title",
          "  2026-03-01  Rebuild the counter in oak  (2026-03-01-new-counter.md)" in lines)
    deliver = lane_block("deliver")
    decided = [ln for ln in deliver if "bake-at-four" in ln]
    title = decided[0].split("  ")[2] if decided else ""
    check("D7 with no heading the title is the Decided line, trimmed to about 100 characters",
          title.startswith("The morning bake starts at four") and title.endswith("...") and len(title) <= 100,
          title)
    check("D8 with neither, the title is the filename slug (a # inside code is not a heading)",
          "  2026-02-05  2026-02-05-no-heading-no-decided  (2026-02-05-no-heading-no-decided.md)" in lines)
    check("D9 superseded and closed decisions are not in the default list",
          "flyers" not in out and "christmas" not in out)
    tail = out.split("Not readable as a decision (5)")
    check("D10 the five malformed notes are listed at the end under their own heading",
          len(tail) == 2 and all(n in tail[1] for n in (
              "2026-02-11-no-frontmatter.md", "2026-02-12-unclosed.md", "2026-02-13-bad-status.md",
              "2026-02-14-bad-date.md", "2026-02-15-not-a-decision.md"))
          and "build (" not in tail[1], out[-400:])
    check("D11 each one says why in plain words",
          len(tail) == 2 and "no frontmatter block" in tail[1] and "`status` is `maybe`" in tail[1]
          and "`date` is `next week`" in tail[1] and "`cb` is `task`" in tail[1])
    check("D12 the folder's guide is neither a decision nor malformed", "_Decisions-Guide" not in out)

    code, out, _ = run(DECISIONS, vault, "--lane", "Build")
    check("D13 --lane keeps one lane, whatever the case",
          code == 0 and out.startswith("Decisions: 3 (status active, lane build)")
          and "deliver (" not in out and "build (3)" in out, out[:200])
    code, out, _ = run(DECISIONS, vault, "--status", "all")
    check("D14 --status all lists all ten and marks each line's status",
          code == 0 and out.startswith("Decisions: 10 (status all)") and "grow (3)" in out
          and "(2025-11-11-flyers.md)  [superseded]" in out
          and "(2025-12-01-christmas-stall.md)  [closed]" in out
          and "(2026-01-15-instagram-first.md)  [active]" in out, out[:300])
    code, out, _ = run(DECISIONS, vault, "--status", "superseded")
    check("D15 --status superseded lists the one", code == 0 and out.startswith("Decisions: 1 ")
          and "flyers" in out and "instagram" not in out)
    code, out, _ = run(DECISIONS, vault, "--status", "closed")
    check("D16 --status closed lists the one", code == 0 and out.startswith("Decisions: 1 ")
          and "christmas" in out)
    code, out, _ = run(DECISIONS, vault, "--since", "2026-02-20")
    check("D17 --since keeps that day and later",
          code == 0 and out.startswith("Decisions: 3 ") and "two-ovens" in out
          and "new-counter" in out and "awning" in out and "bake-at-four" not in out, out[:300])
    code, out, err = run(DECISIONS, vault, "--since", "last month")
    check("D18 a --since that is not a date is refused in plain words",
          code == 2 and "YYYY-MM-DD" in err, (code, err[-200:]))
    code, out, _ = run(DECISIONS, vault, "--project", "storefront")
    check("D19 --project matches text inside the project link",
          code == 0 and out.startswith("Decisions: 2 ") and "open-on-sundays" in out and "new-counter" in out)
    code, out, _ = run(DECISIONS, vault, "--lane", "bread")
    check("D20 a filter that matches nothing says so and still exits 0",
          code == 0 and "No decision matches." in out)

    code, out, err = run(DECISIONS, vault, "--json", "--status", "all", "--lane", "grow")
    try:
        j = json.loads(out)
    except ValueError:
        j = None
    check("D21 --json is JSON and exits 0", code == 0 and j is not None, err[-200:])
    j = j or {}
    rows = (j.get("lanes") or [{}])[0].get("decisions", [])
    check("D22 --json carries the same list, newest first, with status, project and supersedes",
          j.get("total") == 3 and [l["lane"] for l in j.get("lanes", [])] == ["grow"]
          and [r["file"] for r in rows] == ["2026-01-15-instagram-first.md",
                                           "2025-12-01-christmas-stall.md", "2025-11-11-flyers.md"]
          and rows[0]["supersedes"] == "[[2025-11-11-flyers]]" and rows[2]["status"] == "superseded"
          and rows[0]["path"] == "02_Command-Base/Decisions/2026-01-15-instagram-first.md", rows)
    check("D23 --json lists the malformed notes too, filters or not",
          len(j.get("unreadable", [])) == 5 and all(u.get("reason") for u in j.get("unreadable", [])))

    code, out, err = run(DECISIONS, Path(str(vault)) / "no-such-vault")
    check("D24 a missing vault exits 2 with a plain sentence",
          code == 2 and "there is no vault folder" in err and "Traceback" not in err, (code, err[-200:]))
    code, out, err = run(DECISIONS, empty)
    check("D25 a vault with no Decisions folder exits 2 with a plain sentence",
          code == 2 and "no 02_Command-Base/Decisions folder" in err and "Traceback" not in err,
          (code, err[-200:]))


def main():
    print("lean-read-path-accept.py")
    print_provenance()
    tmp = Path(tempfile.mkdtemp(prefix="lean-read-path-"))
    try:
        vault = tmp / "vault"
        empty = tmp / "empty"
        vault.mkdir()
        (empty / "00_Inbox").mkdir(parents=True)
        build_vault(vault)
        before = snapshot(tmp)
        scripts_before = snapshot(SCRIPTS)
        block_l(vault)
        block_h(vault, empty)
        block_d(vault, empty)
        after = snapshot(tmp)
        check("R1 no file of the throwaway vault changed",
              all(after.get(k) == v for k, v in before.items()),
              [k for k, v in before.items() if after.get(k) != v][:5])
        check("R2 no file or folder appeared beside it", set(after) == set(before),
              sorted(set(after) ^ set(before))[:5])
        check("R3 the snapshot is not empty (it hashed the fixture it claims to)",
              sum(1 for v in before.values() if v != "dir") >= 30,
              sum(1 for v in before.values() if v != "dir"))
        check("R4 nothing appeared or changed beside the scripts either",
              snapshot(SCRIPTS) == scripts_before)
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)
    failed = [r for r in results if not r[1]]
    print("\n%d/%d passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
