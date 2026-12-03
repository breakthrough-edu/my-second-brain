"""Command line: law, init, set-profile, add-root, plan, convert, push, verify, share-app, adopt, pull, retire.

``main(argv, provider_factory=None)`` returns the exit code instead of
exiting, so tests can drive it and inject a provider that keeps state
between runs. Exit codes: 0 clean, 1 usage problem, 2 a read-back failed
(content, link sharing or Lark owner) or drift, 3 provider error (binary
missing, not logged in, command refused), 4 not connected (no manifest),
5 the vault's doctrine holds no publishable-layers law, 6 Brain Registry
marks this brain Left.

Rules the code holds:

- Link sharing is closed after every create or overwrite and read back,
  the subtree root first. A node
  whose Lark owner is now the Chief's account cannot be read or changed
  by the page author any more; it is recorded as ``held``.
- After a node is closed and read back, its Lark owner is moved to the
  Chief's account when one is configured, and read back.
- Nothing deletes a wiki page. A note that left the layers is
  archived: moved out of the audience folders into the subtree's archive
  folder, address unchanged, titled "Archived · ...". A leaver's page that is
  retired is archived in place.
- ``adopt`` queues a leaver's page; the node moves at the next push, only
  when nothing unrouted sits under it, and its app shares are reset.
- No company index page is built or kept.
- With ``99_Meta/knowledge-assignment.md`` (the knowledge map's pull), a page under a
  topic handed to someone else is skipped, and a page outside this person's
  topics still goes up, is named, and is raised once to the Chief.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile

from . import __version__, manifest as manifest_mod
from .audience import (MANAGEMENT, WHOLE_COMPANY, AudienceError, audience_of, is_widening,
                       normalize)
from .law import LawNotFound, LawUnreadable, find_law, root_refusal
from .convert import convert_note, fingerprint_of, footer_marker, page_title, read_frontmatter
from .manifest import (AUDIENCE_ROW, LAYOUT_AUDIENCE, LAYOUT_FLAT, LAYOUTS, OWNER_FOUNDER,
                       OWNER_SELF, ROOT_ROW, SHARING_CLOSED, SHARING_HELD, Archived, Claim,
                       Node, Page)
from .providers import PROVIDER_NAMES, ProviderError, get_provider
from . import pull as pull_mod

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_UNVERIFIED = 2
EXIT_PROVIDER = 3
EXIT_NOT_CONNECTED = 4
EXIT_NO_LAW = 5
EXIT_LEFT = 6

PREFIX_RE = re.compile(r"^\d+_")
ARCHIVE_FOLDER = "Archive"
ARCHIVED_PREFIX = "Archived · "
ARCHIVE_BANNER = ("Archived {date}: this page left the page author's brain. It is kept, "
                  "never deleted; only the Chief deletes a wiki page.")
RETIRE_BANNER = ("Retired {date} at hand-over: nobody took this page over. It is kept in "
                 "place, never deleted; only the Chief deletes a wiki page.")

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "registry", "registry-schema.json")


def log(message):
    sys.stderr.write("wiki-sync: %s\n" % message)
    sys.stderr.flush()


def today():
    return datetime.date.today().isoformat()


# [scanning the vault]

def scan(vault, roots):
    """Return {vault_path: fingerprint} for every publishable note under the roots.

    Skips dot-prefixed files and folders and notes whose frontmatter says
    ``status: empty``. Paths are vault-relative with forward slashes."""
    found = {}
    for root in roots:
        root_abs = os.path.join(vault, *root.split("/"))
        if not os.path.isdir(root_abs):
            log("root folder missing on disk: %s" % root)
            continue
        for dirpath, dirnames, filenames in os.walk(root_abs):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            for name in sorted(filenames):
                if name.startswith(".") or not name.lower().endswith(".md"):
                    continue
                full = os.path.join(dirpath, name)
                with open(full, "rb") as fh:
                    data = fh.read()
                meta, _ = read_frontmatter(data.decode("utf-8", "replace"))
                if meta.get("status", "").strip().lower() == "empty":
                    continue
                rel = os.path.relpath(full, vault).replace(os.sep, "/")
                found[rel] = fingerprint_of(data)
    return found


def make_plan(vault, manifest):
    on_disk = scan(vault, manifest.roots)
    plan = {"new": [], "changed": [], "unchanged": [], "removed": [], "adopting": []}
    for path in sorted(on_disk):
        fp = on_disk[path]
        page = manifest.pages.get(path)
        if path in manifest.adopting:
            plan["adopting"].append({"path": path, "fingerprint": fp,
                                     "node_token": manifest.adopting[path].node_token})
        elif page is None:
            plan["new"].append({"path": path, "fingerprint": fp})
        elif page.fingerprint != fp:
            plan["changed"].append({"path": path, "fingerprint": fp, "was": page.fingerprint})
        else:
            plan["unchanged"].append({"path": path, "fingerprint": fp})
    for path in sorted(manifest.pages):
        if path not in on_disk:
            plan["removed"].append({"path": path, "node_token": manifest.pages[path].node_token})
    return plan


def summary_line(plan):
    line = "plan: new %d, changed %d, unchanged %d, removed %d" % (
        len(plan["new"]), len(plan["changed"]), len(plan["unchanged"]), len(plan["removed"]))
    if plan.get("adopting"):
        line += ", adopting %d" % len(plan["adopting"])
    return line


# [conversion helpers]

def folder_title(name):
    return PREFIX_RE.sub("", name) or name


def make_resolver(manifest):
    index = manifest.page_url_index()

    def resolve(target):
        target = target.strip()
        if target.endswith("#"):
            target = target[:-1]
        key = target.lower()
        if key.endswith(".md"):
            key = key[:-3]
        if key in index:
            return index[key]
        base = key.rsplit("/", 1)[-1]
        return index.get(base)

    return resolve


def read_note(vault, rel_path):
    full = os.path.join(vault, *rel_path.split("/"))
    with open(full, "rb") as fh:
        data = fh.read()
    return data, data.decode("utf-8", "replace")


def convert_file(vault, rel_path, manifest, resolver, publish_date=None):
    """Read one note and convert it. Returns (title, xml, fingerprint, fallbacks)."""
    data, text = read_note(vault, rel_path)
    fp = fingerprint_of(data)
    meta, body = read_frontmatter(text)
    title = page_title(body, rel_path, meta)
    owner = manifest.owner_name if manifest else ""
    xml, fallbacks = convert_note(text, title, owner, fp, resolver=resolver, today=publish_date)
    return title, xml, fp, fallbacks


def note_audience(vault, rel_path, manifest):
    """The audience folder title for a note, or "" in the flat layout."""
    if not manifest.audience_layout:
        return ""
    _, text = read_note(vault, rel_path)
    meta, _ = read_frontmatter(text)
    return audience_of(meta)


def load_manifest(vault):
    manifest = manifest_mod.load(vault)
    if manifest is None:
        print("not connected: no manifest at %s" % manifest_mod.manifest_path(vault), file=sys.stderr)
    return manifest


# [node addresses]

_MD_LINK = re.compile(r"^\[([^\]]*)\]\(([^)\s]*)\)$")
_NODE_TOKEN = re.compile(r"^[A-Za-z0-9]{8,64}$")


def node_token_of(value):
    """The wiki node token in a token, a /wiki/ url, or a Lark url cell's ``[url](url)``; None otherwise.

    Lark reads a url typed into a url-style text cell back as a markdown
    link, so the subtree root a join ticket carries can arrive
    as ``[https://.../wiki/<token>](https://.../wiki/<token>)``.
    """
    text = (value or "").strip()
    m = _MD_LINK.match(text)
    if m:
        text = (m.group(2) or m.group(1)).strip()
    if _NODE_TOKEN.match(text):
        return text
    m = re.match(r"^https?://[^/\s]+/wiki/([A-Za-z0-9]+)/?(?:[?#][^\s]*)?$", text)
    if m and _NODE_TOKEN.match(m.group(1)):
        return m.group(1)
    return None


# [the knowledge map's assignment]

ASSIGNMENT_REL = os.path.join("99_Meta", "knowledge-assignment.md")
ORG_PY = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                      "registry", "org.py")


def read_assignment(vault):
    """The frontmatter of 99_Meta/knowledge-assignment.md as a dict, my_folders and handed_folders as lists;
    None when the file is not there (no knowledge map: everything pushes as before)."""
    path = os.path.join(vault, ASSIGNMENT_REL)
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    meta = {}
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    for key in ("my_folders", "handed_folders"):
        try:
            value = json.loads(meta.get(key) or "[]")
        except ValueError:
            value = []
        meta[key] = [v.strip("/") for v in value if isinstance(v, str) and v.strip("/")]
    return meta


def _under(path, folders):
    return any(path == f or path.startswith(f + "/") for f in folders)


def apply_assignment(plan, assignment):
    """Take the handed-over pages out of the plan; return (skipped, outside) vault paths.

    skipped: under a topic handed to someone else, never pushed, archived or moved by this brain again.
    outside: going up (new or changed) though outside every home folder of this person's topics."""
    if assignment is None:
        return [], []
    handed, mine = assignment["handed_folders"], assignment["my_folders"]
    skipped = []
    for kind in ("new", "changed", "removed"):
        keep = []
        for entry in plan[kind]:
            (skipped if _under(entry["path"], handed) else keep).append(entry)
        plan[kind] = keep
    skipped = sorted(e["path"] for e in skipped)
    outside = sorted(e["path"] for kind in ("new", "changed") for e in plan[kind] if not _under(e["path"], mine))
    return skipped, outside


def print_assignment(skipped, outside, out=None):
    out = out or sys.stdout
    for path in skipped:
        print("  skipped   %s (its topic was handed to someone else)" % path, file=out)
    for path in outside:
        print("  outside   %s (not under any of your topics' home folders)" % path, file=out)


def file_request(argv):
    """Run org.py request-raise; (exit code, its last line). A separate function so tests can stand in for it."""
    try:
        proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                              universal_newlines=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    lines = [l for l in proc.stdout.strip().splitlines() if l.strip()]
    return proc.returncode, lines[-1] if lines else ""


def raise_outside(manifest, assignment, outside):
    """One Request to the Chief naming the pages pushed outside this person's topics. Never blocks a push."""
    if not manifest.founder_open_id:
        return "warned only: this is the Chief's own brain, so nobody else is asked"
    state = assignment.get("registry_state") or ""
    if not state or not os.path.isfile(state):
        return "no Request filed: knowledge-assignment.md names no registry state on this computer"
    names = ", ".join(outside[:10]) + (" and %d more" % (len(outside) - 10) if len(outside) > 10 else "")
    text = ("wiki-sync pushed %d page(s) outside the home folders of this brain's topics on the knowledge map: %s. "
            "Put each under a topic in the knowledge map sitting, or tell the page author where it belongs."
            % (len(outside), names))
    argv = [sys.executable, ORG_PY]
    if manifest.lark_profile:
        argv += ["--profile", manifest.lark_profile]
    if manifest.lark_bin and manifest.lark_bin != "lark-cli":
        argv += ["--lark-bin", manifest.lark_bin]
    argv += ["request-raise", "--state", state, "--kind", "Knowledge CR", "--request", text,
             "--assigned-to", manifest.founder_open_id,
             "--ref", "wiki-sync outside topics %s" % (assignment.get("person") or manifest.owner_name)]
    code, last = file_request(argv)
    if code == 0:
        return "Request to the Chief: %s" % last
    return "no Request filed (it is only a warning): %s" % last


# [the push stamp on the subtree root]

STAMP_LINE = "Last good push: {when} · {pages} page(s) · written by wiki-sync"


def stamp_root(manifest, provider, when, pages):
    """One overwrite of the subtree root after a push that sent a page, so the Chief's knowledge map reads
    each brain's last push with one fetch. A failed stamp is logged, never a failed push."""
    if not (manifest.audience_layout and manifest.subtree_root):
        return
    try:
        provider.overwrite(manifest.subtree_root, provider.page_url(manifest.subtree_root),
                           "<p>%s</p>" % _esc(STAMP_LINE.format(when=when, pages=pages)))
    except ProviderError as exc:
        if exc.fatal:
            raise
        log("the push stamp on the subtree root was not written: %s" % exc)


# [the Brain Registry soft gate]

def brain_registry_names():
    """(table name, subtree root field, status field, the Left option) from the schema."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    brain = schema["registries"]["brain"]
    names = {f["name"]: f for f in brain["fields"]}
    status = names["Status"]["lark"]
    left = [o["name"] for o in status.get("options", []) if o["name"] == "Left"]
    if "Subtree root" not in names or not left:
        raise KeyError("Brain Registry in the schema has no Subtree root or no Left status")
    return brain["table_name"], "Subtree root", "Status", left[0]


def _cell_text(value):
    if isinstance(value, list):
        return " ".join(_cell_text(v) for v in value)
    if isinstance(value, dict):
        return " ".join(str(value.get(k, "")) for k in ("text", "name", "link") if value.get(k))
    return "" if value is None else str(value)


def brain_status(manifest, provider):
    """Return "Left", "Active", "" (no row) or None (not checked). Soft: never raises."""
    if not manifest.registry_base or not manifest.subtree_root:
        return None
    try:
        table, root_field, status_field, left = brain_registry_names()
    except (OSError, ValueError, KeyError) as exc:
        log("cannot read the registry schema, Brain Registry not checked: %s" % exc)
        return None
    try:
        rows = provider.registry_rows(manifest.registry_base, table)
    except ProviderError as exc:
        if exc.fatal:
            raise
        log("could not read Brain Registry, pushing anyway (soft gate): %s" % exc)
        return None
    for row in rows:
        if manifest.subtree_root in _cell_text(row.get(root_field)):
            status = _cell_text(row.get(status_field)).strip()
            return left if status == left else (status or "Active")
    log("no Brain Registry row names this subtree root %s" % manifest.subtree_root)
    return ""


# [verbs]

def cmd_law(args):
    vault = os.path.abspath(args.vault)
    try:
        number, lead, text = find_law(vault)
    except LawNotFound as exc:
        print("no publishable-layers law: %s" % exc, file=sys.stderr)
        return EXIT_NO_LAW
    print("law %d: %s" % (number, lead))
    print(text)
    return EXIT_OK


def cmd_init(args):
    vault = os.path.abspath(args.vault)
    if not os.path.isdir(vault):
        print("not a folder: %s" % vault, file=sys.stderr)
        return EXIT_PROVIDER
    try:
        _, _, law = find_law(vault)
    except LawNotFound as exc:
        print("refusing to connect, no publishable-layers law: %s" % exc, file=sys.stderr)
        return EXIT_NO_LAW
    roots = [r.replace(os.sep, "/").strip().strip("/") for r in (args.roots or "").split(",") if r.strip()]
    refused = []
    for i, root in enumerate(roots):
        try:
            reason = root_refusal(root, law)
        except LawUnreadable as exc:
            print("refusing to connect: this vault's publishable-layers law cannot be read as a list of folders "
                  "(%s), so no root can be checked against it; nothing was written. The law is reworded "
                  "first (breakthrough-vault-guardian)." % exc, file=sys.stderr)
            return EXIT_NO_LAW
        if reason is None:
            for other in roots[:i]:
                if root == other or root.startswith(other + "/") or other.startswith(root + "/"):
                    reason = "%s and %s hold each other" % (root, other)
                    break
        if reason:
            refused.append("%s: %s" % (root, reason))
    if refused:
        print("refusing to connect; nothing was written. Every root must be a publishable layer the law "
              "names:\n  " + "\n  ".join(refused), file=sys.stderr)
        return EXIT_USAGE
    path = manifest_mod.manifest_path(vault)
    if os.path.exists(path) and not args.force:
        print("manifest already exists: %s (use --force to overwrite)" % path, file=sys.stderr)
        return EXIT_USAGE
    profile = (args.profile or "").strip()
    if args.provider == "lark" and not profile:
        print("refusing to connect without --profile: wiki-sync never acts as whichever lark-cli login "
              "is active on this computer, which may be another company. Next: run init again with "
              "--profile <the lark_profile in 99_Meta/bootstrap-progress.md>.", file=sys.stderr)
        return EXIT_USAGE
    m = manifest_mod.Manifest()
    m.provider = args.provider
    m.lark_profile = profile
    m.space_id = args.space_id or ""
    m.base_url = (args.base_url or "").rstrip("/")
    m.lark_bin = args.lark_bin or "lark-cli"
    m.owner_name = args.owner_name or ""
    m.roots = roots
    m.layout = args.layout
    m.subtree_root = ""
    if args.subtree_root:
        m.subtree_root = node_token_of(args.subtree_root)
        if not m.subtree_root:
            print("--subtree-root takes the subtree root's node token or its /wiki/ link; %r is "
                  "neither, so nothing was written. Next: copy the root's link from Lark (or the "
                  "subtree_root line of the join ticket) and run init again." % args.subtree_root,
                  file=sys.stderr)
            return EXIT_USAGE
    m.subtree_title = args.subtree_title or ""
    m.founder_open_id = args.founder_id or ""
    m.registry_base = args.registry_base or ""
    if m.layout == LAYOUT_FLAT and (m.subtree_root or m.subtree_title):
        print("--subtree-root and --subtree-title belong to the audience layout", file=sys.stderr)
        return EXIT_USAGE
    m.connected_on = today()
    m.last_push = ""
    manifest_mod.save(m, vault)
    print("wrote %s (provider %s, %s layout, %d roots)" % (path, m.provider, m.layout, len(m.roots)))
    return EXIT_OK


def cmd_set_profile(args):
    """Record the lark-cli profile in a manifest that was written without one."""
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    profile = (args.profile or "").strip()
    if not profile:
        print("--profile is empty", file=sys.stderr)
        return EXIT_USAGE
    if manifest.lark_profile and manifest.lark_profile != profile:
        print("this vault's wiki is already pushed with the profile %r; a vault belongs to one company, "
              "so it is not switched to %r. Nothing was changed." % (manifest.lark_profile, profile),
              file=sys.stderr)
        return EXIT_USAGE
    manifest.lark_profile = profile
    manifest_mod.save(manifest, vault)
    print("recorded lark-cli profile %s in %s; every later call carries it" % (
        profile, manifest_mod.manifest_path(vault)))
    return EXIT_OK


def cmd_plan(args):
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    plan = make_plan(vault, manifest)
    skipped, outside = apply_assignment(plan, read_assignment(vault))
    print(summary_line(plan))
    if args.json:
        print(json.dumps(dict(plan, skipped=skipped, outside=outside), indent=2, ensure_ascii=False))
    else:
        for kind in ("new", "changed", "removed", "adopting"):
            for entry in plan[kind]:
                print("  %-9s %s" % (kind, entry["path"]))
        print_assignment(skipped, outside)
    return EXIT_OK


def cmd_convert(args):
    vault = os.path.abspath(args.vault)
    manifest = manifest_mod.load(vault)
    if manifest is None:
        log("no manifest: wikilinks will not resolve and the page author comes from frontmatter only")
        manifest = manifest_mod.Manifest()
    file_arg = args.file
    if os.path.isabs(file_arg):
        rel = os.path.relpath(file_arg, vault).replace(os.sep, "/")
    else:
        rel = file_arg.replace(os.sep, "/")
    if not os.path.isfile(os.path.join(vault, *rel.split("/"))):
        print("file not found in vault: %s" % rel, file=sys.stderr)
        return EXIT_USAGE
    _, xml, _, fallbacks = convert_file(vault, rel, manifest, make_resolver(manifest))
    for fb in fallbacks:
        log("fallback in %s: %s" % (rel, fb))
    sys.stdout.write(xml + "\n")
    return EXIT_OK


class Pusher(object):
    """Runs one push against a provider, saving the manifest after each step."""

    def __init__(self, vault, manifest, provider, dry_run=False):
        self.vault = vault
        self.manifest = manifest
        self.provider = provider
        self.dry_run = dry_run
        self.date = today()
        self.counts = {"new": 0, "changed": 0, "unchanged": 0, "removed": 0,
                       "archived": 0, "adopted": 0, "waiting": 0, "failed": 0}
        self.failures = []

    def save(self):
        if not self.dry_run:
            manifest_mod.save(self.manifest, self.vault)

    def fail(self, what, why):
        if what not in self.failures:
            self.counts["failed"] += 1
            self.failures.append(what)
        log("%s: %s" % (what, why))

    def secured(self, node):
        """True when a node's sharing and Lark owner were both read back as wanted."""
        if node.sharing not in (SHARING_CLOSED, SHARING_HELD):
            return False
        if self.manifest.founder_open_id:
            return node.lark_owner == OWNER_FOUNDER
        return node.lark_owner == OWNER_SELF

    def audience_for(self, rel):
        """The note's audience, or None after recording why it cannot be used."""
        try:
            audience = note_audience(self.vault, rel, self.manifest)
        except AudienceError as exc:
            self.fail(rel, "audience problem: %s" % exc)
            return None
        if audience == ARCHIVE_FOLDER:
            self.fail(rel, "%r is the archive folder's name, not an audience" % ARCHIVE_FOLDER)
            return None
        return audience

    # [sharing and ownership, on any node]

    def close_sharing(self, token, record, what):
        """Close link sharing on a node and read it back. Returns True when it holds.

        ``record`` is the Node or Page whose ``sharing`` cell is updated. A node
        whose Lark owner is the Chief's account answers "denied" to the page
        author: that, and only that, is recorded as held. A denial with any
        other owner behind it (the author lost edit, a wrong identity, a node
        nobody handed over) fails the node: its sharing may still be open."""
        if self.dry_run:
            return True
        try:
            self.provider.close_link_sharing(token)
            value = self.provider.read_link_sharing(token)
        except ProviderError as exc:
            if exc.fatal:
                raise
            if exc.denied:
                held, owner = founder_holds(self.provider, token, self.manifest.founder_open_id)
                if held:
                    record.sharing = SHARING_HELD
                    record.lark_owner = OWNER_FOUNDER
                    log("link sharing of %s is held by the Chief's account, not readable by you"
                        % what)
                    return True
                record.sharing = ""
                self.fail(what, "link sharing could not be closed or read: denied, and the Lark "
                                "owner is %r, not the Chief" % (owner or "unreadable"))
                return False
            self.fail(what, "link sharing could not be closed: %s" % exc)
            return False
        record.sharing = value
        if value != SHARING_CLOSED:
            self.fail(what, "link sharing read back as %r after closing it" % value)
            return False
        return True

    def secure_after_write(self, token, record, what):
        """The rule after every create or overwrite: close link sharing, read it back.

        Skipped only when this brain already moved the node's Lark owner to the
        Chief: the page author can neither read nor change it then."""
        if self.manifest.founder_open_id and record.lark_owner == OWNER_FOUNDER:
            record.sharing = SHARING_HELD
            return True
        return self.close_sharing(token, record, what)

    def hand_to_founder(self, token, record, what):
        """Move the Lark owner to the Chief's account and read it back."""
        if self.dry_run:
            return True
        founder = self.manifest.founder_open_id
        if not founder:
            record.lark_owner = record.lark_owner or OWNER_SELF
            return True
        if record.lark_owner == OWNER_FOUNDER:
            return True
        try:
            self.provider.transfer_owner(token, founder)
        except ProviderError as exc:
            if exc.fatal:
                raise
            if not exc.denied:
                self.fail(what, "Lark owner transfer refused: %s" % exc)
                return False
            # Denied: perhaps already the Chief's (a Chief-made root, a
            # leaver's page). The read-back decides.
        try:
            owner = self.provider.resolve(token).get("owner", "")
        except ProviderError as exc:
            if exc.fatal:
                raise
            owner = ""
        if owner == founder:
            record.lark_owner = OWNER_FOUNDER
            return True
        self.fail(what, "Lark owner read back as %r, not the Chief's account" % (owner or "nothing"))
        return False

    def secure_new_node(self, token, record, what):
        ok = self.close_sharing(token, record, what)
        if ok:
            ok = self.hand_to_founder(token, record, what)
        return ok

    # [the tree]

    def ensure_root(self):
        """The subtree root, created under the space root if the manifest names none."""
        m = self.manifest
        if not m.audience_layout:
            return None
        if m.subtree_root and self.secured(m.root):
            return m.subtree_root
        if not m.subtree_root:
            title = m.subtree_title or ("%s's brain" % m.owner_name if m.owner_name else "Brain")
            if self.dry_run:
                log("would create the subtree root %r" % title)
                return "dry-run"
            m.subtree_root = self.provider.create_node(title, None)["node_token"]
            m.root = Node(m.subtree_root)
            self.save()
        elif self.dry_run:
            return m.subtree_root
        # The first page the rule applies to: Lark opens every new page to the
        # organization, the subtree root included.
        m.root.node_token = m.subtree_root
        self.secure_new_node(m.subtree_root, m.root, "the subtree root")
        self.save()
        return m.subtree_root

    def ensure_audience(self, title):
        m = self.manifest
        if title in m.audiences:
            node = m.audiences[title]
            if not self.dry_run and not self.secured(node):
                self.secure_new_node(node.node_token, node, "audience folder %s" % title)
                self.save()
            return node.node_token
        root = self.ensure_root()
        if self.dry_run:
            log("would create the audience folder %r" % title)
            return "dry-run"
        token = self.provider.create_node(title, root)["node_token"]
        node = Node(token)
        m.audiences[title] = node
        self.save()
        self.secure_new_node(token, node, "audience folder %s" % title)
        self.save()
        return token

    def ensure_folder(self, audience, folder):
        """Return the node token for a vault folder, creating the chain as needed."""
        m = self.manifest
        key = (audience, folder)
        if key in m.folders:
            node = m.folders[key]
            if not self.dry_run and not self.secured(node):
                self.secure_new_node(node.node_token, node, "folder %s" % folder)
                self.save()
            return node.node_token
        if folder in m.roots:
            parent = self.ensure_audience(audience) if m.audience_layout else None
        else:
            parent_folder = folder.rsplit("/", 1)[0] if "/" in folder else ""
            if not parent_folder:
                raise ProviderError("folder %s is outside every root" % folder, fatal=True)
            parent = self.ensure_folder(audience, parent_folder)
        title = folder_title(folder.rsplit("/", 1)[-1])
        if self.dry_run:
            log("would create folder node %r for %s" % (title, folder))
            m.folders[key] = Node("dry-run")
            return "dry-run"
        token = self.provider.create_node(title, parent)["node_token"]
        node = Node(token)
        m.folders[key] = node
        self.save()
        self.secure_new_node(token, node, "folder %s" % folder)
        self.save()
        return token

    def ensure_archive(self):
        """The archive folder under the subtree root: shared with no Gate bot."""
        m = self.manifest
        if ARCHIVE_FOLDER in m.audiences:
            return m.audiences[ARCHIVE_FOLDER].node_token
        return self.ensure_audience(ARCHIVE_FOLDER)

    def resecure(self):
        """Close and hand over again any node whose last read-back was not right.

        A close that did not hold, or a transfer that failed, leaves the row
        unsecured; it is retried at the start of every push, whether or not
        the page changed. The same pass secures every node a 0.1 push made,
        which never had its link sharing closed."""
        if self.dry_run:
            return
        for label, node in self.manifest.all_nodes():
            if node.node_token and not self.secured(node):
                self.secure_new_node(node.node_token, node, label)
                self.save()
        for path in sorted(self.manifest.pages):
            page = self.manifest.pages[path]
            if page.node_token and page.fingerprint and not self.secured(page):
                self.secure_new_node(page.node_token, page, path)
                self.save()

    def folder_of(self, rel_path):
        """The vault folder a page's node lives in (its own folder, root or below)."""
        folder = rel_path.rsplit("/", 1)[0] if "/" in rel_path else ""
        for root in self.manifest.roots:
            if folder == root or folder.startswith(root + "/"):
                return folder
        raise ProviderError("page %s is outside every root" % rel_path, fatal=True)

    def reset_app_shares(self, token, audience, what):
        """After a move: drop apps shared on the page itself, re-assert the parents' shares.

        A page that moves keeps the apps shared on it directly and gains
        whatever its new parents share (both seen on a real tenant); only the
        second is wanted. The audience folder's and the root's recorded shares
        are applied again; doing it twice is harmless."""
        try:
            for app in self.provider.app_members(token):
                self.provider.unshare_app(token, app)
            for (on, app), perm in sorted(self.manifest.app_shares.items()):
                if on == ROOT_ROW and self.manifest.subtree_root:
                    self.provider.share_app(self.manifest.subtree_root, app, perm)
                elif on == audience and audience in self.manifest.audiences:
                    self.provider.share_app(self.manifest.audiences[audience].node_token, app, perm)
        except ProviderError as exc:
            if exc.fatal:
                raise
            self.fail(what, "app shares could not be reset after the move: %s" % exc)
            return False
        return True

    # [pages]

    def verify(self, rel_path, token, url, fp):
        content = self.provider.read_back(token, url)
        marker = footer_marker(fp)
        if marker in content:
            return True
        self.fail(rel_path, "read-back does not carry %s" % marker)
        return False

    def reserve_new(self, entry):
        """Create the node for a new page before any page is converted.

        A wikilink resolves from the manifest, so a page that links to another
        page pushed in the same run would come out as plain text if nodes were
        created one by one. Reserving every new node first, with an empty
        fingerprint, lets the links land on the first push. A reserved node
        that never verifies keeps its row with an empty fingerprint, so the
        next push fills it in; it is never deleted."""
        rel = entry["path"]
        if rel in self.manifest.pages:
            return
        _, text = read_note(self.vault, rel)
        meta, body = read_frontmatter(text)
        title = page_title(body, rel, meta)
        audience = self.audience_for(rel)
        if audience is None:
            return
        folder_token = self.ensure_folder(audience, self.folder_of(rel))
        if self.dry_run:
            log("would create page %r for %s" % (title, rel))
            return
        node = self.provider.create_node(title, folder_token)
        page = Page(node["node_token"], node["url"], "", "", audience)
        self.manifest.pages[rel] = page
        self.save()
        self.close_sharing(page.node_token, page, rel)
        self.save()

    def push_new(self, entry):
        rel = entry["path"]
        if not self.dry_run and rel not in self.manifest.pages:
            return  # its node could not be reserved; the reason is already recorded
        resolver = make_resolver(self.manifest)
        title, xml, fp, fallbacks = convert_file(self.vault, rel, self.manifest, resolver, self.date)
        for fb in fallbacks:
            log("fallback in %s: %s" % (rel, fb))
        if self.dry_run:
            log("would overwrite the new page %r for %s" % (title, rel))
            self.counts["new"] += 1
            return
        page = self.manifest.pages[rel]
        self.provider.overwrite(page.node_token, page.url, xml)
        if not self.verify(rel, page.node_token, page.url, fp):
            log("kept the new node for %s with no fingerprint, the next push fills it in" % rel)
            return
        if self.secure_after_write(page.node_token, page, rel) and \
                self.hand_to_founder(page.node_token, page, rel):
            page.fingerprint = fp
            page.pushed = self.date
            self.counts["new"] += 1
        self.save()

    def push_changed(self, entry):
        rel = entry["path"]
        page = self.manifest.pages[rel]
        resolver = make_resolver(self.manifest)
        title, xml, fp, fallbacks = convert_file(self.vault, rel, self.manifest, resolver, self.date)
        for fb in fallbacks:
            log("fallback in %s: %s" % (rel, fb))
        audience = self.audience_for(rel)
        if audience is None:
            return
        if self.dry_run:
            if audience != page.audience and self.manifest.audience_layout:
                log("would move %s from %r to %r" % (rel, page.audience, audience))
            log("would overwrite %s (%s)" % (rel, page.url))
            self.counts["changed"] += 1
            return
        url = page.url or self.provider.page_url(page.node_token)
        if self.manifest.audience_layout and audience != page.audience:
            parent = self.ensure_folder(audience, self.folder_of(rel))
            self.provider.move(page.node_token, parent)
            page.audience = audience
            self.save()
            if not self.reset_app_shares(page.node_token, audience, rel):
                return
        try:
            current = self.provider.resolve(page.node_token)
            if current.get("title") and current["title"] != title:
                self.provider.rename(page.node_token, url, title)
        except ProviderError as exc:
            if exc.fatal:
                raise
            log("could not check the title of %s: %s" % (rel, exc))
        self.provider.overwrite(page.node_token, url, xml)
        if not self.verify(rel, page.node_token, url, fp):
            return
        if self.secure_after_write(page.node_token, page, rel) and \
                self.hand_to_founder(page.node_token, page, rel):
            page.url = url
            page.fingerprint = fp
            page.pushed = self.date
            self.counts["changed"] += 1
        self.save()

    def push_adopted(self, entry):
        """Move a queued page into this brain and push the note over it."""
        rel = entry["path"]
        claim = self.manifest.adopting[rel]
        token = claim.node_token
        audience = self.audience_for(rel)
        if audience is None:
            return
        if is_widening(claim.was_audience or MANAGEMENT, audience) and claim.widening != "yes":
            self.fail(rel, "the note says %r but the page was %r: widening needs the Chief's "
                           "yes (adopt again with --chief-approved-widening)"
                      % (audience, claim.was_audience or MANAGEMENT))
            return
        known = self.manifest.known_tokens()
        try:
            unrouted = [c for c in self.provider.children(token) if c not in known]
        except ProviderError as exc:
            if exc.fatal:
                raise
            self.fail(rel, "cannot list what sits under the adopted page: %s" % exc)
            return
        if unrouted:
            self.counts["waiting"] += 1
            log("%s waits: %d page(s) under it are not routed yet, a parent moves last"
                % (rel, len(unrouted)))
            return
        resolver = make_resolver(self.manifest)
        title, xml, fp, fallbacks = convert_file(self.vault, rel, self.manifest, resolver, self.date)
        for fb in fallbacks:
            log("fallback in %s: %s" % (rel, fb))
        if self.dry_run:
            log("would move %s under this brain (%s) and overwrite it" % (claim.url, audience or "flat"))
            self.counts["adopted"] += 1
            return
        parent = self.ensure_folder(audience, self.folder_of(rel))
        self.provider.move(token, parent)
        page = Page(token, claim.url or self.provider.page_url(token), "", "", audience)
        self.manifest.pages[rel] = page
        del self.manifest.adopting[rel]
        self.save()
        if not self.reset_app_shares(token, audience, rel):
            return
        try:
            current = self.provider.resolve(token)
            if current.get("owner") and current["owner"] == self.manifest.founder_open_id:
                page.lark_owner = OWNER_FOUNDER
            if current.get("title") and current["title"] != title:
                self.provider.rename(token, page.url, title)
        except ProviderError as exc:
            if exc.fatal:
                raise
            log("could not check the title of %s: %s" % (rel, exc))
        self.provider.overwrite(token, page.url, xml)
        if not self.verify(rel, token, page.url, fp):
            self.save()
            return
        if self.close_sharing(token, page, rel) and self.hand_to_founder(token, page, rel):
            page.fingerprint = fp
            page.pushed = self.date
            self.counts["adopted"] += 1
        self.save()

    def archive_removed(self, entry, archive):
        rel = entry["path"]
        self.counts["removed"] += 1
        if not archive:
            log("removed from the vault, page kept (use --archive-removed): %s" % rel)
            return
        page = self.manifest.pages[rel]
        if self.dry_run:
            log("would archive %s (%s)" % (rel, page.url))
            self.counts["archived"] += 1
            return
        try:
            if self.manifest.audience_layout:
                self.provider.move(page.node_token, self.ensure_archive())
            archive_in_place(self.provider, page.node_token, page.url,
                             ARCHIVE_BANNER.format(date=self.date))
        except ProviderError as exc:
            if exc.fatal:
                raise
            self.fail(rel, "could not archive: %s" % exc)
            return
        del self.manifest.pages[rel]
        self.manifest.archived[rel] = Archived(page.node_token, page.url, self.date)
        self.save()
        self.counts["archived"] += 1

    # [the run]

    def run(self, plan, only=None, archive_removed=False):
        def wanted(entry):
            return only is None or entry["path"] == only

        if self.manifest.audience_layout:
            self.ensure_root()
        self.resecure()
        for entry in plan["new"]:
            if wanted(entry):
                self.reserve_new(entry)
        for entry in plan.get("adopting", []):
            if wanted(entry):
                self.push_adopted(entry)
        for entry in plan["new"]:
            if wanted(entry):
                self.push_new(entry)
        for entry in plan["changed"]:
            if wanted(entry):
                self.push_changed(entry)
        self.counts["unchanged"] = len([e for e in plan["unchanged"] if wanted(e)])
        for entry in plan["removed"]:
            if wanted(entry):
                self.archive_removed(entry, archive_removed)
        c = self.counts
        if not self.dry_run and (c["new"] or c["changed"] or c["archived"] or c["adopted"]):
            self.manifest.last_push = self.date
            self.save()

    def summary(self):
        c = self.counts
        line = "pushed %d (new %d, changed %d), unchanged %d, removed %d (archived %d), failed %d" % (
            c["new"] + c["changed"], c["new"], c["changed"], c["unchanged"],
            c["removed"], c["archived"], c["failed"])
        if c["adopted"] or c["waiting"]:
            line += ", adopted %d (waiting %d)" % (c["adopted"], c["waiting"])
        return line


def archive_in_place(provider, token, url, banner):
    """Title prefix, banner on top, no app shared on the page itself. Never a delete."""
    current = provider.resolve(token)
    title = current.get("title", "")
    if title and not title.startswith(ARCHIVED_PREFIX):
        provider.rename(token, url, ARCHIVED_PREFIX + title)
    content = provider.read_back(token, url)
    if banner.split(":", 1)[0] not in content:
        provider.overwrite(token, url, "<callout emoji=\"%s\"><p>%s</p></callout>%s" % (
            "\U0001F4E6", _esc(banner), content))
    for app in provider.app_members(token):
        provider.unshare_app(token, app)


def _esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _provider_for(manifest, vault, provider_factory):
    if provider_factory is not None:
        return provider_factory(manifest, vault)
    kwargs = {}
    if manifest.provider == "fake":
        kwargs["dir"] = os.environ.get("WIKISYNC_FAKE_DIR") or os.path.join(
            tempfile.gettempdir(),
            "wikisync-fake-" + hashlib.sha256(vault.encode("utf-8")).hexdigest()[:10])
    return get_provider(manifest.provider, manifest, **kwargs)


def gate_left(manifest, provider):
    """The soft gate: True (and a message) when Brain Registry marks this brain Left."""
    status = brain_status(manifest, provider)
    if status == "Left":
        print("Brain Registry marks this brain Left: the Chief has frozen its subtree, "
              "nothing is pushed. If that is wrong, the Chief changes the row.", file=sys.stderr)
        return True
    return False


def cmd_push(args, provider_factory=None):
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    only = args.only.replace(os.sep, "/").strip("/") if args.only else None
    archive = bool(args.archive_removed or args.delete_removed)
    if args.delete_removed:
        log("--delete-removed archives now: a wiki page is deleted only by the Chief, by hand")
    here = this_computer()
    if manifest.push_machine and here and manifest.push_machine != here:
        print("NOT THIS COMPUTER: the wiki is pushed only from %s, and this is %s; nothing pushed. To push from "
              "here instead, set push_machine: %s in 99_Meta/wiki-sync.md." % (manifest.push_machine, here, here))
        return EXIT_OK
    assignment = read_assignment(vault)
    if args.if_due is not None:
        due = push_due(vault, manifest, assignment, args.if_due)
        if due is not None:
            print(due)
            return EXIT_OK
    try:
        provider = _provider_for(manifest, vault, provider_factory)
        if gate_left(manifest, provider):
            return EXIT_LEFT
        plan = make_plan(vault, manifest)
        skipped, outside = apply_assignment(plan, assignment)
        if only is not None and only in skipped:
            print("--only %s is under a topic handed to someone else: this brain no longer pushes it" % only,
                  file=sys.stderr)
            return EXIT_USAGE
        if only is not None and not any(
                e["path"] == only for kind in plan for e in plan[kind]):
            print("--only path is not under the roots or not in the manifest: %s" % only, file=sys.stderr)
            return EXIT_USAGE
        pusher = Pusher(vault, manifest, provider, dry_run=args.dry_run)
        pusher.run(plan, only=only, archive_removed=archive)
        c = pusher.counts
        if not args.dry_run and only is None and not c["failed"]:
            manifest.last_good_push = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            manifest.push_machine = manifest.push_machine or here
            pusher.save()
            if c["new"] + c["changed"]:
                stamp_root(manifest, provider, manifest.last_good_push, c["new"] + c["changed"])
    except AudienceError as exc:
        print("audience problem: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    except ProviderError as exc:
        provider_failed(exc, "push", vault)
        return EXIT_PROVIDER
    prefix = "dry run: " if args.dry_run else ""
    print(prefix + pusher.summary())
    for what in pusher.failures:
        print("  failed    %s" % what)
    if only is not None:
        outside = [p for p in outside if p == only]
    print_assignment(skipped, outside)
    if outside and not args.dry_run:
        print("  WARNING: %d page(s) went up outside your topics' home folders; %s." % (
            len(outside), raise_outside(manifest, assignment, outside)))
    return EXIT_UNVERIFIED if pusher.counts["failed"] else EXIT_OK


def this_computer():
    """This Mac's local host name (System Settings, Sharing), the name push_machine is checked against."""
    try:
        name = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
    except OSError:
        name = ""
    return name or socket.gethostname().split(".")[0]


def push_due(vault, manifest, assignment, hours):
    """None when a push is due (the last good push is older than `hours` and the plan has a change);
    else the one line that says why not."""
    plan = make_plan(vault, manifest)
    apply_assignment(plan, assignment)
    waiting = len(plan["new"]) + len(plan["changed"]) + len(plan.get("adopting", []))
    if not waiting:
        return "NOT DUE: nothing to push (the wiki already holds every page of your publishable layers)."
    last = manifest.last_good_push
    try:
        age = (datetime.datetime.now() - datetime.datetime.strptime(last, "%Y-%m-%d %H:%M")).total_seconds() / 3600
    except (TypeError, ValueError):
        return None  # no good push on record yet: due
    if 0 <= age < hours:
        return ("NOT DUE: the last good push was %.1f hours ago (%s), under %s hours; %d page(s) wait for the "
                "closeout push." % (age, last, ("%g" % hours), waiting))
    return None


def cmd_add_root(args):
    """Add one publishable layer to a connected vault's roots (the fifth, Company-Policies, on a vault connected
    before it). The law must name it; it may not sit inside or around a root already there."""
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    root = (args.root or "").replace(os.sep, "/").strip().strip("/")
    try:
        _, _, law = find_law(vault)
    except LawNotFound as exc:
        print("no publishable-layers law: %s" % exc, file=sys.stderr)
        return EXIT_NO_LAW
    if not root or not os.path.isdir(os.path.join(vault, *root.split("/"))):
        print("%r is not a folder in this vault; nothing was changed." % root, file=sys.stderr)
        return EXIT_USAGE
    if root in manifest.roots:
        print("%s is already a root; nothing was changed." % root)
        return EXIT_OK
    for r in manifest.roots:
        if root.startswith(r + "/") or r.startswith(root + "/"):
            print("%s and the root %s hold each other; nothing was changed." % (root, r), file=sys.stderr)
            return EXIT_USAGE
    try:
        reason = root_refusal(root, law)
    except LawUnreadable as exc:
        print("this vault's publishable-layers law cannot be read as a list of folders (%s), so %s cannot be "
              "checked against it; nothing was changed. The law is reworded first (breakthrough-vault-guardian)."
              % (exc, root), file=sys.stderr)
        return EXIT_NO_LAW
    if reason:
        print("%s, so %s is not publishable here; nothing was changed. The law is amended first "
              "(breakthrough-vault-guardian)." % (reason, root), file=sys.stderr)
        return EXIT_USAGE
    manifest.roots.append(root)
    manifest_mod.save(manifest, vault)
    print("added root %s (%d roots); the next push mirrors its pages." % (root, len(manifest.roots)))
    return EXIT_OK


FRONTLINE_CAP = "131001"


def provider_failed(exc, verb, vault):
    """Print a provider error and the Next that can work: a FAIL always carries one.

    What a push made before it stopped is in the manifest (saved after each step), so the same verb run
    again picks up there. Lark's own code is named. A push stopped by 131001 ("rpc fail") on a page create
    names the one cause seen on a real tenant: a Frontline seat's monthly document cap.
    """
    text = str(exc)
    print("provider error: %s" % text, file=sys.stderr)
    if " Next: " in text:
        return
    code = getattr(exc, "code", "") or ""
    said = (" Lark's code: %s." % code) if code else " Lark answered no code; its message is above."
    again = "`wikisync.py %s \"%s\"`" % (verb, vault)
    if getattr(exc, "denied", False):
        step = ("this login may not reach that page or folder: its Lark owner shares it with this account, or the "
                "person whose login reaches it runs the step; then run %s again." % again)
    elif getattr(exc, "fatal", False):
        step = "deal with the cause the message names, then run %s again." % again
    else:
        step = ("what was made before it stopped is kept in the manifest; run `wikisync.py verify \"%s\"` to see "
                "where it stands, then run %s again once, later: it picks up where it stopped." % (vault, again))
    print("Next: %s%s" % (step, said), file=sys.stderr)
    if verb == "push" and code == FRONTLINE_CAP:
        print("  On a Frontline seat, the seat's monthly document cap is one likely cause of 131001: the Chief "
              "checks that seat's licence in the Admin Console before the push is run again.", file=sys.stderr)


SHARING_DENIED = "denied"


def founder_holds(provider, token, founder):
    """(True, owner) only when the node's Lark owner reads back as the Chief's account.

    The one reason a page author may be refused a node's link sharing and
    still call it safe is that the Chief owns it. Any other owner,
    or no Chief configured, or an owner that cannot be read, is not that."""
    try:
        owner = provider.resolve(token).get("owner", "") or ""
    except ProviderError as exc:
        if exc.fatal:
            raise
        owner = ""
    return bool(founder) and owner == founder, owner


def check_sharing(provider, token, founder):
    """-> "closed", "held" (denied, Chief-owned), "denied" (denied, anyone else) or the open value."""
    try:
        return provider.read_link_sharing(token)
    except ProviderError as exc:
        if exc.denied and not exc.fatal:
            held, _ = founder_holds(provider, token, founder)
            return SHARING_HELD if held else SHARING_DENIED
        raise


def cmd_verify(args, provider_factory=None):
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    try:
        provider = _provider_for(manifest, vault, provider_factory)
    except ProviderError as exc:
        provider_failed(exc, "verify", vault)
        return EXIT_PROVIDER
    founder = manifest.founder_open_id
    clean, drift, unreachable, open_, held, owner_off = [], [], [], [], [], []
    denied, read = [], []

    def check_node(label, token):
        """Link sharing and Lark owner of any node, page or folder. False when unreachable."""
        try:
            sharing = check_sharing(provider, token, founder)
            owner = provider.resolve(token).get("owner", "") if founder else ""
        except ProviderError as exc:
            if exc.fatal:
                raise
            unreachable.append(label)
            print("  unreachable %s (%s)" % (label, exc))
            return False
        if sharing not in (SHARING_HELD, SHARING_DENIED):
            read.append(label)
        if sharing == SHARING_HELD:
            held.append(label)
        elif sharing == SHARING_DENIED:
            denied.append(label)
            print("  sharing     %s cannot be read by you and the Chief's account does not "
                  "own it: it may be open" % label)
        elif sharing != SHARING_CLOSED:
            open_.append(label)
            print("  sharing     %s is %s, not closed" % (label, sharing))
        if founder and owner != founder:
            owner_off.append(label)
            print("  lark owner  %s is %s, not the Chief's account" % (label, owner or "unreadable"))
        return True

    try:
        for label, node in manifest.all_nodes():
            if node.node_token:
                check_node(label, node.node_token)
        for path in sorted(manifest.pages):
            page = manifest.pages[path]
            try:
                content = provider.read_back(page.node_token, page.url)
            except ProviderError as exc:
                if exc.fatal:
                    raise
                unreachable.append(path)
                print("  unreachable %s (%s)" % (path, exc))
                continue
            if not check_node(path, page.node_token):
                continue
            if page.fingerprint and footer_marker(page.fingerprint) in content:
                clean.append(path)
            else:
                drift.append(path)
                print("  drift       %s" % path)
        for path in sorted(manifest.archived):
            check_node(path, manifest.archived[path].node_token)
    except ProviderError as exc:
        provider_failed(exc, "verify", vault)
        return EXIT_PROVIDER
    # A held node's link sharing is not read by this login, so the count of open
    # nodes covers only the nodes it read, and says so; with none read it gives no count at all.
    if not held:
        sharing_part = "link sharing open %d" % len(open_)
    elif read:
        sharing_part = "link sharing open %d of %d read" % (len(open_), len(read))
    else:
        sharing_part = "link sharing not read on any node"
    print("verify: clean %d, drift %d, unreachable %d, %s, held %d%s%s" % (
        len(clean), len(drift), len(unreachable), sharing_part, len(held),
        (", lark owner not the Chief %d" % len(owner_off)) if founder else "",
        (", link sharing unreadable %d" % len(denied)) if denied else ""))
    if held:
        print("  held: the Chief's account owns %d node(s), and your login cannot read their link sharing, so "
              "this verify did not check it. The Chief's weekly sharing sweep (maintenance) is the "
              "check for those" % len(held))
    bad = drift or unreachable or open_ or owner_off or denied
    return EXIT_UNVERIFIED if bad else EXIT_OK


def cmd_share_app(args, provider_factory=None):
    """Share the subtree root or one audience folder with an app, container, and record it."""
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    if not manifest.audience_layout:
        print("share-app needs the audience layout (a subtree root with audience folders)", file=sys.stderr)
        return EXIT_USAGE
    if not re.match(r"^cli_[A-Za-z0-9]+$", args.app_id or ""):
        print("--app-id takes an App ID (cli_...), never a secret", file=sys.stderr)
        return EXIT_USAGE
    try:
        on = ROOT_ROW if args.on == "root" else normalize(args.on)
        if on == ARCHIVE_FOLDER:
            print("the archive folder is shared with no app", file=sys.stderr)
            return EXIT_USAGE
        provider = _provider_for(manifest, vault, provider_factory)
        pusher = Pusher(vault, manifest, provider)
        token = pusher.ensure_root() if on == ROOT_ROW else pusher.ensure_audience(on)
        provider.share_app(token, args.app_id, args.perm)
    except AudienceError as exc:
        print("audience problem: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    except ProviderError as exc:
        provider_failed(exc, "share-app", vault)
        return EXIT_PROVIDER if (exc.fatal or not exc.denied) else EXIT_UNVERIFIED
    manifest.app_shares[(on, args.app_id)] = args.perm
    manifest_mod.save(manifest, vault)
    print("shared %s with %s (%s, this page and every page under it)" % (
        "the subtree root" if on == ROOT_ROW else "audience folder %s" % on, args.app_id, args.perm))
    return EXIT_UNVERIFIED if pusher.failures else EXIT_OK


def ancestor_titles(provider, token, limit=12):
    """Titles above a node, nearest first."""
    titles = []
    current = provider.resolve(token).get("parent", "")
    while current and len(titles) < limit:
        node = provider.resolve(current)
        titles.append(node.get("title", ""))
        current = node.get("parent", "")
    return titles


def cmd_adopt(args, provider_factory=None):
    """Queue a leaver's page for this brain; the node moves at the next push."""
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    if not manifest.audience_layout:
        print("adopt needs the audience layout (a subtree root with audience folders)", file=sys.stderr)
        return EXIT_USAGE
    rel = args.as_path.replace(os.sep, "/").strip("/")
    in_roots = any(rel.startswith(r + "/") for r in manifest.roots)
    if not in_roots or not os.path.isfile(os.path.join(vault, *rel.split("/"))):
        print("%s is not a note in your publishable layers yet: a page is adopted only after it "
              "was approved into your layer" % rel, file=sys.stderr)
        return EXIT_USAGE
    if rel in manifest.pages or rel in manifest.adopting:
        print("%s already has a page or a queued claim" % rel, file=sys.stderr)
        return EXIT_USAGE
    token = node_token_of(args.node) or args.node.rstrip("/").rsplit("/", 1)[-1]
    if token in manifest.known_tokens():
        print("node %s already belongs to this brain" % token, file=sys.stderr)
        return EXIT_USAGE
    try:
        audience = note_audience(vault, rel, manifest)
        if audience == ARCHIVE_FOLDER:
            raise AudienceError("%r is the archive folder's name, not an audience" % ARCHIVE_FOLDER)
        provider = _provider_for(manifest, vault, provider_factory)
        node = provider.resolve(token)
        titles = ancestor_titles(provider, token)
    except AudienceError as exc:
        print("audience problem: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    except ProviderError as exc:
        provider_failed(exc, "adopt", vault)
        return EXIT_PROVIDER
    was = pull_mod.audience_from_folders(titles, [a for a in manifest.audiences if a != ARCHIVE_FOLDER])
    if was == pull_mod.TO_FILL:
        was = MANAGEMENT
        log("no audience folder above %s: treated as %s, the narrowest" % (token, MANAGEMENT))
    if is_widening(was, audience) and not args.founder_approved_widening:
        print("the page sat in %r and your note says %r: that lets more people read it, which "
              "needs the Chief's yes. Narrow the note's audience, or run adopt again with "
              "--chief-approved-widening once the Chief said yes." % (was, audience),
              file=sys.stderr)
        return EXIT_USAGE
    manifest.adopting[rel] = Claim(token, node.get("url") or provider.page_url(token),
                                   args.came_from or "", was,
                                   "yes" if args.founder_approved_widening else "", today())
    manifest_mod.save(manifest, vault)
    print("queued %s for %s: the page moves into your subtree at your next closeout push "
          "(it stays frozen where it is until then)" % (token, rel))
    return EXIT_OK


def cmd_pull(args, provider_factory=None):
    """Write one wiki page back as markdown into 00_Inbox/re-home/. Never into a layer."""
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    token = node_token_of(args.node) or args.node.rstrip("/").rsplit("/", 1)[-1]
    try:
        provider = _provider_for(manifest, vault, provider_factory)
        node = provider.resolve(token)
        url = node.get("url") or provider.page_url(token)
        xml = provider.read_back(token, url)
        titles = ancestor_titles(provider, token)
    except ProviderError as exc:
        provider_failed(exc, "pull", vault)
        return EXIT_PROVIDER
    title = node.get("title") or token
    if title.startswith(ARCHIVED_PREFIX):
        title = title[len(ARCHIVED_PREFIX):]
    audiences = [a for a in manifest.audiences if a != ARCHIVE_FOLDER]
    text, losses = pull_mod.draft(title, xml, url, titles, audiences, today())
    name = re.sub(r"[\\/:*?\"<>|#^\[\]]", "-", title).strip(" .-") or token
    folder = os.path.join(vault, *pull_mod.REHOME_DIR.split("/"))
    path = os.path.join(folder, name + ".md")
    if os.path.exists(path):
        print("already pulled: %s (move or rename it first)" % os.path.relpath(path, vault), file=sys.stderr)
        return EXIT_USAGE
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("pulled %s to %s" % (url, os.path.relpath(path, vault).replace(os.sep, "/")))
    for tag in losses:
        log("the draft lost a %s block's shape, its words are kept" % tag)
    return EXIT_OK


def cmd_retire(args, provider_factory=None):
    """Archive a leaver's page in place: nobody took it over. Never a delete."""
    vault = os.path.abspath(args.vault)
    manifest = load_manifest(vault)
    if manifest is None:
        return EXIT_NOT_CONNECTED
    token = node_token_of(args.node) or args.node.rstrip("/").rsplit("/", 1)[-1]
    if token in manifest.known_tokens():
        print("node %s belongs to this brain: a page of your own is archived by removing its "
              "note and pushing with --archive-removed" % token, file=sys.stderr)
        return EXIT_USAGE
    try:
        provider = _provider_for(manifest, vault, provider_factory)
        url = provider.resolve(token).get("url") or provider.page_url(token)
        archive_in_place(provider, token, url, RETIRE_BANNER.format(date=today()))
    except ProviderError as exc:
        provider_failed(exc, "retire", vault)
        return EXIT_PROVIDER
    manifest.archived["retired/%s" % token] = Archived(token, url, today())
    manifest_mod.save(manifest, vault)
    print("retired %s in place: titled %r, kept, never deleted" % (url, ARCHIVED_PREFIX + "..."))
    return EXIT_OK


# [argument parsing]

def build_parser():
    p = argparse.ArgumentParser(
        prog="wikisync",
        description="Push a second brain's publishable layers into a team wiki, one way.")
    p.add_argument("--version", action="version", version="wikisync %s" % __version__)
    sub = p.add_subparsers(dest="verb")
    sub.required = True

    s = sub.add_parser("law", help="find the publishable-layers law in the vault's doctrine")
    s.add_argument("vault")

    s = sub.add_parser("init", help="connect a vault: write 99_Meta/wiki-sync.md")
    s.add_argument("vault")
    s.add_argument("--provider", choices=PROVIDER_NAMES, default="lark")
    s.add_argument("--space-id", default="")
    s.add_argument("--base-url", default="")
    s.add_argument("--roots", default="", help="comma-separated vault-relative folders")
    s.add_argument("--owner-name", default="", help="the page author's name printed on every page")
    s.add_argument("--lark-bin", default="lark-cli")
    s.add_argument("--profile", default="",
                   help="the lark-cli profile of this company (bootstrap-progress lark_profile:); "
                        "required for --provider lark, recorded, and carried by every later call")
    s.add_argument("--layout", choices=LAYOUTS, default=LAYOUT_AUDIENCE,
                   help="audience (default): subtree root, audience folders; flat: the 0.1 tree")
    s.add_argument("--subtree-root", default="",
                   help="the subtree root made for you: its node token or its /wiki/ link (reduced to the token)")
    s.add_argument("--subtree-title", default="", help="title of the subtree root the first push makes")
    s.add_argument("--chief-id", dest="founder_id", default="",
                   help="open_id of the Chief's account; every node's Lark owner moves to it")
    s.add_argument("--registry-base", default="",
                   help="registry Base token; a push first checks Brain Registry for Left")
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("set-profile", help="record the lark-cli profile in a manifest written without one")
    s.add_argument("vault")
    s.add_argument("--profile", required=True, help="the lark_profile in 99_Meta/bootstrap-progress.md")

    s = sub.add_parser("add-root", help="add a publishable layer the law names to a connected vault's roots")
    s.add_argument("vault")
    s.add_argument("--root", required=True, help="vault-relative folder, e.g. 04_Acme-Business-Wing/01_Assets/Company-Policies")

    s = sub.add_parser("plan", help="list new, changed, unchanged, removed and adopting pages")
    s.add_argument("vault")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("convert", help="print the DocxXML for one note")
    s.add_argument("vault")
    s.add_argument("file", help="vault-relative or absolute path of the note")
    s.add_argument("--stdout", action="store_true", help="print to stdout (the default)")

    s = sub.add_parser("push", help="create or overwrite wiki pages, verify by read-back")
    s.add_argument("vault")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--only", default=None, help="vault-relative path of one page")
    s.add_argument("--archive-removed", action="store_true",
                   help="archive the pages whose notes left the layers (never deleted)")
    s.add_argument("--delete-removed", action="store_true",
                   help="old name of --archive-removed; it archives, it never deletes")
    s.add_argument("--if-due", type=float, metavar="HOURS",
                   help="push only when the last good push is older than HOURS and the plan has a change; "
                        "otherwise print one line and exit 0 (Session open uses 20)")

    s = sub.add_parser("verify", help="re-read every node: content, link sharing, Lark owner")
    s.add_argument("vault")

    s = sub.add_parser("share-app", help="share the subtree root or an audience folder with an app")
    s.add_argument("vault")
    s.add_argument("--app-id", required=True)
    s.add_argument("--on", required=True, help='"root", or an audience: "Whole company", '
                                                '"Management only" or a department')
    s.add_argument("--perm", default="view", choices=("view", "edit"))

    s = sub.add_parser("adopt", help="queue a leaver's page for this brain (moves at the next push)")
    s.add_argument("vault")
    s.add_argument("--node", required=True, help="node token or /wiki/ url of the page")
    s.add_argument("--as", dest="as_path", required=True,
                   help="vault path of the note, already approved into your layer")
    s.add_argument("--from", dest="came_from", default="", help="the leaver's name, for the record")
    s.add_argument("--chief-approved-widening", dest="founder_approved_widening", action="store_true",
                   help="the Chief said yes to a wider audience than the page had")

    s = sub.add_parser("pull", help="write a wiki page back as markdown into 00_Inbox/re-home/")
    s.add_argument("vault")
    s.add_argument("--node", required=True, help="node token or /wiki/ url of the page")

    s = sub.add_parser("retire", help="archive a leaver's page in place (never deleted)")
    s.add_argument("vault")
    s.add_argument("--node", required=True, help="node token or /wiki/ url of the page")
    return p


def main(argv=None, provider_factory=None):
    args = build_parser().parse_args(argv)
    if args.verb == "law":
        return cmd_law(args)
    if args.verb == "init":
        return cmd_init(args)
    if args.verb == "set-profile":
        return cmd_set_profile(args)
    if args.verb == "add-root":
        return cmd_add_root(args)
    if args.verb == "plan":
        return cmd_plan(args)
    if args.verb == "convert":
        return cmd_convert(args)
    if args.verb == "push":
        return cmd_push(args, provider_factory)
    if args.verb == "verify":
        return cmd_verify(args, provider_factory)
    if args.verb == "share-app":
        return cmd_share_app(args, provider_factory)
    if args.verb == "adopt":
        return cmd_adopt(args, provider_factory)
    if args.verb == "pull":
        return cmd_pull(args, provider_factory)
    if args.verb == "retire":
        return cmd_retire(args, provider_factory)
    return EXIT_USAGE
