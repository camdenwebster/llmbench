"""Versioned manifests and content-bound requests."""
import hashlib
import json
import re
import shutil
import uuid
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def names(values):
    require(isinstance(values, list) and values and all(
        text(v) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", v) for v in values
    ) and len({v.lower() for v in values}) == len(values), f"invalid or duplicate names: {values}")


def strings(values):
    return isinstance(values, list) and all(map(text, values))


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def read(path):
    require(path.is_file() and not path.is_symlink(), f"expected regular file: {path}")
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)
    json.dumps(data, allow_nan=False)
    require(isinstance(data, dict), f"expected object: {path}")
    return data


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def directory(path):
    require(path.is_dir() and not path.is_symlink(), f"expected directory: {path}")


IGNORE = {".build", ".git", "__pycache__", ".DS_Store"}


def hashes(root, ignore=False):
    directory(root)
    result = {}
    for path in root.iterdir():
        if ignore and path.name in IGNORE:
            continue
        require(not path.is_symlink(), f"symlink: {path}")
        if path.is_dir():
            result[path.name] = hashes(path, ignore)
        else:
            require(path.is_file(), f"special file: {path}")
            result[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def version(obj):
    require(type(obj["version"]) is int and obj["version"] == 1, "expected version 1")


def identity(setup):
    require(set(setup) == {"model", "harness"}, "expected model and harness")
    missing = []
    for part, keys in (("model", ["requested", "resolved"]), ("harness", ["name", "revision"])):
        obj = setup[part]
        require(set(obj) == {*keys, "config"} and isinstance(obj["config"], dict), part)
        for key in keys:
            require(obj[key] is None or text(obj[key]), key)
            if obj[key] is None or obj[key].strip().lower() in {"unknown", "?", "n/a", "latest"}:
                missing.append(f"{part}.{key}")
    return missing


def validate(pack, config):
    manifest = read(pack / "pack.json")
    version(manifest)
    version(config)
    names([manifest["id"]])
    names(manifest["tasks"])
    require(set(config) == {"version", "mode", "settings", "setups", "tasks"}, "unexpected config fields")
    settings = config["settings"]
    require(strings(settings["tools"]) and strings(settings["permissions"]) and
            text(settings["effort"]) and isinstance(settings["budget"], dict) and
            bool(settings["budget"]), "invalid execution settings")
    setups = config["setups"]
    require(isinstance(setups, dict) and len(setups) in (1, 2), "one baseline or two setups")
    names(list(setups))
    missing = [f"{key}.{field}" for key, setup in setups.items() for field in identity(setup)]
    mode = config["mode"]
    if len(setups) == 1:
        require(mode == "baseline", "single setup requires baseline")
    else:
        a, b = setups.values()
        model = digest(a["model"]) != digest(b["model"])
        harness = digest(a["harness"]) != digest(b["harness"])
        expected = "combined" if model and harness else "model" if model else "harness"
        require((model or harness) and mode == expected, f"identical setups or wrong mode: {expected}")
        require(not missing, f"non-comparable identities: {missing}")
        if model and a["model"]["resolved"] == b["model"]["resolved"]:
            require(a["model"]["config"] != b["model"]["config"], "same resolved model/config")
    tasks = config["tasks"]
    require(isinstance(tasks, dict) and tasks, "empty task selection")
    cards = {}
    for task, count in tasks.items():
        require(task in manifest["tasks"] and type(count) is int and count > 0, "invalid task/count")
        card = read(pack / task / "task.json")
        version(card)
        require(card["id"] == task and text(card["prompt"]) and strings(card["rubric"])
                and card["rubric"] and strings(card["capabilities"])
                and type(card["holdout"]) is bool, f"invalid task {task}")
        names([card["fixtures"]])
        directory(pack / task / card["fixtures"])
        names(card["artifacts"])
        names([check["id"] for check in card["checks"]])
        for check in card["checks"]:
            require(strings(check["command"]) and check["command"], "empty check command")
        cards[task] = card
    return cards, missing


def slots(config):
    for setup in config["setups"]:
        for task, count in config["tasks"].items():
            for i in range(1, count + 1):
                yield setup, task, i


def location(root, key):
    a, t, i = key
    return root / "attempts" / a / t / str(i)


def request(plan, key):
    a, t, i = key
    cfg = plan["config"]
    card = plan["cards"][t]
    return dict(version=1, experiment=digest(plan), setup=a, task=t, attempt=i,
                provenance=cfg["setups"][a], settings=cfg["settings"], mode=cfg["mode"],
                prompt=card["prompt"], fixtures="input", artifacts=card["artifacts"],
                capabilities=card["capabilities"], fixture_hashes=plan["files"][t][card["fixtures"]])


def template(req):
    unknown = dict(model=dict(requested=None, resolved=None, config={}),
                   harness=dict(name=None, revision=None, config={}))
    return dict(version=1, request_hash=digest(req), provenance=unknown,
                status=None, reason=None, wall_seconds=None, cost=None, interventions=None,
                usage=None, trace=None, judge=None)


def prepare(pack, config, root=None):
    files = hashes(pack, ignore=True)
    cards, missing = validate(pack, config)
    print(config["mode"], "attempts:", sum(1 for _ in slots(config)), "unknown:", missing)
    if root is None:
        return
    require(not root.resolve().is_relative_to(pack.resolve()), "run must be outside pack")
    plan = dict(version=1, nonce=uuid.uuid4().hex, config=config, files=files, cards=cards,
                setup_order=list(config["setups"]), missing=missing, pack_id=read(pack / "pack.json")["id"])
    root.mkdir(parents=True)
    shutil.copytree(pack, root / "pack", ignore=shutil.ignore_patterns(*IGNORE))
    require(hashes(root / "pack") == files, "pack changed")
    write(root / "plan.json", plan)
    write(root / "seal.json", {"sha256": digest(plan)})
    for key in slots(config):
        path = location(root, key)
        path.mkdir(parents=True)
        req = request(plan, key)
        write(path / "request.json", req)
        write(path / "result-template.json", template(req))
        shutil.copytree(root / "pack" / key[1] / cards[key[1]]["fixtures"], path / "input")


def load(root):
    plan = read(root / "plan.json")
    require(plan["setup_order"] == list(plan["config"]["setups"]) and
            digest(plan) == read(root / "seal.json")["sha256"] and
            hashes(root / "pack") == plan["files"], "frozen plan or pack changed")
    return plan
