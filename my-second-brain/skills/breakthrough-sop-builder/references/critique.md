# Stage 5: the critic (agent B)

Loaded at **stage 5 (Resolve)**, after [resolve.md](resolve.md). The critic is a fresh subagent whose only job is to attack the proposer's After. Its whole value is that it did not sit through the upper half and did not write the proposal, so it has nothing to agree with. The loop it runs in (at most three rounds, early stop, unresolved points side by side) is in resolve.md section 3.

## What it gets: the same slots as the proposer, plus the proposal

| Slot | Filled from |
|---|---|
| `{{BUSINESS_CONTEXT}}` | the Business Profile body; without a profile, the context block of `_Draft-State.md` (the answers to the opening's business questions) |
| `{{OBJECTIVE}}` | the `objective:` field in `_Draft-State.md` |
| `{{BEFORE}}` | the locked Before, rendered exactly as resolve.md section 1 says |
| `{{PLATFORM_FACTS}}` | with a vault only: exactly what the proposer got, as resolve.md section 1 says |
| `{{PROPOSAL}}` | the proposer's latest answer, as it wrote it. In rounds 2 and 3 the critic is the same agent continued, so it gets only the proposer's new answer under the line resolve.md section 3 gives, not this prompt again |

**Nothing else goes in.** Not `spill.md`, not `draft.md`, not any part of the conversation.

**One fixed block, not a slot: THE PRINCIPLE.** The critic judges by the same principle its proposer was given, word for word, or it bites the proposal for keeping it: a critic that does not know machines adapt to people will ask for "one home" by making staff key every order into the accounting software, and the proposer, told only to revise, will agree. The prompt below carries the block from [resolve.md](resolve.md) section 2. **Without a vault, replace that block with the one in resolve.md section 2b, word for word; nothing else in the prompt changes.** Nothing about this business goes into it, so it is no hint.

**A second fixed block, not a slot: THE METHOD.** Sections 2 to 6 of [resolve-method.md](resolve-method.md), word for word, pasted where the prompt says `<<THE METHOD>>`: the same text the proposer got, with the same vault or no-vault cut (that file's section 1). The critic walks the same passes on the proposal that the proposer walked on today, so the two argue from one method and not from two. It is the same for every business, so it is no hint.

**Three things only with a vault.** With a vault, the "look hardest" list carries the two lines marked `(with a vault)` below, and the prompt carries the `PLATFORM FACTS` heading with its slot. Without one, leave all three out, so the critic never hears of a machine. With one, paste the two lines without the words `(with a vault)`: that prefix is a mark for you, like the marker lines of resolve-method.md, and is never sent. The first marked line states the rule every Watcher lives by (one card per batch, Confirm pressed by the step's R, Approve by the step's A where the step needs one), so the critic counts the cards a design puts on one person instead of designing them away, and bites any design that writes with no card at all, or that has a machine post into a chat app (the product never sends WhatsApp). The second makes a guess about outside software a must-fix, and says in the same breath that unverified software is a flag and never a reason to drop a step.

## The prompt (verbatim, substitute only the slots and paste THE METHOD)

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

PLATFORM FACTS
{{PLATFORM_FACTS}}

THE PROPOSAL
{{PROPOSAL}}

THE PRINCIPLE
Machines adapt to people, not people to machines. Do not ask staff to fill in forms, press
extra buttons or move their customers to a new channel when a machine can read what already
arrives where it arrives today. Prefer reading structured data a program already holds; read a
PDF by its own text; read a photo or a scan only when nothing better exists. A handwritten slip
is usually a process to change, not handwriting to read.

THE METHOD
<<THE METHOD>>

Judge the proposal against what the process is supposed to achieve, against how it runs today,
and against the principle. Walk the passes of THE METHOD in order on the proposal. A check
THE METHOD calls a floor that you can see broken in the proposal is a MUST FIX. Look hardest at:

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
  a batch nobody presses is never written. The card is called Confirm and is pressed by the
  step's R, who can already add that row (the owner, a department head or a manager); staff
  never press it. A step that touches money, leaves the company or falls under a rule of the
  owner's own also needs Approve from the step's A, someone above R, unless R is the owner.
  A design that writes with no card at all, "write now, ask only when unsure" included, is a MUST FIX. Count
  the cards each design puts on one person in a day: how often each batch goes out, and to whom.
  The card is a Watcher's only output. A machine that posts into WhatsApp or any chat app (a
  list, a reminder, a warning) is a MUST FIX, whether or not it writes a record: what a person
  must see comes from their own check written as a step, or arrives in Lark (a Lark view over
  confirmed records they open, or the support bot's alert).
- (with a vault) A statement about what a piece of outside software can or cannot do that
  PLATFORM FACTS does not carry. It is a guess, and a MUST FIX: the fix is to mark the step
  unverified and name the question for the business owner or the vendor, never to drop the
  step. A step designed on unverified software that says so is not a fault.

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
MUST FIX: what would make the proposal fail or do harm. Each item: the pass it came from, what
you are biting (one sentence, naming the step), why it bites (the consequence for this business), and what would
fix it. Every fix you suggest keeps the principle too: never fix a problem by adding data entry,
a form or new software for staff. When the only fix you can see would break the principle, say
so in that item instead of proposing it.
COULD IMPROVE: what is worth changing but would not make it fail. Same lines each.
A step that touches money or leaves the company where nobody is asked first is never only a
COULD IMPROVE.
An empty MUST FIX list is a legitimate answer; do not fill it to look thorough. A padded item
costs the credibility of the real ones.

Propose only. Write no files and change nothing. Do not address the business owner and do not
ask anyone a question.
```

## Scene rules

**Do not add a slot.** Every extra sentence of setup is a hint about what the answer should be, and a reader that has been hinted at stops being independent. If a run reads badly, fix what goes into the slots, not the prompt around them. THE METHOD is fixed like THE PRINCIPLE: never trim it or add to it for one business.

**It criticises, the main session writes.** The critic never touches `board.json`, `resolve.md`, or anything else.

**Its lists go to the proposer, not to the owner.** Only the converged summary at the end of the loop reaches the owner, one item at a time (resolve.md section 4), and only after the lint gate (resolve.md section 3b). A critic's raw list read out to the owner is exactly the unsorted pile this design exists to spare him.

**An empty must-fix list ends the loop early.** Do not re-run the critic with a nudge to try harder; a second pass told to find something will find something, and it will be noise.
