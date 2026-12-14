from __future__ import annotations

from html.parser import HTMLParser

from build import create_environment
from tests.helpers import ROOT, CatalogTestCase


COMPONENT = ROOT / "src/components/radio_group.html.jinja"
PAGE = ROOT / "site/src/pages/components/radio-group.html.jinja"


class RadioGroupTests(CatalogTestCase):
    def test_card_description_color_can_be_configured_by_the_host(self) -> None:
        import sass

        css = sass.compile(
            string='$moo-form-check-card-description-color: var(--bs-secondary-color); @import "moo-core";',
            include_paths=[str(ROOT / 'scss'), str(ROOT / 'vendor')],
        )
        start = css.index('.form-check-card-content > .form-text {')
        description = css[start:css.index('}', start)]
        self.assertIn('color: var(--bs-secondary-color);', description)

    def render_radio_group(self, call: str) -> str:
        self.assertTrue(COMPONENT.is_file(), "Radio Group macro is not implemented")
        template = create_environment().from_string(
            '{% from "components/radio_group.html.jinja" import radio_group %}'
            f"{{{{ {call} }}}}"
        )
        return " ".join(template.render().split())

    def test_radio_group_renders_fieldset_legend_and_items(self) -> None:
        self.assertEqual(
            self.render_radio_group(
                'radio_group("plan", "Plan", [{"id": "plan-a", "label": "A"}])'
            ),
            '<fieldset class="radio-group"> <legend class="form-label">Plan</legend>'
            ' <div class="form-check">'
            ' <input class="form-check-input" type="radio" name="plan" id="plan-a">'
            ' <label class="form-check-label" for="plan-a">A</label>'
            " </div> </fieldset>",
        )

    def test_radio_group_checked_and_disabled_are_space_separated(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "Plan", '
            '[{"id": "plan-a", "label": "A", "checked": true, "disabled": true}])'
        )
        self.assertIn('id="plan-a" checked disabled>', output)

    def test_radio_group_item_value_renders_when_provided(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "Plan", '
            '[{"id": "plan-a", "label": "A", "value": "option-a"}])'
        )
        self.assertIn('value="option-a"', output)

    def test_radio_group_item_description_renders_form_text(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "Plan", '
            '[{"id": "plan-a", "label": "A", "description": "Details here."}])'
        )
        self.assertIn(
            '<div class="form-text" id="plan-a-description">Details here.</div>',
            output,
        )
        self.assertIn('aria-describedby="plan-a-description"', output)

    def test_radio_group_invalid_required_state_renders_feedback(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "Plan", '
            '[{"id": "plan-a", "label": "A"}], '
            'required=true, invalid=true, feedback="Choose a plan.")'
        )

        self.assertIn('class="form-check-input is-invalid"', output)
        self.assertIn('required aria-invalid="true"', output)
        self.assertIn('aria-describedby="plan-feedback"', output)
        self.assertIn(
            '<div class="invalid-feedback d-block" id="plan-feedback">Choose a plan.</div>',
            output,
        )

    def test_radio_group_supports_extra_class(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "Plan", [{"id": "plan-a", "label": "A"}], extra_class="mb-3")'
        )
        self.assertIn('class="radio-group mb-3"', output)

    def test_radio_group_bare_omits_fieldset_and_legend(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "", [{"id": "plan-a", "label": "A"}], bare=true)'
        )

        self.assertNotIn("<fieldset", output)
        self.assertNotIn("<legend", output)
        self.assertIn('class="form-check"', output)
        self.assertIn('type="radio"', output)
        self.assertIn('name="plan"', output)
        self.assertIn('id="plan-a"', output)
        self.assertIn('for="plan-a">A</label>', output)

    def test_radio_group_reverse_adds_form_check_reverse_per_item(self) -> None:
        output = self.render_radio_group(
            'radio_group("plan", "Plan", '
            '[{"id": "plan-a", "label": "A"}, {"id": "plan-b", "label": "B"}], reverse=true)'
        )
        self.assertEqual(output.count('class="form-check form-check-reverse"'), 2)

    def test_cards_keep_named_native_inputs_and_accessible_labels(self) -> None:
        output = self.render_radio_group(
            'radio_group("category", "Category", '
            '[{"id": "category-a", "value": "a", "label": "Category A", '
            '"description": "Up to 3 students", "code": "ACS", "checked": true}], '
            'variant="cards", show_control=false, required=true, '
            'invalid=true, feedback="Choose a category.")'
        )
        class InputParser(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.inputs = []

            def handle_starttag(self, tag, attributes) -> None:
                if tag == "input":
                    self.inputs.append(dict(attributes))

        parser = InputParser()
        parser.feed(output)
        self.assertEqual(len(parser.inputs), 1)
        attributes = parser.inputs[0]
        for name, value in (
            ("type", "radio"), ("name", "category"), ("id", "category-a"),
            ("value", "a"), ("aria-invalid", "true"),
            ("aria-labelledby", "category-a-label"),
            ("aria-describedby", "category-a-description category-feedback"),
        ):
            self.assertEqual(attributes.get(name), value, name)
        for name in ("checked", "required"):
            self.assertIn(name, attributes)
        self.assertEqual(
            set(attributes["class"].split()),
            {"form-check-input", "visually-hidden", "is-invalid"},
        )
        self.assertIn('<label class="form-check-label" for="category-a">', output)
        self.assertIn('id="category-a-label">Category A</span>', output)
        self.assertIn('id="category-a-description">Up to 3 students</span>', output)
        self.assertIn('class="form-check-card-media" aria-hidden="true"', output)

    def test_cards_support_lucide_media_and_disabled_state(self) -> None:
        output = self.render_radio_group(
            'radio_group("workspace", "Workspace", '
            '[{"id": "workspace-local", "label": "Local", '
            '"icon": "folder-open", "disabled": true}], variant="cards")'
        )
        self.assertIn('class="form-check-input" type="radio"', output)
        self.assertIn('id="workspace-local" disabled', output)
        self.assertIn('data-lucide="folder-open"', output)
        self.assertIn('aria-labelledby="workspace-local-label"', output)

    def test_card_images_are_decorative_without_alt(self) -> None:
        output = self.render_radio_group(
            'radio_group("trip", "Trip", '
            '[{"id": "trip-dunes", "label": "Dunes", '
            '"image": {"src": "/img/dunes.webp", "alt": ""}}], variant="cards")'
        )
        self.assertIn(
            '<span class="form-check-card-media" aria-hidden="true"> '
            '<img src="/img/dunes.webp" alt="" loading="lazy" decoding="async"> </span>',
            output,
        )
        self.assertIn('aria-labelledby="trip-dunes-label"', output)

    def test_card_image_alt_joins_the_accessible_name(self) -> None:
        output = self.render_radio_group(
            'radio_group("trip", "Trip", '
            '[{"id": "trip-dunes", "label": "Dunes", '
            '"image": {"src": "/img/dunes.webp", "alt": "Orange sand dunes"}}], variant="cards")'
        )
        self.assertIn('aria-labelledby="trip-dunes-media trip-dunes-label"', output)
        self.assertIn('<span class="form-check-card-media"> <img', output)
        self.assertIn('alt="Orange sand dunes" id="trip-dunes-media"', output)

    def test_card_images_need_a_source_and_no_other_media(self) -> None:
        with self.assertRaisesRegex(ValueError, "card image src is required"):
            self.render_radio_group(
                'radio_group("trip", "Trip", '
                '[{"id": "trip-a", "label": "A", "image": {"src": " "}}], variant="cards")'
            )
        for other in ('"code": "ACS"', '"icon": "cloud"'):
            with self.subTest(other=other), self.assertRaisesRegex(
                ValueError, "accepts one of code, icon or image"
            ):
                self.render_radio_group(
                    'radio_group("trip", "Trip", '
                    f'[{{"id": "trip-a", "label": "A", {other}, '
                    '"image": {"src": "/a.webp"}}], variant="cards")'
                )

    def test_card_codes_render_one_to_three_uppercase_letters(self) -> None:
        for code, expected in (("a", "A"), (" art ", "ART"), ("üö", "ÜÖ")):
            with self.subTest(code=code):
                output = self.render_radio_group(
                    'radio_group("category", "Category", '
                    f'[{{"id": "category-a", "label": "Category", "code": "{code}"}}], '
                    'variant="cards")'
                )
                self.assertIn(f"<span>{expected}</span>", output)

    def test_card_codes_enforce_the_public_letter_limit(self) -> None:
        # Uppercasing expands "ßß" to four letters, exceeding the rendered limit.
        for code in ("ABCD", "A1", "A B", "ßß"):
            with self.subTest(code=code), self.assertRaisesRegex(
                ValueError, "Radio Group card code must contain 1 to 3 letters"
            ):
                self.render_radio_group(
                    'radio_group("category", "Category", '
                    f'[{{"id": "category-a", "label": "Category", "code": "{code}"}}], '
                    'variant="cards")'
                )

    def test_cards_reject_ambiguous_media_and_unknown_variants(self) -> None:
        with self.assertRaisesRegex(ValueError, "accepts one of code, icon or image"):
            self.render_radio_group(
                'radio_group("category", "Category", '
                '[{"id": "category-a", "label": "Category", '
                '"code": "ACS", "icon": "folder-open"}], variant="cards")'
            )
        with self.assertRaisesRegex(ValueError, "Unknown Radio Group variant"):
            self.render_radio_group(
                'radio_group("category", "Category", '
                '[{"id": "category-a", "label": "Category"}], variant="unknown")'
            )

    def test_card_titles_and_descriptions_remain_escaped(self) -> None:
        output = self.render_radio_group(
            'radio_group("category", "Category", '
            '[{"id": "category-a", "label": "<strong>Title</strong>", '
            '"description": "<img src=x onerror=alert(1)>"}], variant="cards")'
        )
        self.assertIn("&lt;strong&gt;Title&lt;/strong&gt;", output)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", output)

    def test_radio_group_rtl_example_uses_described_options_in_each_direction(self) -> None:
        source = PAGE.read_text(encoding="utf-8")
        rtl_block = source[
            source.index("{% set radio_rtl_arabic %}"):
            source.index(
                "{{ render_rtl_example(",
                source.index("{% set radio_rtl_arabic %}"),
            )
        ]

        self.assertIn('<div dir="rtl">', rtl_block)
        self.assertIn('<div dir="ltr">', rtl_block)
        self.assertEqual(rtl_block.count("radio_group("), 3)
        self.assertEqual(rtl_block.count("bare=true"), 3)
        self.assertEqual(rtl_block.count("reverse=true"), 2)
        self.assertEqual(rtl_block.count('"description":'), 6)
        self.assertIn("radio-rtl-channel-arabic", rtl_block)
        self.assertIn("radio-rtl-channel-hebrew", rtl_block)
        self.assertIn("radio-rtl-channel-english", rtl_block)

    def test_radio_group_requires_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "Radio Group name is required"):
            self.render_radio_group(
                'radio_group("   ", "Plan", [{"id": "plan-a", "label": "A"}])'
            )

    def test_radio_group_requires_legend(self) -> None:
        with self.assertRaisesRegex(ValueError, "Radio Group legend is required"):
            self.render_radio_group(
                'radio_group("plan", "   ", [{"id": "plan-a", "label": "A"}])'
            )

    def test_radio_group_requires_items(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "Radio Group requires at least one item"
        ):
            self.render_radio_group('radio_group("plan", "Plan", [])')

    def test_radio_group_requires_item_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "Radio Group item id is required"):
            self.render_radio_group(
                'radio_group("plan", "Plan", [{"id": "   ", "label": "A"}])'
            )

    def test_radio_group_requires_item_label(self) -> None:
        with self.assertRaisesRegex(ValueError, "Radio Group item label is required"):
            self.render_radio_group(
                'radio_group("plan", "Plan", [{"id": "plan-a", "label": "   "}])'
            )
