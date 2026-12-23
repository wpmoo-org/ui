from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from build import ROOT

_SPEC = importlib.util.spec_from_file_location("record_api_freeze", ROOT / "scripts/record-api-freeze.py")
freeze = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(freeze)


class ApiFreezeTests(unittest.TestCase):
    def test_the_current_version_has_a_current_inventory(self):
        version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
        path = freeze.freeze_path(version)
        self.assertTrue(path.is_file(), "run scripts/record-api-freeze.py --write")
        self.assertEqual(
            freeze.current_inventory(), freeze.read_json(path), "run scripts/record-api-freeze.py --write"
        )

    def test_every_public_module_is_listed_with_its_real_exports(self):
        inventory = freeze.current_inventory()
        public = freeze.read_json(ROOT / "certification.json")["publicEntrypoints"]
        listed = [entry["export"] for entry in inventory["esmModules"]]
        self.assertEqual(listed, [entry for entry in public["esm"] if not entry.endswith(".min.js")])
        modules = {entry["module"]: entry for entry in inventory["esmModules"]}
        self.assertEqual(modules["card-carousel.js"]["defaultExport"], "CardCarousel")
        self.assertEqual(modules["card-carousel.js"]["namedExports"], ["initCardCarousels"])
        self.assertEqual(
            modules["card-carousel.js"]["lifecycle"],
            ["constructor", "getInstance", "getOrCreateInstance", "refresh", "dispose"],
        )
        self.assertEqual(modules["sheet.js"]["namedExports"], ["initSheets"])
        self.assertNotIn("defaultExport", modules["sheet.js"])
        for entry in modules.values():
            self.assertTrue((ROOT / entry["source"]).is_file(), entry["source"])

    def test_versions_are_ordered_with_candidates_before_their_release(self):
        ordered = ["0.9.0", "1.0.0-rc.3", "1.0.0-rc.10", "1.0.0", "1.1.0", "2.6.0", "2.10.0"]
        self.assertEqual(sorted(reversed(ordered), key=freeze.version_key), ordered)

    def test_notes_come_from_the_newest_earlier_inventory(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(freeze, "CERTIFICATION", Path(folder)):
            for version in ("1.0.0", "2.9.0", "2.10.0", "3.0.0"):
                freeze.freeze_path(version).write_text(json.dumps({"freezeVersion": version}), encoding="utf-8")
            self.assertEqual(freeze.notes_source("2.11.0")["freezeVersion"], "2.10.0")
            self.assertEqual(freeze.notes_source("2.10.0")["freezeVersion"], "2.10.0")

    def test_a_missing_inventory_fails_the_check_and_a_released_one_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as folder:
            inventory = {"freezeVersion": "9.9.9"}
            with mock.patch.object(freeze, "CERTIFICATION", Path(folder)), \
                    mock.patch.object(freeze, "ROOT", Path(folder)), \
                    mock.patch.object(freeze, "current_inventory", return_value=inventory):
                with mock.patch("sys.argv", ["record", "--check"]):
                    self.assertEqual(freeze.main(), 1)
                with mock.patch("sys.argv", ["record", "--write"]):
                    with mock.patch.object(freeze, "is_released", return_value=True):
                        self.assertEqual(freeze.main(), 1)
                        self.assertFalse(freeze.freeze_path("9.9.9").is_file())
                    with mock.patch.object(freeze, "is_released", return_value=False):
                        self.assertEqual(freeze.main(), 0)
                        self.assertEqual(freeze.read_json(freeze.freeze_path("9.9.9")), inventory)
                with mock.patch("sys.argv", ["record", "--check"]):
                    self.assertEqual(freeze.main(), 0)

    def test_an_entry_that_only_a_person_can_describe_is_not_invented(self):
        with self.assertRaisesRegex(SystemExit, "Describe these CSS entries.*new.css"):
            freeze.described("CSS", ["./moo.css", "./new.css"], [{"export": "./moo.css"}])


if __name__ == "__main__":
    unittest.main()
