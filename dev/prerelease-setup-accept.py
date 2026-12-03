#!/usr/bin/env python3
"""
prerelease-setup-accept.py - acceptance for the pre-release setup and SOP Builder batch.

WHAT IT CHECKS (text and the shipped readers only; no network, throwaway folders)
    P1  setup opens with the three-layer map and the two doors; every station
        has its one opening line; the joining door is told about the ticket
        and the App ID at the start.
    P2  Step 10.7 opens Station 4, before Step 9, keeps its label, and a joiner
        is still not asked; the scaffold spec lists company_mode before the
        first SOP's keys and declares setup_door.
    P3  Station 5: the forwardable waiting message and the second-company
        question before the registry is built.
    P4  the SOP Builder asks the company's questions only where they apply,
        with the three choices in layer two, proposals for a joiner, none
        without a vault; the note template carries `## Company layer`; the
        I column gets a Lark automation recipe and the Pro plan sentence.
    P5  Station 6 and going organization read the SOP's answers back.
    P6  go-organization: external sharing in O5 with the wiki copy sentence,
        the knowledge map sitting in O7, one Super Admin, the 6c retrofit.
    P7  the command base template's step 6c: three reads, its own marker,
        between 6b and step 7, the fixed interfaces word for word.
    P8  Company-Policies: rooms list, routing row, law 7 with five layers and
        the Session-open push; the `policy` family parsed by the shipped
        schema reader declares `audience`; the Policy template is legal;
        checkup.py reads a vault holding a policy note without a type finding;
        rooms-assets and scaffold-spec agree that the room is born later.
    P9  desktop only: the Remote Port and Watcher texts name a desktop and
        never a sleeping Mac.
    P10 join-a-company: topics on the map after the ticket, J1 pulls the
        assignment, J2 retrofits 6c, proposals become Requests.
    P11 prose rules on every file this batch touched.

    $ python3 dev/prerelease-setup-accept.py [--repo DIR]

    --repo points at another checkout (a base commit unpacked with git
    archive, say), so each check can be shown to fail before the change.

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
ARGS = ap.parse_args()
REPO = Path(ARGS.repo).resolve()
MSB = REPO / "my-second-brain"
SETUP = MSB / "modes" / "setup.md"
ST6 = MSB / "references" / "station-6.md"
JOIN = MSB / "references" / "join-a-company.md"
GO = MSB / "references" / "go-organization.md"
RP = MSB / "references" / "add-a-remote-port.md"
WATCH = MSB / "references" / "add-a-watcher.md"
ROOMS = MSB / "references" / "rooms-assets.md"
SPEC = MSB / "references" / "scaffold-spec.md"
DOCTRINE = MSB / "templates" / "structure-doctrine.template.md"
NOTES = MSB / "templates" / "note-templates.md"
CB = MSB / "templates" / "command-base-SKILL.template.md"
SOPB = MSB / "skills" / "breakthrough-sop-builder"
SOP_SKILL = SOPB / "SKILL.md"
DATAFLOW = SOPB / "references" / "data-flow.md"
FINALIZE = SOPB / "references" / "finalize.md"

FAILS = []
COUNT = [0]


def check(name, ok, detail=""):
    COUNT[0] += 1
    if ok:
        print("PASS  %s" % name)
    else:
        FAILS.append(name)
        print("FAIL  %s%s" % (name, ("  (%s)" % detail) if detail else ""))


def text(p):
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def section(t, start, end):
    i = t.find(start)
    if i < 0:
        return ""
    j = t.find(end, i + len(start))
    return t[i:j] if j > 0 else t[i:]


def flat(s):
    return re.sub(r"\s+", " ", s)


# ------------------------------------------------------------------ P1, P2, P3: setup

setup = text(SETUP)
step1 = section(setup, "### Step 1:", "### Step 3:")
check("P1 Step 1 names the three layers and what each holds",
      all(w in step1 for w in ("**Layer 1, your second brain** (Stations 1 to 3)",
                               "**Layer 2, your business on Lark, used by you alone** (Stations 4 to 6)",
                               "**Layer 3, the company OS**")))
check("P1 Step 1 opens two doors, and the joining door hears about the ticket and the App ID at once",
      "Are you the Chief, building your company's system, or a Lead joining a company that already runs it?" in step1
      and "a join ticket and the App ID of the Lark app the Chief makes for you" in step1
      and "`setup_door: joiner`" in step1)
openers = re.findall(r'^Opening line: "Layer (\d), Station (\d)', setup, re.M)
check("P1 every station heading in setup.md carries its one opening line, in order",
      [(a, b) for a, b in openers] == [("1", "1"), ("1", "2"), ("1", "3"), ("2", "4"), ("2", "5"), ("2", "6")],
      str(openers))
check("P1 the second half is still never raised unasked, except by the map and Station 3's close",
      "The map at Step 1 names the three layers once" in setup
      and "Station 3's close says once what is left" in setup)

i107 = setup.find("### Step 10.7:")
i9 = setup.find("### Step 9:")
i_st4 = setup.find("## Station 4:")
i_st5 = setup.find("## Station 5:")
check("P2 Step 10.7 opens Station 4, before Step 9, and keeps its label",
      0 < i_st4 < i107 < i9 < i_st5 and setup.count("### Step 10.7:") == 1)
s107 = section(setup, "### Step 10.7:", "### Step 9:")
check("P2 the question is asked with the map, and a joiner is still not asked",
      "as far as layer two" in s107 and "or layer three" in s107 and "Record `company_mode:`" in s107
      and "is not asked: record `company_mode: organization`" in s107
      and "only adds to what layer two built and never rebuilds it" in s107)
check("P2 a joiner's admin step goes straight to Step 10.9 now",
      "and go on to Step 10.9. Pit 2's approval" in setup and "go on to Step 10.7" not in setup)
spec = text(SPEC)
block = section(spec, "`bootstrap-progress.md`. **Shape**", "# Bootstrap Progress")
check("P2 scaffold spec: company_mode sits before the first SOP's keys, setup_door is a declared arrival",
      block.find("company_mode: solo") < block.find("first_sop:") and block.count("company_mode:") == 1
      and "`setup_door:` (`owner` / `joiner`" in spec)

st5 = section(setup, "## Station 5:", "### Step 7.9 E")
check("P3 a joiner waiting for the ticket gets one message to forward as it is",
      "A joiner still waiting for the ticket or the App ID" in st5
      and "> Hi <the Chief's name>, I am setting up my second brain to join our company's system" in st5
      and "Please send them to me privately, not in a group." in st5)
s109 = section(setup, "### Step 10.9:", "**A joiner** builds nothing here.")
check("P3 before the registry is built: is anyone else in your company already installing this system?",
      "Is anyone else in your company already installing this system?" in s109
      and s109.find("Is anyone else") < s109.find("1. **Say it back and wait for a yes**")
      and "The owner check at Step 10.5 (opening the Admin Console by hand) stays" in s109)

# ------------------------------------------------------------------ P4: SOP Builder

df = text(DATAFLOW)
s8 = section(df, "## 8 · The company's questions", "\n## 9")
check("P4 data-flow section 8 exists and is loaded at stage 6",
      bool(s8) and "section 8 included" in df)
check("P4 asked only where they apply, by hand and class",
      all(w in s8 for w in ("a step whose class has `money`, `outward` or `approve`",
                            "a step whose hand is `Watcher @ <source>`",
                            "a step whose hand is `Gate bot`",
                            "each record born in the Data Hub",
                            "each record with a route other than `-` or `none`")))
check("P4 layer two gets three choices, a joiner writes proposals, no vault asks nothing",
      "**answer now**" in s8 and "**ask when going organization**" in s8 and "**not needed**" in s8
      and "`proposal: <his answer>`" in s8 and "Without a vault none of this is asked or written" in s8)
check("P4 answers live in the note's existing places, no new frontmatter key",
      "the step's `A`" in s8 and "`audience:`" in s8 and "`Company role: Staff`" in s8
      and "No new frontmatter key" in s8)
check("P4 the I column gets a Lark automation recipe, our machines send no notices, Pro said once",
      "Lark automation recipe" in s8 and "Our machines never send these notices" in s8
      and "The free plan's 1,000 automation runs a month are shared" in s8)
fin = text(FINALIZE)
tmpl = section(fin, "## 3 · The SOP note", "## 4 · The checker")
check("P4 the note template carries `## Company layer` with its table, and the no-vault list leaves it out",
      "## Company layer\n\n| Question | For | Answer |" in tmpl
      and "- **No `## Company layer`.**" in fin and "Same actions with five differences:" in fin)
sk = text(SOP_SKILL)
check("P4 stage 6 of the skill names the questions and points at section 8",
      "**The company's questions, only at the steps they apply to, and who to inform.**" in sk
      and "section 8. ⛔ Without a vault none of it is asked." in sk)

# the checker still reads a note that carries the new section
SOPFLOW = SOPB / "scripts" / "sopflow.py"
note = """---
type: sop
lane: [deliver]
owner: Lim
last_verified: 2026-11-24
tags: []
---

# Orders reach the warehouse

## When this runs

**Trigger**: an order arrives
**Finished when**: the order is packed

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 | Mei types the order into the order book | Mei | Lim | - | Ah Hock | order line written | - |

## Only the owner can do

None

## Special cases

## Known unresolved

## Company layer

| Question | For | Answer |
|---|---|---|
| Who maintains | this SOP | ask when going organization |
| Notice | After step 1 | In Data Hub, table Order, open Automations: when a record is added, send a message to Ah Hock |

## Attachments
"""
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "Orders.md")
    open(p, "w", encoding="utf-8").write(note)
    r = subprocess.run([sys.executable, str(SOPFLOW), "check", p], capture_output=True, text=True)
    check("P4 sopflow check reads a note with `## Company layer` without an ERROR",
          r.returncode == 0 and "ERROR" not in r.stdout, (r.stdout + r.stderr)[-300:])

# ------------------------------------------------------------------ P5: read back, never re-asked

st6 = text(ST6)
check("P5 Station 6 reads the SOP's Company layer back for a yes (Data Owner, stand-in, hours)",
      "Read the SOP's `## Company layer` too" in st6
      and "its `## Company layer` Data Owner row, or else the `A` of the step that creates the record" in st6
      and "**What the SOP already says, read back first.**" in st6)
go = text(GO)
check("P5 going organization reads what the SOPs answered and continues the later list",
      "**What the SOPs already answered.**" in go and "A row that reads `ask when going organization` is this add-on's list" in go
      and "Read first what the SOPs already say" in section(go, "### Step O8", "### Step O9"))

# ------------------------------------------------------------------ P6: go-organization

o5 = section(go, "### Step O5", "### Step O6")
check("P6 O5 turns external sharing off when not needed, and says the wiki keeps copy, download and print on purpose",
      "**external sharing**" in o5 and "wiki pages keep Lark's own copy, download and print on purpose" in o5)
o7 = section(go, "### Step O7", "### Step O8")
check("P6 after the subtree, the knowledge map sitting runs (even when O7 stopped at item 1)",
      "**The knowledge map sitting.** Load the `breakthrough-knowledge-map` skill" in o7
      and "run item 7 below, and go on to Step O8" in o7)
check("P6 one Super Admin, never a deputy, handed only to a joined head at O10",
      "There is one Super Admin, never a deputy" in section(go, "### Step O10", "### Step O11"))
o11 = section(go, "### Step O11", "### Step 7.9 G")
check("P6 O11 copies step 6c into an older command base by its marker",
      "`<!-- session-open-rev: 1 -->`" in o11 and "copy step 6c" in o11 and "Change nothing else in his skill" in o11)

# ------------------------------------------------------------------ P7: command base 6c

cb = text(CB)
i6b = cb.find("   **6b. Table Registry")
i6c = cb.find("   **6c. Session open")
i7 = cb.find("7. Sweep `cb:` state")
c6 = cb[i6c:i7] if i6c > 0 else ""
check("P7 step 6c sits between 6b and step 7, with its own marker, once",
      0 < i6b < i6c < i7 and cb.count("<!-- session-open-rev: 1 -->") == 1 and "<!-- session-open-rev: 1 -->" in c6)
check("P7 stopped machines first, only when the company OS skill is installed, through local_status.py",
      "scripts/shared/local_status.py" in c6 and "opens the brief, above everything else" in c6 and "absent: skip silently" in c6)
check("P7 organization mode pulls the knowledge assignment by the fixed command",
      'skills/breakthrough-knowledge-map/scripts/knowledge_map.py" pull "{{VAULT_PATH}}" --state "<registry_state>"' in c6
      and "`company_mode:` is `organization`" in c6)
check("P7 a connected wiki is pushed only if due, by the fixed command",
      'wikisync.py" push "{{VAULT_PATH}}" --if-due 20' in c6 and "99_Meta/wiki-sync.md` exists" in c6)

# ------------------------------------------------------------------ P8: Company-Policies

doc = text(DOCTRINE)
s1 = section(doc, "## 1 · Structure", "## 2 ·")
check("P8 the rooms list names Company-Policies and who sees a page",
      "`Company-Policies/`, born with the first rule everyone in the company follows" in s1)
row = [l for l in doc.splitlines() if l.startswith("| Employee policy / handbook material")]
check("P8 the routing row sends policy to Company-Policies, personal records stay in Employees",
      len(row) == 1 and "`01_Assets/Company-Policies/`" in row[0] and "`01_Assets/Employees/`" in row[0], str(row))
law7 = [l for l in doc.splitlines() if l.startswith("7. **The publishable layers")]
check("P8 law 7: five layers, Company-Policies among them, pushed at closeout or at Session open when due",
      len(law7) == 1 and "Five parts of the business wing" in law7[0] and "`01_Assets/Company-Policies/`," in law7[0]
      and "only these five layers" in law7[0] and "when a Session opens" in law7[0]
      and "only at a session's closeout)" not in law7[0])

sys.path.insert(0, str(MSB / "scripts"))
try:
    import doctrine_schema as ds  # noqa: E402
except Exception as exc:  # pragma: no cover
    ds = None
    check("P8 the schema reader imports", False, str(exc))
if ds:
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "99_Meta"))
        open(os.path.join(tmp, "99_Meta", "structure-doctrine.md"), "w", encoding="utf-8").write(
            doc.replace("{{BUSINESS}}", "Acme").replace("{{DATE}}", "2026-11-24"))
        sc = ds.load_schema(tmp)
        spec_p = sc.spec_for({"type": "policy"})
        check("P8 the `policy` family parses, needs a review date, and declares `audience`",
              spec_p is not None and spec_p.declares("audience") and "updated" in spec_p.required
              and "audience" not in spec_p.required)
        tblock = section(text(NOTES), "## Policy.md", "## Equipment.md")
        m = re.search(r"```markdown\n---\n(.*?)\n---\n", tblock, re.S)
        fm = {}
        if m:
            for line in m.group(1).splitlines():
                k, _, v = line.partition(":")
                fm[k.strip()] = v.strip()
            fm["updated"] = "2026-11-24"
        probs = ds.validate(fm, spec_p, sc) if (spec_p and fm) else ["no template"]
        check("P8 the Policy template is a legal instance of its family", bool(fm) and not probs, str(probs))
        # checkup reads a vault with one policy note and raises nothing about it
        pol = os.path.join(tmp, "04_Acme-Business-Wing", "01_Assets", "Company-Policies")
        os.makedirs(pol)
        open(os.path.join(pol, "Annual-Leave.md"), "w", encoding="utf-8").write(
            "---\ntype: policy\nupdated: 2026-11-24\naudience: Whole company\ntags: []\n---\n\n# Annual leave\n")
        r = subprocess.run([sys.executable, str(MSB / "scripts" / "checkup.py"), "--json", tmp],
                           capture_output=True, text=True)
        out = r.stdout + r.stderr
        check("P8 checkup.py reads a policy note with no finding on it",
              "Annual-Leave" not in out and r.returncode in (0, 1), out[-400:])

rooms = text(ROOMS)
check("P8 rooms-assets: Company-Policies has a door, is born later, and Employees keeps only personal records",
      "## Company-Policies (born with the first rule)" in rooms and "**Not scaffolded.**" in rooms
      and "a rule that applies to everyone (leave, claims, attendance, conduct, onboarding) lives in `Company-Policies/`" in rooms)
eblock = section(text(NOTES), "## Employee.md", "## Product-Service.md")
check("P8 the Employee template sends a rule everyone follows to Company-Policies, never into Employees",
      "absorbs people-rules" not in eblock and "01_Assets/Company-Policies/" in eblock
      and "never mirrored" in eblock, eblock[:200])
check("P8 rooms-assets: no benefit or people-rule is filed in Employees",
      "people-rule" not in rooms and "a benefit everyone in the company gets is a rule in `01_Assets/Company-Policies/`" in rooms)
check("P8 scaffold-spec agrees: Company-Policies is in the tree, not scaffolded, born later",
      "Company-Policies/  + _Company-Policies-Guide.md   (not scaffolded" in spec
      and "## Three rooms that are born later, not at setup" in spec)

# ------------------------------------------------------------------ P9: desktop only

rp = text(RP)
wt = text(WATCH)
check("P9 the Remote Port runs only on a desktop Mac, a laptop stops, no 'awake' wording",
      "never a laptop" in rp and "`InternalBattery`" in rp and "awake" not in rp
      and "After a restart or a power cut" in rp)
check("P9 the Watcher's cost line names a desktop and drops the sleeping Mac",
      "a desktop that stays on, never a laptop" in wt and "asleep" not in wt and "after a restart or a power cut" in wt)
check("P9 Station 6 says a scheduled machine runs on a desktop Mac",
      "is a desktop Mac that stays on, never a laptop" in st6)

# ------------------------------------------------------------------ P10: join-a-company

jn = text(JOIN)
check("P10 after the ticket, the owner gives the Lead their topics on the knowledge map",
      "**Their topics on the knowledge map.**" in jn
      and section(jn, "8. **The ticket:**", "## Part 2").find("**Their topics on the knowledge map.**") > 0)
j1 = section(jn, "### Step J1", "### Step J2")
check("P10 J1 pulls the assignment with the fixed command",
      'knowledge_map.py" pull "<vault>" --state <state>' in j1 and "99_Meta/knowledge-assignment.md" in j1)
j2 = section(jn, "### Step J2", "### Step J3")
check("P10 J2 retrofits step 6c by its marker", "`<!-- session-open-rev: 1 -->`" in j2)
check("P10 proposals from the joiner's SOPs become Requests with kinds org.py accepts",
      '--kind "New table"' in jn and '--kind "Approval change"' in jn and "`proposal: <answer>`" in jn)
org = text(MSB / "scripts" / "registry" / "org.py")
check("P10 those kinds are real", '"New table"' in org and '"Approval change"' in org)

# ------------------------------------------------------------------ P11: prose rules

TOUCHED = [SETUP, ST6, JOIN, GO, RP, WATCH, ROOMS, SPEC, DOCTRINE, NOTES, CB, SOP_SKILL, DATAFLOW, FINALIZE]
def _long(t):
    return sum(1 for l in t.splitlines() if len(l) > 2000)


long_lines = []
for p in TOUCHED:
    rel = str(p.relative_to(REPO))
    base = subprocess.run(["git", "-C", str(REPO), "show", "8cd41f1:" + rel],
                          capture_output=True, text=True).stdout if (REPO / ".git").exists() else text(p)
    if _long(text(p)) > _long(base):
        long_lines.append(rel)
added = subprocess.run(["git", "-C", str(REPO), "diff", "-U0", "8cd41f1", "--"] + [str(p) for p in TOUCHED],
                       capture_output=True, text=True).stdout if (REPO / ".git").exists() else ""
new_lines = [l[1:] for l in added.splitlines() if l.startswith("+") and not l.startswith("+++")]
dash_new = [l[:80] for l in new_lines if "—" in l or re.search(r"\w -- \w", l) or re.search(r"[a-z] - [a-z]", l)]
check("P11 no em dash, double dash or spaced hyphen in any line this batch added", not dash_new, str(dash_new[:3]))
check("P11 no new line over 2000 characters in the files this batch touched", not long_lines, str(long_lines[:5]))

print()
print("%d checks, %d passed, %d failed" % (COUNT[0], COUNT[0] - len(FAILS), len(FAILS)))
sys.exit(1 if FAILS else 0)
