#!/usr/bin/env python3
"""
sop-canvas-accept.py: the parity harness for the SOP canvas (breakthrough-sop-builder,
canvas/template.html and scripts/sopboard.py). It holds the canvas to what JW approved
on 19/12/2026: the same UI format and the same functions, not the same bytes.

WHAT IT RUNS AGAINST
    --page <template.html> --script <sopboard.py>, by default the payload's own. The
    same harness runs against the approved version (the frozen sop-canvas-light repo
    at tag approved-2026-12-19) to record the goldens, and against the product to
    compare. Fixtures are public only: dev/fixtures/sop-canvas/boards/, written by
    make-boards.py (the filter trader with and without a vault, the trader locked,
    an empty board, a 60 step board, a board of long Chinese words). Every gesture
    runs in a throwaway folder; nothing in the repo is written unless --record.

THE LAYERS (golden files in dev/fixtures/sop-canvas/golden/)
    P1 Function  For each gesture script: the board the page hands back (as a delta
                 from the fixture), the Copy block's shape, and the full report
                 `canvas-in` prints with its exit code. p1/<gesture>.json
    P2 Parts     The visible parts checklist, in canvas mode and in the filed map:
                 each part found, visible, in its container and answering. p2-parts.json
    P3 Look      Computed colours, radius, blur, font size and each box's place and
                 size (within 2 px) at a 1440 x 900 window. p3-look.json
    P4 Words     Every frame string the page shows, in EN and 中文. p4-words.json
    P5 Sheet     --sheet DIR writes screenshots in pairs (approved and this page, with
                 --ref-page and --ref-script) and an index.html. Eyes only, no pass or fail.
    Also, never golden: every fixture loads with zero console errors in canvas mode
    and as the filed map, and the page's step numbers equal sopboard.flow_order.

THE APPROVAL RULE
    golden/APPROVED.md lists the sha256 of every P1, P2 and P3 golden file, the commit
    it was recorded from and the date of JW's yes. A P1, P2 or P3 file whose hash is not
    listed fails the run: "a golden changed without an approval line". A P4 file may be
    re-recorded by a maintainer for a wording fix, with one line in golden/CHANGES.md
    that carries its new hash and says why. --record writes the goldens and prints the
    lines; it never writes APPROVED.md.

USAGE
    python3 dev/sop-canvas-accept.py                       # compare the payload to the goldens
    python3 dev/sop-canvas-accept.py --page P --script S --record
    python3 dev/sop-canvas-accept.py --only add-step-dblclick,copy-note
    python3 dev/sop-canvas-accept.py --sheet /tmp/sheet --ref-page P --ref-script S
    python3 dev/sop-canvas-accept.py --list               # the gestures and the coverage table

Green means the page does what the approved page did on these gestures. Whether a
student can run a sitting with it is a question only a clean session answers.
"""

import argparse
import contextlib
import faulthandler
import signal
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sop_chrome as C  # noqa: E402

REPO = os.path.dirname(HERE)
SKILL = os.path.join(REPO, "my-second-brain", "skills", "breakthrough-sop-builder")
DEF_PAGE = os.path.join(SKILL, "canvas", "template.html")
DEF_SCRIPT = os.path.join(SKILL, "scripts", "sopboard.py")
FX = os.path.join(HERE, "fixtures", "sop-canvas")
BOARDS = os.path.join(FX, "boards")
GOLD = os.path.join(FX, "golden")
W, H = 1440, 900

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  [%s]" % str(detail)[:600]) if detail and not ok else ""))


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ------------------------------------------------------------------ the script under test

class Script:
    """sopboard.py at a given path, with a given page as its template."""

    def __init__(self, script, page):
        self.script, self.page = os.path.abspath(script), os.path.abspath(page)
        self.dir = os.path.dirname(self.script)

    def py(self, code, *args):
        pre = "import sys,json; sys.path.insert(0, %r); import sopboard as sb\n" % self.dir
        p = subprocess.run([sys.executable, "-c", pre + code] + list(args), capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout + p.stderr

    def canvas(self, folder):
        return self.py("sys.exit(sb.cmd_canvas(sys.argv[1], template=sys.argv[2]))", folder, self.page)

    def filed(self, board_path, out):
        return self.py("b = json.load(open(sys.argv[1], encoding='utf-8'))\n"
                       "fs = sb.sort_findings(sb.lint(b, b['meta'].get('mode', 'vault')))\n"
                       "open(sys.argv[2], 'w', encoding='utf-8').write(sb.page_html(b, sb.printed(b, findings=fs), template=sys.argv[3]))",
                       board_path, out, self.page)

    def flow(self, board_path):
        code, out = self.py("b = json.load(open(sys.argv[1], encoding='utf-8'))\n"
                            "print(json.dumps({w: {sid: i + 1 for i, sid in enumerate(sb.flow_order(b['boards'][w]))} for w in ('before', 'after')}))",
                            board_path)
        return json.loads(out.strip().splitlines()[-1]) if code == 0 else None

    def cli(self, *args):
        p = subprocess.run([sys.executable, self.script] + list(args), capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout + p.stderr


# ------------------------------------------------------------------ normalizing what is compared

def delta(a, b, path=""):
    """What changed from a to b, as sorted (path, new value) pairs; a removed key reads <gone>."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            p = "%s.%s" % (path, k) if path else k
            if k not in b:
                out.append([p, "<gone>"])
            elif k not in a:
                out.append([p, b[k]])
            else:
                out += delta(a[k], b[k], p)
    elif isinstance(a, list) and isinstance(b, list) and all(isinstance(x, dict) and "id" in x for x in a + b):
        ia, ib = {x["id"]: x for x in a}, {x["id"]: x for x in b}
        for k in sorted(set(ia) | set(ib), key=lambda s: (re.sub(r"\d+", "", s), int(re.sub(r"\D", "", s) or 0))):
            p = "%s[%s]" % (path, k)
            if k not in ib:
                out.append([p, "<gone>"])
            elif k not in ia:
                out.append([p, ib[k]])
            else:
                out += delta(ia[k], ib[k], p)
        if [x["id"] for x in a if x["id"] in ib] != [x["id"] for x in b if x["id"] in ia]:
            out.append([path + "<order>", [x["id"] for x in b]])
    elif a != b:
        out.append([path, b])
    return out


def norm_block(text):
    lines = text.strip("\n").split("\n")
    head = [re.sub(r"\| at: [0-9T:\-]+Z", "| at: <time>", l) for l in lines[:4]]
    return {"head": head, "payload_lines": len(lines) - 5, "end": lines[-1]}


def norm_report(text, folder):
    t = text.replace(os.path.realpath(folder), "<folder>").replace(folder, "<folder>")
    t = re.sub(r"copy-\d+-rev-\d+\.txt", "copy-<n>-rev-<r>.txt", t)
    return [l.rstrip() for l in t.strip("\n").split("\n")]


def norm_toast(s):
    return re.sub(r"\b\d{1,2}:\d{2}(\s?[AP]M)?\b", "<time>", s or "")


# ------------------------------------------------------------------ one gesture's world

PAGE_READY = "document.body.classList.contains('ready') || !!document.getElementById('nolive')"


class G:
    """A gesture's tools: a folder with a canvas written from a fixture, the page open in Chrome."""

    def __init__(self, h, name, fixture):
        self.h, self.br, self.name, self.fixture = h, h.br, name, fixture
        self.root = os.path.join(h.tmp, "g", name)
        shutil.rmtree(self.root, ignore_errors=True)
        self.folder = os.path.join(self.root, "Process-sop-draft")
        os.makedirs(os.path.join(self.folder, ".canvas"))
        self.board0 = load(os.path.join(BOARDS, fixture + ".board.json"))
        dump(os.path.join(self.folder, "board.json"), self.board0)
        uid = hashlib.md5(name.encode()).hexdigest()[:8]
        dump(os.path.join(self.folder, ".canvas", "state.json"), {"uid": uid, "rev": None, "last_copy": 0, "applied_since": False})
        code, out = h.S.canvas(self.folder)
        if code:
            raise RuntimeError("canvas refused the fixture: %s" % out)
        self.rounds, self.extra, self.toasts = [], {}, []
        self.open()

    def open(self):
        br = self.br
        br.goto(C.file_url(os.path.join(self.folder, "canvas.html")), PAGE_READY)
        br.js("localStorage.clear(); sessionStorage.clear()")
        br.reload(PAGE_READY)
        self.settle()

    def settle(self, t=0.35):
        time.sleep(t)

    # selectors
    @staticmethod
    def card(which, sid):
        return '.boardwrap[data-board="%s"] .card[data-step="%s"]' % (which, sid)

    @staticmethod
    def cell(which, lane, stage):
        return '.boardwrap[data-board="%s"] [data-cell="%s|%s"]' % (which, lane, stage)

    @staticmethod
    def lane(which, lid):
        return '.boardwrap[data-board="%s"] .lane[data-lane="%s"]' % (which, lid)

    @staticmethod
    def stage(which, sid):
        return '.boardwrap[data-board="%s"] .shead[data-stage="%s"]' % (which, sid)

    def view(self, which):
        if self.br.js("document.getElementById('view-toggle').getAttribute('data-v')") != which:
            self.br.click_el('#view-toggle button[data-v="%s"]' % which, scroll=False)
            self.settle(0.6)

    def toast(self):
        t = self.br.js("(function(){var e=document.getElementById('toast');return e&&e.classList.contains('on')?e.textContent:'';})()")
        self.toasts.append(norm_toast(t))
        return t

    def rect(self, sel):
        r = self.br.rect(sel, scroll=True)
        if not r or not r["w"]:
            raise RuntimeError("not on the page: %s" % sel)
        time.sleep(0.12)
        return self.br.rect(sel)

    def click(self, sel, **kw):
        self.br.click_el(sel, **kw)
        self.settle()

    def dbl(self, sel):
        self.br.click_el(sel, dbl=True)
        self.settle()

    def dbl_cell(self, which, lane, stage, fx=0.5, fy=0.75):
        r = self.rect(self.cell(which, lane, stage))
        self.br.dblclick(r["l"] + r["w"] * fx, r["t"] + r["h"] * fy)
        self.settle()

    def type(self, text, enter=True):
        self.br.type(text)
        if enter:
            self.br.key("Enter")
        self.settle()

    def drag_to(self, a, b, modifiers=0):
        self.br.drag((a[0], a[1]), (b[0], b[1]), modifiers=modifiers)
        self.settle(0.6)

    def both(self, a_sel, b_sel):
        """Bring two things into the window together: a in view, then the board scrolled so b shows too."""
        self.rect(a_sel)
        rb = self.br.rect(b_sel)
        if not rb or not rb["w"]:
            raise RuntimeError("not on the page: %s" % b_sel)
        ra = self.br.rect(a_sel)
        dy = 0
        if rb["b"] > H - 70:
            dy = min(rb["b"] - (H - 90), ra["t"] - 150)
        elif rb["t"] < 90:
            dy = max(rb["t"] - 110, ra["b"] - (H - 70))
        dx = 0
        right = W - 420          # the side panel floats over the right of the board
        if rb["r"] > right:
            dx = min(rb["r"] - (right - 20), ra["l"] - 200)
        elif rb["l"] < 200:
            dx = max(rb["l"] - 220, ra["r"] - (right - 20))
        if dx or dy:
            self.br.js("document.getElementById('board-scroll').scrollBy(%d, %d)" % (dx, dy))
            time.sleep(0.25)
        return self.br.rect(a_sel), self.br.rect(b_sel)

    def card_to_cell(self, which, sid, lane, stage, fx=0.5, fy=0.5):
        ra, rb = self.both(self.card(which, sid), self.cell(which, lane, stage))
        a = (ra["x"], ra["t"] + 12)
        self.drag_to(a, (rb["l"] + rb["w"] * fx, rb["t"] + rb["h"] * fy))

    def handle_to(self, which, sid, target_sel, teal=False, modifiers=0, fx=0.5, fy=0.5):
        """Drag a card's blue (or teal) handle onto target_sel."""
        c = self.card(which, sid)
        ra, rb = self.both(c, target_sel)
        if not self.br.js("(function(s,x,y){var e=document.elementFromPoint(x,y);return !!(e&&e.closest(s));})(%s,%f,%f)" % (json.dumps(c), ra["x"], ra["y"])):
            raise RuntimeError("%s is covered where it would be grabbed" % sid)
        self.br.hover(ra["x"], ra["y"])
        time.sleep(0.2)
        d = self.br.rect(c + (" [data-wdot]" if teal else " .dot:not([data-wdot])"))
        if not d or not d["w"]:
            raise RuntimeError("no %s handle on %s" % ("teal" if teal else "blue", sid))
        self.drag_to((d["x"], d["y"]), (rb["l"] + rb["w"] * fx, rb["t"] + rb["h"] * fy), modifiers=modifiers)

    def set_select(self, sel, value):
        ok = self.br.js("(function(s,v){var e=document.querySelector(s); if(!e) return false; e.focus(); e.value=v;"
                        " e.dispatchEvent(new Event('change',{bubbles:true})); return e.value===v;})(%s,%s)" % (json.dumps(sel), json.dumps(value)))
        if not ok:
            raise RuntimeError("no option %r in %s" % (value, sel))
        self.settle(0.5)

    def fill(self, sel, text):
        """A panel field: click it, select what is there, type, Tab out (the change fires on blur)."""
        self.click(sel, scroll=False)
        self.br.select_all()
        self.br.type(text)
        self.br.key("Tab")
        self.settle(0.5)

    def key(self, name, modifiers=0):
        self.br.key(name, modifiers=modifiers)
        self.settle(0.5)

    def undo(self):
        self.br.key("z", modifiers=4)
        self.settle(0.5)

    def redo(self):
        self.br.key("z", modifiers=4 | 8)
        self.settle(0.5)

    def confirm(self, yes=True):
        self.click('.pop [data-pop="%s"]' % ("yes" if yes else "no"), scroll=False)

    # the hand-back
    def copy(self, note=""):
        br = self.br
        br.click_el("#cv-copy", scroll=False)
        self.settle(0.3)
        if not br.wait("!!document.querySelector('#cv-dialog [data-cv-note]')", 5):
            raise RuntimeError("the Copy dialog did not open")
        if note:
            br.type(note)
        br.click_el('#cv-dialog [data-cv="copy"]', scroll=False)
        br.wait("(document.querySelector('#cv-dialog [data-cv-msg]')||{}).textContent", 8)
        text = br.js("document.querySelector('#cv-dialog [data-cv-block]').value")
        msg = br.js("document.querySelector('#cv-dialog [data-cv-msg]').textContent")
        br.click_el('#cv-dialog [data-cv="close"]', scroll=False)
        self.settle(0.3)
        return text, msg

    def copy_in(self, note="", label=None):
        """Copy, then `canvas-in --file` the block: one round of the golden."""
        text, _ = self.copy(note)
        return self.take(text, label)

    def take(self, text, label=None):
        n = len(self.rounds) + 1
        path = os.path.join(self.root, "block-%d.txt" % n)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        code, out = self.h.S.cli("canvas-in", self.folder, "--file", path)
        payload = json.loads("".join(text.strip("\n").split("\n")[4:-1]))
        self.rounds.append({"label": label or "copy %d" % n, "block": norm_block(text), "delta": delta(self.board0, payload["board"]),
                            "note": payload.get("note", ""), "view": payload.get("view"),
                            "canvas_in": {"exit": code, "report": norm_report(out, self.folder)}})
        return code, out

    def rewrite(self):
        code, out = self.h.S.canvas(self.folder)
        if code:
            raise RuntimeError("canvas: %s" % out)

    def apply(self, ops):
        return self.h.S.cli("apply", self.folder, json.dumps(ops, ensure_ascii=False))

    def numbers(self, which):
        return self.br.js("(function(w){var o={};document.querySelectorAll('.boardwrap[data-board=\"'+w+'\"] .card[data-step]').forEach(function(c){"
                          "var n=c.querySelector('.num');o[c.getAttribute('data-step')]=n?n.textContent.trim():'';});return o;})(%s)" % json.dumps(which))

    def result(self):
        if not self.rounds:
            self.copy_in()
        return {"gesture": self.name, "fixture": self.fixture, "rounds": self.rounds, "toasts": self.toasts, "extra": self.extra}


# ------------------------------------------------------------------ the gesture scripts

GESTURES = []


def gesture(name, fixture="example", covers=""):
    def wrap(fn):
        GESTURES.append((name, fixture, covers, fn))
        return fn
    return wrap


@gesture("add-step-dblclick", covers="B4 steps: double click an empty cell, new step, editor open")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.extra["editor"] = g.br.js("!!document.querySelector('.card.draft textarea')")
    g.type("Check the order against stock")


@gesture("add-step-esc", covers="B4 / D8: Esc on a new step leaves nothing")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.br.type("Never kept")
    g.key("Escape")


@gesture("edit-words-enter", covers="B4 steps: double click a card's words, Enter commits")
def _(g):
    g.dbl(g.card("before", "T3") + " .txt")
    g.br.select_all()
    g.type("Ask Mei which orders go today, pick and load")


@gesture("edit-words-esc", covers="B4 steps: Esc cancels")
def _(g):
    g.dbl(g.card("before", "T3") + " .txt")
    g.br.select_all()
    g.br.type("Thrown away")
    g.key("Escape")


@gesture("edit-words-click-outside", covers="A2 row 5: clicking outside commits")
def _(g):
    g.dbl(g.card("before", "T4") + " .txt")
    g.br.select_all()
    g.br.type("Deliver, the client signs")
    r = g.rect(g.cell("before", "L4", "S2"))
    g.br.click(r["x"], r["y"])
    g.settle(0.5)


@gesture("drag-other-person", covers="B4 steps: drop on another person row changes R, toast with Undo")
def _(g):
    g.card_to_cell("before", "T3", "L2", "S2", fx=0.85)
    g.extra["toast"] = norm_toast(g.toast())


@gesture("drag-other-stage", covers="B4 steps: drag to another stage")
def _(g):
    g.card_to_cell("before", "T6", "L1", "S5")


@gesture("drag-slot-same-cell", covers="B4 steps: drag to another slot in the same cell; A2 row 18")
def _(g):
    g.card_to_cell("before", "T5", "L3", "S3", fx=0.05)
    g.extra["numbers"] = g.numbers("before")


@gesture("blue-line-to-empty-cell", covers="B4 lines: blue handle to an empty cell makes a linked step where it was dropped (JW 19/12 bug)")
def _(g):
    g.handle_to("before", "T1", g.cell("before", "L4", "S1"))
    g.settle(0.6)
    g.extra["editor"] = g.br.js("!!(document.activeElement && document.activeElement.closest && document.activeElement.closest('.card'))")
    g.br.select_all()
    g.type("Branch: check stock")
    g.extra["numbers"] = g.numbers("before")


@gesture("blue-line-card-to-card", covers="B4 lines: blue handle to another card")
def _(g):
    g.handle_to("before", "T1", g.card("before", "T3"))


@gesture("line-self-and-twice-refused", covers="D4: no line to itself, no second line between a pair")
def _(g):
    g.handle_to("before", "T1", g.card("before", "T2"))
    g.extra["twice"] = norm_toast(g.toast())


@gesture("line-via", covers="B4 lines: click a line, set via")
def _(g):
    _click_line(g, "before", "K1")
    g.extra["panel"] = g.br.js("(document.querySelector('#insp .sh')||{}).textContent||''")
    g.fill('#insp [data-f="via"]', "WhatsApp")


def _click_line(g, which, kid):
    sel = '.boardwrap[data-board="%s"] [data-hit="%s"]' % (which, kid)
    pt = g.br.js("""(function(s){var p=document.querySelector(s); if(!p) return null; p.scrollIntoView({block:'center',inline:'center'});
      var L=p.getTotalLength(), m=p.getScreenCTM(), fr=[0.5,0.3,0.7,0.2,0.8,0.4,0.6,0.1,0.9];
      for(var i=0;i<fr.length;i++){var q=p.getPointAtLength(L*fr[i]); var x=m.a*q.x+m.c*q.y+m.e, y=m.b*q.x+m.d*q.y+m.f;
        if(document.elementFromPoint(x,y)===p) return [x,y];} return null;})(%s)""" % json.dumps(sel))
    if not pt:
        raise RuntimeError("no clickable point on line %s" % kid)
    g.br.click(pt[0], pt[1])
    g.settle(0.5)


@gesture("line-remove", covers="B4 lines: remove a line (Delete, and the panel button)")
def _(g):
    _click_line(g, "before", "K2")
    g.key("Delete")
    _click_line(g, "before", "K3")
    g.click('#insp [data-do="unlink"]', scroll=False)


@gesture("teal-lands-in", covers="B4 lines: teal handle to a system row adds lands in (Before)")
def _(g):
    g.handle_to("before", "T3", g.cell("before", "L6", "S2"), teal=True)
    g.extra["boxes"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"before\"] .rbox.today[data-box-step=\"T3\"]:not([data-box-read])').length")


@gesture("teal-alt-reads-from", covers="B4 lines: Alt plus teal handle adds reads from (Q3: no drop menu)")
def _(g):
    g.handle_to("before", "T3", g.cell("before", "L7", "S2"), teal=True, modifiers=1)
    g.extra["read_boxes"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"before\"] .rbox.today[data-box-read][data-box-step=\"T3\"]').length")


@gesture("teal-twice-refused", covers="B4: the same landing twice says so")
def _(g):
    g.handle_to("before", "T1", g.cell("before", "L5", "S1"), teal=True, fy=0.2)
    g.extra["toast"] = norm_toast(g.toast())


@gesture("panel-lands-and-reads", covers="B4 steps: the side panel's tick lists for lands in and reads from")
def _(g):
    g.click(g.card("before", "T3"))
    g.click('#insp [data-lands-in="L5"]', scroll=False)
    g.click('#insp [data-reads-from="L7"]', scroll=False)
    g.click('#insp [data-reads-from="L8"]', scroll=False)
    g.click('#insp [data-reads-from="L8"]', scroll=False)


@gesture("read-first-bookmark", covers="19/12: Read first shows a book and the page name on the card")
def _(g):
    g.click(g.card("before", "T3"))
    g.fill('#insp [data-f="read_first"]', "[[装车清单|Loading list]]")
    g.extra["card"] = g.br.js("(document.querySelector('%s .rfirst')||{}).textContent||''" % g.card("before", "T3"))


@gesture("raci-panel", covers="B4 steps: A one pick, C and I multi pick, done")
def _(g):
    g.click(g.card("before", "T4"))
    g.set_select('#insp [data-f="A"]', "Mei")
    g.click('#insp [data-name-tog="C"][data-name="Tan"]', scroll=False)
    g.click('#insp [data-name-tog="I"][data-name="Mei"]', scroll=False)
    g.click('#insp [data-name-tog="I"][data-name="记账员"]', scroll=False)
    g.fill('#insp [data-f="done"]', "The signed note is in the group")


@gesture("add-person-system-stage", covers="B4 rows: add a person, a system, a stage")
def _(g):
    g.click('#add-capsule [data-add="person"]', scroll=False)
    g.type("Siti")
    g.click('#add-capsule [data-add="system"]', scroll=False)
    g.type("Google Sheet")
    g.click('#add-capsule [data-add="stage"]', scroll=False)
    g.type("Follow up")


@gesture("duplicate-row-refused", covers="B4 refusals: a second row with the same name")
def _(g):
    g.click('#add-capsule [data-add="person"]', scroll=False)
    g.type("mei")
    g.extra["toast"] = norm_toast(g.toast())


@gesture("rename-person-cascades", covers="B3: renaming a person follows into A, C, I on both boards")
def _(g):
    g.dbl(g.lane("before", "L2") + ' [data-edit="lane-name"]')
    g.br.select_all()
    g.type("Mei Ling")


@gesture("rename-pipe-refused", covers="B4 refusals: a | in a name")
def _(g):
    g.dbl(g.lane("before", "L3") + ' [data-edit="lane-name"]')
    g.br.select_all()
    g.type("Raj|Driver")
    g.extra["toast"] = norm_toast(g.toast())


@gesture("rename-stage-and-system", covers="B4 rows: double click a head to rename")
def _(g):
    g.dbl(g.stage("before", "S2") + ' [data-edit="stage-name"]')
    g.br.select_all()
    g.type("备货装车")
    g.dbl(g.lane("before", "L6") + ' [data-edit="lane-name"]')
    g.br.select_all()
    g.type("纸本 · 公司 WhatsApp 群")


@gesture("reorder-lane-and-stage", covers="B4 rows: drag a head to reorder")
def _(g):
    ra, rb = g.both(g.lane("before", "L4"), g.lane("before", "L2"))
    g.drag_to((ra["x"], ra["y"]), (rb["x"], rb["t"] + 4))
    ra, rb = g.both(g.stage("before", "S3"), g.stage("before", "S2"))
    g.drag_to((ra["x"], ra["y"]), (rb["l"] + 8, rb["y"]))


@gesture("resize-stage", covers="B4 rows: drag a stage's edge to widen it")
def _(g):
    r = g.rect('.boardwrap[data-board="before"] [data-grip="S2"]')
    g.drag_to((r["x"], r["y"]), (r["x"] + 120, r["y"]))


@gesture("delete-empty-row", covers="B4 rows: an empty row deletes at once, undoable")
def _(g):
    g.click(g.lane("before", "L8"))
    g.key("Delete")
    g.extra["toast"] = norm_toast(g.toast())


@gesture("delete-row-with-cards", covers="B4 rows: a row that holds cards asks once")
def _(g):
    g.click(g.lane("before", "L4"))
    g.key("Delete")
    g.extra["ask"] = g.br.js("(document.querySelector('.pop b')||{}).textContent||''")
    g.confirm(True)


@gesture("delete-row-with-cards-undo", covers="B4 rows: one undo restores the row, its steps and lines")
def _(g):
    g.click(g.lane("before", "L4"))
    g.key("Delete")
    g.confirm(True)
    g.undo()


@gesture("delete-stage-with-cards", covers="B4 rows: a stage that holds cards asks once")
def _(g):
    g.click(g.stage("before", "S3"))
    g.click('#insp [data-do="remove"]', scroll=False)
    g.extra["ask"] = g.br.js("(document.querySelector('.pop b')||{}).textContent||''")
    g.confirm(True)


@gesture("owner-row-stays", covers="D14: the owner's own row cannot be deleted")
def _(g):
    g.click(g.lane("before", "L1"))
    g.key("Delete")
    g.extra["toast"] = norm_toast(g.toast())


@gesture("delete-step-keys", covers="B4 steps: Delete or Backspace removes a step at once (D6)")
def _(g):
    g.click(g.card("before", "T9"))
    g.key("Delete")
    g.click(g.card("before", "T7"))
    g.key("Backspace")


@gesture("undo-redo-across-delete", covers="B4 board: undo and redo across a delete")
def _(g):
    g.click(g.card("before", "T9"))
    g.key("Delete")
    g.undo()
    g.extra["after_undo"] = g.br.js("!!document.querySelector('%s')" % g.card("before", "T9"))
    g.redo()
    g.extra["after_redo"] = g.br.js("!!document.querySelector('%s')" % g.card("before", "T9"))
    g.undo()


@gesture("title-edit", covers="B4 board: double click the title")
def _(g):
    g.dbl("#t-title")
    g.br.select_all()
    g.type("Filter orders, order to cash")


@gesture("views-and-lens", covers="Look: Before and After, EN and 中文, RACI, the lens; nothing on the board changes")
def _(g):
    x = {}
    g.click('#lang-toggle [data-l="zh"]', scroll=False)
    x["zh_copy"] = g.br.js("document.getElementById('cv-copy').textContent")
    g.click('#lang-toggle [data-l="en"]', scroll=False)
    g.click("#raci-toggle", scroll=False)
    x["pills_hidden"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"before\"] .pill[data-pill]').length === 0 || "
                                "Array.prototype.every.call(document.querySelectorAll('.boardwrap[data-board=\"before\"] .pill[data-pill]'), function(p){return p.getBoundingClientRect().width===0;})")
    g.click("#raci-toggle", scroll=False)
    g.click(g.lane("before", "L3") + ' [data-edit="lane-name"]')
    x["lens"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"before\"] [data-lens]').length > 0")
    g.view("after")
    x["after_steps"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"after\"] .card[data-step]').length")
    x["machine_rows"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"after\"] [data-machine-lane]').length")
    g.extra.update(x)


@gesture("copy-note", covers="B5: Copy with a note to Claude")
def _(g):
    g.click(g.card("before", "T5"))
    g.copy_in(note="About step 5: Raj forgets this half the time")


@gesture("copy-twice", covers="B5: copy twice from one tab without reload; the same copy twice is refused")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.type("First round step")
    g.copy_in(label="first")
    g.dbl_cell("before", "L4", "S2")
    g.type("Second round step")
    g.copy_in(label="second")
    code, out = g.h.S.cli("canvas-in", g.folder, "--file", os.path.join(g.root, "block-2.txt"))
    g.extra["again"] = {"exit": code, "report": norm_report(out, g.folder)}


@gesture("reload-newer-banner", covers="B5: reload into a newer file with changes not copied: the banner, Copy them takes the stale path")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.type("Made before the reload")
    code, out = g.apply([{"op": "set", "id": "T2", "field": "text", "value": "Claude changed this"}])
    g.rewrite()
    g.br.reload(PAGE_READY)
    g.settle(0.6)
    g.extra["banner"] = g.br.js("(document.querySelector('#cv-banner span')||{}).textContent||''")
    g.br.click_el('#cv-banner [data-cvb="copy"]', scroll=False)
    g.settle(0.4)
    g.br.click_el('#cv-dialog [data-cv="copy"]', scroll=False)
    g.br.wait("(document.querySelector('#cv-dialog [data-cv-msg]')||{}).textContent", 8)
    text = g.br.js("document.querySelector('#cv-dialog [data-cv-block]').value")
    g.br.click_el('#cv-dialog [data-cv="close"]', scroll=False)
    g.take(text, "the old changes")
    g.extra["banner_gone"] = g.br.js("!document.getElementById('cv-banner')")


@gesture("restore-after-reload", covers="B5: closing and reopening the same file restores the changes")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.type("Kept across a reload")
    g.br.reload(PAGE_READY)
    g.settle(0.6)
    g.extra["toast"] = norm_toast(g.toast())
    g.extra["pill"] = g.br.js("document.getElementById('cv-pill').textContent")


@gesture("two-tabs", covers="B5: the same file in two tabs, the older tab goes view only")
def _(g):
    cdp, tid = g.br.new_tab(C.file_url(os.path.join(g.folder, "canvas.html")))
    try:
        C.wait_until(lambda: cdp.js("document.readyState === 'complete' && document.body.classList.contains('ready')"), 15, 0.2)
        time.sleep(0.6)
        g.br.cdp.call("Page.bringToFront")
        g.dbl_cell("before", "L4", "S1")
        g.type("From the first tab")
        time.sleep(0.8)
        g.extra["other_tab"] = cdp.js("(document.querySelector('#cv-other span')||{}).textContent||''")
    finally:
        with contextlib.suppress(Exception):
            cdp.call("Page.close")
        cdp.close()
        g.br.keep.discard(tid)
    g.br.cdp.call("Page.bringToFront")


@gesture("locked-refuses", fixture="locked", covers="B7: a locked board refuses every gesture")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.extra["no_draft"] = g.br.js("!document.querySelector('.card.draft')")
    g.card_to_cell("before", "T3", "L2", "S2")
    g.click('#add-capsule [data-add="person"]', scroll=False)
    g.extra["toast_add"] = norm_toast(g.toast())
    g.click(g.card("before", "T9"))
    g.key("Delete")
    g.extra["lockpill"] = g.br.js("(document.querySelector('#insp .lockpill')||{}).textContent||''")
    g.view("after")
    g.dbl_cell("after", "L4", "S6")
    g.type("The After is still open")


@gesture("after-hand-and-class", covers="After: hand, its name, approval class")
def _(g):
    g.view("after")
    g.click(g.card("after", "T13"))
    g.set_select('#insp [data-f="hand"]', "Gate bot")
    g.fill('#insp [data-f="hand_name"]', "Raj")
    g.click('#insp [data-cls="money"]', scroll=False)
    g.click('#insp [data-cls="approve"]', scroll=False)
    g.fill('#insp [data-f="approve_rule"]', "Over RM 5,000")
    g.extra["machine_rows"] = g.br.js("document.querySelectorAll('.boardwrap[data-board=\"after\"] [data-machine-lane]').length")


@gesture("after-records", covers="After: add and rename a record, change its home, creates, changes and reads")
def _(g):
    g.view("after")
    g.click('#add-capsule [data-add="record"]', scroll=False)
    g.type("Receipt")
    g.dbl('.boardwrap[data-board="after"] .rbox[data-record="R2"] [data-edit="record-name"]')
    g.br.select_all()
    g.type("Delivery note")
    g.click('.boardwrap[data-board="after"] .rbox[data-record="R6"]')
    g.set_select('#insp [data-f="born_in"]', "L10")
    g.click(g.card("after", "T13"))
    g.set_select('#insp [data-rec-row="R2"] [data-rec-write]', "changes")
    g.click('#insp [data-rec-row="R4"] [data-rec-read]', scroll=False)


@gesture("after-teal-to-record", covers="After: the teal handle onto a record box writes it")
def _(g):
    g.view("after")
    g.handle_to("after", "T13", '.boardwrap[data-board="after"] .rbox[data-record="R2"]', teal=True)


@gesture("after-drop-on-gate-bot", covers="B4: on the After, a card dropped on a Gate bot row takes that hand")
def _(g):
    g.view("after")
    key = g.br.js("(document.querySelector('.boardwrap[data-board=\"after\"] [data-machine-lane]')||{getAttribute:function(){return null}}).getAttribute('data-machine-lane')")
    g.extra["row"] = key
    ra, rb = g.both(g.card("after", "T13"), '.boardwrap[data-board="after"] [data-cell="%s|S8"]' % key)
    g.drag_to((ra["x"], ra["t"] + 12), (rb["x"], rb["y"]))


@gesture("after-delete-used-record", covers="After: delete a record steps still use asks once; D5")
def _(g):
    g.view("after")
    g.click('.boardwrap[data-board="after"] .rbox[data-record="R2"]')
    g.key("Delete")
    g.extra["ask"] = g.br.js("(document.querySelector('.pop b')||{}).textContent||''")
    g.confirm(True)


@gesture("no-vault-gestures", fixture="no-vault", covers="R5: the gesture list on the no-vault board")
def _(g):
    g.dbl_cell("before", "L4", "S1")
    g.type("No vault step")
    g.handle_to("before", "T3", g.cell("before", "L6", "S2"), teal=True)
    g.view("after")
    g.click(g.card("after", "T13"))
    g.extra["hand_field"] = g.br.js("!!document.querySelector('#insp [data-f=\"hand\"]')")


@gesture("empty-board", fixture="empty", covers="A new sitting (`new`): the empty board says Nothing drawn yet; Claude draws the first rows with apply")
def _(g):
    g.extra["says"] = g.br.js("(document.querySelector('.empty-board')||{}).textContent||''")
    g.click('#add-capsule [data-add="stage"]', scroll=False)
    g.type("Start")
    g.click('#add-capsule [data-add="person"]', scroll=False)
    g.type("Owner")


@gesture("big-board", fixture="big60", covers="60 steps: a step added and a card moved")
def _(g):
    g.dbl_cell("before", "L8", "S1")
    g.type("Extra step")
    g.card_to_cell("before", "T5", "L2", "S1")


@gesture("long-words", fixture="longzh", covers="D21: long words grow the boxes; nothing truncates")
def _(g):
    g.extra["overflow"] = g.br.js("Array.prototype.some.call(document.querySelectorAll('.boardwrap[data-board=\"before\"] .card[data-step] .txt'), function(e){return e.scrollWidth > e.clientWidth + 1;})")
    g.dbl(g.card("before", "T2") + " .txt")
    g.br.select_all()
    g.type("短")


# Gestures named in the plan that the approved page does not have. They cannot be held
# to a golden of the approved version, so they are listed here and in --list, never silently.
NOT_IN_APPROVED = [
    ("line rework switch and reverse", "the approved link panel has Via and Remove only (PLAN B4 promised both)"),
    ("via suggestions", "Via is free text with no suggestion list"),
    ("click a dashed line to remove a touch", "the approved page removes a touch only from the panel's tick lists"),
    ("Ask Claude about this step", "the Copy dialog's note carries it; no button on the step panel"),
    ("reads-from drop menu", "JW 19/12 Q3: Alt plus drag and the tick list only, no menu"),
    ("a card dropped on a system row says why", "the approved Before snaps the card back without a line"),
]


# ------------------------------------------------------------------ P2 parts, P3 look, P4 words

PARTS_CANVAS = [
    ("top bar title", "#top #t-title", True),
    ("Before and After toggle", "#view-toggle", True),
    ("EN and 中文 toggle", "#lang-toggle", True),
    ("RACI toggle", "#raci-toggle", True),
    ("add capsule", "#add-capsule", True),
    ("undo and redo", "#undo-cap", True),
    ("the not copied yet pill", "#cv-pill", True),
    ("Copy for Claude", "#cv-copy", True),
    ("frozen left column", '.boardwrap[data-board="before"] .lane[data-lane="L1"]', True),
    ("right edge fade", "#board-fade", None),
    ("a card's number", '.boardwrap[data-board="before"] .card[data-step="T1"] .num', True),
    ("a card's words", '.boardwrap[data-board="before"] .card[data-step="T1"] .txt', True),
    ("a card's R duty", '.boardwrap[data-board="before"] .card[data-step="T1"] [data-duty="R"]', True),
    ("A pill in its own row", '.boardwrap[data-board="before"] .pill[data-pill="A"][data-pill-step="T1"]', True),
    ("the Read first book mark", '.boardwrap[data-board="before"] .card[data-step="T1"] .rfirst', True),
    ("blue handle", '.boardwrap[data-board="before"] .card[data-step="T1"] .dot:not([data-wdot])', None),
    ("teal handle", '.boardwrap[data-board="before"] .card[data-step="T1"] [data-wdot]', None),
    ("a lands-in box under its own step", '.boardwrap[data-board="before"] .rbox.today[data-box-step="T1"]:not([data-box-read])', True),
    ("each with its own dashed line", '.boardwrap[data-board="before"] [data-link-kind="lands"][data-from="T1"]', True),
    ("hand-off curves", '.boardwrap[data-board="before"] [data-link-kind="handoff"]', True),
    ("side panel", "#side #insp", True),
    ("legend", "#legend", True),
    ("no findings on the canvas", '[data-finding], #findings-box:not([hidden])', False),
    ("no Master Table toggle on the canvas", "#kind-toggle", False),
    ("no counts on the canvas", ".counts", False),
    ("no chat box", "#chat-input, #chat-head", False),
    ("no stand-in button", "#standin-toggle", False),
    ("no session pill", "#listen-pill", False),
    ("no press bar", "#press-bar", False),
]
PARTS_CANVAS_READS = [
    ("one reads-from box per step", '.boardwrap[data-board="before"] .rbox.today[data-box-read][data-box-step="T3"]', True),
    ("its arrow runs into the card", '.boardwrap[data-board="before"] [data-link-kind="read"][data-to="T3"]', True),
]
PARTS_AFTER = [
    ("After cards", '.boardwrap[data-board="after"] .card[data-step="T10"]', True),
    ("machine rows on the After", '.boardwrap[data-board="after"] [data-machine-lane]', True),
    ("record boxes", '.boardwrap[data-board="after"] .rbox[data-record="R1"]', True),
    ("writes lines", '.boardwrap[data-board="after"] [data-link-kind="write"]', True),
]
PARTS_DIALOG = [
    ("Copy dialog", "#cv-dialog", True),
    ("its note field", "#cv-dialog [data-cv-note]", True),
    ("its Copy button", '#cv-dialog [data-cv="copy"]', True),
]
# the filed map (JW 19/12 Q2): the Master Table and the machine counts stay, the findings go
PARTS_FILED = [
    ("Before and After toggle", "#view-toggle", True),
    ("Master Table toggle", "#kind-toggle", True),
    ("the machine counts", "#built-count", True),
    ("landed count", "#landed-count", True),
    ("cards", '.boardwrap[data-board="before"] .card[data-step="T1"]', True),
    ("no findings on the filed map", "[data-finding], #findings-box:not([hidden]), #findings-head", False),
    ("no Copy button", "#cv-copy", False),
    ("no add capsule", "#add-capsule", False),
    ("no chat box", "#chat-input, #chat-head", False),
]

VISIBLE = r"""(function(s){var l=document.querySelectorAll(s); for(var i=0;i<l.length;i++){var e=l[i],r=e.getBoundingClientRect(),cs=getComputedStyle(e);
  if(r.width>0&&r.height>0&&cs.display!=='none'&&cs.visibility!=='hidden'&&!e.closest('[hidden]')) return true;} return false;})(%s)"""
PRESENT = "!!document.querySelector(%s)"

LOOK = ["#top", "#t-title", "#view-toggle", "#cv-copy", "#cv-pill", "#raci-toggle", "#lang-toggle", "#add-capsule", "#side", "#legend",
        '.boardwrap[data-board="before"] .card[data-step="T1"]', '.boardwrap[data-board="before"] .card[data-step="T1"] .txt',
        '.boardwrap[data-board="before"] .card[data-step="T1"] .num', '.boardwrap[data-board="before"] .lane[data-lane="L2"]',
        '.boardwrap[data-board="before"] .shead[data-stage="S1"]', '.boardwrap[data-board="before"] .pill[data-pill="A"][data-pill-step="T1"]',
        '.boardwrap[data-board="before"] .rbox.today[data-box-step="T1"]', '.boardwrap[data-board="before"] .lane[data-lane="L5"]']
LOOK_JS = r"""(function(s){var e=document.querySelector(s); if(!e) return null; var r=e.getBoundingClientRect(), c=getComputedStyle(e);
  return {x:Math.round(r.left),y:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height),bg:c.backgroundColor,fg:c.color,radius:c.borderTopLeftRadius,
  blur:c.backdropFilter||c.webkitBackdropFilter||'',font:c.fontSize,weight:c.fontWeight,border:c.borderTopColor+' '+c.borderTopWidth};})(%s)"""

WORDS_JS = r"""(function(){var out=[]; function add(t){t=(t||'').replace(/\s+/g,' ').trim(); if(t&&out.indexOf(t)<0) out.push(t);}
  document.querySelectorAll('#top button, #top .title, #legend span, #insp label, #insp .sh, #insp .hint, #insp button, #cv-dialog b, #cv-dialog .hint, #cv-dialog button').forEach(function(e){add(e.textContent);});
  document.querySelectorAll('[title]').forEach(function(e){ if(e.closest('#top,#insp,.card')) add(e.getAttribute('title')); });
  document.querySelectorAll('[placeholder]').forEach(function(e){add(e.getAttribute('placeholder'));});
  return out;})()"""


# ------------------------------------------------------------------ the harness

class Harness:
    def __init__(self, args):
        self.args = args
        self.S = Script(args.script, args.page)
        self.tmp = tempfile.mkdtemp(prefix="sop-canvas-")
        self.procs = []
        self.br = None

    def start(self):
        self.br = C.Browser(self.tmp, self.procs, W, H)
        self.br.media(prefers_reduced_motion="reduce", prefers_color_scheme="dark")

    def close(self):
        if self.br:
            self.br.close()
        for p in self.procs:
            with contextlib.suppress(Exception):
                p.kill()
        if not self.args.keep:
            shutil.rmtree(self.tmp, ignore_errors=True)
        else:
            print("kept: %s" % self.tmp)

    # zero console errors, both modes, every fixture; page numbers equal flow_order
    def loads(self):
        for fx in sorted(os.path.splitext(os.path.splitext(f)[0])[0] for f in os.listdir(BOARDS) if f.endswith(".board.json")):
            g = G(self, "load-" + fx, fx)
            n = len(g.board0["boards"]["before"]["steps"])
            errs = self.br.errors()
            cards = self.br.js("document.querySelectorAll('.boardwrap[data-board=\"before\"] .card[data-step]').length")
            check("load %s: canvas mode, zero console errors" % fx, not errs, errs)
            check("load %s: canvas mode draws %d Before cards" % (fx, n), cards == n, cards)
            py = self.S.flow(os.path.join(g.folder, "board.json"))
            for w in ("before", "after"):
                if not g.board0["boards"][w]["steps"]:
                    continue
                g.view(w)
                page = {k: int(v) for k, v in g.numbers(w).items() if str(v).isdigit()}
                check("load %s: the %s's step numbers equal flow_order" % (fx, w), py and page == py[w], (page, py and py[w]))
            filed = os.path.join(g.root, "flow.html")
            code, out = self.S.filed(os.path.join(g.folder, "board.json"), filed)
            if code:
                check("load %s: the filed map is written" % fx, False, out)
                continue
            self.br.goto(C.file_url(filed), PAGE_READY)
            errs = self.br.errors()
            cards = self.br.js("document.querySelectorAll('.boardwrap[data-board=\"before\"] .card[data-step]').length")
            check("load %s: filed map, zero console errors" % fx, not errs, errs)
            check("load %s: filed map draws %d Before cards" % (fx, n), cards == n, cards)
            if fx == "no-vault":
                src = read(os.path.join(g.folder, "canvas.html")) + read(filed)
                words = [w for w in [r"\bData Hub\b", r"\bWatcher\b", r"(?i)\bGate bot\b", r"\bLark\b", r"\bPipe\b"] if re.search(w, src)]
                check("load no-vault: no machine word in canvas.html or the filed map", not words, words)

    def gestures(self, only):
        out = {}
        for name, fx, covers, fn in GESTURES:
            if only and name not in only:
                continue
            t0 = time.time()
            for attempt in (1, 2):
                try:
                    g = G(self, name, fx)
                    fn(g)
                    res = g.result()
                    errs = self.br.errors()
                    if errs:
                        res["console_errors"] = errs
                    out[name] = res
                    break
                except Exception as exc:  # noqa: BLE001
                    out[name] = {"gesture": name, "error": "%s: %s" % (type(exc).__name__, exc)}
                    # headless Chrome now and then drops the page under a drag ("target navigated or closed"):
                    # that is the browser, not the page under test, so the gesture runs once more from a fresh file
                    if attempt == 1 and re.search(r"navigated or closed|timed out", str(exc)):
                        print("  %s: %s; running it again" % (name, exc))
                        try:
                            self.br.js("1")
                        except Exception:  # noqa: BLE001
                            with contextlib.suppress(Exception):
                                self.br.close()
                            self.start()
                        continue
                    break
            print("  ran %s (%.0f s)" % (name, time.time() - t0))
        return out

    def parts(self):
        res = {"canvas": {}, "after": {}, "dialog": {}, "filed": {}, "reads": {}}
        g = G(self, "parts", "example")
        for name, sel, want in PARTS_CANVAS:
            res["canvas"][name] = self.br.js((PRESENT if want is None else VISIBLE) % json.dumps(sel))
        g.view("after")
        for name, sel, want in PARTS_AFTER:
            res["after"][name] = self.br.js(VISIBLE % json.dumps(sel))
        g.view("before")
        self.br.click_el("#cv-copy", scroll=False)
        time.sleep(0.4)
        for name, sel, want in PARTS_DIALOG:
            res["dialog"][name] = self.br.js(VISIBLE % json.dumps(sel))
        self.br.key("Escape")
        g2 = G(self, "parts-reads", "example")
        g2.apply([{"op": "set", "id": "T3", "field": "reads_from", "value": ["L5"]}])
        g2.rewrite()
        g2.open()
        for name, sel, want in PARTS_CANVAS_READS:
            res["reads"][name] = self.br.js(VISIBLE % json.dumps(sel))
        filed = os.path.join(g.root, "flow.html")
        self.S.filed(os.path.join(g.folder, "board.json"), filed)
        self.br.goto(C.file_url(filed), PAGE_READY)
        for name, sel, want in PARTS_FILED:
            res["filed"][name] = self.br.js(VISIBLE % json.dumps(sel))
        expect = {"canvas": {n: (w if w is not None else True) for n, _, w in PARTS_CANVAS},
                  "after": {n: w for n, _, w in PARTS_AFTER}, "dialog": {n: w for n, _, w in PARTS_DIALOG},
                  "reads": {n: w for n, _, w in PARTS_CANVAS_READS}, "filed": {n: w for n, _, w in PARTS_FILED}}
        return res, expect

    def look(self):
        G(self, "look", "example")
        return {s: self.br.js(LOOK_JS % json.dumps(s)) for s in LOOK}

    def words(self):
        out = {}
        g = G(self, "words", "example")
        for lang in ("en", "zh"):
            g.click('#lang-toggle [data-l="%s"]' % lang, scroll=False)
            got = []
            for state in ("board", "step", "lane", "stage", "link", "dialog"):
                if state == "step":
                    g.click(g.card("before", "T3"))
                elif state == "lane":
                    g.click(g.lane("before", "L2"))
                elif state == "stage":
                    g.click(g.stage("before", "S2"))
                elif state == "link":
                    _click_line(g, "before", "K1")
                elif state == "dialog":
                    self.br.click_el("#cv-copy", scroll=False)
                    time.sleep(0.4)
                for w in self.br.js(WORDS_JS) or []:
                    if w not in got:
                        got.append(w)
                if state == "dialog":
                    self.br.key("Escape")
            out[lang] = sorted(got)
        return out

    def sheet(self, dest, ref):
        os.makedirs(dest, exist_ok=True)
        sides = [("this", self.S)] + ([("approved", Script(ref[1], ref[0]))] if ref else [])
        shots = [("canvas-before", "example", None), ("canvas-after", "example", "after"), ("step-panel", "example", "step"),
                 ("copy-dialog", "example", "dialog"), ("no-vault", "no-vault", None), ("filed-before", "example", "filed"),
                 ("filed-after", "example", "filed-after"), ("long-words", "longzh", None)]
        rows = []
        for shot, fx, state in shots:
            cells = []
            for side, S in sides:
                keep = self.S
                self.S = S
                try:
                    g = G(self, "sheet-%s-%s" % (side, shot), fx)
                    if state == "after":
                        g.view("after")
                    elif state == "step":
                        g.click(g.card("before", "T3"))
                    elif state == "dialog":
                        self.br.click_el("#cv-copy", scroll=False)
                        time.sleep(0.4)
                    elif state in ("filed", "filed-after"):
                        f = os.path.join(g.root, "flow.html")
                        S.filed(os.path.join(g.folder, "board.json"), f)
                        self.br.goto(C.file_url(f), PAGE_READY)
                        if state == "filed-after":
                            self.br.click_el('#view-toggle button[data-v="after"]', scroll=False)
                            time.sleep(0.6)
                    png = "%s-%s.png" % (shot, side)
                    self.br.screenshot(os.path.join(dest, png))
                    cells.append('<figure><img src="%s" width="720"><figcaption>%s</figcaption></figure>' % (png, side))
                finally:
                    self.S = keep
            rows.append('<h2>%s</h2><div style="display:flex;gap:12px">%s</div>' % (shot, "".join(cells)))
        with open(os.path.join(dest, "index.html"), "w", encoding="utf-8") as fh:
            fh.write("<!doctype html><meta charset=utf-8><title>SOP canvas contact sheet</title><body style=\"font:14px sans-serif\">"
                     "<h1>SOP canvas: approved and this page, side by side</h1>%s</body>" % "".join(rows))
        print("contact sheet: %s" % os.path.join(dest, "index.html"))


# ------------------------------------------------------------------ goldens and the approval rule

def approved_hashes():
    path = os.path.join(GOLD, "APPROVED.md")
    if not os.path.isfile(path):
        return set()
    return set(re.findall(r"\b[0-9a-f]{64}\b", read(path)))


def changes_hashes():
    path = os.path.join(GOLD, "CHANGES.md")
    return set(re.findall(r"\b[0-9a-f]{64}\b", read(path))) if os.path.isfile(path) else set()


def golden_files():
    out = []
    for dirpath, _, files in os.walk(GOLD):
        for f in files:
            if f.endswith(".json"):
                out.append(os.path.relpath(os.path.join(dirpath, f), GOLD))
    return sorted(out)


def check_approvals():
    ok_hashes, chg = approved_hashes(), changes_hashes()
    files = golden_files()
    check("goldens: there are goldens to compare with", bool(files), GOLD)
    for rel in files:
        h = sha(os.path.join(GOLD, rel))
        if rel.startswith("p4-"):
            check("approval: %s is approved or carries a CHANGES.md line" % rel, h in ok_hashes or h in chg,
                  "a wording golden changed without a line in CHANGES.md (%s)" % h)
        else:
            check("approval: %s" % rel, h in ok_hashes, "a golden changed without an approval line (%s)" % h)


def first_diff(a, b, path="$"):
    if type(a) is not type(b):
        return "%s: %r != %r" % (path, a, b)
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return "%s.%s: only on one side (%r / %r)" % (path, k, a.get(k, "<none>"), b.get(k, "<none>"))
            d = first_diff(a[k], b[k], "%s.%s" % (path, k))
            if d:
                return d
        return None
    if isinstance(a, list):
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_diff(x, y, "%s[%d]" % (path, i))
            if d:
                return d
        return None if len(a) == len(b) else "%s: %d items != %d" % (path, len(a), len(b))
    return None if a == b else "%s: %r != %r" % (path, a, b)


def near(a, b, px=2):
    """P3: numbers within px, everything else equal."""
    if a is None or b is None:
        return a is b
    for k in a:
        if k in ("x", "y", "w", "h"):
            if abs(a[k] - b.get(k, 1e9)) > px:
                return False
        elif a[k] != b.get(k):
            return False
    return True


def main():
    ap = argparse.ArgumentParser(description="the SOP canvas parity harness")
    ap.add_argument("--page", default=DEF_PAGE)
    ap.add_argument("--script", default=DEF_SCRIPT)
    ap.add_argument("--record", action="store_true", help="write the goldens from this page and script (never APPROVED.md)")
    ap.add_argument("--only", default="", help="comma separated gesture names (P1 only)")
    ap.add_argument("--sheet", help="write the P5 contact sheet into this folder")
    ap.add_argument("--ref-page")
    ap.add_argument("--ref-script")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    if hasattr(signal, "SIGUSR1"):
        faulthandler.register(signal.SIGUSR1)   # kill -USR1 <pid> prints where a stuck run is
    if args.list:
        print("Gestures (P1):")
        for name, fx, covers, _ in GESTURES:
            print("  %-30s %-9s %s" % (name, fx, covers))
        print("In the plan, not in the approved page (no golden possible):")
        for n, why in NOT_IN_APPROVED:
            print("  %-40s %s" % (n, why))
        return 0
    for p in (args.page, args.script):
        if not os.path.isfile(p):
            print("FAIL  missing: %s" % p)
            return 1
    if not C.have_chrome():
        print("SKIP  no Chrome at %s; nothing was checked" % C.CHROME)
        return 1
    only = [x for x in args.only.split(",") if x]
    h = Harness(args)
    try:
        h.start()
        if args.sheet:
            h.sheet(args.sheet, (args.ref_page, args.ref_script) if args.ref_page and args.ref_script else None)
            return 0
        if not args.record and not only:
            check_approvals()
        if not only:
            h.loads()
        p1 = h.gestures(only)
        for name, res in p1.items():
            check("P1 %s ran to the end" % name, "error" not in res, res.get("error"))
            check("P1 %s: zero console errors" % name, not res.get("console_errors"), res.get("console_errors"))
        if not only:
            parts, expect = h.parts()
            look = h.look()
            words = h.words()
            for grp in expect:
                for n, want in expect[grp].items():
                    check("P2 %s: %s" % (grp, n), parts[grp].get(n) == want, "found %r, want %r" % (parts[grp].get(n), want))
        if args.record:
            for name, res in p1.items():
                if "error" in res:
                    continue
                dump(os.path.join(GOLD, "p1", name + ".json"), res)
            if not only:
                dump(os.path.join(GOLD, "p2-parts.json"), expect)
                dump(os.path.join(GOLD, "p3-look.json"), look)
                dump(os.path.join(GOLD, "p4-words.json"), words)
            print("\nRecorded. Lines for golden/APPROVED.md (paste them in only with JW's yes):")
            for rel in golden_files():
                print("| %s | %s |" % (rel, sha(os.path.join(GOLD, rel))))
        else:
            for name, res in p1.items():
                gp = os.path.join(GOLD, "p1", name + ".json")
                if not os.path.isfile(gp):
                    check("P1 %s has a golden" % name, False, gp)
                    continue
                gold = load(gp)
                res = json.loads(json.dumps(res, sort_keys=True))
                res.pop("console_errors", None)
                check("P1 %s: same board, Copy block and canvas-in report as approved" % name, res == gold, first_diff(gold, res))
            if not only:
                gl = load(os.path.join(GOLD, "p3-look.json"))
                for s, want in gl.items():
                    check("P3 look %s" % s, near(want, look.get(s)), "approved %r, now %r" % (want, look.get(s)))
                gw = load(os.path.join(GOLD, "p4-words.json"))
                for lang in gw:
                    miss, extra = sorted(set(gw[lang]) - set(words[lang])), sorted(set(words[lang]) - set(gw[lang]))
                    check("P4 words %s" % lang, not miss and not extra, "missing %s; new %s" % (miss[:8], extra[:8]))
    finally:
        h.close()
    bad = [r for r in results if not r[1]]
    print("\n%d checks, %d passed, %d failed" % (len(results), len(results) - len(bad), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
