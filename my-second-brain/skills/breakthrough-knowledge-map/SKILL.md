---
name: breakthrough-knowledge-map
description: >
  Lay out who in the company keeps which part of its shared knowledge, in one
  guided sitting with the Chief that leaves one map everyone reads the same
  way: one row per topic (its home folder, its keeper, who reads it, what the
  SOPs still need), in the registry's Knowledge Map, and each Lead's second
  brain told what is theirs. Runs after the SOPs exist, in a company with a
  second person (organization mode). Use when the Chief says "knowledge
  map", "who writes which part of the wiki", "divide up the knowledge base",
  "assign topics", "知识地图", "知识库谁负责哪一块", "分配主题",
  "主管负责哪几个主题", when go-organization reaches the knowledge map sitting,
  when a Lead joins or leaves and topics move ("hand <name>'s topics to
  <name>", "把他的主题交给..."), and when the Chief wants to see what is
  missing ("what pages are still missing", "知识库缺什么"). NOT for writing the
  pages themselves (their own skills), NOT the wiki push (breakthrough-wiki-sync),
  NOT an SOP (breakthrough-sop-builder), and not for a company of one.
---

# Breakthrough Knowledge Map

**The one job: the Chief decides, once and then whenever people or topics change, who keeps which part of the company's knowledge, and every brain follows that decision without being told twice.**

The Chief does not know at the start what the knowledge base should hold. The SOPs do: every step's `Read first` column names the pages a person needs before doing that step. So this sitting runs after the SOPs exist and starts from what they cite, then offers a starter list for the rest.

**A topic is its home folder.** Pages belong to the topic whose home folder holds them; nothing is tagged. The map lives in one place, the `Knowledge Map` table of the registry Base, written only by the Chief's Session through the script below. Every Lead reads it with the registry view share they already have, and their Session pulls their own slice at Session open into `99_Meta/knowledge-assignment.md`, which wiki-sync then follows.

## Solo mode: one line, then stop

Read `company_mode:` in `99_Meta/bootstrap-progress.md`. Anything but `organization`: say in one line that the knowledge map needs a second person and starts the day the company goes organization (the SOPs keep collecting their Read first pages meanwhile, so nothing is lost), and stop. ⛔ No table, no file, no question.

## The tool

`<payload>` is the installed `my-second-brain` folder (`~/.claude/skills/my-second-brain/` on a global install). ⛔ If `<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py` is not there, the installed `my-second-brain` is older than this skill: say so and stop. Paths and the profile come from `99_Meta/bootstrap-progress.md` (`registry_state:`, `lark_profile:`, `lark_bin:`).

```bash
python3 "<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py" needs "<vault>"
python3 "<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py" --profile <p> set "<vault>" --state <s> --topic "<name>" [--home <folder>] [--audience "<who>"] [--owner me|ou_...] [--status Wanted|"Being written"|Live|Dropped] [--want "<page>"]... [--kind Outside --where "<system and link>" --who-may-see "<who, and how>"]
python3 "<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py" --profile <p> move "<vault>" --state <s> (--topic "<name>" | --from <ou_...>) --to <me|ou_...>
python3 "<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py" --profile <p> print "<vault>" --state <s>
python3 "<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py" --profile <p> pull "<vault>" --state <s>
```

`needs` reads the SOPs only (no Lark). `set` keeps or changes one topic and reads it back; `Needed by` (which SOPs, how many steps) is worked out from the SOPs, never typed. `move` hands topics over, writing Previous owner and the date. `print` writes `99_Meta/Knowledge-Map.md` and prints the gaps. `pull` is the Session-open read. A person is `me` or an open_id (`ou_...`), never a guessed name: look it up with lark-cli contact first. ⛔ Never edit the table in Lark by hand, and never hand-edit either generated file.

## The sitting

1. **The table, once.** If `print` says there is no Knowledge Map yet, run `python3 "<payload>/scripts/registry/registry.py" --profile <p> add-registry knowledge --state <s>`, then go on.
2. **What the SOPs need, first.** Run `needs`. Read the missing pages out loud, most needed first ("three steps of two SOPs need a price list nobody has written"). Group them into topics with the Chief: each missing page goes under one topic with `--want`.
3. **Then the starter list.** Walk [references/default-map.md](references/default-map.md) in its order, skipping what step 2 already covered. For each topic the Chief says one of three things:
   - **Keep:** `set` it with its home folder, keeper and default audience (the suggestions in the list, changed to their words). The keeper is the Chief unless they name a Lead.
   - **Not us:** `set ... --status Dropped`. The row stays, so it is never offered as new again.
   - **Later:** write nothing; it comes back at the next sitting.
4. **Outside knowledge.** Ask once what the team uses that lives outside any brain (a drive folder of decks, a photo library). Each is an Outside row: where it is, who keeps it, who may see it and how access is given there. ⛔ Never its contents, a listing, customer names, or anything that works as a key (the script refuses a password or a link carrying a key).
5. **Read the map back.** Run `print` and read the gaps: a topic with no keeper, a keeper marked Left, missing pages ranked by how many steps need them, and each brain's last push. Each Lead sees their own share at their next Session open.

**Reopen the sitting when people or topics change:** a Lead joins (after the ticket, give them their topics), a Lead leaves (`move --from <leaver> --to <successor>`, the re-home reference's first step), the SOPs change what they cite, or the Chief wants to rename, add or drop a topic. The weekly maintenance runs `print` once so the Chief sees the gaps; it changes nothing.

## What follows from the map, without this skill

- **A Lead's Session open** runs `pull`: the Lead's Session knows their topics, where to write each page and the default audience. A page written outside those folders still goes up; wiki-sync names it and files one Request to the Chief. A topic handed to someone else is skipped by the old keeper's push from the next pull on; the new keeper takes each page over with wiki-sync's `pull` and `adopt`.
- **The push** happens at closeout and at Session open when it is due (wiki-sync, `push --if-due 20`). No background job.
- **The SOP Builder** suggests the maintainer of a new SOP from the topic its folder belongs to.

## Rules

- ⛔ Only the Chief's Session writes the map (the script refuses a joiner's state). A Lead who wants a change raises a Request; the Chief rules in the next sitting.
- ⛔ A row is never deleted. Dropped keeps it; a hand-over keeps the previous keeper and the date.
- ⛔ A home folder is always inside a publishable layer (`03_SOP`, `04_Methodology`, `01_Assets/IT-Systems`, `01_Assets/Company-Policies`, an own `<Brand>-Brand-Assets`); private rooms (`Employees/`, `Clients/`, `Company-Docs/`) are never a topic's home.
- The map says where knowledge lives and who keeps it. It never copies a page's words, and it never decides who may read a page: that is the page's own `audience:`, which may be narrower than the topic's default (wider follows the usual widening rule).
