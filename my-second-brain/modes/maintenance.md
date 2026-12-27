# Maintenance Mode: the anti-drift half of the weekly ritual

**The question this half answers: is the house still what it says it is?** Everything here is about keeping the vault from rotting: doors that lost their folders, notes that broke their own schema, a memory file quietly growing into a pile, a wing guide that describes a business from four months ago. Most of it is mechanical, most of it is decidable without the owner, and that is exactly why it is separated from the other half.

**It runs FIRST, and the order is load-bearing.** The distillation half reads the state of the house to decide what is worth keeping; this half is what makes that state true. Distilling out of a drifted house distills the drift.

⛔ **One doorbell, two files.** The doorbell in the generated command-base skill rings once and names the half that is actually overdue rather than handing the owner a choice. This file runs, and then [distill.md](distill.md) runs. An owner who does name a half gets that half, and it runs alone.

Cadence comes from `cadence_days` in `99_Meta/maintenance-state.md` (weekly by default). ⛔ Every staleness comparison in this file reads that key; never assume 7.

## Run the machine pass first

`python3 <skill>/scripts/checkup.py "<vault-path>"`

It covers the mechanical share of the checks below in seconds, so the human pass spends its attention on judgment (orphans, misfiling, what a wing guide actually says now). The script is strictly report-only: it never moves, renames, or deletes anything, and its findings are proposals. Fold its output into the ONE report at the end; the owner still rules on every fix.

**Dead links are in that report too.** The script resolves every `[[wikilink]]` the way Obsidian does and prints one line per missing target, most-linked first, with the notes that point at it. Propose a fix only where the target is certain (a note that was renamed or moved and can be named); a link whose target cannot be named is listed for the owner, never guessed. Links from notes under `98_Archive/` come as one summary line and are left alone: archive history is not repaired.

**The rulebook can be printed on demand.** `python3 <skill>/scripts/decisions.py "<vault-path>" --lane <lane>` lists the active decisions of one lane (or of every lane, without the flag), newest first. It prints and writes nothing, so there is no index file to keep in step.

⛔ **Read the report, not the exit code.** `checkup.py` returns 0 even when it printed errors, on purpose (it is a linter, not a gate). A session that checks the exit code and reports "clean" has read nothing.

⛔ **Do not run `deck.py doctor` here and do not fold dark dashboard cells into this report.** Every key it reports is optional in §8, so nothing it finds is a violation, and a weekly list of legal-but-unfilled keys is a nag the owner learns to scroll past. `doctor` runs when the owner asks why a panel is dark, and no other time.

⛔ **The dashboard rebuild is NOT this pass's job.** It belongs to the command-base skill's session start, where it already happens. ⛔ Do not add a backstop for it here either: this pass is reached through a doorbell that lives in that very session start, so a backstop here shares a single point of failure with the thing it backs up.

## Then the link sharing sweep (a company that went organization)

Right after the machine pass, when `99_Meta/bootstrap-progress.md` reads `company_mode: organization` and names a `registry_state:`, run the company's link sharing sweep:

`python3 <skill>/scripts/registry/registry.py --profile <lark_profile> --lark-bin <lark_bin> sharing-sweep --state "<registry_state>"`

It reads, with the owner's own login on this machine, the link sharing of every Base the state names and of every node of every brain's wiki subtree, found by walking the subtree (a page someone makes in Lark under a closed parent is born open to the whole company). It prints only what is open, by name and link, and what it could not read, with Lark's code; then it writes the sweep's date and counts into the Operations Base, which is where the Auditor reads when the owner last swept.

- **Fold its output into the ONE report**, under its own heading: the OPEN list as it printed it, the COULD NOT READ list with each line's Next, and the date it recorded. ⛔ Read the output, not the exit code: exit 1 means something is open or unread, and the lines say which.
- **Closing is the owner's call, asked once for the whole list.** Read him the OPEN list and ask whether to close them. On his yes, run the same line with `--close` added: it closes each one and reads it back, and says NOT closed with the reason for any that would not. For a page whose close did not hold, it raises one Request to the page's Lark owner, kind `System problem`, carrying the page's name and link only (the Support bot tells them at once, link only), and never a second while that one is open. ⛔ Never `--close` without that yes in this session.
- **A one-line skip is the whole entry** when the vault has no organization (`company_mode: solo`, no `registry_state:`, or the script prints `SHARING SWEEP SKIPPED`): say that line in the report and move on. A vault that joined a company by ticket skips too: the Chief's own Session sweeps.
- ⛔ **No schedule, no launchd, nothing on the bot machine.** The sweep needs a person's Lark login, and the computer the bots run on never holds one. It runs here, in this pass, or not at all; the Auditor raises a Request to the owner when two weeks pass without one.

## The checks

Scan, build ONE report, fix nothing yet.

**Doors, doorplates and the directory**

1. **Doors and the directory, four things at once.** (a) **Exists:** every room, lane, brand subfolder, wing **and playbook folder** has a door. ⭐ **The playbook folders are the ones worth naming here**, because they are the only doors nothing else audits: they are made at runtime by `breakthrough-method-builder`, so the install-time wiring checks never see them, and doctrine §9.1 makes the door mandatory from the day the folder exists. A playbook folder without a door is a finding. (b) **Unique:** exactly one `_`-prefixed file per folder, never two (§5). (c) **Content:** the door's text still describes what is actually in the folder. (d) **Directory:** `Home.md` audited against the filesystem **in both directions**, every folder listed exists and every folder that exists is listed, minus the three documented exemptions (inside a project folder, inside `99_Meta/Skills/`, and `99_Meta/memory-archive/` itself). ⭐ **A folder that turns out to be a whole new wing is not a directory fix.** Home, the doors, `CLAUDE.md` and §8 all have to move together, which is `breakthrough-vault-guardian`'s job; name it here and propose opening it, ⛔ never paper over it with a Home line.

    ⭐ **(c) is the one with teeth.** A door that exists and is unique can still be a lie: it was written the week the room was moved into and the room has had a year since. Scan door **content** for **rooms, brand folders and playbook folders**, around seventeen files plus however many kinds of work the owner has written up. ⭐ **On a playbook door, (c) means the top half only.** The bottom half is a record of things that already happened and is never edited to stay correct; ⛔ do not rewrite rows, and ⛔ do not fill in a missing result from memory, which is what beat 1 of a real session does with the source in front of it (§9.3). ⛔ **Do not scan `## Observations` sections**, ⛔ do not scan the SOP menu (`breakthrough-sop-builder` reconciles that itself every time it runs), and ⛔ do not judge a wing guide's `## Current state` here, which is prose and gets its own check below.

    Cross-reference `capture-progress.md`: rooms or lanes captured once and **untouched** for four cadence periods are listed as **cold**, proposal only (revisit, or mark stable).

    ⭐ **`untouched` means nothing in the folder has changed; ⛔ it does not mean capture has not run again.** Read the newest change inside the folder itself. The other reading makes this check say something that is true of every healthy vault by about the sixth week: rooms are moved in once, in the first week or two, and are never "captured" a second time, so almost every room would be named cold every week from then on, forever. ⚠️ **One alarm the owner knows is empty and they learn to skip the whole report**, which costs more than this check is worth.

    ⚠️ **File timestamps are not durable, and this check has to survive that.** A sync, a restore, or a copy to a second machine rewrites every modification time at once and nothing notices; this product says the same thing about `built_on:` for the same reason. Two rules follow. **A date written inside a note beats the file's timestamp whenever one exists** (`status_since:`, `created:`, the newest dated journal line linking that room): a person wrote it, and copying a vault does not move it. And ⛔ **if the newest timestamps across the whole vault land on or around one day, they were rewritten, not earned**: say so in one line and list nothing as cold this run.

    1b. **Playbook folders and their memory pointers.** For every folder in `04_Methodology/Playbooks/` (list the folders themselves: one that holds only methods and no playbook yet counts the same), look for one line naming that folder in Claude's own memory. Read the whole index of that memory with a file tool, not only the part loaded at the start, or a pointer further down gets reported missing every week. ⛔ **No path is written here and none is to be guessed**: the session already knows where its memory lives, which is also why this check reads the same on every operating system (⚠️ said plainly: it has not been run on Windows). A folder with no line is a finding: list it, propose the line (the folder named, never the file inside it, in the words the owner would go looking with), and ⛔ write it only on the owner's yes. A line aimed at a file inside the folder is mis-aimed: propose re-aiming it. A folder with a line in both that memory and the vault's `99_Meta/memory.md` is a finding too: propose retiring the vault file's copy. ⛔ **This check counts pointers.** It does not judge the playbooks or open their doors (check 1 does that).

    ⭐ **Why it exists, and the one case that must not become an alarm.** The vault's own `CLAUDE.md` tells every session to leave that pointer, and until this check nothing looked to see whether it had. ⚠️ **That memory lives on the machine and belongs to the folder the session was opened in**, so the first run on another machine finds none of them. Say that in ONE line ("this machine's memory has none of them yet"), ⛔ never one finding per folder: an alarm the owner knows is empty teaches them to skip the report, the argument check 1 already makes for cold rooms.

    **Restoring, and where it is allowed.** Offer to restore only when this session was opened at the vault's root folder. Opened anywhere else, say so and write nothing: the line would land in that other folder's memory, where no session working in the vault will read it. ⚠️ A subfolder of the vault is anywhere else too, unless the vault is a git repository. ⭐ **Before writing a line, look once in `99_Meta/memory.md` for a line naming the same folder** (a vault older than this check keeps its pointers there). When there is one, MOVE it, ⛔ never copy it: the line goes into Claude's own memory and its old copy is retired to `99_Meta/memory-archive/` the way check 13 retires any line, in the same breath, on the same yes. A copy is one line in two places.

    **No such memory here: the fallback.** ⛔ Which case this is, is not a guess, and the report names exactly one. A session that was told at its start where its own memory folder is has one, whether or not anything is in it yet (Claude Code says so in what it hands the session, and `/memory` opens that folder for the owner): empty is the one-line case above, and the vault file is read only to move an old line out of it. A session that was told nothing of the kind has none, because the environment keeps none or the owner switched it off, ⛔ and a path worked out from how such folders are usually named does not count as being told: say so once, check the folders against the vault's `99_Meta/memory.md` instead, and say what that costs (that file is read only when the owner opens the day, so a session opened mid-day does not see it). ⛔ Never report both.

**Machine-layer self-check**

2. **Required `99_Meta` files.** Every control file `required_meta_files` in `scripts/checkup.py` names is present. ⛔ **Do not copy those names here.** That list is the whole list and not a sample of it, the machine pass above is what reads it (`check_required_meta`), and a second copy on paper is a second thing to keep true: the day the product generates one more control file, the paper copy is the one that goes on saying the old number. A missing one is an error, not a note.
3. **Standard guards.** Every guard `bootstrap-progress.md` records as installed is still registered where it says it is. ⭐ **This one reports at INFO and never errors**, deliberately: a declined guard and a machine that could not run one are correct outcomes, and a weekly scolding for an answer the owner was asked to give is how a check gets switched off.
4. **Top-level rooms.** Nothing has appeared at the vault root that the doctrine does not name.
4b. **Links and dependency trees.** No symlink inside the vault points out of it, and no `node_modules` or other dependency tree has landed inside it. ⭐ **This is the one check whose damage is invisible from inside the vault**: Obsidian indexes whatever it can reach and follows symlinks, so one link can upload an entire external tree as vault content while the folder on disk still looks small. The numbers then disagree with each other and the cause gets blamed on something else first (version history is the usual wrong answer). A link pointing back INTO the vault reports at INFO and is not damage, only duplication in search results. ⛔ To remove one, plain `rm`, never `rm -r`: the recursive form passes through the link and deletes what it points at.

**One file, judged on its own**

5. **Record (`cb:`) schema.** Every `cb:` record against its family in §8.
6. **Type-mounted families.** Every note that mounts a family through `type:` against §8.
7. **Tag vocabulary.** Every tag used against `99_Meta/tagging-vocabulary.md`. A tag that is not on the list is a proposal to add it or a typo to fix, and the report says which it looks like.
8. **Schema violations, the judgment layer.** ⛔ A key §8 has NOT declared is **not** a violation: flag it as a judgment call ("register it in §8, or drop it"), never as an error. Watch `lane:` in particular: required on SOPs, methods, playbooks and lessons, and a blank one makes that note invisible to every lane-filtered view.

**Relationships between files, and the calendar**

9. **Freshness.** Read `maintenance-state.md` and say, in one line, how each half stands against `cadence_days`: `last_tidy` for this pass, `last_distill` for the other. ⭐ This is the check that makes stamping at the close non-optional: skip the stamp and Freshness reports maintenance as permanently overdue.
10. **Orphans.** Notes with no inbound links, reachable from no door (skip `99_Meta`, `98_Archive`, daily notes). Remember what reachable means: entity notes are found by type plus address, not by links (§3), so a client note with no backlinks is normal. The real orphan is a note whose type family has no home rule, or a file in a folder nothing explains.
11. **Misfiled.** Notes whose content contradicts their location (a procedure in an entity room; a client note in Inbox; a filled record where a template should be; a project in the wrong lane by the §1 ladder). Judge by the doctrine's filing tests and precedent table; cite the rule per item.
12. **Inbox drain.** Everything sitting in `00_Inbox/` gets named, each with a proposed destination and the rule behind it. ⛔ **There is no age threshold**: whoever runs the pass names what is there.

    ⛔ **A move INTO `04_Methodology/` is never part of a batch ruling**, from this check or from check 11. A Lesson, Method or Playbook draft waiting in `00_Inbox/` (a page received from a predecessor, a book or a teacher carries `received_from:`; any of them carries `confirmed_by_owner: false`) is named with its destination like everything else, and then left out of "fix all" and "fix by group" by name. It lands only one page at a time: offer to walk those pages separately, and for each one the owner wants, show that page as it will land and ask for the yes for that page. A received page goes through `breakthrough-method-builder`'s "Writing a received page in" section, which does exactly that. Doctrine §4 law 4 names "accept all" as the thing that does not count. Left alone, it stays in `00_Inbox/` and is named again next week.
13. **Memory weight, the mechanical half only.** Session-log entries older than 30 days rotate to `99_Meta/memory-archive/YYYY-MM.md` (create the folder on first rotation; append under a dated heading, ⛔ never delete). Recent decisions trimmed to the newest 10 (the full notes live in `02_Command-Base/Decisions/`). Active-initiatives rows matching no live work get flagged.

    ⛔ **The `## This week's compass` slot is exempt from all of it.** It is replaced whole every week by check 14 and it has exactly one week in it at a time, so there is nothing in it old enough to rotate; archiving it would file a copy of something that already has its own note in `02_Command-Base/Reviews/`. The other half does not touch it either.

    **The line to hold, past which it is the other half's business:** rotation and trimming are mechanical and land here. ⛔ **"This memory line looks like a durable fact about the owner" is a judgment and does NOT land here**; hand it to the distillation half, which writes the pool that claims like that have to age in, and where the owner rules on it. ⛔ **This half never writes that pool**; it counts it (check 14's Pool vitals) and nothing more, and `breakthrough-session-report` writes it too, at a session's closeout.

    ⭐ **A retired fact line goes to `99_Meta/memory-archive/` like everything else, and this matters more than tidiness.** The failure this product has actually produced is a thing the owner said out loud being silently dropped. Retiring is the owner's "no"; keeping the body is how a no stays reviewable.

    ⚠️ The line count past which the file is too heavy is `memory_max_lines:` in `99_Meta/maintenance-state.md`, beside `cadence_days`. ⛔ Never hardcode it here: an owner running two businesses legitimately carries a longer memory than one running a stall, and a threshold nobody can move is one they learn to ignore.

**Truth of the written record**

14. **Weekly rollup, and the two things that close it.** Compress the week's `01_Daily/` entries into a weekly review filed in `02_Command-Base/Reviews/` (`type: weekly-review`), grouped by wikilink backlink, on the `Weekly-Review.md` shape in `99_Meta/Templates/`. Fill every section down to **Pool vitals**; ⛔ leave **What I noticed** alone, the other half writes it. The compression itself needs no ruling beyond a glance; it is memory maintenance.

    ⛔ **A week with nothing in `01_Daily/` gets no review.** A break is covered by the next one, never by a stub: a folder half full of empty reviews is a folder that stops being read, and this layer is read by machines every single week.

    ⚠️ **Ask for the headline; ⛔ never write it.** One line, the owner's own words, pasted back as said. It is the only sentence in the whole ritual that is not mechanical, and it is the seed for the theme check below, which is exactly why the AI's own reading of the week is kept out of it and given its own section in the other half.

    **Pool vitals** is three counts off `99_Meta/Hypotheses/` itself: open, graduated this week, expired this week. ⛔ Nothing else goes in that section.

    ⭐ **Two producers hang off this item's close, and they are here for one reason: they read what this check just wrote.** Splitting either into the other half would put a producer and its only input on opposite sides of a handover, which is the exact failure this product keeps finding (an address and a shape with nobody writing into them).

    - **Theme check (the doorbell).** Read `02_Command-Base/Reviews/` for a `type: monthly-theme` with `status: active`. **None** → propose opening one, seeded from this week's headline. **One that this week's headline contradicts, or whose `month:` is more than a month behind** → say so and propose replacing it. ⛔ **Proposal only, always:** a theme is the owner's word for their own month, and one the machine picked is a label, not a theme. ⛔ **Never open one silently and never close one silently.** On yes: write the new theme from the `Monthly-Theme.md` template with `Follows [[<the theme it replaces>]]`, and **in the same breath** flip the old one to `status: closed` with today's `status_since:` and write `Followed by [[<the new theme>]]` under its title. ⭐ **Both directions get written at the one moment somebody knows both names**; that mutual link is the whole reason the review layer reads as a line rather than a pile, and it is what the command-base skill's growth conversation walks. On no: nothing is written, and it is not raised again until the next run. **Why this check exists at all:** a monthly theme has a family, a template and an address, and until this line it had no producer, which is how a vault goes eight weeks without a theme while everything looks correctly set up.

    - **This week's compass.** Overwrite the `## This week's compass` slot at the top of `99_Meta/memory.md` with this week's **headline**, **Top 3** and **active theme**. ⛔ **This is that slot's only writer**, it is replaced whole (⛔ never appended to), and it holds one week at a time. The reason it exists is a reader, not tidiness: session start reads `memory.md` as its first act, so the morning after the ritual the AI opens already carrying the week the owner just described. ⛔ Do not copy anything else into it: the record of record is the review note itself.
15. **`## Current state` refresh.** The wing guide's `## Current state` section, in the owner's own words, refreshed if the week moved it. ⚠️ **This is the one state in the whole vault carried by prose, which no machine can judge.** So it is asked, never assumed: show what it says today and ask whether it is still true.

## Close

16. **Stamp `maintenance-state.md`.** Set `last_tidy:` and append a one-line history entry (date, items found, items fixed). ⭐ **`last_tidy` is this pass's own key: the key and the pass carry two names for one thing, and this is the one place that says so.** ⛔ **This half stamps `last_tidy` and nothing else.** The other half stamps `last_distill`; that is the whole reason the file keeps two dates, and it is what lets the doorbell name the half that is actually overdue.
17. **`CLAUDE.md` drift check.** Read the vault root `CLAUDE.md` against reality (a skill renamed, a second wing added, a rule amended). If it has drifted, propose the specific edit and let the owner approve. ⛔ Never rewrite it silently (§4, law 5). ⭐ **If it drifted because the law itself moved** (a wing opened, a family was added, a rule was loosened), patching this file alone leaves the rest of the amendment undone: that is `breakthrough-vault-guardian`'s job, and the honest move is to propose opening it rather than to fix the sentence here.

## Then hand over

18. ⛔ **Do not close the ritual here.** Load [distill.md](distill.md) and run it. The last word of the week (next week's hook) is spoken there, because that is where the ritual actually ends.

## How to present it

Grouped by check, each item one line: what, where, proposed action, rule cited. Then ask for ONE ruling: fix all, fix by group, or walk through item by item. ⛔ The one exception is a move into `04_Methodology/` (check 12): it is never inside "fix all" or "fix by group", only its own yes for that page. Purely mechanical items (a stale `updated:`, a dead link, a Home entry that lost its folder) can be pre-marked "will do unless you object". Moving or renaming anything the owner wrote needs explicit approval, always, and a move rewrites its inbound links in the same breath (§3).

Execute what was approved. Append every move to `filing-log.md`.

⭐ **This half writes that log and never reads it back, and the one line above is the whole of its business with it.** The reader is the other half: [distill.md](distill.md)'s filing-patterns pass, which is where the doctrine's "three filings to the same missing home become a proposal" actually happens. ⛔ **Do not grow a second copy of that pattern check here.** A session that greps this file for `filing-log`, finds this line, sees a write, and concludes the law promises a check nobody built has found the writer and stopped one file short of the reader; the two proposals it would then produce would run back to back in the same ritual, for one room.

## First-run honesty

On a young vault most of this finds nothing. Say so in one line and move on. ⛔ Never manufacture findings to look thorough; a short honest pass builds more trust than a padded one, and it is also what makes a real finding believable when one turns up.
