# wiki-sync

Pushes the publishable layers of a second brain (an Obsidian vault) one way into a team wiki as a read-only mirror. Lark is the first provider; a `fake` provider exists for tests. The push runs at a session's closeout; this script does the mechanical part: decide what changed, convert each note to the wiki's document XML, create or overwrite the page, read it back to verify, close its link sharing and read that back, hand its Lark owner to the Chief's account and read that back, and record state in a manifest inside the vault.

Standard library only, Python 3.9 or newer. Lark calls go through `lark-cli` (verified against 1.0.97) as the logged-in user.

## Two layouts

- **audience** (the default from 0.2): one subtree root per brain, audience folders directly under it (`Whole company`, a department by name, `Management only`), and the mirrored vault folders under each audience folder. A note names its audience in its frontmatter (`audience: Whole company`, `audience: Sales`, `audience: management`); a note that names none lands in `Management only`, the narrowest. A Gate bot is shared one audience folder; the auditor is shared the root.
- **flat**: what 0.1 wrote, one folder node per root directly under the space root. A manifest with no `layout` key reads as flat, so a vault connected before 0.2 keeps every address. Link sharing and the Lark owner are handled the same way in both.

## Rules the code holds

- **Link sharing is closed after every create or overwrite, and read back.** Lark makes every new wiki page readable by anyone in the organization who has the link, children included, whatever the parent says. The subtree root is the first node closed. A close that does not read back as `closed` fails that page: it is not recorded as pushed and the next push tries again.
- **The Lark owner moves to the Chief's account** (`--chief-id`) right after the node is closed and read back. The page author keeps edit, so later pushes still overwrite, but can no longer reopen link sharing or delete the page. From then on the page author cannot even read the node's link sharing (Lark answers `1063002`); the manifest records such a node as `held`, and its sharing is checked only by the Chief's own weekly sharing sweep (the auditor reads pages, never sharing: it reads only the day of that sweep). The Chief's own brain sets no `--chief-id` and every node stays `self`.
- **Nothing deletes a wiki page**. A note that left the layers is archived with `--archive-removed`: moved out of the audience folders into the subtree's `Archive` folder (shared with no Gate bot), titled `Archived · ...`, a banner on top, its own app shares removed, its address unchanged. `--delete-removed` is the 0.1 name and archives too. A new page that fails its read-back keeps its node with an empty fingerprint, and the next push fills the same node in.
- **No company index page** is built or kept: each person's index is Lark's own Shared With Me, the subtree tree and search.
- **Brain Registry is a soft gate.** With `--registry-base`, a push first reads Brain Registry through `scripts/registry/registry-schema.json`; the row whose `Subtree root` holds this subtree root's token with `Status` `Left` stops the push before any write (exit 6). An unreadable registry, or no row, is logged and the push goes on: the hard stop is the Chief taking back edit rights in Lark.

## State

`<vault>/99_Meta/wiki-sync.md` is the manifest: a small frontmatter (provider, space, base url, binary, page author's name, roots, layout, subtree root, Chief's open_id, registry Base, dates) and tables: folders (the subtree root and audience folders as sentinel rows `<subtree root>` and `<audience folder>`), pages (vault path, node token, url, fingerprint, push date, audience, link sharing, Lark owner), and, when they hold anything, adopting, archived and app shares. It carries no `type:` key on purpose: it is machine state, not a document. The tool rewrites it whole after every successful step, rows sorted. ⛔ Never hand-edit a row.

## Verbs

```
python3 wikisync.py law <vault>
python3 wikisync.py init <vault> --provider lark|fake --profile P --space-id S --base-url U --roots a,b,c --owner-name NAME
python3 wikisync.py set-profile <vault> --profile P
    [--layout audience|flat] [--subtree-root TOKEN | --subtree-title TITLE] [--chief-id OPEN_ID]
    [--registry-base BASE_TOKEN] [--lark-bin PATH] [--force]
python3 wikisync.py add-root <vault> --root <vault-relative folder>
python3 wikisync.py plan <vault> [--json]
python3 wikisync.py convert <vault> <file> [--stdout]
python3 wikisync.py push <vault> [--dry-run] [--only <vault path>] [--archive-removed] [--if-due HOURS]
python3 wikisync.py verify <vault>
python3 wikisync.py share-app <vault> --app-id cli_... --on root|<audience> [--perm view|edit]
python3 wikisync.py adopt <vault> --node TOKEN_OR_URL --as <vault path> [--from NAME] [--chief-approved-widening]
python3 wikisync.py pull <vault> --node TOKEN_OR_URL
python3 wikisync.py retire <vault> --node TOKEN_OR_URL
```

- `law` finds the publishable-layers law in `<vault>/99_Meta/structure-doctrine.md` by its words, not its number: the numbered item in §4 whose bold opening names "publishable layers". Prints `law N: <opening>` and the law's text, or exits 5 with the reason.
- `init` refuses with exit 5 when `law` would, or when the law cannot be read as a list of folders (no backticked publishable folder before a private-list sentence such as "Everything else is private by default and stays home"). It refuses with exit 1, writing nothing, when any `--roots` entry is not at or inside a publishable layer the law lists before that sentence, or holds another entry. Otherwise it writes the manifest; refuses to overwrite one unless `--force`. With `--provider lark` it refuses without `--profile`: the profile is recorded as `lark_profile` and every lark-cli call carries `--profile <it>`, so a push never acts as whichever login is active on the machine. A manifest without one refuses every Lark call until `set-profile` records it (once; it never switches profiles). `--subtree-root` takes a node token, a `/wiki/` link, or Lark's `[url](url)` form of one, reduces it to the token, and refuses anything else. `--subtree-root` takes a root the Chief made and shared to this person (company mode); without it the first push creates one titled `--subtree-title` (default `<owner name>'s brain`) under the space root.
- `plan` lists every `.md` under the roots (recursive), skipping notes with `status: empty` and anything dot-prefixed, and classes each as new, changed, unchanged, removed (in the manifest, gone from disk) or adopting (queued by `adopt`). Fingerprint = first 12 hex of sha256 over the file bytes.
- `add-root` adds one publishable layer to a connected vault's roots (the fifth, `01_Assets/Company-Policies/`, on a vault connected before its law named it). It refuses a folder that is not there, one not at or inside a layer the vault's publishable-layers law lists as publishable (a room in its private list, such as `Employees/`, is refused although the law names it), and one inside or around a root already recorded; it never touches the pages already pushed.
- With `99_Meta/knowledge-assignment.md` (the knowledge map's `pull`), `plan` and `push` list a page under a folder handed to someone else as `skipped` and leave it out (never pushed, archived or moved), and a new or changed page outside every folder in `my_folders` as `outside`: it still goes up, and `push` files one Request to the Chief through `scripts/registry/org.py request-raise` (Kind `Knowledge CR`, a fixed `--ref`, so never a second while one is open; the registry state named by the file's `registry_state:`). In the Chief's own brain (no `founder_open_id`) it is only listed. A Request that cannot be filed is a warning; the push is never blocked.
- `push --if-due HOURS` pushes only when the last good push (`last_good_push`, written by every whole push with nothing failed) is older than HOURS and the plan has a new, changed or adopted page; otherwise it prints one `NOT DUE:` line and exits 0 without calling the provider. Session open runs it with 20.
- Only one computer pushes: the first whole push with nothing failed records this computer's local host name (`scutil --get LocalHostName`) as `push_machine` in the manifest. A push from any other computer (with or without `--if-due`, dry runs too) prints one `NOT THIS COMPUTER:` line naming both and how to move the key, pushes nothing and exits 0. A vault kept on two computers through Obsidian Sync would otherwise push from two copies of the manifest and make duplicate pages.
- After a push that sent at least one page with nothing failed, the subtree root page (audience layout) is overwritten with one line, `Last good push: <YYYY-MM-DD HH:MM> · <n> page(s) · written by wiki-sync`: the Chief's knowledge map reads each brain's last push from it with one fetch. A stamp that fails is logged, never a failed push.
- `convert` prints the DocxXML for one note, wikilinks resolved through the manifest.
- `push` re-secures any folder node whose last read-back was not right, then creates the folder chain as needed, reserves a node for every new page first (so links between pages pushed in the same run resolve), moves adopted pages in, overwrites new and changed pages, and after every write reads the page back for the fingerprint line, closes and reads back link sharing, and hands the Lark owner over. A changed note whose `audience` changed is moved to the new audience folder first, and the apps shared on the page itself are removed. Removed pages are listed, and archived only with `--archive-removed`. Every write is logged to stderr in one line.
- `verify` re-reads every node: each page's content for its fingerprint (drift), and every node's link sharing and, with a Chief configured, its Lark owner. A node the Chief's account owns counts as held, not as a failure.
- `share-app` shares the subtree root (for the auditor) or one audience folder (for a Gate bot) with an app, as `container` (the node and every page under it, later pages included), and records it so a page moved in later gets the same access. It takes an App ID, never a secret.
- `adopt`, `pull`, `retire` are the hand-over verbs; see below.

## Hand-over

When someone leaves, the Chief freezes their subtree in Lark and marks Brain Registry; nothing in that subtree moves on the day. The successor routes it page by page, one Requests row each:

- **Take it over:** `pull` writes the page back as markdown into the successor's `00_Inbox/re-home/` (family read off the wiki folder, audience off the audience folder, page author as `received_from`, the review date kept, everything else marked `TO FILL`). The successor reads it, fixes it and moves it into a layer; the AI never fills the frontmatter in. Then `adopt --node ... --as <that note>` queues the old page. **The node moves at the successor's next push, not before**: under their own audience folder, same tokens and same address, the apps shared on the page itself removed and the recorded shares of its new folder and the root applied again, and the note pushed over it. A node with anything under it that is not yet routed waits: a parent moves last. An audience wider than the page had (management to a department, a department to another or to the whole company) is refused unless `--chief-approved-widening`. ⚠️ Adopt the page before the next push: a note in a layer that is neither pushed nor queued is pushed as a new page.
- **Retire it:** `retire --node ...` archives the page in place: titled `Archived · ...`, a banner on top, its own app shares removed, never moved, never deleted.
- **Hand it to someone else:** nothing here; that person runs the same verbs.

## Exit codes

| code | meaning |
|---|---|
| 0 | clean |
| 1 | usage problem (manifest exists, bad path, a page not in a layer yet, widening without the Chief) |
| 2 | at least one read-back failed (content, link sharing or Lark owner), or drift found (verify) |
| 3 | provider error: binary missing, not logged in, command refused |
| 4 | not connected: no manifest in the vault |
| 5 | no publishable-layers law in the vault's doctrine (`law`, `init`), or one that cannot be read as a list of folders (`init`, `add-root`) |
| 6 | Brain Registry marks this brain Left (`push`) |

## What the converter emits

Only tags from the DocxXML reference: `p`, `h1` to `h6`, `b`, `em`, `del`, `code`, `pre`, `a`, `ul`, `ol`, `li` (with `seq`), `checkbox`, `table`/`thead`/`tbody`/`tr`/`th`/`td`, `blockquote`, `callout`, `hr`, `br`, `i`. No `<title>` element: the page title is set on the node, and an overwrite carrying a title would rename it. First block is the mirror header (page author, review date, source line), last block is `Published <date> · fingerprint <12 hex>`, which is what push and verify look for in the read-back. Frontmatter is stripped; `owner` names the page author, and `last_verified`, else `updated`, is the review date; a note with neither says `Reviewed: not yet reviewed`, never today's date. Callouts keep only `p`, `ul`, `ol` and `checkbox` children; a table or code fence inside one is emitted right after it.

## Provider contract

An adapter implements `do_create_node`, `do_overwrite`, `do_read_back`, `do_rename`, `do_resolve` (title, parent, Lark owner), `do_close_link_sharing`, `do_read_link_sharing`, `do_transfer_owner`, `do_move`, `do_share_app`, `do_unshare_app`, `do_app_members`, `do_children` and `do_registry_rows`, and raises `ProviderError` with `fatal` (stop the run) or `denied` (this identity may not do that to this node). There is no public delete.

## Tests

```
cd scripts/wiki-sync && python3 -m unittest discover -s tests -v
```

The fake provider keeps nodes in memory and, when given a directory, mirrors each page's XML to `<dir>/<node_token>.xml` and persists its node table and registry rows to `<dir>/state.json`. It models what the company layer depends on: every new node born `tenant_readable`, the pusher owning what it creates, link sharing and a second transfer refused once the owner is someone else, seeded nodes for a leaver's subtree, direct app members, and moves. Running the CLI with `--provider fake` uses `$WIKISYNC_FAKE_DIR` or a per-vault folder under the system temp directory.
