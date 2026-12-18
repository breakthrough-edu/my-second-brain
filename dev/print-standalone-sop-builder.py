#!/usr/bin/env python3
"""
print-standalone-sop-builder.py - print the SOP Builder from the payload into
its standalone repo, whole.

WHAT THIS IS
    From v5.0 the source of `breakthrough-sop-builder` lives in this payload,
    at `my-second-brain/skills/breakthrough-sop-builder/`. The standalone repo
    `breakthrough-edu/breakthrough-sop-builder` stays public for owners who
    have no vault, and it is never edited by hand: at every release this
    script replaces its skill folder with the payload's, file for file
    (ruled 2026-11-11, two repos, point 5).

    It touches only `<target>/breakthrough-sop-builder/`. The standalone
    repo's own front page, LICENSE and .gitignore are left alone. It never
    commits, tags or pushes: the release session reviews the diff and does
    that itself.

    The standalone works with no vault, so it must carry everything the
    canvas needs on its own: `canvas/` (the page template, the Copy format,
    the schema and the shipped example), `scripts/sopboard.py` (which writes
    and reads the canvas) beside `scripts/sopflow.py`, the two retired hook
    stubs an old Codex hooks.json may still name, and the references the
    rules and the method read. A payload missing any of them is refused
    before anything is written (REQUIRED). What left the product is never
    printed, even while the payload still holds it, and a standalone that
    has it is told to remove it (RETIRED): the old map template
    (`references/flow-template.html`, ruling U44) and, from v5.6.0, the
    Studio's page, server and session verbs.

USAGE
    python3 dev/print-standalone-sop-builder.py --target <standalone clone>
    python3 dev/print-standalone-sop-builder.py --target <standalone clone> --check

    --check  print what would change and exit 1 if anything would; writes
             nothing. A clean result means the standalone copy is the payload.
    --force  print even when the target's working tree has uncommitted
             changes (they would be mixed into the release diff otherwise).

EXIT CODES
    0  printed, or (--check) already identical
    1  (--check) the standalone copy differs from the payload
    2  the target is not a standalone clone, it has uncommitted changes, or
       the payload is missing a REQUIRED file
"""

import argparse
import filecmp
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SOURCE = os.path.join(REPO, "my-second-brain", "skills", "breakthrough-sop-builder")
NAME = "breakthrough-sop-builder"
IGNORE = ("__pycache__", ".DS_Store")
# What a vault-less owner's canvas cannot run without (contract 1, 8, 12.7; v5.6.0)
REQUIRED = (
    "SKILL.md",
    "scripts/sopflow.py", "scripts/sopboard.py",
    "canvas/template.html", "canvas/COPY-FORMAT.md", "canvas/board.schema.json", "canvas/example-board.json",
    "studio/hooks/stop_listen.py", "studio/hooks/turn_start.py",
    "references/rules.json", "references/duty-labels.json", "references/platforms.json", "references/resolve-method.md",
)
# Left the product: never printed, removed from the standalone (U44; the Studio, v5.6.0)
RETIRED = ("references/flow-template.html", "studio/index.html", "studio/server.py", "studio/studio.py",
           "studio/board.schema.json", "studio/example-board.json")


def files_under(root, skip=()):
    out = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE]
        for f in filenames:
            if f in IGNORE or f.endswith(".pyc"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, f), root)
            if rel.replace(os.sep, "/") in skip:
                continue
            out.add(rel)
    return out


def diff(src, dst):
    a, b = files_under(src, RETIRED), files_under(dst) if os.path.isdir(dst) else set()
    added = sorted(a - b)
    removed = sorted(b - a)
    changed = sorted(f for f in a & b if not filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False))
    return added, changed, removed


def main(argv=None):
    ap = argparse.ArgumentParser(description="Print the payload's SOP Builder into the standalone repo, whole.")
    ap.add_argument("--target", required=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    target = os.path.abspath(args.target)
    dst = os.path.join(target, NAME)
    if not os.path.isfile(os.path.join(dst, "SKILL.md")):
        print("not a standalone clone: no %s/SKILL.md under %s" % (NAME, target), file=sys.stderr)
        return 2
    if not os.path.isfile(os.path.join(SOURCE, "SKILL.md")):
        print("no payload copy at %s" % SOURCE, file=sys.stderr)
        return 2
    missing = [f for f in REQUIRED if not os.path.isfile(os.path.join(SOURCE, f))]
    if missing:
        print("the payload is missing what the standalone needs to run with no vault: %s" % ", ".join(missing), file=sys.stderr)
        return 2
    added, changed, removed = diff(SOURCE, dst)
    for tag, items in (("add", added), ("change", changed), ("remove", removed)):
        for f in items:
            print("%-7s %s/%s" % (tag, NAME, f))
    if args.check:
        if added or changed or removed:
            print("standalone differs from the payload: %d to add, %d to change, %d to remove" % (len(added), len(changed), len(removed)))
            return 1
        print("standalone is identical to the payload")
        return 0
    if os.path.isdir(os.path.join(target, ".git")) and not args.force:
        st = subprocess.run(["git", "-C", target, "status", "--porcelain"], capture_output=True, text=True)
        if st.stdout.strip():
            print("the target has uncommitted changes; commit or stash them first, or pass --force", file=sys.stderr)
            return 2
    if not (added or changed or removed):
        print("nothing to print: already identical")
        return 0
    # whole replacement: the folder becomes the payload's, nothing kept from before
    shutil.rmtree(dst)
    shutil.copytree(SOURCE, dst, ignore=shutil.ignore_patterns(*IGNORE, "*.pyc"))
    for f in RETIRED:
        if os.path.isfile(os.path.join(dst, f)):
            os.remove(os.path.join(dst, f))
    a2, c2, r2 = diff(SOURCE, dst)
    if a2 or c2 or r2:
        print("read-back failed: the printed copy still differs", file=sys.stderr)
        return 2
    print("printed %s: %d added, %d changed, %d removed; read back identical. Review the diff in %s, then commit there." % (
        NAME, len(added), len(changed), len(removed), target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
