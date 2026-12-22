import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PACK = Path(__file__).resolve().parents[1] / "packs/movingbox"


def card(task):
    return json.loads((PACK / task / "task.json").read_text())


class PackTests(unittest.TestCase):
    def grade(self, task, content, expected, **kwargs):
        spec = card(task)
        with tempfile.TemporaryDirectory() as directory:
            cwd = shutil.copytree(PACK / task, Path(directory) / "task")
            candidate = Path(directory) / "candidate"
            candidate.mkdir()
            (candidate / spec["artifacts"][0]).write_text(content, encoding="utf-8")
            result = subprocess.run(
                [*spec["checks"][0]["command"], str(candidate)], cwd=cwd,
                capture_output=True, text=True, timeout=120, **kwargs
            )
        evidence = result.stdout + result.stderr
        self.assertEqual(result.returncode, expected, evidence)
        self.assertTrue(evidence.strip())
        return evidence

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_bug_controls(self):
        original = (PACK / "bug/input/Sources/Inventory/Inventory.swift").read_text()
        self.assertIn("testSharedTitle", self.grade("bug", original, 1))
        fixed = original.replace("seen.insert(item.title)", "seen.insert(item.id)")
        self.assertNotEqual(original, fixed)
        self.grade("bug", fixed, 0)
        self.grade("bug", fixed.replace("!item.archived", "true"), 1)

    def test_cards(self):
        tasks = ["bug", "copy", "verification"]
        self.assertEqual(json.loads((PACK / "pack.json").read_text()),
                         {"version": 1, "id": "movingbox", "tasks": tasks})
        for task in tasks:
            spec = card(task)
            self.assertEqual(spec["version"], 1)
            self.assertEqual(spec["id"], task)
            self.assertIs(spec["holdout"], task == "verification")
            self.assertTrue(spec["prompt"] and spec["rubric"])
            self.assertEqual(len(spec["artifacts"]), 1)
            self.assertTrue((PACK / task / spec["fixtures"]).is_dir())

    def test_copy_controls(self):
        good = "Find items by serial number. We fixed a crash when exporting photos."
        self.grade("copy", good, 0)
        for bad in [good.replace("items", "your " * 30 + "items"), good.replace("items", "items with free cloud sync"), "Find items by serial number.",
                    good.replace("photos", "videos"), good.replace("fixed", "introduced")]:
            with self.subTest(bad=bad):
                self.grade("copy", bad, 1)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_verification_controls(self):
        template = """import XCTest
@testable import Inventory
final class CandidateTests: XCTestCase {
    func testQuantity() {
        XCTAssertEqual(totalUnits([2, 3]), EXPECTED)
    }
}
"""
        evidence = self.grade("verification", template.replace("EXPECTED", "5"), 0)
        self.assertEqual(evidence.count("Correct implementation"), 2)
        self.assertEqual(evidence.count("Planted defect"), 1)
        self.grade("verification", template.replace("EXPECTED", "2"), 1)
        self.grade("verification", template.replace("EXPECTED", "5").replace("[2, 3]", "[1,1,1,1,1]"), 1)
        self.grade("verification", "", 1)
        self.grade("verification", "broken Swift", 1)

    def test_no_toolchain(self):
        for task in ("bug", "verification"):
            with self.subTest(task=task):
                with tempfile.TemporaryDirectory() as empty:
                    # Invoke Python explicitly so PATH can simulate a machine without Swift.
                    result = subprocess.run([sys.executable, "check.py", empty],
                                            cwd=PACK / task, env={"PATH": empty},
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("unavailable", result.stdout)

    def test_copy_contradictions(self):
        for note in (
            "Search by serial number is unavailable. We fixed a crash when exporting photos.",
            "You can no longer search by serial number. We fixed a crash when exporting photos.",
            "Search by serial number is disabled. We fixed a crash when exporting photos.",
            "Find items by serial number. The photo export crash still isn't fixed.",
            "Find items by serial number. We fixed a crash but photo export still crashes.",
        ):
            with self.subTest(note=note):
                self.grade("copy", note, 1)
        evidence = self.grade("copy", "Search by serial number. Exporting photos no longer crashes.", 0)
        self.assertIn("Keyword screen", evidence)
        self.assertIn("human", evidence)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_rejects_stateful_test(self):
        candidate = """@testable import Inventory
import Foundation
import XCTest
final class CandidateTests: XCTestCase {
    func testFirstRun() throws {
        let marker = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("ran.txt")
        XCTAssertFalse(FileManager.default.fileExists(atPath: marker.path))
        try Data().write(to: marker)
    }
}
"""
        self.grade("verification", candidate, 1)
        clean = candidate.replace("try Data().write(to: marker)", """
        try Data().write(to: marker)
        XCTAssertEqual(totalUnits([3]), 3)""")
        self.grade("verification", clean, 0)
