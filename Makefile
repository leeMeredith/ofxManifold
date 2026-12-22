# ofxManifold — kernel test build.
#
# There is nothing to link. src/core includes no openFrameworks header, so the
# kernel builds and tests with a compiler and a vendored copy of glm. That is
# the whole point of the core/wrapper split: the mathematics can be proved
# green before any oF project exists.

CXX      ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -Wpedantic -Ilibs

BUILD    := build

TRI_RUN  := $(BUILD)/run_vectors
MAN_RUN  := $(BUILD)/run_manifold
INT_RUN  := $(BUILD)/run_interpretation
MAP_RUN  := $(BUILD)/run_mapping
SER_RUN  := $(BUILD)/run_serialize
TRJ_RUN  := $(BUILD)/run_trajectory
SMO_RUN  := $(BUILD)/run_smoother
REG_RUN  := $(BUILD)/run_regions
GRD_RUN  := $(BUILD)/run_grids
OUT_RUN  := $(BUILD)/run_outputs
EDI_RUN  := $(BUILD)/run_editor
LVL_RUN  := $(BUILD)/run_levels
NAM_RUN  := $(BUILD)/run_names
OSC_RUN  := $(BUILD)/run_osc
SMOOTH_RUN := $(BUILD)/run_smooth
MOTION_RUN := $(BUILD)/run_motion
CONTROL_RUN := $(BUILD)/run_control
FOLLOW_RUN := $(BUILD)/run_follow

TRI_VEC  := tests/vectors/triangle.vec
MAN_VEC  := tests/vectors/manifold.vec
INT_VEC  := tests/vectors/interpretation.vec
MAP_VEC  := tests/vectors/mapping.vec
SER_VEC  := tests/vectors/serialize.vec
TRJ_VEC  := tests/vectors/trajectory.vec
SMO_VEC  := tests/vectors/smoother.vec
REG_VEC  := tests/vectors/regions.vec
GRD_VEC  := tests/vectors/grids.vec
OUT_VEC  := tests/vectors/outputs.vec
EDI_VEC  := tests/vectors/editor.vec
LVL_VEC  := tests/vectors/levels.vec
OSC_VEC  := tests/vectors/osc.vec
SMOOTH_VEC := tests/vectors/smooth.vec
MOTION_VEC := tests/vectors/motion.vec
CONTROL_VEC := tests/vectors/control.vec
FOLLOW_VEC := tests/vectors/follow.vec
# Sentinel for the generated fixture directory. Without this as a real
# prerequisite, a tree with the .vec file but no fixtures fails to run rather
# than regenerating -- and the runner's exit code for that is indistinguishable
# from a compile failure.
SER_FIX  := tests/fixtures/simple.json

CORE     := src/core/ofxManifoldTypes.h \
            src/core/ofxManifoldTriangle.h \
            src/core/ofxManifoldRegion.h \
            src/core/ofxManifold2D.h \
            src/core/ofxManifoldEvaluator.h \
            src/core/ofxManifoldLevels.h

INTERP   := src/interpretation/ofxManifoldCurves.h \
            src/interpretation/ofxManifoldSpread.h \
            src/interpretation/ofxManifoldBlend.h \
            src/interpretation/ofxManifoldInterpolate.h \
            src/interpretation/ofxManifoldSmoother.h \
            src/interpretation/ofxManifoldNegative.h

MAPPING  := src/mapping/ofxManifoldMapping.h \
            src/mapping/ofxManifoldRig.h \
            src/mapping/ofxManifoldMap3D.h \
            src/mapping/ofxManifoldOwners.h

# The editor package: an addon of its own, outside ofxManifold's src/ so it is
# never compiled into projects that want only the manifold (DECISIONS.md D-024 A).
EDITOR_H   := ofxManifoldEditor/src/ofxManifoldEditor.h \
              ofxManifoldEditor/src/ofxManifoldEditorKeyHelp.h \
              ofxManifoldEditor/src/ofxManifoldEditorModel.h \
              ofxManifoldEditor/src/ofxManifoldEditorSelection.h \
              ofxManifoldEditor/src/ofxManifoldEditorChartLayout.h \
              ofxManifoldEditor/src/ofxManifoldEditorHistory.h \
              ofxManifoldEditor/src/ofxManifoldEditorFiles.h \
              ofxManifoldEditor/src/ofxManifoldEditorKeys.h \
              ofxManifoldEditor/src/ofxManifoldEditorListening.h \
              ofxManifoldEditor/src/ofxManifoldEditorNames.h
EDITOR_CPP := ofxManifoldEditor/src/ofxManifoldEditorModel.cpp \
              ofxManifoldEditor/src/ofxManifoldEditorSelection.cpp \
              ofxManifoldEditor/src/ofxManifoldEditorChartLayout.cpp \
              ofxManifoldEditor/src/ofxManifoldEditorHistory.cpp \
              ofxManifoldEditor/src/ofxManifoldEditorFiles.cpp \
              ofxManifoldEditor/src/ofxManifoldEditorKeys.cpp \
              ofxManifoldEditor/src/ofxManifoldEditorListening.cpp
EDITOR_INC := -Isrc -IofxManifoldEditor/src

AUTHORING := src/authoring/ofxManifoldGrid.h \
             src/authoring/ofxManifoldRing.h

SOURCES  := src/sources/ofxManifoldPointSource.h \
            src/sources/ofxManifoldTrajectory.h \
            src/sources/ofxManifoldMotion.h

IO       := src/io/ofxManifoldJSON.h \
            src/io/ofxManifoldSerialize.h \
            src/io/ofxManifoldSerialize3D.h \
            src/io/ofxManifoldSerializeMotion.h

BENCH    := $(BUILD)/bench

.PHONY: keys panel fma all test reproducible door drawlog bench test-triangle test-manifold test-interpretation test-mapping test-serialize test-trajectory test-smoother test-regions test-grids test-outputs test-editor test-names test-levels test-osc osc-live test-smooth test-motion test-control test-follow headers workflow wrapper vectors clean sc sc-live

all: test

# Both suites must pass. They are run as separate targets rather than one
# binary so a failure names which layer broke: the solve, or the manifold.
test: reproducible door keys panel headers workflow wrapper test-triangle test-manifold test-interpretation test-mapping \
      test-serialize test-trajectory test-smoother test-regions test-grids test-outputs test-editor test-names \
      test-levels test-osc osc-live test-smooth test-motion test-control test-follow
	@echo ""
	@echo "all suites green"

# Syntax-check the wrapper and examples against a minimal oF stub.
#
# This CANNOT prove the wrapper builds -- the stub has already been wrong once,
# declaring an ofBuffer constructor oF 0.12.1 does not have, which passed here
# and failed on a real machine. It catches typos and argument-count errors
# before anyone opens Xcode. Green here means "no typos", not "this builds".
wrapper:
	@$(CXX) -std=c++17 -Wall -Wextra -Ilibs -Itests/stub -Isrc \
		-fsyntax-only src/ofx/ofxManifoldRenderer.cpp
	@for f in ofxManifoldEditor/src/views/*.cpp; do \
		$(CXX) -std=c++17 -Wall -Wextra -Ilibs -Itests/stub -Isrc \
			-IofxManifoldEditor/src -IofxManifoldEditor/src/views \
			-fsyntax-only $$f || exit 1; \
	done
	@for ex in example-basic example-parameter-morphing example-mapping example-trajectory example-blend example-spread example-smoothing example-regions example-editor example-osc; do \
		$(CXX) -std=c++17 -Wall -Wextra -Ilibs -Itests/stub -Isrc \
			-IofxManifoldEditor/src -IofxManifoldEditor/src/views -IofxManifoldPlayer/src \
			-I$$ex/src -fsyntax-only \
			$$ex/src/ofApp.cpp || exit 1; \
	done
	@echo "wrapper, editor views and examples: syntax ok (stub, not real oF)"
	@$(MAKE) --no-print-directory drawlog

# Every drawing call of a scripted editing session, recorded through a
# stand-in for openFrameworks that logs instead of drawing (tests/drawlog).
# Run as part of `make test` so the session keeps building and running as the
# editor changes. To check a change that should leave the screen alone --
# moving drawing code, say -- record before, record after, and compare:
#
#     make drawlog && cp build/drawlog.txt build/drawlog-before.txt
#     ...change...
#     make drawlog && cmp build/drawlog-before.txt build/drawlog.txt
#
# Slice 2f was checked this way: 29,461 calls over 30 frames, identical. It
# also caught a mistake the compiler could not: a rename that reached into
# the on-screen text "(unsaved)".
DRAWLOG_SRC := tests/drawlog/session.cpp example-editor/src/ofApp.cpp \
               src/ofx/ofxManifoldRenderer.cpp $(EDITOR_CPP) \
               $(wildcard ofxManifoldEditor/src/views/*.cpp)
# example-osc the same way (3B-1): the player drawn on the editor's views.
DRAWLOG_OSC_SRC := tests/drawlog/session_osc.cpp example-osc/src/ofApp.cpp \
               src/ofx/ofxManifoldRenderer.cpp $(EDITOR_CPP) \
               $(wildcard ofxManifoldPlayer/src/*.cpp) \
               $(wildcard ofxManifoldEditor/src/views/*.cpp)
drawlog: $(DRAWLOG_SRC) $(DRAWLOG_OSC_SRC) tests/drawlog/ofMain.h
	@mkdir -p $(BUILD)
	@$(CXX) -std=c++17 -O1 -w -Ilibs -Itests/drawlog -Isrc \
		-IofxManifoldEditor/src -IofxManifoldEditor/src/views \
		-Iexample-editor/src -o $(BUILD)/drawlog $(DRAWLOG_SRC)
	@./$(BUILD)/drawlog > $(BUILD)/drawlog.txt
	@python3 tests/check_drawlog.py $(BUILD)/drawlog.txt
	@$(CXX) -std=c++17 -O1 -w -Ilibs -Itests/drawlog -IofxManifoldEditor/src/views -o $(BUILD)/check_text \
		tests/drawlog/check_text.cpp ofxManifoldEditor/src/views/ofxManifoldEditorText.cpp
	@./$(BUILD)/check_text
	@echo "drawlog: $$(grep -c '^==== frame' $(BUILD)/drawlog.txt) frames, $$(wc -l < $(BUILD)/drawlog.txt) drawing calls recorded in $(BUILD)/drawlog.txt"
	@$(CXX) -std=c++17 -O1 -w -Ilibs -Itests/drawlog -Itests/stub -Isrc \
		-IofxManifoldEditor/src -IofxManifoldEditor/src/views -IofxManifoldPlayer/src \
		-Iexample-osc/src -o $(BUILD)/drawlog_osc $(DRAWLOG_OSC_SRC)
	@./$(BUILD)/drawlog_osc > $(BUILD)/drawlog_osc.txt
	@echo "drawlog: $$(grep -c '^==== frame' $(BUILD)/drawlog_osc.txt) frames, $$(wc -l < $(BUILD)/drawlog_osc.txt) drawing calls of example-osc in $(BUILD)/drawlog_osc.txt"

# The CI workflow must stay loadable by GitHub. Cheap, and it catches the
# YAML 1.1 'on' -> true trap that silently invalidates the whole file.
workflow:
	@python3 tests/check_workflow.py

# Every header must compile ALONE, as the first thing in a translation unit.
# A header that relies on a transitive include compiles for whoever wrote it
# and fails for the next person, on a compiler whose standard library happens
# to nest things differently. That is not a portability nicety here: the whole
# point of src/core is that a stranger can drop it into their own project.
headers:
	@mkdir -p $(BUILD)
	@for f in $(CORE) $(INTERP) $(MAPPING) $(IO) $(SOURCES) $(AUTHORING) $(EDITOR_H) $(EDITOR_CPP) $(PLAYER_H) $(PLAYER_CPP); do \
		if grep -qE '^[[:space:]]*#[[:space:]]*include.*ofMain\.h' $$f; then \
			echo "  $$f includes ofMain.h -- src/ofx is the only place that may"; \
			exit 1; \
		fi; \
	done
	@for h in $(CORE) $(INTERP) $(MAPPING) $(IO) $(SOURCES) $(AUTHORING); do \
		printf '#include "%s"\nint main(){return 0;}\n' "$$h" > $(BUILD)/solo.cpp; \
		$(CXX) $(CXXFLAGS) -I. -fsyntax-only $(BUILD)/solo.cpp \
			|| { echo "  $$h does not compile standalone"; exit 1; }; \
	done
	@for h in $(EDITOR_H); do \
		printf '#include "%s"\nint main(){return 0;}\n' "$$(basename $$h)" > $(BUILD)/solo.cpp; \
		$(CXX) $(CXXFLAGS) $(EDITOR_INC) -fsyntax-only $(BUILD)/solo.cpp \
			|| { echo "  $$h does not compile standalone"; exit 1; }; \
	done
	@for h in $(PLAYER_H); do \
		printf '#include "%s"\nint main(){return 0;}\n' "$$(basename $$h)" > $(BUILD)/solo.cpp; \
		$(CXX) $(CXXFLAGS) -Isrc -IofxManifoldPlayer/src -fsyntax-only $(BUILD)/solo.cpp \
			|| { echo "  $$h does not compile standalone"; exit 1; }; \
	done
	@python3 -c "import os,sys; \
u=open('src/ofxManifold.h').read(); \
m=[os.path.join(r,f).replace('src/','') for r,_,fs in os.walk('src') \
   for f in fs if f.endswith('.h') and f!='ofxManifold.h' \
   and os.path.join(r,f).replace('src/','') not in u]; \
print('  ofxManifold.h does not include: '+', '.join(m)) if m else None; \
sys.exit(1 if m else 0)"
	@echo "all headers self-contained and reachable from ofxManifold.h"

test-triangle: $(TRI_RUN) $(TRI_VEC)
	@./$(TRI_RUN) $(TRI_VEC)

test-manifold: $(MAN_RUN) $(MAN_VEC)
	@./$(MAN_RUN) $(MAN_VEC)

test-interpretation: $(INT_RUN) $(INT_VEC)
	@./$(INT_RUN) $(INT_VEC)

test-mapping: $(MAP_RUN) $(MAP_VEC)
	@./$(MAP_RUN) $(MAP_VEC)

test-serialize: $(SER_RUN) $(SER_VEC) $(SER_FIX)
	@./$(SER_RUN) $(SER_VEC) tests/fixtures

test-trajectory: $(TRJ_RUN) $(TRJ_VEC)
	@./$(TRJ_RUN) $(TRJ_VEC) tests/fixtures

test-smoother: $(SMO_RUN) $(SMO_VEC)
	@./$(SMO_RUN) $(SMO_VEC)

test-regions: $(REG_RUN) $(REG_VEC)
	@./$(REG_RUN) $(REG_VEC)

test-grids: $(GRD_RUN) $(GRD_VEC)
	@./$(GRD_RUN) $(GRD_VEC)

test-outputs: $(OUT_RUN) $(OUT_VEC)
	@./$(OUT_RUN) $(OUT_VEC) tests/fixtures

test-editor: $(EDI_RUN) $(EDI_VEC)
	@./$(EDI_RUN) $(EDI_VEC)

# Renaming (3B-6a-1): hand-written, not a vector suite -- what a rename must
# leave alone is spelled out beside each check.
test-names: $(NAM_RUN)
	@./$(NAM_RUN)

test-levels: $(LVL_RUN) $(LVL_VEC)
	@./$(LVL_RUN) $(LVL_VEC)

# ofxManifoldPlayer: OSC out (round 3B-1). The encoder against the reference
# (itself checked against python-osc where installed), the sender frame by
# frame, and -- osc-live -- the same over a real UDP socket on this machine.
PLAYER_CPP := $(wildcard ofxManifoldPlayer/src/*.cpp)
PLAYER_H   := $(wildcard ofxManifoldPlayer/src/*.h)

test-osc: $(OSC_RUN) $(OSC_VEC)
	@./$(OSC_RUN) $(OSC_VEC)

$(OSC_RUN): tests/run_osc.cpp $(PLAYER_CPP) $(PLAYER_H)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/run_osc.cpp $(PLAYER_CPP)

$(OSC_VEC): tests/ref/reference_osc.py
	@python3 tests/ref/reference_osc.py

# ofxManifoldPlayer's output smoother (3B-1): sequences, like test-smoother,
# and alongside the kernel's WeightSmoother on the same numbers.
test-smooth: $(SMOOTH_RUN) $(SMOOTH_VEC)
	@./$(SMOOTH_RUN) $(SMOOTH_VEC)

$(SMOOTH_RUN): tests/run_smooth.cpp $(PLAYER_CPP) $(PLAYER_H) $(INTERP)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/run_smooth.cpp $(PLAYER_CPP)

# Movement (3B-2): random walks, recordings, clocks, motion files.
test-motion: $(MOTION_RUN) $(MOTION_VEC)
	@./$(MOTION_RUN) $(MOTION_VEC)

$(MOTION_RUN): tests/run_motion.cpp $(SOURCES) $(IO) $(PLAYER_CPP) $(PLAYER_H)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/run_motion.cpp $(PLAYER_CPP)

$(MOTION_VEC): tests/ref/reference_motion.py
	@python3 tests/ref/reference_motion.py

# Points moved from outside (3B-2f): PointControl and the control file.
test-control: $(CONTROL_RUN) $(CONTROL_VEC)
	@./$(CONTROL_RUN) $(CONTROL_VEC)

$(CONTROL_RUN): tests/run_control.cpp $(IO) $(PLAYER_CPP) $(PLAYER_H)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/run_control.cpp $(PLAYER_CPP)

$(CONTROL_VEC): tests/ref/reference_control.py
	@python3 tests/ref/reference_control.py

# Following, and keeping apart (3B-2i).
test-follow: $(FOLLOW_RUN) $(FOLLOW_VEC)
	@./$(FOLLOW_RUN) $(FOLLOW_VEC)

$(FOLLOW_RUN): tests/run_follow.cpp $(PLAYER_H)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/run_follow.cpp

$(FOLLOW_VEC): tests/ref/reference_follow.py
	@python3 tests/ref/reference_follow.py

$(SMOOTH_VEC): tests/ref/reference_smooth.py
	@python3 tests/ref/reference_smooth.py

osc-live: $(BUILD)/osc_udp $(BUILD)/phase_udp $(BUILD)/control_udp
	@python3 tests/check_osc_udp.py
	@python3 tests/check_phase_udp.py
	@python3 tests/check_control_udp.py

# Points moved from outside over UDP (3B-2f): two real senders, answers back.
$(BUILD)/control_udp: tests/control_udp.cpp $(PLAYER_CPP) $(PLAYER_H)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/control_udp.cpp $(PLAYER_CPP)

# A stand-in for ofxScPhaseBridge over UDP (3B-2): /phase and /beat read as
# example-osc reads them, into a PhaseClock and a walk.
$(BUILD)/phase_udp: tests/phase_udp.cpp $(PLAYER_CPP) $(PLAYER_H) $(SOURCES)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -IofxManifoldPlayer/src -o $@ tests/phase_udp.cpp $(PLAYER_CPP)

$(BUILD)/osc_udp: tests/osc_udp.cpp $(PLAYER_CPP) $(PLAYER_H)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -o $@ tests/osc_udp.cpp $(PLAYER_CPP)

# Regenerate vectors from the Python references. Kept as a separate target so
# CI can assert the checked-in vectors match a fresh generation — a reference
# that drifts from its own output is worse than no reference.
vectors:
	@python3 tests/ref/reference.py
	@python3 tests/ref/reference_manifold.py
	@python3 tests/ref/reference_interpretation.py
	@python3 tests/ref/reference_mapping.py
	@python3 tests/ref/reference_serialize.py
	@python3 tests/ref/reference_trajectory.py
	@python3 tests/ref/reference_smoother.py
	@python3 tests/ref/reference_regions.py
	@python3 tests/ref/reference_grids.py
	@python3 tests/ref/reference_outputs.py
	@python3 tests/ref/reference_editor.py
	@python3 tests/ref/reference_levels.py
	@python3 tests/ref/reference_osc.py
	@python3 tests/ref/reference_smooth.py
	@python3 tests/ref/reference_motion.py
	@python3 tests/ref/reference_control.py
	@python3 tests/ref/reference_follow.py
	@python3 tests/ref/reference_music.py
	@python3 tests/ref/reference_room.py

# example-osc's SuperCollider patch (round 3B-2b). `sc`: its musical
# behaviours and its room's numbers (3B-3a), run in sclang without a server,
# against tests/vectors/music.vec and room.vec.
# `sc-live`: the whole patch on a server -- OSC in, synths read back; on a Mac
# it sounds, quietly, for about a second. Neither is part of `make test`:
# they need SuperCollider. sclang is looked for on the PATH, then in the app.
SCLANG ?= $(shell command -v sclang 2>/dev/null || echo /Applications/SuperCollider.app/Contents/MacOS/sclang)
MUSIC_VEC = tests/vectors/music.vec
$(MUSIC_VEC): tests/ref/reference_music.py
	@python3 tests/ref/reference_music.py
ROOM_VEC = tests/vectors/room.vec
$(ROOM_VEC): tests/ref/reference_room.py
	@python3 tests/ref/reference_room.py

sc: $(MUSIC_VEC) $(ROOM_VEC)
	@test -x "$(SCLANG)" || { echo "  sclang not found -- install SuperCollider, or make sc SCLANG=/path/to/sclang"; exit 1; }
	@out=$$(QT_QPA_PLATFORM=offscreen "$(SCLANG)" tests/sc/check_music.scd 2>&1); \
	  echo "$$out" | grep -E "^  (pass|FAIL)|GREEN|RED"; \
	  echo "$$out" | grep -q GREEN && \
	out=$$(QT_QPA_PLATFORM=offscreen "$(SCLANG)" tests/sc/check_room.scd 2>&1); \
	  echo "$$out" | grep -E "^  (pass|FAIL)|GREEN|RED"; \
	  echo "$$out" | grep -q GREEN

sc-live:
	@test -x "$(SCLANG)" || { echo "  sclang not found -- install SuperCollider, or make sc-live SCLANG=/path/to/sclang"; exit 1; }
	@out=$$(QT_QPA_PLATFORM=offscreen "$(SCLANG)" tests/sc/check_patch_live.scd 2>&1); \
	  echo "$$out" | grep -E "^  (pass|FAIL)|GREEN|RED"; \
	  echo "$$out" | grep -q GREEN && \
	out=$$(QT_QPA_PLATFORM=offscreen "$(SCLANG)" tests/sc/check_modes_live.scd 2>&1); \
	  echo "$$out" | grep -E "^  (pass|FAIL)|GREEN|RED"; \
	  echo "$$out" | grep -q GREEN && \
	out=$$(QT_QPA_PLATFORM=offscreen "$(SCLANG)" tests/sc/check_room_live.scd 2>&1); \
	  echo "$$out" | grep -E "^  (pass|FAIL)|GREEN|RED"; \
	  echo "$$out" | grep -q GREEN && \
	out=$$(QT_QPA_PLATFORM=offscreen "$(SCLANG)" tests/sc/check_speakers_live.scd 2>&1); \
	  echo "$$out" | grep -E "^  (pass|FAIL)|GREEN|RED"; \
	  echo "$$out" | grep -q GREEN

$(TRI_RUN): tests/run_vectors.cpp $(CORE)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_vectors.cpp

$(MAN_RUN): tests/run_manifold.cpp $(CORE)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_manifold.cpp

$(INT_RUN): tests/run_interpretation.cpp $(CORE) $(INTERP)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_interpretation.cpp

$(INT_VEC): tests/ref/reference_interpretation.py
	@python3 tests/ref/reference_interpretation.py

$(MAP_RUN): tests/run_mapping.cpp $(CORE) $(INTERP) $(MAPPING)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_mapping.cpp

$(MAP_VEC): tests/ref/reference_mapping.py
	@python3 tests/ref/reference_mapping.py

$(EDI_RUN): tests/run_editor.cpp $(CORE) $(MAPPING) $(IO) $(AUTHORING) $(EDITOR_H) $(EDITOR_CPP)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) $(EDITOR_INC) -o $@ tests/run_editor.cpp $(EDITOR_CPP)

$(EDI_VEC): tests/ref/reference_editor.py
	@python3 tests/ref/reference_editor.py

$(NAM_RUN): tests/run_names.cpp $(CORE) $(MAPPING) $(IO) $(AUTHORING) $(EDITOR_H) $(EDITOR_CPP) $(PLAYER_H) $(PLAYER_CPP)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) $(EDITOR_INC) -IofxManifoldPlayer/src -o $@ tests/run_names.cpp $(EDITOR_CPP) $(PLAYER_CPP)

$(OUT_RUN): tests/run_outputs.cpp $(CORE) $(MAPPING) $(IO)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_outputs.cpp

$(OUT_VEC): tests/ref/reference_outputs.py
	@python3 tests/ref/reference_outputs.py

$(LVL_RUN): tests/run_levels.cpp $(CORE) $(MAPPING) $(IO)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_levels.cpp

$(LVL_VEC): tests/ref/reference_levels.py
	@python3 tests/ref/reference_levels.py

$(GRD_RUN): tests/run_grids.cpp $(CORE) $(AUTHORING)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_grids.cpp

$(GRD_VEC): tests/ref/reference_grids.py
	@python3 tests/ref/reference_grids.py

$(REG_RUN): tests/run_regions.cpp $(CORE)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_regions.cpp

$(REG_VEC): tests/ref/reference_regions.py
	@python3 tests/ref/reference_regions.py

$(SMO_RUN): tests/run_smoother.cpp $(CORE) $(INTERP)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_smoother.cpp

$(SMO_VEC): tests/ref/reference_smoother.py
	@python3 tests/ref/reference_smoother.py
	@python3 tests/ref/reference_regions.py

$(TRJ_RUN): tests/run_trajectory.cpp $(CORE) $(MAPPING) $(IO) $(SOURCES)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_trajectory.cpp

$(TRJ_VEC): tests/ref/reference_trajectory.py
	@python3 tests/ref/reference_trajectory.py
	@python3 tests/ref/reference_smoother.py
	@python3 tests/ref/reference_regions.py

$(SER_RUN): tests/run_serialize.cpp $(CORE) $(MAPPING) $(IO)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/run_serialize.cpp

$(SER_VEC) $(SER_FIX): tests/ref/reference_serialize.py
	@python3 tests/ref/reference_serialize.py

$(TRI_VEC): tests/ref/reference.py
	@python3 tests/ref/reference.py

$(MAN_VEC): tests/ref/reference_manifold.py
	@python3 tests/ref/reference_manifold.py

# Not a conformance test: it asserts nothing and gates nothing. It prints
# numbers so a scaling decision can be made from evidence rather than
# intuition. See DECISIONS.md D-015.
# Every reference must produce the SAME file every time it runs.
#
# CI compares the committed vectors against a fresh generation, which catches a
# reference edited without regenerating. It also caught something this target
# now catches locally: a reference that was not deterministic. The grids
# reference seeded its search with Python's hash(), which is randomized per
# process, so every run wrote different trap points. Each set was valid and the
# C++ passed them, so `make test` stayed green on every machine -- and CI failed
# on every push, because no committed file could ever match. See D-021.
reproducible:
	@rm -rf $(BUILD)/repro && mkdir -p $(BUILD)/repro/a $(BUILD)/repro/b
	@for r in tests/ref/reference*.py; do python3 $$r >/dev/null || exit 1; done
	@cp tests/vectors/*.vec $(BUILD)/repro/a/
	@for r in tests/ref/reference*.py; do python3 $$r >/dev/null || exit 1; done
	@cp tests/vectors/*.vec $(BUILD)/repro/b/
	@fail=0; for f in $(BUILD)/repro/a/*.vec; do \
	  n=$$(basename $$f); \
	  if ! cmp -s $$f $(BUILD)/repro/b/$$n; then \
	    echo "  $$n differs between two runs of its reference: not deterministic"; \
	    fail=1; \
	  fi; \
	done; \
	if [ $$fail -ne 0 ]; then exit 1; fi
	@echo "  ok  every reference reproduces its vectors exactly"

# The editor's one door (DECISIONS.md D-024 D): snippets that must FAIL to
# compile, and a control that must compile. See tests/check_door.py.
# The suites as an arm64 Mac's compiler builds them: multiply-adds fused into
# one rounding. Values that are exactly zero in exact arithmetic -- a weight on
# a region's edge -- come out as +-1e-10 instead. CI on macOS arm64 found the
# levels runner treating those as real (round 3A-4); this reproduces it on an
# x86 Linux machine with clang. Not part of `make test`.
fma:
	@$(MAKE) --no-print-directory clean
	@$(MAKE) --no-print-directory test CXX=clang++ \
	  CXXFLAGS="-std=c++17 -O2 -Wall -Wextra -Wpedantic -Ilibs -mfma -ffp-contract=fast"
	@$(MAKE) --no-print-directory clean

door:
	@CXX="$(CXX)" CXXFLAGS="$(CXXFLAGS)" python3 tests/check_door.py

# Every key in the editor's key panel reaches the app: returned by keyId(),
# answered by keyPressed(). See tests/check_keys.py.
keys:
	@python3 tests/check_keys.py

# The editor window's layout at many window and text sizes: the key panel
# inside its room, nothing on top of anything, every key shown or counted.
# See tests/check_panel.cpp.
panel: $(BUILD)/check_panel
	@./$(BUILD)/check_panel

$(BUILD)/check_panel: tests/check_panel.cpp $(EDITOR_H) $(EDITOR_CPP) $(CORE)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -Ilibs -Isrc -IofxManifoldEditor/src -o $@ tests/check_panel.cpp $(EDITOR_CPP)

bench: $(BENCH)
	@./$(BENCH)

$(BENCH): tests/bench/bench_mesh.cpp $(CORE)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ tests/bench/bench_mesh.cpp

clean:
	@rm -rf $(BUILD)
