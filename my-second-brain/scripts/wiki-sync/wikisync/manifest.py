"""Read and write the sync state file: ``<vault>/99_Meta/wiki-sync.md``.

The manifest is machine state, not a document: it carries no ``type:`` key.
Shape: a frontmatter block of simple ``key: value`` lines (``roots`` is one
inline list), then markdown tables: ``## Folders``, ``## Pages``, and, when
they hold anything, ``## Adopting``, ``## Archived`` and ``## App shares``.
The file is rewritten whole on every change, rows sorted.

Two layouts. ``flat`` is the layout wiki-sync 0.1 wrote: one folder node per
root directly under the space root. A manifest without a ``layout`` key is
read as ``flat``, so a vault connected before 0.2 keeps every address.
``audience`` is the company layout: one subtree root per brain, audience folders directly under it
(whole company, a department, management only), and the mirrored vault
folders under each audience folder.

Every node row carries two read-backs: ``link sharing`` (``closed`` when the
last read-back said so, ``held`` when the pusher may no longer read it
because the Chief's account owns the node) and ``lark owner`` (``self``
or ``founder``). Columns were only ever appended, so an older manifest
parses with those cells empty.
"""
import os
import re

MANIFEST_REL = os.path.join("99_Meta", "wiki-sync.md")

FRONT_KEYS = [
    "provider",
    "space_id",
    "base_url",
    "lark_bin",
    "lark_profile",
    "owner_name",
    "roots",
    "layout",
    "subtree_root",
    "subtree_title",
    "founder_open_id",
    "registry_base",
    "connected_on",
    "last_push",
    "last_good_push",
    "push_machine",
]

LAYOUT_FLAT = "flat"
LAYOUT_AUDIENCE = "audience"
LAYOUTS = (LAYOUT_FLAT, LAYOUT_AUDIENCE)

# Sentinels in the "vault folder" column. Angle brackets cannot appear in a
# vault path that syncs to Windows, and a wiki-sync vault path never starts
# with one.
ROOT_ROW = "<subtree root>"
AUDIENCE_ROW = "<audience folder>"

FOLDER_HEADER = ["vault folder", "node token", "audience", "link sharing", "lark owner"]
PAGE_HEADER = ["vault path", "node token", "url", "fingerprint", "pushed",
               "audience", "link sharing", "lark owner"]
ADOPT_HEADER = ["vault path", "node token", "url", "from", "was audience",
                "widening approved", "queued"]
ARCHIVE_HEADER = ["vault path", "node token", "url", "archived"]
SHARE_HEADER = ["on", "app id", "perm"]

SHARING_CLOSED = "closed"
SHARING_HELD = "held"
OWNER_SELF = "self"
OWNER_FOUNDER = "founder"

_SEP_CELL = re.compile(r"^:?-+:?$")


class ManifestError(Exception):
    """Raised when the manifest file cannot be parsed."""


class Node(object):
    """A folder-like node: the subtree root, an audience folder, or a vault folder."""

    __slots__ = ("node_token", "sharing", "lark_owner")

    def __init__(self, node_token="", sharing="", lark_owner=""):
        self.node_token = node_token
        self.sharing = sharing
        self.lark_owner = lark_owner

    def __eq__(self, other):
        return isinstance(other, Node) and (
            (self.node_token, self.sharing, self.lark_owner)
            == (other.node_token, other.sharing, other.lark_owner))

    def __repr__(self):
        return "Node(%r, %r, %r)" % (self.node_token, self.sharing, self.lark_owner)


class Page(object):
    """One mirrored page: where it lives in the wiki and what was pushed."""

    __slots__ = ("node_token", "url", "fingerprint", "pushed", "audience", "sharing", "lark_owner")

    def __init__(self, node_token="", url="", fingerprint="", pushed="",
                 audience="", sharing="", lark_owner=""):
        self.node_token = node_token
        self.url = url
        self.fingerprint = fingerprint
        self.pushed = pushed
        self.audience = audience
        self.sharing = sharing
        self.lark_owner = lark_owner

    def as_row(self):
        return [self.node_token, self.url, self.fingerprint, self.pushed,
                self.audience, self.sharing, self.lark_owner]

    def __eq__(self, other):
        return isinstance(other, Page) and self.as_row() == other.as_row()

    def __repr__(self):
        return "Page(%s)" % ", ".join(repr(c) for c in self.as_row())


class Claim(object):
    """A page queued by ``adopt``: moved into this brain at the next push.

    ``was_audience`` is the audience folder the page sat in on the leaver's
    side; ``widening`` is "yes" only when the Chief approved a wider
    audience."""

    __slots__ = ("node_token", "url", "came_from", "was_audience", "widening", "queued")

    def __init__(self, node_token="", url="", came_from="", was_audience="", widening="",
                 queued=""):
        self.node_token = node_token
        self.url = url
        self.came_from = came_from
        self.was_audience = was_audience
        self.widening = widening
        self.queued = queued

    def as_row(self):
        return [self.node_token, self.url, self.came_from, self.was_audience, self.widening,
                self.queued]

    def __eq__(self, other):
        return isinstance(other, Claim) and self.as_row() == other.as_row()


class Archived(object):
    """A page whose note left the publishable layers: archived in place, never deleted."""

    __slots__ = ("node_token", "url", "archived")

    def __init__(self, node_token="", url="", archived=""):
        self.node_token = node_token
        self.url = url
        self.archived = archived

    def as_row(self):
        return [self.node_token, self.url, self.archived]

    def __eq__(self, other):
        return isinstance(other, Archived) and self.as_row() == other.as_row()


class Manifest(object):
    """In-memory form of the state file."""

    def __init__(self):
        self.provider = "lark"
        self.space_id = ""
        self.base_url = ""
        self.lark_bin = "lark-cli"
        # The lark-cli profile every call carries: without one a call
        # would act as whichever login is active on this computer.
        self.lark_profile = ""
        self.owner_name = ""
        self.roots = []
        self.layout = LAYOUT_FLAT
        self.subtree_root = ""
        self.subtree_title = ""
        self.founder_open_id = ""
        self.registry_base = ""
        self.connected_on = ""
        self.last_push = ""
        # When the last push with nothing failed ended ("YYYY-MM-DD HH:MM"): push --if-due reads it.
        self.last_good_push = ""
        # The one computer that pushes (a vault kept on two computers must not push twice); set by the first good push.
        self.push_machine = ""
        self.root = Node()  # the subtree root's read-backs (token is subtree_root)
        self.audiences = {}  # audience folder title -> Node
        self.folders = {}  # (audience title or "", vault folder) -> Node
        self.pages = {}  # vault path -> Page
        self.adopting = {}  # vault path -> Claim
        self.archived = {}  # vault path -> Archived
        self.app_shares = {}  # (ROOT_ROW or audience title, app id) -> perm

    @property
    def audience_layout(self):
        return self.layout == LAYOUT_AUDIENCE

    # [parsing]

    @classmethod
    def parse(cls, text):
        m = cls()
        lines = text.split("\n")
        if not lines or lines[0].strip() != "---":
            raise ManifestError("manifest has no frontmatter block")
        end = None
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                end = i
                break
        if end is None:
            raise ManifestError("manifest frontmatter is not closed")
        for raw in lines[1:end]:
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            if ":" not in raw:
                raise ManifestError("bad frontmatter line: %r" % raw)
            key, value = raw.split(":", 1)
            key = key.strip()
            value = value.strip()
            if key == "roots":
                m.roots = _parse_inline_list(value)
            elif key in FRONT_KEYS:
                setattr(m, key, _unquote(value))
            # unknown keys are ignored so a future field does not break an old reader
        if m.layout not in LAYOUTS:
            raise ManifestError("unknown layout %r (expected flat or audience)" % m.layout)
        section = None
        for raw in lines[end + 1:]:
            line = raw.strip()
            if line.startswith("## "):
                section = line[3:].strip().lower()
                continue
            if not line.startswith("|") or section is None:
                continue
            cells = _split_row(line)
            if all(_SEP_CELL.match(c) for c in cells if c) and any(cells):
                continue
            if section == "folders":
                m._parse_folder_row(cells)
            elif section == "pages":
                if cells[:2] == PAGE_HEADER[:2]:
                    continue
                cells = _pad(cells, len(PAGE_HEADER))
                if cells[0]:
                    m.pages[cells[0]] = Page(*cells[1:])
            elif section == "adopting":
                if cells[:2] == ADOPT_HEADER[:2]:
                    continue
                cells = _pad(cells, len(ADOPT_HEADER))
                if cells[0]:
                    m.adopting[cells[0]] = Claim(*cells[1:])
            elif section == "archived":
                if cells[:2] == ARCHIVE_HEADER[:2]:
                    continue
                cells = _pad(cells, len(ARCHIVE_HEADER))
                if cells[0]:
                    m.archived[cells[0]] = Archived(*cells[1:])
            elif section == "app shares":
                if cells[:2] == SHARE_HEADER[:2]:
                    continue
                cells = _pad(cells, len(SHARE_HEADER))
                if cells[0] and cells[1]:
                    m.app_shares[(cells[0], cells[1])] = cells[2] or "view"
        return m

    def _parse_folder_row(self, cells):
        if cells[:2] == FOLDER_HEADER[:2]:
            return
        cells = _pad(cells, len(FOLDER_HEADER))
        folder, token, audience, sharing, owner = cells
        if not folder:
            return
        node = Node(token, sharing, owner)
        if folder == ROOT_ROW:
            self.root = Node(self.subtree_root or token, sharing, owner)
            if not self.subtree_root:
                self.subtree_root = token
        elif folder == AUDIENCE_ROW:
            if audience:
                self.audiences[audience] = node
        else:
            self.folders[(audience, folder)] = node

    # [rendering]

    def render(self):
        out = ["---"]
        for key in FRONT_KEYS:
            value = getattr(self, key)
            if key == "roots":
                out.append("roots: [%s]" % ", ".join(self.roots))
            else:
                out.append("%s: %s" % (key, value) if value != "" else "%s:" % key)
        out.append("---")
        out.append("")
        out.append("# Wiki sync state")
        out.append("")
        out.append("## Folders")
        out.append("")
        out.append(_row(FOLDER_HEADER))
        out.append(_row(["---"] * len(FOLDER_HEADER)))
        if self.subtree_root:
            out.append(_row([ROOT_ROW, self.subtree_root, "", self.root.sharing, self.root.lark_owner]))
        for title in sorted(self.audiences):
            n = self.audiences[title]
            out.append(_row([AUDIENCE_ROW, n.node_token, title, n.sharing, n.lark_owner]))
        for audience, folder in sorted(self.folders, key=lambda k: (k[1], k[0])):
            n = self.folders[(audience, folder)]
            out.append(_row([folder, n.node_token, audience, n.sharing, n.lark_owner]))
        out.append("")
        out.append("## Pages")
        out.append("")
        out.append(_row(PAGE_HEADER))
        out.append(_row(["---"] * len(PAGE_HEADER)))
        for path in sorted(self.pages):
            out.append(_row([path] + self.pages[path].as_row()))
        out.append("")
        for title, header, table in (("Adopting", ADOPT_HEADER, self.adopting),
                                     ("Archived", ARCHIVE_HEADER, self.archived)):
            if not table:
                continue
            out.append("## %s" % title)
            out.append("")
            out.append(_row(header))
            out.append(_row(["---"] * len(header)))
            for path in sorted(table):
                out.append(_row([path] + table[path].as_row()))
            out.append("")
        if self.app_shares:
            out.append("## App shares")
            out.append("")
            out.append(_row(SHARE_HEADER))
            out.append(_row(["---"] * len(SHARE_HEADER)))
            for on, app in sorted(self.app_shares):
                out.append(_row([on, app, self.app_shares[(on, app)]]))
            out.append("")
        return "\n".join(out)

    # [helpers]

    def all_nodes(self):
        """Every folder-like node as (label, Node), the root first."""
        out = []
        if self.subtree_root:
            out.append((ROOT_ROW, self.root))
        for title in sorted(self.audiences):
            out.append(("%s %s" % (AUDIENCE_ROW, title), self.audiences[title]))
        for audience, folder in sorted(self.folders, key=lambda k: (k[1], k[0])):
            label = "%s (%s)" % (folder, audience) if audience else folder
            out.append((label, self.folders[(audience, folder)]))
        return out

    def known_tokens(self):
        """Every node token this brain holds: root, folders, pages, claims, archived pages."""
        tokens = set()
        if self.subtree_root:
            tokens.add(self.subtree_root)
        tokens.update(n.node_token for n in self.audiences.values())
        tokens.update(n.node_token for n in self.folders.values())
        tokens.update(p.node_token for p in self.pages.values())
        tokens.update(c.node_token for c in self.adopting.values())
        tokens.update(a.node_token for a in self.archived.values())
        tokens.discard("")
        return tokens

    def page_url_index(self):
        """Lowercase basename (no extension) and lowercase full path -> url.

        Used by the converter to resolve wikilinks. A basename that several
        pages share keeps the first in sorted path order."""
        index = {}
        for path in sorted(self.pages):
            url = self.pages[path].url
            stem = path.rsplit("/", 1)[-1]
            if stem.lower().endswith(".md"):
                stem = stem[:-3]
            full = path[:-3] if path.lower().endswith(".md") else path
            index.setdefault(stem.lower(), url)
            index.setdefault(full.lower(), url)
        return index


def manifest_path(vault):
    return os.path.join(vault, MANIFEST_REL)


def load(vault):
    """Return the Manifest for a vault, or None when it is not connected."""
    path = manifest_path(vault)
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return Manifest.parse(fh.read())


def save(manifest, vault):
    path = manifest_path(vault)
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(manifest.render())
    os.replace(tmp, path)


def _row(cells):
    return "| " + " | ".join(cells) + " |"


def _split_row(line):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in body.split("|")]


def _pad(cells, n):
    return (cells + [""] * n)[:n]


def _parse_inline_list(value):
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    items = [_unquote(v.strip()) for v in value.split(",")]
    return [v for v in items if v]


def _unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value
