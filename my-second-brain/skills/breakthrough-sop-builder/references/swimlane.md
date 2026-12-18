# The swimlane picture

Loaded at **stage 3 (Map)** and **stage 4 (Revise)**, and used again at **stage 5** to draw the After. One picture with **two boards and a toggle**: the **Before** board (today, drawn at stage 3 and changed through stage 4) and the **After** board (the decided new way, drawn at stage 5). During the sitting it is the **canvas**: `canvas.html` in the working folder, the page the owner opens by double click and plays on, with `board.json` behind it as the living draft. At the finish `scripts/sopflow.py render` writes the same page, read-only, as `flow.html` in the closet folder next to the canonical md, with `board.json` filed beside it.

The picture has two authors, and neither of them types the colour. **The board's content** comes from the owner and from you: rows, columns, the steps with their words, what each step writes and reads, the hand-offs. He changes it on the canvas and hands it back with Copy (`sopboard.py canvas-in`); you change it with `sopboard.py apply`. **Everything computed is drawn by scripts**: on the After board the hand badges, the yellow tags, the record boxes and the write, sync and channel lines, the "changes in the After" and "same as today" marks on both boards, the machinery strip, the built count, the landed count, and the whole Master Table view. The findings (from `sopboard.py lint` and `references/rules.json`) are never drawn: you raise them in the conversation (SKILL.md, the canvas section). ⛔ Nobody types any of it, and nobody edits `board.json` or `canvas.html` by hand.

Why two boards and not one picture with the design painted over today: an overlay can only say "this step is now done by a machine". It cannot draw a step deleted, a step given to someone else, or two steps swapped, and those are exactly the changes the lower half produces.

Three anchors, in order of authority: the invariants govern what the picture **means**, the board and the page govern what it **holds and shows**, the redraw rules govern how it **survives iteration**.

---

## 1. Invariants

These are not style preferences. Break one and the picture stops being the thing both sides can point at.

**A row is a person.** One row per named human or role that touches the flow. Not a department, not a system, not "the office". If the owner says "the office handles it", ask once for the name. A row nobody owns is one of the things this picture exists to expose. A step always sits in a person's row, and that row is its R; on the After, a step a machine does sits in the row of the person who presses its Confirm card.

**A column is a stage.** A stage is a chunk of the flow with a name the owner already uses out loud (Enquiry, Quote, Build, Handover). Four to six columns is the working range. Past seven, the picture can no longer be read in one look, and one look was its only advantage over prose.

**An arrow that crosses rows is a handoff.** Inside one row, consecutive steps are just sequence and carry little information. The moment a line leaves one row and lands in another, work changed hands, and that is where things get dropped. Handoffs are the load bearing content of the whole picture. A hand-off that crosses rows says what it goes through (its `via`: "the shop WhatsApp", "a slip on the counter"); the linter notes one that does not.

**Below the people, a Systems band: a row is a place where records live, never a person.**

- **On the Before board** the band is today: one row per place records live now (the Excel order book, the accounting software, a paper book, a WhatsApp group), each a system row of kind `today`, named in the owner's words. This holds without a vault too.
- **On the After board** a system row has one of four kinds: the **Data Hub** (`data-hub`, always the first row), **outside software** that issues records (`outside`), a **Channel** (`channel`: a WhatsApp group, a chat), and an **Intake Table** a form fills (`intake`). Channels and Intake Tables hold no records. A record's boxes are never drawn by hand: the page draws its home box in the row where it is born and the column of the step that creates it, a changed box for each later step that changes it, and a copy box in the Data Hub row when it is copied in. **Without a vault** the After band has no Data Hub row and no copies: one row per place records will live in the new way, as the owner names them.

**Every step says which system the work lands in.** Order book, job card, a chat thread, a spreadsheet, somebody's memory: on the Before it is the step's `system`. Where a step looks something up today (it opens the order book before it acts), that system goes in its `reads_from`, a list of system lane ids; the page draws it as its own box in that row, under the step's column, with a dashed arrow from the box into the card. It is a Before field only: an After step reads records. "Nowhere" is a legal and valuable answer: write `nowhere written down` rather than leaving it blank, because that is exactly what the lower half is built to bite.

**Exceptions never go on the main line.** "If Ben is on leave the owner does it himself" is a branch, not the flow. Draw the branches and the picture turns to spaghetti, and a spaghetti picture has lost the only thing it had. Keep a running list of exceptions as they come up, on the board's `meta` as `special_cases` (a `set` with the whole list, only you), tell the owner where they went, and it prints as `## Special cases`. ⛔ Do not open another file for them.

> The one backward line allowed on the main picture is a **rework loop** that is part of the normal flow (a check that sends the job back a step, every time it fails, for everyone). It is a hand-off of kind `rework`, drawn dashed, and it does not count for the step order. Anything conditional on a particular person, a mood, or a rare customer is an exception, not a loop.

**The status line has exactly two legal values**, and the printer writes it, never a person:

- `DRAFT · <date>` while the map is printed from `draft.md`
- `Final · the canonical SOP is the md next door: <process-name>.md` once it is printed from the filed note

**Empty cells are information.** Never compress the grid to squeeze them out. A person who is empty in three stages out of four, or a stage where every card sits in one row, is precisely what the owner is meant to see.

**A picture wider than the screen has to say it is wider than the screen.** The board scrolls sideways on purpose, but a column sliced off at the right edge reads exactly like the end of the process. So the right edge of the board carries a fade that shows only while there is more content to the right of it, and clears once the board is scrolled to the end. The page does this itself. Without it the owner approves a flow he has seen two thirds of, and the lower half gets handed a picture nobody actually read.

**The frame is English, the words on the cards are the owner's.** The frame is what the file is made of: ids, field names, the closed words, the status line, the legend. It stays English whatever language the room is speaking. The content is what the cards say, step text and stage headers, and it goes down exactly as the owner says it, in his language. This picture ends up in front of the person who does the work, and a step tidied into better English is a step they have to translate back before they can follow it. (Row labels are people's names, so they are simply whatever those people are called.)

**The Before is today, the After is the decided new way.** A Before step says what the person does now ("types the order into the Excel order book"), whatever the After says. An After step that does not change carries the Before's words exactly, R included, so the map can mark it "same as today"; the Before steps still to change carry "changes in the After". An After step with today's words whose hand is a machine not built yet is not the same as today: the map marks it "same words, waiting on machine N", on both boards, until the registry reads that machine as built. The difference between the two boards is the list of what is still to land, which is the point of drawing both. Keep the two boards' rows and columns in the same order wherever the After allows it, so toggling between them shows what moved and nothing else.

**Do not annotate the picture with your own conclusions.** The layout surfaces things on its own: three unrelated jobs all recorded in one order book, or a whole stage where nobody but the owner appears. Note what you notice and keep it to yourself. The lower half reads the Before with fresh eyes, and a finding the owner hears from an independent reader lands far harder than one you wrote onto the board yourself. The linter's findings are not your annotation: they are rules, so you raise each one in the conversation as the rule it is, with its own `why` sentence (SKILL.md, the canvas section).

---

## 2. The board and the page

**The board** is `board.json` in the working folder, one file holding both boards, its shape fixed by `canvas/board.schema.json`. `sopboard.py new <folder> --mode vault` (or `no-vault`) creates it the first time, with empty boards. What you put on it, through `sopboard.py apply`:

- **Rows** (`add-lane`): a person row for each person (`kind: person`; its `role` set by you from the person's `Company role:` line, never on the page), and a system row for each place records live (`kind: system`, `sys` one of `today` on the Before, `data-hub`, `outside`, `channel`, `intake` on the After; an `outside` row with a vault carries its `IT-Systems/` page as `it_page`).
- **Columns** (`add-stage`), in flow order.
- **Steps** (`add-step` into a person row and a column, then `set` on its fields): `text` (the owner's words), `A`, `C`, `I` (a dash when nobody), `done`, `read_first` (the card shows it as a book and the page's name); on the Before where its work lands, `lands_in` (a list of system lane ids: the page draws one box per step in each of those rows, under the step's own column, each with its own dashed line, and the script writes the row names into `system`) or, when no row fits, `system` as words, and what it looks up, `reads_from`; on the After its `hand`, `hand_name`, `batch`, `writes`, `reads`, `class`, `approve_rule` and `menu_action`, as [data-flow.md](data-flow.md) says. Always write `A` on the step, the owner's name included: the printer prints it as it stands.
- **Hand-offs** (`link`), from step to step, with `via` and `kind` (`handoff` or `rework`).
- **Records** (`add-record`, After only; you add them at stage 6, and the owner may also add and change them on the canvas: name, home, route, and which steps create, change or read each) and **gaps today** (`add-gap`, Before only). A record's name is the join key of the tables, so it is unique and holds no comma, semicolon, bracket or pipe. When no route is named it follows the home (`-` in the Data Hub, `unknown` elsewhere, `none` without a vault), and moving a record into or out of the Data Hub moves its route the same way unless the same call sets one. Removing a record a step still uses needs the owner's yes in the chat first, then `apply --pressed` (on the canvas he removes one with one confirm, and undo brings it back).
- **Column widths** (`resize`, `{"op":"resize","board":...,"stage":...,"width":244 to 640 or null}`): only how wide a stage is drawn, kept in `layout.width` and carried into the filed map; no printer reads it.
- `Trigger`, `Finished when`, the title, the owner's row, the stage and the three lists (`only_owner`, `special_cases`, `unresolved`, each as a whole list) are `set` on `meta`, by you only.
- **The After's start** (`seed-after`, once, while the After is empty): a copy of the Before's people's rows with their ids, its stages, steps and hand-offs. A person's row keeps one id on both boards, so a `role` set on it applies to both.

Without a vault the board refuses every machine word: no `data-hub` row, every hand `-`, every route `-` or `none`, no roles, no menu action.

**The tables are printed from the board.** `sopboard.py tables <folder>/board.json <folder>/draft.md` writes the Before table, `Gaps today`, the `After` table, `## Data flow` and `## Records` into `draft.md`, numbered in flow order (the step with no hand-off in first, then along the hand-offs, ties by column then position; a rework loop does not count). Print at each lock and at the finish. Never edit the printed region by hand: the next print replaces it. A Before step's `reads_from` is not printed in the note (its eight columns stay as they are); it lives in `board.json`, which is filed beside the map, and the two readers get it from the board.

**The page** is `canvas/template.html`, shipped in this skill, one page in two modes:

- **Canvas**, `canvas.html` in the working folder, written by `sopboard.py canvas <folder>` and opened by double click: the owner drags cards, edits words, draws lines with a card's blue dot (to a card, or to an empty cell for a new step there, which lands where it was dropped) and its teal dot (down to a system row: where the step lands; with Alt held, what it reads from), sets the side panel's fields, adds and removes rows and stages, and toggles Before and After, EN and 中文, and the RACI pills. Every delete is undoable. It shows no findings and no Master Table, holds no rule, and hands his changes back with **Copy for Claude** (SKILL.md, the canvas section). After every `canvas` he reloads the tab.
- **Read-only**, the filed `flow.html`, written by `sopflow.py render <note> <closet>/flow.html` from the note's tables plus the `board.json` beside it, with everything it shows computed and carried inside the file: the Master Table and the machine counts, never the findings. ⛔ Never write or edit it any other way.

### What the filed page must do (a later change must not break these)

- **No network.** No CDN, no linked webfont, no remote image, no call home. It renders identically with the machine offline.
- **Opens by double clicking.** A plain `file://` load: everything rides inside the page.
- **No drag, no Copy, no save.** It is a picture of the note, not a draft.
- **Wide content scrolls inside the board, never the page**, with the right-edge fade (above).
- **Readable in light and dark.**
- **Two switches, one file.** `Map` and `Master Table` switch between the picture and the table; `Before · today` and `After · decided` switch between the boards, and the Master Table follows the same switch. The page opens on the Before; `flow.html#after` opens on the After, `#table` on the table, `#table-open` with every row expanded, and they combine (`#after-table-open`). The After's Master Table has one row per step (number, who, the new way, hand, tag); a click opens what it reads and writes, where each record is born and how it reaches the Data Hub, the machines it uses, whether it already reads as today, and its Read first page; it filters by person, by record, by steps waiting on a machine not built, and by steps not landed yet. The Before's Master Table shows each step with whether it stays or changes in the After.
- **Without a vault, no vault word anywhere**, source included: `render` cuts the page's vault parts out of the file rather than hiding them.

### Maps from before v5.4

An SOP filed before this page existed has an older `flow.html`, hand-drawn HTML. It keeps opening as it is and is never rewritten behind anyone's back. When a later sitting changes that SOP, `render` refuses to overwrite the old map and says `old map: convert with --convert on the owner's yes`. Ask him once; on his yes run it again with `--convert`, which writes the new page and keeps the old one beside it as `flow.old.html`. On no, the old map stays as it was.

## 3. Redraw rules

Stage 4 can run many rounds. These rules are what keep the picture trustworthy across all of them.

**Change the board, never rebuild it.** Every change is a small operation on stable ids. A board rebuilt whole quietly loses the small corrections the owner made on the canvas and reshuffles things he had already accepted. He notices, and after that he stops believing the picture reflects what he said.

**Never overwrite his change.** Take every Copy he pastes with `canvas-in` before you change the board yourself; when it reports a stale copy, his changes that touch nothing you changed go in with `apply`, and the rest are asked, one at a time, never merged on your own. A removal of two or more steps by you needs his yes in the chat first (`apply --pressed`).

**Row order and column order are frozen** unless the flow itself changed. Do not `reorder` because a new step would make it tidier. The owner navigates the picture by where things sit, and rearranging costs him that for nothing.

**Ids are permanent, step numbers are not.** Ids (`T`, `L`, `S`, `K`, `R`) are never reused, so a deleted card leaves the others alone. Step numbers are printed, in flow order: the Before's are settled when it is locked at stage 4, the After's at the finish, with the Data flow's `Step` column in the same breath.

**Say what you changed.** After a change, run `canvas`, say in one line what moved ("Ben's check is now in the Delivery column"), and ask him to reload the tab. Refer to a round by what changed in it, not by a number.

**One page for every SOP.** Every map in the folder is the same page, so the second SOP looks like the first without anyone matching it by hand.
