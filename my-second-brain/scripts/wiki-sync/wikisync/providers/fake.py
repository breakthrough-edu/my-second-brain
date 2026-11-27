"""Fake adapter for tests: nodes live in memory, optionally mirrored on disk.

With ``dir`` set, every overwrite also writes ``<dir>/<node_token>.xml`` and
the node table is persisted to ``<dir>/state.json`` so separate CLI runs
against the same directory see the same wiki.

It models the Lark behaviour the company layer depends on:

- every new node is born with link sharing ``tenant_readable`` (Lark's
  default, seen twice on a real tenant), whatever its parent says;
- the pusher (``self_id``) owns what it creates; once the Lark owner is
  someone else the pusher keeps edit but reading or changing link sharing,
  and transferring the owner again, are refused (``1063002``);
- a node can be seeded with any owner and with the pusher holding edit,
  view or nothing, for the leaver's frozen subtree in ``adopt`` tests;
- registry tables are plain lists of row dicts.

Switches for failure tests: ``fail_read_back`` (stale content comes back),
``ignore_sharing_patch`` (the close call succeeds but changes nothing),
``hide_owner`` (node reads carry no owner), ``share_needs_owner`` (only the
Lark owner may add an app).
"""
import json
import os

from . import Provider, ProviderError

SELF_ID = "ou_fake_self"
LARK_DEFAULT_SHARING = "tenant_readable"


class FakeProvider(Provider):
    name = "fake"

    def __init__(self, manifest, log=None, dir=None, fail_read_back=False, self_id=SELF_ID,
                 **_ignored):
        Provider.__init__(self, manifest, log)
        self.dir = dir
        self.self_id = self_id
        self.fail_read_back = fail_read_back
        self.ignore_sharing_patch = False
        self.hide_owner = False
        self.share_needs_owner = False
        self.nodes = {}  # token -> {title, parent, content, url, sharing, owner, self_perm, members}
        self.registry = {}  # table name -> [row dicts]
        self.counter = 0
        self.calls = []  # (verb, token or title) in call order
        if self.dir:
            if not os.path.isdir(self.dir):
                os.makedirs(self.dir)
            self._load_state()

    # [state on disk]

    def _state_path(self):
        return os.path.join(self.dir, "state.json")

    def _load_state(self):
        path = self._state_path()
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                state = json.load(fh)
            self.nodes = state.get("nodes", {})
            self.counter = state.get("counter", 0)
            self.registry = state.get("registry", {})

    def _save_state(self):
        if not self.dir:
            return
        with open(self._state_path(), "w", encoding="utf-8") as fh:
            json.dump({"nodes": self.nodes, "counter": self.counter, "registry": self.registry},
                      fh, ensure_ascii=False, indent=1, sort_keys=True)

    # [seeding, for tests]

    def seed_node(self, title, parent=None, owner=None, self_perm="edit", sharing="closed",
                  content=""):
        """Add a node someone else made (a Chief-made root, a leaver's page)."""
        self.counter += 1
        token = "seed%04d" % self.counter
        self.nodes[token] = {"title": title, "parent": parent or "", "content": content,
                             "url": self.page_url(token), "sharing": sharing,
                             "owner": owner or self.self_id, "self_perm": self_perm,
                             "members": {}}
        self._save_state()
        return token

    # [adapter hooks]

    def do_create_node(self, title, parent_token):
        if parent_token:
            self._need(parent_token, "edit")
        self.counter += 1
        token = "fake%04d" % self.counter
        url = self.page_url(token)
        self.nodes[token] = {"title": title, "parent": parent_token or "", "content": "",
                             "url": url, "sharing": LARK_DEFAULT_SHARING, "owner": self.self_id,
                             "self_perm": "full_access", "members": {}}
        self.calls.append(("create", title))
        self._save_state()
        return {"node_token": token, "obj_token": "obj" + token, "url": url}

    def do_overwrite(self, node_token, url, xml):
        node = self._need(node_token, "edit")
        node["content"] = xml
        self.calls.append(("overwrite", node_token))
        if self.dir:
            with open(os.path.join(self.dir, node_token + ".xml"), "w", encoding="utf-8") as fh:
                fh.write(xml)
        self._save_state()

    def do_read_back(self, node_token, url):
        node = self._need(node_token, "view")
        self.calls.append(("read_back", node_token))
        if self.fail_read_back:
            return "<p>stale content, the fetch did not return what was written</p>"
        return node["content"]

    def do_delete(self, node_token):
        self._node(node_token)
        doomed = [node_token] + self._descendants(node_token)
        for t in doomed:
            self.nodes.pop(t, None)
            if self.dir:
                path = os.path.join(self.dir, t + ".xml")
                if os.path.isfile(path):
                    os.remove(path)
        self.calls.append(("delete", node_token))
        self._save_state()

    def do_rename(self, node_token, url, title):
        self._need(node_token, "edit")["title"] = title
        self.calls.append(("rename", node_token))
        self._save_state()

    def do_resolve(self, node_token):
        node = self._need(node_token, "view")
        return {"url": node["url"], "title": node["title"], "obj_type": "docx",
                "node_token": node_token, "parent": node["parent"],
                "owner": "" if self.hide_owner else node["owner"],
                "has_child": bool(self.do_children(node_token))}

    def do_close_link_sharing(self, node_token):
        node = self._owner_only(node_token)
        self.calls.append(("close_sharing", node_token))
        if not self.ignore_sharing_patch:
            node["sharing"] = "closed"
        self._save_state()

    def do_read_link_sharing(self, node_token):
        node = self._owner_only(node_token)
        self.calls.append(("read_sharing", node_token))
        return node["sharing"]

    def do_transfer_owner(self, node_token, open_id):
        node = self._owner_only(node_token)
        node["owner"] = open_id
        node["self_perm"] = "edit"
        self.calls.append(("transfer", node_token))
        self._save_state()

    def do_move(self, node_token, parent_token):
        node = self._need(node_token, "edit")
        self._need(parent_token, "edit")
        if parent_token == node_token or parent_token in self._descendants(node_token):
            raise ProviderError("cannot move a node under itself")
        node["parent"] = parent_token
        self.calls.append(("move", node_token))
        self._save_state()

    def do_share_app(self, node_token, app_id, perm):
        if self.share_needs_owner:
            node = self._owner_only(node_token)
        else:
            node = self._need(node_token, "edit")
        node["members"][app_id] = perm
        self.calls.append(("share_app", node_token))
        self._save_state()

    def do_unshare_app(self, node_token, app_id):
        if self.share_needs_owner:
            node = self._owner_only(node_token)
        else:
            node = self._need(node_token, "edit")
        node["members"].pop(app_id, None)
        self.calls.append(("unshare_app", node_token))
        self._save_state()

    def do_app_members(self, node_token):
        return sorted(self._need(node_token, "view")["members"])

    def do_children(self, node_token):
        return sorted(t for t, n in self.nodes.items() if n["parent"] == node_token)

    def do_registry_rows(self, base_token, table_name):
        if table_name not in self.registry:
            raise ProviderError("no table %r in Base %s" % (table_name, base_token))
        return [dict(r) for r in self.registry[table_name]]

    # [helpers]

    def _node(self, token):
        if token not in self.nodes:
            raise ProviderError("node does not exist: %s" % token)
        return self.nodes[token]

    def _perm(self, node):
        if node["owner"] == self.self_id:
            return "full_access"
        return node.get("self_perm", "none")

    def _need(self, token, level):
        node = self._node(token)
        have = self._perm(node)
        order = {"none": 0, "view": 1, "edit": 2, "full_access": 3}
        if order.get(have, 0) < order[level]:
            raise ProviderError("131006 permission denied on %s" % token, denied=True)
        return node

    def _owner_only(self, token):
        node = self._node(token)
        if node["owner"] != self.self_id:
            raise ProviderError("1063002 only the owner may do this on %s" % token, denied=True)
        return node

    def _descendants(self, token):
        out = []
        for t, node in self.nodes.items():
            if node["parent"] == token:
                out.append(t)
                out.extend(self._descendants(t))
        return out

    def calls_of(self, verb):
        return [c for c in self.calls if c[0] == verb]

    def ancestors(self, token):
        """Titles from the node's parent up to the top, nearest first."""
        out = []
        parent = self._node(token)["parent"]
        while parent:
            node = self._node(parent)
            out.append(node["title"])
            parent = node["parent"]
        return out
