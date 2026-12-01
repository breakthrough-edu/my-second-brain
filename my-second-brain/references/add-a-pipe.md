# Add a Pipe: the Chief's half

A Pipe copies records from other software (an accounting or shop export, another Lark Base) into one Mirror table of the Data Hub, one way, under its own Lark app. Two skills install it: this file does the Chief's half (the registry rows, the stamp, the sharing), then `breakthrough-company-os` installs the Pipe itself and hands back here. Read this whole file before the first command.

Below, `<registry>` is `scripts/registry/registry.py`, `<p>` the lark-cli profile of the company being built (pass it on every call), and `<state>` the registry state file.

**Where it runs.** v1 puts a Pipe on the Chief's own computer, under the Chief's own macOS account. If the owner asks for a company computer now, say exactly this and stop: "v1 puts the Pipe on your own computer; the company computer install comes with the company computer block, and it is not built yet."

## 1. Three checks, in order; stop at the first that fails

1. **The company side is installed.** `~/.claude/skills/breakthrough-company-os/SKILL.md` exists. If not, give the owner this line to run, and stop until it has run:

   ```bash
   npx skills add -g breakthrough-edu/breakthrough-company-os -a claude-code codex -y
   ```

2. **The registry is connected here.** `python3 <registry> --profile <p> schema-version --state <state>` exits 0. Exit 4 names which side to update; a missing state file means this computer is not the one the registry was built on: stop and say so. On a synced vault (`vault_home: synced` in `bootstrap-progress.md`) the registry was built on the desktop, the vault's home: the Pipe is added there: when this Mac has a battery (`pmset -g batt` lists an `InternalBattery`), say so in one line and stop ([second-computer.md](second-computer.md)).
3. **The Mirror exists.** The table the Pipe fills is in the Data Hub and in the Table Registry as a Mirror (`python3 <registry> --profile <p> tables --state <state>`). A table not designed yet goes to `breakthrough-base-schema-design` first; a Pipe never makes a table or a column.

## 2. Settle five things with the owner, in their words

- **The software** it copies from, and so the Pipe's **Name**: `<software> pipe` (`Xero pipe`). A name used before by a removed Pipe cannot be used again: its row is kept.
- **The route**: `manual-export` (the owner exports a file by hand), `auto-export` (the software saves an export into a folder by itself), or `api` (v1: a table in another Lark Base).
- **The schedule**: how often it runs, in the owner's words ("every hour", "weekdays at 9").
- **The computer** it runs on (in v1, the Chief's own: name it, `MacBook Air`).
- **Whose account the key hangs on**: the Lark app's owner, and for `api` the source app's owner too. This is what the leaving-staff list reads later.

## 3. The Chief's commands, in this order

1. **The Machine Registry**, the first time any machine is installed (it says so if it already exists):
   `python3 <registry> --profile <p> add-registry machine --state <state>`
2. **The receipt columns** on the Mirror (`Source Ref`, `Sync Status`, `Last Synced`, `Sync Note`); never typed by hand:
   `python3 <registry> --profile <p> stamp-mirror-table --state <state> --table-id <Mirror tbl>`
3. **The Mirror's registry row names its Pipe** (running it again updates the same row):
   `python3 <registry> --profile <p> register-table --state <state> --table-id <Mirror tbl> --role Mirror --source-system "<software>" --pipe "<Name>"`
4. **The Pipe's own Lark app, made by the owner** in the Lark developer console (open.larksuite.com/app): create a custom app named after the Pipe; turn on the bot capability (without it the Bases cannot be shared to the app); under permissions add only reading and writing Base records and fields, nothing that sends messages. If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for. Then the owner tells you the **App ID** (`cli_...`) and nothing else. The App Secret stays in the console until the company side asks the owner to type it into Terminal; it never comes through this chat.
5. **The Machine Registry row:**

   ```bash
   python3 <registry> --profile <p> register-machine --state <state> --name "<Name>" --kind Pipe \
       --what "<one sentence, the owner's words>" --source "<software>" --route manual-export \
       --actions "creates <Mirror>
   changes <Mirror>" \
       --key-account "<whose account>" --machine "<computer>" --schedule "<the owner's words>" --confirmer me \
       --app-id cli_...
   ```

   There is no `--key-location` for a Pipe: the script writes it from the registry schema's Keychain rule (`pipe_keychain`), the same rule the Pipe reads its key by, so the row names exactly the item the Pipe opens (`<computer>, login Keychain item breakthrough-company-os / pipe-<slug>`, plus the source app's item for `api`). A Pipe that only adds rows gets `creates` alone. It refuses (writing nothing) a table that is not a Mirror, an Actions line that does not read, a missing route or schedule, a `--key-location` typed for a Pipe, and a Name whose slug equals that of another installed Pipe (`ZZ Shop pipe` and `zz-shop pipe` would share a Keychain item): rename one. The row carries the App ID (`--app-id`) so that removing this machine later can take its app off every Base and wiki folder by reading the row (`org.py unshare-app`); it is an ID, never a Secret, which the command refuses.
6. **Give the app the two Bases:** `edit` on the Data Hub, `view` on the registry, never full access:
   `python3 <registry> --profile <p> share-to-app --state <state> --app-id cli_...`
   Refused right after publishing: Lark can take a few minutes to know a new version; run it again. Refused with the bot capability off: turn it on (the same publish rule), then run it again.

Each command ends with its read-back. Anything but exit 0 stops here: do what its `Next:` line says.

## 4. Hand over, then come back

Load `breakthrough-company-os` and follow its `references/add-a-pipe.md` from its first line, with the Name, the route, the App ID, the Mirror's table ID and `<state>`. It ends by sending you back here.

## 5. After the Pipe's first good run

1. `python3 <registry> --profile <p> built-state --state <state> --out <built-state.json beside the state file>`, then reprint the Machinery Roster: `python3 scripts/machinery-roster/roster.py --vault <vault> --built-state <built-state.json>`. The Pipe now shows as built.
2. **The daily backup.** If this computer has none yet, `scripts/backup/README.md` says how (`backup.py prepare-schedule`).
3. **Record the install** in the machine-installs register the vault keeps: the Name, the computer, the plist's label (`com.breakthrough-company-os.pipe.<slug>`), where its home is, and how to stop it (move its plist out of `~/Library/LaunchAgents`).

## Removing a Pipe

`breakthrough-company-os`'s `references/remove-a-pipe.md` holds the order. The Chief's part is one command; it writes `Removed on` and nothing else, and the row stays:
`python3 <registry> --profile <p> remove-machine --state <state> --name "<Name>"`
