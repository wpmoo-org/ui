# Moo UI Component Contracts

This ledger coordinates accepted HTML semantics with their independent Odoo
QWeb implementations and the locked Moo style-core snapshot. It is not a source
generator and contains no copied HTML, Jinja, or SCSS.

Sync rule: semantic and QWeb changes are ported through pinned contracts.
Canonical component styling synchronizes through `moo-core.css`, an immutable
`@scope (.moo-ui)` artifact locked to an accepted public HTML commit and exact
file hashes. Odoo never imports or compiles the HTML SCSS at runtime; update
Odoo-native QWeb only when the pinned semantic contract requires it, and keep
`moo.scss` limited to Odoo integration selectors.

## States

`html_draft` -> `html_ready` -> `html_accepted` -> `contract_pinned` ->
`style_core_locked` -> `odoo_in_progress` -> `odoo_verified` ->
`parity_accepted`

Only a pushed, browser-accepted HTML commit may become `contract_pinned`.
Only a reproduced snapshot matching the active lock schema may become
`style_core_locked`. Schema 2 remains valid for the historical `moo-core.css`
snapshot. Schema 3 is required for RC4 and later release targets because the
source package outputs `dist/assets/css/moo.css` while Odoo continues to install
the vendored asset as `moo-core.css`.

`style_core_locked` is a style artifact state, not a semantic component state.
A visual-only HTML change can advance the style lock without changing QWeb.
An additive or breaking semantic change must still move through
`contract_pinned` before Odoo templates change.

## Current Style Core Lock

- HTML source: `https://github.com/wpmoo-org/ui.git`
  `3fb665fa427e6a23f499106b41b45df5d2834ab7` (`@wpmoo/ui` `1.0.0-rc.4`
  package metadata on the HTML `dev` branch).
- Previous selected target: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`.
  Component records below that cite `05f99aa` as the selected target name
  the revision their parity evidence was reviewed against; they have not
  been re-reviewed against `3fb665f`.
  The earlier RC4 tag target
  `8dc5cddb4ec8f9ec40fc8efff9b8e97dcfa3ad99` and Sidebar-era pin from
  `364a005a7beb726cbc135e9a3b43cb5e52a67bc9` to
  `e659b0e286487c186d742d0b1058469d795202fc` is recorded in "Style Core
  Re-pin Record" below.
- Style-core Odoo source: `https://github.com/wpmoo-org/ui-odoo.git`
  `5785019e13abbd4add3a264bc3b653e2e23754f5` on `19.0`.
- Snapshot schema: `3`.
- Published files: `moo-core.css`, `moo-core.lock.json`,
  `LICENSE-MOO-CORE.txt`, and `LICENSE-BOOTSTRAP.txt`.
- Source output: `dist/assets/css/moo.css`, installed in Odoo as
  `moo-core.css`; source Sass entrypoint `scss/moo-core.scss`.
- Builder: containerized `.venv/bin/python3` (this repository) with Python
  3.11.2, libsass 0.23.0, Jinja2 3.1.6, and tinycss2 1.5.1.
- Bootstrap provenance: full reference tree
  `11196c041b05d528e4592399ba5a53c32e4de7a5df001fbe523698a7d1b73c9e`;
  archived `vendor/bootstrap` subset
  `9f3259be1ff8e0d764e3515c2540a58c043acb183beb183c8e22d616d4770064`.
- Status: `style_core_locked` is accepted for this snapshot. Verified with
  `python3 scripts/sync_moo_core.py --check`, containerized
  `scripts/sync_moo_core.py --check-source`, addon unit discovery, Odoo
  `/moo:TestAssets`, and the recorded CSS literal checks for the selected
  target.
- The local `ui-odoo` implementation is target-reviewed for the 45
  manifest-loaded Odoo components against HTML
  `3fb665fa427e6a23f499106b41b45df5d2834ab7`. Component review evidence from
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7` is explicitly carried forward
  because the HTML diff to `3fb665f` does not touch `src/components` or
  `src/registry`. The Odoo component re-review baseline commit is
  `daa38d0d5f64f37c29c317de76b51f847a4ceab1`; Batch A
  Close Button, Alert, Breadcrumb, Pagination, Progress, Table, Checkbox,
  Radio Group, Switch, Spinner, Accordion, Tabs, and Collapsible then landed.
  The follow-up Sidebar RTL dropdown viewport fix and Pagination Odoo
  page-link integration fix are pushed through
  `2927d8aa3c8efa210569794c54bbc52f53c0499b`; the
  component-scoped Odoo test split is pushed through
  `45a555b9dfaba6cb47749b4dadc08f0dcd62d618`, and Tabs is pushed through
  `d91df1114d9cb7b984a2ac8385f6c6668de958e4`; Collapsible is pushed through
  `d6b9acd15f12dbeaf8c433269285f7a84b419e34`; Tooltip is implemented through
  `e6324f25b618c1a579b2093ca5df0e3b61cc4c68`; Popover is implemented through
  `e77fda9252cbafa03996f1c79c0ad4ff487b3d8d`; Dialog is implemented through
  `095473a2522fcb9c5abe39c884a9333aeef410d6`; Toast is implemented through
  `6acb252600e3cd85f125100d84617f8a8124dcb1`; Sheet is implemented through
  `f595a0ec40aef7b39508fd6b836344710f1e8e8f`; Tooltip hover parity is fixed
  through `80c2ab783ca375e6fcaae6ee7ca6c1a2d8d2b0e8`; Popover/Toast body
  overlay parity is fixed through
  `e3aa25f13c423cc06819cf4c3377bf865548ecb9`; Alert Dialog is implemented
  through `cf2a0524756f8ee8b93040e326c2ca38cc002292`; Menubar is
  implemented through `e2b62720b9503beb72880a75453f613a309789b7`; Context
  Menu completes Batch B through
  `dbc7b89845bdef45efa07f30a83f01cca5a1c41c`; the Batch B neutral review
  follow-up is pushed through `559475d9c1172fd11883cbe63a2adeb35e7530b6`;
  Slider starts Batch C through
  `9639f3acaaf6b858b028e221283c9b5cb9ae8f6a`; Field continues Batch C through
  `1150c6ba1efc5f7a4cc284bf8ca50af23d1bcb12`; Form continues Batch C through
  `443e7abbced53e7f4e69a0d0ec35d79fd76a137c`; Combobox continues Batch C
  through `73beec18fc8850588292b9a2c26cd93895b14862`; Toggle Group continues
  Batch C through `0332569ec79282dfc00f4b8984143978b533a512`; Data Table
  continues Batch C through `c272c2b050952cc2e37144fe7168eb427bc2228e`; Chart
  continues Batch C through `2c864970f9b9602a12dc61bb4ca7e8d1905d34f3`; Date
  Picker completes Batch C through
  `b8e52127525e5e1959730ac6748702eb92b80c0d`.

## Current Rebaseline Report

The active Odoo rebaseline uses RC4 as the first concrete release target, but
the work is intentionally release-agnostic. If a newer accepted RC or `1.0.0`
stable tag is available before the schema-3 snapshot lands, update the target
ref/version/hash metadata and rerun the same gates rather than discarding the
sync, audit, provenance, and browser-acceptance work.

As of the 2026-09-06 Batch C Date Picker pass:

- Generated `odoo-release-parity.md` and
  `odoo-release-parity-status.json` exist for the selected target release.
  Both files live in the maintainer workspace's `docs/contracts/`, outside
  this repository.
  The current generated inventory reports 45 HTML components, 45 Odoo
  manifest-loaded target-reviewed components, 0 present components needing
  target review, 0 missing components, and no manifest/file drift.
- The parity audit must count a slug as present only when both the XML file and
  `moo/__manifest__.py` data entry exist.
- Present slugs stay in `Present, needs target review` until fresh Odoo
  evidence is written to `odoo-release-parity-status.json`, after which the
  generated report moves them to `Present, target-reviewed`. If the target
  descriptor changes, reviewed status is reset or explicitly revalidated
  against the new target; it is not carried forward silently. Each reviewed
  slug record must include the selected `target_ref` and a non-empty evidence
  string.
- The schema-3 snapshot has landed for the selected target style lock. The 44
  current Odoo components now carry semantic render evidence; Sidebar, Tooltip,
  Popover, Dialog, Toast, Sheet, Alert Dialog, and Context Menu also carry
  browser acceptance evidence. Menubar, Context Menu, Slider, Field, Form,
  Combobox, Toggle Group, Data Table, Chart, and Date Picker carry live IAB
  comparison evidence against `ui.wpmoo.org`; Popover and Toast browser
  evidence includes the body-overlay CSS scope bridge needed when
  Bootstrap-generated nodes leave `.moo-ui`, and Date Picker evidence includes
  the matching body-portaled dark-mode theme bridge for its Moo-owned popover.
- The source sync must read the selected target commit through `git show` and
  `git archive`, not through the live checkout state of this repository.
- Bootstrap provenance must record both the full
  Bootstrap 5.3.3 reference tree hash and the selected source archive's
  `vendor/bootstrap` subset hash.
- Runtime test evidence must use the maintainers' workspace Docker Compose runner;
  there is no root `make odoo-test` target at this checkpoint.
- The schema-3 sync includes a tested migration path that replaces the installed
  schema-2 snapshot atomically without treating that legacy destination as a
  valid current bundle.
- Target discovery must be remote-aware, and Odoo runtime test commands must
  use the Odoo 19 `[/module][:class][.method]` selector form.
- Sidebar browser acceptance waits for an interaction-owned ready marker and
  proves actual toggle, `aria-expanded`, desktop persistence plus reload
  restore, mobile offcanvas `.show` transitions, RTL via
  `document.documentElement.dir`, and physical right placement. Right inset demo
  coverage was removed because it was not a useful acceptance fixture.

## Style Core Re-pin Record

The vendored snapshot advanced from `364a005a7beb...` to `e659b0e2864...` inside
Odoo commit `bf6b750` ("feat: add Odoo sidebar primitives"), because the Odoo
Sidebar port depends on the overlay-menu fixes in that HTML range.

- Range contents: exactly two HTML commits, `b69b629` ("fix: stabilize sidebar
  overlay menus") and its merge `e659b0e` (PR #5). `364a005` is a verified
  ancestor of `e659b0e`, so the pin is a fast-forward, not an arbitrary jump.
- Classification: **additive and Sidebar-scoped**. `moo-core.css` changes by
  +78/-2 lines. Every added rule head is Sidebar-owned
  (`.sidebar-menu-flyout*`, collapsed-state variants, header dropdown
  positioning). The two removed lines replace `width/min-width: 100%` on
  `.sidebar-footer .sidebar-account-menu` with `width: auto` plus
  `min-width: var(--moo-dropdown-sidebar-min-width)`.
- No new `@property` or `@keyframes` rule is emitted, so the global primitive
  surface is unchanged.
- No file under `src/components/` changed in the range: the **public macro
  contract is unchanged**. The affected files are two SCSS partials, the
  `sidebar_shell` block, catalog `preview.js`, the baseline hash, and tests.
- The `sidebar_shell` block only passes existing macro parameters
  (`dropdown_direction`, `dropdown_offset`, `extra_class`,
  `sidebar_menu_badge`). The Odoo port already accepts all of them.
- Verified: snapshot file hashes and byte counts match `moo-core.lock.json`
  (3/3); `python3 scripts/sync_moo_core.py --check` exits 0;
  `python3 -m unittest tests.test_sync_moo_core` runs 34 tests OK; the recorded
  builder metadata matches the local `.venv` interpreter of this repository
  (python 3.9.6, libsass 0.22.0, jinja2 3.1.6, tinycss2 1.4.0); the Bootstrap
  reference is at expected commit `6e1f75f4`, tag `v5.3.3`, clean worktree.
- **Open:** source-backed reproduction is not done.
  `scripts/sync_moo_core.py --check-source` requires this repository's HEAD to
  equal the requested ref, and Odoo workers must not move that checkout. Re-run
  it against `e659b0e` once HTML Phase 2 acceptance finishes, or after an
  isolated verification path is approved. Until then this snapshot is
  classified and integrity-checked but not source-reproduced.

## Ledger

| Component | HTML slug/macros | HTML commit | HTML acceptance | Odoo templates | Parity state | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Badge | `badge`, `badge()` | `8fb6e84` | accepted - admin shell Phase 7 | `moo.badge` | parity_accepted | Target-reviewed against HTML `05f99aa`; Bootstrap-native `.badge`; includes visually hidden context |
| Separator | `separator`, `separator()` | `78de912` | accepted - admin shell Phase 10 | `moo.separator` | parity_accepted | Target-reviewed against HTML `05f99aa`; native `<hr>` and Bootstrap `.vr`; no component SCSS expected |
| Avatar | `avatar`, `avatar()` | `7768d45` | accepted - admin shell Phase 8 | `moo.avatar` | parity_accepted | Target-reviewed against HTML `05f99aa`; public `.avatar` selector because Bootstrap has no native avatar |
| Button | `button`, `button()` | `364a005` | accepted - style-core lock | `moo.button` | parity_accepted | Target-reviewed against HTML `05f99aa`; Bootstrap `.btn`; icon slot and loading spinner are caller-owned |
| Dropdown Menu | `dropdown`, `dropdown_menu`, `dropdown_item`, `dropdown_header`, `dropdown_divider`, `dropdown_toggle_item` | `364a005` | accepted - style-core lock | `moo.dropdown`, `moo.dropdown_menu`, `moo.dropdown_item`, `moo.dropdown_toggle_item`, `moo.dropdown_header`, `moo.dropdown_divider` | parity_accepted | Target-reviewed against HTML `05f99aa`; Bootstrap Dropdown data API owns behavior; QWeb owns menu structure |
| Navigation | `nav_menu`, `nav_item` | `364a005` | accepted - style-core lock | `moo.nav_menu`, `moo.nav_item` | parity_accepted | Target-reviewed against HTML `05f99aa`; Bootstrap `.nav`; composes `moo.badge` and trusted caller icon markup |
| Button Group | `button_group`, `button_group()` | `364a005` | accepted - style-core lock | `moo.button_group` | parity_accepted | Target-reviewed against HTML `05f99aa`; composes slotted `moo.button` calls; group/toolbar semantics only |
| Card | `card`, `card()` | `364a005` | accepted - style-core lock | `moo.card` | parity_accepted | Target-reviewed against HTML `05f99aa`; Bootstrap `.card`; body is the QWeb `0` slot |
| Typography | `heading`, `text`, `blockquote` helpers | `364a005` | accepted - style-core lock | `moo.typography` | parity_accepted | Target-reviewed against HTML `05f99aa`; semantic text helper; caller selects the allowed variant |
| Kbd | `kbd`, `kbd()` | `364a005` | accepted - style-core lock | `moo.kbd` | parity_accepted | Target-reviewed against HTML `05f99aa`; escaped keyboard shortcut label |
| Input | `input`, `input()` | `364a005` | accepted - style-core lock | `moo.input` | parity_accepted | Target-reviewed against HTML `05f99aa`; visible label or `aria_label`, never both |
| Textarea | `textarea`, `textarea()` | `364a005` | accepted - style-core lock | `moo.textarea` | parity_accepted | Target-reviewed against HTML `05f99aa`; visible label or `aria_label`, never both |
| Native Select | `select`, `select()` | `364a005` | accepted - style-core lock | `moo.select` | parity_accepted | Target-reviewed against HTML `05f99aa`; native select/options/optgroups; visible label or `aria_label` |
| Input Group | `input_group`, `input_group_text` | `364a005` | accepted - style-core lock | `moo.input_group`, `moo.input_group_text`, `moo.input_group_block_addon` | parity_accepted | Target-reviewed against HTML `05f99aa`; composes accepted form primitives; add-ons do not copy input internals |
| Skeleton | `skeleton`, `skeleton()` | `364a005` | accepted - style-core lock | `moo.skeleton` | parity_accepted | Target-reviewed against HTML `05f99aa`; Bootstrap placeholder surface; decorative by default |
| Sidebar | `sidebar`, `sidebar_*()` family | `e659b0e` | accepted - sidebar-07 Phase 5 | 24 `moo.sidebar_*` templates | parity_accepted | Target-reviewed against HTML `05f99aa`; browser acceptance covers desktop/mobile, RTL, persistence, right-side behavior, and scrolled-page dropdown edge alignment |
| Close Button | `close-button`, `close_button()` | `05f99aa` | accepted - selected target | `moo.close_button` | parity_accepted | Batch A Task 1; Bootstrap-native `.btn-close`; dismiss target allowlist |
| Alert | `alert`, `alert()` | `05f99aa` | accepted - selected target | `moo.alert` | parity_accepted | Batch A Task 2; Bootstrap-native `.alert`; dismissible state composes `moo.close_button` |
| Breadcrumb | `breadcrumb`, `breadcrumb()` | `05f99aa` | accepted - selected target | `moo.breadcrumb` | parity_accepted | Batch A Task 3; Bootstrap-native `.breadcrumb`; dropdown items compose `moo.dropdown_menu` |
| Pagination | `pagination`, `pagination_item`, `pagination_prev`, `pagination_next`, `pagination_ellipsis` | `05f99aa` | accepted - selected target | `moo.pagination`, `moo.pagination_item`, `moo.pagination_prev`, `moo.pagination_next`, `moo.pagination_ellipsis` | parity_accepted | Batch A Task 4; Bootstrap-native `.pagination`; prev/next/ellipsis helpers; Odoo page-link square override is reset in the integration layer |
| Progress | `progress`, `progress()` | `05f99aa` | accepted - selected target | `moo.progress` | parity_accepted | Batch A Task 5; Bootstrap-native `.progress`; deterministic value/max width |
| Table | `table`, `table_row_actions` | `05f99aa` | accepted - selected target | `moo.table`, `moo.table_row_actions` | parity_accepted | Batch A Task 6; Bootstrap-native `.table`; Odoo uses structured columns and rows |
| Checkbox | `checkbox`, `checkbox()` | `05f99aa` | accepted - selected target | `moo.checkbox` | parity_accepted | Batch A Task 7; Bootstrap-native `.form-check`; checked glyph remains generated CSS-owned |
| Radio Group | `radio-group`, `radio_group()` | `05f99aa` | accepted - selected target | `moo.radio_group` | parity_accepted | Batch A Task 8; Bootstrap-native radio `.form-check`; supports bare and reverse modes |
| Switch | `switch`, `switch()` | `05f99aa` | accepted - selected target | `moo.switch` | parity_accepted | Batch A Task 9; Bootstrap-native `.form-switch`; supports labelledby and external description references |
| Spinner | `spinner`, `spinner()` | `05f99aa` | accepted - selected target | `moo.spinner` | parity_accepted | Batch A Task 10; Bootstrap-native status surface; loader icon uses the target Lucide body |
| Accordion | `accordion`, `accordion()` | `05f99aa` | accepted - selected target | `moo.accordion` | parity_accepted | Batch A Task 11; Bootstrap Collapse data API owns behavior; scalar item content escapes by default |
| Tabs | `tabs`, `tabs()` | `05f99aa` | accepted - selected target | `moo.tabs` | parity_accepted | Batch A Task 12; Bootstrap Tab data API owns behavior; Odoo rejects multiple active declarations as an adapter guard |
| Collapsible | `collapsible`, `collapsible()` | `05f99aa` | accepted - selected target | `moo.collapsible` | parity_accepted | Batch A Task 13; composes `moo.button`; Bootstrap Collapse data API owns behavior |
| Tooltip | `tooltip`, `tooltip_trigger()` | `05f99aa` | accepted - selected target | `moo.tooltip_trigger` | parity_accepted | Batch B Task 1; Bootstrap Tooltip owns overlay lifecycle; Odoo public interaction initializes scoped triggers with HTML-parity hover delay |
| Popover | `popover`, `popover_dismiss_trigger()` | `05f99aa` | accepted - selected target | `moo.popover_dismiss_trigger` | parity_accepted | Batch B Task 2; Bootstrap Popover owns overlay lifecycle; Odoo public interaction initializes scoped triggers, proves focus/focusout dismissal, and marks generated overlays for body-scope styling |
| Dialog | `dialog`, `dialog_header`, `dialog_body`, `dialog_footer` | `05f99aa` | accepted - selected target | `moo.dialog`, `moo.dialog_header`, `moo.dialog_body`, `moo.dialog_footer` | parity_accepted | Batch B Task 3; Bootstrap Modal data API owns overlay lifecycle; QWeb owns modal structure and slots |
| Toast | `toast_container`, `toast`, `toast_template` | `05f99aa` | accepted - selected target | `moo.toast_container`, `moo.toast`, `moo.toast_template` | parity_accepted | Batch B Task 4; Bootstrap Toast owns lifecycle; Odoo public interaction owns scoped template clone, body-shared stack bridge, and stacked deck behavior |
| Sheet | `sheet`, `sheet_header`, `sheet_body` | `05f99aa` | accepted - selected target | `moo.sheet`, `moo.sheet_header`, `moo.sheet_body` | parity_accepted | Batch B Task 5; Bootstrap Offcanvas data API owns lifecycle; QWeb owns sheet structure and slots |
| Alert Dialog | `alert-dialog`, `alert_dialog`, `alert_dialog_header` | `05f99aa` | accepted - selected target | `moo.alert_dialog`, `moo.alert_dialog_header` | parity_accepted | Batch B Task 6; Bootstrap Modal static backdrop owns lifecycle; QWeb composes the Dialog shell, close-free alert header, and explicit icon allowlist guard |
| Menubar | `menubar` | `05f99aa` | accepted - selected target | `moo.menubar` | parity_accepted | Batch B Task 7; QWeb frames trusted dropdown slots in a toolbar-like group while Bootstrap Dropdown owns each trigger/menu lifecycle |
| Context Menu | `context-menu`, `context_menu` | `05f99aa` | accepted - selected target | `moo.context_menu` | parity_accepted | Batch B Task 8; QWeb composes a Bootstrap dropdown menu surface; Odoo public interaction owns right-click, Shift+F10/ContextMenu key, fallback Space/click, disabled-item, and radio-group invocation behavior |
| Slider | `slider`, `slider_range` | `05f99aa` | accepted - selected target | `moo.slider`, `moo.slider_range` | parity_accepted | Batch C Task 1; native range inputs own form and keyboard semantics while Odoo public interaction owns output/fill sync, pointer updates, RTL, and disabled-state guarding |
| Field | `field`, `field_description`, `field_error`, `field_group`, `fieldset` | `05f99aa` | accepted - selected target | `moo.field`, `moo.field_description`, `moo.field_error`, `moo.field_group`, `moo.fieldset` | parity_accepted | Batch C Task 2; static composition helpers for labels, helper/error text, grouped controls, and native fieldset semantics |
| Form | `form` | `05f99aa` | accepted - selected target | `moo.form` | parity_accepted | Batch C Task 3; static field-form helper with caller-owned submit/reset behavior and no implicit action/method defaults |
| Combobox | `combobox`, `combobox_options`, `combobox_option_content`, `combobox_chip` | `05f99aa` | accepted - selected target | `moo.combobox`, `moo.combobox_options`, `moo.combobox_option_content`, `moo.combobox_chip` | parity_accepted | Batch C Task 4; QWeb owns escaped listbox/chip markup while Odoo public interaction owns filtering, active descendant, selection, clear, chips, and live-region sync |
| Toggle Group | `toggle-group`, `toggle_group` | `05f99aa` | accepted - selected target | `moo.toggle_group` | parity_accepted | Batch C Task 5; native Bootstrap button-check inputs own checked state, form submission, focus, and keyboard semantics |
| Data Table | `datatable` | `05f99aa` | accepted - selected target | `moo.datatable` | parity_accepted | Batch C Task 6; server-rendered table/card views with scoped Odoo interaction for search, filters, sorting, selection, column visibility, pagination, and bulk-action state |
| Chart | `chart` | `05f99aa` | accepted - selected target | `moo.chart` | parity_accepted | Batch C Task 7; QWeb emits the public `.chart > canvas` contract while Odoo public interaction lazy-loads `web.chartjs_lib`, themes all nine chart types, and owns dispose/reinitialize |
| Date Picker | `datepicker`, `date_range_picker`, `calendar`, `datepicker_label`, `datepicker_range_label` | `05f99aa` | accepted - selected target | `moo.datepicker`, `moo.date_range_picker`, `moo.calendar` | parity_accepted | Batch C Task 8; QWeb renders trigger/popover/calendar contracts while Odoo public interaction owns date math, selection, range completion, RTL, keyboard navigation, portal theme sync, and dispose/reinitialize |

## Contract Record Rules

Each component section records semantic element choices, public variants and
sizes, required and optional inputs, accessibility invariants, behavior owner,
owned selectors/tokens, accepted HTML evidence, and intentional Odoo
differences. Never paste implementation markup or styles here.

## Close Button Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.close_button`.
- Props: `aria_label` defaults to `Close`; `disabled` defaults to `False`;
  `dismiss` defaults to empty; `extra_class` is trusted composition-only.
- Dismiss targets: empty, `modal`, `offcanvas`, `alert`, and `toast`.
- Markup: renders one Bootstrap `.btn-close` native button with `type="button"`.
- Accessibility: a non-empty accessible label is required.
- Behavior owner: Bootstrap data API owns dismissal when `dismiss` is set.
- Odoo difference: dismiss targets are allowlisted for Bootstrap-owned
  primitives instead of accepting arbitrary strings.

## Alert Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.alert`.
- Props: `title` required; `description` defaults to empty; `variant` defaults
  to `default`; `icon`, `action`, and `extra_class` are trusted
  composition-only slots; `dismissible` defaults to `False`;
  `dismiss_aria_label` defaults to `Close`.
- Variants: `default`, `destructive`, `warning`, `success`, and `info`.
- Markup: renders Bootstrap `.alert` with `role="alert"`, an `.alert-body`,
  `.alert-heading`, optional `.alert-icon`, optional `.alert-action`, and
  optional `.alert-dismissible.fade.show`.
- Accessibility: title text is required and escaped; dismissible alerts compose
  `moo.close_button` with `data-bs-dismiss="alert"`.
- Behavior owner: Bootstrap Alert data API owns dismissal.
- Odoo difference: trusted icon and action content are explicit composition
  slots instead of caller-supplied arbitrary HTML strings.

## Breadcrumb Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.breadcrumb`.
- Props: `items` required; `aria_label` defaults to `breadcrumb`; `divider`
  defaults to empty; `extra_class` is trusted composition-only.
- Item fields: `label`, `href`, `ellipsis`, and `dropdown_items`.
- Markup: renders a labeled `<nav>`, ordered Bootstrap `.breadcrumb`, links
  for every normal non-last item, and an active last item with
  `aria-current="page"`. Non-last items without `href` fall back to `#`.
- Custom divider: when `divider` is set, `.breadcrumb--custom-divider` is added
  and `--bs-breadcrumb-divider` is emitted on the breadcrumb list.
- Ellipsis: an item with `ellipsis` renders a static `.breadcrumb-ellipsis`
  marker with visually hidden text defaulting to `More`.
- Dropdown: an item with `dropdown_items` renders a
  `.breadcrumb-dropdown-trigger` and composes `moo.dropdown_menu` /
  `moo.dropdown_item` for its entries.
- Accessibility: `items` must be non-empty; visible labels are required for
  normal and dropdown breadcrumb items; current page is position-based, matching
  the HTML target macro.
- Behavior owner: Bootstrap Dropdown data API owns breadcrumb dropdown open
  state.
- Odoo difference: target icon helpers are represented by inline SVGs in the
  Odoo adapter because QWeb has no HTML build-time icon renderer.

## Pagination Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.pagination`, `moo.pagination_item`,
  `moo.pagination_prev`, `moo.pagination_next`, and
  `moo.pagination_ellipsis`.
- Wrapper props: `aria_label` defaults to `Pagination`; `size` defaults to
  empty; `extra_class` is trusted composition-only.
- Sizes: empty, `sm`, and `lg`, mapping to Bootstrap `.pagination`,
  `.pagination-sm`, and `.pagination-lg`.
- Item props: `label` required; `href` defaults to `#`; `active` and
  `disabled` default to `False`.
- Markup: renders a labeled `<nav>`, Bootstrap `.pagination` list, `.page-item`
  children, `.page-link` anchors for enabled items, and non-link spans for
  disabled items.
- Accessibility: wrapper accessible label is required; active items carry
  `aria-current="page"`; disabled prev/next controls use `role="link"` plus
  `aria-disabled="true"`; ellipsis exposes visually hidden text.
- Behavior owner: Pagination has no JavaScript owner; it is static navigation
  markup.
- Odoo difference: target icon helpers are represented by inline SVGs in the
  Odoo adapter because QWeb has no HTML build-time icon renderer. Inline SVGs
  preserve the target renderer's `data-icon` position metadata and
  `data-lucide` icon name.
- Odoo integration: Odoo portal CSS forces generic `.page-link` elements into
  square boxes. `moo.scss` resets `width` and `aspect-ratio` only inside
  `.moo-ui .pagination .page-link`; numeric and icon-only items remain square
  through the generated style-core `min-width` contract.

## Progress Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.progress`.
- Props: `value` defaults to `0`; `max` defaults to `100`; `aria_label` is
  required; `show_label` defaults to `False`; `extra_class` is trusted
  composition-only.
- Validation: `aria_label` must be non-empty after trimming; `max` must be
  greater than `0`; `value` must be between `0` and `max`.
- Markup: renders an optional label row, a Bootstrap `.progress` wrapper with
  `role="progressbar"`, and a nested `.progress-bar` with deterministic inline
  width derived from `round(value / max * 100)`.
- Accessibility: the wrapper carries escaped `aria-label`, `aria-valuenow`,
  `aria-valuemin="0"`, and `aria-valuemax`.
- Behavior owner: Progress has no JavaScript owner; it is static status markup.

## Table Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.table` and `moo.table_row_actions`.
- Props: `columns` is required; `rows` defaults to empty; `row_groups`,
  `footer`, `caption`, `caption_top`, `row_header`, `empty_message`,
  `striped`, `hover`, `small`, `borderless`, `responsive_class`, and trusted
  composition-only `extra_class` are optional.
- Column fields: `key` and `label` are required; `align` accepts empty,
  `start`, `center`, or `end` and maps to Bootstrap text alignment utilities.
- Row fields: row dictionaries may contain column keys plus reserved `_id`,
  `id`, `_class`, and `class`. Unknown data keys are rejected so column and row
  contracts stay synchronized.
- Markup: renders a Bootstrap `.table-responsive` wrapper, `.table`, `<thead>`,
  one `<tbody>` or grouped `<tbody>` sections, optional `<tfoot>`, optional
  caption, optional `.moo-table-section-row`, and row-header cells as
  `<th scope="row">`.
- Empty state: `empty_message` renders one body row spanning all columns.
- Row actions: `moo.table_row_actions` renders an icon-only Bootstrap Dropdown
  trigger and composes `moo.dropdown_menu` for caller-supplied menu items.
- Accessibility: header cells use `scope="col"`; row headers use
  `scope="row"`; group headers use `scope="rowgroup"`; row-action triggers
  require a non-empty `aria_label`.
- Behavior owner: Bootstrap Dropdown data API owns row-action open/close.
- Odoo difference: Odoo uses structured column keys and row dictionaries
  instead of the HTML macro's positional row arrays, so scalar cell content can
  be escaped by default while trusted QWeb slot values can still compose badges,
  buttons, dropdowns, or other accepted components.

## Checkbox Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.checkbox`.
- Props: `id` is required; exactly one of `label` or `aria_label` is required;
  `name`, `value`, `checked`, `disabled`, `invalid`, `description`,
  `label_wrapper`, and trusted composition-only `extra_class` are optional.
- Markup: renders Bootstrap `.form-check`, native `.form-check-input`
  `type="checkbox"`, optional sibling `.form-check-label`, and optional
  `.form-text` description. `label_wrapper` renders the `.form-check` surface
  as a `<label>` and therefore requires `aria_label` instead of visible label
  text.
- Accessibility: visible labels bind with `for`/`id`; aria-label-only mode
  emits `aria-label`; descriptions bind through `aria-describedby`; invalid
  state emits `.is-invalid` and `aria-invalid="true"`.
- Behavior owner: native checkbox behavior and Bootstrap form styling; no
  custom JavaScript.
- Odoo difference: HTML's free-form `input_attrs` passthrough is intentionally
  not exposed in the Odoo adapter. The checked glyph browser contract belongs
  to the generated style-core snapshot; Odoo does not carry a manual CSS patch
  for it.
- Checkbox Group (`checkbox_group()`, HTML): `name`, `legend` and `items`
  as in Radio Group (`legend` omitted when `bare=true`); `invalid`, `feedback`,
  `extra_class`, `bare` and `variant` (`default` or `cards`) are optional.
  Items take `id`, `label`, and optional `name`, `value`, `checked`,
  `disabled` and `description`; an item `name` replaces the group `name` for
  forms that submit one field per option. It renders
  `<fieldset class="checkbox-group">` with native checkboxes; no `required`
  prop, because HTML `required` on a checkbox demands that one box.
  `variant="cards"` renders the Radio Group choice-card markup
  (`.form-check.form-check-card`, `.form-check-card-content`,
  `.form-check-card-title`, `.form-text`) with the checkbox as the leading
  control, so several cards can be selected. Card media is not offered. Odoo
  offers it as `moo.checkbox_group`; visual parity follows the Odoo sync to
  this release.

## Radio Group Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.radio_group`.
- Props: `name`, `legend`, and `items` are required unless `bare=True`, where
  `legend` is omitted; `required`, `invalid`, `feedback`, `reverse`,
  `extra_class`, and `bare` are optional.
- Item fields: `label` is required; `id`, `value`, `checked`, `disabled`, and
  `description` are optional. If `id` is omitted, a deterministic
  `name-value` ID is generated when `value` is present; otherwise the item is
  rejected.
- Markup: non-bare mode renders a `<fieldset class="radio-group">`,
  `.form-label` legend, one Bootstrap `.form-check` per item, native
  `.form-check-input type="radio"`, `.form-check-label`, optional `.form-text`,
  and optional `.invalid-feedback.d-block`.
- Accessibility: all radios share `name`; item labels bind with `for`/`id`;
  item descriptions and group feedback bind through `aria-describedby`;
  required and invalid states are mirrored on every input.
- Behavior owner: native radio behavior and Bootstrap form styling; no custom
  JavaScript.
- Odoo difference: generated item IDs are supported for stable Odoo fixture and
  form composition, while the HTML macro requires explicit item IDs.
- Choice cards (`variant="cards"`, HTML): the native control leads the card on
  the label's vertical centre. Each card may carry one square media item:
  `code`, `icon`, or `image` (`{src, alt}`); an image with empty `alt` is
  decorative, a non-empty `alt` joins the choice's accessible name. Odoo parity
  for card media is not yet verified.

## Switch Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.switch`.
- Props: `id` is required; exactly one of `label`, `aria_label`, or
  `labelledby` is required; `checked`, `disabled`, `invalid`, `description`,
  `describedby`, `label_wrapper`, and trusted composition-only `extra_class`
  are optional.
- Markup: renders Bootstrap `.form-check.form-switch`, native
  `.form-check-input type="checkbox" role="switch"`, optional sibling
  `.form-check-label`, and optional `.form-text` description outside the
  wrapper. `label_wrapper` renders the switch surface as a `<label>` and
  therefore requires `aria_label` or `labelledby`.
- Accessibility: visible labels bind with `for`/`id`; aria-label-only and
  labelledby modes are mutually exclusive; external `describedby` and local
  description IDs are merged into one `aria-describedby` value.
- Behavior owner: native checkbox/switch behavior and Bootstrap form styling;
  no custom JavaScript.

## Spinner Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, and demo route suites passed against
  HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.spinner`.
- Props: `aria_label` defaults to `Loading`; `size` defaults to empty;
  trusted composition-only `extra_class` is optional.
- Sizes: empty and `sm`, mapping to `.spinner` and `.spinner.spinner-sm`.
- Markup: renders a Bootstrap-native `.spinner` status wrapper, the
  `loader-circle` Lucide body with `data-icon="inline-start"`, and a
  `.visually-hidden` status label.
- Accessibility: the status label is required after trimming and is escaped in
  the visually hidden text.
- Behavior owner: CSS animation from generated style-core; no custom
  JavaScript.
- Odoo difference: the target build-time icon helper is represented by inline
  SVG in the Odoo adapter because QWeb has no HTML build-time icon renderer.

## Accordion Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, and live browser
  interaction evidence passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.accordion`.
- Props: `id` and non-empty `items` are required; `flush` defaults to `True`;
  `always_open` defaults to `False`; trusted composition-only `extra_class` is
  optional.
- Item fields: `id` and `title` are required; `content`, `open`, and
  `disabled` are optional.
- Markup: renders `.accordion.w-100`, optional `.accordion-flush`,
  `.accordion-item`, `.accordion-header`, `.accordion-button`,
  `.accordion-collapse.collapse`, and `.accordion-body`. Panel IDs are derived
  from the wrapper ID plus each item ID.
- Accessibility: each trigger carries `aria-expanded`, `aria-controls`, and an
  ID that labels its panel via `aria-labelledby`. Disabled items render disabled
  trigger buttons.
- Behavior owner: Bootstrap Collapse data API owns open/close behavior.
- Odoo difference: scalar item titles and content are escaped by default.
  Trusted QWeb slot content can be passed as an item content value and is
  preserved by `t-out`; the adapter does not use `t-raw`.
- Odoo difference: the target build-time chevron helper is represented by an
  inline SVG with `data-icon="inline-end"` and
  `data-lucide="chevron-down"`.

## Tabs Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, browser `shown.bs.tab`,
  full `/moo`, and full `/moo_demo` suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.tabs`.
- Props: `id` and non-empty `items` are required; `orientation` defaults to
  `horizontal` and accepts `horizontal` or `vertical`; trusted
  composition-only `extra_class` is optional.
- Approved local development extension (2026-10-10): `height` defaults to
  `stable`; `content` uses `tabs--content-height` to size the area from its
  active panel only. The published 1.1.0 snapshot remains unchanged.
- Item fields: `id` and `title` are required; `content`, `active`, and
  `disabled` are optional.
- Markup: renders `.tabs`, `.tabs-list.nav.nav-pills`, `.nav-link`,
  `.tab-content`, and `.tab-pane.fade`. Vertical orientation adds
  `.tabs--vertical`, `.flex-column`, `aria-orientation="vertical"`, and uses
  Bootstrap pill toggles; horizontal orientation uses Bootstrap tab toggles.
- Accessibility: the wrapper creates one `role="tablist"` with `role="tab"`
  triggers and `role="tabpanel"` panes. Each trigger carries `aria-selected`
  and `aria-controls`; each panel carries `aria-labelledby`. The first item is
  active by default when no item declares `active=True`; exactly one active
  item may be declared.
- Behavior owner: Bootstrap Tab data API owns tab activation. `moo` adds no
  custom JavaScript for this primitive.
- Odoo difference: scalar titles and content are escaped by default. Trusted
  QWeb slot content can be passed as an item content value and is preserved by
  `t-out`; the adapter does not use `t-raw`.
- Odoo difference: multiple active declarations are rejected as an adapter
  guard so server-rendered tab state remains deterministic.

## Collapsible Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, browser
  `hidden.bs.collapse` / `shown.bs.collapse`, full `/moo`, and full
  `/moo_demo` suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.collapsible`.
- Props: `id`, `title`, and `content` are required; `trigger_aria_label`
  defaults to `Toggle`; `open` defaults to `False`; trusted composition-only
  `extra_class` is optional.
- Markup: renders `.collapsible`, `.collapsible-header`,
  `.collapsible-title`, a composed `moo.button` trigger, `.collapse` with
  optional `.show`, and `.collapsible-content`.
- Trigger contract: the trigger is a ghost icon-sm button with the target
  `chevrons-up-down` Lucide body, `data-bs-toggle="collapse"`,
  `data-bs-target="#<id>"`, `aria-controls="<id>"`, and `aria-expanded`
  matching the initial `open` state.
- Accessibility: visible title text is required and escaped; the trigger must
  have a non-empty accessible label through `trigger_aria_label` or the
  composed `moo.button` guard.
- Behavior owner: Bootstrap Collapse data API owns open/close behavior. `moo`
  adds no custom JavaScript for this primitive.
- Odoo difference: scalar titles and content are escaped by default. Trusted
  QWeb slot content can be passed as the content value and is preserved by
  `t-out`; the adapter does not use `t-raw`.

## Badge Contract

- HTML evidence: `8fb6e84`, accepted in admin shell Phase 7.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.badge`.
- Props: `label` required; `variant` defaults to `default`; `pill` defaults to
  `False`; `visually_hidden` defaults to empty; `extra_class` is trusted
  composition-only.
- Variants: `default`, `secondary`, `destructive`, `outline`, `success`,
  `warning`, `info`, `light`, `dark`.
- Class map: Bootstrap `.badge` plus `text-bg-primary`, `text-bg-secondary`,
  `text-bg-danger`, `border text-body-secondary`, `text-bg-success`,
  `text-bg-warning`, `text-bg-info`, `text-bg-light`, or `text-bg-dark`.
- Accessibility: visible label is required; optional visually hidden context is
  rendered in a nested `.visually-hidden` span.
- Odoo difference: callers pass a `props` dictionary instead of Jinja macro
  keyword arguments.

## Separator Contract

- HTML evidence: `78de912`, accepted in admin shell Phase 10.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.separator`.
- Props: `orientation` defaults to `horizontal`; `decorative` defaults to
  `True`; `extra_class` is trusted composition-only.
- Orientations: `horizontal` and `vertical`.
- Markup: horizontal renders native `<hr>`; vertical renders Bootstrap `.vr`.
- Accessibility: decorative separators are `aria-hidden="true"`; nondecorative
  vertical separators render `role="separator"` and
  `aria-orientation="vertical"`. Nondecorative horizontal separators rely on
  the native `<hr>` role.
- Odoo difference: no component SCSS is added unless browser evidence proves a
  gap.

## Avatar Contract

- HTML evidence: `7768d45`, accepted in admin shell Phase 8.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.avatar`.
- Props: `src`, `alt`, `name`, `initials`, `fallback`, `size`, `badge`,
  `badge_icon`, `badge_dot`, `badge_class`, `badge_aria_label`, and trusted
  composition-only `extra_class`.
- Sizes: default, `sm`, and `lg`.
- Markup: image mode renders `<img src alt>` inside `.avatar`; fallback mode
  renders escaped initials/fallback inside `.avatar-fallback` with `role="img"`
  and an accessible label from `name`, `alt`, `fallback`, or `initials`.
- Accessibility: image mode requires `alt`; fallback mode requires `initials`;
  fallback accessible name must not be empty. Badge icons and dots are
  decorative unless `badge_aria_label` promotes them to status text.
- Selectors: `.avatar`, `.avatar-sm`, `.avatar-lg`, `.avatar--has-image`,
  `.avatar-fallback`, and `.avatar-badge*`.
- Odoo difference: Odoo SCSS uses Bootstrap/Odoo runtime variables with Sass
  fallbacks (`--bs-body-color`, `--bs-border-color`, `--bs-tertiary-bg`) instead
  of HTML catalog-only `--moo-*` shell tokens, because the portal runtime does
  not always expose Bootstrap root custom properties.

## Button Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.button`.
- Props: `label`, `variant`, `size`, `element`, `href`, `type`, `disabled`,
  `loading`, `icon`, `icon_position`, `aria_label`, `toggle`, `dropdown`,
  `dropdown_caret`, `dropdown_offset`, `dropdown_auto_close`,
  `collapse_target`, `collapse_open`, `tooltip`, `tooltip_placement`,
  `tooltip_html`, `popover_content`, `popover_title`, `popover_placement`,
  `popover_html`, `dialog_target`, `sheet_target`, `toast_target`, `dismiss`,
  and trusted composition-only `extra_class`.
- Variants: `default`, `primary`, `secondary`, `outline`, `outline-primary`,
  `outline_primary`, `outline-success`, `outline-danger`, `ghost`,
  `destructive`, `success`, `warning`, `info`, `light`, `dark`, and `link`.
- Elements: native `button`, `input`, and anchor-style `a`. Link helpers infer
  `a` from `href`; button-only Bootstrap plugins stay on real buttons.
- Accessibility: icon-only buttons require `aria_label`; disabled anchor
  buttons expose button semantics and remain noninteractive.
- Toast trigger hook: `toast_target` renders `data-toast-target="#template-id"`
  on button and anchor outputs. This is a rendered-HTML wiring hook for catalog
  cloning, not a public Toast manager or Promise-returning API.
- Odoo difference: callers pass trusted icon markup through a named prop; Moo
  does not ship a separate icon component yet. Dropdown trigger attributes are
  button-only; anchor buttons do not become Dropdown triggers.

## Tooltip Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, and browser smoke suites
  passed against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.tooltip_trigger`.
- Props: `label` and `text` are required; `placement` defaults to `top` and
  accepts `top`, `right`, `bottom`, or `left`; `html` defaults to `False`;
  `href` defaults to `#!`; `disabled` defaults to `False`; `content` and
  `extra_class` are trusted composition-only inputs.
- Markup: enabled triggers render an anchor with `.tooltip-trigger` and
  Bootstrap `data-bs-toggle="tooltip"` attributes. Disabled control wrappers
  render a focusable `.tooltip-trigger.d-inline-block` span with `role="button"`
  and `tabindex="0"` around the slotted disabled control.
- Accessibility: the accessible label must be non-empty. Triggers with slotted
  icon/content receive `aria-label`; disabled-control wrappers remain
  keyboard-focusable so Bootstrap can expose the tooltip on focus.
- Behavior owner: Bootstrap Tooltip owns overlay lifecycle, positioning, and
  sanitized HTML rendering when enabled. The Odoo adapter adds the scoped
  `moo.tooltip` public interaction only to instantiate Bootstrap Tooltip
  instances inside `.moo-ui`, because Odoo does not auto-instantiate Tooltip
  data attributes on portal pages. The interaction also resets the local
  Tooltip instance delay to `{show: 0, hide: 0}` so Odoo's global 1000ms hover
  delay does not change the HTML catalog contract.
- Odoo difference: scalar tooltip strings remain attribute-escaped by QWeb; the
  browser-decoded value is handed to Bootstrap, whose configured sanitizer
  remains the HTML safety boundary for `html=True`.

## Popover Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, and browser smoke suites
  passed against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.popover_dismiss_trigger`.
- Props: `label` and `content` are required; `title` is optional; `placement`
  defaults to `top` and accepts `top`, `right`, `bottom`, or `left`; `html`
  defaults to `False`; `href` defaults to `#!`; empty `href` omits the
  attribute; `container` and `extra_class` are optional.
- Markup: triggers render a focusable anchor with `role="button"`,
  `tabindex="0"`, `.btn.btn-outline-secondary`, `data-bs-toggle="popover"`,
  `data-bs-trigger="focus"`, `data-bs-placement`, `data-bs-content`, and
  optional `data-bs-title`, `data-bs-container`, and `data-bs-html`.
- Accessibility: the visible label must be non-empty. The dedicated anchor keeps
  Bootstrap's focus-triggered dismiss pattern reliable and avoids `href="#"`
  page-top jumps by defaulting to `#!`.
- Behavior owner: Bootstrap Popover owns overlay lifecycle, positioning, focus
  dismiss behavior, and sanitized HTML rendering when enabled. The Odoo adapter
  adds the scoped `moo.popover` public interaction to instantiate Bootstrap
  Popover instances inside `.moo-ui`, because Odoo portal pages do not
  auto-instantiate Popover data attributes. The interaction adds a
  `moo-popover` custom class so Bootstrap-generated body overlays can receive
  the same arrowless visual contract as the scoped HTML catalog output without
  changing unrelated Odoo popovers.
- Odoo difference: scalar content/title strings remain attribute-escaped by
  QWeb; the browser-decoded values are handed to Bootstrap, whose configured
  sanitizer remains the HTML safety boundary for `html=True`.

## Dialog Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, and browser smoke suites
  passed against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.dialog`, `moo.dialog_header`, `moo.dialog_body`, and
  `moo.dialog_footer`.
- `moo.dialog` props: `id` required; `size` defaults to `default` and accepts
  `default`, `sm`, `lg`, `xl`, or `fullscreen`; `centered`, `scrollable`, and
  `static` default to `False`; `direction` defaults to empty and accepts empty,
  `ltr`, `rtl`, or `auto`; `aria_label`, `describedby`, and trusted
  `extra_class` are optional.
- `moo.dialog_header` props: `id` and `title` required;
  `dismiss_aria_label` defaults to `Close`. `moo.dialog_body` and
  `moo.dialog_footer` accept trusted composition-only `extra_class`.
- Markup: the shell renders Bootstrap `.modal.fade`, an inner `.modal-dialog`
  with optional size, centered, and scrollable classes, and `.modal-content`
  around the caller slot. Header/body/footer templates render Bootstrap
  `.modal-header`, `.modal-title`, `.modal-body`, and `.modal-footer`; the
  header composes `moo.close_button` with `dismiss="modal"`.
- Accessibility: dialogs render `tabindex="-1"` and initial
  `aria-hidden="true"`. `aria_label` overrides `aria-labelledby`; otherwise the
  title id is derived from the dialog id. Optional `describedby` passes through
  as `aria-describedby`, and the dismiss control always has a non-empty
  accessible label.
- Behavior owner: Bootstrap Modal data API owns open/close, focus management,
  backdrop insertion/removal, static backdrop behavior, and body scroll lock.
  The Odoo adapter adds no Dialog-specific public interaction.
- Security: scalar ids, labels, descriptions, titles, and attrs render through
  escaped QWeb output or attributes. Dialog slots and `extra_class` are trusted
  template-composition inputs only and must not receive portal form or database
  text.
- Odoo difference: invalid required inputs and allowlist failures render
  sentinel text in test mode instead of raising Jinja exceptions; production
  callers should treat those sentinels as contract violations.

## Toast Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, asset, demo route, and browser smoke suites
  passed against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.toast_container`, `moo.toast`, and
  `moo.toast_template`.
- `moo.toast_container` props: `placement` defaults to `bottom-end` and
  accepts `top-start`, `top-center`, `top-end`, `bottom-start`,
  `bottom-center`, or `bottom-end`; `stacked` defaults to `False`; trusted
  `extra_class` is optional. Stacked containers require `placement="bottom-end"`
  and render `data-toast-stack="deck"`.
- `moo.toast` props: `id`, `title`, and `body` are required; `timestamp`,
  `dismiss_aria_label`, `action_label`, and `action_aria_label` are optional;
  `autohide` defaults to `True`; `delay` defaults to `5000`; `priority`
  defaults to `polite` and accepts `polite` or `assertive`; `variant` defaults
  to `default` and accepts `default`, `success`, `info`, `warning`,
  `destructive`, or `loading`, with `danger` and `error` aliases normalized to
  `destructive`.
- Markup: toasts render Bootstrap `.toast`, `.toast-header`, `.toast-body`,
  `role`, `aria-live`, `aria-atomic`, optional `data-bs-autohide="false"`,
  optional `data-bs-delay`, optional `data-toast-variant`, and a composed
  `moo.close_button` with `dismiss="toast"`. Status variants render a
  `.toast-status-icon` inline Lucide SVG matching the HTML icon name.
- Template behavior: `moo.toast_template` wraps exactly one `.toast` root in
  `<template data-toast-template="toast">`. Buttons may target templates using
  the existing `toast_target` hook, which renders `data-toast-target`.
- Accessibility: `polite` maps to `role="status" aria-live="polite"`, and
  `assertive` maps to `role="alert" aria-live="assertive"`. Non-autohiding
  toasts keep an explicit dismiss control. Action buttons remain inside the
  toast body and use their visible label unless `action_aria_label` is supplied.
- Behavior owner: Bootstrap Toast owns show/hide lifecycle, dismiss events, and
  autohide/delay behavior. The Odoo adapter adds the scoped `moo.toast` public
  interaction because Bootstrap Toast requires explicit initialization. That
  interaction owns template cloning, generated toast ids, shared stacked deck
  containers, stack index/limit metadata, and generated-toast removal after
  `hidden.bs.toast`. Generated shared stacks are moved under `<body>`, so the
  adapter repeats only the marked stack layout bridge outside `.moo-ui` scope.
- Security: scalar ids, titles, body text, timestamps, labels, and attrs render
  through escaped QWeb output or attributes. `extra_class` is trusted
  template-composition input only and must not receive portal form or database
  text.
- Odoo difference: invalid required inputs and allowlist failures render
  sentinel text in test mode instead of raising Jinja exceptions. The shared
  generated stack is marked with `data-toast-odoo-stack="shared"` to avoid
  colliding with the standalone catalog's `data-moo-catalog-toast-stack`
  marker.

## Sheet Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, demo route, and browser smoke suites passed
  against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.sheet`, `moo.sheet_header`, and `moo.sheet_body`.
- `moo.sheet` props: `id` is required; `placement` defaults to `end` and
  accepts `start`, `end`, `top`, or `bottom`; `backdrop` defaults to `True`;
  `scroll` defaults to `False`; `aria_label` is optional and overrides the
  derived `aria-labelledby` contract.
- `moo.sheet_header` props: `id` and `title` are required; `dismiss` defaults
  to `True`; `dismiss_aria_label` defaults to `Close`. `moo.sheet_body`
  accepts trusted composition-only `extra_class`.
- Markup: the shell renders Bootstrap `.offcanvas`, placement class
  `.offcanvas-<placement>`, and the extra `.sheet` marker so style-core sheet
  rules do not leak to Sidebar's mobile offcanvas. Header/body templates render
  `.offcanvas-header`, `h2.offcanvas-title`, and
  `.offcanvas-body.scroll-fade-y.no-scrollbar`; the header composes
  `moo.close_button` with `dismiss="offcanvas"` when dismissal is enabled.
- Accessibility: sheets render `tabindex="-1"` and either
  `aria-labelledby="<id>-title"` or an explicit `aria-label`. Bootstrap
  Offcanvas adds `role="dialog"` and `aria-modal="true"` while the sheet is
  shown, then removes them when hidden.
- Behavior owner: Bootstrap Offcanvas data API owns show/hide lifecycle,
  focus trap, backdrop creation/removal, Escape dismissal, scroll locking, and
  trigger focus restore. The Odoo adapter adds no Sheet-specific public
  interaction.
- Security: scalar ids, titles, labels, and attrs render through escaped QWeb
  output or attributes. Sheet slots and `extra_class` are trusted
  template-composition inputs only and must not receive portal form or database
  text.
- Odoo difference: invalid required inputs and allowlist failures render
  sentinel text in test mode instead of raising Jinja exceptions. Unlike the
  standalone catalog page, the Odoo demo keeps the sheet fixture in the portal
  page markup and relies on Bootstrap's native fixed offcanvas behavior rather
  than catalog-only portal relocation.

## Alert Dialog Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, demo route, and browser smoke suites passed
  against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.alert_dialog` and `moo.alert_dialog_header`.
- `moo.alert_dialog` props: `id` is required; `size` defaults to `default` and
  accepts the same sizes as `moo.dialog`; `centered` defaults to `True`;
  `direction` defaults to empty and accepts the same direction values as
  `moo.dialog`; `aria_label`, `describedby`, and trusted `extra_class` are
  optional.
- `moo.alert_dialog_header` props: `id` and `title` are required;
  `description` defaults to empty; `icon` accepts the Odoo adapter's current
  decorative icon allowlist (`circle-alert`, `cloud-off`).
- Markup: the shell composes `moo.dialog` with `static=True` and
  `extra_class="modal--alert"`, producing Bootstrap `.modal.fade`,
  `.modal-dialog-centered`, `.modal-content`, `data-bs-backdrop="static"`, and
  `data-bs-keyboard="false"`. The header renders
  `.modal-header.modal-header--alert`, optional decorative icon media,
  `.modal-header__content`, `.modal-title`, and optional `.modal-description`.
  Alert Dialog intentionally has no header close button; callers compose
  explicit footer actions with `moo.dialog_footer` and dismissing buttons.
- Accessibility: static markup carries `tabindex="-1"`, initial
  `aria-hidden="true"`, derived `aria-labelledby="<id>-title"` unless
  `aria_label` is supplied, and optional `aria-describedby`. Bootstrap Modal
  sets `role="dialog"` and `aria-modal="true"` while shown, then removes them
  on close; this matches the selected HTML certification browser evidence.
- Behavior owner: Bootstrap Modal data API owns open/close, focus management,
  static backdrop prevention, Escape-key prevention, backdrop
  insertion/removal, and body scroll lock. The Odoo adapter adds no Alert
  Dialog-specific public interaction.
- Security: scalar ids, titles, descriptions, labels, and attrs render through
  escaped QWeb output or attributes. Alert Dialog slots and `extra_class` are
  trusted template-composition inputs only and must not receive portal form or
  database text.
- Odoo difference: the target build-time icon helper is represented by a small
  inline SVG allowlist because QWeb has no HTML build-time icon renderer.
  Allowed icons are empty, `circle-alert`, and `cloud-off`; any other non-empty
  icon is rejected with a sentinel guard. Invalid required inputs render
  sentinel text in test mode instead of raising Jinja exceptions.

## Menubar Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive and demo route tests passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; IAB comparison against
  `https://ui.wpmoo.org/components/menubar/` confirmed the group role, ghost
  dropdown triggers, `data-bs-offset="0,8"` fixture usage, opened File menu,
  and 8px dropdown gap. See `odoo-release-parity-status.json`.
- Public template: `moo.menubar`.
- `moo.menubar` props: `aria_label` is required; trusted `extra_class` is
  optional.
- Markup: the shell renders `.menubar.d-inline-flex.align-items-center` with
  Bootstrap border and rounded utilities, `role="group"`, and the required
  accessible label. The body is a trusted composition slot intended for
  `moo.dropdown`, `moo.dropdown_menu`, `moo.dropdown_item`,
  `moo.dropdown_toggle_item`, `moo.dropdown_header`, and
  `moo.dropdown_divider`.
- Accessibility: Menubar intentionally does not render `role="menubar"` or
  `role="menuitem"` because Bootstrap Dropdown does not provide desktop
  menubar roving focus, hover switching, or submenu keyboard semantics. Each
  top-level command remains a normal Bootstrap dropdown button with
  `aria-expanded`.
- Behavior owner: Bootstrap Dropdown data API owns each trigger/menu
  lifecycle, placement, item keyboard handling, Escape dismissal, and outside
  click dismissal. The Odoo adapter adds no Menubar-specific public
  interaction.
- Security: the accessible label renders through escaped QWeb attributes.
  Menubar slots and `extra_class` are trusted template-composition inputs only
  and must not receive portal form or database text.
- Odoo difference: invalid required inputs render sentinel text in test mode
  instead of raising Jinja exceptions. The Odoo demo uses ASCII keyboard
  shortcut labels while the public catalog examples use platform symbols in
  some sample items.

## Context Menu Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: primitive, demo route, asset, and browser acceptance
  tests passed against HTML `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; IAB
  comparison against `https://ui.wpmoo.org/components/context-menu/` confirmed
  the context-menu surface, fallback trigger, dropdown menu anatomy,
  right-click, fallback Space/click, `ContextMenu` key behavior, disabled item
  state, radio mutual exclusion, and `aria-expanded` cleanup. See
  `odoo-release-parity-status.json`.
- Public template: `moo.context_menu`; public interaction:
  `moo.context_menu`.
- `moo.context_menu` props: `id`, `label`, and `items` are required.
  `fallback_label`, `align`, and trusted `extra_class`, `trigger_class`, and
  `menu_class` are optional. `align` accepts empty, `start`, and `end`.
- Markup: the shell renders `.context-menu` with a focusable
  `.context-menu-trigger` surface (`role="button"`, `tabindex="0"`,
  `aria-haspopup="menu"`, `aria-expanded="false"`, and `aria-controls`), a
  visible fallback `.context-menu-trigger.btn.btn-ghost.btn-icon-sm` button
  with `data-bs-toggle="dropdown"` and `data-context-menu-fallback="1"`, and a
  flat `.dropdown-menu.context-menu-menu` list with the required accessible
  label.
- Items: callers compose accepted dropdown item templates into the trusted
  `items` slot. `moo.dropdown_toggle_item` exposes the controlled
  `context_menu_radio_group` prop for single-select groups; arbitrary raw attrs
  are not exposed.
- Accessibility: Context Menu keeps the visible fallback trigger available for
  touch and assistive technology users. Keyboard users can focus the surface and
  open with `Shift+F10` or the `ContextMenu` key; pointer users can right-click
  the trigger surface. Disabled items stay visible but inert.
- Behavior owner: Odoo owns the narrow invocation bridge for `contextmenu`,
  `Shift+F10`, the `ContextMenu` key, fallback Space activation,
  disabled-item inertness, radio-group mutual exclusion, focus return, and
  trigger `aria-expanded` synchronization. Bootstrap Dropdown owns menu
  positioning after show, outside click dismissal, Escape dismissal, and
  fallback trigger lifecycle.
- Security: scalar ids and labels render through escaped QWeb output or
  attributes. Context Menu slots and trusted class props are
  template-composition inputs only and must not receive portal form or database
  text. The adapter adds no public route, model, ACL, `sudo()`, or database
  write.
- Odoo difference: invalid required inputs and allowlist failures render
  sentinel text in test mode instead of raising Jinja exceptions. The target
  build-time icon helper is represented by an inline SVG because QWeb has no
  HTML build-time icon renderer.

## Slider Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: `moo.slider` and `moo.slider_range` were first covered
  by RED missing-template tests, then by passing component-scoped QWeb tests,
  asset-order/runtime-symbol tests, browser acceptance for output/fill sync,
  pointer updates, RTL, and disabled state, and IAB comparison against
  `https://ui.wpmoo.org/components/slider/`. See
  `odoo-release-parity-status.json`.
- Public templates: `moo.slider` and `moo.slider_range`; public interaction:
  `moo.slider`.
- `moo.slider` props: `id` and exactly one of `label` or `aria_label` are
  required. `name`, `value`, `min`, `max`, `step`, `disabled`, `show_output`,
  `orientation`, and trusted `extra_class` are optional. `orientation` accepts
  `horizontal` and `vertical`; `max` must be greater than `min`, and `value`
  must stay within range.
- `moo.slider_range` props: `id` and exactly one of `label` or `aria_label` are
  required. `start_name`, `end_name`, `start_value`, `end_value`, `min`, `max`,
  `step`, `disabled`, `show_output`, `orientation`, and trusted `extra_class`
  are optional. Start and end values must be ordered and within range.
- Markup: both templates render native `input[type="range"].form-range`
  controls inside a `[data-slider]` root and a `[data-slider-track]` visual
  track with `[data-slider-range]` fill. The range helper renders two native
  inputs with `data-slider-thumb="start"` and `data-slider-thumb="end"` under a
  `role="group"` container labelled by the visible or visually hidden label.
- Accessibility: the native input owns slider semantics, keyboard behavior,
  form serialization, and disabled behavior. The decorative fill never renders
  `role="slider"` or `role="progressbar"`. Vertical orientation adds
  `aria-orientation="vertical"`, and range thumbs expose explicit Minimum and
  Maximum accessible labels.
- Behavior owner: Odoo owns the small synchronization bridge for output text,
  CSS fill variables, range crossing guard, pointer-to-value updates, RTL
  pointer math, and dispose cleanup. Native inputs own keyboard value changes.
- Security: scalar ids, labels, names, and numeric attributes render through
  escaped QWeb output or attributes. The HTML macro's raw `attrs` extension is
  intentionally not exposed in Odoo. `extra_class` is a trusted
  template-composition input only and must not receive portal form or database
  text. The adapter adds no public route, model, ACL, `sudo()`, database write,
  third-party runtime dependency, or generated CSS patch.
- Odoo difference: invalid required inputs and allowlist failures render
  sentinel text in test mode instead of raising Jinja exceptions.

## Field Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: `moo.field`, `moo.field_description`,
  `moo.field_error`, `moo.field_group`, and `moo.fieldset` were first covered
  by RED missing-template tests, then by passing component-scoped QWeb tests and
  IAB comparison against `https://ui.wpmoo.org/components/field/`. See
  `odoo-release-parity-status.json`.
- Public templates: `moo.field`, `moo.field_description`, `moo.field_error`,
  `moo.field_group`, and `moo.fieldset`; there is no public interaction.
- `moo.field` props: `invalid` and trusted `extra_class` are optional. Content
  is supplied by the QWeb slot and remains caller-owned.
- `moo.field_description` and `moo.field_error` props: `id` and `text` are
  required. Text renders through escaped QWeb output; ids render as attributes.
- `moo.field_group` props: trusted `extra_class` is optional. Content is
  supplied by the QWeb slot.
- `moo.fieldset` props: `legend` is required; `description` and trusted
  `extra_class` are optional. Slot content remains caller-owned.
- Markup: field helpers render the documented `field`, `field-description
  form-text`, `field-error invalid-feedback`, `field-group`,
  `field-fieldset`, and `field-legend` classes without duplicating Input,
  Textarea, Select, Checkbox, Radio Group, or Switch internals.
- Accessibility: Field does not create controls or validation behavior. Callers
  must keep labels before controls, connect helper/error text through
  `aria-describedby`, and place invalid state on the native control. Fieldset
  uses native `<fieldset>` and `<legend>` semantics.
- Security: helper text, errors, and legends are escaped. Slots and
  `extra_class` are trusted template-composition inputs only and must not
  receive portal form or database text. The adapter adds no public route, model,
  ACL, `sudo()`, database write, JavaScript interaction, third-party runtime
  dependency, or generated CSS patch.
- Odoo difference: invalid required inputs and allowlist failures render
  sentinel text in test mode instead of raising Jinja exceptions.

## Form Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
  The HTML registry slug is `form`; the source macro lives in
  `src/components/field.html.jinja`.
- Target Odoo evidence: `moo.form` was first covered by RED missing-template
  tests, then by passing component-scoped QWeb tests, full `/moo` suite, and IAB
  comparison against `https://ui.wpmoo.org/components/form/`. See
  `odoo-release-parity-status.json`.
- Public template: `moo.form`; there is no public interaction.
- Props: `novalidate` and trusted `extra_class` are optional. The helper does
  not add implicit `action` or `method` defaults. Optional native `id`,
  `method`, root-relative `action`, CSRF and confirmation attributes follow
  `ODOO_HOST_SURFACE.md`. Native `enctype` accepts only
  `application/x-www-form-urlencoded` or `multipart/form-data`; omission
  preserves the default encoding.
- Markup: renders a native `<form class="field-form">` with optional
  `novalidate`. Content is supplied by the QWeb slot and is expected to compose
  Field, Fieldset, and Bootstrap-native form controls.
- Accessibility: callers own labels, helper/error relationships, validation
  state, submit/reset button types, and tab order. Nested forms are outside the
  contract.
- Security: the helper introduces no route or persistence behavior. Slot
  content and `extra_class` are trusted template-composition inputs only and
  must not receive portal form or database text. The adapter adds no public
  route, model, ACL, `sudo()`, database write, JavaScript interaction,
  third-party runtime dependency, implicit action/method default, or generated
  CSS patch.
- Odoo difference: the demo uses a `type="button"` primary action so the
  fixture remains non-submitting while still showing form-level actions.

## Combobox Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: `moo.combobox`, `moo.combobox_options`,
  `moo.combobox_option_content`, and `moo.combobox_chip` were first covered by
  RED missing-template tests, then by passing component-scoped QWeb tests,
  asset-order/runtime-symbol tests, browser acceptance, and IAB comparison
  against `https://ui.wpmoo.org/components/combobox/`. See
  `odoo-release-parity-status.json`.
- Public templates: `moo.combobox`, `moo.combobox_options`,
  `moo.combobox_option_content`, and `moo.combobox_chip`; public interaction:
  `moo.combobox`.
- Props: `id`, `items`, and exactly one of `label` or `aria_label` are
  required. `name`, `placeholder`, `selected`, `multiple`, `show_clear`,
  `clear_aria_label`, `open`, `highlight_first`, `invalid`, `disabled`,
  `required`, `describedby`, `dir`, and trusted `extra_class` are optional.
- Items: plain options require unique `value` and non-empty `label`; grouped
  options require a non-empty group label and a non-empty `options` list.
  One-level groups are supported; nested groups are rejected.
- Markup: single mode renders a native text input with one hidden value field.
  Multiple mode renders removable chips, a text input, and one hidden value per
  selected item. The suggestion popup is a Bootstrap `.dropdown-menu`
  listbox; disabled options stay visible but inert.
- Accessibility: the input owns `role="combobox"`, `aria-expanded`,
  `aria-controls`, `aria-autocomplete`, and optional `aria-describedby`.
  Options own `role="option"` and `aria-selected`. At runtime the input's
  `aria-activedescendant` names the active option, which carries
  `aria-current`. The live region reports filter result changes.
- Behavior owner: Odoo owns the scoped interaction because Bootstrap 5.3.3 has
  no Combobox plugin. The interaction owns open/close, filtering, keyboard
  navigation, single/multiple selection, chip removal, clear behavior,
  disabled-option guarding, hidden value sync, and dispose cleanup.
- Security: ids, labels, descriptions, names, values, and ARIA attributes
  render through escaped QWeb output or attributes. `extra_class` is a trusted
  template-composition input only and must not receive portal form or database
  text. The adapter adds no public route, model, ACL, `sudo()`, database write,
  third-party runtime dependency, or generated CSS patch.
- Odoo difference: option ids are deterministic from sanitized option values,
  rather than build-order numbers, so server-rendered ARIA relationships remain
  stable across QWeb render paths. Invalid required inputs and allowlist
  failures render sentinel text in test mode instead of raising Jinja
  exceptions.

## Toggle Group Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, selected target.
- Target Odoo evidence: QWeb, demo browser smoke, full `/moo`, full
  `post_install,/moo_demo`, compileall, diff, security grep, and live IAB
  comparison against `https://ui.wpmoo.org/components/toggle-group/`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.toggle_group`.
- Props: `name`, `legend`, and `items` are required. `type` defaults to
  `single` and accepts `single` or `multiple`; `variant` defaults to `default`
  and accepts `default` or `outline`; `size` defaults to `default` and accepts
  `default`, `sm`, or `lg`; `vertical`, `spacing`, `disabled`, and trusted
  composition-only `extra_class` are optional.
- Item fields: `id` is required; `label` or `aria_label` is required; `value`
  defaults to the item id; `pressed`, `disabled`, and trusted icon markup are
  optional. Falsey values such as `0` are preserved for native form
  submission.
- Markup: renders a `.toggle-group.d-inline-flex` wrapper with Bootstrap gap
  utilities, native `.btn-check` radio or checkbox inputs, and adjacent
  `.btn` labels. Single mode renders shared-name radios; multiple mode renders
  shared-name checkboxes with repeated submitted values.
- Accessibility: the wrapper carries `role="group"` and an escaped accessible
  label from `legend`; visible labels bind through `for`/`id`; icon-only items
  require `aria_label`.
- Behavior owner: native radio/checkbox behavior plus Bootstrap button-check
  CSS own checked state, focus, pointer activation, keyboard activation, and
  form serialization. `moo` adds no custom JavaScript for Toggle Group.
- Odoo difference: caller-supplied plain icon strings remain escaped unless
  they are passed as trusted QWeb composition markup. The adapter intentionally
  does not expose arbitrary input-attribute passthroughs.

## Dropdown Menu Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.dropdown`, `moo.dropdown_menu`,
  `moo.dropdown_item`, `moo.dropdown_toggle_item`, `moo.dropdown_header`,
  `moo.dropdown_identity`, and `moo.dropdown_divider`.
- `moo.dropdown` props: `label` required; `align` defaults to empty and accepts
  empty, `start`, or `end`; `variant`, `size`, `caret`, `dropdown_offset`,
  `offset`, `dropdown_auto_close`, `auto_close`, `aria_label`, trusted
  `extra_class`, and trusted `button_class` are optional.
- `moo.dropdown_menu` props: `align` accepts empty, `start`, or `end`; trusted
  `extra_class` is optional.
- `moo.dropdown_item` props: `label` required; `href`, `active`, `disabled`,
  `destructive`, `target`, `rel`, `shortcut`, trusted `icon`, trusted
  `icon_box`, and trusted `extra_class` are optional. Items with `href` render
  links; items without `href` render buttons. A `target` requires `rel`.
- `moo.dropdown_toggle_item` props: `label` required; `pressed`, `disabled`,
  `shortcut`, trusted `icon`, and trusted `extra_class` are optional.
- `moo.dropdown_header` requires `label`; `moo.dropdown_divider` accepts trusted
  `extra_class`.
- `moo.dropdown_identity` props: `name` is required; `email` is optional;
  `src` and `alt` are optional together with the existing Avatar rule that an
  image requires `alt`; `initials` is required when `src` is absent; trusted
  `extra_class` is optional. It renders the existing sidebar account identity
  row and composes `moo.avatar` internally; the caller owns the following
  divider, menu items, authorization filtering, and action order.
- Behavior owner: Bootstrap Dropdown data API owns open/close, placement, and
  keyboard behavior. `moo` adds no custom JavaScript for this primitive.
- Accessibility: the trigger is a real button with `data-bs-toggle="dropdown"`
  and initial `aria-expanded="false"`. Disabled link items expose
  `aria-disabled="true"` and leave keyboard navigation; active links expose
  `aria-current="true"`.
- Security: labels, shortcuts, and URLs render through escaped QWeb output or
  attributes. `icon`, `icon_box`, `extra_class`, and `button_class` are trusted
  template-composition inputs only and must not receive portal form or database
  text.

## Navigation Contract

- Steps follow-up: visually accepted local Core `29191dc`; generic Odoo and
  consumer-project evidence is kept in the maintainers' workspace. This extension uses
  a development package and is not the published RC10 artifact.
- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.nav_menu` and `moo.nav_item`.
- `moo.nav_menu` props: `aria_label` required; `style` defaults to `pills` and
  accepts `base`, `pills`, `underline`, or `steps`; `dir` accepts empty, `ltr`, or
  `rtl`; `vertical` and trusted `extra_class` are optional.
- `moo.nav_item` props: `label` required; `href` defaults to `#`; `active`,
  `disabled`, `badge_label`, `badge_variant`, trusted `icon`, trusted
  `end_icon`, plain-text `description`, `completed`, and plain-text
  `completed_label` (default `Completed`) are optional.
- Markup: menu renders a labeled `<nav>` containing a Bootstrap `.nav` list.
  Items render `.nav-item` and `.nav-link`. Badge output is composed through
  `moo.badge`; the Navigation template does not copy Badge markup.
  The `steps` variant is vertical, with a 2rem `.nav-link-icon` frame and a
  decorative connector. Every step supplies an icon. Completed frames consume
  theme primary colors through `data-nav-completed="true"`; completion does
  not set the current or disabled state.
- Accessibility: disabled items remove `href`, set `aria-disabled="true"`, and
  leave keyboard navigation. Active items set `aria-current="page"`.
  Completed items expose their status through visually hidden text;
  decorative icon frames are hidden from assistive technology.
- Security: labels and badge labels are escaped. Icon props and `extra_class`
  remain trusted template-composition inputs only.

## Button Group Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.button_group`.
- Props: `aria_label` required; `size` defaults to empty; `vertical`,
  `toolbar`, and trusted composition-only `extra_class`.
- Sizes: default, `sm`, and `lg`; toolbar mode ignores size classes.
- Composition: children are rendered through the QWeb `0` slot and are expected
  to call `moo.button` or compatible controls.
- Accessibility: group mode renders `role="group"`; toolbar mode renders
  `role="toolbar"`; both require a non-empty accessible label.

## Card Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.card`.
- Props: `title`, `subtitle`, `action`, `image`, `footer`, `size`, `dir`,
  trusted composition-only `extra_class`, `header_class`, `body_class`, and
  `footer_class`.
- Sizes: default and `sm`.
- Image: structured `image` data renders an optional top image region with
  escaped `src` and `alt` attributes.
- Composition: body content is the QWeb `0` slot. Footer content is a named
  value and header action is a named value so callers can prepare nested
  compositions before calling the card.
- Accessibility: card does not add roles; caller-owned heading hierarchy must
  remain valid in the surrounding page.

## Typography Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.typography`.
- Props: `variant` required; `content` required; `id` and trusted
  composition-only `extra_class` are optional.
- Variants: accepted text variants from the HTML catalog only, including
  `page-description` and `subsection-title`.
- Accessibility: semantic element choice is owned by the variant; content is
  escaped.

## Kbd Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.kbd`.
- Props: `text` required; trusted composition-only `extra_class` optional.
- Markup: renders native `<kbd>` with escaped text.

## Input Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.input`.
- Props: `id`, `name`, `label`, `label_extra`, `aria_label`, `type`, `value`,
  `placeholder`, `help`, `invalid_feedback`, `required`, `disabled`,
  `readonly`, `invalid`, `dir`, and trusted composition-only `extra_class`.
- Types: `text`, `search`, `file`, `email`, and `password`. Password inputs do
  not accept a rendered `value`. File inputs optionally accept a nonempty
  native `accept` extension/MIME filter; other types reject that attribute.
  Server-side file validation remains the host's responsibility.
- Accessibility: exactly one accessible-name path is allowed: visible `label`
  or `aria_label`. Help and invalid feedback are connected with
  `aria-describedby`; required visible labels include the decorative required
  mark.
- Odoo difference: this is a QWeb rendering helper only; form submission,
  validation, and persistence remain caller-owned.

## Textarea Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.textarea`.
- Props mirror `moo.input` where native textarea semantics apply, including
  `rows`, `value`, `placeholder`, `help`, `invalid_feedback`, and state props.
- Accessibility: exactly one accessible-name path is allowed: visible `label`
  or `aria_label`.

## Native Select Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.select`.
- Props: `id`, `name`, `label`, `aria_label`, `options`, `selected`,
  `placeholder`, `multiple`, `required`, `disabled`, `invalid`, `dir`, and
  trusted composition-only `extra_class`.
- Options: plain options and optgroups are supported through structured data.
- Accessibility: exactly one accessible-name path is allowed: visible `label`
  or `aria_label`.

## Input Group Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public templates: `moo.input_group`, `moo.input_group_text`, and
  `moo.input_group_block_addon`.
- Props: `moo.input_group` accepts `dir` and trusted composition-only
  `extra_class`; `moo.input_group_text` requires `content` and optionally
  accepts `for_id`, `id`, and `extra_class`; block add-ons require `align` as
  `start` or `end`.
- Composition: group content is the QWeb `0` slot and should call accepted form
  primitives or add-on templates; no input/select/textarea internals are copied
  into the parent.
- Accessibility: a text add-on tied to a control renders a `<label for>`.
  Decorative text add-ons render a `<span>`.

## Skeleton Contract

- HTML evidence: `364a005`, accepted in the locked style-core snapshot.
- Target Odoo evidence: primitive and asset suites passed against HTML
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`; see
  `odoo-release-parity-status.json`.
- Public template: `moo.skeleton`.
- Props: `width` required; `height`, `shape`, and trusted composition-only
  `extra_class` optional.
- Markup: renders Bootstrap placeholder classes and remains decorative.

## Chart Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, reviewed from
  `src/components/chart.html.jinja` and `src/js/components/chart.js`.
- Odoo status: `parity_accepted` for Website/Portal in `ui-odoo`;
  QWeb render tests, asset-boundary tests, and `TestMooChartBrowser` cover the
  serialized data/options contract, unsafe option-key rejection, lazy runtime
  loading, all nine public chart types, nonblank canvas render, light/dark
  theme updates, reduced-motion defaults, and dispose/reinitialize after IAB
  comparison with `ui.wpmoo.org`.
- Public macro: `chart`.
- Public root selector: `.chart`.
- Required child: direct `<canvas role="img" aria-label>`.
- Required hooks: `data-chart` for the public chart type and
  `data-chart-data` for serialized `{labels, datasets}` JSON.
- Optional hook: `data-chart-options` for JSON-object Chart.js options.
- Supported public `data-chart` values for the selected target: `area`, `line`,
  `bar`, `pie`, `doughnut`, `polarArea`, `radar`, `scatter`, and `bubble`.
- There is no public `radial` type. Radial examples use Chart.js-native
  `doughnut` and `polarArea`.
- Scatter and bubble keep the same `{labels, datasets}` contract; their
  examples use `labels: []` with object point data inside datasets.
- `area` is a public Moo alias rendered through Chart.js `line`. It keeps fill
  enabled and hides point markers by default. `line` keeps the existing filled
  default for backward compatibility; plain line examples opt out per dataset
  with `fill: false`.
- Dataset-level `datasets[].type` remains a Chart.js-native pass-through;
  public aliases such as `area` apply only to the root `data-chart` value.
- Runtime ownership for HTML2.0.0: Moo imports the external optional Chart.js
  peer through `chart.js/auto`; neither Chart.js nor color is embedded in
  `@wpmoo/ui/chart.js` or `@wpmoo/ui/chart.min.js`. npm consumers install
  Chart.js>=4.6.1 <5 explicitly; native browser/CDN hosts supply the documented
  vendor import map. The catalog serves locked vendor files and licenses
  separately. There is no implicit CDN fetch, `window.Chart` dependency,
  Recharts or React dependency. Historical1.x evidence describes bundling;
  downstream adapters retain their independently verified runtime policy.
- Odoo adapter runtime: `moo.chart` uses Odoo 19's existing
  `web.chartjs_lib` via `loadBundle("web.chartjs_lib")`, resolving the
  constructor inside the scoped public interaction. The selected Odoo reference
  provides Chart.js `4.4.5` from
  Odoo 19.0 `addons/web/static/lib/Chart/Chart.js`, MIT
  licensed, SHA-256
  `427b667ad31eef7aa3a8582ce6039bf9460f8ad3242eb7db484bdf24d3f8e134`.
  `moo` reaches `web` through its `portal` dependency, adds no
  Dashboard/Spreadsheet dependency, registers only in `web.assets_frontend`,
  and ships no vendored Chart.js fallback because compatibility acceptance
  passed.
- `data-chart-options` is an unbounded Chart.js options pass-through constrained
  to JSON objects. It is not a Moo-owned schema; callbacks and functions are not
  serializable in HTML and must use programmatic config. Unsafe keys
  `__proto__`, `constructor`, and `prototype` are ignored at every depth, and programmatic
  `config.options` wins over HTML options.
- Default dataset colors come from `--moo-chart-1` through `--moo-chart-5`,
  with Bootstrap semantic token fallbacks. Cartesian, radar, scatter, and
  bubble charts assign that palette by dataset; pie, doughnut, and `polarArea`
  charts cycle it by slice. Explicit Chart.js dataset color fields are
  preserved; unset fields continue to follow the active palette.
- Legend and tooltip color markers use matching compact circular swatches with
  aligned marker size, border color, and text offset. Line, area, and radar
  strokes are kept thin for point readability, and line, area, radar, and
  scatter hover points remain slightly larger than the static legend/tooltip
  marker while using the same series color.

## Data Table Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, reviewed from
  `src/components/datatable.html.jinja` and `src/js/components/datatable.js`.
- Odoo status: `parity_accepted` for Website/Portal in
  `ui-odoo` commit
  `c272c2b050952cc2e37144fe7168eb427bc2228e`; QWeb render tests and
  `TestMooDataTableBrowser` cover filtering, sorting, selection, column
  visibility, pagination, and responsive card toggles after IAB comparison with
  `ui.wpmoo.org`.
- Public root selector: `.datatable`; the server-rendered table uses
  `.datatable-table` inside `.datatable-frame`.
- Required structure: `data-datatable-row` rows, `data-datatable-column` cells,
  and a `data-datatable-results-summary` live region. Rows may carry
  `data-datatable-search`, `data-datatable-facet-*`, and
  `data-datatable-sort-value` attributes.
- Interactive hooks include `data-datatable-search`, facet option hooks,
  `data-datatable-sort-key`/`data-datatable-sort-action`,
  `data-datatable-select-row`/`data-datatable-select-all`, column visibility,
  pagination, and bulk-action attributes. Responsive card views use
  `data-datatable-cards` and `data-datatable-card-for`.
- Bootstrap owns the table, form, dropdown, and pagination markup primitives.
  Moo's optional `@wpmoo/ui/datatable.js` module owns search, filtering,
  sorting, selection, column visibility, pagination, and bulk actions. The
  module is explicitly initialized and never scans the document on import.
- Server-rendered hosts may provide trusted component output for rich cells, but
  scalar cell values, row metadata, labels, identifiers, and data attributes
  must be escaped. Remote data querying is outside this contract.
- Odoo and PHP difference: the PHP package accepts structured `columns`, `rows`,
  `facets`, and `bulk_actions` arrays and uses `Markup` only for trusted
  composed cell/card output. No PHP or Odoo runtime is implied by the HTML
  evidence.

## Date Picker Contract

- HTML evidence: `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`, reviewed from
  `src/components/datepicker.html.jinja` and `src/js/components/datepicker.js`.
- Odoo status: `parity_accepted` for Website/Portal in
  `ui-odoo` commit
  `b8e52127525e5e1959730ac6748702eb92b80c0d`; QWeb render tests, asset-order
  tests, and `TestMooDatePickerBrowser` cover single date selection, range
  selection, six-week calendar rendering, disabled/min/max dates, keyboard
  navigation, inline preset selection, RTL locale/direction, dark-mode portaled
  popovers, and dispose/reinitialize after IAB comparison with `ui.wpmoo.org`.
- Public templates: `moo.datepicker`, `moo.date_range_picker`, and
  `moo.calendar`.
- Public roots: `[data-datepicker]`, `[data-datepicker-range]`, and
  `[data-calendar]`.
- Required trigger/popover structure: date pickers render a
  `[data-datepicker-trigger]` button with `aria-haspopup="dialog"`,
  `aria-expanded`, and `aria-controls`; the surface is
  `[data-datepicker-popover]` with `role="dialog"` and `hidden` while closed.
- Form serialization: single pickers write one hidden
  `[data-datepicker-input]`; range pickers write
  `[data-datepicker-range-start]` and `[data-datepicker-range-end]`.
- Calendar runtime: Odoo's scoped `moo.datepicker` public interaction renders
  the six-week day grid, month controls, presets, selected/range/today/outside
  state, roving active-date state, and keyboard navigation. Bootstrap has no
  native Date Picker component, so there is no Bootstrap data API dependency.
- Dependency boundary: no external date-picker dependency is introduced.
- Odoo integration difference: open popovers are portaled to a body-level
  `.moo-ui` host so they are not clipped by portal containers. The interaction
  synchronizes `data-bs-theme` and `dir` to that host and the popover, preserving
  the selected target's dark-mode and RTL contracts without modifying generated
  `moo-core.css`.
- Security and escaping: scalar labels, names, IDs, dates, and JSON date lists
  are escaped by QWeb; rich day/cell content is not accepted by the Odoo
  adapter.

## HTML Runtime Interaction Freeze

The following observable contracts are frozen before optional public ESM
extraction. They describe current accepted behavior, not private function names
or file layout. Extraction may add explicit instance lifecycle but must not
silently alter these interactions.

### Chart Runtime Contract

- Behavior owner: Moo UI, because Bootstrap ships no Chart component.
- One `.chart` root owns one Chart.js instance and one theme observer.
- `getInstance`, `getOrCreateInstance`, and `dispose` are idempotent and
  lifecycle-safe. Repeated initialization returns the same instance; stale
  disposal cannot clear a newer instance.
- Constructor config has precedence over rendered attributes for `type`, `data`,
  and `options`. `data-chart-options` overrides Moo defaults but remains below
  programmatic `config.options`.
- Theme changes re-read Bootstrap `--bs-*` tokens and optional
  `--moo-chart-*` palette tokens from the nearest `data-bs-theme` scope and
  re-theme datasets, scales, legends, and tooltips. Inline `style` mutations on
  that same theme scope are observed so catalog/theme-builder palette changes
  update existing Chart.js instances.
- Importing `@wpmoo/ui/chart.js` never scans the document. Consumers initialize
  the roots they own explicitly.
- Reduced-motion users receive disabled default chart animation unless callers
  explicitly supply animation options.

### Combobox Runtime Contract

- Behavior owner: Moo UI, because Bootstrap 5.3.3 has no Combobox component.
- Initialization is scoped to one `.combobox` root and its input, menu, options,
  hidden values, chips, clear control, empty state, and live region.
- Focusing or clicking the enabled input opens the suggestion list. A closed
  initial example must not scroll while initializing.
- Input filters options case-insensitively, updates group/separator visibility,
  reports result count through the live region, and highlights the first
  available result.
- Arrow Up/Down moves the active descendant among visible enabled options and
  keeps it visible inside the menu without scrolling the catalog page.
- Enter selects the active option. Single selection closes the menu and writes
  the hidden value; multiple selection keeps the menu open, toggles the option,
  renders chips, and writes one hidden input per selected value.
- Backspace on an empty multiple input removes the last selected chip. Explicit
  chip-remove controls remove only their own value.
- Escape closes the menu; Tab closes it without selecting another option.
- The clear control resets a single selection, restores the indicator, and
  returns focus to the input.
- Outside click closes the menu and clears active-descendant state.
- Disabled inputs/options remain noninteractive. `aria-expanded`,
  `aria-activedescendant`, `aria-current`, and `aria-selected` track visible
  state. Invalid and described-by relationships remain markup-owned.
- Light/dark, LTR/RTL, narrow/wide, basic, multiple, grouped, custom-item,
  clearable, invalid, disabled, and initially-open examples retain their
  accepted rendering.

### Sidebar Runtime Contract

- Behavior owner: Moo UI for shell state, persistence, collapsed flyouts, and
  responsive orchestration. Bootstrap continues to own Dropdown, Collapse,
  Offcanvas, and Tooltip plugin behavior.
- Each `[data-slot="sidebar-wrapper"]` owns independent expanded/collapsed state.
  A wrapper key persists desktop state in local storage when storage is
  available; storage failure is non-fatal.
- Desktop trigger, rail, and Cmd/Ctrl+B toggle expanded/collapsed state and
  synchronize `aria-expanded`. Mobile trigger delegates to Bootstrap Offcanvas.
- Responsive changes close transient flyouts, clear temporary positioning,
  synchronize controls, and refresh collapsed-state tooltips.
- Collapsed nested submenus open as side flyouts; opening one closes sibling
  flyouts and open Sidebar dropdowns. Outside click closes the active flyout.
- Header workspace dropdowns may be positioned beside the collapsed icon rail;
  temporary custom properties are removed when hidden or resized.
- A control that already owns Dropdown or Collapse never receives a competing
  Tooltip instance. Collapsed tooltips use a dedicated non-plugin anchor and
  are disposed when no longer needed or before conflicting interaction.
- Identity triggers and disclosure rows do not receive collapsed tooltips.
- RTL reverses logical placement without changing state ownership.
- Floating, inset, left/right, contained-demo, desktop/mobile, light/dark, and
  expanded/collapsed appearances remain unchanged. The browser console must
  contain no duplicate Bootstrap-instance warning.

### Sidebar Odoo Implementation State

- Odoo state: `parity_accepted` for the selected target
  `05f99aa79aa5626b412bb2c5adf496dd7e2cedf7`. Implemented on `19.0` through
  Odoo commit `c41a002fbf214abf7aad2503c1d727a2174c50e1`.
- Public surface: 24 `moo.sidebar_*` QWeb templates in
  `moo/views/components/sidebar.xml`, plus the `moo.sidebar` public interaction
  in `moo/static/src/interactions/sidebar.js` registered under
  `public.interactions`.
- Ownership review passed: the interaction delegates to Bootstrap Offcanvas,
  Dropdown, Collapse, and Tooltip instead of reimplementing them. Moo owns only
  shell state, local-storage persistence, Cmd/Ctrl+B, and collapsed flyouts.
  Collapsed flyouts are a verified Bootstrap gap, because Collapse cannot render
  a disclosure as a positioned side panel.
- `moo.scss` remains Odoo integration-only. It contains the portal/footer
  adjustments needed by the Odoo host plus the scoped dark-mode card-body fix;
  vendored `moo-core.css` remains generated from the HTML source.
- Automated evidence present: sidebar primitive assertions in
  `moo/tests/test_sidebar.py`; asset ordering and LTR/RTL bundle compilation in
  `moo/tests/test_assets.py`; demo route assertions in
  `moo_demo/tests/test_demo_route.py`; and browser acceptance in
  `moo_demo/tests/test_sidebar_browser.py`.
- Target Odoo evidence:
  `docker compose run --rm odoo odoo -c /etc/odoo/odoo.conf -d ui -u moo,moo_demo --test-enable --test-tags post_install,/moo:TestSidebar --stop-after-init --log-level=error`
  passed;
  `docker compose run --rm odoo odoo -c /etc/odoo/odoo.conf -d ui -u moo,moo_demo --test-enable --test-tags post_install,/moo:TestAssets --stop-after-init --log-level=error`
  passed; and
  `docker compose run --rm odoo odoo -c /etc/odoo/odoo.conf -d ui -u moo,moo_demo --test-enable --test-tags /moo_demo:TestMooSidebarBrowser --stop-after-init --log-level=test`
  passed. The RTL dropdown regression first failed with the scrolled-page
  `window.innerWidth` calculation, then passed after the interaction switched to
  `documentElement.clientWidth`; live Odoo browser evidence measured
  `edgeDelta=0.5px` and `sidebarOverlap=12.5px` at a 1742x1269 viewport.

## Table of Contents Contract

- Core identity: `table-of-contents`, preview accepted on 2026-10-07 in an
  independent HTML host. PHP/Odoo renderers are separate adoption tasks.
- Public root: `[data-toc]`. Optional `data-toc-content` identifies a native
  content scope inside the same resolved Moo owner; `data-toc-scroll-root`
  identifies its scrolling ancestor. `[data-toc-current]` carries compact
  plain-text status. These component-owned hooks follow Core's public naming
  convention; the initial unpublished `data-moo-toc*` proposal is superseded.
- Jinja: `table_of_contents(id, items, presentation="list", label="On this
  page", overview_label="Overview", content_id="", scroll_root_id="",
  extra_class="")`. Items are ordered `{ target_id, label }` plain text.
  Duplicate/empty/whitespace IDs or empty labels fail rendering; Unicode and
  reserved fragment characters are encoded. Empty items render nothing.
- List composition uses public Navigation. Compact composition uses public
  Button and Dropdown Menu inside the accepted navigation/status wrapper;
  the panel spans the navigation width and long labels wrap. Bootstrap owns
  keyboard disclosure, Escape and menu dismissal; anchors retain native
  scrolling/history. Its only component CSS is `scss/components/_toc.scss`
  (the list border and active marker); there is no scroll engine.
- Optional ESM: `@wpmoo/ui/table-of-contents.js`, default `TableOfContents`,
  also named on the aggregate. Explicit `getOrCreateInstance`, `getInstance`,
  `refresh` and `dispose`; importing alone does not scan or initialize a host.
- Runtime option `activationOffset` is finite/nonnegative and defaults to
  zero. Tracking resolves supplied IDs, selects the last passed heading or
  Overview, and marks links with `aria-current="location"`/active state.
  An actual scroll end selects the last heading; a non-scrolling page honors
  an explicit tracked fragment without selecting the last section on load.
- Layouts own position and responsive visibility. The accepted App host puts
  header and compact bar above its scrolling main region, with a desktop list
  beside content. Ordinary aside content renders once after the article on
  narrow screens. Paired presentations use distinct IDs and shared items.
- Evidence: Core rendering/browser contracts and
  `src/certification/2026-10-07-table-of-contents-evidence.json`. Source-mode
  appearance acceptance is not immutable-package, adapter or whole-profile
  certification; real-device/broader accessibility evidence remains open.
