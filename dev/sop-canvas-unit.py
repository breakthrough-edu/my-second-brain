#!/usr/bin/env python3
"""sop-canvas-unit.py: the unit tests for the SOP canvas's script side
(breakthrough-sop-builder/scripts/sopboard.py): the format changes, the
commands (new, canvas, apply, lock, unlock, canvas-in) and the Copy block
grammar. Came from the approved canvas repo's tests/test_canvas.py at the
v5.6.0 import. Python only, about two seconds; the page itself is held by
dev/sop-canvas-accept.py.

    python3 dev/sop-canvas-unit.py [-v]
"""

import contextlib
import copy
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), "my-second-brain", "skills", "breakthrough-sop-builder")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sopboard as sb  # noqa: E402

EXAMPLE = os.path.join(ROOT, "canvas", "example-board.json")
PAGE_BLOCK = os.path.join(HERE, "fixtures", "sop-canvas", "page-block-1.txt")


def example():
    with open(EXAMPLE, encoding="utf-8") as fh:
        return json.load(fh)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = sb.main(argv)
    return code, out.getvalue(), err.getvalue()


def lane_id(board, which, name):
    return next(l["id"] for l in board["boards"][which]["lanes"] if l["name"] == name)


def step(board, sid):
    for b in board["boards"].values():
        for s in b["steps"]:
            if s["id"] == sid:
                return s
    return None


def owner(board, ops):
    return sb.apply_ops(board, ops, "owner", pressed=True)[0]


# ---------------------------------------------------------------- random edits

NAMES = ["Ana", "Ben", "Chen", "Dewi", "张三", "李四", "Siti", "Omar"]


def random_op(rng, b, counter):
    """One owner-type op on board b (may be refused; the caller skips it)."""
    which = rng.choice(["before", "after"])
    bd = b["boards"][which]
    persons = [l["id"] for l in bd["lanes"] if l["kind"] == "person"]
    systems = [l["id"] for l in bd["lanes"] if l["kind"] == "system"]
    stages = [s["id"] for s in bd["stages"]]
    steps = [s["id"] for s in bd["steps"]]
    links = [k["id"] for k in bd["links"]]
    counter[0] += 1
    tag = "x%d" % counter[0]
    pnames = [l["name"] for l in bd["lanes"] if l["kind"] == "person"]
    kind = rng.randrange(24)
    if kind == 0 and persons and stages:
        f = {"text": "new step " + tag + " 中文", "A": rng.choice(pnames + ["-"]), "C": "-", "I": "-", "done": "d"}
        if which == "before" and systems and rng.random() < .5:
            f["lands_in"] = rng.sample(systems, rng.randint(1, min(2, len(systems))))
        op = {"op": "add-step", "board": which, "lane": rng.choice(persons), "stage": rng.choice(stages), "fields": f}
        if rng.random() < .5:
            op["id"] = "T%d" % (b["hi"]["T"] + rng.randint(1, 3))
        return op
    if kind == 1 and steps:
        return {"op": "set", "board": which, "id": rng.choice(steps), "field": "text", "value": "words " + tag}
    if kind == 2 and steps:
        return {"op": "set", "board": which, "id": rng.choice(steps), "field": "A", "value": rng.choice(pnames + ["-"])}
    if kind == 3 and steps:
        return {"op": "set", "board": which, "id": rng.choice(steps), "field": rng.choice(["C", "I"]),
                "value": ", ".join(rng.sample(pnames, rng.randint(1, min(2, len(pnames))))) if rng.random() < .8 else "-"}
    if kind == 4 and steps and which == "before":
        bs = [l["id"] for l in b["boards"]["before"]["lanes"] if l["kind"] == "system"]
        return {"op": "set", "board": "before", "id": rng.choice(steps), "field": rng.choice(["lands_in", "reads_from"]),
                "value": rng.sample(bs, rng.randint(0, min(2, len(bs))))}
    if kind == 5 and steps:
        op = {"op": "move", "board": which, "id": rng.choice(steps)}
        if rng.random() < .6:
            op["lane"] = rng.choice(persons)
        if rng.random() < .6:
            op["stage"] = rng.choice(stages)
        if rng.random() < .6:
            op["slot"] = rng.randint(0, 3)
        return op
    if kind == 6 and len(steps) >= 2:
        a, c = rng.sample(steps, 2)
        op = {"op": "link", "board": which, "from": a, "to": c, "via": rng.choice(["", "WhatsApp", "email"]),
              "kind": rng.choice(["handoff", "rework"])}
        if rng.random() < .5:
            op["id"] = "K%d" % (b["hi"]["K"] + rng.randint(1, 4))
        return op
    if kind == 7 and links:
        return {"op": "unlink", "board": which, "id": rng.choice(links)}
    if kind == 8 and links:
        return {"op": "set", "board": which, "id": rng.choice(links), "field": "via", "value": "via " + tag}
    if kind == 9 and links:
        k = rng.choice(bd["links"])
        return {"op": "set", "board": which, "id": k["id"], "field": "ends", "value": [k["to"], k["from"]]}
    if kind == 10:
        nm = rng.choice(NAMES) + tag
        if rng.random() < .5:
            return {"op": "add-lane", "board": which, "fields": {"name": nm, "kind": "person"}}
        return {"op": "add-lane", "board": which, "fields": {"name": "Sys " + nm, "kind": "system",
                                                             "sys": "today" if which == "before" else rng.choice(["data-hub", "outside", "channel"])}}
    if kind == 11 and bd["lanes"]:
        l = rng.choice(bd["lanes"])
        return {"op": "set", "board": which, "id": l["id"], "field": "name", "value": "Renamed " + tag}
    if kind == 12 and steps:
        return {"op": "remove", "board": which, "id": rng.choice(steps)}
    if kind == 13 and bd["lanes"]:
        return {"op": "remove", "board": which, "id": rng.choice(bd["lanes"])["id"]}
    if kind == 14:
        return {"op": "add-stage", "board": which, "fields": {"name": "Stage " + tag}}
    if kind == 15 and stages:
        return {"op": "set", "board": which, "id": rng.choice(stages), "field": "name", "value": "St " + tag}
    if kind == 16 and stages:
        return {"op": "remove", "board": which, "id": rng.choice(stages)}
    if kind == 17:
        what = rng.choice(["lanes", "stages"])
        order = [x["id"] for x in bd[what]]
        rng.shuffle(order)
        return {"op": "reorder", "board": which, "what": what, "order": order}
    if kind == 18 and stages:
        return {"op": "resize", "board": which, "stage": rng.choice(stages), "width": rng.choice([None, 300, 420, 640])}
    if kind == 19:
        homes = sorted(sb._birth_lanes(b))
        if homes:
            return {"op": "add-record", "fields": {"name": "Rec " + tag, "born_in": rng.choice(homes)}}
    if kind == 20 and b["records"]:
        return {"op": "set", "id": rng.choice(b["records"])["id"], "field": "name", "value": "Rec " + tag}
    if kind == 21 and b["records"]:
        r = rng.choice(b["records"])
        return {"op": "set", "id": r["id"], "field": "born_in", "value": rng.choice(sorted(sb._birth_lanes(b)) or [r["born_in"]])}
    if kind == 22 and b["boards"]["after"]["steps"] and b["records"]:
        s = rng.choice(b["boards"]["after"]["steps"])
        r = rng.choice(b["records"])
        return {"op": "set", "board": "after", "id": s["id"], "field": rng.choice(["writes", "reads"]),
                "value": [{"record": r["id"], "verb": "changes"}] if rng.random() < .5 else []}
    if kind == 23 and b["records"]:
        return {"op": "remove", "id": rng.choice(b["records"])["id"]}
    return {"op": "set", "id": "meta", "field": "title", "value": "Title " + tag}


class DiffReplay(unittest.TestCase):
    def test_500_random_sequences(self):
        rng = random.Random(20261218)
        base = example()
        applied_total = 0
        for i in range(500):
            new = copy.deepcopy(base)
            counter = [0]
            for _ in range(rng.randint(1, 10)):
                op = random_op(rng, new, counter)
                try:
                    new = owner(new, [op])
                    applied_total += 1
                except sb.OpRefused:
                    pass
            ops = sb.diff_board(base, new)
            got = owner(base, ops) if ops else base
            self.assertEqual(sb.comparable(got), sb.comparable(new),
                             "sequence %d: replay differs\nops: %s" % (i, json.dumps(ops, ensure_ascii=False)))
        self.assertGreater(applied_total, 1000)

    def test_no_change_no_ops(self):
        self.assertEqual(sb.diff_board(example(), example()), [])


# ---------------------------------------------------------------- format changes

class LandsIn(unittest.TestCase):
    def test_lands_in_remakes_system(self):
        b = example()
        x, y = lane_id(b, "before", "Excel 订单簿"), lane_id(b, "before", "纸本 · 公司群")
        b = owner(b, [{"op": "set", "board": "before", "id": "T1", "field": "lands_in", "value": [x, y]}])
        self.assertEqual(step(b, "T1")["system"], "Excel 订单簿 + 纸本 · 公司群")

    def test_rename_follows_and_remove_cleans(self):
        b = example()
        x = lane_id(b, "before", "网上银行")
        b = owner(b, [{"op": "set", "board": "before", "id": "T9", "field": "lands_in", "value": [x]}])
        b = owner(b, [{"op": "set", "board": "before", "id": x, "field": "name", "value": "Maybank 网银"}])
        self.assertEqual(step(b, "T9")["system"], "Maybank 网银")
        b = owner(b, [{"op": "remove", "board": "before", "id": x}])
        self.assertNotIn("lands_in", step(b, "T9"))
        self.assertFalse(any(l["id"] == x for l in b["boards"]["before"]["lanes"]))

    def test_lands_in_before_only_and_system_lanes_only(self):
        b = example()
        with self.assertRaises(sb.OpRefused):
            owner(b, [{"op": "set", "board": "after", "id": "T10", "field": "lands_in", "value": ["L9"]}])
        with self.assertRaises(sb.OpRefused):
            owner(b, [{"op": "set", "board": "before", "id": "T1", "field": "lands_in", "value": ["L2"]}])

    def test_empty_lands_in_keeps_free_text(self):
        b = example()
        b = owner(b, [{"op": "set", "board": "before", "id": "T3", "field": "lands_in", "value": []}])
        self.assertEqual(step(b, "T3")["system"], "nowhere written down")

    def test_seed_after_drops_lands_in(self):
        b = example()
        b["boards"]["after"] = {"lanes": [], "stages": [], "steps": [], "links": [], "layout": {"order": {"lanes": [], "stages": []}, "slot": {}}}
        b["records"] = []
        b = owner(b, [{"op": "set", "board": "before", "id": "T1", "field": "lands_in", "value": ["L5"]}])
        b = sb.apply_ops(b, [{"op": "seed-after"}], "session")[0]
        self.assertTrue(all("lands_in" not in s for s in b["boards"]["after"]["steps"]))

    def test_add_with_id(self):
        b = example()
        b = owner(b, [{"op": "add-step", "board": "before", "id": "T40", "lane": "L2", "stage": "S1", "fields": {"text": "x"}}])
        self.assertEqual(b["hi"]["T"], 40)
        self.assertIsNotNone(step(b, "T40"))
        with self.assertRaises(sb.OpRefused):  # at or below the counter
            owner(b, [{"op": "add-step", "board": "before", "id": "T40", "lane": "L2", "stage": "S1", "fields": {}}])
        b = owner(b, [{"op": "add-lane", "board": "before", "id": "L30", "fields": {"name": "Client", "kind": "person"}}])
        self.assertEqual(b["hi"]["L"], 30)
        b = owner(b, [{"op": "add-stage", "board": "before", "id": "S20", "fields": {"name": "Z"}}])
        b = owner(b, [{"op": "add-record", "id": "R9", "fields": {"name": "Quote", "born_in": "L9"}}])
        self.assertEqual((b["hi"]["S"], b["hi"]["R"]), (20, 9))


class PersonCascade(unittest.TestCase):
    def test_rename_cascades_both_boards(self):
        b = example()
        b = owner(b, [{"op": "set", "board": "before", "id": "L3", "field": "name", "value": "Rajesh"}])
        self.assertEqual(lane_id(b, "after", "Rajesh"), "L3")
        self.assertEqual(step(b, "T2")["I"], "Rajesh")   # Before
        self.assertEqual(step(b, "T11")["I"], "Rajesh")  # After
        b = owner(b, [{"op": "set", "board": "after", "id": "L1", "field": "name", "value": "Tan Boss"}])
        self.assertTrue(all(s["A"] == "Tan Boss" for bb in b["boards"].values() for s in bb["steps"]))

    def test_rename_normalized_and_lists(self):
        b = example()
        b = owner(b, [{"op": "set", "board": "before", "id": "T3", "field": "C", "value": " mei ,Ｒaj"}])
        b = owner(b, [{"op": "set", "board": "before", "id": "L2", "field": "name", "value": "May"}])
        self.assertEqual(step(b, "T3")["C"], "May, Ｒaj")
        b = owner(b, [{"op": "set", "board": "before", "id": "L3", "field": "name", "value": "R"}])
        self.assertEqual(step(b, "T3")["C"], "May, R")

    def test_remove_person_clears_raci(self):
        b = example()
        b = owner(b, [{"op": "set", "board": "after", "id": "T11", "field": "C", "value": "Raj, Mei"}])
        b = owner(b, [{"op": "remove", "board": "after", "id": x} for x in
                      [s["id"] for s in b["boards"]["after"]["steps"] if s["lane"] == "L3"]] or [])
        b = owner(b, [{"op": "remove", "board": "after", "id": "L3"}])
        self.assertEqual(step(b, "T11")["I"], "-")
        self.assertEqual(step(b, "T11")["C"], "Mei")
        self.assertEqual(step(b, "T2")["I"], "Raj")  # still a row on the Before

    def test_duplicate_name_refused(self):
        with self.assertRaises(sb.OpRefused):
            owner(example(), [{"op": "set", "board": "before", "id": "L3", "field": "name", "value": " mei "}])
        with self.assertRaises(sb.OpRefused):
            owner(example(), [{"op": "add-lane", "board": "before", "fields": {"name": "TAN", "kind": "person"}}])


# ---------------------------------------------------------------- the commands

class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="sopcanvas-")
        shutil.copy(EXAMPLE, os.path.join(self.dir, "board.json"))
        code, out, err = run(["canvas", self.dir])
        self.assertEqual(code, 0, out + err)
        self.out = out

    def tearDown(self):
        shutil.rmtree(self.dir)

    def board(self):
        with open(os.path.join(self.dir, "board.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def state(self):
        with open(os.path.join(self.dir, ".canvas", "state.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def data(self):
        with open(os.path.join(self.dir, "canvas.html"), encoding="utf-8") as fh:
            return sb.read_data_block(fh.read())

    def snapshot(self):
        out = {}
        for name in ("board.json", "canvas.html", ".canvas/state.json", ".canvas/issued.json"):
            with open(os.path.join(self.dir, name), "rb") as fh:
                out[name] = fh.read()
        return out

    def block(self, edited, copy_n=None, note="", uid=None, rev=None):
        d = self.data()
        return sb.make_copy_block(uid or d["uid"], d["board"]["meta"]["process"], d["rev"] if rev is None else rev,
                                  copy_n if copy_n is not None else d["copy_base"] + 1, edited, note, "before")

    def paste(self, text):
        p = os.path.join(self.dir, "paste.txt")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return run(["canvas-in", self.dir, "--file", p])


class CanvasCommand(Folder):
    def test_writes_page_and_state(self):
        d = self.data()
        self.assertEqual(d["format"], "sop-canvas/1")
        self.assertEqual(d["mode"], "canvas")
        self.assertGreaterEqual(len(d["uid"]), 6)
        self.assertEqual(d["copy_base"], 0)
        self.assertEqual(d["board"], self.board())
        self.assertIn("findings", d["printed"])
        st = self.state()
        self.assertEqual((st["uid"], st["rev"], st["last_copy"], st["applied_since"]), (d["uid"], d["rev"], 0, False))
        with open(os.path.join(self.dir, "canvas.html"), encoding="utf-8") as fh:
            html = fh.read()
        self.assertIn('id="studio-data"', html)
        blk = html.split('id="studio-data">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", blk)
        self.assertIn("canvas.html", self.out)
        self.assertIn("Before 9 steps", self.out)
        # uid kept across writes
        run(["canvas", self.dir])
        self.assertEqual(self.data()["uid"], d["uid"])

    def test_script_tag_in_text_is_escaped(self):
        b = self.board()
        b["boards"]["before"]["steps"][0]["text"] = "</script><script>alert(1)</script>"
        with open(os.path.join(self.dir, "board.json"), "w", encoding="utf-8") as fh:
            json.dump(b, fh, ensure_ascii=False)
        run(["canvas", self.dir])
        self.assertEqual(self.data()["board"]["boards"]["before"]["steps"][0]["text"], "</script><script>alert(1)</script>")


class CanvasIn(Folder):
    def edited(self):
        b = copy.deepcopy(self.data()["board"])
        b["boards"]["before"]["steps"][0]["text"] = "看订单群, 打进 Excel, 再贴到群里 🙂"
        return b

    def test_clean_take(self):
        b = self.edited()
        b["boards"]["before"]["layout"].setdefault("width", {})["S2"] = 320
        code, out, err = self.paste(self.block(b, note="About step 1: 有时候忘记"))
        self.assertEqual(code, 0, out + err)
        nb = self.board()
        self.assertEqual(nb["rev"], 1)
        self.assertEqual(step(nb, "T1")["text"], "看订单群, 打进 Excel, 再贴到群里 🙂")
        self.assertIn("BEFORE", out)
        self.assertIn('NOTE FROM OWNER: "About step 1: 有时候忘记"', out)
        self.assertIn("layout only (not counted): stage S2 width 244 -> 320", out)
        self.assertTrue(out.rstrip().endswith("canvas.html not rewritten. Run `canvas` when you have answered."))
        self.assertEqual(self.state()["last_copy"], 1)
        self.assertEqual(len(os.listdir(os.path.join(self.dir, ".canvas", "taken"))), 1)
        # a later copy from the same file is still clean
        b2 = copy.deepcopy(b)
        b2["boards"]["before"]["steps"][1]["text"] = "second"
        code, out, err = self.paste(self.block(b2, copy_n=2))
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 change", out)
        self.assertEqual(self.board()["rev"], 2)

    def test_chinese_round_trip(self):
        b = self.edited()
        b["boards"]["before"]["lanes"][4]["name"] = "Excel 订单簿（新）"
        blk = self.block(b)
        self.assertTrue(all(ord(c) < 128 for c in blk.split("\n", 4)[4]))
        code, out, err = self.paste(blk)
        self.assertEqual(code, 0, out + err)
        nb = self.board()
        self.assertEqual(lane_id(nb, "before", "Excel 订单簿（新）"), "L5")
        self.assertEqual(step(nb, "T1")["text"], "看订单群, 打进 Excel, 再贴到群里 🙂")

    def test_owner_rows_stages_lines(self):
        b = copy.deepcopy(self.data()["board"])
        bb = b["boards"]["before"]
        bb["lanes"].append({"id": "L13", "name": "Client", "kind": "person", "role": ""})
        bb["layout"]["order"]["lanes"].insert(0, "L13")
        b["hi"]["L"] = 13
        bb["steps"].append({"id": "T19", "lane": "L13", "stage": "S1", "text": "Client sends PO", "A": "-", "C": "-",
                            "I": "Mei", "done": "", "read_first": "-", "hand": "-", "writes": [], "reads": [], "class": []})
        bb["layout"]["slot"]["T19"] = 0
        bb["links"].append({"id": "K17", "from": "T19", "to": "T1", "via": "WhatsApp", "kind": "handoff"})
        b["hi"]["T"], b["hi"]["K"] = 19, 17
        step(b, "T3")["lane"] = "L2"
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, 0, out + err)
        self.assertIn('+ row L13 "Client"', out)
        self.assertIn("+ step T19 in Client / ", out)
        self.assertIn("+ hand-off T19 -> T1, via WhatsApp", out)
        self.assertIn("R: Raj -> Mei", out)
        self.assertEqual(sb.comparable(self.board()), sb.comparable(sb.take_owner_fields(b, example())))

    def test_ignored_fields(self):
        b = self.edited()
        b["meta"]["stage"] = 6
        b["boards"]["before"]["lanes"][1]["role"] = "owner"
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, 0, out + err)
        self.assertIn("ignored", out)
        nb = self.board()
        self.assertEqual(nb["meta"]["stage"], 3)
        self.assertEqual(nb["boards"]["before"]["lanes"][1]["role"], "manager")

    # failure paths: each its own exit code, nothing written

    def assertNothingWritten(self, before):
        self.assertEqual(self.snapshot(), before)

    def test_cut_off(self):
        before = self.snapshot()
        blk = self.block(self.edited())
        code, out, err = self.paste(blk[: len(blk) // 2])
        self.assertEqual(code, sb.EXIT_DAMAGED)
        self.assertNothingWritten(before)

    def test_one_char_changed(self):
        before = self.snapshot()
        blk = self.block(self.edited())
        lines = blk.split("\n")
        i = 4
        j = lines[i].index("Excel")
        lines[i] = lines[i][:j] + "Exc3l" + lines[i][j + 5:]
        code, out, err = self.paste("\n".join(lines))
        self.assertEqual(code, sb.EXIT_DAMAGED, out + err)
        self.assertNothingWritten(before)

    def test_wrong_uid(self):
        before = self.snapshot()
        code, out, err = self.paste(self.block(self.edited(), uid="zzzzzz"))
        self.assertEqual(code, sb.EXIT_WRONG_UID)
        self.assertIn("zzzzzz", out + err)
        self.assertNothingWritten(before)

    def test_copy_repeated(self):
        blk = self.block(self.edited())
        self.assertEqual(self.paste(blk)[0], 0)
        before = self.snapshot()
        code, out, err = self.paste(blk)
        self.assertEqual(code, sb.EXIT_OLD_COPY)
        self.assertIn("this is an older copy than the one I already have", out + err)
        self.assertNothingWritten(before)

    def test_stale_after_apply(self):
        code, out, err = run(["apply", self.dir, json.dumps([{"op": "set", "board": "before", "id": "T1", "field": "done", "value": "Claude's words"}])])
        self.assertEqual(code, 0, out + err)
        self.assertTrue(self.state()["applied_since"])
        before = self.snapshot()
        b = copy.deepcopy(self.data()["board"])
        step(b, "T1")["done"] = "owner's words"
        step(b, "T2")["text"] = "untouched by Claude"
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, sb.EXIT_STALE, out + err)
        self.assertIn("STALE", out)
        self.assertIn("Claude also changed", out)
        self.assertIn('"op": "set"', out)
        self.assertNothingWritten(before)

    def test_refused_op(self):
        before = self.snapshot()
        b = copy.deepcopy(self.data()["board"])
        step(b, "T1")["hand"] = "Gate bot"  # a Before step given a hand
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, sb.EXIT_REFUSED, out + err)
        self.assertNothingWritten(before)
        self.assertEqual(len(os.listdir(os.path.join(self.dir, ".canvas", "refused"))), 1)

    def test_self_check_mismatch(self):
        before = self.snapshot()
        b = copy.deepcopy(self.data()["board"])
        # the page claims a renamed person but forgot to cascade: the script's
        # replay cascades, so the result differs from the paste
        b["boards"]["before"]["lanes"][2]["name"] = "Rajesh"
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, sb.EXIT_MISMATCH, out + err)
        self.assertIn("differ", out)
        self.assertNothingWritten(before)


class ReviewFindings(Folder):
    """What the fresh reviewer broke (scratchpad review/, 19/12)."""

    def test_space_removed_inside_text_is_refused(self):
        b = copy.deepcopy(self.data()["board"])
        step(b, "T1")["text"] = "hello world"
        blk = self.block(b).replace("hello world", "helloworld")
        before = self.snapshot()
        code, out, err = self.paste(blk)
        self.assertEqual(code, sb.EXIT_DAMAGED, out + err)
        self.assertNothingWritten(before)

    def test_lone_surrogate_in_text_and_note(self):
        b = copy.deepcopy(self.data()["board"])
        step(b, "T1")["text"] = "ok \ud83d half"
        code, out, err = self.paste(self.block(b, note="hi \ude42 there"))
        self.assertEqual(code, 0, out + err)
        self.assertEqual(step(self.board(), "T1")["text"], "ok  half")
        self.assertIn("dropped 2 half characters", out)
        self.assertIn('NOTE FROM OWNER: "hi  there"', out)
        self.assertEqual([f for f in os.listdir(self.dir) if ".tmp-" in f], [])

    def test_rename_into_locked_board_refused_plainly(self):
        self.assertEqual(run(["apply", self.dir, json.dumps([{"op": "lock", "board": "after"}])])[0], 0)
        self.assertEqual(run(["canvas", self.dir])[0], 0)
        before = self.snapshot()
        b = copy.deepcopy(self.data()["board"])
        for w in ("before", "after"):
            for l in b["boards"][w]["lanes"]:
                if l["id"] == "L3":
                    l["name"] = "Rajesh"
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, sb.EXIT_REFUSED, out + err)
        self.assertIn("After is locked", out)
        self.assertNotIn('{"', out.split("What the copy asked for")[0])
        self.assertNothingWritten(before)
        with self.assertRaises(sb.OpRefused) as cm:
            owner(self.board(), [{"op": "set", "board": "before", "id": "L3", "field": "name", "value": "Rajesh"}])
        self.assertIn("locked", sb.refusal_words(cm.exception))

    def test_locked_refusal_words(self):
        e = sb.OpRefused("locked", {"locked": "before"})
        self.assertNotIn("{", sb.refusal_words(e))
        self.assertIn("Before is locked", sb.refusal_words(e))

    def test_rename_collides_on_other_board(self):
        with self.assertRaises(sb.OpRefused) as cm:
            owner(example(), [{"op": "set", "board": "before", "id": "L2", "field": "name", "value": "Data Hub"}])
        words = sb.refusal_words(cm.exception)
        self.assertIn("the After already has a row named `Data Hub`", words)

    def test_apply_add_prints_assigned_id(self):
        code, out, err = run(["apply", self.dir, json.dumps([{"op": "add-step", "board": "before", "lane": "L2", "stage": "S1",
                                                              "fields": {"text": "x"}}])])
        self.assertEqual(code, 0, out + err)
        self.assertIn("+ step T19 in Mei", out)
        self.assertNotIn("None", out)

    assertNothingWritten = CanvasIn.assertNothingWritten


class RecheckFindings(Folder):
    """The reviewer's recheck (scratchpad review/, blocks r_*)."""

    def test_after_only_row_renames_while_before_locked(self):
        b = sb.apply_ops(example(), [{"op": "lock", "board": "before"}], "session")[0]
        b = owner(b, [{"op": "set", "board": "after", "id": "L12", "field": "name", "value": "WhatsApp 订单群 (new)"}])
        self.assertEqual(lane_id(b, "after", "WhatsApp 订单群 (new)"), "L12")
        # a row on both boards is still refused, in plain words
        with self.assertRaises(sb.OpRefused) as cm:
            owner(b, [{"op": "set", "board": "after", "id": "L3", "field": "name", "value": "Rajesh"}])
        self.assertIn("Before is locked", sb.refusal_words(cm.exception))
        # a system row only on the locked Before is refused
        with self.assertRaises(sb.OpRefused):
            owner(b, [{"op": "set", "board": "before", "id": "L5", "field": "name", "value": "Excel 2"}])

    def test_record_changes_always_listed(self):
        old = example()
        new = owner(old, [{"op": "add-record", "id": "R6", "fields": {"name": "Quote", "born_in": "L9"}},
                          {"op": "set", "id": "R1", "field": "name", "value": "Sales order"},
                          {"op": "set", "id": "R3", "field": "born_in", "value": "L9"}])
        new = owner(new, [{"op": "set", "board": "after", "id": s["id"], "field": f, "value": []}
                          for s in new["boards"]["after"]["steps"] for f in ("writes", "reads")
                          if any(x["record"] == "R5" for x in s.get(f, []))])
        new = owner(new, [{"op": "remove", "id": "R5"}])
        lines, n = sb.change_lines(sb.diff_board(old, new), old, new)
        text = "\n".join(lines)
        for want in ('+ record R6 "Quote"', "~ record R1 name", "~ record R3 born in", '- record R5 "Bank transaction"'):
            self.assertIn(want, text)
        self.assertNotIn("AFTER\nBOARD", text)
        # a refused add-record still shows what was asked for
        b = copy.deepcopy(self.data()["board"])
        b["records"].append({"id": "R6", "name": "Quote (draft), v2", "born_in": "L9", "route": "-", "platform": "", "unverified": False})
        b["hi"]["R"] = 6
        code, out, err = self.paste(self.block(b))
        self.assertEqual(code, sb.EXIT_REFUSED, out + err)
        self.assertIn('+ record R6 "Quote (draft), v2"', out.split("What the copy asked for")[1])

    def test_data_check(self):
        b = example()
        self.assertEqual(sb.check_board(b), [])
        step(b, "T1")["lane"] = "L99"
        step(b, "T2")["stage"] = "S99"
        step(b, "T3")["lane"] = "L5"               # a system row
        b["boards"]["before"]["links"][0]["to"] = "T10"   # an After step
        step(b, "T4")["lands_in"] = ["L2"]          # a person row
        step(b, "T5")["reads_from"] = ["L9"]        # an After row
        step(b, "T11")["lands_in"] = ["L9"]         # an After step
        step(b, "T12")["reads"] = [{"record": "R77", "view": "", "lane": ""}]
        errs = "\n".join(sb.check_board(b))
        for want in ("T1 sits in row L99", "T2 sits in stage S99", "T3 sits in row L5", "line K1", "T4 lands in L2",
                     "T5 reads from L9", "T11", "T12 reads record R77"):
            self.assertIn(want, errs)
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "board.json"), "w", encoding="utf-8") as fh:
                json.dump(b, fh, ensure_ascii=False)
            code, out, err = run(["canvas", d])
            self.assertEqual(code, 1)
            self.assertIn("T12 reads record R77", out)
            self.assertFalse(os.path.exists(os.path.join(d, "canvas.html")))
            code, out, err = run(["lint", os.path.join(d, "board.json")])
            self.assertEqual(code, 1)
            self.assertIn("T1 sits in row L99", out)
        finally:
            shutil.rmtree(d)
        # canvas-in: a pasted board that fails the data check is damaged
        before = self.snapshot()
        pb = copy.deepcopy(self.data()["board"])
        step(pb, "T1")["stage"] = "S99"
        code, out, err = self.paste(self.block(pb))
        self.assertEqual(code, sb.EXIT_DAMAGED, out + err)
        self.assertIn("T1 sits in stage S99", out)
        self.assertNothingWritten(before)

    def test_cycle_note(self):
        b = owner(example(), [{"op": "link", "board": "before", "from": "T3", "to": "T1"}])
        fs = [f for f in sb.lint(b) if f["rule"] == "LINK-CYCLE"]
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["severity"], "note")
        self.assertIn("steps 1, 2 and 3", fs[0]["en"])
        self.assertIn("第 1、2、3 步", fs[0]["zh"])
        b2 = owner(example(), [{"op": "link", "board": "before", "from": "T3", "to": "T1", "kind": "rework"}])
        self.assertEqual([f for f in sb.lint(b2) if f["rule"] == "LINK-CYCLE"], [])
        self.assertEqual([f for f in sb.lint(example()) if f["rule"] == "LINK-CYCLE"], [])

    assertNothingWritten = CanvasIn.assertNothingWritten


class StaleFromOlderFile(Folder):
    """The repro from a real browser loop on the approved canvas: a copy
    made from an older file is compared with the board last taken from THAT
    file, and anything changed on disk since (Claude's or the owner's later
    takes) is marked as a clash, by id and field."""

    def test_copy_from_older_file_after_rewrite(self):
        d0 = self.data()                       # the rev 0 file
        page = copy.deepcopy(d0["board"])      # the owner's tab, never reloaded
        page["boards"]["before"]["steps"].append({"id": "T19", "lane": "L4", "stage": "S1", "text": "new step", "A": "Tan",
                                                   "C": "-", "I": "-", "done": "", "read_first": "-", "hand": "-",
                                                   "writes": [], "reads": [], "class": [], "lands_in": ["L7"],
                                                   "system": "会计软件"})
        page["boards"]["before"]["layout"]["slot"]["T19"] = 0
        page["hi"]["T"] = 19
        mk = lambda n: sb.make_copy_block(d0["uid"], "p", 0, n, page, "", "before")
        code, out, err = self.paste(mk(1))
        self.assertEqual(code, 0, out + err)
        self.assertIn("lands in: 会计软件", out)
        code, out, err = run(["apply", self.dir, json.dumps([{"op": "link", "board": "before", "id": "K18", "from": "T19", "to": "T7"}])])
        self.assertEqual(code, 0, out + err)
        step(page, "T19")["text"] = "owner's second words"
        code, out, err = self.paste(mk(2))
        self.assertEqual(code, sb.EXIT_STALE, out + err)
        offered = json.loads(out.split("(apply with `apply`):\n", 1)[1].split("\n", 1)[0])
        self.assertEqual(offered, [{"op": "set", "board": "before", "id": "T19", "field": "text", "value": "owner's second words"}])
        code, out, err = run(["apply", self.dir, json.dumps(offered)])
        self.assertEqual(code, 0, out + err)
        self.assertEqual(run(["canvas", self.dir])[0], 0)
        self.assertEqual(self.data()["rev"], 3)
        step(page, "T19")["text"] = "uncopied edit"
        before = self.snapshot()
        code, out, err = self.paste(mk(3))
        self.assertEqual(code, sb.EXIT_STALE, out + err)
        clean = json.loads(out.split("(apply with `apply`):\n", 1)[1].split("\n", 1)[0])
        clash = json.loads(out.split("(ask the owner first):\n", 1)[1].split("\n", 1)[0])
        self.assertEqual(clean, [])  # no unlink K18: Claude's link is not undone
        self.assertEqual(clash, [{"op": "set", "board": "before", "id": "T19", "field": "text", "value": "uncopied edit"}])
        self.assertNotIn("K18", out)
        self.assertNothingWritten(before)
        self.assertTrue(os.listdir(os.path.join(self.dir, ".canvas", "stale")))

    assertNothingWritten = CanvasIn.assertNothingWritten


class BadBoards(unittest.TestCase):
    def test_canvas_and_lint_refuse_doubled_ids(self):
        d = tempfile.mkdtemp()
        try:
            b = example()
            b["boards"]["after"]["stages"][0]["id"] = "S1"
            b["boards"]["after"]["layout"]["order"]["stages"][0] = "S1"
            for s in b["boards"]["after"]["steps"]:
                if s["stage"] == "S6":
                    s["stage"] = "S1"
            with open(os.path.join(d, "board.json"), "w", encoding="utf-8") as fh:
                json.dump(b, fh, ensure_ascii=False)
            code, out, err = run(["canvas", d])
            self.assertEqual(code, 1)
            self.assertIn("S1 appears twice", out + err)
            self.assertFalse(os.path.exists(os.path.join(d, "canvas.html")))
            code, out, err = run(["lint", os.path.join(d, "board.json")])
            self.assertEqual(code, 1)
            self.assertIn("S1 appears twice", out + err)
        finally:
            shutil.rmtree(d)


class PageBlock(Folder):
    """A block the page itself produced (old " · " header), from the example
    board plus one Before step T19 in the bookkeeper's row and a note."""

    def test_real_page_block_takes_clean(self):
        st = self.state()
        st["uid"] = "test01"
        with open(os.path.join(self.dir, ".canvas", "state.json"), "w", encoding="utf-8") as fh:
            json.dump(st, fh)
        with open(PAGE_BLOCK, encoding="utf-8") as fh:
            blk = fh.read()
        self.assertEqual(sb.parse_copy_block(blk)["sum"], "dcf02fb0")  # re-stamped for the line-breaks-only sum
        code, out, err = self.paste(blk)
        self.assertEqual(code, 0, out + err)
        self.assertIn("+ step T19 in 记账员 / ", out)
        self.assertIsNotNone(step(self.board(), "T19"))
        # the pipe header the page now writes reads the same
        piped = blk.replace(" \u00b7 ", " | ").replace("接单到收款", sb.ascii_escape("接单到收款"))
        p = sb.parse_copy_block(piped)
        self.assertEqual((p["uid"], p["process"], p["rev"], p["copy"]), ("test01", "接单到收款", 0, 1))


class CopyFormat(unittest.TestCase):
    def test_fnv_vectors(self):
        self.assertEqual(sb.copy_sum(""), "811c9dc5")
        self.assertEqual(sb.copy_sum("a"), "e40c292c")
        self.assertEqual(sb.copy_sum("foobar"), "bf9cf968")
        self.assertEqual(sb.copy_sum('{"note": "a b"}\r\n'), sb.copy_sum('{"note": "a b"}'))
        self.assertNotEqual(sb.copy_sum('{"note": "a b"}'), sb.copy_sum('{"note":"ab"}'))
        self.assertEqual(sb.copy_chars('{"note": "a b"}\n'), 15)

    def test_nname(self):
        self.assertEqual(sb.nname("  [[ Ｔａｎ  Wei ]] "), "tan wei")
        self.assertEqual(sb.nname("Mei\u3000Ling"), "mei ling")
        self.assertEqual(sb.nname("[[Mei|May]]"), "mei")
        self.assertEqual(sb.nname(None), "")

    def test_lenient_header_and_wrapping(self):
        b = example()
        blk = sb.make_copy_block("abc123", "p · q", 4, 2, b, "x" * 3000, "after")
        self.assertTrue(all(len(l) <= 1000 for l in blk.split("\n")))
        loose = blk.replace(" · ", "·").replace("uid: ", "uid:")
        parsed = sb.parse_copy_block("some chat text before\n" + loose + "\ntrailing")
        self.assertEqual((parsed["uid"], parsed["rev"], parsed["copy"]), ("abc123", 4, 2))
        self.assertEqual(parsed["payload"]["note"], "x" * 3000)


class ExistingCommands(unittest.TestCase):
    def test_lint_and_tables_unchanged(self):
        code, out, err = run(["lint", EXAMPLE])
        self.assertEqual(code, 0)
        self.assertIn("findings: 0 floor, 0 warn, 20 note", out)
        d = tempfile.mkdtemp()
        try:
            code, out, err = run(["tables", EXAMPLE, os.path.join(d, "draft.md")])
            self.assertEqual(code, 0, err)
            with open(os.path.join(d, "draft.md"), encoding="utf-8") as fh:
                self.assertIn("Excel 订单簿", fh.read())
        finally:
            shutil.rmtree(d)



# ---------------------------------------------------------------- v5.6.0: the verbs the Studio's studio.py used to hold

class NewCommand(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.dir = os.path.join(self.root, "Order-Desk-sop-draft")

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_creates_an_empty_board_that_passes(self):
        code, out, err = run(["new", self.dir, "--mode", "vault"])
        self.assertEqual(code, 0, out + err)
        with open(os.path.join(self.dir, "board.json"), encoding="utf-8") as fh:
            b = json.load(fh)
        self.assertEqual(b["meta"]["mode"], "vault")
        self.assertEqual(b["meta"]["process"], "Order-Desk")
        self.assertEqual(sb.check_board(b), [])
        self.assertEqual([len(b["boards"][w]["steps"]) for w in ("before", "after")], [0, 0])
        code, out, err = run(["canvas", self.dir])
        self.assertEqual(code, 0, out + err)
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "canvas.html")))

    def test_no_vault_mode(self):
        code, out, err = run(["new", self.dir, "--mode", "no-vault"])
        self.assertEqual(code, 0, out + err)
        with open(os.path.join(self.dir, "board.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["meta"]["mode"], "no-vault")

    def test_refuses_to_overwrite(self):
        run(["new", self.dir, "--mode", "vault"])
        run(["apply", self.dir, json.dumps([{"op": "add-lane", "board": "before", "fields": {"name": "Tan", "kind": "person"}}])])
        with open(os.path.join(self.dir, "board.json"), "rb") as fh:
            was = fh.read()
        code, out, err = run(["new", self.dir, "--mode", "no-vault"])
        self.assertNotEqual(code, 0)
        self.assertIn("already", out + err)
        with open(os.path.join(self.dir, "board.json"), "rb") as fh:
            self.assertEqual(fh.read(), was)

    def test_mode_is_required(self):
        with self.assertRaises(SystemExit):
            run(["new", self.dir])


class LockVerbs(Folder):
    def test_lock_and_unlock(self):
        code, out, err = run(["lock", self.dir, "before"])
        self.assertEqual(code, 0, out + err)
        self.assertTrue(self.board()["meta"]["locked"]["before"])
        self.assertFalse(self.board()["meta"]["locked"]["after"])
        code, out, err = run(["apply", self.dir, json.dumps([{"op": "set", "id": "T1", "field": "text", "value": "x"}])])
        self.assertEqual(code, sb.EXIT_REFUSED, out)
        self.assertIn("locked", out)
        code, out, err = run(["unlock", self.dir, "before"])
        self.assertEqual(code, 0, out + err)
        self.assertFalse(self.board()["meta"]["locked"]["before"])

    def test_a_copy_cannot_unlock(self):
        run(["lock", self.dir, "before"])
        run(["canvas", self.dir])
        edited = self.data()["board"]
        edited["meta"]["locked"]["before"] = False
        code, out, err = self.paste(self.block(edited))
        self.assertEqual(code, 0, out + err)
        self.assertIn("ignored", out)
        self.assertTrue(self.board()["meta"]["locked"]["before"])

    def test_lock_names_a_board(self):
        with self.assertRaises(SystemExit):
            run(["lock", self.dir, "both"])


class NoStandIn(unittest.TestCase):
    def test_standin_actor_and_reply_op_are_gone(self):
        b = example()
        with self.assertRaises(sb.OpRefused):
            sb.apply_ops(b, [{"op": "set", "id": "T1", "field": "text", "value": "x"}], "standin")
        with self.assertRaises(sb.OpRefused):
            sb.apply_ops(b, [{"op": "reply", "id": "m1", "text": "hi"}], "session")


class BigBoardAndDrift(Folder):
    def test_sixty_kb_note(self):
        b = self.board()
        b["boards"]["before"]["steps"][0]["text"] = "x" * (70 * 1024)
        with open(os.path.join(self.dir, "board.json"), "w", encoding="utf-8") as fh:
            json.dump(b, fh, ensure_ascii=False)
        code, out, err = run(["canvas", self.dir])
        self.assertEqual(code, 0, out + err)
        self.assertIn("as a Copy block; prefer reading it from the clipboard", out)

    def test_small_board_no_note(self):
        code, out, err = run(["canvas", self.dir])
        self.assertNotIn("as a Copy block", out)

    def test_page_written_by_hand_is_named(self):
        p = os.path.join(self.dir, "canvas.html")
        with open(p, encoding="utf-8") as fh:
            html = fh.read()
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(html.replace("</body>", "<p>typed by hand</p></body>"))
        code, out, err = self.paste(self.block(self.data()["board"]))
        self.assertEqual(code, 0, out + err)
        self.assertIn("differs from the template outside its data block", out)


class HookStubs(unittest.TestCase):
    def test_old_hook_paths_print_empty_json(self):
        for name in ("stop_listen.py", "turn_start.py"):
            p = subprocess.run([sys.executable, os.path.join(ROOT, "studio", "hooks", name)], input='{"x": 1}',
                               capture_output=True, text=True, timeout=20)
            self.assertEqual((p.returncode, p.stdout.strip(), p.stderr), (0, "{}", ""), name)

if __name__ == "__main__":
    unittest.main()
