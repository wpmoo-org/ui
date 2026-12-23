from __future__ import annotations

import json
from html.parser import HTMLParser

from build import create_environment
from tests.helpers import ROOT, CatalogTestCase


COMPONENT = ROOT / "src/components/select.html.jinja"
COMPONENTS_AGGREGATE = ROOT / "scss/_components.scss"
SELECT_SCSS = ROOT / "scss/components/_select.scss"


class SelectTests(CatalogTestCase):
    def render_select(self, call: str) -> str:
        self.assertTrue(COMPONENT.is_file(), "Select macro is not implemented")
        template = create_environment().from_string(
            '{% from "components/select.html.jinja" import select %}'
            f"{{{{ {call} }}}}"
        )
        return " ".join(template.render().split())

    def test_visible_label_is_linked_to_native_select(self) -> None:
        output = self.render_select(
            'select(label="Workspace", id="workspace", '
            'options=[{"value": "ui", "label": "UI"}], selected="ui")'
        )

        self.assertIn(
            '<label class="form-label" for="workspace">Workspace</label>',
            output,
        )
        self.assertIn(
            '<select class="form-select" id="workspace" data-selected="ui">',
            output,
        )
        self.assertIn('<option value="ui" selected>UI</option>', output)

    def test_name_and_extra_attributes_reach_the_native_select(self) -> None:
        output = self.render_select(
            'select(aria_label="Class", name="class", '
            'options=[{"value": "1", "label": "1a"}], input_attrs=\'autocomplete="off"\')'
        )

        self.assertIn('<select class="form-select" name="class" aria-label="Class" autocomplete="off">', output)

    def test_select_requires_accessible_name_and_options(self) -> None:
        invalid_calls = (
            ("select()", "Select requires exactly one of label or aria_label"),
            (
                'select(label="Workspace", aria_label="Workspace", id="workspace")',
                "Select requires exactly one of label or aria_label",
            ),
            (
                'select(label="Workspace", options=[{"value": "ui", "label": "UI"}])',
                "Visible select labels require id",
            ),
            (
                'select(aria_label="Workspace")',
                "Select options are required",
            ),
        )

        for call, message in invalid_calls:
            with self.subTest(call=call):
                with self.assertRaisesRegex(ValueError, message):
                    self.render_select(call)

    def test_select_emits_empty_selected_value(self) -> None:
        output = self.render_select(
            'select(aria_label="Workspace", '
            'options=[{"value": "", "label": "Choose a workspace"}], selected="")'
        )

        self.assertIn('data-selected=""', output)
        self.assertIn('<option value="" selected>Choose a workspace</option>', output)

    def test_select_supports_native_size_state_and_direction_contracts(self) -> None:
        output = self.render_select(
            'select(aria_label="Workspace", '
            'options=[{"value": "ui", "label": "UI", "selected": true}], '
            'size="lg", multiple=true, rows="4", disabled=true, '
            'required=true, dir="rtl")'
        )

        self.assertIn('class="form-select form-select-lg"', output)
        self.assertIn(" multiple", output)
        self.assertIn(' size="4"', output)
        self.assertIn(" disabled", output)
        self.assertIn(" required", output)
        self.assertIn(' dir="rtl"', output)

        with self.assertRaisesRegex(ValueError, "Unknown select size: xl"):
            self.render_select(
                'select(aria_label="Workspace", '
                'options=[{"value": "ui", "label": "UI"}], size="xl")'
            )
        with self.assertRaisesRegex(ValueError, "Unknown select direction: sideways"):
            self.render_select(
                'select(aria_label="Workspace", '
                'options=[{"value": "ui", "label": "UI"}], dir="sideways")'
            )

    def test_only_explicit_prompt_options_receive_placeholder_semantics(self) -> None:
        output = self.render_select(
            'select(aria_label="Workspace", options=['
            '{"value": "", "label": "Account default"}, '
            '{"value": 0, "label": "Zero"}, '
            '{"value": "old", "label": "Unavailable", "disabled": true}, '
            '{"value": "prompt", "label": "Choose", "placeholder": true}, '
            '{"label": "Group", "options": ['
            '{"value": "group-prompt", "label": "Choose group", "placeholder": true}'
            ']}])'
        )

        options = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: options.append(dict(attrs)) if tag == "option" else None
        parser.feed(output)
        by_value = {option["value"]: option for option in options}
        for value in ("", "0", "old"):
            self.assertNotIn("data-placeholder", by_value[value])
        self.assertIn("disabled", by_value["old"])
        for value in ("prompt", "group-prompt"):
            self.assertEqual(by_value[value]["data-placeholder"], "true")

    def test_native_option_menu_uses_theme_tokens(self) -> None:
        components = COMPONENTS_AGGREGATE.read_text(encoding="utf-8")
        select_scss = SELECT_SCSS.read_text(encoding="utf-8")

        self.assertIn('@import "components/select";', components)
        self.assertIn("option,", select_scss)
        self.assertIn("optgroup", select_scss)
        self.assertIn("color: var(--bs-body-color);", select_scss)
        self.assertIn("background-color: var(--bs-body-bg);", select_scss)

    def test_component_page_identifies_the_native_select_surface(self) -> None:
        registry = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        select_entry = next(item for item in registry if item["slug"] == "select")

        self.assertEqual(select_entry["label"], "Native Select")

        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_output("components/select.html")
        self.assertIn("<title>Native Select:", page)
        self.assertRegex(page, r"<h1\b[^>]*>Native Select</h1>")
