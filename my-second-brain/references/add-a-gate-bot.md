# Add a Gate bot: the Chief's half

A Gate bot is one Lark bot for one purpose, living in one internal group (the sales group's bot, the warehouse group's bot). It answers from the wiki folders shared to it, and adds, looks up, changes and shows records for the people in that group, always as the person talking to it and always on a card that person presses; a write the table's Approval covers goes to the Approver as a request. Two skills install it: this file does the Chief's half (the checks, what to settle with the owner, the registry row, the stamps, the app in the developer console, the sharing), then `breakthrough-company-os` installs the program and hands back here. Read this whole file before the first command.

Below, `<registry>` is `scripts/registry/registry.py`, `<org>` is `scripts/registry/org.py`, `<p>` the lark-cli profile of the company (`lark_profile:` in `99_Meta/bootstrap-progress.md`), and `<state>` the registry state file (`registry_state:` there).

## 1. Five checks, in order; stop at the first that fails

1. **The company side is installed.** `~/.claude/skills/breakthrough-company-os/SKILL.md` exists. If not, give the owner this line to run, and stop until it has run:

   ```bash
   npx skills add -g breakthrough-edu/breakthrough-company-os -a claude-code codex -y
   ```

2. **The registry is connected here.** `python3 <registry> --profile <p> schema-version --state <state>` exits 0.
3. **The company layer is there.** The Operations Base with its Requests table (`<org> add-operations`), the Staff Roster with an Active Chief row and one Active Super Admin (`<org> people-add`), and the Brain Registry for every brain whose folder the bot will read (`<org> brain-add`).
4. **Every table it adds rows to or changes is a Source table**, and every table it reads is in the Table Registry (`python3 <registry> --profile <p> tables --state <state>`). A Gate bot never adds to or changes a Mirror, and never makes a table or a column. A table not designed yet goes to `breakthrough-base-schema-design` first.
5. **Every table whose Approval column is not blank has an Approver, a Backup approver and Overdue hours**, both people Active on the Staff Roster as Chief, Lead or Manager. A line on such a table stays off until they are.

## 2. Settle these with the owner, in their words, one per turn

- **The Name**: `<group> gate` (`销售群 gate`). A name used before by a removed Gate bot cannot be used again.
- **The group**: one internal Lark group, its own; two Gate bots never share a group, and an external group is refused. The group sets who may hear its answers: anyone in it hears what it says there.
- **The menu**: first read `lark_plan:` in `bootstrap-progress.md`, and check `<registry> plan --state <state>` reads the same (the bot reads the plan there; when it does not, run it with `--set <lark_plan>` first). On `pro` or `enterprise`: which of the seven it does here, one line each: `answers`, `creates <Table>`, `reads <Table>`, `changes <Table> (<field>)`, `suggests`, `reports`, `shows <Table> (<view>)`. A `reads` or `shows` line on a Mirror reaches staff only once the Chief said yes to that Mirror in go-organization Step O9 item 1 (`<registry> staff-may-read`): ask it there before offering the line. On `starter` or `unknown` (go-organization check 5): offer only `answers`, `suggests` and `reports`, and say this once, in their language: "On Lark's free plan a Gate bot cannot add, look up, change or show records: those lines act as the staff member in the Data Hub, which needs the staff roles, a Pro feature, so they wait for Pro; until then it answers from the wiki, takes knowledge change requests and reports problems." (the registry schema's `line_grammar.gate_free_plan`; `register-machine` refuses those lines on that plan with the same words). Read the menu back to them as it will appear. When the plan is Pro later and the owner says "add the record lines", this menu step runs again with the whole menu, then section 3 item 3 on the same Name and section 3 item 6, and no other step: the row is updated, not made again.
- **The wiki folders it may read**: per folder, the brain, the audience in words (All staff, Management) and the folder. A folder for Management only belongs in a group of managers: the bot files a request every day for a Staff member in such a group.
- **Where it runs**: the company computer, or their own Mac until it arrives.

Then say, once: the bot's app can read every message in its group, so that when it comes back after being down it can answer what people asked it meanwhile, and the bot keeps only the messages that @ it or reply to it, dropping the rest without storing them; every person in the group authorizes the bot once on their own phone the first time they ask it for a record; nothing is written until the person presses their card; a write the table's Approval covers goes to its Approver; each person may send it 30 messages an hour; their words go to Claude on the company's Claude login.

## 3. The Chief's commands, in this order

1. **The receipt columns** on each Source table it adds rows to (`Source Ref`, `Void`), never typed by hand:
   `python3 <org> --profile <p> stamp-gate-table --state <state> --table-id <Source tbl>`
   Then, on Pro, **the Data Hub's roles again**, because the roles go-organization Step O9 made predate these columns, so Staff cannot yet fill `Source Ref` (the receipt the bot writes) or mark `Void` (the undo): the dry run `python3 <org> --profile <p> staff-roles --state <state> --out <a file beside the state file>`, read it to the owner, and on his yes the same with `--apply` (it updates the same roles, never a second one). `stamp-gate-table` ends by saying so.
2. **The app**, in the developer console, with the owner: Bot on; under **Permissions & Scopes**, **Batch import** what `python3 <registry> scopes --for gate` prints (the registry schema's `gate_bot_scopes`: the person permissions as `user`, the app permissions as `tenant`; the app permissions include reading the group's messages, said to the owner in section 2).
   Under **Events & Callbacks**, on a long (persistent) connection, exactly two subscriptions, no others: the event `im.message.receive_v1` (a message) and the callback `card.action.trigger` (a card press). An app made by `config init --new` comes with others already on (one seen on a real tenant held six more: message read, reactions added and removed, and three meeting and minutes events): he deletes every one but those two with its row's delete; a callback change shows a version to publish. Available to everyone in the group.
   **Batch import only adds** (seen on a real tenant: a Gate app held 27 tenant scopes beyond its list, among them making groups and sending to many users, and the import left every one): so he then removes, under **Permissions & Scopes**, every scope that is not in the printed block with its row's **Remove**. If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for. Before Export, clear the scope search box: the console's Export copies only the scopes the search box shows. Then he opens **Batch import/export**, the **Export** tab, and pastes all of it here. Save it to a file outside the vault and run `python3 <registry> scopes --for gate --check <the file>`: `PASS`, or each `EXTRA` and `MISSING` line names a scope to remove or add; then the same publish rule, a cleared search box, and paste again (a check that says the Export looks filtered means the search box was not cleared). ⛔ Not done until it reads `PASS`. (Lark's own `offline_access` may stay: the import cannot remove it, and the check allows it.) They give you the App ID only. ⛔ The App Secret is not typed here: they type it into the key store themselves at the machine's half, step A of `breakthrough-company-os`'s `references/add-a-gate-bot.md`, under the account its `configure` prints.
3. **The row**:
   `python3 <registry> --profile <p> register-machine --state <state> --kind "Gate bot" --name "<Name>" --what "<one sentence>" --actions "<the menu, one per line>" --chat oc_... --key-account "<whose account>" --machine "<computer>" --app-id cli_... --plan <lark_plan>` (the App ID goes on the row, so the later verbs can check they are given the same app; `--plan` is `lark_plan:` as written, and a record line on `starter` or `unknown` is refused with the free-plan sentence above)
4. **The shares**: `python3 <org> --profile <p> share-to-app --state <state> --app-id cli_... --kind "Gate bot"` (view on the registry Base, edit on the Operations Base, never the Data Hub), then `python3 <registry> --profile <p> set-wiki-folders --state <state> --name "<Name>" --app-id cli_... --folder "<brain> | <audience> | <node token>"` once per folder. The app joins no wiki space.
5. **The bot joins its group** (the owner adds it in Lark).
6. **Read it all back**: `python3 ~/.claude/skills/breakthrough-company-os/scripts/gate-bot/gate_bot.py check --chief --profile <p> --registry-state <state> --name "<Name>" --app-id cli_...` lists anything missing, in the order to fix it. Look at the group's members it prints with the owner: everyone there will be able to ask the bot.

Then hand over to `breakthrough-company-os`'s `references/add-a-gate-bot.md` with: the Name, the computer, the App ID, the registry state file.

## 4. After the machine side

Reprint the roster (`built-state`, then `roster.py`). Tell the group, in the owner's words, what the bot does and that a bare @mention shows its menu.

## 5. Removing one (the Chief's steps)

After the company side stopped it and cleared its logins (`breakthrough-company-os`'s `remove-a-gate-bot.md`, steps 1 and 2): read its `Wiki folders` lines off the row; `python3 <org> --profile <p> unshare-app --state <state> --app-id cli_... --kind "Gate bot" --wiki-folder "<line>"` (each line); `python3 <registry> --profile <p> remove-machine --state <state> --name "<Name>"`; the owner takes the bot out of its group, resets the App Secret in the developer console and disables the app. Every row it wrote and every request it raised stay.
