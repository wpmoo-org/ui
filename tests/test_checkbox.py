from __future__ import annotations

from build import create_environment
from tests.helpers import ROOT, CatalogTestCase


COMPONENT = ROOT / "src/components/checkbox.html.jinja"
PAGE = ROOT / "site/src/pages/components/checkbox.html.jinja"
CHECKBOX_SCSS = ROOT / "scss/components/_checkbox.scss"
FORMS_SETTINGS = ROOT / "scss/settings/_forms.scss"


class CheckboxTests(CatalogTestCase):
    def render_checkbox(self, call: str) -> str:
        self.assertTrue(COMPONENT.is_file(), "Checkbox macro is not implemented")
        template = create_environment().from_string(
            '{% from "components/checkbox.html.jinja" import checkbox %}'
            f"{{{{ {call} }}}}"
        )
        return " ".join(template.render().split())

    def test_checkbox_renders_sibling_input_and_label(self) -> None:
        self.assertEqual(
            self.render_checkbox('checkbox("c1", label="Accept")'),
            '<div class="form-check"> <input class="form-check-input"'
            ' type="checkbox" id="c1"> <label class="form-check-label"'
            ' for="c1">Accept</label> </div>',
        )

    def test_checkbox_checked_and_disabled_are_space_separated(self) -> None:
        output = self.render_checkbox(
            'checkbox("c2", label="Accept", checked=true, disabled=true)'
        )
        self.assertIn('id="c2" checked disabled>', output)

    def test_checkbox_supports_aria_label_without_visible_label(self) -> None:
        output = self.render_checkbox('checkbox("c3", aria_label="Accept")')
        self.assertIn('aria-label="Accept"', output)
        self.assertNotIn("form-check-label", output)

    def test_checkbox_supports_input_attrs_and_label_wrapper(self) -> None:
        output = self.render_checkbox(
            'checkbox("c6", aria_label="Select row", '
            'input_attrs="data-select-row", label_wrapper=true)'
        )

        self.assertTrue(output.startswith('<label class="form-check">'))
        self.assertIn('data-select-row', output)
        self.assertIn('aria-label="Select row"', output)

    def test_checkbox_requires_exactly_one_of_label_or_aria_label(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "Checkbox requires exactly one of label or aria_label"
        ):
            self.render_checkbox('checkbox("c")')
        with self.assertRaisesRegex(
            ValueError, "Checkbox requires exactly one of label or aria_label"
        ):
            self.render_checkbox('checkbox("c", label="A", aria_label="B")')

    def test_checkbox_requires_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "Checkbox id is required"):
            self.render_checkbox('checkbox("   ", label="Accept")')

    def test_checkbox_label_wrapper_rejects_visible_label(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "Checkbox label_wrapper requires aria_label"
        ):
            self.render_checkbox('checkbox("c7", label="Accept", label_wrapper=true)')

    def test_checkbox_invalid_adds_is_invalid_class(self) -> None:
        output = self.render_checkbox('checkbox("c4", label="Accept", invalid=true)')

        self.assertIn('class="form-check-input is-invalid"', output)
        self.assertIn('aria-invalid="true"', output)

    def test_checkbox_description_renders_form_text(self) -> None:
        output = self.render_checkbox(
            'checkbox("c5", label="Accept", description="Details here.")'
        )
        self.assertIn(
            '<div class="form-text" id="c5-description">Details here.</div>',
            output,
        )
        self.assertIn('aria-describedby="c5-description"', output)

    def render_group(self, call: str) -> str:
        template = create_environment().from_string(
            '{% from "components/checkbox.html.jinja" import checkbox_group %}'
            f"{{{{ {call} }}}}"
        )
        return " ".join(template.render().split())

    def test_checkbox_group_cards_render_choice_cards_with_checkboxes(self) -> None:
        output = self.render_group(
            'checkbox_group("support", "Support", ['
            '{"id": "support-a", "value": "a", "label": "Mentoring", "description": "Coach a team.", "checked": true},'
            '{"id": "support-b", "name": "support_b", "label": "Jury"}'
            '], variant="cards")'
        )

        self.assertTrue(output.startswith('<fieldset class="checkbox-group"> <legend class="form-label">Support</legend>'))
        self.assertEqual(output.count('<div class="form-check form-check-card">'), 2)
        self.assertIn(
            '<input class="form-check-input" type="checkbox" name="support" id="support-a" value="a" checked'
            ' aria-labelledby="support-a-label" aria-describedby="support-a-description">',
            output,
        )
        self.assertIn('name="support_b" id="support-b"', output)
        self.assertIn(
            '<label class="form-check-label" for="support-a"> <span class="form-check-card-content">'
            ' <span class="form-check-card-title" id="support-a-label">Mentoring</span>'
            ' <span class="form-text" id="support-a-description">Coach a team.</span> </span> </label>',
            output,
        )
        self.assertNotIn('type="radio"', output)
        self.assertNotIn(" required", output)

    def test_checkbox_group_default_invalid_and_bare(self) -> None:
        output = self.render_group(
            'checkbox_group("topics", "", [{"id": "t-a", "label": "A"}], bare=true,'
            ' invalid=true, feedback="Pick at least one.")'
        )

        self.assertFalse(output.startswith("<fieldset"))
        self.assertIn('<div class="form-check"> <input class="form-check-input is-invalid"', output)
        self.assertIn('aria-invalid="true" aria-describedby="topics-feedback"', output)
        self.assertIn('<div class="invalid-feedback d-block" id="topics-feedback">Pick at least one.</div>', output)

    def test_checkbox_group_rejects_missing_fields_and_unknown_variant(self) -> None:
        for call, message in (
            ('checkbox_group(" ", "L", [{"id": "a", "label": "A"}])', "Checkbox Group name is required"),
            ('checkbox_group("n", " ", [{"id": "a", "label": "A"}])', "Checkbox Group legend is required"),
            ('checkbox_group("n", "L", [])', "Checkbox Group requires at least one item"),
            ('checkbox_group("n", "L", [{"id": " ", "label": "A"}])', "Checkbox Group item id is required"),
            ('checkbox_group("n", "L", [{"id": "a", "label": " "}])', "Checkbox Group item label is required"),
            ('checkbox_group("n", "L", [{"id": "a", "label": "A"}], variant="tiles")', "Unknown Checkbox Group variant"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.render_group(call)

    def test_checked_glyph_uses_right_and_bottom_border_geometry(self) -> None:
        settings = FORMS_SETTINGS.read_text(encoding="utf-8")
        component = CHECKBOX_SCSS.read_text(encoding="utf-8")

        self.assertIn(
            "$moo-form-checkmark-border-width: 0 0.14em 0.14em 0 !default;",
            settings,
        )
        self.assertNotIn(
            "$moo-form-checkmark-border-width: 0 0 0.14em 0.14em !default;",
            settings,
        )
        self.assertIn(
            "border-width: $moo-form-checkmark-border-width;",
            component,
        )

    def test_page_uses_render_rtl_example(self) -> None:
        source = PAGE.read_text(encoding="utf-8")

        self.assertIn('render_rtl_example(', source)
        self.assertIn('"checkbox"', source)
        self.assertIn("rtl_arabic", source)
        self.assertIn("rtl_hebrew", source)
        self.assertIn("rtl_english", source)
        self.assertIn("dir=\"rtl\"", source)
        self.assertNotIn('{% from "components/tabs.html.jinja" import tabs %}', source)

        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.read_output("components/checkbox.html")
        self.assertIn("checkbox-direction-tabs", output)
        self.assertIn("rtl-arabic-code", output)
        self.assertIn("rtl-hebrew-code", output)
        self.assertIn("rtl-english-code", output)
        self.assertIn('id="rtl">RTL</h2>', output)
