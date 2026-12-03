"""Find the publishable-layers law in a vault's own doctrine, by its words.

The law's number is not fixed: a vault that amended §4 before this law
arrived may hold it under another number, or not at all. So the law is the
numbered item in §4 whose bold opening names "publishable layers", and
nothing else counts.
"""
import os
import re

DOCTRINE = os.path.join("99_Meta", "structure-doctrine.md")
SECTION_RE = re.compile(r"^##\s+4\b")
NEXT_SECTION_RE = re.compile(r"^##\s")
ITEM_RE = re.compile(r"^(\d+)\.\s+(.*)$")
LEAD_RE = re.compile(r"\*\*(.+?)\*\*")
WORDS = "publishable layers"


class LawNotFound(Exception):
    pass


def find_law(vault):
    """Return (number, lead, text) for the publishable-layers law.

    Raises LawNotFound with a plain reason when the doctrine is missing, has
    no §4, or §4 holds no law whose bold opening names the publishable
    layers."""
    path = os.path.join(vault, DOCTRINE)
    if not os.path.isfile(path):
        raise LawNotFound("no doctrine at %s" % DOCTRINE)
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    section = None
    for i, line in enumerate(lines):
        if SECTION_RE.match(line):
            section = []
            for rest in lines[i + 1:]:
                if NEXT_SECTION_RE.match(rest):
                    break
                section.append(rest)
            break
    if section is None:
        raise LawNotFound("%s has no section 4" % DOCTRINE)
    items, current = [], None
    for line in section:
        m = ITEM_RE.match(line)
        if m:
            current = [int(m.group(1)), m.group(2)]
            items.append(current)
        elif current is not None and line.strip():
            current[1] += "\n" + line
        elif not line.strip():
            current = None
    for number, text in items:
        lead = LEAD_RE.search(text)
        if lead and WORDS in lead.group(1).lower():
            return number, lead.group(1), text
    raise LawNotFound("section 4 of %s has no law that opens with the publishable layers" % DOCTRINE)


# The publishable list is read off the law's own words: the backticked folders
# before the sentence that starts the private list ("Everything else is private
# by default and stays home: ..."). Anything the parser cannot read closes the
# fence; the whole law text is never searched, because the private list names
# rooms too (Employees/, Clients/), and a name found there is not a licence.
PRIVATE_MARK_RE = re.compile(r"(?i)everything else|private by default|stays? home")
FOLDER_RE = re.compile(r"`([^`\s]+/)`")
WING_RE = re.compile(r"^\d\d_.+-Business-Wing$")
PLACEHOLDER_RE = re.compile(r"<[^>]+>")


class LawUnreadable(Exception):
    pass


def layer_lists(law_text):
    """Return (publishable, private): the backticked folders the law names on
    each side of its private-list sentence, without their trailing slash.

    Raises LawUnreadable when the law has no private-list sentence, names no
    publishable folder in backticks before it, or names one folder on both
    sides."""
    body = law_text.split("**", 2)[2] if law_text.count("**") >= 2 else law_text
    m = PRIVATE_MARK_RE.search(body)
    if not m:
        raise LawUnreadable("the law has no sentence that starts its private list (\"Everything else is private "
                            "by default and stays home: ...\")")
    cut = body.rfind(". ", 0, m.start())
    head = body[:cut + 1] if cut != -1 else body[:m.start()]
    tail = body[len(head):]
    end = tail.find(". ", m.start() - len(head))
    private_clause = tail if end == -1 else tail[:end + 1]
    publishable = [t.rstrip("/") for t in FOLDER_RE.findall(head)]
    private = [t.rstrip("/") for t in FOLDER_RE.findall(private_clause)]
    if not publishable:
        raise LawUnreadable("the law names no publishable folder in backticks before its private list")
    both = sorted(set(publishable) & set(private))
    if both:
        raise LawUnreadable("the law names %s as publishable and as private" % ", ".join(t + "/" for t in both))
    return publishable, private


def _layer_pattern(token):
    rx = "[^/]+".join(re.escape(piece) for piece in PLACEHOLDER_RE.split(token))
    if "/" in token or re.match(r"\d\d_", token):
        return rx
    return "01_Assets/" + rx  # a bare room pattern such as <Brand>-Brand-Assets sits in 01_Assets


def root_refusal(root, law_text):
    """Return None when the vault-relative root sits at or inside a layer the
    law names as publishable, else the plain reason it is refused.

    Raises LawUnreadable when the law's lists cannot be read."""
    publishable, private = layer_lists(law_text)
    parts = (root or "").replace("\\", "/").strip("/").split("/")
    if any(p in ("", ".", "..") for p in parts):
        return "%r is not a plain folder path inside the vault" % root
    if not WING_RE.match(parts[0]) or len(parts) < 2:
        return ("%s is not inside a business wing, and only parts of a business wing are publishable"
                % "/".join(parts))
    rest = "/".join(parts[1:])
    for token in publishable:
        if re.match(r"^%s(/.*)?$" % _layer_pattern(token), rest):
            return None
    for token in private:
        if re.match(r"^%s(/.*)?$" % _layer_pattern(token), rest):
            return "this vault's publishable-layers law keeps %s/ home" % token
    leaf = parts[-1]
    if leaf in private:
        return "this vault's publishable-layers law keeps %s/ home" % leaf
    return "this vault's publishable-layers law does not name %s/" % leaf
