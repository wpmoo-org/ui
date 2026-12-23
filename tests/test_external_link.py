import re
import unittest

from build import ROOT


class ExternalLinkTests(unittest.TestCase):
    def test_arrow_uses_the_link_colour_and_the_reading_direction(self):
        source = (ROOT / "scss/utilities/_external_link.scss").read_text(encoding="utf-8")
        arrow = re.search(r"^\.external-link::after \{(.*?)\n\}", source, re.DOTALL | re.MULTILINE).group(1)
        self.assertIn("background-color: currentColor;", arrow)
        self.assertIn("margin-inline-start:", arrow)
        self.assertEqual(arrow.count("mask: escape-svg($moo-external-link-icon)"), 2)
        self.assertIn(".external-link:dir(rtl)::after", source)
        # Forced colours drop author backgrounds, and the arrow is one.
        forced = source.split("@media (forced-colors: active)")[1]
        self.assertIn("background-color: LinkText;", forced)

    def test_utility_is_compiled_inside_the_moo_scope(self):
        scope = (ROOT / "scss/foundations/_scope.scss").read_text(encoding="utf-8")
        self.assertIn('@import "../utilities/external_link";', scope)


if __name__ == "__main__":
    unittest.main()
