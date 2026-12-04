#!/usr/bin/env python3
"""
station6-accept.py - acceptance for Station 6 (HCOS build step 4). No network.

Parts
  M  the move (U33): the payload's breakthrough-base-schema-design carries
     every file of breakthrough-database-skills @ 707ebff; only the files this
     step edits differ, and each still holds the original text it was given
     to keep. Reads that repo with `git show` only; never writes to it.
  P  the standalone print: on a throwaway clone of breakthrough-database-skills,
     --check sees the difference, the print makes the folder the payload's,
     the sibling skill and the repo's own files stay byte-identical, and a
     non-clone or a dirty tree is refused.
  I  the SOP entry: sop_intake.py on the demo SOP asks nothing the SOP
     answered, asks what it left open, agrees with sopflow.py's reading of the
     same tables, and handles an SOP without a vault and one without Records.
  A  record-name alignment: align_records.py check / apply on a copy of the
     demo SOP: rename, two tables, a column; refusals write nothing; the step
     tables never change; sopflow.py reads the aligned note with no error.
  A2 core acceptance round 1's SOP: a view, a column, a Mirror (F2, F4, F7).
  U  Plan U35: a Data Hub of copies only.
  B  core acceptance round 2 (F1, F3, F4, F6): run 2's SOP after the owner
     said yes to orders being born in Lark. align check fails on the Source
     table no record names; apply refuses to write a false SOP; the SOP is
     revised (born-in-data-hub, after the After step is written by hand);
     then it aligns, sopflow reads it clean, and the texts say so.
  C  Plan U36 (core r2 F2, as ruled): an approval with one condition,
     `when <formula checkbox column>`, through the fake lark-cli: a valid
     line, then each way it is written wrong (a missing column, a column of
     another kind, a checkbox a person ticks, a formula that is not true or
     false, two conditions), each refused or failed closed, never skipped;
     then Lim's case through Station 6 (register, built-state, sopflow).
     Core r3 F1: a checkbox a person ticks, wrapped in a formula, is refused
     too; Lim's condition reads an input worked out from the data; and the
     texts say who fills what the formula reads (F1), how CP7 reports and
     whose number CP8 expects (F2), no stand-in and a repeated approval (F4).
  N  core r3 F3: born-in-data-hub --insert-after writes the new After step
     itself and renumbers the After, the Data flow and the note's `After step N`
     (dry run first, refusals write nothing). Under U43 and U44 (re-homed by
     the check map, kept outside this repo) the map is the Studio page: each fixture's
     old map is converted once with `render --convert`, board.json beside it
     is never written by Station 6, the page is reprinted from the note, a new
     step is placed by itself (LAYOUT-AUTO-PLACED), and nobody edits it by hand.
  R  registry calls through the fake lark-cli: register-table and
     remove-default-table, every refusal leaving the registry as it was, the
     read-back, a rerun, and a fault sweep over every lark-cli call of a
     register (blip / outage / lost): no traceback, never a false PASS.
  S  station-6.md names every command it relies on, and each one exists.

Usage: python3 dev/station6-accept.py [--dbs <breakthrough-database-skills clone>]
Exit 0 only when every check passes.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PAYLOAD = REPO / "my-second-brain"
SKILL = PAYLOAD / "skills" / "breakthrough-base-schema-design"
INTAKE = SKILL / "scripts" / "sop_intake.py"
ALIGN = PAYLOAD / "scripts" / "station-6" / "align_records.py"
REGISTRY = PAYLOAD / "scripts" / "registry" / "registry.py"
SOPFLOW = PAYLOAD / "skills" / "breakthrough-sop-builder" / "scripts" / "sopflow.py"
PRINT = REPO / "dev" / "print-standalone-schema-design.py"
FAKE = REPO / "dev" / "fixtures" / "registry" / "fake-lark-cli.py"
NTH = REPO / "dev" / "fixtures" / "registry" / "nth-fail-lark-cli.py"
DEMO = REPO / "dev" / "fixtures" / "sop-flow" / "vault" / "04_Demo-Business-Wing" / "03_SOP" / "接单到收款.md"
# Core acceptance round 1, run 1: the SOP and map exactly as the runner had them before alignment
LIM = REPO / "dev" / "fixtures" / "station-6" / "lim" / "Order-to-Payment.md"
# Core acceptance round 2, run 2: the SOP, map and built-state as filed, owner said yes to orders in Lark
LIM2 = REPO / "dev" / "fixtures" / "station-6" / "lim-r2" / "Order-to-Payment.md"
LIM_FIELDS = ["Amount", "Customer", "Days Overdue", "Due Date", "Last Synced", "Outstanding", "Remark",
              "Source Ref", "Sync Note", "Sync Status"]
STATION = PAYLOAD / "references" / "station-6.md"
MOVED_FROM = "707ebff"
EDITED = {"SKILL.md", "references/blueprint-and-build.md", "references/data-hub-roles.md",
          "references/plan-sheet.md", "references/lark-mechanics.md"}
ADDED = {"references/from-sop.md", "scripts/sop_intake.py"}

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, ("  (%s)" % (detail,)) if detail else ""))


def run(cmd, env=None, cwd=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env, cwd=cwd)
    return p.returncode, p.stdout + p.stderr


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def tree_md5(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__")]
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root)] = md5(p)
    return out


# ---------------------------------------------------------------- M

def part_m(dbs):
    print("M  the move is whole")
    if not dbs or not (Path(dbs) / ".git").exists():
        check("M breakthrough-database-skills clone found", False, "pass --dbs <clone>")
        return
    code, out = run(["git", "-C", dbs, "ls-tree", "-r", "--name-only", MOVED_FROM, "breakthrough-base-schema-design"])
    orig = [l.split("/", 1)[1] for l in out.split() if l.startswith("breakthrough-base-schema-design/")]
    check("M %s lists the skill's files" % MOVED_FROM, code == 0 and len(orig) == 8, "%d files" % len(orig))
    have = {str(p.relative_to(SKILL)) for p in SKILL.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    check("M every original file is in the payload", set(orig) <= have, ", ".join(sorted(set(orig) - have)))
    check("M the payload adds exactly the SOP entry", have - set(orig) == ADDED, ", ".join(sorted(have - set(orig))))
    for f in orig:
        code, text = run(["git", "-C", dbs, "show", "%s:breakthrough-base-schema-design/%s" % (MOVED_FROM, f)])
        mine = (SKILL / f).read_text(encoding="utf-8")
        if f not in EDITED:
            check("M %s byte-identical" % f, code == 0 and mine == text)
        else:
            # every original line is kept, except the few this step rewrote on purpose
            lost = [l for l in text.splitlines() if l.strip() and l not in mine.splitlines()]
            allowed = {"SKILL.md": 4, "references/blueprint-and-build.md": 1,
                       "references/plan-sheet.md": 2, "references/data-hub-roles.md": 1,
                       "references/lark-mechanics.md": 0}[f]
            check("M %s keeps its original text (%d line(s) rewritten, at most %d)" % (f, len(lost), allowed),
                  len(lost) <= allowed and mine != text, "; ".join(l[:50] for l in lost))
    links = re.findall(r"\]\((references/[^)]+)\)", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
    check("M every reference SKILL.md links exists", links and all((SKILL / l).exists() for l in links),
          ", ".join(l for l in links if not (SKILL / l).exists()))
    sk = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    check("M SKILL.md routes an SOP to from-sop.md and the intake script",
          "references/from-sop.md" in sk and "sop_intake.py" in sk)
    roles = (SKILL / "references" / "data-hub-roles.md").read_text(encoding="utf-8")
    bp = (SKILL / "references" / "blueprint-and-build.md").read_text(encoding="utf-8")
    check("M State column: dropped when the caller keeps a registry (U8)",
          "read from the registry, never written here" in roles and "drop the State column" in bp)
    ps = (SKILL / "references" / "plan-sheet.md").read_text(encoding="utf-8")
    check("M Plan Sheet carries a caller's steps word for word", "Steps added by the caller" in ps)


# ---------------------------------------------------------------- P

def part_p(dbs, tmp):
    print("P  the standalone print")
    if not dbs:
        check("P breakthrough-database-skills clone found", False)
        return
    t = os.path.join(tmp, "dbs")
    run(["git", "clone", "-q", dbs, t])
    before = tree_md5(t)
    code, out = run([sys.executable, PRINT, "--target", t, "--check"])
    check("P --check sees the payload differ (exit 1), writes nothing", code == 1 and tree_md5(t) == before, out.strip().splitlines()[-1])
    code, out = run([sys.executable, PRINT, "--target", t])
    check("P print exits 0 and reads back identical", code == 0 and "read back identical" in out, out.strip().splitlines()[-1])
    code, _ = run([sys.executable, PRINT, "--target", t, "--check", "--force"])
    check("P --check after the print: identical (exit 0)", code == 0)
    after = tree_md5(t)
    outside = {k: v for k, v in before.items() if not k.startswith("breakthrough-base-schema-design/")}
    check("P nothing outside the skill folder changed (dashboard skill, README, LICENSE)",
          all(after.get(k) == v for k, v in outside.items()) and
          not [k for k in after if k not in before and not k.startswith("breakthrough-base-schema-design/")])
    printed = {k[len("breakthrough-base-schema-design/"):]: v for k, v in after.items() if k.startswith("breakthrough-base-schema-design/")}
    check("P the printed folder is the payload, file for file", printed == tree_md5(SKILL))
    code, _ = run([sys.executable, PRINT, "--target", t])
    check("P refuses a dirty tree without --force (exit 2)", code == 2)
    empty = os.path.join(tmp, "notaclone")
    os.makedirs(os.path.join(empty, "breakthrough-base-schema-design"))
    Path(empty, "breakthrough-base-schema-design", "SKILL.md").write_text("x")
    code, _ = run([sys.executable, PRINT, "--target", empty])
    check("P refuses a folder without the sibling skill (exit 2)", code == 2)
    code, out = run(["git", "-C", dbs, "status", "--porcelain"])
    check("P the real breakthrough-database-skills clone was not touched", code == 0 and not out.strip())


# ---------------------------------------------------------------- I

NO_VAULT_SOP = """---
type: sop
owner: Ana
---

# 报名到上课

## When this runs

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 | 学员在 Google Form 报名 | Ana | Ana | - | - | 名单多一行 | - |
| 2 | 收款后在 Excel 记一笔 | Ana | Ana | - | - | Excel 有那一笔 | - |

## After

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 | 学员在 Google Form 报名 | Ana | Ana | - | - | 名单多一行 | - |
| 2 | 收款后在 Excel 记一笔 | Ana | Ana | - | - | Excel 有那一笔 | - |

## Data flow

| Step | Writes | Reads | Class |
|---|---|---|---|
| 1 | creates 报名 | - | - |
| 2 | creates 收款 | 报名 | money |

## Records

| Record | Born in |
|---|---|
| 报名 | Google Form |
| 收款 | 收款 Excel |
"""


def intake(paths):
    code, out = run([sys.executable, INTAKE] + list(paths) + ["--json"])
    return code, (json.loads(out) if code == 0 else out)


def part_i(tmp):
    print("I  the SOP entry asks nothing the SOP answered")
    code, d = intake([DEMO])
    check("I intake reads the demo SOP (exit 0)", code == 0, "" if code == 0 else d[:200])
    if code != 0:
        return
    ans = {a["id"] for a in d["answered"]}
    opn = [q["id"] for q in d["open"]]
    check("I nothing is both answered and asked", not (ans & set(opn)), ", ".join(ans & set(opn)))
    for qid in ("unit", "stages:接单到收款", "people:接单到收款", "systems", "money_in",
                "home:Order", "home:Delivery", "home:Invoice", "home:Payment", "home:Bank transaction",
                "route:Invoice", "route:Payment", "data_owner:Invoice", "request_route:Invoice",
                "data_owner:Payment", "request_route:Payment"):
        check("I answered by the SOP, never asked: %s" % qid, qid in ans and qid not in opn)
    texts = " ".join(q["ask"] for q in d["open"]).lower()
    for phrase in ("invoice number", "who moves", "which software", "what are the states", "who inside",
                   "where is it born", "how do you charge"):
        check("I no open question asks %r" % phrase, phrase not in texts)
    for qid in ("money_out", "sync_owner:Invoice", "sync_owner:Payment", "match_key:Invoice", "metrics", "freshness"):
        check("I left open by the SOP, asked: %s" % qid, qid in opn)
    check("I no match key for Payment (it ties to Invoice inside the accounting software)", "match_key:Payment" not in opn)
    check("I the numbers part comes last", opn[-2:] == ["metrics", "freshness"], ", ".join(opn))
    check("I spine read off the SOP is Order", d["spine"] == "Order")
    roles = {r["name"]: r["role"] for r in d["records"]}
    check("I roles: Order, Delivery Source; Invoice, Payment Mirror; Bank transaction outside",
          roles == {"Order": "Source", "Delivery": "Source", "Invoice": "Mirror", "Payment": "Mirror",
                    "Bank transaction": "Outside"}, json.dumps(roles, ensure_ascii=False))
    seeds = next(q["why"] for q in d["open"] if q["id"] == "metrics")
    check("I the Monday number is seeded from steps that only read (step 9)", "step 9 reads Invoice, Payment" in seeds)
    # agrees with sopflow's reading of the same tables
    sys.path.insert(0, str(SOPFLOW.parent))
    import importlib
    sopflow = importlib.import_module("sopflow")
    note = sopflow.Note(str(DEMO))
    theirs = sorted((r["name"], r["born_in"], r["route"]) for r in note.records)
    mine = sorted((r["name"], r["born_in"], r["route"]) for r in d["records"])
    check("I records read the same as sopflow.py", theirs == mine)
    tw = {(f["n"], w["verb"], w["record"], w["field"]) for f in note.flow for w in f["writes"]}
    mw = set()
    for r in d["records"]:
        mw |= {(s, "creates", r["name"], None) for s in r["created_at"]}
        mw |= {(c["step"], "changes", r["name"], c["field"]) for c in r["changed"]}
    check("I writes read the same as sopflow.py", tw == mw, str(tw ^ mw))
    # an SOP made without a vault
    p = os.path.join(tmp, "novault.md")
    Path(p).write_text(NO_VAULT_SOP, encoding="utf-8")
    code, d2 = intake([p])
    check("I an SOP without a vault reads (exit 0)", code == 0)
    if code == 0:
        opn2 = [q["id"] for q in d2["open"]]
        check("I without a vault: asks whether each place issues the number",
              "home_kind:报名" in opn2 and "home_kind:收款" in opn2)
        check("I without a vault: still never asks where it lives", not any(q.startswith("lives:") for q in opn2)
              and "lives:报名" in {a["id"] for a in d2["answered"]})
    # an SOP without Records
    bare = os.path.join(tmp, "bare.md")
    Path(bare).write_text("---\ntype: sop\n---\n\n# X\n\n| # | Step | R |\n|---|---|---|\n| 1 | do | A |\n", encoding="utf-8")
    code, out = run([sys.executable, INTAKE, bare])
    check("I an SOP without Records: exit 1, says the full interview runs", code == 1 and "full interview" in out)
    code, out = run([sys.executable, INTAKE, DEMO])
    check("I plain output says the answered list is never asked", code == 0 and "never ask it" in out)


# ---------------------------------------------------------------- A

def built_state(path, names):
    Path(path).write_text(json.dumps({"built_state_version": 1, "read_at": "2026-11-13", "registry_schema": 1,
                                      "tables": [{"name": n, "approvals": []} for n in names],
                                      "machines": []}, ensure_ascii=False), encoding="utf-8")


def outside_tables(text):
    """The note minus `## Records` and `## Data flow`: what align must never touch."""
    out, cur = [], ""
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1).strip().lower()
        if cur not in ("records", "data flow"):
            out.append(line)
    return out


BOARDS = REPO / "dev" / "fixtures" / "sop-studio" / "boards"


def new_page(sop, flow, board_src, vault=None):
    """The closet as filed under U44: board.json beside the map, and the fixture's old map
    converted once with render --convert (contract 13.17 item 5), so the map is the Studio page."""
    shutil.copy(board_src, Path(flow).parent / "board.json")
    return run([sys.executable, SOPFLOW, "render", sop, flow, "--convert"] + (["--vault", vault] if vault else []))


def page_data(flow):
    m = re.search(r'<script type="application/json" id="studio-data">(.*?)</script>', Path(flow).read_text(encoding="utf-8"), re.S)
    return json.loads(m.group(1).replace("<\\/", "</")) if m else {}


def findings_of(flow):
    return (page_data(flow).get("printed") or {}).get("findings", [])


def blocking(fl):
    return [(f.get("rule"), f.get("target")) for f in fl if f.get("severity") in ("floor", "warn")]


def page_code(flow):
    return re.sub(r'<script type="application/json" id="studio-data">.*?</script>', "", Path(flow).read_text(encoding="utf-8"), flags=re.S)


def part_a(tmp):
    print("A  record-name alignment")
    bs = os.path.join(tmp, "bs.json")
    built_state(bs, ["Orders", "Invoices", "Payments", "Order Lines"])
    avault = os.path.join(tmp, "a-vault")
    shutil.copytree(DEMO.parents[2], avault)
    sop = os.path.join(avault, DEMO.relative_to(DEMO.parents[2]))
    flow = os.path.join(os.path.splitext(sop)[0], "flow.html")
    board = os.path.join(os.path.dirname(flow), "board.json")
    code, out = new_page(sop, flow, BOARDS / "main.board.json", avault)
    check("A setup: the fixture's old map converts to the Studio page (render --convert)", code == 0 and page_data(flow), out[-300:])
    orig = Path(sop).read_text(encoding="utf-8")
    orig_flow, orig_board = md5(flow), md5(board)
    code, out = run([sys.executable, ALIGN, "check", sop, "--built-state", bs])
    check("A check: owner's names are not tables yet (exit 1), the four ways out printed",
          code == 1 and "two tables" in out and "a column" in out and '<table> [<view>]' in out)
    check("A check: a record with route none needs no table", "Bank transaction       stays in 网上银行" in out)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Order=Ordrs"])
    check("A apply refuses a target that is not a registered table, writes nothing",
          code == 2 and Path(sop).read_text(encoding="utf-8") == orig)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Order=Orders+Order Lines"])
    check("A two tables with a changed field and no --field-map: refused, names the field, writes nothing",
          code == 2 and "送货日期" in out and Path(sop).read_text(encoding="utf-8") == orig)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Quote=Orders"])
    check("A apply refuses a record the SOP does not have", code == 2 and Path(sop).read_text(encoding="utf-8") == orig)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--dry-run",
                     "--map", "Order=Orders", "--map", "Delivery=Orders (签收照片)",
                     "--map", "Invoice=Invoices", "--map", "Payment=Payments"])
    check("A --dry-run prints the tables and writes nothing (note, page and board.json)", code == 0 and "| Orders | Data Hub | - |" in out
          and Path(sop).read_text(encoding="utf-8") == orig and md5(flow) == orig_flow and md5(board) == orig_board)
    page_code_before = page_code(flow)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--vault", avault,
                     "--map", "Order=Orders", "--map", "Delivery=Orders (签收照片)",
                     "--map", "Invoice=Invoices", "--map", "Payment=Payments"])
    new = Path(sop).read_text(encoding="utf-8")
    check("A apply: rename + column, ends 'Aligned' (exit 0)", code == 0 and "Aligned" in out)
    recs = sorted(r["name"] for r in (page_data(flow).get("board") or {}).get("records", []))
    fl = findings_of(flow)
    check("A [ST6-010, O7] apply reprints the page from the aligned note: the new record names, board.json untouched, no floor or warn",
          recs == sorted(["Bank transaction", "Invoices", "Orders", "Payments"]) and md5(board) == orig_board and not blocking(fl),
          (recs, blocking(fl)))
    check("A [ST6-011, U43] no MAP line: the column's box is derived from Records, so Delivery's box is simply gone",
          "MAP" not in out and "Delivery" not in recs)
    check("A [ST6-012] nothing but the note and the page's data block changed: board.json and the page's code byte for byte",
          md5(board) == orig_board and page_code(flow) == page_code_before)
    check("A the step tables and everything outside the two data tables are unchanged",
          outside_tables(new) == outside_tables(orig))
    check("A a column: Delivery leaves Records, its write becomes changes Orders (签收照片)",
          "| Delivery |" not in new and "| 5 | Gate bot | changes Orders (签收照片) | - | - |" in new)
    check("A reads renamed and de-duplicated (step 6 reads Orders once); the Session's invoice is still made in the software",
          "| 6 | Session | creates Invoices in [[会计软件]] | Orders | money |" in new)
    check("A a field change keeps its field", "changes Orders (送货日期)" in new)
    code, out = run([sys.executable, SOPFLOW, "render", sop, flow, "--built-state", bs, "--vault", avault])
    fl = findings_of(flow)
    check("A [ST6-017, U43] no hand step: render straight after align exits 0, no MAP line, notes only, no LINK-ORPHAN or LINK-DEAD-END",
          code == 0 and "MAP" not in out and not blocking(fl) and not {f["rule"] for f in fl} & {"LINK-ORPHAN", "LINK-DEAD-END"},
          (out[-200:], blocking(fl)))
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs, "--vault", avault])
    check("A sopflow.py reads the aligned note: 0 errors", code == 0 and "result: 0 errors" in out,
          [l for l in out.splitlines() if l.startswith("result")])
    code, _ = run([sys.executable, ALIGN, "check", sop, "--built-state", bs])
    check("A check on the aligned note: exit 0", code == 0)
    # two tables, with the field placed
    sop2 = os.path.join(tmp, "sop2.md")
    shutil.copy(DEMO, sop2)
    code, out = run([sys.executable, ALIGN, "apply", sop2, "--built-state", bs,
                     "--map", "Order=Orders+Order Lines", "--field-map", "Order.送货日期=Orders",
                     "--map", "Delivery=Orders (签收照片)", "--map", "Invoice=Invoices", "--map", "Payment=Payments"])
    new2 = Path(sop2).read_text(encoding="utf-8")
    check("A two tables: creates touches both, a named field lands on the table given",
          code == 0 and "creates Orders, creates Order Lines" in new2 and "| 2 | Gate bot | changes Orders (送货日期) |" in new2
          and "| Order Lines | Data Hub | - |" in new2)
    code, out = run([sys.executable, ALIGN, "check", sop, "--built-state", os.path.join(tmp, "missing.json")])
    check("A a missing built-state file: exit 2 with the command that writes it", code == 2 and "built-state" in out)


def built_state_full(path, tables):
    Path(path).write_text(json.dumps({"built_state_version": 1, "read_at": "2026-11-13", "registry_schema": 1,
                                      "tables": tables, "machines": []}, ensure_ascii=False), encoding="utf-8")


def data_rows(text):
    """The `## Data flow` rows only (the step tables also start `| <n> |`)."""
    flow = text.split("\n## Data flow\n", 1)[1].split("\n## ", 1)[0] if "\n## Data flow\n" in text else ""
    return [l for l in flow.splitlines() if re.match(r"^\| \d+ \|", l)]


def part_a2(tmp):
    """Core acceptance round 1: F2 (a view), F4 (stale map boxes), F7 (a Mirror keeps writes in the software)."""
    print("A2 round 1's SOP: a view, a column, a Mirror")
    d = os.path.join(tmp, "lim")
    shutil.copytree(LIM.parent, d)
    sop = os.path.join(d, LIM.name)
    flow = os.path.join(d, LIM.stem, "flow.html")
    board = os.path.join(d, LIM.stem, "board.json")
    code, out = new_page(sop, flow, BOARDS / "lim.board.json")
    check("A2 setup: the fixture's old map converts to the Studio page (render --convert)", code == 0 and page_data(flow), out[-300:])
    orig, orig_flow, orig_board = Path(sop).read_text(encoding="utf-8"), Path(flow).read_text(encoding="utf-8"), md5(board)
    inv = {"name": "Invoice Table", "approvals": [], "role": "Mirror", "fields": LIM_FIELDS,
           "views": ["グリッド", "Owed", "Late"]}
    bs = os.path.join(tmp, "bs-lim.json")
    built_state_full(bs, [inv])
    old = os.path.join(tmp, "bs-lim-old.json")
    built_state_full(old, [{"name": "Invoice Table", "approvals": []}])
    rules = ["--map", "Invoice=Invoice Table", "--map", "Overdue list=Invoice Table [Late]",
             "--map", "Late-payment promise=Invoice Table (Remark)"]
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", old] + rules)
    check("A2 a view with a built-state that lists no views: refused (exit 2), nothing written",
          code == 2 and "built-state" in out and Path(sop).read_text(encoding="utf-8") == orig)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Overdue list=Invoice Table [Overdue]"])
    check("A2 a view Lark does not have: refused, names the real views, nothing written",
          code == 2 and "Late" in out and "never invent" in out and Path(sop).read_text(encoding="utf-8") == orig)
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--dry-run"] + rules)
    check("A2 [ST6-024] --dry-run prints the FLAG for the step whose creates is dropped, writes nothing",
          code == 0 and "FLAG: Data flow step 14: `creates Overdue list` is dropped" in out
          and Path(sop).read_text(encoding="utf-8") == orig and Path(flow).read_text(encoding="utf-8") == orig_flow
          and md5(board) == orig_board)   # ST6-024: note, page and board.json unchanged
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs] + rules)
    new = Path(sop).read_text(encoding="utf-8")
    rows = data_rows(new)
    check("A2 apply: rename + view + column, ends 'Aligned' (exit 0)", code == 0 and "Aligned" in out, out.strip().splitlines()[-1])
    check("A2 a view: Overdue list leaves Records, its reads become Invoice Table [Late]",
          "| Overdue list |" not in new and "| 17 | - | - | Invoice Table [Late] | approve+money |" in rows
          and "| 15 | - | changes Invoice Table (Remark) in [[SQL-Account]] | Invoice Table [Late] | money |" in rows,
          [r for r in rows if r.startswith(("| 15", "| 17"))])
    check("A2 a view: the step that created it writes nothing now, and reads the table",
          "| 14 | - | - | Invoice Table | money+outward |" in rows, [r for r in rows if r.startswith("| 14")])
    check("A2 a Mirror keeps the person's writes in SQL Account (F7)",
          "| 10 | - | creates Invoice Table in [[SQL-Account]] | DO | money |" in rows
          and all("in [[SQL-Account]]" in r for r in rows if r.startswith(("| 11", "| 12", "| 13")))
          and not re.search(r"(creates|changes) Invoice Table(?: \([^)]*\))?(?! in)\s*[|,]", new))
    check("A2 the step tables and everything outside the two data tables are unchanged",
          outside_tables(new) == outside_tables(orig))
    check("A2 [ST6-030, U43] no MAP line; board.json unchanged; the page is reprinted in place, its file name kept (12.4)",
          "MAP" not in out and md5(board) == orig_board and page_data(flow) and os.path.basename(flow) == "flow.html", out[-300:])
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs])
    check("A2 sopflow.py reads the aligned note: 0 errors, 0 warnings", code == 0 and "result: 0 errors, 0 warnings" in out,
          [l for l in out.splitlines() if l.startswith(("ERROR", "WARN", "result"))][:4])
    code, out = run([sys.executable, SOPFLOW, "render", sop, flow, "--built-state", bs])
    page1 = Path(flow).read_text(encoding="utf-8")
    recs = sorted(r["name"] for r in (page_data(flow).get("board") or {}).get("records", []))
    fl = findings_of(flow)
    check("A2 [ST6-032, 13.2, 13.10] the stale records leave the page with their Records rows (boxes are derived): no MAP line, no warning",
          code == 0 and "MAP" not in out and "Overdue list" not in recs and "Late-payment promise" not in recs and not blocking(fl),
          (recs, blocking(fl)))
    code, out = run([sys.executable, SOPFLOW, "render", sop, flow, "--built-state", bs])
    check("A2 [ST6-033, U43] no hand step: a second render gives the same page and the same notes", code == 0 and "MAP" not in out
          and Path(flow).read_text(encoding="utf-8") == page1, out[-200:])
    code, out = run([sys.executable, ALIGN, "check", sop, "--built-state", bs])
    check("A2 check on the aligned note: exit 0", code == 0, out.strip().splitlines()[-1])
    code, out = run([sys.executable, INTAKE, sop, "--json"])
    ans = {a["id"] for a in json.loads(out)["answered"]} if code == 0 else set()
    check("A2 the intake still reads an aligned note (a write `in` the software, a read of a view)",
          code == 0 and "home:Invoice Table" in ans and "route:Invoice Table" in ans)

    # an SOP aligned the old way: writes moved onto the Mirror
    sop3 = os.path.join(tmp, "lim-old.md")
    Path(sop3).write_text(new.replace(" in [[SQL-Account]]", ""), encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "check", sop3, "--built-state", bs])
    check("A2 check flags a person's write moved onto a Mirror, step by step, with the way out (F7)",
          code == 1 and "step 10: `creates Invoice Table`" in out and "only its Pipe writes it" in out
          and '--map "Invoice Table=Invoice Table"' in out)
    code, out = run([sys.executable, ALIGN, "apply", sop3, "--built-state", bs, "--map", "Invoice Table=Invoice Table"])
    check("A2 the way out works: apply on the table's own name puts every write back in SQL Account",
          code == 0 and "Aligned" in out and Path(sop3).read_text(encoding="utf-8") == new)
    # a field that is not a column of a Lark table
    sop4 = os.path.join(tmp, "demo-fields.md")
    shutil.copy(DEMO, sop4)
    bs4 = os.path.join(tmp, "bs-fields.json")
    built_state_full(bs4, [{"name": "Orders", "approvals": [], "role": "Source", "fields": ["Order No", "Customer", "签收照片"]},
                           {"name": "Invoices", "approvals": [], "role": "Mirror"},
                           {"name": "Payments", "approvals": [], "role": "Mirror"}])
    code, out = run([sys.executable, ALIGN, "apply", sop4, "--built-state", bs4, "--map", "Order=Orders",
                     "--map", "Delivery=Orders (签收照片)", "--map", "Invoice=Invoices", "--map", "Payment=Payments"])
    check("A2 check flags a changes field that is not a column of that table (F7)",
          code == 1 and "has no column '送货日期'" in out, [l for l in out.splitlines() if "column" in l][:2])
    built_state_full(bs4, [{"name": "Orders", "approvals": [], "role": "Source",
                            "fields": ["Order No", "Customer", "签收照片", "送货日期"]},
                           {"name": "Invoices", "approvals": [], "role": "Mirror"},
                           {"name": "Payments", "approvals": [], "role": "Mirror"}])
    code, out = run([sys.executable, ALIGN, "check", sop4, "--built-state", bs4])
    check("A2 with the column real, the same note reads Aligned", code == 0, out.strip().splitlines()[-1])

    # sopflow's grammar for the two new forms
    def sf(note_text):
        p5 = os.path.join(tmp, "g.md")
        Path(p5).write_text(note_text, encoding="utf-8")
        return run([sys.executable, SOPFLOW, "check", p5])
    base = Path(sop).read_text(encoding="utf-8")
    code, out = sf(base.replace("creates Invoice Table in [[SQL-Account]]", "creates Invoice Table in 银行"))
    check("A2 sopflow: a write `in` a place the record is not born in is an ERROR",
          code == 1 and "a write is made where the record is born" in out)
    code, out = sf(base.replace("| 7 | - | changes DO (黄色那联) |", "| 7 | - | changes DO (黄色那联) in carbon book |")
                   .replace("| DO | carbon book | none |", "| DO | Data Hub | - |"))
    check("A2 sopflow: a write `in` somewhere on a Data Hub record is an ERROR", code == 1 and "drop `in carbon book`" in out)
    code, out = sf(base.replace("| DO | carbon book | none |", "| Check in log | carbon book | none |\n| DO | carbon book | none |")
                   .replace("| 16 | - | - | DO | - |", "| 16 | - | creates Check in log | DO | - |"))
    check("A2 sopflow: a record named `Check in log` still reads whole", code == 0 and "result: 0 errors" in out,
          [l for l in out.splitlines() if l.startswith(("ERROR", "result"))][:3])


# ---------------------------------------------------------------- R

def part_r(tmp):
    print("R  registry calls through the fake lark-cli")
    env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"))
    st = os.path.join(tmp, "registry-state.json")

    def reg(*a, e=None, bin=FAKE):
        return run([sys.executable, REGISTRY, "--lark-bin", bin] + list(a), env=e or env)

    def lark(*a):
        code, out = run([sys.executable, FAKE] + list(a), env=env)
        return json.loads(out)

    def lark_state():
        return json.loads(Path(env["FAKE_LARK_STATE"]).read_text())

    def registry_rows():
        s = lark_state()
        state = json.loads(Path(st).read_text())
        return s["bases"][state["registry_base"]["token"]]["tables"][state["tables"]["table"]]["records"]

    code, out = reg("create", "--company", "Fixture Co", "--state", st)
    check("R registry built on the fake (exit 0)", code == 0, out.strip().splitlines()[-1] if out.strip() else "")
    state = json.loads(Path(st).read_text())
    hub = state["data_hub_base"]["token"]
    code, out = reg("remove-default-table", "--state", st)
    check("R remove-default-table refuses while 'Table' is the only table (exit 2)", code == 2 and "only table" in out)
    oid = lark("base", "+table-create", "--base-token", hub, "--name", "Orders", "--fields",
               json.dumps([{"name": "Order No", "type": "text"}, {"name": "送货日期", "type": "datetime"}]))["data"]["table"]["id"]
    iid = lark("base", "+table-create", "--base-token", hub, "--name", "Invoices", "--fields",
               json.dumps([{"name": "Invoice No", "type": "text"}]))["data"]["table"]["id"]
    default = next(k for k, v in lark_state()["bases"][hub]["tables"].items() if v["name"] == "Table")

    def refused(label, *args, want=2, text=None):
        before = json.dumps(registry_rows(), sort_keys=True)
        code, out = reg(*args)
        same = json.dumps(registry_rows(), sort_keys=True) == before
        check("R %s: refused (exit %d), registry untouched" % (label, want),
              code == want and same and (text is None or text in out), out.strip().splitlines()[0] if out.strip() else "")

    refused("Source table not stamped yet", "register-table", "--state", st, "--table-id", oid, "--role", "Source",
            text="stamp-source-table")
    code, out = reg("stamp-source-table", "--state", st, "--table-id", oid)
    check("R stamp-source-table PASS", code == 0)
    refused("Approval line naming no real column", "register-table", "--state", st, "--table-id", oid, "--role", "Source",
            "--approval", "changes 送货 日期")
    refused("Approval 'changes any'", "register-table", "--state", st, "--table-id", oid, "--role", "Source",
            "--approval", "changes any")
    refused("Approval without approvers (G)", "register-table", "--state", st, "--table-id", oid, "--role", "Source",
            "--approval", "changes 送货日期", text="Approver")
    refused("a guessed person", "register-table", "--state", st, "--table-id", oid, "--role", "Source",
            "--approval", "creates", "--approver", "Tan", "--backup-approver", "me")
    refused("Mirror without its software", "register-table", "--state", st, "--table-id", iid, "--role", "Mirror")
    refused("approval on a Mirror", "register-table", "--state", st, "--table-id", iid, "--role", "Mirror",
            "--source-system", "会计软件", "--approval", "creates", "--approver", "me", "--backup-approver", "me")
    refused("a table not in the Data Hub", "register-table", "--state", st, "--table-id", "tblnope", "--role", "Source")
    refused("Lark's default 'Table'", "register-table", "--state", st, "--table-id", default, "--role", "Source")
    code, out = reg("register-table", "--state", st, "--table-id", oid, "--role", "Source",
                    "--approval", "creates\\nchanges 送货日期", "--approver", "me", "--backup-approver", "me",
                    "--overdue-hours", "24")
    rows = registry_rows()
    check("R register Source: PASS, one row", code == 0 and "PASS" in out and len(rows) == 1, out.strip().splitlines()[0])
    row = list(rows.values())[0]
    check("R the row: live name and ID, Source, Backup ticked, Chief as Data Owner and approvers",
          row.get("Table") == "Orders" and row.get("Table ID") == oid and row.get("Role") == ["Source"]
          and row.get("Backup") is True and row.get("Data Owner") == [{"id": "ou_fixture"}]
          and row.get("Approval") == "creates\nchanges 送货日期" and row.get("Overdue hours") == 24, json.dumps(row, ensure_ascii=False))
    code, out = reg("register-table", "--state", st, "--table-id", iid, "--role", "Mirror", "--source-system", "会计软件")
    mrow = next(r for r in registry_rows().values() if r.get("Table ID") == iid)
    check("R register Mirror: PASS, Backup not ticked, Pipe left blank", code == 0 and mrow.get("Backup") is False
          and "Pipe" not in mrow and mrow.get("Source system") == "会计软件")
    code, out = reg("register-table", "--state", st, "--table-id", oid, "--role", "Source")
    row = next(r for r in registry_rows().values() if r.get("Table ID") == oid)
    check("R rerun updates the same row and keeps the approval columns", code == 0 and "updated" in out
          and len(registry_rows()) == 2 and row.get("Approval") == "creates\nchanges 送货日期")
    # the default table: refused while it holds anything
    tables = lark_state()["bases"][hub]["tables"]
    s = lark_state()
    s["bases"][hub]["tables"][default]["records"]["recX"] = {"Text": "something typed"}
    Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(s))
    code, out = reg("remove-default-table", "--state", st)
    check("R remove-default-table refuses a default table with something typed in", code == 2
          and default in lark_state()["bases"][hub]["tables"])
    s = lark_state()
    s["bases"][hub]["tables"][default]["records"]["recX"] = {"Text": ""}
    Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(s))
    code, out = reg("remove-default-table", "--state", st)
    check("R remove-default-table removes the empty default and reads it back gone",
          code == 0 and "PASS" in out and default not in lark_state()["bases"][hub]["tables"])
    code, out = reg("remove-default-table", "--state", st)
    check("R remove-default-table again: nothing to remove (exit 0)", code == 0 and "nothing to remove" in out)
    code, out = reg("check", "--state", st)
    check("R registry check PASS after Station 6's writes", code == 0, out.strip().splitlines()[-1])
    code, out = reg("built-state", "--state", st, "--out", os.path.join(tmp, "built.json"))
    bs = json.loads(Path(tmp, "built.json").read_text())
    check("R built-state lists the registered tables with Orders' approvals",
          code == 0 and sorted(t["name"] for t in bs["tables"]) == ["Invoices", "Orders"]
          and {"action": "creates", "approver": "ou_fixture"} in next(t for t in bs["tables"] if t["name"] == "Orders")["approvals"])
    o = next(t for t in bs["tables"] if t["name"] == "Orders")
    i = next(t for t in bs["tables"] if t["name"] == "Invoices")
    check("R built-state records each table's role, real columns and views (what align checks, F2 F7)",
          o.get("role") == "Source" and i.get("role") == "Mirror" and "Owner" in o.get("fields", [])
          and "送货日期" in o.get("fields", []) and o.get("views") == ["Grid"], json.dumps(o, ensure_ascii=False)[:200])
    # a registered table is never removed as the default
    code, out = reg("remove-default-table", "--state", st, "--table-id", oid)
    check("R remove-default-table refuses a registered table", code == 2 and oid in lark_state()["bases"][hub]["tables"])

    # fault sweep over one register-table
    snap = Path(env["FAKE_LARK_STATE"]).read_text()
    nenv = dict(env, NTH_COUNTER=os.path.join(tmp, "n"), NTH_MODE="none")
    if os.path.exists(nenv["NTH_COUNTER"]):
        os.remove(nenv["NTH_COUNTER"])
    pid = lark("base", "+table-create", "--base-token", hub, "--name", "Payments", "--fields",
               json.dumps([{"name": "Payment No", "type": "text"}]))["data"]["table"]["id"]
    snap = Path(env["FAKE_LARK_STATE"]).read_text()
    args = ["register-table", "--state", st, "--table-id", pid, "--role", "Mirror", "--source-system", "会计软件"]
    code, out = reg(*args, e=nenv, bin=NTH)
    calls = int(Path(nenv["NTH_COUNTER"]).read_text())
    check("R sweep baseline: register through the wrapper PASS", code == 0, "%d lark-cli calls" % calls)
    bad = []
    for mode in ("blip", "outage", "lost"):
        for n in range(1, calls + 1):
            Path(env["FAKE_LARK_STATE"]).write_text(snap)
            os.remove(nenv["NTH_COUNTER"])
            e = dict(nenv, NTH_MODE=mode, NTH_AT=str(n))
            code, out = reg(*args, e=e, bin=NTH)
            if "Traceback" in out:
                bad.append("%s@%d traceback" % (mode, n))
            elif code == 0 and "PASS" not in out:
                bad.append("%s@%d exit 0 without PASS" % (mode, n))
            elif code != 0 and "Next:" not in out and "REFUSED" not in out:
                bad.append("%s@%d no Next line" % (mode, n))
            # then a clean rerun must land exactly one row
            os.remove(nenv["NTH_COUNTER"])
            code2, out2 = reg(*args, e=dict(nenv, NTH_MODE="none"), bin=NTH)
            n_rows = sum(1 for r in registry_rows().values() if r.get("Table ID") == pid)
            if code2 != 0 or n_rows != 1:
                bad.append("%s@%d rerun exit %d, %d rows" % (mode, n, code2, n_rows))
    check("R fault sweep (blip, outage, lost at each of %d calls): no traceback, no false PASS, a rerun lands one row" % calls,
          not bad, "; ".join(bad[:5]))


# ---------------------------------------------------------------- U

def part_u(tmp):
    """Plan U35 (core r1 F1, as ruled): a Data Hub of Mirrors only is a legitimate start."""
    print("U  a Data Hub of copies only (U35)")
    code, out = run([sys.executable, INTAKE, str(LIM), "--json"])
    d = json.loads(out) if code == 0 else {"open": [], "answered": []}
    first = d["open"][0] if d["open"] else {}
    check("U intake: no record born in the Data Hub, so its first open question is born_in_lark",
          code == 0 and first.get("id") == "born_in_lark", first.get("id"))
    q = first.get("ask", "")
    check("U the question says it once, names the record, who does what extra, and that a no ends it",
          "copies only" in q and "fine start" in q and "(DO, say)" in q and "Ah Hock" in q
          and "carbon book" in q and "will not raise it again" in q, q[:200])
    check("U it is asked once: one born_in_lark in the list", sum(1 for x in d["open"] if x["id"] == "born_in_lark") == 1)
    code, out = run([sys.executable, INTAKE, str(DEMO), "--json"])
    check("U an SOP with a Source record never gets the question",
          code == 0 and not any(x["id"] == "born_in_lark" for x in json.loads(out)["open"]))
    novault = os.path.join(tmp, "novault.md")
    Path(novault).write_text(re.sub(r" \| Reaches the Data Hub by \|", " |", LIM.read_text(encoding="utf-8"))
                             .replace("|---|---|---|\n| DO |", "|---|---|\n| DO |"), encoding="utf-8")
    code, out = run([sys.executable, INTAKE, novault, "--json"])
    check("U an SOP without a vault (no Data Hub) never gets the question",
          code == 0 and not any(x["id"] == "born_in_lark" for x in json.loads(out)["open"]))

    # the registry side of a Mirror-only Station 6, through the fake
    env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark-u.json"))
    st = os.path.join(tmp, "registry-state-u.json")

    def reg(*a):
        return run([sys.executable, REGISTRY, "--lark-bin", FAKE] + list(a), env=env)
    code, out = reg("create", "--company", "Mirror Co", "--state", st)
    hub = json.loads(Path(st).read_text())["data_hub_base"]["token"]
    code, out = run([sys.executable, FAKE, "base", "+table-create", "--base-token", hub, "--name", "Invoice Table",
                     "--fields", json.dumps([{"name": "Source Ref", "type": "text"}, {"name": "Last Synced", "type": "datetime"}])], env=env)
    tid = json.loads(out)["data"]["table"]["id"]
    c1, o1 = reg("remove-default-table", "--state", st)
    c2, o2 = reg("register-table", "--state", st, "--table-id", tid, "--role", "Mirror", "--source-system", "SQL Account",
                 "--data-owner", "me")
    c3, o3 = reg("check", "--state", st)
    c4, o4 = reg("built-state", "--state", st, "--out", os.path.join(tmp, "built-u.json"))
    bs = json.loads(Path(tmp, "built-u.json").read_text()) if c4 == 0 else {"tables": []}
    check("U Mirror only: remove-default-table, register-table and check all PASS with no Source table and no stamp",
          (c1, c2, c3) == (0, 0, 0) and "PASS" in o2 and "PASS" in o3, "%s %s %s" % (c1, c2, c3))
    check("U built-state lists the one Mirror, with its last-sync column",
          c4 == 0 and [(t["name"], t.get("role")) for t in bs["tables"]] == [("Invoice Table", "Mirror")]
          and "Last Synced" in bs["tables"][0].get("fields", []))

    text = STATION.read_text(encoding="utf-8")
    step11 = text.split("### Step 11:")[1].split("### Step 11.5")[0]
    check("U Step 11 reads born_in_lark: first, asks once, writes the answer, never pushes, never again",
          "`born_in_lark:`" in step11 and "ask it once, **in his language, meaning for meaning**" in step11
          and "Never push" in step11
          and "never raise it again" in step11)
    six3 = text.split("## 6.3")[1].split("### 1.")[0]
    check("U 6.3 skips the ownership columns, M and U6 with one line when there is no Source table",
          "No Source table in the blueprint" in six3 and "things 2 and 3 are skipped" in six3
          and "starts by itself the day the first Source table appears" in six3)
    step117 = text.split("### Step 11.7")[1].split("### Step 7.9 F")[0]
    check("U the T5 proof with only Mirrors reads one copied record and its last sync, never writes a Mirror",
          "never writes into a Mirror" in step117 and "Last Synced" in step117 and "last copied" in step117)
    wiring = text.split("### Step 7.9 F")[1].split("### Step 8 F")[0]
    check("U 7.9 F: the backup's nothing-to-back-up line passes", "that line passes." in wiring)
    close = text.split("### Step 8 F")[1]
    quoted = [l for l in close.splitlines() if l.startswith(">")]
    check("U the Mirror-only close: the backup starts by itself the day the first record is born in Lark",
          any("starts by itself the day your first record is born in Lark" in l for l in quoted)
          and not any(re.search(r"\b(later|at home|when you have time)\b", l, re.I) for l in quoted))
    fs = (SKILL / "references" / "from-sop.md").read_text(encoding="utf-8")
    check("U the schema skill's SOP entry carries the same rule", "When no record is born in the Base" in fs
          and "Never push" in fs and "never raised again" in fs)


# ---------------------------------------------------------------- B

def order_back(text):
    """The session's hand edit at Step 11 item 4 before the script runs, as run 2's owner answered (yes to
    orders in Lark): the filed note has Order only as a Known unresolved line (contract 13.31, it lives only
    in the "Orders" group), so the session writes it back into Records where it lives today, with the Data
    flow cells that touch it, and drops that line. born-in-data-hub then revises a record that is in Records
    (it refuses one that is not; bringing a Known unresolved line in is not scripted). Credit or discount
    approval stays a Known unresolved line: the owner said yes to orders only."""
    for a, b in (('| DO | carbon book | none |', '| Order | WhatsApp ("Orders" group) | none |\n| DO | carbon book | none |'),
                 ("| 5 | - | - | - | approve+money |",
                  "| 3 | - | creates Order | - | - |\n| 4 | - | creates Order | - | - |\n| 5 | - | - | Order | approve+money |"),
                 ("| 6 | - | creates DO | - | - |", "| 6 | - | creates DO | Order | - |"),
                 ('- Order lives only in the "Orders" group; not a record yet.\n', "")):
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    return text


def key_in_lark(text):
    """The session's hand edit at Step 11 item 4, as run 2's owner answered:
    Siew Ling keys each order into Lark, a new After step 5 (every later After
    step, its Data flow row and each `After step N` move up one); and the
    design's added write, Invoice No typed into the order after invoicing."""
    out, sec = [], None
    for ln in text.split("\n"):
        m = re.match(r"^##\s+(.+?)\s*$", ln)
        if m:
            sec = m.group(1).strip().lower()
        n = re.match(r"^\| (\d+) \|", ln)
        if sec in ("after", "data flow") and n:
            k = int(n.group(1))
            if k > 4:
                ln = re.sub(r"^\| \d+ \|", "| %d |" % (k + 1), ln)
            out.append(ln)
            if sec == "after" and k == 4:
                out.append('| 5 | 从 "Orders" group 把每张单打进 Lark 的 Orders (单号 Lark 出)，急的单也打 | Siew Ling | Lim | - | - '
                           '| Lark 的 Orders 有这张单 | - |')
            continue
        out.append(ln)
    t = re.sub(r"After step (\d+)", lambda m: "After step %d" % (int(m.group(1)) + (int(m.group(1)) > 4)), "\n".join(out))
    t = t.replace("不多填栏位 | Siew Ling |", "不多填栏位；开好在 Lark 那张单填 Invoice No | Siew Ling |", 1)
    return t.replace("| 11 | - | creates Invoice Table in [[SQL-Account]] |",
                     "| 11 | - | creates Invoice Table in [[SQL-Account]], changes Order (Invoice No) |", 1)


def step_tables(text):
    """Everything above `## Data flow`: the Before and the After, the owner's words."""
    return text.split("\n## Data flow\n", 1)[0]


def part_b(tmp):
    print("B  round 2: a record born in Lark (core r2 F1, F3, F4, F6)")
    d = os.path.join(tmp, "lim-r2")
    shutil.copytree(LIM2.parent, d)
    sop = os.path.join(d, LIM2.name)
    flow = os.path.join(d, LIM2.stem, "flow.html")
    board = os.path.join(d, LIM2.stem, "board.json")
    bs = os.path.join(d, "built-state.json")
    code, out = new_page(sop, flow, BOARDS / "lim-r2.board.json")
    check("B setup: the fixture's old map converts to the Studio page (render --convert)", code == 0 and page_data(flow), out[-300:])
    orig_board = md5(board)
    filed = Path(sop).read_text(encoding="utf-8")

    # F1: run 2's SOP and built-state, as the judge re-ran them
    code, out = run([sys.executable, ALIGN, "check", sop, "--built-state", bs])
    check("B F1 run 2's shape: check fails and names the Source table no record names (was 'Aligned', exit 0)",
          code == 1 and "Orders                 is a Source table in the Table Registry, and no record in Records names it" in out
          and "Source tables no record names: 1 (Orders)" in out and "born-in-data-hub" in out and "Aligned" not in out,
          out[-400:])
    # 13.31: the filed note has no Order record, so nothing can map or revise it until the session writes it back
    md5_filed = md5(sop)
    c1, o1 = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Order=Orders", "--dry-run"])
    c2, o2 = run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "3"])
    check("B F1 [13.31] on the filed note Order is a Known unresolved line, not a record: apply and born-in-data-hub refuse it, nothing written",
          c1 == 2 and c2 == 2 and "not a record" in o1 and "not a record" in o2 and md5(sop) == md5_filed, (o1[-200:], o2[-200:]))
    Path(sop).write_text(order_back(filed), encoding="utf-8")
    filed = Path(sop).read_text(encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Order=Orders", "--dry-run"])
    check("B F1 apply refuses Order=Orders while the SOP (written back by hand, order_back) says Order stays in WhatsApp (it would write a false SOP)",
          code == 2 and "REFUSED" in out and "route `none`" in out and "born-in-data-hub" in out
          and Path(sop).read_text(encoding="utf-8") == filed, out[-300:])
    # the same record, if the SOP had said it is copied in: refused onto a Source table too
    copied = os.path.join(d, "copied.md")
    Path(copied).write_text(filed.replace('| Order | WhatsApp ("Orders" group) | none |', '| Order | [[SQL-Account]] | unknown |'),
                            encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "apply", copied, "--built-state", bs, "--map", "Order=Orders"])
    check("B F1 apply refuses a record born in other software onto a Source table",
          code == 2 and "is a Source table, born in the Data Hub" in out, out[-300:])
    clash = os.path.join(d, "clash.md")
    Path(clash).write_text(filed.replace('| Order | WhatsApp ("Orders" group) | none |', '| Orders | WhatsApp ("Orders" group) | none |'),
                           encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "check", clash, "--built-state", bs])
    check("B F1 check flags a record named like a Source table that the SOP says is born outside",
          code == 1 and "Records whose table says otherwise: 1" in out and "never revised" in out, out[-300:])
    hub = os.path.join(d, "hub.md")
    Path(hub).write_text(filed.replace("| Invoice Table | [[SQL-Account]] | unknown |", "| Invoice | Data Hub | - |")
                         .replace("creates Invoice Table in [[SQL-Account]]", "creates Invoice"), encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "apply", hub, "--built-state", bs, "--map", "Invoice=Invoice Table"])
    check("B F1 apply refuses a record born in the Data Hub onto a Mirror", code == 2 and "is a Mirror" in out, out[-300:])

    # the revision: the script will not move the write before the After says who keys it in
    md5_before = md5(sop)
    code, out = run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "3"])
    check("B F1 born-in-data-hub refuses a step whose words do not say Lark (the After is written first), writes nothing",
          code == 2 and "do not say the Order is keyed into Lark" in out and md5(sop) == md5_before, out[-300:])
    code, out = run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "40"])
    check("B F1 born-in-data-hub refuses a step the After does not have", code == 2 and "not in the After step table" in out)
    Path(sop).write_text(key_in_lark(filed), encoding="utf-8")
    handed = Path(sop).read_text(encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "5", "--dry-run"])
    check("B F1 dry run: shows the Records row and step 5's write, FLAGs steps 3 and 4, writes nothing",
          code == 0 and "| Order | Data Hub | - |" in out and "| 5 | - | creates Order | - | - |" in out
          and "FLAG: step 3 no longer creates Order" in out and "FLAG: step 4 no longer creates Order" in out
          and "(dry run: nothing written)" in out and Path(sop).read_text(encoding="utf-8") == handed, out[-500:])
    code, out = run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "5"])
    new = Path(sop).read_text(encoding="utf-8")
    rows = data_rows(new)
    check("B F1 revised: Order is born in the Data Hub, route `-`", code == 0 and "| Order | Data Hub | - |" in new, out[-300:])
    check("B F1 revised: After step 5 (Siew Ling keys it in) creates Order; steps 3 and 4 no longer do",
          "| 5 | - | creates Order | - | - |" in rows and not any(r.startswith(("| 3 |", "| 4 |")) for r in rows), rows[:4])
    check("B F1 revised: the design's added write is in the SOP, so 6.3 asks U6 for it",
          any(r.startswith("| 11 |") and "changes Order (Invoice No)" in r for r in rows))
    check("B F1 the step tables are the session's hand edit, untouched by the script (the Before is today)",
          step_tables(new) == step_tables(handed) and step_tables(new).split("## After")[0] == step_tables(filed).split("## After")[0])
    # ST6-055 (U43, 12.2, 13.10 item 2): the script edits the note only; a record's boxes are derived from Records, so no MAP line
    check("B F1 [ST6-055] no MAP line; board.json unchanged; the reprinted page draws Order born in the Data Hub",
          "MAP" not in out and md5(board) == orig_board
          and any(r["name"] == "Order" and r["born_in"] in {l["id"] for l in page_data(flow)["board"]["boards"]["after"]["lanes"] if l.get("sys") == "data-hub"}
                  for r in page_data(flow)["board"]["records"]), out[-300:])
    code, out = run([sys.executable, SOPFLOW, "check", sop])
    check("B F1 sopflow reads the revised SOP: 0 errors, Order is a Source record",
          "result: 0 errors" in out and re.search(r"Order\s+born in Data Hub\s+Source", out) is not None, out[-400:])
    check("B F1 one test for 'keys it into Lark': the step born-in-data-hub accepted is not warned by sopflow as by-hand only",
          "only by-hand (`-`) steps write it" not in out, [l for l in out.splitlines() if l.startswith("WARN")][:3])
    # master's own wording of the step (2026-11-13), and the same words with Lark taken out
    for words, keyed in (("Siew Ling 把每张单打进 Lark 的 Orders 表", True), ("Siew Ling 把每张单打进 Orders 表", False)):
        alt = os.path.join(d, "alt.md")
        Path(alt).write_text(key_in_lark(filed).replace('从 "Orders" group 把每张单打进 Lark 的 Orders (单号 Lark 出)，急的单也打', words),
                             encoding="utf-8")
        c1, o1 = run([sys.executable, ALIGN, "born-in-data-hub", alt, "--record", "Order", "--step", "5"])
        if not keyed:  # what born-in-data-hub refuses, a hand edit can still leave behind: sopflow then warns
            Path(alt).write_text(Path(sop).read_text(encoding="utf-8").replace(
                '从 "Orders" group 把每张单打进 Lark 的 Orders (单号 Lark 出)，急的单也打', words), encoding="utf-8")
        c2, o2 = run([sys.executable, SOPFLOW, "check", alt])
        warned = "only by-hand (`-`) steps write it" in o2
        check("B F1 one test, both scripts: `%s` is %s by born-in-data-hub and %s by sopflow" % (
              words, "accepted" if keyed else "refused", "not warned" if keyed else "warned"),
              (c1 == 0) == keyed and warned != keyed, str((c1, o1.strip()[:120], warned)))
    code, out = run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "5"])
    check("B F1 a second revision is refused: Order is already born in the Data Hub", code == 2 and "already born in the Data Hub" in out)

    # then Step 11.7 aligns it, and the check is honest
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs, "--map", "Order=Orders"])
    rows = data_rows(Path(sop).read_text(encoding="utf-8"))
    check("B F1 after the revision, Order=Orders aligns ('Aligned', exit 0)", code == 0 and "Aligned:" in out, out[-300:])
    check("B F1 the writes are made in Lark: `creates Orders`, `changes Orders (Invoice No)`, no `in WhatsApp`",
          "| 5 | - | creates Orders | - | - |" in rows and any("changes Orders (Invoice No)" in r for r in rows)
          and not any("Orders in" in r for r in rows), rows[:3])
    code, out = run([sys.executable, ALIGN, "check", sop, "--built-state", bs])
    check("B F1 align check: every Source table is a record of the SOP", code == 0 and "every Source table is a record" in out)
    code, out = run([sys.executable, SOPFLOW, "render", sop, flow, "--built-state", bs])
    after_rows = re.findall(r"^\| (\d+) \| ([^|]+) \|", Path(sop).read_text(encoding="utf-8").split("\n## After\n")[1].split("\n## ")[0], re.M)
    t18 = dict(after_rows).get("5", "").strip()   # the step the revision added; cards join by text plus R (13.2), so the renumbered ones keep theirs
    pd = page_data(flow)
    auto = [f for f in findings_of(flow) if f["rule"] == "LAYOUT-AUTO-PLACED"]
    placed = {s_["text"] for f in auto for s_ in pd["board"]["boards"]["after"]["steps"] if s_["id"] == f["target"]}
    check("B F1 [ST6-063, 12.3, 13.2, 13.20 item 2] render places the added step (After step 5; the map row's 'step 18' was the old renumbered box) by itself, named by a note LAYOUT-AUTO-PLACED; no MAP line",
          code == 0 and "MAP" not in out and t18 in placed and all(f["severity"] == "note" for f in auto), (out[-200:], sorted(placed)))

    # the texts
    text = STATION.read_text(encoding="utf-8")
    step11 = text.split("### Step 11:")[1].split("### Step 11.5")[0]
    check("B F1 Step 11: the SOP revision is read as one item before the blueprint is agreed",
          "Before he agrees the blueprint: the SOP revision, as one item" in step11
          and "born-in-data-hub <sop> --record" in step11 and "--dry-run" in step11
          and "Read him the whole revision as one item" in step11 and "The Before is not touched" in step11)
    check("B F1 Step 11: then sopflow check, the map rendered, the roster with --wing",
          "sopflow.py check <sop>`" in step11 and "sopflow.py render <sop> <the SOP's folder>/flow.html" in step11
          and "roster.py --vault <vault> --wing <the SOP's wing>" in step11)
    check("B F1 Step 11: who keys it in is his answer, not the intake's guess",
          "his answer wins" in step11)
    six3 = text.split("## 6.3")[1].split("### 4.")[0]
    check("B F1 6.3: U6 covers every write, the design's included; none unasked, none the SOP does not carry",
          "the ones the revision added included" in six3 and "never ask the three ways for a write the SOP does not carry, and never leave one unasked" in six3)
    step117 = text.split("### Step 11.7")[1].split("### Step 7.9 F")[0]
    check("B F1 11.7: check names a Source table no record names, and sends it back to the revision",
          "every Source table in the Table Registry must be a record in Records" in step117 and "Step 11, item 4" in step117)
    close = text.split("### Step 8 F")[1]
    check("B F1 the close's 'names the same tables' line comes only from align check's 'Aligned'",
          "is said only from a check" in close and "never say the sentence from this template alone" in close
          and "only ground for the close" in text.split("### Step 7.9 F")[1].split("### Step 8 F")[0])
    lm = (SKILL / "references" / "lark-mechanics.md").read_text(encoding="utf-8")
    ps = (SKILL / "references" / "plan-sheet.md").read_text(encoding="utf-8")
    check("B F3 lark-mechanics: a grouped view orders its groups by the group field, never by a total",
          "A grouped view orders its groups by the group field, never by a total" in lm and "rollup" in lm)
    check("B F3 CP8: every expected number is the owner's; a ranking is read from the view's first row, never a grouped view",
          'Every "Expected" is said by the owner' in ps and "first row of the view as Lark displays it" in ps
          and "A grouped view cannot answer a ranking" in ps)
    six4 = text.split("## 6.4")[1].split("### Step 11.7")[0]
    check("B F4 6.4: an Owner line for solo and for organization, and a Mirror-only wording for the stamp and CP8",
          "`<Owner line>`, solo" in six4 and "`<Owner line>`, organization" in six4 and "who keys it in at After step" in six4
          and "nothing is stamped and no Owner is set." in six4 and "CP8 (no Source table)" in six4)
    check("B F4 the skill places checkpoint-tied steps, as its plan-sheet.md says; the build session moves nothing",
          "the skill writes it into the sheet at the end of that checkpoint" in six4 and "moves nothing" in six4
          and "is written at the end of that checkpoint instead" in ps)
    code, out = run([sys.executable, INTAKE, str(LIM), "--json"])
    why = next((x["why"] for x in json.loads(out)["open"] if x["id"] == "born_in_lark"), "") if code == 0 else ""
    fs = (SKILL / "references" / "from-sop.md").read_text(encoding="utf-8")
    check("B F6 the born-in-Lark question is said in his language, meaning for meaning, never read out in English",
          "exactly as printed" not in text and "in his language, meaning for meaning" in step11
          and "owner's own language" in why and "never read out" in why and "meaning for meaning" in fs, why)


# ---------------------------------------------------------------- N

ROW5 = ('从 "Orders" group 把每张单打进 Lark 的 Orders (单号 Lark 出)，急的单也打 | Siew Ling | Lim | - | - '
        '| Lark 的 Orders 有这张单 | -')


def part_n(tmp):
    print("N  core r3 F3: the script inserts the new After step and renumbers around it")
    d = os.path.join(tmp, "lim-r3")
    shutil.copytree(LIM2.parent, d)
    sop = os.path.join(d, LIM2.name)
    flow = os.path.join(d, LIM2.stem, "flow.html")
    board = os.path.join(d, LIM2.stem, "board.json")
    bs = os.path.join(d, "built-state.json")
    code, out = new_page(sop, flow, BOARDS / "lim-r2.board.json")
    check("N setup: the fixture's old map converts to the Studio page (render --convert)", code == 0 and page_data(flow), out[-300:])
    Path(sop).write_text(order_back(Path(sop).read_text(encoding="utf-8")), encoding="utf-8")   # 13.31: Order back in Records first
    filed = Path(sop).read_text(encoding="utf-8")
    m0, f0, b0 = md5(sop), md5(flow), md5(board)
    cmd = [sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order"]

    for label, extra, text in (
            ("both --step and --insert-after", ["--step", "5", "--insert-after", "4", "--row", ROW5], "give either --step"),
            ("neither", [], "give either --step"),
            ("--insert-after without --row", ["--insert-after", "4"], "--insert-after needs --row"),
            ("a row of the wrong width", ["--insert-after", "4", "--row", "a | b | c"], "--row has 3 cells; the After table needs 7"),
            ("a row whose words do not say Lark", ["--insert-after", "4", "--row",
                                                   "把每张单打进 Orders 表 | Siew Ling | Lim | - | - | 有这张单 | -"],
             "its words do not say the Order is keyed into Lark"),
            ("a step the After does not have", ["--insert-after", "40", "--row", ROW5], "--insert-after 40: the After has steps")):
        code, out = run(cmd + extra)
        check("N [ST6-066] refused, nothing written (note, page, board.json): %s" % label,
              code == 2 and "REFUSED" in out and text in out and md5(sop) == m0 and md5(flow) == f0 and md5(board) == b0, out.strip()[-250:])

    code, out = run(cmd + ["--insert-after", "4", "--row", ROW5, "--dry-run"])
    check("N [ST6-067] dry run: shows the new step 5, the moved rows, each RENUMBERED line and FLAG, writes nothing (note and map)",
          code == 0 and "| 5 | %s |" % ROW5 in out and "| 18 | 处理 Siew Ling 转来的" in out
          and "| 5 | - | creates Order | - | - |" in out and "| 6 | - | - | Order | approve+money |" in out
          and "RENUMBERED: - After step 18:" in out and "(After step 17)" in out and "(After step 13)" in out
          and "RENUMBERED: - Before step 6 / After step 6:" in out
          and "FLAG: step 3 no longer creates Order" in out and "(dry run: nothing written)" in out
          and md5(sop) == m0 and md5(flow) == f0 and md5(board) == b0, out.strip()[-600:])

    code, out = run(cmd + ["--insert-after", "4", "--row", ROW5])
    new = Path(sop).read_text(encoding="utf-8")
    check("N [ST6-068, U43, O7] run: inserted After step 5, 4 prose lines moved; no MAP line, board.json untouched, the page reprinted",
          code == 0 and "inserted After step 5" in out and "4 prose line(s)" in out and "MAP" not in out and md5(board) == b0
          and md5(flow) != f0, out.strip()[-400:])
    # the same note, renumbered by hand as round 2's test did it (key_in_lark), less the design's added write
    by_hand = key_in_lark(filed).replace("不多填栏位；开好在 Lark 那张单填 Invoice No | Siew Ling |", "不多填栏位 | Siew Ling |", 1)
    check("N the step tables are what a careful hand writes: After step 5 new, 6 to 18 moved, the Before untouched",
          step_tables(new) == step_tables(by_hand) and step_tables(new).split("## After")[0] == step_tables(filed).split("## After")[0],
          [l for l in step_tables(new).splitlines() if l not in step_tables(by_hand).splitlines()][:3])
    check("N every `After step N` past 4 in the note moved up one; the Before's numbers did not",
          "Before step 6 / After step 6:" in new and "- After step 18:" in new and "(After step 17)" in new
          and "(After step 13)" in new and "Before step 6 / After step 5:" in filed and "(After step 16)" in filed)
    rows = data_rows(new)
    check("N the Data flow: row 5 creates Order, rows 3 and 4 (nothing left to write) gone, the rest moved with their steps",
          "| 5 | - | creates Order | - | - |" in rows and len(rows) == len(data_rows(filed)) + 1 - 2
          and "| 6 | - | - | Order | approve+money |" in rows
          and not any(r.startswith(("| 3 |", "| 4 |")) and "creates Order" in r for r in rows), rows[:6])
    # ST6-072 (12.2, 13.2): cards join by step text plus R, so renumbering moves nothing; step 5 is placed by itself
    pd = page_data(flow)
    old_b = json.loads((BOARDS / "lim-r2.board.json").read_text(encoding="utf-8"))
    old_slot = {(s_["text"], s_["lane"]): (s_["stage"], old_b["boards"]["after"]["layout"]["slot"].get(s_["id"])) for s_ in old_b["boards"]["after"]["steps"]}
    new_after = pd["board"]["boards"]["after"]
    kept = [s_ for s_ in new_after["steps"] if (s_["text"], s_["lane"]) in old_slot]
    moved = [s_["text"][:20] for s_ in kept if old_slot[(s_["text"], s_["lane"])] != (s_["stage"], new_after["layout"]["slot"].get(s_["id"]))]
    auto = [f["target"] for f in findings_of(flow) if f["rule"] == "LAYOUT-AUTO-PLACED"]
    row5 = ROW5.split(" | ")[0]
    check("N [ST6-072] board.json unchanged; on the page every old After card keeps its place, step 5 is placed by itself, the Before cards unchanged",
          md5(board) == b0 and len(new_after["steps"]) == 18 and not moved
          and any(s_["id"] in auto and s_["text"] == row5 for s_ in new_after["steps"])
          and [s_["text"] for s_ in pd["board"]["boards"]["before"]["steps"]] == [s_["text"] for s_ in old_b["boards"]["before"]["steps"]],
          (moved, auto))
    code, out = run([sys.executable, SOPFLOW, "check", sop])
    check("N sopflow reads the revised SOP: 0 errors, 0 warnings", "result: 0 errors, 0 warnings" in out, out.strip()[-300:])

    code, out = run([sys.executable, SOPFLOW, "render", sop, flow, "--built-state", bs])
    fl = findings_of(flow)
    auto = [f for f in fl if f["rule"] == "LAYOUT-AUTO-PLACED"]
    # 13.31: the filed board.json has no Order (it was a Known unresolved line), so the record written back is placed by itself too
    recs_by_id = {r_["id"]: r_["name"] for r_ in page_data(flow)["board"]["records"]}
    auto_steps = [f for f in auto if f["target"] not in recs_by_id]
    auto_recs = [recs_by_id[f["target"]] for f in auto if f["target"] in recs_by_id]
    check("N [ST6-074, 12.3, 13.2, 13.31] render: one note LAYOUT-AUTO-PLACED for step 5 and one for the Order written back, no MAP line, no LINK-ORPHAN or LINK-DEAD-END (record boxes are derived, 13.10 item 2)",
          code == 0 and "MAP" not in out and len(auto_steps) == 1 and auto_recs == ["Order"]
          and not {f["rule"] for f in fl} & {"LINK-ORPHAN", "LINK-DEAD-END"} and not blocking(fl),
          ([(f["rule"], f["target"]) for f in fl if f["severity"] != "note" or f["rule"].startswith("LAYOUT")], out[-200:]))
    page1 = Path(flow).read_text(encoding="utf-8")
    code, out = run([sys.executable, SOPFLOW, "render", sop, flow, "--built-state", bs])
    check("N [ST6-075, U43] no hand fix: a second render gives the same page and the same notes",
          code == 0 and "MAP" not in out and Path(flow).read_text(encoding="utf-8") == page1, out.strip()[-300:])
    # ST6-076 RETIRED (contract 13.10 item 2): a record's boxes are never authored, the page draws them from Records
    # (home in its born_in lane, a copy in the Data Hub row), so an outside-born home box cannot sit in the Data Hub row.

    st6 = STATION.read_text(encoding="utf-8")
    step11 = st6.split("### Step 11:")[1].split("### Step 11.5")[0]
    check("N [ST6-077] Step 11 item 4: a new step is inserted by the script (dry run first); notes elsewhere are moved by hand; render reprints the map and places the new step itself",
          "--insert-after <the After step it follows> --row" in step11 and "RENUMBERED:" in step11
          and "search the wing for the SOP's name and `After step`" in step11
          and "names every box the map still needs" not in st6
          and "reprints the map from the revised note and the `board.json` beside it: the new step is placed in its person's row by itself (a `NOTE` names it)" in step11
          and "Nobody edits the map by hand." in step11)


# ---------------------------------------------------------------- C

LIM_ORDERS = [{"name": "Customer", "type": "text"}, {"name": "Discount %", "type": "number"},
              {"name": "New customer", "type": "checkbox"},
              # as the live probe 2026-11-13 read them back: a formula is typed `formula`, with its expression
              # U36 补 (r3 F1): Lim's condition reads an input worked out from the data, as tried live 2026-11-14
              # (ZZ-TEST-HCOS-U36B-derive): a new customer is one with no earlier order
              {"name": "Order Date", "type": "datetime"},
              {"name": "新客户", "type": "formula", "expression":
               "[Orders].FILTER(CurrentValue.[Customer]=[Customer] && CurrentValue.[Order Date]<[Order Date]).[Customer].COUNTA()=0"},
              {"name": "需审批", "type": "formula", "expression": "OR([新客户],[Discount %]>5)"},
              # a hand-filled input beside a real fact is allowed (补 2): the design says who fills it
              {"name": "需审批 (hand)", "type": "formula", "expression": "OR([New customer],[Discount %]>5)"},
              # the judge's probes (r3 F1): a hand-ticked checkbox in a formula wrapper
              {"name": "W OR", "type": "formula", "expression": "OR([New customer])"},
              {"name": "W EQ", "type": "formula", "expression": "[New customer]=TRUE"},
              {"name": "W NOTNOT", "type": "formula", "expression": "NOT(NOT([New customer]))"},
              {"name": "W wrap of wrap", "type": "formula", "expression": "OR([W OR])"},
              {"name": "Discount label", "type": "formula", "expression": 'IF([Discount %]>5,"high","low")'},
              {"name": "Always", "type": "formula", "expression": "1>0"}]


def part_c(tmp):
    print("C  conditional approval (U36)")
    env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark-c.json"))
    st = os.path.join(tmp, "registry-state-c.json")

    def reg(*a):
        return run([sys.executable, REGISTRY, "--lark-bin", FAKE] + list(a), env=env)

    def lark_state():
        return json.loads(Path(env["FAKE_LARK_STATE"]).read_text())

    def registry_rows():
        state = json.loads(Path(st).read_text())
        return lark_state()["bases"][state["registry_base"]["token"]]["tables"][state["tables"]["table"]]["records"]

    reg("create", "--company", "Lim Hardware", "--state", st)
    hub = json.loads(Path(st).read_text())["data_hub_base"]["token"]
    code, out = run([sys.executable, FAKE, "base", "+table-create", "--base-token", hub, "--name", "Orders",
                     "--fields", json.dumps(LIM_ORDERS, ensure_ascii=False)], env=env)
    oid = json.loads(out)["data"]["table"]["id"]
    reg("stamp-source-table", "--state", st, "--table-id", oid)
    reg("remove-default-table", "--state", st)
    base = ["register-table", "--state", st, "--table-id", oid, "--role", "Source", "--approver", "me",
            "--backup-approver", "me", "--overdue-hours", "24", "--approval"]
    for label, line, text in (
            ("a missing column", "creates when 老客户", "no column '老客户' in this table for the condition"),
            ("a column that is not a checkbox", "creates when Discount %", "is a number column, not a formula checkbox"),
            ("a checkbox a person ticks by hand", "creates when New customer", "a checkbox a person ticks by hand"),
            ("a formula that does not read as true or false", "creates when Discount label", "does not read as true or false"),
            ("a formula that reads no column (a constant)", "creates when Always", "does not read as true or false"),
            ("two conditions on one line (two whens)", "creates when 需审批 when Always", "one condition per line"),
            ("two conditions on one line (and)", "changes Discount % when New customer or 需审批", "one condition per line"),
            ("a hand-ticked checkbox wrapped in OR (r3 F1)", "creates when W OR", "checkbox in a wrapper"),
            ("a hand-ticked checkbox wrapped in =TRUE (r3 F1)", "creates when W EQ", "checkbox in a wrapper"),
            ("a hand-ticked checkbox wrapped in NOT(NOT()) (r3 F1)", "creates when W NOTNOT", "checkbox in a wrapper"),
            ("a wrapper of a wrapper (r3 F1)", "creates when W wrap of wrap", "reads only 'New customer'")):
        before = json.dumps(registry_rows(), sort_keys=True)
        code, out = reg(*(base + [line]))
        check("C %s: `%s` refused (exit 2), named as written wrong, registry untouched" % (label, line),
              code == 2 and "REFUSED" in out and text in out and json.dumps(registry_rows(), sort_keys=True) == before,
              out.strip()[:300])
    code, out = reg(*(base + ["creates when 需审批 (hand)"]))
    check("C r3 F1 a hand-typed input beside a real fact (OR(New customer, Discount % > 5)) registers: PASS (补 2)",
          code == 0 and "PASS" in out, out.strip()[-200:])
    code, out = reg(*(base + ["creates when 新客户"]))
    check("C r3 F1 the derived input alone (new customer = no earlier order) registers: PASS", code == 0 and "PASS" in out,
          out.strip()[-200:])
    code, out = reg(*(base + ["creates when 需审批\nchanges Discount % when 需审批"]))
    check("C a valid `when`: register-table PASS", code == 0 and "PASS" in out, out.strip()[-200:])
    code, out = reg("check", "--state", st)
    check("C registry check PASS with the conditions", code == 0 and "PASS" in out, out.strip()[-200:])
    bs = os.path.join(tmp, "built-c.json")
    reg("built-state", "--state", st, "--out", bs)
    t = json.loads(Path(bs).read_text())["tables"][0]
    check("C built-state carries each condition and the table's formula checkboxes (never a wrapper, a constant or an IF)",
          [(a["action"], a.get("field"), a.get("when")) for a in t["approvals"]]
          == [("creates", None, "需审批"), ("changes", "Discount %", "需审批")]
          and t.get("formula_checkboxes") == ["新客户", "需审批", "需审批 (hand)"] and "approval_errors" not in t,
          json.dumps(t, ensure_ascii=False)[:400])

    # a line someone typed into the registry by hand is read the same way: fail closed, never skipped
    rows = registry_rows()
    rid = next(iter(rows))
    s = lark_state()
    state = json.loads(Path(st).read_text())
    s["bases"][state["registry_base"]["token"]]["tables"][state["tables"]["table"]]["records"][rid]["Approval"] = "creates when New customer"
    Path(env["FAKE_LARK_STATE"]).write_text(json.dumps(s, ensure_ascii=False))
    code, out = reg("check", "--state", st)
    check("C a hand-typed `when <hand-ticked checkbox>` in the registry: check FAILS and names it",
          code != 0 and "creates when New customer" in out and "ticks by hand" in out, out.strip()[-300:])
    bs_bad = os.path.join(tmp, "built-c-bad.json")
    reg("built-state", "--state", st, "--out", bs_bad)
    tb = json.loads(Path(bs_bad).read_text())["tables"][0]
    check("C built-state fails closed on it: every write needs approval, the line listed as an error",
          [a["action"] for a in tb["approvals"]] == ["creates", "changes"] and not any(a.get("field") or a.get("when") for a in tb["approvals"])
          and any("ticks by hand" in e for e in tb.get("approval_errors", [])), json.dumps(tb, ensure_ascii=False)[:300])

    # Lim's case through Station 6: run 2's SOP, revised (part B), aligned, read against this built-state
    d = os.path.join(tmp, "lim-c")
    shutil.copytree(LIM2.parent, d)
    sop = os.path.join(d, LIM2.name)
    Path(sop).write_text(key_in_lark(order_back(Path(sop).read_text(encoding="utf-8"))), encoding="utf-8")
    run([sys.executable, ALIGN, "born-in-data-hub", sop, "--record", "Order", "--step", "5"])
    full = json.loads(Path(bs).read_text())
    full["tables"].append(json.loads((LIM2.parent / "built-state.json").read_text())["tables"][1])  # the Invoice Table Mirror
    full["tables"][0]["fields"] = sorted(set(full["tables"][0]["fields"]) | {"Invoice No"})
    bs_lim = os.path.join(tmp, "built-c-lim.json")
    Path(bs_lim).write_text(json.dumps(full, ensure_ascii=False), encoding="utf-8")
    code, out = run([sys.executable, ALIGN, "apply", sop, "--built-state", bs_lim, "--map", "Order=Orders"])
    check("C Lim: the revised SOP aligns against the registry with the conditional approval", code == 0 and "Aligned:" in out,
          out.strip()[-300:])
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs_lim])
    check("C Lim: sopflow names the conditional floor: step 5 creates Orders without `approve`, required when 需审批 is true",
          "step 5 creates Orders without `approve`" in out and "when 需审批 is true" in out and "result: 0 errors" in out,
          [l for l in out.splitlines() if "⚠️" in l][:3])
    text = Path(sop).read_text(encoding="utf-8").replace("| 5 | - | creates Orders | - | - |", "| 5 | - | creates Orders | - | approve+money |")
    Path(sop).write_text(text, encoding="utf-8")
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs_lim])
    check("C Lim: with `approve` on step 5 the floor holds, and no condition is reported wrong",
          "step 5 creates Orders without" not in out and "written wrong" not in out and "result: 0 errors" in out,
          [l for l in out.splitlines() if "⚠️" in l][:3])
    wrong = json.loads(Path(bs_lim).read_text())
    wrong["tables"][0]["approvals"][0]["when"] = "New customer"
    Path(bs_lim).write_text(json.dumps(wrong, ensure_ascii=False), encoding="utf-8")
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs_lim])
    check("C sopflow reads the condition again: `when New customer` (a hand-ticked checkbox) is reported written wrong",
          "the Approval line `creates when New customer` is written wrong" in out and "needs approval" in out,
          [l for l in out.splitlines() if "⚠️" in l][:3])
    wrong["tables"][0]["approvals"][0]["when"] = "W EQ"
    Path(bs_lim).write_text(json.dumps(wrong, ensure_ascii=False), encoding="utf-8")
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs_lim])
    check("C r3 F1 sopflow: `when W EQ` ([New customer]=TRUE, a wrapped hand-ticked checkbox) is reported written wrong",
          "the Approval line `creates when W EQ` is written wrong" in out and "only wraps one" in out,
          [l for l in out.splitlines() if "⚠️" in l][:3])
    del wrong["tables"][0]["formula_checkboxes"]
    wrong["tables"][0]["approvals"][0]["when"] = "需审批"
    Path(bs_lim).write_text(json.dumps(wrong, ensure_ascii=False), encoding="utf-8")
    code, out = run([sys.executable, SOPFLOW, "check", sop, "--built-state", bs_lim])
    check("C sopflow on a built-state that does not list formula checkboxes: the condition is reported, never passed",
          "does not say which columns are formula checkboxes" in out, [l for l in out.splitlines() if "⚠️" in l][:3])

    # the texts
    st6 = STATION.read_text(encoding="utf-8")
    six3 = st6.split("## 6.3")[1].split("### 4.")[0]
    check("C 6.3: a conditional answer becomes one formula checkbox and `when`, K and CR named",
          "An answer with a condition" in six3 and "`creates when 需审批`" in six3
          and "only by the Data Owner and him, through a change request" in six3 and "One condition per line" in six3)
    check("C r3 F1 6.3: each input worked out from the data where it can be; never a checkbox, bare or wrapped",
          "Work each input out from the data where it can be" in six3 and "bare or wrapped in a formula" in six3
          and "counting that customer's earlier orders" in six3 and "`OR([新客户], [Discount %] > 5)`" in six3)
    check("C r3 F1 6.3: says who fills what the formula reads; no sentence says the formula alone decides",
          "Say who fills what the formula reads" in six3 and "Whoever fills an input can move the threshold" in six3
          and "changing the formula changes who has to approve" not in st6 and "only the formula" not in st6.lower())
    check("C r3 F4 6.3: no stand-in names him twice and says the order waits; a repeated approval is asked once and revised",
          "**No stand-in**" in six3 and "--approver me --backup-approver me" in six3 and "that order waits" in six3
          and "repeats an approval step the SOP already has" in six3 and "ask once which one counts" in six3
          and "Step 11 item 4" in six3 and "Credit or discount approval" in six3)
    check("C 6.3: M's floor stays: a condition narrows, never switches a category off",
          "**The floor stays.**" in six3 and "never switch it off" in six3)
    check("C 6.4: the table with a condition is registered after its formula exists (CP5)", "at the end of CP5" in st6)
    fs = (SKILL / "references" / "from-sop.md").read_text(encoding="utf-8")
    lm = (SKILL / "references" / "lark-mechanics.md").read_text(encoding="utf-8")
    readme = (PAYLOAD / "scripts" / "registry" / "README.md").read_text(encoding="utf-8")
    check("C r3 F1 the schema skill: derive the input, say who fills the rest; lark-mechanics has the tried formula",
          "Work each input out from the data where it can be" in fs and "Say who fills what it reads" in fs
          and "changing this formula changes who has to approve" not in fs
          and ".[Customer].COUNTA()=0" in lm and "tried on a test Base" in lm)
    ps = (SKILL / "references" / "plan-sheet.md").read_text(encoding="utf-8")
    check("C r3 F2 CP7 reports a row count and names, never an amount; CP8's Expected is the owner's own number",
          "as a row count and names, never as an amount or a total" in ps and "it is his own number" in ps
          and "never with figures read from an export" in fs)
    check("C the schema skill adds the formula checkbox in the design; lark-mechanics says how Lark types a formula",
          "An approval with a condition becomes a formula column" in fs and "A formula's field type never says what it returns" in lm)
    check("C the registry README and schema carry the grammar",
          "`when <column>`:" in readme and "when <formula checkbox column>" in (PAYLOAD / "scripts" / "registry" / "registry-schema.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- S

def part_s():
    print("S  station-6.md")
    text = STATION.read_text(encoding="utf-8")
    code, out = run([sys.executable, REGISTRY, "--help"])
    for verb in ("check", "stamp-source-table", "register-table", "remove-default-table", "built-state"):
        check("S names `%s`, and registry.py has it" % verb, verb in text and verb in out)
    for path in ("scripts/station-6/align_records.py", "scripts/backup/README.md",
                 "skills/breakthrough-sop-builder/scripts/sopflow.py", "scripts/machinery-roster/roster.py"):
        exists = (PAYLOAD / path).exists() or path == "scripts/backup/README.md"
        check("S names %s%s" % (path, " (block B writes it)" if path.endswith("README.md") else ""),
              path in text and exists)
    for must in ("two sittings", "register-table", "stamp-source-table", "Owner", "Created by",
                 "worked out by itself", "the person changes it directly", "a manager approves it",
                 "remove-default-table", "align_records.py", "setup_station: 6", "Steps added by the caller"):
        check("S says %r" % must, must in text)
    steps = re.findall(r"^### (Step [0-9.]+(?: [A-Z])?):", text, re.M)
    check("S the steps are `### Step` headings, in order, for setup's resume rule (master ruling A2)",
          steps == ["Step 11", "Step 11.5", "Step 11.7", "Step 7.9 F", "Step 8 F"], ", ".join(steps))
    check("S reads company_mode: and lark_time_zone: from bootstrap-progress, never asks again",
          "`company_mode:`" in text and "`lark_time_zone:`" in text)
    lm = (SKILL / "references" / "lark-mechanics.md").read_text(encoding="utf-8")
    check("S schema skill takes the time zone from the caller (lark_time_zone: or registry.py time-zone, read only)",
          "`lark_time_zone:`" in lm and "time-zone --state" in lm and "never ask the owner for it again" in lm
          and "in preflight" not in lm)
    step117 = text.split("### Step 11.7")[1].split("### Step 7.9 F")[0]
    check("S 11.7 names the four shapes, the view among them (F2)",
          all(x in step117 for x in ('"Order=Orders"', '"Order=Orders+Order Lines"', '"Delivery=Orders (签收照片)"',
                                     '"Overdue list=Invoice Table [Late]"')) and "four shapes" in step117)
    roles = (SKILL / "references" / "data-hub-roles.md").read_text(encoding="utf-8")
    check("S the schema skill's line names the same four shapes (F2)",
          "**Table, column or view**" in roles and "two tables, a column on another table, or a view of another table" in roles)
    # ST6-084 RETIRED: U43 (after the finish nobody edits the map by hand) and contract 12.2, 13.2 (align edits the
    # filed note only; render reprints the page, dropping stale cards and placing new ones with `note` findings).
    # Its replacement is pinned by ST6-011, ST6-068 and ST6-072 above. (station-6.md 11.7 still keeps a hand step
    # for an old map the owner chose not to convert, run with --restamp-old: that path is J3's, not this check's.)
    rosters = [l for l in text.splitlines() if "roster.py" in l and "python3" in l]
    check("S every roster reprint carries --wing <the SOP's wing> (F5)",
          rosters and all("--wing <the SOP's wing>" in l for l in rosters), rosters)
    check("S a person's write on a Mirror stays in the software (F7)",
          "Never move a person's write onto a Mirror" in step117 and "in [[SQL-Account]]" in step117)
    wiring = text.split("### Step 7.9 F")[1].split("### Step 8 F")[0]
    check("S [ST6-085] the wiring check renders the map (the Studio page) too: exits 0 with no ERROR, and an old map kept unconverted prints no MAP line",
          "sopflow.py render <sop> <the SOP's folder>/flow.html --built-state <built-state.json>` exits 0 with no `ERROR`" in wiring
          and "prints no `MAP` line" in wiring)
    close = "\n".join(l for l in text.split("### Step 8 F")[1].splitlines() if l.startswith(">"))
    check("S the close text never says later / at home", close and not re.search(r"\b(later|at home|when you have time)\b", close, re.I))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dbs", default=str(REPO.parent / "breakthrough-database-skills"))
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        part_m(args.dbs)
        part_p(args.dbs, tmp)
        part_i(tmp)
        part_a(tmp)
        part_a2(tmp)
        part_u(tmp)
        part_b(tmp)
        part_n(tmp)
        part_c(tmp)
        part_r(tmp)
        part_s()
    failed = [r for r in RESULTS if not r[1]]
    print("")
    print("%d checks, %d passed, %d failed" % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
