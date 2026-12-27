# The Analog Gateway: your song through your own gear

A take goes out of your sound card, through a real compressor, equalizer, preamp or effect, and is recorded back in the same moment. The Studio lines the return up with the source to the sample, checks it, brings it to a fair loudness and hangs it on the take's tree. This guide is for you if you own such a box and have never patched one into a computer.

На русском: [ANALOG-GATEWAY.ru.md](ANALOG-GATEWAY.ru.md). Our measurements of the compressor named here have a paper of their own: [VLA-III-GOLD-LION.md](VLA-III-GOLD-LION.md).

> **Experimental: how far it is tried (26.12.2026).** Proven on one real loop, on Linux: a PreSonus Studio 24c and an ART Pro VLA III, for two hours on a busy machine. Finding the loop, the passport, whole songs, stems, middle and side, a Stop in mid-song, two passes asked at once: all came back whole, with not one sample lost. The same song sent twice in a row comes back the same down to about −60 dB, and its return of that evening matches November's down to about −46. The evening also found ten faults in the gateway, all mended. **Not tried on real gear yet:** Windows, macOS, a mono box, an effect send, and a cable pulled out by hand. Those have met only a loop made of numbers. Start quietly, as this guide does, and tell us what you find.

### What you gain, and what you do not

You gain the box itself: the way its detector lets go, the harmonics of its tube or transformer, its equalizer's curve. The Studio does the dull part: levels, delay, crossed cables, a copy that never replaces the source.

You do not gain a repair. Gear makes a good take more itself. It does not take out a buzz, mend a wrong word, or open a muddy mix; a compressor often brings all three closer. Debuzz and the mix come first, the gear after them.

If you own no gear, nothing here is for you to buy. **Digital Gateway**, the step beside this one, has tape, console, tube and transformer in numbers.

### What you need

- **An audio interface with line inputs and line outputs.** Two of each for a stereo box, one of each for a mono box. Four outputs are better than two: then your monitors keep outputs 1 and 2, and the gear gets 3 and 4.
- **The gear**, with a line input and a line output.
- **Cables**: one for each arrow in the drawings below. Balanced TRS (a jack with two rings of black) or XLR where both ends have it; a plain guitar cable (TS) where the gear is unbalanced.
- **Time**: a pass lasts as long as the song. A mono box takes two passes.
- **A pencil or a phone's camera** for the knobs. Nothing in the computer remembers them.

Take one interface for both directions. Two interfaces have two clocks, and the clocks run apart; the Studio takes a small steady drift out, but one interface has none.

### The cables

**A stereo box: a compressor, an equalizer.** Out of the interface into the box, out of the box back into the interface. That circle is the loop.

```
   INTERFACE                              GEAR
 +---------------+                      +---------------+
 | LINE OUT 1  o-|------ cable 1 ------>|-o  IN  1 (L)  |
 | LINE OUT 2  o-|------ cable 2 ------>|-o  IN  2 (R)  |
 |               |                      |               |
 | LINE IN  1  o-|<----- cable 3 -------|-o  OUT 1 (L)  |
 | LINE IN  2  o-|<----- cable 4 -------|-o  OUT 2 (R)  |
 +-------+-------+                      +---------------+
         |
        USB
         |
     COMPUTER
```

**An interface with four outputs or more.** This is the comfortable way: the monitors never hear what the gear is given.

```
   INTERFACE
 +---------------+
 | LINE OUT 1  o-|------> monitor L
 | LINE OUT 2  o-|------> monitor R       GEAR
 |               |                      +---------------+
 | LINE OUT 3  o-|--------------------->|-o  IN  1 (L)  |
 | LINE OUT 4  o-|--------------------->|-o  IN  2 (R)  |
 | LINE IN  1  o-|<---------------------|-o  OUT 1 (L)  |
 | LINE IN  2  o-|<---------------------|-o  OUT 2 (R)  |
 +---------------+                      +---------------+
```

**A mono box: a channel strip, a preamp, a pedal.** Two cables. The Studio plays the left side, then the right.

```
   INTERFACE                              GEAR
 +---------------+                      +---------------+
 | LINE OUT 1  o-|--------------------->|-o  IN         |
 | LINE IN  1  o-|<---------------------|-o  OUT        |
 +---------------+                      +---------------+
```

An effect send (a reverb, a delay) is wired like the stereo box. Turn the effect fully wet: the Studio mixes the dry sound in by itself.

> **An echo or a long pre-delay.** The Studio takes the first sound that comes back for the loop's own delay and moves it to its place. With nothing dry in the return, the first echo of a delay lands on the note itself. Leave a trace of the dry sound in the effect, about a tenth: then the echo keeps its time.

### Levels, without the arithmetic

There are two usual line levels. Studio gear mostly speaks at **+4 dBu**, home and older gear at **−10 dBV**, about 12 dB quieter. Many boxes have a switch at the back. Neither is wrong; one setting drives the box harder than the other.

1. Put the interface's output knob where you can find it again, and leave it there. It is part of the sound now: it decides how hard the gear is hit.
2. Put the gear's output at 12 o'clock, and its bypass off.
3. Start with the interface's input gain at its lowest. Raise it only if the return is far too quiet.
4. **Use line inputs, not microphone or instrument ones.** On many interfaces the same socket is all three, with a switch. The instrument switch (INST, Hi-Z) stays off.

A **pedal** expects a guitar, which is far weaker than a line output. Turn the interface's output well down, start with **Never louder than, dB** at −30, and climb from there. A reamp box between them does it properly. A **microphone preamp** with no line input wants an attenuator (a pad) in front of it.

### What never to do

- **No headphones on your head, no loud monitors, on the gear's own card.** They may play whatever the gear is given: chirps, a sweep, tones, and a howl if the loop closes on itself. Turn them down before every test and every pass, or listen through another card.
- **No direct monitoring.** If the interface sends its inputs straight to its outputs, the gear's return goes back into the gear, round and round, and the loop howls. A Mix knob goes all the way to Playback; in a software mixer, mute the inputs. In Windows, «Listen to this device» stays off.
- **No phantom power (48 V).** Neither on the interface's inputs nor on the preamp. It is meant for microphones; a line output may not survive it.
- **Never a loudspeaker output into a line input.** The output that drives a cabinet or a passive speaker will burn it. Use the line or preamp output.
- **No plugging with the levels up.** Turn the interface's output down, plug, switch the gear on, wait for its thump, then turn up. Switch the gear off in the reverse order.
- **Do not open a tube unit.** Its voltages can kill, and some stay after the plug is out. A tube is changed by someone who knows how.

### Find the loop

Open **Refiner**, then the node **Audio I/O** at the canvas's bottom left.

1. **Out to the gear** and **In from the gear**: your interface, twice. **Rate**: 96 kHz if your interface has it, else 48, the takes' own. The Studio converts there and back. At 48 kHz an interface's converters turn the phase of the highest treble: ours turned 16 kHz by 80 degrees, and by 13 at 96. You will not hear that in the return alone; it matters when the gear is laid beside the source.
2. **What the gear is**: *two channels: a compressor, an equalizer*, *one channel: the left, then the right* or *an effect send: a reverb, a delay*. An effect send also asks for its **Tail, s**.
3. **Out sockets** and **In sockets**: the numbers your cables are in.
4. **Keep**. The tests use what is kept, so press it again after every change here.
5. Gear on, monitors and headphones down. Press **Find the loop**, read the question, **Play it**.

Two quiet chirps go out, one rising on channel 1 and one falling on channel 2, first at −48 dBFS. If nothing answers they go out louder, and never over −24. Within half a minute the answer stands under the button:

> The loop is whole: each output comes back on its own input, the right way up.

Under it a line of numbers: the gain of each side, the noise, and the level the chirps were heard at. **Gain** is what comes back against what went out. Anything from about −12 to +6 dB is comfortable. **Noise** around −90 dBFS or lower is quiet.

**What else it may say:**

| the Studio says | what it is | what to do |
|---|---|---|
| Nothing came back up to −24 dBFS… | no sound reached the input | is the gear on, not muted, the right input chosen? Swap one cable for one you trust |
| The input gives nothing but zeros… | a muted input, or on Windows and macOS no permission to use the microphone | allow the microphone in the system's privacy settings, start the Studio again |
| Channel 2 does not come back… | one cable, or one side of the gear is off | swap cables 2 and 1: if the fault moves, it is the cable |
| The cables are crossed… | output 1 returns on input 2 | swap the two plugs. A pass would put it right by itself |
| Both outputs come back on input 1… | a mono cable, or the gear sums its sides | look for a mono or link switch; a mono box is chosen in *What the gear is* |
| Channel 2 comes back upside down… | swapped pins in a cable, or a phase switch | a pass turns it right; for the gear's own switch, press it |
| Each side is heard on the other at −15 dB… | the two channels mix on the way | middle and side will not come out clean until it is found |
| The loop hums at 50 Hz… (or 60) | a ground loop, or a cable by a transformer | one power strip for everything; balanced cables; the cable away from power supplies. Never cut the earth pin |
| The loop's noise is −55 dBFS… | an input's gain is far up | gain down, the gear's output up |
| The gear gives 14 dB more than it gets… | the input will clip | the gear's output or the input's gain down |
| The return is −34 dB under the send… | a line switch at −10 dBV against +4 dBu, or an output knob at zero | the gear's output up, the switch at the back |
| The two sides come back 2.1 dB apart… | the knobs differ | set them by the knobs, the last decibel by the balance |
| The interface lost samples during the test… | the computer was late | a larger buffer in the interface's own panel, another USB port, fewer programs |

**The last decibel.** On Linux, **Loop test** plays a 1 kHz tone at −20 dBFS, which is louder than the chirps, so find the loop first. When the two sides return 0.05 to 1.5 dB apart, it offers **Balance the channels**: the louder side is lowered on the way back, by numbers. **Take the balance off** undoes it. A bigger difference is for the knobs.

### The first pass

1. Pick a take. A mix that is not yet at its ceiling is best.
2. Open the node **Analog Gateway**. Leave everything as it stands: *left and right*, 100 % gear, the send set by itself and never louder than −6 dB.
3. On a compressor, choose a low ratio (2:1 to 3:1), a slow attack, a middling release, and turn the threshold to its highest: no compression yet.
4. Monitors down. Press the button **Analog Gateway**. The song plays through the box in real time.
5. In the loudest chorus, bring the threshold down until the meter moves by 2 to 3 dB.
6. That pass was for your hands. Stop it with **Stop** in **Audio I/O**: nothing is written.
7. **With a compressor, fix the send now.** Untick **Set the send by itself** and write into **Send, dB** the send the pass had: its line says it (−9, say). Start again and let it run to the end.

Why step 7: left to itself, the Studio sets each send by the gain of the last clean pass, and a compressor's gain on a loud song is lower than on a quiet chirp. So the send creeps up from pass to pass: in our evening −9 dB, then −7, then −6. The threshold is a threshold against that send, so the same song would come back pressed a little differently each time. Gear that does not compress has no such trouble, and the send may set itself.

The return hangs on the take's tree under the name of its send (`analog gateway, send -6 dB`), and the line beside it says the gain, the noise and whatever was put right: crossed cables, a turned side, the drift of the clocks.

**Compare fairly.** With **Loudness** on *as it came* the return is brought to the source's loudness, so you do not choose the louder one. A compressor's return stands high in its peaks and may meet the ceiling first; then the line says by how much it stayed under, and ours stayed 2 to 4 dB under. Turn the source down by that much before you judge. Listen in **Compare**, or let **Before and after** measure the two. Prefer the source? Then the gear had nothing to add to this song, and that is an answer too.

**Hear it while it runs.** On Linux, with a second sound card, keep it as **The monitor** in **Audio I/O**: the return plays there while it is recorded. The monitor cannot be the gear's own card.

**When you have found your setting,** photograph the knobs, the interface's too, and write the send down beside the picture. Left alone, they bring the same sound back: see *It repeats*, below.

**Three ways to begin** stand in the list of pipelines beside **Run the way**. Each ends with *Before and after*.

- *Your own gear: gentle levelling*: the whole take, 2 to 3 dB off the loud parts.
- *Your own gear: warm bus*: press the box harder, 5 to 8 dB, and half of it is laid beside the untouched source.
- *Your own gear: drive it*: the send may climb to −1 dB, to push a tube or a transformer. If the input clips, the pass is refused: turn the gear's output down.

### The fields of the step

| field | what it does | leave it, unless |
|---|---|---|
| **Channels** | *left and right*, or *middle and side* | you want the voice and the width treated apart |
| **Gear in the mix, %** | 100 is the gear alone; less lays the source beside it | parallel compression (about 50), or an effect send (15 to 30) |
| **Set the send by itself** | finds the level at which the return peaks near −3 dBFS | you have found your setting |
| **By what** | *the peaks*, or *the loudness, after short tries*: up to three short passes of the loudest 20 seconds | you want the return as loud as the source from the gear's own knobs |
| **Never louder than, dB** | the ceiling of the send, −6 as shipped | unknown gear: lower. Driving a tube: higher |
| **Send, dB** | how much quieter than its file the take goes out | the box above it is unticked |
| **Loudness** | *as it came*, *as the gear gave it back*, *each channel as it was sent* | the two channels' knobs differ: the last one undoes the difference and keeps the colour |
| **If the loop fails** | *write nothing*, *keep the return, named FLAWED*, *go on with the source* | a long way of many takes: the last one lets it go on |

**Source** is the take or any file of its tree, one stem too. That is how a voice alone goes through the box with knobs of its own.

### The passport of your gear

**Measure the gear** in **Audio I/O** takes about half a minute: a silence, a slow sweep on each side, then a 1 kHz tone climbing in steps of 6 dB. Write its name into **Its name**, choose **Tones up to**: −24 dBFS the first time, −12 or −6 when you know the box. **Keep** the name if you want it next time. *An effect send* has no passport of this kind.

![A passport of a compressor made of numbers: response, harmonics by level, gain by level, left over right](guide/analog-passport.png "A passport. This compressor is a model in numbers, made to show how a passport reads; yours will be less tidy")

- **Response against 1 kHz.** How the box bends the tone when it is not pressed. A straight line is clean. This one loses 1.5 dB at 20 Hz: normal for transformers and tubes, and you will hardly hear it.
- **Harmonics of 1 kHz.** The colour. The solid line is the second harmonic, an octave up: thick and warm. The dashed line is the third: harder, more edge. As a rule of thumb, a line at −60 dB is barely there, at −40 you hear colour, at −30 it is an effect. At the left, at the quietest tones, the line reads the noise; do not look for meaning there.
- **Gain by the level sent.** Flat means the box is at rest. Where the line bends down, compression begins: here between −24 and −18 dBFS. This is the most useful picture of the four: send your music so that its loud parts stand just past the bend.
- **Left over right.** Two channels are never twins. A flat line off the zero is for the knobs or the balance. A line that bends means the sides compress differently: link them.

**What a passport is not.** Its levels are what the computer sends, not volts, so your interface's knobs are in every number. The interface's own noise and distortion are in it too: loop a cable from output to input and measure that first, to know what is not the box. And a tone held 0.7 s is too short for a slow compressor: at −18 dBFS ours showed 0.1 dB of compression on short tones and 1.0 on a tone of five seconds. Do not read a true ratio or true times here.

Make one passport for the setting you like, and one a year later. A tired tube shows itself.

### When the tube is warm

Give it half an hour, though our own tube hardly needs it. On 26 December we listened to it from minute 5 to minute 31: its gain moved by 0.02 dB and its second harmonic by 0.7 dB at most. The optical cell takes longer: over the next forty minutes it let go of another 0.2 to 0.7 dB under a loud tone. What the first five minutes do, we have not seen.

Your box may be different, and it is easy to ask: measure it at 30 minutes, and again at 50, touching nothing. If the two passports agree, it was warm.

### Middle and side

Choose *middle and side*. What is common to both speakers (voice, kick, bass) goes through channel 1, what differs (width, reverb, doubled guitars) through channel 2, and they come back as left and right.

- **Switch the box's Stereo Link off.** Linked, the voice would press the width down.
- Press the middle by 2 to 3 dB and leave the side alone, and the voice sits steadier while the width stays.
- The side is usually far quieter. The Studio lifts it for the trip, by 18 dB at most, and takes the lift off after.
- Listen in mono at the end. The middle is what a phone's speaker plays.

A mono box can do it too: the middle, then the side, with the same knobs for both.

### One stem after another

**Analog Gateway, by stems** wants a set from **Stems**. Its **Passes**:

- *one by one, both channels*: every stem has a pass of its own, so the bass does not pull the voice down. Each comes back as a version of its stem for the DAW, with a mix of them all. Eight stems are eight songs of time.
- *two: lead and music left, backing and music right* and *two: voice and music, lefts then rights*: channel 1 has a voice's knobs, channel 2 the music's. Switch Stereo Link off. **Link left and right** in the step keeps the music's picture still, since its two sides go one after the other. The first of the two wants a set with Lead Vocal and Backing Vocals apart: eight stems; without them the Studio takes the second way and says so.

There is no pause between the passes, so the knobs are the same for all of them. For knobs of its own, send one stem through **Analog Gateway** with that stem as **Source**.

One send serves the whole set, by its loudest stem, so the balance stays. The noise of eight passes adds up, by about 9 dB.

If one pass of a set fails, the finished ones are lost with it. For a long set choose *go on with the source*: a stem that failed stays as it was, the others still pass.

### When something goes wrong

A pass that is dead, lost a side, clipped, hums or lost samples is not written. The source is never touched. The step says why:

| it says | what to do |
|---|---|
| nothing came back… | the gear is off, muted, or a cable is out. **Find the loop** names the side |
| channel 2 did not come back… | its cable, the gear's switch for that side |
| something came back, but it is not the take… | the wrong input; or an effect: choose *an effect send* in **Audio I/O** |
| the input clipped… | lower the gear's output or the interface's input; not the send, unless you want less drive |
| samples were lost on the way… | larger buffer, another USB port, close other programs, no USB hub |
| the end of the return is missing… | the recording was cut short: the same cure |
| the interface went silent 1:05 into the pass… | it was unplugged or lost its power (Windows and macOS say it so; on Linux the output or the input refuses) |
| the gear would play for 5 hours… | a step lasts 3.6 hours at most: cut the source into parts |
| a pass of 120 minutes needs about 33 GB of memory… | the whole song is held in memory while it is lined up: cut the source into parts |
| channel 1 fell silent at 1:32 | a loose plug, or a gate in the gear |
| the loop hums… | see the table above |
| the two interfaces' clocks wander apart unevenly… | one interface for both ways |
| the output refused… or the input refused… | another program holds the interface. On Linux the refusal names it: «Device or resource busy; chrome (process 12345) holds it». A browser page with an open player can hold the card, even a silent one: close that page, or make another card the system's default output |
| no analog gateway is chosen… | choose the output and the input in **Audio I/O**, then **Keep** |
| the gear is busy… | **Loop test** says it while another pass or test is running: one at a time, on the whole machine |

*Keep the return, named FLAWED* keeps a clipped or humming return for your ears. A return without the take in it is not kept, whatever you choose.

**You hear it, and the Studio says nothing:**

- **It came back quieter than it left.** The gear let the peaks through, and the Studio turned the whole down to keep them under −0.3 dBTP; the line beside the return says by how much. Put the gear before the loud end of the way, then **True-peak ceiling** or **Remaster**.
- **It sounds the same.** The meter never moved, or the send is too low for this box. Look at the bend in its passport.
- **It pumps, the words sink.** Too much: raise the threshold, slow the attack, or lay it under the source at 50 %.
- **The picture leans or wanders.** Stereo Link on; then the balance.
- **Hollow, thin, phasey in the mix with the source.** Before it mixes the two, the Studio turns the return's phase back to its source, so a converter, a tube or an equalizer does no harm. It cannot do that for gear whose phase moves, a chorus or a phaser: 100 % there, or an effect send.

**A tape machine: not in one pass, for now.** A deck never runs at exactly its speed, and the gateway expects two clocks that agree far better than that. In our model 60 millionths of drift were taken out cleanly, and 300 millionths (three hundredths of a percent) were refused as lost samples; slow wow came back as «not the take». Record the song to tape, play the tape back into any recorder, and bring that file in by **Import a Track**. With no tape running, switched to its input, a deck is an ordinary box, and its electronics go through the gateway like any other.

### Our example: the ART Pro VLA III

Ours is a two-channel compressor: an optical cell that presses, then a tube stage that colours. Its factory 12AT7 was changed on 13.11.2026 for a **Genalex Gold Lion ECC81/12AT7**, the golden lamp. These are Viktor's own places of the knobs, found by ear and then measured. The whole story, with the numbers, is in [VLA-III-GOLD-LION.md](VLA-III-GOLD-LION.md).

**How to count.** The knobs click, 30 clicks from stop to stop. Turn a knob to the left stop, that is 0, and count to the right. Three clicks are about an hour of the clock, and 12 o'clock falls between 15 and 16.

**The golden middle**, the setting we live with:

| knob | clicks from the left stop | by the clock | what it does there |
|---|---|---|---|
| **Threshold** | 16 | just past 12 | the cell wakes in the loud places only |
| **Ratio** | 12 | 11 o'clock | a little under 3:1 on the panel |
| **Attack** | 20 | 1:30 | slow: the front of a hit gets through |
| **Release** | 27 | almost 4 o'clock | long: the level holds from hit to hit |
| **Output**, channel one: Master | 24 | 3 o'clock | how loud the song comes back, no colour |
| **Output**, channel two: Balance | between 15 and 16 | 12 o'clock | left against right |

Voice in and lit: the tube. Comp out: the compressor is on (in and lit it is bypassed). Stereo Link in and lit. The switch at the back out, at −10 dBV. The send is −6 dB: untick **Set the send by itself**, write it into **Send, dB**, and see that **Never louder than, dB** allows it.

![Channel one of the VLA III: Threshold just past 12, Ratio at 11, Attack and Output at half past one, Release almost at 4, the Voice button lit](guide/vla-1-channel-one.jpg "Channel one, the master. The photograph is of 13 November, with Output still at click 20; now it stands at 24, at 3 o'clock")

![Channel two of the VLA III: the Balance knob points straight up, Voice is lit](guide/vla-2-channel-two.jpg "Channel two. In Stereo Link only its Balance and its Voice button matter; press Voice on both channels")

**What the meters show.** The lights in the middle are the input: the bar is the average, the single light above it the last peak. The needles are the output. The row of lights under each needle is what you set the threshold by: the yellow 0 lights when the sound has reached the threshold, the red ones count the decibels taken off.

![Both needles between −3 and −2, the input peak at 0, only the yellow 0 lit in both rows of gain reduction](guide/vla-4-at-the-threshold.jpg "At the threshold: the yellow 0 is lit on both channels, nothing is taken off yet")

![Channel two in a loud place: the needle at −3, the yellow 0 and the red −1 and −2 lit](guide/vla-5-two-decibels.jpg "A loud place: the red −1 and −2 are lit, the cell holds about 2 dB")

Both pictures were taken in the softer form of the golden middle: Output at 20, the send at −9 dB. There the box takes 1.5 to 2.1 dB on average. At −6 dB the same knobs take 3.1 to 3.7, and the red lights run further left. Output and the send go together: 24 with −6, or 20 with −9.

**The interface** is part of the setting. Ours is a PreSonus Studio 24c with **Main at 3 o'clock**, both input gains at about 9:15 and the Mixer knob at Playback. The monitors play from another card.

![The front of the Studio 24c: both input gains a little over 9 o'clock, Main at 3 o'clock, Mixer at Playback, 48V not lit](guide/vla-6-interface.jpg "Main is how hard the box is hit. Once your setting is found, leave these knobs alone")

**Four more places we keep.** Everything not named is as in the golden middle; Output is at 12 o'clock.

| setting | Threshold | Ratio | Attack | Release | send | what it does |
|---|---|---|---|---|---|---|
| **light touch** | 15–16, 12 o'clock | 6–7, 9 o'clock | 3, 8 o'clock | 15–16, 12 o'clock | −6 dB | about 1 dB of compression on average |
| **long release** | 15–16, 12 o'clock | 6–7, 9 o'clock | 15–16, 12 o'clock | 27–30, 4 to 5 o'clock | −6 dB | more even, the calmest peaks |
| **hard press** | 16, just past 12 | 12, 11 o'clock | 20, 1:30 | 27, almost 4 | −6 dB | the golden middle's own press with a quieter return, for dense mixes |
| **tube alone** | 30, the right stop | any | any | any | −3 dB | the colour, and no compression |

**On your unit the clicks will mean something else.** A threshold is a threshold against your interface's output, and we have measured one VLA III, so we cannot say by how much another differs. Do it by the lights: Threshold to the right stop, the loudest chorus playing, then left until the yellow 0 lights, and on until the red −1 and −2 light in the loud places. The tube differs too: our two were 3 to 5.5 dB apart in the second harmonic. It changes the colour, not the compression.

**What we measured, and what it is good for:**

- **The golden middle stands close to its ceiling.** At −6 dB the return peaked at −0.4 dBFS on one song and −1.0 on another. At −3 dB it clipped, 154 samples in the loudest 20 seconds. The first time, send −9.
- **It repeats.** On 26 December two passes in a row differed by −58 to −64 dB, and with nobody touching a knob for six weeks the same two songs came back like November's down to −46 and −43 dB: a difference of half a percent and of less than one.
- **It does not lower the peaks.** On both songs the loud and quiet parts came 3.5 dB closer, and the peaks stood 3.1 and 2.2 dB *higher* over the loudness than before (some 0.6 dB of it is the loop itself, measured in Bypass). The cell is slow, the hits pass. A limiter is still needed after it.
- **More compression, less colour.** The tube stands after the cell. Press hard and the tube gets less. Want colour: raise the threshold, raise the send.
- **Output is only loudness.** 17 dB of it changed the second harmonic by 0.6 dB at most. Set it for the return, not for the tone.
- **The switch at the back is a drive switch.** Pressed to +4 dBu, the loop got only 0.7 dB quieter, while the tube and the cell got 8.5 to 9 dB less to do.
- **The release is slow.** At the golden middle half the compression is still there 1.3 to 1.4 s after a loud tone, and it is gone after five. That is why it sounds calm, and why it suits a whole song better than a drum.
- **The golden lamp against the factory one:** the second harmonic is about 3 to 5.5 dB stronger, distortion and noise together about one and a half to nearly two times higher at the usual levels (0.25 and 0.33 % at −18 dBFS). Noise, response and compression are the same. This is one tube against one tube, not one make against another.
- **By ear:** soft; hand claps lost their metal; Stereo Link is cleaner than two free channels; Solid State, no. None of these comparisons was blind.

### What it does to a song

| it can | it does not |
|---|---|
| bring the verse and the chorus closer | lower the peaks: that is a limiter |
| thicken a voice, a bass, a whole mix with harmonics | make a dull recording bright |
| take the hard edge off claps and cymbals, sometimes | cure sibilance or the buzz of the render: **Debuzz**, **Voice tamer** |
| make stems sit together when they go through one box | unmask a muddy mix: that is the DAW |
| give a whole album one character | mend a wrong word, a wrong note, a clipped source |

Every trip also adds a little: the converters, the box's noise, a trace of the lowest bass. One good pass is worth more than three.

A good order: **Debuzz**, **Stems**, the **DAW** if you mix, **Analog Gateway**, then **Remaster** or **True-peak ceiling** last.

### Windows, macOS, Linux

- **Linux** plays through ALSA and needs nothing new (alsa-utils: `aplay`, `arecord`). If the card is busy, the desktop's sound holds it: make another card the default. On a machine without a sound server a card belongs to one program at a time, and a browser page with an open player may take it: the refusal names the program.
- **Windows and macOS** go through PortAudio, which the Studio's installer brings (**Engine**, then **Update**). Allow the microphone: to the system every input is one. **Find the loop**, **Measure the gear** and the passes run there. **Loop test**, the input's floor, the balance and the monitor are Linux's for now.

One pass at a time goes through the gear on the whole machine, whichever page or Studio asked for it. The others wait in line and say their number. **Stop** in **Audio I/O** ends what plays at once.
