# Re-home: taking over a leaver's pages

Read this whole file before the first step. Someone who owned a brain has left. On the day it was known, the Chief froze their wiki subtree and the company computer exported it (`breakthrough-company-os`'s `references/someone-leaves.md`, parts 1 and 2). This file is what comes after: the Chief names who takes the pages over, and that person's Session routes them, one page at a time, each with its own Requests row.

Two Sessions use it: **the Chief's** (parts A, C, D) and **the successor's** (part B). An urgent page during the caretaker period uses part E.

Below, `<org>` is `scripts/registry/org.py` and `<wikisync>` is `scripts/wiki-sync/wikisync.py` in the payload of whoever runs the step. Every `<org>` command carries `--profile <p>` and `--lark-bin <bin>` as setup recorded them; the lines below leave that part out. A `REFUSED` or `FAIL` line is followed by a `Next:` line: do exactly that.

## The rules

1. **The pages do not move until they are routed.** The leaver's subtree stays frozen in place. A page moves only when it was approved into the successor's layer, and then at the successor's next closeout push, not before. A retired page is archived where it stands and never moves. A page with pages under it moves last, after every page under it is routed.
2. **One Requests row per page is the ledger**: Kind `Re-home`, assigned to whoever routes that page, its Ref `rehome:<node token>`. Half way through, the open rows are what is left. No other list is kept.
3. **A page is taken over in place**: the same Lark node, so its address, the bots' source links, other brains' links and any open CR keep working. Never a second page beside the old one.
4. **SOP, IT systems, company policy and brand pages may be taken as a batch; methodology only page by page.** A Lesson keeps what happened word for word, signed by the leaver; the successor's yes covers only whether its rule still holds here. A Method or a Playbook is the successor's from their yes on; without it, it is retired. ⛔ Never "accept all" for methodology.
5. **Inherited, not yet reviewed**: a page taken over keeps the leaver's review date and says "Inherited, not yet reviewed" until the successor has truly read it. Only then does the review date change and the line go.
6. **The successor's own page wins**: an inherited page about the same thing does not enter the layer. Its draft stays in `00_Inbox/re-home/` for the successor to copy from; the AI lists where the two differ and ⛔ writes neither. The old page is retired.
7. **Every page coming back from the wiki passes a person before a layer.** `pull` writes a draft into `00_Inbox/re-home/` with every key it cannot know marked `TO FILL`. The successor fills them. ⛔ The AI never fills the frontmatter and never moves a draft into a layer on its own.
8. **Nothing is deleted.** A page nobody takes is retired in place. Pages still unrouted at the deadline fall to the Chief, who takes each into their own brain or retires it; no page is left without an owner. Only the Chief deletes a wiki page, by hand, and never as part of this flow.
9. **Audience: keep it or narrow it.** Wider (management only to a department, one department to another, anything to the whole company) needs the Chief's yes first.

## Before the first step, all four must be true

1. The leaver's Brain Registry row says Left (`<org> mark-left`), and their edit right on their subtree root was taken back in Lark.
2. The export exists: a folder `leavers/<brain>-<date and time>/` with its `manifest.json`, in the backup's local or off-machine folder (`someone-leaves.md`, part 2). If there is none, the Chief has it made first.
3. The successor has a brain in this company: their own subtree root, wiki-sync connected in the company layout (`<wikisync> plan <vault>` prints `adopting`), and the Operations Base shared with them.
4. The Chief has decided who takes which pages: one person for the whole subtree, or a cross-department SOP to the Accountable of that process.

## Part A. The Chief's Session: naming the successor

1. **The date.** The successor is due by the Brain Registry's `Successor due`. To move it, or to change the caretaker: `<org> caretaker --state <state> --brain "<Brain>" --due YYYY-MM-DD [--caretaker <ou_...>]`.
2. **Their right to move pages, in Lark, by hand:** open the leaver's subtree root, Share, add the successor, "can edit", with the sub-pages ticked. `adopt` moves a page and `retire` renames and overwrites one, and both need it; `pull` needs only reading, which the management group already has. Read it back: the successor's name is on the root's list with "can edit".
3. **One row per page.** Open the export's `manifest.json`. For each node whose `kind` is `page`, `other` or `unread` (never `root`, `folder` or `archived`), raise one row:

   ```bash
   python3 <org> request-raise --state <state> --kind Re-home --request "<title>: take it over, retire it or pass it on (from <leaver>)" --assigned-to <ou_ of who routes it> --link <the node's url> --ref rehome:<the node's token>
   ```

   Running it again files nothing twice: an Open row with the same Ref is already there. A row goes to the successor, or to the Accountable of a cross-department process the Chief named. Say the count when done: the rows raised against the manifest's pages.
4. **The topics on the knowledge map** (organization mode, once the map exists): every topic the leaver kept moves to the successor in one step, which writes the leaver as Previous owner and today's date, and reads each row back:

   ```bash
   python3 <payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py --profile <p> move <vault> --state <state> --from <the leaver's ou_> --to <the successor's ou_>
   ```

   A topic that belongs with someone else moves on its own with `--topic "<name>" --to <ou_>`. The successor's next Session open pulls the topics; the pages under them still move one at a time, through this file. With no Knowledge Map yet the script says so in one line, and there is nothing to move.
5. **Tell the successor** in Lark, one line: their Session reads the rows at its start.

## Part B. The successor's Session, one page at a time

At the start, and whenever asked what is left:

```bash
python3 <org> requests --state <state> --mine --json
```

The `Re-home` rows are the pages. Work leaf pages first: a page with pages under it moves last. For each row, open its link with the person and read the page together. Then one of three.

### B1. Take it over

1. **Pull it:** `python3 <wikisync> pull <vault> --node <the row's link>`. The draft lands in `00_Inbox/re-home/<title>.md`: the family read off its wiki folder, the audience off its audience folder, the leaver as `received_from`, the review date kept, every other key `TO FILL`, and a callout saying it is a re-home draft.
2. **Is there a page of yours about the same thing?** Then yours wins (rule 6). Say where the two differ, in a list, and write nothing into either. The person copies what they want into their own page themselves. Go to B2 for the old page; keep the draft in `00_Inbox/re-home/`.
3. **The person completes the draft** (rule 7): every `TO FILL` by them, in their words. An SOP's swimlane map is made again from its step table by the SOP builder. Images and comments the wiki could not carry back are brought back by them or dropped.
4. **The family rule** (rule 4):
   - **SOP, IT systems, brand:** show each completed draft; one yes may cover several of them.
   - **Lesson, Method, Playbook:** through the method builder's "received page" path, one page per yes: `received_from` stays, `confirmed_by_owner` is set on their yes for that page. A Lesson keeps what happened word for word. ⛔ No batch yes, and silence is a no: a draft left unconfirmed stays in `00_Inbox/` and goes to B2 when the person says so.
5. **The audience** (rule 9): the draft's `audience` is what the page had. They may keep it or narrow it. Wider waits for the Chief's yes, then step 7 carries `--chief-approved-widening`.
6. **The review date** (rule 5): if the person has truly read and checked the page now, `last_verified` becomes today and the callout goes. If not, `last_verified` stays as pulled and the callout becomes one line: `> [!note] Inherited from <leaver>, not yet reviewed.` It goes when they have read it, with `last_verified` that day.
7. **Into the layer, then claim the node at once.** On the yes, the note moves from `00_Inbox/re-home/` into its layer folder (its status the family's own, never `re-home draft`). Then, before any push:

   ```bash
   python3 <wikisync> adopt <vault> --node <the row's link> --as "<the note's vault path>" --from "<leaver>"
   ```

   ⚠️ A push between the move and `adopt` publishes the note as a new page beside the old one. `adopt` only queues: the page stays frozen where it is.
8. **The next closeout push** moves it (rule 1): the same node, the same address, into the successor's audience folder; the apps shared on the page itself removed and their folder's shares applied; their note written over it. The push says `adopted N (waiting M)`: a page waiting has pages under it not yet routed, and moves when they are.
9. **Close the row once the push says it moved:**

   ```bash
   python3 <org> request-close --state <state> --id <the row's id> --status Done --outcome "Taken over in place as <the note's vault path>"
   ```

### B2. Retire it

Nobody needs it, or the successor's own page replaces it (rule 6):

```bash
python3 <wikisync> retire <vault> --node <the row's link>
python3 <org> request-close --state <state> --id <the row's id> --status Done --outcome "Retired in place"
```

`retire` titles the page `Archived · ...`, puts a banner on top, removes the apps shared on it, and leaves it where it is, never deleted. When the successor's page replaced it, the Outcome says so with that page's link: "Retired in place; replaced by <link>".

### B3. Pass it on

The page belongs with someone else (another department's process). The successor does not route it and does not raise a row for someone else:

```bash
python3 <org> request-close --state <state> --id <the row's id> --status Declined --outcome "Should go to <name>: <why>"
```

The Chief's Session reads the Outcome and raises a new row for that person (part A step 3, the same Ref: the old row is closed, so a new one may open).

## Part C. The deadline

On the Successor due date the Auditor raises a Request for the Chief when nobody was named. The Chief either moves the date (part A step 1) or names a successor (part A).

When the routing ends with rows still open, or the due date passed with pages unrouted, they fall to the Chief (rule 8). The Chief's Session, for each open `Re-home` row of that brain: close it Declined with the Outcome "Falls to the Chief", raise it again assigned to `me` (part A step 3), then route it in the Chief's own brain, B1 or B2. ⛔ No page is left in a bot-read "company archive"; every page ends in a brain or retired.

## Part D. Closing the hand-over (the Chief's Session)

1. `python3 <org> requests --state <state> --json` shows no open `Re-home` row with a link into the leaver's subtree.
2. In Lark, by hand: take the successor's edit right off the leaver's subtree root (part A step 2). Read it back.
3. What stays, never deleted: the leaver's root, its folders and every page retired in place; their Brain Registry row (Left) and their Staff Roster row (Left); every Requests row. The Auditor goes on watching what is left of the frozen subtree.

## Part E. One urgent page in the caretaker period

The pages stay frozen until a successor is named, except one that is wrong in a way that cannot wait. The caretaker (the Chief unless changed) raises a row for that page assigned to `me` (part A step 3), gives themself nothing extra (the Chief owns every page already), and runs B1 for that page alone in their own brain. Every other page waits for the successor.

## What this file reads from the export

`manifest.json` (`export_version` 1, written by `breakthrough-company-os`'s `handover.py export`): `brain`, `subtree_root`, and in `nodes`, per node: `token`, `kind`, `title`, `url`, `parent`. Rows are raised for the kinds `page`, `other` and `unread`.

## Known limitations

Three parts of this flow have not yet been tried on a real company's Lark, so the first time each runs, read its result back by eye:

1. A successor with "can edit" on the leaver's subtree root (part A step 2): `wiki +move` of a Chief-owned page into their own subtree, and `retire`'s rename and overwrite of one.
2. `adopt` then the next closeout push on a real page: the same address, the bots' links still answer, the app shares reset.
3. The Chief taking the successor's edit back (part D) leaves the pages they moved untouched.
