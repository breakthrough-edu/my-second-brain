"""
sop_chrome.py: headless Chrome helpers shared by the SOP canvas checks
(dev/sop-canvas-accept.py and dev/sop-studio-accept.py). Moved out of
sop-studio-accept.py when the live Studio page left the product (v5.6.0):
the probe for a filed page, a minimal DevTools client on a raw socket, and a
browser driven with a real mouse and keyboard. Standard library only.

The DevTools client keeps every event it reads (console calls, uncaught
exceptions, log entries), so a check can ask for the page's errors.
"""

import base64
import contextlib
import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import threading
import time
import urllib.request

CHROME = os.environ.get("SOP_CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# Every headless Chrome these scripts start: no update or browser checks that open a tab of their own, and no
# throttling of a page that Chrome thinks is in the background (a drag or a timer then stalls).
CHROME_FLAGS = ["--no-first-run", "--no-default-browser-check", "--disable-component-update", "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", "--disable-features=CalculateNativeWinOcclusion"]


def have_chrome():
    return os.path.exists(CHROME)


def wait_until(fn, seconds, step=0.25):
    end = time.time() + seconds
    while time.time() < end:
        v = fn()
        if v:
            return v
        time.sleep(step)
    return fn()


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def file_url(path, frag=""):
    u = urllib.request.pathname2url(os.path.abspath(path))
    return ("file:" if u.startswith("//") else "file://") + u + frag


def chrome_guard(dport, keep):
    """For the life of one Chrome: every half second close any page that is not the one under test (Chrome 158
    opens chrome://settings/help by itself some time after start, which puts the tested page in the background).
    keep() gives the page ids to keep. Returns the stop function."""
    stop = threading.Event()

    def loop():
        while not stop.wait(0.5):
            with contextlib.suppress(Exception):
                ids = keep()
                ids = ids if isinstance(ids, (set, list, tuple)) else {ids}
                for tg in json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % dport, timeout=3).read()):
                    if tg.get("type") in ("page", "background_page", "other") and tg.get("id") not in ids:
                        urllib.request.urlopen("http://127.0.0.1:%d/json/close/%s" % (dport, tg["id"]), timeout=3).read()
    threading.Thread(target=loop, daemon=True).start()
    return stop.set


def chrome_focus(dport, cdp, keep_id):
    """Close every target but the page under test, then bring that page to the front."""
    with contextlib.suppress(Exception):
        for tg in json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % dport, timeout=5).read()):
            if tg.get("id") != keep_id and tg.get("type") in ("page", "background_page", "other"):
                with contextlib.suppress(Exception):
                    cdp.call("Target.closeTarget", targetId=tg["id"])
                with contextlib.suppress(Exception):
                    urllib.request.urlopen("http://127.0.0.1:%d/json/close/%s" % (dport, tg["id"]), timeout=5).read()
    with contextlib.suppress(Exception):
        cdp.call("Page.bringToFront")


PROBE = """
<script>
setTimeout(function(){
  function q(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
  function t(s){var e=document.querySelector(s);return e?e.textContent.trim():null;}
  var out={};
  ['before','after'].forEach(function(w){
    var b=document.querySelector('[data-board="'+w+'"]'); var o={present:!!b};
    if(b){
      ['handoff','write','feed','copy'].forEach(function(k){o[k]=q('[data-link-kind="'+k+'"]',b).length;});
      o.steps=q('[data-step]',b).length;
      o.changes=q('[data-step][data-changes="yes"]',b).length;
      o.same=q('[data-step][data-landed="same"]',b).length;
      o.waiting=q('[data-step][data-landed="waiting"]',b).map(function(e){return e.getAttribute('data-waiting');});
      o.hands=q('[data-hand]',b).map(function(e){return [e.getAttribute('data-hand'),e.getAttribute('data-machine'),e.getAttribute('data-built')];});
      o.gaps=q('[data-gaps] [data-gap], [data-gap]',b).length;
      o.records=q('[data-record]',b).map(function(e){var l=e.querySelector('[data-record-label]');return [e.getAttribute('data-record'),e.getAttribute('data-box'),l?l.textContent.trim():''];});
      o.lanes=q('[data-lane]',b).map(function(e){return e.textContent.trim().slice(0,40);});
      o.findings=q('[data-finding]',b).map(function(e){return [e.getAttribute('data-finding'),e.getAttribute('data-target')];});
    }
    out[w]=o;
  });
  out.status=t('#flow-status'); out.built=t('#built-count'); out.landed=t('#landed-count');
  out.machines=q('#machine-strip [data-machine]').length;
  out.table=!!document.querySelector('#master-table'); out.rows=q('#master-table [data-row]').length;
  out.open=q('#master-table [data-open]').length; out.filters=q('[data-filter]').length;
  out.toggle=!!document.querySelector('#view-toggle'); out.fade=!!document.querySelector('#board-fade');
  out.chat=!!document.querySelector('#chat-input'); out.standin=!!document.querySelector('#standin-toggle');
  out.net=(performance.getEntriesByType('resource')||[]).map(function(e){return e.name;}).filter(function(n){return n.indexOf('file:')!==0;});
  var pre=document.createElement('pre'); pre.id='v-probe'; pre.textContent=JSON.stringify(out); document.body.appendChild(pre);
},1500);
</script>
"""


def probe_page(page, fragment, tmp):
    """Copy the page, add the probe at the end, dump the DOM in headless Chrome, return the probe's JSON."""
    copy_path = os.path.join(tmp, "probe-%s.html" % hashlib.md5((page + fragment).encode()).hexdigest()[:8])
    with open(page, encoding="utf-8") as fh:
        html = fh.read()
    i = html.rfind("</body>")
    with open(copy_path, "w", encoding="utf-8") as fh:
        fh.write((html[:i] + PROBE + html[i:]) if i >= 0 else html + PROBE)
    p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--window-size=1500,1400", "--virtual-time-budget=6000"] + CHROME_FLAGS + [
                        "--user-data-dir=" + os.path.join(tmp, "chrome-probe"), "--dump-dom", "file://" + copy_path + fragment],
                       capture_output=True, text=True, timeout=120)
    m = re.search(r'<pre id="v-probe">(.*?)</pre>', p.stdout, re.S)
    if not m:
        return None
    return json.loads(m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))


class CDP:
    """A minimal DevTools client on a raw socket (standard library only). Events read while waiting
    for an answer are kept in self.events."""

    def __init__(self, ws_url):
        m = re.match(r"ws://([^/:]+):(\d+)(/.*)", ws_url)
        self.sock = socket.create_connection((m.group(1), int(m.group(2))), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(("GET %s HTTP/1.1\r\nHost: %s:%s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (m.group(3), m.group(1), m.group(2), key)).encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.sock.recv(1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("no websocket: %r" % head[:200])
        self.n = 0
        self.events = []

    def _send(self, text):
        data = text.encode()
        hdr = bytearray([0x81])
        ln = len(data)
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack(">H", ln)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack(">Q", ln)
        mask = os.urandom(4)
        hdr += mask
        self.sock.sendall(bytes(hdr) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise RuntimeError("socket closed")
            buf += chunk
        return buf

    def _recv(self):
        msg = b""
        while True:
            b1, b2 = self._exact(2)
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack(">H", self._exact(2))[0]
            elif ln == 127:
                ln = struct.unpack(">Q", self._exact(8))[0]
            payload = self._exact(ln)
            msg += payload
            if b1 & 0x80:
                return msg.decode("utf-8", "replace")

    def call(self, method, **params):
        self.n += 1
        mine = self.n
        self._send(json.dumps({"id": mine, "method": method, "params": params}))
        while True:
            d = json.loads(self._recv())
            if d.get("id") == mine:
                if "error" in d:
                    raise RuntimeError("%s: %s" % (method, d["error"]))
                return d.get("result", {})
            if "method" in d:
                self.events.append(d)
                if d["method"] == "Page.javascriptDialogOpening":
                    # a "leave page?" or confirm dialog would block the page: answer it at once (its own reply is skipped)
                    self.n += 1
                    self._send(json.dumps({"id": self.n, "method": "Page.handleJavaScriptDialog", "params": {"accept": True}}))

    def js(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        if r.get("exceptionDetails"):
            raise RuntimeError("js: %s" % json.dumps(r["exceptionDetails"])[:400])
        return r.get("result", {}).get("value")

    def close(self):
        with contextlib.suppress(Exception):
            self.sock.close()


def page_errors(events):
    """The page's errors among the events kept: uncaught exceptions, console.error, error log entries."""
    out = []
    for e in events:
        m, p = e.get("method"), e.get("params", {})
        if m == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            out.append("exception: %s" % ((d.get("exception") or {}).get("description") or d.get("text", "")))
        elif m == "Runtime.consoleAPICalled" and p.get("type") in ("error", "assert"):
            out.append("console.%s: %s" % (p.get("type"), " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", []))))
        elif m == "Log.entryAdded" and (p.get("entry") or {}).get("level") == "error":
            out.append("log: %s" % p["entry"].get("text", ""))
    return out


class Browser:
    """One headless Chrome driven over CDP with a real mouse and keyboard, on a fresh profile (an empty localStorage)."""

    def __init__(self, tmp, procs, w=1440, h=900):
        self.dport = free_port()
        self.proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                                      "--window-size=%d,%d" % (w, h)] + CHROME_FLAGS + [
                                      "--remote-debugging-port=%d" % self.dport,
                                      "--user-data-dir=" + os.path.join(tmp, "chrome-%d" % self.dport), "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(self.proc)
        tg = wait_until(lambda: next((t for t in (self.targets() or []) if t.get("type") == "page"), None), 20)
        self.cdp = CDP(tg["webSocketDebuggerUrl"])
        self.tid = tg["id"]
        self.keep = {self.tid}
        for dom in ("Page", "Runtime", "Log"):
            self.cdp.call(dom + ".enable")
        self.cdp.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
        chrome_focus(self.dport, self.cdp, self.tid)
        self.unguard = chrome_guard(self.dport, lambda: self.keep)

    def targets(self):
        with contextlib.suppress(Exception):
            return json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % self.dport, timeout=5).read())
        return None

    def js(self, expr):
        return self.cdp.js(expr)

    def errors(self):
        return page_errors(self.cdp.events)

    def clear_events(self):
        self.cdp.events = []

    def wait(self, expr, seconds=8):
        return wait_until(lambda: self.js(expr), seconds, 0.1)

    def goto(self, url, ready="document.readyState === 'complete'", settle=0.8):
        self.cdp.call("Page.navigate", url="about:blank")
        wait_until(lambda: self.js("location.href") == "about:blank", 10, 0.1)
        self.clear_events()
        self.cdp.call("Page.navigate", url=url)
        ok = wait_until(lambda: self.js("location.href !== 'about:blank' && document.readyState === 'complete' && !!(%s)" % ready), 20, 0.15)
        time.sleep(settle)
        return ok

    def reload(self, ready="document.readyState === 'complete'", settle=0.8):
        self.js("window.__old = 1")
        self.cdp.call("Page.reload")
        ok = wait_until(lambda: self.js("!window.__old && document.readyState === 'complete' && !!(%s)" % ready), 20, 0.15)
        time.sleep(settle)
        return ok

    def rect(self, sel, scroll=False):
        return self.js(r"""(function(s,scroll){var e=document.querySelector(s); if(!e) return null;
  if(scroll) e.scrollIntoView({block:'center',inline:'center'});
  var r=e.getBoundingClientRect(); return {l:r.left,r:r.right,t:r.top,b:r.bottom,x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height};})(%s,%s)"""
                       % (json.dumps(sel), "true" if scroll else "false"))

    def mouse(self, typ, x, y, buttons=0, count=1, modifiers=0):
        btn = "left" if typ in ("mousePressed", "mouseReleased") or buttons else "none"
        self.cdp.call("Input.dispatchMouseEvent", type=typ, x=x, y=y, button=btn, buttons=buttons, clickCount=count, modifiers=modifiers)

    def click(self, x, y, modifiers=0):
        self.mouse("mouseMoved", x, y, modifiers=modifiers)
        self.mouse("mousePressed", x, y, 1, 1, modifiers)
        self.mouse("mouseReleased", x, y, 0, 1, modifiers)

    def dblclick(self, x, y):
        self.click(x, y)
        self.mouse("mousePressed", x, y, 1, 2)
        self.mouse("mouseReleased", x, y, 0, 2)

    def click_el(self, sel, dbl=False, scroll=True):
        r = self.rect(sel, scroll=scroll)
        if not r or not r["w"]:
            raise RuntimeError("not on the page: %s" % sel)
        time.sleep(0.15)
        r = self.rect(sel)
        (self.dblclick if dbl else self.click)(r["x"], r["y"])
        return r

    def hover(self, x, y):
        self.mouse("mouseMoved", x, y)

    def drag(self, a, b, steps=16, mid=None, pause=0.02, modifiers=0):
        """A real mouse drag from a to b; mid() is evaluated while the button is still down."""
        self.mouse("mouseMoved", a[0], a[1], modifiers=modifiers)
        self.mouse("mousePressed", a[0], a[1], 1, 1, modifiers)
        for k in range(1, steps + 1):
            self.mouse("mouseMoved", a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps, 1, modifiers=modifiers)
            time.sleep(pause)
        seen = mid() if mid else None
        self.mouse("mouseReleased", b[0], b[1], 0, 1, modifiers)
        return seen

    KEYS = {"Enter": (13, "\r"), "Escape": (27, None), "Delete": (46, None), "Backspace": (8, None), "Tab": (9, None)}

    def key(self, name, modifiers=0, commands=None):
        """A named key (Enter, Escape, Delete, Backspace, Tab) or a letter with modifiers (1 Alt, 2 Ctrl, 4 Meta, 8 Shift)."""
        if name in self.KEYS:
            vk, text = self.KEYS[name]
            extra = {"text": text, "unmodifiedText": text} if text and not modifiers else {}
            self.cdp.call("Input.dispatchKeyEvent", type="keyDown" if extra else "rawKeyDown", key=name, code=name, windowsVirtualKeyCode=vk,
                          nativeVirtualKeyCode=vk, modifiers=modifiers, **extra)
            self.cdp.call("Input.dispatchKeyEvent", type="keyUp", key=name, code=name, windowsVirtualKeyCode=vk, nativeVirtualKeyCode=vk, modifiers=modifiers)
            return
        ch = name
        vk = ord(ch.upper())
        k = ch.upper() if modifiers & 8 else ch.lower()
        kw = {"commands": commands} if commands else {}
        self.cdp.call("Input.dispatchKeyEvent", type="rawKeyDown", key=k, code="Key" + ch.upper(), windowsVirtualKeyCode=vk, modifiers=modifiers, **kw)
        self.cdp.call("Input.dispatchKeyEvent", type="keyUp", key=k, code="Key" + ch.upper(), windowsVirtualKeyCode=vk, modifiers=modifiers)

    def select_all(self):
        self.key("a", modifiers=4, commands=["selectAll"])

    def type(self, text):
        self.cdp.call("Input.insertText", text=text)

    def media(self, **features):
        self.cdp.call("Emulation.setEmulatedMedia", features=[{"name": k.replace("_", "-"), "value": v} for k, v in features.items()])

    def screenshot(self, path, full=False):
        r = self.cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=bool(full))
        with open(path, "wb") as fh:
            fh.write(base64.b64decode(r["data"]))
        return path

    def new_tab(self, url):
        """A second tab on the same profile (shares localStorage); returns (cdp, target id)."""
        r = json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/json/new?%s" % (self.dport, url), method="PUT"), timeout=10).read())
        self.keep.add(r["id"])
        c = CDP(r["webSocketDebuggerUrl"])
        for dom in ("Page", "Runtime", "Log"):
            c.call(dom + ".enable")
        return c, r["id"]

    def close(self):
        self.unguard()
        self.cdp.close()
        with contextlib.suppress(Exception):
            self.proc.kill()
