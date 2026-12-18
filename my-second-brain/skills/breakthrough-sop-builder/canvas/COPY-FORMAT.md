# The canvas data block and the Copy block

The page (`canvas/template.html`) and `scripts/sopboard.py` must agree on these byte for byte. Python reference: `make_copy_block`, `parse_copy_block`, `copy_sum` in `sopboard.py`; the maintainers' unit tests hold them.

## 1. The data block inside canvas.html

Written only by `sopboard.py canvas <folder>`:

```html
<script type="application/json" id="studio-data">
{"format":"sop-canvas/1","mode":"canvas","uid":"5c73e08c","rev":12,"copy_base":3,"written":"2026-12-18T15:02:00Z","board":{...},"printed":{...}}
</script>
```

| Key | Meaning |
|---|---|
| `format` | always `sop-canvas/1` |
| `mode` | `canvas` (editable). The filed map's block reads `read-only` and carries only `board` and `printed` (`sopboard.page_html`) |
| `uid` | minted once per SOP folder (6 or more characters, today 8 hex), kept in `.canvas/state.json` |
| `rev` | the board's own `rev` when the file was written |
| `copy_base` | the number of the last Copy block taken (0 at first). The page numbers its copies `copy_base + 1`, `+ 2`, ... |
| `written` | ISO UTC time the file was written |
| `board` | `board.json`, whole |
| `printed` | `sopboard.printed()`: `findings`, `master_table`, `landed`, `duty`, `machines` (vault), ... |

Every `<` in the block is written as `\u003c`. The block is inserted just before `<script id="studio-page">`.

## 2. The Copy block

```
SOP-CANVAS-COPY 1
uid: <uid> | process: <meta.process, \uXXXX escaped> | rev: <data.rev> | copy: <n> | at: <ISO UTC>
changed: <free counts, advisory>
sum: <8 hex> | chars: <n>
<payload line 1>
<payload line 2 ...>
SOP-CANVAS-END
```

- The header is ASCII only. The separator is ` | `; the reader also accepts ` · ` (U+00B7) and loose spacing around `:` and the separator.
- Header lines are, in order, the ones starting `uid:`, `changed:`, `sum:`. Blank lines between them are skipped.
- **Payload**: `JSON.stringify({"board": <the page's board>, "note": <text>, "view": "before"|"after"})`, then every character above U+007F written as `\uXXXX` (lowercase or uppercase hex, one escape per UTF-16 unit, so an emoji is two escapes). Cut into lines of 1000 characters. The reader joins the lines with nothing between them and parses that.
- **sum**: 32-bit FNV-1a over the payload with its line breaks removed and nothing else (CR and LF: `/[\r\n]/g`; spaces and tabs count, so a space lost inside a card's words fails the sum). Offset basis `0x811c9dc5`, prime `0x01000193`, per character code (`charCodeAt`, which is a byte for an ASCII payload), result as 8 lowercase hex digits. `JSON.stringify` writes no whitespace outside strings, so nothing else needs normalizing.
- **chars**: the length of that string (the payload without its line breaks).
- The reader takes the last block in the text, so text before or after it is harmless. A payload holding any non-ASCII character is refused as mangled.

```js
function copySum(payload){
  var s = payload.replace(/[\r\n]/g, ''), h = 0x811c9dc5;
  for (var i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return ('0000000' + h.toString(16)).slice(-8);
}
function asciiOnly(json){ return json.replace(/[\u0080-\uffff]/g, function(c){ return '\\u' + ('000' + c.charCodeAt(0).toString(16)).slice(-4); }); }
```

### Test vectors (payload string, sum, chars)

| Payload | sum | chars |
|---|---|---|
| (empty) | `811c9dc5` | 0 |
| `a` | `e40c292c` | 1 |
| `foobar` | `bf9cf968` | 6 |
| `{"note": "a b"}` | `3366dc7e` | 15 |
| `{"board":{},"note":"\u4e2d\u6587 ok","view":"before"}` (the backslashes are literal characters) | `902b6216` | 53 |

A whole block, from `make_copy_block("k3f9a2", "接单", 12, 3, {"x":1}, "中 文", "after", at="2026-12-18T15:40:00Z", changed="1 added | 0 removed | 0 changed")`:

```
SOP-CANVAS-COPY 1
uid: k3f9a2 | process: \u63a5\u5355 | rev: 12 | copy: 3 | at: 2026-12-18T15:40:00Z
changed: 1 added | 0 removed | 0 changed
sum: f9eb8c58 | chars: 55
{"board":{"x":1},"note":"\u4e2d \u6587","view":"after"}
SOP-CANVAS-END
```

A real block from the page is kept with the maintainers' tests (`page-block-1.txt`); its sum line was re-stamped for the line-breaks-only rule (`dcf02fb0`, 12912 chars).

**Half characters.** A lone surrogate (half an emoji) anywhere in the payload is dropped by `canvas-in` when it parses, and the report says how many. The page should drop unpaired surrogates from text on commit, so nothing it shows differs from what is taken.

## 3. What the page must do to the board so the self-check passes

`canvas-in` diffs the last board it took against the pasted one, replays the ops through `apply_ops` as the owner, and refuses (exit 8) when the result differs from the paste. So the page's own edits must land where `apply_ops` lands them:

- **New ids**: `hi[kind] + 1`, then raise `hi[kind]`. Ids are never reused. A person row added to the other board may reuse that row's id.
- **lands_in / reads_from** (Before only): lists of system lane ids, each once. When `lands_in` is not empty, `system` = the lane names in `lands_in` order joined with `" + "`. When it becomes empty, `system` is left as it was (free text). Removing a system row drops its id from both lists (a list that becomes empty is removed).
- **Renaming a person row**: the same id on the other board gets the same name, and every A, C, I on both boards whose name compares equal to the old name (section 3a) becomes the new name, written plain (a `[[Tan]]` becomes `Tan Wei`, brackets dropped). C and I are split on `,` `，` `、` `;` `；`, each part trimmed, `-` and empty parts dropped, and rejoined with `", "`; an empty list is `-`.
- **A rename that reaches a locked board is refused**, and only then: a row rename is refused when a board holding that row id is locked, or (person rows) when the old name appears in any A, C or I on a locked board. A row that lives only on the unlocked board renames freely, even while the other board is locked. The page needs both checks: the row-id check, and the A, C, I check (a person named in A, C or I on a locked board where they have no row would otherwise pass the page and be refused by `canvas-in`). The same holds for removing a person row whose name is in A, C or I on a locked board where the row is not.
- **A rename that collides on the other board is refused**: a person row is on both boards, so its new name must be free on both (renaming Mei to "Data Hub" while the After has a Data Hub row is refused: "the After already has a row named `Data Hub` ...").
- **Removing a person row**: its name leaves A (becomes `-`), C and I on that board's steps, and on the other board's too when the row is not there. The owner's row (`meta.owner_lane`) cannot be removed.
- **Row names**: not empty, no `|` or line break, not equal (same compare) to another row on that board. A row's kind never changes.
- **Lines**: no line from a step to itself; at most one line between two steps, in either direction. Reversing keeps the id.
- **Steps added**: get a `layout.slot` entry.
- **Fields the owner cannot change** are read from `board.json` and reported as "ignored": `meta.mode`, `meta.stage`, `meta.locked`, `meta.owner_lane`, lane roles, `special_cases`, `only_owner`, `unresolved`, `gaps`. Changeable meta: `process`, `title`, `trigger`, `finished_when`.

### 3a. Comparing two names (`nname`)

Python: NFKC, every run of whitespace to one space, trimmed, `[[link]]` brackets off and trimmed again, then lower case (`str.lower`, which matches `toLowerCase`). In JS:

```js
var NAME_WS = /[\t\n\v\f\r \u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+/g;
var NAME_LINK = /^\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]$/;
function nname(s){
  s = String(s == null ? '' : s).normalize('NFKC').replace(NAME_WS, ' ').replace(/^ +| +$/g, '');
  var m = s.match(NAME_LINK); if (m) s = m[1].replace(/^ +| +$/g, '');
  return s.toLowerCase();
}
```

Vectors: `"  [[ Ｔａｎ  Wei ]] "` gives `tan wei`; `"Mei\u3000Ling"` gives `mei ling`; `"[[Mei|May]]"` gives `mei`. Used for duplicate row names and for the A, C, I cascade.

### 3b. Step numbers (`flow_order`)

One board at a time. Each step has a sort key: (its stage's position in `layout.order.stages`, with stages missing from that list appended in the order of `stages`, and a step whose stage is unknown last; its `layout.slot`, 0 when missing; the number in its id). Count each step's incoming lines, ignoring rework lines, lines from a step to itself, and lines whose ends are not both on the board (two lines between the same pair count twice).

1. Every step with no incoming line is ready. That includes a step with no lines at all, which is numbered among the ready steps by its key.
2. Repeat: take the ready step with the smallest key, give it the next number, and for each line out of it lower the target's count by one; a target whose count reaches 0 and is not yet numbered becomes ready.
3. If nothing is ready but steps are left (a cycle), take the not-yet-numbered step with the smallest key, whatever its count, and go on from step 2.

Numbers start at 1.

## 4. The folder's `.canvas/`

`state.json` (uid, rev of the current file, last copy taken, whether `apply` ran since), `issued.json` and `base.json` (the board inside the current file, and the last board taken from it), `issued-<rev>.json` and `base-<rev>.json` for every file ever written (a stale copy is diffed against `base-<its rev>.json`, and its clashes are everything that changed on disk since that base, by id and field), and every block kept as text under `taken/`, `stale/` and `refused/`.

## 5. canvas-in exit codes

0 taken · 2 cannot read (no canvas written yet, clipboard unreachable) · 3 cut off, mangled, bad sum or chars, or a pasted board that fails the data check (a step in a missing row or stage or in a system row, a line end not on that board, a `lands_in` or `reads_from` id that is not a Before system row, a `writes` or `reads` record that does not exist, a record born in a row not on the After, a doubled id) · 4 another SOP's uid · 5 older copy than the last one taken · 6 stale (Claude changed the board since that file, or the copy is from an older file) · 7 a change the rules refuse · 8 self-check mismatch.
