#!/usr/bin/env python3
"""registry.py: the registry Base and the Data Hub, built from registry-schema.json.

The registry is company configuration (Table Registry, later Machine Registry
and Brain Registry). The Data Hub is company data. They are two Bases from the
first day, because a Lark app is given a whole Base or nothing: a machine that
reads its settings from the same Base as the data would read all the data too.

Every verb runs lark-cli as the Chief (`--as user`), from the Chief's own
Session. Nothing here trusts `ok:true`: every create is read back with a
different verb (+table-list, +field-list, +record-list, +permission-get-setting)
and compared with the schema file.

VERBS
  create              Build both Bases, Table Registry and Registry Info, close
                      link sharing on both, read everything back, write the
                      state file. Refuses when the state file already exists.
  check               Read everything back and compare with the schema file
                      (names, types, select options), and read every Approval
                      and Actions line. Exit 0 only when all of it matches.
  schema-version      Read the registry's Schema version cell and compare it
                      with this file's. Machines run this first and refuse to
                      start on a mismatch.
  add-registry KIND   KIND is machine, brain, staff or knowledge. Machine Registry
                      is built the day the first machine is installed; Brain
                      Registry and Staff Roster when the company goes
                      organization; the Knowledge Map in the first knowledge
                      map sitting (knowledge_map.py writes its rows). Run on a table
                      that exists, it adds the columns the schema has and the
                      table lacks, and changes nothing else.
  add-intake          Make the third Base, Intake, close its sharing
                      and read it back; the day the first Watcher that reads an
                      Intake Table is installed.
  stamp-source-table  Give a Data Hub Source table its Owner, Created by and
                      Last modified by columns (Station 6 calls this).
  register-table      Write (or update) one Data Hub table's Table Registry
                      row: name and ID read from the Data Hub, Source or
                      Mirror, Data Owner, Backup, Row count, and, when given,
                      the Chief-only approval columns. Refuses an Approval
                      line that does not read and a Source table without its
                      three stamped columns. Station 6 calls this; nobody
                      types a Table Registry row by hand.
  register-machine    Write (or update) one Machine Registry row on install day:
                      name, kind, what it does, source, route, actions, where
                      its key lives and whose account it hangs on, which
                      computer, install date, schedule. Refuses an Actions
                      line that does not read, a Pipe whose Actions name a
                      table that is not a Mirror, and a Watcher without
                      a Confirmer or whose Actions are not 'creates' lines on
                      stamped Source tables, and a Gate bot without its
                      group (--chat) or menu, or whose menu names a table it
                      may not touch. With --app-id it also writes the
                      row's App ID (never the Secret). Built by is the person
                      running it unless --built-by names another (ou_...).
                      Reads every column back. The company layer's other
                      verbs live in org.py.
  key-typed           Right after a person types a machine's App Secret: add
                      them to that row's Secret seen by (--machine, --person
                      me or ou_...) and read the row back. Never removes
                      anyone. The leaving checklist reads it.
  remove-machine      Date a Machine Registry row's 'Removed on' and change
                      nothing else. The row is never deleted.
  share-to-app        Share the Data Hub (edit) and the registry Base (view) to
                      one machine's own Lark app, and read both back. Never
                      full access. With --kind Watcher: the registry
                      (view) and the Intake Base (edit), never the Data Hub.
  set-wiki-folders    Share each wiki folder a Gate bot answers from to its
                      app (view, the folder and every page under it), read
                      each share back, then write the row's Wiki folders cell
                      and read it back. Nothing is written when a
                      share does not read back.
  stamp-watcher-table Give a Data Hub Source table a Watcher writes its two
                      columns (Source Ref, Source Note).
  stamp-intake-table  Give an Intake Table its four receipt columns (Intake
                      Status, Data Hub record, Handled by, Handled at).
  stamp-mirror-table  Give a Data Hub Mirror table its four receipt columns
                      (Source Ref, Sync Status, Last Synced, Sync Note);
                      refuses a column of that name with another type.
  set-row-count       Write one Table Registry row's Row count and nothing else,
                      then read the row back (the backup calls this after a
                      good backup).
  remove-default-table
                      Remove the empty table Lark puts in every new Base,
                      once the Data Hub has a real table (Station 6). Refuses
                      when it holds anything, is registered, or is the only
                      table.
  close-sharing       Close link sharing and external access on one Base, limit
                      re-sharing, copying, downloading, exporting and printing
                      to people with full access, and read all five back.
                      `close-link-share` is the old name.
  refresh-descriptions
                      Rewrite registry column descriptions that differ from
                      the schema file; nothing else about a column changes.
  built-state         Write the JSON file the SOP scripts read for "built or
                      not" (skills/breakthrough-sop-builder/references/built-state.md).
  tables              One read of the Table Registry (name, role, row count,
                      near the plan's per-table row limit or not), for the
                      command base's session start. Read-only. Exit 5 when no
                      state file exists: the registry is not connected here.
  time-zone           Read every Base's time zone (Registry, Data Hub, and
                      Operations once it exists); with --set <zone>, set it
                      and read it back (Station 5, right after create; Step O3,
                      right after add-operations). Lark keeps dates and
                      "today" in the Base's own zone.
  scopes              Print one app's scope list as the developer console's
                      batch import (--for gate|support|auditor|lead|chief);
                      --check <Export file> or --check-app compares an app
                      with it and names every extra and missing scope.
  login-check         Read this profile's login for its whole list; a
                      MISSING says why (the app has not enabled it, Lark
                      cannot grant it, the login lacks it) and the Next.
  login-line          Print one login's whole line (the schema's logins).
  plan                Read, or with --set write, the company's Lark plan in
                      Registry Info: machines read it
                      there. Adds the column to a registry made before it.
  sharing-sweep       The Chief's weekly link sharing sweep, with
                      his own login on his own machine: every Base the state
                      names and every node of every Brain Registry subtree,
                      walked. Prints only what is open, by name and link;
                      --close (on his yes) closes each and reads it back. Then
                      one dated row in Operations' Sharing Sweeps, which the
                      Auditor reads. No organization: skipped in one line.
  staff-may-read      The Chief ticks (--on) or clears (--off) one Mirror's
                      'Staff may read' in the Table Registry (go-organization
                      Step O9), reads it back, and names the staff-roles run next.
                      Refused on a joiner's state, a table that is not a
                      Mirror, and a plan that is not Pro.

    python3 registry.py create --company "Acme" --state <path>/registry-state.json
    python3 registry.py check --state <path>/registry-state.json

Global options: --profile (a lark-cli profile; default is the active one),
--lark-bin (default `lark-cli` on PATH).

Exit codes: 0 done and read back · 1 a read-back did not match · 2 usage or
state problem · 3 lark-cli refused (the message says why) · 4 schema version
mismatch · 5 not connected (tables only: no state file on this machine).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "registry-schema.json")
BUILT_STATE_VERSION = 1

# lark-cli +field-list reports some types under other names than the create
# payload uses. Only names seen on lark-cli 1.0.97 go here.
TYPE_ALIASES = {
    "created_by": {"created_by", "createduser", "created_user"},
    "updated_by": {"updated_by", "modifieduser", "modified_user", "updateduser"},
}


class LarkError(Exception):
    """A lark-cli refusal, or a fact read from Lark that stops the verb.

    kind decides the Next line: "scope" (the login lacks a
    scope, named in scopes), "invalid" (Lark refused the request itself),
    "denied" (this login may not reach the object), "transient" (a timeout,
    a 5xx, a rate limit: the only kind that clears by waiting), "cli"
    (lark-cli itself refused a flag or a verb this script passed, before
    anything reached Lark: a product fault) or "other".
    """

    def __init__(self, message, kind="other", scopes=(), code=""):
        Exception.__init__(self, message)
        self.kind = kind
        self.scopes = list(scopes)
        self.code = code


_SCOPE_NAME = re.compile(r"\b[a-z_]+(?::[A-Za-z0-9_.]+)+\b")
# lark-cli's own refusal of the command line, made before any call reaches Lark (lark-cli 1.0.97:
# type validation, subtype invalid_argument, "unknown flag \"--yes\" for \"lark-cli base +advperm-enable\"",
# seen on a real Pro tenant).
_CLI_REFUSED = re.compile(r"unknown (?:shorthand )?flag|unknown command|flag needs an argument|"
                          r"required flag\(s\)|invalid argument \"[^\"]*\" for \"-")
_TRANSIENT = re.compile(r"timeout|timed out|http 5\d\d|\b50[0-4]\b|connection (?:reset|refused|closed)|"
                        r"temporarily|try again later|rate limit|too many requests|\b429\b|99991400|\beof\b")


def classify_lark(code, etype, message, hint=""):
    """(kind, scopes) of one lark-cli refusal; see LarkError."""
    code = str(code or "")
    blob = " ".join([code, etype or "", message or "", hint or ""]).lower()
    if not code and _CLI_REFUSED.search(message or ""):
        return "cli", []
    if code in ("99991672", "99991679") or ("scope" in blob and any(
            w in blob for w in ("required", "missing", "not cover", "lack", "not granted", "grant"))):
        i = blob.find("scope")
        tail = " ".join([message or "", hint or ""])
        tail = tail[tail.lower().find("scope"):] if "scope" in tail.lower() else tail
        scopes = []
        for name in _SCOPE_NAME.findall(tail):
            if name not in scopes and not name.startswith(("http:", "https:")):
                scopes.append(name)
        return "scope", scopes
    if _TRANSIENT.search(blob):
        return "transient", []
    if any(w in blob for w in ("permission", "forbidden", "not authorized", "no access")) or \
            code in ("91403", "131006", "1063002"):
        return "denied", []
    if (etype or "").lower() == "validation" or "invalid" in blob or code in ("1063001", "99992402"):
        return "invalid", []
    return "other", []


def lark_next(exc, again, profile=None):
    """The Next line for a LarkError: a step that can work, by the error's kind."""
    kind = getattr(exc, "kind", "other")
    if kind == "cli":
        return ("lark-cli itself refused the command line this script built (its message is above), before anything "
                "reached Lark: nothing was changed, and no ID, login or app Bot setting can fix it. It is a fault in "
                "the product to report: send this whole STOPPED line and what `lark-cli --version` prints to whoever "
                "supports this install. Running it again unchanged cannot pass; once a fixed script is in place, run "
                "%s." % again)
    if kind == "transient":
        return "run %s again once Lark answers: it is safe to repeat." % again
    if kind == "scope":
        p = profile or "<the lark_profile in bootstrap-progress>"
        names = list(getattr(exc, "scopes", []))
        try:
            schema = load_schema()
            want = login_scopes(schema, "founder")
        except (OSError, ValueError, KeyError):
            schema, want = None, []
        # Lark often names every scope that would do (drive:drive, drive:drive:readonly, ...,
        # bitable:bitable): when one of them is on the login's own list, the whole line covers it.
        extra = [] if any(x in want for x in names) else names
        what = ("a scope Lark names (%s)" % ", ".join(names)) if names else "a scope (Lark's message above names it)"
        if schema is None:
            line = "the login line of modes/setup.md Station 5 Step 10 item 4"
        else:
            line = "`%s`" % login_line(schema, "founder", p, extra)
        return ("the login of profile %s lacks %s, and waiting will not add it. Log in again with the login's whole "
                "line, which asks for everything the login needs, never the missing scope alone (a re-login that "
                "grants anything new replaces the login's grants): %s, hand over the link, finish with "
                "`--device-code`, and run `registry.py --profile %s login-check`, which also says when the app "
                "itself has not enabled a scope; then run %s." % (p, what, line, p, again))
    if kind == "invalid":
        return ("Lark refused the request itself as invalid (its message is above), so running it again unchanged "
                "cannot pass. Check every ID in the command against Lark. When the call shares a Base or a page "
                "with an app, that app needs Bot turned on and a published version: Lark refuses a share to an app "
                "without Bot with 'Invalid parameter'. Then run %s." % again)
    if kind == "denied":
        return ("this login may not reach that object (Lark's message is above). Whoever owns it shares it with "
                "this account, or the person whose login reaches it runs the step; then run %s." % again)
    return ("Lark's message above names the cause, and it will not clear by waiting alone. Deal with that, then "
            "run %s: it is safe to repeat." % again)


def _schema_key(schema, dotted):
    val = schema
    for key in dotted.split("."):
        val = val[key]
    return val


# The two setup paths' Role values. Rows written before the rename hold the old
# value (Founder, HOD); every read takes it as the new one, every write writes the new.
ROLE_OLD_NAMES = {"Founder": "Chief", "HOD": "Lead"}


def role_name(value):
    """A Role value as read from Lark, old names taken as the new: Founder reads as Chief, HOD as Lead."""
    text = value if isinstance(value, str) else ""
    return ROLE_OLD_NAMES.get(text.strip(), text.strip()) if text else value


# --for on scopes, login-check and login-line takes the role names; the schema keeps its keys.
FOR_NAMES = {"founder": "chief", "hod": "lead", "joiner": "lead"}
SCOPES_FOR = {"chief": "founder", "lead": "hod"}
LOGINS_FOR = {"chief": "founder", "lead": "joiner"}


def for_name(kind):
    """The --for value a person types for a schema key: chief for the Chief's key, lead for both Lead keys."""
    return FOR_NAMES.get(kind, kind)


def login_scopes(schema, which, missing=()):
    """A login's whole scope list (the schema's logins): its list, then also, then any other missing scope, once each."""
    entry = schema["logins"][which]
    base = entry["scope"] if "scope" in entry else _schema_key(schema, entry["scope_from"])
    # also_from: other lists this login must hold too, read where they live
    # (the Chief's one login carries the Remote Port's reads, so it is never asked twice)
    borrowed = [n for key in (entry.get("also_from") or []) for n in _schema_key(schema, key)]
    out = []
    for name in list(base) + list(entry.get("also") or []) + borrowed + list(missing or []):
        if name and name not in out:
            out.append(name)
    return out


def login_line(schema, which, profile, missing=()):
    """The one line every login file and remedy prints for a login (logins.line); never the missing scopes alone."""
    entry = schema["logins"][which]
    return "lark-cli auth login --profile %s%s --scope \"%s\" --no-wait --json" % (
        profile, " --recommend" if entry.get("recommend") else "", " ".join(login_scopes(schema, which, missing)))


def broader_scopes(schema):
    """{narrow: [broader, ...]} from scope_supersets: what a login may hold instead."""
    out = {}
    for pair in schema.get("scope_supersets", {}).get("pairs", []):
        out.setdefault(pair["covers"], []).append(pair["broader"])
    return out


class Mismatch(Exception):
    pass


class Refused(Exception):
    """An argument the verb will not act on; nothing was written."""


def load_schema(path=SCHEMA_PATH):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# [lark-cli plumbing]

class Lark:
    def __init__(self, profile=None, lark_bin=None, log=None):
        self.profile = profile
        self.bin = lark_bin or "lark-cli"
        self.log = log or (lambda msg: print(msg, file=sys.stderr))

    def run(self, args, as_user=True):
        cmd = [self.bin] + list(args)
        if self.profile:
            cmd += ["--profile", self.profile]
        if as_user:
            cmd += ["--as", "user"]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  universal_newlines=True)
        except FileNotFoundError:
            raise LarkError("lark-cli not found: %s" % self.bin)
        env = _parse_json(proc.stdout) or _parse_json(proc.stderr)
        if proc.returncode == 0 and env and env.get("ok") is True:
            return env.get("data") if env.get("data") is not None else {}
        err = (env or {}).get("error") or {}
        msg = err.get("message") or (proc.stderr or proc.stdout).strip()[:400]
        hint = err.get("hint") or ""
        code = str(err.get("code") or "")
        kind, scopes = classify_lark(code, err.get("type") or "", msg, hint)
        raise LarkError("lark-cli %s refused: %s%s%s" % (
            " ".join(args[:2]), msg, (" [hint: %s]" % hint) if hint else "",
            (" (Lark code %s)" % code) if code else ""), kind=kind, scopes=scopes, code=code)

    def auth_missing(self, scopes):
        """The scopes of this list the profile's login lacks, read with `auth check` (nothing is changed)."""
        cmd = [self.bin, "auth", "check", "--scope", " ".join(scopes), "--json"]
        if self.profile:
            cmd += ["--profile", self.profile]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        except FileNotFoundError:
            raise LarkError("lark-cli not found: %s" % self.bin)
        env = _parse_json(proc.stdout) or _parse_json(proc.stderr) or {}
        body = env.get("data") if isinstance(env.get("data"), dict) else env
        if "missing" not in body and "granted" not in body:
            err = env.get("error") or {}
            msg = err.get("message") or (proc.stderr or proc.stdout).strip()[:400]
            kind, names = classify_lark(err.get("code"), err.get("type") or "", msg, err.get("hint") or "")
            raise LarkError("lark-cli auth check refused: %s" % msg, kind=kind, scopes=names)
        missing = set(body.get("missing") or [])
        if body.get("ok") is False and not missing and body.get("granted") is not None:
            missing = set(scopes) - set(body["granted"])
        return [x for x in scopes if x in missing]

    def user_login(self):
        """'ready', 'missing' (no user logged in on this profile at all) or None when unread."""
        return self.identities()[0]

    def identities(self):
        """(user status, bot status) from `lark-cli auth status --json`, each None when unread.

        It reads the profile's own config; its answer carries identities.user.status and
        identities.bot.status (seen on a real tenant: "User identity: missing
        (no user logged in)"; on a bot's profile, bot ready,
        user missing). Nothing is changed."""
        cmd = [self.bin, "auth", "status", "--json"]
        if self.profile:
            cmd += ["--profile", self.profile]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        except (FileNotFoundError, OSError):
            return None, None
        env = _parse_json(proc.stdout) or _parse_json(proc.stderr) or {}
        body = env.get("data") if isinstance(env.get("data"), dict) else env
        ids = (body.get("identities") or {}) if isinstance(body, dict) else {}
        out = []
        for who in ("user", "bot"):
            one = ids.get(who) if isinstance(ids, dict) else None
            out.append(one.get("status") if isinstance(one, dict) else None)
        return tuple(out)

    def app_scopes(self):
        """(the user scopes this profile's own app enables, None) or (None, why it could not be read).

        lark-cli 1.0.97 `auth scopes --profile <p>` reads the app's enabled scopes
        (its answer: appId, count, tokenType, userScopes). Nothing is changed.
        """
        cmd = [self.bin, "auth", "scopes", "--json"]
        if self.profile:
            cmd += ["--profile", self.profile]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        except FileNotFoundError:
            return None, "lark-cli not found: %s" % self.bin
        env = _parse_json(proc.stdout) or _parse_json(proc.stderr) or {}
        body = env.get("data") if isinstance(env.get("data"), dict) else env
        if proc.returncode == 0 and isinstance(body.get("userScopes"), list):
            return list(body["userScopes"]), None
        err = env.get("error") or {}
        msg = err.get("message") or (proc.stderr or proc.stdout).strip()[:300] or "exit %d" % proc.returncode
        code = err.get("code")
        return None, "%s%s" % (msg, (" (Lark code %s)" % code) if code else "")

    def api(self, method, path, params=None, data=None):
        """One raw Open API call: query parameters go in --params, never in the path.

        lark-cli 1.0.97 refuses a path that carries a query string or a
        fragment ("path must not contain a query string or fragment", exit 2),
        so a path holding either is refused here before anything is sent. The
        reply is read through api_body: lark-cli may keep Lark's whole
        body ({code, msg, data}) or hand back only its data.
        """
        if "?" in path or "#" in path:
            raise ValueError("api path carries a query string or fragment: %s (pass --params)" % path)
        args = ["api", method, path]
        if params:
            args += ["--params", json.dumps(params)]
        if data is not None:
            args += ["--data", json.dumps(data)]
        return api_body(self.run(args))

    # Base verbs

    def base_create(self, name, table_name=None, fields=None):
        args = ["base", "+base-create", "--name", name]
        if table_name:
            args += ["--table-name", table_name, "--fields", json.dumps(fields)]
        # A first table named here gets its view renamed by the caller, after the sharing lock: the lock is
        # always the next call after +base-create.
        return self.run(args)

    def base_time_zone(self, token):
        """The Base's time zone as Lark reads it back; "" when none was ever set."""
        data = self.run(["base", "+base-get", "--base-token", token])
        base = data.get("base", data) if isinstance(data, dict) else {}
        return (base or {}).get("time_zone") or ""

    def base_set_time_zone(self, token, zone):
        # No typed lark-cli verb changes a Base after it exists (1.0.97); the
        # Base v3 PATCH does, measured on a free org.
        return self.api("PATCH", "/open-apis/base/v3/bases/%s" % token, data={"time_zone": zone})

    def table_list(self, base):
        data = self.run(["base", "+table-list", "--base-token", base])
        return _items(data, "tables")

    def table_create(self, base, name, fields):
        data = self.run(["base", "+table-create", "--base-token", base, "--name", name,
                         "--fields", json.dumps(fields)])
        self.english_view(base, name)
        return data

    DEFAULT_VIEW = "Grid"

    def english_view(self, base, table_name):
        """Name a new table's default view `Grid`, and read it back.

        Lark names the view of a table made through the API in its own default
        language (seen: グリッド). lark-cli has `+view-rename`. Never fatal: a
        table whose view keeps the other name still works, so this says so in
        one WARNING line and the build goes on. Returns the name read back."""
        try:
            t = find_table(self.table_list(base), name=table_name)
            if not t:
                return None
            views = self.view_list(base, t["id"])
            if not views or views[0].get("name") == self.DEFAULT_VIEW:
                return views[0].get("name") if views else None
            first = views[0]
            self.run(["base", "+view-rename", "--base-token", base, "--table-id", t["id"],
                      "--view-id", first.get("id") or first.get("view_id") or first.get("name"),
                      "--name", self.DEFAULT_VIEW])
            back = (self.view_list(base, t["id"]) or [{}])[0].get("name")
        except LarkError as exc:
            back, why = None, str(exc)
        else:
            why = "Lark read it back as %r" % back
        if back != self.DEFAULT_VIEW:
            print("WARNING: the view of table '%s' is not named %s (%s). The table works; rename the view "
                  "by hand in Lark when convenient." % (table_name, self.DEFAULT_VIEW, why))
        return back

    def field_list(self, base, table):
        data = self.run(["base", "+field-list", "--base-token", base, "--table-id", table])
        return _items(data, "fields")

    def view_list(self, base, table):
        # data.views[{id, name, type}] (lark-cli 1.0.97, free org)
        data = self.run(["base", "+view-list", "--base-token", base, "--table-id", table])
        return _items(data, "views")

    def field_update(self, base, table, field_id, body):
        # Full PUT in lark-cli's terms; refresh-descriptions sends the live
        # definition back with only the description changed.
        return self.run(["base", "+field-update", "--base-token", base, "--table-id", table,
                         "--field-id", field_id, "--json", json.dumps(body), "--yes"])

    def field_create(self, base, table, fields):
        return self.run(["base", "+field-create", "--base-token", base, "--table-id", table,
                         "--json", json.dumps(fields)])

    def record_upsert(self, base, table, values, record_id=None):
        args = ["base", "+record-upsert", "--base-token", base, "--table-id", table,
                "--json", json.dumps(values)]
        if record_id:
            args += ["--record-id", record_id]
        return self.run(args)

    def table_delete(self, base, table):
        # High-risk write in lark-cli's terms. Only remove-default-table calls
        # it, after proving the table is Lark's empty default.
        return self.run(["base", "+table-delete", "--base-token", base, "--table-id", table, "--yes"])

    def record_list(self, base, table):
        """All rows as dicts {field name: value}, plus '_id'."""
        rows, offset = [], 0
        while True:
            data = self.run(["base", "+record-list", "--base-token", base, "--table-id", table,
                             "--limit", "200", "--offset", str(offset), "--format", "json"])
            names = data.get("fields") or []
            ids = data.get("record_id_list") or []
            matrix = data.get("data") or []
            for rid, row in zip(ids, matrix):
                rec = {"_id": rid}
                for name, val in zip(names, row):
                    rec[name] = val
                rows.append(rec)
            if not data.get("has_more") or not matrix:
                return rows
            offset += len(matrix)

    # Drive permission verbs

    def sharing_close(self, token, settings):
        # High-risk write in lark-cli's own terms; these settings are the
        # default for both Bases by design, so --yes is part
        # of the step.
        return self.run(["drive", "permission.public", "patch", "--token", token,
                         "--type", "bitable", "--data", json.dumps(settings), "--yes"])

    def member_add(self, token, app_id, perm, kind="bitable"):
        # High-risk write in lark-cli's terms. +member-add overwrites: sending
        # a lower perm silently downgrades, so one grant per call. kind "wiki"
        # shares a wiki node and every page
        # under it (perm_type container, as org.py's wiki shares do).
        args = ["drive", "+member-add", "--token", token, "--type", kind,
                "--member-type", "appid", "--member-id", app_id, "--perm", perm]
        if kind == "wiki":
            args += ["--perm-type", "container"]
        return self.run(args + ["--yes"])

    def member_list(self, token, kind="bitable"):
        """-> [{member_id, member_type, perm, perm_type}] (lark-cli 1.0.97, free org;
        kind "wiki" not yet read on a real tenant: a known limitation)."""
        data = self.run(["drive", "+member-list", "--token", token, "--type", kind])
        return _items(data, "items")

    def member_remove(self, token, app_id, kind="bitable"):
        # High-risk write: takes the app off one Base or wiki node.
        # The documented Open API path, proved on a real Lark tenant for Bases (an
        # app taken off two Bases and read back); taking an app off a wiki node
        # this way has not been tried on a real tenant (a known limitation).
        # Its query goes in --params: lark-cli 1.0.97 refuses it in the path.
        return self.api("DELETE", "/open-apis/drive/v1/permissions/%s/members/%s" % (token, app_id),
                        params={"type": kind, "member_type": "appid"})

    def whoami(self):
        """The tenant and person this profile acts as, before any write."""
        data = self.api("GET", "/open-apis/authen/v1/user_info")
        return {"tenant_key": _find_key(data, "tenant_key"), "name": _find_key(data, "name"),
                "open_id": _find_key(data, "open_id")}

    def sharing_read(self, token, keys):
        """-> {key: value} for each key, read with drive +permission-get-setting."""
        data = self.run(["drive", "+permission-get-setting", "--token", token, "--type", "bitable"])
        found = {k: _find_key(data, k) for k in keys}
        missing = [k for k, v in found.items() if v is None]
        if missing:
            raise LarkError("permission read-back carried no %s: %s" % (
                ", ".join(missing), json.dumps(data)[:300]))
        return found


def _parse_json(text):
    if not text:
        return None
    start = text.find("{")
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except ValueError:
        return None


def _items(data, key):
    if isinstance(data, list):
        return data
    for k in (key, "items", "data"):
        val = data.get(k) if isinstance(data, dict) else None
        if isinstance(val, list):
            return val
    return []


def api_body(reply):
    """The body of an `api` reply, whichever way lark-cli hands it over.

    lark-cli 1.0.97 answers {ok, identity, data}; Lark's own body inside it is
    either kept whole ({code, msg, data: {...}}) or reduced to its data. This
    returns the inner data in the first case and the reply itself otherwise.
    Fields a body carries beside its data (bot/v3/info's `bot`) stay readable
    through _find_key on the original reply.
    """
    if isinstance(reply, dict) and "code" in reply and isinstance(reply.get("data"), dict):
        return reply["data"]
    return reply if reply is not None else {}


def _find_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            hit = _find_key(v, key)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _find_key(v, key)
            if hit is not None:
                return hit
    return None


def _id_of(obj, *keys):
    for k in keys:
        if isinstance(obj, dict) and obj.get(k):
            return obj[k]
    return None


def _table_entry(t):
    return {"id": _id_of(t, "table_id", "id"), "name": _id_of(t, "table_name", "name")}


def _field_entry(f):
    return {"id": _id_of(f, "field_id", "id"), "name": _id_of(f, "field_name", "name"),
            "type": str(_id_of(f, "type", "field_type") or "").lower(),
            "options": (f.get("options") or (f.get("property") or {}).get("options") or []),
            "description": f.get("description") or "",
            "expression": f.get("expression") or (f.get("property") or {}).get("formula_expression") or ""}


# [schema helpers]

def field_payloads(spec):
    return [f["lark"] for f in spec["fields"]]


def type_matches(expected, actual):
    expected, actual = expected.lower(), actual.lower()
    if expected == actual:
        return True
    return actual in TYPE_ALIASES.get(expected, set())


def compare_fields(spec, live_fields, label):
    """Every schema field present with its type; no extra field. Returns problems."""
    problems = []
    live = {f["name"]: f for f in map(_field_entry, live_fields)}
    want = [f["lark"] for f in spec["fields"]]
    for w in want:
        got = live.get(w["name"])
        if not got:
            problems.append("%s: column '%s' missing" % (label, w["name"]))
        elif not type_matches(w["type"], got["type"]):
            problems.append("%s: column '%s' is %s, schema says %s" % (
                label, w["name"], got["type"], w["type"]))
        elif "options" in w:
            want_opts = [o["name"] for o in w["options"]]
            got_opts = [o.get("name") for o in got["options"]]
            # A Role column made before the rename offers Founder and HOD: read as Chief and Lead.
            if sorted(want_opts) != sorted(map(role_name, got_opts)):
                problems.append("%s: column '%s' offers %s, schema says %s" % (
                    label, w["name"], got_opts, want_opts))
        if got and type_matches(w["type"], got["type"]) and w.get("description") \
                and got["description"] != w["description"]:
            problems.append("%s: column '%s' description in Lark differs from registry-schema.json "
                            "(run `registry.py refresh-descriptions`)" % (label, w["name"]))
    extra = sorted(set(live) - {w["name"] for w in want})
    for name in extra:
        problems.append("%s: column '%s' is not in registry-schema.json" % (label, name))
    return problems


def find_table(tables, name=None, table_id=None):
    for t in map(_table_entry, tables):
        if (table_id and t["id"] == table_id) or (name and t["name"] == name):
            return t
    return None


# [state file]

def read_state(path):
    if not os.path.exists(path):
        raise SystemExit("no state file at %s: the registry is not connected here" % path)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


# [verbs]

def build_missing(state):
    """What a state file still lacks, in plain words; [] when the build is done.

    create writes "complete": false first and true last. A state file from
    before that flag counts as done when it names all four parts.
    """
    if state.get("complete") is True:
        return []
    missing = []
    if "registry_base" not in state:
        missing.append("the registry Base")
    if "data_hub_base" not in state:
        missing.append("the Data Hub Base")
    tables = state.get("tables", {})
    if "table" not in tables:
        missing.append("Table Registry")
    if "info" not in tables:
        missing.append("Registry Info")
    if state.get("complete") is False and not missing:
        missing.append("the Registry Info row")
    return missing


def _cmd(args, verb, *extra):
    parts = ["python3 registry.py"]
    if args.profile:
        parts.append("--profile %s" % shlex.quote(args.profile))
    return "`%s`" % " ".join(parts + [verb] + list(extra))


def finish_cmd(args, state):
    company = state.get("company") or getattr(args, "company", "") or "<company>"
    return _cmd(args, "create", "--company", shlex.quote(company), "--state", shlex.quote(args.state))


def not_finished(args, state, missing):
    return ("the registry build is not finished (missing: %s). Run %s to finish it: it first "
            "closes sharing on every Base already made, then builds what is missing."
            % (", ".join(missing), finish_cmd(args, state)))


def verb_create(lark, schema, args):
    """Build the registry, or finish a build a failure stopped halfway.

    Every step looks at what already exists before it creates anything, so
    running create again on a partial state file finishes the build. A
    finished registry is never built twice.
    """
    state = read_state(args.state) if os.path.exists(args.state) else None
    if state is not None and not build_missing(state):
        print("REFUSED: %s describes a finished registry. This script never creates a second "
              "one. Next: run %s to read it back." % (
                  args.state, _cmd(args, "check", "--state", shlex.quote(args.state))))
        return 2
    company = args.company.strip()
    if (getattr(args, "plan", None) or "unknown").strip().lower() not in PLANS:
        raise Refused("--plan is one of %s (bootstrap-progress lark_plan:), not %r" % (", ".join(PLANS), args.plan))
    if state is not None and state.get("company") != company:
        print("REFUSED: %s is a half-built registry for '%s', not '%s'. Next: run %s." % (
            args.state, state.get("company"), company, finish_cmd(args, state)))
        return 2

    me = lark.whoami()
    print("Building in tenant %s as %s (lark-cli profile: %s)" % (
        me["tenant_key"], me["name"], lark.profile or "the active one"))
    if not me["tenant_key"]:
        raise LarkError("could not read the tenant this profile acts in; nothing was written")
    if state is not None and state.get("tenant_key") not in (None, me["tenant_key"]):
        print("REFUSED: %s was started in tenant %s; this profile acts in %s. Next: run the same "
              "create with the profile of tenant %s." % (
                  args.state, state["tenant_key"], me["tenant_key"], state["tenant_key"]))
        return 2

    tr = schema["registries"]["table"]
    info = schema["registry_info"]
    reg_name = "%s %s" % (company, schema["bases"]["registry"]["name_suffix"])
    hub_name = "%s %s" % (company, schema["bases"]["data_hub"]["name_suffix"])

    def save():
        write_state(args.state, state)

    if state is None:
        state = {"schema_version": schema["schema_version"], "company": company,
                 "created": datetime.date.today().isoformat(), "tenant_key": me["tenant_key"],
                 "complete": False}
        save()
    else:
        print("Resuming: %s" % not_finished(args, state, build_missing(state)).split(". Run")[0])
        state["tenant_key"] = me["tenant_key"]
        state["complete"] = False
        save()
        # First write of a resumed build: close sharing on every Base it
        # already made, before anything else happens.
        for key in ("registry_base", "data_hub_base"):
            if key in state:
                close_and_read_back(lark, schema, state[key]["token"], state[key]["name"])

    if "registry_base" not in state:
        print("1. registry Base '%s' with %s" % (reg_name, tr["table_name"]))
        data = lark.base_create(reg_name, tr["table_name"], field_payloads(tr))
        reg = _find_key(data, "base_token") or _find_key(data, "app_token")
        if not reg:
            raise LarkError("base-create returned no base token: %s" % json.dumps(data)[:300])
        state["registry_base"] = {"token": reg, "name": reg_name, "url": _find_key(data, "url")}
        save()
        close_and_read_back(lark, schema, reg, reg_name)
        lark.english_view(reg, tr["table_name"])
    reg = state["registry_base"]["token"]

    if "data_hub_base" not in state:
        print("2. Data Hub Base '%s'" % hub_name)
        data = lark.base_create(hub_name)
        hub = _find_key(data, "base_token") or _find_key(data, "app_token")
        if not hub:
            raise LarkError("base-create returned no base token: %s" % json.dumps(data)[:300])
        state["data_hub_base"] = {"token": hub, "name": hub_name, "url": _find_key(data, "url")}
        save()
        close_and_read_back(lark, schema, hub, hub_name)
    hub = state["data_hub_base"]["token"]

    print("3. %s with the schema version" % info["table_name"])
    state.setdefault("tables", {})
    if "table" not in state["tables"] or "info" not in state["tables"]:
        tables = lark.table_list(reg)
        t = find_table(tables, name=tr["table_name"])
        if not t:
            raise Mismatch("Table Registry is not in the registry Base '%s'; Lark makes it with "
                           "the Base, so something removed it" % reg_name)
        state["tables"]["table"] = t["id"]
        t_info = find_table(tables, name=info["table_name"])
        if not t_info:
            lark.table_create(reg, info["table_name"], field_payloads(info))
            t_info = find_table(lark.table_list(reg), name=info["table_name"])
            if not t_info:
                raise Mismatch("Registry Info not found after create")
        state["tables"]["info"] = t_info["id"]
        save()
    plan = (getattr(args, "plan", None) or "unknown").strip().lower()
    add_missing_columns(lark, reg, state["tables"]["info"], info)
    want = {"Schema version": schema["schema_version"], "Data Hub base": hub, "Lark plan": [plan]}
    rows = lark.record_list(reg, state["tables"]["info"])
    if len(rows) > 1:
        raise Mismatch("Registry Info holds %d rows and must hold one. Remove the extra rows "
                       "in Lark (keep one), then run create again" % len(rows))
    if not rows:
        lark.record_upsert(reg, state["tables"]["info"], want)
    elif _cell_text(rows[0].get("Data Hub base")) != hub or \
            _cell_text(rows[0].get("Schema version")) in (None, "") or \
            int(float(_cell_text(rows[0].get("Schema version")))) != schema["schema_version"] or \
            (_cell_text(rows[0].get("Lark plan")) or "").strip().lower() != plan:
        lark.record_upsert(reg, state["tables"]["info"], want, record_id=rows[0]["_id"])
    state["complete"] = True
    save()

    # Lark gives every new Base a default first table; in the registry Base it
    # is the one we named, so nothing else should be there. Anything else is
    # reported by check, never deleted here.
    print("4. read everything back")
    problems = check_all(lark, schema, state)
    report(problems)
    return 0 if not problems else 1


def sharing_problems(lark, schema, token, name):
    """Read a Base's sharing and name every setting that is not as the schema's bases.sharing says."""
    want = schema["bases"]["sharing"]["read_back"]
    words = schema["bases"]["sharing"]["words"]
    got = lark.sharing_read(token, list(want))
    print("   sharing on '%s': %s" % (name, ", ".join("%s %s" % (words[k], got[k]) for k in want)))
    return ["%s: %s is %s, must be %s" % (name, words[k], got[k], want[k])
            for k in want if got[k] != want[k]]


def close_and_read_back(lark, schema, token, name):
    """Close sharing on one Base the moment it exists, and read it back.

    Done per Base, so a failure creating the second Base never leaves the
    first one open to the whole tenant or to outsiders.
    """
    # A Base left open is the one failure this step must not leave behind,
    # so a refused call is tried three times before create stops.
    for attempt in (1, 2, 3):
        try:
            lark.sharing_close(token, schema["bases"]["sharing"]["set"])
            problems = sharing_problems(lark, schema, token, name)
            break
        except LarkError as exc:
            if attempt == 3:
                raise LarkError("closing sharing on '%s' (%s): %s" % (name, token, exc))
            print("   closing sharing on '%s' was refused (%s); trying again" % (name, exc))
    if problems:
        raise Mismatch("after closing: " + "; ".join(problems))


def check_all(lark, schema, state):
    problems = []
    reg = state["registry_base"]["token"]
    hub = state["data_hub_base"]["token"]
    if reg == hub:
        problems.append("registry and Data Hub are the same Base (%s)" % reg)
    # A joiner (a Lead whose state file came from a join ticket) holds
    # the registry as view, Operations as edit, and the Data Hub only through
    # a role (Pro) or not at all. Reading a Base's sharing needs more than
    # view, so for a joiner what Lark will not show is said, not failed: the
    # Chief's own check reads it.
    joined = bool(state.get("joined_by_ticket"))

    def sharing(token, name):
        try:
            return sharing_problems(lark, schema, token, name)
        except LarkError as exc:
            if not joined:
                raise
            print("   sharing on '%s': not readable with a joiner's login (%s); the Chief's own check reads it"
                  % (name, str(exc)[:100]))
            return []

    for key in ("registry_base", "data_hub_base"):
        problems += sharing(state[key]["token"], state[key]["name"])
    intake = (state.get("intake_base") or {}).get("token")
    if intake:
        if intake in (reg, hub):
            problems.append("the Intake Base is the same Base as the %s (%s)" % (
                "registry" if intake == reg else "Data Hub", intake))
        problems += sharing(intake, state["intake_base"]["name"])
    ops = (state.get("operations_base") or {}).get("token")
    if ops:
        if ops in (reg, hub, intake):
            problems.append("the Operations Base is the same Base as the %s (%s)" % (
                {reg: "registry", hub: "Data Hub", intake: "Intake Base"}[ops], ops))
        problems += sharing(ops, state["operations_base"]["name"])

    reg_tables = lark.table_list(reg)
    try:
        hub_tables = lark.table_list(hub)
        hub_open = True
    except LarkError as exc:
        if not joined:
            raise
        hub_tables, hub_open = [], False
        print("   Data Hub: does not open to this login (%s). That is expected until the Chief puts you in a "
              "Data Hub role (Pro); its tables are the Chief's check." % str(exc)[:100])
    hub_names = {t["name"] for t in map(_table_entry, hub_tables)}
    expected = {"table": schema["registries"]["table"]["table_name"],
                "info": schema["registry_info"]["table_name"]}
    for kind in sorted(schema["registries"]):
        if kind != "table" and kind in state.get("tables", {}):
            expected[kind] = schema["registries"][kind]["table_name"]
    intake_names = {t["name"] for t in map(_table_entry, lark.table_list(intake))} if intake else set()
    ops_names = {t["name"] for t in map(_table_entry, lark.table_list(ops))} if ops else set()
    for name in expected.values():
        if name in hub_names:
            problems.append("registry table '%s' found in the Data Hub" % name)
        if name in intake_names:
            problems.append("registry table '%s' found in the Intake Base" % name)
        if name in ops_names:
            problems.append("registry table '%s' found in the Operations Base" % name)
    if ops:
        problems += operations_problems(lark, schema, state, ops_names, hub_names)
    live_names = sorted(t["name"] for t in map(_table_entry, reg_tables))
    print("   registry Base tables: %s" % ", ".join(live_names))
    extra = sorted(set(live_names) - set(expected.values()))
    for name in extra:
        problems.append("registry Base holds a table the schema does not name: '%s'" % name)

    for kind, name in sorted(expected.items()):
        spec = schema["registry_info"] if kind == "info" else schema["registries"][kind]
        t = find_table(reg_tables, table_id=state["tables"].get(kind))
        if not t:
            problems.append("%s (%s) not found in the registry Base" % (name, state["tables"].get(kind)))
            continue
        if t["name"] != name:
            problems.append("table %s is named '%s', schema says '%s'" % (t["id"], t["name"], name))
        fields = lark.field_list(reg, t["id"])
        print("   %s: %d columns" % (name, len(fields)))
        problems += compare_fields(spec, fields, name)

    version = read_schema_version(lark, state)
    print("   Schema version cell: %s (this code: %s)" % (version, schema["schema_version"]))
    if version != schema["schema_version"]:
        problems.append("Schema version cell reads %s, schema file is %s" % (
            version, schema["schema_version"]))
    info_row = read_info_row(lark, state)
    hub_cell = info_row.get("Data Hub base")
    if _cell_text(hub_cell) != hub:
        problems.append("Registry Info 'Data Hub base' reads %r, state says %s" % (hub_cell, hub))
    plan_cell = (_cell_text(info_row.get("Lark plan")) or "").strip()
    print("   Lark plan cell: %s" % (plan_cell or "(empty)"))
    if not plan_cell:
        problems.append("Registry Info 'Lark plan' is empty, so every machine reads the plan as unknown. "
                        "Next: the Chief runs `python3 registry.py plan --state <registry_state> --set <lark_plan>`")
    if hub_open:
        problems += check_lines(lark, schema, state)
    else:
        print("   registry lines against the Data Hub's columns: not read (the Data Hub does not open to this login)")
    return problems


def operations_problems(lark, schema, state, ops_names, hub_names):
    """The Operations Base holds exactly its two tables, each with the
    schema's columns; neither sits in the Data Hub."""
    problems, ops = [], state["operations_base"]["token"]
    specs = {k: v for k, v in schema["operations_tables"].items() if isinstance(v, dict) and "fields" in v}
    want = {spec["table_name"] for spec in specs.values()}
    for name in sorted(ops_names - want):
        problems.append("the Operations Base holds a table the schema does not name: '%s'" % name)
    live = lark.table_list(ops)
    for key, spec in sorted(specs.items()):
        if spec["table_name"] in hub_names:
            problems.append("Operations table '%s' found in the Data Hub" % spec["table_name"])
        if state.get("joined_by_ticket") and key not in (state.get("operations_tables") or {}):
            continue  # a joiner carries Requests and Machine Health only; Sharing Sweeps is the Chief's
        t = find_table(live, table_id=(state.get("operations_tables") or {}).get(key))
        if not t:
            problems.append("%s (%s) not found in the Operations Base" % (
                spec["table_name"], (state.get("operations_tables") or {}).get(key)))
            continue
        if t["name"] != spec["table_name"]:
            problems.append("table %s is named '%s', schema says '%s'" % (t["id"], t["name"], spec["table_name"]))
        fields = lark.field_list(ops, t["id"])
        print("   %s: %d columns" % (spec["table_name"], len(fields)))
        problems += compare_fields(spec, fields, spec["table_name"])
    return problems


def read_info_row(lark, state):
    rows = lark.record_list(state["registry_base"]["token"], state["tables"]["info"])
    if len(rows) != 1:
        raise Mismatch("Registry Info must hold exactly one row, holds %d" % len(rows))
    return rows[0]


def read_schema_version(lark, state):
    val = read_info_row(lark, state).get("Schema version")
    try:
        return int(float(_cell_text(val)))
    except (TypeError, ValueError):
        return None


_MD_URL = re.compile(r"^\[([^\]]+)\]\(([^)\s]+)\)$")


def _cell_text(val):
    if isinstance(val, list):
        val = val[0] if val else None
    if isinstance(val, dict):
        val = val.get("text") or val.get("name") or val.get("value")
    if val is None:
        return None
    text = str(val)
    # Lark reads a url typed into a url-style text cell back as a markdown
    # link, '[url](url)': the cell holds the url.
    m = _MD_URL.match(text.strip())
    if m and m.group(1).strip() == m.group(2).strip():
        return m.group(2).strip()
    return text


def report(problems):
    if problems:
        print("FAIL")
        for p in problems:
            print("  - " + p)
    else:
        print("PASS: everything read back as the schema says")


def partial_report(lark, schema, args, state, missing):
    """A half-built registry: show the sharing of every Base it has, name the rest."""
    problems = []
    for key in ("registry_base", "data_hub_base"):
        if key in state:
            problems += sharing_problems(lark, schema, state[key]["token"], state[key]["name"])
    problems.append(not_finished(args, state, missing))
    report(problems)
    return 1


def guard(args, state):
    """None when the build is finished, else the message for verbs that need it."""
    missing = build_missing(state)
    return None if not missing else "REFUSED: " + not_finished(args, state, missing)


def check_next(problem, schema, state, args):
    """The Next for one problem check names (every problem gets its own). None when the
    problem's own words already carry a Next."""
    if "Next:" in problem:
        return None
    st = shlex.quote(args.state)
    words = schema["bases"]["sharing"]["words"]
    bases = {(state.get(k) or {}).get("name"): (state.get(k) or {}).get("token")
             for k in ("registry_base", "data_hub_base", "operations_base", "intake_base") if state.get(k)}
    registry_kinds = {spec["table_name"]: kind for kind, spec in schema["registries"].items()}
    ops_kinds = {spec["table_name"]: kind for kind, spec in schema["operations_tables"].items()
                 if isinstance(spec, dict) and "fields" in spec}
    info = schema["registry_info"]["table_name"]
    for name, token in bases.items():
        if name and any(problem.startswith("%s: %s is " % (name, w)) for w in words.values()):
            return "close it again and read it back: %s." % _cmd(args, "close-sharing", "--token", token)
    m = re.match(r"^(.+?) \(([^)]*)\) not found in the (registry Base|Operations Base)$", problem)
    if m:
        name = m.group(1)
        if ops_kinds.get(name) == "sweeps":
            return ("the Chief's sharing sweep makes it on its first run: %s." % _cmd(
                args, "sharing-sweep", "--state", st))
        if name in ops_kinds:
            return "%s makes every Operations table it lacks and reads it back." % _org_cmd(
                args, "add-operations", "--state", st)
        if name in registry_kinds:
            return "%s makes it (or finds it by name) and reads it back." % _cmd(
                args, "add-registry", registry_kinds[name], "--state", st)
        return "%s finishes a registry that lacks it." % finish_cmd(args, state)
    m = re.match(r"^(.+?): column '([^']+)' missing$", problem)
    if m:
        name = m.group(1)
        if name == info:
            return ("%s adds the Registry Info columns a registry made before them lacks." % _cmd(
                args, "plan", "--state", st, "--set", "<lark_plan>"))
        if name in registry_kinds:
            return ("%s adds the columns this version of the schema has and the table lacks." % _cmd(
                args, "add-registry", registry_kinds[name], "--state", st))
        return ("in Lark, add the column '%s' to '%s' exactly as registry-schema.json names it (name and type); "
                "then run %s again." % (m.group(2), name, _cmd(args, "check", "--state", st)))
    if "description in Lark differs" in problem:
        return "%s rewrites only the descriptions and reads them back." % _cmd(
            args, "refresh-descriptions", "--state", st)
    if re.search(r": column '[^']+' (is .+, schema says|offers )", problem):
        return ("a column of the wrong type or options may hold data, so this script never rebuilds it: change it "
                "in Lark to what registry-schema.json says, then run %s again." % _cmd(args, "check", "--state", st))
    if "is not in registry-schema.json" in problem:
        return ("look at that column in Lark: if it holds nothing anyone needs, delete it there; if it does, tell "
                "whoever looks after the registry before anything is removed (check never deletes).")
    if re.match(r"^table \S+ is named ", problem):
        return "rename the table in Lark back to the name registry-schema.json gives it, then run check again."
    if "holds a table the schema does not name" in problem:
        return ("look at that table in Lark: a table made there by hand belongs in the Data Hub, and Lark's empty "
                "default table can go (%s handles the Data Hub's); check never deletes." % _cmd(
                    args, "remove-default-table", "--state", st))
    if re.search(r"table '.+' found in the (Data Hub|Intake Base|Operations Base)$", problem):
        return ("a registry or Operations table belongs only in its own Base: look at the copy in Lark, and once "
                "nothing points at it the Chief deletes it there by hand (check never deletes).")
    if "is the same Base" in problem or "are the same Base" in problem:
        return ("the state file names one Base twice: do not run create again; compare the state file with the "
                "Bases in Lark and send this line to whoever set up the registry.")
    if problem.startswith("Schema version cell reads"):
        return "%s says which side to update." % _cmd(args, "schema-version", "--state", st)
    if problem.startswith("Registry Info 'Data Hub base' reads"):
        return ("in Lark, set Registry Info's 'Data Hub base' cell to %s (the Data Hub this state file names), then "
                "run check again." % state["data_hub_base"]["token"])
    return "fix that row in Lark as the line says, then run %s again." % _cmd(args, "check", "--state", st)


def report_check(problems, schema, state, args):
    """check's report: each problem with its own Next."""
    if not problems:
        report(problems)
        return
    print("FAIL")
    for p in problems:
        print("  - " + p)
        nxt = check_next(p, schema, state, args)
        if nxt:
            print("    Next: " + nxt)


def verb_check(lark, schema, args):
    state = read_state(args.state)
    missing = build_missing(state)
    if missing:
        return partial_report(lark, schema, args, state, missing)
    problems = check_all(lark, schema, state)
    report_check(problems, schema, state, args)
    return 0 if not problems else 1


def verb_schema_version(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state) + " No machine starts until then.")
        return 2
    registry = read_schema_version(lark, state)
    mine = schema["schema_version"]
    if registry == mine:
        print("OK: registry schema version %s matches this code" % mine)
        return 0
    if registry is None:
        print("REFUSED: the registry has no readable Schema version cell. Run "
              "`registry.py check` from the Chief's Session.")
    elif registry < mine:
        print("REFUSED: the registry is at schema %s, this code expects %s. Update the "
              "registry: the Chief runs the newer my-second-brain's registry script "
              "from their Session. Do not start any machine until then." % (registry, mine))
    else:
        print("REFUSED: the registry is at schema %s, this code only knows %s. Update this "
              "side: install the matching breakthrough-company-os (or my-second-brain) "
              "release on this computer." % (registry, mine))
    return 4


def verb_refresh_descriptions(lark, schema, args):
    """Rewrite registry column descriptions that differ from the schema file.

    Only the description changes: the live field definition is sent back as
    it is (a full PUT keeps cell values when the options are the same names,
    seen on a real tenant). A column whose name, type or options differ is not
    touched here: that is a migration, and check names it.
    """
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    reg = state["registry_base"]["token"]
    specs = {"info": schema["registry_info"]}
    specs.update({k: v for k, v in schema["registries"].items() if k in state["tables"]})
    where = {k: (reg, state["tables"][k]) for k in specs}
    ops = (state.get("operations_base") or {}).get("token")
    for k, tid in sorted((state.get("operations_tables") or {}).items()):
        if ops and k in schema["operations_tables"]:
            specs["operations " + k] = schema["operations_tables"][k]
            where["operations " + k] = (ops, tid)
    changed, problems = 0, []
    for kind, spec in sorted(specs.items()):
        reg, tid = where[kind]
        raw = {_id_of(f, "field_name", "name"): f for f in lark.field_list(reg, tid)}
        for w in field_payloads(spec):
            live = raw.get(w["name"])
            if live is None:
                continue
            entry = _field_entry(live)
            if not type_matches(w["type"], entry["type"]) or ("options" in w and sorted(
                    o["name"] for o in w["options"]) != sorted(o.get("name") for o in entry["options"])):
                print("   skipped %s '%s': its type or options differ, not a description fix"
                      % (spec["table_name"], w["name"]))
                continue
            if entry["description"] == w["description"]:
                continue
            body = {k: v for k, v in live.items() if k not in ("id", "field_id") and v is not None}
            body["description"] = w["description"]
            lark.field_update(reg, tid, entry["id"], body)
            changed += 1
            print("   rewrote the description of %s '%s'" % (spec["table_name"], w["name"]))
        problems += [p for p in compare_fields(spec, lark.field_list(reg, tid), spec["table_name"])
                     if "description" in p]
    print("%d descriptions rewritten" % changed)
    report(problems)
    return 0 if not problems else 1


def verb_add_registry(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    kind = args.kind
    spec = schema["registries"][kind]
    reg = state["registry_base"]["token"]
    if kind in state.get("tables", {}):
        print("%s already exists (%s); reading it back" % (spec["table_name"], state["tables"][kind]))
        added = add_missing_columns(lark, reg, state["tables"][kind], spec)
        if added:
            print("added the column(s) this version of the schema has and the table lacked: %s" % ", ".join(added))
    else:
        t = find_table(lark.table_list(reg), name=spec["table_name"])
        if t:
            # A table of that name not in the state file: a create whose answer
            # was lost. Adopted only when its columns are exactly the schema's.
            problems = compare_fields(spec, lark.field_list(reg, t["id"]), spec["table_name"])
            if problems:
                print("REFUSED: a table named '%s' is already in the registry Base, not in the "
                      "state file, and its columns differ from registry-schema.json (%s). Look at "
                      "it in Lark before anything is created." % (spec["table_name"], "; ".join(problems)))
                return 2
            print("%s is already in the registry Base (%s) with the schema's columns; recording it"
                  % (spec["table_name"], t["id"]))
        else:
            lark.table_create(reg, spec["table_name"], field_payloads(spec))
            t = find_table(lark.table_list(reg), name=spec["table_name"])
        if not t:
            raise Mismatch("%s not found after create" % spec["table_name"])
        state["tables"][kind] = t["id"]
        write_state(args.state, state)
    problems = compare_fields(spec, lark.field_list(reg, state["tables"][kind]), spec["table_name"])
    report(problems)
    return 0 if not problems else 1


def add_missing_columns(lark, base, table, spec):
    """Create the schema's columns a registry table lacks, by name, and nothing
    else: a column of the right name and another type is left alone for check
    to name (a migration, not this). Returns the names added. Lets a registry
    built before a column joined the schema take it with the same verb that
    built the table (Overdue hours on the Machine Registry, say)."""
    live = {_field_entry(f)["name"] for f in lark.field_list(base, table)}
    missing = [w for w in field_payloads(spec) if w["name"] not in live]
    if missing:
        lark.field_create(base, table, missing)
    return [w["name"] for w in missing]


def stamp_source_table(lark, schema, base, table):
    """Add the three columns a Source table is born with; idempotent; read back."""
    spec = schema["source_table_stamp"]
    live = {f["name"]: f for f in map(_field_entry, lark.field_list(base, table))}
    missing = [f["lark"] for f in spec["fields"] if f["lark"]["name"] not in live]
    clash = [f["lark"]["name"] for f in spec["fields"]
             if f["lark"]["name"] in live and not type_matches(f["lark"]["type"], live[f["lark"]["name"]]["type"])]
    if clash:
        return ["column '%s' already exists with another type" % n for n in clash]
    if missing:
        lark.field_create(base, table, missing)
    live = {f["name"]: f for f in map(_field_entry, lark.field_list(base, table))}
    problems = []
    for f in spec["fields"]:
        got = live.get(f["lark"]["name"])
        if not got:
            problems.append("column '%s' missing after create" % f["lark"]["name"])
        elif not type_matches(f["lark"]["type"], got["type"]):
            problems.append("column '%s' is %s, should be %s" % (
                f["lark"]["name"], got["type"], f["lark"]["type"]))
    return problems


def verb_stamp(lark, schema, args):
    base = args.base_token
    if not base and args.state:
        state = read_state(args.state)
        if guard(args, state):
            print(guard(args, state))
            return 2
        base = state["data_hub_base"]["token"]
    if not base:
        print("give --base-token or --state")
        return 2
    problems = stamp_source_table(lark, schema, base, args.table_id)
    report(problems)
    return 0 if not problems else 1


# [Station 6: one Data Hub table into the Table Registry]

DEFAULT_TABLE_NAME = "Table"   # what Lark names the table every new Base is born with


def _ids(val):
    return [v.get("id") for v in (val or []) if isinstance(v, dict) and v.get("id")]


def _person(lark, who):
    """'me' -> the Chief's open_id; 'ou_...' as given; anything else refused."""
    if who in (None, ""):
        return None
    if who == "me":
        me = lark.whoami().get("open_id")
        if not me:
            raise LarkError("could not read your own open_id from Lark")
        return me
    if re.match(r"^ou_[0-9A-Za-z]+$", who):
        return who
    raise Refused("a person is 'me' or an open_id (ou_...), not %r: look it up first "
                  "(lark-cli contact), never guess it" % who)


def _hub_tables(lark, hub):
    out = []
    for t in lark.table_list(hub):
        e = _table_entry(t)
        e["records_count"] = t.get("records_count") if isinstance(t, dict) else None
        out.append(e)
    return out


def approval_lines(values):
    """The Approval lines of every --approval flag, in order: each flag one line, or several split on newlines."""
    out = []
    for value in values or []:
        for line in (value or "").replace("\\n", "\n").splitlines():
            if line.strip():
                out.append(line.strip())
    return out


def verb_register_table(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    reg, hub = state["registry_base"]["token"], state["data_hub_base"]["token"]
    treg = state["tables"]["table"]
    t = next((x for x in _hub_tables(lark, hub) if x["id"] == args.table_id), None)
    if not t:
        print("REFUSED: %s is not a table in the Data Hub (%s)." % (args.table_id, hub))
        print("Next: list the Data Hub's tables (lark-cli base +table-list --base-token %s) and "
              "pass the right tbl... ID." % hub)
        return 2
    if t["name"] == DEFAULT_TABLE_NAME and not args.allow_default_name:
        print("REFUSED: '%s' is Lark's default table, not a designed one. Rename it to its "
              "designed name first, or remove it with remove-default-table." % t["name"])
        return 2
    columns = {f["name"]: f for f in map(_field_entry, lark.field_list(hub, t["id"]))}
    if args.role == "Source":
        stamp = schema["source_table_stamp"]["fields"]
        missing = [f["lark"]["name"] for f in stamp
                   if f["lark"]["name"] not in columns
                   or not type_matches(f["lark"]["type"], columns[f["lark"]["name"]]["type"])]
        if missing:
            print("REFUSED: Source table '%s' is missing %s. Every Source table is born with "
                  "Owner, Created by and Last modified by." % (t["name"], ", ".join(missing)))
            print("Next: %s" % _cmd(args, "stamp-source-table", "--state", shlex.quote(args.state),
                                    "--table-id", t["id"]))
            return 2
    else:
        if not args.source_system:
            print("REFUSED: a Mirror table needs --source-system (the software its records are born in).")
            return 2
        if approval_lines(args.approval):
            print("REFUSED: '%s' is a Mirror: only its Pipe writes it, copying the software. "
                  "Approvals belong where the record is born." % t["name"])
            return 2
    approval = None
    if args.approval is not None:
        # Every --approval flag is kept (a plain store kept only
        # the last, and an owner's "creates" on Payments was lost).
        approval = "\n".join(approval_lines(args.approval))
        _, bad = read_approval(approval, columns)
        if bad:
            print("REFUSED: these Approval lines do not read, so nothing was written:")
            for line in bad:
                print("  - %s" % line)
            print("Next: one line each, 'creates', 'changes' or 'changes <a column of %s>'." % t["name"])
            return 2
    values = {"Table": t["name"], "Table ID": t["id"], "Role": [args.role],
              "Backup": args.role == "Source"}
    if t.get("records_count") is not None:
        values["Row count"] = int(t["records_count"])
    if args.role == "Mirror":
        values["Source system"] = args.source_system
        if args.pipe is not None:
            values["Pipe"] = args.pipe
    owner = _person(lark, args.data_owner or "me")
    approver = _person(lark, args.approver)
    backup = _person(lark, args.backup_approver)
    # Data Owner, Approver and Backup approver are the Chief, a Lead or a Manager, never Staff: a change request
    # with no Approver goes to the Data Owner and is written as whoever presses, an Approver's role sees and
    # writes every row of the table, and a Staff role sees and changes only its own rows.
    why = {"Data Owner": "a change request with no Approver goes to the Data Owner, it is written as the person "
                         "who presses, and Staff can change only their own rows",
           "Approver": "an Approver sees and writes every row of the table, which a Staff role must not",
           "Backup approver": "a Backup approver sees and writes every row of the table, which a Staff role must not"}
    for column, who, flag in (("Data Owner", owner, "--data-owner"), ("Approver", approver, "--approver"),
                              ("Backup approver", backup, "--backup-approver")):
        if who and roster_role(lark, state, who) == "Staff":
            print("REFUSED: %s is Staff on the Staff Roster, and a table's %s is the Chief, a Lead or a Manager, "
                  "never Staff: %s." % (roster_name(lark, state, who) or who, column, why[column]))
            print("Next: pass %s me, or the open_id (ou_...) of a Chief, Lead or Manager." % flag)
            return 2
    values["Data Owner"] = [{"id": owner}]
    if approval is not None:
        values["Approval"] = approval
    if approver:
        values["Approver"] = [{"id": approver}]
    if backup:
        values["Backup approver"] = [{"id": backup}]
    if args.overdue_hours is not None:
        values["Overdue hours"] = args.overdue_hours

    rows = lark.record_list(reg, treg)
    same_id = [r for r in rows if _cell_text(r.get("Table ID")) == t["id"]]
    same_name = [r for r in rows if _same_name(_cell_text(r.get("Table")), t["name"])
                 and _cell_text(r.get("Table ID")) != t["id"]]
    if len(same_id) > 1:
        raise Mismatch("Table Registry holds %d rows for %s; one table, one row. Fix it in Lark "
                       "and run this again." % (len(same_id), t["id"]))
    if same_name:
        print("REFUSED: Table Registry already has a row named '%s' with Table ID %r. Two rows "
              "for one name is the drift the registry exists to stop: fix that row's Table ID "
              "in Lark, or rename one of the tables." % (t["name"], _cell_text(same_name[0].get("Table ID"))))
        return 2
    final_approval = approval if approval is not None else \
        (_cell_text(same_id[0].get("Approval")) if same_id else None)
    if (final_approval or "").strip():
        have = {"Approver": approver or (same_id and _ids(same_id[0].get("Approver"))),
                "Backup approver": backup or (same_id and _ids(same_id[0].get("Backup approver")))}
        lacking = [k for k, v in have.items() if not v]
        if lacking:
            print("REFUSED: '%s' needs approval but has no %s. No gate opens without both."
                  % (t["name"], " or ".join(lacking)))
            print("Next: pass --approver and --backup-approver (me or ou_...), or leave Approval blank.")
            return 2
    record_id = same_id[0]["_id"] if same_id else None
    lark.record_upsert(reg, treg, values, record_id)

    back = [r for r in lark.record_list(reg, treg) if _cell_text(r.get("Table ID")) == t["id"]]
    if len(back) != 1:
        raise Mismatch("after the write the Table Registry holds %d rows for %s" % (len(back), t["id"]))
    row, problems = back[0], []
    for key, want in values.items():
        got = row.get(key)
        if isinstance(want, list) and want and isinstance(want[0], str):
            ok = _cell_text(got) == want[0]
        elif isinstance(want, list):
            ok = _ids(got) == [w["id"] for w in want]
        elif isinstance(want, bool):
            ok = bool(got) == want
        elif isinstance(want, int):
            try:
                ok = int(float(_cell_text(got))) == want
            except (TypeError, ValueError):
                ok = False
        else:
            ok = (_cell_text(got) or "").strip() == want.strip()
        if not ok:
            problems.append("column '%s' reads %r, wrote %r" % (key, got, want))
    entry = read_table_row(row, HubColumns(lark, state))
    for line in entry.get("approval_errors", []):
        problems.append("Approval line %s" % line)
    if approval is not None:
        # The read-back compares every line the owner gave: a dropped or
        # changed line is a FAIL, never a PASS.
        got_lines = [l.strip() for l in (_cell_text(row.get("Approval")) or "").splitlines() if l.strip()]
        for line in approval.splitlines():
            if line not in got_lines:
                problems.append("Approval line '%s' was given but the Approval cell does not read it back" % line)
        for line in got_lines:
            if line not in approval.splitlines():
                problems.append("the Approval cell reads a line that was not given: '%s'" % line)
    report(problems)
    if approval is not None:
        lines = approval.splitlines()
        print("Approval of '%s' reads back %s" % (t["name"], "blank: nothing needs a yes" if not lines else
                                                   "%d line%s:" % (len(lines), "" if len(lines) == 1 else "s")))
        for line in [l.strip() for l in (_cell_text(row.get("Approval")) or "").splitlines() if l.strip()]:
            print("  - %s" % line)
    if not problems:
        print("%s '%s' (%s) is in the Table Registry%s." % (
            args.role, t["name"], t["id"], ", updated" if record_id else ""))
    else:
        print("Next: %s" % readback_next(_again(getattr(args, "_argv", None))))
    return 0 if not problems else 1


def verb_remove_default_table(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    hub = state["data_hub_base"]["token"]
    tables = _hub_tables(lark, hub)
    if args.table_id:
        target = next((t for t in tables if t["id"] == args.table_id), None)
        if not target:
            print("REFUSED: %s is not a table in the Data Hub." % args.table_id)
            return 2
    else:
        named = [t for t in tables if t["name"] == DEFAULT_TABLE_NAME]
        if not named:
            print("No table named '%s' in the Data Hub: nothing to remove." % DEFAULT_TABLE_NAME)
            return 0
        if len(named) > 1:
            print("REFUSED: %d tables are named '%s'; pass --table-id for the one Lark made."
                  % (len(named), DEFAULT_TABLE_NAME))
            return 2
        target = named[0]
    if len(tables) < 2:
        print("REFUSED: '%s' is the Data Hub's only table. Lark keeps at least one; build the "
              "first real table, then run this again." % target["name"])
        return 2
    registered = {_cell_text(r.get("Table ID"))
                  for r in lark.record_list(state["registry_base"]["token"], state["tables"]["table"])}
    if target["id"] in registered:
        print("REFUSED: '%s' (%s) is in the Table Registry: it is a real table now, not Lark's "
              "default." % (target["name"], target["id"]))
        return 2
    filled = [r for r in lark.record_list(hub, target["id"])
              if any(v not in (None, "", [], False) for k, v in r.items() if k != "_id")]
    if filled:
        print("REFUSED: '%s' holds %d row(s) with something typed in. Show the owner what is in "
              "it; nothing is removed without his yes, and this verb never removes data."
              % (target["name"], len(filled)))
        return 2
    lark.table_delete(hub, target["id"])
    if any(t["id"] == target["id"] for t in _hub_tables(lark, hub)):
        raise Mismatch("'%s' (%s) is still in the Data Hub after the delete" % (target["name"], target["id"]))
    print("PASS: Lark's empty default table '%s' (%s) is gone from the Data Hub; %d table(s) remain."
          % (target["name"], target["id"], len(tables) - 1))
    return 0


def verb_close(lark, schema, args):
    lark.sharing_close(args.token, schema["bases"]["sharing"]["set"])
    problems = sharing_problems(lark, schema, args.token, args.token)
    report(problems)
    return 0 if not problems else 1


def _split_field(line):
    """'<words> (<field>)' -> ('<words>', '<field>'); no brackets -> (line, None).

    The field is the bracket group that closes the line, matched from the end,
    so a table name may carry brackets of its own and so may a field:
    'Orders (2024) (amount)' is table 'Orders (2024)', field 'amount';
    'Sales Order (Amount (RM))' is table 'Sales Order', field 'Amount (RM)'.
    Empty brackets come back as '' so the caller can refuse them.
    """
    if not line.endswith(")"):
        return line, None
    depth = 0
    for i in range(len(line) - 1, -1, -1):
        if line[i] == ")":
            depth += 1
        elif line[i] == "(":
            depth -= 1
            if depth == 0:
                return line[:i].strip(), line[i + 1:-1].strip()
    return line, None


# A field name that is not one field: never a column.
NOT_A_FIELD = {"any", "all", "*", "every", "everything"}
LIST_MARKS = (",", "\uff0c", "\u3001", ";", "\uff1b")


def _bad_field(field):
    """Why a field name cannot be one column, or None."""
    if field.lower() in NOT_A_FIELD:
        return "'%s' is not a field: write 'changes' alone for any field" % field
    if any(m in field for m in LIST_MARKS):
        return "one field per line, not a list"
    return None


# A condition is a formula column that reads true or false. Lark's
# field list types every formula as `formula`, never by what it returns (and
# a true/false formula reads back as the text "true"/"false", seen on a
# real tenant), so the expression itself is read: its outermost part must be
# one of these, or a comparison. Anything else is not confirmed a checkbox.
BOOL_FUNCS = ("AND", "OR", "NOT", "ISBLANK", "ISNULL", "ISERROR", "ISNUMBER", "CONTAIN")
COMPARE = (">=", "<=", "!=", "<>", "==", ">", "<", "=")
TWO_CONDITIONS = re.compile(r"(?i)(\s(and|or)\s|&&|\|\||[,;，、])")


def _top_level(expr):
    """The expression with every bracketed or quoted part blanked out."""
    out, depth, quote = [], 0, None
    for ch in expr:
        if quote:
            quote = None if ch == quote else quote
            out.append(" ")
            continue
        if ch in "\"'":
            quote = ch
            out.append(" ")
            continue
        if ch in "([{":
            depth += 1
        out.append(ch if depth == 0 else " ")
        if ch in ")]}":
            depth = max(depth - 1, 0)
    return "".join(out)


def formula_is_checkbox(expr):
    """Does this formula read as true or false? (fail closed)."""
    e = (expr or "").strip()
    if not e or "[" not in e:
        return False  # a formula that reads no column is a constant: it would switch a gate on or off for good
    top = _top_level(e)
    m = re.match(r"^\s*([A-Za-z]+)\s*\(", e)
    if m and re.fullmatch(r"[A-Za-z]+\s*", top.strip()):
        return m.group(1).upper() in BOOL_FUNCS
    if re.search(r"(?i)\bIF\b|\bIFS\b|\bSWITCH\b", top):
        return False
    return any(op in top for op in COMPARE)


FIELD_REF = re.compile(r"\[([^\[\]]+)\]")


def condition_inputs(col, columns, seen=None):
    """The inputs a condition column finally reads, through any formula
    columns of the same table it reads: [(name, type)]. A name that is not a
    column of this table (another table, a lookup through a link) reads as
    `other`: it is worked out from data, not typed into this row."""
    seen = set() if seen is None else seen
    out = []
    for ref in FIELD_REF.findall((columns.get(col) or {}).get("expression") or ""):
        ref = ref.strip()
        f = columns.get(ref)
        if f is None:
            out.append((ref, "other"))
        elif (f.get("type") or "").lower() == "formula":
            if ref not in seen:
                seen.add(ref)
                out.extend(condition_inputs(ref, columns, seen | {col}))
        else:
            out.append((ref, (f.get("type") or "").lower()))
    return out


def condition_problem(col, columns):
    """Why `when <col>` cannot gate anything, or None."""
    if not col:
        return "`when` names no column"
    if columns is None:
        return None  # said by the caller: the columns were not read
    if not isinstance(columns, dict):
        return "the condition column's kind cannot be checked (only its name was read)"
    f = columns.get(col)
    if f is None:
        if TWO_CONDITIONS.search(col):
            return ("one condition per line: '%s' names two. Put both into one formula column "
                    "(OR(...) or AND(...)) and write `when <that column>`" % col)
        return "no column '%s' in this table for the condition" % col
    kind = (f.get("type") or "").lower()
    if kind == "checkbox":
        return ("'%s' is a checkbox a person ticks by hand, so anyone could switch the approval off; the "
                "condition must be a formula column that works it out" % col)
    if kind != "formula":
        return "'%s' is a %s column, not a formula checkbox" % (col, kind or "?")
    if not formula_is_checkbox(f.get("expression")):
        return ("'%s' is a formula, but it does not read as true or false (%s): its outermost part must be "
                "AND, OR, NOT, an IS... test or a comparison, and it must read the row's columns"
                % (col, f.get("expression") or "its formula could not be read"))
    # A formula whose every input is a checkbox someone
    # ticks is that checkbox in a wrapper (`OR([New customer])`), refused like it
    inputs = condition_inputs(col, columns)
    if inputs and all(t == "checkbox" for _, t in inputs):
        ticked = sorted({n for n, _ in inputs})
        return ("'%s' reads only %s, %s a person ticks by hand: that is a checkbox in a wrapper, so whoever "
                "ticks it decides the approval. Work %s out from the data instead (a new customer is one with no "
                "earlier order: count that customer's earlier rows, or look it up), or have the formula read a "
                "real fact of the row (an amount, a date) as well"
                % (col, " and ".join("'%s'" % n for n in ticked), "a checkbox" if len(ticked) == 1 else "checkboxes",
                   "it" if len(ticked) == 1 else "them"))
    return None


WHEN = re.compile(r"(?i)\s+when\s+|\s+when$")


def read_approval(text, columns=None, unknown="the table's columns were not read"):
    """Table Registry 'Approval' -> (approvals, bad).

    Each line is 'creates', 'changes' (any field) or 'changes <field>', where
    <field> must be a real column of that Data Hub table, and may end with one
    condition, 'when <column>': the approval applies only to the rows
    where that column is true, and the column must be a formula that reads
    true or false (never a checkbox a person ticks). `columns` maps those
    column names to their field entries (a plain set of names still checks
    fields, but no condition), or is None when they cannot be read; then
    `unknown` says why, and every line naming a field or a condition is bad,
    because a gate on a column nobody can confirm may gate nothing.

    bad is a list of '<line>: <reason>'. Any bad line makes the caller treat
    the table as needing approval for every write (fail closed).
    """
    approvals, bad = [], []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        cuts = list(WHEN.finditer(line))
        cond = None
        if len(cuts) > 1:
            bad.append("%s: one condition per line: put both into one formula column (OR(...) or AND(...)) "
                       "and write `when <that column>`" % line)
            continue
        if cuts:
            cond = line[cuts[0].end():].strip()
            why = condition_problem(cond, columns)
            if not why and columns is None:
                why = "the condition cannot be checked: %s" % unknown
            if why:
                bad.append("%s: %s" % (line, why))
                continue
            line_body = line[:cuts[0].start()].strip()
        else:
            line_body = line
        before = len(approvals)
        parts = line_body.split(None, 1)
        verb = parts[0].lower() if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else ""
        bracketed = rest.startswith("(") and rest.endswith(")")
        if bracketed:
            rest = rest[1:-1].strip()
        if verb == "creates" and not rest and not bracketed:
            approvals.append(dict({"action": "creates"}, **({"when": cond} if cond else {})))
            continue
        if verb != "changes":
            bad.append("%s: not 'creates', 'changes' or 'changes <field>'" % line)
            continue
        if not rest:
            if bracketed:
                bad.append("%s: empty brackets name no field" % line)
            else:
                approvals.append(dict({"action": "changes"}, **({"when": cond} if cond else {})))
            continue
        # The whole rest is the field: 'changes Amount (RM)' names 'Amount (RM)'.
        why = _bad_field(rest)
        if not why and columns is None:
            why = "the field cannot be checked: %s" % unknown
        if not why and rest not in columns:
            why = "no column '%s' in this table" % rest
            if "(" in rest:
                why += " (Approval names the field only: the row is already the table)"
        if why:
            bad.append("%s: %s" % (line, why))
        else:
            approvals.append({"action": "changes", "field": rest})
        if cond and len(approvals) > before:
            approvals[-1]["when"] = cond
    return approvals, bad


# A table whose Approval does not read: every write needs approval.
FAIL_CLOSED = [{"action": "creates"}, {"action": "changes"}]


def split_table_field(rest, tables=None):
    """'<Table> [(<field>)]' -> (table, field, why) by the bracket rule.

    The table is the longest registered table name the text starts with; the
    field is everything between the next '(' and the text's final ')'. So
    'ZZ Payments (Amount (RM))' is table 'ZZ Payments', field 'Amount (RM)',
    and 'Orders (2024)' is the table 'Orders (2024)' with no field when that
    is a registered name. Without a registered name to match (tables None, or
    none fits) the field is the bracket group that closes the text, matched
    from the end (_split_field). why is None, or the reason the text does not
    read. Both halves read Actions by this one rule and hold it to the
    schema's line_grammar.bracket_rule cases.
    """
    text = " ".join((rest or "").split())
    fold = text.casefold()
    for name in sorted((" ".join((t or "").split()) for t in tables or []), key=len, reverse=True):
        if not name or not fold.startswith(name.casefold()):
            continue
        after = text[len(name):]
        if after and not after.startswith((" ", "(")):
            continue  # 'Orders Archive' does not start with the table 'Orders A'
        after = after.strip()
        if not after:
            return text[:len(name)], None, None
        if not after.startswith("(") or not after.endswith(")"):
            return text[:len(name)], None, ("after the table '%s' comes '%s', which is not a field in brackets"
                                            % (text[:len(name)], after))
        field = after[1:-1].strip()
        if not _brackets_pair(field):
            return text[:len(name)], None, ("the field '%s' has brackets that do not pair: each '(' in a field's "
                                            "name needs its own ')' before the line's final one" % field)
        return text[:len(name)], field, None
    table, field = _split_field(text)
    if field is not None and not _brackets_pair(field):
        return table, None, ("the field '%s' has brackets that do not pair: each '(' in a field's name needs its "
                             "own ')' before the line's final one" % field)
    return table, field, None


def _brackets_pair(text):
    """True when every ')' closes an earlier '(' and every '(' is closed."""
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def read_actions(text, verbs, takes=None, tables=None):
    """Machine Registry 'Actions' -> (grants, bad).

    Each line is '<verb> <Table>' or 'changes <Table> (<field>)'; no brackets
    means any field. bad is a list of '<line>: <reason>'; a bad line grants
    nothing. takes ({verb: nothing | table | table_field | table_view},
    from the schema's gate_menu) lets a Gate bot's menu verbs read: 'answers'
    takes nothing, 'shows <Table> (<view>)' needs its view. Without it every
    verb takes a table and only 'changes' a field, as before. tables, the
    names in the Table Registry, lets the table be matched by name first
    (split_table_field).
    """
    grants, bad = [], []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        verb = parts[0].lower() if parts else ""
        table, field, split_why = split_table_field(parts[1] if len(parts) > 1 else "", tables)
        take = (takes or {}).get(verb) or ("table_field" if verb == "changes" else "table")
        why = None
        if split_why and verb in verbs and take != "nothing":
            why = split_why
        elif line.count("(") != line.count(")"):
            why = "brackets do not match"
        elif verb not in verbs:
            why = "verb '%s' is not one of %s" % (verb, ", ".join(verbs) or "nothing: this kind has no Actions")
        elif take == "nothing":
            if line.split(None, 1)[1:]:
                why = "'%s' takes nothing after it" % verb
        elif not table:
            why = "no table named"
        elif field is not None and take not in ("table_field", "table_view"):
            why = "only 'changes' takes a field" if not takes else "'%s' takes no brackets" % verb
        elif field == "":
            why = "empty brackets name no %s" % ("view" if take == "table_view" else "field")
        elif take == "table_view" and field is None:
            why = "'%s' needs the view's name in brackets: %s <Table> (<view>)" % (verb, verb)
        elif field is not None and take == "table_field":
            why = _bad_field(field)
        if why:
            bad.append("%s: %s" % (line, why))
            continue
        if take == "nothing":
            grants.append({"action": verb})
            continue
        grant = {"table": table, "action": verb}
        if field and take == "table_view":
            grant["view"] = field
        elif field:
            grant["field"] = field
        grants.append(grant)
    return grants, bad


def kind_verbs(schema, kind):
    """(verbs, takes) a Machine Registry row of this Kind may use in Actions
    (line_grammar.verbs_by_kind). A Pipe or a Watcher reads with the data verbs
    (creates, changes), so a Watcher's 'changes' line still reads and is then
    refused by name; a Gate bot reads its menu; the other kinds have
    none."""
    g = schema["line_grammar"]
    if kind in ("Pipe", "Watcher") or kind not in g.get("verbs_by_kind", {}):
        return g["verbs"], None
    if kind == "Gate bot":
        return [m["verb"] for m in g["gate_menu"]], {m["verb"]: m["takes"] for m in g["gate_menu"]}
    return list(g["verbs_by_kind"][kind]), {}


def _people(val):
    out = []
    for v in val or []:
        if isinstance(v, dict):
            out.append(v.get("name") or v.get("en_name") or v.get("id") or "")
    return [p for p in out if p]


class HubColumns:
    """Column names of Data Hub tables, read once per table."""

    def __init__(self, lark, state):
        self.lark, self.hub = lark, state["data_hub_base"]["token"]
        self.ids, self.cols = None, {}

    def name(self, table_id):
        """The Data Hub table's live name for this ID, or None."""
        if self.ids is None:
            self.ids = {t["id"]: t["name"] for t in map(_table_entry, self.lark.table_list(self.hub))}
        return self.ids.get(table_id)

    def get(self, table_id, row_name=None):
        """-> ({column name: field entry}, None) or (None, why they cannot be read).

        With row_name, the ID must name a Data Hub table of that name (case
        and spacing ignored): otherwise a field could be checked against,
        and a gate land on, the wrong table.
        """
        if not table_id:
            return None, "Table ID is blank"
        live = self.name(table_id)
        if live is None:
            return None, "Table ID %s is not a table in the Data Hub" % table_id
        if row_name is not None and not _same_name(live, row_name):
            return None, "Table ID %s is the Data Hub table '%s', not '%s'" % (table_id, live, row_name)
        if table_id not in self.cols:
            self.cols[table_id] = {f["name"]: f for f in map(_field_entry,
                                                             self.lark.field_list(self.hub, table_id))}
        return self.cols[table_id], None


def _same_name(a, b):
    return " ".join((a or "").split()).casefold() == " ".join((b or "").split()).casefold()


def read_table_row(row, hub):
    """One Table Registry row -> its built-state entry, fail closed applied."""
    name = _cell_text(row.get("Table")) or row.get("_id", "")
    text = _cell_text(row.get("Approval"))
    columns, unknown = hub.get(_cell_text(row.get("Table ID")), name)
    approvals, bad = read_approval(text, columns, unknown)
    if bad:
        approvals = FAIL_CLOSED
    approver = ", ".join(_people(row.get("Approver")))
    entry = {"name": name,
             "approvals": [dict(a, approver=approver) if approver else dict(a) for a in approvals]}
    if bad:
        entry["approval_errors"] = bad
    if (text or "").strip():
        missing = [c for c in ("Approver", "Backup approver") if not _people(row.get(c))]
        if missing:
            entry["approvers_missing"] = missing
    return entry


APP_ID = re.compile(r"^cli_[0-9a-z]{8,}$")


def check_lines(lark, schema, state):
    """Every Approval and Actions line must read; approvals need approvers;
    Person app holds an App ID only. Returns problems."""
    problems = []
    reg = state["registry_base"]["token"]
    hub = HubColumns(lark, state)
    for row in lark.record_list(reg, state["tables"]["table"]):
        e = read_table_row(row, hub)
        tid = _cell_text(row.get("Table ID"))
        live = hub.name(tid) if tid else None
        if tid and live is None:
            problems.append("Table Registry '%s': Table ID %s is not a table in the Data Hub."
                            % (e["name"], tid))
        elif live is not None and not _same_name(live, e["name"]):
            problems.append("Table Registry '%s': Table ID %s is the Data Hub table '%s'. Fix the "
                            "ID or the name; until then every field in its Approval reads as "
                            "unchecked." % (e["name"], tid, live))
        for line in e.get("approval_errors", []):
            problems.append("Table Registry '%s': Approval line %s. Until it is fixed, every "
                            "write to %s needs approval." % (e["name"], line, e["name"]))
        for col in e.get("approvers_missing", []):
            problems.append("Table Registry '%s': Approval is set but %s is empty. No gate "
                            "opens without it." % (e["name"], col))
    if "machine" in state.get("tables", {}):
        roles, names = {}, []
        for row in lark.record_list(reg, state["tables"]["table"]):
            role = row.get("Role")
            role = role[0] if isinstance(role, list) and role else role
            roles[" ".join((_cell_text(row.get("Table")) or "").split()).casefold()] = _cell_text(role)
            names.append(_cell_text(row.get("Table")) or "")
        chats = {}
        for row in lark.record_list(reg, state["tables"]["machine"]):
            name = _cell_text(row.get("Name")) or row["_id"]
            kind = row.get("Kind")
            kind = _cell_text(kind[0] if isinstance(kind, list) and kind else kind)
            grants, bad = read_actions(_cell_text(row.get("Actions")), *kind_verbs(schema, kind), tables=names)
            for line in bad:
                problems.append("Machine Registry '%s': Actions line %s. It grants nothing "
                                "until it is fixed." % (name, line))
            if _cell_text(row.get("Removed on")):
                continue
            if kind == "Gate bot":
                problems += gate_row_problems(name, row, grants, roles, chats)
            elif (_cell_text(row.get("Chat")) or "").strip():
                problems.append("Machine Registry '%s': a %s has no Chat; only a Gate bot lives in a group." % (name, kind))
            if kind != "Watcher":
                continue
            for g in grants:
                if g["action"] != "creates":
                    problems.append("Machine Registry '%s': '%s %s' on a Watcher. A Watcher only adds rows; "
                                    "the Watcher refuses to start until the line is 'creates' or gone."
                                    % (name, g["action"], g["table"]))
                role = roles.get(" ".join(g["table"].split()).casefold())
                if role != "Source":
                    problems.append("Machine Registry '%s': '%s' is %s. A Watcher adds rows to Source tables "
                                    "only." % (name, g["table"], "a %s table" % role if role
                                                    else "not in the Table Registry"))
            if not _people(row.get("Confirmer")):
                problems.append("Machine Registry '%s': a Watcher with no Confirmer. Nobody can press its "
                                "card, so nothing it reads is ever written." % name)
    if "brain" in state.get("tables", {}):
        for row in lark.record_list(reg, state["tables"]["brain"]):
            val = (_cell_text(row.get("Person app")) or "").strip()
            if val and not APP_ID.match(val):
                problems.append("Brain Registry '%s': Person app '%s...' is not an App ID "
                                "(cli_...). It holds the App ID only, never the App Secret."
                                % (_cell_text(row.get("Brain")) or row["_id"], val[:4]))
    if "staff" in state.get("tables", {}):
        problems += roster_problems(lark.record_list(reg, state["tables"]["staff"]))
    return problems


CHAT_ID = re.compile(r"^oc_[0-9a-zA-Z]+$")
UNION_ID = re.compile(r"^on_[0-9a-zA-Z]+$")


def gate_row_problems(name, row, grants, roles, chats):
    """One live Gate bot row: one group of its own, a menu of at least
    one item, tables in the Table Registry, never writing a Mirror.
    chats collects the groups seen so far, to name two Gate bots in one."""
    out = []
    chat = (_cell_text(row.get("Chat")) or "").strip()
    if not CHAT_ID.match(chat):
        out.append("Machine Registry '%s': a Gate bot's Chat is the chat ID (oc_...) of the one group it lives in, "
                   "and reads %r. It sets who may hear the answers; the Gate bot refuses to start without it."
                   % (name, chat))
    elif chat in chats:
        out.append("Machine Registry '%s' and '%s' live in the same group %s. One group, one Gate bot."
                   % (chats[chat], name, chat))
    else:
        chats[chat] = name
    if not grants:
        out.append("Machine Registry '%s': a Gate bot with no menu item turned on does nothing." % name)
    for g in grants:
        if "table" not in g:
            continue
        role = roles.get(" ".join(g["table"].split()).casefold())
        if role is None:
            out.append("Machine Registry '%s': '%s %s' names a table not in the Table Registry." % (name, g["action"], g["table"]))
        elif g["action"] in ("creates", "changes") and role != "Source":
            out.append("Machine Registry '%s': '%s %s' writes a %s table. Only its Pipe writes a Mirror."
                       % (name, g["action"], g["table"], role))
    return out


def roster_problems(rows):
    """Staff Roster: every live row reads a union_id and a Role; exactly
    one live Super Admin; one row per person."""
    out, seen, admins = [], {}, []
    for row in rows:
        name = _cell_text(row.get("Name")) or row["_id"]
        status = row.get("Status")
        status = _cell_text(status[0] if isinstance(status, list) and status else status)
        if status == "Left":
            continue
        uid = (_cell_text(row.get("Union ID")) or "").strip()
        if not UNION_ID.match(uid):
            out.append("Staff Roster '%s': Union ID reads %r, not a union_id (on_...). No Gate bot can match this "
                       "person, so none answers them. Next: run org.py people-add for them again." % (name, uid))
        elif uid in seen:
            out.append("Staff Roster '%s' and '%s' are the same person (%s). One person, one row." % (seen[uid], name, uid))
        else:
            seen[uid] = name
        role = row.get("Role")
        if not _cell_text(role[0] if isinstance(role, list) and role else role):
            out.append("Staff Roster '%s': no Role, so no Data Hub role is meant for them." % name)
        if row.get("Super Admin") is True:
            admins.append(name)
    if rows and len(admins) != 1:
        out.append("Staff Roster: %s ticked as Super Admin; exactly one person is (the Chief unless a Lead is "
                   "named). The Support bot has nobody, or more than one, to send system problems to."
                   % (", ".join(admins) if admins else "nobody is"))
    return out


def verb_built_state(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    reg = state["registry_base"]["token"]
    tables = []
    hub = HubColumns(lark, state)
    for row in lark.record_list(reg, state["tables"]["table"]):
        entry = read_table_row(row, hub)
        if entry.get("approval_errors"):
            print("WARNING: Table Registry '%s' has Approval lines that do not read: %s. "
                  "Written as every write needing approval until they are fixed."
                  % (entry["name"], "; ".join(entry["approval_errors"])))
        if entry.get("approvers_missing"):
            print("WARNING: Table Registry '%s' has Approval set but no %s: no gate opens."
                  % (entry["name"], " or ".join(entry["approvers_missing"])))
        # What align_records.py checks a Station 6 alignment against: the role,
        # the real columns and the views of each table.
        role = row.get("Role")
        role = role[0] if isinstance(role, list) and role else role
        if _cell_text(role):
            entry["role"] = _cell_text(role)
        tid = _cell_text(row.get("Table ID"))
        cols, _ = hub.get(tid, entry["name"]) if tid else (None, None)
        if cols is not None:
            entry["fields"] = sorted(cols)
            # the columns an Approval `when` may name: formulas that read true or false
            entry["formula_checkboxes"] = sorted(n for n, f in cols.items()
                                                 if f["type"] == "formula" and condition_problem(n, cols) is None)
            try:
                entry["views"] = [v.get("name") for v in lark.view_list(state["data_hub_base"]["token"], tid)
                                  if isinstance(v, dict) and v.get("name")]
            except LarkError as exc:  # a view list nobody could read is left out, never guessed
                print("WARNING: could not read the views of '%s' (%s); align_records.py cannot check a "
                      "view on it until built-state is written again." % (entry["name"], str(exc)[:120]))
        tables.append(entry)
    machines = []
    if "machine" in state.get("tables", {}):
        for row in lark.record_list(reg, state["tables"]["machine"]):
            if _cell_text(row.get("Removed on")):
                continue  # a removed machine keeps its row and is never "built"
            kind = row.get("Kind")
            kind = kind[0] if isinstance(kind, list) and kind else kind
            grants, bad = read_actions(_cell_text(row.get("Actions")), *kind_verbs(schema, _cell_text(kind)),
                                       tables=[t["name"] for t in tables])
            m = {"kind": _cell_text(kind) or "", "name": _cell_text(row.get("Name")) or "",
                 "source": _cell_text(row.get("Source")) or "",
                 "installed": (_cell_text(row.get("Installed")) or "")[:10], "grants": grants}
            if m["kind"] == "Gate bot":
                # grants keeps only what the SOP scripts compare with a process's
                # needs (a table and creates, changes or reads); the menu says
                # which of the seven items are on, views which saved views.
                m["grants"] = [g for g in grants if g.get("table") and g["action"] in ("creates", "changes", "reads")]
                m["menu"] = [v for v in (x["verb"] for x in schema["line_grammar"]["gate_menu"])
                             if any(g["action"] == v for g in grants)]
                m["views"] = [{"table": g["table"], "view": g["view"]} for g in grants if g["action"] == "shows"]
                m["chat"] = (_cell_text(row.get("Chat")) or "").strip()
            route = row.get("Route")
            route = route[0] if isinstance(route, list) and route else route
            if route:
                m["route"] = _cell_text(route)
            if _cell_text(row.get("Schedule")):
                m["schedule"] = _cell_text(row.get("Schedule"))
            if bad:
                m["action_errors"] = bad
                print("WARNING: Machine Registry '%s' has Actions lines that do not read: %s. "
                      "They grant nothing." % (m["name"], "; ".join(bad)))
            machines.append(m)
    out = {"built_state_version": BUILT_STATE_VERSION,
           "read_at": datetime.date.today().isoformat(),
           "registry_schema": read_schema_version(lark, state),
           "tables": tables, "machines": machines}
    if "staff" in state.get("tables", {}):
        # who works here and in which role, for the roster's people table (step
        # 15); names and roles only, never a Union ID or an open_id
        staff = []
        for row in lark.record_list(reg, state["tables"]["staff"]):
            status = row.get("Status")
            status = status[0] if isinstance(status, list) and status else status
            if _cell_text(status) == "Left":
                continue
            role = row.get("Role")
            role = role[0] if isinstance(role, list) and role else role
            staff.append({"name": _cell_text(row.get("Name")) or "", "role": role_name(_cell_text(role)) or "",
                          "super_admin": row.get("Super Admin") is True})
        out["staff"] = staff
    write_state(args.out, out)
    print("wrote %s: %d tables, %d machines" % (args.out, len(tables), len(machines)))
    return 0


# Rows per table, by Lark plan. Starter: Lark's help page says 2,000 and
# its pricing page 20,000, unverified, so the lower one is used; a plan nobody
# could read is treated as Starter for the same reason.
ROW_LIMITS = {"starter": 2000, "pro": 20000, "enterprise": 20000}
# [machines: the Chief's half of installing one]

APP_ID = re.compile(r"^cli_[0-9a-z]+$")
MACHINE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _date10(val):
    """A Lark datetime cell as YYYY-MM-DD. Lark reads one back as ISO with the
    Base's offset ('2026-11-14T00:00:00.000+08:00', seen on a free org), so
    the first ten characters are the Base's own date."""
    text = _cell_text(val) or ""
    if re.match(r"^\d{10,13}$", text):  # epoch milliseconds, older envelopes
        return datetime.datetime.fromtimestamp(int(text[:10])).strftime("%Y-%m-%d")
    return text[:10]


def _machine_rows(lark, state, name):
    rows = lark.record_list(state["registry_base"]["token"], state["tables"]["machine"])
    return [r for r in rows if _same_name(_cell_text(r.get("Name")), name)]


def pipe_keychain_item(schema, name, source=False):
    """(service, account) of a Pipe's App Secret, from the schema's
    pipe_keychain block. breakthrough-company-os pipe.py reads its key from
    the same block, so the row and the Pipe name one Keychain item."""
    rule = schema["pipe_keychain"]
    return rule["service"], (rule["source_account"] if source else rule["account"]).format(
        slug=pipe_slug(schema, name))


def pipe_slug(schema, name, empty=None):
    """ASCII slug of a Pipe's Name by the schema's pipe_keychain rule; a name
    with a character the slug drops gets a short hash of the whole name.
    A Remote Port uses the same rule with its own `empty` (remote_port_keychain)."""
    s = schema["pipe_keychain"]["slug"]
    norm = unicodedata.normalize("NFC", " ".join(name.split()).lower())
    slug = re.sub(s["replace"], s["with"], norm).strip(s["strip"]) or (empty or s["empty"])
    if s.get("hash_when") and re.search(s["hash_when"], norm):
        h = s["hash"]
        slug += h["join"] + hashlib.new(h["algorithm"], norm.encode("utf-8")).hexdigest()[:h["hex_chars"]]
    return slug


def remote_port_keychain_item(schema, name):
    """(service, account) of a Remote Port app's App Secret, from the schema's
    remote_port_keychain block. breakthrough-company-os reads the key
    from the same block, so the row and the daemon name one Keychain item."""
    rule = schema["remote_port_keychain"]
    return rule["service"], rule["account"].format(slug=pipe_slug(schema, name, rule["slug_empty"]))


def remote_port_key_location(schema, name, machine):
    return "%s, login Keychain item %s / %s" % ((machine.strip(),) + remote_port_keychain_item(schema, name))


def watcher_keychain_item(schema, machine):
    """(service, account) of the Watcher app's App Secret on one computer, from
    the schema's watcher_keychain block: one Watcher app per
    computer, so the slug is made from the Machine, not from the Watcher's
    Name. breakthrough-company-os's Watcher reads its key from the same block."""
    rule = schema["watcher_keychain"]
    return rule["service"], rule["account"].format(slug=pipe_slug(schema, machine, rule["slug_empty"]))


def watcher_key_location(schema, machine):
    return "%s, login Keychain item %s / %s" % ((machine.strip(),) + watcher_keychain_item(schema, machine))


# A Gate bot, the Support bot and the Auditor each have their own Lark app and
# so their own Keychain item, slug from the Name (gate_bot_keychain,
# support_bot_keychain, auditor_keychain).
COMPANY_KEYCHAINS = {"Gate bot": "gate_bot_keychain", "Support bot": "support_bot_keychain",
                     "Auditor": "auditor_keychain"}


def company_keychain_item(schema, kind, name):
    """(service, account) of a Gate bot's, the Support bot's or the Auditor's
    App Secret. breakthrough-company-os reads the key from the same block."""
    rule = schema[COMPANY_KEYCHAINS[kind]]
    return rule["service"], rule["account"].format(slug=pipe_slug(schema, name, rule["slug_empty"]))


def company_key_location(schema, kind, name, machine):
    return "%s, login Keychain item %s / %s" % ((machine.strip(),) + company_keychain_item(schema, kind, name))


def gate_table_problems(lark, schema, state, args, grants):
    """Every table a Gate bot names is in the Table Registry; it writes Source
    tables only; a Source table it adds rows to carries the Gate bot's two
    columns (gate_source_stamp); a table it writes whose Approval is set
    has both approvers (no gate opens without them); a field it may change
    and a view it may show are real. Returns refusals."""
    out = []
    reg_rows = lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
    hub = HubColumns(lark, state)
    stamp = schema["gate_source_stamp"]["fields"]
    for g in grants:
        if "table" not in g:
            continue
        row = next((r for r in reg_rows if _same_name(_cell_text(r.get("Table")), g["table"])), None)
        if row is None:
            out.append("'%s %s': '%s' is not in the Table Registry" % (g["action"], g["table"], g["table"]))
            continue
        role = row.get("Role")
        role = _cell_text(role[0] if isinstance(role, list) and role else role)
        if g["action"] in ("creates", "changes") and role != "Source":
            out.append("'%s %s': '%s' is a %s table; only its Pipe writes a Mirror" % (
                g["action"], g["table"], g["table"], role or "role-less"))
            continue
        tid = _cell_text(row.get("Table ID"))
        cols, why = hub.get(tid, _cell_text(row.get("Table")))
        if cols is None:
            out.append("'%s %s': its columns cannot be read (%s)" % (g["action"], g["table"], why))
            continue
        if g["action"] in ("creates", "changes") and (_cell_text(row.get("Approval")) or "").strip():
            missing = [c for c in ("Approver", "Backup approver") if not _people(row.get(c))]
            if missing:
                out.append("'%s %s': its Approval is set but %s is empty; no gate opens without both" % (
                    g["action"], g["table"], " and ".join(missing)))
        if g["action"] == "creates":
            lacking = [f["lark"]["name"] for f in stamp if f["lark"]["name"] not in cols
                       or not type_matches(f["lark"]["type"], cols[f["lark"]["name"]]["type"])]
            if lacking:
                out.append("'%s' lacks the Gate bot's column(s) %s; Next: `python3 org.py --profile <p> "
                           "stamp-gate-table --state %s --table-id %s`" % (
                               g["table"], ", ".join(lacking), shlex.quote(args.state), tid))
        if g.get("field") and g["field"] not in cols:
            out.append("'changes %s (%s)': '%s' has no column '%s'" % (g["table"], g["field"], g["table"], g["field"]))
        if g.get("view"):
            views = [v.get("name") for v in lark.view_list(state["data_hub_base"]["token"], tid) if isinstance(v, dict)]
            if g["view"] not in views:
                out.append("'shows %s (%s)': '%s' has no view '%s' (it has: %s)" % (
                    g["table"], g["view"], g["table"], g["view"], ", ".join(views) or "none"))
    return out


def pipe_key_location(schema, name, machine, route):
    loc = "%s, login Keychain item %s / %s" % ((machine.strip(),) + pipe_keychain_item(schema, name))
    if route == "api":
        loc += "; the source app's: %s / %s" % pipe_keychain_item(schema, name, source=True)
    return loc


WATCHER_OVERDUE_HOURS = 24


def watcher_table_problems(lark, schema, state, args, tables):
    """Each table a Watcher creates rows in must be a Source in the Table
    Registry (a Watcher never writes a Mirror) and carry the Watcher's two
    columns (watcher_source_stamp), so its Source Ref check has somewhere to
    look. Returns refusals."""
    out = []
    rows = lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
    stamp = schema["watcher_source_stamp"]["fields"]
    for name in tables:
        row = next((r for r in rows if _same_name(_cell_text(r.get("Table")), name)), None)
        role = row.get("Role") if row else None
        role = role[0] if isinstance(role, list) and role else role
        if row is None:
            out.append("'%s' is not in the Table Registry" % name)
            continue
        if _cell_text(role) != "Source":
            out.append("'%s' is a %s table: a Watcher adds rows to Source tables only" % (
                name, _cell_text(role) or "role-less"))
            continue
        tid = _cell_text(row.get("Table ID"))
        cols = {f["name"]: f for f in map(_field_entry, lark.field_list(state["data_hub_base"]["token"], tid))} \
            if tid else {}
        lacking = [f["lark"]["name"] for f in stamp if f["lark"]["name"] not in cols
                   or not type_matches(f["lark"]["type"], cols[f["lark"]["name"]]["type"])]
        if lacking:
            out.append("'%s' lacks the Watcher's column(s) %s; Next: %s" % (
                name, ", ".join(lacking), _cmd(args, "stamp-watcher-table", "--state", shlex.quote(args.state),
                                               "--table-id", tid or "<its tbl>")))
    return out


def _needs_machine_registry(args, state):
    if "machine" in state.get("tables", {}):
        return False
    print("REFUSED: there is no Machine Registry yet. It is built the day the first machine "
          "is installed.")
    print("Next: %s, then run this again." % _cmd(args, "add-registry", "machine", "--state",
                                                    shlex.quote(args.state)))
    return True


def free_plan_problems(schema, args, grants):
    """A Gate bot's record lines on Lark's free plan, or a plan not known (line_grammar.gate_free_plan)."""
    rule = schema["line_grammar"]["gate_free_plan"]
    plan = (getattr(args, "plan", None) or "unknown").strip().lower()
    if plan not in ("starter", "pro", "enterprise", "unknown"):
        return ["--plan is starter, pro or enterprise (lark_plan: in bootstrap-progress), not %r" % args.plan]
    if plan not in rule["plans"]:
        return []
    waiting = ["%s %s%s" % (g["action"], g["table"], " (%s)" % (g.get("field") or g.get("view"))
                            if g.get("field") or g.get("view") else "")
               for g in grants if g["action"] in rule["waits"]]
    if not waiting:
        return []
    return ["%s The plan reads %s, so these lines wait: %s. Register only what works now (%s); when the plan is "
            "Pro, the owner says \"add the record lines\" and this runs again on the same row with --plan pro and "
            "the whole menu.%s" % (rule["why"], plan, "; ".join(waiting), ", ".join(rule["offers"]),
                                   " If the plan already is Pro, pass --plan pro (lark_plan: in bootstrap-progress)."
                                   if plan == "unknown" else "")]


def verb_register_machine(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if _needs_machine_registry(args, state):
        return 2
    spec = {f["name"]: f["lark"] for f in schema["registries"]["machine"]["fields"]}
    kinds = [o["name"] for o in spec["Kind"]["options"]]
    routes = [o["name"] for o in spec["Route"]["options"]]
    name = " ".join((args.name or "").split())
    refuse = []
    if not name:
        refuse.append("--name is empty")
    if args.kind not in kinds:
        refuse.append("--kind must be one of %s" % ", ".join(kinds))
    if args.kind == "Pipe" and args.route not in routes:
        refuse.append("a Pipe needs --route, one of %s" % ", ".join(routes))
    if args.kind != "Pipe" and args.route:
        refuse.append("only a Pipe has a Route")
    if args.kind in ("Pipe", "Watcher") and not (args.source or "").strip():
        refuse.append("a %s needs --source (the software it copies, or the Channel it listens to)" % args.kind)
    if args.kind in ("Pipe", "Watcher") and not (args.schedule or "").strip():
        refuse.append("a %s needs --schedule, in the owner's words" % args.kind)
    if args.kind == "Pipe" and args.key_location:
        refuse.append("a Pipe's Key location is written from the registry schema's Keychain rule "
                      "(pipe_keychain), so it names the item the Pipe reads: leave --key-location out")
    if args.kind == "Remote Port" and args.key_location:
        refuse.append("a Remote Port's Key location is written from the registry schema's Keychain rule "
                      "(remote_port_keychain), so it names the item the Remote Port reads: leave --key-location out")
    if args.kind == "Watcher" and args.key_location:
        refuse.append("a Watcher's Key location is written from the registry schema's Keychain rule "
                      "(watcher_keychain, one item per computer), so it names the item the Watcher reads: leave --key-location out")
    if args.kind in COMPANY_KEYCHAINS and args.key_location:
        refuse.append("a %s's Key location is written from the registry schema's Keychain rule (%s), so it names "
                      "the item the %s reads: leave --key-location out" % (args.kind, COMPANY_KEYCHAINS[args.kind], args.kind))
    chat = (getattr(args, "chat", None) or "").strip()
    if args.kind == "Gate bot" and not CHAT_ID.match(chat):
        refuse.append("a Gate bot needs --chat, the chat ID (oc_...) of the one Lark group it lives in: the group "
                      "sets who may hear its answers")
    if args.kind != "Gate bot" and chat:
        refuse.append("only a Gate bot has a Chat")
    app_id = (getattr(args, "app_id", None) or "").strip()
    if app_id and not APP_ID.match(app_id):
        refuse.append("--app-id is the App ID (cli_...) of the machine's own Lark app, never the App Secret")
    if args.kind in COMPANY_KEYCHAINS and ((args.confirmer or "").strip() or (args.backup_confirmer or "").strip()):
        refuse.append("a %s has no Confirmer: %s" % (args.kind, "the person talking to it presses its own card"
                                                    if args.kind == "Gate bot" else "it writes no record"))
    if args.kind in COMPANY_KEYCHAINS and (args.source or "").strip():
        refuse.append("only a Pipe or a Watcher has a Source")
    if args.kind in ("Support bot", "Auditor") and (args.actions or "").strip():
        refuse.append("a %s has no Actions: what it does is fixed by its kind (%s); leave --actions out" % (
            args.kind, "tickets and alerts, in Requests only" if args.kind == "Support bot"
            else "it reads, and writes findings into Requests only"))
    if args.kind == "Auditor" and not (args.schedule or "").strip():
        refuse.append("an Auditor needs --schedule, in the owner's words: it is a scheduled job, not a chat bot")
    if args.kind == "Watcher" and not (args.confirmer or "").strip():
        refuse.append("a Watcher needs --confirmer: someone who can already add a row to every table it creates "
                      "(the owner, `me`, or a manager given edit, by open_id); staff never press")
    if args.kind == "Watcher" and (args.confirmer or "").strip() and \
            (args.confirmer or "").strip() == (args.backup_confirmer or "").strip():
        refuse.append("the Backup confirmer is someone other than the Confirmer; a company of one leaves "
                      "--backup-confirmer out")
    if args.overdue_hours is not None and args.kind != "Watcher":
        refuse.append("only a Watcher has Overdue hours on the Machine Registry (a table's approval keeps its own)")
    if args.overdue_hours is not None and args.overdue_hours < 1:
        refuse.append("--overdue-hours is a whole number of hours, 1 or more")
    if args.kind == "Remote Port" and (args.actions or "").strip():
        refuse.append("a Remote Port has no Actions: it is the owner's own Session and its app is given "
                      "no Base; leave --actions out")
    for flag_name in (("key_account", "machine", "what") if args.kind in ("Pipe", "Remote Port", "Watcher")
                      or args.kind in COMPANY_KEYCHAINS else ("key_location", "key_account", "machine", "what")):
        if not (getattr(args, flag_name) or "").strip():
            refuse.append("--%s is empty" % flag_name.replace("_", "-"))
    if "secret" in (args.key_location or "").lower() and re.search(r"[A-Za-z0-9]{24,}", args.key_location or ""):
        refuse.append("--key-location looks like it holds a key: it says where the key lives, never the key")
    installed = args.installed or datetime.date.today().isoformat()
    if not MACHINE_DATE.match(installed):
        refuse.append("--installed is YYYY-MM-DD")
    actions = "\n".join(l.strip() for l in (args.actions or "").replace("\\n", "\n").splitlines() if l.strip())
    registered = None
    if actions and args.kind in ("Pipe", "Watcher", "Gate bot") and "table" in state.get("tables", {}):
        registered = [_cell_text(r.get("Table")) or "" for r in
                      lark.record_list(state["registry_base"]["token"], state["tables"]["table"])]
    grants, bad = read_actions(actions, *kind_verbs(schema, args.kind), tables=registered)
    if args.kind not in ("Support bot", "Auditor"):
        for line in bad:
            refuse.append("Actions line %s" % line)
    if args.kind == "Gate bot":
        refuse += free_plan_problems(schema, args, grants)
    if args.kind == "Gate bot" and not grants and not bad:
        refuse.append("a Gate bot needs --actions: the items of its menu it turns on, one per line (%s); one Gate "
                      "bot per purpose, so only the items that purpose needs" % ", ".join(
                          m["line"] for m in schema["line_grammar"]["gate_menu"]))
    if not refuse and args.kind == "Gate bot":
        refuse += gate_table_problems(lark, schema, state, args, grants)
    built_by = (getattr(args, "built_by", None) or "me").strip()
    if built_by != "me" and not re.match(r"^ou_[0-9A-Za-z]+$", built_by):
        refuse.append("--built-by is me or an open_id (ou_...), never a name: look it up first (lark-cli contact)")
    if not refuse:
        live_cols = {_field_entry(f)["name"] for f in lark.field_list(
            state["registry_base"]["token"], state["tables"]["machine"])}
        lacking = [c for c in (("App ID",) if app_id else ()) + ("Built by",) if c not in live_cols]
        if lacking:
            refuse.append("this Machine Registry was made before its %s column%s; Next: %s adds %s, then run this "
                          "again" % (" and ".join(lacking), "s" if len(lacking) > 1 else "",
                                     _cmd(args, "add-registry", "machine", "--state", shlex.quote(args.state)),
                                     "them" if len(lacking) > 1 else "it"))
    if args.kind == "Pipe" and not grants and not bad:
        refuse.append("a Pipe needs --actions naming the Mirror tables it writes ('creates <Table>', 'changes <Table>')")
    if args.kind == "Watcher" and not grants and not bad:
        refuse.append("a Watcher needs --actions naming the Source tables it adds rows to ('creates <Table>', one per line)")
    if args.kind == "Watcher":
        for g in grants:
            if g["action"] != "creates":
                refuse.append("'%s %s': a Watcher only adds rows, it never changes or deletes one: "
                              "its Actions are 'creates <Table>' lines only" % (g["action"], g["table"]))
    if not refuse and args.kind == "Watcher":
        refuse += watcher_table_problems(lark, schema, state, args, [g["table"] for g in grants])
    if not refuse and args.kind == "Pipe":
        rows = lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
        for g in grants:
            row = next((r for r in rows if _same_name(_cell_text(r.get("Table")), g["table"])), None)
            role = row.get("Role") if row else None
            role = role[0] if isinstance(role, list) and role else role
            if row is None:
                refuse.append("'%s' is not in the Table Registry" % g["table"])
            elif _cell_text(role) != "Mirror":
                refuse.append("'%s' is a %s table: a Pipe writes Mirror tables only" % (
                    g["table"], _cell_text(role) or "role-less"))
    if refuse:
        print("REFUSED, nothing was written:")
        for r in refuse:
            print("  - %s" % r)
        return 2
    same = _machine_rows(lark, state, name)
    if len(same) > 1:
        raise Mismatch("Machine Registry holds %d rows named '%s'; one machine, one row. Fix it in "
                       "Lark and run this again." % (len(same), name))
    if args.kind == "Remote Port":
        mine = remote_port_keychain_item(schema, name)[1]
        clash = []
        for r in lark.record_list(state["registry_base"]["token"], state["tables"]["machine"]):
            kind = r.get("Kind")
            kind = kind[0] if isinstance(kind, list) and kind else kind
            other = _cell_text(r.get("Name")) or ""
            if _cell_text(kind) == "Remote Port" and not _cell_text(r.get("Removed on")) \
                    and not _same_name(other, name) and remote_port_keychain_item(schema, other)[1] == mine:
                clash.append(other)
        if clash:
            print("REFUSED, nothing was written: '%s' and the installed Remote Port '%s' would share the Keychain "
                  "item %s / %s, and so its home folder and its schedule." % (
                      name, clash[0], remote_port_keychain_item(schema, name)[0], mine))
            print("Next: one Remote Port per person: remove the old one first, or name this one apart.")
            return 2
    if args.kind == "Pipe":
        mine = pipe_slug(schema, name)
        clash = []
        for r in lark.record_list(state["registry_base"]["token"], state["tables"]["machine"]):
            kind = r.get("Kind")
            kind = kind[0] if isinstance(kind, list) and kind else kind
            other = _cell_text(r.get("Name")) or ""
            if _cell_text(kind) == "Pipe" and not _cell_text(r.get("Removed on")) \
                    and not _same_name(other, name) and pipe_slug(schema, other) == mine:
                clash.append(other)
        if clash:
            print("REFUSED, nothing was written: '%s' and the installed Pipe '%s' would share the Keychain item "
                  "%s / %s (the same slug, '%s'), and so its home folder and its schedule." % (
                      name, clash[0], pipe_keychain_item(schema, name)[0], pipe_keychain_item(schema, name)[1], mine))
            print("Next: rename one of the two Pipes and run this again.")
            return 2
    if args.kind in COMPANY_KEYCHAINS:
        mine = company_keychain_item(schema, args.kind, name)[1]
        clash = []
        for r in lark.record_list(state["registry_base"]["token"], state["tables"]["machine"]):
            kind = r.get("Kind")
            kind = _cell_text(kind[0] if isinstance(kind, list) and kind else kind)
            other = _cell_text(r.get("Name")) or ""
            if kind != args.kind or _cell_text(r.get("Removed on")) or _same_name(other, name):
                continue
            if args.kind in ("Support bot", "Auditor"):
                clash.append("the company already has a %s, '%s': one at a time. Next: remove it first "
                             "(`registry.py remove-machine --name '%s'`), or update it under its own name" % (args.kind, other, other))
            elif company_keychain_item(schema, args.kind, other)[1] == mine:
                clash.append("'%s' and the installed Gate bot '%s' would share the Keychain item %s / %s. Next: name "
                             "this one apart" % (name, other, company_keychain_item(schema, args.kind, name)[0], mine))
            elif (_cell_text(r.get("Chat")) or "").strip() == chat:
                clash.append("the installed Gate bot '%s' already lives in the group %s. One group, one Gate bot: "
                             "a new purpose gets its own group" % (other, chat))
        if clash:
            print("REFUSED, nothing was written:")
            for c in clash:
                print("  - %s" % c)
            return 2
    if same and _cell_text(same[0].get("Removed on")):
        print("REFUSED: '%s' was removed on %s. A removed machine keeps its row, so a "
              "new install takes a new name." % (name, _date10(same[0].get("Removed on"))))
        print("Next: run this again with another --name, e.g. '%s 2'." % name)
        return 2
    values = {"Name": name, "Kind": [args.kind], "What it does": args.what.strip(),
              "Actions": actions,
              "Key location": pipe_key_location(schema, name, args.machine, args.route) if args.kind == "Pipe"
              else remote_port_key_location(schema, name, args.machine) if args.kind == "Remote Port"
              else watcher_key_location(schema, args.machine) if args.kind == "Watcher"
              else company_key_location(schema, args.kind, name, args.machine) if args.kind in COMPANY_KEYCHAINS
              else args.key_location.strip(),
              "Key account": args.key_account.strip(), "Machine": args.machine.strip(),
              "Installed": installed + " 00:00:00"}
    if args.source:
        values["Source"] = args.source.strip()
    if args.route:
        values["Route"] = [args.route]
    if args.schedule:
        values["Schedule"] = args.schedule.strip()
    if chat:
        values["Chat"] = chat
    if app_id:
        values["App ID"] = app_id
    # Built by is who registered the machine: an update by someone else keeps it unless --built-by says otherwise.
    keep_builder = bool(same) and not getattr(args, "built_by", None) and _ids(same[0].get("Built by"))
    for col, who in (("Confirmer", args.confirmer), ("Backup confirmer", args.backup_confirmer),
                     ("Built by", None if keep_builder else built_by)):
        pid = _person(lark, who)
        if pid:
            values[col] = [{"id": pid}]
    if args.kind == "Watcher":
        values["Overdue hours"] = args.overdue_hours if args.overdue_hours is not None else WATCHER_OVERDUE_HOURS
        if values.get("Confirmer") and values.get("Confirmer") == values.get("Backup confirmer"):
            print("REFUSED, nothing was written: the Confirmer and the Backup confirmer are the same person. "
                  "A company of one leaves --backup-confirmer out.")
            return 2
    record_id = same[0]["_id"] if same else None
    lark.record_upsert(state["registry_base"]["token"], state["tables"]["machine"], values, record_id)

    back = _machine_rows(lark, state, name)
    if len(back) != 1:
        raise Mismatch("after the write the Machine Registry holds %d rows named '%s'" % (len(back), name))
    row, problems = back[0], []
    for key, want in values.items():
        got = row.get(key)
        if key == "Installed":
            ok = _date10(got) == installed
        elif isinstance(want, int) and not isinstance(want, bool):
            try:
                ok = int(float(_cell_text(got))) == want
            except (TypeError, ValueError):
                ok = False
        elif isinstance(want, list) and want and isinstance(want[0], str):
            ok = _cell_text(got) == want[0]
        elif isinstance(want, list):
            ok = _ids(got) == [w["id"] for w in want]
        else:
            ok = (_cell_text(got) or "").strip() == want.strip()
        if not ok:
            problems.append("column '%s' reads %r, wrote %r" % (key, got, want))
    report(problems)
    if not problems:
        print("%s '%s' is in the Machine Registry%s (installed %s)." % (
            args.kind, name, ", updated" if record_id else "", installed))
        if args.kind == "Watcher" and not values.get("Backup confirmer"):
            # "A company of one" only when the Confirmer is the owner himself (live: a manager as
            # Confirmer with no backup is not a company of one).
            owner = args.confirmer == "me"
            if not owner:
                try:
                    owner = _ids(values.get("Confirmer")) == [lark.whoami().get("open_id")]
                except Exception:  # noqa: BLE001  unknown: say only what is certain
                    owner = False
            print("No Backup confirmer%s. The card goes to the Confirmer alone, with no backup, is reminded once "
                  "at %s hours, and expires at 7 days with one line naming how many rows and since when; nothing "
                  "is ever written without a press." % (": a company of one" if owner else "", values["Overdue hours"]))
    return 0 if not problems else 1


def verb_key_typed(lark, schema, args):
    """Add one person to a machine's Secret seen by, right after they typed its App Secret; read it back.

    Never removes anyone: who has seen a Secret stays true until the Secret is reset (the
    leaving checklist reads this column to say which machines to reset, and for whom)."""
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if _needs_machine_registry(args, state):
        return 2
    base, table = state["registry_base"]["token"], state["tables"]["machine"]
    if "Secret seen by" not in {_field_entry(f)["name"] for f in lark.field_list(base, table)}:
        print("REFUSED, nothing was written: this Machine Registry was made before its Secret seen by column.")
        print("Next: %s adds it, then run this again." % _cmd(args, "add-registry", "machine", "--state",
                                                          shlex.quote(args.state)))
        return 2
    rows = _machine_rows(lark, state, args.machine)
    if len(rows) != 1:
        print("REFUSED, nothing was written: the Machine Registry has %d rows named '%s'; exactly one is needed."
              % (len(rows), args.machine))
        print("Next: check the name in Lark's Machine Registry and run this again with it.")
        return 2
    row = rows[0]
    if _cell_text(row.get("Removed on")):
        print("REFUSED, nothing was written: '%s' was removed on %s; a removed machine takes no key." % (
            args.machine, _date10(row.get("Removed on"))))
        return 2
    pid = _person(lark, args.person)
    seen = _ids(row.get("Secret seen by"))
    if pid in seen:
        print("'%s': %s is already in Secret seen by; nothing changed." % (args.machine, pid))
        return 0
    want = seen + [pid]
    lark.record_upsert(base, table, {"Secret seen by": [{"id": i} for i in want]}, row["_id"])
    back = [r for r in _machine_rows(lark, state, args.machine) if r["_id"] == row["_id"]]
    got = _ids(back[0].get("Secret seen by")) if back else []
    problems = [] if sorted(got) == sorted(want) else [
        "Secret seen by reads %s, wrote %s" % (", ".join(got) or "nothing", ", ".join(want))]
    report(problems)
    if not problems:
        print("'%s': Secret seen by now lists %d person(s), %s among them, read back." % (args.machine, len(got), pid))
    return 0 if not problems else 1


def verb_remove_machine(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if _needs_machine_registry(args, state):
        return 2
    on = args.on or datetime.date.today().isoformat()
    if not MACHINE_DATE.match(on):
        print("REFUSED: --on is YYYY-MM-DD")
        return 2
    same = _machine_rows(lark, state, args.name)
    if len(same) != 1:
        print("REFUSED: the Machine Registry has %d rows named '%s'; exactly one is needed." % (
            len(same), args.name))
        print("Next: check the name in Lark's Machine Registry and run this again with it.")
        return 2
    row = same[0]
    if _cell_text(row.get("Removed on")):
        print("'%s' was already removed on %s; nothing changed." % (args.name, _date10(row.get("Removed on"))))
        return 0
    lark.record_upsert(state["registry_base"]["token"], state["tables"]["machine"],
                       {"Removed on": on + " 00:00:00"}, row["_id"])
    back = _machine_rows(lark, state, args.name)
    problems = []
    if len(back) != 1:
        problems.append("after the write the Machine Registry holds %d rows named '%s'" % (len(back), args.name))
    else:
        if _date10(back[0].get("Removed on")) != on:
            problems.append("'Removed on' reads %r, wrote %s" % (back[0].get("Removed on"), on))
        moved = [k for k in set(row) | set(back[0]) if k not in ("_id", "Removed on")
                 and json.dumps(row.get(k), sort_keys=True) != json.dumps(back[0].get(k), sort_keys=True)]
        if moved:
            problems.append("columns other than 'Removed on' moved: %s" % ", ".join(sorted(moved)))
    report(problems)
    if not problems:
        print("'%s' is marked removed on %s. Its row stays; every reader now treats it as removed." % (
            args.name, on))
    return 0 if not problems else 1


# A share's perms in order. Lark's +member-add only
# raises a share: asked for less than an app holds, it answers ok and changes
# nothing (seen on a real tenant), so a share wider than its plan
# is refused and never "shrunk" with +member-add.
PERM_RANK = {"view": 1, "edit": 2, "full_access": 3}


def wider_than_plan(lark, state, plan, app_id):
    """[sentence] for each Base in plan where app_id already holds more than its planned perm.

    plan: [(state key, perm)]. A perm this code does not know reads as wider, never as narrower.
    """
    out = []
    for key, perm in plan:
        if key not in state:
            continue
        got = [m.get("perm") for m in lark.member_list(state[key]["token"]) if m.get("member_id") == app_id]
        if got and PERM_RANK.get(got[0], 99) > PERM_RANK[perm]:
            out.append("'%s' is shared to %s as %s, more than %s" % (state[key]["name"], app_id, got[0], perm))
    return out


def refuse_wider(wrong, app_id, kind_words, why):
    """The one refusal for a share wider than its plan: nothing shared, Next is Lark's own Share."""
    print("REFUSED, nothing was shared: %s. %s %s." % ("; ".join(wrong), kind_words, why))
    print("Next: in Lark, open that Base, Share, and remove the app %s (or lower it); then run this again." % app_id)
    return 2


SHARE_TO_APP = (("data_hub_base", "edit"), ("registry_base", "view"))
# A Watcher's app: the registry to read its row, the Intake Base
# to poll its forms, never the Data Hub: every Data Hub read and write goes
# through the pressing person's own Base login.
SHARE_TO_WATCHER = (("registry_base", "view"), ("intake_base", "edit"))


def verb_share_to_app(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if not APP_ID.match(args.app_id or ""):
        print("REFUSED: --app-id is the App ID (cli_...), never the App Secret.")
        return 2
    if args.kind == "Watcher":
        return share_to_watcher(lark, schema, args, state)
    wrong = wider_than_plan(lark, state, SHARE_TO_APP, args.app_id)
    if wrong:
        return refuse_wider(wrong, args.app_id, "A Pipe's app", "gets edit on the Data Hub and view on the registry, never more")
    problems = []
    for key, perm in SHARE_TO_APP:
        token, label = state[key]["token"], state[key]["name"]
        before = [m for m in lark.member_list(token) if m.get("member_id") == args.app_id]
        if before and before[0].get("perm") == perm:
            print("'%s': the app already has %s" % (label, perm))
            continue
        lark.member_add(token, args.app_id, perm)
        print("'%s': shared to %s as %s" % (label, args.app_id, perm))
    for key, perm in SHARE_TO_APP:
        token, label = state[key]["token"], state[key]["name"]
        got = [m.get("perm") for m in lark.member_list(token) if m.get("member_id") == args.app_id]
        if got != [perm]:
            problems.append("'%s' reads %s for %s, should be %s" % (label, got or "nothing", args.app_id, perm))
    report(problems)
    if not problems:
        print("The app %s can edit the Data Hub and only read the registry (never full access)." % args.app_id)
    return 0 if not problems else 1


def share_to_watcher(lark, schema, args, state):
    hub = state["data_hub_base"]
    on_hub = [m.get("perm") for m in lark.member_list(hub["token"]) if m.get("member_id") == args.app_id]
    if on_hub:
        print("REFUSED, nothing was shared: the Data Hub '%s' is shared to %s as %s. A Watcher's app is never "
              "given the Data Hub: it reads and writes there only through the pressing person's own Base login."
              % (hub["name"], args.app_id, on_hub[0]))
        print("Next: in Lark, open the Data Hub, Share, and remove the app %s; then run this again." % args.app_id)
        return 2
    plan = [(k, p) for k, p in SHARE_TO_WATCHER if k in state]
    wrong = wider_than_plan(lark, state, plan, args.app_id)
    if wrong:
        return refuse_wider(wrong, args.app_id, "A Watcher's app", "gets view on the registry and edit on the Intake Base, never "
                            "more")
    for key, perm in plan:
        token, label = state[key]["token"], state[key]["name"]
        before = [m for m in lark.member_list(token) if m.get("member_id") == args.app_id]
        if before and before[0].get("perm") == perm:
            print("'%s': the app already has %s" % (label, perm))
            continue
        lark.member_add(token, args.app_id, perm)
        print("'%s': shared to %s as %s" % (label, args.app_id, perm))
    problems = []
    for key, perm in plan:
        token, label = state[key]["token"], state[key]["name"]
        got = [m.get("perm") for m in lark.member_list(token) if m.get("member_id") == args.app_id]
        if got != [perm]:
            problems.append("'%s' reads %s for %s, should be %s" % (label, got or "nothing", args.app_id, perm))
    got = [m.get("perm") for m in lark.member_list(hub["token"]) if m.get("member_id") == args.app_id]
    if got:
        problems.append("'%s' (the Data Hub) reads %s for %s, should be nothing" % (hub["name"], got, args.app_id))
    report(problems)
    if not problems:
        print("The Watcher app %s can read the registry%s, and is not on the Data Hub." % (
            args.app_id, " and edit the Intake Base" if "intake_base" in state else ""))
        if "intake_base" not in state:
            print("No Intake Base yet: a Watcher that reads an Intake Table needs %s first, then this again."
                  % _cmd(args, "add-intake", "--state", shlex.quote(args.state)))
    return 0 if not problems else 1


WIKI_LINE = re.compile(r"^\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([A-Za-z0-9_-]{6,})\s*$")


def verb_set_wiki_folders(lark, schema, args):
    """Share each folder to the Gate bot's app as view, read it back, then write the Wiki folders cell."""
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if _needs_machine_registry(args, state):
        return 2
    if not APP_ID.match(args.app_id or ""):
        print("REFUSED: --app-id is the App ID (cli_...), never the App Secret.")
        return 2
    if "brain" not in state.get("tables", {}):
        print("REFUSED: there is no Brain Registry yet: a wiki folder is named by the brain it belongs to.")
        print("Next: %s, then run this again." % _cmd(args, "add-registry", "brain", "--state", shlex.quote(args.state)))
        return 2
    live = {_field_entry(f)["name"] for f in lark.field_list(state["registry_base"]["token"], state["tables"]["machine"])}
    if "Wiki folders" not in live:
        print("REFUSED, nothing was shared: this Machine Registry was made before its Wiki folders column.")
        print("Next: %s adds it, then run this again." % _cmd(args, "add-registry", "machine", "--state",
                                                                 shlex.quote(args.state)))
        return 2
    rows = _machine_rows(lark, state, args.name)
    if len(rows) != 1 or _cell_text(rows[0].get("Kind")) != "Gate bot" or _cell_text(rows[0].get("Removed on")):
        print("REFUSED: '%s' is not one live Gate bot row in the Machine Registry." % args.name)
        return 2
    on_row = (_cell_text(rows[0].get("App ID")) or "").strip()
    if on_row and on_row != args.app_id:
        print("REFUSED, nothing was shared: the row of '%s' names the app %s, not %s." % (args.name, on_row, args.app_id))
        return 2
    brains = {(_cell_text(r.get("Brain")) or "").strip().casefold() for r in lark.record_list(state["registry_base"]["token"], state["tables"]["brain"])}
    lines, bad = [], []
    for raw in args.folder:
        m = WIKI_LINE.match(raw)
        if not m or m.group(1).casefold() not in brains:
            bad.append(raw)
            continue
        lines.append((m.group(1), m.group(2), m.group(3)))
    if bad or not lines:
        print("REFUSED, nothing was shared: %s" % ("; ".join("'%s' is not '<brain in the Brain Registry> | <audience> | <node token>'" % b for b in bad) or "no folder given"))
        return 2
    for _brain, _aud, node in lines:
        if not [m for m in lark.member_list(node, kind="wiki") if m.get("member_id") == args.app_id]:
            lark.member_add(node, args.app_id, "view", kind="wiki")
    problems = []
    for _b, _a, node in lines:
        got = [m for m in lark.member_list(node, kind="wiki") if m.get("member_id") == args.app_id]
        if [m.get("perm") for m in got] != ["view"] or got[0].get("perm_type") not in (None, "", "container"):
            problems.append("%s reads %s for the app" % (node, ", ".join("%s/%s" % (m.get("perm"), m.get("perm_type")) for m in got) or "nothing"))
    if problems:
        print("FAILED: %s. The Wiki folders cell was not written." % "; ".join(problems))
        return 3
    cell = "\n".join("%s | %s | %s" % x for x in lines)
    before = [l.strip() for l in (_cell_text(rows[0].get("Wiki folders")) or "").splitlines() if l.strip()]
    lark.record_upsert(state["registry_base"]["token"], state["tables"]["machine"], {"Wiki folders": cell}, rows[0]["_id"])
    back = _machine_rows(lark, state, args.name)
    if len(back) != 1 or (_cell_text(back[0].get("Wiki folders")) or "").strip() != cell:
        print("FAILED: the Wiki folders cell did not read back as written.")
        return 3
    print("WIKI FOLDERS SET: '%s' answers from %d folder(s), each shared to %s as view." % (args.name, len(lines), args.app_id))
    dropped = [l for l in before if l not in cell.splitlines()]
    if dropped:
        print("NOTE: no longer in the cell, still shared to the app until taken off: %s. Next: %s for each." % (
            "; ".join(dropped), _org_cmd(args, "unshare-app", "--state", shlex.quote(args.state), "--app-id", args.app_id,
                                         "--kind \"Gate bot\"", "--wiki-folder \"<that line>\"")))
    return 0


def _org_cmd(args, verb, *extra):
    parts = ["python3 org.py"]
    if args.profile:
        parts.append("--profile %s" % shlex.quote(args.profile))
    return "`%s`" % " ".join(parts + [verb] + list(extra))


def verb_add_intake(lark, schema, args):
    """The third Base, Intake: made, its sharing closed and read back, its
    token kept in the state file. Run again, it closes the sharing again and
    reads it back, so a first close that never landed is finished."""
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    name = "%s %s" % (state.get("company") or "Company", schema["bases"]["intake"]["name_suffix"])
    if state.get("intake_base", {}).get("token"):
        # Closing again is the default and changes nothing on a closed
        # Base; on a Base whose first close never landed it is the fix.
        print("The Intake Base '%s' already exists (%s); closing its sharing again and reading it back" % (
            state["intake_base"]["name"], state["intake_base"]["token"]))
        close_and_read_back(lark, schema, state["intake_base"]["token"], state["intake_base"]["name"])
        print("PASS: the Intake Base is closed.")
        return 0
    if state.get("intake_requested"):
        print("NOTE: an earlier add-intake asked Lark for '%s' and never heard back. If Lark already shows a Base "
              "of that name that this state file does not list, Lark made it before the connection dropped: close "
              "it with %s, because this run makes a new one." % (
                  name, _cmd(args, "close-sharing", "--token", "<its token>")))
    state["intake_requested"] = datetime.date.today().isoformat()
    write_state(args.state, state)
    print("1. Intake Base '%s'" % name)
    data = lark.base_create(name)
    token = _find_key(data, "base_token") or _find_key(data, "app_token")
    if not token:
        raise LarkError("base-create returned no base token: %s" % json.dumps(data)[:300])
    state["intake_base"] = {"token": token, "name": name, "url": _find_key(data, "url")}
    state.pop("intake_requested", None)
    write_state(args.state, state)
    print("2. its sharing, closed and read back")
    close_and_read_back(lark, schema, token, name)
    print("PASS: the Intake Base '%s' (%s) is made and closed. Make each Intake Table in it, then stamp it: %s"
          % (name, token, _cmd(args, "stamp-intake-table", "--state", shlex.quote(args.state), "--table-id", "<tbl>")))
    return 0


def stamp_table(lark, base, table, spec):
    """Create a stamp's columns a table lacks and read all of them back.
    -> (problems before any write, problems after, created). A column of a
    stamp name that is the wrong type or offers other options is never rebuilt:
    it may hold data."""
    live = {f["name"]: f for f in lark.field_list(base, table)}
    clash = mirror_stamp_problems(spec, live, only_present=True)
    if clash:
        return clash, [], []
    missing = [f for f in spec if f["name"] not in live]
    if missing:
        lark.field_create(base, table, missing)
    live = {f["name"]: f for f in lark.field_list(base, table)}
    return [], mirror_stamp_problems(spec, live), missing


def verb_stamp_watcher(lark, schema, args):
    """A Source table a Watcher adds rows to gets Source Ref and Source Note
    (watcher_source_stamp)."""
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    hub = state["data_hub_base"]["token"]
    t = next((x for x in _hub_tables(lark, hub) if x["id"] == args.table_id), None)
    if not t:
        print("REFUSED: %s is not a table in the Data Hub (%s)." % (args.table_id, hub))
        return 2
    row = next((r for r in lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
                if _cell_text(r.get("Table ID")) == t["id"]), None)
    role = row.get("Role") if row else None
    role = role[0] if isinstance(role, list) and role else role
    if _cell_text(role) != "Source":
        print("REFUSED: '%s' is %s. A Watcher adds rows to Source tables only, so only a Source "
              "takes its columns." % (t["name"], "a %s table" % _cell_text(role) if row else "not in the Table Registry"))
        print("Next: %s first." % _cmd(args, "register-table", "--state", shlex.quote(args.state), "--table-id",
                                       t["id"], "--role", "Source") if not row else
              "Next: a Watcher writes a Source table; pick the table its records are born in.")
        return 2
    return _stamp_verb(lark, hub, t, [f["lark"] for f in schema["watcher_source_stamp"]["fields"]], "the Watcher's two columns")


def verb_stamp_intake(lark, schema, args):
    """An Intake Table gets its four receipt columns (intake_table_stamp)."""
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if not state.get("intake_base", {}).get("token"):
        print("REFUSED: there is no Intake Base yet.")
        print("Next: %s, make the Intake Table in it, then run this again." % _cmd(
            args, "add-intake", "--state", shlex.quote(args.state)))
        return 2
    base = state["intake_base"]["token"]
    t = next((x for x in _hub_tables(lark, base) if x["id"] == args.table_id), None)
    if not t:
        print("REFUSED: %s is not a table in the Intake Base (%s). An Intake Table lives there and nowhere "
              "else." % (args.table_id, base))
        return 2
    return _stamp_verb(lark, base, t, [f["lark"] for f in schema["intake_table_stamp"]["fields"]], "its four receipt columns")


def _stamp_verb(lark, base, t, spec, words):
    clash, problems, made = stamp_table(lark, base, t["id"], spec)
    if clash:
        print("REFUSED: '%s' already has a column of a receipt name that is not the receipt column. Nothing was "
              "changed: a column holding data is never rebuilt here." % t["name"])
        report(clash)
        print("Next: rename that column in Lark (or move its data), then run this again.")
        return 2
    report(problems)
    if not problems:
        print("'%s' carries %s%s." % (t["name"], words, "" if made else " already; nothing changed"))
    return 0 if not problems else 1


def verb_stamp_mirror(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    hub = state["data_hub_base"]["token"]
    t = next((x for x in _hub_tables(lark, hub) if x["id"] == args.table_id), None)
    if not t:
        print("REFUSED: %s is not a table in the Data Hub (%s)." % (args.table_id, hub))
        return 2
    spec = [f["lark"] for f in schema["mirror_table_stamp"]["fields"]]
    live = {f["name"]: f for f in lark.field_list(hub, t["id"])}
    problems = mirror_stamp_problems(spec, live, only_present=True)
    if problems:
        print("REFUSED: '%s' already has a column of a receipt name that is not the receipt column. "
              "Nothing was changed: a column holding data is never rebuilt here." % t["name"])
        report(problems)
        print("Next: rename that column in Lark (or move its data), then run this again.")
        return 2
    missing = [f for f in spec if f["name"] not in live]
    if missing:
        lark.field_create(hub, t["id"], missing)
    live = {f["name"]: f for f in lark.field_list(hub, t["id"])}
    problems = mirror_stamp_problems(spec, live)
    report(problems)
    if not problems:
        print("'%s' carries its four receipt columns%s." % (
            t["name"], "" if missing else " already; nothing changed"))
    return 0 if not problems else 1


def mirror_stamp_problems(spec, live, only_present=False):
    """Names, types and select options of the four receipt columns against
    the live columns ({name: field}). Shared with breakthrough-company-os's
    Pipe through the schema file, never through this function."""
    problems = []
    for f in spec:
        got = live.get(f["name"])
        if got is None:
            if not only_present:
                problems.append("column '%s' is missing" % f["name"])
            continue
        if not type_matches(f["type"], got.get("type")):
            problems.append("column '%s' is %s, should be %s" % (f["name"], got.get("type"), f["type"]))
        elif f.get("options"):
            want = [o["name"] for o in f["options"]]
            have = [o.get("name") for o in (got.get("options") or [])]
            if sorted(want) != sorted(have):
                problems.append("column '%s' offers %s, should offer %s" % (f["name"], have, want))
    return problems


def _row_count(val):
    val = val[0] if isinstance(val, list) and val else val
    try:
        return None if val in (None, "") else int(float(_cell_text(val)))
    except ValueError:
        return None


def set_row_count(lark, state, table_id, count):
    """Write `count` into the Table Registry row whose Table ID is `table_id`,
    touching no other column, and read the row back. Returns the row's Table
    name. Raises Mismatch when there is not exactly one such row or the
    read-back differs (any other column included); LarkError when Lark refuses.
    The backup calls this after a good backup."""
    reg, treg = state["registry_base"]["token"], state["tables"]["table"]
    rows = [r for r in lark.record_list(reg, treg) if _cell_text(r.get("Table ID")) == table_id]
    if len(rows) != 1:
        raise Mismatch("Table Registry holds %d rows for %s; one table, one row" % (len(rows), table_id))
    before = rows[0]
    lark.record_upsert(reg, treg, {"Row count": int(count)}, before["_id"])
    back = [r for r in lark.record_list(reg, treg) if r["_id"] == before["_id"]]
    if len(back) != 1 or _row_count(back[0].get("Row count")) != int(count):
        raise Mismatch("Table Registry '%s' Row count reads %s after writing %d" % (
            _cell_text(before.get("Table")), back and back[0].get("Row count"), int(count)))
    moved = sorted(k for k in set(before) | set(back[0])
                   if k not in ("_id", "Row count") and before.get(k) != back[0].get(k))
    if moved:
        raise Mismatch("Table Registry '%s': writing Row count also changed %s"
                       % (_cell_text(before.get("Table")), ", ".join(moved)))
    return _cell_text(before.get("Table"))


def verb_set_row_count(lark, schema, args):
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if args.count < 0:
        print("REFUSED: a row count is never negative.")
        return 2
    name = set_row_count(lark, state, args.table_id, args.count)
    print("OK: Table Registry '%s' Row count is %d, read back." % (name, args.count))
    return 0


NEAR_LIMIT = 0.8
EXIT_NOT_CONNECTED = 5


def verb_tables(lark, schema, args):
    """One read of the Table Registry, for the command base's session start.

    Read-only: the Table Registry, Registry Info's Lark plan cell (unless --plan
    is given) and the Data Hub's table list for each table's row count now.
    Exit 5 when no state file exists (the
    registry is not connected on this machine), which the caller treats as
    "say nothing"; every other non-zero exit is a real stop.
    """
    if not os.path.exists(args.state):
        print("NOT CONNECTED: no registry state file at %s" % args.state)
        return EXIT_NOT_CONNECTED
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    # Without --plan the plan is the one Registry Info's Lark plan cell holds, never a guess.
    plan = (args.plan or "").lower()
    if not plan:
        try:
            plan = info_plan(read_info_row(lark, state))
        except (LarkError, Mismatch, KeyError):
            plan = "unknown"
    limit = ROW_LIMITS.get(plan, ROW_LIMITS["starter"])
    rows = lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
    # Each table's row count as the Data Hub holds it now; the Table Registry's Row count is only what
    # register-table counted, so it is the fallback when the Data Hub cannot be listed.
    try:
        live = {t.get("id"): t.get("records_count") for t in lark.table_list(state["data_hub_base"]["token"])}
    except (LarkError, KeyError):
        live = {}
    entries = []
    for row in rows:
        now = live.get(_cell_text(row.get("Table ID")))
        count = int(now) if isinstance(now, (int, float)) and not isinstance(now, bool) else _row_count(row.get("Row count"))
        role = row.get("Role")
        role = role[0] if isinstance(role, list) and role else role
        e = {"table": _cell_text(row.get("Table")) or "", "role": _cell_text(role) or "",
             "row_count": count, "backup": row.get("Backup") is True,
             "approval": bool((_cell_text(row.get("Approval")) or "").strip())}
        e["near_limit"] = count is not None and count >= NEAR_LIMIT * limit
        entries.append(e)
    out = {"read_at": datetime.date.today().isoformat(), "plan": plan,
           "row_limit": limit, "tables": entries,
           "near_limit": [e["table"] for e in entries if e["near_limit"]]}
    if args.json:
        print(json.dumps(out, ensure_ascii=False))
        return 0
    print("Table Registry: %d tables (plan %s, %d rows per table)" % (len(entries), plan, limit))
    for e in entries:
        print("  %-24s %-7s rows %s%s" % (e["table"], e["role"] or "-",
                                         "?" if e["row_count"] is None else e["row_count"],
                                         "  NEAR LIMIT" if e["near_limit"] else ""))
    return 0


def verb_time_zone(lark, schema, args):
    """Read, and with --set change, the time zone of every Base: Registry, Data Hub, Operations.

    Lark keeps dates, and "today" and "tomorrow" in a view, in the Base's own
    time zone; a Base that was never given one reads back without one and
    behaves as UTC (eight hours off for Malaysia). Station 5 runs this right
    after `create` with the owner's zone, and go-organization Step O3 again once
    the Operations Base exists. Exit 0 when (with --set) every Base reads back
    that zone, 1 when a read-back differs, 2 for a bad zone name or
    state, 3 when lark-cli refuses the change (then the owner sets it by hand).
    """
    if not os.path.exists(args.state):
        print("STOPPED: no registry state file at %s" % args.state)
        return 2
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    zone = (args.set or "").strip()
    if args.set is not None:
        try:
            import zoneinfo
            zoneinfo.ZoneInfo(zone)
        except Exception:
            print("STOPPED: %r is not a time zone name (write it like Asia/Kuala_Lumpur)" % args.set)
            return 2
    bases = [("Registry", state["registry_base"]), ("Data Hub", state["data_hub_base"])]
    if (state.get("operations_base") or {}).get("token"):
        bases.append(("Operations", state["operations_base"]))
    for label, b in bases:
        if zone and lark.base_time_zone(b["token"]) != zone:
            lark.base_set_time_zone(b["token"], zone)
    back = []
    for label, b in bases:
        try:
            back.append((label, lark.base_time_zone(b["token"])))
        except LarkError as exc:
            # a joiner reads, never sets, and may not open the Data Hub yet
            if zone or not state.get("joined_by_ticket"):
                raise
            print("  %-9s (not readable with this login: %s)" % (label, str(exc)[:80]))
    for label, z in back:
        print("  %-9s %s" % (label, z or "(none set: Lark reads it as UTC)"))
    if zone:
        wrong = [label for label, z in back if z != zone]
        if wrong:
            raise Mismatch("time zone set to %s but %s reads back otherwise" % (zone, " and ".join(wrong)))
        print("TIME ZONE: %s Bases read back %s" % ("both" if len(back) == 2 else "all %s" % {3: "three"}.get(
            len(back), len(back)), zone))
    return 0


# [the company's Lark plan in Registry Info]

PLANS = ("starter", "pro", "enterprise", "unknown")


def info_plan(row):
    """The Lark plan a Registry Info row holds: starter, pro, enterprise or unknown (empty reads unknown)."""
    got = (_cell_text((row or {}).get("Lark plan")) or "").strip().lower()
    return got or "unknown"


def verb_plan(lark, schema, args):
    """Read, and with --set write, the company's Lark plan in Registry Info.

    A machine (the Gate bot first) reads the plan here, never in a vault. A
    registry made before the column joined the schema takes it here (added,
    nothing else changed). Exit 0 read back, 1 a read-back differs, 2 usage
    or state, 3 lark-cli refused.
    """
    if not os.path.exists(args.state):
        print("STOPPED: no registry state file at %s" % args.state)
        return 2
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    reg, info_t = state["registry_base"]["token"], state["tables"]["info"]
    plan = None
    if args.set is not None:
        plan = args.set.strip().lower()
        if plan not in PLANS:
            raise Refused("--set is one of %s (bootstrap-progress lark_plan:), not %r" % (", ".join(PLANS), args.set))
        added = add_missing_columns(lark, reg, info_t, schema["registry_info"])
        if added:
            print("   Registry Info: added the column %s (a registry made before it joined the schema)" % ", ".join(added))
        row = read_info_row(lark, state)
        if (_cell_text(row.get("Lark plan")) or "").strip().lower() != plan:
            lark.record_upsert(reg, info_t, {"Lark plan": [plan]}, record_id=row["_id"])
    row = read_info_row(lark, state)
    raw = (_cell_text(row.get("Lark plan")) or "").strip()
    print("Lark plan in Registry Info: %s" % (raw or "(empty: every machine reads it as unknown)"))
    if plan is None:
        if not raw:
            print("Next: run %s with the plan bootstrap-progress lark_plan: holds." % _cmd(
                args, "plan", "--state", shlex.quote(args.state), "--set", "<lark_plan>"))
        return 0
    if raw.lower() != plan:
        raise Mismatch("Lark plan was written as %s but Registry Info reads back %r" % (plan, raw))
    rule = (schema.get("line_grammar") or {}).get("gate_free_plan") or {}
    print("PLAN: Registry Info reads back %s; every machine reads the plan there. Keep bootstrap-progress "
          "lark_plan: the same." % plan)
    if plan in rule.get("plans", []):
        print("On this plan a Gate bot ignores a row's %s lines and says so: %s" % (
            ", ".join(rule.get("waits", [])), rule.get("why", "")))
    return 0


# [the Chief's Mirror tick for Staff]

# go-organization check 5's free-plan sentence, the one the Staff role this tick feeds stands on.
ROLES_NEED_PRO = ("the staff roles in the Data Hub (who may see and change which rows) are an advanced-permissions "
                  "feature, Pro only")
# org.py staff-roles says the same when the column is ticked on a table that is not a Mirror.
MIRROR_ONLY = "that column is for Mirror tables only"


def verb_staff_may_read(lark, schema, args):
    """Tick, or clear, one Mirror table's `Staff may read` in the Table Registry.

    The Chief's yes, table by table (go-organization Step O9): the Staff role
    `org.py staff-roles` derives then reads that Mirror, every row, read-only.
    Refused on a joiner's state (Chief only), on a table that is not a
    Mirror, and on the free plan or a plan not known (the role needs Pro).
    Exit 0 read back, 1 a read-back differs, 2 usage, state or refusal,
    3 lark-cli refused.
    """
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if state.get("joined_by_ticket"):
        print("REFUSED, nothing was written: this state file was joined by ticket (%s). Only the Chief ticks "
              "'Staff may read', from his own state file." % state["joined_by_ticket"])
        return 2
    plan = info_plan(read_info_row(lark, state))
    if plan not in ("pro", "enterprise"):
        print("REFUSED, nothing was written: the company's Lark plan reads %s in Registry Info, and 'Staff may read' "
              "feeds the Staff role in the Data Hub: %s. Ask again once the plan is Pro (%s, then Step O9)." % (
                  plan, ROLES_NEED_PRO, _cmd(args, "plan", "--state", shlex.quote(args.state), "--set", "pro")))
        return 2
    want = " ".join((args.table or "").split())
    reg, tab = state["registry_base"]["token"], state["tables"]["table"]
    rows = [r for r in lark.record_list(reg, tab)
            if " ".join((_cell_text(r.get("Table")) or "").split()).lower() == want.lower()]
    if len(rows) != 1:
        print("REFUSED, nothing was written: %s rows of the Table Registry are named '%s'. %s lists them." % (
            "no" if not rows else len(rows), want, _cmd(args, "tables", "--state", shlex.quote(args.state))))
        return 2
    row = rows[0]
    name = _cell_text(row.get("Table")) or want
    role = _cell_text(row.get("Role")) or ""
    if role != "Mirror":
        print("REFUSED, nothing was written: '%s' is a %s table; %s." % (name, role or "Role-less", MIRROR_ONLY))
        return 2
    on = bool(args.on)
    if (row.get("Staff may read") is True) != on:
        lark.record_upsert(reg, tab, {"Staff may read": on}, record_id=row["_id"])
    back = [r for r in lark.record_list(reg, tab) if r["_id"] == row["_id"]]
    got = bool(back) and back[0].get("Staff may read") is True
    if got != on:
        raise Mismatch("'Staff may read' on '%s' was written %s but reads back %s" % (
            name, "ticked" if on else "clear", "ticked" if got else "clear"))
    print("STAFF MAY READ: '%s' reads back %s in the Table Registry." % (name, "ticked" if on else "clear"))
    print("Next: run `python3 org.py%s staff-roles --state %s`, the dry run first (Step O9), read it to him, then on his "
          "yes `python3 org.py%s staff-roles --state %s --apply`: the Staff role %s this Mirror only once the roles are "
          "applied." % (" --profile %s" % shlex.quote(args.profile) if args.profile else "", shlex.quote(args.state),
                        " --profile %s" % shlex.quote(args.profile) if args.profile else "", shlex.quote(args.state),
                        "reads" if on else "stops reading"))
    return 0


# [the Chief's link sharing sweep]

SWEEP_BASES = (("registry_base", "Registry"), ("data_hub_base", "Data Hub"),
               ("operations_base", "Operations"), ("intake_base", "Intake"))
SWEEP_MAX_NODES = 5000


def _tenant_host(state):
    for key, _label in SWEEP_BASES:
        m = re.match(r"^(https?://[^/]+)/", (state.get(key) or {}).get("url") or "")
        if m:
            return m.group(1)
    return None


def _wiki_token(val):
    text = (_cell_text(val) or "").strip()
    m = re.search(r"/wiki/([A-Za-z0-9]+)", text)
    if m:
        return m.group(1)
    return text if re.match(r"^[A-Za-z0-9]+$", text) else ""


def _node_of(data, token=""):
    n = data.get("node") if isinstance(data, dict) and isinstance(data.get("node"), dict) else (data or {})
    return {"token": n.get("node_token") or token, "space": str(n.get("space_id") or ""),
            "title": str(n.get("title") or ""), "has_child": n.get("has_child")}


def _wiki_children(lark, space, token):
    data = lark.run(["wiki", "+node-list", "--space-id", space, "--parent-node-token", token,
                     "--page-all", "--page-limit", "0"])
    items = _items(data, "items") or (data.get("nodes") if isinstance(data, dict) and isinstance(data.get("nodes"), list) else [])
    return [_node_of({"node": i}) for i in items if isinstance(i, dict) and i.get("node_token")]


def _lark_said(exc):
    return "Lark code %s: %s" % (exc.code or "none", str(exc)) if isinstance(exc, LarkError) else str(exc)


def sweep_read(lark, schema, state):
    """Read link sharing on every Base the state names and every node under every Brain Registry root.

    -> (entries, notes). An entry: {kind, name, token, link, state: closed|open|unread, what, why}.
    Nothing is written. The wiki is walked, never read from a list kept by the scripts: a page a person
    makes in Lark under a closed parent is born tenant_readable (seen on a real tenant).
    """
    host = _tenant_host(state)
    want = schema["bases"]["sharing"]["read_back"]
    words = schema["bases"]["sharing"]["words"]
    closed_values = set(schema["sharing_sweep"].get("wiki_closed") or ["closed"])
    entries = []
    for key, label in SWEEP_BASES:
        b = state.get(key) or {}
        if not b.get("token"):
            continue
        e = {"kind": "base", "name": b.get("name") or label, "token": b["token"],
             "link": b.get("url") or ("%s/base/%s" % (host, b["token"]) if host else b["token"])}
        try:
            got = lark.sharing_read(b["token"], list(want))
        except LarkError as exc:
            e.update(state="unread", why=_lark_said(exc))
        else:
            bad = [k for k in want if got[k] != want[k]]
            e.update(state="open" if bad else "closed", what=", ".join("%s %s" % (words[k], got[k]) for k in bad))
        entries.append(e)
    brain_t = (state.get("tables") or {}).get("brain")
    if not brain_t:
        entries.append({"kind": "wiki", "name": "the company wiki", "token": "", "link": "", "state": "unread",
                        "why": "no Brain Registry in the state file, so no subtree root to walk (go-organization "
                               "builds it at O2)"})
        return entries
    roots = []
    for row in lark.record_list(state["registry_base"]["token"], brain_t):
        tok = _wiki_token(row.get("Subtree root"))
        who = (_cell_text(row.get("Brain")) or "").strip() or "a brain"
        if tok and tok not in [r[0] for r in roots]:
            roots.append((tok, who))
        elif not tok:
            entries.append({"kind": "wiki", "name": "%s's subtree" % who, "token": "", "link": "", "state": "unread",
                            "why": "its Brain Registry row has no Subtree root"})
    seen = set()
    for root, who in roots:
        try:
            top = _node_of(lark.run(["wiki", "+node-get", "--node-token", root]), root)
        except LarkError as exc:
            entries.append({"kind": "wiki", "name": "%s's subtree root" % who, "token": root,
                            "link": "%s/wiki/%s" % (host, root) if host else root, "state": "unread",
                            "why": _lark_said(exc)})
            continue
        queue = [(top, 0)]
        while queue:
            node, depth = queue.pop(0)
            if node["token"] in seen:
                continue
            seen.add(node["token"])
            if len(seen) > SWEEP_MAX_NODES:
                entries.append({"kind": "wiki", "name": "%s's subtree" % who, "token": root, "link": "",
                                "state": "unread", "why": "more than %d nodes: the walk stopped there" % SWEEP_MAX_NODES})
                break
            e = {"kind": "wiki", "name": node["title"] or ("%s's subtree root" % who if depth == 0 else node["token"]),
                 "token": node["token"], "link": "%s/wiki/%s" % (host, node["token"]) if host else node["token"]}
            try:
                val = _find_key(lark.run(["drive", "+permission-get-setting", "--token", node["token"], "--type", "wiki"]),
                                "link_share_entity")
                if val is None:
                    raise LarkError("the answer carried no link_share_entity")
            except LarkError as exc:
                e.update(state="unread", why=_lark_said(exc))
            else:
                e.update(state="closed" if str(val) in closed_values else "open", what="link sharing %s" % val)
            entries.append(e)
            if depth == 0 or node["has_child"] is not False:
                try:
                    kids = _wiki_children(lark, top["space"], node["token"])
                except LarkError as exc:
                    entries.append({"kind": "wiki", "name": "the pages under %s" % e["name"], "token": node["token"],
                                    "link": e["link"], "state": "unread", "why": "not listed: %s" % _lark_said(exc)})
                    continue
                queue.extend((k, depth + 1) for k in kids)
    return entries


def sweep_close(lark, schema, e):
    """Close one open object and read it back; -> (closed: bool, why)."""
    try:
        if e["kind"] == "base":
            lark.sharing_close(e["token"], schema["bases"]["sharing"]["set"])
            want = schema["bases"]["sharing"]["read_back"]
            got = lark.sharing_read(e["token"], list(want))
            bad = [k for k in want if got[k] != want[k]]
            return (not bad), ("reads back %s" % ", ".join("%s %s" % (k, got[k]) for k in bad) if bad else "")
        lark.run(["drive", "permission.public", "patch", "--token", e["token"], "--type", "wiki",
                  "--data", json.dumps({"link_share_entity": "closed"}), "--yes"])
        val = _find_key(lark.run(["drive", "+permission-get-setting", "--token", e["token"], "--type", "wiki"]),
                        "link_share_entity")
        ok = str(val) in set(schema["sharing_sweep"].get("wiki_closed") or ["closed"])
        return ok, ("" if ok else "reads back link sharing %s" % val)
    except LarkError as exc:
        return False, _lark_said(exc)


def roster_role(lark, state, oid):
    """The Staff Roster Role (old names read as new) of the live row whose Person holds this open_id, or None:
    no roster (solo), or the person is not on it."""
    if not state or not oid or "staff" not in (state.get("tables") or {}):
        return None
    for row in lark.record_list(state["registry_base"]["token"], state["tables"]["staff"]):
        status = row.get("Status")
        status = status[0] if isinstance(status, list) and status else status
        if _cell_text(status) == "Left" or oid not in _ids(row.get("Person")):
            continue
        role = row.get("Role")
        role = role[0] if isinstance(role, list) and role else role
        return role_name(_cell_text(role)) or None
    return None


def roster_name(lark, state, oid):
    """The Staff Roster's name for the person whose Person cell holds this open_id, or None.

    The Chief's own login wrote that row (org.py people-add), so its Person cell is in the same id space as
    the owner the Chief's +node-get names. The Name cell first, then the Person cell's own name."""
    if not state or not oid or "staff" not in (state.get("tables") or {}):
        return None
    try:
        rows = lark.record_list(state["registry_base"]["token"], state["tables"]["staff"])
    except LarkError:
        return None
    for row in rows:
        if oid not in _ids(row.get("Person")):
            continue
        for name in [(_cell_text(row.get("Name")) or "").strip()] + _people(row.get("Person")):
            if name and name != oid:
                return name
    return None


def sweep_owner_note(lark, e, me, state=None):
    """Why a close did not hold, from the object's Lark owner. Fills e['owner_id'] and e['owner'].

    The owner's name: the Staff Roster row whose Person holds the open_id first; then the contact read
    (which, on a real tenant, answered the Chief's login with no name at all);
    with neither, the open_id and "(not on the Staff Roster)", never the id twice."""
    if e["kind"] != "wiki":
        return ""
    try:
        oid = _find_key(lark.run(["wiki", "+node-get", "--node-token", e["token"]]), "owner") or ""
    except LarkError as exc:
        return " Its Lark owner could not be read (%s), so close it by hand in Lark, or ask whoever made it" % _lark_said(exc)
    if not oid:
        return " Lark named no owner for it, so close it by hand in Lark, or ask whoever made it"
    e["owner_id"] = oid
    if oid == me.get("open_id"):
        e["owner"] = me.get("name") or oid
        return (" You are its Lark owner, so the close was refused for another reason: open it in Lark, Share, "
                "then link sharing: only collaborators")
    name = roster_name(lark, state, oid)
    if not name:
        try:
            name = _find_key(lark.api("GET", "/open-apis/contact/v3/users/%s" % oid,
                                      params={"user_id_type": "open_id"}), "name")
        except LarkError:
            name = None
    if name and name != oid:
        e["owner"] = name
        who = "%s (%s)" % (name, oid)
    else:
        e["owner"] = who = "%s (not on the Staff Roster)" % oid
    # Only what was seen. On a real tenant the Chief's close held on a page their Lead
    # owned, so "only the owner can change it" is not a rule this line may state.
    return " Your login's close did not hold; its Lark owner is %s" % who


def sweep_owner_request(lark, state, e, me):
    """One Request to the page's owner to close it, carrying only the page's name and link. Never a
    second while one is open for the same page (its Ref), whatever kind an earlier one was filed as.
    Kind System problem: an open page is a hole in the fence, not a change to the page's words, so the
    Support bot tells its owner at once (link only) instead of folding it into the 9 o'clock digest of
    knowledge CRs."""
    ops, tables = state["operations_base"]["token"], state.get("operations_tables") or {}
    if not tables.get("requests"):
        return "No Request was raised: the state names no Requests table. Ask %s to close it in Lark." % e["owner"]
    ref = "sharing-sweep:open:%s" % e["token"]
    rows = lark.record_list(ops, tables["requests"])
    def status(r):
        val = r.get("Status")
        return _cell_text(val[0] if isinstance(val, list) and val else val)

    same = [r for r in rows if (_cell_text(r.get("Ref")) or "") == ref and status(r) == "Open"]
    if same:
        return "A Request to %s to close it is already open (%s); no second one was raised." % (e["owner"], same[0]["_id"])
    values = {"Request": "Close link sharing on the wiki page '%s' (%s): it is open to everyone in the company by its "
                         "link, and only you, its owner, can close it: open it in Lark, Share, then link sharing: only "
                         "collaborators." % (e["name"], e["link"]),
              "Kind": ["System problem"], "Status": ["Open"], "Raised through": "Session", "Link": e["link"], "Ref": ref,
              "Assigned to": [{"id": e["owner_id"]}],
              "Raised at": int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)}
    if me.get("open_id"):
        values["Raised by"] = [{"id": me["open_id"]}]
    before = {r["_id"] for r in rows}
    lark.record_upsert(ops, tables["requests"], values)
    new = [r for r in lark.record_list(ops, tables["requests"]) if r["_id"] not in before and
           (_cell_text(r.get("Ref")) or "") == ref]
    if len(new) != 1:
        raise Mismatch("the Request to %s did not read back once (%d rows)" % (e["owner"], len(new)))
    return "Raised a Request to %s to close it (%s): it carries the page's name and link only." % (e["owner"], new[0]["_id"])


def sweeps_table(lark, schema, state, args):
    """The Operations Base's Sharing Sweeps table ID; made the first time on an Operations Base built before it."""
    spec = schema["operations_tables"]["sweeps"]
    ops = state["operations_base"]["token"]
    tables = state.setdefault("operations_tables", {})
    live = lark.table_list(ops)
    t = find_table(live, table_id=tables.get("sweeps")) or find_table(live, name=spec["table_name"])
    if t and "sweeps" not in tables:
        problems = [p for p in compare_fields(spec, lark.field_list(ops, t["id"]), spec["table_name"])
                    if "description" not in p]
        if problems:
            raise Refused("a table named '%s' is already in the Operations Base, not in the state file, and its "
                          "columns differ from registry-schema.json (%s). Look at it in Lark first." % (
                              spec["table_name"], "; ".join(problems)))
    if not t:
        print("   Operations: made the %s table (an Operations Base built before it)" % spec["table_name"])
        lark.table_create(ops, spec["table_name"], field_payloads(spec))
        t = find_table(lark.table_list(ops), name=spec["table_name"])
        if not t:
            raise Mismatch("%s not found after create" % spec["table_name"])
    if tables.get("sweeps") != t["id"]:
        tables["sweeps"] = t["id"]
        write_state(args.state, state)
    return t["id"]


def verb_sharing_sweep(lark, schema, args):
    """The Chief's weekly link sharing sweep. Run with the Chief's own login, on their machine.

    Reads every Base the state names and every node of every Brain Registry subtree (walked), prints only
    what is open, by name and link, and what could not be read, with Lark's code. --close (only after the
    Chief said yes) closes each open one and reads it back. Then one row in Operations' Sharing Sweeps
    (date and counts, never a name or a link), read back. A vault with no organization skips it in one line.
    Exit 0 nothing open or unread · 1 something open left or unread · 2 usage · 3 lark-cli refused.
    """
    st_path = args.state or ""
    state = read_state(st_path) if st_path and os.path.exists(st_path) else None
    if state is None or not (state.get("operations_base") or {}).get("token"):
        print("SHARING SWEEP SKIPPED: no organization here (%s), so there is no company wiki or Operations Base "
              "to sweep." % ("no registry state file at %s" % st_path if state is None else
                            "the registry state names no Operations Base"))
        return 0
    if state.get("joined_by_ticket"):
        print("SHARING SWEEP SKIPPED: this vault joined the company by ticket; link sharing is swept from the "
              "Chief's own Session, with their own login.")
        return 0
    if guard(args, state):
        print(guard(args, state))
        return 2
    rule = schema["sharing_sweep"]
    me = lark.whoami()
    print("SHARING SWEEP as %s (lark-cli profile %s)" % (me.get("name") or "?", lark.profile or "the active one"))
    entries = sweep_read(lark, schema, state)
    nodes = [e for e in entries if e.get("token")]
    opened = [e for e in entries if e["state"] == "open"]
    unread = [e for e in entries if e["state"] == "unread"]
    bases = len([e for e in nodes if e["kind"] == "base"])
    print("Read: %d Bases and %d wiki nodes; open %d, could not read %d." % (
        bases, len([e for e in nodes if e["kind"] == "wiki" and e["state"] != "unread"]), len(opened), len(unread)))
    closed = []
    if opened:
        print("OPEN (%d), link sharing not closed:" % len(opened))
        for e in opened:
            print("  - %s  %s  (%s)" % (e["name"], e["link"], e.get("what") or "open"))
            if args.close:
                ok, why = sweep_close(lark, schema, e)
                if ok:
                    closed.append(e)
                    print("      closed, read back closed")
                else:
                    e["why"] = why
                    print("      NOT closed: %s.%s" % (why, sweep_owner_note(lark, e, me, state)))
                    if e.get("owner_id") and e["owner_id"] != me.get("open_id"):
                        print("      %s" % sweep_owner_request(lark, state, e, me))
    if unread:
        print("COULD NOT READ (%d):" % len(unread))
        for e in unread:
            print("  - %s  %s  (%s)" % (e["name"], e["link"] or "-", e.get("why")))
    left = [e for e in opened if e not in closed]
    sweeps = sweeps_table(lark, schema, state, args)
    ops = state["operations_base"]["token"]
    at = int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)
    values = {rule["date_field"]: at, "Objects read": len([e for e in nodes if e["state"] != "unread"]),
              "Open found": len(opened), "Closed": len(closed), "Unread": len(unread)}
    if me.get("open_id"):
        values["Swept by"] = [{"id": me["open_id"]}]
    lark.record_upsert(ops, sweeps, values)
    back = [r for r in lark.record_list(ops, sweeps) if _swept_at_ms(r.get(rule["date_field"])) == at]
    if not back:
        raise Mismatch("the Sharing Sweeps row for this sweep did not read back")
    print("SWEEP RECORDED: Sharing Sweeps, %s %s; the Auditor reads this date." % (
        rule["date_field"], datetime.datetime.fromtimestamp(at / 1000).strftime("%Y-%m-%d %H:%M")))
    if left and not args.close:
        print("Next: read the OPEN list to the owner and ask whether to close them. On his yes, run %s: it closes "
              "each one and reads it back." % _cmd(args, "sharing-sweep", "--state", shlex.quote(st_path), "--close"))
    elif left:
        print("Next: each NOT closed line says what Lark read back and who owns it; ask that owner to close it in "
              "Lark (Share, then link sharing: only collaborators): each one owned by someone else now has one Request "
              "assigned to them. Run %s again after they close it: the next sweep finds it closed, or finds the same Request "
              "still open and raises no second one." % _cmd(args, "sharing-sweep", "--state", shlex.quote(st_path)))
    if unread:
        print("Next (could not read): a 1063002 or 131006 means this login may not read that node's settings: its "
              "Lark owner (a page someone made by hand) closes link sharing in Lark, or transfers the page to the "
              "Chief; a listing failure that clears by waiting needs only this sweep again.")
    if not left and not unread:
        print("PASS: nothing is open.")
    return 0 if not left and not unread else 1


def _swept_at_ms(val):
    if isinstance(val, list):
        val = val[0] if val else None
    if isinstance(val, (int, float)):
        return int(val)
    try:
        return int(float(str(val)))
    except (TypeError, ValueError):
        try:
            return int(datetime.datetime.fromisoformat(str(val)).timestamp() * 1000)
        except ValueError:
            return None


SCOPE_LISTS = {"gate": "gate_bot_scopes", "support": "support_bot_scopes", "auditor": "auditor_scopes",
               "heartbeat": "heartbeat_scopes", "backup": "backup_scopes",
               "hod": "hod_app_scopes", "founder": "founder_login"}


def console_scopes(schema, which):
    """The developer console's batch import for one app: {"scopes": {"tenant": [...], "user": [...]}}.

    Chief: the company login's extras, as user scopes of the Chief's own app.
    """
    block = schema[SCOPE_LISTS[which]]
    if which == "founder":
        # everything the Chief's one login asks for beyond --recommend, so the app enables all of it
        return {"scopes": {"tenant": [], "user": login_scopes(schema, "founder")}}
    tenant = block.get("app", block.get("tenant", []))
    user = block.get("person", block.get("user", []))
    return {"scopes": {"tenant": list(tenant), "user": list(user)}}


def export_sides(obj):
    """{"tenant": [...], "user": [...]} from a console Export ({"scopes": {...}}) or a bare {tenant, user}."""
    if not isinstance(obj, dict):
        raise ValueError("an Export is a JSON object")
    inner = obj.get("scopes") if isinstance(obj.get("scopes"), dict) else obj
    if not any(k in inner for k in ("tenant", "user")):
        raise ValueError("no \"tenant\" or \"user\" list in it")
    out = {}
    for side in ("tenant", "user"):
        val = inner.get(side) or []
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            raise ValueError("\"%s\" is not a list of scope names" % side)
        out[side] = [x.strip() for x in val if x.strip()]
    return out


def scope_check(schema, kind, export):
    """(extra, missing), each {"tenant": [...], "user": [...]}: an app's scopes against its list (scope_check).

    By exact name, each side on its own; Lark's own scopes are tolerated; for a
    minimum_only kind no extra is named. scope_supersets never counts here.
    """
    rule = schema["scope_check"]
    want = console_scopes(schema, kind)["scopes"]
    have = export_sides(export)
    extra, missing = {}, {}
    for side in ("tenant", "user"):
        extra[side] = [] if kind in rule["minimum_only"] else [
            x for x in have[side] if x not in want[side] and x not in rule["tolerated"]]
        missing[side] = [x for x in want[side] if x not in have[side]]
    return extra, missing


def case_export(schema, case):
    """A scope_check case's Export: the kind's list with its add and drop applied per side."""
    want = console_scopes(schema, case["for"])["scopes"]
    out = {}
    for side in ("tenant", "user"):
        drop = set((case.get("drop") or {}).get(side, []))
        out[side] = [x for x in want[side] if x not in drop] + list((case.get("add") or {}).get(side, []))
    return {"scopes": out}


def _publish(schema):
    """The publish sentence, true on both kinds of tenant (scope_check.publish_rule)."""
    rule = schema["scope_check"].get("publish_rule") or ""
    return rule[:1].lower() + rule[1:].rstrip(".")


def _export_step(schema):
    """The Export step with the search box cleared first (scope_check.export_rule)."""
    return "%s Then Batch import/export > Export" % (schema["scope_check"].get("export_rule") or "").strip()


def looks_filtered(schema, kind, export):
    """True when an Export holds no EXTRA and far fewer scopes than the list."""
    extra, _missing = scope_check(schema, kind, export)
    want = console_scopes(schema, kind)["scopes"]
    have = export_sides(export)
    total = len(want["tenant"]) + len(want["user"])
    held = len(have["tenant"]) + len(have["user"])
    return (not any(extra.values()) and total > 0
            and held < total * float(schema["scope_check"].get("filtered_below") or 0.5))


def _scope_check_report(schema, kind, export, where, user_only=False, again=None):
    if not user_only and looks_filtered(schema, kind, export):
        have = export_sides(export)
        want = console_scopes(schema, kind)["scopes"]
        print("This Export looks filtered: it holds %d of the list's %d scopes and nothing else is wrong. The console's "
              "Export copies only what the scope search box shows." % (
                  len(have["tenant"]) + len(have["user"]), len(want["tenant"]) + len(want["user"])))
        print("Next: %s, save all of it to the file again, and run this again before changing anything on the app."
              % _export_step(schema))
        return 1
    extra, missing = scope_check(schema, kind, export)
    if user_only:
        extra["tenant"], missing["tenant"] = [], []
    bad = False
    for side in ("tenant", "user"):
        if extra[side]:
            bad = True
            print("EXTRA %s: %s" % (side, ", ".join(extra[side])))
        if missing[side]:
            bad = True
            print("MISSING %s: %s" % (side, ", ".join(missing[side])))
        wider = broader_scopes(schema)
        for name in missing[side]:
            for big in wider.get(name, []):
                if big in extra[side]:
                    print("  %s holds %s instead of %s: an app is held to the narrower one (least privilege), so remove "
                          "the broader and add the listed one." % (side, big, name))
    if not bad:
        print("PASS: %s holds %s list%s%s." % (
            where, "at least its" if kind in schema["scope_check"]["minimum_only"] else "exactly its",
            " (the user scopes; lark-cli reads no tenant scopes of a profile's app)" if user_only else "",
            "" if kind in schema["scope_check"]["minimum_only"] else
            " (Lark's own %s tolerated)" % " and ".join(schema["scope_check"]["tolerated"])))
        return 0
    steps = []
    if any(extra.values()):
        steps.append("in the developer console, the app > Permissions & Scopes, remove each EXTRA scope with its "
                     "row's Remove (Batch import only adds; it never takes one away)")
    if any(missing.values()):
        steps.append("add each MISSING one (Batch import what `registry.py scopes --for %s` prints)" % for_name(kind))
    pub = _publish(schema)
    print("Next: %s. %s. %s" % (", then ".join(steps), pub[:1].upper() + pub[1:],
                                ("Then %s" % again) if again else
                                "%s again, save all of it, and run this again." % _export_step(schema)))
    return 1


def verb_scopes(lark, schema, args):
    """Print an app's exact scope list as the console's batch import; or, with --check, compare an app with it."""
    block = schema[SCOPE_LISTS[args.which]]
    if getattr(args, "check", None):
        try:
            with open(args.check, encoding="utf-8") as fh:
                export = json.load(fh)
            export_sides(export)
        except (OSError, ValueError) as exc:
            print("STOPPED: %s is not an app's Export (%s). Next: in the developer console, the app > Permissions & "
                  "Scopes. %s, copy all of it into a file, and run this again." % (args.check, exc, _export_step(schema)))
            return 2
        return _scope_check_report(schema, args.which, export, "the app in %s" % args.check)
    if getattr(args, "check_app", False):
        if args.which == "hod":
            # A joiner's app is held to hod_app_scopes, which leaves out the two scopes `lark-cli auth
            # scopes` needs, so Lark answers 99991672 (seen on a real tenant). Never offered.
            print("STOPPED: --check-app cannot read a joiner's app. `lark-cli auth scopes` needs "
                  "admin:app.info:readonly or application:application:self_manage on the app, which the Lead list "
                  "leaves out on purpose, so Lark answers 99991672 (has not applied for the required scope).")
            print("Next: %s, save all of it to a file, and run %s." % (
                _export_step(schema), _cmd(args, "scopes", "--for", "lead", "--check", "<the file>")))
            return 2
        if args.which != "founder":
            print("STOPPED: --check-app reads the app of this --profile, which only the Chief's own login app has; "
                  "a bot's app has no profile: paste its Export and use --check <file>.")
            return 2
        scopes, why = lark.app_scopes()
        if scopes is None:
            print("STOPPED: lark-cli could not read the app's scopes: %s" % why)
            print("Next: save the app's Export from the developer console into a file and run %s." %
                  _cmd(args, "scopes", "--for", for_name(args.which), "--check", "<the file>"))
            return 3
        return _scope_check_report(schema, args.which, {"user": scopes}, "the app of profile %s" % (
            args.profile or "<p>"), user_only=True, again="run %s again: it reads the app itself." % _cmd(
                args, "scopes", "--for", for_name(args.which), "--check-app"))
    print(json.dumps(console_scopes(schema, args.which), indent=2, ensure_ascii=False))
    pub = _publish(schema)
    notes = ["Developer console > the app > Permissions & Scopes > Batch import: paste the block above. Batch import "
             "only adds: remove every scope the app shows that is not in the block with its row's Remove. %s. %s, "
             "save all of it to a file and run `registry.py scopes --for %s --check <the file>`." % (
                 pub[:1].upper() + pub[1:], _export_step(schema), for_name(args.which)) if args.which != "founder" else
             "Developer console > your own lark-cli app (the one profile <p> was made with) > Permissions & Scopes > "
             "Batch import: paste the block above (user scopes, added to what the app already enables). %s. Read it "
             "back with `registry.py --profile <p> scopes --for chief --check-app`. Then log in once, with every "
             "scope the Chief's path needs (the Remote Port's reads included), so no second login is needed, with "
             "the line below." % (pub[:1].upper() + pub[1:])]
    if args.which == "founder":
        notes.append(login_line(schema, "founder", args.profile or "<p>"))
    if block.get("bot_capability"):
        why = (block.get("bot_capability_why") or "").strip().rstrip(".")
        notes.append("Turn Bot on (Features > Bot)%s." % (": %s" % why if why else ""))
    if block.get("events"):
        notes.append("Events, on a long connection: %s." % ", ".join(block["events"]))
    if block.get("owner_note"):
        notes.append("Say to the owner: %s" % block["owner_note"])
    for line in notes:
        print(line, file=sys.stderr)
    return 0


def verb_login_line(lark, schema, args):
    """Print one login's whole line (the schema's logins); reads nothing from Lark."""
    missing = (args.missing or "").replace(",", " ").split()
    print(login_line(schema, args.which, getattr(args, "line_profile", None) or args.profile or "<p>", missing))
    return 0


def verb_login_check(lark, schema, args):
    """Read this profile's login for its whole list; name each missing scope, why, and its own Next.

    Three causes, told apart: the app has not enabled the scope (read with
    `lark-cli auth scopes`), Lark said it cannot be granted (--not-granted, from
    the --device-code answer), or the login has not been granted it. A broader
    scope the login holds counts (scope_supersets).
    """
    which = args.which
    want = login_scopes(schema, which)
    wider = broader_scopes(schema)
    ask = list(want)
    for name in want:
        ask += [b for b in wider.get(name, []) if b not in ask]
    lacking = set(lark.auth_missing(ask))
    held = [x for x in ask if x not in lacking]
    missing = [x for x in want if x not in held and not any(b in held for b in wider.get(x, []))]
    covered = ["%s (through %s)" % (x, next(b for b in wider.get(x, []) if b in held))
               for x in want if x not in held and x not in missing]
    p = args.profile or "<p>"
    again = _cmd(args, "login-check") if which == "founder" else _cmd(args, "login-check", "--for", for_name(which))
    if not missing:
        print("PASS: the login of profile %s holds %s%s." % (
            p, ", ".join(x for x in want if x in held) + (", " if covered and len(covered) < len(want) else "")
            + ", ".join(covered), " on top of --recommend" if schema["logins"][which].get("recommend") else ""))
        return 0
    whole = login_line(schema, which, p)
    refused = [x for x in (args.not_granted or "").replace(",", " ").split() if x in missing]
    app, why = lark.app_scopes()
    app_lacks = [x for x in missing if app is not None and x not in app and x not in refused]
    login_lacks = [x for x in missing if x not in app_lacks and x not in refused]
    nobody = set(missing) == set(want) and lark.identities()
    if nobody and nobody[0] == "missing" and nobody[1] == "ready" and which == "founder" and app is None \
            and "99991672" in (why or ""):
        # A bot's profile holds the app's own login and no user, by design (the bot's
        # computer never holds anyone's user token). Told apart from a Chief who has not logged in yet by its
        # app: the Chief's own `config init --new` app reads its own scopes, a bot's app (its list and nothing
        # else) cannot, and Lark says 99991672. No login line: logging a user in here is the thing to avoid.
        print("Profile %s: this profile is a bot's: it holds no user login, and none is needed (`lark-cli auth "
              "status`: bot identity ready, user identity missing; its app cannot read its own scopes, as a bot's "
              "app cannot and your own lark-cli app can). To check a person's login, run this with that person's "
              "profile (a joiner's with --for lead)." % p)
        return 0
    print("MISSING: the login of profile %s lacks %s." % (p, ", ".join(missing)))
    if nobody and nobody[0] == "missing":
        print("  No user is logged in on profile %s at all (`lark-cli auth status`: User identity: missing), so "
              "every scope reads missing; the first login below is the whole fix." % p)
    relogin = ("log in again with the login's whole line (a re-login that grants anything new replaces the login's "
               "grants, so it always asks for everything): `%s`, hand over the link, finish with `--device-code`, "
               "and run %s again" % (whole, again))
    if which == "founder":
        enable = ("in the developer console, open your own lark-cli app (the one profile %s was made with) > "
                  "Permissions & Scopes > Batch import, paste what `registry.py scopes --for chief` prints; %s "
                  "(you are the admin); read it back with `registry.py --profile %s scopes --for chief --check-app`; "
                  "then %s" % (p, _publish(schema), p, relogin))
    else:
        enable = ("the Chief enables it on the app they made for you: in the developer console, your app > "
                  "Permissions & Scopes > Batch import, they paste what `registry.py scopes --for lead` prints; %s; "
                  "then %s" % (_publish(schema), relogin))
    if app_lacks:
        print("  The app has not enabled %s, so no login can be granted it (`lark-cli auth scopes` does not list it)."
              % ", ".join(app_lacks))
        print("Next (the app): %s." % enable)
    if refused:
        print("  Lark said %s cannot be granted to this login (the --device-code answer lists it as missing)%s." % (
            ", ".join(refused), "" if app is None or any(x not in app for x in refused) else
            "; the app lists it, so the version that enables it is not published yet, or the company's Lark admin "
            "has restricted it (the answer then says Restricted, and the admin lifts that first)"))
        print("Next (cannot be granted): %s." % enable)
    if login_lacks:
        if app is None:
            print("  Which scopes the app enables could not be read (%s), so this cannot tell whether the app or the "
                  "login lacks %s." % (why, ", ".join(login_lacks)))
            print("Next (the login): %s. If the --device-code answer lists any of them as not granted, run %s with "
                  "--not-granted \"<those scopes>\"." % (relogin, again))
        else:
            print("  The app enables %s; the login has not been granted %s." % (
                ", ".join(login_lacks), "it" if len(login_lacks) == 1 else "them"))
            print("Next (the login): %s. If the --device-code answer then lists any as not granted, run %s with "
                  "--not-granted \"<those scopes>\"." % (relogin, again))
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--profile", help="lark-cli profile (default: the active one)")
    ap.add_argument("--lark-bin", default=None)
    ap.add_argument("--schema", default=SCHEMA_PATH)
    sub = ap.add_subparsers(dest="verb", required=True)
    p = sub.add_parser("create")
    p.add_argument("--company", required=True, help="the company name both Bases are named after")
    p.add_argument("--state", required=True)
    p.add_argument("--plan", help="starter, pro, enterprise or unknown (bootstrap-progress lark_plan:), written to "
                                  "Registry Info's Lark plan; default unknown")
    for name in ("check", "schema-version"):
        sub.add_parser(name).add_argument("--state", required=True)
    p = sub.add_parser("add-registry")
    p.add_argument("kind", choices=["machine", "brain", "staff", "knowledge"])
    p.add_argument("--state", required=True)
    p = sub.add_parser("stamp-source-table")
    p.add_argument("--table-id", required=True)
    p.add_argument("--base-token")
    p.add_argument("--state")
    p = sub.add_parser("register-table")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", required=True)
    p.add_argument("--role", required=True, choices=["Source", "Mirror"])
    p.add_argument("--source-system", help="Mirror only: the software its records are born in")
    p.add_argument("--pipe", help="Mirror only: the Machine Registry name of the Pipe that fills it "
                                  "(leave out until that Pipe is installed)")
    p.add_argument("--data-owner", help="me (default) or an open_id")
    p.add_argument("--approval", action="append",
                   help="one Approval line per flag, repeat the flag for more (a value may also hold several "
                        "lines separated by \n): creates | changes | changes <field>, each with at most one "
                        "' when <formula checkbox column>'. Every line given is kept and read back. "
                        "Leave out to keep what is there; --approval \"\" clears it.")
    p.add_argument("--approver", help="me or an open_id")
    p.add_argument("--backup-approver", help="me or an open_id")
    p.add_argument("--overdue-hours", type=int)
    p.add_argument("--allow-default-name", action="store_true", help=argparse.SUPPRESS)
    p = sub.add_parser("register-machine")
    p.add_argument("--state", required=True)
    p.add_argument("--name", required=True, help="by the naming rule: '<software> pipe', ...")
    p.add_argument("--kind", required=True)
    p.add_argument("--what", required=True, help="one sentence, in the owner's words")
    p.add_argument("--source", help="Pipe: the software; Watcher: the Channel or Intake Table")
    p.add_argument("--route", help="Pipe only: api, auto-export or manual-export")
    p.add_argument("--actions", help="one per line (or separated by \\n): creates <Table> | changes <Table> [(<field>)]")
    p.add_argument("--key-location", help="where its key lives, never the key; not for a Pipe or a Remote Port, "
                                          "whose Key location is written from the schema's pipe_keychain or "
                                          "remote_port_keychain rule")
    p.add_argument("--key-account", required=True, help="whose account the key hangs on")
    p.add_argument("--machine", required=True, help="which computer it runs on")
    p.add_argument("--schedule", help="how often, in the owner's words")
    p.add_argument("--installed", help="YYYY-MM-DD (default today)")
    p.add_argument("--confirmer", help="me or an open_id; required for a Watcher")
    p.add_argument("--backup-confirmer", help="me or an open_id; a company of one leaves it out")
    p.add_argument("--overdue-hours", type=int, help="Watcher only (default %d)" % WATCHER_OVERDUE_HOURS)
    p.add_argument("--chat", help="Gate bot only: the chat ID (oc_...) of the one group it lives in")
    p.add_argument("--app-id", help="the App ID (cli_...) of the machine's own Lark app, never the Secret")
    p.add_argument("--built-by", help="who registers it: me (the default on a new row) or an open_id (ou_...); "
                   "an update keeps the row's Built by unless this is given")
    p.add_argument("--plan", help="Gate bot: starter, pro or enterprise (bootstrap-progress lark_plan:); "
                                  "not given reads as unknown, which installs no record line")
    p = sub.add_parser("key-typed", help="add a person to a machine's Secret seen by, right after they type its Secret")
    p.add_argument("--state", required=True)
    p.add_argument("--machine", required=True, help="the machine's Name in the Machine Registry")
    p.add_argument("--person", required=True, help="me or an open_id (ou_...)")
    p = sub.add_parser("remove-machine")
    p.add_argument("--state", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--on", help="YYYY-MM-DD (default today)")
    p = sub.add_parser("share-to-app")
    p.add_argument("--state", required=True)
    p.add_argument("--app-id", required=True, help="the machine's own App ID (cli_...)")
    p.add_argument("--kind", default="Pipe", choices=["Pipe", "Watcher"],
                   help="Pipe (default): Data Hub edit, registry view. Watcher: registry view, Intake edit, "
                        "never the Data Hub")
    p = sub.add_parser("set-wiki-folders")
    p.add_argument("--state", required=True)
    p.add_argument("--name", required=True, help="the Gate bot's Name")
    p.add_argument("--app-id", required=True)
    p.add_argument("--folder", action="append", required=True, help="'<brain> | <audience> | <node token>', once per folder")
    p = sub.add_parser("add-intake")
    p.add_argument("--state", required=True)
    p = sub.add_parser("stamp-watcher-table")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", required=True)
    p = sub.add_parser("stamp-intake-table")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", required=True)
    p = sub.add_parser("stamp-mirror-table")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", required=True)
    p = sub.add_parser("set-row-count")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", required=True)
    p.add_argument("--count", required=True, type=int)
    p = sub.add_parser("remove-default-table")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", help="when Lark's default table is not named 'Table'")
    p = sub.add_parser("close-sharing", aliases=["close-link-share"])
    p.add_argument("--token", required=True)
    sub.add_parser("refresh-descriptions").add_argument("--state", required=True)
    p = sub.add_parser("built-state")
    p.add_argument("--state", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("tables")
    p.add_argument("--state", required=True)
    p.add_argument("--plan", help="starter, pro or enterprise (bootstrap-progress lark_plan:)")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("time-zone")
    p.add_argument("--state", required=True)
    p.add_argument("--set", help="IANA zone, e.g. Asia/Kuala_Lumpur; omit to only read")
    p = sub.add_parser("plan", help="read, or with --set write, the company's Lark plan in Registry Info")
    p.add_argument("--state", required=True)
    p.add_argument("--set", help="starter, pro, enterprise or unknown (bootstrap-progress lark_plan:)")
    p = sub.add_parser("staff-may-read", help="the Chief ticks, or clears, one Mirror's 'Staff may read'")
    p.add_argument("--state", required=True, help="the Chief's registry state (never a joiner's)")
    p.add_argument("--table", required=True, help="the Mirror's name in the Table Registry")
    onoff = p.add_mutually_exclusive_group(required=True)
    onoff.add_argument("--on", action="store_true", help="Staff may read it (read-only, every row)")
    onoff.add_argument("--off", action="store_true", help="Staff have no access to it")
    p = sub.add_parser("sharing-sweep", help="the Chief's weekly link sharing sweep")
    p.add_argument("--state", help="the Chief's registry state; none or no Operations Base: skipped in one line")
    p.add_argument("--close", action="store_true", help="close each open one and read it back (only on the owner's yes)")
    p = sub.add_parser("scopes", help="print one app's exact scope list as the developer console's batch import")
    p.add_argument("--for", dest="which", required=True,
                   choices=sorted(for_name(k) for k in SCOPE_LISTS))
    p.add_argument("--check", metavar="EXPORT_JSON", help="compare the app's Export (a file) with the list")
    p.add_argument("--check-app", action="store_true",
                   help="chief or lead: read this --profile's own app with `lark-cli auth scopes` and compare")
    p = sub.add_parser("login-check", help="read this profile's login for its whole list; name each missing scope and why")
    p.add_argument("--for", dest="which", default="chief", choices=["chief", "lead"])
    p.add_argument("--not-granted", help="the scopes the --device-code answer listed as not granted")
    p = sub.add_parser("login-line", help="print one login's whole line (the registry schema's logins)")
    p.add_argument("--for", dest="which", required=True,
                   choices=["chief", "lead", "remote_port", "gate_person", "watcher_confirmer"])
    p.add_argument("--missing", help="other scopes found missing, appended after the login's own list")
    p.add_argument("--profile", dest="line_profile", help="the profile the line names (or give --profile before the verb)")
    args = ap.parse_args(argv)
    args._argv = list(argv) if argv is not None else sys.argv[1:]
    if args.verb == "scopes":
        args.which = SCOPES_FOR.get(args.which, args.which)
    elif args.verb in ("login-check", "login-line"):
        args.which = LOGINS_FOR.get(args.which, args.which)

    schema = load_schema(args.schema)
    lark = Lark(args.profile, args.lark_bin)
    verbs = {"create": verb_create, "check": verb_check, "schema-version": verb_schema_version,
             "add-registry": verb_add_registry, "stamp-source-table": verb_stamp,
             "close-sharing": verb_close, "close-link-share": verb_close,
             "refresh-descriptions": verb_refresh_descriptions,
             "built-state": verb_built_state, "register-table": verb_register_table,
             "remove-default-table": verb_remove_default_table, "tables": verb_tables,
             "time-zone": verb_time_zone, "set-row-count": verb_set_row_count,
             "register-machine": verb_register_machine, "remove-machine": verb_remove_machine,
             "key-typed": verb_key_typed,
             "share-to-app": verb_share_to_app, "stamp-mirror-table": verb_stamp_mirror,
             "add-intake": verb_add_intake, "stamp-watcher-table": verb_stamp_watcher,
             "stamp-intake-table": verb_stamp_intake, "set-wiki-folders": verb_set_wiki_folders,
             "scopes": verb_scopes, "login-check": verb_login_check, "login-line": verb_login_line,
             "plan": verb_plan, "sharing-sweep": verb_sharing_sweep, "staff-may-read": verb_staff_may_read}
    try:
        return verbs[args.verb](lark, schema, args)
    except LarkError as exc:
        print("STOPPED: %s" % exc)
        if exc.kind in ("scope", "invalid", "denied"):
            print("Next: %s" % lark_next(exc, _again(argv), args.profile))
        else:
            print("Next: %s" % next_step(args, argv, exc))
        return 3
    except Refused as exc:
        print("REFUSED: %s" % exc)
        return 2
    except Mismatch as exc:
        print("FAIL: %s" % exc)
        print("Next: %s" % readback_next(_again(argv)))
        return 1


def _again(argv):
    return "`python3 registry.py %s`" % " ".join(shlex.quote(a) for a in (argv or sys.argv[1:]))


def readback_next(again):
    """The Next line after a read-back FAIL: one more run, then the owner."""
    return ("the FAIL line above says what Lark holds instead of what was written. Run %s once more: a write "
            "that had not settled passes then. If the same line comes back, it will not settle by itself: read "
            "that line to the owner and fix the cell it names in Lark." % again)


def next_step(args, argv, exc=None):
    """The command to run after a stop, in plain words."""
    if args.verb == "create":
        state = read_state(args.state) if os.path.exists(args.state) else None
        if state is not None and not build_missing(state):
            return ("the build itself finished; only the read-back stopped. Run %s once Lark "
                    "answers." % _cmd(args, "check", "--state", shlex.quote(args.state)))
        text = ("run %s again once Lark answers: it first closes sharing on every Base already "
                "made, then finishes the build." % finish_cmd(args, state or {}))
        # The state file is written before the first Base is asked for, so
        # with a state file and a Base missing from it, that Base's create may
        # have reached Lark even though its answer never came back.
        if state is not None:
            nxt = next((k for k in ("registry_base", "data_hub_base") if k not in state), None)
            if nxt:
                suffix = {"registry_base": "Registry", "data_hub_base": "Data Hub"}[nxt]
                text += (" If Lark already shows a Base named '%s %s' that this state file does "
                         "not list, Lark made it before the connection dropped: close it with %s, "
                         "because create will make a new one." % (
                             state.get("company"), suffix,
                             _cmd(args, "close-sharing", "--token", "<its token>")))
        return text
    again = _again(argv)
    if exc is not None and getattr(exc, "kind", "transient") != "transient":
        return lark_next(exc, again, args.profile)
    if args.verb in ("close-sharing", "close-link-share"):
        return ("run %s again once Lark answers; if it still reads open, set the Base's sharing "
                "by hand in Lark (Share, then Settings) and run it once more to read it back." % again)
    return "run %s again once Lark answers: it is safe to repeat." % again


if __name__ == "__main__":
    sys.exit(main())
