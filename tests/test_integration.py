import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class StarterPackIntegration(unittest.TestCase):
    def cli(self, *args):
        result = subprocess.run(
            [sys.executable, "-m", "bench_core", *map(str, args)],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_copy_adapter_and_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            self.assertFalse(work.is_relative_to(ROOT))
            pack = shutil.copytree(ROOT / "packs/movingbox", work / "starter")
            config = read(ROOT / "examples/model.json")
            config["tasks"] = {"copy": 2}
            experiment = work / "experiment.json"
            experiment.write_text(json.dumps(config))
            run = work / "run"
            self.cli("init", pack, experiment, run)
            brief = (pack / "copy/input/brief.txt").read_bytes()
            pack.rename(work / "moved")

            cases = [
                ("Find items by serial number. Exporting photos no longer crashes.",
                 "pass", 0, "human review"),
                ("Find items by serial number. Exporting photos still crashes.",
                 "fail", 1, "contradicts crash resolution"),
            ]
            for i, (note, *_) in enumerate(cases, 1):
                bundle = work / f"bundle-{i}"
                artifacts = bundle / "artifacts"
                artifacts.mkdir(parents=True)
                (artifacts / "release.txt").write_text(note)
                self.cli("run", "--trust", run, "A", "copy", i, "--", sys.executable,
                         ROOT / "examples/stub.py", artifacts)
                template = read(run / f"attempts/B/copy/{i}/result-template.json")
                template.update(status="complete", provenance=config["setups"]["B"])
                (bundle / "result.json").write_text(json.dumps(template))
                self.cli("import", "--trust", run, "B", "copy", i, bundle)

            self.cli("report", run, "--unblind")
            report = read(run / "report.json")
            self.assertEqual(report["pack"], "movingbox")
            self.assertEqual(len(report["attempts"]), 4)
            rows = {(r["setup"], r["attempt"]): r for r in report["attempts"]}
            for i, (note, status, code, message) in enumerate(cases, 1):
                self.assertEqual(rows["A", i]["checks"], rows["B", i]["checks"])
                for setup in ("A", "B"):
                    with self.subTest(setup=setup, attempt=i):
                        row = rows[setup, i]
                        slot = run / f"attempts/{setup}/copy/{i}"
                        self.assertEqual((slot / "input/brief.txt").read_bytes(), brief)
                        saved = run / row["evidence"]
                        self.assertEqual(saved, slot / "saved")
                        self.assertEqual((saved / "artifacts/release.txt").read_text(), note)
                        result = read(saved / "result.json")
                        self.assertEqual(result.keys(), read(slot / "result-template.json").keys())
                        request = json.dumps(read(slot / "request.json"), sort_keys=True)
                        self.assertEqual(result["request_hash"], hashlib.sha256(request.encode()).hexdigest())
                        self.assertEqual(result["status"], "complete")
                        self.assertEqual({k: row[k] for k in result}, result)
                        if setup == "A":
                            self.assertEqual(result["provenance"]["harness"]["name"], "offline-stub")
                        else:
                            self.assertEqual(result["provenance"], config["setups"]["B"])
                        self.assertEqual(row["checks"], read(saved / "checks.json")["checks"])
                        check, = row["checks"]
                        self.assertEqual(check["id"], "copy-keywords")
                        self.assertEqual(check["status"], status)
                        self.assertEqual(check["exit_code"], code)
                        self.assertIn(message, check["stdout"])
                        self.assertIs(row["passed"], code == 0)
            task = report["tasks"]["copy"]
            for setup in ("A", "B"):
                self.assertEqual(task["setups"][setup]["total"], 2)
                self.assertEqual(task["setups"][setup]["passed"], 1)
            self.assertEqual(task["comparison"]["decision"], "defer")
