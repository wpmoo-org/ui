# Moo UI Layout Contract

This document records the public layout contract introduced for the RC7
breaking release. The canonical implementation lives in the standalone HTML
repository; adapters implement this contract in their native template
language after an immutable HTML release has been accepted.

## Public surface

The v1 public layout surface contains exactly two layout macros:

| Slug | Technical ID | Canonical source | Status |
| --- | --- | --- | --- |
| `page` | `moo.page` | `src/layouts/page.html.jinja` | Preview |
| `app` | `moo.app` | `src/layouts/app.html.jinja` | Preview |

Layouts are separate from the 45-entry component registry. `app.parts` is
exactly `["sidebar"]`, and `app.layoutParts` is `["page"]`. Sidebar anatomy
macros are existing Sidebar component exports, not additional component or
layout registry entries.

## Direct topology

`moo.app` owns the application shell and decides explicitly whether navigation
is present. When `navigation="sidebar"`, the existing `moo.sidebar` component
and the independent `moo.page` layout are direct siblings:

```text
app
├── sidebar                 (when navigation="sidebar")
│   ├── header              (moo.sidebar_header)
│   ├── content             (moo.sidebar_content)
│   └── footer              (moo.sidebar_footer)
└── page
    ├── header
    ├── main
    └── footer
```

`sidebar_provider` and `sidebar_inset` are not part of this topology. They are
removed from the canonical HTML source during the RC7 migration and have no
deprecated alias, fallback, compatibility data attribute, or adapter port.

The Sidebar component remains the owner of its own Sidebar family markup and
behavior. `moo.app` composes it; it does not shadow or reimplement it.

The app root has an exact structural attribute contract. It always carries
the neutral `.wrapper` class and `data-layout="app"`; the general shell is not
named after its optional Sidebar child. It also always carries
`data-shell-mode="viewport|contained"` as the app shell-mode marker.
With `navigation="sidebar"`, the output contains exactly one
`data-slot="sidebar-wrapper"`, one `data-sidebar-state="expanded|collapsed"`
derived from `default_open`, and one validated `data-sidebar-key` derived from
`sidebar_key`. With `navigation="none"`, the output contains no Sidebar
runtime attributes (`data-slot="sidebar-wrapper"`, `data-sidebar-state`, or
`data-sidebar-key`) and no Sidebar markup.

## Caller and prop contract

`app` accepts explicit shell inputs:

- `navigation="sidebar|none"` is required to select the shell topology;
- `sidebar_key`, `default_open`, `sidebar_id`, `side`, `variant`,
  `collapsible`, `rail`, `aria_label`, `aria_labelled_by`, `shell_mode`, and
  `id` forward the existing Sidebar and shell contract;
- navigation-enabled output carries one keyed Sidebar runtime root with its
  initial state; navigation-disabled output carries no Sidebar runtime
  attributes;
- `sidebar_id` and `sidebar_key` use the shared safe ASCII identifier grammar;
  a Sidebar trigger targets the exact emitted `sidebar_id`.

The caller supplies named `sidebar` and `page` branches. The Sidebar branch is
composed from existing public Sidebar component macros, never from an
arbitrary raw HTML string. The page branch calls `moo.page`, whose named
regions are `header`, required `main`, and optional `footer`. A page emits one
page root with `data-slot="page"` and exactly one
`<main id="main-content" tabindex="-1">` focus target; the existing catalog
skip link targets that element. The page root is the only page data-slot in
this v1 contract; the fixed main focus target is not caller-renamable and a
page caller cannot emit a second main region.

The public `moo.page` signature is intentionally small: `width` is one of the
native Bootstrap container names listed below, `id` is an optional validated
identifier, and the optional `header_width` accepts that same closed set for a
header that deliberately needs a different native rail. When omitted,
`header_width` resolves to `width`, preserving one dynamic container width for
all page regions. It does not accept `main_class`, `extra_class`, arbitrary
class strings, or any other region-specific styling inputs. Layout callers
provide semantic named regions and use the public component/Bootstrap utility
contract for any content styling.

Layouts accept semantic caller content, not application routes, ORM data,
authorization decisions, or consumer-specific CSS. Consumers must use named
callers and public data/ARIA hooks instead of deep XPath or copied shell
markup.

All consumer-provided string attributes and caller/slot content are HTML
escaped at the layout boundary. Escaping does not replace validation: every
identifier-like value still has to pass the shared
`^[A-Za-z][A-Za-z0-9_-]*$` grammar before it is used for IDs, selector targets,
ARIA relationships, or persistence keys. Trusted output from an existing
public Moo component is admitted only through the named composition boundary;
it does not create a raw HTML-string slot or bypass the public contract.

## Page rails and regions

The Page main-content rail carries `data-page-container`; the header and
footer rails do not. It is a named `moo-page` inline-size query container,
measuring usable width after the native Bootstrap container's max-width and
padding. Sidebar expansion, collapse, overlay, or absence changes the rail
geometry without a Sidebar listener or a page reload. An opt-in
`class="row" data-layout="page-grid"` retains Bootstrap gutters and direct
items with a base `col-N` class may add `data-page-col-sm`, `-md`, `-lg`,
`-xl`, or `-xxl` spans from 1 through 12. These use the matching Bootstrap
thresholds 576/768/992/1200/1400px against the rail, not the viewport.
Do not mix viewport `col-sm-*` classes with page-column attributes on one
item. Companion content may use `data-page-show-from="lg"` or
`data-page-hide-from="lg"` (any of the five thresholds); the compact branch
is the fallback without container-query support. Place these visibility
markers on neutral block wrappers because the visible state uses `display:
block`; keep any flex/grid display on a child inside the wrapper. This is a
public Core contract, not a Portal- or Catalog-specific state hook.

`moo.page(width="xl", id="", header_width=none)` emits a full-width page
surface. Each emitted semantic region has one native Bootstrap inner container;
the outer region surface remains full-width. `width` selects the shared native
rail for header, main, and footer by default. A caller may give `header_width`
one of those same native values when application chrome deliberately needs a
different rail, without requiring header content to share incidental markup
with main or footer.

The only accepted width values and native Bootstrap mappings are:

| `page.width` / `page.header_width` | Inner class |
| --- | --- |
| `base` | `.container` |
| `sm` | `.container-sm` |
| `md` | `.container-md` |
| `lg` | `.container-lg` |
| `xl` | `.container-xl` |
| `xxl` | `.container-xxl` |
| `fluid` | `.container-fluid` |

`xl` is the default. `fluid` keeps Bootstrap's native gutters. `header_width`
defaults to `width`; the Catalog explicitly uses `header_width="fluid"` for
its global control bar. Layouts do not introduce a second max-width, spacing,
bleed, or container system, and do not accept arbitrary `extra_class` inputs.

## Shell and scroll behavior

`app.shell_mode` selects the existing shell geometry. In viewport and
desktop-contained modes, the page root owns the bounded scroll context while
the document does not compete for page scroll. In mobile-contained mode, the
existing auto-height document flow is preserved. A standalone `page` has no
forced viewport height or intrinsic scroll owner and uses normal document
scrolling.

Header, main, and footer remain normal-flow semantic regions in v1. Direction,
responsive behavior, Sidebar side, focus, overlay placement, and theme are
validated by the HTML browser evidence matrix.

## Source and evidence ownership

The HTML repository is canonical:

- registry: `src/registry/layouts.json`;
- evidence: `src/certification/layout-evidence.json`;
- implementation: `src/layouts/`;
- tests and served fixtures remain owned by this repository.

Task 1 keeps component and layout ownership mechanically separate. The
component registry and certification inventory remain the exact 45-entry
baseline. The source-boundary test recognizes the finite macro inventory owned
by those component files. The removed RC6 transition names
`sidebar_provider` and `sidebar_inset` are not an allowed source exception:
active source and fixtures must contain no executable definition, call,
selector, data-slot, alias, or fallback for them. They may occur only in
explicit negative tests and historical documentation. Any other macro outside
`src/layouts/` is a boundary failure; a new component-owned helper must be
added to the reviewed component inventory and its finite recognition rule
rather than silently becoming a layout macro.

`ui-astro`, `ui-php`, and `ui-odoo` provide native ports of the same public
`app`/`page` names, DOM/data-slot contract, tokens, accessibility rules,
direction behavior, and responsive behavior. They must not execute Jinja or
derive a different shell. If a required primitive, layout capability, or
contract detail is missing, the gap returns to `ui-html`; a consumer must not
close it with local markup, CSS, ESM, or a wrapper layout.

## Release boundary

RC6 remains immutable and does not gain a layout runtime artifact or npm
export. RC7 is the intentional breaking boundary: the accepted HTML release
must contain the direct `app`/`page` topology and zero executable references
to `sidebar_provider`, `sidebar_inset`, or their old inset selectors.

The immutable RC7 release handoff is now recorded:

- Immutable RC7 release: v1.0.0-rc.7; peeled commit 68088426a93f62020a3f242c1035d6ff432ea960.
- Tag: `v1.0.0-rc.7`
- Peeled commit: `68088426a93f62020a3f242c1035d6ff432ea960`
- Package: `@wpmoo/ui@1.0.0-rc.7`, published under npm's `rc` dist-tag
- Layout evidence revision: `src/certification/layout-evidence.json`,
  SHA-256 `d77748717fe67ba0bca5e5f028472fafca0ae66d025e54d4bd6d41363a1b8c26`
- RC7 API-freeze revision: `src/certification/api-freeze-1.0.0-rc.7.json`,
  SHA-256 `6b37d3da7e55b9eaf4d01149898e44579dedd4e69ee63e7d4a807a7682de727d`
- Core CSS hashes: `moo-ui.css`
  `b75aef31d64aff343ea41b703c52005ad1f09b623933f36cf0e8c526e1892fa2`,
  `moo-ui.min.css`
  `2fb1833e0a7f93793c9565ebf8510172ae4891c8a778b9aa4a18448c5d291470`,
  `moo.css`
  `44296c654ffc23abeedf7732a471020763eb291b353d4b752383d83fbdbf2dc2`,
  and `moo.min.css`
  `acfb2ec08cd4bb4bf8bf0dd8e17da86e482c0e3a19443f54481cab723e0aae4b`

The release tier passed with 1,273 tests and two expected skips; the build,
package-boundary verification, and no-publish/no-tag rehearsal also passed.
The accepted release contains the direct `app` > `sidebar` + `page` sibling
topology, named `header`/`main`/optional `footer` page regions, and zero
executable references to `sidebar_provider`, `sidebar_inset`, or their old
inset selectors. Adapters must consume this immutable tag and commit, never a
moving branch or dirty checkout. RC6's immutable `v1.0.0-rc.6` tag remains at
`67e7310b80d64189f49e7e9b3ee6b35591c2f25e` and is unchanged.

The canonical source paths are `src/layouts/page.html.jinja`,
`src/layouts/app.html.jinja`, and the existing Sidebar anatomy exports in
`src/components/sidebar.html.jinja`. The required public composition parts
are `sidebar`, `sidebar_header`, `sidebar_content`, and `sidebar_footer`; the
page regions are the named `header`, `main`, and optional `footer` callers.
Jinja files and generated catalog pages are build-time/documentation artifacts,
not executable Astro, PHP, or Odoo runtime implementations. Each adapter must
implement the same rendered contract natively from the immutable RC7 release.

RC7 deliberately provides no backward-compatible alias, fallback, or legacy
data attribute for the removed shell macros. Any future `dist/layouts.json`,
npm layout export, or other layout runtime artifact requires a separate
API-freeze and package-boundary decision; it is not added to RC6.

Astro, PHP, and Odoo ports may begin only from the immutable RC7 tag and commit
recorded by the HTML release handoff. Portal consumes the accepted Odoo port;
it does not copy or recreate the layout system. Any future artifact or npm
export requires a separate API-freeze and package-boundary decision.
