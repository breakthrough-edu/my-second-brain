#!/usr/bin/env python3
"""
print-standalone-schema-design.py - print the Base schema design skill from the
payload into the public `breakthrough-database-skills` repo, whole.

WHAT THIS IS
    From v5.0 the source of `breakthrough-base-schema-design` lives in this
    payload, at `my-second-brain/skills/breakthrough-base-schema-design/`
    (ruled 2026-11-13, Plan U33), so Station 6's entry that reads an SOP and
    the SOP format it reads change in one commit. The public repo
    `breakthrough-edu/breakthrough-database-skills` keeps publishing it for
    owners who installed it from there, and its copy is never edited by hand:
    at every release this script replaces that one skill folder with the
    payload's, file for file.

    It touches only `<target>/breakthrough-base-schema-design/`. The other
    skill in that repo, `breakthrough-database-to-dashboard`, still lives
    there and is never touched; nor are the repo's README, LICENSE and
    .gitignore. It never commits, tags or pushes: the release session reviews
    the diff and does that itself (and the README says the folder is printed,
    U33).

USAGE
    python3 dev/print-standalone-schema-design.py --target <database-skills clone>
    python3 dev/print-standalone-schema-design.py --target <clone> --check

    --check  print what would change and exit 1 if anything would; writes
             nothing. A clean result means the public copy is the payload.
    --force  print even when the target's working tree has uncommitted
             changes (they would be mixed into the release diff otherwise).

EXIT CODES
    0  printed, or (--check) already identical
    1  (--check) the public copy differs from the payload
    2  the target is not a breakthrough-database-skills clone, or it has
       uncommitted changes
"""

import argparse
import filecmp
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
NAME = "breakthrough-base-schema-design"
SOURCE = os.path.join(REPO, "my-second-brain", "skills", NAME)
SIBLING = "breakthrough-database-to-dashboard"  # stays in the public repo, never touched
IGNORE = ("__pycache__", ".DS_Store")


def files_under(root):
    out = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE]
        for f in filenames:
            if f in IGNORE or f.endswith(".pyc"):
                continue
            out.add(os.path.relpath(os.path.join(dirpath, f), root))
    return out


def diff(src, dst):
    a, b = files_under(src), files_under(dst) if os.path.isdir(dst) else set()
    added = sorted(a - b)
    removed = sorted(b - a)
    changed = sorted(f for f in a & b if not filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False))
    return added, changed, removed


def main(argv=None):
    ap = argparse.ArgumentParser(description="Print the payload's Base schema design skill into breakthrough-database-skills, whole.")
    ap.add_argument("--target", required=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    target = os.path.abspath(args.target)
    dst = os.path.join(target, NAME)
    if not os.path.isfile(os.path.join(dst, "SKILL.md")) or not os.path.isfile(os.path.join(target, SIBLING, "SKILL.md")):
        print("not a breakthrough-database-skills clone: need %s/SKILL.md and %s/SKILL.md under %s"
              % (NAME, SIBLING, target), file=sys.stderr)
        return 2
    if not os.path.isfile(os.path.join(SOURCE, "SKILL.md")):
        print("no payload copy at %s" % SOURCE, file=sys.stderr)
        return 2
    added, changed, removed = diff(SOURCE, dst)
    for tag, items in (("add", added), ("change", changed), ("remove", removed)):
        for f in items:
            print("%-7s %s/%s" % (tag, NAME, f))
    if args.check:
        if added or changed or removed:
            print("the public copy differs from the payload: %d to add, %d to change, %d to remove" % (len(added), len(changed), len(removed)))
            return 1
        print("the public copy is identical to the payload")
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
    a2, c2, r2 = diff(SOURCE, dst)
    if a2 or c2 or r2:
        print("read-back failed: the printed copy still differs", file=sys.stderr)
        return 2
    print("printed %s: %d added, %d changed, %d removed; read back identical. Review the diff in %s, then commit there." % (
        NAME, len(added), len(changed), len(removed), target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
