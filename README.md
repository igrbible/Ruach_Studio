# All-in-One Ruach Studio · The Ultimate YuE2 Studio · Full-fledged Music Production Suite · Your own on-premises multi-GPU workhorse

**Ruach Studio — a free, open-source, local AI music generator (an open alternative to SUNO), powered by [YuE2-RS-FTW-4.6B](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2).**

<p align="center"><img src="src/brand/ruach-banner.png" alt="Ruach Studio · OSEM: Open Source, Engaged &amp; Musical" width="860"></p>

<p align="center"><b>OSEM</b> <i>(say it: awesome)</i> · Open Source, Engaged &amp; Musical</p>

<p align="center"><a href="https://ruachstudio.art">Website</a> · <a href="https://github.com/igrbible/Ruach_Studio">GitHub</a> · <a href="https://huggingface.co/goldhub/Ruach_Studio_Models_v2">Models on Hugging Face</a> · <a href="https://github.com/igrbible/Awesome-YUE2">Awesome YUE2</a> · <a href="docs/GUIDE.md">The guide</a></p>

> Ruach Studio is open music generation that runs on your own hardware: the model, the score, the adapters and every take stay yours, and nothing is rented by the token. Open models are now good enough to stand on their own, and what was missing is the Studio around them: that is what we build, in the open. Music should be free to make and to share: whoever has no voice, no instrument and no studio still has the right to lay their thoughts and feelings onto sound.

## INSTRU PRO V9.0.1 (this branch)

**Reference base: Ruach Studio v2.2.0** (tag `v2.2.0`, commit `339c85ec`).
This branch carries the INSTRU PRO V9.0.1 work built on that exact version; no
migration toward 2.2.1 has been performed.

What it adds (all on top of v2.2.0):

- **Instru panel** — dedicated instrumental tab (instrument palette, chords/progressions,
  arrangement controls, live ABC-error diagnostics), files `heresy-instru-pro.js` and
  `heresy-instru-draft.js`.
- **Hybrid merge & reprise** — instrumental/vocal hybrid flow wired through the lab pipeline
  (`lab/lab.py`: `/instru-*` endpoints, stem read/publish, VDJ hand-off) and `balance78`
  (`lab/ruach_balance78.py`).
- **Backend lock-down** — `build/src/pipeline.h`, `build/tools/yue-server.cpp`,
  `launcher/paths.sh` changes keeping the instrumental dependencies pinned.

Known limits: balance78 end-to-end, presence/intensity effect and the full hybrid reprise
flow still await audio testing; the VDJ hand-off requires VirtualDJ reachable on the LAN
(placeholders `<VDJ-HOST>`, `<VDJ-ROOT>`, `<BROADCAST>` mark per-site values). A merge with
the official `v2.2.1-beta` branch is expected to conflict in `build/tools/console/app.js`
(tooltip-delay change); this is flagged here, not resolved.

Based on Ruach Studio by Viktor Zhuromskyy · https://github.com/igrbible/Ruach_Studio · GNU AGPL v3 or later

> **⚠ Not on free cloud GPUs.** Ruach Studio does not run on Google Colab, Kaggle or any free notebook GPU, so don't spend an evening on it there: it is a whole studio, not a notebook. It builds its C++/CUDA engine on the machine it lives on, keeps a server and a lab of Python services running beside it, and takes about 23–26 GB of disk (62–69 GB with the Artist). A free session's card, memory, wiped disk and hours-long limit cannot hold that. It wants your own Linux computer, or a server you rent and keep, with an NVIDIA card: 24 GB for everything, 16 GB with the smaller model copies.

> **⚠ The screen.** The Studio's design adapts to the window, but everything has its limit. It is made for a browser window of **1920×1080 at 100 % zoom**; the ideal monitor is **2K (2560×1440), 22″ or larger, 16:9 or wider**.

**Songs from words, on your own machine.** A full studio around **YuE2**, the open song model: write the style and the lyrics, and the Studio composes, sings and renders the song on your own GPU. Your songs, words and settings never leave it: the Writer goes to a cloud chat model only if you point it there, a debug journal goes out only when you send it and say yes, and the page itself loads nothing from the internet (see [Dependencies](#dependencies)); the lab asks GitHub whether a new release is out, once a week unless Engine → Updates says otherwise.

If you came looking for a **YuE2 WebUI** or a **YuE studio**: this is one, grown into a whole music workstation. It runs YuE2, the successor of YuE (m-a-p's open song models), through yue2.cpp on your own NVIDIA GPU.

> ### **FEATURESET**
> - **Eight rooms on one page**: the Musician makes the song, the Writer writes it, the Refiner finishes it, the Artist paints it, the Videographer films it, the Narrator reads your text aloud (new in 2.0.7), the Librarian keeps every take, and the Trainer teaches the model your own songs.
> - **Whole songs**, up to eight minutes: a 6:12 song in 135 s, a 7:25 song with its score first in 212 s, on one RTX 3090; a four-minute song in about six minutes on an Intel Arc Pro B50 (beta).
> - **The score first, and yours to edit**: YuE2 writes the melody and chords as ABC before a note sounds; change them in the piano roll, transpose them, bring your own score or MIDI, let the model write on from a few bars of yours, or lay a chord bed and let it sing over it. *Chords* (Off · Gentle · Varied · Bold) keeps the harmony from looping one progression through the whole song.
> - **Songs edited as the model writes them**: replace a section with the seam unheard, extend a take, two guidances (the style's pull and the lyrics' hold), two seeds you keep (the music's and the sound's).
> - **Our own models**: **YuE2-RS-FTW-4.6B** v2 as the default from 2.2.0 (v1 from 2.1.0, m-a-p's YuE2-3B grown by us from 28 to 38 layers and trained further on music ([its page](https://ftw.ruachstudio.art)); our fine-tunes beside it, the Tsunami Wave (RS-TW 2.0 ×0.75, taught on 109,250 tracks, about 6,650 hours, the default before it) and the First Wave, every word they were told published, both measured in [the ring](#the-ring-yue2-against-suno-v6-and-musicful) against SUNO v6 and Musicful V3. Our own decoder, **YuE2-VAE-RS x3**, the Studio's sound from 2.0.7: m-a-p's Standard grown three times and trained by us on music, in true float32; v1 decodes every new take, v2 stands beside it, and any take is decoded again with either ([the weights](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS), [the study](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-study.html) and [the programmers' guide](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-integration.md)).
> - **Every peak whole**: no clipper at the output, the long tails and the quiet kept.
> - **The Refiner**: thirty-some nodes on a canvas like ComfyUI's: stems (BS-Roformer, htdemucs), debuzz, a remaster to a loudness target, upscales (UniverSR, Apollo-vocal), sound to MIDI (MuScriptor, Basic Pitch), a MIDI orchestra on the take's own score (SFZ, and Pianoteq if you own it), nature laid under the song, a lyrics check by Whisper; and a DAW with lanes, EQ, gate, compressor, sends, automation and an audio editor's cuts and fades.
> - **Your own instruments**: the Bank Builder turns recordings of one instrument (a duduk, a shofar) into a tuned, looped SFZ bank for the DAW.
> - **The Artist and the Videographer**: the cover, the 16:9 and the 9:16 from your words (Qwen-Image 2512 with Lightning, SeedVR2 to upscale); a music video planned, its key frames painted around one hero, moving shots (MiniMax H3), cut on the beat, with a look of its own (3D LUTs, grain, vignette).
> - **The Narrator** (new in 2.0.7): your text read aloud by Fish Audio's Drama 3 on audio.cpp, in twelve languages, in the engine's own voice, one of twelve stock voices, a voice built from a description or a voice of your own from a short clip (cloned only with its owner's consent), as narration or as a dialog with a voice for each speaker, with emotion tags and a stress dictionary of your own; the stresses of Ukrainian (lang-uk's dictionary), Russian (A. A. Zaliznyak's) and Belarusian (GrammarDB) come with it, figures are said in words in the case the sentence asks, and a big dictionary of your own plugs in for any other language; Whisper reads every piece back and marks a word lost or added; the quant is chosen by your card's free memory, and it reads on an Intel Arc or the processor too. Built with Fish Audio.
> - **LoRA training on your own songs**, in the Studio, unquantized (bf16), on several cards, with telemetry that tells you which epochs to hear first. Adapters stack on measured roads, under a measured ceiling, each with its own wave through the song.
> - **A librarian for every take**: workspaces, sixteen reactions, notes, locks and a trash that gives back; a family tree for every take; blind sets for honest listening; up to twelve versions in one compare window, synced by their own sound; Content Credentials (C2PA) signed into every download.
> - **A guard against garbage**: a broken score is caught in seconds and the run stopped, before a minute of GPU is wasted on it; a failure is said as a failure, never left to look done.
> - **Into your DAW** (experimental): a REAPER project or a DAWproject with the stems, the score as MIDI, the tempo, the sections and your markers as regions, and the lyrics on the timeline.
> - **Scripts and agents**: an API (OpenAPI 3.1) and an MCP server for Claude Code, Claude Desktop or any MCP client ([docs/MCP.md](docs/MCP.md)), on your machine and your network.
> - **Your language**: the page whole in English, Russian, Ukrainian, Belarusian, Greek, Spanish, Italian, French, Portuguese, German, Japanese, Chinese and Hebrew (right to left), at a click in the bar, the logo's words with it.
> - **Several GPUs, several jobs**: synthesis on one card, training or narration on the others; the Studio installs as an app, over https, and plays on a phone.
>
> ### **WHY RUACH STUDIO'S YuE2 BEATS SUNO, AND WHERE IT DOES NOT (YET)**
>
> | | Ruach Studio (YuE2) | SUNO |
> |---|---|---|
> | where it runs | your GPU; your songs never leave it | their cloud |
> | what it costs | the electricity | a subscription and credits |
> | the score | written first, shown, editable, yours (ABC, MIDI) | hidden |
> | the lyrics | a meter beside each line: its beats against its section's ruler, syllables by each language's own rules; the section tags offered as you type «[» | a text box; lyrics written for you on request |
> | repeat a take | exactly: two seeds you keep | no |
> | your own sound | train a LoRA on your songs, in the Studio | no training |
> | after the render | stems, debuzz, remaster, upscale, lyrics check, all local | stems, in the cloud |
> | seeing the sound | the take's whole spectrogram over the player, in time with its wave: the sections, the brightness and loudness, the spectrum and note under the pointer | a waveform |
> | into a DAW | a REAPER project with the score, sections and lyrics (experimental) | audio stems |
> | the code | open, every change documented | closed |
> | **polish out of the box** | **less**: a mix can buzz (Debuzz helps), lyrics can drift (the lyrics check finds where), some instruments YuE2 plays thinly or not at all (a LoRA teaches them) | **more** |
> | **what you need** | **an NVIDIA GPU (24 GB for everything at full precision), Linux (Windows 11 and a Mac with Apple Silicon as a beta), 29.3 to 36.0 GB of disk for the install, 128 to 249 GB with every room ([what it downloads](#what-it-downloads))** | a browser |
> | **the licence of the songs** | the YuE2 weights are CC BY-NC 4.0 with an individual creator permission (M-A-P, 16.09.2026): a musician, a creator or a personal user acting on their own may publish, sell and license the songs, free of charge; a company needs the authors' licence ([MODEL_LICENSE](https://github.com/multimodal-art-projection/YuE/blob/main/MODEL_LICENSE)); we keep the same permission for our own models ([commercial use](#commercial-use)) | SUNO's terms per plan |
>
> Every week a video says some model *KILLS* SUNO. This is not a model: it is a workstation around one, open to the bone.

<p align="center">
  <img src="docs/guide/studio-create.png" alt="Ruach Studio: the song and its lyrics, the canvas with the take you are listening to, and every take" width="100%">
</p>

Around the model there is a whole studio of eight rooms: the **Musician** makes the song, the **Writer** writes it with a chat model, the **Refiner** finishes it, the **Artist** paints its pictures, the **Videographer** makes its music video, the **Narrator** reads a text aloud (new in 2.0.7), the **Librarian** keeps every take, and the **LoRA Trainer** teaches YuE2 your own songs with its own trainer.

**The full guide, room by room, is inside the Studio** (F1, or **Guide** in the bar's ☰) and here: [docs/GUIDE.md](docs/GUIDE.md). The Artist in depth: [docs/ARTIST.md](docs/ARTIST.md), in the twelve languages of the Studio beside it. Agents through MCP (Claude Code, Claude Desktop): [docs/MCP.md](docs/MCP.md).

## What It Downloads

Measured file by file against the pinned lists of the Studio's Hugging Face repositories (12.11.2026), the program and its Pythons on a fresh install's disk (01.11.2026; 1 GB = 10⁹ bytes). A model takes on the disk exactly what it downloads. Since 2.1.0 the install brings the whole of YuE2, so every room of the Musician works from the first start: the program, its Pythons, our model YuE2-RS-FTW-4.6B (Q8_0, the Studio's default from 2.1.0) and m-a-p's own backbone at the card's quant, the two decoders, and the transcriber for covers with its Refined mode (2.0.7 to 2.0.10 brought only what a song needs). Everything else comes only when you ask for it: the Musician's other parts from **Engine → Models and LoRAs**, each with its size, and every other room from **Engine → Models and LoRAs → By room** (it measures the free disk first and fetches nothing that would not fit with 2 GB to spare) or from `launcher/extras.sh` in a terminal. The card decides the sizes, as the install does.

| | what it is | 24 GB card | 12–16 GB card | 8 GB card |
|---|---|---:|---:|---:|
| the program | the Studio's code (0.2 GB downloaded) and its engine, built here | 0.9 GB | 0.9 GB | 0.9 GB |
| its two Pythons | `.venv` and `.venv-art`, PyTorch for CUDA 12.8 in each (8.7 GB downloaded) | 16.5 GB | 16.5 GB | 16.5 GB |
| our model | YuE2-RS-FTW-4.6B v2, the Studio's default backbone from 2.2.0 (v1 from 2.1.0): m-a-p's YuE2-3B grown from 28 to 38 layers and trained further, from its own repo | 4.9 GB (Q8_0) | 4.9 GB (Q8_0) | 4.9 GB (Q8_0) |
| m-a-p's backbone | YuE2-3B as m-a-p made it, beside ours, at the card's quant | 7.2 GB (BF16) | 3.8 GB (Q8_0) | 3.8 GB (Q8_0) |
| the decoders | m-a-p's Standard, which also encodes a recording, and ours, YuE2-VAE-RS x3 v1, the Studio's default decoder (float32) | 1.3 GB | 1.3 GB | 1.3 GB |
| the transcriber | SheetSage2 with MERT-v2-FullSong (float32), for covers, a backing's score, the Library's sheet and the Trainer's set, and its Refined mode, anime-song's SheetSage2-Refined (F16) | 2.9 GB | 2.9 GB | 2.9 GB |
| **the install** | | **33.7 GB** | **30.4 GB** | **30.4 GB** |
| + the Musician's parts | our second decoder (YuE2-VAE-RS x3 v2), Whisper, the stems' models, UniverSR and Apollo-vocal, the LoRAs | 7.8 GB | 7.8 GB | 7.8 GB |
| + Writer | Qwopus3.5-9B through llama.cpp, built here (0.75 GB) | 7.4 GB | 7.4 GB | 6.2 GB (compact) |
| + Refiner | MuScriptor large (sound to MIDI), FlashSR (the Voice upscale's; else it comes on its first use) | 6.1 GB | 6.1 GB | 6.1 GB |
| + Narrator | Fish Audio Drama 3, the stresses for Ukrainian, Russian and Belarusian, audio.cpp built here (1.0 GB) | 42.1 GB (Q8_0) | 26.0 GB (Q4_K) | 26.0 GB (Q4_K, partly from RAM) |
| + Artist | the covers' helpers, Qwen-Image 2512 with Lightning | 42.9 GB (Q6) | 39.3 GB (Q4) | 39.3 GB (Q4, from RAM) |
| + Videographer | MiniMax H3 int8, SeedVR2 7B sharp | 86.3 GB | needs 24 GB | needs 24 GB |
| + LoRA Trainer | its base with MERT-v2-FullSong, the style listener | 20.2 GB | 16.3 GB | 12.9 GB |
| **every room** | | **246.5 GB** | **133.4 GB** | **128.7 GB** |

A card under 7 GB takes Q6_K (the install's models 10.9 GB, the 4.6B at Q6_K) or, under 4.5 GB, m-a-p's own backbone alone at Q5_K_M, there being no 4.6B below Q6_K (6.9 GB): short songs only.

**Only when you ask for it by name:** the 4.6B at BF16 (9.2 GB) or Q6_K (3.8 GB) beside the install's Q8_0 (Engine → Models and LoRAs → YuE2-RS-FTW-4.6B); m-a-p's backbone at another quant beside these (BF16 7.2, Q8_0 3.8, Q6_K 2.9, Q5_K_M 2.6 GB); every other sound engine: the IRA, five IRAE, the seven RS-FW merges (RS-FW 2.4 ×0.75 among them, the default before 2.0.6) and both RS-TW 2.0 (×0.75 the default from 2.0.6 until 2.1.0, and ×0.9) (By room → Sound engines: 107.5 GB at BF16, 57.1 at Q8_0, 44.1 at Q6_K; each also on its own in Engine → Models and LoRAs, 7.2, 3.8 or 2.9 GB); the Artist's ten shared adapters (7.5 GB), each fp8 fine-tune of Qwen-Image 2512 (20.4 GB), Qwen-Image 2.1 under Qwen's research licence (33.1 GB); MiniMax H3's every int8 tier (201 GB) or its BF16 (478 GB), SeedVR2 3B (7.3 GB) or all three (40.2 GB); the style listener in bf16 (22 GB); MuScriptor small or medium (0.2 or 0.6 GB); the 💎 workspaces from the Librarian (5.6 GB, all seven).

**Not counted:** the NVIDIA driver and the CUDA toolkit 12.8 (the system's), Pianoteq, Organteq and Airteq (Modartt's, yours to buy or to try, if you want them), and your takes. pip keeps no copy of the wheels it fetched (since 2.0.5; before, `~/.cache/pip` kept 8.7 GB more).

## The Rooms

<table>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-create-night.png"><img src="docs/guide/studio-create.png" alt="Musician"></picture><br><sub><b>Musician</b>: style, lyrics, planning mode, VAE, LoRAs on a road from green to red, each with its wave; the take with its score, seeds and everything to make it again</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-reader-night.png"><img src="docs/guide/studio-reader.png" alt="Narrator"></picture><br><sub><b>Narrator</b> (new in 2.0.7): a text read aloud on your own GPU, a chapter, a book, a radio play or a podcast, in one steady voice or as a dialog, in twelve languages; Fish Audio Drama 3 reads, Whisper hears every piece and has a misread one read again (built with Fish Audio)</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-writer-night.png"><img src="docs/guide/studio-writer.png" alt="Writer"></picture><br><sub><b>Writer</b>: songs as documents with versions, text profiles, and a chat model that drafts and revises with you</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-post-night.png"><img src="docs/guide/studio-post.png" alt="Refiner"></picture><br><sub><b>Refiner</b>: spectrum, artifacts, debuzz, a lyrics check by Whisper, stems, remaster, upscale; a chain runs them in one go</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-artist-night.png"><img src="docs/guide/studio-artist.png" alt="Artist"></picture><br><sub><b>Artist</b>: pictures for your songs from a prompt of your own, square, wide and tall from one seed; the run develops on the stage, a square picture becomes the take's cover (an early preview)</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-video-night.png"><img src="docs/guide/studio-video.png" alt="Videographer"></picture><br><sub><b>Videographer</b> (beta): a music video for the take, its song cut into shots at the sung lines, the scenes written with the Writer, the key frames painted by the Artist, the moving shots by MiniMax H3; a timeline to edit, a look, an animatic and the clip</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-collection-night.png"><img src="docs/guide/studio-collection.png" alt="Librarian"></picture><br><sub><b>Librarian</b>: every take in workspaces, searched, liked, noted, locked, exported; the heading counts what the open collection holds</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-train-night.png"><img src="docs/guide/studio-train.png" alt="LoRA Trainer"></picture><br><sub><b>LoRA Trainer</b>: LoRA adapters from your own songs: the set, the run, both halves' curves explained, the epochs worth hearing first</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-post-canvas-night.png"><img src="docs/guide/studio-post-canvas.png" alt="The Refiner as a canvas"></picture><br><sub><b>The Refiner as a canvas</b>: every step a node, wired the way the sound goes, as in ComfyUI; a pipeline's way drawn across it, run up to any node, bypass, clones, profiles</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-daw-night.png"><img src="docs/guide/studio-daw.png" alt="DAW"></picture><br><sub><b>DAW</b> (a preview, in the Refiner): the take's stems on lanes over a console: a version per lane, level, pan, sends, buses and VCAs, automation, cuts with fades, a master chain; <b>Mix</b> renders what you hear</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-engine-night.png"><img src="docs/guide/studio-engine.png" alt="Engine"></picture><br><sub><b>Engine</b>: the model, memory, which card does what, decoders, adapters, the writer's model, the look, the log, the debug journal (off unless you choose it)</sub></td>
  </tr>
</table>

### Day and Night

The Studio has 22 themes, kept for working in: clear, quiet, readable for hours. The same take by day and by night:

<table>
  <tr>
    <td width="50%"><img src="docs/guide/studio-create.png" alt="The Musician by day"><br><sub><b>Scroll &amp; Brick</b>, the day theme</sub></td>
    <td width="50%"><img src="docs/guide/studio-create-night.png" alt="The Musician by night"><br><sub><b>Scroll by Lamplight</b>, the night theme</sub></td>
  </tr>
</table>

## What Makes It a Studio

- **A guard against garbage.** When the music half writes a broken score (adapters pushed too far do that), the engine stops the run before any music is built on it, in seconds, and says why: which adapters, how far past their limits, what was written. Strengths sit on measured roads; stacked adapters share a measured ceiling.

  <img src="docs/guide/babel.png" alt="Babel in the score" width="420">
- **Its own LoRA trainer.** The Studio trains adapters itself, on unquantized bf16 weights, making its own latent cache. Against Ostris' AI-Toolkit on the same set, the music half's loss agrees epoch by epoch within 0.015. The run's telemetry explains both curves and lights the epochs worth hearing first.

  <img src="docs/guide/train-epochs.png" alt="The epochs worth hearing first" width="100%">
- **Lyrics that keep time.** Beside each line its beats, against the ruler of its section: verse and bridge one group, the pre-chorus and the chorus their own; a pause or an interlude inside a section opens no new group. A syllable is counted by each language's own rules (English, Russian, Ukrainian, Belarusian, Greek, Spanish, Italian; Hebrew by its vowel points; Chinese, Japanese and Korean by their signs), and the consonants that take a beat of their own count too. Type «[» at a line's start and the section tags are offered, as a code editor offers its words; stress marks astray are found; Ctrl+F finds in the box alone.

  <img src="docs/guide/lyrics-meter.png" alt="The lyrics editor: each line's beats against its section's ruler" width="100%">
- **Several cards, several jobs.** On a machine with more than one GPU each card gets its work: synthesis on one, training on others, the listener, Whisper and stems where there is room. With one card, synthesis waits while a run trains, and the page says so.
- **The instruments YuE2 really plays.** 200 instruments probed and judged by ear, with their A/B probes, in a cheat-sheet beside the style prompt. The probes' pictures are painted by an image model: some show an instrument not quite as it really is.
- **A guide that comes to you.** The first time the Studio opens in a browser, the guide opens by itself a minute later.

## Measured

| | |
|---|---|
| a 6:12 song, Direct mode, RTX 3090 | 135 s |
| a 7:25 song, Full plan (score first), RTX 3090 | 212 s |
| LoRA training, bf16, rank 16, 148 songs | 2.1 s a step, 12 GB |
| LoRA training, bf16, rank 32, 42 full songs | 6.7 s a step, 18 GB |
| a broken score caught | 15 s into the run |

## The Ring: YuE2 against SUNO v6 and Musicful

Twenty cards, each a style line and lyrics, sent unchanged to every side: SUNO v6 and Musicful V3 as their services deliver them, ours raw from the engine, sung again in November with every peak whole: the stock YuE2-3B, our own fine-tune RS-FW at three of its saves, and RS-TW 2.0 at two strengths. Eight sides, one yardstick for all: the card plays one take of each side for each card, 160 in all, and the 280 measured below hold two takes of each card for each of our six sides and one for each of theirs. **[Listen to them side by side](https://ruachstudio.art/#ring)** on the visiting card, every file at the same loudness, a name switched on the same second.

FW and TW are the code names of our two fine-tunes of YuE2 3B: the First Wave and the Tsunami Wave. The Tsunami Wave was trained on 109,250 tracks, about 6,650 hours: 66.7 % of the hours instrumental, 31.6 % sung, 1.8 % spoken. The voices are in English (7.0 % of the hours), Russian (5.8 %), Hebrew (1.7 %), Greek and Ukrainian (0.6 % each), French and Spanish (0.5 % each), Portuguese (0.3 %), Italian (0.2 %) and fourteen more languages under 0.1 % each; in 15.9 % of the hours a voice is heard whose language was not identified.

RS-TW 2.0 is our second fine-tune: its epoch 2.0, merged over RS-FW 2.4 at two strengths, ×0.75, the safe balance and the Studio's default, and ×0.9, more tectonic, with no promise of stability. Ours are two seeds a card, both on the visiting card, neither chosen over the other, and the table's means count both.

<table>
<thead>
<tr><th rowspan="2">measured raw, the means</th><th rowspan="2">SUNO v6</th><th rowspan="2">Musicful V3</th><th rowspan="2">YuE2-3B</th><th colspan="5">Ruach Studio (RS-…) Finetunes of YuE2 3B</th></tr>
<tr><th>FW 0.7</th><th>FW 1.5</th><th>FW 2.4</th><th>TW 2.0 ×0.75</th><th>TW 2.0 ×0.9</th></tr>
</thead>
<tbody>
<tr><td>Whisper's error on the lyrics, heard on the mix, % (lower is better)</td><td>23.1</td><td><b>19.5</b></td><td>20.0</td><td>19.9</td><td>24.8</td><td>21.8</td><td>23.0</td><td>26.1</td></tr>
<tr><td>Whisper's error on the lyrics, heard on the separated voice, % (lower is better)</td><td>27.4</td><td><b>18.9</b></td><td>21.6</td><td>24.8</td><td>31.1</td><td>28.8</td><td>29.5</td><td>33.7</td></tr>
<tr><td>sand in the quiet, 6–16 kHz, dB (lower is better)</td><td>-15.7</td><td>-14.8</td><td>-17.6</td><td><b>-18.1</b></td><td>-17.3</td><td>-17.3</td><td>-17.9</td><td>-17.5</td></tr>
<tr><td>stray standing tones (lower is better)</td><td>2.2</td><td>1.9</td><td>4.33</td><td>2.0</td><td>2.27</td><td>2.23</td><td>2.15</td><td><b>1.6</b></td></tr>
<tr><td>the decoder's 25 Hz buzz in the highs, dB (lower is better)</td><td>8.3</td><td><b>8.0</b></td><td>11.4</td><td>11.6</td><td>11.6</td><td>11.5</td><td>11.6</td><td>11.1</td></tr>
<tr><td>sub 20–60 Hz share, dB</td><td><b>-8.6</b></td><td>-10.2</td><td>-10.0</td><td>-9.6</td><td>-9.9</td><td>-10.4</td><td>-10.0</td><td>-9.8</td></tr>
<tr><td>loudness as delivered, LUFS</td><td>-15.5</td><td><b>-14.3</b></td><td>-14.5</td><td>-14.7</td><td>-14.7</td><td>-14.4</td><td>-14.6</td><td>-14.8</td></tr>
<tr><td>true peak as delivered, dBTP</td><td><b>-3.4</b></td><td>-0.5</td><td>-0.2</td><td>-0.2</td><td>-0.1</td><td>-0.2</td><td>-0.3</td><td>-0.1</td></tr>
</tbody>
</table>

In bold, each row's best of the eight: the lowest where lower is better; for loudness the closest to −14 LUFS, for the true peak the closest to −1.0 dBTP from below, for the sub 20–60 Hz share the highest (denser lows).

Every side is heard on an RTX 3090, the mix and the voice alike, by Whisper large-v3: the first Whisper row on the mix, the second on the separated voice, where BS-Roformer splits all of a take's voices from the music, the lead, the backing voices and the choir together, never the lead alone. Without the music Whisper sometimes loses whole lines and writes words nobody sang into the pauses, on every side, so the two rows are best read together.

Theirs come mastered, ours raw at the decoder's own level with every peak whole: loudness is left to the master, which is the Refiner's to do. Other seeds and other prompts sound different on every side; the ring shows the quality and the spread, not a final ranking. The whole table and how it was measured are on the [model card](https://huggingface.co/goldhub/YuE2-RS-Finetunes).

### What the Spectrum Says

The ring measured instead of heard: 280 takes, 40 for each of our six sides, 20 of SUNO v6 and 20 of Musicful V3. Every take was first brought to −14 LUFS, so loudness wins nothing, and every curve is its take's own level, band by band, against that take's whole power: only the shape is compared. Ours are the engine's raw output and theirs come mastered, so some of the gaps below are the master's. The four graphs are on [the visiting card](https://ruachstudio.art/#spectrum).

- **One curve, until the last octave.** From 100 Hz to 10 kHz the mean curves of all eight sides stay within 5.2 dB of one another; above 16 kHz they part. Musicful V3 holds nothing past 16 kHz in 38 of its 40 takes, SUNO v6 keeps the most up there (−31.0 dB in 16–20 kHz), and ours sit at −39.3 to −42.3 dB.
- **The air: theirs brighter by 2.3 to 4.6 dB.** In the air band, 8–16 kHz, SUNO v6 and Musicful V3 sit at −19.4 and −19.6 dB of their takes' power, our six sides at −21.8 to −24.0 dB. A master usually lifts the air, and ours have had none: in the Studio that is the Refiner's to do.
- **Peaks and range: ours breathe wider.** Crest factor, the peak over the average: SUNO v6 14.4 dB, Musicful V3 15.7 dB, ours 16.2 to 16.6 dB; loudness range: theirs 5.9 and 6.0 LU, ours 6.4 to 7.0 LU. RS-TW 2.0 ×0.9 is the widest of our fine-tunes, 16.6 dB and 7.0 LU, as wide as the stock YuE2-3B; ×0.75 is the tighter, 16.2 dB and 6.6 LU.
- **Four strengths, one psalm.** The blind set: twelve cards sung at four strengths of RS-TW 2.0 over RS-FW 2.4, the same seed at every strength. On Psalm 22 in Greek the step from ×0.75/0.75 to ×0.8/0.8 took 36 dB out of the sub-bass, 20–60 Hz; across the twelve cards ×0.75/0.75 comes closest to the ring's own median curve on 6 cards of 12, a mean distance of 4.1 dB against 4.8 to 5.2 dB. That is why ×0.75 is the Studio's default in 2.0.6, and ×0.9 the one that promises no stability.

Measured with our own code on the CPU: 1/3-octave bands from a Welch spectrum, loudness and its range by ITU-R BS.1770-4 and EBU Tech 3342.

## Into Your DAW (Experimental)

**Experimental: it needs crash tests and more work.** Two ways out of the Studio, and only two: the mixed track as it is (WAV, FLAC, MP3), or the whole take into your own DAW, where the rest happens. Export to DAW is in a take's menu and in the Refiner. No audio and no project comes back in; what REAPER can give the Studio is what a song is made from: its words, and a melody from its MIDI items.

**Stems back and the DAW's mix** (2.2.0, experimental; Engine → Defaults → *DAW: next features*, beside Expert sampling, off until you turn it on): a stem worked on in your DAW, of its lane's length and sample rate, comes back as a new version of that lane (the lane's menu in the Studio's DAW, *Bring a stem back…*, or REAPER's action *Send stem to the Studio*, in [`extras/reaper/`](extras/reaper/README.md)); with the take open in the Studio's DAW, the projects carry the DAW's mix as it plays: each lane's version, level, pan, mute, solo and automation (rendered by REAPER 7.81, it matches the Studio's own mix to −109 dBFS and below; checked against the format's schema and the reader of Bitwig 6.1.4's own DAWproject library); the Studio's EQ, compressor, sends and buses are named in the project's notes.

| DAW | what the Studio gives it | download | trial | licence |
|---|---|---|---|---|
| **REAPER** (Cockos) | a project: the mix and every stem, the score as MIDI, tempo and meter, the sections as regions, the lyrics on the timeline; and three actions inside REAPER ([`extras/reaper/`](extras/reaper/README.md)): a song made from the time selection and its MIDI, a take brought in | [reaper.fm/download.php](https://www.reaper.fm/download.php): Linux x86_64, i686, aarch64, armv7l (`.tar.xz`) | 60 days, every function, no registration | $60 (yourself, a business under $20,000 a year, education, non-profit) or $225 commercial; upgrades free through 8.99 ([purchase](https://www.reaper.fm/purchase.php)) |
| **Waveform** (Tracktion), 14 or newer | DAWproject: the mix and every stem, the score as note tracks, the sections as markers, the style and the lyrics in its notes | [Waveform Free](https://www.tracktion.com/products/waveform-free): a `.deb`, tested by its makers on Ubuntu 24.04 | Free has no time limit; Pro 30 days | Free: free, "completely unlimited" in its makers' words; Pro bundles from $249, upgrades from $149 ([Waveform Pro](https://www.tracktion.com/products/waveform-pro)) |
| **Bitwig Studio** | DAWproject, as for Waveform | [bitwig.com/download](https://www.bitwig.com/download/): Ubuntu `.deb` or Flatpak | 30 days without limits, after signing up | Essentials $99, Producer $199, Studio $399 ([buy](https://www.bitwig.com/buy/)) |

Checked so far: REAPER 7.81 opens the project and runs the actions (under Xvfb, by the Studio's own harness); DAWproject against the format's schema (`Project.xsd`), not yet in Waveform or Bitwig themselves. Studio One and Cubase read DAWproject too, on Windows and macOS. Prices and versions from the makers' pages on 3 October 2026; they change.

## Requirements

Made and tested on Viktor's setup:

- **Forge**, the Studio's machine: `Description: Ubuntu 24.04.4 LTS`, kernel 7.0, NVIDIA driver 595.71, CUDA 12.8; three RTX 3090 (24 GB each) and an Intel Arc Pro B50 (16 GB); Xeon E5-2697A v4 (64 threads), 251 GB RAM; Python 3.12.3, gcc 13.3, cmake 3.28, ffmpeg 6.1.
- **The laptop** the Studio is used from, over a VPN (the browser, REAPER, Waveform 14, Bitwig): `Description: Ubuntu 24.04.5 LTS`, a Quadro RTX 5000.

What it needs:

- Linux, an NVIDIA GPU with CUDA. 24 GB runs everything (synthesis in BF16, training in bf16); smaller cards use smaller model copies (Q8_0 3.8 GB, Q6_K, Q5_K_M) and int8 training.
- An Intel Arc card runs the engine as a beta (oneAPI, `./build.sh --sycl`), chosen as the Studio's card in Engine → GPUs: songs in every mode, adapters, Extend; training, the Artist and the Refiner's GPU steps stay on NVIDIA ([INSTALL.md › Intel Arc (beta)](INSTALL.md#intel-arc-beta)).
- **AMD (beta, Vulkan)**: an AMD Radeon card, or any other Vulkan GPU, runs the engine through ggml's Vulkan backend, with no ROCm: `./build.sh --vulkan` on Linux, `engine\vulkan` in the Windows zip since 2.1.0. It is a beta not yet tried on an AMD card. Auto takes it only where no NVIDIA card answers and a Vulkan GPU does, and Engine → Hardware → GPUs → Compute engine chooses it by hand ([INSTALL.md › AMD (beta, Vulkan)](INSTALL.md#amd-beta-vulkan), [INSTALL_WINDOWS.md › AMD (beta, Vulkan)](INSTALL_WINDOWS.md#amd-beta-vulkan); reports to [#19](https://github.com/igrbible/Ruach_Studio/issues/19)). The Studio's monitors read such a card without NVIDIA's tools: on Linux from amdgpu's own files (load, memory, temperature, power, who holds it), on Windows from its GPU counters (load and memory; Windows gives no temperature or power), and a number nobody could read is a dash with its reason, never 0 %.
- About 29.3 GB of disk for the install on a card of 16 GB or less and 36.0 GB on a 24 GB card, measured file by file (12.11.2026; the base set of 2.1.0, 23.11.2026): the program 0.9 GB, its two Pythons 16.5 GB, the models 11.9 or 18.6 GB, the whole of YuE2 with Ruach Studio's own fine-tune and decoder among them; every other room only when you take it, 128 to 249 GB with all of them: [What It Downloads](#what-it-downloads) says each part. More for your takes.
- The CUDA toolkit 12.8, `git`, `cmake`, `gcc`/`g++`, `python3.12`, `ffmpeg`, `curl`. FLAC needs nothing more: the engine encodes it itself, the Refiner and the exports through ffmpeg.
- Only for the tests: `flac` and `metaflac` (`sudo apt install flac`) for the FLAC test, which checks the engine's encoder against the reference; Node.js 22+ and Chrome or Chromium for the page tests.

**The Studio answers on port 7777**: http://127.0.0.1:7777 on its machine, http://ITS-ADDRESS:7777 from your network. Over https or on its own machine, Chrome and Edge install it as an app from the address bar: a web app (PWA) with its own window and icon, the same Studio, nothing of it kept offline. [INSTALL.md](INSTALL.md) installs it step by step (on Windows 11 and on a Mac with Apple Silicon the native beta: [Windows and macOS](#windows-and-macos-native-beta)); [INSTALL_by_LLM_Agent.md](INSTALL_by_LLM_Agent.md) is the same for an AI agent.

**Pinokio (Linux only, unsupported)**: a minimal menu that installs and starts the Studio as [INSTALL.md › In one script](INSTALL.md#in-one-script) does; on Windows and macOS, the Studio's own packages.

**Moving from a Pinokio install**: Pinokio is not supported since 2.1.0-rc3. Its folder keeps your models (`models/`), your LoRAs and settings (`user/`) and your songs (`outputs/`); [INSTALL.md › Moving from a Pinokio install](INSTALL.md#moving-from-a-pinokio-install) installs the Studio over them.

## Linux: AppImage

One file and nothing to build: the Studio with its engine, its Python, ffmpeg and its own C library inside, for Linux on x86-64. Since 2.0.7 it runs whatever glibc the system has: it carries its own (measured on Debian 10 and CentOS 7, offline, as well as on Ubuntu 22.04 and 24.04, Debian 12 and Fedora 41). Since 2.0.9 it takes no library from the system but the NVIDIA driver, so a system whose libraries are built for a newer glibc (Arch, CachyOS, Fedora's newest) no longer stops it ([#10](https://github.com/igrbible/Ruach_Studio/issues/10)).

Download `RuachStudio-2.1.2-core-x86_64.AppImage` (1.3 GB) and its `.sha256` from the [v2.1.2 release](https://github.com/igrbible/Ruach_Studio/releases/tag/v2.1.2), then:

```bash
sha256sum -c RuachStudio-2.1.2-core-x86_64.AppImage.sha256
chmod +x RuachStudio-2.1.2-core-x86_64.AppImage
./RuachStudio-2.1.2-core-x86_64.AppImage
```

**A window of its own comes up first**, offline too: it says what the Studio is doing, what is missing and whether there is a network, opens the page when the Studio answers (*Open the Studio*), and stops the Studio when you close it. Without a desktop, or with `RUACH_NO_WINDOW=1`, the AppImage speaks in the terminal as before.

**The first start** names each model it needs with its size, the total and the free disk, and downloads nothing until you say so: *Fetch the models* in the window (it wakes only when there is a network), `[Y/n]` in a terminal. It brings only what a song needs: the Studio's default backbone, YuE2-RS-FTW-4.6B, at Q8_0 (Q6_K on a card under 7 GB), m-a-p's decoder (0.53 GB, which also encodes covers and uploads) and ours, YuE2-VAE-RS x3 v1 (0.8 GB). That is 6.2 GB on a card of 7 GB or more (Q8_0), 5.1 GB below (Q6_K), and 4.0 GB on the processor or a card under 4.5 GB (m-a-p's YuE2-3B Q5_K_M). Everything else comes from **Engine → Models** when you want it: Whisper for the lyrics check, the transcriber for covers from a recording, our second decoder, upscale, the LoRAs. The stems need the full Python with PyTorch (`lab/install-venv.sh`), which the AppImage does not carry. The page opens at http://127.0.0.1:7777; the Studio keeps its things in `~/.local/share/ruach-studio` (`RUACH_HOME=/another/disk` puts them elsewhere).

**The GPU** is NVIDIA's, with the driver 570 or newer: the RTX 20xx, 30xx, 40xx and 50xx, the GTX 16xx, Quadro RTX and the RTX A and Ada cards, the A100 and the other Ampere cards, the H100 and H200, the B200 and B300. Pascal and Volta run as an experiment (the GTX 10xx, Quadro P, Tesla P4 and P40, Titan V, V100). On any other card, or with none, the Studio computes on the processor, slowly; `CUDA_VISIBLE_DEVICES= ./RuachStudio-2.1.2-core-x86_64.AppImage` makes it do so on any card.

**An update** is the next AppImage started in place of this one: your models, songs and settings stay where they are, and its first start asks only for what changed among the models you have. `--fetch-models --only whisper,transcriber` (or `--help` after `--fetch-models`) fetches the packs from a terminal.

## Windows and macOS: Native (Beta)

Since 2.0.9 the Studio comes as one zip for **Windows 11** (x64) and one for a **Mac with Apple Silicon** (macOS 13.3 and later), from the [v2.1.2 release](https://github.com/igrbible/Ruach_Studio/releases/tag/v2.1.2): no WSL2, no Docker, nothing to build. They are a beta: made and tried for the Musician and the Librarian, the other rooms following one by one, and not signed. A newer zip unpacked over the old folder updates it in place: the songs, the settings and the models stay, the new version's packages come at its first start, and a model its install set gained since (2.1.0-rc2: the transcriber) from Engine → Models.

- **Windows 11**: unpack into a short folder (for example `C:\RuachStudio`: Windows' 260-character paths reach into the Studio's Python) and double-click `RuachStudio.exe` (since 2.1.0-rc1: the lab and the engine in the background, their logs in `logs\` for a tester's report; `RuachStudio.cmd` still starts them the old way, each in a console window, and keeps no logs). The first start brings Python 3.12, the lab's packages and the models a song needs into that folder only, then opens the Studio in your browser. The zip carries two engines, CUDA 12.8 for NVIDIA cards from Pascal (compute 6.1) to Blackwell and one for the processor (AVX2), and the start picks by what `nvidia-smi` sees; after 2.1.0-rc3 a third, `engine\vulkan`, is a beta for AMD and other Vulkan GPUs ([INSTALL_WINDOWS.md › AMD (beta, Vulkan)](INSTALL_WINDOWS.md#amd-beta-vulkan)). On a Pascal or Volta card the songs sing on the card while the lab's own work runs on the processor, as PyTorch's CUDA wheels start at compute 7.5. Unblock the zip before you unpack it (right-click it, *Properties*, *Unblock*): *Extract All…* passes Windows' download mark to every file, and then Windows asks «Open File – Security Warning» at every start; should SmartScreen ask, *More info → Run anyway*.
- **A Mac with Apple Silicon**: unpack it and open `RuachStudio.command`; the engine runs on Metal, its quant chosen by the Mac's memory. Gatekeeper stops the first start: right-click → *Open*, or System Settings → Privacy & Security → *Open Anyway*.

## Dependencies

Everything the Studio uses, and what for. The engine comes with the repository; the rest is fetched, pinned and checked by the scripts named.

**The engine** (`build/`, compiled by `build.sh`):

| | what for | licence |
|---|---|---|
| [yue2.cpp](https://github.com/ServeurpersoCom/yue2.cpp), with our patches | the music engine and the Studio's server | MIT |
| [ggml](https://github.com/ggml-org/ggml) | the model on the GPU (CUDA) | MIT |
| [cpp-httplib](https://github.com/yhirose/cpp-httplib) · [yyjson](https://github.com/ibireme/yyjson) · [minimp3](https://github.com/lieff/minimp3) | HTTP · JSON · MP3 decoding | MIT · MIT · CC0 |
| our FLAC encoder (`build/src/flac-enc.h`) | FLAC downloads and the player | MIT |

**The system** (your package manager): the NVIDIA driver and the CUDA toolkit 12.8 (`nvcc`), `git`, `cmake` 3.24+, `gcc`/`g++` 13, `ninja` (optional, faster), `python3.12` with `venv`, `ffmpeg` (decoding, the Refiner, the exports, MP3 and FLAC there), `curl`.

**Python** (`lab/requirements.txt`, installed into `.venv` by `lab/install-venv.sh`):

| | what for |
|---|---|
| torch 2.11, torchaudio, torchvision (CUDA 12.8) | every GPU job of the lab, the trainer |
| audio-separator 0.47 | stems: BS-Roformer, htdemucs_ft |
| faster-whisper 1.2.1 | the lyrics check, karaoke timing, trim to the text |
| transformers (below 5) | CLAP for the instrument probes, Qwen3-4B for the artwork's prompts |
| soundfile, numpy, audioread, mutagen | audio in and out, MP3 tags |
| yt-dlp | the audio of long recordings for instrument sets |
| scipy, matplotlib | the Digital Gateway, the DAW's render and the measures; Before and after drawn |
| c2pa-python 0.38, cryptography | Content Credentials (C2PA) on the downloads, signed by the install's own certificate |
| [UniverSR](https://github.com/woongzip1/UniverSR) (cloned at its tested commit) | upscale |

**The Artist's Python** (`lab/requirements-art.txt`, its own `.venv-art` by `lab/install-venv.sh --art`): torch 2.11 with torchvision; transformers 5 (Qwen-Image's text encoder, the prompt writer, the content filter); diffusers 0.41 (Qwen-Image 2512 and 2.1) with gguf (the quantized transformers) and peft (the LoRAs); scipy (the Beta schedule); [spandrel](https://github.com/chaiNNer-org/spandrel) 0.4 (the upscalers, MIT); omegaconf, rotary-embedding-torch and OpenCV, headless (the Videographer's SeedVR2).

**The Narrator** needs no Python of its own: Drama 3 reads through [audio.cpp](https://github.com/0xShug0/audio.cpp), which `tools/narrator-setup.sh` builds here (for an NVIDIA card or the processor, and through Vulkan for an Intel Arc).

**Models** (`fetch-models.sh`, and `heresy/fetch-heresy.sh` for the extras), all from [goldhub/Ruach_Studio_Models_v2](https://huggingface.co/goldhub/Ruach_Studio_Models_v2) at its pin, each file byte for byte as its author publishes it (SheetSage2 F32 converted once by the Studio), but the stems' models, the Kit's three adapters without a licence, Qwen2.5-Omni-7B whole, which come from their authors, and Ruach Studio's own merges and decoders, which come from their own repositories at their pins; sizes, sources and licences in that repo's card and its `MANIFEST.tsv`:

| | what for | licence |
|---|---|---|
| YuE2-3B (GGUF: BF16, Q8_0, Q6_K, Q5_K_M) | the songs | CC BY-NC 4.0 |
| YuE2-RS-FTW-4.6B v2, Ruach Studio's own model and the Studio's default from 2.1.0 (m-a-p's YuE2-3B grown from 28 to 38 layers), at Q8_0 (Q6_K on a smaller card); its BF16 · extra ([goldhub/YuE2-RS-FTW-4.6B](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2)) | the songs | CC BY-NC-SA 4.0 |
| YuE2-RS-TW 2.0 ×0.75, Ruach Studio's own fine-tune and the Studio's default from 2.0.6 until 2.1.0; RS-TW 2.0 ×0.9 and the seven RS-FW merges · extra ([goldhub/YuE2-RS-Finetunes](https://huggingface.co/goldhub/YuE2-RS-Finetunes)) | the songs | CC BY-NC-SA 4.0 |
| the IRA merge and the five IRAE (YuE2-3B with Mothersuperior's Instrumental and Real Audio folded in, the IRAE with monsterovich's Epic Trailer on top) · extra ([goldhub/YuE2-3B-Ruach_Studio-IRA-Merge](https://huggingface.co/goldhub/YuE2-3B-Ruach_Studio-IRA-Merge)) | other sound engines | CC BY-NC 4.0 |
| YuE2-VAE-RS x3 v1, Ruach Studio's own decoder and the Studio's default (m-a-p's Standard grown three times and trained on music, float32); x3 v2 · extra ([goldhub/YuE2-RS-Finetunes, VAE-RS/](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS)) | the sound decoder | CC BY-NC 4.0 |
| YuE2-Vae (Standard) | the encoder (covers, uploads), and a decoder beside ours | CC BY-NC 4.0 |
| Blend 0.666 ([Mothersuperior/YuE2-Vae-merge-0.666](https://huggingface.co/Mothersuperior/YuE2-Vae-merge-0.666)), a decoder of the Studio up to 2.0.6 · **excluded from 2.0.7 on** | none now: a take decoded with it keeps its decoder's name | CC BY-NC 4.0 |
| SheetSage2 with MERT-v2-FullSong | a score written from a recording (covers, a take's score from its sound) | CC BY-NC 4.0 |
| SheetSage2-Refined (anime-song's fine-tune, as our F16 GGUF) · extra | the transcriber's Refined mode | CC BY-NC 4.0 |
| the Kit's library of LoRAs: Instrumental and Real audio (Mothersuperior), sv-billie, DreamPop v2, J-pop | instrumental pieces, genres, a real-audio sound | CC BY-NC 4.0 |
| Whisper large-v3 (CTranslate2) | the lyrics check, timing | MIT |
| BS-Roformer ep317 · htdemucs_ft | stems (vocals, four) | not stated by its author · MIT |
| the stemmer's engines · extra (Engine → Models and LoRAs: Stemmer engines, 4.6 GB): six and eight's own, BS-Roformer-SW (six, eight), becruily's karaoke Mel-Roformer and UVR's 17_HP-Wind_Inst (eight) · BS-Roformer-Leap Xe (pcunwa) · the karaoke Mel-Band Roformer (aufr33, viperx) · MDX23C DrumSep (aufr33, jarredou) · HTDemucs 6s (Meta) | stems, each stage's engine chosen in the Stems node | not stated by their authors (fetched from them, never mirrored) · MIT (HTDemucs 6s) |
| UniverSR | upscale | CC BY 4.0 |
| Apollo-vocal (baicai1145, on Apollo by JusperLee) | the Voice upscale's bundle | CC BY-NC-SA 4.0 (the model's code CC BY-SA 4.0) |
| FlashSR (Jaekwon Im) · on first use: its weights from our models' repository, its code from him | the Voice upscale's bundle | the weights Apache 2.0, his code MIT (as he stated on 20.10.2026) |
| Qwopus3.5-9B-v3 (Jackrong's, on Qwen3.5-9B; GGUF of our AutoRound quant, through [llama.cpp](https://github.com/ggml-org/llama.cpp)'s llama-server, built by `launcher/extras.sh`) · extra | the Writer's own language model: quality for a 12 GB card, compact for 8 GB | Apache-2.0 |
| Qwen2.5-Omni-7B (GGUF, through [llama.cpp](https://github.com/ggml-org/llama.cpp), built by you) · extra | the style listener for training sets | Apache-2.0 |
| Qwen3-4B-Instruct-2507 · extra | the artwork's prompt writer | Apache-2.0 |
| the content filter (Falconsai's nsfw_image_detection) · extra | every picture the Artist and a take's artwork paint passes it | Apache-2.0 |
| Qwen-Image 2512 (its parts from Qwen; the transformer as GGUF Q4_K_M or Q6_K, by unsloth) with Lightning's 8 steps (lightx2v) · extra | the Artist's painter, a take's artwork | Apache-2.0 |
| Qwen-Image 2.1 · extra | the Artist's painter that edits by words; its fp8 fine-tunes as brushes, Turbo in 4 steps and Outpaint with their authors' adapters, fetched by you from Civitai | Qwen Research License: not for commercial use; the adapters under their authors' terms |
| the upscalers you put into `models/artist/upscalers/` (ESRGAN, DAT, HAT, SPAN…) | the Artist's upscale | each its own |
| Fish Audio Drama 3 (35B MoE, 3B active), as our GGUF quants Q4_K, Q6_K and Q8_0 with its LICENSE and NOTICE, at the Narrator's own pin · extra | the Narrator's voice | Fish Audio Community License 1.0: free for research and non-commercial use, and for commercial use while you and your affiliates take less than USD 500,000 a year from all sources (past that, notify Fish Audio and move to a licence of theirs); never a hosted speech or voice-cloning service for others, at any revenue; never an identifiable person's voice without their consent; never a model created, trained, distilled or improved on what it makes; its watermark kept; «Built with Fish Audio» on what uses it |
| the Ukrainian stress index, Ruach Studio's, of lang-uk's ukrainian-word-stress 2.1.0 (2.9 million word forms, from ULIF's «Словники України»), with its NOTICE, at the Narrator's pin · extra | the Narrator's Ukrainian stresses | MIT (lang-uk) |
| the Russian stress index, Ruach Studio's, every form of A. A. Zaliznyak's Grammatical Dictionary (6th ed. 2010, from gramdict's data: 2.2 million word forms), with its NOTICE and LICENSE, at its own pin · extra (from 2.0.8) | the Narrator's Russian stresses | CC BY-NC 4.0: non-commercial use only; commercial use needs gramdict's licence (human@gramdict.ru) |
| the Belarusian stress index, Ruach Studio's, of GrammarDB RELEASE-202601 of the Belarusian NLP community (1.26 million word forms), with its NOTICE and LICENSE, at its own pin · extra (from 2.0.8) | the Narrator's Belarusian stresses | CC BY-SA 4.0 |
| YuE2-3B for training (bf16 or int8) · extra | the LoRA trainer | CC BY-NC 4.0 |

**In the page** (one file, made by `build.sh`): the icons (Font Awesome Free, CC BY 4.0; Lucide, ISC), the logo's words (Montserrat, SIL OFL, as paths) and [abcjs](https://www.abcjs.net/) 6.7 (MIT), which draws the staff, are inside it; YuE2 Studio's score checker (Apache-2.0) is ported into it, and the lab carries the original (`lab/abc_tools.py`). **The fonts** (Raleway, Michroma and Liberation Mono by default; Noto Sans and Noto Sans Mono, IBM Plex Sans and Mono, Bodoni Moda, Space Grotesk, Roboto, Lato, Unbounded, Tektur and Jura to choose from; SIL OFL), and the Hebrew and Greek letters' own (David CLM, GPL-2.0 with the font exception; GFS Didot, SIL OFL), are served by the lab from `lab/fonts/`. **The piano roll's instruments** (the Salamander Grand Piano by Alexander Holm; the choir «aah» and the voice «ooh» of FluidR3 GM by Frank Wen; CC BY 3.0, shortened and made mono) are served by the lab from `lab/sounds/`. The page loads no script, stylesheet or font from the internet.

**Optional:** the Writer's own model (Qwopus3.5-9B through llama.cpp's llama-server, which `launcher/extras.sh` fetches and builds where the card has 8 GB or more), or a chat server of your own (vLLM, LM Studio or Ollama) or OpenRouter (the cloud, your key); a DAW (above); Modartt's Pianoteq, Organteq or Airteq for the Refiner's steps that play a stem again; `node` 22+ (YouTube in yt-dlp, the page tests) and Chrome or Chromium (the page tests); `flac` and `metaflac` (the FLAC test); `pip install mcp` on an agent's machine (`extras/ruach-mcp.py`).

## Extras

[`extras/`](extras/README.md) holds the helpers we wrote for our own work on the Studio and kept, because a user of the Studio may well need them too: a loop finder for long recordings (how much of a "three hour" video is new, and the new part cut out), a downloader of a video's audio for instrument sets, a slicer of training sets, a calculator of what a LoRA rank costs on YuE2, a workspace sung again with fresh seeds. [`extras/plugins/`](extras/plugins/README.md) holds Refiner plugins made by others and given to the Studio, installed only when you ask: the first is Steven Altsman's (manchuwook) **Basic Pitch**, a set of stems into MIDI. [`extras/debug-receiver/`](extras/debug-receiver/README.md) is the whole of what receives a debug journal sent from Engine → Debugging, published so anyone can see what is kept and how.

**Six voice adapters**, trained in the Studio's LoRA Trainer on Russian audiobook readers and named by the kind of voice they carry (a bass, two baritenors, three contraltos), never by the person, are on Hugging Face with their samples: [goldhub/Ruach_Studio_LoRAs `voices/`](https://huggingface.co/goldhub/Ruach_Studio_LoRAs/tree/main/voices); the instrument adapters (shofar, duduk) beside them.

**No warranty.** We use them and they work here. They are not part of the Studio, nobody tests them on your machine, and if one eats your files, that is on you. Read before you run.

## Roadmap

Where the Studio goes next, in the order we make it. Dates follow the work, not the calendar.

- **2.3.0: learning the Studio by using it.** An interactive guide through the rooms; the Videographer's several takes a shot.

Issues and pull requests are read and answered; the roadmap moves with them.

## What Comes Next

### Done › 2.0.0-rc2 (October 2026)

- **The engine on ggml 0.26.0**, with yue2.cpp's latest: a two-minute song in 51 s on an RTX 3090 (54–61 s before).
- **Another VAE in seconds**: every take keeps its latents, and + Standard, + Legacy, + Blend decode them again with the VAE alone (about 2 s for two minutes).
- **Lyrics that keep time**: each line's beats against its section's ruler, a syllable by each language's own rules and the consonants that take a beat of their own; the section tags offered as you type «[»; stress marks astray found; Ctrl+F inside a box.
- **The Creator**: frames over the room, the VAE in the ☰ menu under the model, Max length in Sampling, Denoising steps.
- **The Writer**: the whole notebook exported to one file and imported back, nothing written over.
- **Open** says what of a prompt file the form could not take; copying works on the machine's address; F5 keeps a run.
- **Windows 11**: a guide through WSL2, dropped on 25.11.2026 for the native zip ([INSTALL_WINDOWS.md](INSTALL_WINDOWS.md)).

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0-rc3 (October 2026)

- **The Writer's models with their prices**, from OpenRouter's list, as you type.
- **Every button that cannot be undone behind a dialog**, and drawing artwork for several takes or regenerating several asked first.
- **One shape for the icon buttons** across the rooms.
- **A voice's kind in the Trainer**: measured on speech and on singing, shown beside the set, with a name to give it.
- **The lyrics box as a code editor**: numbered lines, marks to jump between, mcedit's keys, the section tags under «[» along a song's arc with what each one is, the brackets checked before Generate.
- **End at…**: a take ending where you choose, its last seconds faded, from its kept latents in seconds; the tail after a Full song's proper end is the score's leftover bars, measured.
- **The logo is the name alone**: RUACH and the STUDIO block in each language, in the bar of one height, on the veil and in About; the tab's icon the name's first letter (R, Р, Π).
- **The Refiner's chain in the order of the work**: the stems split from the debuzzed and upscaled take and mixed by the remaster, the top drawn anew at the end.
- **The guide's Score and Voices on a Score**: YuE2's ABC line by line, and how a narrator and a choir are timed on one take.
- **The Artist room, an early preview**: pictures for your songs from a prompt of your own, in three shapes from one seed, painted by Krea 2 Muse, seen developing step by step and kept in a gallery; a square one becomes a take's cover.
- **[Pinokio](https://pinokio.co) on Linux**: install, start, update and more models from its menu; the work is done by bash scripts that run the same from a terminal ([INSTALL.md › Moving from a Pinokio install](INSTALL.md#moving-from-a-pinokio-install)).
- **The player where the songs are**: in two rows where they are heard and compared, in one elsewhere, and back with its take and its place after a reload.
- **Fewer tips**: none repeats what the screen already says.
- **The cards live**: each card's load and memory second by second, under it in Engine → GPUs and beside the server log, the Studio's card framed.

### Done › 2.0.0-rc4 (October 2026)

- **The models converted once**: the legacy and blend decoders and the sixteen sliders come as GGUF from [goldhub/Ruach_Studio_Models_v2](https://huggingface.co/goldhub/Ruach_Studio_Models_v2), so nothing is converted on your machine and no checkpoints are fetched.
- **Engine → Models and LoRAs**: what the install brings, part by part, here or not, fetched again from the Studio (a download cut short goes on where it stopped), and the extras each asked with its size.
- **Engine → Folders**: the songs, the trash, the Artist's pictures and the Writer's documents moved to any disk from the page, checked file by file.
- **The downloads made whole**: a failure says why and is tried again, the LoRAs come with the install, BF16 beside Q8_0 from Pinokio's More models.
- **The Artist in three columns**: the prompt, the picture as it develops with its run's data, the gallery in even tiles; Stop while it draws.
- **Find and replace** in the lyrics and the style (F4 or Ctrl+H), the lyrics as a `.txt` named by the Title, a second tag on a line, ♂ and ♀ in the Style.
- **The player**: the take's menu on its wave, the sections on the wave, a sound when a run ends.
- **Nothing from the internet in the page**: abcjs and ten font families served by the Studio itself; Ctrl+S, Ctrl+N and F5 that keep your work.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0-rc5 (October 2026)

- **The Artist room, nearly whole**: a reference picture to paint from, its mask, painting around it, and the canvas as InvokeAI's (the picture placed in each shape's frame by hand, the mask painted over it); LoRA adapters, up to four, each muted at a click; Qwen-Image 2512 and 2.1 beside Krea 2 Muse, with Lightning and the samplers we paint with; an upscale to 2K and 4K; two runs at a time; a painter streamed from RAM when it does not fit the card.
- **The page in all six languages**, wall to wall, and the cheat-sheet's descriptions with it.
- **The wave's sections are the lyrics' own tags**, each where Whisper hears its first line.
- **A new studio reads its machine at its first start** and offers what suits it; a VRAM limit for each card; one card for everything (the engine lets its models go for a job).
- **The server log on either side**, the Artist's own log beside it, and a window of its own with the cards live.
- **Trash (Art)** in the Librarian; the LoRA Trainer's runs go on to more epochs.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0-rc6 (October 2026)

- **The Artist room, nearly closed**: regions (up to three parts of the frame, each with words of its own), a reference edited by the prompt's words or used for its style alone, a second pass at ×1.5 or ×2 with extra noise as Viktor's ComfyUI workflow paints it, Qwen-Image 2.1 on a 16 GB card, adapters' strength over the steps and from Civitai, a painter kept between runs, a run's pictures on several cards, upscale in passes with TTA, protected pictures; the whole room in depth: [docs/ARTIST.md](docs/ARTIST.md).
- **Five more languages**: French, Portuguese, German, Japanese and Chinese, the page whole and the guide in all twelve.
- **SUNO's quick ideas**: Crop and Remove a section on the score's bar lines, Adjust speed with the tempo written into the score, Tighten these lyrics and style suggestions, the wave's sections on the music's own changes, and the take's whole spectrogram over the player.
- **The LoRA Trainer, held at 90 %**: it trains well on our own songs and voices, and your sets and scenarios are not ours; tell us how it went, with the set, the mode, the settings and what you heard ([a trainer report](https://github.com/igrbible/Ruach_Studio/issues/new?template=trainer-report.md)).

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0-rc7 (October 2026)

- **Songs edited as the model writes them**: Replace a section from the player's wave, its words sung anew between the rests the ear finds and the rest of the take kept to the sample, several sections in one go; Free tempo; two guidances, the style's pull and the lyrics' hold.
- **Compare**: a take with its namesakes, or two to twelve checked, in one player from the same second, each heard as it is: its wave with the second under the pointer and a ruler under it, ⏪ ⏩, the second kept or each from its start, thumbs and star, 👎 to show or hide the disliked, each version placed by its own sound (a print through gear comes back late), an A–B loop on the ruler, a blind mode, a moment marked into the take's note, and each take's own menu on its row.
- **The Studio's own LoRA Trainer, whole**: epochs, score mode (Full, Melody) and the separation of vocals and music; AI-Toolkit no longer needed.
- **Covers by the cards**: Qwen-Image 2512 where a card holds it, Krea 2 Muse below; a cover copied to a take's namesakes; the Refiner's Colour (vinyl, tape, room); the Artist's guide in twelve languages.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0-rc8 (October 2026)

- **Every weight from one repo**: [goldhub/Ruach_Studio_Models_v2](https://huggingface.co/goldhub/Ruach_Studio_Models_v2) is the Studio's own disk, file for file, the LoRA Trainer's base in it; the install takes all of it from there at one pin, and a file renamed or moved into a folder of your own is known by its content.
- **The Artist on Qwen-Image alone**: Krea 2 out; the brushes in one list; Qwen-Image 2.1's fp8 fine-tunes, its Turbo in 4 steps and Outpaint; a picture's note; ten adapters shared by their authors.
- **Who may open the Studio**: Engine → Security, asked at the first start; the Studio on port 7777.
- **Guards and comfort**: no take outside a workspace that takes them; the lyrics' arc and the voices among their tags; a font and a size for the section marks, the buttons and the rooms; the Creator's long lists in the Studio's dialog.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0-pre (October 2026)

- **The Refiner as a canvas**: every step a node, wired the way the sound goes; seven pipelines shipped and a plugin's own, run up to any node, bypass, clones, profiles; the chain on many takes at once.
- **The DAW, a preview**: the take's stems on lanes over a console: a version per lane, EQ, compressor, sends, buses, VCAs, sidechain, automation, fades on a cut, moving and copying, the master's EQ, compressor and limiter, inserts through the Digital Gateway; **Mix** renders it on Forge.
- **New steps**: Whole lead, Voice upscale, Before and after, Match to a reference, the Digital Gateway; eight stems by their proper names; steps of your own as plugins, on a set of stems and on the GPU too ([docs/PLUGINS.md](docs/PLUGINS.md)).
- **The Creator**: each LoRA's wave through the song and a budget for the adapters that share their layers; the IRA merge; the denoising steps on a slider; Also render with; the Creator's versions; the song's length by its mode.
- **Content Credentials (C2PA)** on every download; the Engine and the guide over the room in tabs; every job's progress above the player; new pictures of every room.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.0 (October 2026)

- **Ruach Studio's own fine-tune**: YuE2-RS-FW folded into the base at seven points of its training, each named by its epoch and strength ([goldhub/YuE2-RS-Finetunes](https://huggingface.co/goldhub/YuE2-RS-Finetunes), CC BY-NC-SA 4.0); RS-FW 2.4x0.75, the safest, was the Studio's default and came with the install until 2.0.6; the adapters themselves are not published. **Its vocabulary**, every word it was trained on and its scores' keys, counted: [docs/FW-VOCABULARY.md](docs/FW-VOCABULARY.md), searchable on [the Studio's page](https://ruachstudio.art/#vocabulary) and in F1.
- **Songs edited as the model writes them**: Extend from any moment; a section sung once more, a line re-sung, a window sung anew with its neighbours kept and the sound decoded whole; a take arranged anew from its sections and matched section by section; music before a repeat and an interlude written by the model; the opening alone.
- **The piano roll** (beta): the scores YuE2 writes opened and played on real instruments, its Vocal singing the vowels in phrases; Chords, and a chord bed the model sings over; a segment transposed; MIDI for the whole Studio and a MIDI API; a planned score read before it is sung.
- **The Refiner is its canvas, and the DAW (beta) had a sound engineer's pass**: the nodes wired as the work flows; Voice tamer, Voice attack and body, Bass under the kick, Details up, Mono Maker, Peak glue, a true-peak ceiling and the voice transposer; the console's solo, reference, fades, typed values, parallel compression, a gate on every strip, returns with pre-delay, LRA and PLR.
- **Listening and choosing**: the playlist and its crossfade; Compare from memory, up to twelve takes, with a star, a dislike and a note; the Library's cards anew; the lyrics timed word by word; the tags in every download.
- **The Trainer**: on several cards; a rank for each half, and tracks without the music lesson; saves in tenths of an epoch, Pause and Resume, the held-out best; the learning rate honest, with a fade; datasets as parquet.
- **Lettering on a cover**: the title and a second line painted into the picture by Qwen-Image, each picture read back and painted again when misspelled.
- **The engine**: at upstream's level; AB2 at 48 steps by default; Full an octave lower by default; a job names its backbone and Regenerate keeps a take's own; the IRAE merges in the lineage; the sound decode's ladder, an experiment in the Creator's Sampling; Intel Arc as a beta.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.1 (October 2026)

- **The Studio's own Writer**: Qwopus3.5-9B-v3, quantized with AutoRound and moved into GGUF bit for bit, on your own card through llama.cpp's llama-server, quality for 12 GB and compact for 8 GB; the default where it is here, so the Writer needs no chat server of yours and nothing leaves the machine.
- **Playing and choosing**: a take starts on a slow line before all of it has come; Engine → Defaults for the player's steps, its clicks and the disliked takes; a double-click plays a card; a workspace moved into another.
- **An https door for MIDI**, the log's own window with every view, the Trainer's progress in the log, and the fixes of the days after 2.0.0.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.2 (October 2026)

- **The writer gives its card back**: a room that needs the card the Studio's writer holds gets it; the writer leaves unless it is answering.
- **The playlist's «Up next» and «Play only»**, and a training that goes on when one of its cards runs out of memory.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.3 (October 2026)

- **Sound to MIDI**: MuScriptor turns a take, a stem or any file into multi-instrument MIDI, in the datasheet and as a Refiner step, and opens it in the piano roll.
- **The Videographer (beta)**: four rooms on one canvas (Editing, Shots, The idea and the look, Animatic and clip); a take cut into shots at its sung lines, the cuts moved onto the beat, the scenes written with the Writer, every shot drawn by the Artist in one go around one hero kept across them, an animatic and a clip with the sung lines, a title and credits, a cut, a dip to black, a flash or a dissolve between sections, in 16:9, 9:16 or 1:1; each shot set in motion by MiniMax H3 (draft or final, long shots in pieces without a seam) and made larger by SeedVR2; an edit page in the manner of DaVinci Resolve, and the plan as an editor's project (OTIO, EDL).
- **The Refiner's canvas, closer to ComfyUI**: each node's window as large as what it holds, Ctrl+wheel from 50 to 200 %, Mute and Bypass (Ctrl+M, Ctrl+B), a bucket of up to ten takes run as a batch, the way kept as a profile (Ctrl+S, each flow its own layout), and on the running node a bar with its time left and a Stop.
- **Adapters against their model**: one trained on another model (YuE2's on the RS-FW fine-tune, or the other way round) is marked, asked before it goes in and muted when the model changes; the Studio's trainer writes its base into every adapter it saves.
- **The Refiner's MIDI orchestra and Ambient**: a stem played again by sampled instruments (sfizz, FluidSynth); a fireplace, rain, thunder, a forest, water or birds under the song, as a strip of its own in the DAW.
- **Sung to the end?**: Whisper says whether a take's last lines were sung and Regenerate from… starts where they stopped; the Librarian checks many at once and marks the takes.
- **The Library**: reactions beside 🔥 and 💎, blind listening for a workspace, the player's stream in FLAC or Opus, and its place kept in a take.
- **The Remaster's Colour** gains cassette, radio and hall; an adapter's wave gains Rise and Fall; End at… finds the coda after the song.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.4 (October 2026)

- **The DAW as an audio editor**: a drag selects; the selection is moved, copied, cut, silenced, faded or raised from its right-click; the level's line over every wave is taken at a point up into a peak or down into a fade; Ctrl+E splits; the place a stretch leaves fades into its silence and out of it, its fades drawn with the right button or set by sliders; a selection's edges cling to sections, splits and the playhead.
- **The DAW's lanes and console**: each lane its own height and its own right-click menu; the console pinned beside the lanes, on hover at the right edge, or floating.
- **Pianoteq**: a step of the Studio's own on a set of stems, played by the Pianoteq you installed and activated, into a lane of its own in the DAW.
- **The Refiner's nodes in FULL**: every step's settings on its node's face as ComfyUI's rows (name … ◀ value ▶), folded and unfolded; a node's output in its window.
- **The Studio on a phone**: the Creator, the Writer and the Librarian in one column, the player in one row.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.5 (November 2026)

- **Every peak left whole**: the engine's hard clip (Peak clip) taken out; the song leaves the engine as it is, and loudness is the master's work.
- **A take's family tree**: every take it came from and every take made from it, the Refiner's versions inside; a click shows it in the Library, the way there and back.
- **Compare, deeper**: each version heard as it is and synced by its own sound, an A–B loop on the ruler, a blind mode, a moment marked into the take's note.
- **Before and after**: a node that measures any two sounds against each other: their spectrograms, their difference, the measures and a verdict.
- **Your first node**: a guide to the Refiner's nodes and an example to copy; Basic Pitch, the first plugin made by someone else (Steven Altsman).
- **Pianoteq, whole**: its own window (presets, effects, the pedals) and a tab of its own in the Engine.
- **The Studio over https**: its own authority trusted once, the settings handed over; MIDI, the console's own window, the clipboard and the Writer from another computer.
- **The DAW's lanes**: S L R M, polarity, colour, fold and order; a whole lane shifted in time; the level on the console; a layer from a bank under the song.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.6 (November 2026)

- **RS-TW 2.0 ×0.75, the Studio's default**: Ruach Studio's second fine-tune, the Tsunami Wave (TW), trained over RS-FW 2.4 ×0.75 of the First Wave (FW) and folded back into it, comes with the install at your backbone's format; a model you chose stays yours. ×0.75 is the safe balance; ×0.9 is «tectonic», the most fire in the blind listening and no promise of stability, fetched only when you ask (`heresy/fetch-heresy.sh --tw 2.0x0.9-Q8_0`). Both at [goldhub/YuE2-RS-Finetunes](https://huggingface.co/goldhub/YuE2-RS-Finetunes), both in [the ring](#the-ring-yue2-against-suno-v6-and-musicful).
- **The debug journal**: Engine → Debugging, off unless you choose it, keeps a day of what goes wrong in this browser: what was clicked (never its words), keys pressed as commands (never what you type), the requests and the page's errors. *Download* and *Send* first scrub it on your own machine with the Studio's and the lab's logs (prompts cut out, names turned into marks, your folders, names, addresses and keys gone), show what the guard still found, and only on your yes save it or send it to the Studio's receiver for a ticket number ([what it keeps](extras/debug-receiver/README.md)). It tells a stalled line from a stalled page: keys by their code and never a modifier alone, nothing at all from a secret field, a hidden tab marked, the connection, the build beside every error, the long tasks and the memory, each write refused, sent again or lost; the lab's own log says when each request came, how long it took and who asked.
- **A bad line said, never hidden**: each change the page sends is counted until the Studio answers (a cloud with the count in the bar), the quick ones sent again with the same id and done once, and a change lost after three tries said so, never left to look saved; a broken link in the bar when the line itself is stuck; the window that holds the Studio keeps it through a stall, and a read-only window greys what writes and says why a change was not saved.
- **Every writer in one place**: Engine → Writer and Artwork holds the Studio's own writer, vLLM, LM Studio, Ollama and OpenRouter, each with a tick, its state and *Test connection*; the Writer, Tighten, the style's suggestions and the Videographer ask only the ticked ones that answer, and the OpenRouter key is kept by the Studio on this machine, never in a browser and in no backup.
- **Tail guards on new takes**: ∿ among the player's switches, off unless you choose it (also in a take's menu and in Engine → Defaults): each new take's end checked as it lands, for a sound that comes back after a silence (End at… offers that second) and, with lyrics, whether its last lines were sung (Whisper only while a card has room, never on the processor).
- **The compare window, anew**: Blind (🫣) across the Studio, a version titled «the original» keeping its name and the first place; one 📄 for the style and lyrics of the version playing; Play on, Ring and Shuffle; its own volume to 150 %; the wave ×2 and coloured by its bands; Wide to 2000 px; up to twelve takes from the Librarian. **+dB**, there and beside the player's volume, plays a take as loud as the old Peak clip made it.
- **The More menu (☰) in a new order**: GPU and VRAM, Model, VAE, then Engine, Theme and Guide in one row, and Text size last; Export to DAW left it for a take's menu and the Refiner (Ctrl+Alt+8 opens it).
- **Hebrew and Greek in fonts of their own**: every Hebrew letter in David CLM and every Greek letter in GFS Didot wherever they show (the lyrics, the titles, the styles), the rest of the line in its own font; Engine → Appearance → Fonts changes them.
- **The Creator** (the Musician since 2.0.7): both waves' vocabularies, the First Wave's and the Tsunami Wave's, under the Style and as tabs of the ♪ cheat-sheet, every word of your style the training data knew and how many tracks named it in each; Full's planned Vocal line sung as the model wrote it by default (an octave down is a choice in Engine → Creator Heresy).
- **The Librarian to the end**: a take found by its ID wherever it lives; hidden takes counted and shown again; workspaces archived out of sight; a loose search (words in any order, `*` and `?`, `!word` to leave out); a whole workspace in the playlist, albums with square covers.
- **Sounds and the DAW**: SFZ banks built from your own recordings by the Trainer, ready in the DAW's + Layer; Organteq and Airteq beside Pianoteq in the Refiner; a DAW lane's sound as a preset, markers, and the master's loudness against a platform's target (it only says).
- **A safer Studio, after a full audit**: a page of another website can no longer drive the Studio on your computer or network; Engine → Security refuses networks beyond the private ones; `RUACH_HOSTS` names the extra names your Studio may be reached by.
- **What the last audit found in the rooms, mended**: the Takes column's ⋯ sends the non-favourites of its workspace to the Librarian's trash, never past it (a take with a mark, a reaction or a note stays unless you tick it); the Refiner keeps your way across F5; a take's note survives a 👍; a workspace's marks go with it when it is deleted, poured or merged; every run filed in the workspace it was sent into, a refusal said with its reason; Instrumental kept with the take; «Song complete» only over a kept take; a reload no longer says the Studio is open in another window.
- **Doors, reloads and a new address**: another site can no longer put the Studio in a frame (Pinokio still can; `RUACH_FRAME_ANCESTORS` names more); the fonts, sounds, covers and icons are kept by your browser under a key of their own content, so a new build or release fetches only what changed; the Studio's page at its own address, [ruachstudio.art](https://ruachstudio.art), linked from F1 › About.
- **The Studio as an app**, from Chrome's or Edge's address bar (a PWA, nothing of it kept offline); the Intel Arc an equal member of Engine → GPUs; the clip's look (3D LUTs) and film in the Videographer; the player whole at any zoom and width; the page gzipped over a slow link.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.7 (November 2026)

- **Our own decoders, the Studio's sound**: YuE2-VAE-RS x3 v1 decodes every new take and v2 stands beside it, m-a-p's Standard grown three times and trained by us on music, in true float32 on NVIDIA cards; a take's VAE switch decodes any take again from the music it holds; Engine → Defaults chooses the decoders offered (up to three, Standard among them if you want it); Legacy and the 0.666 Blend leave the Studio. Public with their study, a programmers' guide and an integration kit for ComfyUI and YuE2's own pipeline: [the weights](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS), [the study](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-study.html) and [the programmers' guide](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-integration.md).
- **The Narrator**, a room for the spoken word: your text read aloud by Fish Audio's Drama 3 through audio.cpp, in the quant your card allows or on the processor, as narration or a dialog; stresses from your marks and your dictionary, lang-uk's for Ukrainian, and a big dictionary of your own for Russian or any other language ([NARRATOR-DICTIONARIES.md](docs/NARRATOR-DICTIONARIES.md)); Whisper hears every piece and a word lost or added is read again; a take fixed piece by piece, its pauses shaped to the hundredth; a book read part by part in one voice, a recording turned into a script; its own realm in the Library and its own speech chain in the Refiner. Built with Fish Audio.
- **The rooms by their new names and in a new order**: the Musician (once the Creator) and the Narrator; the keys 1–8 with the Narrator second, the Engine on 0.
- **The page in Hebrew**, right to left, its thirteenth language (נפחות רוח); the Greek letters in Noto Sans by default.
- **The DAW grows up**: a bar grid from the take's own tempo and sections, a chord and key lane, a reference at equal loudness, Bounce in place, Audition from the click point, the automation's shapes and an LFO; your markers and the score's chords and lyrics into REAPER.
- **The Videographer for quality**: MiniMax H3 at 1280 × 704, the hero in his own words and as a shot's last frame, cuts on the bar grid, karaoke, colour matched across shots, film and titles, every card of the lab at once.
- **The compare window**: First and second from any two versions with their measures in a table, an A–B loop with grips that holds the playhead, flags to the millisecond, one clock with the player.
- **The Artist**: SeedVR2 as an upscale pass, a size of your own, the painter's pass at the end of a chain, Viktor's ComfyUI way and a samplers grid.
- **Two transcriber modes** where a score is written from a recording, named alike in every language: **Heretical**, SheetSage2 with the bf16 angles it was trained with (the default), and **Refined**, anime-song's community fine-tune SheetSage2-Refined; each tooltip says what it is, whose it is and what it risks. SheetSage2 with exact angles (the scores before 2.0.7) left the page; a set whose sheets it wrote keeps them.
- **Legacy and Blend out of the Studio**: Standard and our two decoders remain; a take decoded with Legacy or Blend before keeps its decoder's name.
- **Around the rooms**: a live spectrum behind the player, the system bar in every room, the page a centred block of 2560 px on a 4K screen, the worn words of each language marked, a song or a reading asked before it waits long behind other work, every file the engine writes whole or not at all, and the AppImage with a window of its own and its own C library.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.8 (November 2026)

- **The Writer in two worlds and in order**: a song for the Musician or a reading for the Narrator, the Library's realm knob in its bar, each world with its own tasks, templates, charter and preferences; the document, the Writing room and the LLM assistant's output as three steps of one accordion, a start canvas of cards, the notebook's acts as icons; a song's versions under one name in the list, any version compared with any other, the trash brought back.
- **A Writing room you can trust**: it writes into the open document (or the Musician's song in hand) and says which, never changes your lyrics unasked, says an empty answer as empty, keeps every answer with its brief and model, counts the question before it is sent and stops when you say so; the Studio's own writer reads 32,768 tokens and runs on an Intel Arc too.
- ~~**Higgs TTS 3 by Boson AI**, the Narrator's second engine beside Drama 3: fetched from Boson's own repositories by your own hand once you accept its licences, never mirrored by us; a model behind a licence or a gate asks once.~~ Taken out in 2.1.0: Drama 3 reads alone.
- **The Narrator grown**: figures said in words in the case the sentence asks (Russian, Ukrainian, Greek); the stresses of Russian (A. A. Zaliznyak's Grammatical Dictionary, from gramdict's data) and Belarusian (GrammarDB) come with it beside Ukrainian's, clitic groups and homographs read as the language says them ([NARRATOR-DICTIONARIES.md](docs/NARRATOR-DICTIONARIES.md)); polytonic Greek read as monotonic; Japanese and Chinese cut at their own stops; a seam guard and the Speech de-clicker take out the knock where pieces meet; Whisper's ear off, or a take heard afterwards.
- **Voices**: a voice builder that makes candidates from a description and keeps the one you choose; twelve stock voices, one for each of the Narrator's languages, made by Drama 3 itself from words alone, and Drama 3's own set. Built with Fish Audio.
- **The Narrator as the Musician's mirror**: its room in the Musician's cards and icons; a reading read again or reused four ways, with a passport and a menu of its own; a book as one card in the Library; Drama 3 on an Intel Arc through Vulkan, and Q8_0 by default on NVIDIA cards.
- **The Videographer's two viewers**, as an editor's: the animatic or the clip on the left, the edit's program on the right, one sound in the room; the edit's own tracks for the shots, the titles, the karaoke, the look and the song; your own fonts in the titles; a light copy of a clip for a slow link.
- **Every model kept at home by its content**, and every pin asked on Hugging Face before each release, so a model deleted or changed upstream is found before a release, not after it.
- **Long songs whole by default**, held to one window of the model's context; the pieces an experimental choice.
- **Around the rooms**: a score without its key line sung and its key offered; one rule for every name the Studio gives; the Trainer's eight charts for every run; «aa» and «AA» for the case of a text; notes of 6000 characters; abbreviations kept as themselves in every language; the engine measured on Vulkan beside SYCL (the Arc stays on SYCL).

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.9 (November 2026)

- **The Studio on Windows 11 and on a Mac with Apple Silicon, natively (beta)**: one zip each, no WSL2 and no Docker; on Windows `RuachStudio.cmd` with the CUDA engine for NVIDIA cards from Pascal to Blackwell and the processor's beside it, on a Mac `RuachStudio.command` with the Metal engine for macOS 13.3 and later; made and tried for the Musician and the Librarian, the other rooms following one by one; unsigned, so SmartScreen and Gatekeeper ask once ([Windows and macOS](#windows-and-macos-native-beta)).
- **The AppImage on the newest Linux libraries**: it takes no library from the system but the NVIDIA driver, so Arch, CachyOS and Fedora's newest no longer stop it ([#10](https://github.com/igrbible/Ruach_Studio/issues/10)); its window light unless the desktop is dark.
- **Vocal over My Backing**: the Musician's Cover or Remix reads an instrumental of yours (its key, tempo, bars, chords and parts), sings your lyrics over its chords and lays the voice onto your backing bar by bar, both stems kept; your backing never changed.
- **The Musician grows**: a song's history with every version and its takes; re-sing from the break nearest a moment; several scores side by side before any sound; Re-denoise and Re-decode from what a take kept; the lyrics' density against their genre; a style's ceiling of 800 characters without spaces, 200 the ideal; a queue of 12 songs (up to 20) and a question before Generate jumps it; Multistep the sound solver everywhere.
- **The players play a take as it is**: no compressor or limiter in any player, so the low end no longer pumps on loud passages.
- **The Narrator**: your own voice cut on its wave; ~~Higgs v3 holding its voice through a long narration~~ (taken out in 2.1.0); Greek read polytonic as written; Drama 3's Window and Scene; a stalled or cut piece read again; tags suggested by the Writer's model.
- **The Trainer**: its curves together on their own scales, values under the cursor, a run started by hand shown and steered, its list in a blink while a run trains, a score-mode run without sheets stopped aloud; the Studio ready for a grown 4.6B backbone beside the 3B ones.
- **A page that rests when you do**: a tab at rest asks for the cards once in 50 s, the bars and canvases redraw only what moved, the Library and the covers' list answer from what did not change.
- **One gate for every sound brought in**, by its bytes, never its name; a take's datasheet says its licence part by part; a failed computation stops a song instead of making silence; the GPU tested at start, the processor taken when it fails.
- **Around the rooms**: one field height of 34 px, the Studio's own checkboxes and radios, the Library's eye that remembers, the Guide's Hebrew right to left, one name for each processor, the audio upscale working again; from Timon's yue2.cpp the music cache in Q8_0 and tinyBLAS; from leeQzz's fork the lyrics' guidance in the API.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.0.10 (November 2026)

A hotfix for 2.0.9, from [#13](https://github.com/igrbible/Ruach_Studio/issues/13):

- **Songs follow your sections**: in Full and Melody the planned score now writes the lyrics' own sections in order (no Bridge or Outro dropped, no Interlude made up) and the song does not end before the last one; «Follow my sections» beside Chords, on by default.
- **No restart after the Outro**: the engine no longer makes the music run past the planned end; the song ends with its plan.
- **No out-of-memory from the Writer's model**: when you press Generate, the Writer's local model leaves the CUDA card the song sings on, and the page tells you.
- **Unload frees every room's models**: the bar's Unload now lights for and lets go of the Writer's, the Narrator's, the Artist's and the Videographer's models too, not only the song engine's; the heavy Artist and Videographer models ask first.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.1.0-rc1 (November 2026)

- **The Section editor**: a take's sections as a strip over the whole Musician room; queue one edit a section (replace it, re-sing a line, sing it once more, insert an interlude or a part, repeat, remove, re-sing to the end, extend) and assemble them into one new take, the source kept; a take with no score of its own gets one written from its sound first.
- **The Narrator in three columns**: the text, «At hand» and the voice side by side; the lyrics editor's tools and «[» for tags and voices; its readings on the right with reactions; the first 2, 3 or 5 minutes and up to four versions at once; Top-p; a director's line for Drama 3 written by the Writer's model; your own voice renamed, cleaned or given a profile.
- **Versions everywhere**: the Writer, the Narrator and the Musician keep every version, 1.0 when none is set; a song lives in the Writer from its first save, and Ctrl+S in the Musician reaches it.
- **Workspaces and the Library**: an emoji for each workspace and section in an even column of the tree, its order and filters in a chooser, a card's workspaces opened in one click; lower, tidier cards; a history of plays and downloads (Ctrl+H, Ctrl+J); play-on from 0:00 in the list's own order.
- **MIDI export in one window**: the score's MIDI at once, or MuScriptor on the mix or per stem, on the take's own beats.
- **The DAW**: «Live» in the browser or «Forge» rendered by the Studio; a lane as a spectrogram; detached windows that follow your screens.
- **Songs**: «Follow my sections» (2.0.10) off by default under the planning modes, with a guard that asks before a plan past 4:00; [Interlude] with words stays an interlude; the music cache in 8 bits for smaller cards.
- **Windows**: `RuachStudio.exe` starts the Studio without console windows and makes a tester's report; the Weights panel and the system bar work natively ([#15](https://github.com/igrbible/Ruach_Studio/issues/15)).
- **Around the rooms**: one play button everywhere, ✕ at the top right of every dialog, the Trainer's honest cards and clock, a deleted take freeing all of its files, Pinokio's page listing what the Studio stands on.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.1.0-rc2 (November 2026)

- **The whole of YuE2 in the install**: m-a-p's own backbone beside ours, both decoders, and the transcriber with its Refined mode, so covers and remixes work from the first start; an update brings the transcriber once.
- **A missing model says so**: a control the Studio turns off because a model is not here looks off, names the model and opens Engine → Models at it; a refused download says why.
- **Workspaces**: every chooser of workspaces is the Library's own tree, with its emoji column and the sections in a petal to the right.
- **The guide in Hebrew**: F1 opens the whole guide and the Narrator's in Hebrew, right to left.
- **The Narrator**: a voice for each paragraph; its voice laid over a song's clip in the Videographer.
- **The Musician and the DAW**: how long a song can really be beside Max length; a plan with a chord that swallowed its notes planned again; comping a stretch from another version of a stem; the Refiner's Compare node.
- **The Trainer**: its steps show the run you chose; the run's events in every chart view.
- **Windows, macOS and Pinokio**: every room's Python found on Windows, no firewall question at the first start, the debug journal with the engine's and the lab's logs.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.1.0-rc3 (November 2026)

- **Windows natively, WSL2 gone**: RuachStudio.exe runs the native zip alone; FFmpeg 9.0.2, FluidSynth 2.5.7, llama.cpp's and audio.cpp's servers and the sound-to-MIDI transcriber come with the package, for a card and for the processor; the tester's report names each program with its version.
- **UTF-8 from any folder**: a Studio in a folder with spaces or Cyrillic, songs in one, Cyrillic tags and lyrics: every file, pipe and console in UTF-8; every part of Engine → Models fetches without bash; the model cards come with every install.
- **Amp (NAM) in the Refiner**: a stem through a capture of an amp, a pedal or a rig; ten captures by their authors under MIT with the install, your own .nam files beside them.
- **The players**: a stereo wave tinted by its pan in the player, the compare window and the Refiner's tree; the compare window taller, its 👍 following 🔥 and 💎, the live spectrum in its head.
- **The Videographer**: a clip's whole render as one order for the night; Qwen-Image 2.1's key frames read in one pass per card; DejaVu Sans as its own font on every system.
- **Guards**: a training track mastered past full scale scaled to −0.1 dBFS before the decoder; private voice adapters kept out of every publish under any name.
- **Pinokio cut to a minimal Linux menu, unsupported**: the Studio installs from its GitHub clone on Linux (Pinokio's menu runs the same `launcher/install.sh --yes` and start), and from its own packages on Windows and macOS; a Pinokio install moves over with its models, settings and songs ([INSTALL.md](INSTALL.md#moving-from-a-pinokio-install)).

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.1.0 (December 2026)

- **YuE2-RS-FTW-4.6B, our own model, the default** (v1, Early Preview; the weights will be updated in v2): m-a-p's YuE2-3B grown by us from 28 to 38 layers and trained further on music ([its page](https://ftw.ruachstudio.art), [its weights](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B)), with our YuE2-VAE-RS x3 v1 decoder; a new install brings it at Q8_0 (Q6_K for a smaller card), a Studio updated from its old default is moved to it once and says so; the model list by sections, the grown models first.
- **The DAW as a tool of its own**: a project from nothing; a MIDI file of your own as lanes, each played by any instrument; the score's notes and the sung words under its chords; the Refiner's steps as a chain on a lane, a bus or the master; a take split in the DAW itself, and a second split by other engines on the same lanes; a mix as a take of its own.
- **The Musician around a canvas**: Setup, Generation and Passport in its third column; Sampling from ten presets instead of the shape sliders; where the score comes from asked in one place (the model, a recording, your take, your own MIDI or ABC); the score's own seed beside the music's, and the preset each take keeps; guidance 2.4 with the lyrics at 1.6; All modes sing Full, Melody and Minus from one plan.
- **Songs fit the card again**: the music's cache sized to the song (a long song beside the 4.6B in 6.3 GB instead of 10.9), the idle models leaving first; a broken score planned again on seeds of the song's own.
- **Stems**: the stemmer chooses its engines; six and eight stems by the Stemmer engines part, fetched only when you ask; the drum kit's pieces as lanes of their own in the DAW.
- **AMD cards as a beta, through Vulkan**: a third engine in the Windows zip, `./build.sh --vulkan` on Linux; the monitors read AMD and other cards without nvidia-smi; Pianoteq, Organteq and Airteq on Windows and macOS.
- **The Narrator**: Drama 3 alone (Higgs taken out); a voice of your own holding in every piece; a reading on the Arc going on where a song stopped it.
- **Around the rooms**: Engine → Disk space watching the outputs, the Studio's folder in rings; downloads as in Chrome, with their progress; Engine → Models checking the weights against our SHA-256 sums; an update naming the optional models it brought; the 💎 sets under their models' roots; the Library's filter for everything a take can be; agents through MCP, documented ([docs/MCP.md](docs/MCP.md)); nothing in the Studio asks for money.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.1.1 (December 2026)

A fix for 2.1.0, from [#26](https://github.com/igrbible/Ruach_Studio/issues/26) and [#28](https://github.com/igrbible/Ruach_Studio/issues/28):

- **The score right again on RTX 50 cards**: on Blackwell cards (the RTX 5070, the 5070 Ti and the rest of the series) the engine no longer writes garbage instead of a score; CUDA's programmatic dependent launch, used only on cards of compute 9.0 and newer, is off unless you set `GGML_CUDA_PDL` yourself. Every other card sings exactly as in 2.1.0.
- **Diagnostic switches for RTX 50 owners**, all off by default: `YUE2_NO_INPLACE=1` (the attention's Q, K, V as copies, as in 2.0.10), `YUE2_KV_FULL=1` (the music cache for the whole context), `YUE2_FA_VEC_N1=0` (a single-sequence decode on the MMA kernel, as on an RTX 30), `YUE2_FA_STREAM_K=0` (the prefill without stream-K) and `YUE2_NO_FA_LM=1` (no flash attention in the music half); one at a time, if a score still comes out garbled.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### Done › 2.2.0 (December 2026)

What was made since 2.1.2:

- **YuE2-RS-FTW-4.6B v2**, the default model, from its own repository [goldhub/YuE2-RS-FTW-4.6B_v2](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2); an update from 2.1.x replaces v1 by SHA-256. Try it first in the browser: [the Studio on Hugging Face Spaces](https://huggingface.co/spaces/goldhub/YuE2-RS-FTW-4.6B-Studio).
- **The 256 chain** (U1 + D256) decodes every new take on an NVIDIA card, offered once with its 2.5 GB; x3 v2 on the processor.
- **Heun at 64 steps** is the default sampler of the sound half.
- The compare window: the frame hum read to 350 Hz on one zero axis, versions whose take left the library dropped, the picked rows to a workspace or the trash.

### Done › 2.1.2 (December 2026)

What was made since 2.1.0, with [#29](https://github.com/igrbible/Ruach_Studio/issues/29) first:

- **Your own LoRA on YuE2-RS-FTW-4.6B**: the Trainer trains on the Studio's default model unless you choose YuE2 3B, asks on which base when a training starts (and can remember it), and fetches the 4.6B's trainer file from Engine → Models. An adapter made for the 28-layer models is flagged and muted on the 4.6B, with its reason.
- **A preview with each save** and **the learning rate by points** for the AR and the NAR, both optional.
- **A torn intro filled at a click**: the score check says when an opening's riff keeps stopping dead, and fills those stops with the key chord.
- **The Narrator**: a voice's moods (calm, moved, firm), and a whole chapter in one window on a free 3090.
- **An equalizer in the player and the compare window**: 30 bands from 25 Hz to 20 kHz, presets with why and where from, linked faders, 0 dB that stays 0 dB, bypassed by default; played by the browser's own player, never through Web Audio. **Opus 192** beside Opus 128 for a slow line, and the compare window fetches two versions at a time.
- **Behind their switches** (Engine → Defaults, off until you turn them on): the DAW's re-sing, plugins on a lane's chain, note lanes, a spectral box; take cards in WAV and FLAC.

Everything that changed: [CHANGELOG.md](CHANGELOG.md).

### To Do › After 2.0.0

2.0.0 is the Studio we make our own songs in every day. These are the larger pieces on their way, planned or put off until their time:

- **Right-to-left languages beyond Hebrew** (Arabic, Urdu): the page runs right to left since 2.0.7.
- **The Videographer** (2.2.0): several takes a shot with the best kept, and a shot's last frame carried into the next.
- **The DAW, further**: a stretch of a take sung again inside the DAW, a piano roll that writes what you play on a MIDI keyboard into the score, and the crash tests its projects still need in REAPER, Waveform and Bitwig.
- **The Narrator, further**: a book downloaded as one file with its chapters, a part edited and the whole book sent into the Refiner; Hebrew read with its vowels from the context.
- **Windows and the Mac, out of beta**: the native packages of 2.0.9 grown room by room until every room runs on Windows 11 and on a Mac with Apple Silicon as it does on Linux, with an installer of their own and an update in place (asked for in [#1](https://github.com/igrbible/Ruach_Studio/issues/1)).
- **Native plugins** for REAPER, Waveform and Bitwig, once the Studio has found its people.

Issues and pull requests are welcome: they are read and answered.

## Standing On

- **[YuE2](https://huggingface.co/m-a-p/YuE2-3B)** by m-a-p, the model; **SheetSage2** with **MERT-v2-FullSong** by m-a-p, the score written from a recording.
- **[SheetSage2-Refined](https://github.com/anime-song/SheetSage2-Refined)** by anime-song (CC BY-NC 4.0), the Refined transcriber, its weights in GGUF through the converter and the ported heads of scragnog's **[HOT-Step CPP](https://github.com/scragnog/HOT-Step-CPP)** (MIT).
- **[yue2.cpp](https://github.com/ServeurpersoCom/yue2.cpp)** by ServeurpersoCom, the C++ engine on ggml; this Studio carries it with its own patches (upstream alone will not run the Studio).
- **[timoncool's yue2.cpp](https://github.com/timoncool/yue2.cpp)** (MIT): the planned score's chords (after Yeufonic) and the opening a plan goes on from (after Mothersuperior's hum-to-song), ported into our engine.
- **[YuE2 Kit](https://github.com/IronWolve/yue2-kit)** by SeattleSysop (IronWolve), the base of the page and the scripts (Apache License 2.0).
- **[Basic Pitch](https://github.com/spotify/basic-pitch)** by Spotify's Audio Intelligence Lab (Apache-2.0), in the **[Basic Pitch plugin](https://github.com/null-angel/ruach-basic-pitch-plugin)** Steven Altsman ([manchuwook](https://github.com/manchuwook)) wrote for the Studio and gave to it (MIT, `extras/plugins/basic-pitch/`).
- **[AI-Toolkit](https://github.com/ostris/ai-toolkit)** by Ostris (MIT): the trainer's YuE2 code was ported from it, and the Videographer's MiniMax H3 runtime (`lab/h3rt`) is taken from it.
- **Mothersuperior**: the realaudio tokenizer head (CC BY-NC 4.0) and the VAE merge YuE2-Vae-merge-0.666 (Blend, excluded from 2.0.7 on).
- **Qwen2.5-Omni** (the listener), **Whisper** (the lyrics check), **BS-Roformer** and **htdemucs_ft** (stems), **UniverSR**, **Apollo-vocal** and **FlashSR** (upscale), the **Salamander Grand Piano** and **FluidR3 GM** (the piano roll's instruments), **GTSinger** (CC BY-NC-SA 4.0, training data of the First Wave's voices).
- **Qwen-Image 2512** by Qwen and its **Lightning** by lightx2v (the artwork's painter) and **Qwen3-4B** (its prompts); **[YuE2 Studio](https://github.com/vrgamegirl19/Yue2_Studio)** (Apache-2.0): the score checker the page and the lab use.
- **MiniMax H3** with its Qwen3-VL text encoder, the Videographer's moving shots, and **SeedVR2** by ByteDance Seed, the upscale of its shots and of the Artist's pictures.
- **[Fish Audio Drama 3](https://huggingface.co/fishaudio/drama-3)** (Built with Fish Audio), the Narrator's voice, on **[audio.cpp](https://github.com/0xShug0/audio.cpp)** by ShugoAI.
- **[ukrainian-word-stress](https://github.com/lang-uk/ukrainian-word-stress)** by **[lang-uk](https://lang.org.ua)** (MIT; its dictionary generated by Oleksiy Syvokon), from the stresses of **[«Словники України»](https://lcorp.ulif.org.ua/dictua/)** (Dictionaries of Ukraine) of the Ukrainian Lingua-Information Fund of the National Academy of Sciences of Ukraine (ULIF): the Narrator's Ukrainian stresses.
- **«Грамматический словарь русского языка»** by **Andrey A. Zaliznyak** (6th edition, 2010; the rights: **Anna A. Zaliznyak**), published as data by **[gramdict](https://github.com/gramdict/zalizniak-2010)** (CC BY-NC 4.0; the proofs prepared by Elena A. Grishina): the Narrator's Russian stresses, every form unfolded from its indices (from 2.0.8).
- **GrammarDB**, the Grammar Database of the Belarusian Language of the **[Belarusian NLP community](https://github.com/Belarus/GrammarDB)** (CC BY-SA 4.0), built from the major dictionaries of Belarusian: the Narrator's Belarusian stresses (from 2.0.8).
- **David CLM** of the Culmus project (Maxim Iorsh) and **GFS Didot** of the Greek Font Society: the Hebrew and Greek letters.
- **[Awesome YUE2](https://github.com/igrbible/Awesome-YUE2)**: our curated list of everything the YuE2 community has made (CC0), kept by us.

Every project is linked from the Studio's own Engine → About.

## Licence

- **What we wrote** (the patches over the engine and the page, the lab, the trainer, the extras, the tools, the guides): the **GNU Affero General Public License, version 3 or any later version** (AGPL-3.0-or-later), in `LICENSE`. Free to use, study, change and pass on, and every copy passed on, changed or not, and every service run on a changed copy, goes with its source under the same licence: nobody can close it and sell it as their own. From 2.0.5 it comes with the **additional terms of the licence's section 7** (`LICENSE-ADDITIONAL-TERMS.md`): a copy or a fork keeps the line «Based on Ruach Studio by Viktor Zhuromskyy» in sight in its interface and its README, says that it is changed, and does not take the Studio's name or logo for its own.
- **The logo and the name «Ruach Studio», and the audio and pictures we publish with it** (the probe workspaces, the LoRA samples, their artworks): CC BY-NC-ND 4.0, in `LICENSE-ASSETS.md`.
- **yue2.cpp, ggml and the other MIT projects** inside keep their MIT notices; MIT code may stand inside an AGPL work. So does the **Basic Pitch plugin** by Steven Altsman, given to the Studio under the MIT licence, its `LICENSE` in `extras/plugins/basic-pitch/`.
- **YuE2 Kit** by SeattleSysop (IronWolve), the base of the page and the scripts: its original contributions (the scripts, the documentation, the Studio page's customisations, the engine's modifications) are under the **Apache License 2.0** since 22.10.2026 (its commit 5df6eaa). Its licence text is in `LICENSES/yue2-kit-Apache-2.0.txt` and its notice is kept word for word in `NOTICE`, as its section 4 asks; Apache 2.0 code may stand inside an AGPL-3.0 work.
- **The Hebrew and Greek fonts** that come with the Studio keep their own licences, in `LICENSE-ASSETS.md`: David CLM of the Culmus project under the GNU General Public License version 2 with the font exception, GFS Didot of the Greek Font Society under the SIL Open Font License 1.1.
- **The models and the datasets** keep their own licences, and several are non-commercial: the realaudio head (CC BY-NC 4.0), GTSinger (CC BY-NC-SA 4.0), and YuE2, whose licence file reads: *"The YuE2-3B, YuE2-Vae and YuE2-Vae-legacy checkpoint weights are licensed under Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)"*, and *"This weight license does not replace separately applicable licenses for code, text tokenization files, evaluation assets or other bundled material."* That file speaks of the weights; what you may do with the songs you make is in [Commercial use](#commercial-use) below.

## Commercial use

**Your songs, if you make them as an individual: yes.** A musician, a content creator or a personal user acting in an individual capacity may use our weights free of charge to make songs, and may publish, distribute, sell and license those songs: on streaming services and other commercial platforms, or to clients, and earn from them. You need no licence from us and owe us no fee or royalty. This is the permission m-a-p gives individual creators for YuE2 in their [MODEL_LICENSE](https://github.com/multimodal-art-projection/YuE/blob/main/MODEL_LICENSE) (section «Individual creator permission and academic use», 2026-09-16; the LICENSE in their Hugging Face repositories does not carry it, the one on GitHub does), and we keep it for the models we publish: YuE2-RS-FTW-4.6B, the RS fine-tunes and the VAE-RS decoders, each under its licence as it stands. Every LoRA adapter is left out of this permission, and so are the merges built from adapters: the examples for the 3B in [Ruach_Studio_LoRAs](https://huggingface.co/goldhub/Ruach_Studio_LoRAs) (the duduk, the shofar, a style, a vocal and six voices, each voice trained on one audiobook reader), the same adapters in `loras/` of Ruach_Studio_Models_v2, and the IRA and IRAE merges of [YuE2-3B-Ruach_Studio-IRA-Merge](https://huggingface.co/goldhub/YuE2-3B-Ruach_Studio-IRA-Merge). We give no permission for selling songs made with them.

**A company or an organisation** needs a licence for commercial use: from m-a-p for YuE2 ([their contact](https://github.com/multimodal-art-projection/YuE#contact)), and from us for our weights: write to us in [GitHub Discussions](https://github.com/igrbible/Ruach_Studio/discussions) or in the Community tab of the model's repository on Hugging Face.

**The weights stay under their licence.** The permission is about the songs, not the files: CC BY-NC-SA 4.0 still binds YuE2-RS-FTW-4.6B and the RS fine-tunes, CC BY-NC 4.0 the VAE-RS decoders and our LoRAs. No selling or commercial redistribution of the weights; credit when you share them, and share-alike where the licence has it.

**Other authors' models in the Studio keep their own terms**, and neither our permission nor m-a-p's reaches them. Several are non-commercial on their own: the Kit's library of LoRAs (Instrumental and Real audio by Mothersuperior, sv-billie, DreamPop v2, J-pop: CC BY-NC 4.0), SheetSage2, which writes a score from a recording (CC BY-NC 4.0), Apollo-vocal in the Voice upscale's bundle (CC BY-NC-SA 4.0), Qwen-Image 2.1 in the Artist (not for commercial use), and the Narrator's voice, Fish Audio Drama 3, under its own licence. Before you sell a song made with one of them in its chain, read that model's terms: the [Dependencies](https://github.com/igrbible/Ruach_Studio#dependencies) table names each licence.

**Responsible use.** As in m-a-p's terms, the permission holds only for responsible use: nothing illegal, harmful or deceptive, no fraud, harassment or deceptive impersonation. You answer for your inputs and your songs, and for any rights and consent they need. We grant only what is ours to grant: nothing in anyone else's material, and nothing for other authors' models you use beside ours, whose LoRAs, upscalers and the like keep their own terms.

**Credit** for the songs is welcome and never required: the model's name, «Ruach Studio», or the #YuE2 tag.

This is not legal advice. For a release that matters a lot, ask a lawyer where you live.

## Talk to us

Questions, ideas and the songs you made are welcome in Ruach Studio's [GitHub Discussions](https://github.com/igrbible/Ruach_Studio/discussions).

| where | what for |
|---|---|
| [Q&A](https://github.com/igrbible/Ruach_Studio/discussions/categories/q-a) | questions about the models and the Studio, commercial use among them |
| [Ideas](https://github.com/igrbible/Ruach_Studio/discussions/categories/ideas) | what the models and the Studio should do next |
| [Show and tell](https://github.com/igrbible/Ruach_Studio/discussions/categories/show-and-tell) | the songs you made |
| [Announcements](https://github.com/igrbible/Ruach_Studio/discussions/categories/announcements) | releases and news |
| [The Studio in your language (#38)](https://github.com/igrbible/Ruach_Studio/discussions/38) | help us check the translations |
| [Ruach Studio on Hugging Face](https://huggingface.co/goldhub) | each model's Community tab: its card and its files |

## A Little Story

Viktor Zhuromskyy, the author of Ruach Studio, does not publish it for the hype. He made it for himself. After more than half a year of struggling with Suno on paid plans, and of searching for a model worth working with (ACE-Step, MiniMax and others), he set out to build an audio studio of his own, on his own machine. He settled on YuE2: of all the open models, it is the best value and the most refined.

He did not knock the Studio together just to have something that runs. He built it his own way, because his work is his own: his translations, his interlinear texts and much more. He fit into it as much as he could, polished the interface as far as he could, and made working with it not poking and clicking among crutches and potholes, but as productive as it can be.

*That is the whole story. Now the Studio is yours as well.*

<details><summary>Русский</summary>

#### Маленькая история

Виктор Журомский, автор Ruach Studio, публикует её не ради хайпа. Он делал её для себя. После более чем полугода мучений с Suno на платных тарифах и поисков достойной модели (ACE-Step, MiniMax и другие) он взялся построить собственную аудиостудию, на своей машине. Выбор пал на YuE2: из всех открытых моделей она самая рентабельная и самая изысканная.

Студию он делал не тяп-ляп, лишь бы как-то шло, а в своём стиле, потому что и труд у него свой: собственные переводы, подстрочники и многое другое. Он постарался вместить в неё максимум, отполировать интерфейс до блеска и сделать творчество в Студии не тыканьем и кликаньем среди костылей и ям, а по-настоящему продуктивным.

*Вот и вся история. Теперь эта Студия и ваша.*

</details>
<details><summary>Українська</summary>

#### Маленька історія

Віктор Журомський, автор Ruach Studio, публікує її не заради хайпу. Він творив її для себе. Після понад пів року мук із Suno на платних тарифах і пошуків гідної моделі (ACE-Step, MiniMax та інші) він узявся збудувати власну аудіостудію, на своїй машині. Вибір упав на YuE2: з усіх відкритих моделей вона найвигідніша й найвишуканіша.

Студію він творив не абияк, аби лиш працювало, а у своєму стилі, бо й праця в нього своя: власні переклади, підрядники та багато іншого. Він намагався вмістити в неї максимум, відшліфувати інтерфейс до блиску, щоб творчість у Студії була не тицянням і клацанням серед милиць і ям, а справді продуктивною.

*Ось і вся історія. Тепер ця Студія і ваша.*

</details>
<details><summary>Беларуская</summary>

#### Маленькая гісторыя

Віктар Журомскі, аўтар Ruach Studio, публікуе яе не дзеля хайпу. Ён ствараў яе для сябе. Пасля больш як паўгода пакут з Suno на платных тарыфах і пошукаў годнай мадэлі (ACE-Step, MiniMax і іншыя) ён узяўся пабудаваць уласную аўдыястудыю, на сваёй машыне. Выбар упаў на YuE2: з усіх адкрытых мадэляў яна самая выгадная і самая вытанчаная.

Студыю ён ствараў не абы-як, абы працавала, а ў сваім стылі, бо і праца ў яго свая: уласныя пераклады, падрадкоўнікі і шмат іншага. Ён стараўся змясціць у яе максімум, адшліфаваць інтэрфейс да бляску, каб творчасць у Студыі была не тыцканнем і клікамі сярод мыліц і ям, а сапраўды прадуктыўнай.

*Вось і ўся гісторыя. Цяпер гэтая Студыя і ваша.*

</details>
<details><summary>Ελληνικά</summary>

#### Μια μικρή ιστορία

Ο Viktor Zhuromskyy, ο δημιουργός του Ruach Studio, δεν το δημοσιεύει για εντυπωσιασμό. Το έφτιαξε για τον εαυτό του. Ύστερα από περισσότερους από έξι μήνες ταλαιπωρίας με το Suno σε πληρωμένα πακέτα, και αναζήτησης ενός μοντέλου που να αξίζει (ACE-Step, MiniMax και άλλα), αποφάσισε να φτιάξει ένα δικό του στούντιο ήχου, στο δικό του μηχάνημα. Κατέληξε στο YuE2: από όλα τα ανοιχτά μοντέλα είναι το πιο συμφέρον και το πιο εκλεπτυσμένο.

Δεν έστησε το Στούντιο πρόχειρα, απλώς για να δουλεύει. Το έφτιαξε με το δικό του ύφος, γιατί και η δουλειά του είναι δική του: οι μεταφράσεις του, τα διάστιχα κείμενά του και πολλά άλλα. Προσπάθησε να χωρέσει σε αυτό όσο περισσότερα γινόταν, να γυαλίσει το περιβάλλον εργασίας ως την τελευταία λεπτομέρεια και να κάνει τη δουλειά μαζί του όχι άσκοπα κλικ ανάμεσα σε δεκανίκια και λακκούβες, αλλά κάτι πραγματικά παραγωγικό.

*Αυτή είναι όλη η ιστορία. Τώρα το Στούντιο είναι και δικό σας.*

</details>
<details><summary>Español</summary>

#### Una pequeña historia

Viktor Zhuromskyy, el autor de Ruach Studio, no lo publica para llamar la atención. Lo hizo para sí mismo. Tras más de medio año de sufrir con Suno en planes de pago y de buscar un modelo que mereciera la pena (ACE-Step, MiniMax y otros), se propuso construir su propio estudio de audio, en su propia máquina. Se quedó con YuE2: de todos los modelos abiertos, es el más rentable y el más refinado.

No montó el Estudio de cualquier manera, solo para que funcionara. Lo hizo a su estilo, porque su trabajo también es suyo: sus traducciones, sus textos interlineales y mucho más. Procuró meter en él todo lo posible, pulir la interfaz hasta el último detalle y hacer que trabajar con el Estudio no sea dar clics a ciegas entre muletas y baches, sino algo de verdad productivo.

*Esa es toda la historia. Ahora el Estudio también es tuyo.*

</details>
<details><summary>Italiano</summary>

#### Una piccola storia

Viktor Zhuromskyy, l'autore di Ruach Studio, non lo pubblica per fare clamore. Lo ha costruito per sé. Dopo più di sei mesi di tormenti con Suno sui piani a pagamento, e di ricerche di un modello all'altezza (ACE-Step, MiniMax e altri), ha deciso di crearsi uno studio audio tutto suo, sulla sua macchina. La scelta è caduta su YuE2: fra tutti i modelli aperti è il più conveniente e il più raffinato.

Non ha messo insieme lo Studio alla buona, giusto perché funzionasse. Lo ha fatto a modo suo, perché anche il suo lavoro è suo: le sue traduzioni, i suoi testi interlineari e molto altro. Ha cercato di farci stare il massimo, di rifinire l'interfaccia fino all'ultimo dettaglio e di rendere il lavoro con lo Studio non un cliccare a vuoto tra stampelle e buche, ma qualcosa di davvero produttivo.

*Questa è tutta la storia. Ora lo Studio è anche tuo.*

</details>
<details><summary>Français</summary>

#### Une petite histoire

Viktor Zhuromskyy, l'auteur de Ruach Studio, ne le publie pas pour faire parler de lui. Il l'a fait pour lui-même. Après plus de six mois à se débattre avec Suno sur des formules payantes, et à chercher un modèle qui en vaille la peine (ACE-Step, MiniMax et d'autres), il s'est mis à construire son propre studio audio, sur sa propre machine. Son choix s'est arrêté sur YuE2 : de tous les modèles ouverts, c'est le plus rentable et le plus raffiné.

Il n'a pas bricolé le Studio à la va-vite, juste pour avoir quelque chose qui tourne. Il l'a fait à sa manière, parce que son travail est le sien : ses traductions, ses textes interlinéaires et bien plus encore. Il y a fait entrer tout ce qu'il a pu, a poli l'interface aussi loin qu'il a pu, et a fait du travail avec le Studio non pas un tâtonnement de clics entre béquilles et nids-de-poule, mais quelque chose de vraiment productif.

*Voilà toute l'histoire. Maintenant, le Studio est aussi à toi.*

</details>
<details><summary>Português</summary>

#### Uma pequena história

Viktor Zhuromskyy, o autor do Ruach Studio, não o publica pelo hype. Ele o fez para si mesmo. Depois de mais de meio ano sofrendo com o Suno em planos pagos, e procurando um modelo que valesse a pena (ACE-Step, MiniMax e outros), ele decidiu construir o seu próprio estúdio de áudio, na sua própria máquina. A escolha caiu no YuE2: de todos os modelos abertos, é o de melhor custo-benefício e o mais refinado.

Ele não montou o Estúdio de qualquer jeito, só para ter algo que rodasse. Fez do seu jeito, porque o trabalho dele é dele: as suas traduções, os seus textos interlineares e muito mais. Colocou nele o máximo que pôde, poliu a interface até onde pôde e fez do trabalho com o Estúdio não um cutucar e clicar entre muletas e buracos, mas algo de fato produtivo.

*Essa é a história toda. Agora o Estúdio também é seu.*

</details>
<details><summary>Deutsch</summary>

#### Eine kleine Geschichte

Viktor Zhuromskyy, der Autor von Ruach Studio, veröffentlicht es nicht für den Hype. Er hat es für sich selbst gemacht. Nach mehr als einem halben Jahr Mühe mit Suno in bezahlten Tarifen und der Suche nach einem Modell, mit dem sich arbeiten lässt (ACE-Step, MiniMax und andere), machte er sich daran, ein eigenes Audiostudio zu bauen, auf seiner eigenen Maschine. Die Wahl fiel auf YuE2: von allen offenen Modellen das lohnendste und das ausgefeilteste.

Er hat das Studio nicht zusammengeschustert, nur damit irgendetwas läuft. Er hat es auf seine Art gebaut, denn seine Arbeit ist seine eigene: seine Übersetzungen, seine Interlinearübersetzungen und vieles mehr. Er hat so viel hineingepackt, wie er konnte, die Oberfläche poliert, so weit er konnte, und die Arbeit damit nicht zu einem Stochern und Klicken zwischen Krücken und Schlaglöchern gemacht, sondern zu etwas wirklich Produktivem.

*Das ist die ganze Geschichte. Jetzt ist das Studio auch deins.*

</details>
<details><summary>日本語</summary>

#### ちょっとした話

Ruach Studio の作者 Viktor Zhuromskyy は、話題づくりのためにこれを公開しているのではありません。自分のために作ったのです。有料プランで Suno と半年以上格闘し、取り組むに値するモデルを探し回った末に（ACE-Step、MiniMax ほか）、彼は自分のマシンの上に自分だけのオーディオスタジオを作ろうと決めました。選んだのは YuE2 でした。オープンなモデルの中で、最も割に合い、最も洗練されているからです。

彼は、とりあえず動けばいいという作り方はしませんでした。自分の流儀で作りました。彼の仕事は彼自身のものだからです：自身の翻訳、行間対訳のテキスト、そのほか多くのもの。詰め込めるだけ詰め込み、磨けるだけインターフェースを磨き、スタジオでの作業を、松葉杖と穴ぼこの間を手探りでクリックすることではなく、本当に生産的なものにしました。

*話はこれで全部です。これからは、このスタジオはあなたのものでもあります。*

</details>
<details><summary>中文</summary>

#### 一个小故事

Ruach Studio 的作者 Viktor Zhuromskyy 发布它并不是为了炒作。他是为自己做的。在付费套餐上和 Suno 折腾了半年多，又四处寻找值得投入的模型（ACE-Step、MiniMax 等）之后，他决定在自己的机器上搭建一个属于自己的音频工作室。他选定了 YuE2：在所有开放模型中，它最划算，也最精致。

他没有随便拼凑一个能跑就行的工作室，而是按自己的方式来做，因为他的工作也是他自己的：他的译本、他的逐行对照文本，还有许多别的。他尽可能多地装进其中，把界面打磨到力所能及的极致，让用这个工作室工作不再是在拐杖和坑洼之间胡乱点击，而是真正高效的事。

*故事就是这样。现在，这个工作室也是你的了。*

</details>

---

<p align="left"><b>P.S.</b><br><br>
<b>There are a lot of things that could be done, but there is a limit, and it's precious time.</b><br>
<b>We polished everything of YuE2 to its highest shine, but still the diamond is like chipped rock.</b><br>
<b>As time permits, we will continue. Will polish this astonishing and precious gem of FOSS.</b><br>
<b>But there is no guarantee this treasure of the Open Source idea in future will perfect itself without thee.</b></p>
