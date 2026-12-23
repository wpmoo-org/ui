import unittest

from build import ROOT, _load_evidence_index, create_environment

LOGO = {"name": "Lumen Press", "src": "lumen.svg", "width": 300, "height": 100}


class LogoCloudTests(unittest.TestCase):
    def render_cloud(self, *items, **values):
        template = create_environment().from_string(
            '{% from "components/logo_cloud.html.jinja" import logo_cloud %}'
            "{{ logo_cloud(items, **values) }}"
        )
        values.setdefault("label", "Partners")
        return template.render(items=list(items), values=values)

    def test_logos_are_a_named_list_of_images_with_reserved_size(self):
        output = self.render_cloud(LOGO, dict(LOGO, name="Birch", href="/birch/"), id="logos")
        self.assertIn('<ul class="logo-cloud" id="logos" role="list" aria-label="Partners">', output)
        self.assertEqual(output.count("<li>"), 2)
        self.assertIn('<span class="logo-cloud-item">', output)
        self.assertIn('<a class="logo-cloud-item" href="/birch/">', output)
        self.assertIn(
            '<img class="logo-cloud-image" src="lumen.svg" alt="Lumen Press" width="300" height="100" '
            'loading="lazy" decoding="async">',
            output,
        )
        named = self.render_cloud(LOGO, label="", labelledby="heading")
        self.assertIn('aria-labelledby="heading"', named)
        self.assertNotIn("aria-label=", named)

    def test_grid_and_text_fallback(self):
        output = self.render_cloud({"name": "Harbour Trust"}, layout="grid", extra_class="mt-4")
        self.assertIn('class="logo-cloud logo-cloud-grid mt-4"', output)
        self.assertIn('<span class="logo-cloud-name">Harbour Trust</span>', output)
        self.assertNotIn("<img", output)

    def test_dark_mode_choices(self):
        swapped = self.render_cloud(dict(LOGO, dark_src="lumen-dark.svg"))
        self.assertIn('class="logo-cloud-image logo-cloud-image-light" src="lumen.svg" alt="Lumen Press"', swapped)
        self.assertIn('class="logo-cloud-image logo-cloud-image-dark" src="lumen-dark.svg" alt="Lumen Press"', swapped)
        # Inverting is the default and needs no class of its own.
        self.assertIn('<img class="logo-cloud-image" ', self.render_cloud(dict(LOGO, dark="invert")))
        for dark in ("mono", "keep", "sheet"):
            with self.subTest(dark=dark):
                expected = f'<img class="logo-cloud-image logo-cloud-image-{dark}" src="lumen.svg"'
                self.assertIn(expected, self.render_cloud(dict(LOGO, dark=dark)))
                self.assertIn(expected, self.render_cloud(LOGO, dark=dark))
        mixed = self.render_cloud(
            LOGO, dict(LOGO, dark="invert"), dict(LOGO, dark_src="lumen-dark.svg"), dark="mono"
        )
        self.assertEqual(mixed.count("logo-cloud-image-mono"), 1)
        self.assertIn('<img class="logo-cloud-image" ', mixed)
        self.assertIn("logo-cloud-image-dark", mixed)

    def test_values_are_escaped(self):
        output = self.render_cloud(
            {"name": '<b>"x"', "src": 'a" onerror="b', "href": '"><i>'}, label='"L"', id='i" j', extra_class='c" d'
        )
        self.assertNotIn("<b>", output)
        self.assertNotIn("<i>", output)
        self.assertNotIn('onerror="', output)
        self.assertIn('aria-label="&#34;L&#34;"', output)

    def test_invalid_input_fails(self):
        cases = (
            ((), {}, "requires at least one item"),
            ((LOGO,), {"label": ""}, "exactly one of label or labelledby"),
            ((LOGO,), {"labelledby": "x"}, "exactly one of label or labelledby"),
            ((LOGO,), {"layout": "wall"}, "Unknown Logo Cloud layout"),
            ((LOGO,), {"dark": "black"}, "Unknown Logo Cloud dark value"),
            (({"src": "a.svg"},), {}, "item name is required"),
            ((dict(LOGO, dark="black"),), {}, "Unknown Logo Cloud item dark value"),
            ((dict(LOGO, dark="keep", dark_src="b.svg"),), {}, "dark_src needs a src"),
            (({"name": "A", "dark_src": "b.svg"},), {}, "dark_src needs a src"),
        )
        for items, values, message in cases:
            with self.subTest(message=message, values=values):
                with self.assertRaisesRegex(Exception, message):
                    self.render_cloud(*items, **values)

    def test_dark_mode_rules_leave_forced_colours_alone(self):
        source = (ROOT / "scss/components/_logo_cloud.scss").read_text(encoding="utf-8")
        start = source.index("@media (forced-colors: none) {")
        end = source.index("\n}\n", start)
        dark, outside = source[start:end], source[:start] + source[end:]
        # System colours can turn the page either way, so the theme decides
        # nothing there and only the file for light grounds is displayed.
        self.assertNotIn('data-bs-theme="dark"', outside)
        self.assertRegex(outside, r"\n\.logo-cloud-image-dark \{\s*display: none;")
        self.assertRegex(dark, r'\[data-bs-theme="dark"\] \.logo-cloud-image-light \{\s*display: none;')
        self.assertRegex(dark, r'\[data-bs-theme="dark"\] \.logo-cloud-image-dark \{\s*display: block;')
        # The unchanged logos come after the inverted default they undo.
        self.assertLess(dark.index("filter: invert(1)"), dark.index("filter: none"))
        self.assertIn("forced-color-adjust: none", outside)

    def test_source_evidence_does_not_claim_release_certification(self):
        evidence = _load_evidence_index()["logo-cloud"]
        self.assertEqual(evidence["latestEvidence"]["status"], "source-checked")
        self.assertFalse(evidence["accepted"])


if __name__ == "__main__":
    unittest.main()
