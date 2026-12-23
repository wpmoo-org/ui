# Moo UI Core Support Policy

Moo UI Core is an open-source Bootstrap component system. This document defines
the public support boundary for the Core package. It does not cover separate
platform integrations or commercial products.

Moo UI `2.6.0` adds Logo Cloud, Card Carousel and the `external-link` utility.
Card Carousel scrolls natively without script; its optional runtime stores
nothing, makes no request and never moves the cards on its own. Form control
macros accept a field name and trusted attributes, and every fixed text of
Data Table can be replaced. The preview certification status remains
unchanged.

Moo UI `2.5.0` adds the Image Note component: a small sign in an image's corner
that opens its credit or another short note. It is a native `details` element
and opens without script. The optional runtime adds Escape, outside dismissal
and viewport placement, stores nothing and makes no request. Browsers without
`::details-content` do not show the note on hover; click, tap and Enter work
there. The preview certification status remains unchanged.

Moo UI `2.4.0` adds the Site Header block and Checkbox Group. The header
composes Bootstrap's navbar and offcanvas and limits link targets to relative,
`#`, `?`, `http(s)`, `mailto` and `tel`. Choice cards now lead with their
control, a visible change for existing Radio Group cards. No new runtime
module is added, and the preview certification status remains unchanged.

Moo UI `2.3.0` adds the Consent block. Its optional runtime stores the visitor's
choice in a first-party cookie and makes no request of its own. Scripts, frames
and images it activates after a grant, or after a placeholder's one-time load,
may contact the hosts they name. Optional categories stay off until granted. It is a building block, not legal
advice or a certified consent management platform; the existing preview
certification status remains unchanged.

Moo UI `2.2.0` adds Item, Image Gallery and Video Dialog. The gallery's optional
runtime uses Bootstrap Modal and Carousel, loads large images on demand and
supports slideshow, full-screen and translated controls. Thumbnail links retain
their native destination without JavaScript. The existing preview certification
status remains unchanged; these additions do not claim a completed device or
screen-reader certification matrix.

Moo UI `2.1.1` includes the component and keyboard fixes in
[PR #116](https://github.com/wpmoo-org/ui/pull/116). Page titles follow the
existing owner heading weight token.

Moo UI `2.1.0` adds host-translated password feedback, owner-scoped heading
weight, and a document shell mode for websites. Hosts can supply localized live
feedback through `PasswordRequirements` initialization and choose the heading
weight on each resolved theme owner. Chart.js >=4.6.1 <5 is an optional peer: install it explicitly for Chart
with npm, or supply an import map for native ESM/CDN. Color is Chart.js's own
transitive dependency. Moo ships neither vendor implementation. The previous
self-contained Chart setup is no longer supported. Package stability
and component certification are independent: the certification manifest remains
`preview`. Production certification is introduced incrementally; a component's
presence in the catalog does not by itself mean that it has completed
certification.

New catalog CodePen exports are live demos: Moo CSS and Moo ESM follow the
latest stable npm tag on reload, subject to CDN caching. Stored HTML and inline
demo logic do not update automatically. Existing explicitly pinned Pens keep
their URLs; pin CSS and explicit module imports for immutable reproductions.
Installation documentation, adapter locks and production dependencies remain
version-pinned. This demo policy is not a new component-certification claim.

## Supported Public Surfaces

Moo UI treats the following documented surfaces as public contracts:

- package export paths;
- documented HTML classes, `data-*` attributes, ARIA relationships, and
  trigger/content structure;
- documented component selectors, variants, runtime CSS custom properties, and
  scoped versus unscoped stylesheet behavior;
- documented exports, options, lifecycle methods, and events of public ESM
  modules;
- documented Sass entrypoint exports;
- variables explicitly listed by the public Sass config
  (`scss/_config.scss`): `$primary`, `$secondary`, `$success`,
  `$info`, `$warning`, `$danger`, `$light`, `$dark`, `$body-color`,
  `$body-bg`, `$border-color`, `$border-radius`, `$border-radius-sm`,
  `$border-radius-lg`, `$font-size-base`;
- the certification manifest and support-policy formats once published.

The Jinja macros used to build the catalog are internal build tools and are not
part of the npm package API. Their documented rendered HTML is public.

Internal SCSS partial paths that are not documented package exports,
undocumented Sass variables, catalog build internals, private JavaScript
helpers, and test-fixture organization may change without notice.

## Component Maturity

Moo UI records three independent maturity states:

1. **Ready** means the internal component macro is implemented and safe for
   composition inside the catalog. It is not a production-support claim.
2. **Accepted** means browser review has approved the component's visual and
   behavioral result for the reviewed states.
3. **Certified** means a specific release has passed the automated and manual
   evidence required by the component's risk tier.

One state does not imply the next. The existing component registry continues to
record readiness only; certification evidence is maintained separately.

## Bootstrap Compatibility

Moo UI is built reproducibly against Bootstrap 5.3.3. The package currently
declares Bootstrap `>=5.3.0 <5.4` as an optional peer dependency.

The production-certification program verifies each release against:

1. Bootstrap 5.3.0 as the declared minimum;
2. Bootstrap 5.3.3 as the canonical build;
3. the latest Bootstrap 5.3.x available at release time.

Until the complete release attestation is published, the package manifest stays
in preview. If a supported fixture fails, Moo UI will either fix the
incompatibility or narrow the declared range. It will not retain a range that
evidence does not support.

Bootstrap 6 is outside the current contract and will require a separate
compatibility program.

## Browser Policy

The intended modern browser policy for certified releases is:

- the current and previous stable Chrome major versions;
- the current and previous stable Edge major versions;
- the current and previous stable Firefox major versions;
- the current and previous macOS Safari major versions;
- the current and previous iOS Safari major versions;
- the current stable Android Chrome version.

Release attestations will record the exact browser and operating-system
versions actually tested. This moving policy does not imply support for beta,
preview, embedded, or discontinued browser versions.

Static CSS components should remain usable when JavaScript is unavailable.
Components that require Bootstrap's plugins or Moo's optional ESM modules use
progressive enhancement within their documented behavior boundary.

The scoped owner stylesheet relies on native CSS `@scope`. Moo UI does not
provide a containment fallback for browsers that lack this feature; a host that
targets such browsers must choose a compatible integration strategy rather than
assuming the scoped profile applies.

## Accessibility

Certification combines automated and manual evidence appropriate to component
risk. It includes semantic output, accessible names and relationships, keyboard
operation, focus visibility and return, reduced motion, theme contrast, zoom,
responsive behavior, and screen-reader smoke checks for changed complex
surfaces.

Automated checks alone do not constitute an accessibility guarantee. Known
limitations are published with the affected release rather than hidden behind
a passing aggregate score.

## Right-to-Left and Themes

Documented components are designed for both LTR and RTL direction and for Moo
UI's light and dark theme surfaces. Certification records the combinations
actually reviewed. A component-specific limitation must be disclosed in the
release attestation.

## Stable Versioning

In the `1.x` line, compatible additions use minor releases and fixes use patch
releases. Removing or incompatibly changing a documented public contract requires
a new major release. Existing API inventories remain historical removal guards.

## Historical Versioning Before 1.0

Although Semantic Versioning permits greater instability during `0.x`, Moo UI
uses a stricter policy:

- patch releases do not intentionally break public contracts;
- a necessary breaking change occurs only in a minor release;
- breaking changes include an explicit migration note;
- a compatibility or deprecation path remains for at least one full minor line
  where practical;
- production browser consoles remain free of deprecation noise.

For example, a contract deprecated in `0.5.0` remains compatible throughout the
`0.6.x` line and is removed no earlier than `0.7.0`, unless a security or data-
loss issue makes that unsafe.

After `1.0.0`, removal or incompatible change of a public contract requires a
new major release.

## What Counts as Breaking

Examples of breaking changes include:

- removing or renaming a documented package export;
- removing a required documented class, selector, `data-*` attribute, or ARIA
  relationship;
- changing a public ESM lifecycle in an incompatible way;
- removing or changing a documented Sass entrypoint incompatibly;
- removing or changing the meaning of a supported Sass variable;
- narrowing the supported browser or Bootstrap range;
- changing keyboard, focus, or dismissal behavior incompatibly.

Compatible additions include new components, optional entrypoints, variants,
public Sass variables, and behavior that does not invalidate an existing
contract. Accessibility and security corrections may produce small visual or
behavioral differences without being treated as breaking when the previous
behavior was unsafe or inaccessible.

## Certification Evidence

The certification program publishes two complementary artifacts:

1. a small immutable manifest distributed with the npm package, containing
   Core version, source revision, verified compatibility, certified component
   status, public entrypoints, and known-limitations references;
2. a detailed GitHub Release attestation containing exact test versions,
   automated and manual results, real-device sign-off, package hashes, waivers,
   and limitations.

A catalog component may be implemented and available before it completes this
release-specific certification process. Certification claims always identify
the package version they apply to.

## Generic Host Conformance

Moo UI publishes the Generic Host Conformance Kit: a host-neutral contract,
a bundle of canonical fixture pages, a reference runner, and an example host
shell. It is distributed as a deterministic, hash-locked GitHub Release
artifact (`moo-ui-conformance-kit-<version>.tar.gz` plus a `.sha256`
sidecar) attached to Moo UI releases; the first published archive ships
with the next release. The contract checks concerns such as CSS resets,
asset order, scoping, direction, themes, focus, overlays, plugin lifecycle,
Content Security Policy, and console health.

A host runs the kit in three steps: extract the archive, serve the fixture
pages from the environment under test (any static file server works; the
kit ships an example host shell at `conformance/host-shell/serve.py`), and
point the reference runner (`conformance/runner/run.py`) at the served
fixtures. The runner drives the fixtures in a browser and writes a JSON
report conforming to the kit's report schema
(`conformance/contract/report.schema.json`); exit code 0 records a
conformance pass for that host. The runner needs Python 3 and Playwright
only; no Moo UI build tooling is involved.

The archive is reproducible byte-for-byte from the repository source at any
time. The Moo UI 2.6.0 source carries kit contract
version 1.0; its development archive hashes to SHA-256
`05a727dc9dcca4e4528e152ae8baa3a981592fa5d9bb9f06cd31cad35a269cbc`.
The [released Moo UI 1.1.0 source](https://github.com/wpmoo-org/ui/releases/tag/v1.1.0)
archive hashes to SHA-256
`e4ab6c256ce4e2e1a3a82a42fdfbbf90f5c5871c14d4853fce928546a8cafbac`.
The 1.1.0-dev.1 source archive hashes to SHA-256
`ec92be81e205dd9602213a4a4fbabb91075b87ef227f4ac0ca5e189b92a8a3ba`.
The Moo UI 1.0.0
archive also carries contract version 1.0 and hashes to SHA-256
`3bda0e10fe23e6f157f5e7bd3c09af0efd05c5827fe65615ef2017b7da6929f1`.
Published artifacts are listed on the GitHub Releases page:

https://github.com/wpmoo-org/ui/releases

Passing the generic contract does not automatically grant an “official
integration” designation. Platform-specific implementation, support, and
compatibility remain the responsibility of the integration that consumes it.

## Reporting Problems

Report reproducible Core issues through the repository issue tracker:

https://github.com/wpmoo-org/ui/issues

Include the Moo UI version, Bootstrap version, browser and operating system,
reduced test case, expected behavior, and actual behavior. For accessibility
issues, include the input method or assistive technology when available.

Security-sensitive reports should not include secrets, credentials, customer
data, or private production content in a public issue. Use the repository's
published security-reporting channel when one is available.
