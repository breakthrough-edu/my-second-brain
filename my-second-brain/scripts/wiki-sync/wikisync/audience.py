"""Audiences: who a published page is for.

Each brain's subtree holds one folder per audience directly under its root:
the whole company, a department, or management only. A note says its
audience in its frontmatter (``audience:``); a note that says nothing lands
in management only, the narrowest.

Narrowing and widening matter at hand-over: a successor may keep
a page's audience or narrow it; widening needs the Chief's yes.
"""
import re

WHOLE_COMPANY = "Whole company"
MANAGEMENT = "Management only"

_WHOLE = ("whole company", "company", "everyone", "all", "全公司", "所有人")
_MANAGEMENT = ("management only", "management", "mgmt", "仅管理层", "管理层")

# A department name becomes a folder title and a manifest cell: no pipe, no
# angle brackets, no line break, no slash.
_BAD = re.compile(r"[|<>/\\\n\r]")


class AudienceError(Exception):
    pass


def audience_of(meta):
    """The audience folder title for a note's frontmatter dict."""
    return normalize(meta.get("audience", ""))


def normalize(value):
    """Map a written audience to its folder title. Empty means management only."""
    text = " ".join((value or "").split())
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    if text.startswith("[") and text.endswith("]"):
        raise AudienceError("audience must be one value, not a list: %s" % value)
    if not text:
        return MANAGEMENT
    low = text.lower()
    if low in _WHOLE:
        return WHOLE_COMPANY
    if low in _MANAGEMENT:
        return MANAGEMENT
    if _BAD.search(text):
        raise AudienceError("a department name cannot hold | < > / or a line break: %s" % value)
    return text


def rank(title):
    """0 management only (narrowest), 1 a department, 2 the whole company."""
    if title == MANAGEMENT:
        return 0
    if title == WHOLE_COMPANY:
        return 2
    return 1


def is_widening(old, new):
    """True when moving a page from ``old`` to ``new`` lets more or other people read it.

    Same audience, or a strictly narrower one, is not widening. One department
    to another is: different people read it (a re-route across
    departments needs the Chief)."""
    if old == new:
        return False
    if rank(new) < rank(old):
        return False
    return True
