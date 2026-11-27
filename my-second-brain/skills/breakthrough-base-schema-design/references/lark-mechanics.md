# Lark mechanics

## Field types

text, number, currency, select, multi select, datetime, checkbox, user, phone, email, url, attachment, link, lookup, formula, auto number, barcode, rating, progress, location, created time, created by, last modified time, last modified by.

## Formula patterns

```
[Link].[Field].SUM()                              rollup a number across linked rows
[Link].COUNTIF(CurrentValue.[Field]="Value")      count linked rows matching a condition
[Link].[Field]                                    pull one value down from the parent
[LinkA].[LinkB].[Field]                           two hop pull-through
SUM([Link].[FormulaField])                        roll up a formula from linked rows
TEXT([Date],"YYYY-MM")                            month bucket for grouping
IFERROR([A]/[B],)                                 safe divide, blank instead of error
IFBLANK([Field],0)                                treat empty as zero before arithmetic
IF([Date]="","Pending","Done")                    derive status from evidence
CONCATENATE([A],"-",[B],[C])                      synthetic row name
RECORD_ID()                                       stable id for automations and webhooks
[Table].FILTER(CurrentValue.[Key]=[Key]).[Field].LISTCOMBINE().SUM()
                                                  total over rows matched by a text key, not a link
```

## Traps, all of which fail silently

- **A bare `[Name]` resolves to a table before it resolves to a field.** If a link field is called `Client` and a table is also called `Client`, then `[Client].[Something]` may aggregate the entire table instead of the linked rows. Symptom: every row shows the same value, and it looks like plausible data. This is why derivation rule R12 exists: suffix your table names. To test, find a state where the linked scope and the whole table would give different answers, and check that the formula reports the linked one. If both scopes happen to give the same number, the test proves nothing.
- **Two-way links auto-create a reverse field on the target table, named after the source table.** That is exactly the collision above. Rename it the moment it appears.
- **Changing a number field to a date reinterprets existing values as epoch milliseconds.** A `14` becomes 1 January 1970. No error is raised. Export the values before changing any field type, and re-read a few records after.
- **Filtered lookups compare values, not types.** The period-table dashboard pattern works because both sides are text in the form "2026-01". Make sure the period table's key and the month bucket formula produce identical strings.
- **Formulas that reference deleted or renamed fields go quiet rather than loud.** After any rename, re-read one record from each affected table.

## Seen on a real build (lark-cli 1.0.97, free plan)

- **A formula field's display format cannot be set through lark-cli.** A currency format on a formula is refused (`Unrecognized key(s) in object: 'style'`); the value is right, only its look is plain. The Plan Sheet marks such a format as a step the owner does by hand in Lark, after the build.
- **A table made through the API gets its view named in Lark's own default language** (seen: 「グリッド」). Right after each table is made, rename that view to `Grid` with `lark-cli base +view-rename --base-token <base> --table-id <table> --view-id <the view's id from +view-list> --name Grid`, and read it back with `+view-list`. The Plan Sheet writes this into every table's create step.
- **A view's group totals cannot be set through lark-cli.** `+view-set-group` sets the grouping and nothing more; the sum or count each group shows (谈成 by month: the total of each month) is not a lark-cli setting. Design such a view with its grouping as a build step and its totals as one step the owner does by hand in Lark, said with where to click (in the Plan Sheet's words: open the Base, the table, the view; at the bottom of the column to total, click the statistics cell and choose Sum, or Count; Lark then shows it on every group). The build session stops at that step until the owner says it is done.
- **An auto number needs its exact format written down.** Lark's default is `NO.001`; a plain number needs its digit count given. When the code is typed into another system and matched as text (a match key), the Base's format and what the team types there must be the same string: `1` never matches `001`. Write the format, and one example, in the sheet.
- **Dates are kept in the Base's time zone, and "today" and "tomorrow" in a view follow it.** A Base read back as UTC puts "tomorrow" eight hours late for a Malaysian business. Write the zone in the sheet, and never ask the owner for it again when the product that called this skill already settled it: in a second-brain setup Station 5 sets both Bases' zone and records it as `lark_time_zone:` in `99_Meta/bootstrap-progress.md`; read it there, or read it back with `python3 <my-second-brain>/scripts/registry/registry.py --profile <lark_profile> time-zone --state <registry_state>` (without `--set` it only reads). Without such a caller, read the zone from the Base's own settings in Lark and write it in the sheet; a business outside it needs the setting changed before rows go in.
- **A grouped view orders its groups by the group field, never by a total**. Group by customer and the groups come in the customer's name order, A to Z or Z to A; a sort on Amount orders the rows inside each group only, and the group's sum decides nothing. So "which customer owes most, biggest first" is never a grouped view. It needs one row per customer carrying the total: a customer table with a rollup of what it owes, in a view sorted on that rollup, its first row the answer. Where there is no customer table, an ungrouped view sorted on the figure answers "which single invoice is biggest", which is a different question: say which one the view answers, in the owner's words, before he agrees it. A view's name never makes it rank ("Biggest first" ranks only if its sort is on the figure and it is not grouped).
- **A formula's field type never says what it returns.** `+field-list` and `+field-get` type every formula as `formula`, with its `expression` and nothing more, and a formula that works out true or false reads back from `+record-list` as the text `"true"` / `"false"`, not as a checkbox value. So a column that must be true or false (a condition) is told apart by its expression: outermost `AND`, `OR`, `NOT`, an `IS...` test or a comparison. Write such a formula that way, never as `IF(..., TRUE, FALSE)`.
- **"Is this the customer's first order?" is a formula, not a checkbox** (tried on a test Base: four orders, Tan twice and Lee once before Tan's third, read back `true`, `false`, `true`, `false`). On the orders table: `[Orders].FILTER(CurrentValue.[Customer]=[Customer] && CurrentValue.[Order Date]<[Order Date]).[Customer].COUNTA()=0`. `CurrentValue.[...]` is the other row, a bare `[...]` is this row; a table range needs a result column (`.[Customer]`) before `.COUNTA()`. Two orders of a new customer on the same date both read as new (strictly earlier only), which errs towards asking. It knows only the rows the Base holds: a customer whose earlier orders were never entered reads as new. A condition built on it (`OR([新客户], [Discount %] > 5)`) read back `true` for the 8% order of a returning customer and `false` for his 2% one.

## Copies from other systems (Mirror and Intake)

Known behaviour, from testing and from Lark's own documentation:

- **Rows written by a sync arrive without links.** A sync writes text, numbers and dates; it does not attach a link to another table unless the route is built to look the parent row up and set it. A total written as `[Link].[Field].SUM()` then quietly leaves new rows out. Match on a text match key with the `FILTER` pattern above, which works for rows written by any route, including a hand import.
- **A total across tables is safest over a stored value at the far end.** A `FILTER` total pointed at a formula or lookup field has come back as zero or blank without an error in some cases and worked in others. Point it at a stored number on the Mirror, and test it on real rows either way.
- **Lark's own synced tables are locked by Lark.** A table Lark itself keeps in sync from another source cannot have rows added or deleted by hand, its fields cannot be given edit rights in a role, and some view settings (which fields are visible) refuse changes through the CLI while filters and grouping still work. That lock is the behaviour you want for a Mirror.
- **A Mirror filled by a program or a hand import is an ordinary table.** Nothing stops a person typing into it except the team's discipline and, where the Lark plan includes advanced permissions, a role that makes the table read only. Whether the owner's plan includes advanced permissions is a thing to check, not to assume.
- **Lark automations cannot delete rows, and a plain "add row" step adds a duplicate every time it runs.** A route that re-pulls the same data without checking a key multiplies every total silently. This is the route builder's problem, not the design's, but it is why every Mirror carries `Source Ref` and why cancellations must arrive as a status.
- **A Mirror built before its route exists may need reshaping when the route is built.** Some routes cannot write certain field types directly (dates are a known case for Lark automations). Treat the Mirror's field types as provisional until the route reaches Mirror connected.

**When something looks empty or wrong,** read the raw response before concluding the data is missing. Most "the base is empty" moments are a wrong field name or a wrong assumption about the response shape.

## Build order

Order matters in Lark. A link field cannot be created before its target table exists, and a formula cannot be created before the fields it references. Always hand over this sequence:

1. Tables with no outgoing links first: people, counterparties, classification.
2. The spine table with only its own plain fields (title, dates, stage, status, code).
3. Transaction and execution tables with only their own plain fields. Mirror tables get their four receipt fields here (`Source Ref`, `Sync Status`, `Last Synced`, `Sync Note`), and their key field.
4. Link fields, created from the child pointing at the parent. The reverse field appears automatically on the parent. Rename it immediately, before anything references it.
5. Pull-through formulas on children (`[Parent].[Field]`).
6. Rollup formulas on the spine (`.SUM()`, `.COUNTIF()` over links to Source tables; match key `FILTER` totals over Mirrors).
7. Second-order rollups on counterparty and people tables (lifetime value, active load).
8. The period table and its filtered lookups.
9. Views, then forms for anything a counterparty fills in.
   A view's group totals are the owner's step by hand in Lark, after the build sets its grouping.
10. If any Mirror is in Phase 1: import one export from its home by hand, label every row `Imported by hand` with the export's date, and count rows against the file.
11. Enter two real past records end to end and check every metric on the traceability table produces the right number by hand.

⛔ Step 11 is not optional. A base that has never had a real record through it is a drawing, not a system.

Routes are never a build step. Each one is its own job afterwards, finished only when one real change made at the home is seen arriving in the Base.
