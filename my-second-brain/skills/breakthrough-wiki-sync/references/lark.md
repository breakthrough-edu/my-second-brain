# Lark / Feishu adapter

The first provider for `breakthrough-wiki-sync`. Pages go into a Lark **wiki space** (a knowledge base), one node per note, folder nodes mirroring the vault's folders. Everything goes through the official Lark CLI (github.com/larksuite/cli), the same binary the calendar connection uses, so an owner who connected a Lark calendar already has most of this.

## 1. The CLI

1. Install: `npm install -g @larksuite/cli`.
2. Configure app credentials: `lark-cli config init`.
3. Log in as the owner, with the company login's whole line: `python3 <payload>/scripts/registry/registry.py --profile <p> login-line --for chief` prints it (`--recommend` plus the drive permission read, the wiki and the contact read the registry schema's `founder_login` names). When Station 5 already logged this profile in (`lark_profile:` in `99_Meta/bootstrap-progress.md`), skip this step: that login is this one. ⛔ Never a bare `--recommend` login, and never a line naming only a missing scope: a re-login that grants anything new replaces the login's grants with exactly what it asks for, and the push would lose the wiki.
4. Verify it can see wiki spaces as the owner: `lark-cli wiki +space-list --as user --format json`. ⚠️ `--as user` matters: without it the CLI often answers as the app and lists the app's spaces, not the owner's.

If the binary is not on PATH, note its full path; `init` takes it as `--lark-bin` and the manifest keeps it.

## 2. The space

Two legal answers, and the owner picks:

- **An existing space** meant for the team: take its `space_id` from the `+space-list` output.
- **A new space:** `lark-cli wiki +space-create --name "<Company> Knowledge" --as user --format json` (user identity only; the create call does not accept the app identity). The result carries `space_id`.

⛔ Not the owner's personal library (`my_library`): the team cannot be given read on that, and the point of the space is that they can.

**The base url** is the tenant's wiki host, the part of any wiki link before `/wiki/` (for example `https://<tenant>.larksuite.com` or `https://<tenant>.feishu.cn`). Read it off any wiki link the owner has in that tenant (ask for one), or, with none at hand, off the `url` fields of `lark-cli drive +search --query "<any document title>" --as user --format json`. ⛔ `wiki +node-get` and `wiki +node-create` return no url, so there is nothing to read there. ⚠️ A wrong host still pushes green: the CLI reads only the token out of a `/wiki/<token>` url, so every write lands while every link the manifest records points at the wrong tenant. The acceptance step catches it only if the owner opens the page through the url in `99_Meta/wiki-sync.md`, in a browser, not through a CLI fetch.

## 3. Init, push, prove

```bash
python3 "<payload>/scripts/wiki-sync/wikisync.py" init "<vault>" --provider lark --profile <lark_profile> --space-id <S> --base-url <U> --roots <a,b,c> --owner-name "<name>" [--lark-bin <path>]
python3 "<payload>/scripts/wiki-sync/wikisync.py" plan "<vault>"
python3 "<payload>/scripts/wiki-sync/wikisync.py" push "<vault>"
```

Then the acceptance from the skill file: one real line changed in one note, pushed again, seen in the wiki. Only then is `wiki_provider: lark` recorded.

## 4. Access: what the tool does, and what stays a person's call

The tool makes no one a member of the space and never will. What it does to every node it makes (the subtree root first, then each audience folder, folder and page), right after each create and each overwrite:

- **Closes link sharing** (`drive permission.public patch --type wiki`, `link_share_entity: closed`, which Lark calls "only collaborators") and reads it back with `drive +permission-get-setting`. ⚠️ Lark creates every wiki page "people in the organization with the link can view", a child under a closed parent included; that default is why this runs on every node, every time.
- **Leaves copy, download and print at Lark's defaults, on purpose.** Anyone who can already open a page may copy, download or print it: these pages are written for staff to read. Link sharing stays closed. Lark does not let a single wiki page limit who may share it on, so whether a page can reach someone outside the company is decided by the tenant's external sharing setting. ⭐ **That setting is the company's fence:** a company that does not need it turns external sharing off in the Admin Console, and then no staff member can send any page to someone outside the company, whatever they can copy or download. The Chief decides it at go organization, Step O5.
- **Titles an SOP page `<file name> · <first H1>`**: a note whose frontmatter `type` is `sop` gets its file name (without `.md`) in front of its goal line, so people find it by the name they know; every other note is titled by its first H1 (the file name when it has none). The title changes when the note is next pushed with a change: an SOP pushed before this rule keeps its old title until it is edited.
- **Hands the Lark owner to the Chief's account** when `--chief-id` is set (`drive permission.members transfer_owner --type wiki`, the page author kept as edit, no notification) and reads the owner back with `wiki +node-get`. After that the page author still overwrites the page, but Lark refuses them its link sharing (`1063002`), its deletion and a second transfer; `verify` reports such nodes as held.
- **Shares with apps only when asked:** `share-app` adds an app to the subtree root (the auditor) or to one audience folder (a Gate bot) with `drive +member-add --member-type appid --perm-type container`, so pages created there later are covered too.
- **Moves** a page with `wiki +move --target-parent-token` (an audience change, or `adopt`); the tokens and the address stay, and the apps shared on the page itself are removed with `drive +member-remove` so the page answers only to its new folder's sharing.
- **Needs user scopes beyond the page ones** on the person's own app. Named so far: `docs:permission.setting:read` (reading link sharing back), `docs:permission.member:transfer` (the owner) and `docs:permission.member:retrieve` (listing the apps on a page). Changing link sharing and adding or removing an app need their write scopes too, and the soft gate needs read on the registry Base. A missing scope comes back as a refusal that names it: show it, do not retry.

What stays a person's call, made where they can see it:

- **The tenant's default link sharing** for new documents is changed by the Chief at setup (it is a tenant admin setting), where the Admin Console has that setting: on the free and Pro tenants tried so far, it did not, and a page made under a closed page was born open. The tool closes every node either way, and the Chief's weekly sharing sweep catches a page someone made by hand.
- **People:** a person reads another brain's folder only when the Chief shares that folder with them in Lark (Share, add the person or a group, "this page and its sub-pages"). ⛔ Not by making them a member of the space: a space member can edit every page in it.
- **Nobody edits the mirror.** An edit made in the wiki is overwritten by the next push. A change goes to the page author.

## 5. Things that look like failures and are not

- The first overwrite into a freshly created, still-empty page can come back with a warning `degrade_code=1011` ("no document changes") while the content did land. The tool reads the page back and trusts the read-back, not the warning.
- A callout's background colour and a custom emoji may come back as the defaults on read-back. Cosmetic.
- The tool deletes nothing. A removed note's page is archived (moved to the subtree's `Archive` folder in the audience layout, titled `Archived · ...`), and only the Chief deletes a wiki page, by hand.
- `verify` printing `held` for a node is not a failure: the Chief's account owns it, so the page author cannot read its link sharing. Only the Chief's own weekly sharing sweep reads it; the auditor never reads sharing, only the day of that sweep.

## 6. Things that are real failures

- `permission denied` or `missing scope` on any call other than a held node's link sharing: stop, do not retry, and show the owner the CLI's own hint (it names the scope or the console url). The usual cause is a login as the app instead of the person, or a subtree the person cannot write to.
- A link sharing read-back that is not `closed` after closing it, or a Lark owner that is not the Chief's account after the transfer: the tool fails that page (exit `2`) and the next push tries again. Say which page.
- A read-back without the fingerprint of what was just pushed: the tool leaves that page out of the manifest and exits `2`. Say which page; the next push tries it again.
