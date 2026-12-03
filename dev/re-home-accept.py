#!/usr/bin/env python3
"""
re-home-accept.py - acceptance for the re-home flow (HCOS build step 22, Plan R2 to R10, Q11).

WHAT IT CHECKS (no network: org.py's fake lark-cli, wiki-sync's fake provider, throwaway folders)
    Part D, the document (references/re-home.md):
      D1  every <org> and <wikisync> command it gives is a real verb with real flags
          (read off the two scripts' own parsers), and none of them deletes;
      D2  the rules it states: Q11's timing, R3 to R10, the Chief-only steps;
      D3  it reads the export manifest by the names breakthrough-company-os writes;
      D4  the writing rules: lines under 1900 characters, no em dash, no double dash,
          no spaced hyphen in prose.
    Part F, the flow end to end, as the document says it:
      F1  the Chief: mark-left, then one Re-home row per page of the manifest,
          raised again without a second row (R3);
      F2  the successor's Session lists its rows (requests --mine);
      F3  pull: a draft in 00_Inbox/re-home/, received_from, review date kept,
          "Inherited, not yet reviewed", nothing in a layer (R6, R8);
      F4  adopt queues, the page stays frozen until the next push, then moves in
          place, the same node and address (R4, Q11); a parent moves last;
      F5  widening refused without the Chief's yes (R10);
      F6  retire archives in place (R7, R9); the rows closed Done;
      F7  pass on and the deadline: Declined with an Outcome, raised again (R3, R9);
      F8  nothing deleted: every node there, every Requests row there.

    $ python3 dev/re-home-accept.py

EXIT
    0 every check passed · 1 a check failed (each FAIL line says which)
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MSB = REPO / "my-second-brain"
DOC = MSB / "references" / "re-home.md"
ORG = MSB / "scripts" / "registry" / "org.py"
REGISTRY = MSB / "scripts" / "registry" / "registry.py"
WIKISYNC = MSB / "scripts" / "wiki-sync" / "wikisync.py"
FAKE = REPO / "dev" / "fixtures" / "org" / "fake-lark-cli.py"
sys.path.insert(0, str(MSB / "scripts" / "wiki-sync"))
from wikisync import manifest as manifest_mod  # noqa: E402
from wikisync.cli import main as wikisync_main, build_parser as wikisync_parser  # noqa: E402
from wikisync.convert import convert_note  # noqa: E402
from wikisync.providers.fake import FakeProvider  # noqa: E402

FOUNDER, LEAVER, SUCCESSOR, OTHER = "ou_fixture", "ou_lee01", "ou_kim01", "ou_ann01"
WIKI_FOUNDER = "ou_founder"
SOP = "04_Co-Business-Wing/03_SOP"
METH = "04_Co-Business-Wing/04_Methodology"
DOCTRINE = ("# Doctrine\n\n## 4 · Iron laws\n\n1. **Rows stay home.**\n"
            "2. **The publishable layers are written for the team to read.** `03_SOP/` and `04_Methodology/`. Everything else is private by default and stays home: `02_Command-Base/`, `02_Work/`, `Clients/`, `Employees/`.\n")
# The names breakthrough-company-os's handover.py export writes (export_version 1) and this file reads.
MANIFEST_READS = ("export_version", "brain", "subtree_root", "nodes", "token", "kind", "title", "url", "parent")
ROW_KINDS = ("page", "other", "unread")
NOT_ROW_KINDS = ("root", "folder", "archived")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, "" if cond else ": %s" % str(detail)[:600]))


# [part D]

def org_verbs():
    """{verb: {flags}} read off org.py's own parser (its --help output)."""
    out = subprocess.run([sys.executable, str(ORG), "--help"], capture_output=True, text=True).stdout
    verbs = re.search(r"\{([a-z,-]+)\}", out).group(1).split(",")
    table = {}
    for v in verbs:
        h = subprocess.run([sys.executable, str(ORG), v, "--help"], capture_output=True, text=True).stdout
        table[v] = set(re.findall(r"(--[a-z-]+)", h))
    return table


def wikisync_verbs():
    p = wikisync_parser()
    sub = [a for a in p._actions if a.__class__.__name__ == "_SubParsersAction"][0]
    return {v: {o for a in sp._actions for o in a.option_strings} for v, sp in sub.choices.items()}


def commands(text, tool):
    """Every '<tool> <verb> ...' the document gives, in code blocks and in backticks."""
    found = []
    for m in re.finditer(r"%s\s+([a-z][a-z-]+)((?:[^`\n])*)" % re.escape(tool), text):
        found.append((m.group(1), set(re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", m.group(2)))))
    return found


def part_d():
    text = DOC.read_text(encoding="utf-8")
    ov, wv = org_verbs(), wikisync_verbs()
    bad = []
    used = set()
    for tool, table in (("<org>", ov), ("<wikisync>", wv)):
        for verb, flags in commands(text, tool):
            used.add((tool, verb))
            if verb not in table:
                bad.append("%s %s: no such verb" % (tool, verb))
            elif flags - table[verb] - {"--profile", "--lark-bin"}:
                bad.append("%s %s: %s not a flag of it" % (tool, verb, sorted(flags - table[verb])))
    check("D1 every <org> and <wikisync> command in re-home.md is a real verb with real flags", not bad and len(used) >= 8, (bad, sorted(used)))
    need = {("<org>", v) for v in ("request-raise", "request-close", "requests", "caretaker")} | \
           {("<wikisync>", v) for v in ("pull", "adopt", "retire")}
    check("D1 it routes through step 11's and step 13's verbs: request-raise, request-close, requests, caretaker, pull, adopt, retire",
          need <= used, sorted(need - used))
    blocks = re.findall(r"```(?:bash)?\n(.*?)```", text, re.S)
    destructive = [b for b in blocks if re.search(r"\brm\b|delete|--delete-removed|DROP|\bdel\b", b)]
    check("D1 no code block deletes anything (a page, a row, a file)", not destructive, destructive)
    rules = [("Q11 frozen in place", "stays frozen in place"), ("Q11 moves at the next closeout push", "next closeout push"),
             ("Q11 retired pages archived where they stand", "archived where it stands"), ("Q11 a parent moves last", "moves last"),
             ("R3 one Requests row per page", "One Requests row per page"), ("R3 the Ref", "rehome:<the node's token>"),
             ("R4 in place, same address", "same address"), ("R5 methodology page by page, never accept all", "Never \"accept all\""),
             ("R6 inherited, not yet reviewed", "Inherited from <leaver>, not yet reviewed"),
             ("R7 the successor's own page wins", "own page wins"), ("R8 the AI never fills the frontmatter", "never fills the frontmatter"),
             ("R9 nothing deleted; unrouted pages fall to the Chief", "Falls to the Chief\""),
             ("R10 wider needs the Chief's yes", "--chief-approved-widening"),
             ("R2 the caretaker's urgent page", "Part E. One urgent page"),
             ("the successor's edit on the leaver's root, given and taken back by hand", "take the successor's edit right off")]
    missing = [n for n, s in rules if s not in text]
    check("D2 re-home.md states Q11's timing and R2 to R10 (%d rules)" % len(rules), not missing, missing)
    check("D2 mark-left and caretaker are step 11's verbs, the Chief's", "<org> mark-left" in text and "<org> caretaker" in text)
    check("D3 it reads the export manifest by the names breakthrough-company-os writes",
          all("`%s`" % n in text for n in MANIFEST_READS[1:]) and all("`%s`" % k in text for k in ROW_KINDS + NOT_ROW_KINDS),
          [n for n in MANIFEST_READS[1:] + ROW_KINDS + NOT_ROW_KINDS if "`%s`" % n not in text])
    long_lines = [i for i, line in enumerate(text.splitlines(), 1) if len(line) > 1900]
    prose, inside = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            inside = not inside
            continue
        bare = re.sub(r"`[^`]*`", "", re.sub(r"^\s*([-*]|\d+\.) ", "", line))
        if not inside and re.search(r"—|–| - |(?<![-\w])--(?![-\w])", bare):
            prose.append(i)
    check("D4 lines under 1900 characters; no em dash, double dash or spaced hyphen in prose", not long_lines and not prose, (long_lines, prose))
    this = Path(__file__).read_text(encoding="utf-8")
    check("D4 this file's lines are under 1900 characters", max(len(x) for x in this.splitlines()) < 1900)


# [part F]

class Org:
    def __init__(self, tmp):
        self.tmp = tmp
        self.env = dict(os.environ, FAKE_LARK_STATE=os.path.join(tmp, "lark.json"))
        for k in list(self.env):
            if k.startswith("FAKE_") and k != "FAKE_LARK_STATE":
                self.env.pop(k)
        self.state = os.path.join(tmp, "registry-state.json")

    def run(self, script, *args, me=None):
        e = dict(self.env)
        if me:
            e["FAKE_ME"] = me
        p = subprocess.run([sys.executable, str(script), "--lark-bin", str(FAKE)] + list(args), capture_output=True, text=True, env=e)
        return p.returncode, p.stdout + p.stderr

    def org(self, *args, me=None):
        return self.run(ORG, *args, me=me)

    def rows(self):
        st = json.loads(Path(self.state).read_text())
        lark = json.loads(Path(self.env["FAKE_LARK_STATE"]).read_text())
        t = lark["bases"][st["operations_base"]["token"]]["tables"][st["operations_tables"]["requests"]]
        return {k: v for k, v in t["records"].items()}

    def brain(self, name):
        st = json.loads(Path(self.state).read_text())
        lark = json.loads(Path(self.env["FAKE_LARK_STATE"]).read_text())
        rows = lark["bases"][st["registry_base"]["token"]]["tables"][st["tables"]["brain"]]["records"].values()
        return [r for r in rows if r.get("Brain") == name][0]


class Wiki:
    """The successor's vault and the shared fake wiki, wiki-sync run in process."""

    def __init__(self, tmp):
        self.vault = os.path.join(tmp, "kim-vault")
        self.dir = os.path.join(tmp, "wiki")
        self.write("99_Meta/structure-doctrine.md", DOCTRINE)
        self.write(SOP + "/Own.md", "---\ntype: sop\nowner: Kim\naudience: Whole company\nlast_verified: 2026-11-01\n---\n# Own SOP\n\nMine.\n")
        code, out, err = self.cli("init", self.vault, "--provider", "fake", "--space-id", "123", "--base-url", "https://example.larksuite.com",
                                  "--roots", SOP + "," + METH, "--owner-name", "Kim Lead", "--chief-id", WIKI_FOUNDER, factory=False)
        assert code == 0, err
        self.fake = FakeProvider(manifest_mod.load(self.vault), log=lambda m: None, dir=self.dir)

    def write(self, rel, text):
        full = os.path.join(self.vault, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def cli(self, *argv, factory=True):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = wikisync_main(list(argv), provider_factory=(lambda m, v: self.fake) if factory else None)
        return code, out.getvalue(), err.getvalue()

    def page(self, title, body, author="Lee"):
        xml, _ = convert_note("---\nowner: %s\nlast_verified: 2026-09-01\n---\n# %s\n\n%s\n" % (author, title, body), title, author,
                              "abcdefabcdef", today="2026-09-02")
        return xml


def seed_leaver(w):
    """Lee's frozen subtree: Chief-owned, the successor given can edit on its root (part A step 2)."""
    f = w.fake
    n = {}
    n["root"] = f.seed_node("Lee's brain", owner=WIKI_FOUNDER, self_perm="edit")
    n["whole"] = f.seed_node("Whole company", n["root"], owner=WIKI_FOUNDER, self_perm="edit")
    n["sop"] = f.seed_node("SOP", n["whole"], owner=WIKI_FOUNDER, self_perm="edit")
    n["quote"] = f.seed_node("Quote SOP", n["sop"], owner=WIKI_FOUNDER, self_perm="edit", content=w.page("Quote SOP", "1. Ask.\n2. Price."))
    n["rush"] = f.seed_node("Rush quotes", n["quote"], owner=WIKI_FOUNDER, self_perm="edit", content=w.page("Rush quotes", "Same day."))
    n["oldflow"] = f.seed_node("Old flow", n["whole"], owner=WIKI_FOUNDER, self_perm="edit", content=w.page("Old flow", "Gone."))
    n["mgmt"] = f.seed_node("Management only", n["root"], owner=WIKI_FOUNDER, self_perm="edit")
    n["methods"] = f.seed_node("Methods", n["mgmt"], owner=WIKI_FOUNDER, self_perm="edit")
    n["pricing"] = f.seed_node("Pricing method", n["methods"], owner=WIKI_FOUNDER, self_perm="edit", content=w.page("Pricing method", "Margin first."))
    n["handmade"] = f.seed_node("Hand made", n["whole"], owner=WIKI_FOUNDER, self_perm="edit", content="<p>by hand</p>")
    return n


def manifest_for(n, fake):
    """The export manifest as handover.py export writes it (export_version 1)."""
    kinds = {"root": "root", "whole": "folder", "sop": "folder", "mgmt": "folder", "methods": "folder", "quote": "page", "rush": "page",
             "oldflow": "page", "pricing": "page", "handmade": "other"}
    nodes = [{"token": n[k], "parent": fake.nodes[n[k]]["parent"], "title": fake.nodes[n[k]]["title"], "kind": kinds[k],
              "url": fake.nodes[n[k]]["url"]} for k in kinds]
    return {"export_version": 1, "brain": "Lee", "subtree_root": n["root"], "complete": True, "nodes": nodes}


def raise_rows(o, manifest, assign):
    """Part A step 3, as the Chief's Session runs it: one row per page, other and unread node."""
    codes = []
    for node in manifest["nodes"]:
        if node["kind"] not in ROW_KINDS:
            continue
        codes.append(o.org("request-raise", "--state", o.state, "--kind", "Re-home", "--request",
                           "%s: take it over, retire it or pass it on (from Lee)" % node["title"], "--assigned-to", assign(node),
                           "--link", node["url"], "--ref", "rehome:%s" % node["token"])[0])
    return codes


def row_of(o, token):
    return [(k, v) for k, v in o.rows().items() if v.get("Ref") == "rehome:%s" % token]


def part_f():
    with tempfile.TemporaryDirectory() as tmp:
        o = Org(tmp)
        for args in (("create", "--company", "ZZ Co", "--state", o.state), ("add-registry", "brain", "--state", o.state),
                     ("add-registry", "staff", "--state", o.state)):
            code, out = o.run(REGISTRY, *args)
            assert code == 0, out
        assert o.org("add-operations", "--state", o.state)[0] == 0
        o.org("brain-add", "--state", o.state, "--brain", "Fay", "--person", "me", "--role", "Chief")
        o.org("brain-add", "--state", o.state, "--brain", "Lee", "--person", LEAVER, "--role", "Lead",
              "--subtree-root", "https://example.larksuite.com/wiki/ROOTlee")
        code, out = o.org("mark-left", "--state", o.state, "--brain", "Lee", "--edit-taken-back", "--on", "2026-11-19")
        b = o.brain("Lee")
        check("F1 the Chief marks Lee Left (step 11's verb): the Chief caretaker, a successor due 30 days on",
              code == 0 and b.get("Status") == ["Left"] and b.get("Successor due", "").startswith("2026-12-19"), out[-300:])

        w = Wiki(tmp)
        code, out, err = w.cli("push", w.vault)
        assert code == 0, out + err
        n = seed_leaver(w)
        manifest = manifest_for(n, w.fake)
        codes = raise_rows(o, manifest, lambda node: SUCCESSOR)
        pages = [x for x in manifest["nodes"] if x["kind"] in ROW_KINDS]
        rows = [v for v in o.rows().values() if v.get("Kind") == ["Re-home"]]
        check("F1 one Re-home row per page of the manifest (R3): assigned, linked, Ref rehome:<token>; folders and the root get none",
              codes == [0] * len(pages) and len(rows) == len(pages) == 5
              and all([x.get("id") for x in r.get("Assigned to", [])] == [SUCCESSOR] and r.get("Link", "").startswith("https://") for r in rows)
              and not row_of(o, n["whole"]) and not row_of(o, n["root"]), rows)
        raise_rows(o, manifest, lambda node: SUCCESSOR)
        check("F1 running part A step 3 again files nothing twice (the Ref)", len([v for v in o.rows().values() if v.get("Kind") == ["Re-home"]]) == 5)

        code, out = o.org("requests", "--state", o.state, "--mine", "--json", me=SUCCESSOR)
        mine = json.loads(out).get("open", []) if code == 0 else []
        check("F2 the successor's Session lists its five Re-home rows (requests --mine)", len([r for r in mine if r["kind"] == "Re-home"]) == 5, out[-300:])

        # B1. Pull the leaf, complete it, then take the parent first to show it waits: a parent moves last.
        code, out, err = w.cli("pull", w.vault, "--node", w.fake.nodes[n["rush"]]["url"])
        draft = os.path.join(w.vault, "00_Inbox", "re-home", "Rush quotes.md")
        text = open(draft, encoding="utf-8").read() if os.path.exists(draft) else ""
        check("F3 pull: a draft in 00_Inbox/re-home/, the leaver as received_from, the review date kept, Inherited, not yet reviewed (R6, R8)",
              code == 0 and "received_from: Lee\n" in text and "last_verified: 2026-09-01\n" in text and "Inherited, not yet reviewed" in text
              and 'owner: "TO FILL"' in text and "type: sop\n" in text and "audience: Whole company\n" in text, out + err + text[:400])
        check("F3 pull changes nothing in the wiki and puts nothing in a layer",
              w.fake.nodes[n["rush"]]["parent"] == n["quote"] and not os.path.exists(os.path.join(w.vault, *SOP.split("/"), "Rush.md")))
        # The person completes the parent and says yes: into the layer, the callout one line (B1 step 6).
        w.write(SOP + "/Quote.md", "---\ntype: sop\nowner: Kim\naudience: Whole company\nreceived_from: Lee\nlast_verified: 2026-09-01\n---\n"
                "# Quote SOP\n\n> [!note] Inherited from Lee, not yet reviewed.\n\n1. Ask.\n2. Price.\n")
        url_before = w.fake.nodes[n["quote"]]["url"]
        code, out, err = w.cli("adopt", w.vault, "--node", url_before, "--as", SOP + "/Quote.md", "--from", "Lee")
        check("F4 adopt queues the page; it stays frozen where it is until the next push (Q11)",
              code == 0 and "next closeout push" in out and w.fake.nodes[n["quote"]]["parent"] == n["sop"], out + err)
        code, out, err = w.cli("push", w.vault)
        check("F4 the closeout push leaves the parent where it is while a page under it is not routed (a parent moves last)",
              code == 0 and "waiting 1" in out and w.fake.nodes[n["quote"]]["parent"] == n["sop"], out + err)
        w.write(SOP + "/Rush.md", "---\ntype: sop\nowner: Kim\naudience: Whole company\nreceived_from: Lee\nlast_verified: 2026-09-01\n---\n"
                "# Rush quotes\n\n> [!note] Inherited from Lee, not yet reviewed.\n\nSame day, Kim's way.\n")
        code, out, err = w.cli("adopt", w.vault, "--node", w.fake.nodes[n["rush"]]["url"], "--as", SOP + "/Rush.md", "--from", "Lee")
        for _ in range(2):
            code, out, err = w.cli("push", w.vault)
        m = manifest_mod.load(w.vault)
        check("F4 once the page under it is taken, both move in place: the same nodes, the same address, under the successor's folder (R4)",
              code == 0 and w.fake.ancestors(n["quote"]) == ["SOP", "Whole company", "Kim Lead's brain"]
              and w.fake.ancestors(n["rush"])[-1] == "Kim Lead's brain" and m.pages[SOP + "/Quote.md"].node_token == n["quote"]
              and m.pages[SOP + "/Rush.md"].node_token == n["rush"] and w.fake.nodes[n["quote"]]["url"] == url_before
              and "Inherited from Lee, not yet reviewed" in w.fake.nodes[n["quote"]]["content"] and not m.adopting, out + err)
        for key in ("rush", "quote"):
            rid = row_of(o, n[key])[0][0]
            o.org("request-close", "--state", o.state, "--id", rid, "--status", "Done", "--outcome", "Taken over in place", me=SUCCESSOR)

        # R10: a management-only method made whole company, without and with the Chief's yes.
        w.cli("pull", w.vault, "--node", w.fake.nodes[n["pricing"]]["url"])
        w.write(METH + "/Pricing.md", "---\ntype: method\nlane: x\nstatus: active\nconfirmed_by_owner: true\nreceived_from: Lee\n"
                "audience: Whole company\n---\n# Pricing method\n\nMargin first.\n")
        code, out, err = w.cli("adopt", w.vault, "--node", w.fake.nodes[n["pricing"]]["url"], "--as", METH + "/Pricing.md")
        check("F5 a wider audience than the page had is refused without the Chief's yes (R10)", code != 0 and "Chief" in err, out + err)
        code, out, err = w.cli("adopt", w.vault, "--node", w.fake.nodes[n["pricing"]]["url"], "--as", METH + "/Pricing.md",
                               "--chief-approved-widening")
        check("F5 with the Chief's yes it is queued, and the yes recorded", code == 0
              and manifest_mod.load(w.vault).adopting[METH + "/Pricing.md"].widening == "yes", out + err)

        # B2: retire Old flow in place.
        code, out, err = w.cli("retire", w.vault, "--node", w.fake.nodes[n["oldflow"]]["url"])
        check("F6 retire archives in place: titled Archived ·, the same parent, still there (R9)",
              code == 0 and w.fake.nodes[n["oldflow"]]["title"] == "Archived · Old flow" and w.fake.nodes[n["oldflow"]]["parent"] == n["whole"], out + err)
        rid = row_of(o, n["oldflow"])[0][0]
        code, out = o.org("request-close", "--state", o.state, "--id", rid, "--status", "Done", "--outcome", "Retired in place", me=SUCCESSOR)
        check("F6 the rows of routed pages are closed Done with an Outcome", code == 0 and all(
            row_of(o, n[k])[0][1].get("Status") == ["Done"] for k in ("rush", "quote", "oldflow")), out)

        # B3 pass on, then the Chief raises it for the right person; C the deadline for the rest.
        rid = row_of(o, n["handmade"])[0][0]
        code, out = o.org("request-close", "--state", o.state, "--id", rid, "--status", "Declined", "--outcome", "Should go to Ann: it is Ops",
                          me=SUCCESSOR)
        raise_rows(o, {"nodes": [x for x in manifest["nodes"] if x["token"] == n["handmade"]]}, lambda node: OTHER)
        both = row_of(o, n["handmade"])
        check("F7 pass on: Declined with who should take it, then a new row for that person, the same Ref (R3)",
              code == 0 and len(both) == 2 and sorted(v.get("Status")[0] for _, v in both) == ["Declined", "Open"]
              and [x.get("id") for x in [v for _, v in both if v.get("Status") == ["Open"]][0].get("Assigned to", [])] == [OTHER], both)
        rid = row_of(o, n["pricing"])[0][0]
        o.org("request-close", "--state", o.state, "--id", rid, "--status", "Declined", "--outcome", "Falls to the Chief")
        raise_rows(o, {"nodes": [x for x in manifest["nodes"] if x["token"] == n["pricing"]]}, lambda node: "me")
        opened = [v for _, v in row_of(o, n["pricing"]) if v.get("Status") == ["Open"]]
        check("F7 the deadline: an unrouted page falls to the Chief, Declined then raised again to the Chief (R9)",
              len(opened) == 1 and [x.get("id") for x in opened[0].get("Assigned to", [])] == [FOUNDER], row_of(o, n["pricing"]))

        check("F8 nothing in the wiki was deleted: every node of Lee's subtree is still there",
              all(t in w.fake.nodes for t in n.values()) and not w.fake.calls_of("delete"))
        check("F8 no Requests row was removed: 5 raised, 2 raised again, 7 rows", len(o.rows()) == 7, len(o.rows()))


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    part_d()
    part_f()
    failed = [r for r in results if not r[1]]
    print("re-home-accept: %d checks, %d passed, %d failed" % (len(results), len(results) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
