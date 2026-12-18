# The data flow: two more tables, one closed vocabulary

Loaded at **stage 2** (section 3 only), and **stage 6, Task** (all of it with a vault, section 8 included; sections 0 and 4 without one). The Before step table says how the work is done today; the After step table says how it will be done. The two tables in this file belong to the After's steps and say where every record lives and which hand will touch it. Whether any machine is already built is never written by anyone; a script reads it from the registry.

Three facts first, because everything below leans on them:

- **The Before is always today.** "Mei types the order into the Excel order book" stays exactly that until the day it really changes. The decided new way is the After, and these two tables hang on its steps; the difference between the two boards is the list of what is still to land. The day something lands, the Before step is rewritten to read exactly as its After step (section 7).
- **The owner never writes a vocabulary word.** He answers what he can see ("the invoice number comes out of the accounting software"). You turn that into the table, put it on the map, and he cuts what is wrong.
- **Nobody types these tables.** During the sitting they are fields of the After board's steps and records, changed through `sopboard.py apply` (yours) and `sopboard.py canvas-in` (the owner's Copy from the canvas), and printed into `draft.md` by `sopboard.py tables`. After the finish the filed note's tables are the source and the map is rendered from them (section 6); nobody edits the map by hand.

---

## 0 · Two halves, decided at detection

| | With a vault | Without a vault |
|---|---|---|
| Halves run | upper and lower | upper and lower; the lower half suggests process and people changes only, never a machine |
| Step tables | Before, and `## After` | Before, and `## After` |
| `## Data flow` keyed to | the After steps | the After steps |
| `## Data flow` header | `\| Step \| Hand \| Writes \| Reads \| Class \|` | `\| Step \| Writes \| Reads \| Class \|` |
| `## Records` header | `\| Record \| Born in \| Reaches the Data Hub by \|` | `\| Record \| Born in \|` |
| `Born in` means | the decided home: `Data Hub`, or the software that issues the record's number | where the record will really live in the new way, a place the owner names (an Excel file is a legal answer here) |
| Map | a Before board and an After board; the After carries the Data Hub row, Mirrors, hand badges, machine numbers and the machinery strip | a Before board and an After board, both with only the real systems in their Systems band; no Data Hub row, no badges, no strip |
| Machinery Roster | reprinted at the finish | never |

⛔ **Without a vault the lower half changes steps and people, never machines.** No Session, no bot, no Lark, no Data Hub, no "you could automate this", in chat or on paper. The owner gets an exact picture of how the work runs today, a decided new way that changes as few habits as possible, where every record will live, and which steps touch money or leave the company; that is the whole deliverable. If he later builds a vault, the lower half can run again on the same Before, this time with machines.

---

## 1 · The notation

### `## Data flow`: one row per After step that writes, reads, carries a class or has a hand

| Column | Closed list | Notes |
|---|---|---|
| `Step` | a number from the After step table (from the step table when the note has no After) | An After step gets a row when it writes or reads a record, carries a class, or has a hand other than `-`. A step with none of these has no row (delivering goods by hand, say). The printer follows this rule, so a class on a step that touches no record is never lost. One step, one row: a step that needs two hands is two steps, and the vagueness gate already says so. |
| `Hand` | `-` · `Session` · `Gate bot` (or `Gate bot @ <its name>`) · `Watcher @ <source>` | `-` is the person doing it themselves. `Session` is that person's own Claude Code session; the Remote Port is not a separate hand, it is the same Session reached from outside. `Gate bot` is staff talking to the bot in a Lark group; it writes as the speaker, and it may write into outside software only through the three gates of section 4. A company runs one Gate bot per purpose, so once the Machine Registry holds more than one, the step names its own: `Gate bot @ Front desk gate`, the name exactly as the Machine Registry has it. A bare `Gate bot` is the company's only Gate bot; with two or more in the registry it reads as not built, and the checker says to name it. `Watcher @ <source>` names what it listens to: a Channel (`Watcher @ 订单群`) or an Intake Table an outsider fills through a Lark Form (`Watcher @ <form name>`). A form is never a hand of its own. With a vault it ends with how often it sends its batch, settled at stage 6: `Watcher @ 订单群 · batch: 每天两次`; `· batch: every record` is one card per record, for a step that cannot wait. One Watcher has one clock, so every step it serves says the same. |
| `Writes` | `creates <Record>` · `changes <Record>` · `changes <Record> (<field>)` | Comma separated when a step writes two records. Writing always happens where the record is born; there is no way to write a Mirror. Give the field in brackets when the owner names it: approval is registered per table and per change of a field. Once Station 6 has aligned the names with real tables, a write on a record born in other software says so at the end, `changes Invoice Table (paid) in [[SQL-Account]]`; the place must be the record's `Born in`. You never write that form in a sitting: the alignment does. |
| `Reads` | record names, comma separated, or `-` | A person reading by hand looks in the software the record is born in; an AI hand reads the Data Hub copy. After Station 6's alignment a read may name a view of a table, `Invoice Table [Late]`. |
| `Class` | `money` · `outward` · `approve`, joined with `+`, or `-` | `money` touches money. `outward` leaves the company (a message to a customer, a document to a supplier). `approve` is a rule of the owner's own (leave, a discount above a line); his condition, in his words, goes on the step as its `approve_rule`. ⛔ Never write `external` or a person's name here: "writes into outside software" is worked out by the script (section 2), and whoever says yes is the step's `A`. |

### `## Records`: one row per kind of record

| Column | Closed list | Notes |
|---|---|---|
| `Record` | the owner's word for it | Becomes the table name later; Station 6 aligns it with the real table name, and the Table Registry wins when the two disagree. |
| `Born in` | `Data Hub`, the software that issues its number (a `[[link]]` to its `IT-Systems/` page), or, for a record nobody will put anywhere else, the place it lives today by name (`carbon book`) with route `none`. ⛔ **A chat is never a home** (with a vault): what today lives only in a chat is copied into the Data Hub in the After, by a Watcher or by a person typing it, and is born in the Data Hub. When the owner will not bring it in, it is not a record: write it as one line under `## Known unresolved`, "<what> lives only in <the chat>; not a record yet", and the steps that touch it write and read nothing for it | A record that stays where it lives today is still a record of this process: ⛔ **never drop it from Records** because no machine writes it (the one exception is the chat above, which is not a record until it is brought in). Write where it lives and route `none`; Station 6 then knows it exists and stays outside the Data Hub. Two places that both "own" a record is not allowed (section 5). |
| `Reaches the Data Hub by` | `-` · `api` · `auto-export` · `manual-export` · `unknown` · `none` | `-`: born in the Data Hub, nothing to move (a record a Watcher reads out of WhatsApp is this too; who reads it goes in the `Hand` cell as `Watcher @ <source>`). `api`: a Pipe fetches it on a schedule through the software's API. `auto-export`: the software exports a file on its own into a fixed folder and a Pipe takes it from there. `manual-export`: the software can do neither, so a person presses export once into that folder and the Pipe takes over; the last resort, and the product does not click export buttons for anyone. `unknown`: it has to come in, nobody has asked the vendor how yet. `none`: it stays where it is born and is never copied (a bank transaction, say). How a machine reads what arrives is not this cell: that is the reading ladder (section 4), printed on each machine's card. |

**On the board**, the After's Systems band has four kinds of row: the `data-hub` (the Data Hub, first), `outside` (software that issues records, with its `IT-Systems/` page), `channel` (a WhatsApp group or another chat people already use) and `intake` (an Intake Table a form fills). A record is born in a `data-hub` or `outside` row, never in a `channel` or `intake` one: a Channel is only where a record comes from, and the Watcher step that copies it in names it (the checker floors a record drawn in a Channel row, `BORN-IN-CHANNEL`). Each record also names the software it lives in as `platform`, the name `sopboard.py platform <name>` matches (section 4).

Under the Before step table, above `## After`, the note carries this sentence word for word:

> The step table above is the Before: how the work is done today, and what staff follow until something lands. The After below is the decided new way; `## Data flow` and `## Records` belong to its steps. The day something lands (a machine is installed, or people really work the new way), the matching Before step is rewritten to read exactly as its After step.

Without a vault the sentence is this one instead:

> The step table above is the Before: how the work is done today, and what staff follow until something lands. The After below is the decided new way; the two tables after it belong to its steps and say where each record lives and which steps touch money or leave the company. The day people really work the new way, the matching Before step is rewritten to read exactly as its After step.

---

## 2 · What the scripts work out, so nobody writes it

| Worked out | From |
|---|---|
| `external` on a step | the step's hand is not `-` and it writes a record born outside the Data Hub |
| the yellow tag on the map | `Session` with `money`, `outward` or `external`: the person says yes first, out loud (a rule the model keeps, not a hard gate). `Gate bot` or `Watcher` with any class: approval by the step's `A`. `-`, or a hand that only reads: "by hand", nobody is asked. `approve` on any step: approval by `A` |
| Confirmation Cards | on a step a machine does, the step's R presses Confirm, and its A presses Approve, only when the step has a class. A = R is legal only when R is the owner; on a step done by hand with a class, A = R for anyone else is said once as a warning ("only <R> sees this; nobody else checks it"), never a block. Every write by a `Gate bot` sends one to the person talking to it first. A `Watcher` sends one per batch of drafts: every <how often> one card lists all of them, the ones it is unsure of first (read from an image, or not matching); the presser fixes or returns single lines and passes the rest with one press, the records are written in the presser's name, and a batch nobody presses is never written. One Watcher serving steps with different pressers sends one card per batch **to each presser**, holding only that presser's drafts: the roster prints `one per batch each to Mei (step 3) and Lim (step 4)`. The card is a Watcher's only output. Cards are never drawn |
| a list or reminder someone reads | ⛔ no machine posts into WhatsApp or any chat app: not a list, not a reminder, not a warning. A list a person must look at is a **Lark view over confirmed records** (records a card was pressed for, or a Mirror), which that person opens when their step says so; write who looks and when as a step, with their hand `-`. It is never pushed into a chat. Anything else a person must be told comes from their own regular check written as a step, or from the support bot's alert in Lark |
| machines and their names | `<software> pipe` (one per software and route) · `<source> watcher` · `Staff gate` for the Gate bot until the Machine Registry names it, or the name a step gives it (`Gate bot @ <its name>`). The six kinds are a closed list (Pipe · Watcher · Gate bot · Support bot · Remote Port · Auditor); only the first three come out of an SOP |
| built or not | the registry, through a built-state file ([built-state.md](built-state.md)). Not connected means every machine reads as not built |
| what is still to land | the Before against the After: an After step has landed when a Before step reads the same, word for word, with the same R, **and** its hand is `-` or its machine reads as built. A step with today's words whose machine is not built yet reads "same words, waiting on machine N" (no registry reads a Session, so a `Session` step lands by its words: once they name the Session and the Before is rewritten to match; one whose words never name it reads "waiting on <person>'s Session") |
| the Machinery Roster | the After of every SOP, at once ([section 6](#6--running-the-scripts)) |
| how each machine reads, and how its writes are checked | its kind and route, and the classes of the steps it writes for; printed on its card in the roster |

---

## 3 · Stage 2: where every record lives today

While showing the structure, keep a short block under it: "the things this process writes down". Pick the nouns from the spill that get counted or carry a number (order, invoice, payment), and beside each write where it lives today and whose hands it passes through:

> Order · Excel order book on Mei's computer · Mei types it, Raj asks Mei for it

Ask until every one has an answer, one record per question, no cap:

> "The invoice number: does the accounting software give it, or do you type it yourselves?"

This is today, so any answer is legal: an Excel file, a paper book, a WhatsApp group, somebody's memory. Nothing about the design is asked in the upper half: no tables, no routes, no "source of truth". The block feeds the Before board's Systems band (a `today` row per place, stage 3) and the critic's and proposer's `{{BEFORE}}` slot.

---

## 4 · Stage 6, Task: hands, routes, reading and checking, the owner cuts

This runs after the After is ruled, with or without a vault. Without one, only its record-only part runs: no hands, no route column, no reading ladder, no checking rounds, and `Born in` is where the record will live in the new way.

1. Put the derivation table's answers on the After board (each step's `hand`, `writes`, `reads`, `class`; each record with `add-record`), through `sopboard.py apply`, print `## Data flow` and `## Records` into `draft.md` with `sopboard.py tables`, write the page with `sopboard.py canvas`, and say in one line what you put on the board.
2. He looks at the badges, the yellow tags and the machines on the After board, hears from you each finding the linter raised, and cuts, on the canvas or to you: "I want to do this one myself" turns a hand back to `-`.
3. For a step that carries a class and a machine hand, the question is never "who approves": it is the step's `A`, who must be above its R (the owner may approve his own step). Ask only when that `A` is not the person who should say yes, and change the `A` on the step.
4. Ask whatever is still unclear, one question at a time, no cap. Everything you can draw, draw first and let him say what is wrong.

**The derivation table** (a proposal grows only out of a step the After really has; never add a step because it could be automated):

| You heard | Propose |
|---|---|
| Messages arrive in a Channel and someone retypes them | `Watcher @ <that channel>`. **Who presses its Confirm card is the step's R**: the step sits in the row of the person who presses, and only someone who can already add a row to that table presses it, the owner, a Lead or a Manager given edit on it. Staff never press (the Staff role adds and changes only its own rows), so the staff member who used to retype is not the R of the Watcher step: it sits in the row of the person above them. When the step has a class, its A presses a second card, Approve, and A must be above R, except that the owner may approve his own step. Because the card lives only in Lark, R needs a Lark account for that; when R will not have one, the step moves to the row of someone higher, up to the owner. ⛔ Never move a staff member onto Lark just to press a card: they are not the one who presses. There is no confirmer column, on purpose: the R column is it. With no Backup confirmer (a company of one), the card goes to the owner alone, is reminded once at Overdue hours and expires at 7 days; nothing is ever written without a press. A Watcher only adds rows, and only to records born in the Data Hub: the checker warns on a Watcher that creates a record born in other software, or changes one |
| An outsider fills a form | the form feeds an Intake Table, and `Watcher @ <form name>` drafts from it for someone to confirm; the Intake Table is never a home |
| Someone creates or looks up a record born in the Data Hub | a one-person company: `Session`. With staff: `Session` for the owner, **always**, never `Gate bot`; a department head or the company's administrator may have one too. ⛔ **Never a `Session` for staff**: an AI assistant on their own computer is new software for them. For staff, see the next row first; `Gate bot` only when the step's words already have them in a Lark group |
| A staff step whose words keep that person on WhatsApp, or any chat app they already use | `Watcher @ <the chat they already use>`, so they keep working where they work today. ⛔ Never `Gate bot` (it lives in a Lark group) unless the owner hears in plain words "this moves <person> onto Lark" and says yes; on his yes, the After step's words say the Lark group. The checker warns when a step's words name a chat app and its hand is `Gate bot`, and when the owner's own step has a `Gate bot` hand |
| The record's number comes from outside software | `Born in` that software; the route is what the owner or vendor actually said, `unknown` until then. Read what the software allows from `sopboard.py platform <name>`, never from memory. Software it does not know, or knows only unverified, is drawn anyway and flagged on the card and on its Records row; the three questions for the vendor go into the Build Pack, to be answered before that machine is built. ⛔ Never promise that it can be connected, never state an unverified thing as fact, and never refuse to design because of it |
| Someone retypes into outside software what the Data Hub already holds | keep it by hand, or the owner's own `Session` with its class, or a `Gate bot` through **three gates on every write**: the step's R confirms and its A, above R, approves (on the owner's own step he approves it himself, or nobody does: allowed, and the checker only notes that no second person sees the write); only through the software's official API, where its entry's `write` reads `official-api` and its terms allow automation (where the entry says `never`, there is no machine write; WhatsApp is never sent on anyone's behalf); and the action comes from the Machine Registry's factory menu, named on the step as its `menu_action`. Until the factory menu has that action, the step is still drawn, and the board, the roster and the Build Pack say "waiting on the product: menu action". The original stays in the outside software; a Pipe mirrors it back |
| A record moves along (delivered, paid, rescheduled) | write it as the owner says it: `creates` a new record or `changes` the old one, with the field in brackets when he names it (`changes Order (delivery date)`). Whether the change is automatic, done by the person directly, or needs approval is decided when the tables are built, not here |
| The step touches no record | no row |

**The reading ladder.** For every machine, say out loud how it will read what arrives, top rung first: structured data the software already gives (an API, a sheet or CSV export) · a PDF read by its own text layer · OCR or looking at the image, only for photos and scans, and only when nothing better exists. Every field a machine read from an image is marked on the Confirmation Card, "read by the machine from an image, please check". When the only source is handwriting, the finding is a process one (change how the slip is made), and it belongs back in beat 5 rather than to a machine that guesses at handwriting.

**Checking, by risk.** One round for ordinary records: the person on the Confirmation Card. Two rounds for records that touch money or leave the company: the card, then the auditor checking against the source (amounts, duplicate numbers). **A Watcher's money records are checked before the write instead, in three layers**: read twice, the second time by another model that sees only the original, compared field by field by the program; a separate press for every money row; and unless the person pressing Confirm (the step's R) is the owner, their press only proposes, and a second card, Approve, goes to the step's A, who is above them. The auditor is a later third eye, after the write. **A Pipe sends no card**: it copies the software's own record and makes no judgement, so there is nothing to confirm. Its one round is the auditor's: the copy is not stale, and for a record that touches money, every amount and record number matches the software (no duplicate, nothing missing).

**Who counts as on Lark is asked, never guessed.** For every Watcher step, ask once about the step's R when the answer is not written down yet (the R presses its Confirm card), and about its A when the step has a class (the A presses Approve), one question per turn: "Does Raju use Lark today?" Write the answer as one line, `Lark: yes` or `Lark: no`, on that person's own page in the wing (their Employees stub; propose the stub first if there is none, as at stage 2). The roster and its dry run read only that line, plus two facts of setup: the SOP's `owner:` is on Lark (the registry is built with the owner's own Lark account), and so is anyone the tables already put in a Lark group or a Session. A person with no line reads as not known, and the card goes to R with "ask" printed beside it. ⛔ **Never ask it about the owner, and never write `Lark: no` on the owner's page**: with a vault the SOP Builder is Station 4, and the owner's own Lark admin account arrives at Station 5, where it builds the registry. When he says he does not use Lark, say once, in plain words, that his own Lark comes with the next station of the setup and that his staff never need it for his cards; then go on. The roster counts the owner as on Lark whatever his page says. ⛔ Nothing is read from a step's words. Without a vault there is no Watcher and the question never comes up. The roster card prints the confirmer step by step, with "<name> needs a Lark account for this" where it applies; on the day the machine is installed, that is what goes into the Machine Registry's `Confirmer`, and each Confirmer scans a QR once on the owner's computer so the Watcher can write in their name.

**What you say about reading and checking is read, never composed.** Once the tables stand, run the roster printer's dry run on `draft.md` (section 6) and say each machine's `How it connects`, `Card` (a Watcher's: "one per batch, <how often>, to <who>"), `Confirmation Card goes to`, `Who may press`, `With no Backup confirmer`, `Checked by` and `Reads by` lines to the owner as they are printed, in his language, nothing added. If he wants a different confirmer or a different check, change the board (the step's row, which is its R, its A, its class, its hand), print the tables and run the dry run again. ⛔ Never promise a check or a confirmer the printout does not show: the roster prints from the same tables, and what he approved must be what gets printed. Without a vault there is no roster and none of this is said.

**A `Session` hand on a step whose words stay as today**: write in the After step what the Session does ("让 Session 在会计软件开好 invoice, 看过才按开出"). No registry reads a Session, so the words are its only landing signal: a step that never names the Session can never show as landed, and the checker warns.

## 5 · One home per record, then the checker

The After gives **every record exactly one home**: one row in `## Records`, one `Born in`. Where the Before shows the same record living in two places today (the phone number in the CRM and in the Lark table), the Records row asks the one question: "Which one issues it?" Three ways out: one home is chosen; it is really two records (the account in the accounting software, the follow-up note in the Data Hub), each with its own home; or it cannot be settled today, and it goes into `## Known unresolved` starting with `Two homes:`, and the record stays out of the tables until it is settled. That is the only way a record leaves Records; one nobody writes into the Data Hub stays, born where it lives today (section 1).

Then run the checker (section 6) on the finished note. An `ERROR` goes back to the owner one question at a time, like any failed gate check. A `WARN` is read out once and then left to him.

---

## 6 · Running the scripts

The scripts sit beside this file's folder: `scripts/sopflow.py` and `scripts/sopboard.py` in this skill (`sopboard.py` also writes and reads the canvas: SKILL.md, the canvas section). With a vault, the roster printer ships with the second-brain payload at `scripts/machinery-roster/roster.py` (resolve the running `my-second-brain` skill's folder, as its setup does).

```bash
python3 <skill>/scripts/sopboard.py tables <working folder>/board.json <working folder>/draft.md
python3 <skill>/scripts/sopboard.py lint <board.json>
python3 <skill>/scripts/sopboard.py platform <software name> [<software name> ...]
python3 <skill>/scripts/sopflow.py check  <note.md> [--vault <vault>] [--final]
python3 <skill>/scripts/sopflow.py render <note.md> <flow.html> [--vault <vault>] [--convert]
python3 <skill>/scripts/sopboard.py buildpack <note.md> [--vault <vault>]
python3 <payload>/scripts/machinery-roster/roster.py --vault <vault> [--wing <wing folder>]
python3 <payload>/scripts/machinery-roster/roster.py --vault <vault> --wing <wing folder> --dry-run <draft.md>
```

- `sopboard.py tables` prints the board's tables into `draft.md`, replacing the region from the `**Trigger**` line to the end of `## Known unresolved` and nothing else. Run it after the tables change and before the dry run, which reads `draft.md`.
- `sopboard.py lint` prints the board's findings, each with its rule id from `references/rules.json` and its severity: a `floor` cannot be waved through and blocks the finish; a `warn` is read out once and left to the owner; a `note` is said with the item it sits on. The flags for software nobody has confirmed (`PLAT-UNVERIFIED`) and for a route nobody has asked (`ROUTE-UNKNOWN`) are notes: never a stop. No page draws them: you say them in the conversation.
- `sopboard.py platform` prints what this product knows about a piece of software (how a machine may read it, whether anything may write into it, what it never allows, the sentence the owner hears), with its sources, its status and the date it was checked; software it does not know prints the three questions for the vendor instead. Only an entry whose status is `checked` is a fact; anything else is said as unverified.
- `check` validates the closed lists and the cross references, runs the same linter on the note's tables, then prints the checklist: how many After steps already read as today and which are still to land, knowledge pages the steps cite and which are missing, the kinds of record the Data Hub needs at least, and the machines with their build status. A `floor` finding makes it exit 1; `note` findings print in a list of their own and never change the warning count. With a vault it is also the knowledge-page gap list for this process: every `Read first` page that does not exist yet is a page to write. A Watcher with no batch interval prints as a `GAP` warning; plain `check` still exits 0, so a draft before stage 6 stays error-free, while `--final` (finalize section 4) exits 3 while any `GAP` stands.
- `render` writes the filed map: the canvas page in read-only mode, from the note's tables plus the `board.json` filed beside the map for the layout, everything computed carried inside the file. A step with no card in `board.json` is placed by itself and named in a `NOTE` (`LAYOUT-AUTO-PLACED`); a card no step matches any more is dropped, also with a `NOTE`. Nobody fixes the map by hand. On an old map (one from before v5.4, with no data block) it writes nothing and exits 4 with `old map: convert with --convert on the owner's yes`; on that yes, `--convert` writes the new page and keeps the old one as `flow.old.html`.
- `buildpack` prints `Build-Pack.md` in the note's closet folder, whole, every time: the After minus the Before as build tasks in dependency order, each ending with the test that proves it landed. Without a vault it holds only the changes that need no new tool. Never edit it by hand: change the SOP and print it again.
- `roster.py` prints **one roster per business wing**: it reads only that wing's SOPs, reprints `Machinery-Roster.md` beside that wing's `_SOP-Menu.md` whole, and re-stamps every map in the wing with the wing's machine numbers, so the numbers on every After board match the roster. Two businesses in one vault never share a Gate bot, a permission table or a question. A filed SOP with a `GAP` standing stops that wing's print: the roster always shows every SOP, so the printer says `GAP`, exits 1, and leaves `Machinery-Roster.md` and every map exactly as they were. The dry run still prints a draft's `GAP` as "how often not written yet". Run it at the finish (with `--wing` set to the `business:` in `_Draft-State.md`), at weekly maintenance (no `--wing`: every wing), and after a machine is installed or removed. ⛔ Never edit the roster by hand, and never with a vault-less owner.
- `--dry-run <draft.md>` reads the working draft as if it were filed in the wing and prints, for each machine it uses, the lines stage 6 says out loud (who gets the card, how it is checked, how it reads), plus each Session step's yes-first line. It writes nothing and re-stamps nothing.
- With the registry connected, pass `--built-state <file>` to `check`, `render`, `buildpack` and the roster (the registry script writes that file; [built-state.md](built-state.md) is the contract).

---

## 7 · When something lands

Something lands when a machine is installed, or when people really start working the new way (a process or people change from the After, no machine involved). The same rule covers both: the session where it lands closes, with the owner's yes, by running `python3 <skill>/scripts/sopboard.py land <note.md> <After step number>`, then moves `last_verified` to that day. It needs no new sitting. The script rewrites the matching Before step to read **exactly** as its After step, words and R, keeps the filed `board.json` card joined to it, and reprints the map; it refuses when no Before step matches or the step's machine is not built yet. ⛔ Never rewrite the Before step by hand. A Before step the After removes is deleted from the Before the day the removal lands, the same way: `sopboard.py land <note.md> --removed <Before step number>`, on the owner's yes, no new sitting, never by hand. The checker then counts that After step as landed; a Before that reads exactly as the After means the whole change has landed.

The checker also warns when a machine's install date is later than an SOP's `last_verified`: that process has not been walked again since the machine arrived.

---

## 8 · The company's questions, and who to inform (with a vault only)

Asked at stage 6, once the hands and routes stand, one question per turn, **only at the steps they apply to**. ⛔ **Without a vault none of this is asked or written**: no Lark, no company layer, nothing in the chat. With a vault, read `company_mode:` and `setup_door:` from `99_Meta/bootstrap-progress.md` first; they decide how each question is put.

**The questions, and where each answer lives.** Most answers have a home the note already has; the rest go into the note's `## Company layer` table (finalize.md section 3). ⛔ No new frontmatter key.

| Ask | Only at | The answer lives |
|---|---|---|
| Who approves, who stands in, after how many hours it is overdue | a step whose class has `money`, `outward` or `approve` | the approver is the step's `A` (change the `A` when it is someone else, section 4 item 3); the stand-in and the hours go into `## Company layer`. ⛔ The approver and the stand-in are the owner, a Lead or a Manager, never Staff: the Approver role sees and writes every row of that table, and Staff edit only their own rows. When that `A` is Staff (their `Company role:`, or none written), suggest the person above them instead, up to the owner, and the same for a stand-in |
| The Watcher's stand-in confirmer, and after how many hours a card is overdue | a step whose hand is `Watcher @ <source>` (a group chat step) | the confirmer is the step's `R` already (its row); the stand-in and the hours go into `## Company layer`. ⛔ The confirmer and the stand-in are the owner, a Lead or a Manager, never Staff |
| Who owns each table (its Data Owner) | each record born in the Data Hub | usually the `A` of the step that `creates` it: say that back, and write a row in `## Company layer` only when he names someone else. ⛔ The Data Owner is the owner, a Lead or a Manager, never Staff: with no approver a table's Data Change Request goes to its Data Owner and the program writes as the person who pressed, and Staff edit only their own rows. When that `A` is Staff (their `Company role:`, or none written), suggest the person above them instead, up to the owner |
| How a Pipe gets its data, and how often | each record with a route other than `-` or `none` | how: the route column (`api` covers another Lark Base, `auto-export` the software's own export, `manual-export` a person pressing export); how often goes into `## Company layer` |
| What staff do through the Gate bot, and which Lark group it lives in | a step whose hand is `Gate bot` | what they do is the Gate bot's steps themselves: read them back as its menu; the group goes into `## Company layer` |
| For each person in the process: on Lark or not, and Staff, Manager or Lead | each person named in R, A, C or I | on their own page in the wing, beside the `Lark:` line (section 4): `Lark: yes` or `Lark: no`, and `Company role: Staff`, `Manager` or `Lead`. ⛔ Never asked about the owner. The role is asked at the opening of stage 5, before the two readers (SKILL.md, Stage 5), so here it is only asked of a person stage 5 did not name |
| Who may see this SOP, and who maintains it | once per SOP | who may see: the note's `audience:` (`Whole company`, a department by its name, or `Management only`; left out it is management only); who maintains: a row in `## Company layer`, suggested from `99_Meta/knowledge-assignment.md` or `99_Meta/Knowledge-Map.md` when the vault has one, and otherwise the brain's owner |

**How each one is put, by `company_mode:`:**

- **`organization` (layer three)**: ask it and write the answer.
- **`solo`, or no `company_mode:` yet (layer two)**: each question comes with three choices, said once at the first one and kept short after: **answer now** (write the answer), **ask when going organization** (write the row with that answer, word for word), or **not needed** (write the row with that answer). An `ask when going organization` row is the list going organization reads and continues from; nothing else holds it.
- **`setup_door: joiner`**: the company's own design is the owner's to decide. A question about a table (who owns it, how a Pipe gets its data) or an approval (who approves, who stands in, the hours) is written as a proposal: its answer reads `proposal: <his answer>`. Once he has joined, his Session files each proposal as a Request to the owner (join-a-company, Step J3). The other questions are asked as for `organization`.

**Who to inform: the I column.** A step with a name in `I` gets a ready-to-follow Lark automation recipe in `## Company layer`, one per step, in plain steps the owner builds and changes himself in Lark: "In `<Data Hub>`, table `<the record>`, open Automations, add a new one: when a record is added (or when `<field>` changes), send a message to `<the person in I>` saying `<what they need to know>`." Use the record and field the step's `Writes` names; Station 6 aligns them with the real table names. ⛔ Our machines never send these notices: Lark's own automation does, and it reaches only people on Lark (a person with `Lark: no` is told by hand, which the recipe says). Say once, the first time a recipe is written: "For real use, Lark's Pro plan at least. The free plan's 1,000 automation runs a month are shared with the alarm that says a machine stopped." A step with nobody in `I` gets no recipe.
