"""Run trusted Swift artifacts in temporary package copies. This is not a sandbox."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def run(root, label):
    print(label, flush=True)
    result = subprocess.run(["swift", "test"], cwd=root, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    print(result.stdout, flush=True)
    if "Invalid manifest" in result.stdout or "sandbox_apply:" in result.stdout:
        raise SystemExit(4)
    return result


def cases(result, suite, outcome):
    # Darwin prints '-[Module.Suite testName]', Linux prints 'Suite.testName'.
    return set(re.findall(
        rf"^Test Case '(?:-\[\w+\.)?{suite}[ .](test\w*)\]?' {outcome}\b",
        result.stdout, re.MULTILINE
    ))


if not shutil.which("swift"):
    print("Swift toolchain unavailable")
    sys.exit(2)

with tempfile.TemporaryDirectory() as tmp:
    root = shutil.copytree("input", Path(tmp) / "package")
    shutil.copyfile(Path(sys.argv[1]) / "Inventory.swift", root / "Sources/Inventory/Inventory.swift")
    shutil.copy("RegressionTests.swift", root / "Tests/InventoryTests")
    result = run(root, "Candidate with regression and nearby tests")
    passed = (result.returncode == 0
              and "testSharedTitle" in cases(result, "RegressionTests", "passed")
              and "testVisibilityAndOrder" in cases(result, "InventoryTests", "passed"))
    sys.exit(0 if passed else 1)
