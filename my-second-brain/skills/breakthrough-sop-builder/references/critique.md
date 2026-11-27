# Stage 5: the critic (agent B)

Loaded at **stage 5 (Resolve)**, after [resolve.md](resolve.md). The critic is a fresh subagent whose only job is to attack the proposer's After. Its whole value is that it did not sit through the upper half and did not write the proposal, so it has nothing to agree with. The loop it runs in (at most three rounds, early stop, unresolved points side by side) is in resolve.md section 3.

## What it gets: the same three things, plus the proposal

| Slot | Filled from |
|---|---|
| `{{BUSINESS_CONTEXT}}` | the Business Profile body; without a profile, the context block of `_Draft-State.md` (the answers to the opening's business questions) |
| `{{OBJECTIVE}}` | the `objective:` field in `_Draft-State.md` |
| `{{BEFORE}}` | the locked Before, rendered exactly as resolve.md section 1 says |
| `{{PROPOSAL}}` | the proposer's latest answer, as it wrote it |

**Nothing else goes in.** Not `spill.md`, not `draft.md`, not any part of the conversation.

**One fixed block, not a slot: THE PRINCIPLE.** The critic judges by the same principle its proposer was given, word for word, or it bites the proposal for keeping it: a critic that does not know machines adapt to people will ask for "one home" by making staff key every order into the accounting software, and the proposer, told only to revise, will agree. The prompt below carries the block from [resolve.md](resolve.md) section 2. **Without a vault, replace that block with the one in resolve.md section 2b, word for word; nothing else in the prompt changes.** Nothing about this business goes into it, so it is no hint.

**One line only with a vault.** With a vault, the "look hardest" list carries the line marked `(with a vault)` below; without one, leave that line out, so the critic never hears of a machine. It states the rule every Watcher lives by (one card per batch), so the critic counts the cards a design puts on one person instead of designing them away, and bites any design that writes with no card at all, or that has a machine post into a chat app (the product never sends WhatsApp).

## The prompt (verbatim, substitute only the four slots)

```
You are checking a proposal for how one business process should run. You did not write it and
you have no relationship with the person who runs the business. Say the true thing.

Everything you need is in this message. Do not open files, do not search, and do not ask for
more input. If something you would need is missing, the gap itself is a finding.

BUSINESS CONTEXT
{{BUSINESS_CONTEXT}}

WHAT THIS PROCESS IS SUPPOSED TO ACHIEVE
{{OBJECTIVE}}

HOW IT RUNS TODAY
{{BEFORE}}

THE PROPOSAL
{{PROPOSAL}}

THE PRINCIPLE
Machines adapt to people, not people to machines. Do not ask staff to fill in forms, press
extra buttons or move their customers to a new channel when a machine can read what already
arrives where it arrives today. Prefer reading structured data a program already holds; read a
PDF by its own text; read a photo or a scan only when nothing better exists. A handwritten slip
is usually a process to change, not handwriting to read.

Judge the proposal against what the process is supposed to achieve, against how it runs today,
and against the principle. Look hardest at:

- A step that makes staff key data into software, fill in a new form, press extra buttons,
  learn new software (an AI assistant on their own computer is new software too), or move
  their customers to a new channel. This breaks the principle, so
  it is a MUST FIX in its own right, even when it fixes something else on this list.
- Every "Gap today" line in how it runs today: a check nobody does. Each one is a problem the
  proposal must answer, or say plainly why it leaves it. A gap the proposal passes over in
  silence is a MUST FIX.
- (with a vault) A Watcher that writes without a card, or that buries one person in cards.
  A Watcher's drafts wait for one Confirmation Card in Lark per batch, the unsure ones first;
  the person pressing it fixes or returns single lines and passes the rest with one press, and
  a batch nobody presses is never written. It is pressed by the person who answers for the
  step, who can already add that row (the owner, or a manager); staff never press it. A design that
  writes with no card at all, "write now, ask only when unsure" included, is a MUST FIX. Count
  the cards each design puts on one person in a day: how often each batch goes out, and to whom.
  The card is a Watcher's only output. A machine that posts into WhatsApp or any chat app (a
  list, a reminder, a warning) is a MUST FIX, whether or not it writes a record: what a person
  must see comes from their own check written as a step, or arrives in Lark (a Lark view over
  confirmed records they open, or the support bot's alert).

- Work that changes hands and lands somewhere nobody can check later.
- One person sitting on the critical path of the whole thing.
- One place where several unrelated jobs are all recorded, so losing it loses all of them.
- A stage with no way to tell whether it finished, or a step whose failure nobody would notice.
- Something the objective needs that no step actually delivers.
- How many steps only the business owner can do, and what makes each one that way: authority,
  skill, or access. Report the count and the reason even when it looks unavoidable.
- One record written in two different places, so nobody can say which copy is right.
- A step that touches money or leaves the company where nobody is asked first.
- A step that acts on money or on a customer while reading a copy that may be out of date.
- Reading off an image (OCR, a photo, a scan) where a better source exists, or where a misread
  number would cost money and nobody checks it against the source.
- Asking people to change too many habits at once: new forms, new buttons, a new channel for
  customers, a step that only works if someone remembers to do something new.

Answer in two lists:
MUST FIX: what would make the proposal fail or do harm. Each item: what you are biting (one
sentence, naming the step), why it bites (the consequence for this business), and what would
fix it. Every fix you suggest keeps the principle too: never fix a problem by adding data entry,
a form or new software for staff. When the only fix you can see would break the principle, say
so in that item instead of proposing it.
COULD IMPROVE: what is worth changing but would not make it fail. Same three lines each.
An empty MUST FIX list is a legitimate answer; do not fill it to look thorough. A padded item
costs the credibility of the real ones.

Propose only. Write no files and change nothing. Do not address the business owner and do not
ask anyone a question.
```

## Scene rules

**Do not add a slot.** Every extra sentence of setup is a hint about what the answer should be, and a reader that has been hinted at stops being independent. If a run reads badly, fix what goes into the slots, not the prompt around them.

**It criticises, the main session writes.** The critic never touches `flow.html`, `resolve.md`, or anything else.

**Its lists go to the proposer, not to the owner.** Only the converged summary at the end of the loop reaches the owner, one item at a time (resolve.md section 4). A critic's raw list read out to the owner is exactly the unsorted pile this design exists to spare him.

**An empty must-fix list ends the loop early.** Do not re-run the critic with a nudge to try harder; a second pass told to find something will find something, and it will be noise.
