#!/usr/bin/env python3
"""station5-accept.py: holds HCOS build steps 3 and 6 in place.

What it checks, all offline (no network, no Lark):

  A  setup's station order: six stations in two halves, `setup_complete:`
     flipped at Station 3 and nowhere else, Station 3's close naming Station 4
     once, the second-half closes keeping the three close disciplines, the
     resume rule for vaults built before Station 4, Station 6 a pointer only.
  B  Station 5's steps: lark-cli with the install pits, the admin check, the
     plan read with a Starter warning that never blocks, one solo or
     organization question, registry create then check then tables with an
     explicit --profile, the state file outside the vault and ~/Documents.
  C  scaffold-spec: the second half's progress keys in the shape block and the
     key roster, and the two new wiring checks above report-then-hand-over.
  D  SKILL.md router rule 2: the second-half case, silent unless asked.
  E  the vault CLAUDE.md template: the three kinds block under one fixed
     marker, whole after substitution.
  F  the command-base template: the Table Registry read at session start
     (marker, --profile, exit 5 silent) and the end-of-day backup pointing at
     the backup README, never composing the command itself.
  G  registry.py `tables` against the fake lark-cli: not connected (exit 5),
     an empty Table Registry, a table near the Starter row limit, the same
     table under Pro.
  H  the house-rule revision's product half: received pages in the doctrine
     template, note templates, CLAUDE template, command base, capture,
     guardian reference, and method-builder's received-page path.
  I  companion skills: the SOP Builder and base-schema-design named in step
     6.6 (the folder itself arrives with block C and is not checked here).
  M  the join branch (HCOS step 16, Plan C): Station 5 asks for a join
     ticket once; a joiner makes no app and no Base, types their own Secret,
     is not stopped as a non-admin, is organization without a question, reads
     the ticket instead of creating, never sets the time zone, and does not
     run Station 6; references/join-a-company.md (the Chief's half and the
     Lead's) names only real verbs and flags; and the whole path runs against
     the fake: the Chief's shares read back, the ticket, the Lead's read,
     check and time zone with a joiner's narrower login, a Request for a table.

Green means the text and the one new verb hold their shape. Whether a clean
session can actually walk Stations 4 and 5 is a clean session's question.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAY = ROOT / "my-second-brain"
SETUP = PAY / "modes" / "setup.md"
SPEC = PAY / "references" / "scaffold-spec.md"
SKILL = PAY / "SKILL.md"
CLAUDE_T = PAY / "templates" / "CLAUDE.template.md"
CB_T = PAY / "templates" / "command-base-SKILL.template.md"
DOCTRINE_T = PAY / "templates" / "structure-doctrine.template.md"
NOTES_T = PAY / "templates" / "note-templates.md"
CAPTURE = PAY / "modes" / "capture.md"
GUARD_REF = PAY / "skills" / "breakthrough-vault-guardian" / "references" / "what-each-rule-guards.md"
METHOD = PAY / "skills" / "breakthrough-method-builder" / "SKILL.md"
REGISTRY = PAY / "scripts" / "registry" / "registry.py"
FAKE = ROOT / "dev" / "fixtures" / "registry" / "fake-lark-cli.py"
ORG = PAY / "scripts" / "registry" / "org.py"
ORG_FAKE = ROOT / "dev" / "fixtures" / "org" / "fake-lark-cli.py"
JOIN = PAY / "references" / "join-a-company.md"
GO_ORG = PAY / "references" / "go-organization.md"
WIKISYNC = PAY / "scripts" / "wiki-sync" / "wikisync.py"

RESULTS = []


def check(name, cond, detail_ok="", detail_fail=""):
    RESULTS.append((name, bool(cond), detail_ok if cond else detail_fail))


def read(p):
    return p.read_text(encoding="utf-8")


def section(text, heading, level="## "):
    """Body of the heading that starts with `heading`, up to the next heading of the same level or higher."""
    lines = text.splitlines()
    out, on = [], False
    stops = ("## ",) if level == "## " else ("## ", "### ")
    for line in lines:
        if line.startswith(heading):
            on = True
            out.append(line)
            continue
        if on and line.startswith(stops):
            break
        if on:
            out.append(line)
    return "\n".join(out) if out else None


def quoted_close(text):
    return "\n".join(l[2:] for l in text.splitlines() if l.startswith("> "))


FORBIDDEN_CLOSE = re.compile(r"\b(later|at home|when you have time|next time|when you are ready)\b", re.I)


# ------------------------------------------------------------------ A

def part_a():
    s = read(SETUP)
    stations = re.findall(r"^## Station (\d): (.+)$", s, re.M)
    check("A1 six stations in order", [n for n, _ in stations] == list("123456"),
          "Stations 1 to 6", "found %s" % stations)
    steps = re.findall(r"^### (Step [0-9.]+(?: [A-Z])?)", s, re.M)
    check("A2 step labels unique", len(steps) == len(set(steps)), "%d labels" % len(steps),
          "duplicates: %s" % sorted(x for x in steps if steps.count(x) > 1))
    for lab in ("Step 9", "Step 7.9 D", "Step 8 D", "Step 10", "Step 10.5", "Step 10.7",
                "Step 10.9", "Step 7.9 E", "Step 8 E"):
        check("A3 second-half step %s" % lab, lab in steps, "present", "missing")
    flips = [m.start() for m in re.finditer(r"setup_complete: true", s)]
    s8c = section(s, "### Step 8 C", "### ")
    check("A4 setup_complete flips only at Step 8 C",
          len(flips) == 1 and s8c and "set `setup_complete: true`" in s8c,
          "one flip, in 8 C", "%d occurrences of `setup_complete: true`" % len(flips))
    close_c = quoted_close(s8c or "")
    # Station 3's close names Station 4 once (in its "What is left" line); the words that open the next
    # session ("continue setup") are in Step 8 C's part 5, not in a quoted line.
    check("A5 Station 3 close names Station 4 once, with the words that open it",
          close_c.count("Station 4") == 1 and "continue setup" in (s8c or ""),
          close_c.splitlines()[2] if close_c.count("\n") >= 2 else "", close_c)
    parts = ("A basic Business Profile", "Create-My-Jarvis", "What is left", "good place for a break",
             "Opening a new session")
    at = [(s8c or "").find(x) for x in parts]
    check("A6 Station 3 close runs its five parts in order and records profile_captured: basic and jarvis_offered: true",
          all(i >= 0 for i in at) and at == sorted(at) and "profile_captured: basic" in (s8c or "")
          and "jarvis_offered: true" in (s8c or ""), "", "positions %s" % at)
    for lab, n, nxt in (("8 D", 4, "Station 5"), ("8 E", 5, "Station 6")):
        sec = section(s, "### Step %s" % lab, "### ") or ""
        q = quoted_close(sec)
        check("A7 Step %s writes setup_station: %d" % (lab, n), "setup_station: %d" % n in sec)
        check("A8 Step %s close names %s once and asks Continue now?" % (lab, nxt),
              q.count(nxt) == 1 and q.rstrip().endswith("Continue now?"), "", q)
        bad = FORBIDDEN_CLOSE.findall(q)
        check("A9 Step %s close says nothing that points past now" % lab, not bad, "", bad)
        nums = re.findall(r"`<([A-Za-z])>`", q)
        check("A10 Step %s close speaks only recorded counts" % lab,
              all(("`<%s>`" % n_) in sec.split("> ")[-1] or "recorded" in sec for n_ in nums)
              and "not a fresh count" in sec, "", sec[-300:])
    check("A11 the no-answer line covers 8 D and 8 E",
          "Step 8 A, Step 8 B, Step 8 D or Step 8 E" in s)
    check("A12 the resume rule for vaults built before Station 4",
          "A vault built before Station 4 existed has none" in s
          and "append a `- [ ]` line for each heading that has no line yet" in s)
    check("A13 the second half is never raised on its own",
          "The product never raises the second half on its own" in s)
    st6 = section(s, "## Station 6") or ""
    check("A14 Station 6 is a pointer to references/station-6.md, no steps of its own here",
          "references/station-6.md" in st6 and not re.search(r"^### ", st6, re.M))
    check("A15 Station 4 runs the SOP Builder and no interview of its own",
          "breakthrough-sop-builder" in (section(s, "### Step 9", "### ") or "")
          and "Setup runs no interview of its own here" in s)
    step9 = section(s, "### Step 9", "### ") or ""
    check("A16 Step 9 records first_sop and first_sop_check from one checker run with --final",
          "`first_sop:`" in step9 and "`first_sop_check:`" in step9 and "--final" in step9)


# ------------------------------------------------------------------ B

def part_b():
    s = read(SETUP)
    st5 = section(s, "## Station 5") or ""
    s10 = section(s, "### Step 10:", "### ") or ""
    check("B1 pit 1: --brand lark on config init", "config init --new --brand lark" in s10)
    check("B2 pit 2: admin approves, then log in once more",
          "wait for the company's Lark admin to approve" in s10 and "once more" in s10)
    check("B3 install only on an explicit yes", "install only on an explicit yes" in s10)
    check("B4 lark_profile and lark_bin recorded", "`lark_profile:`" in s10 and "`lark_bin:`" in s10)
    three = ("im:message.p2p_msg:get_as_user", "im:message.group_msg:get_as_user", "im:message.reactions:read")
    check("B4b the login carries the three read scopes, said with their cost, proven by auth check (Plan U39 (6))",
          all(x in s10 for x in three) and "scopes --for chief" in s10 and "needs no second login" in s10
          and "lark-cli auth check --profile <name> --json --scope" in s10 and "\"ok\": true" in s10 and "can read the owner's chats" in s10
          and "lists only a handful of scopes" in s10)
    s105 = section(s, "### Step 10.5", "### ") or ""
    check("B5 admin confirmed, and a non-admin stops the station",
          "Admin Console" in s105 and "stop the station here" in s105)
    check("B6 Starter warns and never blocks",
          "never blocks" in s105 and "10,000" in s105 and "Carrying on" in s105)
    check("B7 lark_admin and lark_plan recorded", "`lark_admin:`" in s105 and "`lark_plan:`" in s105)
    s107 = section(s, "### Step 10.7", "### ") or ""
    check("B8 solo or organization is one question",
          s107.count("**One question**") == 1 and "`company_mode:`" in s107)
    s109 = section(s, "### Step 10.9", "### ") or ""
    order = [s109.find(" create --company"), s109.find("`check --state"), s109.find("tables --state")]
    check("B9 registry create, then check, then tables", -1 not in order and order == sorted(order),
          "in order", "positions %s" % order)
    calls = re.findall(r"registry\.py\"[^`]*", st5)
    check("B10 every registry.py call in Station 5 carries --profile",
          calls and all("--profile" in c for c in calls), "%d calls" % len(calls), calls)
    check("B11 state file outside the vault and ~/Documents",
          "~/.my-second-brain/registry-state-<business_tag>.json" in s109
          and "outside `~/Documents`" in s109)
    check("B12 said back and a yes before anything is made in Lark",
          "Say it back and wait for a yes" in s109)
    check("B13 never says built before the check passes",
          "never say the Bases are built until the check below passes" in s109)
    check("B14 registry_check recorded from the runs", "`registry_check:`" in s109)


# ------------------------------------------------------------------ C

NEW_KEYS = ["first_sop", "first_sop_check", "lark_profile", "lark_bin", "lark_admin",
            "lark_plan", "company_mode", "registry_state", "registry_check", "lark_time_zone"]


def part_c():
    s = read(SPEC)
    block = s[s.index("`bootstrap-progress.md`. **Shape**"):]
    block = block[block.index("```markdown"):block.index("```", block.index("```markdown") + 3)]
    for k in NEW_KEYS:
        check("C1 shape block carries %s:" % k, re.search(r"^%s: " % k, block, re.M))
        check("C2 key roster explains %s:" % k, ("`%s:`" % k) in s.split("**What each key is for.**")[1])
    pos = {n: s.find("**`%s`.**" % n) for n in ("first-sop-filed", "registry-reads-back", "report-then-hand-over")}
    check("C3 new checks exist, above report-then-hand-over",
          -1 not in pos.values() and pos["first-sop-filed"] < pos["report-then-hand-over"]
          and pos["registry-reads-back"] < pos["report-then-hand-over"], "", pos)
    check("C4 first-sop-filed labelled Station 4, registry-reads-back Station 5",
          "**`first-sop-filed`.** **Station 4" in s and "**`registry-reads-back`.** **Station 5" in s)
    check("C5 progress-keys-match-spec: setup_complete true is healthy in the second half",
          "at the second half's closes" in s)


# ------------------------------------------------------------------ D

def part_d():
    s = read(SKILL)
    rule2 = s[s.index("2. **Setup state"):s.index("3. **Vault exists**")]
    check("D1 rule 2 has the second-half case",
          "`setup_complete: true` with `setup_station:` at 3, 4 or 5" in rule2
          and "\"Station 4\"" in rule2 and "\"Station 6\"" in rule2)
    check("D2 rule 2 stays silent about the second half unless asked",
          "never raises the second half on its own" in rule2)
    check("D3 rule 2 says when setup is finished", "`setup_station:` at 6" in rule2)


# ------------------------------------------------------------------ E

def part_e():
    t = read(CLAUDE_T)
    check("E1 three-kinds marker appears exactly once", t.count("<!-- three-kinds-rev: 1 -->") == 1)
    sec = section(t, "## Three kinds of action wait for a yes") or ""
    check("E2 the marker sits inside its own section", "<!-- three-kinds-rev: 1 -->" in sec)
    for kind in ("**Money**", "**Outward**", "**Written into an outside system**"):
        check("E3 the section names %s" % kind, kind in sec)
    check("E4 says back, waits, one yes per action, holds when prompts are skipped",
          "Saying it back means" in sec and "covers that one action" in sec
          and "skips permission prompts" in sec)
    check("E5 other writes go straight", "done straight away" in sec)
    check("E6 honest that it is a rule, not a lock", "not a lock" in sec)
    filled = t
    for k, v in {"{{YOUR_NAME}}": "Mei", "{{BUSINESS}}": "Acme", "{{BUSINESS_NAME}}": "Acme",
                 "{{SLUG}}": "acme", "{{DATE}}": "2026-11-13"}.items():
        filled = filled.replace(k, v)
    fsec = section(filled, "## Three kinds of action wait for a yes") or ""
    check("E7 after substitution: no {{ and no angle-bracket slot in the section",
          "{{" not in filled and not re.search(r"<[A-Z][a-z]+>", fsec))


# ------------------------------------------------------------------ F

def part_f():
    t = read(CB_T)
    start = t.split("## Session start")[1].split("## Mode router")[0]
    check("F1 registry-read marker once, inside session start",
          t.count("<!-- registry-read-rev: 1 -->") == 1 and "<!-- registry-read-rev: 1 -->" in start)
    check("F2 the read uses `tables` with --profile and the recorded plan",
          "tables --state" in start and "--profile <lark_profile>" in start and "--plan <lark_plan>" in start)
    check("F3 not connected and exit 5 are silent; other exits one line",
          "skip silently" in start and "Exit `5`" in start and "Any other exit: one line" in start)
    check("F4 never written into the vault", "never written into the vault" in start)
    router = t.split("## Mode router")[1].split("## Command Base protocol")[0]
    check("F5 compile runs the end-of-day backup after the note", "End-of-day backup" in router)
    eod = section(t, "## End-of-day backup") or ""
    check("F6 eod-backup marker once, in its section",
          t.count("<!-- eod-backup-rev: 1 -->") == 1 and "<!-- eod-backup-rev: 1 -->" in eod)
    check("F7b end-of-day backup waits for Station 6 (setup_station: 6), so a configure-less exit 2 never reads as a failure",
          "`setup_station: 6`" in eod and "skip silently" in eod)
    check("F7c exit 0 is spoken word for word, never upgraded to backed up",
          "word for word" in eod and "only a line that says backed up" in eod)
    check("F7 the command comes from scripts/backup/README.md, never composed",
          "scripts/backup/README.md" in eod and "Never compose the command" in eod
          and "python3" not in eod)
    check("F8 only once Lark is connected; never says backed up on a non-zero exit",
          "`registry_state:`" in eod and "non-zero exit" in eod)
    heads = re.findall(r"^## .+$", t, re.M)
    i = heads.index("## End-of-day reconcile")
    check("F9 reconcile still directly above Core rules (its retrofit relies on it)",
          heads[i + 1] == "## Core rules", "", heads)


# ------------------------------------------------------------------ G

def run_reg(args, env):
    p = subprocess.run([sys.executable, str(REGISTRY), "--lark-bin", str(FAKE)] + args,
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def part_g():
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, FAKE_LARK_STATE=os.path.join(d, "fake.json"))
        state = os.path.join(d, "registry-state.json")
        rc, out = run_reg(["tables", "--state", state], env)
        check("G1 no state file: exit 5, says not connected", rc == 5 and "NOT CONNECTED" in out,
              "", "exit %d: %s" % (rc, out[:200]))
        rc, out = run_reg(["create", "--company", "Station Five Co", "--state", state], env)
        check("G2 fake create succeeds", rc == 0, "", out[-300:])
        rc, out = run_reg(["tables", "--state", state, "--plan", "starter", "--json"], env)
        data = json.loads(out) if rc == 0 else {}
        check("G3 empty Table Registry: exit 0, no tables", rc == 0 and data.get("tables") == [],
              "", out[:300])
        st = json.loads(Path(state).read_text())
        upsert = [sys.executable, str(FAKE), "base", "+record-upsert", "--base-token",
                  st["registry_base"]["token"], "--table-id", st["tables"]["table"], "--json",
                  json.dumps({"Table": "Orders", "Role": "Source", "Row count": 1900, "Backup": True})]
        subprocess.run(upsert, capture_output=True, text=True, env=env)
        rc, out = run_reg(["tables", "--state", state, "--plan", "starter", "--json"], env)
        data = json.loads(out) if rc == 0 else {}
        check("G4 1,900 rows on Starter is near the limit",
              rc == 0 and data.get("near_limit") == ["Orders"] and data.get("row_limit") == 2000,
              "", out[:300])
        rc, out = run_reg(["tables", "--state", state, "--plan", "pro", "--json"], env)
        data = json.loads(out) if rc == 0 else {}
        check("G5 the same table on Pro is not", rc == 0 and data.get("near_limit") == [],
              "", out[:300])
        rc, out = run_reg(["tables", "--state", state, "--json"], env)
        data = json.loads(out) if rc == 0 else {}
        check("G6 no plan given counts as Starter", rc == 0 and data.get("row_limit") == 2000, "", out[:300])
        bad = os.path.join(d, "half.json")
        Path(bad).write_text(json.dumps({"company": "X", "complete": False}))
        rc, out = run_reg(["tables", "--state", bad], env)
        check("G7 a half-built registry refuses with exit 2 and no traceback",
              rc == 2 and "Traceback" not in out, "", out[:300])


# ------------------------------------------------------------------ J

def part_j():
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, FAKE_LARK_STATE=os.path.join(d, "fake.json"))
        state = os.path.join(d, "registry-state.json")
        rc, out = run_reg(["time-zone", "--state", state, "--set", "Asia/Kuala_Lumpur"], env)
        check("J1 no state file: exit 2, no traceback", rc == 2 and "Traceback" not in out, "", out[:200])
        rc, out = run_reg(["create", "--company", "Zone Co", "--state", state], env)
        check("J2 fake create succeeds", rc == 0, "", out[-300:])
        rc, out = run_reg(["time-zone", "--state", state], env)
        check("J3 a new Base reads back no zone, said as UTC", rc == 0 and out.count("reads it as UTC") == 2,
              "", out[:300])
        rc, out = run_reg(["time-zone", "--state", state, "--set", "Asia/Kuala_Lump"], env)
        check("J4 a misspelt zone stops with exit 2 before any Lark write",
              rc == 2 and "not a time zone name" in out, "", out[:300])
        rc, out = run_reg(["time-zone", "--state", state, "--set", "Asia/Kuala_Lumpur"], env)
        check("J5 set: both Bases read back the zone, exit 0",
              rc == 0 and "TIME ZONE: both Bases read back Asia/Kuala_Lumpur" in out, "", out[:300])
        rc2, out2 = run_reg(["time-zone", "--state", state, "--set", "Asia/Kuala_Lumpur"], env)
        check("J6 running it again changes nothing and still passes", rc2 == 0, "", out2[:300])
        rc, out = run_reg(["time-zone", "--state", state, "--set", "Asia/Singapore"],
                          dict(env, FAKE_IGNORE_TIME_ZONE="1"))
        check("J7 Lark says ok but the zone does not change: exit 1, never a pass",
              rc == 1 and "TIME ZONE:" not in out and "FAIL" in out, "", out[:300])
        rc, out = run_reg(["time-zone", "--state", state, "--set", "Asia/Singapore"],
                          dict(env, FAKE_REFUSE_TIME_ZONE="1"))
        check("J8 lark-cli refuses the change: exit 3 with a Next line", rc == 3 and "Next:" in out,
              "", out[:300])
    s = read(SETUP)
    st5 = section(s, "### Step 10.9", "### ") or ""
    check("J9 Step 10.9 sets the zone right after create, from the machine, said back",
          "time-zone --state" in st5 and "--set" in st5 and "/etc/localtime" in st5
          and "lark_time_zone:" in st5)
    check("J10 Step 10.9 gives the owner the click in plain words when lark-cli refuses",
          "exit 3" in st5 and "Time zone" in st5)
    spec = read(SPEC)
    check("J11 scaffold-spec carries lark_time_zone", "lark_time_zone:" in spec)


# ------------------------------------------------------------------ K

COMPILE_CLAUSE = "; then run the End-of-day backup section (at the end of this skill)"


def _cut_section(text, marker):
    """The span rule 13 names for a ## section: heading above the marker to the next ## line."""
    i = text.index(marker)
    start = text.rindex("\n## ", 0, i) + 1
    nxt = text.find("\n## ", i)
    end = len(text) if nxt == -1 else nxt + 1
    return start, end


def _cut_6b(text):
    start = text.index("\n   **6b.") + 1
    m = text.index("<!-- registry-read-rev:", start)
    end = text.index("\n", text.index("\n", m) + 1) + 1
    return start, end


def part_k():
    sk = read(SKILL)
    r13 = sk[sk.index("13. **Retrofit the second-half blocks"):sk.index("\n## Voice")]
    check("K1 SKILL.md rule 13 checks all three markers",
          all(m in r13 for m in ("three-kinds-rev:", "registry-read-rev:", "eod-backup-rev:")))
    check("K2 rule 13: said back together, one yes, never edits before it",
          "all in one message, and wait for one yes" in r13 and "Never edit before the yes" in r13)
    check("K3 rule 13: both command-base locations and verify through the installed path",
          "both locations, exactly as step 6 lists them" in r13 and "through the installed path" in r13)
    check("K4 rule 13: the compile clause goes to the END of the row, the row kept as found",
          COMPILE_CLAUSE in r13 and "END of the row" in r13 and "exactly as found" in r13)
    check("K5 rule 13: a gone landmark is an honest stop for that block only",
          "honest stop for that block" in r13 and "the other blocks still land" in r13)
    st = read(SETUP)
    entry = st[st.index("**Entering the second half on an older vault.**"):st.index("**Resuming inside the second half.**")]
    check("K6 setup runs rule 13 before any second-half station does anything",
          "rule 13" in entry and "Before Station 4, 5 or 6 does anything" in entry
          and st.index("**Entering the second half") < st.index("## Station 4"))
    check("K7 rule 2's trigger list stays the way in (continue setup opens the second half)",
          "continue setup" in sk)

    # Round trip: strip the blocks the way a pre-v5 vault lacks them, then add them back
    # exactly where rule 13's landmarks say. The result must equal the template.
    ct = read(CLAUDE_T)
    a, b = _cut_section(ct, "<!-- three-kinds-rev:")
    block, old = ct[a:b], ct[:a] + ct[b:]
    check("K8 pre-v5 CLAUDE.md shape has no marker and keeps ## Shared language",
          "three-kinds-rev" not in old and "\n## Shared language" in old)
    at = old.index("## Shared language")
    check("K9 (a) re-added directly above ## Shared language gives the template back",
          old[:at] + block + old[at:] == ct)
    cb = read(CB_T)
    # Step 6c (session-open-rev) is retrofitted on its own (go-organization O11, join J2),
    # never by rule 13, so the round trip runs on the template with that block taken out.
    if "\n   **6c." in cb:
        c0 = cb.index("\n   **6c.")
        c1 = cb.index("\n", cb.index("\n", cb.index("<!-- session-open-rev:", c0)) + 1)
        cb = cb[:c0] + cb[c1 + 1:]
    a6, b6 = _cut_6b(cb)
    six_b, no6b = cb[a6:b6], cb[:a6] + cb[b6:]
    ae, be = _cut_section(no6b, "<!-- eod-backup-rev:")
    eodsec = no6b[ae:be]
    check("K10 the end-of-day backup section is the last section of the template",
          be == len(no6b))
    old_cb = no6b[:ae].replace(COMPILE_CLAUSE, "")
    check("K11 pre-v5 command base has neither marker nor the compile clause",
          "registry-read-rev" not in old_cb and "eod-backup-rev" not in old_cb
          and COMPILE_CLAUSE not in old_cb)
    seven = old_cb.index("\n7. Sweep `cb:` state") + 1
    rebuilt = old_cb[:seven] + six_b + old_cb[seven:]
    row_start = rebuilt.index('| "compile"')
    row_end = rebuilt.index(" |\n", row_start)
    rebuilt = rebuilt[:row_end] + COMPILE_CLAUSE + rebuilt[row_end:]
    rebuilt = rebuilt + eodsec if rebuilt.endswith("\n") else rebuilt + "\n" + eodsec
    check("K12 (b) above step 7 + (c) at the end + the clause at the row's end gives the template back",
          rebuilt == cb, "", "first difference at %d" % next(
              (i for i, (x, y) in enumerate(zip(rebuilt, cb)) if x != y), min(len(rebuilt), len(cb))))
    owner_row = old_cb.replace('| "compile"', '| "compile"', 1)
    r0 = owner_row.index('| "compile"'); r1 = owner_row.index(" |\n", r0)
    owner_row = owner_row[:r1] + "; then text Mum the day's total" + owner_row[r1:]
    r1 = owner_row.index(" |\n", owner_row.index('| "compile"'))
    after = owner_row[:r1] + COMPILE_CLAUSE + owner_row[r1:]
    check("K13 an owner's own step on the compile row survives the clause",
          "then text Mum the day's total; then run the End-of-day backup section" in after)


# ------------------------------------------------------------------ L

def part_l():
    cb = read(CB_T)
    six = cb[cb.index("   **6b."):cb.index("<!-- registry-read-rev:")]
    bk = six[six.index("**Then the backup's last run"):]
    st = read(SETUP)
    check("L0 a non-admin stop names the reason and says to ask the admin (ruling 3)",
          "you are not the admin, so this station stops here. Ask your Lark admin" in st)
    check("L1 6b reads the backup's last run only at setup_station: 6",
          "only once `setup_station: 6` is also set" in bk)
    check("L2 the status command comes from the backup README, never composed or read raw",
          "`status` verb" in bk and "scripts/backup/README.md" in bk and "Never compose the command" in bk
          and "never open `last-run.json` yourself" in bk)
    check("L3 a failed last run: one line with its Next command",
          "Exit `1`" in bk and "Next:" in bk and "To fix it, run" in bk)
    check("L4 good, not set up or no python: silent",
          "`0`, the last run was good" in bk and "`2`, nothing has run yet" in bk
          and "say nothing about the backup" in bk)
    readme = PAY / "scripts" / "backup" / "README.md"
    if readme.exists():
        r = readme.read_text()
        check("L5 the backup README carries the status command 6b points at (merged tree)",
              "backup.py status --state <registry_state>" in r and "last-run.json" in r)
    else:
        check("L5 backup README not in this tree (block B's), checked after the merge", True)


# ------------------------------------------------------------------ H

def part_h():
    d = read(DOCTRINE_T)
    check("H1 law 4 is page by page, earned or received",
          "holds only what its owner approved, page by page" in d and "**received**" in d
          and "never \"accept all\"" in d)
    for fam in ("method", "playbook", "lesson"):
        m = re.search(r"^    %s:\s+\{.*?\}" % fam, d, re.M | re.S)
        check("H2 §8 %s takes received_from" % fam, m and "received_from" in m.group(0))
    check("H3 a received Lesson only from a predecessor; a book's summary is a resource",
          "A Lesson can be received only from a predecessor at handover" in d
          and "A summary of a book is a resource" in d)
    check("H4 a received page arrives false", "A received page arrives `false`" in d)
    check("H5 no old wording left anywhere in the payload",
          not any("never captured" in read(p) for p in PAY.rglob("*.md")))
    n = read(NOTES_T)
    check("H6 note templates teach received_from in comments only",
          n.count("received_from:") >= 3
          and not re.search(r"^received_from:", n, re.M))
    check("H7 CLAUDE template carries the new rule", "or received (from a predecessor at handover" in read(CLAUDE_T))
    check("H8 command base rule 6 updated", "holds only what {{YOUR_NAME}} approved, page by page" in read(CB_T))
    check("H9 capture parks a received page in the Inbox", "parked in `00_Inbox/`" in read(CAPTURE))
    g = read(GUARD_REF)
    check("H10 guardian reference lists received_from on all three families",
          g.count("received_from]") >= 3 and "| `received_from`" in g)
    m = read(METHOD)
    sec = section(m, "## Writing a received page in") or ""
    check("H11 method-builder has the received-page path",
          bool(sec) and "one page per yes" in m and "`received_from:`" in sec
          and "`confirmed_by_owner: false`" in sec and "Never on your own initiative" in sec)
    try:
        import yaml
        desc = yaml.safe_load(m.split("---")[1])["description"]
        check("H12 method-builder description within 1024 characters", len(desc) <= 1024,
              "%d chars" % len(desc), "%d chars" % len(desc))
    except ImportError:
        check("H12 method-builder description within 1024 characters", True, "skipped: no PyYAML")


# ------------------------------------------------------------------ I

def part_i():
    s = read(SETUP)
    s66 = section(s, "### Step 6.6", "### ") or ""
    for name in ("breakthrough-sop-builder", "breakthrough-base-schema-design"):
        check("I1 step 6.6 describes %s" % name, ("**`%s`**" % name) in s66)
    check("I2 6.6 still reads the set off skills/, not a list", "`ls <payload>/skills/` is the registry" in s66)
    check("I3 SKILL.md names base-schema-design", "**`breakthrough-base-schema-design`**" in read(SKILL))


# ------------------------------------------------------------------ M

def _help_flags(script, verb):
    out = subprocess.run([sys.executable, str(script), verb, "--help"], capture_output=True, text=True).stdout
    return set(re.findall(r"(--[a-z][a-z0-9\-]*)", out))


def part_m():
    s = read(SETUP)
    st5 = section(s, "## Station 5") or ""
    head = st5[:st5.index("### Step 10:")]
    check("M1 Station 5 asks once for a join ticket, before Step 10; a joiner never creates anything",
          "Did your company's Chief give you a join ticket?" in head and "A joiner never creates anything" in head
          and "join-a-company.md" in head)
    s10 = section(s, "### Step 10:", "### ") or ""
    check("M2 a joiner's profile comes from the Chief's App ID; they type the Secret in their own Terminal",
          "config init --app-id <cli_...> --app-secret-stdin --brand lark" in s10
          and "Never ask for the Secret, and never run that command yourself" in s10
          and "config init --new --brand lark" in s10)
    s105 = section(s, "### Step 10.5", "### ") or ""
    check("M3 a joiner is not stopped as a non-admin; anyone else still is",
          "**A joiner** is not the admin" in s105 and "`lark_admin: no`" in s105 and "stop the station here" in s105)
    s107 = section(s, "### Step 10.7", "### ") or ""
    check("M4 a joiner is organization without a question; the one question stays one",
          "**A joiner** is not asked: record `company_mode: organization`" in s107 and s107.count("**One question**") == 1)
    s109 = section(s, "### Step 10.9", "### ") or ""
    j = s109[s109.index("**A joiner** builds nothing here."):]
    check("M5 a joiner reads the ticket with --profile instead of creating: exit 3 refused, 2 wrong, 4 version; never --set",
          "org.py\" --profile <lark_profile> --lark-bin <lark_bin> read-ticket --ticket" in j
          and "**Exit 3**" in j and "**Exit 2**" in j and "**Exit 4**" in j and "Never `--set` it" in j
          and " create --company" not in j)
    st6 = section(s, "## Station 6") or ""
    check("M6 a joiner does not run Station 6 (Q10); their close sends them to Steps J1 to J3",
          "does not run Station 6" in st6 and "which no Lead gets" in st6 and "**A joiner's close**" in st5
          and "Steps J1 to J3" in st5)

    t = read(JOIN)
    p1 = t[t.index("## Part 1"):t.index("## Part 2")]
    order = [p1.find(k) for k in ("people-add --state", "custom app named", "share-to-lead --state", "brain-add --state",
                                   "im +chat-members-list", "the role **Manager**", "issue-ticket --state")]
    check("M7 the Chief's half, in order: roster, the Lead's own app, the shares, Brain Registry, the group, the role, the ticket",
          -1 not in order and order == sorted(order), "", str(order))
    check("M7 the Secret never through chat; the Chief stays the app's Lark owner; the ticket handed privately",
          "The Secret never comes through this chat" in p1 and "stays the app's Lark owner" in p1
          and "never in a group" in p1 and "as **Developer**" in p1)
    check("M7 never the Data Hub as a collaborator (Q10), never a space member, never a guessed open_id",
          "Never share the Data Hub with them as a collaborator" in p1 and "membership of the wiki space" in t
          and "Never a guessed `open_id`" in p1 and "It never touches the Data Hub" in p1)
    heads = re.findall(r"^### (Step [^:]+):", t, re.M)
    check("M8 the Lead's half: Steps J1, J2, J3, then the wiring check and the close writing setup_station: 6",
          heads == ["Step J1", "Step J2", "Step J3", "Step 7.9 J", "Step 8 J"] and "Write `setup_station: 6`" in t, "", str(heads))
    org_v = set()
    out = subprocess.run([sys.executable, str(ORG), "--help"], capture_output=True, text=True).stdout
    m = re.search(r"\{([a-z0-9,\-]+)\}", out)
    org_v = set(m.group(1).split(",")) if m else set()
    bad = []
    for line in re.findall(r"`<org> ([^`]+)`", t):
        verb = line.split()[0]
        if verb not in org_v:
            bad.append(verb)
            continue
        for f in re.findall(r"(--[a-z][a-z0-9\-]*)", line):
            if f not in _help_flags(ORG, verb):
                bad.append("%s %s" % (verb, f))
    init = _help_flags(WIKISYNC, "init")
    named = {"--layout", "--subtree-root", "--chief-id", "--registry-base", "--space-id", "--base-url", "--owner-name"}
    check("M8 every org.py verb and flag the reference names is real, and so are the wiki init flags it adds",
          not bad and named <= init and all(f in t for f in named), "", str(bad) + str(named - init))
    check("M8 a table is a Request to the Chief, never a build (Q10)",
          '<org> request-raise --state <state> --kind "New table"' in t and "--assigned-to <founder_open_id" in t)
    go = read(GO_ORG)
    check("M9 go-organization hands the Lead to the Chief's half of joining",
          go.count("join-a-company.md") >= 3 and "join-a-company.md](join-a-company.md), Part 1" in go)

    with tempfile.TemporaryDirectory() as tmp:
        base_env = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_")}
        base_env["FAKE_LARK_STATE"] = os.path.join(tmp, "lark.json")
        st = os.path.join(tmp, "founder-state.json")

        def run(script, *args, **env):
            e = dict(base_env, **env)
            p = subprocess.run([sys.executable, str(script), "--lark-bin", str(ORG_FAKE)] + list(args),
                               capture_output=True, text=True, env=e)
            return p.returncode, p.stdout + p.stderr

        def lark():
            return json.loads(Path(base_env["FAKE_LARK_STATE"]).read_text())

        for args in (("create", "--company", "ZZ Co", "--state", st), ("add-registry", "brain", "--state", st),
                     ("add-registry", "staff", "--state", st), ("add-registry", "machine", "--state", st)):
            rc, out = run(REGISTRY, *args)
            assert rc == 0, out
        for args in (("add-operations", "--state", st),
                     ("people-add", "--state", st, "--person", "me", "--name", "Tan", "--role", "Chief"),
                     ("people-add", "--state", st, "--person", "ou_lim", "--name", "Lim", "--role", "Lead"),
                     ("people-add", "--state", st, "--person", "ou_mei", "--name", "Mei", "--role", "Staff")):
            rc, out = run(ORG, *args)
            assert rc == 0, out
        root = "https://zz.larksuite.com/wiki/LimRootTokenABCDEFGHIJ12345"
        rc, out = run(ORG, "share-to-lead", "--state", st, "--person", "ou_lim", "--root", root)
        check("M10 share-to-lead before the management group is recorded: refused, nothing shared",
              rc == 2 and "management group" in out and not lark().get("wiki_members"), "", out[-300:])
        run(ORG, "groups", "--state", st, "--management-group", "oc_mgmt1")
        rc, out = run(ORG, "share-to-lead", "--state", st, "--person", "ou_mei", "--root", root)
        check("M10 share-to-lead refuses someone who is not an active Lead", rc == 2 and "not an active Lead" in out, "", out[-300:])
        run(ORG, "brain-add", "--state", st, "--brain", "Tan", "--person", "me", "--role", "Chief",
            "--subtree-root", "https://zz.larksuite.com/wiki/TanRootTokenABCDEFGHIJ12345", "--person-app", "cli_tanapp0001")
        rc, out = run(ORG, "share-to-lead", "--state", st, "--person", "ou_lim", "--root",
                      "https://zz.larksuite.com/wiki/TanRootTokenABCDEFGHIJ12345")
        check("M10 share-to-lead refuses a root that is another brain's", rc == 2 and "Tan's subtree" in out, "", out[-300:])
        rc, out = run(ORG, "share-to-lead", "--state", st, "--person", "ou_lim", "--root", root, FAKE_WIKI_IGNORE_CLOSE="1")
        check("M10 a root whose link sharing will not close fails, and nothing is recorded",
              rc == 1 and "link sharing reads" in out and "LimRootTokenABCDEFGHIJ12345" not in json.loads(Path(st).read_text()).get("management_shared", []),
              "", out[-300:])
        rc, out = run(ORG, "share-to-lead", "--state", st, "--person", "ou_lim", "--root", root, "--auditor-app", "cli_auditor0001")
        lk = lark()
        stj = json.loads(Path(st).read_text())
        wm = lk.get("wiki_members", {}).get("LimRootTokenABCDEFGHIJ12345", {})
        reg_p = lk["bases"][stj["registry_base"]["token"]].get("person_members", {})
        ops_p = lk["bases"][stj["operations_base"]["token"]].get("person_members", {})
        hub_p = lk["bases"][stj["data_hub_base"]["token"]].get("person_members", {})
        check("M10 the Chief's shares for a Lead, read back: registry view, Operations edit, root closed, edit for them, view for the group and the Auditor",
              rc == 0 and reg_p.get("ou_lim") == "view" and ops_p.get("ou_lim") == "edit"
              and lk["wiki_nodes"]["LimRootTokenABCDEFGHIJ12345"]["link_share_entity"] == "closed"
              and wm.get("ou_lim", {}).get("perm") == "edit" and wm.get("oc_mgmt1", {}).get("perm") == "view"
              and wm.get("cli_auditor0001", {}).get("perm") == "view", "", out[-400:])
        check("M10 and never the Data Hub (Q10)", "ou_lim" not in hub_p and "ou_lim" not in (lk["bases"][stj["data_hub_base"]["token"]].get("members") or {}),
              "", str(hub_p))
        rc, out = run(ORG, "brain-add", "--state", st, "--brain", "Lim", "--person", "ou_lim", "--role", "Lead",
                      "--subtree-root", root, "--person-app", "cli_limapp0001")
        assert rc == 0, out
        ticket = os.path.join(tmp, "join-Lim.json")
        rc, out = run(ORG, "issue-ticket", "--state", st, "--brain", "Lim", "--out", ticket)
        check("M11 the ticket is written for the Lead, readable by the Chief only, with no key in it",
              rc == 0 and os.path.exists(ticket) and (os.stat(ticket).st_mode & 0o077) == 0
              and "secret" not in Path(ticket).read_text().lower(), "", out[-300:])

        hod = os.path.join(tmp, "hod-state.json")
        rc, out = run(ORG, "read-ticket", "--ticket", ticket, "--state", hod, FAKE_ME="ou_mei")
        check("M12 someone else's login reading the ticket stops, and nothing is written",
              rc == 2 and "someone else" in out and not os.path.exists(hod), "", out[-300:])
        before = Path(base_env["FAKE_LARK_STATE"]).read_text()
        rc, out = run(ORG, "read-ticket", "--ticket", ticket, "--state", hod, FAKE_ME="ou_lim")
        hs = json.loads(Path(hod).read_text()) if os.path.exists(hod) else {}
        check("M12 the Lead's own login joins: the state file holds the company, their brain, their root and the Chief as their app sees them; nothing created in Lark",
              rc == 0 and "JOINED" in out and hs.get("joined_by_ticket") and hs.get("brain") == "Lim"
              and hs.get("subtree_root") == root and hs.get("founder_open_id") == "ou_fixture"
              and hs.get("management_group") == "oc_mgmt1" and set(hs.get("operations_tables", {})) == {"requests", "health"}
              and json.loads(Path(base_env["FAKE_LARK_STATE"]).read_text())["bases"].keys() == json.loads(before)["bases"].keys(),
              "", out[-400:])
        hub = hs.get("data_hub_base", {}).get("token", "")
        narrow = dict(FAKE_ME="ou_lim", FAKE_DENY_SETTINGS="1", FAKE_DENY_BASES=hub)
        rc, out = run(REGISTRY, "check", "--state", hod, **narrow)
        check("M13 a joiner's check passes with what their login reads, and says what it cannot (sharing, the Data Hub)",
              rc == 0 and "not readable with a joiner's login" in out and "does not open to this login" in out, "", out[-500:])
        rc, out = run(REGISTRY, "check", "--state", st, FAKE_DENY_SETTINGS="1")
        check("M13 the Chief's own check never hides an unreadable setting", rc != 0, "", out[-300:])
        rc, out = run(REGISTRY, "time-zone", "--state", hod, **narrow)
        check("M13 a joiner reads the registry's time zone; the Data Hub's is said, not failed",
              rc == 0 and "Registry" in out and "not readable with this login" in out, "", out[-300:])
        rc, out = run(REGISTRY, "time-zone", "--state", hod, "--set", "Asia/Kuala_Lumpur", **narrow)
        check("M13 setting the time zone with a joiner's login is never quietly half done", rc != 0, "", out[-300:])
        rc, out = run(ORG, "requests", "--state", hod, "--mine", FAKE_ME="ou_lim")
        check("M14 the Lead's requests --mine reads", rc == 0, "", out[-300:])
        rc, out = run(ORG, "request-raise", "--state", hod, "--kind", "New table", "--request",
                      "a table for 客户投诉, for the Complaints SOP", "--assigned-to", hs.get("founder_open_id", ""), FAKE_ME="ou_lim")
        rows = [r for r in lark()["bases"][hs["operations_base"]["token"]]["tables"][hs["operations_tables"]["requests"]]["records"].values()]
        check("M14 a table the Lead needs is a New table Request assigned to the Chief, never a build",
              rc == 0 and any("客户投诉" in str(r.get("Request")) for r in rows), "", out[-300:])


def main():
    for part in (part_a, part_b, part_c, part_d, part_e, part_f, part_g, part_h, part_i, part_j, part_k, part_l, part_m):
        try:
            part()
        except Exception as exc:  # a broken part is a failure, not a crash
            check("%s crashed" % part.__name__, False, "", repr(exc))
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, ("  (%s)" % detail) if detail else ""))
    print()
    print("%d checks, %d passed, %d failed" % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    print("Green means the text and the `tables` verb hold their shape. A clean session walking "
          "Stations 4 and 5 is the only proof they can be followed; this script is not that.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
