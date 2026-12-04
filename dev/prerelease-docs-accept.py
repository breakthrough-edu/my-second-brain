#!/usr/bin/env python3
"""
prerelease-docs-accept.py: acceptance for the pre-release docs pass: the files tell the truth about
what the code does, and two small code changes (the sharing sweep's Request kind, the Auditor's scopes).

WHAT IT CHECKS (text, the schema, and one verb run against a stand-in Lark; no network)
    D1  staff never press a Watcher's card, and the Staff role adds and changes its own rows: no file
        says staff are read only.
    D2  one Base count in go-organization: up to four (Intake only with a Watcher's form); Operations
        has three tables; the Watcher's Intake Base is not called the third.
    D3  wiki-sync says only the Chief's own sharing sweep reads link sharing, never the auditor.
    D11 the root SKILL.md routes the Support bot and the Auditor to the company OS skill's two install
        files, and going organization's close names them.
    D12 the sharing sweep's Request to a page's owner is a System problem (a kind org.py accepts), not a
        Knowledge CR, and an open earlier one for the same page still stops a second.
    D13 the Watcher steps check the plan before anything is built: on the free plan only the owner can
        press, read from what is already recorded.
    D14 the backup's schedule is named for a Watcher too, beside a Remote Port and a Pipe.
    D15 the Auditor's scope list holds no link sharing scope, every scope has its call, and every
        scope_check case in the schema still holds.

    $ python3 dev/prerelease-docs-accept.py [--repo DIR]

    --repo points at another checkout (a base commit unpacked with git archive, say), so each check
    can be shown to fail before the change.

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
ARGS = ap.parse_args()
REPO = Path(ARGS.repo).resolve()
MSB = REPO / "my-second-brain"

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else ": %s" % str(detail)[:300]))


def text(rel):
    p = MSB / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


WATCH = text("references/add-a-watcher.md")
GO = text("references/go-organization.md")
SKILL = text("SKILL.md")
SCHEMA_TEXT = text("scripts/registry/registry-schema.json")
SCHEMA = json.loads(SCHEMA_TEXT) if SCHEMA_TEXT else {}


def d1():
    files = ["references/add-a-watcher.md", "skills/breakthrough-sop-builder/references/data-flow.md",
             "scripts/machinery-roster/roster.py", "scripts/registry/registry-schema.json", "references/go-organization.md"]
    said = [f for f in files if re.search(r"Staff (are|stay) read.only", text(f))]
    check("D1 no file says staff are read only", not said, said)
    new = "Staff never press (the Staff role adds and changes only its own rows)"
    missing = [f for f in files[:4] if new not in text(f)]
    check("D1 the Watcher steps, the SOP Builder, the roster card and the schema say staff never press and why", not missing, missing)
    # OT-005 (U42; contract 13.8): data-flow.md section 4 now says the step's R presses Confirm; the staff sentence above stays inside it
    df = text("skills/breakthrough-sop-builder/references/data-flow.md")
    check("D1 [OT-005, U42] the SOP Builder, the Watcher steps and the roster card say the step's R presses Confirm, A presses Approve",
          "**Who presses its Confirm card is the step's R**" in df and "its A presses a second card, Approve" in df
          and "The presser is the step's R" in WATCH
          and "a step's R presses its Confirmation Card" in text("scripts/machinery-roster/roster.py"), "")
    conf = {f["name"]: f["lark"] for f in SCHEMA.get("registries", {}).get("machine", {}).get("fields", [])}.get("Confirmer", {})
    check("D1 the Machine Registry's Confirmer column says the same", new in conf.get("description", ""), conf.get("description"))
    check("D1 the Confirmer's edit step says a staff member is never given it, with the reason",
          "A staff member is never given this: the Staff role adds and changes only its own rows" in WATCH, "missing")
    check("D1 go-organization's Staff role still adds rows and changes its own",
          "**Staff** (adds rows, sees and changes only the rows they created or own" in GO, "missing")


def d2():
    bad = [w for w in (r"(?<!up to )four Bases instead of two", "a fourth Base", "four Bases' sharing", "four Bases closed",
                       "with its two tables", "both Operations tables") if re.search(w, GO)]
    check("D2 go-organization never counts the Bases differently from one place to the next", not bad, bad)
    check("D2 go-organization says up to four Bases, Intake only with a Watcher's form",
          "up to four Bases instead of two" in GO and "Intake only if a Watcher's Lark Form added it" in GO, "missing")
    check("D2 the time zone line names the three Bases it sets, never Intake",
          "all three Bases read back <zone>` (the registry, the Data Hub and Operations; it never sets Intake)" in GO, "missing")
    check("D2 Operations is made with its three tables",
          "with its three tables (Requests, Machine Health, Sharing Sweeps)" in GO, "missing")
    check("D2 the Watcher's Intake Base is not called the third", "make the third Base" not in WATCH
          and "make the Intake Base" in WATCH, "still the third")


def d3():
    readme, lark = text("scripts/wiki-sync/README.md"), text("skills/breakthrough-wiki-sync/references/lark.md")
    old = [n for n, t, w in (("README", readme, "checked by the Chief or the auditor"),
                             ("lark.md", lark, "The Chief (or the auditor) reads it.")) if w in t]
    check("D3 no wiki-sync file says the auditor reads sharing", not old, old)
    check("D3 both say only the Chief's own weekly sharing sweep reads it",
          "checked only by the Chief's own weekly sharing sweep" in readme
          and "Only the Chief's own weekly sharing sweep reads it" in lark, "missing")


def d11():
    rule = re.search(r"\n24\. \*\*Add or remove the Support bot or the Auditor\*\*.*", SKILL)
    check("D11 root SKILL.md routes the Support bot and the Auditor to the company OS skill's own files",
          rule and "`references/add-the-support-bot.md`" in rule.group(0) and "`references/add-the-auditor.md`" in rule.group(0)
          and "breakthrough-company-os" in rule.group(0), "no rule 24")
    close = GO.split("### Step 8 G: Close", 1)[-1]
    check("D11 going organization's close says where each next add-on lives",
          "`references/add-the-support-bot.md`" in close and "`references/add-the-auditor.md`" in close
          and "join-a-company.md" in close and "add-a-gate-bot.md" in close, "missing")


class FakeLark:
    def __init__(self, rows):
        self.rows = rows

    def record_list(self, base, table):
        return [dict(r) for r in self.rows]

    def record_upsert(self, base, table, values):
        self.rows.append(dict(values, _id="rec%d" % (len(self.rows) + 1)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(mod)
    return mod


def d12():
    reg_dir = MSB / "scripts" / "registry"
    try:
        reg = load("registry_under_test", reg_dir / "registry.py")
        org = load("org_under_test", reg_dir / "org.py")
    except Exception as exc:  # noqa: BLE001 - a base that cannot be imported fails the check, it does not crash the suite
        check("D12 registry.py and org.py load", False, exc)
        return
    state = {"operations_base": {"token": "OPS"}, "operations_tables": {"requests": "tblR"}}
    page = {"token": "WIK1", "name": "Orders", "link": "https://fake/wiki/WIK1", "owner": "Siew", "owner_id": "ou_siew"}
    lark = FakeLark([])
    out = reg.sweep_owner_request(lark, state, dict(page), {"open_id": "ou_founder"})
    row = lark.rows[0] if len(lark.rows) == 1 else {}
    check("D12 the sweep's Request to the page's owner is a System problem, one row, assigned to that owner",
          row.get("Kind") == ["System problem"] and row.get("Assigned to") == [{"id": "ou_siew"}] and "Raised a Request" in out,
          "%s | %s" % (row.get("Kind"), out))
    check("D12 that kind is one org.py already accepts, so no new kind", "System problem" in org.SESSION_KINDS, org.SESSION_KINDS)
    old = FakeLark([{"_id": "rec9", "Ref": "sharing-sweep:open:WIK1", "Status": ["Open"], "Kind": ["Knowledge CR"]}])
    out = reg.sweep_owner_request(old, state, dict(page), {"open_id": "ou_founder"})
    check("D12 an open Request an earlier version filed for the same page still stops a second",
          len(old.rows) == 1 and "no second one was raised" in out, out)
    maint = text("modes/maintenance.md")
    check("D12 maintenance says the kind and that the Support bot tells the owner at once",
          "kind `System problem`" in maint and "the Support bot tells them at once" in maint, "missing")


def d13():
    six = WATCH.split("## 2.", 1)[0]
    check("D13 the Watcher's checks before anything is built include the plan", "6. **The plan lets this Confirmer add the rows.**" in six
          and "## 1. Six checks" in six, "missing")
    check("D13 it reads the plan already recorded, no new check: lark_plan and registry.py plan",
          "`lark_plan:`" in six and "plan --state <state>" in six, "missing")
    check("D13 on the free plan only the owner presses, and the whole Data Hub is never shared",
          "only you can press this Watcher's cards" in six and "Never share the Data Hub with a Confirmer" in six
          and "Pro" in six, "missing")
    check("D13 go-organization's plan sentence says the same", "only you can press a Watcher's cards" in GO, "missing")


def d14():
    readme = text("scripts/backup/README.md")
    check("D14 the backup's who-and-when table names a Watcher beside a Remote Port and a Pipe",
          "| Anyone with a Remote Port, a Pipe or a Watcher |" in readme
          and "| A solo with no Remote Port, no Pipe and no Watcher |" in readme, "missing")
    check("D14 the schedule heading and Station 6 say the same",
          "installed by the Remote Port, Pipe or Watcher step" in readme
          and "once a Remote Port, a Pipe or a Watcher is installed" in text("references/station-6.md"), "missing")


def d15():
    au = SCHEMA.get("auditor_scopes", {})
    app = au.get("app") or []
    sharing = [x for x in app if x.startswith("drive:") or "permission" in x]
    check("D15 the Auditor's list holds no link sharing scope", app and not sharing, sharing or "no list")
    calls = au.get("calls") or {}
    check("D15 every Auditor scope has its call, and no call names a scope off the list", set(calls) == set(app),
          sorted(set(calls) ^ set(app)))
    try:
        reg = load("registry_scopes_under_test", MSB / "scripts" / "registry" / "registry.py")
    except Exception as exc:  # noqa: BLE001
        check("D15 registry.py loads", False, exc)
        return
    bad = []
    for c in SCHEMA.get("scope_check", {}).get("cases", []):
        extra, missing = reg.scope_check(SCHEMA, c["for"], reg.case_export(SCHEMA, c))
        if extra != c["extra"] or missing != c["missing"]:
            bad.append((c["for"], c["why"][:50], extra, missing))
    check("D15 every scope_check case in the schema holds against the lists", not bad, bad[:2])


for part in (d1, d2, d3, d11, d12, d13, d14, d15):
    try:
        part()
    except Exception as exc:  # noqa: BLE001 - one part that crashes on a base is a failure, the rest still run
        check("%s ran" % part.__name__.upper(), False, "%s: %s" % (exc.__class__.__name__, exc))

n, ok = len(RESULTS), sum(RESULTS)
print("\n%d checks, %d passed, %d failed" % (n, ok, n - ok))
sys.exit(0 if ok == n else 1)
