"""Lark adapter: wraps lark-cli (verified against lark-cli 1.0.97).

The verbs added in 0.2 (link sharing, owner transfer, move, app share,
children, registry rows) follow the shapes first tested by hand on a real
tenant and the lark-cli references; they have since run from this module
against real tenants.

Every call runs ``<lark_bin> ... --profile <lark_profile> --as user --format
json``. The profile is the manifest's ``lark_profile`` (recorded by ``init
--profile``); without one the adapter refuses before any call, because a call
without ``--profile`` acts as whichever login is active on this computer, which
may be another company. Success is the
envelope's ``ok == true``; the error envelope goes to stderr with a non-zero
exit code (see lark-shared-output-contract). No secrets are printed: only the
command verb and the page are logged.
"""
import json
import os
import importlib.util
import re
import shutil
import subprocess
import tempfile

from . import Provider, ProviderError

# Warning that lark-cli raises on the first overwrite into a fresh empty node
# ("no document changes"); the content lands and the revision moves, so it
# is noise and not reported.
NOISE_DEGRADE_CODES = ("1011",)

# Codes that mean "this identity may not do that to this node": 131006 is
# the wiki's permission_denied; 1063002 is what Lark answers the page author
# who asks for, or changes, link sharing on a page whose Lark owner is now
# the Chief's account (seen on a real tenant); 91403 is Drive's.
DENIED_CODES = ("131006", "1063002", "91403")


class LarkProvider(Provider):
    name = "lark"

    def __init__(self, manifest, log=None, **_ignored):
        Provider.__init__(self, manifest, log)
        self.bin = manifest.lark_bin or "lark-cli"
        self.profile = (getattr(manifest, "lark_profile", "") or "").strip()

    # [subprocess plumbing]

    def _run(self, args, cwd=None):
        if not self.profile:
            raise ProviderError(
                "this vault's wiki-sync manifest names no lark-cli profile, so a call would act as "
                "whichever login is active on this computer, which may be another company; nothing "
                "was sent. Next: record this company's profile once with `wikisync.py set-profile "
                "<vault> --profile <the lark_profile in 99_Meta/bootstrap-progress.md>`, then run "
                "this again.", fatal=True)
        cmd = [self.bin] + list(args) + ["--profile", self.profile, "--as", "user", "--format", "json"]
        try:
            proc = subprocess.run(
                cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                universal_newlines=True)
        except FileNotFoundError:
            raise ProviderError(
                "lark binary not found: %s (set lark_bin in the manifest)" % self.bin,
                fatal=True)
        except OSError as exc:
            raise ProviderError("cannot run %s: %s" % (self.bin, exc), fatal=True)

        envelope = _parse_json(proc.stdout) or _parse_json(proc.stderr)
        if proc.returncode == 0 and envelope and envelope.get("ok") is True:
            return envelope.get("data") or {}

        err = (envelope or {}).get("error") or {}
        etype = err.get("type") or ""
        message = err.get("message") or (proc.stderr or proc.stdout or "").strip()[:400]
        hint = err.get("hint") or ""
        fatal = etype in ("authorization", "auth", "authentication") or (
            "login" in message.lower() or "unauthorized" in message.lower())
        code = str(err.get("code") or "")
        blob = " ".join([code, etype, message]).lower()
        denied = any(c in blob for c in DENIED_CODES) or "permission_denied" in blob or (
            "permission" in blob and ("denied" in blob or "no permission" in blob))
        if denied:
            fatal = False
        text = "lark-cli %s failed" % " ".join(args[:2])
        if etype:
            text += " (%s)" % etype
        if message:
            text += ": %s" % message
        if hint:
            text += " [hint: %s]" % hint
        if code:
            text += " (Lark code %s)" % code
        scopes = missing_scopes(" ".join([code, message, hint]))
        if scopes and not denied:
            # A missing scope never clears by waiting: name it and
            # the login's whole line: a re-login that grants
            # anything new replaces the login's grants, so it asks for everything.
            fatal = True
            text += (" Next: the login of profile %s lacks %s; log in again with the login's whole line "
                     "(never the missing scope alone: a re-login that grants anything new replaces the "
                     "login's grants): %s (then --device-code), and run this again." % (
                         self.profile, ", ".join(scopes), whole_login_line(self.profile, scopes)))
        raise ProviderError(text, fatal=fatal, denied=denied, code=code)

    # [adapter hooks]

    def do_create_node(self, title, parent_token):
        args = ["wiki", "+node-create", "--title", title]
        if parent_token:
            args += ["--parent-node-token", parent_token]
        else:
            args += ["--space-id", str(self.manifest.space_id)]
        data = self._run(args)
        token = data.get("node_token")
        if not token:
            raise ProviderError("node-create returned no node_token")
        return {
            "node_token": token,
            "obj_token": data.get("obj_token", ""),
            "url": self.page_url(token),
        }

    def do_overwrite(self, node_token, url, xml):
        url = url or self.page_url(node_token)
        tmpdir = tempfile.mkdtemp(prefix="wikisync-")
        try:
            with open(os.path.join(tmpdir, "page.xml"), "w", encoding="utf-8") as fh:
                fh.write(xml)
            # The @file path must be relative to the cwd: absolute paths are
            # refused as unsafe, hence the temp dir as working directory.
            data = self._run([
                "docs", "+update", "--doc", url, "--command", "overwrite",
                "--doc-format", "xml", "--content", "@./page.xml",
            ], cwd=tmpdir)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
        result = data.get("result")
        if result == "failed":
            raise ProviderError("overwrite of %s reported result=failed" % url)
        real_warnings = 0
        for warning in data.get("warnings") or []:
            if _is_noise(warning):
                continue
            real_warnings += 1
            text = warning if isinstance(warning, str) else json.dumps(warning, ensure_ascii=False)
            self._log("warning on %s: %s" % (url, text[:300]))
        # The first overwrite into a freshly created (empty) node comes back as
        # partial_success with only the 1011 noise attached; that is not a
        # failure, and the read-back decides anyway. Only say so when a real
        # warning came with it.
        if result == "partial_success" and real_warnings:
            self._log("overwrite of %s was partial_success; read-back decides" % url)

    def do_read_back(self, node_token, url):
        url = url or self.page_url(node_token)
        data = self._run(["docs", "+fetch", "--doc", url, "--doc-format", "xml"])
        doc = data.get("document") or {}
        content = doc.get("content")
        if content is None:
            raise ProviderError("fetch of %s returned no document content" % url)
        return content

    def do_delete(self, node_token):
        # A raw token needs --obj-type; wiki means "delete the node itself".
        self._run(["wiki", "+node-delete", "--node-token", node_token,
                   "--obj-type", "wiki", "--yes"])

    def do_close_link_sharing(self, node_token):
        # Wiki nodes take only link_share_entity here: external access, share
        # entity and the anyone_* values are refused for type wiki (lark
        # lessons playbook section 14). "closed" is "only collaborators".
        self._run(["drive", "permission.public", "patch", "--token", node_token,
                   "--type", "wiki", "--data", json.dumps({"link_share_entity": "closed"}),
                   "--yes"])

    def do_read_link_sharing(self, node_token):
        data = self._run(["drive", "+permission-get-setting", "--token", node_token,
                          "--type", "wiki"])
        value = _find_key(data, "link_share_entity")
        if value is None:
            raise ProviderError("link sharing read-back of %s carried no link_share_entity: %s" % (
                node_token, json.dumps(data, ensure_ascii=False)[:300]))
        return str(value)

    def do_transfer_owner(self, node_token, open_id):
        # Tested on a real tenant with type wiki and old owner kept as edit.
        # No notification: one message to the Chief per page would bury them.
        params = {"token": node_token, "type": "wiki", "need_notification": False,
                  "remove_old_owner": False, "old_owner_perm": "edit", "stay_put": True}
        self._run(["drive", "permission.members", "transfer_owner",
                   "--params", json.dumps(params),
                   "--data", json.dumps({"member_id": open_id, "member_type": "openid"}),
                   "--yes"])

    def do_move(self, node_token, parent_token):
        self._run(["wiki", "+move", "--node-token", node_token,
                   "--target-parent-token", parent_token])

    def do_share_app(self, node_token, app_id, perm):
        # container = this page and its sub-pages, including pages created
        # later (tested on a real tenant). +member-add overwrites a lower perm, so
        # one grant per call.
        self._run(["drive", "+member-add", "--token", node_token, "--type", "wiki",
                   "--member-type", "appid", "--member-id", app_id, "--perm", perm,
                   "--perm-type", "container", "--yes"])

    def do_unshare_app(self, node_token, app_id):
        self._run(["drive", "+member-remove", "--token", node_token, "--type", "wiki",
                   "--member-type", "appid", "--member-id", app_id, "--yes"])

    def do_app_members(self, node_token):
        # Direct members only: an app reaching this page through a parent's
        # container share is not listed here, which is what a reset needs.
        data = self._run(["drive", "+member-list", "--token", node_token, "--type", "wiki"])
        out = []
        for m in _items(data, "items"):
            if (m.get("member_type") or "").lower() == "appid" and m.get("member_id"):
                out.append(m["member_id"])
        return sorted(out)

    def do_children(self, node_token):
        data = self._run(["wiki", "+node-list", "--space-id", str(self.manifest.space_id),
                          "--parent-node-token", node_token, "--page-all", "--page-limit", "0"])
        items = data.get("items") if isinstance(data, dict) else data
        if items is None and isinstance(data, dict):
            items = data.get("nodes") or []
        return [i.get("node_token") for i in (items or []) if i.get("node_token")]

    def do_registry_rows(self, base_token, table_name):
        data = self._run(["base", "+table-list", "--base-token", base_token])
        tables = _items(data, "tables")
        table_id = None
        for t in tables:
            if (t.get("name") or t.get("table_name")) == table_name:
                table_id = t.get("id") or t.get("table_id")
        if not table_id:
            raise ProviderError("no table %r in the registry Base" % table_name)
        rows, offset = [], 0
        while True:
            data = self._run(["base", "+record-list", "--base-token", base_token,
                              "--table-id", table_id, "--limit", "200", "--offset", str(offset)])
            names = data.get("fields") or []
            matrix = data.get("data") or []
            for row in matrix:
                rows.append(dict(zip(names, row)))
            if not data.get("has_more") or not matrix:
                return rows
            offset += len(matrix)

    def do_rename(self, node_token, url, title):
        url = url or self.page_url(node_token)
        self._run(["drive", "+update-title", "--url", url, "--title", title])

    def do_resolve(self, node_token):
        data = self._run(["wiki", "+node-get", "--node-token", node_token])
        node = data.get("node") if isinstance(data.get("node"), dict) else data
        token = node.get("node_token") or node_token
        # node-get does not emit a url; it is built from base_url.
        return {
            "url": self.page_url(token),
            "title": node.get("title", ""),
            "obj_type": node.get("obj_type", ""),
            "node_token": token,
            "parent": node.get("parent_node_token", ""),
            "owner": node.get("owner", ""),
            "has_child": bool(node.get("has_child")),
        }


_SCOPE = re.compile(r"\b[a-z_]+(?::[A-Za-z0-9_.]+)+\b")


def whole_login_line(profile, scopes):
    """The company login's whole line, built by the registry's one builder (logins.founder).

    wiki-sync ships in the same payload as scripts/registry, so the line comes
    from there; a scope Lark names that is not on the login's list goes at the
    end. Without the registry beside it, it points at Station 5's line.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "..", "..", "registry", "registry.py")
    try:
        spec = importlib.util.spec_from_file_location("msb_registry_login", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        schema = mod.load_schema()
        want = mod.login_scopes(schema, "founder")
        extra = [] if any(s in want for s in scopes) else list(scopes)
        return "`%s`" % mod.login_line(schema, "founder", profile, extra)
    except Exception:  # noqa: BLE001  (any failure: say where the line lives instead)
        return ("the company login's whole line (my-second-brain modes/setup.md, Station 5 Step 10 item 4, "
                "with --profile %s)" % profile)


def missing_scopes(text):
    """The scope names a lark-cli refusal says the login lacks; [] when it names none."""
    low = (text or "").lower()
    if not ("scope" in low or "99991679" in low or "99991672" in low):
        return []
    i = low.find("scope")
    tail = text[i:] if i >= 0 else text
    out = []
    for name in _SCOPE.findall(tail):
        if name not in out and not name.startswith(("http:", "https:")):
            out.append(name)
    return out


def _is_noise(warning):
    """True for the 'no document changes' degrade warning (code 1011)."""
    if isinstance(warning, dict):
        code = str(warning.get("degrade_code", ""))
        return code in NOISE_DEGRADE_CODES
    text = str(warning)
    return any(("degrade_code=%s" % c) in text for c in NOISE_DEGRADE_CODES)


def _find_key(data, key):
    """Depth-first search for a key in nested dicts and lists."""
    if isinstance(data, dict):
        if key in data:
            return data[key]
        for value in data.values():
            found = _find_key(value, key)
            if found is not None:
                return found
    elif isinstance(data, list):
        for value in data:
            found = _find_key(value, key)
            if found is not None:
                return found
    return None


def _items(data, key):
    if isinstance(data, list):
        return data
    for k in (key, "items", "data"):
        val = data.get(k) if isinstance(data, dict) else None
        if isinstance(val, list):
            return val
    return []


def _parse_json(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        value = json.loads(text)
    except ValueError:
        # Some failures print a line of prose before the envelope.
        start = text.find("{")
        if start < 0:
            return None
        try:
            value = json.loads(text[start:])
        except ValueError:
            return None
    return value if isinstance(value, dict) else None
