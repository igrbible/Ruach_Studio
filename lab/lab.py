"""HERESY LAB · the Kit's Python neighbour on Forge.

The C++ server of the Kit renders songs; what needs Python models or numpy runs here,
on Forge, next to it (Viktor 30.09.2026: «Считай всё на Големе… Он для этого и
собирался»). The page calls it at the same host, port 41870.

  GET /health
  GET /gloss?name=TAKE[&force=1]   Whisper against the take's lyrics: the result when it is
                                   there, else {"status": "running" | "queued"} and a job starts
  GET /gloss?name=TAKE&cached=1    only an earlier measurement, 204 if there is none yet (HERESY 2103; 404: no such take)
  GET /spectrum?name=TAKE          the take's spectrum (spectrum_job.py), its binary block when
                                   ready, {"status": …} with 202 while it is computed; HERESY 3219: with its validator (a 304 when the
                                   page has it), &z=1 the same block gzipped as a file (application/gzip, the page inflates it)
  GET /stems?name=TAKE&mode=vocals|four|six|eight   split into stems (stems_job.py, BS-Roformer + htdemucs_ft; six: + BS-Roformer-SW;
                                   eight: + the karaoke Mel-Roformer and UVR's winds; each stem with a proper title)
  GET /midi?name=TAKE[&size=small|medium|large][&source=derived/…][&only=a,b]   HERESY 1834: the take, or a file of its tree, into
                                   multi-instrument MIDI with MuScriptor (muscriptor.py): {status, progress, notes} with 202 while it
                                   runs, then the set's manifest (derived/midi-SIZE-…: song.mid, notes.json); the size asked, else the
                                   one Engine → Models suggests, else what is here
  GET /orchestra[?name=TAKE]     HERESY 1884: the MIDI orchestra (orchestra.py): the renderers built, the instrument sets under
                                   models/refiner/instruments (SFZ, SF2 with their presets), the map group → instrument (a take's own over the
                                   studio's), the GM bank, the groups, each stem's groups, the modes
  GET /orchestra/suggest?stem=piano|bass|drums|…   what the console offers a stem: the map first, then a set's main patch
  POST /orchestra/map {group, instrument|null[, name]}   one group's instrument in the Studio's map (user/orchestra.json) or the take's
                                   own (its orchestra.json); null: back to the Studio's map, or to its GM program
  POST /midi/lanes?name=TAKE&file=NAME   HERESY 3118: a MIDI file of one's own (the body) as the take's lanes in the DAW (midi_lanes.py): a part a
                                   lane played by the GM bank, its notes a MIDI set the orchestra plays again with any instrument; 202 while it runs,
                                   then the branch's manifest (derived/midilanes-…). POST /import with a MIDI body: a take made of it, its parts its stems
  GET /orchestra/render?name=TAKE&source=derived/stems-…/STEM.flac&mode=instead|over|octave[&shift=12][&instrument=JSON][&size=]
                                   the stem played by the instrument (none: each group as the map says) as a version of it in the
                                   Refiner's DAW (derived/orchestra-…), transcribed first when the take has no MIDI of it: 202 while
                                   it runs, then the branch's manifest; the same render asked again is the one made
  GET /midi/export?name=TAKE&way=mix|stems[&size=][&quantize=off|1/8|1/16][&again=1][&title=]   HERESY 2913: the take transcribed (the mix, or
                                   each stem with its own groups) into one MIDI file on the take's beats: 202 while it runs, then its set
                                   (derived/midi-export-…: export.mid, stems-midi.zip) · GET /midi/export/plan?name= · POST /midi/export/cancel {name}
  GET /midi/sets?name=TAKE         HERESY 1834: the take's MIDI sets, newest first · GET /midi/status: the program, the sizes here, the suggested
  GET /midi/score?name=TAKE&id=midi-…   HERESY 1835: a MIDI set's file as the Creator's score (midi_score.py)
  GET /debug/download?id=ID        HERESY 2054: the scrubbed debug journal (POST /debug/bundle makes it, /debug/send posts it, /debug/clear)
  GET /autoeq?name=TAKE             HERESY 3476: the take's equalized versions B (autoeq.py), what is being made, its trash · GET /autoeq/pick?style= the
                                   preset a style asks for · GET /autoeq/plan?name=&preset= the gain it would have · POST /autoeq/make {names, preset,
                                   workspace} · POST /autoeq/watch {job, preset}; a version is deleted and restored by /derived/delete and /derived/restore
  GET /tail/marks                   HERESY 2056: the takes whose tail guard found the sound back after a silence (kept words only)
  GET /voice?name=TAKE&run=1       HERESY 3530: a voice looked for in an instrumental (voiceguard.py), the lowest of the jobs; GET /voice/marks
                                   the takes one was heard in; POST /voice/off lets the waiting ones go
  GET /tail?name=TAKE              HERESY 1836: where the take's sound comes back after a silence in its last half minute (tailguard.py):
                                   {seconds, suggest, gap, back, why}, suggest null when its end is clean
  GET /arts                        HERESY 1120: every take that has artwork (name -> its key, HERESY 2139), the ones being drawn;
                                   HERESY 1156: the unseen (its subject not found by the critic: a guess)
  GET /art?name=TAKE&v=KEY         its artwork (JPEG, 768 px); HERESY 2139: with its validator, a year when v is its own key (private: the user's own)
  GET /art/draw?name=TAKE[&again=1][&seed=N]   draw it (art_job.py): 202 while drawing, then what was drawn; a redraw keeps the old picture in artwork-removed/ (1235)
  POST /art/remove {name}          HERESY 1156: the picture taken off, kept beside the take (artwork-removed/); HERESY 2175: a POST under the lease
  POST /artist/draw {prompt, shapes, seed, count, painter, take}   HERESY 1255: the Artist room (artist.py): a run of pictures
       from a prompt of one's own; GET /artist/runs · GET /artist/file?id=&file= · POST /artist/cover {id, file, name} ·
       POST /artist/trash {id} · POST /artist/restore {id} · GET /artist/prompt?name=TAKE ·
       POST /artist/star {id, file, star} (1257) · POST /artist/note {id, file, note} (1428) · POST /artist/protect {items, protect} (1367) · POST /artist/stop {id} (1270) · HERESY 1316: GET /artist/loras[?family=] ·
       GET /artist/lora-picture?id= · GET /artist/lora-info?id= · POST /artist/lora-civitai {id} · POST /artist/lora-trash {id} (the adapters in models/artist/loras/, artist_loras.py) ·
       HERESY 1360: POST /artist/civitai-look {ref, key} (what a Civitai link names) · POST /artist/civitai-fetch {ref, key, family} | {cancel} ·
       GET /artist/civitai-fetch (the fetch under way or the last; civitai_fetch.py) ·
       HERESY 1337: GET /artist/bin (the art's trash: runs, pictures put aside, covers taken off) · GET /artist/bin-file?take=&stamp= ·
       POST /artist/bin {op: restore | delete | empty, items}
  GET  /fonts/NAME.woff2|.ttf?v=KEY  HERESY 1274: the page's fonts (lab/fonts/, OFL), cached a year (1426: Liberation Mono as TTF); HERESY 2139:
                                   a year only with v its own key (build.sh writes it), else no-cache with its validator (a 304 when unchanged)
  GET  /sounds/NAME.mp3?v=KEY      HERESY 1586: the piano roll's instruments (lab/sounds/, CC BY 3.0), cached a year: 2139, as the fonts
  POST /jobs/cancel {key}          HERESY 1165: a job waiting for a card off the queue (a running one is refused)
  POST /jobs/stop {key}            HERESY 3573: any job /activity names stopped, waiting or running (its processes ended; a training as the Trainer stops it)
  …&by=press | look | self         HERESY 3573: on every GET that starts a long work and is asked again till it is done: press starts it (a hand's), look never does,
                                   self starts it unless a hand stopped the last one (the Studio's own wish); none: as before, a failure told once, then a new try
  POST /regen {names, same_seeds}  HERESY 1160: made again, new seeds; same_seeds (1165): its own, at a probe's full length
  POST /section {name, a, b, lyrics, versions, section, parts}  HERESY 1414: a section sung anew (GET /section/live, /section/job?id=, /section/mark?name=)
  POST /section/window {name, a, b, lyrics, versions, pre, post, loras}  HERESY 1757: a window sung anew with adapters of its own, ramps round it
  POST /section/chain {name, v, title, lyrics, lyrics_a, ws, codes, abc_render, abc_after, bar, window_held, ops} | {resume: id} | {discard: id}
                                   HERESY 2811: the Section editor's queue sung as one take (202 {id}; 409 {id}: one of that take runs);
                                   POST /section/cancel {id} (2812) · GET /section/chains?name= (its chains, the done ones 7 days)
  GET /activity?since=SEQ          HERESY 1157: the lab's GPU work as it starts and ends, and what runs now
  POST /regen {names}              HERESY 1160: made again with new seeds; the new take takes the old one's places
  GET /remaster?name=TAKE&s=JSON   the Debunker v6 pipeline (remaster_job.py) on the take or its stems
  POST /stems/bring?id=HEX16&n=N&file=NAME   HERESY 3576: a stem split elsewhere as the body: {file, seconds, rate, guess}; then ?op=make {id, parts:
                                   [{n, name}], title} (a new take, its sound their sum) or {…, take} (a set beside a take): derived/stems-own; ?op=drop
  POST /import?file=NAME&title=T   a track from elsewhere (WAV, FLAC, OGG, MP3 or a phone's M4A, AAC, 3GP, AMR by its bytes, up to 200 MB: a SUNO track…) as the body:
                                   becomes an ordinary take in the library, 48 kHz 24-bit, marked imported
  POST /lyrics?name=TAKE           the body (text) becomes the take's lyrics, for the lyrics check
  GET /upscale?name=TAKE&mode=subtle|normal|high|extreme[&source=derived/…][&variants=1|2][&keep=0]
                                   UniverSR redraws the top (upscale_job.py); keep=1 (default) keeps
                                   the original below the cutoff
  GET /inspect?name=TAKE[&source=derived/…][&force=1|&cached=1]   artifacts (inspect_job.py): tones, the VAE's
                                   frame buzz, clicks, clipping, dropouts, DC, stereo, loudness
  GET /debuzz?name=TAKE[&source=derived/…][&strength=0.8]   the VAE's 25-frame ripple out of the highs
                                   (debuzz.py), a new branch of the tree with its measure in and out
  POST /audio/monitor {out, rate} · /audio/monitor/tone · /audio/monitor/play {name, source, at} · /audio/monitor/stop
                                   HERESY 1548: the monitor, a second output on this machine: kept, a tone, a file of a take played
                                   through it from any second, stopped; GET /audio/devices says it and what plays
  GET /loudness?name=TAKE[&path=derived/…]  HERESY 1550: a file's integrated loudness and sample peak, kept per file (an honest A/B)
  GET /ears?v1=&p1=&v2=&p2=[&full=1]   HERESY 3313: whether two versions share their latents (the compare window's «two ears»); full: the second's lag
                                   to the sample and the gain that lowers the louder · GET /listen?ears=1&v1=…&left=1M&right=2M[&match=0][&align=0]
                                   [&codec=opus]: the two laid out one in each ear as a 24-bit WAV (ears_stream.py) · /listen?ears=check: the headphones' check
  POST /gate {name, source, params}  HERESY 1547: the Digital Gateway (digital_gate.py): tape, console, tube, transformer or
                                   vinyl in numbers, a branch of the tree of kind "gate" with what it set and measured
  GET /textend?name=TAKE[&force=1|&cached=1]   where the text of a reading ends (Whisper), for
                                   "Trim to the text": the frames to keep of the take's own tokens
  GET /derived?name=TAKE           everything made from a take: outputs/TAKE/derived/*/manifest.json (and its marks, 1504)
  POST /derived/mark               {name, path, rating, fav}: a like, a dislike or a star on a file made from a take (1504)
  POST /derived/delete             {name, id, with_children}: a branch into its take's derived/.trash/ (409: the children it has) (1527)
  POST /derived/restore · /empty   {name, id} back to the tree · {name} the take's trash gone for good (1527)
  GET /audio/devices               the audio interfaces, physical and virtual, and the gateway's choice (1512)
  POST /audio/gateway              {out, in, rate, kind, out_ch, in_ch, tail_s, gear}: the analog gateway's devices (user/audio.json) (1512); what the gear is
                                   (stereo, mono, send) and the interface's channels it hangs on (3518)
  GET /audio/gateway               HERESY 3518: the gateway kept, its loop as last found, the gain a print kept, the passports, the queue, the test that runs
  POST /audio/find {top}           «Find the loop»: two quiet chirps, from −48 dBFS up to top at most; 202, the answer in GET /audio/gateway's job (3518)
  POST /audio/passport {top, gear} the gear's own passport, tones up to top at most · GET /audio/passport?id=[&picture=1] (3518)
  POST /audio/stop                 what goes through the gear now ended at once: a test, or a step's pass (3518)
  POST /audio/probe                {device, rate, seconds}: an input's floor, dBFS per channel (1512)
  POST /audio/loop                 {out, in, rate, level}: a 1 kHz tone out and back: answered, gain, noise, THD (1514)
  GET /banks[?fresh=1]             the shelf of banks, each its card: kind, licence, may ship, author, its .sfz, its size (2006)
  GET|POST /relay?to=URL         a chat server on this machine or the local network, for a page over https (2005)
  POST /audio/balance              {balance: [l, r] dB, level}: the gateway's channel balance on the way back, 0 to −1.5 each; [0, 0] off (2002)
  GET /refiner/profiles            the Refiner's setups by name (1515); its «pipelines»: the Studio's and the plugins' (1553)
  GET /chain/batch · POST /chain/batch {names, …a chain}   one chain on many takes, one after another (1562); POST /chain/batch/stop
  POST /chain/batch/again {hw}     HERESY 3074: the takes a batch left when the cards were busy, the same way, with the card choice (cpu, wait)
  GET /writer/versions[?id=|?title=] · POST /writer/versions {op: keep|mark|delete|undelete}   the Creator's words on each
                                   Generate, one file per base title in KIT/writer-versions/ (1519)
  POST /refiner/profiles           {op: save|delete, name, setup} (1515)
  GET /file?name=TAKE&path=derived/…     a derived file, with Range (the page's players seek)
  GET /radio/state … · POST /radio/air …       HERESY 3519: the Radio's orders and state (radio.py lists them; the room's own port 7780 has the same under
                                   /api/radio/, radio_room.py); its sound is a system service of its own (radio_keeper.py)
  GET /history · POST /history     what was played and downloaded, the last 30 and 90 days (play_history.py, HERESY 2912)
  GET /settings · POST /settings   the page's own settings (its yue2.* keys) kept on disk in the
                                   studio's user/ folder (user/settings.json), so a cleared
                                   browser or another device gets them back
  GET /catalog · POST /collection   the Collection: every take with what is made from it, hidden,
                                   workspaces (user/collection.json); ops hide/show/ws-*/trash-days
  GET /trash · POST /trash         takes in KIT/trash/DATE/: list; move, restore, empty (asked first); gone {names}: takes deleted past it, what was made for them too (3514)
  GET /catalog/sizes               each take's room on disk and the trash's (take_sizes.py, HERESY 3341): the last count at once, the next in a thread
  POST /export · GET /export?id · GET /exportfile?id    a ZIP of chosen takes, built as a job
  POST /dawproject {name, midi, marks}   the take as a DAWproject in its derived/ (the engine serves it): mix + stems; a GET answers 405 (HERESY 2338);
                                         daw: {set, mix, versions}, the DAW's mix out in place of the stems (DAW Ф5 · 07, daw_out.py; /daw/reaper too)
  GET /timing?name=&fmt=json|lrc|srt[&force=1]   karaoke timing: lyric lines on Whisper's word times
  GET /loop?name=&start=&seconds=                 HERESY 1325: a loop cut from the take's WAV, seamless (audio/wav)
  GET /stereo/guard?ws=&base=&again=1   HERESY 2340: a workspace's takes against the base model on the same cards, by their stereo (202 while it measures)
  GET /engine/start               HERESY 3562: the engine's start, its steps with their seconds (engine_start.py), asked on this port too by a page on this computer
  GET /train/datasets · /train/scan?name= · /train/prepare?name= · /train/run?name= · /train/log?name=
  GET /train/trends?name=   HERESY 3113: a run's trends read off its logs (train_trends.py): the held-out's way, the slope now, the train loss's noise, the pace
  GET /train/doctor?name= · POST /train/doctor {name, again}   HERESY 2351: the dataset doctor (dataset_doctor.py), a raw folder against the guide
  POST /train/intake/begin {name, files, bytes} · /file?id=&path= (the bytes) · /folder {path} · /finish {id} · /stop {id} · GET /train/intake?id=
                                   HERESY 3564: a folder of songs into datasets/raw/ (train_intake.py)
  POST /train/prepare {from, name, style, tracks} · /train/run {dataset, name, steps…} · /train/stop {name} · /train/pack {name, undo} (HERESY 1626)
       /train/publish {name, file}: one epoch's checkpoint into loras/ (HERESY 1067)
       /train/archive {name, archived} · /train/delete {name, loras} (to trash/training/) · /train/restore {id}
       /train/purge {id} · /train/unpublish {name, lora} · GET /train/trash · /train/file?name=&file= (HERESY 1090)
  GET /topology[?fresh=1]: each card's NUMA node, PCIe link and address, NVIDIA's matrix and P2P, looked at once and kept (HERESY 2085)
  GET /gpus · POST /gpus {studio, train, jobs}: which card does what · POST /gpus/engine {engine} (HERESY 3109) · POST /studio/restart (HERESY 1091); the GET's look shared for 2 s,
       one refresh at a time, with probed and age_s (HERESY 2060)
       GET /train/listen?name= · POST /train/listen {dataset, model} · POST /train/styles {dataset, trigger, shared, tags} (1078)
       GET /collection/diamonds · POST /collection/diamonds {name, restore}: the 💎 workspaces from Hugging Face (HERESY 1166)
       GET /collection/lora-notes: the user's notes on adapters · GET /vocab/: the user's own vocabularies in user/vocab/ (HERESY 1802)
       GET /weights · POST /weights/check · POST /weights/fetch {part | backbone | listener | artwork | trainer}: what the
       install brings, here or not, fetched again by heresy/fetch-heresy.sh, and the extras (weights.py, HERESY 1289)
       GET /weights/sums · POST /weights/sums {run}: the installed weights against heresy/weights-registry.tsv, ours, named as ours but not
       (якобы наше) or unknown; the sums read on asking, in a worker of their own (weights_sums.py, HERESY 3096)
  GET /daw                       which DAWs the Studio's machine has: REAPER, Waveform, … (HERESY 1102)
  POST /daw/version?name=&set=&lane=&file=&from=&printed=   DAW Ф5 · 07: a stem back from another DAW (the file as the body) as a version of a lane,
                                 the lane's length within 0.05 s and at its rate, else refused in words (daw_return.py); printed: what the
                                 project it was rendered from printed into the lane (its notes' «Ruach printed LANE: {…}»), set aside on it;
                                 printed_from=export[&export=ID]: what an export kept printed (the newest, or the one named: G1-1)
  GET /daw/exports?name=&set=    G1-1: the projects exported from a set with the DAW's mix (the newest eight), and how many older ones are gone
  POST /daw/reaper {name, midi}  the take as a REAPER project in its derived/ (the engine serves it); midi: the
                                 page's MIDI of the score, base64 (HERESY 1104)
                                   LoRA training through AI-Toolkit (training.py)
  POST /chain {name, debuzz, strength, upscale, upscale_mode, stems, stems_mode, remaster: {…}, upscale_end,
             upscale_end_mode, inspect, spectrum, gloss} · GET /chain?name=   Post's steps in order, each on the file
             before: Debuzz, Upscale, Stems, Remaster (from the stems when they are split), Upscale at the end
  GET /writer[?id] · POST /writer  the Writer's notebook (KIT/writer/ID.json): documents with STYLE,
                                   LYRICS, NOTES, PARAMS, their takes and versions; ops put, snapshot, link,
                                   restore, delete (into writer/.trash)
  GET /presets · POST /presets     saved styles and profiles (presets.json in the same folder):
                                   {op: put|delete, kind: style|setup, name, data}
  /gloss and /spectrum take &source=derived/… to work on a derived file instead of the take
  POST /daw/insert {name, set, lane, version, links, label, versions, hw} · GET /daw/insert?name= · POST /daw/insert/stop {name}   HERESY 3122: a chain on a lane
  POST /daw/project {title, bpm, meter, bars | seconds}   HERESY 3123: a DAW project of its own, a take of the Musician's world (daw_project.py)
  POST /daw/audio?name=&file=     HERESY 3123: a sound file of one's own as a lane (the file as the body); a project grows to hold it
  POST /daw/resing {name, set, op, a, b, section, lines, lyrics | row+words, versions, hw} · {more|resume|stop|keep|discard: id} · GET /daw/resing?name=
                                  HERESY 3171: a stretch sung anew from the DAW, its versions' stems versions of the set's lanes (daw_resing.py)
  GET /restore, GET /restore/find    HERESY 3485: songs brought back from an old Studio's folder (restore.py): how far it is; the ones found nearby
  POST /restore/look {from}, /restore/start {id, also}, /restore/stop   the folder looked at; the yes to what was found; stop (what came stays whole)
  GET /virtualdj, POST /virtualdj {enabled, host, port, folder, seen_as}   HERESY 3483: Send to VirtualDJ's settings (virtualdj.py), off by default
  POST /virtualdj/send {a[, b]}    the take a (deck A) and its original (deck B: b, else the recording an instrumental came from, else the take it was made from) copied into the export
                                   folder, then VirtualDJ asked over OSC to load them; it gives no answer, and playback is never started
  POST /daw/spectral {name, set, lane, version, box: {t0, t1, f0, f1}, op: attenuate | heal, gain_db, scope}   G1-4 (2.2.0, DAW: next features): a box
                                  on a lane's spectrogram attenuated or healed into a new version of the lane (spectral_edit.py)
  GET /plugins · POST /plugin/run {name, source, plugin, step, params}   HERESY 1460: the Refiner's steps of one's own from
                                   user/plugins/*/plugin.json (plugins.py), each a branch of kind "plugin" in derived/
  GET /nam/captures   HERESY 2987: the captures the Refiner's Amp (NAM) plays a stem through, grouped by kind, the user's own from user/nam/
  GET /vst/plugins · GET /vst/info?plugin= · POST /vst/reaudit {plugin}   DAW Ф4 · 06 (2.2.0): the plugins of others here with their audit (vst_audit.py), and one's knobs
                                  and state read in its sandbox (vst_host.py); the step «Plugin (VST3, LV2)» runs them
  POST /nam/capture-add?name=   HERESY 3012: a .nam of the user's own (its bytes the body), read as the step plays it, kept in user/nam/
  GET /plugins/page?plugin=ID · GET|POST /plugins/call?plugin=ID&path=…   HERESY 2261: a plugin's own panel for the page and the script
                                   that answers it (plugins.py: "page", "calls")
  GET /daw/set?name=&set=derived/stems-…   HERESY 1470: the Refiner's DAW: a set's strips, their versions, the rest (daw.py)
  GET /daw/chunk?name=&set=&strip=&path=&start=&seconds=   a strip's stretch as FLAC (rest: the source less the set's parts)
  GET /daw/peaks?name=&set=&strip=&path=[&n=1200]   a strip's wave, the loudest of each stretch, 0…1
  GET /daw/loudness?name=&set=   HERESY 1755: the set's source a 100 ms block as the DAW's loudness meter reads it, and its integrated loudness
                                 (the reference, matched to the mix; /daw/chunk with strip=source plays it)
  GET /peaks?name=&path=[&n=400]   any sound of the take's tree as its wave (HERESY 1487: the tree's players)
  GET /take/peaks?name=   HERESY 2997: the take's peaks.json with each channel's peaks (the players' stereo wave), kept there
  GET /take/wave?name=[&n=1200]   HERESY 2022: the take's own wave for the family tree, with the level the old Peak clip would have cut at
  GET /take/bands?name=[&n=600]   HERESY 2044: the take's energy under 250 Hz, to 4 kHz and over, a stretch, for the compare window's colours
                                  and what stood over it (peakedge.py: cut, over, places, flat, hot, flats)
  GET /storage[?scan=1]   HERESY 3167: the Studio's folder as a tree for Engine → Disk space (storage.py), measured in a child at
                                   the lowest priority, cached; GET /storage/watch   HERESY 3166: the outputs' watchdog (their size, their disk)
  GET /c2pa · POST /c2pa {on, author, contact, cert, key}   Content Credentials (HERESY 1489, c2pa_sign.py): its state and settings
  GET /c2pa/file?name=&format=wav|flac|mp3&from=/library/…[&path=derived/…]   the engine's download, signed on the way
  POST /daw/mix {name, set, mix, versions}   the mixdown by Plenio's stem mixer (daw_job.py), a branch of kind "daw"
  POST /daw/mix {…, mix: ruach.mix/1, print}  HERESY 1531: the Refiner's mixer (daw_mix.py); print: each strip and return its own file
  POST /daw/mix {…, take, mix_title}        HERESY 3161: take: the mix of any take a take of its own too (a project's always is); HERESY 3160:
                                   mix_title: the page's «{0} · mix {1}» in its language, the mix take's title (daw_project.mix_title)
  POST /daw/mix/stop {name, id}    HERESY 1539: a mix off the queue, or its process ended; no branch, its folder gone
  GET /daw/ir?preset=room|plate|hall&rate=48000   HERESY 1531: the room's impulse (WAV, float), the one the render convolves with
  POST /daw/play {id?, name, set, mix, versions, ref, mono, at}   HERESY 2865: the DAW's Forge way: the mix rendered in pieces (daw_play.py)
  GET /daw/play.wav?id=&rev=       HERESY 2865: that mix as a 24-bit WAV with Range, a piece an answer; /daw/play/meters?id=&rev=&from=&to=
  POST /daw/play/stop {id}         HERESY 2865: the session let go
  GET /daw/mixes?name=&set=        HERESY 1533: the set's working mix and its named mixes (derived/<set>/mixes.json)
  POST /daw/mixes {name, set, working} | {…, save_as, state} | {…, delete}   the working mix kept, a mix kept by name, one deleted

Asynchronous (Viktor 30.09.2026): a request never waits for the job. Jobs run in a
background thread, one heavy job at a time, in their own process on the GPU with the most
free memory, and leave VRAM when they end. The page asks again every two seconds.
"""
import base64, collections, contextlib, hashlib, json, os, random, re, shutil, subprocess, sys, threading, time, urllib.error, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BORN = time.time()                 # HERESY 3562: when this program began, for the page's «the lab, N s»
HERE = Path(__file__).resolve().parent
KIT = HERE.parent
OUTPUTS = KIT / "outputs"
CACHE = HERE / "cache"
sys.path.insert(0, str(HERE))
import failwords  # noqa: E402
import paths  # noqa: E402   HERESY 2330: where the weights live
WHISPER_DIR = paths.at(paths.WHISPER, KIT) / "whisper-large-v3-ct2-float16"
# HERESY 2955 (a tester's Windows report of 23.11.2026, the class of what a model not here leaves unsaid): a Whisper job on a machine without Whisper
# said «Whisper failed:» and a Python error's last line, after waiting its turn for nothing; now it is said in plain words at once, with where to get it
WHISPER_MISSING = "Whisper large-v3 is not in this Studio yet: Engine → Models and LoRAs fetches it (3.1 GB)"


def need_whisper():
    if not WHISPER_DIR.is_dir():
        raise RuntimeError(WHISPER_MISSING)


def told_no_more(job):
    """HERESY 3556 (the Windows 11 machine of 28.12.2026: Whisper fetched, and the first request after it still said «not in this Studio yet»): a failed job
    is kept until someone reads it; one that failed for want of Whisper says nothing true once Whisper is here, and is not reported."""
    return job.get("error") == WHISPER_MISSING and WHISPER_DIR.is_dir()


# HERESY 2986 (the check of 2984, 25.11.2026: Stems pressed before Engine → Models let audio-separator fetch ep317 and htdemucs_ft itself, at
# no pin, on a line that cuts files short: a tester's first path): a split whose models are not whole here is refused at once, in 2955's way
STEMS_MISSING = "The stems' models are not whole in this Studio yet: Engine → Models and LoRAs fetches them (1.0 GB)"   # HERESY 3093: ep317 and htdemucs_ft, as before 3091
STEMS_SPLIT = paths.at(paths.REFINER_SEPARATION, KIT)
STEMS_ENGINES_MISSING = "The stemmer engine you chose is not here yet ({}): Engine → Models and LoRAs fetches it (Stemmer engines, 4.6 GB)"   # HERESY 3085; 3093: the part's size
# HERESY 3093 (Viktor 28.11.2026: «убери дополнительные модели «stemmers» в Движок для скачиваний»): six and eight's own weights (3091) come with the
# opt-in Stemmer engines part, never at start; a six or eight split without them is refused before its turn, naming that part
STEMS_BASE_MISSING = "Six and eight stems need models not here yet ({}): Engine → Models and LoRAs fetches them (Stemmer engines, 4.6 GB)"
EP317 = [("roformer", "model_bs_roformer_ep_317_sdr_12.9755.ckpt", 639331213), ("roformer", "model_bs_roformer_ep_317_sdr_12.9755.yaml", 0)]
HTDEMUCS = [("demucs", "htdemucs_ft.yaml", 0)] + [("demucs", s + ".th", 84141271)
                                               for s in ("f7e0c4bc-ba3fe64a", "d12395a8-e57c48e6", "92cfc3b6-ef3bcb9c", "04573f0d-f3cf25b2")]


# HERESY 3558 (issue #58, 28.12.2026: the AppImage's stems stopped at «No module named 'librosa'»): a job of the Studio's own Python that computes with
# PyTorch, where there is none, is refused at once and in words
TORCH_MISSING = "This needs PyTorch, and this install has none (the AppImage carries none): the Studio installed from git has it, see INSTALL.md"


def need_torch():
    if not torch_here():
        raise RuntimeError(TORCH_MISSING)


def need_stems(mode, eng=None):
    """the models a split in MODE reads (stems_job.py's: ep317 for each mode, htdemucs_ft for four), each here at its whole size (0: any);
    HERESY 3085: and the files of the engines ENG chose (stem_engines.parse), Leap Xe in ep317's place"""
    need_torch()                                      # HERESY 3558
    eng = eng or {}
    gone = stem_engines.missing(STEMS_SPLIT, eng)
    if gone:
        raise RuntimeError(STEMS_ENGINES_MISSING.format(", ".join(Path(g).name for g in gone)))
    rooms = {"roformer": Path(os.environ.get("LAB_ROFORMER_DIR") or STEMS_SPLIT / "roformer"),
             "demucs": Path(os.environ.get("LAB_DEMUCS_DIR") or STEMS_SPLIT / "demucs")}
    for room, name, size in (EP317 if eng.get("voice", "ep317") == "ep317" else []) + (HTDEMUCS if mode == "four" else []):
        try:
            got = (rooms[room] / name).stat().st_size
        except OSError:
            got = -1
        if (got != size) if size else (got <= 0):
            raise RuntimeError(STEMS_MISSING)
    base = stem_engines.base_missing(STEMS_SPLIT, mode, eng)   # HERESY 3091: six and eight's own before the turn too; 3093: the Stemmer engines part's
    if base:
        raise RuntimeError(STEMS_BASE_MISSING.format(", ".join(Path(g).name for g in base)))
# HERESY 1021: everything inside the Kit (Viktor: «Ничего не привязываем к извне»). The lab's own
# venv has torch, audio-separator, faster-whisper and numpy; cuDNN 9 and cuBLAS come with torch.
import winx  # noqa: E402   HERESY 2934: the environment's Python as this system keeps it (read here, before the imports below)
winx.utf8_console()   # HERESY 2935: its console (RuachStudio-console.cmd's window) and its output in UTF-8, before it says anything
winx.runtime_path(HERE.parent)   # HERESY 2989: the Windows package's programs (runtime/ffmpeg, runtime/fluidsynth) first on PATH, for every job too
LAB_PY = Path(os.environ.get("LAB_PY") or winx.venv_python(HERE.parent))   # HERESY 1080: the Studio's one environment; 2934: Scripts\python.exe on Windows
WHISPER_PY = Path(os.environ.get("LAB_WHISPER_PY", LAB_PY))
NV = Path(os.environ.get("LAB_NVIDIA_LIBS", HERE.parent / ".venv/lib/python3.12/site-packages/nvidia"))
PORT = int(os.environ.get("LAB_PORT", "41870"))
NEED_MB = 5000                     # large-v3 float16 with room for a 7-minute song (UniverSR in 20 s chunks: ~10 GB)

sys.path.insert(0, str(HERE))
import gloss_core  # noqa: E402
import collection  # noqa: E402   HERESY 1041
import name_rule  # noqa: E402   HERESY 2462: one rule for every name
import take_audio  # noqa: E402   HERESY 3571: a take's own sound, whatever its format
from proc_name import proc_name  # noqa: E402   HERESY 2733: GPU0, XPU0, CPU in what the user reads
import writer  # noqa: E402   HERESY 1047
import timing  # noqa: E402   HERESY 1056
import training  # noqa: E402   HERESY 1063
import train_intake  # noqa: E402   HERESY 3564: a folder of songs brought into the Trainer
import train_trends  # noqa: E402   HERESY 3113: a run's trends in numbers, for the Trainer's «Trends»
import default_model  # noqa: E402   HERESY 3140: the 4.6B the Studio's default; the start's notice to the page
import dataset_doctor  # noqa: E402   HERESY 2351: a raw folder looked at before a LoRA is trained
import dawproject  # noqa: E402   HERESY 1074
import peakedge  # noqa: E402   HERESY 2022: the family tree's wave and the old Peak clip's level
import gpu_roles  # noqa: E402   HERESY 1091
import gpu_guard  # noqa: E402   HERESY 1112
import cards_busy  # noqa: E402   HERESY 3020: the cards busy, said in words and offered as a choice
import card_needs  # noqa: E402   HERESY 3533: what each model job asks of a card, measured or marked as documented
import api  # noqa: E402   HERESY 1116
import dawbridge  # noqa: E402   HERESY 1102
import rpp  # noqa: E402   HERESY 1104
import diamond  # noqa: E402   HERESY 1166
import stereo_guard  # noqa: E402   HERESY 2340: the stereo of probes against the base on the same cards (the Trainer's guard)
import updates  # noqa: E402   HERESY 1169
import artist  # noqa: E402   HERESY 1255
import places  # noqa: E402   HERESY 1261: where the user's work lives (outputs, trash, artist, writer)
import storage  # noqa: E402   HERESY 3166 · 3167: Engine → Disk space (the outputs' watchdog, the folder's sunburst)
import take_sizes  # noqa: E402   HERESY 3341: each take's room on disk for the Librarian's tips and ⓘ, counted off the request
import migrate_models  # noqa: E402   HERESY 2330: 2.0.6's folders moved into models/<room>/, once
import plugins as plugin_kit  # noqa: E402   HERESY 1460: the Refiner's steps of one's own (user/plugins/)
import lamp  # noqa: E402   HERESY 2301: one stream through the analog gateway at a time on the machine, and its line
import daw as daw_kit  # noqa: E402   HERESY 1470: the Refiner's DAW (Plenio's stem mixer, plenio_core/)
import daw_project  # noqa: E402   HERESY 3123: the DAW as a tool of its own, a project from nothing
import daw_return  # noqa: E402   DAW Ф5 · 07: a stem back from another DAW as a version of a lane
import spectral_edit  # noqa: E402   G1-4: a box on a lane's spectrogram attenuated or healed into a new version
STEM_SLOTS = threading.BoundedSemaphore(2)   # DAW Ф5 · 07: stems coming back through the API at once, each held in memory while it is taken in
import upload_guard  # noqa: E402   HERESY 2659: the gate every sound brought in passes (its header and its body)
import daw_mix  # noqa: E402   HERESY 1531: the Refiner's mixer, its render (ruach.mix/1)
import bargrid  # noqa: E402   HERESY 2313: a take's bar grid, the DAW's and the Videographer's
import backing  # noqa: E402   HERESY 2677: a voice over the user's own backing
import arrangement  # noqa: E402   HERESY 3486: a song's own voice over its new arrangement
import daw_mixes  # noqa: E402   HERESY 1533: the DAW's mixes kept beside their set
import merges  # noqa: E402   HERESY 1494: what a merged backbone carries, read from its file
import derived_marks  # noqa: E402   HERESY 1504: likes, dislikes and stars on the files made from a take
import chain_plan  # noqa: E402   HERESY 1508: the chain's steps, and «up to this node»
import stem_engines  # noqa: E402   HERESY 3085: the stemmer's engines at each stage, and their weights
import banks as bank_shelf  # noqa: E402   HERESY 2006: the shelf of banks (banks/, models/refiner/ambient, models/refiner/instruments)
import bankbuilder  # noqa: E402   HERESY 2031: the Bank Builder (recordings of one wind instrument into an SFZ bank)
import relay as chat_relay  # noqa: E402   HERESY 2005: a chat server on the local network, for a page over https
import origin_gate  # noqa: E402   HERESY 2011: a page of another site, or a name of the attacker's, refused on the lab's own port
import lift_stream  # noqa: E402   HERESY 2837: the player's lifted take streamed, made on the fly, never kept
import ears_stream  # noqa: E402   HERESY 3313: the compare window's «two ears», two versions laid out one in each ear, made on the fly
import autoeq  # noqa: E402   HERESY 3476: a take's equalized versions B
import eqlib  # noqa: E402   HERESY 3307: the players' equalizer's bands and ranges, for the curves kept in the library of presets
import daw_play  # noqa: E402   HERESY 2865: the DAW's Forge way, the mix rendered in pieces and played as a file
import note_lanes  # noqa: E402   DAW Ф3 · 08: a lane of notes played by an instrument of the Studio
import analog_desk  # noqa: E402   HERESY 3518: the analog gateway's desk: find the loop, the gear's passport, Stop
import audio_io  # noqa: E402   HERESY 1512: the audio interfaces, physical and virtual, and the analog gateway's choice
import radio  # noqa: E402   HERESY 3519: the Radio's settings, plan and routes; its sound is a system service of its own (radio_keeper.py)
import radio_room  # noqa: E402   HERESY 3519: its room at an address of its own (7780)
import refiner_profiles  # noqa: E402   HERESY 1515: the Refiner's setups by name
import creator_versions  # noqa: E402   HERESY 1519: the Creator's words on each Generate, apart from the takes
import derived_trash  # noqa: E402   HERESY 1527: a branch into its take's trash and back
import c2pa_sign  # noqa: E402   HERESY 1489: Content Credentials on the downloads
import playback_marks  # noqa: E402   HERESY 1852: where the player left each take
import play_history  # noqa: E402   HERESY 2912: what was played and downloaded, the last days of each
import h3_shots  # noqa: E402   HERESY 1868: the Videographer's shots made alive by MiniMax H3
import vram  # noqa: E402   HERESY 2899: everything the Studio holds in a card's memory, in any room, listed and let go from the bar
import frames_job  # noqa: E402   HERESY 1913: the Artist draws a plan's shots
import upscale_shots  # noqa: E402   HERESY 1876b: and made larger by SeedVR2
import hero_photos  # noqa: E402   HERESY 3516: a hero from two photographs
import vg_film  # noqa: E402   HERESY 3514: «Film it for me», four answers to a draft
import vg_night  # noqa: E402   HERESY 2982: a clip's whole render as one order, tonight or now
import file_tags  # noqa: E402   HERESY 1635: the song's tags on the downloads, before the signature
import take_card  # noqa: E402   HERESY 3186: a take's card inside its WAV or FLAC, and a take made whole from one (2.2.0, asked only behind Engine → Defaults' switch)
import no_train  # noqa: E402   HERESY 3216: an import that says never for training keeps saying it
import gpu_live  # noqa: E402   HERESY 1264: the cards second by second, for the page's live graphs
import winx  # noqa: E402   HERESY 2924b: a process group ended on Windows too (taskkill /T there, os.killpg here)
import sys_live  # noqa: E402   HERESY 2299: the machine's processor, memory and disks second by second, for the page's system bar
import listen  # noqa: E402   HERESY 2936: where the engine listens, on which system (Engine → Security's words)
import engine_start  # noqa: E402   HERESY 3562: the engine's start, step by step with seconds
import song_room  # noqa: E402   HERESY 2942: how much music the window leaves the song at hand (its prompt counted by the backbone's own BPE)
sys_live.watch(KIT, OUTPUTS)
import topology  # noqa: E402   HERESY 2085: how the cards sit on the bus (Engine → Hardware → Topology)
import section  # noqa: E402   HERESY 1414: Replace a section
import daw_resing  # noqa: E402   HERESY 3171: a stretch sung anew from the DAW (DAW Ф2·02)
import machine  # noqa: E402   HERESY 1304: the machine as a new studio's first start reads it
import artist_loras  # noqa: E402   HERESY 1316: the Artist's adapters
import pianoteq_live  # noqa: E402   HERESY 1977: the Pianoteq installed here, through its own JSON-RPC
import modartt  # noqa: E402   HERESY 2036: Pianoteq's way for Organteq and Airteq too
import nam_amp  # noqa: E402   HERESY 2987: the Refiner's Amp (NAM), its engine and its captures
import vst_host  # noqa: E402   DAW Ф4 · 06: plugins of others (VST3, LV2), audited and run in a sandbox, a step of 2.2.0
import weights  # noqa: E402   HERESY 1289: the Engine's Models card over heresy/fetch-heresy.sh
import tour_voice  # noqa: E402   HERESY 3589: the Guided Tour's voices fetched on the user's word
import weights_sums  # noqa: E402   HERESY 3096: the installed weights against the registry of our SHA-256 sums
import lineage  # noqa: E402   HERESY 1988: a take's family tree
import virtualdj  # noqa: E402   HERESY 3483: a take and its original onto VirtualDJ's decks
import restore  # noqa: E402   HERESY 3485: songs brought back from an old Studio's folder
import https_door  # noqa: E402   HERESY 1985: the Studio over https: its door, its authority, the settings handed over
import writer_llm  # noqa: E402   HERESY 1811: the Studio's own writer, llama.cpp's llama-server behind /llm/v1
import llm_hosts  # noqa: E402   HERESY 2097: the Writer's five hosts, their Active switches, the OpenRouter key kept here
import lora_alchemy  # HERESY 1447: what each LoRA touches, which share layers
import lora_bases  # noqa: E402   HERESY 1960: what each adapter was trained on, against the model in use
import takeloop  # noqa: E402   HERESY 1325: a loop from a take
import perf  # noqa: E402   HERESY 1821: the Studio over time (Engine → Performance)
import videographer  # noqa: E402   HERESY 1824: the Videographer's plan of a take
import luts  # noqa: E402   HERESY 2010: the clip's looks (3D LUTs)
import video_gone  # noqa: E402   HERESY 3514: a take deleted for good takes its films with it
import video_fonts  # noqa: E402   HERESY 2394: the Videographer's own fonts
import video_looks  # noqa: E402   HERESY 3475: the titles' designed looks
import video_reel  # noqa: E402   HERESY 3513: which part of a song makes its reel
import video_worlds  # noqa: E402   HERESY 3515: the ready looks of the whole clip
import muscriptor  # noqa: E402   HERESY 1834: a take, a stem or any sound into multi-instrument MIDI (MuScriptor)
import midi_export  # noqa: E402   HERESY 2913: a take's transcription as one MIDI file on its own beats
muscriptor.BESIDE = lambda: training_now()   # HERESY 2914: its program behind a training (nice 19, 8 threads)
import orchestra  # noqa: E402   HERESY 1881–1884: the MIDI orchestra: a stem's MIDI with its dynamics, played by sampled instruments
import byte_ranges  # noqa: E402   HERESY 2088: the lab's files sent as a file server sends them
import debugbundle  # noqa: E402   HERESY 2054: the debug journal's bundle (scrubbed, guarded; sent only on the user's word)
import tailguard  # noqa: E402   HERESY 1836: where a take's sound comes back after a silence at its end
import voiceguard  # noqa: E402   HERESY 3530: a voice heard in an instrumental
import takeedit  # noqa: E402   HERESY 1356: a take cropped, a section taken out, its speed changed: a new take
import takechanges  # noqa: E402   HERESY 1358: where a take's music changes; a slice of its spectrogram
import civitai_fetch  # noqa: E402   HERESY 1360: an adapter from Civitai on the user's word, with their own key
import backups  # noqa: E402   HERESY 2083: the user's data backed up (user/backups/), put back over a file truly broken
import lease  # noqa: E402   HERESY 2081: one Studio at a time: the single writer's lease, a 409 for a page that does not hold it
import access_log  # noqa: E402   HERESY 2103: the lab's own log: a line a request, with its time, its bytes, its peer
import write_once  # noqa: E402   HERESY 2099: a write the page sends again (no answer in its time) done once
import waitguard  # noqa: E402   HERESY 2319: how long a music or speech job would wait, and behind what; 2310: the workers /health did not see

heavy = threading.Lock()
TURN = {"job": None}                             # HERESY 2319: the job holding the heavy turn now (the wait guard says what a job waits behind)
try:                                             # HERESY 2241: the Reader (lab/reader.py), kept home until it is turnkey: a release has none
    import reader  # noqa: E402
except ImportError:
    reader = None
import jobtable  # noqa: E402   HERESY 2019: a failed job popped is remembered (the audit's C4)
jobs = jobtable.Jobs()   # take name -> {"status": "queued" | "running" | "failed", "error": …, "started": …}
jobs_lock = threading.Lock()
# HERESY 2298: a Refiner branch made on a Creator's take with a Reader's take in it is the Reader's and lands with that take; the take it was made on
# says so for a while (its Refiner's list asks every few seconds), {made on: [{"id", "take", "title", "at"}]}
LANDED = {}
OFF_QUEUE = "taken off the queue"
STOPPED = jobtable.STOPPED                           # HERESY 3573: a running job's end by its Stop (job_stop); never a failure


class Cancelled(Exception):
    """HERESY 1165: a job taken off the queue while it waited for its turn; it runs nothing."""


class turn:
    """HERESY 1165 (Viktor: «возможность удалить из очереди то или иное ожидающее действо»): the lab's one heavy lock
    for a job of the queue. A job taken off while it waited (POST /jobs/cancel) runs nothing when its turn comes: it
    ends failed with that reason, which the page's pollers already show and stop on, and a new request starts it anew."""

    def __init__(self, job):
        self.job = job

    def __enter__(self):
        _take(self.job)                                 # HERESY 2368: a reading before the jobs that wait with it
        with jobs_lock:
            if self.job is not None and self.job.get("cancel"):
                heavy.release()
                raise Cancelled(OFF_QUEUE)
            if self.job is not None:
                self.job["status"] = "running"
        TURN["job"] = self.job                          # HERESY 2319
        return self

    def __exit__(self, *exc):
        TURN["job"] = None
        unclaim()                                       # HERESY 1376b: its cards' claims go with its turn
        heavy.release()
        return False

    @staticmethod
    def short_waiting():
        """HERESY 2368: a reading waits for the heavy turn now."""
        return SHORT["n"] > 0

    @staticmethod
    def step_aside(job):
        """HERESY 2368: the holder of the turn (an Artist batch between two pictures) lets the readings waiting go first, then takes the turn
        back before any other job that waits; its cards' claims stay its own."""
        TURN["job"] = None
        with short_cv:
            SHORT["back"] += 1
        heavy.release()
        try:
            while True:
                with short_cv:
                    short_cv.wait_for(lambda: SHORT["n"] == 0 and not heavy.locked(), timeout=0.5)
                    if SHORT["n"] == 0 and heavy.acquire(blocking=False):
                        break
        finally:
            with short_cv:
                SHORT["back"] -= 1
        TURN["job"] = job


# HERESY 2368 (Viktor 11.11.2026, «Пока что делай как советуешь там» on the advice «короткие задачи (чтение, песня) пускать к замку лабы раньше
# длинной пачки Художника… ждать одну картинку, а не всю пачку»): the heavy turn was a plain lock, taken in no order, and an Artist batch held it
# for all its pictures. Now a reading (a job of the Reader, "reader:…") takes the turn before the other jobs waiting for it, and an Artist batch
# steps aside after the picture it is on while one waits (artist._join_aside), taking the turn back before the rest. In the lab the readings
# are the short works that take this turn: a song, a section and a regeneration sing in the Studio's engine and never wait for it.
SHORT, short_cv = {"n": 0, "back": 0}, threading.Condition()


def _short(job):
    if job is None:
        return False
    if job.get("short"):
        return True
    for _ in range(5):                                  # without jobs_lock: a caller may hold it; a table changing meanwhile is read again
        try:
            return any(v is job and str(k).startswith("reader:") for k, v in list(jobs.items()))
        except RuntimeError:
            continue
    return False


def _take(job):
    """The heavy turn: a reading's as soon as it is free; another job's once no reading waits and no batch is taking its turn back."""
    if _short(job):
        with short_cv:
            SHORT["n"] += 1
        try:
            heavy.acquire()
        finally:
            with short_cv:
                SHORT["n"] -= 1
                short_cv.notify_all()
        return
    while True:
        if job is not None and job.get("cancel"):           # HERESY 3573: taken off the queue: it leaves the line now, not when its turn comes
            raise Cancelled(OFF_QUEUE)
        with short_cv:
            short_cv.wait_for(lambda: SHORT["n"] == 0 and SHORT["back"] == 0 and not heavy.locked(), timeout=0.5)
            if SHORT["n"] == 0 and SHORT["back"] == 0 and heavy.acquire(blocking=False):
                return


class whisper_turn:
    """HERESY 1376 (Viktor 11.10.2026: «Да, делай Whisper мимо замка»): the turn of a Whisper job (the lyrics' timing, the lyrics
    check, Listen): one Whisper at a time, and not behind the lab's heavy turn when a card of the lab's jobs has room for it beside
    what runs (an Artist upscale of 29 minutes held the turn while GPU2 stood empty, and two timings waited 24 and 21 minutes). While
    no such card has room (a job just given a card holds its claim 90 s), it waits for whichever comes first: such a card, asked every
    5 s, or the heavy turn as before (Whisper then takes a card, or the processor). .gpu: the card claimed, else None."""

    def __init__(self, job, need=None):
        self.job, self.need, self.gpu, self.heavy = job, need, None, False

    def _gone(self):
        with jobs_lock:
            return self.job is not None and bool(self.job.get("cancel"))

    def _running(self):
        if self.job is not None:
            with jobs_lock:
                self.job["status"] = "running"

    def __enter__(self):
        whisper_lock.acquire()
        try:
            while True:
                if self._gone():
                    raise Cancelled(OFF_QUEUE)
                try:
                    self.gpu, _ = free_gpu(self.need, why="Whisper", unload=False, spill=False)
                except RuntimeError:
                    self.gpu = None
                if self.gpu is not None:
                    self._running()
                    return self
                if heavy.acquire(timeout=5):
                    self.heavy = True
                    TURN["job"] = self.job              # HERESY 2319
                    if self._gone():
                        raise Cancelled(OFF_QUEUE)
                    self._running()
                    return self
        except BaseException:
            if self.heavy:
                heavy.release()
                self.heavy = False
            whisper_lock.release()
            raise

    def __exit__(self, *exc):
        try:
            unclaim()                                   # HERESY 1376b: its card's claim goes with its turn
            if self.heavy:
                TURN["job"] = None                      # HERESY 2319
                heavy.release()
        finally:
            whisper_lock.release()
        return False


whisper_lock = threading.Lock()
# HERESY 1376: the cards given to jobs a moment ago, each with the need it was given for, held 90 s: a job's process takes its memory
# some seconds after its card is chosen, and the jobs no longer all wait behind one turn; a job's claims go with its turn (1376b: an
# Artist run's claim outlived the run, and the Whisper after it went to the processor beside an empty card)
CLAIMS, claims_lock, CLAIM_S = [], threading.Lock(), 90


def claimed():
    """HERESY 1376: the MiB claimed on each card these 90 s, {index: MiB} (the lock held by the caller)."""
    now = time.time()
    CLAIMS[:] = [c for c in CLAIMS if c[2] > now]
    out = {}
    for card, mb, *_ in CLAIMS:
        out[card] = out.get(card, 0) + mb
    return out


def unclaim():
    """HERESY 1376b: the claims this thread made, gone with its turn."""
    me = threading.get_ident()
    with claims_lock:
        CLAIMS[:] = [c for c in CLAIMS if c[3] != me]


def _pick(allowed, back, need, claim, held=None):
    """HERESY 1376: the guard's pick with the claims off each card's room; the card claimed for the need when it is given. HERESY
    1378: held, {index: MiB} of the job's own process already on a card (a kept painter), counted as free there."""
    with claims_lock:
        card, cards = gpu_guard.pick(allowed, fallback=back, need_mb=need, less=claimed(), held=held)
        if card and claim:
            CLAIMS.append((card["index"], need, time.time() + CLAIM_S, threading.get_ident()))
    return card, cards


def job_cancel(key):
    """A job that waits for a card, off the queue; one already running is refused (it has its own Stop where it shows)."""
    with jobs_lock:
        job = jobs.get(key)
        if not job:
            raise FileNotFoundError("no such job in the queue")
        if job.get("status") != "queued":
            raise ValueError("it is already running: only a waiting job comes off the queue")
        jobtable.stop(job)
        job.update(status="failed", error=OFF_QUEUE, ended=time.time())
    _end_processes(job)                                # HERESY 3573: one that readies its sound (ffmpeg) before its turn has a process already
    _kind, what, name = job_says(key, job)
    act_say(" \u00b7 ".join(x for x in (what, name, OFF_QUEUE) if x))
    return {"cancelled": key}


# HERESY 3573 (the audit of 28.12.2026, A-04 and A-43): every job of the lab can be stopped from where it is shown and from the queue. A job's thread knows
# the job it works for and those that asked for it (_TL.jobs), and every process it starts is kept under them (_OwnedPopen); Stop marks the job, ends its
# processes with what they started, and nothing more is started for it: a stopped one that waited for its turn leaves the line at once.
JOB_PROCS = {}                                       # id(job) -> its live processes (OWN_LOCK)
JOB_PARTS = {}                                       # id(job) -> what it writes until it is whole: a folder or files, gone with a job that ends without its result
job_gone = jobtable.gone                             # a job stopped or taken off the queue: nothing more is started for it


def _sweep(job):
    """What the job left half made, gone. One taken off the queue before it began made nothing: what stands under a name that is not its own alone (stems-four,
    a take's spectrum) is another's then; a name with its own stamp in it is always its own."""
    with OWN_LOCK:
        parts = JOB_PARTS.pop(id(job), ())
        began = bool(JOB_PROCS.get(id(job))) or job.get("status") == "running" or bool(re.search(r"\d{8}-\d{6}", str(job.get("id") or "")))
    for p in parts if began else ():
        if Path(p).is_dir():
            shutil.rmtree(p, ignore_errors=True)
        else:
            Path(p).unlink(missing_ok=True)


def job_failed(job, e, **more):
    """A job's end by an exception, as its pollers read it: its own words; stopped by hand, that and no «failed: …» of the tool that was ended."""
    _sweep(job)                                        # before its end is told: the press after it may write there at once
    if job_gone(job):
        job.update(status="cancelled" if job.get("kind") == "video" else "failed", stage="", ended=time.time(),
                   error="stopped" if job.get("kind") == "video" else job.get("error") if job.get("error") == OFF_QUEUE else STOPPED)   # 3513: a film's page knows «cancelled»
        return
    job.update(status="failed", error=str(e) or e.__class__.__name__, ended=time.time(), **more)


def _end_processes(job):
    """The job's live processes ended, each with what it started; one that lingers five seconds is killed. How many there were."""
    with OWN_LOCK:
        ps = [p for p in JOB_PROCS.get(id(job), []) if p.poll() is None]
    for p in ps:
        try:
            tree = winx.end_tree(p.pid)
        except (OSError, RuntimeError, subprocess.SubprocessError):   # RuntimeError: asked from the stopped job's own thread, which starts no process (Windows' taskkill)
            tree = []
            try:
                p.terminate()
            except OSError:
                pass

        def late(p=p, tree=tree):
            if p.poll() is None:
                p.kill()
            winx.kill_left(tree)
        t = threading.Timer(5, late)
        t.daemon = True
        t.start()
    return len(ps)


ENDED_ALREADY = "it has ended already: nothing was left to stop"


def job_stop(key):
    """POST /jobs/stop {key}: any job of the lab, waiting or running, as /activity names it: off the queue, or ended where it works. {stopped, was}.
    One whose result is on its way into its place (jobtable.lands) has ended: said so, never «Stopped» over a thing that is made."""
    key = str(key or "")
    kind, _, rest = key.partition(":")
    if kind == "train":
        return dict(training.stop(KIT, rest) or {}, stopped=key, was="running")
    if kind == "listen":
        return dict(training.listen_stop(rest), stopped=key, was="running")
    with jobs_lock:
        job = jobs.get(key)
        was = (job or {}).get("status")
    if was not in ("queued", "running") or job.get("landed"):
        raise FileNotFoundError(ENDED_ALREADY)
    if kind == "artist":                              # its own Stop: the pictures it finished stay (1270)
        artist.stop(rest)
        return {"stopped": key, "was": was}
    if kind == "reader" and reader and was == "running":
        if not reader.stop({"id": rest})["live"]:
            raise FileNotFoundError(ENDED_ALREADY)
        return {"stopped": key, "was": was}
    if kind == "voice":
        voiceguard.stop(rest)
        return {"stopped": key, "was": was}
    if kind == "daw":
        daw_stop(*rest.split(":", 1))
        return {"stopped": key, "was": was}
    if was == "queued":
        try:
            job_cancel(key)
            return {"stopped": key, "was": was}
        except (ValueError, FileNotFoundError):       # it began, or ended, meanwhile
            with jobs_lock:
                was = job.get("status")
            if was != "running":
                raise FileNotFoundError(ENDED_ALREADY)
    if not jobtable.stop(job, "cancel", "stopping", "said"):   # said: here, so the look of the activity does not say it twice
        raise FileNotFoundError(ENDED_ALREADY)
    with jobs_lock:
        passes = [v for k, v in jobs.items() if kind == "midiexport" and k.startswith((f"midi:{rest}:", f"stems:{rest}:")) and v.get("status") in ("queued", "running")]
    for v in passes:                                  # the passes a MIDI export asked for (2913) go with it, their programs too
        if jobtable.stop(v, "cancel", "stopping"):
            _end_processes(v)
    own = job.get("engine_job") if kind == "backing" and ":read:" in key else None   # a score it asked of the engine for itself; a song sung for it has a Stop of its own
    if own:
        try:
            _engine_ask(f"/job?id={urllib.parse.quote(str(own))}&cancel=1", b"")
        except (OSError, ValueError):
            pass
    _end_processes(job)
    _kind, what, name = job_says(key, job)
    act_say(" \u00b7 ".join(x for x in (what, name, STOPPED) if x))
    return {"stopped": key, "was": was}


STOPPED_KEPT_S = 15                                  # a stopped job is told to whoever asks for this long, then forgotten: the next press starts anew


def forget_stopped():
    """The jobs stopped by hand that no poller read leave the table (a failed one stays until it is read: it has something to say)."""
    now = time.time()
    with jobs_lock:
        for k in [k for k, v in jobs.items() if v.get("status") in ("failed", "cancelled") and job_gone(v) and (v.get("quiet") or now - (v.get("ended") or now) > STOPPED_KEPT_S)]:
            jobs.pop(k, None)


# HERESY 3573 (its reader's review, 29.12.2026: a second page's look, or the first one's after the job was forgotten, began a stopped split anew): a page
# asks after a long work with the very address that starts it. The address says now by whom it is asked, &by=:
#   press   a hand: how the one before ended is no answer; it starts, or it is the job already going
#   look    whoever waits for it: never starts anything. The job, what it made, or how it ended (for a day, jobtable.ended); nothing known, that
#   self    the Studio's own wish (the sections of a take that plays, the guards): starts, unless a hand stopped the last one
#   (none)  an asker from before, or the API: a failed job is told once, the next ask starts anew, as it was
GONE_JOB = "it runs no longer, and how it ended is not known: the lab was started again since, or a day went by"


@contextlib.contextmanager
def asked_by(who):
    """This thread's asks are WHO's until the block ends."""
    was = getattr(_TL, "by", "")
    _TL.by = who if who in ("press", "look", "self") else ""
    try:
        yield
    finally:
        _TL.by = was


def standing(key, force=False, stale=lambda job: False):
    """(under jobs_lock) the job that answers this ask, or None: go on to what is made, then to a new job. stale(job): its failure is true no longer (3556)."""
    by = getattr(_TL, "by", "")
    job = jobs.get(key)
    if job and job.get("status") in ("queued", "running"):
        return dict(job)
    if job:
        jobs.pop(key)                                   # the table remembers how it ended, for the next who looks
    if by == "look":
        return jobs.ended(key)
    if by == "self":
        was = jobs.ended(key)
        return was if was and job_gone(was) else None if not job or force or stale(job) else dict(job)
    return None if not job or force or by == "press" or stale(job) else dict(job)


def only_looked():
    """(under jobs_lock, right before a new job is made) what a look hears where nothing runs, nothing is made and nothing is known; None: make it."""
    return {"status": "failed", "error": GONE_JOB, "gone": True} if getattr(_TL, "by", "") == "look" else None


ENGINE_URL = "http://127.0.0.1:" + os.environ.get("YUE2CPP_PORT", "7777")


def engine_unload(why):
    """HERESY 1297 (Viktor 10.10.2026: «На единственной видеокарте нужно автоматом выгружать модели, если другие задания требуют
    загрузку иных весов. Иначе никак»): the Studio's engine lets its models go when it is idle and holds some, so a job that needs
    the card gets it; they load again with the next song. The MiB freed: 0 when there was nothing to free, or the engine renders,
    or it does not answer (the job then waits as before). The engine shows no queue, only «busy»: it must be idle at two looks
    three seconds apart, so the page's next take, sent the moment one ends, is not left without its models."""
    import urllib.request
    try:
        for look in (0, 1):
            if look:
                time.sleep(3)
            with urllib.request.urlopen(ENGINE_URL + "/hardware", timeout=5) as _resp:   # HERESY 3469: the answer's socket closed on every path
                hw = json.load(_resp)
            if hw.get("busy") or (hw.get("loaded_bytes") or 0) < 256 * 2 ** 20:
                return 0
        req = urllib.request.Request(ENGINE_URL + "/unload", data=b"{}", method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as _resp:   # HERESY 3469: the answer's socket closed on every path
            r = json.load(_resp)
        freed = int(r.get("freed_mb") or 0) if r.get("applied") else 0
    except (OSError, ValueError):
        return 0
    if freed:
        act_say(f"the engine's models left its card for {why} ({freed} MB): they load again with the next song")
        time.sleep(1.5)                                  # the driver hands the memory back
    return freed


def engine_unload_for_arc(why):
    """HERESY 2463: a lab job going to the Intel Arc (the Narrator's Drama): the Studio's writer leaves the card first (one process on the Arc at a
    time), then the engine's idle models, as engine_unload."""
    writer_llm.yield_arc(why)
    return engine_unload(why)


def arc_yield(why):
    """HERESY 3073 (the review): work going to the Studio's engine gets the Intel Arc first: the Studio's writer leaves it (2463), and a reading of the
    Narrator there gives it back where the engine is on that card (the reading waits and reads again after; reader.yield_arc). True when either
    was there."""
    w = writer_llm.yield_arc(why)
    r = bool(reader and reader.yield_arc(why))
    return w or r


# HERESY 1370b: a lab for tests keeps to its own cards (no fallback to any card the guard passes)
JOBS_ROLE_ONLY = os.environ.get("LAB_JOBS_ROLE_ONLY") == "1"


def free_gpu(need=None, role="jobs", why="a lab job", only=None, claim=True, unload=True, spill=False, held=None):
    """A card for a job, through the guard (HERESY 1112, 1113): no heavy stranger on it (a service above 2 GiB), and room
    for the job.
    The cards given to `role` (HERESY 1091: user/gpus.json), the most free first. HERESY 1378b: the lab's jobs keep to their
    own cards as training does (spill True, asked by no one now, would let them take any card the guard passes, the Studio's
    among them). None will do: refused aloud, card by card."""
    need = need or NEED_MB
    # HERESY 1376: claim, the card held for the need 90 s (a look that only asks claims nothing); unload False, the idle engine's
    # models not asked to go; spill (1378b: False by default), the role's own cards only
    try:
        allowed = gpu_roles.load(KIT, training.gpus()).get(role) or []
        back = role == "jobs" and not JOBS_ROLE_ONLY and spill
        if only is not None:                            # HERESY 1370b: that card or none (a kept painter's)
            allowed, back = [c for c in allowed if c == only] if allowed else [only], False
        card, cards = _pick(allowed, back, need, claim, held)
        if not card:
            # HERESY 3533: a card too small is not a busy one, no waiting and no unloading ends it: said so, before the idle engine is asked for its
            # models (3354's lesson at the Trainer's start). With spill any card may take it
            most, limited = gpu_guard.ceiling(cards, () if back else allowed)
            if most and need > most:
                raise cards_busy.CardTooSmall(need, most, limited, why if why != "a lab job" else "this")
        if not card and only is None and unload and engine_unload(why):   # HERESY 1297: the idle engine's models make room, then the guard again
            card, cards = _pick(allowed, back, need, claim, held)
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"the cards could not be read: {e}")
    if not card:
        # HERESY 3020: a CardsBusy (a RuntimeError: every caller that caught the refusal still does), who holds the cards after its words
        held = cards_busy.holders()
        raise cards_busy.CardsBusy(f"no card can take this now (it needs {need} MB): {gpu_guard.verdict(cards)}."
                                   " Engine \u2192 GPUs says which card does what" + (f" \u00b7 held by {cards_busy.said(held)}" if held else ""), need, held)
    return card["index"], card["free_mb"]


_TORCH_CARDS = []


def torch_sees_cards():
    """HERESY 2986 (the check of 2984, 25.11.2026: the upscale ran on the processor where torch saw no card, its job and manifest naming the card
    the guard gave): whether the Studio's torch reads on a card at all (2686's CPU wheels do not), asked once of the lab's Python by NVML's count,
    no card touched. When it cannot be asked: True, said in the log, and the card as before (the job itself then says what fails)."""
    if not _TORCH_CARDS:
        try:
            p = subprocess.run([str(LAB_PY), "-c", "import torch; print(torch.cuda.is_available())"], capture_output=True, text=True, timeout=180,
                               env=dict(os.environ, PYTORCH_NVML_BASED_CUDA_CHECK="1"), stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
            said = (p.stdout or "").strip().splitlines()[-1:]
        except (OSError, subprocess.SubprocessError) as e:
            p, said = None, [str(e)]
        if p is None or p.returncode or said not in (["True"], ["False"]):
            print(f"torch could not be asked for its cards ({(said or ['no answer'])[-1][:200]}): a card the guard gives is named", file=sys.stderr, flush=True)
            return True
        _TORCH_CARDS.append(said == ["True"])
    return _TORCH_CARDS[0]


def card_unused(state=None):
    """HERESY 3599 (31.12.2026, a folder installed before its NVIDIA driver: stems and Whisper on the processor for good, beside an idle RTX 3090, and
    nothing said so): whether a card answers that the card's packages would run on (PyTorch's CUDA 12.8 begins at compute 7.5, install.ps1's rule) while
    the packages here are the processor's. On Windows alone: there RuachStudio.exe offers them at its start. 3603: asked of machine.cards(), the one
    look that carries the compute; gpus_state()'s cards never did, so the answer was always no."""
    if os.name != "nt" or torch_sees_cards():
        return False
    try:
        cards = machine.cards() if state is None else state.get("cards")
        return any(float(str(c.get("compute") or 0)) >= 7.5 for c in cards)
    except (AttributeError, TypeError, ValueError, OSError, RuntimeError):
        return False


def card_or_processor(need, why=""):
    """HERESY 2984 (the Windows VM's run of every model, 25.11.2026: the Refiner's stems and upscale refused with «no nvidia-smi here»): a
    card for a model job as free_gpu gives it, or (None, None) on a machine with no NVIDIA card at all, where the processor is the one way
    there is (as 2677's split of a backing). Cards that are there but busy are refused aloud, as before."""
    if not torch_sees_cards():                        # HERESY 2986: torch here reads on the processor: no card named, held or emptied for it
        return None, None
    try:
        return free_gpu(need, **({"why": why} if why else {}))
    except RuntimeError as e:
        if not winx.no_card(e):                       # HERESY 3534: nvidia-smi here and no card listed is no card too
            raise
        return None, None


_TORCH_HERE = {"at": 0.0, "v": None}


def torch_here():
    """HERESY 3537: whether the lab's Python has PyTorch at all (the AppImage carries none): asked of it once, a «no» again after a minute (it may be
    installed meanwhile). When it cannot be asked: True, and the job itself says what fails."""
    if _TORCH_HERE["v"] or (_TORCH_HERE["v"] is False and time.time() - _TORCH_HERE["at"] < 60):
        return _TORCH_HERE["v"]
    try:
        p = subprocess.run([str(LAB_PY), "-c", "import importlib.util as u; print(bool(u.find_spec('torch')))"], capture_output=True, text=True, timeout=60,
                           stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        said = (p.stdout or "").strip().splitlines()[-1:]
    except (OSError, subprocess.SubprocessError):
        said = []
    if said not in (["True"], ["False"]):
        return True
    _TORCH_HERE.update(at=time.time(), v=said == ["True"])
    return _TORCH_HERE["v"]


def job_ceiling():
    """HERESY 3533: (MB, limited), the most a job of the lab could have on a card given to it, however empty (gpu_guard.ceiling); (0, False) with no
    card and where the cards cannot be read."""
    try:
        return gpu_guard.ceiling(gpu_guard.snapshot(), gpu_roles.load(KIT, training.gpus()).get("jobs") or [])
    except (OSError, subprocess.SubprocessError, RuntimeError, ValueError):
        return 0, False


def needs_card(what, need=0, kind="", name=""):
    """HERESY 3534: a room that runs on an NVIDIA card alone, asked before anything is queued: NoCard on a computer with none (what does work there
    named), CardTooSmall, its offer made, where no card here holds NEED even empty. Cards there and busy, or not read now, pass: the room's own way
    says those."""
    try:
        cards = gpu_guard.snapshot()
    except RuntimeError as e:
        if winx.no_card(e):
            raise cards_busy.no_card(what)
        return
    except (OSError, ValueError, subprocess.SubprocessError):   # a card that says «[N/A]» for its memory is there
        return
    if need:
        most, limited = gpu_guard.ceiling(cards, gpu_roles.load(KIT, training.gpus()).get("jobs") or [])
        if most and need > most:
            raise cards_busy.CardTooSmall(need, most, limited, what).offer(kind or "job", name)


CARDS_UNREAD = ""     # HERESY 3464 (the audit, 17.12.2026): why more_gpus could not read the cards last time (nvidia-smi failed), "" when it could


def more_gpus(need, exclude=(), most=1, role="jobs"):
    """HERESY 1354: the other cards given to `role` with room for `need` now, the most free first; never a card of another role (no
    fallback): the Artist spreads a run's pictures over them."""
    if most < 1:
        return []
    global CARDS_UNREAD
    try:
        allowed = gpu_roles.load(KIT, training.gpus()).get(role) or []
        cards = gpu_guard.snapshot()
    except (OSError, subprocess.SubprocessError, RuntimeError) as e:
        CARDS_UNREAD = winx.said(e)                     # HERESY 3464: said in the refusal, not a bare «no card free»
        return []
    CARDS_UNREAD = ""
    with claims_lock:                                   # HERESY 1376: the claims off each card's room; the cards given claimed
        less = claimed()
        good = [c for c in cards if c["ok"] and c["index"] in allowed and c["index"] not in exclude and
                (c["room_mb"] - less.get(c["index"], 0) >= need or (not less.get(c["index"]) and gpu_guard.empty_fits(c, need)))]
        out = [c["index"] for c in sorted(good, key=lambda c: -(c["room_mb"] - less.get(c["index"], 0)))][:most]
        CLAIMS.extend((i, need, time.time() + CLAIM_S, threading.get_ident()) for i in out)
    return out


def job_cards():
    """HERESY 1354: the room of each card given to the lab's jobs (its limit, else its whole memory, less the CUDA runtime's), MiB: what
    a painter could have there."""
    try:
        allowed = gpu_roles.load(KIT, training.gpus()).get("jobs") or []
        return [int(c.get("limit_mb") or c["total_mb"]) - gpu_guard.SPARE_MB for c in gpu_guard.snapshot() if c["index"] in allowed]
    except (OSError, subprocess.SubprocessError, RuntimeError, KeyError, TypeError):
        return []


ART_WAIT_S = 3 * 3600              # HERESY 1167: how long an artwork waits in the queue for a card


def wait_card(job, need, what, held=None, offer=None, until=None):
    """HERESY 1167 (Viktor: «Artwork не ставится в очередь»): a job that needs a card stands in the queue until one has
    room for it, instead of failing at once. The guard is asked every ten seconds, outside the lab's one heavy lock (the
    other jobs go on meanwhile); its verdict is kept in the job (job["waiting"]) and said in the activity once; taken off
    the queue (POST /jobs/cancel) the job ends; after ART_WAIT_S it fails, saying why. HERESY 3073: offer(CardsBusy), the job's own
    offer for the busy dialog (the Reader's other tiers), else a wait; until(), true when the job was moved elsewhere meanwhile: None then.
    HERESY 3543 (the first real reel, 27.12.2026: a film ordered for the night would be cut without its pictures after three hours, while MiniMax H3 in the
    same order waits as long as it takes): job["patient"], a drawing of such an order: it waits with no end, through cards that cannot be read too, says
    why all the while, and only a Stop, or a card that could never hold it, ends the wait."""
    t0, said = time.time(), False
    try:                                               # HERESY 1331: a job no card here could take even empty is refused at once
        allowed = gpu_roles.load(KIT, training.gpus()).get("jobs") or []
        # HERESY 1386: a card's VRAM limit is its ceiling for good (a job above it waited for ever, and a painter that could stream
        # from RAM never did): the largest card is the largest ceiling, its size or its limit. HERESY 3533: a card a stranger's service holds counts
        # too (it is busy, not small: the service may leave)
        most, limited = gpu_guard.ceiling(gpu_guard.snapshot(), allowed)
    except RuntimeError as e:
        if winx.no_card(e):                            # HERESY 3534: no card at all: three hours in the queue would bring none
            raise cards_busy.no_card(what.split(" \u00b7 ")[0])
        most, limited = 0, False
    except (OSError, subprocess.SubprocessError):
        most, limited = 0, False
    if most and need > most:
        raise cards_busy.CardTooSmall(need, most, limited, words=f"no card here can take this (it needs {need} MB; the largest card holds {most + gpu_guard.SPARE_MB} MiB"
                                      + (" under its limit" if limited else "") + f", {gpu_guard.SPARE_MB} of them the CUDA runtime's): fewer adapters, a smaller quant, or a larger card")
    unread = 0                                         # HERESY 3534: looks in a row that could not read the cards at all
    while True:
        if job.get("cancel"):
            raise Cancelled(OFF_QUEUE)
        if until is not None and until():               # HERESY 3073: moved elsewhere by the busy dialog (the Reader's processor or Arc)
            job.pop("busy", None)
            return None
        try:
            # HERESY 1376: a look, not a pick: the turn asks again; 1378: held (or a function giving it, asked each time), the job's
            # own process on a card
            got = free_gpu(need, why=what, claim=False, held=held() if callable(held) else held)
            job.pop("busy", None)
            return got
        except RuntimeError as e:
            if isinstance(e, cards_busy.CardTooSmall):    # HERESY 3533: a limit set meanwhile, or the large card gone: no wait ends it
                raise
            if winx.no_card(e):
                raise cards_busy.no_card(what.split(" \u00b7 ")[0])
            unread = 0 if isinstance(e, cards_busy.CardsBusy) else unread + 1
            if unread >= UNREAD_LOOKS and not job.get("patient"):   # a driver that does not answer frees no card: said after a minute, not after three hours
                raise RuntimeError(f"the cards could not be read {unread} times in a row, so nothing here waits for them: {e}")
            if time.time() - t0 > ART_WAIT_S and not job.get("patient"):
                raise RuntimeError(f"no card came free in {ART_WAIT_S // 3600} hours: {e}")
            job["waiting"] = str(e)
            if isinstance(e, cards_busy.CardsBusy):     # HERESY 3020 (the review): who holds the cards, for the page's dialog (wait, or off the queue)
                job["busy"] = offer(e) if offer else cards_busy.offer(job.get("kind") or "", what, need, e.holders)
            if not said:                               # the activity says «waits for a card» itself: here, why
                act_say(f"{what} · {e}")
                said = True
            time.sleep(CARD_LOOK_S)


CARD_LOOK_S = 10                   # HERESY 3020: how often a job that waits for a card asks the guard again
UNREAD_LOOKS = 6                   # HERESY 3534: so many looks in a row that cannot read the cards end a wait


@contextlib.contextmanager
def card_turn(job, need, kind, name, what, cpu=False, mode=""):
    """HERESY 3020: a model job's card and its turn, as the user chose when the cards were busy (job["hw"]): "" a card the guard gives (none on a
    machine with no NVIDIA card: the processor, 2984), refused with a CardsBusy that offers what this job can do instead; "cpu" the processor
    (only where cpu: the model runs there); "wait" in the queue until a card has room (wait_card, outside the heavy turn: its Stop is the queue's,
    and the activity says why it waits), then its turn. Yields the card, or None for the processor; job["gpu"] set."""
    hw = job.get("hw") or ""
    while True:
        if hw == "wait":
            try:
                wait_card(job, need, what)
            except cards_busy.CardTooSmall as e:       # HERESY 3533: said at once, with what this job can do instead
                raise e.offer(kind, name, cpu, mode)
        with turn(job):
            job["status"] = "running"
            if hw == "cpu" and cpu:
                gpu = None
            else:
                try:
                    gpu, _free = card_or_processor(need, ACT_SAY.get(kind, ""))
                except cards_busy.CardsBusy as e:
                    if hw == "wait" and not isinstance(e, cards_busy.CardTooSmall):   # taken meanwhile: back to waiting
                        job["status"] = "queued"
                        continue
                    raise e.offer(kind, name, cpu, mode)
            job.pop("waiting", None)
            job["gpu"] = gpu
            job.pop("packages", None)
            job["where"] = "processor" if gpu is None else ""   # HERESY 3599: said while it runs, not after it
            if gpu is None and card_unused():
                job["packages"] = True
            yield gpu
            return


def video_busy(kind, name, need, words):
    """HERESY 3020 (the review, 26.11.2026: the Videographer's SeedVR2 and H3 said «no card free … now» and nothing else): their refusal with who holds the
    cards and the offer (a wait for a card, or Cancel: neither model runs on the processor or the Arc here), for a 409 the room's dialog reads."""
    held = cards_busy.holders()
    if CARDS_UNREAD:                                    # HERESY 3464: the cards unread is no busy card: the reason said
        words += f" \u00b7 the cards could not be read ({CARDS_UNREAD})"
    e = cards_busy.CardsBusy(words + (f" \u00b7 held by {cards_busy.said(held)}" if held else ""), need, held).offer(kind, name)
    return {"error": str(e), "busy": e.busy}


def video_wait(name, what, need, cards_now, start):
    """HERESY 3020: the Videographer's job waits for a card (the user chose it in the dialog): a job of the queue (video:<take>:<what>), so the bar's
    activity says it waits and why, with the queue's Stop (POST /jobs/cancel); the cards asked every CARD_LOOK_S, and when one has room the room's own
    start runs as its button would have (start(cards)); after ART_WAIT_S it fails, saying why. Its record."""
    key = f"video:{name}:{what}"
    with jobs_lock:
        old = jobs.get(key)
        if old and old.get("status") == "queued":
            return dict(old, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "video", "hw": "wait", "label": what}
        jobs[key] = job

    def work():
        t0, said = time.time(), False
        try:
            while True:
                if job.get("cancel"):
                    raise Cancelled(OFF_QUEUE)
                cards = cards_now()
                if cards:
                    jobtable.lands()
                    start(cards)
                    break
                held = cards_busy.holders()
                job["waiting"] = (f"the cards could not be read ({CARDS_UNREAD})" if CARDS_UNREAD else f"no card has {need} MB free now") + \
                    (f" \u00b7 held by {cards_busy.said(held)}" if held else "")
                if time.time() - t0 > ART_WAIT_S:
                    raise RuntimeError(f"no card came free in {ART_WAIT_S // 3600} hours: {job['waiting']}")
                if not said:                               # the activity says «waits for a card» itself: here, why
                    act_say(f"{ACT_SAY['video']} · {name} · {what} · {job['waiting']}")
                    said = True
                time.sleep(CARD_LOOK_S)
        except Exception as e:  # noqa: BLE001 - said in the activity (FAILED) and the job's record
            job.update(status="failed", error=OFF_QUEUE if job_gone(job) else winx.said(e), ended=time.time())
        with jobs_lock:
            if jobs.get(key) is job:
                jobs.pop(key)
    _spawn(work, job)
    return dict(job, name=name)


def behind_training(env, cmd):
    """HERESY 3020: a model job sent to the processor beside a training goes behind it (2914's rule: nice 19, 8 threads): (env, cmd)."""
    if not training_now():
        return env, cmd
    env = dict(env, OMP_NUM_THREADS=str(CPU_BESIDE_TRAINING), MKL_NUM_THREADS=str(CPU_BESIDE_TRAINING))
    return env, winx.nice(19) + cmd


def cards_ask(kind, name, mode=""):
    """HERESY 3020: GET /cards/ask: whether a job of that kind would find a card now, asked before it is sent (a look: nothing claimed, the engine's
    models left where they are): {"free": true}, or {"busy": the offer} for the page's dialog. The idle engine's models on a card make room when the
    job asks itself: then free, and the job says it if they did not."""
    if kind not in CARD_KINDS:
        raise ValueError("kind is " + ", ".join(CARD_KINDS))
    need, cpu = CARD_KINDS[kind][0](mode), CARD_KINDS[kind][1]
    if not torch_sees_cards():
        return {"free": True, "processor": True}
    try:
        gpu, _free = free_gpu(need, why=kind, claim=False, unload=False)
        return {"free": True, "gpu": gpu}
    except cards_busy.CardTooSmall as e:               # HERESY 3533: the engine's models leaving would not make it larger
        return {"busy": e.offer(kind, name, cpu, mode).busy}
    except cards_busy.CardsBusy as e:
        if engine_room(need):                          # HERESY 3020 (the review): only when its models leaving would make room
            return {"free": True, "engine": True}
        return {"busy": e.offer(kind, name, cpu, mode).busy}
    except RuntimeError as e:
        if winx.no_card(e):
            return {"free": True, "processor": True}
        raise


def engine_room(need):
    """HERESY 3020 (the review, 26.11.2026: the ask said free as soon as the Studio's engine held any card, though a training held the others and the engine
    could not make room, and the upscale then failed in silence): whether the idle engine's models leaving (engine_unload, as the job itself would ask)
    would make room for need on a card of the lab's jobs: a card the engine alone holds, its room there plus the engine's MiB reaching need, the engine
    idle and holding models now. False when it renders, holds nothing, or cannot be asked."""
    import urllib.request
    try:
        with urllib.request.urlopen(ENGINE_URL + "/hardware", timeout=5) as _resp:   # HERESY 3469: the answer's socket closed on every path
            hw = json.load(_resp)
    except (OSError, ValueError):
        return False
    if hw.get("busy") or (hw.get("loaded_bytes") or 0) < 256 * 2 ** 20:
        return False
    try:
        allowed = gpu_roles.load(KIT, training.gpus()).get("jobs") or []
        cards = {c["index"]: c for c in gpu_guard.snapshot()}
    except (OSError, subprocess.SubprocessError, RuntimeError):
        return False
    engine, other = {}, set()
    for pid, card, mb in cards_busy.gpu_apps():
        if cards_busy.unit_of(pid) == "ruach-studio":
            engine[card] = engine.get(card, 0) + mb
        else:
            other.add(card)
    with claims_lock:
        less = claimed()
    return any(i in allowed and i in cards and i not in other and int(cards[i].get("room_mb") or 0) - less.get(i, 0) + mb >= need for i, mb in engine.items())


# HERESY 3020: (MB by its mode, runs on the processor too) of the jobs the page asks about first; HERESY 3533: by card_needs.py, as the jobs themselves ask
CARD_KINDS = {"stems": (lambda mode: card_needs.stems(mode if mode in ("vocals", "four", "six", "eight") else "vocals"), True),
              "upscale": (lambda mode: card_needs.upscale(job_ceiling()[0])[0], True)}


LORA_LOCK = threading.Lock()


def lora_cache(save=None):
    """HERESY 1316: the adapters' hashes and the ones Civitai does not know (CACHE/artist-loras.json); with save, written."""
    p = CACHE / "artist-loras.json"
    if save is not None:
        CACHE.mkdir(exist_ok=True)
        tmp = Path(str(p) + ".part")
        tmp.write_text(json.dumps(save), encoding="utf-8")
        os.replace(tmp, p)
        return save
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def heard_on(raw, name, gpu, why):
    """HERESY 3532: (card, words) a Whisper job's answer was really heard on: the processor, though a card was given, where the card could not be used
    (its libraries, its driver, its memory); said in the activity, so the wait has its reason. raw: the answer's file, or the answer read."""
    try:
        w = raw if isinstance(raw, dict) else json.loads(Path(raw).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return gpu, why
    if gpu == "cpu" or w.get("device") != "cpu":
        return gpu, why
    act_say(f"Whisper · {name} · heard on the processor: {w.get('why') or 'the card could not be used'}")
    return "cpu", "on the CPU: " + (w.get("why") or "the card could not be used")


def whisper_env(gpu=None):
    """HERESY 1141: the environment for a Whisper job: a card the guard gives, else the CPU (int8, slower: about the
    song's own length on 16 threads), said in the job's result. (env, device, why). HERESY 1376: gpu, the card its turn claimed."""
    base = dict(os.environ, LD_LIBRARY_PATH=f"{NV}/cudnn/lib:{NV}/cublas/lib:" + os.environ.get("LD_LIBRARY_PATH", ""))
    try:
        if gpu is None:
            gpu, _ = free_gpu()
        return dict(base, CUDA_VISIBLE_DEVICES=str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID", WHISPER_DEVICE="cuda"), gpu, ""
    except RuntimeError as e:
        cpu = dict(base, CUDA_VISIBLE_DEVICES="", WHISPER_DEVICE="cpu")
        if training_now():                              # HERESY 2914: beside a training, behind it: nice 19, 8 threads
            cpu.update(WHISPER_CPU_THREADS=str(CPU_BESIDE_TRAINING), WHISPER_NICE="19", OMP_NUM_THREADS=str(CPU_BESIDE_TRAINING),
                       MKL_NUM_THREADS=str(CPU_BESIDE_TRAINING))
            return cpu, "cpu", f"on the CPU behind the training ({CPU_BESIDE_TRAINING} threads, nice 19): {e}"
        return cpu, "cpu", f"on the CPU: {e}"


# HERESY 2914 (the lead 20.11.2026, after the timing ran at 1400 % CPU beside a training: «CPU work beside the training goes at nice 19 with
# a thread cap (OMP_NUM_THREADS / cpu_threads ≤ 8), which is the rule after 23.10's stalled chain»): a training under way on this machine, the
# Trainer's own runs or a ruach-train-* unit (the long runs outside the Studio), asked at most every 10 s
CPU_BESIDE_TRAINING = 8
_TRAINING = {"at": 0.0, "now": False}


def training_now():
    if time.time() - _TRAINING["at"] < 10:
        return _TRAINING["now"]
    now = False
    try:
        now = any(j.get("status") in ("running", "stopping") for j in training.RUNS.values())
    except Exception:                                    # the units below say it then
        now = False
    if not now:
        try:
            p = subprocess.run(["systemctl", "--user", "list-units", "ruach-train-*", "--state=active", "--no-legend", "--plain"],
                               capture_output=True, text=True, timeout=5, encoding="utf-8", errors="replace")
            now = bool(p.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            now = False
    _TRAINING.update(at=time.time(), now=now)
    return now


LIVE_ROLES = {"at": 0.0, "value": None}


def live_roles():
    """HERESY 1264: what each card is given to and what trains on it, for the live graphs' labels; read again every 15 s."""
    if LIVE_ROLES["value"] is None or time.time() - LIVE_ROLES["at"] > 15:
        try:
            s = gpus_state()
            r = s["roles"]
            now = s["studio_now"] if s.get("studio_now") is not None else s.get("studio_vk")   # HERESY 3114: else the Vulkan GPU the engine holds
            LIVE_ROLES["value"] = {"studio": now if now is not None else r["studio"],
                                   "train": r["train"], "jobs": r["jobs"], "training": s.get("training", {})}
        except Exception as e:                          # the graphs go on without their labels
            LIVE_ROLES["value"] = {"error": str(e)}
        LIVE_ROLES["at"] = time.time()
    return LIVE_ROLES["value"]


def gpus_now():
    """HERESY 1091: the cards, what each is given to, what runs on it now; the Studio's card as saved and as
    running (they differ until a restart); and whether the Studio's card is training (the page waits then).
    HERESY 2060: the probe itself (three nvidia-smi, systemctl, the runs' cards); gpus_state() shares what it saw."""
    cards = training.gpus()
    try:
        others = gpu_live.others()                      # HERESY 3114
    except Exception as e:  # noqa: BLE001   the CUDA cards' look goes on without them, said in the log
        print(f"[lab] the other cards' look failed: {e}", file=sys.stderr, flush=True)
        others = []
    roles = gpu_roles.load(KIT, cards)
    live = {}                                           # the live runs only (the full history is heavy to read)
    for name, job in list(training.RUNS.items()):
        if job.get("status") in ("running", "stopping"):
            for g in training.run_cards(training._meta(training.paths(KIT)["runs"] / name)):   # HERESY 1631: every card a run holds
                live[g] = name
    now = gpu_roles.studio_now()
    studio = now if now is not None else roles["studio"]
    try:                                                # HERESY 1140: the guard's verdict, card by card, as the jobs get it
        guard = [dict(c, foreign=[{"pid": p, "name": n, "mb": mb, "heavy": mb > gpu_guard.HEAVY_MB} for p, n, mb in c["foreign"]])
                 for c in gpu_guard.snapshot()]
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        guard = {"error": str(e)}
    return {"cards": cards, "roles": roles, "saved": gpu_roles.path(KIT).is_file(), "studio_now": now, "guard": guard,
            "training": {str(g): n for g, n in live.items()},
            "studio_training": live.get(studio),
            "arc": [{"index": i, "bdf": b, "name": n, "total_mb": t} for i, b, h, n, t in gpu_live._xe_cards()],   # HERESY 1680: the Intel cards
            "engine_now": gpu_roles.engine_now(), "engines": gpu_roles.engines(KIT),   # HERESY 3109: the compute engine running and those here
            "amd_new_now": gpu_roles.amd_new_now(),   # HERESY 3540: whether it was started with AMD's new paths (roles.amd_new is the choice saved)
            # HERESY 3114: the cards nvidia-smi and the Intel reader do not see (an AMD card, any card on Windows, a Vulkan GPU of the engine's),
            # where no NVIDIA card answers or the engine runs on Vulkan, and which of them the engine computes on
            "others": others, "studio_vk": next((c["index"] for c in others if c["engine"]), None)}


# HERESY 2060 (Viktor 04.11.2026: «И твои трёхсуточного бдения долги тоже, плиз»; the audit's #19: /lab/gpus timed out while the page loaded): the cards' look shared for
# GPUS_TTL_S, one refresh at a time. The page's load asks it from several places at once (Engine → GPUs, the check before a synthesis, the Trainer, the live
# graphs' labels), and each ask ran three nvidia-smi and systemctl in its own request thread: 0.2 s each with the cards idle (0.39–0.57 s ten at once on the
# Forge), seconds each under a training's load
GPUS = {"at": 0.0, "value": None}
GPUS_LOCK = threading.Lock()
GPUS_TTL_S = 2.0


def gpus_state(fresh=False):
    """HERESY 2060: gpus_now() as it was looked at less than GPUS_TTL_S ago, else looked at again; the asks that come while a look runs wait for it and
    take its answer, so a burst costs one probe. fresh: looked at again now (the roles were just saved). probed: when the look ended (epoch seconds),
    age_s: how long ago; the rest as gpus_now() gives it (a shallow copy: the callers read it, never write it)."""
    with GPUS_LOCK:
        if fresh or GPUS["value"] is None or time.time() - GPUS["at"] >= GPUS_TTL_S:
            GPUS["value"] = gpus_now()
            GPUS["at"] = time.time()
        return dict(GPUS["value"], probed=round(GPUS["at"], 3), age_s=round(time.time() - GPUS["at"], 3))


def gpus_forget():
    """HERESY 2063 (Viktor 04.11.2026: «И твои трёхсуточного бдения долги тоже, плиз»; 2060's re-audit): the shared look let go, so the next ask
    looks at the cards anew. A look running now ends first (the lock) and is let go with the rest."""
    with GPUS_LOCK:
        GPUS["value"] = None


def machine_state():
    """HERESY 1304 (Viktor 10.10.2026: «при самом старте новой Студии сканирование устройств и выбор оптимальных настроек для YuE2
    BF16/кванта и для модели генерации обложек»): the cards with their compute capability, limits and BF16 tensor cores, the
    studio's card, and the painter that fits here: Qwen-Image 2512, Q6 or Q4 whole, Q4 streamed from RAM on a smaller card (1428: Krea 2 gone);
    none when no card has even that ({"error"} when the cards cannot be read)."""
    try:
        cards = machine.cards()
    except RuntimeError as e:
        # HERESY 3114: no NVIDIA card answers; where the Studio has another card (an AMD one on its Vulkan engine), the scan plans for its memory,
        # its compute unknown; the painters stay CUDA's
        others = [c for c in gpu_live.others() if c.get("total_mb")]
        if not others:
            return {"cards": [], "error": str(e)}
        vk = next((c["index"] for c in others if c["engine"]), others[0]["index"])
        return {"cards": [{"index": c["index"], "name": c["name"], "total_mb": c["total_mb"], "compute": None, "limit_mb": None, "bf16_cores": None,
                           "kind": c["source"]} for c in others], "studio": vk, "room_mb": 0, "cuda_error": str(e), "amd_new": gpu_roles.amd_new_now(),
                "painter": {"suggest": "", "ready": {q: artist.qwen_ready(q) for q in ("qwen2512-q6", "qwen2512-q4")}, "fits": [], "need_mb": ART_NEED,
                            "why": "the painters run on an NVIDIA card (CUDA)"}}
    roles = gpu_roles.load(KIT, [{"index": c["index"], "total_mb": c["total_mb"]} for c in cards])
    now = gpu_roles.studio_now()
    lim = {int(k): int(v) for k, v in (roles.get("limits") or {}).items()}
    for c in cards:
        c["limit_mb"] = lim.get(c["index"])
        c["bf16_cores"] = machine.has_bf16_cores(c["compute"])
    room = max((min(c["total_mb"], c["limit_mb"] or 10 ** 9) for c in cards), default=0)
    ready, fits, best = {}, [], ""                     # HERESY 1428: Krea 2 gone
    # HERESY 1425 (Viktor 13.10.2026: «На RTX3090 я бы однозначно советовал QWEN Image 2512, и тем более машине с тремя такими GPU»): where a
    # card holds it whole (its text encoder leaves the card before the transformer comes), Qwen-Image 2512 by the cards, as art_by_cards
    for q in ("qwen2512-q6", "qwen2512-q4"):
        ready[q] = artist.qwen_ready(q)
        if ART_NEED[q] <= room:
            fits.insert(0, q)
    if "qwen2512-q4" not in fits and ART_STREAM_NEED["qwen2512-q4"] <= room:   # HERESY 1428: a smaller card streams Q4 from RAM
        fits.append("qwen2512-q4")
    best = next((q for q in ("qwen2512-q6", "qwen2512-q4") if q in fits), best)
    return {"cards": cards, "studio": now if now is not None else roles.get("studio", 0), "room_mb": room, "amd_new": gpu_roles.amd_new_now(),   # HERESY 3563: the times said for a card are the ones of the paths in force
            "painter": {"suggest": best, "ready": ready, "fits": fits, "need_mb": ART_NEED}}


def studio_restart():
    """Restart the Studio (a new card for it, from user/gpus.json), only when it is not rendering."""
    port = os.environ.get("YUE2CPP_PORT", "7777")
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/hardware", timeout=5) as _resp:   # HERESY 3469: the answer's socket closed on every path
            hw = json.load(_resp)
    except (OSError, ValueError) as e:
        raise RuntimeError(f"the Studio does not answer: {winx.said(e)}")
    if hw.get("busy"):
        raise ValueError("the Studio is rendering now: restart it when the run is done")
    # HERESY 1259: only a studio that runs as its systemd unit is restarted from here. From its icon (RuachStudio.exe, RuachStudio.command,
    # Pinokio's Linux menu) or by hand (./start.sh) there is no unit: «restarting» was a word for nothing, and the page then said the Studio
    # was back. The card is saved all the same. HERESY 3002: the words as the page's own key says them (2988), no launcher named by its brand.
    if not shutil.which("systemctl") or subprocess.run(["systemctl", "--user", "is-active", "--quiet", "ruach-studio"], timeout=10).returncode != 0:
        raise ValueError("the Studio does not run as a service here (its icon, or ./start.sh by hand): stop it and start it "
                         "again there to move it; the card is saved")   # HERESY 2930: no systemctl on Windows and macOS

    # HERESY 2063: the cards' look shared for 2 s let go as the restart is asked and again when it is done, so the page's next ask sees the
    # Studio where it runs now
    def later():
        time.sleep(1)
        try:
            subprocess.run(["systemctl", "--user", "restart", "ruach-studio"], timeout=120)
        finally:
            gpus_forget()
    gpus_forget()
    threading.Thread(target=later, daemon=True).start()
    return {"status": "restarting"}


def take_dir(name):
    if lineage.bad_take(name):                        # HERESY 3456: «\\» on Windows too
        raise ValueError("bad take name")
    d = OUTPUTS / name
    if not (d / "request.json").is_file():
        raise FileNotFoundError(f"no take {name}")
    return d


def lyrics_language(lyrics):
    cyr = sum("Ѐ" <= c <= "ӿ" for c in lyrics)
    lat = sum(c.isascii() and c.isalpha() for c in lyrics)
    return "ru" if cyr > lat else "en"


def source_of(name, source):
    """The take's audio, or a derived file inside its folder (never outside it)."""
    d = take_dir(name)
    if not source:
        return take_audio.of(d), ""
    p = (d / source).resolve()
    if d.resolve() not in p.parents or not p.is_file():
        raise ValueError("bad source")
    return p, "." + source.replace("/", "_")


ONE_STEM = {"vocals", "instrumental", "drums", "bass", "other", "guitar", "piano", "winds", "lead_vocal", "backing_vocals", "kick", "snare", "toms", "hihat", "ride", "crash"}


def of_a_stem(d, source):
    """HERESY 3584: whether a derived file (derived/ID/FILE of the take in d) is one stem or was made of one, by its manifests' own words."""
    for _ in range(12):
        m = re.fullmatch(r"derived/([^/]+)/([^/]+)\.\w+", str(source or ""))
        if not m:                                        # the take itself, or a whole set mixed
            return False
        if m.group(1).startswith(("stems", "bounce")) or m.group(2) in ONE_STEM:
            return True
        try:
            source = json.loads((d / "derived" / m.group(1) / "manifest.json").read_text(encoding="utf-8")).get("source")
        except (OSError, ValueError, AttributeError):
            return False
    return False


def own_remaster(name):
    """HERESY 3584: the newest Remaster of the whole take whose file is still here (a WAV before a FLAC), else None. One made of a single stem is that
    stem's, never the song's."""
    d, best = OUTPUTS / name, None
    for m in (d / "derived").glob("remaster-*/manifest.json"):
        try:
            j = json.loads(m.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(j, dict) or j.get("kind") != "remaster" or of_a_stem(d, j.get("source")):
            continue
        files = [m.parent / Path(str(f.get("file") or "")).name for f in j.get("files") or [] if isinstance(f, dict) and f.get("format") in ("wav", "flac")]
        file = next((f for f in sorted(files, key=lambda f: f.suffix.lower() != ".wav") if f.is_file()), None)
        if file and (best is None or m.parent.name > best[0]):
            best = (m.parent.name, file)
    return best and best[1]


def recording_of(name, up):
    """HERESY 3584: the recording a take of the Instrumental card was made from: the oldest of its line (up, oldest first), when that is a track brought in from
    outside and no version of a take that is gone. None: not an instrumental, or its line begins with a song sung here."""
    idx = lineage._index(KIT)
    if not up or not idx["info"].get(name, {}).get("instrumental") or idx["parent"].get(up[0]):
        return None
    kept = {}
    for f in ("meta.json", "request.json"):
        try:
            kept[f] = json.loads((OUTPUTS / up[0] / f).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            kept[f] = {}
    return up[0] if collection.take_kind(up[0], kept["meta.json"], kept["request.json"]) == "imported" else None


def virtualdj_send(data, scope=""):
    """HERESY 3483: take a for deck A; for deck B the take b, else the one a was made from by its family tree (with its audio here), else none.
    HERESY 3584 (fixou5576): an instrumental made from a recording has that recording on deck B, not the song sung between them; a take that is sent goes as its own
    newest Remaster when it has one, and the answer says both («a_remaster», «b_remaster», «b_recording»)."""
    if not isinstance(data, dict):
        raise ValueError("send {a[, b]}: the takes' names")

    def side(name, sent=True):
        audio = source_of(name, "")[0]
        better = own_remaster(name) if sent else None
        if not audio and not better:
            raise FileNotFoundError(f"This take has no audio file: {name}")
        info = lineage._index(KIT)["info"].get(name) or {}
        return {"take": name, "title": info.get("title") or name, "audio": better or audio, "remaster": bool(better)}
    a, b, rec = side(str(data.get("a") or "")), None, None
    if data.get("b"):
        b = side(str(data["b"]))
    else:
        up = lineage.tree(KIT, a["take"], collection.load(config_dir()).get("regen_of") or {})["ancestors"]
        rec = recording_of(a["take"], up)
        for n in ([rec] if rec else []) + up[-1:]:
            try:
                b = side(n, sent=False)                  # the original as it is
                break
            except FileNotFoundError:
                pass                                     # it kept no audio: the next, or deck A alone
    d = virtualdj.deliver(config_dir(), scope, a, b, (KIT, OUTPUTS))
    return dict(d, a_remaster=a["remaster"], b_remaster=bool(b and b["remaster"]), b_recording=bool(b and rec == b["take"]))


class NotYet(FileNotFoundError):
    """HERESY 2103: a measurement asked from the cache (cached=1) that is not made yet: 204, not the 404 of a take that is not there"""


def _cache_put(path, obj):
    """HERESY 3461 (the audit of 17.12.2026): a measure's cache written whole (a .part, then replaced): a lab stopped mid-write left half a JSON,
    and every later GET answered 400 «Expecting value» until the page asked force."""
    tmp = Path(str(path) + ".part")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    winx.replace(tmp, path)


def _cache_get(path):
    """A measure's cache, or None when it is not there or does not parse (then measured again, the broken one dropped)."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except ValueError:
        Path(path).unlink(missing_ok=True)
        return None


def gloss(name, force=False, cached_only=False, source="", job=None):
    d = take_dir(name)
    CACHE.mkdir(exist_ok=True)
    src_audio, tag = source_of(name, source)
    cached = CACHE / f"{name}{tag}.gloss.json"
    req = json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
    if cached.is_file() and not force and (got := _cache_get(cached)) is not None:
        return got
    if cached_only:
        raise NotYet(f"{name} has not been measured yet")
    audio = src_audio
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    lang = lyrics_language(req.get("lyrics", ""))
    need_whisper()                                   # HERESY 2955
    with whisper_turn(job) as wt:                        # HERESY 1165: off the queue while it waits; 1376: Whisper's own turn
        env, gpu, why = whisper_env(wt.gpu)              # HERESY 1141: a card, or the CPU when none can take it
        raw = CACHE / f"{name}{tag}.whisper.json"
        part = Path(str(raw) + ".part")                  # HERESY 3573: the words heard before stand till these are whole
        t0 = time.time()
        p = subprocess.run([str(WHISPER_PY), str(HERE / "whisper_job.py"), str(audio), str(part), lang, str(WHISPER_DIR)],
                           env=env, capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError("Whisper failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
    w = json.loads(part.read_text(encoding="utf-8"))
    gpu, why = heard_on(w, name, gpu, why)               # HERESY 3532
    result = gloss_core.measure(w, req.get("lyrics", ""))
    result.update(name=name, source=source, language=lang, gpu=gpu, took=round(time.time() - t0, 1), device_note=why,
                  load_s=w.get("load_s"), listen_s=w.get("listen_s"), model="whisper-large-v3 (float16)",
                  at=time.strftime("%Y-%m-%d %H:%M"))
    jobtable.lands()
    os.replace(part, raw)
    _cache_put(cached, result)
    return result


def gloss_async(name, force=False, source=""):
    """The result if it is ready; otherwise the job's state, starting the job if needed."""
    take_dir(name)                                  # a bad name fails here, at once
    _, tag = source_of(name, source)
    cached = CACHE / f"{name}{tag}.gloss.json"
    key = name + tag
    with jobs_lock:
        job = standing(key, force, told_no_more)    # reported once, then a new try; HERESY 3556
        if job:
            return dict(job, name=name)
        if cached.is_file() and not force and (got := _cache_get(cached)) is not None:
            return got
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "gloss", "says": name}
        jobs[key] = job

    def work():
        try:
            job["status"] = "running" if not heavy.locked() else "queued"
            gloss(name, force=True, source=source, job=job)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:                      # kept for the next poll to report
            job_failed(job, e)
    _spawn(work, job, CACHE / f"{name}{tag}.whisper.json.part")   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1056: karaoke timing. Whisper with word times (cached apart from the lyrics check, which
# it does not touch), then the lyric lines aligned to the heard words (timing.py). A change of the
# lyrics re-aligns without hearing the take again.
def timing_async(name, force=False, cached_only=False, auto=False):
    d = take_dir(name)
    lyrics = json.loads(Path(d / "request.json").read_text(encoding="utf-8")).get("lyrics", "")
    if not timing.rows_of(lyrics):
        raise ValueError("this take has no lyrics to time")
    audio, _ = source_of(name, "")
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    CACHE.mkdir(exist_ok=True)
    out, words = CACHE / f"{name}.timing.json", CACHE / f"{name}.words.json"
    key = "timing:" + name
    newest = max(audio.stat().st_mtime, (d / "request.json").stat().st_mtime)
    with jobs_lock:
        job = standing(key, force, told_no_more)         # HERESY 3556
        if job:
            return dict(job, name=name)
        if out.is_file() and not force and out.stat().st_mtime >= newest and (res := _cache_get(out)) is not None:
            # HERESY 1646: a timing made before each word kept its time is aligned again from Whisper's words already heard (no new pass)
            # HERESY 3487: so is one of a song in Chinese or Japanese made before its signs were compared one by one (all its lines were guessed)
            if res.get("rows") and words.is_file() and ("tt" not in res["rows"][0] or not res.get("signs") and timing.CJK.search(timing.sung(lyrics))):
                try:
                    rows = timing.align(json.loads(Path(words).read_text(encoding="utf-8")), lyrics)
                    hint = CACHE / f"{name}.words-hint.json"
                    if hint.is_file():
                        rows = timing.merge(rows, timing.align(json.loads(Path(hint).read_text(encoding="utf-8")), lyrics))
                    if len(rows) == len(res["rows"]):
                        res["rows"] = rows
                        res.update(signs=True, heard=round(sum(not x["guessed"] for x in rows) / len(rows), 3))
                        _cache_put(out, res)
                except (OSError, ValueError, KeyError):
                    pass                                 # the timing as it was: its words share their lines evenly
            return res
        if cached_only:
            raise NotYet("not timed yet")
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "timing"}
        jobs[key] = job

    def work():
        try:
            lang = timing.language(lyrics)
            if force or not words.is_file() or words.stat().st_mtime < audio.stat().st_mtime:
                need_whisper()                                   # HERESY 2955
                with whisper_turn(job) as wt:            # HERESY 1376: Whisper's own turn
                    job["status"] = "running"
                    env, gpu, why = whisper_env(wt.gpu)  # HERESY 1141
                    if auto and gpu == "cpu":            # HERESY 2056: the automatic check never takes the processor
                        raise RuntimeError("no card had room for the automatic check; its button runs it")
                    job["gpu"] = gpu
                    if auto:                             # HERESY 3532: nor where the card turns out to be of no use to it
                        env = dict(env, WHISPER_NO_CPU="1")
                    part = Path(str(words) + ".part")
                    p = subprocess.run([str(WHISPER_PY), str(HERE / "whisper_job.py"), str(audio), str(part), lang or "",
                                        str(WHISPER_DIR), "words"], env=env, capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
                    if p.returncode != 0:
                        raise RuntimeError("Whisper failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                    job["gpu"] = heard_on(part, name, gpu, why)[0]   # HERESY 3532
                    jobtable.still()
                    os.replace(part, words)
            job["status"] = "running"
            rows = timing.align(json.loads(Path(words).read_text(encoding="utf-8")), lyrics)
            heard = sum(not r["guessed"] for r in rows) / len(rows)
            hinted, by = 0, ""
            # HERESY 1417 (Viktor: «Лучше Whisper с Qwen-Omni допилить ещё малость»): under 85 % heard, a second pass with the lyrics as
            # hotwords, on the vocal stem when the take has one; it only times the lines the first pass guessed (timing.merge)
            if heard < 0.85:
                d = take_dir(name)
                stem = next((p for p in sorted(d.glob("derived/stems-*/vocals.flac")) if p.is_file()), None)
                src = stem or audio
                words2 = CACHE / f"{name}.words-hint.json"
                try:
                    if force or not words2.is_file() or words2.stat().st_mtime < src.stat().st_mtime:
                        with whisper_turn(job) as wt:
                            env, gpu, why = whisper_env(wt.gpu)
                            env = dict(env, WHISPER_HOTWORDS=" ".join(timing.sung(lyrics).split())[:600])
                            part = Path(str(words2) + ".part")
                            p = subprocess.run([str(WHISPER_PY), str(HERE / "whisper_job.py"), str(src), str(part), lang or "",
                                                str(WHISPER_DIR), "words"], env=env, capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
                            if p.returncode != 0:
                                raise RuntimeError(failwords.cause(p.stderr, "no output", code=p.returncode))
                            heard_on(part, name, gpu, why)   # HERESY 3532
                            jobtable.still()
                            os.replace(part, words2)
                    rows = timing.merge(rows, timing.align(json.loads(Path(words2).read_text(encoding="utf-8")), lyrics))
                    hinted = sum(1 for r in rows if r.get("hinted"))
                    by = "the vocal stem, the lyrics as hints" if stem else "the lyrics as hints"
                except Exception as e:                   # the second pass is a help, never a failure of the timing
                    if job_gone(job):                     # HERESY 3573: stopped by hand: the timing too
                        raise
                    act_say(f"lyrics timing · {name} · the second pass failed: {e}")
            res = {"name": name, "language": lang or "auto", "rows": rows, "hinted": hinted, "second_pass": by,
                   "heard": round(sum(not r["guessed"] for r in rows) / len(rows), 3), "signs": True, "at": time.strftime("%Y-%m-%d %H:%M")}
            jobtable.lands()
            _cache_put(out, res)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, str(words) + ".part", str(CACHE / f"{name}.words-hint.json") + ".part")   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1719 (RIVALS 9, Match sections): the lyrics timed on a recording that is not a take (a cover's source). The recording is kept in the
# cache by its hash, so Whisper hears it once however often its lyrics change; the lines are aligned as a take's are (timing.align).
REC_JOBS = {}


def timing_recording(data):
    import base64, hashlib
    lyrics = str(data.get("lyrics") or "")
    if not timing.rows_of(lyrics):
        raise ValueError("no lyrics to time")
    try:
        raw = base64.b64decode(str(data.get("audio") or ""), validate=True)
    except ValueError:
        raise ValueError("the recording: base64, please")
    if len(raw) < 4096:
        raise ValueError("no recording")
    head = upload_guard.inspect(raw)                   # HERESY 2659: WAV, FLAC, OGG, MP3 or a phone's M4A, AAC, 3GP, AMR by its bytes, its body checked whole before a job is made
    rid = hashlib.sha256(raw).hexdigest()[:16]         # the recording: its words, heard once
    sid = rid + "-" + hashlib.sha256(lyrics.encode("utf-8")).hexdigest()[:8]   # HERESY 1719b: the job, the recording with these lyrics
    CACHE.mkdir(exist_ok=True)
    src, words = CACHE / f"rec-{rid}{head.ext}", CACHE / f"rec-{rid}.words.json"
    if not src.is_file():
        upload_guard.keep(raw, CACHE, f"rec-{rid}", head)
    with jobs_lock:
        job = REC_JOBS.get(sid)
        if job and job["status"] in ("queued", "running"):
            return dict({k: v for k, v in job.items() if k != "lyrics"}, id=sid)
        job = {"status": "queued", "started": time.time(), "kind": "timing", "lyrics": lyrics}
        REC_JOBS[sid] = jobs["timing:rec-" + sid] = job    # HERESY 3573: in the lab's table too: shown and stopped as a take's

    def work():
        try:
            lang = timing.language(lyrics)
            if not words.is_file():
                need_whisper()                                   # HERESY 2955
                with whisper_turn(job) as wt:
                    job["status"] = "running"
                    if not words.is_file():              # HERESY 1719b: another job may have heard it while this one waited its turn
                        env, gpu, why = whisper_env(wt.gpu)
                        job["gpu"] = gpu
                        part = Path(str(words) + ".part")
                        r = subprocess.run([str(WHISPER_PY), str(HERE / "whisper_job.py"), str(src), str(part), lang or "", str(WHISPER_DIR), "words"],
                                           env=env, capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
                        if r.returncode != 0:
                            raise RuntimeError("Whisper failed: " + failwords.cause(r.stderr, "no output", code=r.returncode))
                        job["gpu"] = heard_on(part, "a recording", gpu, why)[0]   # HERESY 3532
                        jobtable.still()
                        os.replace(part, words)
            rows = timing.align(json.loads(Path(words).read_text(encoding="utf-8")), lyrics)
            jobtable.lands()
            job.update(status="done", rows=rows, language=lang or "auto", heard=round(sum(not x["guessed"] for x in rows) / len(rows), 3))
        except Exception as e:
            job_failed(job, e)
        finally:
            job.pop("lyrics", None)
            with jobs_lock:
                jobs.pop("timing:rec-" + sid, None)
            threading.Timer(600, lambda: REC_JOBS.pop(sid, None) if REC_JOBS.get(sid) is job else None).start()
    _spawn(work, job, str(words) + ".part")   # HERESY 1962: owned as its starter
    return {"status": job["status"], "id": sid}


def timing_recording_job(sid):
    job = REC_JOBS.get(str(sid or ""))
    if not job:
        raise FileNotFoundError("no such timing: it ended over ten minutes ago, or was never asked")
    return dict({k: v for k, v in job.items() if k != "lyrics"}, id=sid)


# HERESY 1020: the spectrum, computed here instead of in the browser. CPU only, so it does not
# wait for the GPU lock; one at a time of its own. Needs numpy: the Whisper venv's python.
NUMPY_PY = Path(os.environ.get("LAB_NUMPY_PY", LAB_PY))
class CpuTurn:
    """The processor's one turn. HERESY 3573: a job taken off the queue while it waits for it leaves the line at once (Cancelled), as from the heavy turn."""

    def __init__(self):
        self.lock = threading.Lock()
        self.acquire, self.release, self.locked = self.lock.acquire, self.lock.release, self.lock.locked

    def __enter__(self):
        mine = getattr(_TL, "jobs", ())
        while not self.lock.acquire(timeout=0.5):
            if any(job_gone(j) for j in mine):
                raise Cancelled(OFF_QUEUE)
        if any(job_gone(j) for j in mine):
            self.lock.release()
            raise Cancelled(OFF_QUEUE)
        return self

    def __exit__(self, *exc):
        self.lock.release()
        return False


cpu = CpuTurn()


SPEC_MODES = ("mono", "lr", "ms", "pan")         # HERESY 1740: mono as before; left/right, mid/side, the pan map


def spec_mode(mode):
    mode = str(mode or "mono")
    if mode not in SPEC_MODES:
        raise ValueError(f"a spectrum is one of {list(SPEC_MODES)}")
    return mode


def spec_shape(q):
    """HERESY 3289: the live spectrum of a take streamed with its lift and the equalizer's curve (&lift=G&eq=PRE,G1,…,G30): «G;PRE,G1,…», "" for the
    take as it is"""
    import math
    if not q.get("lift") and not q.get("eq"):
        return ""
    try:
        g = float(q.get("lift") or 1)
    except ValueError:
        raise ValueError("lift: a number, the gain")
    if not math.isfinite(g) or g < 1 or g > lift_stream.GAIN_MAX:
        raise ValueError(f"lift: a gain from 1 to {lift_stream.GAIN_MAX:g}")
    eq = lift_stream.eq_parse(q.get("eq", ""))
    if g == 1 and not eq:
        return ""
    return repr(g) + ";" + (",".join(repr(x) for x in (eq[0],) + eq[1]) if eq else "")


def spec_out(name, tag, mode, shape):
    """where a spectrum is kept: each mode its own file (1740), each lift and curve its own too (3289)"""
    sfx = "." + hashlib.sha1(shape.encode()).hexdigest()[:12] + ".s" if shape else ""
    return CACHE / f"{name}{tag}{'' if mode == 'mono' else '.' + mode}{sfx}.spec"


def spectrum_file(name, source="", mode="mono", shape=""):
    audio, tag = source_of(name, source)
    if not audio or not audio.is_file():
        raise FileNotFoundError(f"{name} has no audio")
    CACHE.mkdir(exist_ok=True)
    mode = spec_mode(mode)
    out = spec_out(name, tag, mode, shape)              # HERESY 1740: each mode its own file; 3289: each curve
    if out.is_file() and out.stat().st_mtime >= audio.stat().st_mtime:
        return out
    with cpu:
        tmp = out.with_name(out.name + ".part")
        p = subprocess.run([str(NUMPY_PY), str(HERE / "spectrum_job.py"), str(audio), str(tmp), mode] + ([shape] if shape else []),
                           capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError("spectrum failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        jobtable.lands()
        tmp.replace(out)
    if shape:                                           # HERESY 3289: of a take's curves, the last three kept
        import glob
        shaped = sorted(CACHE.glob(f"{glob.escape(name + tag)}*.s.spec"), key=lambda f: f.stat().st_mtime, reverse=True)
        for f in shaped[3:]:
            f.unlink(missing_ok=True)
            f.with_name(f.name + ".gz").unlink(missing_ok=True)
    return out


def spectrum_gz(spec):
    """HERESY 3219 (Viktor 02.12.2026, from his laptop on a mobile line: «по клику на другой трек не запускает его»; the live spectrum's 5.7–6.9 MB a
    take shared his line with the take he waited for): the spectrum's block gzipped once beside it (.spec.gz, made again when the block is newer), for
    a page that asks &z=1 and inflates it itself (DecompressionStream). Gzip as a file, not a Content-Encoding: the engine's relay passes the body
    as the lab sends it. Measured on his takes of 02.12: 18–26 % smaller (the spectrogram is 0.5 dB steps of music, near noise to gzip)"""
    gz = spec.with_name(spec.name + ".gz")
    try:
        if gz.is_file() and gz.stat().st_mtime >= spec.stat().st_mtime:
            return gz
    except OSError:
        pass
    import gzip
    part = gz.with_name(gz.name + f".{threading.get_ident()}.part")
    with open(spec, "rb") as f, open(part, "wb") as g:
        g.write(gzip.compress(f.read(), 6, mtime=0))
    part.replace(gz)
    return gz


def spectrum_async(name, source="", mode="mono", shape=""):
    """The file when it is ready; otherwise the job's state, starting the job if needed."""
    audio, tag = source_of(name, source)
    mode = spec_mode(mode)
    out = spec_out(name, tag, mode, shape)              # HERESY 1740; 3289
    key = "spectrum:" + name + tag + ("" if mode == "mono" else ":" + mode) + (":" + shape if shape else "")
    with jobs_lock:
        job = standing(key)                              # HERESY 3573: by a press, a look or the Studio itself
        if job:
            return dict(job, name=name)
        if out.is_file() and audio and audio.is_file() and out.stat().st_mtime >= audio.stat().st_mtime:
            return out
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "running", "started": time.time(), "kind": "spectrum"}
        jobs[key] = job

    def work():
        try:
            spectrum_file(name, source, mode, shape)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, out.with_name(out.name + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1021: stems, and the tree of what is made from a take. Each derived thing is a folder
# outputs/TAKE/derived/ID/ with a manifest.json (kind, parent, models, files, when): deleting
# the take in the library deletes its children with it.
def derived_list(name):
    d = take_dir(name) / "derived"
    out = []
    for m in sorted(d.glob("*/manifest.json")) if d.is_dir() else []:
        try:
            if m.parent.name.startswith(autoeq.HEAD):    # HERESY 3476: a version B is the card's, never a source of the Refiner's
                continue
            out.append(json.loads(Path(m).read_text(encoding="utf-8"), parse_constant=lambda c: None))   # HERESY 3469: closed at once; HERESY 1576: NaN/Infinity as null, the reply stays JSON
        except ValueError:
            pass
    with jobs_lock:
        running = [dict(v, key=k) for k, v in jobs.items()
                   if k.split(":")[1:2] == [name] and k.split(":")[0] in ("stems", "remaster", "upscale", "debuzz", "plugin", "daw", "gate", "midi",   # HERESY 3573: this take's alone, never
                                                                          "orchestra", "midilanes")]   # 1460, 1470, 1547, 1834, 1884; 3118    those of one whose name goes on from it
        landed = [x for x in LANDED.get(name, []) if time.time() - x["at"] < 900]   # HERESY 2298
        # HERESY 3573: what a hand stopped this day, still in the table or let go of: a page that looks late says «Stopped», not that its work is lost
        stopped = [v["id"] for k, v in [x for x in jobs.items() if x[0].split(":")[1:2] == [name]] + jobs.stopped(name)
                   if v.get("id") and job_gone(v) and v.get("status") in ("failed", "cancelled")]
    return {"name": name, "derived": out, "running": running, "stopped": stopped, "marks": derived_marks.read(take_dir(name)),   # HERESY 1504
            "eqb": autoeq.versions(take_dir(name)), "landed": landed,   # HERESY 3476
            "realm": collection.take_realms(OUTPUTS, [name])[name],   # HERESY 2312: the Refiner shows a realm's own steps by it
            "trash": derived_trash.listing(take_dir(name))}   # HERESY 1527


def derived_busy(name):
    """HERESY 1527: a job of this take running: its branches are not moved under it"""
    with jobs_lock:
        return any(k.split(":")[1:2] == [name] for k, v in jobs.items() if v.get("status") in ("queued", "running"))


DAW_SEEN, DAW_PEAKS = {}, {}
DAW_IR = {}   # HERESY 1531: the room's impulses, by preset and rate
DAW_LOUD = {}   # HERESY 1755: the sources' loudness blocks, by file and its time
GRID_LOCK = threading.Lock()   # HERESY 2313: a take's bar grid heard one at a time
FILE_PEAKS = collections.OrderedDict()               # HERESY 1487: (name, path, n) -> (stamp, peaks, seconds, channels: 2997)
PEAKS_LOCK = threading.Lock()                        # HERESY 2997: one writer of a take's peaks.json at a time
TAKE_WAVE = collections.OrderedDict()                # HERESY 2022: (name, n) -> (stamp, wave)
TAKE_BANDS = collections.OrderedDict()               # HERESY 2044: (name, n) -> (stamp, bands)


def studio_version():
    try:
        return (KIT / "VERSION").read_text(encoding="utf-8").strip() or "2"
    except OSError:
        return "2"


def c2pa_for(d, data, fmt, rel=""):
    """HERESY 1489: a file of take folder d signed, or why not: (bytes, said). Off or imported: as it came, said so; on and signable:
    signed, or ValueError with the reason (a download asked to be signed is never handed over unsigned in silence)."""
    s = c2pa_sign.load(config_dir())
    if not s["on"]:
        return data, "unsigned: off"
    try:
        req = json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):                         # HERESY 3461 (the audit of 17.12.2026): unread, it cannot say whether the take was made
        return data, "unsigned: its request could not be read (made here or imported cannot be told)"   # here: never signed as YuE2's music on a guess
    if not isinstance(req, dict) or req.get("imported"):
        return data, "unsigned: imported (not made here)"
    ok, why = c2pa_sign.available()
    if not ok:
        raise ValueError("Content Credentials are on but cannot sign: " + why)
    try:
        meta = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    title = meta.get("title") or d.name
    # HERESY 2333: what made the take (the Reader's speech, its engine and credit) and whether it is never for training, from the take itself
    return c2pa_sign.sign(config_dir(), data, fmt, title, studio_version(), c2pa_sign.edits_of(d, rel), c2pa_sign.made_of(req, meta)), "signed"


def c2pa_file(q):
    name, fmt, src, rel = q.get("name", ""), q.get("format", ""), q.get("from", ""), q.get("path", "")
    d = take_dir(name)
    if not src.startswith("/library/") or "://" in src or ".." in src:
        raise ValueError("from is one of the engine's own /library/ downloads")
    if fmt not in c2pa_sign.MIME:
        raise ValueError("format: wav, flac or mp3")
    with urllib.request.urlopen(ENGINE_URL + src, timeout=900) as r:
        data, head = r.read(), {k: r.headers.get(k) for k in ("Content-Type", "Content-Disposition") if r.headers.get(k)}
    # HERESY 1635 (RIVALS 8): the title, the lyrics, the style, the cover and the Studio in the file, so a player shows the song whole; signed after
    data, tagged = file_tags.tag(data, fmt, file_tags.song_of(d), author=str(c2pa_sign.load(config_dir()).get("author") or ""),
                                 software="Ruach Studio " + studio_version())
    head["X-Tags"] = tagged.encode("ascii", "replace").decode("ascii")[:200]   # a header is latin-1
    if q.get("card") == "1" and fmt in ("wav", "flac"):   # HERESY 3186 (2.2.0, the page asks it only with Engine → Defaults → «Take cards…» on): the card inside, before the signature
        data, carded = take_card.put(d, data, fmt, studio_version(), KIT, rel, str(c2pa_sign.load(config_dir()).get("author") or ""))
        head["X-Card"] = carded.encode("ascii", "replace").decode("ascii")[:200]
    dl = re.sub(r'[\x00-\x1f\x7f\\/:*?"<>|]+', " ", q.get("dl", "")).strip()[:240]
    if dl:                                           # HERESY 1828: the page's own name for it (the name-builder), over the engine's
        head["Content-Disposition"] = ('attachment; filename="' + dl.encode("ascii", "replace").decode("ascii").replace('"', "") +
                                       "\"; filename*=UTF-8''" + urllib.parse.quote(dl, safe=""))
    if q.get("sign") == "0":                         # HERESY 1635: the page asks for the tags alone (signing off or not available there)
        return data, head, "unsigned: not asked"
    data, said = c2pa_for(d, data, fmt, rel)
    return data, head, said


def take_wave(name, n):
    """HERESY 2022: the take's own audio as peakedge draws it, read again only when the file changes."""
    p, _ = source_of(name, "")
    if p is None:
        raise FileNotFoundError("this take has no audio")
    st = p.stat()
    k, stamp = (name, int(n)), (p.name, st.st_mtime_ns, st.st_size)
    hit = TAKE_WAVE.get(k)
    if not hit or hit[0] != stamp:
        TAKE_WAVE[k] = hit = (stamp, peakedge.wave(p, n))
        while len(TAKE_WAVE) > 200:
            TAKE_WAVE.popitem(last=False)
    return hit[1]


def take_bands(name, n):
    """HERESY 2044: the take's three bands a stretch, read again only when the file changes."""
    p, _ = source_of(name, "")
    if p is None:
        raise FileNotFoundError("this take has no audio")
    st = p.stat()
    k, stamp = (name, int(n)), (p.name, st.st_mtime_ns, st.st_size)
    hit = TAKE_BANDS.get(k)
    if not hit or hit[0] != stamp:
        TAKE_BANDS[k] = hit = (stamp, peakedge.bands(p, n))
        while len(TAKE_BANDS) > 200:
            TAKE_BANDS.popitem(last=False)
    return hit[1]


def file_peaks(name, rel, n):
    d = take_dir(name)
    p = daw_kit._inside(d, rel)
    st = p.stat()
    k, stamp = (name, rel, int(n)), (st.st_mtime_ns, st.st_size)
    hit = FILE_PEAKS.get(k)
    if not hit or hit[0] != stamp:
        w = peakedge.channels(p, max(50, min(4000, int(n))))   # HERESY 2997: each channel too, in one read on daw.file_peaks's stretches
        FILE_PEAKS[k] = hit = (stamp, w["peaks"], round(w["seconds"], 3), w["channels"])
        while len(FILE_PEAKS) > 400:
            FILE_PEAKS.popitem(last=False)
    return {"peaks": hit[1], "seconds": hit[2], "channels": hit[3]}


def take_peaks(name):
    """HERESY 2997: the take's peaks.json with its channels (peakedge.take_peaks), asked by the page when the engine's has none"""
    d = take_dir(name)
    with PEAKS_LOCK:
        return peakedge.take_peaks(d)


def daw_info(name, rel):
    """HERESY 1470: the DAW's strips of a set, read again when the take's branches change (a chunk asks it every few seconds)."""
    d = take_dir(name)
    dd = d / "derived"
    stamp = (dd.stat().st_mtime_ns if dd.is_dir() else 0, rel)
    hit = DAW_SEEN.get((name, rel))
    if hit and hit[0] == stamp:
        return d, hit[1]
    info = daw_kit.set_info(d, rel, derived_list(name)["derived"])
    DAW_SEEN[(name, rel)] = (stamp, info)
    return d, info


DIDS_TAKEN = set()


def _new_did(name, kind):
    """HERESY 3456 (the audit of 16.12.2026): a derived version's id, KIND-STAMP, and KIND-STAMP-2, -3… when one of that second is taken (in the take's
    derived/, as a .part, or claimed by a job not started yet): two remasters or bounces of one take in one second shared one job, one .part and
    one target, and the second failed on its rename and left its .part for good."""
    with jobs_lock:
        return _free_did(name, kind)


def _free_did(name, kind):
    """_new_did for one who holds jobs_lock."""
    der, stamp = OUTPUTS / name / "derived", time.strftime("%Y%m%d-%H%M%S")
    did, k = kind + stamp, 2
    while (name, did) in DIDS_TAKEN or (der / did).exists() or (der / (did + ".part")).exists():
        did, k = f"{kind}{stamp}-{k}", k + 1
    DIDS_TAKEN.add((name, did))
    return did


def one_job(name, kind, key, job, *ask):
    """HERESY 3573 (A-44: a double press made two remasters; the page guards its request, not the work): one press, one job. The same thing asked of the same
    take while it waits or runs is the job already there: that one is returned and the new one never made; None when the new one took its place in the table."""
    word = hashlib.sha1(json.dumps([kind, ask], sort_keys=True, default=str).encode()).hexdigest()
    with jobs_lock:
        for k, v in jobs.items():
            if v.get("ask") == word and v.get("status") in ("queued", "running") and not job_gone(v) and k.split(":")[1:2] == [name]:
                return dict(v, name=name, again=True)
        job["ask"] = word
        jobs[key] = job
    return None


def daw_async(name, rel, mix, versions, printed=False, as_take=False, title_fmt=""):
    """HERESY 1470: the set mixed as the DAW says, a branch of kind "daw" beside the take's others; 1531: the mixer's ruach.mix/1 too,
    checked before the job is queued, and `printed`: each strip and return as its own file beside the mix. HERESY 3161: `as_take`, the mix of an
    ordinary take a take of its own too, filed where the take stands (a project's mix always is, 3123); HERESY 3160: `title_fmt`, the page's
    «{0} · mix {1}» in its language for that take's title."""
    d, info = daw_info(name, rel)
    if not isinstance(mix, dict) or mix.get("schema") not in ("plenio.stem_mix/1", daw_mix.SCHEMA):
        raise ValueError('the mix is a ruach.mix/1 or a plenio.stem_mix/1 value: {"schema": "ruach.mix/1", "strips": {…}}')
    if mix.get("schema") == daw_mix.SCHEMA:
        try:
            daw_mix.parse(mix, [s["name"] for s in info["strips"]] + [daw_kit.REST], int(info["rate"]))
        except Exception as e:                       # a typo or a value out of range: said now, not in a failed job
            raise ValueError(str(e))
    if not info["strips"] and not info.get("rest"):   # HERESY 3573 (A-99): a new project's mix was a silent take
        raise ValueError("nothing to mix yet: lay a file, a layer or a note lane first")
    versions = {k: str(v) for k, v in (versions or {}).items() if isinstance(k, str)}
    for s in info["strips"]:
        if s["name"] in versions and versions[s["name"]] not in [v["path"] for v in s["versions"]]:
            raise ValueError(f"{versions[s['name']]} is not a version of {s['name']}")
    did = _new_did(name, "daw-")
    key = f"daw:{name}:{did}"
    job = {"status": "queued", "started": time.time(), "kind": "daw", "id": did, "label": "DAW mix"}
    as_take = bool(as_take) and not daw_project.of(d)   # HERESY 3161: heard, so the page knows this lab makes it (a project's always is)
    if as_take:
        job["as_take"] = True
    held = one_job(name, "daw", key, job, info["set"], mix, versions, bool(printed), as_take)
    if held:
        return held

    tmp = d / "derived" / (did + ".part")

    def work():
        try:
            with cpu:
                if job.get("stop"):                   # HERESY 1539: stopped while it waited for the machine
                    raise RuntimeError("stopped")
                job["status"] = "running"
                tmp.mkdir(parents=True, exist_ok=True)
                spec = tmp / ".spec.json"
                Path(spec).write_text(json.dumps({"set": info["set"], "mix": mix, "versions": versions, "print": bool(printed)}, ensure_ascii=False), encoding="utf-8")
                p = subprocess.Popen([str(LAB_PY), str(HERE / "daw_job.py"), str(d), str(spec), str(tmp)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
                try:
                    out, err = p.communicate(timeout=3600)
                except subprocess.TimeoutExpired:    # HERESY 3456: communicate leaves the child running past its hour; it is ended, not left
                    p.kill()
                    p.communicate()
                    raise RuntimeError("the DAW job took more than an hour: stopped")
                if job.get("stop"):
                    raise RuntimeError("stopped")
                if p.returncode != 0:
                    raise RuntimeError("the DAW mix failed: " + failwords.cause(err, "no output", code=p.returncode))
                r = json.loads(out.strip().splitlines()[-1])
                spec.unlink()
            jobtable.lands()                          # before its take is made: a Stop after it finds a mix that is whole
            manifest = {"id": did, "kind": "daw", "label": "DAW mix", "parent": name, "source": info["set"], "mix": mix, "versions": r["versions"], "printed": bool(printed),
                        "realm": collection.take_realms(OUTPUTS, [name])[name],   # HERESY 2298: the take's own strips: its realm, written when made
                        "report": r["report"], "loudness": r["loudness"], "lowered_db": r["lowered_db"],
                        "files": [dict(f, path=f"derived/{did}/{f['file']}") for f in r["files"]], "took": r["took"],
                        "created": time.strftime("%Y-%m-%d %H:%M")}
            if daw_project.of(d) or as_take:          # HERESY 3123: a project's mix is a take of its own too, filed where the project stands; 3161: any take's, asked
                try:
                    made = daw_project.mix_take(OUTPUTS, d, tmp / r["files"][0]["file"], did, title_fmt, manifest["realm"])   # HERESY 3160: titled in the page's words
                    made["workspaces"] = project_file(name, made["name"], "creator" if not as_take else manifest["realm"])
                    manifest["take"] = made
                    act_say(f"DAW {'mix' if as_take else 'project'} · {name} · its mix a take: {made['title']}")
                except Exception as e:                # said with the mix: a take that did not come is never silently missing
                    manifest["take_error"] = str(e) or e.__class__.__name__
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.rename(d / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            shutil.rmtree(tmp, ignore_errors=True)   # HERESY 3456: a failed mix leaves no .part behind; 1539: nor a stopped one
            job_failed(job, e)                        # HERESY 3573: a stopped one is told so in every page that watches it: it vanished, and theirs said a failure
    _spawn(work, job, tmp)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def take_grid(name, change=None):
    """HERESY 2313: the take's bar grid (bargrid.py), heard once and kept beside the take; `change` what the hand sets. The music's own changes
    (takechanges) place its bars; when they cannot be heard the grid says so and goes on without them."""
    d = take_dir(name)
    if daw_project.of(d):                                # HERESY 3123: a project's grid is its own tempo and meter, never heard
        return daw_project.grid(d, change)
    audio = source_of(name, "")[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    req = json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
    with GRID_LOCK:                                      # one at a time of its own, never behind a mix's render
        changes, why = None, ""
        try:
            changes = takechanges.changes(d).get("changes") or []
        except Exception as e:                           # said with the answer: a failure is never «no change heard»
            why = str(e) or e.__class__.__name__
        out = bargrid.settle(d, audio, req, change, changes) if change else bargrid.grid(d, audio, req, changes)
    if why:
        out["changes_error"] = why[:300]
    return out


NOTELANE_TURN = threading.Semaphore(2)               # DAW Ф3 · 08: two note lanes rendered at once at most (Pianoteq is a process of its own each)


def notelane_create(data):
    """DAW Ф3 · 08: {name, set, title, instrument, source, notes?, pedal?}: a note lane beside the set's stems, its first version rendered whole."""
    name, rel = str(data.get("name", "")), str(data.get("set", ""))
    d, info = daw_info(name, rel)
    src = str(data.get("source") or "notes")
    grid = take_grid(name) if src.startswith("score:") else None
    notes, src = note_lanes.notes_from(KIT, d, src, data.get("notes"), (grid or {}).get("notes"))
    with NOTELANE_TURN:
        out = note_lanes.create(KIT, d, info, str(data.get("title", "")), data.get("instrument"), notes, src, data.get("pedal"))
    DAW_SEEN.pop((name, rel), None)
    return out


def notelane_edit(data):
    """DAW Ф3 · 08: {name, set, path, notes, instrument?, pedal?}: a new version of the note lane from the version at path, its touched pieces
    rendered (the page's span is its own guess; the lab's is the one that counts and is answered)."""
    name, rel = str(data.get("name", "")), str(data.get("set", ""))
    d, info = daw_info(name, rel)
    with NOTELANE_TURN:
        out = note_lanes.edit(KIT, d, info, str(data.get("path", "")), data.get("notes"), data.get("instrument"), data.get("pedal"))
    DAW_SEEN.pop((name, rel), None)
    if isinstance(data.get("span"), list):
        out["asked"] = data["span"]
    return out


def daw_notes(name):
    """DAW Ф1 · 01, its tail: the take's MuScriptor transcriptions (the MIDI window's sets, 2913) as the notes lane draws them beside the score's,
    {"notes": {"muscriptor": {stem: [[start, end, pitch]]}}, "sets": [...]}: the newest set of each stem (the mix's as "mix"), the drums left out,
    in seconds as heard (MuScriptor hears the take's own time, nothing to lay on beats). Nothing is transcribed here."""
    d = take_dir(name)
    out, sets = {}, []
    for man in sorted(d.glob("derived/midi-*/manifest.json"), key=lambda p: p.stat().st_mtime):
        try:
            m = json.loads(Path(man).read_text(encoding="utf-8"))
            nj = json.loads(Path(man.parent / "notes.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("kind") != "midi" or "muscriptor" not in str(m.get("engine") or "").lower():
            continue
        src = str(m.get("source") or "")
        stem = Path(src).stem if src.startswith("derived/") else "mix"
        row = sorted([round(float(n[0]), 3), round(float(n[1]), 3), int(n[2])] for n in nj.get("notes") or [] if not (len(n) > 4 and n[4]) and float(n[1]) > float(n[0]))
        if not row:
            continue
        out[stem] = row
        sets.append({"id": m.get("id", man.parent.name), "stem": stem, "engine": m.get("engine", ""), "created": m.get("created", ""), "notes": len(row)})
    return {"name": name, "notes": {"muscriptor": out}, "sets": sets}


VOICED_SEEN = {}                                     # DAW Ф1 · 01's tail: a vocal stem's voiced stretches, by its file and time


def timing_sections(data):
    """DAW Ф1 · 01's tail: {name, sections: [[start, end, name]]}: the take's timing as already made (Whisper never runs here) with each run of
    lines it did not hear placed by the sections and the vocal stem's rests (timing.by_sections); without a vocal stem the even share stays, said."""
    import soundfile as sf
    name = str(data.get("name", ""))
    r = timing_async(name, False, True)
    rows = r.get("rows")
    if not rows:
        raise NotYet("not timed yet")
    if not any(x.get("guessed") for x in rows):
        return {"rows": rows, "placed": 0, "said": "every line was heard"}
    d = take_dir(name)
    stem = next((p for pat in ("derived/stems-*/vocals.flac", "derived/stems-*/lead_vocal.flac", "derived/stems-*/vocals.wav", "derived/stems-*/lead_vocal.wav")
                 for p in sorted(d.glob(pat)) if p.is_file()), None)
    if stem is None:
        return {"rows": rows, "placed": 0, "why": "no vocal stem to hear the voice's rests in: the guessed lines keep their even share"}
    key = (str(stem), stem.stat().st_mtime_ns)
    if key not in VOICED_SEEN:
        VOICED_SEEN[key] = timing.voiced(stem)
        while len(VOICED_SEEN) > 16:
            VOICED_SEEN.pop(next(iter(VOICED_SEEN)))
    out = timing.by_sections(rows, data.get("sections") or [], VOICED_SEEN[key], sf.info(str(stem)).duration)
    return {"rows": out, "placed": sum(1 for x in out if x.get("placed")), "stem": stem.relative_to(d).as_posix()}


def bounce_async(name, rel, mix, versions, members, title="", dry=False):
    """HERESY 2316: bounce in place: what `members` put into the master as the mix stands (daw_mix.bounce), written as a lane of its own (a
    branch of kind "bounce" whose file says its track), the members muted by the page once it lands. Checked before it is queued."""
    d, info = daw_info(name, rel)
    if not isinstance(mix, dict) or mix.get("schema") != daw_mix.SCHEMA:
        raise ValueError('the mix is a ruach.mix/1 value')
    names = [s["name"] for s in info["strips"]] + [daw_kit.REST]
    try:
        daw_mix.parse(mix, names, int(info["rate"]))
    except Exception as e:
        raise ValueError(str(e))
    members = [str(m) for m in (members or []) if str(m) in names]
    if not members:
        raise ValueError("bounce: name strips of this set")
    versions = {k: str(v) for k, v in (versions or {}).items() if isinstance(k, str)}
    for s in info["strips"]:
        if s["name"] in versions and versions[s["name"]] not in [v["path"] for v in s["versions"]]:
            raise ValueError(f"{versions[s['name']]} is not a version of {s['name']}")
    taken = {s["name"] for s in info["strips"]}
    k = 1
    while f"bounce_{k}" in taken:
        k += 1
    track = f"bounce_{k}"
    title = name_rule.check(title or "", 60) or f"Bounce {k}"   # HERESY 2462: the bounce's name keeps the names' rule
    did = _new_did(name, "bounce-")
    key = f"daw:{name}:{did}"
    dry = bool(dry)                                   # HERESY 2366: without the room and the delay
    job = {"status": "queued", "started": time.time(), "kind": "bounce", "id": did, "label": "Bounce in place, dry" if dry else "Bounce in place", "dry": dry}
    held = one_job(name, "bounce", key, job, info["set"], mix, versions, members, dry)
    if held:
        return dict(held, track=track, title=title)
    tmp = d / "derived" / (did + ".part")

    def work():
        try:
            with cpu:
                if job.get("stop"):
                    raise RuntimeError("stopped")
                job["status"] = "running"
                tmp.mkdir(parents=True, exist_ok=True)
                spec = tmp / ".spec.json"
                Path(spec).write_text(json.dumps({"set": info["set"], "mix": mix, "versions": versions, "bounce": {"members": members, "title": title, "track": track, "dry": dry}}, ensure_ascii=False), encoding="utf-8")
                p = subprocess.Popen([str(LAB_PY), str(HERE / "daw_job.py"), str(d), str(spec), str(tmp)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
                try:
                    out, err = p.communicate(timeout=3600)
                except subprocess.TimeoutExpired:    # HERESY 3456: communicate leaves the child running past its hour; it is ended, not left
                    p.kill()
                    p.communicate()
                    raise RuntimeError("the DAW job took more than an hour: stopped")
                if job.get("stop"):
                    raise RuntimeError("stopped")
                if p.returncode != 0:
                    raise RuntimeError("the bounce failed: " + failwords.cause(err, "no output", code=p.returncode))
                r = json.loads(out.strip().splitlines()[-1])
                spec.unlink()
            manifest = {"id": did, "kind": "bounce", "label": "Bounce in place, dry" if dry else "Bounce in place", "dry": dry, "parent": name, "source": info["set"], "members": members, "track": track,
                        "gain_db": r["gain_db"], "mix": mix, "versions": r["versions"], "report": r["report"],
                        "realm": collection.take_realms(OUTPUTS, [name])[name],
                        "files": [dict(f, path=f"derived/{did}/{f['file']}") for f in r["files"]], "took": r["took"],
                        "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()
            tmp.rename(d / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            shutil.rmtree(tmp, ignore_errors=True)   # HERESY 3456: a failed bounce leaves no .part of full WAVs behind; a stopped one as the mix
            job_failed(job, e)
    _spawn(work, job, tmp)
    return dict(job, name=name, track=track, title=title)


def daw_stop(name, did):
    """HERESY 1539: a DAW mix stopped by the hand: off the queue if it waits, its process ended if it runs."""
    key = f"daw:{name}:{did}"
    with jobs_lock:
        job = jobs.get(key)
        was = (job or {}).get("status")
        if was not in ("queued", "running") or not jobtable.stop(job, "stop", "stopping", "said"):
            raise FileNotFoundError("no such mix waiting or running")
        if was == "queued":                           # HERESY 3573: told as taken off, to every page that watches it; its thread leaves the line quietly
            job.update(status="failed", error=OFF_QUEUE, ended=time.time())
    _end_processes(job)                               # HERESY 3573: as every job's, with what the mix started
    _kind, what, _n = job_says(key, job)
    act_say(f"{what} \u00b7 {name} \u00b7 " + (OFF_QUEUE if was == "queued" else STOPPED))
    return {"stopping": did, "was": was}


def stems_async(name, mode, source="", hw="", engines=""):
    if mode not in ("vocals", "four", "six", "eight"):        # HERESY 1462: six, with BS-Roformer-SW; 1463: eight
        raise ValueError("mode is vocals, four, six or eight")
    # HERESY 3085: the engines away from the first of each stage name a set of their own (stems-eight-leapxe-kit beside stems-eight); none
    # said, the set and its key as before
    eng = stem_engines.parse(engines, mode)
    tail = stem_engines.suffix(eng)
    d = take_dir(name)
    audio, did, key = take_audio.of(d) or d / "audio.wav", f"stems-{mode}{tail}", f"stems:{name}:{mode}{tail}"   # HERESY 3571
    # HERESY 1169 (Viktor 08.10.2026: «Апскейлер нужен в двух местах - перед разделением на стемы…»): stems from a file of
    # the tree (a debuzzed or an upscaled take) are a set of their own beside the take's, their source in the manifest;
    # the same file split again answers with the set it gave
    if source:
        audio = source_of(name, autoeq.refuse(source, "the stems' split"))[0]   # HERESY 3476
        for man in sorted(d.glob(f"derived/stems-{mode}-*/manifest.json")):
            try:
                made = json.loads(Path(man).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if made.get("source") == source and (made.get("engines") or {}) == eng:   # HERESY 3085: split by the same engines
                return made
        did, key = f"stems-{mode}{tail}-" + time.strftime("%Y%m%d-%H%M%S"), f"stems:{name}:{mode}{tail}:{source}"
    target = d / "derived" / did
    with jobs_lock:
        job = standing(key)                              # HERESY 3573: by a press, a look or the Studio itself
        if job:
            return dict(job, name=name)
        if (target / "manifest.json").is_file():
            return json.loads(Path(target / "manifest.json").read_text(encoding="utf-8"))
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "stems", "mode": mode, "id": did, "hw": hw if hw in ("cpu", "wait") else ""}
        jobs[key] = job

    def work():
        try:
            need_stems(mode, eng) if eng else need_stems(mode)   # HERESY 2986: before its turn, in words; 3085: the engines' too
            # BS-Roformer and htdemucs_ft; HERESY 2984: with no card here, the processor; HERESY 3020: busy cards offer the processor or a wait
            need = card_needs.stems(mode, eng)      # HERESY 3533: this split's hungriest stage
            with card_turn(job, need, "stems", name, f"{ACT_SAY['stems']} · {name}", cpu=True, mode=mode) as gpu:
                env = dict(os.environ, CUDA_VISIBLE_DEVICES="" if gpu is None else str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID")
                tmp = d / "derived" / (did + ".part")
                shutil.rmtree(tmp, ignore_errors=True)
                cmd = [str(LAB_PY), str(HERE / "stems_job.py"), str(audio), str(tmp), mode] + ([stem_engines.word(eng)] if eng else [])
                if gpu is None:
                    env, cmd = behind_training(env, cmd)
                p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=3600 * (12 if gpu is None else 1), encoding="utf-8", errors="replace")
                if p.returncode != 0 and gpu is not None and cards_busy.ran_out(p.stderr):   # HERESY 3533
                    raise cards_busy.OutOfRoom(need, ACT_SAY["stems"]).offer("stems", name, True, mode)
                if p.returncode != 0:
                    raise RuntimeError("stems failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                r = json.loads(p.stdout.strip().splitlines()[-1])
            manifest = {"id": did, "kind": "stems", "parent": name, "mode": mode, "source": source or "the take", "models": r["models"],
                        "model_rate": r.get("model_rate"),           # HERESY 3542: 44100, the models' own; absent in the sets split before
                        **({"engines": eng} if eng else {}),         # HERESY 3085
                        "files": [dict(s, path=f"derived/{did}/{s['file']}") for s in r["stems"]],
                        "took": r["took"], "gpu": "processor" if gpu is None else gpu, "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573: a Stop up to here leaves nothing of it
            winx.replace_dir(tmp, target)   # HERESY 3462: the old aside first, deleted last (Windows held files)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e, **cards_busy.busy_of(e))   # HERESY 3020: the offer with it
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return _begun(key, job, name)


# HERESY 2677 (Viktor 18.11.2026: «Голос поверх своей минусовки … строй, раз сам предложил, и строй основательно, чтобы не возвращаться к
# этому позже»): a voice over the user's own backing; backing.py says the way and does the sound's work. Read: the backing (a take of the
# Library, a file of its tree, or an import through the gate) has its guide vocal split off when one is heard there, its score written by
# SheetSage2 (the engine's /transcribe), the bed made of that score, its bar grid heard; kept beside the backing (backing-read.json, by its
# file, its time and size and the choices). Finish: the song the page sang on that bed (an engine job, waited for here, or a take already
# sung) has its voice split off, laid on the backing bar by bar, levelled against it as the model levelled it against its own band, mixed,
# and kept as a new take with both stems (derived/stems-vocals), its family tree under the song, filed where the page said
BACKING_KEEP = "backing-read.json"
BACKING_DONE = {}                                    # the finished ones by their key, for the page that asks after them (until a restart)
BACKING_TRANSCRIBERS = ("heretical", "refined", "sheetsage2", "sheetsage2-bf16", "sheetsage2-refined", "sheetsage2-exact")   # the page's names and the engine's


def _backing_card(why):
    """A card for a split, or None for the processor: a card of the lab's jobs the guard gives (8 GB, as the Refiner's stems; the idle
    engine's models make room when the engine is on CUDA, as for the Refiner: on the Intel Arc they hold no CUDA card), never one a
    training run holds."""
    if not torch_sees_cards():                        # HERESY 2986: torch here reads on the processor
        return None
    held = set()
    for rname, run in list(training.RUNS.items()):
        if run.get("status") in ("running", "stopping"):
            held.update(training.run_cards(training._meta(training.paths(KIT)["runs"] / rname)))
    unload = True
    try:
        unload = any(str(g.get("name", "")).startswith("CUDA") for g in _engine_ask("/hardware", timeout=5).get("gpus") or [])
    except (OSError, ValueError):
        pass
    try:
        gpu, _free = free_gpu(card_needs.stems("vocals"), why=why, unload=unload)   # HERESY 3533: the split of the voice alone
    except RuntimeError:
        return None
    return None if gpu in held else gpu


def _backing_split(name, source, job, what):
    """(voice, band, how) of a take or a file of its tree: a set of stems of that sound already made (each mode keeps vocals and instrumental),
    else split now (stems_job.py vocals, as the Refiner splits) on a card the guard gives, or on a share of the processor when none can."""
    d = take_dir(name)
    want = source or "the take"
    for man in sorted(d.glob("derived/stems-*/manifest.json")):
        try:
            m = json.loads(Path(man).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if (m.get("source") or "the take") != want:
            continue
        files = {f.get("name"): d / (f.get("path") or f"derived/{m.get('id')}/{f.get('file')}") for f in m.get("files") or []}
        if files.get("vocals") and files.get("instrumental") and files["vocals"].is_file() and files["instrumental"].is_file():
            return files["vocals"], files["instrumental"], "split before (" + str(m.get("id")) + ")"
    audio = source_of(name, source)[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    did = "stems-vocals" if not source else "stems-vocals-" + time.strftime("%Y%m%d-%H%M%S")
    target, tmp = d / "derived" / did, d / "derived" / (did + ".part")
    need_stems("vocals")                              # HERESY 2986
    with turn(job):
        job["stage"] = what
        gpu = _backing_card("a voice over a backing: " + what)
        job["gpu"] = gpu
        env = dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES="" if gpu is None else str(gpu))
        if gpu is None:                              # on the processor: a quarter of its cores at most, behind everything else
            n = str(max(2, min(16, (os.cpu_count() or 8) // 4)))
            env.update(OMP_NUM_THREADS=n, MKL_NUM_THREADS=n, OPENBLAS_NUM_THREADS=n, LAB_SPLIT_OVERLAP="2")   # half the windows, half the time
        shutil.rmtree(tmp, ignore_errors=True)
        t0 = time.time()
        p = subprocess.run([str(LAB_PY), str(HERE / "stems_job.py"), str(audio), str(tmp), "vocals"], env=env, capture_output=True, text=True,
                           timeout=7200, preexec_fn=(lambda: os.nice(10)) if gpu is None and os.name == "posix" else None, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            raise RuntimeError("the split failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        r = json.loads(p.stdout.strip().splitlines()[-1])
    manifest = {"id": did, "kind": "stems", "parent": name, "mode": "vocals", "source": want, "models": r["models"], "model_rate": r.get("model_rate"),
                "files": [dict(s, path=f"derived/{did}/{s['file']}") for s in r["stems"]], "took": r["took"],
                "gpu": "processor" if gpu is None else gpu, "created": time.strftime("%Y-%m-%d %H:%M"), "made_for": "a voice over a backing"}
    Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        jobtable.still()                              # HERESY 3573
    except jobtable.Stopped:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    winx.replace_dir(tmp, target)   # HERESY 3462: the old aside first, deleted last (Windows held files)
    where = "on the processor" if gpu is None else f"on {proc_name(gpu)}"
    return target / "vocals.flac", target / "instrumental.flac", f"split now {where}, {round(time.time() - t0)} s"


def _backing_run(args, timeout=1800, script="backing.py"):
    """backing.py (or arrangement.py, HERESY 3486) in the Studio's environment, behind everything else; its one line of JSON."""
    p = subprocess.run([str(LAB_PY), str(HERE / script)] + [str(a) for a in args], capture_output=True, text=True, timeout=timeout, cwd=str(HERE),
                       preexec_fn=(lambda: os.nice(10)) if os.name == "posix" else None, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(failwords.cause(p.stderr, script + " said nothing", code=p.returncode))
    return json.loads(p.stdout.strip().splitlines()[-1])


def _engine_ask(path, data=None, ctype="application/json", timeout=60):
    import urllib.request
    req = urllib.request.Request(ENGINE_URL + path, data=data, method="POST" if data is not None else "GET",
                                 headers={"Content-Type": ctype} if data is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def _engine_wait(jid, job, every=2.0):
    """An engine job waited for: its status when done; refused aloud when it failed, was stopped, or the engine forgot it."""
    lost = 0
    while True:
        if job.get("cancel"):
            raise Cancelled(OFF_QUEUE)
        try:
            st = _engine_ask(f"/job?id={urllib.parse.quote(str(jid))}")
            lost = 0
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise RuntimeError("the engine does not know the song (restarted?): nothing will come of it")
            st = {}
        except OSError:
            lost += 1
            if lost > 150:                           # five minutes without the engine
                raise RuntimeError("the engine stopped answering")
            st = {}
        s = st.get("status")
        if s == "done":
            job.pop("engine", None)
            return st
        if s in ("failed", "cancelled"):
            raise RuntimeError("the song " + ("was stopped" if s == "cancelled" else "failed: " + str(st.get("error") or "the engine said no more")))
        if s:
            job["engine"] = s
        time.sleep(every)


def _wav_whole(audio):
    """HERESY 3486: a sound as a mono WAV at 24 kHz, (its bytes, "") or (b"", why not). By a file, never a pipe: into a pipe ffmpeg cannot go back and write how long
    the WAV is, and the engine's upload gate refuses such a one as cut off, so no stem and no backing with its guide vocal split off could be read"""
    import tempfile
    (KIT / "tmp").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="backing-wav-", dir=str(KIT / "tmp")) as tmp:
        out = Path(tmp) / "backing.wav"
        p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(audio), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(out)],
                           capture_output=True, timeout=600)
        if p.returncode != 0:
            return b"", failwords.cause(p.stderr.decode("utf-8", "replace"), "?", code=p.returncode)
        return out.read_bytes(), ""


def _backing_transcribe(name, path, audio, transcriber, job):
    """The backing's score by SheetSage2 (the engine's /transcribe, its queue like a song's): melody and chords. The take's own sound goes by
    its name; anything else as a mono WAV at 24 kHz, the rate the transcriber hears (a few MB for minutes)."""
    form = {"transcriber": transcriber}
    if not path and audio.name in ("audio.wav", "audio.mp3") and audio.parent == take_dir(name):   # HERESY 3571: the engine reads a take sung to MP3 too
        r = _engine_ask("/transcribe?take=" + urllib.parse.quote(name) + "&transcriber=" + urllib.parse.quote(transcriber), b"", "application/octet-stream")
    else:
        sound, why = _wav_whole(audio)
        if why:
            raise RuntimeError("the backing could not be read for its score: " + why)
        b = "----ruach-backing-" + os.urandom(12).hex()
        parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in form.items()]
        parts += [f'--{b}\r\nContent-Disposition: form-data; name="audio"; filename="backing.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode(), sound, b"\r\n",
                  f"--{b}--\r\n".encode()]
        r = _engine_ask("/transcribe", b"".join(parts), "multipart/form-data; boundary=" + b, timeout=300)
    if not r.get("id"):
        raise RuntimeError("the engine did not take the transcription: " + str(r.get("error") or r))
    job["engine_job"] = r["id"]
    _engine_wait(r["id"], job)
    res = _engine_ask(f"/job?id={urllib.parse.quote(str(r['id']))}&result=1")
    if not res.get("abc"):
        raise RuntimeError("SheetSage2 wrote no score of the backing")
    return res["abc"], res.get("transcriber") or transcriber


def _backing_kept(d):
    try:
        return json.loads(Path(d / BACKING_KEEP).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _backing_key(name, path, transcriber, split):
    if transcriber not in BACKING_TRANSCRIBERS:
        raise ValueError("transcriber is one of " + ", ".join(BACKING_TRANSCRIBERS))
    audio = source_of(name, path)[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    st = audio.stat()
    return audio, f"{path or 'the take'}|{transcriber}|{'split' if split else 'whole'}", [int(st.st_mtime), int(st.st_size)]


def backing_read_of(name, path="", transcriber="heretical", split=True):
    """What the read of this backing found, kept; None when it is not read (or its file changed since)."""
    d = take_dir(name)
    _audio, k, stamp = _backing_key(name, path, transcriber, split)
    hit = _backing_kept(d).get(k)
    return hit["read"] if hit and hit.get("of") == stamp else None


def backing_read_async(name, path="", transcriber="heretical", split=True):
    d = take_dir(name)
    audio, k, stamp = _backing_key(name, path, transcriber, split)
    got = backing_read_of(name, path, transcriber, split)
    if got:
        return got
    key = f"backing:{name}:read:{k}"
    with jobs_lock:
        job = standing(key)                              # HERESY 3573: by a press, a look or the Studio itself
        if job:
            return dict(job, name=name)
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "backing", "label": "Read the backing", "stage": "queued"}
        jobs[key] = job

    def work():
        try:
            job["status"] = "running"
            clean, said = audio, {"split": False, "how": "kept whole, as asked"}
            if split:
                voc, inst, how = _backing_split(name, path, job, "the guide vocal split off")
                job["stage"] = "the guide vocal measured"
                lv = _backing_run(["level", voc, inst], timeout=900)
                g = backing.guide(lv["a"], lv["b"])
                said = {"split": bool(g["guide"]), "gap": g["gap"], "voice_lufs": lv["a"]["lufs"], "band_lufs": lv["b"]["lufs"], "how": how}
                if g["guide"]:
                    clean = inst
            job["stage"] = "its chords and bars written (SheetSage2)"
            abc, wrote = _backing_transcribe(name, path, clean, transcriber, job)
            b = backing.bed(abc)
            job["stage"] = "its beats heard"
            import tempfile
            import soundfile as sf
            fd, sp = tempfile.mkstemp(suffix=".abc", dir=str(KIT / "tmp"))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(abc)
            try:
                g = _backing_run(["grid", clean, sp], timeout=900)
            finally:
                os.unlink(sp)
            bars = g.get("bars") or []
            at = dict(zip(g.get("bar_numbers") or [], bars))   # the score's bar n at its second (bars before the sound's start are not in the grid)
            info = sf.info(str(clean))
            secs = info.frames / info.samplerate
            form = []
            for f in b["form"]:
                a, z = at.get(f["first"] + 1), at.get(f["first"] + f["bars"] + 1)
                form.append(dict(f, start=None if a is None else round(a, 2), end=round(z if z is not None else secs, 2)))
            read = {"name": name, "path": path, "split": said, "clean": os.path.relpath(clean.resolve(), d.resolve()), "transcriber": wrote, "seconds": round(secs, 2),
                    "key": b["key"], "meter": b["meter"], "bpm": b["bpm"], "bars": b["bars"], "chords": b["chords"], "notes": b["notes"], "form": form,
                    "score": abc, "bed": b["abc"], "grid": {"bars": bars, "num": g.get("num"), "den": g.get("den"), "bpm": g.get("bpm"), "said": g.get("said"),
                                                         "sure": g.get("phase_sure")},
                    "made": time.strftime("%Y-%m-%d %H:%M")}
            # the bed is sung at the transcriber's tempo, the voice laid on the beats heard: apart by more than 4 % they are said (the
            # stretch holds a bar to 15 %, past it the voice drifts)
            hb, wb = g.get("bpm"), b["bpm"]
            drift = round((hb / wb - 1) * 100, 1) if hb and wb else None
            read["tempo"] = {"score": wb, "heard": hb, "drift": drift, "agree": drift is not None and abs(drift) <= 4.0}
            jobtable.lands()
            kept = _backing_kept(d)
            kept[k] = {"of": stamp, "read": read}
            tmpf = d / (BACKING_KEEP + ".part")
            Path(tmpf).write_text(json.dumps(kept, ensure_ascii=False), encoding="utf-8")
            os.replace(tmpf, d / BACKING_KEEP)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def _backing_take(sung, read, rep, made, title, ws, more=None):
    """The new take: the mix as its audio.wav, its two stems as a set the DAW opens (written at the mix's level, their sum the take), the
    song's request with what was done, its family tree under the song, its realm the song's; filed in ws when one is given. more (HERESY 3486): what the
    request says instead of the backing (read is None then): a song's own voice over its new arrangement."""
    sd = take_dir(sung)
    req = json.loads(Path(sd / "request.json").read_text(encoding="utf-8"))
    try:
        meta0 = json.loads(Path(sd / "meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta0 = {}
    base = str(meta0.get("title") or req.get("title") or sung)
    # the page's name for it (in its language) kept to the names' rule as cleaned, never refused at the end of a long job
    title = (name_rule.cleaned(title, 200) if (title or "").strip() else "") or name_rule.cleaned(base + " over the backing", 200) or "voice over the backing"
    stamp, k = time.strftime("%Y%m%d-%H%M%S"), 1
    while True:
        name = f"{stamp}-{k:02d}-backing-" + slug(title)
        d = OUTPUTS / name
        try:
            d.mkdir(parents=True)
            break
        except FileExistsError:
            if k >= 99:
                raise
            k += 1
    try:
        os.replace(made / "audio.wav", d / "audio.wav")
        sdir = d / "derived" / "stems-vocals"
        sdir.mkdir(parents=True)
        os.replace(made / "vocals.flac", sdir / "vocals.flac")
        os.replace(made / "instrumental.flac", sdir / "instrumental.flac")
        secs = rep["seconds"]
        files = [{"name": "vocals", "title": "Voice", "file": "vocals.flac", "seconds": secs, "rate": backing.RATE, "path": "derived/stems-vocals/vocals.flac"},
                 {"name": "instrumental", "title": "Backing", "file": "instrumental.flac", "seconds": secs, "rate": backing.RATE,
                  "path": "derived/stems-vocals/instrumental.flac"}]
        Path(sdir / "manifest.json").write_text(json.dumps({"id": "stems-vocals", "kind": "stems", "parent": name, "mode": "vocals", "source": "the take", "models": ["backing.py (HERESY 2677)"],
                   "files": files, "took": rep.get("took"), "gpu": None, "created": time.strftime("%Y-%m-%d %H:%M"),
                   "made_for": "a voice over a backing: the voice as laid and levelled, the backing as it came; their sum is the take"}, ensure_ascii=False, indent=2), encoding="utf-8")
        meta = {"title": title, "created": int(time.time()), "seconds": secs, "format": "wav24", "favorite": False, "truncated": False,
                "render_seconds": rep.get("took") or 0, "song": 0, "variation": 0, "provided_score": True, "model": meta0.get("model") or "import"}
        try:
            meta["realm"] = collection.take_realms(OUTPUTS, [sung])[sung]   # HERESY 2298: of its song's realm, written when made
        except (OSError, ValueError, KeyError) as e:
            print(f"[lab] {name}: its realm not written, it follows its song's: {e}", file=sys.stderr, flush=True)
        Path(d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=4), encoding="utf-8")
        req = dict(req, title=title, parent=sung, alignment=rep, **(more or {"what": "voice over the backing",
                   "backing": {"take": read["name"], "path": read["path"], "clean": read["clean"], "transcriber": read["transcriber"], "split": read["split"],
                               "key": read["key"], "meter": read["meter"], "bpm": read["bpm"], "bars": read["bars"]}}))
        Path(d / "request.json").write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    out = {"name": name, "title": title, "seconds": secs}
    if ws:
        try:
            collection.collection_post(config_dir(), OUTPUTS, {"op": "ws-add", "workspace": ws, "names": [sung, name]})
            out["workspace"] = ws
        except (OSError, ValueError) as e:
            out["workspace_error"] = str(e)[:200]
    return out


def backing_finish_async(name, path="", transcriber="heretical", split=True, engine_job="", sung="", ws="", title=""):
    """The voice of a song sung on the backing's bed laid on the backing: the song is an engine job (waited for) or a take already sung."""
    if not engine_job and not sung:
        raise ValueError("finish what: an engine job (job) or a sung take (take)")
    if sung:
        take_dir(sung)
    read = backing_read_of(name, path, transcriber, split)
    if not read:
        raise ValueError("read the backing first: its bars are what the voice is laid on")
    key = f"backing:{name}:finish:{engine_job or sung}"
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=name)
        if job:
            jobs.pop(key)
        job = {"status": "queued", "started": time.time(), "kind": "backing", "label": "Voice over the backing", "stage": "the song sung",
               "engine_job": engine_job, "sung": sung}
        jobs[key] = job
    BACKING_DONE.pop(key, None)

    def work():
        made = None
        try:
            job["status"] = "running"
            take = sung
            if engine_job:
                st = _engine_wait(engine_job, job)
                if not st.get("takes"):
                    raise RuntimeError("the song made no take")
                take = st["takes"][0]
                job["sung"] = take
            voc, band, how = _backing_split(take, "", job, "the song's voice split off")
            job["stage"] = "the voice laid on the backing, bar by bar"
            import tempfile
            made = Path(tempfile.mkdtemp(prefix=".backing-", dir=str(OUTPUTS)))   # beside the takes (one disk, a rename), hidden from the Library
            spec = {"backing": str(take_dir(name) / read["clean"]), "take_vocals": str(voc), "take_band": str(band), "bars": read["grid"]["bars"],
                    "num": read["grid"].get("num") or 4, "limit": backing.LIMIT}
            Path(made / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
            with cpu:
                rep = _backing_run(["voice", made / "spec.json", made], timeout=3600)
            rep["split"] = how
            job["stage"] = "kept as a new take"
            jobtable.lands()
            out = _backing_take(take, read, rep, made, title, ws)
            out.update(sung=take, report=rep, status="done")
            BACKING_DONE[key] = out
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
        finally:
            if made is not None:
                shutil.rmtree(made, ignore_errors=True)
    _spawn(work, job)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def backing_finish_of(name, engine_job="", sung=""):
    key = f"backing:{name}:finish:{engine_job or sung}"
    with jobs_lock:
        job = jobs.get(key)
        if job:
            return dict(job, name=name)
    if key in BACKING_DONE:
        return BACKING_DONE[key]
    if was := jobs.ended(key):                       # HERESY 3573: stopped or failed, and let go of since
        return dict(was, name=name)
    raise FileNotFoundError("no such voice over a backing here (the lab was restarted since?)")


# HERESY 3486 (the idea is Fixou's, «INSTRU PRO», discussion 49; Viktor 23.12.2026: «Если считаешь, что всем будет польза от идеи INSTRU PRO V8, то внедряй
# в Студию»): a song's own voice laid over its new arrangement: the song's voice split off, the song followed through the arrangement (arrangement.py), the
# voice stretched along, levelled as it stood against its own band, and kept as a new take with both stems for the Refiner's DAW; or, asked from the
# DAW itself (lane), laid as one more lane of the take that is open there, whatever stems it is split into
ARRANGED = {}                                        # the finished ones by their key, until a restart


def _arrangement_clock(new, of):
    """(a beat, a bar) in seconds: by the arrangement's own score, else the one written from its sound, else the song's; (0, 0) when none reads:
    arrangement.py takes the beat it hears then"""
    for name, f in ((new, "request.json"), (new, "score-from-sound.abc"), (of, "request.json")):
        try:
            text = Path(take_dir(name) / f).read_text(encoding="utf-8")
            return arrangement.clock_of(str(json.loads(text).get("abc") or "") if f.endswith(".json") else text)
        except (OSError, ValueError):
            continue
    return 0.0, 0.0


def arrangement_voice_async(of, engine_job="", take="", ws="", title="", lane=False):
    """The voice of the take `of` over its new arrangement: an engine job (waited for) or a take already sung."""
    if not engine_job and not take:
        raise ValueError("over which arrangement: an engine job (job) or a take (take)")
    if not source_of(of, "")[0]:
        raise FileNotFoundError(f"no audio in {of}")
    if take:
        take_dir(take)
        if take == of:
            raise ValueError("a song's voice goes over another take, not over itself")
    key = f"arrangement:{of}:{engine_job or take}" + (":lane" if lane else "")
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=of)
        job = {"status": "queued", "started": time.time(), "kind": "backing", "label": "The song's voice over its new arrangement", "stage": "the arrangement sung",
               "engine_job": engine_job, "sung": take}
        jobs[key] = job
    ARRANGED.pop(key, None)

    def work():
        made = None
        try:
            job["status"] = "running"
            new = take
            if engine_job:
                st = _engine_wait(engine_job, job)
                if not st.get("takes"):
                    raise RuntimeError("the song made no take")
                new = st["takes"][0]
                job["sung"] = new
            req = json.loads(Path(take_dir(new) / "request.json").read_text(encoding="utf-8"))
            beat, bar = _arrangement_clock(new, of)
            voc, band, how = _backing_split(of, "", job, "the song's voice split off")
            job["stage"] = "the song followed through the arrangement, its voice laid on it"
            import tempfile
            made = Path(tempfile.mkdtemp(prefix=".backing-", dir=str(OUTPUTS)))
            spec = {"arrangement": str(source_of(new, "")[0]), "song": str(source_of(of, "")[0]), "song_vocals": str(voc), "song_band": str(band), "beat_s": beat, "bar_s": bar, "lane": lane}
            Path(made / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
            with cpu:
                rep = _backing_run(["voice", made / "spec.json", made], timeout=3600, script="arrangement.py")
            rep["split"] = how
            if lane:
                job["stage"] = "laid as a lane"
                man = daw_audio_lane(new, (title or of) + ".flac", (made / "voice.flac").read_bytes(), voice=dict({"of": of}, **{k: rep.get(k) for k in ("check", "changed", "offset_s", "sure")}))
                ARRANGED[key] = {"name": new, "lane": man["files"][0]["track"], "title": title, "sung": new, "report": rep, "status": "done"}
                with jobs_lock:
                    jobs.pop(key, None)
                return
            job["stage"] = "kept as a new take"
            try:
                words = json.loads(Path(take_dir(of) / "request.json").read_text(encoding="utf-8")).get("lyrics") or ""
            except (OSError, ValueError):
                words = ""
            jobtable.lands()
            out = _backing_take(new, None, rep, made, title, ws, {"what": "the song's voice over its new arrangement", "voice_of": of, "instrumental": False,
                                                                 "lyrics": words or req.get("lyrics") or ""})
            out.update(sung=new, report=rep, status="done")
            ARRANGED[key] = out
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
        finally:
            if made is not None:
                shutil.rmtree(made, ignore_errors=True)
    _spawn(work, job)
    return dict(job, name=of)


def arrangement_voice_of(of, engine_job="", take="", lane=False):
    key = f"arrangement:{of}:{engine_job or take}" + (":lane" if lane else "")
    with jobs_lock:
        job = jobs.get(key)
        if job:
            return dict(job, name=of)
    if key in ARRANGED:
        return ARRANGED[key]
    if was := jobs.ended(key):                       # HERESY 3573
        return dict(was, name=of)
    raise FileNotFoundError("no such voice over an arrangement here (the lab was restarted since?)")


# HERESY 1834 (Viktor 28.10.2026: «вживляй MuScriptor в Студию — в паспорт треков и в самого Огранщика»): the take, or a file of its tree (a
# stem, a mix, a remaster), into multi-instrument MIDI: a set of its own under derived/ (midi-SIZE-STAMP: song.mid, notes.json, manifest.json),
# as the stems are. The same sound at the same size and choice again answers with the set it gave. On the processor, one at a time
# (muscriptor.py's own lock), never waiting for a card
def midi_async(name, size="", source="", only="", fresh=False):   # HERESY 2913: fresh: transcribed again, the set made kept beside the new
    autoeq.refuse(source, "the transcription")       # HERESY 3476
    d = take_dir(name)
    if not muscriptor.binary(KIT).is_file():
        raise FileNotFoundError(muscriptor.not_built())   # HERESY 2992: on Windows the package's engine\cpu, not build.sh
    size = muscriptor.pick(KIT, size)
    if not size:
        raise FileNotFoundError("no MuScriptor model here: Engine → Models → Sound to MIDI fetches one")
    if only and not re.fullmatch(r"[a-z_]+(,[a-z_]+)*", only):
        raise ValueError("only is a list of instrument groups, as electric_bass,drums")
    audio = source_of(name, source)[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    said = source or "the take"
    key = f"midi:{name}:{size}:{said}:{only}"
    if getattr(_TL, "by", "") == "look":               # HERESY 3573: a pass made anew is waited for, not answered by the set of the one before
        with jobs_lock:
            job = jobs.get(key)
            if job and job.get("status") in ("queued", "running"):
                return dict(job, name=name)
    for man in ([] if fresh else sorted(d.glob(f"derived/midi-{size}-*/manifest.json"), reverse=True)):
        try:
            made = json.loads(Path(man).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if made.get("source") == said and made.get("only", "") == only:
            return made
    with jobs_lock:
        job = standing(key)                              # HERESY 3573: by a press, a look or the Studio itself
        if job:
            return dict(job, name=name)
        if lost := only_looked():
            return dict(lost, name=name)
        did = _free_did(name, f"midi-{size}-")
        job = {"status": "queued", "started": time.time(), "kind": "midi", "size": size, "id": did, "source": said, "progress": 0.0}
        jobs[key] = job

    def work():
        try:
            tmp, target = d / "derived" / (did + ".part"), d / "derived" / did
            shutil.rmtree(tmp, ignore_errors=True)
            r = muscriptor.run(KIT, audio, tmp, size, only, job)
            manifest = {"id": did, "kind": "midi", "parent": name, "source": said, "size": size, "only": only,
                        "engine": r.get("engine"), "device": r.get("device"), "seconds": r.get("seconds"), "took": r.get("took"),
                        "instruments": r.get("instruments", []), "notes": len(r.get("notes", [])),
                        "files": [{"file": "song.mid", "path": f"derived/{did}/song.mid", "kind": "midi", "title": "MIDI"},
                                  {"file": "notes.json", "path": f"derived/{did}/notes.json", "kind": "text", "title": "the notes"}],
                        "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573: a Stop up to here leaves nothing of it
            winx.replace_dir(tmp, target)   # HERESY 3462: the old aside first, deleted last (Windows held files)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)



# HERESY 2913 (Viktor 20.11.2026: «экспорт в MIDI из всего, к чему он прикручен, поднимать модальное окно с диалогом… либо пусть прямо здесь запускает
# профессиональное стемирование через MuScriptor, и дожидается результата. Все такие стемы сразу привязываем к этому родительскому треку»): the take
# transcribed (way mix: MuScriptor on the mix; way stems: the take's stems, split first when it has none, each transcribed with its own groups and its
# notes' velocities from its own attacks) and written as one MIDI file on the take's own beats (midi_export.py), with the stems' own files in a zip.
# Each pass is a MIDI set of the tree as before (midi_async), the stems a stems set, the export a set of its own (derived/midi-export-STAMP); the
# same way, size and grid asked again answers with the export made, unless again. One at a time a take; stop between and inside the passes
EXPORT_STEMS = ("drums", "bass", "piano", "guitar", "winds", "other", "lead_vocal", "vocals")


def midi_export_plan(name):
    """What the dialog offers: the program and the sizes, the stems the take has, the estimates on this machine, the exports made, a run going"""
    d = take_dir(name)
    st = muscriptor.status(KIT)
    sets = midi_sets(name)["sets"]
    stems = _export_stems(d)
    seconds = 0.0
    try:
        seconds = float(json.loads(Path(d / "meta.json").read_text(encoding="utf-8")).get("seconds") or 0)
    except (OSError, ValueError):
        pass
    if not seconds:
        try:
            import soundfile as sf                      # as the lab's other readers take it, at the use
            seconds = sf.info(str(take_audio.need(d))).duration
        except Exception:                               # an import's sound under another name: the estimate says nothing then
            seconds = 0.0
    n = len(stems["files"]) if stems else 6
    with jobs_lock:
        run = jobs.get(f"midiexport:{name}")
        run = dict(run) if run else None
    return {"status": st, "seconds": round(seconds, 2), "stems": stems, "bytes": muscriptor.BYTES,
            "estimate": {s: {"mix": midi_export.estimate(sets, s, seconds), "stems": midi_export.estimate(sets, s, seconds, n)} for s in muscriptor.SIZES},
            "made": [m for m in sets if m.get("kind") == "midi-export"], "job": run, "quantize": list(midi_export.QUANT),
            "behind": training_now(), "threads": muscriptor.threads(), "cards": _cards()}   # HERESY 2914: behind a training it takes longer


def _cards():
    """the CUDA cards the stems could split on (0: MuScriptor on the mix, on the processor, is what is left)"""
    try:
        cards = training.gpus()                         # HERESY 2930: {"error"} where nvidia-smi does not answer: len() said «one card»
        return len(cards) if isinstance(cards, list) else None
    except Exception:
        return None


def _export_stems(d):
    """The take's newest stems set that MuScriptor's groups can read (orchestra.STEMS), or None"""
    for man in sorted(d.glob("derived/stems-*/manifest.json"), key=lambda m: m.stat().st_mtime, reverse=True):
        try:
            m = json.loads(Path(man).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        files = [f for f in m.get("files") or [] if f.get("name") in orchestra.STEMS and f.get("name") in EXPORT_STEMS]
        if m.get("mode") != "vocals" and len(files) >= 3:
            return {"id": m.get("id"), "mode": m.get("mode"), "files": files}
    return None


def midi_export_async(name, way="mix", size="", quant="off", again=False, title="", hw=""):
    d = take_dir(name)
    if way not in ("mix", "stems"):
        raise ValueError("way is mix or stems")
    if (quant or "off") not in midi_export.QUANT:
        raise ValueError("quantize is off, 1/8 or 1/16")
    if not muscriptor.binary(KIT).is_file():
        raise FileNotFoundError(muscriptor.not_built())   # HERESY 2992: on Windows the package's engine\cpu, not build.sh
    size = muscriptor.pick(KIT, size)
    if not size:
        raise FileNotFoundError("no MuScriptor model here: Engine → Models → Sound to MIDI fetches one")
    if not again:
        made = midi_export.kept(d, way, size, quant)
        if made:
            return made
    key = f"midiexport:{name}"
    with jobs_lock:
        job = standing(key, again, lambda j: j.get("way") != way or j.get("size") != size)
        if job:
            return dict(job, name=name)
        if lost := only_looked():
            return dict(lost, name=name)
        did = _free_did(name, "midi-export-")
        job = {"status": "queued", "started": time.time(), "kind": "midi", "way": way, "size": size, "quantize": quant, "id": did,
               "stage": "waits its turn", "progress": 0.0, "step": 0, "steps": 1, "hw": hw if hw in ("cpu", "wait") else ""}
        jobs[key] = job

    def follow(ask, share0, share1):
        """a pass asked of midi_async or stems_async again and again until it answers with its set; its progress into the export's"""
        first = True
        while True:
            jobtable.still()                           # HERESY 3573: job_stop ended its passes with it
            with asked_by("press" if first else "look"):   # a pass stopped by itself, from the strip, is not begun again by the next ask
                r = ask(first)
            first = False
            if r.get("status") == "failed":
                if r.get("busy"):                      # HERESY 3020: the cards busy: the export ends with the stems' offer, the page asks
                    job["busy"] = dict(r["busy"], kind="midiexport")
                raise RuntimeError(r.get("error") or "the pass failed")
            if not r.get("status"):
                if not r.get("files"):                 # HERESY 3019: an answer with no status and no files is no set, not a «done»
                    raise RuntimeError("the pass answered with nothing: " + (str(r.get("error") or "") or "no files"))
                job.pop("waiting", None)
                return r
            if r.get("waiting"):                       # HERESY 3020: the stems wait for a card: said in the export's stage
                job["waiting"] = r["waiting"]
            else:                                      # HERESY 3020 (the review): a card came, or this pass never waits: no longer said
                job.pop("waiting", None)
            job["progress"] = round(share0 + (share1 - share0) * float(r.get("progress") or 0), 4)
            job["label"] = job.get("stage")                   # the strip says the stage (act_now)
            if r.get("notes"):
                job["notes"] = r["notes"]
            time.sleep(1.0)

    def work():
        try:
            job["status"] = "running"
            grid = {}
            try:
                job["stage"] = "the take's beats"
                grid = take_grid(name)
            except Exception as e:                      # said in the file's conductor and the manifest: no beats heard is 120 bpm from 0
                grid = {"said": f"no beats heard ({e}): 120 bpm from 0"}
            clock = midi_export.Clock(grid.get("beats"), int(grid.get("den") or 4), grid.get("bpm"))
            parts, per, sources = {}, {}, []
            if way == "mix":
                job.update(stage="MuScriptor on the mix", steps=1, step=1)
                m = follow(lambda first: midi_async(name, size, "", "", fresh=bool(again) and first), 0.0, 1.0)
                notes = json.loads(Path(d / m["files"][1]["path"]).read_text(encoding="utf-8")).get("notes") or []
                parts.update(midi_export.parts_of(notes))
                sources.append(m["id"])
            else:
                stems = _export_stems(d)
                if not stems:
                    job["stage"] = "the stems (a card)"
                    s = follow(lambda first: stems_async(name, "six", hw=job.get("hw") or ""), 0.0, 0.15)
                    stems = _export_stems(d) or {"id": s.get("id"), "files": [f for f in s.get("files") or [] if f.get("name") in orchestra.STEMS]}
                files = [f for f in stems["files"] if f.get("name") in orchestra.STEMS]
                job["steps"] = len(files)
                for i, f in enumerate(files):
                    stem = f["name"]
                    job.update(stage=f"MuScriptor on {stem}", step=i + 1)
                    only = ",".join(orchestra.STEMS[stem])
                    lo, hi = 0.15 + 0.85 * i / len(files), 0.15 + 0.85 * (i + 1) / len(files)
                    m = follow(lambda first: midi_async(name, size, f["path"], only, fresh=bool(again) and first), lo, hi)
                    notes = json.loads(Path(d / m["files"][1]["path"]).read_text(encoding="utf-8")).get("notes") or []
                    job["stage"] = f"the velocities of {stem}"
                    jobtable.still()
                    vel = orchestra.velocities(notes, d / f["path"]) if notes else []
                    mine = midi_export.parts_of(notes, vel, stem=f.get("title") or stem)
                    parts.update(mine)
                    per[stem] = mine
                    sources.append(m["id"])
            jobtable.still()
            job["stage"] = "the file"
            tmp, target = d / "derived" / (did + ".part"), d / "derived" / did
            shutil.rmtree(tmp, ignore_errors=True)
            tmp.mkdir(parents=True)
            head = title or name
            (tmp / "export.mid").write_bytes(midi_export.write(parts, clock, quant, grid.get("num") or 4, grid.get("den") or 4, head))
            files = [{"file": "export.mid", "path": f"derived/{did}/export.mid", "kind": "midi", "title": "MIDI"}]
            silent = []
            if per:                                     # HERESY 3268: a stem with no notes said in the zip (no-notes.txt) and the manifest
                z, silent = midi_export.stem_files(per, clock, quant, grid.get("num") or 4, grid.get("den") or 4, head)
                (tmp / "stems-midi.zip").write_bytes(midi_export.zip_of(z))
                files.append({"file": "stems-midi.zip", "path": f"derived/{did}/stems-midi.zip", "kind": "zip", "title": "each stem's MIDI"})
            manifest = {"id": did, "kind": "midi-export", "parent": name, "way": way, "size": size, "quantize": quant, "source": "the take",
                        "sources": sources, "tempo": {"bpm": grid.get("bpm"), "beats": len(grid.get("beats") or []), "num": grid.get("num"),
                                                      "den": grid.get("den"), "said": grid.get("said", "")},
                        "parts": sorted(p["name"] for p in parts.values()), "notes": sum(len(p["notes"]) for p in parts.values()),
                        "instruments": [{"label": p["name"], "notes": len(p["notes"])} for p in parts.values()], "no_notes": silent,
                        "took": round(time.time() - job["started"], 1), "files": files, "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573: a Stop up to here leaves nothing of it
            winx.replace_dir(tmp, target)   # HERESY 3462: the old aside first, deleted last (Windows held files)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            _sweep(job)
            job.update(status="cancelled" if job.get("cancel") else "failed", error="stopped" if job.get("cancel") else str(e), stage="", ended=time.time())
    _spawn(work, job, d / "derived" / (did + ".part"))   # owned as its starter
    return dict(job, name=name)


def midi_export_cancel(name):
    try:
        job_stop(f"midiexport:{name}")                 # HERESY 3573: the one Stop: its passes' programs ended too (a split went on by itself to its end)
    except FileNotFoundError:
        return {"cancelled": False}
    return {"cancelled": True}


def animatic_async(name, labels):
    """HERESY 1837: the Videographer's animatic of a take as a job (videographer.animatic): drawn again on each ask, one at a time a take."""
    d = take_dir(name)
    audio = source_of(name, "")[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    cover = d / "artwork.jpg"
    key = f"video:{name}:animatic"
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=name)
        job = {"status": "running", "started": time.time(), "kind": "video", "progress": 0.0}
        jobs[key] = job

    def work():
        try:
            videographer.animatic(KIT, name, audio, cover if cover.is_file() else None, labels if isinstance(labels, dict) else {}, job)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def clip_async(name, labels=None, lyrics=False, between="cut", shape="16:9", titles=False, look="none", look_strength=1.0, grain=0.0, vignette=0.0,
               halation=0.0, jitter=0.0, every=False, reframe="hand", draft=False, title_style="centre", words=False, match=None, primary=None,
               upscale="lanczos"):
    """HERESY 1838: the Videographer's clip of a take as a job (videographer.clip): cut again on each ask, one at a time a take."""
    d = take_dir(name)
    audio = source_of(name, "")[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    cover = d / "artwork.jpg"
    key = f"video:{name}:clip" + ("" if shape == "16:9" else f":{shape}") + (":draft" if draft else "")   # HERESY 1917: a job a shape; 2245: a draft
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=name)
        job = {"status": "running", "started": time.time(), "kind": "video", "progress": 0.0}
        jobs[key] = job

    def work():
        try:
            voice = clip_voice(name)                           # HERESY 2963: the Narrator's voice, when the plan names one
            rows = None
            if lyrics:                                         # HERESY 1916: the sung lines in their own time, as the plan was cut from them
                try:
                    rows = timing_async(name, cached_only=True).get("rows")
                except (ValueError, FileNotFoundError, OSError):
                    rows = None
            videographer.clip(KIT, name, audio, cover if cover.is_file() else None, job, labels if isinstance(labels, dict) else {}, rows=rows,
                              lyrics=bool(lyrics), between=between, shape=shape, titles=bool(titles),   # HERESY 1948
                              look=look, look_strength=look_strength, grain=grain, vignette=vignette,   # HERESY 2010; 2017
                              halation=halation, jitter=jitter, every=bool(every), reframe=reframe, draft=bool(draft), title_style=title_style,   # 2242–2246
                              words=bool(words), match=match, primary=primary, upscale=upscale, voice=voice)   # HERESY 2248–2250; 2356; 2963
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:                              # HERESY 3513: stopped by hand (videographer.Stopped): the clip before it stands
            job_failed(job, e)
    _spawn(work, job)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def film_stop(name, data):
    """HERESY 3513: Stop for the film being cut: {reel: true} the reel, {shape, draft} the clip of that shape. It ends at the shot in hand and leaves
    nothing half made; the film that stood there stands."""
    key = f"video:{name}:reel"
    if not data.get("reel"):
        shape = str(data.get("shape") or "16:9")
        key = f"video:{name}:clip" + ("" if shape == "16:9" else f":{shape}") + (":draft" if data.get("draft") else "")
    try:
        job_stop(key)                                 # HERESY 3573: the one Stop: ffmpeg ends now, not at the shot in hand
    except FileNotFoundError:
        return {"stopping": False}
    return {"stopping": True}


def film_state(key, info):
    """HERESY 3513: a film's job as its poller reads it, (status code, body): running 202; failed 500, said for ten seconds (a second page open on the
    take, looking a moment later, is not told «ready» of the film before it); stopped by hand, its film as it stands with `stopped`; none, info()."""
    with jobs_lock:
        job = jobs.get(key)
        over = bool(job) and job.get("status") in ("failed", "cancelled")
        if over and time.time() - job.setdefault("told", time.time()) > 10:
            jobs.pop(key, None)
            job, over = None, False
    if over and job["status"] == "failed":
        return 500, dict(job)
    if job and not over:
        return 202, dict(job)
    return 200, dict(info(), **({"stopped": True} if over else {}))


# ---- HERESY 3513: a reel of the chorus: which part of the song (video_reel.py) and the film of it (videographer.clip, span)
REEL_HEARD, REEL_EAR = {}, []                        # {take: (its files' times, the parts, the bars, why no bars)}; the last sound heard: (its time, Ear)


def reel_song(name):
    """(the timing's rows, the lyrics, the take's sound, its length, what they are of) for a take whose plan is made; a ValueError says what is missing."""
    d = take_dir(name)
    plan = videographer.get(KIT, name)
    if not plan.get("exists"):
        raise ValueError("no plan for this take yet: Make the plan first")
    audio = source_of(name, "")[0]
    if not audio:
        raise FileNotFoundError(f"no audio in {name}")
    try:
        rows = timing_async(name, cached_only=True).get("rows") or []
    except (NotYet, ValueError):
        rows = []
    if not rows:
        raise ValueError("this take's lines have no times yet: cut the plan again first")
    lyrics = json.loads(Path(d / "request.json").read_text(encoding="utf-8")).get("lyrics", "")
    st = os.stat(str(audio))
    return rows, lyrics, audio, float(plan.get("seconds") or plan["shots"][-1]["t1"]), [st.st_mtime_ns, st.st_size, hash(json.dumps(rows, sort_keys=True)), hash(lyrics)]


def reel_hear(name, last=False):
    """last (HERESY 3573): the whole work of its job, so keeping it is that job's end. The song's parts for a reel, heard once and kept while its sound, its timing and its words are the same: {parts, why, bars_error}, the bars, the ear."""
    rows, lyrics, audio, seconds, of = reel_song(name)
    ear = next((e for k, e in REEL_EAR if k == of[:2]), None)
    if ear is None:
        ear = video_reel.listen(audio)
        REEL_EAR[:] = [(of[:2], ear)]
    kept = REEL_HEARD.get(name)
    if kept and kept[0] == of:
        return kept[1], kept[2], ear
    bars, why = [], ""
    try:
        bars = [float(b) for b in take_grid(name).get("bars") or []]
    except Exception as e:                               # the breath decides then, and it is said
        why = str(e) or e.__class__.__name__
    out = dict(video_reel.pick(rows, lyrics, seconds, bars, ear), bars_error=why[:300], bars=len(bars))
    (jobtable.lands if last else jobtable.still)()
    REEL_HEARD[name] = (of, out, bars)
    return out, bars, ear


REEL_WHY = {"guessed": "the words' times are guesses: put the playhead where the reel should start",
            "none": "no part of 15 to 30 seconds fits this song's lines: put the playhead where the reel should start"}


def reel_parts(name, start=None):
    """GET /video/reel?parts=1: the parts, 202 while the song is heard for the first time. HERESY 3514: &from=S, the part from there as well (`at`)."""
    rows, words, _, seconds, of = reel_song(name)
    kept = REEL_HEARD.get(name)
    if kept and kept[0] == of:
        ear = next((e for k, e in REEL_EAR if k == of[:2]), None)
        return 200, dict(kept[1], **({"at": video_reel.at(rows, words, seconds, kept[2], ear, max(0.0, min(float(start), seconds)))} if start is not None else {}))
    key = f"video:{name}:reelparts"
    with jobs_lock:
        job = standing(key) or only_looked()             # HERESY 3573: how it ended is told, never begun again by the next look
        if job:
            return 202 if job["status"] == "running" else 500, dict(job)
        job = jobs[key] = {"status": "running", "started": time.time(), "kind": "video", "stage": "hear"}

    def work():
        try:
            reel_hear(name, True)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)
    return 202, dict(job)


def reel_ask(name, data, check=False):
    """POST /video/reel {name, pick?: {t0, t1, how, section, n}, from?: s, again?, shape?, lyrics?} with the room's look, passes and upscale: the reel's job.
    No part named: the one the reel in place shows, else the song's best. HERESY 3514: check, only checked, when «Film it for me» gives its order."""
    old = videographer.get(KIT, name).get("reel") or {}
    shape = videographer.reel_shape(data.get("shape") or old.get("shape"))
    lyrics = bool(data["lyrics"]) if isinstance(data.get("lyrics"), bool) else bool(old.get("lyrics", True))
    between, up = str(data.get("between") or "cut"), str(data.get("upscale") or "lanczos")
    if between not in videographer.BETWEEN or up not in videographer.UPSCALE:
        raise ValueError("the reel's passes and upscale: as the clip's")
    look = data.get("look") if isinstance(data.get("look"), dict) else {}
    lid = str(look.get("id") or "none")
    if lid != "none":
        luts.cube(KIT, lid)
    film = {k: max(0.0, min(1.0, float(look.get(k) or 0))) for k in ("grain", "vignette", "halation", "jitter")}
    pr = look.get("primary") if isinstance(look.get("primary"), dict) else {}
    pr = {k: max(-1.0, min(1.0, float(pr.get(k) or 0))) for k in ("lift", "gamma", "gain", "contrast", "saturation")}
    rows, words, audio, seconds, _ = reel_song(name)
    part, start = None, data.get("from")
    if isinstance(data.get("pick"), dict) or (old.get("t1") and start is None and not data.get("again")):
        q = data["pick"] if isinstance(data.get("pick"), dict) else old
        part = {"t0": float(q.get("t0") or 0), "t1": float(q.get("t1") or 0), "how": str(q.get("how") or "hand")[:12], "section": str(q.get("section") or "")[:60],
                "n": int(q.get("n") or 0)}
        if not 0 <= part["t0"] < part["t1"] <= seconds + 0.1 or not min(video_reel.LEAST, seconds) - 0.1 <= part["t1"] - part["t0"] <= video_reel.MOST + 0.1:
            raise ValueError("the reel's part: 15 to 30 seconds inside the song")
    elif start is not None:
        start = max(0.0, min(float(start), seconds))
    if check:
        return None
    d = take_dir(name)
    cover = d / "artwork.jpg"
    key = f"video:{name}:reel"
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=name)
        job = {"status": "running", "started": time.time(), "kind": "video", "progress": 0.0, "stage": "hear", "label": "reel"}
        jobs[key] = job

    def work():
        try:
            it = part
            if it is None:
                heard, bars, ear = reel_hear(name)
                if start is not None:
                    it = video_reel.at(rows, words, seconds, bars, ear, start)
                elif heard["parts"]:
                    it = heard["parts"][0]
                else:
                    job["why"] = heard["why"]
                    raise ValueError(REEL_WHY.get(heard["why"], "no part of this song could be chosen"))
            jobtable.still()
            job["reel"] = {k: it.get(k) for k in ("t0", "t1", "how", "section", "n")}
            r = videographer.clip(KIT, name, audio, cover if cover.is_file() else None, job, rows=rows, lyrics=lyrics, words=True, titles=True, between=between,
                                  every=bool(data.get("every")), shape=shape, look=lid, look_strength=float(look.get("strength", 1) or 0), reframe="subject",
                                  primary=pr if any(pr.values()) else None, upscale=up, span=it, **film)
            videographer.reel_kept(KIT, name, r["reel"])
            act_say(f"{ACT_SAY['video']} · {name} · a reel of {r['seconds']:.0f} s ({r['reel']['shape']})")
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)
    return dict(job, name=name)


def clip_ask(name, data, check=False):
    """HERESY 1838's /video/clip, its settings read and checked as the room sends them (a ValueError says which is wrong), then the clip's job;
    HERESY 2982: the night queue's too (check: only checked, when the order is given)."""
    between = str(data.get("between") or "cut")
    if between not in videographer.BETWEEN:
        raise ValueError("between the shots: a cut, through black, a flash, a dissolve, through white, a push or a zoom")
    shape = str(data.get("shape") or "16:9")      # HERESY 1917
    if shape not in videographer.SHAPES:
        raise ValueError("the clip's shape: 16:9, 9:16, 1:1, 4k or tg")
    reframe = str(data.get("reframe") or "hand")   # HERESY 2244
    style = str(data.get("title_style") or "centre")   # HERESY 2246
    if reframe not in videographer.REFRAME or style not in videographer.TITLE_STYLES:
        raise ValueError("the crop: hand, centre or subject; the titles: centre, lower or corner")
    look = data.get("look") if isinstance(data.get("look"), dict) else {}   # HERESY 2010: {id, strength}
    lid = str(look.get("id") or "none")
    if lid != "none":
        luts.cube(KIT, lid)                     # a look not there is said now, not after minutes of cutting
    film = [max(0.0, min(1.0, float(look.get(k) or 0))) for k in ("grain", "vignette", "halation", "jitter")]   # HERESY 2017: the film over it, 0–1; 2242
    pr = look.get("primary") if isinstance(look.get("primary"), dict) else {}   # HERESY 2250: −1…1 each
    pr = {k: max(-1.0, min(1.0, float(pr.get(k) or 0))) for k in ("lift", "gamma", "gain", "contrast", "saturation")}
    up = str(data.get("upscale") or "lanczos")  # HERESY 2356: Lanczos (as H3 drew it) or SeedVR2's where made
    if up not in videographer.UPSCALE:
        raise ValueError("the upscale: lanczos or seedvr2")
    mt = data.get("match")                      # HERESY 2249: the reference shot, or none
    mt = int(mt) if isinstance(mt, (int, float)) and not isinstance(mt, bool) and mt >= 0 else None
    if check:
        return None
    return clip_async(name, data.get("labels") or {}, bool(data.get("lyrics")), between, shape,
                      bool(data.get("titles")), lid, float(look.get("strength", 1) or 0), *film,
                      every=bool(data.get("every")), reframe=reframe, draft=bool(data.get("draft")), title_style=style,   # HERESY 1916, 1948, 2010; 2243–2246
                      words=bool(data.get("words")), match=mt, primary=pr if any(pr.values()) else None, upscale=up)   # HERESY 2248–2250; 2356


def title_look_still(name, look, part, shape):
    """HERESY 3475: the still of a titles' look as this clip would wear it: its first picture (or the cover), its own title, words, section and fonts."""
    p, d = videographer.get(KIT, name), take_dir(name)
    src = d / "artwork.jpg"
    for s in p.get("shots") or []:
        if s.get("frame"):
            try:
                src = videographer.frame_path(KIT, name, s["frame"])
                break
            except (OSError, ValueError):
                continue
    said = [w.strip() for s in p.get("shots") or [] for w in str(s.get("words") or "").split(" / ") if w.strip()]
    title = p.get("clip_title") or p.get("title") or name
    fonts = {k: video_looks.user_face(video_fonts.path(KIT, p["font_" + k]), video_fonts.family(KIT, p["font_" + k])) for k in ("titles", "lyrics") if p.get("font_" + k)}
    return video_looks.still(KIT, look, part, shape, src, title, p.get("author") or "", p.get("verse") or "", p.get("credits") or "",
                             max(said[:8], key=len) if said else title, next((n for _, n in video_looks.sections_of(p.get("shots"))), "verse"), fonts)


def clip_job(name, data):
    """HERESY 2982: the clip job a clip_ask of these settings started, while the lab keeps it (gone once it ended well, as /video/clip reads it)."""
    shape = str(data.get("shape") or "16:9")
    with jobs_lock:
        return jobs.get(f"video:{name}:clip" + ("" if shape == "16:9" else f":{shape}") + (":draft" if data.get("draft") else ""))


def reel_job(name):
    """HERESY 3514: the reel's job while the lab keeps it."""
    with jobs_lock:
        return jobs.get(f"video:{name}:reel")


def film_cards():
    """HERESY 3543: the names of the cards given to the lab's jobs, for the time «Film it for me» promises; none where they cannot be read."""
    got = training.gpus()
    if not isinstance(got, list):
        return []
    mine = gpu_roles.load(KIT, got).get("jobs") or []
    return [c["name"] for c in got if c["index"] in mine]


vg_film.CARDS = film_cards
FILM_OPS = {"clip_job": clip_job, "reel_job": reel_job, "check_clip": lambda c: clip_ask("", c, check=True)}


def video_can(name=""):
    """HERESY 3516, 3517: what is open in the room: a hero from two photographs (and which of them lie there now); lips to the voice. Closed until each has
    been through a card."""
    return {"photos": hero_photos.OPEN, "here": hero_photos.here(KIT, name), "lips": h3_shots.LIPS_OPEN}


def lips_shoot(name, data, cards=()):
    """HERESY 3517: POST /video/shoot {name, i | shots, prompts, lips: true, tries}: a shot filmed to its own voice."""
    t = timing_async(name, cached_only=True)
    out = []
    for i in data.get("shots") or [data.get("i")]:
        out += h3_shots.shoot_lips(KIT, name, int(i), (data.get("prompts") or {}).get(str(i)) or data.get("prompt") or "", t.get("rows") or [], t.get("language"),
                                   h3_shots.vocal(take_dir(name)), cards, int(data.get("tries") or h3_shots.LIPS_TRIES))
    return {"queued": out}


def film_view(name, window=False):
    """HERESY 3514: GET /video/film: where it stands; window: what its window asks before anything starts (the times of each way, whether the take has words,
    whether MiniMax H3 and the painters are here)."""
    out = vg_film.status(KIT, name, FILM_OPS)
    if window:
        d = take_dir(name)
        try:
            words = json.loads(Path(d / "request.json").read_text(encoding="utf-8")).get("lyrics", "")
            seconds = float(json.loads(Path(d / "meta.json").read_text(encoding="utf-8")).get("seconds") or 0)
        except (OSError, ValueError):
            words, seconds = "", 0
        out.update(lyrics=bool(videographer.sections_of(words)), estimate=vg_film.estimate(KIT, name, seconds), per=vg_film.per(KIT), h3=h3_shots.ready(KIT),
                   can=video_can(name), painters={"words": vg_film.painters_missing(False), "hero": vg_film.painters_missing(True)})
    return out


def film_ask(name, data):
    """HERESY 3514: POST /video/film {name, answers[, frames, shoot, clip | reel]}: the answers kept, or the order given."""
    out = vg_film.start(KIT, name, data, dict(FILM_OPS, check_reel=lambda r: reel_ask(name, r, check=True)))
    if data.get("frames"):
        act_say(f"{ACT_SAY['video']} \u00b7 {name} \u00b7 «Film it for me»: the pictures" + (", MiniMax H3" if out["film"]["motion"] == "draft" else "") + f", the {'reel' if out['film']['scope'] == 'reel' else 'clip'}")
    return out


def clip_voice(name):
    """HERESY 2963: the voice the clip's plan names, ready for the cut: {take, file, at, seconds, duck, lines}; None when it names none. A take gone
    or no longer the Narrator's refuses the cut aloud (never a clip quietly without the voice it was given)."""
    v = videographer.get(KIT, name).get("voice")
    if not isinstance(v, dict) or not v.get("take"):
        return None
    if reader is None:
        raise ValueError("the clip's voice is a take of the Narrator, and the Narrator is not in this Studio")
    take, rid = reader._reader_take(v["take"])
    f = source_of(take, "")[0]
    if not f:
        raise FileNotFoundError(f"the voice {take} has no audio")
    pieces = reader._run_of(rid)[1].get("pieces") or []
    secs = max([float(p["at"][1]) for p in pieces if isinstance(p.get("at"), list) and len(p["at"]) == 2] or [0.0]) or seconds_of(f) or 0
    if not secs:
        raise ValueError(f"the voice {take}: its length cannot be read")
    return {"take": take, "file": str(f), "at": float(v.get("at") or 0), "duck": float(v.get("duck", videographer.VOICE_DUCK)), "seconds": secs,
            "lines": videographer.voice_lines(pieces, float(v.get("at") or 0))}


def clip_view_async(name, shape="16:9"):
    """HERESY 2395: a finished clip's light copy as a job (videographer.make_view, forced: asked for, it is made), one at a time a clip."""
    f = videographer.clip_path(KIT, name, shape)
    if not f.is_file():
        raise FileNotFoundError("no clip for this take yet")
    key = f"video:{name}:view:{shape}"
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=name)
        job = {"status": "running", "started": time.time(), "kind": "video", "progress": 0.0}
        jobs[key] = job

    def work():
        try:
            videographer.make_view(f, force=True)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)
    return dict(job, name=name)


def sung_end(name, run=False, auto=False):
    """HERESY 1842 (RC3's report of 08.10.2026: «проверка, допет ли текст… значок «конец не спет» и Regenerate from… с готовой секундой»): whether
    the take's lyrics are sung to their end, by its timing (Whisper on its lyrics, line by line): the lines after the last one heard were not heard.
    {timed, done, count, unsung, suggest (where the last heard line ends), last, heard, why}; only what is timed already unless run.
    HERESY 2056: auto (the tail guards on a new take), a timing not kept yet is begun only while a card of the lab's jobs has room for Whisper now
    (asked, not claimed; the idle engine's models stay): else {timed: False, skipped: why}, nothing run, and never on the processor."""
    try:
        r = timing_async(name, cached_only=not run or auto)
    except FileNotFoundError:
        if not (run and auto):
            return {"name": name, "timed": False}
        try:
            free_gpu(None, why="Whisper", claim=False, unload=False)
        except RuntimeError as e:
            return {"name": name, "timed": False, "skipped": f"no card has room for Whisper now ({e}); its button runs it"}
        r = timing_async(name, auto=True)
    if "rows" not in r:
        if r.get("status") == "failed":
            raise RuntimeError(r["error"] if r.get("error") in (STOPPED, OFF_QUEUE) else "the timing failed: " + str(r.get("error") or ""))   # 3573: a hand's Stop is no failure
        return {"name": name, "timed": False, "running": True}
    return sung_of(name, r)


def sung_of(name, r):
    """HERESY 1842 · 1846: a timing's word on the end: the lines after the last one heard were not heard."""
    rows, share = r["rows"], float(r.get("heard") or 0)
    heard = [i for i, x in enumerate(rows) if not x.get("guessed")]
    out = {"name": name, "timed": True, "lines": len(rows), "heard": round(share, 3)}
    if not heard or share < 0.4:                         # too little heard: Whisper did not catch this voice, the end says nothing
        return dict(out, done=None, why="the timing heard too little of this take to say")
    gone = timing.lost(rows)                             # HERESY 3487: the lines neither pass heard, wherever they stand
    out.update(lost=len(gone), lost_lines=gone[:4], again=len(gone) >= timing.LOST_LINES and share < timing.LOST_SHARE)
    last, tail = heard[-1], rows[heard[-1] + 1:]
    end = round(float(rows[last]["end"] or 0), 1)
    if not tail:
        return dict(out, done=True, last=end)
    return dict(out, done=False, count=len(tail), unsung=[x["text"] for x in tail[:4]], suggest=end,
                why=f"{len(tail)} lines at the end were not heard after {end} s")


def tail_of(name):
    """HERESY 2056: the tail guard's word on a take (tailguard.tail, HERESY 1836), kept as cache/<name>.tail.json until the take's sound is newer."""
    audio = source_of(name, "")[0]
    if not audio:
        raise FileNotFoundError("no audio in this take")
    f = CACHE / f"{name}.tail.json"
    if f.is_file() and f.stat().st_mtime >= audio.stat().st_mtime:
        try:
            return json.loads(Path(f).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass                                        # a word that cannot be read is asked again
    r = tailguard.tail(audio)
    CACHE.mkdir(exist_ok=True)
    part = Path(str(f) + ".part")
    part.write_text(json.dumps(r), encoding="utf-8")
    os.replace(part, f)
    return r


def tail_marks():
    """HERESY 2056: each take whose tail guard has spoken and heard the sound come back after a silence near its end, from the kept words only (nothing
    is run; a word older than its take's sound is left out). {marks: {name: {suggest, gap, back}}}"""
    out = {}
    for f in CACHE.glob("*.tail.json"):
        name = f.name[:-len(".tail.json")]
        try:
            audio = source_of(name, "")[0]
            if not audio or f.stat().st_mtime < audio.stat().st_mtime:
                continue
            r = json.loads(Path(f).read_text(encoding="utf-8"))
            if r.get("suggest") is not None and r.get("gap"):
                out[name] = {"suggest": r["suggest"], "gap": r["gap"], "back": r.get("back")}
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return {"marks": out}


def sung_marks():
    """HERESY 1846 (RC3's report: «значок «конец не спет»»): each take timed already, sung to its end or not, from the timings the lab keeps;
    nothing is run, and a timing older than its take's sound or request is left out. {marks: {name: true | false | null}}"""
    out = {}
    for f in CACHE.glob("*.timing.json"):
        name = f.name[:-len(".timing.json")]
        try:
            d = take_dir(name)
            audio = source_of(name, "")[0]
            if not audio or f.stat().st_mtime < max(audio.stat().st_mtime, (d / "request.json").stat().st_mtime):
                continue
            r = json.loads(Path(f).read_text(encoding="utf-8"))
            if r.get("rows"):
                out[name] = sung_of(name, r).get("done")
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return {"marks": out}


_OPUS_LOCKS = {}


def listen_opus(name, kbps=128):
    """HERESY 1851 (Viktor 29.10.2026: «поток плеера на страницу вместо listen.flac — это да и амен… OPUS 128 или FLAC. Как раз для мобильного и
    VPN»): the take's listen.opus beside it (libopus 128 kbit/s VBR, its title in the tags), made the first time it is asked and again when the
    take's sound is newer; one encode at a time a take. Only for the player: downloads stay WAV and FLAC.
    HERESY 3289 (Viktor 06.12.2026: «OPUS 128 маловато… OPUS 192 ближе к CD качеству супротив жирному FLAC, который у меня на мобильном инете
    медленнее черепахи»): kbps 192 makes listen192.opus beside it the same way."""
    if kbps not in (128, 192):
        raise ValueError("Opus at 128 or 192 kbit/s")
    d = take_dir(name)
    src = source_of(name, "")[0]
    if not src:
        raise FileNotFoundError(f"no audio in {name}")
    out = d / ("listen.opus" if kbps == 128 else f"listen{kbps}.opus")
    with jobs_lock:
        lock = _OPUS_LOCKS.setdefault((name, kbps), threading.Lock())
    with lock:
        if out.is_file() and out.stat().st_mtime >= src.stat().st_mtime:
            return out
        try:
            title = json.loads(Path(d / "meta.json").read_text(encoding="utf-8")).get("title") or name
        except (OSError, ValueError):
            title = name
        part = d / (out.name + ".part")
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:a:0", "-c:a", "libopus", "-b:a", f"{kbps}k", "-vbr", "on",
                            "-application", "audio", "-metadata", f"title={title}", "-f", "ogg", str(part)], capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not part.is_file():
            part.unlink(missing_ok=True)
            raise RuntimeError("ffmpeg: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        part.replace(out)
        return out


def orchestra_async(name, source, mode="instead", shift="12", instrument="", size=""):
    """HERESY 1884: orchestra.make_version as a job, one a take's stem, mode, octave and instrument; the one made is returned as it is."""
    d = take_dir(name)
    why = orchestra.renderers_missing(KIT)             # HERESY 2989: on Windows FluidSynth from the package; an SFZ is refused at its render
    if why:
        raise FileNotFoundError(why)
    if mode not in orchestra.MODES:
        raise ValueError("the mode is instead, over or octave")
    if not source.startswith("derived/") or not source.endswith((".flac", ".wav")):
        raise ValueError("source is a stem: derived/stems-…/NAME.flac")
    inst = json.loads(instrument) if instrument else None
    shift = int(shift or 12) if mode == "octave" else 0
    for man in sorted(d.glob("derived/orchestra-*/manifest.json"), reverse=True):
        try:
            made = json.loads(Path(man).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if made.get("source") == source and made.get("mode") == mode and made.get("instrument") == inst and int(made.get("shift", 0)) == shift:
            return made
    key = f"orchestra:{name}:{source}:{mode}:{shift}:{json.dumps(inst, sort_keys=True)}"
    with jobs_lock:
        job = standing(key)                              # HERESY 3573: by a press, a look or the Studio itself
        if job:
            return dict(job, name=name)
        if lost := only_looked():
            return dict(lost, name=name)
        oid = _free_did(name, "orchestra-")                    # the branch's id beforehand: the console's insert watches /derived for it
        job = {"status": "queued", "started": time.time(), "kind": "orchestra", "id": oid, "source": source, "mode": mode, "progress": 0.0}
        jobs[key] = job

    def work():
        try:
            orchestra.make_version(KIT, d, source, inst, mode, shift, size, job, oid)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def midi_lanes_async(name, filename, body):
    """HERESY 3118 (a tester's question, 29.11.2026): a MIDI file of one's own as the take's lanes (midi_lanes.into_take) as a job; the same file
    laid again on the same take answers with the branch it made."""
    import hashlib
    import midi_lanes
    d = take_dir(name)
    why = orchestra.renderers_missing(KIT)
    if why:
        raise FileNotFoundError(why)
    parts = midi_lanes.parse(body)                       # refused aloud before a job is made
    sha = hashlib.sha1(bytes(body)).hexdigest()
    for man in sorted(d.glob("derived/midilanes-*/manifest.json"), reverse=True):
        try:
            if hashlib.sha1((man.parent / "song.mid").read_bytes()).hexdigest() == sha:
                return json.loads(Path(man).read_text(encoding="utf-8"))
        except OSError:
            continue
    frames, grow = 0, None
    if daw_project.of(d):                                # HERESY 3123: a project grows to hold the whole file (and its last notes' tail), never cut
        need = max(n[1] for p in parts for n in p["notes"]) + midi_lanes.TAIL
        _p, _src, _rate, old, frames, _bars = daw_project.grows_to(d, need)
        if frames > old:
            if derived_busy(name):
                raise ValueError(GROW_BUSY)              # said now, not after the file is rendered
            grow = lambda: project_grow_last(name, need)   # noqa: E731   HERESY 3573: as the file lands, not before it is begun
    key = f"midilanes:{name}:{sha[:12]}"
    with jobs_lock:
        job = standing(key)                              # HERESY 3573: by a press, a look or the Studio itself
        if job:
            return dict(job, name=name)
        if lost := only_looked():
            return dict(lost, name=name)
        oid = _free_did(name, "midilanes-")                    # HERESY 3573: pressed again in the second of a Stop, the stopped one swept the new one's lanes away
        job = {"status": "queued", "started": time.time(), "kind": "midilanes", "id": oid, "progress": 0.0}
        jobs[key] = job

    def work():
        try:
            midi_lanes.into_take(KIT, d, body, filename, job, oid, frames, grow)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)
    return dict(job, name=name)


def project_grow_last(name, seconds, wait_s=600):
    """HERESY 3573: the project grown as the last thing a job of its own does (midi_lanes.into_take): whatever else runs on it is let end first, as project_grow
    asks; a Stop up to then leaves the project as long as it was."""
    t0, mine = time.time(), getattr(_TL, "jobs", ())
    while True:
        jobtable.still()
        with jobs_lock:
            if not any(k.split(":")[1:2] == [name] and v.get("status") in ("queued", "running") and not any(v is j for j in mine) for k, v in jobs.items()):
                break
        if time.time() - t0 > wait_s:
            raise ValueError(GROW_BUSY)
        time.sleep(0.5)
    jobtable.lands()
    return project_longer(name, seconds)


GROW_BUSY = "the project grows only while nothing runs on it: let its job end, then lay the file again"


def project_grow(name, seconds):
    """HERESY 3123: a DAW project grown to hold a file longer than it (daw_project.grow), only while nothing runs on it (a job's file of the old
    length would land after it); the DAW's readings of its sets and their waves forgotten, so the next one sees the new length."""
    if derived_busy(name):
        raise ValueError(GROW_BUSY)
    return project_longer(name, seconds)


def project_longer(name, seconds):
    r = daw_project.grow(take_dir(name), seconds)
    for cache in (DAW_SEEN, DAW_PEAKS):
        for k in [k for k in list(cache) if k[0] == name]:
            cache.pop(k, None)
    return r


def daw_audio_lane(name, filename, body, voice=None):
    """HERESY 3123: a sound file of one's own as a lane of the take (daw_project.audio_lane); a project grows to hold it, any other take cuts it at
    its end and says so."""
    return daw_project.audio_lane(take_dir(name), filename, body, grow=lambda s: project_grow(name, s), voice=voice)


def daw_sets(name):
    """DAW Ф5 · 07: the take's sets of stems (derived/stems-*), the newest first."""
    d = take_dir(name)
    out = []
    for mp in (d / "derived").glob("stems-*/manifest.json") if (d / "derived").is_dir() else []:
        if mp.parent.name.endswith(".part"):
            continue
        try:
            man = json.loads(Path(mp).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if man.get("kind") == "stems":
            out.append((str(man.get("created") or ""), mp.parent.relative_to(d).as_posix()))
    return [rel for _c, rel in sorted(out, reverse=True)]


def daw_lanes(name, rel=""):
    """DAW Ф5 · 07: the lanes a stem may come back to: of the set asked, else of each of the take's sets, the newest first."""
    rels = [rel] if rel else daw_sets(name)
    return {"name": name, "sets": [dict(daw_return.lanes(info), label=info.get("rest_of") or "") for info in (daw_info(name, r)[1] for r in rels)]}


def daw_next(scope=""):
    """The release's safety (03.12.2026, 2.1.0 cut while the DAW's next features are made): what the DAW gained after 2.1.0 on the lab's side
    (a stem back from another DAW, DAW Ф5 · 07) answers only with the page's switch Engine → Defaults → «DAW: next features» on: yue2.daw.next
    "1" in the page's settings of that scope (settings.json for the API and a page without one), read here, never written. A file that does not
    read, or a scope that is not one, is off."""
    try:
        return (settings_get(scope).get("keys") or {}).get("yue2.daw.next") == "1"
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def daw_resing_hear(path, a, b, lyrics):
    """G1-2: what Whisper hears of a re-sung version's voice stem over its stretch (a quarter second either side), in its own turn (whisper_turn)
    on a card or the processor, told the lyrics' language and nothing of their words (hotwords would hear what is hoped): the segments' text."""
    import tempfile
    import soundfile as sf
    need_whisper()
    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    i0, i1 = int(max(0.0, float(a) - 0.25) * sr), min(len(x), int((float(b) + 0.25) * sr))
    CACHE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(CACHE), prefix="resing-hear-") as tmp:
        wav, raw = Path(tmp) / "voice.wav", Path(tmp) / "heard.json"
        sf.write(str(wav), x[i0:i1], sr, subtype="PCM_16")
        with whisper_turn(None) as wt:
            env, _gpu, _why = whisper_env(wt.gpu)
            p = subprocess.run([str(WHISPER_PY), str(HERE / "whisper_job.py"), str(wav), str(raw), timing.language(lyrics or "") or "", str(WHISPER_DIR)],
                               env=env, capture_output=True, text=True, timeout=900, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError("Whisper failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        w = json.loads(Path(raw).read_text(encoding="utf-8"))
    return " ".join(str(s.get("text") or "") for s in w.get("segments") or [])


def daw_version(name, rel, lane, filename, body, origin="file", printed=None, from_export=False, export=None):
    """DAW Ф5 · 07 (Viktor 28.11.2026: «полную плагиновую коннективити между Bitwig/REAPER DAW и нашим DAW»): a stem back from another DAW as a
    version of a lane (daw_return.version); no set named, the newest set that has that lane."""
    if not rel:
        for r in daw_sets(name):
            try:
                daw_return.lane_of(daw_info(name, r)[1], lane)
            except ValueError:
                continue
            rel = r
            break
        if not rel:
            raise ValueError(f"no set of stems of this take has a lane «{lane}»")
    d, info = daw_info(name, rel)
    return daw_return.version(d, info, lane, filename, body, origin, printed, from_export, export)


def project_file(project, take, realm="creator"):
    """HERESY 3123: a take made from a project's mix filed where the project stands (its workspaces of the Musician's realm that take new takes);
    [] when it stands in none, and the page files it into the workspace in hand. HERESY 3161: a take's mix as a take, where that take stands, in
    its own realm."""
    with collection.LOCK:
        d = collection.load(config_dir())
        homes = sorted(w for w, ns in d["workspaces"].items() if project in ns and collection.realm_ws(d, w) == realm
                       and not collection.frozen_ws(d, w) and not collection.archived_ws(d, w))
    out = []
    for w in homes:
        try:
            collection.collection_post(config_dir(), OUTPUTS, {"op": "ws-add", "workspace": w, "names": [take]})
            out.append(w)
        except (OSError, ValueError) as e:
            print(f"[lab] {take}: not filed into {w}: {e}", file=sys.stderr, flush=True)
    return out


def import_midi_take(filename, title, body, scope=""):
    """HERESY 3118: a MIDI file alone as a take: its parts rendered and summed into the take's sound (import_track, so it is an import as any
    other), the parts its set of stems (derived/stems-midi) and each part's MIDI set; the DAW opens on them."""
    import io
    import soundfile as sf
    import midi_lanes
    why = orchestra.renderers_missing(KIT)
    if why:
        raise FileNotFoundError(why)
    lanes, mix, parts, lowered = midi_lanes.new_take_sound(KIT, body)
    buf = io.BytesIO()
    sf.write(buf, mix, 48000, format="WAV", subtype="FLOAT")
    out = import_track(Path(filename).stem + ".wav", title or Path(filename).stem, buf.getvalue(), scope=scope)
    man = midi_lanes.stems_of(take_dir(out["name"]), body, filename, lanes, parts, lowered)
    out["midi"] = {"parts": [{"lane": p["lane"], "name": p["name"], "family": p["family"], "notes": len(p["notes"])} for p in parts],
                   "set": "derived/" + man["id"], "lowered_db": lowered}
    return out


def stems_bring_make(data, scope=""):
    """HERESY 3576: {id, parts: [{n, name}], title} → a take made of the stems, its sound their sum; or {…, take: NAME} → the set beside that take, each
    stem of its length. Its set derived/stems-own is one as any other: the DAW opens on it, the voice's and the bass's steps see it."""
    import io
    import soundfile as sf
    import stems_bring
    bid, parts, take = data.get("id"), data.get("parts"), str(data.get("take") or "")
    if take:
        d = take_dir(take)
        i = sf.info(str(take_audio.need(d)))             # HERESY 3571: a take sung to MP3 too
        got, rate, rows = stems_bring.lay(CACHE, bid, parts, i.samplerate, i.frames)
        lanes, made = stems_bring.lanes_of(got)
        man, out = stems_bring.write(d, lanes, made, rate, rows), {"name": take}
    else:
        got, rate, rows = stems_bring.lay(CACHE, bid, parts)
        mix, low = stems_bring.mix_of(got)
        title = str(data.get("title") or "").strip() or Path(rows[0]["file"]).stem
        buf = io.BytesIO()
        with sf.SoundFile(buf, "w", samplerate=rate, channels=2, format="WAV", subtype="PCM_24") as f:
            held = stems_bring.held_of(rows)           # HERESY 3216: one stem never for training, and so is their sum: said in its tag, which the import reads
            if held:
                f.comment = no_train.comment(*held)
            f.write(mix * 10 ** (-low / 20))
        out = import_track("stems.wav", title, buf.getvalue(), workspace=str(data.get("workspace") or ""), scope=scope)
        lanes, made = stems_bring.lanes_of(got)
        man = stems_bring.write(take_dir(out["name"]), lanes, made, rate, rows, low)
    stems_bring.drop(CACHE, bid)
    return dict(out, set="derived/" + man["id"], stems=man)


def midi_score_of(name, did):
    """HERESY 1835: a MIDI set's file as the Creator's score (midi_score.py: the key guessed from the notes, the voice for Vocal, an instrument's
    line for Ins, a chordal one left to the instruments)."""
    import midi_score
    if not re.fullmatch(r"midi-[a-z]+-\d{8}-\d{6}", did or ""):
        raise ValueError("no such MIDI set")
    f = take_dir(name) / "derived" / did / "song.mid"
    if not f.is_file():
        raise FileNotFoundError("no such MIDI set")
    try:
        return midi_score.from_midi(f.read_bytes())
    except Exception as e:                               # its reason in words (abc_tools.AbcError and the reader's own)
        raise ValueError(f"this MIDI could not become a score: {e}")


def midi_sets(name):
    """HERESY 1834: the take's MIDI sets, newest first, with the jobs under way for it."""
    d = take_dir(name)
    out = []
    for man in sorted(d.glob("derived/midi-*/manifest.json"), reverse=True):
        try:
            out.append(json.loads(Path(man).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    with jobs_lock:
        going = [dict(v, key=k) for k, v in jobs.items() if k.startswith(f"midi:{name}:")]
    return {"sets": out, "jobs": going}


# HERESY 1022: the Debunker v6 (lab/debunker.py) as a job. CPU and ffmpeg only, so it does not
# wait for the GPU; one at a time of its own. Each run is its own derived folder: remasters with
# different settings stand side by side in the tree, to be compared.
REMASTER_NUMBERS = {"fade": ("the fade", 0, 60, " s"), "trim_start": ("Trim start", 0, None, " s"), "trim_end": ("Trim end", 0, None, " s"),
                    "lufs": ("the loudness", -70, -5, " LUFS"), "tp": ("the true peak", -9, 0, " dB"), "colour_db": ("the layer under the song", -60, -20, " dB")}


def remaster_numbers(cfg, secs=0.0):
    """HERESY 3573 (A-92: Trim start 20 on a take of 12 s went in, and came back as «the Debunker stopped: see its log»): the remaster's numbers held against
    what its steps can do and the take's length, before anything is queued; a ValueError says which one, and what it may be."""
    import math
    v = {}
    for k, (what, lo, hi, unit) in REMASTER_NUMBERS.items():
        if cfg.get(k) in (None, ""):
            continue
        try:
            v[k] = x = float(cfg[k])
        except (TypeError, ValueError):
            raise ValueError(f"{what} is a number, not «{cfg[k]}»")
        if not math.isfinite(x) or x < lo or (hi is not None and x > hi):
            raise ValueError(f"{what} is {x:g}{unit}: it goes from {lo:g}" + (f" to {hi:g}{unit}" if hi is not None else f"{unit} up"))
    a, b = v.get("trim_start", 0.0), v.get("trim_end", 0.0)
    if secs and a >= secs:
        raise ValueError(f"Trim start is at {a:g} s and the take ends at {secs:.1f} s: nothing would be left")
    if b and b <= a:
        raise ValueError(f"Trim end is at {b:g} s, before the start at {a:g} s: nothing would be left (0: to the end)")
    for k, x in (cfg.get("levels") or {}).items():
        if not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) or not -60 <= x <= 24:
            raise ValueError(f"the level of {k} is {x}: it goes from -60 to 24 dB")


def remaster_async(name, settings):
    d = take_dir(name)
    try:
        cfg = json.loads(settings or "{}")
    except ValueError:
        raise ValueError("settings are not JSON")
    remaster_numbers(cfg, take_secs(name))
    src = autoeq.refuse(cfg.get("source") or "", "the remaster")   # HERESY 3476
    if src and not (d / src / "manifest.json").is_file():
        if not (src.startswith("derived/") and source_of(name, src)[0]):   # HERESY 1030: or one file of the tree
            raise ValueError("no such stems: " + src)
    did = _new_did(name, "remaster-")
    key = f"remaster:{name}:{did}"
    job = {"status": "queued", "started": time.time(), "kind": "remaster", "id": did}
    held = one_job(name, "remaster", key, job, cfg)
    if held:
        return held

    def work():
        try:
            with cpu:
                job["status"] = "running"
                tmp = d / "derived" / (did + ".part")
                tmp.mkdir(parents=True, exist_ok=True)
                cfgfile = tmp / "settings.json"
                Path(cfgfile).write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
                p = subprocess.run([str(LAB_PY), str(HERE / "remaster_job.py"), str(d), str(tmp), str(cfgfile)],
                                   capture_output=True, text=True, timeout=3600, encoding="utf-8", errors="replace")
                if p.returncode != 0:
                    raise RuntimeError("remaster failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                r = json.loads(p.stdout.strip().splitlines()[-1])
            secs = seconds_of(next((tmp / f["file"] for f in r["files"] if f["format"] in ("wav", "flac")), None))   # HERESY 1059
            manifest = {"id": did, "kind": "remaster", "parent": name, "source": src or "the take",
                        "models": ["Debunker v6.1"], "settings": cfg, "lufs_in": r["lufs_in"], "lufs_out": r["lufs_out"],
                        "files": [dict(f, path=f"derived/{did}/{f['file']}", seconds=secs) for f in r["files"] if f["format"] in ("wav", "flac")],
                        "took": r["took"], "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573
            tmp.rename(d / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1023: a track from elsewhere becomes a take like the Kit's own, so every tool in Post
# works on it (Viktor: «чтобы в Ките даже СУНО треки препарировать»). The file is converted to
# the Kit's own format, 48 kHz 24-bit WAV; the original is kept beside it.
def seconds_of(path):
    """A file's length by ffprobe; None (said as unknown, not 0:00) when it cannot tell."""
    if not path or not Path(path).is_file():
        return None
    try:
        p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                           capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        return round(float(p.stdout.strip()), 2)
    except (ValueError, OSError, subprocess.SubprocessError):
        return None


def slug(text):
    import re, unicodedata
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40] or "track"


IMPORTED = "\U0001f6a8 IMPORTED"                     # HERESY 1481: where every import lands


def imported_shelf(scope=""):
    """HERESY 2661 (Viktor 17.11.2026: «Обязательно разводим «🚨 IMPORTED»»): the shelf an import lands on: the default scope's 🚨 IMPORTED as
    ever, and a page opened with ?scope=NAME (a test page, a second profile) its own «🚨 IMPORTED · NAME», so a profile's imports stay in it"""
    scope = (scope or "").strip()
    if scope and not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", scope):
        raise ValueError("bad scope")
    return f"{IMPORTED} · {scope}" if scope else IMPORTED


def _import_no_train(original, body, found):
    """HERESY 3216 (the coordinator, 03.12.2026: a Pianoteq render brought in by /import lost its never-for-training tag, so it could enter a
    training set; Modartt's licence §1.2 f): (by, why) when the file brought in says never for training, else None. Its own comment tag first
    (no_train.MARK, as the Studio writes it on a Pianoteq render: «ruach:no-train · Pianoteq (Modartt) · its licence…»), then a take card's no_train
    in its WAV or FLAC (read for the mark alone; the card's import itself stays behind its switch, 3186)."""
    tag = no_train._tag(original)
    if no_train.MARK in tag:
        parts = [x.strip() for x in tag.split(no_train.MARK, 1)[1].split(" · ") if x.strip()]
        return (parts[0] if parts else "the imported file's own tag"), (" · ".join(parts[1:]) or "its comment tag says never for training")
    c = found
    if c is None:
        text, _why = take_card.find(body)
        c = take_card.accept(text)[0] if text is not None else None
    if c and ((c.get("meta") or {}).get("no_train") or (c.get("recipe") or {}).get("no_train")):
        return "another Studio's take card", f"its card from Ruach Studio {c.get('studio') or '?'} says never for training"
    return None


def import_track(filename, title, body, parent="", what="", realm="", workspace="", scope="", card=False):   # HERESY 1988: and what it is a version of, for the take's family tree
    # HERESY 2437 (Viktor 12.11.2026: «Эти пространства TTS ты по ошибке импортнул в мир Музыканта»): realm=reader for speech brought in (a TTS
    # file, a probe's take): its realm written on it when made (the root rule sees it as the Narrator's, as 2298 marked the first 117), and it lands
    # in the workspace named (made in the Narrator's realm when new), not in the Musician's 🚨 IMPORTED
    if realm and realm not in collection.REALMS:
        raise ValueError("realm is creator or reader")
    shelf = imported_shelf(scope)                      # HERESY 2661: the scope's own shelf, its name checked before anything is made
    head = upload_guard.inspect(body)                  # HERESY 2659: what it is by its bytes, refused aloud before a take's folder is made
    found, card_why = None, ""
    if card:                                           # HERESY 3186 (2.2.0, asked only with Engine → Defaults → «Take cards…» on): the card another Studio put in the file
        text, card_why = take_card.find(body)
        if text is not None:
            found, card_why = take_card.accept(text)
            card_why = "" if found else card_why       # a card there that could not be taken: a plain import, said
        else:
            card_why = ""                               # none there: the import as ever
        if found and found["title"] and (not (title or "").strip() or name_rule.cleaned(title, 200) == name_rule.cleaned(Path(filename).stem, 200)):
            title = name_rule.cleaned(found["title"], 200) or title   # the card's title over the file's name; a title typed stays
    # HERESY 2462: a title given keeps the names' rule (refused aloud, before anything is made); one taken from the file's name is the Studio's
    # naming, kept to the rule (a SUNO file «Где Ты?.mp3» is the take «Где Ты»); the workspace it lands in is checked before it is made, as api.py does (2284)
    title = name_rule.check(title, 200) if (title or "").strip() else name_rule.cleaned(Path(filename).stem, 200) or "import"
    if workspace:
        collection.fresh_parts(collection.load(config_dir()), collection.ws_name(workspace))
    stamp, k = time.strftime("%Y%m%d-%H%M%S"), 1
    while True:                                       # HERESY 2011 (C7): two imports of one title in the same second, -01-, -02-…
        name = f"{stamp}-{k:02d}-import-" + slug(title)
        d = OUTPUTS / name
        try:
            d.mkdir(parents=True)
            break
        except FileExistsError:
            if k >= 99:
                raise
            k += 1
    try:                                              # HERESY 2659: kept as original.<what its bytes are> only when its body decodes whole
        original, _ = upload_guard.keep(body, d, "original", head)
    except ValueError:
        shutil.rmtree(d, ignore_errors=True)
        raise
    held = _import_no_train(original, body, found)     # HERESY 3216: never for training, said again in the take's audio, meta and request
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(original), "-ac", "2", "-ar", "48000", "-c:a", "pcm_s24le"]
                       + (["-metadata", "comment=" + no_train.comment(*held)] if held else []) + [str(d / "audio.wav")],
                       capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        shutil.rmtree(d, ignore_errors=True)
        raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, "?", code=p.returncode))
    import wave
    with wave.open(str(d / "audio.wav")) as w:         # HERESY 3469: closed at once (Windows kept the file held for the take's later moves)
        secs = w.getnframes() / w.getframerate()
    Path(d / "meta.json").write_text(json.dumps({"title": title, "created": int(time.time()), "seconds": secs, "format": "wav24", "favorite": False,
               "truncated": False, "render_seconds": 0, "song": 0, "variation": 0, "provided_score": False,
               "model": "import"}, ensure_ascii=False, indent=4), encoding="utf-8")
    req = {"title": title, "style": "imported: " + filename, "lyrics": "", "cot": "off",
           "imported": {"file": filename, "bytes": len(body), "at": time.strftime("%Y-%m-%d %H:%M")}}
    Path(d / "request.json").write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")   # HERESY 3461: «imported» on disk at once; a failure below
                                                       # leaves a take that says it, never one that reads as made here (signed as YuE2's music)
    if found is not None:                              # HERESY 3186: its recipe and how it came out, the import said with the card's Studio; its card whole beside
        try:
            rec, extra = take_card.made_here(found, title, filename, len(body), time.strftime("%Y-%m-%d %H:%M"))
            m = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
            m.update(extra)
            Path(d / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=4), encoding="utf-8")
            Path(d / "card.json").write_text(json.dumps(found["card"], ensure_ascii=False, indent=1), encoding="utf-8")
            req = rec
        except (OSError, ValueError, TypeError, KeyError) as e:
            card_why, found = f"its card could not be written: {type(e).__name__}: {e}", None
            print(f"[lab] {name}: imported as a plain take, {card_why}", file=sys.stderr, flush=True)
    if parent and not lineage.bad_take(parent) and (OUTPUTS / parent).is_dir():   # HERESY 1988: a version of a take here, said so in its family tree
        req["parent"] = parent
        try:                                             # HERESY 2298: a version of a take is of its realm, written on it when made
            m = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
            m["realm"] = collection.take_realms(OUTPUTS, [parent])[parent]
            Path(d / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=4), encoding="utf-8")
        except (OSError, ValueError) as e:
            print(f"[lab] {name}: its realm not written, it follows its parent's: {e}", file=sys.stderr, flush=True)
        if what:
            req["what"] = str(what)[:80]
    elif realm == "reader":                              # HERESY 2437: speech of its own, the Narrator's, its line anchored here
        m = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
        m["realm"] = "reader"
        Path(d / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=4), encoding="utf-8")
    if held:                                             # HERESY 3216: the mark on the take as no_train.mark() puts it on every take made under such terms
        m = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
        if not m.get("no_train"):
            no_train.mark(m, *held)
            Path(d / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=4), encoding="utf-8")
        req["no_train"] = True
    Path(d / "request.json").write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    out = {"name": name, "title": title, "seconds": round(secs, 2)}
    if held:
        out["no_train"] = True
    if found is not None:                              # HERESY 3186: what the page says of it
        out["card"] = {"studio": found["studio"], "take": found["take"], "masked": found["masked"], "ignored": len(found["ignored"])}
    elif card_why:
        out["card"] = {"error": card_why}
    land = str(workspace or "").strip()[:200] if realm == "reader" else ""
    try:                                                 # HERESY 1481: every import lands in 🚨 IMPORTED (2661: its scope's own); said only when it did
        collection.collection_post(config_dir(), OUTPUTS, {"op": "ws-add", "workspace": land or shelf, "names": [name],
                                                           "realm": "reader" if land else ""})   # HERESY 2437: a Narrator's import where it was asked to land
        out["workspace"] = land or shelf
    except (OSError, ValueError) as e:
        print(f"[lab] {name} imported, not put in {land or shelf}: {e}", file=sys.stderr, flush=True)
    return out


# HERESY 1027: the page's settings on disk, per platform, as other desktop programs keep theirs.
# HERESY 1066 (Viktor): the user's settings live in the Studio itself, user/ (git ignores it): a
# single-user system leaves nothing in ~/.config. The first start copies what the old place held
# (~/.config/yue2_os, from the YuE2 OS days) and leaves the old folder as it was.
USER_DIR = KIT / "user"


def config_dir():
    if not (USER_DIR / "settings.json").exists():
        old = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "yue2_os"
        if old.is_dir():
            USER_DIR.mkdir(parents=True, exist_ok=True)
            for f in old.iterdir():
                if f.is_file() and not (USER_DIR / f.name).exists():
                    shutil.copy2(f, USER_DIR / f.name)
    USER_DIR.mkdir(parents=True, exist_ok=True)
    return USER_DIR


SETTINGS_LOCK = threading.Lock()


def scoped(stem, scope):
    """settings.json, or settings-SCOPE.json for a page opened with ?scope=SCOPE: a test page
    (Claude's, on another port) must never write into the file Viktor's browser keeps."""
    scope = (scope or "").strip()
    if scope and not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", scope):
        raise ValueError("bad scope")
    return config_dir() / (f"{stem}-{scope}.json" if scope else f"{stem}.json")


def settings_get(scope=""):
    p = scoped("settings", scope)
    if not p.is_file():
        return {"saved_at": 0, "keys": {}}
    return backups.read_json(p)                 # HERESY 2083: a file truly broken put back from the newest snapshot that reads whole, first


def settings_put(body, scope=""):
    """Merge: the page sends the keys it changed and the ones it removed on purpose; keys it
    does not mention stay. {"reset": true} empties the file (the Engine room's button)."""
    data = json.loads(body.decode("utf-8"))
    keys, removed = data.get("keys") or {}, data.get("removed") or []
    ok = lambda k: isinstance(k, str) and k.startswith("yue2.")
    if not isinstance(keys, dict) or not all(ok(k) and isinstance(v, str) for k, v in keys.items()) or not all(ok(k) for k in removed):
        raise ValueError("expected {saved_at, keys: {yue2.*: string}, removed: [yue2.*]}")
    d = config_dir()
    d.mkdir(parents=True, exist_ok=True)
    p = scoped("settings", scope)
    with SETTINGS_LOCK:
        was = settings_get(scope)
        cur = {} if data.get("reset") else was.get("keys", {})
        cur.update(keys)
        for k in removed:
            cur.pop(k, None)
        # HERESY 1261: the parts of the file the page does not own (places' "paths") stay through its saves and its Reset
        out = {k: v for k, v in was.items() if k not in ("saved_at", "keys", "removed_at")}
        at = float(data.get("saved_at") or time.time())
        # HERESY 3023 (the review of 3019–3022, 26.11.2026: the claude scope's draft taken out of the file came back, a probe page's storage still holding it and
        # sending it as new): a key removed on purpose is remembered with when (removed_at, 90 days); a page that last wrote before that drops its
        # own copy when it loads, and a key set again forgets its removal
        gone = {} if data.get("reset") else {k: t for k, t in (was.get("removed_at") or {}).items() if isinstance(t, (int, float)) and time.time() - t < 90 * 86400}
        for k in keys:
            gone.pop(k, None)
        for k in removed:
            gone[k] = at
        out.update(saved_at=at, keys=cur)
        if gone:
            out["removed_at"] = gone
        if p.is_file():
            shutil.copy2(p, str(p) + ".bak")               # one step back, if a write ever goes wrong
        tmp = Path(str(p) + ".part")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())   # HERESY 2083: written whole and on the disk before it takes the file's place
        winx.replace(tmp, p)                           # HERESY 3456: tried again on Windows while a read holds it
    return {"ok": True, "path": str(p), "keys": len(cur)}


def notices_deliver():
    """HERESY 3140: the notice lab/default_model.py's switch left at the start (user/defaults.json) put into the Studio's own page settings once,
    as the key yue2.defaultModelNotice («switched:<the old default or none>» or «offer:<the model kept>»), through settings_put (its lock, its backup) with
    the file's saved_at kept: the page takes it as a key it lacks, shows its words, then sets it to «seen» or removes it, and it never comes back"""
    try:
        default_model.deliver(config_dir(), lambda k, v: settings_put(
            json.dumps({"saved_at": settings_get("").get("saved_at") or 0, "keys": {k: v}}).encode("utf-8")))
    except (OSError, ValueError) as e:              # said, never a silent gap; the page's settings are served all the same
        print(f"[lab] the default model's notice was not put into the page's settings: {e}", flush=True)


# HERESY 1032: the library of styles and profiles (presets.json beside settings.json)
def presets_get(scope=""):
    p = scoped("presets", scope)
    if not p.is_file():
        return {"styles": [], "setups": [], "textprofiles": [], "briefs": [], "eqs": []}
    d = backups.read_json(p)                    # HERESY 2083: a file truly broken put back first
    return {"styles": d.get("styles", []), "setups": d.get("setups", []), "textprofiles": d.get("textprofiles", []),
            "briefs": d.get("briefs", []),            # HERESY 1167: the Writer's briefs, kept by name
            "eqs": d.get("eqs", [])}                  # HERESY 3307: his own curves of the players' equalizer


def eq_curve(d):
    """HERESY 3307: a curve of the players' equalizer as the page sends it, {pre, gains}: the preamp and one gain a band of eqlib's 30, each a
    finite number, kept in the library's ranges to a tenth of a dB (the page's own steps)"""
    import math
    if not isinstance(d, dict) or not isinstance(d.get("gains"), list) or len(d["gains"]) != len(eqlib.EQ_F):
        raise ValueError(f"an equalizer curve is {{pre, gains}} with {len(eqlib.EQ_F)} gains")
    try:
        g, pre = [float(x) for x in d["gains"]], float(d.get("pre") or 0)
    except (TypeError, ValueError):
        raise ValueError("an equalizer curve's gains and preamp are numbers")
    if not all(math.isfinite(x) for x in g + [pre]):
        raise ValueError("an equalizer curve's gains and preamp are finite numbers")
    return {"pre": round(min(eqlib.PRE_HI, max(eqlib.PRE_LO, pre)), 1), "gains": [round(min(eqlib.G_MAX, max(-eqlib.G_MAX, x)), 1) for x in g]}


def presets_put(body, scope=""):
    data = json.loads(body.decode("utf-8"))
    kind, name, op = data.get("kind"), str(data.get("name") or "").strip(), data.get("op", "put")
    if kind not in ("style", "setup", "textprofile", "brief", "eq") or not name or len(name) > 120:   # HERESY 1043; 1167: briefs; 3307: eq curves
        raise ValueError("expected {op: put|delete|rename, kind: style|setup|textprofile|brief|eq, name, data | to}")
    if op == "put" and not any(x.get("name") == name for x in presets_get(scope).get(kind + "s", [])):
        name_rule.check(name, 120)                  # HERESY 2462: a new preset's name keeps the names' rule; one already there is kept again as it is
    to = str(data.get("to") or "").strip() if op == "rename" else ""
    if op == "rename":
        name_rule.check(to, 120)                    # HERESY 3307: a preset renamed: its new name keeps the names' rule
    key = kind + "s"
    d = config_dir()
    d.mkdir(parents=True, exist_ok=True)
    p = scoped("presets", scope)
    with SETTINGS_LOCK:
        cur = presets_get(scope)
        items = [x for x in cur[key] if x.get("name") != name]
        if op == "put":
            item = {"name": name, "saved": time.strftime("%Y-%m-%d %H:%M")}
            if kind == "textprofile" and data.get("realm") in ("creator", "reader"):   # HERESY 2486: a text profile of one world (none: both)
                item["realm"] = data["realm"]
            if kind in ("style", "brief"):
                text = data.get("data")
                if not isinstance(text, str) or not text.strip():
                    raise ValueError(f"a {kind} is a text")
                item["text"] = text
            elif kind == "eq":                      # HERESY 3307: the curve, its 30 bands and its preamp
                item["curve"] = eq_curve(data.get("data"))
            else:
                if not isinstance(data.get("data"), dict):
                    raise ValueError("a profile is an object of settings")
                item["request"] = data["data"]
            items.append(item)
            items.sort(key=lambda x: x["name"].lower())
        elif op == "rename":                        # HERESY 3307: kept as it is under its new name; a name another preset has is refused
            was = [x for x in cur[key] if x.get("name") == name]
            if not was:
                raise FileNotFoundError(f"no {kind} preset named {name}")
            if to != name and any(x.get("name") == to for x in items):
                raise ValueError(f"another {kind} preset is named {to}")
            items.append(dict(was[0], name=to))
            items.sort(key=lambda x: x["name"].lower())
        elif op != "delete":
            raise ValueError("op is put, delete or rename")
        cur[key] = items
        if p.is_file():
            shutil.copy2(p, str(p) + ".bak")
        tmp = Path(str(p) + ".part")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cur, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())   # HERESY 2083: written whole and on the disk before it takes the file's place
        os.replace(tmp, p)
    return cur


def set_lyrics(name, text):
    d = take_dir(name)
    r = json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
    r["lyrics"] = text
    part = d / "request.json.part"                    # HERESY 2011 (C3): a full disk or a kill mid-write left the take without its recipe
    with open(part, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False)
    os.replace(part, d / "request.json")
    for f in CACHE.glob(f"{name}*.gloss.json"):      # a measurement against the old lyrics no longer holds
        f.unlink()
    return {"name": name, "lines": len([l for l in text.splitlines() if l.strip()])}


# HERESY 1024: UniverSR upscaling. GPU, so it queues with the stems and Whisper; one run per
# mode and source is its own branch of the tree, its variants side by side to compare.
HF_HOME = KIT / "hf_cache"                     # the model's weights live in the Kit too


def upscale_async(name, mode, source="", variants=2, keep=True, ceiling=None, hw=""):
    if mode not in ("subtle", "normal", "high", "extreme"):
        raise ValueError("mode is subtle, normal, high or extreme")
    d = take_dir(name)
    audio, tag = source_of(name, autoeq.refuse(source, "the upscale"))   # HERESY 3476
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    need_torch()                                      # HERESY 3558
    did = _new_did(name, f"upscale-{mode}-")
    key = f"upscale:{name}:{did}"
    job = {"status": "queued", "started": time.time(), "kind": "upscale", "mode": mode, "id": did, "hw": hw if hw in ("cpu", "wait") else ""}
    held = one_job(name, "upscale", key, job, mode, source, int(variants), bool(keep), ceiling, hw)   # hw: the processor chosen while one waits for a card is another ask
    if held:
        return held

    def work():
        try:
            # UniverSR on 20 s chunks peaks near 10 GB; HERESY 2984: with no card here, the processor; HERESY 3020: busy cards offer the processor or a wait;
            # HERESY 3533: shorter pieces where no card here could ever hold those
            need, chunk = card_needs.upscale(job_ceiling()[0])
            with card_turn(job, need, "upscale", name, f"{ACT_SAY['upscale']} · {name}", cpu=True, mode=mode) as gpu:
                tmp = d / "derived" / (did + ".part")
                tmp.mkdir(parents=True, exist_ok=True)
                env = dict(os.environ, CUDA_VISIBLE_DEVICES="" if gpu is None else str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID", HF_HOME=str(HF_HOME))
                if gpu is not None and chunk != card_needs.UPSCALE_S[0]:
                    env["UPSCALE_CHUNK_S"] = str(chunk)
                seeds = ",".join(str(1000 + i) for i in range(max(1, min(int(variants), 4))))
                cmd = [str(LAB_PY), str(HERE / "upscale_job.py"), str(audio), str(tmp), mode, seeds,
                       "keep" if keep else "all"] + ([str(float(ceiling))] if ceiling is not None else [])
                if gpu is None:
                    env, cmd = behind_training(env, cmd)
                p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=7200 * (12 if gpu is None else 1), encoding="utf-8", errors="replace")
                if p.returncode != 0 and gpu is not None and cards_busy.ran_out(p.stderr):   # HERESY 3533
                    raise cards_busy.OutOfRoom(need, ACT_SAY["upscale"]).offer("upscale", name, True, mode)
                if p.returncode != 0:
                    raise RuntimeError("upscale failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                r = json.loads(p.stdout.strip().splitlines()[-1])
            manifest = {"id": did, "kind": "upscale", "parent": name, "mode": mode, "source": source or "the take",
                        "models": ["UniverSR (universr-audio)"], "input_sr": r["input_sr"], "cutoff_hz": r["cutoff_hz"],
                        "keep_low": r["keep_low"], "gpu": "processor" if gpu is None or r.get("device") == "cpu" else gpu, **({"ceiling_db": r["ceiling_db"]} if r.get("ceiling_db") is not None else {}),
                        "files": [dict(f, path=f"derived/{did}/{f['file']}") for f in r["files"]],
                        "took": r["took"], "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573
            tmp.rename(d / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e, **cards_busy.busy_of(e))   # HERESY 3020: the offer with it
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# ---- HERESY 3421 (Viktor 11.12.2026: «64-латенты > 256-апскейлер > 256-декодер… А эти дни ты занимаешься кодом для внедрения цепочки в Студию для
# среза 2.2.0»): a take's own latents decoded again by the 256 chain, U1 (the latent upscaler, 64 numbers at 25 Hz into 128 at 50 Hz) then
# D256-W (the decoder of that wider latent), as a version of the take beside its other decoders' («rs-256» in its request's vae, the take its
# parent, the same sound seed, the same latents linked). The weights in paths.ENGINE_VAE256 (goldhub/YuE2-VAE-RS-x3: U1 and D256-W, decoder only;
# the encoder of the 256 latent is not in the release and not needed to decode). On a card the guard gives (about 6 GB), else the processor.
VAE256_DIR = KIT / paths.ENGINE_VAE256   # HERESY 3441: the map's place
# HERESY 3428 (Viktor 12–13.12.2026: «Одобряю U1-SD3 165K… D256… суффикс _v1_60K и _v1_106K»; «на трайбал сделать декод и цепочкой апскейлера»): the release
# files by their approved names, U1 v1 165K and D256 v1 60K (the pair of the frozen Encoder-256); the choice of D256 60K or 106K in the page comes after
VAE256_FILES = {"u1": "YuE2-VAE-RS-U1_v1_165K.safetensors", "d256": "YuE2-VAE-RS-D256_v1_60K.safetensors"}
VAE256_NAME, VAE256_LABEL = "rs-256", "RS 256 · U1 165K · D256 60K"


def vae256_status():
    """whether this Studio can decode with the 256 chain: its two files, their sizes, the version's name and label. HERESY 3537: ok asks for PyTorch too
    (the AppImage carries none). cuda: a card here can really run it (3533: one large enough, and a PyTorch that reads on it), so the page offers it
    (HERESY 3597: x3 v2 is the Studio's decoder); why, when it is not: «none» no NVIDIA card, «torch» no PyTorch, «small» no card large enough (need and card, MB), «cpu» PyTorch for the
    processor beside the card (an old one)"""
    files = {k: VAE256_DIR / f for k, f in VAE256_FILES.items()}
    have = {k: f.is_file() for k, f in files.items()}
    try:
        cards = gpus_state().get("cards")             # HERESY 3437: an NVIDIA card here: the chain can run; 3597: only where it is chosen
        cards = isinstance(cards, list) and bool(cards)
    except Exception:
        cards = False
    torch = torch_here()
    most = job_ceiling()[0] if cards and torch else 0
    need = card_needs.decode256(most)[0]
    why = "torch" if not torch else "none" if not cards else "small" if most and need > most else "" if torch_sees_cards() else "cpu"
    return {"name": VAE256_NAME, "label": VAE256_LABEL, "ok": all(have.values()) and torch, "have": have, "torch": torch, "cuda": not why, "why": why,
            "need": need, "card": most,
            "bytes": {k: (f.stat().st_size if f.is_file() else 0) for k, f in files.items()}, "dir": paths.ENGINE_VAE256}


def vae256_version(name):
    """the folder the 256 version of a take is written to: the take's own name with «-rs256», so asking again finds it"""
    return name[:190] + "-rs256"


def decode256_async(name, hw="", force=False):
    if lineage.bad_take(name) or not (OUTPUTS / name).is_dir():
        raise FileNotFoundError(f"no take {name!r}")
    st = vae256_status()
    if not st["torch"]:                               # HERESY 3537
        raise FileNotFoundError("the 256 chain runs on PyTorch, which this Studio's Python does not have (the AppImage carries none): the engine's own decoders sing here")
    if not st["ok"]:
        raise FileNotFoundError("the 256 chain's weights are not here: " + ", ".join(f"{paths.ENGINE_VAE256}/{VAE256_FILES[k]}" for k, v in st["have"].items() if not v))
    lat = OUTPUTS / name / "latents.f32"
    if not lat.is_file():
        raise ValueError("this take kept no latents (it was made before takes kept them): the 256 chain decodes a take's own latents only")
    out = OUTPUTS / vae256_version(name)
    key = "decode256:" + name
    with jobs_lock:
        job = standing(key, force)
        if job:
            return dict(job, name=name)
        if (out / "audio.wav").is_file() and (out / "request.json").is_file() and not force:
            return {"status": "done", "take": out.name, "name": name}
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "decode256", "hw": hw if hw in ("cpu", "wait") else ""}
        jobs[key] = job

    tmp = OUTPUTS / (out.name + ".part")

    def work():
        try:
            need, core = card_needs.decode256(job_ceiling()[0])   # HERESY 3533: smaller tiles where the card is small
            with card_turn(job, need, "decode256", name, f"{ACT_SAY['decode256']} · {name}", cpu=True) as gpu:
                shutil.rmtree(tmp, ignore_errors=True)
                tmp.mkdir(parents=True)
                env = dict(os.environ, CUDA_VISIBLE_DEVICES="" if gpu is None else str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID")
                if gpu is not None and core != card_needs.DECODE256_FRAMES[0]:
                    env["DECODE256_CORE"] = str(core)
                cmd = [str(LAB_PY), str(HERE / "decode256_job.py"), str(lat), str(tmp / "audio.wav"),
                       str(VAE256_DIR / VAE256_FILES["u1"]), str(VAE256_DIR / VAE256_FILES["d256"])]
                p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=3600 * (8 if gpu is None else 1), encoding="utf-8", errors="replace")
                if p.returncode != 0 and gpu is not None and cards_busy.ran_out(p.stderr):   # HERESY 3533
                    raise cards_busy.OutOfRoom(need, ACT_SAY["decode256"]).offer("decode256", name, True)
                if p.returncode != 0:
                    raise RuntimeError("the 256 decode failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                r = json.loads(p.stdout.strip().splitlines()[-1])
                src = OUTPUTS / name
                meta = json.loads(Path(src / "meta.json").read_text(encoding="utf-8")) if (src / "meta.json").is_file() else {}
                req = json.loads(Path(src / "request.json").read_text(encoding="utf-8")) if (src / "request.json").is_file() else {}
                for k_ in ("favorite", "rtf", "stages", "provenance"):
                    meta.pop(k_, None)
                meta.update(created=int(time.time()), seconds=r["seconds"], render_seconds=r["took"], format="wav24",
                            decoded_by={"chain": VAE256_LABEL, "u1": VAE256_FILES["u1"], "d256": VAE256_FILES["d256"], "device": r["device"],
                                        "peak": r["peak"], "gain_db": r["gain_db"]})
                req["vae"], req["parent"] = VAE256_NAME, name
                Path(tmp / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=4), encoding="utf-8")
                Path(tmp / "request.json").write_text(json.dumps(req, ensure_ascii=False, indent=4), encoding="utf-8")
                try:                                     # its latents are the take's: linked, not copied (a copy where a link cannot be made)
                    os.link(lat, tmp / "latents.f32")
                except OSError:
                    shutil.copy2(lat, tmp / "latents.f32")
                jobtable.lands()                            # HERESY 3573: the version before it is never taken away by a stopped one
                if out.exists():
                    shutil.rmtree(out)
                tmp.replace(out)
                eqb_twin(name)                              # HERESY 3476
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e, **cards_busy.busy_of(e))
    _spawn(work, job, tmp)
    return _begun(key, job, name)


# HERESY 3476: a take's equalized versions (autoeq.py): the take is A, untouched; a B a preset, made from A on the processor, kept under A's card
EQB_PLANS = {}                                       # (name, the audio's stamp, the curve) -> plan(), so a preset turned back to is said at once


def eqb_presets(scope=""):
    return presets_get(scope).get("eqs", [])


def eqb_style(name):
    try:
        r = json.loads(Path(take_dir(name) / "request.json").read_text(encoding="utf-8"))
        return str(r.get("style") or "") if isinstance(r, dict) else ""
    except (OSError, ValueError):
        return ""


def eqb_list(name):
    """the take's versions, what is being made, what is in its trash, the preset its style asks for"""
    d = take_dir(name)
    with jobs_lock:
        run = [dict(id=v["id"], preset=v["preset"], status=v["status"], error=v.get("error", "")) for k, v in jobs.items() if k.startswith("eqb:" + name + ":")]
    return {"name": name, "versions": autoeq.versions(d), "running": run, "pick": autoeq.pick(eqb_style(name)),
            "trash": [x for x in derived_trash.listing(d) if x["kind"] == autoeq.KIND]}


def eqb_plan(name, pid, scope=""):
    p = autoeq.preset_of(pid, eqb_presets(scope))
    audio, _ = source_of(name, "")
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    st = audio.stat()
    key = (name, st.st_mtime_ns, st.st_size, p["pre"], p["gains"])
    if key not in EQB_PLANS:
        while len(EQB_PLANS) >= 400:
            EQB_PLANS.pop(next(iter(EQB_PLANS)), None)
        EQB_PLANS[key] = autoeq.plan(audio, p)
    return dict(EQB_PLANS[key], name=name, preset=p["id"], pre=p["pre"], gains=list(p["gains"]))


def eqb_async(name, pid="", scope="", auto=False):
    """one version B of one take; pid «»: the preset its style asks for"""
    picked = autoeq.pick(eqb_style(name)) if not pid else None
    p = autoeq.preset_of(pid or picked["preset"], eqb_presets(scope))
    d = take_dir(name)
    audio, _ = source_of(name, "")
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    vid = autoeq.vid_of(p["id"])
    key = f"eqb:{name}:{vid}"
    with jobs_lock:
        job = jobs.get(key)
        if job and job["status"] in ("queued", "running"):
            return dict(job, name=name)
        job = jobs[key] = {"status": "queued", "started": time.time(), "kind": "eqb", "id": vid, "preset": p["id"]}

    def work():
        try:
            with cpu:
                job["status"] = "running"
                autoeq.make(d, audio, p, dict(picked or {}, asked=bool(auto)) if picked or auto else None)
            with jobs_lock:
                jobs.pop(key, None)
            if auto:
                eqb_twin(name)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)
    return dict(job, name=name)


def eqb_twin(name):
    """the 256 chain decodes a new take once more, into a take beside it: whichever of the two comes last, the version the wish made is on both"""
    other = vae256_version(name)
    try:
        if name.endswith("-rs256") or not (OUTPUTS / other / "request.json").is_file():
            return
        have = {v["id"] for v in autoeq.versions(OUTPUTS / other)}
        for v in autoeq.versions(OUTPUTS / name):
            if (v.get("auto") or {}).get("asked") and v["id"] not in have and not v["preset"]["id"].startswith("u:"):
                eqb_async(other, v["preset"]["id"], auto=True)
    except (OSError, ValueError, KeyError) as e:
        print(f"[lab] auto-EQ · {other}: {e}", file=sys.stderr, flush=True)


def eqb_many(names, pid="", scope="", workspace=""):
    """one take, or the selected takes of one workspace of the user's: never the root, where everything is"""
    names = list(dict.fromkeys(str(n) for n in names if n)) if isinstance(names, list) else []
    if not names:
        raise ValueError("names: the takes")
    marks = collection.load(config_dir())
    if len(names) > 1:
        ws = str(workspace or "")
        if ws not in marks["workspaces"]:
            raise ValueError("several takes at once only in a workspace of your own, never in All Workspaces: open one and select them there")
        out = [n for n in names if n not in marks["workspaces"][ws]]
        if out:
            raise ValueError(f"not in the workspace {ws}: " + ", ".join(out[:5]))
    ice = collection.frozen_takes(marks)
    cold = [n for n in names if n in ice]
    if cold:
        raise ValueError("frozen with its workspace, nothing is made of it: " + ", ".join(cold[:5]))
    if pid:
        autoeq.preset_of(pid, eqb_presets(scope))       # a wrong one said before any is made
    for n in names:
        take_dir(n)
    return {"jobs": [eqb_async(n, pid, scope) for n in names]}


def eqb_wav(flac):
    """a version B as the 24-bit WAV the lifted stream is made from, kept in the cache while it is fresh"""
    return take_audio.wav_of(flac, CACHE)                # HERESY 3571: as a take's own MP3


def eqb_move(name, bid, how):
    """a version B to the take's own trash and back; the take itself is never touched, and no other branch goes this way"""
    if not str(bid).startswith(autoeq.HEAD):
        raise ValueError(f"{bid} is not a version B")
    if derived_busy(name):
        raise ValueError("a job runs on this take: its branches stay until it is done")
    return how(take_dir(name), bid)


def eqb_land(names, pid, scope=""):
    for n in names:
        try:
            eqb_async(n, pid, scope, auto=True)
        except (OSError, ValueError) as e:               # the take stays as it is; the log says why it has no B
            print(f"[lab] auto-EQ · {n}: {e}", file=sys.stderr, flush=True)


def eqb_engine(path):
    with urllib.request.urlopen(ENGINE_URL + path, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


EQB_WATCH = autoeq.Watch(lambda: config_dir() / "autoeq-pending.json", eqb_engine, eqb_land)


def eqb_wish(job, pid="", scope=""):
    if pid:
        autoeq.preset_of(pid, eqb_presets(scope))
    EQB_WATCH.ask(job, pid, scope)
    return {"job": str(job), "preset": pid}


# HERESY 1030: the VAE's frame ripple out of the highs (debuzz.py), a branch of the tree. CPU.
# HERESY 1460: a plugin's step on the take or a file of its tree, a branch of its own (plugins.py says what a plugin is). On the
# CPU, one at a time as the other CPU jobs; its files are checked to be where it said before the branch appears
PLUGINS = Path(os.environ.get("LAB_PLUGINS", KIT / "user" / "plugins"))
BUILTIN_STEPS = HERE / "builtin_steps"              # HERESY 1553: the Studio's own steps, shipped (plugins.load_all)


def file_param(name, value, label):
    """HERESY 1557: a step's file field: a file of this take's tree («derived/…» or the take's own audio) or another take («take:NAME»,
    its audio); (its path, a name to say it by). Said when missing or outside."""
    v = str(value or "").strip()
    if not v:
        raise ValueError(f"{label}: choose a file")
    if v.startswith("take:"):
        other = v[5:]
        a = take_audio.of(take_dir(other))
        if not a:
            raise ValueError(f"{label}: {other} has no audio")
        return a, other
    d = take_dir(name)
    p = (d / autoeq.refuse(v, label)).resolve()      # HERESY 3476
    if d.resolve() not in p.parents or not p.is_file():
        raise ValueError(f"{label}: {v} is not a file of this take")
    return p, v


def land_mixed(name, did, source, manifest, takes_in):
    """HERESY 2298 (Viktor 09.11.2026: «Если только музыка обрабатывается, все деривативы в мире Творца, а вот если Чтец, но даже с музыкой,
    оригинально деривативы у Чтеца, а музыка… остаётся у себя в Творце, но также линкуется в Чтеца»): a branch's realm, worked out now from the take
    it was made on and the takes it took in (a step's sound input «take:NAME»), written in its manifest and never worked out again. Made on a Creator's
    take with a Reader's in it, it is the Reader's: it lands in that take's derived/, says the take it was made on, and that take tells its Refiner.
    The Creator's takes in it stay the Creator's and are linked into the Reader's workspaces it lands in; a link that failed is said in the manifest
    and in the log, never taken for one made. → the folder whose derived/ it goes into."""
    mixed = collection.mixed_realm(OUTPUTS, name, takes_in)
    manifest["realm"] = mixed["realm"]
    if len(mixed["inputs"]) > 1:
        manifest["inputs"] = mixed["inputs"]
    home = mixed["home"]
    if home != name:
        manifest.update(parent=home, made_on=name, source="take:" + name + ("/" + source if source else ""))
    if len(mixed["inputs"]) > 1 and mixed["realm"] == "reader":
        try:
            manifest["linked_into"] = collection.link_sources(config_dir(), OUTPUTS, mixed)
        except (OSError, ValueError) as e:
            manifest["link_error"] = str(e)
            print(f"[lab] {did}: the Creator's takes in it were not linked into the Reader's workspaces: {e}", file=sys.stderr, flush=True)
    dest = take_dir(home) / "derived"
    dest.mkdir(exist_ok=True)
    if home != name:
        try:
            title = json.loads(Path(take_dir(home) / "meta.json").read_text(encoding="utf-8")).get("title") or home
        except (OSError, ValueError):
            title = home
        with jobs_lock:
            LANDED[name] = [x for x in LANDED.get(name, []) if time.time() - x["at"] < 900][-9:] + [{"id": did, "take": home, "title": title, "at": time.time()}]
    return take_dir(home)


# HERESY 3518: the steps whose sound goes through the gear now. /jobs/cancel takes only a waiting job off; a song in a compressor had to play to its end
HARDWARE, HARDWARE_LOCK = set(), threading.Lock()
HARDWARE_OFF = "stopped by hand: nothing was written, the source stays as it was"


def hardware_run(cmd, **kw):
    """subprocess.run for a step on the gear, its process kept where Stop finds it."""
    timeout = kw.pop("timeout", None)
    kw.pop("capture_output", None)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw, **winx.group_kwargs())
    with HARDWARE_LOCK:
        HARDWARE.add(p)
    try:
        out, err = p.communicate(timeout=timeout)
    except BaseException:
        try:
            winx.kill_group(p.pid)
        except (OSError, subprocess.SubprocessError):
            pass
        raise
    finally:
        with HARDWARE_LOCK:
            HARDWARE.discard(p)
        winx.end_proc(p)
    if getattr(p, "off", False):
        err = HARDWARE_OFF
    return subprocess.CompletedProcess(cmd, p.returncode if p.returncode or not getattr(p, "off", False) else 143, out, err)


def hardware_stop():
    """Every pass through the gear this lab has on, ended at once; True when there was one."""
    with HARDWARE_LOCK:
        ps = [p for p in HARDWARE if p.poll() is None]
    for p in ps:
        p.off = True
        try:
            winx.kill_group(p.pid)
        except (OSError, subprocess.SubprocessError):
            pass
    return bool(ps)


def plugin_async(name, pid, sid, source="", given=None, versions=None, history=None, hw="", lane=None, insert=None):
    plugin, step = plugin_kit.find(plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)[0], pid, sid)
    who = str(given.get("_lamp_who") or "")[:40] if isinstance(given, dict) else ""   # HERESY 2301: a guest's run, as a proxy in front of the Studio names it
    params = plugin_kit.clean(step, given)
    if step.get("realm") and collection.take_realms(OUTPUTS, [name])[name] != step["realm"]:   # HERESY 2312: never trust the page to hide it
        raise ValueError(f"{step['label']}: only for the " + ("Narrator's takes" if step["realm"] == "reader" else "Musician's takes"))
    d = take_dir(name)
    files_in = {}
    for fp in step["params"]:                          # HERESY 1557: a file field made a path now: a wrong one said before the queue
        if fp["type"] == "file" and not (fp.get("blank") and not params.get(fp["key"])):   # HERESY 1991: an empty one with a blank is the step's own choice
            files_in[fp["key"]] = file_param(name, params.get(fp["key"]), fp["label"])
    one = None
    if lane is not None:                               # HERESY 3122 (DAW Ф1 · 05): one lane of the set alone, the DAW's insert's link
        ok = step.get("lane") is True or (isinstance(step.get("lane"), list) and lane.get("name") in step["lane"])
        if step["input"] != "stems" or not ok:
            raise ValueError(f"{step['label']} cannot work on the lane {lane.get('name')} alone")
        lp = Path(str(lane.get("file") or "")).resolve()
        if d.resolve() not in lp.parents or not lp.is_file():
            raise ValueError("the lane's file is not a file of this take")
        one = {"name": str(lane.get("name")), "title": str(lane.get("title") or lane.get("name")), "file": str(lp), "source": str(lane.get("source") or "")}
    if step["gpu"]:                                  # HERESY 3534: no card at all, or none large enough: said now, not after a turn in the queue
        needs_card(step["label"], step["need_mb"], "plugin", name)
    if step["input"] == "stems":                     # HERESY 1464: a set of stems, its folder with its manifest
        sd = (d / source).resolve() if source else None
        man = sd / "manifest.json" if sd else None
        if not man or d.resolve() not in sd.parents or not man.is_file() or json.loads(Path(man).read_text(encoding="utf-8")).get("kind") != "stems":
            raise ValueError(f"{step['label']} works on a set of stems: split the take into stems, then pick the set")
        audio = sd
    else:
        audio, _tag = source_of(name, autoeq.refuse(source, step["label"]))   # HERESY 3476
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    did = _new_did(name, f"plugin-{pid}-{sid}-")
    key = f"plugin:{name}:{did}"
    job = {"status": "queued", "started": time.time(), "kind": "plugin", "id": did, "plugin": pid, "step": sid, "label": step["label"],
           "rate": step.get("rate"), "builtin": plugin.get("builtin", False),   # HERESY 1549: a step's own pace (seconds of work a second of audio), for its progress
           "hw": "wait" if hw == "wait" else ""}       # HERESY 3020 (the review): a card step that waits for a card, as the user chose
    held = one_job(name, "plugin", key, job, pid, sid, source, params, versions, one, insert, hw)
    if held:
        return held

    def run(env=None):
        job["status"] = "running"
        tmp = d / "derived" / (did + ".part")
        tmp.mkdir(parents=True, exist_ok=True)
        pfile = tmp / ".params.json"
        told = dict(params)
        for k, (fpath, fname) in files_in.items():     # HERESY 1557
            told[k], told[k + "_name"] = str(fpath), fname
        if step["input"] == "stems" and versions:      # HERESY 1553: the set's stems as the chain left them, stem → file
            told["_versions"] = {k: str((d / v).resolve()) for k, v in versions.items() if (d / v).resolve().is_file() and d.resolve() in (d / v).resolve().parents}
            told["_history"] = {k: [str((d / v).resolve()) for v in vs if d.resolve() in (d / v).resolve().parents] for k, vs in (history or {}).items()}
        if one:                                         # HERESY 3122
            told["_lane"] = one
        Path(pfile).write_text(json.dumps(told), encoding="utf-8")
        p = (hardware_run if step.get("hardware") else subprocess.run)(   # HERESY 3518: a pass through the gear can be stopped
            plugin_kit.command(plugin, step, audio, tmp, pfile, LAB_PY), cwd=plugin["folder"], env=env,
            capture_output=True, text=True, timeout=4 * 3600, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError(step["label"] + " failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        r = plugin_kit.result(p.stdout)
        pfile.unlink()
        return tmp, r

    def work():
        try:
            if step["gpu"]:                              # HERESY 1465: as the lab's own GPU jobs, never on the Studio's card
                while True:
                    if job["hw"] == "wait":                # HERESY 3020 (the review): in the queue until a card has room, its Stop the queue's
                        wait_card(job, step["need_mb"], step["label"])
                    with turn(job):
                        job["status"] = "running"
                        try:
                            gpu, _free = free_gpu(step["need_mb"], why=step["label"])
                        except cards_busy.CardsBusy as e:
                            if job["hw"] == "wait":         # taken meanwhile: back to waiting
                                job["status"] = "queued"
                                continue
                            raise e.offer("plugin", name)  # HERESY 3020 (the review): the holders and a wait offered
                        job.pop("waiting", None)
                        job["gpu"] = gpu
                        tmp, r = run(dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID"))
                    break
            elif step.get("hardware"):                # HERESY 1572: gear outside the machine, in real time: not the CPU's turn
                # HERESY 2301: the lamp for the whole step, one stream on the machine; who waits stands in its line and says its place
                with lamp.turn(job, who=who, eta=lamp.seconds_of(audio, step.get("rate") or 1.0), label=step["label"],
                               owner_first=lambda: lamp.owner_first(config_dir()), off=OFF_QUEUE):
                    tmp, r = run(dict(os.environ, RUACH_USER_DIR=str(config_dir())))   # HERESY 3518: the gateway's choice and its memory, read from this Studio's own
            else:
                with cpu:
                    tmp, r = run()
            for f in r["files"]:
                if not (tmp / f["file"]).is_file():
                    raise RuntimeError(f"{f['file']} is not where {step['label']} said")
            if insert:                                  # HERESY 3122: a link of an insert: its sound a version of the lane, never a lane of its own
                if any(f.get("track") for f in r["files"]):
                    raise RuntimeError(f"{step['label']} adds a lane of its own: it cannot be a link of an insert")
                for f in r["files"]:
                    if f.get("kind") not in ("text", "image", "midi"):
                        f["source"] = str(insert.get("origin") or "")
            manifest = {"id": did, "kind": "plugin", "plugin": pid, "plugin_name": plugin["name"], "step": sid, "label": step["label"],
                        "builtin": plugin.get("builtin", False),   # HERESY 1553: the Studio's own step, its name translated
                        "parent": name, "source": source or "the take", "params": params, "measure": r["measure"],
                        "summary": r.get("summary", ""),   # HERESY 1484: the step's own line
                        "files": [dict(f, path=f"derived/{did}/{f['file']}") for f in r["files"]],
                        "took": r["took"], "created": time.strftime("%Y-%m-%d %H:%M")}
            if insert:                                  # HERESY 3122: which insert, which link, what it was made from
                manifest["insert"] = dict(insert)
            jobtable.lands()                          # HERESY 3573
            home = land_mixed(name, did, source, manifest, [str(params.get(k))[5:] for k in files_in if str(params.get(k) or "").startswith("take:")])
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.rename(home / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e, **cards_busy.busy_of(e))   # HERESY 3020 (the review): the offer with it
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def debuzz_async(name, source="", strength=0.8, period=1920, rate=48000):
    strength = min(1.0, max(0.1, float(strength)))
    period, rate = int(period or 1920), int(rate or 48000)    # HERESY 1055: the model's, from the page's /props
    if not (256 <= period <= 16384 and 8000 <= rate <= 192000):
        raise ValueError("period or rate out of range")
    d = take_dir(name)
    audio, tag = source_of(name, autoeq.refuse(source, "Debuzz"))   # HERESY 3476
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    did = _new_did(name, f"debuzz-{round(strength * 100)}-")
    key = f"debuzz:{name}:{did}"
    job = {"status": "queued", "started": time.time(), "kind": "debuzz", "id": did}
    held = one_job(name, "debuzz", key, job, source, strength, period, rate)
    if held:
        return held

    def work():
        try:
            with cpu:
                job["status"] = "running"
                tmp = d / "derived" / (did + ".part")
                tmp.mkdir(parents=True, exist_ok=True)
                p = subprocess.run([str(LAB_PY), str(HERE / "debuzz.py"), str(audio), str(tmp / "debuzz.flac"), str(strength),
                                    "2000", "50", "3", str(period), str(rate)],
                                   capture_output=True, text=True, timeout=3600, encoding="utf-8", errors="replace")
                if p.returncode != 0:
                    raise RuntimeError("debuzz failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                r = json.loads(p.stdout.strip().splitlines()[-1])
            manifest = {"id": did, "kind": "debuzz", "parent": name, "source": source or "the take", "strength": strength,
                        "models": [f"frame fold ({period} samples)"], "measure": r,
                        "files": [{"name": f"debuzz {round(strength * 100)} %", "file": "debuzz.flac",
                                   "path": f"derived/{did}/debuzz.flac", "seconds": r["seconds"]}],
                        "took": r["took"], "created": time.strftime("%Y-%m-%d %H:%M")}
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573
            tmp.rename(d / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1547 (Viktor 17.10.2026: «Вот цифровой шлюз в паблик, и обогати его по максимуму»): the Digital Gateway, a branch
# of the tree like Debuzz's; its settings checked before it is queued (a typo said at once, not after the wait)
def gate_async(name, source="", params=None, insert=None):
    import digital_gate
    p = digital_gate.settings(params or {})
    d = take_dir(name)
    audio, _tag = source_of(name, autoeq.refuse(source, "the Digital Gateway"))   # HERESY 3476
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    try:
        import soundfile as _sf
        secs = float(_sf.info(str(audio)).duration)
    except Exception:
        secs = 0.0
    did = _new_did(name, f"gate-{p['character']}-")
    key = f"gate:{name}:{did}"
    job = {"status": "queued", "started": time.time(), "kind": "gate", "id": did, "seconds": round(secs, 2),
           "expect": round(10 + 0.13 * secs * p["oversample"] / 4, 1)}   # what a 3090's host took: 45 s for 6:37 at 4×
    held = one_job(name, "gate", key, job, source, p, insert)
    if held:
        return held

    def work():
        try:
            with cpu:
                job["status"] = "running"
                job["since"] = time.time()
                tmp = d / "derived" / (did + ".part")
                tmp.mkdir(parents=True, exist_ok=True)
                pf = tmp / "params.json"
                Path(pf).write_text(json.dumps(dict(params or {})), encoding="utf-8")
                r = subprocess.run([str(LAB_PY), str(HERE / "digital_gate.py"), str(audio), str(tmp / "gate.flac"), str(pf)],
                                   capture_output=True, text=True, timeout=7200, encoding="utf-8", errors="replace")
                if r.returncode != 0:
                    raise RuntimeError("the gateway failed: " + failwords.cause(r.stderr, "no output", code=r.returncode))
                rep = json.loads(r.stdout.strip().splitlines()[-1])
                pf.unlink()
            s = rep["settings"]
            manifest = {"id": did, "kind": "gate", "parent": name, "source": source or "the take", "character": rep["character"],
                        "settings": s, "measure": rep,
                        "files": [{"name": f"{rep['character']} {s['drive_db']:g} dB", "file": "gate.flac", "path": f"derived/{did}/gate.flac",
                                   "seconds": rep["seconds"]}],
                        "took": rep.get("took"), "created": time.strftime("%Y-%m-%d %H:%M")}
            if insert:                                  # HERESY 3122: a link of an insert, its sound a version of the lane
                manifest["files"][0]["source"] = str(insert.get("origin") or "")
                manifest["insert"] = dict(insert)
            Path(tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            jobtable.lands()                          # HERESY 3573
            tmp.rename(d / "derived" / did)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, d / "derived" / (did + ".part"))   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1034: where the text of a reading ends (textend_job.py), for "Trim to the text". Whisper
# on the freest GPU when one has room, on the CPU otherwise. Cached per take.
def textend_async(name, force=False, cached_only=False):
    d = take_dir(name)
    CACHE.mkdir(exist_ok=True)
    out = CACHE / f"{name}.textend.json"
    key = "textend:" + name
    with jobs_lock:
        job = standing(key, force)
        if job:
            return dict(job, name=name)
        if out.is_file() and not force:
            return json.loads(Path(out).read_text(encoding="utf-8"))
        if cached_only:
            raise FileNotFoundError("not measured yet")
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "textend"}
        jobs[key] = job

    def work():
        try:
            with whisper_turn(job, 4500) as wt:          # HERESY 1376: Whisper's own turn
                job["status"] = "running"
                try:
                    gpu = wt.gpu if wt.gpu is not None else free_gpu(4500)[0]
                    job["gpu"] = gpu
                    env, device = dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID"), "cuda"
                except RuntimeError:
                    env, device = dict(os.environ, CUDA_VISIBLE_DEVICES=""), "cpu"
                p = subprocess.run([str(LAB_PY), str(HERE / "textend_job.py"), str(d), device],
                                   env=env, capture_output=True, text=True, timeout=3600, encoding="utf-8", errors="replace")
                if p.returncode != 0:
                    raise RuntimeError("textend failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                r = json.loads(p.stdout.strip().splitlines()[-1])
                if r.get("device") == "cpu" and device == "cuda":   # HERESY 3532
                    job["gpu"] = heard_on(r, name, job.get("gpu"), "")[0]
                r.setdefault("device", device)
                jobtable.lands()
                Path(out).write_text(json.dumps(r), encoding="utf-8")
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job)   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# HERESY 1025: the artifact inspector. CPU and numpy; cached per take and source.
def inspect_async(name, source="", force=False, cached_only=False):
    audio, tag = source_of(name, source)
    if not audio:
        raise FileNotFoundError(f"{name} has no audio")
    CACHE.mkdir(exist_ok=True)
    out = CACHE / f"{name}{tag}.inspect.json"
    key = "inspect:" + name + tag
    with jobs_lock:
        job = standing(key, force)
        if job:
            return dict(job, name=name)
        if out.is_file() and not force and out.stat().st_mtime >= audio.stat().st_mtime:
            return json.loads(Path(out).read_text(encoding="utf-8"))
        if cached_only:
            raise NotYet("not inspected yet")
        if lost := only_looked():
            return dict(lost, name=name)
        job = {"status": "queued", "started": time.time(), "kind": "inspect"}
        jobs[key] = job

    def work():
        try:
            with cpu:
                job["status"] = "running"
                p = subprocess.run([str(LAB_PY), str(HERE / "inspect_job.py"), str(audio), str(out) + ".part"],
                                   capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
                if p.returncode != 0:
                    raise RuntimeError("inspect failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                jobtable.lands()
                Path(str(out) + ".part").replace(out)
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, str(out) + ".part")   # HERESY 1962: owned as its starter
    return dict(job, name=name)


# ---- HERESY 1054: the chain (Viktor): Post's steps run in order, on Forge, one take at a time, each
# step working on the file the one before made: Debuzz (the YuE2 frame buzz) -> Upscale (optional) ->
# Remaster (always last but for the checks), then the checks on the final file (Artifacts, Spectrum),
# the lyrics on the take, and stems. The page only starts it and watches; closing it stops nothing.
CHAINS = {}


# HERESY 1962 (Viktor 30.10.2026: «на активную работающую ноду можно приделать индикатор прогресса с примерным просчётом ETA… и явная кнопка
# остановки работающего процесса»): what a chain starts is the chain's own. A thread knows its owner ("chain:<take>"), the job threads a chain starts
# inherit it (_spawn), and every process an owned thread starts is kept under it, in a group of its own; Stop ends those groups and the chain stops
# where it stands. A step working inside the lab itself (no process of its own) finishes first.
_TL = jobtable.MINE                                     # .jobs, whom this thread works for: every module of the lab may ask it (3573)
OWNED, STOPS, OWN_LOCK = {}, set(), threading.Lock()
OWN_JOBS = {}                                           # HERESY 3573: the jobs a chain asked for, by its owner: Stop takes the one that waits off the queue
_Popen = subprocess.Popen


class _OwnedPopen(_Popen):
    def __init__(self, *a, **k):
        owner, mine = getattr(_TL, "owner", None), getattr(_TL, "jobs", ())
        if owner in STOPS or any(job_gone(j) for j in mine):   # HERESY 3573: nor for a job stopped
            raise RuntimeError("stopped")
        if owner:
            k.setdefault("start_new_session", True)    # its own group: Stop ends the tool and what it started
        super().__init__(*a, **k)
        if owner or mine:
            with OWN_LOCK:
                if owner:
                    OWNED.setdefault(owner, []).append(self)
                for j in mine:
                    JOB_PROCS.setdefault(id(j), []).append(self)
            for j in mine:                              # stopped in the moment it was being started
                if job_gone(j):
                    _end_processes(j)


subprocess.Popen = _OwnedPopen                        # subprocess.run starts its process through this name


def _begun(key, job, name):
    """A job just begun, as its asker gets it. HERESY 3533 (its check): one already refused (a card too small says so in no time) is said here and let go,
    as a poll would: left in the table, the next ask, with the processor chosen, was answered with the old refusal."""
    with jobs_lock:
        if job.get("status") == "failed" and jobs.get(key) is job:
            jobs.pop(key)
        return dict(job, name=name)


def _spawn(fn, job=None, *parts):
    """A job's thread, owned as the thread that started it is (a chain's steps are the chain's). HERESY 3573: job, the job it works for: its processes are
    ended by the job's Stop, and by that of the job that asked for it; parts, its half-made folder or files: gone when the job ends without its result."""
    owner = getattr(_TL, "owner", None)
    line = getattr(_TL, "jobs", ()) + ((job,) if job is not None else ())
    late = False
    if parts and job is not None:
        with OWN_LOCK:
            JOB_PARTS[id(job)] = parts
    if owner and job is not None:
        with OWN_LOCK:                                  # chain_stop reads them under the same lock: a step begun as the chain stops is stopped too
            OWN_JOBS.setdefault(owner, []).append(job)
            late = owner in STOPS
    if late or any(job_gone(j) for j in line):
        if job is not None:
            job.update(status="failed", error=OFF_QUEUE, cancel=True, quiet=late, ended=time.time())

    def run():
        _TL.owner, _TL.jobs = owner, line
        try:
            fn()
        finally:
            with OWN_LOCK:
                JOB_PROCS.pop(id(job), None)
                JOB_PARTS.pop(id(job), None)
    threading.Thread(target=run, daemon=True).start()


def chain_stop(name):
    """Stop a take's chain where it stands: its steps' processes ended, the step running said stopped, the rest left."""
    with jobs_lock:
        job = CHAINS.get(name)
    if not job or job.get("status") != "running":
        return {"ok": False, "status": job.get("status") if job else "none", "name": name}
    owner = "chain:" + name
    STOPS.add(owner)
    job["stopping"] = True
    with OWN_LOCK:
        procs = [p for p in OWNED.get(owner, []) if p.poll() is None]
        steps = list(OWN_JOBS.get(owner, []))
    with jobs_lock:                                     # HERESY 3573 (A-04): the step that waits for its turn never starts
        for j in steps:                                 # quiet: only the chain waits on them, and it says it itself: the next press starts anew
            if j.get("status") == "queued":
                j.update(status="failed", error=OFF_QUEUE, cancel=True, quiet=True, ended=time.time())
            elif j.get("status") == "running":
                jobtable.stop(j, "cancel", "quiet")
        for k in [k for k, v in jobs.items() if any(v is j for j in steps) and v.get("status") == "failed"]:
            jobs.pop(k, None)
    for p in procs:
        try:
            winx.kill_group(p.pid, 15)                  # HERESY 2924b: os.killpg on Linux as before; Windows has none (AttributeError)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                p.terminate()
            except OSError:
                pass
    return {"ok": True, "ended": len(procs), "name": name}


# each step's pace, the seconds of work for a second of song, the last 20, for the next run's ETA
PACE_FILE = KIT / "user" / "refiner-pace.json"
PACE_LOCK = threading.Lock()


def _pace_key(st):
    k = st.get("step", "")
    return k + ":" + (f"{st.get('plugin', '')}:{st.get('sid', '')}" if k == "plugin" else str(st.get("mode") or ""))


def _pace(key):
    try:
        rates = (json.loads(Path(PACE_FILE).read_text(encoding="utf-8")) or {}).get(key) or []
    except (OSError, ValueError):
        rates = []
    rates = sorted(float(r) for r in rates if isinstance(r, (int, float)) and r > 0)
    return rates[len(rates) // 2] if rates else None


def _pace_put(key, rate):
    with PACE_LOCK:
        try:
            d = json.loads(Path(PACE_FILE).read_text(encoding="utf-8")) or {}
        except (OSError, ValueError):
            d = {}
        d[key] = ((d.get(key) or []) + [round(rate, 4)])[-20:]
        PACE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = PACE_FILE.with_suffix(".part")
        Path(tmp).write_text(json.dumps(d), encoding="utf-8")
        tmp.replace(PACE_FILE)


def _wait(key, timeout=7200):
    t0 = time.time()
    st = getattr(_TL, "step", None)
    if isinstance(st, dict):
        st["key"] = key                                 # HERESY 1962: the job the step waits on, its progress read by /chain
    while True:
        if getattr(_TL, "owner", None) in STOPS:        # HERESY 1962
            raise RuntimeError("stopped")
        with jobs_lock:
            j = jobs.get(key)
        if j is None:                                   # a job that ends well leaves the list
            why = jobs.failed_since(key, t0)            # HERESY 2019 (C4): and a failed one read by someone else leaves it too
            if why is not None:
                raise RuntimeError(why)
            return
        if j.get("status") == "failed":
            e = RuntimeError(j.get("error") or "failed")
            e.busy = j.get("busy")                      # HERESY 3020 (the review): a card step's offer goes up to the chain
            raise e
        if time.time() - t0 > timeout:
            raise RuntimeError("took longer than " + str(timeout // 60) + " minutes")
        time.sleep(2)


def _follow(r, key):
    """A tool's answer: a job to wait for, a failure to say, or the result already made."""
    if isinstance(r, dict) and r.get("status") in ("queued", "running"):
        _wait(key)
    elif isinstance(r, dict) and r.get("status") == "failed":
        e = RuntimeError(r.get("error") or "failed")
        e.busy = r.get("busy")                          # HERESY 3020 (the review): a card step's offer goes up to the chain
        raise e


def _first_file(d, did, fmt=("wav", "flac")):
    man = json.loads(Path(d / "derived" / did / "manifest.json").read_text(encoding="utf-8"))
    files = man.get("files") or []
    pick = next((f for f in files if str(f.get("path", "")).rsplit(".", 1)[-1] in fmt), files[0] if files else None)
    if not pick:
        raise RuntimeError(did + " made no file")
    return pick["path"]


def _link_fits(d, path, lane, what):
    """HERESY 3122: a link's sound keeps the lane's length (within 0.05 s) and its rate, the versions' rule; one that changes either stops the insert."""
    import soundfile as sf
    fi = sf.info(str(d / path))
    secs = fi.frames / fi.samplerate
    if abs(secs - float(lane["seconds"])) >= 0.05 or fi.samplerate != int(lane["rate"]):
        raise RuntimeError(f"{what} gave back {secs:.2f} s at {fi.samplerate} Hz, the lane is {float(lane['seconds']):.2f} s at {int(lane['rate'])} Hz: "
                           "a step that changes the length or the rate cannot be a link of an insert")


INSERT_KEY = "#insert"                                  # HERESY 3122: the DAW's insert, one render on a take at a time, beside its Refiner chain


def daw_insert_async(name, data):
    """HERESY 3122 (DAW Ф1 · 05, Viktor 28–29.11.2026: «самолично ты погонишь DAW ересь»): the Refiner's node chain as an insert on a lane. {set, lane,
    version, links: [{plugin, sid, params, off} | {gate: true, params, off}], label, versions, hw}: the lane's version as the DAW plays it (a render
    of this lane's chain made again from the version it was made from), each link that is not bypassed on it in turn, on the chain runner; the
    last link's sound the lane's new version. Checked against the set before it is queued."""
    rel, lane = str(data.get("set") or ""), str(data.get("lane") or "")
    with jobs_lock:
        busy = CHAINS.get(name + INSERT_KEY)
    if busy and busy.get("status") == "running":       # one render a take: said, never the running one passed off as this one
        raise ValueError(f"an insert renders on this take now (the lane {(busy.get('insert') or {}).get('lane') or '?'}): wait for it or stop it")
    d, info = daw_info(name, rel)
    st = next((s for s in info["strips"] if s["name"] == lane), None)
    if not st:
        raise ValueError(f"{lane or '?'} is not a lane of this set")
    ver = str(data.get("version") or "") or st["path"]
    v = next((x for x in st["versions"] if x["path"] == ver), None)
    if not v:
        raise ValueError(f"{ver} is not a version of {lane}")
    src = (v.get("insert") or {}).get("from") or ver
    if src != st["path"] and not (d / src).is_file():
        raise ValueError("the version this chain was rendered from is not here any more: play another version and render again")
    raw = data.get("links")
    if not isinstance(raw, list) or not raw:
        raise ValueError("an insert's chain is a list of links")
    on = [x for x in raw if isinstance(x, dict) and not x.get("off")]
    if not on:
        raise ValueError("every link is bypassed: nothing to render")
    held = {k: str(p) for k, p in (data.get("versions") or {}).items() if isinstance(k, str)}
    for s in info["strips"]:
        if s["name"] in held and held[s["name"]] not in [x["path"] for x in s["versions"]]:
            raise ValueError(f"{held[s['name']]} is not a version of {s['name']}")
    pipe = [{"step": "lane", "set": info["set"], "lane": lane, "file": src, "origin": st["path"], "title": st.get("title") or lane,
             "label": str(data.get("label") or ""), "versions": {k: p for k, p in held.items() if p.startswith("derived/")},
             "seconds": info["seconds"], "rate": info["rate"]}]
    for x in on:
        pipe.append({"step": "gate", "params": dict(x.get("params") or {})} if x.get("gate") else
                    {"step": "plugin", "plugin": str(x.get("plugin") or ""), "sid": str(x.get("sid") or ""), "params": dict(x.get("params") or {})})
    hw = data.get("hw") if data.get("hw") in ("cpu", "wait") else ""
    return chain_async(name, {"pipeline": pipe, "hw": hw}, key=name + INSERT_KEY)


def daw_insert_state(name):
    """HERESY 3122: the take's insert render as /chain says a chain: its steps, the one running, its final file, its mark."""
    job = CHAINS.get(name + INSERT_KEY)
    if not job:
        return {"status": "none", "name": name}
    return dict(job, name=name, now=time.time(), steps=[dict(s) for s in job.get("steps") or []])


def chain_async(name, spec, key=None):
    d = take_dir(name)
    slot = key or name                                   # HERESY 3122: the DAW's insert runs beside the take's Refiner chain, under a key of its own
    with jobs_lock:
        job = CHAINS.get(slot)
        if job and job["status"] == "running":
            return dict(job, name=name)
        # HERESY 1169 (Viktor 08.10.2026: «перепроверить пайплайн и его логичность. Апскейлер нужен в двух местах - перед
        # разделением на стемы и в конце после ремастера… По дефолту стеммер - four»): the stems come before the remaster,
        # split from the debuzzed (and upscaled) take instead of the raw one after it all, and the remaster mixes them: the
        # preset balances them and the de-esser has a voice of its own. The separators work at 44.1 kHz and the mix dulls
        # the top, so it may be drawn anew at the end, under the remaster's true-peak ceiling
        steps = chain_plan.pipeline(spec, plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)[0]) if spec.get("pipeline") else chain_plan.steps(spec)   # HERESY 1508; 1553: a pipeline
        for st in steps:
            st["status"] = "waiting"
            if st["step"] == "remaster":                 # HERESY 3573: its numbers now, not after the steps before it
                remaster_numbers(st.get("settings") or {}, take_secs(name) or 0.0)
        job = {"status": "running", "started": time.time(), "kind": "chain", "steps": steps, "final": "", "until": spec.get("until") or ""}
        CHAINS[slot] = job
    access_log.trace(f"chain {name}: started, {len(steps)} steps ({' '.join(str(x.get('step') or '?') for x in steps)})")   # HERESY 2103

    hw = spec.get("hw") if spec.get("hw") in ("cpu", "wait") else ""   # HERESY 3020 (the review): the card steps' choice when the cards were busy

    def work():
        src, stems, st = "", "", None
        versions, flow, history = {}, "file", {}         # HERESY 1553: a set's versions made on the way (and each stem's way); what the last step made
        lane, cur, ins, links, at = None, "", None, 0, 0  # HERESY 3122: the DAW's insert: the lane, its version in hand, the insert's mark, its links
        owner = _TL.owner = "chain:" + slot              # HERESY 1962: what its steps start is its own
        _TL.by = "press"                                 # HERESY 3573: a step is asked for once, then waited on (_wait): an old failure of its kind is not its own
        STOPS.discard(owner)
        secs = take_secs(name) or 0.0
        try:
            for st in steps:
                if st is not steps[0] and steps[steps.index(st) - 1].get("status") == "done":
                    prev = steps[steps.index(st) - 1]
                    if prev.get("started") and secs > 0:   # HERESY 1962: the step before, its pace kept
                        _pace_put(_pace_key(prev), (time.time() - prev["started"]) / secs)
                st["status"] = "running"
                st["started"] = time.time()             # HERESY 1962: when it began, and what its kind took before on a song this long
                rate = _pace(_pace_key(st))
                if rate and secs > 0:
                    st["expect"] = round(rate * secs, 1)
                _TL.step = st
                job["current"] = st["step"]
                k = st["step"]
                if k == "lane":                         # HERESY 3122 (DAW Ф1 · 05): one lane of the set, its version in hand; every link works on it alone
                    sm = d / st["set"] / "manifest.json"
                    if not sm.is_file() or json.loads(Path(sm).read_text(encoding="utf-8")).get("kind") != "stems":
                        raise RuntimeError(f"{st['set']} is not a set of stems of this take")
                    fp = (d / st["file"]).resolve()
                    if d.resolve() not in fp.parents or not fp.is_file():
                        raise RuntimeError(f"{st['file']} is not a file of this take")
                    import soundfile as sf
                    fi = sf.info(str(fp))
                    stems, cur, flow, versions = st["set"], st["file"], "lane", dict(st.get("versions") or {})
                    lane = {"name": st["lane"], "title": st.get("title") or st["lane"], "source": st["origin"],
                            "seconds": st.get("seconds") or fi.frames / fi.samplerate, "rate": st.get("rate") or fi.samplerate}
                    links = len(steps) - 1
                    ins = {"id": "ins-" + time.strftime("%Y%m%d-%H%M%S"), "label": st.get("label") or "", "lane": st["lane"], "from": cur, "origin": st["origin"],
                           "of": links, "links": [x.get("label") or ("Digital Gateway" if x["step"] == "gate" else x["step"]) for x in steps[1:]]}
                    job["insert"] = dict(ins)
                    st.pop("started", None)             # no pace of its own: nothing runs
                    st["file"] = cur
                    st["status"] = "done"
                    continue
                if flow == "lane" and k in ("gate", "plugin"):   # HERESY 3122: a link on the lane's version in hand; what it gives, the next one's
                    at += 1
                    mark = dict(ins, link=at, final=at == links)
                    if k == "gate":
                        r = gate_async(name, cur, st.get("params") or {}, insert=mark)
                        _follow(r, f"gate:{name}:{r['id']}")
                        made = [f for f in json.loads(Path(d / "derived" / r["id"] / "manifest.json").read_text(encoding="utf-8")).get("files", [])]
                        what = "the Digital Gateway"
                    else:
                        _p, sp = plugin_kit.find(plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)[0], st["plugin"], st["sid"])
                        what = sp["label"]
                        if sp["input"] == "stems":
                            r = plugin_async(name, st["plugin"], st["sid"], stems, st.get("params") or {}, dict(versions), None, hw=hw,
                                             lane=dict(lane, file=str((d / cur).resolve())), insert=mark)
                        else:
                            r = plugin_async(name, st["plugin"], st["sid"], cur, st.get("params") or {}, None, None, hw=hw, insert=mark)
                        _follow(r, f"plugin:{name}:{r['id']}")
                        made = json.loads(Path(d / "derived" / r["id"] / "manifest.json").read_text(encoding="utf-8")).get("files", [])
                        rawf = d / "derived" / r["id"] / "plugin-state.txt"   # HERESY 3262: a plugin's own state after the render, for the page's link
                        if rawf.is_file():
                            st["raw"] = rawf.read_text(encoding="ascii", errors="replace")[:vst_host.RAW_TEXT_MAX]
                    made = [f for f in made if f.get("kind") not in ("text", "image", "midi")]
                    if not made:
                        raise RuntimeError(f"{what} made no sound: it cannot be a link of an insert")
                    cur = made[0]["path"]
                    _link_fits(d, cur, lane, what)
                    job["final"] = cur
                    st["file"] = cur
                    st["status"] = "done"
                    continue
                if k == "gate":                         # HERESY 1553: the Digital Gateway on the file before
                    r = gate_async(name, src, st.get("params") or {})
                    _follow(r, f"gate:{name}:{r['id']}")
                    src, flow = _first_file(d, r["id"]), "file"
                    job["final"] = src
                    st["file"] = src
                    st["status"] = "done"
                    continue
                if k == "daw":                          # HERESY 1553: the set mixed as the DAW's value says, its versions as made
                    if not stems:
                        raise RuntimeError("the DAW mixes a set of stems: put Stems before it")
                    r = daw_async(name, stems, st.get("mix") or {"schema": daw_mix.SCHEMA, "strips": {}}, dict(st.get("versions") or {}, **versions), False)   # 1561: the DAW's own, then the chain's
                    _follow(r, f"daw:{name}:{r['id']}")
                    src, flow = _first_file(d, r["id"]), "file"
                    job["final"] = src
                    st["file"] = src
                    st["status"] = "done"
                    continue
                if k == "plugin":                       # HERESY 1553: a built-in step or the user's, on a file or on the set
                    _p, sp = plugin_kit.find(plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)[0], st["plugin"], st["sid"])
                    on = stems if sp["input"] == "stems" else src
                    if sp["input"] == "stems" and not stems:
                        raise RuntimeError(sp["label"] + " works on a set of stems: put Stems before it")
                    stem = st.get("stem") or ""
                    if stem:                            # one stem of the set: its last version in, the stem's new version out
                        smf = [x for x in json.loads(Path(d / stems / "manifest.json").read_text(encoding="utf-8")).get("files", []) if x["name"] == stem]
                        if not smf:
                            raise RuntimeError(f"the set has no stem {stem}: split it as a profile of this step asks")
                        on = versions.get(stem) or f"{stems}/{smf[0]['file']}"
                    r = plugin_async(name, st["plugin"], st["sid"], on, st.get("params") or {}, dict(versions), history, hw=hw)   # HERESY 3020
                    _follow(r, f"plugin:{name}:{r['id']}")
                    man = json.loads(Path(d / "derived" / r["id"] / "manifest.json").read_text(encoding="utf-8"))
                    made = [f for f in man.get("files", []) if f.get("kind") not in ("text", "image")]
                    if made and stem:
                        versions[stem] = made[0]["path"]
                        history.setdefault(stem, []).append(made[0]["path"])
                        st["file"] = made[0]["path"]
                    elif made and all(f.get("source") for f in made):   # versions of the set's stems
                        for f in made:
                            stem = next((x["name"] for x in json.loads(Path(d / stems / "manifest.json").read_text(encoding="utf-8")).get("files", [])
                                         if f"{stems}/{x['file']}" == f["source"]), None)
                            if stem:
                                versions[stem] = f["path"]
                                history.setdefault(stem, []).append(f["path"])
                        st["file"] = "derived/" + r["id"]
                    elif made:
                        src, flow = made[0]["path"], "file"
                        job["final"] = src
                        st["file"] = src
                    st["status"] = "done"
                    continue
                if k == "debuzz":
                    r = debuzz_async(name, src, st["strength"], spec.get("period") or 1920, spec.get("rate") or 48000)
                    _follow(r, f"debuzz:{name}:{r['id']}")
                    src = _first_file(d, r["id"])
                elif k == "upscale":
                    ceiling = None
                    if st.get("end"):                   # the remaster's true-peak ceiling holds after the new top
                        rm = next(x for x in steps if x["step"] == "remaster")["settings"]
                        ceiling = float(rm.get("tp", -1)) if rm.get("loudnorm", True) else None
                    r = upscale_async(name, st["mode"], src, 1, True, ceiling, hw=hw)   # HERESY 3020 (the review): the same choice
                    _follow(r, f"upscale:{name}:{r['id']}")
                    src = _first_file(d, r["id"])
                    if st.get("end"):
                        job["final"] = src
                elif k == "stems" and st.get("set"):     # HERESY 1553: a set the take has, as it is
                    sm = d / st["set"] / "manifest.json"
                    if not sm.is_file() or json.loads(Path(sm).read_text(encoding="utf-8")).get("kind") != "stems":
                        raise RuntimeError(f"{st['set']} is not a set of stems of this take")
                    stems = st["set"]
                    st["file"] = stems
                    versions, flow, history = {}, "stems", {}
                elif k == "stems":                      # from the file before, the take when nothing came before
                    r = stems_async(name, st["mode"], src, hw=hw, engines=st.get("engines") or "")   # HERESY 3020 (the review); 3085: its engines
                    _follow(r, f"stems:{name}:{st['mode']}" + stem_engines.suffix(stem_engines.parse(st.get("engines") or "", st["mode"])) + (f":{src}" if src else ""))
                    stems = "derived/" + r["id"]
                    st["file"] = stems
                    versions, flow, history = {}, "stems", {}
                elif k == "remaster":
                    on_stems = bool(stems) and (flow == "stems" or not spec.get("pipeline"))   # HERESY 1553: after a mix, the mix
                    cfg = dict(st["settings"], source=stems if on_stems else src)
                    if on_stems and versions:
                        cfg["versions"] = dict(versions)
                    if not on_stems:                    # a single file has no voice of its own to de-ess
                        cfg["deess"] = False
                    r = remaster_async(name, json.dumps(cfg))
                    _follow(r, f"remaster:{name}:{r['id']}")
                    src = _first_file(d, r["id"])
                    job["final"] = src
                    flow = "file"
                elif k == "inspect":
                    _follow(inspect_async(name, src), "inspect:" + name + source_of(name, src)[1])
                elif k == "spectrum":
                    _follow(spectrum_async(name, src), "spectrum:" + name + source_of(name, src)[1])
                elif k == "gloss":                      # the words are the take's: heard on the take itself
                    _follow(gloss_async(name), name)
                st["status"] = "done"
                if k in ("debuzz", "upscale", "remaster"):
                    st["file"] = src
                    flow = "file"
            if steps and steps[-1].get("status") == "done" and steps[-1].get("started") and secs > 0:
                _pace_put(_pace_key(steps[-1]), (time.time() - steps[-1]["started"]) / secs)   # HERESY 1962
            job.update(status="done", ended=time.time(), current="")
        except Exception as e:                          # said on the step that failed; what was made stays
            if owner in STOPS or str(e) in (STOPPED, OFF_QUEUE):   # HERESY 1962: stopped by hand, not failed; 3573: or its step was, from the strip or the queue
                if st is not None:
                    st.update(status="stopped")
                job.update(status="stopped", ended=time.time(), current="")
            else:
                if st is not None:
                    st.update(status="failed", error=str(e))
                job.update(status="failed", error=f"{st['step'] if st else 'chain'}: {e}", ended=time.time())
                if getattr(e, "busy", None):            # HERESY 3020 (the review): a card step refused: its offer, for the page's dialog
                    job["busy"] = e.busy
        finally:
            STOPS.discard(owner)
            with OWN_LOCK:
                OWNED.pop(owner, None)
                OWN_JOBS.pop(owner, None)
            job.pop("stopping", None)
            access_log.trace(f"chain {name}: {job.get('status')} after {time.time() - job['started']:.1f} s" +   # HERESY 2103
                             (f": {job.get('error')}" if job.get("status") == "failed" else ""))
    _spawn(work)
    return dict(job, name=name)


# HERESY 1562: one chain on many takes, one after another; the take in hand finishes when stopped, the rest are skipped
BATCH = {"status": "none"}
BATCH_LOCK = threading.Lock()
MAX_BATCH = 500
# HERESY 3074 (the Refiner's batch did not pass the card choice to its ways as a single way does since 3020's review, and a way refused by busy cards
# ended failed with no offer, the next takes failing the same way one after another): the batch's hw (cpu, wait) goes to every way; a way refused
# carries its offer (the item's busy, as a single way's), and the batch stops there, the refused take and those after it kept in "left" with the
# offer in the batch's own busy, for the page to ask once; POST /chain/batch/again {hw} runs what is left, the same way, with the choice.
BATCH_ONE = {"spec": None}                              # the way of the last batch, as sent (its takes and its card choice apart)


def batch_async(spec):
    names = list(dict.fromkeys(str(n) for n in (spec.get("names") or []) if isinstance(n, str) and n))[:MAX_BATCH]
    if not names:
        raise ValueError("no takes to refine")
    for n in names:
        if not take_dir(n).is_dir():
            raise ValueError(f"{n} is not a take here")
    hw = spec.get("hw") if spec.get("hw") in ("cpu", "wait") else ""   # HERESY 3074: the card choice, for every way of the batch
    one = {k: v for k, v in spec.items() if k not in ("names", "name", "hw")}
    if one.get("pipeline"):                             # the chain checked once, before the first take
        chain_plan.pipeline(one, plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)[0])
    else:
        chain_plan.steps(one)
    with BATCH_LOCK:
        if BATCH.get("status") == "running":
            return dict(BATCH)
        BATCH.clear()
        BATCH.update(kind="batch", id="batch-" + time.strftime("%Y%m%d-%H%M%S"), status="running", started=time.time(), stop=False,
                     profile=str(spec.get("profile") or ""), hw=hw, items=[{"name": n, "status": "waiting"} for n in names])
        BATCH_ONE["spec"] = one

    def work():
        held = None                                     # HERESY 3074: the way refused by busy cards: the batch stops there
        for it in BATCH["items"]:
            if BATCH.get("stop") or held:
                it["status"] = "skipped"
                if held:
                    it["why"] = "cards"
                continue
            it.update(status="running", started=time.time())
            try:
                chain_async(it["name"], dict(one, name=it["name"], hw=hw))
                while True:
                    j = CHAINS.get(it["name"]) or {}
                    if j.get("status") in ("done", "failed", "stopped"):   # HERESY 1962: stopped by hand too
                        break
                    time.sleep(BATCH_LOOK_S)
                it.update(status=j["status"], final=j.get("final", ""), error=j.get("error", ""))
                if j.get("status") == "failed" and j.get("busy"):   # HERESY 3074: its offer, as a single way's; the batch asks once
                    it["busy"] = held = j["busy"]
            except Exception as e:                      # said on its take; the rest go on
                it.update(status="failed", error=str(e))
            it["ended"] = time.time()
        if held:
            BATCH.update(busy=held, left=[x["name"] for x in BATCH["items"] if x.get("busy") or x.get("why") == "cards"])
        BATCH.update(status="stopped" if BATCH.get("stop") or held else "done", ended=time.time())
    _spawn(work)                                        # HERESY 1962: owned as its starter
    return dict(BATCH)


BATCH_LOOK_S = 2                                        # how often the batch looks at its way in hand


def batch_again(spec):
    """HERESY 3074: POST /chain/batch/again {hw}: the takes the last batch left when the cards were busy (the refused one first), the same way as sent,
    with the card choice the page asked (cpu or wait): a batch of its own. Refused when none is left or a batch runs."""
    hw = spec.get("hw")
    if hw not in ("cpu", "wait"):
        raise ValueError("hw: cpu or wait")
    with BATCH_LOCK:
        if BATCH.get("status") == "running":
            raise ValueError("a batch runs now")
        left, one = list(BATCH.get("left") or []), BATCH_ONE["spec"]
    if not left or one is None:
        raise ValueError("no batch waits for an answer about the cards")
    return batch_async(dict(one, names=left, hw=hw))


# HERESY 1120: artwork for a take (art_job.py, Viktor 02.10.2026: «просто иконка в плеере, в карточке и в mp3»): a
# small language model writes a picture prompt from the take's style and words, a painter draws it. One at a time with
# the other heavy jobs, on a card the guard gives, each painter its room at the peak with the prompter before it and its
# Python (.venv-art). HERESY 1800: the painters before Qwen-Image (an SDXL fine-tune, Krea 2 Muse) left in 1405 and 1428,
# their rooms with them (HERESY.md keeps the numbers)
ART_NEED = {}                                       # the Qwen painters' (below)
# HERESY 1405: a card too small for the painter whole: its blocks stream from RAM (artist.STREAM_NEED, with its text encoder and the prompt
# writer moving to the CPU when the card has no room for them), a little room over the streamed peak
ART_STREAM_NEED = dict(artist.STREAM_NEED)          # HERESY 1428: the Qwen painters' streamed peaks (artist.py)
ART_PY = Path(os.environ.get("LAB_ART_PY") or winx.venv_python(HERE.parent, ".venv-art"))   # HERESY 2934: Scripts\python.exe on Windows


ART_NEED.update({k: v[1] for k, v in artist.QWEN.items()})   # HERESY 1338: the Qwen painters paint a take's artwork too (artist.py's peaks)


def art_here(asked):
    """HERESY 1338: the painter asked for as it can paint here ("" when it cannot): a key of ART_NEED whose files are here, a
    fine-tune of Qwen-Image 2512 as «qwen2512-fp8:FILE»."""
    k, _, model = str(asked or "").strip().partition(":")
    k = k.lower()
    if k not in ART_NEED:
        return ""
    if k.startswith("qwen"):
        if not artist.qwen_ready(k) or (model not in artist.qwen_models() if k == "qwen2512-fp8" else bool(model)):
            return ""
        return k + (":" + model if model else "")
    return ""


def art_painter(asked=None):
    """HERESY 1167: the painter for an artwork: the one asked for, else the user's setting (yue2.artPainter), else by the
    cards (art_by_cards). HERESY 1338: a Qwen painter (a fine-tune as «qwen2512-fp8:FILE»), the only kind since 1428 (SDXL left
    in 1405, Krea 2 in 1428); one whose files are not here gives way to the cards' choice."""
    p = art_here(asked)
    if not p:
        try:
            p = art_here(json.loads(Path(KIT / "user/settings.json").read_text(encoding="utf-8")).get("keys", {}).get("yue2.artPainter"))
        except (OSError, ValueError, AttributeError):
            p = ""
    if p:
        return p
    return art_by_cards()


def art_by_cards():
    """HERESY 1423 (Viktor 13.10.2026: «ставь на обложки 2512… для 24GB+ имеем 2512 а для менее жирных оставляем Krea 2 Muse?»): the
    painter by the cards the lab's jobs may take: Qwen-Image 2512 where one holds it whole (Q6 from 20 GB, Q4 from 15.5 GB: it follows
    the prompt best and letters a title), else Q4 streamed from RAM on a smaller card (HERESY 1428: Krea 2 Muse, the smaller cards'
    painter before, gone); "" when its files are not here. Measured on an RTX 3090 (13.10.2026, the prompt writer and the critic
    included): Q6 131 s, Q4 125 s a cover: Q4 is no quicker than Q6 (the painting is compute, not memory)."""
    try:
        cards = training.gpus()
        roles = gpu_roles.load(KIT, cards)
        lim = {int(k): int(v) for k, v in (roles.get("limits") or {}).items()}
        mine = [c for c in cards if c["index"] in (roles.get("jobs") or [c["index"]])]
        room = max((min(c.get("total_mb", 0), lim.get(c["index"], 10 ** 9)) for c in mine), default=0)
    except Exception:
        room = 0
    for k in ("qwen2512-q6", "qwen2512-q4"):
        if room >= ART_NEED.get(k, 10 ** 9) and art_here(k):
            return k
    return art_here("qwen2512-q4") or ""               # HERESY 1428: Krea 2 gone; a smaller card streams Q4 from RAM (art_async)


def art_info(name):
    """The take's artwork as the page and the API see it, or None."""
    d = take_dir(name)
    f = d / "artwork.jpg"
    if not f.is_file():
        return None
    meta = {}
    try:
        meta = json.loads(Path(d / "artwork.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return dict(meta, name=name, url="/lab/art?name=" + urllib.parse.quote(name) + "&v=" + str(int(f.stat().st_mtime)))


def refined():
    """HERESY 1132: every take something was made from in the Refiner (a manifest under derived/), with the time of
    the newest one; the ones running now count as now."""
    out = {}
    for f in OUTPUTS.glob("*/derived/*/manifest.json"):
        if f.parent.name.startswith(autoeq.HEAD):        # HERESY 3476
            continue
        name, t = f.parents[2].name, int(f.stat().st_mtime)
        if t > out.get(name, 0):
            out[name] = t
    with jobs_lock:
        for k, v in jobs.items():
            kind, _, rest = k.partition(":")
            if kind in ("stems", "remaster", "upscale", "debuzz", "gate") and v.get("status") in ("queued", "running"):   # 1547
                out[rest.split(":")[0]] = int(time.time())
    return {"refined": out}


ART_SEEN = {}                                    # name -> (artwork.json's time, its "seen", its credit), read again only when it changes


def art_credit(meta):
    """HERESY 1166: a picture someone made (a photograph from Wikimedia Commons, not drawn here): its credit line and its
    page, for the overlay; a drawn picture has none."""
    text = str(meta.get("credit") or "").strip()
    return {"text": text, "url": str(meta.get("page") or "")} if text else None


def art_copy(src, dst, why):
    """HERESY 1162: one take's picture given to another (a regenerated take, the other letter of an A/B pair), with what
    it was drawn from; never over a picture the other has."""
    if not (src / "artwork.jpg").is_file() or (dst / "artwork.jpg").is_file() or not dst.is_dir():
        return False
    shutil.copy2(src / "artwork.jpg", dst / "artwork.jpg")
    try:
        meta = json.loads(Path(src / "artwork.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    meta.update(copied_from=src.name, why=why)
    Path(dst / "artwork.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def art_pair(name):
    """HERESY 1162 (Viktor: «Для A/B семплов зачем нам мучиться с двумя картинками?»): the other letter's takes of an A/B
    pair (a title ending -a or -b), whichever of them there are."""
    try:
        title = json.loads(Path(OUTPUTS / name / "meta.json").read_text(encoding="utf-8")).get("title") or ""
    except (OSError, ValueError):
        return []
    m = re.match(r"^(.*)-([ab])$", title)
    if not m:
        return []
    other = m.group(1) + "-" + ("b" if m.group(2) == "a" else "a")
    out = []
    for f in OUTPUTS.glob("*/meta.json"):
        try:
            if json.loads(Path(f).read_text(encoding="utf-8")).get("title") == other:
                out.append(f.parent)
        except (OSError, ValueError):
            pass
    return out


_ARTS = {"lock": threading.Lock(), "at": 0.0, "val": None}   # HERESY 2669: one /arts for everyone waiting, kept 4 s


def arts_shared(fresh=False, ttl=4.0):
    """HERESY 2669: arts() computed once for every caller waiting on it and kept ttl seconds; fresh=True (a page that has just drawn or removed
    a cover) computes it anew."""
    with _ARTS["lock"]:
        if not fresh and _ARTS["val"] is not None and time.time() - _ARTS["at"] < ttl:
            return _ARTS["val"]
        v = arts()
        _ARTS["val"], _ARTS["at"] = v, time.time()
        return v


def arts():
    """Every take that has artwork: name -> the file's key (the page's cache key; HERESY 2139: the start of its SHA-256, was its time, so a
    cover is kept a year under it and a cover drawn anew has a new one at once). HERESY 1156: and "unseen", the
    pictures whose named subject the critic did not find in any try (the painter does not know it: a guess, which the
    page says, so a violin is not taken for a morin khuur). HERESY 1166: and "credits", the pictures someone made."""
    out, unseen, credits = {}, [], {}
    # HERESY 2730 (the resource audit of 18.11.2026, R5: 680 ms of the lab a question on average, every 20 s a window): a stat a take, not
    # pathlib's glob (a third of its time)
    for e in os.scandir(OUTPUTS) if OUTPUTS.is_dir() else []:
        if not os.path.isfile(os.path.join(e.path, "artwork.jpg")):
            continue
        f, name = Path(e.path) / "artwork.jpg", e.name
        try:
            out[name] = byte_ranges.key(f)               # HERESY 2139: read once for each size and time, then remembered
        except OSError:                                  # taken off between the listing and the read: no artwork
            continue
        meta = f.parent / "artwork.json"
        try:
            t = meta.stat().st_mtime
        except OSError:
            continue
        if ART_SEEN.get(name, (None,))[0] != t:
            try:
                m = json.loads(Path(meta).read_text(encoding="utf-8"))
                ART_SEEN[name] = (t, m.get("seen"), art_credit(m))
            except (OSError, ValueError):
                ART_SEEN[name] = (t, None, None)
        if ART_SEEN[name][1] is False:
            unseen.append(name)
        if ART_SEEN[name][2]:
            credits[name] = ART_SEEN[name][2]
    with jobs_lock:
        running = [k.split(":", 1)[1] for k, v in jobs.items() if k.startswith("art:") and v.get("status") in ("queued", "running")]
    return {"arts": out, "unseen": unseen, "running": running, "credits": credits}


def art_refusal(painter, table=None, where="choose it in Engine → Artwork"):
    """HERESY 1297 (Viktor 10.10.2026: «сообщение о том, что модель выбранная не потянет на этом железе, не видно»): why no card
    here can hold this painter at all (its whole memory, or its VRAM limit from Engine → GPUs), with the numbers and the painter
    that would fit; "" when one can, or when the cards cannot be read (the guard then says why, as before). table: the painters'
    rooms in MiB (the take's artwork: ART_NEED, the prompt writer before the painter; the Artist room: its own); where: how the
    painter that fits is chosen there."""
    table = table or ART_NEED
    cards = training.gpus()
    if isinstance(cards, dict) and winx.no_card(cards.get("error")):   # HERESY 3534: it waited three hours here and then failed
        return str(cards_busy.no_card("The Artist"))
    if not isinstance(cards, list) or not cards or painter not in table:
        return ""
    lim = {int(k): int(v) for k, v in (gpu_roles.load(KIT, cards).get("limits") or {}).items()}
    room = max(min(c.get("total_mb", 0), lim.get(c["index"], 10 ** 9)) for c in cards)
    need = table[painter]
    if room >= need:
        return ""
    if table is ART_NEED and ART_STREAM_NEED.get(painter, 10 ** 9) <= room:   # HERESY 1405: it streams from RAM there
        return ""
    fits = [p for p in ("qwen2512-q4",) if p != painter and p in table and (table[p] <= room or ART_STREAM_NEED.get(p, 10 ** 9) <= room) and art_here(p)]
    names = {"qwen2512-q4": "Qwen-Image 2512 Q4",   # 1338; 1428: Krea 2 gone
             "qwen2512-q6": "Qwen-Image 2512 Q6", "qwen2512-fp8": "Qwen-Image 2512 fp8", "qwen21": "Qwen-Image 2.1", "qwen21-fp8": "Qwen-Image 2.1 fp8"}
    return (f"{names.get(painter, painter)} needs about {need / 1024:.1f} GB of VRAM (its peak with a margin), and the biggest card here "
            f"has {room / 1024:.1f} GB" + (" under its limit (Engine → GPUs)" if lim else "") + ": " +
            (f"{names[fits[0]]} fits: {where}" if fits else
             "no painter fits on this machine yet: Qwen-Image 2512 Q4 wants a card of 5 GB, its blocks streamed from RAM (and about 31 GB of RAM)"))


def art_async(name, again=False, seed=None, painter=None):
    d = take_dir(name)
    key = f"art:{name}"
    painter = art_painter(painter)                   # HERESY 1167; 1338: a fine-tune of Qwen as «qwen2512-fp8:FILE»
    if not painter:                                  # HERESY 1428: no Qwen painter's files here
        raise ValueError("no painter for the artwork here: Qwen-Image 2512 goes into " + paths.ARTIST + "/ (Engine → Models and LoRAs → Qwen painters)")
    need = ART_NEED[painter.partition(":")[0]]
    stream = False                                   # HERESY 1405: no card here has the room whole: its blocks stream from RAM
    try:
        cards = training.gpus()
        roles = gpu_roles.load(KIT, cards)
        lim = {int(k): int(v) for k, v in (roles.get("limits") or {}).items()}
        mine = [c for c in cards if c["index"] in (roles.get("jobs") or [c["index"]])]   # the cards the lab's jobs may take
        room = max((min(c.get("total_mb", 0), lim.get(c["index"], 10 ** 9)) for c in mine), default=0)
        if room < need and ART_STREAM_NEED.get(painter.partition(":")[0], 10 ** 9) <= room:
            need, stream = ART_STREAM_NEED[painter.partition(":")[0]], True
    except Exception as e:                           # HERESY 1430: the cards unread: asked as a painter whole, and said
        print(f"[lab] artwork for {name}: the cards could not be read ({e}); asked as a painter whole", file=sys.stderr, flush=True)
    live = jobs.get(key)                             # HERESY 1297: refused at once, and only asked for a new job
    refuse = "" if live and live.get("status") in ("queued", "running") else art_refusal(painter.partition(":")[0])
    with jobs_lock:
        job = standing(key, again)
        if job:
            return dict(job, name=name)
        if not again and (d / "artwork.jpg").is_file():
            return art_info(name)
        if not again:                                # HERESY 1162: the pair's other letter has one: it is this one's too
            for sib in art_pair(name):
                if art_copy(sib, d, "the other letter of its A/B pair"):
                    return art_info(name)
        if lost := only_looked():
            return dict(lost, name=name)
        if refuse:                                   # HERESY 1297: rather than three hours in the queue
            act_say(f"{ACT_SAY['art']} · {name} · {refuse}")
            raise ValueError(refuse)
        job = {"status": "queued", "started": time.time(), "kind": "art"}
        jobs[key] = job

    def work():
        try:
            while True:                                # HERESY 1167: it waits in the queue for a card, then for its turn
                wait_card(job, need, f"{ACT_SAY['art']} · {name}")
                with turn(job):
                    try:
                        gpu, free = free_gpu(need)           # asked again now that its turn has come
                    except RuntimeError:
                        job["status"] = "queued"             # the card was taken meanwhile: back to waiting for one
                        continue
                    job["status"] = "running"
                    job.pop("waiting", None)
                    job["gpu"] = gpu
                    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu), CUDA_DEVICE_ORDER="PCI_BUS_ID", ART_PAINTER=painter.partition(":")[0],
                               ART_MODEL=painter.partition(":")[2], ART_STREAM="1" if stream else "")   # HERESY 1338; 1405
                    tmp = d / "artwork.part.jpg"
                    py = ART_PY                              # HERESY 1405: SDXL (the lab's own Python) gone
                    p = subprocess.run([str(py), str(HERE / "art_job.py"), str(d), str(tmp), str(seed if seed is not None else "")],
                                       env=env, capture_output=True, text=True, timeout=1200, encoding="utf-8", errors="replace")
                    if p.returncode != 0:
                        raise RuntimeError("no artwork: " + failwords.cause(p.stderr, "no output", code=p.returncode))
                    r = json.loads(p.stdout.strip().splitlines()[-1])
                break
            r.update(gpu=gpu, created=time.strftime("%Y-%m-%d %H:%M"))
            jobtable.lands()                            # HERESY 3573: before the picture there is put aside
            if (d / "artwork.jpg").is_file():           # HERESY 1169 · 1235 (Viktor 08.10.2026: «перепроверь, или мы не удаляем старые картинки с редженом новых»): the picture a redraw replaces is kept beside the take, as Remove keeps one
                keep = d / "artwork-removed"
                keep.mkdir(exist_ok=True)
                stamp, k = time.strftime("%Y%m%d-%H%M%S"), 2
                while (keep / f"{stamp}.jpg").exists():           # HERESY 2011 (C11): two cover changes within one second keep both
                    stamp, k = time.strftime("%Y%m%d-%H%M%S") + f"-{k}", k + 1
                (d / "artwork.jpg").replace(keep / f"{stamp}.jpg")
                if (d / "artwork.json").is_file():
                    (d / "artwork.json").replace(keep / f"{stamp}.json")
            Path(d / "artwork.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(d / "artwork.jpg")
            for sib in art_pair(name):                 # HERESY 1162: the pair's other letter gets it too, when it has none
                art_copy(d, sib, "the other letter of its A/B pair")
            took = sum((r.get("took") or {}).values())
            act_say(f"artwork ({r.get('painter') or painter}) · {name} · done in {took:.0f} s on {proc_name(gpu)}" +
                    ("" if r.get("seen") is None else f" · the critic {'found' if r['seen'] else 'did not find'} its subject"
                     f" in {len(r.get('tries') or [])} picture(s)") + (f" · {r['why']}" if r.get("why") else ""))
            with jobs_lock:
                jobs.pop(key, None)
        except Exception as e:
            job_failed(job, e)
    _spawn(work, job, d / "artwork.part.jpg")   # HERESY 1962: owned as its starter
    return dict(job, name=name)


def art_remove(name):
    """HERESY 1156 (Viktor: «В меню мыши Remove current Artwork»): the take's picture taken off it, kept beside the take
    (artwork-removed/TIME.jpg with its .json), never deleted here: one taken off by a slip comes back by hand. The MP3s
    made with it as their cover go (the server's cache, made again on the next download): a cover that is gone would
    otherwise stay inside them, as the server makes an MP3 again only for a newer picture."""
    d = take_dir(name)
    with jobs_lock:
        job = jobs.get(f"art:{name}")
        if job and job.get("status") in ("queued", "running"):
            return {"error": "its picture is being drawn: take it off when it is done"}
    f = d / "artwork.jpg"
    if not f.is_file():
        return {"error": "this take has no artwork"}
    keep = d / "artwork-removed"
    keep.mkdir(exist_ok=True)
    stamp, k = time.strftime("%Y%m%d-%H%M%S"), 2
    while (keep / f"{stamp}.jpg").exists():           # HERESY 2011 (C11): two cover changes within one second keep both
        stamp, k = time.strftime("%Y%m%d-%H%M%S") + f"-{k}", k + 1
    f.replace(keep / f"{stamp}.jpg")
    if (d / "artwork.json").is_file():
        (d / "artwork.json").replace(keep / f"{stamp}.json")
    for mp3 in d.glob("audio-*k.mp3"):
        mp3.unlink(missing_ok=True)
    ART_SEEN.pop(name, None)
    return {"removed": name, "kept": f"artwork-removed/{stamp}.jpg"}


def art_to_namesakes(name, names, replace):
    """HERESY 1425 (Viktor 13.10.2026: «В Библиотекаре на треке с обложкой можно опцию "Скопировать обложку в одноимённые семплы"?»): the
    take's cover given to the takes the page found of its name; one with a cover of its own skipped, or (replace) its own taken off and kept
    beside it as «Remove current artwork» keeps it; never a frozen one (its workspace frozen), nor one whose picture is being drawn."""
    src = take_dir(name)
    if not (src / "artwork.jpg").is_file():
        raise ValueError("this take has no cover")
    frozen = collection.frozen_takes(collection.load(config_dir())) or set()
    done, skipped = [], []
    for n in [str(x) for x in names or []][:200]:
        d = take_dir(n)
        if n == name or not d.is_dir() or n in frozen:
            continue
        if (d / "artwork.jpg").is_file():
            if not replace or art_remove(n).get("error"):
                skipped.append(n)
                continue
        if art_copy(src, d, "copied from its namesake"):
            for mp3 in d.glob("audio-*k.mp3"):                 # the MP3s made with no cover, or the old one, made again
                mp3.unlink(missing_ok=True)
            ART_SEEN.pop(n, None)
            done.append(n)
    act_say(f"the cover of {name} copied to {len(done)} of its namesakes" + (f", {len(skipped)} kept their own" if skipped else ""))
    return {"copied": done, "skipped": skipped}


def api_ctx():
    """What the API reaches of the lab (HERESY 1116); HERESY 1156: built once more at the start, to resume its filings."""
    return {"collection": collection, "outputs": OUTPUTS, "config_dir": config_dir, "gpu_guard": gpu_guard,
            "rpp": rpp, "kit": KIT, "cache": CACHE, "art": {"info": art_info, "draw": art_async},
            "refine": {"stems": stems_async, "debuzz": debuzz_async, "remaster": remaster_async, "upscale": upscale_async,
                       "gloss": gloss_async, "derived": derived_list},
            "eqb": {"make": eqb_async, "many": eqb_many, "list": eqb_list, "wish": eqb_wish,
                    "delete": lambda n, i: eqb_move(n, i, derived_trash.delete), "restore": lambda n, i: eqb_move(n, i, derived_trash.restore), "check": lambda p: autoeq.preset_of(p, eqb_presets())},   # HERESY 3476
            "daw_return": {"lanes": daw_lanes, "version": daw_version, "on": daw_next, "off": daw_return.OFF}}   # DAW Ф5 · 07, dark unless its switch is on


# HERESY 1157 (Viktor 03.10.2026: «SDXL рисовалка не идёт в системный лог. Перепроверь логирование всех GPU активностей»;
# «Зелёную точку в баре анимируй всегда, когда идёт GPU активность в студии, и тултипом при наведении running jobs
# status»): every job of the lab and every training run, as it waits, starts, ends or fails, in a log of its own the page
# merges into its Server log (the engine's log is the engine's stderr: the lab's work never reached it), and what runs
# now, for the bar's lamp. GET /activity?since=SEQ
ACT = {"seq": 0, "lines": collections.deque(maxlen=400), "seen": {}}
ACT_LOCK = threading.Lock()
ACT_SAY = {"art": "artwork", "stems": "stems (BS-Roformer, htdemucs)", "midi": "sound to MIDI (MuScriptor)", "video": "the Videographer (animatic, clip)", "remaster": "remaster", "upscale": "upscale (UniverSR)",
           "debuzz": "debuzz", "gate": "digital gateway", "timing": "lyrics timing (Whisper)", "textend": "lyrics check (Whisper)", "spectrum": "spectrum",
           "inspect": "inspection", "train": "LoRA training", "listen": "listener (Omni)", "artist": "the Artist"}
ACT_SAY["backing"] = "a voice over a backing"   # HERESY 2677
ACT_SAY["eqb"] = "the equalized version B"   # HERESY 3476
ACT_SAY["voice"] = "a voice looked for in an instrumental (BS-Roformer)"   # HERESY 3530
ACT_SAY["decode256"] = "the 256 decode (U1 → D256-W)"   # HERESY 3421
ACT_SAY["midiexport"] = "MIDI export (MuScriptor)"   # HERESY 2913: the stage it is at in its label
# HERESY 3573 (A-126): the kinds that were shown by their key, «ab aa5ef0…», «plugin», a take's bare name for the lyrics check
ACT_SAY.update(ab="First and second", gloss="lyrics check (Whisper)", plugin="a step of the Refiner", daw="DAW mix", bounce="Bounce in place",
               orchestra="the MIDI orchestra", midilanes="MIDI lanes", arrangement="a voice over an arrangement")
if reader:
    ACT_SAY.update(reader.ACT_SAY)                   # HERESY 2241: «the Reader» in the strip above the player


def job_says(key, job=None):
    """HERESY 3573: a job of the table as a person reads it, (its kind, what it does, whose it is): the one place the strip, the queue, the log and the
    busy cards' words take it from (lab/test_job_names_3573.py walks every kind there is)."""
    job = job or {}
    kind, colon, rest = str(key).partition(":")
    if str(key).startswith("ab "):                    # HERESY 2281: two to four sounds against the first: their names, never the pair's hash
        return "ab", ACT_SAY["ab"], str(job.get("says") or "")
    if not colon:                                     # the lyrics check's key is the take itself (its file after a dot)
        kind, rest = "gloss", str(job.get("says") or key)
    if kind not in ACT_SAY:
        return kind, ACT_SAY.get(job.get("kind"), kind), rest.split(":")[0]
    if kind == "artist":                              # a run is known by what it paints, not by its id
        if not job.get("says"):
            try:
                job["says"] = " ".join(str((artist.read(artist.run_dir(rest)) or {}).get("prompt") or "").split())[:60]
            except (OSError, ValueError, KeyError, AttributeError):
                pass
        return kind, ACT_SAY[kind], str(job.get("says") or "")
    if kind == "reader" and job.get("label"):         # its label is its title already
        return kind, ACT_SAY[kind], ""
    if kind == "timing" and rest.startswith("rec-"):  # a recording's (Match sections), known by its hash alone
        return kind, ACT_SAY[kind], ""
    what = ACT_SAY.get(job.get("kind"), ACT_SAY[kind]) if kind == "daw" else ACT_SAY[kind]   # a bounce is a job of the DAW's too
    return kind, what, rest.split(":")[0]


ACT_FILE = KIT / "tmp" / "lab-activity.jsonl"   # HERESY 2652: the activity log lives on past a restart of the lab


def _act_load():
    """The last 400 lines of the activity log on disk, their numbers kept: the rooms' tabs keep their days after a restart."""
    try:
        rows = ACT_FILE.read_text(encoding="utf-8").splitlines()[-400:]
    except OSError:
        return
    for row in rows:
        try:
            r = json.loads(row)
            ACT["lines"].append([int(r["seq"]), time.strftime("%H:%M:%S", time.localtime(float(r["t"]))) + " " + str(r["text"])])
            ACT["seq"] = max(ACT["seq"], int(r["seq"]))
        except (ValueError, KeyError, TypeError):
            continue


def act_say(text):
    with ACT_LOCK:
        ACT["seq"] += 1
        ACT["lines"].append([ACT["seq"], time.strftime("%H:%M:%S") + " " + text])
        try:                                          # HERESY 2652: on disk too; the file kept to its last 400 lines past 2000
            ACT_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(ACT_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps({"seq": ACT["seq"], "t": round(time.time(), 1), "text": text}, ensure_ascii=False) + "\n")
            if ACT["seq"] % 200 == 0:
                rows = ACT_FILE.read_text(encoding="utf-8").splitlines()
                if len(rows) > 2000:
                    tmp = ACT_FILE.with_suffix(".part")
                    tmp.write_text("\n".join(rows[-400:]) + "\n", encoding="utf-8")
                    tmp.replace(ACT_FILE)
        except OSError:
            pass                                      # the page still has the line from memory
    print("[lab] " + text, file=sys.stderr, flush=True)


_act_load()


# HERESY 2358 (Viktor 11.11.2026: «Для Сторожа Arc дай мне команду для добавления в sudo.»): a watchdog (on the Forge,
# claude-arc-watch) keeps tmp/arc-reset.json fresh while it resets the Studio's Intel Arc or waits for a reset by hand; the engine
# refuses new work then, and here the strip above the player shows it and the Server log says each of its stages once. A note older
# than ten minutes is not trusted (its watchdog gone), and that is said too.
ARC_FLAG = KIT / "tmp" / "arc-reset.json"
ARC_SAID = {"key": None}


def arc_reset_now():
    try:
        age = time.time() - ARC_FLAG.stat().st_mtime
    except OSError:
        age = None
    flag = None
    if age is not None and age < 600:
        try:
            flag = json.loads(ARC_FLAG.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            flag = {"stage": "resetting", "say": "the Arc is being reset (its note unreadable)"}
    key = (flag.get("stage"), flag.get("say")) if flag else ("stale" if age is not None else None)
    with ACT_LOCK:
        was, ARC_SAID["key"] = ARC_SAID["key"], key
    if key != was:
        if flag:
            act_say("the Arc · " + str(flag.get("say") or flag.get("stage")))
        elif key == "stale":
            act_say("the Arc · the watchdog's note is ten minutes old: not trusted, new work goes to the Arc again")
        elif was is not None:
            act_say("the Arc · back: new work goes to it again")
    return flag


writer_llm.speak(act_say)                        # HERESY 1990: the Writer's model said in the Studio's log, its own view there; 2206: and what it said before


# HERESY 1550: a file's loudness for an honest comparison, kept per file and its time
LOUD = {}
LOUD_LOCK = threading.Lock()


def loudness_of(name, path=""):
    a, _tag = source_of(name, path)
    if not a:
        raise FileNotFoundError(f"{name} has no audio")
    key = (str(a), a.stat().st_mtime_ns)
    with LOUD_LOCK:
        if key in LOUD:
            return LOUD[key]
    import soundfile as _sf
    from plenio_core.audio.loudness import measure as _measure
    with access_log.took("loudness", name + (" " + path if path else "")):   # HERESY 2103
        x, sr = _sf.read(str(a), dtype="float64", always_2d=True)
        m = _measure(x.T, sr, with_true_peak=False)   # the loudness is what an A/B needs; the true peak is the slow part
    r = {"name": name, "path": path, "lufs": None if m.integrated_lufs is None else round(m.integrated_lufs, 2),
         "sample_peak_dbfs": None if m.sample_peak_dbfs is None else round(m.sample_peak_dbfs, 2), "seconds": round(len(x) / sr, 2)}
    with LOUD_LOCK:
        LOUD[key] = r
    return r


# HERESY 2000: where a version's music sits against another's (a print through gear comes back late): the lag in ms (+: later), how alike
# the two are (0–1), the polarity; ab_compare's own alignment on the first two minutes, kept by the two files and their times
ALIGN, ALIGN_LOCK = {}, threading.Lock()
ALIGN_REF, ALIGN_REF_LOCK = {}, threading.Lock()


def align_of(name, path, ref, ref_path):
    a, _t = source_of(ref, ref_path)
    b, _u = source_of(name, path)
    if not a or not b:
        raise FileNotFoundError("no audio to align")
    key = (str(a), a.stat().st_mtime_ns, str(b), b.stat().st_mtime_ns)
    with ALIGN_LOCK:
        if key in ALIGN:
            return ALIGN[key]
    import ab_compare
    with access_log.took("align", f"{name} {path} against {ref} {ref_path}".replace("  ", " ")):   # HERESY 2103
        return _align(key, a, b, ab_compare)


def _align(key, a, b, ab_compare):
    sr = ab_compare.SR
    # HERESY 2011 (the audit, P3): the first 150 s of each, not the whole songs (ten versions of a 7:46 take held gigabytes for a moment), and the
    # reference's start decoded once for all the versions the window asks about together
    rk = (str(a), a.stat().st_mtime_ns)
    with ALIGN_REF_LOCK:
        if ALIGN_REF.get("key") != rk:
            ALIGN_REF.update(key=rk, x=ab_compare.read(a, seconds=150))
        A = ALIGN_REF["x"]
    B = ab_compare.read(b, seconds=150)
    lag, sign, like = ab_compare.align(A[:120 * sr], B[:150 * sr])
    r = {"lag_ms": round(lag / sr * 1000, 1), "likeness": like, "polarity": "inverted" if sign < 0 else "same"}
    with ALIGN_LOCK:
        ALIGN[key] = r
    return r


# HERESY 3313: the two versions of the compare window's «two ears» (v1, p1 and v2, p2 as /align's name and path): their files, their take folders when
# each is a take's own sound (a file of a tree keeps no latents), and the pair as ears_stream.pair says it, its loudness lab's own (1550)
def ears_of(q, full=False):
    names, paths, files = [q.get("v1", ""), q.get("v2", "")], [q.get("p1", ""), q.get("p2", "")], []
    for nm, pth in zip(names, paths):
        f, _t = source_of(nm, pth)
        if not f:
            raise FileNotFoundError(f"{nm} has no audio")
        files.append(f)
    dirs = [None if pth else take_dir(nm) for nm, pth in zip(names, paths)]
    with access_log.took("ears", " ".join(x for x in names + paths if x)):
        r = ears_stream.pair(files[0], files[1], dirs[0], dirs[1], loud=lambda i: loudness_of(names[i], paths[i]).get("lufs"), full=full)
    return r, files[0], files[1]


# HERESY 2281 (Viktor 09.11.2026: «эту ноду «До и после из любых двух звуков»… продублировать в сравнителе, где чекбоксами или SVG иконкой выбираешь два
# семпла в сравнении, и получаешь тот же анализ и графы, что в ноде Огранщика»): 1991's analyzer on any two versions, asked by the compare window and by
# the Library's menu for two checked takes. A job as the gloss's (202 while it runs, its state in /health's jobs), ab_compare in a process of its own (a
# song pair takes about 20 s and a GB, given back when it ends), one at a time; its page and pictures kept in the cache by the two files, their times and
# the names the pictures print (a blind window's letters are their own run), the newest AB_KEEP of them
# HERESY 2286 (Viktor 09.11.2026: «заменить название на "Первый и второй"… можно ли дописать сравнение более чем двух? Скажем, до четырёх?»): First and
# second, two to four sounds, each against the first (ab_compare.many: a folder a pair, the spectrograms of all side by side past two), the pictures in
# the page's words; many.json, written last, says it is whole
AB_FILES = {"json": "application/json", "md": "text/markdown; charset=utf-8", "jpg": "image/jpeg", "png": "image/png"}
AB_FILE = re.compile(r"(?:pair[1-3]/(?:compare\.json|compare\.md|spectrograms\.jpg|measures\.png)|grid\.jpg)")
AB_KEEP = 24
AB_LOCK = threading.Lock()
AB_RUN = "import json, sys; sys.path.insert(0, '.'); import ab_compare as ab; a = json.loads(sys.argv[1]); ab.many(*a)"


def ab_done(key):
    out = CACHE / "ab" / key
    m = json.loads(Path(out / "many.json").read_text(encoding="utf-8"))
    pairs = [json.loads(Path(out / f"pair{k}" / "compare.json").read_text(encoding="utf-8")) for k in range(1, m["n"])]
    return dict(m, key=key, pairs=pairs, grid=(out / "grid.jpg").is_file())


def ab_report(sides, names, words):
    if not isinstance(sides, list) or not 2 <= len(sides) <= 4:
        raise ValueError("two to four sounds")
    files = []
    for sd in sides:
        f, _t = source_of(str((sd or [""])[0]), str((list(sd) + ["", ""])[1] or ""))
        if not f:
            raise FileNotFoundError("no audio to compare")
        files.append(f)
    names = [str(n or str(i + 1))[:120] for i, n in enumerate((list(names or []) + [""] * 4)[:len(files)])]
    words = {str(k)[:12]: str(v)[:200] for k, v in (words or {}).items()} if isinstance(words, dict) else {}
    key = hashlib.sha1(json.dumps([[str(f), f.stat().st_mtime_ns] for f in files] + [names, words], sort_keys=True).encode()).hexdigest()[:20]
    out, jk = CACHE / "ab" / key, "ab " + key
    with jobs_lock:
        job = standing(jk)                          # said once; asked again, it runs again
        if job:
            return dict(job, key=key)
        if (out / "many.json").is_file():
            return ab_done(key)
        if lost := only_looked():
            return dict(lost, key=key)
        job = {"status": "queued", "started": time.time(), "kind": "ab", "says": ", ".join(names)[:80]}
        jobs[jk] = job

    def work():
        try:
            with AB_LOCK:
                jobtable.still()                    # HERESY 3573: taken off the queue meanwhile
                job["status"] = "running"
                tmp = out.with_name(key + ".part")
                shutil.rmtree(tmp, ignore_errors=True)
                with access_log.took("first and second", " · ".join(str(f.relative_to(OUTPUTS)) if OUTPUTS in f.parents else f.name for f in files)):
                    r = subprocess.run(winx.nice(5) + [sys.executable, "-c", AB_RUN, json.dumps([[str(f) for f in files], names, str(tmp), words])],
                                       cwd=str(HERE), capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
                if r.returncode != 0 or not (tmp / "pair1" / "compare.json").is_file():
                    raise RuntimeError(failwords.cause(r.stderr, "ab_compare ended with " + str(r.returncode), code=r.returncode))
                (tmp / "many.json").write_text(json.dumps({"n": len(files), "names": names}, ensure_ascii=False), encoding="utf-8")
                jobtable.lands()
                winx.replace_dir(tmp, out)   # HERESY 3462
                old = sorted((p for p in out.parent.iterdir() if p.is_dir() and not p.name.endswith(".part")), key=lambda p: p.stat().st_mtime)
                for p in old[:-AB_KEEP]:
                    shutil.rmtree(p, ignore_errors=True)
            with jobs_lock:
                jobs.pop(jk, None)
        except Exception as e:                      # kept for the next poll to say
            job_failed(job, e)
    _spawn(work, job, out.with_name(key + ".part"))
    return dict(job, key=key)


# HERESY 1549: how long a job of the Refiner takes, seconds of work a second of the take, measured on Forge (the page's RATE too)
PACE = {"debuzz": 0.18, "remaster": 0.12, "upscale": 1.8, "stems": 0.9, "daw": 0.05, "gate": 0.12, "textend": 0.15, "timing": 0.15,
        "inspect": 0.05, "spectrum": 0.02}
TAKE_SECS = {}


def take_secs(name):
    """The take's length, read once (soundfile's header), 0 when it cannot be read."""
    if name not in TAKE_SECS:
        try:
            import soundfile as _sf
            a, _t = source_of(name, "")
            TAKE_SECS[name] = float(_sf.info(str(a)).duration) if a else 0.0
        except Exception:
            TAKE_SECS[name] = 0.0
    return TAKE_SECS[name]


def act_expect(kind, name, v):
    """What a job expects to take, seconds; None when nothing says."""
    if v.get("expect"):
        return float(v["expect"])
    secs = float(v.get("seconds") or 0) or take_secs(name)
    if not secs:
        return None
    if kind == "plugin" and v.get("rate"):
        return 5 + float(v["rate"]) * secs
    pace = PACE.get(kind)
    if not pace:
        return None
    if kind == "stems":
        pace *= {"four": 1.8, "six": 1.1, "eight": 2.1}.get(v.get("mode"), 1)
    if kind == "upscale":
        pace *= int(v.get("variants") or 1)
    return 5 + pace * secs


def act_now():
    """What runs now: the lab's jobs, the training runs (with their step), the listener; HERESY 1549: each with how far it is."""
    out = []
    now = time.time()
    with jobs_lock:
        for k, v in jobs.items():
            if v.get("status") in ("queued", "running"):
                kind, what, whose = job_says(k, v)
                take = whose if kind in ("ab", "gloss") or k.startswith("timing:rec-") else k.partition(":")[2].split(":")[0]
                if v.get("status") == "running" and not v.get("since"):
                    v["since"] = now                          # the watch looks every second: when it was first seen running
                since = v.get("since") or v.get("started")
                r = {"key": k, "what": what, "name": take, "title": whose, "status": v.get("status"), "gpu": v.get("gpu"),
                     "since": v.get("started"), "kind": kind, "label": v.get("label")}
                if str(r["label"] or "").startswith(what):   # HERESY 3573: «DAW mix · DAW mix»
                    r.update(what=r["label"], label=None)
                if v.get("status") == "queued" and kind in NO_CARD_KINDS and not v.get("waiting"):
                    r["turn"] = True                          # HERESY 3573: it waits its turn, no card
                if v.get("status") == "running" and v.get("where") == "processor":   # HERESY 3599
                    r.update(where="processor", **({"packages": True} if v.get("packages") else {}))
                if v.get("stopping"):                         # HERESY 3573: asked to stop, not gone yet
                    r["stopping"] = True
                if v.get("status") == "queued" and v.get("busy") and v.get("hw") != "wait":
                    r["busy"] = v["busy"]                     # HERESY 3020 (the review): it waits for a card the user did not choose to wait for: the page asks once
                if v.get("status") == "running" and since:
                    r["elapsed"] = round(now - since, 1)
                    ex = act_expect(kind, take, v)
                    if ex:
                        r["expect"] = round(ex, 1)
                out.append(r)
    for name, run in list(training.RUNS.items()):
        if run.get("status") in ("running", "stopping"):
            held = training.run_cards(training._meta(training.paths(KIT)["runs"] / name))   # HERESY 1631: "1+2" for a run on two
            gpu = "+".join(str(c) for c in held) if len(held) > 1 else (held[0] if held else None)
            opts = (training._meta(training.paths(KIT)["runs"] / name).get("options") or {})   # HERESY 2425: a run that teaches no adapter
            what = "Training" if str(opts.get("learn") or "lora") not in ("lora", "") else ACT_SAY["train"]   # is «Training», not «LoRA training»
            r = {"key": "train:" + name, "what": what, "name": name, "status": "running", "gpu": gpu,
                 "step": run.get("step"), "steps": run.get("steps")}
            m = training.ETA_RE.search((run.get("tail") or [""])[-1])   # HERESY 1617: the time it has run and has left, off the trainer's line
            if m:
                r["elapsed"], r["eta"] = training._hms(m.group(1)), training._hms(m.group(2))
            out.append(r)
    for name, job in list(training.LISTEN.items()):
        if job.get("status") == "running":
            out.append({"key": "listen:" + name, "what": ACT_SAY["listen"], "name": name, "status": "running", "gpu": job.get("gpu"),
                        "step": job.get("done"), "steps": job.get("total")})
    flag = arc_reset_now()                                   # HERESY 2358: the Arc's reset, on the strip while it lasts
    if flag:
        since = flag.get("since") or now
        out.append({"key": "arc:reset", "what": "The Arc hung: it waits for a reset by hand" if flag.get("stage") == "held" else "The Arc is being reset",
                    "name": "XPU (Intel Arc)", "status": "running", "gpu": None, "since": since, "kind": "arc", "label": None,   # HERESY 2733
                    "elapsed": round(now - since, 1)})
    return out


def act_watch():
    """Every second: what started, ended or failed since, said once."""
    while True:
        act_look()
        time.sleep(1)


def venv_look():
    """HERESY 3021: at the lab's start, every environment of the Studio it runs jobs in (.venv, under a unit no start.sh ran; .venv-art, the
    Artist's and the Videographer's; .venv-read, the Narrator's), against its lock (lab/venv_check.py): silent when all is in place; a pin put back
    or an install that failed said in the log and the activity, one line each. Nothing waits for it."""
    try:
        import venv_check
        roots = venv_check.roots_of(KIT)               # HERESY 3021 (the review): what each is made from, and so what is looked at

        def ahead(s):                                   # HERESY 3179: an install or a wait said before it starts, not only once it is over
            print("[lab] venv check · " + s, file=sys.stderr, flush=True)
            act_say("venv check · " + s)
        for env, pins in venv_check.locks(KIT).items():
            r = venv_check.check(env, pins, KIT, roots=roots.get(env), say=ahead)
            if r["said"]:
                print("[lab] venv check · " + r["said"], file=sys.stderr, flush=True)
                act_say("venv check · " + r["said"])
    except Exception as e:  # noqa: BLE001 - the lab runs all the same; the log says what stopped the look
        print(f"[lab] venv check: {e}", file=sys.stderr, flush=True)


def act_who(r):
    """A row of act_now in the log: what it is and whose, nothing empty between the dots (3573)."""
    return " · ".join(str(x) for x in (r.get("what"), r.get("name") if r.get("kind") not in ("artist", "reader") else r.get("title") or r.get("label") or r.get("name")) if x)


def ended_by_hand(status, err):
    """HERESY 3573: a stop is said when it is asked (job_cancel, job_stop): no second line for it, and never a FAILED."""
    return status == "failed" and err in (OFF_QUEUE, STOPPED)


def act_look():
    """One look of act_watch (the checks call it themselves)."""
    forget_stopped()
    if True:
        try:
            now = {r["key"]: r for r in act_now()}
            seen = ACT["seen"]
            for k, r in now.items():
                old = seen.get(k)
                age = time.time() - (r.get("since") or time.time())
                if r["status"] == "running" and (old is None or old.get("status") != "running") and (r.get("gpu") is not None or age > 3 or k.startswith(("train:", "listen:"))):
                    act_say(act_who(r) + " · started" + (f" on {proc_name(r['gpu'])}" if r.get("gpu") not in (None, "cpu") else " on the CPU" if r.get("gpu") == "cpu" else ""))
                    seen[k] = r
                elif old is None and r["status"] == "queued":
                    # HERESY 3019 (the review): MuScriptor runs on the processor alone (its own lock): it waits its turn, never a card
                    act_say(act_who(r) + " · " + ("waits its turn" if r.get("kind") in NO_CARD_KINDS else "waits for a card"))
                    seen[k] = r
                if k.startswith("train:") and r["status"] == "running" and r.get("steps"):
                    # HERESY 1806 (Viktor 28.10.2026: «ВО вкладке Тренера ничего нет, тогда как в других есть инфа»): its way, not its start and end
                    # alone: a line at each new percent of its steps, or every 20 minutes, so the Trainer's tab of the log has it while it runs
                    pct, said = int(100 * (r.get("step") or 0) / r["steps"]), ACT.setdefault("train_said", {})
                    last = said.get(k)
                    if last is None or pct > last[0] or time.time() - last[1] >= 1200:
                        if last is not None:
                            eta = r.get("eta")
                            left = f" · about {int(eta) // 3600}:{int(eta) % 3600 // 60:02d} h left" if isinstance(eta, (int, float)) else ""
                            act_say(f"{r['what']} · {r['name']} · step {r.get('step')} of {r['steps']} ({pct} %){left}")
                        said[k] = (pct, time.time())
            for k in list(seen):
                if k not in now:
                    kind, _, name = k.partition(":")
                    with jobs_lock:
                        status = jobs.get(k, {}).get("status")
                        err = jobs.get(k, {}).get("error", "")
                    if status not in ("failed", "cancelled"):
                        # HERESY 3019 (26.11.2026: a MIDI export by stems refused by busy cards was said «done» twice, and its take filed into
                        # «Refined»): the job's poller had popped the failed job in the second before this look; the table remembers it (2019)
                        ended = jobs.ended_since(k, seen[k].get("since") or 0)
                        if ended:
                            status, err = ended
                    failed = status == "failed"
                    if ended_by_hand(status, err) or (jobs.get(k) or jobs.ended(k) or {}).get("said"):   # HERESY 1165: said when it was taken off; 3573: or stopped
                        pass
                    elif failed:
                        act_say(f"{act_who(seen[k])} · FAILED: {err}")
                        ACT.setdefault("failed_said", {})[(k, seen[k].get("since"))] = time.time()   # HERESY 3019: said once
                    elif status == "cancelled":                  # HERESY 3019: stopped by hand, not done
                        act_say(f"{act_who(seen[k])} · stopped")
                        ACT.setdefault("failed_said", {})[(k, seen[k].get("since"))] = time.time()   # said once
                    elif kind == "train":
                        run = training.RUNS.get(name, {})
                        act_say(f"{seen[k]['what']} · {name} · {run.get('status', 'ended')} at step {run.get('step')}/{run.get('steps')}")
                    elif kind not in ("art", "video"):         # the artwork says its own end, with what the critic saw; HERESY 3020: the Videographer's wait its start
                        act_say(f"{act_who(seen[k])} · done")
                        if kind in ("stems", "remaster", "upscale", "debuzz", "gate"):   # 1547
                            refined_section(seen[k]["name"])
                    del seen[k]
            _act_refused(seen)
        except Exception as e:                                 # the watch must not die of one odd record
            print(f"[lab] activity watch: {e}", file=sys.stderr, flush=True)


NO_CARD_KINDS = ("midi", "midiexport",   # HERESY 3019 (the review): queued, they wait their turn (MuScriptor's lock), not a card
                 "remaster", "debuzz", "gate", "daw", "bounce", "eqb", "inspect", "spectrum", "midilanes", "orchestra", "ab", "plugin")   # HERESY 3573: nor do the processor's own; a plugin says its card itself


def _act_refused(seen):
    """HERESY 3019 (the review, 26.11.2026: a refusal in a job's first second, the export with its beats already known, the Refiner's stems, the upscale,
    left no line at all: the look says the end only of a job it saw running for more than 3 s or saw queued): every failed job no look has seen, in
    the table still or popped since the last look, said FAILED once with its words, and one stopped by hand said «stopped» (a job taken off the queue
    was said when it was)."""
    said = ACT.setdefault("failed_said", {})
    t0, now = ACT.get("looked", 0.0), time.time()
    with jobs_lock:
        fresh = [(k, v.get("status"), str(v.get("error") or ""), v.get("started")) for k, v in jobs.items() if v.get("status") in ("failed", "cancelled")]
    fresh += jobs.ended_after(t0 - 1)                    # popped since the last look: failed, or stopped by hand
    ACT["looked"] = now
    for k, status, err, started in fresh:
        if k in seen or (k, started) in said or ended_by_hand(status, err) or (jobs.get(k) or jobs.ended(k) or {}).get("said"):
            continue
        said[(k, started)] = now
        _kind, what, name = job_says(k)
        act_say(" · ".join(x for x in (what, name) if x) + " · " + (f"FAILED: {err}" if status == "failed" else "stopped"))
    for m in [m for m, t in said.items() if now - t > jobtable.KEEP]:
        del said[m]


# HERESY 1161 (Viktor: «Туда же можно автоматом создавать подразделы при факте работы с рефайнером»): a take the Refiner
# has made something of goes into the section "Refined" of each workspace it stands in (of the workspace itself, not of a
# section: "Фосфорида / Refined"), made when first needed
REFINED = "Refined"


def refined_section(name):
    try:
        cfg = config_dir()
        d = collection.load(cfg)
        roots = sorted({w.split(collection.SEP)[0] for w, ns in d["workspaces"].items()
                        if name in ns and w.split(collection.SEP)[-1] != REFINED})
        for root in roots:
            collection.collection_post(cfg, OUTPUTS, {"op": "ws-add", "workspace": root + collection.SEP + REFINED, "names": [name]})
        if roots:
            act_say(f"refined · {name} · into “{REFINED}” of " + ", ".join(f"“{r}”" for r in roots))
    except (OSError, ValueError) as e:
        act_say(f"refined · {name} · not filed into a section: {e}")


def activity(since):
    with ACT_LOCK:
        lines = [l for l in ACT["lines"] if l[0] > since]
        seq = ACT["seq"]
    return {"seq": seq, "lines": lines, "running": act_now(), "queue": regen_queue(),   # HERESY 1165: and what waits
            # HERESY 1167: the takes being made again, waiting or running: their cards breathe till the new one lands
            "regenerating": sorted({str(v.get("old")) for v in list(REGEN_LIVE.values()) if v.get("old")}),
            "painters": artist.kept_painters()}                  # HERESY 1370: the Artist's painters kept between runs (the Bar's Unload)


# HERESY 1160 (Viktor 03.10.2026: «Над писателем в меню — регенерировать этот же трек, но с другим случайным зерном. И
# тогда я меньше просить тебя буду. Авто замена существующего. Новая часть среди воркспейсов — Sourced for
# Regeneration»): a take made again from its own request with new seeds (its codes and its planned score dropped, a score
# brought by the user kept). When the new one lands it takes the old one's places (its workspaces, its note) and the old
# one moves to the workspace "Sourced for Regeneration", kept there until he empties it. A probe (probeNN-, style120-)
# runs two minutes, not ended before 90 s (his «держим близкое — полторы и выше»). Remembered on disk across a restart.
REGEN_WS = "Sourced for Regeneration"
REGEN_LOCK = threading.Lock()


def _regen_pending(add=None, done=None):
    with REGEN_LOCK:
        p = config_dir() / "regen-pending.json"
        try:
            rows = json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rows = []
        if add or done is not None:
            if add:
                rows.append(add)
            if done is not None:
                rows = [r for r in rows if str(r.get("job")) != str(done)]
            tmp = p.with_name(p.name + ".part")
            Path(tmp).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
            winx.replace(tmp, p)                         # HERESY 3456: tried again on Windows while a read holds it
        return rows


REGEN_LIVE = {}      # HERESY 1165: engine job -> {"old", "status", "since"}, as its watcher last read it (the bar's queue)


def regen_queue():
    """The regenerations the engine has not begun, oldest first: the page cannot see them (the engine's log names a
    run only when it starts) and lists them under the bar's lamp, each to be taken off with its engine job's cancel."""
    rows = [dict(v, job=k) for k, v in list(REGEN_LIVE.items()) if v.get("status") == "queued"]
    return sorted(rows, key=lambda r: r.get("since") or 0)


def _regen_watch(job, old):
    REGEN_LIVE[str(job)] = {"old": old, "status": "queued", "since": time.time()}

    def watch():
        try:
            run()
        except Exception as e:                            # noqa: BLE001   HERESY 3456: never a silent death, never a job left owed for nothing
            act_say(f"regenerate · {old} · stopped: {winx.said(e)}; the new take is in the library, the old one may still stand where it was")
            _regen_pending(done=job)
        finally:
            REGEN_LIVE.pop(str(job), None)

    def run():
        unknown = 0
        while True:
            time.sleep(3)
            try:
                st = api._engine(f"/job?id={urllib.parse.quote(str(job))}")
                unknown = 0
                if str(job) in REGEN_LIVE:
                    REGEN_LIVE[str(job)]["status"] = st.get("status")
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    unknown += 1
                    if unknown > 20:
                        act_say(f"regenerate · {old} · the engine lost its job: nothing replaced")
                        _regen_pending(done=job)
                        return
                continue
            except OSError:
                continue
            status = st.get("status")
            if status in ("failed", "cancelled"):
                act_say(f"regenerate · {old} · {status}: the old one stays where it was")
                _regen_pending(done=job)
                return
            if status != "done":
                continue
            new = st.get("takes") or []
            made = st.get("made") if isinstance(st.get("made"), int) else 0
            if not new or made > len(new):
                # HERESY 2132 (the audit of 06.11.2026): a done job the library kept no take of (or fewer than it made) was silence here; said, and
                # the old take stays where it was when nothing came
                lost = (made - len(new)) if made else 1
                act_say(f"regenerate · {old} · done, but the library did not keep {lost} of {made or '?'} take{'s' if (made or 2) > 1 else ''} "
                        f"({st.get('library_error') or 'the engine gave no reason; its log has it'})"
                        + ("" if new else ": the old one stays where it was"))
            if new:
                # HERESY 3456 (the audit of 16.12.2026): a step refused (a workspace frozen while the engine sang, a mark refused) killed this
                # thread silently: the new takes in no workspace, the old one not moved, the job left owed and said after a restart as «the engine
                # lost its job». Each step now goes on past a refusal, and what was refused is said with the rest
                refused = []

                def step(body):
                    try:
                        collection.collection_post(cfg, OUTPUTS, body)
                        return True
                    except Exception as e:                    # noqa: BLE001: said below, the other steps still done
                        refused.append(f"{body.get('op')} {body.get('workspace') or ''}: {e}".replace("  ", " "))
                        return False
                cfg = config_dir()
                d = collection.load(cfg)
                wss = [w for w, ns in d["workspaces"].items() if old in ns and w.split(collection.SEP)[-1] != REGEN_WS]
                if not wss:      # HERESY 1165: made again from a take already set aside: the new one where its section's parent is
                    wss = sorted({collection.SEP.join(w.split(collection.SEP)[:-1]) for w, ns in d["workspaces"].items()
                                  if old in ns and w.split(collection.SEP)[-1] == REGEN_WS and collection.SEP in w})
                added = [w for w in wss if step({"op": "ws-add", "workspace": w, "names": new})]
                added0 = wss
                # HERESY 1162 (Viktor: «При риджене оставляй в новой версии пометки»): its note, its like and its star, and its
                # picture go with it; a dislike does not (it is why a take is made again: the new one starts unjudged); what it
                # was made from is kept, for its card
                note = d["notes"].get(old)
                if note:
                    step({"op": "note", "names": new, "text": note})
                if d["ratings"].get(old, 0) > 0:
                    step({"op": "rate", "names": new, "value": 1})
                step({"op": "regen-of", "names": new, "from": old})
                voiceguard.follow(old, new)              # HERESY 3530: sung again for a voice in it: the new one is heard too
                try:
                    if json.loads(Path(OUTPUTS / old / "meta.json").read_text(encoding="utf-8")).get("favorite"):
                        for n in new:
                            api._engine("/library/update?name=" + urllib.parse.quote(n), {"favorite": True})
                except (OSError, ValueError):
                    pass
                # HERESY 1166 (Viktor: «смело переименовывай все треки в законченных 💎 воркспейсах»): its title too: the new
                # one comes with its request's, the title it was first made with, and would undo a rename
                try:
                    old_title = json.loads(Path(OUTPUTS / old / "meta.json").read_text(encoding="utf-8")).get("title")
                    for n in new if old_title else []:
                        api._engine("/library/update?name=" + urllib.parse.quote(n), {"title": old_title})
                except (OSError, ValueError):
                    pass
                for n in new:
                    art_copy(OUTPUTS / old, OUTPUTS / n, "made again from " + old)
                wss = [w for w in added if step({"op": "ws-remove", "workspace": w, "names": [old]})]   # 3456: the old one leaves only where the new one came
                # HERESY 1162 (Viktor: «Sourced for regen давай как подкатегорию исходного воркспейса»): a section of each of
                # its workspaces (of the workspace itself, not of a section); only a take in none goes to the one by that name
                roots = sorted({w.split(collection.SEP)[0] for w in wss})
                kept = [r + collection.SEP + REGEN_WS for r in roots] or ([] if added0 else [REGEN_WS])   # 3456: one left in place is not set aside
                for w in kept:                     # HERESY 1167: past the freeze, and the section frozen
                    try:
                        collection.keep_sourced(cfg, w, [old])
                    except Exception as e:                    # noqa: BLE001   HERESY 3456
                        refused.append(f"keep {w}: {e}")
                act_say(f"regenerate · {old} → {', '.join(new)} · in {', '.join(wss) or 'no workspace'}, with its marks; the old one in "
                        + ", ".join(f"“{w}”" for w in kept) + (f" · refused: {'; '.join(refused)}" if refused else ""))
            _regen_pending(done=job)
            return
    threading.Thread(target=watch, daemon=True).start()


def regen(names, same_seeds=False):
    """HERESY 1160; 1165: same_seeds keeps the take's own seeds (Viktor: «все пробы, что я одобряю в 💎 воркспейсы, перед
    публикацией репо перегенерим с теми же сидами карточек, по 2 минуты всё»): a probe made again at its full length."""
    out = []
    ice = collection.frozen_takes(collection.load(config_dir()))     # HERESY 1166: a frozen take is not made again
    for name in names:
        if name in ice:
            out.append({"name": name, "error": "frozen with its workspace: unfreeze it first"})
            continue
        try:
            d = take_dir(name)
            req = json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, FileNotFoundError):
            out.append({"name": name, "error": "no request kept: an imported take cannot be made again"})
            continue
        if isinstance(req.get("reader"), dict):              # HERESY 2510: a Narrator take is read again in the Narrator, never sung by YuE2
            try:
                if not reader:
                    raise ValueError("the Narrator is not on this machine")
                got = reader.again(name, same_seeds)
                act_say(f"regenerate · {name} · read again in the Narrator" + (" with its own seed" if same_seeds else " with a new seed"))
                out.append({"name": name, "reader": got.get("id")})
            except (ValueError, FileNotFoundError) as e:
                out.append({"name": name, "error": str(e)})
            continue
        try:
            meta = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        for k in ("semantic_tokens", "semantic_keep", "parent") + (() if same_seeds else ("lm_seed", "seed", "abc_seed")):   # HERESY 3169: the score's too
            req.pop(k, None)
        if not same_seeds:
            # HERESY 2137 (the audit of 06.11.2026): new seeds drawn here, as the page draws them (HERESY 1877: 1000…999 999 999, a seed one can type
            # again); left out, the engine drew 63-bit ones no field takes
            req["lm_seed"], req["seed"] = random.randint(1000, 999999999), random.randint(1000, 999999999)
        if not meta.get("provided_score"):
            req.pop("abc", None)                             # the score the plan wrote: a new seed plans a new one
        if not req.get("backbone") and meta.get("model"):   # HERESY 1767: the backbone it was sung on, not today's default
            req["backbone"] = meta["model"]
        # 1165: an A/B sample is a probe too; 1166: and a voice («💎 Voice Types», voice-sung|spoken-…), at 120 s with the rest
        if re.match(r"^(probe|style|ab|voice|keys)\d*-", str(req.get("title") or "")):   # 1767: keys, the Keys Probe
            req["duration"] = 120.0
            ss = dict(req.get("semantic_sampling") or {})
            ss["min_tokens"] = max(int(ss.get("min_tokens") or 0), 90 * 25)
            req["semantic_sampling"] = ss
        job = api._engine("/synth", req)
        jid = job.get("id")
        if jid is None:
            out.append({"name": name, "error": job.get("error") or "the engine did not take it"})
            continue
        _regen_pending(add={"job": str(jid), "old": name, "t": int(time.time())})
        _regen_watch(jid, name)
        act_say(f"regenerate · {name} · queued " + ("with its own seeds" if same_seeds else "with new seeds"))
        out.append({"name": name, "job": jid})
    return {"regen": out, "workspace": REGEN_WS}


AUDIO_TYPES = {".flac": "audio/flac", ".wav": "audio/wav", ".mp3": "audio/mpeg"}


# HERESY 1255: the Artist rooms runs reach the labs queue, cards, activity and takes through these
artist.setup(kit=KIT, jobs=jobs, lock=jobs_lock, wait_card=wait_card, turn=turn, free_gpu=free_gpu, say=act_say, more_gpus=more_gpus, job_cards=job_cards,
             take_dir=take_dir, pair=art_pair, copy=art_copy, painter=art_painter, py=ART_PY, refusal=art_refusal,
             cancelled=Cancelled,                         # HERESY 3574
             outputs=OUTPUTS, frozen=lambda: collection.frozen_takes(collection.load(config_dir())),   # HERESY 1337: the art's trash
             art_remove=art_remove)                       # HERESY 1372: a cover taken off with its picture

# HERESY 1414: Replace a section reaches the engine through api, the takes' trash for its drafts, the collection for its places
section.setup(kit=KIT, outputs=OUTPUTS, engine=api._engine, say=act_say, config_dir=config_dir, collection=collection, py=LAB_PY,   # 1717: vocal_rest.py's
              frozen=lambda: collection.frozen_takes(collection.load(config_dir())),
              trash=lambda names: collection.trash_move(KIT, OUTPUTS, names, config_dir()),
              # HERESY 2811: the Section editor's chain: the writer off the Arc before each step (2463), the cpu lock and 1714's arrange for
              # Repeat and Remove, its ledgers in cache/section-chain/
              yield_arc=arc_yield, cpu=cpu, take_dir=take_dir, takeedit=takeedit, cache=CACHE)   # HERESY 3073 (the review): the Narrator's reading too
# HERESY 3171 (DAW Ф2·02): the DAW's re-sing sings through the Section editor's chain, splits by stems_async, its branches go to the take's trash
daw_resing.setup(outputs=OUTPUTS, section=section, stems=stems_async, asked_by=asked_by, stop=job_stop,   # 3573: asked once, then looked at; its split ends with it
                 say=act_say, cache=CACHE,
                 trash=lambda names: collection.trash_move(KIT, OUTPUTS, names, config_dir()),
                 derived_delete=lambda d, bid: derived_trash.delete(d, bid),
                 frozen=lambda: collection.frozen_takes(collection.load(config_dir())),
                 hear=lambda path, a, b, lyrics: daw_resing_hear(path, a, b, lyrics))   # G1-2: each version's words heard by Whisper

# HERESY 2241: the Reader's runs reach the lab's queue, cards, activity and takes through these (nothing when lab/reader.py is not here)
if reader:
    reader.setup(kit=KIT, jobs=jobs, lock=jobs_lock, spawn=_spawn, end=_end_processes, wait_card=wait_card, turn=turn, free_gpu=free_gpu, say=act_say, outputs=OUTPUTS,
                 config_dir=config_dir, collection=collection, slug=slug, gpus_state=gpus_state, studio_now=gpu_roles.studio_now,
                 engine_url=ENGINE_URL, unload_engine=engine_unload_for_arc, cancelled=Cancelled,
                 whisper_turn=whisper_turn, whisper_env=whisper_env, whisper_py=WHISPER_PY, whisper_dir=WHISPER_DIR,   # HERESY 2269: its transcriptions
                 # HERESY 3073 (the review): the Intel card through the Arc's one door, the writer off it first, the watchdog's flag looked at
                 arc_lock=writer_llm.ARC_LOCK, yield_writer=writer_llm.yield_arc, arc_resetting=lambda: writer_llm._flag_fresh(KIT))


def turn_holder():
    """HERESY 2319: the key of the job holding the heavy turn now, or None."""
    j = TURN["job"]
    if j is None:
        return None
    with jobs_lock:
        for k, v in jobs.items():
            if v is j:
                return k
    return None


cards_busy.setup(kit=KIT, outputs=OUTPUTS, jobs=jobs, lock=jobs_lock, act_names=ACT_SAY, says=job_says, take_secs=take_secs, expect=act_expect, training=training,
                 training_now=training_now)   # HERESY 3020
voiceguard.setup(kit=KIT, outputs=OUTPUTS, cache=CACHE, py=LAB_PY, jobs=jobs, lock=jobs_lock, take_dir=take_dir, own_part=collection._own_part, ready=lambda: need_stems("vocals"),
                 need=lambda: card_needs.stems("vocals", {}), roles=lambda: gpu_roles.load(KIT, training.gpus()).get("jobs") or [], claimed=claimed, claims_lock=claims_lock,
                 engine_card=gpu_roles.studio_now, engine=lambda: _engine_ask("/hardware", timeout=5), training_now=training_now, heavy=heavy, sees_cards=torch_sees_cards,
                 collection=collection, config_dir=config_dir, say=act_say)   # HERESY 3530
waitguard.setup(kit=KIT, jobs=jobs, lock=jobs_lock, act_now=act_now, turn_holder=turn_holder, studio_now=gpu_roles.studio_now, reader=reader,
                free_gpu=free_gpu, job_roles=lambda: gpu_roles.load(KIT, training.gpus()).get("jobs") or [])


def lab_busy():
    """HERESY 1261: the lab works on something: the card is held, or a job waits or runs. HERESY 2320: or a worker of the Videographer
    (MiniMax H3, SeedVR2) or a plan's keyframes run: they are the lab's children, and a restart takes them with it."""
    with jobs_lock:
        if heavy.locked() or any(v.get("status") in ("queued", "running") for v in jobs.values()):
            return True
    if restore.busy():                       # HERESY 3485: songs on their way back from a folder
        return True
    return any(v in ("queued", "running") for v in waitguard.health_jobs().values())


# HERESY 1261: where the user's work lives; its record beside the page's keys in user/settings.json, under the same lock
places.setup(KIT, busy=lab_busy, settings_lock=SETTINGS_LOCK, settings_file=config_dir() / "settings.json",
             studio_port=os.environ.get("YUE2CPP_PORT", "7777"), say=lambda s: print(s, file=sys.stderr, flush=True))
storage.setup(KIT, config_dir(), places=places, say=lambda s: print(s, file=sys.stderr, flush=True))   # HERESY 3166 · 3167
restore.setup(KIT, OUTPUTS, config_dir, say=lambda s: print(s, file=sys.stderr, flush=True))   # HERESY 3485


class Handler(BaseHTTPRequestHandler):
    # HERESY 2103 (Viktor's debug journal of 05.11.2026: of 19 025 lines of the lab, not one said how long a request took): a request's line is
    # written when its answer is out: when it came, to the millisecond, how long it took, the bytes sent, who asked (lab/access_log.py)
    def setup(self):
        super().setup()
        self.wfile = access_log.Counted(self.wfile)

    # HERESY 3183 (the 2.1.0 Windows soak, round 1: an asker leaving a slow GET, /pianoteq/catalog and /collection/diamonds, wrote two
    # ConnectionAbortedError [WinError 10053] tracebacks into lab.log): an asker gone while its answer is written (any system's broken pipe, reset or
    # abort, kept by access_log.Counted) is said on the request's own access line, never as a traceback, and nothing more is written to it (the 500
    # that would follow); gone before its request came (a kept-alive connection reset), nothing at all. Any other error goes on as before.
    def handle_one_request(self):
        self._came, self._code, self.wfile.n, self._nosniff = time.time(), None, 0, False
        self.wfile.gone, self.raw_requestline, left = None, None, None
        try:
            return super().handle_one_request()
        except ConnectionError as e:
            if self.wfile.gone is None and self.raw_requestline is not None:
                raise
            left, self.close_connection = e, True
        finally:
            left = left or self.wfile.gone
            if self._code is not None or (left is not None and self.raw_requestline):
                sys.stderr.write(access_log.line(self, self._came, time.time()) + (access_log.left(left) if left is not None else "") + "\n")

    # HERESY 3549: the engine's relay asks «Expect: 100-continue» before a body of 1024 bytes or more and waits a second for the answer; Python's
    # handler gives it only when it speaks HTTP/1.1 itself, so every such POST of the page (/settings, /writer) lost that second
    def parse_request(self):
        if not super().parse_request():
            return False
        if self.headers.get("Expect", "").lower() == "100-continue" and self.request_version >= "HTTP/1.1":
            self.wfile.write(b"HTTP/1.1 100 Continue\r\n\r\n")
            self.wfile.n = 0                                      # the access line counts the answer alone
        return True

    def send_response(self, code, message=None):
        if getattr(self.wfile, "gone", None) is not None:   # HERESY 3183: the asker left: no second answer, its code on the line the first one's
            raise self.wfile.gone
        return super().send_response(code, message)

    # HERESY 2176 (H04: nosniff was said by the relayed answers alone): every answer of the lab says it, a JSON, a file, a 304 or an error alike, so a
    # browser never runs as a script or a page what the lab sent as something else; an answer that says it itself is not told twice
    def send_header(self, keyword, value):
        if str(keyword).lower() == "x-content-type-options":
            self._nosniff = True
        return super().send_header(keyword, value)

    def end_headers(self):
        if not getattr(self, "_nosniff", False):
            super().send_header("X-Content-Type-Options", "nosniff")
        self._nosniff = False                            # the next answer on this connection says it again
        return super().end_headers()

    def log_request(self, code="-", size="-"):   # said once the answer is out (handle_one_request), with its time and its bytes
        self._code = getattr(code, "value", code)

    def said_relay(self, to, out):                   # HERESY 2103: a relay the chat server did not answer says why in the lab's log too
        if out[0] == 502:
            u = urllib.parse.urlsplit(str(to or ""))
            access_log.trace(f"relay {self.command} {u.hostname or '?'}:{u.port or ''}{u.path}: 502 · {out[1][:200].decode('utf-8', 'replace')}")
        return out

    def not_yet(self, why):                           # HERESY 2103: a measurement not made yet is no error: 204, its reason in a header
        self.send_response(204)
        self.send_header("X-Ruach-Not-Yet", str(why)[:120].encode("ascii", "replace").decode())
        self.send_header("Content-Length", "0")
        self.end_headers()

    def send_file(self, path, ctype="application/octet-stream", download=None, cache=None, keyed=None):
        # HERESY 2088 (Viktor's console 05.11.2026, over :7443: «/lab/listen?codec=opus&name=… 416 (Range Not Satisfiable)»; the 416 was the engine's
        # relay cutting the lab's piece again): one Range as RFC 9110 reads it, the length of the very file sent, a Range that does not read left out
        # HERESY 2139: keyed="" gives the file its validator (ETag, Last-Modified, a 304 when the browser has it); None, every caller before, as before
        return byte_ranges.send(self, path, ctype, download, cache, keyed)

    def relayed(self, code, out, ctype):                # HERESY 2005: a relayed answer as it came
        # HERESY 2138 (the audit of 06.11.2026, 2.1): JSON alone (lab/relay.py), never sniffed, and as a document it may run nothing and load nothing
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "sandbox; default-src 'none'")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        return self.wfile.write(out)

    def send(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # HERESY 2261: a plugin's panel asks its plugin's own script (plugins.call): the path and the rest of the query are the script's request,
    # a POST's body goes with its type; the answer goes back as the script gave it, JSON or bytes of a type, never run by the page as its own
    def plugin_call(self, method, q, body, ctype):
        plugs, _ = plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)
        hit = [p for p in plugs if p["id"] == q.get("plugin", "") and p.get("calls")]
        if not hit:
            return self.send(404, {"error": "no plugin of this id answers calls"})
        req = {"method": method, "path": q.get("path", ""), "query": {k: v for k, v in q.items() if k not in ("plugin", "path")},
               "type": ctype, "body64": base64.b64encode(body or b"").decode("ascii")}
        try:
            status, out_type, data = plugin_kit.call(hit[0], req, LAB_PY)
        except subprocess.TimeoutExpired:
            return self.send(504, {"error": "the plugin's call took longer than a minute"})
        except (RuntimeError, ValueError, OSError) as e:
            return self.send(502, {"error": f"the plugin's call failed: {e}"})
        self.send_response(status)
        self.send_header("Content-Type", out_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if not out_type.startswith("application/json"):
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        self.end_headers()
        self.wfile.write(data)

    # HERESY 1116: the Studio's API (lab/api.py), reached through the engine's /api/…
    def api(self, method, url, q, body):
        ctx = api_ctx()
        try:
            code, out = api.handle(method, url.path, q, body, self.headers, ctx)
        except api.Redirect as r:
            self.send_response(307)
            self.send_header("Location", r.url)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        except FileNotFoundError as e:
            code, out = 404, {"error": winx.said(e)}
        except (ValueError, KeyError, TypeError) as e:
            code, out = 400, {"error": str(e)}
        except OSError as e:                             # the engine did not answer
            code, out = 502, {"error": f"the engine did not answer: {winx.said(e)}"}   # HERESY 2934
        return self.send(code, out)

    # DAW Ф5 · 07 (the skeptic, 02.12.2026): a stem sent to /api/v1/takes/NAME/version (up to 1 GB) is kept in memory only for a caller the API lets
    # in and only two at a time (STEM_SLOTS); anyone else's body is read through in pieces and dropped, never held, and answered in words
    def api_stem(self, url, q, size):
        def drop():
            left = size
            while 0 < left <= 1024 ** 3:
                got = self.rfile.read(min(left, 1 << 20))
                if not got:
                    break
                left -= len(got)
            if size > 1024 ** 3:
                self.close_connection = True
        if not api._authorized(self.headers):
            drop()
            return self.send(401, {"error": "a token is asked of callers not on this machine: Authorization: Bearer …"})
        if not daw_next():                               # 2.1.0's safety: off, as in 2.1.0, no stem comes back, and its body is never held
            drop()
            return self.send(403, {"error": daw_return.OFF})
        if not (0 < size <= 1024 ** 3):
            drop()
            return self.send(400, {"error": "send the stem as the body, up to 1 GB"})
        if not STEM_SLOTS.acquire(blocking=False):
            drop()
            return self.send(503, {"error": "two stems are coming back to the Studio already: send this one again when they are in"})
        try:
            return self.api("POST", url, q, self.rfile.read(size))
        finally:
            STEM_SLOTS.release()

    # HERESY 2011 (the audit of 02.11.2026, S1): the lab answered every origin (Access-Control-Allow-Origin: *, taken out) and a page of any site
    # could post to it; a request lab/origin_gate.py refuses gets a 403 before anything is read
    def refused(self):
        why = origin_gate.refusal(self.command, urllib.parse.urlparse(self.path).path, self.headers)
        if why:
            print(f"[lab] refused {self.command} {self.path[:120]} (Host {self.headers.get('Host')}, Origin {self.headers.get('Origin')}, "
                  f"Sec-Fetch-Site {self.headers.get('Sec-Fetch-Site')}): {why}", file=sys.stderr, flush=True)
            self.send(403, {"error": why})
        return bool(why)

    def do_GET(self):
        own = engine_start.own_page(self.command, urllib.parse.urlparse(self.path).path, self.headers)   # HERESY 3562: the engine is not up to pass it on
        if own:
            return engine_start.answer(self, KIT, own)
        if self.refused():
            return
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        _TL.by = q.get("by", "")                                # HERESY 3573: a press, a look, the Studio itself (standing); this thread serves the next request too
        if url.path.startswith("/api/"):
            return self.api("GET", url, q, None)
        try:
            if url.path.startswith("/radio/"):               # HERESY 3519: the Radio (lab/radio.py)
                return radio.http(self, "GET", url.path, q, None)
            if url.path == "/perf":                         # HERESY 1821: Engine → Performance
                return self.send(200, perf.report())
            if url.path == "/listen":                       # HERESY 1851: the player's stream in Opus 128 (codec=opus), with Range; 3289: or 192 (opus192)
                if q.get("ears"):                           # HERESY 3313: two versions of the same latents one in each ear (ears_stream.py), or the headphones' check
                    try:
                        if q["ears"] == "check":
                            return ears_stream.send_check(self, byte_ranges.span)
                        r, f1, f2 = ears_of(q, full=True)
                        if not r["same"]:
                            return self.send(409, {"error": r["said"] or "not the same latents", "why": r["why"]})
                        return ears_stream.send(self, f1, f2, q.get("left", "1M"), q.get("right", "2M"), r["lag"] if q.get("align") != "0" else 0,
                                                r["gain_db"] if q.get("match") != "0" else [0.0, 0.0], byte_ranges.span, q.get("codec", ""))
                    except FileNotFoundError as e:
                        return self.send(404, {"error": str(e)})
                    except ValueError as e:
                        return self.send(415, {"error": str(e)})
                if q.get("lift"):                           # HERESY 2837: the take raised and cut flat at full scale on the fly (lift_stream.py)
                    src = source_of(q.get("name", ""), q.get("path", ""))[0]   # HERESY 3476: &path=, a version B streamed lifted
                    if not src:
                        return self.send(404, {"error": "no audio in this take"})
                    if src.suffix.lower() != ".wav":    # HERESY 3476: the stream is made from a WAV; 3571: a take sung to MP3 as well
                        src = eqb_wav(src)
                    try:                                    # HERESY 3289: and the equalizer's curve (eq=PRE,G1,…,G30) made in it
                        return lift_stream.send(self, src, q.get("lift"), byte_ranges.span, q.get("codec", ""), q.get("eq", ""))
                    except ValueError as e:
                        return self.send(415, {"error": str(e)})
                if q.get("codec") not in lift_stream.KBPS:
                    return self.send(400, {"error": "codec=opus or opus192, the FLAC is the engine's own /library/listen"})
                # HERESY 3220 (Viktor 02.12.2026 on his mobile line): with its validator, so a take played again is a 304, not its whole once more
                return self.send_file(listen_opus(q.get("name", ""), lift_stream.KBPS[q["codec"]]), "audio/ogg", cache="no-cache", keyed="")
            if url.path == "/playback":                     # HERESY 1852: where the player left each take (the takes gone are dropped)
                return self.send(200, {"marks": playback_marks.listing(config_dir(), OUTPUTS)})
            if url.path == "/history":                      # HERESY 2912: the plays and the downloads kept (history.json, or history-SCOPE.json)
                return self.send(200, play_history.listing(scoped("history", q.get("scope", ""))))
            if url.path == "/sung/marks":                   # HERESY 1846: the takes timed already, sung to their end or not
                return self.send(200, sung_marks())
            if url.path == "/debug/download":               # HERESY 2054: the scrubbed journal, as the guard saw it
                try:
                    f = debugbundle.path(KIT, q.get("id", ""))
                except (ValueError, FileNotFoundError) as e:
                    return self.send(404, {"error": str(e)})
                return self.send_file(f, "application/zip", download=f"ruach-debug-{q.get('id')}.zip")
            if url.path == "/tail/marks":                   # HERESY 2056: the takes whose tail guard heard the sound come back
                return self.send(200, tail_marks())
            if url.path == "/voice/marks":                  # HERESY 3530: the instrumentals a voice was heard in, those that wait, whether a card can hear them
                return self.send(200, voiceguard.marks())
            if url.path == "/voice":                        # HERESY 3530: ?name=&run=1: a voice looked for in an instrumental, behind everything
                r = voiceguard.ask(q.get("name", ""), q.get("run") == "1")
                return self.send(202 if r.get("waiting") else 200, r)
            if url.path == "/sung":                         # HERESY 1842: whether the take's lyrics are sung to their end (its timing)
                r = sung_end(q.get("name", ""), q.get("run") == "1", q.get("auto") == "1")   # HERESY 2056: auto, on a free card only
                return self.send(202 if r.get("running") else 200, r)
            if url.path == "/video/plan":                   # HERESY 1824: a take's plan, if it has one; 2356: a hero of before with his own words
                return self.send(200, dict(frames_job.hero_fill(KIT, q.get("name", "")), can=video_can(q.get("name", ""))))   # HERESY 3516, 3517
            if url.path == "/video/hero-child":             # HERESY 3516: whether the line about the hero speaks of a child
                return self.send(200, {"child": hero_photos.hero_rules.is_child(q.get("words", ""))})
            if url.path == "/video/hero-photo":             # HERESY 3516: a photograph of the hero, for the page of its own Studio
                return self.send_file(hero_photos.path(KIT, q.get("name", ""), q.get("which", "")), "image/jpeg", cache="private, no-store")
            if url.path == "/video/plans":
                return self.send(200, videographer.listing(KIT))
            if url.path == "/video/animatic":               # HERESY 1837: the animatic's job while it is drawn, else whether one is there
                with jobs_lock:
                    job = jobs.get(f"video:{q.get('name', '')}:animatic")
                if job:
                    return self.send(500 if job["status"] == "failed" else 202, dict(job))
                return self.send(200, videographer.animatic_info(KIT, q.get("name", "")))
            if url.path == "/video/animatic.mp4":           # HERESY 1837: the animatic itself, with Range (the player seeks)
                f = videographer.animatic_path(KIT, q.get("name", ""))
                if not f.is_file():
                    return self.send(404, {"error": "no animatic for this take yet"})
                return self.send_file(f, "video/mp4")
            if url.path == "/luts":                         # HERESY 2010: the looks on the shelf, the packs, the film pack's fetch
                return self.send(200, luts.shelf(KIT))
            if url.path == "/luts/preview":                 # HERESY 2010: the take's cover through a look (a test card when it has none)
                cov = take_dir(q["name"]) / "artwork.jpg" if q.get("name") else None
                return self.send_file(luts.preview_path(KIT, q.get("id") or "none", cov if cov and cov.is_file() else None, float(q.get("s") or 1)),
                                      "image/jpeg", cache="private, max-age=600", keyed="")   # 2178 (D04, Viktor): its ten minutes kept, then a 304
            if url.path == "/luts/fetch":
                return self.send(200, luts.fetch_state())
            if url.path == "/video/clip":                   # HERESY 1838: the clip's job while it is cut, else whether one is there
                shape = q.get("shape") or "16:9"               # HERESY 1917
                draft = q.get("draft") == "1"                  # HERESY 2245
                key = f"video:{q.get('name', '')}:clip" + ("" if shape == "16:9" else f":{shape}") + (":draft" if draft else "")
                return self.send(*film_state(key, lambda: videographer.clip_info(KIT, q.get("name", ""), shape, draft)))   # HERESY 3513: a stopped one too
            if url.path == "/video/reel":                   # HERESY 3513: the reel's job, else the reel; ?parts=1 the parts a reel may show
                name = q.get("name", "")
                if q.get("parts") == "1":
                    return self.send(*reel_parts(name, float(q["from"]) if q.get("from") else None))   # HERESY 3514
                shape = q.get("shape") or (videographer.get(KIT, name).get("reel") or {}).get("shape")
                return self.send(*film_state(f"video:{name}:reel", lambda: videographer.reel_info(KIT, name, shape)))
            if url.path == "/video/reel.mp4":               # HERESY 3513: the reel itself, with Range; view=1 its light copy
                f = videographer.reel_path(KIT, q.get("name", ""), q.get("shape"))
                v = videographer.view_path(f)
                if q.get("view") == "1" and v.is_file() and f.is_file() and v.stat().st_mtime >= f.stat().st_mtime:
                    f = v
                if not f.is_file():
                    return self.send(404, {"error": "no reel for this take yet"})
                return self.send_file(f, "video/mp4")
            if url.path == "/video/worlds":                 # HERESY 3515: the ready looks
                return self.send(200, video_worlds.listing())
            if url.path in ("/video/world.jpg", "/video/world.svg"):   # HERESY 3515: a ready look's picture, the Artist's or the drawing
                f = video_worlds.picture(q.get("id", ""))
                return self.send_file(f, "image/jpeg" if f.suffix == ".jpg" else "image/svg+xml", cache="private, max-age=600", keyed="")
            if url.path == "/video/edit.zip":               # HERESY 1946: the editor's project, built by POST /video/edit
                name = q.get("name", "")
                f = videographer.edit_path(KIT, name)
                if not f.is_file():
                    return self.send(404, {"error": "no editor's project for this take yet"})
                title = ""
                try:
                    title = json.loads(Path(take_dir(name) / "meta.json").read_text(encoding="utf-8")).get("title") or ""
                except (OSError, ValueError):
                    pass
                return self.send_file(f, "application/zip", download=(title or name) + " · edit.zip")
            if url.path == "/video/clip.mp4":               # HERESY 1838: the clip itself, with Range (the player seeks)
                f = videographer.clip_path(KIT, q.get("name", ""), q.get("shape") or "16:9", q.get("draft") == "1")   # HERESY 1917; 2245
                if not f.is_file():
                    return self.send(404, {"error": "no clip for this take yet"})
                if q.get("view") == "1":                    # HERESY 2395: its light copy, for a slow link
                    v = videographer.view_path(f)
                    if not v.is_file() or v.stat().st_mtime < f.stat().st_mtime:
                        return self.send(404, {"error": "no light copy of this clip yet"})
                    f = v
                return self.send_file(f, "video/mp4")
            if url.path == "/video/upscale":                # HERESY 1876b: a take's upscales on their way
                return self.send(200, upscale_shots.status(KIT, q.get("name", "")))
            if url.path == "/video/film":                   # HERESY 3514: «Film it for me»: where it stands; ?window=1 what its window asks
                return self.send(200, film_view(q.get("name", ""), q.get("window") == "1"))
            if url.path == "/video/night":                  # HERESY 2982: the night queue, its orders and the ones finished
                return self.send(200, vg_night.listing(KIT))
            if url.path == "/video/frames":                 # HERESY 1913: a plan's shots on their way through the Artist
                st = frames_job.status(KIT, q.get("name", ""))
                if st["state"] != "running":             # HERESY 3574: whether there is a painter at all, said before the question is asked
                    st["missing"] = {"words": frames_job.missing(False), "hero": frames_job.missing(True)}
                return self.send(200, st)
            if url.path == "/video/shots":                  # HERESY 1868: a take's shots on their way to H3, and its workers
                st = h3_shots.status(KIT, q.get("name", ""))
                if h3_shots.LIPS_OPEN:                      # HERESY 3517: whether the voice is split from the song
                    st["voice"] = h3_shots.vocal(take_dir(q.get("name", ""))) is not None
                return self.send(200, st)
            if url.path in ("/video/shot.mp4", "/video/shot.jpg"):   # HERESY 1868: a shot's own video (Range), its first frame
                f = videographer.shot_video_path(KIT, q.get("name", ""), q.get("f", ""), thumb=url.path.endswith(".jpg"))
                return self.send_file(f, "video/mp4" if f.suffix == ".mp4" else "image/jpeg", cache="private, max-age=600")
            if url.path == "/video/fonts":                  # HERESY 2394: the fonts the user gave the Videographer
                return self.send(200, video_fonts.listing(KIT))
            if url.path == "/video/font":                   # HERESY 2394: one of them, for the page's own preview (FontFace)
                f = video_fonts.path(KIT, q.get("id", ""))
                return self.send_file(f, "font/otf" if f.suffix == ".otf" else "font/ttf", cache="private, max-age=86400")
            if url.path == "/video/title-looks":            # HERESY 3475: the titles' designed looks and their parts
                return self.send(200, video_looks.listing())
            if url.path == "/video/title-look.jpg":         # HERESY 3475: a still of one part of a look over the take's own picture
                return self.send_file(title_look_still(q.get("name", ""), q.get("id", ""), q.get("part") or "card", q.get("shape") or "16:9"), "image/jpeg",
                                      cache="private, max-age=600", keyed="")
            if url.path == "/video/clip-view":              # HERESY 2395: a light copy on its way, else whether the clip has one
                with jobs_lock:
                    job = jobs.get(f"video:{q.get('name', '')}:view:{q.get('shape') or '16:9'}")
                if job:
                    return self.send(202 if job["status"] == "running" else 200, dict(job))
                return self.send(200, videographer.clip_info(KIT, q.get("name", ""), q.get("shape") or "16:9"))
            if url.path == "/video/frame":                  # HERESY 1838: a shot's own picture
                return self.send_file(videographer.frame_path(KIT, q.get("name", ""), q.get("f", "")), "image/jpeg", cache="private, max-age=600")
            if url.path == "/sys/live":                     # HERESY 2299: the processor, the memory and the disks second by second
                return self.send(200, sys_live.live(float(q.get("since") or 0)))
            if url.path == "/gpus/live":                    # HERESY 1264: the cards second by second, and what each is given to
                out = gpu_live.live(float(q.get("since") or 0))
                out["roles"] = live_roles()
                return self.send(200, out)
            if url.path == "/storage":                      # HERESY 3167: the folder's tree as last measured; a measure started when it is old
                return self.send(200, storage.scan() if q.get("scan") == "1" else storage.tree())   # ?scan=1: a measure now (none while one runs or within a minute)
            if url.path == "/storage/watch":                # HERESY 3166: the outputs' size, the trash's, their disk, the biggest workspaces
                return self.send(200, storage.watch())
            if url.path == "/places":                       # HERESY 1261: where the user's work lives, and a move under way
                return self.send(200, places.listing(q.get("refresh") == "1"))
            if url.path == "/places/plan":
                return self.send(200, places.plan(q.get("name", ""), q.get("to", "")))
            if url.path in ("/restore", "/restore/find"):   # HERESY 3485: bringing songs back from a folder: how far it is; the old Studios found nearby
                return self.send(200, restore.status() if url.path == "/restore" else restore.find())
            if url.path == "/banks":                        # HERESY 2006: the shelf of banks
                return self.send(200, {"banks": bank_shelf.shelf(KIT, q.get("fresh") == "1")})
            if url.path.startswith("/banks/builder"):       # HERESY 2031: the Bank Builder's work, a file's strip, a key's notes, a snippet
                try:
                    if url.path == "/banks/builder":
                        return self.send(200, {"works": bankbuilder.works(KIT), "modes": list(bankbuilder.MODES), "ranges": bankbuilder.RANGES,
                                               "need_mb": bankbuilder.NEED_MB, "calls": bankbuilder.CALLS})
                    if url.path == "/banks/builder/work":
                        return self.send(200, bankbuilder.work(KIT, q.get("bank", "")))
                    if url.path == "/banks/builder/strip":
                        return self.send(200, bankbuilder.strip(KIT, q.get("bank", ""), q.get("file", "")))
                    if url.path == "/banks/builder/key":
                        return self.send(200, {"key": q.get("key", ""), "notes": bankbuilder.key_notes(KIT, q.get("bank", ""), q.get("key", ""))})
                    if url.path == "/banks/builder/snippet":
                        import hashlib
                        box = CACHE / "bank-snippets"
                        box.mkdir(parents=True, exist_ok=True)
                        out = box / (hashlib.sha1(json.dumps(sorted(q.items())).encode()).hexdigest()[:16] + ".wav")
                        if not out.is_file():
                            out.write_bytes(bankbuilder.snippet(KIT, q.get("bank", ""), q.get("file", ""), q.get("at", "0"), q.get("len", "6"),
                                                                q.get("src", "winds")))
                            for old in sorted(box.glob("*.wav"), key=lambda f: f.stat().st_mtime)[:-60]:
                                old.unlink(missing_ok=True)      # what the cache made, never a bank's own
                        return self.send_file(out, "audio/wav", cache="private, max-age=600")
                    return self.send(404, {"error": "no such route of the Bank Builder"})
                except FileNotFoundError as e:
                    return self.send(404, {"error": str(e)})
                except (ValueError, subprocess.CalledProcessError) as e:
                    return self.send(400, {"error": str(e) if isinstance(e, ValueError) else "the sound could not be cut"})
            if url.path == "/relay":                        # HERESY 2005: a chat server's models for a page over https
                return self.relayed(*self.said_relay(q.get("to", ""), chat_relay.relay(q.get("to", ""), "GET", timeout=30)))
            if url.path == "/llm/v1/models":                # HERESY 1811: the Studio's own writer, listed as any chat server lists its model
                return self.send(200, writer_llm.models(KIT))
            if url.path == "/llm/status":                   # HERESY 1811: here, chosen, asleep or on which card
                return self.send(200, writer_llm.status(KIT))
            if url.path == "/llm/hosts":                    # HERESY 2097: the Writer's hosts as Engine → Writer and Artwork shows them, never the key
                return self.send(200, llm_hosts.state(config_dir(), q.get("scope", ""), writer_llm.status(KIT)))
            if url.path == "/llm/openrouter/models":        # HERESY 2097: OpenRouter's public list, kept an hour; only while it is active
                return self.send(*llm_hosts.models(config_dir(), q.get("scope", "")))
            if url.path == "/weights":                      # HERESY 1289: what the install brings, and a run under way
                return self.send(200, weights.listing(KIT))
            if url.path == "/weights/sums":                 # HERESY 3096: names and sizes now, every sum read so far; no file opened
                return self.send(200, weights_sums.report(KIT, config_dir()))
            if url.path == "/lora/profile":                 # HERESY 1447: LoRA alchemy: each adapter by layer, the pairs, the budgets
                return self.send(200, lora_alchemy.report((q.get("ids") or "").split(",")))
            if url.path == "/lora/bases":                   # HERESY 1960: each adapter's base against the engine's model, for the Creator's flags
                return self.send(200, lora_bases.report(KIT, q.get("model") or "", [x for x in (q.get("ids") or "").split(",") if x]))
            if url.path == "/lease":                     # HERESY 2081: who holds the lease of a scope (?id= says whether that page does)
                return self.send(200, lease.state(q.get("scope", ""), q.get("id", "")))
            if url.path == "/backups":                   # HERESY 2083: the card: the switches, the counts, the last snapshot, the notices unsaid
                return self.send(200, backups.status())
            if url.path == "/vram":                      # HERESY 2899: what each room holds in a card's memory, for the bar's Unload
                return self.send(200, {"held": vram.held(KIT)})
            if url.path == "/health":
                with jobs_lock:
                    active = {k: v["status"] for k, v in jobs.items()}
                if weights.running():                       # HERESY 1289: a download under way is a job too (a restart cuts it)
                    active["weights"] = "running"
                if tour_voice.running():                    # HERESY 3589
                    active["tour voice"] = "running"
                if restore.busy():                          # HERESY 3485: and songs coming back from a folder
                    active["restore"] = "running"
                for x in section.live():                    # HERESY 1790: a section, a line or a window sung anew (its own thread) too
                    active["section " + x["id"]] = x["status"]
                for x in daw_resing.live():                 # HERESY 3171: a stretch sung anew from the DAW, between its chains too
                    active["resing " + x["id"]] = x["status"]
                for mod, what in ((diamond, "diamond"), (stereo_guard, "stereo")):   # HERESY 1790: and a 💎 fetch (2093: the ready sets gone); 2340: a guard measuring
                    for k, v in list(mod.JOBS.items()):
                        if isinstance(v, dict) and v.get("status") in ("queued", "running"):
                            active[what + " " + k] = v["status"]
                # HERESY 2320 (10.11.2026: a restart at "jobs": {} killed three MiniMax H3 workers mid-shot): the Videographer's workers, its
                # SeedVR2 upscales, a plan's keyframes and the Artist's kept painters, each by its state; "workers" says this lab lists them
                workers = waitguard.health_jobs()
                active.update(workers)
                return self.send(200, {"ok": True, "busy": heavy.locked(), "jobs": active, "workers": sorted(workers), "whisper": WHISPER_DIR.is_dir()})
            if url.path == "/waitguard":                    # HERESY 2319: how long a music or speech job would wait now, and behind what
                out = waitguard.estimate(q.get("kind", ""), q)
                if q.get("hold"):
                    out["hold_state"] = waitguard.seen(q["hold"])
                return self.send(200, out)
            if url.path == "/gloss":
                if q.get("cached") == "1":
                    return self.send(200, gloss(q.get("name", ""), cached_only=True, source=q.get("source", "")))
                r = gloss_async(q.get("name", ""), q.get("force") == "1", q.get("source", ""))
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/refined":                       # HERESY 1132: takes with something the Refiner made, the newest first
                return self.send(200, refined())
            if url.path == "/changes":                       # HERESY 1358: where the take's music changes (its own sound, kept beside it)
                with cpu:
                    return self.send(200, takechanges.changes(take_dir(q.get("name", ""))))
            if url.path == "/spectrogram":                   # HERESY 1358: a slice of the take's spectrogram, as a PNG
                f = takechanges.spectrogram_file(take_dir(q.get("name", "")), q.get("t0", "0"), q.get("t1", "10"), q.get("w", "320"), q.get("h", "80"),
                                                 CACHE / "spectrograms")
                return self.send_file(f, "image/png", cache="private, max-age=3600", keyed="")   # 2178 (D04, Viktor): its hour kept, then a 304
            if url.path == "/score":                         # HERESY 1131: the score the transcriber wrote from the sound
                d = take_dir(q.get("name", ""))
                f = d / "score-from-sound.abc"
                if not f.is_file():
                    # HERESY 3213 (the 2.1.0 Windows soak, round 7): the page asks with cached=1 when it opens a take, and none is no error there: 204
                    # (no red line in the browser's console); without it, 404 as before
                    if q.get("cached") == "1":
                        return self.not_yet("no score from the sound yet")
                    return self.send(404, {"error": "no score from the sound yet"})
                meta = {}
                try:
                    meta = json.loads(Path(d / "score-from-sound.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    pass
                return self.send(200, dict(meta, abc=f.read_text(encoding="utf-8")))
            if url.path == "/activity":                      # HERESY 1157: the lab's GPU work, said and running
                since = q.get("since", "0")
                return self.send(200, activity(int(since) if since.isdigit() else 0))
            if url.path == "/arts":                          # HERESY 1120: which takes have artwork
                # HERESY 2669; 2730: with the validator of its bytes, a page that has this very answer gets a 304 of a few bytes
                return byte_ranges.send_bytes(self, json.dumps(arts_shared(fresh=q.get("fresh") == "1"), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if url.path == "/art":
                f = take_dir(q.get("name", "")) / "artwork.jpg"
                if not f.is_file():
                    return self.send(404, {"error": "no artwork for this take"})
                # HERESY 2139: a year under its own key (/arts), else asked again; the user's own picture, so private (NETWORK-EDGE §3.2)
                return byte_ranges.send(self, f, "image/jpeg", keyed=q.get("v", ""), private=True)
            if url.path == "/art/versions":                  # HERESY 1848: a take's earlier covers (artwork-removed/), the newest first
                return self.send(200, artist.cover_versions(q.get("name", "")))
            if url.path == "/art/remove":                    # HERESY 2175 (H02): it changes the take, so a POST under the lease (below); a GET changes nothing
                return self.send(405, {"error": "taking a cover off is a POST /art/remove {name} now: a GET changes nothing"})
            if url.path.startswith("/fonts/"):               # HERESY 1274: the page's fonts, in the Studio itself (no CDN)
                name = url.path[len("/fonts/"):]
                font = HERE / "fonts" / name
                if not re.fullmatch(r"[A-Za-z0-9_-]+\.(woff2|ttf)", name) or not font.is_file():   # HERESY 1426: Liberation Mono as TTF
                    return self.send(404, {"error": "no such font"})
                # HERESY 2139: a year only under its own key (build.sh writes it into the page's faces); unkeyed it is asked again, a 304 when unchanged
                return byte_ranges.send(self, font, "font/ttf" if name.endswith(".ttf") else "font/woff2", keyed=q.get("v", ""))
            if url.path.startswith("/sounds/"):              # HERESY 1586: the piano roll's instruments, in the Studio itself
                name = url.path[len("/sounds/"):]
                snd = HERE / "sounds" / name
                if name == "vowels.json" and snd.is_file():   # HERESY 1624: the sung vowels' loops, read fresh
                    return byte_ranges.send(self, snd, "application/json", cache="no-cache", keyed=q.get("v", ""))   # 2139: and its validator
                if not re.fullmatch(r"[a-z]+-\d{2,3}\.mp3", name) or not snd.is_file():
                    return self.send(404, {"error": "no such sound"})
                return byte_ranges.send(self, snd, "audio/mpeg", keyed=q.get("v", ""))   # HERESY 2139: as the fonts (the roll keys its URLs)
            if reader and url.path.startswith("/reader/"):   # HERESY 2241: the Reader room (lab/reader.py)
                if url.path == "/reader/engines":
                    return self.send(200, reader.engines_public())
                if url.path == "/reader/voices":
                    return self.send(200, reader.voices())
                if url.path == "/reader/cards":
                    return self.send(200, reader.cards())
                if url.path == "/reader/runs":
                    return self.send(200, reader.runs())
                if url.path == "/reader/file":
                    return self.send_file(reader.file(q.get("id", ""), q.get("f", "")), "audio/wav", cache="no-cache")
                if url.path == "/reader/voice-file":
                    return self.send_file(reader.voice_file(q.get("id", ""), q.get("mood", "")), "audio/wav", cache="no-cache")   # HERESY 3253: &mood= a mood's sample
                if url.path == "/reader/run":             # HERESY 2257: a take for its editor; 2510: or by the take's name (?take=)
                    return self.send(200, reader.run_detail(q.get("id", "") or reader.run_of_take(q.get("take", ""))))
                if url.path == "/reader/dict":            # HERESY 2256: the user's stress dictionary of a language
                    return self.send(200, reader.rs.dict_get(q.get("lang", "ru")))
                if url.path == "/reader/tier":            # HERESY 2263: the quant a run would take now, where, and how long
                    return self.send(200, reader.tier_preview(q))
                got = reader.route_get(url.path, q) if hasattr(reader, "route_get") else None   # HERESY 2263: the Reader’s later reads, its own table
                if got is not None:
                    return self.send(200, got)
            if url.path == "/artist/runs":                   # HERESY 1255: the Artist room
                return self.send(200, artist.runs())
            if url.path == "/artist/file":
                p, ctype = artist.picture(q.get("id", ""), q.get("file", ""), q.get("trash") == "1")   # HERESY 1310: a trashed run's too
                return self.send_file(p, ctype)
            if url.path == "/artist/trashed":                # HERESY 1310: the Artist's trash, seen from the room
                return self.send(200, artist.trashed())
            if url.path == "/artist/upscalers":              # HERESY 1322: the upscalers here
                return self.send(200, artist.upscalers())
            if url.path == "/artist/asides":                 # HERESY 1321: the pictures put aside
                return self.send(200, artist.asides())
            if url.path == "/artist/bin":                    # HERESY 1337: the art's trash: runs, pictures put aside, covers taken off
                return self.send(200, artist.bin_list())
            if url.path == "/artist/bin-file":               # HERESY 1337: a cover taken off, seen in the trash
                return self.send_file(artist.bin_file(q.get("take", ""), q.get("stamp", "")), "image/jpeg", cache="private, max-age=600")
            if url.path == "/artist/sizes":                  # HERESY 2278: the Advanced sizes' floor, ceiling and the estimate's parts
                cs = gpus_state().get("cards")              # HERESY 2930: {"error"} with no NVIDIA card (the Windows soak: a 500)
                return self.send(200, artist.size_limits([c.get("total_mb") for c in cs] if isinstance(cs, list) else []))
            if url.path == "/artist/painters":               # HERESY 1318: the painters as this machine has them
                return self.send(200, artist.painters())
            if url.path == "/artist/civitai-fetch":          # HERESY 1360: the fetch from Civitai under way, or the last one
                return self.send(200, civitai_fetch.state())
            if url.path == "/artist/loras":                  # HERESY 1316: the adapters, each family's, its folders the groups
                return self.send(200, artist_loras.scan(KIT, q.get("family") or None, lora_cache()))
            if url.path == "/artist/lora-info":              # HERESY 1353: an adapter for its Info window
                return self.send(200, artist_loras.details(KIT, q.get("id", ""), lora_cache()))
            if url.path == "/artist/lora-picture":           # HERESY 1316: the picture beside an adapter
                pic = artist_loras.picture(artist_loras.path_of(KIT, q.get("id", "")))
                if not pic:
                    return self.send(404, {"error": "no picture beside this adapter"})
                w = q.get("w", "")
                if w.isdigit() and 64 <= int(w) <= 1024:      # small for the grid, kept in the cache
                    return self.send_file(artist_loras.small(pic, int(w), CACHE / "lora-pictures"), "image/jpeg", cache="private, max-age=600", keyed="")
                # HERESY 2178 (D04, Viktor 06.11.2026: «yes, except /daw/ir → no-cache»): by the adapter's id, its ten minutes kept as before 2139, then
                # asked again with its validator (a 304 when unchanged); the impulses of /daw/ir alone are asked again each time
                return self.send_file(pic, artist_loras.TYPES.get(pic.suffix.lower(), "image/jpeg"), cache="private, max-age=600", keyed="")
            if url.path == "/artist/prompt":
                return self.send(200, artist.prompt_for(q.get("name", "")))
            if url.path == "/art/draw":
                seed = q.get("seed", "")
                r = art_async(q.get("name", ""), q.get("again") == "1", int(seed) if seed.isdigit() else None, q.get("painter"))
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/backing/read":                  # HERESY 2677: the backing read (its guide vocal off, its score, its grid), or what it found
                r = backing_read_async(q.get("name", ""), q.get("path", ""), q.get("transcriber", "heretical"), q.get("split", "1") != "0")
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/backing/finish":                # HERESY 2677: how far the voice over a backing is, or the take it made
                return self.send(200, backing_finish_of(q.get("name", ""), q.get("job", ""), q.get("take", "")))
            if url.path == "/arrangement/voice":             # HERESY 3486: how far the song's voice over its new arrangement is, or the take it made
                return self.send(200, arrangement_voice_of(q.get("of", ""), q.get("job", ""), q.get("take", ""), q.get("lane") == "1"))
            if url.path == "/stems/engines":                # HERESY 3085: the stemmer's engines and which are here, for its node
                return self.send(200, {"engines": {k: list(v) for k, v in stem_engines.ENGINES.items()}, "modes": {k: list(v) for k, v in stem_engines.MODES.items()},
                                       "here": stem_engines.here(STEMS_SPLIT), "kit": list(stem_engines.KIT_PIECES)})
            if url.path == "/stems":
                r = stems_async(q.get("name", ""), q.get("mode", "four"), q.get("source", ""), q.get("hw", ""), q.get("engines", ""))   # HERESY 3020: hw; 3085: engines
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/tail":                         # HERESY 1836: the tail guard
                try:
                    return self.send(200, tail_of(q.get("name", "")))   # HERESY 2056: kept beside the take
                except (ValueError, FileNotFoundError, RuntimeError) as e:
                    return self.send(400, {"error": str(e)})
            if url.path in ("/midi/export", "/midi/export/plan"):   # HERESY 2913: the take transcribed into one MIDI file on its beats
                try:
                    if url.path == "/midi/export/plan":
                        return self.send(200, midi_export_plan(q.get("name", "")))
                    r = midi_export_async(q.get("name", ""), q.get("way", "mix"), q.get("size", ""), q.get("quantize", "off"), q.get("again") == "1",
                                          q.get("title", ""), q.get("hw", ""))   # HERESY 3020: hw
                    return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
                except (ValueError, FileNotFoundError) as e:
                    return self.send(400, {"error": str(e)})
            if url.path in ("/midi", "/midi/sets", "/midi/status", "/midi/score"):   # HERESY 1834: sound to MIDI (MuScriptor); 1835: as a score
                try:
                    if url.path == "/midi/score":
                        return self.send(200, midi_score_of(q.get("name", ""), q.get("id", "")))
                    if url.path == "/midi/status":
                        return self.send(200, muscriptor.status(KIT))
                    if url.path == "/midi/sets":
                        return self.send(200, midi_sets(q.get("name", "")))
                    r = midi_async(q.get("name", ""), q.get("size", ""), q.get("source", ""), q.get("only", ""))
                    return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
                except (ValueError, FileNotFoundError) as e:
                    return self.send(400, {"error": str(e)})
            if url.path in ("/orchestra", "/orchestra/render", "/orchestra/suggest"):   # HERESY 1884: the MIDI orchestra
                try:
                    if url.path == "/orchestra/suggest":
                        return self.send(200, {"stem": q.get("stem", ""), "offer": orchestra.suggest(KIT, q.get("stem", ""))})
                    if url.path == "/orchestra":
                        return self.send(200, {"built": {"sfizz": orchestra.sfizz(KIT).is_file(), "fluidsynth": orchestra.fluidsynth(KIT).is_file()},
                                               "library": orchestra.library(KIT), "gm": orchestra.gm_bank(KIT),
                                               "map": orchestra.instrument_map(KIT, take_dir(q["name"]) if q.get("name") else None),
                                               "groups": list(orchestra.GROUPS), "stems": {k: list(v) for k, v in orchestra.STEMS.items()},
                                               "modes": list(orchestra.MODES)})
                    r = orchestra_async(q.get("name", ""), q.get("source", ""), q.get("mode", "instead"), q.get("shift", "12"),
                                        q.get("instrument", ""), q.get("size", ""))
                    return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
                except (ValueError, FileNotFoundError) as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/align":                         # HERESY 2000: a version's place against another's, by its sound
                try:
                    return self.send(200, align_of(q.get("name", ""), q.get("path", ""), q.get("ref", ""), q.get("ref_path", "")))
                except (ValueError, FileNotFoundError) as e:
                    return self.send(404, {"error": str(e)})
            if url.path == "/abcompare":                     # HERESY 2281 · 2286: First and second of two to four sounds (202 while it runs)
                try:
                    r = ab_report(json.loads(q.get("s", "") or "[]"), json.loads(q.get("names", "") or "[]"), json.loads(q.get("words", "") or "{}"))
                except (ValueError, FileNotFoundError) as e:
                    return self.send(404, {"error": str(e)})
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/abcompare/file":                # its numbers and its pictures, a pair's or the grid
                key, f = q.get("key", ""), q.get("f", "")
                p = CACHE / "ab" / key / f
                if not re.fullmatch(r"[0-9a-f]{20}", key) or not AB_FILE.fullmatch(f) or not p.is_file():
                    return self.send(404, {"error": "no such report"})
                return self.send_file(p, AB_FILES[f.rsplit(".", 1)[1]], cache="private, max-age=86400", keyed="")   # its key changes with the files
            if url.path == "/ears":                          # HERESY 3313: whether two versions share their latents; full=1: their lag and loudness too
                try:
                    return self.send(200, ears_of(q, full=q.get("full") == "1")[0])
                except (ValueError, FileNotFoundError) as e:
                    return self.send(404, {"error": str(e)})
            if url.path == "/loudness":                      # HERESY 1550
                try:
                    return self.send(200, loudness_of(q.get("name", ""), q.get("path", "")))
                except (ValueError, FileNotFoundError) as e:
                    return self.send(404, {"error": str(e)})
            if url.path == "/debuzz":
                return self.send(202, debuzz_async(q.get("name", ""), q.get("source", ""), q.get("strength", "0.8"),
                                                   q.get("period", "1920"), q.get("rate", "48000")))
            if url.path == "/textend":
                r = textend_async(q.get("name", ""), q.get("force") == "1", q.get("cached") == "1")
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/inspect":
                r = inspect_async(q.get("name", ""), q.get("source", ""), q.get("force") == "1", q.get("cached") == "1")
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/vae256":                        # HERESY 3421: can this Studio decode with the 256 chain
                return self.send(200, vae256_status())
            if url.path == "/decode256":                     # HERESY 3421: a take's latents through U1 → D256-W, a version of the take
                try:
                    r = decode256_async(q.get("name", ""), q.get("hw", ""), q.get("force") == "1")
                except FileNotFoundError as e:
                    return self.send(404, {"error": str(e)})
                except ValueError as e:
                    return self.send(422, {"error": str(e)})
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") in ("queued", "running") else 200, r)
            if url.path == "/upscale":
                return self.send(202, upscale_async(q.get("name", ""), q.get("mode", "subtle"), q.get("source", ""),
                                                    q.get("variants", "2"), q.get("keep", "1") != "0", hw=q.get("hw", "")))   # HERESY 3020: hw
            if url.path == "/cards/ask":                    # HERESY 3020: would a job of that kind find a card now ({free} or {busy: the offer})
                try:
                    return self.send(200, cards_ask(q.get("kind", ""), q.get("name", ""), q.get("mode", "")))
                except (ValueError, RuntimeError) as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/remaster":
                r = remaster_async(q.get("name", ""), q.get("s", ""))
                return self.send(202, r)
            if url.path == "/tls":                          # HERESY 1985: the https door: answering, its port, its certificate's authority
                return self.send(200, https_door.status(KIT))
            if url.path == "/tls/ca.crt":                   # HERESY 1985: the Studio's own authority, to trust once in a browser or a system
                return self.send_file(https_door.ca_file(KIT), "application/x-x509-ca-cert", download="Ruach-Studio-authority.crt")
            if url.path == "/handoff":                      # HERESY 1985: the settings a page handed over before it moved to https, taken once
                return self.send(200, https_door.handoff_take(q.get("token", ""), self.headers.get("X-Remote-Addr", "")))   # 2177: by its peer
            if url.path == "/lineage":                      # HERESY 1988: a take's family: its parents, what came of it, what the Refiner made in each
                return self.send(200, lineage.tree(KIT, q.get("name", ""), collection.load(config_dir()).get("regen_of") or {}))
            if url.path == "/virtualdj":                    # HERESY 3483: Send to VirtualDJ: its settings, and what is missing
                return self.send(200, virtualdj.state(config_dir(), q.get("scope", "")))
            if url.path == "/nam/captures":                 # HERESY 2987: the Amp (NAM) step's captures, the Studio's by kind and the user's own (user/nam/), read anew
                return self.send(200, nam_amp.listing(KIT))
            if url.path == "/vst/plugins":                  # DAW Ф4 · 06 (2.2.0): the plugins of others here, each with its audit, read anew
                return self.send(200, vst_host.listing(KIT))
            if url.path == "/vst/info":                     # DAW Ф4 · 06: one plugin's knobs and raw state, read in a process of its own with no network
                try:
                    return self.send(200, vst_host.info(q.get("plugin", ""), KIT))
                except (ValueError, RuntimeError) as e:     # not here, failed its audit, not hosted, crashed: said, the lab goes on
                    return self.send(422, {"error": str(e)})
            if url.path == "/pianoteq/status":              # HERESY 1986: the Engine's Pianoteq tab: what is installed and activated here
                return self.send(200, modartt.live(q.get("product")).status(KIT))   # HERESY 2036: ?product=organteq|airteq, none: Pianoteq
            if url.path == "/pianoteq/catalog":             # HERESY 1977: the Pianoteq here: its presets, small presets and parameters in its words
                return self.send(200, modartt.live(q.get("product")).catalog(KIT, refresh=q.get("refresh") == "1"))
            if url.path == "/pianoteq/preset":              # HERESY 1977: one preset's values and small presets
                if not q.get("name"):                         # HERESY 2736 (the resource audit of 18.11.2026, §3.4): no name is the asker's fault, said at once
                    return self.send(400, {"error": "which preset? (?name=)"})
                small = json.loads(q.get("small") or "{}")    # HERESY 1981: as these small presets leave it
                return self.send(200, modartt.live(q.get("product")).preset(KIT, q.get("name", ""), q.get("bank", ""), small if isinstance(small, dict) else {}))
            if url.path == "/pianoteq/listen":              # HERESY 1977: a phrase heard with a state
                f = CACHE / (modartt.live(q.get("product")).SLUG + "-preview") / (re.sub(r"[^0-9a-f]", "", q.get("id", ""))[:40] + ".wav")
                if not f.is_file():
                    raise FileNotFoundError("no such phrase: play it again")
                return self.send_file(f, "audio/wav", cache="private, max-age=600")
            if url.path == "/loop":                         # HERESY 1325: a loop cut from a take's own WAV, seamless
                d = take_dir(q.get("name", ""))
                src = take_audio.wav(d, CACHE)          # HERESY 3571: a take sung to MP3 too
                start, secs = float(q.get("start", "")), float(q.get("seconds", ""))
                box = CACHE / "loops"
                box.mkdir(parents=True, exist_ok=True)
                out = box / f"{d.name}-{start:.4f}-{secs:.4f}.wav"
                if not out.is_file():
                    takeloop.cut(src, start, secs, out)
                    for old in sorted(box.glob("*.wav"), key=lambda f: f.stat().st_mtime)[:-40]:
                        old.unlink(missing_ok=True)      # what the cache made, never a take's own
                return self.send_file(out, "audio/wav")
            if url.path == "/timing/recording":             # HERESY 1719: a recording's lyrics timing, as its job stands
                r = timing_recording_job(q.get("id", ""))
                return self.send(500 if r.get("status") == "failed" else 200 if r.get("status") == "done" else 202, r)
            if url.path == "/timing":                       # HERESY 1056: karaoke timing, as JSON, LRC or SRT
                r = timing_async(q.get("name", ""), q.get("force") == "1", q.get("cached") == "1")
                fmt = q.get("fmt", "json")
                if fmt in ("lrc", "lrcw", "srt") and "rows" in r:   # HERESY 1646: lrcw, every word timed
                    title = json.loads(Path(take_dir(q["name"]) / "meta.json").read_text(encoding="utf-8")).get("title", "")
                    text = timing.lrc(r["rows"], title) if fmt == "lrc" else timing.lrc_words(r["rows"], title) if fmt == "lrcw" else timing.srt(r["rows"])
                    data = text.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                return self.send(500 if r.get("status") == "failed" else 202 if r.get("status") else 200, r)
            if url.path == "/stereo/guard":                 # HERESY 2340: a workspace's takes against the base on the same cards, by their stereo
                return self.send(*stereo_guard.guard(KIT, OUTPUTS, CACHE, config_dir(), q))
            if url.path == "/train/datasets":               # HERESY 1063: LoRA training
                part = q.get("part", "")                    # HERESY 2726: in parts: the live runs, the others a page at a time, the sets
                if part in ("live", "done"):
                    return self.send(200, dict(training.runs(KIT, part, int(q.get("start") or 0), int(q.get("count") or 0)), part=part))
                if part == "sets":
                    return self.send(200, dict(training.datasets(KIT, with_runs=False), part=part))
                return self.send(200, training.datasets(KIT))
            if url.path == "/train/intake":                 # HERESY 3564: how far a folder of songs has come in
                return self.send(200, train_intake.state(q.get("id", "")))
            if url.path == "/train/scan":
                return self.send(200, training.scan(KIT, q.get("name", "")))
            if url.path == "/daw":                        # HERESY 1102: which DAWs this machine has
                return self.send(200, dawbridge.detect())
            if url.path == "/train/prepare":
                return self.send(200, training.prepare_status(q.get("name", "")))
            if url.path == "/train/run":
                return self.send(200, training.run_status(KIT, q.get("name", "")))
            if url.path == "/train/listen":                 # HERESY 1078: the listener's drafts for a set
                return self.send(200, training.listen_status(KIT, q.get("name", "")))
            if url.path == "/train/doctor":                 # HERESY 2351: the dataset doctor's report and where it stands
                return self.send(200, dataset_doctor.status(KIT, q.get("name", "")))
            if url.path == "/train/voice":                  # HERESY 1169: a raw folder's voice, measured
                return self.send(200, training.voice_status(KIT, q.get("name", "")))
            if url.path == "/topology":                      # HERESY 2085: Engine → Hardware → Topology; fresh: the Engine opened
                return self.send(200, topology.state(q.get("fresh") == "1", arc=lambda: [(i, b, n) for i, b, h, n, t in gpu_live._xe_cards()],
                                                     other=lambda: [(c["index"], c["bdf"], c["name"]) for c in gpu_live.others() if c.get("bdf")]))   # HERESY 3114
            if url.path == "/gpus":                          # HERESY 1091: which card does what; 2060: one look shared for 2 s
                return self.send(200, gpus_state())
            if url.path == "/gpus/read":                     # HERESY 3114: what reads which card and what it saw, for the tester's report
                return self.send(200, gpu_live.report())
            if url.path == "/machine":                       # HERESY 1304: the first start's scan
                return self.send(200, machine_state())
            if url.path == "/vocab/":                       # HERESY 1802: what user/vocab/ holds, for the ♪ sheet to lay over the First Wave's
                base, sets = KIT / "user" / "vocab", []
                for f in sorted(base.glob("*.json")) if base.is_dir() else []:
                    try:
                        v = json.loads(Path(f).read_text(encoding="utf-8"))
                        name = str(v.get("name") or (v.get("meta") or {}).get("name") or f.stem)
                    except (OSError, ValueError, AttributeError):
                        continue
                    sets.append({"url": "/lab/vocab/" + urllib.parse.quote(f.name), "name": name[:60]})
                return self.send(200, {"sets": sets})
            if url.path == "/collection/lora-notes":        # HERESY 1802: the user's notes on adapters, for the Creator's tips
                return self.send(200, {"notes": collection.load(config_dir()).get("lora_notes", {})})
            if url.path.startswith("/vocab/"):              # HERESY 1801b: a vocabulary of the user's own (user/vocab/NAME.json), for the vocabulary page
                base = (KIT / "user" / "vocab").resolve()
                f = (base / Path(urllib.parse.unquote(url.path[len("/vocab/"):])).name).resolve()
                if base not in f.parents or f.suffix != ".json" or not f.is_file():
                    raise FileNotFoundError("no such vocabulary here")
                return self.send_file(f, "application/json")
            if url.path.startswith("/guide/"):              # HERESY 1096: docs/GUIDE.md and its pictures, for the page's guide
                base = (KIT / "docs").resolve()
                f = (base / urllib.parse.unquote(url.path[len("/guide/"):])).resolve()
                if base not in f.parents or not f.is_file():
                    raise FileNotFoundError("no such page of the guide")
                kinds = {".md": "text/markdown; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml",
                         ".html": "text/html; charset=utf-8", ".json": "application/json",   # HERESY 1801: the First Wave's vocabulary, a page of the guide
                         ".vtt": "text/vtt; charset=utf-8", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".opus": "audio/ogg", ".m4a": "audio/mp4"}   # HERESY 3488: docs/tour, the Guided Tour's words and voices
                # HERESY 2139: with its validator (asked again each time: the guide is written between builds, a 304 when it was not)
                return byte_ranges.send(self, f, kinds.get(f.suffix.lower(), "application/octet-stream"), keyed=q.get("v", ""))
            if url.path == "/tour/voice":                   # HERESY 3589: which rooms of the tour have their voice here in a language that ships without one
                return self.send(200, tour_voice.state(KIT, q.get("lang", "")))
            if url.path.startswith("/tour/voice/"):
                lang, _, name = urllib.parse.unquote(url.path[len("/tour/voice/"):]).partition("/")
                return byte_ranges.send(self, tour_voice.file(KIT, lang, name), "audio/ogg", keyed=q.get("v", ""))
            if url.path == "/train/trash":                  # HERESY 1090: deleted runs, kept until emptied
                return self.send(200, training.trashed_runs(KIT))
            if url.path == "/train/file":                   # HERESY 1090: a checkpoint, downloaded under its loras/ name
                path, name = training.checkpoint_file(KIT, q.get("name", ""), q.get("file", ""))
                return self.send_file(path, "application/octet-stream", name)
            if url.path == "/train/trends":                 # HERESY 3113: the numbers the Trainer's «Trends» says in words
                d = train_trends.run_dir(training.paths(KIT)["runs"], q.get("name", ""))
                return self.send(200, train_trends.of_run(d, training.RUNS.get(d.name)))
            if url.path == "/train/log":
                if q.get("tail"):                           # HERESY 2208: the last lines, not the whole log (5.6 MB every 3 s)
                    data = training.log_tail(KIT, q.get("name", ""), int(q["tail"])).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                return self.send_file(training.log_file(KIT, q.get("name", "")), "text/plain; charset=utf-8")   # HERESY 2934: a run with no log said so
            if url.path == "/engine/where":                # HERESY 2936, 2936b: not /listen, the player's Opus stream (1851) above
                return self.send(200, listen.state(KIT))
            if url.path == "/engine/start":                # HERESY 3562
                return self.send(200, engine_start.state(KIT))
            if url.path == "/chain/batch":                  # HERESY 1562
                return self.send(200, dict(BATCH))
            if url.path == "/chain":                        # HERESY 1054: the chain's state for a take
                job = CHAINS.get(q.get("name", ""))
                if job:                                     # HERESY 1962: the step running says how far its job is, when the job says it
                    job = dict(job, now=time.time(), steps=[dict(s) for s in job.get("steps") or []])
                    for s in job["steps"]:
                        if s.get("status") == "running" and s.get("key"):
                            with jobs_lock:
                                pj = jobs.get(s["key"]) or {}
                            if isinstance(pj.get("progress"), (int, float)):
                                s["progress"] = float(pj["progress"])
                return self.send(200, dict(job, name=q.get("name", "")) if job else {"status": "none", "name": q.get("name", "")})
            if url.path == "/derived":
                with access_log.took("derived", q.get("name", "")):   # HERESY 2103
                    got = derived_list(q.get("name", ""))
                return self.send(200, got)
            if url.path == "/autoeq":                       # HERESY 3476: a take's versions B
                return self.send(200, eqb_list(q.get("name", "")))
            if url.path == "/autoeq/pick":                  # ?style=: the preset it asks for and the word that said so
                return self.send(200, autoeq.pick(q.get("style", "")))
            if url.path == "/autoeq/plan":                  # ?name=&preset=: the gain the version would have, nothing written
                return self.send(200, eqb_plan(q.get("name", ""), q.get("preset", ""), q.get("scope", "")))
            if url.path == "/daw/set":                      # HERESY 1470: the Refiner's DAW
                return self.send(200, daw_info(q.get("name", ""), q.get("set", ""))[1])
            if url.path == "/daw/insert":                   # HERESY 3122: the take's insert render, its steps
                return self.send(200, daw_insert_state(q.get("name", "")))
            if url.path == "/daw/exports":                  # G1-1: the projects exported from a set with the DAW's mix, for «Bring a stem back…»
                if not daw_next(q.get("scope", "")):         # 2.1.0's safety: only with Engine → Defaults → «DAW: next features» on
                    return self.send(403, {"error": daw_return.OFF})
                return self.send(200, daw_return.exports(*daw_info(q.get("name", ""), q.get("set", ""))))
            if url.path == "/daw/resing":                   # HERESY 3171: the take's re-sings from the DAW, newest first
                return self.send(200, daw_resing.state(q.get("name", ""), q.get("id") or None))
            if url.path == "/refiner/profiles":         # HERESY 1515: the Refiner's setups by name
                plugs = plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)[0]
                return self.send(200, dict(refiner_profiles.load(config_dir()), pipelines=refiner_profiles.pipelines(HERE, plugs)))   # HERESY 1553
            if url.path == "/audio/gateway":            # HERESY 3518: the analog gateway's desk
                return self.send(200, analog_desk.state(config_dir()))
            if url.path == "/audio/passport":           # HERESY 3518: ?id=[&picture=1]
                f = analog_desk.passport_file(config_dir(), q.get("id"), "png" if q.get("picture") else "json")
                if not f:
                    return self.send(404, {"error": "no such passport"})
                return self.send_file(f, "image/png" if q.get("picture") else "application/json", None, None, "")
            if url.path == "/audio/devices":            # HERESY 1512: the machine's audio interfaces and the gateway's choice
                return self.send(200, audio_io.devices(user_dir=config_dir()))
            if url.path == "/models/merges":           # HERESY 1494: what each merged backbone carries, from its file
                return self.send(200, merges.merges(KIT))
            if url.path == "/models/migration":        # HERESY 2330: the move of 2.0.6's folders into models/<room>/, its last sums
                return self.send(200, migrate_models.state(KIT))
            if url.path == "/take/peaks":               # HERESY 2997
                return self.send(200, take_peaks(q.get("name", "")))
            if url.path == "/take/wave":                # HERESY 2022
                return self.send(200, take_wave(q.get("name", ""), int(q.get("n", "1200"))))
            if url.path == "/take/bands":               # HERESY 2044
                return self.send(200, take_bands(q.get("name", ""), int(q.get("n", "600"))))
            if url.path == "/peaks":                    # HERESY 1487
                return self.send(200, file_peaks(q.get("name", ""), q.get("path", ""), int(q.get("n", "400"))))
            if url.path == "/daw/peaks":
                d, info = daw_info(q.get("name", ""), q.get("set", ""))
                k = (q.get("name", ""), info["set"], q.get("strip", ""), q.get("path", ""), int(q.get("n", "1200")))
                if k not in DAW_PEAKS:
                    DAW_PEAKS[k] = daw_kit.peaks(d, info, q.get("strip", ""), q.get("path", ""), int(q.get("n", "1200")))
                    while len(DAW_PEAKS) > 400:
                        DAW_PEAKS.pop(next(iter(DAW_PEAKS)))
                return self.send(200, {"peaks": DAW_PEAKS[k], "seconds": info["seconds"]})
            if url.path == "/c2pa":                     # HERESY 1489
                return self.send(200, c2pa_sign.status(config_dir()))
            if url.path == "/c2pa/file":
                data, head, said = c2pa_file(q)
                self.send_response(200)
                for k, v in head.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-C2PA", said)
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path == "/daw/mixes":                    # HERESY 1533: the working mix and the named ones of a set
                d, info = daw_info(q.get("name", ""), q.get("set", ""))
                return self.send(200, daw_mixes.load(daw_kit._inside(d, info["set"])))
            if url.path == "/daw/ir":                       # HERESY 1531: the room's impulse, as the render convolves with it
                key = (q.get("preset", "room"), int(q.get("rate", "48000")))
                if key[1] not in (32000, 44100, 48000, 88200, 96000):
                    raise ValueError("rate is 32000, 44100, 48000, 88200 or 96000")
                if key not in DAW_IR:
                    DAW_IR[key] = daw_mix.ir_wav(key[1], key[0])
                # HERESY 2139: by preset and rate, not its bytes: asked again each time (was a day) with its ETag, a 304 when unchanged, so an impulse
                # a newer lab makes is never heard old
                return byte_ranges.send_bytes(self, DAW_IR[key], "audio/wav")
            if url.path == "/daw/loudness":                 # HERESY 1755: the reference's loudness, block by block
                d, info = daw_info(q.get("name", ""), q.get("set", ""))
                src = daw_kit._inside(d, info["source"])
                key = (str(src), src.stat().st_mtime_ns)
                if key not in DAW_LOUD:
                    DAW_LOUD[key] = daw_kit.source_loudness(d, info)
                    while len(DAW_LOUD) > 16:
                        DAW_LOUD.pop(next(iter(DAW_LOUD)))
                return self.send(200, DAW_LOUD[key])
            if url.path == "/daw/grid":                     # HERESY 2313: the take's bar grid, heard once and kept beside it; its chords and keys
                return self.send(200, take_grid(q.get("name", "")))
            if url.path == "/daw/notes":                    # DAW Ф1 · 01's tail: the take's MuScriptor notes beside the score's (nothing transcribed here)
                return self.send(200, daw_notes(q.get("name", "")))
            if url.path == "/daw/notelane/instruments":     # DAW Ф3 · 08: the chips a note lane offers here, each that cannot play saying why
                return self.send(200, {"instruments": note_lanes.instruments(KIT), "windows": os.name == "nt"})
            if url.path == "/daw/notelane":                 # DAW Ф3 · 08: a note lane's version: its notes, instrument and pedal
                return self.send(200, note_lanes.version(take_dir(q.get("name", "")), q.get("path", "")))
            if url.path == "/daw/refs":                     # HERESY 2315: what may be the DAW's reference: this take's sounds, yours
                d = take_dir(q.get("name", ""))
                return self.send(200, {"take": daw_kit.take_sounds(q.get("name", ""), d, derived_list(q.get("name", ""))["derived"]),
                                       "own": daw_kit.refs_list(config_dir() / "references")})
            if url.path == "/daw/ref/loudness":             # HERESY 2315: a reference's loudness, block by block, as the source's
                src = daw_kit.ref_path(OUTPUTS, config_dir() / "references", q.get("spec", ""))
                key = (str(src), src.stat().st_mtime_ns)
                if key not in DAW_LOUD:
                    DAW_LOUD[key] = daw_kit.file_loudness(src)
                    while len(DAW_LOUD) > 16:
                        DAW_LOUD.pop(next(iter(DAW_LOUD)))
                return self.send(200, DAW_LOUD[key])
            if url.path == "/daw/ref/chunk":                # HERESY 2315: a stretch of a reference
                src = daw_kit.ref_path(OUTPUTS, config_dir() / "references", q.get("spec", ""))
                data = daw_kit.file_chunk(src, float(q.get("start", "0")), float(q.get("seconds", "10")))
                self.send_response(200)
                self.send_header("Content-Type", "audio/flac")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path == "/daw/play.wav":                 # HERESY 2865: the DAW's Forge way, the mix rendered in pieces
                try:
                    return daw_play.send_wav(self, q.get("id", ""), q.get("rev", ""), byte_ranges.span)
                except TimeoutError as e:
                    return self.send(503, {"error": str(e)})
            if url.path == "/daw/play/meters":              # HERESY 2865: the meters of the pieces made
                return self.send(200, daw_play.meters(q.get("id", ""), q.get("rev", ""), q.get("from", "0"), q.get("to", "0")))
            if url.path == "/daw/chunk":
                d, info = daw_info(q.get("name", ""), q.get("set", ""))
                data = daw_kit.chunk(d, info, q.get("strip", ""), q.get("path", ""), float(q.get("start", "0")), float(q.get("seconds", "10")))
                self.send_response(200)
                self.send_header("Content-Type", "audio/flac")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path == "/plugins/midi":                 # HERESY 1589: a plugin's MIDI script, its text (the page runs it in a worker)
                plugs, _ = plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)
                hit = [m for p in plugs if p["id"] == q.get("plugin", "") for m in p.get("midi") or [] if m["id"] == q.get("id", "")]
                if not hit:
                    return self.send(404, {"error": "no such MIDI script"})
                data = Path(hit[0]["script"]).read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path == "/plugins/page":                 # HERESY 2261: a plugin's own panel, its text (the page runs it while own plugins are on)
                plugs, _ = plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)
                hit = [p for p in plugs if p["id"] == q.get("plugin", "") and p.get("page")]
                if not hit:
                    return self.send(404, {"error": "no such page module"})
                data = Path(hit[0]["page"]).read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path == "/plugins/call":                 # HERESY 2261: a plugin's panel asks the plugin's own script
                return self.plugin_call("GET", q, b"", "")
            if url.path == "/plugins":                      # HERESY 1460: the Refiner's steps of one's own
                plugs, broken = plugin_kit.load_all(PLUGINS, BUILTIN_STEPS)
                return self.send(200, {"plugins": plugin_kit.public(plugs, q.get("next") == "1"), "errors": broken})   # 3176: next=1, the steps of 2.2.0 too
            if url.path == "/settings":
                if not q.get("scope", ""):                  # HERESY 3140: the Studio's own file only, never a test page's scope
                    notices_deliver()
                return self.send(200, settings_get(q.get("scope", "")))
            if url.path == "/presets":
                return self.send(200, presets_get(q.get("scope", "")))
            if url.path == "/catalog":                      # HERESY 1041: the Collection
                cat = collection.catalog(OUTPUTS, config_dir())
                try:                                        # HERESY 2327: and each take's finished clips, a card beside its song
                    cat["clips"] = videographer.clips_index(KIT)
                except (OSError, ValueError):
                    cat["clips"] = {}
                # HERESY 2729: with the validator of its bytes: a page that has this very catalog gets a 304 of a few bytes, not 4 MB again
                return byte_ranges.send_bytes(self, json.dumps(cat, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if url.path == "/catalog/sizes":                # HERESY 3341: each take's room on disk, never counted in the request (take_sizes.py)
                return byte_ranges.send_bytes(self, json.dumps(take_sizes.answer(OUTPUTS, collection.trash_dir(KIT)), ensure_ascii=False,
                                                               separators=(",", ":")).encode(), "application/json; charset=utf-8")
            if url.path == "/trash":
                return self.send(200, collection.trash_list(KIT, config_dir()))   # HERESY 3107: with each take's marks and note
            if url.path == "/section/live":              # HERESY 1414: the sections being replaced
                return self.send(200, {"live": section.live()})
            if url.path == "/section/job":               # HERESY 1425: one job as it stands, for the page to follow it to its takes
                st = section.job(q.get("id", ""))
                return self.send(200, st) if st else self.send(404, {"error": "no such job (ended more than ten minutes ago, or the lab restarted)"})
            if url.path == "/section/mark":              # HERESY 1414: what of a take was sung anew, for the player's mark
                return self.send(200, section.mark(q.get("name", "")) or {})
            if url.path == "/section/chains":            # HERESY 2812: a take's Section editor chains (failed, stopped, cut, done 7 days)
                return self.send(200, section.chains(q.get("name", "")))
            if url.path == "/collection/diamonds":       # HERESY 1166: the 💎 workspaces on Hugging Face
                return self.send(200, diamond.listing(KIT, OUTPUTS, config_dir(), refresh=q.get("refresh") == "1", quick=q.get("quick") == "1"))
            if url.path == "/update":                     # HERESY 1169: this version, the last look at GitHub's releases
                return self.send(200, updates.status(KIT, config_dir()))
            if url.path == "/update/log":
                return self.send(200, updates.log_tail(KIT))
            if url.path == "/writer/versions":              # HERESY 1519: the titles, or one title's versions (?id= or ?title=)
                if q.get("id") or q.get("title"):
                    return self.send(200, creator_versions.get(KIT, q.get("id", ""), q.get("title", ""), q.get("scope", "")))
                return self.send(200, creator_versions.listing(KIT, q.get("scope", "")))
            if url.path == "/writer":                       # HERESY 1047
                if q.get("id"):
                    return self.send(200, writer.get(KIT, q["id"], q.get("scope", "")))
                return self.send(200, writer.listing(KIT, q.get("scope", "")))
            if url.path == "/export":
                return self.send(200, collection.export_status(q.get("id", "")))
            if url.path == "/dawproject":                   # HERESY 1074; 2338 (the audit of 06.11.2026, 2.4): it writes the take's derived/, so a POST under the lease (below)
                return self.send(405, {"error": "a DAWproject is made by a POST /dawproject {name}: a GET changes nothing"})
            if url.path == "/exportfile":
                return self.send_file(collection.export_path(KIT, q.get("id", "")), "application/zip")
            if url.path == "/file":
                p, _ = source_of(q.get("name", ""), q.get("path", ""))
                return self.send_file(p, AUDIO_TYPES.get(p.suffix.lower(), "application/octet-stream"))
            if url.path == "/spectrum":
                r = spectrum_async(q.get("name", ""), q.get("source", ""), q.get("mode", "mono"), spec_shape(q))   # HERESY 1740: &mode=; 3289: &lift=&eq=
                if isinstance(r, Path) and _TL.by == "look":
                    return self.send(202, {"status": "ready"})       # HERESY 3573: the block itself under the one address the page's browser keeps it by
                if isinstance(r, Path):
                    # HERESY 3219 (Viktor 02.12.2026 on his mobile line): its validator (a spectrum asked again is a 304), and &z=1 gzipped
                    if q.get("z") == "1":
                        return self.send_file(spectrum_gz(r), "application/gzip", keyed="")
                    return self.send_file(r, keyed="")
                return self.send(500 if r.get("status") == "failed" else 202, r)
            self.send(404, {"error": "unknown path"})
        except NotYet as e:                  # HERESY 2103: not made yet, said as such
            self.not_yet(e)
        except cards_busy.CardTooSmall as e:              # HERESY 3533: said with its offer, as busy cards are
            self.send(409, {"error": str(e), **cards_busy.busy_of(e)})
        except FileNotFoundError as e:
            self.send(404, {"error": winx.said(e)})   # HERESY 2934: no «[Errno 2]» nor «[WinError 2]» in an answer
        except ValueError as e:
            self.send(400, {"error": str(e)})
        except Exception as e:           # the page shows it; the lab keeps running
            self.send(500, {"error": winx.said(e)})   # HERESY 2934

    # HERESY 2099: a quick write the page sends again with the same ?wid= (no answer came in its time: the line, not the lab) is answered with the
    # first one's answer, byte for byte, and done once (lab/write_once.py); one still at work is waited for, up to a minute
    def do_POST(self):
        w = write_once.wid(urllib.parse.urlparse(self.path).query)
        if not w:
            return self.post()
        again = write_once.begin(w)
        if again is None:
            self.wfile.record()
            try:
                return self.post()
            finally:
                write_once.end(w, self.wfile.recorded())
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if 0 < size <= 1024 ** 3:
                self.rfile.read(size)
        except (ValueError, OSError):
            pass
        if not again:
            access_log.trace(f"{self.command} {urllib.parse.urlparse(self.path).path}: sent again while the first is still at work (a minute)")
            return self.send(503, {"error": "the same write is still at work in the lab: its answer goes to the first sending"})
        access_log.trace(f"{self.command} {urllib.parse.urlparse(self.path).path}: sent again, answered as the first time ({write_once.code_of(again)})")
        self.wfile.write(again)
        self._code = write_once.code_of(again)

    def post(self):
        if self.refused():
            return
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        _TL.by = q.get("by", "")                                # HERESY 3573
        if url.path.startswith("/api/"):
            size = int(self.headers.get("Content-Length") or 0)
            if re.match(r"^/api/v\d+/takes/[^/]+/version$", url.path):   # DAW Ф5 · 07: a stem is no small JSON
                return self.api_stem(url, q, size)
            return self.api("POST", url, q, self.rfile.read(size) if 0 < size <= 64 * 1024 * 1024 else None)
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if size <= 0 or size > 1024 ** 3:
                raise ValueError("send the file as the body, up to 1 GB")
            body = self.rfile.read(size)
            # HERESY 2081 (Viktor 05.11.2026: «впиши в код Сторожа… глобально, как для браузера, так и для PWA… Нам хаос не нужен, и потенциальная порча json файлов пользователя.»): a POST that names
            # a page instance (?inst=) not holding its scope's lease writes nothing (lab/lease.py); the reads and the listening sent as POSTs pass, and
            # a request that names no page (an API client, a page from before) is untouched
            no = lease.refusal(url.path, q)
            if no:
                return self.send(409, no)
            if url.path.startswith("/radio/"):               # HERESY 3519: the Radio's orders, the owner's key asked there
                return radio.http(self, "POST", url.path, q, body)
            if url.path == "/lease":                     # HERESY 2081: the page's claim, beat, take and release
                return self.send(200, lease.post(q, body))
            if url.path == "/plugins/call":                 # HERESY 2261: a plugin's panel asks the plugin's own script
                return self.plugin_call("POST", q, body, self.headers.get("Content-Type") or "")
            if url.path == "/relay":                        # HERESY 2005: a question to a chat server for a page over https
                return self.relayed(*self.said_relay(q.get("to", ""), chat_relay.relay(q.get("to", ""), "POST", body,
                                                                                      self.headers.get("Content-Type") or "application/json")))
            if url.path == "/llm/v1/chat/completions":      # HERESY 1811: a question to the Studio's own writer, started if it sleeps
                code, out = writer_llm.chat(KIT, body)
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                return self.wfile.write(out)
            if url.path == "/llm/variant":                  # HERESY 1811: quality or compact; a test page changes nothing
                v = str(json.loads(body.decode("utf-8")).get("variant") or "")
                return self.send(200, writer_llm.status(KIT) if q.get("scope") else writer_llm.choose(KIT, v))
            if url.path == "/vram/unload":                  # HERESY 2899: {ids} (or all): let go, a busy one never; said back by room with its memory
                if q.get("scope"):
                    return self.send(200, {"freed": [], "busy": [], "unknown": []})
                ids = json.loads(body.decode("utf-8") or "{}").get("ids")
                return self.send(200, vram.release(KIT, [str(i) for i in ids] if isinstance(ids, list) else None))
            if url.path == "/llm/stop":                     # HERESY 1811: its card back now; the next question starts it again
                if not q.get("scope"):
                    writer_llm.stop("asked")
                return self.send(200, writer_llm.status(KIT))
            if url.path == "/llm/device":                   # HERESY 2463: where it runs (auto, cuda, arc, cpu) and the Arc's backend; a test page changes nothing
                d = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, writer_llm.status(KIT) if q.get("scope") else writer_llm.place(KIT, d.get("device"), d.get("backend")))
            if url.path == "/llm/count":                    # HERESY 2464: a question's tokens and the room left for its answer, before it is asked
                return self.send(200, writer_llm.count(KIT, body))
            if url.path == "/song/room":                    # HERESY 2942: {style, lyrics, abc, cot, length, context}: the music the window leaves this song
                return self.send(200, song_room.room(json.loads(body.decode("utf-8") or "{}"), KIT))
            if url.path == "/llm/cancel":                   # HERESY 2469: Stop in the Writing room: the answer in flight, or the wait for the Arc
                return self.send(200, writer_llm.cancel())
            if url.path == "/llm/yield":                    # HERESY 2463: the page's Generate: the writer leaves the Intel Arc first; a test page changes nothing
                if q.get("scope"):
                    return self.send(200, {"yielded": False})
                arc = writer_llm.yield_arc("the Studio's song")   # HERESY 2898: and a CUDA card the song's engine shares with it
                cuda = False if arc else writer_llm.yield_cuda("the Studio's song")
                # HERESY 3073 (the review): a reading of the Narrator on the Studio's Intel card gives it back too (it reads again after the song)
                rd = bool(reader and reader.yield_arc("the Studio's song"))
                return self.send(200, {"yielded": arc or cuda or rd, "card": "arc" if arc or rd else "cuda" if cuda else "", "reader": rd})
            if url.path == "/llm/hosts":                    # HERESY 2097: a host's switch, address or model; or, once, what a browser held before
                return self.send(200, llm_hosts.put(config_dir(), q.get("scope", ""), json.loads(body.decode("utf-8")), writer_llm.status(KIT)))
            if url.path == "/llm/key":                      # HERESY 2097: the OpenRouter key kept (or forgotten); the answer says only that one is kept
                return self.send(200, llm_hosts.set_key(config_dir(), q.get("scope", ""), json.loads(body.decode("utf-8")).get("key"), writer_llm.status(KIT)))
            if url.path == "/llm/openrouter/chat/completions":   # HERESY 2097: a question to OpenRouter, its key added here; a long answer holds this thread only
                code, out = llm_hosts.chat(config_dir(), q.get("scope", ""), body)
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                return self.wfile.write(out)
            if url.path == "/lora/bases":                   # HERESY 1960: as the GET, the catalog's ids in the body (the Studio's door refuses a long URL: 414)
                d = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, lora_bases.report(KIT, str(d.get("model") or ""), [str(x) for x in (d.get("ids") or []) if x]))
            if url.path == "/weights/check":                # HERESY 1289
                return self.send(202, weights.check(KIT))
            if url.path == "/weights/sums":                 # HERESY 3096: every sum not read yet, in a worker at the lowest priority; a test page reads none
                if q.get("scope"):
                    raise ValueError("a test page reads no sums: open the Studio without ?scope= to check the installed weights")
                return self.send(*weights_sums.start(KIT, config_dir(), LAB_PY))
            if url.path == "/pianoteq/preview":             # HERESY 1977: {state, kind} → the phrase played with it (cached by what it was)
                d = json.loads(body.decode("utf-8") or "{}")
                m = modartt.live(d.get("product") or q.get("product"))   # HERESY 2036
                f = m.preview(KIT, d.get("state") or {}, str(d.get("kind") or "chords"), CACHE / (m.SLUG + "-preview"))
                return self.send(200, {"id": f.stem, "url": "/lab/pianoteq/listen?id=" + f.stem + ("&product=" + m.SLUG if m.SLUG != "pianoteq" else "")})
            if url.path == "/handoff":                      # HERESY 1985: a page's settings, kept ten minutes for the https page it moves to
                return self.send(200, https_door.handoff_put(json.loads(body.decode("utf-8") or "{}"), self.headers.get("X-Remote-Addr", "")))   # 2177
            if url.path == "/pianoteq/activate":            # HERESY 1986: {serial} → Pianoteq activated through its own RPC; the serial kept nowhere
                if q.get("scope"):                          # a test page activates nothing
                    raise ValueError("a test page activates nothing: open the Studio without ?scope= to activate")
                d = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, modartt.live(d.get("product") or q.get("product")).activate(KIT, d.get("serial")))   # HERESY 2036
            if url.path == "/pianoteq/keep":                # HERESY 1977: {state, name} → the user's own Pianoteq preset, bank «Ruach Studio»
                d = json.loads(body.decode("utf-8") or "{}")
                if q.get("scope"):                          # a test page leaves the user's Pianoteq as it is
                    return self.send(200, {"name": str(d.get("name") or ""), "bank": pianoteq_live.BANK, "test": True})
                return self.send(200, modartt.live(d.get("product") or q.get("product")).keep(KIT, d.get("state") or {}, str(d.get("name") or "")))   # HERESY 2036
            if url.path == "/weights/fetch":                # HERESY 1289: on the user's word; a test page fetches nothing
                return self.send(202, weights.fetch(KIT, json.loads(body.decode("utf-8")), q.get("scope", "")))
            if url.path == "/tour/voice/fetch":             # HERESY 3589: on the user's word; a test page fetches nothing
                return self.send(202, tour_voice.fetch(KIT, json.loads(body.decode("utf-8") or "{}"), q.get("scope", "")))
            if url.path == "/tour/voice/stop":
                return self.send(200, tour_voice.stop(q.get("scope", "")))
            if url.path == "/weights/stop":                 # HERESY 3574: the fetch or the check under way ended by hand
                return self.send(200, weights.stop(KIT, q.get("scope", "")))
            if url.path == "/weights/access":               # night 11→12.11.2026: a licence-bound or gated extra's repos asked at their pins; nothing fetched, no token kept
                return self.send(200, weights.access(KIT, json.loads(body.decode("utf-8") or "{}")))
            if url.path in ("/places/move", "/places/relink"):   # HERESY 1261
                data = json.loads(body.decode("utf-8"))
                fn = places.move if url.path == "/places/move" else places.relink
                return self.send(202 if url.path == "/places/move" else 200, fn(data, q.get("scope", "")))
            if url.path in ("/restore/look", "/restore/start", "/restore/stop"):   # HERESY 3485: {from} looked at · {id, also} the yes · stop
                data = json.loads(body.decode("utf-8") or "{}")
                if url.path == "/restore/stop":
                    return self.send(200, restore.stop(q.get("scope", "")))
                return self.send(202, (restore.look if url.path == "/restore/look" else restore.start)(data, q.get("scope", "")))
            if reader and url.path == "/reader/transcribe":   # HERESY 2269: a recording as the body, its name and language in the query
                return self.send(202, reader.transcribe(body, q))
            if reader and url.path.startswith("/reader/"):   # HERESY 2241: the Reader room, each write under the lease as every other
                data = json.loads(body.decode("utf-8"))
                if url.path == "/reader/say":             # HERESY 2487: the scope it was asked from, for the Writer's document its takes link to
                    return self.send(202, reader.say(dict(data, doc_scope=q.get("scope", ""))))
                if url.path == "/reader/stop":
                    return self.send(200, reader.stop(data))
                if url.path == "/reader/voice":
                    return self.send(200, reader.voice_add(data))
                if url.path == "/reader/voice-remove":
                    return self.send(200, reader.voice_remove(data))
                if url.path == "/reader/voice-edit":     # HERESY 2885
                    return self.send(200, reader.voice_edit(data))
                if url.path == "/reader/unload":
                    return self.send(200, reader.unload())
                if url.path == "/reader/stress":          # HERESY 2256: the stresses an engine would read, shown before it reads
                    return self.send(200, reader.stress_preview(data))
                if url.path == "/reader/dict":
                    return self.send(200, reader.rs.dict_set(data))
                if url.path == "/reader/fix":             # HERESY 2257: a piece of a finished take read again, the take joined anew
                    return self.send(202, reader.fix(data))
                if url.path == "/reader/fix-pick":
                    return self.send(200, reader.fix_pick(data))
                if url.path == "/reader/fix-undo":
                    return self.send(200, reader.fix_undo(data))
                got = reader.route_post(url.path, data, q) if hasattr(reader, "route_post") else None   # HERESY 2263: its later writes, (code, body)
                if got is not None:
                    return self.send(got[0], got[1])
            if url.path.startswith("/artist/"):             # HERESY 1255: the Artist room
                data = json.loads(body.decode("utf-8"))
                if url.path == "/artist/civitai-look":       # HERESY 1360: what a Civitai link names; nothing downloaded
                    return self.send(200, civitai_fetch.look(KIT, str(data.get("ref") or ""), str(data.get("key") or ""), lora_cache()))
                if url.path == "/artist/civitai-fetch":      # HERESY 1360: an adapter from Civitai on the user's word, with their own key
                    if data.get("cancel"):
                        return self.send(200, civitai_fetch.cancel())

                    def fetched(rel, row):                   # its hash into the lab's cache: the library knows it at once
                        with LORA_LOCK:
                            cache = lora_cache()
                            cache[rel] = row
                            lora_cache(cache)
                        act_say(f"the Artist · the adapter {Path(rel).stem} fetched from Civitai into {rel.split('/')[0]}")
                    return self.send(202, civitai_fetch.start(KIT, data, q.get("scope", ""), fetched))
                if url.path == "/artist/draw":
                    needs_card("The Artist")                 # HERESY 3534: before the painter's files are looked for: fetching 20 GB would not help
                    return self.send(202, artist.draw(data))
                if url.path == "/artist/cover":
                    return self.send(200, artist.cover(data))
                if url.path == "/artist/upscale":            # HERESY 1322: a picture upscaled, as a run of its own
                    needs_card("The Artist's upscale")        # HERESY 3534
                    return self.send(202, artist.upscale(data))
                if url.path == "/artist/aside":              # HERESY 1321: pictures put aside or brought back, one or many
                    return self.send(200, artist.aside(data))
                if url.path == "/artist/star":               # HERESY 1257
                    return self.send(200, artist.star(data))
                if url.path == "/artist/note":               # HERESY 1428: a picture's note of one's own
                    return self.send(200, artist.note(data))
                if url.path == "/artist/protect":            # HERESY 1367: pictures never to the trash, nor deleted for good
                    return self.send(200, artist.protect(data))
                if url.path == "/artist/unload":             # HERESY 1370: the painters kept between runs, let go
                    return self.send(200, artist.unload())
                if url.path == "/artist/trash":                # HERESY 1372: {id, covers}
                    return self.send(200, artist.trash_run(data))
                if url.path == "/artist/covers":             # HERESY 1372: the takes whose cover is one of these pictures
                    rid = str(data.get("id") or "")
                    items = data.get("items") or ([{"id": rid, "file": p.get("file")} for p in (artist.read(artist.run_dir(rid)) or {}).get("pictures") or [] if p.get("kept")] if rid else [])
                    return self.send(200, artist.covers_of(items))
                if url.path == "/artist/stop":               # HERESY 1270
                    return self.send(200, artist.stop(str(data.get("id") or "")))
                if url.path == "/artist/restore":
                    return self.send(200, artist.restore(str(data.get("id") or "")))
                if url.path == "/artist/bin":                # HERESY 1337: given back, or deleted for good, on the user's word
                    return self.send(200, artist.bin_act(data))
                if url.path == "/artist/lora-trash":         # HERESY 1353: an adapter into the art's trash, with what lies beside it
                    with LORA_LOCK:
                        r = artist_loras.trash(KIT, str(data.get("id") or ""))
                    act_say(f"the Artist · the adapter {Path(r['id']).stem} into the art's trash (Trash (Art) gives it back)")
                    return self.send(200, r)
                if url.path == "/artist/lora-civitai":       # HERESY 1316: an adapter looked up on Civitai by its SHA-256 alone
                    with LORA_LOCK:
                        cache = lora_cache()
                        try:
                            return self.send(200, artist_loras.civitai(KIT, str(data.get("id") or ""), cache))
                        finally:
                            lora_cache(cache)
            if url.path in ("/waitguard/hold", "/waitguard/ref", "/waitguard/release"):   # HERESY 2319: a job the user chose to wait for
                data = json.loads(body.decode("utf-8") or "{}")
                fn = {"/waitguard/hold": waitguard.hold, "/waitguard/ref": waitguard.ref}.get(url.path)
                return self.send(200, fn(data) if fn else waitguard.release(data, job_cancel))
            if url.path == "/jobs/stop":                     # HERESY 3573: {key}: any job of the lab stopped, waiting or running
                return self.send(200, job_stop(json.loads(body.decode("utf-8")).get("key")))
            if url.path == "/jobs/cancel":                   # HERESY 1165: {key}: a waiting job off the queue
                return self.send(200, job_cancel(str(json.loads(body.decode("utf-8")).get("key") or "")))
            if url.path == "/take/edit":                     # HERESY 1356: {name, op: crop | remove | speed, spans, factor, abc, title}: a new take
                data = json.loads(body.decode("utf-8"))
                with cpu:
                    r = takeedit.make(OUTPUTS, str(data.get("name") or ""), data, take_dir)
                act_say(f"Edit · {r['title']} · {r['edited']['op']}: a new take of {r['seconds']:.0f} s")
                return self.send(200, r)
            if url.path == "/art/remove":                    # HERESY 1156, 2175 (H02): {name}: the picture taken off, under the lease as every write
                r = art_remove(str(json.loads(body.decode("utf-8") or "{}").get("name") or ""))
                return self.send(409 if r.get("error") else 200, r)
            if url.path == "/art/namesakes":                 # HERESY 1425: {name, to, replace}: a take's cover to its namesakes
                data = json.loads(body.decode("utf-8"))
                return self.send(200, art_to_namesakes(str(data.get("name") or ""), data.get("to") or [], bool(data.get("replace"))))
            if url.path == "/section/repeat":                # HERESY 1715: {name, a, b, lyrics, versions, section, abc}: a section sung once more
                data = json.loads(body.decode("utf-8"))
                return self.send(202, section.repeat(data.get("name"), data.get("a"), data.get("b"), data.get("lyrics"),
                                                     data.get("versions") or 2, data.get("section") or "", data.get("abc"),
                                                     data.get("gap") or 0, data.get("kind") or "repeat", data.get("bar")))   # HERESY 1717
            if url.path == "/timing/recording":             # HERESY 1719: {file, lyrics, audio}: the lyrics timed on a cover's source
                return self.send(202, timing_recording(json.loads(body.decode("utf-8"))))
            if url.path == "/section/window":                # HERESY 1757: {name, a, b, lyrics, versions, pre, post, loras}: a window anew, its own adapters
                data = json.loads(body.decode("utf-8"))
                return self.send(202, section.window(data.get("name"), data.get("a"), data.get("b"), data.get("lyrics"), data.get("versions") or 2,
                                                     data.get("pre", 2.0), data.get("post", 2.0), data.get("loras") or []))
            if url.path == "/section/chain":                 # HERESY 2811: the Section editor's queue as one take; {resume} · {discard} (2812)
                return self.send(*section.chain(json.loads(body.decode("utf-8") or "{}")))
            if url.path == "/section/cancel":                # HERESY 2812: {id}: the chain stopped at its step
                return self.send(200, section.cancel(str(json.loads(body.decode("utf-8") or "{}").get("id") or "")))
            if url.path == "/section":                       # HERESY 1414: {name, a, b, lyrics, versions, section}: a section sung anew
                data = json.loads(body.decode("utf-8"))
                return self.send(202, section.start(data.get("name"), data.get("a"), data.get("b"), data.get("lyrics"),
                                                    data.get("versions") or 2, data.get("section") or "", data.get("parts")))
            if url.path == "/regen":                         # HERESY 1160: {names}: made again with new seeds
                data = json.loads(body.decode("utf-8"))
                return self.send(202, regen([str(n) for n in data.get("names") or []], bool(data.get("same_seeds"))))
            if url.path == "/update":                     # HERESY 1169: {check, rc}: look now; {run: version}: update while nothing runs
                data = json.loads(body.decode("utf-8"))
                if data.get("run"):
                    busy = lab_busy()                       # HERESY 2320: the Videographer's workers too
                    return self.send(*updates.run(KIT, config_dir(), str(data["run"]), busy))
                return self.send(200, updates.check(KIT, config_dir(), data.get("rc")))
            if url.path == "/collection/diamonds":       # HERESY 1166: one 💎 workspace, on the user's word (409: it is here)
                data = json.loads(body.decode("utf-8"))
                return self.send(*diamond.fetch(KIT, OUTPUTS, config_dir(), str(data.get("name", "")), bool(data.get("restore"))))
            if url.path == "/c2pa":                          # HERESY 1489: the switch, the author, one's own certificate
                return self.send(200, dict(c2pa_sign.save(config_dir(), json.loads(body.decode("utf-8"))), **c2pa_sign.status(config_dir())))
            if url.path == "/history":                      # HERESY 2912: {op: play|heard|download|clear|drop|import, …}
                try:
                    return self.send(200, play_history.act(scoped("history", q.get("scope", "")), json.loads(body.decode("utf-8"))))
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/midi/score":                   # HERESY 2927: {name, midi (base64), title}: the score's MIDI laid on the take's heard beats
                d = json.loads(body.decode("utf-8") or "{}")
                name = str(d.get("name") or "")
                raw = base64.b64decode(str(d.get("midi") or ""))
                if not name or not raw:
                    return self.send(400, {"error": "say the take and send its score's MIDI"})
                grid, why = None, ""
                try:
                    grid = take_grid(name)
                except Exception as e:                      # said with the answer: the score's own tempo, never a silent «as before»
                    why = str(e) or e.__class__.__name__
                data, said = midi_export.retime(raw, grid, str(d.get("title") or "")[:120])
                return self.send(200, {"midi": base64.b64encode(data).decode("ascii"), "said": (why + "; " if why else "") + said,
                                       "bpm": (grid or {}).get("bpm") if grid and len(grid.get("beats") or []) >= 2 else None})
            if url.path == "/midi/export/cancel":           # HERESY 2913: {name}: the export under way stops (its pass too)
                return self.send(200, midi_export_cancel(str(json.loads(body.decode("utf-8")).get("name") or "")))
            if url.path == "/playback":                     # HERESY 1852: {name, at, seconds}; at null forgets the take
                data = json.loads(body.decode("utf-8"))
                return self.send(200, {"mark": playback_marks.mark(config_dir(), OUTPUTS, data.get("name"), data.get("at"), data.get("seconds") or 0)})
            if url.path == "/orchestra/map":                 # HERESY 1884: one group's instrument
                data = json.loads(body.decode("utf-8"))
                try:
                    return self.send(200, {"map": orchestra.set_map(KIT, str(data.get("group", "")), data.get("instrument"),
                                                                    take_dir(str(data["name"])) if data.get("name") else None)})
                except (ValueError, FileNotFoundError) as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/voice/off":                     # HERESY 3530: the switch turned off: the takes that wait are let go
                return self.send(200, {"dropped": voiceguard.drop()})
            if url.path in ("/collection", "/trash", "/export"):     # HERESY 1041
                data = json.loads(body.decode("utf-8"))
                if url.path == "/collection":
                    return self.send(200, collection.collection_post(config_dir(), OUTPUTS, data))
                if url.path == "/export":
                    return self.send(202, collection.export_start(KIT, OUTPUTS, [str(n) for n in data.get("names") or []],
                                                                  data.get("format", "flac"), bool(data.get("derived")), sign=c2pa_for,
                                                                  room=str(data.get("room") or ""),   # 1489; 2877: the room it was asked from
                                                                  card=(lambda d, b, kind, rel: take_card.put(d, b, kind, studio_version(), KIT, rel,
                                                                        str(c2pa_sign.load(config_dir()).get("author") or ""))) if data.get("card") is True else None))   # 3186 (2.2.0)
                op = data.get("op")
                if op == "move":
                    moved = collection.trash_move(KIT, OUTPUTS, [str(n) for n in data.get("names") or []], config_dir())
                    playback_marks.forget(config_dir(), moved["moved"])   # HERESY 1852: the guard: a take in the trash loses its place
                    return self.send(200, moved)
                if op == "restore":                    # HERESY 1996: back where it stood, its workspaces made again
                    return self.send(200, collection.trash_restore(KIT, OUTPUTS, data.get("items") or [], config_dir()))
                if op == "restore-all":                # HERESY 1996: the whole trash back, each where it stood
                    items = [{"day": i["day"], "name": i["name"]} for i in collection.trash_list(KIT)["items"]]
                    return self.send(200, collection.trash_restore(KIT, OUTPUTS, items, config_dir()))
                if op == "empty":                      # the page asks first; items or everything
                    out = collection.trash_empty(KIT, data.get("items"), config_dir=config_dir())     # 1368: the protected stay
                    if out["emptied"]:
                        forget_gone(out["emptied"])      # HERESY 2866: its Narrator run and the Artist's run drawn for it go with it
                    return self.send(200, out)
                if op == "gone":                       # HERESY 3514: takes the engine deleted for good, past the trash (the Library's own Delete)
                    there = collection.trash_names(KIT)
                    names = [str(n) for n in data.get("names") or [] if OUTPUTS.is_dir() and re.fullmatch(r"[\w.-]{1,160}", str(n)) and str(n) not in there and not (OUTPUTS / str(n)).exists()]
                    if names:
                        forget_gone(names)
                    return self.send(200, {"gone": names})
                raise ValueError("move, restore, restore-all, empty or gone")
            if url.path == "/score":                         # HERESY 1131: keep what the transcriber wrote
                d = take_dir(q.get("name", ""))
                abc = str(json.loads(body.decode("utf-8")).get("abc") or "")
                if not abc.strip() or len(abc) > 2_000_000:
                    raise ValueError("no score in the body")
                (d / "score-from-sound.abc").write_text(abc, encoding="utf-8")
                # HERESY 2359: which of the three wrote it, as the engine's answer named it (an unknown name: SheetSage2, as before);
                # HERESY 2377: by the page's names, Heretical and Refined (Standard for an engine that wrote with exact angles)
                who = {"sheetsage2-refined": "Refined", "sheetsage2-bf16": "Heretical",
                       "sheetsage2": "Standard"}.get(str(json.loads(body.decode("utf-8")).get("transcriber") or ""))
                meta = {"by": f"the transcriber ({who})" if who else "the transcriber (SheetSage2)", "made": time.strftime("%Y-%m-%d %H:%M")}
                Path(d / "score-from-sound.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
                return self.send(200, meta)
            if url.path == "/gpus/engine":                   # HERESY 3109: Engine → GPUs → Compute engine, saved alone (a machine without CUDA cards too)
                gpu_roles.save_engine(KIT, json.loads(body.decode("utf-8") or "{}").get("engine"))
                return self.send(200, gpus_state(fresh=True))
            if url.path == "/gpus/amd":                      # HERESY 3540: Engine → GPUs → «AMD: new paths (experimental)», saved alone
                gpu_roles.save_amd_new(KIT, json.loads(body.decode("utf-8") or "{}").get("on"))
                return self.send(200, gpus_state(fresh=True))
            if url.path == "/gpus":                          # HERESY 1091
                saved = gpu_roles.save(KIT, json.loads(body.decode("utf-8")), training.gpus(), [c[0] for c in gpu_live._xe_cards()])   # HERESY 2029: an Arc may hold the Studio
                return self.send(200, dict(gpus_state(fresh=True), saved_roles=saved))   # HERESY 2060: the roles just saved, looked at anew
            if url.path == "/studio/restart":
                return self.send(202, studio_restart())
            if url.path == "/dawproject":                   # HERESY 1134: with the page's MIDI of the score, as REAPER gets it
                data = json.loads(body.decode("utf-8"))
                name = str(data.get("name", ""))
                midi = base64.b64decode(data["midi"]) if data.get("midi") else None
                path, info = dawproject.build(KIT, OUTPUTS, name, midi=midi, cache=CACHE, marks=data.get("marks"),   # HERESY 2201: your markers
                                              midi_label="MuScriptor" if data.get("midi_from") == "muscriptor" else "Score",   # HERESY 2913
                                              daw=data["daw"] if isinstance(data.get("daw"), dict) else None)   # DAW Ф5 · 07: the DAW's mix out
                kept = daw_return.remember(OUTPUTS / name, info.get("mix"), path.name)   # what it printed, for «Bring a stem back…» (only with the mix)
                if kept:
                    info = dict(info, said=list(info.get("said") or []) + [kept])
                return self.send(200, dict(info, path=path.relative_to(OUTPUTS / name).as_posix(), bytes=path.stat().st_size))
            if url.path == "/daw/reaper":                 # HERESY 1104: the take as a REAPER project
                data = json.loads(body.decode("utf-8"))
                name = str(data.get("name", ""))
                midi = base64.b64decode(data["midi"]) if data.get("midi") else None
                path, info = rpp.build(KIT, OUTPUTS, name, midi=midi, cache=CACHE, marks=data.get("marks"),   # HERESY 2201: your markers
                                       midi_label="MuScriptor" if data.get("midi_from") == "muscriptor" else "Score",   # HERESY 2913
                                       daw=data["daw"] if isinstance(data.get("daw"), dict) else None)   # DAW Ф5 · 07: the DAW's mix out
                kept = daw_return.remember(OUTPUTS / name, info.get("mix"), path.name)   # what it printed, for «Bring a stem back…» (only with the mix)
                if kept:
                    info = dict(info, said=list(info.get("said") or []) + [kept])
                return self.send(200, dict(info, path=path.relative_to(OUTPUTS / name).as_posix(), bytes=path.stat().st_size))
            if url.path == "/lora/delete":                  # HERESY 1496: adapter files out of loras/ for good, a dry run first
                data = json.loads(body.decode("utf-8"))
                return self.send(200, training.delete_loras(KIT, [str(x) for x in (data.get("ids") or [])], data.get("dry", True) is not False))
            if url.path == "/perf/beat":                    # HERESY 1821: a minute with the Studio
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, perf.beat(str(data.get("kind", ""))))
            if url.path == "/perf/measure":                 # HERESY 1821: the folders and disks measured again
                return self.send(202, perf.measure())
            if url.path == "/video/plan":                   # HERESY 1824: cut from the take's timing (asked for first when it has none)
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                with asked_by(str(data.get("by") or "")):   # HERESY 3573: the page asks for the plan till the timing is there: only its first ask begins one
                    r = timing_async(name)
                if "rows" not in r:
                    if r.get("error"):
                        raise ValueError(r["error"])
                    return self.send(202, {"waiting": "timing", "status": r.get("status")})
                d = take_dir(name)
                return self.send(200, videographer.make(KIT, name, json.loads(Path(d / "meta.json").read_text(encoding="utf-8")),
                                                        json.loads(Path(d / "request.json").read_text(encoding="utf-8")), r["rows"]))
            if url.path == "/video/animatic":               # HERESY 1837: draw the take's animatic (its labels in the page's language)
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(202, animatic_async(str(data.get("name", "")), data.get("labels") or {}))
            if url.path == "/video/beats":                  # HERESY 1947: the cuts between shots on the take's beats {name[, undo]}; 2262: {name, how}
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                audio = source_of(name, "")[0]
                if not audio:
                    return self.send(404, {"error": f"no audio in {name}"})
                meter = None                                # HERESY 2247: the DAW's bar grid, from the take's request
                try:
                    from dawproject import tempo_meter
                    meter = tempo_meter(json.loads(Path(take_dir(name) / "request.json").read_text(encoding="utf-8")))
                except (OSError, ValueError):
                    meter = None
                how = str(data.get("how") or "") or None      # HERESY 2262: off, sections or beats
                if how and how not in videographer.CUTS_ON:
                    return self.send(400, {"error": "the cuts: off, sections or beats"})
                changes, why = None, ""
                if how != "off" and not data.get("undo"):      # where the take's music itself changes (1358), as the player's wave snaps to it
                    try:
                        with cpu:
                            changes = takechanges.changes(take_dir(name)).get("changes") or []
                    except Exception as e:                  # said with the answer: a failure is never «no change heard»
                        changes, why = None, str(e) or e.__class__.__name__
                grid, grid_why = None, ""                   # HERESY 2361: the cuts on the DAW's own bar grid of the take (bargrid, as its ruler shows it)
                if how != "off" and not data.get("undo"):
                    try:                                    # one at a time under its own lock, as the DAW asks it (/daw/grid)
                        grid = take_grid(name)
                    except Exception as e:                  # said with the answer: the bars as before, never «no grid»
                        grid, grid_why = None, str(e) or e.__class__.__name__
                return self.send(200, videographer.on_beat(KIT, name, audio, bool(data.get("undo")), meter, how=how, changes=changes, changes_error=why,
                                                           grid=grid, grid_error=grid_why))
            if url.path == "/video/edit":                   # HERESY 1946: the plan as an editor's project (OTIO, EDL, SRT and its media) in a zip
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                audio = source_of(name, "")[0]
                if not audio:
                    return self.send(404, {"error": f"no audio in {name}"})
                rows, title = None, ""
                try:
                    rows = timing_async(name, cached_only=True).get("rows")
                except (ValueError, FileNotFoundError, OSError):
                    rows = None
                try:
                    title = json.loads(Path(take_dir(name) / "meta.json").read_text(encoding="utf-8")).get("title") or ""
                except (OSError, ValueError):
                    pass
                return self.send(200, videographer.edit_bundle(KIT, name, audio, title, rows))
            if url.path == "/luts/fetch":                   # HERESY 2010: the RawTherapee film looks (422 MB, CC BY-SA 4.0), on asking
                return self.send(202, luts.fetch(KIT))
            if url.path == "/video/clip":                   # HERESY 1838: cut the take's clip from its shots' pictures
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(202, clip_ask(str(data.get("name", "")), data))   # HERESY 2982: read as the night queue reads it
            if url.path == "/video/reel":                   # HERESY 3513: make the take's reel
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(202, reel_ask(str(data.get("name", "")), data))
            if url.path == "/video/clip-stop":              # HERESY 3513: Stop for the clip or the reel being cut
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, film_stop(str(data.get("name", "")), data))
            if url.path in ("/video/film", "/video/film-off"):   # HERESY 3514: four answers and the Studio goes on by itself
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                if url.path == "/video/film-off":
                    return self.send(200, vg_film.off(KIT, name, FILM_OPS))
                return self.send(202, film_ask(name, data))
            if url.path in ("/video/night", "/video/night-off"):   # HERESY 2982: a clip's whole render as one order {name, at, frames, shoot, upscale, clip}
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                if url.path == "/video/night-off":
                    return self.send(200, vg_night.drop(KIT, name))
                # HERESY 3533, 3534: a night whose stage no card here can take looked for one every minute until the morning
                if data.get("frames"):
                    needs_card("The Artist")
                if data.get("shoot"):
                    needs_card("MiniMax H3", h3_shots.need_mb(str((data["shoot"] if isinstance(data["shoot"], dict) else {}).get("mode") or "draft")), "video-shoot", name)
                if data.get("upscale"):
                    u = data["upscale"] if isinstance(data["upscale"], dict) else {}
                    needs_card("SeedVR2", upscale_shots.need_mb(int(u.get("res") or 1080), str(u.get("model") or "7b")), "video-upscale", name)
                out = vg_night.add(KIT, name, data, check_clip=lambda c: clip_ask(name, c, check=True))
                act_say(f"{ACT_SAY['video']} · {name} · the night render: " + ", ".join(k for k in vg_night.STAGES if data.get(k))
                        + (f" at {data['at']}" if data.get("at") else " now"))
                return self.send(202, out)
            if url.path == "/video/frame":                  # HERESY 1838: a shot's picture from the Artist's runs {name, i, run, file}; {name, i, off} takes it off
                data = json.loads(body.decode("utf-8") or "{}")
                name, i = str(data.get("name", "")), data.get("i")
                if data.get("off"):
                    return self.send(200, videographer.frame_off(KIT, name, i))
                run, file = str(data.get("run", "")), str(data.get("file", ""))
                return self.send(200, videographer.frame_set(KIT, name, i, artist.picture(run, file)[0], {"run": run, "file": file}))
            if url.path == "/vst/reaudit":                  # DAW Ф4 · 06: a plugin that crashed audited anew, its crash on record dropped ({plugin})
                try:
                    return self.send(200, vst_host.reaudit(str(json.loads(body.decode("utf-8") or "{}").get("plugin", "")), KIT))
                except ValueError as e:
                    return self.send(422, {"error": str(e)})
            if url.path == "/nam/capture-add":              # HERESY 3012: a capture of the user's own (its bytes the body, ?name= its file's name)
                try:
                    return self.send(200, nam_amp.add(KIT, body, q.get("name", "")))
                except nam_amp.Refused as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/video/font-upload":            # HERESY 2394: a font from the system's (Local Font Access) or a file, its bytes the body
                return self.send(200, video_fonts.save(KIT, body, q.get("hint", "")))
            if url.path == "/video/clip-view":              # HERESY 2395: make the light copy of a clip made before it was made by itself
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(202, clip_view_async(str(data.get("name", "")), str(data.get("shape") or "16:9")))
            if url.path == "/video/frame-upload":           # HERESY 1838: a shot's picture from the user's disk, its bytes the body (?name=&i=)
                i = q.get("i", "")
                return self.send(200, videographer.frame_set(KIT, q.get("name", ""), int(i) if i.isdigit() else -1, body, "disk"))
            if url.path == "/video/hero-photo":             # HERESY 3516: the hero's face or full figure, its bytes the body (?name=&which=)
                return self.send(200, hero_photos.put(KIT, q.get("name", ""), q.get("which", ""), body))
            if url.path in ("/video/upscale", "/video/upscale-cancel"):   # HERESY 1876b: {name, shots, model 7b|3b, res 1080|1440}
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                if url.path == "/video/upscale-cancel":
                    return self.send(200, upscale_shots.cancel(KIT, name))
                needs_card("SeedVR2")                       # HERESY 3551: with no card at all fetching its files would not help
                gone = upscale_shots.not_here(KIT, str(data.get("model") or "7b"))   # HERESY 3157: as MiniMax H3's, before the cards
                if gone:
                    raise FileNotFoundError(gone)
                need = upscale_shots.need_mb(int(data.get("res") or 1080), str(data.get("model") or "7b"))   # HERESY 2324: 720p asks less; 2356: a batch of 45 more

                needs_card("SeedVR2", need, "video-upscale", name)   # HERESY 3533, 3534: no card, or none large enough: no «busy» and no wait

                def up_cards():
                    cards = more_gpus(need, most=3, role="jobs")
                    if len(cards) < 3 and h3_shots.release_idle(KIT):   # HERESY 2323: idle H3 workers give their cards back at once, not in ten minutes
                        cards += more_gpus(need, exclude=cards, most=3 - len(cards), role="jobs")
                    return cards

                def up_start(cards):
                    out = upscale_shots.start(KIT, name, [int(i) for i in data.get("shots") or []], str(data.get("model") or "7b"), int(data.get("res") or 1080), cards)
                    act_say(f"{ACT_SAY['video']} · {name} · SeedVR2 {data.get('model') or '7b'} {data.get('res') or 1080}p: {sum(len(j['shots']) for j in out['jobs'])} shot(s) on {len(out['jobs'])} card(s)")
                    return out
                # HERESY 3020 (the review: «no card free for SeedVR2 now» named no holder and offered nothing): no card, the holders said and a wait offered
                if data.get("hw") == "wait":
                    return self.send(202, dict(video_wait(name, "SeedVR2", need, up_cards, up_start), **upscale_shots.status(KIT, name)))
                cards = up_cards()
                if not cards:
                    return self.send(409, video_busy("video-upscale", name, need, f"no card free for SeedVR2 now: it needs about {round(need / 1024)} GB of one card"))
                out = up_start(cards)
                return self.send(202, dict(out, **upscale_shots.status(KIT, name)))
            if url.path in ("/video/frames", "/video/frames-cancel", "/video/hero"):   # HERESY 1913: the Artist draws the shots; the clip's hero
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                if url.path == "/video/frames-cancel":
                    return self.send(200, frames_job.cancel(KIT, name))
                if url.path == "/video/hero" and (data.get("photos") or data.get("delete_photos")):   # HERESY 3516
                    return self.send(200, hero_photos.delete(KIT, name) if data.get("delete_photos") else hero_photos.lay(KIT, name, data))
                if url.path == "/video/hero":
                    return self.send(200, frames_job.hero_off(KIT, name) if data.get("off") else frames_job.hero_set(KIT, name, data.get("run", ""), data.get("file", "")))
                needs_card("The Artist")                     # HERESY 3534
                out = frames_job.start(KIT, name, data.get("shots") or [], data.get("prompts") or {}, data.get("heroes") or [],
                                       data.get("refine", frames_job.REFINE), data.get("seed"), data.get("cards"))   # G10-3: «all», every free card
                act_say(f"{ACT_SAY['video']} · {name} · the Artist draws {out['total']} shot(s)")
                return self.send(202, out)
            if url.path in ("/video/shoot", "/video/shoot-cancel", "/video/shot-off", "/video/shot-try", "/video/shot-start", "/video/h3-stop"):   # HERESY 1868
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                if url.path == "/video/shoot-cancel":
                    return self.send(200, h3_shots.cancel(KIT, name, data.get("i")))
                if url.path == "/video/shot-off":
                    return self.send(200, videographer.shot_video_off(KIT, name, data.get("i")))
                if url.path == "/video/shot-try":           # HERESY 3517: another of the shot's tries in sight {name, i, file}
                    return self.send(200, videographer.shot_try(KIT, name, data.get("i"), str(data.get("file") or "")))
                if url.path == "/video/shot-start":         # HERESY 3543: where the shot starts in its video {name, i, start: s | null: found by itself}
                    return self.send(200, videographer.shot_start_set(KIT, name, data.get("i"), data.get("start")))
                if url.path == "/video/h3-stop":
                    return self.send(200, h3_shots.stop_workers(KIT))
                mode = str(data.get("mode") or "draft")     # HERESY 2356: draft at 1280 × 704, fast at 832 × 480, final; each its card's room
                if mode not in h3_shots.MODES:
                    return self.send(400, {"error": "draft, fast or final"})
                needs_card("MiniMax H3")                    # HERESY 3551: with no card at all fetching its many files would not help
                gone = h3_shots.not_here(KIT)               # HERESY 3157: not here said first, not «no card free» and a wait that would end in it
                if gone:
                    raise FileNotFoundError(gone)
                def h3_start(cards):
                    if data.get("lips"):                    # HERESY 3517: lips to the voice, three tries
                        out = lips_shoot(name, data, cards)["queued"]
                        act_say(f"{ACT_SAY['video']} · {name} · H3, lips to the voice: {len(out)} tries queued")
                        return out
                    out, no, plan = [], [], videographer.get(KIT, name)
                    for i in data.get("shots") or [data.get("i")]:
                        sh = videographer._shot_of(plan, int(i))
                        prompt = (data.get("prompts") or {}).get(str(i)) or data.get("prompt") or ""
                        why = hero_photos.hero_rules.refusal(plan.get("hero"), prompt)
                        if why:                             # HERESY 3516: one shot refused holds up no other
                            no.append(f"shot {int(i) + 1}: {why}")
                            continue
                        out.append(h3_shots.shoot(KIT, name, int(i), prompt, str(data.get("mode") or "draft"), cards, data.get("seed"), bool(data.get("first", True)),
                                                  str(data["size"]) if data.get("size") else None))   # HERESY 3514: none, the plan's own shape
                        del sh
                    if out:
                        act_say(f"{ACT_SAY['video']} · {name} · H3 {data.get('mode') or 'draft'}: {len(out)} shot(s) queued")
                    if no:
                        raise ValueError(no[0] + (f" · refused: {len(no)}, queued: {len(out)}" if len(no) + len(out) > 1 else ""))
                    for said in dict.fromkeys(q["said"] for q in out if q.get("said")):   # HERESY 2995: a plan that asked 2361's last frame, told so
                        act_say(f"{ACT_SAY['video']} · {name} · {said}")
                    return out
                need = h3_shots.need_mb(mode)
                needs_card("MiniMax H3", need, "video-shoot", name)   # HERESY 3533, 3534
                # HERESY 3020 (the review): no card and no worker of H3 alive to queue on: the holders said and a wait offered
                if data.get("hw") == "wait":
                    return self.send(202, dict(video_wait(name, "MiniMax H3", need, lambda: more_gpus(need, most=3, role="jobs"), h3_start), **h3_shots.status(KIT, name)))
                cards = more_gpus(need, most=3, role="jobs")
                if not cards and not h3_shots.has_worker(KIT, mode):
                    return self.send(409, video_busy("video-shoot", name, need, f"no card free for MiniMax H3 now: it needs about {round(need / 1024)} GB of one card"))
                out = h3_start(cards)
                return self.send(202, {"queued": out, **h3_shots.status(KIT, name)})
            if url.path == "/video/cuts":                   # HERESY 1864: the timeline's edits {name, cuts, parents} or {name, undo: true}
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                if data.get("undo") or data.get("redo"):      # HERESY 2268: the plan's history, a step back or forth
                    return self.send(200, videographer.history(KIT, name, redo=bool(data.get("redo"))))
                try:
                    rows = timing_async(name, cached_only=True).get("rows")
                except (ValueError, FileNotFoundError, OSError):
                    rows = None
                lyrics = json.loads(Path(take_dir(name) / "request.json").read_text(encoding="utf-8")).get("lyrics", "")
                return self.send(200, videographer.recut(KIT, name, data.get("cuts"), data.get("parents"), rows, lyrics))
            if url.path == "/video/split-long":             # HERESY 2356: a plan's shots longer than one H3 pass cut into pieces of one pass
                data = json.loads(body.decode("utf-8") or "{}")
                name = str(data.get("name", ""))
                try:
                    rows = timing_async(name, cached_only=True).get("rows")
                except (ValueError, FileNotFoundError, OSError):
                    rows = None
                lyrics = json.loads(Path(take_dir(name) / "request.json").read_text(encoding="utf-8")).get("lyrics", "")
                return self.send(200, videographer.split_long(KIT, name, rows, lyrics))
            if url.path == "/video/voice":                  # HERESY 2963: the Narrator's voice over the clip {name, take, at, duck}; {name, off} takes it off
                data = json.loads(body.decode("utf-8") or "{}")
                if data.get("off"):
                    return self.send(200, videographer.voice_set(KIT, str(data.get("name", "")), None))
                if reader is None:
                    return self.send(400, {"error": "the clip's voice is a take of the Narrator, and the Narrator is not in this Studio"})
                reader._reader_take(str(data.get("take", "")))   # a Narrator take, or refused aloud
                return self.send(200, videographer.voice_set(KIT, str(data.get("name", "")), data))
            if url.path == "/video/save":                   # HERESY 1824: the look and the scenes as the page edited them
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, videographer.save(KIT, str(data.get("name", "")), data))
            if url.path in ("/train/protect", "/train/delete-saves"):   # HERESY 1817: a run protected; its saves deleted one by one, as chosen
                data = json.loads(body.decode("utf-8"))
                if url.path == "/train/protect":
                    return self.send(200, training.protect(KIT, str(data.get("name", "")), bool(data.get("on", True))))
                return self.send(200, training.delete_saves(KIT, str(data.get("name", "")), data.get("files") or [], bool(data.get("loras"))))
            if url.path in ("/train/archive", "/train/delete", "/train/restore", "/train/purge", "/train/unpublish"):   # HERESY 1090
                data = json.loads(body.decode("utf-8"))
                if url.path == "/train/archive":
                    return self.send(200, training.archive(KIT, str(data.get("name", "")), bool(data.get("archived", True))))
                if url.path == "/train/delete":
                    return self.send(200, training.delete_run(KIT, str(data.get("name", "")), bool(data.get("loras"))))
                if url.path == "/train/restore":
                    return self.send(200, training.restore_run(KIT, str(data.get("id", ""))))
                if url.path == "/train/purge":
                    return self.send(200, training.purge_run(KIT, str(data.get("id", ""))))
                return self.send(200, training.unpublish(KIT, str(data.get("name", "")), str(data.get("lora", ""))))
            if url.path in ("/banks/builder/start", "/banks/builder/stop"):   # HERESY 2031: a step of a bank (clean on a card), or its stop
                data = json.loads(body.decode("utf-8"))
                if url.path == "/banks/builder/stop":
                    return self.send(200, bankbuilder.stop(str(data.get("bank", ""))))
                try:
                    r = bankbuilder.start(KIT, data, free_gpu)
                except RuntimeError as e:                    # no card has room now: said as the guard says it, the processor offered
                    return self.send(409, {"error": str(e), "processor": True})
                act_say(f"the Bank Builder · {data.get('bank')} · {data.get('step')}" + (f" on GPU{r['gpu']}" if r.get("gpu") is not None else ""))
                return self.send(202, r)
            if url.path == "/train/intake/file":            # HERESY 3564: one file of a folder of songs, its bytes the body
                return self.send(200, train_intake.put(KIT, q.get("id", ""), q.get("path", ""), body))
            if url.path in ("/train/intake/begin", "/train/intake/folder", "/train/intake/finish", "/train/intake/stop"):
                data, do = json.loads(body.decode("utf-8")), url.path.rsplit("/", 1)[1]
                if do in ("begin", "folder"):
                    return self.send(200, getattr(train_intake, do)(KIT, data, q.get("scope", "")))
                return self.send(200, getattr(train_intake, do)(KIT, data.get("id")))
            if url.path == "/train/doctor":                 # HERESY 2351: look at a raw folder before a run (a thread; the report kept)
                return self.send(202, dataset_doctor.start(KIT, json.loads(body.decode("utf-8"))))
            if url.path == "/train/voice":                  # HERESY 1169: measure a raw folder's voice
                return self.send(202, training.measure_voice(KIT, json.loads(body.decode("utf-8"))))
            if url.path in ("/train/prepare", "/train/run", "/train/stop", "/train/pause", "/train/resume", "/train/publish", "/train/listen", "/train/styles", "/train/pack"):     # HERESY 1063, 1067, 1078, 1626, 1659
                data = json.loads(body.decode("utf-8"))
                if url.path == "/train/pack":                # HERESY 1626: a prepared set packed into parquet (FLAC) or back; its state at GET /train/prepare
                    return self.send(202, training.pack(KIT, data))
                if url.path == "/train/listen":
                    return self.send(202, training.listen(KIT, data, free_gpu))
                if url.path == "/train/styles":
                    return self.send(200, training.apply_styles(KIT, data))
                if url.path == "/train/publish":
                    return self.send(200, training.publish(KIT, str(data.get("name", "")), str(data.get("file", ""))))
                if url.path == "/train/prepare":
                    return self.send(202, training.prepare(KIT, data))
                if url.path in ("/train/run", "/train/resume"):   # HERESY 3020 (the review): busy cards said with who holds them, for the page's dialog
                    try:
                        if url.path == "/train/run":
                            return self.send(202, training.train(KIT, data, free_gpu, more_gpus))   # HERESY 1631: and more cards
                        return self.send(202, training.resume_run(KIT, str(data.get("name", "")), free_gpu, more_gpus))
                    except cards_busy.CardsBusy as e:
                        small = isinstance(e, cards_busy.CardTooSmall)   # HERESY 3533
                        return self.send(409, {"error": str(e), "busy": e.offer("train", str(data.get("name", ""))).busy if small else
                                               cards_busy.offer("train", str(data.get("name", "")), e.need, e.holders, wait=False)})
                if url.path == "/train/pause":               # HERESY 1659: a stop the run is called paused by
                    return self.send(200, training.stop(KIT, str(data.get("name", "")), pause=True))
                if url.path == "/train/resume":              # HERESY 1659: the paused run again, from its last save
                    return self.send(202, training.resume_run(KIT, str(data.get("name", "")), free_gpu, more_gpus))
                return self.send(200, training.stop(KIT, str(data.get("name", ""))))
            if url.path == "/chain/batch":                  # HERESY 1562: one chain on many takes
                return self.send(202, batch_async(json.loads(body.decode("utf-8"))))
            if url.path == "/chain/batch/again":            # HERESY 3074: what a batch left when the cards were busy, with the card choice
                return self.send(202, batch_again(json.loads(body.decode("utf-8") or "{}")))
            if url.path == "/chain/batch/stop":
                BATCH["stop"] = True
                for it in BATCH.get("items") or []:          # HERESY 1962: the take in hand stops too, where it stands
                    if it.get("status") == "running":
                        chain_stop(it["name"])
                return self.send(200, dict(BATCH))
            if url.path == "/chain/stop":                    # HERESY 1962: {name}: the take's chain stopped where it stands
                return self.send(200, chain_stop(str(json.loads(body.decode("utf-8") or "{}").get("name", ""))))
            if url.path == "/chain":
                data = json.loads(body.decode("utf-8"))
                return self.send(202, chain_async(str(data.get("name", "")), data))
            if url.path == "/audio/gateway":                 # HERESY 1512: {out, in, rate}: the analog gateway's devices, kept in user/audio.json
                data = json.loads(body.decode("utf-8"))
                return self.send(200, {"gateway": audio_io.set_gateway(config_dir(), str(data.get("out") or ""), str(data.get("in") or ""), data.get("rate") or 0,
                                                                         {k: data.get(k) for k in ("kind", "out_ch", "in_ch", "tail_s", "gear")})})
            if url.path in ("/audio/find", "/audio/passport"):   # HERESY 3518: {top[, gear]}: a test of the loop, in the gear's own queue
                return self.send(202, {"job": analog_desk.start(url.path.rsplit("/", 1)[-1], json.loads(body.decode("utf-8") or "{}"), config_dir(), LAB_PY)})
            if url.path == "/audio/stop":                    # HERESY 3518: the sound that goes through the gear now, ended
                return self.send(200, {"stopped": analog_desk.stop() | hardware_stop()})
            if url.path == "/refiner/profiles":              # HERESY 1515: {op: save|delete, name, setup}: the profiles back
                data = json.loads(body.decode("utf-8"))
                if data.get("op") == "delete":
                    return self.send(200, refiner_profiles.delete(config_dir(), data.get("name")))
                return self.send(200, refiner_profiles.save(config_dir(), data.get("name"), data.get("setup")))
            if url.path == "/audio/loop":                    # HERESY 1514: {out, in, rate, level}: a tone out and back, measured
                data = json.loads(body.decode("utf-8"))
                with lamp.brief(6, "Loop test"):             # HERESY 3518: never between two passes of a print
                    return self.send(200, audio_io.loop(str(data.get("out") or ""), str(data.get("in") or ""), int(data.get("rate") or 48000), float(data.get("level") or -20)))
            if url.path == "/audio/balance":                 # HERESY 2002: {balance: [l, r], level}: the gateway's channel balance
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, {"gateway": audio_io.set_balance(config_dir(), data.get("balance"), data.get("level"))})
            if url.path == "/audio/monitor":                 # HERESY 1548: {out, rate}: the monitor kept in user/audio.json
                data = json.loads(body.decode("utf-8"))
                return self.send(200, {"monitor": audio_io.set_monitor(config_dir(), str(data.get("out") or ""), data.get("rate") or 0)})
            if url.path == "/audio/monitor/tone":
                return self.send(200, audio_io.monitor_tone(config_dir()))
            if url.path == "/audio/monitor/stop":
                return self.send(200, audio_io.monitor_stop())
            if url.path == "/audio/monitor/play":            # {name, source, at}: the take, or a file of its tree
                data = json.loads(body.decode("utf-8"))
                path, _tag = source_of(str(data.get("name", "")), str(data.get("source", "") or ""))
                if not path:
                    return self.send(404, {"error": "no audio"})
                return self.send(200, audio_io.monitor_play(config_dir(), path, float(data.get("at") or 0), str(data.get("label") or "") or None))
            if url.path == "/audio/probe":                   # HERESY 1512: {device, rate, seconds}: an input's floor in dBFS per channel
                data = json.loads(body.decode("utf-8"))
                with lamp.brief(6, "The input's floor"):     # HERESY 3518
                    return self.send(200, audio_io.probe(str(data.get("device") or ""), int(data.get("rate") or 48000), int(data.get("seconds") or 2)))
            if url.path == "/autoeq/make":                  # HERESY 3476: {names, preset («»: by each one's style), workspace}
                data = json.loads(body.decode("utf-8"))
                return self.send(202, eqb_many(data.get("names"), str(data.get("preset") or ""), q.get("scope", ""), str(data.get("workspace") or "")))
            if url.path == "/autoeq/watch":                 # {job, preset}: the engine's job whose takes get their B
                data = json.loads(body.decode("utf-8"))
                return self.send(202, eqb_wish(data.get("job"), str(data.get("preset") or ""), q.get("scope", "")))
            if url.path in ("/derived/delete", "/derived/restore", "/derived/empty"):   # HERESY 1527: {name, id, with_children} · {name, id} · {name}
                data = json.loads(body.decode("utf-8"))
                name = str(data.get("name", ""))
                if derived_busy(name):
                    return self.send(409, {"error": "a job runs on this take: its branches stay until it is done"})
                d = take_dir(name)
                if url.path == "/derived/delete":
                    try:
                        moved = derived_trash.delete(d, str(data.get("id", "")), bool(data.get("with_children")))
                    except derived_trash.HasChildren as e:
                        return self.send(409, {"error": str(e), "children": e.kids})
                    return self.send(200, dict(derived_list(name), moved=moved))
                if url.path == "/derived/restore":
                    return self.send(200, dict(derived_list(name), restored=derived_trash.restore(d, str(data.get("id", "")))))
                return self.send(200, dict(derived_list(name), emptied=derived_trash.empty(d)))
            if url.path == "/derived/mark":                  # HERESY 1504: {name, path, rating (1, -1, 0), fav}: the take's marks back
                data = json.loads(body.decode("utf-8"))
                name = str(data.get("name", ""))
                return self.send(200, {"name": name, "marks": derived_marks.mark(take_dir(name), str(data.get("path", "")), data.get("rating"), data.get("fav"))})
            if url.path == "/daw/mixes":                    # HERESY 1533: {name, set, working} · {…, save_as, state} · {…, delete}
                data = json.loads(body.decode("utf-8"))
                d, info = daw_info(str(data.get("name", "")), str(data.get("set", "")))
                sd = daw_kit._inside(d, info["set"])
                if "working" in data:
                    return self.send(200, daw_mixes.keep_working(sd, data["working"]))
                if "save_as" in data:
                    return self.send(200, daw_mixes.save_as(sd, data["save_as"], data.get("state")))
                if "delete" in data:
                    return self.send(200, daw_mixes.delete(sd, data["delete"]))
                return self.send(400, {"error": "working, save_as or delete"})
            if url.path == "/arrangement/voice":             # HERESY 3486: {of, job | take, ws, title, lane}
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(202, arrangement_voice_async(str(data.get("of", "")), str(data.get("job", "")), str(data.get("take", "")),
                                                              str(data.get("ws") or ""), str(data.get("title") or ""), data.get("lane") is True))
            if url.path == "/backing/finish":                # HERESY 2677: {name, path, transcriber, split, job | take, ws, title}
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(202, backing_finish_async(str(data.get("name", "")), str(data.get("path", "")), str(data.get("transcriber") or "heretical"),
                                                           data.get("split") is not False, str(data.get("job") or ""), str(data.get("take") or ""),
                                                           str(data.get("ws") or ""), str(data.get("title") or "")))
            if url.path == "/daw/grid":                      # HERESY 2313: {name, factor | downbeat | num | reset}: what the hand sets, kept
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, take_grid(str(data.get("name", "")), {k: data[k] for k in ("factor", "downbeat", "num", "reset") if k in data}))
            if url.path == "/daw/notelane":                  # DAW Ф3 · 08: {name, set, title, instrument, source, notes?, pedal?}: a note lane, rendered
                return self.send(200, notelane_create(json.loads(body.decode("utf-8") or "{}")))
            if url.path == "/daw/notelane/edit":             # DAW Ф3 · 08: {name, set, path, notes, instrument?, pedal?, span?}: its touched pieces
                return self.send(200, notelane_edit(json.loads(body.decode("utf-8") or "{}")))
            if url.path == "/timing/sections":               # DAW Ф1 · 01's tail: {name, sections}: the guessed lines placed by sections and rests
                return self.send(200, timing_sections(json.loads(body.decode("utf-8") or "{}")))
            if url.path == "/daw/ref":                       # HERESY 2315: a song of your own as a reference (the file as the body, ?file=NAME&title=)
                return self.send(200, daw_kit.refs_add(config_dir() / "references", q.get("file", ""), body, q.get("title", "")))
            if url.path == "/daw/ref/delete":                # HERESY 2315: {id}
                data = json.loads(body.decode("utf-8") or "{}")
                return self.send(200, {"own": daw_kit.refs_delete(config_dir() / "references", str(data.get("id", "")))})
            if url.path == "/daw/insert":                    # HERESY 3122: {name, set, lane, version, links, label, versions, hw}
                data = json.loads(body.decode("utf-8"))
                try:
                    return self.send(202, daw_insert_async(str(data.get("name", "")), data))
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/daw/resing":                    # HERESY 3171: {name, set, op, a, b, …} · {more|resume|stop|keep|discard: id}
                try:
                    return self.send(*daw_resing.start(json.loads(body.decode("utf-8") or "{}")))
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/daw/insert/stop":               # HERESY 3122: {name}: the insert's render stopped where it stands
                return self.send(200, chain_stop(str(json.loads(body.decode("utf-8") or "{}").get("name", "")) + INSERT_KEY))
            if url.path == "/daw/bounce":                    # HERESY 2316: {name, set, mix, versions, members, title, dry (2366)}
                data = json.loads(body.decode("utf-8"))
                return self.send(202, bounce_async(str(data.get("name", "")), str(data.get("set", "")), data.get("mix"), data.get("versions"),
                                                   data.get("members"), str(data.get("title", "")), dry=data.get("dry") is True))
            if url.path == "/daw/mix/stop":                  # HERESY 1539: {name, id}
                data = json.loads(body.decode("utf-8"))
                return self.send(200, daw_stop(str(data.get("name", "")), str(data.get("id", ""))))
            if url.path == "/daw/play":                      # HERESY 2865: {id?, name, set, mix, versions, ref, mono, at}
                data = json.loads(body.decode("utf-8"))
                d, info = daw_info(str(data.get("name", "")), str(data.get("set", "")))
                return self.send(200, daw_play.open_session(d, info, data, lambda spec: daw_kit.ref_path(OUTPUTS, config_dir() / "references", spec),
                                                            sys.executable))
            if url.path == "/daw/play/stop":                 # HERESY 2865: {id}
                return self.send(200, daw_play.close_session(json.loads(body.decode("utf-8")).get("id")))
            if url.path == "/daw/mix":                       # HERESY 1470: {name, set, mix, versions}
                data = json.loads(body.decode("utf-8"))
                return self.send(202, daw_async(str(data.get("name", "")), str(data.get("set", "")), data.get("mix"), data.get("versions"),
                                                bool(data.get("print")), bool(data.get("take")), str(data.get("mix_title") or "")))   # HERESY 1531; 3161; 3160
            if url.path == "/gate":                          # HERESY 1547: {name, source, params}
                data = json.loads(body.decode("utf-8"))
                try:
                    return self.send(202, gate_async(str(data.get("name", "")), str(data.get("source", "") or ""), data.get("params")))
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
            if url.path == "/plugin/run":                    # HERESY 1460: {name, source, plugin, step, params}
                data = json.loads(body.decode("utf-8"))
                return self.send(202, plugin_async(str(data.get("name", "")), str(data.get("plugin", "")), str(data.get("step", "")),
                                                   str(data.get("source", "") or ""), data.get("params")))
            if url.path == "/debug/bundle":                  # HERESY 2054: {events, salt, ua, screen, lang, since}: scrubbed, guarded, kept
                data = json.loads(body.decode("utf-8"))
                try:
                    ws = list((collection.load(config_dir()).get("workspaces") or {}).keys())
                except (OSError, ValueError, KeyError, AttributeError):
                    ws = []
                try:
                    cards = [{"name": c.get("name"), "total_mb": c.get("total_mb")} for c in (training.gpus() or [])]
                except Exception:  # noqa: BLE001 — a machine without cards still gets its journal
                    cards = []
                return self.send(200, debugbundle.bundle(KIT, OUTPUTS, data, ws, {"cards": cards}))
            if url.path == "/debug/send":                    # HERESY 2054: {id, note}: to the receiver, a ticket back; a test page sends nothing
                data = json.loads(body.decode("utf-8"))
                if q.get("scope"):
                    return self.send(200, {"ticket": "RS-TEST", "test": True})
                try:
                    return self.send(200, debugbundle.send(KIT, str(data.get("id", "")), str(data.get("note", "")), studio_version()))
                except (ValueError, FileNotFoundError) as e:
                    return self.send(400, {"error": str(e)})
                except RuntimeError as e:
                    return self.send(502, {"error": str(e)})
            if url.path == "/virtualdj":                     # HERESY 3483: {enabled, host, port, folder, seen_as}, any of them; nothing kept when refused
                try:
                    return self.send(200, virtualdj.put(config_dir(), q.get("scope", ""), json.loads(body.decode("utf-8") or "{}"), (KIT, OUTPUTS)))
                except virtualdj.Refused as e:
                    return self.send(409, {"error": str(e)})
            if url.path == "/virtualdj/send":                # HERESY 3483: {a[, b]}: exported, then the commands sent; no word comes back of a deck loaded
                try:
                    return self.send(200, virtualdj_send(json.loads(body.decode("utf-8") or "{}"), q.get("scope", "")))
                except virtualdj.Refused as e:
                    return self.send(409, {"error": str(e)})
            if url.path == "/debug/clear":                   # HERESY 2054: the kept ZIP gone (the page clears its own journal itself)
                return self.send(200, debugbundle.clear(KIT))
            if url.path == "/writer":
                return self.send(200, writer.post(KIT, json.loads(body.decode("utf-8")), q.get("scope", "")))
            if url.path == "/writer/versions":               # HERESY 1519: {op: keep|mark|delete|undelete, …}
                return self.send(200, creator_versions.post(KIT, json.loads(body.decode("utf-8")), q.get("scope", "")))
            if url.path == "/import" and bytes(body[:4]) == b"MThd":   # HERESY 3118: a MIDI file alone, a take made of it
                return self.send(200, import_midi_take(q.get("file", "song.mid"), q.get("title", ""), body, q.get("scope", "")))
            if url.path == "/stems/bring":                   # HERESY 3576: ?id=&n=&file=, a stem of one's own as the body; ?op=make {id, parts, title | take}; ?op=drop
                import stems_bring
                if q.get("op") == "make":
                    return self.send(200, stems_bring_make(json.loads(body.decode("utf-8") or "{}") or {}, q.get("scope", "")))
                if q.get("op") == "drop":
                    return self.send(200, stems_bring.drop(CACHE, q.get("id", "")))
                return self.send(200, stems_bring.part(CACHE, q.get("id", ""), q.get("n", "0"), q.get("file", "stem.wav"), body,
                                                        held=lambda path, b: _import_no_train(path, b, None)))
            if url.path == "/daw/project":                   # HERESY 3123: {title, bpm, meter, bars | seconds}: a DAW project of its own
                data = json.loads(body.decode("utf-8") or "{}") or {}
                return self.send(200, daw_project.new(OUTPUTS, data.get("title"), data, name_rule.check))
            if url.path == "/daw/audio":                     # HERESY 3123: a sound file of one's own as a lane (?name=&file=, the file as the body)
                return self.send(200, daw_audio_lane(q.get("name", ""), q.get("file", "audio.wav"), body))
            if url.path == "/daw/spectral":                  # G1-4: {name, set, lane, version, box: {t0, t1, f0, f1}, op: attenuate | heal, gain_db, scope}
                data = json.loads(body.decode("utf-8") or "{}") or {}
                if not daw_next(str(data.get("scope") or q.get("scope", ""))):   # 2.1.0's safety: only with Engine → Defaults → «DAW: next features» on
                    return self.send(403, {"error": spectral_edit.OFF})
                d, info = daw_info(str(data.get("name", "")), str(data.get("set", "")))
                return self.send(200, spectral_edit.edit(d, info, data.get("lane"), data.get("version"), data.get("box"), data.get("op"), data.get("gain_db")))
            if url.path == "/daw/version":                   # DAW Ф5 · 07: a stem back from another DAW as a version of a lane (?name=&set=&lane=&file=&from=, the file as the body)
                if not daw_next(q.get("scope", "")):         # 2.1.0's safety: only with Engine → Defaults → «DAW: next features» on
                    return self.send(403, {"error": daw_return.OFF})
                printed, stem = q.get("printed") or None, body   # the skeptic, 03.12.2026: «printed» rides in the body (printed_bytes=N), never the address
                if q.get("printed_bytes"):
                    printed, stem = daw_return.split_printed(body, q["printed_bytes"])
                return self.send(200, daw_version(q.get("name", ""), q.get("set", ""), q.get("lane", ""), q.get("file", "stem.wav"), stem, q.get("from", "file"),
                                                  printed, q.get("printed_from") == "export", q.get("export") or None))   # the lane menu's: what the export printed (G1-1: the one picked)
            if url.path == "/midi/lanes":                    # HERESY 3118: a MIDI file of one's own as the take's lanes
                r = midi_lanes_async(q.get("name", ""), q.get("file", "song.mid"), body)
                return self.send(202 if r.get("status") in ("queued", "running") else 500 if r.get("status") == "failed" else 200, r)
            if url.path == "/import":
                return self.send(200, import_track(q.get("file", "track.wav"), q.get("title", ""), body, q.get("parent", ""), q.get("what", ""),
                                                   q.get("realm", ""), q.get("workspace", ""), q.get("scope", ""),
                                                   card=q.get("card") == "1"))   # HERESY 2437; 2661: its scope's shelf; 3186: a take card read (2.2.0)
            if url.path in ("/backups", "/backups/now", "/backups/seen"):   # HERESY 2083 (Viktor 05.11.2026: «в Движок умолчанием пропиши ежесуточный/ежечасовой бекап json данных пользователя, с предвыбранной ротацией gz бекапов…»):
                data = json.loads(body.decode("utf-8") or "{}")         # the switches and the counts, Back up now, the notices said; a test page changes nothing
                if q.get("scope"):
                    return self.send(200, dict(backups.status(), test=True))
                if url.path == "/backups/now":
                    made = backups.snapshot("now")
                    return self.send(200, dict(backups.status(), made=made))
                if url.path == "/backups/seen":
                    return self.send(200, backups.seen(data.get("ids") or []))
                return self.send(200, backups.configure(data))
            if url.path == "/settings":
                return self.send(200, settings_put(body, q.get("scope", "")))
            if url.path == "/presets":
                return self.send(200, presets_put(body, q.get("scope", "")))
            if url.path == "/lyrics":
                return self.send(200, set_lyrics(q.get("name", ""), body.decode("utf-8")))
            self.send(404, {"error": "unknown path"})
        except cards_busy.CardTooSmall as e:              # HERESY 3533
            self.send(409, {"error": str(e), **cards_busy.busy_of(e)})
        except FileNotFoundError as e:
            self.send(404, {"error": winx.said(e)})   # HERESY 2934: no «[Errno 2]» nor «[WinError 2]» in an answer
        except ValueError as e:
            self.send(400, {"error": str(e)})
        except Exception as e:
            self.send(500, {"error": winx.said(e)})   # HERESY 2934

    def log_message(self, fmt, *args):
        sys.stderr.write("%s [lab] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))


# HERESY 1031: deleting a take removes its folder with everything derived from it; the lab's own
# measurements of it (spectrum, Whisper, artifacts in cache/) went on lying there. Dropped at
# start and every hour: a cache file stays while some take's name is its prefix.
CACHE_OWN, CACHE_OWN_PREFIX = {"artist-loras.json", "voiceguard-off"}, ("rec-",)   # HERESY 3548: voiceguard-off, the switch of the instrumentals' guard


def prune_cache():
    if not CACHE.is_dir():
        return 0
    takes = [p.name for p in OUTPUTS.iterdir() if p.is_dir()] if OUTPUTS.is_dir() else []
    if not takes:
        return 0                                       # no library in sight: never empty the cache for that
    gone = 0
    for f in CACHE.iterdir():
        # HERESY 3456 (the audit of 16.12.2026): the lab's own files beside the takes' caches are no take's: the adapters' hashes and Civitai's
        # answers (artist-loras.json, lora_cache) and a recording waiting for its Whisper turn (rec-<id>.*) were deleted every hour
        if f.name in CACHE_OWN or f.name.startswith(CACHE_OWN_PREFIX):
            continue
        if f.name.startswith("wav-") and f.is_file() and time.time() - f.stat().st_mtime < 6 * 3600:   # HERESY 3571: an MP3 take decoded: a Remaster may be reading it now (take_audio.py keeps their number)
            continue
        if f.is_file() and not any(f.name.startswith(t + ".") for t in takes):
            f.unlink()
            gone += 1
    return gone


def films_stopped(name):
    """HERESY 3514: the clip, the reel or a light copy being cut for a take deleted for good told to stop; whether one still runs."""
    with jobs_lock:
        mine = [j for k, j in jobs.items() if k.startswith(f"video:{name}:") and j.get("status") in ("queued", "running")]
        for j in mine:
            j["cancel"] = True
    return bool(mine)


# HERESY 2866 (the disk inventory of 19.11.2026): a take emptied from the trash left behind its Narrator run (reader/runs/<id>/: its pieces
# and its joined take), the Artist's run drawn for it, and its marks in collection.json (ratings, notes, 🔥, 💎, played…). Now they go with
# it: at once when the trash is emptied, and every hour (once at the lab's start) for whatever no take in the library or in the trash names.
def forget_gone(emptied=None, films=True):
    """emptied: the takes just emptied (their runs at once); None: the hourly pass (runs older than a day, the marks tidied). films=False (HERESY 3548): the
    trash emptied itself, asking nobody: the clips and reels stay in user/videos, with their plan, as in 2.2.2. Said in the log."""
    inbin = collection.trash_names(KIT)

    def present(n):
        return n in inbin or (OUTPUTS / n).exists()
    said = []
    if reader:
        try:
            ids = reader.prune_runs(present, emptied)
            if ids:
                said.append(f"{len(ids)} Narrator run(s) deleted ({', '.join(ids[:4])}{'…' if len(ids) > 4 else ''})")
        except Exception as e:  # noqa: BLE001 - the rest goes on; the log says what stopped it
            said.append(f"the Narrator's runs not pruned: {e}")
    try:
        roots = [OUTPUTS] + [d for d in collection.trash_dir(KIT).iterdir() if d.is_dir() and collection.DAY_RE.match(d.name)]
        ids = artist.prune_for_takes(present, roots, emptied)
        if ids:
            said.append(f"{len(ids)} Artist run(s) drawn for them to the Artist's trash ({', '.join(ids[:4])}{'…' if len(ids) > 4 else ''})")
    except Exception as e:  # noqa: BLE001
        said.append(f"the Artist's runs not pruned: {e}")
    try:                                               # HERESY 3514, 3516: its plan, pictures, videos, clips and reels, and its hero's photographs
        r = video_gone.forget(KIT, emptied if films else None, present, films_stopped)
        if r["gone"]:
            said.append(f"the films of {len(r['gone'])} take(s) deleted ({', '.join(r['gone'][:4])}{'…' if len(r['gone']) > 4 else ''})")
        if r["left"]:
            said.append(f"the films of {len(r['left'])} take(s) not all deleted yet, something still holds them; tried again within the hour ({', '.join(r['left'][:4])})")
    except Exception as e:  # noqa: BLE001
        said.append(f"the films not deleted: {e}")
    if emptied is None:
        try:
            got = collection.tidy_marks(KIT, config_dir(), OUTPUTS)
            if got:
                ws = got.get("workspaces") or {}
                parts = [f"{k} {len(v)}" for k, v in got.items() if k != "workspaces"]
                if ws:
                    parts.append(f"workspaces {sum(len(v) for v in ws.values())} in {len(ws)}")
                said.append("marks of takes neither in the library nor in the trash dropped: " + ", ".join(parts) +
                            f" (every name and value in user/{collection.DROPPED_LOG})")
        except Exception as e:  # noqa: BLE001
            said.append(f"the marks not tidied: {e}")
    for line in said:
        print(f"[lab] gone for good: {line}", file=sys.stderr, flush=True)
    return said


def prune_loop():
    while True:
        try:
            n = prune_cache()
            if n:
                print(f"[lab] cache: {n} measurement(s) of deleted takes dropped", file=sys.stderr, flush=True)
            collection.prune_exports(KIT)
            days = collection.load(config_dir()).get("trash_days", 0)
            if days:                                   # HERESY 1041: only when Viktor chose a term
                gone = collection.trash_empty(KIT, older_than_days=days, config_dir=config_dir())["emptied"]   # 1368
                if gone:
                    print(f"[lab] trash: {len(gone)} take(s) older than {days} days emptied", file=sys.stderr, flush=True)
                    forget_gone(gone, films=False)     # HERESY 2866: their runs at once, whatever their age; 3548: no film deleted unasked
        except Exception as e:
            print(f"[lab] cache prune: {e}", file=sys.stderr, flush=True)
        try:
            forget_gone()                              # HERESY 2866: the hourly pass, the first one at the lab's start
        except Exception as e:  # noqa: BLE001
            print(f"[lab] gone for good: {e}", file=sys.stderr, flush=True)
        time.sleep(3600)


def say_faults():
    """HERESY 3593 (the rehearsal of the Windows package, 30.12.2026: the lab ended once by itself with an access violation, 45 s after its first start, and
    nothing said where; in 14 starts after it never again): ended from inside, Python writes where each thread stood into the lab's own log. That is its
    stderr, or logs/lab.log where that is a window which closes with it (RuachStudio-console.cmd)"""
    import faulthandler
    try:
        f = sys.stderr
        if os.name == "nt" and f is not None and f.isatty():
            (KIT / "logs").mkdir(exist_ok=True)
            f = say_faults.log = open(KIT / "logs" / "lab.log", "a", encoding="utf-8")   # kept open: the handler writes to its number
        if f is not None:
            faulthandler.enable(f)
    except (OSError, ValueError, AttributeError, RuntimeError):
        pass


if __name__ == "__main__":
    say_faults()
    try:                             # HERESY 2330: an install of 2.0.6 moved into models/<room>/ before anything reads a weight (the engine's start waits on the same lock)
        migrate_models.auto(KIT, say=lambda s: print("[lab] " + s, file=sys.stderr, flush=True))
    except Exception as e:  # noqa: BLE001 - the lab starts all the same; the log says what stopped it
        print(f"[lab] the models' move stopped: {e}", file=sys.stderr, flush=True)
    import survivors                 # HERESY 2367: under its unit (KillMode=process) the lab ends what it started itself, H3 and SeedVR2 kept
    survivors.install(say=lambda s: print(s, file=sys.stderr, flush=True))
    threading.Thread(target=prune_loop, daemon=True).start()
    threading.Thread(target=act_watch, daemon=True).start()     # HERESY 1157
    threading.Thread(target=venv_look, daemon=True).start()     # HERESY 3021
    perf.start(KIT, OUTPUTS)         # HERESY 1821: the machine once a minute, the folders every six hours
    places.boot()                    # HERESY 1261: a folder linked back from the record, a missing one made, a dangling one said
    restore.sweep()                  # HERESY 3485: a bringing back cut short leaves no half song
    train_intake.sweep(KIT)          # HERESY 3564: nor a folder of songs half brought into the Trainer
    backups.start(KIT, OUTPUTS)      # HERESY 2083: the user's files checked (a broken one put back), then a snapshot every hour and every day
    collection.SAY = lambda s: print("[lab] " + s, file=sys.stderr, flush=True)
    try:                             # HERESY 2919c: the workspaces' emoji into their own field, once, before the first catalog
        collection.migrate_once(config_dir(), collection.SAY)
    except Exception as e:  # noqa: BLE001 - the lab starts all the same; the log says what stopped it
        print(f"[lab] the workspaces' emoji upgrade stopped: {e}", file=sys.stderr, flush=True)
    modartt.sweep(KIT)               # HERESY 1977, 2036: a Modartt server's folder left by a crash (its copy of the preferences) goes
    radio.setup(KIT, OUTPUTS, config_dir)     # HERESY 3519
    try:
        if radio.start().shown():               # Engine → Defaults → Broadcaster: off as shipped, and then no port is opened
            radio_room.start(KIT)
    except Exception as e:  # noqa: BLE001 - the lab starts all the same; the log says what stopped it
        print(f"[lab] the Radio did not start: {e}", file=sys.stderr, flush=True)
    https_door.start(KIT)            # HERESY 1985: the https door beside the lab, unless something answers on its port already
    threading.Thread(target=lambda: training.datasets(KIT), daemon=True).start()   # HERESY 2034: the raw folders counted once, ahead of the Trainer
    take_sizes.answer(OUTPUTS, collection.trash_dir(KIT))   # HERESY 3341: the takes' sizes counted once in their own thread, ready for the first tip
    print(f"[lab] heresy-lab on :{PORT} · outputs {OUTPUTS} · whisper {WHISPER_DIR}", file=sys.stderr, flush=True)
    training.resume(KIT)            # HERESY 1072: runs still going in their own units are watched again
    for r in _regen_pending():           # HERESY 1160: regenerations still owed their swap
        _regen_watch(r.get("job"), r.get("old"))
    EQB_WATCH.resume()                   # HERESY 3476: the wishes for a version B still owed
    owed = api.resume_filing(api_ctx())  # HERESY 1156: the API's takes still owed a workspace are watched again
    if owed:
        print(f"[lab] {owed} API job(s) still to file into their workspaces: watched again", file=sys.stderr, flush=True)
    # HERESY 1114: this machine only; the page reaches the lab through the engine (/lab/), which keeps out the world
    threading.Thread(target=h3_shots.collector, args=(KIT,), daemon=True,   # HERESY 1868: the H3 workers' shots set into their plans; 2323: and a
                     kwargs={"cards": lambda most, exclude: more_gpus(h3_shots.NEED_MB, exclude=exclude, most=min(3, most), role="jobs")}).start()   # free card given a worker
    threading.Thread(target=upscale_shots.collector, args=(KIT,), daemon=True).start()   # HERESY 1876b: and the upscales
    vg_night.start(KIT, {"more_gpus": lambda need, most, exclude: more_gpus(need, exclude=exclude, most=most, role="jobs"),   # HERESY 2982: the night queue
                         "clip": clip_ask, "clip_job": clip_job, "reel": reel_ask, "reel_job": reel_job, "say": act_say})   # HERESY 3514: the reel
    room = ThreadingHTTPServer((os.environ.get("LAB_HOST", "127.0.0.1"), PORT), Handler)   # listening from here on
    engine_start.lab_up(BORN)            # HERESY 3562
    room.serve_forever()
