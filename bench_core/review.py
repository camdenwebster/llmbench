"""Review packets contain visible inputs and artifacts only."""
import secrets
from datetime import datetime, timezone
from html import escape

from .contract import (digest, hashes, identity, location, read, request, require, slots,
                       template, text, version, write)
from .execution import measure, validate_result


def now():
    return datetime.now(timezone.utc).isoformat()


def attempts(root, plan):
    rows = {}
    for key in slots(plan["config"]):
        a, t, i = key
        path = location(root, key)
        req = request(plan, key)
        require(digest(read(path / "request.json")) == digest(req) and
                hashes(path / "input") == req["fixture_hashes"], "changed request or inputs")
        saved = path / "saved"
        result = template(req)
        checks = [dict(id=c["id"], status="skipped", stderr="missing", stdout="", exit_code=None)
                  for c in plan["cards"][t]["checks"]]
        result.update(status="missing", reason="no result received")
        evidence = None
        artifacts = {}
        if saved.exists():
            files = hashes(saved)
            files.pop("seal.json")
            require(files == read(saved / "seal.json"), "changed evidence")
            result = read(saved / "result.json")
            validate_result(result, req)
            checks = read(saved / "checks.json")["checks"]
            evidence = saved.relative_to(root).as_posix()
            artifacts = files["artifacts"]
        issues = identity(result["provenance"])
        if digest(req["provenance"]) != digest(result["provenance"]):
            issues.append("provenance differs from plan")
        passed = result["status"] == "complete" and all(c["status"] == "pass" for c in checks)
        rows[key] = dict(result, setup=a, task=t, attempt=i, checks=checks, evidence=evidence,
                         artifacts=artifacts, passed=passed, issues=issues, blind=None, rerate=None, unblinded={},
                         missing=[k for k, v in result.items() if v is None and k != "reason"])
    return rows


def packet(root, plan, sample):
    rows = attempts(root, plan)
    require(all(row["status"] != "missing" for row in rows.values()),
            "submit all attempts, including incomplete results, before review")
    keys = [key for key, row in rows.items() if row["status"] == "complete"]
    name = "blind"
    secrets.SystemRandom().shuffle(keys)
    if sample is not None:
        require((root / "blind.json").is_file() and 0 < sample <= len(keys), "invalid rerating sample")
        keys = keys[:sample]
        name = "rerate"
    require(keys and not (root / f"{name}-map.json").exists(), "empty or existing review")
    target = root / name
    target.mkdir()
    mapping = {}
    ratings = []
    html = ['<!doctype html><meta charset="utf-8"><title>Review</title>',
            '<style>section{display:flex;overflow:auto}article{min-width:42vw;padding:1em}'
            'pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>']
    for task, card in plan["cards"].items():
        group = [key for key in keys if key[1] == task]
        if not group:
            continue
        html.extend([f"<h2>{escape(task)}</h2>", f"<pre>{escape(card['prompt'])}</pre>",
                     *[f"<p>{escape(v)}</p>" for v in card["rubric"]]])
        fixtures = root / "pack" / task / card["fixtures"]
        for file in sorted(fixtures.rglob("*")):
            if file.is_file():
                label = escape(file.relative_to(fixtures).as_posix())
                content = escape(file.read_text(encoding="utf8", errors="replace"))
                html.append(f"<details><summary>{label}</summary><pre>{content}</pre></details>")
        html.append("<section>")
        for key in group:
            token = secrets.token_hex(5)
            mapping[token] = key
            ratings.append(dict(id=token, ship=None, reason=None, repair_minutes=None,
                                recognized=None, recognition_reason=None))
            html.append(f"<article><h3>{token}</h3>")
            for filename in card["artifacts"]:
                path = location(root, key) / "saved/artifacts" / filename
                html.append(f"<h4>{escape(filename)}</h4><pre>{escape(path.read_text(encoding='utf8'))}</pre>")
            html.append("</article>")
        html.append("</section>")
    (target / "index.html").write_text("\n".join(html), encoding="utf8")
    write(target / "ratings.json", dict(version=1, round=name, ratings=ratings))
    write(root / f"{name}-map.json", mapping)


def rate(root, source):
    data = read(source)
    version(data)
    name = data["round"]
    require(name in ("blind", "rerate") and not (root / f"{name}.json").exists(), "closed round")
    mapping = read(root / f"{name}-map.json")
    values = data["ratings"]
    require(len(values) == len(mapping) and {v["id"] for v in values} == set(mapping),
            "missing or duplicate rating")
    for v in values:
        require(type(v["ship"]) is bool and text(v["reason"]) and type(v["recognized"]) is bool
                and (not v["recognized"] or text(v["recognition_reason"])), "incomplete rating")
        minutes = v["repair_minutes"]
        require(measure(minutes) and (minutes is None or (minutes == 0) == v["ship"]),
                "expected zero for ship, positive for edit or null for unmeasured")
    write(root / f"{name}.json", dict(data, recorded_at=now(), mapping=mapping))


def ratings(root, rows, disclosures):
    dates = {}
    changes = []
    for name in ("blind", "rerate"):
        path = root / f"{name}.json"
        if path.exists():
            data = read(path)
            dates[name] = data["recorded_at"]
            for value in data["ratings"]:
                key = tuple(data["mapping"][value["id"]])
                row = rows[key]
                if name in disclosures:
                    row["unblinded"][name] = value
                    if name == "blind":
                        row["issues"].append("identities revealed before first ratings")
                    continue
                row[name] = value
                if name == "blind" and row["judge"]:
                    row["judge_disagrees"] = value["ship"] != row["judge"]["ship"]
                if name == "rerate" and row["blind"] is not None:
                    before = row["blind"]
                    a, b = before["repair_minutes"], value["repair_minutes"]
                    changes.append(dict(attempt=key, agree=before["ship"] == value["ship"],
                                        minutes_delta=None if None in (a, b) else b-a))
    return dict(recorded_at=dates, sample=len(changes), agreed=sum(c["agree"] for c in changes),
                changes=changes)
