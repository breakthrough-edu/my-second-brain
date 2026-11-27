# More skills from the same workshop

The owner asks for them ("install more skills", "装更多 skill", "what else can I add"), or says yes to the one line Station 3's close says about them. Nothing in this vault needs any of them; they are the tools people who run this system tend to want next.

## How to offer them

Show the two lists below in plain words, one line each, and ask once which ones they want. ⭐ **The first list is the usual pick**: offer it as one yes ("install these five?"). The second list is asked one line each, only the lines that fit what you already know about their business from the vault (a business with no Meta ads never hears the Meta line).

Install each one they choose with the command on its line, as the owner, one at a time, and read each install's own output: a line that did not install is said plainly, with what it printed. ⛔ Never install one they did not choose. ⛔ Never install a repo the payload already carries: `breakthrough-sop-builder` and `breakthrough-base-schema-design` are already inside this skill, so `breakthrough-database-skills` is installed with `--skill` for its one other skill only.

Afterwards, say in one line what each new skill is for and the words that start it, then record `more_skills_offered: true` in `99_Meta/bootstrap-progress.md` (the line Station 3 says is not repeated after that).

## The usual pick

| Skill | What it does | Install |
|---|---|---|
| Brand Strategy | Fills the eight brand pillars setup left empty, one pillar at a time, from evidence in the vault, the owner ruling on each | `npx skills add -g breakthrough-edu/breakthrough-brand-strategy` |
| LLM Council | Puts a hard decision to five advisers with different lenses and a chairman's verdict; runs only when called ("council this") | `npx skills add -g breakthrough-edu/breakthrough-llm-council` |
| Meeting Scribe | Turns a meeting recording into a corrected transcript, a visual canvas and a summary; transcribes on this computer | `npx skills add -g breakthrough-edu/breakthrough-meeting-scribe` |
| Evaluator Agent | Sets up an independent checker that reviews finished work before it is trusted | `npx skills add -g breakthrough-edu/breakthrough-evaluator-agent` |
| Grill Me | Questions a plan hard, one question at a time, until its gaps show ("grill me") | `npx skills add -g breakthrough-edu/breakthrough-grill-me` |

## When it fits the business

| Skill | Offer it when | Install |
|---|---|---|
| Database to Dashboard | they keep data in a Lark Base and want reports from it | `npx skills add -g breakthrough-edu/breakthrough-database-skills --skill breakthrough-database-to-dashboard` |
| Meta performance | they run Meta (Facebook, Instagram) ads | `npx skills add -g breakthrough-edu/breakthrough-meta-performance-skills` |
| Content Engine | they plan content in Chinese (it works in Chinese only) | `npx skills add -g breakthrough-edu/breakthrough-content-engine` |

## Keeping them current

One prompt updates this skill and every one above together; give it when they ask how to update:

> Read https://raw.githubusercontent.com/breakthrough-edu/breakthrough-update/main/UPDATE.md and update my 2nd Brain and skills with me, one step at a time.
