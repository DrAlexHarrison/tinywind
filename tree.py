import html.parser
from html import unescape

try:
    from typing import Self
except ImportError:
    Self = "HTML5Builder"

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr", "keygen", "menuitem",
}
SCRIPT_STYLE = {"script", "style", "textarea", "title", "iframe", "noembed", "noframes", "noscript", "xmp", "plaintext"}
SPECIAL = {"address", "applet", "area", "article", "aside", "base", "basefont", "bgsound", "blockquote", "body", "br", "button", "caption", "center", "col", "colgroup", "dd", "details", "dir", "div", "dl", "dt", "embed", "fieldset", "figcaption", "figure", "footer", "form", "frame", "frameset", "h1", "h2", "h3", "h4", "h5", "h6", "head", "header", "hgroup", "hr", "html", "iframe", "img", "input", "keygen", "li", "link", "listing", "main", "marquee", "menu", "meta", "nav", "noembed", "noframes", "noscript", "object", "ol", "p", "param", "plaintext", "pre", "script", "section", "select", "source", "style", "summary", "table", "tbody", "td", "template", "textarea", "tfoot", "th", "thead", "title", "tr", "track", "ul", "wbr", "xmp"}
TABLE = {"table", "tbody", "tfoot", "thead", "tr", "td", "th", "caption", "colgroup", "col"}

class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "ns")
    def __init__(self, tag, attrs=None, ns="html"):
        self.tag = tag
        self.attrs = attrs or {}
        self.children = []
        self.parent = None
        self.ns = ns

    def add_child(self, child):
        child.parent = self
        self.children.append(child)

    def to_wpt(self, indent=0):
        def get_tag_set(node):
            tags = {node.tag}
            for c in node.children:
                tags.update(get_tag_set(c))
            return tags

        if self.tag == "#document":
            root_tags = {c.tag for c in self.children}
            if root_tags == {"#text"}:
                lines = ["| <html>", "|   <head>", "|   <body>"]
                for c in self.children:
                    lines.extend(c.to_wpt(2))
                return lines
            elif "html" not in root_tags:
                lines = ["| <html>"]
                for c in self.children:
                    lines.extend(c.to_wpt(1))
                return lines
            else:
                lines = []
                for c in self.children:
                    lines.extend(c.to_wpt(indent))
                return lines

        prefix = "|" + "  " * indent
        if self.tag == "#text":
            data = "".join(self.attrs.get("data", ""))
            from html import unescape
            return [f'{prefix} "{unescape(data)}"']
        elif self.tag == "#comment":
            from html import unescape
            return [f'{prefix} <!-- {unescape(self.attrs.get("data", ""))} -->']
        else:
            ns = f" {self.ns}" if self.ns != "html" else ""
            lines = [f"{prefix} <{self.tag}{ns}>"]
            for k, v in sorted(self.attrs.items()):
                lines.append(f"{prefix}   {k}=\"{v}\"")
            for c in self.children:
                lines.extend(c.to_wpt(indent + 1))
            return lines

    def to_dict(self):
        if self.tag in ("#text", "#comment"):
            return unescape(self.attrs.get("data", ""))
        return {"tag": self.tag, "attrs": dict(self.attrs), "children": [c.to_dict() for c in self.children]}

class HTML5Builder(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Node("#document")
        self.stack = [self.root]
        self.head = Node("head", ns="html")
        self.body = Node("body", ns="html")
        self.form = None
        self.template_stack = []
        self.in_foreign = 0
        self.text_mode = False

    def current(self):
        return self.stack[-1]

    def insert_node(self, node):
        self.current().add_child(node)

    def push(self, node):
        self.stack.append(node)

    def pop_until(self, tag):
        while self.stack and self.stack[-1].tag != tag:
            self.stack.pop()
        if self.stack:
            self.stack.pop()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        ns = "html"
        if self.in_foreign or tag in ("svg", "math"):
            ns = "svg" if tag == "svg" else "math" if tag == "math" else self.current().ns
        node = Node(tag, attrs, ns)
        if ns != "html":
            self.in_foreign += 1

        if tag in SCRIPT_STYLE:
            self.text_mode = True

        top = self.current()
        if tag == "html":
            if top.tag == "#document":
                top.add_child(node)
                self.push(node)
            return
        if top.tag == "#document":
            self.root.add_child(self.head)
            self.push(self.head)
            self.root.add_child(self.body)
            self.push(self.body)
            top = self.current()

        if tag == "head" and top.ns == "html":
            while self.stack and self.stack[-1].tag != "html":
                self.stack.pop()
            if self.stack:
                self.stack[-1].add_child(node)
                self.push(node)
            return

        if tag == "body" and top.ns == "html":
            while self.stack and self.stack[-1].tag != "html":
                self.stack.pop()
            if self.stack:
                self.stack[-1].add_child(node)
                self.push(node)
            return

        if tag in ("plaintext",):
            self.text_mode = True

        if tag in VOID:
            top.add_child(node)
            return

        if tag == "form" and top.ns == "html":
            if not self.form:
                self.form = node
                top.add_child(node)
                self.push(node)
            return

        if tag in ("p",) and top.ns == "html" and top.tag in SPECIAL:
            self.pop_until("p")

        if tag in ("li",) and top.ns == "html":
            self.pop_until("li")

        if tag in ("dd", "dt") and top.ns == "html":
            self.pop_until("dd")
            self.pop_until("dt")

        if tag in ("td", "th") and top.ns == "html":
            self.pop_until("td")
            self.pop_until("th")

        if tag in ("tr",) and top.ns == "html":
            self.pop_until("tr")

        if tag in ("thead", "tbody", "tfoot") and top.ns == "html":
            self.pop_until("thead")
            self.pop_until("tbody")
            self.pop_until("tfoot")

        if tag == "caption" and top.ns == "html":
            self.pop_until("caption")

        if tag == "colgroup" and top.ns == "html":
            self.pop_until("colgroup")

        if tag in ("option", "optgroup") and top.ns == "html":
            self.pop_until("option")
            self.pop_until("optgroup")

        if tag in ("rp", "rt") and top.ns == "html":
            self.pop_until("rp")
            self.pop_until("rt")

        if tag == "frameset" and top.ns == "html":
            while self.stack and self.stack[-1].tag != "html":
                self.stack.pop()
            if self.stack:
                self.stack[-1].add_child(node)
                self.push(node)
            return

        top.add_child(node)
        self.push(node)

    def handle_endtag(self, tag):
        if tag in SCRIPT_STYLE:
            self.text_mode = False
        if self.in_foreign and self.current().ns != "html":
            self.in_foreign -= 1

        if tag in VOID:
            return

        if tag == "form" and self.form is self.current():
            self.form = None

        while self.stack and self.stack[-1].tag != tag:
            self.stack.pop()
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        if not data:
            return
        if self.text_mode and self.current().tag in SCRIPT_STYLE:
            node = Node("#text", {"data": data})
            self.current().add_child(node)
        else:
            node = Node("#text", {"data": data})
            self.insert_node(node)

    def handle_comment(self, data):
        node = Node("#comment", {"data": data})
        self.insert_node(node)

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")

    def finish(self):
        return self.root

def parse(html_string):
    p = HTML5Builder()
    p.feed(html_string)
    p.close()
    return p.finish().to_dict()

def solve(value):
    p = HTML5Builder()
    p.feed(value)
    p.close()
    return "\n".join(p.finish().to_wpt())
