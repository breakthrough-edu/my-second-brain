# Remove a Watcher, or a Confirmer: the Chief's half

Three different things get removed, and each has its own order. Read the one that applies from its first line. `<registry>`, `<p>` and `<state>` are as in [add-a-watcher.md](add-a-watcher.md).

Nothing here deletes a record a Watcher wrote: those rows are the company's, in the presser's name. A removed machine keeps its Machine Registry row with `Removed on` dated, so its name cannot be used again.

## A. One Channel stops being watched

1. **The company side first.** Load `breakthrough-company-os` and follow its `references/remove-a-watcher.md`: it unticks the group (or stops polling the Intake Table), says what happens to the cards still open, and hands back here.
2. **The row:** `python3 <registry> --profile <p> remove-machine --state <state> --name "<Name>"`. It writes `Removed on` and nothing else; the row stays.
3. **Reprint the Machinery Roster** (`built-state`, then `roster.py --built-state`, as in [add-a-watcher.md](add-a-watcher.md) section 5). If an SOP still asks for this Watcher, the roster shows it as not built: with the owner's yes, rewrite that SOP's Before step back to how the work is now done by hand, move `last_verified` to today, and render its map again (`sopflow.py render <sop> <its folder>/flow.html`); nobody edits the map by hand.

## B. The last Watcher on this computer goes

Do A for each Channel. The company side's last removal also stops the program and moves its plist out of `~/Library/LaunchAgents`. Then:

1. **Take its two Bases away.** In Lark, remove the Watcher's app from the registry Base and from the Intake Base. It never had the Data Hub; check that it still has not.
2. **The app itself:** in the developer console the owner disables the app (or deletes it). Its Keychain item stays until he removes it himself in Keychain Access (`breakthrough-company-os` / `watcher-<slug>`); never remove it for him.
3. **The Intake Base stays** while any Lark Form still feeds it. It is never the source of truth, so a form nobody answers any more can simply be closed.
4. **The machine-installs register:** mark the install removed, with the date.

## C. A Confirmer leaves, or stops pressing

The same day, in this order:

1. **The company side deletes that person's login** from the Watcher's own folder: `breakthrough-company-os`'s `references/remove-a-watcher.md`, section on a Confirmer.
2. **The owner resets the App Secret** in the developer console, then types the new one into the Keychain in his own Terminal, as in [add-a-watcher.md](add-a-watcher.md) section 3 step 7 (`security add-generic-password -U ... -w`). ⛔ Never in this chat, never run for him.
3. **Availability:** remove the person from the app's availability range. If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for.
4. **Their edit on the tables:** take it away in the Data Hub if they leave the company.
5. **Every row they were the Confirmer or Backup confirmer on** gets someone else: run `register-machine` again with the same flags as at install and the new `--confirmer` (or `--backup-confirmer`); the row with that Name is updated, not doubled. The new person must already be able to add those rows, and scans the QR once on the company side.
6. **The SOP:** if they were the step's R (the Watcher step sat in their row, because they pressed its Confirm card), a new sitting of the SOP (`breakthrough-sop-builder`) moves the step to the new presser's row, and the roster is reprinted, so the card and the registry name the same person. If they were the step's A (they pressed its Approve card), the same sitting writes the new A.
