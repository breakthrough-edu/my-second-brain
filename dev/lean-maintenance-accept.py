#!/usr/bin/env python3
"""
lean-maintenance-accept.py: acceptance for two pieces of written behaviour.

    A  The weekly maintenance has two tiers (`modes/maintenance.md`): a short pass that is the
       weekly default and a full pass that runs on the owner's ask or after about a month.
    B  A long playbook's door carries a routing table (doctrine template section 9.2), and the
       files that write or audit a door say the same thing.

WHAT IT CHECKS (text only; it reads files and asks git two read-only questions, it writes nothing)
    A1  the tiers section exists and names both tiers, and it sits before the machine pass.
    A2  the tier table assigns the machine pass, the link sharing sweep and every numbered check
        (1, 1b, 2, 3, 4, 4b, 5 to 18) to exactly one tier, Short or Full, with a reason.
    A3  the tiers land where the design put them: the short pass holds the machine checks, the
        Inbox drain, the memory weight, the freshness line and the stamp; the judgment checks,
        the weekly rollup, the current-state refresh and the handover to distill are Full.
    A4  every numbered check is still in the file under its own number (nothing was deleted from
        the full pass), and the link sharing sweep still sits between the machine pass and the checks.
    A5  the stamp: `last_tidy` moves on every pass, `last_full_tidy` only on a full pass, and in a
        vault without the key a short pass never creates it and nothing fills it from `last_tidy`.
    A6  the short pass ends by saying when the full pass last ran, and offers it past four
        cadence periods, computed from `cadence_days`.
    A7  the short pass does not load distill.md, and never stamps `last_distill`.
    A8  the safety rules the short pass must not weaken are still in the file, word for word.
    A9  `SKILL.md` routes the weekly default to the short pass and reads `last_full_tidy`.
    A10 `modes/distill.md` against the base ref (--base, default the tag v5.6.1): only the two
        sentences this change owns moved. Never compared against HEAD, so it reads the same on a
        committed tree. SKIP, in one plain line, when the base ref does not exist.
    A16 the doorbell and SKILL.md step 4 have wording for an absent `last_full_tidy`, for a seeded
        one ("no full pass since setup") and for distillation alone; step 4 asks nothing when the
        request is maintenance or the offer was already declined.
    A11 the doorbell in the command-base template: `last_tidy` at one cadence period offers the
        short pass, `last_full_tidy` and `last_distill` at four offer the full pass, the marker
        moved past 4, and the short pass offers the doorbell retrofit when the vault's is older.
    A12 the weekly rollup has one scope: one review per calendar week since the last one, the
        compass from the newest, and the short pass says reviews are as fresh as the last full pass.
    A13 a short pass cannot earn full credit: an absent `last_full_tidy` means the full pass is
        due, in maintenance.md, SKILL.md, the doorbell and the scaffold spec, which seeds the key.
    A14 `scripts/checkup.py`'s freshness check, run on state files held in memory: `last_tidy`
        warns past one cadence period, `last_full_tidy` and `last_distill` past four, and an
        absent `last_full_tidy` is an INFO line, "full pass never stamped".
    A15 capture.md, distill.md, the doctrine comment and the guardian's table name the same keys.
    B1  the doctrine template's section 9.2 carries the routing table rule, in the top half.
    B2  the template's revision log names it, and `doctrine_version` did not move.
    B3  the door template (`templates/note-templates.md`, Playbook-Guide) carries the table's shape.
    B4  `breakthrough-method-builder` offers the table past the threshold, on the owner's yes.
    B5  maintenance check 1 names a long playbook whose door has no table as a proposal, not an error.
    B6  no file copies the threshold differently: every one says 500 lines and the addenda log.
    H   hygiene on the lines this change wrote into: no em dash, no spaced double hyphen.

    $ python3 dev/lean-maintenance-accept.py [--repo DIR] [--base REF]

    --repo points at another checkout (a base commit unpacked with git archive, say), so each
    check can be shown to fail before the change.

⛔ A green run means the words are where they belong. Whether a session that has never seen them
runs a short pass in ten minutes, or drafts a routing table that routes, is a question only a
clean session answers, by doing it.

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
ap.add_argument("--base", default="v5.6.1", help="the ref distill.md is compared against (A10)")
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


def git(*args):
    """Read-only git. --no-optional-locks keeps `status` from refreshing the index on disk."""
    try:
        out = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO)] + list(args),
                             capture_output=True, text=True, timeout=30,
                             env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
        return out.returncode, out.stdout
    except Exception as exc:  # noqa: BLE001 - no git, or not a repo: say so and carry on
        return 1, str(exc)


MAINT = text("modes/maintenance.md")
SKILL = text("SKILL.md")
DOCTRINE = text("templates/structure-doctrine.template.md")
NOTES = text("templates/note-templates.md")
METHOD = text("skills/breakthrough-method-builder/SKILL.md")
DISTILL = text("modes/distill.md")
CAPTURE = text("modes/capture.md")
CB = text("templates/command-base-SKILL.template.md")
SCAFFOLD = text("references/scaffold-spec.md")
GUARD_REF = text("skills/breakthrough-vault-guardian/references/what-each-rule-guards.md")

TIERS_H = "## Two tiers: the short pass every week, the full pass about once a month"
EXPECTED = {
    "Machine pass": "Short", "Link sharing sweep": "Short",
    "1": "Full", "1b": "Full", "2": "Short", "3": "Short", "4": "Short", "4b": "Short",
    "5": "Short", "6": "Short", "7": "Short", "8": "Full", "9": "Short", "10": "Full",
    "11": "Full", "12": "Short", "13": "Short", "14": "Full", "15": "Full", "16": "Short",
    "17": "Full", "18": "Full",
}


def section(src, heading):
    """The text from `heading` to the next heading of the same level."""
    start = src.find(heading)
    if start < 0:
        return ""
    level = heading.split(" ", 1)[0]
    nxt = re.search(r"^%s " % re.escape(level), src[start + len(heading):], re.M)
    return src[start:start + len(heading) + nxt.start()] if nxt else src[start:]


def tier_rows():
    """{label: [tier, ...]} read off the tier table. A label is a check number or a name."""
    rows = {}
    for line in section(MAINT, TIERS_H).splitlines():
        m = re.match(r"^\| *([^|]+?) *\| *(Short|Full) *\| *([^|]*?) *\|$", line)
        if not m:
            continue
        first = m.group(1)
        num = re.match(r"^(\d+b?) · ", first)
        if num:
            label = num.group(1)
        else:
            label = re.sub(r" *\(.*\)$", "", first)
        rows.setdefault(label, []).append((m.group(2), m.group(3)))
    return rows


def a_tiers():
    sec = section(MAINT, TIERS_H)
    check("A1 maintenance.md has the two-tier section", bool(sec), "heading not found: %s" % TIERS_H)
    check("A1 it names the short pass as the default and the full pass as the owner's ask",
          "**The short pass is the default.**" in sec and "**The full pass is every check in this file" in sec,
          "tier bullets missing")
    check("A1 the tiers are read before the machine pass runs",
          0 < MAINT.find(TIERS_H) < MAINT.find("## Run the machine pass first"), "order")

    rows = tier_rows()
    missing = [k for k in EXPECTED if k not in rows]
    twice = [k for k, v in rows.items() if len(v) != 1]
    extra = [k for k in rows if k not in EXPECTED]
    check("A2 the machine pass, the sweep and every numbered check are in the tier table", not missing, missing)
    check("A2 each is assigned exactly once", not twice, twice)
    check("A2 the table holds nothing that is not a check", not extra, extra)
    noreason = [k for k, v in rows.items() if any(len(why) < 20 for _, why in v)]
    check("A2 each row says why", not noreason, noreason)

    wrong = [(k, rows[k][0][0], want) for k, want in EXPECTED.items() if k in rows and rows[k][0][0] != want]
    check("A3 every check sits in the tier the design gave it", not wrong, wrong)

    # A4: nothing deleted. Each numbered check still opens a line under its own number.
    anchors = [
        ("1.", "Doors and the directory, four things at once"), ("1b.", "Playbook folders and their memory pointers"),
        ("2.", "Required `99_Meta` files"), ("3.", "Standard guards"), ("4.", "Top-level rooms"),
        ("4b.", "Links and dependency trees"), ("5.", "Record (`cb:`) schema"), ("6.", "Type-mounted families"),
        ("7.", "Tag vocabulary"), ("8.", "Schema violations, the judgment layer"), ("9.", "Freshness"),
        ("10.", "Orphans"), ("11.", "Misfiled"), ("12.", "Inbox drain"), ("13.", "Memory weight"),
        ("14.", "Weekly rollup, and the two things that close it"), ("15.", "`## Current state` refresh"),
        ("16.", "Stamp `maintenance-state.md`"), ("17.", "`CLAUDE.md` drift check"),
        ("18.", "Do not close the ritual here"),
    ]
    gone = [n for n, a in anchors if not re.search(r"^ *%s .*%s" % (re.escape(n), re.escape(a)), MAINT, re.M)]
    check("A4 all twenty numbered items (1 to 18, with 1b and 4b) still stand under their numbers", not gone, gone)
    check("A4 the rollup's two producers are still in the full pass",
          "**Theme check (the doorbell).**" in MAINT and "**This week's compass.**" in MAINT, "missing")
    check("A4 the link sharing sweep still sits between the machine pass and the checks",
          0 < MAINT.find("## Run the machine pass first") < MAINT.find("## Then the link sharing sweep")
          < MAINT.find("## The checks"), "order")
    check("A4 the full pass drops nothing, said in the tiers section",
          "Nothing is dropped from it" in sec, "missing")


def a_stamp():
    stamp = MAINT[MAINT.find("16. **Stamp `maintenance-state.md`.**"):MAINT.find("17. **`CLAUDE.md` drift check.**")]
    check("A5 every pass stamps last_tidy", "It moves on every pass of this file, short or full" in stamp, "missing")
    check("A5 only a full pass stamps last_full_tidy",
          "**A full pass also sets `last_full_tidy:` to the same date, and a short pass never touches it.**" in stamp,
          "missing")
    check("A5 a vault without the key: a short pass never creates it, and it is never filled from last_tidy",
          "a short pass does not create the line, with any date" in stamp
          and "never fill it from `last_tidy`" in stamp and "copy the value `last_tidy`" not in MAINT, "missing")
    check("A5 on a full pass check 17 runs before the full stamp",
          "**On a full pass, check 17 runs before this stamp, not after it**" in stamp, "missing")
    check("A5 the history line says which tier ran", "`short` or `full`" in stamp, "missing")
    fresh = MAINT[MAINT.find("9. **Freshness.**"):MAINT.find("10. **Orphans.**")]
    check("A5 the freshness line reads all three dates",
          all(k in fresh for k in ("`last_tidy`", "`last_full_tidy`", "`last_distill`")) and "four cadence periods" in fresh,
          "missing")

    sec = section(MAINT, TIERS_H)
    check("A6 a short pass ends with the one line saying when the full pass last ran",
          "**How a short pass ends.**" in sec and "Full pass last run: <date>, N days ago." in sec
          and "The line itself is never dropped" in sec, "missing")
    check("A6 the offer is past four cadence periods, computed, never hardcoded",
          "four cadence periods" in sec and "computed from `cadence_days`" in sec and "Offer once, never nag" in sec,
          "missing")

    check("A7 the short pass does not load distill.md", "It does not load [distill.md](distill.md)." in sec, "missing")
    hand = MAINT[MAINT.find("18. ⛔ **Do not close the ritual here.**"):MAINT.find("## How to present it")]
    check("A7 the handover to distill belongs to the full pass, and a short pass never stamps last_distill",
          "After a full pass, load [distill.md](distill.md) and run it." in hand
          and "`last_distill` moves only when distillation actually ran" in hand, "missing")


def a_safety():
    kept = [
        "⛔ **Read the report, not the exit code.**",
        "⛔ Never `--close` without that yes in this session.",
        "⛔ **There is no age threshold**",
        "⛔ **A move INTO `04_Methodology/` is never part of a batch ruling**",
        "append under a dated heading, ⛔ never delete",
        "⛔ Never hardcode it here",
        "write it only on the owner's yes",
        "⛔ Never rewrite it silently",
        "⚠️ **Ask for the headline; ⛔ never write it.**",
        "⛔ **Proposal only, always:**",
        "Moving or renaming anything the owner wrote needs explicit approval, always",
        "⛔ To remove one, plain `rm`, never `rm -r`",
        "⛔ Never manufacture findings to look thorough",
    ]
    lost = [k for k in kept if k not in MAINT]
    check("A8 the safety rules are still in maintenance.md, word for word (%d of them)" % len(kept), not lost, lost)
    check("A8 the tiers section says a tier never changes how a check asks",
          "⛔ **The tier decides when a check runs, never how.**" in MAINT, "missing")

    check("A9 SKILL.md says the weekly default is the short pass and leaves the tiers to maintenance.md",
          "the weekly default is the short pass" in SKILL and "are not copied here" in SKILL, "missing")
    check("A9 SKILL.md's staleness check reads last_full_tidy at four cadence periods",
          "the last full pass (`last_full_tidy`;" in SKILL and "four cadence periods" in SKILL, "missing")

    code, _ = git("rev-parse", "--verify", "--quiet", ARGS.base + "^{commit}")
    if code != 0:
        print("SKIP  A10 distill.md against the base ref: no ref named %s here (pass --base)" % ARGS.base)
    else:
        code, diff = git("diff", "-U0", ARGS.base, "--", "my-second-brain/modes/distill.md")
        added = [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
        owned = ("the anti-drift half stamps `last_tidy` on every pass and `last_full_tidy` on a full one",
                 "(the newest one, when it filed several)")
        stray = [ln[:80] for ln in added if not any(o in ln for o in owned)]
        check("A10 modes/distill.md against %s: only the two owned sentences moved" % ARGS.base,
              code == 0 and not stray and all(o in DISTILL for o in owned), stray or "an owned sentence is missing")


def a_followups():
    bell = CB[CB.find("8. **Maintenance doorbell:**"):CB.find("9. **Dashboard doorbell")]
    check("A11 the doorbell compares last_tidy at one cadence period and the two full-pass dates at four",
          "`last_tidy` is compared against **one** cadence period" in bell
          and "`last_full_tidy` and `last_distill` are compared against **four** cadence periods" in bell, "missing")
    check("A11 it offers the short pass for the first and the full pass for the others",
          "Say 'weekly maintenance' and I will run the short pass" in bell
          and "Say 'full maintenance' when you have the time for it." in bell, "missing")
    check("A11 distillation inside four cadence periods rings nothing",
          "⛔ **`last_distill` inside four cadence periods is on schedule and rings nothing.**" in bell
          and "Say 'distill' and I will run it." not in bell, "the weekly distill bell is still there")
    revs = re.findall(r"<!-- doorbell-rev: (\d+) -->", CB)
    check("A11 the marker appears once and moved past 4", len(revs) == 1 and int(revs[0]) >= 5, revs)
    sec = section(MAINT, TIERS_H)
    check("A11 the short pass offers the doorbell retrofit when the vault's marker is older, numbers read not written",
          "Say 'update my maintenance doorbell'" in sec and "Compare the two numbers as read" in sec
          and not re.search(r"doorbell-rev: \d", MAINT), "missing, or a number is written into maintenance.md")
    check("A11 SKILL.md's retrofit step says what an older doorbell does now",
          "rings for distillation every week and knows nothing of the full pass" in SKILL, "missing")

    roll = MAINT[MAINT.find("14. **Weekly rollup"):MAINT.find("15. **`## Current state` refresh.**")]
    check("A12 the rollup writes one review per calendar week since the last, never one for a month",
          "**One review per calendar week, for every week since the newest review already filed" in roll
          and "never one note covering a month" in roll, "missing")
    check("A12 an empty week still gets none, headlines are asked per week and never written for the owner",
          "⛔ **A week with nothing in `01_Daily/` gets no review.**" in roll
          and "ask once, with the weeks listed, for one line each" in roll
          and "never a line composed for them" in roll, "missing")
    check("A12 the compass comes from the newest review", "of the newest review this run wrote" in roll, "missing")
    check("A12 check 13 no longer says the compass is replaced every week",
          "It is replaced whole every week by check 14" not in MAINT
          and "replaced whole each time check 14 runs, which is a full pass and not every week" in MAINT, "stale sentence")
    check("A12 the short pass says reviews, compass and theme are only as fresh as the last full pass",
          "are only as fresh as the last full pass" in sec, "missing")

    check("A13 maintenance.md: an absent key reads as never stamped, last_tidy is never borrowed",
          '"Full pass: never stamped in this vault."' in sec and "Never borrow `last_tidy` for it" in sec, "missing")
    check("A13 SKILL.md: an absent key means the full pass is due",
          "has never had a full pass stamped, so the full pass is due, and `last_tidy` is never read in its place" in SKILL
          and "read `last_tidy` for it" not in SKILL, "the fallback is still there")
    check("A13 the doorbell: no last_full_tidy line at all means the full pass is due",
          "a file with no `last_full_tidy` line at all means the full pass is due" in bell, "missing")
    check("A13 the scaffold spec seeds last_full_tidy and says a short pass never writes it",
          "last_tidy: {{DATE}}\nlast_full_tidy: {{DATE}}\nlast_distill: {{DATE}}" in SCAFFOLD
          and "A short pass never writes `last_full_tidy`" in SCAFFOLD, "missing")
    check("A13 an offer already declined this session is not made again by the closing line",
          "is not made a second time here" in sec, "missing")

    check("A16 the doorbell has a sentence for an absent key, a seeded one and distillation alone",
          "This vault has never had a full pass stamped" in bell
          and "There has been no full pass since setup, N days ago." in bell
          and "Nothing has been distilled in N days. Say 'distill' and I will run that half alone." in bell, "missing")
    step4 = SKILL[SKILL.find("4. **Staleness check (every entry, any mode).**"):SKILL.find("5. **Retrofit a machine guard")]
    check("A16 SKILL.md step 4 has the same three wordings",
          "This vault has never had a full pass stamped." in step4
          and "There has been no full pass since setup, N days ago." in step4
          and "is an offer of distillation alone" in step4, "missing")
    check("A16 step 4 asks nothing when the request is maintenance or the offer was already declined",
          "⛔ **Skip the question entirely in two cases**" in step4 and "IS maintenance" in step4
          and "already made the offer and heard no" in step4, "missing")
    check("A16 the seed is not a pass: scaffold spec, and the closing line says none since setup",
          "it does not say a full pass ran on setup day" in SCAFFOLD
          and '"Full pass: none since setup on <date>, N days ago."' in sec, "missing")
    check("A16 an absent key gets an offer with no 'past a month' in it",
          "When the key is absent there is no N, so the offer drops its first sentence" in sec, "missing")
    check("A16 a declined doorbell offer is recorded and not repeated weekly",
          "**Once means once per vault, not once per week.**" in sec, "missing")
    check("A16 check 14 is bounded when no review exists or the gap is long",
          "do not write the whole backlog" in roll, "missing")

    check("A15 capture.md's staleness line names the three keys and both thresholds",
          "`last_full_tidy` and `last_distill` against four cadence periods" in CAPTURE, "missing")
    check("A15 the doctrine comment and the guardian's table name the three keys",
          "`last_tidy`, `last_full_tidy` and `last_distill` and" in DOCTRINE
          and "(`last_tidy`, `last_full_tidy`, `last_distill`)" in GUARD_REF, "missing")


def a_checkup():
    """Run check_freshness on state files held in memory. Nothing is written anywhere."""
    import datetime
    import importlib.util
    path = MSB / "scripts" / "checkup.py"
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("checkup_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    day = mod.today()

    def run(**ages):
        lines = ["---", "cadence_days: 7"]
        for key, age in ages.items():
            if age is not None:
                lines.append("%s: %s" % (key, (day - datetime.timedelta(days=age)).isoformat()))
        state = "\n".join(lines + ["---", ""])
        real = mod._read_text
        mod._read_text = lambda p: state if str(p).endswith("maintenance-state.md") else None
        try:
            out = mod.check_freshness("/nonexistent-vault", dict(mod.DEFAULTS))
        finally:
            mod._read_text = real
        found = out[0] if isinstance(out, tuple) else out
        return [(f.severity, f.message) for f in found]

    def said(found, level, word):
        return any(lv == level and word in msg for lv, msg in found)

    fresh = run(last_tidy=1, last_full_tidy=20, last_distill=20)
    check("A14 one day after a short pass, twenty after the full one: nothing is reported", not fresh, fresh)
    week = run(last_tidy=8, last_full_tidy=20, last_distill=20)
    check("A14 last_tidy warns past one cadence period, and only it",
          said(week, mod.WARN, "last_tidy") and len(week) == 1, week)
    month = run(last_tidy=1, last_full_tidy=29, last_distill=29)
    check("A14 last_full_tidy and last_distill warn past four cadence periods",
          said(month, mod.WARN, "last_full_tidy") and said(month, mod.WARN, "last_distill") and len(month) == 2, month)
    edge = run(last_tidy=7, last_full_tidy=28, last_distill=28)
    check("A14 exactly at the threshold nothing warns", not edge, edge)
    old = run(last_tidy=1, last_full_tidy=None, last_distill=20)
    check("A14 an absent last_full_tidy is one INFO line, full pass never stamped, and no warning",
          said(old, mod.INFO, "full pass never stamped") and len(old) == 1, old)
    check("A14 the guardian's citation anchor is still in checkup.py",
          '"freshness_fields"' in path.read_text(encoding="utf-8"), "anchor gone")


THRESHOLD = ("500 lines", "dated addenda log")


def b_routing():
    s92 = DOCTRINE[DOCTRINE.find("9.2 The door has two halves"):DOCTRINE.find("9.3 The order of a session")]
    top = s92[s92.find("**Top half: how to use this playbook.**"):s92.find("**Bottom half:")]
    check("B1 section 9.2's top half says a door never tells the reader to scan a long playbook whole",
          "⛔ **A door never tells the reader to scan a long playbook whole.**" in top, "missing from the top half")
    flat = " ".join(top.split())
    wanted = ['routing table, "Doing what, read which sections"', "one row per kind of task",
              "named once, above the table", "search that log for the action at hand",
              "a newer entry can correct an older section",
              "The table routes, it does not summarise: no rule is copied out of the playbook into it."]
    lost = [w for w in wanted if w not in flat]
    check("B1 the rule carries the table, the once-named sections, the addenda search and routes-not-summarises",
          not lost, lost)
    check("B1 the threshold is more than 500 lines or a dated addenda log",
          all(t in flat for t in THRESHOLD) and "more than 500 lines" in flat, flat[-200:])

    log = DOCTRINE[DOCTRINE.find("## Revision log"):]
    check("B2 the revision log's line names the routing table", "a routing table in the top half" in log, "missing")
    check("B2 the log is still one dated line, as the earlier changes left it",
          len(re.findall(r"^- \*\*", log, re.M)) == 1, "the log grew a second line")
    check("B2 doctrine_version did not move", re.search(r"^doctrine_version: 4$", DOCTRINE, re.M)
          and "`doctrine_version: 4` in the frontmatter" in log, "moved")

    guide = NOTES[NOTES.find("## Playbook-Guide.md"):NOTES.find("## Brief.md")]
    check("B3 the door template carries the table's shape and its two columns",
          "| Doing what | Read which sections |" in guide and "Every task reads:" in guide, "missing")
    check("B3 it says the threshold, the addenda search and routes-not-summarises",
          all(t in guide for t in THRESHOLD) and "search the" in guide
          and "The table routes, it does not summarise" in guide, "missing")
    check("B3 the four beats and the two halves of the door are untouched",
          all(h in guide for h in ("## Read this before working, in this order", "## How we do this work",
                                   "## What we have learned", "## Recent runs"))
          and "| What came out | What I expect | When it counts | What happened | So |" in guide, "a door heading moved")

    sec = section(METHOD, "## A long playbook gets a routing table in its door")
    check("B4 the method builder has the routing table section", bool(sec), "section missing")
    check("B4 it checks by the same threshold and offers once", all(t in sec for t in THRESHOLD)
          and "**Offer it, once.**" in sec, "missing")
    check("B4 the table is written on the owner's yes, routes and never summarises, bottom half untouched",
          "The owner sees the actual top half and says yes before it is written" in sec
          and "⛔ **The table routes, it does not summarise.**" in sec
          and "You do not touch the bottom half" in sec, "missing")
    check("B4 it names the once-read sections, the per-task rows and the addenda search",
          "Every task reads:" in sec and '"Doing what, read which sections": one row per kind of task' in sec
          and "search that log for the action at hand" in sec, "missing")
    check("B4 both playbook branches reach the section",
          METHOD.count("offer the routing table") + METHOD.count("with the routing table offered") >= 2, "a branch does not")
    check("B4 the method builder still sends every other part of the door to the template",
          "⛔ **Never write a door from memory or from an example in this file.**" in METHOD, "missing")

    one = MAINT[MAINT.find("1. **Doors and the directory, four things at once.**"):MAINT.find("    1b. **Playbook folders")]
    check("B5 maintenance check 1 names a long playbook whose door has no table as a proposal, never an error",
          "⭐ **A long playbook whose door has no routing table is a proposal, never an error.**" in one, "missing")
    check("B5 it uses the same threshold, sends the writing to the method builder and drafts nothing itself",
          all(t in one for t in ("500 lines", "dated addenda log")) and "`breakthrough-method-builder`" in one
          and "Do not draft the table in this pass" in one, "missing")
    check("B5 check 1 is a Full check, so the proposal is made in the full pass",
          tier_rows().get("1", [("", "")])[0][0] == "Full", "check 1 is not Full")

    numbers = set()
    for name, src in (("doctrine", DOCTRINE), ("notes", NOTES), ("method", METHOD), ("maintenance", MAINT)):
        for m in re.finditer(r"more than (\d+) lines", src, re.I):
            numbers.add((name, m.group(1)))
        if re.search(r"about \d+ lines", src, re.I):
            numbers.add((name, "about"))
    check("B6 every file says more than 500 lines, none says about",
          {n for _, n in numbers} == {"500"} and len(numbers) == 4, sorted(numbers))


def c_law_and_home():
    guard = text("skills/breakthrough-vault-guardian/SKILL.md")
    check("C1 the guardian finds the revision log in the doctrine or in the file its heading points to",
          "points to a file of its own, in that file" in guard, "missing")
    check("C2 it searches the whole doctrine for the old wording before proposing",
          "**Then search the whole doctrine for the thing being changed**" in guard, "missing")
    check("C3 an amendment replaces the old text, and only the log keeps what it said",
          "**An amendment replaces the old text, it never sits beside it.**" in guard, "missing")
    sec = section(MAINT, TIERS_H)
    check("C4 the short pass carries the projects Home.md does not name",
          "for the directory (projects `Home.md` does not name)" in sec, "missing")
    check("C5 check 1 (d) keeps the rest of the directory audit, in both directions",
          "are still check 1 (d)'s, in the full pass" in MAINT and "**in both directions**" in MAINT, "missing")


def hygiene():
    bad = []
    blocks = [
        ("maintenance.md tiers", section(MAINT, TIERS_H)),
        ("maintenance.md stamp", MAINT[MAINT.find("16. **Stamp"):MAINT.find("17. **`CLAUDE.md`")]),
        ("method builder section", section(METHOD, "## A long playbook gets a routing table in its door")),
        ("doctrine 9.2 top half", DOCTRINE[DOCTRINE.find("**Top half: how to use this playbook.**"):DOCTRINE.find("**Bottom half:")]),
    ]
    for name, block in blocks:
        for line in block.splitlines():
            if line.lstrip().startswith("|---"):
                continue
            if "\u2014" in line or " -- " in line or re.search(r"\w - \w", line):
                bad.append((name, line.strip()[:70]))
    check("H no em dash, spaced double hyphen or spaced hyphen in the new passages", not bad, bad[:3])


code, head = git("rev-parse", "HEAD")
print("commit      %s" % (head.strip() if code == 0 else "unknown (git could not say)"))
code, dirty = git("status", "--porcelain")
if code != 0:
    print("working tree unknown (git could not say)")
else:
    lines = [ln for ln in dirty.splitlines() if ln.strip()]
    print("working tree %s" % ("clean" if not lines else "NOT clean: %d path(s) changed or untracked" % len(lines)))
print()

for part in (a_tiers, a_stamp, a_safety, a_followups, a_checkup, b_routing, c_law_and_home, hygiene):
    try:
        part()
    except Exception as exc:  # noqa: BLE001 - one part that crashes on a base is a failure, the rest still run
        check("%s ran" % part.__name__, False, "%s: %s" % (exc.__class__.__name__, exc))

n, ok = len(RESULTS), sum(RESULTS)
print("\n%d checks, %d passed, %d failed" % (n, ok, n - ok))
sys.exit(0 if ok == n else 1)
