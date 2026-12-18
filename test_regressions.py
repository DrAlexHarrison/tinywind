"""Focused checks for the parser changes on the trial branch."""
import unittest
from bench import HERE, MODULES, run

class ParserChecks(unittest.TestCase):
    def check_cases(self, module, cases):
        source = {k: (HERE / (k + '.py')).read_text() for k in MODULES}
        _, actual = run(module, cases, source)
        for (value, expected), got in zip(cases, actual, strict=True):
            with self.subTest(value=value):
                self.assertEqual(got, expected)

    def test_relative_and_absolute_urls(self):
        base = 'http://example.org/'
        self.check_cases('url', [
            (['path%20', base], base + 'path%20'),
            (['%00file', base], base + '%00file'),
            (['a#b#%0Ac', base], base + 'a#b#%0Ac'),
            (['a?q#%00', base], base + 'a?q#%00'),
            ([base + 'a%2Fb?x=%26', None], base + 'a%2Fb?x=%26'),
            ([base + 'a/.%2E/b', None], base + 'b'),
            ([base + 'a/%2e/b', None], base + 'a/b'),
            ([base + 'a%2Eb', None], base + 'a%2Eb'),
            ([base + 'foo%', None], base + 'foo%'),
            ([base + 'foo%2z', None], base + 'foo%2z'),
        ])

    def test_url_path_segments(self):
        origin = 'https://example.org'
        self.check_cases('url', [
            ([origin + path, None], origin + expected)
            for path, expected in [
                ('/a//b/', '/a//b/'),
                ('/a//../b', '/a/b'),
                ('/a//.', '/a//'),
                ('/a//b/..', '/a//'),
                ('/a/../../b', '/b'),
                ('///', '///'),
                ('/x/%2e/y/', '/x/y/'),
                ('/x/y/%2E%2e', '/x/'),
                ('/x/.../y', '/x/.../y'),
                ('/a//?q=1#p', '/a//?q=1#p'),
            ]
        ])

    def test_color_aliases_and_whiteness(self):
        self.check_cases('color', [
            ('powderblue', 'rgb(176, 224, 230)'),
            ('rgb(255,0,0,0.5)', 'rgba(255, 0, 0, 0.5)'),
            ('hsl(120,100%,50%,0.5)', 'rgba(0, 255, 0, 0.5)'),
            ('hwb(120 30% 50%)', 'rgb(77, 128, 77)'),
            ('hwb(120 60% 60%)', 'rgb(128, 128, 128)'),
        ])

    def test_hsl_percentages(self):
        self.check_cases('color', [
            ('hsl(120 100% 50%)', 'rgb(0, 255, 0)'),
            ('hsla(0,100%,50%,25%)', 'rgba(255, 0, 0, 0.25)'),
        ])

if __name__ == '__main__':
    unittest.main()
