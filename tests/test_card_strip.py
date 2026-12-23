import re
import subprocess
import unittest

from markupsafe import Markup

from build import ROOT, _load_evidence_index, create_environment

CARDS = [Markup('<article class="card">One</article>'), Markup('<article class="card">Two</article>')]


class CardStripTests(unittest.TestCase):
    def render_strip(self, items=CARDS, **values):
        template = create_environment().from_string(
            '{% from "components/card_strip.html.jinja" import card_strip %}'
            "{{ card_strip(items, **values) }}"
        )
        values = {"id": "news", "label": "News", **values}
        return template.render(items=items, values=values)

    def test_strip_is_a_named_group_around_a_list(self):
        output = self.render_strip()
        self.assertIn('<div class="card-strip" id="news" role="group" aria-label="News" data-card-strip>', output)
        self.assertIn('<ul class="card-strip-track scroll-smooth" id="news-track" role="list" data-card-strip-track>', output)
        self.assertEqual(output.count("<li>"), 2)
        self.assertIn('<li><article class="card">One</article></li>', output)
        named = self.render_strip(label="", labelledby="heading")
        self.assertIn('aria-labelledby="heading"', named)

    def test_controls_stay_hidden_without_script_and_name_their_track(self):
        output = self.render_strip(previous_label="Zurück", next_label="Weiter")
        self.assertIn('<div class="card-strip-controls" data-card-strip-controls hidden>', output)
        self.assertRegex(output, r'<button class="[^"]*card-strip-previous[^"]*" type="button" aria-label="Zurück" aria-controls="news-track">')
        self.assertRegex(output, r'<button class="[^"]*card-strip-next[^"]*" type="button" aria-label="Weiter" aria-controls="news-track">')
        self.assertIn('<span class="card-strip-line" aria-hidden="true">', output)
        self.assertNotIn("data-card-strip-ready", output)

    def test_values_are_escaped(self):
        output = self.render_strip(items=["<b>x</b>"], label='"N"', extra_class='c" d')
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", output)
        self.assertIn('aria-label="&#34;N&#34;"', output)
        self.assertIn('class="card-strip c&#34; d"', output)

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
                    self.render_strip(**values)

    def test_runtime_moves_by_whole_cards_in_reading_direction(self):
        script = """
import assert from "node:assert/strict";
import CardStrip from "./src/js/components/card-strip.js";
const move = (direction, { rtl = false, inView = 3, padding = 8 } = {}) => {
  const moves = [];
  const card = (index) => ({ getBoundingClientRect: () => ({ left: (rtl ? -1 : 1) * index * 116.4, width: 100.4 }) });
  const strip = Object.create(CardStrip.prototype);
  strip._track = {
    children: [card(0), card(1)],
    clientWidth: Math.round(inView * 116.4 - 16 + 2 * padding),
    scrollBy: ({ left }) => moves.push(Math.round(left * 10) / 10),
  };
  strip._window = { getComputedStyle: () => ({
    direction: rtl ? "rtl" : "ltr", paddingLeft: `${padding}px`, paddingRight: `${padding}px`,
  }) };
  strip[direction]();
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
  const strip = Object.create(CardStrip.prototype);
  const style = {};
  let ready = false;
  strip._element = { toggleAttribute: (name, on) => { ready = on; } };
  strip._track = { scrollLeft, scrollWidth, clientWidth };
  strip._controls = { hidden: null, style: { setProperty: (name, value) => { style[name] = Number(value); } } };
  strip._previous = attributes();
  strip._next = attributes();
  strip.refresh();
  return [ready, strip._controls.hidden, strip._previous.values["aria-disabled"], strip._next.values["aria-disabled"],
    style["--moo-card-strip-from"], style["--moo-card-strip-share"]];
};
assert.deepEqual(state(0), [true, false, "true", "false", 0, 1 / 3]);
assert.deepEqual(state(300), [true, false, "false", "false", 1 / 3, 1 / 3]);
assert.deepEqual(state(-300), [true, false, "false", "false", 1 / 3, 1 / 3]);
assert.deepEqual(state(599.5), [true, false, "false", "true", 599.5 / 900, 1 / 3]);
assert.deepEqual(state(0, { scrollWidth: 300 }), [false, true, "true", "true", 0, 1]);
assert.throws(() => new CardStrip(null), /data-card-strip/);
assert.equal(CardStrip.getInstance(null), null);
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_scrollbar_is_hidden_only_while_the_controls_replace_it(self):
        source = (ROOT / "scss/components/_card_strip.scss").read_text(encoding="utf-8")
        self.assertEqual(source.count("scrollbar-width"), 1)
        self.assertRegex(source, r"\.card-strip\[data-card-strip-ready\] > \.card-strip-track \{\s*scrollbar-width: none;")
        # The width comes from the container, never from the row of cards.
        self.assertIn("contain: inline-size;", source)
        root = re.search(r"^\.card-strip \{(.*?)\n\}", source, re.DOTALL | re.MULTILINE).group(1)
        self.assertIn("  width: 100%;", root)

    def test_source_evidence_does_not_claim_release_certification(self):
        evidence = _load_evidence_index()["card-strip"]
        self.assertEqual(evidence["latestEvidence"]["status"], "source-checked")
        self.assertFalse(evidence["accepted"])


if __name__ == "__main__":
    unittest.main()
