# CI: the Mac job gets a workflow of its own

No plan step needed. Do not commit.

Why: GitHub often has no Mac runner free, cancels the job after about 25
minutes, and marks the whole kernel run failed, though every test passed. A
red kernel must mean a real fault.

Read: .github/workflows/kernel.yml, tests/check_workflow.py, the workflow
rule in the Makefile, DECISIONS.md D-008 and its last 40 lines. Write YAML by
hand; never load and dump it with a library (D-008).

1. Move the steps of the job "test", unchanged and with their comments, to a
new .github/workflows/suite.yml, called by workflow_call with one required
string input, os, used in runs-on.
2. kernel.yml: its "test" job calls ./.github/workflows/suite.yml with
ubuntu-latest and keeps the name linux-x86_64; no matrix. The mutation job,
the triggers and the opening comment stay as they are.
3. New .github/workflows/mac.yml, name "mac", the same triggers as kernel,
one job named macos-arm64 calling suite.yml with macos-latest. Add
concurrency, group "mac", cancel-in-progress true. A comment says why it is
separate.
4. tests/check_workflow.py checks all three files as it checks kernel.yml
now, and also: kernel.yml names no macOS runner; mac.yml and kernel.yml both
call suite.yml; suite.yml still runs make headers, make wrapper, make test
and the vector comparison. Break each of these by hand once, see it fail, put
it back, and list the results.
5. DECISIONS.md: a short entry at the end, in the file's format. README.md
and ROADMAP.md: correct any words that say where CI runs.
6. Run make test, logged to a new /tmp file, ending "all suites green".

GitHub itself cannot be tried from here; say so.

Report to docs/briefs/2026-12-22-ci-mac-build-report.md, under 35 lines:
files changed, the hand-broken results, the last line of the log and its
path, git status --short. Then say: REPORT WRITTEN.
