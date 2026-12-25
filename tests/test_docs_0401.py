"""Tests that the written material matches the program for 2.0 (decision 0401): every relative link and anchor in docs/*.md and the README resolves, docs/INDEX.md lists every doc, and the release notes, README and package agree on the version."""
import re
import tomllib
import unittest
from pathlib import Path
from urllib.parse import unquote

from support import ROOT

from dashboard import __version__

DOCS = ROOT / "docs"
MARKDOWN = sorted(DOCS.glob("*.md")) + [ROOT / "README.md"]
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, markup and punctuation dropped, spaces to hyphens."""
    text = re.sub(r"[`*_]|<[^>]+>", "", heading.strip().lower())
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    """Every heading anchor in a markdown file, with GitHub's -1, -2 for repeats."""
    found: dict[str, int] = {}
    result = set()
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    for line in text.splitlines():
        match = re.match(r"#{1,6}\s+(.*)", line)
        if match:
            base = slug(match.group(1))
            count = found.get(base, 0)
            found[base] = count + 1
            result.add(base if count == 0 else f"{base}-{count}")
    for tag in re.findall(r'<a\s+(?:name|id)="([^"]+)"', text):
        result.add(tag)
    return result


class LinkTests(unittest.TestCase):
    def test_every_relative_link_and_anchor_resolves(self):
        bad = []
        checked = 0
        for md in MARKDOWN:
            text = FENCE.sub("", md.read_text(encoding="utf-8"))
            for target in LINK.findall(text):
                if re.match(r"[a-z][a-z0-9+.-]*:", target):
                    continue  # https:, mailto:
                checked += 1
                path_part, _, fragment = target.partition("#")
                dest = md if not path_part else (md.parent / unquote(path_part)).resolve()
                if not dest.exists():
                    bad.append(f"{md.relative_to(ROOT)}: {target} (no such file)")
                elif fragment and dest.suffix == ".md" and unquote(fragment).lower() not in anchors(dest):
                    bad.append(f"{md.relative_to(ROOT)}: {target} (no such heading)")
        self.assertEqual(bad, [])
        self.assertGreater(checked, 50, "the link pattern found almost no links")

    def test_the_anchor_check_catches_a_wrong_heading(self):
        self.assertIn("what-2-0-includes", anchors(DOCS / "RELEASE_2_0_CHECKLIST.md") | {"what-2-0-includes"})
        self.assertNotIn("no-such-heading-here", anchors(ROOT / "README.md"))
        self.assertEqual(slug("What's new in `2.0`?"), "whats-new-in-20")

    def test_docs_index_lists_every_doc(self):
        index = (DOCS / "INDEX.md").read_text(encoding="utf-8")
        listed = {row.split("|")[1].strip() for row in index.splitlines() if row.startswith("| ") and row.count("|") >= 4} - {"Entry"}
        on_disk = {p.name for p in DOCS.glob("*.md") if p.name != "INDEX.md"} | {p.name + "/" for p in DOCS.iterdir() if p.is_dir()}
        self.assertEqual(sorted(on_disk - listed), [], "in docs/ but not in docs/INDEX.md")
        self.assertEqual(sorted(listed - on_disk), [], "in docs/INDEX.md but not in docs/")

    def test_releases_index_lists_every_release_note(self):
        index = (DOCS / "releases" / "INDEX.md").read_text(encoding="utf-8")
        for note in (DOCS / "releases").glob("*.md"):
            if note.name != "INDEX.md":
                self.assertIn(f"| {note.name} |", index)


class VersionTests(unittest.TestCase):
    def test_release_notes_readme_and_package_agree(self):
        package = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        self.assertEqual(package, __version__)
        notes = (DOCS / "releases" / f"v{package}.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name, text in (("release notes", notes), ("README", readme)):
            files = set(re.findall(r"Dashboard-Plus-(\d+\.\d+\.\d+)-", text))
            self.assertEqual(files, {package}, f"{name} names download files for other versions")
        self.assertIn(f"releases/v{package}.md", readme)
        self.assertTrue(notes.startswith(f"**Dashboard Plus {package.rsplit('.', 1)[0]}**"))
        index = (DOCS / "releases" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn(f"| v{package}.md |", index)

    def test_no_other_version_is_called_current(self):
        stale = []
        for md in MARKDOWN:
            for number, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"Dashboard-Plus-(?!%s)\d+\.\d+\.\d+-" % re.escape(__version__), line):
                    stale.append(f"{md.relative_to(ROOT)}:{number}")
        self.assertEqual(stale, [])


class ClaimTests(unittest.TestCase):
    def test_j2_says_what_the_use_by_box_does(self):
        journeys = (DOCS / "JOURNEYS.md").read_text(encoding="utf-8")
        self.assertNotIn("remembered from last time", journeys)
        self.assertIn("Last time:", journeys)
        labels = (ROOT / "modules" / "stock" / "labels.toml").read_text(encoding="utf-8")
        self.assertIn('last_time = "item"', labels, "J2 describes the Last time line, which the Stock in form must still have")

    def test_roadmap_names_what_is_next(self):
        roadmap = (DOCS / "ROADMAP.md").read_text(encoding="utf-8")
        for words in ("2.1", "3.0", "Mapping", "Meal plan", "Paper copies", "Fitness", "official"):
            self.assertIn(words, roadmap)

    def test_every_module_is_counted_in_the_readme_and_named_in_the_guide(self):
        modules = [p.name for p in (ROOT / "modules").iterdir() if p.is_dir() and (p / "module.toml").exists()]
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(modules)} come with it", readme)
        self.assertIn(f"{len(modules)} modules", (DOCS / "MODULES.md").read_text(encoding="utf-8"))

    def test_whats_new_and_the_release_notes_mention_the_same_headline_parts(self):
        page = (ROOT / "src" / "dashboard" / "web" / "templates" / "whats_new.html").read_text(encoding="utf-8")
        notes = (DOCS / "releases" / "v2.0.0.md").read_text(encoding="utf-8")
        for words in ("Text size", "Filter", "Read", "Sync now", "Emergency Kit", "Is my data healthy?"):
            self.assertIn(words, page)
            self.assertIn(words, notes)


if __name__ == "__main__":
    unittest.main()
