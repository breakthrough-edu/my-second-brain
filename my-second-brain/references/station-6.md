# Station 6: Build the tables

Station 6 turns the records the owner's first SOP needs into real tables in his Data Hub, registered in his Table Registry, backed up, and named the same in the SOP as in Lark. It is **two sittings and a wrap around them**, not "build from the list": a design sitting with `breakthrough-base-schema-design`, a separate build sitting that follows its Plan Sheet, and four things that skill does not know, done by this station around it. It closes by aligning the SOP's record names with the real table names. Expect a little over an hour across the two sittings.

**Ends with**: the tables of that process in the Data Hub, each in the Table Registry, every Source table with its three ownership columns, approvals asked table by table, the first backup written and read back, the SOP's record names equal to the table names; and the owner tells his Session one real record and sees it on his phone in Lark.

**A Data Hub that holds only copies is a legitimate start.** When no record of the SOP is born in the Data Hub (everything starts in WhatsApp, a paper book, the bank, the accounting software), the design builds Mirror tables only, and Station 6 still closes: the ownership columns and the approval questions are skipped with one line, the backup has nothing to copy yet and says so cleanly, and the proof reads one copied record back instead of writing one. The design sitting says this once and asks once (Step 11, item 3). A yes changes how the work is done, so the SOP is revised with it before the blueprint is agreed (Step 11, item 4).

⛔ **On a laptop with a synced vault, Station 6 does not start.** Read `vault_home:` in `99_Meta/bootstrap-progress.md`. When it is `synced` and `pmset -g batt` lists an `InternalBattery`, tick nothing, say this one line and stop: "Station 6 is done on your desktop, the vault's home: open a Session there and continue setup." Next: [second-computer.md](second-computer.md).

⛔ **Station 6 runs only after Station 5 and only with an SOP.** It needs the registry state file Station 5's `registry.py create` wrote (kept outside the vault; Station 5 records its path in `99_Meta/bootstrap-progress.md` as `registry_state:`, with `lark_profile:` and `lark_bin:` beside it) and `registry.py check` passing on it, and at least one SOP filed by Station 4 whose `## Records` table has its `Reaches the Data Hub by` column. Without them, say which one is missing and go back to that station. Stations 5 and 6 run together (two empty Bases standing alone mean nothing).

Every command below runs from this payload, with the Chief's lark-cli profile from Station 5 (`--profile <p>`, the `lark_profile:` value; ⛔ never a profile acting in another company). `<registry>` is `scripts/registry/registry.py`, `<state>` the `registry_state:` file, `<sop>` each SOP note. Record each step in `99_Meta/bootstrap-progress.md` as every station does. **The steps are the `### Step` headings below** (Step 11, 11.5, 11.7, 7.9 F, 8 F): setup's resume rule appends a `- [ ]` line for each one that has none and resumes from the first unticked line, so a Station 6 stopped half way picks up at its step (`modes/setup.md`, "Resuming inside the second half"). The sections without `Step` in their name (6.3 and 6.4) are what those steps use, not steps of their own.

---

### Step 11: The design sitting (6.1, this session)

1. **Check the registry first.** `python3 <registry> --profile <p> check --state <state>`. Anything but PASS: stop, read the FAIL lines out in plain words, run the `Next:` line it prints.
2. **Read the mode Step 10.7 settled** (it opens Station 4): `company_mode:` in `bootstrap-progress.md`, `solo` (nobody else works through this system) or `organization` (a second person does). ⛔ Never ask it again. It decides 6.3's questions. Read the SOP's `## Company layer` too, when it has one: the answers the SOP Builder already recorded (stand-ins, overdue hours, Data Owners) are read back to him for a yes in 6.3, never asked again. Read `lark_time_zone:` beside it too: the design writes it into the Plan Sheet (the skill's lark-mechanics.md).
3. **Load `breakthrough-base-schema-design` and enter it with the SOP** (⚠️ when `~/.claude/skills/breakthrough-base-schema-design` does not resolve into `<payload>/skills/`, it is another copy: setup's Step 6.6 item 1 says what to say and ask first; the entry is its `references/from-sop.md`): run its intake script on the SOP notes, say back once what the SOP answered, ask only what it left open (the fast path's remaining questions and the numbers part). ⛔ Never re-ask what the SOP answered. Tell the skill three things before it starts, in these words:
   - "The Base is the existing Data Hub, `<data_hub_base.url from the state file>`. Do not create a Base."
   - "This product keeps the state of every route in its registry, so the blueprint has no State column (your data-hub-roles.md)."
   - "This product adds build steps of its own; I hand them over before you write the Plan Sheet."

   **When nothing is born in the Data Hub**, the intake's first open question is `born_in_lark`: it says once, in plain words, that the Data Hub will hold copies only, and asks once whether one kind of record (the one it names, Order say) should be born in Lark from now on, naming who would do what extra. Read `born_in_lark:` in `bootstrap-progress.md` first: if it is there, this was asked already, so skip the question and tell the skill the answer. Otherwise ask it once, **in his language, meaning for meaning**: the intake prints it in English so that its meaning is fixed, never so that it is read out as English. Keep every part of its meaning (copies only, a fine start, which record, who would do what extra, no if he says no) and add nothing: no reason of your own, no example he did not give. Then write `born_in_lark: <the record he chose, or no> (<date>)` there. ⛔ Never push: no second argument, no "are you sure". On "no", never raise it again, not at 6.3, not at the close, not in a later Station 6. A yes makes that record's table a Source table, and it changes how the work is done: who keys the record into Lark, at which step. The intake's "who would do what extra" is a guess read off the SOP; his answer wins ("Siew Ling keys them, not Mei"), and it goes into the design and into the SOP revision of item 4.
4. **The skill designs, challenges and presents the blueprint.** Its Phase 1 build order is the scope. Let it run as written; this station does not shorten it.

   **Before he agrees the blueprint: the SOP revision, as one item.** The design may change how the work is done, and then the filed SOP changes with it, the way any decided change reaches its After: the SOP is how the work is done, and the Table Registry's names are matched against it. Two things bring a revision; when neither happened, say nothing and go on.
   - **A yes to item 3's question.** The record is now born in Lark: someone keys it in, at a step.
   - **A write the design adds on a record born in Lark**: a field a person fills in after the row exists, which no step of the SOP writes yet (Siew Ling types the invoice number into the order after invoicing). Every such field is a `changes <record> (<field>)` the SOP must carry, or 6.3 never asks how it is done.

   These edits are Station 6's own (the steps below, on the owner's yes given on the spot), so they need no new SOP sitting; any other change to a filed SOP opens one (`breakthrough-sop-builder`). Do it in this order:
   1. **Word the step that keys it in, in his words.** It says the record goes into Lark, and its R is the person who keys it, from his answer (`从 "Orders" group 把每张单打进 Lark 的 Orders`, R Siew Ling). When an After step already does this work, rewrite that step's words by hand. When it is a new step, do not write it into the table yourself: the script inserts it in item 2 and renumbers around it. A write the design adds on an existing step goes into that step's words and `changes <record> (<field>)` into its Data flow row, by hand.
   When the yes is for something the SOP holds only as a `## Known unresolved` line ("<what> lives only in <the chat>; not a record yet"), it is not a record yet and the script refuses it. Before item 2, put it back by hand: a Records row `<record> | <the chat> | none`, the Data flow cells of the steps that touch it, and the Known unresolved line removed. Item 2 then moves its home to Lark at once.
   2. **For a yes, let the script do the rest**, dry run first (a write the design added on its own needs no script: its Data flow line is the whole change):
      a new step: `python3 scripts/station-6/align_records.py born-in-data-hub <sop> --record "<record>" --insert-after <the After step it follows> --row "<Step> | <R> | <A> | <C> | <I> | <Done looks like> | <Read first>" --dry-run`
      an existing step: `python3 scripts/station-6/align_records.py born-in-data-hub <sop> --record "<record>" --step <that After step> --dry-run`
      It shows every row it changes: the record's Records row becomes `Data Hub` with route `-`; the step that keys it in writes `creates <record>`; a step that used to create it loses that write (each printed as a `FLAG:` line); no write on it keeps `in <place>`. With `--insert-after` it also inserts the step and moves every later After step, its Data flow row, every `After step N` in the note (each printed as a `RENUMBERED:` line). It refuses a step whose words do not say Lark. A note elsewhere in the vault that names an After step of this SOP (a Lesson's rule line, say) is not the script's to change: search the wing for the SOP's name and `After step`, and move each one by hand.
   3. **Read him the whole revision as one item**, in his language: the After step that is new or changed, the Records line (born in Lark now), each `FLAG:` line, and each write the design added. He corrects it until it is right; on his yes, run the same command without `--dry-run`.
   4. ⛔ **The Before is not touched.** It is how the work is done today, and staff follow it until the new way really starts. The day the keying really starts, that Before step is rewritten to read exactly as its After step (the SOP Builder's `references/data-flow.md`, section 7), with his yes.
   5. **Then the checks, in this order:** `python3 skills/breakthrough-sop-builder/scripts/sopflow.py check <sop>` has no ERROR, and no ⚠️ that only by-hand (`-`) steps write the record: the step's words say it is keyed into Lark, and sopflow reads them with the same test `born-in-data-hub` used (if that ⚠️ shows, the words were changed since: say Lark in them again); `sopflow.py render <sop> <the SOP's folder>/flow.html` reprints the map from the revised note and the `board.json` beside it: the new step is placed in its person's row by itself (a `NOTE` names it), and the record's boxes follow its Records row. Nobody edits the map by hand. If it says `old map: convert with --convert on the owner's yes`, the SOP was filed before the Studio: ask him once; on yes run it again with `--convert`; on no run it with `--restamp-old` instead and leave the old map as it is: it no longer shows the steps that changed, and nobody edits it by hand (hard rule 8); say that to him once, and that the next sitting on this SOP converts it. Then reprint the Machinery Roster for this wing, `python3 scripts/machinery-roster/roster.py --vault <vault> --wing <the SOP's wing>` (item 4 of Step 11.7 says what the wing is). There is no `--built-state` yet: nothing is built.

   Only then does he agree the blueprint, and 6.3 reads the revised SOP.
5. **Before the skill writes the Plan Sheet, run 6.3 (the four things) with the owner**, then hand the skill the block from 6.4 to copy into the sheet.
6. **The blueprint and the Plan Sheet are filed by the vault's own law** (doctrine §0), like any other note, with a line in `99_Meta/filing-log.md`. The Plan Sheet's path is what the build sitting needs.

When the owner stops before the Plan Sheet is filed, leave Step 11 unticked: the blueprint so far is in this conversation only, so say in one line that the design sitting starts again from the SOP next time (the intake makes that quick), and stop.

### Step 11.5: The build sitting (6.2, a fresh session)

The build runs in a new session whose folder is the vault, opened by setup's pattern (`modes/setup.md`, "Opening a new session"), with these words to say in it: "Build my Lark Base from `<Plan Sheet path>`. Follow the rules in it." In the Claude desktop app, offer to open it for him now with those words as its first message; in a terminal, give `cd "<vault path>" && claude` and the words. That session follows the sheet, its own rules and the steps this station added, with the same profile. ⛔ The design session does not build: the design conversation and the build never share one crowded session (the skill says so, and it holds here).

When the build session finishes (every step done and read back, the acceptance table agreeing with his two real records), tick Step 11.5 and come back to Step 11.7 in either session. A build that stopped part way stays unticked: the Plan Sheet's own Status block says where it stopped, and the next build session resumes from it.

---

## 6.3 The four things the skill does not know (used by Step 11)

Asked in the design sitting, after the blueprint is agreed and before the Plan Sheet is written, one question per turn.

**No Source table in the blueprint**: things 2 and 3 are skipped. They belong to Source tables, because a Mirror is written by its Pipe alone. Say one line, in his language: "Every table here is a copy of where the work really happens, so there are no owner columns and no approvals to set; both start the day one of your records is born in Lark." Things 1 and 4 still run: every Mirror is registered, and `configure` is done now, so the backup starts by itself the day the first Source table appears.

### 1. Every table goes into the Table Registry, through the registry script

Never typed by hand. `registry.py register-table` writes one row per Data Hub table: its live name and ID (read from Lark, so they cannot be mistyped), `Source` or `Mirror`, the Data Owner (solo: the Chief; organization: the blueprint's Data Owner, passed as `--data-owner`, which is the SOP's: its `## Company layer` Data Owner row, or else the `A` of the step that creates the record, read back to them for a yes), `Backup` ticked for Source tables only, the row count, and for a Mirror the software it is born in. It refuses a Source table that has not been stamped (thing 2), an `Approval` line that does not read, and an `Approval` without both approvers. Running it again updates the same row. Nothing is asked here: the blueprint's roles decide Source or Mirror. A Mirror's `Pipe` stays blank until that Pipe is installed (an add-on); the last sync time lives on each Mirror row, never in the registry.

### 2. Every Source table is born with its three ownership columns

`registry.py stamp-source-table` adds `Owner` (a person column), `Created by` and `Last modified by` (system columns nobody can forge) right after the table is made, before any row goes in. Nothing is asked: it is the rule. In solo every row's `Owner` is the Chief. Say once, in plain words, why it is there from the first day: the day a second person joins, "who may see which row" is decided by "they created it, or they are its Owner", and rows written today already carry both. Two facts to keep straight (tested on a real tenant): Lark does not stop a staff member filling `Owner` with someone else at the moment they add a row, so the auditor's report of rows where `Owner` differs from `Created by` and the creator is staff ships with the staff role, as a required check, not a backup; and the staff role itself (row condition, `Owner` not editable by staff) is set the day staff first reach the Data Hub, not at this station: the go-organization add-on's Step O9 derives it from the Table Registry (`org.py staff-roles`, [go-organization.md](go-organization.md)).

### 3. Which writes need a manager's approval, and how each `changes` is done

**Solo: neither question is asked.** The approval columns of the Table Registry stay empty (the registry schema says so for solo), because nobody but the owner writes, and his own Session already says the three kinds of write back to him and waits for his yes. Say that in one sentence and go on. They are asked table by table the day a second person joins (the go-organization add-on's Step O8, which runs thing 3 below for every Source table, [go-organization.md](go-organization.md)).

**Organization: for each Source table, in turn.**

- First the floor, said once and not asked: anything that touches money, is seen outside the company, or is written into other software always needs approval, and nobody can switch that off.
- Read the SOP's `## Data flow` for the steps that write this table's record. A step with class `money`, `outward` or `approve` already says what the owner wants approved; offer it as the answer and let him correct it. The SOP was revised before the blueprint was agreed (Step 11, item 4), so it carries the writes the design added too. Check it against the blueprint first: every field of this table a person fills in after the row exists has its `changes` line in the Data flow. A field that has none goes back to that revision now, before any question here; ⛔ never ask the three ways for a write the SOP does not carry, and never leave one unasked.
- Ask: "Does adding a new <table> row need a manager's yes?" (`creates`)
- For every `changes <record> (<field>)` the SOP has on this table, the ones the revision added included (and every `changes <record>` with no field: ask which fields first), ask which of three ways it is done:
  - **worked out by itself**: the value follows from other records (a status from whether a delivery exists). It becomes a formula field in the Plan Sheet; nobody writes it.
  - **the person changes it directly**, after their own Confirmation Card. No approval line.
  - **a manager approves it** (a change request). It becomes an `Approval` line `changes <field>`.
- **An answer with a condition**: "only new customers' credit, and a discount above 5%". Never round it up to "always" or down to "never". The condition becomes one formula column on that table that reads true or false, named in his words, and the line ends with it: `creates when 需审批`, `changes Discount % when 需审批`. One condition per line: two conditions (new customer **or** discount above 5%) go into the same formula, never into two `when`s. Hand the column to the skill to put in the blueprint and the Plan Sheet's formulas (its `from-sop.md`). The formula column is changed only by the Data Owner and him, through a change request like any other.
  - **Work each input out from the data where it can be.** "A new customer" is something the Data Hub already knows: a customer with no earlier order. So 「新客户」 is a formula of its own, counting that customer's earlier orders (the schema skill's `lark-mechanics.md` has it, tried in Lark), and 「需审批」= `OR([新客户], [Discount %] > 5)`. ⛔ Never a checkbox someone ticks, bare or wrapped in a formula (`OR([New customer])`, `[New customer]=TRUE`): whoever ticks it decides whether the approval happens, and the registry refuses both. Say plainly, once, when the history is short: a customer who only ever ordered before the Data Hub existed reads as new until his earlier orders are in it, so he is asked about more often, never less.
  - **Say who fills what the formula reads.** An input no data can give (the discount Siew Ling types in) stays a field a person fills, and that is allowed. Say once, in his language, which columns the condition reads and who fills each: "Siew Ling types the discount, so what she types decides whether it reads above 5%." Whoever fills an input can move the threshold. ⛔ Never tell him that the formula alone decides who has to approve. A wrong entry is caught after the fact, from Lark's record history (the auditor, a later add-on), not by the gate.
  - **The floor stays.** For a write that touches money, is seen outside the company or goes into other software, a condition may narrow the approval to the rows that matter (his threshold), never switch it off: the formula must read the row, and a condition that would never be true for a real row (a threshold nobody reaches, a constant) is no answer. Say so and ask again.
  - `register-table` and `registry.py check` read the condition against the table's live columns, and so does `sopflow.py check` against built-state: a missing column, any other kind of column, a hand-ticked checkbox, a formula whose every input is a hand-ticked checkbox, a formula that does not read as true or false, and two conditions on one line are each reported as written wrong, and the table then needs approval for every write until it is fixed. Never skip a line that does not read.
- **What the SOP already says, read back first.** The approver of a step is its `A`; its stand-in and overdue hours are in the SOP's `## Company layer`. When they are there, read them to him and ask for a yes instead of asking again; ask only what is missing, or reads `ask when going organization`.
- When anything on the table needs approval: who approves, who stands in for them, and after how many hours it is overdue. Each person is the Chief (`me`) or an `open_id` looked up with lark-cli, ⛔ never guessed. For the hours, offer **24** as the default and say it is theirs to change: "When an approval waits 24 hours, the approver is reminded; at twice that, 48, it goes to the stand-in, and nothing is ever approved by itself. 24 is the default; a different number of hours is fine." Their number, or 24 on "not sure" or "the default", is `--overdue-hours`; ⛔ never a number he did not say or accept.
- **No stand-in** ("nobody, that one I alone approve"): write him as both, `--approver me --backup-approver me`, and say once, plainly, in his language: while he cannot answer, that order waits; nothing goes through without him. Never invent a stand-in, and never leave the field empty (no gate opens without both).
- **The Lark approval repeats an approval step the SOP already has** (Lim's 「OK 批」 reply in the "Orders" group, After step 6): ask once which one counts, the approval in Lark or the step. The other is revised through Step 11 item 4, read to him as one item: the step's words say what it is now (a notice to Ah Hock, or nothing: then it goes), its Data flow class loses `approve`, and the record only that step made (`Credit or discount approval`) is asked about too: a message people still read stays, renamed in his words for what it is now; one nobody needs any more leaves Records with every read of it. Never leave two approvals of one decision, and never one approval with a Records row still named for the other.
- **The Table Registry is the floor; an SOP step may be stricter, never looser.** If the owner sets an approval that an SOP step writes without `approve`, say so now: either the step gets `approve` in the SOP, or the table's line goes. The closing check (6.5) prints a ⚠️ for any that slipped through.

Mirror tables get no approval: only their Pipe writes them, copying the software. Approval belongs where the record is born.

Write the answers down as the exact `register-table` arguments (`--approval` once per approval line, the flag repeated for each, `--approver`, `--backup-approver`, `--overdue-hours`): a table where a new row and a change to its amount both need a yes reads `--approval "creates" --approval "changes Amount (RM)"`, and `register-table` keeps and reads back every line; 6.4 carries them into the Plan Sheet. ⛔ The approval columns are the Chief's alone: only their Session writes them, through this script.

### 4. The backup

Source tables are backed up; Mirror tables are copies of other software and are not. `register-table` ticks `Backup` on every Source table, so the backup script finds them in the Table Registry. **The exact commands are in `scripts/backup/README.md`**; read them there, never from memory. Station 6 owns three of them: `configure` once (a folder on this computer and a folder that syncs off it, which must already exist: ask the owner which, one question per turn), then the first `run`, then `verify`, which is "the first backup reads back". `configure` goes here in the design sitting; `run` and `verify` go at the end of the build (6.4). How it runs from then on: a solo with no Remote Port, no Pipe and no Watcher runs it at end of day (the command base already does); once a Remote Port, a Pipe or a Watcher is installed, that add-on's install step schedules it daily on that machine as well. A machine that runs it on schedule is a desktop Mac that stays on, never a laptop (the company side's installers refuse a Mac with a battery); it catches up after a restart or a power cut.

---

## 6.4 The block the Plan Sheet carries (written at Step 11, run at Step 11.5)

Hand the skill this block, filled in with the real values, to copy under "Steps added by the caller" (its plan-sheet.md). Each line names the checkpoint it belongs to, and the skill writes it into the sheet at the end of that checkpoint, marked `(added by Station 6)`, exactly as its plan-sheet.md says; the build session runs it there and moves nothing. Fill the `<...>` by the rules under the block: the build session never chooses between wordings.

```
Station 6 steps. Registry state file: <state>. Profile: <p>. Registry script: <payload>/scripts/registry/registry.py.
These are the only commands that touch the registry. Never type into the registry Base by hand.

- The target Base is the existing Data Hub <url>. Do not create a Base. Lark's default table "Table" is left
  alone until the step below removes it; do not rename it into a CP1 table.
- After each Source table is created (CP1, CP2, CP3), before any row goes in:
    python3 <registry> --profile <p> stamp-source-table --state <state> --table-id <its tbl id>
  Read back: PASS. Every row entered in a Source table has Owner = <Owner line>.
- After each Mirror table is created (CP3), before any row goes in (CP7's hand import included):
    python3 <registry> --profile <p> stamp-mirror-table --state <state> --table-id <its tbl id>
  It makes the four receipt columns (Source Ref, Sync Status, Last Synced, Sync Note) exactly as the
  registry schema says, so the Pipe installed later can read them. Do not type these four by hand.
  Read back: PASS.
- As soon as the first real table exists (the end of the first checkpoint that creates one; a design
  with no parent table creates none in CP1):
    python3 <registry> --profile <p> remove-default-table --state <state>
  It refuses when the default table holds anything: then stop and show the owner what is in it.
- After CP3, one line per table of this build:
    python3 <registry> --profile <p> register-table --state <state> --table-id <tbl> --role Source
        [--approval "<line>" [--approval "<line>" ...] --approver <me|ou_...> --backup-approver <me|ou_...> --overdue-hours <n>]
    python3 <registry> --profile <p> register-table --state <state> --table-id <tbl> --role Mirror --source-system "<software>"
  Add --data-owner <me|ou_...> to each line: the blueprint's Data Owner (solo: me). Name each person beside their
  ou_ id in the sheet, so the build session can read who it is.
  Read back: PASS on each.
- After CP8:
    python3 <registry> --profile <p> check --state <state>             (must PASS)
    the first backup: backup.py run, then backup.py verify, exactly as <payload>/scripts/backup/README.md
    says (configure was done in the design sitting). Both must end clean. With no Source table both
    end clean with one line saying everything here is a copy and there is nothing to back up yet.
```

**Filling the block** (write only the wording that fits this company; the others are left out):
- **`<Owner line>`, solo**: `<the Chief's name> (me), the Chief: the only person who writes here`.
- **`<Owner line>`, organization**: the person who keys the row, read off the SOP's After step that creates the record (its R): `<name> (<ou_ id>), who keys it in at After step <n>`. Each person by name beside their `ou_` id, looked up with lark-cli, ⛔ never guessed. While that person has no Lark account yet, the rows of this build are the Chief's: `<the Chief's name> (me), until <name> has a Lark account`, and the build session writes that line in the Status block too. An Owner that differs from the person who keys the row is what the auditor's report looks for later (6.3, thing 2), so it is never set by guess.
- **No Source table**: leave out the stamp item and the `Owner` line, and write in their place: `This build creates no Source table, so nothing is stamped and no Owner is set.` CP8 then enters nothing: add the line `CP8 (no Source table): the two real records are not entered; find both among the rows CP7 imported, and check every number against them with the owner.`

Organization only: the `--approval` lines and approvers are the ones 6.3 settled, written exactly, `when` included. A table with a condition gets its formula column at CP5 with the other formulas, so it exists before `register-table` reads it after CP3: write that table's `register-table` line at the end of CP5 instead, and say so in the block. ⛔ The build session never invents an approval line; a table 6.3 did not settle gets none, and the build session stops and asks.

### Step 11.7: Closing: align the SOP with the real tables (6.5, every time)

The SOP names records in the owner's words; the Table Registry's names win. Do this at the end of every Station 6, and whenever tables are added later: the build may have made one kind of record into one table with another name, into two tables, into a column on another table, or into a view of another table. Those are the four shapes, the same four the schema skill's `data-hub-roles.md` names.

1. `python3 <registry> --profile <p> built-state --state <state> --out <built-state.json beside the state file>`. It records each table's role, columns and views, which the next two items check against.
2. `python3 scripts/station-6/align_records.py check <sop> [<sop> ...] --built-state <built-state.json>`, with every SOP whose records the Data Hub holds. Every record the Data Hub holds must name a registered table; records with route `none` stay outside and need none. The other way round too: every Source table in the Table Registry must be a record in Records, and a record and the table of its name must agree on where it is born. A Source table no record names is almost always a record the owner said yes to having born in Lark while the SOP still says WhatsApp: go back to Step 11, item 4, and revise the SOP first. `apply` refuses to map such a record before that, because it would write that an order born in Lark is made in WhatsApp.
3. For each record it names, ask the owner which is true, one per turn, saying what the build made ("the blueprint put 送货 on the Order table as a column, 签收照片: is that right?"), then, on his yes:
   `python3 scripts/station-6/align_records.py apply <sop> --built-state <built-state.json> --map "<record>=<table>" [...]`
   - renamed: `"Order=Orders"`
   - two tables: `"Order=Orders+Order Lines"` (a change of one named field also needs `--field-map "Order.<field>=<table>"`; the script stops and says so)
   - a column on another table: `"Delivery=Orders (签收照片)"`: the record leaves `## Records`, and its writes become `changes Orders (签收照片)`.
   - a view of another table: `"Overdue list=Invoice Table [Late]"`: the record leaves `## Records`, its reads become `Invoice Table [Late]`, and a `creates` on it is dropped, because nobody creates a view. The view must already exist in Lark (built-state lists it); the script refuses a view it cannot find.
   **Where each write is made.** A record born in other software (an invoice born in SQL Account) reaches the Data Hub as a Mirror, and only its Pipe writes a Mirror. So when the table a write now names is a copy, the script keeps the write where the person makes it: `changes Invoice (paid)` becomes `changes Invoice Table (paid) in [[SQL-Account]]`. ⛔ Never move a person's write onto a Mirror. `check` names any write that still does, and any `changes <table> (<field>)` whose field is not a column of that table, each with its way out.
   Run it with `--dry-run` first and show him the two tables it would write. Read him every `FLAG:` line it prints (a step whose write was dropped or changed by a view) and let him correct it. It rewrites only `## Records` and `## Data flow`; the step tables are his words and are never touched. Its last line must read "Aligned".
   **Then the map.** A record that became a column or a view leaves `## Records`, and its boxes leave the map with it: the map draws a record's boxes from Records, so nobody adds or removes one by hand. Render the map:
   `python3 skills/breakthrough-sop-builder/scripts/sopflow.py render <sop> <the SOP's folder>/flow.html --built-state <built-state.json>`
   (the map is `flow.html` in the folder named after the note, beside it, with its `board.json`). It reprints the map from the aligned note. On a map filed before the Studio it says `old map: convert with --convert on the owner's yes`: do exactly as Step 11 item 4.5 says (ask him once; `--convert` on yes; on no `--restamp-old`, the old map left as it is).
4. `python3 skills/breakthrough-sop-builder/scripts/sopflow.py check <sop> --built-state <built-state.json>`: no ERROR. A ⚠️ that a step writes more loosely than the Table Registry's approval floor goes back to 6.3's last rule. Then reprint the Machinery Roster for this SOP's wing only:
   `python3 scripts/machinery-roster/roster.py --vault <vault> --wing <the SOP's wing> --built-state <built-state.json>`
   `<the SOP's wing>` is the top folder of the vault the SOP sits in (for `05_Lim-Hardware-Wing/03_SOP/Order-to-Payment.md`, it is `05_Lim-Hardware-Wing`). ⛔ Never without `--wing`: without it the roster reprints every business wing in the vault against this business's tables. Every page now shows the real table names.
5. **The proof**: the owner tells his Session one real record of this process ("add today's order from 陈氏: 20 boxes of A3"); the Session writes it to the right table with `Owner` filled by 6.4's rule; he opens Lark on his phone and finds it. Then the first backup's read-back is shown to him (the file and the count it read back). Neither is said done until it is seen.
   **With only Mirror tables** the proof never writes into a Mirror: only its Pipe writes one. The owner names one real record that has already been copied in ("the invoice for Kim Lee Builders"); the Session reads it back from its Mirror table with the time it was last copied (the Mirror's last-sync column, `Last Synced` in the Plan Sheet's naming), and says both to him; he opens Lark on his phone and finds the same row. In place of the backup's read-back, show him the backup's own clean line: everything here is a copy, the originals are in `<software>`, and there is nothing to back up yet. Neither is said done until it is seen.

### Step 7.9 F: Wiring check, Station 6

Read, do not repeat: every item below is a command Step 11.7 or the build already ran, run once more now, read only. Write one line per item in the body of `bootstrap-progress.md`, with the command's own last line.

- `registry.py check --state <state>` reads PASS.
- `align_records.py check <sop> [<sop> ...] --built-state <built-state.json>`, with every SOP whose records the Data Hub holds, reads "Aligned" (exit 0). That line is also the only ground for the close's "your SOP now names the same tables Lark does".
- `sopflow.py render <sop> <the SOP's folder>/flow.html --built-state <built-state.json>` exits 0 with no `ERROR` (on a map filed before the Studio and kept unconverted, `--restamp-old` as Step 11 item 4.5 says; it prints no `MAP` line, and the old map is never fixed by hand).
- `sopflow.py check <sop> --built-state <built-state.json>` has no ERROR.
- `backup.py verify --state <state>` (as `scripts/backup/README.md` says) reads back clean. With no Source table it exits 0 with its line that everything is a copy and there is nothing to back up yet: that line passes.

Anything else: name it in plain words and go back to the step it belongs to. ⛔ The close does not run on a red line.

### Step 8 F: Station 6 close (6.6)

Write `setup_station: 6` into `bootstrap-progress.md`, then the close, in the same shape and with the same three disciplines as every station close (`modes/setup.md`): only what is really on disk or in Lark, numbers that a check really counted, and ⛔ never "later", "at home" or "when you have time".

> **Station 6 is done: your tables.**
> You now have: `<N>` tables in your Data Hub, every one in your Table Registry; the record you just told your Session, on your phone; and a first backup, read back, at `<path>`. Your SOP `<name>` now names the same tables Lark does.
> Open Lark on your phone and look at `<table>`.
> Setup is complete. Three things can be added, each when you say so: a Pipe that copies records in from `<software from the SOP's Records, if any>`, your Remote Port, and a second person in the company. Add one now?

With no Source table, the close says the same with three changes:

> **Station 6 is done: your tables.**
> You now have: `<N>` tables in your Data Hub, every one a copy of `<software>` and every one in your Table Registry; the record your Session read back, last copied at `<time>`, on your phone. Your SOP `<name>` now names the same tables Lark does.
> Nothing here is yours alone yet: the originals stay in `<software>`, so there is nothing to back up today. The backup starts by itself the day your first record is born in Lark.
> Open Lark on your phone and look at `<table>`.
> Setup is complete. Three things can be added, each when you say so: a Pipe that copies records in from `<software from the SOP's Records, if any>`, your Remote Port, and a second person in the company. Add one now?

⛔ **"Your SOP now names the same tables Lark does" is said only from a check**: Step 7.9 F's `align_records.py check` line read "Aligned" (which also means every Source table is a record of the SOP). Without that line the close does not run at all; never say the sentence from this template alone.

In both closes, when Step 11 revised the SOP (item 4), add one line before "Open Lark": `Your SOP <name> now says <record> is born in Lark: <who> keys it in at step <n>. The Before stays as today until <who> really starts.`

`<N>` is the count `registry.py check` and `built-state` read, not an estimate. Name only the add-ons this owner's SOP makes real (a Pipe only when a record comes in from software). ⛔ Nothing else is offered: no new SOP, no new table.
