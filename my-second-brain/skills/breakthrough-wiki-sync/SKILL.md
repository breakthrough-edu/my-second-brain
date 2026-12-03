---
name: breakthrough-wiki-sync
description: >
  Mirror the publishable layers of the owner's second brain into a team wiki,
  one way, read-only for the team: SOPs, methodology, IT systems, company
  policies and the own brands' assets, nothing else, pushed at a session's
  closeout and at Session open when due, never by a background process. Off until the owner connects a wiki. Use when the owner
  says "connect my company wiki", "connect a team wiki", "sync my wiki",
  "publish to the wiki", "push my SOPs to the wiki", "what gets published",
  "is the wiki up to date", "disconnect the wiki", 接 wiki, 同步 wiki, 发布到知识库,
  团队要看 SOP, or asks why the team's wiki is behind the brain. Lark is the
  first provider; the rules read the same for any other. NOT the calendar
  connection (that is the owner's command-base skill), NOT the company data
  hub (records live in the systems that produce them), and NOT a writer of
  the pages themselves: it publishes what has already graduated.
---

# Breakthrough Wiki Sync

**The one job: the second brain is the source, the wiki is a mirror, and the mirror never writes back.**

The owner's brain holds the company's shared knowledge in the layers that are written for the team to read (doctrine §4, the publishable-layers law: `03_SOP/`, `04_Methodology/`, `01_Assets/IT-Systems/`, `01_Assets/Company-Policies/` and each own brand's assets in a vault built on the current template). The team cannot read a vault. This skill carries those layers into a team wiki as read-only pages, one page per note, same tree, and keeps them current: every time a session closes out, what changed in those layers goes up, and a Session that opens more than 20 hours after the last good push sends what is waiting. A change the team wants goes to the page's author, who writes it into the brain (in a company, as a knowledge CR through a Gate bot; staff never touch the wiki); then the next push carries it up. One page author per page, one direction, no drafts.

⭐ **It sleeps until the owner connects a wiki.** Nothing is offered at setup, no background job and no watcher is installed: the push happens at closeout, and at Session open only when it is due (`push --if-due 20`, run by the command base's Session open). The brain knows the rule from day one (the law names the layers whether or not anything is mirrored); the mirroring itself starts the day the owner asks for it, and it stops the day they say "disconnect".

## Read first, every time

1. `99_Meta/structure-doctrine.md` **§4, the publishable-layers law**: which layers are publishable in this vault, what a page there may say, and whose name and which date go on it. ⭐ **Find it by its words, never by its number:** run `law` (below), which prints the §4 law whose bold opening names the publishable layers and the number it holds in this vault. Vaults number §4 differently (a law the owner added earlier can hold the slot the product template gives this one), so a number quoted from the template or from another vault can point at a different rule here. Exit `5` means this vault has no such law: see "When the vault has no such law". ⛔ Read at the time, from the vault. Never a list quoted here: the owner's law may name a room this file does not know.
2. `99_Meta/structure-doctrine.md` **§7, the five exits**: why a page in those layers is already reviewed, which is why this skill pushes without asking page by page.
3. `99_Meta/bootstrap-progress.md`, key `wiki_provider:`. Absent or `none`: not connected, see "Connect". Anything else: connected, see "Push".
4. `99_Meta/wiki-sync.md`, the manifest: provider, space, roots, layout, subtree root, the Chief's account, and one row per node already published (its token, its url, the fingerprint last pushed, its audience, its link sharing and its Lark owner as last read back), plus pages queued for hand-over and pages archived. It is a machine state file and carries no `type:`; the tool below owns it. ⛔ Never hand-edit a row.

## The tool

Everything mechanical lives in this payload at `scripts/wiki-sync/wikisync.py`. Resolve the running skill's folder the way the setup mode does (via a global install it is `~/.claude/skills/my-second-brain/`, resolved at runtime); call that folder `<payload>`. ⛔ If `<payload>/scripts/wiki-sync/wikisync.py` is not there, the installed `my-second-brain` is older than this skill (the tool ships from `v4.6.0`): say so, point the owner at the product's update route, and stop; do not look for the script anywhere else. The company verbs below (`share-app`, `adopt`, `pull`, `retire`, the audience layout) ship from wiki-sync `0.2.0` (`wikisync.py --version`). The verbs, every one read-only on the vault except for the manifest and `pull`'s one draft in `00_Inbox/re-home/`:

```bash
python3 "<payload>/scripts/wiki-sync/wikisync.py" law "<vault>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" init "<vault>" --provider lark --profile <lark_profile> --space-id <S> --base-url <U> --roots <a,b,c> --owner-name "<name>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" set-profile "<vault>" --profile <lark_profile>
python3 "<payload>/scripts/wiki-sync/wikisync.py" add-root "<vault>" --root <vault-relative folder>
python3 "<payload>/scripts/wiki-sync/wikisync.py" plan "<vault>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" push "<vault>" [--if-due 20]
python3 "<payload>/scripts/wiki-sync/wikisync.py" verify "<vault>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" convert "<vault>" "<note>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" share-app "<vault>" --app-id <cli_...> --on root|"<audience>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" adopt "<vault>" --node <token or url> --as "<vault path>" [--from "<name>"]
python3 "<payload>/scripts/wiki-sync/wikisync.py" pull "<vault>" --node <token or url>
python3 "<payload>/scripts/wiki-sync/wikisync.py" retire "<vault>" --node <token or url>
```

`law` finds the publishable-layers law by its words and prints it, or exits `5`; `init` runs the same check and refuses to connect without the law, and refuses every `--roots` entry the law does not list as publishable (it reads only the folders the law names before its private list, so a room the law keeps home, such as `Employees/` or `Clients/`, is refused even though the law names it) and two that hold each other; a refusal writes nothing. ⛔ `init --provider lark` also refuses without `--profile`: the lark-cli profile of this company, the `lark_profile:` value in `99_Meta/bootstrap-progress.md`. It is recorded in the manifest and every later call carries it, so wiki-sync never acts as whichever login is active on this computer (another company's, on a machine with two). A manifest written before this rule has no profile: every verb then refuses before calling Lark, and `set-profile` records it once (it never switches a vault to another profile). `add-root` adds one publishable layer to a vault connected before its law named it (the fifth, `01_Assets/Company-Policies/`): it refuses a folder the law does not list as publishable (the same reading as `init`), one that is not there, and one inside or around a root already recorded. `plan` says what would go up (new, changed, unchanged, removed, adopting). `push` converts each new or changed note, creates or overwrites its wiki page, **reads the page back and checks it carries the fingerprint of what was pushed, closes the page's link sharing and reads that back, and hands its Lark owner to the Chief's account and reads that back**, and only then records it in the manifest. `verify` re-reads every published node: content drift, link sharing, and the Lark owner. `convert` shows one note's converted form, for a look before a first push. `share-app`, `adopt`, `pull` and `retire` are the company verbs (see "Company mode" and "Hand-over"). Exit codes: `0` clean, `1` a usage problem (for example `init` on a vault that already has a manifest, which is the reconnect case), `2` a read-back failed (content, link sharing or Lark owner), `3` the provider refused (binary missing, not logged in), `4` not connected, `5` this vault's doctrine holds no publishable-layers law, `6` Brain Registry marks this brain Left. ⛔ Never report a push by its exit code alone: read the summary line it prints and say that.

⭐ **A page keeps its address.** The first push creates the page under the node that mirrors its folder; every later push overwrites that same page, so links between published pages and the team's bookmarks never break. ⛔ Never delete and recreate a page to "refresh" it.

## Connect (the station, run once, only when asked)

**First, find the law.** Run `law`. Exit `0`: go on, and when you name the law to the owner, use the number it printed for this vault. Exit `5`: stop and go to "When the vault has no such law"; nothing below is explained, asked or recorded.

**Explain before you connect.** Three facts, in plain terms, before any question:

- **What goes out:** the publishable layers named by this vault's own publishable-layers law (the text `law` printed), read out loud by their real folder names, one line each. Every page there already passed through one of the five exits, so nothing goes out that the owner has not nodded through.
- **What never goes out:** the operator's desk, the work in flight, the personal wing, clients, vendors, employees, company documents, anything held for somebody else's company, and nothing a page may not say to the team (the law says it: no private, personal, client or student matter, no password, no transactional row). ⛔ The roots recorded at connect are the fence, each checked against the law's publishable list when it is recorded; the tool never reads outside them.
- **Who reads it:** each page sits in an audience folder (the whole company, a department, or management only) named by the note's `audience:` key; a note without one is management only. Every page is closed to link sharing, so only the people and bots that folder is shared with can open it. A change goes to the page's author, who writes it into the brain, and the next push carries it up. ⛔ Nothing ever flows from the wiki into the vault, except a page pulled at hand-over into `00_Inbox/re-home/` for a person to read.

Then one question: **which wiki?**

- **Lark / Feishu:** the first adapter, steps in [references/lark.md](references/lark.md). It ends with a space id, a base url, and the binary on PATH or its full path.
- **Another tool:** say plainly that no adapter exists for it yet, record nothing, and point at the provider contract below so the owner knows what one would need. ⛔ Do not improvise an adapter through a generic API in the session.
- **Not now:** record `wiki_provider: none` in `99_Meta/bootstrap-progress.md` and stop. Offer once, never nag.

**On a provider:**

1. Ask once whose name goes on every page as its page author (the law says: the brain's owner; a company with several brains has one page author per page). That is `--owner-name`. In a company, also take from the join ticket (never guess): the subtree root the Chief made for this brain (`--subtree-root`), the Chief's account open_id (`--chief-id`, not set in the Chief's own brain), and the registry Base token (`--registry-base`). The Chief's own brain and a one-person company leave `--subtree-root` out: the first push makes the root.
2. Read the publishable roots off the publishable-layers law for this vault, as vault-relative paths, and show them. Those are `--roots`. The law names the brand layer as a pattern (`<Brand>-Brand-Assets/`) and keeps out brand assets held for somebody else's company, so list `01_Assets/` for every `*-Brand-Assets/` folder and confirm with the owner which are their own brands; the others stay home. `01_Assets/Company-Policies/` is made the day the first policy is written: list it when it is there; when it appears later, `add-root` adds it (also the way a vault connected before the law named it takes it).
3. Run `init`, with `--profile <lark_profile>` (and `--lark-bin <lark_bin>` when setup recorded one) read from `99_Meta/bootstrap-progress.md`. It writes `99_Meta/wiki-sync.md` and refuses to overwrite one that exists (a reconnect reuses it, so published pages keep their addresses).
4. Run `plan` and read the count out loud: this is the first push's size. A vault whose layers are still stubs pushes nothing, and that is a correct result rather than a problem to fix.
5. Run `push`. Report its summary line.
6. ⭐ **The acceptance, and it is not optional:** change one line in one published note (the owner picks the line), run `push` again, and open that page through the url recorded for it in `99_Meta/wiki-sync.md`, in a browser. The line is there, or it is not. ⛔ A CLI fetch proves the content; only the browser proves the address (a wrong base url pushes green, see the adapter reference). `wiki_provider:` is recorded only after the owner has seen the line in the wiki; a connection that has not moved one real line is not connected, however green the exit codes were. If it was a test edit, put the line back and push once more, so the team never reads the test line: a page is what its last push made it.
7. Record in `99_Meta/bootstrap-progress.md`: `wiki_provider: lark`, `wiki_space_id: <S>`, `wiki_connected_on: <date>`, and `wiki_lark_bin: <path>` only when the binary is not on PATH. ⛔ Nothing is written there before step 6 passed.
8. Say what the tool did and did not do about access. It closed link sharing on every node it made, the subtree root first, read each one back, and handed each node's Lark owner to the Chief's account. It did not make anyone a member of the space, and it never will: readers reach a subtree only through what is shared to them. In a company, each Gate bot is shared its audience folder and the auditor the root, with `share-app` (the steps that install them call it); a person (a Lead reading another brain, say) is shared a folder by the Chief in Lark. The adapter reference says where those settings live.

## Push (every closeout, at Session open when due, and on "sync my wiki")

When `wiki_provider:` names a provider, the closeout skill (`breakthrough-session-report`) calls this step after its backstops and before it writes the baton. The owner saying "sync my wiki" runs the same step outside a closeout. ⭐ **Session open runs `push "<vault>" --if-due 20`**: it pushes only when the last good push (`last_good_push:` in the manifest, written by every push with nothing failed) is more than 20 hours old and `plan` has a page waiting; otherwise it prints one `NOT DUE:` line and exits `0`. On a computer other than the one recorded as `push_machine:` in the manifest it prints one `NOT THIS COMPUTER:` line, pushes nothing and exits `0` the same way. The same fail-soft rule as a closeout: a Session open is never held up for the wiki.

**With the knowledge map** (organization mode: `99_Meta/knowledge-assignment.md`, written by `breakthrough-knowledge-map`'s `pull` at Session open), `plan` and `push` read that file. A page under a folder whose topic was handed to someone else is `skipped`: never pushed, archived or moved by this brain again (the new owner takes it over with `pull` and `adopt`). A page outside every home folder of this person's topics still goes up as before, is listed as `outside`, and one Request goes to the Chief (a Knowledge CR through `org.py request-raise`, never a second while one is open); it never blocks the push, and a Request that cannot be filed is a warning only. In the Chief's own brain there is nobody to ask, so it is only listed. After a push that sent a page, the brain's subtree root page is rewritten with one line, `Last good push: <when> · <n> page(s)`: the Chief's knowledge map reads each brain's last push from it with one fetch.

1. `law`, then `plan`. If `law` exits `5`, do not push: see "When the vault has no such law". Otherwise say in one line what is going up: `N new, M changed`. ⛔ Not the list, unless the owner asks; the layers are already reviewed, and a closeout is two minutes.
2. `push`. Read its summary line and the names of any page that failed its read-back, and say those.
3. **Removed pages are listed, then archived, never deleted.** A note that left a publishable layer (moved, archived, deleted) shows as `removed` in the plan. Say so and ask once; on a yes, `push --archive-removed`: the page leaves the audience folders for the subtree's `Archive` folder, titled `Archived · ...`, its address unchanged, read by no Gate bot. ⛔ No session and no bot deletes a wiki page; only the Chief does, by hand (`--delete-removed` is the old name and archives too).
4. **Fail-soft at a closeout.** A push that cannot run (binary missing, login expired, network) is named in the session report's paragraph in one plain sentence and the closeout goes on. ⛔ Never block or delay a closeout for the wiki, and ⛔ never retry in a loop; "sync my wiki" tomorrow is the retry.

**"Is the wiki up to date?"** runs both `plan` (what the brain has that the wiki does not yet: new, changed, removed) and `verify` (what the wiki lost or somebody edited there: drift), and reports the two numbers; either alone answers half the question. **"What gets published?"** reads the law (through `law`) and the roots from the manifest and answers from them; when `law` exits `5`, the answer is that this vault's law does not name any yet. ⛔ Never from memory of an earlier session.

## When the vault has no such law

`law` exits `5` when §4 of this vault's doctrine holds no law whose bold opening names the publishable layers. It happens to a vault built before that law joined the product's template, and to one whose §4 was amended into other words. Without the law there is no fence: nothing in the vault says which layers the team may read, so this skill does not connect and does not push.

- **Say it plainly, in two sentences:** what is missing (this vault's own rules do not yet say which parts the team may read) and why that stops the wiki (pushing without that rule would publish behind a list nobody ruled on).
- ⛔ **Do not fill the gap from anywhere else**: not the folders the product template names, not this file, not another vault, not an earlier session. Do not run `init` (it refuses with `5` anyway), and record nothing in `99_Meta/bootstrap-progress.md`, not even `wiki_provider: none`, which records the owner's no and not a gap in the law.
- **Offer the one route:** the law is added through `breakthrough-vault-guardian`, as an amendment that lands only on the owner's yes. The proposal to start from is the template's own wording, the §4 law in `<payload>/templates/structure-doctrine.template.md` that opens "The publishable layers are written for the team to read", taking the next free number in this vault's §4. ⛔ Never renumber a law that is already there. Once the guardian has landed it, `law` exits `0` and "Connect" starts again from the top.
- **Already connected and the law has gone** (`law` exits `5` at a push): do not push, leave the manifest and every published page as they are, and say it in one sentence. At a closeout that sentence goes into the report's paragraph and the closeout goes on, the same as any other push that cannot run.

## Disconnect

"Disconnect the wiki": set `wiki_provider: none` in `99_Meta/bootstrap-progress.md`, say that pushes have stopped, and leave `99_Meta/wiki-sync.md` in place (a reconnect reuses the pages). ⛔ Do not delete the wiki pages: the team may be reading them, and taking them down is a decision the owner makes in the wiki, not a side effect of a flag.

## The converter, and what it owes a page

An Obsidian note does not survive a raw import into a wiki document: the frontmatter block turns into a heading, wikilinks and callouts turn into dead text, and angle brackets vanish. The converter in the tool owes every page these, and `convert` shows the result:

- the frontmatter stripped, and a first line in its place: page author, review date (`last_verified`, else `updated`, else "not yet reviewed", never today's date), and that the page is a read-only mirror whose changes go to the page author (the law says whose name and which date);
- every wikilink to a page that is also published becomes a real link to that page; a wikilink to anything unpublished becomes its plain words, with no brackets left;
- callouts become the wiki's own highlight blocks, tables stay tables, numbering survives a heading, checkboxes stay checkboxes, code stays code;
- an embedded image or attachment is named as not published rather than dropped silently;
- the last line of every page carries the fingerprint the read-back checks.

## The provider contract (vendor-neutral, so the logic reads the same for any wiki)

An adapter is one module under `scripts/wiki-sync/wikisync/providers/`. It must: create a node under a parent (folder or page, titled), overwrite one page's whole content with the converted document, read one page back as text, rename one page, read a node (title, parent, Lark owner), close a node's link sharing and read it back, hand a node's Lark owner to another account, move a node under another parent, share a node and everything under it with an app, list and remove the apps shared on one node, list a node's children, and read one registry table. It has no delete. Everything else (what is publishable, the tree, the audiences, the fingerprint, the manifest, when a push happens) is above the adapter and never varies by vendor. ⭐ **Lark is the first adapter and the only one shipped.** An owner on another tool gets the honest line above, not a half-built bridge.

## Company mode

When a company has more than one brain (the Chief's and each Lead's), every brain has one subtree in the same space, and the tool runs in the **audience** layout:

- **The subtree root** is made by the Chief for each Lead and shared to that Lead alone, edit, this page and its sub-pages; the Lead is never a member of the space. Its token comes on the join ticket as `--subtree-root`. Under it the tool makes one folder per audience the brain's notes name, and the vault's folders under each.
- **Audiences:** `Whole company`, a department by name, or `Management only`. The note says it (`audience: Sales`); no key means management only, the narrowest. A note whose audience changes is moved to the new folder at the next push, and the apps shared on the page itself are removed so only its new folder's sharing reaches it.
- **Link sharing** is closed and read back after every create or overwrite, the subtree root first, because Lark opens every new page to the whole organization. ⛔ This is the real fence; a push that cannot close a page fails that page.
- **The Lark owner** of every node moves to the Chief's account right after it is closed (`--chief-id`). The page author keeps edit and pushes as before, but can no longer reopen sharing or delete the page; `verify` reports those nodes as held and says plainly that it did not read their sharing (its open count covers only the nodes it read): the Chief's weekly sharing sweep is the check for those; the Auditor reads only that sweep's date.
- **Brain Registry is a soft gate:** with `--registry-base`, a push first reads this brain's row and stops (exit `6`) when it says Left. The hard stop is the Chief taking edit back in Lark; the gate only spares a leaver's computer a pointless push.
- **Apps:** `share-app --on "<audience>"` shares one audience folder with one Gate bot's app; `share-app --on root` shares the root with the auditor. Each is recorded, so a page adopted later gets the same reach. ⛔ An App ID only, never a secret; the archive folder is shared with no app.
- ⛔ **No index page.** Nothing here builds a company index or a contents page: each person's index is Lark's own Shared With Me, the subtree tree and search, which show only what was shared to them (tested in Lark).

## Hand-over (a brain's owner left)

The Chief freezes the leaver's subtree in Lark and marks Brain Registry; the leaver's pages stay where they are. The successor routes them one page at a time, each with its own Requests row; the session flow lives in the product's re-home reference, and these are the tool's three moves:

1. **Take a page over.** `pull --node <page>` writes it back as markdown into the successor's `00_Inbox/re-home/`, with the family and audience read off its wiki folders, the leaver as `received_from`, the review date kept, and every other key marked `TO FILL`. ⛔ The successor reads and completes it and moves it into a layer themselves; the AI never fills in the frontmatter. Then `adopt --node <page> --as "<the note's vault path>"` queues the old page, and **its node moves at the successor's next closeout push, not before**: same address, under their own audience folder, the apps shared on the page itself removed and their folder's shares applied again, their note pushed over it. A node with pages under it that are not yet routed waits; a parent moves last. ⚠️ Run `adopt` as soon as the note is in the layer: a push in between would publish the note as a new page beside the old one.
2. **Retire a page.** `retire --node <page>` archives it in place: titled `Archived · ...`, a banner on top, the apps shared on it removed, never moved, never deleted.
3. **Widening needs the Chief.** A successor may keep a page's audience or narrow it. A wider one (management to a department, one department to another, anything to the whole company) is refused unless the Chief said yes, and then `--chief-approved-widening` records it.

## What this skill is not

- **Not two-way.** It never reads a wiki page in order to change a note. The one reverse path is `pull` at hand-over, and it lands in `00_Inbox/re-home/` for a person to read, never in a layer.
- **Not the data hub.** Records (invoices, orders, attendance) live in the systems that produce them (doctrine §4, law 1); this moves pages, never rows.
- **Not a resident process.** No watcher, no background job, no daemon. The push happens when a session closes out, when a Session opens and the push is due, or when the owner says so, and at no other moment.
- **Not a writer of pages.** SOPs, methods, lessons and brand pillars are written by their own skills and nodded through by the owner; this skill meets them after that.
- **Not a judge of what is private.** The publishable-layers law and the roots are the fence; the owner wrote both. A sentence that should not reach the team should not be in a publishable layer at all.
