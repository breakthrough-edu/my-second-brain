# Approved goldens of the SOP canvas

What `dev/sop-canvas-accept.py` compares the product's canvas with. Each file below was recorded by that harness with
`--page` and `--script` pointed at the frozen approved repo, `sop-canvas-light` at tag `approved-2026-12-19`
(commit a97cff3, which carries the `CV` guard fix for the read-only map), on 19/12/2026, on the public fixtures of
`../boards/` only (the shipped filter trader, with and without a vault, locked, empty, 60 steps, long Chinese words).

JW's yes: 19/12/2026, in the coordinating session, to Fable's integration plan section 9 question 1, "the After is
approved as it stands; record goldens from the light repo at tag approved-2026-12-19".

**The rule.** The harness fails any P1, P2 or P3 file whose sha256 is not in the table below ("a golden changed without
an approval line"). A new row goes in only with JW's yes for that change, written beside it with its date. A P4 (words)
file may be re-recorded by a maintainer for a wording fix, with one line in `CHANGES.md` carrying its new hash and why.

**P2 is a written checklist, not a recording.** Its `filed` column holds JW's ruling of 19/12 (question 2): the filed
map keeps the Master Table and the machine counts and drops the findings. The approved light page still shows the
findings on the filed map, so that one line fails against it by design and passes on the product from step 4b.

**Not in the approved page, so no golden** (named in the plan's gesture list; `--list` prints them): a line's rework
switch and reverse, `via` suggestions, clicking a dashed line to remove a touch, "Ask Claude about this step" (the Copy
note carries it), the reads-from drop menu (JW 19/12 question 3: Alt plus drag and the tick list only), and a reason
shown when a card is dropped on a system row (the approved Before snaps it back silently). Also recorded as the approved
behaviour, for a reviewer to look at: an empty board shows "Nothing drawn yet." and takes no person or stage from the
add capsule (Claude draws the first rows with `apply`), and moving a card to another person's row changes R with no toast.

| Golden | sha256 | Recorded from | JW's yes |
|---|---|---|---|
| p1/add-person-system-stage.json | 2d20d9d0e376acc908083d8a9714779d07513b196355ef5779702227c491d1d1 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/add-step-dblclick.json | 2d1599e7627c0800d36d9a7ad273c5f6477d860a48e5ad9784844bd1bb31e65a | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/add-step-esc.json | b560f9d851e35c7f0c758717ecdb03d0e57ee5636cc5eff52e0d9f12129bc116 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/after-delete-used-record.json | 80d7e74c39ddb263b496f270f12616d1988407cda3c81d4208a61a2cf79fda8e | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/after-drop-on-gate-bot.json | 4a2656cc5ee4d1febd3831836cfff8c60a54145418fea7d729c586fa28a2aaf4 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/after-hand-and-class.json | 20c7ea7e402a86f8ce88a615d9150a59deca046b3b5368bf460e68e7285310ab | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/after-records.json | 2343b0b4ac43793e824fb19050784de9a7928dc723b977cb37707ab21a0215db | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/after-teal-to-record.json | c10843aa646f8cb221c38f05b5643ffe383e313647d087832f69a0137a7a176f | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/big-board.json | 7a3d43de0b3777f2dc680a2744e148e0e9b6b7d97608b4d89a15c545eb8b08fd | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/blue-line-card-to-card.json | 6b17dd43946a2f3101c485250afdb68dbb2b4a974f8dd8dbcc2e5aa214d3f68e | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/blue-line-to-empty-cell.json | 7189a45e4144bdfb7d0a09da9b34aa8e04d3c904232fcb0c3c1203f580a78540 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/copy-note.json | f79c35610e3000f97f30c56a663e7a492fa40063c7d1660581036371b8783985 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/copy-twice.json | e2907762f88ba6caf3b54af08320529691f46f7c41650a3e7ccae81ea758cc69 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/delete-empty-row.json | 46d6b327c99c1be6667255a86b0189fb67b2441436898ac265b9c76b7b7a6ef6 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/delete-row-with-cards-undo.json | fa4e7ab8a19e2780bcdda65899b4cad2ccdc19c7e05b8c21132b7809aa7c50d1 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/delete-row-with-cards.json | fab0af953148dde6f92b0c758b9a2b2573954721a51e4c5097ac77b5a5d3fac6 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/delete-stage-with-cards.json | fda2c2e0fc99459d128f1db0d6559ffc78f28026cccc618a35c2ac788a99bef1 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/delete-step-keys.json | 5defce9110722eef61a012bca37f53ba31cc30e17966a97f370dac12bdae4bdf | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/drag-other-person.json | a23fa9d7300302567a7574df9f9123cd4641d0c27048a462c74c03797e519c49 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/drag-other-stage.json | f2b489ae4ba54170af6223bf4e06cdfd009a79ff8b7a12f6349646c84e413ee2 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/drag-slot-same-cell.json | 834ca43e964e6f9c9100da235e3a85448381255692a768f4bb0f7e0820ebca0d | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/duplicate-row-refused.json | 7249c9f284301f052dcbcf2c5117e9de06781ea4dcb364609654751f0541478b | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/edit-words-click-outside.json | 4b88d020649ac9ff53eddafd7cd292b61586e2ac9e6547256235d0af08dd13af | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/edit-words-enter.json | 2a65dd03827491446c7556492b87af11d1de1cf8d2279586311de55a5bd4850a | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/edit-words-esc.json | 3f4deb64a98715a544bed7a8840731fb2e0f643bcda8d0a24945dd846fabc645 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/empty-board.json | dbb9a7d6f0566712bb51834e8447daad2cba056f318c866a2e167ea10a9e4c08 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/line-remove.json | 3c1c447bd85cf05c76fbecf96ae61981e801dc6eb3b9970d1552e3759791bb56 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/line-self-and-twice-refused.json | fa985b19493e5638556038eadfc10f75c4bd23e665f90389e71af08190312fc7 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/line-via.json | 69f6a5dbe066a4b3ef42b7bc384679e9d3be229ce5a588e97cdcc502dfbf9d39 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/locked-refuses.json | 37b45be61243e2c0c55a2bce27584dd07099e776c6ec42f330cee488a39a679c | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/long-words.json | b9c964c30b2ace89ef96ef46e951bd48f67c05624d6addb6b971c9b7536a0a67 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/no-vault-gestures.json | 0f45fa2d705b4b0014a4e5802f318c1605c6d094e31f3776f4b6721e7158fd8a | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/owner-row-stays.json | 0d603c8620115c2f9c44eac91bfe6091cdd398bc32c3feda078d125e26a19758 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/panel-lands-and-reads.json | d8459fe4ad391c7b002dcc4f49120727240e52ecd35d58dc1e6597c9c2b0f31b | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/raci-panel.json | 7d16f2ff7fd08150975ecf5a585c417f4b8af6a03531e6bb096b578222eb70bb | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/read-first-bookmark.json | c3650089ca4c90dcf45e4c8491f0f1ea0d66d8470069c31622f2be5676588428 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/reload-newer-banner.json | 524ee2f209f70d847ed619e1a67674c73b27b510eacf41b89ce439378784c1c4 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/rename-person-cascades.json | cac8ba9614b8d1894277d9ed8ee4d6747be3bd6629bee5d56fac240cb466da78 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/rename-pipe-refused.json | 836ee5574ffe53724f2b9588e9856b242d666467a9c6abde8b58fc3b3ea44ccd | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/rename-stage-and-system.json | 17a1991e951f6ff7a863cee413ce71bec9ff2e3b99d1ca41ab35cbb27849d47c | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/reorder-lane-and-stage.json | ee75cb3b5e20bef127d7262747fd9ac87afd3021c9cfa383604135c0e7f685aa | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/resize-stage.json | c8f0316a8932a19f95cea5d895621ac01c0960ddcabc2c4994c84fee0a8282fb | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/restore-after-reload.json | fdd38491672315d4fcd1ebc9a0cbf4b535abacae4565dfadb2484c0cb2936274 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/teal-alt-reads-from.json | 3f00ebdfe58d528817f7857cc65ead3d43f52d170cc4065c8afecb89ea9b715b | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/teal-lands-in.json | 07260e8644ab1b070304146522f153bf1bc16bf525b36e30e15f702ba61f1aa8 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/teal-twice-refused.json | 654cf1c2dbb44c2d4de692faa07a00f66b558754f997ca0701f68015cc49dc12 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/title-edit.json | e7d97b4c2ee0c30bf7b1a4d6e704550517eb22a62fed8efada97bf3ed27290b4 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/two-tabs.json | 950f58f7a68d0f76ddcc2cf6fe58a8c1c9b8daae02bb18f03e8a6bf3e53b6752 | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/undo-redo-across-delete.json | ba9eb80f8a241b80f79e05c2040de32d1645e858b5738f26a3b9ce11a6b1a4cb | sop-canvas-light a97cff3 | 19/12/2026 |
| p1/views-and-lens.json | 93578fd60464771f56d154ad8e98b343544df1b4381374804c423a3dd410e3c2 | sop-canvas-light a97cff3 | 19/12/2026 |
| p2-parts.json | 79d421cf041844ba8f8bcdc8f4296a35e3d5f88f19ecce0e1935b555c7a89309 | sop-canvas-light a97cff3 | 19/12/2026 |
| p3-look.json | 75663f293e0f1df509241f72a4783f0d18ac88336e564658949736d3fdc7654c | sop-canvas-light a97cff3 | 19/12/2026 |
| p4-words.json | 7a4f7f48ffd673d80db63b6cdcf1f554e29ac2347a6aec4035163d19e7a0699f | sop-canvas-light a97cff3 | 19/12/2026 |
