# Stage 5: Resolve, the After worked out by two fresh readers

Loaded at **stage 5 (Resolve)** only, with or without a vault. The Before is locked: the upper half grilled today's workflow until it was complete and the vagueness gate passed. Now two subagents with fresh contexts work out how the work should run instead, and the owner sees only what they converge on.

Why two, and why fresh: a reader that sat through the upper half has nothing left to disagree with, and a proposer that grades its own proposal passes it. One proposes, the other attacks, and the main session (you) only carries messages, keeps the record and writes the files.

The critic's prompt and its "look hardest" list live in [critique.md](critique.md). This file holds the proposer's prompt (section 2 with a vault, section 2b without one), the loop, and the summary.

What the two readers judge by (the order they walk in, who confirms and who approves, the smells, the gaps, which machine fits) lives in [resolve-method.md](resolve-method.md). This file only says where it is pasted and what happens to its result.

---

## 1 · What both of them get: three slots, a fourth with a vault, and two fixed blocks

| Slot | Filled from |
|---|---|
| `{{BUSINESS_CONTEXT}}` | the Business Profile body; without a profile, the context block of `_Draft-State.md` (the answers to the opening's business questions) |
| `{{OBJECTIVE}}` | the `objective:` field in `_Draft-State.md` |
| `{{BEFORE}}` | the locked Before, rendered as lines (below) |
| `{{PLATFORM_FACTS}}` | with a vault only: what `sopboard.py platform` prints for the software the Before names (below) |

**Nothing else goes in.** Not `spill.md`, not any part of the conversation, not the people and systems lists (the names are already in the Before). The critic gets one more slot, the proposer's latest proposal; that is all.

Render `{{BEFORE}}` as one line per step, then one line per record, then one line per gap, then the fact and flagged lines, then the person lines last, so the reader spends its attention on the process and not on parsing markup:

```
Stage <column> | <person> | step <n>: <step text> | A: <who answers for it> | done: <Done looks like> | hands to: <person>, step <n> | lands in: <system> | reads from: <systems, or leave this part out>
Record <name> | lives today in: <where> | passes through: <whose hands>
Gap today | <what nobody checks> | noticed only when <how>
Fact | <a WARN finding's sentence, as the linter printed it> | <what it points at>
Flagged | the program flagged: <a NOTE finding's sentence, as the linter printed it> | <what it points at>
Person <name> | role: <Staff, Manager or Lead>
```

The step lines come from the Before board; keep `lands in` exactly as it stands there, `nowhere written down` included. `reads from` is the step's `reads_from` lanes by name, only when it has any. `A` and `done` are the Before table's own A and Done looks like cells for that step, as printed (an A nobody named prints as the owner): leave neither out, or the readers will report that today has no A or no finish, which is false. The record lines come from the "things this process writes down" block in `draft.md`. The gap lines come from the Before's `Gaps today` table, word for word: a check nobody does today is a fact about today, and it is exactly the kind of thing the two readers exist to answer. The person lines, with a vault only, come from each person's `Company role:` line, asked at the opening of stage 5: one line for every person in the Before's R or A except the owner, and a person with no `Company role:` line is written `role: Staff`.

**The fact lines and the flagged lines.** Run `sopboard.py lint` on the locked Before and write one line for each finding on the Before board, in the order printed: the finding's own sentence, not yours, then what it points at in the Before's own numbers and names (`step 4`, `step 4 to step 5`, a person, a record), never a board id. The linter prints each finding's severity first, and the severity picks the line. A `WARN` finding is computed from how the board is drawn (a step nothing leads to, a step that leads nowhere): it is a `Fact` line. A `NOTE` finding is the program's reading of a step, often from one word in the step's text, and it can be wrong (a step whose words say "forward" is flagged as a person who only passes something on, even when that step is an approval): it is a `Flagged` line, and its sentence is passed with the words `the program flagged:` in front, as something the readers may contest. ⛔ Never pass a `NOTE` finding as a `Fact`, and never drop one because you think it is wrong: the readers decide that, not you. A sentence that ends in an instruction to whoever draws the board (`Write the channel`) loses that instruction and nothing else, since the readers draw nothing. What is settled about today is in the step, record, gap and person lines (who does what, what is written down and where); neither kind of line says anything about what the answer should be. No finding, no line.

**`{{PLATFORM_FACTS}}`, with a vault only.** List every piece of outside software the locked Before names (its `lands in` cells and its records' `lives today in` cells). Take each name as the step or record cell has it, not as a Systems lane is titled, when the two differ. What you hand the program is the app's name, and a cell often holds more than that or less. A cell that names an app together with a file, a group or a year ("Google Sheet Orders 2026") is asked as the app alone ("Google Sheet"). A cell that names a person's chat or a group but no app ("Ah Hock 的 private chat", "the drivers' group") takes its app from the text of the step that lands there, or from another step or record that names the same chat with its app; ⛔ when nothing in the locked Before says which app it is, do not guess one and do not send the cell's words to the program as if they were software: ask the owner which app that chat is in, one question, before the readers run. One person's chat in a known app (a customer's chat, a staff member's own account) counts as that app. Skip what is not software: a paper slip or book, and `nowhere written down`. A bank ("银行", "the bank", a bank's app or statement) is skipped too: it is not software the product connects to, so it is not asked and no vendor questions are printed for it. What the bank holds stays in the bank, a person reads it there, and on the draft After (section 3b) a record born in the bank keeps its home with route `none` and no machine on it. Give each name once; if an entry still prints twice, paste it once. Then run `sopboard.py platform <names>`, and paste what it prints, whole. A name the platform file does not hold prints as not known, with three questions for the vendor: paste that too. ⛔ Add nothing from your own knowledge of the software and take nothing out. The two readers may state about outside software only what this slot says; for anything else they say to ask the owner or the vendor, and they never guess. ⛔ Software that is not known, or that prints as unverified, never stops the pass and is never a reason to leave a step undesigned: the step is designed and carries the `unverified` flag (section 4 says how the owner hears it). Without a vault this slot and its heading are not in either prompt: section 2b has neither, and critique.md says which lines the critic's prompt loses.

**Two fixed blocks, not slots.** THE PRINCIPLE, as it stands in each prompt below, and THE METHOD: sections 2 to 6 of [resolve-method.md](resolve-method.md), word for word, pasted where a prompt says `<<THE METHOD>>`. Both readers get the same two blocks, and every business gets the same two blocks, so neither is a hint. Before pasting THE METHOD make the one cut that file's section 1 describes: with a vault its no-vault stretches go, without a vault its vault stretches go, and the marker lines go either way. ⛔ Nothing else in it changes, and nothing about this business is written into it.

## 2 · The proposer's prompt (agent A, verbatim, substitute only the four slots and paste THE METHOD)

```
You are working out how one business process should run. Below is exactly how it runs today,
grilled out of the owner until it is complete. You have no relationship with the owner and
nothing to be agreeable about.

Everything you need is in this message. Do not open files, do not search, and do not ask for
more input. If something you would need is missing, say so as a finding.

BUSINESS CONTEXT
{{BUSINESS_CONTEXT}}

WHAT THIS PROCESS IS SUPPOSED TO ACHIEVE
{{OBJECTIVE}}

HOW IT RUNS TODAY
{{BEFORE}}

WHAT THE COMPANY CAN USE
- A Data Hub: one shared database the company owns. Records can be born in it, or copied into
  it one way from software that already issues them (an accounting app, a shop system).
- An AI session on a person's own computer, for the owner, a department head or the company's
  administrator only, never for staff (each person's role is on their Person line above; a Lead
  is a department head). It acts for that person only and asks them before it
  touches money or anything that leaves the company.
- A Gate bot: a bot in a Lark chat group that staff talk to; it reads and writes the Data Hub as
  the person talking to it, after showing them a confirmation card. It may also write into
  outside software, on three conditions: the person talking to it presses Confirm and their
  superior presses Approve (the owner, who has no superior, approves his own); the write goes only through that software's official way in, as
  PLATFORM FACTS gives it; and the action is on the product's menu of Gate bot actions (until
  it is, the step reads "waiting on the product: menu action").
- A Watcher: a program that listens to a chat group or a form and drafts a record from what
  arrives there. Its drafts wait for one Confirmation Card in Lark per batch: every so often
  (twice a day, every 20 drafts) it sends one card listing all of them, the ones it is unsure
  of first (read from an image, or not matching). The person pressing it fixes or returns
  single lines and passes the rest with one press; the records are written in that person's
  name. The card is called Confirm, and it is pressed by the step's R, the person who looks at
  the drafts: someone who can already add that row (the owner, a department head or a
  manager), never staff. Where the step touches money, leaves the company or falls under a
  rule of the owner's own, a second card, Approve, goes to the step's A, someone above R; when
  R is the owner, the owner may be A too. A batch nobody presses is never written. A step
  that cannot wait gets a batch of one: one card per record. The card is a Watcher's only
  output: it never posts a list, a reminder or a warning anywhere.
- A Pipe: a program that copies records from outside software into the Data Hub, one way, on a
  schedule, through the software's API or an export file. It only copies: it never talks to
  people, and it never sends a reminder or an alert.
No machine posts into WhatsApp or any other chat app: not a list, not a reminder, not a
warning. Anything a person must see either comes from a person's own regular check, written as
a step, or arrives in Lark: a Lark view over confirmed records that the person opens, or the
company's support bot's alert. If a step needs a reminder or an alert, name which of these
produces it.

PLATFORM FACTS
{{PLATFORM_FACTS}}

THE PRINCIPLE
Machines adapt to people, not people to machines. Do not ask staff to fill in forms, press
extra buttons or move their customers to a new channel when a machine can read what already
arrives where it arrives today. Prefer reading structured data a program already holds; read a
PDF by its own text; read a photo or a scan only when nothing better exists. A handwritten slip
is usually a process to change, not handwriting to read.

THE METHOD
<<THE METHOD>>

WHAT TO PRODUCE
Walk the passes P1 to P9 of THE METHOD in order.
1. Findings, strongest first, each tagged with the pass it came from (P1 to P9) and one kind:
   - tech: a machine can take this work over or check it.
   - process: the step itself is ill (a missing check, a loop, a record kept twice), and the
     process should change whatever the tools.
   - people: who does it, who hands to whom, who is the only one who can.
   Give each finding: what is wrong (one sentence, naming the step), what to do instead, and
   why it is worth it for this business.
2. The proposed new way, one line per step, in order:
   <n> | <who does it> | <what they do, in plain words> | <whose hand: the person, their AI
   session, the Gate bot, or a Watcher on <where it listens>> | done: <what a second person can
   see when it is finished> | hands to: <line number, or "end">, via <how the work moves there>
   | <what changed from today, or "unchanged">
   <who does it> is one named person, never "X or Y". Where two people do it in different
   cases, write one line for each case.
   A line whose words change gets a done of its own; never carry over today's done to a step
   that no longer does what today's step did.
   Number the lines 1 to n in the order the work runs: whole numbers only, never 2b. Where a
   line comes from a step of today, say which in <what changed> ("was step 6").
   On a step a machine does, <who does it> is the person who presses its Confirm card. Where
   a step needs Approve, end <what they do> with (Approve: <who>).
   A Pipe never gets a line of its own: it is not a step. Say in the finding which record it
   copies and from which software. A step that happens only in some cases is an ordinary
   line, with the case said in its own words ("when the vendor only allows an export, ...").
   A step that does not change is copied from today word for word. Steps may be removed,
   added, merged, moved or given to someone else; say which.
3. What you are unsure of, in one line each.

Propose only. Write no files. Do not address the owner and do not ask anyone a question.
```

## 2b · The proposer's prompt without a vault (agent A, verbatim, same three slots, and paste THE METHOD)

Without a vault the company has no machine to offer, and the proposer is not told about any. Its findings are process and people only. Use this prompt instead of section 2; everything else in this file (the loop, the lint gate, the summary, the rulings, writing the After) is the same. THE METHOD is pasted here in its no-vault cut, which names no machine.

```
You are working out how one business process should run. Below is exactly how it runs today,
grilled out of the owner until it is complete. You have no relationship with the owner and
nothing to be agreeable about.

Everything you need is in this message. Do not open files, do not search, and do not ask for
more input. If something you would need is missing, say so as a finding.

BUSINESS CONTEXT
{{BUSINESS_CONTEXT}}

WHAT THIS PROCESS IS SUPPOSED TO ACHIEVE
{{OBJECTIVE}}

HOW IT RUNS TODAY
{{BEFORE}}

WHAT YOU MAY CHANGE
Only the steps themselves and who does them. Use the tools and places this business already
uses, as named above; do not introduce new software, automation, bots or databases. If you
think a tool would help, leave it out.

THE PRINCIPLE
Change as few habits as possible. A step that is ill (a handwritten slip nobody can check, a
record kept in two places, a step only one person can do) is changed at the step, in a way
the people doing it would actually keep doing: a photo dropped in the group they already
use beats a new form; a second person who can cover beats a rule that the owner must not be
away.

THE METHOD
<<THE METHOD>>

WHAT TO PRODUCE
Walk the passes of THE METHOD in order.
1. Findings, strongest first, each tagged with the pass it came from and one kind:
   - process: the step itself is ill (a missing check, a loop, a record kept twice, a slip
     nobody can read later), and the process should change.
   - people: who does it, who hands to whom, who is the only one who can.
   Give each finding: what is wrong (one sentence, naming the step), what to do instead, and
   why it is worth it for this business.
2. The proposed new way, one line per step, in order:
   <n> | <who does it> | <what they do, in plain words> | <where it is written down> |
   done: <what a second person can see when it is finished> | hands to: <line number, or
   "end">, via <how the work moves there> | <what changed from today, or "unchanged">
   <who does it> is one named person, never "X or Y". Where two people do it in different
   cases, write one line for each case.
   A line whose words change gets a done of its own; never carry over today's done to a step
   that no longer does what today's step did.
   Number the lines 1 to n in the order the work runs: whole numbers only, never 2b. Where a
   line comes from a step of today, say which in <what changed> ("was step 6"). A step that
   happens only in some cases is an ordinary line, with the case said in its own words.
   A step that does not change is copied from today word for word. Steps may be removed,
   added, merged, moved or given to someone else; say which.
3. What you are unsure of, in one line each.

Propose only. Write no files. Do not address the owner and do not ask anyone a question.
```

⛔ **A tech finding never reaches the owner here.** The prompt does not offer machines, but an agent may still suggest one, and so may the critic. Drop it from the summary without a word; it is not "declined", it was never on the table. The owner may raise a tool himself: write his own words into `## Known unresolved` as his idea, and do not build on it.

## 3 · The loop: at most three rounds

1. **Round 1.** Send A the prompt. Send B the critic's prompt (critique.md) with A's proposal in its slot.
2. **B answers in two lists**: must-fix and could-improve. **If must-fix is empty, stop.**
3. **Round 2 and 3.** Send A this line, word for word, and under it only B's must-fix list, also word for word: "The critic says the points below must change. Revise the proposal. Refuse any of them whose fix would break THE PRINCIPLE in your instructions (staff keying data into software, a new form, extra buttons, new software, or a new channel for customers): say in one line which part of the principle it breaks, and keep your version. Where you disagree for any other reason, say why in one line and keep your version. Answer in two parts: first one line for each point below, accepted or refused and why; then the whole revised proposal, in the same three parts as before, every line of the new way written out again." Send B all of A's answer, replies and revised proposal, under this line, word for word: "The proposer has answered your must-fix list and revised the proposal. Both are below. Check the revised proposal as you checked the first one and answer in the same two lists. A point the proposer refused stays a MUST FIX only if you still hold it after reading the reason; say so in one line." Continue A and B in their own contexts across rounds (the same two agents), so each remembers what it already said. ⭐ The principle outranks the critic: a proposal that gave in to a must-fix that breaks it has drifted, and the owner is the one who pays for the drift by having to reject it.
4. **Stop after B's third answer whatever it says.** A must-fix point A still refuses after round 3 is **unresolved**: neither agent decides it, and neither do you. A must-fix that **first appears in B's third answer** was never seen by A: it goes into the summary as an unresolved point marked "raised by the critic in its last answer, not answered by the proposer", with B's text and no side written for A. Do not send A a fourth round to answer it.
5. **Whichever way the loop stops, A's last version goes through the lint gate (section 3b) before anything reaches the owner.**
6. **B's last could-improve list is read once before the summary, and not dropped whole.** An item in it that A's last version did not take, and that is about money, about something leaving the company, or about who is asked or who approves, goes into the summary as an item of its own, marked "raised by the critic as could improve, not answered by the proposer", with B's text; the owner rules on it like any other. Who presses a Confirm card or an Approve card is in: whoever presses a card is asked, so an item about which person presses, or about how many cards land on one person in a day, is carried. Every other could-improve item stays in `resolve.md` as the record and is not read out.
7. **A finding that arrives without a kind, with a kind outside the legal ones, without a pass, or without a reason.** Do not send it back. The legal kinds are tech, process and people, and without a vault process and people only. A finding with no kind, or with any other word as its kind ("risk", "data", two kinds at once), gets the kind the prompt's own definitions give it (a machine takes the work over: tech; the step itself is ill: process; who does it or who hands to whom: people); write "kind set by the session" beside it in `resolve.md`, and go on. A finding with no pass gets none from you: write "no pass given" beside it. A finding with no reason (no "why it is worth it") gets none from you either: write "no reason given by the proposer" beside it, and it enters the summary as section 4 says, by its step change and the table's sentence. Without a vault a finding that turns out to be tech is dropped as section 2b says.

Write every round into `resolve.md` in the working folder as it happens: A's proposal, B's two lists, A's replies, **each pasted whole, exactly as the agent wrote it**, could-improve lists included. Never a condensed line under a "full text" heading. That file is the record of the whole pass, and a summary of it is not.

**Starting the two readers fresh.** Fresh means the reader has the prompt and nothing else: not this conversation, and not the owner's own instruction files or saved memory either. A subagent opened from inside a vault session, and a headless run started in the vault folder, usually load those files on their own. ⛔ A headless `claude` started from an empty folder outside the vault is not a clean start either: it leaves the vault's files behind, but it still loads the user's own `~/.claude/CLAUDE.md` and saved memory from any folder. Only `claude --bare` skips them, and `--bare` signs in only with an `ANTHROPIC_API_KEY`, not with the account this session is logged in with. So there are two clean ways: an agent type this harness offers with no project instructions and no memory, or a headless `claude --bare` run where an API key is set. Where one of them is there, use it for both A and B. ⛔ Where neither is, do not pretend and do not ask the owner for a key: start the two readers the way this session can, tell the owner in one line that the two readers were started inside this session and may have seen his own instruction files, and write the same line at the top of `resolve.md`. That line is a legal way to run the pass, not a failure. Either way the prompt's own line holds, "Do not open files, do not search", and neither reader is given a tool it does not need.

⚠️ If this environment cannot open subagents, run A and B as two separate passes, each starting from its own prompt with nothing else in front of it, and tell the owner you did. ⛔ Never skip B, and never let one pass both propose and judge.

## 3b · The lint gate, between the loop and the owner

The two readers judge; a program checks what a program can check. Before the summary is written:

1. **Draw A's last version as the draft After board.** On the working board, as the session (`sopboard.py apply`): start from a copy of the Before board's layout, then delete, add, move and re-hand steps as the proposer's lines say. Remove steps one per apply: an apply that removes two or more steps needs the owner's yes (`--pressed`), and the draft is not his to say yes to. On a step a machine does, the step's R is the person the proposer named as pressing Confirm, and the step's A is whoever its line names after `Approve:`. **The draft carries what the linter reads, or the gate checks nothing**: on every step a machine does, its `hand` and its `hand_name` (the Watcher's source, the Gate bot's name); on every line that touches money, `money` in its `class`, and on every line where something leaves the company, `outward`; every record the proposal says is copied in from outside software, as a record born in that software, with route `unknown` and the unverified flag wherever the proposal or `{{PLATFORM_FACTS}}` says nobody has confirmed the way in; and on every step that writes a record, by hand or by machine, its `writes`: which record, and `creates` or `changes`. A write's `in` is filled only for a record born in outside software, with that software's name as its lane has it; for a record born in the Data Hub leave `in` empty, because `in: "Data Hub"` is itself refused (`REC-MIRROR-WRITTEN`). So a Watcher step that drafts an order is `"writes": [{"record": "<the order's id>", "verb": "creates"}]`, and a Gate bot step that updates an invoice in the accounting software is `"writes": [{"record": "<the invoice's id>", "verb": "changes", "in": "<that software>"}]`. Without `writes` the linter cannot tell that a step writes into outside software at all (it works that out from the writes and from nowhere else), so a Gate bot write with no approver, a Watcher that creates a record outside the Data Hub or changes one that exists, a write into a Mirror, and a machine writing where the platform says never all pass unseen. **A record whose home stays on paper is still a record** (a numbered carbon book, a receipt book): draw it in an `outside` row named for the book, route `none`, platform `A paper book` (`sopboard.py platform` matches the book's name to it); it is not software, so it is never read to the owner as unverified software. **A chat is never a record's home on the draft** (`BORN-IN-CHANNEL`): a record a Watcher reads out of a chat is born in the Data Hub, or in the software that issues it, and the chat is named as the source on the Watcher step that copies it in (its `hand_name`); `sopboard.py apply` refuses `born_in` on a `channel` lane with a vault. **Done, C and I.** A line marked unchanged keeps the Before step's Done, C and I. A changed or new line takes the proposer's `done:` and never the Before's; its C and I come from the step it says it was, and a line that comes from no step of today gets `-` for both until stage 6 asks. **Links** are drawn from each line's `hands to`, with its `via` as the link's channel words. **A line that names two people** ("X or Y") is not drawn as one step: when a round is left it goes back to A as a must-fix, and when none is left it becomes an unresolved point in the summary, "who does this step is not settled". **A Pipe is never drawn as a step**: it is that record's route, settled at stage 6, and the page draws the Pipe from it. If the proposer wrote a Pipe as a line anyway, leave the line out and keep the record. **A step that happens only in some cases** is drawn as an ordinary step with the case in its words, linked like any other, so nothing is left with no way in or no way out. It is a draft: say nothing to the owner about it yet.
2. **Run the linter** (`sopboard.py lint`) and read the findings on the After board. Only a `floor` finding matters at this gate.
3. **No `floor` finding**: go to section 4.
4. **A `floor` finding, and a round is left** (B has answered fewer than three times): send A every `floor` finding as a must-fix, each as the finding's own sentence and the step it points at, under the same word-for-word line section 3 uses for B's list. Then B sees the revised proposal, as in any round, and the loop goes on under its own rules. When it stops again, come back to step 1.
5. **A `floor` finding, and no round is left**: it goes into the summary as an unresolved point marked "the rules refuse this as drawn", with the finding's own sentence. No side is written for A or for B.

⛔ **The owner never rules on an After the linter refuses without being told so.** When that item comes up in section 4, read him the rule's `why` sentence as `rules.json` has it, and say that the finish will refuse the map while the step stands as drawn. A `floor` cannot be waved through, by him either. His choices are to decline the item, or to say what changes on the step (who presses, who approves, done by hand); write his words, redraw, and run the linter again. ⛔ Do not design the legal version for him, and do not send the agents a fourth round to do it.

A `warn` or a `note` finding never holds the gate. The two flags `PLAT-UNVERIFIED` and `ROUTE-UNKNOWN` are said with the item they sit on (section 4); the rest are read out at stage 6, where the checker reads them out today.

## 4 · The summary, and the owner's rulings

From the last round, write a **converged summary** at the bottom of `resolve.md`:

- the proposed After, step by step, as A's last version has it;
- each finding that survived, with its kind (tech, process, people; without a vault, process and people only). ⛔ A finding enters the summary as two things only: what changes at which step, taken from A's line of the new way, and the table's sentence for it (below). A's own account of today does not come with it: not its "what is wrong", not its reasoning, and no number, duration or frequency it states about how the work runs now ("an invoice can be 60 days late before anyone calls"). The Before is the only source for what happens today, the agents were never asked to establish it, and the critic does not check it; a figure about today that an agent wrote is its guess, and read to the owner it sounds like his own fact. The agent's full text stays in the rounds above, as the record;
- each choice A leaves to the owner: where A's last version holds two forms of one step, each waiting on his yes ("if you allow X, step 4 runs this way; if not, that way"), it is one item with both forms, each written as what he would see happen, and he picks one. It is not two items and not an unresolved point: there is no B side. The draft After (section 3b) draws the form A wrote first, and is redrawn if he picks the other;
- each point the lint gate left standing (section 3b, step 5), marked "the rules refuse this as drawn";
- each unresolved point, **A's view and B's view side by side**, one line each, no verdict from you, and no lead-in that tips it either way when you read it to the owner. ⭐ Each side is read to him as **what he would see happen** under it, in one plain line ("Mei checks every DO before it goes out" against "the DO goes out at once, and Mei only sees the ones the program could not read"), never the critic's reasoning or its technical detail: he rules on what the business will look like, not on the argument.

**The summary speaks in the table's sentences.** With a vault, the reason and the cost you give for an item are read, never composed: from the row of the machine-fit table the item uses ([resolve-method.md](resolve-method.md) section 6, "The reason the owner hears" and "What it costs"). Those sentences carry slots in angle brackets and, where a row has them, two variants: fill each slot from the item itself (who sends, where, who presses, which software, as A's line has it) and take the variant the facts of the item pick (the place exists today, or it would be new). ⛔ A slot filled with something the item does not say, or a sentence that is false for this item, is composing: when no variant is true, say what the item's own line says and nothing more. For a piece of outside software, read that entry's own sentence in `{{PLATFORM_FACTS}}`. And once the roster's dry run prints a line for that machine (stage 6), the printed line wins. ⛔ Never tell him a capability, a cost or a check that none of the three shows. An item that stands on software that is not known or is unverified is put to him like any other, with the flag said in plain words: nobody has confirmed yet what that software allows, the design is drawn anyway, and the three questions for the vendor go into the build tasks, to be answered before that machine is built. ⛔ Never hold the item back and never present it as certain. Without a vault there is no machine-fit table to read: say what changes, for whom, tomorrow morning.

Then take it to the owner **one item at a time**. Never the raw rounds, never the whole list pasted. State the item, and **with a vault, say what each Watcher in it costs before he accepts it**, as "<what> every <how often>, one card to <who>" ("订单每天两次一张卡给 Tan": one Confirm card in Lark per batch of drafts, pressed by the step's R, who is the owner, a Lead or a Manager and can already add that row, never the staff member who used to retype it; when the step touches money, leaves the company or falls under a rule of his own, say the second card too, "and one Approve card to <the step's A>"; when R is the owner himself, A may be him too). Take how often from the item and say it as A's suggestion, his to set at the next beat ("A 建议每天两次, 你可以定少一点"); when it names none, say "how often you choose at the next beat" and leave it there. When he says he does not use Lark himself, say once that his own Lark comes with the next station of the setup and his staff never need it, then put the item to him again; never take his answer as a decline of the Watcher. A step that cannot wait is "every <record>, one card each", and say that too. An item that looks free in the summary and puts thirty cards a day on the owner is an item he would have declined. Then wait for his call, write the ruling (`accepted`, `declined`, or for an unresolved point the side he chose) next to it in `resolve.md`, then the next item. When he declines an item that a later item stands on, do not improvise a smaller version of the later one: restate it from A's own text without the declined part, mark it in `resolve.md` as "restated without <the declined item>", and put that to him. What he declines does not disappear: at the finish it becomes one line under `## Known unresolved`. Tell him that as he declines, so declining feels like filing rather than losing.

**Zero findings and an After identical to the Before is a legitimate result.** Say so plainly and go to beat 6 with an After that copies the Before. Do not re-run the agents with a nudge to find something.

## 5 · Writing the After

- Write `## After` in `draft.md`: the eight-column step table, from the accepted items only. ⛔ **An unchanged step is copied from the Before word for word, R included.** The map marks it "same as today" and the checker counts it as landed by comparing the words, so a reworded unchanged step reads as a change that never lands.
- The After board already holds the gate's draft (section 3b). Make it what he ruled: take out what he declined, and delete, add, move and re-hand steps until it reads as the After says (steps still go one per apply, as in section 3b). Steps that write into the Data Hub land there; the Systems band of the After board holds the Data Hub row first. Without a vault there is no Data Hub row: the After board's Systems band holds only the real places the owner uses or names, and no step carries a machine badge. Every change goes through `sopboard.py apply`; then print the tables with `sopboard.py tables`, write the page with `sopboard.py canvas`, and ask him to reload the tab.
- The owner fixes the After board the way he fixed the Before: on the canvas himself, handing it back with Copy (`sopboard.py canvas-in`), or by telling you, and you change it with `sopboard.py apply`, then print the tables and write the page again. When he says the After is right, beat 5 is done.

⛔ **The Before is not touched in this beat.** It stays exactly what staff do today, and it changes only when something lands.

## 6 · Scene rules

- **The agents propose, the main session writes.** Neither agent touches `board.json`, `draft.md`, `resolve.md`, or anything else, and neither runs `sopboard.py`.
- **Do not add a slot.** Every extra sentence of setup is a hint about what the answer should be. If a run reads badly, fix what goes into the slots, not the prompts around them. THE METHOD is a fixed block like THE PRINCIPLE: never trim it, reorder it or add to it for one business.
- **One pass per locked Before.** If the owner reopens the upper half and the Before changes materially, that is a new Before and it earns two fresh agents.
