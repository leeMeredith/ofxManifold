#pragma once

// ofxManifold — umbrella header.
//
// Include this from an openFrameworks project. It pulls in the kernel, the
// interpretation and mapping layers, serialization, and the renderer.
//
// If you want the kernel WITHOUT openFrameworks -- in a command-line tool, a
// plugin, or a test harness -- include the individual headers under src/core
// instead. Nothing there includes ofMain.h, which is checked on every build by
// `make headers`.

#include "core/ofxManifoldTypes.h"
#include "core/ofxManifoldTriangle.h"
#include "core/ofxManifoldRegion.h"
#include "core/ofxManifold2D.h"
#include "core/ofxManifoldEvaluator.h"
#include "core/ofxManifoldLevels.h"

#include "interpretation/ofxManifoldCurves.h"
#include "interpretation/ofxManifoldSpread.h"
#include "interpretation/ofxManifoldBlend.h"
#include "interpretation/ofxManifoldInterpolate.h"
#include "interpretation/ofxManifoldSmoother.h"
#include "interpretation/ofxManifoldNegative.h"

#include "sources/ofxManifoldPointSource.h"
#include "sources/ofxManifoldTrajectory.h"
#include "sources/ofxManifoldMotion.h"

#include "authoring/ofxManifoldGrid.h"
#include "authoring/ofxManifoldRing.h"

#include "mapping/ofxManifoldMapping.h"
#include "mapping/ofxManifoldRig.h"
#include "mapping/ofxManifoldMap3D.h"
#include "mapping/ofxManifoldOwners.h"
#include "mapping/ofxManifoldReceived.h"

#include "io/ofxManifoldJSON.h"
#include "io/ofxManifoldSerialize.h"
#include "io/ofxManifoldSerialize3D.h"
#include "io/ofxManifoldSerializeMotion.h"

#include "ofx/ofxManifoldRenderer.h"
