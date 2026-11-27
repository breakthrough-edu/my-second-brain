# `_SOP-Menu.md`: the door to the SOP folder

One menu per SOP folder. It is the only file in this vault that deliberately maps content, and it exists so that a person standing in an empty SOP folder can tell what that layer is for.

**This skill is its only writer.** Read it at stage 0 to decide which process this session is writing; write to it at stage 7 (Finalize), action 3, before the roster is reprinted.

---

## The template

Create it exactly like this when the folder has no menu yet.

```markdown
---
type: menu
updated: <date>
---

# SOP Menu

> Maintained by the SOP creation skill. Do not hand edit: the skill reconciles this file against the folder every time it runs, so hand edits get overwritten without warning.
>
> **What belongs in the second section**: processes that are **already happening but were never written down**. ⛔ Not processes that should exist one day. A wish list turns into a forty line guilt list in three months, and then nobody opens this file again.

## Written

## Happening but not written
```

Line shapes, both sections:

```
## Written
- [[Weekly-Stock-Count]] · lane: run

## Happening but not written
- Handling a damaged delivery. One sentence: what the counter staff do when a box arrives torn. (raised by Ah Ming, 2026-08-14)
```

⛔ **The Written line carries no `last_verified`.** The SOP note's own frontmatter already holds it. Storing it twice means storing it wrong, because hand written SOPs are legal and nothing will keep the second copy in step. The menu points at things; it does not report on how alive they are.

---

## The admission test

Applies to `## Happening but not written` only. One question: **is this already happening?**

- Yes, and nobody has written it down: it goes in.
- It should probably exist someday: it stays out.

The reason is worth saying once to the user, because they will want to add wishes. A gap line is a promise made to a future self. A list of processes that already run is a list of things that can be written this month. A list of things that ought to exist is a list of debts, and a file full of debts stops being opened, which costs the vault the one content map it has.

Proposing gap lines is fine and is part of stage 0: read the business profile, work out which common processes actually apply to this kind of business, then **propose** them and let the user confirm each one. What the user says is already happening goes in. What sounds like a good idea does not.

---

## Reconciling at session open

Every run, before anything else:

1. Count the `.md` files sitting directly in the SOP folder (skip the menu itself and skip any subfolders, those are attachment closets).
2. Count the lines under `## Written`.
3. If they do not match, fix the menu on the spot, then carry on with stage 0.

⭐ **Hand written SOPs get listed like any other, with no comment and no badge.** Writing SOPs by hand is legal. The menu is a directory, not a certification, and a menu that grades its entries invites people to argue with it instead of reading it.

⭐ **Maintenance does not back this up, on purpose.** There is no weekly reconciliation check anywhere else, and none should be added: the owner ruled that this gets solved when the skill runs, not on a schedule. This paragraph exists because the usual pattern in this product is "the action does it, and maintenance catches what was missed", and the next person to notice that pattern will want to add the missing half. Do not.

**Accepted cost, recorded rather than hidden**: a vault where this skill is never installed, or has not run in months, has a menu that drifts, and nothing will say so.

---

## When there is no vault

Same file, same two sections, same admission test, created in the SOP folder the user picked at stage 0, on the first finalize and not before.

Two differences:

- **`lane:` is left off the Written lines entirely.** Not blank, absent. There is no lane model here, so an empty field is just a question the user cannot answer.
- **The frontmatter is optional.** Keep it if the user works in a markdown tool that reads it; drop it if the file is only ever read by a person.
