# Add a Remote Port: the Chief's half

A Remote Port is the owner's own Claude Code Session, reached from their Lark private chat when they are away from the computer. It is not a Gate bot and not another person's permission: it is this Session with a Lark entry, so in an SOP it counts as `Session`. Two skills install it: this file does the Chief's half (the checks, the Machine Registry row, the app in the developer console), then `breakthrough-company-os` installs the program that listens and hands back here. Read this whole file before the first command.

Below, `<registry>` is `scripts/registry/registry.py`, `<p>` the lark-cli profile of the company (`lark_profile:` in `99_Meta/bootstrap-progress.md`), and `<state>` the registry state file (`registry_state:` there).

**Where it runs.** On the computer that holds this vault, under the owner's own macOS account, and that computer is a desktop Mac that stays on: ⛔ never a laptop, and the company side's installer refuses a Mac with a battery. So a Remote Port needs the vault to live on a desktop Mac. If this vault lives on a laptop (`pmset -g batt` lists an `InternalBattery`), say so plainly and stop (on a synced vault, `vault_home: synced`, say instead that it is added on the desktop, the vault's home, and stop): "A Remote Port runs only on a desktop Mac that stays on, so it can answer while you are out. Your vault lives on a laptop, so it cannot have one here." If the owner asks for it on a company computer, say exactly this and stop: "A Remote Port is your own Session, so it lives where your vault lives: on your own computer." On a synced vault (`vault_home: synced` in `bootstrap-progress.md`), this is done on the desktop, the vault's home ([second-computer.md](second-computer.md)).

## 1. Five checks, in order; stop at the first that fails

1. **The company side is installed.** `~/.claude/skills/breakthrough-company-os/SKILL.md` exists. If not, give the owner this line to run, and stop until it has run:

   ```bash
   npx skills add -g breakthrough-edu/breakthrough-company-os -a claude-code codex -y
   ```

2. **The registry is connected here.** `python3 <registry> --profile <p> schema-version --state <state>` exits 0. Exit 4 names which side to update; a missing state file means this computer is not the one the registry was built on: stop and say so (on a synced vault, the registry was built on the desktop: go on there).
3. **The three kinds rule is in the vault.** The vault's `CLAUDE.md` holds the line `<!-- three-kinds-rev: N -->` with N at least 1. Missing or older: run SKILL.md step 13 (the second-half retrofit, which says the block back and waits for the owner's yes), then come back here. ⛔ Never edit `CLAUDE.md` from this file.
4. **His Lark login can read a message back.** `lark-cli auth check --profile <p> --json --scope "im:message.p2p_msg:get_as_user im:message.group_msg:get_as_user im:message.reactions:read"` answers `"ok": true`. The Remote Port reads back every send he presses through this login. Missing: say the cost (this login can read all his chats, and the Remote Port's Claude acts through it), and on his yes log him in again with the Remote Port's whole line, his company login's whole list plus those three (`python3 <registry> --profile <p> login-line --for remote_port` prints it), then `--device-code`, as Station 5 Step 10 item 5 says; then run `<registry> login-check` and this `auth check` again, both. ⛔ Never a line asking only for the three, and never `--scope` alone: a re-login that grants anything new replaces every grant his login held with exactly what it asks for. He may say no: the Remote Port still sends, and each pressed send's card then says sent, not verified.
5. **One Remote Port per person.** If the Machine Registry already has a Remote Port for this person that has no `Removed on`, stop: "You already have a Remote Port on <Machine>. Remove that one first if you want it somewhere else." (`register-machine` refuses it anyway.)

## 2. Settle three things with the owner, in his words

- **His name, and so the Name**: `<人名> 的 Remote Port`, in the language he speaks to you: `Tan 的 Remote Port` or `Tan's Remote Port`. A name used before by a removed Remote Port cannot be used again: its row is kept.
- **What it is for**, one sentence ("so I can tell my brain what to do when I am out").
- **The computer** it runs on: this one, a desktop Mac. Name it the way he does (`Mac mini`).

Then say this, before anything is created: "It answers while this computer is on and online, and this computer stays on. After a restart or a power cut it starts again by itself and reads what you sent while it was down."

## 3. The Chief's commands, in this order

1. **The Machine Registry**, the first time any machine is installed (it says so if it already exists):
   `python3 <registry> --profile <p> add-registry machine --state <state>`
2. **The Remote Port's own Lark app, made by the owner** in the Lark developer console (open.larksuite.com/app). Read him these steps one at a time and wait for each:
   1. Create a custom app named after the Remote Port (`Tan's Remote Port`). Turn on **Bot**.
   2. **Permissions**, only these: receive private messages sent to the bot; send messages as the bot; read messages and the files in them; add a reaction to a message; update a card the bot sent. Nothing else: no Base, Docs, Drive, Wiki, Calendar, Contacts, Mail or Approval permission, and nothing that acts as a user. Everything the Remote Port does in Lark, it does as him, through his own lark-cli login; the app only carries the chat.
   3. **Events and callbacks**: choose to receive them through a **long connection** (no request URL). Add the events `im.message.receive_v1` (receive messages) and `card.action.trigger` (card button pressed). The second is easy to miss, and without it the buttons do nothing.
   4. **Availability**: only himself.
   5. If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for. A brand new app always shows one: its availability counts only once that first version is released.

   Then he tells you the **App ID** (`cli_...`) and nothing else. The App Secret stays in the console until the company side asks him to type it into Terminal; it never comes through this chat. ⛔ Do not share the registry or the Data Hub with this app: it is given no Base at all.
3. **The Machine Registry row:**

   ```bash
   python3 <registry> --profile <p> register-machine --state <state> --name "<Name>" --kind "Remote Port" \
       --what "<one sentence, his words>" \
       --key-account "<whose account the app hangs on: his>" --machine "<computer>" \
       --schedule "listens while <computer> is on; checks logins daily" --confirmer me \
       --app-id cli_...
   ```

   A Remote Port has no `--actions` (it is his own Session and its app is given no Base), no `--route`, and no `--key-location`: the script writes the Key location from the registry schema's Keychain rule (`remote_port_keychain`), the same rule the Remote Port reads its key by (`<computer>, login Keychain item breakthrough-company-os / remote-port-<slug>`). It refuses, writing nothing, any of those three, and a second Remote Port that is not removed and would share the same Keychain item. The row carries the App ID (`--app-id`) so that removing this machine later can take its app off every Base and wiki folder by reading the row (`org.py unshare-app`); it is an ID, never a Secret, which the command refuses.

Each command ends with its read-back. Anything but exit 0 stops here: do what its `Next:` line says.

## 4. Hand over, then come back

Load `breakthrough-company-os` and follow its `references/add-a-remote-port.md` from its first line, with the Name, the App ID, the vault's absolute path, `<state>`, `<p>` and the computer's name. It sets up the key, the pairing with his phone, the macOS permission, the schedule and the daily backup, says the limits to him, and ends by sending you back here.

## 5. After the first reply from his phone

1. `python3 <registry> --profile <p> built-state --state <state> --out <built-state.json beside the state file>`, then reprint the Machinery Roster: `python3 scripts/machinery-roster/roster.py --vault <vault> --built-state <built-state.json>`.
2. **Record the install** in the machine-installs register the vault keeps: the Name, the computer, the plist's label (`com.breakthrough-company-os.remote-port.<slug>`), its home folder, lark-cli's working folder (`~/.breakthrough-rp/<8 hex>`, its event bus only), the eight cells the company side printed, and how to stop it (move its plist out of `~/Library/LaunchAgents`).

## Removing a Remote Port

`breakthrough-company-os`'s `references/remove-a-remote-port.md` holds the order. The Chief's part is one command; it writes `Removed on` and nothing else, and the row stays:
`python3 <registry> --profile <p> remove-machine --state <state> --name "<Name>"`
Then reprint the Machinery Roster as in section 5.
