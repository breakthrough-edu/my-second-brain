#!/usr/bin/env python3
"""
make-boards.py: writes the public fixture boards of dev/sop-canvas-accept.py
into boards/. Run it again only to change a fixture; the goldens are recorded
on what it writes, so a changed fixture needs a new approval (golden/APPROVED.md).

    example     the shipped filter trader (canvas/example-board.json), with a vault
    no-vault    the same trader without a vault (dev/fixtures/sop-studio/boards/no-vault.board.json), unlocked at beat 3
    locked      the trader with the Before locked
    empty       a new sitting: both boards empty (what `sopboard.py new` writes)
    big60       60 Before steps over 8 people, 4 places and 6 stages
    longzh      every step's words 200 characters of Chinese plus a 90 character URL

All invented. Nothing private: the red line check holds this folder to that.
"""

import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(HERE, "boards")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(name, board):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".board.json"), "w", encoding="utf-8") as fh:
        json.dump(board, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def empty(mode="vault", process="new-process"):
    e = {"lanes": [], "stages": [], "steps": [], "links": [], "layout": {"order": {"lanes": [], "stages": []}, "slot": {}}}
    return {"schema": 1, "rev": 0,
            "meta": {"process": process, "title": "", "trigger": "", "finished_when": "", "mode": mode,
                     "owner_lane": "L1", "stage": 3, "locked": {"before": False, "after": False}},
            "boards": {"before": copy.deepcopy(e), "after": copy.deepcopy(e)},
            "records": [], "gaps": [], "special_cases": [], "only_owner": [], "unresolved": [],
            "hi": {"L": 0, "S": 0, "T": 0, "K": 0, "R": 0, "G": 0}}


def step(sid, lane, stage, text, system=""):
    return {"id": sid, "lane": lane, "stage": stage, "text": text, "A": "Owner", "C": "-", "I": "-", "done": "",
            "read_first": "-", "hand": "-", "writes": [], "reads": [], "class": [], "system": system}


def big60():
    b = empty(process="big-board")
    b["meta"]["title"] = "Sixty steps"
    bf = b["boards"]["before"]
    people = ["Owner", "Ana", "Ben", "Chen", "Dewi", "Eko", "Fara", "Gus"]
    places = ["Order book", "Group chat", "Invoices", "Bank"]
    n = 0
    for name in people:
        n += 1
        bf["lanes"].append({"id": "L%d" % n, "name": name, "kind": "person", "role": ""})
    for name in places:
        n += 1
        bf["lanes"].append({"id": "L%d" % n, "name": name, "kind": "system", "sys": "today"})
    bf["layout"]["order"]["lanes"] = [l["id"] for l in bf["lanes"]]
    for i in range(6):
        bf["stages"].append({"id": "S%d" % (i + 1), "name": "Stage %d" % (i + 1)})
    bf["layout"]["order"]["stages"] = [s["id"] for s in bf["stages"]]
    for i in range(60):
        sid = "T%d" % (i + 1)
        lane = "L%d" % (1 + (i * 3) % 8)
        stage = "S%d" % (1 + i // 10)
        bf["steps"].append(step(sid, lane, stage, "Step %d of the long board" % (i + 1), places[i % 4]))
        if i:
            bf["links"].append({"id": "K%d" % i, "from": "T%d" % i, "to": sid, "via": "", "kind": "handoff"})
    slots = {}
    for t in bf["steps"]:
        key = (t["lane"], t["stage"])
        slots[key] = slots.get(key, -1) + 1
        bf["layout"]["slot"][t["id"]] = slots[key]
    b["hi"].update({"L": 12, "S": 6, "T": 60, "K": 59})
    return b


def longzh(example):
    b = copy.deepcopy(example)
    b["meta"]["process"] = "long-words"
    base = "核对客户订单的型号数量和送货地址并在群里确认清楚再排单装车送货开票收款对账" * 6
    url = "https://example.com/" + "a" * 70
    for w in ("before", "after"):
        for i, t in enumerate(b["boards"][w]["steps"]):
            t["text"] = (base[i:] + base)[:200] + " " + url[:90]
    return b


def main():
    example = load(os.path.join(REPO, "my-second-brain", "skills", "breakthrough-sop-builder", "canvas", "example-board.json")
                   if len(sys.argv) < 2 else sys.argv[1])
    example.pop("history", None)
    dump("example", example)
    nv = load(os.path.join(REPO, "dev", "fixtures", "sop-studio", "boards", "no-vault.board.json"))
    nv.pop("history", None)
    nv["meta"]["stage"] = 3
    nv["meta"]["locked"] = {"before": False, "after": False}
    dump("no-vault", nv)
    lk = copy.deepcopy(example)
    lk["meta"]["locked"] = {"before": True, "after": False}
    lk["meta"]["stage"] = 5
    dump("locked", lk)
    dump("empty", empty())
    dump("big60", big60())
    dump("longzh", longzh(example))
    print("wrote %s" % OUT)


if __name__ == "__main__":
    main()
