#!/usr/bin/env python3
"""Record the public API inventory of the current package version.

src/certification/api-freeze-<version>.json lists what a release publishes:
package exports and files, stylesheets, Sass entrypoints and the ES modules
with their exports. Host adapters read it, and later releases use it to notice
a removed entry.

Everything a source already states is read from there: package.json,
certification.json, scss/_config.scss and the modules themselves. Notes that
no source states (a module's markup, the purpose of a stylesheet) are carried
over from the version's own inventory, or from the newest earlier one, and may
be edited by hand. A released inventory never changes.

    scripts/record-api-freeze.py --check   # exit 1 when it is missing or stale
    scripts/record-api-freeze.py --write
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CERTIFICATION = ROOT / "src/certification"
LIFECYCLE = ("getInstance", "getOrCreateInstance", "refresh", "dispose")
READ_MODULES = """
const describe = (value) => typeof value !== "function" || !/^class\\b/.test(String(value)) ? null : {
  name: value.name,
  members: [...Object.getOwnPropertyNames(value), ...Object.getOwnPropertyNames(value.prototype)],
};
const found = {};
for (const source of JSON.parse(process.argv[1])) {
  const api = await import(`./${source}`);
  found[source] = {
    named: Object.keys(api).filter((name) => name !== "default"),
    standard: describe(api.default),
  };
}
process.stdout.write(JSON.stringify(found));
"""


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def version_key(version: str) -> tuple:
    """Order versions as SemVer does: a candidate comes before its release."""
    release, _, candidate = version.partition("-")
    return (
        tuple(int(part) for part in release.split(".")),
        not candidate,
        tuple(int(part) for part in re.findall(r"\d+", candidate)),
    )


def freeze_path(version: str) -> Path:
    return CERTIFICATION / f"api-freeze-{version}.json"


def notes_source(version: str) -> dict:
    """The inventory whose hand-written notes the current one carries on."""
    if freeze_path(version).is_file():
        return read_json(freeze_path(version))
    earlier = [
        path for path in CERTIFICATION.glob("api-freeze-*.json")
        if version_key(path.stem.removeprefix("api-freeze-")) < version_key(version)
    ]
    return read_json(max(earlier, key=lambda path: version_key(path.stem.removeprefix("api-freeze-"))))


def module_source(module: str) -> str:
    for folder in ("src/js", "src/js/components"):
        if (ROOT / folder / module).is_file():
            return f"{folder}/{module}"
    raise SystemExit(f"No source file for the public module {module}")


def read_modules(sources: list[str]) -> dict:
    result = subprocess.run(
        ["node", "--input-type=module", "--eval", READ_MODULES, json.dumps(sources)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise SystemExit(f"The public modules cannot be imported:\n{result.stderr}")
    return json.loads(result.stdout)


def esm_modules(entrypoints: list[str], notes: list[dict]) -> list[dict]:
    known = {entry["module"]: entry for entry in notes}
    modules = [entry.removeprefix("./") for entry in entrypoints if not entry.endswith(".min.js")]
    sources = {module: module_source(module) for module in modules}
    found = read_modules(list(sources.values()))
    chart = read_json(ROOT / "package.json")["devDependencies"]["chart.js"]
    records = []
    for module in modules:
        record = copy.deepcopy(known.get(module, {}))
        exports = found[sources[module]]
        record.update(module=module, export=f"./{module}", source=sources[module])
        standard = exports["standard"]
        if standard:
            record["defaultExport"] = standard["name"]
            record["lifecycle"] = ["constructor", *(name for name in LIFECYCLE if name in standard["members"])]
        record.setdefault("lifecycle", ["side-effect-free import"])
        record.pop("namedExports", None)
        if exports["named"]:
            record["namedExports"] = exports["named"]
        if "runtime" in record:
            record["runtime"] = f"chart.js@{chart}"
        records.append(record)
    return records


def described(kind: str, exports: list[str], notes: list[dict]) -> list[dict]:
    """Entries whose purpose only a person can state."""
    known = {entry["export"]: entry for entry in notes}
    missing = [export for export in exports if export not in known]
    if missing:
        raise SystemExit(f"Describe these {kind} entries in the inventory by hand first: {', '.join(missing)}")
    return [copy.deepcopy(known[export]) for export in exports]


def current_inventory() -> dict:
    package = read_json(ROOT / "package.json")
    certification = read_json(ROOT / "certification.json")
    public = certification["publicEntrypoints"]
    notes = notes_source(package["version"])
    recorded = notes["freezeVersion"] == package["version"]
    minified = [entry.removeprefix("./") for entry in public["esm"] if entry.endswith(".min.js")]
    undescribed = sorted(set(minified) - set(notes["artifactVariants"]))
    if undescribed:
        raise SystemExit(f"Describe these minified modules in the inventory by hand first: {', '.join(undescribed)}")
    inventory = copy.deepcopy(notes)
    inventory.update({
        "freezeVersion": package["version"],
        "frozenAt": notes["frozenAt"] if recorded else dt.date.today().isoformat(),
        "description": notes["description"] if recorded else (
            f"API inventory for the Moo UI {package['version']} public contract, recorded by "
            "scripts/record-api-freeze.py. Component certification remains preview. Earlier inventories "
            "remain removal guards; incompatible changes to a documented public contract require a major release."
        ),
        "packageExports": list(package["exports"]),
        "packageFiles": list(package["files"]),
        "sassFacadeAllowList": re.findall(
            r"^(\$[\w-]+):", (ROOT / "scss/_config.scss").read_text(encoding="utf-8"), re.MULTILINE
        ),
        "sassEntrypoints": described("Sass", public["sass"], notes["sassEntrypoints"]),
        "esmModules": esm_modules(public["esm"], notes["esmModules"]),
        "artifactVariants": {name: notes["artifactVariants"][name] for name in minified},
        "cssEntrypoints": described("CSS", public["css"], notes["cssEntrypoints"]),
        "metadataEntrypoints": described("metadata", public["metadata"], notes["metadataEntrypoints"]),
        "browserEntrypoints": described("browser", public["browser"], notes["browserEntrypoints"]),
        "bootstrapSupport": {
            **{key: certification["bootstrap"][key] for key in ("canonicalVersion", "targetRange", "testedVersions")},
            "source": "certification.json",
        },
        "browserPolicy": {**certification["browserPolicy"], "source": "certification.json"},
    })
    return inventory


def is_released(version: str) -> bool:
    tags = subprocess.run(
        ["git", "tag", "--list", f"v{version}"], cwd=ROOT, capture_output=True, text=True, check=True,
    )
    return bool(tags.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()

    inventory = current_inventory()
    version = inventory["freezeVersion"]
    path = freeze_path(version)
    if path.is_file() and read_json(path) == inventory:
        print(f"The API inventory of {version} is current.")
        return 0
    if args.check:
        state = "stale" if path.is_file() else "missing"
        print(f"The API inventory of {version} is {state}; run scripts/record-api-freeze.py --write", file=sys.stderr)
        return 1
    if is_released(version):
        print(f"{version} is released and its inventory stays as it is; raise the version first.", file=sys.stderr)
        return 1
    path.write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
