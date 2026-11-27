#!/usr/bin/env python3
"""
family-accept.py - acceptance for HCOS step 14: the methodology family rule
"earned or received" in the product repo.

WHAT THIS PINS
    On 2026-11-10 the owner ruled that `04_Methodology` holds pages that are
    either EARNED (worked out by the owner) or RECEIVED (from a predecessor at
    handover, a book, a teacher), each page landing only on the owner's yes for
    that one page, and that his vault and the product templates change
    together. His vault already has it. This harness pins the product half:

      G  the law as the shipped readers see it: section 8 of the doctrine
         template, loaded through scripts/doctrine_schema.py, declares
         `received_from` optional on lesson, method and playbook and on no
         other shape; and the shipped frontmatter guard (a path-injected copy
         of scripts/fm-guard-hook.sh, run against a throwaway vault built from
         the templates) lets a received draft through, flags `received_from`
         on any other family as undeclared, and still blocks a received page
         that drops `confirmed_by_owner`.
      W  the words: the doctrine's law 4, section 1, section 7; the CLAUDE and
         command-base templates; the note templates' comments; capture; the
         scaffold spec; the guardian reference; method-builder's received-page
         path; and maintenance, which never lands a page in 04_Methodology
         inside a batch ruling ("accept all" is what law 4 says does not count).
      P  (only with --vault) parity with the owner's own vault, read only: the
         passages the 2026-11-10 revision touched must match word for word,
         except the one deviation the master accepted (section 1 says
         method-builder carries out "all three" proposers, the vault "the
         first two", because the product gave it the received-page path).

    Station 5's acceptance (dev/station5-accept.py, block H) pins some of the
    same words from the Station 5 side; this file is the step's own harness
    and adds the readers (G), maintenance, and the vault parity.

RUN
    $ python3 dev/family-accept.py
    $ python3 dev/family-accept.py --vault /path/to/owner/vault   # adds P

    Offline. Writes only into a temp dir it deletes. Reads the vault, never
    writes it. Exit 0 = every check passed; 1 = a failure.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAY = ROOT / "my-second-brain"
DOCTRINE_T = PAY / "templates" / "structure-doctrine.template.md"
CLAUDE_T = PAY / "templates" / "CLAUDE.template.md"
CB_T = PAY / "templates" / "command-base-SKILL.template.md"
NOTES_T = PAY / "templates" / "note-templates.md"
CAPTURE = PAY / "modes" / "capture.md"
MAINT = PAY / "modes" / "maintenance.md"
SCAFFOLD = PAY / "references" / "scaffold-spec.md"
GUARD_REF = PAY / "skills" / "breakthrough-vault-guardian" / "references" / "what-each-rule-guards.md"
MB = PAY / "skills" / "breakthrough-method-builder" / "SKILL.md"
HOOK = PAY / "scripts" / "fm-guard-hook.sh"
SCRIPTS = PAY / "scripts"

TOUCHED = [DOCTRINE_T, CLAUDE_T, CB_T, NOTES_T, CAPTURE, MAINT, SCAFFOLD, GUARD_REF, MB]
METHODOLOGY = {"lesson", "method", "playbook"}

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  (" + detail + ")") if (detail and not ok) else ""))


def read(p):
    return Path(p).read_text(encoding="utf-8")


def line_with(text, needle):
    for ln in text.splitlines():
        if needle in ln:
            return ln
    return None


def section(text, heading):
    """Body under a markdown heading, up to the next heading of the same or higher level."""
    lines = text.splitlines()
    level = len(heading) - len(heading.lstrip("#"))
    out, on = [], False
    for ln in lines:
        if on:
            m = re.match(r"^(#+) ", ln)
            if m and len(m.group(1)) <= level:
                break
            out.append(ln)
        elif ln.startswith(heading):
            on = True
    return "\n".join(out) if on else None


# ---------------------------------------------------------------------------
# G: the shipped readers
# ---------------------------------------------------------------------------
def fill_placeholders(text):
    return (text.replace("{{BUSINESS_TAG}}", "acme").replace("{{BUSINESS}}", "Acme")
            .replace("{{YOUR_NAME}}", "Test Owner").replace("{{DATE}}", "2026-11-18")
            .replace("{{VAULT_PATH}}", "/tmp/not-a-vault"))


def run_guard(hook, vault, rel, content):
    payload = {"tool_name": "Write",
               "tool_input": {"file_path": str(vault / rel), "content": content}}
    p = subprocess.run([str(hook)], input=json.dumps(payload), capture_output=True,
                       text=True, timeout=60)
    return p.returncode, p.stdout + p.stderr


def fm(**kv):
    lines = ["---"]
    for k, v in kv.items():
        lines.append("%s: %s" % (k, v))
    lines.append("---")
    return "\n".join(lines) + "\n\n# Draft\n"


def block_g():
    tmp = Path(tempfile.mkdtemp(prefix="family-accept-"))
    try:
        vault = tmp / "vault"
        (vault / "99_Meta").mkdir(parents=True)
        (vault / "00_Inbox").mkdir()
        (vault / "99_Meta" / "structure-doctrine.md").write_text(
            fill_placeholders(read(DOCTRINE_T)), encoding="utf-8")

        sys.path.insert(0, str(SCRIPTS))
        import doctrine_schema  # the reader the product ships
        schema = doctrine_schema.load_schema(str(vault))
        holders = sorted(s.name for s in schema.specs.values() if "received_from" in s.optional)
        required_anywhere = sorted(s.name for s in schema.specs.values() if "received_from" in s.required)
        fams = {name.split(".")[-1] for name in holders}
        check("G1 shipped reader: received_from is optional on lesson, method, playbook",
              fams == METHODOLOGY, "found on %s" % holders)
        check("G2 shipped reader: received_from is required nowhere and on no other shape",
              not required_anywhere and len(holders) == 3, "required on %s" % required_anywhere)
        conf = sorted(s.name for s in schema.specs.values() if "confirmed_by_owner" in s.required)
        check("G3 confirmed_by_owner still required on all three methodology shapes",
              {n.split(".")[-1] for n in conf} >= METHODOLOGY, "required on %s" % conf)

        hook = tmp / "fm-guard.sh"
        src = read(HOOK)
        src = src.replace('MSB_VAULT_PATHS="__MSB_VAULT_PATHS__"', 'MSB_VAULT_PATHS="%s"' % vault)
        src = src.replace('MSB_SKILL_DIR="__MSB_SKILL_DIR__"', 'MSB_SKILL_DIR="%s"' % PAY)
        hook.write_text(src, encoding="utf-8")
        hook.chmod(0o755)

        # Sanity: the guard reads the law (an undeclared type is refused).
        rc, out = run_guard(hook, vault, "00_Inbox/Probe.md", fm(type="not-a-family-at-all", status="active"))
        check("G4 guard copy reads section 8 live (undeclared type blocked)", rc == 2, "rc=%s" % rc)

        rf = '"Former Head of Sales (handover 2026-11)"'
        cases = [
            ("G5 a received Method draft passes, received_from not flagged",
             "00_Inbox/quoting-a-renovation-method.md",
             fm(type="method", lane="deliver", status="active", confirmed_by_owner="false",
                received_from=rf), 0),
            ("G6 a received Playbook draft passes, received_from not flagged",
             "00_Inbox/quoting-a-renovation-playbook.md",
             fm(type="playbook", lane="deliver", status="forming", confirmed_by_owner="false",
                references="[]", received_from='"The E-Myth Revisited (book)"'), 0),
            ("G7 a received Lesson draft passes, received_from not flagged",
             "00_Inbox/supplier-ghosted-after-deposit-lesson.md",
             fm(type="lesson", date="2026-03-02", source='"the March showroom fit-out"',
                lane="deliver", confirmed_by_owner="false", received_from=rf), 0),
        ]
        for name, rel, content, want in cases:
            rc, out = run_guard(hook, vault, rel, content)
            flagged = "received_from" in out and "has not declared" in out
            check(name, rc == want and not flagged, "rc=%s flagged=%s" % (rc, flagged))

        rc, out = run_guard(hook, vault, "00_Inbox/Inherited-Client.md",
                            fm(type="client", status="active", received_from=rf))
        flagged = "received_from" in out and "has not declared" in out
        check("G8 received_from on a non-methodology family is flagged as undeclared",
              rc == 0 and flagged, "rc=%s flagged=%s" % (rc, flagged))

        rc, out = run_guard(hook, vault, "00_Inbox/no-yes-method.md",
                            fm(type="method", lane="deliver", status="active", received_from=rf))
        check("G9 a received Method without confirmed_by_owner is blocked", rc == 2, "rc=%s" % rc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# W: the words
# ---------------------------------------------------------------------------
def block_w():
    d = read(DOCTRINE_T)
    law4 = line_with(d, "4. **`04_Methodology` holds only what its owner approved, page by page.**") or ""
    check("W1 law 4: earned or received, one yes per page, never accept all, never the machine",
          all(s in law4 for s in ("**earned**", "**received**", "said out loud for that one page",
                                  'never "accept all"', "never the machine by itself",
                                  "`received_from:`", "arrives unconfirmed")))
    s1 = line_with(d, "- `04_Methodology/`: `Lessons/ Playbooks/`") or ""
    check("W2 section 1: three proposers, a received page among them, method-builder carries them",
          "a handover or an adoption that brings a received page" in s1
          and "`breakthrough-method-builder` carries out all three" in s1)
    les = line_with(d, "- **Lesson = a pit.**") or ""
    met = line_with(d, "- **Method = one move of yours, written down.**") or ""
    pla = line_with(d, "- **Playbook = judgment composed.**") or ""
    check("W3 section 7: a Lesson is received only from a predecessor",
          "A Lesson can be received only from a predecessor at handover" in les)
    check("W4 section 7: a received Method is the owner's on their yes and carries received_from",
          "A Method received from someone else" in met and "`received_from:`" in met)
    check("W5 section 7: a received Playbook; a book's summary is a resource",
          "**A playbook can also be received**" in pla and "is a resource" in pla)
    check("W6 doctrine stays v4 (doctrine_version unchanged by an optional key)",
          re.search(r"^doctrine_version: 4$", d, re.M) is not None)

    c = read(CLAUDE_T)
    check("W7 CLAUDE template: earned or received, owner's yes per page, AI never on its own",
          "It can be earned (worked out here) or received (from a predecessor at handover, a book, a teacher)" in c
          and "AI never writes there on its own" in c)
    cb = read(CB_T)
    r6 = line_with(cb, "6. ⛔ **`04_Methodology` holds only what {{YOUR_NAME}} approved, page by page.**") or ""
    check("W8 command base rule 6: a received page lands one page one yes, not this skill's job",
          "one page and one yes" in r6 and "bringing one in is not this skill's job" in r6)

    n = read(NOTES_T)
    check("W9 note templates: received_from taught in comments only, never a frontmatter line",
          n.count("received_from:") >= 3 and not re.search(r"^received_from:", n, re.M))
    check("W10 note templates: a book or a teacher never gives a lesson",
          "A book or a teacher\n  never gives you a lesson" in n)

    cap = read(CAPTURE)
    check("W11 capture: a received page met during a move-in parks in 00_Inbox/",
          "a received page that turns up during a move-in is parked in `00_Inbox/`" in cap)
    sc = read(SCAFFOLD)
    check("W12 scaffold spec: Home's methodology line says earned or received, on your yes",
          "earned here or received from someone else, and only ever on your yes for that page" in sc
          and "earned or received (§4, law 4)" in sc)
    g = read(GUARD_REF)
    check("W13 guardian reference: received_from on all three shapes, and its own row",
          g.count("received_from]") >= 3 and "| `received_from` (also on `process.method` and `process.playbook`)" in g)

    mb = read(MB)
    sec = section(mb, "## Writing a received page in") or ""
    check("W14 method-builder: the received-page path exists",
          bool(sec) and "Only on the owner's ask, and only for pages they name" in sec)
    check("W15 method-builder: drafts in 00_Inbox with received_from and confirmed_by_owner false",
          "Draft it in `00_Inbox/`, never in the layer" in sec and "`confirmed_by_owner: false`" in sec)
    check("W16 method-builder: never on its own initiative, one page per yes",
          "Never on your own initiative" in sec and "one page per yes" in mb)
    desc = re.search(r"^description: >\n((?:  .*\n)+)", mb, re.M)
    dlen = len(" ".join(x.strip() for x in desc.group(1).splitlines())) if desc else 99999
    check("W17 method-builder description names the received page and stays under 1024 chars",
          desc is not None and "RECEIVED" in desc.group(1) and dlen <= 1024, "len=%s" % dlen)

    m = read(MAINT)
    check("W18 maintenance: a move into 04_Methodology is never in a batch ruling",
          "A move INTO `04_Methodology/` is never part of a batch ruling" in m
          and 'left out of "fix all" and "fix by group" by name' in m)
    pres = section(m, "## How to present it") or ""
    check("W19 maintenance: the ONE ruling names that exception",
          "a move into `04_Methodology/` (check 12)" in pres)

    stale = [str(p.relative_to(ROOT)) for p in PAY.rglob("*.md")
             if re.search(r"never captured|earned, never", read(p))]
    check("W20 no payload file still says methodology is earned, never captured", not stale, ", ".join(stale))
    # Scoped to the lines that carry this rule. Two older lines in these files
    # already run past 2000 characters (the doctrine's Lesson definition and the
    # scaffold spec's progress-key paragraph); they predate this rule and are
    # reported to the master rather than rewritten here.
    long_lines = []
    for p in TOUCHED:
        for i, ln in enumerate(read(p).splitlines(), 1):
            if len(ln) >= 2000 and re.search(r"received|04_Methodology/` is never part", ln, re.I):
                long_lines.append("%s:%d" % (p.name, i))
    check("W21 every line that carries this rule is under 2000 characters",
          not long_lines, ", ".join(long_lines))


# ---------------------------------------------------------------------------
# P: parity with the owner's vault (read only)
# ---------------------------------------------------------------------------
def block_p(vault, owner_name):
    v = Path(vault)
    vd = read(v / "99_Meta" / "structure-doctrine.md")
    td = read(DOCTRINE_T)

    def same_line(name, needle, tv=td, vv=vd, swap=None):
        a, b = line_with(tv, needle), line_with(vv, needle)
        if swap and a:
            for x, y in swap:
                a = a.replace(x, y)
        check(name, a is not None and a == b, "template and vault differ" if a and b else "passage missing")

    same_line("P1 law 4 matches the vault word for word",
              "4. **`04_Methodology` holds only what its owner approved, page by page.**")
    same_line("P2 section 1 matches the vault, but for the accepted 'all three' deviation",
              "- `04_Methodology/`: `Lessons/ Playbooks/`",
              swap=[("carries out all three", "carries out the first two")])
    same_line("P3 section 7 Method matches the vault", "- **Method = one move of yours, written down.**")
    same_line("P4 section 7 Playbook matches the vault", "- **Playbook = judgment composed.**")
    tl, vl = line_with(td, "- **Lesson = a pit.**") or "", line_with(vd, "- **Lesson = a pit.**") or ""
    probe = "A Lesson can be received only from a predecessor at handover"
    tsent = tl[tl.find(probe):].split(". ")[0] if probe in tl else None
    vsent = vl[vl.find(probe):].split(". ")[0] if probe in vl else None
    check("P5 section 7 Lesson's received sentence matches the vault", tsent and tsent == vsent)

    def s8_comment(text):
        i = text.find("# `received_from` (lesson, method, playbook)")
        if i < 0:
            return None
        out = []
        for ln in text[i:].splitlines():
            s = ln.strip()
            if not s.startswith("#"):
                break
            out.append(s)
        return out
    check("P6 section 8 received_from comment matches the vault", s8_comment(td) and s8_comment(td) == s8_comment(vd))
    for fam in ("method", "playbook", "lesson"):
        rx = r"^    %s: +\{[^}]*\}" % fam
        a = re.search(rx, td, re.M | re.S)
        b = re.search(rx, vd, re.M | re.S)
        check("P7 section 8 %s shape matches the vault" % fam,
              a and b and re.sub(r"\s+", " ", a.group(0)) == re.sub(r"\s+", " ", b.group(0)))

    needle = "**`04_Methodology` holds only what the owner approved, page by page.**"
    same_line("P8 CLAUDE template bullet matches the vault's CLAUDE.md", needle,
              tv=read(CLAUDE_T), vv=read(v / "CLAUDE.md"))
    vcb = v / "99_Meta" / "Skills" / "breakthrough-command-base" / "SKILL.md"
    if vcb.exists():
        a = line_with(read(CB_T), "6. ⛔ **`04_Methodology` holds only what {{YOUR_NAME}} approved")
        b = line_with(read(vcb), "6. ⛔ **`04_Methodology` holds only what %s approved" % owner_name)
        check("P9 command base rule 6 matches the vault's, name aside",
              a and b and a.replace("{{YOUR_NAME}}", owner_name) == b)
    else:
        check("P9 command base rule 6 matches the vault's, name aside", False, "vault command base not found")

    nt = read(NOTES_T)
    for fam, probe in (("Lesson", "The one exception to \"the session the pit happened in\""),
                       ("Method", "Received from someone else (a predecessor, a book, a teacher)?"),
                       ("Playbook", "A playbook RECEIVED from someone else (doctrine §7)")):
        vt = v / "99_Meta" / "Templates" / ("%s.md" % fam)
        if not vt.exists():
            check("P10 %s template comment matches the vault" % fam, False, "vault template missing")
            continue
        vtext = read(vt)

        def chunk(text):
            i = text.find(probe)
            if i < 0:
                return None
            j = text.find("-->", i)
            return text[i:j if j >= 0 else i + 400].rstrip()
        check("P10 %s template comment matches the vault" % fam, chunk(nt) and chunk(nt) == chunk(vtext))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", help="the owner's vault, read only; adds the parity block P")
    ap.add_argument("--owner-name", default="Owner",
                    help="the name the vault's command base uses where the template has {{YOUR_NAME}}")
    a = ap.parse_args()
    block_g()
    block_w()
    if a.vault:
        block_p(a.vault, a.owner_name)
    else:
        print("SKIP  P (parity with the owner's vault): pass --vault to run it")
    failed = [r for r in results if not r[1]]
    print("\n%d/%d passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
