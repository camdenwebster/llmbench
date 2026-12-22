import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def write(path, data):
    path.write_text(json.dumps(data))


def read(path):
    return json.loads(path.read_text())


class Contract(unittest.TestCase):
    def cli(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-m", "bench_core", *map(str, args)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2 if fail else 0, result.stderr)
        return result.stdout

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pack = self.root / "elsewhere"
        self.run_dir = self.root / "run"
        self.config = self.root / "config.json"
        self.art = self.root / "art"
        self.art.mkdir()
        (self.art / "answer").write_text("<script>answer</script>")
        task = self.pack / "other"
        (task / "input").mkdir(parents=True)
        (task / "input" / "seed").write_text("<b>visible seed</b>")
        write(self.pack / "pack.json", dict(version=1, id="external", tasks=["other"]))
        write(task / "task.json", dict(version=1, id="other", prompt="prompt", fixtures="input",
              capabilities=["text"], artifacts=["answer"], rubric=["good?"], holdout=True,
              checks=[dict(id="test", command=[sys.executable, "check.py"])]))
        (task / "check.py").write_text("import sys, pathlib\nprint('checked')\n"
            "assert (pathlib.Path(sys.argv[1])/'answer').is_file()\nsys.exit(2)")
        self.data = read(Path("examples/model.json"))
        self.data["tasks"] = {"other": 1}
        write(self.config, self.data)
        self.slot = self.run_dir / "attempts/A/other/1"

    def init(self):
        write(self.config, self.data)
        self.cli("init", self.pack, self.config, self.run_dir)

    def test_modes(self):
        for name in ("model", "harness"):
            data = read(Path(f"examples/{name}.json"))
            data["tasks"] = {"other": 1}
            write(self.config, data)
            self.cli("dry-run", self.pack, self.config)
            data["setups"]["B"]["harness"]["revision"] = "new"
            data["setups"]["B"]["model"]["resolved"] = "different"
            write(self.config, data)
            self.cli("dry-run", self.pack, self.config, fail=True)
            data["mode"] = "combined"
            write(self.config, data)
            self.assertIn("combined", self.cli("dry-run", self.pack, self.config))

    def test_external_pack_and_both_paths(self):
        self.init()
        shutil.rmtree(self.pack)
        self.cli("run", "--trust", self.run_dir, "A", "other", 1, "--", sys.executable,
                 "examples/stub.py", self.art)
        bundle = self.root / "bundle"
        bundle.mkdir()
        template = read(self.run_dir / "attempts/B/other/1/result-template.json")
        write(bundle / "result.json", dict(template, status="complete"))
        shutil.copytree(self.art, bundle / "artifacts")
        self.cli("import", "--trust", self.run_dir, "B", "other", 1, bundle)
        self.cli("blind", self.run_dir)
        page = (self.run_dir / "blind/index.html").read_text()
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("attempts/", page)
        self.assertIn("&lt;b&gt;visible seed&lt;/b&gt;", page)
        self.cli("rate", self.run_dir, self.run_dir / "blind/ratings.json", fail=True)
        self.rate("blind")
        self.cli("report", self.run_dir)
        self.cli("blind", self.run_dir, "--sample", 1)
        self.cli("report", self.run_dir, fail=True)
        self.rate("rerate")
        report = self.report()
        self.assertEqual(report["version"], 1)
        self.assertEqual(report["consistency"]["agreed"], 1)
        for row in report["attempts"]:
            self.assertEqual(row["checks"][0]["status"], "unsupported")
            self.assertIsNone(row["cost"])
            self.assertFalse(row["passed"])

    def rate(self, name):
        path = self.run_dir / name / "ratings.json"
        data = read(path)
        for row in data["ratings"]:
            row.update(ship=False, reason="edit", recognized=True, recognition_reason="style",
                       repair_minutes=12)
        write(path, data)
        self.cli("rate", self.run_dir, path)

    def report(self):
        self.cli("report", self.run_dir, "--unblind")
        return read(self.run_dir / "report.json")

    def test_missing_and_tampering(self):
        self.init()
        self.assertEqual(self.report()["attempts"][0]["status"], "missing")
        (self.run_dir / "pack/other/check.py").write_text("exit(0)")
        self.cli("capture", "--trust", self.run_dir, "A", "other", 1, self.art, fail=True)

    def test_unsafe_and_replay(self):
        self.init()
        (self.art / "answer").unlink()
        (self.art / "answer").symlink_to(self.config)
        self.cli("capture", "--trust", self.run_dir, "A", "other", 1, self.art, fail=True)
        (self.art / "answer").unlink()
        (self.art / "answer").write_text("answer")
        self.cli("capture", "--trust", self.run_dir, "A", "other", 1, self.art)
        self.cli("capture", "--trust", self.run_dir, "A", "other", 1, self.art, fail=True)
        self.cli("import", "--trust", self.run_dir, "B", "other", 1, self.slot, fail=True)
        self.cli("capture", "--trust", self.run_dir, "..", "other", 1, self.art, fail=True)

    def submit_comparison(self, disclose=False):
        self.data["tasks"]["other"] = 3
        (self.pack / "other/check.py").write_text("print('ok')")
        self.init()
        for setup in ("A", "B"):
            for i in range(1, 4):
                (self.art / "answer").write_text("before" if setup == "A" else "after")
                metadata = self.root / "observed.json"
                write(metadata, {"provenance": self.data["setups"][setup]})
                self.cli("capture", "--trust", self.run_dir, setup, "other", i, self.art,
                         "--metadata", metadata)
        self.cli("blind", self.run_dir)
        if disclose:
            self.report()
        path = self.run_dir / "blind/ratings.json"
        values = read(path)
        page = (self.run_dir / "blind/index.html").read_text()
        for item in values["ratings"]:
            article = page.split(item["id"])[1].split("</article>")[0]
            item.update(ship=False, reason="fix", recognized=False,
                        repair_minutes=15 if "before" in article else 5)
        write(path, values)
        self.cli("rate", self.run_dir, path)

    def test_comparison(self):
        self.submit_comparison()
        task = self.report()["tasks"]["other"]
        self.assertEqual(task["comparison"]["decision"], "switch to second")
        self.assertEqual(task["setups"]["B"]["passed"], 3)
        plan = read(self.run_dir / "plan.json")
        plan["config"]["setups"] = dict(reversed(plan["config"]["setups"].items()))
        write(self.run_dir / "plan.json", plan)
        self.cli("report", self.run_dir, fail=True)

    def test_adapter_failure_and_wrong_identity(self):
        self.init()
        self.cli("run", "--trust", self.run_dir, "A", "other", 1, "--", sys.executable, "-c", "exit(7)")
        metadata = self.root / "metadata.json"
        write(metadata, {"provenance": self.data["setups"]["A"]})
        self.cli("capture", "--trust", self.run_dir, "B", "other", 1, self.art, "--metadata", metadata)
        report = self.report()
        self.assertEqual(report["attempts"][0]["status"], "error")
        self.assertIn("provenance differs from plan", report["attempts"][1]["issues"])
        self.assertFalse(report["tasks"]["other"]["comparison"]["comparable"])

    def test_unknown_and_nonmatching_bundle(self):
        self.data["setups"]["A"]["model"]["resolved"] = None
        write(self.config, self.data)
        self.cli("dry-run", self.pack, self.config, fail=True)
        self.data["mode"] = "baseline"
        del self.data["setups"]["B"]
        self.init()
        bundle = self.root / "bundle"
        bundle.mkdir()
        template = read(self.slot / "result-template.json")
        write(bundle / "result.json", dict(template, status="complete", request_hash="stale"))
        shutil.copytree(self.art, bundle / "artifacts")
        self.cli("import", "--trust", self.run_dir, "A", "other", 1, bundle, fail=True)
        write(bundle / "result.json", dict(template, status="incomplete", reason="ran out of time"))
        self.cli("import", "--trust", self.run_dir, "A", "other", 1, bundle)
        row = self.report()["attempts"][0]
        self.assertEqual(row["checks"][0]["status"], "skipped")
        self.assertIn("model.resolved", row["issues"])

    def test_explicit_trust_and_early_report(self):
        self.data["settings"]["budget"] = {"responses": 1}
        self.init()
        for action, tail in [("run", ["--", sys.executable, "examples/stub.py", self.art]),
                             ("capture", [self.art]), ("import", [self.art])]:
            self.cli(action, self.run_dir, "A", "other", 1, *tail, fail=True)
            self.assertFalse((self.slot / "saved").exists())
        self.cli("report", self.run_dir, fail=True)
        self.assertFalse((self.run_dir / "report.json").exists())
        self.assertFalse((self.run_dir / "report.md").exists())
        self.assertEqual(self.report()["config"]["settings"]["budget"], {"responses": 1})

    def test_no_observed_identity(self):
        self.init()
        self.cli("capture", "--trust", self.run_dir, "A", "other", 1, self.art)
        report = self.report()
        row = report["attempts"][0]
        self.assertIsNone(row["provenance"]["model"]["resolved"])
        self.assertIn("model.resolved", row["issues"])
        self.assertIn("model.resolved", report["tasks"]["other"]["comparison"]["reasons"])

    def test_disclosed_first_round(self):
        self.submit_comparison(disclose=True)
        self.cli("blind", self.run_dir, "--sample", 1)
        self.rate("rerate")
        self.cli("report", self.run_dir)
        report = read(self.run_dir / "report.json")
        task = report["tasks"]["other"]
        self.assertEqual(task["comparison"]["decision"], "defer")
        self.assertIsNone(task["setups"]["A"]["repair"])
        self.assertEqual(task["setups"]["B"]["passed"], 3)
        self.assertIsNone(report["attempts"][0]["blind"])
        self.assertEqual(report["attempts"][0]["unblinded"]["blind"]["repair_minutes"], 15)
        self.assertEqual(report["consistency"]["sample"], 0)
        self.assertEqual(list(report["disclosures"]), ["blind"])
        self.assertIn(report["disclosures"]["blind"], (self.run_dir / "report.md").read_text())

    def test_disclosed_second_round_only(self):
        self.submit_comparison()
        self.cli("blind", self.run_dir, "--sample", 1)
        first = self.report()["disclosures"]
        self.assertEqual(list(first), ["rerate"])
        self.assertEqual(first, self.report()["disclosures"])
        self.rate("rerate")
        self.cli("report", self.run_dir)
        report = read(self.run_dir / "report.json")
        self.assertEqual(report["disclosures"], first)
        self.assertEqual(report["consistency"]["sample"], 0)
        self.assertEqual(report["consistency"]["changes"], [])
        self.assertEqual(report["tasks"]["other"]["comparison"]["decision"], "switch to second")
        self.assertEqual(sum("rerate" in r["unblinded"] for r in report["attempts"]), 1)
