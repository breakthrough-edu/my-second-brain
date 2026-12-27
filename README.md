<p align="center">
  <img src="assets/hero.jpg" alt="My 2nd Brain: one vault, two wings, operated in plain conversation" width="100%">
</p>

# My 2nd Brain

**The one asset that stays yours no matter which AI model ships next quarter.**

A Claude Code skill that builds and runs a complete 2nd Brain for a business owner. It is one vault of plain markdown files on your own disk: your life in a personal wing, your business in a four-layer knowledge map. You operate it by talking to Claude Code, and you read it in Obsidian.

What you get:

- **A vault that is wired from the first day**: every room has a front desk, a dashboard, and a written law for where things go.
- **A daily driver named after your business**: say "morning", log a decision, ask how you onboard a new hire, say "compile" at the end of the day.
- **A memory that grows**: every AI conversation becomes searchable, and what a working session taught is written down when it closes. Nothing is kept until you approve the exact words.
- **Machines on guard**: a read-only inspector that sweeps the vault, a safety lock that blocks the one delete you cannot undo, and a guard that refuses a note filed against the law.
- **A road from one brain to a company system** (new in v5): your first SOP, your company's Lark, your Data Hub, and the bots in [breakthrough-company-os](https://github.com/breakthrough-edu/breakthrough-company-os).

## Install

```bash
npx skills add -g breakthrough-edu/my-second-brain -a claude-code codex -y
```

The `-g` is not optional: without it the install lands in the current project folder, and this skill has to sit at the user level to find its own payload. `-a claude-code codex` installs it for Claude Code and Codex only (without it, the installer tries every agent it knows and prints a failure line for one that cannot take a global install), and it has to come after the repo name.

Then open Claude Code and say:

> set up my second brain

Setup runs in stations, and every station ends with something to look at. Two stations in, you are looking at the dashboard of your half-built brain. The third puts the machine guards on. You can stop there and use it for as long as you like.

Already running it? See [Updating](#updating).

## Who it is for

- **You work alone.** The first three stations give you the whole 2nd Brain. Nothing else is needed.
- **You run a company (the Chief).** Three more stations take you from one brain to a company system. See [From one brain to a company](#from-one-brain-to-a-company).
- **You run a part of a company (a Lead).** Setup asks whether you are the Chief or a Lead joining one, and takes you down the joining path.

## The idea underneath

AI execution is cheap now. What is scarce is your judgment having a home.

When your business lives in one structured vault, any AI can give you real answers about your own operation. While the part that decides things lives in chat threads and one person's head, no model can help you, however smart it is.

So this skill does not try to be the smartest assistant. It builds the thing underneath the assistant: a knowledge base in plain markdown files, structured by written law, owned by you. Models keep changing. The data layer is just files on your disk, so your judgment is never locked into one AI vendor.

## Four modes

<p align="center">
  <img src="assets/modes.svg" alt="Four modes, one conversation: Setup once, Capture room by room, Distill weekly, Create-My-Jarvis once" width="100%">
</p>

**Setup** (six stations in two halves). The first half, in order: the foundation, the dashboard, the rest. It installs Obsidian if needed, builds the fully wired vault, offers an optional calendar connection so your morning brief sees the day's schedule, and generates a **personal command-base skill named after your business**. You install one skill, and it builds you another one that only fits you. The second half opens when you say "continue setup": your first SOP, your company's Lark, your Data Hub tables.

**Capture** (15 to 20 minutes for a first room, about 10 after that). Your Business Profile first, then one room at a time: clients, products, SOPs, whichever you pick. One question at a time, talking is fine, and there is a bulk lane when you already have material. Every session ends with one observation about your business you had not noticed, plus two good questions.

**Distill** (10 minutes a week). First the tidy pass: the inspector sweeps, then orphans, misfiled notes, stale maps and the week's rollup. Then the distillation pass: the AI reads what the week's session closeouts left behind and proposes what they add up to. You rule yes or no. Your methodology layer fills from your judgment, never from raw capture.

**Create-My-Jarvis** (a light tier in one 45 to 60 minute sitting, or a deep tier across three conversations). Interviews that give your AI a real character and a real understanding of who you are. A profile interview of ten questions writes down how you actually operate. A soul interview of eight beats has you author the character: its name, what it does first when you are stuck, what it must never do, and voice rules concrete enough to test a sentence against. "Be clear and concise" fails the gate. "Never open with 'Great question'. Tell me the risk before the plan." passes.

## The structure it builds

<p align="center">
  <img src="assets/structure.svg" alt="One vault, two wings: your life on the left, your business in four layers on the right, a shared spine in the middle, one constitution underneath" width="100%">
</p>

```
Your-Vault/
├── 00_Inbox · 01_Daily            shared capture + the one journal
├── 02_Command-Base/               the desk above both wings: Home, Decisions, Reviews, Resources, dashboard
├── 03_Personal-Wing/              your life: personal projects + six life rooms
├── 04_<Your-Business>-Business-Wing/     your business, four layers:
│   ├── 01_Assets                  what it is made of (clients, vendors, people, docs, systems, brand)
│   ├── 02_Work                    what is moving: every project in one of four lanes
│   ├── 03_SOP                     how things get done (starts empty, one process one note)
│   └── 04_Methodology             why you decide the way you do (fills from judgment only)
├── 98_Archive/                    retired things
└── 99_Meta/                       the constitution, templates, state
```

**Four lanes, and they are not departments.** A project goes to **Deliver** (work for a named customer), **Grow** (aimed at people who have not bought), **Run** (recurring upkeep that would exist even with zero growth), or **Build** (finite internal work that leaves the business different). You ask those four questions in order and the first yes wins.

## Day to day

After Setup, your daily driver is the command-base skill it generated for you.

| You say | What happens |
|---|---|
| "morning" | A brief: today's schedule (if a calendar is connected), tasks due, red flags, who you are waiting on, renewals coming up |
| "client X finally signed, closed at RM 4,500" | Captured on the spot, kept in a durable buffer, compiled into your daily note at end of day |
| "we decided to drop the entry-level package" | A structured decision record, filed in the Decisions room with its reasoning |
| "follow up with the printer on Friday" | A waiting-for task that resurfaces on its own |
| "how do we onboard a new hire again?" | Answered from your own SOP note. If the answer shows the SOP is stale, it is updated in the same move |
| "how did we fix this last time?" | Answered from your searchable session history, if session memory is installed |
| "compile" (end of day) | Finished work still marked open is listed for your yes, then the day's captures become one dated daily note |
| "weekly maintenance" | A short pass: the machine checkup, the Inbox and the memory file, in one report. You rule yes or no |
| "full maintenance" (about once a month) | Every check, then proposals for your methodology layer. You rule yes or no |

## Why it holds up

Note systems keep dying the same few deaths. Every opinionated choice here exists to dodge one of them.

| The usual death | What this system does instead |
|---|---|
| **Collect, never settle.** Capture keeps adding until the vault is a junk drawer you no longer trust. | A weekly Distill ritual: a read-only inspector scans first, then proposals, and you rule. |
| **One sorting logic for everything.** Life and business forced into one tree, so filing turns into guesswork. | Two wings, kept apart on purpose. |
| **Rules live in nobody's head.** Consistency dies the day you switch tools or models. | A written constitution inside the vault (`99_Meta/structure-doctrine.md`), a filing log, and an inspector that checks the vault against it every week. |
| **The AI writes your "insights".** Auto-generated methodology reads smart and belongs to no one. | `04_Methodology` starts empty and accepts only what you reviewed and approved. |
| **The vault becomes a shadow ERP.** Invoices and receipts flood in until maintenance collapses. | High-frequency rows stay in the systems built for them. The vault keeps pointers, exceptions and monthly snapshots. |

<p align="center">
  <img src="assets/loop.svg" alt="The weekly loop: capture, tidy scan, propose, you rule, the methodology layer grows, and your AI's answers get sharper week after week" width="100%">
</p>

Ten minutes a week is the whole price. The loop only compounds if a human keeps ruling, so nothing writes itself into your methodology layer, ever.

## It grows its own memory

<p align="center">
  <img src="assets/memory.svg" alt="The memory loop: sessions are the negatives, indexed and searchable; a closeout develops what one session taught; you approve the exact words; approved judgment is what the next session reads" width="100%">
</p>

- **Every conversation becomes searchable.** Session memory (optional, offered at setup, built for macOS) indexes Claude Code's own transcripts into a local full-text search database, so "how did we solve that before?" is answered from history. It reads the transcripts read-only, writes only its own database in `~/.my-second-brain/`, and has no network code and no background process. It answers when you ask and never speaks first.
- **What a session taught is written down when it closes.** Say "wrap up" and the session's lesson, the decision that was made but never written, the task that was finished but never closed, and a one-paragraph baton for your next session are put in front of you. Nothing reaches your methodology layer until you have seen the exact words.

## Machines stand guard

<p align="center">
  <img src="assets/guards.svg" alt="The guards: the inspector finds, the safety lock blocks, the frontmatter guard refuses; every arrow reports to one desk, only you rule" width="100%">
</p>

- **The inspector** (`scripts/checkup.py`): a read-only hygiene sweep over the whole vault, run before every weekly tidy. It never moves, renames or deletes a file.
- **The safety lock** (offered at setup, built for macOS): blocks recursive deletes aimed at your vault or your skills folder.
- **The frontmatter guard** (offered with it): refuses a note whose filename or frontmatter breaks your vault's law, at the moment the note is about to be created. It reads the law live from your vault, so it cannot disagree with the inspector.

One contract across all of them: machines find, block and propose. Only you rule.

## From one brain to a company

When you are ready, say "continue setup". The second half of Setup takes the Chief from one brain to a company system:

- **Station 4, your first SOP.** One process your company repeats, written as an SOP with a swimlane map, a Before (how it runs today) and an After (the way you decide it should run).
- **Station 5, your company's Lark.** Claude logs you in to your company's Lark with `lark-cli`, then builds two Bases there: the registry (what tables exist and who approves what) and the Data Hub (your company's records), with link sharing closed on both.
- **Station 6, your Data Hub tables.** A guided interview designs the tables your SOP needs, and a fresh session builds them from the plan it leaves.

After that:

- **A nightly backup** of the Data Hub tables where records are born, with their attachment files, to a folder you choose. Each copy is read back.
- **Diagnose and restore.** Say "diagnose" to check, read only, that the safety rules still hold. Say "restore" to get lost Lark data back, only on your yes.
- **A wiki for your team.** `breakthrough-wiki-sync` publishes your SOPs, methodology, systems, company policies and your own brands' assets to your company's Lark wiki, one way, by audience.
- **Going organization.** When the company grows past you, `references/go-organization.md` adds the company layer: requests and machine health, a Staff Roster, staff roles on the Data Hub, a knowledge map, and a join path for each Lead.
- **Machines.** Guides to register a Pipe, a Watcher, a Remote Port and a Gate bot, each with its own Lark app and only the access it needs. They run on the company side: **[breakthrough-company-os](https://github.com/breakthrough-edu/breakthrough-company-os)**, installed when a machine guide first asks for it.

In the company layer people are named by what they do: the **Chief** builds and owns the company's system, a **Lead** runs a part of it and has their own 2nd Brain, and **Staff** reach the company's records through its Lark bots and install nothing. A person's responsibility on a table is their **Duty**.

## What comes in the box

Setup installs these companion skills from this skill's payload, and `npx skills update` refreshes them with it. The registry is the [`my-second-brain/skills/`](my-second-brain/skills/) folder.

| Skill | What it is for |
|---|---|
| `breakthrough-project-consultant` | Thinks a project through before it is built and proposes the smallest set of working files it earns |
| `breakthrough-session-report` | Closes a working session: the lesson, the unwritten decision, the unclosed task, the baton |
| `breakthrough-method-builder` | Writes down how you did a kind of work as a Method, and composes Methods into a playbook when you say so |
| `breakthrough-vault-guardian` | Carries one change to your vault's law through every file that change touches |
| `breakthrough-vault-migrator` | Moves an old vault, an export from another tool, or years of loose folders into the vault. Your originals are never touched |
| `breakthrough-sop-builder` | Gets one process out of your head and into an SOP your staff can follow, with a swimlane map (Station 4) |
| `breakthrough-base-schema-design` | Designs your Data Hub tables in one guided interview (Station 6) |
| `breakthrough-wiki-sync` | Gives your team a read-only wiki mirror of the parts of your brain written for them. Asleep until you say "connect my company wiki" |
| `breakthrough-knowledge-map` | Lays out who in the company keeps which part of its shared knowledge |

Published separately, and installed by Setup's Station 3 on its own: **`breakthrough-brand-strategy`** (fills the brand pillar stubs Setup leaves empty), `breakthrough-llm-council`, `breakthrough-meeting-scribe`, `breakthrough-evaluator-agent`, `breakthrough-grill-me`, the dashboard skill from `breakthrough-database-skills`, `breakthrough-meta-performance-skills`, `breakthrough-content-engine` (which works in Chinese), `breakthrough-ask` (turns a rough question into a complete, sourced answer) and `breakthrough-help` (for when you are stuck mid-task: it says which kind of stuck it is and walks you out). Each also installs by hand with `npx skills add -g breakthrough-edu/<repo-name> -a claude-code codex -y` (the database one with `--skill breakthrough-database-to-dashboard` before `-a`, because its other skills already ride inside this one); on a 2nd Brain set up before they came with Station 3, say **"install more skills"**.

## Updating

```bash
npx skills update -g my-second-brain
```

An update changes the skill files only, never your vault. What each release changed, and what to do after updating, is in [CHANGELOG.md](CHANGELOG.md).

**If your vault was built before August 2026**, its shape differs from what the skill now builds. The skill does not check which version built your vault, and an update does not convert it: it works on the vault as it is, and asks you before creating any folder or kind of note your vault does not have yet. Nothing is changed or deleted, and this product does not convert an older vault to the new shape (`breakthrough-vault-migrator` brings material from somewhere else into a vault, which is a different job). Staying on your current version is a legitimate choice.

An update cannot switch on what Setup offered after your vault was built. Ask for the piece you want:

| Say | What it adds to your existing vault |
|---|---|
| "install the missing skills" | Companion skills that joined the box after your setup |
| "add the safety lock" · "set up session memory" | The machine guard or session memory |
| "upgrade my end of day" | The end-of-day reconcile in your command-base skill |
| "update my maintenance doorbell" | The current weekly doorbell |
| "connect my company wiki" | The wiki sync |
| "install more skills" | The workshop's other skills that Setup's Station 3 now installs, such as Ask, for the ones you do not have yet |
| "install markitdown" | The document converter, so a PDF, Word, PowerPoint or Excel file you bring in becomes notes |
| "upgrade my lessons" | Lessons that open with the moment they apply and say where each rule lives |
| "upgrade my dispatch" | The row in your command base that gives a session you start from it its project first |

If you run machines, update both repos together: `my-second-brain` first, then `breakthrough-company-os`.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- [Obsidian](https://obsidian.md) (free; the skill can install it for you). The dashboard is a plain HTML page the vault writes, so it needs no plugin.
- Python 3, for the inspector, the guards, the dashboard and session memory. macOS ships everything they need.
- macOS, Windows or Linux. The machine guards and session memory are built for macOS. On Windows and Linux, Setup tries each one and a probe on your machine decides whether it counts as installed.
- For the second half of Setup: a Lark account for your company, and Node.js with npm for `lark-cli`. Staff roles on the Data Hub need Lark Pro. Machines need a desktop Mac that stays on.
- English or 中文 interaction, your choice at setup.

### On Windows

- Use Python from [python.org](https://www.python.org/) (not Anaconda, whose SQLite lacks the FTS5 extension session memory needs). The Microsoft Store build also works.
- Run Claude Code on native Windows. WSL works too, but a vault on the Windows drive is 5 to 20 times slower from WSL.
- Run the session-memory tool with the interpreter named: `python "<skill>/scripts/session-history/sh" ingest` (use `python`, not `python3`). On first run it probes for FTS5 and tells you pass or fail.
- Your generated command-base skill is installed as a plain copy by default, so an edit to the vault copy reaches the live skill only when it is copied over again. The retrofit path handles that. A junction (`mklink /J`) is available when you ask, and Setup tells you the trade first.
- The safety lock is built for macOS. Setup tries to install it and probes it on your machine. If the probe fails, nothing blocks an accidental recursive delete of your vault or skills folder, so keep your own backups. That is also why the copy install is the Windows default: a copy cannot be followed into your vault.

## Honest boundaries

- Obsidian has no permission layers. If staff need a piece, export that piece, or publish it through the wiki sync.
- Not an ERP and not a CRM. Structured high-frequency data stays in the systems built for it.
- Early insights are observations, and the skill says so. Depth comes from months of captured judgment, not from week one.
- Nothing nags. Overdue maintenance, an uncompiled yesterday, the Create-My-Jarvis offer: each is raised once, then dropped.

## Repo layout

The skill payload lives in [`my-second-brain/`](my-second-brain/): modes, templates, references, scripts and the companion skills. That folder is what `npx skills` installs.

`dev/` holds maintainer tooling (acceptance scripts and fixtures). It is version controlled and never installed; [`dev/README.md`](dev/README.md) says what each script holds in place.

## License

MIT. Built and maintained by [Breakthrough EDU](https://github.com/breakthrough-edu).

This skill directs an AI agent running on your machine to read and modify your own files. Review what it proposes before approving it, keep backups of anything you care about, and note that everything here is provided as is, without warranty of any kind (see LICENSE).
