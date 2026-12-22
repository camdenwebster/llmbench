import json
from html import escape
from statistics import median

from .contract import digest, read, require, write
from .review import attempts, now, ratings


def spread(values):
    known = [v for v in values if v is not None]
    if not known:
        return None
    return dict(n=len(known), median=median(known), low=min(known), high=max(known))


def summarize(group):
    return dict(total=len(group), passed=sum(r["passed"] for r in group),
                repair=spread([(r["blind"] or {}).get("repair_minutes") for r in group]),
                wall=spread([r["wall_seconds"] for r in group]),
                cost=spread([r["cost"] for r in group]))


def compare(cfg, groups, rows):
    issues = sorted({msg for row in rows for msg in row["issues"]})
    if cfg["mode"] == "baseline":
        issues.append("single setup")
    if any(r["status"] != "complete" for r in rows):
        issues.append("incomplete attempts")
    if any(c["status"] not in ("pass", "fail") for r in rows for c in r["checks"]):
        issues.append("unavailable required checks")
    if any(g["total"] < 3 for g in groups.values()):
        issues.append("fewer than three repeats")
    if any(not g["repair"] or g["repair"]["n"] != g["total"] for g in groups.values()):
        issues.append("missing repair measurements")
    if issues:
        return dict(comparable=False, reasons=issues, decision="defer")
    a, b = groups.values()
    savings = a["repair"]["median"] - b["repair"]["median"]
    decision = "keep first"
    if abs(savings) < 10:
        decision = "tie"
    elif savings >= 10 and b["passed"] >= a["passed"]:
        decision = "switch to second"
    return dict(comparable=True, reasons=[], saved_minutes=savings, decision=decision)


def block(value):
    return "<pre>" + escape(json.dumps(value, indent=2, ensure_ascii=False)) + "</pre>\n"


def report(root, plan, unblind=False):
    pending = None
    if not (root / "blind.json").is_file():
        pending = "blind"
    elif (root / "rerate-map.json").exists() and not (root / "rerate.json").is_file():
        pending = "rerate"
    require(unblind or not pending,
            "submit blind ratings first or explicitly reveal identities with --unblind")
    cfg = plan["config"]
    rows = attempts(root, plan)
    disclosures = {}
    for name in ("blind", "rerate"):
        path = root / f"{name}-disclosure.json"
        if pending == name and not path.exists():
            write(path, {"first_revealed_at": now()})
        if path.exists():
            disclosures[name] = read(path)["first_revealed_at"]
    consistency = ratings(root, rows, disclosures)
    data = dict(version=1, experiment=digest(plan), pack=plan["pack_id"], config=cfg,
                attempts=list(rows.values()), tasks={}, disclosures=disclosures, consistency=consistency)
    md = [f"# {plan['pack_id']} · {cfg['mode']}", block(cfg),
          "## Early identity disclosures (UTC)", block(disclosures) if disclosures else "None",
          "Ratings from exposed rounds are excluded from blind comparisons and agreement."
          if disclosures else "",
          "## Blind re-rating", f"Ship agreement {consistency['agreed']}/{consistency['sample']}",
          block(consistency)]
    for task, card in plan["cards"].items():
        subset = [r for r in rows.values() if r["task"] == task]
        groups = {a: summarize([r for r in subset if r["setup"] == a]) for a in cfg["setups"]}
        comparison = compare(cfg, groups, subset)
        data["tasks"][task] = dict(holdout=card["holdout"], setups=groups, comparison=comparison)
        md.extend([f"## {task}" + (" (holdout, anecdotal)" if card["holdout"] else ""),
                   f"**{comparison['decision']}**", block(comparison)])
        for setup, stats in groups.items():
            md.extend([f"### {setup} · {stats['passed']}/{stats['total']} passed", block(stats)])
            for r in subset:
                if r["setup"] != setup:
                    continue
                md.append(f"#### Attempt {r['attempt']} · {r['status']}")
                if r["evidence"]:
                    base = r["evidence"]
                    md.append(f"[Checks and output]({base}/checks.json) · [Result]({base}/result.json)")
                    md.extend(f"[{file}]({base}/artifacts/{file})" for file in r["artifacts"])
                md.append(", ".join(f"{c['id']} {c['status']}" for c in r["checks"]))
                md.append(block({k: v for k, v in r.items() if k not in
                                 {"version", "checks", "evidence", "artifacts", "request_hash"}}))
    write(root / "report.json", data)
    (root / "report.md").write_text("\n\n".join(md), encoding="utf8")
