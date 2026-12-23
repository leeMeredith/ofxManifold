# Report: CI Mac build in its own workflow

Not committed. GitHub itself cannot be tried from here: none of the three
workflows has run on GitHub, so the reusable-workflow call is untested there.

## Files changed
- .github/workflows/suite.yml (new): the old "test" steps, unchanged with their
  comments; workflow_call, one required string input `os`, used in runs-on.
- .github/workflows/kernel.yml: "test" job now calls suite.yml with
  ubuntu-latest, name linux-x86_64, no matrix. Mutation job, triggers and
  opening comment unchanged.
- .github/workflows/mac.yml (new): name mac, same triggers, job macos-arm64
  calling suite.yml with macos-latest, concurrency group mac, cancel-in-progress
  true, comment saying why it is separate.
- tests/check_workflow.py: common checks on all three files; new cross-file checks.
- DECISIONS.md: D-026 at the end. README.md, ROADMAP.md: CI wording.

## Broken by hand, each failed, each restored
- kernel.yml given macos-latest: FAIL (names a macOS runner)
- mac.yml stops calling suite.yml: FAIL
- kernel.yml stops calling suite.yml: FAIL
- suite.yml loses make headers: FAIL
- suite.yml loses make wrapper: FAIL
- suite.yml loses make test: FAIL
- suite.yml vector comparison (diff -u) changed: FAIL
Afterwards check_workflow.py passes on the restored files.

## Notes
- WORKFLOW.md line ~213 still describes the old matrix job (not in the brief's
  list); left alone, needs a one-line fix.
- Branch protection that requires the old check name "macos-arm64" or the
  reusable-job display name may need updating in GitHub settings.
- Type hints added only to the new Python functions.

## make test
Log: /tmp/ci-mac-build-make-test.log
Last line: all suites green

## git status --short
```
 M .github/workflows/kernel.yml
 M DECISIONS.md
 M README.md
 M ROADMAP.md
 M tests/check_workflow.py
?? .github/workflows/mac.yml
?? .github/workflows/suite.yml
?? docs/briefs/2026-12-22-ci-mac-build.md```
