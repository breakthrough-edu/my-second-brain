# The built-state file: how "built or not" reaches the SOP scripts

`sopflow.py` and the Machinery Roster printer never read Lark and never read the registry Base. They read one small JSON file that the registry script writes. That file is the whole interface, so either side can change inside without the other noticing.

**No file means the registry is not connected, and every machine reads as not built.** That is the normal state before Lark is connected, and the only state for an owner without a vault.

## Shape (version 1)

```json
{
  "built_state_version": 1,
  "read_at": "2026-11-20",
  "registry_schema": "<the registry's own schema version, copied as is>",
  "tables": [
    {
      "name": "Order",
      "approvals": [
        {"action": "creates", "approver": "Tan"},
        {"action": "changes", "field": "delivery date", "approver": "Tan"}
      ]
    }
  ],
  "machines": [
    {
      "kind": "Pipe",
      "name": "Accounting app pipe",
      "source": "Accounting app",
      "route": "api",
      "installed": "2026-11-20",
      "grants": [{"table": "Invoice", "action": "creates"}, {"table": "Invoice", "action": "changes"}]
    },
    {"kind": "Watcher", "name": "订单群 watcher", "source": "订单群", "installed": "2026-11-22", "grants": []},
    {"kind": "Gate bot", "name": "Front desk gate", "installed": "2026-11-25",
     "grants": [{"table": "Order", "action": "changes", "field": "delivery date"}, {"table": "Delivery", "action": "creates"}],
     "chat": "oc_3f9a...", "menu": ["answers", "creates", "changes", "reports"],
     "views": [{"table": "Delivery", "view": "Today"}]},
    {"kind": "Support bot", "name": "Support bot", "installed": "2026-11-26", "grants": []},
    {"kind": "Auditor", "name": "Auditor", "installed": "2026-11-27", "grants": [], "schedule": "every night at 2"}
  ]
}
```

| Key | Read for |
|---|---|
| `built_state_version` | must be `1`; anything else is treated as not connected, with a warning naming both versions |
| `read_at` | printed on the map, the Master Table and the roster |
| `tables[].name` | matched (case and spacing ignored) against record names; a record with no table yet is "not built" |
| `tables[].approvals` | the Table Registry's approval baseline per table and action (`creates`, or `changes` with an optional `field`). An SOP step may be stricter, never looser: a step that writes without `approve` where the baseline requires approval is printed with ⚠️ for the owner |
| `tables[].approval_errors` | optional, present only when the table's `Approval` cell held lines that do not read. The registry then writes the table **fail closed**: `approvals` says every write needs approval, so a reader that ignores this key still holds the safe baseline. The checker (for the tables an SOP touches) and the roster (all of them, under "Waiting for the Chief") print each line for the owner to fix in the registry. Each entry reads `"<line>: <reason>"` and is printed as it stands |
| `tables[].approvers_missing` | optional: `["Approver"]`, `["Backup approver"]` or both, present only when the table's `Approval` is set and those columns are empty. No approval on that table can open until they are filled, and `approvals` then carry no `approver` key. Printed for the owner the same way |
| `machines[].kind` | one of the six kinds: `Pipe` · `Watcher` · `Gate bot` come out of SOPs; `Support bot`, `Auditor` and `Remote Port` never do. The SOP checker ignores those three; the Machinery Roster prints a card for the Support bot and the Auditor of an organization and says nothing about a Remote Port, which is a person's own Session |
| `machines[].source` | how a Pipe or a Watcher is matched to what the SOPs need: the software a record is born in, or the Channel or form a Watcher listens to |
| `machines[].name` | how a Gate bot is matched. A company runs one Gate bot per purpose. A step written `Gate bot @ <name>` matches the row of that name (case and spacing ignored). A bare `Gate bot` matches only when the file holds exactly one Gate bot, whose `name` then replaces `Staff gate` everywhere; with two or more it matches none, reads as not built, and the checker tells the owner to name it. ⛔ Never the first Gate bot in the file |
| `machines[].route` | optional; when present, a Pipe only matches the same route |
| `machines[].installed` | compared with each SOP's `last_verified` |
| `machines[].grants` | what it actually holds, one entry per line of the registry's `Actions`: `table`, `action`, and for `changes` an optional `field`. **No `field` means any field of that table**. More than the SOPs need prints "built, grants more than the processes need": a grant of one field is covered by a step that changes that field or any field; a grant of any field is covered only by a step that changes the table with no field named. So "may change Order (delivery date)" passes where the SOP changes the delivery date, and "may change any field of Order" does not |

| `machines[].chat` | Gate bot only: the chat ID (`oc_...`) of the one Lark group it lives in (the Machine Registry's `Chat`). The group decides its audience; printed on its roster card |
| `machines[].menu` | Gate bot only: which of the seven menu items this Gate bot has on, as the registry's `line_grammar.gate_menu` verbs in that order: `answers` (answer from the wiki with its source), `creates` (add a record), `reads` (look up my own records), `changes` (raise a data CR), `suggests` (raise a knowledge CR), `reports` (report a problem), `shows` (show a saved view). An item with no `Actions` line is off. Printed on its roster card |
| `machines[].views` | Gate bot only: the saved views its `shows` lines name, each `{"table", "view"}`. `grants` holds only `creates`, `changes` and `reads` with a table, the part the SOP checker compares with a process's needs; `shows` is never a write and never in `grants` |
| `machines[].schedule` | optional, in the owner's words: when a Pipe or the Auditor runs |
| `staff` | optional: the Staff Roster's live rows, each `{"name", "role", "super_admin"}` (role: Chief, Lead, Manager or Staff). Present only once the Staff Roster exists. The roster prints each person's role beside their permissions; no Union ID or open_id is copied into this file |
| `machines[].action_errors` | optional: `Actions` lines that do not read and therefore grant nothing, each `"<line>: <reason>"`. Printed the same way as `approval_errors` |

A machine in the file that no SOP needs any more is printed by the roster as "built, but no process uses it".

**Why none of this bumped the version.** `field`, `approval_errors`, `action_errors` and `approvers_missing` are optional keys added after version 1 (as are `chat`, `menu`, `views`, `schedule` and `staff`), and each one's absence means what the file meant before it existed: a grant with no field covers any field; a table with no error lines read cleanly; a machine with no error lines lost nothing; a table with no `approvers_missing` has its approvers. A reader that ignores them still holds a safe reading (a fail-closed table already says every write needs approval, and an approval with no `approver` reads as "approver not named"), only a less precise one. Nothing an old side writes is read wrongly by a new one, so this stays version 1, agreed with the registry script.

⚠️ The registry's own columns and schema version belong to the registry script, not to this file. This file is a view of them for one reader.
