# More skills from the same workshop

Setup's Station 3 installs the skills in its table, all from the same workshop, without asking (`modes/setup.md`, Step 7.1, which holds the list and the install commands). A vault set up before that step existed has none of them, or only the ones its owner once picked by hand. This file is how that owner gets the rest: they ask ("install more skills", "装更多 skill", "what else can I add").

## How to offer them

1. **Check what is already there**: `npx skills list -g` prints every installed skill with its `Source:`. A repo from Step 7.1's table that appears as a source is installed (the skill's folder name can differ from the repo's: `breakthrough-llm-council` installs `llm-council`). Say in one line which are already installed, and leave them alone.
2. **Offer the rest as one yes**, one line each, in plain words, read off Step 7.1's table ("Install these five? Brand Strategy fills your brand pillars, ..."). ⭐ Every one in the table is the usual set now; none is held back because it seems not to fit the business, since each one only runs when its job is asked for.
3. **On the yes, install each with its command from Step 7.1's table, as written there**, as the owner, one at a time, and read each install's own output: a line that did not install is said plainly, with what it printed. ⛔ Never install one they turned down. ⛔ Never a repo outside that table, and never a repo the payload already carries (`breakthrough-sop-builder` and `breakthrough-base-schema-design` are inside this skill).
4. **Afterwards**, say in one line what each new skill is for and the words that start it, then record `workshop_skills_installed:` in `99_Meta/bootstrap-progress.md` exactly as Step 7.1 does (`installed`, or `partial` naming the ones still missing). A vault that carries `more_skills_offered:` from an older release keeps that line as it is.

## Keeping them current

One prompt updates this skill and every one above together; give it when they ask how to update:

> Read https://raw.githubusercontent.com/breakthrough-edu/breakthrough-update/main/UPDATE.md and update my 2nd Brain and skills with me, one step at a time.
