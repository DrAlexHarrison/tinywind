"""Compare HTML and CSS outputs to headless Chrome without fetching web pages."""

import argparse
import json
import re
import subprocess

from bench import HERE, MODULES, run
from playwright.sync_api import sync_playwright


def generated():
    cases = {
        "tree": [
            "text",
            "<div>text</div>",
            "<p>one<p>two",
            "<ul><li>a<li>b</ul>",
            "a<br>b",
            "<b>a<i>b</b>c</i>",
        ],
        "color": [
            "red",
            "#369",
            "rgb(0 128 255)",
            "rgba(10,20,30,0.5)",
            "hsl(240 100% 50%)",
            "hwb(120 20% 10% / 50%)",
        ],
    }
    h = cases["tree"][:]
    for a in ["p", "b", "div", "li", "h1", "span", "em", "pre", "a"]:
        for b in ["p", "div", "li", "h2", "i", "a"]:
            h.extend(
                [
                    f"<{a}>X<{b}>Y",
                    f"<{a}>X<{b}>Y</{a}>Z</{b}>",
                    f"<{a}>A</{a}><{b}>B</{b}>",
                ]
            )
    for s in ["", "a", " &amp; ", "&#60;", "A&amp;lt;B", "a&#x41;b", "\ntext", "   "]:
        h.extend([s, f"{s}<br>y", f"<div>{s}</div>", f"<pre>{s}</pre>"])
    c = cases["color"][:]
    for channels in [
        "0 0 0",
        "10 20 30",
        "50% 100% 0%",
        "100% 0% 0%",
        "0.5 127.5 254.5",
        "256 -1 40",
    ]:
        for a in ["", " / 0", " / .25", " / 1", " / 50%", " / 30%", " / 0.1234"]:
            c.append("rgb(" + channels + a + ")")
            c.append("rgba(" + channels.replace(" ", ",") + a.replace(" / ", ",") + ")")
    for hue in ["0", "360", "-60", "90deg", "1turn", "3.14rad", "120", "45"]:
        for func in ["hsl", "hwb"]:
            for val in ["0% 50%", "100% 50%", "30% 70%", "120% 0%"]:
                c.append(f"{func}({hue} {val})")
    for s in ["000", "ABC", "123456", "123456ff", "abcd", "ff000080", "0000", "fff1"]:
        c.append("#" + s)
    return {
        k: {"fixed": cases[k], "expanded": list(dict.fromkeys(items))}
        for k, items in (("tree", h), ("color", c))
    }


tree = re.compile(
    r"(?:[^<>]|</?(?:p|div|span|b|i|ul|ol|li|br|a|h1|h2|em|strong|pre)\s*/?>)*",
    re.ASCII | re.IGNORECASE,
)
color = re.compile(
    r"(?:#[0-9a-f]{3,8}|[a-z]+|(?:rgba?|hsla?|hwb)\([0-9.,+\-\s%/a-z]*\))",
    re.ASCII | re.IGNORECASE,
)


def valid(k, s):
    return (
        type(s) == str
        and len(s) < 120
        and s.isascii()
        and bool((color if k == "color" else tree).fullmatch(s))
    )


JS = r"""([kind, cases]) => {
    const parser=new DOMParser();
    const el=document.createElement("div");
    document.body.append(el);
    const get=s=>{
        if(kind==="color"){
            if(!CSS.supports('color',s) || /^(inherit|unset|revert|initial|currentcolor)$/i.test(s))return null;
            el.style.color = s;
            return getComputedStyle(el).color;
        }
        const doc=parser.parseFromString(s,'text/html');
        const lines=[];
        function visit(node,depth) {
            const prefix='| '+'  '.repeat(depth);
            if (node.nodeType===3)lines.push(prefix+'"'+node.data+'"');
            if (node.nodeType===1) {
                lines.push(prefix+'<'+node.localName+'>');
                for(const ch of node.childNodes)visit(ch,depth+1);
            }
        }
        visit(doc.documentElement,0);
        return lines.join('\n');
    };
    const out=cases.map(get);el.remove();return out;
}"""


def reference(p, k, items):
    seq = [x for x in dict.fromkeys(items) if valid(k, x)]
    return dict(zip(seq, p.evaluate(JS, [k, seq]), strict=True))


def compare(p, sources, k, groups):
    expected = reference(p, k, [s for ss in groups.values() for s in ss])
    rows = [(x, y) for x, y in expected.items() if y is not None]
    _, out = run(k, rows, sources)
    got = {x: a for (x, y), a in zip(rows, out, strict=True)}
    summary = {}
    for group, items in groups.items():
        misses = [
            {"value": s, "want": expected[s], "got": got[s]}
            for s in items
            if s in got and got[s] != expected[s]
        ]
        summary[group] = {
            "total": len(items),
            "valid": sum(x in got for x in items),
            "mismatch": len(misses),
            "null_outputs": sum(m["got"] is None for m in misses),
            "misses": misses,
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline", action="store_true", help="Test the original fc119d7 snapshot"
    )
    parser.add_argument(
        "--json", action="store_true", help="Print the full comparison as JSON"
    )
    args = parser.parse_args()
    groups = generated()
    with (HERE / "worker_cases.json").open() as data:
        additions = json.load(data)
    with (HERE / "fresh_cases.json").open() as data:
        fresh = json.load(data)
    if args.baseline:
        sources = {
            k: subprocess.check_output(
                [
                    "git",
                    "show",
                    "fc119d7a1470a2dd1980dfee3231ddafb0542dca:" + k + ".py",
                ],
                cwd=HERE,
                text=True,
            )
            for k in MODULES
        }
    else:
        sources = {k: (HERE / (k + ".py")).read_text() for k in MODULES}
    report = {}
    with sync_playwright() as play:
        browser = play.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-background-networking", "--disable-sync"],
        )
        try:
            report["chrome"] = browser.version
            if not args.json:
                print("Chrome", browser.version)
            page = browser.new_context(offline=True, service_workers="block").new_page()
            for k in groups:
                groups[k]["worker"] = additions[k]
                groups[k]["fresh"] = fresh[k]
                result = compare(page, sources, k, groups[k])
                report[k] = result
                if args.json:
                    continue
                for title, record in result.items():
                    n = record["valid"]
                    print(
                        k,
                        title,
                        n - record["mismatch"],
                        "of",
                        n,
                        "matched",
                        record["total"] - n,
                        "excluded",
                        record["null_outputs"],
                        "null outputs",
                    )
                    for miss in record["misses"][:3]:
                        print(json.dumps(miss, ensure_ascii=True))
        finally:
            browser.close()
    if args.json:
        print(json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    main()
