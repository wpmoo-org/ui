from __future__ import annotations

import json
import re
import subprocess
from html.parser import HTMLParser

from build import create_environment
from tests.helpers import ROOT, CatalogTestCase


COMPONENT = ROOT / "src/components/datatable.html.jinja"
RELEASE_REVIEW_BLOCK = ROOT / "site/src/blocks/datatable_release_review.html.jinja"
DOCUMENTATION_PAGE = ROOT / "site/src/pages/components/datatable.html.jinja"
CERTIFICATION_FIXTURE = ROOT / "tests/fixtures/certification/datatable.html"
DATATABLE_JS = ROOT / "src/js/components/datatable.js"
DATATABLE_SCSS = ROOT / "scss/components/_datatable.scss"
TABLE_SCSS = ROOT / "scss/components/_table.scss"
MACHINE_PATH_ROOTS = (
    ROOT / "src",
    ROOT / "site/src",
    ROOT / "tests/fixtures",
)


class _Node:
    def __init__(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tag = tag
        self.attrs = dict(attrs)
        self.children: list[_Node] = []
        self.text = ""

    def find_all(
        self,
        *,
        tag: str | None = None,
        class_name: str | None = None,
        attrs: set[str] | None = None,
    ) -> list[_Node]:
        matches: list[_Node] = []
        for child in self.children:
            classes = set((child.attrs.get("class") or "").split())
            if (tag is None or child.tag == tag) and (
                class_name is None or class_name in classes
            ) and (attrs is None or attrs <= child.attrs.keys()):
                matches.append(child)
            matches.extend(child.find_all(tag=tag, class_name=class_name, attrs=attrs))
        return matches

    def find_one(
        self,
        *,
        tag: str | None = None,
        class_name: str | None = None,
        attrs: set[str] | None = None,
    ) -> _Node | None:
        return next(
            iter(self.find_all(tag=tag, class_name=class_name, attrs=attrs)),
            None,
        )

    def text_content(self) -> str:
        return self.text + "".join(child.text_content() for child in self.children)


class _HtmlTreeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("#document", [])
        self._stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = _Node(tag, attrs)
        self._stack[-1].children.append(node)
        if tag not in {
            "area",
            "base",
            "br",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "param",
            "source",
            "track",
            "wbr",
        }:
            self._stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._stack[-1].children.append(_Node(tag, attrs))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self._stack) - 1, 0, -1):
            if self._stack[index].tag == tag:
                del self._stack[index:]
                return

    def handle_data(self, data: str) -> None:
        self._stack[-1].text += data


def _parse_html(source: str) -> _Node:
    parser = _HtmlTreeParser()
    parser.feed(source)
    parser.close()
    return parser.root


class DataTableTests(CatalogTestCase):
    def test_column_width_values_cannot_escape_the_style_attribute(self) -> None:
        template = create_environment().from_string(
            '{% from "components/datatable.html.jinja" import datatable_column_header %}'
            '{{ datatable_column_header("name", "Name", sortable=sortable, width=width, min_width=minimum) }}'
        )
        payload = '20rem;" onmouseover="alert(1)'
        for sortable in (True, False):
            for option in ("width", "minimum"):
                with self.subTest(sortable=sortable, option=option):
                    html = template.render(sortable=sortable, width=payload if option == "width" else "", minimum=payload if option == "minimum" else "")
                    parser = _HtmlTreeParser()
                    parser.feed(html)
                    header = parser.root.find_one(tag="th")
                    self.assertNotIn("onmouseover", header.attrs)
                    self.assertIn(payload, header.attrs["style"])

    def render_table(self, **values) -> str:
        template = create_environment().from_string(
            '{% from "components/datatable.html.jinja" import datatable %}{{ datatable(**values) }}'
        )
        return template.render(values={
            "id": "pupils",
            "columns": [{"key": "name", "label": "Name"}],
            "rows": [{"id": f"row-{index}", "cells": {"name": str(index)}} for index in range(100)],
            "facets": [{"key": "status", "label": "Status", "options": [
                {"value": str(index), "label": str(index)} for index in range(8)
            ]}],
            **values,
        })

    def test_first_paint_shows_an_ellipsis_between_the_page_numbers(self) -> None:
        output = self.render_table()
        self.assertIn('data-datatable-page-ellipsis><span class="page-link">\u2026</span>', output)
        self.assertNotIn("\\u2026", output)

    def test_labels_replace_the_fixed_texts_and_reach_the_runtime(self) -> None:
        output = self.render_table(labels={
            "showing": "{start}\u2013{end} von {total}",
            "search_label": "{label} suchen",
            "clear_selection": 'Auswahl <b> "leeren"',
            "rows_per_page": "Zeilen pro Seite",
        })
        root = _parse_html(output).find_one(class_name="datatable")
        self.assertEqual(
            json.loads(root.attrs["data-datatable-labels"]),
            {"showing": "{start}\u2013{end} von {total}"},
        )
        self.assertIn(">1\u201310 von 100</span>", output)
        self.assertIn('aria-label="Status suchen"', output)
        self.assertIn('placeholder="Search status..."', output)
        self.assertIn(">Zeilen pro Seite</span>", output)
        # The tooltip reads its title as HTML, so the text is escaped twice there.
        self.assertIn('data-bs-title="Auswahl &amp;lt;b&amp;gt;', output)
        self.assertNotIn("data-datatable-labels", self.render_table())
        with self.assertRaisesRegex(ValueError, "Unknown Data Table label: shwoing"):
            self.render_table(labels={"shwoing": "x"})

    def test_runtime_fills_the_values_of_a_label(self) -> None:
        script = """
import assert from "node:assert/strict";
import DataTable from "./src/js/components/datatable.js";
const label = (labels, key, values) => DataTable.prototype._label.call({ _labels: labels }, key, values);
assert.equal(label({ showing: "{start}-{end} von {total}" }, "showing", { start: 1, end: 2, total: 3 }), "1-2 von 3");
assert.equal(label({ go_to_page: "$& {page} {other}" }, "go_to_page", { page: 4 }), "$& 4 {other}");
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_macro_and_runtime_share_their_default_texts(self) -> None:
        module = create_environment().get_template("components/datatable.html.jinja").module
        source = (ROOT / "src/js/components/datatable.js").read_text(encoding="utf-8")
        block = re.search(r"const LABELS = \{\n(.*?)\n\};", source, re.DOTALL).group(1)
        runtime = dict(re.findall(r'^  (\w+): "(.*)",$', block, re.MULTILINE))
        self.assertEqual(
            runtime,
            {key: module.datatable_labels[key] for key in module.datatable_runtime_labels},
        )

    def test_column_minimum_requires_a_length_instead_of_a_percentage(self) -> None:
        template = create_environment().from_string(
            '{% from "components/datatable.html.jinja" import datatable_column_header %}'
            '{{ datatable_column_header("name", "Name", min_width=minimum) }}'
        )
        for minimum in ("50%", "calc(100% - 2rem)"):
            with self.subTest(minimum=minimum):
                with self.assertRaisesRegex(ValueError, "CSS length"):
                    template.render(minimum=minimum)

    def test_configured_responsive_breakpoint_aligns_css_and_runtime_thresholds(self) -> None:
        import sass

        css = sass.compile(
            string='$moo-datatable-responsive-breakpoint: (md: 840px); @import "moo-core";',
            include_paths=[str(ROOT / 'scss'), str(ROOT / 'vendor')],
        )
        self.assertIsNotNone(
            re.search(
                r'data-datatable-responsive-breakpoint="md"\]\s*\{\s*'
                r'--moo-datatable-responsive-breakpoint: 840px;',
                css,
            ),
            'The scoped runtime threshold must consume the Sass override',
        )
        self.assertIn('@media (max-width: 839.98px)', css)
        self.assertIsNotNone(
            re.search(
                r'data-datatable-responsive-breakpoint="sm"\]\s*\{\s*'
                r'--moo-datatable-responsive-breakpoint: 576px;',
                css,
            ),
            'Unspecified breakpoints must retain the Bootstrap scale',
        )

    def render_release_review(self, responsive_mode: str = "toggle") -> str:
        self.assertTrue(COMPONENT.is_file(), "Data Table macro is not implemented")
        self.assertTrue(
            RELEASE_REVIEW_BLOCK.is_file(),
            "Release review block is not implemented",
        )
        template = create_environment().from_string(
            '{% from "blocks/datatable_release_review.html.jinja" import render_release_review_table %}'
            f'{{{{ render_release_review_table('
            f'id="test-datatable", responsive_mode="{responsive_mode}") }}}}'
        )
        return template.render()

    def test_datatable_namespace_has_no_legacy_machine_identifiers(self) -> None:
        paths = (
            COMPONENT,
            RELEASE_REVIEW_BLOCK,
            DOCUMENTATION_PAGE,
            CERTIFICATION_FIXTURE,
        )
        legacy_tokens = ("data-table", "data_table")

        for root in MACHINE_PATH_ROOTS:
            for path in root.rglob("*"):
                with self.subTest(path=path):
                    path_text = path.relative_to(ROOT).as_posix().lower()
                    self.assertFalse(
                        any(token in path_text for token in legacy_tokens)
                    )

        for path in paths:
            self.assertFalse(
                any(token in path.name.lower() for token in legacy_tokens),
                path,
            )
            source = path.read_text(encoding="utf-8").lower()
            for token in legacy_tokens:
                with self.subTest(path=path, token=token):
                    self.assertNotIn(token, source)

    def test_public_docs_do_not_expose_template_parameters(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_output("components/datatable/index.html")
        for forbidden in (
            "responsive_mode=",
            "card_role=",
            "hideable=false",
        ):
            with self.subTest(forbidden=forbidden):
                if forbidden in page:
                    raise AssertionError(
                        f"Data Table public docs expose template parameter: {forbidden}"
                    )

    def test_release_review_visibility_menu_keeps_identity_columns_fixed(self) -> None:
        output = self.render_release_review()

        self.assertEqual(
            re.findall(r'data-datatable-column-toggle="([^"]+)"', output),
            ["status", "priority", "area"],
        )

    def test_release_review_toggle_and_card_selection_use_shared_frame_controls(
        self,
    ) -> None:
        tree = _parse_html(self.render_release_review())
        root = tree.find_one(class_name="datatable")
        self.assertIsNotNone(root)
        assert root is not None

        toolbar = root.find_one(class_name="datatable-toolbar")
        self.assertIsNotNone(toolbar)
        assert toolbar is not None
        self.assertEqual(len(toolbar.find_all(class_name="datatable-view-toggle")), 1)
        self.assertEqual(len(root.find_all(class_name="datatable-view-toggle")), 1)

        card_frame = root.find_one(class_name="datatable-card-frame")
        self.assertIsNotNone(card_frame)
        assert card_frame is not None
        self.assertEqual(len(card_frame.find_all(class_name="datatable-frame-header")), 1)
        card_headers = card_frame.find_all(class_name="datatable-card-header")
        self.assertTrue(card_headers)
        self.assertEqual(card_frame.find_all(tag="th"), [])
        self.assertEqual(card_frame.find_all(tag="thead"), [])
        for header in card_headers:
            self.assertEqual(
                header.find_all(attrs={"data-datatable-select-all"}),
                [],
            )
        shared_header = card_frame.find_one(class_name="datatable-frame-header")
        self.assertIsNotNone(shared_header)
        assert shared_header is not None
        select_all_inputs = shared_header.find_all(
            tag="input", attrs={"data-datatable-select-all"}
        )
        self.assertEqual(len(select_all_inputs), 1)
        self.assertEqual(
            len(card_frame.find_all(tag="input", attrs={"data-datatable-select-all"})),
            1,
        )

    def test_release_review_empty_state_exposes_clear_filters_hook(self) -> None:
        tree = _parse_html(self.render_release_review())
        root = tree.find_one(class_name="datatable")
        self.assertIsNotNone(root)
        assert root is not None

        empty = root.find_one(class_name="datatable-empty")
        self.assertIsNotNone(empty)
        assert empty is not None
        self.assertIn("data-datatable-empty", empty.attrs)
        self.assertIn("hidden", empty.attrs)
        self.assertEqual(empty.attrs.get("role"), "status")
        self.assertEqual(empty.attrs.get("aria-live"), "polite")
        surface = empty.find_one(class_name="empty-state")
        self.assertIsNotNone(surface)
        assert surface is not None
        self.assertIsNotNone(surface.find_one(tag="h3", class_name="empty-state-title"))
        self.assertIsNotNone(surface.find_one(tag="p", class_name="empty-state-description"))
        self.assertIsNotNone(surface.find_one(class_name="empty-state-actions"))
        reset = empty.find_one(tag="button")
        self.assertIsNotNone(reset)
        assert reset is not None
        self.assertIn("data-datatable-empty-reset", reset.attrs)
        self.assertIn("Clear filters", reset.text_content())

        # JS owns the runtime hidden state of both frames; this test only locks
        # the static hooks that JS needs to control table/card visibility.
        self.assertIsNotNone(root.find_one(class_name="datatable-frame"))
        self.assertIsNotNone(root.find_one(class_name="datatable-card-frame"))

    def test_bulk_clear_tooltip_uses_sanitizer_safe_kbd_markup(self) -> None:
        tree = _parse_html(self.render_release_review())
        clear_button = tree.find_one(
            tag="button", attrs={"data-datatable-bulk-clear"}
        )
        self.assertIsNotNone(clear_button)
        assert clear_button is not None

        self.assertIn(
            "Clear selection <kbd>Escape</kbd>",
            clear_button.attrs.get("data-bs-title"),
        )
        self.assertEqual(clear_button.attrs.get("data-bs-html"), "true")
        self.assertEqual(clear_button.attrs.get("aria-label"), "Clear selection")

    def test_certification_fixture_exposes_empty_state_hook(self) -> None:
        tree = _parse_html(CERTIFICATION_FIXTURE.read_text(encoding="utf-8"))
        root = tree.find_one(class_name="datatable")
        self.assertIsNotNone(root)
        assert root is not None

        empty = root.find_one(class_name="datatable-empty")
        self.assertIsNotNone(empty)
        assert empty is not None
        self.assertIn("data-datatable-empty", empty.attrs)
        self.assertIn("hidden", empty.attrs)
        self.assertIsNotNone(
            empty.find_one(tag="button", attrs={"data-datatable-empty-reset"})
        )
        self.assertIsNotNone(root.find_one(class_name="datatable-frame"))
        self.assertIsNotNone(root.find_one(class_name="datatable-card-frame"))

    def test_certification_fixture_exposes_search_filter_picker(self) -> None:
        tree = _parse_html(CERTIFICATION_FIXTURE.read_text(encoding="utf-8"))
        root = tree.find_one(class_name="datatable")
        self.assertIsNotNone(root)
        assert root is not None

        search_filter = root.find_one(class_name="datatable-search-filter")
        self.assertIsNotNone(search_filter)
        assert search_filter is not None
        self.assertIsNotNone(search_filter.find_one(class_name="datatable-searchbar"))
        self.assertIsNotNone(
            search_filter.find_one(tag="input", attrs={"data-datatable-search"})
        )
        self.assertIsNotNone(
            search_filter.find_one(
                tag="button", attrs={"data-datatable-filter-menu-trigger"}
            )
        )

        picker = search_filter.find_one(class_name="datatable-search-filter-menu")
        self.assertIsNotNone(picker)
        assert picker is not None
        self.assertIn("Filter by", picker.text_content())
        status_group = picker.find_one(
            tag="button", attrs={"data-datatable-filter-group"}
        )
        self.assertIsNotNone(status_group)
        assert status_group is not None
        self.assertEqual(status_group.attrs.get("data-datatable-filter-group"), "status")
        self.assertIsNotNone(
            picker.find_one(
                tag="span", attrs={"data-datatable-filter-group-summary"}
            )
        )

        status_options = [
            option
            for option in picker.find_all(
                tag="button", attrs={"data-datatable-filter-option"}
            )
            if option.attrs.get("data-datatable-filter-option-key") == "status"
        ]
        self.assertEqual(
            [option.attrs.get("data-datatable-filter-option") for option in status_options],
            ["open", "resolved"],
        )
        self.assertEqual(
            picker.find_all(tag="button", attrs={"data-datatable-filter-clear"}),
            [],
        )
        toolbar_filters = root.find_one(class_name="datatable-toolbar-filters")
        self.assertIsNotNone(toolbar_filters)
        assert toolbar_filters is not None
        status_facet = next(
            (
                facet
                for facet in toolbar_filters.find_all(class_name="datatable-facet")
                if facet.attrs.get("data-datatable-facet") == "status"
            ),
            None,
        )
        self.assertIsNotNone(status_facet)
        assert status_facet is not None
        self.assertIn("hidden", status_facet.attrs)
        self.assertIsNotNone(
            status_facet.find_one(attrs={"data-datatable-facet-summary"})
        )
        self.assertEqual(
            [
                option.attrs.get("data-datatable-facet-option")
                for option in status_facet.find_all(
                    tag="button", attrs={"data-datatable-facet-option"}
                )
            ],
            ["open", "resolved"],
        )
        self.assertIsNotNone(
            toolbar_filters.find_one(tag="button", attrs={"data-datatable-reset"})
        )

    def test_certification_fixture_exposes_table_and_card_views(self) -> None:
        tree = _parse_html(CERTIFICATION_FIXTURE.read_text(encoding="utf-8"))
        root = tree.find_one(class_name="datatable")
        self.assertIsNotNone(root)
        assert root is not None

        toolbar = root.find_one(class_name="datatable-toolbar")
        self.assertIsNotNone(toolbar)
        assert toolbar is not None
        self.assertEqual(len(toolbar.find_all(class_name="datatable-view-toggle")), 1)
        self.assertEqual(len(root.find_all(class_name="datatable-view-toggle")), 1)

        card_frame = root.find_one(class_name="datatable-card-frame")
        self.assertIsNotNone(card_frame)
        assert card_frame is not None
        self.assertEqual(card_frame.find_all(tag="th"), [])
        self.assertEqual(card_frame.find_all(tag="thead"), [])
        self.assertIsNotNone(card_frame.find_one(class_name="datatable-frame-header"))
        self.assertEqual(
            len(card_frame.find_all(tag="input", attrs={"data-datatable-select-all"})),
            1,
        )

        cards = card_frame.find_all(attrs={"data-datatable-card"})
        self.assertEqual(len(cards), 3)
        self.assertEqual(
            [card.attrs.get("data-datatable-card-for") for card in cards],
            ["cert-row-1", "cert-row-2", "cert-row-3"],
        )
        self.assertIn("Login redirect loops", cards[0].text_content())
        self.assertIn("TCK-1", cards[0].text_content())
        self.assertIsNotNone(cards[0].find_one(class_name="table-row-actions"))

    def test_certification_fixture_exposes_row_action_menu(self) -> None:
        tree = _parse_html(CERTIFICATION_FIXTURE.read_text(encoding="utf-8"))
        root = tree.find_one(class_name="datatable")
        self.assertIsNotNone(root)
        assert root is not None

        action_headers = [
            header
            for header in root.find_all(tag="th", attrs={"data-datatable-column"})
            if header.attrs.get("data-datatable-column") == "actions"
        ]
        self.assertEqual(len(action_headers), 1)
        action_header = action_headers[0]
        self.assertNotIn("Actions", action_header.text)
        action_header_labels = action_header.find_all(
            tag="span", class_name="visually-hidden"
        )
        self.assertEqual(
            [label.text_content().strip() for label in action_header_labels],
            ["Row actions"],
        )

        actions = root.find_all(class_name="table-row-actions")
        self.assertGreaterEqual(len(actions), 1)
        first_action = actions[0]
        trigger = first_action.find_one(tag="button", attrs={"data-bs-toggle"})
        self.assertIsNotNone(trigger)
        assert trigger is not None
        self.assertEqual(trigger.attrs.get("data-bs-toggle"), "dropdown")
        self.assertEqual(trigger.attrs.get("aria-label"), "Open ticket actions")
        self.assertIsNotNone(first_action.find_one(class_name="dropdown-menu"))
        self.assertIn("Open ticket", first_action.text_content())
        self.assertIn("Assign owner", first_action.text_content())
        self.assertIn("Copy link", first_action.text_content())

    def test_row_action_dropdowns_flip_inside_preview_viewports(self) -> None:
        source = DATATABLE_JS.read_text(encoding="utf-8")

        self.assertIn('strategy: "fixed"', source)
        self.assertIn('fallbackPlacements: ["top-end", "top-start", "bottom-end", "bottom-start"]', source)
        self.assertIn('boundary: "viewport"', source)
        self.assertIn("padding: 8", source)

    def test_row_action_dropdowns_escape_scroll_frame_without_changing_frame_overflow(self) -> None:
        source = DATATABLE_JS.read_text(encoding="utf-8")
        browser_source = (ROOT / "tests" / "test_datatable_browser.py").read_text(
            encoding="utf-8"
        )

        self.assertIn('from "../theme-owner.js"', source)
        self.assertIn("this._reparentedRowMenus = new Map();", source)
        self.assertIn("this._reparentedRowMenuByTrigger = new WeakMap();", source)
        self.assertIn('trigger?.closest?.("tr[data-datatable-row], [data-datatable-card]")', source)
        self.assertIn("this._reparentedRowMenuByTrigger.set(trigger, menu);", source)
        self.assertIn("this._reparentedRowMenuByTrigger.get(trigger)", source)
        self.assertIn("this._reparentedRowMenuByTrigger.delete(trigger);", source)
        self.assertIn("this._portalRoot(trigger).appendChild(menu);", source)
        self.assertNotIn("this._document.body.appendChild(menu);", source)
        self.assertIn("this._restoreRowActionMenuForTrigger(event.target);", source)
        self.assertIn("this._restoreRowActionMenus();", source)
        self.assertIn('page.locator(".moo-ui[data-bs-theme] > .dropdown-menu.show")', browser_source)
        self.assertNotIn(
            'root.locator(".datatable-card .dropdown-menu.show")',
            browser_source,
        )

    def test_bulk_tooltips_use_the_same_owner_portal_as_action_and_sort_menus(self) -> None:
        source = DATATABLE_JS.read_text(encoding="utf-8")

        self.assertIn("_portalRoot(trigger = this._element)", source)
        self.assertIn("ownerPortalRoot(findThemeOwner(trigger))", source)
        self.assertIn("container: this._portalRoot(trigger)", source)
        self.assertIn("this._portalRoot(trigger).appendChild(menu);", source)

    def test_row_action_dropdowns_export_owner_metadata_when_reparented(self) -> None:
        source = DATATABLE_JS.read_text(encoding="utf-8")

        self.assertIn("_rowActionOwnerIdForTrigger(trigger)", source)
        self.assertIn('trigger?.closest?.("tr[data-datatable-row]")?.id', source)
        self.assertIn(
            'trigger?.closest?.("[data-datatable-card]")'
            '?.getAttribute("data-datatable-card-for")',
            source,
        )
        self.assertIn(
            'menu.setAttribute("data-datatable-row-action-owner", ownerId)',
            source,
        )
        self.assertIn(
            'menu.setAttribute("data-datatable-row-action-trigger", trigger.id)',
            source,
        )
        self.assertIn(
            'menu.removeAttribute("data-datatable-row-action-owner")',
            source,
        )
        self.assertIn(
            'menu.removeAttribute("data-datatable-row-action-trigger")',
            source,
        )

    def test_card_row_action_dropdowns_share_the_fixed_popper_config(self) -> None:
        source = DATATABLE_JS.read_text(encoding="utf-8")

        self.assertIn(
            '[data-datatable-card] .dropdown [data-bs-toggle=\\"dropdown\\"]"',
            source,
        )
        self.assertIn("_rowActionTriggers()", source)
        # Both init and dispose must select triggers through the same shared
        # method, so table and card views can never drift out of sync again.
        for method in ("_initRowActionDropdowns", "_disposeRowActionDropdowns"):
            body = source.split(method + "() {", 1)[1].split("\n  }\n", 1)[0]
            self.assertIn("this._rowActionTriggers()", body)

    def test_dispose_cleans_up_open_row_action_dropdowns(self) -> None:
        source = DATATABLE_JS.read_text(encoding="utf-8")
        dispose_body = source.split("dispose() {", 1)[1].split("\n  }\n", 1)[0]

        self.assertIn("this._disposeRowActionDropdowns();", dispose_body)
        method_body = source.split("_disposeRowActionDropdowns() {", 1)[1].split(
            "\n  }\n", 1
        )[0]
        self.assertIn("Dropdown.getInstance(trigger)", method_body)
        self.assertIn("instance.hide();", method_body)
        self.assertIn("instance.dispose();", method_body)

    def test_datatable_frame_keeps_row_menu_out_of_overflow_rules(self) -> None:
        source = DATATABLE_SCSS.read_text(encoding="utf-8")
        table_source = TABLE_SCSS.read_text(encoding="utf-8")
        card_frame_rule = source.split(".datatable-card-frame:has(.datatable-card .dropdown-menu.show)", 1)[1].split("}", 1)[0]

        self.assertNotIn(".datatable-frame:has(.table-row-actions .dropdown-menu.show)", source)
        self.assertNotIn(".datatable-frame .table-responsive:has(.table-row-actions .dropdown-menu.show)", source)
        self.assertIn('.table-responsive:not(.scroll-fade-x):has(.table-row-actions > [aria-expanded="true"])', table_source)
        self.assertNotIn('.table-responsive:has(.table-row-actions > [aria-expanded="true"])', table_source)
        self.assertIn("position: relative;", card_frame_rule)
        self.assertIn("z-index: $zindex-dropdown;", card_frame_rule)
        self.assertIn("overflow: visible;", card_frame_rule)

    def test_datatable_sticky_action_cell_uses_soft_fade_background(self) -> None:
        source = DATATABLE_SCSS.read_text(encoding="utf-8")

        self.assertIn("--moo-datatable-actions-cell-fade-width", source)
        self.assertIn(
            "--moo-datatable-actions-cell-bg: #{$moo-datatable-actions-cell-bg};",
            source,
        )
        self.assertIn(".card .datatable", source)
        self.assertIn(
            "--moo-datatable-actions-cell-bg: var(--bs-card-bg);",
            source,
        )
        self.assertIn(".datatable-frame [data-datatable-column=\"actions\"]", source)
        self.assertIn("linear-gradient(", source)
        self.assertIn("transparent 0", source)
        self.assertIn(
            "var(--moo-datatable-actions-cell-bg) var(--moo-datatable-actions-cell-fade-width)",
            source,
        )
        self.assertNotIn(
            "var(--bs-body-bg) var(--moo-datatable-actions-cell-fade-width)",
            source,
        )
        self.assertIn(
            '.datatable-row-selected > [data-datatable-column="actions"]',
            source,
        )
        self.assertIn(
            "--moo-datatable-actions-cell-bg: var(--moo-muted-surface);",
            source,
        )
        self.assertIn(
            "background: var(--moo-muted-surface);",
            source,
        )
        self.assertIn('[dir="rtl"] .datatable-frame [data-datatable-column="actions"]', source)

    def test_datatable_bulk_actions_bottom_offset_is_consumer_overridable(self) -> None:
        source = DATATABLE_SCSS.read_text(encoding="utf-8")

        self.assertIn("--moo-datatable-bulk-actions-bottom", source)
        self.assertIn("inset-block-end: var(--moo-datatable-bulk-actions-bottom);", source)
        self.assertNotIn("inset-block-end: 1rem;", source)

    def test_datatable_view_toggle_paints_focus_ring_on_visible_label(self) -> None:
        source = DATATABLE_SCSS.read_text(encoding="utf-8")

        self.assertIn(".datatable-view-toggle .btn-check:focus-visible + .datatable-view-option", source)
        self.assertIn("border-color: var(--moo-ring);", source)
        self.assertIn("box-shadow: 0 0 0 #{$moo-form-focus-ring-width}", source)
        self.assertIn("z-index: 3;", source)

    def test_documentation_page_reuses_the_live_tasks_showcase(
        self,
    ) -> None:
        self.assertTrue(DOCUMENTATION_PAGE.is_file())
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        page = self.read_output("components/datatable.html")
        self.assertIn('data-example="tasks-work-queue"', page)
        self.assertIn('src="../../blocks/previews/datatable-tasks/"', page)
        self.assertIn('https://ui.wpmoo.org/components/datatable/', page)
        preview = self.read_output("blocks/previews/datatable-tasks.html")
        self.assertIn('class="container-fluid py-4"', preview)
        self.assertIn('class="mx-auto datatable-preview-shell"', preview)
        self.assertIn('data-moo-example-tasks', preview)
        self.assertIn('id="examples-tasks-datatable"', preview)
        self.assertIn("datatable--responsive-auto", preview)
        self.assertIn('data-datatable-responsive-breakpoint="md"', preview)
        self.assertIn('data-moo-task-delete', preview)
        self.assertIn('id="tasks-delete-dialog"', preview)
        self.assertTrue(
            "datatable--responsive-auto" in page,
            "The live Tasks export must retain automatic responsive defaults",
        )
        self.assertIn("datatable-view-toggle", page)
        self.assertIn('data-datatable-empty', page)
