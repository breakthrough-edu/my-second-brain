"""Wiki back to markdown, for hand-over only.

The one reverse path in the whole system: a page a successor takes over is
pulled out of the wiki into ``00_Inbox/re-home/`` of the successor's vault,
never into a layer. What the push stripped cannot come back by itself, so
the draft says so: the family is read off the wiki folder the page sat in,
the audience off the audience folder, the page author and review date off
the mirror header, and everything else is marked to fill. A person reads it
and moves it into a layer; the AI never fills the frontmatter in for them.

Only the tags ``convert.py`` emits are understood; anything else keeps its
text and is listed as a loss.
"""
import re
from html.parser import HTMLParser

from .audience import MANAGEMENT, WHOLE_COMPANY
from .convert import HEADER_RE, NOT_REVIEWED

TO_FILL = "TO FILL"
REHOME_DIR = "00_Inbox/re-home"

# Wiki folder title (a vault folder name with its NN_ prefix stripped) to the
# family it holds. Read from the doctrine's publishable layers; a folder not
# listed leaves the type to fill.
FOLDER_FAMILY = {
    "sop": "sop",
    "lessons": "lesson",
    "methods": "method",
    "playbooks": "playbook",
    "company-policies": "policy",
}

FOOTER_RE = re.compile(r"^Published \S+ · fingerprint [0-9a-f]{12}$")


class _Node(object):
    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []


class _TreeBuilder(HTMLParser):
    VOID = ("br", "hr")

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.root = _Node("root", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(_Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def parse(xml):
    builder = _TreeBuilder()
    builder.feed(xml)
    builder.close()
    return builder.root


def text_of(node):
    if isinstance(node, str):
        return node
    return "".join(text_of(c) for c in node.children)


class Renderer(object):
    def __init__(self):
        self.losses = []

    def inline(self, node):
        if isinstance(node, str):
            return node
        inner = "".join(self.inline(c) for c in node.children)
        tag = node.tag
        if tag == "b":
            return "**%s**" % inner
        if tag in ("em", "i"):
            return "*%s*" % inner
        if tag == "del":
            return "~~%s~~" % inner
        if tag == "code":
            return "`%s`" % text_of(node)
        if tag == "a":
            return "[%s](%s)" % (inner, node.attrs.get("href", ""))
        if tag == "br":
            return "\n"
        if tag not in ("p", "span"):
            self.losses.append(tag)
        return inner

    def blocks(self, nodes, depth=0):
        out = []
        for node in nodes:
            if isinstance(node, str):
                if node.strip():
                    out.append(node.strip())
                continue
            out.extend(self.block(node, depth))
        return out

    def block(self, node, depth):
        tag = node.tag
        if tag == "p":
            return [self.inline(node)]
        if re.match(r"^h[1-6]$", tag):
            return ["#" * int(tag[1]) + " " + self.inline(node)]
        if tag == "hr":
            return ["---"]
        if tag == "pre":
            lang = node.attrs.get("lang", "")
            return ["```%s\n%s\n```" % (lang, text_of(node).rstrip("\n"))]
        if tag in ("ul", "ol"):
            return ["\n".join(self.list_lines(node, depth))]
        if tag == "checkbox":
            done = node.attrs.get("done", "false") == "true"
            return ["- [%s] %s" % ("x" if done else " ", self.inline(node))]
        if tag == "blockquote":
            inner = self.blocks(node.children, depth)
            return ["\n".join("> " + line for b in inner for line in b.split("\n"))]
        if tag == "callout":
            inner = self.blocks(node.children, depth)
            lines = ["> [!note]"] + ["> " + line for b in inner for line in b.split("\n")]
            return ["\n".join(lines)]
        if tag == "table":
            return [self.table(node)]
        self.losses.append(tag)
        return self.blocks(node.children, depth)

    def list_lines(self, node, depth):
        lines = []
        n = 0
        for item in node.children:
            if isinstance(item, str) or item.tag != "li":
                continue
            n += 1
            bullet = "%d." % n if node.tag == "ol" else "-"
            text_parts, nested = [], []
            for child in item.children:
                if not isinstance(child, str) and child.tag in ("ul", "ol"):
                    nested.extend(self.list_lines(child, depth + 1))
                else:
                    text_parts.append(self.inline(child))
            lines.append("%s%s %s" % ("    " * depth, bullet, "".join(text_parts).strip()))
            lines.extend(nested)
        return lines

    def table(self, node):
        rows = []

        def walk(n):
            for c in n.children:
                if isinstance(c, str):
                    continue
                if c.tag == "tr":
                    rows.append([self.inline(cell).replace("|", "\\|").replace("\n", " ").strip()
                                 for cell in c.children
                                 if not isinstance(cell, str) and cell.tag in ("th", "td")])
                else:
                    walk(c)
        walk(node)
        if not rows:
            return ""
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        out = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
        out.extend("| " + " | ".join(r) + " |" for r in rows[1:])
        return "\n".join(out)


def to_markdown(xml):
    """Return (header dict, markdown body, losses) for one page's DocxXML."""
    root = parse(xml)
    blocks = [c for c in root.children if not (isinstance(c, str) and not c.strip())]
    header = {}
    if blocks and not isinstance(blocks[0], str) and blocks[0].tag == "p":
        m = HEADER_RE.match(text_of(blocks[0]).strip())
        if m:
            header = {"page_author": m.group(1).strip(), "reviewed": m.group(2).strip()}
            blocks = blocks[1:]
    if blocks and not isinstance(blocks[-1], str) and blocks[-1].tag == "p":
        if FOOTER_RE.match(text_of(blocks[-1]).strip()):
            blocks = blocks[:-1]
    renderer = Renderer()
    body = "\n\n".join(b for b in renderer.blocks(blocks) if b is not None)
    return header, body, sorted(set(renderer.losses))


def family_from_folders(titles):
    """The family a page's wiki folders imply, nearest folder first, else TO FILL."""
    for title in titles:
        fam = FOLDER_FAMILY.get(title.strip().lower())
        if fam:
            return fam
    return TO_FILL


def audience_from_folders(titles, audiences):
    """The audience folder among a page's ancestors, else TO FILL."""
    known = set(audiences) | {WHOLE_COMPANY, MANAGEMENT}
    for title in titles:
        if title in known:
            return title
    return TO_FILL


def draft(title, xml, url, ancestors, audiences, pulled_on):
    """Return (markdown text, losses) for the re-home draft of one page.

    ``ancestors`` are the wiki folder titles above the page, nearest first."""
    header, body, losses = to_markdown(xml)
    reviewed = header.get("reviewed", "")
    if not reviewed or reviewed == NOT_REVIEWED:
        reviewed = ""
    meta = [
        ("type", family_from_folders(ancestors)),
        ("status", "re-home draft"),
        ("audience", audience_from_folders(ancestors, audiences)),
        ("owner", TO_FILL),
        ("received_from", header.get("page_author") or TO_FILL),
        ("last_verified", reviewed),
        ("source_wiki", url),
        ("pulled_on", pulled_on),
    ]
    lines = ["---"]
    for key, value in meta:
        lines.append("%s: %s" % (key, _yaml(value)) if value else "%s:" % key)
    lines.append("---")
    lines.append("")
    lines.append("# %s" % title)
    lines.append("")
    lines.append("> [!warning] Re-home draft, not in any layer yet")
    lines.append("> Pulled from the wiki on %s. Every key marked %s, and anything the mirror "
                 "could not carry (frontmatter, unpublished links, images, comments, the "
                 "swimlane map), is filled in by the person taking this page over before it "
                 "moves into a layer. Inherited, not yet reviewed." % (pulled_on, TO_FILL))
    lines.append("")
    lines.append(body)
    lines.append("")
    return "\n".join(lines), losses


def _yaml(value):
    if re.search(r"[:#\[\]{}]|^\s|\s$", value) or value == TO_FILL:
        return '"%s"' % value.replace('"', '\\"')
    return value
