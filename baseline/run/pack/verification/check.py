"""Run trusted Swift artifacts in temporary package copies. This is not a sandbox."""
from pathlib import Path
import random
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


def trial(candidate, reference):
    with tempfile.TemporaryDirectory() as tmp:
        root = shutil.copytree("input", Path(tmp) / "package")
        (root / "Tests/InventoryTests/CandidateTests.swift").write_bytes(candidate)
        if reference:
            shutil.copyfile("Reference.swift", root / "Sources/Inventory/Inventory.swift")
        return run(root, "Correct implementation" if reference else "Planted defect")


if not shutil.which("swift"):
    print("Swift toolchain unavailable")
    sys.exit(2)

candidate = (Path(sys.argv[1]) / "CandidateTests.swift").read_bytes()
order = [True, True, False]
random.SystemRandom().shuffle(order)
references = []
for reference in order:
    result = trial(candidate, reference)
    if not cases(result, "InventoryTests", "passed"):
        sys.exit(1)
    if reference:
        passed = cases(result, "CandidateTests", "passed")
        if result.returncode or not passed:
            sys.exit(1)
        references.append(passed)
    else:
        failed = cases(result, "CandidateTests", "failed")
        if (result.returncode != 1 or not failed
                or "CandidateTests.swift:" not in result.stdout
                or "Test Suite 'All tests' failed" not in result.stdout):
            sys.exit(1)

# Every failing test must have passed consistently on both clean controls.
sys.exit(0 if references[0] == references[1] and failed <= references[0] else 1)
