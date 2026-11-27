"""Provider abstraction: what a wiki backend must offer, plus the registry.

Every write goes through the public methods of ``Provider``, which log one
line to stderr (what, which page) and then call the adapter's ``do_*``
method. Adapters raise ``ProviderError``; ``fatal`` marks the class of error
that should stop a push (binary missing, not logged in, command refused),
``denied`` marks a permission refusal on one node (for example reading the
link sharing of a page whose Lark owner is now the Chief's account).

There is deliberately no public delete: a wiki page is deleted only by the
Chief, by hand. The adapters keep ``do_delete`` for tests
and for nothing else; no CLI path calls it.
"""
import sys


class ProviderError(Exception):
    def __init__(self, message, fatal=False, denied=False, code=""):
        Exception.__init__(self, message)
        self.fatal = fatal
        self.denied = denied
        self.code = str(code or "")  # Lark's own code, when Lark answered one


class Provider(object):
    name = "base"

    def __init__(self, manifest, log=None):
        self.manifest = manifest
        self._log = log or _stderr_log

    # [public, logged]

    def create_node(self, title, parent_token=None):
        """Create a docx node. Returns {node_token, obj_token, url}."""
        self._log("create node %r under %s" % (title, parent_token or "space root"))
        return self.do_create_node(title, parent_token)

    def overwrite(self, node_token, url, xml):
        self._log("overwrite %s" % (url or node_token))
        return self.do_overwrite(node_token, url, xml)

    def rename(self, node_token, url, title):
        self._log("rename %s to %r" % (url or node_token, title))
        return self.do_rename(node_token, url, title)

    def close_link_sharing(self, node_token):
        """Set link sharing to closed ("only collaborators")."""
        self._log("close link sharing on %s" % node_token)
        return self.do_close_link_sharing(node_token)

    def transfer_owner(self, node_token, open_id):
        """Make ``open_id`` the Lark owner; the pusher keeps edit."""
        self._log("transfer Lark owner of %s to the Chief's account" % node_token)
        return self.do_transfer_owner(node_token, open_id)

    def move(self, node_token, parent_token):
        """Re-parent a node; its tokens and url stay (tested on a real tenant)."""
        self._log("move %s under %s" % (node_token, parent_token))
        return self.do_move(node_token, parent_token)

    def share_app(self, node_token, app_id, perm):
        """Share a node and everything under it (container) with an app."""
        self._log("share %s with app %s (%s, this page and its sub-pages)" % (node_token, app_id, perm))
        return self.do_share_app(node_token, app_id, perm)

    def unshare_app(self, node_token, app_id):
        """Remove an app that was shared on this node directly."""
        self._log("remove app %s from %s" % (app_id, node_token))
        return self.do_unshare_app(node_token, app_id)

    # [public, read only]

    def read_back(self, node_token, url):
        """Return the page content as XML text."""
        return self.do_read_back(node_token, url)

    def resolve(self, node_token):
        """Return {url, title, obj_type, node_token, parent, owner, has_child} for a node."""
        return self.do_resolve(node_token)

    def read_link_sharing(self, node_token):
        """Return the link sharing setting, e.g. "closed" or "tenant_readable"."""
        return self.do_read_link_sharing(node_token)

    def app_members(self, node_token):
        """Return the app ids shared on this node directly (not inherited)."""
        return self.do_app_members(node_token)

    def children(self, node_token):
        """Return the node tokens directly under a node."""
        return self.do_children(node_token)

    def registry_rows(self, base_token, table_name):
        """Return the rows of one registry table as dicts {field name: value}."""
        return self.do_registry_rows(base_token, table_name)

    def page_url(self, node_token):
        base = (self.manifest.base_url or "").rstrip("/")
        return "%s/wiki/%s" % (base, node_token)

    # [adapter hooks]

    def do_create_node(self, title, parent_token):
        raise NotImplementedError

    def do_overwrite(self, node_token, url, xml):
        raise NotImplementedError

    def do_read_back(self, node_token, url):
        raise NotImplementedError

    def do_delete(self, node_token):
        raise NotImplementedError

    def do_rename(self, node_token, url, title):
        raise NotImplementedError

    def do_resolve(self, node_token):
        raise NotImplementedError

    def do_close_link_sharing(self, node_token):
        raise NotImplementedError

    def do_read_link_sharing(self, node_token):
        raise NotImplementedError

    def do_transfer_owner(self, node_token, open_id):
        raise NotImplementedError

    def do_move(self, node_token, parent_token):
        raise NotImplementedError

    def do_share_app(self, node_token, app_id, perm):
        raise NotImplementedError

    def do_unshare_app(self, node_token, app_id):
        raise NotImplementedError

    def do_app_members(self, node_token):
        raise NotImplementedError

    def do_children(self, node_token):
        raise NotImplementedError

    def do_registry_rows(self, base_token, table_name):
        raise NotImplementedError


def _stderr_log(message):
    sys.stderr.write("wiki-sync: %s\n" % message)
    sys.stderr.flush()


def get_provider(name, manifest, **kwargs):
    """Instantiate a provider by name. Imports lazily to keep startup light."""
    if name == "lark":
        from .lark import LarkProvider
        return LarkProvider(manifest, **kwargs)
    if name == "fake":
        from .fake import FakeProvider
        return FakeProvider(manifest, **kwargs)
    raise ProviderError("unknown provider: %s" % name, fatal=True)


PROVIDER_NAMES = ("lark", "fake")
