# A laptop beside the desktop

For an owner with a laptop and a desktop Mac. Every machine (a Pipe, a Watcher, your Remote Port, the backup) needs a desktop Mac that stays on; the laptop goes out with you. There are two ways to keep the vault. Setup asks which at Step 3, only on a Mac with a battery, and records the answer as `vault_home:` in `99_Meta/bootstrap-progress.md`.

## (a) The vault on the desktop, reached from the laptop

Everything lives on the desktop: the vault, Claude Code, lark-cli, every machine. The laptop holds no copy; it is a way in. Setup runs on the desktop, at its screen or through one of the doors below, and records `vault_home: this-desktop` there.

**Tailscale, once, so the laptop reaches the desktop from anywhere.**

1. Install the **Tailscale app** on both computers: from the Mac App Store, or the standalone download from tailscale.com. It updates itself. ⛔ Never the open-source `tailscaled`, and never both on one computer.
2. Sign in on both with the same account, so both sit in one tailnet. If you already made your company's tailnet, use that one.
3. On the desktop, System Settings > General > Sharing: turn on **Screen Sharing** and **Remote Login**, each allowed for your own account only.
4. From the laptop, the Tailscale app lists the desktop by its name. That name is the address in the doors below.

**Three doors, all for you alone.**

1. **Screen Sharing**, which always works: the Screen Sharing app, or Finder > Go > Connect to Server, `vnc://<desktop name>`. You see the desktop's own screen, Obsidian and every Session on it.
2. **The Claude desktop app's SSH session**: add the desktop as an SSH connection in the Claude desktop app and open a Session there, in the vault's folder.
3. **Plain Terminal SSH**: `ssh <your short name>@<desktop name>`, then `claude` in the vault's folder. If Claude Code says it is not logged in, run `security unlock-keychain` once and type the desktop's Mac password. That one unlock serves your later SSH sessions too; after a restart it is needed again. lark-cli works over SSH either way.

⚠️ **If the desktop is also your company computer** (the company has one desktop), Remote Login there is for the maintenance account alone, so your only door is Screen Sharing. The company side's `set-up-the-company-computer.md` says why, in its "One desktop" section.

## (b) One copy on each, through Obsidian Sync (`vault_home: synced`)

Obsidian Sync (a paid Obsidian service) keeps one copy of the vault on each computer. **The desktop is home:**

- Stations 5 and 6 are done on the desktop.
- Every machine (Pipe, Watcher, Remote Port, backup) lives on the desktop.
- The laptop opens Sessions, captures and reads. If it needs Lark, sign in to lark-cli on the laptop too, with the same profile name.

What syncs is the vault. What does not is each computer's own install: Claude Code, this skill (the line in the README), and setup's per-computer steps (Step 6's command base link, 6.6's companion skills, 6.8's guards, 6.9's session memory). On the laptop, install the skill and ask a Session there to run those four steps against the synced vault; they add to the computer, never to the vault.

**The rules that go with it:**

- **The same macOS short name and the same vault path on both computers.** Files in the vault hold absolute paths.
- **Obsidian stays open on the desktop**, or what the Remote Port writes never syncs.
- **Only one computer pushes the wiki.** The first good push records that computer as `push_machine:` in `99_Meta/wiki-sync.md`; a push from the other computer pushes nothing and says so in one line. Make the first push from the desktop. To move it, set that key to the other computer's name (System Settings > General > Sharing, "Local hostname").
- **Let sync settle before "morning"**: open Obsidian on the laptop and wait until it shows synced, then open the day.

## After the desktop restarts

The Tailscale app runs only while someone is logged in at the desktop's screen. So after a restart (an update, a power cut):

1. **Someone on the office network unlocks it**: at its keyboard, or (with Remote Login on) `ssh <your short name>@<desktop's local name>` with your Mac password, which macOS takes as the FileVault unlock and then closes. On a desktop that is also the company computer, the company side's "One desktop" section says who does this.
2. **Then logs in at its screen**: at the keyboard, or over Screen Sharing from the office network.
3. Then lock the screen and stay logged in. Tailscale, your Remote Port and every machine of yours come back once step 2 is done; until then nothing reaches the desktop from outside the office.

Two things keep restarts rare: a **UPS** (a battery box between the wall and the desktop) rides out a short power cut, and **macOS updates set to download only** (System Settings > General > Software Update > Automatic updates: download, do not install) wait to be installed when someone is at the office.
