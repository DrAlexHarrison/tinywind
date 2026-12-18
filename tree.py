import html.parser

VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
    "keygen",
    "menuitem",
}
CLOSE_P = {
    "address",
    "article",
    "aside",
    "blockquote",
    "center",
    "dd",
    "details",
    "dialog",
    "dir",
    "div",
    "dl",
    "dt",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hgroup",
    "hr",
    "li",
    "listing",
    "main",
    "menu",
    "nav",
    "ol",
    "p",
    "pre",
    "search",
    "section",
    "summary",
    "ul",
}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


FORMATTING = {
    "a",
    "b",
    "big",
    "code",
    "em",
    "font",
    "i",
    "nobr",
    "s",
    "small",
    "strike",
    "strong",
    "tt",
    "u",
}
SCOPES = {"applet", "marquee", "object", "template", "caption", "td", "th"}
BLOCK = CLOSE_P | {"table", "td", "th", "caption", "tr"}


class Node:
    __slots__ = ("attrs", "children", "ns", "parent", "tag")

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
        if self.tag == "#document":
            return [line for child in self.children for line in child.to_wpt(indent)]

        prefix = "|" + "  " * indent
        if self.tag == "#text":
            return [f'{prefix} "{self.attrs["data"]}"']
        elif self.tag == "#comment":
            return [f"{prefix} <!-- {self.attrs['data']} -->"]
        else:
            ns = f" {self.ns}" if self.ns != "html" else ""
            lines = [f"{prefix} <{self.tag}{ns}>"]
            for k, v in sorted(self.attrs.items()):
                lines.append(f'{prefix}   {k}="{v}"')
            for c in self.children:
                lines.extend(c.to_wpt(indent + 1))
            return lines

    def to_dict(self):
        if self.tag in ("#text", "#comment"):
            return self.attrs["data"]
        return {
            "tag": self.tag,
            "attrs": dict(self.attrs),
            "children": [c.to_dict() for c in self.children],
        }


class HTML5Builder(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Node("#document")
        self.html = Node("html")
        self.head = Node("head")
        self.body = Node("body")
        self.root.add_child(self.html)
        self.html.add_child(self.head)
        self.html.add_child(self.body)
        self.stack = [self.root, self.html, self.body]
        self.started = False
        self.form = None
        self.formatting = []

    def current(self):
        return self.stack[-1]

    def insert_node(self, node):
        self.current().add_child(node)

    def push(self, node):
        self.stack.append(node)

    def pop_until(self, tags, stop=()):
        # Look before removing anything. An unmatched end tag leaves the stack intact.
        for index in range(len(self.stack) - 1, 2, -1):
            name = self.stack[index].tag
            if name in stop:
                return
            if name in tags:
                # A formatting scope ends with its element, even on an implicit close.
                for element in self.stack[index:]:
                    if element.tag in SCOPES and element in self.formatting:
                        del self.formatting[self.formatting.index(element) :]
                        break
                del self.stack[index:]
                return

    def reconstruct_formatting(self):
        # An inline style may continue across the end of its previous parent.
        if not self.formatting or self.current().ns != "html":
            return
        start = len(self.formatting)
        while start and self.formatting[start - 1] not in self.stack:
            start -= 1
        for i in range(start, len(self.formatting)):
            old = self.formatting[i]
            new = Node(old.tag, old.attrs.copy())
            self.insert_node(new)
            self.push(new)
            self.formatting[i] = new

    def close_formatting(self, tag):
        for active in reversed(self.formatting):
            if active.tag in SCOPES:
                return
            if active.tag == tag:
                break
        else:
            return
        self.formatting.remove(active)
        if active not in self.stack:
            return
        index = self.stack.index(active)
        # A block directly inside a misnested formatting element moves out
        # and inherits its formatting for the children parsed so far.
        if index + 1 < len(self.stack) and self.stack[index + 1].tag in BLOCK:
            block = self.stack[index + 1]
            active.children.remove(block)
            active.parent.add_child(block)
            clone = Node(active.tag, active.attrs.copy())
            children, block.children = block.children, []
            for child in children:
                clone.add_child(child)
            block.add_child(clone)
            del self.stack[index]
        else:
            del self.stack[index:]

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        ns = tag if tag in ("svg", "math") else self.current().ns
        node = Node(tag, attrs, ns)
        if tag in ("html", "body", "head"):
            if tag == "head" and self.started:
                return
            element = getattr(self, tag)
            for key, value in attrs.items():
                element.attrs.setdefault(key, value)
            if tag == "head" and not self.started:
                self.stack[2:] = [self.head]
            elif tag == "body" and not self.started:
                self.started = True
                self.stack[2:] = [self.body]
            return

        if not self.started and tag in (
            "meta",
            "link",
            "base",
            "title",
            "style",
            "script",
        ):
            self.stack[2:] = [self.head]
        elif not self.started:
            self.stack[2:] = [self.body]
            self.started = True

        if ns == "html":
            if tag in CLOSE_P:
                self.pop_until({"p"}, {"button", "table", "td", "th"})
            if tag == "li":
                self.pop_until({"li"}, {"ul", "ol", "menu"})
            elif tag in ("dt", "dd"):
                self.pop_until({"dt", "dd"}, {"dl"})
            elif tag in HEADINGS and self.current().tag in HEADINGS:
                self.stack.pop()
            elif tag in ("td", "th"):
                self.pop_until({"td", "th"}, {"table", "tr"})
            elif tag == "tr":
                self.pop_until({"tr"}, {"table"})
            elif tag in ("thead", "tbody", "tfoot"):
                self.pop_until({"thead", "tbody", "tfoot"}, {"table"})
            elif tag in ("caption", "colgroup"):
                self.pop_until({tag}, {"table"})
            elif tag in ("option", "optgroup"):
                if self.current().tag == "option":
                    self.stack.pop()
                if tag == "optgroup" and self.current().tag == "optgroup":
                    self.stack.pop()
            elif tag in ("rp", "rt"):
                self.pop_until({"rp", "rt"}, {"ruby"})
            elif tag == "form":
                if self.form is not None:
                    return
                self.form = node

            if tag == "a":
                self.close_formatting("a")
            if tag not in BLOCK and self.started:
                self.reconstruct_formatting()
            if tag in FORMATTING or tag in SCOPES:
                self.formatting.append(node)

        self.insert_node(node)
        if tag not in VOID:
            self.push(node)

    def handle_endtag(self, tag):
        if tag == "br" and self.current().ns == "html":
            self.handle_starttag("br", [])
            return
        if tag in VOID:
            return
        if tag == "head" and not self.started:
            self.stack[2:] = [self.body]
            return
        if tag in FORMATTING:
            self.close_formatting(tag)
            return
        if tag == "form":
            self.form = None
        if tag == "p" and not any(n.tag == "p" for n in self.stack):
            self.insert_node(Node("p"))
            return
        if tag == "li":
            self.pop_until({"li"}, {"ol", "ul", "menu"})
        elif tag == "span":
            self.pop_until({tag}, BLOCK)
        else:
            self.pop_until(HEADINGS if tag in HEADINGS else {tag})

    def handle_data(self, data):
        if not self.started and len(self.stack) == 3:
            data = data.lstrip(" \r\n\t\f")
            if not data:
                return
            self.stack[2:] = [self.body]
            self.started = True
        self.reconstruct_formatting()
        parent = self.current()
        if parent.tag in ("pre", "textarea", "listing") and not parent.children:
            data = data.removeprefix("\n")
        if not data:
            return
        if parent.children and parent.children[-1].tag == "#text":
            parent.children[-1].attrs["data"] += data
        else:
            self.insert_node(Node("#text", {"data": data}))

    def handle_comment(self, data):
        node = Node("#comment", {"data": data})
        self.insert_node(node)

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
