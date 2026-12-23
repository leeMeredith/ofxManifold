// Round 3B-3a: the room on headphones -- the patch's own ~manifold[\speakerAt]
// and ~manifold[\hear] (the part between "// ---- room" and "// ---- end of
// room") against tests/vectors/room.vec, written by tests/ref/reference_room.py.
// No server.
//
//     sclang tests/sc/check_room.scd         (make sc runs it)
//
// Prints a line per vector and "N/N GREEN" or "RED", then exits.

(
var root = thisProcess.nowExecutingPath.dirname.dirname.dirname;
var patch = File.readAllString(root +/+ "example-osc/supercollider/manifold-receive.scd");
var vec = File.readAllString(root +/+ "tests/vectors/room.vec");
var from = patch.find("// ---- room"), to = patch.find("// ---- end of room");
var pass = 0, fail = 0;
var close = { |a, b| (a - b).abs <= (1e-4 * b.abs.max(1)) };
// An angle: the same direction, whichever way round it is said.
var sameAngle = { |a, b| (a - b).wrap(-pi, pi).abs <= 1e-4 };
var keys = [\az, \el, \dist, \gain, \delayL, \delayR, \gainL, \gainR, \shelfL, \shelfR,
            \notch, \air, \wet];
var check = { |name, ok, why|
    if (ok) { pass = pass + 1; "  pass  %".format(name).postln }
    { fail = fail + 1; "  FAIL  % -- %".format(name, why).postln };
};

// "1: 0.5 0 ; 2: 1 1" as a Dictionary, number -> levels.
var parsePts = { |text|
    var d = Dictionary.new;
    text.split($;).do { |chunk|
        var kv = chunk.split($:);
        if (kv.size == 2) {
            d[kv[0].stripWhiteSpace.asInteger] = kv[1].split($ ).reject(_.isEmpty).collect(_.asFloat);
        };
    };
    d
};

~manifold = ();
patch[from..(to - 1)].interpret;

vec.split($\n).do { |line|
    if (line.beginsWith("HEAR ")) {
        var parts = line.split($|);
        var head = parts[0].split($ ).reject(_.isEmpty);
        var heights = parts[1].split($ ).reject(_.isEmpty).collect(_.asFloat);
        var rest = parts[2].split($ ).reject(_.isEmpty);
        var ex = rest.detectIndex { |w| w == "EXPECT" };
        var size = rest[0..2].collect(_.asFloat), facing = rest[3].asFloat;
        var want = rest[(ex + 1)..].collect(_.asFloat);
        var o = (placed: head[2] == "1", x: head[3].asFloat, y: head[4].asFloat,
                 z: head[5].asFloat);
        var got = ~manifold[\hear].(~manifold[\speakerAt].(o, heights, size), facing);
        var why = "";
        keys.do { |k, i|
            var ok = if (k == \az) { sameAngle.(got[k], want[i]) } { close.(got[k], want[i]) };
            if (ok.not and: { why.isEmpty }) { why = "% is %, want %".format(k, got[k], want[i]) };
        };
        check.(head[1], why.isEmpty, why);
    };
    // One source (3B-3c): the shares, a source's place and pan, an angle
    // unwrapped.
    if (line.beginsWith("SHARES ")) {
        var parts = line.split($|);
        var head = parts[0].split($ ).reject(_.isEmpty);
        var pts = parsePts.(parts[1]);
        var lastText = parts[2].stripWhiteSpace.drop(4).stripWhiteSpace;
        var last = if (lastText == "-") { nil } { parsePts.(lastText) };
        var want = parsePts.(parts[3].stripWhiteSpace.drop(7));
        var got, why = "";
        ~manifold[\points] = head[2].asSymbol;
        ~manifold[\players] = head[3].asInteger;
        got = ~manifold[\shares].(
            ~manifold[\playersOf].(pts.keys.asArray.collect { |k| (number: k, levels: pts[k]) }),
            head[4].asInteger, last);
        if (got.keys != want.keys) { why = "points % want %".format(got.keys.asArray.sort, want.keys.asArray.sort) };
        want.keysValuesDo { |k, v|
            if (why.isEmpty and: { got[k].notNil }) {
                v.do { |x, i| if (why.isEmpty and: { close.(got[k][i], x).not }) {
                    why = "point % output %: % want %".format(k, i, got[k][i], x) } };
            };
        };
        check.("shares / " ++ head[1], why.isEmpty, why);
    };
    if (line.beginsWith("SOURCE ")) {
        var parts = line.split($|);
        var head = parts[0].split($ ).reject(_.isEmpty);
        var heights = parts[1].split($ ).reject(_.isEmpty).collect(_.asFloat);
        var rest = parts[2].split($ ).reject(_.isEmpty);
        var ex = rest.detectIndex { |w| w == "EXPECT" };
        var size = rest[0..2].collect(_.asFloat);
        var want = rest[(ex + 1)..].collect(_.asFloat);
        var p = (number: 1, at: if (head[2] == "none") { nil } { head[2..4].collect(_.asFloat) });
        var got = ~manifold[\sourceAt].(p, heights, size);
        var have = [got[\at][\right], got[\at][\ahead], got[\at][\up],
                    if (got[\at][\inside]) { 1 } { 0 }, got[\pan]];
        var why = "";
        have.do { |x, i| if (why.isEmpty and: { close.(x, want[i]).not }) {
            why = "item % is %, want %".format(i, x, want[i]) } };
        check.("source / " ++ head[1], why.isEmpty, why);
    };
    if (line.beginsWith("UNWRAP ")) {
        var parts = line.split($|);
        var head = parts[0].split($ ).reject(_.isEmpty);
        var azs = parts[1].split($ ).reject(_.isEmpty).collect(_.asFloat);
        var want = parts[2].stripWhiteSpace.drop(7).split($ ).reject(_.isEmpty).collect(_.asFloat);
        var last, why = "";
        azs.do { |az, i|
            last = ~manifold[\unwrap].(last, az);
            if (why.isEmpty and: { close.(last, want[i]).not }) {
                why = "step % is %, want %".format(i, last, want[i]) };
        };
        check.("unwrap / " ++ head[1], why.isEmpty, why);
    };
};
"%/% %".format(pass, pass + fail, if (fail == 0) { "GREEN" } { "RED" }).postln;
0.exit;
)
