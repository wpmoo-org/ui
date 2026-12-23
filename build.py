#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import textwrap
import time
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

import sass
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from scripts.style_comments import space_css_comment_blocks, strip_css_non_license_comments

try:
    import fcntl
except ImportError:  # pragma: no cover - POSIX workstation path owns locking.
    fcntl = None


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
SCSS = ROOT / "scss"
SITE = ROOT / "site"
SITE_SCSS = SITE / "scss"
SITE_SRC = SITE / "src"
CORE_REGISTRY = SRC / "registry"
SITE_REGISTRY = SITE_SRC / "registry"
CERTIFICATION = SRC / "certification"
CERTIFICATION_FIXTURES = ROOT / "tests/fixtures/certification"
PAGES = SITE_SRC / "pages"
SITE_STATIC = SITE / "static"
PACKAGE_DIST = ROOT / "dist"
SITE_DIST = ROOT / "site-dist"
SITE_PUBLIC = SITE / "public"
LLMS_TXT = SITE_PUBLIC / "llms.txt"
PAGE_DATES = SITE_REGISTRY / "page-dates.json"
SITE_ROOT_ASSETS = tuple(
    SITE_PUBLIC / name
    for name in (
        "favicon.svg",
        "favicon.ico",
        "apple-touch-icon.png",
        "icon-192.png",
        "icon-512.png",
        "site.webmanifest",
        "_headers",
        "sitemap.xsl",
    )
)
BOOTSTRAP = ROOT / "vendor/bootstrap"
GEIST = ROOT / "vendor/geist"
LUCIDE_ICONS = SRC / "icons/lucide-icons.json"
JS_COMPONENTS = SRC / "js/components"
JS_ROOT = SRC / "js"
STATE_PATH = JS_ROOT / "state.js"
JS_CATALOG = SITE_SRC / "js/catalog"
CATALOG_STATE_MODULES = ("catalog-theme-state", "catalog-direction-state")
CORE_CSS_OUTPUTS = ("moo-ui.css", "moo-ui.min.css", "moo.css", "moo.min.css")
CORE_JS_MODULES = (
    "password-requirements.js",
    "floating-panel.js",
    "image-gallery.js",
    "image-note.js",
    "card-carousel.js",
    "consent.js",
    "overlay-scrollbar.js",
    "combobox.js",
    "context-menu.js",
    "slider.js",
    "toc.js",
    "table-of-contents.js",
)
BUNDLED_JS_MODULES = (
    "chart.js",
    "datepicker.js",
    "sidebar.js",
    "datatable.js",
    "sheet.js",
)
# Keep the published package inventory stable: only component entrypoints that
# already publish minified variants produce them in dist/js. Sidebar and
# DataTable are bundled so their internal imports resolve, but retain their
# existing unminified public filenames.
MINIFIED_BUNDLED_JS_MODULES = ("chart.js", "datepicker.js")
PRESERVE_BUNDLED_CONSTRUCTOR_NAMES = {"sidebar.js", "datatable.js"}
AGGREGATE_JS_MODULES = ("moo-ui.js",)
PUBLIC_ESM_AGGREGATE_MODULES = {"moo-ui", "moo-ui.min"}
PACKAGE_MANIFEST = ROOT / "package.json"
PACKAGE_VERSION = json.loads(PACKAGE_MANIFEST.read_text(encoding="utf-8"))["version"]
CODEPEN_CDN_VERSION = "latest"
RELEASE_MANIFEST_PATH = PACKAGE_DIST / "release-manifest.json"
RELEASE_ARTIFACTS = (
    ("./moo.css", "dist/assets/css/moo.css"),
    ("./moo-ui.css", "dist/assets/css/moo-ui.css"),
    ("./state.js", "dist/js/state.js"),
)
MOO_UI_URL = "https://wpmoo.org/"
MOO_UI_LICENSE_URL = "https://github.com/wpmoo-org/ui/blob/main/LICENSE"
THEME_BUILDER_FIRST_PAINT_TIMEOUT_SECONDS = 10
EVIDENCE_FILES = (
    "pilot-evidence.json",
    "phase-1-evidence.json",
    "phase-2-evidence.json",
    "phase-3-evidence.json",
    "rc-3-evidence.json",
    "2026-10-07-table-of-contents-evidence.json",
    "2026-10-09-empty-evidence.json",
    "2026-11-08-item-evidence.json",
    "2026-12-22-image-note-evidence.json",
    "2026-12-23-logo-cloud-evidence.json",
    "2026-12-23-card-carousel-evidence.json",
)
ACCEPTED_COMPONENT_EVIDENCE_STATUSES = {
    "preview-passed",
    "backfill-passed",
}
COMPONENT_EVIDENCE_STATUSES = ACCEPTED_COMPONENT_EVIDENCE_STATUSES | {"source-checked"}
BOOTSTRAP_JS_EVIDENCE_FRAGMENT = "js/src/"
# Ownership matrix rules:
# - runtimeOwner is derived from explicit Bootstrap JS evidence or public Moo
#   ESM exports that also exist under src/js/components.
# - markupOwner defaults to Bootstrap/native HTML. Components in this table add
#   Moo-owned public selectors, attributes, or composition contracts on top of
#   Bootstrap/native markup; the source path is the reviewable citation.
MOO_MARKUP_EXTENSION_SOURCES = {
    "alert-dialog": "src/components/alert_dialog.html.jinja",
    "avatar": "src/components/avatar.html.jinja",
    "button": "src/components/button.html.jinja",
    "chart": "src/components/chart.html.jinja",
    "collapsible": "src/components/collapsible.html.jinja",
    "combobox": "src/components/combobox.html.jinja",
    "context-menu": "src/components/context_menu.html.jinja",
    "datatable": "src/components/datatable.html.jinja",
    "datepicker": "src/components/datepicker.html.jinja",
    "field": "src/components/field.html.jinja",
    "empty": "src/components/empty.html.jinja",
    "image-note": "src/components/image_note.html.jinja",
    "logo-cloud": "src/components/logo_cloud.html.jinja",
    "card-carousel": "src/components/card_carousel.html.jinja",
    "form": "src/components/field.html.jinja",
    "menubar": "src/components/menubar.html.jinja",
    "radio-group": "src/components/radio_group.html.jinja",
    "sheet": "src/components/sheet.html.jinja",
    "sidebar": "src/components/sidebar.html.jinja",
    "slider": "src/components/slider.html.jinja",
    "table-of-contents": "src/components/toc.html.jinja",
    "skeleton": "src/components/skeleton.html.jinja",
    "toast": "src/components/toast.html.jinja",
    "toggle-group": "src/components/toggle_group.html.jinja",
}
SOURCE_SNAPSHOT_DIRS = (
    SITE_PUBLIC,
    SITE_SRC,
    SITE_SCSS,
    SITE_STATIC,
    SRC / "components",
    SRC / "layouts",
    JS_COMPONENTS,
    SRC / "icons",
    CORE_REGISTRY,
    CERTIFICATION_FIXTURES,
    SCSS,
)
SOURCE_SNAPSHOT_FILES = (
    JS_ROOT / "moo-ui.js",
    JS_ROOT / "state.js",
    JS_ROOT / "theme-owner.js",
    CERTIFICATION / "layout-evidence.json",
)
BUILD_LOCK = (
    Path(tempfile.gettempdir())
    / f"moo-ui-build-{hashlib.sha256(str(ROOT).encode()).hexdigest()[:16]}.lock"
)
SITE_NAME = "Moo UI"
SITE_ORIGIN = "https://ui.wpmoo.org"
DEFAULT_META_DESCRIPTION = (
    "Moo UI is a Bootstrap 5.3-compatible HTML component system with "
    "Bootstrap markup and a shadcn-like product interface feel."
)
HTML_TOKEN = re.compile(
    r"<!--.*?-->|<![^>]*>|</?[A-Za-z][^>]*?>",
    re.DOTALL,
)
HTML_TAG = re.compile(
    r"(?P<open></?)(?P<name>[A-Za-z][\w:-]*)(?P<attributes>.*?)(?P<close>/?>)",
    re.DOTALL,
)
HTML_ATTRIBUTE = re.compile(
    r"(?P<space>\s+)(?P<name>[^\s=/>]+)"
    r"(?:(?P<equals>\s*=\s*)(?P<value>\"[^\"]*\"|'[^']*'|[^\s>]+))?"
)
JS_TOKEN = re.compile(
    r"(?P<comment>//[^\n]*|/\*.*?\*/)"
    r"|(?P<string>\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
    r"|(?P<word>\b[A-Za-z_$][\w$]*\b)"
    r"|(?P<operator>=>|===|!==|==|!=|<=|>=|\+\+|--|&&|\|\||[=+\-*/%<>!?:])"
    r"|(?P<punctuation>[{}[\]();,.])",
    re.DOTALL,
)
JS_KEYWORDS = frozenset(
    (
        "as",
        "async",
        "await",
        "break",
        "case",
        "catch",
        "class",
        "const",
        "continue",
        "default",
        "do",
        "else",
        "export",
        "extends",
        "finally",
        "for",
        "from",
        "function",
        "if",
        "import",
        "in",
        "let",
        "new",
        "of",
        "return",
        "static",
        "switch",
        "throw",
        "try",
        "var",
        "while",
        "yield",
    )
)
JS_CONSTANTS = frozenset(("false", "null", "true", "undefined"))
CSS_PROPERTY = re.compile(
    r"(?P<space>\s*)(?P<name>-?[_A-Za-z][\w-]*)(?P<tail>\s*)(?=:)"
)
CSS_FUNCTION = re.compile(r"-?[_A-Za-z][\w-]*(?=\()")
CSS_NUMBER = re.compile(r"-?(?:\d*\.)?\d+(?:[A-Za-z%]+)?")
CSS_VARIABLE = re.compile(r"--[_A-Za-z][\w-]*")
CSS_STRING = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", re.DOTALL)
SHELL_TOKEN = re.compile(
    r"(?P<comment>#[^\n]*)"
    r"|(?P<string>\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')"
    r"|(?P<property>(?<!\S)[A-Za-z_][\w]*(?==))"
    r"|(?P<operator>(?<!\S)--?[\w-]+)"
    r"|(?P<word>(?<!\S)(?:\.{1,2}/|/|~|\w)[^\s]*)"
)
PYTHON_TOKEN = re.compile(
    r"(?P<comment>#[^\n]*)"
    r"|(?P<string>\"\"\".*?\"\"\"|'''.*?'''|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
    r"|(?P<function>\b[A-Za-z_]\w*(?=\s*\())"
    r"|(?P<word>\b[A-Za-z_]\w*\b)"
    r"|(?P<operator>==|!=|<=|>=|->|:=|//=|\*\*=|[=+\-*/%<>!&|^~])"
    r"|(?P<punctuation>[{}[\]();,.:])",
    re.DOTALL,
)
PYTHON_KEYWORDS = frozenset(
    (
        "and",
        "as",
        "assert",
        "async",
        "await",
        "break",
        "class",
        "continue",
        "def",
        "del",
        "elif",
        "else",
        "except",
        "finally",
        "for",
        "from",
        "global",
        "if",
        "import",
        "in",
        "is",
        "lambda",
        "nonlocal",
        "not",
        "or",
        "pass",
        "raise",
        "return",
        "try",
        "while",
        "with",
        "yield",
    )
)
PYTHON_CONSTANTS = frozenset(("False", "None", "True"))
VOID_ELEMENTS = {
    "area",
    "base",
    "br",
    "col",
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
}
INLINE_CHILD_ELEMENTS = {
    "a",
    "abbr",
    "b",
    "code",
    "del",
    "em",
    "i",
    "kbd",
    "mark",
    "q",
    "s",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "time",
    "u",
    "var",
}


class MissingCoreOutputsError(RuntimeError):
    """Raised when the docs build is run before the package build."""


def dedent_html(value: object) -> str:
    dedented = textwrap.dedent(str(value)).strip()
    clean_lines = "\n".join(line.rstrip() for line in dedented.splitlines())
    return re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", clean_lines)


def line_numbers(value: object) -> str:
    source = str(value)
    return "\n".join(str(index) for index in range(1, source.count("\n") + 2))


def _inline_element(source: str, match: re.Match[str], tag_name: str, depth: int):
    if tag_name not in {"h1", "h2", "h3", "h4", "h5", "h6", "li", "p"}:
        return None

    closing = re.search(
        rf"</{re.escape(tag_name)}\s*>",
        source[match.end() :],
        re.IGNORECASE,
    )
    if closing is None:
        return None

    body = source[match.end() : match.end() + closing.start()]
    for child in HTML_TOKEN.finditer(body):
        child_match = HTML_TAG.fullmatch(child.group())
        child_name = child_match.group("name").lower() if child_match else ""
        if not child_match or child_name not in INLINE_CHILD_ELEMENTS:
            return None

    if not HTML_TOKEN.search(body):
        return None

    body = re.sub(r"\s+", " ", body).strip()
    close = closing.group()
    rendered = "\n".join(
        (
            f"{'  ' * depth}{match.group()}",
            f"{'  ' * (depth + 1)}{body}",
            f"{'  ' * depth}{close}",
        )
    )
    return rendered, match.end() + closing.end()


def format_html(value: object, *, compact_lucide_icons: bool = True) -> str:
    source = dedent_html(value)
    if compact_lucide_icons:
        source = _compact_lucide_icons(source)
    lines: list[str] = []
    depth = 0
    position = 0
    inline_until = 0

    for match in HTML_TOKEN.finditer(source):
        if match.start() < inline_until:
            continue

        text_content = re.sub(
            r"\s+", " ", source[position : match.start()]
        ).strip()
        if text_content:
            lines.append(f"{'  ' * depth}{text_content}")

        token = textwrap.dedent(match.group()).strip()
        tag_match = HTML_TAG.fullmatch(token)
        is_closing = token.startswith("</")
        tag_name = tag_match.group("name").lower() if tag_match else ""
        is_void = token.endswith("/>") or tag_name in VOID_ELEMENTS
        is_special = token.startswith("<!")

        if is_closing:
            depth = max(0, depth - 1)

        prefix = "  " * depth

        if not is_closing and not is_void and tag_match and "\n" not in token:
            inline_element = _inline_element(source, match, tag_name, depth)
            if inline_element:
                rendered, inline_until = inline_element
                lines.append(rendered)
                position = inline_until
                continue

            inline_close = re.match(
                rf"(?P<text>[^<>]*?)(?P<close></{re.escape(tag_name)}\s*>)",
                source[match.end() :],
                re.IGNORECASE | re.DOTALL,
            )
            if inline_close and inline_close.group("text").strip():
                inline_text = re.sub(
                    r"\s+", " ", inline_close.group("text")
                ).strip()
                lines.append(
                    f"{prefix}{token}{inline_text}{inline_close.group('close')}"
                )
                inline_until = match.end() + inline_close.end()
                position = inline_until
                continue
            if inline_close:
                lines.append(f"{prefix}{token}{inline_close.group('close')}")
                inline_until = match.end() + inline_close.end()
                position = inline_until
                continue

        lines.extend(f"{prefix}{line}" for line in token.splitlines())

        if not is_closing and not is_void and not is_special:
            depth += 1
        position = match.end()

    text_content = re.sub(r"\s+", " ", source[position:]).strip()
    if text_content:
        lines.append(f"{'  ' * depth}{text_content}")

    return "\n".join(lines)


def format_codepen_html(value: object) -> str:
    return format_html(value, compact_lucide_icons=False)


LUCIDE_SVG = re.compile(
    r"<svg\b(?P<attrs>[^>]*)\bdata-icon=\"(?P<position>[^\"]+)\""
    r"(?P<tail>[^>]*)\bdata-lucide=\"(?P<name>[^\"]+)\""
    r"(?P<rest>[^>]*)>.*?</svg>",
    re.IGNORECASE | re.DOTALL,
)


def _compact_lucide_icons(source: str) -> str:
    def replace(match: re.Match[str]) -> str:
        icon_name = match.group("name")
        position = match.group("position")
        return (
            f'<i class="lucide lucide-{icon_name}" '
            f'data-icon="{position}" aria-hidden="true"></i>'
        )

    return LUCIDE_SVG.sub(replace, source)


def _syntax_token(class_name: str, value: str) -> str:
    return f'<span class="token {class_name}">{value}</span>'


def _highlight_html_attributes(value: str) -> str:
    highlighted: list[str] = []
    position = 0
    for match in HTML_ATTRIBUTE.finditer(value):
        highlighted.append(escape(value[position : match.start()]))
        highlighted.append(match.group("space"))
        highlighted.append(
            _syntax_token("attr-name", escape(match.group("name")))
        )
        if match.group("equals") is not None:
            highlighted.append(
                _syntax_token(
                    "punctuation attr-equals",
                    escape(match.group("equals")),
                )
            )
            highlighted.append(
                _syntax_token("attr-value", escape(match.group("value")))
            )
        position = match.end()
    highlighted.append(escape(value[position:]))
    return "".join(highlighted)


def _highlight_html_token(value: str) -> str:
    if value.startswith("<!--"):
        return _syntax_token("comment", escape(value))
    if value.startswith("<!"):
        return _syntax_token("doctype", escape(value))

    match = HTML_TAG.fullmatch(value)
    if match is None:
        return escape(value)

    opening = _syntax_token("punctuation", escape(match.group("open")))
    name = _syntax_token("tag", escape(match.group("name")))
    attributes = _highlight_html_attributes(match.group("attributes"))
    closing = _syntax_token("punctuation", escape(match.group("close")))
    return _syntax_token("tag", f"{opening}{name}{attributes}{closing}")


def _highlight_html_text(value: str, embedded_language: str | None) -> str:
    if embedded_language == "js":
        return _highlight_javascript(value)
    if embedded_language == "css":
        return _highlight_css(value)
    return escape(value)


def highlight_html(value: object) -> Markup:
    source = str(value)
    highlighted: list[str] = []
    position = 0
    embedded_language: str | None = None
    for match in HTML_TOKEN.finditer(source):
        highlighted.append(
            _highlight_html_text(source[position : match.start()], embedded_language)
        )
        token = match.group()
        highlighted.append(_highlight_html_token(token))
        html_match = HTML_TAG.fullmatch(token)
        if html_match is not None:
            tag_name = html_match.group("name").lower()
            is_closing = html_match.group("open").startswith("</")
            is_void = html_match.group("close").startswith("/")
            if tag_name == "script":
                embedded_language = None if is_closing or is_void else "js"
            elif tag_name == "style":
                embedded_language = None if is_closing or is_void else "css"
        position = match.end()
    highlighted.append(_highlight_html_text(source[position:], embedded_language))
    return Markup("".join(highlighted))


def _highlight_javascript(value: str) -> str:
    highlighted: list[str] = []
    position = 0
    for match in JS_TOKEN.finditer(value):
        highlighted.append(escape(value[position : match.start()]))
        kind = match.lastgroup
        token = match.group()
        if kind == "word":
            if token in JS_KEYWORDS:
                highlighted.append(_syntax_token("keyword", escape(token)))
            elif token in JS_CONSTANTS:
                highlighted.append(_syntax_token("constant", escape(token)))
            else:
                highlighted.append(escape(token))
        elif kind in {"comment", "string", "number", "operator", "punctuation"}:
            highlighted.append(_syntax_token(kind, escape(token)))
        else:
            highlighted.append(escape(token))
        position = match.end()
    highlighted.append(escape(value[position:]))
    return "".join(highlighted)


def _highlight_css_selector(value: str) -> str:
    if not value.strip():
        return escape(value)

    match = re.fullmatch(
        r"(?P<lead>\s*)(?P<body>.*?)(?P<trail>\s*)",
        value,
        re.DOTALL,
    )
    if match is None or not match.group("body"):
        return escape(value)

    return (
        escape(match.group("lead"))
        + _syntax_token("selector", escape(match.group("body")))
        + escape(match.group("trail"))
    )


def _highlight_css(value: str) -> str:
    highlighted: list[str] = []
    position = 0
    in_block = False

    while position < len(value):
        if value.startswith("/*", position):
            end = value.find("*/", position + 2)
            end = len(value) if end == -1 else end + 2
            highlighted.append(_syntax_token("comment", escape(value[position:end])))
            position = end
            continue

        string = CSS_STRING.match(value, position)
        if string is not None:
            highlighted.append(_syntax_token("string", escape(string.group())))
            position = string.end()
            continue

        character = value[position]
        if not in_block:
            next_brace = value.find("{", position)
            if next_brace == -1:
                highlighted.append(_highlight_css_selector(value[position:]))
                break
            highlighted.append(_highlight_css_selector(value[position:next_brace]))
            highlighted.append(_syntax_token("punctuation", "{"))
            position = next_brace + 1
            in_block = True
            continue

        if character == "}":
            highlighted.append(_syntax_token("punctuation", "}"))
            position += 1
            in_block = False
            continue

        property_match = CSS_PROPERTY.match(value, position)
        if property_match is not None:
            highlighted.append(escape(property_match.group("space")))
            highlighted.append(
                _syntax_token("property", escape(property_match.group("name")))
            )
            highlighted.append(escape(property_match.group("tail")))
            position = property_match.end()
            continue

        variable = CSS_VARIABLE.match(value, position)
        if variable is not None:
            highlighted.append(_syntax_token("variable", escape(variable.group())))
            position = variable.end()
            continue

        function = CSS_FUNCTION.match(value, position)
        if function is not None:
            highlighted.append(_syntax_token("function", escape(function.group())))
            position = function.end()
            continue

        number = CSS_NUMBER.match(value, position)
        if number is not None:
            highlighted.append(_syntax_token("number", escape(number.group())))
            position = number.end()
            continue

        if character in ":;,()":
            highlighted.append(_syntax_token("punctuation", escape(character)))
        else:
            highlighted.append(escape(character))
        position += 1

    return "".join(highlighted)


def _highlight_shell(value: str) -> str:
    highlighted: list[str] = []
    position = 0
    for match in SHELL_TOKEN.finditer(value):
        highlighted.append(escape(value[position : match.start()]))
        kind = match.lastgroup
        token = match.group()
        if kind == "word":
            highlighted.append(_syntax_token("function", escape(token)))
        elif kind in {"comment", "operator", "property", "string"}:
            highlighted.append(_syntax_token(kind, escape(token)))
        else:
            highlighted.append(escape(token))
        position = match.end()
    highlighted.append(escape(value[position:]))
    return "".join(highlighted)


def _highlight_python(value: str) -> str:
    highlighted: list[str] = []
    position = 0
    for match in PYTHON_TOKEN.finditer(value):
        highlighted.append(escape(value[position : match.start()]))
        kind = match.lastgroup
        token = match.group()
        if kind == "word":
            if token in PYTHON_KEYWORDS:
                highlighted.append(_syntax_token("keyword", escape(token)))
            elif token in PYTHON_CONSTANTS:
                highlighted.append(_syntax_token("constant", escape(token)))
            else:
                highlighted.append(escape(token))
        elif kind == "function":
            if token in PYTHON_KEYWORDS:
                highlighted.append(_syntax_token("keyword", escape(token)))
            elif token in PYTHON_CONSTANTS:
                highlighted.append(_syntax_token("constant", escape(token)))
            else:
                highlighted.append(_syntax_token("function", escape(token)))
        elif kind in {"comment", "number", "operator", "punctuation", "string"}:
            highlighted.append(_syntax_token(kind, escape(token)))
        else:
            highlighted.append(escape(token))
        position = match.end()
    highlighted.append(escape(value[position:]))
    return "".join(highlighted)


def highlight_code(value: object, language: object = "text") -> Markup:
    source = str(value)
    normalized_language = str(language).strip().lower()
    if normalized_language in {"html", "htm", "xml", "svg"}:
        return highlight_html(source)
    if normalized_language in {
        "js",
        "javascript",
        "mjs",
        "cjs",
        "ts",
        "typescript",
    }:
        return Markup(_highlight_javascript(source))
    if normalized_language in {"css", "scss"}:
        return Markup(_highlight_css(source))
    if normalized_language in {"bash", "console", "sh", "shell", "zsh"}:
        return Markup(_highlight_shell(source))
    if normalized_language in {"py", "python"}:
        return Markup(_highlight_python(source))
    return Markup(escape(source))


def slugify(value: object) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return slug or "section"


class TocNode:
    def __init__(
        self,
        tag: str,
        attrs: dict[str, str | None] | None = None,
        parent: "TocNode | None" = None,
    ) -> None:
        self.tag = tag
        self.attrs = attrs or {}
        self.parent = parent
        self.children: list[TocNode] = []
        self.nodes: list[str | TocNode] = []

    def append_child(self, node: "TocNode") -> None:
        self.children.append(node)
        self.nodes.append(node)

    def append_text(self, text: str) -> None:
        self.nodes.append(text)

    def has_class(self, class_name: str) -> bool:
        return class_name in (self.attrs.get("class") or "").split()

    def text_content(self) -> str:
        text = "".join(
            node if isinstance(node, str) else node.text_content()
            for node in self.nodes
        )
        return re.sub(r"\s+", " ", text).strip()


class ComponentTocParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = TocNode("root")
        self.stack = [self.root]
        self.by_id: dict[str, TocNode] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = TocNode(tag, dict(attrs), self.stack[-1])
        self.stack[-1].append_child(node)
        node_id = node.attrs.get("id")
        if node_id and node_id not in self.by_id:
            self.by_id[node_id] = node
        if tag not in VOID_ELEMENTS:
            self.stack.append(node)

    def handle_startendtag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        node = TocNode(tag, dict(attrs), self.stack[-1])
        self.stack[-1].append_child(node)
        node_id = node.attrs.get("id")
        if node_id and node_id not in self.by_id:
            self.by_id[node_id] = node

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data: str) -> None:
        self.stack[-1].append_text(data)

    def component_examples(self) -> TocNode | None:
        pending = list(self.root.children)
        while pending:
            node = pending.pop(0)
            if node.tag == "div" and node.has_class("moo-component-examples"):
                return node
            pending[0:0] = node.children
        return None


def example_toc_items(value: object) -> list[dict[str, str]]:
    parser = ComponentTocParser()
    parser.feed(str(value))
    examples = parser.component_examples()
    if examples is None:
        return []

    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for child in examples.children:
        target_id = None
        title_node = None
        if child.tag == "h2":
            target_id = child.attrs.get("id")
            title_node = child
        elif child.has_class("moo-example"):
            target_id = child.attrs.get("aria-labelledby")
            title_node = parser.by_id.get(target_id or "")

        # A heading may carry a shorter outline label than its visible text.
        label = (
            (title_node.attrs.get("data-toc-label") or title_node.text_content())
            if title_node
            else ""
        )
        if target_id and label and target_id not in seen:
            items.append({"id": target_id, "label": label})
            seen.add(target_id)
    return items


def catalog_toc_items(value: object) -> list[dict[str, str]]:
    parser = ComponentTocParser()
    parser.feed(str(value))
    outline = parser.by_id.get("catalog-toc-list")
    if outline is None:
        return []

    items: list[dict[str, str]] = []
    pending = list(outline.children)
    while pending:
        node = pending.pop(0)
        href = node.attrs.get("href") or ""
        if node.tag == "a" and node.has_class("nav-link") and href.startswith("#"):
            items.append({"id": unquote(href[1:]), "label": node.text_content()})
        pending[0:0] = node.children
    return items


PUBLIC_PAGE_ROUTES = {"components/table-of-contents.html": "components/toc.html"}
PUBLIC_PRETTY_ROUTES = {
    source.removesuffix(".html") + "/": target.removesuffix(".html") + "/"
    for source, target in PUBLIC_PAGE_ROUTES.items()
}


def pretty_url(path: object) -> str:
    value = str(path).strip()
    if value in {"", "index.html", "./"}:
        return "./"
    if value.endswith("/index.html"):
        value = value[: -len("index.html")]
    elif value.endswith(".html"):
        value = value[: -len(".html")] + "/"
    return PUBLIC_PRETTY_ROUTES.get(value, value)


def site_href(path: object, root_path: str = "") -> str:
    value = pretty_url(path)
    if value == "./":
        return root_path or "./"
    return f"{root_path}{value}"


def canonical_url(path: object) -> str:
    value = pretty_url(path)
    if value == "./":
        return "https://ui.wpmoo.org/"
    return f"https://ui.wpmoo.org/{value}"


def pretty_output_path(path: Path) -> Path:
    """Map catalog routes to directory indexes, preserving the root 404 file."""
    path = Path(PUBLIC_PAGE_ROUTES.get(path.as_posix(), path.as_posix()))
    if path == Path("404.html") or path.name == "index.html" or path.suffix != ".html":
        return path
    return path.with_suffix("") / "index.html"


def is_indexable_page(path: Path) -> bool:
    """Return whether a logical catalog page belongs in public discovery."""
    return (
        path != Path("404.html")
        and path.parts[:1] != ("acceptance",)
        and "previews" not in path.parts
    )


def fail(message: str) -> None:
    raise ValueError(message)


def _preview_src(category: str, slug: str, root_path: str) -> str:
    directory = f"assets/images/{category}"
    for extension in ("webp", "png"):
        if (SITE_STATIC / "images" / category / f"{slug}.{extension}").is_file():
            return f"{root_path}{directory}/{slug}.{extension}"
    return f"{root_path}assets/images/placeholder.webp"


def component_preview_src(slug: str, root_path: str) -> str:
    return _preview_src("components", slug, root_path)


def component_preview_absolute_src(slug: str) -> str:
    for extension in ("webp", "png"):
        if (SITE_STATIC / "images" / "components" / f"{slug}.{extension}").is_file():
            return absolute_asset_url(f"assets/images/components/{slug}.{extension}")
    return absolute_asset_url("assets/images/placeholder.webp")


def block_preview_src(slug: str, root_path: str) -> str:
    return _preview_src("blocks", slug, root_path)


def example_preview_src(slug: str, root_path: str) -> str:
    return _preview_src("examples", slug, root_path)


EXAMPLE_JS_IMPORT = (
    'import DataTable from "../../../../src/js/components/datatable.js";'
)


def _example_js_source(module_filename: str, init_call: str) -> str:
    # A page-specific catalog/*.js module (examples-tasks.js,
    # examples-users.js, ...) is the real behavior behind an Examples
    # page's row actions and sheets -- without it a CodePen export only
    # gets the generic Data Table (sort/search/pagination), not working
    # row actions. It can't be linked directly as an external module:
    # ui.wpmoo.org sends no Access-Control-Allow-Origin header, so a
    # cross-origin `import` from a real CodePen pen is blocked by CORS
    # (verified against the live site; unpkg.com, used for DataTable
    # below, does send one). Read from the actual site source (not
    # hand-duplicated here) so the export can't silently drift from
    # what's really shipping; only the relative import needs rewriting
    # to the CDN URL every other codepen_button() call already uses,
    # matching the CodePen stylesheet's live release policy.
    source = (SITE_SRC / "js/catalog" / module_filename).read_text(encoding="utf-8")
    if EXAMPLE_JS_IMPORT not in source:
        fail(f"{module_filename}'s import line changed; update EXAMPLE_JS_IMPORT")
    datatable_url = f"https://unpkg.com/@wpmoo/ui@{CODEPEN_CDN_VERSION}/dist/js/datatable.js"
    source = source.replace(EXAMPLE_JS_IMPORT, "let DataTable;")
    source = source.replace("export function ", "function ")
    if re.search(r"^\s*export\b", source, re.MULTILINE):
        fail(
            f"{module_filename} uses an export form the CodePen rewrite cannot handle"
        )
    return (
        source.rstrip()
        + "\n\nfunction startMooExampleDataTable() {\n"
        + f'  import("{datatable_url}")\n'
        + "    .then((module) => {\n"
        + "      DataTable = module.default;\n"
        + '      document.querySelectorAll(".datatable").forEach((element) => {\n'
        + "        DataTable.getOrCreateInstance(element);\n"
        + "      });\n"
        + f"      {init_call}\n"
        + "    })\n"
        + "    .catch((error) => {\n"
        + '      console.error("Moo UI DataTable failed to load for this CodePen example.", error);\n'
        + "    });\n"
        + "}\n\n"
        + 'if (document.readyState === "loading") {\n'
        + '  document.addEventListener("DOMContentLoaded", startMooExampleDataTable, { once: true });\n'
        + "} else {\n"
        + "  startMooExampleDataTable();\n"
        + "}\n"
    )


def tasks_example_js_source() -> str:
    return _example_js_source("examples-tasks.js", "initExamplesTasks(document);")


def users_example_js_source() -> str:
    return _example_js_source("examples-users.js", "initExamplesUsers(document);")


RELATIVE_LINK = re.compile(r'(href|src)=(["\'])((?:\.\./|\./)[^"\']*)\2')


def absolutize_links(value: object) -> str:
    def repl(match: re.Match[str]) -> str:
        attr, quote, path = match.group(1), match.group(2), match.group(3)
        cleaned = re.sub(r"^(\.\./)+", "", path)
        cleaned = re.sub(r"^\./", "", cleaned)
        return f"{attr}={quote}{SITE_ORIGIN}/{cleaned}{quote}"

    return RELATIVE_LINK.sub(repl, str(value))


def to_json_attr(value: object) -> str:
    return json.dumps(value)


PAGE_META_SET = re.compile(
    r"\{%\s*set\s+(?P<name>page_(?:title|description|image|image_alt|category))\s*=\s*"
    r"(?P<quote>['\"])(?P<value>.*?)(?P=quote)\s*%\}",
    re.DOTALL,
)
PAGE_HEADER_CALL = re.compile(
    r"render_page_header\(\s*(?P<title_quote>['\"])(?P<title>.*?)(?P=title_quote)\s*,\s*"
    r"(?P<description_quote>['\"])(?P<description>.*?)(?P=description_quote)",
    re.DOTALL,
)
TITLE_BLOCK = re.compile(
    r"\{%\s*block\s+title\s*%\}(?P<title>.*?)\{%\s*endblock\s*%\}",
    re.DOTALL,
)


def absolute_asset_url(relative_path: str) -> str:
    return f"{SITE_ORIGIN}/{relative_path.lstrip('/')}"


def seo_image_src(category: str | None = None, slug: str | None = None) -> str:
    if category and slug:
        for extension in ("webp", "png"):
            candidate = SITE_STATIC / "images" / category / f"{slug}.{extension}"
            if candidate.is_file():
                return absolute_asset_url(f"assets/images/{category}/{slug}.{extension}")
    return absolute_asset_url("assets/images/readme-hero.webp")


def _clean_meta_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _strip_site_suffix(title: str) -> str:
    return re.sub(r"\s+[—-]\s+Moo UI$", "", title).strip()


def extract_template_metadata(page: Path) -> dict[str, str]:
    source = page.read_text(encoding="utf-8")
    metadata = {
        match.group("name"): _clean_meta_text(match.group("value"))
        for match in PAGE_META_SET.finditer(source)
    }

    # {% block title %} is the page's authoritative identity (it's also the
    # literal <title> tag), so it must win over render_page_header()'s title
    # argument -- that argument is just what's shown as the on-page H1, which
    # can legitimately differ (e.g. three Settings sub-pages all show
    # "Settings" as their heading but are titled Profile/Account/Appearance).
    title_block = TITLE_BLOCK.search(source)
    if title_block:
        metadata.setdefault(
            "page_title",
            _strip_site_suffix(_clean_meta_text(title_block.group("title"))),
        )

    header = PAGE_HEADER_CALL.search(source)
    if header:
        metadata.setdefault("page_title", _clean_meta_text(header.group("title")))
        metadata.setdefault(
            "page_description",
            _clean_meta_text(header.group("description")),
        )

    return metadata


def _find_entry(entries: list[dict[str, str]], slug: str) -> dict[str, str] | None:
    return next((entry for entry in entries if entry.get("slug") == slug), None)


def _entry_description(entry: dict[str, str] | None) -> str:
    if not entry:
        return DEFAULT_META_DESCRIPTION
    return entry.get("description") or entry.get("summary") or DEFAULT_META_DESCRIPTION


def build_site_pages(
    sections: list[dict[str, str]],
    catalog: list[dict[str, str]],
    utilities: list[dict[str, str]],
    blocks: list[dict[str, str]],
    examples: list[dict[str, str]],
    layouts: list[dict[str, str]],
) -> list[dict[str, str]]:
    def section_page(slug: str) -> dict[str, str] | None:
        section = _find_entry(sections, slug)
        if not section:
            return None
        return {**section, "kind": "doc"}

    def child_pages(
        entries: list[dict[str, str]], section: str, kind: str
    ) -> list[dict[str, str]]:
        return [
            {
                "slug": entry["slug"],
                "label": entry["label"],
                "href": f"{section}/{entry['slug']}/",
                "kind": kind,
            }
            for entry in sorted(entries, key=lambda item: item["label"].lower())
        ]

    pages: list[dict[str, str]] = [
        {"slug": "index", "label": "Home", "href": "index.html", "kind": "doc"}
    ]

    for slug in ("introduction", "installation", "layout"):
        page = section_page(slug)
        if page:
            pages.append(page)

    # Examples pages keep kind "doc" on purpose: the command palette's
    # "Pages" group picks them up without any template-side change.
    if examples:
        pages.append(
            {
                "slug": "examples",
                "label": "Examples",
                "href": "examples/index.html",
                "kind": "doc",
            }
        )
        pages.extend(child_pages(examples, "examples", "doc"))

    components = section_page("components")
    if components:
        pages.append(components)
    pages.extend(child_pages(catalog, "components", "component"))

    blocks_page = section_page("blocks")
    if blocks_page:
        pages.append(blocks_page)
    pages.extend(child_pages(blocks, "blocks", "block"))
    pages.append(
        {
            "slug": "charts",
            "label": "Charts",
            "href": "charts/index.html",
            "kind": "doc",
        }
    )
    pages.append(
        {
            "slug": "utilities",
            "label": "Utilities",
            "href": "utils/index.html",
            "kind": "doc",
        }
    )
    pages.extend(child_pages(utilities, "utils", "utility"))

    for section in sections:
        slug = section.get("slug", "")
        if slug not in {
            "introduction",
            "installation",
            "components",
            "blocks",
            "layouts",
            "layout",
        }:
            pages.append({**section, "kind": "doc"})

    return pages


def structured_data(
    kind: str,
    url: str,
    title: str,
    description: str,
    label: str,
    modified: str = "",
) -> list[dict[str, object]]:
    """Schema.org JSON-LD for the home page and component pages."""
    home = canonical_url("index.html")
    website = {"@type": "WebSite", "name": SITE_NAME, "url": home}
    if kind == "doc" and url == home:
        return [{"@context": "https://schema.org", **website, "description": description}]
    if kind != "component" or not url or not label:
        return []
    article: dict[str, object] = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": title,
        "description": description,
        "url": url,
        "isPartOf": website,
    }
    if modified:
        article["dateModified"] = modified
    return [
        article,
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": home},
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "Components",
                    "item": canonical_url("components/index.html"),
                },
                {"@type": "ListItem", "position": 3, "name": label, "item": url},
            ],
        },
    ]


def page_metadata(
    page: Path,
    logical_relative: Path,
    sections: list[dict[str, str]],
    catalog: list[dict[str, str]],
    utilities: list[dict[str, str]],
    blocks: list[dict[str, str]],
    layouts: list[dict[str, str]],
    guides: dict[str, dict[str, object]] | None = None,
) -> dict[str, object]:
    """Build discovery and social metadata for one rendered catalog page."""
    path = logical_relative.as_posix()
    slug = logical_relative.stem
    kind = "doc"
    entry: dict[str, str] | None = None
    image = seo_image_src()
    canonical_path = path

    if path == "index.html":
        slug = "index"
        entry = {"label": "Moo UI", "description": DEFAULT_META_DESCRIPTION}
    elif path == "404.html":
        kind = "not-found"
    elif path.startswith("components/") and path != "components/index.html":
        kind = "component"
        entry = _find_entry(catalog, slug)
        image = seo_image_src("components", slug)
    elif path == "utils/index.html":
        slug = "utilities"
        entry = {"label": "Utilities"}
    elif path.startswith("utils/"):
        kind = "utility"
        entry = _find_entry(utilities, slug)
        image = seo_image_src("utilities", slug)
    elif path.startswith("blocks/") and path != "blocks/index.html" and "previews" not in path:
        kind = "block"
        entry = _find_entry(blocks, slug)
        image = seo_image_src("blocks", slug)
    elif path.startswith("layouts/previews/"):
        # Layout previews are rendered standalone for the docs iframe, but
        # they are not public catalog documents and must not acquire layout
        # metadata, command-palette entries, or sitemap URLs.
        kind = "preview"
    elif path.startswith("layouts/") and path != "layouts/index.html":
        kind = "layout"
        entry = _find_entry(layouts, slug)
        image = seo_image_src("layouts", slug)
    elif path.startswith("examples/") and path != "examples/index.html":
        # Examples pages can nest a category folder (examples/auth/sign-in);
        # keep that folder in the slug so it matches the registry's slug
        # (see _load_page_registry) instead of colliding with siblings that
        # share a filename across category folders.
        slug = logical_relative.relative_to("examples").with_suffix("").as_posix()
    else:
        normalized_path = pretty_url(path)
        entry = next(
            (section for section in sections if pretty_url(section.get("href", "")) == normalized_path),
            None,
        )
        if entry:
            slug = entry.get("slug", slug)

    template_meta = extract_template_metadata(page)
    guide = (guides or {}).get(slug) if kind == "component" else None
    if guide:
        # A site guide carries search-facing wording; the Core registry
        # keeps the short package description.
        raw_title = str(guide["metaTitle"])
        description = str(guide["metaDescription"])
    elif kind == "component":
        raw_title = (entry or {}).get("label") or template_meta.get("page_title") or SITE_NAME
        description = _entry_description(entry) or template_meta.get("page_description")
    else:
        raw_title = template_meta.get("page_title") or (entry or {}).get("label") or SITE_NAME
        description = template_meta.get("page_description") or _entry_description(entry)
    image = template_meta.get("page_image") or image
    image_alt = template_meta.get("page_image_alt") or f"{raw_title} page preview"
    title = raw_title if raw_title == SITE_NAME or raw_title.endswith("Moo UI") else f"{raw_title} — {SITE_NAME}"
    url = "" if kind == "not-found" else canonical_url(canonical_path)
    indexable = is_indexable_page(logical_relative)

    return {
        "structured_data": structured_data(
            kind if indexable else "",
            url,
            title,
            description,
            (entry or {}).get("label", ""),
            sitemap_lastmod().get(url, ""),
        ),
        "site_name": SITE_NAME,
        "title": title,
        "description": description,
        "url": url,
        "robots": "" if indexable else "noindex, follow",
        "image": image,
        "image_alt": image_alt,
        "type": "website" if kind == "doc" else "article",
        "slug": slug,
        "kind": kind,
    }


def load_lucide_icons() -> dict[str, object]:
    return json.loads(LUCIDE_ICONS.read_text(encoding="utf-8"))


def render_lucide_icon(icon_set: dict[str, object], name: str, position: str) -> Markup:
    icons = icon_set["icons"]
    if not isinstance(icons, dict) or name not in icons:
        raise KeyError(f"Unknown Lucide icon: {name}")

    icon = icons[name]
    if not isinstance(icon, dict):
        raise TypeError(f"Invalid Lucide icon: {name}")

    left = icon.get("left", icon_set.get("left", 0))
    top = icon.get("top", icon_set.get("top", 0))
    width = icon.get("width", icon_set.get("width", 24))
    height = icon.get("height", icon_set.get("height", 24))
    body = icon["body"]
    return Markup(
        "\n".join(
            (
                "<svg",
                f'  data-icon="{escape(position)}"',
                f'  data-lucide="{escape(name)}"',
                f'  viewBox="{left} {top} {width} {height}"',
                '  fill="none"',
                '  stroke="currentColor"',
                '  stroke-width="2"',
                '  stroke-linecap="round"',
                '  stroke-linejoin="round"',
                '  aria-hidden="true"',
                ">",
                f"  {body}",
                "</svg>",
            )
        )
    )


def state_source() -> Markup:
    return Markup(STATE_PATH.read_text(encoding="utf-8"))


def create_environment(icon_renderer=None) -> Environment:
    environment = Environment(
        loader=FileSystemLoader((str(SITE_SRC), str(SRC))),
        autoescape=select_autoescape(("html", "jinja")),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.filters["dedent_html"] = dedent_html
    environment.filters["line_numbers"] = line_numbers
    environment.filters["format_html"] = format_html
    environment.filters["format_codepen_html"] = format_codepen_html
    environment.filters["highlight_code"] = highlight_code
    environment.filters["highlight_html"] = highlight_html
    environment.filters["slugify"] = slugify
    environment.filters["example_toc_items"] = example_toc_items
    environment.filters["catalog_toc_items"] = catalog_toc_items
    environment.filters["absolutize_links"] = absolutize_links
    # A plain json.dumps for CodePen prefill payload fields, deliberately
    # NOT registered as tojson so Jinja's built-in (HTML-safe) tojson stays
    # available for script contexts. Callers pair it with forceescape so
    # embedded HTML stays inert until the browser submits the form field.
    environment.filters["moo_json"] = to_json_attr
    environment.globals["pretty_url"] = pretty_url
    environment.globals["site_href"] = site_href
    environment.globals["canonical_url"] = canonical_url
    environment.globals["fail"] = fail
    environment.globals["acceptance_1_0_slugs"] = json.loads(
        (SITE_REGISTRY / "acceptance-1.0-components.json").read_text(encoding="utf-8")
    )
    environment.globals["component_preview_src"] = component_preview_src
    environment.globals["component_preview_absolute_src"] = component_preview_absolute_src
    environment.globals["block_preview_src"] = block_preview_src
    environment.globals["example_preview_src"] = example_preview_src
    environment.globals["state_source"] = state_source
    environment.globals["tasks_example_js_source"] = tasks_example_js_source
    environment.globals["users_example_js_source"] = users_example_js_source
    icon_set = load_lucide_icons()
    lucide_renderer = lambda name, position: render_lucide_icon(
        icon_set,
        name,
        position,
    )
    if icon_renderer is None:
        icon_renderer = lucide_renderer
    environment.globals["render_icon"] = icon_renderer
    return environment


def theme_builder_first_paint_payload() -> dict[str, object]:
    script = textwrap.dedent(
        """
        import { createThemeBuilderFirstPaintPayload } from "./site/src/js/catalog/theme-builder-schema.js";
        console.log(JSON.stringify(createThemeBuilderFirstPaintPayload()));
        """
    )
    try:
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=THEME_BUILDER_FIRST_PAINT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "Theme Builder first-paint payload generation timed out "
            f"after {THEME_BUILDER_FIRST_PAINT_TIMEOUT_SECONDS} seconds"
        ) from exc
    if result.returncode != 0:
        raise RuntimeError(
            "Theme Builder first-paint payload generation failed:\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )
    try:
        payload = json.loads(result.stdout.splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            "Theme Builder first-paint payload generation returned invalid JSON"
        ) from exc
    if not isinstance(payload, dict):
        raise RuntimeError("Theme Builder first-paint payload must be an object")
    return payload


def _catalog_state_mapping(
    payload: dict[str, object], key: str
) -> dict[str, object]:
    value = payload.get(key)
    if not isinstance(value, dict):
        raise RuntimeError(f"Theme Builder first-paint payload is missing {key}")
    return value


def _catalog_state_options(
    payload: dict[str, object], key: str
) -> list[str]:
    options = _catalog_state_mapping(payload, "options").get(key)
    if not isinstance(options, list) or not all(
        isinstance(option, str) for option in options
    ):
        raise RuntimeError(
            f"Theme Builder first-paint payload has invalid {key} options"
        )
    return options


def _catalog_state_selector(
    *,
    axis: str,
    value: str,
    theme: str | None = None,
) -> str:
    root = (
        f'.moo-ui[data-bs-theme="{theme}"]'
        if theme is not None
        else ".moo-ui[data-bs-theme]"
    )
    attribute = re.sub(r"(?<!^)([A-Z])", r"-\1", axis).lower()
    return (
        f"{root}:where([data-moo-catalog-theme-builder-state]"
        f'[data-moo-catalog-theme-builder-{attribute}={json.dumps(value)}])'
    )


def _catalog_state_rule(
    selector: str,
    tokens: dict[str, object],
    allow_list: frozenset[str],
) -> str:
    declarations = [
        f"  {token}: {value};"
        for token, value in tokens.items()
        if token in allow_list and isinstance(value, str)
    ]
    if not declarations:
        return ""
    return f"{selector} {{\n" + "\n".join(declarations) + "\n}\n"


def catalog_state_css(payload: dict[str, object]) -> str:
    allow_values = payload.get("allowList")
    if not isinstance(allow_values, list) or not all(
        isinstance(token, str) for token in allow_values
    ):
        raise RuntimeError("Theme Builder first-paint payload has no allow-list")
    allow_list = frozenset(allow_values)
    token_groups = _catalog_state_mapping(payload, "tokens")
    rules: list[str] = []

    base_tokens = _catalog_state_mapping(token_groups, "baseColor")
    for base_color in _catalog_state_options(payload, "baseColor"):
        color_tokens = _catalog_state_mapping(base_tokens, base_color)
        for theme in ("light", "dark"):
            tokens = _catalog_state_mapping(color_tokens, theme)
            rule = _catalog_state_rule(
                _catalog_state_selector(
                    axis="baseColor", value=base_color, theme=theme
                ),
                tokens,
                allow_list,
            )
            if rule:
                rules.append(rule)

    for axis in ("themeColor", "chartColor", "radius", "headingFont", "bodyFont"):
        axis_tokens = _catalog_state_mapping(token_groups, axis)
        for value in _catalog_state_options(payload, axis):
            tokens = _catalog_state_mapping(axis_tokens, value)
            rule = _catalog_state_rule(
                _catalog_state_selector(axis=axis, value=value),
                tokens,
                allow_list,
            )
            if rule:
                rules.append(rule)

    sidebar_tokens = _catalog_state_mapping(token_groups, "sidebarAccent")
    defaults = _catalog_state_mapping(payload, "defaults")
    default_theme_color = defaults.get("themeColor")
    for theme_color in _catalog_state_options(payload, "themeColor"):
        if theme_color == default_theme_color:
            continue
        for theme in ("light", "dark"):
            rule = _catalog_state_rule(
                _catalog_state_selector(
                    axis="themeColor", value=theme_color, theme=theme
                ),
                _catalog_state_mapping(sidebar_tokens, theme),
                allow_list,
            )
            if rule:
                rules.append(rule)

    return "/* Generated from theme-builder-schema.js; catalog-only. */\n" + "\n".join(
        rules
    )


def catalog_state_config(payload: dict[str, object]) -> dict[str, object]:
    keys = (
        "schemaVersion",
        "defaults",
        "options",
        "aliases",
        "legacyActionBaseColors",
    )
    missing = [key for key in keys if key not in payload]
    if missing:
        raise RuntimeError(
            "Theme Builder first-paint payload is missing " + ", ".join(missing)
        )
    return {key: payload[key] for key in keys}


def write_catalog_state_css(payload: dict[str, object]) -> Path:
    output = SITE_DIST / "assets/css/catalog-state.css"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(catalog_state_css(payload), encoding="utf-8")
    return output


def load_entries(registry_root: Path, filename: str) -> list[dict[str, str]]:
    source_file = registry_root / filename
    if not source_file.exists():
        return []
    return json.loads(source_file.read_text(encoding="utf-8"))


def _markdown_section(source: str, heading: str) -> str:
    pattern = re.compile(
        rf"^## {re.escape(heading)}\n(?P<body>.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(source)
    if not match:
        raise RuntimeError(f"SUPPORT.md is missing section: {heading}")
    return match.group("body").strip()


def _clean_markdown_inline(value: str) -> str:
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", value)
    cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
    return " ".join(cleaned.split())


def load_support_facts() -> dict[str, object]:
    source = (ROOT / "SUPPORT.md").read_text(encoding="utf-8")
    browser_policy = [
        _clean_markdown_inline(line.removeprefix("- "))
        for line in _markdown_section(source, "Browser Policy").splitlines()
        if line.startswith("- ")
    ]
    maturity_section = _markdown_section(source, "Component Maturity")
    maturity = {}
    for match in re.finditer(
        r"\d+\.\s+\*\*(?P<label>Ready|Accepted|Certified)\*\* means "
        r"(?P<body>.*?)(?=\n\d+\.|\n\n|\Z)",
        maturity_section,
        re.DOTALL,
    ):
        maturity[match.group("label").lower()] = _clean_markdown_inline(
            match.group("body")
        )
    if sorted(maturity) != ["accepted", "certified", "ready"]:
        raise RuntimeError("SUPPORT.md maturity definitions are incomplete")
    return {
        "browserPolicy": browser_policy,
        "maturity": maturity,
        "url": "https://github.com/wpmoo-org/ui/blob/main/SUPPORT.md",
    }


# CodePen exports are live demos, not immutable installation examples. All Moo
# assets follow the latest stable npm tag; installation docs keep PACKAGE_VERSION.


def load_product_facts() -> dict[str, object]:
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    certification = json.loads(
        (ROOT / "certification.json").read_text(encoding="utf-8")
    )
    return {
        "version": PACKAGE_VERSION,
        "codepenCdnVersion": CODEPEN_CDN_VERSION,
        "license": package["license"],
        "bootstrapRange": package["peerDependencies"]["bootstrap"],
        "exports": package["exports"],
        "certification": certification,
        "support": load_support_facts(),
    }


def _component_source_file(slug: str) -> Path:
    source_file = ROOT / MOO_MARKUP_EXTENSION_SOURCES.get(
        slug, f"src/components/{slug.replace('-', '_')}.html.jinja"
    )
    if source_file.exists():
        return source_file
    raise RuntimeError(f"Missing component source for ownership derivation: {slug}")


def _load_evidence_index(inventory_path=None, evidence_paths=None) -> dict[str, dict[str, object]]:
    if inventory_path is None:
        inventory_path = CERTIFICATION / "evidence-inventory.json"
    if evidence_paths is None:
        evidence_paths = tuple(CERTIFICATION / filename for filename in EVIDENCE_FILES)

    inventory_path = Path(inventory_path)
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    profiles = inventory.get("profiles", {})
    components: dict[str, dict[str, object]] = {}
    for entry in inventory.get("components", []):
        slug = entry["slug"]
        profile = entry["profile"]
        if slug in components:
            raise RuntimeError(f"Duplicate evidence inventory entry for {slug}")
        if profile not in profiles:
            raise RuntimeError(f"Unknown evidence profile for {slug}: {profile}")
        components[slug] = {
            "profile": profile,
            "profileTier": profiles[profile]["tier"],
            "certificationCandidate": entry.get("certificationCandidate") is True,
            "accepted": False,
            "acceptedEvidence": [],
            "latestEvidence": {},
        }

    for evidence_path in evidence_paths:
        evidence_path = Path(evidence_path)
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        seen_in_file: set[str] = set()
        for component in evidence.get("components", []):
            slug = component["slug"]
            if slug in seen_in_file:
                raise RuntimeError(
                    f"Duplicate evidence record for {slug} in {evidence_path.name}"
                )
            seen_in_file.add(slug)
            if slug not in components:
                raise RuntimeError(f"Evidence references unknown component: {slug}")
            status = component.get("status", "")
            if status not in COMPONENT_EVIDENCE_STATUSES:
                raise RuntimeError(
                    f"Unknown evidence status for {slug} in {evidence_path.name}: "
                    f"{status}"
                )
            expected_tier = components[slug]["profileTier"]
            evidence_tier = component.get("tier")
            if evidence_tier != expected_tier:
                raise RuntimeError(
                    f"Evidence tier conflict for {slug} in {evidence_path.name}: "
                    f"inventory has {expected_tier}, evidence has {evidence_tier}"
                )
            evidence_profile = component.get("profile")
            if evidence_profile is not None and evidence_profile != components[slug]["profile"]:
                raise RuntimeError(
                    f"Evidence profile conflict for {slug} in {evidence_path.name}: "
                    f"inventory has {components[slug]['profile']}, "
                    f"evidence has {evidence_profile}"
                )
            if status in ACCEPTED_COMPONENT_EVIDENCE_STATUSES:
                components[slug]["accepted"] = True
                components[slug]["acceptedEvidence"].append(evidence_path.name)
            components[slug]["latestEvidence"] = component

    missing_latest = [
        slug for slug, component in components.items() if not component["latestEvidence"]
    ]
    if missing_latest:
        raise RuntimeError(
            "Missing latest evidence record for components: "
            + ", ".join(sorted(missing_latest))
        )
    accepted_candidates = [
        slug for slug, component in components.items()
        if component["certificationCandidate"] and component["accepted"]
    ]
    if accepted_candidates:
        raise RuntimeError(
            "Certification candidates must not carry accepted evidence: "
            + ", ".join(sorted(accepted_candidates))
        )
    missing_accepted = [
        slug for slug, component in components.items()
        if not component["accepted"] and not component["certificationCandidate"]
    ]
    if missing_accepted:
        raise RuntimeError(
            "Missing accepted evidence record for components: "
            + ", ".join(sorted(missing_accepted))
        )
    return components


def _has_bootstrap_js_evidence(sources: list[str]) -> bool:
    return any(BOOTSTRAP_JS_EVIDENCE_FRAGMENT in source for source in sources)


def _markup_owner_for_component(slug: str, source_file: Path) -> str:
    expected_source = MOO_MARKUP_EXTENSION_SOURCES.get(slug)
    if expected_source is None:
        return "Bootstrap/native HTML"

    relative_source = source_file.relative_to(ROOT).as_posix()
    if relative_source != expected_source:
        raise RuntimeError(
            f"Moo markup ownership for {slug} cites {expected_source}, "
            f"but derivation loaded {relative_source}"
        )
    if not source_file.exists():
        raise RuntimeError(f"Moo markup ownership source missing for {slug}")
    return "Moo UI documented extension"


def derive_component_ownership(
    catalog: list[dict[str, str]],
    certification: dict[str, object],
) -> dict[str, dict[str, object]]:
    evidence_index = _load_evidence_index()
    exported_moo_modules = {
        module.lstrip("./").removesuffix(".js")
        for module in certification.get("publicEntrypoints", {}).get("esm", [])
    }
    component_moo_modules = exported_moo_modules - PUBLIC_ESM_AGGREGATE_MODULES
    source_moo_modules = {path.stem for path in JS_COMPONENTS.glob("*.js")}

    # Check that each exported module either matches a source file or is a
    # minified variant of a source file
    for exported in component_moo_modules:
        if exported.endswith(".min"):
            canonical = exported.removesuffix(".min")
            if canonical not in source_moo_modules:
                raise RuntimeError(
                    f"Minified export {exported}.js has no canonical source {canonical}.js"
                )
        elif exported not in source_moo_modules:
            raise RuntimeError(
                f"Exported module {exported}.js has no source in src/js/components/"
            )

    # Check that each source file has a corresponding export
    for source in source_moo_modules:
        if source not in component_moo_modules:
            raise RuntimeError(
                f"Source module {source}.js has no export in certification.json"
            )

    certified = set(certification.get("certifiedComponents", []))
    unknown_certified = certified.difference(entry["slug"] for entry in catalog)
    if unknown_certified:
        raise RuntimeError(
            "certification.json lists unknown components: "
            + ", ".join(sorted(unknown_certified))
        )
    incomplete_certified = [
        slug
        for slug in sorted(certified)
        if slug not in evidence_index
        or not evidence_index[slug]["accepted"]
        or not evidence_index[slug]["latestEvidence"]
    ]
    if incomplete_certified:
        raise RuntimeError(
            "certification.json lists components without complete evidence: "
            + ", ".join(incomplete_certified)
        )

    ownership: dict[str, dict[str, object]] = {}
    for component in catalog:
        slug = component["slug"]
        registry_status = component.get("status")
        if registry_status != "ready":
            raise RuntimeError(f"Unknown registry maturity for {slug}: {registry_status}")
        if slug not in evidence_index:
            raise RuntimeError(f"Missing evidence inventory entry for {slug}")

        evidence = evidence_index[slug]
        latest_evidence = evidence["latestEvidence"]
        bootstrap_sources = latest_evidence.get("bootstrapEvidence", [])
        if not isinstance(bootstrap_sources, list):
            raise RuntimeError(f"bootstrapEvidence must be a list for {slug}")
        has_bootstrap_js = _has_bootstrap_js_evidence(bootstrap_sources)
        runtime_owner = "native HTML/CSS"
        if slug in component_moo_modules:
            runtime_owner = "optional Moo UI ESM"
        elif has_bootstrap_js:
            runtime_owner = "Bootstrap plugin"

        source_file = _component_source_file(slug)
        markup_owner = _markup_owner_for_component(slug, source_file)

        maturity = "ready"
        if evidence["accepted"]:
            maturity = "accepted"
        if slug in certified:
            maturity = "certified"

        ownership[slug] = {
            "runtimeOwner": runtime_owner,
            "markupOwner": markup_owner,
            "maturity": maturity,
            "tier": evidence["profileTier"],
            "evidence": sorted(evidence["acceptedEvidence"]),
            "knownLimitations": latest_evidence.get("limitations", [])[:2],
            "source": source_file.relative_to(ROOT).as_posix(),
        }

    return ownership


def _fallback_label(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-"))


def _registry_overrides(
    registry_root: Path,
    filename: str,
) -> dict[str, dict[str, str]]:
    return {
        entry["slug"]: entry
        for entry in load_entries(registry_root, filename)
        if entry.get("slug")
    }


def _load_page_registry(
    pages_dir: Path,
    registry_root: Path,
    registry_filename: str,
    *,
    fallback_status: str = "ready",
) -> list[dict[str, str]]:
    overrides = _registry_overrides(registry_root, registry_filename)
    entries: list[dict[str, str]] = []
    for page in sorted(pages_dir.rglob("*.html.jinja")):
        if page.name == "index.html.jinja":
            continue
        relative = page.relative_to(pages_dir)
        if "previews" in relative.parts:
            continue
        # Nested pages (e.g. examples/auth/sign-in.html.jinja) keep their
        # folder in the slug so hrefs built as f"{section}/{slug}/" still
        # resolve, and so it stays unique against sibling folders.
        slug = relative.with_suffix("").with_suffix("").as_posix()
        metadata = extract_template_metadata(page)
        override = overrides.get(slug, {})
        # The registry label is canonical: it is the reviewed public name for
        # the component (e.g. "Button"). The page header is a display title
        # that should match it; fall back to it only when the registry has no
        # label, so a page header cannot silently override a reviewed name.
        label = override.get("label") or metadata.get("page_title") or _fallback_label(slug)
        description = (
            override.get("description")
            or override.get("summary")
            or metadata.get("page_description")
            or DEFAULT_META_DESCRIPTION
        )
        category = metadata.get("page_category") or override.get("category") or ""
        entries.append(
            {
                **override,
                "slug": slug,
                "label": label,
                "description": description,
                "status": override.get("status", fallback_status),
                "category": category,
            }
        )
    return sorted(entries, key=lambda entry: entry["label"].lower())


def load_catalog() -> list[dict[str, str]]:
    return _load_page_registry(
        PAGES / "components",
        CORE_REGISTRY,
        "components.json",
    )


def load_component_guides(labels: dict[str, str]) -> dict[str, dict[str, object]]:
    """Load site-only usage guides; every slug must name a catalog component."""
    path = SITE_REGISTRY / "component-guides.json"
    if not path.exists():
        return {}
    guides = json.loads(path.read_text(encoding="utf-8"))
    for slug, guide in guides.items():
        if slug not in labels:
            fail(f"component-guides.json: unknown component {slug!r}")
        for field in ("metaTitle", "metaDescription", "summary", "whenToUse"):
            if not guide.get(field):
                fail(f"component-guides.json: {slug} needs {field}")
        linked = list(guide.get("related", [])) + [
            item["slug"] for item in guide.get("whenNotToUse", []) if item.get("slug")
        ]
        for target in linked:
            if target not in labels:
                fail(f"component-guides.json: {slug} links unknown component {target!r}")
        guide["label"] = labels[slug]
    return guides


def load_utilities() -> list[dict[str, str]]:
    return _load_page_registry(
        PAGES / "utils",
        SITE_REGISTRY,
        "utilities.json",
    )


def load_blocks() -> list[dict[str, str]]:
    return _load_page_registry(
        PAGES / "blocks",
        SITE_REGISTRY,
        "blocks.json",
    )


def load_examples() -> list[dict[str, str]]:
    # No registry file yet: labels/descriptions come from each template's
    # own metadata, and the index page is excluded by the registry loader.
    return _load_page_registry(
        PAGES / "examples",
        SITE_REGISTRY,
        "examples.json",
    )


def load_layouts(
    layouts_dir: Path | None = None,
    registry_root: Path | None = None,
) -> list[dict[str, str]]:
    """Load layouts only when registry and runtime sources have exact parity."""
    layouts_dir = layouts_dir or ROOT / "src/layouts"
    registry_root = registry_root or CORE_REGISTRY
    registry_entries = load_entries(registry_root, "layouts.json")
    registry_slugs = sorted(
        entry["slug"] for entry in registry_entries if entry.get("slug")
    )

    discovered_slugs: list[str] = []
    for page in sorted(layouts_dir.rglob("*.html.jinja")):
        relative = page.relative_to(layouts_dir)
        discovered_slugs.append(
            relative.with_suffix("").with_suffix("").as_posix()
        )
    discovered_slugs.sort()

    if discovered_slugs != registry_slugs:
        missing = sorted(set(registry_slugs) - set(discovered_slugs))
        extra = sorted(set(discovered_slugs) - set(registry_slugs))
        details: list[str] = []
        if missing:
            details.append("missing sources: " + ", ".join(missing))
        if extra:
            details.append("extra sources: " + ", ".join(extra))
        raise ValueError(
            "Layout registry/source parity mismatch (" + "; ".join(details) + ")"
        )

    return sorted(registry_entries, key=lambda entry: entry["label"].lower())


def style_include_paths(entrypoint: Path) -> list[str]:
    include_paths = [str(SCSS)]
    if entrypoint.is_relative_to(SITE_SCSS):
        include_paths.append(str(SITE_SCSS))
    include_paths.append(str(BOOTSTRAP.parent))
    return include_paths


def compile_style(entrypoint: Path, *, output_style: str = "expanded") -> str:
    css = sass.compile(
        filename=str(entrypoint),
        include_paths=style_include_paths(entrypoint),
        output_style=output_style,
    )
    css = css.replace("\r\n", "\n").replace("\r", "\n")
    if output_style == "compressed":
        css = strip_css_non_license_comments(css)
        notices = []
        while css.startswith("/*!"):
            end = css.index("*/") + 2
            notices.append(css[:end])
            css = css[end:].lstrip()
        result = subprocess.run(
            [
                str(ROOT / "node_modules/.bin/esbuild"), "--loader=css",
                "--minify-whitespace", "--legal-comments=inline",
            ],
            input=css, capture_output=True, text=True, check=True,
        )
        css = result.stdout.strip()
        if notices:
            css = "\n\n".join(notices) + "\n\n" + css
    else:
        css = space_css_comment_blocks(css)
    return css.rstrip() + "\n"


def write_compiled_style(
    css_dir: Path,
    entrypoint: Path,
    output_name: str,
    *,
    output_style: str = "expanded",
) -> None:
    css = compile_style(entrypoint, output_style=output_style)
    (css_dir / output_name).write_text(css, encoding="utf-8")


def compile_core_styles() -> None:
    css_dir = PACKAGE_DIST / "assets/css"
    css_dir.mkdir(parents=True, exist_ok=True)
    write_compiled_style(css_dir, SCSS / "moo-ui.scss", "moo-ui.css")
    write_compiled_style(
        css_dir,
        SCSS / "moo-ui.scss",
        "moo-ui.min.css",
        output_style="compressed",
    )
    write_compiled_style(css_dir, SCSS / "moo-core.scss", "moo.css")
    write_compiled_style(
        css_dir,
        SCSS / "moo-core.scss",
        "moo.min.css",
        output_style="compressed",
    )


def compile_catalog_styles() -> None:
    css_dir = SITE_DIST / "assets/css"
    css_dir.mkdir(parents=True, exist_ok=True)
    write_compiled_style(css_dir, SITE_SCSS / "catalog.scss", "catalog.css")
    write_compiled_style(
        css_dir,
        SITE_SCSS / "catalog.scss",
        "catalog.min.css",
        output_style="compressed",
    )


def asset_version() -> str:
    digest = hashlib.sha256()
    paths = [
        SITE_DIST / "assets/css/moo-ui.min.css",
        SITE_DIST / "assets/css/catalog.min.css",
        SITE_DIST / "assets/css/catalog-state.css",
        SITE_DIST / "assets/js/bootstrap.bundle.min.js",
        SITE_DIST / "assets/js/catalog-state.js",
        SITE_DIST / "assets/js/catalog-theme-state.js",
        SITE_DIST / "assets/js/catalog-direction-state.js",
        SITE_DIST / "assets/js/state.js",
        SITE_DIST / "assets/js/theme-owner.js",
        SITE_DIST / "assets/js/catalog/index.js",
    ]
    for path in paths:
        relative = path.relative_to(SITE_DIST).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def copy_package_js() -> None:
    package_js_dir = PACKAGE_DIST / "js"
    package_js_dir.mkdir(parents=True, exist_ok=True)
    _bundle_module("state.js", minify=False, bundle=False)
    for module_name in CORE_JS_MODULES:
        _bundle_module(module_name, minify=False, bundle=False)
    for module_name in BUNDLED_JS_MODULES:
        _bundle_module(
            module_name,
            minify=False,
            keep_names=module_name in PRESERVE_BUNDLED_CONSTRUCTOR_NAMES,
        )
    for module_name in MINIFIED_BUNDLED_JS_MODULES:
        _bundle_module(module_name, minify=True)
    for module_name in AGGREGATE_JS_MODULES:
        _bundle_module(module_name, minify=False)
        _bundle_module(module_name, minify=True)


def write_release_manifest() -> None:
    """Write hashes for the deliberately small, adapter-facing artifact set."""

    artifacts = []
    for export, relative_path in RELEASE_ARTIFACTS:
        path = ROOT / relative_path
        if not path.is_file():
            raise MissingCoreOutputsError(
                "Release artifact is missing before manifest generation: "
                + relative_path
            )
        artifacts.append(
            {
                "export": export,
                "path": relative_path,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )

    package = json.loads(PACKAGE_MANIFEST.read_text(encoding="utf-8"))
    payload = {
        "schemaVersion": 1,
        "package": {
            "name": package["name"],
            "version": package["version"],
        },
        "artifacts": artifacts,
    }
    RELEASE_MANIFEST_PATH.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def js_license_banner(module_name: str) -> str:
    package = json.loads(PACKAGE_MANIFEST.read_text(encoding="utf-8"))
    return (
        "/*!\n"
        f" * Moo UI {module_name} v{package['version']} ({MOO_UI_URL})\n"
        " * Copyright 2026 WPMoo Authors\n"
        f" * Licensed under {package.get('license', 'MIT')} ({MOO_UI_LICENSE_URL})\n"
        " */\n"
    )


def apply_js_license_banner(output: Path, module_name: str) -> None:
    source = output.read_text(encoding="utf-8")
    banner = js_license_banner(module_name)
    if source.startswith(banner):
        return
    if source.startswith("/*!\n * Moo UI "):
        marker = "*/"
        marker_index = source.find(marker)
        if marker_index != -1:
            source = source[marker_index + len(marker) :]
    output.write_text(banner + "\n" + source.lstrip(), encoding="utf-8")


def _bundle_module(
    module_name: str, *, minify: bool, keep_names: bool = False, bundle: bool = True,
) -> None:
    """Bundle or format a module using esbuild with the locked configuration.

    Args:
        module_name: The module name (e.g., "chart.js")
        minify: Whether to minify the output
        bundle: Whether to resolve internal imports into the output
    """
    source = JS_COMPONENTS / module_name
    if module_name in AGGREGATE_JS_MODULES:
        source = JS_ROOT / module_name
    elif module_name == "state.js":
        source = STATE_PATH
    if not source.is_file():
        raise FileNotFoundError(f"Bundled module source not found: {source}")

    suffix = ".min.js" if minify else ".js"
    output_name = module_name.replace(".js", suffix) if minify else module_name
    output = PACKAGE_DIST / "js" / output_name

    esbuild_cmd = ROOT / "node_modules" / ".bin" / "esbuild"
    if not esbuild_cmd.is_file():
        raise RuntimeError(
            "Locked esbuild binary not found at node_modules/.bin/esbuild; "
            "run `npm install` to install the locked devDependency"
        )

    cmd = [
        str(esbuild_cmd),
        str(source),
        f"--outfile={output}",
        f"--bundle={'true' if bundle else 'false'}",
        "--platform=browser",
        "--target=es2020",
        "--tree-shaking=true",
        f"--minify={'true' if minify else 'false'}",
    ]
    if module_name != "state.js":
        cmd.append("--format=esm")
    if module_name == "chart.js":
        cmd.append("--external:chart.js")
    if module_name in AGGREGATE_JS_MODULES:
        cmd.append("--external:./chart.js")
        cmd.append("--external:./password-requirements.js")
    if bundle:
        cmd.append("--legal-comments=external")
    if minify:
        cmd.append("--supported:template-literal=false")
        if not bundle:
            cmd.append("--legal-comments=eof")
    if keep_names:
        cmd.append("--keep-names")

    result = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"esbuild failed for {module_name} (minify={minify}):\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )

    if bundle:
        notice_output = output.with_name(output.name + ".LEGAL.txt")
        notices = notice_output.read_text(encoding="utf-8") if notice_output.is_file() else ""
        notice_output.unlink(missing_ok=True)
        if notices.strip():
            # The bundler has already separated real legal comments from code.
            # Escape their delimiters when wrapping the unchanged notice text.
            notices = notices.strip().replace("/*", "(*").replace("*/", "*)")
            source = output.read_text(encoding="utf-8")
            output.write_text("/*! " + notices + "\n*/\n\n" + source, encoding="utf-8")
    elif minify:
        body, _, notices = output.read_text(encoding="utf-8").partition("\n")
        header = notices.strip() + "\n\n" if notices.strip() else ""
        output.write_text(header + body + "\n", encoding="utf-8")
    if not minify:
        _normalize_esbuild_module_comments(output)
    apply_js_license_banner(output, output_name)


def _normalize_esbuild_module_comments(output: Path) -> None:
    source = output.read_text(encoding="utf-8")
    normalized = re.sub(
        r"(?m)^// .*(node_modules/.+)$",
        r"// \1",
        source,
    )
    if normalized != source:
        output.write_text(normalized, encoding="utf-8")


def write_catalog_state_module(name: str, state: dict[str, object]) -> Path:
    if name not in CATALOG_STATE_MODULES:
        raise ValueError(f"Unknown catalog state module: {name}")
    source = create_environment().get_template(f"js/{name}.js.jinja").render(
        theme_builder_state=state,
    )
    output = SITE_DIST / f"assets/js/{name}.js"
    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            str(ROOT / "node_modules/.bin/esbuild"),
            "--loader=js",
            "--target=es2020",
        ],
        input=source,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"esbuild failed for {name}.js:\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )
    output.write_text(result.stdout, encoding="utf-8")
    apply_js_license_banner(output, output.name)
    return output


def required_core_outputs() -> tuple[Path, ...]:
    outputs = []
    for name in CORE_CSS_OUTPUTS:
        outputs.append(PACKAGE_DIST / "assets/css" / name)
    for name in CORE_JS_MODULES:
        outputs.append(PACKAGE_DIST / "js" / name)
    for name in BUNDLED_JS_MODULES:
        outputs.append(PACKAGE_DIST / "js" / name)
    for name in MINIFIED_BUNDLED_JS_MODULES:
        outputs.append(PACKAGE_DIST / "js" / name.replace(".js", ".min.js"))
    for name in AGGREGATE_JS_MODULES:
        outputs.append(PACKAGE_DIST / "js" / name)
        outputs.append(PACKAGE_DIST / "js" / name.replace(".js", ".min.js"))
    outputs.append(PACKAGE_DIST / "js" / "state.js")
    outputs.append(RELEASE_MANIFEST_PATH)
    return tuple(outputs)


def verify_core_outputs() -> None:
    missing = [
        path.relative_to(ROOT).as_posix()
        for path in required_core_outputs()
        if not path.is_file()
    ]
    if missing:
        raise MissingCoreOutputsError(
            "Required Core outputs are missing; run "
            "`.venv/bin/python build.py --core` first: "
            + ", ".join(missing)
        )


def copy_core_outputs_to_site() -> None:
    css_dir = SITE_DIST / "assets/css"
    css_dir.mkdir(parents=True, exist_ok=True)
    for css_name in CORE_CSS_OUTPUTS:
        shutil.copy2(PACKAGE_DIST / "assets/css" / css_name, css_dir / css_name)

    components_dir = SITE_DIST / "assets/js/components"
    legacy_js_dir = SITE_DIST / "js"
    owner_js_dir = SITE_DIST / "assets/js"
    components_dir.mkdir(parents=True, exist_ok=True)
    legacy_js_dir.mkdir(parents=True, exist_ok=True)
    owner_js_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        PACKAGE_DIST / "js/state.js",
        owner_js_dir / "state.js",
    )
    for module_name in CORE_JS_MODULES:
        package_module = PACKAGE_DIST / "js" / module_name
        shutil.copy2(package_module, components_dir / module_name)
        shutil.copy2(package_module, legacy_js_dir / module_name)
    for module_name in BUNDLED_JS_MODULES:
        canonical = PACKAGE_DIST / "js" / module_name
        shutil.copy2(canonical, components_dir / module_name)
        shutil.copy2(canonical, legacy_js_dir / module_name)
    for module_name in MINIFIED_BUNDLED_JS_MODULES:
        minified = PACKAGE_DIST / "js" / module_name.replace(".js", ".min.js")
        shutil.copy2(minified, components_dir / minified.name)
        shutil.copy2(minified, legacy_js_dir / minified.name)
    for module_name in AGGREGATE_JS_MODULES:
        canonical = PACKAGE_DIST / "js" / module_name
        minified = PACKAGE_DIST / "js" / module_name.replace(".js", ".min.js")
        shutil.copy2(canonical, components_dir / module_name)
        shutil.copy2(canonical, legacy_js_dir / module_name)
        shutil.copy2(minified, components_dir / minified.name)
        shutil.copy2(minified, legacy_js_dir / minified.name)


def copy_site_assets() -> None:
    js_dir = SITE_DIST / "assets/js"
    js_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        BOOTSTRAP / "dist/js/bootstrap.bundle.min.js",
        js_dir / "bootstrap.bundle.min.js",
    )
    shutil.copy2(
        BOOTSTRAP / "dist/js/bootstrap.bundle.min.js.map",
        js_dir / "bootstrap.bundle.min.js.map",
    )
    shutil.copy2(JS_ROOT / "theme-owner.js", js_dir / "theme-owner.js")
    if JS_CATALOG.exists():
        shutil.copytree(JS_CATALOG, js_dir / "catalog", dirs_exist_ok=True)
        # Source catalog modules import package ESM via repo-relative
        # paths; the dist layout nests them one level down, so every
        # catalog module gets its imports remapped, not just index.js.
        for catalog_script in sorted((js_dir / "catalog").rglob("*.js")):
            catalog_script.write_text(
                catalog_script.read_text(encoding="utf-8").replace(
                    "../../../../src/js/components/",
                    "../components/",
                ).replace(
                    "../../../../src/js/theme-owner.js",
                    "../theme-owner.js",
                ),
                encoding="utf-8",
            )
    fonts_dir = SITE_DIST / "assets/fonts/geist"
    fonts_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        GEIST / "Geist-Variable.woff2",
        fonts_dir / "Geist-Variable.woff2",
    )
    if SITE_STATIC.exists():
        shutil.copytree(SITE_STATIC, SITE_DIST / "assets", dirs_exist_ok=True)


def copy_chart_vendors_to_site() -> None:
    """Copy locked native ESM vendors and their licenses outside the npm tree."""
    for relative in (
        "chart.js/auto/auto.js",
        "chart.js/dist/chart.js",
        "chart.js/dist/chunks/index.js",
        "chart.js/LICENSE.md",
        "@kurkle/color/dist/color.esm.js",
        "@kurkle/color/LICENSE.md",
    ):
        source = ROOT / "node_modules" / relative
        target = SITE_DIST / "vendor" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def copy_certification_fixtures_to_site() -> None:
    if not CERTIFICATION_FIXTURES.exists():
        return

    catalog_entries = [
        entry
        for entry in load_catalog()
        if (CERTIFICATION_FIXTURES / f"{entry['slug']}.html").is_file()
    ]
    fixture_dir = SITE_DIST / "tests/fixtures/certification"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    for index, entry in enumerate(catalog_entries):
        fixture = CERTIFICATION_FIXTURES / f"{entry['slug']}.html"
        output = fixture_dir / fixture.name
        output.write_text(
            add_certification_fixture_pagination(
                fixture.read_text(encoding="utf-8"),
                catalog_entries,
                index,
            ),
            encoding="utf-8",
        )

    public_dist = SITE_DIST / "dist"
    shutil.copytree(PACKAGE_DIST / "assets", public_dist / "assets", dirs_exist_ok=True)
    shutil.copytree(PACKAGE_DIST / "js", public_dist / "js", dirs_exist_ok=True)
    shutil.copy2(RELEASE_MANIFEST_PATH, public_dist / "release-manifest.json")

    public_bootstrap_js = SITE_DIST / "vendor/bootstrap/dist/js"
    public_bootstrap_js.mkdir(parents=True, exist_ok=True)
    for bootstrap_file in (
        "bootstrap.bundle.min.js",
        "bootstrap.bundle.min.js.map",
    ):
        shutil.copy2(
            BOOTSTRAP / "dist/js" / bootstrap_file,
            public_bootstrap_js / bootstrap_file,
        )


def render_layout_certification_fixtures() -> None:
    """Render authored layout fixtures into the served, ignored site tree."""

    environment = create_environment()
    fixture_dir = SITE_DIST / "tests/fixtures/certification"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    render_specs = (
        ("layout-app.html.jinja", "layout-app", {}),
        ("layout-app.html.jinja", "layout-app-contained", {"fixture_shell_mode": "contained"}),
        ("layout-app.html.jinja", "layout-app-right", {"fixture_side": "right"}),
        ("layout-app.html.jinja", "layout-app-none", {"fixture_navigation": "none"}),
        ("layout-page.html.jinja", "layout-page", {"fixture_width": "xl"}),
        ("layout-page-grid.html.jinja", "layout-page-grid", {}),
        *(
            ("layout-page.html.jinja", f"layout-page-{width}", {"fixture_width": width})
            for width in ("base", "sm", "md", "lg", "xxl", "fluid")
        ),
    )
    for source_name, output_stem, context in render_specs:
        source = CERTIFICATION_FIXTURES / source_name
        if not source.is_file():
            raise RuntimeError(f"Missing layout certification fixture: {source}")
        rendered = environment.from_string(
            source.read_text(encoding="utf-8")
        ).render(**context)
        output = fixture_dir / f"{output_stem}.html"
        output.write_text(rendered + "\n", encoding="utf-8")

def add_certification_fixture_pagination(
    source: str,
    entries: list[dict[str, str]],
    index: int,
) -> str:
    if "</body>" not in source:
        return source

    previous_entry = entries[index - 1] if index > 0 else None
    next_entry = entries[index + 1] if index + 1 < len(entries) else None
    links: list[str] = []
    if previous_entry:
        previous_label = escape(previous_entry["label"])
        links.append(
            '<a class="btn btn-outline-secondary" '
            f'href="{escape(previous_entry["slug"])}.html" '
            f'aria-label="Previous fixture: {previous_label}">'
            f"Previous</a>"
        )
    else:
        links.append(
            '<span class="btn btn-outline-secondary disabled" aria-disabled="true">'
            "Previous</span>"
        )

    if next_entry:
        next_label = escape(next_entry["label"])
        links.append(
            '<a class="btn btn-outline-secondary" '
            f'href="{escape(next_entry["slug"])}.html" '
            f'aria-label="Next fixture: {next_label}">'
            f"Next</a>"
        )
    else:
        links.append(
            '<span class="btn btn-outline-secondary disabled" aria-disabled="true">'
            "Next</span>"
        )

    pagination = (
        '<nav class="moo-fixture-pagination" aria-label="Certification fixture pagination">'
        '<div class="btn-group" role="group">'
        f"{''.join(links)}"
        "</div>"
        "</nav>"
    )
    style = (
        "<style>"
        ".moo-fixture-pagination{display:flex;justify-content:center;margin-top:2rem}"
        ".moo-fixture-pagination .btn{min-width:6rem}"
        "</style>"
    )

    if "</head>" in source:
        source = source.replace("</head>", f"{style}</head>", 1)
    else:
        pagination = f"{style}{pagination}"
    return source.replace("</body>", f"{pagination}</body>", 1)


def version_site_module_imports() -> None:
    catalog_js_dir = SITE_DIST / "assets/js/catalog"
    if not catalog_js_dir.exists():
        return

    import_pattern = re.compile(
        r'(?P<prefix>\bfrom\s+)(?P<quote>["\'])(?P<path>\.{1,2}/[^"\']+?\.js)(?P=quote)'
    )
    dynamic_import_pattern = re.compile(
        r'(?P<prefix>\bimport\(\s*)(?P<quote>["\'])'
        r'(?P<path>\.{1,2}/[^"\']+?\.js)(?P=quote)(?P<suffix>\s*\))'
    )

    def import_version(script: Path, import_path: str) -> str | None:
        target = (script.parent / import_path).resolve()
        try:
            target.relative_to(SITE_DIST.resolve())
        except ValueError:
            return None
        if not target.is_file():
            return None
        return hashlib.sha256(target.read_bytes()).hexdigest()[:12]

    for script in sorted(catalog_js_dir.rglob("*.js")):
        source = script.read_text(encoding="utf-8")

        def replace_import(match: re.Match[str]) -> str:
            path = match.group("path")
            if "?" in path:
                return match.group(0)
            version = import_version(script, path)
            if not version:
                return match.group(0)
            quote = match.group("quote")
            return f"{match.group('prefix')}{quote}{path}?v={version}{quote}"

        def replace_dynamic_import(match: re.Match[str]) -> str:
            path = match.group("path")
            if "?" in path:
                return match.group(0)
            version = import_version(script, path)
            if not version:
                return match.group(0)
            quote = match.group("quote")
            return (
                f"{match.group('prefix')}{quote}{path}?v={version}{quote}"
                f"{match.group('suffix')}"
            )

        updated = import_pattern.sub(replace_import, source)
        updated = dynamic_import_pattern.sub(replace_dynamic_import, updated)
        if updated != source:
            script.write_text(updated, encoding="utf-8")


def copy_site_metadata() -> None:
    if LLMS_TXT.exists():
        shutil.copy2(LLMS_TXT, SITE_DIST / "llms.txt")
    for path in SITE_ROOT_ASSETS:
        if path.exists():
            shutil.copy2(path, SITE_DIST / path.name)


def public_page_paths(layouts: list[dict[str, str]] | None = None) -> list[str]:
    """List indexable template routes for the sitemap and public metadata."""
    paths: list[str] = []
    for page in sorted(PAGES.rglob("*.html.jinja")):
        relative = page.relative_to(PAGES)
        logical_relative = relative.with_suffix("")
        if not is_indexable_page(logical_relative):
            continue
        paths.append(logical_relative.as_posix())
    return paths


def public_canonical_urls(layouts: list[dict[str, str]] | None = None) -> list[str]:
    urls = [canonical_url(path) for path in public_page_paths(layouts)]
    if LLMS_TXT.exists():
        urls.append("https://ui.wpmoo.org/llms.txt")
    return urls


def sitemap_lastmod() -> dict[str, str]:
    """Recorded content dates, keyed by canonical URL.

    scripts/record-page-dates.py owns page-dates.json and moves a page's
    date only when its rendered content changes; build or checkout times
    would mark every page as changed and teach crawlers to ignore them.
    """
    if not PAGE_DATES.exists():
        return {}
    dates = json.loads(PAGE_DATES.read_text(encoding="utf-8"))
    return {canonical_url(route): str(entry["updated"]) for route, entry in dates.items()}


SITEMAP_GROUPS = (
    ("", "Pages"),
    ("components", "Components"),
    ("blocks", "Blocks"),
    ("utils", "Utilities"),
    ("examples", "Examples"),
    ("layouts", "Layouts"),
)


def sitemap_page_groups(
    sections: list[dict[str, str]],
    catalog: list[dict[str, str]],
    utilities: list[dict[str, str]],
    blocks: list[dict[str, str]],
    layouts: list[dict[str, str]],
    guides: dict[str, dict[str, object]],
) -> list[dict[str, object]]:
    """The public pages of sitemap.xml, grouped and labelled for people."""
    lastmod = sitemap_lastmod()
    grouped: dict[str, list[dict[str, str]]] = {key: [] for key, _ in SITEMAP_GROUPS}
    for path in public_page_paths(layouts):
        logical = Path(path)
        metadata = page_metadata(
            PAGES / f"{path}.jinja", logical, sections, catalog, utilities, blocks, layouts, guides
        )
        key = logical.parts[0] if len(logical.parts) > 1 else ""
        if key not in grouped:
            key = ""
        title = _strip_site_suffix(str(metadata["title"])) or SITE_NAME
        if metadata["kind"] == "component":
            title = next(entry["label"] for entry in catalog if entry["slug"] == metadata["slug"])
        url = str(metadata["url"])
        grouped[key].append(
            {
                "title": title,
                "description": str(metadata["description"]),
                "href": pretty_url(path),
                "url": url,
                "lastmod": lastmod.get(url, ""),
            }
        )
    return [
        {"key": key or "pages", "label": label, "pages": sorted(grouped[key], key=lambda page: page["title"].lower())}
        for key, label in SITEMAP_GROUPS
        if grouped[key]
    ]


def write_sitemap(layouts: list[dict[str, str]] | None = None) -> None:
    lastmod = sitemap_lastmod()
    urls = "\n".join(
        "\n".join(
            (
                "  <url>",
                f"    <loc>{escape(url, quote=True)}</loc>",
                *((f"    <lastmod>{lastmod[url]}</lastmod>",) if url in lastmod else ()),
                "  </url>",
            )
        )
        for url in public_canonical_urls(layouts)
    )
    sitemap = "\n".join(
        (
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<?xml-stylesheet type="text/xsl" href="sitemap.xsl"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
            urls,
            "</urlset>",
            "",
        )
    )
    (SITE_DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (SITE_DIST / "robots.txt").write_text(
        "\n".join(
            (
                "User-agent: *",
                "Allow: /",
                "Sitemap: https://ui.wpmoo.org/sitemap.xml",
                "",
            )
        ),
        encoding="utf-8",
    )


def render_pages(
    version: str | None = None,
    layouts: list[dict[str, str]] | None = None,
) -> None:
    """Render catalog documents with shared metadata and root-relative 404 assets."""
    environment = create_environment()
    catalog = load_catalog()
    sections = load_entries(SITE_REGISTRY, "sections.json")
    utilities = load_utilities()
    blocks = load_blocks()
    examples = load_examples()
    layouts = layouts if layouts is not None else load_layouts()
    product = load_product_facts()
    component_ownership = derive_component_ownership(
        catalog,
        product["certification"],
    )
    component_labels = {component["slug"]: component["label"] for component in catalog}
    component_guides = load_component_guides(component_labels)
    catalog = [
        {
            **component,
            "ownership": component_ownership[component["slug"]],
        }
        for component in catalog
    ]
    site_pages = build_site_pages(
        sections,
        catalog,
        utilities,
        blocks,
        examples,
        layouts,
    )
    sitemap_groups = sitemap_page_groups(
        sections, catalog, utilities, blocks, layouts, component_guides
    )
    version = version or asset_version()
    for page in sorted(PAGES.rglob("*.html.jinja")):
        relative = page.relative_to(PAGES)
        logical_relative = relative.with_suffix("")
        output_relative = pretty_output_path(logical_relative)
        output_file = SITE_DIST / output_relative
        output_file.parent.mkdir(parents=True, exist_ok=True)
        depth = len(output_relative.parents) - 1
        root_path = "/" if logical_relative == Path("404.html") else "../" * depth
        # logical_relative.parent.name only identifies the top-level section
        # for pages exactly one level below PAGES; a page nested a level
        # deeper (examples/auth/sign-in.html.jinja) needs the first path
        # component instead, or it reads its subfolder ("auth") as the
        # section.
        current_section = logical_relative.parts[0] if len(logical_relative.parts) > 1 else ""
        current_slug = logical_relative.stem
        if current_section not in {
            "components",
            "utils",
            "blocks",
            "examples",
            "layouts",
        }:
            current_section = "sections"
        template_name = page.relative_to(SITE_SRC).as_posix()
        metadata = page_metadata(
            page,
            logical_relative,
            sections,
            catalog,
            utilities,
            blocks,
            layouts,
            component_guides,
        )
        rendered = environment.get_template(template_name).render(
            catalog=catalog,
            sections=sections,
            utilities=utilities,
            blocks=blocks,
            examples=examples,
            layouts=layouts,
            product=product,
            component_ownership=component_ownership,
            component_guides=component_guides,
            component_labels=component_labels,
            sitemap_groups=sitemap_groups,
            site_pages=site_pages,
            current_section=current_section,
            current_slug=metadata["slug"],
            current_page_kind=metadata["kind"],
            root_path=root_path,
            page_meta=metadata,
            page_canonical_url=metadata["url"],
            asset_version=version,
        )
        output_file.write_text(rendered, encoding="utf-8")
        if logical_relative.as_posix() in PUBLIC_PAGE_ROUTES:
            # Preserve native fragments on old bookmarks; its canonical link
            # and every catalog navigation link use the preferred route.
            legacy_file = SITE_DIST / logical_relative.with_suffix("") / "index.html"
            legacy_file.parent.mkdir(parents=True, exist_ok=True)
            legacy_file.write_text(rendered, encoding="utf-8")


@contextlib.contextmanager
def build_lock():
    if fcntl is None:
        yield
        return

    BUILD_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with BUILD_LOCK.open("w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def build() -> None:
    with build_lock():
        build_core()
        build_site()


def build_core() -> None:
    if PACKAGE_DIST.exists():
        shutil.rmtree(PACKAGE_DIST)
    PACKAGE_DIST.mkdir()
    compile_core_styles()
    copy_package_js()
    write_release_manifest()


def build_site() -> None:
    verify_core_outputs()
    if SITE_DIST.exists():
        shutil.rmtree(SITE_DIST)
    SITE_DIST.mkdir()
    copy_core_outputs_to_site()
    compile_catalog_styles()
    copy_site_assets()
    copy_chart_vendors_to_site()
    theme_builder_payload = theme_builder_first_paint_payload()
    write_catalog_state_css(theme_builder_payload)
    state_config = catalog_state_config(theme_builder_payload)
    for name in CATALOG_STATE_MODULES:
        write_catalog_state_module(name, state_config)
    copy_certification_fixtures_to_site()
    render_layout_certification_fixtures()
    copy_site_metadata()
    version_site_module_imports()
    version = asset_version()
    layouts = load_layouts()
    render_pages(
        version,
        layouts,
    )
    write_sitemap(layouts)


def source_snapshot() -> tuple[tuple[str, int], ...]:
    paths = [ROOT / "build.py"]
    paths.extend(path for path in SOURCE_SNAPSHOT_FILES if path.exists())
    for folder in SOURCE_SNAPSHOT_DIRS:
        if folder.exists():
            paths.extend(path for path in folder.rglob("*") if path.is_file())
    return tuple(
        sorted((str(path), path.stat().st_mtime_ns) for path in paths)
    )


def watch() -> None:
    previous: tuple[tuple[str, int], ...] = ()
    while True:
        current = source_snapshot()
        if current != previous:
            build()
            print("Built Moo UI catalog.", flush=True)
            previous = current
        time.sleep(0.5)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--core", action="store_true")
    mode.add_argument("--site", action="store_true")
    args = parser.parse_args()
    try:
        if args.watch:
            if args.core or args.site:
                parser.error("--watch cannot be combined with --core or --site")
            watch()
        elif args.core:
            with build_lock():
                build_core()
        elif args.site:
            with build_lock():
                build_site()
        else:
            build()
    except MissingCoreOutputsError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
