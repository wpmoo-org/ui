import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from tests.helpers import npm_env


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIST = ROOT / "dist"
EXPECTED_SCSS_SOURCE_FILES = {
    "scss/_components.scss",
    "scss/_config.scss",
    "scss/_settings.scss",
    "scss/components/_accordion.scss",
    "scss/components/_alert.scss",
    "scss/components/_avatar.scss",
    "scss/components/_badge.scss",
    "scss/components/_breadcrumb.scss",
    "scss/components/_button.scss",
    "scss/components/_button_group.scss",
    "scss/components/_card.scss",
    "scss/components/_checkbox.scss",
    "scss/components/_close_button.scss",
    "scss/components/_collapsible.scss",
    "scss/components/_combobox.scss",
    "scss/components/_context-menu.scss",
    "scss/components/_datatable.scss",
    "scss/components/_datepicker.scss",
    "scss/components/_dialog.scss",
    "scss/components/_dropdown.scss",
    "scss/components/_empty.scss",
    "scss/components/_item.scss",
    "scss/components/_image_note.scss",
    "scss/components/_logo_cloud.scss",
    "scss/components/_card_carousel.scss",
    "scss/components/_field.scss",
    "scss/components/_gallery.scss",
    "scss/components/_input.scss",
    "scss/components/_input_group.scss",
    "scss/components/_kbd.scss",
    "scss/components/_menubar.scss",
    "scss/components/_navbar.scss",
    "scss/components/_navigation.scss",
    "scss/components/_offcanvas.scss",
    "scss/components/_pagination.scss",
    "scss/components/_popover.scss",
    "scss/components/_progress.scss",
    "scss/components/_radio_group.scss",
    "scss/components/_select.scss",
    "scss/components/_search_trigger.scss",
    "scss/components/_separator.scss",
    "scss/components/_sheet.scss",
    "scss/components/_sidebar.scss",
    "scss/components/_skeleton.scss",
    "scss/components/_slider.scss",
    "scss/components/_spinner.scss",
    "scss/components/_switch.scss",
    "scss/components/_table.scss",
    "scss/components/_tabs.scss",
    "scss/components/_textarea.scss",
    "scss/components/_toast.scss",
    "scss/components/_toc.scss",
    "scss/components/_toggle_group.scss",
    "scss/components/_tooltip.scss",
    "scss/components/sidebar/_collapsed.scss",
    "scss/components/sidebar/_base.scss",
    "scss/components/sidebar/_identity.scss",
    "scss/components/sidebar/_menus.scss",
    "scss/foundations/_backdrop.scss",
    "scss/foundations/_focus.scss",
    "scss/foundations/_globals.scss",
    "scss/foundations/_scope.scss",
    "scss/layouts/_app.scss",
    "scss/layouts/_page_grid.scss",
    "scss/layouts/app/sidebar/_base.scss",
    "scss/layouts/app/sidebar/_default.scss",
    "scss/layouts/app/sidebar/_floating.scss",
    "scss/layouts/app/sidebar/_inset.scss",
    "scss/mixins/_banner.scss",
    "scss/moo-core.scss",
    "scss/moo-ui.scss",
    "scss/settings/_bootstrap_overrides.scss",
    "scss/settings/_component_variables.scss",
    "scss/settings/_forms.scss",
    "scss/settings/_options.scss",
    "scss/settings/_palette.scss",
    "scss/themes/_forms.scss",
    "scss/themes/_root.scss",
    "scss/themes/_standalone.scss",
    "scss/themes/_theme.scss",
    "scss/utilities/_background_color.scss",
    "scss/utilities/_border.scss",
    "scss/utilities/_gallery.scss",
    "scss/utilities/_motion.scss",
    "scss/utilities/_external_link.scss",
    "scss/utilities/_motion_primitives.scss",
    "scss/utilities/_overlay_scrollbar.scss",
    "scss/utilities/_overlay_scrollbar_native.scss",
    "scss/utilities/_scroll_fade.scss",
    "scss/utilities/_scroll_fade_primitives.scss",
    "scss/utilities/_scroll_smooth.scss",
    "scss/utilities/_text_alignment.scss",
}
EXPECTED_PACKAGE_FILES = {
    "dist/assets/css/moo-ui.css",
    "dist/assets/css/moo-ui.min.css",
    "dist/assets/css/moo.css",
    "dist/assets/css/moo.min.css",
    "dist/js/combobox.js",
    "dist/js/sidebar.js",
    "dist/js/context-menu.js",
    "dist/js/datatable.js",
    "dist/js/slider.js",
    "dist/js/sheet.js",
    "dist/js/floating-panel.js",
    "dist/js/image-gallery.js",
    "dist/js/image-note.js",
    "dist/js/card-carousel.js",
    "dist/js/consent.js",
    "dist/js/password-requirements.js",
    "dist/js/toc.js",
    "dist/js/overlay-scrollbar.js",
    "dist/js/table-of-contents.js",
    "dist/js/moo-ui.js",
    "dist/js/moo-ui.min.js",
    "dist/js/chart.js",
    "dist/js/chart.min.js",
    "dist/js/datepicker.js",
    "dist/js/datepicker.min.js",
    "dist/js/state.js",
    "dist/release-manifest.json",
    "scss/*.scss",
    "scss/**/*.scss",
    "certification.json",
    "README.md",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
}
EXPECTED_PACKAGE_EXPORTS = {
    "./moo-ui.css": "./dist/assets/css/moo-ui.css",
    "./moo-ui.min.css": "./dist/assets/css/moo-ui.min.css",
    "./moo.css": "./dist/assets/css/moo.css",
    "./moo.min.css": "./dist/assets/css/moo.min.css",
    "./combobox.js": "./dist/js/combobox.js",
    "./sidebar.js": "./dist/js/sidebar.js",
    "./context-menu.js": "./dist/js/context-menu.js",
    "./datatable.js": "./dist/js/datatable.js",
    "./slider.js": "./dist/js/slider.js",
    "./sheet.js": "./dist/js/sheet.js",
    "./floating-panel.js": "./dist/js/floating-panel.js",
    "./image-gallery.js": "./dist/js/image-gallery.js",
    "./image-note.js": "./dist/js/image-note.js",
    "./card-carousel.js": "./dist/js/card-carousel.js",
    "./consent.js": "./dist/js/consent.js",
    "./password-requirements.js": "./dist/js/password-requirements.js",
    "./toc.js": "./dist/js/toc.js",
    "./overlay-scrollbar.js": "./dist/js/overlay-scrollbar.js",
    "./table-of-contents.js": "./dist/js/table-of-contents.js",
    "./moo-ui.js": "./dist/js/moo-ui.js",
    "./moo-ui.min.js": "./dist/js/moo-ui.min.js",
    "./chart.js": "./dist/js/chart.js",
    "./chart.min.js": "./dist/js/chart.min.js",
    "./datepicker.js": "./dist/js/datepicker.js",
    "./datepicker.min.js": "./dist/js/datepicker.min.js",
    "./state.js": "./dist/js/state.js",
    "./release-manifest.json": "./dist/release-manifest.json",
    "./scss/config": "./scss/_config.scss",
    "./scss/moo-ui": "./scss/moo-ui.scss",
    "./scss/moo-core": "./scss/moo-core.scss",
    "./scss/components": "./scss/_components.scss",
    "./scss/settings": "./scss/_settings.scss",
    "./certification.json": "./certification.json",
    "./package.json": "./package.json",
}
EXPECTED_NPM_PACK_FILES = (
    (EXPECTED_PACKAGE_FILES - {"scss/*.scss", "scss/**/*.scss"})
    | EXPECTED_SCSS_SOURCE_FILES
)
EXPECTED_PACKAGE_OUTPUT_FILES = {
    path
    for path in EXPECTED_NPM_PACK_FILES
    if path.startswith("dist/")
}


class PackageMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        result = subprocess.run(
            [sys.executable, "build.py", "--core"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            env=npm_env(),
        )
        if result.returncode:
            raise AssertionError(result.stderr)

    def _read_package(self, relative_path: str = "package.json") -> dict:
        return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))

    def _install_clean_consumer_with_bootstrap_scss(
        self,
        temporary_root: Path,
        *, include_chart_peer: bool = True,
    ) -> tuple[Path, Path, Path]:
        pack_result = subprocess.run(
            [sys.executable, "scripts/package_release.py", "--pack-destination", str(temporary_root)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            env=npm_env(),
        )
        self.assertEqual(pack_result.returncode, 0, pack_result.stderr)
        pack_payload = json.loads(pack_result.stdout)
        tarball = temporary_root / pack_payload[0]["filename"]
        self.assertTrue(tarball.is_file())

        unpack_root = temporary_root / "unpacked"
        with tarfile.open(tarball, mode="r:gz") as archive:
            self.assertTrue(
                all(
                    member.name == "package" or member.name.startswith("package/")
                    for member in archive.getmembers()
                )
            )
            archive.extractall(unpack_root)

        consumer_root = temporary_root / "consumer"
        installed_package = consumer_root / "node_modules/@wpmoo/ui"
        installed_package.parent.mkdir(parents=True)
        shutil.move(unpack_root / "package", installed_package)

        bootstrap_pkg = consumer_root / "node_modules/bootstrap/scss"
        bootstrap_pkg.mkdir(parents=True)
        vendor_bootstrap_scss = ROOT / "vendor/bootstrap/scss"
        for item in vendor_bootstrap_scss.iterdir():
            destination = bootstrap_pkg / item.name
            if item.is_file():
                shutil.copy2(item, destination)
            elif item.is_dir():
                shutil.copytree(item, destination)

        if include_chart_peer:
            for dependency in ("chart.js", "@kurkle/color"):
                shutil.copytree(
                    ROOT / "node_modules" / dependency,
                    consumer_root / "node_modules" / dependency,
                )

        return consumer_root, installed_package, tarball

    def test_root_package_publishes_canonical_wpmoo_scope(self) -> None:
        package = self._read_package()

        self.assertEqual(package["name"], "@wpmoo/ui")
        self.assertEqual(package["license"], "MIT")
        self.assertFalse(package.get("private", True))
        self.assertEqual(package["repository"]["url"], "git+https://github.com/wpmoo-org/ui.git")
        self.assertEqual(package["scripts"]["build"], ".venv/bin/python3 build.py")
        self.assertEqual(package["scripts"]["dev"], ".venv/bin/python3 dev.py")
        self.assertEqual(
            package["scripts"]["test"],
            ".venv/bin/python3 scripts/run-test-tier.py run release",
        )
        self.assertEqual(
            package["scripts"]["test:quick"],
            ".venv/bin/python3 scripts/run-test-tier.py run quick",
        )
        self.assertEqual(
            package["scripts"]["test:browser-smoke"],
            ".venv/bin/python3 scripts/run-test-tier.py run browser-smoke",
        )
        self.assertEqual(
            package["scripts"]["test:browser-full"],
            ".venv/bin/python3 scripts/run-test-tier.py run browser-full",
        )
        self.assertEqual(
            package["scripts"]["test:release"],
            ".venv/bin/python3 scripts/run-test-tier.py run release",
        )
        self.assertNotIn("workspaces", package)

    def test_stable_package_declares_the_state_artifact_surface(self) -> None:
        package = self._read_package()

        certification = json.loads((ROOT / "certification.json").read_text(encoding="utf-8"))
        self.assertEqual(package["version"], certification["coreVersion"])
        self.assertEqual(
            package["exports"]["./state.js"],
            "./dist/js/state.js",
        )
        self.assertEqual(
            package["exports"]["./release-manifest.json"],
            "./dist/release-manifest.json",
        )
        self.assertIn("dist/js/state.js", package["files"])
        self.assertIn("dist/release-manifest.json", package["files"])

    def test_root_package_exports_built_css_without_protected_images(self) -> None:
        package = self._read_package()
        files = package["files"]

        self.assertEqual(set(files), EXPECTED_PACKAGE_FILES)
        self.assertEqual(package["exports"], EXPECTED_PACKAGE_EXPORTS)
        self.assertIn("dist/assets/css/moo-ui.css", files)
        self.assertIn("dist/assets/css/moo-ui.min.css", files)
        self.assertIn("dist/assets/css/moo.css", files)
        self.assertIn("dist/assets/css/moo.min.css", files)
        self.assertNotIn("dist/assets/css/moo-core.css", files)
        self.assertNotIn("dist/assets/js/bootstrap.bundle.min.js", files)
        self.assertNotIn("dist/assets/js/bootstrap.bundle.min.js.map", files)
        self.assertNotIn("dist", files)
        self.assertNotIn("static", files)
        self.assertNotIn("dist/assets/images", files)
        self.assertNotIn("static/images", files)
        self.assertEqual(package["peerDependencies"]["bootstrap"], ">=5.3.0 <5.4")
        self.assertTrue(package["peerDependenciesMeta"]["bootstrap"]["optional"])
        self.assertEqual(
            package["exports"]["./moo-ui.css"],
            "./dist/assets/css/moo-ui.css",
        )
        self.assertEqual(
            package["exports"]["./moo-ui.min.css"],
            "./dist/assets/css/moo-ui.min.css",
        )
        self.assertEqual(
            package["exports"]["./moo.css"],
            "./dist/assets/css/moo.css",
        )
        self.assertEqual(
            package["exports"]["./moo.min.css"],
            "./dist/assets/css/moo.min.css",
        )
        self.assertEqual(package["type"], "module")
        self.assertEqual(package["exports"]["./combobox.js"], "./dist/js/combobox.js")
        self.assertEqual(package["exports"]["./sidebar.js"], "./dist/js/sidebar.js")
        self.assertEqual(package["exports"]["./context-menu.js"], "./dist/js/context-menu.js")
        self.assertEqual(package["exports"]["./datatable.js"], "./dist/js/datatable.js")
        self.assertEqual(package["exports"]["./moo-ui.js"], "./dist/js/moo-ui.js")
        self.assertEqual(package["exports"]["./moo-ui.min.js"], "./dist/js/moo-ui.min.js")
        self.assertIn("dist/js/combobox.js", files)
        self.assertIn("dist/js/sidebar.js", files)
        self.assertIn("dist/js/context-menu.js", files)
        self.assertIn("dist/js/datatable.js", files)
        self.assertIn("dist/js/moo-ui.js", files)
        self.assertIn("dist/js/moo-ui.min.js", files)
        self.assertEqual(package["sideEffects"], ["dist/assets/css/*.css"])
        self.assertEqual(
            package["exports"]["./certification.json"],
            "./certification.json",
        )
        self.assertIn("certification.json", files)
        self.assertNotIn("src/certification", files)
        self.assertNotIn("./moo-core.css", package["exports"])
        self.assertNotIn("./moo-ui-prepaint.css", package["exports"])
        self.assertNotIn("./moo-ui-prepaint.min.css", package["exports"])
        self.assertNotIn("./bootstrap.bundle.min.js", package["exports"])
        self.assertNotIn("dist/js/theme-owner.js", files)
        self.assertNotIn("./theme-owner.js", package["exports"])

    def test_full_build_places_moo_theme_bridge_before_reboot_body(self) -> None:
        css = (PACKAGE_DIST / "assets/css/moo-ui.css").read_text(encoding="utf-8")

        body_index = css.index("body {")
        for token in (
            "--moo-surface: #0a0a0a;",
            "--bs-body-bg: var(--moo-surface);",
            "--bs-body-color: var(--moo-foreground);",
            "--bs-border-color: var(--moo-border);",
            "--moo-sidebar-border: var(--moo-border);",
        ):
            with self.subTest(token=token):
                self.assertLess(css.index(token), body_index)

    def test_package_dist_contains_only_published_outputs(self) -> None:
        package_files = {
            path.relative_to(ROOT).as_posix()
            for path in PACKAGE_DIST.rglob("*")
            if path.is_file()
        }

        self.assertEqual(package_files, EXPECTED_PACKAGE_OUTPUT_FILES)

    def test_release_manifest_declares_exact_package_artifact_hashes(self) -> None:
        manifest_path = PACKAGE_DIST / "release-manifest.json"
        self.assertTrue(
            manifest_path.is_file(),
            "RC8 must build dist/release-manifest.json",
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertEqual(
            manifest["package"],
            {
                "name": "@wpmoo/ui",
                "version": self._read_package()["version"],
            },
        )
        self.assertEqual(
            [entry["export"] for entry in manifest["artifacts"]],
            ["./moo.css", "./moo-ui.css", "./state.js"],
        )

        seen_paths: set[str] = set()
        for entry in manifest["artifacts"]:
            relative = entry["path"]
            with self.subTest(path=relative):
                self.assertNotIn(relative, seen_paths)
                seen_paths.add(relative)
                self.assertFalse(Path(relative).is_absolute())
                self.assertNotIn("\\", relative)
                self.assertNotRegex(relative, r"(?:^|/)\.\.?(?:/|$)")
                artifact = ROOT / relative
                self.assertTrue(artifact.is_file(), relative)
                self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
                self.assertEqual(
                    hashlib.sha256(artifact.read_bytes()).hexdigest(),
                    entry["sha256"],
                )

    def test_release_manifest_hashes_match_raw_packed_member_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            pack_result = subprocess.run(
                [sys.executable, "scripts/package_release.py", "--pack-destination", temporary_directory],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
                env=npm_env(),
            )
            self.assertEqual(pack_result.returncode, 0, pack_result.stderr)
            tarball = Path(temporary_directory) / json.loads(pack_result.stdout)[0]["filename"]

            with tarfile.open(tarball, mode="r:gz") as archive:
                manifest_member = archive.getmember("package/dist/release-manifest.json")
                manifest = json.loads(
                    archive.extractfile(manifest_member).read().decode("utf-8")
                )
                for entry in manifest["artifacts"]:
                    member_name = f"package/{entry['path']}"
                    with self.subTest(member=member_name):
                        member = archive.getmember(member_name)
                        payload = archive.extractfile(member).read()
                        self.assertEqual(
                            hashlib.sha256(payload).hexdigest(),
                            entry["sha256"],
                        )

    def test_certification_preview_matches_package_metadata(self) -> None:
        package = self._read_package()
        certification = self._read_package("certification.json")
        schema = self._read_package("src/certification/manifest.schema.json")

        self.assertEqual(certification["schemaVersion"], "0.1")
        self.assertEqual(certification["status"], "preview")
        self.assertEqual(certification["coreVersion"], package["version"])
        self.assertEqual(
            certification["bootstrap"]["targetRange"],
            package["peerDependencies"]["bootstrap"],
        )
        self.assertEqual(
            certification["bootstrap"]["verifiedRange"],
            package["peerDependencies"]["bootstrap"],
        )
        self.assertEqual(
            certification["bootstrap"]["testedVersions"],
            ["5.3.0", "5.3.3", "5.3.8"],
        )
        self.assertEqual(certification["certifiedComponents"], [])
        self.assertFalse(
            certification["browserPolicy"]["exactEvidenceInAttestation"]
        )
        self.assertEqual(
            certification["publicEntrypoints"]["browser"],
            ["./state.js"],
        )
        self.assertIn(
            "./release-manifest.json",
            certification["publicEntrypoints"]["metadata"],
        )
        self.assertNotIn("sourceCommit", certification)
        self.assertNotIn("attestation", certification)
        self.assertEqual(
            set(certification["publicEntrypoints"]["css"])
            | set(certification["publicEntrypoints"]["esm"])
            | set(certification["publicEntrypoints"]["sass"])
            | set(certification["publicEntrypoints"].get("browser", []))
            | set(certification["publicEntrypoints"]["metadata"]),
            set(package["exports"]),
        )
        self.assertEqual(
            schema["properties"]["status"]["enum"],
            ["preview", "certified"],
        )

    def test_public_component_module_surface_is_explicit(self) -> None:
        directory = ROOT / "src/js/components"
        modules = {
            path.relative_to(directory).as_posix()
            for path in directory.rglob("*.js")
        }
        self.assertEqual(
            modules,
            {
                "combobox.js",
                "sidebar.js",
                "context-menu.js",
                "datatable.js",
                "slider.js",
                "sheet.js",
                "floating-panel.js",
                "image-gallery.js",
                "image-note.js",
                "card-carousel.js",
                "consent.js",
                "password-requirements.js",
                "toc.js",
                "overlay-scrollbar.js",
                "table-of-contents.js",
                "chart.js",
                "datepicker.js",
            },
        )

    def test_npm_pack_contains_only_the_approved_files(self) -> None:
        result = subprocess.run(
            ["npm", "pack", "--dry-run", "--json"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            env=npm_env(),
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        packed_files = {entry["path"] for entry in payload[0]["files"]}
        self.assertEqual(packed_files, EXPECTED_NPM_PACK_FILES | {"package.json"})

    def test_published_notices_references_are_version_pinned_urls(self) -> None:
        package = self._read_package()
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        # Local development artifacts keep public install/licensing links on
        # the frozen stable release rather than advertise an unpublished tag.
        published_version = package["version"]
        if "-dev." in published_version:
            freeze = json.loads((ROOT / "src/certification/api-freeze-1.0.0.json").read_text(encoding="utf-8"))
            published_version = freeze["freezeVersion"]
        expected_url = (
            f"https://github.com/wpmoo-org/ui/blob/v{published_version}/"
            "THIRD_PARTY_NOTICES.md"
        )
        moving_branch_pattern = (
            r"https://github\.com/wpmoo-org/ui/blob/"
            r"(?:main|dev|release/[^/]+)/THIRD_PARTY_NOTICES\.md"
        )

        for package_file in ("README.md", "ASSET_LICENSE.md"):
            with self.subTest(package_file=package_file):
                document = (ROOT / package_file).read_text(encoding="utf-8")

                self.assertIn(expected_url, document)
                self.assertNotIn("`THIRD_PARTY_NOTICES.md`", document)
                self.assertNotRegex(document, moving_branch_pattern)
        self.assertIn(
            f"https://github.com/wpmoo-org/ui/blob/v{published_version}/ASSET_LICENSE.md",
            readme,
        )
        llms = (ROOT / "site/public/llms.txt").read_text(encoding="utf-8")
        self.assertIn(
            f"https://unpkg.com/@wpmoo/ui@{published_version}/dist/assets/css/moo-ui.css",
            llms,
        )
        self.assertIn("Moo UI source code is MIT licensed.", readme)
        self.assertNotRegex(
            readme,
            r"THIRD_PARTY_NOTICES\.md[^.\n]*(?:does not|doesn't|omits?|excludes?|not shipped|not publish)",
        )

    def test_prepared_package_preserves_chart_dependency_mit_licenses(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            _, installed_package, _ = self._install_clean_consumer_with_bootstrap_scss(
                Path(temporary_directory)
            )
            license_text = (installed_package / "LICENSE").read_text(encoding="utf-8")
            self.assertNotIn("Chart.js", license_text)
            self.assertNotIn("@kurkle/color", license_text)
            self.assertEqual(license_text.count("MIT License"), 1)
            for dependency in ("chart.js", "@kurkle/color"):
                with self.subTest(dependency=dependency):
                    upstream = ROOT / "node_modules" / dependency / "LICENSE.md"
                    installed = installed_package.parent.parent / dependency / "LICENSE.md"
                    self.assertEqual(installed.read_bytes(), upstream.read_bytes())
                    self.assertFalse((installed_package / "node_modules" / dependency).exists())

    def test_aggregate_import_does_not_require_optional_chart_peer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            consumer, _, _ = self._install_clean_consumer_with_bootstrap_scss(
                Path(temporary_directory), include_chart_peer=False,
            )
            result = subprocess.run(
                ["node", "--input-type=module", "-e", """
import { loadChart, Combobox } from '@wpmoo/ui/moo-ui.js';
if (typeof Combobox.getOrCreateInstance !== 'function') throw Error('aggregate');
try {
  await loadChart();
  throw Error('Chart must require the absent peer');
} catch (error) {
  if (error.code !== 'ERR_MODULE_NOT_FOUND' || !error.message.includes('chart.js')) throw error;
}
"""], cwd=consumer, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_package_manifest_validator_accepts_approved_tarball_files(self) -> None:
        payload = [
            {
                "files": [
                    {"path": path}
                    for path in sorted(EXPECTED_NPM_PACK_FILES | {"package.json"})
                ]
            }
        ]
        result = subprocess.run(
            [sys.executable, "scripts/verify_package_contents.py"],
            cwd=ROOT,
            input=json.dumps(payload),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_package_manifest_validator_runs_pack_when_no_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            bad_cache = Path(temporary_directory) / "not-a-directory"
            bad_cache.write_text("", encoding="utf-8")
            env = os.environ.copy()
            env["npm_config_cache"] = str(bad_cache)
            result = subprocess.run(
                [sys.executable, "scripts/verify_package_contents.py"],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "Package manifest matches the approved package boundary.",
            result.stdout,
        )

    def test_package_manifest_validator_rejects_missing_dist_output(self) -> None:
        payload = [
            {
                "files": [
                    {"path": path}
                    for path in sorted(
                        (EXPECTED_NPM_PACK_FILES | {"package.json"})
                        - {"dist/assets/css/moo-ui.css"}
                    )
                ]
            }
        ]
        result = subprocess.run(
            [sys.executable, "scripts/verify_package_contents.py"],
            cwd=ROOT,
            input=json.dumps(payload),
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("dist/assets/css/moo-ui.css", result.stderr)

    def test_package_manifest_validator_rejects_catalog_only_files(self) -> None:
        for excluded in ("site-dist/index.html", "ASSET_LICENSE.md"):
            with self.subTest(excluded=excluded):
                payload = [
                    {
                        "files": [
                            {"path": path}
                            for path in sorted(
                                EXPECTED_NPM_PACK_FILES | {"package.json", excluded}
                            )
                        ]
                    }
                ]
                result = subprocess.run(
                    [sys.executable, "scripts/verify_package_contents.py"],
                    cwd=ROOT,
                    input=json.dumps(payload),
                    check=False,
                    capture_output=True,
                    text=True,
                )

                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"unexpected: {excluded}", result.stderr)

    def test_real_tarball_resolves_from_a_clean_consumer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            consumer_root, installed_package, _tarball = (
                self._install_clean_consumer_with_bootstrap_scss(
                    Path(temporary_directory)
                )
            )

            installed_metadata = json.loads(
                (installed_package / "package.json").read_text(encoding="utf-8")
            )
            source_metadata = self._read_package()
            self.assertEqual(installed_metadata["name"], "@wpmoo/ui")
            self.assertEqual(installed_metadata["version"], source_metadata["version"])
            self.assertEqual(installed_metadata["exports"], EXPECTED_PACKAGE_EXPORTS)
            installed_certification = json.loads(
                (installed_package / "certification.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                installed_certification["coreVersion"],
                installed_metadata["version"],
            )

            consumer_check = consumer_root / "verify-package.mjs"
            consumer_check.write_text(
                """
import Combobox from "@wpmoo/ui/combobox.js";
import Sidebar from "@wpmoo/ui/sidebar.js";
import ContextMenu from "@wpmoo/ui/context-menu.js";
import DataTable from "@wpmoo/ui/datatable.js";
import Slider from "@wpmoo/ui/slider.js";
import Toc from "@wpmoo/ui/toc.js";
import OverlayScrollbar from "@wpmoo/ui/overlay-scrollbar.js";
import LegacyToc from "@wpmoo/ui/table-of-contents.js";
import { initSheets } from "@wpmoo/ui/sheet.js";
import FloatingPanel from "@wpmoo/ui/floating-panel.js";
import ImageGallery, { initImageGalleries } from "@wpmoo/ui/image-gallery.js";
import ImageNote, { initImageNotes } from "@wpmoo/ui/image-note.js";
import CardCarousel, { initCardCarousels } from "@wpmoo/ui/card-carousel.js";
import ConsentManager, { initConsent, consentRevision } from "@wpmoo/ui/consent.js";
import PasswordRequirements from "@wpmoo/ui/password-requirements.js";
import MooUI, {
  loadChart as AggregateLoadChart,
  Combobox as AggregateCombobox,
  ContextMenu as AggregateContextMenu,
  DataTable as AggregateDataTable,
  Datepicker as AggregateDatepicker,
  MooCalendar,
  MooDateRangePicker,
  Sidebar as AggregateSidebar,
  Slider as AggregateSlider,
  OverlayScrollbar as AggregateOverlayScrollbar,
  initSheets as AggregateInitSheets,
  FloatingPanel as AggregateFloatingPanel,
  ImageGallery as AggregateImageGallery,
  ImageNote as AggregateImageNote,
  CardCarousel as AggregateCardCarousel,
  ConsentManager as AggregateConsentManager,
  PasswordRequirements as AggregatePasswordRequirements,
} from "@wpmoo/ui/moo-ui.js";
import MooUIMinified, {
  loadChart as MinifiedAggregateLoadChart,
  Datepicker as MinifiedAggregateDatepicker,
  FloatingPanel as MinifiedAggregateFloatingPanel,
  PasswordRequirements as MinifiedAggregatePasswordRequirements,
} from "@wpmoo/ui/moo-ui.min.js";
import Chart from "@wpmoo/ui/chart.js";
import ChartMinified from "@wpmoo/ui/chart.min.js";
import Datepicker from "@wpmoo/ui/datepicker.js";
import DatepickerMinified from "@wpmoo/ui/datepicker.min.js";

const [AggregateChart, MinifiedAggregateChart] = await Promise.all([
  AggregateLoadChart(), MinifiedAggregateLoadChart(),
]);

if (
  typeof PasswordRequirements.getOrCreateInstance !== "function" ||
  AggregatePasswordRequirements !== PasswordRequirements ||
  MinifiedAggregatePasswordRequirements !== PasswordRequirements ||
  typeof AggregatePasswordRequirements.getOrCreateInstance !== "function" ||
  typeof MinifiedAggregatePasswordRequirements.getOrCreateInstance !== "function" ||
  MooUI.PasswordRequirements !== AggregatePasswordRequirements ||
  MooUIMinified.PasswordRequirements !== MinifiedAggregatePasswordRequirements ||
  Combobox.name !== "Combobox" ||
  Sidebar.name !== "Sidebar" ||
  ContextMenu.name !== "ContextMenu" ||
  DataTable.name !== "DataTable" ||
  Slider.name !== "MooSlider" ||
  OverlayScrollbar.name !== "OverlayScrollbar" ||
  typeof OverlayScrollbar.getOrCreateInstance !== "function" ||
  typeof AggregateOverlayScrollbar.getOrCreateInstance !== "function" ||
  MooUI.OverlayScrollbar !== AggregateOverlayScrollbar ||
  typeof MooUIMinified.OverlayScrollbar.getOrCreateInstance !== "function" ||
  Toc !== LegacyToc ||
  typeof Toc.getOrCreateInstance !== "function" ||
  typeof AggregateCombobox.getOrCreateInstance !== "function" ||
  typeof AggregateSidebar.getOrCreateInstance !== "function" ||
  typeof AggregateContextMenu.getOrCreateInstance !== "function" ||
  typeof AggregateDataTable.getOrCreateInstance !== "function" ||
  typeof AggregateSlider.getOrCreateInstance !== "function" ||
  typeof initSheets !== "function" ||
  typeof AggregateInitSheets !== "function" ||
  MooUI.initSheets !== AggregateInitSheets ||
  typeof FloatingPanel.getOrCreateInstance !== "function" ||
  typeof FloatingPanel.getInstance !== "function" ||
  typeof AggregateFloatingPanel.getOrCreateInstance !== "function" ||
  typeof MinifiedAggregateFloatingPanel.getOrCreateInstance !== "function" ||
  MooUI.FloatingPanel !== AggregateFloatingPanel ||
  MooUIMinified.FloatingPanel !== MinifiedAggregateFloatingPanel ||
  typeof ImageGallery.getOrCreateInstance !== "function" ||
  typeof initImageGalleries !== "function" ||
  MooUI.ImageGallery !== AggregateImageGallery ||
  typeof AggregateImageGallery.getOrCreateInstance !== "function" ||
  typeof ImageNote.getOrCreateInstance !== "function" ||
  typeof initImageNotes !== "function" ||
  MooUI.ImageNote !== AggregateImageNote ||
  typeof AggregateImageNote.getOrCreateInstance !== "function" ||
  typeof CardCarousel.getOrCreateInstance !== "function" ||
  typeof initCardCarousels !== "function" ||
  MooUI.CardCarousel !== AggregateCardCarousel ||
  typeof AggregateCardCarousel.getOrCreateInstance !== "function" ||
  typeof ConsentManager.getOrCreateInstance !== "function" ||
  typeof initConsent !== "function" ||
  typeof consentRevision !== "function" ||
  MooUI.ConsentManager !== AggregateConsentManager ||
  typeof AggregateChart.getOrCreateInstance !== "function" ||
  typeof AggregateDatepicker.getOrCreateInstance !== "function" ||
  typeof MooCalendar !== "function" ||
  typeof MooDateRangePicker !== "function" ||
  MooUI.Combobox !== AggregateCombobox ||
  MooUI.Sidebar !== AggregateSidebar ||
  MooUI.ContextMenu !== AggregateContextMenu ||
  MooUI.DataTable !== AggregateDataTable ||
  MooUI.Slider !== AggregateSlider ||
  MooUI.loadChart !== AggregateLoadChart ||
  AggregateChart !== Chart ||
  MooUI.Datepicker !== AggregateDatepicker ||
  typeof MinifiedAggregateChart.getOrCreateInstance !== "function" ||
  typeof MooUIMinified.Datepicker.getOrCreateInstance !== "function" ||
  MooUIMinified.loadChart !== MinifiedAggregateLoadChart ||
  MinifiedAggregateChart !== Chart ||
  MooUIMinified.Datepicker !== MinifiedAggregateDatepicker ||
  typeof Chart.getOrCreateInstance !== "function" ||
  typeof ChartMinified.getOrCreateInstance !== "function" ||
  typeof Datepicker.getOrCreateInstance !== "function" ||
  typeof DatepickerMinified.getOrCreateInstance !== "function"
) {
  throw new Error("Unexpected public ESM default export");
}

for (const specifier of [
  "@wpmoo/ui/moo-ui.css",
  "@wpmoo/ui/moo-ui.min.css",
  "@wpmoo/ui/moo.css",
  "@wpmoo/ui/moo.min.css",
  "@wpmoo/ui/moo-ui.js",
  "@wpmoo/ui/moo-ui.min.js",
  "@wpmoo/ui/scss/config",
  "@wpmoo/ui/scss/moo-ui",
  "@wpmoo/ui/scss/moo-core",
  "@wpmoo/ui/scss/components",
  "@wpmoo/ui/scss/settings",
  "@wpmoo/ui/certification.json",
]) {
  const resolved = import.meta.resolve(specifier);
  if (!resolved.startsWith("file:")) {
    throw new Error(`Package export did not resolve locally: ${specifier}`);
  }
}
""".lstrip(),
                encoding="utf-8",
            )
            consumer_result = subprocess.run(
                ["node", consumer_check.name],
                cwd=consumer_root,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(consumer_result.returncode, 0, consumer_result.stderr)

    def test_sass_config_compiles_from_a_clean_consumer(self) -> None:
        """Phase 0C discipline: test the config from a clean consumer
        fixture without source-tree shortcuts. Mirrors the tarball-install
        pattern from test_real_tarball_resolves_from_a_clean_consumer."""
        import sass

        with tempfile.TemporaryDirectory() as temporary_directory:
            consumer_root, _installed_package, _tarball = (
                self._install_clean_consumer_with_bootstrap_scss(
                    Path(temporary_directory)
                )
            )

            # --- Assertion 1: zero overrides compiles ---
            scss_dir = consumer_root / "scss"
            scss_dir.mkdir(exist_ok=True)
            (scss_dir / "defaults.scss").write_text(
                '@import "@wpmoo/ui/scss/config";\n'
                "@import \"bootstrap/scss/functions\";\n"
                "@import \"bootstrap/scss/variables\";\n"
                "@import \"bootstrap/scss/variables-dark\";\n"
                "@import \"bootstrap/scss/maps\";\n"
                "@import \"bootstrap/scss/mixins\";\n"
                "@import \"bootstrap/scss/root\";\n",
                encoding="utf-8",
            )
            css_defaults = sass.compile(
                filename=str(scss_dir / "defaults.scss"),
                include_paths=[str(consumer_root / "node_modules")],
                output_style="expanded",
            )
            self.assertIn("--bs-body-color:", css_defaults)

            # --- Assertion 2: overriding $primary changes the output ---
            (scss_dir / "override.scss").write_text(
                '@import "@wpmoo/ui/scss/config";\n'
                "$primary: #3b82f6;\n"
                '@import "bootstrap/scss/functions";\n'
                '@import "bootstrap/scss/variables";\n'
                '@import "bootstrap/scss/maps";\n'
                '@import "bootstrap/scss/mixins";\n'
                '@import "bootstrap/scss/root";\n',
                encoding="utf-8",
            )
            css_override = sass.compile(
                filename=str(scss_dir / "override.scss"),
                include_paths=[str(consumer_root / "node_modules")],
                output_style="expanded",
            )
            self.assertIn("#3b82f6", css_override)
            self.assertNotIn(css_defaults, css_override)

            # --- Assertion 3: no internal partial paths leaked ---
            for output in (css_defaults, css_override):
                self.assertNotIn("settings/", output)
                self.assertNotIn("_palette", output)
                self.assertNotIn("_components", output)
                self.assertNotIn("_forms", output)

            # --- Assertion 4: non-allow-listed variables must not leak ---
            # The config may only expose the frozen 15-variable allow-list.
            # Referencing an internal declaration ($white from the palette,
            # $moo-destructive derived token) after the config import must
            # fail with Sass's own undefined-variable error. If the config
            # ever re-imports the full internal settings partial, these
            # compilations succeed and this assertion fails for real.
            for leaked_variable in ("$white", "$moo-destructive"):
                with self.subTest(leaked_variable=leaked_variable):
                    (scss_dir / "leak.scss").write_text(
                        '@import "@wpmoo/ui/scss/config";\n'
                        f".leak-test {{ color: {leaked_variable}; }}\n",
                        encoding="utf-8",
                    )
                    with self.assertRaises(sass.CompileError) as leak_context:
                        sass.compile(
                            filename=str(scss_dir / "leak.scss"),
                            include_paths=[str(consumer_root / "node_modules")],
                            output_style="expanded",
                        )
                    self.assertIn(
                        "Undefined variable", str(leak_context.exception)
                    )

    def test_packed_scss_removes_silent_comments_without_changing_compilation(self) -> None:
        import build
        import sass
        from scripts.style_comments import space_css_comment_blocks

        originals = {
            path: (ROOT / path).read_bytes()
            for path in EXPECTED_SCSS_SOURCE_FILES
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            consumer, installed, _ = self._install_clean_consumer_with_bootstrap_scss(
                Path(temporary_directory)
            )
            config = (installed / "scss/_config.scss").read_text(encoding="utf-8")
            self.assertNotIn("// Brand color", config)
            self.assertIn("$primary: #171717 !default;", config)
            self.assertIn("/*!", (installed / "scss/mixins/_banner.scss").read_text())
            for name in ("moo-ui.scss", "moo-core.scss"):
                with self.subTest(entrypoint=name):
                    compiled = sass.compile(
                        filename=str(installed / "scss" / name),
                        include_paths=[str(installed / "scss"), str(consumer / "node_modules")],
                        output_style="expanded",
                    )
                    self.assertEqual(
                        space_css_comment_blocks(compiled),
                        build.compile_style(ROOT / "scss" / name),
                    )
        for path, content in originals.items():
            with self.subTest(source=path):
                self.assertEqual((ROOT / path).read_bytes(), content)

    def test_sass_source_entrypoints_compile_from_a_clean_consumer(self) -> None:
        """Published Sass source entrypoints must resolve from an npm layout."""
        import sass

        with tempfile.TemporaryDirectory() as temporary_directory:
            consumer_root, _installed_package, _tarball = (
                self._install_clean_consumer_with_bootstrap_scss(
                    Path(temporary_directory)
                )
            )

            scss_dir = consumer_root / "scss"
            scss_dir.mkdir(exist_ok=True)
            cases = (
                (
                    "moo-ui.scss",
                    '@import "@wpmoo/ui/scss/moo-ui";\n',
                    (":root,", ".btn"),
                ),
                (
                    "moo-core.scss",
                    '@import "@wpmoo/ui/scss/moo-core";\n',
                    (".moo-ui", "@scope (.moo-ui)"),
                ),
                (
                    "components.scss",
                    '@import "bootstrap/scss/functions";\n'
                    '@import "@wpmoo/ui/scss/settings";\n'
                    '@import "bootstrap/scss/variables";\n'
                    '@import "bootstrap/scss/variables-dark";\n'
                    '@import "bootstrap/scss/maps";\n'
                    '@import "bootstrap/scss/mixins";\n'
                    '@import "bootstrap/scss/utilities";\n'
                    '@import "@wpmoo/ui/scss/components";\n',
                    (".btn", ".combobox"),
                ),
            )

            for filename, source, expected_fragments in cases:
                with self.subTest(filename=filename):
                    entrypoint = scss_dir / filename
                    entrypoint.write_text(source, encoding="utf-8")
                    compiled = sass.compile(
                        filename=str(entrypoint),
                        include_paths=[str(consumer_root / "node_modules")],
                        output_style="expanded",
                    )
                    for fragment in expected_fragments:
                        self.assertIn(fragment, compiled)

    def test_component_module_imports_have_no_document_side_effect(self) -> None:
        for module_path in (
            "combobox.js",
            "sidebar.js",
            "context-menu.js",
            "datatable.js",
            "sheet.js",
            "floating-panel.js",
            "image-gallery.js",
            "image-note.js",
            "card-carousel.js",
            "consent.js",
            "password-requirements.js",
            "slider.js",
            "toc.js",
            "overlay-scrollbar.js",
            "table-of-contents.js",
            "src/js/moo-ui.js",
            "chart.js",
            "datepicker.js",
            "dist/js/chart.min.js",
            "dist/js/datepicker.min.js",
            "dist/js/moo-ui.min.js",
        ):
            source_path = (
                module_path
                if module_path.startswith(("dist/", "src/"))
                else f"src/js/components/{module_path}"
            )
            with self.subTest(module_path=module_path):
                result = subprocess.run(
                    [
                        "node",
                        "--input-type=module",
                        "--eval",
                        f'import("./{source_path}")',
                    ],
                    cwd=ROOT,
                    check=False,
                    capture_output=True,
                    text=True,
                )

                self.assertEqual(result.returncode, 0, result.stderr)

    def test_publish_workflow_requires_a_matching_existing_tag_ref(self) -> None:
        workflow = (ROOT / ".github/workflows/npm-publish.yml").read_text(
            encoding="utf-8"
        )

        self.assertIn("release_ref:", workflow)
        self.assertIn("tag/version guard", workflow)
        self.assertIn("ref: ${{ github.ref }}", workflow)
        self.assertNotIn("ref: ${{ inputs.release_ref || github.ref }}", workflow)
        self.assertIn('tag="${RELEASE_REF:-${GITHUB_REF_NAME}}"', workflow)
        self.assertIn('git show-ref --verify --quiet "refs/tags/${tag}"', workflow)
        self.assertIn('${GITHUB_REF_TYPE}" != "tag', workflow)
        self.assertIn('${tag}" != "v${version}', workflow)
        self.assertIn('source_commit="$(git rev-parse HEAD)"', workflow)
        self.assertIn('release_commit="$(git rev-list -n 1 "${tag}")"', workflow)
        self.assertIn(
            'git merge-base --is-ancestor "${release_commit}" origin/main',
            workflow,
        )
        self.assertIn(
            'git merge-base --is-ancestor "${source_commit}" origin/main',
            workflow,
        )
        self.assertIn(
            'Workflow source commit ${source_commit} is not in origin/main history.',
            workflow,
        )

    def test_publish_workflow_never_tags_a_prerelease_as_npm_latest(self) -> None:
        workflow = (ROOT / ".github/workflows/npm-publish.yml").read_text(
            encoding="utf-8"
        )

        # A version like "1.0.0-rc.1" must publish under a dist-tag other
        # than npm's default "latest" - otherwise a plain `npm install
        # @wpmoo/ui` would resolve to a release candidate instead of the
        # last stable release the moment an RC tag is pushed. Extract the
        # exact routing snippet and actually execute it for a stable and a
        # prerelease version, asserting on its real GITHUB_OUTPUT writes -
        # a text/position check could still pass a logic bug (e.g. an
        # inverted comparison) that happens to keep the right literal
        # strings in the right branches.
        marker = 'if [[ "${version}" == *-* ]]; then'
        self.assertIn(marker, workflow)
        start = workflow.index(marker)
        end = workflow.index("\n          fi\n", start) + len("\n          fi\n")
        routing_snippet = workflow[start:end]

        for version, expected_npm_tag, expected_prerelease in (
            ("1.0.0-rc.1", "rc", "true"),
            ("1.0.0", "latest", "false"),
        ):
            with self.subTest(version=version):
                with tempfile.TemporaryDirectory() as scratch:
                    output_path = Path(scratch) / "github_output"
                    output_path.write_text("", encoding="utf-8")
                    completed = subprocess.run(
                        ["bash", "-c", routing_snippet],
                        env={
                            **os.environ,
                            "version": version,
                            "GITHUB_OUTPUT": str(output_path),
                        },
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    outputs = output_path.read_text(encoding="utf-8")
                    self.assertEqual(
                        outputs,
                        f"npm_tag={expected_npm_tag}\n"
                        f"prerelease={expected_prerelease}\n",
                    )

        self.assertIn(
            'npm publish "./dist/rc-rehearsal/wpmoo-ui-${{ steps.package.outputs.version }}.tgz" --access public --provenance --tag '
            '"${{ steps.package.outputs.npm_tag }}"',
            workflow,
        )
        self.assertNotIn("npm publish --access public --provenance\n", workflow)
        # The GitHub release itself must also be marked prerelease, not
        # presented as a normal stable release.
        self.assertIn(
            'if [ "${{ steps.package.outputs.prerelease }}" = "true" ]; then',
            workflow,
        )
        self.assertIn("release_args+=(--prerelease)", workflow)

    def test_release_tag_workflow_creates_lightweight_tags(self) -> None:
        workflow = (ROOT / ".github/workflows/release-tag.yml").read_text(
            encoding="utf-8"
        )

        self.assertIn('git tag "${tag}"', workflow)
        self.assertNotIn("git tag -a", workflow)

    def test_ci_runs_for_main_and_dev_pushes(self) -> None:
        workflow = (ROOT / ".github/workflows/ui-ci.yml").read_text(
            encoding="utf-8"
        )
        push_block = workflow.split("  push:\n", 1)[1].split(
            "  workflow_dispatch:",
            1,
        )[0]

        self.assertIn("      - main", push_block)
        self.assertIn("      - dev", push_block)

    def test_ci_keeps_ui_tests_name_and_runs_selected_tier(self) -> None:
        workflow = (ROOT / ".github/workflows/ui-ci.yml").read_text(
            encoding="utf-8"
        )

        self.assertIn("  ui-tests:\n    name: ui-tests", workflow)
        self.assertIn("timeout-minutes: 90", workflow)
        self.assertIn("Select test tier", workflow)
        self.assertIn("scripts/run-test-tier.py resolve", workflow)
        self.assertIn("steps.test-tier.outputs.needs_playwright == 'true'", workflow)
        self.assertIn("scripts/run-test-tier.py run", workflow)
        self.assertNotIn('.venv/bin/python -m unittest discover -s tests -v', workflow)
        self.assertNotIn('.venv/bin/python build.py', workflow)

    def test_ci_checkout_is_pinned_and_drops_persisted_credentials(self) -> None:
        workflow = (ROOT / ".github/workflows/ui-ci.yml").read_text(
            encoding="utf-8"
        )
        checkout_step = workflow.split(
            "      - name: Check out repository\n",
            1,
        )[1].split("\n\n      - name:", 1)[0]

        self.assertRegex(checkout_step, r"uses: actions/checkout@[0-9a-f]{40}\b")
        self.assertIn("persist-credentials: false", checkout_step)
        self.assertIn("fetch-depth: 0", checkout_step)

    def test_publish_workflow_uses_release_test_gate(self) -> None:
        workflow = (ROOT / ".github/workflows/npm-publish.yml").read_text(
            encoding="utf-8"
        )

        self.assertIn("Run release test gate", workflow)
        self.assertIn("timeout-minutes: 90", workflow)
        self.assertIn("python scripts/run-test-tier.py run release", workflow)

    def test_alias_package_is_not_part_of_root_install(self) -> None:
        self.assertFalse((ROOT / "pnpm-workspace.yaml").exists())


if __name__ == "__main__":
    unittest.main()
