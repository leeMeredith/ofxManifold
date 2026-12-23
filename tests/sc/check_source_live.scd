// Round 3B-3c: one sound source against the map, heard -- the patch run whole
// on a server, a click played into a voice's bus, the two headphone channels
// recorded and measured. The voices are paused (their groups run false), so
// only the click sounds; it enters where a voice's output does, so it takes
// the same road as the voices' own sound: in THE MAP to the speaker of that
// output, in ONE SOURCE through each point's share of it to that point's place.
//
//   with the point on a speaker, THE MAP and ONE SOURCE the same in both ears,
//   level and delay (in the head and in stereo); the point left, right, ahead,
//   behind; going outward quieter, with no step; two points, one left and one
//   right, each on its side; silence off the regions; a map with an output
//   count never seen before sounding in ONE SOURCE from its first position,
//   the server missing no SynthDef; no jump round the front when a source
//   passes behind, in the head and in the ATK when installed; a source that is
//   not one warned of, the map kept; after each case, nothing left playing
//   and no bus unfreed (the synths and buses the server has, against those the
//   patch knows).
//
//     sclang tests/sc/check_source_live.scd     (make sc-live runs it)
//
// Boots the default server: on a Mac, your sound card -- a few quiet clicks.
// Prints "N/N GREEN" or "RED", then exits. Lines starting REPORT are measured
// numbers that are not checks (the point halfway between two speakers).

(
var root = thisProcess.nowExecutingPath.dirname.dirname.dirname;
var patchText = File.readAllString(root +/+ "example-osc/supercollider/manifold-receive.scd");
var atkModes = root +/+ "example-osc/supercollider/extras/atk/manifold-atk-modes.scd";
var atkThere = \Atk.asClass.notNil and: { \FoaDecoderKernel.asClass.notNil }
    and: { \FoaPanB.asClass.notNil }
    and: { File.exists(\Atk.asClass.userKernelDir +/+ "FOA" +/+ "decoders" +/+ "cipic") };
var me = NetAddr.localAddr;
var pass = 0, fail = 0;
var check = { |name, ok, why|
    if (ok) { pass = pass + 1; "  pass  %".format(name).postln }
    { fail = fail + 1; "  FAIL  % -- %".format(name, why ? "").postln };
};
// name, level, placed, x, y, z: on the middle of three levels (the ears').
var outs = [
    ["left", 1, 1, 0.1, 0.5, 0.25], ["right", 1, 1, 0.9, 0.5, 0.25],
    ["ahead", 1, 1, 0.5, 0.9, 0.25], ["behind", 1, 1, 0.5, 0.1, 0.25],
    ["mix", -1, 0, 0.0, 0.0, 0.0]];
// A bogus source in the file's own line: the boot warns and keeps the map.
// (the first of the two lines that say it: the setting, not the boot check's own)
var line = "~manifold[\\source] = \\map;", at0 = patchText.find(line);
var bogus = patchText[..(at0 - 1)] ++ "~manifold[\\source] = \\bogus;" ++ patchText[(at0 + line.size)..];
var missing = List.new, anyFail = 0;
var said = List.new, was;
bogus.interpret;
// Said when the patch boots, not before: the server is not up yet.
was = ~manifold[\noSource];
~manifold[\noSource] = { |name| said.add(name); was.(name) };
OSCFunc({ |msg|
    anyFail = anyFail + 1;
    if (msg.asString.find("not found").notNil) { missing.add(msg) };
}, '/fail', s.addr);

fork({
    var m, m2, sr, timeout = 0, click, at, rec, setPts, level, tally, spy, roll, roll2;
    var one = { ~manifold[\choose].("check: one source", (source: \one)) };
    var mapIt = { ~manifold[\choose].("check: the map", (source: \map)) };
    var ratio = { |a, b| a / b.max(1e-9) };
    var near = { |a, b, tol| (ratio.(a, b) - 1).abs < tol };
    var send = { |prefix, rest| me.sendMsg(*([prefix] ++ rest)) };
    while { (s.serverRunning.not or: { ~manifold[\hello].isNil }) and: { timeout < 100 } } {
        0.2.wait; timeout = timeout + 1;
    };
    1.wait;
    sr = s.sampleRate;
    "REPORT device: % at % Hz".format(s.options.device ? "the default", sr).postln;
    check.("a_wrong_source_in_the_file_warns_and_keeps_the_map",
        said.asArray == [\bogus] and: { ~manifold[\source] == \map }, "said % source %".format(said, ~manifold[\source]));
    SynthDef(\srcCheckClick, { |out| Out.ar(out, Impulse.ar(0) * Line.kr(1, 1, 0.05, doneAction: 2)) }).add;
    SynthDef(\srcCheckRecord, { |buf| RecordBuf.ar(In.ar(0, 2), buf, loop: 0, doneAction: 2) }).add;
    s.sync;
    roll = Routine { loop { me.sendMsg("/manifold/map", "/manifold/check", 0, outs.size, 5, 1); 1.wait } }.play(SystemClock);
    0.5.wait;
    send.("/manifold/check/outputs", [outs.size] ++ outs.collect { |o, i| [o[0], i] }.flatten);
    0.3.wait;
    send.("/manifold/check/shape", [3, 0.0, 0.25, 0.5, outs.size]
        ++ outs.collect { |o, i| [o[0], i, o[1], if (o[1] >= 0) { 1 } { 0 }, o[2], o[3], o[4], o[5]] }.flatten);
    0.5.wait;
    m = ~manifold[\maps]["/manifold/check"];
    check.("map_playing_speakers_for_each_output", m.notNil and: { m[\speakers].size == outs.size },
        "map % speakers %".format(m.notNil, m !? { m[\speakers].size }));
    if (m.isNil) { "0/1 RED".postln; 0.exit };
    ~manifold[\choose].("check: dry", (reverb: 0));
    ~manifold[\voicesGroup].run(false);
    0.3.wait;

    // One click (or several at once) into voices' buses; the headphones
    // recorded. (onset in samples, peak) for each ear.
    click = { |mm, ks, long = 0.3|
        var buf = Buffer.alloc(s, (sr * long).asInteger, 2), data, l, r, onset, peak;
        s.sync;
        Synth.tail(s, \srcCheckRecord, [buf: buf]);
        0.01.wait;
        ks.do { |k| Synth.head(~manifold[\gatherGroup], \srcCheckClick, [out: mm[\buses][k]]) };
        (long + 0.1).wait;
        buf.loadToFloatArray(action: { |a| data = a });
        while { data.isNil } { 0.05.wait };
        buf.free;
        l = data[0, 2..]; r = data[1, 3..];
        peak = max(l.abs.maxItem, r.abs.maxItem);
        onset = { |x| x.detectIndex { |v| v.abs > (0.1 * peak) } ? inf };
        (onsetL: onset.(l), onsetR: onset.(r), peakL: l.abs.maxItem, peakR: r.abs.maxItem)
    };
    // The headphones with nothing clicked: whatever the voices play.
    rec = { |long = 0.3|
        var buf = Buffer.alloc(s, (sr * long).asInteger, 2), data;
        s.sync;
        Synth.tail(s, \srcCheckRecord, [buf: buf]);
        (long + 0.1).wait;
        buf.loadToFloatArray(action: { |a| data = a });
        while { data.isNil } { 0.05.wait };
        buf.free;
        max(data[0, 2..].abs.maxItem, data[1, 3..].abs.maxItem)
    };
    at = { |name| outs.detectIndex { |o| o[0] == name } };
    // A point's levels (one-hot at output k, or given), and its position.
    level = { |k, v = 1.0| outs.size.collect { |i| if (i == k) { v } { 0.0 } } };
    setPts = { |prefix, n, levels, xyz|
        send.(if (n == 1) { prefix ++ "/levels" } { prefix ++ "/point/" ++ n ++ "/levels" }, levels);
        if (xyz.notNil) {
            send.(if (n == 1) { prefix ++ "/position" } { prefix ++ "/point/" ++ n ++ "/position" }, xyz);
        };
    };
    // What the server has, against what the patch knows: synths, then audio
    // bus channels in use.
    tally = { |name|
        var wantSynths = 1 + (if (~manifold[\atkDecoder].notNil) { 1 } { 0 });
        var wantBuses = 2 + (if (~manifold[\atkBus].notNil) { 4 } { 0 });
        var gotSynths, gotBuses;
        1.6.wait;
        ~manifold[\maps].do { |mm|
            wantSynths = wantSynths + mm[\voices].size + mm[\speakers].size
                + mm[\sources].sum { |src| src[\gathers].size + 1 };
            wantBuses = wantBuses + mm[\buses].size + mm[\sources].size;
        };
        gotSynths = s.numSynths;
        gotBuses = s.audioBusAllocator.blocks.sum { |b| b.size };
        check.("nothing_left / %".format(name), gotSynths == wantSynths and: { gotBuses == wantBuses },
            "synths % want %, buses % want %".format(gotSynths, wantSynths, gotBuses, wantBuses));
    };
    tally.("a map of speakers");

    // ---- on a speaker: THE MAP and ONE SOURCE the same ----
    ["head", "stereo"].do { |room|
        ~manifold[\choose].("check: %".format(room), (room: room.asSymbol));
        ["left", "right", "behind", "ahead"].do { |name|
            var k = at.(name), o = outs[k], map, one1, why = "";
            mapIt.();
            0.3.wait;
            setPts.("/manifold/check", 1, level.(k), o[3..5]);
            0.3.wait;
            map = click.(m, [k]);
            one.();
            0.5.wait;
            one1 = click.(m, [k]);
            // The delay between the ears: a click's own start moves by whole
            // blocks from one to the next.
            if ((map[\onsetL] - map[\onsetR]) != (one1[\onsetL] - one1[\onsetR])) {
                why = "delay: map % % one % %".format(map[\onsetL], map[\onsetR], one1[\onsetL], one1[\onsetR]) };
            if (near.(one1[\peakL], map[\peakL], 0.02).not or: { near.(one1[\peakR], map[\peakR], 0.02).not }) {
                why = why + "level: map % % one % %".format(map[\peakL], map[\peakR], one1[\peakL], one1[\peakR]) };
            check.("on_a_speaker_the_same / % / %".format(room, name), why.isEmpty, why);
            "REPORT on a speaker, %, %: map L % R % onset % %; one L % R % onset % %".format(room, name,
                map[\peakL], map[\peakR], map[\onsetL], map[\onsetR],
                one1[\peakL], one1[\peakR], one1[\onsetL], one1[\onsetR]).postln;
        };
    };
    ~manifold[\choose].("check: head", (room: \head));
    mapIt.();
    0.3.wait;

    // ---- halfway between two speakers (measured, not judged) ----
    {
        var a = at.("left"), b = at.("ahead"), map, one1;
        setPts.("/manifold/check", 1, outs.size.collect { |i| if (i == a or: { i == b }) { 0.5 } { 0.0 } },
            [(outs[a][3] + outs[b][3]) / 2, (outs[a][4] + outs[b][4]) / 2, 0.25]);
        0.3.wait;
        map = click.(m, [a, b]);
        one.();
        0.5.wait;
        one1 = click.(m, [a, b]);
        "REPORT halfway between left and ahead, head: THE MAP L % R % onset % % samples; ONE SOURCE L % R % onset % % samples".format(
            map[\peakL], map[\peakR], map[\onsetL], map[\onsetR],
            one1[\peakL], one1[\peakR], one1[\onsetL], one1[\onsetR]).postln;
        ~manifold[\choose].("check: stereo", (room: \stereo));
        0.5.wait;
        one1 = click.(m, [a, b]);
        mapIt.();
        0.5.wait;
        map = click.(m, [a, b]);
        "REPORT halfway between left and ahead, stereo: THE MAP L % R % onset % %; ONE SOURCE L % R % onset % %".format(
            map[\peakL], map[\peakR], map[\onsetL], map[\onsetR],
            one1[\peakL], one1[\peakR], one1[\onsetL], one1[\onsetR]).postln;
        ~manifold[\choose].("check: head", (room: \head));
        one.();
        0.5.wait;
    }.value;

    // ---- the point left, right, ahead, behind ----
    {
        var k = at.("left"), left, right, ahead, behind, why;
        var go = { |x, y| setPts.("/manifold/check", 1, level.(k), [x, y, 0.25]); 0.5.wait; click.(m, [k]) };
        var itd = ~manifold[\hear].(~manifold[\speakerAt].((placed: true, x: 0.1, y: 0.5, z: 0.25),
            m[\shape][\heights], ~manifold[\roomSize]), 0);
        itd = itd[\delayR].max(itd[\delayL]) * sr;
        left = go.(0.1, 0.5); right = go.(0.9, 0.5); ahead = go.(0.5, 0.9); behind = go.(0.5, 0.1);
        check.("one_left_first_and_loudest_on_the_left",
            ((left[\onsetR] - left[\onsetL]) - itd).abs <= 3 and: { left[\peakL] > (left[\peakR] * 1.5) }, left.asString);
        check.("one_right_first_and_loudest_on_the_right",
            ((right[\onsetL] - right[\onsetR]) - itd).abs <= 3 and: { right[\peakR] > (right[\peakL] * 1.5) }, right.asString);
        check.("one_ahead_the_same_in_both_ears",
            (ahead[\onsetL] - ahead[\onsetR]).abs <= 1 and: { near.(ahead[\peakL], ahead[\peakR], 0.05) }, ahead.asString);
        check.("one_behind_even_and_duller_than_ahead",
            (behind[\onsetL] - behind[\onsetR]).abs <= 1 and: { behind[\peakL] < (ahead[\peakL] * 0.95) },
            "behind %, ahead %".format(behind, ahead));

        // ---- going outward: quieter, no step ----
        why = "";
        {
            var xs = [0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2], series = List.new, ratios = List.new;
            xs.do { |x| series.add(go.(x, 0.5)[\peakR]) };
            // Each step quieter, none by more than a quarter, and the fall easing
            // smoothly (a distance's 1/d), not jumping.
            series.doAdjacentPairs { |a, b| ratios.add(b / a) };
            ratios.do { |r, i|
                if (why.isEmpty and: { r >= 1 or: { r < 0.75 } }) { why = "ratio % at step %".format(r, i) };
                if (why.isEmpty and: { i > 0 and: { (r - ratios[i - 1]).abs > 0.1 } }) {
                    why = "ratio % then % at step %".format(ratios[i - 1], r, i) };
            };
            check.("one_moving_outward_quieter_with_no_step", why.isEmpty, why ++ " in " ++ series.asString);
        }.value;
    }.value;

    // ---- two points: each on its side; the shares on the server ----
    {
        var k0 = at.("left"), k1 = at.("right"), l, r, got = Array.newClear(2), shared;
        setPts.("/manifold/check", 1, level.(k0), [0.1, 0.5, 0.25]);
        setPts.("/manifold/check", 2, level.(k1), [0.9, 0.5, 0.25]);
        0.6.wait;
        check.("two_points_two_sources", m[\sources].size == 2, m[\sources].keys.asString);
        l = click.(m, [k0]); r = click.(m, [k1]);
        check.("two_points_one_left_heard_on_the_left", l[\peakL] > (l[\peakR] * 1.5), l.asString);
        check.("two_points_one_right_heard_on_the_right", r[\peakR] > (r[\peakL] * 1.5), r.asString);
        tally.("two points");
        // Both on one output: half each, on the server's own synths.
        setPts.("/manifold/check", 1, level.(k0), nil);
        setPts.("/manifold/check", 2, level.(k0), nil);
        0.6.wait;
        m[\sources][1][\gathers][k0].get(\share, { |x| got[0] = x });
        m[\sources][2][\gathers][k0].get(\share, { |x| got[1] = x });
        0.3.wait;
        check.("two_points_on_one_output_half_each", got.every { |x| x.notNil and: { (x - 0.5).abs < 1e-4 } }, got.asString);
        // Nobody sounding keeps the last shares.
        setPts.("/manifold/check", 1, level.(k0, 0), nil);
        setPts.("/manifold/check", 2, level.(k0, 0), nil);
        0.6.wait;
        m[\sources][1][\gathers][k0].get(\share, { |x| got[0] = x });
        0.3.wait;
        check.("none_sounding_keeps_the_last_shares", got[0].notNil and: { (got[0] - 0.5).abs < 1e-4 }, got.asString);
        // The second point leaves.
        send.("/manifold/check/points", [1, 1, "p1", ""]);
        0.6.wait;
        check.("point_removed_its_source_goes", m[\sources].keys.asArray == [1], m[\sources].keys.asString);
        tally.("a point removed");
    }.value;

    // ---- carrier: only the players have sources ----
    ~manifold[\choose].("check: carrier", (points: \carrier, players: 1));
    setPts.("/manifold/check", 1, level.(0), [0.1, 0.5, 0.25]);
    setPts.("/manifold/check", 2, level.(1), [0.9, 0.5, 0.25]);
    0.6.wait;
    check.("carrier_only_the_player_has_a_source", m[\sources].keys.asArray == [1], m[\sources].keys.asString);
    ~manifold[\choose].("check: two play", (points: \carrier, players: 2));
    0.6.wait;
    check.("carrier_two_play_two_sources", m[\sources].keys.asArray.sort == [1, 2], m[\sources].keys.asString);
    ~manifold[\choose].("check: together", (points: \together, players: 1));
    send.("/manifold/check/points", [1, 1, "p1", ""]);
    0.6.wait;
    tally.("carrier and back");

    // ---- silence off the regions, and the voices heard whole ----
    ~manifold[\voicesGroup].run(true);
    {
        var map, one1, sound;
        setPts.("/manifold/check", 1, level.(0, 0.0), [0.1, 0.5, 0.25]);
        mapIt.();
        0.6.wait;
        map = rec.();
        one.();
        0.6.wait;
        one1 = rec.();
        check.("silent_off_the_regions_both", max(map, one1) < 1e-4, "map % one %".format(map, one1));
        setPts.("/manifold/check", 1, level.(0, 1.0), [0.1, 0.5, 0.25]);
        0.8.wait;
        sound = rec.();
        check.("the_voices_through_the_source_sound", sound > 1e-3, sound.asString);
        setPts.("/manifold/check", 1, level.(0, 0.0), nil);
        0.6.wait;
        check.("silent_again", rec.() < 1e-4, "");
    }.value;
    ~manifold[\voicesGroup].run(false);

    // ---- the map and the source: the voices are never rebuilt ----
    {
        var ids = m[\voices].collect(_.nodeID), same;
        4.do { mapIt.(); 0.3.wait; one.(); 0.3.wait };
        same = m[\voices].collect(_.nodeID) == ids;
        check.("map_to_one_and_back_leaves_the_voices", same, "voices rebuilt");
        mapIt.();
        0.4.wait;
        check.("the_map_has_its_speakers_no_sources", m[\speakers].size == outs.size and: { m[\sources].isEmpty },
            "% speakers, % sources".format(m[\speakers].size, m[\sources].size));
        tally.("map to source and back, four times");
        one.();
        0.4.wait;
        check.("one_has_sources_no_speakers", m[\speakers].isEmpty and: { m[\sources].size == 1 },
            "% speakers, % sources".format(m[\speakers].size, m[\sources].size));
        tally.("one source");
    }.value;

    // ---- a source that is not one ----
    ~manifold[\choose].("check: a source not here", (source: \elsewhere));
    0.5.wait;
    check.("a_wrong_source_chosen_warns_and_keeps_the_map", ~manifold[\source] == \map
        and: { m[\speakers].size == outs.size and: { m[\sources].isEmpty } }, ~manifold[\source].asString);
    check.("the_summary_names_the_source", ~manifold[\summary].().contains("source"), ~manifold[\summary].());
    one.();
    0.4.wait;

    // ---- the angle: no jump round the front ----
    spy = { |name, room, place|
        var az = List.new, was = place, why = "";
        ~manifold[\rooms][room][\place] = { |sp, pan, at, h| az.add(h[\az]); was.(sp, pan, at, h) };
        ~manifold[\choose].("check: %".format(name), (room: room));
        0.4.wait;
        az.clear;
        // Behind and to the left, then behind and to the right, and back.
        [[0.45, 0.1], [0.55, 0.1], [0.45, 0.1], [0.55, 0.1]].do { |xy|
            setPts.("/manifold/check", 1, level.(0), [xy[0], xy[1], 0.25]);
            0.3.wait;
        };
        ~manifold[\rooms][room][\place] = was;
        az.doAdjacentPairs { |a, b| if (why.isEmpty and: { (b - a).abs > 1.0 }) { why = "% then %".format(a, b) } };
        check.("no_jump_round_the_front / %".format(name), why.isEmpty and: { az.minItem < -3.2 or: { az.maxItem > 3.2 } },
            why ++ " " ++ az.asString);
    };
    spy.("a head", \head, ~manifold[\rooms][\head][\place]);
    ~manifold[\rooms][\spy] = (says: { "a spy" },
        speaker: { |b| Synth(\manifoldStereo, [in: b], ~manifold[\speakersGroup]) },
        place: { |sp, pan| sp.set(\pan, pan) });
    spy.("a room added", \spy, ~manifold[\rooms][\spy][\place]);
    ~manifold[\choose].("check: head", (room: \head));
    ~manifold[\rooms].removeAt(\spy);
    setPts.("/manifold/check", 1, level.(0), [0.1, 0.5, 0.25]);
    0.4.wait;
    tally.("rooms changed");

    // ---- a map with an output count not seen before, in ONE SOURCE ----
    {
        var outs2 = ["a", "b", "c", "d", "e", "f", "g"], c, k = 0, n2 = outs2.size;
        missing.clear;
        roll2 = Routine { loop { me.sendMsg("/manifold/map", "/manifold/other", 0, n2, 5, 1); 1.wait } }.play(SystemClock);
        0.5.wait;
        send.("/manifold/other/outputs", [n2] ++ outs2.collect { |o, i| [o, i] }.flatten);
        send.("/manifold/other/shape", [1, 0.25, n2] ++ outs2.collect { |o, i|
            [o, i, 0, 1, 1, 0.1 + (0.1 * i), 0.5, 0.25] }.flatten);
        send.("/manifold/other/position", [0.9, 0.5, 0.25]);
        send.("/manifold/other/levels", n2.collect { |i| if (i == k) { 1.0 } { 0.0 } });
        0.8.wait;
        m2 = ~manifold[\maps]["/manifold/other"];
        check.("new_count_map_has_a_source", m2.notNil and: { m2[\voices].size == n2 }
            and: { m2[\sources].size == 1 and: { m2[\sources][1][\gathers].size == n2 } },
            "sources %".format(m2 !? { m2[\sources].size }));
        if (m2.notNil) {
            ~manifold[\voicesGroup].run(false);
            c = click.(m2, [k]);
            check.("new_count_map_sounds_from_its_first_position",
                c[\peakR] > (c[\peakL] * 1.5) and: { c[\onsetR] < c[\onsetL] }, c.asString);
        };
        check.("no_synthdef_missing", missing.isEmpty, missing.asString);
        "REPORT /fail messages from the server this run: %, SynthDef not found: %".format(anyFail, missing.size).postln;
        tally.("a second map, seven outputs");
        // The map goes: its sources and buses with it.
        roll2.stop;
        ~manifold[\drop].("/manifold/other");
        0.3.wait;
        check.("map_gone", ~manifold[\maps]["/manifold/other"].isNil, "still there");
        tally.("a map gone");
    }.value;

    // ---- the map rebuilt, retuned ----
    send.("/manifold/check/outputs", [4] ++ ["left", "right", "ahead", "behind"].collect { |o, i| [o, i] }.flatten);
    0.6.wait;
    check.("rebuilt_with_sources", m[\voices].size == 4 and: { m[\sources].size == 1
        and: { m[\sources][1][\gathers].size == 4 } }, m[\voices].size.asString);
    tally.("a map rebuilt");
    send.("/manifold/check/shape", [2, 0.0, 0.25, 4, "left", 0, 0, 1, 1, 0.1, 0.5, 0.0,
        "right", 1, 1, 1, 1, 0.9, 0.5, 0.25, "ahead", 2, 0, 1, 1, 0.5, 0.9, 0.0, "behind", 3, 1, 1, 1, 0.5, 0.1, 0.25]);
    0.6.wait;
    tally.("a map retuned");
    ~manifold[\choose].("check: sound", (sound: \noise));
    0.6.wait;
    ~manifold[\choose].("check: sound back", (sound: \tone));
    0.6.wait;
    tally.("the sound changed twice");

    // ---- the ATK, when installed: no jump round the front ----
    if (atkThere) {
        var text = File.readAllString(atkModes);
        var from = text.find("(\nvar here = thisProcess.nowExecutingPath");
        var start = text.copyRange(from, text.find("\n)\n", offset: from) + 2);
        start.replace("thisProcess.nowExecutingPath", atkModes.asCompileString).interpret;
        timeout = 0;
        while { ~manifold[\rooms][\atk].isNil and: { timeout < 100 } } { 0.2.wait; timeout = timeout + 1 };
        0.5.wait;
        if (~manifold[\rooms][\atk].notNil) {
            setPts.("/manifold/check", 1, level.(0), [0.1, 0.5, 0.25]);
            spy.("the ATK", \atk, ~manifold[\rooms][\atk][\place]);
            tally.("the ATK, one source");
            // On a speaker, THE MAP and ONE SOURCE the same here too.
            {
                var k = at.("left"), map, one1, again;
                ~manifold[\choose].("check: the ATK", (room: \atk, source: \map));
                setPts.("/manifold/check", 1, level.(k), outs[k][3..5]);
                0.8.wait;
                map = click.(m, [k]);
                again = click.(m, [k]);
                one.();
                0.8.wait;
                one1 = click.(m, [k]);
                // The ATK's ears are a long convolution: the same click twice
                // does not land twice alike, so THE MAP against itself sets
                // how near ONE SOURCE has to be -- the near ear within 5%, the
                // far ear within 15% and the map's own spread.
                "REPORT the ATK on a speaker: map % ; map again % ; one %".format(map, again, one1).postln;
                check.("atk_on_a_speaker_the_same",
                    near.(one1[\peakL], map[\peakL], 0.05)
                    and: { (ratio.(one1[\peakR], map[\peakR]) - 1).abs < (0.15 + (ratio.(again[\peakR], map[\peakR]) - 1).abs) },
                    "map % again % one %".format(map, again, one1));
            }.value;
            ~manifold[\rooms][\atk][\free].();
            0.5.wait;
            tally.("the ATK let go");
        };
    } { "  (the ATK is not installed: its room not checked)".postln };

    // ---- cmd-period, and the patch started again ----
    ~manifold[\choose].("check: head, one", (room: \head, source: \one));
    0.5.wait;
    {
        var before = m[\sources].size;
        CmdPeriod.run;
        1.6.wait;
        check.("cmd_period_nothing_playing", s.numSynths == 0, "% synths".format(s.numSynths));
        "REPORT after cmd-period: % sources were playing; buses in use %".format(before,
            s.audioBusAllocator.blocks.sum { |b| b.size }).postln;
        patchText.interpret;
        timeout = 0;
        while { (~manifold[\staged] != true) and: { timeout < 100 } } { 0.2.wait; timeout = timeout + 1 };
        // cmd-period clears the clocks, the app's roll call with them: the app says
        // it again.
        roll = Routine { loop { me.sendMsg("/manifold/map", "/manifold/check", 0, outs.size, 5, 1); 1.wait } }.play(SystemClock);
        timeout = 0;
        while { ~manifold[\maps]["/manifold/check"].isNil and: { timeout < 100 } } { 0.2.wait; timeout = timeout + 1 };
        ~manifold[\choose].("check: one", (source: \one));
        send.("/manifold/check/outputs", [outs.size] ++ outs.collect { |o, i| [o[0], i] }.flatten);
        0.6.wait;
        m = ~manifold[\maps]["/manifold/check"];
        check.("started_again_has_its_sources", m.notNil and: { m[\sources].size == 1 },
            "map % voices % sources % source %".format(m.notNil, m !? { m[\voices].size }, m !? { m[\sources].size },
                ~manifold[\source]));
        tally.("started again after cmd-period");
        ~manifold[\drop].("/manifold/check");
        roll.stop;
        0.3.wait;
        tally.("every map gone");
    }.value;
    "%/% %".format(pass, pass + fail, if (fail == 0) { "GREEN" } { "RED" }).postln;
    0.exit;
}, SystemClock);
)
