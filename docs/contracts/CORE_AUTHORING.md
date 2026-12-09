# Core Authoring Rules

Full text of the Core authoring rules and module boundaries that the UI agent
brief carried until 2026-11-11, moved here unchanged when the brief was cut to
its orientation role. The brief keeps a condensed version under "Constraints";
decisions that say a rule is "inline in the agent brief" mean this file.

Paths found stale on 2026-11-11 and left as written: `tests/helpers.py` is the
directory `html/tests/helpers/`; `scss/_primary_variables.scss` is
`scss/_settings.scss`; `scss/settings/_components.scss` is
`scss/settings/_component_variables.scss`; `src/pages/utils/` and the legacy UI
copy no longer exist. Version statements in this text are historical; current
versions are in the maintainers' workspace state document.

## Module Boundaries

HTML owns catalog/components/assets; PHP owns native family classes/rendering/
fixtures; Astro owns reusable default shell/views/blocks, with SDK manifest
`packages/astro/package.json` and demo `apps/demo`; Starter owns portable native
collections/settings/content/data; addons owns native QWeb/Odoo integration.
Share semantic contracts and immutable hash-locked style/runtime artifacts,
not source checkouts, Jinja execution, generated artwork, Git history or sibling
runtime/CDN dependencies. Odoo remains independently installable. Project
plans/architecture/evidence belong in the maintainers' workspace, not in
product repositories.

Original Astro themes/extensions may have separate commercial licenses outside
the foundation archive. Third-party licenses persist in each distributing
product: Bootstrap MIT, Lucide ISC, Geist SIL OFL-1.1 and later dependencies.

## Constraints

- Read the maintainers' Odoo plan before Odoo adapter work; Odoo and HTML
  implementation plans live in the maintainers' workspace.
- The sibling repositories are `wpmoo-org/ui` (this standalone repository),
  `wpmoo-org/ui-astro` (the Astro package), `wpmoo-org/ui-php` (the Composer
  package) and `wpmoo-org/ui-odoo` (the Odoo repository).
- For Astro API and content work, search the pinned English Astro 7.3.3 docs
  source (a reference checkout in the maintainers' workspace) as historical
  guidance. The current host candidate is 7.3.8; verify version-sensitive
  claims against that installed package.
- Keep the Astro development server on port `4322`.
- Do not copy source from the retired legacy UI and Odoo portal repositories.
- Keep the `moo` addon independently installable without the HTML sibling
  checkout or CDN access.
- Moo UI stays Bootstrap-native; shadcn/ui is the visual target and language,
  not a pixel contract. Follow one value-precedence ladder: reuse Bootstrap's
  existing Sass/CSS tokens first, then Bootstrap `--bs-*` consumption
  variables, and introduce a `--moo-*` token only when neither expresses the
  need. Remove hardcoded measurements wherever a Bootstrap token can carry the
  value; put shadcn geometry that has no Bootstrap equivalent on a
  Bootstrap-layer Sass variable, not a component-local literal. When a shadcn
  value and a Bootstrap token conflict, the token wins and the small delta is
  accepted. (Example: Input Group padding derives from Bootstrap input tokens;
  the icon size, which Bootstrap does not model, stays `1rem` for now.)
- Bootstrap-native means modeling Bootstrap's structure, not only reusing its
  class names. Keep SCSS organized the way Bootstrap organizes it: shared
  `!default` Sass knobs before emitted rules, source maps and loops for
  repeated scales, mixins for repeated selector contexts, component custom
  properties on the selector that consumes them, and state rules inside the
  owning component partial. Do not scatter component-local literals,
  cross-component fixes, or one-off selector patches through unrelated SCSS
  files to chase a shadcn visual. If Bootstrap's markup or token API cannot
  express a needed concept, document the verified gap and add the smallest
  Moo-owned extension that still follows Bootstrap's organization.
- Bootstrap's current component CSS-variable coverage is the model, not a
  mandate to invent variables for every component. If Bootstrap's own source
  uses component custom properties for a primitive, Moo extensions should put
  matching consumption properties on the selector that consumes them. If
  Bootstrap still models that primitive with Sass variables only, such as
  form controls and input groups in Bootstrap 5.3.3, prefer the same Sass
  variable path unless a source-verified per-instance runtime customization
  gap requires a documented private `--moo-*` token.
- Input and Input Group derive border, focus-ring, and vertical-alignment
  values from the same Bootstrap `$input-*` / `--bs-*` sources. Their native
  selectors may apply those values differently (`:focus` versus
  `:focus-within`), but they must not introduce divergent component-local
  values.
- Share primitives through Bootstrap's own mechanisms before writing CSS:
  size-scale fonts ride `$btn-font-size-*`-style variables so extend chains
  (`.btn-group-sm > .btn` extends `.btn-sm`) inherit them; the focus ring is
  one `:is()` rule driven by `--bs-focus-ring-width` and `--moo-ring`; size
  properties shared with container variants live in one grouped selector.
  `tests/test_design_gates.py` rejects literal colors, shadows, radii, and
  borders in component SCSS — keep it green and extend it with each component.
  The portable procedure is the maintainers' `css-token-bridge` skill.
- A private `--moo-<component>-*` consumption token is allowed only for a
  source-verified concept Bootstrap's API lacks. Give it a `$moo-*` Sass knob
  with `!default` in the ordered settings aggregate imported through
  `scss/_primary_variables.scss` (component knobs live in
  `scss/settings/_components.scss`; steps may derive from the base by
  compile-time multiplication), declare it on the component base class, and
  record why the Bootstrap API cannot express it in component code or a
  project decision. The design-gate suite fails tokens without a matching
  Sass knob or outside their component namespace.
- "Bootstrap lacks/provides X" is a claim, not an assumption: verify it in
  the vendored source (`vendor/bootstrap/scss/`) and a Bootstrap 5.3.3
  reference checkout (source plus official docs under `site/content/docs/5.3/`),
  and cite the files checked — the same discipline the Odoo source rules
  require.
- Keep `.moo-*` selectors in catalog chrome only. Bootstrap-backed product
  component SCSS must style native Bootstrap selectors within that component's
  ownership boundary. When local Bootstrap source proves that no native
  component exists, the component may define one documented public selector
  namespace, such as `.avatar`; it must not use `.moo-*`.
- Moo UI remains CSS-first. Bootstrap's Data API and programmatic plugins own
  native behavior; Moo provides optional, side-effect-free public ESM modules
  only for source-verified gaps such as Combobox and Sidebar. Catalog code must
  import those public implementations and may add documentation integration
  around them, but must not keep a second private copy of component behavior.
  Public modules expose explicit instance lifecycle and never auto-scan the
  document merely because they were imported.
- Treat ready component macro imports as the dependency graph. Component pages
  may compose ready macros, semantic content, and Bootstrap utilities; they
  must not hand-write interactive controls or Bootstrap component markup to
  imitate a missing dependency.
- `status: ready` in `src/registry/components.json` means the macro is implemented and
  safe to compose. It does not mean the phase has passed browser acceptance;
  phase acceptance is tracked only in the phase plan.
- When a planned example needs an unfinished component, stop and report the
  dependency, build it first, or defer that example. Never fill the gap with
  raw HTML or component-specific demo CSS.
- Shell partials may own semantic layout markup and the existing Bootstrap
  Navbar and Offcanvas structure. Interactive controls and reusable product
  components inside the shell must use ready macros; this exception does not
  permit raw component markup in catalog example pages.
- The accepted sidebar-07 catalog header is intentionally minimal: Home after
  the sidebar trigger on the left; Search documentation, GitHub
  (`wpmoo-org/ui`), and theme on the right; no New button. Breadcrumb belongs
  only to the Sidebar demo. Do not reopen this approved header decision during
  later sidebar review.
- Keep example title, description, preview, and copyable source in the shared
  `render_example` macro so later Typography and catalog layout changes remain
  single-file edits.
- New Examples gallery preview images must go through the existing
  `scripts/generate_example_previews.py` pipeline after the
  built `site-dist/` page is current. Add the new slug to the generator and
  refresh the asset from that path; do not hand-crop or manually compose
  one-off example preview art unless the user explicitly asks for an exception.
- Compose pages from shared part macros, not copied scaffolding: Page Header,
  the example section, the code preview, and the Bootstrap reference link each
  live in one macro/include that every component page reuses.
- Component pages carry no on-page API Reference table. Each page ends with a
  macro-based reference block linking only to Bootstrap's official
  documentation for that component. (The Button props-table pilot and the
  `render_api_reference` table are retired.)
- Keep `tests/test_build.py` limited to build entrypoints. Put component,
  utility, code-renderer, and cross-catalog contracts in their dedicated test
  modules, sharing only infrastructure through `tests/helpers.py`.
- Test hygiene matters as much as coverage. Tests should protect public
  contracts: macro output shape, documented classes/data/ARIA hooks, token
  consumption, accessibility behavior, registry/package facts, fixture
  semantics, and real regressions. Do not lock incidental catalog example copy,
  labels, headings, menu text, or prose with `assertIn()` / `assertNotIn()`
  unless that text is itself the contract being tested, such as caller-content
  passthrough, an accessible name, an error message, or a public trust/support
  claim. Prefer stable structural markers, roles, attributes, token names,
  exported paths, fixture state, and browser behavior. Negative assertions are
  for real boundaries, stale public claims, security/escaping guarantees, and
  documented regressions; do not add "make sure this old example text is gone"
  guards for ordinary component examples. For visual-parity work, get browser
  approval first, then add or update tests and fixtures to lock the approved
  contract. For every visual or behavior fix, the required sequence is:
  implement and browser-check the fix, get explicit user visual acceptance,
  then write/update tests and fixtures, then commit. Do not commit the fix or
  its tests before that acceptance.
- Work each component in this order, one phase per commit:
  - Compare the Bootstrap and shadcn reference pages for the component before
    implementing (cite the files/pages checked).
  - Implement, then verify in the browser across light, dark, RTL, responsive,
    and the relevant states. Visual and spacing work is browser-first; never
    encode transient pixel measurements or incidental DOM shape to drive it.
  - Write or update tests only after the visual and behavior are approved, to
    lock the approved contract. This is the risk buckets from the 2026-07-15
    decision, resequenced: the executable contract follows approval instead of
    preceding implementation, so visual iteration stops churning tests.
  - Before a phase is accepted, run its relevant targeted tests and design
    gates, the proportionate full suite, and browser review.
  - Documentation-only changes (catalog copy, example order) run the build and
    a rendered review; they need tests only when behavior or a reusable
    contract changes.
- Put reusable non-component behavior in `scss/utilities/` with a matching
  `src/pages/utils/` catalog page and dedicated utility test module.
- Match the addon branch version to the local Odoo source version.
- Treat the maintainers' workspace `environments/<version>/compose.env` files
  as the source of truth for local Docker Compose variables.
- This repository is branch-locked to `main`/`dev` only (no `release/*`,
  `feat/*` or other named branches — `repo_branch_lock.py` sweeps them back
  to `dev`), so CodeRabbit's PR-triggered review only ever covers the
  periodic `dev` -> `main` release PR, not day-to-day `dev` commits. Run the
  CodeRabbit CLI in the existing authenticated `wpmoo` container before or
  right after each commit to `dev`, following the runtime recorded in the
  maintainers' workspace. From this repository's root in that container, use
  `coderabbit review --agent --uncommitted -c .coderabbit.yaml` before
  committing, or replace
  `--uncommitted` with `--committed --base-commit <parent-sha>` afterward.
  `.coderabbit.yaml` (assertive profile, path-scoped instructions) configures
  both the CLI and the release-PR review the same way. Check authentication
  inside that container before diagnosing a review prerequisite failure.

## Continuing work

Follow the current work and remaining gates in the maintainers' workspace state
and plan. Project plans/architecture/evidence stay there; product repositories
hold their own deployable sources. For Odoo also read the workspace Odoo plan, treating its
old 19.0 labels as historical where the newer migration/runtime record applies.
The accepted sidebar-07 catalog pilot is complete through Phase 5; select the
next requested surface before starting unrelated component work.
