# Restore: getting lost Lark data back

Read this whole file before the first step. There is no restore command, on purpose: a restore writes into the company's live Bases, so it is a Session working with the Chief, one listed step at a time, never a script that runs on its own.

## First: Lark's own history (the common case)

A few rows deleted, a field typed over, a column changed by mistake: Lark keeps a Base's document history, shows what changed and when, and can put the Base back to an earlier point. Start there, with the Chief in Lark:

1. Open the Base, its history (the clock icon, "History" or "Version history" in Lark's menu), and find the change.
2. A single row or cell: copy the old value back by hand, or restore that row from the history.
3. The whole Base back to a point in time: ⚠️ **this undoes every change made after that point, the good ones too.** Say so to the Chief before they press it, and list what else changed since (the history shows it). Operations is a separate Base: restoring the Data Hub does not touch Requests, and the other way round.

Only when Lark cannot help does this file go on.

## When Lark cannot help: from the backup

The cases: a Base or a table deleted and gone from Lark's recycle bin, the Chief's account lost, history older than Lark keeps. The nightly backup is plain JSON in two places (`scripts/backup/README.md`, "The files"): each dated folder holds `manifest.json` and one file per table (every record with its `record_id`, the column names, types and full definitions), Operations' Requests and Sharing Sweeps in a company, and `attachments/` beside the dated folders holds every attachment file by its Lark file token. ⛔ No tool searches across backups: the Session reads the JSON itself.

### The rules

1. **List first, then wait for the Chief's yes.** Before any write: which backup (its stamp), which tables, how many rows, which attachment files, and where each goes. Nothing is written before they say yes to that list.
2. **The Chief's own login.** Every write runs `lark-cli` with the company profile (`lark_profile:` in `99_Meta/bootstrap-progress.md`) and `--as user`. ⛔ Never a machine's app, never a key file, never the company computer.
3. **Only what is missing, never over what is there.** A row whose `record_id` is still in the live table is left alone, even when its values differ: the live row may be the newer truth. Only rows, tables or files that are gone are added.
4. **Read it back.** After the writes, read every table written back (`base +record-list`) and compare its row count and each restored row's values with the backup file. Say the result in numbers.
5. **Name the links whose record ids changed.** A restored row gets a new record id in Lark. Every link column that pointed at the old id (in the restored rows, and in live rows that pointed at a deleted one) now points nowhere: list each one (table, row, column, old id, new id) and fix them with the Chief, one table at a time, on their yes.

### The steps

1. **Pick the backup.** `python3 <payload>/scripts/backup/backup.py verify --state <registry_state> --stamp <stamp>` reads it back in both places first (no Lark call). A backup that does not read back is not restored from; take the newest one that does.
2. **Read what is gone.** For each table in `manifest.json`: list the live table (`lark-cli base +record-list --base-token <base> --table-id <table> --as user --profile <p>`), and compare its record ids with the backup file's. A table missing from Lark altogether is gone whole.
3. **Make the list** (rule 1) and wait for the yes.
4. **A table gone whole:** create it from the backup's `fields` (names, types, options), the same columns in the same order, then stamp and register it the way Station 6 does (`registry.py stamp-source-table`, `registry.py register-table`): the Table Registry is how every machine and the backup find it.
5. **The rows:** add each missing row with `lark-cli base +record-upsert` (no record id: Lark gives a new one), keeping a map from the old `record_id` to the new one. System columns (created time, created by, auto numbers, formulas, lookups) are not written: Lark fills them, and their old values stay readable in the backup.
6. **Attachment files:** each lives at `attachments/<first two characters>/<file token>` in either backup place, checked by its SHA-256 in `attachments/index.json`. Upload each into its restored row's attachment column with the Chief's login.
7. **Read back** (rule 4), then **the links** (rule 5).
8. **Requests and Sharing Sweeps** come back the same way into Operations, only what is missing. A Request restored keeps its words, kind and status as the backup holds them; one restored as Open goes back to whoever it was assigned to.

## What is still unproven

These have not been tried on a real company's Lark, so the first time each happens, check the result by eye with the Chief:

- How long Lark keeps a Base's history, and its recycle bin, on the free plan and on Pro.
- That putting a whole Base back to a point in time also undoes every good change made after it (the steps above assume it does, and say so before it is pressed).
- Uploading a backed-up attachment file into a restored row's attachment column with `lark-cli`.
- A whole Data Hub Base deleted: a new Data Hub means a new token in the registry state file and in every machine's config, which is a rebuild planned with the Chief, not a restore. Stop at the list, and plan it together.
