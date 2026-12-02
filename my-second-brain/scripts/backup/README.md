# Backup

One script backs up the Data Hub's **Source tables**: one copy in a folder on this computer, one copy in a folder the Chief named off this computer (a synced cloud folder, for example), and then both are **read back** and compared with what was exported before the run says done. **Attachment files are backed up too** (photos, PDFs), not only where they sit in Lark: a record deleted in Lark takes its attachments with it, so a reference alone would back up nothing. **Mirror tables are never backed up**: they are copies of records born in other software, and that software is where they are kept. Which table is which comes from the Table Registry, read through the registry state file and `registry-schema.json`, never from a guessed column name. **In a company, Operations' Requests and Sharing Sweeps are backed up too**, every run, like a Source table: they are born there and nowhere else (who asked, who approved, who closed). Machine Health is not: every heartbeat overwrites it. **The computer's log files ride along**: each good run copies the `.log` files of the folders the config names into `logs/<computer>/` in both places (see "Logs ride along").

| File | What it is |
|---|---|
| `backup.py` | The backup, its read-back, and the copy a schedule runs. Imports `../registry/registry.py` and reads `../registry/registry-schema.json`. |

## When it runs

| Who | When | Command |
|---|---|---|
| A solo with no Remote Port, no Pipe and no Watcher | At end of day | `run` |
| Anyone with a Remote Port, a Pipe or a Watcher | At end of day, **and** on a daily schedule on the computer that has the Remote Port, Pipe or Watcher | `run` at end of day; `run --scheduled --if-due 20` from the schedule |

The end-of-day run stays even when a schedule exists: writes from the Remote Port or a Channel Watcher do not pass through end of day, so a few days away would otherwise be a few days without a backup.

**Say this at Station 6, before the backup is scheduled:** the first backup takes longer than the rest and the backup folders grow with every photo and PDF in the tables, which shows most in a business that keeps a lot of photos. After the first one, each run fetches only the files added since.

**A computer that is asleep or off at the scheduled time makes no backup then. It catches up when it wakes:** the schedule checks every hour and backs up as soon as the last good backup is 20 hours old or more, and once more at login. So a laptop closed over the weekend backs up within the hour after it is opened, not at the next scheduled time. Say this plainly: no backup is made while the computer sleeps.

## The commands

Station 5 keeps the registry state file outside the vault and outside Documents (`~/.my-second-brain/registry-state-<business tag>.json`) and records it in the vault's `99_Meta/bootstrap-progress.md` as `registry_state:`, with `lark_profile:` and `lark_bin:` beside it. Every command below names the registry by that file. The backup's own settings (the two folders) live beside it in `<same name>.backup.json`, written once at Station 6:

```
python3 <my-second-brain>/scripts/backup/backup.py configure \
    --state <registry_state> \
    --local <a folder on this computer> \
    --offsite <a folder that syncs off this computer> \
    --profile <lark_profile> --lark-bin <lark_bin> \
    [--log-dir <a folder of .log files> ...]
```

**End of day (the exact line the command base runs):**

```
python3 <my-second-brain>/scripts/backup/backup.py run --state <registry_state> --profile <lark_profile> --lark-bin <lark_bin>
```

`<my-second-brain>` is where the skill is installed (`~/.claude/skills/my-second-brain` on a normal install); the three values come from `bootstrap-progress.md`. `--profile` and `--lark-bin` on `run` win over what `configure` recorded, for that run. Then:

```
python3 <my-second-brain>/scripts/backup/backup.py verify --state <registry_state>
python3 <my-second-brain>/scripts/backup/backup.py status --state <registry_state>
```

Every verb also takes `--config <backup config>` in place of `--state`; the scheduled copy uses that, because it carries its own config (see below).

- Until Station 6 has run `configure`, `run --state` stops with exit 2 and a `Next:` line naming `configure`: there is nothing to back up into yet.
- `configure` needs the off-machine folder to **already exist**: the backup never creates it, so an unplugged drive or a cloud app that is not signed in cannot quietly turn into a plain folder on this disk. The two folders may not contain each other. When either folder is inside `~/Documents`, `~/Desktop` or `~/Downloads` (links followed), `configure` says so once in a `WARNING` line and still configures: the end-of-day run works there, but a schedule cannot open those folders, so a folder outside them saves moving the backups the day a Remote Port, a Pipe or a Watcher adds a schedule. It records lark-cli's full path (from `--lark-bin`, or the one on `PATH`), because a schedule does not see the shell's `PATH`.
- `run` prints one line that starts with `BACKED UP:`, `SKIPPED:`, `NOTHING TO BACK UP:` or `FAILED:`. Every `FAILED:` line is followed by a `Next:` line naming the command to run.
- `verify` reads the newest backup (or `--stamp <folder name>`) back from both folders and compares every file with its manifest. It makes no Lark call. Station 6's "the first backup reads back" is this verb. **When the last run failed**, `verify` still reads back the newest good backup and exits 0 if it matches, but it also says so plainly, in a second line: `LAST RUN FAILED: The last run, at <when>, failed: <why>. The backup read back above (<stamp>) is older than that run, so anything changed in Lark since <last good> is not in it.`, then that failed run's own `Next:` line. With no good backup at all it ends exit 5, saying there is no backup yet and that the last run failed, with that run's `Next:` line. **When the newest backup is `INCOMPLETE`** (a refused file, step 8), `verify` reads it back and then fails, exit 1: `FAILED: backup <stamp> is INCOMPLETE: ...`, with that run's `Next:` line, and prints no `READ BACK:` line. An older good one still verifies with `--stamp`. A run stopped with Ctrl-C counts as a failed run (`Next: run it again.`); a run that is `SKIPPED:` (not due, or another run busy) does not clear the failure, since it did not look.
- **A Table Registry with no Source table is clean, not unfinished.** A Data Hub of Mirrors only is a legitimate start: every record is born in other software. In a company (an Operations Base in the state file) the run still backs up Requests and Sharing Sweeps, so it is a good backup like any other: `BACKED UP: no Source table (everything here is a copy; the originals are in <software>); Operations' Requests (<n> row(s)) and Sharing Sweeps (<n> row(s)), to ... and ...; both read back`. With no Operations Base (a company of one), `run` exits 0 with one plain line, `NOTHING TO BACK UP: everything here is a copy; the originals are in <software>; nothing to back up yet.`, the software read from each Mirror's `Source system`. When there is no backup yet and the last run found no Source table, `verify` exits 0 with the same line (it reads `last-run.json`, still no Lark call) and `status` says the same. Neither prints a `Next:` line, so nothing sends anyone back to `run` in a loop. **The day the first Source table is registered, the next run backs it up with no extra step**, the scheduled `--if-due` run included (there is no `last_good` yet, so it is due). `verify` before any run at all still ends exit 5 naming `run`: no run has looked yet.
- `status` reads `last-run.json` in the local folder: when the last good backup was, and how the last run ended. It agrees with `verify`: after a failed run its `Last run:` line carries the same time and reason, and it prints the same `Next:` line, exit 1. The command base can read the same file to say "backup failed last night" at the start of a session. **On the company computer every line that names a rerun runs it as the backup's own user**: each run's `Next:` (and so `last-run.json`'s `next`), `status`, `verify` and configure's first run line all say `sudo -u <that user> -H python3 .../backup.py run ...`, never a bare `python3`, since the admin who reads them cannot run the backup as himself. The user is the one `configure --run-as` named; else, in a run, the user the run runs as; else, in `status` and `verify`, the owner of the backup's own `last-run.json` (or of the local folder). A person's own computer has no `sudo` in any of them. **When the environment holds `MSB_BACKUP_RERUN`** (the company computer's kit puts `sudo /Library/BreakthroughCompanyOS/fixed/bcos-fixed restart 'Backup'` into the backup's plist under that name, so launchd reruns it in its own environment), every `Next:` line that tells a person to run the backup again says that line instead, `last-run.json`'s `next` with it; unset, each line is as above.

Exit codes: **0** backed up and both copies read back, or skipped (not due yet, another run busy), or nothing to back up (no Source table registered yet; `verify` too), in each case even when the Row count refresh after it failed: that is a `WARNING` and a `Next:` line · **1** a read-back did not match, or a Source table could not be backed up (its `Table ID` names no Data Hub table), or `verify` found the newest backup `INCOMPLETE` · **2** usage, config or state problem (the backup app holding a scope outside `backup_scopes`, no config, no state file, a half-built registry, a path a schedule may not open; `configure` and `prepare-schedule` refuse a lark-cli path that is missing or cannot be run with exit 2 too) · **3** a lark-cli that started refused or did not answer (a login that expired lands here, and the `Next:` line says to log in again), or Lark refused an attachment file and the run left an `INCOMPLETE` copy · **4** the registry's `Schema version` does not match this script's `registry-schema.json`; the message says which side to update · **5** a backup folder could not be written or did not answer · **6** lark-cli could not start on this computer, so nothing reached Lark and it is never Lark's fault: `FAILED: lark-cli could not start on this computer: <its words>`. Three ways: the lark-cli path is missing or cannot be run (lark-cli moves when npm or Node is upgraded, and running again changes nothing, so the `Next:` line is ``run configure again with --lark-bin <the path `command -v lark-cli` prints>`` with the full command, and `verify`, `status` and the morning read pass that same line through); its first line names an interpreter path that is not there (the same `Next:`); or the program its first line asks `env` for is not on this run's `PATH` (lark-cli is a node program: `env: node: No such file or directory`). For that last one the `Next:` names the fix: run the backup the way this computer runs it (`MSB_BACKUP_RERUN`, below) or put node's folder on `PATH` (a login shell's `command -v node` shows it) and run it again; a scheduled run is told to run `prepare-schedule` again so its plist's `PATH` holds node's folder. It is tried once, never three times, and never says "once Lark answers".

## What one run does

1. Reads the backup config (beside the state file, or named by `--config`) and, for a scheduled run, refuses any path inside `~/Documents`, `~/Desktop` or `~/Downloads` (the config, this script, the registry script, the state file, both backup folders, lark-cli, the working folder) before it opens anything. It follows links part by part and stops at the first part inside one of those folders, so nothing inside them is ever looked at.
2. Takes a lock in the local folder; a second run while one is busy prints `SKIPPED` and exits 0.
3. With `--if-due HOURS`, stops with `SKIPPED` when the last good backup is younger than that, unless the last run left an `INCOMPLETE` copy (step 8): the run after one is never skipped.
4. **On the company computer (the backup app, `configure --app-id`), before it reads anything,** it asks Lark for its own scope list each night: `lark-cli api GET /open-apis/application/v6/scopes`, as the app (its token, an empty config folder, `--as bot`), a call Lark's docs say needs no scope of its own. The old route, `lark-cli auth scopes`, was refused with credentials passed in from outside, and it only ever named user scopes. Only Lark's `tenant` entries are the app's own: `grant_status` 1 is granted, any other is requested and not yet granted; entries of another type go in the manifest (`scopes_not_tenant`) and are never judged. Any tenant scope outside the schema's `backup_scopes` (the five read scopes; Lark's own `offline_access` and `auth:user.id:read` tolerated, as in every scope check) stops the run: exit 2, `FAILED:`, and `Next: the backup app holds <scope>, which can write; remove it in the developer console`; one only requested refuses too, its `Next:` saying it is waiting for approval and must be withdrawn in the developer console. Fewer than the five granted does not stop it (the run may fail later on its own), and the sentence names the ones missing. When Lark's answer is not a list of scopes (empty, no `scopes`, an entry without `scope_name`, a Lark code such as 99991672, or no answer at all), the run goes on, and the result line, `status` (`Scopes:`) and the manifest (`scopes`) say `scopes not checked: <why>`: it is never silent and never counts as checked. Either way, checked or not, a good run's `BACKED UP:` line ends with the scope sentence, in exactly the words `status` prints after `Scopes:` (`scopes checked: the app holds all of its 5 read scopes and nothing else`, or `scopes not checked: <why>`). The refusal's `Next:` says to remove the scope with each row's Remove (and publish a new version if the console asks for one). Beside the sentence, `last-run.json` and the manifest hold `scopes_checked`, true only when Lark's list came back and held nothing extra; the company computer's heartbeat alarms from it, not from the sentence. A person's own login (end of day) is not the backup app, and makes no such check.
5. Refuses a half-built registry (exit 2, names the `registry.py create` command that finishes it), then reads Registry Info: `Schema version` must equal this script's schema file (exit 4 otherwise, naming which side to update), and `Data Hub base` must equal the state file's Data Hub.
6. Reads the Table Registry: every row whose `Role` is `Mirror` is skipped; every other row is backed up. A Source row with `Backup` unticked, a Mirror row with it ticked, and a row with no `Role` are backed up as above and named in a `WARNING` line, because a Source table is always backed up and an unknown table is safer copied than lost.
7. Exports each table (every record with its record ID, the column names, IDs and types, and the full column definitions) into a folder named `.incoming-<stamp>`. When Lark's own row count disagrees with the export, it reads the table a second time and keeps the rows only if both reads agree; a table that keeps changing stops the run.
8. Fetches the attachment files those tables point at. Each file is known by its Lark file token; a token the store's `index.json` already holds, whose file is still there at its size, is **not fetched again**. Every other file is downloaded into `attachments/.landing/`, checked against the size Lark gives for it, hashed (SHA-256), and moved into the store. The download time limit grows with the file (two minutes plus a second per 256 KB). **A file Lark refuses keeps the rest.** A refusal is Lark's answer with a code (HTTP 403, 99991672, or another code). The run goes on: it fetches every other file, copies every row, writes and reads back both copies, and writes the manifest with `"status": "INCOMPLETE"`, `complete: false`, `incomplete` (how many were refused) and a `refused` list (table, record, file token, file name, Lark's code). After 3 refusals in a row with the same 403 or 99991672 it stops fetching (`not_tried`, `stopped_early`), since Lark would refuse the rest the same way. A run with any refused file is still a **failed run**: exit 3, `FAILED: the backup is INCOMPLETE ...`, `last_good` does not move, `verify` does not pass it (and so Station 6's "the first backup reads back" does not), and the 20-hour skip does not skip the next run. The files it did fetch stay in the store and its index, so the next run fetches only what is still missing. The `Next:` names the real cause: for a 403, that the Data Hub's download setting allows only full access and the backup app's share is not full access, so the Chief shares it full access (`org.py share-to-app --kind Backup`, on their own machine); on the company computer the rerun it names runs as the backup's own user, like every rerun line there (see `status` above); for 99991672, that the app lacks `docs:document.media:download`; for any other code, the Secret and share wording as before. **A call Lark never answers** (a dropped connection, a time limit) or a file that comes down the wrong size still fails the whole run as before: exit 3, nothing from that run is named a backup.
9. Writes `manifest.json` last (each table file's row count, size and SHA-256, and every attachment's token, size, SHA-256, path in the store, table, record and column), flushes everything to disk, reads every file back (table files by SHA-256, attachments by size, and the ones fetched this run by SHA-256 too), and only then renames the folder to `<stamp>` (`YYYY-MM-DD_HHMMSS`). A folder still named `.incoming-...` is never a backup and the next run removes it.
10. Copies to the off-machine folder **in a child process with a time limit** (10 minutes, plus a second per 2 MB of files fetched this run): first every attachment that is new, missing there or the wrong size, then the backup folder (`.incoming-` first, renamed when complete), so a folder there never names a file that is not there yet. It reads everything back there the same way; a file copied this run is checked by SHA-256. **An attachment counts as backed up only when both copies match on size and SHA-256**; only then does the store's `index.json` learn it. A cloud folder that never answers (macOS waiting on a permission prompt no one can click) is stopped and named instead of hanging the run.
11. Writes `last-run.json`. Only a run where both copies read back, with nothing refused, moves `last_good`; a failed run keeps the old one, so `--if-due` keeps trying every hour until a backup succeeds. After an `INCOMPLETE` run `last-run.json` holds `incomplete` (its stamp), and the next `--if-due` run is not skipped. On the company computer it also holds `scopes` and `scopes_checked` (step 4).
12. **Operations' Requests and Sharing Sweeps** (when the state file names an Operations Base) are exported in step 7 into the same backup folder (`Operations Requests (<table id>).json`, `Operations Sharing Sweeps (<table id>).json`), listed in the manifest under `operations` beside `tables`, and so read back in steps 9 and 10 and by `verify` like every table file. They are read with the backup app's view share on Operations (`org.py share-to-app --kind Backup`, which gives view on the registry and on Operations and full access on the Data Hub; the app's five read scopes mean it writes nowhere). A refusal fails the run like any Lark refusal, its `Next:` naming that share. Machine Health is never exported. The `BACKED UP:` line names them: `...; Operations' Requests (<n> row(s)) and Sharing Sweeps (<n> row(s)), to ...`.
13. **Logs ride along** (see below), after a run that ended `BACKED UP:` or `NOTHING TO BACK UP:`.
14. Refreshes the `Row count` of **every** Table Registry row, Mirrors included, through `registry.py`'s `set_row_count`, which writes that one column on the row with that `Table ID` and reads the row back. A table this run backed up gets the rows it backed up; every other table, every Mirror among them, gets Lark's own count from `+table-list` (`records_count`), since a Mirror grows with the software that feeds it whether or not it is backed up. A row whose count already matches is not written. This step also runs after `NOTHING TO BACK UP:` (a registry of Mirrors only still has counts to keep), and not after `SKIPPED:` or `FAILED:`. The command base's `tables` read, and its near-the-limit warning, use this count. **A refresh that fails does not undo the run:** it still exits 0 with `BACKED UP:` (and `last_good` set) or `NOTHING TO BACK UP:`, prints a `WARNING` line per table and one `Next:` line naming what finishes it (the exact `registry.py set-row-count` command for a write Lark refused, `registry.py check` for a row whose `Table ID` names no table; a count Lark's table list did not give is refreshed by the next run on its own, and the `Next:` line says so rather than naming `run`), and notes it in `last-run.json` (`row_count_warning`, cleared by the next run that reaches this step). On the company computer (app identity, `configure --app-id`) this step is skipped: the backup app does not write the registry, so the Chief's end-of-day backup keeps `Row count` current.

## Logs ride along

The config's `log_dirs` (set with `configure --log-dir <folder>`, once per folder; a later `configure` without `--log-dir` keeps them; on the company computer the kit fills them from each machine's log folder) are folders whose `.log` files every good run copies into `logs/<computer>/<folder name>/` in both backup places (`<computer>` is this computer's short name; two folders with the same name get their parent's name in front).

- **Copy only.** The source file is never moved, renamed, truncated or deleted, and nothing is rotated: a log keeps growing, so the newest copy holds its whole history. A copy already there at the same size and no older is left alone; a newer one replaces it.
- **Read back.** Each file copied is read back by size and SHA-256 against the bytes read from the source.
- **Only `*.log`.** Any other file in a log folder is named once per run (`Logs: not copied, not a .log file: ...`) and never copied: a folder may hold a model's unparsed output, which never leaves its computer. Subfolders are not walked.
- **Never a failed backup.** A folder that is not there, a file that cannot be read or does not read back, or an off-machine folder that does not answer, is one `WARNING: the log copy did not finish (the data backup above is good): ...` line and the `logs` entry of `last-run.json` (`warning`), and the run keeps its exit code and `last_good`. The next run copies again.
- A scheduled run refuses a log folder inside `~/Documents`, `~/Desktop` or `~/Downloads`, as it refuses every other path there.

`verify` checks every attachment the manifest lists by size and SHA-256 in both copies, not only the new ones. Between verifies, a file already in the store is checked by size on every run.

Every lark-cli call has a two-minute limit and is tried three times before the run gives up. A lark-cli that could not start is tried once (exit 6, above): asking again changes nothing. Nothing in the script reads from a terminal.

## The files

```
<local folder>/
  last-run.json
  attachments/
    index.json            every file token both copies hold: size, SHA-256, name, first backup
    Wx/WxAbC...           one file per token, shared by every backup that points at it
  2026-11-13_221005/
    manifest.json
    Order (tblXXXX).json
    Operations Requests (tblYYYY).json   in a company
  logs/
    <computer>/<folder>/gate.log         with log_dirs set
<off-machine folder>/
  attachments/
    Wx/WxAbC...           the same files, read back there
  2026-11-13_221005/      the same files, read back there
```

Each table file holds `records` (`record_id` plus `values` by column name), `columns`, `column_ids`, `column_types`, `fields` (the full definitions `+field-list` returned) and `record_count`. An attachment cell keeps its `file_token`, and that token is the file's name in `attachments/`. Nothing is ever deleted from either folder except the script's own leftovers (`.incoming-...` folders and `attachments/.landing/`).

**Clearing old backups by hand.** Old dated folders pile up; each is a few small JSON files. To free space, the Chief may delete whole dated folders (`2026-...`) from both places, keeping at least the newest few. Never delete anything inside `attachments/`: every dated folder, old and new, points into it, and a file removed there is fetched again on the next run only while its record still exists in Lark. Delete a dated folder in both places, not just one, or `verify` on that date will name the missing side. There is no restore command: a backup is plain JSON a Session can read back into Lark when it is needed.

**What "read back" proves for the off-machine copy:** the files are in the off-machine folder and match byte for byte. Whether the cloud app then uploaded them is that app's job; the backup cannot see it.

## The schedule (installed by the Remote Port, Pipe or Watcher step, never by this script)

macOS stops a background job that opens `~/Documents` (and Desktop, Downloads) and waits for a permission prompt nobody sees, with no output at all. Station 5 keeps the state file out of Documents, but the installed skill can itself be a link into Documents (a developer's clone), and a later update must not change what a running schedule executes. So the schedule never runs the installed copy: it runs its own copy, made by

```
python3 <my-second-brain>/scripts/backup/backup.py prepare-schedule \
    --state <registry_state> \
    --home ~/Library/Application\ Support/my-second-brain/backup
```

which refuses a home, backup folder, python3, lark-cli or node inside those folders, and writes into the home folder: `backup/backup.py`, `registry/registry.py`, `registry/registry-schema.json`, a copy of the state file, a `backup-config.json` pointing at that copy, and `com.my-second-brain.backup.plist`. **It loads nothing.** The plist runs `run --scheduled --if-due 20` every hour and at login, with the working folder and log (`backup.log`) in the home folder and a `PATH` that holds the folders of lark-cli and node (lark-cli is a node program and a schedule has no shell `PATH`).

The install step then does, in this order:

1. Run the scheduled copy once by hand, exactly as `prepare-schedule` printed it (`... run --config <home>/backup-config.json --scheduled`), and see `BACKED UP:`.
2. Copy the plist into `~/Library/LaunchAgents/` and load it with `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.my-second-brain.backup.plist`.
3. Watch `backup.log` for the first scheduled line (`SKIPPED:` is fine right after step 1).
4. Record the install in the machine-installs register the vault keeps.

`prepare-schedule` also writes `.installed.json` in the home folder: the date and a fingerprint of each file as installed, so a later check can tell a file someone edited from an older version. The scheduled `backup-config.json` records the Chief's own config and state file (`config_from`, `state_from`).

**After updating `my-second-brain`.** The scheduled copy does not update itself, and the day the registry's schema moves past it, it refuses with exit 4 and says so. So, after an update, check it (read only, run from the skill's own copy):

```
python3 <my-second-brain>/scripts/backup/backup.py code-status --state <registry_state>
```

It finds the schedule folder from the loaded plist (or `--home`), compares each file with this skill's (current, differs, missing, extra, changed by hand) and compares the copy of the registry state with the Chief's. The copy matters: the backup takes the Operations Base (Requests, Sharing Sweeps) only from it, so a copy made before the company went organization backs up neither, without a word. Exit 0 current, 1 older, 2 no schedule. It changes nothing; when it is older it ends with the words to say: **"apply the new version to my machines"** (「把新版套到我的机器上」). Those words, and only those, run:

```
python3 <my-second-brain>/scripts/backup/backup.py apply-code --state <registry_state>
```

It refuses while a backup run holds the lock, builds the new copy in `code.new/`, moves the old one to `code.previous/` (one generation, replaced at the next apply; the log and the backups are never moved), swaps, then proves it with one run of the scheduled copy exactly as the schedule runs it (`BACKED UP:`) and checks again. The backup is an hourly job, so nothing is restarted: the next run picks the new files up. It loads nothing; when the launchd file itself changed it prints the three lines for the owner to run. A failed proof says what failed and offers `apply-code --rollback`, which puts `code.previous/` back and proves again; it never goes back on its own, because a failed run is often a login, not the code.

**Known limitation:** a scheduled run whose off-machine folder is a cloud folder under `~/Library/CloudStorage` (Google Drive, Dropbox, OneDrive) can meet a permission prompt nobody answers. macOS may ask permission the first time a background job opens another app's cloud folder; if it does, the run fails with exit 5 ("did not answer within 600 seconds") instead of hanging, and the install step has to settle that permission once.

## Acceptance

`python3 dev/backup-accept.py` (no network: the fake lark-cli from `dev/fixtures/registry/`, wrapped by the script itself to answer attachment downloads, including a fault sweep over every lark-cli call, downloads included), and with `--state <registry-state.json> --profile <p>` once against a real registry (back up, read back, restore nothing).
