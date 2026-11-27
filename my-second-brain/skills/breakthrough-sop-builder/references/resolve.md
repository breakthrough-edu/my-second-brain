# Stage 5: Resolve, the After worked out by two fresh readers

Loaded at **stage 5 (Resolve)** only, with or without a vault. The Before is locked: the upper half grilled today's workflow until it was complete and the vagueness gate passed. Now two subagents with fresh contexts work out how the work should run instead, and the owner sees only what they converge on.

Why two, and why fresh: a reader that sat through the upper half has nothing left to disagree with, and a proposer that grades its own proposal passes it. One proposes, the other attacks, and the main session (you) only carries messages, keeps the record and writes the files.

The critic's prompt and its "look hardest" list live in [critique.md](critique.md). This file holds the proposer's prompt (section 2 with a vault, section 2b without one), the loop, and the summary.

---

## 1 · What both of them get: exactly three things

| Slot | Filled from |
|---|---|
| `{{BUSINESS_CONTEXT}}` | the Business Profile body; without a profile, the context block of `_Draft-State.md` (the answers to the opening's business questions) |
| `{{OBJECTIVE}}` | the `objective:` field in `_Draft-State.md` |
| `{{BEFORE}}` | the locked Before, rendered as lines (below) |

**Nothing else goes in.** Not `spill.md`, not any part of the conversation, not the people and systems lists (the names are already in the Before). The critic gets one more slot, the proposer's latest proposal; that is all.

Render `{{BEFORE}}` as one line per step, then one line per record, then one line per gap, so the reader spends its attention on the process and not on parsing markup:

```
Stage <column> | <person> | step <n>: <step text> | hands to: <person>, step <n> | lands in: <system>
Record <name> | lives today in: <where> | passes through: <whose hands>
Gap today | <what nobody checks> | noticed only when <how>
Person <name> | role: <Staff, Manager or Lead>
```

The step lines come from the Before board; keep `lands in` exactly as it stands there, `nowhere written down` included. The record lines come from the "things this process writes down" block in `draft.md`. The gap lines come from the Before's `Gaps today` table, word for word: a check nobody does today is a fact about today, and it is exactly the kind of thing the two readers exist to answer. The person lines, with a vault only, come from each person's `Company role:` line, asked at the opening of stage 5: one line for every person in the Before's R or A except the owner, and a person with no `Company role:` line is written `role: Staff`.

## 2 · The proposer's prompt (agent A, verbatim, substitute only the three slots)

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
  the person talking to it, after showing them a confirmation card.
- A Watcher: a program that listens to a chat group or a form and drafts a record from what
  arrives there. Its drafts wait for one Confirmation Card in Lark per batch: every so often
  (twice a day, every 20 drafts) it sends one card listing all of them, the ones it is unsure
  of first (read from an image, or not matching). The person pressing it fixes or returns
  single lines and passes the rest with one press; the records are written in that person's
  name. The card is pressed by the person who answers for the step, who can already add that
  row (the owner, or a manager); staff never press it. A batch nobody presses is never written. A step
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

THE PRINCIPLE
Machines adapt to people, not people to machines. Do not ask staff to fill in forms, press
extra buttons or move their customers to a new channel when a machine can read what already
arrives where it arrives today. Prefer reading structured data a program already holds; read a
PDF by its own text; read a photo or a scan only when nothing better exists. A handwritten slip
is usually a process to change, not handwriting to read.

WHAT TO PRODUCE
1. Findings, strongest first, each tagged with one kind:
   - tech: a machine can take this work over or check it.
   - process: the step itself is ill (a missing check, a loop, a record kept twice), and the
     process should change whatever the tools.
   - people: who does it, who hands to whom, who is the only one who can.
   Give each finding: what is wrong (one sentence, naming the step), what to do instead, and
   why it is worth it for this business.
2. The proposed new way, one line per step, in order:
   <n> | <who does it> | <what they do, in plain words> | <whose hand: the person, their AI
   session, the Gate bot, a Watcher on <where it listens>, or nobody because a Pipe copies it>
   | <what changed from today, or "unchanged">
   A step that does not change is copied from today word for word. Steps may be removed,
   added, merged, moved or given to someone else; say which.
3. What you are unsure of, in one line each.

Propose only. Write no files. Do not address the owner and do not ask anyone a question.
```

## 2b · The proposer's prompt without a vault (agent A, verbatim, same three slots)

Without a vault the company has no machine to offer, and the proposer is not told about any. Its findings are process and people only. Use this prompt instead of section 2; everything else in this file (the loop, the summary, the rulings, writing the After) is the same.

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

WHAT TO PRODUCE
1. Findings, strongest first, each tagged with one kind:
   - process: the step itself is ill (a missing check, a loop, a record kept twice, a slip
     nobody can read later), and the process should change.
   - people: who does it, who hands to whom, who is the only one who can.
   Give each finding: what is wrong (one sentence, naming the step), what to do instead, and
   why it is worth it for this business.
2. The proposed new way, one line per step, in order:
   <n> | <who does it> | <what they do, in plain words> | <where it is written down> |
   <what changed from today, or "unchanged">
   A step that does not change is copied from today word for word. Steps may be removed,
   added, merged, moved or given to someone else; say which.
3. What you are unsure of, in one line each.

Propose only. Write no files. Do not address the owner and do not ask anyone a question.
```

⛔ **A tech finding never reaches the owner here.** The prompt does not offer machines, but an agent may still suggest one, and so may the critic. Drop it from the summary without a word; it is not "declined", it was never on the table. The owner may raise a tool himself: write his own words into `## Known unresolved` as his idea, and do not build on it.

## 3 · The loop: at most three rounds

1. **Round 1.** Send A the prompt. Send B the critic's prompt (critique.md) with A's proposal in its slot.
2. **B answers in two lists**: must-fix and could-improve. **If must-fix is empty, stop.**
3. **Round 2 and 3.** Send A only B's must-fix list, word for word, under this line, also word for word: "The critic says these must change. Revise the proposal. Refuse any of them whose fix would break THE PRINCIPLE in your instructions (staff keying data into software, a new form, extra buttons, new software, or a new channel for customers): say in one line which part of the principle it breaks, and keep your version. Where you disagree for any other reason, say why in one line and keep your version." Send B the revised proposal. Continue A and B in their own contexts across rounds (the same two agents), so each remembers what it already said. ⭐ The principle outranks the critic: a proposal that gave in to a must-fix that breaks it has drifted, and the owner is the one who pays for the drift by having to reject it.
4. **Stop after B's third answer whatever it says.** A must-fix point A still refuses after round 3 is **unresolved**: neither agent decides it, and neither do you. A must-fix that **first appears in B's third answer** was never seen by A: it goes into the summary as an unresolved point marked "raised by the critic in its last answer, not answered by the proposer", with B's text and no side written for A. Do not send A a fourth round to answer it.

Write every round into `resolve.md` in the working folder as it happens: A's proposal, B's two lists, A's replies, **each pasted whole, exactly as the agent wrote it**, could-improve lists included. Never a condensed line under a "full text" heading. That file is the record of the whole pass, and a summary of it is not.

⚠️ If this environment cannot open subagents, run A and B as two separate passes, each starting from its own prompt with nothing else in front of it, and tell the owner you did. ⛔ Never skip B, and never let one pass both propose and judge.

## 4 · The summary, and the owner's rulings

From the last round, write a **converged summary** at the bottom of `resolve.md`:

- the proposed After, step by step, as A's last version has it;
- each finding that survived, with its kind (tech, process, people; without a vault, process and people only);
- each unresolved point, **A's view and B's view side by side**, one line each, no verdict from you, and no lead-in that tips it either way when you read it to the owner. ⭐ Each side is read to him as **what he would see happen** under it, in one plain line ("Mei checks every DO before it goes out" against "the DO goes out at once, and Mei only sees the ones the program could not read"), never the critic's reasoning or its technical detail: he rules on what the business will look like, not on the argument.

Then take it to the owner **one item at a time**. Never the raw rounds, never the whole list pasted. State the item, and **with a vault, say what each Watcher in it costs before he accepts it**, as "<what> every <how often>, one card to <who>" ("订单每天两次一张卡给 Tan": one Confirmation Card in Lark per batch of drafts, pressed by the step's A, the owner or a manager who can already add that row, never by the staff member who used to retype it). Take how often from the item and say it as A's suggestion, his to set at the next beat ("A 建议每天两次, 你可以定少一点"); when it names none, say "how often you choose at the next beat" and leave it there. When he says he does not use Lark himself, say once that his own Lark comes with the next station of the setup and his staff never need it, then put the item to him again; never take his answer as a decline of the Watcher. A step that cannot wait is "every <record>, one card each", and say that too. An item that looks free in the summary and puts thirty cards a day on the owner is an item he would have declined. Then wait for his call, write the ruling (`accepted`, `declined`, or for an unresolved point the side he chose) next to it in `resolve.md`, then the next item. When he declines an item that a later item stands on, do not improvise a smaller version of the later one: restate it from A's own text without the declined part, mark it in `resolve.md` as "restated without <the declined item>", and put that to him. What he declines does not disappear: at the finish it becomes one line under `## Known unresolved`. Tell him that as he declines, so declining feels like filing rather than losing.

**Zero findings and an After identical to the Before is a legitimate result.** Say so plainly and go to beat 6 with an After that copies the Before. Do not re-run the agents with a nudge to find something.

## 5 · Writing the After

- Write `## After` in `draft.md`: the eight-column step table, from the accepted items only. ⛔ **An unchanged step is copied from the Before word for word, R included.** The map marks it "same as today" and the checker counts it as landed by comparing the words, so a reworded unchanged step reads as a change that never lands.
- Draw the After board in `flow.html`: start from a copy of the Before board's layout inside the After board, then delete, add, move and re-hand steps as the After says. Steps that write into the Data Hub land there; the Systems band of the After board holds the Data Hub row first. Without a vault there is no Data Hub row: the After board's Systems band holds only the real places the owner uses or names, and no step carries a machine badge. Render.
- The owner fixes the After board the way he fixed the Before: he looks, you edit, he refreshes. When he says the After is right, beat 5 is done.

⛔ **The Before is not touched in this beat.** It stays exactly what staff do today, and it changes only when something lands.

## 6 · Scene rules

- **The agents propose, the main session writes.** Neither agent touches `flow.html`, `draft.md`, `resolve.md`, or anything else.
- **Do not add a slot.** Every extra sentence of setup is a hint about what the answer should be. If a run reads badly, fix what goes into the three slots, not the prompts around them.
- **One pass per locked Before.** If the owner reopens the upper half and the Before changes materially, that is a new Before and it earns two fresh agents.
