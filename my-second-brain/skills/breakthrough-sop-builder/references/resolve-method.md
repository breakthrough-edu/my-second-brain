# Stage 5: the method both readers walk

Loaded at **stage 5 (Resolve)** with [resolve.md](resolve.md) and [critique.md](critique.md). resolve.md owns the loop and the prompts. This file owns what the two readers judge by: the order they walk in, who confirms, approves and speaks, what an ill step and an ill hand-off look like, the gaps every process is tested for, and which change fits which pattern.

## 1 · How this file is used (this section is never pasted)

- **Sections 2 to 6 are THE METHOD.** They are one fixed block, pasted word for word where both prompts say `<<THE METHOD>>`, the same for the proposer and the critic and the same for every business. It is not a slot: nothing about this business goes into it, so it is no hint. The paste starts at the heading of section 2 and runs to the end of this file.
- **One cut, by markers, before pasting.** A stretch between a line `<!-- vault -->` and the next `<!-- /vault -->` exists only with a vault. A stretch between `<!-- no-vault -->` and `<!-- /no-vault -->` exists only without one. With a vault: delete every no-vault stretch. Without a vault: delete every vault stretch, so neither reader hears of a machine. In both cases delete every marker line itself. Change nothing else, not a word.
- **Three homes, and no rule in two of them.** A rule a program can decide from the board lives in `rules.json` and is run by `sopboard.py lint`. What outside software allows lives in `platforms.json` and is printed by `sopboard.py platform`. This file holds judgment only. It names rule ids and never says when one trips: the condition, the severity and the sentence the owner hears are `rules.json`'s. Where this file calls an id a floor and `rules.json` does not, `rules.json` is right and this file is corrected.
- **The gap checklist runs twice.** As probes, by you, at the end of stage 2, from [question-bank.md](question-bank.md) section 2b. As tests, by the two readers, from section 5 below. The numbers G1 to G12 are the checklist's own; they are not the ids of the board's `Gaps today` rows.
- **Do not edit sections 2 to 6 for one business.** If a run reads badly, fix what goes into the slots.

---

## 2 · The pass order

Nine passes, always in this order. Each pass has one question, and it is finished when that question is answered for every row it works on. If you are proposing: walk the passes on how the work runs today, walk them again on your own proposal before you send it, and tag each finding with its pass. If you are checking a proposal: walk the passes on the proposal. A pass number that is missing below does not apply to this business.

Words used below. **R** is the person a step names as doing it. **A** is the person who answers for that step. A **record** is anything this process writes down that gets counted or carries a number. A **hand-off** is work passing from one person to another.

The names in capitals are checks a program runs on the drawn board. You do not run them and you do not need their wording. A line starting `Fact` in how the work runs today is one of them already found true today: take it as a fact, not as something to decide again. A line starting `Flagged` is different: the same program read a step's words and flagged something, and it can be wrong. Read the step it points at. Where the step's own words bear the flag out, use it; where they do not (a step flagged as only passing something on that is in fact an approval), say so in one line and go on. The step, record, gap and person lines are what is settled about today; a flag is not. The same program runs on the proposal after you. A check called a **floor** below cannot be waved through by anyone, the business owner included. If you are checking a proposal and you can see a floor broken in it, that is a MUST FIX. What each floor protects is said in plain words in the sections that follow.

<!-- vault -->
Machine words used below.

- **Data Hub**: the one shared database the company owns.
- **Mirror**: a copy, inside the Data Hub, of a record that is born in outside software. Nobody writes into a Mirror.
- **Channel**: a chat group. It carries messages and holds no records.
- **Intake Table**: where a form's answers land before anyone has confirmed them. It is never a record's home.
- **Session**: one person's own AI session on their own computer.
- **Gate bot**: a bot in a Lark group that writes in the name of the person talking to it.
- **Watcher**: a program that drafts records from what arrives in a Channel or an Intake Table.
- **Pipe**: a program that copies records one way from outside software into a Mirror.
- **Confirm** and **Approve**: two cards in Lark. Confirm is pressed by the step's R. Approve is pressed by the step's A.
- **PLATFORM FACTS**: the part of this message that says what each piece of outside software allows.
<!-- /vault -->

**P1 Records.** What does this process write down, and where is each one born? Works on every record. Every record gets one home. When the same record lives in two places today, the place that issues its number keeps it; ask first whether it is really two records under one name, each with its own home. A record that stays where it lives today is still a record of this process and is kept.
Checks: `REC-NOWHERE`.
<!-- vault -->
With machines also, floors: `REC-TWO-HOMES`, `REC-MIRROR-WRITTEN`. Said once: `REC-NO-BIRTH`.

**P2 Entry.** How does each record get in, and how is it read? Works on every record born outside the Data Hub, and on every Channel. Read by this ladder, top rung first: data the software already gives in a structured form; a PDF by its own text; an image only for a photo or a scan, and only when nothing better exists. When handwriting is the only source, the finding is a process one (change how the slip is made), never a reading job. What a piece of outside software allows is read from PLATFORM FACTS and from nowhere else: state nothing about any software from your own knowledge. Software that PLATFORM FACTS does not list, or lists as unverified, still gets its step designed: write `unverified` on that step and on its record, write its way in as `unknown`, and name it under what you are unsure of as a question for the business owner or the vendor. Unverified is a flag, never a reason to leave a step undesigned. A bank is not software in this sense and is never in PLATFORM FACTS: what the bank holds stays in the bank, a person reads it there as a step done by hand, and no machine is drawn on it. A Channel is only where a record comes from, never its home: the record is born in the Data Hub, or in the software that issues it, and the Watcher step that copies it in names the Channel as its source.
Checks, floors: `ROUTE-HOME-MISMATCH`, `BORN-IN-CHANNEL`. Flag, never a stop: `ROUTE-UNKNOWN`.

**P3 Hands.** Whose hand does each step: the person, their Session, a Gate bot, a Watcher, or nobody because a Pipe copies it? Works on every step. Use section 6. A machine is proposed only for a step the work really has; never add a step because it could be automated.
Checks, floors: `HAND-SESSION-STAFF`, `GATE-EXT-NO-APPROVER`. Said once or shown as information: `HAND-GATE-OWNER`, `HAND-GATE-CHAT`, `HAND-WATCHER-CHANGES`, `WATCHER-CREATES-OUTSIDE`, `GATE-EXT-NOT-ON-MENU`.

**P4 Confirm, approve, speak.** Who looks before a machine writes, who approves, and who tells a bot to start? Works on every step a machine does and every step that touches money, leaves the company or falls under a rule of the owner's own. Use section 3.
Checks, floors: `CONFIRM-STAFF`, `APPROVE-SELF`, `APPROVE-STAFF`, `SPEAKER-NONE`. Said once: `APPROVE-SELF-BY-HAND`. `FLOOR-LOOSER` is decided against the company's own register of tables, which you cannot see: where a proposal drops an approval that exists today, say so as a finding.
<!-- /vault -->
<!-- no-vault -->

**P3 Hands.** Every step is done by a person, with the tools this business already uses.
Checks, floor: `NOVAULT-MACHINE-WORD`.

**P4 Asked first.** Who is asked before money moves or something leaves the company? Works on every step that does either. Use section 3.
<!-- /no-vault -->

**P5 Hand-offs.** What crosses from one person to another, through which channel, and what could be dropped there? Works on every hand-off. Use section 4.
Checks: `LINK-NO-VIA`, `LINK-DEAD-END`, `LINK-ORPHAN`, `LINK-RELAY`, `LINK-CYCLE`.

**P6 Gaps.** What is missing that nobody said? Works on the whole process. Use section 5. No checks: these are questions, and no program can answer them.

**P7 Load and cost.** What does the new way cost each person each day? Works on every person. Count what lands on each person in a day, how many steps only the business owner can do and why (authority, skill or access), and whether one person sits on every path. A cost is said with the item that causes it, never saved for the end.
Checks: `LOAD-ONLY-OWNER`, `LOAD-BOTTLENECK`.
<!-- vault -->
With machines also: the cards each person presses in a day, counted from how often each batch goes out and to whom; a Lark account for anyone who presses a card; and whatever PLATFORM FACTS says a piece of software needs to be read (a computer that stays on, an account, a paid plan).
Checks: `LOAD-CARDS`.

**P8 Platform.** Is every machine allowed where it is drawn? Works on every machine. Judge only by PLATFORM FACTS. A machine drawn against a line that says never is removed, not argued for; that includes any write into software that has no official way in, or whose terms forbid automation. A machine on unverified software stays drawn and carries the flag. What the business owner is told about a piece of software is that entry's own sentence, not one you compose.
Checks, floor: `PLAT-NEVER`. Flag, never a stop: `PLAT-UNVERIFIED`.
<!-- /vault -->

**P9 Least change.** How many habits does the new way ask people to change? Works on the difference between today and the proposal. THE PRINCIPLE outranks every pass above. A cure that adds data entry, a form, an extra button, new software or a new channel for customers is not a cure. Between two cures that both work, the one that changes fewer habits wins.
Checks: `CHANGE-COUNT`.

## 3 · Who confirms, who approves, who speaks

<!-- no-vault -->
One question for every step that touches money or leaves the company: can a wrong version of this go out, or can the money move, before a second person has seen it? Where the answer is yes, name in the step's own words who is asked first. Where the person doing the step is the only one who ever sees it, say so as a people finding; whether a second person is added is the business owner's call.
<!-- /no-vault -->
<!-- vault -->
R presses Confirm. A presses Approve. That holds for every machine. A presses only on a step that touches money, leaves the company, writes into outside software, or falls under a rule of the owner's own; on every other step A presses nothing. When R is the business owner, A may be the owner too. In every other case A is a different person, above R.

| The step | Needs | Who | Never |
|---|---|---|---|
| A person does it by hand, and it touches no money, nothing leaves the company, no rule of the owner's applies | nothing | | |
| A person does it by hand, and it touches money, leaves the company, or falls under a rule of the owner's own | a second person who is asked first, named as A | someone above R. Where R is the only one who sees it and R is not the owner, that is said to the owner once and is his to keep | Staff as A |
| A Watcher drafts a record | Confirm | R: the person who looks at the batch and presses. Someone who can already add that row: the owner, a department head or a manager. When that person is not on Lark, the next one up, as far as the owner. The staff member who used to retype is not this step's R: they go on sending what they send today, where they send it | Staff as R; a record written with no press |
| A Watcher drafts a record that touches money | Confirm, every money row pressed on its own, and Approve whenever R is not the owner | R as in the row above. A is the owner unless the owner names someone else above R | one press passing several money rows; R approving their own batch when R is not the owner |
| A Gate bot writes into the Data Hub | a speaker | R: the named person talking to it, who presses Confirm on their own card. When everything that reaches this step comes from a Watcher this person does not confirm, the design is wrong: either that Watcher's step takes this person as its R, or this step is the Watcher's own | a machine as the speaker |
| A Gate bot writes into outside software | three gates on every write. One: R, the speaker, presses Confirm and A, above R, presses Approve. Two: only through that software's official way in, as PLATFORM FACTS gives it, and never where its terms forbid automation. Three: the action is on the product's menu of Gate bot actions | R the speaker, A above R. The original stays in the outside software and a Pipe copies it back into a Mirror | a write with one press; a write around the official way in; an action that is not on the menu shown as if it were ready. Until the menu has it, the step is drawn and says "waiting on the product: menu action" |
| A Session acts | the person says yes first when the step touches money, leaves the company or writes into outside software. This is a rule the AI keeps, not a card, and it is said as such. Where that person is not the owner, such a step also names an A above them | the Session's own person: the owner, a department head or the company's administrator | a Session for a manager or for Staff |
| A Pipe copies | nothing, and no card | nobody. Where the only way out of the software is a person pressing export, that press is an ordinary step done by hand, and that person is its R | a Pipe that writes back, asks or reminds |
| Any step a machine does that touches money, leaves the company or writes into outside software | Approve | A: above R, and a named person in the process. The owner cannot switch these three off | Staff as A; A left empty |
| A step under a rule of the owner's own (leave, a discount above a line) | Approve, with the condition kept in the owner's words | A named by the owner | a condition reworded into something he did not say |

Three questions for every step that survives into the proposal, in this order:

1. Can a wrong version of this leave the company or move money before a second person has seen it?
2. If the machine misreads, who notices, and when?
3. If the person who presses is away, what happens to the batch? The answer is that it waits and is never written. Say that, and design no stand-in presser and no stand-in approver.
<!-- /vault -->

## 4 · Judging a step and a hand-off

Name the step. A process or people cure is considered before any other. If you are checking a proposal: every smell that how the work runs today shows is either cured in the proposal or left with a reason.

Smells of a step:

| Smell | How it shows today | First cure to consider |
|---|---|---|
| Re-typing | the step's words are copy, key in, type again; the same record is read in one place and written in another | remove the second home (P1) before anything is proposed to do the copying |
| Double entry | the same record is kept in two places | one home; the other place is dropped, or becomes a copy nobody writes into |
| Person as relay | someone receives and passes on and adds nothing | hand over directly; or the step is really a check, and then say what is checked |
| Bottleneck | several people hand to one person, or one person sits on every path | split by kind of decision; give the approval a line, with nothing to approve below it, as a rule of the owner's own |
| Only the owner | a step only the business owner can do, by authority, skill or access | access is fixed with a tool or a key; skill is a page to write so a second person can learn it; authority is his to keep |
| Wait | the step starts only when someone remembers, or at "end of day", or "when free" | name the trigger: something that happens to a record, or a fixed time written as a step |
| Invisible finish | nothing says the step is done, or what says it is a feeling | every new step says what done looks like, as something a second person can see |
| Memory as a system | the result lands nowhere written down | a record, in the place that person already works |
| Image as source | a photo, a scan or handwriting feeds a number | change how the slip is made before anything tries to read it |

Smells of a hand-off, tested on every one:

| Smell | Test | Cure |
|---|---|---|
| No channel | nothing says how the work moves | name how it moves today. "By word of mouth" is a legal answer, and it is a finding in itself when money or a customer depends on it |
| No receipt | the sender cannot tell that the receiver has it | the receiver's first step writes something the sender can see (a status, a reply) |
| Record does not move | the next person asks again for what the last one knew | the record's home is the place the next person reads |
| Channel as storage | the work lives only in a chat group | a step in which a person writes it down where it can be found again |
| Round trip | from one person to a second and back, with nothing added by the second | merge the steps, or give the second person the authority to finish |
| Across companies | the other side is a customer or a supplier | what goes out is checked as something that leaves the company; what comes back needs a place and a follow-up (section 5, G5 and G6) |

<!-- vault -->
With machines, four of these cures take a named form:

- Double entry: the place that loses becomes a Mirror, filled by a Pipe.
- No receipt: never a new notice from a machine. No machine posts into a chat app.
- Record does not move: a Lark view over confirmed records, which the receiver opens when their own step says so.
- Channel as storage: a Watcher on that Channel, with R pressing Confirm, or a person's step that writes it down.
<!-- /vault -->

## 5 · The gaps every process is tested for

Twelve gaps, none of them tied to a trade. Each was put to the business owner as a question about today before you were called, wherever today's steps did not already answer it. His answers are in how the work runs today: as a step, as a record, or as a `Gap today` line. You do not ask anything.

If you are proposing: for each gap that today's work shows, answer it in the proposal, or say plainly that you leave it and why. If you are checking: apply the test to the proposal. A gap answered passes. A gap left out loud, with a reason, passes. A gap that today shows and the proposal passes over in silence is a MUST FIX. A gap this business does not have (today shows no such thing) needs no line.

| # | Gap | Probe (about today) | Test (on the proposal) |
|---|---|---|---|
| G1 | Money in parts | Is it ever paid in more than one go: a deposit, a balance, instalments, a refund? | Each part is recorded at a step, and a named person sees what is still owed. |
| G2 | Money before the document | Does money ever arrive before the document that asks for it exists? | Money with no document yet has a place to wait, and a named person matches it later. |
| G3 | Document against document | When a second document answers a first (an order against a quote, a delivery against an order), who compares them, and what happens when the first is revised? | A named person compares them at a named step, and a revised first document reaches whoever holds the second. |
| G4 | Can we, before we promise | Who checks that it can be done and what it costs before the customer is told yes? | That check sits before the step that tells the customer yes. |
| G5 | The other side goes quiet | When the customer or supplier does not answer, who notices, after how long, and what do they do? | A step with a time on it, done by a named person as their own regular check. |
| G6 | What the other side sent back | Where do their confirmations, invoices and receipts go? Who else needs to see them? | Each has one home that a second person can read. |
| G7 | Proof against the source | When someone shows proof (a slip, a screenshot), what is it checked against? | A person compares the proof with the source it claims to come from, before anything is released on the strength of it. |
| G8 | Cannot, cancel, undo | What happens when it cannot be done after all, or is cancelled, or was done wrong? | Each of the three has a path that ends somewhere, money going back included. |
| G9 | What we sent | Is what went out to the customer kept somewhere a second person can read? | It is kept, in a place that second person already reads. |
| G10 | Made where, approved where | Is outward content approved at the step that makes it, or only at the step that sends it? | The approval sits at the step that makes the content, and the sending step sends what was approved, unchanged. |
| G11 | Same thing twice | What stops the same order, slip or invoice being entered twice? | Something says what makes two entries the same (a number the other side issued), and a step catches the second one. |
| G12 | The person is away | For each step only one person can do: what happens on the day they are off? | The answer is kept as a special case, in the owner's words. A second person learning the step is a people finding. |

<!-- vault -->
On G5: the follow-up is never a machine's reminder. On G12: no stand-in is designed for a person who presses a card; a card whose presser is away waits.
<!-- /vault -->

## 6 · Which change fits which pattern

Read down the patterns, take the first that fits the step, and use its row. The reason and the cost are said with the item in that row's words. A sentence the owner hears has slots in angle brackets: fill them from the step itself and from nothing else. Where a row gives two sentences, use the one that is true of the step.

| The pattern today | Propose | The reason the owner hears | What it costs | Never |
|---|---|---|---|---|
| The step itself is ill: handwriting, a check nobody does, a record kept twice, one person on every path | a process or people change | said as what changes, for whom, tomorrow morning | a habit | a tool as the first move |

<!-- no-vault -->
| The pattern today | Propose | The reason the owner hears | What it costs | Never |
|---|---|---|---|---|
| Someone needs to see a list, or needs to be told | the person looks at the list where it already is, as a written step with a time on it | "<who looks> opens the list at the time the step says." | a step with a time on it | a reminder that depends on someone remembering to send it |
<!-- /no-vault -->
<!-- vault -->
The closed list of machines. Nothing outside these rows is proposed.

| The pattern today | Propose | The reason the owner hears | What it costs | Never |
|---|---|---|---|---|
| Messages or files arrive in a chat group or a form, and someone retypes them | a **Watcher** on that Channel or Intake Table | Where the place exists today: "<who sends it> keep sending it in <where>, as today. A program drafts the record, and <who presses> presses once per batch." Where the place would be new: "<who sends it> would start sending it in <where>, which is new for them. A program drafts the record, and <who presses> presses once per batch." | one Confirm card per batch to R, in Lark; a Lark account for R; whatever PLATFORM FACTS says that chat app needs | writing without a card; posting anything into a chat; changing a record that already exists; reading one-to-one chats |
| The record's number is issued by software the company already uses, and people need to see it elsewhere | a **Pipe** from that software into a Mirror, by the way in that PLATFORM FACTS gives | "The original stays in <software>. A copy lands in your database on a schedule, and nobody types it twice." | the way in is whatever the vendor really allows; where that is an export a person presses, that press is a step | writing back; sending a card; a way in promised before the vendor has answered |
| Staff need to add or look up a record born in the Data Hub, and they already work in a Lark group | a **Gate bot** in that group | "<who uses it> ask in <the Lark group>, it shows them a card, they press, and it writes in their name." | one Lark app per Gate bot; every staff member who uses it needs Lark | for the owner's own steps; for staff who work in another chat app, unless the owner hears in plain words that this moves them onto Lark and says yes |
| Staff retype into outside software what the Data Hub already holds | a **Gate bot** write into that software, through the three gates of section 3; or keep it by hand | "<who uses it> ask in <the Lark group> and press. <who approves> approves. It is written into <software> through its own official way in, and the original stays there." | two presses for every write; it works only where PLATFORM FACTS shows an official way in; until the product's menu has the action it reads "waiting on the product: menu action" | a write without Approve; a write around the official way in, or where the terms forbid automation; an action off the menu |
| The owner, a department head or the company's administrator does a step themselves at their computer | that person's own **Session** | Where the person is the owner: "Your own assistant does it for you, and asks you first when it is money or leaves the company." Where it is someone else: "<person>'s own assistant does it for them, and asks them first when it is money or leaves the company." | that person runs it; nothing is installed for staff | for a manager or for Staff, ever |
| Someone needs to see a list, or needs to be told | **no machine**. A Lark view over confirmed records, which the person opens as a written step. For someone who must be told, a Lark automation the owner builds himself | "Nothing of ours sends notices. <who looks> opens the view at the time the step says." | a step with a time on it | a machine posting a list or a reminder |

Two more lines. A Gate bot action the product's menu does not have yet is drawn and marked "waiting on the product: menu action", never described as if it were ready. A step a Session does names the Session in its own words, or nobody can ever tell that it has started to run that way.
<!-- /vault -->
