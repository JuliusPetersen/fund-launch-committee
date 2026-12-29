"""Every number on the page that comes from the data must match data/facts.json."""
import html.parser, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACTS = json.loads((ROOT / "data" / "facts.json").read_text())
WORDS = ["no", "one", "two", "three", "four", "five", "six"]


class Facts(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.open, self.found = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-fact" in a:
            self.open = [a["data-fact"], "data-word" in a, ""]

    def handle_data(self, text):
        if self.open:
            self.open[2] += text

    def handle_endtag(self, tag):
        if self.open:
            self.found.append(tuple(self.open)); self.open = None


def lookup(path):
    v = FACTS
    for key in path.split("."):
        v = v[key]
    return v


class PageNumbers(unittest.TestCase):
    def test_every_marked_number(self):
        p = Facts(); p.feed((ROOT / "public" / "index.html").read_text())
        self.assertGreater(len(p.found), 40)
        for path, word, shown in p.found:
            v = lookup(path)
            want = v if isinstance(v, str) else WORDS[v] if word else f"{v:.2f}" if isinstance(v, float) else f"{v:,}"
            self.assertEqual(shown, want, path)


if __name__ == "__main__":
    unittest.main()
