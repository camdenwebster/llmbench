# Swift bug baseline · 2026-12-21

**3 of 3 passed** the independent regression and nearby tests. All three source files were identical (one distinct answer). This measures one small synthetic case. No comparison or switching decision follows from it.

[Decision rule](../DECISION.md) committed at f209f69 before collection. Three fresh Linear Workbench Codex sessions received the same [inline prompt](prompt.txt) and no feedback, with one response each. Tools were disabled by instruction. The [settings](config.json) reflect the session selections. The model ID is the one reported by the session launcher. The harness build, provider snapshot, usage, cost and exact response times were unavailable. Each final response was transcribed as plain Swift with a trailing newline. No edits were made to the answers.

This was a manual capture. The visible package and prompt were frozen before collection. The CLI snapshot was created at grading time while the runner was being built. SwiftPM manifest compilation failed inside the worker sandbox. Grading used the same inspected answers outside that sandbox with Swift 6.4.2 on macOS.

## Human review pending

Give the rater only [the review packet](run/blind/index.html) and [blank ratings](run/blind/ratings.json). Because this public example includes the identities and evidence, blinding is weak. Record any recognition and why, including prior exposure. No ship votes, repair times or repeat ratings have been inferred. The [Markdown](run/report.md) and [JSON](run/report.json) reports were exported early for mechanical evidence.

The disclosure timestamp records the export with disclosure tracking enabled. An earlier development export also exposed identities. Any subsequent ratings of this example are unblinded evidence and do not count toward blind agreement or a switching decision. Use a fresh run for a blind comparison.

Keep personal ratings private. From the repository root, copy the run before editing. Fill in the copied ratings and follow the review instructions in the [guide](../README.md).

```sh
mkdir -p .runs
cp -R baseline/run .runs/personal
R=.runs/personal
# After entering the first ratings
python3 -m bench_core rate "$R" "$R/blind/ratings.json"
python3 -m bench_core report "$R"
# About a week later
python3 -m bench_core blind "$R" --sample 1
# After entering the second ratings
python3 -m bench_core rate "$R" "$R/rerate/ratings.json"
python3 -m bench_core report "$R"
```

For a fresh baseline use the guide with baseline/config.json and collect new responses to prompt.txt. Record observed metadata separately for each. For the next comparison use examples/model.json with two real model IDs, one known fixed harness revision, identical execution settings and three fresh answers per setup. Do not reuse this baseline as a pinned control.
