# 3B-3c build report: one sound source against the map

Not committed. All three suites green on this Mac (MacBook Air Speakers, 44100 Hz, block 512).

## Files changed
- Receiver: example-osc/supercollider/manifold-receive.scd (+164/-14)
- Modes files: manifold-modes.scd (THE MAP, ONE SOURCE at the end of ROOM; header note); extras/atk/manifold-atk-modes.scd (header note, no new block)
- Tests: tests/ref/reference_room.py, tests/vectors/room.vec (regenerated: 38 HEAR lines unchanged, 27 added), tests/sc/check_room.scd, tests/sc/check_modes_live.scd, tests/sc/check_source_live.scd (NEW, 58 checks), tests/check_workflow.py
- CI and docs: .github/workflows/mac.yml, Makefile, WORKFLOW.md (8.1), README.md (badge, CI words, one paragraph), ROADMAP.md (counts, words), PLAN-round3.md ("3B-3c done" at the very end)

## Makefile changes
1. SC_ENV: QT_QPA_PLATFORM=offscreen is set only when uname -s is not Darwin. On this Mac it made sclang quit at once ("Could not find the Qt platform plugin offscreen... Available: cocoa") with no output.
2. SCRUN macro replaces the copied recipe lines: when sclang prints neither GREEN nor RED it prints the last 15 lines. Same files, same order.
3. sc-live also runs tests/sc/check_source_live.scd (after check_room_live).
My earlier "sclang not found" was my mistake: it came from my own `which sclang`. The Makefile fallback and test -x were fine; the silent failure was the Qt plugin.

## Tests and totals (logs in /tmp)
- make test: all suites green. /tmp/3B-3c-final-test-1798033024660.log, last line "all suites green".
- make sc: 68/68 and 65/65 GREEN (was 106, now 133). /tmp/3B-3c-final-sc-1798033024660.log, last line "65/65 GREEN".
- make sc-live: 10/10, 37/37, 39/39, 58/58, 30/30 GREEN (was 114, now 174), exit 0. /tmp/3B-3c-final-sc-live-1798033024660.log, last line "30/30 GREEN".
- python3 tests/check_workflow.py ok (765 gates); the new trigger check fails for push, pull_request, schedule on mac.yml, no dispatch, no push on kernel.yml (run by hand, not kept as a test).
- The first full make sc after the Makefile fix sat over 4 minutes; direct runs and every later run took about 1 s. Not reproduced, cause unknown (maybe first launch of the app). Not investigated further, as asked.

## Hand-broken faults (each caught, each put back; file restored byte for byte)
1. shares not divided: check_room.scd 59/65 RED (6 shares vectors).
2. source left at the middle (the position never stored): check_source_live RED (on a speaker, left, right and others).
3. voices rebuilt on a change: map_to_one_and_back_leaves_the_voices FAIL.
4. angle not unwrapped: no_jump_round_the_front FAIL in the head, a room added, and the ATK.
5. a gathering synth not freed: 14 nothing_left FAILs (e.g. "synths 78 want 18"), plus levels wrong.

## ATK
Installed here; its checks ran (room, modes, ATK start, no jump, on a speaker, let go).

## Map against one source on a speaker (measured)
- Head, 4 speakers: delay between the ears identical in all 4; levels within 3.2e-5 relative. Stereo: identical.
- ATK, left: near ear 0.2368 (map) / 0.2418 (one), 2.1% apart; far ear 0.0377 / 0.0365, 3.1%. The map against itself is identical, so this is a real small difference (not measured further). The ATK check allows 5% near, 15% far.
## Halfway between left and ahead (not judged)
- Head: THE MAP L 0.372 R 0.186, onsets 513 513. ONE SOURCE L 0.592 R 0.167, onsets 513 529 (right ear 16 samples, 0.36 ms, later).
- Stereo: THE MAP L 1.683 R 0.925. ONE SOURCE L 1.753 R 0.963. Same onset.
- So the one source is louder in the near ear (the two halves add in step, not at two delays) and slightly later in the far ear.

## Decisions and deviations
- A wrong ~manifold[\source] warns, names the choices and stays with \map, as \noRoom does (your change 2), in the file's own line and in \choose. Your SuperCollider rule says to throw an Error on an unknown mode; I followed the brief.
- Gather: one fixed \manifoldGather added at boot, a synth per voice and point (your change 1). A seven-output map, new to the run, sounded in \one from its first position; the server sent no /fail, no SynthDef missing.
- THE MAP and ONE SOURCE sit under ROOM in the file, but check_modes_live.scd treats them as a group of their own (source only), so ROOM's list [room, facing, reverb] did not change. The checks "another group's setting changed" now also guard source. Existing expected results otherwise unchanged; two titles added to the list of choices.
- reference_room.py writes the new lines in the same file; nothing existing changed.
- Unwrapping is done by the patch, on the angle each source's room is given. The rooms are untouched. A map's speakers keep the wrapped angle.

## Surprises
- cmd-period clears the clocks, so a test's roll call stops; the live check restarts it.
- After cmd-period, no synths remain, but 7 bus channels stay allocated until START loads the patch again, which frees them (counts match after). Not changed.
- Reloading after cmd-period prints 13 "FAILURE /n_free Node not found" lines (the old run's voices, speakers, sources freed again). Harmless; the voices' and speakers' did it before.

## Not verified
- Nothing was listened to by ear.
- The sound of a source sweeping round the front in the ATK was checked as the angle values sent (continuous, passing beyond pi), not as recorded sound.
- mac.yml, kernel.yml and the badge on GitHub; the YAML is checked only by tests/check_workflow.py.
- A facing change can still sweep a map's speakers round the front in the ATK (the same long way); outside this slice.
- The unwrapped angle grows without limit after many turns; fine for a float in sin and cos, not tested over hours.
- The Linux side of SC_ENV (not run here).

## git status --short
```
 M .github/workflows/mac.yml
 M Makefile
 M PLAN-round3.md
 M README.md
 M ROADMAP.md
 M WORKFLOW.md
 M example-osc/supercollider/extras/atk/manifold-atk-modes.scd
 M example-osc/supercollider/manifold-modes.scd
 M example-osc/supercollider/manifold-receive.scd
 M tests/check_workflow.py
 M tests/ref/reference_room.py
 M tests/sc/check_modes_live.scd
 M tests/sc/check_room.scd
 M tests/vectors/room.vec
?? docs/briefs/2026-12-22-3B-3c-build.md
?? tests/sc/check_source_live.scd```
