# Package Surface Decisions

This file records package-surface decisions that are intentionally broader
than one component page.

## Adapter Runtime Loading

Each optional component has its own ESM entrypoint (`combobox.js`,
`datatable.js`, `sidebar.js` and so on), and that module is the canonical one.
Host adapters (Astro, Odoo, PHP) load a component through its own module, only
on pages that render the component. The aggregate `moo-ui.js` remains for hosts
that want every component at once. It bundles its own copies of the component
classes, so its constructors are not the component modules' constructors: an
instance created through one is not found through the other, and a page that
loads both carries the shared components twice. Adapters therefore do not mix
the two for one component. This rule adds no export and needs no release;
making the aggregate re-export the component modules, so both share one
instance registry, would be a later Core change.

## 2.6.0 Logo Cloud, Card Carousel, External Link and API Inventory

Logo Cloud adds the `.logo-cloud` namespace without a runtime. Its public
owner tokens are `--moo-logo-cloud-width`, `--moo-logo-cloud-height`,
`--moo-logo-cloud-columns` and `--moo-logo-cloud-sheet-bg`. In dark mode
light and dark of a logo change places by default; `.logo-cloud-image-mono`,
`-keep`, `-sheet` and the pair `-light` and `-dark` choose another appearance.
Lines, headings and brand colours around the logos stay with the site.

Card Carousel adds the `.card-carousel` namespace and the optional
`@wpmoo/ui/card-carousel.js` entrypoint with the default `CardCarousel` class and the
named `initCardCarousels` helper; the aggregate ESM also exports the class.
Importing the module does not scan the document. It is not an option of
Bootstrap's Carousel, which shows one slide, hides the others from assistive
technology and needs script. The public owner tokens are
`--moo-card-carousel-columns`, `--moo-card-carousel-gap` and
`--moo-card-carousel-room`; `data-card-carousel-ready`, `--moo-card-carousel-from` and
`--moo-card-carousel-share` are internal.

The `external-link` utility draws an arrow after a link's text. Bootstrap's
`.icon-link` needs an SVG in the markup of every link, which links from
Markdown do not have. Hosts decide which links take the class and add the text
for assistive technology.

Input, Select and Textarea gain `name` and `input_attrs`, Input gains nine
native types, and Data Table gains `labels`. All are additive. Data Table's
pagination now renders its ellipsis, which was printed as an escape sequence.

From this version on `scripts/record-api-freeze.py` records the public API of
every version in `src/certification/api-freeze-<version>.json`, and a test
fails while the current version has none. The versions 2.0.0 to 2.5.0 have no
inventory. Existing exports and peer ranges are preserved. These additions
require a minor release; certification remains preview.

## 2.5.0 Image Note

Image Note adds the `.image-note` namespace, with `.image-note-end` for the
other bottom corner, and the optional
`@wpmoo/ui/image-note.js` entrypoint with the default `ImageNote` class and
the named `initImageNotes` helper; the aggregate ESM also exports the class.
Importing the module does not scan the document. The component is a native
`details` element rather than a Popover option: Core's Popover hides its arrow,
keeps its text in an attribute and needs script to open, while a credit must
stay in the page and open without script. Hover shows the note where
`::details-content` is supported, and focus alone never opens it. The runtime
sets `data-image-note-dismissed` and `--moo-image-note-shift`; both are
internal. `--moo-image-note-sign-color` and `--moo-image-note-sign-bg` are the
public owner tokens. Existing exports and peer ranges are preserved. These
additions require a minor release; certification remains preview.

## 2.4.0 Site Header, Checkbox Group and Choice Cards

Site Header is a block composed from Bootstrap's navbar and offcanvas with
Moo macros; its Jinja recipe stays outside npm. The navbar and offcanvas SCSS
partials it needs ship with the package. Button gains `aria_controls`, Nav
Item gains `item_class`, and Dropdown accepts a native nav-link trigger; all
three are additive and leave existing output unchanged. Checkbox Group adds
the `.checkbox-group` legend reset and reuses the choice-card classes. Choice
cards change visibly: the native control moves from the top-trailing corner
to the start of the card on the label's vertical centre, and cards accept an
image as square media. No ESM entrypoint is added; existing exports and peer
ranges are preserved. These additions require a minor release; certification
remains preview.

## 2.3.0 Consent Block

Consent adds the optional `@wpmoo/ui/consent.js` entrypoint with
`ConsentManager`, `initConsent` and `consentRevision`; `ConsentManager` is also
exported from the aggregate ESM. Importing the module does not scan the
document. The block is composed from Card, Accordion, Switch, Button, Checkbox
and Table and adds no CSS. Accordion items gain an optional `action` beside the
trigger, and Button gains `consent_open` and `consent_grant`; both are additive
and leave existing output unchanged. The stored record and the revision rule
are public contracts that host adapters implement. Jinja recipes and the
catalog page remain outside npm. Existing exports and peer ranges are preserved.
These additions require a minor release; certification remains preview.

## 2.2.0 Item and Media Blocks

Item adds the `.item` namespace for linked or static media/content/action rows.
Image Gallery adds the optional `@wpmoo/ui/image-gallery.js` entrypoint with
the default `ImageGallery` class and named `initImageGalleries` helper.
The aggregate ESM also exports the `ImageGallery` class.
Importing the module does not scan the document. Bootstrap Modal and Carousel
retain plugin ownership; hosts initialize the gallery explicitly and keep native
thumbnail links as the no-JavaScript fallback.

Gallery styles cover justified rows, responsive strips, the lightbox stage and
slideshow progress. The full stylesheet adds the 3x2 ratio and column utilities.
Video Dialog composes Button and Dialog, with the reduced-motion-aware
`animate-breathe` utility. Dialog's optional `fullscreen_down` adds native
Bootstrap responsive full-screen classes without changing its default output.
Jinja recipes, catalog guides, artwork and sitemap output remain outside npm.
Existing exports and peer ranges are preserved. These additions require a minor
release; certification remains preview.

## 2.1.1 Page Title Weight and Component Fixes

The page-title Typography role follows `--moo-heading-font-weight` on its
owner. The default remains 600 and an explicit weight utility still takes
precedence. See the [component fixes](https://github.com/wpmoo-org/ui/pull/116)
for the affected runtime behavior.

## 2.1.0 Owner Options and Document Shell

Hosts can initialize `PasswordRequirements` with an optional `options.messages`
map for translated feedback. It supports `met` (`✓ %s`), `missing` (`— %s`),
`remaining` (`Remaining: %s`), `complete` and `analysis`. In the first three
templates, the component substitutes the first `%s` with the rule label or
remaining count. It inserts feedback as text and uses the English default for
each omitted key. Hosts supply translated rule labels and confirmation text
through the existing markup and policy.

Resolved theme owners expose `--moo-heading-font-weight`, with a default of 600
from the `$moo-heading-font-weight` Sass setting. See the
[body typography contract](BODY_TYPOGRAPHY.md) for affected headings.

The `document` App shell mode uses `navigation="none"` and gives the document
ownership of scrolling. The footer follows content and reaches the viewport
bottom on short pages. See the [document shell contract](DOCUMENT_SHELL.md)
and the Layout catalog's Document preview.

## 2.0.0 External Chart vendors and Password Requirements

The four compiled CSS artifacts change only in the version shown in the Moo UI
license banner. The two normalized CSS checksum fixtures advance from 1.6.0 to
2.0.0 only after replacing the new banner with the old one reproduces both prior
accepted checksums. Selectors, declarations, tokens, geometry and fonts stay
unchanged.

The maintainer requests Chart.js and color outside Moo's npm archive. This major
changes the former self-contained Chart install contract: `chart.js` and
`chart.min.js` retain the `chart.js/auto` import and require the optional Chart.js
peer (`>=4.6.1 <5`). npm Chart consumers install it explicitly; color remains its
transitive dependency. Native browser/CDN consumers supply an import map for
both vendors before importing MooChart. No browser global or implicit CDN fetch
is introduced. The existing synchronous standalone API and lazy aggregate
`loadChart()` identity/lifecycle remain unchanged. Other modules do not require
Chart.js; the aggregate needs it only when the loader is called.

The catalog copies exact locked native ESM files and unchanged licenses into
site-dist/vendor, outside npm. CodePen HTML exports carry the version-pinned
external vendor map. Historical 1.x API freezes remain immutable descriptions
of the old install profile, explicitly superseded only for this Chart runtime
packaging boundary and the repository-only ASSET_LICENSE file.

The npm archive excludes `ASSET_LICENSE.md`; visual assets and their license
stay in the repository/catalog. `LICENSE` contains only WPMoo MIT.
`THIRD_PARTY_NOTICES.md` stays separate and describes actual distribution,
including Bootstrap-derived full CSS; Chart/color licenses stay with vendors.
Dependency PR112 supplies Chart.js4.6.1; PR113 supplies development tools
coverage7.17.0 and Playwright1.64.1. No new public export is added by vendoring.

The additive `password-requirements.js` entrypoint and named aggregate
`PasswordRequirements` export share one constructor and instance map across
standalone, expanded and minified aggregates. Keep the adjacent standalone file
when self-hosting an aggregate. Imports never initialize or scan the document.
Explicit `getOrCreateInstance(fieldset, options)` is synchronous; `ready` is a
resolved promise for host lifecycle compatibility. `getInstance` never creates.
`dispose()` removes listeners and restores the original row/summary text,
classes, visibility, submit disabled state and Tooltip wrapper placement/ARIA.
An existing host Tooltip retains its original enabled/disabled state on disposal.
Synchronous initialization failures roll back the component's changes.

The identified Fieldset carries JSON `data-password-requirements`:

```json
{
  "input": "password",
  "confirmation": "password-confirm",
  "submit": "password-submit",
  "policy": {
    "version": 3,
    "minlength": 12,
    "maxlength": 128,
    "whitespace": " \t\r\n",
    "rules": [
      {"key": "length", "label": "At least 12 characters"},
      {"key": "case", "label": "Upper and lower case"},
      {"key": "number", "label": "At least one number"},
      {"key": "symbol", "label": "At least one symbol"},
      {"key": "maximum", "label": "At most 128 characters", "warning": true}
    ]
  }
}
```

Confirmation and submit IDs are optional; a configured confirmation must resolve
to a different password control, never the original input. Password controls must share the
Fieldset's form and nearest `.moo-ui` owner. `minlength` is a positive integer;
`maxlength` is an integer between it and128. Rules use unique keys from the
shown set; length and maximum are mandatory. Each rule names a local description
`<fieldset-id>-<key>`; also provide `<fieldset-id>-summary`, a polite live region,
and `<fieldset-id>-confirmation` if confirmation is configured. A submit binding
requires a same-form submit control and a local Tooltip trigger with ID
`<fieldset-id>-submit-hint`, plus Bootstrap Tooltip available on the window.
Host markup should start submit disabled to avoid a pre-initialization gap.
The controller temporarily wraps that original submit control; it neither
replaces the form endpoint nor submits a password. An invalid gate cancels
submit events. Server validation is always authoritative.

Requirements count Unicode code points, normalize with NFKC for classification,
and trim only host-declared outer whitespace for minimum length. Maximum applies
to both raw and normalized lengths. Confirmation compares the original values.
Core sends or stores no credentials, includes no password dictionaries and does
not label requirements-only results as Weak/Strong. Optional trusted
`options.analyze(normalizedValue)` receives a nonempty, trimmed value within the
maximum and must synchronously return `{met: boolean, score: integer 0..4}`.
Its Boolean result is an additional gate condition; its score alone is not.
The host owns the analyzer, localization, privacy, dictionary maintenance and
server-policy compatibility. Invalid/throwing analysis fails the gate closed.
`options.onChange(states, active, score)` receives only `{key, met}` states and
a host score or `null`; it does not receive the password. `passwordRequirementStates`
is also exported as a pure requirement evaluator for validated version3 policies.

Field Description adds live/hidden/list-item/class options; Field Group adds
native list and aria-hidden composition; Fieldset adds identity, legend classes
and escaped requirements metadata. Input adds autocomplete; Button adds escaped
identity. Tooltip adds identity/hidden to both branches and an optional disabled
control wrapper; HTML/custom href combinations on that wrapper are rejected.
Default markup, CSS and Bootstrap peers are unchanged. No new third-party
dependency is added. Earlier unreleased engine-specific version2 metadata is
not this public contract. This change does not migrate any Odoo/Portal policy.

## 1.5.0 Additive Component Features

Release 1.5.0 adds `@wpmoo/ui/floating-panel.js` and the named `FloatingPanel`
export on the aggregate Moo UI module. Initialization is explicit through
`FloatingPanel.getOrCreateInstance(panel)`; `dispose()` releases listeners and
restores the original hidden state and launcher ARIA attributes. Merely importing
the module never scans or changes the document.
`FloatingPanel.getInstance(panel)` returns the current controller or `null`
without initializing one. Reinitialization rereads available persistent storage;
in-memory entries retain only unsaved local intent after a storage write fails.

The non-modal panel uses `data-floating-panel` with an element id. Plain Button
controls target that id with `data-floating-panel-open` and
`data-floating-panel-dismiss`; dismiss controls belong inside the panel. Controls
and panel share the nearest `.moo-ui` boundary. An optional
`data-floating-panel-key` persists dismissal in browser local storage under the
`moo-floating-panel:` prefix, with in-memory fallback when storage is unavailable.
Applications own account-specific keys, task state and authorization; persistence
is a UI preference, not a server-side account setting. There is no backdrop,
focus trap or page scroll lock. The Card catalog composes the public module with
Progress, Collapsible and Navigation; it does not implement a second controller.
Storage keys identify a preference across the origin, not a DOM owner: use
distinct account-and-surface keys for independent preferences. Disposal does not
erase the saved preference; reinitialization intentionally reapplies it. Keyboard
users activate the ordinary dismiss button; this non-modal persistent surface
does not claim dialog-style Escape dismissal.
Keyed markup starts hidden until explicit initialization resolves the preference,
avoiding a flash of a previously dismissed panel. Unkeyed markup remains visible
without JavaScript. Dismissal returns focus to the usable opening launcher, or
an enabled, visible same-owner fallback.

Progress adds an opt-in SVG circle with exact fractional progress and numeric
ARIA values. Collapsible adds a trusted composed header and content utilities;
Navigation adds escaped icon-frame utilities. Switch adds native string `name`
and optional `value` attributes without submission or persistence JavaScript.
Defaults, existing exports, Sass/CSS surfaces, Bootstrap peers and dependency
versions are preserved. This additive public runtime/export is a minor release,
not a patch. Certification remains in preview.

## 1.4.3 Compatible Fixes

Release 1.4.3 packages the accepted document-scrollbar first-paint and overlay
visibility-baseline fixes, alongside catalog preview sizing, Pages hosting and
technical SEO corrections. It preserves the 1.4.2 export paths, file inventory,
Bootstrap peer range and explicit optional-module lifecycle. Certification stays
in preview. The package, lockfile, banners, conformance assets and integrity
records move together; merging the version bump starts the existing release
chain after the normal PR gates.

## Document Scrollbar First Paint (2026-10-29)

The shared state bootstrap prepares hidden native document-scrollbar geometry
for the explicit first-body document owner before content is parsed. It uses
the existing `html.scrollbar-overlay-native` bridge without page-specific CSS
or a second scrollbar implementation. Embedded and unmarked owners do not
change document scrolling. The hidden-native default also applies without an
overlay instance; native touch, wheel and keyboard scrolling remain available.
Overlay initialization remains explicit; it adopts
the pre-bootstrap visibility baseline so disposal and native-mode controls can
restore the host's original scrollbar. Existing print, forced-color and
horizontal-overflow fallbacks remain owned by the public scrollbar module.

## Catalog Hosting and Development (2026-10-29)

The static catalog builds into `site-dist/` and the connected Cloudflare Pages
project owns Git-based deployment. Wrangler is not a build or product-runtime
dependency. Retire its development dependency, root configuration and optional
CLI deploy/preview scripts. Local development keeps the existing Python
build/watch/server entrypoint through `npm run dev`.

The Python development server serves the generated files; it does not emulate
Cloudflare's `_headers` or error-document routing. Verify those hosting rules
through a Pages preview deployment. Wrangler retirement preserves public npm
exports, file inventory, Bootstrap peers and component lifecycle contracts.

UI CI, nightly certification and npm publishing pin Ubuntu 26.04 with
Python 3.11.18, which has a matching official Actions toolcache artifact. This
replaces the unsupported Python 3.11.5 / Ubuntu 26.04 combination. Existing
test tiers, permissions, release guards and publication approval remain unchanged.

## 1.4.2 Compatible Fixes

Field Description and Field Error consume the existing owner-resolved
`--moo-small-font-size` token, matching Typography Small's default0.75rem and
runtime customization in full and scoped stylesheets. Feedback colours, zero
top margin, Field spacing, native validation, markup and ARIA associations
remain unchanged. There is no new token, component prop, dependency, export,
ESM behavior or adapter-specific override. This compatible visual correction
is a patch to1.4.1, not a new public component or API release.

New catalog CodePen exports deliberately follow npm's stable `@latest` tag for
Moo CSS and Moo ESM, including inline DataTable/Chart demo imports. The shared
demo loader already derives its Moo runtime version from the linked stylesheet;
that preserves explicitly pinned saved Pens while new exports follow `latest`.
This is a catalog delivery policy, not a package export/lifecycle change or
permission to float installation docs, adapter locks or production dependencies.
Updates take effect on reload subject to CDN caching; independent tag requests
are not an atomic asset snapshot during publication. Stored markup and inline
demo logic do not update automatically. Pin both CSS and explicit module imports
when an immutable reproduction is needed. Existing saved versioned URLs are not
retroactively rewritten, and Bootstrap's existing compatibility policy is unchanged.
The live tag can advance across major versions; it is not a compatibility pin.

The accepted appearance is protected by the Field parity browser contract in
16 stylesheet/theme/direction/viewport profiles, with a visible error linked
to its invalid control and both feedback roles following owner customization.
Certification stays in preview. Release-specific validation is still required;
merging the version bump to main starts the existing automatic release chain.

## 1.4.1 Compatible Fixes

Field applies its existing medium label weight to nested composite-control
labels without changing label association or spacing defaults. Enabled form
prompts use the existing secondary-text token instead of the disabled tone.
Native Select callers explicitly annotate prompt options with
`data-placeholder="true"`; ordinary empty/zero values, disabled options and
multiple/listbox modes keep their native meaning. Native `:checked` owns colour
updates, including direct value assignment and form reset; no Select runtime is
added. Date Picker exposes `data-datepicker-empty="true|false"` on its existing
visible label and synchronizes it through its existing controller lifecycle.
A valid start date makes a partial range selected, not empty. Prompt and selected
date text use normal Input weight; interactive/invalid/disabled Button colours
retain ownership.

These opt-in annotations correct empty-selection presentation without replacing
existing markup, value semantics, exports, peers, dependencies or default
interaction behavior. This is a compatible patch to 1.4.0, not a new component
release. Jinja producer options remain outside the npm API; their rendered
state hooks are documented on the public component pages. Host adapters adopt
the annotations independently through identified artifact intake.

The accepted appearance is protected by the Field parity browser contracts,
Select and Date Picker rendering/state tests, and accepted stylesheet baselines.
Release-specific checks remain required. Certification stays in preview;
merging to main starts the existing automatic tag/publish/release chain.

## 1.4.0 Compatible Additions

The release target adds `@wpmoo/ui/overlay-scrollbar.js`, its aggregate
`OverlayScrollbar` export and documented opt-in Sass styling. The document or
same-owner element remains the native scrollport; initialization is explicit
and paired with disposal. Forced colors, printing and horizontal overflow keep
native scrollbars. Existing exports, component defaults, peers and dependencies
remain compatible with 1.3.0. This additive public surface requires a minor
release rather than reusing the already published 1.3.0 version.

Logical `text-start`/`text-end` utilities share one standalone/scoped definition.
The catalog consumes the shared scrollbar, fades compact TOC and Separator
together, preserves native fragments and input, removes the competing Charts
navigator and wraps long Installation URLs with Bootstrap utilities.

Theme token restoration remains owner-local. Separate catalog direction
bootstrap owns document-direction observation and physical Sidebar placement;
it does not change public Core Sidebar ownership.

The explicit document-scroll option has one native-visibility bridge outside
the owner: `html.scrollbar-overlay-native` controls only `scrollbar-width`,
with `::-webkit-scrollbar` controlling only `display`. Exact print/forced-color
fallback restores native visibility. This exception does not permit document
theme tokens, typography or layout rules. Contract tests constrain the exact
selectors, property/value/priority pairs and media context, with mutation cases
rejecting wider selectors, extra declarations and theme/layout leakage.

Candidate gate definitions: [scrollbar browser contracts](../../tests/test_overlay_scrollbar_browser.py),
[catalog reading chrome](../../tests/test_catalog_reading_chrome_browser.py),
[direction/first-paint browser contracts](../../tests/test_catalog_browser.py),
[native visibility boundary/mutation checks](../../tests/test_css_contract.py),
[package verification](../../tests/test_package.py) and
[tarball identity checks](../../tests/test_package_release.py).
These define required verification; they are not a final passing release attestation.
Verification remains release-specific. Component certification stays in preview;
unexecuted browser/device checks are not inferred from the version increment.
Merging this version to main starts the existing automatic tag/publish/release
chain, so release readiness must be established before the maintainer merges.

## 1.3.0 Compatible Additions

Accordion gains an optional plus/minus indicator through the additive
`data-accordion-indicator="plus-minus"` and `data-accordion-plus` markup hooks.
The default chevron, Bootstrap Collapse ownership, existing classes and
ARIA relationships remain compatible. The shared Accordion Panels recipe
composes those hooks with Bootstrap utilities for separate bordered panels,
neutral action labels, stable heading fragments and single/multiple-open modes.
Its catalog examples retain their authored SVG paths and render at native size.

Jinja recipe signatures are catalog producer inputs and are excluded from npm.
The additive indicator CSS/HTML contract is distributed; this meaningful public
surface addition makes the release minor. Public exports, file globs, peers,
dependencies and optional ESM lifecycle remain unchanged from 1.2.2.

Alert preserves explicit SVG width and height independently, applying its 1rem
defaults only to unspecified dimensions. Existing default icons retain their size.
This compatible correction accompanies the Accordion additions.

Verification: [Accordion contracts](../../tests/test_accordion.py),
[Panels contracts](../../tests/test_accordion_panels.py),
[Panels browser checks](../../tests/test_accordion_panels_browser.py) and
[Alert browser checks](../../tests/test_alert_browser.py) cover the accepted
markup, indicator interaction, themes, direction, containment and sizing.
Component certification remains in preview; this release does not promote
the accepted catalog examples to certified components.

## 1.2.2 Compatible Fixes

Navigation preserves parent hover throughout a submenu, resolves active fill
within each navigation group, and excludes disabled controls from hover
ownership. Existing Bootstrap active-background variables carry this correction;
no new public class or selector contract, token, ESM lifecycle or export is introduced.

The catalog's internal DataTable Jinja producer preserves readable column
minimums and native percentage widths. Its optional `min_width` input is not an
npm API: Jinja templates and their signatures are outside the distributed package
and public compatibility boundary. The rendered table uses existing header width
declarations and the existing responsive frame. This release preserves the
1.2.1 package contract and is a patch release.

Verification: [Navigation hover contracts](../../tests/test_navigation_hover_browser.py)
cover submenu ownership, disabled controls, themes and directions;
[DataTable browser contracts](../../tests/test_datatable_browser.py) cover
readable minimums, opt-out, rem scaling, percentage sizing and contained scrolling.
The [DataTable template contracts](../../tests/test_datatable.py) also verify
escaped width attributes and rejection of percentage minimums. These inputs
remain trusted application CSS lengths, not an untrusted CSS sanitizer API.

Development-only updates combine the accessibility checker from dependency PR
#98 (`axe-core` 4.14.0) with the newer catalog toolchain from #102 (`wrangler`
4.149.0 and transitive `sharp` 0.35.5). Both remain dev-only, and the Wrangler
manifest range is unchanged. The existing Node 22 development/CI runtime meets
the updated tools' requirements. Public peers, exports and distributed file
inventory are unchanged; these updates retain the patch classification.

Verification: comparison with `6733da1` confirms unchanged manifest exports,
file globs, side effects, peer dependencies, scripts and Wrangler range; the
combined lock marks axe-core, Wrangler and Sharp as dev-only. The existing
boundary recorder builds the candidate and confirms the same 103 approved npm
inventory paths. The package metadata and inventory contracts in
[test_core_docs_boundary.py](../../tests/test_core_docs_boundary.py) protect
these checks, and the release gate revalidates the prepared tarball itself.

## 1.2.1 Compatible Fixes

DataTable composes the existing Empty presentation while retaining its own
live region, visibility, result messages and filter-reset action. Legacy empty
title and description hooks remain supported. Catalog release notes show one
current version and link earlier releases to GitHub. Export paths and explicit
ESM lifecycle contracts are unchanged; this is a patch release.
Unchecked checkbox borders inside semantic Alerts inherit the Alert foreground
while checked, indeterminate, invalid and keyboard-focus states retain their
existing control behavior.

## 1.2.0 Compatible Additions

The next minor release adds the public Empty surface and optional Tabs content
height while preserving the frozen 1.1.0 package exports and runtime contracts.
Empty supplies a standard dashed boundary, text, icon and action presentation;
Bootstrap utilities remain caller-controlled overrides. Tabs retains stable
height by default and permits content height through an optional argument.

App container sizing, release job budgets and initial-branch scan ranges are
compatible fixes in the same release. Empty remains a source-only certification
candidate; its catalog availability does not promote release certification.
Historical API inventories and published source archive hashes remain intact.

The source-only boundary is verified by the certification-candidate checks in
[test_empty.py](../../tests/test_empty.py). The released 1.1.0 TOC/API surface
is protected by `test_1_1_api_freeze_preserves_the_released_toc_surface` in
[test_certification_contract.py](../../tests/test_certification_contract.py).
A separate 1.2.0 export inventory is not planned for this additive release:
the exported paths and ESM lifecycle contracts are unchanged, so the immutable
1.1.0 inventory remains their compatibility guard.

## 1.0.0 Stable Public Contract

The stable package preserves RC11's exports, packed file inventory, public Sass
configuration, CSS hooks and optional runtime lifecycle. The current inventory
is `src/certification/api-freeze-1.0.0.json`; the RC11 inventory is unchanged as a
historical removal guard. The version promotion adds no component or behavior.

Compatible additions after this freeze belong to 1.1.0. Removing or incompatibly
changing a documented public contract requires a new major release. Package
stability does not promote component certification: the manifest remains
`preview`, with manual accessibility and browser/device evidence still governed
by SUPPORT.md. Consumer release pins follow publication and their own validation.

## 1.0.0-rc.11 Entrypoints and Feature Freeze

RC11 preserves the RC10 package exports, public Sass configuration and runtime
contracts. Connected Steps navigation uses `nav_menu(style="steps")` and the
item's independent `completed` state. Its public CSS hooks are `.nav-steps` and
`data-nav-completed="true"`; the current route does not imply completion.

The scoped `.border-dashed` utility changes only border style. Surfaces with
borders declared on all four sides, such as Card or an element with `.border`,
keep their border width, color and radius. A directional border alone does not
meet that precondition; use `.border` first when a full outline is intended.
Its Sass partial is packaged through the
existing source glob and included by both full and scoped CSS entrypoints;
there is no additional stylesheet or JavaScript entrypoint. The catalog groups
Border and Scroll Fade under Utilities.

The RC11 inventory established the feature freeze for stable 1.0.0. Work toward
that checkpoint is limited to necessary bug fixes, verification and release
preparation; new capabilities belong to 1.1.0. Historical inventories stay
unchanged as removal guards. Preview certification remains explicit until the
separate certification gates are satisfied. Adapter release pins follow
publication and their own consumer validation.

## 1.0.0-rc.10 Entrypoints

RC10 preserves the RC9 state bootstrap and release manifest. It adds the public,
side-effect-free `./sheet.js` ESM entrypoint and the aggregate's named
`initSheets(root)` export. Initialization is explicit and delegates opening to
Bootstrap Offcanvas; importing the module never scans the document.

On 2026-10-03 the maintainer approved deferring Chart dependencies until use.
The aggregate replaces its synchronous named/default-namespace `Chart` export
with `loadChart()`, which returns a promise for the standalone Moo Chart
constructor. Both aggregate variants dynamically import the adjacent
`chart.js`; repeated calls use the native ESM module cache and share the direct
module's instance registry. Hosts must keep that asset beside the aggregate and
handle any rejected loading promise. The standalone `chart.js`/`chart.min.js`
APIs and package file/export paths remain unchanged. Chart.js and its color
dependency are bundled only into the standalone Chart assets, retaining their
license notices there. Historical aggregate records describe the earlier
synchronous API; the current RC10 freeze records this approved migration.

The current API inventory records the exact package exports/files and runtime
exports. Historical freezes remain removal guards. Radio Group choice cards,
responsive DataTable behavior and Body typography consume the existing CSS/Sass
entrypoints without introducing another runtime or stylesheet export.

Release-facing links use RC10 in the candidate commit. Adapter release pins
must follow publication and consumer validation; local release preparation does
not establish a published artifact or a certified component set.

## 1.0.0-rc.9 Entrypoints

RC9 replaces the public classic browser export
`./theme-prepaint.js` with `./state.js`. The script restores Theme and
Direction on a resolved Moo owner, or Sidebar state on a keyed Sidebar wrapper,
when invoked as the first child of that owner. The release manifest hashes the
new script bytes. This is a breaking export rename; no alias is shipped.
Adapter release pins must be updated after RC9 publication and consumer tests.
Release-facing documentation links, including third-party notices and the CDN
example, point at RC9 in the release commit. The release flow accepts the
short propagation window and requires no second merge to repoint those links.

## 1.0.0-rc.8 Entrypoints

RC8 carries the RC7 public package surface forward and adds two deliberately
small release-facing contracts: `./theme-prepaint.js` is the classic,
placement-dependent browser prepaint script, and `./release-manifest.json` is
the metadata entrypoint that records SHA-256 hashes for the adapter-facing
`./moo.css`, `./moo-ui.css`, and `./theme-prepaint.js` bytes. The prepaint file
is not an ESM runtime entrypoint and must be placed before the first themed
content; hosts must consume the published bytes rather than copying source.
Catalog CodePen URLs intentionally use the active `package.json` version,
including the RC8 release candidate. The release flow accepts the brief CDN
propagation window after the release tag is created; a second synchronization
merge solely to change CodePen URLs is not required. This is a conscious
release policy, not an accidental unpublished-package reference. The RC8 API
freeze and tarball verifier continue to protect the package surface itself.

### CodePen release-policy verification

The catalog contract test
[`test_codepen_payloads_use_the_active_package_version`](../../tests/test_catalog.py#L1117-L1140)
rebuilds the generated catalog and asserts that every `@wpmoo/ui@...` token in
each CodePen CSS/JS payload resolves to the active `package.json` version. The
same contract runs in the quick tier and is included in the release gate before
publish ([`npm-publish.yml`](../../.github/workflows/npm-publish.yml#L58-L63)).
This is the verification record for accepting the short CDN propagation window;
it does not require a second synchronization merge.

## 1.0.0-rc.7 Entrypoints

RC7 carries forward the RC6 public export and package-file inventory without
adding or removing an entrypoint. The direct `app`/`page` layout contract is
documentation-only and introduces no runtime export. The current API freeze
revalidates the CSS, ESM, Sass, metadata, and artifact-variant surface against
`package.json` and `certification.json`; changes to that surface require an
explicit freeze update.

## 1.0.0-rc.6 Entrypoints

RC6 carries forward the RC5 public export and package-file inventory without
adding or removing an entrypoint. The current API freeze revalidates the CSS,
ESM, Sass, metadata, and artifact-variant surface against `package.json` and
`certification.json`; changes to that surface require an explicit freeze
update.

## 1.0.0-rc.5 Entrypoints

RC5 carries forward the RC4 public export and package-file inventory without
adding or removing an entrypoint. The current API freeze revalidates the CSS,
ESM, Sass, metadata, and artifact-variant surface against `package.json` and
`certification.json`; changes to that surface require an explicit freeze
update.

## 1.0.0-rc.4 Entrypoints

Schema version `0.1` permits additive optional properties under
`publicEntrypoints`. The `metadata` entrypoint group is optional so older
`0.1` manifests that only declare `css`, `esm`, and `sass` remain valid. New
manifests should include `metadata` when `certification.json` and
`package.json` are part of the public package contract. This stays guarded by
`tests/test_certification_contract.py`, which accepts the optional metadata
schema property and validates the lifecycle records against package exports.

The aggregate ESM bundle, `./moo-ui.js` and `./moo-ui.min.js`, is published as
a side-effect-free convenience namespace. Importing it exposes the same
lifecycle classes as the individual component modules; it must not scan or
initialize the document automatically.

The Sass source entrypoints, `./scss/config`, `./scss/moo-ui`,
`./scss/moo-core`, `./scss/components`, and `./scss/settings`, are published
as documented source facades. `./scss/config` is the public variable allow-list;
the other entries let hosts compile the full or scoped Moo UI layer without
importing private partial paths. `tests/test_package.py` verifies aggregate
imports, export parity, and package-read side effects for this public surface.

The full `./moo-ui.css` build emits Moo UI's standalone root/body theme bridge
before Bootstrap's reboot body rules. This keeps the full replacement path
self-contained for pages that set `data-bs-theme` synchronously before loading
the stylesheet, without adding a second public CSS entrypoint to the scoped
`./moo.css` migration contract.
