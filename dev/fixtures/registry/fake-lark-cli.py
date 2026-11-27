#!/usr/bin/env python3
"""A stand-in for lark-cli, for dev/registry-accept.py Part B only.

It answers the few verbs registry.py uses, with the envelopes lark-cli 1.0.97
really returned on 2026-11-12 (free test org, profile hcos-founder):
  +table-list   data.tables[{id, name, records_count, rev}], data.total
  +field-list   data.fields[{id, name, type, description, ...}] (flat, no property)
  +record-list  data.data (matrix), data.fields (names), data.record_id_list;
                $FAKE_URL_AS_MARKDOWN reads a url cell back as '[url](url)', as
                Lark does for a url-style text cell (step 23 F8);
                $FAKE_DATETIME_ISO reads a datetime written as epoch ms back
                as ISO text at +08:00, as Lark did (step 23 round 5, P9).
  permission    v1 patch/get carry link_share_entity, external_access,
                share_entity; +permission-get-setting answers in the v2 shape
                (external_access_entity, manage_collaborator_entity), mapped
                the way the 2026-11-13 live run showed: external_access false
                -> 'closed', share_entity only_full_access ->
                'collaborator_full_access', security_entity only_full_access
                -> copy_entity and security_entity 'only_full_access'.
  +view-list    data.views[{id, name, type}]; a table has a "Grid" view unless
                the state names its views. $FAKE_DEFAULT_VIEW_NAME gives every
                table made from then on one view of that name instead, as
                Lark does for a table made through the API (seen: グリッド).
  +view-rename  --table-id --view-id (id or name) --name; renames that view.
                $FAKE_IGNORE_VIEW_RENAME answers ok and changes nothing, to
                test the read-back. Envelope not live-verified.
  +field-update full PUT of one field (id kept).
  +member-add  --token --type bitable --member-type appid --member-id --perm
                --yes; one grant per call, a second call overwrites the first
                (as live on 2026-11-14). $FAKE_IGNORE_MEMBER_ADD answers ok
                and changes nothing, to test the read-back.
                $FAKE_MEMBER_ADD_NO_DOWNGRADE answers ok to a lower perm than
                the app holds and keeps the higher one, as Lark did in the
                attach check (2026-11-23, finding 1: create only raises).
  +member-list  data.items[{member_id, member_type, perm, perm_type}].
  +table-delete needs --yes; refuses the last table of a Base (added for
                Station 6's remove-default-table; envelope not live-verified).
  new Bases are born link_share_entity tenant_readable, external access open,
  share_entity anyone; Lark's default table is named "Table".
  api GET /open-apis/authen/v1/user_info  data.tenant_key, data.name
  api <method> <path?query>  refused as lark-cli 1.0.97 refuses it (exit 2,
                "path must not contain a query string or fragment"); queries
                go in --params (step 23, ruling R1).
State lives in the JSON file named by $FAKE_LARK_STATE. Nothing here talks to
a network. $FAKE_FAIL_BASE_CREATE=N makes the Nth +base-create of this state
refuse, to test what create leaves behind.
$FAKE_APPROVAL_KEEP_LAST makes +record-upsert keep only the last line of an
Approval cell (step 23 F2, to test the read-back); $FAKE_DROP_FIELD=<column>
makes it answer ok and not keep that column.
$FAKE_REFUSE_TIME_ZONE makes the Base v3 PATCH refuse; $FAKE_IGNORE_TIME_ZONE
makes it answer ok but change nothing, to test the read-back.
"""
import json
import os
import sys

STATE = os.environ.get("FAKE_LARK_STATE", "fake-lark.json")
DEFAULT_TABLE = [("Text", "text"), ("Attachment", "attachment"),
                 ("Single option", "select"), ("Date", "datetime")]


def load():
    if os.path.exists(STATE):
        with open(STATE) as fh:
            return json.load(fh)
    return {"seq": 0, "bases": {}}


def save(s):
    with open(STATE, "w") as fh:
        json.dump(s, fh)


def new_id(s, prefix):
    s["seq"] += 1
    return "%s%06d" % (prefix, s["seq"])


def out(data, ok=True):
    print(json.dumps({"ok": True, "identity": "user", "data": data} if ok else
                     {"ok": False, "identity": "user", "error": data}))
    sys.exit(0 if ok else 1)


def flag(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def add_fields(s, table, payloads):
    created = []
    for p in payloads:
        if any(f["name"] == p["name"] for f in table["fields"]):
            out({"type": "api_error", "message": "field name exists: %s" % p["name"]}, ok=False)
        f = dict(p)
        f["id"] = new_id(s, "fld")
        table["fields"].append(f)
        created.append(f)
    return created


def new_table(s, base, name, payloads):
    tid = new_id(s, "tbl")
    base["tables"][tid] = {"name": name, "fields": [], "records": {}}
    if os.environ.get("FAKE_DEFAULT_VIEW_NAME"):
        base["tables"][tid]["views"] = [{"id": new_id(s, "vew"), "name": os.environ["FAKE_DEFAULT_VIEW_NAME"],
                                         "type": "grid"}]
    add_fields(s, base["tables"][tid], payloads)
    return tid


def refuse_query_in_api_path(args):
    """lark-cli 1.0.97's own refusal of a query string or fragment in an api path (exit 2).

    Recorded live in step 23 (g-dbg-members.txt); the
    query belongs in --params (ruling R1).
    """
    if args[:1] == ["api"] and len(args) > 2 and ("?" in args[2] or "#" in args[2]):
        print(json.dumps({"ok": False, "identity": "user", "error": {
            "type": "validation", "subtype": "invalid_argument",
            "message": "path must not contain a query string or fragment",
            "hint": "pass query parameters with --params and omit URL fragments", "param": "path"}}))
        sys.exit(2)


def main(argv):
    args = [a for a in argv]
    for g in ("--profile", "--as", "--format"):
        while g in args:
            i = args.index(g)
            del args[i:i + 2]
    refuse_query_in_api_path(args)
    s = load()
    if args[:3] == ["api", "GET", "/open-apis/authen/v1/user_info"]:
        out({"name": "Fixture Chief", "open_id": "ou_fixture", "tenant_key": "fixture_tenant"})
    if args[:2] == ["base", "+base-create"]:
        s["creates"] = s.get("creates", 0) + 1
        if str(s["creates"]) == os.environ.get("FAKE_FAIL_BASE_CREATE"):
            save(s)
            out({"type": "api_error", "message": "fake refusal of base-create #%d" % s["creates"]}, ok=False)
        token = new_id(s, "bas")
        base = {"name": flag(args, "--name"), "link_share_entity": "tenant_readable",
                "external_access": True, "share_entity": "anyone",
                "security_entity": "anyone_can_view", "tables": {}}
        if flag(args, "--time-zone"):
            base["time_zone"] = flag(args, "--time-zone")
        s["bases"][token] = base
        if "--table-name" in args:
            new_table(s, base, flag(args, "--table-name"), json.loads(flag(args, "--fields")))
        else:
            new_table(s, base, "Table", [{"name": n, "type": t} for n, t in DEFAULT_TABLE])
        save(s)
        out({"base": {"base_token": token, "name": base["name"], "url": "https://fake/base/" + token}})
    if args[:2] == ["api", "PATCH"] and args[2].startswith("/open-apis/base/v3/bases/"):
        token = args[2].rsplit("/", 1)[1]
        if token not in s["bases"]:
            out({"type": "api_error", "message": "base not found"}, ok=False)
        if os.environ.get("FAKE_REFUSE_TIME_ZONE"):
            out({"type": "api_error", "message": "fake refusal of the time zone change"}, ok=False)
        body = json.loads(flag(args, "--data"))
        if os.environ.get("FAKE_IGNORE_TIME_ZONE") is None:
            s["bases"][token]["time_zone"] = body["time_zone"]
        save(s)
        out({"base_token": token, "revision": 1, "time_zone": body["time_zone"]})
    base = s["bases"].get(flag(args, "--base-token") or flag(args, "--token") or "")
    if base is None:
        out({"type": "api_error", "message": "base not found"}, ok=False)
    if args[:2] == ["base", "+base-get"]:
        b = {"name": base["name"]}
        if base.get("time_zone"):
            b["time_zone"] = base["time_zone"]
        out({"base": b})
    if args[:2] == ["base", "+table-list"]:
        tables = [{"id": k, "name": v["name"], "records_count": len(v["records"]), "rev": 0}
                  for k, v in base["tables"].items()]
        out({"tables": tables, "total": len(tables)})
    if args[:2] == ["base", "+table-create"]:
        tid = new_table(s, base, flag(args, "--name"), json.loads(flag(args, "--fields")))
        save(s)
        out({"table": {"id": tid, "name": flag(args, "--name")}})
    tid = flag(args, "--table-id")
    table = base["tables"].get(tid) if tid else None
    if args[:2] == ["base", "+table-delete"]:
        if "--yes" not in args:
            out({"type": "confirmation_required", "message": "high-risk write needs --yes"}, ok=False)
        if table is None:
            out({"type": "api_error", "message": "table not found"}, ok=False)
        if len(base["tables"]) < 2:
            out({"type": "api_error", "message": "a base keeps at least one table"}, ok=False)
        del base["tables"][tid]
        save(s)
        out({"deleted": True, "table_id": tid})
    if args[0] == "base" and table is None:
        out({"type": "api_error", "message": "table not found"}, ok=False)
    if args[:2] == ["base", "+field-list"]:
        out({"fields": table["fields"], "total": len(table["fields"])})
    if args[:2] == ["base", "+view-list"]:
        views = table.get("views") or [{"id": "vew0", "name": "Grid", "type": "grid"}]
        out({"views": views, "total": len(views)})
    if args[:2] == ["base", "+view-rename"]:
        views = table.setdefault("views", [{"id": "vew0", "name": "Grid", "type": "grid"}])
        want = flag(args, "--view-id")
        v = next((x for x in views if want in (x["id"], x["name"])), None)
        if v is None:
            out({"type": "api_error", "message": "view not found"}, ok=False)
        if not os.environ.get("FAKE_IGNORE_VIEW_RENAME"):
            v["name"] = flag(args, "--name")
        save(s)
        out({"view": dict(v)})
    if args[:2] == ["base", "+field-create"]:
        payload = json.loads(flag(args, "--json"))
        created = add_fields(s, table, payload if isinstance(payload, list) else [payload])
        save(s)
        out({"created": created, "total": len(created)})
    if args[:2] == ["base", "+field-update"]:
        if "--yes" not in args:
            out({"type": "confirmation_required", "message": "high-risk write needs --yes"}, ok=False)
        key = flag(args, "--field-id")
        f = next((f for f in table["fields"] if key in (f["id"], f["name"])), None)
        if f is None:
            out({"type": "api_error", "message": "field not found"}, ok=False)
        body = json.loads(flag(args, "--json"))
        fid = f["id"]
        f.clear()
        f.update(body)
        f["id"] = fid
        save(s)
        out({"field": f})
    if args[:2] == ["base", "+record-upsert"]:
        values = json.loads(flag(args, "--json"))
        if os.environ.get("FAKE_APPROVAL_KEEP_LAST") and "\n" in (values.get("Approval") or ""):
            # a write that loses all but the last Approval line, to test the read-back (step 23 F2)
            values["Approval"] = values["Approval"].splitlines()[-1]
        if os.environ.get("FAKE_DROP_FIELD"):
            values.pop(os.environ["FAKE_DROP_FIELD"], None)  # a write Lark answers ok and does not keep
        rid = flag(args, "--record-id") or new_id(s, "rec")
        table["records"].setdefault(rid, {}).update(values)
        save(s)
        out({"record": {"record_id_list": [rid]}})
    if args[:2] == ["base", "+record-list"]:
        names = [f["name"] for f in table["fields"]]
        ids = list(table["records"])
        offset = int(flag(args, "--offset", "0"))
        limit = int(flag(args, "--limit", "100"))
        page = ids[offset:offset + limit]
        matrix = [[table["records"][r].get(n) for n in names] for r in page]
        if os.environ.get("FAKE_URL_AS_MARKDOWN"):
            # Lark reads a url typed into a url-style text cell back as a
            # markdown link (step 23, out/o7-brain-add.txt).
            matrix = [[("[%s](%s)" % (v, v)) if isinstance(v, str) and v.startswith(("http://", "https://")) else v
                       for v in row] for row in matrix]
        if os.environ.get("FAKE_DATETIME_ISO"):
            # Lark reads a date-and-time cell written as epoch ms back as ISO text in the Base's zone
            # (the Pro run, s8-problem-row.json: '2026-11-22T14:41:31.163+08:00'; step 23 round 5, P9).
            import datetime as _dt
            kinds = [f.get("type") for f in table["fields"]]
            zone = _dt.timezone(_dt.timedelta(hours=8))

            def iso(v):
                when = _dt.datetime.fromtimestamp(v / 1000, zone)
                return when.strftime("%Y-%m-%dT%H:%M:%S.") + "%03d+08:00" % (v % 1000)
            matrix = [[iso(v) if kinds[i] == "datetime" and isinstance(v, int) and not isinstance(v, bool) and v > 10 ** 11
                       else v for i, v in enumerate(row)] for row in matrix]
        out({"data": matrix, "fields": names, "record_id_list": page,
             "has_more": offset + limit < len(ids)})
    if args[:2] == ["drive", "+member-add"]:
        if "--yes" not in args:
            out({"type": "confirmation_required", "message": "high-risk write needs --yes"}, ok=False)
        if flag(args, "--type") != "bitable" or flag(args, "--member-type") != "appid":
            out({"type": "api_error", "message": "fake knows only --type bitable --member-type appid"}, ok=False)
        rank = {"view": 1, "edit": 2, "full_access": 3}
        held = (base.get("members") or {}).get(flag(args, "--member-id"))
        lower = held is not None and rank.get(flag(args, "--perm"), 0) < rank.get(held, 0)
        if os.environ.get("FAKE_IGNORE_MEMBER_ADD") is None and not (lower and os.environ.get("FAKE_MEMBER_ADD_NO_DOWNGRADE")):
            base.setdefault("members", {})[flag(args, "--member-id")] = flag(args, "--perm")
        save(s)
        out({"member": {"member_id": flag(args, "--member-id"), "member_type": "appid",
                        "perm": flag(args, "--perm")}})
    if args[:2] == ["drive", "+member-list"]:
        out({"items": [{"member_id": k, "member_type": "appid", "perm": v, "perm_type": "container"}
                       for k, v in (base.get("members") or {}).items()]})
    if args[:3] == ["drive", "permission.public", "patch"]:
        if "--yes" not in args:
            out({"type": "confirmation_required", "message": "high-risk write needs --yes"}, ok=False)
        body = json.loads(flag(args, "--data"))
        for k in ("link_share_entity", "external_access", "share_entity", "security_entity"):
            if k in body:
                base[k] = body[k]
        save(s)
        out({"permission_public": {k: base[k] for k in body}})
    if args[:3] == ["drive", "permission.public", "get"]:
        out({"permission_public": {"link_share_entity": base["link_share_entity"],
                                   "external_access": base["external_access"],
                                   "invite_external": base["external_access"],
                                   "share_entity": base["share_entity"],
                                   "security_entity": base["security_entity"]}})
    if args[:2] == ["drive", "+permission-get-setting"]:
        out({"permission_public": {
            "link_share_entity": base["link_share_entity"],
            "external_access_entity": "open" if base["external_access"] else "closed",
            "manage_collaborator_entity": "collaborator_full_access"
            if base["share_entity"] == "only_full_access" else "collaborator_can_view",
            "share_entity": "same_tenant" if base["share_entity"] == "only_full_access" else "anyone",
            "copy_entity": base["security_entity"], "security_entity": base["security_entity"]}})
    out({"type": "fake", "message": "fake lark-cli does not know: %s" % " ".join(args[:3])}, ok=False)


if __name__ == "__main__":
    main(sys.argv[1:])
