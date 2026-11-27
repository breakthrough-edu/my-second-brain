#!/usr/bin/env python3
"""A stand-in for lark-cli, for dev/org-accept.py only. No network.

It answers the calls org.py adds and hands everything else to the registry
fake (dev/fixtures/registry/fake-lark-cli.py), sharing its state file
($FAKE_LARK_STATE), so the registry, the Data Hub and Operations all live in
one fake tenant.

Added here (envelopes NOT live-verified; org.py reads them defensively):
  api GET /open-apis/authen/v1/user_info   also carries union_id. $FAKE_ME
      (an open_id) acts as that person; $FAKE_TENANT changes the tenant.
  api GET /open-apis/contact/v3/users/<open_id>  data.user{open_id,
      union_id, name}; union_id is 'on_' + the open_id's tail. An open_id in
      $FAKE_NO_USER answers 'user not found'.
  base +base-get           also carries is_advanced.
  base +advperm-enable     turns it on; $FAKE_FREE_PLAN refuses (Pro only).
  base +role-list / +role-get / +role-create / +role-update  roles kept per
      Base; +role-update merges table_rule_map per table (delta merge).
      Step 23 round 5 (the Pro run, P1, P2): the live shapes.
      +role-list and +role-get answer data.data as a JSON string; the
      list's base_roles is a list of JSON strings and carries Lark's own
      Reader and Editor; +role-get reads a role back as Lark does
      (live_role). $FAKE_ROLE_OLD_SHAPE answers the shape this fake used
      before; $FAKE_ROLE_LIST_EMPTY lists no role at all. --yes on
      +advperm-enable, +role-list, +role-get or +role-create is refused
      as lark-cli 1.0.97 refuses an unknown flag (exit 2, before any call);
      $FAKE_UNKNOWN_FLAG=<verb> (+base-get, say) refuses that verb's first
      flag the same way.
  drive +member-add / +member-list with --type wiki: members kept per wiki
      node in state["wiki_members"]; $FAKE_WIKI_SHARE_EDIT makes a view share
      read back as edit; $FAKE_WIKI_NO_READBACK drops it on read.
  drive permission.public patch / +permission-get-setting with --type wiki:
      link sharing per wiki node in state["wiki_nodes"] (born tenant_readable,
      as Lark does); $FAKE_WIKI_IGNORE_CLOSE leaves it open.
  drive +member-add / +member-list --type bitable --member-type openid: a
      person shared on a Base, kept beside the registry fake's app members.
  contact users/<union_id> with user_id_type union_id: the open_id is
      'ou_' + the union_id's tail (one app's view, in this fake).
  api DELETE /open-apis/drive/v1/permissions/<token>/members/<app> --params
      {"type": "bitable"|"wiki", "member_type": "appid"}: takes an app off a Base or a wiki node
      (C9; the documented path, not live-verified); $FAKE_IGNORE_MEMBER_REMOVE
      answers ok and keeps the member.
  $FAKE_DENY_SETTINGS: +permission-get-setting is refused (a joiner's view).
  Step 23 round 2: auth check --scope --json answers {granted, missing, ok}
      from $FAKE_LOGIN_SCOPES; $FAKE_CONTACT_SCOPE refuses the contact read
      with the live missing-scope text; $FAKE_MEMBER_ADD_INVALID=<app> refuses
      a share to that app with 'Invalid parameter' (an app without Bot);
      $FAKE_TABLE_LIST_503 answers +table-list with an HTTP 503.
  auth scopes: the app's enabled user scopes from $FAKE_APP_SCOPES (round 3,
      R7); $FAKE_APP_SCOPES_REFUSED refuses the read.
  $FAKE_DENY_BASES (comma tokens): any call on those Bases is refused with
      a permission error, as Lark answers a person it shares nothing with.
  Step 23 round 4 (R14, the Chief's sharing sweep): a wiki tree in
      state["wiki_tree"] {node_token: {space_id, title, parent, obj_type}}.
      wiki +node-get answers {node{node_token, space_id, title,
      parent_node_token, has_child, obj_type, owner}}; wiki +node-list
      --space-id --parent-node-token answers {items[...]} without owner (as
      lark-cli 1.0.97 does, step 23 round 2 F11). A token not in the tree:
      131005 not found. $FAKE_WIKI_DENY_SETTING (comma tokens): that node's
      +permission-get-setting is refused 1063002 permission_denied (round 3
      s7-log-pass2.txt: lark_code=1063002 subtype=permission_denied; the
      message text is not recorded and is this fake's own).
      $FAKE_WIKI_LIST_FAIL (a token): listing under it answers HTTP 503.
  Step 23 round 5 (P12): a tree node's "owner" (default ou_fixture, the
      Chief) is the open_id +node-get names; a permission.public patch on
      a node owned by anyone but $FAKE_ME answers ok and changes nothing,
      as Lark did for the Chief on a staff member's page.
  auth status --json: the shape recorded on the Pro run (s1-auth-
      status-before.json); $FAKE_NO_USER_LOGIN answers user identity
      missing (no user logged in).
  Step 23 round 6: $FAKE_APP_SCOPES_REFUSED=99991672 refuses `auth scopes`
      as Lark refuses a bot's or a joiner's app (has not applied for the
      self manage scope); $FAKE_CONTACT_NO_NAME answers the contact read
      by open_id with no name (top-up run, out/s7-contact-read-owner.json).
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "regfake", os.path.join(HERE, "..", "registry", "fake-lark-cli.py"))
regfake = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(regfake)
load, save, out, flag, new_id = regfake.load, regfake.save, regfake.out, regfake.flag, regfake.new_id


SYSTEM_COLUMN_TYPES = {"created_by", "updated_by", "created_time", "updated_time", "modified_time", "auto_number",
                       "formula", "lookup", "createduser", "modifieduser"}
LARK_FILTER_NAME = {"created_by": "CreatedUser", "updated_by": "ModifiedUser"}


def live_role(base, role):
    """A role as Lark 1.0.97 reads it back (the Pro run, o9-role-get-*.json): record_operations
    null for none, no other_record_all_read, a filter's field_name the column's type for a system column
    (CreatedUser), a read-only system column dropped from field_perms, the null keys Lark adds."""
    cols = {}
    for t in base.get("tables", {}).values():
        cols[t.get("name")] = {f["name"]: f.get("type") for f in t.get("fields", [])}
    tables = {}
    for tname, rule in (role.get("table_rule_map") or {}).items():
        if rule.get("perm") == "no_perm":
            tables[tname] = {"perm": "no_perm"}
            continue
        types = cols.get(tname, {})
        rec = dict(rule.get("record_rule") or {})
        rec.pop("other_record_all_read", None)
        rec["record_operations"] = rec.get("record_operations") or None
        for key in ("edit_filter_rule_group", "read_filter_rule_group"):
            if rec.get(key):
                grp = json.loads(json.dumps(rec[key]))
                for fr in grp.get("filter_rules", []):
                    for f in fr.get("filters", []):
                        typ = types.get(f.get("field_name"), "")
                        f["field_name"] = LARK_FILTER_NAME.get(typ, f.get("field_name"))
                        f.update({"field_type": LARK_FILTER_NAME.get(typ, "User"), "field_ui_type": "",
                                  "reference_type": LARK_FILTER_NAME.get(typ, "User"), "filter_values": None,
                                  "is_invalid": False})
                rec[key] = grp
            else:
                rec.pop(key, None)
        fr = dict(rule.get("field_rule") or {})
        perms = fr.get("field_perms")
        if perms:
            perms = {k: v for k, v in perms.items() if not (v == "read" and types.get(k) in SYSTEM_COLUMN_TYPES)}
        fr = {"field_perm_mode": fr.get("field_perm_mode"), "field_perms": perms or None,
              "allow_edit_and_modify_option_fields": None, "allow_edit_and_download_file_fields": None}
        tables[tname] = {"perm": rule.get("perm"), "view_rule": rule.get("view_rule"), "record_rule": rec,
                         "field_rule": fr}
    return {"role_name": role["role_name"], "role_type": role.get("role_type", "custom_role"),
            "base_rule_map": role.get("base_rule_map"), "dashboard_rule_map": None, "table_rule_map": tables}


def main(argv):
    args = list(argv)
    for g in ("--profile", "--as", "--format"):
        while g in args:
            i = args.index(g)
            del args[i:i + 2]
    regfake.refuse_query_in_api_path(args)
    if len(args) > 1 and args[1] == os.environ.get("FAKE_UNKNOWN_FLAG"):
        flags = [a for a in args[2:] if a.startswith("--")] or ["--json"]
        print(json.dumps({"ok": False, "error": {
            "type": "validation", "subtype": "invalid_argument",
            "message": "unknown flag \"%s\" for \"lark-cli %s %s\"" % (flags[0], args[0], args[1]),
            "params": [{"name": flags[0], "reason": "unknown flag"}]}}))
        sys.exit(2)
    if args[:2] == ["auth", "check"]:
        # The shape of `auth check --json` recorded live (st5-auth-check.txt):
        # {granted, missing, ok} with no data wrapper. $FAKE_LOGIN_SCOPES lists what the login holds
        # (unset: everything asked for).
        asked = (flag(args, "--scope") or "").replace(",", " ").split()
        held = os.environ.get("FAKE_LOGIN_SCOPES")
        held = asked if held is None else held.replace(",", " ").split()
        missing = [x for x in asked if x not in held]
        print(json.dumps({"granted": [x for x in asked if x in held], "missing": missing or None, "ok": not missing}))
        sys.exit(0 if not missing else 1)
    if args[:2] == ["auth", "status"]:
        missing = bool(os.environ.get("FAKE_NO_USER_LOGIN"))
        user = ({"status": "missing", "available": False, "message": "User identity: missing (no user logged in)",
                 "hint": "run: lark-cli auth login --help"} if missing else
                {"status": "ready", "available": True, "message": "User identity: ready"})
        print(json.dumps({"appId": "cli_fakeapp0001", "brand": "lark", "defaultAs": "auto",
                          "identities": {"bot": {"status": "ready", "available": True, "message": "Bot identity: ready"},
                                         "user": user}, "identity": "bot" if missing else "user"}))
        sys.exit(0)
    if args[:2] == ["auth", "scopes"]:
        # lark-cli 1.0.97 `auth scopes` (round 2 out/s1-founder-app-scopes.json): a progress line on
        # stderr, then {appId, brand, count, tokenType, userScopes}. $FAKE_APP_SCOPES lists the app's
        # enabled user scopes (unset: every scope a login is asked for, so nothing reads as the app's);
        # $FAKE_APP_SCOPES_REFUSED answers with a refusal instead.
        if os.environ.get("FAKE_APP_SCOPES_REFUSED") == "99991672":
            # a bot's app, or a joiner's, whose list leaves out the two scopes this read needs (round 3
            # s8-hod-check-app-before.txt; the Gate bot's profile in the top-up run, T7)
            out({"type": "api_error", "code": 99991672,
                 "message": "access denied: app cli_fakeapp0001 has not applied for the required scope(s): "
                            "admin:app.info:readonly, application:application:self_manage"}, ok=False)
        if os.environ.get("FAKE_APP_SCOPES_REFUSED"):
            out({"type": "api_error", "code": 99991663, "message": "app access token invalid"}, ok=False)
        enabled = os.environ.get("FAKE_APP_SCOPES")
        enabled = (["drive:drive:readonly", "drive:drive", "wiki:wiki", "contact:contact.base:readonly"]
                   if enabled is None else enabled.replace(",", " ").split())
        sys.stderr.write("Querying app scopes...\n\n")
        print(json.dumps({"appId": "cli_fakeapp0001", "brand": "lark", "count": len(enabled),
                          "tokenType": "user", "userScopes": enabled}, indent=2))
        sys.exit(0)
    if os.environ.get("FAKE_CONTACT_SCOPE") and args[:2] == ["api", "GET"] and "/contact/v3/users/" in args[2]:
        # the live refusal (out/j-p2-read-ticket.txt, transcript:53)
        out({"type": "permission", "code": 99991679,
             "message": "unauthorized: user authorization does not cover the required scope(s): "
                        "contact:contact.base:readonly, contact:contact:access_as_app, contact:contact:readonly, "
                        "contact:contact:readonly_as_app"}, ok=False)
    if os.environ.get("FAKE_MEMBER_ADD_INVALID") and args[:2] == ["drive", "+member-add"] \
            and flag(args, "--member-id") == os.environ["FAKE_MEMBER_ADD_INVALID"]:
        # what Lark answers a share to an app without Bot (out/a-share.txt; Plan S4: 1063001)
        out({"type": "api_error", "code": 1063001, "message": "Invalid parameter"}, ok=False)
    if os.environ.get("FAKE_TABLE_LIST_503") and args[:2] == ["base", "+table-list"]:
        out({"type": "api", "message": "HTTP 503: service unavailable"}, ok=False)
    deny = [t for t in os.environ.get("FAKE_DENY_BASES", "").split(",") if t]
    token = flag(args, "--base-token") or flag(args, "--token") or ""
    if token and token in deny:
        out({"type": "permission", "message": "forbidden: no permission to access this base (fake)"}, ok=False)
    s = load()
    pbase = s["bases"].get(token)
    tree = s.get("wiki_tree") or {}
    if args[:2] == ["wiki", "+node-get"]:
        tok = flag(args, "--node-token")
        if tok not in tree:
            out({"type": "api_error", "code": 131005, "message": "node not found (fake)"}, ok=False)
        n = tree[tok]
        out({"node": {"node_token": tok, "space_id": n["space_id"], "title": n["title"],
                      "parent_node_token": n.get("parent", ""), "obj_type": n.get("obj_type", "docx"),
                      "has_child": any(v.get("parent") == tok for v in tree.values()), "owner": n.get("owner", "ou_fixture")}})
    if args[:2] == ["wiki", "+node-list"]:
        parent = flag(args, "--parent-node-token")
        if parent and parent == os.environ.get("FAKE_WIKI_LIST_FAIL"):
            out({"type": "api", "message": "HTTP 503: service unavailable"}, ok=False)
        items = [{"node_token": k, "space_id": v["space_id"], "title": v["title"], "parent_node_token": parent,
                  "obj_type": v.get("obj_type", "docx"), "has_child": any(w.get("parent") == k for w in tree.values())}
                 for k, v in tree.items() if v.get("parent") == parent and v["space_id"] == flag(args, "--space-id")]
        out({"items": items, "has_more": False})
    if args[:2] == ["drive", "+permission-get-setting"] and flag(args, "--type") == "wiki" and \
            flag(args, "--token") in os.environ.get("FAKE_WIKI_DENY_SETTING", "").split(","):
        out({"type": "permission_denied", "code": 1063002, "message": "permission denied (fake)"}, ok=False)
    if args[:2] == ["drive", "+permission-get-setting"] and os.environ.get("FAKE_DENY_SETTINGS"):
        out({"type": "permission", "message": "forbidden: full access needed to read settings (fake)"}, ok=False)
    if flag(args, "--type") == "wiki" and args[:3] == ["drive", "permission.public", "patch"]:
        node = flag(args, "--token")
        body = json.loads(flag(args, "--data"))
        n = s.setdefault("wiki_nodes", {}).setdefault(node, {"link_share_entity": "tenant_readable"})
        # Round 5 (P12, out/r9-sweep-close.txt): the Chief's close of a page another person owns answers ok
        # and changes nothing; only the page's Lark owner can change its link sharing.
        owner = (tree.get(node) or {}).get("owner")
        if not os.environ.get("FAKE_WIKI_IGNORE_CLOSE") and (not owner or owner == os.environ.get("FAKE_ME", "ou_fixture")):
            n.update(body)
        save(s)
        out({"permission_public": body})
    if flag(args, "--type") == "wiki" and args[:2] == ["drive", "+permission-get-setting"]:
        n = s.get("wiki_nodes", {}).get(flag(args, "--token"), {"link_share_entity": "tenant_readable"})
        out({"permission_public": {"link_share_entity": n["link_share_entity"]}})
    if args[:2] == ["drive", "+member-add"] and flag(args, "--type") == "bitable" and flag(args, "--member-type") == "openid":
        if pbase is None:
            out({"type": "api_error", "message": "base not found (fake)"}, ok=False)
        pbase.setdefault("person_members", {})[flag(args, "--member-id")] = flag(args, "--perm")
        save(s)
        out({"member": {"member_id": flag(args, "--member-id"), "member_type": "openid", "perm": flag(args, "--perm")}})
    if args[:2] == ["drive", "+member-list"] and flag(args, "--type") == "bitable" and pbase is not None:
        rows = [{"member_id": k, "member_type": "appid", "perm": v, "perm_type": "container"}
                for k, v in (pbase.get("members") or {}).items()]
        rows += [{"member_id": k, "member_type": "openid", "perm": v, "perm_type": "container"}
                 for k, v in (pbase.get("person_members") or {}).items()]
        out({"items": rows})
    if args[:2] == ["drive", "+member-add"] and flag(args, "--type") == "wiki":
        node = flag(args, "--token")
        perm = flag(args, "--perm")
        if os.environ.get("FAKE_WIKI_SHARE_EDIT"):
            perm = "edit"
        s.setdefault("wiki_members", {}).setdefault(node, {})[flag(args, "--member-id")] = {
            "member_id": flag(args, "--member-id"), "member_type": flag(args, "--member-type"),
            "perm": perm, "perm_type": flag(args, "--perm-type") or "container"}
        save(s)
        out({"member": s["wiki_members"][node][flag(args, "--member-id")]})
    if args[:2] == ["drive", "+member-list"] and flag(args, "--type") == "wiki":
        rows = [] if os.environ.get("FAKE_WIKI_NO_READBACK") else list(s.get("wiki_members", {}).get(flag(args, "--token"), {}).values())
        out({"items": rows})
    if args[:2] == ["api", "DELETE"] and args[2].startswith("/open-apis/drive/v1/permissions/"):
        parts = args[2].split("/")
        node, member = parts[5], parts[7]
        q = json.loads(flag(args, "--params") or "{}")
        if q.get("member_type") != "appid":
            out({"type": "api_error", "message": "fake removes appid members only"}, ok=False)
        if not os.environ.get("FAKE_IGNORE_MEMBER_REMOVE"):
            if q.get("type") == "wiki":
                s.get("wiki_members", {}).get(node, {}).pop(member, None)
            elif node in s["bases"]:
                (s["bases"][node].get("members") or {}).pop(member, None)
            else:
                out({"type": "api_error", "message": "not found (fake)"}, ok=False)
        save(s)
        out({})
    if args[:3] == ["api", "GET", "/open-apis/authen/v1/user_info"]:
        me = os.environ.get("FAKE_ME", "ou_fixture")
        out({"name": "Fixture Chief" if me == "ou_fixture" else "Fixture " + me[3:], "open_id": me,
             "union_id": "on_" + me[3:], "tenant_key": os.environ.get("FAKE_TENANT", "fixture_tenant")})
    if args[:2] == ["api", "GET"] and args[2].startswith("/open-apis/contact/v3/users/on_"):
        uid = args[2].rsplit("/", 1)[1]
        out({"user": {"open_id": "ou_" + uid[3:], "union_id": uid, "name": "Person " + uid[3:]}})
    if args[:2] == ["api", "GET"] and args[2].startswith("/open-apis/contact/v3/users/"):
        oid = args[2].rsplit("/", 1)[1]
        if oid in os.environ.get("FAKE_NO_USER", "").split(","):
            out({"type": "api_error", "message": "user not found"}, ok=False)
        if os.environ.get("FAKE_CONTACT_NO_NAME"):
            # the Chief's login reading a staff member (top-up run, out/s7-contact-read-owner.json): ok, and
            # no name at all
            out({"user": {"mobile_visible": True, "open_id": oid, "union_id": "on_" + oid[3:]}})
        out({"user": {"open_id": oid, "union_id": "on_" + oid[3:], "name": "Person " + oid[3:]}})
    base = s["bases"].get(token)
    if args[:2] == ["base", "+base-get"] and base is not None:
        out({"base": {"name": base["name"], "is_advanced": bool(base.get("is_advanced")),
                      **({"time_zone": base["time_zone"]} if base.get("time_zone") else {})}})
    if args[:2] in (["base", "+advperm-enable"], ["base", "+role-list"], ["base", "+role-get"],
                    ["base", "+role-create"]) and "--yes" in args:
        # lark-cli 1.0.97 refuses a flag a verb does not take, before any call (probed offline 2026-11-22:
        # `lark-cli base +advperm-enable --dry-run --yes`, exit 2; the Pro run, P1).
        print(json.dumps({"ok": False, "error": {
            "type": "validation", "subtype": "invalid_argument",
            "message": "unknown flag \"--yes\" for \"lark-cli base %s\"" % args[1],
            "hint": "did you mean --as? (run `lark-cli base %s --help` for all flags)" % args[1],
            "params": [{"name": "--yes", "reason": "unknown flag", "suggestions": ["--as"]}]}}))
        sys.exit(2)
    if args[:2] == ["base", "+advperm-enable"]:
        if base is None:
            out({"type": "api_error", "message": "base not found"}, ok=False)
        if os.environ.get("FAKE_FREE_PLAN"):
            out({"type": "api_error", "message": "advanced permissions need a paid plan (fake)"}, ok=False)
        base["is_advanced"] = True
        save(s)
        out({})
    if args[:2] in (["base", "+role-list"], ["base", "+role-get"], ["base", "+role-create"], ["base", "+role-update"],
                    ["base", "+role-delete"]):
        if base is None:
            out({"type": "api_error", "message": "base not found"}, ok=False)
        if not base.get("is_advanced"):
            out({"type": "api_error", "message": "advanced permissions are off"}, ok=False)
        roles = base.setdefault("roles", {})
        if args[1] == "+role-list":
            # The live shape (the Pro run, o9-role-list.json): data.data a JSON string whose
            # base_roles is a list of JSON strings, Lark's own Reader and Editor listed after the custom ones.
            # $FAKE_ROLE_OLD_SHAPE answers the shape this fake used before round 5 ({roles: [...]}).
            listed = [{"role_id": k, "role_name": v["role_name"], "role_type": v.get("role_type", "custom_role")}
                      for k, v in roles.items()]
            if os.environ.get("FAKE_ROLE_OLD_SHAPE"):
                out({"roles": listed})
            if os.environ.get("FAKE_ROLE_LIST_EMPTY"):
                out({"data": json.dumps({"base_roles": [], "total": 0})})
            listed += [{"role_id": "rolReader01", "role_name": "Reader", "role_type": "reader"},
                       {"role_id": "rolEditor01", "role_name": "Editor", "role_type": "editor"}]
            out({"data": json.dumps({"base_roles": [json.dumps(r) for r in listed], "total": len(listed)})})
        if args[1] == "+role-get":
            r = roles.get(flag(args, "--role-id"))
            if r is None:
                out({"type": "api_error", "message": "role not found"}, ok=False)
            if os.environ.get("FAKE_ROLE_OLD_SHAPE"):
                out({"role": dict(r, role_id=flag(args, "--role-id"))})
            out({"data": json.dumps(dict(live_role(base, r), role_id=flag(args, "--role-id")))})
        if args[1] == "+role-delete":
            out({"type": "api_error", "message": "this fake deletes no role"}, ok=False)
        body = json.loads(flag(args, "--json"))
        if args[1] == "+role-create":
            rid = new_id(s, "rol")
            if not os.environ.get("FAKE_IGNORE_ROLE_WRITE"):
                roles[rid] = body
            save(s)
            out({"data": json.dumps({"role_id": rid, "role_name": body["role_name"]})})
        if "--yes" not in args:
            out({"type": "confirmation_required", "message": "high-risk write needs --yes"}, ok=False)
        r = roles.get(flag(args, "--role-id"))
        if r is None:
            out({"type": "api_error", "message": "role not found"}, ok=False)
        if not os.environ.get("FAKE_IGNORE_ROLE_WRITE"):
            for k, v in body.items():
                if k == "table_rule_map":
                    r.setdefault(k, {}).update(v)
                else:
                    r[k] = v
        save(s)
        out({})
    regfake.main(argv)


if __name__ == "__main__":
    main(sys.argv[1:])
