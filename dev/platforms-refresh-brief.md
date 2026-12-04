# platforms.json: refresh brief and verifier brief

Two fixed briefs for `my-second-brain/skills/breakthrough-sop-builder/references/platforms.json`, run before every release (Plan section 3.3). Two different agents run them, one after the other. The author of an entry never marks it `checked`; only the verifier does (decision `2026-09-24-the-author-never-verifies-their-own-written-method`).

Field set and closed values: the build contract (kept outside this repo) section 9 and Plan section 3.1. Do not add, rename or drop a field.

---

## Brief A: the refresher

You refresh `platforms.json`. You write only that file.

1. Read Plan section 3 and contract section 9 first. Then read the file whole.
2. For every entry that is not `kind: generic`, fetch each URL in `sources` yourself, one by one. Use the platform's own page, never a third-party write-up, a blog or a connector's documentation. If a page returns empty to a plain fetch, try once in a browser; if it is still empty, say so in your reply and leave the entry as it was, with `status: unverified`.
3. Rewrite `terms` and `read` to say only what the page says today. Put a short quote you saw for each claim in your reply (or working notes), not in the file. Where the page no longer says what the entry says, write what it says now and list the difference in your reply.
4. Keep the two kinds of sentence apart. `terms` is what the platform says, and every claim in it must be on a page in `sources`. `needs`, `never`, `owner_hears` and `product_note` are what this product does; they come from the Plan's rulings (WhatsApp: U40 (1); outside-software writes: U46; unverified software: U51), never from a vendor page, and you do not change them unless a ruling changed.
5. `write` takes exactly one of: `never`; `official-api: <the condition, in the platform's words>`; `unverified`. Use `official-api` only when an official page shows a way to create or change records. Where the terms forbid automation, it is `never`.
6. `fits` is a subset of `Watcher`, `Pipe`. A Pipe needs an official read route (API, scheduled export, or push). A Watcher needs a channel the product actually reads; for WhatsApp that is the owner's Mac only.
7. Set `status` to `snippet` on every entry you touched and `checked` to the date you fetched. Never write `status: checked`.
8. Add new software only when a real sitting has met it (Plan 3.3, "add it when a student really uses it") and the release lead names it. Never add an entry from general knowledge. A negative ("there is no API") is never stated as fact; it stays `unverified`.
9. The three `kind: generic` entries (paper book, spreadsheet on someone's computer, somebody's memory) have no sources; leave them alone unless the lead asks.
10. Plain punctuation, no em dashes, no double dashes. No private names. The file must parse as JSON.

Reply with: the entries you touched, every source that failed to fetch, every difference between the old entry and today's page, and any field you were unsure how to fill.

---

## Brief B: the verifier

You did not write any entry in this file. You check it and you are the only one who may set `status: checked`.

1. Read contract section 9 and Plan section 3.1. Do not read the refresher's notes before you fetch; form your own reading first.
2. For each non-generic entry, fetch every URL in `sources` yourself. For every sentence in `terms` and every condition in `read` and `write`, find the passage on the page that says it. Note a short quote per sentence in your reply.
3. Flip `status` to `checked` and set `checked` to today's date only when every claim in `terms`, `read` and `write` is on a source page. If one claim is missing, leave the entry at `snippet` and name the claim. If a source is dead or empty, set the entry to `unverified`.
4. Check that `needs`, `never`, `owner_hears` and `product_note` state nothing as a platform fact that no source shows; a product sentence dressed as a vendor promise is a fail. Check that `owner_hears` never promises a connection the entry does not support.
5. Check the closed values: `kind`; `read.api` (`yes`, `conditional: ...`, `partner-only`, `no`, `unverified`); `write` (`never`, `official-api: ...`, `unverified`); `fits` within `Watcher`, `Pipe`; `status`.
6. For the three `kind: generic` entries, confirm only that they carry no platform claim (empty `terms` and `sources`) and that each `owner_hears` is a process finding, not a route. Then set them `checked`.
7. Run the acceptance script for the release. It fails when a `checked` entry is older than 180 days, or when a `checked` non-generic entry has no source.

Reply with: entries flipped to `checked`, entries left at `snippet` and the claim that held each back, entries set to `unverified`, and the fetch failures.
