"""Copy untrusted data, invoke only explicitly trusted commands."""
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .contract import (digest, directory, hashes, identity, location, read, request,
                       require, slots, strings, template, text, version, write)


def measure(value):
    return value is None or (type(value) in (int, float) and value >= 0)


def validate_result(result, req):
    version(result)
    require(set(result) == set(template(req)), "unexpected result fields")
    require(result["request_hash"] == digest(req), "wrong frozen request")
    identity(result["provenance"])
    require(result["status"] in ("complete", "incomplete", "error", "unsupported", "skipped"),
            "invalid result status")
    require(text(result["reason"]) or (result["status"] == "complete" and result["reason"] is None),
            "missing incomplete reason")
    require(measure(result["wall_seconds"]) and measure(result["cost"]), "invalid cost or time")
    require(result["interventions"] is None or strings(result["interventions"]), "interventions")
    for field in ("usage", "judge"):
        require(result[field] is None or isinstance(result[field], dict), field)
    if result["judge"] is not None:
        judge = result["judge"]
        require(text(judge["revision"]) and type(judge["ship"]) is bool, "invalid judge")
    require(result["trace"] is None or text(result["trace"]), "trace")


def checks(pack, card, artifacts, complete):
    outcomes = []
    for check in card["checks"]:
        status, out, err, code = "skipped", "", "incomplete attempt", None
        if complete:
            with tempfile.TemporaryDirectory() as tmp:
                cwd = Path(tmp) / "task"
                shutil.copytree(pack / card["id"], cwd)
                candidate = Path(tmp) / "candidate"
                shutil.copytree(artifacts, candidate)
                try:
                    proc = subprocess.run([*check["command"], str(candidate.resolve())], cwd=cwd,
                                          capture_output=True, timeout=600, stdin=subprocess.DEVNULL)
                    code = proc.returncode
                    status = {0: "pass", 1: "fail", 2: "unsupported", 3: "skipped"}.get(code, "error")
                    out, err = (s.decode("utf8", "replace") for s in (proc.stdout, proc.stderr))
                except (OSError, subprocess.TimeoutExpired) as exc:
                    status, err = "error", str(exc)
        outcomes.append(dict(id=check["id"], status=status, stdout=out, stderr=err, exit_code=code))
    return outcomes


def copy_files(source, target, allowed):
    directory(source)
    target.mkdir()
    for item in source.iterdir():
        require(item.name in allowed and not item.is_symlink() and item.is_file()
                and item.stat().st_nlink == 1, f"unsafe or unexpected file {item}")
        data = item.read_bytes()
        data.decode("utf8")
        (target / item.name).write_bytes(data)


def ingest(root, plan, key, args):
    require(key in slots(plan["config"]), "attempt outside matrix")
    path = location(root, key)
    req = request(plan, key)
    require(digest(read(path / "request.json")) == digest(req) and
            hashes(path / "input") == req["fixture_hashes"], "changed request or inputs")
    require(not (path / "saved").exists() and not (root / "blind").exists(), "attempt closed")
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        dest = Path(tmp) / "saved"
        dest.mkdir()
        result = template(req)
        if args.action == "capture":
            result["status"] = "complete"
            if args.metadata:
                extra = read(args.metadata)
                require("request_hash" not in extra and "version" not in extra, "reserved field")
                result.update(extra)
            source = args.source
        else:
            if args.action == "run":
                command = args.command
                require(command, "missing adapter command")
                bundle = Path(tmp) / "bundle"
                bundle.mkdir()
                start = time.monotonic()
                try:
                    proc = subprocess.run([*command, str((path / "request.json").resolve()),
                                           str(bundle.resolve())], capture_output=True,
                                          timeout=args.timeout, stdin=subprocess.DEVNULL)
                    (dest / "stdout.log").write_bytes(proc.stdout)
                    (dest / "stderr.log").write_bytes(proc.stderr)
                    if proc.returncode:
                        raise ValueError(f"adapter exited {proc.returncode}")
                except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                    result.update(status="error", reason=str(exc), wall_seconds=time.monotonic()-start)
            else:
                bundle = args.source
            if result["status"] is None:
                directory(bundle)
                require(all(p.name in {"result.json", "artifacts", "native.log"}
                            for p in bundle.iterdir()), "unexpected bundle entries")
                result = read(bundle / "result.json")
                log = bundle / "native.log"
                require(not log.is_symlink(), "unsafe native log")
                if log.exists():
                    require(log.is_file() and log.stat().st_nlink == 1, "unsafe log")
                    (dest / "native.log").write_bytes(log.read_bytes())
                source = bundle / "artifacts"
            else:
                source = None
        validate_result(result, req)
        artifacts = dest / "artifacts"
        if source is not None and (source.exists() or source.is_symlink()):
            copy_files(source, artifacts, req["artifacts"])
        else:
            artifacts.mkdir()
        complete = result["status"] == "complete"
        require(not complete or set(hashes(artifacts)) == set(req["artifacts"]), "missing artifacts")
        write(dest / "result.json", result)
        write(dest / "checks.json", {"checks": checks(root / "pack", plan["cards"][key[1]],
                                                      artifacts, complete)})
        write(dest / "seal.json", hashes(dest))
        dest.rename(path / "saved")
