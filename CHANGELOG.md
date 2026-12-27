# Changelog

Newest first. Each heading is a release; the git tag of the same name points at it. To update: `npx skills update -g my-second-brain`. An update changes the skill files only, never your vault.

## v5.8.0 · 2026-12-27

### What changes for you

- **Weekly maintenance is now short by default.** The short pass is what fits in a week: the machine checkup, the Inbox, the memory file, one report and one yes from you. The full pass keeps every check there was before, distillation included, and Claude offers it when about a month has gone by without one. Say **"full maintenance"** whenever you want it. Every short pass ends by telling you when the full one last ran.
- **The checkup names projects missing from `Home.md`.** `Home.md` is your vault's only directory, and a project it does not name is a project nobody finds. The weekly checkup now lists them, and Claude proposes the missing lines. Nothing is written without your yes.
- **Changing a house rule now takes the old wording out.** When you change a rule of your vault, Claude looks for every place that still teaches the old one and replaces it. What the rule used to say is kept in the revision log only, so a later search does not bring back a rule you dropped.
- **A long playbook gets a "doing what, read which sections" table** at its folder's door, on your yes, so Claude reads the part the job needs instead of the whole thing.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`, then open a new session.
2. On a 2nd Brain that is already set up, say **"update my maintenance doorbell"** once, so the morning reminder knows the short and the full pass.

## v5.7.0 · 2026-12-27

### What changes for you

- **The weekly checkup now finds dead links.** Your vault's law promises that a link always leads somewhere, and until now nothing checked. The checkup resolves every `[[link]]` the way Obsidian does and lists each missing note once, with how many notes point at it, most-linked first. Links from archived notes are counted in one line and left alone. Every finding is a warning and a proposal: nothing is changed without your yes.
- **Your active decisions can be listed by lane.** A new script, `decisions.py`, prints the decisions that still stand, grouped by lane, newest first. It only prints: there is no index file to maintain. Weekly maintenance knows about it, and a vault set up from this version on carries a one-line reminder in its `CLAUDE.md`; on an older vault, ask Claude to run it by name.
- Both tools read your vault and write nothing to it, not even a cache.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Nothing else. The dead link list appears in your next weekly maintenance.

## v5.6.1 · 2026-12-26

### What changes for you

- **Station 3 installs one more skill on its own: Help** (`breakthrough-help`). When you are in the middle of something with the AI and cannot tell what is going on (it went quiet, red text scrolled past, it made something you did not ask for), type `/breakthrough-help`. It tells you which kind of stuck this is, shows you why, and walks you out one step at a time. If it cannot be fixed on the spot it writes a one-page help sheet you can show to a person; it never sends the sheet itself. It keeps its own repo, so someone without a 2nd Brain can install it too.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. On a 2nd Brain that is already set up, say **"install more skills"** to add Help, or install it by hand: `npx skills add -g breakthrough-edu/breakthrough-help -a claude-code codex -y`. Then open a new session.

## v5.6.0 · 2026-12-19

### What changes for you

- **The SOP Studio is now the SOP canvas.** Claude writes one page, `canvas.html`, in your SOP's working folder, and you open it by double-clicking. Nothing runs in the background, nothing is installed, and no server, port or address is involved, so it opens the same way on Mac and Windows.
- **You play on it, then hand it back.** Drag cards, edit words, draw hand-offs, and drag a card's teal dot to the system it lands in (hold Alt while dragging to mark a system it reads from). A new card goes where you drop it. Every delete can be undone, and only a row, stage or record that still holds something asks before it goes. When you want Claude to see your changes, press **Copy for Claude**, add a note if you like, and paste the block into your chat. Claude checks the block, applies your changes and tells you exactly what it took.
- **A copy is never merged behind your back.** If the board changed after you opened the page, Claude shows you the difference and asks before using any of it. A copy that was already taken is never applied twice.
- **Claude raises the findings in the conversation, one at a time.** They no longer appear on the page or on the filed map. The filed map keeps the Master Table and the machine counts.
- **Before steps can name the systems they read from**, and each step's lands-in and reads-from boxes sit in their own column under that step. A step with a Read first page shows it on the card with a 📖.
- **The chat box and the stand-in are gone from the page.** You talk to Claude in your chat, as everywhere else.
- **Fixed: Chinese text on Windows.** Card words in Chinese no longer crash the script's report on Windows, so a change is never written without telling you what it was.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. If an old SOP Studio tab is still open in your browser, close it. If you have an SOP draft in progress, ask Claude to carry on: it writes the new page for you, and boards drawn with v5.5 open unchanged.
3. Codex users only: the two SOP Studio hook entries in your Codex hooks file now do nothing, and you may delete them. They stay harmless until v5.7.

## v5.5.1 · 2026-12-06

### What changes for you

- **You can connect a step to a record by dragging again.** On the After board, a small dot in the record colour sits at the bottom of each step card. Drag it onto a record box and the step writes that record (the same as choosing "creates" in the side panel). Drag it onto an empty cell of a system row and the new record form opens with that row as its home: type the name, press Enter, and the record is made and connected to the step. v5.5.0 left this dot out, so the side panel was the only way.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Nothing else.

## v5.5.0 · 2026-12-06

### What changes for you

- **The SOP Studio has a new look and feel.** Frosted panels, colour washes, curved hand-off lines with arrowheads, a one-line top bar, and rows only as tall as what they hold. Steps in the same stage sit side by side, and the R, A, C and I labels sit in each person's own row (the doer's label sits on the card itself).
- **The board handles like a drawing tool.** Drag a row or stage heading to reorder it. Drag a column's edge to set its width (double-click the edge to reset it). Double-click a name to rename it in place. Undo and redo. Drag the blue dot of a card to an empty cell to add a linked step there.
- **Machines get rows of their own on the drawing.** Each Gate bot is drawn in its own row, and a Watcher's card sits in the row of the channel it watches. This is drawing only: the SOP tables still say who is responsible, exactly as before.
- **Two languages.** A 中文/EN switch on the page and on the filed map. The working page opens in English, the filed map opens in Chinese.
- **Records can be edited on the page.** Rename a record, change where it lives and how its data gets there, add a new one, and tick which steps create, change or read it. Removing a record that steps still use waits for you to confirm. The optional stand-in never touches records.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Nothing else. Maps filed earlier stay as they are; the next time you reopen and file an SOP, its map is drawn the new way.

## v5.4.1 · 2026-12-05

### What changes for you

- **The filed SOP map keeps its hand-offs as drawn.** When a step branches (one case goes to one person, the other case to someone else), the map filed at the end of the sitting now shows the same arrows you saw on the page. Before this fix, rebuilding the map from the note joined every step to the next row in order, so branches were lost and arrows appeared between steps that never hand to each other.
- **A process with no machines no longer squeezes the board.** With no Watcher or bot in the After, the board on the page and on the filed map now fills the window instead of shrinking to a thin strip.

### What you must do after updating

Nothing. A map filed with v5.4.0 is redrawn correctly the next time its SOP is reopened and filed again: the arrows are kept in the board file beside the map, which the fix now reads.

## v5.4.0 · 2026-12-05

### What changes for you

- **The SOP map is now a page you work on with Claude while the sitting runs: the SOP Studio.** From the moment today's process is mapped (beat 3), Claude starts a small page on your own computer (nothing is installed, nothing leaves the machine) and opens it in your browser. People are the rows, stages the columns, and below them a Systems band shows where each record lives. You drag cards, fix wording and type messages to Claude on the page; Claude changes the same board from the chat. The Before and After are two boards on one page with a toggle, and the Master Table is a second view of the same steps. At the finish the same page is filed beside the note as `flow.html`, read only, opening by double click with no network, with `board.json` beside it.
- **Claude hears the page while it waits.** On Claude Code the skill carries its own listening (a Stop hook declared by the skill, armed when you invoke it): after each turn it listens for up to 15 minutes and picks up what you send from the page. To type in the chat while it listens, press Esc first. When Claude is busy, the page says your message is saved and will be read when it finishes. On Codex CLI, Claude asks once before adding two entries to your Codex hooks file and tells you every step and how to remove them; on a no, it waits for the page in short rounds instead.
- **An optional stand-in.** A button on the page, off until you switch it on, lets a stand-in answer your page messages while no session listens. It may change wording and move a card within its row, nothing more: no locking, no finishing, no removal, no change to who does a step.
- **The After is checked as it is drawn.** A set of plain rules reads the After board and names what does not hold: a record with no home or two homes, a step that approves its own work, a staff member asked to approve, a hand-off that leads nowhere, one person carrying too much, software the skill knows nothing verified about. Each finding says why in one line, in your language. With a 2nd Brain, a chat (a WhatsApp or Lark group) is never where a record lives: it is where a record comes from, and the step that copies it into the Data Hub names the chat. A numbered paper book (carbon book, receipt book) still counts as a record's home. An owner who approves their own bot step is told so as a note, not stopped.
- **Who outranks whom, for the approval checks**: owner, then Super Admin and Lead at the same level, then Manager, then Staff. A Super Admin keeps the systems running; it gives no authority over a Lead.
- **WhatsApp is described plainly**: the ordinary app's terms limit it to personal use, so a business group belongs on WhatsApp Business.
- **Without a 2nd Brain the Studio carries no machine word at all**: no Data Hub row, no bots, no hands, only the real places your records live and the people who do the work.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Nothing else. SOPs you filed earlier keep their old map exactly as it is. The next time you change one, it opens as a new sitting on the Studio, and its old map is converted only when you say yes at the finish.

## v5.3.1 · 2026-12-03

### What changes for you

- **The Employee template no longer sends company rules into the private room.** Since v5.0.0 a rule everyone in the company follows (leave, claims, attendance, conduct, onboarding) is its own policy note in `01_Assets/Company-Policies/`, the room your team wiki mirrors. The comment in the Employee template still said `Employees/` "also absorbs people-rules", so a session that followed it filed the leave policy where the wiki never reads. The comment now says what the rest of the skill says: one person's own contract, pay and reviews stay on their note, the room is private, and a rule everyone follows is a policy note. The Health room's filing line, the Employees question about what a new joiner is handed, and two rows of the knowledge map's starter list now say the same.
- **wiki-sync can no longer connect a private room.** `add-root` used to look for the room's name anywhere in the publishable-layers law, and the law names the private rooms too ("stays home: ... `Employees/` ..."), so `Employees`, `Clients`, `Vendors`, `Company-Docs` and `02_Work` all passed; `init --roots` checked nothing at all. Both now read only the folders the law lists before its private list, refuse anything else (a private room, the whole `01_Assets/` floor, a look-alike folder outside a business wing, `.` or `..`), and write nothing when they refuse. An own brand's `<Name>-Brand-Assets/` folder, which `add-root` used to refuse, is now taken. A law that does not list its layers as backticked folders before a private-list sentence cannot be checked, so `init` and `add-root` refuse it and name the guardian as the way to reword it.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. If your 2nd Brain was set up on v5.0.0 to v5.3.0, open `99_Meta/Templates/Employee.md` in your vault and replace the two lines that begin "One person, one note, in 01_Assets/Employees/. That room also absorbs people-rules" with: "One person, one note, in 01_Assets/Employees/. Their own contract, pay and reviews stay on this note; the room is private and never mirrored. A rule everyone in the company follows (leave, claims, attendance, conduct, onboarding) is its own policy note in 01_Assets/Company-Policies/, not a new HR room; how you onboard someone is an SOP in 03_SOP/." An update never touches your vault, so this one is by hand. If a rule everyone follows was already filed in `01_Assets/Employees/`, move it to `01_Assets/Company-Policies/` with `type: policy`.
3. If you connected a team wiki, open `99_Meta/wiki-sync.md` and read its `roots:` line. Every entry should be one of the publishable layers your law names (`03_SOP/`, `04_Methodology/`, `01_Assets/IT-Systems/`, `01_Assets/Company-Policies/`, your own brand's assets). If a private room is there, tell Claude before the next push.

## v5.3.0 · 2026-12-02

### What changes for you

- **The scheduled backup can now tell that it runs an older copy, and take the new one on your word.** The backup that runs every hour never runs the skill's own files: it runs a copy made when the schedule was set up, and an update never touches that copy. `backup.py code-status` (read only) compares the copy with the skill file by file and says which differ, which are missing or extra, and which someone edited by hand. Saying **"apply the new version to my machines"** (「把新版套到我的机器上」) runs `apply-code`: it does nothing while a backup is running (say the words again when it is done), keeps the old copy in `code.previous/`, swaps in the new one, runs one backup as the proof, and checks again. A failed proof is reported, never undone on its own; `apply-code --rollback` puts the old copy back.
- **The copy of your registry state is checked too.** The scheduled backup takes your Operations Base (Requests, Sharing Sweeps) only from its own copy of the registry state. A schedule set up before your company went organization therefore has not been backing those two tables up, and nothing said so. `code-status` now names it, and applying refreshes it.
- **Every new install keeps a record** (`.installed.json`: when, and a fingerprint of each file), so a later check can tell your own edit from an older version. A backup installed before this release has no record; the check says so honestly and keeps the old copy either way.
- **A new step in the skill**, Mode routing 27, is a retrofit with its own check (`code-status`), so the update prompt lists the scheduled backup when it is behind. With `breakthrough-company-os` installed, the same words go on to its machines after the backup shows a good run.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. If this computer runs the scheduled backup (Station 6, or a Remote Port, Pipe or Watcher step set it up), open a new session and say "apply the new version to my machines". Claude checks first and changes nothing unless the backup is behind; your vault and your backups are not touched. Every backup set up before this release reads as behind once, because its copy of `backup.py` is older.

## v5.2.1 · 2026-12-02

### What changes for you

- **An old safety lock is now noticed and replaced.** The delete guard and the frontmatter guard run from copies in `~/.claude/hooks/`, which an update never touches, so a 2nd Brain set up on v4 kept running the v4 guards. Each guard now carries a version number (`rev=` on its `# MSB-GUARD:` line). Saying "add the safety lock" compares the copy on your machine with the one in the skill and, when yours is older or has no number, puts in a fresh copy and tests it again, without registering it a second time. The old frontmatter guard refuses SOP drafts and a machine's notepad, so on an older setup this is what lets Station 4 through.
- **The README tells the truth about older vaults.** It used to say the skill tells you which parts of an older vault differ and that capture stops; neither has been true since August. It now says the skill works on your vault as it is and asks before creating anything your vault does not have yet. Its table of things to say gains "install more skills", "install markitdown", "upgrade my lessons" and "upgrade my dispatch".

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. If you installed the safety lock before this release, say "add the safety lock": Claude compares the version on your machine and, on your yes, replaces the old copies.

## v5.2.0 · 2026-12-02

### What changes for you

- **Station 3 installs one more skill on its own: Ask** (`breakthrough-ask`). Give it a rough question, a whole topic with no purpose stated yet, and it asks one short round of follow-ups, researches the web and hands back a complete, sourced answer saved as a note. It keeps its own repo, so someone without a 2nd Brain can install it too.
- **A sourced research answer has a home in new vaults**: `02_Command-Base/Resources/Research/`, with `type: research` in the vault's law. Before this, a vault had no kind of resource that fit, so the first answer Ask saved stopped the session at the filing step.
- **"install more skills" can now be checked from the outside.** The step itself says how to tell whether each workshop skill is installed, so the update prompt lists a missing one (Ask, on most machines) as one you can add.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Optional: say "install more skills" to add Ask (and any other workshop skill you do not have yet).
3. Your vault's own law does not change on update. The first time you save an Ask answer in it, Claude stops at the filing step because no kind of resource fits; say "change the doctrine" and it adds `research` and the `Research/` shelf through `breakthrough-vault-guardian`.

## v5.1.0 · 2026-12-01

### What changes for you

- **Installs are for Claude Code and Codex only.** Every install line the skill gives you or runs now ends in `-a claude-code codex -y`, so the installer no longer scatters copies into every agent it knows and no longer prints a failure line for one that cannot take a global install. The flag goes after the repo name.
- **Station 3 installs eight more skills on its own**: Brand Strategy, LLM Council, Meeting Scribe, Evaluator Agent, Grill Me, Database to Dashboard, Meta performance and Content Engine. Each starts when you ask for its job. On a 2nd Brain set up before this release, say "install more skills" to add the ones you do not have.
- **Station 3 also installs a document converter**, Microsoft's `markitdown`, in its own folder outside your vault (`~/.my-second-brain/markitdown/`, about 340 MB). From then on a PDF, Word, PowerPoint or Excel file you bring in becomes notes. On an older 2nd Brain, Claude checks for it the first time you bring such a file and offers it once; "install markitdown" also adds it.
- **Work you send to another session gets its home first.** Starting a session for a piece of work, writing a handoff or opening a chip now adds a task to the project it belongs to, proposes a small project when it has none (one yes covers every session in the batch), or, for a one-shot job, writes one line in the day's captures. A session you opened yourself is asked once at its closeout whether to hang it on a project, open one, or call it finished.
- **Heavy files stay where they live.** Words move in, weight stays out: documents worth reading become notes, while photos, video, design files, decks and recordings stay in the storage that holds them, and your vault keeps one pointer to their folder (never to a single file). New vaults get this as their law; capture asks where each room's real files live and offers a short sitting that maps them; the migrator asks you once, at its freeze, and gains a fifth ledger result, `pointed`.
- **An unused reference file is removed**: `references/operating-the-second-brain-student-guide.md`. Nothing in the skill read it.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Optional, each on your word: "install more skills" adds the workshop's eight; "install markitdown" adds the converter (or wait, and Claude offers it the first time you bring a document); "upgrade my dispatch" adds the row to your command base that gives sessions you start from it their project first.
3. Your vault's own law keeps whatever it says about non-markdown files. To adopt "heavy files stay where they live" there too, say "change the doctrine" and Claude carries it through `breakthrough-vault-guardian`.

## v5.0.1 · 2026-12-01

### What changes for you

- **Swapping an older SOP Builder or Base Schema Design for this version now sticks.** When "install the missing skills" finds an older standalone copy of `breakthrough-sop-builder` or `breakthrough-base-schema-design`, Claude now tells you first which other agents (Codex, for one) lose a copy the skills tool installed, and can give them this version instead; the copy is still removed whole, because removing it for Claude Code alone does not hold: the next `npx skills update` that finds a newer standalone version points Claude Code back at the old copy. A copy you placed yourself is now moved out to `~/.claude/skills-before-v5/` instead of being renamed in place, because a renamed folder inside `~/.claude/skills/` is still loaded as a skill.

### What you must do after updating

Nothing, unless a folder ending in `.before-v5` sits in `~/.claude/skills/` from swapping with v5.0.0. Move it to `~/.claude/skills-before-v5/` (Claude does it on your word), so the old copy stops loading beside the new one.

## v5.0.0 · 2026-11-27

### What changes for you

- **Setup now has a second half.** After the first three stations (your vault, your dashboard, the rest) you can stop and use your 2nd Brain for as long as you like, exactly as before. When you are ready, three more stations take you from one brain to a company system:
  - **Station 4, your first SOP.** One process your company repeats, written as an SOP with a swimlane map, a Before (how it runs today) and an After (the way you decide it should run), and two counts you can see: how many knowledge pages it reads and how many are still missing.
  - **Station 5, your company's Lark.** Claude logs you in to your company's Lark with `lark-cli`, then builds two Bases there, the registry (what tables exist and who approves what) and the Data Hub (your company's records), with link sharing closed on both and read back.
  - **Station 6, your Data Hub tables.** A guided interview designs the tables your SOP needs, and a fresh session builds them from the plan it leaves.
- **Station 3 closes differently.** It asks four short questions for your Business Profile, offers once to give your AI a persona (Create-My-Jarvis), says what is left and about how many sessions it takes, and opens the next session in your vault for you (or gives you the one command, in a terminal).
- **Two paths: the Chief and the Lead.** Setup asks whether you are the Chief, building your company's system, or a Lead joining one, and speaks to you as "you" in every language. In the company layer each person is the Chief, a Lead, a Manager or Staff. A table's Data Owner and approver Duties go to the Chief, a Lead or a Manager, never to Staff, because those Duties see and change every record.
- **Three skills now come with this one.** `breakthrough-sop-builder` (Station 4), `breakthrough-base-schema-design` (Station 6) and `breakthrough-knowledge-map` ship inside `my-second-brain` and install with it. The knowledge map is a sitting with the Chief, once a second person works in the system: who keeps which part of the company's shared knowledge, one row per topic in the registry, and each Lead's 2nd Brain told what is theirs. The SOP Builder and Base Schema Design are still published on their own for people without a vault.
- **One Lark login.** Station 5 logs you in once, with every permission the system needs, your Remote Port's included. When npm's global folder belongs to the system, setup gives npm a folder of your own instead of asking for an administrator password. The Lark calendar path at Station 3 now makes the same Lark profile Station 5 uses, and the morning read names that profile.
- **A laptop beside the desktop.** Every machine needs a desktop Mac that stays on. On a laptop, setup asks where your vault lives: on the desktop, reached from the laptop, or one copy on each through Obsidian Sync with the desktop as home (`references/second-computer.md`). With a synced vault, Stations 5 and 6 and adding a machine are done on the desktop, and only one computer pushes the wiki.
- **Nothing extra to install for your vault's law.** PyYAML now ships inside the skill, so the frontmatter guard reads the law on a Python with nothing added. The guard also lets a machine's notepad and the SOP Builder's working drafts land.
- **A nightly backup of your company's records.** `scripts/backup/` copies every Data Hub table you mark as the place a record is born, with its attachment files, to a folder you choose, and checks that each copy reads back. In a company it also keeps the Requests and the sharing sweeps.
- **Diagnose and restore.** Say "diagnose" to check, read only, that the safety rules still hold after you changed things. Say "restore" to get lost Lark data back: Lark's own history first, the backup only when Lark cannot help, and only on your yes.
- **Going organization.** When the company grows past you, a new guide (`references/go-organization.md`) adds the company layer: an Operations Base for requests and machine health, a Staff Roster, staff roles on the Data Hub (Lark Pro), external sharing turned off and proved, a weekly sharing sweep you run yourself, the knowledge map, and a join path for each Lead (`references/join-a-company.md`). When someone leaves, `references/re-home.md` hands their pages to a successor.
- **Company policies get their own room.** `01_Assets/Company-Policies/` is a fifth layer the wiki publishes, beside SOPs, methodology, IT systems and your own brands' assets.
- **Machines you can add.** Guides to register a Pipe, a Watcher, a Remote Port and a Gate bot, each with its own Lark app and only the access it needs. They pair with `breakthrough-company-os`, the company computer, which runs them.
- **The wiki sync, for a company.** `breakthrough-wiki-sync` publishes your knowledge pages to your company's Lark wiki by audience, closes link sharing on every page it makes and reads it back, and can hand page ownership to the Chief. Besides every closeout, it now pushes when a Session opens and the last good push is more than 20 hours old. An SOP page is now titled with its file name and its goal line, for example `Order-to-Payment · Order to payment`.
- **Tables read the same in every Lark language.** Every table the product makes gets its view named Grid, read back.
- **The Machinery Roster** now covers the whole company, names the Chief in its headings, and is reprinted whole each time.
- **Install more skills.** Say "install more skills" to see the workshop's other tools: a usual pick you can take as one yes, and a few more offered only when they fit your business.

### What you must do after updating

1. Run `npx skills update -g my-second-brain`.
2. Ask Claude to **"install the missing skills"**. The update brings `breakthrough-sop-builder`, `breakthrough-base-schema-design` and `breakthrough-knowledge-map` into the skill's folder, but only this step makes Claude Code see them. If you installed the SOP Builder or Base Schema Design on their own before, Claude says so and, on your yes, puts this version in place of the old one, which Stations 4 and 6 would otherwise run.
3. Nothing else is needed until you want the second half. When you say "continue setup" or "Station 4" on a vault built before this release, Claude first offers to add three small blocks your vault does not have yet (a rule in `CLAUDE.md` that money, outward actions and writes into another system wait for your yes, and two lines in your command base: reading the registry each morning, and the backup at the end of the day). Say yes once and setup goes on.
4. Machines run on the company side, `breakthrough-company-os`, installed when a machine guide first asks for it. From then on, update both together: `my-second-brain` first, then `breakthrough-company-os`.

### Registry schema: 1 (unchanged)

This is the first release with a registry, and it is built at schema 1. Every machine reads the number from the registry's Schema version cell and refuses to start when it differs from its own copy, so `my-second-brain` and `breakthrough-company-os` must agree. From here on, any change to a column bumps the number, and this section says so.
