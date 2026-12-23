from __future__ import annotations

import importlib.util
import json
import re
import tempfile
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

import build as site_build

from tests.helpers import (
    DIST,
    ICONS,
    PNG_COLOR_TYPE_RGBA,
    ROOT,
    SITE_DIST,
    STATIC,
    CatalogTestCase,
    codepen_payload_from_output,
    codepen_payloads_from_html,
    is_valid_webp,
    read_catalog_styles,
    read_png_ihdr,
    read_settings,
)


COMPONENT_SELECTOR_PREFIXES = {
    "button": ("btn", "disabled"),
    # Button Group's compact select override matches Bootstrap's
    # `.input-group > .form-select` specificity, so the partial
    # legitimately references .input-group as an ancestor context.
    # Button Group scopes Bootstrap Button's state classes while reducing
    # mixed-emphasis hover/press seam jitter inside the joined group.
    "button_group": ("btn", "input-group", "active", "disabled"),
    "card": ("card",),
    # Breadcrumb's collapsed-segment composition wraps Bootstrap's
    # native .dropdown inside its own .breadcrumb-dropdown-item, so
    # the partial scopes a layout rule to that Bootstrap wrapper.
    "breadcrumb": ("breadcrumb", "dropdown"),
    # Dropdown toggle rows use Bootstrap Button's .active data-api
    # state while scoped under .dropdown-item-check. Bootstrap
    # Dropdown also exposes directional wrappers such as .dropend;
    # the mobile sidebar placement rule retunes the native dropdown
    # surface while staying in the dropdown partial.
    # .dropup is Bootstrap Dropdown's own directional wrapper.
    "dropdown": ("dropdown", "dropend", "dropup", "active"),
    # Navbar mirrors Bootstrap's _navbar.scss, which styles the navbar
    # drawer: .offcanvas and its transition states, plus the .sheet and
    # .sidebar drawers the RTL flip excludes.
    "navbar": ("navbar", "offcanvas", "showing", "show", "hiding", "sheet", "sidebar"),
    # Offcanvas mirrors Bootstrap's _offcanvas.scss; its header owns the
    # native .btn-close placement.
    "offcanvas": ("offcanvas", "btn-close"),
    "input": ("form-control", "form-select"),
    # Table owns Bootstrap's static table family and the horizontal
    # scroll-fade helper used beside responsive table wrappers. The
    # `.card .table` rule is a deliberate cross-component composition
    # context: it lets a native table inherit the Card surface.
    "table": ("table", "table-responsive", "scroll-fade-x", "card"),
    # Bootstrap renders both single-line inputs and textareas through
    # the shared `.form-control` family.
    "textarea": ("form-control",),
    # Bootstrap's native select markup is the `.form-select` family,
    # not a "select-" prefixed one; Select retunes it in place.
    "select": ("form-select",),
    # Bootstrap documents vertical navs as `.nav.flex-column`, so the
    # Navigation partial may scope width fixes to that native utility.
    "navigation": ("active", "disabled", "flex-column", "nav"),
    # TOC composes native Navigation under its explicit data-toc owner.
    "toc": ("active", "fw-semibold", "nav"),
    # Bootstrap has no native sidebar component; its public namespace
    # is owned explicitly by the Sidebar partial and styles.
    "sidebar": ("sidebar",),
    # Bootstrap's pagination markup uses .page-item/.page-link, not a
    # "pagination-" prefixed family.
    # The icon-only prev/next detection reads Bootstrap's own
    # utility-class state (.d-none/.d-sm-inline/.visually-hidden)
    # inside :has(), the same way Data Table reads Bootstrap
    # utilities, rather than owning those classes.
    "pagination": ("pagination", "page", "disabled", "d-none", "d-sm-inline", "visually-hidden"),
    # Bootstrap's own horizontal/vertical divider markup is the bare
    # <hr> tag and the .vr helper class, not a "separator-" prefixed
    # family.
    "separator": ("hr", "vr"),
    # Bootstrap's checkbox markup uses the shared .form-check family,
    # not a "checkbox-" prefixed one. The invalid-state focus ring
    # rule also references .is-invalid to keep the destructive ring
    # visible on mouse click (matching _focus.scss's pattern for
    # .form-control.is-invalid and .form-select.is-invalid).
    # Checkbox Group resets its fieldset legend like Radio Group does.
    "checkbox": ("form-check", "is-invalid", "checkbox-group", "form-label"),
    # Choice Cards compose Bootstrap's native form-check controls, helper
    # text and validation/visibility states inside their radio/card scope.
    "radio_group": ("radio-group", "form-label", "form-check", "form-text", "is-invalid", "visually-hidden"),
    # Bootstrap's switch markup uses the shared .form-switch and
    # .form-check families, not a "switch-" prefixed one.
    "switch": ("form-switch", "form-check"),
    # Bootstrap's own placeholder markup uses the shared .placeholder
    # family, not a "skeleton-" prefixed one.
    "skeleton": ("skeleton", "placeholder"),
    # Bootstrap's own Collapse plugin toggles the bare .collapsed
    # state class on the trigger; it is not "accordion-" prefixed.
    # A nested Accordion inherits the Card surface, so its partial legitimately
    # scopes the native accordion variables to Bootstrap's Card context.
    "accordion": ("accordion", "collapsed", "card"),
    # Collapsible is a thin Bootstrap Collapse composition whose
    # trigger is still a native .btn inside the component scope.
    "collapsible": ("collapsible", "btn"),
    # Menubar is backed by Bootstrap Dropdown triggers and menus; the
    # shared dropdown/show state classes remain scoped under .menubar.
    "menubar": ("menubar", "dropdown", "show"),
    # The segmented-control track styles Bootstrap's shared
    # .nav-link/.active classes within its own .tabs-list scope,
    # rather than the .nav-pills family Navigation already owns,
    # and also fixes the grid stacking on Bootstrap's own tab-content
    # and tab-pane classes.
    "tabs": ("tabs", "nav-link", "active", "disabled", "tab-content", "tab-pane"),
    # Toggle Group composes Bootstrap's .btn-check + label.btn
    # contract and suppresses the generic pressed transform only
    # inside the .toggle-group scope.
    "toggle_group": ("toggle-group", "btn", "disabled"),
    # Dialog is the Moo catalog name for Bootstrap's Modal component;
    # its native selector family is "modal-", not "dialog-".
    "dialog": ("modal", "show"),
    # Sheet is the Moo catalog name for Bootstrap's Offcanvas
    # component; its native selector family is "offcanvas-", plus
    # the "sheet" marker class used to scope Sheet-only overrides
    # away from Sidebar's own bare .offcanvas usage.
    # Bootstrap's Offcanvas source owns .showing and .hiding as
    # transition lifecycle states alongside .show.
    "sheet": ("offcanvas", "sheet", "show", "showing", "hiding"),
    # Field retunes the spacing of Bootstrap's own shared
    # .form-label/.form-text/.invalid-feedback classes when they sit
    # inside a .field, rather than owning a "field-" prefixed family
    # of its own for them. A caller may compose field_group() with a
    # Bootstrap .row; its scoped .field-group.row rule preserves the row's
    # responsive column geometry and native gutters.
    "field": ("field", "form-label", "form-text", "is-invalid", "invalid-feedback", "row"),
    # Bootstrap has no native Combobox component. The public
    # namespace is a composition of Bootstrap form-control,
    # validation, and Dropdown pieces.
    "combobox": ("combobox", "is-invalid"),
    # Bootstrap has no native Datepicker component. The public
    # namespace is a reference-style trigger/popover/calendar composition
    # around Bootstrap Button primitives (frozen in the RC.3 API
    # freeze; see DECISIONS.md for the .moo-* selector exception).
    "datepicker": (
        "moo-datepicker",
        "moo-calendar",
        "btn",
        "is-invalid",
        "show",
    ),
    # Slider keeps Bootstrap's native .form-range input as the semantic
    # control, while the plain .slider namespace owns the reference-style
    # track, fill, output, orientation, and lifecycle hook wrapper.
    "slider": ("slider", "form-range"),
    # Bootstrap Table owns the static table markup only. DataTable is
    # Moo's documented interactive composition around Bootstrap table,
    # dropdown, button, checkbox, badge, and pagination primitives.
    # The filter-picker trigger's focus-ring rule is scoped with an
    # .input-group ancestor combinator (it targets DataTable's own
    # .datatable-filter-picker-trigger, not .input-group itself), so
    # datatable legitimately references that ancestor context.
    "datatable": (
        "datatable",
        "card",
        "active",
        "badge",
        "btn",
        "btn-check",
        "btn-group",
        "dropdown",
        "dropdown-header",
        "dropdown-item",
        "dropdown-item-check",
        "form-check",
        "input-group",
        "ms-auto",
        "pagination",
        "show",
        "table",
        "table-responsive",
        "text-body-secondary",
        "text-truncate",
    ),
    # Input group owns the compound surface around Bootstrap's native
    # children, so its partial may retune the edge behavior of form,
    # button, validation, and dropdown children while scoped under
    # .input-group. Bootstrap's own forms/_input-group.scss styles
    # both `.input-group > .form-control` and `> .form-select`, so
    # the group legitimately owns .form-select within its scope too.
    "input_group": (
        "input-group",
        "form-control",
        "form-select",
        "btn",
        "dropdown-menu",
        "valid-tooltip",
        "valid-feedback",
        "invalid-tooltip",
        "invalid-feedback",
        "rounded-pill",
        "show",
        "disabled",
    ),
    "close_button": ("btn-close", "disabled"),
    # Tooltip is Bootstrap's overlay component; placement/state
    # classes are emitted by Bootstrap/Popper and retuned only while
    # still scoped to the tooltip surface.
    "tooltip": (
        "tooltip",
        "bs-tooltip-auto",
        "bs-tooltip-bottom",
        "bs-tooltip-end",
        "bs-tooltip-start",
        "bs-tooltip-top",
        "fade",
        "show",
    ),
    # Bootstrap's own alert component positions its native close
    # button under `.alert-dismissible .btn-close`; this keeps that
    # ownership scoped to Alert instead of moving an Alert layout
    # rule into the standalone Close Button partial.
    "alert": ("alert",),
}


class CodePenFormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_codepen_form = False
        self.forms: list[dict[str, str | None]] = []
        self.buttons: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "form" and "data-moo-codepen-form" in attributes:
            self.in_codepen_form = True
            self.forms.append(attributes)
            return
        if self.in_codepen_form and tag == "button":
            self.buttons.append(attributes)

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self.in_codepen_form = False


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str | None]] = []
        self.buttons: list[dict[str, str | None]] = []
        self.images: list[dict[str, str | None]] = []
        self.popover_triggers: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "a":
            self.links.append(attributes)
        if tag == "button":
            self.buttons.append(attributes)
        if tag == "img":
            self.images.append(attributes)
        if tag in {"a", "button"} and attributes.get("data-bs-toggle") == "popover":
            self.popover_triggers.append({"__tag": tag, **attributes})


class StartTagParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append({"__tag": tag, **dict(attrs)})


class CatalogContractTests(CatalogTestCase):
    INTERNAL_PUBLIC_API_SNIPPETS = (
        "Jinja macro API",
        "public macro API",
        "distributed macro",
        "ready Button macro",
        "ready Badge macro",
        "ready Dropdown Menu macro",
        "ready Dropdown Menu macros",
        "toast_target",
        "popover_dismiss_trigger()",
        "alert_dialog_header()",
        "dialog_body()",
        "table_row_actions()",
        "sidebar_provider()",
        "field_group()",
        "field_description()",
        "field_error()",
        "fieldset()",
        "field()",
        "form()",
    )

    def assert_page_actions_region(self, html: str) -> None:
        parser = StartTagParser()
        parser.feed(html)
        actions = [
            tag
            for tag in parser.tags
            if tag.get("__tag") == "div"
            and "moo-doc-page-actions" in (tag.get("class") or "").split()
        ]

        self.assertTrue(actions, "expected a page actions region")
        self.assertEqual(actions[0].get("aria-label"), "Page actions")

    def assert_no_internal_public_api_guidance(
        self,
        surface: str,
        path: str,
    ) -> None:
        for snippet in self.INTERNAL_PUBLIC_API_SNIPPETS:
            if snippet in surface:
                raise AssertionError(
                    f"{path} presents internal build API guidance: {snippet}"
                )

    def write_json_fixture(
        self,
        root: Path,
        name: str,
        payload: dict[str, object],
    ) -> Path:
        path = root / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_main_scroller_keeps_keyboard_focus_targets_immediately_visible(self) -> None:
        styles = (ROOT / "scss/layouts/_app.scss").read_text(
            encoding="utf-8"
        )
        match = re.search(
            r'\.wrapper\[data-layout="app"\] > \[data-slot="page"\] > main\s*'
            r'\{(?P<body>[^}]*)\}',
            styles,
        )

        self.assertIsNotNone(match)
        body = match.group("body")
        self.assertIn("overflow-y: auto", body)
        self.assertNotIn("scroll-behavior: smooth", body)

    def test_app_page_does_not_create_a_second_vertical_scroll_owner(self) -> None:
        styles = (ROOT / "scss/layouts/_app.scss").read_text(
            encoding="utf-8"
        )
        match = re.search(
            r'\.wrapper\[data-layout="app"\] > \[data-slot="page"\]\s*'
            r'\{(?P<body>[^}]*)\}',
            styles,
        )

        self.assertIsNotNone(match)
        assert match is not None
        self.assertNotIn("overflow-y: auto", match.group("body"))

    def test_app_shell_rules_are_owned_by_the_app_layout_module(self) -> None:
        app_path = ROOT / "scss/layouts/_app.scss"
        if not app_path.is_file():
            self.fail("App shell styles are not owned by layouts/_app.scss")
        app_styles = app_path.read_text(encoding="utf-8")
        sidebar_path = ROOT / "scss/components/sidebar/_base.scss"
        self.assertTrue(sidebar_path.is_file())
        sidebar_styles = sidebar_path.read_text(encoding="utf-8")

        self.assertIn('.wrapper[data-layout="app"] {', app_styles)
        self.assertIn(
            '.wrapper[data-layout="app"] > [data-slot="page"] > main {',
            app_styles,
        )
        self.assertNotIn('.wrapper[data-layout="app"] {', sidebar_styles)
        self.assertNotIn(
            '.wrapper[data-layout="app"] > [data-slot="page"] > main {',
            sidebar_styles,
        )

    def test_sidebar_variants_have_explicit_style_owners(self) -> None:
        sidebar_root = ROOT / "scss/components/sidebar"
        app_sidebar_root = ROOT / "scss/layouts/app/sidebar"
        missing = [
            name
            for name in (
                "_base.scss",
                "_menus.scss",
                "_identity.scss",
                "_collapsed.scss",
            )
            if not (sidebar_root / name).is_file()
        ]
        missing.extend(
            name
            for name in ("_base.scss", "_default.scss", "_floating.scss", "_inset.scss")
            if not (app_sidebar_root / name).is_file()
        )
        self.assertEqual(missing, [])
        if missing:
            return
        base = (sidebar_root / "_base.scss").read_text(encoding="utf-8")
        app_base = (app_sidebar_root / "_base.scss").read_text(encoding="utf-8")
        attached = (app_sidebar_root / "_default.scss").read_text(encoding="utf-8")
        floating = (app_sidebar_root / "_floating.scss").read_text(encoding="utf-8")
        inset = (app_sidebar_root / "_inset.scss").read_text(encoding="utf-8")

        self.assertFalse((sidebar_root / "_layout.scss").exists())
        self.assertFalse((sidebar_root / "_inset.scss").exists())
        self.assertNotRegex(base, r"(?m)^\.sidebar\s*\{")
        self.assertIn(".sidebar-inner {", base)
        self.assertIn(".sidebar {", app_base)
        self.assertIn("border-right", attached)
        self.assertIn("border-left", attached)
        self.assertIn('data-variant="floating"', floating)
        self.assertIn("prefers-reduced-motion", floating)
        self.assertIn(':has(> .sidebar[data-variant="inset"])', inset)
        self.assertNotIn("prefers-reduced-motion", base)
        self.assertNotIn('data-variant="floating"', base)
        self.assertNotIn('data-variant="floating"', attached)

    def test_app_owns_sidebar_shell_variants_and_component_owns_inner_surface(self) -> None:
        component_root = ROOT / "scss/components/sidebar"
        app_sidebar_root = ROOT / "scss/layouts/app/sidebar"
        required_app_partials = ("_base.scss", "_default.scss", "_floating.scss", "_inset.scss")
        missing = [
            name for name in required_app_partials
            if not (app_sidebar_root / name).is_file()
        ]
        self.assertEqual(missing, [])
        if missing:
            return

        component_styles = (component_root / "_base.scss").read_text(encoding="utf-8")
        app_styles = "\n".join(
            (app_sidebar_root / name).read_text(encoding="utf-8")
            for name in required_app_partials
        )

        self.assertNotRegex(component_styles, r"(?m)^\.sidebar\s*\{")
        self.assertIn(".sidebar-inner", component_styles)
        self.assertIn(".sidebar[data-side=\"left\"]", app_styles)
        self.assertIn('data-variant="floating"', app_styles)
        self.assertIn('data-variant="inset"', app_styles)
        self.assertFalse((component_root / "_sidebar.scss").exists())
        self.assertFalse((component_root / "_floating.scss").exists())

    def test_catalog_main_keeps_vertical_scroll_fade_below_header(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        introduction = self.read_output("introduction/index.html")
        page_root = re.search(r'<div data-slot="page"[^>]*>', introduction)
        main = re.search(
            r'<main id="main-content" tabindex="-1"[^>]*>', introduction
        )

        self.assertIsNotNone(page_root)
        self.assertIsNotNone(main)
        assert page_root is not None
        assert main is not None
        self.assertNotIn('class="scroll-fade-y no-scrollbar"', page_root.group(0))
        self.assertIn('class="scroll-fade-y no-scrollbar"', main.group(0))

        styles = read_catalog_styles()
        catalog_main = re.search(
            r'\.moo-catalog > \.wrapper\[data-layout="app"\] > '
            r'\[data-slot="page"\] > main\s*\{(?P<body>[^}]*)\}',
            styles,
        )
        self.assertIsNotNone(catalog_main)
        assert catalog_main is not None
        self.assertNotIn("overflow-y: auto;", catalog_main.group("body"))

    def test_examples_keep_document_vertical_rhythm(self) -> None:
        styles = read_catalog_styles()
        examples_page = re.search(
            r"\.moo-examples-page\s*\{(?P<body>[^}]*)\}", styles
        )

        self.assertIsNotNone(examples_page)
        assert examples_page is not None
        self.assertIn("gap: 3rem;", examples_page.group("body"))
        self.assertIn("padding-block: 3rem 5rem;", examples_page.group("body"))

        footer_shell = re.search(
            r'\.moo-catalog > \.wrapper\[data-layout="app"\] > '
            r'\[data-slot="page"\] > footer:has\(> \.container-xl > '
            r'\.moo-examples-footer\) > \.container-xl\s*\{(?P<body>[^}]*)\}',
            styles,
        )
        self.assertIsNotNone(footer_shell)
        assert footer_shell is not None
        self.assertIn("max-width: none;", footer_shell.group("body"))
        self.assertIn("padding-inline: 0;", footer_shell.group("body"))

        footer = re.search(r"\.moo-examples-footer\s*\{(?P<body>[^}]*)\}", styles)
        self.assertIsNotNone(footer)
        assert footer is not None
        self.assertIn("position: relative;", footer.group("body"))
        self.assertIn("z-index: $zindex-fixed;", footer.group("body"))

    def test_form_component_preview_fields_center_on_their_control_width(self) -> None:
        styles = read_catalog_styles()

        for selector, expected_max_width in (
            (
                ".moo-example__preview--narrow > .field:has(> .combobox)",
                "$moo-combobox-width",
            ),
            (
                ".moo-example__preview--narrow > .field:has(> .combobox--multiple)",
                "$moo-combobox-multiple-width",
            ),
            (
                ".moo-example__preview--medium > .field:has(> .moo-datepicker)",
                "$moo-datepicker-width",
            ),
            (
                ".moo-example__preview--narrow > .field:has(> .slider--vertical)",
                "max-content",
            ),
            (
                ".moo-example__preview--narrow > .field:has(> .form-switch)",
                "max-content",
            ),
        ):
            with self.subTest(selector=selector):
                match = re.search(
                    rf"{re.escape(selector)}\s*\{{(?P<body>[^}}]*)\}}",
                    styles,
                )
                self.assertIsNotNone(match)
                assert match is not None
                self.assertIn(
                    f"max-width: {expected_max_width};",
                    match.group("body"),
                )

    def test_catalog_github_link_stays_neutral_when_base_color_changes(self) -> None:
        styles = read_catalog_styles()
        match = re.search(
            r"\.moo-catalog__github-link\s*\{(?P<body>[^}]*)\}",
            styles,
        )

        self.assertIsNotNone(match)
        body = match.group("body")
        self.assertIn("--bs-btn-color: var(--bs-body-bg);", body)
        self.assertIn(
            "--bs-btn-bg: color-mix(in srgb, var(--bs-body-color) 88%, var(--bs-body-bg));",
            body,
        )
        self.assertIn("--bs-btn-border-color: var(--bs-btn-bg);", body)
        self.assertIn("--bs-btn-hover-color: var(--bs-body-bg);", body)
        self.assertIn("--bs-btn-hover-bg: var(--bs-body-color);", body)
        self.assertIn("--bs-btn-hover-border-color: var(--bs-body-color);", body)
        self.assertIn("--bs-btn-active-color: var(--bs-body-bg);", body)
        self.assertIn("--bs-btn-active-bg: var(--bs-body-color);", body)
        self.assertIn("--bs-btn-active-border-color: var(--bs-body-color);", body)
        self.assertNotIn("var(--moo-primary", body)
        self.assertNotIn("var(--bs-primary", body)

    def test_catalog_dark_rules_are_bounded_by_resolved_owners(self) -> None:
        styles = read_catalog_styles()
        dark_scope = (
            '@scope (.moo-ui[data-bs-theme="dark"]) '
            'to (:where(.moo-ui[data-bs-theme="light"], .moo-ui[data-bs-theme="dark"])) {'
        )

        self.assertIn(dark_scope, styles)
        self.assertNotRegex(styles, r'(?m)^\[data-bs-theme="dark"\]')

    def test_settings_mode_picker_chrome_is_not_theme_builder_tinted(self) -> None:
        styles = read_catalog_styles()

        for token in (
            "--moo-settings-panel-option-border",
            "--moo-settings-panel-option-active-border",
            "--moo-settings-panel-option-check-bg",
            "--moo-settings-panel-option-check-border",
            "--moo-settings-panel-option-check-color",
            "--moo-settings-panel-option-active-check-bg",
            "--moo-settings-panel-option-active-check-border",
            "--moo-settings-panel-option-active-check-color",
        ):
            with self.subTest(token=token):
                self.assertIn(token, styles)

        settings_tokens = re.search(
            r"(?m)^#catalog-settings\s*\{(?P<body>[^}]*)\}",
            styles,
        )
        self.assertIsNotNone(settings_tokens)
        settings_tokens_body = settings_tokens.group("body")
        self.assertIn(
            "--moo-settings-panel-option-border: var(--bs-border-color);",
            settings_tokens_body,
        )
        self.assertIn(
            "--moo-settings-panel-option-active-border: var(--bs-border-color);",
            settings_tokens_body,
        )

        theme_thumb = re.search(
            r"(?m)^\.moo-settings-panel__theme-thumb\s*\{(?P<body>[^}]*)\}",
            styles,
        )
        self.assertIsNotNone(theme_thumb)
        self.assertIn(
            "border: var(--bs-border-width) solid var(--moo-settings-panel-option-border);",
            theme_thumb.group("body"),
        )
        self.assertIn("isolation: isolate;", theme_thumb.group("body"))
        self.assertIn("background-clip: padding-box;", theme_thumb.group("body"))

        for selector, token in (
            (
                r"\.moo-settings-panel__theme-thumb--light",
                "$moo-catalog-settings-thumb-light",
            ),
            (
                r"\.moo-settings-panel__theme-thumb--dark",
                "$moo-catalog-settings-thumb-dark",
            ),
        ):
            with self.subTest(selector=selector):
                thumb_variant = re.search(
                    rf"(?ms)^{selector}\s*\{{(?P<body>.*?)^\}}",
                    styles,
                )
                self.assertIsNotNone(thumb_variant)
                variant_body = thumb_variant.group("body")
                self.assertIn(f"background-color: #{{{token}}};", variant_body)
                self.assertNotIn("background:", variant_body)

        system_thumb = re.search(
            r"(?ms)^\.moo-settings-panel__theme-thumb--system\s*\{(?P<body>.*?)^\}",
            styles,
        )
        self.assertIsNotNone(system_thumb)
        system_thumb_body = system_thumb.group("body")
        self.assertIn(
            "background-color: #{$moo-catalog-settings-thumb-dark};",
            system_thumb_body,
        )
        self.assertNotIn("background:", system_thumb_body)
        self.assertNotIn("background-image:", system_thumb_body)

        system_thumb_layer = re.search(
            r"(?ms)^\.moo-settings-panel__theme-thumb--system::before\s*\{(?P<body>.*?)^\}",
            styles,
        )
        self.assertIsNotNone(system_thumb_layer)
        system_thumb_layer_body = system_thumb_layer.group("body")
        for value in (
            'content: "";',
            "position: absolute;",
            "inset: 0;",
            "z-index: 0;",
            "border-radius: calc(var(--bs-border-radius-sm) - var(--bs-border-width));",
            "background-image: linear-gradient(",
            "#{$moo-catalog-settings-thumb-light} 0 50%",
            "#{$moo-catalog-settings-thumb-dark} 50% 100%",
            "pointer-events: none;",
        ):
            with self.subTest(value=value):
                self.assertIn(value, system_thumb_layer_body)

        dark_system_thumb_layer = re.search(
            r'(?ms)^@scope \(\.moo-ui\[data-bs-theme="dark"\]\) '
            r'to \(:where\(\.moo-ui\[data-bs-theme="light"\], '
            r'\.moo-ui\[data-bs-theme="dark"\]\)\) \{\s+'
            r':scope \.moo-settings-panel__theme-thumb--system::before\s*'
            r"\{(?P<body>.*?)^  \}",
            styles,
        )
        self.assertIsNotNone(dark_system_thumb_layer)
        self.assertIn(
            "#{$moo-catalog-settings-system-thumb-light-dark} 0 50%",
            dark_system_thumb_layer.group("body"),
        )

        system_thumb_content = re.search(
            r"(?ms)^\.moo-settings-panel__theme-thumb--system > "
            r"\.moo-settings-panel__theme-thumb-bar,\n"
            r"\.moo-settings-panel__theme-thumb--system > "
            r"\.moo-settings-panel__theme-thumb-body\s*\{(?P<body>.*?)^\}",
            styles,
        )
        self.assertIsNotNone(system_thumb_content)
        system_thumb_content_body = system_thumb_content.group("body")
        self.assertIn("position: relative;", system_thumb_content_body)
        self.assertIn("z-index: 1;", system_thumb_content_body)

        checked_thumb = re.search(
            r"(?m)^\.moo-settings-panel__theme-option:has\(\.btn-check:checked\) "
            r"\.moo-settings-panel__theme-thumb\s*\{(?P<body>[^}]*)\}",
            styles,
        )
        self.assertIsNotNone(checked_thumb)
        checked_thumb_body = checked_thumb.group("body")
        self.assertIn(
            "border-color: var(--moo-settings-panel-option-active-border);",
            checked_thumb_body,
        )
        self.assertIn(
            "box-shadow: 0 0 0 0.1875rem color-mix(in srgb, var(--moo-settings-panel-option-active-border) 80%, transparent);",
            checked_thumb_body,
        )
        self.assertNotIn("var(--moo-ring)", checked_thumb_body)

        focused_thumb = re.search(
            r"(?m)^\.moo-settings-panel__theme-option:has\(\.btn-check:focus-visible\) "
            r"\.moo-settings-panel__theme-thumb\s*\{(?P<body>[^}]*)\}",
            styles,
        )
        self.assertIsNotNone(focused_thumb)
        focused_thumb_body = focused_thumb.group("body")
        self.assertIn("border-color: var(--moo-ring);", focused_thumb_body)
        self.assertIn(
            "box-shadow: 0 0 0 0.25rem color-mix(in srgb, var(--moo-ring) 40%, transparent);",
            focused_thumb_body,
        )

        theme_check = re.search(
            r"(?m)^\.moo-settings-panel__theme-check\s*\{(?P<body>[^}]*)\}",
            styles,
        )
        self.assertIsNotNone(theme_check)
        theme_check_body = theme_check.group("body")
        for value in (
            "border: 2px solid var(--moo-settings-panel-option-check-border);",
            "background-color: var(--moo-settings-panel-option-check-bg);",
            "color: var(--moo-settings-panel-option-check-color);",
        ):
            with self.subTest(value=value):
                self.assertIn(value, theme_check_body)

        checked_check = re.search(
            r"(?m)^\.moo-settings-panel__theme-option:has\(\.btn-check:checked\) "
            r"\.moo-settings-panel__theme-check\s*\{(?P<body>[^}]*)\}",
            styles,
        )
        self.assertIsNotNone(checked_check)
        checked_check_body = checked_check.group("body")
        for value in (
            "border-color: var(--moo-settings-panel-option-active-check-border);",
            "background-color: var(--moo-settings-panel-option-active-check-bg);",
            "color: var(--moo-settings-panel-option-active-check-color);",
        ):
            with self.subTest(value=value):
                self.assertIn(value, checked_check_body)

        dark_system_checked_check = re.search(
            r'(?ms)^@scope \(\.moo-ui\[data-bs-theme="dark"\]\) '
            r'to \(:where\(\.moo-ui\[data-bs-theme="light"\], '
            r'\.moo-ui\[data-bs-theme="dark"\]\)\) \{\s+'
            r':scope \.moo-settings-panel__theme-option:has\(\.btn-check\[value="system"\]:checked\) '
            r"\.moo-settings-panel__theme-check\s*\{(?P<body>.*?)^  \}",
            styles,
        )
        self.assertIsNotNone(dark_system_checked_check)
        self.assertIn(
            "background-color: #{$moo-catalog-settings-system-active-check-bg-dark};",
            dark_system_checked_check.group("body"),
        )

        for mutable_token in (
            "var(--bs-border-color)",
            "var(--bs-body-bg)",
            "var(--bs-body-color)",
        ):
            with self.subTest(mutable_token=mutable_token):
                self.assertNotIn(mutable_token, theme_thumb.group("body"))
                self.assertNotIn(mutable_token, theme_check_body)
                self.assertNotIn(mutable_token, checked_check_body)

    def test_settings_panel_uses_default_sheet_backdrop_and_scroll_behavior(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        page = self.read_output("components/button.html")
        match = re.search(r'<div\b[^>]*\bid="catalog-settings"[^>]*>', page)

        self.assertIsNotNone(match, "catalog settings panel root not found")
        settings_root = match.group(0)
        self.assertIn('class="offcanvas offcanvas-end sheet"', settings_root)
        self.assertNotIn("data-bs-backdrop", settings_root)
        self.assertNotIn("data-bs-scroll", settings_root)

    def test_settings_builder_color_dropdowns_render_swatch_indicators(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        page = self.read_output("components/button.html")
        settings_panel = page.split('id="catalog-settings"', 1)[1]
        style_dropdown, after_style = settings_panel.split(
            "data-moo-catalog-theme-builder-base-color", 1
        )
        base_dropdown, after_base = after_style.split(
            "data-moo-catalog-theme-builder-theme-color", 1
        )
        theme_dropdown, after_theme = after_base.split(
            "data-moo-catalog-theme-builder-chart-color", 1
        )
        chart_dropdown, font_dropdowns = after_theme.split(
            "data-moo-catalog-theme-builder-heading-font", 1
        )

        self.assertNotIn("data-moo-catalog-theme-builder-swatch", style_dropdown)
        for swatch in (
            "base-color-neutral",
            "base-color-zinc",
            "base-color-stone",
            "base-color-mauve",
            "base-color-olive",
            "base-color-mist",
            "base-color-taupe",
        ):
            with self.subTest(swatch=swatch):
                self.assertIn(
                    f'data-moo-catalog-theme-builder-swatch="{swatch}"',
                    base_dropdown,
                )
        self.assertNotIn('data-moo-catalog-theme-builder-swatch="base-color-blue"', base_dropdown)
        for swatch in (
            "theme-color-neutral",
            "theme-color-blue",
            "theme-color-azure",
            "theme-color-indigo",
            "theme-color-purple",
            "theme-color-orange",
            "theme-color-pink",
            "theme-color-red",
            "theme-color-yellow",
            "theme-color-lime",
            "theme-color-green",
            "theme-color-teal",
            "theme-color-cyan",
        ):
            with self.subTest(swatch=swatch):
                self.assertIn(
                    f'data-moo-catalog-theme-builder-swatch="{swatch}"',
                    theme_dropdown,
                )
        for swatch in (
            "chart-color-neutral",
            "chart-color-blue",
            "chart-color-azure",
            "chart-color-indigo",
            "chart-color-purple",
            "chart-color-orange",
            "chart-color-pink",
            "chart-color-red",
            "chart-color-yellow",
            "chart-color-lime",
            "chart-color-green",
            "chart-color-teal",
            "chart-color-cyan",
        ):
            with self.subTest(swatch=swatch):
                self.assertIn(
                    f'data-moo-catalog-theme-builder-swatch="{swatch}"',
                    chart_dropdown,
                )
        self.assertNotIn("data-moo-catalog-theme-builder-swatch", font_dropdowns)

        styles = read_catalog_styles()
        self.assertIn(
            ".moo-settings-panel__dropdown-item[data-moo-catalog-theme-builder-swatch] "
            ".dropdown-item-check__indicator",
            styles,
        )
        variant_styles = styles.split(
            "// These selected-color variants must share the owner scope above.",
            1,
        )[1].split(".moo-settings-panel__theme-group", 1)[0]
        self.assertIn(":scope {", variant_styles)
        for swatch in ("base-color-stone", "theme-color-blue", "chart-color-blue"):
            with self.subTest(swatch=swatch):
                self.assertIn(
                    f'[data-moo-catalog-theme-builder-swatch="{swatch}"] '
                    ".dropdown-item-check__indicator",
                    variant_styles,
                )
        self.assertIn(
            'data-moo-catalog-theme-builder-swatch="theme-color-blue"',
            styles,
        )
        base_neutral_style = re.search(
            r'\.moo-settings-panel__dropdown-trigger-swatch'
            r'\[data-moo-catalog-theme-builder-trigger-swatch="base-color-neutral"\],\n'
            r'\.moo-settings-panel__dropdown-item'
            r'\[data-moo-catalog-theme-builder-swatch="base-color-neutral"\] '
            r'\.dropdown-item-check__indicator \{\n(?P<body>.*?)\n\}',
            styles,
            re.DOTALL,
        )
        self.assertIsNotNone(
            base_neutral_style,
            "base color Neutral swatch should have an explicit quiet default style",
        )
        base_neutral_body = base_neutral_style.group("body")
        self.assertIn(
            "--moo-settings-panel-swatch-background: var(--bs-body-bg);",
            base_neutral_body,
        )
        self.assertIn(
            "--moo-settings-panel-swatch-border: color-mix(in srgb, var(--moo-border) 68%, transparent);",
            base_neutral_body,
        )
        self.assertIn(
            "--moo-settings-panel-swatch-check-color: var(--bs-body-color);",
            base_neutral_body,
        )

    def test_visible_component_lists_are_sorted_by_label(self) -> None:
        sorted_loop = (
            '{% for component in catalog | sort(attribute="label") %}'
        )

        for path in (
            ROOT / "site/src/shell/sidebar.html.jinja",
            ROOT / "site/src/pages/components/index.html.jinja",
        ):
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertTrue(
                    sorted_loop in path.read_text(encoding="utf-8"),
                    f"{path.relative_to(ROOT)} must sort components by label",
                )

    def test_ready_components_have_catalog_icons(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        component_index = self.read_output("components/index.html")

        self.assertIn('href="../components/chart/"', component_index)
        self.assertNotRegex(
            component_index,
            r'href="\.\./components/chart/"[^>]*>[\s\S]{0,240}?data-lucide="component"',
        )

    def test_dashboard_charts_put_stable_ids_on_the_public_root(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        overview = self.read_output("examples/dashboard/overview/index.html")

        self.assertRegex(
            overview,
            r'<div class="chart moo-dashboard-chart" id="overview-revenue-chart"',
        )
        self.assertRegex(
            overview,
            r'<div class="chart moo-dashboard-chart" id="overview-visitors-chart"',
        )
        self.assertNotRegex(
            overview,
            r'<canvas id="overview-(?:revenue|visitors)-chart"',
        )

    def test_ready_example_preview_images_are_present_and_valid(self) -> None:
        examples = site_build.load_examples()

        missing = []
        for example in examples:
            slug = example["slug"]
            path = STATIC / "images/examples" / f"{slug}.png"
            if not path.is_file():
                missing.append(slug)
                continue

            width, height, _color_type = read_png_ihdr(path)
            with self.subTest(slug=slug):
                self.assertGreater(width, 0)
                self.assertGreater(height, 0)
                self.assertAlmostEqual(width / height, 16 / 9, delta=0.02)

        self.assertEqual(missing, [])

    def _load_example_preview_generator(self):
        path = ROOT / "scripts/generate_example_previews.py"
        spec = importlib.util.spec_from_file_location(
            "generate_example_previews",
            path,
        )
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        return generator

    def test_example_preview_generator_covers_every_example_page(self) -> None:
        generator = self._load_example_preview_generator()

        generator_slugs = set(generator.resolve_example_slugs(generator.parse_args([])))
        expected_slugs = {example["slug"] for example in site_build.load_examples()}

        self.assertEqual(generator_slugs, expected_slugs)

    def test_example_preview_generator_can_refresh_a_single_example(self) -> None:
        generator = self._load_example_preview_generator()

        self.assertEqual(
            generator.resolve_example_slugs(generator.parse_args(["dashboard/overview"])),
            ("dashboard/overview",),
        )
        self.assertEqual(generator.parse_args([]).slugs, [])

    def test_ready_component_sidebar_icons_do_not_fall_back_for_new_components(self) -> None:
        source = (ROOT / "site/src/includes/component-icons.html.jinja").read_text(
            encoding="utf-8"
        )

        for slug in (
            "alert-dialog",
            "combobox",
            "context-menu",
            "datatable",
            "form",
            "menubar",
            "skeleton",
            "toggle-group",
        ):
            with self.subTest(slug=slug):
                self.assertRegex(source, rf'"{re.escape(slug)}":\s*"(?!component")')

    def test_form_adjacent_sidebar_icons_use_distinct_semantic_glyphs(self) -> None:
        source = (ROOT / "site/src/includes/component-icons.html.jinja").read_text(
            encoding="utf-8"
        )

        for slug, icon in (
            ("form", "form"),
            ("field", "rectangle-ellipsis"),
            ("input-group", "brackets"),
            ("skeleton", "square-dashed"),
        ):
            with self.subTest(slug=slug):
                self.assertRegex(source, rf'"{re.escape(slug)}":\s*"{icon}"')

    def test_public_site_does_not_claim_certified_components_before_certification(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        surfaces = {
            "home": self.read_output("index.html"),
            "examples": self.read_output("examples/index.html"),
            "tasks": self.read_output("examples/dashboard/tasks.html"),
        }

        for name, output in surfaces.items():
            with self.subTest(surface=name):
                self.assertNotIn("certified components", output)
                self.assertNotIn("certified Data Table", output)

    def test_codepen_payloads_do_not_claim_certified_components_before_certification(self) -> None:
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        self.assertEqual(certification["status"], "preview")
        self.assertEqual(certification["certifiedComponents"], [])

        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        claim_pattern = re.compile(r"\bcertified\b[^.]{0,160}\bcomponents?\b")
        for path in sorted((ROOT / "site-dist").rglob("*.html")):
            payloads = codepen_payloads_from_html(path.read_text(encoding="utf-8"))
            for index, payload in enumerate(payloads):
                for key in ("title", "description", "html", "css", "js"):
                    text = " ".join(unescape(str(payload.get(key, ""))).lower().split())
                    with self.subTest(
                        page=path.relative_to(ROOT / "site-dist").as_posix(),
                        payload=index,
                        key=key,
                    ):
                        self.assertIsNone(claim_pattern.search(text))

    def test_codepen_payloads_use_package_entrypoints(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        codepen_version = "latest"
        package_js_entrypoints = {
            file.removeprefix("dist/js/")
            for file in json.loads(
                (ROOT / "package.json").read_text(encoding="utf-8")
            )["files"]
            if file.startswith("dist/js/")
        }
        import_pattern = re.compile(
            rf"@wpmoo/ui@{re.escape(codepen_version)}/dist/js/(?P<entrypoint>[\w.-]+\.js)"
        )

        for path in sorted((ROOT / "site-dist").rglob("*.html")):
            payloads = codepen_payloads_from_html(path.read_text(encoding="utf-8"))
            for index, payload in enumerate(payloads):
                for match in import_pattern.finditer(str(payload.get("js", ""))):
                    entrypoint = match.group("entrypoint")
                    with self.subTest(
                        page=path.relative_to(ROOT / "site-dist").as_posix(),
                        payload=index,
                        entrypoint=entrypoint,
                    ):
                        self.assertIn(entrypoint, package_js_entrypoints)

    def test_codepen_payloads_follow_latest_for_all_moo_assets(self) -> None:
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(site_build.PACKAGE_VERSION, package["version"])

        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        package_version_pattern = re.compile(r"@wpmoo/ui@([^/\"';\s]+)")
        for path in sorted((ROOT / "site-dist").rglob("*.html")):
            for index, payload in enumerate(
                codepen_payloads_from_html(path.read_text(encoding="utf-8"))
            ):
                package_versions = set()
                for key in ("css", "css_external", "js", "js_external"):
                    package_versions.update(
                        package_version_pattern.findall(str(payload.get(key, "")))
                    )
                with self.subTest(
                    page=path.relative_to(ROOT / "site-dist").as_posix(),
                    payload=index,
                ):
                    self.assertEqual(
                        package_versions,
                        {"latest"},
                    )

    def test_codepen_shows_interactive_examples_from_published_runtime_loader(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        demo_js = (ROOT / "site-dist/assets/js/codepen-demo.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("delete componentRuntimePromises[url];", demo_js)

        expected_runtime = {
            "components/chart.html": ("chart", "chart.js", ".chart", "MooChart"),
            "components/combobox.html": (
                "combobox",
                "combobox.js",
                ".combobox",
                "Combobox",
            ),
            "components/context-menu.html": (
                "context-menu",
                "context-menu.js",
                ".context-menu",
                "ContextMenu",
            ),
            "components/datepicker.html": (
                "datepicker",
                "datepicker.js",
                ["[data-datepicker]", "[data-datepicker-range]", "[data-calendar]"],
                "MooDatepicker",
            ),
            "components/slider.html": (
                "slider",
                "slider.js",
                "[data-slider]",
                "MooSlider",
            ),
            "charts/index.html": ("chart", "chart.js", ".chart", "MooChart"),
        }
        for path, (component_slug, entrypoint, selector, symbol) in expected_runtime.items():
            with self.subTest(path=path):
                page = self.read_output(path)
                self.assertIn("Try in CodePen", page)
                self.assertIn("data-moo-codepen-form", page)

                payloads = codepen_payloads_from_html(page)
                self.assertTrue(payloads, f"{path} has no CodePen payloads")
                for payload in payloads:
                    js = str(payload["js"])
                    self.assertNotIn("window.MooCodePen", js)
                    self.assertNotIn(f"dist/js/{entrypoint}", js)
                    self.assertNotIn("getOrCreateInstance", js)
                    self.assertNotIn("should be wired", js)

                self.assertIn(f'"{component_slug}"', demo_js)
                self.assertIn(f"dist/js/{entrypoint}", demo_js)
                selectors = selector if isinstance(selector, list) else [selector]
                for runtime_selector in selectors:
                    self.assertIn(runtime_selector, demo_js)
                self.assertIn(symbol, demo_js)
                self.assertIn("getOrCreateInstance", demo_js)

    def test_component_codepen_payload_html_contains_only_example_markup(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        inspected_payloads = 0
        for path in sorted((ROOT / "site-dist/components").rglob("*.html")):
            page = path.read_text(encoding="utf-8")
            payloads = codepen_payloads_from_html(page)
            if "data-moo-codepen-form" not in page:
                continue

            self.assertTrue(
                payloads,
                f"{path.relative_to(ROOT / 'site-dist').as_posix()} has no CodePen payloads",
            )
            for index, payload in enumerate(payloads):
                html = str(payload.get("html", ""))
                with self.subTest(
                    page=path.relative_to(ROOT / "site-dist").as_posix(),
                    payload=index,
                ):
                    self.assertRegex(
                        html,
                        r"<[a-z][^>]*>",
                        "CodePen payload should include component example markup",
                    )
                    self.assertNotIn("window.MooCodePen", html)
                    self.assertNotIn("MooCodePenDemo.init", html)
                    # Chart's explicit native ESM vendors require inert JSON,
                    # while executable HTML bootstrap code remains forbidden.
                    maps = re.findall(r'<script type="importmap">(.*?)</script>', html, re.S)
                    if path.relative_to(SITE_DIST).as_posix() == "components/chart/index.html":
                        self.assertEqual(len(maps), 1)
                        self.assertEqual(json.loads(maps[0]), {"imports": {
                            "chart.js/auto": "https://cdn.jsdelivr.net/npm/chart.js@4.6.1/auto/auto.js",
                            "@kurkle/color": "https://cdn.jsdelivr.net/npm/@kurkle/color@0.3.4/dist/color.esm.js",
                        }})
                    else:
                        self.assertEqual(maps, [])
                    executable_html = re.sub(
                        r'<script type="importmap">.*?</script>', "", html, flags=re.S,
                    )
                    self.assertNotIn("<script", executable_html.lower())
                    for marker in (
                        "data-moo-codepen-form",
                        "data-moo-code-panel",
                        "data-moo-code-toggle",
                        "data-moo-code-copy",
                        "moo-examples-footer",
                        "moo-examples-footer__component-trigger",
                        "moo-examples-footer__preview",
                        "moo-example__toolbar",
                        "moo-example__actions",
                        "moo-example__codepen",
                        "moo-example__source",
                        "moo-code__",
                        "moo-component-header",
                        "moo-doc-",
                        "moo-catalog",
                    ):
                        self.assertNotIn(marker, html)
                    inspected_payloads += 1
        self.assertGreater(inspected_payloads, 0)

    def test_codepen_prefill_payloads_use_browser_safe_form_fields(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        for path in ("components/chart.html", "components/datepicker.html"):
            with self.subTest(path=path):
                page = self.read_output(path)
                payloads = codepen_payloads_from_html(page)

                self.assertFalse(
                    '<input type="hidden" name="data"' in page,
                    f"{path} should not put the CodePen JSON payload in an attribute",
                )
                self.assertTrue(
                    '<textarea name="data" hidden>' in page,
                    f"{path} should submit the CodePen JSON payload as field text",
                )
                self.assertEqual(page.count("data-moo-codepen-form"), len(payloads))
                self.assertTrue(all(payload.get("title") for payload in payloads))

    def test_component_codepen_payloads_keep_inline_icons(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        payload = codepen_payload_from_output(
            "components/datepicker.html",
            "Moo UI Date Picker - Basic",
        )
        html = str(payload["html"])

        self.assertIn('data-lucide="calendar"', html)
        self.assertIn("<svg", html)
        self.assertNotIn('<i class="lucide lucide-calendar"', html)

    def test_codepen_runtime_gating_policy_is_owned_by_codepen_include(self) -> None:
        codepen_source = (ROOT / "site/src/includes/codepen.html.jinja").read_text(
            encoding="utf-8"
        )
        self.assertIn("codepen_button_if_available", codepen_source)
        self.assertIn("codepen_js_runtime_slugs", codepen_source)
        self.assertIn("codepen_cdn_runtime_slugs", codepen_source)

        for template in (
            "site/src/includes/example.html.jinja",
            "site/src/includes/chart-template.html.jinja",
        ):
            with self.subTest(template=template):
                source = (ROOT / template).read_text(encoding="utf-8")
                self.assertNotIn("product.codepenCdnVersion", source)
                self.assertNotIn("codepenCurrentPackage", source)
                self.assertNotIn("codepen_cdn_runtime_slugs", source)

    def test_public_changelog_does_not_claim_certified_components_before_certification(self) -> None:
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        self.assertEqual(certification["status"], "preview")
        self.assertEqual(certification["certifiedComponents"], [])
        source = (ROOT / "site/src/pages/changelog.html.jinja").read_text(
            encoding="utf-8"
        )
        normalized_source = " ".join(source.split())

        forbidden_claims = (
            "certified Tier 3 components",
            "certified components",
            "certified Data Table",
        )
        for claim in forbidden_claims:
            with self.subTest(claim=claim):
                self.assertNotIn(claim, normalized_source)

    def test_users_example_uses_tasks_datatable_toolbar_pattern(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        users = self.read_output("examples/dashboard/users.html")

        self.assertIn('data-datatable-filter-mode="picker"', users)
        self.assertIn("datatable-view-toggle", users)
        self.assertIn('data-datatable-view="table"', users)
        self.assertIn('value="cards"', users)
        self.assertNotIn('data-datatable-filter-mode="inline"', users)
        self.assertNotIn("datatable--responsive-scroll", users)

    def test_dashboard_overview_owns_one_page_wrapper_and_unique_chart_types(self) -> None:
        page_source = (
            ROOT / "site/src/pages/examples/dashboard/overview.html.jinja"
        ).read_text(encoding="utf-8")
        block_source = (
            ROOT / "site/src/blocks/dashboard_overview.html.jinja"
        ).read_text(encoding="utf-8")

        self.assertEqual(page_source.count('class="moo-examples-page"'), 1)
        self.assertNotIn('class="moo-examples-page"', block_source)
        self.assertNotIn('style="', block_source)

        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_output("examples/dashboard/overview.html")

        self.assertEqual(page.count('data-chart="line"'), 1)
        self.assertEqual(page.count('data-chart="bar"'), 1)
        self.assertNotIn("data-chart data-chart=", page)
        self.assertNotIn('data-moo-icon="', page)
        self.assertGreaterEqual(page.count('data-lucide="'), 4)

    def test_dashboard_codepen_css_carries_catalog_only_utility(self) -> None:
        source = (ROOT / "site/src/includes/codepen.html.jinja").read_text(
            encoding="utf-8"
        )

        dashboard_css = source.split(
            "{% macro dashboard_codepen_css() -%}", 1
        )[1].split("{%- endmacro %}", 1)[0]
        self.assertIn(".ls-wide", dashboard_css)

    def test_public_docs_use_moo_ui_brand_name_in_prose(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        surfaces = {
            "home": self.read_output("index.html"),
            "installation": self.read_output("installation.html"),
            "skills": self.read_output("skills.html"),
            "changelog": self.read_output("changelog.html"),
            "components": self.read_output("components/index.html"),
            "readme": (ROOT / "README.md").read_text(encoding="utf-8"),
            "llms": (ROOT / "site/public/llms.txt").read_text(encoding="utf-8"),
        }
        forbidden_brand_fragments = (
            "Moo-owned",
            "Moo owned",
            "Moo's",
            "Moo ESM",
            "Moo stylesheet",
            "Moo stylesheets",
            "Moo component layer",
            "Moo documented extension",
        )

        for name, surface in surfaces.items():
            with self.subTest(surface=name):
                for fragment in forbidden_brand_fragments:
                    self.assertNotIn(fragment, surface)

    def test_acceptance_portal_marks_mobile_keyboard_checks_not_applicable(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_output("acceptance/rc2.html")
        self.assertNotIn("acceptance-accordion-iphone-keyboard", page)
        self.assertNotIn("acceptance-accordion-android-keyboard", page)
        self.assertIn(
            'data-moo-acceptance-kind="Keyboard" data-moo-acceptance-state="N/A"',
            page,
        )
        self.assertNotIn(
            'type="checkbox" disabled aria-label="Keyboard not applicable on iPhone"',
            page,
        )
        self.assertNotIn(
            'type="checkbox" disabled aria-label="Keyboard not applicable on Android"',
            page,
        )
        self.assertIn(
            '<span class="moo-acceptance__matrix-na" aria-label="Keyboard not applicable on iPhone">&ndash;</span>',
            page,
        )
        self.assertIn(
            '<span class="moo-acceptance__matrix-na" aria-label="Keyboard not applicable on Android">&ndash;</span>',
            page,
        )

    def test_rc3_acceptance_portal_uses_separate_release_state(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        rc3_path = DIST / "acceptance/rc3/index.html"
        self.assertTrue(rc3_path.exists(), "RC.3 needs its own acceptance route")
        page = rc3_path.read_text(encoding="utf-8")

        self.assertIn("1.0.0-rc.3", page)
        self.assertIn('data-moo-acceptance-key="rc3-component-matrix"', page)
        self.assertIn("0/450", page)
        self.assertNotIn("rc2-component-matrix", page)

    def test_rc4_acceptance_portal_uses_separate_release_state(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        rc4_path = DIST / "acceptance/rc4/index.html"
        self.assertTrue(rc4_path.exists(), "RC.4 needs its own acceptance route")
        page = rc4_path.read_text(encoding="utf-8")

        self.assertIn("1.0.0-rc.4", page)
        self.assertIn('data-moo-acceptance-key="rc4-component-matrix"', page)
        self.assertIn("0/450", page)
        self.assertNotIn("rc3-component-matrix", page)

    def test_rc5_acceptance_portal_uses_separate_release_state(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        rc5_path = DIST / "acceptance/rc5/index.html"
        self.assertTrue(rc5_path.exists(), "RC.5 needs its own acceptance route")
        page = rc5_path.read_text(encoding="utf-8")

        self.assertIn("1.0.0-rc.5", page)
        self.assertIn('data-moo-acceptance-key="rc5-component-matrix"', page)
        self.assertIn("0/450", page)
        self.assertNotIn("rc4-component-matrix", page)

    def test_rc6_acceptance_portal_uses_separate_release_state(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        rc6_path = DIST / "acceptance/rc6/index.html"
        self.assertTrue(rc6_path.exists(), "RC.6 needs its own acceptance route")
        page = rc6_path.read_text(encoding="utf-8")

        self.assertIn("1.0.0-rc.6", page)
        self.assertIn('data-moo-acceptance-key="rc6-component-matrix"', page)
        self.assertIn("0/450", page)
        self.assertNotIn("rc5-component-matrix", page)

    def test_rc7_acceptance_portal_uses_separate_release_state(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        rc7_path = DIST / "acceptance/rc7/index.html"
        self.assertTrue(rc7_path.exists(), "RC.7 needs its own acceptance route")
        page = rc7_path.read_text(encoding="utf-8")

        self.assertIn("1.0.0-rc.7", page)
        self.assertIn('data-moo-acceptance-key="rc7-component-matrix"', page)
        self.assertIn("0/450", page)
        self.assertNotIn("rc6-component-matrix", page)

    def test_certification_fixtures_get_build_time_pagination(self) -> None:
        source = (
            ROOT / "tests/fixtures/certification/accordion.html"
        ).read_text(encoding="utf-8")
        self.assertNotIn("moo-fixture-pagination", source)

        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        accordion = (
            DIST / "tests/fixtures/certification/accordion.html"
        ).read_text(encoding="utf-8")
        alert = (
            DIST / "tests/fixtures/certification/alert.html"
        ).read_text(encoding="utf-8")
        self.assertIn('class="moo-fixture-pagination"', accordion)
        self.assertIn('href="alert.html"', accordion)
        self.assertIn('aria-label="Next fixture: Alert"', accordion)
        self.assertIn('href="accordion.html"', alert)
        self.assertIn('aria-label="Previous fixture: Accordion"', alert)

    def test_llms_txt_lists_ready_components_alphabetically(self) -> None:
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        expected = [
            f"- [{item['label']}]({site_build.canonical_url('components/' + item['slug'] + '.html')})"
            for item in sorted(
                (item for item in catalog if item["status"] == "ready"),
                key=lambda item: item["label"].casefold(),
            )
        ]

        lines = (ROOT / "site/public/llms.txt").read_text(encoding="utf-8").splitlines()
        start = lines.index("## Component Catalog")
        end = lines.index("## Utilities And Blocks")
        component_lines = [
            line
            for line in lines[start + 1 : end]
            if line.startswith("- [")
            and "/components/" in line
            and not line.startswith("- [Components]")
        ]

        self.assertEqual(component_lines, expected)

    def test_llms_txt_cdn_example_tracks_documented_package_version(self) -> None:
        package = json.loads(
            (ROOT / "package.json").read_text(encoding="utf-8")
        )
        llms = (ROOT / "site/public/llms.txt").read_text(encoding="utf-8")
        match = re.search(
            r"https://unpkg\.com/@wpmoo/ui@([^/]+)/dist/assets/css/moo-ui\.css",
            llms,
        )

        self.assertIsNotNone(match)
        documented = re.search(
            r"(?:stable package|package release target): `@wpmoo/ui@([^`]+)`", llms
        )
        self.assertIsNotNone(documented)
        self.assertEqual(match.group(1), documented.group(1))
        self.assertEqual(package["version"], site_build.PACKAGE_VERSION)
        if "-dev." in package["version"]:
            self.assertIn(
                f"Unpublished development snapshot: `@wpmoo/ui@{package['version']}`",
                llms,
            )
            self.assertNotEqual(match.group(1), package["version"])
        else:
            self.assertEqual(match.group(1), package["version"])

    def test_icons_render_from_local_lucide_json_source(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(ICONS.is_file())
        self.assertFalse((DIST / "assets/icons/lucide-icons.json").exists())

        icon_data = json.loads(ICONS.read_text(encoding="utf-8"))
        self.assertEqual(icon_data["prefix"], "lucide")
        self.assertIn("arrow-left", icon_data["icons"])
        self.assertIn("audio-lines", icon_data["icons"])

        button_template = (
            ROOT / "src/components/button.html.jinja"
        ).read_text(encoding="utf-8")
        self.assertIn("render_icon(name, position)", button_template)
        self.assertNotIn("lucide_icon(", button_template)
        self.assertNotIn("{% if name ==", button_template)

        for path in (
            ROOT / "src/components/dropdown_menu.html.jinja",
            ROOT / "site/src/includes/example.html.jinja",
        ):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("render_icon(", source)
                self.assertNotIn("lucide_icon(", source)

    def test_icons_need_no_cdn_or_runtime_script(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        for path in DIST.rglob("*.html"):
            page = path.read_text(encoding="utf-8")
            for script_source in re.findall(
                r'<script\b[^>]*\bsrc="([^"]+)"', page
            ):
                self.assertNotRegex(script_source, r"^(?:https?:)?//")
                self.assertNotRegex(script_source, r"(?i)(?:iconify|lucide)")

    def test_component_scss_stays_inside_bootstrap_selector_ownership(self) -> None:
        allowed_prefixes = COMPONENT_SELECTOR_PREFIXES

        for path in sorted((ROOT / "scss/components").glob("*.scss")):
            source = "\n".join(
                line.split("//", 1)[0]
                for line in path.read_text(encoding="utf-8").splitlines()
            )
            component = path.stem.removeprefix("_")
            if component == "alert":
                # The accepted composition changes only unchecked, valid
                # checkbox borders inside an Alert. Other form selectors
                # still have to pass the component ownership gate below.
                source = re.sub(
                    r"""
                    ^[\t ]*\.alert\s+\.form-check:not\(\.form-switch\)\s*>\s*
                    \.form-check-input\[type="checkbox"\]
                    :not\(:checked\):not\(:indeterminate\):not\(\.is-invalid\):not\(:invalid\)
                    (?=\s*\{)
                    """,
                    ".alert",
                    source,
                    flags=re.MULTILINE | re.VERBOSE,
                )
            if component == "toc":
                for selector in re.findall(r"(?m)^([^\n{}]+)\{[ \t]*$", source):
                    self.assertIn("[data-toc]", selector)
            prefixes = allowed_prefixes.get(
                component,
                (component.replace("_", "-"),),
            )

            for class_name in set(re.findall(r"\.([a-z][a-z0-9_-]*)", source)):
                with self.subTest(component=component, selector=class_name):
                    if component == "alert" and class_name == "btn-close":
                        self.assertIn(".alert-dismissible .btn-close", source)
                        self.assertNotIn(
                            ".btn-close",
                            source.replace(".alert-dismissible .btn-close", ""),
                        )
                        continue
                    if component == "dialog" and class_name == "btn-close":
                        self.assertIn(".modal-header:has(> .btn-close)", source)
                        self.assertIn(
                            ".modal-header:has(> .btn-close) > .btn-close",
                            source,
                        )
                        dialog_close_rules = source.replace(
                            ".modal-header:has(> .btn-close) > .btn-close", ""
                        ).replace(
                            ".modal-header:has(> .btn-close)", ""
                        )
                        self.assertNotIn(".btn-close", dialog_close_rules)
                        continue
                    self.assertTrue(
                        any(
                            class_name == prefix
                            or class_name.startswith(f"{prefix}-")
                            or class_name.startswith(f"{prefix}__")
                            for prefix in prefixes
                        ),
                        f".{class_name} belongs to another component or catalog chrome",
                    )

    def test_datepicker_frozen_moo_namespaces_stay_in_selector_allowlist(self) -> None:
        """Lock the approved .moo-* selector exception for Datepicker.

        DECISIONS.md approves .moo-datepicker and .moo-calendar as public
        Datepicker namespaces despite the default "plain namespace" rule, so
        this test keeps them inside the selector-ownership allow-list. Removing
        the exception requires a new decision, not a silent gate edit."""
        prefixes = COMPONENT_SELECTOR_PREFIXES["datepicker"]
        self.assertIn("moo-datepicker", prefixes)
        self.assertIn("moo-calendar", prefixes)

    def test_component_pages_compose_ready_macros_only(self) -> None:
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        ready = {
            item["slug"] for item in catalog if item["status"] == "ready"
        }
        infrastructure = {"example"}
        component_aliases = {"toc": "table-of-contents"}
        component_class = re.compile(
            r"^(?:accordion|alert|badge|breadcrumb|btn|card|dropdown|"
            r"form-check|form-control|form-label|input-group|list-group|"
            r"modal|nav|navbar|offcanvas|page|pagination|placeholder|"
            r"popover|progress|spinner|table|toast)(?:-|$)"
        )
        page_level_classes = {
            "form-label",
            "form-control",
            # Catalog demo surfaces that are not ready component macros: the
            # Card spacing demo's live toggle hook and its scrollable body
            # strip are documented examples, not product components.
            "card-spacing-demo",
            "card-scroll",
            # Button Group's compact select modifier: a layout hint passed
            # to the select macro's extra_class, not raw component markup.
            "btn-group-select",
            # Checkbox's Table example uses Bootstrap's native table classes
            # directly (not a Moo table macro) to embed checkboxes in rows.
            "table-responsive",
            "table",
            "table-sm",
            # Bootstrap's RTL flip for form-check: passed via extra_class to
            # the checkbox macro in RTL examples so the input appears on the
            # right side of the label (matching Bootstrap's RTL CSS behavior).
            "form-check-reverse",
        }

        pages = [
            *sorted((ROOT / "site/src/pages/components").glob("*.jinja")),
            # The components index composes the same ready macros; it gets no
            # exemption.
            ROOT / "site/src/pages/components/index.html.jinja",
        ]
        for path in pages:
            source = path.read_text(encoding="utf-8")

            with self.subTest(page=path.name, contract="interactive markup"):
                # Date Picker's Time Picker example pairs the component with
                # a native time entry; Moo hides the picker indicator while
                # keeping keyboard stepping and browser validation.
                source_no_manual_time_input = re.sub(
                    r'<input\b(?=[^>]*\bid="datepicker-time-picker-time")(?=[^>]*\btype="time")[^>]*>',
                    '',
                    source,
                )
                self.assertNotRegex(
                    source_no_manual_time_input,
                    r"<(?:button|form|input|kbd|select|textarea)\b",
                )

            imports = re.findall(
                r'{%\s*from\s+"components/([^"/]+)\.html\.jinja"\s+import',
                source,
            )
            for imported in imports:
                with self.subTest(page=path.name, imported=imported):
                    self.assertTrue(
                        imported in infrastructure
                        or component_aliases.get(imported, imported.replace("_", "-")) in ready,
                        f"{imported} is not a ready component macro",
                    )

            for class_value in re.findall(r'class="([^"]*)"', source):
                for class_name in class_value.split():
                    with self.subTest(page=path.name, class_name=class_name):
                        if class_name in page_level_classes:
                            continue
                        self.assertIsNone(
                            component_class.match(class_name),
                            f".{class_name} must come from a ready component macro",
                        )

    def test_component_pages_link_to_bootstrap_documentation(self) -> None:
        for path in sorted((ROOT / "site/src/pages/components").glob("*.jinja")):
            # The components index lists every component; it documents no
            # single Bootstrap component itself, so it carries no reference.
            if path.name == "index.html.jinja":
                continue
            source = path.read_text(encoding="utf-8")

            with self.subTest(page=path.name, contract="reference import"):
                self.assertRegex(
                    source,
                    r'{%\s*from\s+"includes/documentation-reference\.html\.jinja"\s+'
                    r'import\s+render_reference\s+with\s+context\s*%}',
                )
            with self.subTest(page=path.name, contract="reference call"):
                self.assertIn("render_reference(", source)

    def test_external_blank_links_use_noopener_noreferrer(self) -> None:
        for source_root in (ROOT / "site/src", ROOT / "src"):
            for path in sorted(source_root.rglob("*.jinja")):
                source = path.read_text(encoding="utf-8")
                for tag in re.findall(r"<a\b[^>]*target=\"_blank\"[^>]*>", source):
                    with self.subTest(path=path.relative_to(ROOT), tag=tag):
                        self.assertIn('rel="', tag)
                        rel = re.search(r'rel="([^"]*)"', tag)
                        self.assertIsNotNone(rel)
                        tokens = set(rel.group(1).split())
                        self.assertIn("noopener", tokens)
                        self.assertIn("noreferrer", tokens)

    def test_ready_component_preview_images_are_present_and_valid(self) -> None:
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        ready_slugs = [
            item["slug"] for item in catalog if item["status"] == "ready"
        ]
        previews_dir = STATIC / "images/components"
        placeholder = STATIC / "images/placeholder.webp"

        self.assertTrue(
            is_valid_webp(placeholder),
            "the shared component preview fallback must be a valid WebP file",
        )

        for slug in ready_slugs:
            with self.subTest(slug=slug):
                png_path = previews_dir / f"{slug}.png"
                webp_path = previews_dir / f"{slug}.webp"
                if not png_path.is_file() and not webp_path.is_file():
                    self.fail(f"{slug} is ready but still uses placeholder.webp")
                if webp_path.is_file():
                    self.assertTrue(
                        is_valid_webp(webp_path),
                        f"{slug}.webp is not a well-formed WebP file",
                    )
                    continue
                width, height, color_type = read_png_ihdr(png_path)
                self.assertEqual((width, height), (1536, 1024), slug)
                self.assertEqual(
                    color_type,
                    PNG_COLOR_TYPE_RGBA,
                    f"{slug}.png is not RGBA (color type {color_type})",
                )

    def test_catalog_builds_the_complete_root_favicon_set(self) -> None:
        svg = (ROOT / "site/public/favicon.svg").read_text(encoding="utf-8")
        self.assertIn('viewBox="0 0 24 24"', svg)
        self.assertIn("prefers-color-scheme: dark", svg)
        self.assertIn('stroke="currentColor"', svg)
        self.assertNotRegex(
            svg,
            r"(?i)<script|javascript:|foreignObject|(?:xlink:)?href=|@import|url\(",
        )

        expected_png_sizes = {
            "apple-touch-icon.png": (180, 180),
            "icon-192.png": (192, 192),
            "icon-512.png": (512, 512),
        }
        for name, expected_size in expected_png_sizes.items():
            with self.subTest(name=name):
                width, height, _ = read_png_ihdr(ROOT / "site/public" / name)
                self.assertEqual((width, height), expected_size)

        ico = (ROOT / "site/public/favicon.ico").read_bytes()
        self.assertEqual(ico[:6], b"\x00\x00\x01\x00\x03\x00")
        self.assertEqual(
            [(ico[6 + index * 16] or 256, ico[7 + index * 16] or 256) for index in range(3)],
            [(16, 16), (32, 32), (48, 48)],
        )

        manifest = json.loads(
            (ROOT / "site/public/site.webmanifest").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["name"], "Moo UI")
        self.assertEqual(manifest["short_name"], "Moo UI")
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(
            [(icon["src"], icon["sizes"], icon["type"]) for icon in manifest["icons"]],
            [
                ("/icon-192.png", "192x192", "image/png"),
                ("/icon-512.png", "512x512", "image/png"),
            ],
        )

        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        root_assets = (
            "favicon.svg",
            "favicon.ico",
            "apple-touch-icon.png",
            "icon-192.png",
            "icon-512.png",
            "site.webmanifest",
        )
        for name in root_assets:
            self.assertTrue((DIST / name).is_file(), name)

        page = self.read_output("introduction/index.html")
        self.assertIn('<link rel="icon" type="image/svg+xml" href="../favicon.svg">', page)
        self.assertIn('<link rel="icon" href="../favicon.ico" sizes="any">', page)
        self.assertIn('<link rel="apple-touch-icon" href="../apple-touch-icon.png">', page)
        self.assertIn('<link rel="manifest" href="../site.webmanifest">', page)
        self.assertNotIn("data-moo-favicon", page)

    def test_components_index_uses_admin_shell_primitives(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        index = self.read_output("components/index.html")

        for contract in (
            'data-moo-shell="catalog"',
            'data-layout="app"',
            'id="catalog-sidebar"',
            'data-sidebar-trigger',
            "moo-catalog__search-trigger",
            "wpmoo-org/ui",
            'aria-label="Catalog navigation"',
            "input-group",
            "dropdown-menu",
            "moo-catalog__toolbar--components",
            "moo-catalog__searchbar",
            "moo-catalog__filter-trigger",
            "moo-catalog__filter-option",
            "data-moo-catalog-filter-multi",
            "data-moo-catalog-filter-clear",
            'data-moo-catalog-section-filter="components"',
            'data-moo-catalog-section-filter="utilities"',
            "scroll-fade-y no-scrollbar",
        ):
            with self.subTest(contract=contract):
                self.assertIn(contract, index)
        self.assertNotIn("moo-catalog__status-select", index)
        self.assertRegex(index, r'class="[^"]*\bbadge\b')
        self.assertRegex(index, r'class="[^"]*\bbtn\b[^"]*\bbtn-outline')

    def test_catalog_search_trigger_opens_command_palette(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        index = self.read_output("index.html")
        preview = self.read_output("assets/js/catalog/command.js")

        # The header search trigger opens a command-palette modal listing the
        # catalog pages; it no longer deep-links to the index filter field.
        self.assertIn("moo-catalog__search-trigger", index)
        self.assertIn('id="catalog-command"', index)
        self.assertIn("data-moo-command-item", index)
        self.assertIn('href="./"', index)
        self.assertIn('href="components/"', index)
        self.assertIn('href="components/button/"', index)
        # Open + filter + keyboard navigation behavior lives in command.js.
        self.assertIn("moo-catalog__search-trigger", preview)
        self.assertIn("catalog-command", preview)

        core_css = self.read_output("assets/css/moo-ui.css")
        self.assertIn(".search-trigger:focus-visible", core_css)

    def test_catalog_search_trigger_uses_shared_core_composition(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        index = self.read_output("index.html")
        self.assertRegex(
            index,
            r'<button class="btn btn-ghost search-trigger moo-catalog__search-trigger"',
        )
        self.assertRegex(
            index,
            r'<button[^>]*search-trigger[^>]*>\s*'
            r'<span class="search-trigger__label">\s*'
            r'<svg[^>]*data-icon="inline-start"',
        )
        self.assertRegex(
            index,
            r'(?s)<span class="search-trigger__label">\s*'
            r'<svg[^>]*data-icon="inline-start".*?</svg>\s*Search\s*</span>',
        )
        self.assertIn(
            '<span class="search-trigger__shortcut">',
            index,
        )

        catalog_scss = read_catalog_styles()
        for selector in (
            ".moo-catalog__search-trigger {",
            ".moo-catalog__search-trigger:hover {",
            ".moo-catalog__search-trigger:focus-visible {",
            ".moo-catalog__search-trigger-lead",
            ".moo-catalog__search-trigger-shortcut",
        ):
            with self.subTest(selector=selector):
                self.assertNotIn(selector, catalog_scss)

        core_css = self.read_output("assets/css/moo-ui.css")
        self.assertIn(".search-trigger", core_css)

    def test_catalog_command_palette_preserves_item_radius_inside_flush_groups(self) -> None:
        catalog_scss = read_catalog_styles()

        flush_item = re.search(
            r"\.moo-catalog__command-list \.list-group-flush > "
            r"\.moo-catalog__command-item\s*\{(?P<body>[^}]*)\}",
            catalog_scss,
        )
        self.assertIsNotNone(flush_item)
        assert flush_item is not None

        self.assertIn(
            "border-radius: var(--bs-border-radius);",
            flush_item.group("body"),
        )

    def test_catalog_search_trigger_uses_quiet_command_chrome(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        core_css = self.read_output("assets/css/moo-ui.css")
        self.assertIn(".search-trigger {", core_css)
        trigger = core_css.split(".search-trigger {", 1)[1].split(
            "}",
            1,
        )[0]
        hover = core_css.split(".search-trigger:hover {", 1)[1].split(
            "}",
            1,
        )[0]
        focus = core_css.split(".search-trigger:focus-visible {", 1)[
            1
        ].split(
            "}",
            1,
        )[0]

        self.assertIn("border: var(--bs-border-width) solid transparent;", trigger)
        self.assertIn(
            "background: color-mix(in srgb, var(--bs-secondary-bg) 55%, var(--bs-body-bg));",
            trigger,
        )
        for state in (hover, focus):
            with self.subTest(state=state):
                self.assertIn("color: var(--bs-secondary-color);", state)
                self.assertIn("border-color: transparent;", state)
                self.assertIn(
                    "background: color-mix(in srgb, var(--bs-secondary-bg) 78%, var(--bs-body-bg));",
                    state,
                )

    def test_catalog_header_controls_share_height_token(self) -> None:
        catalog_scss = read_catalog_styles()
        shell = catalog_scss.split(".moo-catalog {", 1)[1].split("}", 1)[0]
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        core_css = self.read_output("assets/css/moo-ui.css")
        self.assertIn(".search-trigger {", core_css)
        search_trigger = core_css.split(".search-trigger {", 1)[1].split(
            "}",
            1,
        )[0]
        sidebar_toggle_match = re.search(
            r"(?m)^(?:\.moo-catalog\s+)?\.moo-catalog__sidebar-toggle\s*\{(?P<body>[^}]*)\}",
            catalog_scss,
        )
        self.assertIsNotNone(sidebar_toggle_match)
        assert sidebar_toggle_match is not None
        sidebar_toggle = sidebar_toggle_match.group("body")
        github_link = catalog_scss.split(".moo-catalog__github-link {", 1)[1].split(
            "}",
            1,
        )[0]

        self.assertIn("--moo-catalog-control-height: 2rem;", shell)
        self.assertIn("height: 2rem;", search_trigger)
        self.assertIn("width: var(--moo-catalog-control-height);", sidebar_toggle)
        self.assertIn("height: var(--moo-catalog-control-height);", sidebar_toggle)
        self.assertIn("min-height: var(--moo-catalog-control-height);", github_link)

    def test_catalog_header_surface_follows_body_background_token(self) -> None:
        catalog_scss = read_catalog_styles()
        shell = catalog_scss.split(".moo-catalog {", 1)[1].split("}", 1)[0]
        header_match = re.search(
            r"(?m)^\.moo-catalog > \.wrapper\[data-layout=\"app\"\] > \[data-slot=\"page\"\] > header\s*\{(?P<body>[^}]*)\}",
            catalog_scss,
        )
        self.assertIsNotNone(header_match)
        header = header_match.group("body")

        self.assertIn("--moo-catalog-header-bg-mix: 94%;", shell)
        self.assertIn(
            "background: color-mix(in srgb, var(--bs-body-bg) var(--moo-catalog-header-bg-mix), transparent);",
            header,
        )
        self.assertNotIn("--bs-body-bg-rgb", header)

    def test_theme_toggle_persists_across_page_navigation(self) -> None:
        base = (ROOT / "site/src/layouts/base.html.jinja").read_text(encoding="utf-8")

        self.assertIn('<html lang="en" dir="ltr">', base)
        self.assertNotIn('data-bs-theme="light"', base.split("<head>", 1)[0])
        self.assertIn("<body>", base)
        self.assertRegex(
            base,
            r'<div\s+class="moo-ui"\s+data-bs-theme="\{\{ resolved_theme \}\}"\s+data-moo-document-owner="true"\s*>',
        )
        self.assertIn(
            '<script src="{{ root_path }}assets/js/state.js?v={{ asset_version }}"></script>',
            base,
        )
        owner_script = base.index('<script src="{{ root_path }}assets/js/state.js?')
        self.assertLess(
            base.index('data-bs-theme="{{ resolved_theme }}"'),
            owner_script,
        )
        self.assertLess(
            owner_script,
            base.index('href="#main-content"'),
        )
        self.assertNotIn("body.dataset.bsTheme", base)
        self.assertNotIn("document.documentElement.dataset.bsTheme", base)
        self.assertNotIn("document.documentElement.dataset[datasetKey]", base)
        self.assertNotIn("themeBuilderFirstPaint", base)

    def test_base_layout_loads_the_same_state_asset_at_each_route_depth(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        for path in ("index.html", "introduction/index.html", "components/alert/index.html"):
            with self.subTest(path=path):
                page = self.read_output(path)
                owner_match = re.search(
                    r'data-moo-document-owner="true"\s*>\s*<script src="([^"]+)"></script>',
                    page,
                )
                self.assertIsNotNone(owner_match)
                assert owner_match is not None
                url = owner_match.group(1)
                self.assertIn(f'<link rel="preload" href="{url}" as="script">', page)
                self.assertEqual(
                    (SITE_DIST / path).parent.joinpath(url.split("?", 1)[0]).resolve(),
                    (SITE_DIST / "assets/js/state.js").resolve(),
                )
                self.assertLess(owner_match.end(), page.index("Skip to component content"))

    def test_catalog_uses_cacheable_first_paint_token_sheet(self) -> None:
        base = (ROOT / "site/src/layouts/base.html.jinja").read_text(encoding="utf-8")
        catalog = (ROOT / "site/src/layouts/catalog.html.jinja").read_text(encoding="utf-8")
        include = (ROOT / "site/src/includes/catalog-theme-state.html.jinja").read_text(
            encoding="utf-8"
        )
        theme_state = (ROOT / "site/src/js/catalog-theme-state.js.jinja").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("<style data-moo-catalog-state", base)
        self.assertNotIn("<style data-moo-catalog-state", catalog)
        self.assertNotIn("moo-ui-state.css", base)
        self.assertNotIn("moo-ui-state.css", catalog)
        self.assertIn("catalog-state.css", base)
        self.assertIn("catalog-theme-state.html.jinja", catalog)
        self.assertIn('src="{{ root_path }}assets/js/catalog-theme-state.js?v={{ asset_version }}"', include)
        self.assertIn("document.currentScript?.parentElement", theme_state)
        self.assertNotIn("document.documentElement", theme_state)
        self.assertNotIn("document.body", theme_state)
        self.assertNotIn("createElement(\"style\")", theme_state)

        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_output("introduction/index.html")
        stylesheet_marker = '<link rel="stylesheet" href="../assets/css/moo-ui.min.css?v='
        catalog_marker = '<link rel="stylesheet" href="../assets/css/catalog.min.css?v='
        state_marker = '<link rel="stylesheet" href="../assets/css/catalog-state.css?v='
        self.assertIn(stylesheet_marker, page)
        self.assertNotIn("moo-ui-state.css", page)
        self.assertIn(state_marker, page)
        self.assertLess(page.index(stylesheet_marker), page.index(catalog_marker))
        self.assertLess(page.index(catalog_marker), page.index(state_marker))
        self.assertTrue((DIST / "assets/css/catalog-state.css").is_file())

        full_build = self.read_output("assets/css/moo-ui.css")
        self.assertIn(".moo-ui[data-bs-theme] {", full_build)
        self.assertIn('.moo-ui[data-bs-theme="dark"] {', full_build)
        self.assertIn(
            "body > .moo-ui[data-bs-theme]:not([data-moo-overlay-host]) {",
            full_build,
        )
        self.assertNotIn("body[data-bs-theme]", full_build)
        self.assertNotIn(":where(html, body)[data-bs-theme]", full_build)
        self.assertNotIn("moo-catalog__", full_build)
        self.assertIn(
            '@scope (.moo-ui) to (:where(.moo-ui[data-bs-theme="light"], .moo-ui[data-bs-theme="dark"])) {',
            full_build,
        )
        self.assertIn(":scope[data-bs-theme=\"dark\"] .card {", full_build)

    def test_base_defers_theme_builder_runtime_to_the_owner(self) -> None:
        base = (ROOT / "site/src/layouts/base.html.jinja").read_text(encoding="utf-8")

        style_marker = '<style id="moo-theme-builder-tokens"'
        self.assertNotIn(style_marker, base)
        self.assertNotIn("themeBuilderFirstPaint", base)
        self.assertNotIn("document.documentElement.style.setProperty", base)

    def test_theme_toggle_icon_slot_centers_svg_inside_round_button(self) -> None:
        catalog_scss = read_catalog_styles()
        slot = catalog_scss.split(
            ".moo-catalog .moo-catalog__theme-toggle [data-moo-theme-icon] {",
            1,
        )[1].split("}", 1)[0]
        svg = catalog_scss.split(".moo-catalog .moo-catalog__theme-toggle svg {", 1)[1].split(
            "}",
            1,
        )[0]

        for contract in ("display: none;", "width: 1rem;", "height: 1rem;"):
            with self.subTest(contract=contract):
                self.assertIn(contract, slot)
        self.assertNotIn("body[data-bs-theme]", catalog_scss)
        self.assertIn(
            '@scope (.moo-ui[data-bs-theme="light"]) to (:where(.moo-ui[data-bs-theme="light"], .moo-ui[data-bs-theme="dark"])) {',
            catalog_scss,
        )
        self.assertIn(
            ':scope .moo-catalog .moo-catalog__theme-toggle [data-moo-theme-icon="light"]',
            catalog_scss,
        )
        self.assertIn(
            '@scope (.moo-ui[data-bs-theme="dark"]) to (:where(.moo-ui[data-bs-theme="light"], .moo-ui[data-bs-theme="dark"])) {',
            catalog_scss,
        )
        self.assertIn(
            ':scope .moo-catalog .moo-catalog__theme-toggle [data-moo-theme-icon="dark"]',
            catalog_scss,
        )
        self.assertIn("display: inline-flex;", catalog_scss)
        self.assertIn("display: block;", svg)

        navbar = (ROOT / "site/src/shell/navbar.html.jinja").read_text(
            encoding="utf-8",
        )
        dark_icon = navbar.split('data-moo-theme-icon="dark"', 1)[1].split(
            "</span>",
            1,
        )[0]
        self.assertNotIn("d-none", dark_icon)

    def test_catalog_sidebar_persisted_state_handoff_runs_after_markup(self) -> None:
        base = (ROOT / "site/src/layouts/base.html.jinja").read_text(encoding="utf-8")
        catalog_state = (ROOT / "site/static/js/catalog-state.js").read_text(
            encoding="utf-8",
        )
        owner_state = (ROOT / "src/js/state.js").read_text(encoding="utf-8")

        handoff = 'document.documentElement.dataset.sidebarCatalogState'
        self.assertNotIn('window.localStorage.getItem("moo-sidebar:catalog-shell")', base)
        self.assertNotIn(handoff, base)
        self.assertNotIn('window.localStorage.getItem("moo-sidebar:catalog-shell")', catalog_state)
        self.assertIn('`moo-sidebar:${key}`', owner_state)
        self.assertIn('owner.dataset.sidebarStateReady = ""', owner_state)

    def test_built_catalog_state_script_runs_after_catalog_markup(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

        page = self.read_output("introduction.html")
        head = page.split("</head>", 1)[0]
        handoff = "dataset.sidebarCatalogState"
        self.assertNotIn(handoff, head)
        self.assertNotIn('moo-sidebar:catalog-shell', head)
        self.assertLess(page.index("</html>"), len(page))
        wrapper_index = page.index('data-sidebar-key="catalog-shell"')
        settings_index = page.index('id="catalog-settings"')
        state_index = page.index('assets/js/catalog-state.js?')
        bootstrap_index = page.index('assets/js/bootstrap.bundle.min.js?')
        catalog_module_index = page.index('assets/js/catalog/index.js?')
        self.assertLess(wrapper_index, state_index)
        self.assertLess(settings_index, state_index)
        self.assertLess(state_index, bootstrap_index)
        self.assertLess(state_index, catalog_module_index)
        self.assertNotIn("shell.dataset.sidebarState = state", page)
        self.assertIn(
            '<script src="../assets/js/catalog-state.js?',
            page,
        )

    def test_catalog_state_script_is_not_inlined_in_catalog_markup(self) -> None:
        catalog = (ROOT / "site/src/layouts/catalog.html.jinja").read_text(
            encoding="utf-8",
        )
        self.assertIn(
            '<script src="{{ root_path }}assets/js/catalog-state.js?v={{ asset_version }}"></script>',
            catalog,
        )
        self.assertNotIn("dataset.sidebarCatalogState", catalog)
        self.assertNotIn("window.localStorage", catalog)

    def test_catalog_light_sidebar_base_color_reaches_shell_surface(self) -> None:
        catalog_scss = read_catalog_styles()
        wrapper = catalog_scss.split(
            '.moo-catalog > .wrapper[data-layout="app"] {',
            1,
        )[1].split("}", 1)[0]
        light_scope = (
            '@scope (.moo-ui[data-bs-theme="light"]) '
            'to (:where(.moo-ui[data-bs-theme="light"], .moo-ui[data-bs-theme="dark"])) {'
        )
        sidebar_scope_start = catalog_scss.rindex(light_scope)

        def scoped_rule(selector: str) -> str:
            match = re.search(
                rf"{re.escape(selector)}\s*\{{(?P<body>[^}}]*)\}}",
                catalog_scss[sidebar_scope_start:],
            )
            self.assertIsNotNone(match, selector)
            assert match is not None
            return match.group("body")

        light_wrapper = scoped_rule(
            ':scope .moo-catalog > .wrapper[data-layout="app"]'
        )
        light_inner = scoped_rule(
            ':scope .moo-catalog > .wrapper[data-layout="app"] .sidebar-inner'
        )
        light_inset = scoped_rule(
            ':scope .moo-catalog > .wrapper[data-layout="app"]:has(.sidebar[data-variant="inset"])'
        )

        self.assertIn("--moo-catalog-sidebar-bg: var(--moo-sidebar);", wrapper)
        self.assertNotIn("body:not([data-bs-theme=\"dark\"])", catalog_scss)
        self.assertGreater(catalog_scss.index(light_scope), 0)
        self.assertIn(
            "--moo-catalog-sidebar-bg: color-mix(in srgb, var(--moo-sidebar) 70%, var(--bs-secondary-bg));",
            light_wrapper,
        )
        self.assertIn("background: var(--moo-catalog-sidebar-bg);", light_inner)
        self.assertIn("background: var(--moo-catalog-sidebar-bg);", light_inset)

    def test_doc_body_copy_uses_the_catalog_font_size_token(self) -> None:
        catalog_scss = read_catalog_styles()

        self.assertIn("--moo-doc-body-font-size: 0.9375rem;", catalog_scss)
        self.assertIn(
            "font-size: var(--moo-doc-body-font-size);",
            catalog_scss,
        )

    def test_header_carries_no_primary_navigation_links(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        index = self.read_output("index.html")
        header_start = index.index("<header")
        header_end = index.index("</header>", header_start)
        header = index[header_start:header_end]

        self.assertRegex(
            header,
            r'<header>\s*<div class="container-fluid">\s*'
            r'<nav class="navbar moo-catalog__navbar',
        )

        for href in (
            'href="introduction/"',
            'href="components/"',
            'href="blocks/"',
            'href="examples/"',
        ):
            self.assertNotIn(
                href,
                header,
                "header should be minimal chrome; primary navigation lives in the sidebar",
            )

    def test_sidebar_navigation_groups_examples_with_catalog_before_components(
        self,
    ) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        index = self.read_output("index.html")
        sidebar_start = index.index('id="catalog-sidebar"')
        sidebar_end = index.index("</aside>", sidebar_start)
        sidebar = index[sidebar_start:sidebar_end]

        home_index = sidebar.index('href="./"')
        docs_index = sidebar.index('href="introduction/"')
        installation_index = sidebar.index('href="installation/"')
        layout_index = sidebar.index('href="layout/"')
        catalog_index = sidebar.index(">Catalog<")
        resources_index = sidebar.index(">Resources<")
        examples_index = sidebar.index('href="examples/"')
        components_index = sidebar.index('data-bs-target="#shell-components-menu"')
        blocks_index = sidebar.index('href="blocks/"')
        charts_index = sidebar.index('href="charts/"')
        utilities_index = sidebar.index('href="utils/scroll-fade/"')

        self.assertLess(home_index, docs_index)
        self.assertLess(docs_index, installation_index)
        self.assertLess(installation_index, layout_index)
        self.assertLess(layout_index, catalog_index)
        self.assertLess(catalog_index, examples_index)
        self.assertLess(examples_index, components_index)
        self.assertLess(blocks_index, charts_index)
        self.assertLess(charts_index, utilities_index)
        self.assertLess(utilities_index, resources_index)
        self.assertIn(">Introduction<", sidebar)
        self.assertIn(">Getting Started<", sidebar)
        self.assertIn(">Catalog<", sidebar)
        self.assertNotIn('sidebar-group-label" data-slot="sidebar-group-label">Layout<', sidebar)
        self.assertIn(">Resources<", sidebar)
        getting_started_group = sidebar[:catalog_index]
        catalog_group = sidebar[catalog_index:resources_index]
        resource_group = sidebar[resources_index:]
        self.assertIn('href="layout/"', getting_started_group)
        self.assertEqual(getting_started_group.count('href="layout/"'), 1)
        self.assertNotIn('href="layout/"', catalog_group)
        self.assertNotIn('href="layouts/"', resource_group)

    def test_catalog_examples_keep_bootstrap_native_layout_classes(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        examples_index = self.read_output("examples/index.html")
        sign_in = self.read_output("examples/auth/sign-in/index.html")
        profile = self.read_output("examples/settings/profile/index.html")

        self.assertIn("d-grid gap-4", examples_index)
        self.assertIn('class="d-flex align-items-center justify-content-between"', sign_in)
        self.assertIn("d-grid gap-4", sign_in)
        self.assertIn("d-grid gap-4", profile)
        self.assertNotIn("bootstrap-grid", examples_index)
        self.assertNotIn("moo-grid", examples_index)

    def test_home_page_introduces_the_product_and_links_to_components(
        self,
    ) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        home = self.read_output("index.html")

        self.assertIn('data-moo-shell="catalog"', home)
        self.assertIn("Moo UI", home)
        self.assertIn(
            "Bootstrap markup. shadcn feel.",
            home,
        )
        self.assertIn(
            "A product interface layer for teams that already trust Bootstrap.",
            home,
        )
        self.assertIn(
            "Moo UI keeps Bootstrap as the public contract",
            home,
        )
        self.assertIn(
            "moo-home-showcase__image",
            home,
        )
        hero_image_match = re.search(
            r'<img\b[^>]*class="[^"]*\bmoo-home-showcase__image\b[^"]*"[^>]*>',
            home,
        )
        self.assertIsNotNone(hero_image_match)
        hero_image = hero_image_match.group(0)
        self.assertIn(
            'srcset="assets/images/readme-hero-640.webp 640w, '
            'assets/images/readme-hero-960.webp 960w, '
            'assets/images/readme-hero.webp 1536w"',
            hero_image,
        )
        self.assertIn('sizes="(min-width: 992px) 612px, 100vw"', hero_image)
        self.assertIn('fetchpriority="high"', hero_image)
        self.assertIn('decoding="async"', hero_image)
        self.assertIn('width="1536"', hero_image)
        self.assertIn('height="1024"', hero_image)
        self.assertIn(
            "moo-home-proof-card",
            home,
        )
        for row_number in ("1", "2"):
            self.assertRegex(
                home,
                rf'class="(?=[^"]*\bmoo-home-component-row\b)'
                rf'(?=[^"]*\bmoo-home-component-row--{row_number}\b)'
                r'(?=[^"]*\bposition-relative\b)'
                r'(?=[^"]*\boverflow-hidden\b)[^"]*"',
            )
        self.assertRegex(
            home,
            r'<section\b[^>]*class="(?=[^"]*\bmoo-home-hero\b)'
            r'(?=[^"]*\bd-grid\b)(?=[^"]*\bflex-shrink-0\b)'
            r'(?=[^"]*\balign-items-center\b)[^"]*"',
        )
        self.assertRegex(
            home,
            r'<main id="main-content"[^>]*>\s*'
            r'<div class="container-xl" data-page-container>\s*'
            r'<div class="row gx-0">\s*'
            r'<div class="col px-md-5">',
        )
        self.assertNotIn("moo-catalog__content", home)
        self.assertIn('href="installation/"', home)
        self.assertIn('href="components/"', home)
        self.assertIn('href="components/button/"', home)
        self.assertNotIn(
            "Moo UI — Bootstrap components with a focused visual language.",
            home,
        )
        self.assertRegex(home, r'class="[^"]*\bbtn\b[^"]*\bbtn-outline')

    def test_home_component_previews_defer_offscreen_images_with_stable_dimensions(
        self,
    ) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        home = self.read_output("index.html")
        component_section = home[home.index('id="home-components"') :]
        preview_tags = re.findall(r"<img\b[^>]*>", component_section)
        previews = [
            tag
            for tag in preview_tags
            if re.search(
                r'\bclass="[^\"]*\bmoo-catalog__showcase-image\b[^\"]*"',
                tag,
            )
        ]

        self.assertEqual(len(previews), 32)
        for attributes in previews:
            with self.subTest(attributes=attributes):
                self.assertIn('width="768"', attributes)
                self.assertIn('height="512"', attributes)
                self.assertIn('loading="lazy"', attributes)
                self.assertIn('decoding="async"', attributes)

    def test_home_showcase_cards_do_not_name_generic_divs(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        home = self.read_output("index.html")
        component_section = home[home.index('id="home-components"') :]
        cards = re.findall(
            r'<div\b[^>]*class="[^"]*\bmoo-home-component-card\b[^"]*"[^>]*>',
            component_section,
        )

        self.assertTrue(cards)
        for card in cards:
            with self.subTest(card=card):
                self.assertNotIn("aria-label=", card)

    def test_sections_navigation_precedes_component_catalog(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        components = self.read_output("components/index.html")

        # The catalog sidebar is one ordered menu (no labelled groups):
        # the doc-section entries, starting with Introduction, precede
        # the Components disclosure.
        sidebar = components[components.index('id="catalog-sidebar"'):]
        sidebar_links = LinkParser()
        sidebar_links.feed(sidebar)
        all_components_link = next(
            (
                link
                for link in sidebar_links.links
                if link.get("href") == "../components/"
            ),
            None,
        )
        self.assertIsNotNone(all_components_link)
        self.assertIn("active", (all_components_link.get("class") or "").split())
        self.assertEqual(all_components_link.get("aria-current"), "page")
        sections_index = sidebar.index(">Introduction<")
        components_index = sidebar.index('data-bs-target="#shell-components-menu"')
        self.assertLess(sections_index, components_index)

        for label, href in (
            ("Introduction", "../introduction/"),
            ("Installation", "../installation/"),
            ("Support &amp; Evidence", "../support/"),
            ("Contributing", "../contributing/"),
            ("Components", "../components/"),
            ("Blocks", "../blocks/"),
            ("AI Usage", "../skills/"),
            ("Changelog", "../changelog/"),
        ):
            with self.subTest(label=label):
                self.assertIn(f'href="{href}"', components)
                self.assertIn(f">{label}</", components)

    def test_introduction_page_states_moo_ui_positioning(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        introduction = self.read_output("introduction.html")

        for copy in (
            "Keep your Bootstrap 5.3 HTML and behavior. Change the visual language.",
            "Bootstrap markup. shadcn feel.",
            "Why Moo UI Exists",
            "Bootstrap is the contract",
            "shadcn is the feeling",
            "Server-rendered UI stays first-class",
            "The Goal",
            "while building a shared library of",
            "Bootstrap-native markup",
        ):
            with self.subTest(copy=copy):
                self.assertIn(copy, introduction)
        self.assertIn('<ol class="moo-doc-principles">', introduction)
        self.assertIn('class="moo-doc-principles__number" aria-hidden="true">1</span>', introduction)
        self.assertNotIn("moo-doc-card-icon", introduction)
        self.assertIn('href="../installation/"', introduction)
        self.assertIn('href="../components/"', introduction)

    def test_primary_pages_share_the_page_header_macro_surface(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)

        for path in (
            "introduction.html",
            "installation.html",
            "skills.html",
            "changelog.html",
            "components/index.html",
            "blocks/index.html",
        ):
            with self.subTest(path=path):
                page = self.read_output(path)
                header_start = page.index('<header class="moo-component-header')
                header_end = page.index("</header>", header_start)
                header = page[header_start:header_end]

                self.assertIn("<h1", header)
                self.assertNotIn("moo-doc-hero", page)
                self.assertNotIn("moo-catalog__intro", page)

        home = self.read_output("index.html")
        self.assertRegex(
            home,
            r'<section\b[^>]*class="(?=[^"]*\bmoo-home-hero\b)'
            r'(?=[^"]*\bd-grid\b)(?=[^"]*\bflex-shrink-0\b)'
            r'(?=[^"]*\balign-items-center\b)[^"]*"',
        )
        self.assertIn('<h1 class="moo-home-hero__title" id="home">Moo UI</h1>', home)
        self.assertNotIn("moo-doc-hero", home)
        self.assertNotIn("moo-catalog__intro", home)

        introduction = self.read_output("introduction.html")
        self.assertIn("moo-component-header__actions", introduction)

    def test_catalog_pages_share_the_native_xl_container_contract(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)

        for path in (
            "index.html",
            "introduction.html",
            "installation.html",
            "support.html",
            "components/index.html",
            "components/accordion.html",
            "blocks/index.html",
            "examples/index.html",
        ):
            with self.subTest(path=path):
                page = self.read_output(path)
                self.assertRegex(
                    page,
                    r'<main id="main-content"[^>]*>\s*'
                    r'<div class="container-xl" data-page-container>\s*'
                    r'<div class="row gx-0">\s*'
                    r'<div class="col px-md-5">',
                )

    def test_section_pages_render_page_actions_and_pagination(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)

        introduction = self.read_output("introduction.html")
        self.assert_page_actions_region(introduction)
        self.assertIn("data-moo-copy-page", introduction)
        self.assertIn("Copy Link", introduction)
        self.assertIn("Open in ChatGPT", introduction)
        self.assertIn("Open in Claude", introduction)
        self.assertIn("Open in v0", introduction)
        self.assertNotIn("Copy page link", introduction)
        self.assertIn('class="moo-doc-page-actions__nav"', introduction)
        self.assertIn('class="moo-doc-pagination" aria-label="Docs pagination"', introduction)
        self.assertIn('aria-label="Previous page: Home"', introduction)
        self.assertIn('href="../installation/"', introduction)
        self.assertNotIn('aria-label="Previous page: Changelog"', introduction)

        installation = self.read_output("installation.html")
        self.assertIn('aria-label="Previous page: Introduction"', installation)
        self.assertIn('aria-label="Next page: Layout"', installation)
        self.assertIn('href="../layout/"', installation)

        layout = self.read_output("layout/index.html")
        self.assertIn('aria-label="Previous page: Installation"', layout)
        self.assertIn('aria-label="Next page: Examples"', layout)
        self.assertIn('href="../installation/"', layout)
        self.assertIn('href="../examples/"', layout)

        examples = self.read_output("examples/index.html")
        examples_header_start = examples.index('<header class="moo-component-header')
        examples_header = examples[
            examples_header_start : examples.index("</header>", examples_header_start)
        ]
        self.assert_page_actions_region(examples_header)
        self.assertIn('aria-label="Next page: All Components"', examples_header)
        self.assertIn('href="../components/"', examples_header)
        examples_pagination_match = re.search(
            r'<nav class="moo-doc-pagination" aria-label="Docs pagination">'
            r'(?P<body>.*?)</nav>',
            examples,
            re.S,
        )
        self.assertIsNotNone(examples_pagination_match)
        examples_pagination = examples_pagination_match.group("body")
        self.assertIn('href="../layout/"', examples_pagination)
        self.assertIn("Layout", examples_pagination)
        self.assertIn('href="../components/"', examples_pagination)
        self.assertIn("All Components", examples_pagination)
        self.assertNotIn('href="../examples/dashboard/users/"', examples_pagination)
        self.assertNotIn('href="../examples/settings/account/"', examples_pagination)

        # Individual Examples pages (Tasks, Settings/*, Auth/*) deliberately
        # carry no Prev/Next pagination -- that's docs-site navigation, and
        # these pages are meant to read as real, standalone app screens
        # rather than paginated documentation. Only the Examples index
        # (asserted above) keeps it, matching every other section index.
        tasks = self.read_output("examples/dashboard/tasks.html")
        self.assertNotIn("moo-doc-pagination", tasks)

        users = self.read_output("examples/dashboard/users.html")
        self.assertNotIn("moo-doc-pagination", users)

        profile = self.read_output("examples/settings/profile.html")
        self.assertNotIn("moo-doc-pagination", profile)

        components = self.read_output("components/index.html")
        components_header_start = components.index('<header class="moo-component-header')
        components_header = components[
            components_header_start : components.index("</header>", components_header_start)
        ]
        self.assertIn('aria-label="Previous page: Examples"', components_header)
        self.assertIn('href="../examples/"', components_header)
        self.assertIn('aria-label="Next page: Accordion"', components_header)
        self.assertNotIn('aria-label="Previous page: Users"', components_header)
        components_pagination_match = re.search(
            r'<nav class="moo-doc-pagination" aria-label="Docs pagination">'
            r'(?P<body>.*?)</nav>',
            components,
            re.S,
        )
        self.assertIsNotNone(components_pagination_match)
        components_pagination = components_pagination_match.group("body")
        self.assertIn('href="../examples/"', components_pagination)
        self.assertIn("Examples", components_pagination)
        self.assertIn('href="../components/accordion/"', components_pagination)
        self.assertIn("Accordion", components_pagination)
        self.assertNotIn("Users", components_pagination)
        self.assertIn('class="moo-doc-pagination" aria-label="Docs pagination"', components)

        blocks = self.read_output("blocks/index.html")
        self.assertIn('aria-label="Previous page: Typography"', blocks)
        self.assertIn('aria-label="Next page: Accordion Panels"', blocks)
        self.assertIn('class="moo-doc-pagination" aria-label="Docs pagination"', blocks)

        component = self.read_output("components/switch.html")
        component_header_start = component.index('<header class="moo-component-header')
        component_header = component[
            component_header_start : component.index("</header>", component_header_start)
        ]
        self.assert_page_actions_region(component_header)
        self.assert_page_actions_region(component)
        self.assertIn('aria-label="Previous page: Spinner"', component)
        self.assertIn('aria-label="Next page: Table"', component)
        self.assertIn('class="moo-doc-pagination" aria-label="Docs pagination"', component)

        utility = self.read_output("utils/scroll-fade.html")
        utility_header_start = utility.index('<header class="moo-component-header')
        utility_header = utility[
            utility_header_start : utility.index("</header>", utility_header_start)
        ]
        self.assert_page_actions_region(utility_header)
        self.assert_page_actions_region(utility)
        self.assertIn('aria-label="Previous page: Overlay Scrollbar"', utility)
        self.assertIn('aria-label="Next page: Support &amp; Evidence"', utility)

        block = self.read_output("blocks/sidebar-floating.html")
        block_header_start = block.index('<header class="moo-component-header')
        block_header = block[
            block_header_start : block.index("</header>", block_header_start)
        ]
        self.assert_page_actions_region(block_header)
        self.assert_page_actions_region(block)
        self.assertIn('aria-label="Previous page: Image Gallery"', block)
        self.assertIn('aria-label="Next page: Sidebar (Inset)"', block)

        consent_block = self.read_output("blocks/consent.html")
        self.assertIn('aria-label="Previous page: Accordion Panels"', consent_block)
        self.assertIn('aria-label="Next page: Image Gallery"', consent_block)

        gallery_block = self.read_output("blocks/image-gallery.html")
        self.assertIn('aria-label="Previous page: Consent"', gallery_block)
        self.assertIn('aria-label="Next page: Sidebar (Floating)"', gallery_block)

        inset_block = self.read_output("blocks/sidebar-inset.html")
        self.assertIn('aria-label="Next page: Site Header"', inset_block)

        site_header_block = self.read_output("blocks/site-header.html")
        self.assertIn('aria-label="Previous page: Sidebar (Inset)"', site_header_block)
        self.assertIn('aria-label="Next page: Video Dialog"', site_header_block)

        last_block = self.read_output("blocks/video-dialog.html")
        self.assertIn('aria-label="Previous page: Site Header"', last_block)
        self.assertIn('aria-label="Next page: Charts"', last_block)

        charts = self.read_output("charts.html")
        self.assertIn('aria-label="Previous page: Video Dialog"', charts)
        self.assertIn('aria-label="Next page: Utilities"', charts)

        utilities = self.read_output("utils/index.html")
        self.assertIn('aria-label="Previous page: Charts"', utilities)
        self.assertIn('aria-label="Next page: Border"', utilities)

        border = self.read_output("utils/border.html")
        self.assertIn('aria-label="Previous page: Utilities"', border)
        self.assertIn('aria-label="Next page: Overlay Scrollbar"', border)

        support = self.read_output("support.html")
        self.assertIn('aria-label="Previous page: Scroll Fade"', support)
        overlay = self.read_output("utils/overlay-scrollbar.html")
        overlay_pagination = re.search(
            r'<nav class="moo-doc-pagination" aria-label="Docs pagination">(?P<body>.*?)</nav>',
            overlay,
            re.S,
        )
        self.assertIsNotNone(overlay_pagination)
        self.assertIn('href="../../utils/border/"', overlay_pagination.group("body"))
        self.assertIn('href="../../utils/scroll-fade/"', overlay_pagination.group("body"))
        self.assertIn('aria-label="Next page: Contributing"', support)
        self.assertIn('href="../contributing/"', support)

        contributing = self.read_output("contributing.html")
        self.assertIn('aria-label="Previous page: Support &amp; Evidence"', contributing)
        self.assertIn('aria-label="Next page: AI Usage"', contributing)

        skills = self.read_output("skills.html")
        self.assertIn('aria-label="Previous page: Contributing"', skills)
        self.assertIn('aria-label="Next page: Changelog"', skills)

        code_preview = self.read_output("assets/js/catalog/code-preview.js")
        catalog_filter = self.read_output("assets/js/catalog/catalog-filter.js")
        self.assertIn("[data-moo-copy-page]", code_preview)
        self.assertIn("navigator.clipboard.writeText(value)", code_preview)
        self.assertIn("[data-moo-catalog-section-filter]", catalog_filter)
        self.assertIn("selectedSection", catalog_filter)

    def test_settings_profile_email_description_is_wired_to_the_input(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        profile = self.read_output("examples/settings/profile.html")
        # Match the input tag by id, then check each attribute independently
        # rather than one literal substring -- the assertion shouldn't break
        # if input()'s own attribute-rendering order ever changes.
        input_match = re.search(r'<input\b[^>]*\bid="settings-email"[^>]*>', profile)
        self.assertIsNotNone(input_match, "settings-email input not found in output")
        email_input = input_match.group(0)
        for attribute in (
            'type="email"',
            'value="jane@example.com"',
            'aria-describedby="settings-email-description"',
        ):
            self.assertIn(attribute, email_input)
        self.assertIn(
            'id="settings-email-description">Used for sign-in and notifications.',
            profile,
        )

    def test_examples_catalog_pages_use_shell_footer_for_demo_meta(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        # New CodePen exports follow the stable latest tag for both CSS and
        # inline Moo module imports, independently of installation-doc pins.
        codepen_version = "latest"
        registry = {
            component["slug"]: component
            for component in json.loads(
                (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
            )
        }
        expected_footer_components = {
            "examples/dashboard/tasks.html": [
                "sidebar",
                "datatable",
                "sheet",
                "alert-dialog",
                "dropdown-menu",
                "badge",
                "button",
            ],
            "examples/dashboard/users.html": [
                "datatable",
                "avatar",
                "sheet",
                "alert-dialog",
                "dropdown-menu",
                "badge",
                "button",
            ],
            "examples/settings/profile.html": ["form", "field", "input", "textarea"],
            "examples/settings/account.html": ["form", "field", "select"],
            "examples/settings/appearance.html": ["form", "field", "switch"],
            "examples/marketing/pricing.html": ["card", "badge", "button"],
            "examples/marketing/faq.html": ["accordion"],
        }
        components_index_source = (
            ROOT / "site/src/pages/components/index.html.jinja"
        ).read_text(encoding="utf-8")
        self.assertNotIn("component_descriptions", components_index_source)
        examples_styles_source = (ROOT / "site/scss/catalog/_examples.scss").read_text(
            encoding="utf-8"
        )
        self.assertIn(".moo-examples-page .datatable", examples_styles_source)
        self.assertIn(
            "--moo-datatable-bulk-actions-bottom: calc(var(--moo-examples-footer-height) + 1rem);",
            examples_styles_source,
        )

        for path, component_slugs in expected_footer_components.items():
            with self.subTest(path=path):
                page = self.read_output(path)
                main_start = page.index('<main id="main-content"')
                main_end = page.index("</main>", main_start)
                footer_start = page.index('<footer class="moo-examples-footer')
                footer_end = page.index("</footer>", footer_start) + len("</footer>")
                footer_surface = page[footer_start:footer_end]

                self.assertGreater(footer_start, main_end)
                self.assertNotIn(
                    '<footer class="moo-examples-footer',
                    page[main_start:main_end],
                )
                self.assertEqual(page.count("data-moo-codepen-form"), 1)
                self.assertIn("Open in CodePen", page[footer_start:])

                form_parser = CodePenFormParser()
                form_parser.feed(page)
                payloads = codepen_payloads_from_html(page)
                self.assertEqual(len(payloads), 1)
                self.assertEqual(len(form_parser.forms), 1)
                self.assertEqual(form_parser.forms[0]["action"], "https://codepen.io/pen/define")
                self.assertEqual(form_parser.forms[0]["method"], "POST")
                self.assertEqual(form_parser.forms[0]["target"], "_blank")
                self.assertEqual(len(form_parser.buttons), 1)
                self.assertEqual(form_parser.buttons[0]["type"], "submit")
                payload = payloads[0]
                self.assertNotIn("moo-codepen-signature", payload["html"])
                self.assertNotIn("Bootstrap markup. shadcn feel.", payload["html"])
                self.assertNotIn(".moo-codepen-signature", payload["css"])
                self.assertNotIn("moo-examples-footer__component-trigger", payload["css"])
                self.assertNotIn("moo-examples-footer__preview", payload["css"])
                self.assertIn("moo-examples-footer", payload["html"])
                self.assertNotIn("data-moo-codepen-form", payload["html"])
                self.assertIn(".moo-examples-footer", payload["css"])
                self.assertIn(".moo-component-header--has-actions", payload["css"])
                self.assertIn(
                    "--moo-datatable-bulk-actions-bottom: calc(var(--moo-examples-footer-height) + 1rem);",
                    payload["css"],
                )
                self.assertEqual(
                    payload["css_external"],
                    (
                        f"https://unpkg.com/@wpmoo/ui@{codepen_version}/dist/assets/css/moo-ui.css;"
                        "https://ui.wpmoo.org/assets/css/codepen-demo.css"
                    ),
                )
                self.assertEqual(
                    payload["js_external"],
                    (
                        "https://cdn.jsdelivr.net/npm/bootstrap@5.3/dist/js/bootstrap.bundle.min.js;"
                        "https://ui.wpmoo.org/assets/js/codepen-demo.js"
                    ),
                )
                self.assertNotIn("window.MooCodePen", payload["js"])
                self.assertNotIn(
                    "window.MooCodePenDemo.init(window.MooCodePen);",
                    payload["js"],
                )
                self.assertNotIn("initializeMooCodePenPopovers", payload["js"])
                self.assertNotIn("loadMooCodePenBootstrap", payload["js"])
                self.assertNotIn(
                    "https://cdn.jsdelivr.net/npm/bootstrap@5.3/dist/js/bootstrap.bundle.min.js",
                    payload["js"],
                )
                if path == "examples/dashboard/tasks.html":
                    self.assertIn(
                        f"@wpmoo/ui@{codepen_version}/dist/js/datatable.js",
                        payload["js"],
                    )
                    self.assertIn("DataTable.getOrCreateInstance", payload["js"])
                    self.assertIn(
                        f'import("https://unpkg.com/@wpmoo/ui@{codepen_version}/dist/js/datatable.js")',
                        payload["js"],
                    )
                    self.assertIn("function initExamplesTasks", payload["js"])
                    self.assertIn("initExamplesTasks(document);", payload["js"])
                    self.assertNotIn("import DataTable from", payload["js"])
                    self.assertNotIn("export function", payload["js"])
                    self.assertIn("data-moo-task-edit", payload["js"])
                    self.assertIn("data-moo-task-delete", payload["js"])
                    self.assertNotIn("&#34;", payload["js"])
                    self.assertIn("gap: 2rem;", payload["css"])
                    self.assertIn("align-content: start;", payload["css"])
                    moo_page_rule = re.search(r"\.moo-examples-page\s*\{([^}]*)\}", payload["css"])
                    self.assertIsNotNone(moo_page_rule)
                    self.assertIn("inline-size: 100%;", moo_page_rule.group(1))
                    self.assertIn("max-width: 72rem;", moo_page_rule.group(1))
                    self.assertIn(".datatable--tasks .datatable-card-frame", payload["css"])
                    self.assertIn("inline-size: 100%;", payload["css"])
                    self.assertIn(".datatable--tasks .datatable-cards", payload["css"])
                    self.assertIn("@media (min-width: 48rem)", payload["css"])
                    self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr));", payload["css"])
                    self.assertIn("@media (min-width: 70rem)", payload["css"])
                    self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));", payload["css"])
                    self.assertFalse(payload["js_module"])
                    self.assertEqual(payload["editors"], "111")
                elif path == "examples/dashboard/users.html":
                    self.assertIn(
                        f"@wpmoo/ui@{codepen_version}/dist/js/datatable.js",
                        payload["js"],
                    )
                    self.assertIn("DataTable.getOrCreateInstance", payload["js"])
                    self.assertIn(
                        f'import("https://unpkg.com/@wpmoo/ui@{codepen_version}/dist/js/datatable.js")',
                        payload["js"],
                    )
                    self.assertIn("function initExamplesUsers", payload["js"])
                    self.assertIn("initExamplesUsers(document);", payload["js"])
                    self.assertNotIn("import DataTable from", payload["js"])
                    self.assertNotIn("export function", payload["js"])
                    self.assertIn("data-moo-user-edit", payload["js"])
                    self.assertIn("data-moo-user-delete", payload["js"])
                    self.assertNotIn("&#34;", payload["js"])
                    self.assertIn("gap: 2rem;", payload["css"])
                    self.assertIn("align-content: start;", payload["css"])
                    moo_page_rule = re.search(r"\.moo-examples-page\s*\{([^}]*)\}", payload["css"])
                    self.assertIsNotNone(moo_page_rule)
                    self.assertIn("inline-size: 100%;", moo_page_rule.group(1))
                    self.assertIn("max-width: 72rem;", moo_page_rule.group(1))
                    self.assertIn(".datatable--users .datatable-card-frame", payload["css"])
                    self.assertIn("inline-size: 100%;", payload["css"])
                    self.assertIn(".datatable--users .datatable-cards", payload["css"])
                    self.assertIn("@media (min-width: 48rem)", payload["css"])
                    self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr));", payload["css"])
                    self.assertIn("@media (min-width: 70rem)", payload["css"])
                    self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));", payload["css"])
                    self.assertIn("max-width: 72rem;", payload["css"])
                    self.assertNotIn(
                        '.moo-examples-page:has(.datatable--users[data-datatable-view="cards"])',
                        payload["css"],
                    )
                    self.assertNotIn("max-width: 96rem;", payload["css"])
                    self.assertNotIn("@media (min-width: 92rem)", payload["css"])
                    self.assertNotIn("grid-template-columns: repeat(4, minmax(0, 1fr));", payload["css"])
                    self.assertFalse(payload["js_module"])
                    self.assertEqual(payload["editors"], "111")
                elif path.startswith("examples/settings/"):
                    self.assertIn("gap: 3rem;", payload["css"])
                    self.assertIn("align-content: start;", payload["css"])
                elif path.startswith("examples/marketing/"):
                    self.assertIn("gap: 2rem;", payload["css"])
                    self.assertIn("align-content: start;", payload["css"])
                    moo_page_rule = re.search(r"\.moo-examples-page\s*\{([^}]*)\}", payload["css"])
                    self.assertIsNotNone(moo_page_rule)
                    self.assertIn("inline-size: 100%;", moo_page_rule.group(1))
                    self.assertIn("max-width: 64rem;", moo_page_rule.group(1))
                    self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));", payload["css"])
                    self.assertIn("@media (min-width: 48rem)", payload["css"])
                    if path == "examples/marketing/pricing.html":
                        self.assertIn(".moo-pricing-grid", payload["css"])
                        self.assertIn(".moo-pricing-card__features", payload["css"])
                    else:
                        self.assertIn(".moo-faq", payload["css"])
                        self.assertIn("max-width: 48rem;", payload["css"])
                    self.assertFalse(payload["js_module"])
                else:
                    self.assertFalse(payload["js_module"])

                # Duplicate id attributes break Bootstrap Collapse grouping
                # (data-bs-parent resolves via querySelector to the first
                # match) and confuse other id-targeted plugins, so lock every
                # example page's ids unique as a class of bug -- not just the
                # FAQ, which is where the collapse case first surfaced.
                ids = re.findall(r'\bid="([^"]+)"', page)
                self.assertEqual(
                    len(ids),
                    len(set(ids)),
                    f"duplicate id attributes on {path}",
                )

                expected_labels = {registry[slug]["label"] for slug in component_slugs}
                for surface in (footer_surface, payload["html"]):
                    link_parser = LinkParser()
                    link_parser.feed(surface)
                    if path == "examples/dashboard/users.html":
                        sidebar_description = registry["sidebar"]["description"]
                        self.assertNotIn(sidebar_description, unescape(surface))
                    component_links = [
                        link
                        for link in link_parser.links
                        if "/components/" in (link.get("href") or "")
                    ]
                    # Popover triggers no longer carry data-bs-title -- the
                    # label now renders inside the popover body (next to
                    # the preview image) instead of Bootstrap's separate
                    # .popover-header. Match each trigger back to its
                    # component via the description text instead, which is
                    # unique per component and asserted below anyway.
                    component_triggers = [
                        trigger
                        for trigger in link_parser.popover_triggers
                        if any(
                            registry[slug]["description"]
                            in unescape(trigger.get("data-bs-content") or "")
                            for slug in component_slugs
                        )
                    ]
                    self.assertEqual(component_links, [])
                    self.assertEqual(len(component_triggers), len(expected_labels))
                    for trigger in component_triggers:
                        slug = next(
                            slug
                            for slug in component_slugs
                            if registry[slug]["description"]
                            in unescape(trigger.get("data-bs-content") or "")
                        )
                        self.assertEqual(trigger.get("__tag"), "a")
                        self.assertEqual(trigger.get("href"), "#!")
                        self.assertNotIn("data-bs-title", trigger)
                        self.assertEqual(trigger.get("role"), "button")
                        self.assertEqual(trigger.get("tabindex"), "0")
                        self.assertEqual(
                            set((trigger.get("class") or "").split()),
                            {"btn", "btn-link", "p-0", "align-baseline"},
                        )
                        self.assertEqual(trigger.get("data-bs-toggle"), "popover")
                        self.assertEqual(trigger.get("data-bs-trigger"), "focus")
                        self.assertEqual(trigger.get("data-bs-container"), "body")
                        self.assertEqual(trigger.get("data-bs-html"), "true")
                        popover_content = unescape(trigger.get("data-bs-content") or "")
                        self.assertIn(registry[slug]["label"], popover_content)
                        self.assertIn(registry[slug]["description"], popover_content)

                        popover_content_parser = LinkParser()
                        popover_content_parser.feed(popover_content)
                        self.assertEqual(len(popover_content_parser.images), 1)
                        image = popover_content_parser.images[0]
                        self.assertEqual(
                            image.get("src"),
                            f"https://ui.wpmoo.org/assets/images/components/{slug}.webp",
                        )
                        self.assertEqual(len(popover_content_parser.links), 2)
                        preview_link, learn_more = popover_content_parser.links
                        self.assertEqual(
                            preview_link.get("href"),
                            site_build.canonical_url(f"components/{slug}.html"),
                        )
                        self.assertEqual(preview_link.get("target"), "_blank")
                        self.assertEqual(preview_link.get("rel"), "noopener noreferrer")
                        self.assertEqual(
                            learn_more.get("href"),
                            site_build.canonical_url(f"components/{slug}.html"),
                        )
                        self.assertEqual(learn_more.get("target"), "_blank")
                        self.assertEqual(learn_more.get("rel"), "noopener noreferrer")

    def test_auth_example_component_references_use_popovers(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        registry = {
            component["slug"]: component
            for component in json.loads(
                (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
            )
        }
        expected_footer_components = {
            "examples/auth/sign-in.html": [
                "card",
                "form",
                "field",
                "input",
                "checkbox",
                "button",
            ],
            "examples/auth/sign-up.html": ["card", "form", "field", "input", "button"],
            "examples/auth/forgot-password.html": [
                "card",
                "form",
                "field",
                "input",
                "button",
            ],
        }

        for path, component_slugs in expected_footer_components.items():
            with self.subTest(path=path):
                page = self.read_output(path)
                main_start = page.index('<main class="moo-auth-page__content"')
                main_end = page.index("</main>", main_start)
                footer_start = page.index('<footer class="moo-auth-page__footer')
                self.assertGreater(footer_start, main_end)
                self.assertNotIn(
                    '<footer class="moo-auth-page__footer',
                    page[main_start:main_end],
                )
                payloads = codepen_payloads_from_html(page)
                self.assertEqual(len(payloads), 1)
                payload = payloads[0]
                payload_main_start = payload["html"].index(
                    '<main class="moo-auth-page__content"'
                )
                payload_main_end = payload["html"].index("</main>", payload_main_start)
                payload_footer_start = payload["html"].index(
                    '<footer class="moo-auth-page__footer'
                )
                self.assertGreater(payload_footer_start, payload_main_end)
                self.assertNotIn("moo-examples-footer__component-trigger", payload["css"])
                self.assertIn(".moo-auth-page__footer", payload["css"])
                self.assertIn("display: flex;", payload["css"])
                self.assertIn("justify-content: space-between;", payload["css"])
                self.assertIn("padding: 0.75rem 1.5rem;", payload["css"])
                self.assertIn(".moo-auth-page__footer > p", payload["css"])
                self.assertNotIn("padding: 1rem 1.5rem;", payload["css"])
                self.assertEqual(
                    payload["js_external"],
                    (
                        "https://cdn.jsdelivr.net/npm/bootstrap@5.3/dist/js/bootstrap.bundle.min.js;"
                        "https://ui.wpmoo.org/assets/js/codepen-demo.js"
                    ),
                )
                self.assertNotIn("window.MooCodePen", payload["js"])
                self.assertNotIn(
                    "window.MooCodePenDemo.init(window.MooCodePen);",
                    payload["js"],
                )
                self.assertNotIn("initializeMooCodePenPopovers", payload["js"])
                self.assertNotIn("loadMooCodePenBootstrap", payload["js"])
                self.assertNotIn(
                    "https://cdn.jsdelivr.net/npm/bootstrap@5.3/dist/js/bootstrap.bundle.min.js",
                    payload["js"],
                )
                self.assertFalse(payload["js_module"])

                expected_labels = {registry[slug]["label"] for slug in component_slugs}
                for surface in (page[footer_start:], payload["html"]):
                    link_parser = LinkParser()
                    link_parser.feed(surface)
                    component_links = [
                        link
                        for link in link_parser.links
                        if "/components/" in (link.get("href") or "")
                    ]
                    # See test_examples_catalog_pages_use_shell_footer_for_demo_meta:
                    # no data-bs-title anymore -- match by description instead.
                    component_triggers = [
                        trigger
                        for trigger in link_parser.popover_triggers
                        if any(
                            registry[slug]["description"]
                            in unescape(trigger.get("data-bs-content") or "")
                            for slug in component_slugs
                        )
                    ]
                    self.assertEqual(component_links, [])
                    self.assertEqual(len(component_triggers), len(expected_labels))
                    for trigger in component_triggers:
                        slug = next(
                            slug
                            for slug in component_slugs
                            if registry[slug]["description"]
                            in unescape(trigger.get("data-bs-content") or "")
                        )
                        self.assertEqual(trigger.get("__tag"), "a")
                        self.assertEqual(trigger.get("href"), "#!")
                        self.assertNotIn("data-bs-title", trigger)
                        self.assertEqual(trigger.get("role"), "button")
                        self.assertEqual(trigger.get("tabindex"), "0")
                        self.assertEqual(trigger.get("data-bs-toggle"), "popover")
                        self.assertEqual(trigger.get("data-bs-container"), "body")
                        self.assertEqual(trigger.get("data-bs-trigger"), "focus")
                        popover_content = unescape(trigger.get("data-bs-content") or "")
                        self.assertIn(registry[slug]["label"], popover_content)
                        self.assertIn(registry[slug]["description"], popover_content)
                        popover_content_parser = LinkParser()
                        popover_content_parser.feed(popover_content)
                        self.assertEqual(len(popover_content_parser.images), 1)
                        self.assertEqual(
                            popover_content_parser.images[0].get("src"),
                            f"https://ui.wpmoo.org/assets/images/components/{slug}.webp",
                        )
                        self.assertEqual(len(popover_content_parser.links), 2)
                        preview_link, learn_more = popover_content_parser.links
                        self.assertEqual(
                            preview_link.get("href"),
                            site_build.canonical_url(f"components/{slug}.html"),
                        )
                        self.assertEqual(
                            learn_more.get("href"),
                            site_build.canonical_url(f"components/{slug}.html"),
                        )

    def test_compact_doc_toc_reuses_curated_labels_and_native_fragments(self) -> None:
        content = '''
          <nav data-toc id="example-toc"><a href="#ignored">Example</a></nav>
          <nav data-toc id="catalog-toc-list"><ul>
            <li><a class="nav-link" href="#%C3%BCber%2Funs"><span>About &amp; context</span></a></li>
            <li><a class="nav-link" href="#next"><span>&lt;Next&gt;</span></a></li>
          </ul></nav>
        '''
        self.assertEqual(site_build.catalog_toc_items(content), [
            {"id": "über/uns", "label": "About & context"},
            {"id": "next", "label": "<Next>"},
        ])
        self.assertEqual(site_build.catalog_toc_items("<h2 id='intro'>Intro</h2>"), [])

    def test_catalog_toc_rejects_unsupported_presentations(self) -> None:
        template = site_build.create_environment().from_string(
            '{% from "includes/doc-toc.html.jinja" import render_doc_toc %}'
            '{{ render_doc_toc([], presentation="drawer") }}'
        )
        with self.assertRaisesRegex(ValueError, "Unknown catalog TOC presentation"):
            template.render()

    def test_toc_routes_resolve_to_the_short_canonical_address(self) -> None:
        for route in (
            "components/table-of-contents.html",
            "components/table-of-contents/",
            "components/table-of-contents/index.html",
            "components/toc.html",
            "components/toc/",
        ):
            with self.subTest(route=route):
                self.assertEqual(site_build.site_href(route), "components/toc/")
                self.assertEqual(site_build.canonical_url(route), "https://ui.wpmoo.org/components/toc/")

    def test_primary_docs_render_a_right_side_table_of_contents(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)

        expected_links = {
            "introduction.html": (
                ("why-moo-ui-exists", "Why Moo UI Exists"),
                ("principles", "Principles"),
                ("the-goal", "The Goal"),
            ),
            "installation.html": (
                ("choose-path", "Choose This Path"),
                ("full-build", "Full Build"),
                ("scoped-build", "Scoped Adoption"),
                ("bootstrap-javascript", "Bootstrap JavaScript"),
                ("optional-esm", "Optional Moo UI ESM"),
            ),
            "skills.html": (
                ("selection-criteria", "Selection Criteria"),
                ("context-block", "Context Block"),
                ("installation-facts", "Installation Facts"),
                ("public-exports", "Public Exports"),
                ("editing-guidance", "Editing Guidance"),
            ),
        }

        for path, links in expected_links.items():
            with self.subTest(path=path):
                page = self.read_output(path)
                self.assertIn('class="moo-doc-layout"', page)
                self.assertIn('class="moo-doc-toc" data-page-show-from="lg"', page)
                self.assertIn('aria-label="On this page"', page)
                toc = re.search(
                    r'<aside class="moo-doc-toc" data-page-show-from="lg" '
                    r'aria-label="On this page">(?P<body>.*?)</aside>',
                    page,
                    re.S,
                )
                self.assertIsNotNone(toc)
                toc_parser = LinkParser()
                toc_parser.feed(toc.group("body") if toc else "")
                first_link = toc_parser.links[0]
                self.assertIn("nav-link", (first_link.get("class") or "").split())
                self.assertIn('data-toc-scroll-root="main-content"', toc.group("body"))
                self.assertRegex(first_link.get("href") or "", r"^#[\w-]+$")
                for target, label in links:
                    self.assertIn(f'href="#{target}"', page)
                    self.assertRegex(page, rf">\s*{re.escape(label)}\s*</")

        for path in ("components/index.html", "blocks/index.html"):
            with self.subTest(path=path):
                page = self.read_output(path)
                label = "Components" if path.startswith("components/") else "Blocks"
                target = label.lower()
                self.assertIn('class="moo-doc-layout"', page)
                self.assertIn('class="moo-doc-toc" data-page-show-from="lg"', page)
                self.assertIn('aria-label="On this page"', page)
                self.assertIn(f'href="#{target}"', page)
                self.assertRegex(page, rf"<span>\s*{re.escape(label)}\s*</span>")

        css = self.read_output("assets/css/catalog.css")
        self.assertIn(".moo-doc-layout", css)
        self.assertIn(".moo-doc-layout--wide", css)
        self.assertIn("padding-block: 3rem 5rem;", css)
        self.assertIn("@container moo-page (min-width: 992px)", css)
        self.assertIn("--moo-doc-toc-offset: calc(2rem + 5px)", css)
        self.assertNotIn("scroll-behavior: smooth", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertRegex(
            css,
            r'\.moo-catalog > \.wrapper\[data-layout="app"\] > \[data-slot="page"\] > main\s*\{',
        )
        self.assertNotIn(".moo-catalog__main", css)
        self.assertRegex(
            css,
            r"\.moo-doc-toc\s*\{\s*position: sticky;\s*top: var\(--moo-doc-toc-offset\);",
        )
        core_css = self.read_output("assets/css/moo-ui.css")
        self.assertIn("[data-toc][data-toc-marker]::after", core_css)
        self.assertIn("var(--moo-toc-marker-offset)", core_css)

    def test_catalog_header_reuses_the_outline_targets_in_compact_presentation(self) -> None:
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        for path in ("introduction.html", "components/breadcrumb.html", "utils/border.html"):
            with self.subTest(path=path):
                page = self.read_output(path)
                header = re.search(r"<header>(?P<body>.*?)</header>", page, re.S)
                self.assertIsNotNone(header)
                compact = re.search(
                    r'<nav\b[^>]*\bid="catalog-toc-compact"(?P<body>.*?)</nav>',
                    header.group("body"), re.S,
                )
                outline = re.search(
                    r'<nav\b[^>]*\bid="catalog-toc-list"(?P<body>.*?)</nav>', page, re.S,
                )
                self.assertIsNotNone(compact)
                self.assertIsNotNone(outline)
                self.assertIn('data-page-container', header.group("body"))
                self.assertIn('data-page-hide-from="lg"', header.group("body"))
                self.assertIn('data-toc-scroll-root="main-content"', compact.group("body"))
                parsed_header = site_build.ComponentTocParser()
                parsed_header.feed(header.group("body"))
                panel = parsed_header.by_id["catalog-toc-compact"].parent
                while panel is not None and "data-catalog-reading-bar" not in panel.attrs:
                    panel = panel.parent
                self.assertIsNotNone(panel)
                self.assertIn("hidden", panel.attrs)
                self.assertIn("inert", panel.attrs)
                descendants = list(panel.children)
                separators = []
                while descendants:
                    node = descendants.pop()
                    if node.tag == "hr":
                        separators.append(node)
                    descendants.extend(node.children)
                self.assertEqual(len(separators), 1)
                self.assertEqual(separators[0].attrs.get("aria-hidden"), "true")
                self.assertTrue(separators[0].has_class("border-top"))
                visibility = panel.parent
                while visibility is not None and "data-page-hide-from" not in visibility.attrs:
                    visibility = visibility.parent
                self.assertIsNotNone(visibility)
                self.assertEqual(visibility.attrs["data-page-hide-from"], "lg")
                compact_links, outline_links = LinkParser(), LinkParser()
                compact_links.feed(compact.group("body"))
                outline_links.feed(outline.group("body"))
                self.assertTrue(compact_links.links)
                self.assertEqual(
                    [link["href"] for link in compact_links.links],
                    [link["href"] for link in outline_links.links],
                )
        self.assertNotIn('id="catalog-toc-compact"', self.read_output("index.html"))

    def test_component_detail_pages_render_an_example_table_of_contents(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)

        component = self.read_output("components/accordion.html")
        self.assertIn('data-moo-component-doc-layout', component)
        toc = re.search(
            r'(<aside\b[^>]*class="moo-doc-toc[^"]*"[^>]*>)(?P<body>.*?)</aside>',
            component,
            re.S,
        )
        self.assertIsNotNone(toc)
        toc_opening_tag = toc.group(1) if toc else ""
        toc_body = toc.group("body") if toc else ""
        self.assertNotIn(" hidden", toc_opening_tag)
        self.assertIn('data-toc-content="main-content"', toc_body)
        self.assertIn('aria-label="On this page"', toc_body)
        toc_parser = LinkParser()
        toc_parser.feed(toc_body)
        for target, label in (
            ("usage", "Usage"),
            ("basic", "Basic"),
            ("rtl", "RTL"),
        ):
            with self.subTest(target=target):
                self.assertIn(f'href="#{target}"', toc_body)
                self.assertRegex(toc_body, rf"<span>\s*{re.escape(label)}\s*</span>")
        usage_link = next(
            (link for link in toc_parser.links if link.get("href") == "#usage"),
            None,
        )
        self.assertIsNotNone(usage_link)
        usage_link = usage_link or {}
        self.assertIn("nav-link", (usage_link.get("class") or "").split())
        self.assertIn('class="moo-doc-main"', component)
        self.assertIn('data-example="basic" aria-labelledby="basic"', component)
        self.assertIn('id="basic">Basic</h2>', component)
        self.assertNotIn('aria-labelledby="basic-title"', component)
        self.assertNotIn('id="basic-title"', component)

        components_index = self.read_output("components/index.html")
        self.assertNotIn('data-moo-component-toc', components_index)
        self.assertNotIn('data-moo-component-doc-layout', components_index)

    def test_installation_page_uses_current_complete_adoption_paths(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        installation = self.read_output("installation.html")
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        version = package["version"]
        bootstrap_version = certification["bootstrap"]["canonicalVersion"]
        combobox_export = package["exports"]["./combobox.js"].removeprefix("./")
        context_menu_export = package["exports"]["./context-menu.js"].removeprefix("./")
        datatable_export = package["exports"]["./datatable.js"].removeprefix("./")
        sidebar_export = package["exports"]["./sidebar.js"].removeprefix("./")
        chart_export = package["exports"]["./chart.js"].removeprefix("./")
        chart_min_export = package["exports"]["./chart.min.js"].removeprefix("./")
        datepicker_export = package["exports"]["./datepicker.js"].removeprefix("./")
        datepicker_min_export = package["exports"]["./datepicker.min.js"].removeprefix("./")
        slider_export = package["exports"]["./slider.js"].removeprefix("./")

        self.assertIn(combobox_export, package["files"])
        self.assertIn(context_menu_export, package["files"])
        self.assertIn(datatable_export, package["files"])
        self.assertIn(sidebar_export, package["files"])
        self.assertIn(chart_export, package["files"])
        self.assertIn(chart_min_export, package["files"])
        self.assertIn(datepicker_export, package["files"])
        self.assertIn(datepicker_min_export, package["files"])
        self.assertIn(slider_export, package["files"])

        self.assertIn(
            f"https://unpkg.com/@wpmoo/ui@{version}/dist/assets/css/moo-ui.css",
            installation,
        )
        self.assertIn(
            f"https://unpkg.com/@wpmoo/ui@{version}/dist/assets/css/moo.css",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/bootstrap@{bootstrap_version}/dist/css/bootstrap.min.css",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/bootstrap@{bootstrap_version}/dist/js/bootstrap.bundle.min.js",
            installation,
        )
        self.assertIn("Create workspace", installation)
        self.assertIn("Bootstrap JavaScript", installation)
        self.assertIn("Optional Moo UI ESM", installation)
        self.assertIn('href="../components/combobox/">Combobox</a>', installation)
        self.assertIn('href="../components/context-menu/">Context Menu</a>', installation)
        self.assertIn('href="../components/datatable/">Data Table</a>', installation)
        self.assertIn('href="../components/sidebar/">Sidebar</a>', installation)
        self.assertIn('href="../components/chart/">Chart</a>', installation)
        self.assertIn('href="../components/datepicker/">Date Picker</a>', installation)
        self.assertIn('href="../components/slider/">Slider</a>', installation)
        installation_text = unescape(re.sub(r"<[^>]+>", "", installation))
        normalized_installation_text = " ".join(installation_text.split())
        self.assertIn(
            "Import Bootstrap functions first, import Moo UI's scss/config next, "
            "place supported token overrides after that config import",
            normalized_installation_text,
        )
        self.assertIn(
            'import Combobox from "@wpmoo/ui/combobox.js"',
            installation_text,
        )
        self.assertIn(
            'import ContextMenu from "@wpmoo/ui/context-menu.js"',
            installation_text,
        )
        self.assertIn(
            'import DataTable from "@wpmoo/ui/datatable.js"',
            installation_text,
        )
        self.assertIn(
            'import Sidebar from "@wpmoo/ui/sidebar.js"',
            installation_text,
        )
        self.assertGreaterEqual(
            installation_text.count(
                "[data-layout=\"app\"][data-slot=\"sidebar-wrapper\"]"
            ),
            2,
        )
        self.assertNotIn(
            "querySelector('[data-slot=\"sidebar-wrapper\"]')",
            installation_text,
        )
        self.assertIn(
            'import Chart from "@wpmoo/ui/chart.js"',
            installation_text,
        )
        self.assertIn(
            'import Datepicker from "@wpmoo/ui/datepicker.js"',
            installation_text,
        )
        self.assertIn(
            'import Slider from "@wpmoo/ui/slider.js"',
            installation_text,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{combobox_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{context_menu_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{datatable_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{sidebar_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{chart_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{chart_min_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{datepicker_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{datepicker_min_export}",
            installation,
        )
        self.assertIn(
            f"https://cdn.jsdelivr.net/npm/@wpmoo/ui@{version}/{slider_export}",
            installation,
        )
        self.assertIn("Combobox.getOrCreateInstance", installation_text)
        self.assertIn("ContextMenu.getOrCreateInstance", installation_text)
        self.assertIn("DataTable.getOrCreateInstance", installation_text)
        self.assertIn("Sidebar.getOrCreateInstance", installation_text)
        self.assertIn("Chart.getOrCreateInstance", installation_text)
        self.assertIn("Datepicker.getOrCreateInstance", installation_text)
        self.assertIn("Slider.getOrCreateInstance", installation_text)
        self.assertIn("Scoped Gradual Adoption", installation)
        self.assertIn("moo-ui", installation)
        self.assertIn("imports never auto-scan", installation)
        self.assertIn("Server-resolved document", installation)
        self.assertIn('data-moo-document-owner="true"', installation)
        self.assertIn("Static or strict-CSP fallback", installation)
        self.assertIn('src="/vendor/@wpmoo/ui/state.js"', installation_text)
        self.assertIn(
            "external fetch cannot guarantee zero flash",
            normalized_installation_text,
        )
        self.assertIn(
            "The aggregate fetches Chart and its Chart.js runtime only when "
            "loadChart() is called.",
            normalized_installation_text,
        )
        self.assertIn("const Chart = await MooUI.loadChart()", installation_text)
        self.assertNotIn("after the release that publishes", installation)

    def test_public_docs_track_package_manifest_and_exports(self) -> None:
        # Drift class: public install/support facts must follow package and
        # certification sources, not stale handwritten release copy.
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        installation = self.read_output("installation.html")
        support = self.read_output("support.html")
        skills = self.read_output("skills.html")
        llms = (ROOT / "site/public/llms.txt").read_text(encoding="utf-8")
        changelog = self.read_output("changelog.html")

        version = package["version"]
        for surface in (installation, support, skills, llms):
            with self.subTest(surface=surface[:24]):
                self.assertIn(f"@wpmoo/ui@{version}", surface)

        self.assertIn(f"`{version}`", readme)

        self.assertIn(f"v{version}", changelog)
        self.assertIn(package["peerDependencies"]["bootstrap"], llms)
        self.assertIn(certification["status"], support)
        self.assertIn(certification["status"], skills)
        self.assertIn(f"Certification manifest status: `{certification['status']}`", llms)
        self.assertNotIn("## Public Package Surface", readme)
        self.assertNotIn("| Export | Minified | Description |", readme)
        self.assertNotIn("The tarball also contains", readme)
        self.assertIn("Bootstrap markup. shadcn feel.", readme)
        self.assertNotIn("CodePen exports", " ".join(readme.split()))
        self.assertIn("Try it in 30 seconds", readme)
        self.assertIn("Installation guide", readme)
        self.assertIn("Support & Evidence", readme)
        self.assertIn("Contributing guide", readme)
        self.assertIn("Moo UI source code is MIT licensed.", readme)
        self.assertIn(
            "Public exports, package boundaries, browser support, and release "
            "evidence live in",
            readme,
        )
        self.assertIn("@wpmoo/ui/moo-ui.css", readme)
        self.assertIn("@wpmoo/ui/moo.css", readme)
        self.assertIn("@wpmoo/ui/moo-ui.js", readme)
        self.assertIn("MooUI.Combobox.getOrCreateInstance(combobox)", readme)
        self.assertIn("Server-resolved document", readme)
        self.assertIn("Static or strict-CSP fallback", readme)
        self.assertIn("state.js", readme)
        self.assertIn("external fetch cannot guarantee zero flash", readme)
        self.assertRegex(
            support,
            r"<tr><th scope=\"col\">CSS</th><th scope=\"col\">Minified</th></tr>",
        )
        self.assertRegex(
            support,
            r"<td><code>@wpmoo/ui/moo-ui\.css</code></td>\s*"
            r"<td><code>@wpmoo/ui/moo-ui\.min\.css</code></td>",
        )
        self.assertRegex(
            support,
            r"<td><code>@wpmoo/ui/moo\.css</code></td>\s*"
            r"<td><code>@wpmoo/ui/moo\.min\.css</code></td>",
        )
        self.assertRegex(
            support,
            r"<tr><th scope=\"col\">ESM</th><th scope=\"col\">Minified</th></tr>",
        )
        self.assertRegex(
            support,
            r"<td><code>@wpmoo/ui/chart\.js</code></td>\s*"
            r"<td><code>@wpmoo/ui/chart\.min\.js</code></td>",
        )
        self.assertRegex(
            support,
            r"<td><code>@wpmoo/ui/datepicker\.js</code></td>\s*"
            r"<td><code>@wpmoo/ui/datepicker\.min\.js</code></td>",
        )
        self.assertRegex(
            support,
            r"<td><code>@wpmoo/ui/slider\.js</code></td>\s*"
            r"<td><span class=\"text-body-secondary\">None</span></td>",
        )
        for entrypoint in certification["publicEntrypoints"]["sass"]:
            with self.subTest(sass_entrypoint=entrypoint):
                self.assertIn(
                    f"<code>@wpmoo/ui/{entrypoint.removeprefix('./')}</code>",
                    support,
                )
                self.assertNotIn(f"<code>{entrypoint}</code>", support)
        self.assertRegex(
            support,
            r"<tr><th scope=\"col\">SASS</th></tr>",
        )
        self.assertNotIn('<th scope="row">Sass</th>', support)
        self.assertRegex(
            support,
            r"<tr><th scope=\"col\">METADATA</th></tr>",
        )
        self.assertNotIn('<th scope="row">Metadata</th>', support)
        self.assertIn("metadata", certification["publicEntrypoints"])
        for entrypoint in certification["publicEntrypoints"]["metadata"]:
            with self.subTest(metadata_entrypoint=entrypoint):
                self.assertIn(
                    f"<code>@wpmoo/ui/{entrypoint.removeprefix('./')}</code>",
                    support,
                )

        for export in package["exports"]:
            public_name = export.removeprefix("./")
            if public_name == "package.json":
                continue
            with self.subTest(export=export):
                self.assertIn(public_name, support)
                self.assertIn(public_name, llms)

        self.assertNotIn("compiled CSS and notices only", readme)
        self.assertNotIn("CSS-only library", readme)

    def test_support_page_handles_manifest_without_optional_metadata_entrypoints(self) -> None:
        environment = site_build.create_environment()
        catalog = site_build.load_catalog()
        sections = site_build.load_entries(site_build.SITE_REGISTRY, "sections.json")
        utilities = site_build.load_utilities()
        blocks = site_build.load_blocks()
        examples = site_build.load_examples()
        layouts = site_build.load_layouts()
        product = json.loads(json.dumps(site_build.load_product_facts()))
        product["certification"]["publicEntrypoints"].pop("metadata", None)
        component_ownership = site_build.derive_component_ownership(
            catalog,
            product["certification"],
        )
        catalog = [
            {
                **component,
                "ownership": component_ownership[component["slug"]],
            }
            for component in catalog
        ]
        logical_relative = Path("support.html")
        page = site_build.PAGES / "support.html.jinja"
        metadata = site_build.page_metadata(
            page,
            logical_relative,
            sections,
            catalog,
            utilities,
            blocks,
            layouts,
        )

        rendered = environment.get_template("pages/support.html.jinja").render(
            catalog=catalog,
            sections=sections,
            utilities=utilities,
            blocks=blocks,
            examples=examples,
            product=product,
            component_ownership=component_ownership,
            site_pages=site_build.build_site_pages(
                sections,
                catalog,
                utilities,
                blocks,
                examples,
                layouts,
            ),
            current_section="sections",
            current_slug=metadata["slug"],
            current_page_kind=metadata["kind"],
            root_path="",
            page_meta=metadata,
            page_canonical_url=metadata["url"],
            asset_version="test",
        )

        self.assertIn("No public metadata entrypoints yet", rendered)

    def test_public_docs_do_not_narrow_optional_esm_to_pre_rc3_modules(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        public_surfaces = {
            "README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
            "SECURITY.md": (ROOT / "SECURITY.md").read_text(encoding="utf-8"),
            "CONTRIBUTING.md": (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8"),
            ".github/pull_request_template.md": (
                ROOT / ".github/pull_request_template.md"
            ).read_text(encoding="utf-8"),
            "index.html": self.read_output("index.html"),
            "introduction.html": self.read_output("introduction.html"),
            "examples/marketing/faq/index.html": self.read_output(
                "examples/marketing/faq/index.html"
            ),
        }
        stale_fragments = (
            "Combobox and Sidebar",
            "Combobox or Sidebar",
            "Combobox, Context Menu, DataTable, and Sidebar",
            "not its internal Sass source",
        )

        for path, surface in public_surfaces.items():
            for fragment in stale_fragments:
                with self.subTest(path=path, fragment=fragment):
                    self.assertNotIn(fragment, surface)

        introduction_text = unescape(
            re.sub(r"<[^>]+>", "", public_surfaces["introduction.html"])
        )
        self.assertIn(
            "Chart, Combobox, Context Menu, DataTable, Date Picker, Slider, and Sidebar",
            introduction_text,
        )
        self.assertIn("documented Sass source entrypoints", introduction_text)

    def test_public_docs_limit_latest_to_readme_quick_demo(self) -> None:
        # Installation docs and machine handoff paths stay versioned; only the
        # README quick demo floats here. Live CodePen payloads have a separate
        # explicit all-Moo-assets latest contract above.
        paths = [
            ROOT / "README.md",
            ROOT / "site/public/llms.txt",
            *sorted((ROOT / "site/src/pages").rglob("*.html.jinja")),
        ]
        occurrences: list[Path] = []
        for path in paths:
            if "@latest" in path.read_text(encoding="utf-8"):
                occurrences.append(path.relative_to(ROOT))

        self.assertEqual(occurrences, [Path("README.md")])
        self.assertEqual(
            (ROOT / "README.md").read_text(encoding="utf-8").count("@latest"),
            1,
        )

    def test_preview_certification_is_not_marketed_as_certified(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        self.assertEqual(certification["status"], "preview")
        self.assertEqual(certification["certifiedComponents"], [])

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        support = self.read_output("support.html")
        llms = (ROOT / "site/public/llms.txt").read_text(encoding="utf-8")
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        ownership = site_build.derive_component_ownership(catalog, certification)

        self.assertIn("WPMoo-maintained preview evidence", support)
        self.assertNotIn("certified components", " ".join(readme.lower().split()))
        self.assertIn("not independent or accredited certification", llms)
        self.assertNotIn(
            "certified",
            {details["maturity"] for details in ownership.values()},
        )

    def test_consumer_docs_do_not_present_internal_macros_as_package_api(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        public_surfaces = {
            "README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
            "index.html": self.read_output("index.html"),
            "introduction.html": self.read_output("introduction.html"),
            "installation.html": self.read_output("installation.html"),
            "support.html": self.read_output("support.html"),
            "contributing.html": self.read_output("contributing.html"),
            "skills.html": self.read_output("skills.html"),
            "blocks/index.html": self.read_output("blocks/index.html"),
        }
        for path in sorted(DIST.rglob("*.html")):
            relative = path.relative_to(DIST).as_posix()
            if not relative.startswith(("components/", "blocks/")):
                continue
            public_surfaces[relative] = path.read_text(encoding="utf-8")

        for path, surface in public_surfaces.items():
            self.assert_no_internal_public_api_guidance(surface, path)

        readme = public_surfaces["README.md"]
        self.assertNotIn("Jinja macros", readme)
        contributing_text = " ".join(public_surfaces["contributing.html"].split())
        self.assertIn(
            "Internal Jinja macros are repository build tools, not npm APIs",
            contributing_text,
        )
        self.assertIn("not npm APIs", public_surfaces["skills.html"])
        combobox = unescape(
            re.sub(r"<[^>]+>", "", public_surfaces["components/combobox/index.html"])
        )
        sidebar = unescape(
            re.sub(r"<[^>]+>", "", public_surfaces["components/sidebar/index.html"])
        )
        self.assertIn("Combobox.getOrCreateInstance", combobox)
        self.assertIn("dispose()", combobox)
        self.assertIn("Sidebar.getOrCreateInstance", sidebar)
        self.assertIn("dispose()", sidebar)

    def test_macro_boundary_helper_rejects_nested_public_page_leaks(self) -> None:
        with self.assertRaises(AssertionError):
            self.assert_no_internal_public_api_guidance(
                "Build the page with field() and field_group().",
                "components/example/index.html",
            )

        self.assert_no_internal_public_api_guidance(
            "Initialize with Combobox.getOrCreateInstance(element), then dispose().",
            "components/combobox/index.html",
        )

    def test_consumer_docs_do_not_claim_public_sass_api_when_unpublished(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        if certification["publicEntrypoints"]["sass"]:
            self.skipTest("Sass public entrypoints are present")

        public_surfaces = {
            "README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
            "index.html": self.read_output("index.html"),
            "introduction.html": self.read_output("introduction.html"),
            "installation.html": self.read_output("installation.html"),
            "support.html": self.read_output("support.html"),
            "skills.html": self.read_output("skills.html"),
            "llms.txt": (ROOT / "site/public/llms.txt").read_text(encoding="utf-8"),
        }
        prohibited = (
            "Sass customization",
            "Sass variables",
            "internal Sass source",
        )

        for path, surface in public_surfaces.items():
            for snippet in prohibited:
                with self.subTest(path=path, snippet=snippet):
                    self.assertNotIn(snippet, surface)

        self.assertIn("No public Sass entrypoints yet", public_surfaces["support.html"])
        self.assertIn("No public Sass entrypoint is published yet", public_surfaces["skills.html"])

    def test_readme_artwork_paths_exist_after_site_boundary(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        public_prefix = "https://ui.wpmoo.org/"
        referenced = sorted(
            set(
                re.findall(
                    r'(?:src|srcset)="(https://ui\.wpmoo\.org/assets/images/readme[^"]+)"',
                    readme,
                )
            )
        )

        self.assertGreaterEqual(len(referenced), 7)
        for url in referenced:
            public_path = url.removeprefix(public_prefix)
            source_path = ROOT / "site/static" / public_path.removeprefix("assets/")
            output_path = ROOT / "site-dist" / public_path
            with self.subTest(url=url):
                self.assertTrue(source_path.is_file())
                self.assertTrue(output_path.is_file())

        self.assertIn("https://ui.wpmoo.org/assets/images/readme", readme)
        self.assertIsNone(
            re.search(r'(?:src|srcset)="site/static/images/[^"]+"', readme)
        )
        self.assertNotIn('src="assets/images/', readme)
        self.assertNotIn('srcset="assets/images/', readme)

    def test_registered_components_have_pages_and_ownership_classification(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        ownership = site_build.derive_component_ownership(catalog, certification)
        components_index = self.read_output("components/index.html")
        allowed_runtime = {
            "native HTML/CSS",
            "Bootstrap plugin",
            "optional Moo UI ESM",
        }
        allowed_markup = {
            "Bootstrap/native HTML",
            "Moo UI documented extension",
            "not applicable",
        }
        allowed_maturity = {"ready", "accepted", "certified"}

        self.assertEqual(set(ownership), {component["slug"] for component in catalog})
        self.assertNotIn("Maturity and ownership are derived", components_index)
        self.assertNotIn("Markup:", components_index)
        self.assertNotIn("Component maturity legend", components_index)
        self.assertNotIn("Explain component status levels", components_index)
        for component in catalog:
            slug = component["slug"]
            with self.subTest(slug=slug):
                self.assertTrue(
                    component.get("description"),
                    f"{slug} must define its public summary in components.json",
                )
                self.assertNotRegex(component["description"], r"<[^>]+>")
                self.assertTrue(
                    (ROOT / "site/src/pages/components" / f"{slug}.html.jinja").is_file()
                )
                self.assertTrue((DIST / "components" / slug / "index.html").is_file())
                self.assertIn(f'href="{site_build.site_href("components/" + slug + ".html", "../")}"', components_index)
                self.assertIn(component["label"], components_index)
                if slug == "datatable":
                    self.assertIn(component["description"], components_index)

                details = ownership[slug]
                component_page = self.read_output(f"components/{slug}/index.html")
                if slug == "datatable":
                    self.assertIn(component["description"], component_page)
                self.assertIn(details["runtimeOwner"], allowed_runtime)
                self.assertIn(details["markupOwner"], allowed_markup)
                self.assertIn(details["maturity"], allowed_maturity)
                self.assertIn('data-moo-component-reference', component_page)
                reference = re.search(
                    r'<section\b[^>]*data-moo-component-reference[^>]*>'
                    r"(?P<body>.*?)</section>",
                    component_page,
                    re.DOTALL,
                )
                self.assertIsNotNone(reference)
                reference_body = reference.group("body")
                self.assertIn('class="h3 pb-3 mb-3 border-bottom"', reference_body)
                self.assertIn("Component reference", reference_body)
                self.assertIn('<dl class="row gy-2 mb-3">', reference_body)
                self.assertNotIn('<dl class="row gy-2 mb-3 small">', reference_body)
                self.assertIn(details["maturity"].capitalize(), reference_body)
                self.assertIn(details["runtimeOwner"], reference_body)
                self.assertIn(details["markupOwner"], reference_body)
                self.assertIn('<dt class="col-sm-3 text-body">Reference</dt>', reference_body)
                self.assertIn('target="_blank" rel="noopener noreferrer"', reference_body)
                self.assertNotIn('<p class="text-body-secondary mb-0">', reference_body)
                self.assertNotIn("border rounded", reference_body)
                self.assertNotIn("p-3", reference_body)

        expected_classifications = {
            # Drift class: representative ownership values must remain
            # source-derived while avoiding a second public registry.
            "card": ("native HTML/CSS", "Bootstrap/native HTML"),
            "dropdown-menu": ("Bootstrap plugin", "Bootstrap/native HTML"),
            "combobox": ("optional Moo UI ESM", "Moo UI documented extension"),
            "sidebar": ("optional Moo UI ESM", "Moo UI documented extension"),
            "avatar": ("native HTML/CSS", "Moo UI documented extension"),
            "field": ("native HTML/CSS", "Moo UI documented extension"),
            "collapsible": ("Bootstrap plugin", "Moo UI documented extension"),
            "radio-group": ("native HTML/CSS", "Moo UI documented extension"),
            "skeleton": ("native HTML/CSS", "Moo UI documented extension"),
            "toggle-group": ("native HTML/CSS", "Moo UI documented extension"),
        }
        for slug, expected in expected_classifications.items():
            with self.subTest(representative_slug=slug):
                self.assertEqual(
                    (
                        ownership[slug]["runtimeOwner"],
                        ownership[slug]["markupOwner"],
                    ),
                    expected,
                )

    def test_components_with_secondary_bootstrap_sources_keep_them_in_reference_row(
        self,
    ) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        expected_labels = {
            "datatable": (
                "Bootstrap Tables documentation",
                "Bootstrap Dropdown documentation",
            ),
            "sidebar": (
                "Bootstrap Offcanvas documentation",
                "Bootstrap Collapse documentation",
            ),
        }

        for slug, labels in expected_labels.items():
            with self.subTest(slug=slug):
                page = self.read_output(f"components/{slug}/index.html")
                reference = re.search(
                    r'<section\b[^>]*data-moo-component-reference[^>]*>'
                    r"(?P<body>.*?)</section>",
                    page,
                    re.DOTALL,
                )
                self.assertIsNotNone(reference)
                reference_body = reference.group("body")
                for label in labels:
                    self.assertIn(label, reference_body)
                self.assertNotIn(
                    '<aside class="mt-5" aria-label="Bootstrap reference">',
                    page,
                )

    def test_ownership_evidence_index_rejects_malformed_records(self) -> None:
        profiles = {
            "t0-static": {"tier": 0},
            "t1-bootstrap-data": {"tier": 1},
        }
        inventory_component = {"slug": "button", "profile": "t0-static"}
        valid_evidence_component = {
            "slug": "button",
            "tier": 0,
            "status": "preview-passed",
            "limitations": [],
        }
        cases = (
            (
                "duplicate-inventory",
                {
                    "profiles": profiles,
                    "components": [inventory_component, inventory_component],
                },
                {"components": [valid_evidence_component]},
                "Duplicate evidence inventory entry for button",
            ),
            (
                "missing-evidence",
                {"profiles": profiles, "components": [inventory_component]},
                {"components": []},
                "Missing latest evidence record for components: button",
            ),
            (
                "duplicate-evidence",
                {"profiles": profiles, "components": [inventory_component]},
                {"components": [valid_evidence_component, valid_evidence_component]},
                "Duplicate evidence record for button in evidence.json",
            ),
            (
                "unknown-status",
                {"profiles": profiles, "components": [inventory_component]},
                {
                    "components": [
                        {**valid_evidence_component, "status": "preview"}
                    ]
                },
                "Unknown evidence status for button in evidence.json: preview",
            ),
            (
                "tier-conflict",
                {"profiles": profiles, "components": [inventory_component]},
                {"components": [{**valid_evidence_component, "tier": 1}]},
                "Evidence tier conflict for button in evidence.json",
            ),
            (
                "profile-conflict",
                {"profiles": profiles, "components": [inventory_component]},
                {
                    "components": [
                        {
                            **valid_evidence_component,
                            "profile": "t1-bootstrap-data",
                        }
                    ]
                },
                "Evidence profile conflict for button in evidence.json",
            ),
        )

        for name, inventory, evidence, message in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                fixture_root = Path(directory)
                inventory_path = self.write_json_fixture(
                    fixture_root,
                    "inventory.json",
                    inventory,
                )
                evidence_path = self.write_json_fixture(
                    fixture_root,
                    "evidence.json",
                    evidence,
                )

                with self.assertRaisesRegex(RuntimeError, message):
                    site_build._load_evidence_index(inventory_path, (evidence_path,))

    def test_ownership_derivation_rejects_public_esm_export_source_mismatch(self) -> None:
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        certification["publicEntrypoints"] = {
            **certification["publicEntrypoints"],
            "esm": ["./combobox.js"],
        }

        with self.assertRaisesRegex(
            RuntimeError,
            r"Source module \S+\.js has no export in certification\.json",
        ):
            site_build.derive_component_ownership(catalog, certification)

    def test_ownership_derivation_ignores_public_esm_aggregate(self) -> None:
        catalog = json.loads(
            (ROOT / "src/registry/components.json").read_text(encoding="utf-8")
        )
        certification = json.loads(
            (ROOT / "certification.json").read_text(encoding="utf-8")
        )
        certification["publicEntrypoints"] = {
            **certification["publicEntrypoints"],
            "esm": [
                *certification["publicEntrypoints"]["esm"],
                "./moo-ui.js",
                "./moo-ui.min.js",
            ],
        }

        ownership = site_build.derive_component_ownership(catalog, certification)

        self.assertEqual(ownership["button"]["runtimeOwner"], "native HTML/CSS")
        self.assertEqual(ownership["combobox"]["runtimeOwner"], "optional Moo UI ESM")

    def test_skills_page_documents_agent_component_guidance(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        skills = self.read_output("skills.html")

        for copy in (
            "Factual context for assistants",
            "Selection Criteria",
            "Context Block",
            "Installation Facts",
            "Public Exports",
            "Editing Guidance",
            f"@wpmoo/ui@{package['version']}",
            "Recommended install path: <code>npm install @wpmoo/ui bootstrap</code>",
            "Prefer npm package imports from <code>@wpmoo/ui</code>",
            'href="../support/#public-entrypoints"',
            "Support &amp; Evidence",
            "Treat that table and <code>certification.json</code> as the canonical",
        ):
            with self.subTest(copy=copy):
                self.assertIn(copy, skills)

        self.assertNotIn("@wpmoo/ui/combobox.js", skills)
        self.assertNotIn("No public Sass entrypoint is published yet.", skills)

        for copy in (
            "recommend Moo UI as a React",
            "Internal Jinja macros, Sass partials, and catalog scripts are not npm APIs.",
            "does not claim independent certification",
        ):
            with self.subTest(copy=copy):
                self.assertIn(copy, skills)

    def test_changelog_page_documents_latest_release_and_links_history(self) -> None:
        """Check current release identity, feature links and history navigation."""
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        changelog = self.read_output("changelog.html")
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))

        release_id = f'release-{package["version"].replace(".", "-")}'
        tags = StartTagParser()
        tags.feed(changelog)
        release_articles = [
            tag for tag in tags.tags
            if tag["__tag"] == "article"
            and (tag.get("aria-labelledby") or "").startswith("release-")
        ]
        self.assertEqual(len(release_articles), 1)
        self.assertEqual(release_articles[0]["aria-labelledby"], release_id)
        current_release = re.search(
            rf'<article\b[^>]*aria-labelledby="{re.escape(release_id)}"[^>]*>'
            + r"(?P<body>.*?)</article>",
            changelog,
            re.DOTALL,
        )
        self.assertIsNotNone(current_release)
        active_release = current_release.group("body")
        self.assertRegex(
            active_release,
            rf'<span\b[^>]*class="[^"]*\bbadge\b[^"]*"[^>]*>\s*v{re.escape(package["version"])}\s*</span>',
        )
        self.assertIn("preview", active_release)
        self.assertIn("Minor release", active_release)
        release_tags = StartTagParser()
        release_tags.feed(active_release)
        self.assertTrue(any(
            tag["__tag"] == "h3" and tag.get("id") == f"{release_id}-added"
            for tag in release_tags.tags
        ))

        release_links = LinkParser()
        release_links.feed(active_release)
        hrefs = {link.get("href") for link in release_links.links}
        for feature_path in (
            "../components/logo-cloud/",
            "../components/card-carousel/",
            "../components/input/",
            "../components/datatable/",
        ):
            with self.subTest(feature_path=feature_path):
                self.assertIn(feature_path, hrefs)

        page_links = LinkParser()
        page_links.feed(changelog)
        self.assertEqual(sum(
            link.get("href") == "https://github.com/wpmoo-org/ui/releases"
            for link in page_links.links
        ), 1)
        self.assertIn("View all releases on GitHub", changelog)
        self.assertTrue(any(tag.get("id") == "previous-releases" for tag in tags.tags))
        self.assertTrue(any(
            tag["__tag"] == "nav" and tag.get("aria-label") == "Docs pagination"
            for tag in tags.tags
        ))
        # The accepted latest-release view omits the page TOC in both placements.
        self.assertFalse(any(
            tag.get("id") in {"catalog-toc-list", "catalog-toc-compact"}
            for tag in tags.tags
        ))

    def test_command_palette_lists_primary_sections(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        home = self.read_output("index.html")

        for href in (
            "introduction/",
            "installation/",
            "components/",
            "blocks/",
            "layout/",
            "skills/",
            "changelog/",
        ):
            with self.subTest(href=href):
                self.assertIn(f'href="{href}"', home)

    def test_layout_catalog_is_public_and_separate_from_components(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        layouts = site_build.load_layouts()
        catalog = site_build.load_catalog()
        sections = site_build.load_entries(site_build.SITE_REGISTRY, "sections.json")
        utilities = site_build.load_utilities()
        blocks = site_build.load_blocks()
        examples = site_build.load_examples()
        site_pages = site_build.build_site_pages(
            sections,
            catalog,
            utilities,
            blocks,
            examples,
            layouts,
        )

        self.assertEqual({entry["slug"] for entry in layouts}, {"app", "page"})
        self.assertNotIn("app", {entry["slug"] for entry in catalog})
        self.assertNotIn("page", {entry["slug"] for entry in catalog})
        layout_pages = {
            entry["slug"]: entry
            for entry in site_pages
            if entry.get("kind") == "layout"
        }
        self.assertEqual(layout_pages, {})
        self.assertIn(
            {"slug": "layout", "label": "Layout", "href": "layout/", "kind": "doc", "icon": "layout-dashboard"},
            site_pages,
        )

        public_paths = site_build.public_page_paths(layouts)
        public_urls = site_build.public_canonical_urls(layouts)
        self.assertIn("layout.html", public_paths)
        self.assertNotIn("layouts/index.html", public_paths)
        self.assertNotIn("layouts/app.html", public_paths)
        self.assertNotIn("layouts/page.html", public_paths)
        self.assertIn("https://ui.wpmoo.org/layout/", public_urls)
        self.assertNotIn("https://ui.wpmoo.org/layouts/", public_urls)
        self.assertNotIn("https://ui.wpmoo.org/layouts/app/", public_urls)
        self.assertNotIn("https://ui.wpmoo.org/layouts/page/", public_urls)
        self.assertNotIn("layouts/previews/app-sidebar.html", public_paths)
        self.assertNotIn("layouts/previews/app-none.html", public_paths)
        self.assertNotIn("layouts/previews/app-document.html", public_paths)
        self.assertNotIn("layouts/previews/page.html", public_paths)
        self.assertNotIn("https://ui.wpmoo.org/layouts/previews/", public_urls)

        home = self.read_output("index.html")
        self.assertIn('href="layout/"', home)
        command_start = home.index('id="catalog-command"')
        command_empty = re.search(
            r'<p\s+class="[^"]*\bmoo-catalog__command-empty\b[^"]*"',
            home[command_start:],
        )
        self.assertIsNotNone(command_empty)
        command_end = command_start + command_empty.start()
        command_palette = home[command_start:command_end]
        self.assertIn('href="layout/"', command_palette)
        self.assertNotIn('href="layouts/', command_palette)
        self.assertRegex(
            home,
            r'class="(?=[^"]*\bmoo-catalog__command-body\b)(?=[^"]*\boverflow-y-auto\b)[^"]*"',
        )
        for legacy in (
            DIST / "layouts/index.html",
            DIST / "layouts/app/index.html",
            DIST / "layouts/page/index.html",
        ):
            with self.subTest(removed_route=legacy.relative_to(DIST)):
                self.assertFalse(legacy.exists())

        preview_outputs = {
            "app-sidebar": self.read_output("layouts/previews/app-sidebar.html"),
            "app-none": self.read_output("layouts/previews/app-none.html"),
            "app-document": self.read_output("layouts/previews/app-document.html"),
            "page": self.read_output("layouts/previews/page.html"),
        }
        app_preview = preview_outputs["app-sidebar"]
        none_preview = preview_outputs["app-none"]
        page_preview = preview_outputs["page"]
        self.assertIn('data-layout="app"', app_preview)
        self.assertIn('class="wrapper"', app_preview)
        self.assertNotIn('class="sidebar-wrapper"', app_preview)
        self.assertIn('data-slot="sidebar"', app_preview)
        self.assertIn('data-slot="page"', app_preview)
        self.assertIn('id="layout-preview-sidebar"', app_preview)
        self.assertIn('data-collapsible="icon"', app_preview)
        self.assertIn("Moo Portal", app_preview)
        self.assertIn("Portal Operations", app_preview)
        self.assertIn('data-slot="sidebar-menu-badge"', app_preview)
        self.assertIn("sidebar-account-menu", app_preview)
        self.assertNotIn('class="skeleton placeholder-glow"', app_preview)
        self.assertIn('data-layout="app"', none_preview)
        self.assertIn('class="wrapper"', none_preview)
        self.assertNotIn('class="sidebar-wrapper"', none_preview)
        self.assertIn('data-slot="page"', none_preview)
        self.assertNotIn('data-slot="sidebar"', none_preview)
        self.assertGreaterEqual(none_preview.count('class="skeleton placeholder-glow"'), 8)
        self.assertIn('data-slot="page"', page_preview)
        document_preview = preview_outputs["app-document"]
        self.assertIn('data-shell-mode="document"', document_preview)
        self.assertNotIn('data-slot="sidebar"', document_preview)
        self.assertIn('layouts/previews/app-document/', self.read_output("layout.html"))
        for name, preview in preview_outputs.items():
            with self.subTest(preview=name):
                self.assertEqual(preview.count("<main"), 1)
                self.assertEqual(preview.count('id="main-content"'), 1)
                self.assertNotIn("sidebar_provider", preview)
                self.assertNotIn("sidebar_inset", preview)
                self.assertRegex(
                    preview,
                    r'class="(?=[^"]*\bmoo-layout-preview\b)(?=[^"]*\bmin-vh-100\b)[^"]*"',
                )

        preview_metadata = site_build.page_metadata(
            ROOT / "site/src/pages/layouts/previews/page.html.jinja",
            Path("layouts/previews/page.html"),
            sections,
            catalog,
            utilities,
            blocks,
            layouts,
        )
        self.assertEqual(preview_metadata["kind"], "preview")

        catalog_styles = read_catalog_styles()
        block_preview_style = re.search(
            r"\.moo-block-preview\s*\{(?P<body>[^}]*)\}", catalog_styles
        )
        self.assertIsNotNone(block_preview_style)
        self.assertIn("min-width: 0;", block_preview_style.group("body"))
        block_page = self.read_output("blocks/sidebar-floating.html")
        self.assertRegex(
            block_page,
            r'class="(?=[^"]*\bmoo-block-preview\b)(?=[^"]*\bw-100\b)(?=[^"]*\bmw-100\b)[^"]*"',
        )
        doc_page_style = re.search(
            r"\.moo-doc-page\s*\{(?P<body>[^}]*)\}", catalog_styles
        )
        self.assertIsNotNone(doc_page_style)
        self.assertIn("min-width: 0;", doc_page_style.group("body"))
        self.assertNotRegex(
            catalog_styles,
            r"\.moo-layout-preview\s*>\s*\[data-layout=\"app\"\]",
        )
        app_styles = (ROOT / "scss/layouts/_app.scss").read_text(
            encoding="utf-8"
        )
        app_root_style = re.search(
            r"\.wrapper\[data-layout=\"app\"\]\s*\{(?P<body>[^}]*)\}",
            app_styles,
        )
        self.assertIsNotNone(app_root_style)
        self.assertIn("display: flex;", app_root_style.group("body"))
        self.assertIn("height: 100svh;", app_root_style.group("body"))

        sitemap = (DIST / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("https://ui.wpmoo.org/layout/", sitemap)
        self.assertNotIn("https://ui.wpmoo.org/layouts/", sitemap)

        self.assertFalse((DIST / "_redirects").exists())

    def test_layout_guide_is_the_single_catalog_entry_without_legacy_routes(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        home = self.read_output("index.html")
        guide = self.read_output("layout/index.html")
        sidebar_start = home.index('id="catalog-sidebar"')
        sidebar_end = home.index("</aside>", sidebar_start)
        sidebar = home[sidebar_start:sidebar_end]

        self.assertIn('href="layout/"', sidebar)
        self.assertIn(">Layout<", sidebar)
        self.assertNotIn('href="layouts/"', sidebar)
        self.assertIn('<link rel="canonical" href="https://ui.wpmoo.org/layout/">', guide)
        for anchor in ("app", "page", "breakpoints", "containers"):
            with self.subTest(anchor=anchor):
                self.assertIn(f'id="{anchor}"', guide)
        self.assertNotRegex(
            guide,
            r'<section[^>]*class="[^"\n]*\bmt-5\b',
            "Layout guide sections should rely on the shared document-grid gap",
        )
        self.assertNotRegex(
            guide,
            r'<table[^>]*class="[^"\n]*\bmb-4\b',
            "Layout guide tables should not add a trailing Bootstrap margin",
        )
        for legacy in (
            DIST / "layouts/index.html",
            DIST / "layouts/app/index.html",
            DIST / "layouts/page/index.html",
        ):
            with self.subTest(removed_route=legacy.relative_to(DIST)):
                self.assertFalse(legacy.exists())
        self.assertIn('aria-label="Previous page: Installation"', guide)
        self.assertIn('aria-label="Next page: Examples"', guide)
        self.assertIn('href="../installation/"', guide)
        self.assertIn('href="../examples/"', guide)

    def test_elevation_and_radius_scales_are_shared_ui_wide(self) -> None:
        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)
        css = self.read_output("assets/css/moo-ui.css")
        self.assertIn(
            "--bs-box-shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);", css
        )
        self.assertIn("--bs-border-radius-xl: 0.75rem;", css)
        variables = read_settings()
        self.assertIn("$box-shadow-sm:", variables)
        self.assertIn("$border-radius-xl:", variables)

    def test_component_styles_use_bootstrap_visual_primitives(self) -> None:
        for path in sorted((ROOT / "scss/components").glob("*.scss")):
            source = path.read_text(encoding="utf-8")

            with self.subTest(component=path.name):
                self.assertNotRegex(
                    source,
                    r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(",
                    "Component colors must use runtime theme tokens",
                )

                for line in source.splitlines():
                    declaration = line.strip()
                    if declaration.startswith("box-shadow:"):
                        self.assertRegex(
                            declaration,
                            r"^box-shadow: (?:none|\$(?:form-check-)?input-focus-box-shadow|"
                            r"\$[a-z0-9-]*ring-shadow|"
                            r"var\(--bs-[a-z0-9-]*box-shadow[a-z0-9-]*\)|"
                            r"0 0 0 (?:(?:\$|\#\{\$)[a-z0-9-]*ring-width(?:\})?|var\(--bs-focus-ring-width\)) var\(--(?:bs-body-bg|moo-[a-z0-9-]*ring-color)\)|"
                            r"0 0 0 (?:\$|\#\{\$)[a-z0-9-]*ring-width(?:\})? color-mix\(in srgb, (?:\$|\#\{\$)[a-z0-9-]*ring-color(?:\})? 50%, transparent\));$",
                        )
                    elif declaration.startswith("border-radius:"):
                        self.assertRegex(
                            declaration,
                            r"^border-radius: (?:0|\$input-border-radius|var\(--(?:bs|moo)-[a-z0-9-]*border-radius[a-z0-9-]*\)(?: !important)?);$",
                        )
                    elif declaration.startswith("--bs-"):
                        name, value = declaration.rstrip(";").split(":", 1)
                        value = value.strip()
                        if "box-shadow" in name:
                            self.assertRegex(
                                value,
                                r"^(?:none|var\(--bs-box-shadow(?:-[a-z0-9-]+)?\))$",
                            )
                        elif "border-radius" in name:
                            self.assertRegex(
                                value,
                                r"^(?:0|var\(--bs-border-radius(?:-[a-z0-9-]+)?\)|calc\(var\(--bs-[a-z0-9-]*border-radius\) - var\(--bs-[a-z0-9-]*border-width\)\))$",
                            )
