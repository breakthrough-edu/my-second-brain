#!/usr/bin/env python3
"""
go-organization-accept.py - acceptance for the go-organization add-on (HCOS build step 15).

WHAT IT CHECKS (no network: the fake lark-cli of dev/fixtures/org, throwaway folders)
    Part A, the text:
      A1  references/go-organization.md: its steps in order, the four checks
          first, resumable under its own `## Organization` heading, no new
          frontmatter key but company_mode.
      A2  every command it names is a real verb of org.py, registry.py or
          wikisync.py, with real flags.
      A3  every step a person does by hand is spelled out (link sharing, the
          two groups, the role membership) and read back by eye or by script.
      A4  the rulings it must keep: no Lead full access to the Data Hub (Q10),
          no index page (Q11), no bot in the groups, the free plan stops only
          the roles, --profile on every call, never a guessed open_id.
      A5  the pointers: setup.md (one line, one section, no new Step heading),
          station-6.md (Step O8 and Step O9).
      A6  templates: law 7's review clause (R6), `audience` optional on every
          publishable family (through the shipped schema parser), the command
          base's step 6a with its marker; the student guide's Contribution
          Space sentences gone.
      A7  six kinds in roster.py and data-flow.md; built-state.md documents a
          Gate bot's chat, menu and views, and staff.
      A8  prose rules on every file this step wrote: no em dash, no double
          dash, no spaced hyphen; every line under 2000 characters.
    Part B, the station's own command sequence against the fake:
      B1  a solo registry (Station 6 done, no approvals) takes the two tables,
          the Operations Base, the Chief as Chief and Super Admin, staff.
      B2  groups and share-subtree: refused before the group, refused on a bad
          root, shared and read back, an edit share or a lost share fails.
      B3  brain-add for the Chief; approvals with the approver gate (G).
      B4  staff-roles: dry run, the free plan refused, Pro applied and read back.
      B5  requests --mine reads; built-state carries the roster's names and
          roles, never a Union ID or an open_id.
      B6  the Machinery Roster: an organization gets the Support bot's and the
          Auditor's cards and each person's role; a Gate bot card shows its
          group and its menu; a solo vault is unchanged.

    $ python3 dev/go-organization-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
REG_DIR = MSB / "scripts" / "registry"
REGISTRY = REG_DIR / "registry.py"
ORG = REG_DIR / "org.py"
WIKISYNC = MSB / "scripts" / "wiki-sync" / "wikisync.py"
ROSTER = MSB / "scripts" / "machinery-roster" / "roster.py"
FAKE = REPO / "dev" / "fixtures" / "org" / "fake-lark-cli.py"
GO = MSB / "references" / "go-organization.md"
SETUP = MSB / "modes" / "setup.md"
ST6 = MSB / "references" / "station-6.md"
DOCTRINE = MSB / "templates" / "structure-doctrine.template.md"
CB = MSB / "templates" / "command-base-SKILL.template.md"
GUIDE = MSB / "references" / "operating-the-second-brain-student-guide.md"
DATAFLOW = MSB / "skills" / "breakthrough-sop-builder" / "references" / "data-flow.md"
BUILT_MD = MSB / "skills" / "breakthrough-sop-builder" / "references" / "built-state.md"
SOP_VAULT = REPO / "dev" / "fixtures" / "sop-flow" / "vault"
WING = "04_Demo-Business-Wing"

STEPS = ["Step O1", "Step O2", "Step O3", "Step O4", "Step O5", "Step O6", "Step O7", "Step O8", "Step O9",
         "Step O10", "Step O11", "Step 7.9 G", "Step 8 G"]
PUBLISHABLE = ("sop", "method", "playbook", "lesson", "it-system", "brand-strategy", "brand-research", "policy")

passes, failures = [], []


def check(name, cond, detail=""):
    (passes if cond else failures).append((name, "" if cond else detail))


def text(p):
    return Path(p).read_text(encoding="utf-8")


def section(t, start, end=None):
    i = t.index(start)
    j = t.index(end, i + 1) if end else len(t)
    return t[i:j]


def verbs_of(script):
    out = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True).stdout
    m = re.search(r"\{([a-z0-9,\-]+)\}", out)
    return set(m.group(1).split(",")) if m else set()


def flags_of(script, verb):
    out = subprocess.run([sys.executable, str(script), verb, "--help"], capture_output=True, text=True).stdout
    return set(re.findall(r"(--[a-z][a-z0-9\-]*)", out))


# [part A]

def part_a():
    go = text(GO)
    heads = re.findall(r"^### (Step [^:]+):", go, re.M)
    check("A1 the steps, in order: O1 to O11, then the wiring check and the close", heads == STEPS, str(heads))
    four = section(go, "## Before anything", "### Step O1")
    check("A1 four checks come first: Station 6 closed, the admin, the registry reads clean, the plan",
          all(k in four for k in ("`setup_station: 6`", "`lark_admin: yes`", "check --state <state>` reads PASS", "`lark_plan:`")),
          four[:300])
    check("A1 resumable under its own `## Organization` heading, one `- [ ]` line per step",
          "append a `## Organization` heading" in go and "one `- [ ]` line per heading" in go
          and "resume from the first unticked line" in go, "")
    check("A1 two frontmatter keys only: company_mode moves to organization, company_desktops is recorded at O10",
          "the only keys it touches are `company_mode:` and `company_desktops:` (Step O10)" in go
          and "set `company_mode: organization`" in go
          and "Record `company_desktops: 1` or `company_desktops: 2`" in go, "")

    org_v, reg_v, wiki_v = verbs_of(ORG), verbs_of(REGISTRY), verbs_of(WIKISYNC)
    used = {"<org>": set(re.findall(r"`<org> ([a-z\-]+)", go)),
            "<registry>": set(re.findall(r"`<registry> ([a-z\-]+)", go)),
            "<wikisync>": set(re.findall(r"`python3 <wikisync> ([a-z\-]+)", go))}
    check("A2 every org.py verb the station names exists",
          used["<org>"] and used["<org>"] <= org_v, "unknown: %s" % sorted(used["<org>"] - org_v))
    check("A2 every registry.py verb the station names exists",
          used["<registry>"] and used["<registry>"] <= reg_v, "unknown: %s" % sorted(used["<registry>"] - reg_v))
    check("A2 the wiki tool's verify is a real verb", used["<wikisync>"] == {"verify"} and "verify" in wiki_v, str(used["<wikisync>"]))
    bad = []
    for script, tag in ((ORG, "<org>"), (REGISTRY, "<registry>")):
        for line in re.findall(r"`%s ([^`]+)`" % re.escape(tag), go):
            verb = line.split()[0]
            for f in re.findall(r"(--[a-z][a-z0-9\-]*)", line):
                if f not in flags_of(script, verb):
                    bad.append("%s %s %s" % (tag, verb, f))
    check("A2 every flag on those lines is a real flag of that verb", not bad, "; ".join(bad))
    init_flags = flags_of(WIKISYNC, "init")
    o7 = section(go, "### Step O7", "### Step O8")
    named = set(re.findall(r"`(--[a-z\-]+)", o7)) - {"--state", "--brain", "--person", "--role", "--subtree-root", "--person-app", "--root"}
    check("A2 the wiki init flags the Chief's Connect adds are real (--layout, --subtree-title, --registry-base)",
          {"--layout", "--subtree-title", "--registry-base"} <= init_flags and {"--layout", "--subtree-title", "--registry-base"} <= named
          and "No `--subtree-root` and no `--chief-id`" in o7, str(named))

    o5 = section(go, "### Step O5", "### Step O6")
    check("A3 the tenant default link sharing is spelled out click by click, one per turn, and why, warned first",
          "one instruction per turn" in o5 and "**Admin Console**" in o5 and "**Security & Compliance**" in o5
          and "**Member Permissions**" in o5 and "**Docs Default Permission Settings**" in o5
          and "**Only invited users can access**" in o5 and "stops opening for them, right away" in o5
          and "Lark renames these menus" in o5 and "Never guess a setting he has not read out" in o5
          and "people in the organization with the link can view" in o5, o5[:300])
    check("A3 its read-back is a test document's link sharing read with lark-cli; ticked only on closed; deletes nothing",
          "docs +create" in o5 and "drive +permission-get-setting" in o5 and "`link_share_entity: closed`" in o5
          and "Tick this step only on `closed`" in o5 and "This step deletes nothing" in o5, "")
    o6 = section(go, "### Step O6", "### Step O7")
    check("A3 the two groups are made by hand, found by chat search, read back to him, then recorded",
          "管理层" in o6 and "Help" in o6 and "im +chat-search" in o6 and "--profile <p>" in o6
          and "never typed by hand" in o6 and "<org> groups --state <state> --management-group" in o6, o6[:300])
    o9 = section(go, "### Step O9", "### Step O10")
    check("A3 putting each person into their role is his step, one person per turn, then seen on their phone",
          "One person per turn" in o9 and "**Advanced permissions**" in o9 and "own phone" in o9
          and "never ticked from the script's PASS alone" in o9, o9[:300])

    check("A4 no Lead gets full access to the Data Hub (Q10), nobody but the Chief manages a Base",
          "gives no Lead full access to the Data Hub" in go and "Nobody but the Chief manages a Base." in go, "")
    check("A4 no company index page (Q11)", "No company index page is made" in go, "")
    check("A4 no bot in either group", "no bot is ever added to either" in go, "")
    check("A4 the free plan stops only the roles step, and never a stopgap share",
          "Never share the Data Hub with a staff member on the free plan" in go
          and "it does not hold up the steps after it" in go, "")
    check("A4 --profile on every call; never a guessed open_id; a Lead joins by ticket, not here",
          "carries `--profile <p>`" in go and "Never a guessed `open_id`" in go and "A Lead is not added here" in go, "")
    check("A4 approvals reuse Station 6's 6.3 thing 3 word for word, with the approver gate (G)",
          "word for word** (`references/station-6.md`)" in go and "It refuses an `Approval` without both approvers: no gate opens without them" in go, "")
    check("A4 a flat 0.1 wiki is not converted: the step stops and nothing in the wiki changes",
          "Moving it into audience folders is not built in this version" in o7 and "Never re-init over an existing manifest" in o7, "")

    setup = text(SETUP)
    check("A5 setup.md points at the add-on from Step 10.7 and from its own section, with no new Step heading",
          "../references/go-organization.md" in section(setup, "### Step 10.7", "### Step 10.9")
          and "## After setup: a second person joins (an add-on)" in setup
          and not re.search(r"^### Step O", setup, re.M), "")
    st6 = text(ST6)
    check("A5 station-6.md hands approvals and the staff role to Step O8 and Step O9",
          "Step O8" in st6 and "Step O9" in st6 and "go-organization.md" in st6, "")

    doc = text(DOCTRINE)
    check("A6 law 7: no review date means \"not yet reviewed\", never the publish day (R6)",
          'otherwise none: the mirror prints \\"not yet reviewed\\"'.replace("\\", "") in doc
          and "otherwise the day the page was last published" not in doc, "")
    sys.path.insert(0, str(MSB / "scripts"))
    import doctrine_schema as ds  # noqa: E402
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "99_Meta"))
        shutil.copy(DOCTRINE, os.path.join(tmp, "99_Meta", "structure-doctrine.md"))
        sc = ds.load_schema(tmp)
        got = {f: bool(sc.spec_for({"type": f, "pillar": "DNA"}) and sc.spec_for({"type": f, "pillar": "DNA"}).declares("audience"))
               for f in PUBLISHABLE}
        not_req = all("audience" not in sc.spec_for({"type": f, "pillar": "DNA"}).required for f in PUBLISHABLE)
        others = [f for f in ("client", "decision", "task") if sc.spec_for({"type": f, "cb": f}) and sc.spec_for({"type": f, "cb": f}).declares("audience")]
    check("A6 `audience` is optional on every publishable family, read by the shipped schema parser",
          all(got.values()) and not_req, str(got))
    check("A6 and on no other family", not others, str(others))
    cb = text(CB)
    six_a = cb.find("   **6a. My Requests (only in a company).**")
    six_b = cb.index("   **6b. Table Registry")
    seven = cb.index("7. Sweep `cb:` state")
    block = cb[six_a:six_b]
    check("A6 the command base reads my Requests at the morning open, step 6a, directly above 6b (so the 6b retrofit still lands above step 7)",
          0 < six_a < six_b < seven and cb.count("<!-- requests-read-rev: 1 -->") == 1 and "<!-- requests-read-rev: 1 -->" in block
          and "requests --state \"<registry_state>\" --mine --json" in block and "exit `5`" in block
          and "only on {{YOUR_NAME}}'s word" in block and "nothing it reads is written into the vault" in block, "")
    check("A6 Step O11 installs exactly that paragraph into an older command base, by its marker",
          "<!-- requests-read-rev: 1 -->" in section(go, "### Step O11", "### Step 7.9 G")
          and "Change nothing else in his skill" in go, "")
    guide = text(GUIDE)
    check("A6 the student guide no longer sends changes to a Contribution Space",
          "Contribution Space" not in guide and "提知识 CR" in guide, "")

    roster_src = text(ROSTER)
    check("A7 roster.py: the closed list is six kinds, with the Auditor",
          "closed list of six kinds is Pipe · Watcher ·" in roster_src and "Remote Port · Auditor" in roster_src
          and "closed list of five kinds" not in roster_src, "")
    df = text(DATAFLOW)
    check("A7 data-flow.md: six kinds, and a step names its Gate bot as `Gate bot @ <its name>`",
          "The six kinds are a closed list" in df and "`Gate bot @ <its name>`" in df and "five kinds" not in df, "")
    bm = text(BUILT_MD)
    check("A7 built-state.md documents a Gate bot's chat, menu and views, the match by name, and staff",
          all(k in bm for k in ("`machines[].chat`", "`machines[].menu`", "`machines[].views`", "`machines[].name`",
                                "`staff`", "Never the first Gate bot in the file")), "")

    files = [GO, SETUP, ST6, DOCTRINE, CB, GUIDE, DATAFLOW, BUILT_MD]
    long_lines, dashes = [], []
    for f in files + [ROSTER, ORG, Path(__file__)]:
        for i, line in enumerate(text(f).split("\n"), 1):
            if len(line) >= 2000 and not (f == DOCTRINE and line.startswith("- **Decision = a call that still stands.**")):
                long_lines.append("%s:%d" % (f.name, i))
    for f in (GO,):
        t = text(f)
        if "—" in t or " -- " in t or re.search(r"\w \- \w", t):
            dashes.append(f.name)
    for f, marks in ((ST6, ("Step O8", "Step O9")), (SETUP, ("a second person joins",)), (CB, ("6a. My Requests",)),
                     (BUILT_MD, ("machines[].menu",)), (DATAFLOW, ("Gate bot @",))):
        t = text(f)
        for m in marks:
            line = next(l for l in t.split("\n") if m in l)
            if "—" in line or " -- " in line or re.search(r"\w \- \w", line):
                dashes.append("%s (%s)" % (f.name, m))
    check("A8 every line this step wrote is under 2000 characters (the doctrine's older Decision line, which predates this step, excepted)", not long_lines, str(long_lines))
    check("A8 no em dash, double dash or spaced hyphen in the prose this step wrote", not dashes, str(dashes))


# [part B]

class Fx:
    def __init__(self, tmp):
        self.tmp = tmp
        self.env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"))
        for k in list(self.env):
            if k.startswith("FAKE_") and k != "FAKE_LARK_STATE":
                self.env.pop(k)
        self.state = os.path.join(tmp, "registry-state.json")

    def run(self, script, *args, **env):
        e = dict(self.env, **env)
        proc = subprocess.run([sys.executable, str(script), "--lark-bin", str(FAKE)] + list(args),
                              capture_output=True, text=True, env=e)
        return proc.returncode, proc.stdout + proc.stderr

    def reg(self, *a, **e):
        return self.run(REGISTRY, *a, **e)

    def org(self, *a, **e):
        return self.run(ORG, *a, **e)

    def fake(self, *args):
        proc = subprocess.run([sys.executable, str(FAKE)] + list(args), capture_output=True, text=True, env=self.env)
        return json.loads(proc.stdout or "{}")

    def lark(self):
        return json.loads(Path(self.env["FAKE_LARK_STATE"]).read_text())

    def st(self):
        return json.loads(Path(self.state).read_text())


def solo(fx):
    """What Stations 5 and 6 leave in a company of one: the registry and the
    Data Hub, a Source table with no approval (solo asks none) and a Mirror."""
    code, out = fx.reg("create", "--company", "ZZ Co", "--state", fx.state)
    assert code == 0, out
    hub = fx.st()["data_hub_base"]["token"]
    ids = {}
    for name, cols in (("Orders", [("Customer", "text"), ("Amount", "number")]), ("Stock", [("Item", "text")])):
        d = fx.fake("base", "+table-create", "--base-token", hub, "--name", name,
                    "--fields", json.dumps([{"name": n, "type": t} for n, t in cols]))
        ids[name] = d["data"]["table"]["id"]
    fx.reg("stamp-source-table", "--state", fx.state, "--table-id", ids["Orders"])
    fx.reg("stamp-mirror-table", "--state", fx.state, "--table-id", ids["Stock"])
    for args in (("--table-id", ids["Orders"], "--role", "Source"),
                 ("--table-id", ids["Stock"], "--role", "Mirror", "--source-system", "ZZ Shop")):
        code, out = fx.reg("register-table", "--state", fx.state, *args)
        assert code == 0, out
    return ids


def part_b():
    with tempfile.TemporaryDirectory() as tmp:
        fx = Fx(tmp)
        ids = solo(fx)
        code, out = fx.reg("check", "--state", fx.state)
        check("B1 the solo registry reads clean before anything is added", code == 0, out[-300:])
        # Step O2
        rcs = [fx.reg("add-registry", k, "--state", fx.state)[0] for k in ("brain", "staff", "machine")]
        code, out = fx.reg("check", "--state", fx.state)
        check("B1 Step O2: the Brain Registry, the Staff Roster and the Machine Registry are added; check PASS",
              rcs == [0, 0, 0] and code == 0 and {"brain", "staff", "machine"} <= set(fx.st()["tables"]), out[-300:])
        # Step O3
        code, out = fx.org("add-operations", "--state", fx.state)
        code2, out2 = fx.reg("check", "--state", fx.state)
        check("B1 Step O3: the Operations Base, its three tables (Sharing Sweeps since step 23 round 4, R14), read back; "
              "check PASS over four Bases",
              code == 0 and code2 == 0 and fx.st().get("operations_base") and set(fx.st().get("operations_tables", {})) == {"requests", "health", "sweeps"},
              out[-300:] + out2[-300:])
        # Step O4
        code, out = fx.org("people-add", "--state", fx.state, "--person", "me", "--name", "Tan", "--role", "Chief")
        reg_tok = fx.st()["registry_base"]["token"]
        roster_tbl = fx.st()["tables"]["staff"]
        rows = list(fx.lark()["bases"][reg_tok]["tables"][roster_tbl]["records"].values())
        check("B1 Step O4: the Chief is on the Staff Roster as Chief and, by default, Super Admin (S0)",
              code == 0 and len(rows) == 1 and rows[0].get("Super Admin") is True and "Super Admin" in out, out[-300:])
        code, out = fx.org("people-add", "--state", fx.state, "--person", "ou_mei", "--name", "Mei", "--role", "Staff")
        check("B1 Step O4: a staff member is added by open_id, and told the role step that waits for Step O9",
              code == 0 and "Chief's step in Lark" in out and "'Staff'" in out, out[-300:])
        code, out = fx.reg("check", "--state", fx.state)
        check("B1 check reads the roster clean: one live Super Admin", code == 0, out[-300:])

        # Step O6 and O7: the subtree share needs the group first
        root = "https://zz.larksuite.com/wiki/WikiRootTokenABCDEFGHIJ1234"
        code, out = fx.org("share-subtree", "--state", fx.state, "--root", root)
        check("B2 share-subtree before the management group is recorded: refused, names the groups verb",
              code == 2 and "REFUSED" in out and "groups" in out and not fx.lark().get("wiki_members"), out[-300:])
        code, out = fx.org("groups", "--state", fx.state, "--management-group", "管理层")
        check("B2 groups refuses anything but an oc_ chat ID", code == 2 and "oc_" in out, out[-200:])
        code, out = fx.org("groups", "--state", fx.state, "--management-group", "oc_mgmt1", "--help-group", "oc_help1")
        check("B2 Step O6: both groups recorded in the state file",
              code == 0 and fx.st().get("management_group") == "oc_mgmt1" and fx.st().get("help_group") == "oc_help1", out[-200:])
        code, out = fx.org("share-subtree", "--state", fx.state, "--root", "not a wiki link")
        check("B2 share-subtree refuses a root that is not a wiki URL or node token", code == 2 and "REFUSED" in out, out[-200:])
        code, out = fx.org("share-subtree", "--state", fx.state, "--root", root, FAKE_WIKI_SHARE_EDIT="1")
        check("B2 a share that reads back as edit fails, and nothing is recorded",
              code == 1 and "FAIL" in out and not fx.st().get("management_shared"), out[-300:])
        code, out = fx.org("share-subtree", "--state", fx.state, "--root", root, FAKE_WIKI_NO_READBACK="1")
        check("B2 a share that does not read back fails, and nothing is recorded",
              code == 1 and "did not read back" in out and not fx.st().get("management_shared"), out[-300:])
        code, out = fx.org("share-subtree", "--state", fx.state, "--root", root)
        mem = fx.lark().get("wiki_members", {}).get("WikiRootTokenABCDEFGHIJ1234", {}).get("oc_mgmt1", {})
        check("B2 Step O7: the Chief's subtree root is shared with the management group, can view, container, read back",
              code == 0 and "SHARED" in out and mem.get("perm") == "view" and mem.get("perm_type") == "container"
              and mem.get("member_type") == "openchat" and fx.st().get("management_shared") == ["WikiRootTokenABCDEFGHIJ1234"], out[-300:])
        code, out = fx.org("share-subtree", "--state", fx.state, "--root", root)
        check("B2 running it again changes nothing and records the root once", code == 0 and fx.st().get("management_shared") == ["WikiRootTokenABCDEFGHIJ1234"], out[-200:])

        # Step O7 item 5
        code, out = fx.org("brain-add", "--state", fx.state, "--brain", "Tan", "--person", "me", "--role", "Chief",
                           "--subtree-root", root, "--person-app", "cli_test0000abcd")
        check("B3 Step O7: the Chief's brain is in the Brain Registry with its subtree root and its own App ID",
              code == 0 and "Brain Registry" in out, out[-300:])
        # Step O8: approvals, G
        code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Orders"], "--role", "Source",
                           "--data-owner", "me", "--approval", "changes Amount", "--approver", "me", "--overdue-hours", "24")
        check("B3 Step O8: an Approval without a stand-in is refused (G): no gate opens without both", code != 0, out[-300:])
        code, out = fx.reg("register-table", "--state", fx.state, "--table-id", ids["Orders"], "--role", "Source",
                           "--data-owner", "me", "--approval", "changes Amount", "--approver", "me",
                           "--backup-approver", "me", "--overdue-hours", "24")
        code2, out2 = fx.reg("check", "--state", fx.state)
        check("B3 Step O8: with both approvers (me twice: no stand-in) the same row is updated; check PASS",
              code == 0 and code2 == 0, out[-200:] + out2[-200:])

        # Step O9
        rules = os.path.join(tmp, "roles.json")
        code, out = fx.org("staff-roles", "--state", fx.state, "--out", rules)
        dry = json.loads(Path(rules).read_text()) if os.path.exists(rules) else {}
        check("B4 Step O9: the dry run derives the roles and writes them beside the state file, touching nothing in Lark",
              code == 0 and dry and not any(b.get("roles") for b in fx.lark()["bases"].values()), out[-300:])
        code, out = fx.org("staff-roles", "--state", fx.state, "--apply", FAKE_FREE_PLAN="1")
        check("B4 Step O9: on the free plan --apply cannot turn advanced permissions on, and says so", code != 0, out[-300:])
        code, out = fx.org("staff-roles", "--state", fx.state, "--apply")
        check("B4 Step O9: on Pro --apply makes both roles and reads them back",
              code == 0 and "nobody but the Chief has full access" in out, out[-300:])

        # Step O11
        code, out = fx.org("requests", "--state", fx.state, "--mine")
        check("B5 Step O11: requests --mine reads (an empty list is fine)", code == 0, out[-200:])
        bsp = os.path.join(tmp, "built-state.json")
        code, out = fx.reg("built-state", "--state", fx.state, "--out", bsp)
        bs = json.loads(Path(bsp).read_text()) if os.path.exists(bsp) else {}
        staff = bs.get("staff")
        raw = Path(bsp).read_text() if os.path.exists(bsp) else ""
        check("B5 built-state carries the Staff Roster's names and roles, the Super Admin marked",
              code == 0 and staff == [{"name": "Tan", "role": "Chief", "super_admin": True},
                                      {"name": "Mei", "role": "Staff", "super_admin": False}], str(staff))
        check("B5 and never a Union ID or an open_id", "on_" not in raw and "ou_mei" not in raw, raw[:300])

        # Step 7.9 G: the roster
        vault = os.path.join(tmp, "vault")
        shutil.copytree(SOP_VAULT, vault)
        meta = os.path.join(vault, "99_Meta")
        os.makedirs(meta, exist_ok=True)
        Path(meta, "bootstrap-progress.md").write_text("---\ncompany_mode: organization\n---\n", encoding="utf-8")
        bs_org = dict(bs, staff=[{"name": "Tan", "role": "Chief", "super_admin": True},
                                 {"name": "Mei", "role": "Staff", "super_admin": False}])
        Path(bsp).write_text(json.dumps(bs_org, ensure_ascii=False))
        proc = subprocess.run([sys.executable, str(ROSTER), "--vault", vault, "--wing", WING, "--built-state", bsp,
                               "--date", "2026-11-19", "--stdout", "--no-restamp"], capture_output=True, text=True)
        page = proc.stdout
        check("B6 an organization's roster carries the Support bot's and the Auditor's cards, not built yet",
              "## The company's own machines (for whoever builds them)" in page and "### Support bot" in page
              and "### Auditor" in page and page.count("| Status | not built |") >= 2, page[-600:])
        check("B6 the Auditor's card keeps its rulings: a link, never the words; never a word into the wiki; Data Hub view only",
              "never the words" in page and "one word written into the wiki" in page and "the Data Hub `can view`" in page, "")
        check("B6 each person's role from the Staff Roster beside their permissions",
              "| Person | Role |" in page and "| Tan | Chief, Super Admin |" in page and "| Mei | Staff |" in page, page[-800:])
        bs_gate = dict(bs_org, machines=[
            {"kind": "Gate bot", "name": "Front desk gate", "installed": "2026-11-19", "grants": [],
             "chat": "oc_front1", "menu": ["answers", "creates", "reports"], "views": [{"table": "Order", "view": "Today"}]},
            {"kind": "Support bot", "name": "ZZ Support bot", "installed": "2026-11-19", "grants": []},
            {"kind": "Auditor", "name": "ZZ Auditor", "installed": "2026-11-19", "grants": [], "schedule": "every night at 2"}])
        Path(bsp).write_text(json.dumps(bs_gate, ensure_ascii=False))
        page2 = subprocess.run([sys.executable, str(ROSTER), "--vault", vault, "--wing", WING, "--built-state", bsp,
                                "--date", "2026-11-19", "--stdout", "--no-restamp"], capture_output=True, text=True).stdout
        check("B6 a Gate bot's card shows its group and which menu items are on (Q6)",
              "| Lives in the group | `oc_front1`" in page2 and "on: answer from the wiki with its source, add a record, report a problem" in page2
              and "| Saved views it shows | Order [Today] |" in page2, page2[-900:])
        check("B6 a built Support bot and Auditor read built, with the Auditor's schedule",
              "### ZZ Support bot" in page2 and "built (ZZ Support bot, installed 2026-11-19)" in page2
              and "| Runs | every night at 2 |" in page2, "")
        Path(meta, "bootstrap-progress.md").write_text("---\ncompany_mode: solo\n---\n", encoding="utf-8")
        bs_solo = {k: v for k, v in bs.items() if k != "staff"}
        bs_solo["machines"] = []
        Path(bsp).write_text(json.dumps(bs_solo, ensure_ascii=False))
        page3 = subprocess.run([sys.executable, str(ROSTER), "--vault", vault, "--wing", WING, "--built-state", bsp,
                                "--date", "2026-11-19", "--stdout", "--no-restamp"], capture_output=True, text=True).stdout
        check("B6 a solo vault's roster is unchanged: no company cards, no Role column, the old line",
              "The company's own machines" not in page3 and "| Person | Role |" not in page3
              and "Not counted above, because they come with the organization setup" in page3, page3[-500:])


def main():
    part_a()
    part_b()
    for name, _ in passes:
        print("PASS  %s" % name)
    for name, detail in failures:
        print("FAIL  %s\n      %s" % (name, detail[:600]))
    print("\n%d checks, %d passed, %d failed" % (len(passes) + len(failures), len(passes), len(failures)))
    print("Green means the station's text, its verbs and the roster hold their shape against a fake Lark. "
          "The live run in a Pro tenant (Plan Q5) is the only proof a Chief can follow it; this script is not that.")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
