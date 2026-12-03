"""Acceptance-criteria gate over openspec/specs (migration step 3). Replaces criteria.py's read of docs/design.

Run from the repo root: python3 -I scripts/docs-check/criteria_specs.py . [capability]
A criterion is a requirement. It is ticked when a `**Test:**` line names a test path (the tests/ .py form the
docs checks already accept). A requirement that is not ticked must give its reason on its `**Test:**` line, as
`none, because <reason>`. Exits 1 when any criterion is open with no reason.
"""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
want = sys.argv[2] if len(sys.argv) > 2 else None
TEST = re.compile(r"(?:factory/engine/|factory/launcher/|scripts/docs-check/)?(?:tests?/[\w/.\-]+\.py)")
REQ = re.compile(r"^### Requirement: ", re.M)
status = 0
total_t = total_o = 0

# Reference material and the phase plan are not criteria: their requirements say what the file holds, not a behavior.
NOT_CRITERIA = {"shared-contracts", "error-handling-types", "roadmap-phase-1", "roadmap-phase-2", "process"}

for spec in sorted((root / "openspec/specs").glob("*/spec.md")):
    cap = spec.parent.name
    if want and cap != want:
        continue
    if cap in NOT_CRITERIA:
        continue
    reqs = REQ.split(spec.read_text(encoding="utf-8"))[1:]
    # Evidence is the **Test:** line only. A criterion's text may name a test in its "not ticked" reason, and that
    # is not evidence for it, so it is read from the line that carries the test, not the criterion.
    def evidence(r):
        return "\n".join(l for l in r.splitlines() if l.lstrip().startswith("- **Test:**") or "**Test:**" in l)
    # A criterion is open only when its text carries the source's own marker, "(not ticked: <reason>)". A criterion
    # that merely says a line is "not ticked" (as E13 does) is still ticked.
    ticked = [r for r in reqs if TEST.search(evidence(r)) and "(not ticked:" not in r]
    open_ = [r for r in reqs if r not in ticked]
    no_reason = [r for r in open_ if not re.search(r"none, because", r)]
    total_t += len(ticked)
    total_o += len(open_)
    print(f"{cap}: {len(ticked)} ticked, {len(open_)} open, 0 ticked without a test path, {len(no_reason)} open without a reason")
    if want:
        for r in open_:
            print("   -", r.split("\n", 1)[0][:140])
    if no_reason:
        status = 1
print(f"total: ticked {total_t}, open {total_o}")
sys.exit(status)
