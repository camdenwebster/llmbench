"""Offline adapter. Pass a directory of previously prepared artifacts."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

source, request, bundle = map(Path, sys.argv[1:])
req = json.loads(request.read_text(encoding="utf8"))
result = dict(version=1, request_hash=hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest(),
              status="complete", provenance=dict(model=dict(requested=None, resolved=None, config={}),
              harness=dict(name="offline-stub", revision="1", config={})), reason=None, wall_seconds=None,
              cost=None, interventions=None, usage=None, trace=None, judge=None)
if source.is_symlink() or not source.is_dir():
    raise ValueError("expected artifact directory")
shutil.copytree(source, bundle / "artifacts", symlinks=True)
(bundle / "result.json").write_text(json.dumps(result), encoding="utf8")
