#!/usr/bin/env python3
"""org.py: the company layer's registry verbs (organization mode), from registry-schema.json.

registry.py builds and checks the registry Base and the Data Hub; this file
adds what a company with a second person needs, so registry.py stays thin:
the fourth Base (Operations: Requests and Machine Health), the Staff
Roster's rows, the Data Hub's staff roles, the
Gate bot's stamp, sharing the registry and Operations to a Gate bot, the
Support bot or the Auditor, a leaver's Brain Registry row and its caretaker,
the join ticket, and Requests for a person's own Session.
Every verb runs lark-cli as the person whose Session runs it
(`--as user`), reads every write back, and never trusts `ok:true`.

VERBS
  add-operations      Make the Operations Base, close and read back its
                      sharing, build Requests and Machine Health, read back.
  share-to-app        Give a Gate bot, the Support bot or the Auditor its
                      Bases: registry view and Operations edit; the Auditor
                      also the Data Hub, view only. Never the Data Hub to a
                      Gate bot or the Support bot (they act as the person).
                      A company computer's Heartbeat: Operations edit only.
                      The Backup: registry view, Operations view (to read
                      Requests and Sharing Sweeps) and Data Hub full access
                      (to download under the download lock); its app holds
                      read scopes only, so it writes nowhere. An app already holding
                      more than its kind's perm on a Base is refused, never
                      lowered (view < edit < full_access).
  unshare-app         Take a machine's app (any kind share-to-app takes)
                      off the Bases share-to-app gave it, and off each
                      wiki folder its row's Wiki folders cell or a
                      --wiki-folder names, then read every one back.
  stamp-gate-table    Give a Source table a Gate bot adds rows to its two
                      columns (Source Ref, Void).
  people-add          Add (or update) one person on the Staff Roster: name,
                      Lark account, union_id read from Lark, Role, Super Admin.
  people-remove       Mark one person Left on the Staff Roster; the row stays.
  staff-roles         Derive the Data Hub's Staff, Manager and Approver roles
                      from the Table Registry and print them; with --apply, put
                      them on the Data Hub's advanced permissions (made once,
                      updated after) and read them back.
  brain-add           Write (or update) one Brain Registry row.
  groups              Keep the management group's and the help group's chat
                      IDs in the state file.
  share-subtree       Share one brain's wiki subtree root, can view, the root
                      and every page under it, with the management group
                      and read it back. Never edit.
  share-to-lead       The Chief's shares for one Lead joining, each read back:
                      registry view, Operations edit, their subtree root closed
                      to link sharing, edit for them alone, view for the
                      management group (and the Auditor). Never the Data Hub.
  mark-left           Mark a Lead's Brain Registry row Left, with a caretaker
                      and a date by which a successor is named.
  caretaker           Change a leaver's caretaker or that date.
  issue-ticket        Write a join ticket for one Lead.
  read-ticket         Read a join ticket with the Lead's own profile: join,
                      stop when refused, stop when not found; never create.
  requests            The open Requests, for a Session's start.
  request-raise       File one Request from a person's own Session.
  request-close       Close one Request: Done or Declined, with an Outcome.

    python3 org.py --profile <p> add-operations --state <path>/registry-state.json

Exit codes: 0 done and read back · 1 a read-back did not match · 2 usage or
state problem · 3 lark-cli refused · 5 not connected (requests only: no
Operations Base on this machine, nothing to say).
"""
import argparse
import datetime
import time
import json
import os
import re
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import registry as reg  # noqa: E402  (the one plumbing both scripts share)

from registry import (LarkError, Mismatch, Refused, read_state, write_state, guard, report,  # noqa: E402
                      _cell_text, _people, _ids, _person, _same_name, _find_key, _items, _field_entry,
                      _table_entry, find_table, field_payloads, compare_fields, close_and_read_back,
                      HubColumns, read_approval, MACHINE_DATE, _date10, CHAT_ID, UNION_ID, APP_ID, role_name)

EXIT_NOT_CONNECTED = 5
SESSION_KINDS = ("Knowledge CR", "System problem", "Re-home", "New table", "New machine", "Approval change")
SYSTEM_TYPES = {"created_by", "updated_by", "createduser", "created_user", "modifieduser", "modified_user",
                "updateduser", "created_time", "modified_time", "createdtime", "modifiedtime", "auto_number",
                "autonumber", "formula", "lookup"}


class OrgLark(reg.Lark):
    """registry.Lark plus the few calls the company layer adds."""

    def user(self, open_id):
        """{open_id, union_id, name} of one person, read from Lark (contact v3)."""
        data = self.api("GET", "/open-apis/contact/v3/users/%s" % open_id, params={"user_id_type": "open_id"})
        return {"open_id": _find_key(data, "open_id") or open_id, "union_id": _find_key(data, "union_id"),
                "name": _find_key(data, "name")}

    def whoami_full(self):
        data = self.api("GET", "/open-apis/authen/v1/user_info")
        return {k: _find_key(data, k) for k in ("tenant_key", "name", "open_id", "union_id")}

    def is_advanced(self, token):
        data = self.run(["base", "+base-get", "--base-token", token])
        return _find_key(data, "is_advanced") is True

    def advperm_enable(self, token):
        # lark-cli 1.0.97's +advperm-enable takes no --yes (Risk: write, not high-risk): passing it is
        # refused as an unknown flag before anything reaches Lark.
        return self.run(["base", "+advperm-enable", "--base-token", token])

    def role_list(self, token):
        """-> [{role_id, role_name, role_type}], Lark's own Reader and Editor included.

        lark-cli 1.0.97 answers with data.data a JSON string whose base_roles is a list
        of JSON strings (seen on a real Pro tenant)."""
        data = _role_reply(self.run(["base", "+role-list", "--base-token", token]), "+role-list")
        raw = data.get("base_roles") if isinstance(data, dict) else None
        if raw is None:
            raw = _items(data, "roles")
        roles = []
        for item in raw or []:
            if isinstance(item, str):
                try:
                    item = json.loads(item)
                except ValueError:
                    raise LarkError("lark-cli base +role-list answered a role that is not JSON: %r" % item[:120])
            if isinstance(item, dict):
                roles.append(item)
        return roles

    def role_get(self, token, role_id):
        """-> the role's whole config (table_rule_map, base_rule_map); data.data a JSON string, as +role-list."""
        data = _role_reply(self.run(["base", "+role-get", "--base-token", token, "--role-id", role_id]), "+role-get")
        if not isinstance(data, dict):
            return {}
        return data["role"] if isinstance(data.get("role"), dict) else data

    def role_create(self, token, body):
        return self.run(["base", "+role-create", "--base-token", token, "--json", json.dumps(body, ensure_ascii=False)])

    def role_update(self, token, role_id, body):
        return self.run(["base", "+role-update", "--base-token", token, "--role-id", role_id,
                         "--json", json.dumps(body, ensure_ascii=False), "--yes"])

    def wiki_member_add(self, node, member_type, member_id, perm):
        """Share one wiki node (and the pages under it, perm_type container)."""
        return self.run(["drive", "+member-add", "--token", node, "--type", "wiki", "--member-type", member_type,
                         "--member-id", member_id, "--perm", perm, "--perm-type", "container", "--yes"])

    def user_by_union(self, union_id):
        """{open_id, union_id, name} of one person found by union_id; the open_id
        is the one this profile's own app sees (open_ids differ per app)."""
        data = self.api("GET", "/open-apis/contact/v3/users/%s" % union_id, params={"user_id_type": "union_id"})
        return {"open_id": _find_key(data, "open_id"), "union_id": _find_key(data, "union_id") or union_id,
                "name": _find_key(data, "name")}

    def base_person_add(self, token, open_id, perm):
        return self.run(["drive", "+member-add", "--token", token, "--type", "bitable", "--member-type", "openid",
                         "--member-id", open_id, "--perm", perm, "--yes"])

    def wiki_close_link(self, node):
        return self.run(["drive", "permission.public", "patch", "--token", node, "--type", "wiki",
                         "--data", json.dumps({"link_share_entity": "closed"}), "--yes"])

    def wiki_link_sharing(self, node):
        return _find_key(self.run(["drive", "+permission-get-setting", "--token", node, "--type", "wiki"]),
                         "link_share_entity")

    def wiki_members(self, node):
        """-> [{member_id, member_type, perm, perm_type}] on one wiki node."""
        return _items(self.run(["drive", "+member-list", "--token", node, "--type", "wiki"]), "items")


def _role_reply(data, verb):
    """The body of a role verb's answer: lark-cli 1.0.97 wraps it as data.data, a JSON string."""
    while isinstance(data, dict) and isinstance(data.get("data"), str):
        try:
            data = json.loads(data["data"])
        except ValueError:
            raise LarkError("lark-cli base %s answered data.data that is not JSON: %r" % (verb, data["data"][:120]))
    return data


def _cmd(args, verb, *extra):
    parts = ["python3 org.py"]
    if args.profile:
        parts.append("--profile %s" % shlex.quote(args.profile))
    return "`%s`" % " ".join(parts + [verb] + list(extra))


def _reg_cmd(args, verb, *extra):
    return reg._cmd(args, verb, *extra)


def _now():
    """Now, as a date-and-time cell is written: epoch milliseconds.

    Local wall-clock text ("YYYY-MM-DD 23:19:48") is read by Lark in the Base's
    own time zone, so it lands hours off wherever the two differ (a
    Request raised 23:19 in Malaysia read 23:19 UTC). An instant has
    no zone to get wrong.
    """
    return int(time.time() * 1000)


def _time_text(val):
    """A date-and-time cell as 'YYYY-MM-DD HH:MM' on this computer's clock, whether Lark returns epoch
    milliseconds or ISO text with an offset."""
    if isinstance(val, list):
        val = val[0] if val else None
    text = val if isinstance(val, (int, float)) and not isinstance(val, bool) else (_cell_text(val) or "")
    if isinstance(text, str) and re.match(r"^\d{12,}$", text.strip()):
        text = int(text.strip())
    if isinstance(text, (int, float)):
        return datetime.datetime.fromtimestamp(text / 1000).strftime("%Y-%m-%d %H:%M")
    try:
        when = datetime.datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
        if when.tzinfo is not None:
            when = when.astimezone()
        return when.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return text[:16]


def _instant_ms(val):
    """A date-and-time cell as epoch milliseconds, whether Lark answers a number or ISO text with an offset;
    None when it carries no instant (empty, or text without a zone, which names no instant)."""
    if isinstance(val, list):
        val = val[0] if val else None
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        return int(val)
    text = (_cell_text(val) or "").strip()
    if re.match(r"^\d{12,}$", text):
        return int(text)
    try:
        when = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if when.tzinfo is None:
        return None
    return int(round(when.timestamp() * 1000))


def _today():
    return datetime.date.today().isoformat()


def _sel(val):
    return _cell_text(val[0] if isinstance(val, list) and val else val)


def _load(args):
    """The finished registry state, or None after printing why not."""
    state = read_state(args.state)
    msg = guard(args, state)
    if msg:
        print(msg)
        return None
    return state


def _need_ops(args, state):
    if (state.get("operations_base") or {}).get("token"):
        return False
    print("REFUSED: there is no Operations Base yet. It is made when the company goes organization.")
    print("Next: %s, then run this again." % _cmd(args, "add-operations", "--state", shlex.quote(args.state)))
    return True


def _need_registry(args, state, kind):
    if kind in state.get("tables", {}):
        return False
    words = {"staff": "Staff Roster", "brain": "Brain Registry", "machine": "Machine Registry"}[kind]
    print("REFUSED: there is no %s yet." % words)
    print("Next: %s, then run this again." % _reg_cmd(args, "add-registry", kind, "--state", shlex.quote(args.state)))
    return True


# [Operations: the fourth Base]

def ops_specs(schema):
    return {k: v for k, v in schema["operations_tables"].items() if isinstance(v, dict) and "fields" in v}


def verb_add_operations(lark, schema, args):
    """Make the Operations Base and its two tables, or finish a run a failure
    stopped: its sharing is closed and read back the moment it exists, every
    table is looked for by name before it is made, and a table of the right
    name with other columns is refused, never rebuilt."""
    state = _load(args)
    if state is None:
        return 2
    specs = ops_specs(schema)
    name = "%s %s" % (state.get("company") or "Company", schema["bases"]["operations"]["name_suffix"])
    first = specs["requests"]
    if not (state.get("operations_base") or {}).get("token"):
        if state.get("operations_requested"):
            print("NOTE: an earlier add-operations asked Lark for '%s' and never heard back. If Lark already shows "
                  "a Base of that name that this state file does not list, Lark made it before the connection "
                  "dropped: close it with %s, because this run makes a new one." % (
                      name, _reg_cmd(args, "close-sharing", "--token", "<its token>")))
        state["operations_requested"] = _today()
        write_state(args.state, state)
        print("1. Operations Base '%s' with %s" % (name, first["table_name"]))
        data = lark.base_create(name, first["table_name"], field_payloads(first))
        token = _find_key(data, "base_token") or _find_key(data, "app_token")
        if not token:
            raise LarkError("base-create returned no base token: %s" % json.dumps(data)[:300])
        state["operations_base"] = {"token": token, "name": name, "url": _find_key(data, "url")}
        state.pop("operations_requested", None)
        write_state(args.state, state)
        print("2. its sharing, closed and read back")
        close_and_read_back(lark, schema, token, name)
        lark.english_view(token, first["table_name"])
    else:
        print("The Operations Base '%s' already exists (%s); closing its sharing again and reading it back" % (
            state["operations_base"]["name"], state["operations_base"]["token"]))
        close_and_read_back(lark, schema, state["operations_base"]["token"], state["operations_base"]["name"])
    ops = state["operations_base"]["token"]
    state.setdefault("operations_tables", {})
    print("3. %s" % ", ".join(s["table_name"] for s in specs.values()))
    for key, spec in sorted(specs.items(), key=lambda kv: kv[0] != "requests"):
        live = lark.table_list(ops)
        t = find_table(live, table_id=state["operations_tables"].get(key)) or find_table(live, name=spec["table_name"])
        if t and key not in state["operations_tables"]:
            problems = compare_fields(spec, lark.field_list(ops, t["id"]), spec["table_name"])
            if [p for p in problems if "description" not in p]:
                print("REFUSED: a table named '%s' is already in the Operations Base, not in the state file, and "
                      "its columns differ from registry-schema.json (%s). Look at it in Lark before anything is "
                      "created." % (spec["table_name"], "; ".join(problems)))
                return 2
        if not t:
            lark.table_create(ops, spec["table_name"], field_payloads(spec))
            t = find_table(lark.table_list(ops), name=spec["table_name"])
            if not t:
                raise Mismatch("%s not found after create" % spec["table_name"])
        state["operations_tables"][key] = t["id"]
        write_state(args.state, state)
    print("4. read everything back")
    problems = reg.sharing_problems(lark, schema, ops, state["operations_base"]["name"])
    names = {t["name"] for t in map(_table_entry, lark.table_list(ops))}
    hub_names = {t["name"] for t in map(_table_entry, lark.table_list(state["data_hub_base"]["token"]))}
    problems += reg.operations_problems(lark, schema, state, names, hub_names)
    report(problems)
    if not problems:
        print("The Operations Base is made and closed. Machines are given it with %s; a person's Session writes it "
              "only through this script." % _cmd(args, "share-to-app", "--state", shlex.quote(args.state),
                                                  "--app-id", "cli_...", "--kind", "'Gate bot'"))
    return 0 if not problems else 1


# [sharing a company machine's own app]

# (state key, perm). A Gate bot and the Support bot never get the Data Hub: a
# Gate bot reads and writes there as the person talking to it; the Support
# bot writes no record. The Auditor reads it, never edits it.
# A company computer's heartbeat writes its own Machine Health row and nothing
# else, so it gets the Operations Base alone. The backup reads the
# Table Registry and exports the Data Hub's tables with their attachments
# (backup.py: `base +record-list` and `+record-download-attachment` only), and
# Operations' Requests and Sharing Sweeps, which are born nowhere else (view:
# it reads them, never Machine Health), and writes no Lark row. On the Data Hub it gets full
# access: the Data Hub lets only full access download
# (its download lock), and a view share's attachment download is refused with HTTP 403
# (seen on a real tenant). It still cannot write: its app holds only the five read scopes of
# backup_scopes. backup.py asks Lark for its own scope list each night and
# refuses with any extra; an unanswered check is recorded as not checked and
# alarmed. The registry stays view.
SHARE = {"Gate bot": (("registry_base", "view"), ("operations_base", "edit")),
         "Support bot": (("registry_base", "view"), ("operations_base", "edit")),
         "Auditor": (("registry_base", "view"), ("operations_base", "edit"), ("data_hub_base", "view")),
         "Heartbeat": (("operations_base", "edit"),),
         "Backup": (("registry_base", "view"), ("operations_base", "view"), ("data_hub_base", "full_access"))}
NEVER = {"Gate bot": ("data_hub_base", "intake_base"), "Support bot": ("data_hub_base", "intake_base"),
         "Auditor": ("intake_base",),
         "Heartbeat": ("registry_base", "data_hub_base", "intake_base"),
         "Backup": ("intake_base",)}
WHY_NEVER = {
    "Gate bot": "never holds the Data Hub: it reads and writes there as the person talking to it",
    "Support bot": "never holds the Data Hub: it writes no record",
    "Auditor": "reads the Data Hub and never edits it",
    "Heartbeat": "holds the Operations Base alone: it writes its own Machine Health row and nothing else",
    "Backup": "holds view on the registry and on Operations (to read Requests and Sharing Sweeps) and full access "
              "on the Data Hub alone: full access so it can download attachments under the Data Hub's download "
              "lock; it cannot write anywhere, because its app holds only the five read scopes of "
              "backup_scopes; the backup asks Lark for its own scope list each night and refuses with any extra, "
              "and an unanswered check is recorded as not checked and alarmed"}


def verb_share_to_app(lark, schema, args):
    state = _load(args)
    if state is None:
        return 2
    if not APP_ID.match(args.app_id or ""):
        print("REFUSED: --app-id is the App ID (cli_...), never the App Secret.")
        return 2
    plan = SHARE[args.kind]
    if args.kind == "Backup" and not (state.get("operations_base") or {}).get("token"):
        # Before the company goes organization there is no Operations Base, so nothing there to read yet;
        # run this again after add-operations and the view share is added.
        plan = tuple(p for p in plan if p[0] != "operations_base")
    if any(key == "operations_base" for key, _perm in plan) and _need_ops(args, state):
        return 2
    wrong = []
    for key in NEVER[args.kind]:
        if key in state:
            got = [m.get("perm") for m in lark.member_list(state[key]["token"]) if m.get("member_id") == args.app_id]
            if got:
                wrong.append("'%s' is shared to %s as %s" % (state[key]["name"], args.app_id, got[0]))
    # More than the plan on any Base is refused, never shrunk: Lark's +member-add only raises a share
    # (seen on a real tenant), so view < edit < full_access.
    wrong += reg.wider_than_plan(lark, state, plan, args.app_id)
    if wrong:
        return reg.refuse_wider(wrong, args.app_id, "A %s's app" % args.kind, WHY_NEVER[args.kind])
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
    for key in NEVER[args.kind]:
        if key in state:
            got = [m.get("perm") for m in lark.member_list(state[key]["token"]) if m.get("member_id") == args.app_id]
            if got:
                problems.append("'%s' reads %s for %s, should be nothing" % (state[key]["name"], got, args.app_id))
    report(problems)
    if not problems:
        full = [state[k]["name"] for k, p in plan if p == "full_access"]
        print("The %s app %s: %s; %s." % (args.kind, args.app_id, ", ".join(
            "%s %s" % (state[k]["name"], p) for k, p in plan),
            "full access on %s only, so it can download under the download lock; its app holds read "
            "scopes only, so it cannot write" % " and ".join(full) if full else "never full access"))
    return 0 if not problems else 1


def verb_unshare_app(lark, schema, args):
    """Take a machine's app off the Bases share-to-app gave it, and off every wiki folder in its row; read back."""
    state = _load(args)
    if state is None:
        return 2
    if not APP_ID.match(args.app_id or ""):
        print("REFUSED: --app-id is the App ID (cli_...), never the App Secret.")
        return 2
    targets = [(state[key]["token"], state[key]["name"], "bitable") for key, _perm in SHARE.get(args.kind, ()) if key in state]
    targets += [(state[key]["token"], state[key]["name"], "bitable") for key in NEVER.get(args.kind, ()) if key in state]
    # The folders its Machine Registry row names, plus any --wiki-folder given: a folder dropped
    # from the cell by an earlier set-wiki-folders is still shared, and only a flag names it.
    lines = list(args.wiki_folder or [])
    if "machine" in state.get("tables", {}):
        for r in lark.record_list(state["registry_base"]["token"], state["tables"]["machine"]):
            if (_cell_text(r.get("App ID")) or "").strip() == args.app_id:
                lines += [x for x in (_cell_text(r.get("Wiki folders")) or "").splitlines() if x.strip()]
    nodes = []
    for line in lines:
        node = line.split("|")[-1].strip()
        if node and node not in nodes:
            nodes.append(node)
            targets.append((node, "wiki folder %s" % node, "wiki"))
    for token, label, kind in targets:
        if [m for m in lark.member_list(token, kind=kind) if m.get("member_id") == args.app_id]:
            lark.member_remove(token, args.app_id, kind=kind)
            print("'%s': the app %s taken off" % (label, args.app_id))
    left = [label for token, label, kind in targets if [m for m in lark.member_list(token, kind=kind) if m.get("member_id") == args.app_id]]
    if left:
        print("FAILED: the app still holds %s." % ", ".join(left))
        print("Next: in Lark, open each, Share, remove the app; then run this again.")
        return 3
    print("UNSHARED: %s holds nothing this registry gave it." % args.app_id)
    return 0


def _auditor_app(lark, state):
    """The live Auditor row's App ID, or None (the Machine Registry's App ID column)."""
    if "machine" not in state.get("tables", {}):
        return None
    ids = [(_cell_text(r.get("App ID")) or "").strip() for r in lark.record_list(state["registry_base"]["token"], state["tables"]["machine"])
           if _sel(r.get("Kind")) == "Auditor" and not _cell_text(r.get("Removed on"))]
    return ids[0] if len(ids) == 1 and APP_ID.match(ids[0]) else None


def verb_stamp_gate(lark, schema, args):
    """A Source table a Gate bot adds rows to gets Source Ref and Void."""
    state = _load(args)
    if state is None:
        return 2
    hub = state["data_hub_base"]["token"]
    t = next((x for x in reg._hub_tables(lark, hub) if x["id"] == args.table_id), None)
    if not t:
        print("REFUSED: %s is not a table in the Data Hub (%s)." % (args.table_id, hub))
        return 2
    row = next((r for r in lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
                if _cell_text(r.get("Table ID")) == t["id"]), None)
    if _sel(row.get("Role") if row else None) != "Source":
        print("REFUSED: '%s' is %s. A Gate bot adds rows to Source tables only, so only a Source takes its "
              "columns." % (t["name"], "a %s table" % _sel(row.get("Role")) if row else "not in the Table Registry"))
        return 2
    code = reg._stamp_verb(lark, hub, t, [f["lark"] for f in schema["gate_source_stamp"]["fields"]],
                           "the Gate bot's two columns")
    if code == 0:
        # The roles made at go-organization Step O9 predate these columns, so Staff holds no permission on
        # them (the receipt the bot writes, the undo) until the roles are derived again and applied.
        try:
            plan = reg.info_plan(reg.read_info_row(lark, state))
        except (LarkError, Mismatch, KeyError):
            plan = "unknown"
        print("Next: derive the Data Hub's roles again, so they cover these two columns (Staff fills Source Ref "
              "when adding a row and may mark its own row Void): %s, read it to the owner, and on his yes %s.%s" % (
                  _cmd(args, "staff-roles", "--state", shlex.quote(args.state), "--out", "<a file beside the state>"),
                  _cmd(args, "staff-roles", "--state", shlex.quote(args.state), "--apply"),
                  "" if plan in ("pro", "enterprise") else " On the free plan there are no roles yet: Step O9 "
                  "derives them with these columns the day the plan is Pro."))
    return code


# [Staff Roster]

def _roster(lark, state):
    return lark.record_list(state["registry_base"]["token"], state["tables"]["staff"])


def _union_of(lark, who):
    """(open_id, union_id, name) of 'me' or an open_id, read from Lark."""
    pid = _person(lark, who)
    if not pid:
        raise Refused("--person is 'me' or an open_id (ou_...)")
    u = lark.user(pid)
    if not UNION_ID.match(u.get("union_id") or ""):
        raise LarkError("Lark gave no union_id for %s; nothing was written" % pid)
    return pid, u["union_id"], u.get("name") or ""


def _write_row(lark, base, table, values, record_id, match):
    """Upsert one row and read it back by match(row); -> (row, problems)."""
    lark.record_upsert(base, table, values, record_id)
    back = [r for r in lark.record_list(base, table) if match(r)]
    if len(back) != 1:
        raise Mismatch("after the write the table holds %d rows for it" % len(back))
    row, problems = back[0], []
    for key, want in values.items():
        got = row.get(key)
        if isinstance(want, bool):
            ok = (got is True) == want
        elif isinstance(want, list) and want and isinstance(want[0], dict):
            ok = _ids(got) == [w["id"] for w in want]
        elif isinstance(want, list):
            ok = _sel(got) == want[0]
        elif isinstance(want, str) and re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$", want):
            ok = _date10(got) == want[:10]
        elif isinstance(want, int) and want >= 10 ** 11:
            # An instant written as epoch ms (_now) reads back as Lark's ISO text with an offset
            # ('YYYY-MM-DDT14:41:31.163+08:00', seen on a real Pro tenant): compare instants.
            ms = _instant_ms(got)
            ok = ms is not None and abs(ms - want) < 1000
        else:
            ok = (_cell_text(got) or "").strip() == str(want).strip()
        if not ok:
            problems.append("column '%s' reads %r, wrote %r" % (key, got, want))
    return row, problems


def verb_people_add(lark, schema, args):
    state = _load(args)
    if state is None or _need_registry(args, state, "staff"):
        return 2
    roles = [o["name"] for o in {f["name"]: f["lark"] for f in schema["registries"]["staff"]["fields"]}["Role"]["options"]]
    if args.role not in roles:
        print("REFUSED: --role is one of %s." % ", ".join(roles))
        return 2
    name = " ".join((args.name or "").split())
    if not name:
        print("REFUSED: --name is empty.")
        return 2
    pid, uid, lark_name = _union_of(lark, args.person)
    base, table = state["registry_base"]["token"], state["tables"]["staff"]
    rows = _roster(lark, state)
    same = [r for r in rows if (_cell_text(r.get("Union ID")) or "").strip() == uid]
    if len(same) > 1:
        raise Mismatch("the Staff Roster holds %d rows for %s; one person, one row. Fix it in Lark first." % (len(same), uid))
    founders = [r for r in rows if role_name(_sel(r.get("Role"))) == "Chief" and _sel(r.get("Status")) != "Left"
                and r not in same]
    if args.role == "Chief" and founders:
        print("REFUSED, nothing was written: '%s' is already the Chief on the Staff Roster. A company has one."
              % (_cell_text(founders[0].get("Name"))))
        return 2
    admins = [r for r in rows if r.get("Super Admin") is True and r not in same and _sel(r.get("Status")) != "Left"]
    values = {"Name": name, "Person": [{"id": pid}], "Union ID": uid, "Role": [args.role], "Status": ["Active"]}
    if not same:
        values["Added on"] = _today() + " 00:00:00"
    tick = args.super_admin or (args.role == "Chief" and not admins)
    if tick:
        values["Super Admin"] = True
    _, problems = _write_row(lark, base, table, values, same[0]["_id"] if same else None,
                             lambda r: (_cell_text(r.get("Union ID")) or "").strip() == uid)
    if tick and args.super_admin:
        for r in admins:  # exactly one Super Admin: the tick moves
            lark.record_upsert(base, table, {"Super Admin": False}, r["_id"])
        left = [r for r in _roster(lark, state) if r.get("Super Admin") is True]
        if [(_cell_text(r.get("Union ID")) or "").strip() for r in left] != [uid]:
            problems.append("Super Admin reads on %s after the move, should be '%s' alone" % (
                [_cell_text(r.get("Name")) for r in left], name))
    report(problems)
    if problems:
        return 1
    def data_role_of(roster_role):
        return next((k for k, v in schema["staff_roles"]["roles"].items() if roster_role in v["roster_roles"]), None)

    data_role = data_role_of(args.role)
    was = role_name(_sel(same[0].get("Role"))) if same else None
    old_role = data_role_of(was) if was and was != args.role else None
    print("'%s' (%s, %s) is on the Staff Roster as %s%s%s." % (
        name, lark_name or pid, uid, args.role, ", Super Admin" if tick else "", ", updated" if same else ""))
    if old_role and old_role != data_role:
        # A person holds one data role. In two, Lark gives what either allows, so the Staff row rule
        # would no longer bound them, and the old membership would stay behind when they leave the new one.
        print("Read back: the Staff Roster row reads Role %s; it read %s before this run, so their Data Hub role "
              "changes from '%s' to %s." % (args.role, was, old_role, "'%s'" % data_role if data_role else "none"))
        steps = ["(1) the role '%s': take %s out" % (old_role, name)]
        if data_role:
            steps.append("(2) the role '%s': add %s" % (data_role, name))
        print("Chief's %s in Lark (lark-cli cannot do it yet): open the Data Hub, Advanced permissions; %s; save. "
              "A person holds one data role: in two, Lark gives what either allows. The proof, by eye: '%s' no longer "
              "lists %s%s." % ("two steps" if data_role else "step", "; ".join(steps), old_role, name,
                              ", and '%s' does" % data_role if data_role else ""))
    elif data_role:
        print("Chief's step in Lark (lark-cli cannot do it yet): open the Data Hub, Advanced permissions, the role "
              "'%s', and add %s. Until then Lark gives them nothing in the Data Hub, so a Gate bot can do nothing "
              "for them. One data role per person." % (data_role, name))
    if args.role == "Lead":
        print("A Lead also needs a Brain Registry row and a join ticket: %s." % _cmd(
            args, "issue-ticket", "--state", shlex.quote(args.state), "--brain", "<name>", "--out", "<file>"))
    return 0


def verb_people_remove(lark, schema, args):
    state = _load(args)
    if state is None or _need_registry(args, state, "staff"):
        return 2
    on = args.on or _today()
    if not MACHINE_DATE.match(on):
        print("REFUSED: --on is YYYY-MM-DD")
        return 2
    rows = _roster(lark, state)
    if args.person:
        _, uid, _ = _union_of(lark, args.person)
        same = [r for r in rows if (_cell_text(r.get("Union ID")) or "").strip() == uid]
    else:
        same = [r for r in rows if _same_name(_cell_text(r.get("Name")), args.name or "")]
    if len(same) != 1:
        print("REFUSED: the Staff Roster has %d rows for that person; exactly one is needed." % len(same))
        print("Next: check the name in Lark's Staff Roster, or give --person <ou_...>.")
        return 2
    row = same[0]
    who = _cell_text(row.get("Name"))
    if _sel(row.get("Status")) == "Left":
        print("'%s' was already marked Left on %s; nothing changed." % (who, _date10(row.get("Left on"))))
        return 0
    if role_name(_sel(row.get("Role"))) == "Chief":
        print("REFUSED: '%s' is the Chief; the Chief is never removed from the roster." % who)
        return 2
    if row.get("Super Admin") is True:
        print("REFUSED: '%s' is the Super Admin. Name another first (the Chief by default)." % who)
        print("Next: %s, then run this again." % _cmd(args, "people-add", "--state", shlex.quote(args.state), "--person",
                                                      "me", "--name", "<Chief>", "--role", "Chief", "--super-admin"))
        return 2
    uid = (_cell_text(row.get("Union ID")) or "").strip()
    before = dict(row)
    _, problems = _write_row(lark, state["registry_base"]["token"], state["tables"]["staff"],
                             {"Status": ["Left"], "Left on": on + " 00:00:00"}, row["_id"],
                             lambda r: r["_id"] == row["_id"])
    after = next(r for r in _roster(lark, state) if r["_id"] == row["_id"])
    moved = [k for k in set(before) | set(after) if k not in ("_id", "Status", "Left on")
             and json.dumps(before.get(k), sort_keys=True) != json.dumps(after.get(k), sort_keys=True)]
    if moved:
        problems.append("columns other than Status and Left on moved: %s" % ", ".join(sorted(moved)))
    report(problems)
    if problems:
        return 1
    print("'%s' (%s) is marked Left on %s; no Gate bot answers them from now. The row stays." % (who, uid, on))
    print("What else leaving means: remove them from every Lark group a Gate bot lives in; on the company "
          "computer, delete their stored Base login; reassign the Owner of their rows; take them out of the Data "
          "Hub role. A Lead also: %s." % _cmd(args, "mark-left", "--state", shlex.quote(args.state), "--brain", "<name>",
                                             "--edit-taken-back"))
    return 0


# [Data Hub roles]

def _rows_rule():
    one = lambda f: {"conjunction": "and", "filters": [{"field_name": f, "operator": "contains"}]}  # noqa: E731
    return {"conjunction": "or", "filter_rules": [one("Created by"), one("Owner")]}


APPROVER = "Approver"


def _approver_role(cols, system, receipts, void, gated, any_change, gated_create):
    """The Approver role on one table whose Approval needs a yes: every row; the columns a
    change needs a yes for may be changed; when a new row needs a yes, it may add rows (the approver's own
    login writes the approved row), filling every other column once; nothing else changes."""
    fields = {}
    for n in cols:
        if n in system:
            fields[n] = "read"
        elif any_change or n in gated:
            fields[n] = "edit"
        elif gated_create and n not in void:
            fields[n] = "create"
        else:
            fields[n] = "read"
    return {"perm": "edit", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
            "record_rule": {"record_operations": ["add"] if gated_create else [], "other_record_all_read": True},
            "field_rule": {"field_perm_mode": "specify", "field_perms": fields,
                           "allow_edit_and_modify_option_fields": []}}


def _approver_ids(row):
    """[(open_id, name)] the Table Registry row names as Approver and Backup approver, in that order."""
    out = []
    for col in ("Approver", "Backup approver"):
        for v in row.get(col) or []:
            pid = v.get("id") if isinstance(v, dict) else None
            if pid and pid not in [x[0] for x in out]:
                out.append((pid, v.get("name") or v.get("en_name") or pid))
    return out


def derive_roles(lark, schema, state, members=None):
    """-> ({role name: role JSON}, problems). Read from the Table Registry and
    each table's live columns, never typed: the rules are staff_roles'.

    members, when a dict, is filled with {Approver role name: [(open_id, name)]}:
    who the Table Registry names for it."""
    rows = lark.record_list(state["registry_base"]["token"], state["tables"]["table"])
    hub = HubColumns(lark, state)
    staff, manager, problems = {}, {}, []
    approver = {}  # frozenset of approver open_ids -> (people, {table: rule})
    void = {f["lark"]["name"] for f in schema["gate_source_stamp"]["fields"] if f["lark"]["type"] == "checkbox"}
    # A machine's receipt columns are filled when the row is added and never
    # changed after: Source Ref is the key a machine never writes twice.
    receipts = {f["lark"]["name"] for key in ("gate_source_stamp", "watcher_source_stamp")
                for f in schema[key]["fields"]} - void
    for row in rows:
        name = _cell_text(row.get("Table")) or row["_id"]
        role = _sel(row.get("Role"))
        cols, why = hub.get(_cell_text(row.get("Table ID")), name)
        if cols is None:
            problems.append("'%s': its columns cannot be read (%s), so no role can name them" % (name, why))
            continue
        live = hub.name(_cell_text(row.get("Table ID")))
        system = {n for n, f in cols.items() if f["type"] in SYSTEM_TYPES}
        staff_may_read = row.get("Staff may read") is True
        if role == "Mirror":
            read_all = {"perm": "read_only", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                        "record_rule": {"record_operations": [], "other_record_all_read": True},
                        "field_rule": {"field_perm_mode": "all_read"}}
            # The Chief opts a Mirror in for Staff, one table at a time.
            staff[live] = dict(read_all) if staff_may_read else {"perm": "no_perm"}
            manager[live] = dict(read_all)
            continue
        if staff_may_read:
            problems.append("'%s' is a %s table with 'Staff may read' ticked; %s: clear it with `python3 registry.py "
                            "staff-may-read --state <state> --table %s --off`" % (
                                name, role or "Role-less", reg.MIRROR_ONLY, shlex.quote(name)))
            continue
        if role != "Source":
            problems.append("'%s' has no Role (Source or Mirror) in the Table Registry" % name)
            continue
        missing = [c for c in ("Owner", "Created by") if c not in cols]
        if missing:
            problems.append("'%s' lacks %s, which the staff row rule reads; Next: registry.py stamp-source-table "
                            "--table-id %s" % (name, " and ".join(missing), _cell_text(row.get("Table ID"))))
            continue
        approvals, bad = read_approval(_cell_text(row.get("Approval")), cols, why)
        gated_create = bool(bad) or any(a["action"] == "creates" for a in approvals)
        any_change = bool(bad) or any(a["action"] == "changes" and not a.get("field") for a in approvals)
        gated = {a["field"] for a in approvals if a["action"] == "changes" and a.get("field")}
        # A column whose change needs a yes is read only for
        # Manager, and so is every column when any change needs one; where a new row needs a yes, Manager adds
        # none (so a receipt column it could only fill on adding, and Void, are read only there too). The
        # table's other columns stay Manager's to edit. A manager changes money through a change request.
        mfields = {}
        for n in cols:
            if n in system or any_change or n in gated:
                mfields[n] = "read"
            elif n in receipts:
                mfields[n] = "read" if gated_create else "create"
            elif n in void and gated_create:
                mfields[n] = "read"
            else:
                mfields[n] = "edit"
        if gated_create and all(v == "read" for v in mfields.values()):
            manager[live] = {"perm": "read_only", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                             "record_rule": {"record_operations": [], "other_record_all_read": True},
                             "field_rule": {"field_perm_mode": "all_read"}}
        else:
            manager[live] = {"perm": "edit", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                             "record_rule": {"record_operations": [] if gated_create else ["add"],
                                             "other_record_all_read": True},
                             "field_rule": {"field_perm_mode": "specify", "field_perms": mfields,
                                            "allow_edit_and_modify_option_fields": []}}
        if gated_create or any_change or gated:
            people = _approver_ids(row)
            key = frozenset(p[0] for p in people)
            entry = approver.setdefault(key, (people, {}))
            entry[1][live] = _approver_role(cols, system, receipts, void, gated, any_change, gated_create)
        if gated_create:
            staff[live] = {"perm": "read_only", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                           "record_rule": {"record_operations": [], "other_record_all_read": False,
                                           "read_filter_rule_group": _rows_rule()},
                           "field_rule": {"field_perm_mode": "all_read"}}
            continue
        sfields = {}
        for n in cols:
            if n in system:
                sfields[n] = "read"
            elif n == "Owner" or n in receipts or any_change or n in gated:
                sfields[n] = "create"
            else:
                sfields[n] = "edit"
        for n in void & set(cols):
            sfields[n] = "edit"
        staff[live] = {"perm": "edit", "view_rule": {"allow_edit": False, "visibility": {"all_visible": True}},
                       "record_rule": {"record_operations": ["add"], "edit_filter_rule_group": _rows_rule(),
                                       "other_record_all_read": False},
                       "field_rule": {"field_perm_mode": "specify", "field_perms": sfields,
                                      "allow_edit_and_modify_option_fields": []}}
    out = {}
    named = [("Staff", staff), ("Manager", manager)]
    # One Approver role when every table that needs a yes names the same approvers (the usual case: the
    # Chief approves everything); otherwise one per set of approvers, so nobody holds a money column
    # of a table they do not approve.
    groups = sorted(approver.values(), key=lambda g: sorted(g[1]))
    for people, tables in groups:
        rname = APPROVER if len(groups) == 1 else "%s (%s)" % (APPROVER, ", ".join(sorted(tables)))
        named.append((rname, tables))
        if isinstance(members, dict):
            members[rname] = list(people)
    for rname, tables in named:
        out[rname] = {"role_name": rname, "role_type": "custom_role",
                      "base_rule_map": {"copy": False, "download": False}, "table_rule_map": tables}
    return out, problems


def _rule_digest(rule):
    """What must read back the same: perm, record operations, row scope, field perms (the form we write)."""
    rec = rule.get("record_rule") or {}
    fr = rule.get("field_rule") or {}
    return {"perm": rule.get("perm"), "ops": sorted(rec.get("record_operations") or []),
            "all_read": rec.get("other_record_all_read"), "mode": fr.get("field_perm_mode"),
            "fields": fr.get("field_perms") or {},
            "rows": {k: len((rec.get(k) or {}).get("filter_rules") or [])
                     for k in ("edit_filter_rule_group", "read_filter_rule_group") if rec.get(k)}}


def _rule_differs(got, want):
    """[what differs] between one table's rule as Lark reads it back and as written; [] when it holds.

    Lark normalises what it echoes (seen on a real Pro tenant): record_operations
    null for none, no other_record_all_read, a filter's field_name as the column's type (CreatedUser for
    Created by), and a column left read only (a system column) dropped from field_perms. So a column we wrote
    read (or no_perm) that does not read back counts as held; anything else must read back as written."""
    g, w = _rule_digest(got or {}), _rule_digest(want)
    out = []
    for key in ("perm", "ops", "mode"):
        if g[key] != w[key]:
            out.append("%s %s, wrote %s" % (key, json.dumps(g[key]), json.dumps(w[key])))
    if "other_record_all_read" in ((got or {}).get("record_rule") or {}) and g["all_read"] != w["all_read"]:
        out.append("all rows %s, wrote %s" % (json.dumps(g["all_read"]), json.dumps(w["all_read"])))
    if g["rows"] != w["rows"]:
        out.append("row rule %s, wrote %s" % (json.dumps(g["rows"]), json.dumps(w["rows"])))
    for name, perm in sorted(w["fields"].items()):
        have = g["fields"].get(name)
        if have != perm and not (have is None and perm in ("read", "no_perm")):
            out.append("'%s' %s, wrote %s" % (name, have or "absent", perm))
    for name in sorted(set(g["fields"]) - set(w["fields"])):
        out.append("'%s' %s, never written" % (name, g["fields"][name]))
    return out


# What the last `staff-roles --apply` told the owner to put in each role, kept in the Chief's state:
# lark-cli 1.0.97 has no verb that lists a role's members, so this is the only way to name a
# person the Table Registry stopped naming (a backup approver put back) who may still sit in the role.
TOLD = "staff_roles_told"


def _told(state):
    """{role name: [(open_id, name, take_out)]} from the state, or None when the state keeps no record (an
    older state). take_out is True for a person the last apply told the owner to take out."""
    rec = state.get(TOLD)
    if not isinstance(rec, dict):
        return None
    return {r: [(p["open_id"], p.get("name") or p["open_id"], p.get("take_out") is True) for p in (people or [])
                if isinstance(p, dict) and p.get("open_id")] for r, people in rec.items()}


def _to_put(members, owner):
    """{Approver role name: [(open_id, name)]} the owner is told to put in it; the Base owner needs no role."""
    return {r: [(pid, n) for pid, n in people if pid != owner] for r, people in (members or {}).items()}


def _taken_out(members, owner, told):
    """[(role, open_id, name, take_out)] for each person in the record the derivation no longer names in that role."""
    put = _to_put(members, owner)
    out = []
    for rname, people in sorted((told or {}).items()):
        now = {pid for pid, _ in put.get(rname, [])}
        out += [(rname, pid, name, flag) for pid, name, flag in people if pid not in now and pid != owner]
    return out


def _roster_names(lark, state):
    """{open_id: the Staff Roster's Name} for every roster row whose Person cell holds an open_id:
    one person, one name, the one the owner wrote on the roster and the sweep prints. {} with no roster."""
    if "staff" not in (state.get("tables") or {}):
        return {}
    try:
        rows = _roster(lark, state)
    except LarkError:
        return {}
    names = {}
    for row in sorted(rows, key=lambda r: _sel(r.get("Status")) == "Left"):  # an Active row's name first
        name = (_cell_text(row.get("Name")) or "").strip()
        for pid in _ids(row.get("Person")):
            if name and pid not in names:
                names[pid] = name
    return names


def _member_lines(members, owner, told=None, roles=(), schema=None, apply=False):
    """The member lines of staff-roles, dry run and apply alike.

    One line per Approver role: who the Table Registry names for it, or that it should hold nobody (never
    that it does: the script cannot read who is in a role). Then a take-out line for each person the record
    holds in a role that the derivation no longer names there: from the first apply that stops naming them
    to the apply after it, which says it is the last. Then, for every role, Approver above all, the check
    by eye: read its member list in Lark and take out anyone it does not name."""
    put = _to_put(members, owner)
    lines = []
    for rname, people in sorted((members or {}).items()):
        mine = any(pid == owner for pid, _ in people)
        if put[rname]:
            lines.append("Put %s in the role '%s'%s." % (" and ".join("'%s'" % n for _, n in put[rname]), rname,
                                                          "; you, the Base owner, need no role" if mine else ""))
        else:
            lines.append("The role '%s' should hold nobody: %s." % (
                rname, "you, the Base owner, are every approver it names, and you hold full access already"
                if mine else "the Table Registry names no approver for its tables (Step O8)"))
    for rname, pid, name, flag in _taken_out(members, owner, told):
        lines.append("Take %s out of the role '%s' in Lark (Data Hub, Advanced permissions): the Table "
                     "Registry no longer names them.%s" % (name, rname, (
                         " This apply is the second to say so and the last: once they are out, nothing more is "
                         "needed, and the check by eye below stays on every run.") if flag and apply else ""))
    approvers = sorted(r for r in roles if r.startswith(APPROVER))
    defs = ((schema or {}).get("staff_roles") or {}).get("roles") or {}
    for rname in approvers + sorted(r for r in roles if not r.startswith(APPROVER)):
        if rname in approvers:
            names = [n for _, n in put.get(rname, [])]
            lines.append("Check by eye, above all here (whoever is in it changes the money columns directly): open "
                         "the role '%s' in Lark (Data Hub, Advanced permissions), read its member list, and take out "
                         "%s. lark-cli cannot read who is in a role, so this run cannot see it.%s" % (
                             rname, "anyone but %s" % " and ".join("'%s'" % n for n in names) if names
                             else "anyone in it",
                             "" if told is not None else " This state keeps no record of whom an earlier apply told "
                             "you to put in it (it is from before this record was kept), so only your eye can find a "
                             "former approver still in it."))
        else:
            rr = (defs.get(rname) or {}).get("roster_roles") or []
            lines.append("Check by eye: read the role '%s''s member list too, and take out anyone whose Staff Roster "
                         "Role is not %s." % (rname, " or ".join(rr) if rr else rname))
    return lines


def verb_staff_roles(lark, schema, args):
    state = _load(args)
    if state is None:
        return 2
    members = {}
    roles, problems = derive_roles(lark, schema, state, members)
    if problems:
        print("REFUSED, nothing was changed: the roles cannot be derived until these are fixed:")
        for p in problems:
            print("  - %s" % p)
        return 2
    # The Staff Roster's Name where the roster holds that person; the Table Registry cell's name only when
    # it does not. The derivation (and so every role body) is untouched: only the names printed change.
    roster = _roster_names(lark, state)
    members = {r: [(pid, roster.get(pid) or n) for pid, n in people] for r, people in members.items()}
    told = _told(state)
    if told is not None:
        told = {r: [(pid, roster.get(pid) or n, f) for pid, n, f in people] for r, people in told.items()}
    owner = (lark.whoami() or {}).get("open_id")
    text = json.dumps(roles, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("wrote %s" % args.out)
    if not args.apply:
        if not args.out:
            print(text)
        print("Roles: %s." % ", ".join("'%s'" % r for r in sorted(roles)))
        for line in _member_lines(members, owner, told, roles, schema):
            print(line)
        print("DRY RUN: nothing was changed in Lark. Read it, then run with --apply (Pro: advanced permissions).")
        return 0
    hub = state["data_hub_base"]["token"]
    if not lark.is_advanced(hub):
        print("Turning on the Data Hub's advanced permissions (Pro and above)")
        lark.advperm_enable(hub)
        if not lark.is_advanced(hub):
            raise Mismatch("the Data Hub's advanced permissions still read off after turning them on")

    def live_roles():
        found = lark.role_list(hub)
        if not found:
            # Lark always lists its own Reader and Editor: none at all means the answer was not read, and
            # making the roles on that would make them twice. Nothing is written.
            raise Mismatch("the Data Hub's role list read no role at all, not even Lark's own Reader and Editor, "
                           "so it was not read right; nothing was made, to make no role twice")
        names = {}
        for r in found:
            name = (r.get("role_name") or "").strip()
            if name:
                names.setdefault(name, []).append(r.get("role_id") or "")
        twice = sorted(n for n, ids in names.items() if len(ids) > 1)
        if twice:
            raise Mismatch("the Data Hub holds more than one role named %s; delete the extra one in Lark (Data Hub, "
                           "Advanced permissions) first, keeping the one with people in it" % " and ".join(
                               "'%s'" % n for n in twice))
        return {n: ids[0] for n, ids in names.items()}, {(r.get("role_name") or "").strip(): r for r in found}

    live, meta = live_roles()
    # An Approver role this derivation no longer names (its approvers changed): emptied of every table, so
    # nobody it still holds keeps a money column; its people are taken out by hand.
    stale = sorted(n for n in live if n.startswith(APPROVER) and n not in roles
                   and (meta[n].get("role_type") or "custom_role") == "custom_role")
    bodies = dict(roles)
    for rname in stale:
        got = lark.role_get(hub, live[rname])
        bodies[rname] = {"table_rule_map": {t: {"perm": "no_perm"} for t in (got.get("table_rule_map") or {})}}
    for rname, body in sorted(bodies.items()):
        if live.get(rname):
            # +role-update merges per table: a table the role still names that the derivation no longer
            # gives it (left the Table Registry) is set to no access, never left as it was.
            got = lark.role_get(hub, live[rname])
            send = json.loads(json.dumps(body))
            for t in (got.get("table_rule_map") or {}):
                send.setdefault("table_rule_map", {}).setdefault(t, {"perm": "no_perm"})
            bodies[rname] = send
            lark.role_update(hub, live[rname], send)
            print("updated the role '%s'%s" % (rname, ", every table now no access" if rname in stale else ""))
        else:
            lark.role_create(hub, body)
            print("made the role '%s'" % rname)
    live, _ = live_roles()
    problems = []
    for rname, body in sorted(bodies.items()):
        if not live.get(rname):
            problems.append("the role '%s' is not on the Data Hub after the write" % rname)
            continue
        got = lark.role_get(hub, live[rname])
        got_tables = got.get("table_rule_map") or {}
        for tname, rule in sorted(body["table_rule_map"].items()):
            diff = _rule_differs(got_tables.get(tname), rule)
            if diff:
                problems.append("role '%s', table '%s' reads %s" % (rname, tname, "; ".join(diff)[:400]))
        if rname not in stale and (got.get("base_rule_map") or {}) != body["base_rule_map"]:
            problems.append("role '%s': copying and downloading read %s, must be off" % (rname, got.get("base_rule_map")))
    report(problems)
    if problems:
        print("Next: read the lines above in Lark (Data Hub, Advanced permissions, the role named), then run %s again: "
              "it updates the same roles, never a second one." % _cmd(args, "staff-roles", "--state",
                                                                    shlex.quote(args.state), "--apply"))
        return 1
    print("The Data Hub carries the roles %s; nobody but the Chief has full access. Put each person in the "
          "role their Staff Roster Role names (Staff: Staff; Lead and Manager: Manager), one data role each "
          "(Data Hub, Advanced permissions)." % ", ".join("'%s'" % r for r in sorted(roles)))
    for line in _member_lines(members, owner, told, roles, schema, apply=True):
        print(line)
    for rname in stale:
        print("The role '%s' is no longer derived (its tables' approvers changed): it now gives no table. Take its "
              "people out in Lark (Data Hub, Advanced permissions, '%s')." % (rname, rname))
    # Only now, after an apply that read back, is the record replaced with what this run told the owner.
    # It also keeps each person this apply told him to take out for the first time (take_out), so the dry
    # runs after it and the next apply say it again; that next apply is the last, and drops them.
    rec = {r: [{"open_id": pid, "name": n} for pid, n in people]
           for r, people in sorted(_to_put(members, owner).items())}
    for rname, pid, name, flag in _taken_out(members, owner, told):
        if not flag:
            rec.setdefault(rname, []).append({"open_id": pid, "name": name, "take_out": True})
    state[TOLD] = rec
    write_state(args.state, state)
    return 0


# [Brain Registry and the company's two groups]

def _brain_rows(lark, state, name):
    return [r for r in lark.record_list(state["registry_base"]["token"], state["tables"]["brain"])
            if _same_name(_cell_text(r.get("Brain")), name)]


def verb_brain_add(lark, schema, args):
    """Write (or update) one Brain Registry row: whose brain, their Lark
    account, Chief or Lead, the subtree root, the App ID of their own app.
    Found by Brain: running it again updates the row; a Left row is refused."""
    state = _load(args)
    if state is None or _need_registry(args, state, "brain"):
        return 2
    name = " ".join((args.brain or "").split())
    refuse = []
    if not name:
        refuse.append("--brain is empty")
    if args.role not in ("Chief", "Lead"):
        refuse.append("--role is Chief or Lead")
    if args.person_app and not APP_ID.match(args.person_app):
        refuse.append("--person-app is the App ID (cli_...), never the App Secret")
    if args.subtree_root and not re.match(r"^https://\S+$", args.subtree_root):
        refuse.append("--subtree-root is the subtree root's URL (https://...)")
    if refuse:
        print("REFUSED, nothing was written:")
        for r in refuse:
            print("  - %s" % r)
        return 2
    pid = _person(lark, args.person)
    rows = lark.record_list(state["registry_base"]["token"], state["tables"]["brain"])
    same = [r for r in rows if _same_name(_cell_text(r.get("Brain")), name)]
    if same and _sel(same[0].get("Status")) == "Left":
        print("REFUSED: '%s' left on %s; a Left row stays as it is. A returning person takes a new Brain name." % (
            name, _date10(same[0].get("Left on"))))
        return 2
    other = [r for r in rows if pid in _ids(r.get("Person")) and r not in same and _sel(r.get("Status")) != "Left"]
    if other:
        print("REFUSED: %s already has the brain '%s'. One person, one brain." % (pid, _cell_text(other[0].get("Brain"))))
        return 2
    if args.role == "Chief" and any(role_name(_sel(r.get("Role"))) == "Chief" for r in rows if r not in same):
        print("REFUSED: the Brain Registry already has the Chief's brain.")
        return 2
    values = {"Brain": name, "Person": [{"id": pid}], "Role": [args.role], "Status": ["Active"]}
    if args.subtree_root:
        values["Subtree root"] = args.subtree_root
    if args.person_app:
        values["Person app"] = args.person_app
    _, problems = _write_row(lark, state["registry_base"]["token"], state["tables"]["brain"], values,
                             same[0]["_id"] if same else None, lambda r: _same_name(_cell_text(r.get("Brain")), name))
    report(problems)
    if not problems:
        print("'%s' (%s) is in the Brain Registry%s." % (name, args.role, ", updated" if same else ""))
    else:
        print("Next: %s" % reg.readback_next("`python3 org.py %s`" % " ".join(
            shlex.quote(a) for a in (getattr(args, "_argv", None) or sys.argv[1:]))))
    return 0 if not problems else 1


def verb_groups(lark, schema, args):
    """Keep the two company-wide groups' chat IDs in the state file: the
    management group (every subtree root shared read-only to it) and the
    human help group (the third layer). Never a registry column."""
    state = _load(args)
    if state is None:
        return 2
    for key, val in (("management_group", args.management_group), ("help_group", args.help_group)):
        if val is None:
            continue
        if not CHAT_ID.match(val):
            print("REFUSED: %s is a chat ID (oc_...)." % val)
            return 2
        state[key] = val
    write_state(args.state, state)
    print("management group: %s · help group: %s" % (state.get("management_group") or "none yet",
                                                     state.get("help_group") or "none yet"))
    return 0


WIKI_NODE = re.compile(r"(?:/wiki/)?([A-Za-z0-9]{20,})(?:[/?#].*)?$")


def verb_share_subtree(lark, schema, args):
    """Share one brain's wiki subtree root, read only, with the management
    group (tested: container view on the root reaches every
    page under it, the ones made later included). Read back. Never edit:
    edit on a subtree is its own brain's alone."""
    state = _load(args)
    if state is None:
        return 2
    group = state.get("management_group")
    if not group:
        print("REFUSED, nothing was shared: the management group is not recorded yet. Make the group in Lark, "
              "then %s." % _cmd(args, "groups", "--state <state>", "--management-group oc_..."))
        return 2
    m = WIKI_NODE.search((args.root or "").strip())
    if not m:
        print("REFUSED: --root is the subtree root's wiki URL or its node token, not %r" % args.root)
        return 2
    node = m.group(1)
    try:
        lark.wiki_member_add(node, "openchat", group, "view")
        rows = lark.wiki_members(node)
    except reg.LarkError as exc:
        print("FAIL: Lark refused to share the subtree root with the management group (%s). Next: the Chief shares it "
              "by hand: open the root page in Lark, Share, add the group, \"can view\", with its sub-pages ticked; "
              "then run this again, which reads it back." % str(exc)[:160])
        return 1
    got = [r for r in rows if isinstance(r, dict) and r.get("member_id") == group]
    if not got:
        print("FAIL: the share did not read back: the root lists no member %s. Nothing is recorded." % group)
        return 1
    bad = [r for r in got if r.get("perm") != "view" or r.get("perm_type") not in (None, "", "container")]
    if bad:
        print("FAIL: the management group holds %s on the root, not view on the root and the pages under it. "
              "Fix it in Lark (Share, the group, \"can view\", sub-pages ticked), then run this again." %
              ", ".join("%s/%s" % (r.get("perm"), r.get("perm_type")) for r in bad))
        return 1
    shared = state.setdefault("management_shared", [])
    if node not in shared:
        shared.append(node)
    write_state(args.state, state)
    print("SHARED: subtree root %s, can view, this page and every page under it, with the management group %s; "
          "read back." % (node, group))
    return 0


def _share_check(rows, member, perm):
    got = [r for r in rows if isinstance(r, dict) and r.get("member_id") == member]
    if not got:
        return "lists no member %s" % member
    bad = [r for r in got if r.get("perm") != perm]
    return ("%s holds %s, not %s" % (member, "/".join(str(r.get("perm")) for r in bad), perm)) if bad else None


def verb_share_to_hod(lark, schema, args):
    """The Chief's shares for one Lead joining, each read
    back: the registry Base can view; the Operations Base can edit (his Session
    raises and closes his Requests through org.py); his subtree root closed to
    link sharing, then can edit (this page and every page under it) for him
    alone, can view for the management group, and can view for the Auditor's
    app when one is given. Never the Data Hub: that is a role, Pro, by hand."""
    state = _load(args)
    if state is None or _need_registry(args, state, "staff") or _need_registry(args, state, "brain") \
            or _need_ops(args, state):
        return 2
    pid = (args.person or "").strip()
    if not re.match(r"^ou_[0-9a-zA-Z]+$", pid):
        print("REFUSED: --person is the Lead's open_id (ou_...), looked up with lark-cli, never guessed.")
        return 2
    live = [r for r in _roster(lark, state) if pid in _ids(r.get("Person")) and _sel(r.get("Status")) != "Left"]
    if not live or role_name(_sel(live[0].get("Role"))) != "Lead":
        print("REFUSED, nothing was shared: %s is not an active Lead on the Staff Roster. Next: %s." % (pid, _cmd(
            args, "people-add", "--state <state>", "--person", pid, "--name \"<name>\"", "--role Lead")))
        return 2
    m = WIKI_NODE.search((args.root or "").strip())
    if not m:
        print("REFUSED: --root is the Lead's subtree root (its wiki URL or node token), not %r" % args.root)
        return 2
    node = m.group(1)
    for row in lark.record_list(state["registry_base"]["token"], state["tables"]["brain"]):
        if node in (_cell_text(row.get("Subtree root")) or "") and pid not in _ids(row.get("Person")):
            print("REFUSED, nothing was shared: that root is %s's subtree in the Brain Registry. A Lead gets a "
                  "root of their own." % _cell_text(row.get("Brain")))
            return 2
    group = state.get("management_group")
    if not group:
        print("REFUSED, nothing was shared: the management group is not recorded yet (go organization, Step O6).")
        return 2
    if args.auditor_app and not re.match(r"^cli_[0-9a-z]+$", args.auditor_app):
        print("REFUSED: --auditor-app is the Auditor's App ID (cli_...), never a Secret.")
        return 2
    if not args.auditor_app:
        args.auditor_app = _auditor_app(lark, state)
        if args.auditor_app:
            print("The Auditor's app, from its Machine Registry row: %s" % args.auditor_app)
    problems = []
    try:
        lark.wiki_close_link(node)
        link = lark.wiki_link_sharing(node)
        if link != "closed":
            problems.append("the subtree root's link sharing reads %r, must be closed" % link)
        lark.base_person_add(state["registry_base"]["token"], pid, "view")
        lark.base_person_add(state["operations_base"]["token"], pid, "edit")
        lark.wiki_member_add(node, "openid", pid, "edit")
        lark.wiki_member_add(node, "openchat", group, "view")
        if args.auditor_app:
            lark.wiki_member_add(node, "appid", args.auditor_app, "view")
        reads = [("the registry Base", lark.member_list(state["registry_base"]["token"]), pid, "view"),
                 ("the Operations Base", lark.member_list(state["operations_base"]["token"]), pid, "edit")]
        wiki = lark.wiki_members(node)
        reads += [("the subtree root", wiki, pid, "edit"), ("the subtree root", wiki, group, "view")]
        if args.auditor_app:
            reads.append(("the subtree root", wiki, args.auditor_app, "view"))
    except LarkError as exc:
        print("FAIL: Lark refused a share (%s). Nothing is recorded; run this again once Lark answers: every share "
              "is safe to repeat." % str(exc)[:160])
        return 1
    for where, rows, member, perm in reads:
        why = _share_check(rows, member, perm)
        if why:
            problems.append("%s %s" % (where, why))
    if problems:
        report(problems)
        print("Nothing is recorded. Fix each in Lark (Share on that Base or page), then run this again: it only "
              "adds what is missing and reads everything back.")
        return 1
    shared = state.setdefault("management_shared", [])
    if node not in shared:
        shared.append(node)
    write_state(args.state, state)
    print("SHARED for %s, read back: the registry Base can view; the Operations Base can edit; subtree root %s closed "
          "to link sharing, can edit for them alone with every page under it, can view for the management group%s. "
          "Not the Data Hub: on Pro the Chief puts them in the Manager role by hand." % (
              _cell_text(live[0].get("Name")), node, ", can view for the Auditor" if args.auditor_app else ""))
    return 0


def _due(on, days=30):
    return (datetime.date.fromisoformat(on) + datetime.timedelta(days=days)).isoformat()


def verb_mark_left(lark, schema, args):
    state = _load(args)
    if state is None or _need_registry(args, state, "brain"):
        return 2
    if not args.edit_taken_back:
        print("REFUSED, nothing was written: first take back their edit right on their subtree root in Lark: a "
              "registry mark stops nothing their own computer pushes. Then run this again with --edit-taken-back.")
        return 2
    on = args.on or _today()
    for flag, val in (("--on", on), ("--due", args.due)):
        if val and not MACHINE_DATE.match(val):
            print("REFUSED: %s is YYYY-MM-DD" % flag)
            return 2
    rows = _brain_rows(lark, state, args.brain)
    if len(rows) != 1:
        print("REFUSED: the Brain Registry has %d rows named '%s'; exactly one is needed." % (len(rows), args.brain))
        return 2
    row = rows[0]
    if role_name(_sel(row.get("Role"))) == "Chief":
        print("REFUSED: '%s' is the Chief's brain." % args.brain)
        return 2
    if _sel(row.get("Status")) == "Left":
        print("'%s' was already marked Left on %s; nothing changed. To change the caretaker or the date: %s." % (
            args.brain, _date10(row.get("Left on")), _cmd(args, "caretaker", "--state", shlex.quote(args.state),
                                                          "--brain", shlex.quote(args.brain))))
        return 0
    keeper = _person(lark, args.caretaker or "me")
    values = {"Status": ["Left"], "Left on": on + " 00:00:00", "Caretaker": [{"id": keeper}],
              "Successor due": (args.due or _due(on)) + " 00:00:00"}
    _, problems = _write_row(lark, state["registry_base"]["token"], state["tables"]["brain"], values, row["_id"],
                             lambda r: r["_id"] == row["_id"])
    report(problems)
    if problems:
        return 1
    print("'%s' is marked Left on %s. The caretaker holds their pages' CRs, gates and tables until a successor is named "
          "by %s; the subtree stays frozen in place." % (args.brain, on, values["Successor due"][:10]))
    print("Same day: the company computer exports the subtree twice and records each page's fingerprint; reset "
          "the Secret of their Person app, then disable it; take them off the Staff Roster: %s." % _cmd(
              args, "people-remove", "--state", shlex.quote(args.state), "--name", "<name>"))
    return 0


def verb_caretaker(lark, schema, args):
    state = _load(args)
    if state is None or _need_registry(args, state, "brain"):
        return 2
    if not args.caretaker and not args.due:
        print("REFUSED: give --caretaker (me or an open_id), --due (YYYY-MM-DD), or both.")
        return 2
    if args.due and not MACHINE_DATE.match(args.due):
        print("REFUSED: --due is YYYY-MM-DD")
        return 2
    rows = _brain_rows(lark, state, args.brain)
    if len(rows) != 1 or _sel(rows[0].get("Status")) != "Left":
        print("REFUSED: '%s' is not one Left row in the Brain Registry; a caretaker holds a leaver's things only."
              % args.brain)
        return 2
    values = {}
    if args.caretaker:
        values["Caretaker"] = [{"id": _person(lark, args.caretaker)}]
    if args.due:
        values["Successor due"] = args.due + " 00:00:00"
    _, problems = _write_row(lark, state["registry_base"]["token"], state["tables"]["brain"], values, rows[0]["_id"],
                             lambda r: r["_id"] == rows[0]["_id"])
    report(problems)
    return 0 if not problems else 1


# [join ticket]

def verb_issue_ticket(lark, schema, args):
    state = _load(args)
    if state is None or _need_registry(args, state, "brain") or _need_ops(args, state):
        return 2
    rows = _brain_rows(lark, state, args.brain)
    if len(rows) != 1:
        print("REFUSED: the Brain Registry has %d rows named '%s'; the Chief adds the Lead's row first." % (
            len(rows), args.brain))
        return 2
    row = rows[0]
    if role_name(_sel(row.get("Role"))) != "Lead" or _sel(row.get("Status")) == "Left":
        print("REFUSED: '%s' is not an active Lead in the Brain Registry." % args.brain)
        return 2
    pid = (_ids(row.get("Person")) or [None])[0]
    if not pid:
        print("REFUSED: '%s' has no Person in the Brain Registry." % args.brain)
        return 2
    u = lark.user(pid)
    if not UNION_ID.match(u.get("union_id") or ""):
        raise LarkError("Lark gave no union_id for %s; no ticket was written" % pid)
    group = args.management_group or state.get("management_group") or ""
    if group and not CHAT_ID.match(group):
        print("REFUSED: --management-group is a chat ID (oc_...).")
        return 2
    me = lark.whoami()
    ticket = {"ticket_version": schema["join_ticket"]["ticket_version"], "company": state.get("company"),
              "tenant_key": state.get("tenant_key"), "registry_base": state["registry_base"]["token"],
              "operations_base": state["operations_base"]["token"], "brain": _cell_text(row.get("Brain")),
              "union_id": u["union_id"], "subtree_root": _cell_text(args.subtree_root) or _cell_text(row.get("Subtree root")) or "",
              "management_group": group, "issued_on": _today(), "issued_by": me.get("name") or ""}
    missing = [k for k in schema["join_ticket"]["fields"] if k not in ticket]
    if missing:
        raise Mismatch("the ticket lacks %s" % ", ".join(missing))
    fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(ticket, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote the join ticket for '%s' to %s. It holds where the company is, never a key or a login. Hand it to them; "
          "their Session reads it with their own login: %s." % (ticket["brain"], args.out,
              # the Lead's profile, never the Chief's
              "`python3 org.py --profile <their profile> --lark-bin <their lark_bin> read-ticket --ticket <file> "
              "--state <their path>/registry-state.json`"))
    return 0


JOINER_OPS = ("requests", "health")


def _join_operations(lark, schema, t, state):
    """Add the Operations Base and its tables to a joiner's state when this
    profile can read them; else leave them out and say why. -> True when added."""
    try:
        live = lark.table_list(t["operations_base"])
        # A joiner reads Requests and Machine Health; Sharing Sweeps is the Chief's own, and an
        # Operations Base made by an older version has none, so it is neither copied nor required here.
        found = {k: find_table(live, name=v["table_name"]) for k, v in ops_specs(schema).items() if k in JOINER_OPS}
        lacking = sorted(k for k, v in found.items() if not v)
        if lacking:
            raise LarkError("the Operations Base lacks %s" % ", ".join(lacking))
    except LarkError as exc:
        state.pop("operations_base", None)
        state.pop("operations_tables", None)
        if exc.kind in ("scope", "invalid", "transient"):
            print("WARNING: the Operations Base could not be read (%s), so this Session cannot read its Requests "
                  "yet. Next: %s" % (exc, reg.lark_next(exc, "read-ticket again", getattr(lark, "profile", None))))
        else:
            print("WARNING: the Operations Base could not be read (%s), so this Session cannot read its Requests "
                  "yet. Ask the Chief to share it with you, then read the ticket again." % exc)
        return False
    state["operations_base"] = {"token": t["operations_base"], "name": "%s %s" % (
        t["company"], schema["bases"]["operations"]["name_suffix"])}
    state["operations_tables"] = {k: v["id"] for k, v in found.items()}
    return True


def _join_founder(lark, state, staff):
    """The Chief's open_id as THIS profile's app sees it (open_ids differ per
    app), for wiki-sync's --chief-id: from the Staff Roster's Chief row's
    Union ID, looked up in Lark. Left out, and said, when it cannot be read."""
    try:
        if not staff:
            raise LarkError("the registry holds no Staff Roster")
        rows = [r for r in lark.record_list(state["registry_base"]["token"], staff["id"])
                if role_name(_sel(r.get("Role"))) == "Chief" and _sel(r.get("Status")) != "Left"]
        if len(rows) != 1:
            raise LarkError("the Staff Roster holds %d live Chief rows" % len(rows))
        union = _cell_text(rows[0].get("Union ID")) or ""
        if not UNION_ID.match(union):
            raise LarkError("the Chief row has no Union ID")
        oid = lark.user_by_union(union).get("open_id") or ""
        if not re.match(r"^ou_[0-9a-zA-Z]+$", oid):
            raise LarkError("Lark gave no open_id for the Chief")
    except LarkError as exc:
        state.pop("founder_open_id", None)
        if exc.kind in ("scope", "invalid", "denied", "transient"):
            # Lark refused this login the contact read: the cause is the
            # joiner's own login, not the Staff Roster.
            print("WARNING: the Chief's account could not be read (%s), so the wiki cannot be connected yet. "
                  "Next: %s" % (exc, reg.lark_next(exc, "read-ticket again", getattr(lark, "profile", None))))
        else:
            print("WARNING: the Chief's account could not be read (%s), so the wiki cannot be connected yet. "
                  "Ask the Chief to check the Staff Roster, then read the ticket again." % exc)
        return False
    state["founder_open_id"] = oid
    return True


NOT_FOUND = re.compile(r"(?i)not ?found|not ?exist|notexist|does not exist")


def verb_read_ticket(lark, schema, args):
    """Join: read the registry the ticket names with this profile. Never
    creates anything; never writes over a state file."""
    try:
        with open(args.ticket, encoding="utf-8") as fh:
            t = json.load(fh)
    except (OSError, ValueError) as exc:
        print("STOPPED: the ticket cannot be read (%s). Ask the Chief for it again." % exc)
        return 2
    missing = [k for k in schema["join_ticket"]["fields"] if k not in t]
    if missing or t.get("ticket_version") != schema["join_ticket"]["ticket_version"]:
        print("STOPPED: this is not a join ticket this version reads (%s). Ask the Chief for a new one." % (
            "missing %s" % ", ".join(missing) if missing else "ticket_version %r" % t.get("ticket_version")))
        return 2
    if os.path.exists(args.state):
        cur = read_state(args.state)
        if (cur.get("registry_base") or {}).get("token") == t["registry_base"]:
            if cur.get("joined_by_ticket") and (not cur.get("operations_tables") or not cur.get("founder_open_id")):
                got = []
                if not cur.get("operations_tables") and _join_operations(lark, schema, t, cur):
                    got.append("the Operations Base's tables")
                if not cur.get("founder_open_id"):
                    staff = cur.get("tables", {}).get("staff")
                    if _join_founder(lark, cur, {"id": staff} if staff else None):
                        got.append("the Chief's account")
                if got:
                    write_state(args.state, cur)
                    print("Read now: %s; %s holds %s too." % (" and ".join(got), args.state, " and ".join(got)))
                    return 0
            print("This computer already holds %s for that registry; nothing changed. Read it back with %s." % (
                args.state, _reg_cmd(args, "check", "--state", shlex.quote(args.state))))
            return 0
        print("REFUSED: %s already describes another registry. A state file is never written over." % args.state)
        return 2
    me = lark.whoami_full()
    if me.get("tenant_key") != t["tenant_key"]:
        print("STOPPED: this lark-cli profile acts in tenant %s; the ticket's company is in %s. Next: run it with the "
              "profile of that company (--profile)." % (me.get("tenant_key"), t["tenant_key"]))
        return 2
    if me.get("union_id") != t["union_id"]:
        print("STOPPED: this ticket was issued to someone else, and this profile acts as %s. Each Lead reads their own "
              "ticket with their own login." % (me.get("name") or me.get("union_id")))
        return 2
    try:
        tables = lark.table_list(t["registry_base"])
    except LarkError as exc:
        if NOT_FOUND.search(str(exc)):
            print("STOPPED: the registry this ticket names is not there (%s). Nothing was created. Next: ask the "
                  "Chief for the right ticket." % str(exc)[:160])
            return 2
        print("STOPPED: Lark refused this profile the registry (%s). Nothing was created. Next: ask the Chief to "
              "share the registry Base with you as view (and to check the ticket was meant for you)." % str(exc)[:160])
        return 3
    want = {"table": schema["registries"]["table"]["table_name"], "info": schema["registry_info"]["table_name"]}
    for kind in ("machine", "brain", "staff"):
        want[kind] = schema["registries"][kind]["table_name"]
    found = {k: find_table(tables, name=n) for k, n in want.items()}
    if not found["table"] or not found["info"]:
        print("STOPPED: the registry Base reads, but holds no %s. Nothing was created. Next: ask the Chief to run "
              "registry.py check." % ("Table Registry" if not found["table"] else "Registry Info"))
        return 2
    rows = lark.record_list(t["registry_base"], found["info"]["id"])
    if len(rows) != 1:
        print("STOPPED: Registry Info holds %d rows, must hold one. Next: ask the Chief to run registry.py check." % len(rows))
        return 2
    hub = _cell_text(rows[0].get("Data Hub base"))
    try:
        version = int(float(_cell_text(rows[0].get("Schema version"))))
    except (TypeError, ValueError):
        version = None
    if version != schema["schema_version"]:
        print("STOPPED: the registry is at schema %s, this code is at %s. Next: install the matching my-second-brain "
              "release, then read the ticket again." % (version, schema["schema_version"]))
        return 4
    state = {"schema_version": schema["schema_version"], "company": t["company"], "created": _today(),
             "tenant_key": t["tenant_key"], "complete": True, "joined_by_ticket": t["issued_on"],
             "registry_base": {"token": t["registry_base"], "name": "%s %s" % (t["company"], schema["bases"]["registry"]["name_suffix"])},
             "data_hub_base": {"token": hub, "name": "%s %s" % (t["company"], schema["bases"]["data_hub"]["name_suffix"])},
             "operations_base": {"token": t["operations_base"], "name": "%s %s" % (t["company"], schema["bases"]["operations"]["name_suffix"])},
             "tables": {k: v["id"] for k, v in found.items() if v}}
    if t.get("management_group"):
        state["management_group"] = t["management_group"]
    state["brain"], state["subtree_root"] = t["brain"], t["subtree_root"]
    _join_founder(lark, state, found.get("staff"))
    _join_operations(lark, schema, t, state)
    write_state(args.state, state)
    print("JOINED: %s is written from what Lark returned (registry, Data Hub %s, Operations, %d registry tables). "
          "Nothing was created in Lark." % (args.state, hub, len(state["tables"])))
    return 0


# [Requests: a person's own Session]

def _requests(lark, state):
    return lark.record_list(state["operations_base"]["token"], state["operations_tables"]["requests"])


def verb_requests(lark, schema, args):
    if not os.path.exists(args.state):
        print("NOT CONNECTED: no registry state file at %s" % args.state)
        return EXIT_NOT_CONNECTED
    state = read_state(args.state)
    if guard(args, state):
        print(guard(args, state))
        return 2
    if not (state.get("operations_base") or {}).get("token"):
        print("NOT CONNECTED: no Operations Base (a company of one has no Requests)")
        return EXIT_NOT_CONNECTED
    me = lark.whoami().get("open_id") if args.mine else None
    out = []
    for r in _requests(lark, state):
        if _sel(r.get("Status")) != "Open":
            continue
        if me and me not in _ids(r.get("Assigned to")):
            continue
        out.append({"id": r["_id"], "kind": _sel(r.get("Kind")) or "", "request": _cell_text(r.get("Request")) or "",
                    "assigned_to": ", ".join(_people(r.get("Assigned to"))), "link": _cell_text(r.get("Link")) or "",
                    "raised_at": _time_text(r.get("Raised at"))})
    if args.json:
        print(json.dumps({"read_at": _today(), "open": out}, ensure_ascii=False))
        return 0
    print("Requests: %d open%s" % (len(out), " for you" if me else ""))
    for e in out:
        print("  %s  %-16s %s%s" % (e["id"], e["kind"], e["request"][:80], "  -> " + e["assigned_to"] if e["assigned_to"] else ""))
    return 0


def verb_request_raise(lark, schema, args):
    state = _load(args)
    if state is None or _need_ops(args, state):
        return 2
    if args.kind not in SESSION_KINDS:
        print("REFUSED: a Session files one of %s. A Data CR comes from a Gate bot's card and an Auditor finding from "
              "the Auditor; the Chief's own Session writes the Data Hub itself." % ", ".join(SESSION_KINDS))
        return 2
    text = (args.request or "").strip()
    if not text:
        print("REFUSED: --request is empty.")
        return 2
    base, table = state["operations_base"]["token"], state["operations_tables"]["requests"]
    if args.ref:
        dup = [r for r in _requests(lark, state) if (_cell_text(r.get("Ref")) or "") == args.ref
               and _sel(r.get("Status")) == "Open"]
        if dup:
            print("An Open Request with Ref '%s' is already there (%s); nothing was written." % (args.ref, dup[0]["_id"]))
            return 0
    me = _person(lark, "me")
    values = {"Request": text, "Kind": [args.kind], "Status": ["Open"], "Raised by": [{"id": me}],
              "Raised through": "Session", "Raised at": _now()}
    if args.assigned_to:
        values["Assigned to"] = [{"id": _person(lark, args.assigned_to)}]
    for col, val in (("Link", args.link), ("Table", args.table), ("Ref", args.ref)):
        if val:
            values[col] = val.strip()
    before = {r["_id"] for r in _requests(lark, state)}
    lark.record_upsert(base, table, values)
    new = [r for r in _requests(lark, state) if r["_id"] not in before]
    if len(new) != 1:
        raise Mismatch("after the write, %d new Requests rows are there, should be one" % len(new))
    row, problems = new[0], []
    for key in ("Request", "Raised through"):
        if (_cell_text(row.get(key)) or "") != values[key]:
            problems.append("column '%s' reads %r, wrote %r" % (key, row.get(key), values[key]))
    if _sel(row.get("Kind")) != args.kind:
        problems.append("Kind reads %r" % row.get("Kind"))
    report(problems)
    if not problems:
        print("Request %s (%s) is open." % (row["_id"], args.kind))
    return 0 if not problems else 1


def verb_request_close(lark, schema, args):
    state = _load(args)
    if state is None or _need_ops(args, state):
        return 2
    rows = [r for r in _requests(lark, state) if r["_id"] == args.id]
    if len(rows) != 1:
        print("REFUSED: no Request %s." % args.id)
        return 2
    if _sel(rows[0].get("Status")) != "Open":
        print("'%s' is already %s; nothing changed." % (args.id, _sel(rows[0].get("Status"))))
        return 0
    if args.status == "Declined" and not (args.outcome or "").strip():
        print("REFUSED: a Declined Request says why in --outcome; the person who asked is told it.")
        return 2
    values = {"Status": [args.status], "Closed at": _now(), "Closed by": [{"id": _person(lark, "me")}]}
    if args.outcome:
        values["Outcome"] = args.outcome.strip()
    _, problems = _write_row(lark, state["operations_base"]["token"], state["operations_tables"]["requests"], values,
                             args.id, lambda r: r["_id"] == args.id)
    report(problems)
    if problems:
        print("Next: open the Request %s in the Operations Base and read the columns named above; if it reads %s, "
              "it is closed and nothing more is needed. If not, run %s again: it writes the same row." % (
                  args.id, args.status, _cmd(args, "request-close", "--state", shlex.quote(args.state), "--id", args.id,
                                            "--status", args.status)))
        return 1
    print("Request %s is %s. The person who asked is told by the Support bot." % (args.id, args.status))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--profile", help="lark-cli profile (default: the active one)")
    ap.add_argument("--lark-bin", default=None)
    ap.add_argument("--schema", default=reg.SCHEMA_PATH)
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("add-operations").add_argument("--state", required=True)
    p = sub.add_parser("share-to-app")
    p.add_argument("--state", required=True)
    p.add_argument("--app-id", required=True, help="the machine's own App ID (cli_...)")
    p.add_argument("--kind", required=True, choices=sorted(SHARE))
    p = sub.add_parser("unshare-app")
    p.add_argument("--state", required=True)
    p.add_argument("--app-id", required=True, help="the machine's own App ID (cli_...)")
    p.add_argument("--kind", required=True, choices=sorted(SHARE))
    p.add_argument("--wiki-folder", action="append",
                   help="a line of the row's Wiki folders cell ('<brain> | <audience> | <node token>'), once per line")
    p = sub.add_parser("stamp-gate-table")
    p.add_argument("--state", required=True)
    p.add_argument("--table-id", required=True)
    p = sub.add_parser("people-add")
    p.add_argument("--state", required=True)
    p.add_argument("--person", required=True, help="me or an open_id (ou_...)")
    p.add_argument("--name", required=True)
    p.add_argument("--role", required=True, help="Chief, Lead, Manager or Staff")
    p.add_argument("--super-admin", action="store_true", help="make this person the Super Admin (the tick moves)")
    p = sub.add_parser("people-remove")
    p.add_argument("--state", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--person", help="me or an open_id")
    g.add_argument("--name")
    p.add_argument("--on", help="YYYY-MM-DD (default today)")
    p = sub.add_parser("staff-roles")
    p.add_argument("--state", required=True)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--out", help="write the derived roles to this file")
    p = sub.add_parser("brain-add")
    p.add_argument("--state", required=True)
    p.add_argument("--brain", required=True, help="whose brain: the person's name")
    p.add_argument("--person", required=True, help="me or an open_id")
    p.add_argument("--role", required=True, help="Chief or Lead")
    p.add_argument("--subtree-root", help="the wiki subtree root's URL")
    p.add_argument("--person-app", help="App ID (cli_...) of their own Lark app, never the Secret")
    p = sub.add_parser("groups")
    p.add_argument("--state", required=True)
    p.add_argument("--management-group", help="chat ID (oc_...) of the management group")
    p.add_argument("--help-group", help="chat ID (oc_...) of the human help group")
    p = sub.add_parser("share-subtree")
    p.add_argument("--state", required=True)
    p.add_argument("--root", required=True, help="the subtree root's wiki URL or node token")
    p = sub.add_parser("share-to-lead")
    p.add_argument("--state", required=True)
    p.add_argument("--person", required=True, help="the Lead's open_id (ou_...)")
    p.add_argument("--root", required=True, help="the Lead's subtree root: its wiki URL or node token")
    p.add_argument("--auditor-app", help="the Auditor's App ID (cli_...); default: the live Auditor row's App ID, when it has one")
    p = sub.add_parser("mark-left")
    p.add_argument("--state", required=True)
    p.add_argument("--brain", required=True)
    p.add_argument("--edit-taken-back", action="store_true",
                   help="say that their edit right on the subtree root was taken back in Lark first")
    p.add_argument("--on", help="YYYY-MM-DD (default today)")
    p.add_argument("--caretaker", help="me (default) or an open_id")
    p.add_argument("--due", help="YYYY-MM-DD; default 30 days after --on")
    p = sub.add_parser("caretaker")
    p.add_argument("--state", required=True)
    p.add_argument("--brain", required=True)
    p.add_argument("--caretaker", help="me or an open_id")
    p.add_argument("--due", help="YYYY-MM-DD")
    p = sub.add_parser("issue-ticket")
    p.add_argument("--state", required=True)
    p.add_argument("--brain", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--subtree-root", help="the Lead's subtree root URL, when not yet in the Brain Registry")
    p.add_argument("--management-group", help="chat ID (oc_...) of the management group")
    p = sub.add_parser("read-ticket")
    p.add_argument("--ticket", required=True)
    p.add_argument("--state", required=True, help="where this computer's state file is written")
    p = sub.add_parser("requests")
    p.add_argument("--state", required=True)
    p.add_argument("--mine", action="store_true", help="only rows assigned to me")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("request-raise")
    p.add_argument("--state", required=True)
    p.add_argument("--kind", required=True)
    p.add_argument("--request", required=True, help="what is asked, in the asker's words")
    p.add_argument("--assigned-to", help="me or an open_id")
    p.add_argument("--link")
    p.add_argument("--table")
    p.add_argument("--ref", help="a key that keeps a second Open row from being filed")
    p = sub.add_parser("request-close")
    p.add_argument("--state", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--status", required=True, choices=["Done", "Declined"])
    p.add_argument("--outcome")
    args = ap.parse_args(argv)
    args._argv = list(argv) if argv is not None else sys.argv[1:]

    schema = reg.load_schema(args.schema)
    lark = OrgLark(args.profile, args.lark_bin)
    verbs = {"add-operations": verb_add_operations, "share-to-app": verb_share_to_app, "unshare-app": verb_unshare_app,
             "stamp-gate-table": verb_stamp_gate, "people-add": verb_people_add,
             "people-remove": verb_people_remove, "staff-roles": verb_staff_roles,
             "brain-add": verb_brain_add, "groups": verb_groups, "share-subtree": verb_share_subtree, "share-to-lead": verb_share_to_hod,
             "mark-left": verb_mark_left, "caretaker": verb_caretaker, "issue-ticket": verb_issue_ticket,
             "read-ticket": verb_read_ticket, "requests": verb_requests, "request-raise": verb_request_raise,
             "request-close": verb_request_close}
    again = "`python3 org.py %s`" % " ".join(shlex.quote(a) for a in (argv or sys.argv[1:]))
    try:
        return verbs[args.verb](lark, schema, args)
    except LarkError as exc:
        print("STOPPED: %s" % exc)
        print("Next: %s" % reg.lark_next(exc, again, args.profile))
        return 3
    except Refused as exc:
        print("REFUSED: %s" % exc)
        return 2
    except Mismatch as exc:
        print("FAIL: %s" % exc)
        print("Next: %s" % reg.readback_next(again))
        return 1


if __name__ == "__main__":
    sys.exit(main())
