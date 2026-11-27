# The swimlane picture

Loaded at **stage 3 (Map)** and **stage 4 (Revise)**, and used again at **stage 5** to draw the After. One file with **two boards and a toggle**: the **Before** board (today, drawn at stage 3 and edited in place through stage 4) and the **After** board (the decided new way, drawn at stage 5). It lives at `flow.html` in the working folder. At the finish the final copy goes into the wardrobe folder next to the canonical md, with its status line flipped.

The file has two halves with two different authors. **The layout of each board is drawn by hand**: rows, columns, the step boxes with their words, the Systems band with its record boxes and channel boxes. **Everything in colour is drawn by the page's own script from a data block** that `scripts/sopflow.py render` writes from the note's tables: on the After board the hand badges, what each step reads and writes, the yellow tags, the write, sync and channel lines; the "changes in the After" and "same as today" marks on both boards; the machinery strip, the built count, the landed count, and the whole Master Table view. ⛔ Nobody types into the data block. To change the colour, change the tables (in `draft.md` during the sitting, in the note at the finish) and render again.

Why two boards and not one picture with the design painted over today: an overlay can only say "this step is now done by a machine". It cannot draw a step deleted, a step given to someone else, or two steps swapped, and those are exactly the changes the lower half produces.

Three anchors, in order of authority: the invariants govern what the picture **means**, the reference implementation governs what it **looks like**, the redraw rules govern how it **survives iteration**.

---

## 1. Invariants

These are not style preferences. Break one and the picture stops being the thing both sides can point at.

**A row is a person.** One row per named human or role that touches the flow. Not a department, not a system, not "the office". If the owner says "the office handles it", ask once for the name. A row nobody owns is one of the things this picture exists to expose.

**A column is a stage.** A stage is a chunk of the flow with a name the owner already uses out loud (Enquiry, Quote, Build, Handover). Four to six columns is the working range. Past seven, the picture can no longer be read in one look, and one look was its only advantage over prose.

**An arrow that crosses rows is a handoff.** Inside one row, consecutive steps are just sequence and carry little information. The moment a line leaves one row and lands in another, work changed hands, and that is where things get dropped. Handoffs are the load bearing content of the whole picture.

**Below the people, a Systems band: a row is a place where records live, never a person.**

- **On the Before board** the band is today, drawn by hand: one row per place records live now (the Excel order book, the accounting software, a paper book and a WhatsApp group), and in it a `rec today` box with the record's name and whose hands it passes, in the owner's words: `<div class="rec today"><b>订单</b><span>Mei 打进一行</span></div>`. No `data-rec`, nothing for the script to fill. This holds without a vault too.
- **On the After board** the first row is the Data Hub; then one row per outside software that issues records; then one row per Channel (a WhatsApp group, a form's Intake Table), which holds no records. A record box sits in the row where it is born and in the column of the step that creates it: `rec home`. A later step that changes it gets a `rec chg` box in its own column, same row. A record copied into the Data Hub gets a `rec copy` box in the Data Hub row, in the column of its home. **Without a vault** the After band has no Data Hub row and no `rec copy`: one row per place records will live in the new way, as the owner names them, with `rec home` and `rec chg` boxes only.

**Every arrow says which system the work lands in.** Order book, job card, a chat thread, a spreadsheet, somebody's memory. Put it on the source step as `data-system`. "Nowhere" is a legal and valuable answer on the Before: write `data-system="nowhere written down"` rather than leaving it blank, because that is exactly what the lower half is built to bite.

**Exceptions never go on the main line.** "If Ben is on leave the owner does it himself" is a branch, not the flow. Draw the branches and the picture turns to spaghetti, and a spaghetti picture has lost the only thing it had. Keep a running list of exceptions as they come up, park it in `draft.md` in the working folder under a heading of its own, tell the owner where they went, and hand the list to stage 6 where it becomes `## Special cases`. ⛔ Do not open a sixth file for them: the working folder has exactly five, and `draft.md` is the one that already holds everything waiting to be written up.

> The one backward line allowed on the main picture is a **rework loop** that is part of the normal flow (a check that sends the job back a step, every time it fails, for everyone). Draw it dashed. Anything conditional on a particular person, a mood, or a rare customer is an exception, not a loop.

**The status line has exactly two legal values.** One element, `id="flow-status"`, and no third wording:

- `DRAFT · <date>` for stages 3 through 6
- `Final · the canonical SOP is the md next door: <process-name>.md` once stage 6 has written the md

**Empty cells are information.** Never compress the grid to squeeze them out. A person who is empty in three stages out of four, or a stage where every box sits in one row, is precisely what the owner is meant to see.

**A picture wider than the screen has to say it is wider than the screen.** The board scrolls sideways on purpose, but a column sliced off at the right edge reads exactly like the end of the process, and a scrollbar that only appears while the mouse moves says nothing at all. So the right edge of the board carries a fade that shows only while there is more content to the right of it, and clears once the board is scrolled to the end. Without it the owner approves a flow he has seen two thirds of, and the lower half gets handed a picture nobody actually read.

**The frame is English, the words in the boxes are the owner's.** The frame is what the file is made of: ids, class names, attribute names, the status line, and the legend sentence at the bottom. It stays English whatever language the room is speaking. The content is what the boxes say, step text and stage headers, and it goes down exactly as the owner says it, in his language. This picture ends up in front of the person who does the work, and a step tidied into better English is a step they have to translate back before they can follow it. (Lane labels are people's names, so they are simply whatever those people are called.)

**The Before is today, the After is the decided new way.** A Before step box says what the person does now ("types the order into the Excel order book"), whatever the After says. An After step that does not change carries the Before's words exactly, so the map can mark it "same as today"; the Before steps still to change carry "changes in the After". An After step with today's words whose hand is a machine not built yet is not the same as today: the map marks it "same words, waiting on machine N", on both boards, until the registry reads that machine as built. The difference between the two boards is the list of what is still to land, which is the point of drawing both. Keep the two boards' rows and columns in the same order wherever the After allows it, so toggling between them shows what moved and nothing else.

**Do not annotate the picture with your own conclusions.** The layout surfaces things on its own: three unrelated jobs all recorded in one order book, or a whole stage where nobody but the owner appears. Note what you notice and keep it to yourself. The lower half reads the Before with fresh eyes, and a finding the owner hears from an independent reader lands far harder than one you wrote onto the drawing yourself.

---

## 2. Reference implementation

The reference implementation is a file, not a code block: [flow-template.html](flow-template.html). **Copy it to the working folder as `flow.html` at stage 3, then replace the Before board's layout** (the part inside `<div class="boardwrap" data-map="before">`'s `<div class="grid">`) with today's flow, and empty the After board's grid down to its column heads until stage 5. Keep its `<style>`, its `<script id="sop-render">` and its data block `<script type="application/json" id="sop-data">` exactly as they are (the block is rewritten by `render`, never by hand): they are what every SOP map in the folder shares, and the acceptance script checks that they have not drifted. ⛔ Do not ship a picture that still says "Aisha". Without a vault the After board is drawn too, at stage 5, with the same layout rules; its Systems band holds only the real places the owner uses or names, never a Data Hub row. Once the note's tables are record-only (no `Hand` column), `render` also cuts every `data-shape="vault"` element and every `/*vault*/` part of the script out of the file, so the map the owner keeps carries no vault vocabulary even in its source.

### How the layout is written

- **Cells are positional.** After each `.lane` label come exactly N `.cell` siblings, one per column, in order, **including the empty ones**. Never delete an empty `.cell`; the grid counts on it.
- **Columns**: one `.head` per stage after the empty corner head, and `grid-template-columns:150px repeat(N,minmax(216px,1fr))` on `.grid` with N the number of stages.
- **A step**: `<div class="step" id="sN" data-step="N" data-to="sM" data-system="Order book">the owner's words</div>` inside the cell for that (person, stage) pair. `data-step` is the step's number in that board's table (the Before table on the Before board, the After table on the After board). Ids are `bN` on the Before board and `sN` on the After board, so `data-to` never points across boards. The script writes `STEP N` and the "lands in" line around the words, and on the After board the badge, the reads and writes and the yellow tag. Two steps in one cell stack and get a short vertical wire.
- **A handoff**: `data-to` and `data-system` on the **source** step. No coordinates anywhere: the page measures the live boxes and routes every wire.
- **The Systems band**: `<div class="band">Systems · where records live</div>`, then each system row as `<div class="lane sys">Name<span>what is born here</span></div>` plus N `<div class="cell sys">` cells.
- **A record box**: `<div class="rec home" data-rec="Order"></div>` (or `rec chg`, `rec copy`), empty: the label comes from the Records table. `data-rec` is the record's name exactly as the Records table writes it.
- **A Channel box**: `<div class="chan" data-source="订单群">what arrives there, in the owner's words</div>`. `data-source` is exactly the name after `Watcher @` in the Data flow.
- **The write lines find their own target** on the After board: a `creates` drops down the step's column to the nearest `rec home` of that record, a `changes` to the nearest `rec chg` (else the home). A Watcher's dotted line comes up from its Channel box. A Pipe's thick dashed line runs from the home to the `rec copy`. If a box is missing, `render` says which one, and on which board.

### Hard requirements (a later edit must not break these)

- **No network.** No CDN, no linked webfont, no remote image. The page must render identically with the machine offline.
- **Opens by double clicking.** A plain `file://` load: inline style, inline scripts, no modules, no fetch. The data rides inside the page.
- **Wide content scrolls inside `.board`, never the page**, and while there is more to the right, the fade on `.boardwrap` shows it. The page's script sets the board's minimum width from the number of columns and toggles the fade on draw and on scroll.
- **Readable in light and dark.** Every colour comes from a custom property on `:root`, redefined under `prefers-color-scheme: dark`. Never hardcode a hex in the markup.
- **Two switches, one file.** `Map` and `Master Table` switch between the picture and the table; `Before · today` and `After · decided` switch between the boards, and the Master Table follows the same switch. The page opens on the Before; `flow.html#after` opens on the After, `#table` on the table, `#table-open` with every row expanded, and they combine (`#after-table-open`). The After's Master Table has one row per step (number, who, the new way, hand, tag); a click opens what it reads and writes, where each record is born and how it reaches the Data Hub, the machines it uses, whether it already reads as today, and its Read first page; it filters by person, by record, by steps waiting on a machine not built, and by steps not landed yet. The Before's Master Table shows each step with whether it stays or changes in the After.

## 3. Redraw rules

Stage 4 can run many rounds. These rules are what keep the picture trustworthy across all of them.

**Edit `flow.html` in place. Never regenerate the whole file.** A regenerated file quietly loses the small corrections the owner accumulated and reshuffles things he had already accepted. He notices, and after that he stops believing the picture reflects what he said.

**Row order and column order are frozen** unless the flow itself changed. Do not reorder because a new step would make it tidier. The owner navigates the picture by where things sit, and rearranging costs him that for nothing.

**Ids are permanent, step numbers are not.** If a step is deleted, leave the surviving `id`s alone; reusing or renumbering them means rechecking every `data-to` in the file. `data-step` follows its table's `#`: the Before board's numbers are settled when the Before is locked at stage 4, the After board's at the finish, with the Data flow's `Step` column in the same breath.

**Render after every change to the tables.** `sopflow.py render draft.md flow.html` during the sitting, or the note at the finish. It touches the data block only, so the hand-drawn layout of both boards survives every render.

**Bump the version every round.** `id="flow-version"` goes v1, v2, v3. It is how both sides refer to a round out loud ("in v2 you had Ben checking it himself").

**The owner refreshes the browser himself.** No `<meta http-equiv="refresh">`, no auto reload, no polling. A forced refresh resets his scroll position and flashes the page, and both are an interruption in the middle of a conversation being had over that picture. Say "saved, refresh when you want to look" and keep talking.

**Match a picture that already exists.** Before drawing v1, check the SOP folder for a finished `<name>/flow.html` from an earlier run. If one is there, take its palette, class names, and layout. This costs nothing, and the second SOP looking like the first is most of what makes the folder feel like one system instead of a pile.
