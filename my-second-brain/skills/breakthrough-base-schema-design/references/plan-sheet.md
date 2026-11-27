# The Plan Sheet

The blueprint is for the owner to read. The Plan Sheet is for a **fresh session** to follow: the owner opens a new Claude Code session, points it at the sheet, and that session builds the Base. The build session was not in the interview and must never need it, so the sheet carries everything: what to build, in what order, how to prove each step, where to stop, and what it must never do.

Write it after the blueprint is agreed, as a separate markdown file named `<Business>-Base-Plan-Sheet.md`, saved beside the blueprint. In a second-brain vault, the vault's own filing rules decide where both land.

## Writing rules

- **Everything exact.** Table names, field names, field types, select options, formula text, link directions, view filters: written out in full, exactly as they will be created. The build session copies; it does not interpret.
- **What Lark cannot be told exactly, say so.** An auto number's format is written with one example (`plain number, no prefix: 1, 2, 3`); the Base's time zone is written in the sheet (from the caller when it settled one, [lark-mechanics.md](lark-mechanics.md)); a display format Lark refuses through the CLI is marked as a step the owner does by hand ([lark-mechanics.md](lark-mechanics.md)), and so is a view's group totals: lark-cli sets the grouping and cannot set the totals, so a view that wants grouped totals is two steps, the grouping by the build session and the totals by the owner, written with where to click.
- **Every acceptance number has a case that is not zero.** A check that expects 0 also passes when its filter matches nothing; ask the owner for a record that makes each number move, or say plainly which number is only checked at zero.
- **Blanks stay blank, loudly.** Any figure the owner did not give (a tax rate, a currency, a commission percentage) is written `⬜ ASK OWNER: <question>`. The build session stops at that step and asks. ⛔ Never fill a blank to make the sheet look finished.
- **The blueprint's Phase 1 only** (its first build phase, not an interview phase), unless the owner asked for more. Later phases are listed at the bottom as "not in this build".
- **The source map is copied in whole.** It is the law of the build: it decides which tables are Mirrors and therefore what nobody may type into.
- **A caller's steps are copied in whole, too.** When the design was run for a product that adds its own build steps (a second-brain setup's Station 6 hands over a block of them), they go under "Steps added by the caller", exactly as given, at the place the caller names, and the build session follows them like the rest.
- Written in English for the build session, with the owner's own names for tables and fields. A Chinese table name stays Chinese.

## Template

````markdown
# <Business> Base Plan Sheet

Made: <date> · From: <Business> Base Blueprint · Owner: <name>

## How to use this sheet
Open a new Claude Code session in this folder and say:
"Build my Lark Base from <this file's name>. Follow the rules in it."

## Rules for the build session (read before anything else)
1. This sheet is the whole job. Build exactly what is listed, in the order listed. Add nothing that is not on it, and touch no other Base.
2. Use the Lark skills installed in this session for every Lark command. If the right command does not exist or refuses, say so plainly and stop that step. Do not improvise a workaround.
3. After every step, read the result back from Lark with a list command (list tables, list fields) and compare it with this sheet. A command saying "ok" proves nothing; only the read back counts.
4. Never create an automation, a workflow, a sync, or anything that writes to another system. Routes in the source map are built later, as a separate job.
5. Never type into a Mirror table, except the hand import in the checkpoint that says so.
6. Never invent a figure. A step marked ⬜ ASK OWNER stops until the owner answers.
7. Never delete or change the type of an existing field or table without the owner's yes in this session. Changing a field's type can silently rewrite its values.
8. Stop and wait for the owner's yes at the three points marked ✋. At every other checkpoint, tell the owner in two plain sentences what now exists, then continue.
9. Keep the Status block at the bottom up to date as you go, so a later session can pick up where this one stopped.
10. A step marked **By hand in Lark (the owner)** is his, because lark-cli cannot do it: say it to him with where to click, stop until he says it is done, then read back what the build itself set.

## Before you start (preflight)
- [ ] The Lark CLI answers and is logged in, to the right Lark (international Lark and Feishu are different services; check which one the owner uses).
- [ ] The Lark Base skill is installed in this session.
- [ ] The owner's Lark admin has approved the app's permissions, and the CLI was logged in again after approval.
If any box fails, tell the owner in one sentence what to install or ask for, then stop.

✋ **Confirm the target.** Create a new Base named "<name>", or build inside this existing Base: <URL>. If it is an existing Base, list what is already in it and show the owner before changing anything. A new Base may come with a default table already in it: rename it into the first table of CP1 rather than leaving it or deleting it, unless a step added by the caller says how that table is handled (then follow that step and leave the table alone until it).

## Source map
<copied in whole from the blueprint>

## Steps

### CP1 · Parent tables only (people, counterparties, classification), with their own plain fields
1. Create table `<Name> Table` (role: Source). Fields:
   | Field | Type | Options / format |
   |---|---|---|
   Read back: list fields, compare.
   Then rename the table's view to `Grid` (`+view-rename`, the view's id from `+view-list`) and read it back with `+view-list`: Lark names the view of a table made through the API in its own language.
...

### CP2 · Create the spine table, with only its own plain fields
### CP3 · Create the child tables, with only their own plain fields (Mirror tables get their four receipt fields here: Source Ref, Sync Status, Last Synced, Sync Note, plus their match key if they have one)
When a caller's step makes the four receipt fields with its own command, as a second-brain setup does, that step makes them and nobody types them.
### CP4 · Links (create from the child pointing at the parent; rename the reverse field on the parent immediately, before anything references it)
### CP5 · Formulas (pull-throughs on children first, then totals on the spine; totals over Mirror rows use the match key, written out in full), then the period table if it is in this build
### CP6 · Views (one line each: name, type, grouping, filter, who reads it), and forms only if the blueprint puts them in this build
A view that wants group totals gets one more line after its own, written as:
**By hand in Lark (the owner): the totals of `<view>`.** Open the Base, the `<Table>` table, the `<view>` view. At the bottom of the `<field>` column, click the statistics cell and choose `<Sum or Count>`; Lark then shows it on every group. Tell me when it shows.
The build session runs it by rule 10 and reads the view's grouping back. lark-cli cannot set the totals, so the session never tries.
### CP7 · Hand import into Mirrors (only if the source map lists one)
✋ Ask the owner for the export file from the home system, and make sure it covers the two real records CP8 will use, or CP8 cannot check what is owed on them. Import it, set `Sync Status = Imported by hand` and `Last Synced` = the export's date on every row, then count the rows and compare with the file.
Report the import to the owner as a row count and names, never as an amount or a total (customer names and invoice or order numbers are fine): CP8 asks him for those figures, and one he has just heard from this session is no check.
### Steps added by the caller (only when the design was run for a product that hands over its own steps)
Copied in word for word. A step the caller ties to a checkpoint ("right after CP3") is written at the end of that checkpoint instead, marked `(added by <caller>)`; the rest stay here. The build session runs them like any other step, with the same read-back rule. ⛔ This skill never writes these steps itself and never edits them.

### CP8 · Acceptance
✋ Ask the owner for two real past records, one that went smoothly and one that went wrong. Enter them into the Source tables. Then fill the table below from what the Base shows, and check each number by hand with the owner.

| Monday question | Where it comes from | Expected (owner says) | Base shows |
|---|---|---|---|

⛔ **Every "Expected" is said by the owner**, one per question, before the Base's figure is read out, and it is his own number, from memory or his own books, never one this build or the design sitting read out to him: the build session asks for it and never derives it from another answer, from his figures elsewhere in the sheet, or from the Base. A question that ranks or orders ("who owes most", "biggest first") also says which row the owner expects at the top, and "Base shows" is read from the **first row of the view as Lark displays it**, never from a record list sorted by the session. A grouped view cannot answer a ranking (its groups are in the group field's order; lark-mechanics.md): when the view is grouped, the row is a mismatch, and the build stops.

Any mismatch means the design or the build is wrong. Write it in the Status block and stop.

## Not in this build
- <later phases, each one line>
- Routes: <each route, its current state; none of these are built by this session>

## Status
| Step | Done | Read back matched | Note |
|---|---|---|---|

Routes: <kind> · <state>   (leave this line out when the caller keeps route state in its own register)
Last session: <date>, stopped at <step>, because <reason>
````

## How the build session resumes

A second session given the same sheet reads the Status block first, then lists what exists in the Base and compares it with the sheet up to the last finished step. ⛔ If the Base no longer matches (someone renamed a field, deleted a table, added columns by hand), it reports the differences to the owner and waits. It never "repairs" toward the sheet on its own, because the owner may have changed the design on purpose.

## What done means

The build is done only when every step is marked done with its read back matched, the acceptance table is filled from the owner's two real records and every number agrees, and the Status block says so. A Base that has never had a real record through it is a drawing, not a system.

Routes are not part of done. Each stays at the state it has reached, written honestly in the Status block: a hand import is "Base structure ready", not "Mirror connected".
