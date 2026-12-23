import re
import subprocess
import unittest

from markupsafe import Markup

from build import ROOT, _load_evidence_index, create_environment

CARDS = [Markup('<article class="card">One</article>'), Markup('<article class="card">Two</article>')]


class CardCarouselTests(unittest.TestCase):
    def render_carousel(self, items=CARDS, **values):
        template = create_environment().from_string(
            '{% from "components/card_carousel.html.jinja" import card_carousel %}'
            "{{ card_carousel(items, **values) }}"
        )
        values = {"id": "news", "label": "News", **values}
        return template.render(items=items, values=values)

    def test_carousel_is_a_named_group_around_a_list(self):
        output = self.render_carousel()
        self.assertIn('<div class="card-carousel" id="news" role="group" aria-label="News" data-card-carousel>', output)
        self.assertIn('<ul class="card-carousel-track scroll-smooth" id="news-track" role="list" data-card-carousel-track>', output)
        self.assertEqual(output.count("<li>"), 2)
        self.assertIn('<li><article class="card">One</article></li>', output)
        named = self.render_carousel(label="", labelledby="heading")
        self.assertIn('aria-labelledby="heading"', named)

    def test_controls_stay_hidden_without_script_and_name_their_track(self):
        output = self.render_carousel(previous_label="Zurück", next_label="Weiter")
        self.assertIn('<div class="card-carousel-controls" data-card-carousel-controls hidden>', output)
        self.assertRegex(output, r'<button class="[^"]*card-carousel-previous[^"]*" type="button" aria-label="Zurück" aria-controls="news-track">')
        self.assertRegex(output, r'<button class="[^"]*card-carousel-next[^"]*" type="button" aria-label="Weiter" aria-controls="news-track">')
        self.assertIn('<span class="card-carousel-line" aria-hidden="true">', output)
        self.assertNotIn("data-card-carousel-ready", output)

    def test_values_are_escaped(self):
        output = self.render_carousel(items=["<b>x</b>"], label='"N"', extra_class='c" d')
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", output)
        self.assertIn('aria-label="&#34;N&#34;"', output)
        self.assertIn('class="card-carousel c&#34; d"', output)

    def test_invalid_input_fails(self):
        for values, message in (
            ({"items": []}, "requires at least one item"),
            ({"id": " "}, "id is required"),
            ({"label": ""}, "exactly one of label or labelledby"),
            ({"labelledby": "x"}, "exactly one of label or labelledby"),
            ({"next_label": ""}, "buttons require a label"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(Exception, message):
                    self.render_carousel(**values)

    def test_runtime_moves_by_whole_cards_in_reading_direction(self):
        script = """
import assert from "node:assert/strict";
import CardCarousel from "./src/js/components/card-carousel.js";
const move = (direction, { rtl = false, inView = 3, padding = 8 } = {}) => {
  const moves = [];
  const card = (index) => ({ getBoundingClientRect: () => ({ left: (rtl ? -1 : 1) * index * 116.4, width: 100.4 }) });
  const carousel = Object.create(CardCarousel.prototype);
  carousel._track = {
    children: [card(0), card(1)],
    clientWidth: Math.round(inView * 116.4 - 16 + 2 * padding),
    scrollBy: ({ left }) => moves.push(Math.round(left * 10) / 10),
  };
  carousel._window = { getComputedStyle: () => ({
    direction: rtl ? "rtl" : "ltr", paddingLeft: `${padding}px`, paddingRight: `${padding}px`,
  }) };
  carousel[direction]();
  return moves;
};
assert.deepEqual(move("next"), [349.2]);
assert.deepEqual(move("previous"), [-349.2]);
assert.deepEqual(move("next", { rtl: true }), [-349.2]);
assert.deepEqual(move("previous", { rtl: true }), [349.2]);
assert.deepEqual(move("next", { inView: 1.15 }), [116.4]);

const state = (scrollLeft, { scrollWidth = 900, clientWidth = 300 } = {}) => {
  const attributes = () => {
    const values = {};
    return { values, setAttribute: (name, value) => { values[name] = value; } };
  };
  const carousel = Object.create(CardCarousel.prototype);
  const style = {};
  let ready = false;
  carousel._element = { toggleAttribute: (name, on) => { ready = on; } };
  carousel._track = { scrollLeft, scrollWidth, clientWidth };
  carousel._controls = { hidden: null, style: { setProperty: (name, value) => { style[name] = Number(value); } } };
  carousel._previous = attributes();
  carousel._next = attributes();
  carousel.refresh();
  return [ready, carousel._controls.hidden, carousel._previous.values["aria-disabled"], carousel._next.values["aria-disabled"],
    style["--moo-card-carousel-from"], style["--moo-card-carousel-share"]];
};
assert.deepEqual(state(0), [true, false, "true", "false", 0, 1 / 3]);
assert.deepEqual(state(300), [true, false, "false", "false", 1 / 3, 1 / 3]);
assert.deepEqual(state(-300), [true, false, "false", "false", 1 / 3, 1 / 3]);
assert.deepEqual(state(599.5), [true, false, "false", "true", 599.5 / 900, 1 / 3]);
assert.deepEqual(state(0, { scrollWidth: 300 }), [false, true, "true", "true", 0, 1]);
assert.throws(() => new CardCarousel(null), /data-card-carousel/);
assert.equal(CardCarousel.getInstance(null), null);
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_scrollbar_is_hidden_only_while_the_controls_replace_it(self):
        source = (ROOT / "scss/components/_card_carousel.scss").read_text(encoding="utf-8")
        self.assertEqual(source.count("scrollbar-width"), 1)
        self.assertRegex(source, r"\.card-carousel\[data-card-carousel-ready\] > \.card-carousel-track \{\s*scrollbar-width: none;")
        # The width comes from the container, never from the row of cards.
        self.assertIn("contain: inline-size;", source)
        root = re.search(r"^\.card-carousel \{(.*?)\n\}", source, re.DOTALL | re.MULTILINE).group(1)
        self.assertIn("  width: 100%;", root)

    def test_source_evidence_does_not_claim_release_certification(self):
        evidence = _load_evidence_index()["card-carousel"]
        self.assertEqual(evidence["latestEvidence"]["status"], "source-checked")
        self.assertFalse(evidence["accepted"])


if __name__ == "__main__":
    unittest.main()
