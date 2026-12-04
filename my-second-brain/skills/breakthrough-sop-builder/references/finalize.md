# The gate, the tables, the note, and the filing

Loaded in two parts. **Section 1 and section 2 at stage 4**, where the vagueness gate locks the Before at the end of the upper half and the board is printed as the Before table. **The rest at stage 7, Finalize** (`Step 7 of 7 · We file it`).

In order across the sitting:

1. Run the vagueness gate on today's approved picture (stage 4).
2. Lock the Before board and print the Before RACI table from it (stage 4). The After table is printed the same way from the After board.
3. Fill the SOP note around its printed tables (stage 7).
4. Run the checker on it and settle what it reports.
5. Show the whole note and get the owner's yes.
6. File it (six actions, in order).

**The gate runs before the sign off, not after.** People say OK because they want to stop, so "the owner approved it" is not evidence that a new employee could follow this. The gate is the part that does not want to stop.

---

## 1 · The vagueness gate

Five checks. Run all five against every step of today's approved picture before the Before is locked. A check that fails does not get waved through and does not get fixed by you: it becomes one question back to the user (see the recovery protocol below).

### Check 1: every step is a verb plus something you could see afterwards

If the step finished and nothing anywhere changed, it is not a step, it is a feeling.

- **FAIL**: `Follow up with the customer.`
- **PASS**: `Call them, then write the outcome into the History section of their client note.`

Another pair, same check:

- **FAIL**: `Do the accounts.`
- **PASS**: `Check the notebook against the bank deposits, and tick the notebook line once they match.`

When the honest answer is that nothing visible is left today (a chase by phone that leaves no trace anywhere), the step still passes: the verb is real, and `Done looks like` says exactly that, in the owner's words. Do not invent a record to make it look finished; the missing trace is a fact about today, and the lower half bites on it.

- **PASS**: `Call each overdue customer.` · Done looks like: `Nothing is written down today; finished when every overdue customer has been called.`

### Check 2: the R of every step is one specific person or one specific role

A role is fine when it resolves to exactly one person on any given day. "The team" resolves to nobody, which is why nobody does it.

- **FAIL**: `R: the team` (also fails: `R: everyone`, `R: whoever is free`, `R: us`)
- **PASS**: `R: Ah Ming (delivery rider)` or `R: whoever is on counter duty that morning`

Two names in one R (`R: Lim or Mei`) fails too, unless a rule picks one of them each day, and then the rule is the R, as above. Otherwise ask who usually does it: that person is the R and the step's box sits in their row, and the other one goes to `## Special cases` ("if Lim is out, Mei does it"). Two names in one R draws one box in two rows and gives two people the same permissions on every record the step touches.

### Check 3: the process has a start event and a finish test

The start is an event that happens in the world, not a time of day and not an intention. The finish is something you can check and get a yes or no from.

- **FAIL**: `Starts when we get an order, ends when it is done.`
- **PASS**: `Starts when a message with a quantity lands in the shop WhatsApp. Finished when the delivery photo is in the order folder and the payment shows in the bank.`

### Check 4: the only-the-owner question was asked

This check is about the asking, not about the answer. It passes when the question was put to the user and the answer was recorded. **It does not require the section to contain anything.**

- **FAIL**: writing `Step 4, bank approval (authority)` into the section because that step looked owner shaped, when the user was never actually asked.
- **PASS**: `None. Asked: the supervisor holds the bank token and can approve payments too.`

⛔ **Never force at least one step into this section.** Forcing it manufactures a bottleneck that does not exist, and a fake bottleneck is worse than no section at all.

⭐ And say this out loud when the section comes back empty: **a process where no step depends on one particular person is the most valuable finding in the whole session.** That process can be handed over whole, today. Most cannot. Do not let it read like a blank the user forgot to fill.

### Check 5: every record's home today is named

Every record the process writes down has a named place it lives today, and the hands it passes through. When the same record lives in two places today, that is written down as exactly that, not tidied into one: it is a fact about today, and it is one of the first things the lower half bites on. (The rule that the After gives every record one home is [data-flow.md](data-flow.md) section 5.)

- **FAIL**: `The customer's phone number is in the system somewhere.`
- **PASS**: `Phone number: typed into the CRM by Mei, and copied by hand into the Lark sheet by Raj. Two places today.`

### Recovery protocol

When a check fails:

- **One question at a time.** Not a list of five failures. Fix one step, then re run the checks, then ask the next.
- ⛔ **Do not pass it through** with a note saying it is a bit vague. The whole point of the gate is that it does not have a "close enough" setting.
- ⛔ **Do not write the better version yourself and ask them to confirm it.** They will confirm anything at this hour. Ask the question that makes them say the specific thing, then use their words.
- ⛔ **When the honest answer is "only my staff know", the gate does not pass and the sitting stops.** Never drop the step, never record it as "to ask", never move it to `## Known unresolved`, never lock the Before around it. Draft the forwardable WhatsApp message for that staff member, save it in `_Draft-State.md` under `## Waiting on staff`, leave `stage:` where it is, and stop (SKILL.md, stage 2). The gate runs again when the answers are in.

The question shape that works: ask what they would actually see, or actually touch, at that moment.

> "You said reconcile the accounts. If I stood next to you while you did it, what would I see you holding, and how would you know you were finished?"
> Answer: "I check the notebook against the bank, and I tick it."
> The step becomes: `Check the notebook against the bank deposits, tick the notebook line once they match.`

Keep going until all five checks pass. Say why once, and only once: a vague SOP reads fine to the person who already knows the process, and is useless to the person it was written for.

### One more question, once the gate has passed

`owner:` is a required key on the note and it is the A of every row in the table, but nothing in the six stems ever collects it. Ask it here, plainly, in the user's language:

> "When this process goes wrong, who is the person who has to answer for it?"

One name. Not a department, not two names sharing it. That name goes into `owner:` and becomes the A of every row unless the user already named someone else for a particular step.

---

## 2 · From a board to a RACI table

The swimlane already holds three axes. The table is the same information, read row by row instead of at a glance, and nobody types it: `studio.py tables` prints it from the board into `draft.md`, the Before table when the Before is locked at the end of stage 4, the After table from the After board in the same way, and both again at the finish. The printer copies what each card carries, so the card has to carry it right. ⛔ Every After step that does not change is the Before step copied word for word, R included.

- Every step becomes one numbered row, **in flow order**: the printer numbers along the hand-offs, so do not reorder the board to make the table tidy.
- **R** comes from the row the card sits in (the rows are people, that is what they were for).
- **A** is the process owner from the frontmatter, for every card, unless the user named someone else as the one who answers for a particular step. Write it on every card, the owner's name included: the printer prints it as it stands.
- **C** is anyone the user said gets asked before that step can proceed. If nobody, a dash.
- **I** is anyone who gets told after. The hand-off's target row is usually the answer.
- **Done looks like** comes from the system the work lands in plus the artifact from check 1. This column is the one that makes the SOP followable, so it is never blank.
- **Read first** is the page in the vault this step's person should read before doing it, as a `[[link]]`, or `-`. Propose it from the vault and let the owner cut. A page that does not exist yet still gets its link: the checker lists it as a missing page, and that list is how the knowledge still in someone's head becomes visible. Without a vault, write a file name the owner names, or `-`.
- **`Gaps today`**, the small table right under the Before table: one row per check nobody does today, `| <what nobody checks> | <how it is noticed today> |`, both in the owner's or the staff's own words ("DO 号码跳号, 没人对" · "客户自己说没收到货"), each a gap on the Before board (`add-gap`). It comes from stage 2, where an honest "nobody checks that" is written here instead of being turned into a step nobody does. It is part of the Before: it is rendered into the two readers' `{{BEFORE}}`, and the critic must see each one answered. ⛔ Never invent a step for it and never file it under `## Known unresolved`. When there is no gap, the printer leaves the table out.
- **`## Data flow` and `## Records`** are printed from the After board's steps and records in the same breath, keyed to the After's numbers. [data-flow.md](data-flow.md) is the vocabulary.

Three things do not become rows:

- **The first node is usually the trigger, not step 1.** "Customer enquiry comes in" is something the world does, not something a person does, so it goes on the `Trigger` line (`set` on the board's `meta`) and the table starts at the first human action. Check 3 catches this if you miss it here.
- **Branches that are exceptions** go to `## Special cases`, not into the numbered flow. They were kept out of the drawing in stage 4 for the same reason.
- **Summary items the owner declined in stage 5** go to `## Known unresolved`, one line each, with what the summary said. `resolve.md` in the working folder carries every item of the converged summary, each marked with its ruling: read the declined ones only. The accepted ones are already standing in the After, so listing them here would say the opposite of what happened. Declined does not mean deleted, which is the whole reason that section exists.

`## Special cases`, `## Known unresolved` and `## Only the owner can do` are printed too, from the board's `meta` (`special_cases`, `unresolved`, `only_owner`), which you `set` as whole lists; never type them into the note. `## Only the owner can do` is filled from the check 4 answer, one line per step, each tagged with the reason: **authority** (only they are allowed), **skill** (only they know how), or **access** (only they can get in). Those three tags matter because each has a different fix.

---

## 3 · The SOP note

Fill this template. ⛔ Do not add frontmatter keys, do not invent a new type.

```markdown
---
type: sop
lane:
owner:
last_verified:
playbook:
tags: []
---

# <What this process achieves>

## When this runs

**Trigger**: <the event that starts it>
**Finished when**: <the test that says it is done>

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |

| Gap today | Noticed only when |
|---|---|
|  |  |

The step table above is the Before: how the work is done today, and what staff follow until something lands. The After below is the decided new way; `## Data flow` and `## Records` belong to its steps. The day something lands (a machine is installed, or people really work the new way), the matching Before step is rewritten to read exactly as its After step.

## After

| # | Step | R | A | C | I | Done looks like | Read first |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |

## Data flow

| Step | Hand | Writes | Reads | Class |
|---|---|---|---|---|
|  |  |  |  |  |

## Records

| Record | Born in | Reaches the Data Hub by |
|---|---|---|
|  |  |  |

## Only the owner can do

(one line per step, tagged authority / skill / access. Empty is a finding, not a gap.)

## Special cases

(branches that are real but do not belong in the main line)

## Known unresolved

(raised, not settled. Kept on purpose so the next reader sees it too.)

## Company layer

| Question | For | Answer |
|---|---|---|
|  |  |  |

(with a vault only: the company's answers that have no other home in this note, and one Lark automation recipe per step with someone to inform)

## Attachments

(the swimlane and any blank forms live in the folder next to this note)

<!--
How to fill this in (only what §8 of the structure doctrine does not already say)

Filename is the process name, plain, flat in the SOP folder this note sits in (with a vault that
is the wing's SOP floor; the doctrine's floor map, not this comment, says where that is). The
swimlane HTML lives in `<Process-Name>/` next to it: this note is the address, that folder is its
closet.

lane: multi-value, from the closed list deliver / grow / run / build. A process that serves a
  named customer is deliver; if it would still exist with zero growth, it is run. Leave empty
  only when this vault has no lane model.
owner: the one person who answers for the whole process. This is the A of every row unless a
  row says otherwise, which is why the table does not repeat it.
last_verified: the date someone actually walked the process and confirmed the steps still match
  reality. Not the date this file was edited. A stale date is information; a date bumped by an
  edit is a lie. The day this note is first written IS a real first verification, because the
  owner just walked the whole process out loud in the session that produced it, so put that
  date in rather than leaving the key empty.
playbook: optional. Link it when a step needs a judgment call rather than an instruction.

Every step needs a verb and something visible in the Done column. If a row's Done column is
empty, that row is not a step yet.
The Before (the table under When this runs) is always today. The After is the decided new way;
an After step that does not change is the Before step word for word. Data flow and Records
belong to the After's steps (closed vocabulary in the skill's references/data-flow.md); whether
a machine is built lives in the registry, never here. The day something lands, the Before step
is rewritten to read exactly as its After step.
Without a vault the After changes only steps and who does them, Data flow has no Hand column,
Records has no third column, and the sentence under the step table is the no-vault one in
data-flow.md section 1.
An SOP written before Read first, After, Data flow and Records existed is still a valid SOP:
nothing in it has to change, and the scripts read it as steps only.
Company layer: with a vault only, filled at stage 6 by the skill's references/data-flow.md
  section 8. Question is one of: Stand-in and overdue hours (For: After step N), Watcher stand-in
  and overdue hours (For: the Watcher), Data Owner (For: the record), Pipe how often (For: the
  record), Gate bot group (For: the Gate bot), Who maintains (For: this SOP), Notice (For: After
  step N; the Answer is the Lark automation recipe). Answer is the answer, or `ask when going
  organization`, or `not needed`, or `proposal: <answer>` in a vault that joined a company. A
  question whose answer has a home elsewhere (the approver is the step's A, a person's Lark and
  Company role lines on their page, who may see as audience:) gets a row here only while it reads
  `ask when going organization` or `not needed` (Lark and role, For: the person; Who may see, For:
  this SOP). Leave the section out without a vault, and when no question applied.
Only the owner can do: an empty section means every step has a backup. That is the good outcome,
so write "None" rather than leaving it blank, or the next reader will think it was skipped.
-->
```

---

## 4 · The checker

Run `python3 <skill>/scripts/sopflow.py check <the note> --vault <vault> --final` (no `--vault` without one; [data-flow.md](data-flow.md) section 6 has the details). `--final` is the finalize mode: it exits 3 while any `GAP` stands, where plain `check` (used while drafting) does not. Read what it prints, do not trust its exit code alone.

- **`ERROR`** lines are rule breaks (a word outside a closed list, a step or record that does not resolve). Each goes back to the owner one question at a time, like a failed gate check, and the checker runs again.
- **A `floor` finding** of the linter (the same rules the page showed as chips) makes the checker exit 1: like an `ERROR`, it is not his to wave through. It goes back to him one question at a time, with the rule's own `why` sentence, and the change is made on the board (`studio.py unlock --dir <folder> after` first, `lock` again after) and printed again.
- **`WARN`** lines are read out once, plainly, and left to him. `NOTE` lines (software nobody has confirmed yet, a route nobody has asked about, a card the printer placed by itself) are said with the step they sit on and never hold the filing. ⛔ Except a `WARN` that starts `GAP`: a Watcher with no batch interval is not his to leave. Ask it (SKILL.md stage 6), write it into the hand, and run the checker again; the note is not filed with a `GAP` standing, and the roster printer will not print the wing's roster while a filed SOP in it has one (it leaves the old page untouched).
- **Missing pages** are said out loud as a number with the names: "this process needs N pages that do not exist yet". That is the to-write list for the knowledge still in someone's head; nobody writes them tonight.
- **Before and After** in one sentence: "N of the M After steps already read as today; still to land: steps ...". Without a vault the sentence is said the same way.
- **Records and machines** are said in one sentence each: "the Data Hub will need at least these N kinds of record" and, with a vault, "the After needs N machines, none built yet". Without a vault there is no machine sentence.

## 5 · Filing: six actions, in order

1. **Write the note** to `<sop_home>/<Process-Name>.md`, flat, using the template above. `sop_home:` in `_Draft-State.md` carries the destination that stage 0 resolved from the doctrine's floor map (or the folder the owner chose, without a vault); use it as it stands, do not re-derive it here. Its tables are never typed: print them straight into it, `python3 <skill>/scripts/sopboard.py tables <working folder>/board.json <the note>`, which replaces the template's region from the `**Trigger**` line to the end of `## Known unresolved` and leaves the rest. The lists of section 2 print with them.
2. **File the board, then render the map.** Copy `board.json` from the working folder into `<sop_home>/<Process-Name>/`, then run `sopflow.py render <the note> <sop_home>/<Process-Name>/flow.html`. It writes the Studio page in read-only mode from the finished note, with the `board.json` beside it for the layout; its status line reads `Final · the canonical SOP is the md next door: <Process-Name>.md` by itself, because it was printed from the note. Read out any `NOTE` it prints about a card it placed by itself. When the folder already holds an old map (from before the Studio), `render` exits 4 and touches nothing: ask the owner once whether to convert it; on his yes run it again with `--convert` (the old one is kept as `flow.old.html`); on no, the old map stays as it was and you say once that it does not show this change. That folder holds the map, its board and the Build Pack (and, after a conversion, the old map), nothing else. From here on nobody edits the map by hand.
3. **Update `_SOP-Menu.md`**: move this process out of `## Happening but not written` and into `## Written`, as `- [[<Process-Name>]] · lane: <value>`. If it was never in the gap section, just add the line; on a wing's first SOP this creates the menu (see `sop-menu.md` for the file itself). It comes before the roster because the roster is printed beside the wing's menu and refuses a wing that has none, so one order works for every SOP, the first included.
4. **Reprint the Machinery Roster** (vault only): `roster.py --vault <vault> --wing <business>`, the wing named in `_Draft-State.md`. It reprints that wing's `Machinery-Roster.md` beside its `_SOP-Menu.md` whole and re-stamps every SOP map in the wing with the wing's machine numbers; another business in the same vault keeps its own roster. Read its last section out: what is waiting for the owner. Skip this entirely without a vault, silently.
5. **Append one line to `filing-log.md`**, which lives on the doctrine's own floor (the folder detection found the doctrine in): date, what, where, which rule decided it. Skip this entirely without a vault.
6. **Stop the Studio** (`studio.py stop --dir <working folder>`), **rename the working folder to `<Process-Name>-sop-draft` if it is still carrying the name it was given at stage 0, then ask one question about it**: delete it, or move the whole folder to the archive (the floor §1 of the doctrine marks as the archive, in a vault; without one there is no such folder, so ask the user to name the one they want). Do not decide this for them, and do not leave it sitting in the Inbox unanswered.

**Then print the Build Pack**: `python3 <skill>/scripts/sopboard.py buildpack <the note> [--vault <vault>]` writes `<sop_home>/<Process-Name>/Build-Pack.md` whole, from the After minus the Before, `## Records` and the roster's machines: changes that need no machine, by person; with a vault, then the vendor questions for every record with route `unknown`, connecting Lark, the tables, the Pipes, the Watchers, the Gate bots (anything off the factory menu listed as waiting on the product), and walking the process again. Each pack ends with the test that proves it landed. Printed twice, it is the same file; nobody edits it by hand. With a vault, offer to open its tasks under a project, through the vault's own project and task rules: you propose, the owner rules. Without a vault it holds the first pack only, with no machine word, and you offer nothing more. This skill builds none of it.

Then close by telling them where the note is and what the next person would do with it.

---

## 6 · When there is no vault

Same actions with five differences:

- **No filing log and no Machinery Roster.** Skip actions 4 and 5 silently, do not explain them.
- **Both halves, the lower one for process and people only, with the record-only tables.** `## After` and the After board are there as for anyone, but they change only steps and who does them, and the After board carries no Data Hub row and no badges; Data flow keyed to the After steps and without `Hand`, Records without the route column, `Born in` is where the record will really live in the new way, and the no-vault sentence under the step table ([data-flow.md](data-flow.md) sections 0 and 1). No Session, no bot, no Lark, no Data Hub in the note or in the chat.
- **No `## Company layer`.** Its questions belong to a company on Lark; leave the section out.
- **`lane:` stays empty.** The four lanes belong to a model this user has not installed. Do not fill it with something that looks close.
- **The menu is created in place.** On the first finalize, write `_SOP-Menu.md` into the SOP folder the user chose at stage 0, same template and same admission test as the vault version.

Everything else is identical: the note is the canonical copy, the read-only map sits in a folder next to it with its status line final and no vault word in it, the Build Pack beside it holds only the changes that need no new tool, and the working folder gets the same one question.
