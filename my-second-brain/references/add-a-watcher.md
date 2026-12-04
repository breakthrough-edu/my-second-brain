# Add a Watcher: the Chief's half

A Watcher listens to one Channel (a WhatsApp group, or a Lark Form's Intake Table), drafts the records people used to retype, and sends a Confirmation Card in Lark; nothing is written into the Data Hub until someone who can already add that row presses it, and then it is written in that person's name. Two skills install it: this file does the Chief's half (the checks, what to settle with the owner, the registry rows, the stamps, the app in the developer console, the sharing), then `breakthrough-company-os` installs the program that listens and hands back here. Read this whole file before the first command. Removing one is [remove-a-watcher.md](remove-a-watcher.md).

Below, `<registry>` is `scripts/registry/registry.py`, `<p>` the lark-cli profile of the company (`lark_profile:` in `99_Meta/bootstrap-progress.md`), and `<state>` the registry state file (`registry_state:` there).

**Where it runs.** The first version puts every Watcher on the owner's own computer, under his own macOS account: one Watcher app and one program for the whole computer, and one Machine Registry row for each Channel it listens to. If the owner asks for a company computer now, say exactly this and stop: "The first version puts the Watcher on your own computer; the company computer install comes with the company computer block, and it is not built yet." With staff, say this once as well: "Until a company computer arrives, the Base logins of the managers who press its cards live on your own computer too."

## 1. Six checks, in order; stop at the first that fails

1. **The company side is installed.** `~/.claude/skills/breakthrough-company-os/SKILL.md` exists. If not, give the owner this line to run, and stop until it has run:

   ```bash
   npx skills add -g breakthrough-edu/breakthrough-company-os -a claude-code codex -y
   ```

2. **The registry is connected here.** `python3 <registry> --profile <p> schema-version --state <state>` exits 0. Exit 4 names which side to update; a missing state file means this computer is not the one the registry was built on: stop and say so. On a synced vault (`vault_home: synced` in `bootstrap-progress.md`) the Watcher is installed on the desktop, the vault's home: when this Mac has a battery (`pmset -g batt` lists an `InternalBattery`), say so in one line and stop ([second-computer.md](second-computer.md)).
3. **An SOP asks for it.** The Machinery Roster has a card for this Watcher (`### <n> · <source> watcher`). Everything below is read off that card, never composed: `How it connects`, `Card`, `Confirmation Card goes to`, `Who may press`, `With no Backup confirmer`, `Checked by`. No card: the SOP comes first (`breakthrough-sop-builder`), then reprint the roster.
4. **Every table it creates is a Source table.** `python3 <registry> --profile <p> tables --state <state>` lists each record on the card's `Writes` line with Role `Source`. A Watcher only adds rows to tables born in the Data Hub: never a Mirror, never a change to a row. A table not designed yet goes to `breakthrough-base-schema-design` first; a Watcher never makes a table or a column.
5. **The card names one presser, with a Lark account.** The presser is the step's R: the Watcher step sits in the row of the person who presses its Confirm card. If `Confirmation Card goes to` says "<name> needs a Lark account for this", stop until that person has one, or a new sitting of the SOP (`breakthrough-sop-builder`) moves that step to the row of someone higher and the roster is reprinted. If it names two people (one per step), stop: the first version's row holds one Confirmer, so put it to the owner whether one of them presses for both steps (a new sitting of the SOP moves both steps to that person's row, then reprint).
6. **The plan lets this Confirmer add the rows.** A Confirmer must already be able to add a row to every table it creates (section 2). The owner always can: the Data Hub is his. Anyone else needs edit on those tables, and giving a person edit on some tables and not the whole Data Hub is Lark's advanced permissions, on the Pro plan only (the Data Hub's Manager role, go-organization Step O9). Read the plan where it is already recorded, nothing new: `lark_plan:` in `99_Meta/bootstrap-progress.md`, or `python3 <registry> --profile <p> plan --state <state>` (Registry Info's `Lark plan` cell, the one the bots read). On `starter` or `unknown`, when the card names anyone but the owner, stop before anything is built (the same holds for a Backup confirmer, who is never the owner: on the free plan there is none) and say so in his words: "On Lark's free plan only you can press this Watcher's cards: letting <name> add rows to just these tables is a Pro feature, and the whole Data Hub is never shared to make it work." Then either he presses himself (a new sitting of the SOP moves that step to his own row, which makes him its R, and the roster is reprinted) or the Watcher waits for Pro. ⛔ Never share the Data Hub with a Confirmer as a stopgap.

## 2. Settle these with the owner, in his words, one per turn

- **The Name**: `<Channel> watcher` (`订单群 watcher`), as the roster prints it. A name used before by a removed Watcher cannot be used again: its row is kept.
- **The Channel**: a WhatsApp group (route a: the program reads WhatsApp Desktop's own database on this Mac; he ticks the group on the company side's install), or a Lark Form (its answers land in an Intake Table in the Intake Base). On a computer that is not a Mac there is no route a: the only way in is forwarding into the Watcher's own Lark bot (route d). Say that plainly before going on.
- **The Confirmer**: the person the card's `Confirmation Card goes to` line names, the step's R. Only someone who can already add a row to every table it creates: the owner, or a Lead or a Manager given edit on those tables. Staff never press (the Staff role adds and changes only its own rows), so never write a staff member here, whatever the step's words say.
- **The Backup confirmer, or none.** Someone else who can add those rows; the card moves to them at twice the Overdue hours, and the first press wins. On the free plan there is none (check 6). A company of one has none: read him the card's `With no Backup confirmer` line (the card goes to him alone, is reminded once at Overdue hours, and expires at 7 days with one line naming how many rows and from when; nothing is ever written without a press).
- **Overdue hours**: how long a card may wait before the reminder. Default 24.
- **How often it sends its batch**: already in the SOP's hand (`Watcher @ <Channel> · batch: <how often>`); read it back, do not ask again.
- **What tells two sendings of one record apart**, for each table: the record's own natural key in his words ("the customer and the PO number"). The message id catches the same message twice; only this catches the same order sent twice, which the card then marks "looks like one already there" for the person to decide.
- **Two or three real example messages for each record**, as they really arrive. They go to the company side with the handover, never into the SOP or the roster.

Then say the costs, once, before anything is created, as the card's `How it connects` line prints them: a Mac only, and a desktop that stays on, never a laptop (that is the rule, not a refusal: on a laptop it installs, and it stops reading whenever the lid closes; on a synced vault, `vault_home: synced`, it is installed on the desktop, the vault's home, [second-computer.md](second-computer.md)); he is in the group himself; WhatsApp Desktop stays open (after a restart or a power cut, it catches up); a WhatsApp update can stop it without notice, and until a fix the group's messages are forwarded to the Watcher's bot; WhatsApp has not approved this, it is only not a new connection to it; `node` needs Full Disk Access; every group member's words go to Claude on his own Claude login, so he tells the group (the README names PDPA; this is not legal advice). Add one sentence: "A company number is the cleaner shape; it comes with the company computer." Voice notes and videos are not read in the first version; the card lists them.

## 3. The Chief's commands, in this order

1. **The Machine Registry**, the first time any machine is installed (it says so if it already exists). On a registry made before the Watcher, the same command adds the columns it lacks (`Overdue hours`) and nothing else:
   `python3 <registry> --profile <p> add-registry machine --state <state>`
2. **The receipt columns** on each Source table it writes (`Source Ref`, `Source Note`); never typed by hand:
   `python3 <registry> --profile <p> stamp-watcher-table --state <state> --table-id <Source tbl>`
3. **A Lark Form only: the Intake Base and its table.** The first time, make the Intake Base (it is closed like the others, holds only what outsiders send, and is never backed up, because it is never the source of truth):
   `python3 <registry> --profile <p> add-intake --state <state>`
   Make the Intake Table in it with the form's questions as its columns, then stamp its four receipt columns (`Intake Status`, `Data Hub record`, `Handled by`, `Handled at`), which only the Watcher writes:
   `python3 <registry> --profile <p> stamp-intake-table --state <state> --table-id <Intake tbl>`
   Then the owner builds the Lark Form on that table and shares the form's link, never the Base.
4. **The Confirmer can add the rows.** In the Data Hub, the Confirmer (and the Backup confirmer) has edit on every table the Watcher writes; the owner already has it, and anyone else has it only through the Manager role, on Pro (check 6). Lark is the gate: a press by someone without it is refused by Lark itself, and the row is not written. A staff member is never given this: the Staff role adds and changes only its own rows, so staff never press a Watcher's card.
5. **The Watcher's own Lark app, made by the owner** in the Lark developer console (open.larksuite.com/app). One per computer: if this computer already has a Watcher (a Machine Registry row of kind Watcher on this Machine with no `Removed on`), use its app, skip to sub-step 4 for the new people, then sub-step 5. Otherwise read him these steps one at a time and wait for each:
   1. Create a custom app named `Watcher · <computer>`. Turn on **Bot**.
   2. **Permissions, as a person (user identity), only these five**: `base:app:read`, `base:table:read`, `base:field:read`, `base:record:read`, `base:record:create`. Nothing else as a person: no messages, no documents, never a whole domain. Lark remembers every permission a person ever granted one app, so the app's own list is the real ceiling, and each Confirmer's login asks for these five only. **As the app itself**: send messages and cards as the bot, receive private messages sent to the bot (the forwarding route), update a card the bot sent, and read and write Base records (it is given only the registry `view` and the Intake Base `edit`).
   3. **Events and callbacks**: receive them through a **long connection** (no request URL). Add `im.message.receive_v1` (receive messages) and `card.action.trigger` (card button pressed). Without the second the buttons do nothing.
   4. **Availability**: the owner, each Confirmer and each Backup confirmer. Without it a Confirmer's QR scan shows only "no permission".
   5. If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for. A brand new app always shows one: its availability and permissions count only once that first version is released.

   Then he tells you the **App ID** (`cli_...`) and nothing else.
6. **The Machine Registry row**, one per Channel:

   ```bash
   python3 <registry> --profile <p> register-machine --state <state> --name "<Name>" --kind Watcher \
       --what "<one sentence, his words>" --source "<Channel>" \
       --actions "creates <Source table>" \
       --key-account "<whose account the app hangs on>" --machine "<computer>" \
       --schedule "<how often, as the SOP's hand says>" --confirmer <me or open_id> \
       --backup-confirmer <open_id> --overdue-hours 24 --app-id cli_...
   ```

   Leave out `--backup-confirmer` for a company of one; the command then says the card goes to the owner alone. There is no `--key-location` for a Watcher: the script writes it from the registry schema's Keychain rule (`watcher_keychain`), made from the computer's name because one app serves the whole computer, and prints it (`<computer>, login Keychain item breakthrough-company-os / watcher-<slug>`). It refuses, writing nothing: no `--confirmer`; a Backup confirmer who is the Confirmer; an Actions line that is not `creates`; a table that is not a stamped Source table (it names `stamp-watcher-table`); no Actions; a typed `--key-location`; Overdue hours below 1. The row carries the App ID (`--app-id`) so that removing this machine later can take its app off every Base and wiki folder by reading the row (`org.py unshare-app`); it is an ID, never a Secret, which the command refuses.
7. **The App Secret goes into the Keychain, typed by the owner, and only here.** He copies the Secret from the developer console and runs this in his own Terminal, with the account the previous command printed; it asks for the Secret twice and shows nothing:

   ```bash
   security add-generic-password -U -s breakthrough-company-os -a watcher-<slug> -w
   ```

   ⛔ Never ask for the Secret in this chat, never run this command for him, and never read the item back. The program reads it from the Keychain and hands it straight to lark-cli each time it adds a Confirmer; no model ever sees it.
8. **Give the app its Bases:** `view` on the registry, `edit` on the Intake Base when there is one, never the Data Hub:
   `python3 <registry> --profile <p> share-to-app --state <state> --app-id cli_... --kind Watcher`
   Refused if the app already has the Data Hub: take it away in Lark first. Refused right after publishing: Lark can take a few minutes to know a new version; run it again.

Each command ends with its read-back. Anything but exit 0 stops here: do what its `Next:` line says.

## 4. Hand over, then come back

Load `breakthrough-company-os` and follow its `references/add-a-watcher.md` from its first line, with: the Name, the App ID, the Channel, each table's name and Table ID, the natural key for each, the example messages, the Confirmer and Backup confirmer, Overdue hours, how often, the vault's absolute path, `<state>`, `<p>` and the computer's name. It ticks the group, sets the macOS permission, has **each Confirmer scan a QR once on this computer's screen** (they press agree on their own phone; Lark lets no admin press it for them; their login covers the five Base permissions only, lives in the Watcher's own folder, is renewed every day, and is deleted the day they leave), sets the schedule and the daily backup, says the limits to him, and ends by sending you back here.

## 5. After the first card is pressed and its row read back

1. `python3 <registry> --profile <p> built-state --state <state> --out <built-state.json beside the state file>`, then reprint the Machinery Roster: `python3 scripts/machinery-roster/roster.py --vault <vault> --built-state <built-state.json>`. The Watcher now shows as built.
2. **The SOP's Before catches up.** With the owner's yes, rewrite each Before step this Watcher serves to read exactly as its After step, words and R, and move the SOP's `last_verified` to today. The Machine Registry's `Installed` is already dated by `register-machine`.
3. **The daily backup.** If this computer has none yet, `scripts/backup/README.md` says how (`backup.py prepare-schedule`).
4. **Record the install** in the machine-installs register the vault keeps: the Name, the computer, the plist's label (`com.breakthrough-company-os.watcher`), its home folder, the cells the company side printed, and how to stop it (move its plist out of `~/Library/LaunchAgents`).
