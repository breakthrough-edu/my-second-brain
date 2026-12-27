#!/usr/bin/env python3
"""
checkup.py: the machine-enforcement counterpart to the human Distill/Tidy pass.

WHAT IT IS
    A read-only vault linter. It inspects a My Second Brain vault and prints a
    report grouped by severity. It is the mechanical half of the weekly Tidy
    ritual (modes/distill.md, Half 1): the checks a script can run every time,
    so the human distill can spend its attention on judgment instead of hygiene.

READ-ONLY, ALWAYS
    This script NEVER modifies, moves, renames, or deletes anything in any
    vault. It opens files for reading only. There is not a single write to the
    target vault anywhere in this file. It reports; the owner (or the Distill
    mode) decides what to fix.

PUBLIC, GENERIC BY DESIGN
    This ships in a public skill, so it hardcodes no single owner's private
    conventions (no private folder names, client names, or private frontmatter
    schema). It ships sensible generic defaults drawn from the skill's own
    documented structure (references/scaffold-spec.md, templates/), and resolves
    every vault-specific setting (room whitelist, required meta files, tag
    vocabulary, staleness thresholds) at runtime from two places only:

      1. The vault's own control files, where the setting has one
         (tag vocabulary from `99_Meta/tagging-vocabulary.md`, staleness dates
         from `99_Meta/maintenance-state.md`).
      2. Generic built-in defaults.

    THE RECORD SCHEMA IS NOT IN THAT LIST, and that is the point. It is read on
    every run out of section 8 of the vault's own `99_Meta/structure-doctrine.md`
    by scripts/doctrine_schema.py. No copy of a family, a required key or a
    closed list exists in this file.

DEGRADING, AND THE ONE WAY IT MAY NOT
    A check whose input is genuinely absent skips with a note. But a check that
    could not run when it SHOULD have (the schema unreadable, PyYAML missing, a
    check crashing) reports an ERROR and says so in the summary banner. Zero
    findings is what a healthy vault looks like, so no failure is allowed to
    dress itself up as one.

USAGE
    python3 checkup.py /path/to/vault
    python3 checkup.py /path/to/vault --json

    Exit code is 0 even when problems are found (report-only). It is non-zero
    only when the vault itself cannot be read (bad path).

Python 3 standard library, plus PyYAML for reading section 8, which ships in
scripts/vendor/ for an interpreter that has none. That single dependency is
argued in scripts/doctrine_schema.py; a copy that will not load is loud.
"""

import argparse
import datetime as _dt
import json
import os
import re
import sys
import unicodedata

# The section 8 reader, which lives beside this file in the skill payload.
# Imported by path rather than by name so that running this script from any
# working directory still finds its sibling.
# ⛔ Read-only includes the interpreter's own bytecode cache. Without this
# line, importing the sibling module leaves a __pycache__ folder beside the
# installed skill on every run, which is a write this file promises not to make.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import doctrine_schema
except ImportError as _e:  # the payload was split up; say so, do not limp on
    doctrine_schema = None
    _DOCTRINE_IMPORT_ERROR = str(_e)
else:
    _DOCTRINE_IMPORT_ERROR = None

# --------------------------------------------------------------------------
# Generic built-in defaults. NONE of these are private to any one owner; they
# come straight from the skill's documented scaffold (references/scaffold-spec.md).
# There is no config file and no override flag, so these are the values every
# run uses.
# --------------------------------------------------------------------------
DEFAULTS = {
    # A top-level entry is an expected "room" if its name matches this pattern
    # (the numbered-room convention: two digits, an underscore, then a name, so
    # 00_Inbox, 01_Daily, 99_Meta and any business wing all match). Anything
    # else at the top level is surfaced.
    "room_pattern": r"^\d{2}_[A-Za-z]",
    # Extra top-level names that are allowed even though they do not match the
    # room pattern. Default covers the one file the scaffold writes to root.
    "allowed_rooms": ["CLAUDE.md"],
    # Extra top-level entries never worth reporting, beyond the ones the room
    # check already drops. ⛔ Empty on purpose: the room check skips every
    # dot-prefixed name outright, so the tool/OS clutter this used to list
    # (.git, .obsidian, .DS_Store and friends) was never once reached from here.
    "ignore": [],
    # Directory names that mean "a package manager put a dependency tree here".
    # A vault is a folder of prose; one of these inside it is always an accident,
    # and always an expensive one (see check_dependency_trees for why).
    "dependency_dirs": ["node_modules", "vendor", "site-packages", ".venv", "venv"],
    # The system control area and the files the scaffold guarantees live in it.
    # This is the WHOLE list that references/scaffold-spec.md's tree writes, not
    # a sample of it. A sample was the earlier shape, and it meant a vault could
    # be missing most of its own control files and the checker would still call
    # that fine; any file a newer product generation added would go unnoticed on
    # every older vault forever.
    "meta_dir": "99_Meta",
    "required_meta_files": [
        "structure-doctrine.md",
        "tagging-vocabulary.md",
        "filing-log.md",
        "bootstrap-progress.md",
        "capture-progress.md",
        "maintenance-state.md",
        "memory.md",
        "profile.md",
        "capture-buffer.md",
    ],
    # Record-schema.
    #
    # SOURCE OF TRUTH: section 8 of structure-doctrine.md inside the vault, and
    # nowhere else. That is literally true and not an aspiration:
    # scripts/doctrine_schema.py reads section 8 out of the vault on every run
    # and this file keeps no copy of any family, key or closed list. There is no
    # generated config either; "generated" was still a second artifact to keep in
    # sync, and the sync is what rots.
    #
    # ⛔ There is no setting here, and that is the point: section 8 is read on
    # every run, and it is the only place a family, a key or a closed list can
    # come from. Nothing outside the vault's own doctrine widens the schema.
    # Tag vocabulary: the markdown file the whitelist is parsed from, relative
    # to meta_dir.
    "tag_vocabulary_file": "tagging-vocabulary.md",
    # Dirs whose notes are skipped when scanning for tags / schema. Retired
    # material, template shapes and the drawers the machine keeps for itself are
    # not live content.
    # ⚠️ 99_Meta/Templates is listed here AND named separately below. Content
    # checks must skip it (a template's placeholders are not a schema violation),
    # but template reconciliation has to be able to walk exactly that folder, and
    # a single list cannot say both. Naming it twice is the point, not an
    # oversight.
    # ⚠️ 99_Meta/Skills holds generated skill packages, and a SKILL.md carries a
    # skill's own frontmatter (`name`, `description`) rather than a section 8
    # family, so section 8 has no verdict to give on one. A skill package is
    # addressed as ~/.claude/skills/<name>; the vault folder is where the file
    # happens to sit.
    # ⚠️ references/scaffold-spec.md's `home-is-true` check carries an exempt
    # list that reads much like this one, and they are two mechanisms answering
    # two questions: that list decides whether Home.md has to name a folder,
    # this one decides whether the content checks judge a note inside it. The
    # membership overlaps because the same folders are machinery in both senses.
    # ⛔ Keep the two lists apart.
    "scan_skip_dirs": ["98_Archive", "99_Meta/Skills", "99_Meta/Templates",
                       "99_Meta/memory-archive", "99_Meta/auto-memory"],
    "template_dir": "99_Meta/Templates",
    # The archive room. The wikilink check reads its notes (every other content
    # check skips them through scan_skip_dirs) but reports them apart, as one
    # summary line: archive history is kept as it was, not repaired.
    "archive_dir": "98_Archive",
    # The vault's one directory, read by the check that names missing projects.
    "home_file": "02_Command-Base/Home.md",
    # How many source notes a dead-link finding names in the text report. The
    # --json output always carries every one.
    "wikilink_sources_shown": 3,
    # Freshness. Fields read from maintenance-state.md frontmatter, and the day
    # threshold past which each is called stale. If the file carries its own
    # `cadence_days`, that wins over staleness_days for the maintenance fields.
    # The weekly maintenance has two tiers (modes/maintenance.md): `last_tidy`
    # moves on every pass and is judged at one cadence period; the fields in
    # `freshness_full_pass_fields` move only when the full pass or the
    # distillation ran, and are judged at `full_pass_cadences` periods.
    "freshness_fields": ["last_tidy", "last_full_tidy", "last_distill"],
    "freshness_full_pass_fields": ["last_full_tidy", "last_distill"],
    "full_pass_cadences": 4,
    "staleness_days": 7,
    "filing_log_file": "filing-log.md",
    "filing_log_stale_days": 14,
}


# Safety-lock: which guards this product installs into ~/.claude/settings.json.
# Informational only, and macOS-only like the guards themselves.
#
# ⛔ THE GUARD SET IS NOT A SETTING AND NOT A LIST IN THIS FILE, AND THAT IS THE
# POINT. This file used to carry its own copy of the guard set, which made it
# the THIRD copy of one list: setup step 6.8's prose, the wiring check's
# reconstruction of that prose, and this. Three copies of a set that has
# already changed size once is three chances to disagree, and the disagreement
# would surface as a weekly report naming a guard nobody ships.
# The set now lives where the guards live: one `# MSB-GUARD:` line in the
# header of each scripts/*-hook.sh, read by read_guard_registry() below. None
# is kept. A guard joins the product by shipping a script.
# ⛔ There is deliberately no built-in fallback: if the registry cannot be
# read, the check says so rather than reporting against a guess.

# The guard registry: one declaration line per guard, in the guard's own header.
# `# MSB-GUARD: key=... installs-as=... matchers=... name=... does=...`
# Fields are space-separated key=value in any order, except `does=`, which comes
# last and runs to the end of the line.
_GUARD_DECL_RE = re.compile(r"^#\s*MSB-GUARD:\s*(\S.*)$")


def parse_guard_declaration(line):
    """One `# MSB-GUARD:` line -> a dict, or None if the line is not one."""
    m = _GUARD_DECL_RE.match(line.strip())
    if not m:
        return None
    rest, does = m.group(1), ""
    if " does=" in rest:
        rest, does = rest.split(" does=", 1)
    elif rest.startswith("does="):
        rest, does = "", rest[len("does="):]
    fields = {}
    for token in rest.split():
        key, sep, val = token.partition("=")
        if sep:
            fields[key] = val
    fields["does"] = does.strip()
    return fields or None


def read_guard_registry(script_dir=None):
    """Every guard this payload ships, read from the guards themselves.

    Returns a list of dicts with `marker` (the installed file name, which is what
    appears in a settings.json hook command), `name` and `does`. Returns [] when
    no guard script can be read, and the caller reports that rather than
    substituting a list of its own."""
    if script_dir is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    out = []
    try:
        names = sorted(os.listdir(script_dir))
    except OSError:
        return out
    for fname in names:
        if not fname.endswith("-hook.sh"):
            continue
        text = _read_text(os.path.join(script_dir, fname))
        if text is None:
            continue
        for line in text.split("\n"):
            decl = parse_guard_declaration(line)
            if not decl:
                continue
            marker = decl.get("installs-as")
            if not marker:
                break
            out.append({"marker": marker,
                        "name": decl.get("name") or marker,
                        "does": decl.get("does", ""),
                        "matchers": [m for m in decl.get("matchers", "").split(",") if m],
                        "key": decl.get("key", ""),
                        "script": fname})
            break
    return out

# Severity ordering for grouping/printing.
ERROR, WARN, INFO = "ERROR", "WARN", "INFO"
_SEV_ORDER = {ERROR: 0, WARN: 1, INFO: 2}


class Finding:
    __slots__ = ("severity", "check", "message", "path", "detail")

    def __init__(self, severity, check, message, path=None, detail=None):
        self.severity = severity
        self.check = check
        self.message = message
        self.path = path
        # Structured detail for --json only (the text report never prints it).
        # A grouped finding keeps its full list here, so the report can stay
        # short without the machine-readable output losing anything.
        self.detail = detail

    def as_dict(self):
        d = {"severity": self.severity, "check": self.check, "message": self.message}
        if self.path:
            d["path"] = self.path
        if self.detail is not None:
            d["detail"] = self.detail
        return d


# --------------------------------------------------------------------------
# Small helpers (all read-only)
# --------------------------------------------------------------------------
_FM_DELIM = re.compile(r"^---\s*$")
_DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
# backtick-wrapped hashtag, e.g. `#marketing`, as used in vocabulary tables
_VOCAB_TAG_RE = re.compile(r"`#([A-Za-z0-9][A-Za-z0-9/_-]*)`")
# an inline tag in note bodies: start-of-line or space/paren before '#', then a
# tag that must start with a LOWERCASE letter. Lowercase-hyphen is the tag
# format both the public template and the doctrine mandate, so this restriction
# is generic (not private) and it drops the common false positives: markdown
# headings ('# ' has a space), hex colors (#FF6600), and C#/PascalCase anchors.
_INLINE_TAG_RE = re.compile(r"(?:^|[\s(\[])#([a-z][a-z0-9/_-]*)")
# Inline code spans (`...`) and markdown link targets (](url)) are stripped
# before inline-tag scanning: both routinely carry a '#' that is NOT a tag,
# e.g. a lowercase hex color `#e60012` or a table-of-contents anchor link
# [Section](#section-anchor). Both are generic markdown, not private to any vault.
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_MD_LINK_TARGET_RE = re.compile(r"\]\([^)]*\)")
# A lowercase hex color the tag regex would otherwise accept (#c1272d). Requiring
# a digit keeps real 3/6-letter words (deface, facade) from being dropped.
_HEX_COLOR_RE = re.compile(r"[0-9a-f]{3}(?:[0-9a-f]{3})?$")


def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except (OSError, UnicodeError):
        return None
    # A byte order mark some editors put at the top of a file would hide the
    # frontmatter's opening delimiter from every reader below.
    return text[1:] if text.startswith("\ufeff") else text


def parse_frontmatter(text):
    """Minimal, dependency-free YAML-frontmatter reader.

    Returns a dict of top-level keys. Values are strings, or lists for inline
    (`[a, b]`) and block (`- a`) sequences. Enough for lint purposes: we only
    ever check key presence, simple scalars, and the `tags` list.
    """
    if not text:
        return {}
    lines = text.splitlines()
    if not lines or not _FM_DELIM.match(lines[0]):
        return {}
    fm = {}
    key = None
    for raw in lines[1:]:
        if _FM_DELIM.match(raw):
            break
        # block-list continuation: "  - value"
        m = re.match(r"^\s*-\s+(.*)$", raw)
        if m and key is not None:
            fm.setdefault(key, [])
            if not isinstance(fm[key], list):
                fm[key] = []
            fm[key].append(m.group(1).strip().strip("'\""))
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if val == "":
            fm[key] = ""  # may be filled by following block list
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            fm[key] = [p.strip().strip("'\"") for p in inner.split(",") if p.strip()] if inner else []
        else:
            fm[key] = val.strip("'\"")
    return fm


def strip_code_and_frontmatter(text):
    """Remove YAML frontmatter, fenced code blocks, inline code spans, and
    markdown link targets so inline-tag scanning does not trip over a `#` that
    is not a tag: code, hex colors, or table-of-contents anchor links."""
    lines = text.splitlines()
    out = []
    i = 0
    n = len(lines)
    if lines and _FM_DELIM.match(lines[0]):
        i = 1
        while i < n and not _FM_DELIM.match(lines[i]):
            i += 1
        i += 1  # skip closing delimiter
    in_fence = False
    while i < n:
        ln = lines[i]
        if ln.lstrip().startswith("```") or ln.lstrip().startswith("~~~"):
            in_fence = not in_fence
            i += 1
            continue
        if not in_fence:
            # drop inline code spans and markdown link targets so a '#' inside
            # them (hex color, TOC anchor) is not later mistaken for a tag
            ln = _INLINE_CODE_RE.sub(" ", ln)
            ln = _MD_LINK_TARGET_RE.sub("]", ln)
            out.append(ln)
        i += 1
    return "\n".join(out)


def iter_markdown_files(vault, skip_dirs):
    """Yield absolute paths to .md files, skipping configured dirs and dotdirs."""
    skip_abs = {os.path.normpath(os.path.join(vault, d)) for d in skip_dirs}
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        # prune configured skip dirs
        pruned = []
        for d in dirs:
            full = os.path.normpath(os.path.join(root, d))
            if full in skip_abs:
                continue
            pruned.append(d)
        dirs[:] = pruned
        for f in files:
            if f.endswith(".md"):
                yield os.path.join(root, f)


def today():
    return _dt.date.today()


def parse_date(s):
    if not s:
        return None
    m = _DATE_RE.search(str(s))
    if not m:
        return None
    try:
        return _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Checks. Each returns (list[Finding], note_str_or_None). A note means the
# check was skipped or partially ran; it is surfaced in the report.
# --------------------------------------------------------------------------
def check_rooms(vault, cfg):
    findings = []
    try:
        entries = sorted(os.listdir(vault))
    except OSError as e:
        return findings, "could not list vault root: %s" % e
    pattern = re.compile(cfg.get("room_pattern", DEFAULTS["room_pattern"]))
    allowed = set(cfg.get("allowed_rooms", []))
    ignore = set(cfg.get("ignore", []))
    for name in entries:
        if name in ignore or name.startswith("."):
            continue
        if name in allowed or pattern.match(name):
            continue
        full = os.path.join(vault, name)
        kind = "folder" if os.path.isdir(full) else "file"
        sev = WARN if os.path.isdir(full) else INFO
        findings.append(Finding(
            sev, "rooms",
            "unexpected top-level %s outside the numbered-room structure: %s" % (kind, name),
            name))
    return findings, None


def _link_finding(full, rel, vault_abs):
    """Judge one symlink by where it lands, not by what it is called."""
    try:
        target = os.path.realpath(full)
    except OSError:
        target = None
    inside = target is not None and (
        target == vault_abs or target.startswith(vault_abs + os.sep))
    if inside:
        return Finding(
            INFO, "dependency-trees",
            "symlink that points back inside the vault: %s. Sync is unaffected, "
            "but whatever it points at now appears twice in every index and "
            "search result." % rel,
            rel)
    return Finding(
        WARN, "dependency-trees",
        "symlink pointing OUT of the vault: %s -> %s. Obsidian follows symlinks "
        "when it indexes, so the entire target tree is treated as vault content "
        "and uploaded on the next sync. The vault on disk stays small while sync "
        "inflates, which is why this is usually found late and by accident. "
        "Bridge external things from a folder ABOVE the vault instead. "
        "⛔ To remove one, use plain 'rm', never 'rm -r': the recursive form "
        "passes through the link and deletes what it points at."
        % (rel, target or "(unresolvable)"),
        rel)


def check_dependency_trees(vault, cfg):
    """Symlinks that leave the vault, and dependency trees that landed inside it.

    Both are the same silent failure wearing two faces. Obsidian indexes what it
    can reach: it follows symlinks, and a real `node_modules/` needs no link at
    all. Either one can turn a 260 MB vault into a multi-gigabyte sync, and
    because the folder on disk still looks small, the numbers never line up and
    the cause is usually blamed on something else first.

    ⚠️ os.walk does not follow symlinked directories, so this reports them
    rather than descending into them, and it never walks a dependency tree it
    has already flagged: those are exactly the trees with 15,000 files in them.
    """
    findings = []
    dep_names = set(cfg.get("dependency_dirs", DEFAULTS["dependency_dirs"]))
    vault_abs = os.path.realpath(vault)
    scanned = 0
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        keep = []
        for name in dirs:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, vault)
            scanned += 1
            if os.path.islink(full):
                findings.append(_link_finding(full, rel, vault_abs))
                continue
            if name in dep_names:
                findings.append(Finding(
                    WARN, "dependency-trees",
                    "dependency tree inside the vault: %s. Obsidian indexes it as "
                    "vault content, so every file in it uploads on the next sync "
                    "(a node_modules can be hundreds of megabytes across tens of "
                    "thousands of files). Nothing here needs it: install "
                    "dependencies OUTSIDE the vault and let the runtime resolve "
                    "upward to them." % rel,
                    rel))
                continue
            keep.append(name)
        dirs[:] = keep
        for name in files:
            full = os.path.join(root, name)
            if os.path.islink(full):
                scanned += 1
                findings.append(_link_finding(
                    full, os.path.relpath(full, vault), vault_abs))
    return findings, "scanned %d non-dot entr%s for links and dependency trees" % (
        scanned, "y" if scanned == 1 else "ies")


def check_required_meta(vault, cfg):
    findings = []
    meta_dir = cfg.get("meta_dir", DEFAULTS["meta_dir"])
    meta_abs = os.path.join(vault, meta_dir)
    if not os.path.isdir(meta_abs):
        return findings, "meta dir '%s' not found; skipped required-file check" % meta_dir
    required = cfg.get("required_meta_files", DEFAULTS["required_meta_files"])
    for fname in required:
        if not os.path.isfile(os.path.join(meta_abs, fname)):
            findings.append(Finding(
                ERROR, "meta-files",
                "required control file missing: %s/%s" % (meta_dir, fname),
                "%s/%s" % (meta_dir, fname)))
    return findings, None


# --------------------------------------------------------------------------
# Section 8, read live. Both schema checks below share one load per run.
#
# ⛔ THE ONE RULE FOR THIS WHOLE SECTION. When section 8 cannot be read, every
# path here produces a FINDING and says why. Not one of them returns "check
# skipped" with an empty list. A report showing zero violations because nothing
# was read is byte-for-byte the report a spotless vault produces, and handing
# that to an owner is worse than never running: they now have a clean bill to
# point at. The whole enforcement line exists to catch exactly that shape, so it
# is not allowed to become it.
# --------------------------------------------------------------------------
_SCHEMA_CACHE = {}


def _get_schema(vault, cfg):
    """Return (schema_or_None, findings, note). Never raises, never silently
    degrades: a None schema always arrives with a finding explaining itself."""
    key = os.path.abspath(vault)
    if key in _SCHEMA_CACHE:
        schema, findings, note = _SCHEMA_CACHE[key]
        if schema is None and findings:
            # Both schema checks consume this. Each one still has to account for
            # itself with a finding of its own (a check reporting nothing is the
            # shape this whole section forbids), but the second consumer does not
            # reprint the install instructions; it points at the first.
            first = findings[0]
            return schema, [Finding(
                first.severity, first.check,
                "not run for the same reason as the finding above: %s"
                % note, first.path)], note
        return schema, findings, note

    meta_dir = cfg.get("meta_dir", DEFAULTS["meta_dir"])
    result = None

    if doctrine_schema is None:
        result = (None, [Finding(
            ERROR, "schema-unreadable",
            "the section 8 reader (scripts/doctrine_schema.py) could not be "
            "imported beside this script (%s), so no part of the record schema "
            "was enforced. This script and that one ship in the same folder; if "
            "one was copied out of the skill payload, copy both."
            % _DOCTRINE_IMPORT_ERROR)],
            "reader module missing; no schema enforcement ran")
    else:
        try:
            schema = doctrine_schema.load_schema(vault, meta_dir=meta_dir)
        except doctrine_schema.SchemaUnavailable as e:
            result = (None, [Finding(
                ERROR, "schema-unreadable",
                "%s" % e, "%s/structure-doctrine.md" % meta_dir)],
                "PyYAML could not be loaded; no schema enforcement ran")
        except doctrine_schema.SchemaError as e:
            result = (None, [Finding(
                ERROR, "schema-unreadable",
                "section 8 of %s/structure-doctrine.md could not be read as a "
                "schema, so nothing it declares was enforced: %s" % (meta_dir, e),
                "%s/structure-doctrine.md" % meta_dir)],
                "section 8 unreadable; no schema enforcement ran")
        else:
            result = (schema, [], "section 8 read live from %s (%s): %d families, "
                                  "%d shapes" % (schema.source, schema.coords,
                                                 len(schema.families), len(schema.specs)))
    _SCHEMA_CACHE[key] = result
    return result


def _check_against_schema(vault, cfg, mounted_on_marker):
    """One walk, one mounting mechanism. `mounted_on_marker` picks which half:
    True  = records that declare themselves with the marker key (`cb: task`),
    False = every other family, which declares itself with the type key.

    They are two checks and not one because their inputs and their audiences
    differ: the marker half governs the command base's own records, the type
    half governs every note in the house. Folding the second into the first is
    the shape that let most of the families go unchecked for months."""
    schema, findings, note = _get_schema(vault, cfg)
    if schema is None:
        return findings, note

    skip = cfg.get("scan_skip_dirs", DEFAULTS["scan_skip_dirs"])
    mkey, tkey = schema.marker_key, schema.type_key
    own_key = mkey if mounted_on_marker else tkey
    label = "record-schema" if mounted_on_marker else "type-schema"
    out = []
    seen = 0

    if not own_key:
        which = "marker" if mounted_on_marker else "type"
        return [Finding(
            ERROR, label,
            "section 8 declares no %s mounting key, so this half of the schema "
            "could not be enforced at all. Nothing below counts as checked."
            % which)], "no %s mounting key in section 8" % which

    # ⛔ There is no exemption for the control plane here, and that is the point.
    # An earlier version of this function skipped every file sitting directly in
    # the meta dir, because section 8 declared no family for the doctrine, the
    # tag vocabulary or profile, and checking them meant warnings on a
    # brand-new correct install. That was a rule living in
    # code instead of in the law, which is the exact disease this whole
    # enforcement line exists to cure. Section 8 now declares a `control`
    # family, so they mount and pass like anything else, and a control file
    # arriving without an amendment is correctly surfaced instead of silently
    # waved through by a path test.
    for path in iter_markdown_files(vault, skip):
        text = _read_text(path)
        if text is None:
            continue
        fm = parse_frontmatter(text)
        if own_key not in fm:
            continue
        # A note carrying the marker key belongs to the marker half even when it
        # also carries a type key, so the two halves never double-report a note.
        if not mounted_on_marker and mkey and mkey in fm:
            continue
        seen += 1
        rel = os.path.relpath(path, vault)
        val = fm.get(own_key)
        if not val or not isinstance(val, str):
            out.append(Finding(WARN, label,
                               "note has an empty '%s:' key" % own_key, rel))
            continue
        val = val.strip()

        spec = schema.spec_for(fm)
        if spec is None:
            out.append(Finding(
                WARN, label,
                "'%s: %s' is not a shape section 8 declares. Either the note is "
                "wrong, or section 8 needs amending (propose-and-approve, §8)."
                % (own_key, val),
                rel))
            continue

        for kind, msg in doctrine_schema.validate(fm, spec, schema):
            out.append(Finding(ERROR, label, "'%s: %s' %s" % (own_key, val, msg), rel))

    if seen == 0:
        return out, "%s; no notes mounted on '%s:'" % (note, own_key)
    return out, "%s; checked %d note(s) on '%s:'" % (note, seen, own_key)


def check_record_schema(vault, cfg):
    """The marker-mounted half: the command base's own records (`cb: ...`)."""
    return _check_against_schema(vault, cfg, mounted_on_marker=True)


def check_type_families(vault, cfg):
    """The type-mounted half: every family that is not a `cb:` record.

    Before this existed, `if marker not in fm: continue` meant guide, brief,
    menu, entity, process, hypothesis, ritual, resources and
    brand-strategy were invisible to the checker."""
    return _check_against_schema(vault, cfg, mounted_on_marker=False)


def load_tag_vocabulary(vault, cfg):
    """Return (set_of_tags, source_note_or_None).

    ⛔ Parsed from the vault's own vocabulary file, and from nowhere else. A
    second place to declare the whitelist would be a second answer to the same
    question, and the vault's file is the one the owner actually edits."""
    meta_dir = cfg.get("meta_dir", DEFAULTS["meta_dir"])
    fname = cfg.get("tag_vocabulary_file", DEFAULTS["tag_vocabulary_file"])
    path = os.path.join(vault, meta_dir, fname)
    text = _read_text(path)
    if text is None:
        return None, "vocabulary file %s/%s not found" % (meta_dir, fname)
    tags = set(m.lower() for m in _VOCAB_TAG_RE.findall(text))
    if not tags:
        return None, "no `#tag` entries parsed from %s/%s" % (meta_dir, fname)
    return tags, None


def check_tags(vault, cfg):
    vocab, note = load_tag_vocabulary(vault, cfg)
    if vocab is None:
        return [], "tag check skipped: " + note
    skip = cfg.get("scan_skip_dirs", DEFAULTS["scan_skip_dirs"])
    offenders = {}  # tag -> first path
    counts = {}
    for path in iter_markdown_files(vault, skip):
        text = _read_text(path)
        if text is None:
            continue
        rel = os.path.relpath(path, vault)
        found = set()
        fm = parse_frontmatter(text)
        fmtags = fm.get("tags")
        if isinstance(fmtags, list):
            for t in fmtags:
                found.add(str(t).lstrip("#").lower())
        elif isinstance(fmtags, str) and fmtags:
            for t in re.split(r"[,\s]+", fmtags):
                if t:
                    found.add(t.lstrip("#").lower())
        # Note BODIES are scanned for inline #tags too, not just frontmatter
        # `tags:`. Inline scanning is noisier, but a tag the vocabulary has
        # never heard of counts the same wherever it was written.
        body = strip_code_and_frontmatter(text)
        for m in _INLINE_TAG_RE.findall(body):
            if _HEX_COLOR_RE.match(m) and any(c.isdigit() for c in m):
                continue  # a hex color, not a tag
            found.add(m.lower())
        for t in found:
            if t not in vocab:
                counts[t] = counts.get(t, 0) + 1
                offenders.setdefault(t, rel)
    findings = []
    for t in sorted(offenders, key=lambda x: (-counts[x], x)):
        findings.append(Finding(
            WARN, "tags",
            "off-vocabulary tag #%s (used in %d note(s), e.g. %s)" % (t, counts[t], offenders[t]),
            offenders[t]))
    return findings, ("checked against %d vocabulary tag(s)" % len(vocab))


def check_freshness(vault, cfg):
    findings = []
    meta_dir = cfg.get("meta_dir", DEFAULTS["meta_dir"])
    # maintenance-state.md
    ms_path = os.path.join(vault, meta_dir, "maintenance-state.md")
    ms_text = _read_text(ms_path)
    note = None
    if ms_text is None:
        note = "maintenance-state.md not found; skipped maintenance freshness"
    else:
        fm = parse_frontmatter(ms_text)
        cadence = None
        try:
            cadence = int(str(fm.get("cadence_days")).strip()) if fm.get("cadence_days") else None
        except (ValueError, TypeError):
            cadence = None
        threshold = cadence if cadence else cfg.get("staleness_days", DEFAULTS["staleness_days"])
        full_fields = cfg.get("freshness_full_pass_fields", DEFAULTS["freshness_full_pass_fields"])
        full_threshold = threshold * cfg.get("full_pass_cadences", DEFAULTS["full_pass_cadences"])
        for field in cfg.get("freshness_fields", DEFAULTS["freshness_fields"]):
            val = fm.get(field)
            d = parse_date(val)
            if d is None:
                if field == "last_full_tidy" and val in (None, ""):
                    # A vault set up before the two tiers existed has no such
                    # key. That is not damage, so it is not a warning: it is
                    # the fact that no full pass has been stamped yet.
                    findings.append(Finding(
                        INFO, "freshness",
                        "full pass never stamped (maintenance-state has no 'last_full_tidy')",
                        "%s/maintenance-state.md" % meta_dir))
                    continue
                findings.append(Finding(
                    WARN, "freshness",
                    "maintenance-state '%s' missing or unparseable" % field,
                    "%s/maintenance-state.md" % meta_dir))
                continue
            age = (today() - d).days
            limit = full_threshold if field in full_fields else threshold
            if age > limit:
                findings.append(Finding(
                    WARN, "freshness",
                    "%s is %d days old (threshold %d): %s" % (field, age, limit, d.isoformat()),
                    "%s/maintenance-state.md" % meta_dir))
    # filing-log.md
    fl_name = cfg.get("filing_log_file", DEFAULTS["filing_log_file"])
    fl_path = os.path.join(vault, meta_dir, fl_name)
    fl_text = _read_text(fl_path)
    if fl_text is not None:
        found = [parse_date(x) for x in re.findall(r"\d{4}-\d{2}-\d{2}", fl_text)]
        found = [d for d in found if d]
        fl_threshold = cfg.get("filing_log_stale_days", DEFAULTS["filing_log_stale_days"])
        if found:
            latest = max(found)
            age = (today() - latest).days
            if age > fl_threshold:
                findings.append(Finding(
                    WARN, "freshness",
                    "filing-log last entry is %d days old (threshold %d): %s"
                    % (age, fl_threshold, latest.isoformat()),
                    "%s/%s" % (meta_dir, fl_name)))
    return findings, note


# --------------------------------------------------------------------------
# Wikilinks. The doctrine promises zero dead links; this is the check that
# holds a vault to it.
#
# Resolution follows what Obsidian does with a link, and only as far as "does
# the note exist": a heading or a block id after `#` is never validated.
#   - a bare name matches any file in the vault with that basename: markdown
#     without its extension, every other file type with it;
#   - a target with a `/` matches a file whose vault-relative path ends with
#     that path, with or without `.md`;
#   - a target that starts `./` or `../` is read from the linking note's folder
#     first, then without its dot segments;
#   - matching ignores case, and Unicode composition (a file name the operating
#     system stores decomposed still matches the composed spelling in a note);
#   - a link that is only `#heading` points at its own note.
#
# The name index is built once, in one walk of the vault, as a set of every
# path suffix of every file. A lookup is then one set membership test however
# many links the vault holds.
# --------------------------------------------------------------------------
_WIKILINK_RE = re.compile(r"!?\[\[([^\[\]\n]*)\]\]")
_CODE_SPAN_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")
_PLACEHOLDER_CHARS = ("<", ">", "{", "}")
_FENCE_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")
_COMMENT_RE = re.compile(r"<!--.*?-->|%%.*?%%", re.S)


def _link_key(s):
    return unicodedata.normalize("NFC", s).lower()


def build_link_index(vault):
    """One walk of the vault. Returns (suffixes, file_count).

    Dot-prefixed folders and files are left out, as Obsidian leaves them out.
    Nothing else is: a note in the archive or in a template folder is a
    perfectly good link TARGET even where it is not judged as a source."""
    suffixes = set()
    count = 0
    # A linked folder is followed, as Obsidian follows it: a note that lives
    # behind a link is a real target. Every folder is entered once by its real
    # path, so a link that points back up the tree cannot loop the walk.
    seen = {os.path.realpath(vault)}
    for root, dirs, files in os.walk(vault, followlinks=True):
        keep = []
        for d in dirs:
            if d.startswith("."):
                continue
            real = os.path.realpath(os.path.join(root, d))
            if real in seen:
                continue
            seen.add(real)
            keep.append(d)
        dirs[:] = keep
        rel_dir = os.path.relpath(root, vault)
        parts = [] if rel_dir == "." else rel_dir.split(os.sep)
        for f in files:
            if f.startswith("."):
                continue
            count += 1
            names = [f]
            if f.lower().endswith(".md"):
                names.append(f[:-3])
            for name in names:
                segs = [_link_key(p) for p in parts] + [_link_key(name)]
                for i in range(len(segs)):
                    suffixes.add("/".join(segs[i:]))
    return suffixes, count


def iter_wikilink_targets(text):
    """Yield the target of every wikilink and embed in a note: the part before
    any `|alias` and any `#heading`, stripped.

    Frontmatter is read as written (a link there is a quoted value, such as
    `project: "[[_X-Brief]]"`). In the body, fenced code blocks and inline code
    spans are dropped first. A table cell escapes its alias pipe as `\\|`, so
    the backslash goes with the pipe. Yields "" for a same-note `[[#heading]]`
    link and for an empty `[[]]`; the caller skips both."""
    lines = text.splitlines()
    kept = []
    i = 0
    n = len(lines)
    if lines and _FM_DELIM.match(lines[0]):
        j = 1
        while j < n and not _FM_DELIM.match(lines[j]):
            j += 1
        if j < n:  # a frontmatter block that closes; an unclosed one is body
            kept.extend(lines[1:j])
            i = j + 1
    # A fence closes only on a line of the same character, at least as long as
    # the one that opened it, so a three-backtick block shown inside a
    # four-backtick fence stays code.
    fence = None  # (character, length) while inside a fenced block
    body = []
    while i < n:
        ln = lines[i]
        i += 1
        stripped = ln.strip()
        m = _FENCE_RE.match(stripped)
        if fence is None:
            if m:
                fence = (m.group(1)[0], len(m.group(1)))
                continue
            body.append(_CODE_SPAN_RE.sub(" ", ln))
        elif (m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1]
              and not m.group(2).strip()):
            fence = None
    # Comments are not rendered, so a link inside one is not a link: HTML
    # `<!-- -->` and Obsidian `%% %%`, on one line or across several.
    body_text = _COMMENT_RE.sub(" ", "\n".join(body))
    for ln in kept + body_text.split("\n"):
        if "[[" not in ln:
            continue
        for m in _WIKILINK_RE.finditer(ln):
            inner = m.group(1).replace("\\|", "|")
            # A shell test written in prose, `[[ -f notes.txt ]]`, is not a
            # link: no note name starts with a space and then a dash.
            if inner[:1].isspace() and inner.lstrip().startswith("-"):
                continue
            target = inner.split("|", 1)[0].split("#", 1)[0]
            yield target.strip().rstrip("\\").strip()


def _resolve_wikilink(target, source_rel, suffixes):
    t = target.replace("\\", "/")
    if t.startswith("./") or t.startswith("../"):
        base = os.path.dirname(source_rel).replace(os.sep, "/")
        joined = os.path.normpath(os.path.join(base, t)).replace(os.sep, "/")
        if not joined.startswith("..") and _link_key(joined) in suffixes:
            return True
        # The relative path leads nowhere. Fall back to the path without its
        # dot segments, matched like any other: a WARN that calls a link dead
        # while the note it names is sitting in the vault costs more trust
        # than the rare stale relative path it would catch.
        while t.startswith("./") or t.startswith("../"):
            t = t.split("/", 1)[1]
    return _link_key(t.strip("/")) in suffixes


def iter_project_folders(vault):
    """Yield the vault-relative path of every project folder.

    A project is a folder directly under a wing's `02_Work/<Lane>/`, or directly
    under a wing's `Personal-Projects/`. What is inside a project is the
    project's own business and is not looked at, and a dot folder is machinery.
    A linked folder is not a project of this vault.
    """
    def subdirs(*parts):
        base = os.path.join(vault, *parts)
        try:
            names = sorted(os.listdir(base))
        except OSError:
            return []
        return [n for n in names if not n.startswith(".")
                and os.path.isdir(os.path.join(base, n))
                and not os.path.islink(os.path.join(base, n))]

    archive = os.path.normpath(DEFAULTS["archive_dir"])
    for wing in subdirs():
        if wing == archive:
            continue
        for name in subdirs(wing, "Personal-Projects"):
            yield "/".join((wing, "Personal-Projects", name))
        for lane in subdirs(wing, "02_Work"):
            for name in subdirs(wing, "02_Work", lane):
                yield "/".join((wing, "02_Work", lane, name))


def check_home_directory(vault, cfg):
    """Projects Home.md does not name.

    The mechanical slice of the doors-and-directory check: projects are the
    folders made most often, so they are the ones the directory loses. Named
    means the folder's own name, or its `_<Name>-Brief`, appears as a whole
    word: `Launch-12` in Home does not stand in for `Launch-1`.
    """
    home_rel = cfg.get("home_file", DEFAULTS["home_file"])
    text = _read_text(os.path.join(vault, home_rel))
    if text is None:
        return [], "%s not found or unreadable; projects not checked against it" % home_rel
    text = unicodedata.normalize("NFC", text)
    findings = []
    total = 0
    for rel in iter_project_folders(vault):
        total += 1
        name = re.escape(unicodedata.normalize("NFC", rel.rsplit("/", 1)[1]))
        # ASCII word characters only: Chinese text may touch a name directly.
        if re.search(r"(?<![A-Za-z0-9_-])(?:%s|_%s-Brief)(?![A-Za-z0-9_-])" % (name, name), text):
            continue
        findings.append(Finding(
            WARN, "home-directory",
            "project folder not named in %s: %s" % (home_rel, rel), rel))
    return findings, "%d project folder(s) checked against %s" % (total, home_rel)


def check_wikilinks(vault, cfg):
    archive_dir = cfg.get("archive_dir", DEFAULTS["archive_dir"])
    shown = cfg.get("wikilink_sources_shown", DEFAULTS["wikilink_sources_shown"])
    # The same skip list every content check uses, with two adjustments: the
    # archive is read (and reported apart), and the template folder is skipped
    # even if a vault's list forgot it, since a template's links are shapes.
    skip = [d for d in cfg.get("scan_skip_dirs", DEFAULTS["scan_skip_dirs"])
            if os.path.normpath(d) != os.path.normpath(archive_dir)]
    template_dir = cfg.get("template_dir", DEFAULTS["template_dir"])
    if template_dir and template_dir not in skip:
        skip.append(template_dir)

    suffixes, file_count = build_link_index(vault)
    archive_prefix = os.path.normpath(archive_dir) + os.sep

    live = {}     # key -> {"target": first spelling, "sources": {rel: count}}
    archived = {}
    notes_read = 0
    links_read = 0
    for path in iter_markdown_files(vault, skip):
        text = _read_text(path)
        if text is None:
            continue
        notes_read += 1
        if "[[" not in text:
            continue
        rel = os.path.relpath(path, vault)
        bucket = archived if (rel + os.sep).startswith(archive_prefix) else live
        for target in iter_wikilink_targets(text):
            # Placeholders are shapes, not links: `[[<Project>-Brief]]`,
            # `[[{{NAME}}]]`, and a target with no letter or digit in it at
            # all, which is how prose writes "some link here" (`[[...]]`).
            if (not target or any(c in target for c in _PLACEHOLDER_CHARS)
                    or not any(c.isalnum() for c in target)):
                continue
            links_read += 1
            if _resolve_wikilink(target, rel, suffixes):
                continue
            # Two shapes are a link only when a file answers to them, and the
            # line above just found none: `[[0]]` and other bare numbers
            # (array indexing in prose), and `[[^1]]` (a footnote marker).
            if target.isdigit() or target.startswith("^"):
                continue
            entry = bucket.setdefault(_link_key(target), {"target": target, "sources": {}})
            entry["sources"][rel] = entry["sources"].get(rel, 0) + 1

    def detail_of(entry):
        srcs = sorted(entry["sources"].items())
        return {
            "target": entry["target"],
            "links": sum(c for _, c in srcs),
            "notes": len(srcs),
            "sources": [{"path": p.replace(os.sep, "/"), "links": c} for p, c in srcs],
        }

    def ranked(bucket):
        return sorted((detail_of(e) for e in bucket.values()),
                      key=lambda d: (-d["notes"], -d["links"], d["target"].lower()))

    findings = []
    for d in ranked(live):
        names = [s["path"] for s in d["sources"][:shown]]
        more = d["notes"] - len(names)
        findings.append(Finding(
            WARN, "wikilinks",
            "dead link [[%s]]: no such note or file; linked from %d note(s): %s%s"
            % (d["target"], d["notes"], ", ".join(names),
               (" and %d more" % more) if more > 0 else ""),
            names[0], detail=d))
    if archived:
        targets = ranked(archived)
        n_links = sum(d["links"] for d in targets)
        n_notes = len({s["path"] for d in targets for s in d["sources"]})
        findings.append(Finding(
            WARN, "wikilinks-archive",
            "%d dead link(s) to %d target(s) in %d note(s) under %s/. Archive "
            "history is kept as it was, not repaired; the full list is in --json."
            % (n_links, len(targets), n_notes, archive_dir.replace(os.sep, "/")),
            detail={"dead_links": n_links, "dead_targets": len(targets),
                    "source_notes": n_notes, "targets": targets}))
    note = ("%d link(s) in %d note(s) checked against %d file(s)"
            % (links_read, notes_read, file_count))
    return findings, note


def check_safety_lock(vault, cfg):
    """Informational: which of this product's guards are registered in
    ~/.claude/settings.json? Read-only. macOS-only, matching the guards' own
    platform support; INFO severity, never an error.

    One finding PER MISSING GUARD, named. The single-marker version could only
    say "not detected", which is unactionable once there is more than one guard
    to install.

    The set is read from the payload's own guard scripts, and from nowhere
    else."""
    if sys.platform != "darwin":
        return [], "non-macOS; safety-lock check skipped"
    guards = read_guard_registry()
    if not guards:
        return [], ("no guard registry found: no scripts/*-hook.sh in this payload "
                    "carries a '# MSB-GUARD:' line, so there is nothing to check for")
    settings = os.path.expanduser(os.path.join("~", ".claude", "settings.json"))
    text = _read_text(settings)

    def missing(guard):
        return Finding(INFO, "safety-lock",
                       "%s not registered (%s); see the setup step that installs "
                       "the standard guards" % (guard.get("name", guard.get("marker")),
                                                guard.get("does", "")))

    if text is None:
        return [missing(g) for g in guards], "no ~/.claude/settings.json"
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return [], "~/.claude/settings.json did not parse; skipped"
    commands = []
    pre = (data.get("hooks", {}) or {}).get("PreToolUse", []) or []
    for entry in pre:
        for h in (entry.get("hooks", []) or []):
            cmdv = h.get("command", "")
            if isinstance(cmdv, str):
                commands.append(cmdv)
    blob = "\n".join(commands)
    absent = [g for g in guards if g.get("marker") and g["marker"] not in blob]
    installed = len(guards) - len(absent)
    return ([missing(g) for g in absent],
            "%d of %d standard guard(s) registered" % (installed, len(guards)))


# --------------------------------------------------------------------------
# Nothing in this script reads `doctrine_version:`, and there is no
# house-vintage check in this product. Adding one back here is not a fix.
#
# Scaffold still WRITES `doctrine_version:` into both of a vault's records on
# every new house (references/scaffold-spec.md says why): it records which
# generation of the product built that house, and a house that goes unstamped
# can never be dated afterwards, because the folders do not say it. So the key
# is not an orphan and must not be cleaned up as one.
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# The checks, in three classes.
#
# The old order was one flat list, which made every check look equally load
# bearing and hid the fact that they answer three different questions. Grouping
# them says what each finding MEANS before the owner reads a single one:
#
#   Machine-layer self-check  Is this checker looking at the house it thinks it
#                             is, with the equipment it needs? Runs FIRST,
#                             because a failure here means everything below is
#                             describing the wrong house or was not checked.
#   Out-of-bounds writes      Something was written where the law does not allow
#                             it, or a note's own shape breaks the law. One
#                             file, judged on its own.
#   Cross-file invariants     Nothing is wrong with any single file; what is
#                             wrong is the relationship between them, or between
#                             a file and the calendar.
#
# The top-level room check earns its place because nothing else here looks at
# the vault root at all: it is the one check that lists what sits directly
# inside the vault, and every other check reads a path it was already handed.
# Dropping it would quietly lose the only thing watching the vault root.
# --------------------------------------------------------------------------
CHECK_CLASSES = [
    ("Machine-layer self-check", [
        ("Required 99_Meta files", check_required_meta),
        ("Standard guards", check_safety_lock),
    ]),
    ("Out-of-bounds writes", [
        ("Top-level rooms", check_rooms),
        ("Links and dependency trees", check_dependency_trees),
        ("Record (cb:) schema", check_record_schema),
        ("Type-mounted families", check_type_families),
        ("Tag vocabulary", check_tags),
    ]),
    ("Cross-file invariants", [
        ("Freshness", check_freshness),
        ("Wikilinks", check_wikilinks),
        ("Projects named in Home", check_home_directory),
    ]),
]

# Flat view, kept so anything importing CHECKS still works.
CHECKS = [(label, fn) for _, group in CHECK_CLASSES for (label, fn) in group]

# A finding from one of these checks means the rest of the report may be
# describing something other than this vault, or may not have run at all. The
# summary banner reads this set, so adding a check here is how a future
# "everything below is unreliable" condition gets announced.
#
# The retired vintage check was the other member until 2026-08-20 and left
# with the check itself. ⛔ The set was not deleted along with it: it was never
# that check's private switch, it is the general "do not trust the count above"
# one, and `schema-unreadable` still earns it (a section 8 that will not parse
# means the schema checks below did not run at all, so a clean report proves
# nothing). A set of one is the honest state, not a leftover.
INVALIDATING_CHECKS = {"schema-unreadable"}


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------
def run(vault, cfg):
    """Run every check, grouped by class.

    Returns (findings, notes) where each note is
    (class_label, check_label, note, count).

    ⛔ A CHECK THAT CRASHES REPORTS AN ERROR, NOT NOTHING. This used to swallow
    the exception into an empty finding list with a note nobody reads, which
    means a check that broke on every vault in the world looked exactly like a
    check that passed on every vault in the world. One broken check still never
    sinks the run; it just has to say so in the place the owner is looking, at
    the severity that makes the summary banner fire."""
    all_findings = []
    notes = []
    for class_label, group in CHECK_CLASSES:
        for label, fn in group:
            try:
                found, note = fn(vault, cfg)
            except Exception as e:  # a broken check never sinks the whole run
                found = [Finding(
                    ERROR, "check-crashed",
                    "the '%s' check raised %s: %s. It reported nothing, so treat "
                    "its subject as UNCHECKED rather than clean."
                    % (label, type(e).__name__, e))]
                note = "crashed; reported as an error rather than skipped"
            all_findings.extend(found)
            notes.append((class_label, label, note, len(found)))
    return all_findings, notes


def _report_rank(f):
    if f.check == "wikilinks" and isinstance(f.detail, dict):
        return (-f.detail.get("notes", 0), -f.detail.get("links", 0),
                str(f.detail.get("target", "")).lower())
    return (0, 0, "")


def print_report(vault, cfg, source, findings, notes):
    print("=" * 70)
    print("My Second Brain: vault checkup (read-only)")
    print("Vault:  %s" % vault)
    print("Config: %s" % source)
    print("Date:   %s" % today().isoformat())
    print("=" * 70)

    print("\nChecks run:")
    current = None
    for class_label, label, note, count in notes:
        if class_label != current:
            current = class_label
            print("\n  %s" % class_label)
        line = "    - %-24s %d finding(s)" % (label, count)
        if note:
            line += "   [%s]" % note
        print(line)

    by_sev = {ERROR: [], WARN: [], INFO: []}
    for f in findings:
        by_sev.get(f.severity, by_sev[INFO]).append(f)

    for sev in (ERROR, WARN, INFO):
        items = by_sev[sev]
        if not items:
            continue
        print("\n%s  (%d)" % (sev, len(items)))
        print("-" * 70)
        # Wikilink findings print most linked first. Every other check ranks
        # 0, so its findings keep the order they always had.
        for f in sorted(items, key=lambda x: (x.check, _report_rank(x), x.message)):
            loc = ("  <%s>" % f.path) if f.path else ""
            print("  [%s] %s%s" % (f.check, f.message, loc))

    ne = len(by_sev[ERROR])
    nw = len(by_sev[WARN])
    ni = len(by_sev[INFO])
    print("\n" + "=" * 70)
    print("Summary: %d error(s), %d warning(s), %d info; %d finding(s) total."
          % (ne, nw, ni, ne + nw + ni))
    # The summary line is what gets skimmed, so the one finding that invalidates
    # the rest of the report says so here rather than trusting it to be read
    # twenty lines up. ASCII only: this has to survive a Windows console.
    #
    # ⛔ The banner keys on INVALIDATING_CHECKS, never on a check name written
    # here. It was written for the vintage error that has since been retired,
    # and if that name had been spelled out in this function the banner would
    # have gone silent the day that check left, taking `schema-unreadable` down
    # with it. It says what was OBSERVED and stops there: whichever check did
    # not clear, the only claim made is that the report above may be describing
    # something it did not actually test.
    invalid = sorted({f.check for f in findings
                      if f.severity == ERROR
                      and (f.check in INVALIDATING_CHECKS or f.check == "check-crashed")})
    if invalid:
        print("NOT A CLEAN BILL: %s did not clear, so the shape every check above"
              % " and ".join(invalid))
        print("tests for may not be the shape this vault has, or was never tested at")
        print("all, and a low count is not evidence of health. Read those errors first.")
    print("Report-only: nothing in the vault was changed.")
    print("=" * 70)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Read-only vault linter for a My Second Brain vault. "
                    "Reports hygiene problems; changes nothing.")
    ap.add_argument("vault", help="path to the vault root")
    ap.add_argument("--json", action="store_true", help="emit findings as JSON instead of a text report")
    args = ap.parse_args(argv)

    # A Windows console or pipe defaults to the ANSI code page, and a note path
    # or a link target is often not in it. Report in UTF-8 rather than crash
    # halfway through a report.
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    vault = os.path.abspath(os.path.expanduser(args.vault))
    if not os.path.isdir(vault):
        sys.stderr.write("checkup: cannot read vault (not a directory): %s\n" % vault)
        return 2

    cfg = dict(DEFAULTS)
    source = "built-in generic defaults"
    findings, notes = run(vault, cfg)

    if args.json:
        out = {
            "vault": vault,
            "config_source": source,
            "date": today().isoformat(),
            "checks": [{"class": cl, "label": l, "note": n, "count": c}
                       for (cl, l, n, c) in notes],
            "findings": [f.as_dict() for f in findings],
            "summary": {
                "error": sum(1 for f in findings if f.severity == ERROR),
                "warn": sum(1 for f in findings if f.severity == WARN),
                "info": sum(1 for f in findings if f.severity == INFO),
            },
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print_report(vault, cfg, source, findings, notes)

    return 0  # report-only: always 0 when the vault was readable


if __name__ == "__main__":
    sys.exit(main())
