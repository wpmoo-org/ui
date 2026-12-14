from __future__ import annotations

import json
import re

from build import create_environment
from tests.helpers import DIST, ROOT, CatalogTestCase


COMPONENT = ROOT / "src/components/dropdown_menu.html.jinja"
PAGE = ROOT / "site/src/pages/components/dropdown-menu.html.jinja"


class DropdownMenuTests(CatalogTestCase):
    def render_template(self, source: str) -> str:
        self.assertTrue(COMPONENT.is_file(), "Dropdown Menu macro is not implemented")
        template = create_environment().from_string(source)
        return " ".join(template.render().split())

    def test_dropdown_wraps_bootstrap_trigger_and_menu(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown("Actions", align="end") %}'
            '{{ dropdown_item("Open", icon="folder-open", shortcut="⌘O") }}'
            '{{ dropdown_item("Delete", destructive=true) }}'
            "{% endcall %}"
        )

        self.assertIn('<div class="dropdown">', output)
        self.assertIn(
            '<button class="btn btn-outline-secondary" '
            'type="button" data-bs-toggle="dropdown" aria-expanded="false">',
            output,
        )
        self.assertIn('<ul class="dropdown-menu dropdown-menu-end">', output)
        self.assertIn('class="dropdown-item"', output)
        self.assertRegex(
            output,
            r'<button(?=[^>]*\sclass="dropdown-item"(?:\s|>))'
            r'(?=[^>]*\stype="button"(?:\s|>))'
            r'(?=[^>]*\sdata-variant="destructive"(?:\s|>))[^>]*>',
        )
        self.assertIn('data-icon="inline-start"', output)
        self.assertIn('<span class="ms-auto small text-body-secondary">⌘O</span>', output)

    def test_dropdown_auto_close_passes_through_to_the_trigger_button(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown("Actions", auto_close="outside") %}'
            '{{ dropdown_item("Open") }}'
            "{% endcall %}"
        )
        self.assertIn('data-bs-auto-close="outside"', output)

        default_output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown("Actions") %}'
            '{{ dropdown_item("Open") }}'
            "{% endcall %}"
        )
        self.assertNotIn("data-bs-auto-close", default_output)

    def test_dropdown_offset_passes_through_to_the_trigger_button(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown("Actions", offset="0,8") %}'
            '{{ dropdown_item("Open") }}'
            "{% endcall %}"
        )

        self.assertIn('data-bs-offset="0,8"', output)

    def test_dropdown_caret_is_explicit(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown("Actions", caret=true) %}'
            '{{ dropdown_item("Open") }}'
            "{% endcall %}"
        )

        self.assertIn("dropdown-toggle", output)

    def test_dropdown_keeps_positional_extra_class_compatibility(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown("Actions", "outline", "end", "my-menu") %}'
            '{{ dropdown_item("Open") }}'
            "{% endcall %}"
        )

        self.assertIn('<div class="dropdown my-menu">', output)
        self.assertIn('<ul class="dropdown-menu dropdown-menu-end">', output)
        self.assertNotIn("dropdown-toggle", output)

    def test_dropdown_menu_and_items_support_owned_extra_classes(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_menu, dropdown_item, dropdown_divider %}'
            '{% call dropdown_menu(extra_class="sidebar-account-menu") %}'
            '{{ dropdown_item("Account", icon="badge-check", extra_class="sidebar-account-menu__item") }}'
            '{{ dropdown_divider(extra_class="sidebar-account-menu__divider") }}'
            "{% endcall %}"
        )

        self.assertIn('<ul class="dropdown-menu sidebar-account-menu">', output)
        self.assertIn(
            'class="dropdown-item sidebar-account-menu__item"',
            output,
        )
        self.assertIn(
            'class="dropdown-divider sidebar-account-menu__divider"',
            output,
        )

    def test_dropdown_identity_composes_avatar_and_optional_email(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_identity %}'
            '{{ dropdown_identity("Moo Admin", email="admin@example.com", initials="MA") }}'
        )

        self.assertIn('<li class="sidebar-account-menu__header">', output)
        self.assertIn(
            '<span class="avatar sidebar-avatar" role="img" aria-label="Moo Admin">',
            output,
        )
        self.assertIn('<span class="avatar-fallback">MA</span>', output)
        self.assertIn('<span class="sidebar-account-menu__identity">', output)
        self.assertIn('<span class="sidebar-account-menu__name">Moo Admin</span>', output)
        self.assertIn(
            '<span class="sidebar-account-menu__email">admin@example.com</span>',
            output,
        )

    def test_dropdown_identity_supports_image_and_escapes_identity_copy(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_identity %}'
            '{{ dropdown_identity("<Admin>", email="admin@example.com & co", '
            'src="/avatar.webp", alt="Admin photo") }}'
        )

        self.assertIn('class="avatar avatar--has-image sidebar-avatar"', output)
        self.assertIn('src="/avatar.webp" alt="Admin photo"', output)
        self.assertIn('&lt;Admin&gt;', output)
        self.assertIn('admin@example.com &amp; co', output)
        self.assertNotIn('aria-label="<Admin>"', output)

    def test_dropdown_identity_fails_fast_for_missing_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "Dropdown identity name is required"):
            self.render_template(
                '{% from "components/dropdown_menu.html.jinja" import dropdown_identity %}'
                '{{ dropdown_identity("   ", initials="MA") }}'
            )

    def test_dropdown_disabled_items_use_disabled_foreground_token(self) -> None:
        styles = (ROOT / "scss/components/_dropdown.scss").read_text(encoding="utf-8")

        self.assertIn(
            "--bs-dropdown-link-disabled-color: var(--moo-disabled-foreground);",
            styles,
        )

    def test_dropdown_dividers_reach_menu_edges_with_bootstrap_tokens(self) -> None:
        styles = (ROOT / "scss/components/_dropdown.scss").read_text(encoding="utf-8")

        self.assertIn(".dropdown-menu .dropdown-divider", styles)
        self.assertIn("margin-inline: calc(-1 * var(--bs-dropdown-padding-x));", styles)
        self.assertIn(
            "border-block-start: var(--bs-border-width) solid var(--bs-dropdown-divider-bg);",
            styles,
        )

    def test_identity_trigger_account_menu_keeps_sidebar_width_in_header(self) -> None:
        styles = (ROOT / "scss/components/_dropdown.scss").read_text(encoding="utf-8")

        selector = '[data-identity-trigger="1"] + .dropdown-menu'
        self.assertIn(selector, styles)
        self.assertIn(
            "min-width: var(--moo-dropdown-sidebar-min-width)",
            styles[styles.index(selector):],
        )
        self.assertNotIn("sidebar-account-menu__header", styles)

    def test_dropdown_item_keeps_positional_state_compatibility(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_item %}'
            '{{ dropdown_item("Delete", "", "", false, false, true) }}'
        )

        self.assertRegex(
            output,
            r'<button(?=[^>]*\sclass="dropdown-item"(?:\s|>))'
            r'(?=[^>]*\stype="button"(?:\s|>))'
            r'(?=[^>]*\sdata-variant="destructive"(?:\s|>))[^>]*>',
        )
        self.assertNotIn("ms-auto small", output)

    def test_dropdown_fails_fast_for_unknown_contracts(self) -> None:
        invalid_templates = (
            (
                '{% from "components/dropdown_menu.html.jinja" import dropdown %}'
                '{% call dropdown("Actions", align="middle") %}x{% endcall %}',
                "Unknown dropdown alignment: middle",
            ),
            (
                '{% from "components/dropdown_menu.html.jinja" import dropdown_item %}'
                '{{ dropdown_item("   ") }}',
                "Dropdown item label is required",
            ),
            (
                '{% from "components/dropdown_menu.html.jinja" import dropdown_header %}'
                '{{ dropdown_header("") }}',
                "Dropdown header label is required",
            ),
            (
                '{% from "components/dropdown_menu.html.jinja" import dropdown_item %}'
                '{{ dropdown_item("Acme Inc", icon_box=true) }}',
                "Dropdown item icon_box requires an icon",
            ),
            (
                '{% from "components/dropdown_menu.html.jinja" import dropdown %}'
                '{% call dropdown("Actions", auto_close="maybe") %}x{% endcall %}',
                "Unknown button dropdown_auto_close: maybe",
            ),
        )

        for source, message in invalid_templates:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    self.render_template(source)

    def test_dropdown_item_icon_box_wraps_the_icon_only(self) -> None:
        boxed = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_item %}'
            '{{ dropdown_item("Acme Inc", icon="gallery-vertical-end", icon_box=true, shortcut="⌘1") }}'
        )

        self.assertIn(
            '<span class="dropdown-item__icon-box">', boxed
        )
        self.assertIn('data-icon="inline-start"', boxed)
        self.assertIn('<span class="ms-auto small text-body-secondary">⌘1</span>', boxed)

        plain = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_item %}'
            '{{ dropdown_item("Rename", icon="pencil") }}'
        )

        self.assertNotIn("dropdown-item__icon-box", plain)
        self.assertIn('data-icon="inline-start"', plain)

    def test_dropdown_item_supports_external_link_contract(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_item %}'
            '{{ dropdown_item("Open", href="https://example.com", icon="external-link", target="_blank", rel="noopener noreferrer") }}'
        )

        self.assertIn('href="https://example.com"', output)
        self.assertIn('target="_blank"', output)
        self.assertIn('rel="noopener noreferrer"', output)

    def test_dropdown_toggle_item_uses_bootstrap_button_toggle_contract(self) -> None:
        output = self.render_template(
            '{% from "components/dropdown_menu.html.jinja" import dropdown_toggle_item %}'
            '{{ dropdown_toggle_item("Sidebar", pressed=true, shortcut="⌘S") }}'
        )

        self.assertIn(
            '<button class="dropdown-item dropdown-item-check active" type="button" '
            'data-bs-toggle="button" aria-pressed="true">',
            output,
        )
        self.assertIn('class="dropdown-item-check__indicator"', output)
        self.assertIn('data-icon="inline-start"', output)
        self.assertIn('<span>Sidebar</span>', output)
        self.assertIn('<span class="ms-auto small text-body-secondary">⌘S</span>', output)
        self.assertNotIn("menuitemcheckbox", output)
        self.assertNotIn('role="checkbox"', output)

    def test_nav_link_trigger_needs_an_accessible_name(self) -> None:
        call = (
            '{% from "components/dropdown_menu.html.jinja" import dropdown, dropdown_item %}'
            '{% call dropdown(LABEL, trigger="nav-link"ARIA) %}{{ dropdown_item("A") }}{% endcall %}'
        )
        with self.assertRaisesRegex(ValueError, "needs a label or aria_label"):
            self.render_template(call.replace("LABEL", '"  "').replace("ARIA", ""))
        named = self.render_template(call.replace("LABEL", '""').replace("ARIA", ', aria_label="More"'))
        self.assertIn('aria-label="More"', named)

    def test_dropdown_toggle_item_fails_fast_for_missing_label(self) -> None:
        with self.assertRaisesRegex(ValueError, "Dropdown toggle item label is required"):
            self.render_template(
                '{% from "components/dropdown_menu.html.jinja" import dropdown_toggle_item %}'
                '{{ dropdown_toggle_item("   ") }}'
            )
