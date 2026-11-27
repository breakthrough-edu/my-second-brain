# Diagnose: are the safety rules still true here?

Read this whole file before the first step. The owner says "diagnose", "帮我诊断", "check my setup", or asks whether something they or their Claude Code changed is still safe. The release is a starting point, not a version to keep up with: owners adapt it to their own way of working. This asks one question, **are the safety rules still true on this computer**, not "how far is it from ours".

## Never, in the whole run

- ⛔ **Read only.** No write to Lark and none to the vault: the report is said in the conversation. No `run`, no `push`, no `set`, no `share`.
- ⛔ Never open a key, a login file, anything under a `state/` folder, or an environment file, and never print a secret. Never use SSH: the company computer's half is the Super Admin's own `./maint status`.
- A check that cannot run is reported as not checked, with why. It is never counted as a pass.

## 1. What changed from the release

`<payload>` is the installed `my-second-brain` folder. Find out which kind of copy it is:

- **A git clone** (`git -C <payload> rev-parse --show-toplevel` answers): `git -C <that folder> describe --tags --abbrev=0` names the release it is built on; `git -C <that folder> status --porcelain` and `git -C <that folder> diff --stat <that tag>` list what changed since, committed or not. A company that changes code keeps its own fork; this compares the fork with our release tag.
- **An `npx skills` copy** (not a git repository): make a shallow clone of the release into a temporary folder, `git clone --depth 1 --branch <tag> https://github.com/breakthrough-edu/my-second-brain <a new temp folder>`, then `diff -rq <temp>/my-second-brain <payload>`. The tag is the newest release (`git ls-remote --tags https://github.com/breakthrough-edu/my-second-brain`); when that shows our own later changes, try the release before it. Delete the temp folder at the end.

Leave out what the vault and setup write on purpose (generated skills live in the vault, not the payload). What is left is the list of changed files.

## 2. Which rule each change could break

| A changed file under | The rule it could break | Retest |
|---|---|---|
| `scripts/registry/registry.py` (`create`, `close-sharing`, `add-*`), the schema's `sharing` block | **A Base is born locked**: link sharing, external access, re-sharing, copy and download closed, and read back | `registry.py check`; the Chief's sharing sweep |
| `scripts/registry/org.py` (`share-to-app`, `SHARE`, `NEVER`, `staff-roles`), `registry.py share-to-app` | **Machines write only their own tables**: each app's share on each Base | `share-to-app` for each installed kind, read back; `registry.py check` |
| the schema's `line_grammar`, the Table Registry's Approval, the Machine Registry's Actions, `read_actions` | **Only after a press**: a machine writes only what its Actions name, an approval-covered write waits for the Approver's card | `registry.py check` (every Actions and Approval line must read) |
| the schema's `*_scopes` blocks, `logins`, `scope_check` | **Each app's permission list** | `registry.py scopes --for <app> --check-app` for each app this login owns; the backup's own scope check (`backup.py status`, `Scopes:`) |
| the schema's `*_keychain` blocks | **Keys only for the bot user**: each key in the bot user's own Keychain item, never a person's | the Super Admin's `./maint status` |
| anything in `breakthrough-company-os` (the company's fork), its fixed scripts, the maintenance account | **The fixed scripts and the account split** | the Super Admin's `./maint status` |
| `scripts/backup/` | The backup reads only and keeps two copies that read back | `backup.py verify`, `backup.py status` |
| `scripts/wiki-sync/` | Every wiki page closed to link sharing, owned by the Chief | `wikisync.py verify` |
| `templates/`, the vault's `CLAUDE.md` or command base | Money, outward actions and writes to other systems wait for a yes | read the vault's `CLAUDE.md` "Three kinds of action wait for a yes" section back with the owner |

A change outside every row touches no safety rule: say so plainly.

## 3. The read-only checks

Paths and the profile from `99_Meta/bootstrap-progress.md` (`registry_state:`, `lark_profile:`, `lark_bin:`). Run each that applies, and keep its first line and exit code:

```bash
python3 "<payload>/scripts/registry/registry.py" --profile <p> --lark-bin <bin> check --state <registry_state>
python3 "<payload>/scripts/registry/registry.py" --profile <p> --lark-bin <bin> login-check
python3 "<payload>/scripts/backup/backup.py" status --state <registry_state>
python3 "<payload>/scripts/backup/backup.py" verify --state <registry_state>
```

`check` and `login-check` read Lark and change nothing. `status` and `verify` make no Lark call: `status` names the backup's last run and, on the company computer's backup, its own scope check (`Scopes:`); `verify` reads the newest backup back in both places. With no registry yet (before Station 5) only part 1 applies; with no backup configured, `status` says so and that is the answer.

## 4. The report

One plain report, in the owner's language, in this order:

1. **What changed** from the release: the files, grouped by the rows of part 2, or "nothing".
2. **Rules that may no longer hold**: each with the changed file and the retest that would prove it either way.
3. **The checks**: each with its result in one line (`PASS`, the first FAIL line, or not checked and why).
4. **What to do next**: the retests, most important first. Nothing is fixed during a diagnosis; a fix is its own piece of work, on the owner's yes.

When the company has a company computer (the Machine Registry lists a Gate bot, the Support bot, the Auditor, a Watcher or a Pipe), the report ends with: **now run `./maint status`**: the Super Admin runs it from their own computer, in the company computer's maintenance kit. That is the second half (each machine's own status, the acceptance line and the backup's last read-back); this Session does not run it for them.
