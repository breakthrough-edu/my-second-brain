# Join a company: the Chief's half and the Lead's half

A Lead (someone with their own second brain who keeps a part of the company's knowledge, not necessarily a head of department) joins a company that already runs this system: they get their own second brain on their own computer, read the whole company's knowledge, write only their own, and reach the company's Lark through the join ticket the Chief gives them. Two halves, two computers:

- **Part 1, the Chief's half**, in the Chief's own Session, once per Lead: the Staff Roster row, the Lead's own Lark app, their wiki subtree and its shares, the Brain Registry row, the management group, the ticket.
- **Part 2, the Lead's half**, on the Lead's own computer: setup's Stations 1 to 4 as anyone runs them, Station 5 in its join branch (`modes/setup.md`), then the three steps below in place of Station 6.

**What a joiner never gets**: ⛔ membership of the wiki space (readers reach a subtree only through what is shared to them); ⛔ full access to any Base, the Data Hub above all: a Lead who needs a table files a Request and the Chief's Session builds it; ⛔ edit on anyone else's subtree; ⛔ a Lark app of their own making (the Chief makes it and stays its Lark owner). ⛔ Nothing is ever created because something "cannot be seen": a refused read stops and sends the Lead to the Chief, and a registry that is not there stops as a wrong ticket.

Below, `<org>` is `scripts/registry/org.py`, `<registry>` is `scripts/registry/registry.py` and `<wikisync>` is `scripts/wiki-sync/wikisync.py` in the payload of whoever runs the step. Every `<org>` and `<registry>` command carries `--profile <p>` and `--lark-bin <bin>` as setup recorded them, so nothing lands in another company; the lines below leave that part out. `<wikisync>` takes both once, at `init`, records them and carries them on every later call; it refuses to connect without `--profile`. A `STOPPED`, `REFUSED` or `FAIL` line is followed by a `Next:` line: do exactly that.

## Part 1. The Chief's half

Opens when the Chief says so ("add <name> as a Lead", "add <name> as a head of department", "make a join ticket for <name>", or yes to the go-organization close offering it). ⛔ Never on a guess.

**First, three checks; stop at the first that fails.** The go-organization add-on has ticked Steps O2, O3 and O6 in `bootstrap-progress.md` (the Brain Registry and the Staff Roster, the Operations Base, the management group); if not, go there first (`references/go-organization.md`). `<registry> check --state <state>` reads PASS. The person has a Lark account in this company (a joiner without one waits; ⛔ never make a Lark account for anyone).

Part 1 has no `### Step` lines: it runs once per Lead, and every command in it is safe to run again (each adds only what is missing and reads everything back). Go in this order, one item per turn, and say back what each did.

1. **Who.** Their name as the company says it, and their department (the name their audience folder will carry, `Sales`, say). Find their `open_id` with lark-cli (the `lark-contact` skill's user search) and say the name it found back to the Chief; on their yes, use it. ⛔ Never a guessed `open_id`. Ask once: a Lead, with a brain of their own (this file), or a senior person without one (a Manager on the Staff Roster, go-organization Step O4)?
2. **The Staff Roster:** `<org> people-add --state <state> --person <ou_...> --name "<name>" --role Lead`. It prints the Data Hub role step; hold it for item 7.
3. **Their own Lark app** (one per person, made by the Chief, never shared between two people). With Claude in Chrome, offer to do these console steps in the browser for the Chief, and do them on a yes, reading each page back (`modes/setup.md`, the developer console rule at its top); the Secret is never read or typed by this session either way. ⚠️ The browser must be signed in to this company's Lark organization, or the app's console page answers 403. Otherwise read them this, one instruction per turn, waiting for "done":
   1. "Open the Lark developer console, open.larksuite.com/app, and create a custom app named `<name> · second brain`."
   2. "Under **Availability** (who can use the app), add only `<name>`."
   3. "Under **Collaborators** (or **Members**), add `<name>` as **Developer**. That lets them copy the app's Secret themselves, on their own computer. Do not copy it for them, and never paste it into any chat."
   4. "Leave the bot capability off. Open **Permissions & Scopes**, choose **Batch import**, paste the block I give you, and save." Print the block with `<registry> scopes --for lead` (the registry schema's `hod_app_scopes`: the user scopes their login asks for, `--recommend` plus the company login's extras) and hand them exactly what it printed. ⛔ Not "add none now": Lark refuses a login asking for a scope the app has not enabled (20027), and no approval request reaches the admin. If their first login is still refused with 20027 and names a scope, add that one scope in the console (if the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for), and say so: the list needs it too.
   5. "Batch import only adds: an app can already hold scopes Lark gave it. Under **Permissions & Scopes**, remove every scope that is not in the block I gave you with its row's **Remove**." Then "If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for. Before Export, clear the scope search box: the console's Export copies only the scopes the search box shows. Then open **Batch import/export**, the **Export** tab, copy all of it and paste it here." Save what they paste to a file outside the vault and run `<registry> scopes --for lead --check <the file>`: `PASS`, or each `EXTRA` line is a scope to remove and each `MISSING` one to add, then the same publish rule, a cleared search box, and paste again. ⛔ Not done until it reads `PASS`. Then: "Tell me the **App ID** (it starts `cli_`), and nothing else."

   ⛔ The Secret never comes through this chat, from either of them. The Chief stays the app's Lark owner, so on the day they leave the Chief can reset its Secret and disable it without them.
4. **Their wiki subtree root, made by him in Lark.** "In the company wiki space, make a new page at the top level, beside your own subtree, titled `<name> · <business_name>`. Copy its link and give it to me." Then the shares, every one read back:
   `<org> share-to-lead --state <state> --person <ou_...> --root <the page's link> [--auditor-app <cli_...>]`
   It closes the root's link sharing and reads it back; shares the registry Base with them `can view` and the Operations Base `can edit` (their Session raises and closes their Requests); shares the root `can edit` with them alone (that page and every page under it, the ones made later included); shares it `can view` with the management group; and, when the Auditor is installed, `can view` with the Auditor's App ID. ⛔ It never touches the Data Hub. It refuses a person who is not an active Lead on the Staff Roster, a root that is another brain's, and runs only once the management group is recorded.
5. **The Brain Registry row:** `<org> brain-add --state <state> --brain "<name>" --person <ou_...> --role Lead --subtree-root <the root's link> --person-app <the App ID>`.
6. **The management group, by his hand.** "Open the group `<business_name> 管理层` in Lark and add `<name>`." Read it back: `lark-cli im +chat-members-list --chat-id <the management group's oc_ ID> --profile <p> --as user` lists them. From now on they read every brain's subtree that is shared with the group, and change only their own.
7. **The Data Hub role.** On Pro: "Open `<business_name> Data Hub`, **Advanced permissions**, the role **Manager**, add `<name>`, save." When they were on the Staff Roster before (Staff becoming Lead), item 2's `people-add` printed two steps, and both are the Chief's: first "the role **Staff**, take `<name>` out, save", then the Manager step; ⛔ one data role per person (in both, Lark gives what either allows, so the Staff row rule would no longer bound them, and the Staff membership would stay behind when they leave Manager). Read both lists back by eye: Staff no longer lists them, Manager does. On the free plan: none, and say so: until the plan is Pro they reach the Data Hub only through Requests and through his Session. ⛔ Never share the Data Hub with them as a collaborator, at any level, as a stopgap.
8. **The ticket:** `<org> issue-ticket --state <state> --brain "<name>" --out <a file outside the vault, ~/Desktop/join-<name>.json say>`. It holds where the company is (the registry, the Operations Base, their subtree root, the management group, who they are), never a key or a login, and the file is readable only by him. Hand it over in a private message or by AirDrop, ⛔ never in a group. Tell them, in one line: "Set up your second brain on your own computer; at Station 5 say you have a join ticket."
9. **Their topics on the knowledge map.** Open the `breakthrough-knowledge-map` skill's sitting again and give this Lead the topics they will own (the owner keeps every topic nobody else owns). The map is the one record of who owns which knowledge: the owner's name sits on each topic's row there.
10. **The Super Admin, only if they ask.** Handing the Super Admin to a Lead happens only after they have joined (go-organization Step O10, its Lead branch).

Say what is now true, from the read-backs only: the Staff Roster row, the app's App ID, the root shared and closed, the Brain Registry row, the group, the role (or why none), the ticket's path, and the topics the map now gives them.

## Part 2. The Lead's half

Runs on the Lead's own computer, in their own vault. Stations 1 to 4 run as for anyone: their own brain, their own first SOP. Station 5 runs its **join branch** (`modes/setup.md`, each step says what changes for a joiner): their lark-cli profile is made from the App ID the Chief gave, they log in once the Chief approves it, and Step 10.9 reads the ticket (`org.py read-ticket`) instead of building anything. Reading the ticket writes their registry state file from what Lark returned: the registry, the Data Hub, the Operations Base, the management group, their brain's name, their subtree root, and the Chief's account as their own app sees it.

**Station 6 is not run for a joiner** (building a table takes full access to the whole Data Hub). In its place come the three steps below. Setup's resume rule treats them the way it treats Station 6's: one `- [ ]` line per `### Step` heading below, and the close writes `setup_station: 6`. Their opening line: "Layer 2, in place of Station 6: your wiki and your Requests. It connects your wiki subtree and your morning Requests. Next, setup is complete."

**Proposals from their SOPs.** Their SOP Builder wrote the company's table and approval questions as proposals (`proposal: <answer>` in each SOP's `## Company layer`). At Step J3 each one becomes a Request to the owner, one per proposal, in their words.

`<state>` is their `registry_state:`; `<vault>` their vault.

### Step J1: Their wiki subtree

Their publishable layers become pages under the root the Chief made for them, in audience folders, every page closed to link sharing and handed to the Chief's account as its Lark owner (the wiki tool's company mode).

1. Read from `<state>`: `subtree_root`, `founder_open_id`, `registry_base.token`. `founder_open_id` absent means the ticket read could not see the Chief's account: run `<org> read-ticket --ticket <the file> --state <state>` again (it fills in only what is missing) and, if it still warns, send the Chief its line. ⛔ Never connect without it: pages would stay owned by the Lead, who could then reopen their sharing or delete them.
2. The space ID: `lark-cli wiki +node-get --node-token <the root's token, the last part of its link> --profile <p>` shows `space_id`. The base url is the root link's scheme and host (`https://<company>.larksuite.com`).
3. Follow the `breakthrough-wiki-sync` skill's "Connect" section from its first line, with the company-mode extras it names: `--profile <p>` and `--lark-bin <bin>` (their own, from `bootstrap-progress.md`), `--layout audience`, `--subtree-root <subtree_root>` (its link or its token; `init` reduces either to the token and refuses anything else), `--chief-id <founder_open_id>`, `--registry-base <registry_base.token>`, `--space-id` and `--base-url` from item 2, and their own name as `--owner-name`.
4. Audiences: a note without `audience:` is management only. Pages their department should read carry `audience: <their department>`; pages for everyone, `audience: Whole company`. Offer to list the notes in their publishable layers with no `audience:`, and set it only where they say, note by note. ⛔ Widening a page beyond management only is their call on their own pages; never set an audience they did not name.
5. Read back: `python3 <wikisync> verify "<vault>"` reads clean, and their acceptance in the browser (the Connect section's item 6) is seen.
6. **Pull their assignment**: `python3 "<payload>/skills/breakthrough-knowledge-map/scripts/knowledge_map.py" pull "<vault>" --state <state>`. It writes `99_Meta/knowledge-assignment.md` with their own Lark login: the topics the owner gave them on the knowledge map, where those pages live in their vault and who reads them. Their Session files and pushes by it, and refreshes it every morning (Step J2).

A Lead may sit on a Frontline seat, whose Lark licence caps how many documents it makes in a month: when their push stops on Lark code 131001 ("rpc fail"), that monthly cap is one likely cause, so the Chief checks that seat's licence in the Admin Console, and the push is run again later (it picks up where it stopped).

### Step J2: Their Requests, every morning

Change requests on their pages, hand-overs, problems, assigned to them, arrive in the company's Requests. Their command base reads them at the morning open (Session start, step 6a, marker `requests-read-rev: 1`), when it was scaffolded from this version's template; a vault they bring from before the company layer may not have it.

1. Look in their own command base skill (`99_Meta/Skills/<their command base>/SKILL.md`, or wherever setup installed it) for `<!-- requests-read-rev: 1 -->`. Present: say what it does in one line and go to item 3.
2. Absent (a command base made before the company layer): say what it adds, in one sentence ("each morning, your open Requests: who asked what, with a link; nothing is written into your vault"), and on their yes copy step 6a, from its line that opens with `   **6a.` through the caution line under its marker, from this payload's `templates/command-base-SKILL.template.md` into their skill, directly above the line that opens with `   **6b.` (or, in a command base with no 6b yet, directly above step 7), with `{{VAULT_PATH}}` and `{{YOUR_NAME}}` filled in as the rest of their skill has them. ⛔ Change nothing else in their skill.
3. **The proof**: `<org> requests --state <state> --mine` exits 0 (an empty list is fine). Exit 5 means the Operations Base did not read at Station 5: run `read-ticket` again as Step J1 item 1 says.
4. **The Session-open reads.** Look in the same skill for `<!-- session-open-rev: 1 -->` (step 6c: their assignment pulled each morning, their wiki pushed when due). Absent: say what it adds in one sentence, and on their yes copy step 6c the way go-organization Step O11 item 4 says. ⛔ Change nothing else in their skill.

### Step J3: When their work needs a table

They never build a table in the Data Hub. When their SOP needs a record kept in Lark, their Session may run the design sitting with `breakthrough-base-schema-design` (it designs, it does not build), and then files the build as a Request to the Chief:

`<org> request-raise --state <state> --kind "New table" --request "<what the table holds and which SOP needs it, in their words>" --assigned-to <founder_open_id from the state file>`

Each `proposal:` row in their SOPs' `## Company layer` goes the same way, one Request per row, in their words: a table's proposal (its Data Owner, how a Pipe fills it) with `--kind "New table"`, an approval's (who approves, who stands in, the hours) with `--kind "Approval change"`. Then the row reads `filed as a Request`.

The Chief's Session reads it at their next morning open and runs Station 6's build with them (the Table Registry, the stamp, approvals, the backup are theirs). Say this once at setup, in plain words; nothing is filed now unless they have a table to ask for.

### Step 7.9 J: Wiring check, joining

Read, do not repeat; one line each in the body of `bootstrap-progress.md` with the command's own last line:

- `<registry> check --state <state>` reads PASS. For a joiner it reads the registry and the Operations Base in full and says, without failing, what Lark keeps from their login: the Bases' sharing settings (the Chief's own check reads them) and the Data Hub until the Chief puts them in a role.
- `<org> requests --state <state> --mine` exits 0.
- `python3 <wikisync> verify "<vault>"` reads clean.

### Step 8 J: Close

Write `setup_station: 6`, then the close, in the shape and with the three disciplines of every station close.

> **You have joined `<company>`.**
> Your second brain is connected to the company: the registry and Requests read with your own login; your wiki subtree holds `<p>` pages in `<a>` audience folders, every one closed and owned by the company; the management group reads them, and you read theirs.
> Every morning your Session tells you what is waiting for you in Requests.
> A table your work needs is a Request to `<Chief's name>`, never a build of your own.
> Setup is complete. Open the wiki on your phone and find your subtree.

`<p>` and `<a>` come from `verify`, ⛔ never from memory.
