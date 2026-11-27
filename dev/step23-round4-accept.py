#!/usr/bin/env python3
"""
step23-round4-accept.py - the msb half of step 23 round 4: one check per ruling the round 3 live
run (ACC23) left on my-second-brain, against fakes built from the replies that run
recorded ($MSB_ACCEPT_RECORDINGS/round3/out). No network.

WHAT IT CHECKS
    R14  (R3-F1, Plan Q15) `registry.py sharing-sweep`: the Chief's own login reads every Base the
         state names and every node of every Brain Registry subtree, found by walking it (a page made
         by hand under a closed parent, in no list a script keeps, is found); prints only what is open,
         by name and link, and what it could not read with Lark's code; --close closes and reads back;
         writes one dated row (counts only) into Operations' Sharing Sweeps, made on an Operations Base
         built before it; a vault with no organization, or joined by ticket, skips in one line. The
         schema holds the table and the cadence; maintenance.md runs it after the machine pass, asks
         before --close, and never schedules it.
    R15  (R3-F2) the company's Lark plan lives in Registry Info's `Lark plan` cell: `create --plan`
         writes it, `plan --set` adds the column to an older registry and reads it back, `check` names
         an empty cell with its Next; setup, go-organization and route 19 keep it beside lark_plan:.
    F3   `scopes --for lead --check-app` is never offered: it names 99991672 and points to the Export.
    F4   no scope step says "create a version and publish it" unconditionally: the publish rule is true
         on a tenant that shows a version and on one where the change is on at once.
    F5   task:comment:read is off hod_app_scopes (no step reads a task's comments).
    F8   every Export step clears the scope search box first; `scopes --check` says an Export looks
         filtered when it holds far fewer scopes than the list and nothing else is wrong (round 3's
         s8-hod-export-after.SUSPECT-filtered.json).

    $ python3 dev/step23-round4-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import datetime
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
SCHEMA = REG_DIR / "registry-schema.json"
# The recorded replies of the live runs live outside the repo: set MSB_ACCEPT_RECORDINGS to their folder.
RECORDINGS = Path(os.environ.get("MSB_ACCEPT_RECORDINGS") or REPO / "dev" / "MSB_ACCEPT_RECORDINGS-not-set").expanduser()
ROUND3 = RECORDINGS / "round3" / "out"

passes, failures = [], []


def check(name, cond, detail_ok, detail_fail):
    (passes if cond else failures).append((name, detail_ok if cond else detail_fail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    spec.loader.exec_module(mod)
    return mod


def text(rel):
    p = MSB / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


ORG_ACCEPT = load(REPO / "dev" / "org-accept.py", "org_accept_r4")
Fx, setup = ORG_ACCEPT.Fx, ORG_ACCEPT.setup


def info_table(fx):
    st = fx.st()
    return fx.lark()["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["info"]]


def info_cell(fx, name):
    rows = list(info_table(fx)["records"].values())
    val = rows[0].get(name) if rows else None
    return val[0] if isinstance(val, list) and val else val


# [R15] the plan in Registry Info

def r15_schema(schema):
    f = [x for x in schema["registry_info"]["fields"] if x["name"] == "Lark plan"]
    opts = [o["name"] for o in f[0]["lark"].get("options", [])] if f else []
    check("R15 registry_info holds a Lark plan cell: starter, pro, enterprise, unknown; empty reads unknown",
          f and f[0]["lark"]["type"] == "select" and opts == ["starter", "pro", "enterprise", "unknown"]
          and "empty reads as unknown" in f[0]["lark"]["description"], "select of four", str(f)[:300])


def r15(tmp):
    fx = Fx(os.path.join(tmp, "r15"))
    os.makedirs(fx.tmp)
    code, out = fx.reg("create", "--company", "Plan Co", "--state", fx.state, "--plan", "starter")
    check("R15 `create --plan starter` writes Registry Info's Lark plan and check reads it",
          code == 0 and info_cell(fx, "Lark plan") == "starter" and "Lark plan cell: starter" in out,
          "starter", "exit %s, cell %r: %s" % (code, info_cell(fx, "Lark plan"), out[-400:]))
    code, out = fx.reg("create", "--company", "Bad Co", "--state", os.path.join(fx.tmp, "bad.json"), "--plan", "gold")
    check("R15 `create --plan` refuses a plan that is not one of the four, before anything is made",
          code == 2 and "gold" in out and not os.path.exists(os.path.join(fx.tmp, "bad.json")), "refused",
          "exit %s: %s" % (code, out[-300:]))
    # a registry made before the cell joined the schema: no column, no cell
    s = fx.lark()
    st = fx.st()
    t = s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["info"]]
    t["fields"] = [f for f in t["fields"] if f["name"] != "Lark plan"]
    for r in t["records"].values():
        r.pop("Lark plan", None)
    fx.put(s)
    code, out = fx.reg("check", "--state", fx.state)
    check("R15 check names an empty Lark plan (a registry made before round 4) with the `plan --set` Next",
          code == 1 and "'Lark plan' is empty" in out and "plan --state <registry_state> --set <lark_plan>" in out,
          "named", "exit %s: %s" % (code, out[-500:]))
    code, out = fx.reg("plan", "--state", fx.state)
    check("R15 `plan` without --set only reads: empty says machines read unknown, and gives the Next",
          code == 0 and "every machine reads it as unknown" in out and "--set <lark_plan>" in out
          and "Lark plan" not in [f["name"] for f in info_table(fx)["fields"]], "read only", out[-300:])
    code, out = fx.reg("plan", "--state", fx.state, "--set", "pro")
    check("R15 `plan --set pro` adds the column to the older registry, writes it, reads it back",
          code == 0 and "added the column Lark plan" in out and "PLAN: Registry Info reads back pro" in out
          and info_cell(fx, "Lark plan") == "pro", "pro", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.reg("check", "--state", fx.state)
    check("R15 then check reads PASS again", code == 0 and "Lark plan cell: pro" in out, "PASS", out[-300:])
    code, out = fx.reg("plan", "--state", fx.state, "--set", "starter")
    check("R15 `plan --set starter` says the Gate bot then ignores its record lines, with the free-plan sentence",
          code == 0 and "ignores a row's creates, reads, changes, shows lines" in out
          and "a Pro feature" in out, "said", out[-400:])
    code, out = fx.reg("plan", "--state", fx.state, "--set", "free")
    check("R15 `plan --set` refuses anything but the four", code == 2 and "REFUSED" in out, "refused", out[-200:])
    s5, go, gate = text("modes/setup.md"), text("references/go-organization.md"), text("references/add-a-gate-bot.md")
    check("R15 Station 5's create passes --plan <lark_plan> and says the plan's later change goes through `plan --set`",
          '--state "<registry_state>" --plan <lark_plan>`' in s5 and "plan --state \"<registry_state>\" --set" in s5,
          "said", "not said")
    check("R15 go-organization check 5 reads `plan --state` and writes it with --set when it differs or the plan "
          "changes", "<registry> plan --state <state>" in go and "--set <lark_plan>" in go and "When the plan changes"
          in go, "said", "not said")
    check("R15 route 19's menu reads lark_plan and checks the registry's plan reads the same",
          "<registry> plan --state <state>` reads the same" in gate, "said", "not said")


# [before the Pro run] Gap B (Q13): the owner's verb for 'Staff may read'; Gap A's menu line, the schema half

def table_cell(fx, table, name):
    st = fx.st()
    for r in fx.rows(st["registry_base"]["token"], st["tables"]["table"]):
        if r.get("Table") == table:
            return r.get(name)
    return None


def q13_verb(tmp):
    fx = Fx(os.path.join(tmp, "q13"))
    os.makedirs(fx.tmp)
    setup(fx)
    # the plan: a registry made without --plan reads unknown; starter likewise; both refuse, nothing written
    for plan in ("unknown", "starter"):
        if plan == "starter":
            fx.reg("plan", "--state", fx.state, "--set", "starter")
        code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Stock", "--on")
        check("Q13v on the %s plan `staff-may-read` refuses in a plain sentence: the Staff role it feeds needs Pro; "
              "nothing written" % plan,
              code == 2 and "REFUSED" in out and plan in out and "Pro" in out and "advanced-permissions feature" in out
              and table_cell(fx, "Stock", "Staff may read") is not True and "Traceback" not in out,
              "refused", "exit %s, cell %r: %s" % (code, table_cell(fx, "Stock", "Staff may read"), out[-400:]))
    fx.reg("plan", "--state", fx.state, "--set", "pro")
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Orders", "--on")
    check("Q13v a Source table is refused with org.py's own words (that column is for Mirror tables only); nothing written",
          code == 2 and "REFUSED" in out and "'Orders' is a Source table" in out and "that column is for Mirror tables only." in out
          and table_cell(fx, "Orders", "Staff may read") is not True, "refused", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Nope", "--on")
    check("Q13v a table not in the Table Registry is named, with the verb that lists them", code == 2 and "'Nope'" in out
          and "tables --state" in out, "refused", "exit %s: %s" % (code, out[-300:]))
    joiner = os.path.join(fx.tmp, "joiner-state.json")
    st = fx.st()
    st["joined_by_ticket"] = "2026-11-20"
    Path(joiner).write_text(json.dumps(st))
    code, out = fx.reg("staff-may-read", "--state", joiner, "--table", "Stock", "--on")
    check("Q13v a joiner's state is refused: only the Chief ticks it (Q13); nothing written",
          code == 2 and "REFUSED" in out and "Chief" in out and table_cell(fx, "Stock", "Staff may read") is not True,
          "refused", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Stock")
    check("Q13v --on or --off is required, never both", code == 2, "usage", "exit %s: %s" % (code, out[-200:]))
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Stock", "--on", "--off")
    check("Q13v --on and --off together are refused", code == 2, "usage", "exit %s: %s" % (code, out[-200:]))
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Stock", "--on", FAKE_DROP_FIELD="Staff may read")
    check("Q13v a write Lark answers ok but does not keep is caught by the read-back (FAIL, exit 1)",
          code == 1 and "FAIL" in out and table_cell(fx, "Stock", "Staff may read") is not True, "caught",
          "exit %s: %s" % (code, out[-400:]))
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Stock", "--on")
    nxt = [l for l in out.splitlines() if l.startswith("Next:")]
    check("Q13v --on writes the cell and reads it back", code == 0 and table_cell(fx, "Stock", "Staff may read") is True
          and "reads back ticked" in out, "ticked", "exit %s, cell %r: %s" % (code, table_cell(fx, "Stock", "Staff may read"), out[-400:]))
    check("Q13v --on ends with the Next: org.py staff-roles, the dry run first, then --apply (Step O9)",
          nxt and "org.py" in nxt[-1] and "staff-roles --state" in nxt[-1] and "--apply" in nxt[-1] and "dry run" in nxt[-1]
          and nxt[-1].index("--apply") > nxt[-1].index("dry run"), "said", str(nxt))
    out_file = os.path.join(fx.tmp, "roles.json")
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file)
    roles = json.loads(Path(out_file).read_text()) if code == 0 else {}
    sk = ((roles.get("Staff") or {}).get("table_rule_map") or {}).get("Stock", {})
    check("Q13v then staff-roles gives Staff read-only on that Mirror", code == 0 and sk.get("perm") == "read_only",
          "read_only", "exit %s: %s" % (code, json.dumps(sk)[:200]))
    code, out = fx.reg("staff-may-read", "--state", fx.state, "--table", "Stock", "--off")
    check("Q13v --off clears the cell and reads it back, with the same Next",
          code == 0 and table_cell(fx, "Stock", "Staff may read") is not True and "reads back clear" in out
          and "staff-roles --state" in out, "cleared", "exit %s: %s" % (code, out[-400:]))
    code, out = fx.org("staff-roles", "--state", fx.state, "--out", out_file)
    roles = json.loads(Path(out_file).read_text()) if code == 0 else {}
    sk = ((roles.get("Staff") or {}).get("table_rule_map") or {}).get("Stock", {})
    check("Q13v then staff-roles gives Staff no access to it again", code == 0 and sk == {"perm": "no_perm"}, "no_perm", json.dumps(sk)[:200])


def q13_words():
    go, gate = text("references/go-organization.md"), text("references/add-a-gate-bot.md")
    o9 = go.split("### Step O9", 1)[-1].split("### Step O10", 1)[0]
    check("Q13v go-organization O9 asks, table by table, whether staff may read each Mirror, and runs the verb on each yes, "
          "before the roles are derived", "staff-may-read" in o9 and "Mirror" in o9 and o9.find("staff-may-read") < o9.find("staff-roles --state"),
          "said", o9[:600])
    menu = [l for l in gate.splitlines() if l.startswith("- **The menu**")]
    check("Q13v add-a-gate-bot's menu step, where a reads line on a Mirror is offered, points to O9's question",
          menu and "Mirror" in menu[0] and "staff-may-read" in menu[0] and "O9" in menu[0], "said", (menu or [""])[0][-400:])
    bad = []
    for base, _d, fs in os.walk(MSB):
        for f in fs:
            if not f.endswith(".md"):
                continue
            path = os.path.join(base, f)
            for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
                low = line.lower()
                if "staff may read" in low and ("by hand" in low or "tick it in lark" in low or "in lark, tick" in low):
                    bad.append("%s:%d" % (os.path.relpath(path, MSB), i))
    check("Q13v no file tells the owner to tick 'Staff may read' by hand", not bad, "none", ", ".join(bad[:5]))


def gap_a_schema(schema):
    rule = (schema.get("line_grammar") or {}).get("gate_free_plan") or {}
    ml = rule.get("menu_line") or {}
    check("Gap A gate_free_plan carries menu_line, the short form of its why a Gate bot's menu says on the free plan: "
          "one line in each language, naming what waits ({what}) and why (Pro, the staff roles), never a share",
          all(isinstance(ml.get(k), str) and ml[k].count("{what}") == 1 and "Pro" in ml[k] and "\n" not in ml[k] for k in ("en", "zh"))
          and "staff roles" in ml.get("en", "") and "员工角色" in ml.get("zh", "")
          and not re.search(r"share|分享", ml.get("en", "") + ml.get("zh", ""), re.I), "carried", json.dumps(ml, ensure_ascii=False)[:300])


# [R14] the Chief's sharing sweep

def r14_schema(schema):
    sw = (schema.get("operations_tables") or {}).get("sweeps") or {}
    names = [f["name"] for f in sw.get("fields", [])]
    check("R14 Operations holds a Sharing Sweeps table: Swept at, Swept by, Objects read, Open found, Closed, Unread",
          sw.get("table_name") == "Sharing Sweeps" and names == ["Swept at", "Swept by", "Objects read", "Open found",
                                                                  "Closed", "Unread"]
          and "never a page's name, link or words" in sw.get("about", ""), str(names), str(names) or "none")
    rule = schema.get("sharing_sweep") or {}
    check("R14 the schema holds the cadence (7 days, overdue after two) and where the date lives, citing Q15",
          rule.get("cadence_days") == 7 and rule.get("overdue_cadences") == 2 and rule.get("table") == "sweeps"
          and rule["table"] in schema["operations_tables"] and rule.get("date_field") in names and "Q15" in rule.get("plan", "")
          and "No schedule" in rule.get("about", ""), "7, 2", str(rule)[:300])
    holds = schema["bases"]["operations"]["holds"]
    check("R14 bases.operations says it holds Sharing Sweeps too", "Sharing Sweeps" in holds, "said", holds[:120])


TREE = {
    # the Chief's subtree: root, a folder, a page wiki-sync made, and a page staff made by hand in Lark
    "WROOTF": {"space_id": "sp1", "title": "Lim · ZZ Co", "parent": ""},
    "WFOLD1": {"space_id": "sp1", "title": "03_SOP", "parent": "WROOTF"},
    "WPAGE1": {"space_id": "sp1", "title": "Order-to-Payment.md", "parent": "WFOLD1"},
    "WHAND1": {"space_id": "sp1", "title": "Handmade price list", "parent": "WFOLD1"},
    # the Lead's subtree
    "WROOTH": {"space_id": "sp1", "title": "Mei · ZZ Co", "parent": ""},
    "WPAGEH": {"space_id": "sp1", "title": "Sales-Playbook.md", "parent": "WROOTH"},
}


def org_with_wiki(fx):
    ids = setup(fx)
    code, out = fx.org("add-operations", "--state", fx.state)
    assert code == 0, out
    s = fx.lark()
    st = fx.st()
    s["wiki_tree"] = TREE
    s["wiki_nodes"] = {t: {"link_share_entity": "closed"} for t in TREE}
    s["wiki_nodes"]["WHAND1"] = {"link_share_entity": "tenant_readable"}  # born open under a closed parent
    brain = s["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["brain"]]
    brain["records"]["recB1"] = {"Brain": "Lim", "Subtree root": "https://fake/wiki/WROOTF"}
    brain["records"]["recB2"] = {"Brain": "Mei", "Subtree root": "WROOTH"}
    fx.put(s)
    return ids


def sweep_rows(fx):
    st = fx.st()
    tid = (st.get("operations_tables") or {}).get("sweeps")
    if not tid:
        return []
    return fx.rows(st["operations_base"]["token"], tid)


def r14(tmp):
    # no organization: one line, exit 0
    fx = Fx(os.path.join(tmp, "solo"))
    os.makedirs(fx.tmp)
    code, out = fx.reg("sharing-sweep", "--state", os.path.join(fx.tmp, "none.json"))
    check("R14 a vault with no organization state skips in one line, exit 0",
          code == 0 and out.strip().count("\n") == 0 and "SHARING SWEEP SKIPPED: no organization here" in out,
          "skipped", "exit %s: %s" % (code, out[-300:]))
    code, out = fx.reg("create", "--company", "Solo Co", "--state", fx.state)
    code, out = fx.reg("sharing-sweep", "--state", fx.state)
    check("R14 a solo registry (no Operations Base) skips in one line too", code == 0 and "SKIPPED" in out
          and "names no Operations Base" in out and out.strip().count("\n") == 0, "skipped", out[-300:])

    fx = Fx(os.path.join(tmp, "org"))
    os.makedirs(fx.tmp)
    org_with_wiki(fx)
    st = fx.st()
    check("R14 add-operations builds Sharing Sweeps and the state names it at operations_tables.sweeps",
          bool((st.get("operations_tables") or {}).get("sweeps")), st.get("operations_tables"), st.get("operations_tables"))
    s = fx.lark()
    s["bases"][st["data_hub_base"]["token"]]["link_share_entity"] = "tenant_readable"  # someone opened a Base
    fx.put(s)
    t0 = int(time.time() * 1000)
    code, out = fx.reg("sharing-sweep", "--state", fx.state)
    check("R14 the walk finds the page made by hand under a closed folder, two levels down, and names it with its link",
          code == 1 and "Handmade price list  https://fake/wiki/WHAND1" in out, "found",
          "exit %s: %s" % (code, out[-700:]))
    check("R14 an open Base is named with its link and what is open",
          "ZZ Co Data Hub  https://fake/base/" in out and "link sharing tenant_readable" in out, "named", out[-700:])
    closed_names = ("Order-to-Payment.md", "Sales-Playbook.md", "03_SOP", "Mei · ZZ Co", "ZZ Co Registry")
    check("R14 it prints only what is open: no closed page or Base is named",
          not any(n in out for n in closed_names), "only open", [n for n in closed_names if n in out])
    check("R14 it reads both subtrees and every Base: 3 Bases and 6 wiki nodes, open 2",
          "Read: 3 Bases and 6 wiki nodes; open 2, could not read 0." in out, "counted", out[:400])
    rows = sweep_rows(fx)
    row = rows[-1] if rows else {}
    at = row.get("Swept at")
    check("R14 one Sharing Sweeps row: Swept at as epoch ms now, Swept by the Chief, counts only",
          len(rows) == 1 and isinstance(at, int) and abs(at - t0) < 120000 and row.get("Swept by") == [{"id": "ou_fixture"}]
          and row.get("Objects read") == 9 and row.get("Open found") == 2 and row.get("Closed") == 0
          and row.get("Unread") == 0, str(row), str(rows))
    check("R14 the row holds no page name or link", all(isinstance(v, (int, list)) for k, v in row.items() if k != "_id")
          and "Handmade" not in json.dumps(row) and "fake/" not in json.dumps(row), "counts only", json.dumps(row))
    check("R14 without --close it asks: the Next reads the list to the owner and gives the --close line",
          "ask whether to close them" in out and "sharing-sweep --state" in out and "--close" in out
          and "SWEEP RECORDED: Sharing Sweeps, Swept at" in out, "asked", out[-500:])
    lark = fx.lark()
    check("R14 without --close nothing is changed in Lark",
          lark["wiki_nodes"]["WHAND1"]["link_share_entity"] == "tenant_readable"
          and lark["bases"][st["data_hub_base"]["token"]]["link_share_entity"] == "tenant_readable", "unchanged", "changed")
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close")
    lark = fx.lark()
    rows = sweep_rows(fx)
    check("R14 --close closes each open one and reads it back; the second row counts Closed 2; PASS",
          code == 0 and out.count("closed, read back closed") == 2 and "PASS: nothing is open." in out
          and lark["wiki_nodes"]["WHAND1"]["link_share_entity"] == "closed"
          and lark["bases"][st["data_hub_base"]["token"]]["link_share_entity"] == "closed"
          and len(rows) == 2 and rows[-1].get("Closed") == 2, "closed", "exit %s: %s" % (code, out[-600:]))
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close", FAKE_WIKI_IGNORE_CLOSE="1")
    check("R14 a sweep with nothing open exits 0 and lists nothing", code == 0 and "OPEN" not in out
          and "PASS: nothing is open." in out, "clean", out[-300:])
    s = fx.lark()
    s["wiki_nodes"]["WPAGEH"] = {"link_share_entity": "tenant_readable"}
    fx.put(s)
    code, out = fx.reg("sharing-sweep", "--state", fx.state, "--close", FAKE_WIKI_IGNORE_CLOSE="1")
    check("R14 a close that does not read back closed is said, NOT closed, with what it reads",
          code == 1 and "NOT closed: reads back link sharing tenant_readable" in out and "Next: each NOT closed" in out,
          "said", "exit %s: %s" % (code, out[-500:]))
    code, out = fx.reg("sharing-sweep", "--state", fx.state, FAKE_WIKI_DENY_SETTING="WPAGE1",
                       FAKE_WIKI_LIST_FAIL="WROOTH")
    check("R14 a node whose settings Lark refuses (1063002) and a listing that fails are named under COULD NOT READ, "
          "with Lark's code, and a Next",
          code == 1 and "COULD NOT READ (2)" in out and "Order-to-Payment.md" in out and "Lark code 1063002" in out
          and "the pages under Mei · ZZ Co" in out and "HTTP 503" in out and "Next (could not read)" in out,
          "named", "exit %s: %s" % (code, out[-800:]))
    rows = sweep_rows(fx)
    check("R14 that sweep still writes its row, counting Unread 2", rows and rows[-1].get("Unread") == 2,
          str(rows[-1] if rows else None), str(rows[-1] if rows else None))
    # an Operations Base built before round 4: no Sharing Sweeps table yet
    s = fx.lark()
    st = fx.st()
    ops = st["operations_base"]["token"]
    s["bases"][ops]["tables"].pop(st["operations_tables"]["sweeps"])
    fx.put(s)
    st["operations_tables"].pop("sweeps")
    Path(fx.state).write_text(json.dumps(st))
    code, out = fx.reg("sharing-sweep", "--state", fx.state)
    st = fx.st()
    check("R14 on an Operations Base built before round 4 the first sweep makes Sharing Sweeps and records its ID",
          "made the Sharing Sweeps table" in out and st["operations_tables"].get("sweeps") and len(sweep_rows(fx)) == 1,
          "made", "exit %s: %s" % (code, out[-500:]))
    code, out = fx.reg("check", "--state", fx.state)
    check("R14 check then reads the three Operations tables clean", code == 0 and "Sharing Sweeps: 6 columns" in out,
          "PASS", out[-400:])
    # a vault that joined by ticket skips
    st["joined_by_ticket"] = True
    joined = os.path.join(fx.tmp, "joined.json")
    Path(joined).write_text(json.dumps(st))
    code, out = fx.reg("sharing-sweep", "--state", joined)
    check("R14 a vault that joined by ticket skips in one line: the Chief's own Session sweeps",
          code == 0 and "SKIPPED" in out and "Chief's own Session" in out and out.strip().count("\n") == 0,
          "skipped", out[-300:])


def r14_files():
    m = text("modes/maintenance.md")
    sec = m[m.find("## Then the link sharing sweep"):m.find("## The checks")]
    check("R14 maintenance.md runs the sweep right after the machine pass, before the checks",
          m.find("## Run the machine pass first") < m.find("## Then the link sharing sweep") < m.find("## The checks")
          and "sharing-sweep --state \"<registry_state>\"" in sec and "company_mode: organization" in sec,
          "placed", sec[:300] or "no section")
    check("R14 it folds the output into the ONE report and reads the output, not the exit code",
          "ONE report" in sec and "not the exit code" in sec, "said", sec[:300])
    check("R14 --close only on the owner's yes in this session", "--close" in sec and "Never `--close` without that yes"
          in sec, "said", sec[:300])
    check("R14 the one-line skip, and no schedule, launchd or bot machine (Plan B)",
          "SHARING SWEEP SKIPPED" in sec and "No schedule, no launchd, nothing on the bot machine" in sec,
          "said", sec[:300])


# [F3] --check-app never offered for a joiner's app

def f3(fx):
    code, out = fx.reg("--profile", "j2", "scopes", "--for", "lead", "--check-app")
    check("F3 `scopes --for lead --check-app` stops, names 99991672 and points to the Export and --check",
          code == 2 and "99991672" in out and "scopes --for lead --check <the file>" in out and "clear the scope search box"
          in out, "stopped", "exit %s: %s" % (code, out[-400:]))
    files = [str(p.relative_to(MSB)) for p in MSB.rglob("*.md") if "--for lead --check-app" in p.read_text(encoding="utf-8")]
    s5 = text("modes/setup.md")
    check("F3 no file offers `--for lead --check-app`; setup's joiner reads the app from its Export with --check",
          not files and "never with `--check-app`" in s5 and "99991672" in s5, "none", str(files))


# [F4] the publish rule

def f4(fx, schema):
    rule = schema["scope_check"].get("publish_rule", "")
    check("F4 the schema holds the publish rule, true on both kinds of tenant",
          "If the console then shows a version to publish" in rule and "nothing to publish or wait for" in rule,
          "held", rule or "none")
    bad = []
    pat = re.compile(r"create a version and publish it|creates a version and publishes it|approves it first|"
                     r"publish a new version(?! if the console asks)|publish again|then publish and paste", re.I)
    for path in list(MSB.rglob("*.md")) + list((MSB / "scripts" / "registry").glob("*.py")):
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if pat.search(line):
                bad.append("%s:%d" % (path.relative_to(REPO), i))
    check("F4 no file or registry script says to create a version and publish, or that the admin approves first, "
          "unconditionally", not bad, "none", ", ".join(bad))
    code, out = fx.reg("scopes", "--for", "gate")
    check("F4 `scopes --for gate` gives the publish rule", code == 0 and "If the console then shows a version" in out
          and "create a version and publish it" not in out, "said", out[-500:])
    code, out = fx.reg("--profile", "acme", "login-check", FAKE_LOGIN_SCOPES="wiki:wiki contact:contact.base:readonly",
                       FAKE_APP_SCOPES="wiki:wiki contact:contact.base:readonly")
    check("F4 login-check's app Next gives the publish rule, not 'the admin approves it first'",
          code == 1 and "if the console then shows a version to publish" in out and "approves it first" not in out,
          "said", out[-600:])
    code, out = fx.reg("--profile", "acme", "scopes", "--for", "chief", "--check-app",
                       FAKE_APP_SCOPES="drive:drive wiki:wiki contact:contact.base:readonly")
    check("F4 `--check-app`'s MISSING has its own Next: import, then --check-app again (not 'open Export again')",
          code == 1 and "scopes --for chief --check-app` again: it reads the app itself" in out
          and "Export again" not in out, "own Next", "exit %s: %s" % (code, out[-500:]))


# [F5]

def f5(schema):
    user = schema["hod_app_scopes"]["user"]
    check("F5 task:comment:read is off hod_app_scopes, and the about says why",
          "task:comment:read" not in user and "task:comment:read is off the list" in schema["hod_app_scopes"]["about"]
          and "no step of my-second-brain or breakthrough-company-os reads a task's comments"
          in schema["hod_app_scopes"]["about"], "%d user scopes" % len(user), "still listed")
    after = ROUND3 / "s8-j2-auth-status-after.json"
    if after.exists():
        blob = json.loads(after.read_text())

        def find(o, k):
            if isinstance(o, dict):
                if k in o:
                    return o[k]
                for v in o.values():
                    r = find(v, k)
                    if r is not None:
                        return r
            return None
        granted = find(blob, "scope") or find(blob, "scopes") or []
        granted = set(granted.split() if isinstance(granted, str) else granted)
        check("F5 every scope on the Lead list is one round 3's joiner whole-line login was granted (J2, 222)",
              set(user) <= granted, "%d of %d" % (len(set(user) & granted), len(user)),
              sorted(set(user) - granted))
    else:
        check("F5 round 3's recorded joiner login is readable", False, "", "no %s" % after)


# [F8]

def f8(fx, schema):
    rule = schema["scope_check"].get("export_rule", "")
    check("F8 the schema holds the Export rule: clear the scope search box first", "clear the scope search box" in rule,
          "held", rule or "none")
    misses = []
    for rel in ("references/add-a-gate-bot.md", "references/join-a-company.md", "modes/setup.md"):
        body = text(rel)
        for m in re.finditer(r"\*\*Export\*\*", body):
            window = body[max(0, m.start() - 600):m.start() + 50]
            if "clear the scope search box" not in window and "cleared search box" not in window:
                misses.append("%s@%d" % (rel, m.start()))
    check("F8 every Export step in the msb files tells the owner to clear the search box first", not misses, "all",
          ", ".join(misses))
    code, out = fx.reg("scopes", "--for", "gate")
    check("F8 `scopes --for` notes say it too", "clear the scope search box" in out, "said", out[-400:])
    sus = ROUND3 / "s8-hod-export-after.SUSPECT-filtered.json"
    if sus.exists():
        code, out = fx.reg("scopes", "--for", "lead", "--check", str(sus))
        check("F8 round 3's filtered Lead Export: `--check` says it looks filtered and to clear the search box, before "
              "any MISSING list is acted on", code == 1 and "This Export looks filtered" in out
              and "clear the scope search box" in out and "MISSING" not in out, "said", "exit %s: %s" % (code, out[-500:]))
        good = ROUND3 / "s8-hod-export-after.json"
        code, out = fx.reg("scopes", "--for", "lead", "--check", str(good))
        check("F8 round 3's whole Lead Export is not called filtered: since R3-F5 it reads EXTRA task:comment:read only",
              code == 1 and "looks filtered" not in out and "EXTRA user: task:comment:read" in out
              and "MISSING" not in out, "EXTRA named", "exit %s: %s" % (code, out[-400:]))
    else:
        check("F8 round 3's recorded Lead Exports are readable", False, "", "no %s" % sus)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.json")
        want = json.loads(fx.reg("scopes", "--for", "gate")[1].split("\n}\n")[0] + "\n}")
        cut = {"scopes": {"tenant": want["scopes"]["tenant"][:2], "user": want["scopes"]["user"]}}
        Path(path).write_text(json.dumps(cut))
        code, out = fx.reg("scopes", "--for", "gate", "--check", path)
        cut["scopes"]["tenant"].append("im:chat:create")
        Path(path).write_text(json.dumps(cut))
        code2, out2 = fx.reg("scopes", "--for", "gate", "--check", path)
    check("F8 a short Export with nothing else wrong is called filtered; one that also holds an EXTRA is not",
          code == 1 and "looks filtered" in out and code2 == 1 and "looks filtered" not in out2
          and "EXTRA tenant: im:chat:create" in out2, "told apart", out[-300:] + " / " + out2[-300:])


def house_style():
    bad = []
    rels = ("modes/maintenance.md", "modes/setup.md", "references/go-organization.md", "references/add-a-gate-bot.md",
            "references/join-a-company.md", "references/add-a-pipe.md", "references/add-a-remote-port.md",
            "references/add-a-watcher.md", "references/remove-a-watcher.md")
    for rel in rels:
        for i, line in enumerate(text(rel).splitlines(), 1):
            if "—" in line or " -- " in line or " - " in line.replace("- **", "").lstrip("- "):
                bad.append("%s:%d" % (rel, i))
    sch = SCHEMA.read_text(encoding="utf-8")
    if "—" in sch or " -- " in sch:
        bad.append("registry-schema.json")
    check("house style: no em dash, double dash or spaced hyphen in the files touched", not bad, "none", ", ".join(bad[:8]))
    long = [rel for rel in rels if max((len(x) for x in text(rel).splitlines()), default=0) >= 2000]
    check("every file touched keeps its lines under 2000 characters", not long, "all", str(long))


def main():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    house_style()
    r15_schema(schema)
    gap_a_schema(schema)
    q13_words()
    r14_schema(schema)
    r14_files()
    f5(schema)
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(os.path.join(tmp, "f"))
        os.makedirs(fx.tmp)
        # each group on its own, so a crash on an older tree fails that group and the others still run
        for name, fn in (("R15", lambda: r15(tmp)), ("Q13v", lambda: q13_verb(tmp)), ("R14", lambda: r14(tmp)), ("F3", lambda: f3(fx)),
                         ("F4", lambda: f4(fx, schema)), ("F8", lambda: f8(fx, schema))):
            try:
                fn()
            except AssertionError as exc:
                failures.append(("%s setup against the fake" % name, str(exc)[-600:]))
            except Exception as exc:  # noqa: BLE001  (a crash on an older tree is a failure, not a pass)
                failures.append(("%s ran to its end" % name, "%s: %s" % (type(exc).__name__, str(exc)[:300])))
    for name, detail in passes:
        print("  PASS  %s  (%s)" % (name, detail))
    for name, detail in failures:
        print("  FAIL  %s: %s" % (name, detail))
    total = len(passes) + len(failures)
    print("\n%d checks, %d passed, %d failed" % (total, len(passes), len(failures)))
    print("Green means each round 3 finding of the msb half holds against fakes built from the live replies; "
          "the Pro run is the only proof the Chief's real login reads every node.")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
