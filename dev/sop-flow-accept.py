#!/usr/bin/env python3
"""
sop-flow-accept.py - acceptance harness for the SOP Builder's data flow
(Station 4): the three tables, the map, the Master Table, the Machinery
Roster, and the print into the standalone repo.

WHAT IT RUNS AGAINST
    dev/fixtures/sop-flow/vault/: a tiny vault for an invented filter-cartridge
    trader (Tan the owner, Mei, Raj, an outsourced bookkeeper). Its one SOP,
    接单到收款, is the sample process the design was approved on: nine steps,
    a Watcher on the order group, a Gate bot, the owner's Session opening the
    invoice, a Pipe copying invoices and payments from the accounting
    software. It carries a Before (today, nine steps) and an After (the
    decided new way, nine steps, three of them unchanged), and its Data flow
    and Records belong to the After. A second SOP, 新型号上架, is written the
    old way (seven columns, no After, no data tables) and must still read.

    Every run copies the fixture into a throwaway folder first. Nothing in
    the repo is written.

WHAT IT CHECKS
    1. The checker on the fixture: zero errors, the three machines with the
       names the rule gives them, the gate tag on every step, `external`
       worked out on step 6 only, the missing knowledge page, and the Before
       against the After (3 of 9 landed, which steps are still to land).
    2. The old seven-column SOP still reads, as steps only.
    3. Every closed list refuses what is outside it (one broken copy each),
       the old route words included, with their new names.
    4. No vault: both halves run, the After changes steps and people only.
       No hand, no route, no machines, the Data flow on the After steps,
       the landing count said, and not one word about Sessions, bots,
       Lark, the Data Hub or a machine in the output or on the map.
    5. The render (re-homed by the check map kept outside this repo, U44): the
       fixture's old map is refused until --convert, then the Studio page in
       read-only mode is written from the note plus the closet's board.json;
       only its data block changes, twice the same, and a step with no card
       is placed and named by LAYOUT-AUTO-PLACED, never refused.
    6. The page and canvas/template.html share their style and renderer; the
       shipped example board validates; the page loads nothing from the network.
    7. In headless Chrome (skipped, and said so, when Chrome is not there),
       through the page's DOM contract (contract 12.6, check map 7b): the
       Before plain with its "changes" marks; the After with the badges,
       lines, strip and landed count the data says; a Master Table per board.
    The fixture vault's Employees pages make Mei and 记账员 managers
    (contract 12.1, 13.20), so under U42 each Watcher step's R presses Confirm.
    8. The Machinery Roster: its sections, its counts, the numbers it stamps
       into the map, a whole reprint byte for byte, and a built-state file
       (one machine built, one named by the registry, one orphan, a looser
       approval, a later install).
    9. The SOP note template in the doctrine's note templates is the one in
       finalize.md, verbatim.
   10. The print into a copy of the standalone repo is whole and reads back.
   11. Red lines on the shipped text: no em dash, no double dash, no names
       from the author's own businesses (read from MSB_PRIVATE_NAMES or
       MSB_PRIVATE_NAMES_FILE, never written here).
   12. The interview's shape is pinned in the text: upper and lower half,
       no cap on questions, two fresh agents and at most three rounds, the
       old caps and the old route words gone.
   13. Acceptance round 1 (2026-11-13): the critic carries the principle
       (F2); a Gate bot on a WhatsApp step and on the owner's step is warned
       (F3); stage 6's card lines come from a roster dry run (F4); same words
       with an unbuilt machine wait (F5); one roster per wing (F6); a no-vault
       map carries no vault word in its file (F13); R equal to A is their own
       rule (F14); step 1's 4b21f45 built-state read; the text nits.
   14. The rulings U29 (a hole only staff can fill stops the sitting, with a
       forwardable WhatsApp draft, and the Before is never locked around it)
       and U30 (a Watcher's card goes to R on Lark, else the step's A, who
       needs a Lark account, else someone higher written into A).
   15. Acceptance round 2 (2026-11-13): Gaps today (N1); who is on Lark read
       from one line on the person's page, the dry run and the filed roster
       alike (N2); both agents told one card per Watcher record (N3 interim);
       a record nobody writes stays in Records (N4); a reminder needs a
       producer (N5); no Session for staff (N6); the menu before the roster
       (N8); the text nits N9 and N11.
   16. N3 as ruled (Plan U32): one Confirmation Card per batch of
       Watcher drafts; how often is written in the hand, a missing one is a
       GAP, one Watcher has one clock, and the roster prints its card line.
   17. Acceptance round 3 (2026-11-13): no machine posts into a chat app
       (R3-1); the owner's own Lark arrives at Station 5 (R3-2); At a glance
       names who gets each Watcher card from the card's own source (R3-3);
       the GAP refusal kept by the scripts (R3-4); only a step that gets a
       reminder needs a producer (R3-5); Gaps today drawn on the Before (R3-6);
       single questions (R3-7); file names, no Pipe approval, only AI users of
       a Mirror (R3-9); one card per presser (R3-11).

    ⛔ Green means the scripts and the text hold their shape. Whether a clean
    session can run a real Station 4 sitting from this text is a question only
    a clean session answers, by doing it; this script cannot.

USAGE
    python3 dev/sop-flow-accept.py [--keep]

    --keep leaves the throwaway folder in place and prints its path.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PAYLOAD = os.path.join(REPO, "my-second-brain")
SKILL = os.path.join(PAYLOAD, "skills", "breakthrough-sop-builder")
SOPFLOW = os.path.join(SKILL, "scripts", "sopflow.py")
ROSTER = os.path.join(PAYLOAD, "scripts", "machinery-roster", "roster.py")
PRINTER = os.path.join(HERE, "print-standalone-sop-builder.py")
FIXTURE = os.path.join(HERE, "fixtures", "sop-flow", "vault")
STUDIO = os.path.join(SKILL, "canvas")
INDEX = os.path.join(STUDIO, "template.html")
EXAMPLE = os.path.join(STUDIO, "example-board.json")
SCHEMA = os.path.join(STUDIO, "board.schema.json")
NV_BOARD = os.path.join(HERE, "fixtures", "sop-studio", "boards", "no-vault.board.json")
_ssa = None


def ssa():
    """The Studio harness's helpers (probe, data block, schema check), loaded from dev/sop-studio-accept.py."""
    global _ssa
    if _ssa is None:
        spec = importlib.util.spec_from_file_location("sop_studio_accept", os.path.join(HERE, "sop-studio-accept.py"))
        _ssa = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_ssa)
    return _ssa


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()
SOP_REL = os.path.join("04_Demo-Business-Wing", "03_SOP")
NOTE = "接单到收款"
OLD = "新型号上架"
DATE = "2026-11-13"

# Names that must never appear in shipped text. Real ones are never written in
# this repo, since a list of forbidden words publishes those words: they come
# from MSB_PRIVATE_NAMES (comma separated) and from the file MSB_PRIVATE_NAMES_FILE
# names (one per line, # starts a comment), both kept outside the repo. The
# invented ones below keep the check running where neither is set.
FAKE_NAMES = ["Zz Example Trading", "Contoso Kopi"]


def private_names():
    names = list(FAKE_NAMES)
    names += [n.strip() for n in os.environ.get("MSB_PRIVATE_NAMES", "").split(",") if n.strip()]
    path = os.environ.get("MSB_PRIVATE_NAMES_FILE", "")
    if path:
        with open(os.path.expanduser(path), encoding="utf-8") as fh:
            names += [ln.split("#", 1)[0].strip() for ln in fh if ln.split("#", 1)[0].strip()]
    return names
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# contract 12.1, 13.20: the fixture vault's Employees pages make Mei and 记账员 managers.
# A test that writes a person's page keeps that line (person_page below).
ROLE_LINES = {"Mei": "- Company role: manager", "记账员": "- Company role: manager"}


def person_page(emp, who, line):
    os.makedirs(emp, exist_ok=True)
    body = "\n".join(x for x in (ROLE_LINES.get(who, ""), line) if x)
    with open(os.path.join(emp, who + ".md"), "w", encoding="utf-8") as fh:
        fh.write("---\ntype: employee\nstatus: active\n---\n\n# %s\n\n%s\n" % (who, body))

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  [%s]" % detail) if detail and not ok else ""))


def run(args, cwd=None):
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True, cwd=cwd)
    return p.returncode, p.stdout + p.stderr


def check_json(note, vault=None):
    args = [SOPFLOW, "check", note, "--json"]
    if vault:
        args += ["--vault", vault]
    rc, out = run(args)
    try:
        return rc, json.loads(out)
    except ValueError:
        return rc, {"_raw": out}


L8 = "记账员 (接单到收款 After step 8, the step's R, but 记账员 does not use Lark). 记账员 needs a Lark account for this, and must already be able to add these rows; without that, write someone higher in that step's R, up to Tan. ⬜ Backup confirmer"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="sop-flow-accept-")
    vault = os.path.join(tmp, "vault")
    shutil.copytree(FIXTURE, vault)
    sop_dir = os.path.join(vault, SOP_REL)
    note = os.path.join(sop_dir, NOTE + ".md")
    html = os.path.join(sop_dir, NOTE, "flow.html")
    try:
        # 1 ---------------------------------------------------------------
        rc, d = check_json(note, vault)
        check("1a checker exits 0 on the fixture", rc == 0, "rc=%s %s" % (rc, d.get("errors") or d.get("_raw", "")[:300]))
        check("1b zero errors, zero warnings", d.get("errors") == [] and d.get("warnings") == [], "%s %s" % (d.get("errors"), d.get("warnings")))
        ms = [(m["n"], m["name"], m["kind"], m["family"], m["status"], m["steps"]) for m in d.get("machines", [])]
        want = [(1, "订单群 watcher", "Watcher", "resident worker", "not built", [1]),
                (2, "Staff gate", "Gate bot", "Lark bot", "not built", [2, 3, 5, 9]),
                (3, "会计软件 pipe", "Pipe", "resident worker", "not built", [9])]
        check("1c three machines, named by the rule, numbered by first use; only an AI step uses the Mirror (step 7 reads the invoice by hand in 会计软件, R3-9)", ms == want, str(ms))
        gates = {s["n"]: (s["gate"] or {}).get("label") for s in d.get("steps", [])}
        want_g = {1: None, 2: "approval · Tan", 3: None, 4: None, 5: None,
                  6: "money · external · Tan says yes first", 7: "outward · by hand", 8: None, 9: "outward · by hand"}
        check("1d the yellow tag on every step", gates == want_g, str(gates))
        ext = [s["n"] for s in d.get("steps", []) if "external" in s.get("classes", [])]
        check("1e `external` worked out on step 6 only (step 8 writes outside but by hand)", ext == [6], str(ext))
        check("1f the missing knowledge page is named", d.get("pages_missing") == ["送货路线"], str(d.get("pages_missing")))
        roles = {r["name"]: r["role"] for r in d.get("records", [])}
        check("1g record roles: Source, Mirror, stays outside",
              roles == {"Order": "Source", "Delivery": "Source", "Invoice": "Mirror", "Payment": "Mirror",
                        "Bank transaction": "stays in 网上银行, not copied"}, str(roles))
        check("1h registry not connected reads as all not built", d.get("registry", {}).get("connected") is False and d.get("built") == {"built": 0, "total": 3})
        land = d.get("landing") or {}
        check("1j Before against After: 3 of 9 landed, the rest named", d.get("flow_on") == "after" and land == {
            "landed": 3, "total": 9, "pending": [1, 2, 3, 5, 6, 9], "changing": [1, 2, 3, 5, 6, 9], "done": False}, str(land))
        same = {b["n"]: b.get("same_as_after") for b in d.get("before", [])}
        check("1k each unchanged Before step points at its After step", len(same) == 9 and {k: v for k, v in same.items() if v} == {4: 4, 7: 7, 8: 8}, str(same))
        rc, txt = run([SOPFLOW, "check", note, "--vault", vault])
        check("1i the human checklist names the Remote Port add-on for Tan, and what is still to land", "add Tan's Remote Port" in txt and "1 missing" in txt
              and "3 of 9 After steps have landed" in txt and "After steps still to land: 1, 2, 3, 5, 6, 9" in txt, txt[-600:])
        # the landing rule: rewrite every changed Before step to its After words, and the checker says it has all landed
        base0 = open(note, encoding="utf-8").read()
        bpart, apart = base0.split("## After", 1)
        arows = re.findall(r"^\| (\d) \| .*$", apart.split("## Data flow")[0], re.M)
        alines = {m.group(1): m.group(0) for m in re.finditer(r"^\| (\d) \| .*$", apart.split("## Data flow")[0], re.M)}
        landed_txt = re.sub(r"^\| (\d) \| .*$", lambda m: alines[m.group(1)], bpart, flags=re.M) + "## After" + apart
        lp = os.path.join(tmp, "landed.md")
        with open(lp, "w", encoding="utf-8") as fh:
            fh.write(landed_txt)
        rc, dl = check_json(lp, vault)
        ll = dl.get("landing") or {}
        waits = {s["n"]: s.get("waiting") for s in dl.get("steps", []) if s.get("waiting")}
        check("1l every Before step rewritten, no machine built: the hand-and-Session steps have landed, the machine steps wait (F5)",
              len(arows) == 9 and ll.get("landed") == 4 and ll.get("pending") == [1, 2, 3, 5, 9] and ll.get("done") is False
              and waits == {1: "same words, waiting on machine 1", 2: "same words, waiting on machine 2", 3: "same words, waiting on machine 2",
                            5: "same words, waiting on machine 2", 9: "same words, waiting on machine 2"}, "%s %s" % (ll, waits))
        allb = os.path.join(tmp, "all-built.json")
        with open(allb, "w", encoding="utf-8") as fh:
            json.dump({"built_state_version": 1, "read_at": DATE, "registry_schema": "test", "tables": [], "machines": [
                {"kind": "Watcher", "name": "订单群 watcher", "source": "订单群", "installed": "2026-11-01", "grants": []},
                {"kind": "Gate bot", "name": "Staff gate", "installed": "2026-11-01", "grants": []},
                {"kind": "Pipe", "name": "会计软件 pipe", "source": "会计软件", "route": "api", "installed": "2026-11-01", "grants": []}]}, fh, ensure_ascii=False)
        rc, out = run([SOPFLOW, "check", lp, "--vault", vault, "--built-state", allb, "--json"])
        check("1m and once every machine reads as built too, everything has landed", (json.loads(out).get("landing") or {}).get("done") is True, out[:300])

        # 2 ---------------------------------------------------------------
        rc, d2 = check_json(os.path.join(sop_dir, OLD + ".md"), vault)
        check("2  a seven-column SOP with no data tables still reads", rc == 0 and d2.get("shape") == "steps-only" and len(d2.get("steps", [])) == 1 and d2.get("errors") == [], str(d2)[:300])

        # 3 ---------------------------------------------------------------
        base = open(note, encoding="utf-8").read()
        broken = [
            ("hand outside the list", "| 3 | Gate bot | - | Order | - |", "| 3 | Lark bot | - | Order | - |", "is not one of `-`"),
            ("a Watcher with no source", "| 1 | Watcher @ 订单群 · batch: 每天两次 |", "| 1 | Watcher |", "names what it listens to"),
            ("`external` written by hand", "| 6 | Session | creates Invoice | Order, Delivery | money |", "| 6 | Session | creates Invoice | Order, Delivery | money + external |", "is worked out, never written"),
            ("a record not in Records", "| 5 | Gate bot | creates Delivery |", "| 5 | Gate bot | creates Receipt |", "`Receipt` is not in Records"),
            ("route `-` on an outside record", "| Invoice | [[会计软件]] | api |", "| Invoice | [[会计软件]] | - |", "`-` means born in the Data Hub"),
            ("route outside the list", "| Payment | [[会计软件]] | api |", "| Payment | [[会计软件]] | sync |", "is not one of"),
            ("an old route word, with its new name", "| Payment | [[会计软件]] | api |", "| Payment | [[会计软件]] | file |", "route `file` was renamed `auto-export`"),
            ("two rows for one step", "| 7 | - | - | Invoice | outward |", "| 7 | - | - | Invoice | outward |\n| 7 | - | - | Payment | - |", "has two rows"),
            ("a Data flow step not in the After", "| 9 | Gate bot |", "| 19 | Gate bot |", "step 19 is not in the After step table"),
            ("an `## After` with no table", "## After\n\n| # | Step |", "## After\n\nTo be decided.\n\n| Nope | Step |", "`## After` has no step table"),
            ("a write verb outside the list", "| 2 | Gate bot | changes Order (送货日期) |", "| 2 | Gate bot | updates Order |", "is not `creates"),
        ]
        bad = os.path.join(tmp, "broken.md")
        for label, a, b, msg in broken:
            assert a in base, a
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write(base.replace(a, b, 1))
            rc, d3 = check_json(bad, vault)
            errs = " ".join(d3.get("errors", []))
            if label == "route `-` on an outside record":
                # 13.30 W3 (g): now the lint floor ROUTE-HOME-MISMATCH (one owner, sopboard.lint), no longer a parse error
                fl = [f for f in d3.get("findings", []) if f.get("rule") == "ROUTE-HOME-MISMATCH"]
                check("3  refused: %s (13.30: the floor ROUTE-HOME-MISMATCH, not a parse error; exit still 1)" % label,
                      rc == 1 and msg not in errs and fl and fl[0].get("severity") == "floor"
                      and any(msg in w for w in d3.get("warnings", [])), "rc=%s %s %s" % (rc, errs[:200], fl))
                continue
            check("3  refused: %s" % label, rc == 1 and msg in errs, "rc=%s %s" % (rc, errs[:200]))

        # 4 ---------------------------------------------------------------
        # no vault: both halves, the After changes steps and people only (no machines)
        NV_AFTER = [
            ("1", None),
            ("2", "| 2 | 排明天的送货: 在每张订单旁写上送货日期, 把明天要送的单截图发到公司群 | Mei | Tan | - | Raj | 公司群里有明天的送货单截图 | [[送货路线]] |"),
            ("3", "| 3 | 看公司群里明天要送的单, 照单捡货装车 | Raj | Tan | - | - | 车上的货跟今天的单对得上 | - |"),
            ("4", None), ("5", None),
            ("6", "| 6 | 照订单和签收, 在会计软件开 invoice | Mei | Tan | - | Tan | 会计软件里有这张 invoice | - |"),
            ("7", None), ("8", None), ("9", None)]
        before_rows = {m.group(1): m.group(0) for m in re.finditer(r"^\| (\d) \| .*$", base[:base.index("\n## After\n")], re.M)}
        nv_after = "\n".join(row or before_rows[n] for n, row in NV_AFTER)
        nv = base[:base.index("The step table above is the Before")] + \
            "The step table above is the Before: how the work is done today, and what staff follow until something lands. The After below is the decided new way; the two tables after it belong to its steps and say where each record lives and which steps touch money or leave the company. The day people really work the new way, the matching Before step is rewritten to read exactly as its After step.\n\n" + \
            "## After\n\n| # | Step | R | A | C | I | Done looks like | Read first |\n|---|---|---|---|---|---|---|---|\n" + nv_after + "\n\n" + \
            """## Data flow

| Step | Writes | Reads | Class |
|---|---|---|---|
| 1 | creates Order | - | - |
| 2 | changes Order (送货日期) | - | - |
| 3 | - | Order | - |
| 5 | creates Delivery | - | - |
| 6 | creates Invoice | Order, Delivery | money |
| 7 | - | Invoice | outward |
| 8 | creates Payment | Bank transaction | - |
| 9 | - | Invoice, Payment | outward |

## Records

| Record | Born in |
|---|---|
| Order | Excel 订单簿 |
| Delivery | 公司 WhatsApp 群 |
| Invoice | [[会计软件]] |
| Payment | [[会计软件]] |
| Bank transaction | [[网上银行]] |

""" + base[base.index("## Only the owner can do"):]
        nv = nv.replace("会计软件的 API key 开在谁的帐号下还没定 (只有 Tan 的帐号开得出)。", "Mei 开 invoice 要 Tan 在会计软件给她开单权限, 还没开。")
        nvdir = os.path.join(tmp, "no-vault")
        os.makedirs(nvdir)
        nvnote = os.path.join(nvdir, NOTE + ".md")
        with open(nvnote, "w", encoding="utf-8") as fh:
            fh.write(nv)
        rc, d4 = check_json(nvnote)
        check("4a no-vault note (Before and a process/people After) reads with zero errors", rc == 0 and d4.get("errors") == [], str(d4.get("errors") or d4.get("_raw", ""))[:300])
        lnd = d4.get("landing") or {}
        check("4b no vault: no hands, no machines, no registry, the Data flow on the After steps", d4.get("shape") == "record-only"
              and not any(k in d4 for k in ("machines", "registry", "built"))
              and not any(k in s for s in d4.get("steps", []) for k in ("hand", "hand_kind", "machines")) and d4.get("flow_on") == "after", "%s %s" % (d4.get("shape"), d4.get("flow_on")))
        check("4c no vault: 6 of 9 After steps already today, still to land 2, 3, 6 (a new R alone is a change)",
              lnd.get("landed") == 6 and lnd.get("total") == 9 and lnd.get("pending") == [2, 3, 6], str(lnd)[:200])
        rc, txt4 = run([SOPFLOW, "check", nvnote])
        leaks = [w for w in ("Session", "Gate bot", "Watcher", "Lark", "Data Hub", "Remote Port", "Machine", "machine") if w in txt4]
        check("4d the no-vault checklist never mentions a Session, a bot, Lark, the Data Hub or a machine", not leaks, "%s in: %s" % (leaks, txt4[:400]))
        check("4e the no-vault checklist says the Before and After difference", "6 of 9 After steps have landed" in txt4, txt4[:400])
        gates4 = {s["n"]: (s["gate"] or {}).get("label") for s in d4.get("steps", [])}
        check("4f by-hand classes still show without a vault", gates4.get(7) == "outward · by hand" and gates4.get(6) == "money · by hand", str(gates4))
        # the no-vault map (SF-022): the Studio read-only page, rendered from the note plus a no-vault board.json for layout
        nvhtml = os.path.join(nvdir, NOTE, "flow.html")
        os.makedirs(os.path.dirname(nvhtml))
        shutil.copy(NV_BOARD, os.path.join(nvdir, NOTE, "board.json"))
        rc, out = run([SOPFLOW, "render", nvnote, nvhtml, "--date", DATE])
        check("4g [SF-022] the no-vault page renders from note plus board.json with no MAP problem", rc == 0 and "MAP" not in out and os.path.isfile(nvhtml), out[-300:])
        if os.path.exists(CHROME):
            pn = ssa().probe_page(nvhtml, "#after", tmp) or {}
            na = pn.get("after") or {}
            check("4h [SF-023] the no-vault After board opens: no hand badges, no Data Hub, no machinery strip, 6 steps same as today",
                  pn and not na.get("hands") and not any("Data Hub" in x for x in na.get("lanes", [])) and pn.get("machines") == 0
                  and na.get("same") == 6 and "6 of 9" in (pn.get("landed") or "") and "After · not decided yet" not in read(nvhtml), str(pn)[:300])
        else:
            check("4h [SF-024] headless Chrome not found: no-vault map check SKIPPED (not passed)", True)

        # 5 ---------------------------------------------------------------
        # The fixture's flow.html is an old map, kept on purpose as the "both kinds" fixture (Plan 4.5 item 5):
        # render leaves it alone until --convert (contract 13.17 item 5, J3), then writes the Studio page.
        old_map = open(html, "rb").read()
        rc, out = run([SOPFLOW, "render", note, html, "--vault", vault, "--date", DATE])
        check("5a0 [13.17 item 5, J3] render onto the old map refuses and leaves it as it was", rc != 0 and "old map: convert with --convert on the owner's yes" in out
              and open(html, "rb").read() == old_map, out[-300:])
        rc, out = run([SOPFLOW, "render", note, html, "--vault", vault, "--date", DATE, "--convert"])
        check("5a [SF-025] render --convert exits 0 with no MAP problem; the old map is kept as flow.old.html",
              rc == 0 and "MAP" not in out and 'id="studio-data"' in read(html) and open(os.path.join(sop_dir, NOTE, "flow.old.html"), "rb").read() == old_map, out[-300:])
        after = read(html)
        idx = read(INDEX)
        page_code = lambda t: re.sub(r"\s+", " ", re.sub(r'<script type="application/json" id="studio-data">.*?</script>', "", t, flags=re.S)).strip()  # noqa: E731
        live_cut = re.sub(r"\s+", " ", ssa().strip_live(idx)).strip()
        run([SOPFLOW, "render", note, html, "--vault", vault, "--date", "2026-12-31"])
        check("5b [SF-026] render changes nothing outside the data block: the page is canvas/template.html less its /*live*/ blocks and data-shape=\"live\" elements (13.27)",
              page_code(read(html)) == page_code(after) == live_cut)
        run([SOPFLOW, "render", note, html, "--vault", vault, "--date", DATE])
        data = ssa()._block(read(html)) or {}
        bd_, pr_ = data.get("board") or {"boards": {"before": {"steps": []}, "after": {"steps": []}}, "records": []}, data.get("printed") or {}
        check("5c [SF-027] the block holds 9 Before steps, 9 After steps, 5 records, 3 machines, read-only",
              data.get("mode") == "read-only" and len(bd_["boards"]["before"]["steps"]) == 9 and len(bd_["boards"]["after"]["steps"]) == 9
              and len(bd_["records"]) == 5 and len(pr_.get("machines", [])) == 3)
        after = read(html)
        run([SOPFLOW, "render", note, html, "--vault", vault, "--date", DATE])
        check("5d [SF-028] rendering twice gives the same file", read(html) == after)
        # SF-029 (CHANGE, 12.3, 13.2): a step with no card in board.json is placed and named, never refused
        main_board = json.loads(read(os.path.join(sop_dir, NOTE, "board.json")))
        for label, which, ns in (("an After step", "after", [8]), ("a Before step", "before", [3]), ("the whole After board", "after", list(range(1, 10)))):
            cd = os.path.join(tmp, "cut-%s-%d" % (which, len(ns)))
            shutil.copytree(vault, cd)
            cb = json.loads(json.dumps(main_board))
            gone_text = [cb["boards"][which]["steps"][n - 1]["text"] for n in ns]
            gone = {cb["boards"][which]["steps"][n - 1]["id"] for n in ns}
            side = cb["boards"][which]
            side["steps"] = [x for x in side["steps"] if x["id"] not in gone]
            side["links"] = [k for k in side["links"] if k["from"] not in gone and k["to"] not in gone]
            for g in gone:
                side["layout"]["slot"].pop(g, None)
            cb["only_owner"] = [o for o in cb["only_owner"] if o["step"] not in gone]
            with open(os.path.join(cd, SOP_REL, NOTE, "board.json"), "w", encoding="utf-8") as fh:
                json.dump(cb, fh, ensure_ascii=False)
            cmap = os.path.join(cd, SOP_REL, NOTE, "flow.html")
            rc, out = run([SOPFLOW, "render", os.path.join(cd, SOP_REL, NOTE + ".md"), cmap, "--vault", cd, "--date", DATE])
            dd = ssa()._block(read(cmap)) or {}
            fl = (dd.get("printed") or {}).get("findings", [])
            auto = [x for x in fl if x["rule"] == "LAYOUT-AUTO-PLACED"]
            named = sorted(x["text"] for a in auto for x in dd["board"]["boards"][which]["steps"] if x["id"] == a["target"]) if dd else []
            rc2, dc = check_json(os.path.join(cd, SOP_REL, NOTE + ".md"), cd)
            check("5e [SF-029] a missing card is placed and noted, never refused: %s" % label,
                  rc == 0 and named == sorted(gone_text) and len(dd["board"]["boards"][which]["steps"]) == 9
                  and not {x["rule"] for x in fl} & {"LINK-ORPHAN", "LINK-DEAD-END"} and dc.get("warnings") == [], (out[-200:], [(x["rule"], x["target"]) for x in fl]))

        # 6 ---------------------------------------------------------------
        def part(s_, pat):
            m = re.search(pat, s_, re.S)
            return m.group(0) if m else None
        idx_live_cut = ssa().strip_live(idx)
        for label, pat in (("style", r"<style>.*?</style>"), ("renderer", r'<script id="studio-page">.*?</script>')):
            a, b = part(idx_live_cut, pat), part(after, pat)
            check("6  [SF-030] the exported page and canvas/template.html share the %s (less /*live*/ parts)" % label, a is not None and a == b)
        try:
            ex = json.loads(read(EXAMPLE))
            exerr = ssa().validate(ex, json.loads(read(SCHEMA))) + ssa().board_ids_consistent(ex)
        except ValueError as e:
            exerr = [str(e)]
        check("6  [SF-031] canvas/example-board.json parses and validates against board.schema.json; no travel board", not exerr
              and not re.search(r"(?i)travel|flight|hotel", read(EXAMPLE)), exerr[:3])
        exported = re.sub(r'<script type="application/json" id="studio-data">.*?</script>', "", after, flags=re.S)
        net = re.findall(r'(?:src|href)\s*=\s*"(?:https?:)?//', after) + re.findall(r"@import|fetch\(|XMLHttpRequest|EventSource|WebSocket", exported)
        check("6  [SF-032] no network in the exported page: no remote src or href, no fetch", not net, str(net))

        # 7 ---------------------------------------------------------------
        if os.path.exists(CHROME):
            pb = ssa().probe_page(html, "", tmp) or {}
            bb = pb.get("before") or {}
            check("7a [SF-033] the page opens on the Before: plain steps, 8 handoffs, no design lines",
                  (bb.get("handoff"), bb.get("write"), bb.get("feed"), bb.get("copy"), len(bb.get("hands", [1])), bb.get("steps")) == (8, 0, 0, 0, 0, 9), str(bb)[:300])
            check("7b [SF-034] the Before marks the 6 steps that change in the After", bb.get("changes") == 6, str(bb.get("changes")))
            pa = ssa().probe_page(html, "#after", tmp) or {}
            ab = pa.get("after") or {}
            check("7c [SF-035] the After: 8 handoffs, 5 writes, 1 Watcher feed, 2 Pipe copies", (ab.get("handoff"), ab.get("write"), ab.get("feed"), ab.get("copy")) == (8, 5, 1, 2), str(ab)[:300])
            check("7d [SF-036] the After marks its 3 steps that are already today", ab.get("same") == 3, str(ab.get("same")))
            badges = sorted("%s%s%s" % (h[0], h[1] or "", h[2]) for h in ab.get("hands", []))
            check("7e [SF-037] hand badges on the After: Watcher 1, Gate bot 2 four times, Session once, none built",
                  badges == sorted(["Watcher1no", "Gate bot2no", "Gate bot2no", "Gate bot2no", "Gate bot2no", "Sessionno"]), str(badges))
            check("7f [SF-038] machinery strip: 3 machines, shown with the After", pa.get("machines") == 3, str(pa.get("machines")))
            check("7g [SF-039] built and landed counts printed", "0 of 3" in (pa.get("built") or "") and "3 of 9" in (pa.get("landed") or ""), "%s %s" % (pa.get("built"), pa.get("landed")))
            pt = ssa().probe_page(html, "#table", tmp) or {}
            check("7h [SF-040] Master Table: one per board, 9 rows each (18), three filters on the Before and four on the After (7)", pt.get("table") and pt.get("rows") == 18 and pt.get("filters") == 7, str((pt.get("rows"), pt.get("filters"))))
            labels = {(r[0], r[1]): r[2] for r in ab.get("records", [])}
            rid = {r["name"]: r["id"] for r in bd_["records"]}
            check("7i [SF-041] record boxes on the After labelled from the Records table",
                  "copy · read only" in labels.get((rid.get("Invoice"), "copy"), "") and "born here · stays here, not copied" in labels.get((rid.get("Bank transaction"), "home"), ""), str(labels)[:300])
        else:
            check("7  [SF-042] headless Chrome not found: rendered-page checks SKIPPED (not passed)", True)

        # 8 ---------------------------------------------------------------
        rc, out = run([ROSTER, "--vault", vault, "--date", DATE])
        roster_path = os.path.join(sop_dir, "Machinery-Roster.md")
        check("8a roster prints and exits 0", rc == 0 and os.path.isfile(roster_path), out[-300:])
        page = open(roster_path, encoding="utf-8").read() if os.path.isfile(roster_path) else ""
        for sec in ("## At a glance", "## Machines (for the Chief)", "## Not machines, but these processes need them too",
                    "## Each machine (for whoever builds it)", "## What these machines mean for each person's permissions",
                    "## Waiting for the Chief"):
            check("8b roster section: %s" % sec, sec in page)
        check("8c the three rules on the page: printed, never by hand, no program reads it",
              "printed, not written" in page and "Do not edit it by hand" in page and "No program reads this page" in page)
        check("8d count line", "Built: 0 of 3." in page and "2 resident workers" in page and "1 Lark bot" in page)
        rows = re.findall(r"^\| (\d) \| ([^|]+) \| ([^|]+) \|", page, re.M)
        check("8e owner table rows", [(n, name.strip()) for n, name, _ in rows][:3] == [("1", "订单群 watcher"), ("2", "Staff gate"), ("3", "会计软件 pipe")], str(rows[:4]))
        check("8f the old SOP is named as read, carrying no data flow", "[[新型号上架]]" in page)
        check("8f2 the Remote Port line says the phone's Session is narrower (U10, U41): some steps need a card press or the desk",
              "add Tan's Remote Port" in page and "narrower than at the computer, so a few steps need a card press or the desk" in page,
              [l for l in page.splitlines() if "Remote Port" in l][:2])
        check("8g Session writing into outside software listed as waiting for the repo", "A way for Tan's Session to write into 会计软件" in page and "接单到收款 After step 6 is decided as" in page and "waits for the repo" in page)
        check("8p every card says how the machine reads and how its writes are checked", page.count("| Reads by |") == 3 and page.count("| Checked by |") == 3
              and "| Reads by | structured data from the API." in page and "| Checked by | one round: the person on the Confirmation Card |" in page
              and "| Steps that use it | 接单到收款 · After step 2, 3, 5, 9 |" in page, "")
        check("8h [SF-052, U42, 12.1] permission grid: the watcher's card is pressed by step 1's R, Mei, a manager, so Mei adds through it",
              "| Mei | add (through the watcher's card) · ⬜ change 送货日期 | none | look | look |" in page and "| Tan | all | all | look | look |" in page, "")
        # SF-052, SF-122, SF-123, SF-133 (12.1): the staff case lives on its own CONFIRM-STAFF fixture, a copy whose Mei is staff
        vs = os.path.join(tmp, "vault-confirm-staff")
        shutil.copytree(FIXTURE, vs)
        with open(os.path.join(vs, "04_Demo-Business-Wing", "01_Assets", "Employees", "Mei.md"), "w", encoding="utf-8") as fh:
            fh.write("---\ntype: employee\nstatus: active\n---\n\n# Mei\n\n- Company role: staff\n")
        rc_s, d_s = check_json(os.path.join(vs, SOP_REL, NOTE + ".md"), vs)
        fs = [(f.get("rule"), f.get("severity")) for f in d_s.get("findings", [])]
        check("8h2 [SF-052, SF-122, SF-133, 12.1, U42] CONFIRM-STAFF fixture: step 1's R is staff, so the checker floors it (exit 1) and names the step",
              rc_s == 1 and ("CONFIRM-STAFF", "floor") in fs and any(w.startswith("step 1: the Watcher's card goes to Mei, who is Staff") for w in d_s.get("warnings", [])), str(d_s.get("warnings"))[:300])
        page1 = page
        run([ROSTER, "--vault", vault, "--date", DATE])
        check("8i reprinted whole, byte for byte", open(roster_path, encoding="utf-8").read() == page1)
        # SF-054: the roster stamps the Studio page's data block (Plan 4.5 item 3)
        mblk = (ssa()._block(read(html)) or {}).get("printed", {}).get("machines", [])
        mnums = {m.get("name"): m.get("n", m.get("number")) for m in mblk}
        check("8j [SF-054] the page's machine numbers are the roster's #", mnums == {"订单群 watcher": 1, "Staff gate": 2, "会计软件 pipe": 3}, str(mnums))
        # built state
        bs = {"built_state_version": 1, "read_at": "2026-11-30", "registry_schema": "test",
              "tables": [{"name": "Order", "approvals": [{"action": "creates", "approver": "Tan"}]}],
              "machines": [
                  {"kind": "Pipe", "name": "会计软件 pipe", "source": "会计软件", "route": "api", "installed": "2026-11-20",
                   "grants": [{"table": "Invoice", "action": "creates"}, {"table": "Order", "action": "changes"}]},
                  {"kind": "Gate bot", "name": "Front desk gate", "installed": "2026-11-25", "grants": []},
                  {"kind": "Watcher", "name": "旧群 watcher", "source": "旧群", "installed": "2026-10-01", "grants": []}]}
        bsp = os.path.join(tmp, "built-state.json")
        with open(bsp, "w", encoding="utf-8") as fh:
            json.dump(bs, fh, ensure_ascii=False)
        rc, out = run([SOPFLOW, "check", note, "--vault", vault, "--built-state", bsp, "--json"])
        d8 = json.loads(out)
        st = {m["name"]: m["status"] for m in d8["machines"]}
        check("8k built state: Gate bot takes the registry's name, Pipe over-granted, Watcher not built",
              st == {"订单群 watcher": "not built", "Front desk gate": "built", "会计软件 pipe": "built, grants more than the processes need"}, str(st))
        w = " ".join(d8["warnings"])
        check("8l a looser approval than the Table Registry is flagged", "⚠️ step 1 creates Order without `approve`" in w, w[:300])
        check("8m installed after last_verified is flagged", "has not been walked again since Front desk gate was installed on 2026-11-25" in w, w[:300])
        rc, out = run([ROSTER, "--vault", vault, "--date", DATE, "--built-state", bsp])
        page2 = open(roster_path, encoding="utf-8").read()
        check("8n roster with registry: orphan listed, count 2 of 3", "旧群 watcher" in page2 and "no SOP names it" in page2 and "any more" not in page2 and "Built: 2 of 3." in page2, out[-200:])
        # two rounds of checking when a machine writes money or outward records
        v2 = os.path.join(tmp, "vault-money")
        shutil.copytree(FIXTURE, v2)
        n2 = os.path.join(v2, SOP_REL, NOTE + ".md")
        t2 = open(n2, encoding="utf-8").read().replace("| 5 | Gate bot | creates Delivery | - | - |", "| 5 | Gate bot | creates Delivery | - | money |")
        with open(n2, "w", encoding="utf-8") as fh:
            fh.write(t2)
        run([ROSTER, "--vault", v2, "--date", DATE, "--no-restamp"])
        page3 = open(os.path.join(v2, SOP_REL, "Machinery-Roster.md"), encoding="utf-8").read()
        check("8q a machine writing a money record is checked in two rounds, the auditor against the source",
              "| Checked by | two rounds: the person on the Confirmation Card, then the auditor against the source (amounts, duplicate numbers) for 接单到收款 After step 5 (money) |" in page3)
        # grants keep the field (Plan U26): one field is covered by the step that changes it, any field is not
        for label, grants, want in (
                ("one field, as the SOP says", [{"table": "Order", "action": "changes", "field": "送货日期"}, {"table": "Delivery", "action": "creates"}], "built"),
                ("any field of Order", [{"table": "Order", "action": "changes"}, {"table": "Delivery", "action": "creates"}], "built, grants more than the processes need"),
                ("another field", [{"table": "Order", "action": "changes", "field": "价钱"}], "built, grants more than the processes need")):
            bsf = dict(bs, machines=[{"kind": "Gate bot", "name": "Front desk gate", "installed": "2026-11-01", "grants": grants}])
            with open(bsp, "w", encoding="utf-8") as fh:
                json.dump(bsf, fh, ensure_ascii=False)
            rc, out = run([SOPFLOW, "check", note, "--vault", vault, "--built-state", bsp, "--json"])
            stg = {m["name"]: m["status"] for m in json.loads(out)["machines"]}.get("Front desk gate")
            check("8r a Gate bot granted %s reads `%s`" % (label, want), stg == want, str(stg))
        # one Gate bot per purpose (Plan Q6, HCOS step 15): Built.find matches a Gate bot by name
        two = dict(bs, machines=[{"kind": "Gate bot", "name": "Front desk gate", "installed": "2026-11-01", "grants": []},
                                 {"kind": "Gate bot", "name": "Warehouse gate", "installed": "2026-11-01",
                                  "grants": [{"table": "Delivery", "action": "creates"}]}])
        with open(bsp, "w", encoding="utf-8") as fh:
            json.dump(two, fh, ensure_ascii=False)
        rc, out = run([SOPFLOW, "check", note, "--vault", vault, "--built-state", bsp, "--json"])
        d10 = json.loads(out)
        st10 = {m["name"]: m["status"] for m in d10["machines"]}
        w10 = " ".join(d10["warnings"])
        check("8g1 a bare `Gate bot` with two Gate bots in the registry is never matched to the first one: not built, and the owner is told to name it",
              st10.get("Staff gate") == "not built" and "holds 2 Gate bots (`Front desk gate`, `Warehouse gate`)" in w10
              and "`Gate bot @ <its name>`" in w10, str(st10) + w10[:300])
        vg = os.path.join(tmp, "vault-gate-named")
        shutil.copytree(FIXTURE, vg)
        ng = os.path.join(vg, SOP_REL, NOTE + ".md")
        tg = open(ng, encoding="utf-8").read()
        tg = tg.replace("| 5 | Gate bot | creates Delivery |", "| 5 | Gate bot @ Warehouse gate | creates Delivery |")
        with open(ng, "w", encoding="utf-8") as fh:
            fh.write(tg)
        rc, out = run([SOPFLOW, "check", ng, "--vault", vg, "--built-state", bsp, "--json"])
        d11 = json.loads(out)
        st11 = {m["name"]: m["status"] for m in d11["machines"]}
        check("8g2 `Gate bot @ Warehouse gate` matches the Warehouse gate row by name, not the first Gate bot; the bare steps stay one machine of their own",
              st11.get("Warehouse gate") == "built" and "Front desk gate" not in st11 and st11.get("Staff gate") == "not built", str(st11))
        one = dict(bs, machines=[{"kind": "Gate bot", "name": "Warehouse gate", "installed": "2026-11-01", "grants": []}])
        with open(bsp, "w", encoding="utf-8") as fh:
            json.dump(one, fh, ensure_ascii=False)
        rc, out = run([SOPFLOW, "check", ng, "--vault", vg, "--built-state", bsp, "--json"])
        st12 = {m["name"]: m["status"] for m in json.loads(out)["machines"]}
        check("8g3 with one Gate bot in the registry, the step naming it reads built under its registry name",
              st12.get("Warehouse gate") == "built" and "Front desk gate" not in st12, str(st12))
        bad = tg.replace("| 5 | Gate bot @ Warehouse gate |", "| 5 | Gate bot @ |")
        with open(ng, "w", encoding="utf-8") as fh:
            fh.write(bad)
        rc, out = run([SOPFLOW, "check", ng, "--vault", vg, "--json"])
        check("8g4 `Gate bot @` with no name is a hand outside the list", "is not one of `-`" in out and "`Gate bot @ <its name>`" in out, out[:300])
        with open(bsp, "w", encoding="utf-8") as fh:
            json.dump(bs, fh, ensure_ascii=False)
        # the registry script's own output shape (step 1, e97b347): grants with a field, lines that did not read
        s1 = os.path.join(HERE, "fixtures", "sop-flow", "built-state-step1-shape.json")
        rc, out = run([SOPFLOW, "check", note, "--vault", vault, "--built-state", s1, "--json"])
        d9 = json.loads(out)
        w9 = " ".join(d9["warnings"])
        st9 = {m["name"]: m["status"] for m in d9["machines"]}
        check("8s a fail-closed table and a dead Actions line are printed for the owner",
              "Table Registry `Order`: the Approval line does not read (approve when over RM500: not 'creates', 'changes' or 'changes <field>')" in w9
              and "Machine Registry `会计软件 pipe`: the Actions line does not read (delete Payment: verb 'delete' is not one of creates, changes), so it grants nothing" in w9, w9[:400])
        check("8t fail closed holds the safe baseline: step 1 creating Order without `approve` is flagged; the field-scoped Pipe reads built",
              "⚠️ step 1 creates Order without `approve`" in w9 and st9.get("会计软件 pipe") == "built", str(st9))
        rc, out = run([ROSTER, "--vault", vault, "--date", DATE, "--built-state", s1, "--no-restamp"])
        page4 = open(roster_path, encoding="utf-8").read()
        wait = page4.split("## Waiting for the Chief", 1)[-1]
        check("8u the roster lists both registry lines under Waiting for the Chief, once each",
              wait.count("the Approval line does not read (approve when over RM500:") == 1 and wait.count("the Actions line does not read (delete Payment:") == 1, wait[:400])
        bad_bs = os.path.join(tmp, "bs-v9.json")
        with open(bad_bs, "w", encoding="utf-8") as fh:
            json.dump(dict(bs, built_state_version=9), fh)
        rc, out = run([SOPFLOW, "check", note, "--vault", vault, "--built-state", bad_bs])
        check("8o a built-state of another version is refused as not connected, with both versions named", "version 9" in out and "version 1" in out and "0 of 3 built" in out, out[:300])

        # 9 ---------------------------------------------------------------
        fin = open(os.path.join(SKILL, "references", "finalize.md"), encoding="utf-8").read()
        nt = open(os.path.join(PAYLOAD, "templates", "note-templates.md"), encoding="utf-8").read()
        a = re.search(r"## 3 · The SOP note.*?(```markdown\n.*?\n```)", fin, re.S).group(1)
        b = re.search(r"## SOP\.md\n\n.*?\n\n(```markdown\n.*?\n```)", nt, re.S).group(1)
        check("9  the doctrine's SOP template is finalize.md's, verbatim", a == b)
        tpath = os.path.join(tmp, "template-note.md")
        with open(tpath, "w", encoding="utf-8") as fh:
            fh.write(a.split("\n", 1)[1].rsplit("\n```", 1)[0])
        rc, d9 = check_json(tpath)
        check("9  the blank template itself parses (headers in the right shape)", rc == 0, str(d9.get("errors") or d9.get("_raw", ""))[:300])

        # 10 --------------------------------------------------------------
        sa = os.path.join(tmp, "standalone")
        os.makedirs(os.path.join(sa, "breakthrough-sop-builder", "references"))
        with open(os.path.join(sa, "README.md"), "w") as fh:
            fh.write("front page\n")
        with open(os.path.join(sa, "breakthrough-sop-builder", "SKILL.md"), "w") as fh:
            fh.write("---\nold\n")
        with open(os.path.join(sa, "breakthrough-sop-builder", "references", "gone.md"), "w") as fh:
            fh.write("old file\n")
        rc, out = run([PRINTER, "--target", sa, "--check"])
        check("10a --check sees the difference and exits 1", rc == 1 and "remove  breakthrough-sop-builder/references/gone.md" in out, out[-300:])
        rc, out = run([PRINTER, "--target", sa])
        check("10b print exits 0 and reads back identical", rc == 0 and "read back identical" in out, out[-300:])
        rc, out = run([PRINTER, "--target", sa, "--check"])
        check("10c afterwards --check is clean, the old file is gone", rc == 0 and not os.path.exists(os.path.join(sa, "breakthrough-sop-builder", "references", "gone.md")))
        check("10d the standalone front page is untouched", open(os.path.join(sa, "README.md")).read() == "front page\n")

        # 11 --------------------------------------------------------------
        shipped = []
        for root in (SKILL, os.path.join(PAYLOAD, "scripts", "machinery-roster")):
            for dp, dn, fn in os.walk(root):
                dn[:] = [x for x in dn if x != "__pycache__"]
                for f in fn:
                    if f.endswith((".md", ".py", ".html", ".js", ".json", ".css")):   # SF-075: studio/ and its .js .json .css too
                        shipped.append(os.path.join(dp, f))
        dash, names, travel, home = [], [], [], []
        scrub = private_names()
        for f in shipped + [roster_path]:
            t = open(f, encoding="utf-8").read()
            prose = re.sub(r"<!--.*?-->", "", re.sub(r"```.*?```", "", t, flags=re.S), flags=re.S) if f.endswith(".md") else t
            if "—" in t or "–" in t:
                dash.append(os.path.relpath(f, REPO))
            if f.endswith(".md") and re.search(r"(?<![-`|!<\w])--(?![-\w`])", prose):
                dash.append(os.path.relpath(f, REPO) + " (double dash)")
            for n in scrub:
                if re.search(r"\b%s\b" % re.escape(n), t):
                    names.append("%s in %s" % (n, os.path.relpath(f, REPO)))
            if f != roster_path and re.search(r"(?i)travel agen|itinerar|tour package", t):
                travel.append(os.path.relpath(f, REPO))
            if re.search(r"/Users/[^/\s\"'<>]+/|/home/[^/\s\"'<>]+/", t):
                home.append(os.path.relpath(f, REPO))
        check("11c [SF-076, U50] no 'travel' and no path under a home directory in shipped text", not travel and not home, str(travel + home))
        check("11a [SF-075] no em dash, no en dash, no double dash in shipped text or the printed roster", not dash, str(dash))
        check("11b [SF-076] no names from the author's own businesses (%d names, %d from outside the repo)" % (len(scrub), len(scrub) - len(FAKE_NAMES)), not names, str(names))
        # 12 --------------------------------------------------------------
        sk = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        refs = {f: open(os.path.join(SKILL, "references", f), encoding="utf-8").read() for f in os.listdir(os.path.join(SKILL, "references")) if f.endswith(".md")}
        alltext = sk + "".join(refs.values())
        check("12a the sitting has an upper and a lower half, seven beats, one day", "upper half" in sk and "lower half" in sk and "## The seven beats" in sk and "within a day" in sk)
        check("12b no cap on questions about today", "No cap on questions about today" in sk and "No cap on the number of questions, data questions included" in sk)
        check("12c the old caps and the old time line are gone",
              not re.search(r"at most three in|at most five data questions|Report at most five findings|50 to 70|At most five findings", alltext))
        check("12d two fresh agents, at most three rounds, early stop, unresolved side by side, one item at a time",
              "resolve.md" in refs and "## 3 · The loop: at most three rounds" in refs["resolve.md"] and "If must-fix is empty, stop." in refs["resolve.md"]
              and "side by side" in refs["resolve.md"] and "one item at a time" in refs["resolve.md"] and "MUST FIX" in refs["critique.md"])
        check("12e the critic also looks for OCR risk and too many habit changes", "Reading off an image" in refs["critique.md"] and "too many habits" in refs["critique.md"])
        check("12f the six route words, and the old ones gone", "`-` · `api` · `auto-export` · `manual-export` · `unknown` · `none`" in refs["data-flow.md"]
              and not re.search(r"`(pull|file)`", alltext), "")
        check("12g the reading ladder and the checking rounds are in the Task text", "reading ladder" in refs["data-flow.md"] and "Two rounds for records that touch money" in refs["data-flow.md"])
        nvp = refs["resolve.md"].split("## 2b ", 1)[1].split("## 3 ", 1)[0] if "## 2b " in refs["resolve.md"] else ""
        nvprompt = nvp.split("```", 2)[1] if nvp.count("```") >= 2 else ""
        studio_text = "".join(read(os.path.join(dp, f)) for dp, dn, fn in os.walk(STUDIO) for f in fn if f.endswith((".html", ".py", ".json", ".md")))
        check("12h [SF-084] no vault runs both halves: seven beats, no upper-half-only or not-decided placeholder left, studio/ included",
              "Without a vault all seven beats run too" in sk
              and not re.search(r"upper half only|is not decided yet|five beats|Step 5 of 5|of 5 ·|delete the whole After board|empty the After board|After · not decided yet", alltext + studio_text), "")
        check("12i the no-vault proposer offers no machine: process and people findings only, no tech kind",
              nvprompt != "" and "- process:" in nvprompt and "- people:" in nvprompt and "- tech:" not in nvprompt
              and not re.search(r"Data Hub|Gate bot|Watcher|Pipe|AI session|Lark", nvprompt), nvprompt[:200])
        check("12j a tech idea never reaches a no-vault owner, and the beat 6 round is record-only", "A tech finding never reaches the owner here" in refs["resolve.md"]
              and "never say Session, bot, Lark or Data Hub" in sk and "this beat is the record-only round and nothing more" in sk)
        # 13 --------------------------------------------------------------
        # acceptance round 1 (2026-11-13): F2 to F6, F13, F14, step 1's 4b21f45 contract, the text nits
        crit = refs["critique.md"]
        cprompt = crit.split("## The prompt", 1)[1].split("```", 2)[1] if "## The prompt" in crit else ""
        aprompt = refs["resolve.md"].split("## 2 · The proposer", 1)[1].split("```", 2)[1]
        principle = re.search(r"THE PRINCIPLE\n.*?\n\n", aprompt, re.S).group(0)
        check("13a F2 the critic's prompt carries the proposer's principle word for word, and data entry or new software for staff is a must-fix of its own",
              principle in cprompt and "it is a MUST FIX in its own right" in cprompt and "never fix a problem by adding data entry" in cprompt
              and "Without a vault, replace that block with the one in resolve.md section 2b" in crit, principle[:80])
        check("13a F2 in rounds 2 and 3 A refuses a must-fix that breaks the principle, in one line",
              "Refuse any of them whose fix would break THE PRINCIPLE" in refs["resolve.md"] and "The principle outranks the critic" in refs["resolve.md"]
              and "The principle outranks the critic" in sk)
        def variant(name, pairs, src=None):
            txt = open(src or note, encoding="utf-8").read()
            for a_, b_ in pairs:
                assert a_ in txt, a_
                txt = txt.replace(a_, b_, 1)
            path = os.path.join(tmp, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(txt)
            return path
        f3 = variant("f3.md", [("| 3 | 问 Gate bot 今天要送哪几单, 照单捡货装车 | Raj |", "| 3 | 在 WhatsApp 问 Mei 今天要送哪几单, 照单捡货装车 | Raj |"),
                               ("| 6 | Session | creates Invoice |", "| 6 | Gate bot | creates Invoice |")])
        rc, d13 = check_json(f3, vault)
        w13 = " ".join(d13.get("warnings", []))
        check("13b F3 a Gate bot on a step whose words keep the person on WhatsApp is warned, with the Watcher and the plain-words question",
              "step 3: its words keep Raj on WhatsApp, but its hand is Gate bot, which moves Raj onto Lark" in w13 and "`Watcher @ <that chat>`" in w13
              and "\"this moves Raj onto Lark\"" in w13, w13[:400])
        check("13b F3 the owner's own step with a Gate bot hand is warned: the owner's hand is Session",
              "step 6: R is the owner (Tan), whose own hand is Session, never Gate bot" in w13, w13[:400])
        check("13b F3 a step that already names the Gate bot (fixture step 9: WhatsApp to the customer, after asking the bot) is not warned",
              "step 9:" not in w13, w13[:300])
        check("13b F3 the derivation table prefers a Watcher on the chat staff already use, and the owner's hand is always Session",
              "A staff step whose words keep that person on WhatsApp" in refs["data-flow.md"] and "this moves <person> onto Lark" in refs["data-flow.md"]
              and "`Session` for the owner, **always**, never `Gate bot`" in refs["data-flow.md"])
        # F4 the dry run: what stage 6 says is what the roster prints
        v4 = os.path.join(tmp, "vault-dry")
        shutil.copytree(FIXTURE, v4)
        draft_dir = os.path.join(v4, "00_Inbox", "接单到收款-sop-draft")
        os.makedirs(draft_dir)
        draft = os.path.join(draft_dir, "draft.md")
        shutil.copy(os.path.join(v4, SOP_REL, NOTE + ".md"), draft)
        # SF-093: the map half is the closet's flow.html and board.json, both left as they were
        maps_before = read(os.path.join(v4, SOP_REL, NOTE, "flow.html")) + read(os.path.join(v4, SOP_REL, NOTE, "board.json"))
        rc, dry = run([ROSTER, "--vault", v4, "--dry-run", draft, "--date", DATE])
        check("13c [SF-093] F4 the dry run prints each machine's card lines for the draft and writes nothing",
              rc == 0 and "Machine 1 · 订单群 watcher (Watcher)" in dry and "  Confirmation Card goes to: Mei. ⬜ Backup confirmer" in dry
              and "  How it connects: a WhatsApp group: route a" in dry and "  Who may press: only someone who can already add a row to Order" in dry
              and "  With no Backup confirmer: a company of one" in dry
              and "  Checked by: one round: the person on the Confirmation Card" in dry and "Nothing is written." in dry
              and not os.path.exists(os.path.join(v4, SOP_REL, "Machinery-Roster.md"))
              and read(os.path.join(v4, SOP_REL, NOTE, "flow.html")) + read(os.path.join(v4, SOP_REL, NOTE, "board.json")) == maps_before, dry[:500])
        check("13c F4 a Pipe sends no card; its money check is the auditor's, against the software",
              "  Checked by: no card: a one-way copy of the software's own record, so there is nothing to confirm. One round, the auditor: the copy is not stale; and because Invoice touches money, the auditor also checks every amount and record number against 会计软件 (no duplicate, nothing missing)" in dry, dry[-600:])
        printed = re.findall(r"^\| (Checked by|Confirmation Card goes to|Reads by) \| (.*) \|$", page1, re.M)
        check("13c F4 the dry run's lines are the printed roster's lines, every one of them",
              len(printed) == 9 and all(("  %s: %s" % (k, v)) in dry for k, v in printed), str([x for x in printed if ("  %s: %s" % x) not in dry])[:300])
        check("13c [SF-096] F4 the text: stage 6 reads the lines off a dry run; no confirmer column; a Pipe sends no card",
              "--dry-run draft.md" in sk and "Never tell him a confirmer or a check the printout does not show" in sk
              and "There is no confirmer column, on purpose: the R column is it" in refs["data-flow.md"]
              and "**A Pipe sends no card**" in refs["data-flow.md"])
        # F5 same words, machine not built: waiting, not landed
        f5 = variant("f5.md", [("| 3 | 问 Gate bot 今天要送哪几单, 照单捡货装车 | Raj | Tan | - | - |", "| 3 | 问 Mei 今天要送哪几单, 照单捡货装车 | Raj | Tan | Mei | - |"),
                               ("| 6 | 照订单和签收, 让 Session 在会计软件开好 invoice, 看过才按开出 | Tan |", "| 6 | 照订单和签收, 在会计软件开 invoice | Tan |")])
        rc, d5 = check_json(f5, vault)
        l5 = d5.get("landing") or {}
        w5 = {s["n"]: s.get("waiting") for s in d5.get("steps", []) if s.get("waiting")}
        check("13d F5 a step with today's words whose machine is not built is not landed: same words, waiting on machine 2",
              l5.get("landed") == 3 and 3 in l5.get("pending", []) and w5.get(3) == "same words, waiting on machine 2", "%s %s" % (l5, w5))
        check("13d F5 a Session step with today's words waits on the person's Session, and the checker says to write what the Session does",
              w5.get(6) == "same words, waiting on Tan's Session" and any("After step 6 reads the same as today but its hand is Session" in x for x in d5.get("warnings", [])), str(d5.get("warnings"))[:300])
        rc, t5 = run([SOPFLOW, "check", f5, "--vault", vault])
        check("13d F5 the checklist names each waiting step", "    step 3: same words, waiting on machine 2" in t5 and "    step 6: same words, waiting on Tan's Session" in t5, t5[:500])
        gb = os.path.join(tmp, "gate-built.json")
        with open(gb, "w", encoding="utf-8") as fh:
            json.dump({"built_state_version": 1, "read_at": DATE, "registry_schema": "test", "tables": [],
                       "machines": [{"kind": "Gate bot", "name": "Staff gate", "installed": "2026-11-01", "grants": []}]}, fh)
        rc, out = run([SOPFLOW, "check", f5, "--vault", vault, "--built-state", gb, "--json"])
        d5b = json.loads(out)
        check("13d F5 once the Gate bot reads as built, step 3 has landed",
              (d5b.get("landing") or {}).get("landed") == 4 and {s["n"]: s.get("same_as_before") for s in d5b["steps"]}.get(3) == 3, str(d5b.get("landing")))
        # SF-101: the waiting marks on the Studio page (a closet with the fixture's board.json)
        f5dir = os.path.join(tmp, "f5-closet")
        os.makedirs(f5dir)
        shutil.copy(os.path.join(sop_dir, NOTE, "board.json"), os.path.join(f5dir, "board.json"))
        f5html = os.path.join(f5dir, "flow.html")
        rc, out = run([SOPFLOW, "render", f5, f5html, "--vault", vault, "--date", DATE])
        if os.path.exists(CHROME):
            p5 = ssa().probe_page(f5html, "#after", tmp) or {}
            a5 = p5.get("after") or {}
            check("13d [SF-101] F5 the page marks the waiting steps and does not count them as landed",
                  sorted(a5.get("waiting") or []) == ["machine:2", "session:Tan"] and a5.get("same") == 3 and "3 of 9" in (p5.get("landed") or ""), str(p5)[:300])
        else:
            check("13d [SF-102] headless Chrome not found: waiting-step map check SKIPPED (not passed)", True)
        # F6 one roster per wing
        v6 = os.path.join(tmp, "vault-two")
        shutil.copytree(FIXTURE, v6)
        w2 = os.path.join(v6, "05_Other-Wing", "03_SOP")
        os.makedirs(os.path.join(w2, "Order-to-Payment"))
        with open(os.path.join(w2, "_SOP-Menu.md"), "w", encoding="utf-8") as fh:
            fh.write("# SOP menu\n\n## Written\n\n- [[Order-to-Payment]]\n\n## Happening but not written\n")
        other = open(note, encoding="utf-8").read().replace("owner: Tan", "owner: Lim").replace("# 接单到收款", "# Order-to-Payment")
        other = other.replace("Tan", "Lim").replace("Mei", "Siew Ling").replace("订单群", "Lim 订单群").replace("会计软件", "SQL-Account")
        with open(os.path.join(w2, "Order-to-Payment.md"), "w", encoding="utf-8") as fh:
            fh.write(other)
        shutil.copy(html, os.path.join(w2, "Order-to-Payment", "flow.html"))
        rc, out = run([ROSTER, "--vault", v6, "--date", DATE, "--no-restamp"])
        r1 = open(os.path.join(v6, SOP_REL, "Machinery-Roster.md"), encoding="utf-8").read()
        r2p = os.path.join(w2, "Machinery-Roster.md")
        r2 = open(r2p, encoding="utf-8").read() if os.path.exists(r2p) else ""
        check("13e F6 two wings, two rosters: each beside its own menu, reading only its own SOPs",
              rc == 0 and "[[接单到收款]]" in r1 and "Order-to-Payment" not in r1 and "Siew Ling" not in r1 and "SQL-Account" not in r1
              and "[[Order-to-Payment]]" in r2 and "接单到收款" not in r2 and "| Mei |" not in r2, out[-300:])
        check("13e F6 no merged answers: neither roster sees the other's records as a second home", "one record, two answers" not in r1 + r2)
        check("13e F6 the first wing's roster is byte for byte the one it prints when it is the only wing",
              r1 == page1, "")
        rc, out = run([ROSTER, "--vault", v6, "--stdout"])
        check("13e F6 --stdout with two wings asks which one", rc == 2 and "name one with --wing" in out, out[-200:])
        check("13e F6 the text: stage 0 asks before filing beside another owner's SOPs, the finish reprints this wing",
              "say so plainly and ask before anything is filed there" in sk and "Reprint the Machinery Roster for this wing" in sk
              and "**one roster per business wing**" in refs["data-flow.md"])
        # F13 a no-vault map carries no vault vocabulary, not even in its source
        nvsrc = open(nvhtml, encoding="utf-8").read()
        leak13 = sorted(set(m.lower() for m in re.findall(r"\b(Data Hub|Gate bot|Session|Watcher|Pipe|Machinery|Roster|registry|Lark|Mirror)\b", nvsrc, re.I)))
        check("13f [SF-108] F13 the rendered no-vault map file has no vault word anywhere in it (key, legend and script stripped)", not leak13 and "/*vault*/" not in nvsrc, str(leak13))
        run([SOPFLOW, "render", nvnote, nvhtml, "--date", DATE])
        check("13f [SF-109] F13 stripping is stable: a second render gives the same file", open(nvhtml, encoding="utf-8").read() == nvsrc)
        check("13f [SF-110] F13 a vault map keeps everything", "/*vault*/" in open(html, encoding="utf-8").read() and 'data-shape="vault"' in open(html, encoding="utf-8").read())
        # F14 R and A the same person: their own approval rule, not someone else's
        v14 = os.path.join(tmp, "vault-own")
        shutil.copytree(FIXTURE, v14)
        n14 = os.path.join(v14, SOP_REL, NOTE + ".md")
        t14 = open(n14, encoding="utf-8").read().replace("| 2 | 排明天的送货: 在群里跟 Gate bot 说每张订单的送货日期, Tan 批了才写进去 | Mei | Tan |",
                                                       "| 2 | 排明天的送货: 在群里跟 Gate bot 说每张订单的送货日期, Tan 批了才写进去 | Mei | Mei |")
        with open(n14, "w", encoding="utf-8") as fh:
            fh.write(t14)
        run([ROSTER, "--vault", v14, "--date", DATE, "--no-restamp"])
        g14 = open(os.path.join(v14, SOP_REL, "Machinery-Roster.md"), encoding="utf-8").read().split("## Machines", 1)[0]
        check("13g F14 when R and A are one person the roster says it is their own approval rule",
              "接单到收款 After step 2 (Mei's own approval rule)" in g14 and "someone else's approval" not in g14, g14[-400:])
        rc14, d14 = check_json(n14, v14)
        check("13g [SF-111, U42, 12.10] the same variant (Gate bot, approve, A = R = Mei, not the owner) trips APPROVE-SELF, a floor: check exits 1",
              rc14 == 1 and any(f.get("rule") == "APPROVE-SELF" and f.get("severity") == "floor" for f in d14.get("findings", [])), str(d14.get("findings"))[:300])
        # step 1's contract at 4b21f45: entries '<line>: <reason>', approvers_missing; a fresh sample from step 1's own harness
        s4 = os.path.join(HERE, "fixtures", "sop-flow", "built-state-step1-4b21f45.json")
        rc, out = run([ROSTER, "--vault", vault, "--date", DATE, "--built-state", s4, "--no-restamp"])
        p4 = open(roster_path, encoding="utf-8").read().split("## Waiting for the Chief", 1)[-1]
        check("13h step 1 4b21f45: every bad line is printed with its reason as step 1 wrote it, once",
              p4.count("Table Registry `Invoice`: the Approval line does not read (approve everything: not 'creates', 'changes' or 'changes <field>')") == 1
              and p4.count("Table Registry `Payment`: the Approval line does not read (changes Amout: no column 'Amout' in this table)") == 1
              and p4.count("Machine Registry `Accounting app pipe`: the Actions line does not read (deletes Invoice: verb 'deletes' is not one of creates, changes)") == 1, p4[:600])
        check("13h step 1 4b21f45: approvers_missing is said to the owner",
              "Table Registry `Quote`: Approval is set but Approver and Backup approver are empty, so no approval on Quote can open until both are filled in the registry" in p4, p4[:600])
        rc, out = run([SOPFLOW, "check", note, "--vault", vault, "--built-state", s4])
        check("13h step 1 4b21f45: the checker reads the fresh sample (Order's field-scoped approval, Invoice and Payment fail closed)",
              rc == 0 and "⚠️ step 1 creates Order without `approve`" in out and "Table Registry `Invoice`" in out and "Table Registry `Quote`" not in out, out[-500:])
        # text nits F7, F8, F10, F11, F12
        check("13i F7 folder starts Untitled; nothing-visible Done passes; two names in one R; context from the door file",
              "`Untitled-sop-draft/`" in sk and "nothing visible is left today" in refs["finalize.md"] and "Two names in one R" in refs["finalize.md"]
              and "the context block of `_Draft-State.md`" in refs["resolve.md"] and "the context block of `_Draft-State.md`" in crit)
        check("13i F8 a round-3 must-fix goes to the owner unanswered; a dependent item is restated from A's text",
              "raised by the critic in its last answer, not answered by the proposer" in refs["resolve.md"] and "restated without <the declined item>" in refs["resolve.md"])
        check("13i F10 F11 F12 stage 7 before the archive; rounds pasted whole; the readers are AI; beat 3 ends on his look",
              "Write `stage: 7` into `_Draft-State.md` before action 6" in sk and "each pasted whole, exactly as the agent wrote it" in refs["resolve.md"]
              and "**Both are AI.**" in sk and "End the beat on his look" in sk)
        # 14 --------------------------------------------------------------
        # The rulings U29 (a hole only staff can fill stops the sitting), U30 (who presses a Watcher's card)
        fin = refs["finalize.md"]
        s2 = sk.split("### Stage 2 · Organize", 1)[1].split("### Stage 3", 1)[0]
        check("14a U29 stage 2 stops on a staff-only hole: lists the questions, drafts one forwardable WhatsApp message, saves, stops",
              "**When only staff know the answer, the sitting stops.**" in s2 and "one WhatsApp message per staff member" in s2
              and "so the owner can forward it as is" in s2 and "`## Waiting on staff` section in `_Draft-State.md`" in s2
              and "4. Stop. The resume protocol carries it from there" in s2)
        check("14a U29 never drops the step, never files the hole under Known unresolved, never locks with it",
              "do not drop the step, and do not file it under `## Known unresolved`" in s2
              and "and no question is waiting on staff." in s2 and "no question is waiting on staff, and the Before table stands" in sk
              and "A Before is never locked with a hole only staff can fill" in sk
              and "the gate does not pass and the sitting stops" in fin and "never move it to `## Known unresolved`" in fin)
        check("14a U29 the resume protocol picks the answers up first, and the door file carries the section",
              "When the door has a `## Waiting on staff` section, carry on by asking for those answers first" in sk
              and "a `## Waiting on staff` section while the sitting is stopped for staff answers" in sk)
        check("14a U29 no path left that locks around a staff hole (no 'to ask' or 'ask staff' filing in the gate)",
              not re.search(r"record(ed)? (it )?as .to ask.,? (and|then) (lock|go on)|Known unresolved.{0,40}ask (staff|the staff)", sk + fin))
        def u30(name, a_for_8=None, pages=None):
            v = os.path.join(tmp, "vault-u30-" + name)
            shutil.copytree(FIXTURE, v)
            emp = os.path.join(v, "04_Demo-Business-Wing", "01_Assets", "Employees")
            os.makedirs(emp, exist_ok=True)
            for who, line in (pages or {}).items():
                person_page(emp, who, line)
            nn = os.path.join(v, SOP_REL, NOTE + ".md")
            tt = open(nn, encoding="utf-8").read().replace("| 8 | - | creates Payment | Bank transaction | - |", "| 8 | Watcher @ 银行通知群 · batch: 每天一次 | creates Payment | Bank transaction | - |")
            if a_for_8:
                row = "| 8 | 对银行户口, 在会计软件把收到的款记到对应的 invoice | 记账员 | Tan |"
                i = tt.rindex(row)
                tt = tt[:i] + row.replace("| Tan |", "| %s |" % a_for_8) + tt[i + len(row):]
            with open(nn, "w", encoding="utf-8") as fh:
                fh.write(tt)
            rc_, out_ = run([ROSTER, "--vault", v, "--stdout", "--date", DATE, "--no-restamp"])
            cards = re.findall(r"^\| Confirmation Card goes to \| (.*) \|$", out_, re.M)
            return rc_, out_, cards
        rc, out, cards = u30("a-on-lark", pages={"记账员": "- Lark: no"})
        check("14b [SF-122, U42] the step's R presses Confirm: the fixture's watcher goes to step 1's R, Mei, a manager",
              rc == 0 and cards[0] == "Mei. ⬜ Backup confirmer", str(cards))
        check("14b [SF-123, U42] step 8's R, 记账员, a manager with `Lark: no`, presses and is the only one asked for a Lark account",
              cards[2] == L8 and "Tan needs a Lark account" not in out and "Mei needs a Lark account" not in out, str(cards))
        rc, out, cards = u30("a-not", a_for_8="Ah Lee", pages={"记账员": "Lark: no", "Ah Lee": "Lark: no"})
        check("14b [SF-124, U42] R not on Lark: the card names the step's R, says R needs a Lark account, and how to go up to the owner (A, Ah Lee, plays no part)",
              L8 in cards and "Ah Lee" not in " ".join(cards), str(cards))
        v30 = os.path.join(tmp, "vault-u30-a-not")
        dr30 = os.path.join(tmp, "u30-draft.md")
        shutil.copy(os.path.join(v30, SOP_REL, NOTE + ".md"), dr30)
        rc, dry30 = run([ROSTER, "--vault", v30, "--dry-run", dr30, "--date", DATE])
        check("14b [SF-125, U42] the dry run prints the same confirmer line stage 6 says, naming R", "  Confirmation Card goes to: " + L8.replace("接单到收款 After", "u30-draft After") in dry30, dry30[-900:])
        check("14b [SF-126, U42] the text: the card lives only in Lark, the step's R presses Confirm and A presses Approve (staff never do), never move a staff member onto Lark to press it",
              "the card lives only in Lark" in refs["data-flow.md"] and "**Who presses its Confirm card is the step's R**" in refs["data-flow.md"]
              and "When the step has a class, its A presses a second card, Approve, and A must be above R, except that the owner may approve his own step" in refs["data-flow.md"]
              and "Staff never press (the Staff role adds and changes only its own rows)" in refs["data-flow.md"]
              and "staff never press it." in sk
              and "⛔ Never move a staff member onto Lark just to press a card" in refs["data-flow.md"] and "Machine Registry's `Confirmer`" in refs["data-flow.md"]
              and "\"<name> needs a Lark account for this\" included" in sk and "never move a WhatsApp-only staff member onto Lark just to press a card" in sk)
        # 15 --------------------------------------------------------------
        # acceptance round 2 (2026-11-13): N1, N2, N4, N5, N6, N8, N9, N11, and N3's interim rule
        sk = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        refs = {f: open(os.path.join(SKILL, "references", f), encoding="utf-8").read() for f in os.listdir(os.path.join(SKILL, "references")) if f.endswith(".md")}
        crit = refs["critique.md"]
        aprompt = refs["resolve.md"].split("## 2 · The proposer", 1)[1].split("```", 2)[1]
        gaps_tbl = "\n\n| Gap today | Noticed only when |\n|---|---|\n| DO 号码跳号, 没人对 | 客户自己说没收到货 |\n"
        last_before = "| 9 | 每周一看哪几张 invoice 过了 30 天还没收到, 逐个 WhatsApp 催 | Mei | Tan | - | Tan | 每个过期的客户都收到一则催款讯息 | - |"
        g1 = variant("n1.md", [(last_before, last_before + gaps_tbl)])
        rc, d15 = check_json(g1, vault)
        check("15a N1 a check nobody does today is read from the Before's Gaps today table, and the note still checks clean",
              rc == 0 and d15.get("gaps") == [{"gap": "DO 号码跳号, 没人对", "noticed": "客户自己说没收到货"}] and d15.get("warnings") == [], str(d15.get("gaps")))
        rc, t15 = run([SOPFLOW, "check", g1, "--vault", vault])
        check("15a N1 the checklist says each gap", "Gaps today (checks nobody does, from the Before): 1" in t15 and "DO 号码跳号, 没人对 · noticed only when 客户自己说没收到货" in t15, t15[:400])
        g1b = variant("n1b.md", [(last_before, last_before + gaps_tbl.replace("客户自己说没收到货", "-"))])
        rc, d15b = check_json(g1b, vault)
        check("15a N1 a gap must say how it is noticed today", rc == 1 and any("Gaps today line" in e for e in d15b.get("errors", [])), str(d15b.get("errors")))
        check("15a N1 the gaps go to both readers, the critic must see each answered, and the note template carries the table",
              "Gap today | <what nobody checks> | noticed only when <how>" in refs["resolve.md"] and "A gap the proposal passes over in\n  silence is a MUST FIX" in crit
              and "| Gap today | Noticed only when |" in refs["finalize.md"] and "never file it under `## Known unresolved`" in refs["finalize.md"]
              and "**A check nobody does is a fact about today.**" in sk)
        # N2: who is on Lark is read from one line on the person's page, never from words, the same in the dry run and the filed roster
        roster_src = open(ROSTER, encoding="utf-8").read()
        check("15b N2 no word guessing is left in the roster", "LARK_WORDS" not in roster_src and "watcher\", re.I" not in roster_src)
        vw = os.path.join(tmp, "vault-n2")
        shutil.copytree(FIXTURE, vw)
        nw = os.path.join(vw, SOP_REL, NOTE + ".md")
        tw = open(nw, encoding="utf-8").read().replace("| 8 | - | creates Payment | Bank transaction | - |", "| 8 | Watcher @ 银行通知群 · batch: 每天一次 | creates Payment | Bank transaction | - |")
        row8 = "| 8 | 对银行户口, 在会计软件把收到的款记到对应的 invoice | 记账员 | Tan |"
        i8 = tw.rindex(row8)
        tw = tw[:i8] + row8.replace("对银行户口", "看 watcher 和 Clark 的单, 对银行户口") + tw[i8 + len(row8):]
        with open(nw, "w", encoding="utf-8") as fh:
            fh.write(tw)
        rc, outw = run([ROSTER, "--vault", vw, "--stdout", "--date", DATE, "--no-restamp"])
        cw = re.findall(r"^\| Confirmation Card goes to \| (.*) \|$", outw, re.M)
        check("15b [SF-132, U42] N2 words naming the watcher or 'Clark' put nobody on Lark; the cards go to each step's R (Mei, 记账员)",
              cw[0] == "Mei. ⬜ Backup confirmer" and any(c.startswith("记账员 (接单到收款 After step 8, the step's R, but it is not written down that 记账员 uses Lark") for c in cw), str(cw))
        emp = os.path.join(vw, "04_Demo-Business-Wing", "01_Assets", "Employees")
        person_page(emp, "记账员", "- **Lark:** yes")
        rc, outw = run([ROSTER, "--vault", vw, "--stdout", "--date", DATE, "--no-restamp"])
        cw = re.findall(r"^\| Confirmation Card goes to \| (.*) \|$", outw, re.M)
        check("15b [SF-133, U42] with `Lark: yes` on R's page, R (记账员, a manager) presses; the staff case is the CONFIRM-STAFF fixture (8h2)", "记账员. ⬜ Backup confirmer" in cw and "Mei. ⬜ Backup confirmer" in cw, str(cw))
        person_page(emp, "记账员", "")   # back to the fixture's own page (12.1)
        ddir = os.path.join(vw, "00_Inbox", NOTE + "-sop-draft")
        os.makedirs(ddir)
        dw = os.path.join(ddir, "draft.md")
        with open(dw, "w", encoding="utf-8") as fh:
            fh.write(tw)
        rc, dryw = run([ROSTER, "--vault", vw, "--dry-run", dw, "--date", DATE])
        rc2, filedw = run([ROSTER, "--vault", vw, "--stdout", "--date", DATE, "--no-restamp"])
        dl = sorted(l.split(": ", 1)[1] for l in dryw.splitlines() if l.startswith("  Confirmation Card goes to: "))
        fl = sorted(c for c in re.findall(r"^\| Confirmation Card goes to \| (.*) \|$", filedw, re.M))
        check("15b N2 the dry run on the draft and the filed roster on the same tables print the same confirmers", rc == 0 and dl == fl and len(dl) == 4, "%s VS %s" % (dl, fl))
        with open(dw, "w", encoding="utf-8") as fh:
            fh.write(tw.replace("owner: Tan\n", "owner:\n"))
        rc, out = run([ROSTER, "--vault", vw, "--dry-run", dw, "--date", DATE])
        check("15b N2 the dry run refuses a draft with no owner, so it never prints a different owner from the filed roster", rc == 2 and "has no `owner:` line yet" in out, out[-200:])
        check("15b N2 the text: ask once per person, one line on their page, nothing read from words",
              "**Who counts as on Lark is asked, never guessed.**" in refs["data-flow.md"] and "Nothing is read from a step's words" in refs["data-flow.md"]
              and "**Ask who uses Lark, never guess it.**" in sk)
        # N3 interim: both agents told one card per Watcher record; the owner hears the cost
        check("15c [SF-137, U42, U47] N3 both agents get the card rule (R presses Confirm, A presses Approve) and THE METHOD, and the owner hears the cost per item",
              "The card is called Confirm, and it is pressed by the step's R" in aprompt and "never staff" in aprompt
              and "The card is called Confirm and is pressed by the\n  step's R" in crit and "staff\n  never press it" in crit
              and "the person who does the step if" not in aprompt + crit and "(with a vault) A Watcher that writes without a card" in crit
              and "Without one, leave all three out" in crit and "THE METHOD" in refs["resolve.md"] and "THE METHOD" in crit and "say what each Watcher in it costs before he accepts it" in refs["resolve.md"]
              and "a Watcher costs cards, and the owner hears it before he accepts" in sk)
        # N4: a record nobody writes stays in Records, born where it lives
        g4 = variant("n4.md", [("| 5 | Gate bot | creates Delivery | - | - |", "| 5 | - | creates Delivery | - | - |")])
        rc, d4b = check_json(g4, vault)
        check("15d N4 a Data Hub record only by-hand steps write is warned, never dropped",
              any("record `Delivery` is born in the Data Hub but only by-hand (`-`) steps write it" in w for w in d4b.get("warnings", [])), str(d4b.get("warnings"))[:300])
        g4b = variant("n4b.md", [("| 5 | Gate bot | creates Delivery | - | - |", "| 5 | - | creates Delivery | - | - |"), ("| Delivery | Data Hub | - |", "| Delivery | WhatsApp (公司群) | none |"),
                                ("| creates Invoice | Order, Delivery |", "| creates Invoice | Order |")])
        rc, d4c = check_json(g4b, vault)
        check("15d N4 a record that stays where it lives today (Born in the chat by name, route none) reads with no error and no warning about it",
              rc == 0 and not any("Delivery" in w for w in d4c.get("warnings", [])) and {r["name"]: r["role"] for r in d4c["records"]}.get("Delivery") == "stays in WhatsApp (公司群), not copied", str(d4c.get("warnings")))
        check("15d N4 the text: never drop a record from Records", "**never drop it from Records**" in refs["data-flow.md"] and "That is the only way a record leaves Records" in refs["data-flow.md"])
        # N5: an alert with no producer
        g5 = variant("n5.md", [("| 7 | 从会计软件下载 invoice PDF, 发到客户的 WhatsApp | Mei |", "| 7 | 收到缺号提醒, 从会计软件下载 invoice PDF, 发到客户的 WhatsApp | Mei |"),
                               ("| 1 | Watcher @ 订单群 · batch: 每天两次 |", "| 1 | - |"), ("| 2 | Gate bot | changes", "| 2 | - | changes"), ("| 3 | Gate bot |", "| 3 | - |"),
                               ("| 5 | Gate bot |", "| 5 | - |"), ("| 6 | Session |", "| 6 | - |")])
        def all_rows(path):
            tx = open(path, encoding="utf-8").read().replace("| 7 | 从会计软件下载 invoice PDF", "| 7 | 收到缺号提醒, 从会计软件下载 invoice PDF")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(tx)
            return path
        all_rows(g5)
        rc, d5c = check_json(g5, vault)
        check("15e N5 a step acting on a reminder nothing produces is warned (a Pipe only copies)",
              any(w.startswith("step 7 gets a reminder or alert, but nothing on it or before it produces one") for w in d5c.get("warnings", [])), str(d5c.get("warnings"))[:400])
        g5b = variant("n5b.md", [("| 7 | 从会计软件下载 invoice PDF, 发到客户的 WhatsApp | Mei |", "| 7 | 收到缺号提醒, 从会计软件下载 invoice PDF, 发到客户的 WhatsApp | Mei |")])
        all_rows(g5b)
        rc, d5d = check_json(g5b, vault)
        check("15e N5 the same step after a Gate bot or Session step is not warned", not any("gets a reminder" in w for w in d5d.get("warnings", [])), str(d5d.get("warnings"))[:300])
        check("15e N5 the proposer is told a Pipe never talks to people and to name what produces a reminder",
              "It only copies: it never talks to\n  people, and it never sends a reminder or an alert." in aprompt and "If a step needs a reminder or an alert, name which of these\nproduces it." in aprompt)
        # N6: Sessions for the owner, a department head or the administrator only
        check("15f N6 a Session is never offered for staff, and the critic counts one as new software",
              "for the owner, a department head or the company's\n  administrator only, never for staff" in aprompt and "Each person's own AI session" not in aprompt
              and "an AI assistant on their own computer is new software too" in crit and "**Never a `Session` for staff**" in refs["data-flow.md"]
              and "A Session is for the owner, a department head or the company's administrator, never for staff" in sk)
        # N8: a wing's first SOP: the menu comes before the roster, one order for every SOP
        v8 = os.path.join(tmp, "vault-first")
        shutil.copytree(FIXTURE, v8)
        w8 = os.path.join(v8, "05_New-Wing", "03_SOP")
        os.makedirs(w8)
        shutil.copy(note, os.path.join(w8, NOTE + ".md"))
        rc0, out0 = run([ROSTER, "--vault", v8, "--wing", "05_New-Wing", "--date", DATE, "--no-restamp"])
        with open(os.path.join(w8, "_SOP-Menu.md"), "w", encoding="utf-8") as fh:
            fh.write("# SOP menu\n\n## Written\n\n- [[%s]] · lane: deliver\n\n## Happening but not written\n" % NOTE)
        rc1, out1 = run([ROSTER, "--vault", v8, "--wing", "05_New-Wing", "--date", DATE, "--no-restamp"])
        fin = refs["finalize.md"]
        check("15g N8 a wing's first SOP: the roster before the menu is refused, after the menu it prints beside it",
              rc0 == 2 and "has no `_SOP-Menu.md`" in out0 and rc1 == 0 and os.path.isfile(os.path.join(w8, "Machinery-Roster.md")), out0[-200:] + out1[-200:])
        check("15g N8 the finish order: menu is action 3, roster action 4, in finalize, SKILL and the menu reference",
              fin.index("3. **Update `_SOP-Menu.md`**") < fin.index("4. **Reprint the Machinery Roster**")
              and sk.index("3. Move this process in `_SOP-Menu.md`") < sk.index("4. Reprint the Machinery Roster for this wing")
              and "action 3, before the roster is reprinted" in refs["sop-menu.md"] and "Skip actions 4 and 5 silently" in fin)
        check("15h N9 a staff 'don't know either' is written as no fixed way today; a new wing goes through the vault's own amendment route and the sitting waits",
              "write the step as \"no fixed way today\", in their words" in sk and "Do not send the owner back to chase it a second time" in sk
              and "made through the vault's own amendment route" in sk and "stop until the wing exists" in sk)
        check("15i N11 each side of an unresolved point is read as what the owner would see happen, no critic detail",
              "Each side is read to him as **what he would see happen**" in refs["resolve.md"] and "never the critic's reasoning or its technical detail" in refs["resolve.md"])
        # 16 --------------------------------------------------------------
        # N3 as ruled (Plan U32): one Confirmation Card per batch of Watcher drafts
        w_hand = "| 1 | Watcher @ 订单群 · batch: 每天两次 |"
        rc, d16 = check_json(note, vault)
        check("16a U32 the hand carries how often a Watcher sends its batch; the fixture checks clean with it",
              rc == 0 and not any(w.startswith("GAP") for w in d16.get("warnings", [])), str(d16.get("warnings")))
        n16 = variant("n16.md", [(w_hand, "| 1 | Watcher @ 订单群 |")])
        rc, d16b = check_json(n16, vault)
        check("16b U32 a Watcher step with no interval is a GAP the checker names, with how to write it",
              any(w.startswith("GAP step 1: `Watcher @ 订单群` has no batch interval yet") and "`Watcher @ 订单群 · batch: <how often>`" in w and "`· batch: every record`" in w for w in d16b.get("warnings", [])),
              str(d16b.get("warnings"))[:300])
        n16c = variant("n16c.md", [("| 8 | - | creates Payment |", "| 8 | Watcher @ 订单群 · batch: 每 20 张 | creates Payment |")])
        rc, d16c = check_json(n16c, vault)
        check("16c U32 one Watcher with two clocks is an error", rc == 1 and any("two batch intervals (每天两次 · 每 20 张)" in e for e in d16c.get("errors", [])), str(d16c.get("errors"))[:300])
        def card16(src_text):
            v16 = os.path.join(tmp, "vault-u32-%d" % abs(hash(src_text)))
            shutil.copytree(FIXTURE, v16)
            n_ = os.path.join(v16, SOP_REL, NOTE + ".md")
            tx = open(n_, encoding="utf-8").read().replace(w_hand, src_text)
            with open(n_, "w", encoding="utf-8") as fh:
                fh.write(tx)
            rc_, o_ = run([ROSTER, "--vault", v16, "--stdout", "--date", DATE, "--no-restamp"])
            return re.findall(r"^\| Card \| (.*) \|$", o_, re.M), v16, n_, rc_, o_
        c1, v16, n16f, _, _ = card16(w_hand)
        c2, _, _, _, _ = card16("| 1 | Watcher @ 订单群 · batch: every record |")
        c3, v16g, n16g, rc16g, o16g = card16("| 1 | Watcher @ 订单群 |")
        g16dir = os.path.join(v16g, "00_Inbox", NOTE + "-sop-draft")
        os.makedirs(g16dir)
        shutil.copy(n16g, os.path.join(g16dir, "draft.md"))
        rc, dry16g = run([ROSTER, "--vault", v16g, "--dry-run", os.path.join(g16dir, "draft.md"), "--date", DATE])
        check("16d [SF-152, U42] U32 the roster prints the Watcher's card line: per batch with its interval, per record; a draft not written yet shows in the dry run",
              c1 == ["one per batch, 每天两次, to Mei"] and c2 == ["one per record (the step cannot wait), to Mei"]
              and "  Card: one per batch, how often not written yet (asked at stage 6), to Mei" in dry16g, "%s | %s | %s" % (c1, c2, dry16g[-300:]))
        d16dir = os.path.join(v16, "00_Inbox", "u32-sop-draft")
        os.makedirs(d16dir)
        shutil.copy(n16f, os.path.join(d16dir, "draft.md"))
        rc, dry16 = run([ROSTER, "--vault", v16, "--dry-run", os.path.join(d16dir, "draft.md"), "--date", DATE])
        check("16d [SF-153, U42] U32 the dry run prints the same card line the owner hears at stage 6", rc == 0 and "  Card: one per batch, 每天两次, to Mei" in dry16, dry16[-400:])
        check("16e U32 both agents are told one card per batch, unsure first, one press, never written unpressed; the critic bites a design with no card",
              "one Confirmation Card in Lark per batch" in aprompt and "the ones it is unsure\n  of first" in aprompt and "A batch nobody presses is never written" in aprompt
              and "\"write now, ask only when unsure\" included, is a MUST FIX" in crit and "one Confirmation Card in Lark per batch, the unsure ones first" in crit)
        check("16f U32 the owner hears each Watcher's cost as what, how often, one card to whom (stage 5)",
              "\"<what> every <how often>, one card to <who>\"" in refs["resolve.md"] and "订单每天两次一张卡给 Tan" in refs["resolve.md"]
              and "\"<what> every <how often>, one card to <who>\"" in sk)
        check("16g U32 stage 6 asks how often each Watcher sends its batch, writes it in the hand, and finalize will not file a GAP",
              "**Ask how often each Watcher sends its batch.**" in sk and "`Watcher @ 订单群 · batch: 每天两次`" in sk and "the Machine Registry gets it on install day, not here" in sk
              and "the note is not filed with a `GAP` standing" in refs["finalize.md"] and "`· batch: every record` is one card per record" in refs["data-flow.md"]
              and "A `Watcher` sends one per batch of drafts:" in refs["data-flow.md"])
        # 17 --------------------------------------------------------------
        # acceptance round 3 (2026-11-13): R3-1 to R3-7, R3-9, R3-11
        sk = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        refs = {f: open(os.path.join(SKILL, "references", f), encoding="utf-8").read() for f in os.listdir(os.path.join(SKILL, "references")) if f.endswith(".md")}
        crit = refs["critique.md"]
        aprompt = refs["resolve.md"].split("## 2 · The proposer", 1)[1].split("```", 2)[1]
        check("17a R3-1 no machine posts into a chat app: the proposer's tool list, the critic's vault line (a MUST FIX), and one data-flow row for a read-only list in Lark",
              "No machine posts into WhatsApp or any other chat app" in aprompt and "The card is a Watcher's only\n  output" in aprompt
              and "name what produces it: a Watcher" not in aprompt and "a Lark view over confirmed records" in aprompt
              and "A machine that posts into WhatsApp or any chat app (a\n  list, a reminder, a warning) is a MUST FIX" in crit
              and "| a list or reminder someone reads | ⛔ no machine posts into WhatsApp or any chat app" in refs["data-flow.md"]
              and "**Lark view over confirmed records**" in refs["data-flow.md"] and "It is never pushed into a chat." in refs["data-flow.md"])
        # a wing with a second Watcher (step 8, the bookkeeper, not on Lark) and pages for who is on Lark
        def r3vault(name, row8, pages):
            v = os.path.join(tmp, "vault-r3-" + name)
            shutil.copytree(FIXTURE, v)
            emp = os.path.join(v, "04_Demo-Business-Wing", "01_Assets", "Employees")
            os.makedirs(emp, exist_ok=True)
            for who, line in pages.items():
                person_page(emp, who, line)
            nn = os.path.join(v, SOP_REL, NOTE + ".md")
            tt = open(nn, encoding="utf-8").read().replace("| 8 | - | creates Payment | Bank transaction | - |", row8)
            with open(nn, "w", encoding="utf-8") as fh:
                fh.write(tt)
            return v, nn
        v17, n17 = r3vault("owner-no", "| 8 | Watcher @ 银行通知群 · batch: 每天一次 | creates Payment | Bank transaction | - |", {"Tan": "- Lark: no", "记账员": "- Lark: no"})
        rc, o17 = run([ROSTER, "--vault", v17, "--stdout", "--date", DATE, "--no-restamp"])
        c17 = re.findall(r"^\| Confirmation Card goes to \| (.*) \|$", o17, re.M)
        check("17b [SF-158, U42] R3-2 a `Lark: no` on the owner's page never overrides the setup fact: the cards go to each step's R, no Lark account asked of Tan",
              rc == 0 and c17[0] == "Mei. ⬜ Backup confirmer" and L8 in c17 and "Tan (" not in " ".join(c17) and "Tan needs a Lark account" not in o17, str(c17))
        check("17b R3-2 the text: the owner's own Lark arrives at Station 5, never write `Lark: no` for him, never ask it of him; the interval is A's suggestion, his to set",
              "the owner's own Lark admin account arrives at Station 5" in refs["data-flow.md"] and "never write `Lark: no` on the owner's page" in refs["data-flow.md"]
              and "his own Lark comes with the next station of the setup" in sk and "never write `Lark: no` for him" in sk
              and "⛔ never the owner (his own Lark arrives at Station 5)" in sk
              and "\"A 建议每天两次, 你可以定少一点\"" in sk and "\"A 建议每天两次, 你可以定少一点\"" in refs["resolve.md"]
              and "his own Lark comes with the next station of the setup" in refs["resolve.md"] and "never take his answer as a decline of the Watcher" in refs["resolve.md"])
        # R3-3: every name At a glance gives for a Watcher card is the card's own
        def glance_vs_cards(page):
            m = re.search(r"^- (?:1 Watcher sends|\d+ Watchers send) a Confirmation Card in Lark before anything is written: (.*)\.$", page, re.M)
            if not m:
                return None, None
            glance = {}
            for name in re.findall(r"^### \d+ · (.+)$", page, re.M):
                i = m.group(1).find(name + ": ")
                if i < 0:
                    continue
                rest = m.group(1)[i + len(name) + 2:].split("; ")[0]
                if " each to " in rest:
                    glance[name] = sorted(re.findall(r"(?:each to | and )([^(]+?) \(", rest))
                else:
                    t = re.search(r", to (.+)$", rest)
                    glance[name] = [t.group(1)] if t else []
            cards = {}
            for sec in re.split(r"^### \d+ · ", page, flags=re.M)[1:]:
                name = sec.split("\n", 1)[0].strip()
                if name not in glance:
                    continue
                g = re.search(r"^\| Confirmation Card goes to \| (.*) \|$", sec, re.M).group(1)
                g = g.split(". ⬜")[0]
                cards[name] = sorted({re.match(r"\s*([^(.;]+?)\s*(?:\(|$)", e).group(1) for e in g.split("; ") if not re.match(r"[a-z]", e)})
            return glance, cards
        gl, cd = glance_vs_cards(o17)
        check("17c [SF-160, U42] R3-3 At a glance names, for each Watcher, exactly who its card's 'Confirmation Card goes to' names (each step's R)",
              gl and gl == cd and gl.get("银行通知群 watcher") == ["记账员"] and gl.get("订单群 watcher") == ["Mei"] and "(记账员)" not in o17.split("## Machines")[0], "%s VS %s" % (gl, cd))
        check("17c [SF-161, U42] R3-3 At a glance says each Watcher's card line word for word, from the same source as the card",
              "订单群 watcher: one per batch, 每天两次, to Mei; 银行通知群 watcher: one per batch, 每天一次, to 记账员." in o17
              and "steps send a Confirmation Card to the person" not in o17, o17.split("## Machines")[0][-500:])
        # R3-4: the GAP refusal is kept by the scripts
        n17g = variant("r3-gap.md", [("| 1 | Watcher @ 订单群 · batch: 每天两次 |", "| 1 | Watcher @ 订单群 |")])
        rc_plain, _ = run([SOPFLOW, "check", n17g, "--vault", vault])
        rc_final, of = run([SOPFLOW, "check", n17g, "--vault", vault, "--final"])
        rc_clean, _ = run([SOPFLOW, "check", note, "--vault", vault, "--final"])
        check("17d R3-4 `check --final` exits 3 while a GAP stands; plain check still exits 0 on the draft; a clean note passes --final",
              rc_plain == 0 and rc_final == 3 and "FINAL  not filed: 1 `GAP` standing" in of and rc_clean == 0, "%s %s %s %s" % (rc_plain, rc_final, rc_clean, of[-200:]))
        check("17d R3-4 the filed roster refuses an SOP with a GAP: GAP printed, no page printed, exit 1",
              rc16g == 1 and re.search(r"^GAP    %s: filed with a Watcher that has no batch interval. Roster for 04_Demo-Business-Wing NOT printed" % NOTE, o16g, re.M) is not None
              and "# Machinery Roster" not in o16g, o16g[-400:])
        # U5: the roster always shows every SOP, so a refused print leaves the page on disk and the map byte for byte
        import hashlib
        vg = os.path.join(tmp, "vault-r3-gapfile")
        shutil.copytree(FIXTURE, vg)
        rc_ok, _ = run([ROSTER, "--vault", vg, "--date", DATE])
        rp = os.path.join(vg, SOP_REL, "Machinery-Roster.md")
        mp = os.path.join(vg, SOP_REL, NOTE, "flow.html")
        h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
        before_r, before_m = h(rp), h(mp) + h(os.path.join(vg, SOP_REL, NOTE, "board.json"))   # SF-164: the page and its board.json
        ng = os.path.join(vg, SOP_REL, NOTE + ".md")
        tx = open(ng, encoding="utf-8").read().replace(w_hand, "| 1 | Watcher @ 订单群 |")
        with open(ng, "w", encoding="utf-8") as fh:
            fh.write(tx)
        rc_g, og = run([ROSTER, "--vault", vg, "--date", "2026-12-01"])
        rc_gw, ogw = run([ROSTER, "--vault", vg, "--wing", "04_Demo-Business-Wing", "--date", "2026-12-01"])
        check("17d R3-4 a refused print leaves Machinery-Roster.md and the map byte for byte unchanged (hash), with or without --wing, exit 1",
              rc_ok == 0 and rc_g == 1 and rc_gw == 1 and h(rp) == before_r and h(mp) + h(os.path.join(vg, SOP_REL, NOTE, "board.json")) == before_m and "printed " not in og + ogw and "NOT printed" in og and "NOT printed" in ogw,
              "%s %s %s %s" % (rc_ok, rc_g, rc_gw, (og + ogw)[-300:]))
        check("17d R3-4 finalize runs the finalize mode", "--final` (no `--vault` without one" in refs["finalize.md"] and "it exits 3 while any `GAP` stands" in refs["finalize.md"]
              and "[--final]" in refs["data-flow.md"])
        # R3-5: only a step that RECEIVES a reminder needs a producer; a person's own check produces one
        all_hand = [("| 1 | Watcher @ 订单群 · batch: 每天两次 |", "| 1 | - |"), ("| 2 | Gate bot | changes", "| 2 | - | changes"), ("| 3 | Gate bot |", "| 3 | - |"),
                    ("| 5 | Gate bot |", "| 5 | - |"), ("| 6 | Session |", "| 6 | - |")]
        def n5(name, text, hands):
            path = variant(name, hands)
            tx = open(path, encoding="utf-8").read().replace("| 7 | 从会计软件下载 invoice PDF, 发到客户的 WhatsApp", "| 7 | " + text)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(tx)
            return [w for w in check_json(path, vault)[1].get("warnings", []) if "gets a reminder" in w]
        own = n5("r3-own.md", "每个礼拜五 Mei 自己对一次 DO 号码, 跳号的就 WhatsApp 客人一句提醒", all_hand)
        wat = n5("r3-wat.md", "收到缺号提醒, 从会计软件下载 invoice PDF, 发到客户的 WhatsApp", all_hand[1:])
        sup = n5("r3-sup.md", "收到 Support bot 在 Lark 的缺号提醒, 从会计软件下载 invoice PDF, 发到客户的 WhatsApp", all_hand)
        check("17e R3-5 a step that is the person's own check and sends the reminder is not warned (run 1 step 13)", own == [], str(own))
        check("17e R3-5 a step that gets a reminder with only a Watcher before it is warned (a Watcher only sends its card)", len(wat) == 1 and "a Watcher only sends its Confirmation Card" in wat[0], str(wat))
        check("17e R3-5 a step that names the Support bot in Lark as the source is not warned", sup == [], str(sup))
        def n5two(name, t5, t7):
            path = variant(name, all_hand)
            tx = open(path, encoding="utf-8").read().replace("| 7 | 从会计软件下载 invoice PDF, 发到客户的 WhatsApp", "| 7 | " + t7)
            row5 = re.search(r"^\| 5 \| ([^|]+) \|", tx.split("## After")[1], re.M).group(1)
            i = tx.index("## After")
            tx = tx[:i] + tx[i:].replace("| 5 | %s |" % row5, "| 5 | %s |" % t5, 1)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(tx)
            return [w for w in check_json(path, vault)[1].get("warnings", []) if "gets a reminder" in w]
        told = n5two("r3-told.md", "每天傍晚自己对一次 DO 号码, 跳号就 WhatsApp 提醒 Mei", "收到缺号提醒, 从会计软件下载 invoice PDF, 发到客户的 WhatsApp")
        cust = n5two("r3-cust.md", "每天傍晚自己对一次 DO 号码, 跳号就 WhatsApp 客人一句提醒", "收到缺号提醒, 从会计软件下载 invoice PDF, 发到客户的 WhatsApp")
        check("17e R3-5 an earlier own check that reminds this step's person by name produces the reminder: not warned", told == [], str(told))
        check("17e R3-5 an earlier step that reminds customers produces nothing for this step's person: warned (the judge's step 16 probe)", len(cust) == 1, str(cust))
        # R3-6: Gaps today drawn under the Before board, never on the After
        # SF-171: the read-only renderer in canvas/template.html has its gaps host on the Before board only
        idx = read(INDEX)
        check("17f [SF-171] R3-6 the renderer draws the Before's Gaps today on the Before board only",
              idx.count('class="gapshost"') == 1 and re.search(r'data-board="before">[^\n]*class="gapshost"', idx) is not None
              and "Nobody checks today:" in idx and "data-gaps" in idx)
        if os.path.exists(CHROME):
            gdir = os.path.join(tmp, "gaps-closet")
            os.makedirs(gdir)
            shutil.copy(os.path.join(sop_dir, NOTE, "board.json"), os.path.join(gdir, "board.json"))
            gh = os.path.join(gdir, "flow.html")
            rc, _ = run([SOPFLOW, "render", g1, gh, "--vault", vault, "--date", DATE])
            pg = ssa().probe_page(gh, "", tmp) or {}
            pga = ssa().probe_page(gh, "#after", tmp) or {}
            check("17f [SF-172] R3-6 rendered: the gap sits under the Before board, and not on the After",
                  rc == 0 and (pg.get("before") or {}).get("gaps") == 1 and (pga.get("after") or {}).get("gaps") == 0
                  and "DO 号码跳号, 没人对" in read(gh), str((pg.get("before") or {}).get("gaps")))
        else:
            check("17f [SF-173] headless Chrome not found: rendered gaps check SKIPPED (not passed)", True)
        check("17g R3-7 the admission test and the profile fallback are single questions",
              "One question does it" not in refs["question-bank.md"] and "Two single questions, one per turn: \"Does this happen already?\", and only on a yes, \"Is it written down anywhere?\"" in refs["question-bank.md"]
              and "what is the business called? what does it sell? who does it sell to?" in sk and "business name, what you sell and to whom" not in sk)
        # R3-9: SOPs by file name; a Pipe approves nothing; only an AI step uses a Mirror
        v19, n19 = r3vault("h1", "| 8 | - | creates Payment | Bank transaction | - |", {})
        tt = open(n19, encoding="utf-8").read().replace("# 接单到收款\n", "# 客户下单后货送到, 钱收齐\n", 1)
        with open(n19, "w", encoding="utf-8") as fh:
            fh.write(tt)
        rc, o19 = run([ROSTER, "--vault", v19, "--stdout", "--date", DATE, "--no-restamp"])
        pipe = re.search(r"^\| 3 \| 会计软件 pipe \|.*$", o19, re.M)
        check("17h R3-9 the roster names the SOP by its file name, never its H1",
              rc == 0 and "接单到收款 After step 2" in o19 and "客户下单后货送到" not in o19.split("## Machines")[1], o19[:300])
        check("17h R3-9 the Pipe row approves nothing, and only the AI step (9, the Gate bot) uses the Mirror, not Mei reading 会计软件 by hand at step 7",
              pipe and pipe.group(0).endswith("| no (a copy approves nothing) | 接单到收款 · After step 9 | not built |"), pipe.group(0) if pipe else o19[:300])
        # R3-11: one Watcher, two pressers: one card each
        v21, n21 = r3vault("two", "| 8 | Watcher @ 订单群 · batch: 每天两次 | creates Payment | Bank transaction | - |", {"记账员": "- Lark: no", "Ah Lee": "- Lark: yes"})
        t21 = open(n21, encoding="utf-8").read()
        row21 = "| 8 | 对银行户口, 在会计软件把收到的款记到对应的 invoice | 记账员 | Tan |"
        i21 = t21.rindex(row21)
        with open(n21, "w", encoding="utf-8") as fh:
            fh.write(t21[:i21] + row21.replace("| Tan |", "| Ah Lee |") + t21[i21 + len(row21):])
        rc, o21 = run([ROSTER, "--vault", v21, "--stdout", "--date", DATE, "--no-restamp"])
        c21 = re.findall(r"^\| Card \| (.*) \|$", o21, re.M)
        gl, cd = glance_vs_cards(o21)
        check("17i [SF-177, U42] R3-11 a Watcher serving two pressers prints one card per batch to each, step by step, and At a glance agrees with its card",
              c21 == ["one per batch, 每天两次, each to Mei (接单到收款 After step 1) and 记账员 (接单到收款 After step 8)"] and gl == cd == {"订单群 watcher": ["Mei", "记账员"]}, "%s %s %s" % (c21, gl, cd))
        check("17i R3-11 the rule is stated in data-flow.md", "sends one card per batch **to each presser**" in refs["data-flow.md"]
              and "`one per batch each to Mei (step 3) and Lim (step 4)`" in refs["data-flow.md"])
        # 18 --------------------------------------------------------------
        # HCOS step 10, Plan U40: the Watcher's card says how it connects, where it lives, who may
        # press, what happens with no Backup confirmer, and how money rows are checked
        wcard = page1.split("### 1 · 订单群 watcher", 1)[1].split("\n### ", 1)[0]
        wl = dict(re.findall(r"^\| ([^|]+?) \| (.*) \|$", wcard, re.M))
        check("18a U40 (1) How it connects: route a and its conditions, route d as the fallback, an Intake Table for a form",
              all(x in wl.get("How it connects", "") for x in (
                  "route a, WhatsApp Desktop's own database on the owner's Mac, read only, never sends", "only the groups he ticks on install day (kept by group id), never a one-to-one chat",
                  "he is in 订单群 himself", "WhatsApp Desktop stays open on a desktop Mac", "`node` has Full Disk Access", "A Mac only: on Windows the file is encrypted",
                  "A WhatsApp update can stop it without notice", "Route d, the fallback in the same version", "the Watcher's own Lark bot", "Voice and video are not read",
                  "he tells the group (PDPA, not legal advice)", "an Intake Table in the Intake Base")) and "How it reaches" not in page1, wl.get("How it connects", "")[:300])
        check("18b U40 (2) (6) Lives where: the owner's own computer in the first version, one app and one program per computer; never 'the company computer' alone",
              wl.get("Lives where", "").startswith("the first version: Tan's own computer, one Watcher app and one resident program for every Channel on it")
              and "the managers' Base logins live there too" in wl.get("Lives where", ""), wl.get("Lives where"))
        check("18c [SF-181, U42] Who may press: only someone who can already add a row; staff never press; R presses Confirm, A presses Approve",
              wl.get("Who may press") == "only someone who can already add a row to Order: the owner, or a manager given edit on it. Staff never press (the Staff role adds and changes only its own rows), so a step's R presses its Confirmation Card and must be the owner or a manager; the step's A presses Approve, and only on a step with a class", wl.get("Who may press"))
        check("18d [SF-182, U42] U40 (4) G's sentence for a company of one: the owner alone, reminded once at Overdue hours, expired at 7 days, never written without a press",
              wl.get("With no Backup confirmer", "").startswith("a company of one: the card goes to Tan alone, is reminded once at Overdue hours, and expires at 7 days with one line naming how many rows and from when")
              and wl.get("With no Backup confirmer", "").endswith("Nothing is ever written without a press")
              and "twice the Overdue hours" in wl.get("With no Backup confirmer", "") and wl.get("Confirmation Card goes to") == "Mei. ⬜ Backup confirmer", str(wl)[:300])
        check("18e U40 (5) (8) Lark grants only: registry view, Intake edit, never the Data Hub, the five Base scopes, the availability range",
              all(x in wl.get("Lark grants only", "") for x in ("the registry Base `can view`", "the Intake Base `can edit`", "never the Data Hub",
                  "`base:app:read` · `base:table:read` · `base:field:read` · `base:record:read` · `base:record:create`", "added to its availability range before a version is published")), wl.get("Lark grants only"))
        check("18f U40 (6) (8) Writes and never-twice: Source tables only, batch-create only, Source Ref looked up first, read back by record id",
              "Source tables only: adds only (`+record-batch-create`)" in wl.get("Writes", "") and "`Source Ref` is looked up before the write" in wl.get("Writes", "")
              and "read back by its record id" in wl.get("Writes", "") and "\"looks like one already there\"" in wl.get("Same record never written twice, by", "")
              and "`+record-upsert`" in wl.get("Never grants", "") and "a staff login (staff never press)" in wl.get("Never grants", ""), str(wl)[:300])
        check("18g U40 (2) (6) As whose identity and install day: the presser's own Base-only login from one QR scan; Overdue hours, Backup confirmer or none, the QR",
              "through their own Base-only login (one QR scan on install day)" in wl.get("As whose identity", "") and "Its app never holds the Data Hub" in wl.get("As whose identity", "")
              and all(x in wl.get("⬜ Decided on install day", "") for x in ("which groups he ticks", "`Overdue hours` (default 24)", "the Backup confirmer, or none (a company of one)",
                                                                               "each Confirmer scans the QR once on the owner's computer", "`Created by` is the person who pressed")), str(wl)[:300])
        # U40 (3): a Watcher's money row (step 1, Order, born in the Data Hub), pressed by the owner and by a manager
        def money18(name, a1, pages, r1=None):
            v_, n_ = r3vault(name, "| 8 | - | creates Payment | Bank transaction | - |", pages)
            t_ = open(n_, encoding="utf-8").read().replace("| 1 | Watcher @ 订单群 · batch: 每天两次 | creates Order | - | - |", "| 1 | Watcher @ 订单群 · batch: 每天两次 | creates Order | - | money |")
            r_ = "| 1 | 看订单群 watcher 起草的订单卡, 对了就按确认 | Mei | Tan |"
            if a1:
                t_ = t_.replace(r_, r_.replace("| Tan |", "| %s |" % a1))
            if r1:
                t_ = t_.replace(r_, r_.replace("| Mei |", "| %s |" % r1))
            with open(n_, "w", encoding="utf-8") as fh:
                fh.write(t_)
            rc_, o_ = run([ROSTER, "--vault", v_, "--stdout", "--date", DATE, "--no-restamp"])
            return rc_, o_, next((x for x in re.split(r"^### \d+ · ", o_, flags=re.M) if x.startswith("订单群 watcher")), "")
        rc, o18, ck18 = money18("money-owner", None, {}, r1="Tan")   # SF-186: step 1's R is the owner, so A = R is legal
        check("18h [SF-186, U42] U40 (3) a Watcher's money row: three layers before the write; the owner presses and approves in one; no auditor second round",
              rc == 0 and "| Checked by | three layers before the write, for 接单到收款 After step 1 (money): (1) read twice, the second time by another model that sees only the original message or image and never the first answer" in ck18
              and "(2) each money row has its own 「写入这笔」, never the card's 「写入 N 笔」" in ck18
              and "(3) 接单到收款 After step 1: Tan presses and approves in one, so the separate press stands in for it" in ck18
              and "The auditor is a later third eye, after the write, not built in the first version" in ck18 and "two rounds" not in ck18, ck18[-700:])
        rc, o18m, ck18m = money18("money-manager", None, {})
        check("18i [SF-187, U42] a manager presses a money row: Mei's press only proposes, a second card goes to the owner, written in the owner's name; the grid gives the manager add",
              rc == 0 and "(3) 接单到收款 After step 1: Mei's press only proposes; a second card goes to Tan, and the row is written as Tan" in ck18m
              and "| Confirmation Card goes to | Mei. ⬜ Backup confirmer |" in ck18m
              and re.search(r"^\| Mei \| add \(through the watcher's card\)", o18m, re.M) is not None, ck18m[-800:])
        check("18j a Gate bot's money row keeps the auditor's second round (U40 (3) moves it forward for a Watcher only)", "two rounds: the person on the Confirmation Card, then the auditor" in page3)
        check("18k U40 the text: the three layers and the new card lines are in data-flow.md and SKILL.md",
              "**A Watcher's money records are checked before the write instead, in three layers**: read twice" in refs["data-flow.md"]
              and "A Watcher's money records get three layers before the write instead" in sk
              and "`How it connects`, `Card`, `Confirmation Card goes to`, `Who may press`, `With no Backup confirmer`, `Checked by` and `Reads by` lines as printed" in sk
              and "each Confirmer scans a QR once on the owner's computer" in refs["data-flow.md"])
        # U40 (7), (8), master's ruling 13: the checker warns when a Watcher writes outside the Data Hub, or changes a row
        def wwarn(name, row8):
            v_, n_ = r3vault(name, row8, {})
            rc_, d_ = check_json(n_, v_)
            return rc_, [w for w in d_.get("warnings", []) if "A Watcher only adds rows" in w or "a Watcher only adds rows" in w]
        rc, w18 = wwarn("w-mirror", "| 8 | Watcher @ 银行通知群 · batch: 每天一次 | creates Payment | Bank transaction | - |")
        check("18l [13.19 item 1] a Watcher that creates a record born in other software (Payment, born in 会计软件) is warned at stage 6, and the check still runs",
              rc in (0, 1) and any(w.startswith("step 8: Watcher @ 银行通知群 creates `Payment`, which is born in 会计软件, not in the Data Hub.") for w in w18), str(w18))
        rc, w18c = wwarn("w-change", "| 8 | Watcher @ 银行通知群 · batch: 每天一次 | changes Order (送货日期) | Bank transaction | - |")
        check("18m a Watcher that changes a row is warned: it only adds rows",
              any(w.startswith("step 8: Watcher @ 银行通知群 changes `Order`, but a Watcher only adds rows, never changes one") for w in w18c), str(w18c))
        rc, w18h = wwarn("w-hub", "| 8 | - | creates Payment | Bank transaction | - |")
        check("18n no such warning for the fixture's own Watcher, which creates Order in the Data Hub", rc == 0 and w18h == [], str(w18h))
        check("18o the rule is stated where stage 6 reads it", "the checker warns on a Watcher that creates a record born in other software, or changes one" in refs["data-flow.md"])
    finally:
        if args.keep:
            print("kept: %s" % tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in results if not r[1]]
    print("")
    print("%d checks, %d passed, %d failed" % (len(results), len(results) - len(failed), len(failed)))
    print("Green means the scripts and the text hold their shape. A real Station 4 sitting run by a clean session is the only proof the skill can be followed; this script is not that.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
