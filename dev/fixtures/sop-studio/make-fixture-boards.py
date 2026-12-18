#!/usr/bin/env python3
"""
make-fixture-boards.py: writes the board.json fixtures that dev/sop-studio-accept.py
reads. Run by hand when the contract changes; the acceptance script never runs it.

WHAT IT WRITES (all under dev/fixtures/sop-studio/)
    boards/main.board.json      the filter-cartridge trader's 接单到收款 (vault),
                                from dev/fixtures/sop-flow/.../接单到收款.md and its old flow.html
    boards/no-vault.board.json  the same process without a vault, from
                                notes/no-vault/接单到收款.md (also written here) and the
                                no-vault grid of dev/sop-flow-accept.py
    boards/lim.board.json       dev/fixtures/station-6/lim/Order-to-Payment.md and its map
    boards/lim-r2.board.json    dev/fixtures/station-6/lim-r2/Order-to-Payment.md and its map
    rules/<RULE-ID>.trip.json   one board per lint rule of contract section 4 that trips it
    rules/<RULE-ID>.clean.json  its twin, one field apart, that does not

HOW A FILED NOTE BECOMES A BOARD (contract 2, 7, 12.9, 13.1, 13.2, 13.11)
    Ids are global across both boards (a `set` op names no board), so the Before
    takes the first numbers and the After the next ones, except that a person
    keeps one lane id on both boards (13.17 item 4). Lanes, stages and slots
    come from the old map's grid. Links are the note's order, n to n+1, as 13.2
    regenerates them for a filed board. A is stored explicitly (13.1). Records
    keep the note's order. Only-the-owner lines are kept whole in `text` (the
    printed line is `- <text>`, pinned from both fixture notes, 13.1); `step` and
    `why` are read from the line. Person roles come from contract 12.1: Mei and
    记账员 are managers, Tan and Lim the owners, everyone else has no role line.

Standard library only. Plain punctuation in prose.
"""

import copy
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.dirname(os.path.dirname(HERE))
FX = os.path.join(DEV, "fixtures")
MAIN_NOTE = os.path.join(FX, "sop-flow", "vault", "04_Demo-Business-Wing", "03_SOP", "接单到收款.md")
MAIN_MAP = os.path.join(FX, "sop-flow", "vault", "04_Demo-Business-Wing", "03_SOP", "接单到收款", "flow.html")
LIM = os.path.join(FX, "station-6", "lim")
LIM2 = os.path.join(FX, "station-6", "lim-r2")


# ------------------------------------------------------------------ reading a note

def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def tables_after(text, start):
    """Rows of the first pipe table at or after index start."""
    rows, seen = [], False
    for ln in text[start:].split("\n"):
        if ln.startswith("|"):
            seen = True
            rows.append(cells(ln))
        elif seen:
            break
    return rows[2:] if len(rows) >= 2 else []


def section(text, head):
    i = text.find("\n" + head + "\n")
    if i < 0:
        return ""
    j = text.find("\n## ", i + len(head) + 2)
    return text[i + len(head) + 2: j if j >= 0 else len(text)]


def bullets(text, head):
    return [ln[2:] for ln in section(text, head).split("\n") if ln.startswith("- ")]


def parse_note(text):
    n = {}
    n["owner"] = re.search(r"^owner: (.*)$", text, re.M).group(1).strip()
    n["title"] = re.search(r"^# (.*)$", text, re.M).group(1).strip()
    n["trigger"] = re.search(r"^\*\*Trigger\*\*: (.*)$", text, re.M).group(1)
    n["finished"] = re.search(r"^\*\*Finished when\*\*: (.*)$", text, re.M).group(1)
    n["before"] = tables_after(text, text.index("| # | Step |"))
    g = text.find("| Gap today | Noticed only when |")
    n["gaps"] = tables_after(text, g) if g >= 0 else []
    n["after"] = tables_after(text, text.index("| # | Step |", text.index("\n## After\n")))
    df = text.index("\n## Data flow\n")
    n["flow"] = tables_after(text, df)
    n["flow_hand"] = "| Hand |" in text[df: df + 200]
    n["records"] = tables_after(text, text.index("\n## Records\n"))
    n["only"] = bullets(text, "## Only the owner can do")
    n["special"] = bullets(text, "## Special cases")
    n["unresolved"] = bullets(text, "## Known unresolved")
    return n


# ------------------------------------------------------------------ reading an old map's grid

def parse_map(html):
    """{board: {"stages": [names], "lanes": [(name, sys)], "steps": {n: (lane, col, slot, system)}}}"""
    out = {}
    for which in ("before", "after"):
        a = html.index('data-map="%s"' % which)
        g0 = html.index('<div class="grid"', a)
        g1 = html.index("</div></div></div></div>", g0)
        out[which] = parse_grid(html[g0:g1])
    return out


def parse_grid(grid):
    heads = re.findall(r'<div class="head">([^<]*)</div>', grid)
    stages = [h for h in heads if h]
    lanes, steps = [], {}
    lane, col, slot = None, -1, 0
    for m in re.finditer(r'<div class="(lane(?: sys)?|cell(?: sys)?|step|band)"([^>]*)>([^<]*)', grid):
        kind, attrs, txt = m.group(1), m.group(2), m.group(3)
        if kind.startswith("lane"):
            lane = txt.strip()
            lanes.append((lane, kind == "lane sys"))
            col = -1
        elif kind.startswith("cell"):
            col += 1
            slot = 0
        elif kind == "step":
            n = int(re.search(r'data-step="(\d+)"', attrs).group(1))
            sysm = re.search(r'data-system="([^"]*)"', attrs)
            steps[n] = (lane, col, slot, sysm.group(1) if sysm else None)
            slot += 1
    return {"stages": stages, "lanes": lanes, "steps": steps}


# ------------------------------------------------------------------ the board

class Ids:
    def __init__(self):
        self.hi = {"L": 0, "S": 0, "T": 0, "K": 0, "R": 0, "G": 0}

    def new(self, k):
        self.hi[k] += 1
        return "%s%d" % (k, self.hi[k])


def empty(v):
    return "" if v in ("", None) else v


def step_obj(sid, lane, stage, row, before, system=None):
    s = {"id": sid, "lane": lane, "stage": stage, "text": row[1], "A": row[3], "C": row[4], "I": row[5],
         "done": row[6], "read_first": row[7]}
    if before and system is not None:
        s["system"] = system
    s.update({"hand": "-", "hand_name": "", "batch": "", "writes": [], "reads": [], "class": [],
              "approve_rule": "", "menu_action": ""})
    return s


WRITE_RE = re.compile(r"^(creates|changes) (.+?)(?: \(([^()]+)\))?(?: in (.+))?$")
READ_RE = re.compile(r"^(.+?)(?: \[([^\]]+)\])?$")


def parse_hand(h):
    if h in ("-", "Session", "Gate bot"):
        return h, "", ""
    m = re.match(r"^Gate bot @ (.+)$", h)
    if m:
        return "Gate bot", m.group(1), ""
    m = re.match(r"^Watcher @ (.+?)(?: · batch: (.+))?$", h)
    if m:
        return "Watcher", m.group(1), m.group(2) or ""
    raise ValueError(h)


def build(note_text, map_html, roles, born_places, mode, process, extra_after_sys=()):
    """born_places: {Born in text: (lane name, sys, it_page)}"""
    n = parse_note(note_text)
    grid = parse_map(map_html)
    ids = Ids()
    boards = {}
    lane_ids = {}
    for which in ("before", "after"):
        g = grid[which]
        lanes, order_l, by_name = [], [], {}
        for name, is_sys in g["lanes"]:
            if which == "after" and is_sys:
                continue            # After system lanes come from Records below
            # 13.17 item 4: a person keeps one lane id on both boards
            lid = lane_ids["before"][name] if (which == "after" and not is_sys and name in lane_ids.get("before", {})) else ids.new("L")
            if is_sys:
                lanes.append({"id": lid, "name": name, "kind": "system", "sys": "today"})
            else:
                lanes.append({"id": lid, "name": name, "kind": "person", "role": roles.get(name, "") if mode == "vault" else ""})
                by_name[name] = lid
            order_l.append(lid)
        if which == "after":
            if mode == "vault":
                lid = ids.new("L")
                lanes.append({"id": lid, "name": "Data Hub", "kind": "system", "sys": "data-hub"})
                order_l.append(lid)
                by_name["@Data Hub"] = lid
            for born in [r[1] for r in n["records"]] + list(extra_after_sys):
                if born == "Data Hub" or ("@" + born) in by_name:
                    continue
                lname, sysk, page = born_places[born]
                lid = ids.new("L")
                ln = {"id": lid, "name": lname, "kind": "system", "sys": sysk}
                if page:
                    ln["it_page"] = page
                lanes.append(ln)
                order_l.append(lid)
                by_name["@" + born] = lid
        stages = []
        for s in g["stages"]:
            stages.append({"id": ids.new("S"), "name": s})
        boards[which] = {"lanes": lanes, "stages": stages, "steps": [], "links": [],
                         "layout": {"order": {"lanes": order_l, "stages": [s["id"] for s in stages]}, "slot": {}}}
        lane_ids[which] = by_name
    records = []
    rec_ids = {}
    for row in n["records"]:
        rid = ids.new("R")
        born = row[1]
        route = row[2] if len(row) > 2 else "none"
        records.append({"id": rid, "name": row[0], "born_in": lane_ids["after"]["@" + born],
                        "route": route, "platform": "", "unverified": False})
        rec_ids[row[0]] = rid
    flow = {int(r[0]): r for r in n["flow"]}
    step_ids = {}
    for which, rows in (("before", n["before"]), ("after", n["after"])):
        g, b = grid[which], boards[which]
        for row in rows:
            num = int(row[0])
            lane_name, col, slot, system = g["steps"][num]
            assert lane_name == row[2], (which, num, lane_name, row[2])
            sid = ids.new("T")
            step_ids[(which, num)] = sid
            st = step_obj(sid, lane_ids[which][row[2]], b["stages"][col]["id"], row, which == "before", system)
            if which == "after" and num in flow:
                fr = flow[num]
                if n["flow_hand"]:
                    st["hand"], st["hand_name"], st["batch"] = parse_hand(fr[1])
                    w, r_, c = fr[2], fr[3], fr[4]
                else:
                    w, r_, c = fr[1], fr[2], fr[3]
                for part in ([] if w == "-" else w.split(", ")):
                    m = WRITE_RE.match(part)
                    st["writes"].append({"record": rec_ids[m.group(2)], "verb": m.group(1),
                                         "field": empty(m.group(3)), "in": empty(m.group(4))})
                for part in ([] if r_ == "-" else r_.split(", ")):
                    m = READ_RE.match(part)
                    st["reads"].append({"record": rec_ids[m.group(1)], "view": empty(m.group(2)), "lane": ""})
                st["class"] = [] if c == "-" else c.split("+")
            b["steps"].append(st)
            b["layout"]["slot"][sid] = slot
        nums = [int(r[0]) for r in rows]
        for a_, z in zip(nums, nums[1:]):
            b["links"].append({"id": ids.new("K"), "from": step_ids[(which, a_)], "to": step_ids[(which, z)],
                               "via": "", "kind": "handoff"})
    gaps = [{"id": ids.new("G"), "what": g[0], "noticed": g[1]} for g in n["gaps"]]
    only = []
    for line in n["only"]:
        # 13.19 item 2: "After step N" is the After; a bare "Step N" is the Before
        m = re.search(r"After step (\d+)", line)
        which = "after" if m else "before"
        m = m or re.match(r"Step (\d+)", line)
        why = re.search(r"\((authority|skill|access)\)", line).group(1)
        only.append({"step": step_ids[(which, int(m.group(1)))], "why": why, "text": line})
    owner_lane = lane_ids["before"][n["owner"]]
    return {
        "schema": 1, "rev": 0,
        "meta": {"process": process, "title": n["title"], "trigger": n["trigger"], "finished_when": n["finished"],
                 "mode": mode, "owner_lane": owner_lane, "stage": 7, "locked": {"before": True, "after": True}},
        "boards": boards, "records": records, "gaps": gaps, "special_cases": n["special"],
        "only_owner": only, "unresolved": n["unresolved"], "hi": dict(ids.hi)}


# ------------------------------------------------------------------ the no-vault note and grid (from dev/sop-flow-accept.py section 4)

NV_AFTER = [
    ("1", None),
    ("2", "| 2 | 排明天的送货: 在每张订单旁写上送货日期, 把明天要送的单截图发到公司群 | Mei | Tan | - | Raj | 公司群里有明天的送货单截图 | [[送货路线]] |"),
    ("3", "| 3 | 看公司群里明天要送的单, 照单捡货装车 | Raj | Tan | - | - | 车上的货跟今天的单对得上 | - |"),
    ("4", None), ("5", None),
    ("6", "| 6 | 照订单和签收, 在会计软件开 invoice | Mei | Tan | - | Tan | 会计软件里有这张 invoice | - |"),
    ("7", None), ("8", None), ("9", None)]

NV_SENTENCE = ("The step table above is the Before: how the work is done today, and what staff follow until something lands. "
               "The After below is the decided new way; the two tables after it belong to its steps and say where each record lives "
               "and which steps touch money or leave the company. The day people really work the new way, the matching Before step "
               "is rewritten to read exactly as its After step.\n\n")

NV_TAIL = """## Data flow

| Step | Writes | Reads | Class |
|---|---|---|---|
| 1 | creates Order | - | - |
| 2 | changes Order (送货日期) | - | - |
| 3 | - | Order | - |
| 5 | creates Delivery | - | - |
| 6 | creates Invoice | Order, Delivery | money |
| 7 | - | Invoice | outward |
| 8 | creates Payment | Bank transaction | - |
| 9 | - | Invoice, Payment | outward |

## Records

| Record | Born in |
|---|---|
| Order | Excel 订单簿 |
| Delivery | 公司 WhatsApp 群 |
| Invoice | 会计软件 |
| Payment | 会计软件 |
| Bank transaction | 网上银行 |

"""

NV_GRID = """<div class="grid">
  <div class="head"></div><div class="head">接单</div><div class="head">备货</div><div class="head">送货</div><div class="head">开票</div><div class="head">收款</div>
  <div class="lane">Tan<span>老板</span></div><div class="cell"></div><div class="cell"></div><div class="cell"></div><div class="cell"></div><div class="cell"></div>
  <div class="lane">Mei<span>行政</span></div>
  <div class="cell"><div class="step" id="s1" data-step="1">x</div></div>
  <div class="cell"><div class="step" id="s2" data-step="2">x</div></div>
  <div class="cell"></div>
  <div class="cell"><div class="step" id="s6" data-step="6">x</div><div class="step" id="s7" data-step="7">x</div></div>
  <div class="cell"><div class="step" id="s9" data-step="9">x</div></div>
  <div class="lane">Raj<span>司机</span></div>
  <div class="cell"></div>
  <div class="cell"><div class="step" id="s3" data-step="3">x</div></div>
  <div class="cell"><div class="step" id="s4" data-step="4">x</div><div class="step" id="s5" data-step="5">x</div></div>
  <div class="cell"></div><div class="cell"></div>
  <div class="lane">记账员<span>外包, 每周五来</span></div><div class="cell"></div><div class="cell"></div><div class="cell"></div><div class="cell"></div>
  <div class="cell"><div class="step" id="s8" data-step="8">x</div></div>
</div>"""


def no_vault_note(main_text):
    base = main_text
    before_rows = {m.group(1): m.group(0) for m in re.finditer(r"^\| (\d) \| .*$", base[:base.index("\n## After\n")], re.M)}
    nv_after = "\n".join(row or before_rows[k] for k, row in NV_AFTER)
    nv = (base[:base.index("The step table above is the Before")] + NV_SENTENCE
          + "## After\n\n| # | Step | R | A | C | I | Done looks like | Read first |\n|---|---|---|---|---|---|---|---|\n" + nv_after + "\n\n"
          + NV_TAIL + base[base.index("## Only the owner can do"):])
    nv = nv.replace("会计软件的 API key 开在谁的帐号下还没定 (只有 Tan 的帐号开得出)。", "Mei 开 invoice 要 Tan 在会计软件给她开单权限, 还没开。")
    nv = nv.replace("lane: deliver\n", "lane:\n")
    return nv


def no_vault_map(main_html):
    a0 = main_html.index('<div class="boardwrap" data-map="after"')
    g0 = main_html.index('<div class="grid"', a0)
    g1 = main_html.index("</div></div></div></div>", g0)
    return main_html[:g0] + NV_GRID + main_html[g1:]


# ------------------------------------------------------------------ the rule fixtures (contract section 4 as amended)

def base_board(mode="vault"):
    """Two plain steps on each board, the After word for word the Before, no records.
    It trips nothing; every rule fixture is a copy of it changed in one place."""
    v = mode == "vault"
    role = (lambda r: r) if v else (lambda r: "")
    b = {
        "schema": 1, "rev": 0,
        "meta": {"process": "Order-Desk", "title": "订单当天排好送货", "trigger": "客户在订单群发来型号和数量",
                 "finished_when": "订单簿那一行有送货日期", "mode": mode, "owner_lane": "L1", "stage": 5,
                 "locked": {"before": True, "after": False}},
        "boards": {
            "before": {
                "lanes": [
                    {"id": "L1", "name": "Tan", "kind": "person", "role": role("owner")},
                    {"id": "L2", "name": "Mei", "kind": "person", "role": role("manager")},
                    {"id": "L3", "name": "Ali", "kind": "person", "role": role("staff")},
                    {"id": "L4", "name": "Raj", "kind": "person", "role": role("manager")},
                    {"id": "L5", "name": "Excel 订单簿", "kind": "system", "sys": "today"}],
                "stages": [{"id": "S1", "name": "接单"}, {"id": "S2", "name": "送货"}],
                "steps": [],
                "links": [{"id": "K1", "from": "T1", "to": "T2", "via": "公司群", "kind": "handoff"}],
                "layout": {"order": {"lanes": ["L1", "L2", "L3", "L4", "L5"], "stages": ["S1", "S2"]},
                           "slot": {"T1": 0, "T2": 0}}},
            "after": {
                "lanes": [
                    {"id": "L1", "name": "Tan", "kind": "person", "role": role("owner")},
                    {"id": "L2", "name": "Mei", "kind": "person", "role": role("manager")},
                    {"id": "L3", "name": "Ali", "kind": "person", "role": role("staff")},
                    {"id": "L4", "name": "Raj", "kind": "person", "role": role("manager")}]
                + ([{"id": "L6", "name": "Data Hub", "kind": "system", "sys": "data-hub"}] if v else []),
                "stages": [{"id": "S3", "name": "接单"}, {"id": "S4", "name": "送货"}],
                "steps": [],
                "links": [{"id": "K2", "from": "T3", "to": "T4", "via": "Lark 群" if v else "公司群", "kind": "handoff"}],
                "layout": {"order": {"lanes": ["L1", "L2", "L3", "L4"] + (["L6"] if v else []), "stages": ["S3", "S4"]},
                           "slot": {"T3": 0, "T4": 0}}}},
        "records": [], "gaps": [], "special_cases": [], "only_owner": [], "unresolved": [],
        "hi": {"L": 6 if v else 5, "S": 4, "T": 4, "K": 2, "R": 0, "G": 0}}
    t1 = ["", "把型号和数量打进 Excel 订单簿", "Mei", "Tan", "-", "-", "订单簿多一行: 客户、型号、数量", "-"]
    t2 = ["", "看订单簿, 排明天的送货日期", "Tan", "Tan", "-", "Mei", "订单簿那一行有送货日期", "-"]
    b["boards"]["before"]["steps"] = [step_obj("T1", "L2", "S1", t1, True, "Excel 订单簿"),
                                      step_obj("T2", "L1", "S2", t2, True, "Excel 订单簿")]
    b["boards"]["after"]["steps"] = [step_obj("T3", "L2", "S3", t1, False), step_obj("T4", "L1", "S4", t2, False)]
    return b


def st(b, sid):
    for w in ("before", "after"):
        for s in b["boards"][w]["steps"]:
            if s["id"] == sid:
                return s
    raise KeyError(sid)


def set_lane(b, lid, **kw):
    """A person lane sits on both boards under one id (13.17 item 4): change every copy."""
    hit = False
    for w in ("before", "after"):
        for x in b["boards"][w]["lanes"]:
            if x["id"] == lid:
                x.update(kw)
                hit = True
    if not hit:
        raise KeyError(lid)


def outside(b, name="会计软件"):
    """The After's outside lane for 会计软件, added on first use (the base has none, so PLAT-UNVERIFIED stays out of it)."""
    for x in b["boards"]["after"]["lanes"]:
        if x.get("sys") == "outside":
            return x["id"]
    return add_lane(b, "after", name, "system", sys="outside")


def add_record(b, name, born, route, platform=""):
    b["hi"]["R"] += 1
    rid = "R%d" % b["hi"]["R"]
    b["records"].append({"id": rid, "name": name, "born_in": born, "route": route, "platform": platform, "unverified": False})
    return rid


def add_step(b, which, lane_id, stage, text, r_name, slot):
    b["hi"]["T"] += 1
    sid = "T%d" % b["hi"]["T"]
    row = ["", text, r_name, "Tan", "-", "-", "看得到结果", "-"]
    b["boards"][which]["steps"].append(step_obj(sid, lane_id, stage, row, which == "before", "Excel 订单簿" if which == "before" else None))
    b["boards"][which]["layout"]["slot"][sid] = slot
    return sid


def add_link(b, which, a, z, via="Lark 群"):
    b["hi"]["K"] += 1
    kid = "K%d" % b["hi"]["K"]
    b["boards"][which]["links"].append({"id": kid, "from": a, "to": z, "via": via, "kind": "handoff"})
    return kid


def add_lane(b, which, name, kind, **kw):
    b["hi"]["L"] += 1
    lid = "L%d" % b["hi"]["L"]
    ln = {"id": lid, "name": name, "kind": kind}
    ln.update(kw)
    b["boards"][which]["lanes"].append(ln)
    b["boards"][which]["layout"]["order"]["lanes"].append(lid)
    return lid


def set_move(b, sid, lane_id):
    st(b, sid)["lane"] = lane_id


WHATSAPP = "@WHATSAPP@"          # replaced at run time by the platforms.json entry whose aliases hold WhatsApp
CHECKED = "@CHECKED@"
RELAY = "@RELAY@"                # replaced at run time by a step text built from LINK-RELAY's own `words` in rules.json (13.17 item 7)            # replaced at run time by the name of a `checked` entry that is not generic


def rule_pairs():
    """{rule id: (trip, clean)}. Each pair is one field apart, said in the comment."""
    P = {}

    def pair(rid, fn_trip, fn_clean, mode="vault"):
        t, c = base_board(mode), base_board(mode)
        fn_trip(t)
        fn_clean(c)
        P[rid] = (t, c)

    def with_invoice(b, **kw):
        return add_record(b, kw.get("name", "Invoice"), kw.get("born") or outside(b), kw.get("route", "api"), kw.get("platform", ""))

    # REC-TWO-HOMES: a second record named Order born in 会计软件 (clean: named Invoice)
    def two_homes(b, name):
        r1 = add_record(b, "Order", "L6", "-")
        r2 = add_record(b, name, outside(b), "api")
        st(b, "T3")["writes"] = [{"record": r1, "verb": "creates", "field": "", "in": ""}]
        st(b, "T4")["writes"] = [{"record": r2, "verb": "creates", "field": "", "in": ""}]
    pair("REC-TWO-HOMES", lambda b: two_homes(b, "Order"), lambda b: two_homes(b, "Invoice"))

    # REC-NO-BIRTH: step reads through 会计软件's lane but nothing is born there (clean: Invoice born there)
    def no_birth(b, born_there):
        r1 = add_record(b, "Order", "L6", "-")
        st(b, "T3")["writes"] = [{"record": r1, "verb": "creates", "field": "", "in": ""}]
        if born_there:
            r2 = with_invoice(b)
            st(b, "T4")["reads"] = [{"record": r2, "view": "", "lane": outside(b)}]
        else:
            st(b, "T4")["reads"] = [{"record": r1, "view": "", "lane": outside(b)}]
    pair("REC-NO-BIRTH", lambda b: no_birth(b, False), lambda b: no_birth(b, True))

    # REC-MIRROR-WRITTEN: Invoice is born in 会计软件 but written `in 网上银行` (clean: `in` empty)
    def mirror(b, where):
        r2 = with_invoice(b)
        st(b, "T4")["writes"] = [{"record": r2, "verb": "creates", "field": "", "in": where}]
    pair("REC-MIRROR-WRITTEN", lambda b: mirror(b, "网上银行"), lambda b: mirror(b, ""))

    # REC-NOWHERE: Before step 1 lands nowhere written down (clean: Excel 订单簿)
    pair("REC-NOWHERE", lambda b: st(b, "T1").update(system="nowhere written down"), lambda b: None)

    # ROUTE-UNKNOWN: Invoice's route unknown (clean: api)
    def route(b, r):
        r2 = with_invoice(b, route=r)
        st(b, "T4")["writes"] = [{"record": r2, "verb": "creates", "field": "", "in": ""}]
    pair("ROUTE-UNKNOWN", lambda b: route(b, "unknown"), lambda b: route(b, "api"))

    # ROUTE-HOME-MISMATCH (13.30 W3 g): Order born in the Data Hub with route api (clean: route -).
    # The other side (born outside with route -) is checked in the acceptance script on ROUTE-UNKNOWN's clean twin.
    def hub_route(b, r):
        r1 = add_record(b, "Order", "L6", r)
        st(b, "T3")["writes"] = [{"record": r1, "verb": "creates", "field": "", "in": ""}]
    pair("ROUTE-HOME-MISMATCH", lambda b: hub_route(b, "api"), lambda b: hub_route(b, "-"))

    # HAND-SESSION-STAFF: Session on Mei's lane, a manager (clean: on Tan's, the owner)
    pair("HAND-SESSION-STAFF", lambda b: st(b, "T3").update(hand="Session"), lambda b: st(b, "T4").update(hand="Session"))

    # HAND-GATE-OWNER: Gate bot on Tan's lane (clean: on Mei's)
    pair("HAND-GATE-OWNER", lambda b: st(b, "T4").update(hand="Gate bot"), lambda b: st(b, "T3").update(hand="Gate bot"))

    # HAND-GATE-CHAT: a Gate bot step whose words keep Mei on WhatsApp (clean: the words name the Gate bot)
    pair("HAND-GATE-CHAT",
         lambda b: st(b, "T3").update(hand="Gate bot", text="在 WhatsApp 群跟客户确认型号和数量"),
         lambda b: st(b, "T3").update(hand="Gate bot", text="在 WhatsApp 群跟客户确认型号和数量, 再跟 Gate bot 说"))

    # GATE-EXT-NO-APPROVER: Gate bot writes Invoice into 会计软件, A is Raj, a manager like R (clean: A is Tan)
    def gate_ext(b, a, menu):
        r2 = with_invoice(b)
        s = st(b, "T3")
        s.update(hand="Gate bot", A=a, menu_action=menu)
        s["writes"] = [{"record": r2, "verb": "creates", "field": "", "in": ""}]
    pair("GATE-EXT-NO-APPROVER", lambda b: gate_ext(b, "Raj", "accounting.create-invoice"), lambda b: gate_ext(b, "Tan", "accounting.create-invoice"))

    # GATE-EXT-NOT-ON-MENU: the same write with no menu action (clean: a menu action named)
    pair("GATE-EXT-NOT-ON-MENU", lambda b: gate_ext(b, "Tan", ""), lambda b: gate_ext(b, "Tan", "accounting.create-invoice"))

    # HAND-WATCHER-CHANGES: a Watcher that changes Order (送货日期) (clean: creates Order)
    def watcher(b, verb, field):
        r1 = add_record(b, "Order", "L6", "-")
        st(b, "T3").update(hand="Watcher", hand_name="订单群", batch="每天两次")
        st(b, "T3")["writes"] = [{"record": r1, "verb": verb, "field": field, "in": ""}]
    pair("HAND-WATCHER-CHANGES", lambda b: watcher(b, "changes", "送货日期"), lambda b: watcher(b, "creates", ""))

    # WATCHER-CREATES-OUTSIDE: the Watcher creates Invoice, born in 会计软件 (clean: creates Order, born in the Data Hub)
    def w_outside(b, outside_rec):
        st(b, "T3").update(hand="Watcher", hand_name="订单群", batch="每天两次")
        rid = with_invoice(b) if outside_rec else add_record(b, "Order", "L6", "-")
        if outside_rec:
            add_record(b, "Order", "L6", "-")
        else:
            with_invoice(b)
        st(b, "T3")["writes"] = [{"record": rid, "verb": "creates", "field": "", "in": ""}]
    pair("WATCHER-CREATES-OUTSIDE", lambda b: w_outside(b, True), lambda b: w_outside(b, False))

    # CONFIRM-STAFF: the Watcher's R, Mei, has role staff (clean: manager)
    def confirm(b, role):
        watcher(b, "creates", "")
        set_lane(b, "L2", role=role)
    pair("CONFIRM-STAFF", lambda b: confirm(b, "staff"), lambda b: confirm(b, "manager"))

    # APPROVE-SELF: a Gate bot step with class approve, A = R = Mei, not the owner (clean: A is Tan)
    def approve_self(b, a):
        st(b, "T3").update(hand="Gate bot", A=a, approve_rule="一天超过十单")
        st(b, "T3")["class"] = ["approve"]
    pair("APPROVE-SELF", lambda b: approve_self(b, "Mei"), lambda b: approve_self(b, "Tan"))

    # APPROVE-SELF-BY-HAND: by hand, class money, A = R = Mei (clean: A is Tan)
    def by_hand(b, a):
        st(b, "T3").update(A=a)
        st(b, "T3")["class"] = ["money"]
    pair("APPROVE-SELF-BY-HAND", lambda b: by_hand(b, "Mei"), lambda b: by_hand(b, "Tan"))

    # APPROVE-STAFF: class money, A is Ali, staff (clean: A is Tan)
    pair("APPROVE-STAFF", lambda b: by_hand(b, "Ali"), lambda b: by_hand(b, "Tan"))

    # SPEAKER-NONE: Mei's Watcher hands to a Gate bot step on Raj's lane (clean: the Gate bot step on Mei's lane)
    def speaker(b, lane_id):
        watcher(b, "creates", "")
        r1 = st(b, "T3")["writes"][0]["record"]
        st(b, "T4").update(hand="Gate bot", lane=lane_id, A="Tan")
        st(b, "T4")["reads"] = [{"record": r1, "view": "", "lane": ""}]
    pair("SPEAKER-NONE", lambda b: speaker(b, "L4"), lambda b: speaker(b, "L2"))

    # LINK-NO-VIA: the After hand-off from Mei to Tan has no Via (clean: Lark 群)
    pair("LINK-NO-VIA", lambda b: b["boards"]["after"]["links"][0].update(via=""), lambda b: None)

    # LINK-DEAD-END and LINK-ORPHAN: a third After step on Tan's lane
    def third(b, links):
        t5 = add_step(b, "after", "L1", "S4", "把送货单交给 Raj", "Tan", 1)
        b["boards"]["after"]["links"] = []
        for a, z in links:
            add_link(b, "after", a.replace("T5", t5), z.replace("T5", t5), via="Lark 群")
    pair("LINK-DEAD-END", lambda b: third(b, [("T3", "T4"), ("T3", "T5")]), lambda b: third(b, [("T3", "T4"), ("T4", "T5")]))
    pair("LINK-ORPHAN", lambda b: third(b, [("T3", "T5"), ("T4", "T5")]), lambda b: third(b, [("T3", "T4"), ("T4", "T5")]))

    # LINK-CYCLE (v5.6.0): Mei and Tan hand off to each other in a loop on the Before (clean: the line back is marked rework)
    def cycle(b, kind):
        k = add_link(b, "before", "T2", "T1", via="当面")
        next(x for x in b["boards"]["before"]["links"] if x["id"] == k)["kind"] = kind
    pair("LINK-CYCLE", lambda b: cycle(b, "handoff"), lambda b: cycle(b, "rework"))

    # LINK-RELAY: a Before step on Raj's lane that only passes Mei's message on (clean: it checks the order)
    def relay(b, text):
        t = add_step(b, "before", "L4", "S1", text, "Raj", 0)
        b["boards"]["before"]["links"] = []
        add_link(b, "before", "T1", t, via="公司群")
        add_link(b, "before", t, "T2", via="公司群")
    pair("LINK-RELAY", lambda b: relay(b, RELAY), lambda b: relay(b, "核对订单的型号, 写上送货日期"))

    # LOAD-CARDS: a Watcher with a batch the linter can count (clean: the same step by hand)
    def plain_order(b):
        r1 = add_record(b, "Order", "L6", "-")
        st(b, "T3")["writes"] = [{"record": r1, "verb": "creates", "field": "", "in": ""}]
    pair("LOAD-CARDS", lambda b: watcher(b, "creates", ""), plain_order)

    # LOAD-ONLY-OWNER: one step only the owner can do (clean: none)
    pair("LOAD-ONLY-OWNER",
         lambda b: b["only_owner"].append({"step": "T2", "why": "authority", "text": "Step 2, 排送货 (authority): 只有 Tan 能定送货日期。"}),
         lambda b: None)

    # LOAD-BOTTLENECK: Tan's lane receives hand-offs from Mei, Ali and Raj (clean: from Mei only)
    def fan_in(b, extra):
        t5 = add_step(b, "after", "L3", "S3", "把客户的电话记下来", "Ali", 0)
        t6 = add_step(b, "after", "L4", "S3", "确认仓库有货", "Raj", 0)
        b["boards"]["after"]["links"] = []
        add_link(b, "after", t5, t6)
        add_link(b, "after", t6, "T3")
        add_link(b, "after", "T3", "T4")
        if extra:
            add_link(b, "after", t5, "T4")
            add_link(b, "after", t6, "T4")
    pair("LOAD-BOTTLENECK", lambda b: fan_in(b, True), lambda b: fan_in(b, False))

    # PLAT-NEVER: a Gate bot writes a record born in Excel 订单簿, whose entry says write never (clean: by hand).
    # The menu action is named on both twins, so GATE-EXT-NOT-ON-MENU stays out of it.
    # Not WhatsApp any more: with a vault a chat is never a record's home (13.31, BORN-IN-CHANNEL), so a record
    # born in a channel lane would trip that floor on both twins.
    def plat_never(b, hand):
        xl = add_lane(b, "after", "Excel 订单簿", "system", sys="outside")
        r3 = add_record(b, "Order line", xl, "none")
        st(b, "T3").update(hand=hand, text="让 Gate bot 把订单打进 Excel 订单簿", menu_action="spreadsheet.add-row")
        st(b, "T3")["writes"] = [{"record": r3, "verb": "creates", "field": "", "in": ""}]
    pair("PLAT-NEVER", lambda b: plat_never(b, "Gate bot"), lambda b: plat_never(b, "-"))

    # BORN-IN-CHANNEL (13.31): Order born in the WhatsApp channel lane, route none (clean: born in the Data Hub,
    # route -). The channel lane is on both twins: the clean Order is copied in from it.
    def born_channel(b, in_chat):
        wa = add_lane(b, "after", "WhatsApp 订单群", "system", sys="channel")
        r1 = add_record(b, "Order", wa if in_chat else "L6", "none" if in_chat else "-")
        st(b, "T3")["writes"] = [{"record": r1, "verb": "creates", "field": "", "in": ""}]
    pair("BORN-IN-CHANNEL", lambda b: born_channel(b, True), lambda b: born_channel(b, False))

    # PLAT-UNVERIFIED: Invoice's software is not in platforms.json (clean: a checked entry, route none, 13.29:
    # only generic entries are checked until R4, so a route-api record on it would trip PLAT-NEVER instead)
    def plat_unv(b, soft, route="api"):
        set_lane(b, outside(b), name=soft)
        r2 = with_invoice(b, platform=soft, route=route)
        st(b, "T4")["writes"] = [{"record": r2, "verb": "creates", "field": "", "in": ""}]
    pair("PLAT-UNVERIFIED", lambda b: plat_unv(b, "Zz Unknown Books"), lambda b: plat_unv(b, CHECKED, "none"))

    # CHANGE-COUNT: After step 1 reads differently from every Before step (clean: word for word)
    pair("CHANGE-COUNT", lambda b: st(b, "T3").update(text="看订单群 watcher 起草的订单卡, 对了就按确认"), lambda b: None)

    # NOVAULT-MACHINE-WORD: a Watcher hand without a vault (clean: by hand)
    pair("NOVAULT-MACHINE-WORD", lambda b: st(b, "T3").update(hand="Watcher", hand_name="订单群", batch="每天两次"),
         lambda b: None, mode="no-vault")
    return P


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def main():
    main_text = open(MAIN_NOTE, encoding="utf-8").read()
    main_html = open(MAIN_MAP, encoding="utf-8").read()
    roles = {"Tan": "owner", "Mei": "manager", "记账员": "manager"}
    places = {"[[会计软件]]": ("会计软件", "outside", "[[会计软件]]"), "[[网上银行]]": ("网上银行", "outside", "[[网上银行]]"),
              "@WhatsApp": ("WhatsApp", "channel", "")}
    b = build(main_text, main_html, roles, places, "vault", "接单到收款", extra_after_sys=["@WhatsApp"])
    dump(os.path.join(HERE, "boards", "main.board.json"), b)

    nv_text = no_vault_note(main_text)
    nv_path = os.path.join(HERE, "notes", "no-vault", "接单到收款.md")
    os.makedirs(os.path.dirname(nv_path), exist_ok=True)
    with open(nv_path, "w", encoding="utf-8") as fh:
        fh.write(nv_text)
    nv_places = {"Excel 订单簿": ("Excel 订单簿", "outside", ""), "公司 WhatsApp 群": ("公司 WhatsApp 群", "channel", ""),
                 "会计软件": ("会计软件", "outside", ""), "网上银行": ("网上银行", "outside", "")}
    dump(os.path.join(HERE, "boards", "no-vault.board.json"),
         build(nv_text, no_vault_map(main_html), {}, nv_places, "no-vault", "接单到收款"))

    lim_roles = {"Lim": "owner"}
    # 13.31: Order and Credit or discount approval live only in the "Orders" group, so they are Known
    # unresolved lines, not records; no Lim record is born in a chat
    lim_places = {"carbon book": ("carbon book", "outside", ""), "银行": ("银行", "outside", ""),
                  "[[SQL-Account]]": ("SQL Account", "outside", "[[SQL-Account]]")}
    for name, d in (("lim", LIM), ("lim-r2", LIM2)):
        t = open(os.path.join(d, "Order-to-Payment.md"), encoding="utf-8").read()
        h = open(os.path.join(d, "Order-to-Payment", "flow.html"), encoding="utf-8").read()
        dump(os.path.join(HERE, "boards", "%s.board.json" % name), build(t, h, lim_roles, lim_places, "vault", "Order-to-Payment"))

    for rid, (t, c) in sorted(rule_pairs().items()):
        dump(os.path.join(HERE, "rules", "%s.trip.json" % rid), t)
        dump(os.path.join(HERE, "rules", "%s.clean.json" % rid), c)
    dump(os.path.join(HERE, "rules", "BASE.vault.json"), base_board("vault"))
    dump(os.path.join(HERE, "rules", "BASE.no-vault.json"), base_board("no-vault"))
    print("written under %s" % HERE)


if __name__ == "__main__":
    main()
