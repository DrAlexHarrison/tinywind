"""Check browser pixels and link resolution in the offline worker container."""
import unittest
from bench import HERE, MODULES, run


def sources():
    return {name: (HERE / (name + ".py")).read_text() for name in MODULES}


class PaintChecks(unittest.TestCase):
    def test_small_boxes(self):
        colors = {".": "ffffff", "R": "ff0000", "B": "0000ff"}
        examples = [
            ("width:1px;height:1px;padding:1px", ("RRR.", "RRR.", "RRR.")),
            ("width:2px;height:2px;margin:1px", ("....", ".RR.", ".RR.")),
            ("width:0px;height:0px", ("....", "....", "....")),
            ("width:1PX;HEIGHT:2pX", ("R...", "R...", "....")),
            ("width:2px;height:2px;box-sizing:border-box;padding:1px",
             ("RR..", "RR..", "....")),
            ("width:4px;height:3px;box-sizing:border-box;border:1px;"
             "border-style:solid;border-color:blue", ("BBBB", "BRRB", "BBBB")),
            ("width:1px;height:1px;border:1px solid blue", ("BBB.", "BRB.", "BBB.")),
            ("width:1px;height:1px;--x:'a;background-color:blue;b'",
             ("R...", "....", "....")),
            ("width:1px;height:1px;--x:fn(a;background-color:blue;b)",
             ("R...", "....", "....")),
            ("width:1px;height:1px;--x:/*;background-color:blue;*/z",
             ("R...", "....", "....")),
            ("width:1px;height:1px;background-color:red!important;background-color:blue",
             ("R...", "....", "....")),
            ("width:1px;height:1px;background-color:bogus", ("R...", "....", "....")),
            ("width:1px;height:1px;background-color:transparent", ("....", "....", "....")),
            ("width:1px;height:1px;background-color:red!important;"
             "background-color:blue !IMPORTANT", ("B...", "....", "....")),
        ]
        cases = []
        for style, expected in examples:
            doc = f'<div style="background-color:red;{style}"></div>'
            grid = [[colors[c] for c in line] for line in expected]
            cases.append(([doc, 4, 3], grid))
        _, actual = run("paint", cases, sources())
        for (value, expected), got in zip(cases, actual, strict=True):
            with self.subTest(html=value[0]):
                self.assertEqual(got, expected)

    def test_links(self):
        code = sources()
        code["paint"] += "\ndef solve(args): return links(*args)\n"
        origin = "https://example.org/"
        doc = '<div><a href="one">a</a><a href="/two">b</a></div>'
        want = [origin + "one", origin + "two"]
        _, actual = run("paint", [([doc, origin], want)], code)
        self.assertEqual(actual, [want])


if __name__ == "__main__":
    unittest.main()
