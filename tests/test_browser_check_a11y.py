"""Tests for the accessibility sweep (decisions 0201, 0204): contrast maths, headings, target spacing, Tab order, zoom, forced colours, messages after a send, and made-up pages whose every fault is found."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import a11y  # noqa: E402
import browser_check  # noqa: E402

WHITE = (255.0, 255.0, 255.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)


class ContrastTests(unittest.TestCase):
    def test_black_on_white_is_21_and_a_colour_on_itself_is_1(self):
        self.assertAlmostEqual(a11y.contrast(BLACK, WHITE), 21.0, places=6)
        self.assertAlmostEqual(a11y.contrast(WHITE, BLACK), 21.0, places=6)
        self.assertAlmostEqual(a11y.contrast((92.0, 100.0, 94.0, 1.0), (92.0, 100.0, 94.0, 1.0)), 1.0)

    def test_known_ratios(self):
        grey = a11y.parse_colour("rgb(119, 119, 119)")  # #777 on white is the classic just-too-faint grey
        self.assertAlmostEqual(a11y.contrast(grey, WHITE), 4.48, places=2)
        self.assertAlmostEqual(a11y.contrast(a11y.parse_colour("rgb(118, 118, 118)"), WHITE), 4.54, places=2)

    def test_luminance_uses_the_srgb_curve(self):
        self.assertEqual(a11y.luminance(BLACK), 0.0)
        self.assertAlmostEqual(a11y.luminance(WHITE), 1.0)
        self.assertAlmostEqual(a11y.luminance((10.0, 10.0, 10.0, 1.0)), 10 / 255 / 12.92 * 1.0, places=9)  # linear part

    def test_parse_colour_reads_what_chromium_writes(self):
        self.assertEqual(a11y.parse_colour("rgb(31, 36, 32)"), (31.0, 36.0, 32.0, 1.0))
        self.assertEqual(a11y.parse_colour("rgba(0, 0, 0, 0)"), (0.0, 0.0, 0.0, 0.0))
        self.assertEqual(a11y.parse_colour("rgba(255, 0, 0, 0.5)"), (255.0, 0.0, 0.0, 0.5))
        self.assertEqual(a11y.parse_colour("transparent"), (0.0, 0.0, 0.0, 0.0))
        self.assertEqual(a11y.parse_colour("color(srgb 1 0 0 / 0.25)"), (255.0, 0.0, 0.0, 0.25))
        self.assertIsNone(a11y.parse_colour("oklch(0.5 0.1 120)"))
        self.assertIsNone(a11y.parse_colour("currentcolor"))

    def test_see_through_backgrounds_are_painted_over_the_first_opaque_one(self):
        # half black over white is mid grey; layers run from the element outwards
        grey = a11y.background(["rgba(0, 0, 0, 0)", "rgba(0, 0, 0, 0.5)", "rgb(255, 255, 255)"])
        self.assertEqual(grey, (127.5, 127.5, 127.5, 1.0))
        self.assertEqual(a11y.background(["rgba(0, 0, 0, 0)"]), WHITE)  # nothing opaque: the white canvas
        self.assertEqual(a11y.background(["rgb(22, 26, 23)"]), (22.0, 26.0, 23.0, 1.0))
        self.assertIsNone(a11y.background(["oklch(0.5 0.1 120)"]))

    def test_large_text_needs_3_and_other_text_4_5(self):
        self.assertEqual(a11y.required_ratio(17, 400), 4.5)
        self.assertEqual(a11y.required_ratio(24, 400), 3.0)
        self.assertEqual(a11y.required_ratio(19.2, 700), 3.0)
        self.assertEqual(a11y.required_ratio(18, 700), 4.5)

    def test_text_problems_name_the_element_the_scheme_and_the_ratio(self):
        rows = [["p.faint", "rgb(119, 119, 119)", ["rgb(255, 255, 255)"], None, 17, 400],
                ["h1", "rgb(119, 119, 119)", ["rgb(255, 255, 255)"], None, 25.6, 700],  # large: 3:1 is enough
                ["p.fine", "rgb(31, 36, 32)", ["rgba(0, 0, 0, 0)", "rgb(247, 246, 242)"], None, 17, 400]]
        self.assertEqual(a11y.text_problems(rows, "dark"),
                         ["p.faint: text contrast 4.48:1 in the dark colours, needs 4.5:1"])

    def test_half_transparent_text_is_blended_before_measuring(self):
        rows = [["span", "rgba(0, 0, 0, 0.3)", ["rgb(255, 255, 255)"], None, 17, 400]]
        self.assertEqual(len(a11y.text_problems(rows, "light")), 1)

    def test_words_over_a_gradient_must_read_on_every_colour_in_it(self):
        rows = [["span.chip", "rgb(0, 0, 0)", ["rgba(0, 0, 0, 0)"],
                 ["rgb(255, 255, 255)", "rgb(40, 40, 40)"], 13, 400]]
        self.assertEqual(len(a11y.text_problems(rows, "light")), 1)
        rows[0][3] = ["rgb(255, 255, 255)", "rgb(235, 235, 232)"]
        self.assertEqual(a11y.text_problems(rows, "light"), [])


class HeadingTests(unittest.TestCase):
    def test_one_h1_and_steps_of_one_downwards(self):
        self.assertEqual(a11y.heading_problems([(1, "Home"), (2, "A"), (3, "B"), (2, "C"), (4, "D")]),
                         ['heading h4 "D" skips from h2'])

    def test_going_back_up_any_number_of_levels_is_fine(self):
        self.assertEqual(a11y.heading_problems([(1, "Home"), (2, "A"), (3, "B"), (4, "C"), (2, "D")]), [])

    def test_no_h1_two_h1s_and_a_heading_before_the_h1(self):
        self.assertEqual(a11y.heading_problems([]), ["the page has 0 h1 headings; it needs exactly one"])
        self.assertEqual(a11y.heading_problems([(1, "A"), (1, "B")]),
                         ["the page has 2 h1 headings; it needs exactly one"])
        self.assertEqual(a11y.heading_problems([(2, "Early"), (1, "Title")]),
                         ['heading h2 "Early" comes before any h1'])


class TargetTests(unittest.TestCase):
    def test_a_big_target_passes(self):
        self.assertEqual(a11y.target_problems([["button", 0, 0, 44, 44, ""]]), [])

    def test_two_small_targets_side_by_side_fail(self):
        targets = [["button.a", 0, 0, 10, 10, ""], ["button.b", 12, 0, 10, 10, ""]]
        self.assertEqual(len(a11y.target_problems(targets)), 2)

    def test_a_small_target_with_room_around_it_passes_by_the_spacing_rule(self):
        # 20px tall links on lines 26px apart: their 24px circles neither touch each other nor the next link
        targets = [["a.one", 0, 0, 80, 20, ""], ["a.two", 0, 26, 80, 20, ""], ["a.three", 0, 52, 80, 20, ""]]
        self.assertEqual(a11y.target_problems(targets), [])

    def test_circles_of_two_small_targets_may_not_overlap(self):
        # centres 22px apart: each circle only touches the other box, but the two 24px circles overlap
        targets = [["a.one", 0, 0, 100, 20, ""], ["a.two", 0, 22, 100, 20, ""]]
        self.assertEqual(len(a11y.target_problems(targets)), 2)

    def test_exceptions_seen_by_the_browser_are_allowed(self):
        targets = [["a.inline", 0, 0, 10, 10, "inline"], ["input.check", 12, 0, 13, 13, "browser"]]
        self.assertEqual(a11y.target_problems(targets), [])

    def test_a_small_target_beside_an_allowed_one_still_counts_the_allowed_one(self):
        targets = [["button.small", 0, 0, 10, 10, ""], ["a.inline", 14, 0, 30, 10, "inline"]]
        self.assertEqual(a11y.target_problems(targets), ["button.small: target 10x10px, under 24x24 and too close to another"])

    def test_a_target_inside_another_is_one_place_to_press(self):
        self.assertEqual(a11y.target_problems([["a.card", 0, 0, 200, 60, ""], ["span.icon", 5, 5, 16, 16, ""]]), [])


class ReportTests(unittest.TestCase):
    def test_the_same_problem_on_many_pages_is_one_line(self):
        page = {"light": {"unnamed": ["input[name=q]"], "headings": [[1, "T"]]}, "dark": []}
        lines = a11y.report([dict(page, path="/a"), dict(page, path="/b"), dict(page, path="/c")])
        self.assertEqual(lines, ["/a and 2 more pages: input[name=q]: a form control or button with no name"])

    def test_a_clean_page_reports_nothing(self):
        self.assertEqual(a11y.report([{"path": "/", "light": {"headings": [[1, "Home"]]}, "dark": []}]), [])

    def test_long_reports_are_cut_with_a_count(self):
        page = {"path": "/", "light": {"links": [f"a{i}" for i in range(70)], "headings": [[1, "T"]]}, "dark": []}
        lines = a11y.report([page], limit=5)
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[-1], "... and 65 more")


class SkipLinkTests(unittest.TestCase):
    def test_a_page_whose_first_stop_is_not_a_skip_link_is_named(self):
        page = {"path": "/", "light": {"headings": [[1, "T"]], "skip": 'a.brand "Dashboard Plus"'}, "dark": []}
        self.assertEqual(a11y.page_problems(page), ['the first place Tab reaches is a.brand "Dashboard Plus", not a '
                                                    "link that skips to the page's content"])
        page["light"]["skip"] = ""
        self.assertEqual(a11y.page_problems(page), [])


def box(words: str, x: float, y: float, w: float = 40, h: float = 20, group: str = "") -> list:
    return [words, x, y, w, h, group]


def stops(*ats) -> list:
    return [{"at": at, "shown": True} for at in ats]


class TabOrderTests(unittest.TestCase):
    LINE = [box("a.one", 0, 0), box("a.two", 50, 0), box("a.three", 0, 30)]

    def test_forward_through_every_control_then_round_again_is_fine(self):
        self.assertEqual(a11y.tab_problems(self.LINE, stops(0, 1, 2, None, 0)), [])
        self.assertEqual(a11y.tab_problems(self.LINE, stops(0, 1, 2, None)), [])  # left the page: also fine

    def test_a_control_never_reached_is_named(self):
        self.assertEqual(a11y.tab_problems(self.LINE, stops(0, 2, 0)), ["Tab never reaches a.two"])

    def test_coming_back_before_the_end_is_a_trap(self):
        self.assertIn("the keyboard is stuck: Tab comes back to a.two before reaching every control",
                      a11y.tab_problems(self.LINE, stops(0, 1, 1, 1)))

    def test_a_jump_back_in_page_order_is_named(self):
        self.assertIn("Tab jumps back from a.three to a.two, against the page order",
                      a11y.tab_problems(self.LINE, stops(0, 2, 1, 0)))

    def test_left_along_a_line_and_back_up_a_column_go_against_reading_order(self):
        swapped = [box("a.right", 50, 0), box("a.left", 0, 0)]  # in page order, but drawn the other way round
        self.assertEqual(a11y.tab_problems(swapped, stops(0, 1, 0)),
                         ["Tab goes left along the same line, from a.right to a.left"])
        column = [box("a.lower", 0, 40), box("a.upper", 0, 0)]
        self.assertEqual(a11y.tab_problems(column, stops(0, 1, 0)),
                         ["Tab goes back up the page, from a.lower to a.upper"])
        cards = [box("a.card-one-end", 0, 300), box("a.card-two", 400, 0)]  # the next card, up in the next column
        self.assertEqual(a11y.tab_problems(cards, stops(0, 1, 0)), [])

    def test_unseen_stops_and_radio_groups(self):
        radios = [box("input.a", 0, 0, group="radio size"), box("input.b", 50, 0, group="radio size"), box("button", 0, 30)]
        self.assertEqual(a11y.tab_problems(radios, stops(0, 2, 0)), [])  # one stop for the group
        hidden = [{"at": 0, "shown": True}, {"at": "a.offscreen", "shown": False}, {"at": 1, "shown": False}]
        self.assertEqual(a11y.tab_problems([box("a.first", 0, 0), box("a.second", 0, 30)], hidden),
                         ["Tab lands on a.offscreen, which cannot be seen", "Tab lands on a.second, which cannot be seen"])


class ZoomForcedSentTests(unittest.TestCase):
    def test_zoom_names_sideways_scroll_scrolling_boxes_and_cut_words(self):
        zoom = {"zoom": "200%", "width": 640, "page": 700, "scrollers": ["div.wide"],
                "spacing": {"cut": ['button "Save": words cut off'], "width": 640, "page": 700}}
        self.assertEqual(a11y.zoom_problems(zoom), [
            "at 200% zoom the page is 700px wide on a 640px screen, so it scrolls sideways",
            "div.wide: scrolls sideways at 200% zoom but holds no table, chart or code",
            'button "Save": words cut off at 200% zoom with wider text spacing'])
        zoom.update(page=640, scrollers=[], spacing={"cut": [], "width": 640, "page": 660})
        self.assertEqual(a11y.zoom_problems(zoom), [
            "with wider text spacing at 200% zoom the page is 660px wide on a 640px screen, so it scrolls sideways"])

    def test_forced_colours_problems_are_worded_for_each_part(self):
        said = a11y.forced_problems({"controls": ["button"], "focus": ["a"], "marks": ["rect.chart-bar"],
                                     "chips": ["span.cal-chip"], "pressed": ['button "1"']})
        self.assertEqual(len(said), 5)
        self.assertTrue(all("with forced colours" in s for s in said))

    def test_messages_after_a_send_must_be_announced_and_have_the_keyboard(self):
        fine = {"messages": ['p.notice "Saved."'], "unannounced": [], "focus": 'p.notice "Saved."', "focusOk": True}
        self.assertEqual(a11y.sent_problems(fine), [])
        bad = {"messages": ['p.notice "Saved."'], "unannounced": ['p.notice "Saved."'], "focus": "the top of the page",
               "focusOk": False}
        self.assertEqual(a11y.sent_problems(bad), [
            'p.notice "Saved.": a message shown after a form is sent, not in a role=status or role=alert region, so a '
            "screen reader may not say it",
            'after a form is sent the keyboard is on the top of the page, not on the message p.notice "Saved."'])


FIXTURE = """<!doctype html><html lang="en"><head><style>
  body { background: #fff; color: #000; font: 17px/1.5 sans-serif; }
  .faint { color: #777; }
  @media (prefers-color-scheme: dark) { body { background: #000; color: #fff; } a { color: #9cf; } .dark-only { color: #333; } }
  .tiny { width: 10px; height: 10px; padding: 0; border: 0; margin: 0; }
  .no-ring:focus { outline: none; }
</style></head><body>
<a href="#title">Skip to the title</a>
<h2>Before the title</h2><h1 id="title">Title</h1><h3>Skipped a level</h3>
<p>Named: <label>Your name <input type="text" name="named"></label> and a <a href="#x">link in a sentence</a>.</p>
<p><input type="text" name="nameless"> <button type="button" name="empty"></button></p>
<p><img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width="30" height="30"> <img alt="" width="30" height="30"
   src="data:image/gif;base64,R0lGODlhAQABAAAAACw="> <svg width="30" height="30" class="shape"><rect width="30" height="30"/></svg>
   <svg width="30" height="30" aria-hidden="true"><rect width="30" height="30"/></svg></p>
<p><a href="#nowhere" class="blank" style="display:inline-block;width:30px;height:30px"></a></p>
<p class="faint">Too faint in the light</p>
<p class="dark-only">Faint only in the dark</p>
<div style="display:flex"><button class="tiny" aria-label="First"></button><button class="tiny" aria-label="Second"></button></div>
<p><a href="#y" class="no-ring" style="display:inline-block;padding:10px">No focus ring</a></p>
<p><a href="#z" style="display:inline-block;padding:10px">Ordinary link</a></p>
</body></html>"""

READ = """const { chromium } = require('playwright');
const { readA11y } = require(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent(require('fs').readFileSync(process.argv[2], 'utf8'));
  console.log(JSON.stringify(await readA11y(page, '/fixture')));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });"""


class BrowserFactsTests(unittest.TestCase):
    """The page side (tools/browser_a11y.js) on a made-up page with one of each fault; skipped without a browser."""

    def test_every_kind_of_fault_on_the_made_up_page_is_reported(self):
        reason = browser_check.unavailable()
        if reason:
            self.skipTest(f"No browser here: {reason}")
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "fixture.html"
            page.write_text(FIXTURE, encoding="utf-8")
            result = subprocess.run(["node", "-e", READ, str(ROOT / "tools" / "browser_a11y.js"), str(page)],
                                    cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        problems = a11y.page_problems(json.loads(result.stdout))
        said = "\n".join(problems)
        expected = ['heading h2 "Before the title" comes before any h1', 'heading h3 "Skipped a level" skips from h1',
                    "input[name=nameless]: a form control or button with no name",
                    "button[name=empty]: a form control or button with no name",
                    "img: a picture with no text", "svg.shape: a picture with no text",
                    "a.blank: a link with no words",
                    'p.faint "Too faint in the light": text contrast 4.48:1 in the light colours',
                    'p.dark-only "Faint only in the dark": text contrast 1.66:1 in the dark colours',
                    "button.tiny: target 10x10px", 'a.no-ring "No focus ring": no visible change']
        for words in expected:
            self.assertIn(words, said)
        self.assertEqual(sum("p.faint" in p for p in problems), 1, said)  # #777 on black is 4.68:1, enough
        for fine in ("input[name=named]", "link in a sentence", "Ordinary link", "img: a picture with no text\nimg"):
            self.assertNotIn(fine, said)
        self.assertNotIn('p.dark-only "Faint only in the dark": text contrast', "\n".join(
            p for p in problems if "light" in p))


ROUND_TWO = """<!doctype html><html lang="en"><head><style>
  body { background: #fff; color: #000; font: 17px/1.15 sans-serif; margin: 0; }
  .filled { border: 0; background: green; color: #fff; }
  .tight { line-height: 1.1; height: 1.2em; overflow: hidden; }
  .spill { display: block; line-height: 1.1; height: 1.2em; }
  .chart-bar { fill: Canvas; stroke: none; }
</style></head><body>
<a href="#main" class="skip">Skip to main content</a>
<main id="main"><h1>Round two</h1>
<p class="notice">Saved, but said nowhere.</p>
<div style="display:flex;flex-direction:row-reverse;width:300px"><a href="#1">First in page order</a> <a href="#2">Second</a></div>
<p><a href="#early" tabindex="2">Jumps the queue</a></p>
<p><button class="filled">Filled</button> <button class="filled" aria-pressed="true">Same</button>
   <button class="filled" aria-pressed="false">Same</button></p>
<p class="tight">Words that fit until spaced</p>
<span class="spill">Spills</span>
<div style="overflow-x:auto;width:100px"><span style="display:inline-block;width:300px">A wide line of words</span></div>
<svg class="chart-svg" width="40" height="40" role="img" aria-label="A bar"><rect class="chart-bar" width="20" height="20"/></svg>
</main></body></html>"""

READ_TWO = """const { chromium } = require('playwright');
const tools = require(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const sent = [];
  await page.exposeFunction('reportSent', (json) => sent.push(JSON.parse(json)));
  await page.addInitScript(tools.sentScript);
  await page.goto('file://' + process.argv[2]);
  await page.waitForFunction(() => document.readyState === 'complete');
  const out = [await tools.readKeyboard(page, '/two'), await tools.readZoomed(page, '/two', '100%'),
               await tools.readForced(page, '/two')];
  await new Promise((done) => setTimeout(done, 100));
  out.push({ path: '/two', sent: sent[0] });
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });"""


class RoundTwoBrowserTests(unittest.TestCase):
    """The round 2 readers (decision 0204) on a made-up page with one of each fault; skipped without a browser."""

    def test_every_round_two_fault_on_the_made_up_page_is_reported(self):
        reason = browser_check.unavailable()
        if reason:
            self.skipTest(f"No browser here: {reason}")
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "two.html"
            page.write_text(ROUND_TWO, encoding="utf-8")
            result = subprocess.run(["node", "-e", READ_TWO, str(ROOT / "tools" / "browser_a11y.js"), str(page)],
                                    cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        said = "\n".join(p for facts in json.loads(result.stdout) for p in a11y.page_problems(facts))
        expected = ['Tab goes left along the same line, from a "First in page order" to a "Second"',
                    'Tab jumps back from', 'to a "Jumps the queue", against the page order',
                    'p.tight "Words that fit until spaced": words cut off at 100% zoom with wider text spacing',
                    'span.spill "Spills": words spill out of their box at 100% zoom',
                    'div "A wide line of words": scrolls sideways at 100% zoom but holds no table, chart or code',
                    'button.filled "Filled": with forced colours this control has no edge',
                    'button.filled "Same": with forced colours a pressed button looks the same',
                    "rect.chart-bar: with forced colours this chart mark is drawn in the background colour",
                    'p.notice "Saved, but said nowhere.": a message shown after a form is sent, not in a role=status']
        for words in expected:
            self.assertIn(words, said)
        self.assertNotIn("Tab never reaches", said)
        self.assertNotIn("a.skip", said)


if __name__ == "__main__":
    unittest.main()
