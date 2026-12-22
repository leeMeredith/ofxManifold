# 3B-6h2 report

Files changed: Makefile; README.md, ROADMAP.md (gate count 689 -> 691); PLAN-round3.md (3B-6h2 done entry at end);
ofxManifoldEditor/src/views/ofxManifoldEditorText.{h,cpp}, ...KeyPanel.cpp; tests/run_gates.py, tests/gates.txt,
tests/drawlog/ofMain.h, tests/stub/ofMain.h; new: tests/drawlog/check_text.cpp, tests/check_drawlog.py.

Changes:
- Text: font loads at size x k (k = max(2, 20/size + 1), so always > 20), drawn via push, translate, scale 1/k, draw at 0,0, pop. charWidth/lineHeight divided by k; size() is the chosen size. Bitmap fallback unscaled (k reset to 1). Comment says why.
- drawKeySheet: background opaque (no alpha). Dimmed keys/action (140,146,160), dimmed explanation (125,131,145), lit explanation (170,176,190). Reason line and side panel untouched.
- run_gates.py: a selection matching no gate prints "no gate matches --only '...'" to stderr, exits 1. (Only --only can empty it; a shard with no gates is not treated as failure.)
- Stubs: ofScale added to both stubs (tests/stub needed it for make wrapper); drawlog stub records ofScale and the last font load size.

make test logs:
- before: /tmp/3B-6h2-before.log -- "all suites green"
- after: /tmp/3B-6h2-after.log -- "all suites green"
(an intermediate run failed on the missing ofScale in tests/stub; fixed, then green)

How each is seen:
- Sizes 8-24 load over 20, size()/measures as chosen, draw is scaled: tests/drawlog/check_text.cpp, run by make drawlog.
- Opaque page: tests/check_drawlog.py reads build/drawlog.txt, requires colour 18 20 26 present and only alpha 255; run by make drawlog.
- run_gates.py --only zzznomatch: exit 1 with message (run by hand; no automated test).
- Dimmed colours: not tested by an assertion.
- Gates (each run alone, caught): "The font is loaded at its plain size", "The key page's background lets the panel show through". check_workflow: 691 anchors ok.
- Drawlog is not compared with a saved recording, so none renewed; make drawlog output changed (font draws now wrapped in pushm/translate/scale/popm).

Not verified: real rendering in openFrameworks (GL_LINEAR look, whole letters, readability of the colours) -- needs Lee's eyes. Stub measures only. Nothing committed.

git status --short:
 M Makefile
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M ofxManifoldEditor/src/views/ofxManifoldEditorKeyPanel.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorText.cpp
 M ofxManifoldEditor/src/views/ofxManifoldEditorText.h
 M tests/drawlog/ofMain.h
 M tests/gates.txt
 M tests/run_gates.py
 M tests/stub/ofMain.h
?? docs/briefs/2026-12-21-3B-6h2-build.md
?? tests/check_drawlog.py
?? tests/drawlog/check_text.cpp