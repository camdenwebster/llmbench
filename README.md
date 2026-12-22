# bench-core

Compare artifacts task by task using the [decision rule](DECISION.md). See the
[format review](FORMATS.md) for the design choices. Python 3.11+ runs the core
without third-party runtime packages. The Swift cases need a Swift toolchain
with XCTest. Use a Python 3.11+ environment where `python3` is on PATH.

From the checkout, use `python3 -m bench_core` in place of `bench-core`, or
install the CLI in a virtual environment with `python3 -m pip install .`.
For offline installation with setuptools and wheel already available, add
`--no-build-isolation --no-index`. Only the Python package is installed.
Supply pack, experiment, adapter and output paths separately.

**Trust boundary.** Run, import and capture require an explicit `--trust`
before the run path to authorize grading with host access. Swift tests can
execute arbitrary candidate code. Use trusted packs, commands and submissions
or an isolated disposable environment with no credentials, private files or
network access. Temporary working directories provide no sandbox. Use a
private, fresh run directory and a single writer. Keep private packs, results
and traces in their approved environment. Never send them to external adapters.
Hashes detect accidental drift, not deliberate forgery by a local writer.

See the [three-attempt Swift baseline](baseline/README.md) for captured outputs, XCTest evidence and outstanding human measurements.

## Validate without calling a model

```sh
bench-core dry-run packs/movingbox examples/model.json
bench-core dry-run packs/movingbox examples/harness.json
python3 -m unittest discover -s tests -p test_core.py
python3 -m unittest discover -s tests
```

Dry-run validates cards, settings, identities and the matrix without executing
checks or adapters. It does not establish that tools are installed. The first
test command creates a separate temporary pack and exercises the offline stub,
bundle import, missing results, unsupported checks and both review rounds.
The second includes the pack's Swift controls. No tests call a model.

## Three independent bug answers

Copy `examples/baseline.json` to a private file and fill in the actual requested
and resolved model, harness name and revision where known. Leave unknowns
null. Set the harness/model configs, tools, permissions, effort and budget
before freezing. Use the same constraints for every attempt. The operator or
adapter must enforce them. Start each answer in a fresh context without prior
outputs or feedback. Only give the solver the prompt from its request and the
corresponding input directory. Keep the rest of the pack hidden.

```sh
R=.runs/first
bench-core init packs/movingbox my-baseline.json "$R"
# Collect all three answers before inspecting checks. Each directory
# contains just the complete, raw Inventory.swift answer. Store observed
# metadata alongside each directory, e.g. answers/1.json (see below).
for i in 1 2 3; do
  bench-core capture --trust "$R" A bug "$i" "answers/$i" --metadata "answers/$i.json"
done
bench-core blind "$R"
# Review blind/index.html and edit blind/ratings.json inside the run.
bench-core rate "$R" "$R/blind/ratings.json"
bench-core report "$R"
```

Requests live in `$R/attempts/A/bug/1/request.json` and so on, next to
`input/` and `result-template.json`. Capture binds the supplied answer to the
selected slot. Without observed provenance the identity remains unknown and
the comparison defers. It cannot verify how the answer was generated. Add `--metadata answers/1.json` per attempt for measured
fields, e.g. `{"wall_seconds":92,"cost":null,"interventions":[]}`. Supply the
full observed `provenance` there for each answer, using the shape of the
setup object in the experiment file. For example, use
`{"provenance":{"model":{"requested":"m","resolved":"m-v1","config":{}},"harness":{"name":"manual","revision":"1","config":{}}}}`.
Use null for unknown names or versions. Budget is a nonempty object such as
`{"responses":1}` for a single response. For previously
bound bundles use `import` below. Never retrofit an unrelated answer to a
request. To record a missing response explicitly, use an empty directory and
metadata such as `{"status":"incomplete","reason":"budget exhausted"}`.

Give the reviewer only the anonymous review directory.
The HTML shows randomized answers side by side with their prompt, visible fixture files and rubric.
Avoid the private mapping, checks, logs and reports until the votes are in.
The text itself can reveal the author. For each random ID record boolean
`ship`, a short `reason`, boolean `recognized`, and `recognition_reason` if
recognized. Time the work needed to ship in `repair_minutes`. Record 0 for a
ship vote, a positive number for measured edits, or null for unmeasured time.
A reviewer must submit every complete output together. Submission closes the
round. Incomplete attempts stay in pass denominators.

After about a week, create a fresh random sample (here one answer), review
`rerate/index.html` without consulting previous ratings and fill in the new file.

```sh
bench-core blind "$R" --sample 1
bench-core rate "$R" "$R/rerate/ratings.json"
bench-core report "$R"
```

Timing is operator-managed. The report records both UTC submission times,
ship vote agreement and paired minute changes. A zero sample means there are no eligible pairs.
`report.json` and `report.md` are **unblinded** and can also be generated for
partial runs only with explicit `bench-core report "$R" --unblind` before
initial ratings are submitted or during an open re-rating. An early reveal records
the first UTC disclosure time in `blind-disclosure.json` or
`rerate-disclosure.json` in the run directory. Both reports retain these
times under early disclosures. Votes from that round appear as `unblinded`
evidence. An early first reveal excludes those repair times from the blind
summary and defers the switch decision. An early re-rating reveal preserves
the first comparison. Either disclosure excludes the pair from agreement
and repair-time changes. Existing reports remain visible to the operator.

Reports show all attempts, check evidence, unknown fields,
repair, wall time and cost ranges and medians over known values. Cost is USD,
wall duration is seconds. Unknown interventions are null, known none are [].
An optional pinned judge vote is separate from the decision.

## Next comparison

Copy `examples/model.json` and replace the illustrative identities. Keep the
harness fixed to compare model configurations. Use `examples/harness.json`
with one deliberate harness change and an identical model configuration to
compare harnesses. Changes to both require `combined`. A combined result
cannot attribute a difference to either factor. Setup order in the file is
incumbent then challenger. Use a fresh run, with three attempts per setup on
bug and one each on copy and verification. Keep verification out of tuning.
Use the same import loop for both setups and every selected task, adjusting
filenames per card. Compare only within that run. The CLI rejects mislabeled
modes and unknown comparison identities. For actual provenance drift,
incomplete attempts, unavailable checks, fewer than three repeats or missing
repair times it defers the decision. A failing check counts as a measured
failure. No cross-task ranking is generated.

## Version 1 interchange

* A pack directory has `pack.json` with `version: 1`, an `id` and a list of
  `tasks` IDs. Each ID names a subdirectory with `task.json`. See
  [an example card](packs/movingbox/copy/task.json). Use flat ASCII identifiers
  and filenames starting with a letter, digit or underscore, followed by the
  same characters, dots or hyphens. Use a dedicated fixture subdirectory,
  flat UTF-8 output files, nonempty rubric and checks, a capabilities list
  and boolean holdout flag. Keep check dependencies inside the task directory.
  The snapshot excludes .build, .git, __pycache__ and .DS_Store. No symlinks.
* Each check runs its argv in a fresh copy of the task directory with the
  absolute artifact directory appended. Exit 0 passes, 1 fails, 2 is
  unsupported, 3 skipped, other codes and timeouts are errors. All checks
  must pass. Each check has 600 seconds. Evidence includes stdout and stderr.
* Run an adapter with
  `bench-core run --trust "$R" A bug 1 -- python3 examples/stub.py answers/1`
  **instead of** capture. The CLI appends absolute request JSON and empty
  bundle directory paths to the supplied argv. The offline stub copies
  prepared files only. Replace it with any command implementing this protocol.
  An adapter receives the frozen task ID, prompt, relative fixtures, hashes,
  expected artifacts, capabilities, experiment fingerprint, setup identity,
  mode, attempt and settings. Isolate the solver from the request's parent
  directories. Adapters handle capability negotiation, budget enforcement
  and collecting actual metadata. The outer timeout defaults to 1800 seconds
  and can be set with `run --trust --timeout SECONDS` before the run path.
* A successful adapter process writes `result.json`, `artifacts/` and optionally
  `native.log` in the bundle. Alternatively submit that directory with
  `bench-core import --trust "$R" A bug 1 /path/to/bundle`. Copy the slot's
  `result-template.json` as `result.json`, preserving version and request_hash.
  That hash is SHA-256 of Python's `json.dumps(request, sort_keys=True).encode()`.
  Set actual model and harness provenance, status (`complete`, `incomplete`,
  `error`, `unsupported` or `skipped`), and a reason for every non-complete
  status. Use null for unknown measurements. Optional usage is an object,
  trace a text reference and judge an object such as
  `{"revision":"judge-v3","ship":false}`. Complete results require all declared
  files. Partial results may omit artifacts. No extra files, links, executable
  instructions from the result or overwriting saved attempts. Import runs
  checks without rerunning the solver.
