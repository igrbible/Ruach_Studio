# Ruach Studio inside REAPER

Three actions for REAPER (ReaScript, Lua) that talk to the Studio's API on this machine or your network (docs/API.md). Sound goes one way, as the Studio's DAW rule says: songs come out of the Studio into REAPER, and no audio or project goes back in. What REAPER gives the Studio is what a song is made from: its words (the items' notes) and, when you want, its melody (MIDI items).

| action | what it does |
|---|---|
| **Ruach - Generate here** | asks the style, the length and the mode, makes the song in the Studio, and puts it on a new track at the time selection's start (or the edit cursor). The length is the time selection's when there is one. The lyrics come from the notes of the selected items (the REAPER project the Studio exports keeps every section's words there), or from the dialog, where ` / ` starts a new line. **Selected MIDI items are the song's melody** (below). REAPER stays free while the Studio works. |
| **Ruach - Bring a take** | finds takes in the Librarian by words (title or note; `*` and `?` work), optionally in one workspace, and puts the one you pick on a new track at the edit cursor. |
| **Ruach - Send stem to the Studio** (2.2.0, experimental: the Studio answers it only with Engine → Defaults → *DAW: next features* on) | renders the selected track from the song's start to its end at its lane's sample rate, before its fader (its fader at 0 dB, its pan centred, their envelopes and the master's set aside while it renders: the Studio's DAW has the lane's level and pan of its own), and sends it as a new version of the lane it was made from, beside the versions the lane has. It renders in 32-bit float, so a track that goes over full scale comes back unclipped. In a project the Studio exported the take and the lane are known (the project's notes name the take, the track's file `audio/NN-LANE.wav` the lane); in another, they are asked. Such a project's audio already carries what lay on each lane in the Studio (its trim, polarity, width, shift, silences and moves), and its notes say so lane by lane (`Ruach printed LANE: {…}`): that line goes with the stem, and the Studio sets those settings aside while the version plays, so nothing is heard twice. The Studio takes it at the lane's length (within 0.05 s) and sample rate, and says why when it does not. Every setting it touches (the render's, the solos, the master's, the track's) is put back. |
| **Ruach - Settings** | the Studio's address (`http://HOST:7777`), its token when the Studio asks one (`RUACH_API_TOKEN` on its machine), and the workspace songs from REAPER land in (*From REAPER*). Says whether the Studio answers. |

## A melody from REAPER

Select the MIDI items with the melody (and the items whose notes hold the words, if you want them too) and run *Generate here*: the dialog's last line says `midi: N notes · …` and the mode is `melody`. Their notes in the time selection, or the items' own span when there is none, go to the Studio as the song's score: the topmost track is sung, a second track is the instruments' melody (by name when a track is called *vocal*, *voice*, *melody*… or *instr*, *accomp*…). The song is placed where the melody starts and lasts as long.

- One note at a time a line: of notes starting together the highest is kept. A second track of **chords** is not given as a line (its top notes as the instruments' melody let an instrument take the tune); the instruments play freely around the sung line.
- The tempo and meter are the project's where the melody starts (a whole BPM); the key is the take's key snap when it is set to a major or minor scale, else the Studio guesses it from the notes.
- Start the time selection on a bar line: the score's bar 1 begins where the selection does.
- The new item's notes say how the Studio read it: meter, tempo, key and where it came from, which track sings.

Muted notes are left out; a looped item gives its notes once.

## Install

1. Copy this folder (all five `.lua` files together: `ruach_common.lua` is what the actions share; *Generate here*, *Bring a take* and *Settings* are 2.1.0's, *Send stem to the Studio* is 2.2.0's, experimental, answered only with Engine → Defaults → *DAW: next features* on) into REAPER's `Scripts` folder (*Options → Show REAPER resource path*), e.g. `Scripts/Ruach/`.
2. *Actions → Show action list → New action → Load ReaScript…*, and pick the three `Ruach - …` files (and *Send stem to the Studio*, 2.2.0's, experimental, if you turned its switch on).
3. Run **Ruach - Settings** once: the Studio's address, and see that it answers.

Needs `curl` (Linux and macOS have it; Windows 10 and later too). The audio lands in the project's folder, under `Ruach/` (an unsaved project: REAPER's default media folder).

## What it was checked with

REAPER 7.81 on Linux, the Studio on another machine of the network: *Generate here* made a 20-second take and placed it in 12 s (48 kHz, stereo, on a new track); *Bring a take* found and placed one in 2.5 s. With a melody (8 bars on a *Lead vocal* track and chords on *Piano*): a 19-second song placed at the selection's start in 10–14 s, every one of its 20 notes in the score as written (a dotted note, one held over a bar line), and the voice singing them: written back from the take's sound, 95–100% of the notes at their pitch. A waltz (3/4, no time selection) placed at the items' start. `heresy/tools/reaper-harness.lua` runs all of it without a person, under Xvfb (`RUACH_MIDI=1` or `waltz` writes the melody first). *Send stem to the Studio* (2.2.0, experimental; REAPER 7.81 on Linux, 2 December 2026): from a project the Studio exported (a 12-second excerpt of a song's eight stems), the Guitar track went over the network in 10 s and came back in the Studio as the version «From REAPER · Guitar» of its lane, the lane's 576,000 frames at 48 kHz, its sound the lane's stem sample for sample (the track's fader and pan set aside, as it renders before them); The round trip, the same day: the Drums lane exported at −6 dB trim, turned over, at half width, 10 ms later, with a silence and a moved stretch, sent back by the action and played again as the lane's version, nulls against what went out at −138.5 dBFS (REAPER's 32-bit render equal to the exported file sample for sample); with the trim at +18 dB the stem came back at +8.3 dBFS, unclipped. `heresy/tools/reaper-send-check.lua` runs the action against a stand-in of the API without REAPER (the token, the render's settings and their return, the notes' line sent as it stands, a refusal said).
