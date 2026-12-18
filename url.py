import re
import ipaddress
from urllib.parse import quote, unquote

_SPECIAL = {"ftp", "http", "https", "ws", "wss"}
_FORBID_HOST = {"", "tab", "lf", "cr"}
_PERCENT_RE = re.compile(r"%([0-9A-Fa-f]{2})")
_IPV6_RE = re.compile(r"^\[([0-9A-Fa-f:]+)(?:%25([0-9A-Fa-f:.]+))?\]$")

def _pct(s):
    try:
        return _PERCENT_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    except: return None

def _serialize_host(host, scheme):
    if host is None: return ""
    try:
        ip = ipaddress.ip_address(host)
        if ip.version == 6: return f"[{host}]"
        return host
    except: pass
    if all(ord(c) < 128 for c in host): return host
    try: return host.encode("idna").decode()
    except: return host

def _parse_authority(s, scheme, base):
    if not s: return "", None, None
    uinfo = ""
    if "@" in s:
        uinfo, s = s.split("@", 1)
    host = s
    port = None
    if s.startswith("["):
        m = _IPV6_RE.match(s)
        if not m: return None, None, None
        host = m.group(1)
        zone = m.group(2)
        rest = s[m.end():]
        if rest.startswith(":"):
            try: port = int(rest[1:])
            except: return None, None, None
        elif rest: return None, None, None
        if zone:
            try: ipaddress.IPv6Address(host + "%" + zone)
            except: return None, None, None
    else:
        if ":" in s:
            host, p = s.rsplit(":", 1)
            try: port = int(p)
            except: return None, None, None
    if scheme in _SPECIAL:
        host = host.lower()
    host = _pct(host)
    if host is None or host in _FORBID_HOST: return None, None, None
    if any(c in host for c in "\t\n\r #%/?@"): return None, None, None
    if any(ord(c) > 127 for c in uinfo): return None, None, None
    return uinfo, host, port

def _normalize_path(path, scheme, host):
    if not path:
        return "/"

    segs = path.split("/")
    if scheme not in _SPECIAL or host is None:
        out = []
        for seg in segs:
            if seg == "" or seg == ".":
                continue
            if seg == "..":
                if out and out[-1] != "..":
                    out.pop()
                elif scheme not in _SPECIAL:
                    out.append("..")
            else:
                out.append(seg)
        return "/".join(out)

    if segs[0] == "":
        del segs[0]
    out = []
    for seg in segs:
        if seg == ".":
            continue
        if seg == "..":
            if out:
                out.pop()
        else:
            out.append(seg)
    if segs[-1] in (".", ".."):
        out.append("")
    return "/" + "/".join(out)

def _parse_file_input(inp, base):
    inp = inp.replace("\\", "/")
    if inp.startswith("file:"):
        inp = inp[5:]
    if inp.startswith("///"): return "file://" + inp
    if inp.startswith("//"): return "file:" + inp
    if re.match(r"^[A-Za-z]\|", inp): inp = inp[0] + ":" + inp[2:]
    if base and base.startswith("file://"):
        bpath = base[7:]
        if not inp.startswith("/"):
            if bpath.endswith("/"): inp = bpath + inp
            else: inp = bpath.rsplit("/", 1)[0] + "/" + inp
    return "file://" + inp

def _absolute(value):
    inp, base = value
    if inp is None: return False
    inp = inp.strip()
    if not inp: return False
    if base:
        base = base.strip()
        if not base: base = None

    scheme = ""
    rest = inp
    if ":" in inp:
        s, r = inp.split(":", 1)
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*", s):
            scheme = s.lower()
            rest = r

    if scheme == "file":
        return _parse_file_input(inp, base)

    if base and not scheme:
        bscheme = base.split(":", 1)[0].lower()
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*", bscheme):
            scheme = bscheme

    if not scheme: return False

    if rest.startswith("//"):
        rest = rest[2:]
        if "/" in rest or "?" in rest or "#" in rest:
            for i, c in enumerate(rest):
                if c in "/?#":
                    auth, rest = rest[:i], rest[i:]
                    break
            else: auth, rest = rest, ""
        else: auth, rest = rest, ""
        uinfo, host, port = _parse_authority(auth, scheme, base)
        if uinfo is None: return False
    else:
        if scheme in _SPECIAL: return False
        uinfo, host, port = "", None, None

    path = ""
    query = ""
    frag = ""
    if "#" in rest: rest, frag = rest.split("#", 1)
    if "?" in rest: rest, query = rest.split("?", 1)
    path = rest

    if scheme in _SPECIAL and path:
        segs = path.split('/')
        for i, s in enumerate(segs):
            if s and re.fullmatch(r'(?:\.|%2e)+', s, re.I):
                n = len(re.findall(r'\.|%2e', s, re.I))
                if n == 1: segs[i] = '.'
                elif n == 2: segs[i] = '..'
        path = '/'.join(segs)

    if scheme in _SPECIAL:
        path = _normalize_path(path, scheme, host)

    host_s = _serialize_host(host, scheme)
    auth_s = ""
    if host_s:
        if uinfo: auth_s += uinfo + "@"
        auth_s += host_s
        if port is not None: auth_s += f":{port}"

    out = scheme + ":"
    if scheme in _SPECIAL:
        out += "//" + auth_s
    out += path
    if query: out += "?" + query
    if frag: out += "#" + frag
    return out


import re
from urllib.parse import urljoin

_SPECIAL = {"ftp", "http", "https", "ws", "wss"}

def _is_valid_http_base(base: str) -> bool:
    try:
        base = base.strip()
        if not base: return False
        if ':' not in base: return False
        scheme, rest = base.split(':', 1)
        if scheme.lower() not in ('http', 'https'): return False
        if not rest.startswith('//'): return False
        rest = rest[2:]
        auth = rest.split('/', 1)[0].split('?', 1)[0].split('#', 1)[0]
        host = auth.split('@')[-1]
        if host.startswith('['):
            if ']' not in host: return False
            host = host[1:host.index(']')]
        else:
            host = host.split(':', 1)[0]
        if not host or host.lower() in {"", "tab", "lf", "cr"}: return False
        if any(c in host for c in "\t\n\r #%/?@"): return False
        return True
    except Exception:
        return False

import re

def _is_relative_ref(inp: str) -> bool:
    s = inp.lstrip()
    if re.match(r'^[/\\]{2,}', s):
        return False
    return not re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', s)

def solve(value):
    inp, base = value
    if isinstance(inp, str) and inp.strip() and base and isinstance(base, str) and _is_valid_http_base(base) and _is_relative_ref(inp):
        joined = urljoin(base.rstrip(), inp.strip())
        if base.endswith('/') and not joined.endswith('/') and not (joined.split('?',1)[0].split('#',1)[0].rsplit('/',1)[-1].find('.') != -1):
             pass
        return _absolute((joined, None))
    return _absolute(value)
