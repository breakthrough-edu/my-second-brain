# Setup Mode: from bare machine to wired second brain

Setup runs as **six stations in two halves**. **The first half is three stations, in order**: the foundation, the dashboard, the rest. It ends with a second brain the owner can use, and `setup_complete:` flips to `true` at its last close, exactly as before. **The second half is three more, in order**: the first SOP, connecting Lark, the tables (Stations 4, 5 and 6). It opens only when the owner says "continue setup" after Station 3, on whatever day that is. Each station ends with a close that puts something on the machine in front of the owner, and asks one question: continue now? Keep momentum; no lectures between steps. Record every step's state in `99_Meta/bootstrap-progress.md` as you go (create it first inside the vault once the vault location exists), so an interrupted setup resumes cleanly: on entry, if `bootstrap-progress.md` exists with `setup_complete: false`, resume from the first unchecked step instead of restarting. ⛔ **Only a `- [ ]` line in that file's body is a step.** Its body also carries the wiring check's results, one line per check, and those are findings rather than work left to do. Between stations that first unchecked line is simply the next station's first step, so "continue setup" needs no special handling: it is a resume. ⚠️ **Whether this mode is entered at all is the router's call and not this file's** (`SKILL.md` rule 2): between stations, setup opens only when the owner asks for it.

**A note for whoever edits this file, not for the owner.** Many owners install at the same time, and the failure mode is not total time (the stations save almost none of it) but a straight line with no visible end, where any one stuck machine stops everyone waiting on it. Three stations turn the line into three legs, each ending with something on the machine the owner can look at. ⭐ **The stations are mandatory and sequential**: Station 1, then 2, then 3, with no option to stop and start using the vault in between. The end of a station is a breather, not a parking spot. ⛔ **Do not renumber any step.** Stations are a grouping layer above the steps and the step labels ride along unchanged, because files all over this product point at them by label. ⛔ **Nothing in this product ever says "run the rest at home"**, or "later", or any equivalent. ⚠️ **Total time is not shorter.** What is shorter is each leg, and the one real saving is the Obsidian download overlapping the scaffold. ⭐ The one thing that would make setup materially faster is the scaffold burst itself, and behaviour rule 8 forbids handing it to a subagent, so that is a separate piece of work rather than something to try here.

**The second half, for the same editor.** After Station 3 the owner **may** stop and use the brain (capture, Create-My-Jarvis, the slow growth of their own way of running things) for as long as they like; that is the one parking spot this product has, and it is deliberate: Station 4's SOP points at real knowledge pages, and an empty brain has none to point at. The guards are already installed by then, so stopping there is safe. ⭐ Inside the second half the stations are again sequential, the owner may stop after Station 4, and Stations 5 and 6 belong together (two empty Bases standing alone do nothing for anyone), though Station 5's close still asks its one question like every close. ⛔ **The product never raises the second half on its own**: no close, doorbell or brief recommends it, schedules it or reminds about it. The map at Step 1 names the three layers once, as what the whole system is, and Station 3's close says once what is left (Stations 4 to 6 and going organization, a few words each, and roughly how many sessions); that is the whole of it. ⛔ `setup_complete:` still flips at Station 3 and nowhere else, because every reader in this product tests it; the second half moves `setup_station:` from 3 to 6.

**Entering the second half on an older vault.** Before Station 4, 5 or 6 does anything, run `SKILL.md` rule 13: a vault built before the second half existed lacks three marked blocks (the three-kinds rule in `CLAUDE.md`, the morning Table Registry read and the end-of-day backup in the command base). Rule 13 says them back together and adds them on one yes. A no does not stop the station.

**Resuming after an update.** An update can add a step to a station that has not closed yet, and a vault scaffolded before it has no `- [ ]` line for that step, so a plain resume would walk past it. So on every resume, before anything else, compare the body with the `### Step` headings of every station whose close has not run (read `setup_station:`), and add a `- [ ]` line for each heading that has none, in heading order: directly above the line of the next heading that already has one, so a step added inside Station 3 runs before Station 3's close (at the end of the step lines only when no later heading has a line). ⛔ Never tick, reword or reorder a line that is already there.

**Resuming inside the second half.** Its steps are `### Step` headings like the first half's, so a vault built from this version already has one `- [ ]` line for each of them. ⚠️ **A vault built before Station 4 existed has none**, and its first unticked line would then be nothing at all. So on entering Station 4, Station 5 or Station 6, first compare the body with the `### Step` headings under `## Station 4` and `## Station 5` here (and under Station 6's own file once it exists, see `## Station 6`), and append a `- [ ]` line for each heading that has no line yet, in heading order, below the existing step lines. Then resume from the first unticked line as always. ⛔ Never tick, reword or reorder a line that is already there.

**Opening a new session, everywhere this product sends the owner to one** (the end of Station 3, the build sitting at Station 6's Step 11.5, and any other place that says "a new session" or "a fresh session"). Its working folder is the vault, and the owner is told the words to say in it. Then one of two ways, by where this session runs:

- **In the Claude desktop app**: offer to open it for them, with the vault as its folder and those words as its first message. On a yes, open it with the app's own tool for starting a session, and say in one line that it is there in the sidebar.
- **In a terminal**: give the one command, `cd "<vault path>" && claude`, and the words to say once it opens.

⛔ Never more than these two: no list of other ways, no screenshots of menus.

**A step done in the Lark developer console** (pasting scopes with **Batch import**, exporting an app's scopes, publishing a version, and the like): when Claude in Chrome is available in this session, offer to do that step in the browser for them, and do it on a yes, reading the page back before saying it is done. Otherwise give the written steps as they stand. ⛔ The App Secret is never typed or read by this session, in the browser or anywhere else.

## Station 1: The foundation

Opening line: "Layer 1, Station 1: the foundation. It makes your vault and your own command base. Next, Station 2, your dashboard."

Ends with the vault on disk, the owner's own command base installed on this machine, and their first project inside it.

### Step 1: Confirm, with the map

**First the map, in a few lines, so the owner knows what they are installing.** The whole system is three layers, and this setup builds them in order:

- **Layer 1, your second brain** (Stations 1 to 3): your vault, your dashboard, its guards. No Lark.
- **Layer 2, your business on Lark, used by you alone** (Stations 4 to 6): your first SOP, your company's Lark connected, the tables that SOP needs.
- **Layer 3, the company OS**: your people join (going organization), the machines, the company computer.

Under the map, one line: "The machines, and your Remote Port (it lets you command your own Claude from Lark on your phone), need an always-on desktop: a desktop Mac that stays on." In Chinese text, keep **always-on desktop** and **Remote Port** in English, and say what the Remote Port does in the same phrase, never its name alone.

**Then the two doors, one question:** "Are you the Chief, building your company's system, or a Lead joining a company that already runs it?"

- **The Chief's door**: the map above, as it is.
- **The joining door**: say their path instead, and only theirs: Layer 1 as anyone (Stations 1 to 3); Layer 2 is your own first SOP (Station 4), then Station 5 joins you to the company instead of building anything, then your wiki and your Requests (in place of Station 6). Tell them now, in one line: "Station 5 needs two things from your company's Chief: a join ticket and the App ID of the Lark app the Chief makes for you." Nothing else changes in Layer 1.

Record `setup_door: owner` or `setup_door: joiner` in `bootstrap-progress.md` when it is written at Step 5 (a vault built before the doors has none, and none reads as `owner`).

Then one opening question (keep it to a line): confirm they want to set up their second brain here and now.

**Every station opens with one line**: which layer and station, what it makes, what comes next (each station's own line is at its heading). A line, not a paragraph.

### Step 3: Vault location

**Only when this Mac has a battery** (`pmset -g batt` lists an `InternalBattery`), ask first, in one sentence: "This is a laptop, and the machines need a desktop Mac that stays on: should your vault live on that desktop, one copy on each through Obsidian Sync, or only here for now?"

- **On the desktop**: stop here, recording nothing; setup runs on the desktop, at its screen or through a door in [../references/second-computer.md](../references/second-computer.md).
- **One copy on each** (`synced`): carry on here; Stations 5 and 6 are done on the desktop, by that file's rules.
- **Only here for now** (`this-laptop`): carry on.

A Mac without a battery is not asked: it is `this-desktop`. Record `vault_home:` in `bootstrap-progress.md` when it is written at Step 5 (a vault built before this has none, and none reads as the vault living on this computer).

Then ask: existing Obsidian vault, or new one?

- **New:** propose `~/Documents/<Name>-Second-Brain/` (their name or business name, English, hyphenated; if the business name has not come up yet, ask it here and reuse the answer in step 4). They can pick any path. `mkdir -p` it.
- **Existing vault:** get the path. The scaffold is idempotent (`mkdir -p`, never overwrite an existing file), so a vault with PARA folders already in place is fine; we add what is missing.
- **Existing vault with a structure of its own** (signature: a PARA layout, `06_MOCs/`, an existing command base, anything the owner clearly built and uses): do NOT migrate, rename, or rebuild what they have. What works keeps working. Add only what is missing and clearly ours: the business wing (`04_<Business>-Business-Wing/`), `99_Meta` doctrine plus state files, and `02_Command-Base/` if nothing plays that role yet. Tell them plainly what you are adding and what you are leaving untouched, and be honest about the one real consequence: the doctrine describes a personal wing at `03_Personal-Wing/` that their vault does not have, so on their side the doctrine governs the business wing and the shared layers, and their own personal structure stands. ⛔ Never quietly restructure someone's existing personal folders to match the law; propose it as its own piece of work, another day, or leave it alone. ⭐ **That piece of work now has a tool**, `breakthrough-vault-migrator`, which ships beside this skill and installs in step 6.6: it carries an existing structure into the law's structure in batches, over as many short sittings as it takes, rewriting the links as it goes. ⛔ It is still not a thing that happens tonight and it is still not a thing that happens without the owner asking: name it here as what they can say when they want it, then finish setup.

### Step 4: Name and business (the only interview before Station 3's close)

Two quick things, one message each or one compact message, their call:

1. **What to call them.** One line: "And what should I call you?" ⛔ **Ask it, never infer it.** This answer becomes `{{YOUR_NAME}}`, which the generated command-base skill uses throughout and the vault's `CLAUDE.md` puts at the top, so an install that skips the question either invents a name for the owner or addresses them by their business name forever. The vault folder from step 3 is not this answer: it may well be the business's name, and it is a folder name either way.
2. Business name (and its folder-safe English form, e.g. `Aroma Coffee & Co.` -> `Aroma-Coffee`; propose, they confirm). Derive the domain tag from it (`{{BUSINESS_TAG}}`, kebab-case) and confirm that too, in the same breath.

⛔ **Do not ask about the personal wing.** It and its six life rooms are always created; the doctrine states its contents flatly, so a vault missing them does not match its own law.

⛔ **Two questions, and there is no third.** The preset toggles this step used to carry (physical outlets, machines or equipment) are gone, and `Outlets/` and `Equipment/` are not scaffolded at setup at all. They are born the day capture meets them, through the missing-room ladder capture mode already carries (its level ②, where a room that exists only when the business makes it real is proposed and opened rather than invented). ⭐ The reason, briefly, because putting them back will be tempting: two yes/no questions asked before anything has been moved in were two questions setup did not need, and a room costs nothing to open later. ⛔ **Do not add a toggle back.**

### Step 2: Obsidian (viewing deck)

⭐ **Kick the install off and carry on; do not wait for it.** This step starts a download and then leaves, so the download runs while the scaffold does.

Check if Obsidian is installed. If the user simply says it is already installed, take their word and skip the checks:

- macOS: `[ -d "/Applications/Obsidian.app" ]` (also try `~/Applications`)
- Windows: `winget list Obsidian.Obsidian` or check `%LOCALAPPDATA%\Programs\Obsidian`
- Linux: `which obsidian`, flatpak list, or ask

If missing, offer to install it now (recommended; every step of setup works without it, but reading and browsing the vault live there). On a yes, start it in the background and move straight on:

- macOS with Homebrew: start `brew install --cask obsidian` in the background.
- macOS without Homebrew: start the official DMG download from `https://obsidian.md/download` with curl in the background, and when it lands mount it with `hdiutil attach`, copy the .app to `/Applications`, detach. If any step fails, give the download link and move on; do not stall setup.
- Windows: start `winget install Obsidian.Obsidian` in the background.
- Linux: point to the AppImage / flatpak on `https://obsidian.md/download`
- Any failure: link `https://obsidian.md/download` once and continue setup. Nothing downstream hard-depends on it; the come-back before Step 7.9 A looks once more, and Step 8 A carries the link if the app is still not there.

**Then go straight to Step 5.** The download overlaps the scaffold, and that overlap is the one real time saving the stations have. ⛔ **Come back exactly once, before Step 7.9 A**, and confirm the app is present with the detection commands above. If it is not there, give the download link once and carry on: Step 8 A then names the vault path and the link in the slot where it would have said "open Obsidian", in one sentence, without apology.

Nothing about the dashboard depends on Obsidian: it is a generated HTML file that opens in a browser (step 6.95). Obsidian is the reading and graph surface, nothing more.

⛔ **This is the only step that touches Obsidian, and it touches it once.** Setup does not register the vault with Obsidian, does not launch the app, does not bring it to the front, does not open a graph view, and does not teach a keystroke. ⛔ **And it installs no plugin, community or otherwise:** the official URI scheme has no action for the graph, and no third-party plugin gets installed for one keystroke on one night. The close says where the vault is, once (step 8 A); opening it is the owner's. ⚠️ **This paragraph exists because all of that used to be here and was cut on purpose**, so a session reading these steps does not helpfully put it back. ⚠️ **Amended once, and the amendment is written into this paragraph rather than made silently, precisely because the ⚠️ above tells a later session to cut anything that looks like Obsidian handling.** Since that amendment the Station 1 close asks the owner to open the vault in Obsidian now, as that station's breather, because a station needs something visible at its end, and a folder in Finder is a list while a vault in Obsidian is a picture. Everything the earlier cut removed stays removed: the product still does not register the vault, does not launch the app, does not front it, does not open a graph view, does not install a plugin, and does not teach a keystroke. The one sentence that changed is the close's, from "whenever they like" to "open it and look now". ⛔ Do not cut that sentence back, and ⛔ do not grow it into the product driving the app.

### Step 5: The scaffold burst

⛔ **This session builds it. Do not hand this step to a subagent** (behaviour rule 8). The burst copies three long files whole, and a copy made under context pressure comes back as a summary; a session that made that copy itself can at least see what it did, while a session reading a report cannot. ⛔ The same holds for every other step here, and step 6.8 says why it matters most there.

Execute [../references/scaffold-spec.md](../references/scaffold-spec.md) in one go: all folders, every door file (`_<Name>-Guide.md` per room, lane, brand subfolder and wing, plus `_SOP-Menu.md`; ⛔ no playbook folders and therefore no playbook doors, which are born at runtime), `Home.md` as the vault's full directory, `Business-Profile` at the wing root (empty schema), doctrine (from [../templates/structure-doctrine.template.md](../templates/structure-doctrine.template.md)), tagging vocabulary (from [../templates/tagging-vocabulary.template.md](../templates/tagging-vocabulary.template.md)), note templates (from [../templates/note-templates.md](../templates/note-templates.md)), the pre-seeded brand rooms (`Brand-Strategy/` with seven pillar stubs + `Target-Audience/` with the Journey stub, per the spec), and the state files, including working memory `99_Meta/memory.md` (from [../templates/memory.template.md](../templates/memory.template.md); this is what the command-base skill reads and appends every session, so it exists from day one).

Two layers ship deliberately bare and it is worth not "fixing" them mid-burst: `03_SOP/` holds nothing but its menu, and `04_Methodology/` holds two empty folders and zero `.md` files, doors included.

Report one line: "Scaffolded N folders, M files. Home lists all of it." ⚠️ **The wiring check does not run here.** It is step 7.9 A, at the end of this station, because several of its checks test things that do not exist yet at this point (the vault `CLAUDE.md`, the starter project). ⛔ **Never write a count of those checks, here or anywhere**, for the reason step 6.8 gives about the guard set; and ⛔ never report a partial run of them as a score, because a "most of them pass so far" carried forward is how a real install arrived at a total nobody had measured.

### Step 5.5: Vault CLAUDE.md (the always-on context layer)

Skills wake on trigger words; `CLAUDE.md` at the vault root loads into EVERY Claude Code session started there, unconditionally. Without it, a session opened tomorrow with a casual first message has no idea this is a structured vault, and the constitution is just a file lying in `99_Meta`. This step is what makes the rules self-announcing.

- **No `CLAUDE.md` at the vault root** (the normal case): write one from [../templates/CLAUDE.template.md](../templates/CLAUDE.template.md), replacing `{{YOUR_NAME}}`, `{{BUSINESS}}`, `{{BUSINESS_NAME}}`, `{{SLUG}}`, `{{DATE}}`. Write once; later sessions never rewrite it silently (it evolves only through propose-and-approve during maintenance).
- **`CLAUDE.md` already exists** (existing-vault users): **never overwrite and never edit what is there.** Show the user a ready-to-append `## My Second Brain` section (the template's content demoted one heading level, minus the top title) and ask one question: append it for them, or leave it for them to place manually? Append only on an explicit yes.

Record the outcome in `bootstrap-progress.md` (`claude_md: written | appended | left-to-user`).

### Step 6: Generate their command-base skill

From [../templates/command-base-SKILL.template.md](../templates/command-base-SKILL.template.md), replace `{{YOUR_NAME}}`, `{{SLUG}}` (their name or business, kebab-case), `{{VAULT_PATH}}`, `{{BUSINESS}}` (folder name), `{{BUSINESS_NAME}}`, `{{BUSINESS_TAG}}`, `{{COMPANION_SOUL_NAME}}` (`<slug>-companion-soul`; the skill handles its absence until Create-My-Jarvis runs). Zero interview; every value already exists from steps 1 to 4.

Write it to `<vault>/99_Meta/Skills/<slug>-command-base/SKILL.md`, then install:

- macOS / Linux: `ln -s "<vault>/99_Meta/Skills/<slug>-command-base" ~/.claude/skills/<slug>-command-base` (create `~/.claude/skills/` if missing; if a same-named entry exists, ask before touching it). Symlink means editing the vault copy edits the live skill.
- **Windows, default: copy the folder**, and tell them the canonical copy is the vault one. ⛔ A copy means **every later edit to the vault copy leaves the live skill untouched until it is copied over again**, which is why the flag below exists and why the retrofit path in `SKILL.md` reads the installed file back instead of trusting that its edit landed. Staleness on this path is handled; do not reach for a link to solve it.
- **A junction is available if the owner asks for live editing, but say the trade out loud first.** Step 6.8 installs a delete guard, and **that guard is macOS only**. The single accident it exists to stop is a `rm -r` aimed at `~/.claude/skills/` that **follows the link into the vault and destroys the real content behind it**. A copy cannot be followed, so a Windows copy install is the one shape that is safe from this by construction. A junction gives up that safety on the one platform where nothing is watching. ⛔ Do not present the junction as the recommended path, and do not install one without saying this in plain words.
  - Mechanically: `mklink /D` (a directory symlink) needs elevation or Developer Mode; `mklink /J` makes a **junction**, which does not, and on a local disk one folder ends up with two paths. From `cmd.exe`, link first then target: `mklink /J "%USERPROFILE%\.claude\skills\<slug>-command-base" "<vault>\99_Meta\Skills\<slug>-command-base"` (create `%USERPROFILE%\.claude\skills\` first; if a same-named entry exists, ask before touching it). From PowerShell, either `cmd /c mklink /J ...` or `New-Item -ItemType Junction -Path <link> -Target <vault-path>`. **Verify before believing it:** write a marker line into the vault copy, read it back through the `~/.claude/skills/...` path, then remove the marker. If the read-back does not show it, the junction did not take; stay on the copy.
  - **Two known ways a junction will not work.** Junctions are **local volumes only**, so a vault on a mapped network drive or a UNC path (`\\server\share\...`) cannot be junctioned. And a vault living inside a **OneDrive / Dropbox / Google Drive sync folder** can put the sync client and the junction at odds: some clients refuse to traverse it, some follow it and upload a second copy of everything behind it.
- ⚠️ **The junction branch is best-effort.** Run the verify step rather than assuming the junction took, never `rm -rf` through a junction, and stay on the copy without drama when anything is unclear.

**Record which one happened.** Set `command_base_install: symlink | junction | copy` in `bootstrap-progress.md`. This is not bookkeeping: it tells a later session whether editing the vault copy is enough or whether a re-copy has to follow. It is a hint, not proof (the owner may have re-installed by hand since), which is why `SKILL.md`'s retrofit path reads the installed file back instead of trusting the flag. Leaving the flag out costs that session its starting guess.

One line on what they just got: "From now on, in any session, say 'morning' or 'log a decision' and this skill runs your day on top of the vault" (from the next session on).

⚠️ **That parenthetical is a measurement, not a hedge.** A skill linked into `~/.claude/skills/` while a session is running is not loaded by that session: when this was measured, the Skill tool answered "Unknown skill" to a skill created mid-session, and the harness listed it only a few turns later, on no schedule anyone can rely on. ⛔ **This session must not act out the skill it just wrote.** A "morning" typed now would get an improvisation that reads exactly like the real thing, which is how an owner learns a behaviour their installed skill may not have. It is also why no station's breather asks the owner to type "morning".

### Step 6.6: Install the companion skills that ride in this payload

⛔ **Read the set off the payload, never off this list:** `ls <payload>/skills/` is the registry, and the descriptions below are here so the owner can be told what each one is, not so the count can be quoted. They are **not** generated and **not** personalised: there is nothing to interview, nothing to fill in, and no `bootstrap-progress` question to ask first.

- **`breakthrough-project-consultant`** thinks a project through with the owner before they build it, and proposes the smallest set of working files that project earns (usually a bare brief and nothing else). It is never on the critical path: a project is born legally without it.
- **`breakthrough-session-report`** closes out a working session: it lands the Lesson the session earned, catches decisions that were made but never written, moves what a finished task left into the asset room that should hold it, and offers what is reusable. ⛔ It matters that this one ships: the vault's whole capture of judgment now happens at closeout, so shipping the law without this skill would leave `04_Methodology/` with a family, a template, an address and no writer.
- **`breakthrough-method-builder`** writes one Method when a piece of WORK closes: how the owner did that kind of thing, in their words, and writes a playbook whenever the owner asks, which needs no methods first: the owner can dictate one on day one. ⛔ It matters that this one ships for two reasons. It is the other half of the closeout pair, and the two never run at the same moment (one closes a session, one closes a job): the closeout offers a method and, on the owner's yes, calls this skill once the closeout itself is done. And it is the **only writer of a playbook folder's door**, which doctrine §9.1 makes mandatory from the day such a folder exists: ship the law without this skill and the first method written creates a folder that is out of shape the moment it is made.
- **`breakthrough-vault-guardian`** carries one change to the owner's own law through every file that change touches: section 8, the template it teaches from, the tag vocabulary, `Home.md`, the doors, `CLAUDE.md`. ⛔ It matters that this one ships for a different reason than the three above, and the reason is on paper in the vault it just built: §8 names this skill as the recommended route for an amendment. Ship the law without it and the owner's own constitution points at something that is not on their machine. ⚠️ **The by-hand test below does not decide this one**, because amending by hand is explicitly legal (§8 says so in the same sentence); what decides it is that the law names the tool.
- **`breakthrough-vault-migrator`** moves an existing body of files into the vault without breaking the relationships between the documents: it freezes what is being moved so the boundary stops shifting, has the owner rule on a mapping before anything moves, then moves it in batches and rewrites the links as it goes, resuming from its own tracker across as many sittings as it takes. It is what step 3's "another day" now points at, for the owner who arrives with an old vault, an export, or years of files. ⚠️ **This one is here for a mechanical reason rather than a doctrinal one, and the note at the end of this step spells it out:** migrating by hand is perfectly legal and no rule names this skill, so the by-hand test alone would leave it out. It ships by design, it therefore lives in `skills/`, and everything in `skills/` is installed by this step.
- **`breakthrough-sop-builder`** writes one SOP in its own sitting and is what Station 4 runs: the Before (today) and the After (the decided new way), the Data flow and Records tables on the After, the map with its Before and After boards and its Master Table, the Machinery Roster. ⚠️ **It sits here by design, not by the by-hand test** (the test below would leave it in 6.7, since hand-writing an SOP is legal): from v5.0 its source rides the payload, so it is under `skills/` and this step installs it. Nothing is offered tonight; Station 4 is where it is used.
- **`breakthrough-base-schema-design`** designs the company's Data Hub tables in one guided interview and leaves a Plan Sheet that a fresh session builds from. It is what Station 6 runs, and it comes in carrying the first SOP's Records table. ⚠️ **It sits here by design, the same way the SOP Builder does**: the entry that reads an SOP's Records must move in the same commit as the SOP format it reads, so its source rides this payload under `skills/` and this step installs it. Nothing is offered tonight; Station 6 is where it is used.
- **`breakthrough-wiki-sync`** mirrors the publishable layers of the vault (doctrine §4, the publishable-layers law: SOPs, methodology, IT systems, company policies, the own brands' assets) into a team wiki, one way and read-only for the team, pushed at a session's closeout, or when a Session opens and the last good push is due, and never by a background process. ⭐ **It is installed here and it stays asleep:** nothing is offered tonight, no key is written, and nothing runs until the owner says "connect my company wiki" in some later session, usually once the layers hold something a team could read. It passes the by-hand test the same way the guardian does: the publishable-layers law names it as the one way a vault gets mirrored, so an owner without it holds a law that points at something not on their machine.

**Install every folder under `<payload>/skills/` as its own entry, and link rather than copy wherever the platform allows.** Resolve the running skill's folder (via a global `npx skills add -g` install it is `~/.claude/skills/my-second-brain/`, resolved at runtime). ⭐ **Linking is what makes `npx skills update my-second-brain` carry them along**: update the payload and every companion skill is updated in the same breath, with nothing to re-run here.

1. **Check first.** If `~/.claude/skills/<name>` already exists for any of the folders found, ⛔ do not touch it. Say what is there and move on; an owner may have installed one by hand, and clobbering it loses their copy.
   ⚠️ **Unless it is another copy of the same skill.** Compare `realpath ~/.claude/skills/<name>` with `realpath <payload>/skills/<name>`. When they differ, it is usually an older standalone install of `breakthrough-sop-builder` or `breakthrough-base-schema-design`, and Stations 4 and 6 would run it instead of this payload's. Say so in one line and ask. When `npx skills list -g` shows that copy with a source (anything but `untracked`), the same line names the other agents it lists beside Claude Code, because the removal below takes it from them too. On a yes, take the old copy out, then link the payload's in its place (item 2):
   - **Listed with a source:** `npx skills remove -g -s <name> -y`, with no `-a`. That untracks it, which is what keeps the skills tool from putting it back. ⛔ Do not narrow it with `-a claude-code`: the copy stays tracked, and the next `npx skills update` that finds a newer version points `~/.claude/skills/<name>` back at that copy, over the payload's link (measured 2026-12-01). ⛔ And never write `-a claude-code <name>`: `-a` reads every word after it as an agent name, so the command fails. The removal deletes the link and the tool's own downloaded copy, never what a link points into. When the owner wants the other agents to keep the skill, then after the removal link the payload's copy at `~/.agents/skills/<name>` as well; the tool lists it as untracked and leaves it alone.
   - **Untracked or not listed:** move it out of the skills folder, never to a new name inside it: `mkdir -p ~/.claude/skills-before-v5 && mv ~/.claude/skills/<name> ~/.claude/skills-before-v5/`. ⛔ A renamed folder left in `~/.claude/skills/` (such as `<name>.before-v5`) is loaded as a skill of its own, so the old copy would go on answering beside the new one (measured 2026-12-01). Moving a link moves only the link.

   ⛔ Never delete it yourself: a link may point into a vault or into a clone the owner keeps. On a no, leave it, and say once that Stations 4 and 6 will run the older copy.
2. **macOS / Linux:** `ln -s "<payload>/skills/<name>" ~/.claude/skills/<name>` for each folder found (create `~/.claude/skills/` if missing).
3. **Windows, default: copy the folder** `<payload>/skills/<name>` to `%USERPROFILE%\.claude\skills\<name>`. ⚠️ **Say the cost out loud:** a copy does not follow payload updates, so `npx skills update` will refresh `my-second-brain` and leave them at the version copied tonight. Re-running this step is how they catch up. The junction trade-off and its whole warning block are in step 6 above and apply here unchanged; ⛔ do not present a junction as the recommended path.
4. **Verify by reading, not by assuming.** For each one, confirm `~/.claude/skills/<name>/SKILL.md` is readable through the installed path and that its first line is `---`. ⛔ A link that was created but does not resolve reads as success to every check except this one.

Record `companion_skills_installed:` in `bootstrap-progress.md` (`linked` / `copied` / `partial` / `failed`, and name any that were left alone because something was already there).

⛔ **Install them, and say nothing about them here.** The one line that introduces this set to the owner is said at Station 3, beside Step 6.7, where the tools this vault names get named; tonight's close (Step 8 A) covers them with "a few tools that came in with it" and no more.

⚠️ **The test that decides whether a skill installs here or only gets named in 6.7, for whoever edits this list next.** It is not preference and not popularity: **ask what the doctrine permits the owner to do by hand.** §1 explicitly permits hand-writing an SOP, so on the test alone an owner without that skill could still do the work and it would be honest to leave it out (it ships anyway, by design, see its line above). §9.1 makes a playbook folder's door mandatory from the day the folder exists and `breakthrough-method-builder` is the only thing in the box that writes one, so an owner without that skill gets a folder that breaks its own constitution the first time a method is written, and nothing else would ever tell them. ⛔ **Never move a skill between the two steps without running that test first.**

⚠️ **One worked example, because the test's answer was overridden once and the next editor to run it honestly would otherwise move the skill.** `breakthrough-vault-migrator` fails the test: the doctrine permits an owner to move their own files by hand, no rule names the skill, and nothing it writes is mandatory from the day something exists. On the test alone it belongs in 6.7 (as `breakthrough-sop-builder` would, which rides the payload by design for the same mechanical reason). **It is installed here anyway, and the reason is mechanical rather than doctrinal:** it was chosen to ship with the payload, which puts it under `skills/`, and `ls <payload>/skills/` is this step's registry. Keeping it out of 6.6 while it sits in `skills/` would take an exclusion list, and an exclusion list is a second registry that drifts from the first. ⭐ **So the test decides the line for a tool that could be published separately; it does not decide it for a tool already riding the payload.** ⛔ Do not "correct" this by moving the skill to 6.7: that would leave it installed by 6.6 and described in 6.7 at the same time.

### Step 6.95 A: The starter project

Two halves of one step, in this order. The order is the whole point: the deck is built to read the vault, so the vault has to have something in it first. This half is Station 1's, and `Step 6.95 B` is what Station 2 opens with.

**A. Create the starter project, then name it in Home.** Full shape in [../references/scaffold-spec.md](../references/scaffold-spec.md) (the starter-project section): one project folder in `03_Personal-Wing/Personal-Projects/`, its Brief with **all four deck keys filled** (`started`, `due`, `stage`, `priority`), and three tasks in its `Tasks/` under the three file names that section gives literally. ⭐ Say what it is in one line and no more: "The three things you still have to do after tonight are already in there as tasks. That is your first project, and it is real." ⛔ Do not create a business project, do not invent work the owner has not mentioned, and ⛔ do not fill the four keys with placeholders: they are what the deck's Next Action, Countdown and swimlane bar are derived from, and a Brief the product wrote itself with them blank teaches that frontmatter is decoration.

⛔ **Then add one line to `02_Command-Base/Home.md`, before moving on**, under the `## 03_Personal-Wing` heading:

```markdown
- `Personal-Projects/Second-Brain-Rollout/`: the starter project ([[_Second-Brain-Rollout-Brief|brief]])
```

⚠️ **This is not bookkeeping and it is not optional.** `Home.md` was written back at step 5, from the tree that existed then, and this folder did not. Home calls itself the only directory this vault has, so the moment the owner's first real project is missing from it, that sentence is false, in the first hour, on a correct install. The wiring check `home-is-true` fails on exactly this and has done so on a real end-to-end run. ⭐ Its `Tasks/` folder is deliberately **not** listed: what is inside a project is the project's business and its Brief is the address (doctrine §3). Every folder made after tonight carries the same duty, which is why the frontmatter guard injects it on every `mkdir`; the difference here is that this one is made by the product itself, so the product does it rather than reminding anyone.

### Step 7.9 A: Wiring check, Station 1

⚠️ **First, the one Obsidian come-back Step 2 sends here**, and only if an install was started there: confirm the app is present with Step 2's detection commands. If it is not, give `https://obsidian.md/download` once and carry on. Nothing below depends on it.

⭐ **A check runs at the close of the station that built what it tests, and never again.** By Station 3 the vault may already be in use, and some of these checks fail on a vault that is being used correctly, so they are named here rather than left to be re-derived: `sop-ships-empty` (a lived-in vault with a written SOP fails it correctly), `methodology-ships-empty` (same: a Lesson written at a closeout is the vault working), `brand-stubs-in-place` (a filled pillar flips `status:` off `empty` and this check would report it), and `frontmatter-is-legal` (it reads "every generated `.md`", which is a sentence about the scaffold rather than about the owner's notes; the frontmatter guard and the weekly inspector own legality after that). ⛔ **So no station re-runs an earlier station's checks.** The `## Wiring check` heading in `bootstrap-progress.md` collects the lines from every station as it runs.

Run the checks the spec's list labels **Station 1**, by name, at the end of [../references/scaffold-spec.md](../references/scaffold-spec.md). ⛔ **Refer to each by its name, never by its number, and never by a count of them**, for the reason written at the top of that list. `progress-keys-match-spec` runs at every station's close, this one included, and its pending logic already handles a key whose step is still unticked. `report-then-hand-over` stays last: it counts the folders and files created inside the vault and writes both numbers into its own line, and those two numbers are what Step 8 A speaks.

⛔⛔ **Every check writes its own line into `99_Meta/bootstrap-progress.md` as it finishes**, under a `## Wiring check` heading: its name, its verdict, and **the value it judged on**. The shape and the reason are in that section of the spec. ⛔ **A verdict with no value beside it is not a finished check**, and ⛔ **nothing anywhere reports a total**, in the file or out loud. ⭐ The reason is the failure this whole step exists to catch: a score is a claim, and the file is the only thing anyone can check it against tomorrow.

Report failures plainly and fix what is mechanically fixable (a missing `Home.md` line, a leftover `{{` placeholder). ⛔ Do not hide a failure to keep the ending clean: the close below is where the owner starts trusting this thing, and a clean-sounding ending on top of broken wiring is how a vault gets abandoned in month three.

**The three disciplines every close obeys, Step 8 A, Step 8 B, Step 8 D and Step 8 E alike** (and Station 6's close in its own file; Step 8 C, the Station 3 close, is bound by none of them, and says why there). They are written out here because these are the paragraphs a later editor will most easily break.

1. ⛔ **A close never says "later", "at home", "when you have time", "next time", or any phrase that points past now.** The only question is "Continue now?". This is also the product's defence of behaviour rule 3: a hook nearly always grows on the far side of the word "later", so a close that never says it has nowhere for one to grow.
2. **Every sentence in a close names one of three things:** a file that is on the disk, an action this machine can do right now, or the next station's name and what it builds. The next station is named once, as a noun, and never recommended. ⛔ No "you will want", no "the good part is coming", no "most people".
3. ⛔ **Every number in a close is one a wiring check counted a moment ago** (setup's own iron rule, restated here because the close is where it gets broken).

⛔ **Step 8 A and Step 8 B never ask about the business and never mention capture mode.** The basic Business Profile belongs to Step 8 C alone, and Step 8 C has its own five parts.

**When the owner answers no at Step 8 A, Step 8 B, Step 8 D or Step 8 E:** say exactly one line, "Noted. You are at Station N.", and stop. `setup_station: N` is already on disk, and the next station opens when the owner says "continue setup" and at no other moment. ⛔ **Nothing else is said**: the product does not manage the room, whoever is running the room does.

### Step 8 A: Station 1 close

Write `setup_station: 1` into `bootstrap-progress.md`, then speak the close, then ask the one question.

The shape is the same at every close: the station is done and what it was · what the owner now holds · go and look · what the next station builds, named once as a noun · "Continue now?". The skill speaks the owner's language and the shape does not change; the station names are written `Station 1` / `Station 2` / `Station 3` literally. The English below is the reference text: keep the shape, substitute the values.

> **Station 1 is done: the foundation.**
> You now have: a second brain at `<vault path>`, `<N>` folders and `<M>` files, every one of them listed in Home. A set of rules that is yours, at `99_Meta/structure-doctrine.md`. A command base of your own, already installed on this machine. A few tools that came in with it. And your first project, with `<T>` tasks already inside it.
> Open Obsidian and look at this vault. That is what you just built.
> Station 2 builds your dashboard. Continue now?

`<N>` and `<M>` are the two numbers `report-then-hand-over` wrote a moment ago at Step 7.9 A. ⛔ Report the numbers that check actually counted, not a fresh estimate; a count improvised at the close has already been measured going wrong on a real install. `<T>` is a count of the files in the starter project's `Tasks/` folder, taken now.

**Where the vault is gets said once**, as the absolute path in that first line, and the owner is asked to open it there and look. ⛔ **Do not open it for them, do not register it, do not name a keystroke.** Setup touched Obsidian once, at step 2, and that was the whole of it. A setup that ends by driving another application is a setup that can get stuck on its own last step.

**If Obsidian is not on the machine** (Step 2's come-back found nothing), the third line becomes: "The vault is at `<vault path>`. Obsidian is at `https://obsidian.md/download`; open the vault there and look." One sentence, and ⛔ no apology.

## Station 2: The dashboard

Opening line: "Layer 1, Station 2: the dashboard. It builds the one page that shows your projects and tasks. Next, Station 3, the guards and the rest."

One job, and it ends on the only picture this product has. ⛔ **Station 2 is not merged into Station 1** even though it holds that one job: the dashboard has to be a station's end rather than a step in the middle of one.

**At the station's entry, probe `python3`**, which is the probe Step 6.95 B carries as its first item, run here so a missing interpreter is known before the station starts rather than halfway through it. It is present on macOS and most Linux; on Windows it is often absent. If it is missing, the second item of Step 6.95 B is what happens next.

### Step 6.95 B: The first dashboard build

**B. Build the dashboard once.** The engine and its display template ship in this skill's payload at `scripts/deck.py` and `scripts/deck-template.html`; resolve the running skill's folder the same way step 6.6 does. ⛔ Neither is ever copied into the vault: the generator is the part that grows patches, and a copy in the vault is a snapshot of tonight that no update can reach.

1. **Probe `python3`.** Present on macOS and most Linux; on Windows it is often absent.
2. **If it is missing, explain before you touch anything.** Say what is missing, what it is for (the dashboard, and the same interpreter the weekly checker and session search already need), and where to get it. ⛔ **Never install it, or change the owner's PATH or system settings, without their explicit yes.** If they decline or cannot right now: record `deck: skipped-no-python` in `bootstrap-progress.md`, say in one line that the dashboard is pending and that "fix my deck" builds it the moment Python is there, and move on. Nothing else in setup depends on it. The fallback for those days is `Home.md` and the starter project's Brief, both plain markdown.
3. **Run it once:** `python3 "<payload>/scripts/deck.py" build "<vault-path>"`. Record `deck: built`, and record what the run actually produced in `deck_build_result:`, an inline mapping carrying the process exit code and the counts the run printed (`{exit: 0, briefs: 1, tasks: 3}`). ⭐ **That key is the whole evidence for the first item of `deck-is-alive`**, which is why it is written here, by the step that ran the build, rather than recalled later: the spec forbids a second rebuild to prove it, and setup can resume in a new session where the run is not in living memory. A build that fails records its real exit code, not an absent key.
4. **Report one line, the one it printed**, e.g. "Command Deck rebuilt: 1 projects, 3 tasks, N notes scanned." ⛔ Do not paste the path and do not open it yet; the deck is handed over at this station's close (Step 8 B).

⚠️ If the build exits non-zero, say so plainly, record `deck: skipped-no-python` only when Python was the actual reason, and carry on. A failed dashboard must never end a setup that otherwise worked.

### Step 7.9 B: Wiring check, Station 2

Run the checks the spec's list labels **Station 2**, by name: `deck-is-alive`, which reads what step 6.95 B recorded in `deck_build_result:`, including the skipped-as-passed case when there is no `python3`, and `progress-keys-match-spec`, which runs at every station's close. ⛔ **Refer to each by its name, never by its number, and never by a count of them.** ⛔ **Do not re-run Station 1's checks**, for the reason written at Step 7.9 A, and ⛔ do not re-count folders and files: this station's close speaks the value its own check wrote.

Every check writes its own line into `99_Meta/bootstrap-progress.md` as it finishes, under the same `## Wiring check` heading Station 1 opened, in the shape Step 7.9 A gives: its name, its verdict, and the value it judged on. Report failures plainly, on the same terms.

### Step 8 B: Station 2 close

Write `setup_station: 2` into `bootstrap-progress.md`, then the close. Same shape, same three disciplines, reference text below.

> **Station 2 is done: the dashboard.**
> `02_Command-Base/Command-Deck.html` is built, and on it are your project and its `<T>` tasks.
> Open it and bookmark it. It is rebuilt every time you start work, so it is always as fresh as the last time you worked, and "rebuild my deck" refreshes it on the spot.
> Station 3 installs the guards that watch this vault and connects the rest of the tools. Continue now?

Open `02_Command-Base/Command-Deck.html` in their browser as that line is said. `<T>` is the task count `deck_build_result:` recorded at Step 6.95 B; ⛔ not a fresh count taken here.

**If step 6.95 B recorded `deck: skipped-no-python`**, the second and third lines become one line instead: "The dashboard is waiting on Python; 'fix my deck' builds it the moment Python is there." Nothing else about the close changes, and ⛔ nothing is apologised for.

## Station 3: The rest

Opening line: "Layer 1, Station 3: the rest. It installs the guards that watch this vault and connects the rest of the tools. Next, the first half ends and the vault is yours to use."

⭐ **The guards install here because the stations are mandatory and sequential, so every vault arrives here.** ⛔ Not because anything earlier catches what the guards catch, and ⛔ do not write a rationale that leans on a gate in capture mode.

### Step 6.8: The standard guards (one explanation, one install, one uninstall)

⭐ **The guards are a set, and this step installs the set.** **Which guards are in the set is read off this payload, never off a number written here:** every `scripts/*-hook.sh` file is one guard, each has its own subsection below, and adding a guard means adding a script and a subsection, not editing a count. ⛔ **Never write "all four" or any other number into this step, into the wiring check, or into what you say to the owner.** The set has already changed size once, and every sentence that carried a count became a lie the day it did.

⭐ **And what each guard NEEDS is read off the guard too, not out of this prose.** Every `scripts/*-hook.sh` carries one `# MSB-GUARD:` line in its header declaring four facts about itself: its `bootstrap-progress` key, the file name it installs as, the `PreToolUse` matchers it must be registered under, and a plain-words `does=`. **Read that line for each guard before doing anything below** (`grep -h "^# MSB-GUARD:" <payload>/scripts/*-hook.sh` returns the whole registry, one line per guard). ⛔ Do not take the key, the file name or the matchers from any sentence in this step or from what the subsections below happen to say: those are descriptions, and a description is a copy. The declaration is the source, and it lives beside the code it describes so the two cannot drift apart. The weekly checker reads the same lines, so all three readers of this registry read the same physical characters.

⭐ **And HOW EACH GUARD PROVES IT IS ALIVE is read off the guard as well.** Beside the registry line, every guard carries at least one `# MSB-PROBE:` line: a call it must refuse (or must allow), written as the exact `PreToolUse` payload Claude Code would hand it, with `{{VAULT}}` where the vault path goes. `grep -h "^# MSB-PROBE:" <payload>/scripts/*-hook.sh` returns them all. Step 4 below pipes each one into the guard as it was actually installed and compares the exit code to what the line demands. ⛔ **Do not compose a payload of your own.** A composed payload invents a case the guard was right to allow, then reads the pass-through as a hole, and files a healthy guard as broken. The guard knows what it refuses; this step does not.

**What they have in common.** Each is a Claude Code `PreToolUse` hook: it sees a tool call before it runs and either lets it through, attaches a note to it, or refuses it. All of them are **read-only** (none writes to the vault, none phones anywhere), all of them **fail open** (anything they cannot parse is allowed), and all of them live in one folder, `~/.claude/hooks/`, registered in one file, `~/.claude/settings.json`.

**This changes the owner's `~/.claude/settings.json`, which is machine-level configuration outside the vault. Explain before you install, and install only on an explicit yes.** One explanation covering the whole set, in plain words, then one yes. Do not walk them through the guards one at a time asking separately; that is the shape this step exists to replace. What the explanation has to contain, per guard: **what it stops · what that costs when it fires · that it is off with one edit.** Then the uninstall, once, for the set.

**The guards that ship in this payload today:**

- **The delete guard** (`scripts/rm-guard-hook.sh`, matcher `Bash`). Stops a recursive delete (`rm -rf` and its variants) aimed at the vault or at `~/.claude/skills`. It exists for one specific, hard-to-reverse accident: the command-base skill installs as a **symlink** under `~/.claude/skills/` pointing INTO the vault, so a plain `rm -r` on that link follows it and destroys the real vault content behind it. It never touches a non-delete command. Placeholder: `__MSB_VAULT_PATHS__`, on exactly one line.
- **The frontmatter guard** (`scripts/fm-guard-hook.sh`, matchers `Write` **and** `Bash`). Judges a note at the moment it is about to be born: it refuses a filename that breaks doctrine §5 and frontmatter that breaks §8, and on a pass it hands the session the filing protocol so notes get filed by the law rather than from memory. It reads the law live out of the vault's own `99_Meta/structure-doctrine.md`, so it can never disagree with the weekly checker. ⚠️ **Tell the owner the one thing about it that will surprise them:** it blocks creating a NEW note through the shell (`cat > x.md`) and points at the Write tool instead, because it can read a Write's content and cannot read a heredoc's; reading a note, or editing or appending to one that already exists, passes. Placeholders: `__MSB_VAULT_PATHS__` and `__MSB_SKILL_DIR__`, one line each.

**Platform.** Both guards are bash plus `python3` and are validated on **macOS**, which is the machine this product is built on. On Windows or Linux, say that plainly, and then **try anyway rather than refusing**: you are here, in a session, and the verify step below is a real test on this actual machine rather than a promise about the platform. If it passes, it passes. If it does not, debug it with the owner on the spot (a missing `python3`, a shell that is not bash, a settings file in a different place), and if it still does not work, say what broke in one line, record the guard as `skipped-platform`, and carry on. ⛔ Do not record a guard as `installed` on a failed or unrun verify, whatever the platform.

**Before installing anything, probe the reader the law travels through.** The frontmatter guard does not carry section 8; it reads it live through `scripts/doctrine_schema.py`, and that reader needs **PyYAML**, which is not in the standard library, so the payload ships a pure-Python copy in `scripts/vendor/yaml` and the reader uses it when the interpreter has none. Run the reader against the vault once, on the interpreter the guards will actually run on:

```
/usr/bin/env python3 "<payload>/scripts/doctrine_schema.py" "<vault-path>"
```

⚠️ **`/usr/bin/env python3`, not whichever python you have been using.** Every guard invokes its Python that way, so that resolution is the one that decides whether the law is readable. Probing one interpreter and installing into another is a way to be confidently wrong here, and on a Mac with three pythons on PATH it is the likely mistake rather than an exotic one.

- **Exit 0**: it printed the families it read. The law is readable; carry on.
- **Exit 3**: PyYAML could not be loaded on that interpreter: none is installed and the copy the payload ships in `scripts/vendor/yaml` is missing or broken, so section 8 cannot be read and **nothing it declares can be enforced**. First install the payload again (the same command that installed it), which puts the copy back, and run the probe again. If it still exits 3, the reader has printed the exact install command for THIS machine and where it lands: show the owner those two lines, ask, and on a yes run it yourself. If the install fails, say so in one line and keep going to the behaviour check below, which will then fail honestly.
- **Exit 1 or 2**: something else: the vault has no doctrine yet, or section 8 will not parse. That is a different fault; read what it says before touching the guards.

⛔ **Do not skip the probe because the guard "fails open anyway".** It does fail open, deliberately (a guard that cannot read the law but blocks anyway would wedge every session), and it says so **in the context it injects**, which nobody is reading tonight. Failing open plus nobody reading is exactly a house whose constitution has no enforcer while every check says installed.

On yes, per guard in the set, then once for the settings file:

1. **Build the concrete copy.** Read the payload script and replace every `__MSB_*__` placeholder token it carries: `__MSB_VAULT_PATHS__` with the vault's absolute path from Step 3, and `__MSB_SKILL_DIR__` (frontmatter guard only) with the resolved path of this running skill's folder, the same resolution step 6.6 does. Write the result to `~/.claude/hooks/<the guard's own installs-as value>` (create `~/.claude/hooks/` if missing) and `chmod +x` it. ⛔ Never edit the payload template in place; the path-injected copy lives in `~/.claude/hooks/` and the payload stays clean for the next update.
2. **Register all of them in one edit** to `~/.claude/settings.json` under `hooks.PreToolUse`, each as a `{"type": "command", "command": "<absolute path to the hook>", "timeout": 10}` entry under **every matcher its `MSB-GUARD:` line declares** (`matchers=` is comma-separated; a guard declaring two goes under both). Expand `~` to the absolute path. **Use the official `update-config` skill for this edit if it is available; only hand-edit the JSON as a fallback, and preserve any existing entries under those matchers by appending, never overwriting.** On a re-run of this step, a matcher that already holds an entry whose command is that same path already has this guard: leave that entry as it is and never add a second.
3. **Verify by reading, per guard**: every placeholder token that guard declares is gone from the installed file (`grep -c __MSB_VAULT_PATHS__` returns 0, and for the frontmatter guard `grep -c __MSB_SKILL_DIR__` too), `bash -n` on it is clean, and the file's path appears in `~/.claude/settings.json` under every matcher it was meant to go into. ⛔ A guard written but not registered, or registered but still carrying a placeholder, is a guard that does nothing while reading as installed to everything except this check.

   ⚠️ **Grep for the whole token, never for the `__MSB_` prefix.** Each guard deliberately keeps a copy of its own placeholder name, built by string concatenation so the full token never appears, and uses it at runtime to notice a botched install. A prefix search hits those sentinels and reports a correct install as broken; that is a real trap.

4. ⭐ **Then verify by RUNNING, per guard, and this is the check that decides what gets recorded.** Everything in step 3 is a reading: the file is there, it parses, it is registered. **A guard can pass all of it and refuse nothing.** So take each `# MSB-PROBE:` line off the payload script, substitute the vault's absolute path for `{{VAULT}}`, **write that JSON to a file**, pipe the file into the guard **as installed in `~/.claude/hooks/`**, and compare its exit code: `expect=block` means exit 2, `expect=allow` means exit 0.

   ⚠️ **Write the payload to a file, or use `printf '%s'`. ⛔ Not `echo`.** In zsh the builtin `echo` expands the `\n` inside the JSON into real newlines, the hook cannot parse its own input, and every guard fails OPEN on unparseable input by design, so the probe reports a dead guard on a perfectly healthy one. Measured on this product, on zsh.

   ⛔ **The probe is piped to the hook. It is never run as a command.** The delete guard's probe names a recursive delete, because that is the thing it exists to refuse.

   **What a failure means, concretely.** A `block` probe that comes back exit 0 is a guard that is installed, registered, clean and **not enforcing anything**. The frontmatter guard's probe is the one that catches a missing PyYAML: its payload is a note with a legal name and a `type:` section 8 has never heard of, so the only thing that can refuse it is the law, read live, just now.

**Uninstall** (tell the owner this once, for the set): delete the scripts from `~/.claude/hooks/` and remove their entries from `~/.claude/settings.json`. Nothing else in the system references them, and nothing breaks without them.

⛔⛔ **This session installs the guards and watches the probes itself. Do not hand this step to a subagent** (behaviour rule 8). ⭐ **This is the step where that matters most:** `installed` is a claim about behaviour, and the only thing that can honestly make it is whoever saw the exit code. A session that says "verified live" on a report it was handed has verified nothing, and the sentence reads identically either way.

**Record one key per guard** in `bootstrap-progress.md`, using **the key that guard's own `MSB-GUARD:` line declares** (`key=`), each set to `installed` / `installed-not-enforcing` / `declined` / `skipped-platform`. ⭐ **Write the probe result beside the keys, in the body, as it happens**, one line per guard in the guard's own words: which probe, what it demanded, what it exited (`rm-guard expect=block actual_exit=2`). ⛔ **That line is written here, by the step that ran the probe, and never reconstructed at step 7.9 C**, which reads files and settings and has no exit code of its own to report; setup can also resume in a new session, and an exit code that only ever lived in a sentence is gone by then. ⭐ **One key per guard rather than one key for the set**, because that is what lets the wiring check count what this step actually did without a number written anywhere, and what lets a later guard join by adding a key instead of by changing a schema.

⛔ **`installed` means step 4 passed.** A guard whose file is in place and registered but whose probe did not behave gets **`installed-not-enforcing`**, plus one line to the owner in plain words saying which guard, what it is not doing, and what would fix it (for the frontmatter guard that is almost always the PyYAML install above). ⛔ Never write `installed` on an unrun or failed probe, and ⛔ never quietly downgrade the probe to "the file looks right". **A guard recorded as installed while enforcing nothing is worse than no guard**, because the owner stops watching for the thing it was supposed to catch. The wiring check `guards-registered` reads these keys, so this value is what makes the failure visible at the end of setup instead of six weeks later.

### Step 6.7: Name the tools this vault points at but does not contain (one line each, no install)

**First, the one line about the skills Station 1 installed silently, no more than this line, and ⛔ without a count:** "A few more skills came with this one. Say 'help me plan this project' when a piece of work is big enough to need thinking through, 'wrap up' when a working session ends and what it taught should be written down, `breakthrough-method-builder` by name when a whole job closes and how you did it is worth keeping, or the moment you want a way of working written down as a playbook, which you can ask for on day one, 'change the doctrine' the day your vault's own rules need to change, and 'move my old notes in' whenever you are ready to bring years of existing files across."

⭐ **This is where that line lives, and Step 6.6 installs those skills without saying anything about them.** This step is its natural home: 6.7 names tools, and this names the ones already on the machine.

Some pieces of work have their own tool, published separately. A tool earns a line here only when something this setup wrote into the vault sends the owner to it and nothing in setup installs it, so nothing later reads as if it were already on the machine. ⭐ **Today that set is empty, and this step says nothing more.** Filling the brand pillars runs on `breakthrough-brand-strategy` (the pillar stubs the scaffold just wrote each close with "run the brand intake"), and Step 7.1 installs it with the workshop's other skills a few minutes from now, so it is not named here as missing.

⛔ Do not install anything here. **The test for whether a skill belongs in this step rather than the one that installs it is written at the end of 6.6; apply it before moving anything here.** ⛔ And do not turn this step into a catalogue: the workshop's skills setup installs are Step 7.1's, and the authors' other public skills are on the repo front page, where anyone looking for them is already standing.

### Step 6.9: Session memory (optional, recommended, validated on macOS)

This step turns on **session memory**: every Claude Code conversation on this machine becomes searchable, so future sessions can answer "how did we fix that last time?" and "why did we choose A over B?" instead of re-solving solved problems.

**Explain before you install.** Three facts, in plain terms, before asking for the yes:

- **What it reads:** only Claude Code's own session transcripts (`~/.claude/projects/`), strictly read-only. It never touches the vault, notes, or any other file, and it never modifies a transcript.
- **Where it writes:** one search database in `~/.my-second-brain/`. That folder sits outside the vault and outside this skill, so a skill update never wipes the index.
- **Purely local:** there is no network code in the tool at all. Nothing is uploaded anywhere. It is also not a background process; it only runs when a session invokes it.

**Platform.** The tool is standard-library Python and needs `python3` plus SQLite with FTS5, which macOS ships. It is validated on **macOS**; on Windows or Linux, say that plainly and then **try it rather than refusing**. The tool carries its own FTS5 probe, so this machine can answer the question that no claim about the platform can: run the probe, and if it passes, keep going. If something breaks, debug it here with the owner (the usual causes are no `python3` on PATH, or a Python built without FTS5) and tell them the one concrete thing that would fix it, for example installing python.org Python rather than relying on what shipped. If it still will not run, say so in one line and record `skipped-platform`. The repo front page's **"Windows self-serve path"** section is the written-down version of the same route for an owner who would rather do it themselves later; point them at it when they defer, not instead of trying.

On yes:

1. The tool ships in this skill's payload at `scripts/session-history/` (self-contained, nothing to download). Resolve the running skill's folder (via npx install it is `~/.claude/skills/my-second-brain/`, resolved at runtime); call the tool's path `<tool>` below.
2. Build the first index: `python3 "<tool>/sh" ingest`. On a machine with a long Claude Code history this can take a little while on first run; incremental runs afterwards take seconds. Report the one-line stats it prints. ⛔ Do not skip this: the query verbs read what `ingest` builds, and until it has run they will say so and stop.
3. Show the owner one search they can try, e.g. `python3 "<tool>/sh" search "the thing we fixed"`, and say plainly: from now on, asking "how did we solve that before" in any session can actually be answered from history.

**Uninstall** (tell the owner once): delete `~/.my-second-brain/session-history.db`. The tool has no hooks, no daemon, and no other footprint.

Record `session_memory_installed:` in `bootstrap-progress.md` (`installed` / `declined` / `skipped-platform`).

⛔ **This step asks one question and only one, and a second must not be added.** ⛔ Do not ask whether the owner wants a weekly pass over their new sessions, and ⛔ do not write a `harvest_auto:` key.

⭐ **What the tool is now, said plainly to the owner in one line, because the difference is the whole point:** it is a filing cabinet, not a colleague who reads it over the weekend. It answers "how did we solve that before" **when somebody asks**, and it never speaks first. What is worth keeping out of a session is decided at that session's own closeout, while whoever was in it still remembers.

### Step 7: Official Obsidian skills (optional, recommended)

Offer once: the Obsidian team publishes official skills (Bases syntax, Obsidian-flavored markdown, web clipping) that make the AI sharper inside Obsidian. Install with `npx skills add -g kepano/obsidian-skills -a claude-code codex -y` (the agents flag comes after the source, see Step 7.1). Recommended yes; a no costs nothing tonight. Record the answer in `bootstrap-progress.md` (`obsidian_skills_offered:`).

### Step 7.1: The workshop's skills (installed without asking)

The skills in the table below, all from the same workshop, are installed here, one command each, ⛔ without a question first: they are the tools people who run this system reach for next, and an owner who has to ask for each one by name never learns they exist. Say one line as it starts ("Installing more skills from the same workshop; this takes a minute or two."), then run, as the owner, one at a time:

| Skill | What it does | Install |
|---|---|---|
| Brand Strategy | Fills the eight brand pillars the scaffold left empty, one pillar at a time, from evidence in the vault, the owner ruling on each ("run the brand intake") | `npx skills add -g breakthrough-edu/breakthrough-brand-strategy -a claude-code codex -y` |
| LLM Council | Puts a hard decision to five advisers with different lenses and a chairman's verdict; runs only when called ("council this") | `npx skills add -g breakthrough-edu/breakthrough-llm-council -a claude-code codex -y` |
| Meeting Scribe | Turns a meeting recording into a corrected transcript, a visual canvas and a summary; transcribes on this computer | `npx skills add -g breakthrough-edu/breakthrough-meeting-scribe -a claude-code codex -y` |
| Evaluator Agent | Sets up an independent checker that reviews finished work before it is trusted | `npx skills add -g breakthrough-edu/breakthrough-evaluator-agent -a claude-code codex -y` |
| Grill Me | Questions a plan hard, one question at a time, until its gaps show ("grill me") | `npx skills add -g breakthrough-edu/breakthrough-grill-me -a claude-code codex -y` |
| Database to Dashboard | Builds reports and dashboards from the data in a Lark Base | `npx skills add -g breakthrough-edu/breakthrough-database-skills --skill breakthrough-database-to-dashboard -a claude-code codex -y` |
| Meta performance | Reads and judges Meta (Facebook, Instagram) ad results | `npx skills add -g breakthrough-edu/breakthrough-meta-performance-skills -a claude-code codex -y` |
| Content Engine | Plans and drafts content in Chinese (it works in Chinese only) | `npx skills add -g breakthrough-edu/breakthrough-content-engine -a claude-code codex -y` |
| Ask | Turns a rough question into a complete, sourced answer saved as a note, after one short round of follow-ups ("/breakthrough-ask") | `npx skills add -g breakthrough-edu/breakthrough-ask -a claude-code codex -y` |
| Help | For the moment you are stuck in the middle of working with the AI (it went quiet, red text, not what you asked for, or you cannot tell whether it worked): says which kind of stuck it is and walks you out one step at a time ("/breakthrough-help") | `npx skills add -g breakthrough-edu/breakthrough-help -a claude-code codex -y` |

⭐ **`-a claude-code codex` installs for Claude Code and Codex and no other agent**, and it goes **after the source**: `-a` reads every word after it as an agent name, so `-a claude-code codex <source>` fails. Without it the tool installs for every agent it knows and prints a red failure line for one that cannot take a global install, which reads as a failed install when nothing failed. `-y` answers the tool's own questions. ⛔ Never another public repo from here: the ones in this table and no more. ⛔ Never a repo the payload already carries: `breakthrough-sop-builder` and `breakthrough-base-schema-design` ride inside this skill (Step 6.6), so `breakthrough-database-skills` is installed with `--skill` for its one other skill only.

Read each install's own output: a line that did not install is said plainly, with the line it printed, and setup goes on. Then verify through the installed path, as Step 6.6 does: `~/.claude/skills/<name>/SKILL.md` readable and its first line the frontmatter fence, for each skill the command installed (the tool names each one in its output; the folder name can differ from the repo's, as `llm-council` does). The tool keeps the copy in `~/.agents/skills/`, which Codex reads, and links it into `~/.claude/skills/` for Claude Code. Record `workshop_skills_installed:` in `bootstrap-progress.md`: `installed`, `partial` naming the ones that did not land, or `failed`. ⭐ Nothing else in setup depends on them, so a failure here never stops a station. Say nothing more about them now: the close (Step 8 C) names them once.

### Step 7.2: The document converter (installed without asking)

`markitdown` (Microsoft's, a Python tool rather than a skill) turns PDF, Word, PowerPoint and Excel files into text this session can read, so a document the owner brings in becomes notes. Capture and `breakthrough-vault-migrator` use it whenever a file like that arrives. Say one line as it starts ("Installing a converter that turns PDF, Word, PowerPoint and Excel files into notes, about 340 MB, in its own folder outside your vault."), then:

1. **The interpreter.** Station 2 already probed `python3`. Missing: record `markitdown_installed: skipped-no-python` and go on. Then `python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"` (on Windows, `python` in place of `python3`, here and in the first line of item 2): exit 1 means a Python older than 3.10 (the one Apple's developer tools ship is 3.9, and on it the install succeeds and gives a version that cannot run): record `skipped-old-python`, say in one line that python.org Python 3.10 or newer fixes it and that "install markitdown" retries this step, and go on. ⛔ Never install or replace Python itself without the owner's explicit yes (the rule at Step 6.95 B).
2. **Install into its own folder**, beside session memory's index and outside the vault:

   ```bash
   python3 -m venv ~/.my-second-brain/markitdown
   ~/.my-second-brain/markitdown/bin/python -m pip install "markitdown[pdf,docx,pptx,xlsx,xls]"
   ```

   On Windows the first line is `python -m venv "%USERPROFILE%\.my-second-brain\markitdown"`, and the second line, step 3 and the recorded path use `%USERPROFILE%\.my-second-brain\markitdown\Scripts\python.exe` in place of `~/.my-second-brain/markitdown/bin/python`. ⭐ **Why its own folder:** Homebrew's Python refuses `pip install` outright (it is marked externally managed), a `pip install --user` lands where the command is not on PATH and can miss a dependency, and a folder of its own works the same on every Python 3.10 or newer (measured 2026-12-01 on python.org and Homebrew Python, install and conversion both passing).
3. **Verify by converting**, not by the install's exit code: write `<p>markitdown check</p>` to `check.html` in a temporary folder and run `~/.my-second-brain/markitdown/bin/python -m markitdown <that file>`. It must print `markitdown check`.
4. **Record** `markitdown_installed: installed` and `markitdown_python:` with the absolute path of that folder's own Python, exactly the file step 3 ran: `~` written out as the home folder, ⛔ **and the link not followed**. That `bin/python` is a link to the Python it was made from, and the Python at the end of the link does not have the converter: a path resolved with `realpath` records a converter that never runs. A failure at step 2 or 3 records `failed` and says its first error line in one sentence; ⭐ nothing else in setup depends on it.

⛔ **Every reader runs it the same way: `"<markitdown_python>" -m markitdown <file>`, the path read from `bootstrap-progress.md`.** Never a bare `markitdown`, and never whichever `python3` comes first on PATH: that one does not have it.

**A vault set up before this step existed** has no `markitdown_installed:` key. The first time capture or `breakthrough-vault-migrator` meets a file to convert there, it runs step 3's check against `~/.my-second-brain/markitdown/bin/python` once: a pass records both keys and goes on. Otherwise it offers the install once, in one line (what it is, the size, where it goes), runs items 1 to 4 on a yes, and records `declined` on a no, ⛔ never offering again. "install markitdown" in any session runs this step alone (`SKILL.md` rule 5).

### Step 7.5: Connect a calendar (optional, recommended)

Offer once: connect a calendar so the morning brief can see today's actual schedule, not just the task list. Read-only, folded into the brief, never stored in the vault. Recommend-leaning, because a morning brief that ignores the day's meetings is half-blind, but a skip costs nothing and is reversible any time.

Three choices. Do the lightweight part inline, do not stall setup on OAuth or an install:

- **Google Calendar (recommended):** point them to the one-click connector. Directory panel, Connectors tab, Anthropic and Partners, Google Calendar, click `+`, authorize. Tell them to leave the read-only tools on "Always allow" so the morning read never prompts. Full steps in [../references/calendar-connect.md](../references/calendar-connect.md). Record `calendar_provider: google`.
- **Lark / Feishu:** offer to install the official CLI now (`npm install -g @larksuite/cli`, then `lark-cli config init --new --brand lark --name <business_tag>`, never a bare `config init`, which defaults to Feishu, and `lark-cli auth login --profile <business_tag> --recommend`) or to do it later. Steps in the reference, including what to do when npm's global folder belongs to root (never `sudo`). Record `calendar_provider: lark` and `calendar_lark_profile:` on success (plus `calendar_lark_bin:` if not on PATH); if they defer, record `none` and note where to come back.
- **Skip / later:** record `calendar_provider: none`.

Always record the outcome in `bootstrap-progress.md` (`calendar_offered: true` + `calendar_provider:`). Offer once, never nag; the command-base skill reads the flag every morning and stays silent when it is `none`.

### Step 7.9 C: Wiring check, Station 3

Run the checks the spec's list labels **Station 3**, by name: `guards-registered`, which reads what step 6.8 recorded, one key per guard, and confirms each one it says it installed is actually registered (a declined or platform-skipped guard passes; session memory is not a guard and is not counted), and `progress-keys-match-spec`, which runs at every station's close. ⛔ **Refer to each by its name, never by its number, and never by a count of them**, for the reason written at the top of that list. ⛔ **Do not re-run the checks of Station 1 or Station 2**, for the reason written at Step 7.9 A: the vault may be in use by now. ⛔ And do not re-count folders and files, because this station's close speaks the keys its own steps wrote.

Every check writes its own line into `99_Meta/bootstrap-progress.md` as it finishes, under the same `## Wiring check` heading, in the shape Step 7.9 A gives: its name, its verdict, and the value it judged on. Report failures plainly and fix what is mechanically fixable. ⛔ Do not hide a failure to keep the ending clean.

### Step 8 C: The handover (Station 3 close)

Write `setup_station: 3` and set `setup_complete: true` in `bootstrap-progress.md`, then hand over. This close is longer than the others and runs five parts, in this order. ⭐ **It is the one close the three disciplines do not bind**: it suggests a break, says what is left with rough session counts, and sends the owner to a new session, which no other close does. What stays: anything it says was installed is read off the keys, and every estimate is said as "about".

> **Station 3 is done. The first half of setup ends here.**
> Installed just now: `<the items whose keys say installed, in plain words: the guards that watch this vault · session memory · the Obsidian skills · the skills from the same workshop · the document converter · your calendar>`.

That second line names only what the keys in `bootstrap-progress.md` record as installed or connected (`workshop_skills_installed:` at `partial` names the ones that landed). ⛔ An item that was declined, or skipped on this platform, is not named and not apologised for.

When the workshop's skills landed, one more line says how each starts: "Each of those starts when you ask for its job: 'run the brand intake', 'council this', a meeting recording to transcribe, 'grill me', a check of finished work, a dashboard from a Lark Base, how your Meta ads are doing, content planning in Chinese, and a big question you want researched and answered with its sources. And whenever you are stuck in the middle of something and cannot tell what is going on, type '/breakthrough-help'." When the converter landed: "And any PDF, Word, PowerPoint or Excel file you give me now becomes notes."


**1. A basic Business Profile, here and now.** Say one line ("Four quick questions, so this vault knows your business. Rough answers are fine."), then ask, ONE at a time, the basic part of capture mode's Business Profile (its Stage 1): what they sell and to whom, in one plain sentence, with the industry; where they operate; how long it has run and roughly how many people; how money comes in (the two to four main streams). Their name and the business name are not asked again: Step 4 has them. ⛔ Do not call this capture mode and do not run capture's later questions or its brand question here; capture asks those when it first runs. Land it where capture would:
- `04_<Business>-Business-Wing/Business-Profile.md` (scaffolded empty at Step 5): the answers in the body, near verbatim, under the template's own headings, and the frontmatter fields they fill (`founder_name` from Step 4, `industry`, `location`, `one_line_description`);
- three to five lines of "Current state" on the wing's `_<Business>-Guide.md`, in their words;
- one `filing-log.md` line, and `profile_captured: basic` in `99_Meta/capture-progress.md`.

**2. One line on Create-My-Jarvis:**

> Your AI is still generic. Create-My-Jarvis gives it a person to be: it learns who you are and how to work with you, in about 45 minutes. Say "create my jarvis" to start it.

Then set `jarvis_offered: true` in `bootstrap-progress.md`, because this line is that offer (the command base makes it only on a vault where it is still `false`).

**3. What is left**, each in a few words:

> What is left: Station 4 writes your first SOP, Station 5 connects your company's Lark, Station 6 builds the tables that SOP needs. Then, when a second person joins, going organization brings your people in. Stations 4 to 6 take about four sessions, and going organization one or two more.

A joiner (`setup_door: joiner`) hears their own path in its place: "Station 4 writes your own first SOP, Station 5 joins you to your company with the join ticket, then your wiki and your Requests. About three sessions." The session counts are the one estimate this close says, and it says them as "about".

**4. Suggest a break**, in one line: "This is a good place for a break."

**5. Continue in a new session whose folder is the vault**, by the pattern at the top of this file (Opening a new session), with "continue setup" as the words to say. In the desktop app that is the offer to open it for them now.

If, instead, they want to keep going in this session, that is theirs to choose: "continue setup" opens Station 4 here as anywhere.

## Station 4: Your first SOP

Opening line: "Layer 2, Station 4: your first SOP. It writes down one process your company repeats, today's way and the new way. Next, Station 5, connecting your company's Lark."

The second half opens here, and only on the owner's words ("continue setup", "Station 4"; `SKILL.md` rule 2). Ends with one process the company repeats written as an SOP, with its map, and two counts the owner can see: how many knowledge pages it reads and how many of those are missing, and the kinds of record a Data Hub will have to hold. ⚠️ First, the resume rule for the second half (top of this file): append the missing step lines if this vault was built before Station 4 existed.

### Step 10.7: Solo or organization

⭐ **This step opens Station 4**, before the SOP Builder, because the SOP Builder asks the company's questions according to the answer. Its label stays `10.7` (step labels never change); a vault whose body lists it after Step 9 runs it first anyway, when Station 4 opens.

**One question**, with the map: "This time, as far as layer two, your business on Lark used by you alone, or layer three, with your people working through the system too?" Layer two: `solo`. Layer three: `organization`. Record `company_mode:`. ⛔ One question, and no follow-up about headcount: the line is whether a second person works through the system, not how big the company is. Say once that it can change on any day: going organization only adds to what layer two built and never rebuilds it.

**A joiner** is not asked: record `company_mode: organization`, because a company they join through a ticket already has a second person (`setup_door: joiner`).

Both answers build the same thing at Stations 5 and 6: what a company of one starts with, which an organization only adds to and never rebuilds. For `organization`, say one line: the stations for the team come after Station 6, and they open when the owner says a second person is joining (they are the go-organization add-on, [../references/go-organization.md](../references/go-organization.md)). ⛔ Do not start any of them here.

### Step 9: The first SOP

**This step is the `breakthrough-sop-builder` skill, run once, and nothing else.** Step 6.6 installed it at Station 1. ⚠️ First the check of Step 6.6 item 1: when `~/.claude/skills/breakthrough-sop-builder` does not resolve into `<payload>/skills/`, it is another copy, and that item's one line and question come before anything here. Load it with the Skill tool. ⚠️ If the Skill tool does not know it (a skill installed earlier in the same session is not loaded by that session, as measured; see step 6), read `~/.claude/skills/breakthrough-sop-builder/SKILL.md` through the installed path and follow that file: it is the real skill, not an improvisation of it.

- **Which process** is the skill's opening question, not this step's. The one thing to add before it starts, in one line: pick a piece of work the business does over and over (the Plan's rule for this station: the brain first, then one process the company repeats, and the SOP, the Data Hub and later the wiki each get walked once through it).
- **The company's questions are the skill's too.** It reads `company_mode:` and `setup_door:` from this file and asks the questions a company layer needs (approvers, stand-ins, who owns each table, who may see the SOP) only at the steps they apply to, by its own rules (its `references/data-flow.md`, section 8). ⛔ Setup asks none of them here, and Station 6 and going organization read the answers back rather than asking again.
- ⛔ **Setup runs no interview of its own here.** The sitting, its two halves, its draft and its resume, its stop for answers only staff can give, and its Machinery Roster all belong to the skill and live in its draft folder in the Inbox. Duplicating any of them here makes two places to resume from.
- **When the sitting stops before its last beat** (the owner stops, or the skill stops to wait for a staff member's answer), Station 4 is not done: leave this step unticked, say one line, "Noted. You are in Station 4, and the SOP draft is waiting at `<the skill's draft folder>`.", and stop. "continue setup" comes back here, and the skill resumes from its own draft.

**When the skill has filed the SOP** (its last beat: the note on the wing's SOP floor, listed under `## Written` in `_SOP-Menu.md`), run its checker once, here, on the filed note:

```
python3 "<payload>/skills/breakthrough-sop-builder/scripts/sopflow.py" check "<the filed note>" --vault "<vault-path>" --final
```

Record two keys in `bootstrap-progress.md`, written now by this step and never reconstructed later (the same reason `deck_build_result:` exists): `first_sop:` (the note's path relative to the vault) and `first_sop_check:`, one inline mapping with the checker's exit code and the counts it printed on its `Knowledge pages (Read first)` line and its records line: `{exit: 0, pages_cited: 4, pages_missing: 2, records: 3}`. A failing check records its real exit code, and the errors it printed go back to the skill one at a time; ⛔ do not tick this step on a non-zero exit.

### Step 7.9 D: Wiring check, Station 4

Run the checks the spec's list labels **Station 4**, by name: `first-sop-filed` and `progress-keys-match-spec`. ⛔ **Refer to each by its name, never by its number, and never by a count of them.** ⛔ **Do not re-run any earlier station's checks**, for the reason written at Step 7.9 A. Every check writes its own line under the same `## Wiring check` heading, in the shape Step 7.9 A gives: its name, its verdict, and the value it judged on.

### Step 8 D: Station 4 close

Write `setup_station: 4` into `bootstrap-progress.md`, then the close. Same shape, same three disciplines, reference text below.

> **Station 4 is done: your first SOP.**
> `<process name>` is written at `<first_sop path>`, with its map beside it in the folder of the same name: today's way on Before, the way you decided on After.
> It reads `<P>` knowledge pages, and `<M>` of them are not written yet. It needs at least `<R>` kinds of record.
> Open the map and look at Before and After.
> Station 5 connects your company's Lark. Continue now?

`<P>`, `<M>` and `<R>` are the counts `first_sop_check:` recorded at Step 9; ⛔ not a fresh count. When `<M>` is 0 the second sentence of that line reads "all of them are written". The map is the `.html` file the skill wrote in that folder: name it as it is on disk. ⛔ Do not open it for them.

## Station 5: Connect Lark

⛔ **On a laptop with a synced vault, Station 5 does not start.** Read `vault_home:` in `99_Meta/bootstrap-progress.md`. When it is `synced` and `pmset -g batt` lists an `InternalBattery`, tick nothing, say this one line and stop: "Station 5 is done on your desktop, the vault's home: open a Session there and continue setup." Next: [second-computer.md](../references/second-computer.md).

Opening line: "Layer 2, Station 5: your company's Lark. It connects Lark on this computer and makes your registry and your Data Hub. Next, Station 6, the tables." A joiner's: "Layer 2, Station 5: joining your company. It connects you to the company's Lark with the join ticket, and builds nothing. Next, your wiki and your Requests."

Ends with `lark-cli` on this machine and logged in as the owner, the owner confirmed as the company's Lark admin, and two Bases in the company's Lark (the registry, holding the Table Registry, and the Data Hub), every sharing setting on both closed and read back, and the owner looking at the Data Hub on their phone. ⚠️ First, the resume rule for the second half (top of this file).

⛔ **Everything at this station acts on the owner's real company.** Every `lark-cli` command and every registry command carries `--profile <lark_profile>` explicitly, so nothing lands in whichever profile happens to be active on this machine.

**The join branch**. A Lead joining a company that already runs this system holds a **join ticket** (a small file from the Chief) and the App ID of the Lark app the Chief made for them. `setup_door: joiner` means this station runs its join branch; on a vault with no `setup_door:`, ask once, before Step 10: "Did your company's Chief give you a join ticket?" (on a resume, the state file says it: `joined_by_ticket` in it means yes). Each step below says what changes for a joiner; the Chief's half and the rest of the joiner's are in [../references/join-a-company.md](../references/join-a-company.md). ⛔ **A joiner never creates anything**: no app, no registry, no Base, at this station or any other. The owner's door: the station as written, which only the company's Lark admin can finish.

**A joiner still waiting for the ticket or the App ID** stops here, and leaves Step 10 unticked. Give them one short message to forward to the owner as it is, in the language they use with the owner, with their name and the Chief's filled in:

> Hi <the Chief's name>, I am setting up my second brain to join our company's system, and I am at the step that connects me to our Lark. I need two things from you: a join ticket, and the App ID of the Lark app you make for me. In your own Session, say "add <my name> as a Lead" and it walks you through both. Please send them to me privately, not in a group. Thank you.

Then one line: "Noted. You are at Station 5, waiting for the join ticket." "continue setup" comes back here once they have both.

### Step 10: Lark CLI on this machine

1. **Probe.** `command -v lark-cli`, or the `calendar_lark_bin:` path if step 7.5 recorded one, then `lark-cli --version`. Present: go to item 3.
2. **Missing: explain before you touch anything** (what it is: Lark's official command line, the hands this product uses for everything in Lark; what installing it changes: one program and Lark's own skills on this machine), then install only on an explicit yes. The official one-line install is `npx @larksuite/cli@latest install`, which needs Node.js; if `node --version` finds none, say so, say where to get it (nodejs.org), and ⛔ never install Node or change PATH without a yes either. ⭐ Read the official README (github.com/larksuite/cli) first: it has a section written for an AI doing this install, and where it differs from this line, follow it and tell the owner what differed. Windows runs the same command.
   **When the install fails because npm's global folder belongs to root** ("Failed to install globally", or `EACCES` under `/usr/local/lib/node_modules`; the usual case when Node came from the nodejs.org installer, and `npm config get prefix` then reads `/usr/local`): say in one line what happened ("npm's shared folder belongs to the system, so it will not install there without admin rights; I can give npm a folder of your own instead."), ask, and on a yes:
   1. `mkdir -p ~/.npm-global && npm config set prefix ~/.npm-global`
   2. add the line `export PATH="$HOME/.npm-global/bin:$PATH"` to `~/.zprofile` (the Mac's default shell reads it; grep first, so it goes in once),
   3. put `export PATH="$HOME/.npm-global/bin:$PATH"` in front of the install in the same command (each command here runs in a fresh shell; a new Terminal window reads `~/.zprofile` on its own),
   4. run the install again, then `command -v lark-cli` reads `~/.npm-global/bin/lark-cli`.
   ⛔ Never `sudo`, and never change the owner of a system folder.
3. **Which login.** `lark-cli profile list` (a `calendar_lark_profile:` names the one Step 7.5 made). If a profile exists, show its user name (`lark-cli whoami --profile <name>`) and ask one question: is that the owner's own account in this company's Lark? Yes: that profile is the one. No, or no profile at all: make one for this company, `lark-cli config init --new --brand lark --name <business_tag>`. ⚠️ **Pit 1: `config init` defaults to Feishu, Lark's China edition**, so `--brand lark` is not optional for a company on Lark; only a company on Feishu (feishu.cn) uses `--brand feishu`. The command waits until the owner finishes in the browser: run it in the background and hand them the link it prints.
   **Then the app enables what the company login asks for** (whichever app the profile uses, new or found): Lark refuses a login a scope its app has not enabled (when the admin authorizes their own login, its authorization page may add the scope to the app on the spot; anyone else's login is refused), and an app made earlier may lack one (seen on a real tenant: an app enabled `drive:drive` but not `drive:drive:readonly`, so every login was refused it). Print the block with `python3 "<payload>/scripts/registry/registry.py" --profile <name> scopes --for chief` (the registry schema's `founder_login` and the Remote Port's read scopes, as user scopes, so the app enables everything the one login asks for) and guide the owner: the developer console (open.larksuite.com/app), his app, **Permissions & Scopes**, **Batch import**, paste it (with Claude in Chrome, offer to do it for him, by the rule at the top of this file). ⚠️ **The browser must be signed in to the same Lark organization as the app**, or the app's console page answers 403: when he belongs to more than one organization, he switches the browser to this one first. If the console then shows a version to publish, create it and publish it (on Lark the company's admin approves it); if the change already shows as on, there is nothing to publish or wait for. Batch import only adds, so everything else the app enables stays. Read it back: `python3 "<payload>/scripts/registry/registry.py" --profile <name> --lark-bin <the lark-cli path> scopes --for chief --check-app` reads `PASS` (it reads the app itself with `lark-cli auth scopes`); a `MISSING user` line names what the import did not take.
   **A joiner** makes no new app and enables nothing: their profile is made from the App ID the Chief gave them, and they type the App Secret themselves, in their own Terminal, where this chat never sees it (they copy it from the developer console, where the Chief made them a Developer of the app). Give them this to run, with the App ID and a profile name filled in, and wait for "done": `lark-cli config init --app-id <cli_...> --app-secret-stdin --brand lark --name <business_tag>` (paste the Secret, press Return, then Control-D). ⛔ Never ask for the Secret, and never run that command yourself. Then they read their app back from its Export, ⛔ never with `--check-app`: that read needs a scope the Lead list leaves out on purpose, so Lark answers a joiner's app 99991672. In the developer console, their app > **Permissions & Scopes**. Before Export, clear the scope search box: the console's Export copies only the scopes the search box shows. Then **Batch import/export** > **Export**, save all of it to a file outside the vault, and run `scopes --for lead --check <the file>` (the same command): `PASS`, or each `EXTRA` and `MISSING` line goes to the Chief, who set that app (join-a-company Part 1 item 3).
4. **Log in, once, with everything.** The one login line is the `lark-cli auth login` line that item 3's `python3 "<payload>/scripts/registry/registry.py" --profile <name> scopes --for chief` prints: `--recommend` plus every scope the Chief's path needs, in one login (the company layer's reads, the registry schema's `founder_login`, and the three read-message scopes a Remote Port needs to read back a send they pressed, `im:message.p2p_msg:get_as_user`, `im:message.group_msg:get_as_user`, `im:message.reactions:read`, with `im:message:readonly`, which `--recommend` already holds and the line names anyway; all four are the registry schema's `logins.remote_port`, read from there). ⭐ So the Remote Port added later needs no second login. Run that line (it carries `--no-wait --json`), hand over the verification link, and finish with `--device-code` once they say it is done. The authorization page lists about two hundred permissions; say in one line that this is expected, because it is everything the system will use, asked for once. ⚠️ **Pit 2: on Lark (not Feishu), a newly made app's permissions can wait for the company's Lark admin to approve them**, and the first login then holds only a handful. The owner is that admin (next step confirms it): if the page or the message names a request to approve, they approve it there and then log in **once more**, with the same line, and only that second login carries everything; if the login's own authorization page adds and approves them at once, there is nothing to wait for.
   ⛔ **Every later login of this profile is this whole line too, remedies included**: a re-login that grants anything new replaces the login's grants with exactly what it asks for (seen on a real tenant: a login's 224 scopes became 220, and the wiki and the contact read were gone), so never a line asking only for what is missing, and never `--scope` without `--recommend`. Say their cost in one sentence while handing over the link: this login can read the owner's chats, and the Claude sessions this product runs act through it. **A joiner** logs in with their own line (`login-line --for lead`): the Chief enabled these on their app (`hod_app_scopes`), and at item 5 they run `login-check --for lead`, whose app Next goes to the Chief.
5. **Verify by reading.** `lark-cli auth status --profile <name>` must show the user identity ready. ⚠️ Say once, before they read it themselves: `auth status` lists only a handful of scopes (five, on a real login that held everything), which reads as broken and is not: it does not print every grant. The two reads that decide are next. `lark-cli auth check --profile <name> --json --scope "im:message.p2p_msg:get_as_user im:message.group_msg:get_as_user im:message.reactions:read"` must answer `"ok": true`. If it lists them under `"missing"` (a login made before this step asked for them, or the approval still holds them), log in again with item 4's whole line, then `--device-code`; on Lark the admin approves the request first, as in pit 2. Then `python3 "<payload>/scripts/registry/registry.py" --profile <name> --lark-bin <the lark-cli path> login-check` must read `PASS`: it reads the whole list item 4's line asked for on this login, `founder_login` and the Remote Port's reads (a broader scope the login holds counts: `drive:drive` covers `drive:drive:readonly`, the schema's `scope_supersets`). A `MISSING` line says, for each scope, which of three it is, each with its own `Next:` line: **the app has not enabled it** (enable it on the app as item 3 says, then the whole line again), **Lark said it cannot be granted** (when the `--device-code` answer or the authorization page lists a scope as not granted, run `login-check --not-granted "<those scopes>"`; the same Next as the app's), or **the login has not been granted it** (the whole line again). Run that `Next:`, finish with `--device-code`, and run `login-check` again. ⛔ Do not go on to Step 10.5 on a `MISSING`. A scope the answer lists that is not on that list (such as `vc:meeting.realtime:read`, when the admin restricts it) is not this station's and stops nothing. Record `lark_profile:` (the profile's name) and `lark_bin:` (the absolute path `command -v lark-cli` returns).

⚠️ The other two of the four install pits written down for Lark belong to Lark's separate app-building tool (its installer defaults to Codex, and its 1.5.0 cannot build on Node 24). ⛔ That tool is not installed at this station.

### Step 10.5: Admin and plan

**Why it is asked.** The registry is the company's own configuration, and only the company's Lark admin builds it; the app permissions in step 10 wait on the admin; and the company-wide sharing defaults are admin settings. ⛔ **Nothing gets created for someone who is not the admin, and nothing gets created because something "cannot be seen"** (a Lead joins a company through a join ticket from the owner, which is not this station).

**How it is answered: the owner looks, because their own login cannot tell.** Measured on a free test company: with a person's own login, the company and plan endpoints refuse (they need the app's own bot identity plus a company scope), and the admin flag on a person needs contact permissions this product does not ask for. So ask them to open Lark's **Admin Console** (an admin finds it in the menu under their profile picture; the label follows Lark's language). It opens: they are an admin. While it is open, the console's plan or billing page names the plan; ask them to read it out.

Record `lark_admin:` (`yes` / `no`) and `lark_plan:` (`starter`, `pro`, `enterprise`, or `unknown` when they could not find it).

- **A joiner** is not the admin, and needs not be: record `lark_admin: no`, ask once which plan the Chief said the company is on and record it as `lark_plan:` (`unknown` if they do not know), say nothing about plans (the Chief heard it), and go on to Step 10.9. Pit 2's approval of their login is the Chief's, as the admin.
- **Not an admin:** stop the station here, in one line, in plain words: "Your company's Lark is set up by its admin, and you are not the admin, so this station stops here. Ask your Lark admin to run it, or to make you an admin." Leave this step unticked; `setup_station:` stays where it is.
- **Starter, the free plan: warn in plain words, once, and carry on.** ⛔ It never blocks the install: the free plan is for learning, and refusing a learner the first step stops no one from connecting real data. Reference text:

  > You are on Lark's free plan. It is fine for learning. Three things break quietly once real records arrive: every program in the company shares 10,000 reads and writes a month, and past that they simply fail; each table holds at most 2,000 rows (Lark's own pages give 2,000 and 20,000, and I go by the lower); and when either limit is hit nothing shows an error, the records just stop being current. For real records, Pro. Carrying on.

- **`unknown`:** the same paragraph, opening with "If this company is on the free plan,". Every later reader treats `unknown` as Starter.

### Step 10.9: The registry and the Data Hub

0. **First, one question, before anything is built**: "Is anyone else in your company already installing this system?" Yes: stop, and leave this step unticked. Whoever builds the registry becomes the company's master, and a company holds one: say so in one line, send them to that person (or to the company's Chief) for a join ticket, and give them the forwardable message above, and set `setup_door: joiner`: they come back through the join branch. No: go on. ⛔ The owner check at Step 10.5 (opening the Admin Console by hand) stays as it is; this question is for the Lead who is also a Lark admin.
1. **Say it back and wait for a yes**, because this makes things in the company's Lark: two Bases will be made in the company's Lark, named `<business_name> Registry` and `<business_name> Data Hub`, open to nobody but the owner, and nothing else in their Lark changes.
2. **The state file lives outside the vault and outside `~/Documents`:** `~/.my-second-brain/registry-state-<business_tag>.json` (the folder session memory already uses; `mkdir -p` it). ⭐ Outside `~/Documents` because the daily backup that runs later runs as a background job, and macOS does not let a background job read `~/Documents`. Record the absolute path as `registry_state:` before running anything.
3. **Build:** `python3 "<payload>/scripts/registry/registry.py" --profile <lark_profile> --lark-bin <lark_bin> create --company "<business_name>" --state "<registry_state>" --plan <lark_plan>`. `--plan` writes Step 10.5's `lark_plan:` into Registry Info's `Lark plan` cell, the one place every machine reads the plan (a Gate bot ignores its record lines on `starter` or `unknown`); when the plan later changes, `registry.py plan --state "<registry_state>" --set <the new plan>` writes it and reads it back, beside `lark_plan:`. Its first line names the company tenant and the person it acts as: if that is not this owner, stop. A `STOPPED` or `FAIL` line is followed by a `Next:` line; do exactly that, and ⛔ never say the Bases are built until the check below passes. A state file already marked complete means this was done before: skip straight to the check (`create` refuses a finished registry anyway).
4. **Read it back:** the same command with `check --state "<registry_state>"` in place of `create ...`, then `tables --state "<registry_state>" --plan <lark_plan>`. Record `registry_check:` as one inline mapping: the check's exit code and the number of tables the Table Registry lists, `{exit: 0, tables: 0}`. ⛔ Do not tick this step on a non-zero exit.
5. **The time zone.** Lark keeps every date, and "today" and "tomorrow" in a view, in each Base's own time zone, and a new Base has none set, so it behaves as UTC: for a Malaysian business a "due tomorrow" view is wrong from midnight to 8am. Read the zone this computer is set to (`readlink /etc/localtime`, the part after `zoneinfo/`, such as `Asia/Kuala_Lumpur`) and say it back in one line: "Your Lark dates will follow `<zone>`, the time zone this computer is set to. Right?" A different answer replaces it. Then `python3 "<payload>/scripts/registry/registry.py" --profile <lark_profile> --lark-bin <lark_bin> time-zone --state "<registry_state>" --set <zone>`; it sets both Bases and reads them back.
   - Exit 0 ends with `TIME ZONE: both Bases read back <zone>`: record `lark_time_zone: <zone>`.
   - **exit 3** (lark-cli refused the change): the owner sets it by hand, in plain words: "Open `<business_name> Data Hub` in Lark on your computer, click the `⋯` at the top right, open the Base's settings, and set **Time zone** to `<zone>`. Then do the same in `<business_name> Registry`." Then run the same command without `--set` (it only reads) and record `lark_time_zone:` only when both lines show `<zone>`.
   - Exit 1 or 2: show its own line and its `Next:` line, word for word. ⛔ Never record `lark_time_zone:` from what was asked for, only from a read-back.
6. **Say what it found, in plain words** (from the check's own output, not from this paragraph): the two Bases by name, and that both are closed (no link opens them, nobody outside the company can be invited, and only people with full access can share, copy, download, export or print them), read back just now. The Table Registry has no tables yet, because Station 6 builds them. Lark put one empty table called `Table` into the Data Hub; Station 6 removes it once the first real table exists.

**A joiner** builds nothing here. In place of items 1 and 3, after the state file's path (item 2) is recorded:

- Read the ticket: `python3 "<payload>/scripts/registry/org.py" --profile <lark_profile> --lark-bin <lark_bin> read-ticket --ticket <the ticket file> --state "<registry_state>"`. Exit 0 `JOINED`: go on. **Exit 3**: Lark refused this login the registry: stop, and say "Ask <the Chief> to share the registry with you; nothing was created." **Exit 2**: the ticket is for someone else, another company, or a registry that is not there: stop and say which, in their words, and ask the Chief for the right ticket. **Exit 4**: the registry runs another schema version: install the matching release first. A `WARNING` line (the Operations Base, or the Chief's account) does not stop the station; Step J1 or J2 of the join reference reads it again.
- Item 4 runs as written. Item 5: the time zone is the Chief's to set; run the same command without `--set` (it only reads) and record `lark_time_zone:` from the `Registry` line it reads back (the `Data Hub` line may say it is not readable with this login until the Chief puts them in a role; that is expected). ⛔ Never `--set` it. Item 6: say what it found as a joiner: the registry and Operations read with their own login, nothing created; the Data Hub opens to them when the Chief puts them in a role.

### Step 7.9 E: Wiring check, Station 5

Run the checks the spec's list labels **Station 5**, by name: `registry-reads-back` and `progress-keys-match-spec`. ⛔ **Refer to each by its name, never by its number, and never by a count of them.** ⛔ **Do not re-run any earlier station's checks.** Every check writes its own line under the same `## Wiring check` heading, in the shape Step 7.9 A gives.

### Step 8 E: Station 5 close

Write `setup_station: 5` into `bootstrap-progress.md`, then the close. Same shape, same three disciplines, reference text below.

> **Station 5 is done: your company's Lark is connected.**
> In your Lark now: `<business_name> Registry` and `<business_name> Data Hub`, closed to everyone but you and read back. The Table Registry lists `<n>` tables.
> Open Lark on your phone, find `<business_name> Data Hub`, and look at it. That is where your records go.
> Station 6 builds the tables your SOP needs. Continue now?

`<n>` is the count `registry_check:` recorded at Step 10.9; ⛔ not a fresh count.

**A joiner's close** says the same with their company in place of "your company": "You joined `<company>`: its registry and Requests read with your own login, and nothing was created." and ends: "Next, your wiki subtree and your Requests (the join reference's Steps J1 to J3, in place of Station 6). Continue now?"

## Station 6: The tables

Opening line: "Layer 2, Station 6: the tables. It builds the tables your SOP needs in your Data Hub, and their backup. Next, layer two is complete; layer three opens the day a second person joins."

**A joiner** (a state file read from a join ticket) does not run Station 6: building a table takes full access to the whole Data Hub, which no Lead gets. Their Station 6 is the three steps in [../references/join-a-company.md](../references/join-a-company.md), Part 2 (Step J1 to Step 8 J), resumed by its `### Step` headings the same way, and its close writes `setup_station: 6`.

⭐ **Station 6 lives in its own file: [../references/station-6.md](../references/station-6.md). Read it whole and follow it**: it designs and builds the tables the first SOP needs, registers each one in the Table Registry, asks of each whether its writes need approval, and sets up the backup. Its steps, its wiring check and its close (which writes `setup_station: 6`) are written there, and the resume rule at the top of this file reads its `### Step` headings the same way it reads this file's. ⚠️ If that file is not in this payload, Station 6 has not shipped in this version: say so in one line and stop at Station 5.

## After setup: a second person joins (an add-on)

⭐ **The company layer lives in its own file: [../references/go-organization.md](../references/go-organization.md).** It opens only when the owner says a second person is joining (or says yes to Station 6's close offering it), never on a guess. Read it whole and follow it: its four checks come first, and its `### Step` headings are ticked under their own `## Organization` heading in `bootstrap-progress.md`, never mixed into the stations' lines. It only adds to what Stations 5 and 6 built, and never rebuilds it.
