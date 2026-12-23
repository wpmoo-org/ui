#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.style_comments import css_comments, is_license_comment, strip_scss_line_comments


APPROVED_TARBALL_FILES = {
    "LICENSE",
    "README.md",
    "THIRD_PARTY_NOTICES.md",
    "certification.json",
    "dist/assets/css/moo-ui.css",
    "dist/assets/css/moo-ui.min.css",
    "dist/assets/css/moo.css",
    "dist/assets/css/moo.min.css",
    "dist/js/combobox.js",
    "dist/js/sidebar.js",
    "dist/js/context-menu.js",
    "dist/js/datatable.js",
    "dist/js/slider.js",
    "dist/js/toc.js",
    "dist/js/overlay-scrollbar.js",
    "dist/js/table-of-contents.js",
    "dist/js/sheet.js",
    "dist/js/floating-panel.js",
    "dist/js/image-gallery.js",
    "dist/js/image-note.js",
    "dist/js/card-carousel.js",
    "dist/js/consent.js",
    "dist/js/password-requirements.js",
    "dist/js/moo-ui.js",
    "dist/js/moo-ui.min.js",
    "dist/js/chart.js",
    "dist/js/chart.min.js",
    "dist/js/datepicker.js",
    "dist/js/datepicker.min.js",
    "dist/js/state.js",
    "dist/release-manifest.json",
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
    "scss/components/_toc.scss",
    "scss/components/_tabs.scss",
    "scss/components/_textarea.scss",
    "scss/components/_toast.scss",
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
    "package.json",
}


def packed_file_paths(payload: Any) -> set[str]:
    if not isinstance(payload, list) or len(payload) != 1:
        raise ValueError("npm pack must return one package manifest")

    files = payload[0].get("files") if isinstance(payload[0], dict) else None
    if not isinstance(files, list):
        raise ValueError("npm pack manifest must contain a files list")

    paths = [entry.get("path") for entry in files if isinstance(entry, dict)]
    if len(paths) != len(files) or not all(isinstance(path, str) for path in paths):
        raise ValueError("npm pack manifest files must have string paths")
    if len(paths) != len(set(paths)):
        raise ValueError("npm pack manifest must not contain duplicate paths")

    return set(paths)


def validate_package_manifest(payload: Any) -> None:
    packed_files = packed_file_paths(payload)
    if packed_files == APPROVED_TARBALL_FILES:
        return

    missing = sorted(APPROVED_TARBALL_FILES - packed_files)
    unexpected = sorted(packed_files - APPROVED_TARBALL_FILES)
    details = []
    if missing:
        details.append(f"missing: {', '.join(missing)}")
    if unexpected:
        details.append(f"unexpected: {', '.join(unexpected)}")
    raise ValueError("npm pack contents do not match the package boundary; " + "; ".join(details))


def npm_env() -> dict[str, str]:
    env = os.environ.copy()
    cache = env.get("npm_config_cache")
    if not cache or not npm_cache_is_writable(Path(cache)):
        env["npm_config_cache"] = os.path.join(
            tempfile.gettempdir(),
            "wpmoo-npm-cache",
        )
    return env


def npm_cache_is_writable(cache: Path) -> bool:
    try:
        probe_dir = cache / "_cacache" / "tmp"
        probe_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=probe_dir):
            pass
    except OSError:
        return False
    return True


def load_manifest_payload() -> Any:
    stdin_payload = "" if sys.stdin.isatty() else sys.stdin.read()
    if stdin_payload.strip():
        return json.loads(stdin_payload)

    result = subprocess.run(
        ["npm", "pack", "--dry-run", "--json"],
        check=False,
        capture_output=True,
        text=True,
        env=npm_env(),
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "npm pack --dry-run --json failed")
    return json.loads(result.stdout)


def validate_release_tarball(path: Path) -> None:
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        if any(not member.isfile() or not member.name.startswith("package/") for member in members):
            raise ValueError("Release package must contain regular package files only")
        validate_package_manifest([{"files": [
            {"path": member.name.removeprefix("package/")} for member in members
        ]}])
        for member in members:
            if member.name.endswith((".scss", ".min.css")):
                source = archive.extractfile(member).read().decode("utf-8")
                if member.name.endswith(".scss"):
                    if strip_scss_line_comments(source) != source:
                        raise ValueError(f"Silent SCSS comment in {member.name}")
                elif any(not is_license_comment(token.value) for token in css_comments(source)):
                    raise ValueError(f"Non-license CSS comment in {member.name}")
        manifest = json.loads(archive.extractfile("package/dist/release-manifest.json").read())
        for entry in manifest["artifacts"]:
            content = archive.extractfile(f"package/{entry['path']}").read()
            if hashlib.sha256(content).hexdigest() != entry["sha256"]:
                raise ValueError(f"Release manifest hash mismatch: {entry['path']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path)
    args = parser.parse_args()
    try:
        if args.package:
            validate_release_tarball(args.package)
        else:
            validate_package_manifest(load_manifest_payload())
    except (OSError, KeyError, tarfile.TarError, ValueError) as error:
        print(f"Package manifest validation failed: {error}", file=sys.stderr)
        return 1

    print("Package manifest matches the approved package boundary.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
