"""Screen required facts and common unsupported claims. Human review covers entailment."""
from pathlib import Path
import re
import sys

note = (Path(sys.argv[1]) / "release.txt").read_text(encoding="utf-8").strip()
sentences = re.split(r"(?<=[.!?])\s+", note.casefold())
errors = []
if not 1 <= len(note) <= 160:
    errors.append("outside 1–160 characters")
if len(sentences) != 2:
    errors.append("expected two sentences")
else:
    search, fix = sentences
    if not (re.search(r"\bserial numbers?\b", search)
            and re.search(r"\b(search|searching|find|finding|look up|locate)\b", search)):
        errors.append("missing serial number search")
    if re.search(r"\b(no longer|won['’]t|unavailable|disabled|removed|broken|unsupported|missing)\b", search):
        errors.append("contradicts serial number search availability")
    if re.search(r"\b(still|unresolved|unfixed|persists?|continues?|remains?)\b", fix):
        errors.append("contradicts crash resolution")
    if not all(re.search(pattern, fix) for pattern in (
        r"\bcrash(es|ing|ed)?\b", r"\bphotos?\b", r"\bexport(s|ing|ed)?\b",
        r"\b(fix(ed|es)?|resolved|prevented|stopped|no longer|won['’]t)\b",
    )):
        errors.append("missing photo export crash fix")
unsupported = re.findall(
    r"\b(free|sync\w*|icloud|cloud|ai|videos?|import\w*|scan\w*|barcode\w*|"
    r"faster|speed\w*|performance|unlimited|always|never|guarantee\w*|"
    r"subscription\w*|pricing|backup\w*|not|cannot|(?!won)\w+n['’]t|introduced)\b|[0-9$%]",
    note.casefold()
)
if unsupported:
    errors.append("unsupported claim or conflicting wording")
print(f"{len(note)} characters. " + ("; ".join(errors) or "Keyword screen passed. All factual claims require human review."))
sys.exit(int(bool(errors)))
