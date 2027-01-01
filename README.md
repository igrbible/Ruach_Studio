<p align="right"><b>English</b> · <a href="README.ru.md">Русский</a> · <a href="README.zh.md">简体中文</a></p>

# Ruach Studio · The YuE2 Music Studio

**A free, open-source, local AI music generator (an open alternative to SUNO): write the words and a style, and the Studio composes, sings and renders the whole song on your own graphics card.** No subscription, no credits, and what you make stays on your computer.

<p align="center">
  <a href="https://github.com/igrbible/Ruach_Studio/releases/download/v2.2.4/RuachStudio-2.2.4-windows-x64-beta.zip"><img src="docs/readme/download-windows.svg" alt="Download for Windows 11 (beta, 1.3 GB)" height="52"></a>
  <a href="https://github.com/igrbible/Ruach_Studio/releases/download/v2.2.4/RuachStudio-2.2.4-core-x86_64.AppImage"><img src="docs/readme/download-linux.svg" alt="Download for Linux (AppImage, 1.3 GB)" height="52"></a>
  <a href="https://github.com/igrbible/Ruach_Studio/releases/download/v2.2.4/RuachStudio-2.2.4-macos-arm64-beta.zip"><img src="docs/readme/download-mac.svg" alt="Download for a Mac with Apple Silicon (experiment, 181 MB)" height="52"></a>
</p>

- **Windows 11**, a beta, 1.3 GB: unpack the zip and start `RuachStudio.exe`; it is not signed, so Windows asks ([how](#windows-and-macos-native-beta)).
- **Linux**, 1.3 GB: an AppImage, one file to start ([how](#linux-appimage)). Every room, the Trainer too: [INSTALL.md](INSTALL.md).
- **Mac with Apple Silicon**, an experiment, 181 MB: nobody has told us of a whole song yet, and one report of noise in place of a song [is open](https://github.com/igrbible/Ruach_Studio/issues/41) ([how](#windows-and-macos-native-beta)).

**The smallest card that sings** is an NVIDIA with 6 GB: short songs. With 8 GB, songs of the usual length; with 24 GB, every room. We counted the small ones on a bigger card: if yours is one of them, [tell us](https://github.com/igrbible/Ruach_Studio/discussions). AMD and Intel are a beta ([more](#requirements)). The first start asks: **Sing now**, 6 GB of models, or **Everything**, 13 GB (16 GB for a 24 GB card); Windows brings a few GB of Python packages too.

**▶ Hear a song it sang**: [Wind Inside the Stone](https://ruachstudio.art/dozen/02-1.mp3), a power ballad, 3:06. [All twelve](https://ruachstudio.art/#dozen) · [forty songs beside SUNO and Musicful](https://ruachstudio.art/#ring).

**🎬 The film: our model, told and heard in a quarter of an hour.** What YuE2-RS-FTW-4.6B v2 is, the home server it learned on, the same song by SUNO, Musicful, ACE Music, MiniMax and ACE-Step, one song whole, then through a tube compressor, the measurements, and what the model cannot do. In [English](https://youtu.be/rnWueGdv5bg) and [Russian](https://youtu.be/BnugTA22ooo), each with subtitles in thirteen languages; more are on their way.

<p align="center">
  <a href="https://youtu.be/rnWueGdv5bg"><img src="docs/readme/film-ftw46-en.jpg" alt="The film in English" width="32%"></a>
  <a href="https://youtu.be/BnugTA22ooo"><img src="docs/readme/film-ftw46-ru.jpg" alt="The film in Russian" width="32%"></a>
</p>

**📻 Our own radio is on the air: [radio.ruachstudio.art](https://radio.ruachstudio.art/).** Two channels, our songs and the probes of FTW 4.6B with and without words, all made with the Studio and sent out from our home by its own room, the Broadcaster ([how](docs/RADIO.md)). Under every song stand its model, decoder and sampler.

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-create-night.png"><img src="docs/guide/studio-create.png" alt="Ruach Studio: the song and its lyrics, the canvas with the take you are listening to, and every take" width="100%"></picture>
</p>

**All-in-One Ruach Studio · The Ultimate YuE2 Studio · Full-fledged Music Production Suite · Your own on-premises multi-GPU workhorse**, powered by our own model, [YuE2-RS-FTW-4.6B](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2). Every file of the release and its checksums: [the latest release](https://github.com/igrbible/Ruach_Studio/releases/latest).

<p align="center"><img src="src/brand/ruach-banner.png" alt="Ruach Studio · OSEM: Open Source, Engaged &amp; Musical" width="860"></p>

<p align="center"><b>OSEM</b> <i>(say it: awesome)</i> · Open Source, Engaged &amp; Musical</p>

<p align="center"><a href="https://ruachstudio.art">Website</a> · <a href="https://github.com/igrbible/Ruach_Studio">GitHub</a> · <a href="https://huggingface.co/goldhub/Ruach_Studio_Models_v2">Models on Hugging Face</a> · <a href="https://github.com/igrbible/Awesome-YUE2">Awesome YUE2</a> · <a href="docs/GUIDE.md">The guide</a> · <a href="DONATE.md">Support the Studio</a></p>

> Ruach Studio is open music generation that runs on your own hardware: the model, the score, the adapters and every take stay yours, and nothing is rented by the token. Open models are now good enough to stand on their own, and what was missing is the Studio around them: that is what we build, in the open. Music should be free to make and to share: whoever has no voice, no instrument and no studio still has the right to lay their thoughts and feelings onto sound.

> **⚠ Not on free cloud GPUs.** Ruach Studio does not run on Google Colab, Kaggle or any free notebook GPU, so don't spend an evening on it there: it is a whole studio, not a notebook. It builds its C++/CUDA engine on the machine it lives on, keeps a server and a lab of Python services running beside it, and takes 30.4 to 33.7 GB of disk for the install (131.2 to 249.0 GB with every room). A free session's card, memory, wiped disk and hours-long limit cannot hold that. It wants a computer of your own (Windows 11, Linux, a Mac as an experiment), or a server you rent and keep, best with an NVIDIA card: 24 GB for everything, 8 GB or more for songs with the smaller model copies.

> **⚠ The screen.** The Studio's design adapts to the window, but everything has its limit. It is made for a browser window of **1920×1080 at 100 % zoom**; the ideal monitor is **2K (2560×1440), 22″ or larger, 16:9 or wider**.

**Songs from words, on your own machine.** A full studio around **YuE2**, the open song model: write the style and the lyrics, and the Studio composes, sings and renders the song on your own GPU. Your songs, words and settings never leave it: the Writer goes to a cloud chat model only if you point it there, a debug journal goes out only when you send it and say yes, and the page itself loads nothing from the internet (see [Dependencies](#dependencies)); the lab asks GitHub whether a new release is out, once a week unless Engine → Updates says otherwise.

If you came looking for a **YuE2 WebUI** or a **YuE studio**: this is one, grown into a whole music workstation. It runs YuE2, the successor of YuE (m-a-p's open song models), through yue2.cpp on your own NVIDIA GPU.

> ### **FEATURESET**
> - **Eight rooms on one page**: the Musician makes the song, the Writer writes it, the Refiner finishes it, the Artist paints it, the Videographer films it, the Narrator reads your text aloud, the Librarian keeps every take, and the Trainer teaches the model your own songs.
> - **Whole songs**, up to eight minutes: with YuE2-RS-FTW-4.6B v2 a four-minute song, its score first, takes about three and a half minutes on one RTX 3090 and about nine on an Intel Arc Pro B50 (beta); see [Measured](#measured).
> - **The score first, and yours to edit**: YuE2 writes the melody and chords as ABC before a note sounds; change them in the piano roll, transpose them, bring your own score or MIDI, let the model write on from a few bars of yours, or lay a chord bed and let it sing over it. *Chords* (Off · Gentle · Varied · Bold) keeps the harmony from looping one progression through the whole song.
> - **Songs edited as the model writes them**: replace a section with the seam unheard, extend a take, two guidances (the style's pull and the lyrics' hold), two seeds you keep (the music's and the sound's).
> - **Our own models**: **YuE2-RS-FTW-4.6B v2**, the Studio's default from 2.2.0: m-a-p's YuE2-3B grown by us from 28 to 38 layers, trained further on music and chosen by ear ([its repository](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2), [its page](https://ftw.ruachstudio.art), [the Studio on Hugging Face Spaces](https://huggingface.co/spaces/goldhub/YuE2-RS-FTW-4.6B-Studio) to try it in the browser); v1, the default of 2.1, keeps [its own repository](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B). Our fine-tunes of the 3B stand beside them, the Tsunami Wave (RS-TW 2.0, taught on 109,250 tracks, about 6,650 hours) and the First Wave, every word they were told published. All of them are measured in [the Ring](#the-ring-yue2-against-suno-v6-and-musicful) against SUNO v6 and Musicful V3. Our own decoders: **YuE2-VAE-RS x3 v2**, which every install brings and which decodes the songs, x3 v1, v3.1 and v3.2 beside it, and for an NVIDIA card **the 256 chain** (U1 lifts the latent, D256 decodes it, 0.85 GB), where you choose it; a take that kept its latents is decoded again by any of them ([the weights](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS), [the study](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-study.html) and [the programmers' guide](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-integration.md)).
> - **Next: Ruach FTW-6.3B**, the same YuE2-3B grown to 54 layers, planned for Saturday, 6 February 2027; no weights yet: [what is proved, what is planned, and the rumours](docs/FTW-6.3B.md).
> - **How to credit our models**: `YuE2-RS-FTW-4.6B v2 by Ruach Studio (Viktor Zhuromskyy & Claude), based on YuE2-3B by m-a-p · CC BY-NC-SA 4.0`. They are our own work and no official m-a-p release; in a video, an app or a node pack please copy this line with a link to [the model](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2).
> - **An independent project**: we are not affiliated with [m-a-p](https://huggingface.co/m-a-p) and not endorsed by it. Our fine-tunes and grown models are based on the weights m-a-p published openly, and that is all that connects us.
> - **Every peak whole**: no clipper at the output, the long tails and the quiet kept.
> - **The Refiner**: thirty-some nodes on a canvas like ComfyUI's: stems (BS-Roformer, htdemucs), debuzz, a remaster to a loudness target, upscales (UniverSR, Apollo-vocal), sound to MIDI (MuScriptor, Basic Pitch), a MIDI orchestra on the take's own score (SFZ, and Pianoteq if you own it), nature laid under the song, a lyrics check by Whisper; and a DAW with lanes, EQ, gate, compressor, sends, automation and an audio editor's cuts and fades.
> - **Your own instruments**: the Bank Builder turns recordings of one instrument (a duduk, a shofar) into a tuned, looped SFZ bank for the DAW.
> - **The Artist and the Videographer**: the cover, the 16:9 and the 9:16 from your words (Qwen-Image 2512 with Lightning, SeedVR2 to upscale); a music video planned, its key frames painted around one hero, moving shots (MiniMax H3), cut on the beat, with a look of its own (3D LUTs, grain, vignette).
> - **The Narrator**: your text read aloud by Fish Audio's Drama 3 on audio.cpp, in twelve languages, in the engine's own voice, one of twenty-five stock voices, a voice built from a description or a voice of your own from a short clip (cloned only with its owner's consent), as narration or as a dialog with a voice for each speaker, with emotion tags and a stress dictionary of your own; the stresses of Ukrainian (lang-uk's dictionary), Russian (A. A. Zaliznyak's) and Belarusian (GrammarDB) come with it, figures are said in words in the case the sentence asks, and a big dictionary of your own plugs in for any other language; Whisper reads every piece back and marks a word lost or added; the quant is chosen by your card's free memory, and it reads on an Intel Arc or the processor too. Built with Fish Audio.
> - **LoRA training on your own songs**, in the Studio, unquantized (bf16), on several cards, with telemetry that tells you which epochs to hear first. Adapters stack on measured roads, under a measured ceiling, each with its own wave through the song.
> - **A librarian for every take**: workspaces, sixteen reactions, notes, locks and a trash that gives back; a family tree for every take; blind sets for honest listening; up to twenty-four versions in one compare window, synced by their own sound; Content Credentials (C2PA) signed into every download.
> - **A guard against garbage**: a broken score is caught in seconds and the run stopped, before a minute of GPU is wasted on it; a failure is said as a failure, never left to look done.
> - **Into your DAW** (beta): a REAPER project or a DAWproject with the stems, the score as MIDI, the tempo, the sections and your markers as regions, and the lyrics on the timeline.
> - **Scripts and agents**: an API (OpenAPI 3.1) and an MCP server for Claude Code, Claude Desktop or any MCP client ([docs/MCP.md](docs/MCP.md)), on your machine and your network.
> - **Your language**: the page whole in English, Russian, Ukrainian, Belarusian, Greek, Spanish, Italian, French, Portuguese, German, Japanese, Chinese and Hebrew (right to left), at a click in the bar, the logo's words with it.
> - **Several GPUs, several jobs**: synthesis on one card, training or narration on the others; the Studio installs as an app, over https, and plays on a phone.
>
> ### **WHY RUACH STUDIO BEATS SUNO, AND WHERE IT DOES NOT (YET)**
>
> Ruach Studio 2.2 with our YuE2-RS-FTW-4.6B v2 against SUNO, room by room.
>
> | | Ruach Studio 2.2 · YuE2-RS-FTW-4.6B v2 | SUNO |
> |---|---|---|
> | **the model** | YuE2-RS-FTW-4.6B v2, ours, open weights you download and keep; m-a-p's YuE2-3B, our fine-tunes and your own LoRAs beside it, chosen song by song | theirs, chosen from their list, never on your disk |
> | **in the Ring** | Whisper's error on the lyrics 21.8 % on the mix and 26.7 % on the separated voice; sand in the quiet -15.6 dB; the decoder's 25 Hz buzz 0.9 dB (twenty cards, two seeds a card, [the Ring](#the-ring-yue2-against-suno-v6-and-musicful)) | 23.1 % and 27.4 %; -15.7 dB; 0.1 dB (as their service delivers them, mastered) |
> | where it runs | your GPU, or several; your songs never leave it | their cloud |
> | what it costs | the electricity | a subscription and credits |
> | **Musician** · the score | written first, shown, editable, yours (ABC, MIDI); bring your own score or MIDI, or lay a chord bed and let it sing over it | hidden |
> | **Musician** · the lyrics | a meter beside each line: its beats against its section's ruler, syllables by each language's own rules; the section tags offered as you type «[» | a text box |
> | **Musician** · a take, again and changed | exactly again from two seeds you keep; a section replaced with the seam unheard, extended, cropped, removed, arranged, its speed changed on the score's bar lines | extend, replace a section, crop: in the cloud |
> | **Writer** | songs as documents with versions and text profiles; a chat model drafts and revises with you, Qwopus3.5-9B on your own card, a cloud model only if you point it there | lyrics written for you on request |
> | **Refiner** | thirty-some nodes on a canvas: stems (BS-Roformer, htdemucs), debuzz, a remaster to a loudness target, upscales (UniverSR, Apollo-vocal), sound to MIDI, a MIDI orchestra on the take's own score, a lyrics check by Whisper, the frame hum read in the bass; Before and after measures what each step changed | stems, in the cloud |
> | **DAW** (beta) | in the Refiner: lanes, a version per lane, EQ, gate, compressor, sends, buses, automation, cuts with fades; out to REAPER or a DAWproject with the score, the sections and the lyrics (beta) | their own DAW in the browser, on the top plan |
> | **Narrator** | your text read aloud in twelve languages, as narration or a dialog: twenty-five stock voices, a voice from a description, or your own from a short clip with its owner's consent; Whisper hears every piece back | none |
> | **Artist** (beta) | the cover, the 16:9 and the 9:16 from your words (Qwen-Image 2512), on your card | a cover made with each song |
> | **Videographer** (beta) | a music video: shots cut at the sung lines, key frames by the Artist, moving shots by MiniMax H3, a timeline and a look of its own | a short video to share |
> | **LoRA Trainer** | an adapter taught on your own songs, unquantized, on several cards, its telemetry naming the epochs to hear first | no training |
> | **Librarian** | every take kept: workspaces, reactions, notes, locks, a family tree, blind sets, up to twenty-four versions compared by ear and by measure; Content Credentials (C2PA) signed into every download | your songs in their cloud |
> | seeing the sound | the take's whole spectrogram over the player, in time with its wave: the sections, the brightness and loudness, the spectrum and note under the pointer | a waveform |
> | scripts and agents | an API (OpenAPI 3.1) and an MCP server, on your machine and your network | no public API; a corporate one, sold to resellers such as Musicful |
> | the code | open, every change documented | closed |
> | **polish out of the box** | **less**: a mix can buzz (Debuzz helps), lyrics can drift (the lyrics check finds where), some instruments YuE2 plays thinly or not at all (a LoRA teaches them) | **more** |
> | **what you need** | **an NVIDIA GPU (24 GB for everything at full precision), Linux (Windows 11 as a beta, a Mac with Apple Silicon as an experiment), 30.4 to 33.7 GB of disk for the install, 131.2 to 249.0 GB with every room ([what it downloads](#what-it-downloads))** | a browser |
> | **the licence of the songs** | m-a-p's YuE2 weights are CC BY-NC 4.0 and ours (YuE2-RS-FTW-4.6B, the RS fine-tunes) CC BY-NC-SA 4.0, both with the individual creator permission (M-A-P, 16.09.2026, which we keep for our own models): a musician, a creator or a personal user acting on their own may publish, sell and license the songs, free of charge; a company needs the authors' licence ([MODEL_LICENSE](https://github.com/multimodal-art-projection/YuE/blob/main/MODEL_LICENSE), [commercial use](#commercial-use)) | SUNO's terms per plan |
>
> Every week a video says some model *KILLS* SUNO. This is not a model: it is a workstation around one, open to the bone.

Around the model there is a whole studio of eight rooms: the **Musician** makes the song, the **Writer** writes it with a chat model, the **Refiner** finishes it, the **Artist** paints its pictures, the **Videographer** makes its music video, the **Narrator** reads a text aloud, the **Librarian** keeps every take, and the **LoRA Trainer** teaches YuE2 your own songs with its own trainer.

**The full guide, room by room, is inside the Studio** (F1, or **Guide** in the bar's ☰) and here: [docs/GUIDE.md](docs/GUIDE.md). The Artist in depth: [docs/ARTIST.md](docs/ARTIST.md), in the twelve languages of the Studio beside it. A radio of your own: [docs/RADIO.md](docs/RADIO.md). Agents through MCP (Claude Code, Claude Desktop): [docs/MCP.md](docs/MCP.md).

## What It Downloads

Measured file by file against the pinned lists of the Studio's Hugging Face repositories (12.11.2026; the decoders 26.12.2026), the program and its Pythons on a fresh install's disk (01.11.2026; 1 GB = 10⁹ bytes). A model takes on the disk exactly what it downloads. The first start asks: *Sing now* brings what a song needs, *Everything* the whole of YuE2, so that every room of the Musician works at once; what follows counts *Everything*: the program, its Pythons, our model YuE2-RS-FTW-4.6B (Q8_0, the Studio's default from 2.1.0) and m-a-p's own backbone at the card's quant, the two decoders, and the transcriber for covers with its Refined mode (2.0.7 to 2.0.10 brought only what a song needs). Everything else comes only when you ask for it: the Musician's other parts from **Engine → Models and LoRAs**, each with its size, and every other room from **Engine → Models and LoRAs → By room** (it measures the free disk first and fetches nothing that would not fit with 2 GB to spare) or from `launcher/extras.sh` in a terminal. The card decides the sizes, as the install does.

| | what it is | 24 GB card | 12–16 GB card | 8 GB card |
|---|---|---:|---:|---:|
| the program | the Studio's code (0.2 GB downloaded) and its engine, built here | 0.9 GB | 0.9 GB | 0.9 GB |
| its two Pythons | `.venv` and `.venv-art`, PyTorch for CUDA 12.8 in each (8.7 GB downloaded) | 16.5 GB | 16.5 GB | 16.5 GB |
| our model | YuE2-RS-FTW-4.6B v2, the Studio's default backbone from 2.2.0 (v1 from 2.1.0): m-a-p's YuE2-3B grown from 28 to 38 layers and trained further, from its own repo | 4.9 GB (Q8_0) | 4.9 GB (Q8_0) | 4.9 GB (Q8_0) |
| m-a-p's backbone | YuE2-3B as m-a-p made it, beside ours, at the card's quant | 7.2 GB (BF16) | 3.8 GB (Q8_0) | 3.8 GB (Q8_0) |
| the decoders | m-a-p's Standard, which also encodes a recording, and ours, YuE2-VAE-RS x3 v2 (float32) | 1.3 GB | 1.3 GB | 1.3 GB |
| the transcriber | SheetSage2 with MERT-v2-FullSong (float32), for covers, a backing's score, the Library's sheet and the Trainer's set, and its Refined mode, anime-song's SheetSage2-Refined (F16) | 2.9 GB | 2.9 GB | 2.9 GB |
| **the install** | | **33.7 GB** | **30.4 GB** | **30.4 GB** |
| + the Musician's parts | our other decoders (YuE2-VAE-RS x3 v1, v3.1 and v3.2, 0.8 GB each; the 256 chain for an NVIDIA card, 0.85 GB), Whisper, the stems' models, UniverSR and Apollo-vocal, the LoRAs | 10.3 GB | 10.3 GB | 10.3 GB |
| + Writer | Qwopus3.5-9B through llama.cpp, built here (0.75 GB) | 7.4 GB | 7.4 GB | 6.2 GB (compact) |
| + Refiner | MuScriptor large (sound to MIDI), FlashSR (the Voice upscale's; else it comes on its first use) | 6.1 GB | 6.1 GB | 6.1 GB |
| + Narrator | Fish Audio Drama 3, the stresses for Ukrainian, Russian and Belarusian, audio.cpp built here (1.0 GB) | 42.1 GB (Q8_0) | 26.0 GB (Q4_K) | 26.0 GB (Q4_K, partly from RAM) |
| + Artist | the covers' helpers, Qwen-Image 2512 with Lightning | 42.9 GB (Q6) | 39.3 GB (Q4) | 39.3 GB (Q4, from RAM) |
| + Videographer | MiniMax H3 int8, SeedVR2 7B sharp | 86.3 GB | needs 24 GB | needs 24 GB |
| + LoRA Trainer | its base with MERT-v2-FullSong, the style listener | 20.2 GB | 16.3 GB | 12.9 GB |
| **every room** | | **249.0 GB** | **135.9 GB** | **131.2 GB** |

A card under 7 GB takes Q6_K (the install's models 10.9 GB, the 4.6B at Q6_K) or, under 4.5 GB, m-a-p's own backbone alone at Q5_K_M (6.9 GB), there being no 4.6B below Q6_K: short songs only.

**Only when you ask for it by name:** the 4.6B at BF16 (9.2 GB) or Q6_K (3.8 GB) beside the install's Q8_0 (Engine → Models and LoRAs → YuE2-RS-FTW-4.6B); m-a-p's backbone at another quant beside these (BF16 7.2, Q8_0 3.8, Q6_K 2.9, Q5_K_M 2.6 GB); every other sound engine: the IRA, five IRAE, the seven RS-FW merges (RS-FW 2.4 ×0.75 among them, the default before 2.0.6) and both RS-TW 2.0 (×0.75 the default from 2.0.6 until 2.1.0, and ×0.9) (By room → Sound engines: 107.5 GB at BF16, 57.1 at Q8_0, 44.1 at Q6_K; each also on its own in Engine → Models and LoRAs, 7.2, 3.8 or 2.9 GB); the Artist's ten shared adapters (7.5 GB), each fp8 fine-tune of Qwen-Image 2512 (20.4 GB), Qwen-Image 2.1 under Qwen's research licence (33.1 GB); MiniMax H3's every int8 tier (201 GB) or its BF16 (478 GB), SeedVR2 3B (7.3 GB) or all three (40.2 GB); the style listener in bf16 (22 GB); MuScriptor small or medium (0.2 or 0.6 GB); the 💎 workspaces from the Librarian (5.6 GB, all seven).

**Not counted:** the NVIDIA driver and the CUDA toolkit 12.8 (the system's), Pianoteq, Organteq and Airteq (Modartt's, yours to buy or to try, if you want them), and your takes. pip keeps no copy of the wheels it fetched (since 2.0.5; before, `~/.cache/pip` kept 8.7 GB more).

## The Rooms

<table>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-create-night.png"><img src="docs/guide/studio-create.png" alt="Musician"></picture><br><sub><b>Musician</b>: style, lyrics, planning mode, VAE, LoRAs on a road from green to red, each with its wave; the take with its score, seeds and everything to make it again</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-reader-night.png"><img src="docs/guide/studio-reader.png" alt="Narrator"></picture><br><sub><b>Narrator</b>: a text read aloud on your own GPU, a chapter, a book, a radio play or a podcast, in one steady voice or as a dialog, in twelve languages; Fish Audio Drama 3 reads, Whisper hears every piece and has a misread one read again (built with Fish Audio)</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-writer-night.png"><img src="docs/guide/studio-writer.png" alt="Writer"></picture><br><sub><b>Writer</b>: songs as documents with versions, text profiles, and a chat model that drafts and revises with you</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-post-night.png"><img src="docs/guide/studio-post.png" alt="Refiner"></picture><br><sub><b>Refiner</b>: spectrum, artifacts, debuzz, a lyrics check by Whisper, stems, remaster, upscale; a chain runs them in one go</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-artist-night.png"><img src="docs/guide/studio-artist.png" alt="Artist"></picture><br><sub><b>Artist</b>: pictures for your songs from a prompt of your own, square, wide and tall from one seed; the run develops on the stage, a square picture becomes the take's cover (beta)</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-video-night.png"><img src="docs/guide/studio-video.png" alt="Videographer"></picture><br><sub><b>Videographer</b> (beta): a music video for the take, its song cut into shots at the sung lines, the scenes written with the Writer, the key frames painted by the Artist, the moving shots by MiniMax H3; a timeline to edit, a look, an animatic and the clip</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-collection-night.png"><img src="docs/guide/studio-collection.png" alt="Librarian"></picture><br><sub><b>Librarian</b>: every take in workspaces, searched, liked, noted, locked, exported; the heading counts what the open collection holds</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-train-night.png"><img src="docs/guide/studio-train.png" alt="LoRA Trainer"></picture><br><sub><b>LoRA Trainer</b>: LoRA adapters from your own songs: the set, the run, both halves' curves explained, the epochs worth hearing first</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-post-canvas-night.png"><img src="docs/guide/studio-post-canvas.png" alt="The Refiner as a canvas"></picture><br><sub><b>The Refiner as a canvas</b>: every step a node, wired the way the sound goes, as in ComfyUI; a pipeline's way drawn across it, run up to any node, bypass, clones, profiles</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-daw-night.png"><img src="docs/guide/studio-daw.png" alt="DAW"></picture><br><sub><b>DAW</b> (beta, in the Refiner): the take's stems on lanes over a console: a version per lane, level, pan, sends, buses and VCAs, automation, cuts with fades, a master chain; <b>Mix</b> renders what you hear</sub></td>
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
- **Its own LoRA trainer.** The Studio trains adapters itself, on unquantized bf16 weights, making its own latent cache. Against Ostris' AI-Toolkit on the same set, the music half's loss agrees epoch by epoch within 0.015. The run's telemetry explains both curves and lights the epochs worth hearing first. **Your own voice is taught here too**: make the set from recordings in which you sing alone, or from their vocal stems, and the adapter sings your songs in that voice. On Linux it needs an NVIDIA card: 16 GB for YuE2 3B, 24 GB for the default YuE2-RS-FTW-4.6B ([the Guide](docs/GUIDE.md) has the numbers).

  <img src="docs/guide/train-epochs.png" alt="The epochs worth hearing first" width="100%">
- **Lyrics that keep time.** Beside each line its beats, against the ruler of its section: verse and bridge one group, the pre-chorus and the chorus their own; a pause or an interlude inside a section opens no new group. A syllable is counted by each language's own rules (English, Russian, Ukrainian, Belarusian, Greek, Spanish, Italian; Hebrew by its vowel points; Chinese, Japanese and Korean by their signs), and the consonants that take a beat of their own count too. Type «[» at a line's start and the section tags are offered, as a code editor offers its words; stress marks astray are found; Ctrl+F finds in the box alone.

  <img src="docs/guide/lyrics-meter.png" alt="The lyrics editor: each line's beats against its section's ruler" width="100%">
- **Several cards, several jobs.** On a machine with more than one GPU each card gets its work: synthesis on one, training on others, the listener, Whisper and stems where there is room. With one card, synthesis waits while a run trains, and the page says so.
- **The instruments YuE2 really plays.** 200 instruments probed and judged by ear, with their A/B probes, in a cheat-sheet beside the style prompt. The probes' pictures are painted by an image model: some show an instrument not quite as it really is.
- **A guide that comes to you.** The first time the Studio opens in a browser, the guide opens by itself a minute later.

## Measured

| | |
|---|---|
| a 4:00 song, YuE2-RS-FTW-4.6B v2, Full plan (score first), Heun at 64 steps (the default), RTX 3090 | about 205 s (0.86 s for a second of song, the median of 36 songs of 3 to 8 minutes, December 2026); the 256 chain, when it decodes the take, about 11 s more (171 songs) |
| the same with Multistep · AB2 at 64 steps | about 150 s (0.64 s for a second of song, 471 songs) |
| the same with Multistep · AB2 at 64 steps, Intel Arc Pro B50 | about 9 minutes (2.2 s for a second of song, 155 songs) |
| a 6:12 song, YuE2-3B, Direct mode, RTX 3090 | 135 s (October 2026) |
| a 7:25 song, YuE2-3B, Full plan, RTX 3090 | 212 s (October 2026) |
| LoRA training on YuE2-RS-FTW-4.6B, bf16, rank 16 · 32, songs of up to 7:00 | 14.9 GB of the card at the peak (2.2.2; 21.3 GB before) |
| LoRA training on YuE2-3B, bf16, rank 16, 148 songs | 2.1 s a step, 12 GB (October 2026) |
| LoRA training on YuE2-3B, bf16, rank 32, 42 full songs | 6.7 s a step, 18 GB (October 2026) |
| a broken score caught | 15 s into the run |

## The Ring: YuE2 against SUNO v6 and Musicful

Twenty cards, each a style line and lyrics, sent unchanged to every side: SUNO v6 and Musicful V3 as their services deliver them, ours raw from the engine with every peak whole. Ten sides: the stock YuE2-3B, our fine-tune RS-FW at three of its saves and RS-TW 2.0 at two strengths, sung in November, two seeds a card and neither chosen over the other; and our own model, **YuE2-RS-FTW-4.6B**: v1 on its final weights (30.11–01.12.2026, two takes a card) and v2 (13.12.2026, two seeds a card, decoded by the 256 chain, the Studio's decoder on an NVIDIA card at that time). **[Listen to them side by side](https://ruachstudio.art/#ring)** on the visiting card, every file levelled to one loudness, a name switched on the same second. Since 28.12.2026 the visiting card has forty cards: the twenty new ones were sung by SUNO v6.1 Pro, and they have a table of their own there; this one is the first twenty.

FW and TW are the code names of our two fine-tunes of YuE2 3B: the First Wave and the Tsunami Wave. The Tsunami Wave was trained on 109,250 tracks, about 6,650 hours: 66.7 % of the hours instrumental, 31.6 % sung, 1.8 % spoken. The voices are in English (7.0 % of the hours), Russian (5.8 %), Hebrew (1.7 %), Greek and Ukrainian (0.6 % each), French and Spanish (0.5 % each), Portuguese (0.3 %), Italian (0.2 %) and fourteen more languages under 0.1 % each; in 15.9 % of the hours a voice is heard whose language was not identified. RS-TW 2.0 is its epoch 2.0 merged over RS-FW 2.4 at two strengths, ×0.75, the Studio's default from 2.0.6 to 2.1, and ×0.9, more tectonic, with no promise of stability. YuE2-RS-FTW-4.6B is m-a-p's YuE2-3B grown from 28 to 38 layers and trained further: [its page](https://ftw.ruachstudio.art) tells how.

The 4.6B's takes were sung for its own Ring and heard before they were kept: on a few cards a seed was sung again after a poor take, so its two columns are a little kinder than the November ones, where nothing was chosen.

<table>
<thead>
<tr><th rowspan="2">measured raw, the means</th><th rowspan="2">SUNO v6</th><th rowspan="2">Musicful V3</th><th rowspan="2">YuE2-3B</th><th colspan="5">Ruach Studio (RS-…) Finetunes of YuE2 3B</th><th colspan="2">YuE2-RS-FTW-4.6B</th></tr>
<tr><th>FW 0.7</th><th>FW 1.5</th><th>FW 2.4</th><th>TW 2.0 ×0.75</th><th>TW 2.0 ×0.9</th><th>v1</th><th>v2</th></tr>
</thead>
<tbody>
<tr><td>Whisper's error on the lyrics, heard on the mix, % (lower is better)</td><td>23.1</td><td><b>19.5</b></td><td>19.6</td><td>19.5</td><td>27.8</td><td>21.8</td><td>22.2</td><td>26.2</td><td>22.7</td><td>21.8</td></tr>
<tr><td>Whisper's error on the lyrics, heard on the separated voice, % (lower is better)</td><td>27.4</td><td><b>19.6</b></td><td>21.6</td><td>24.7</td><td>30.6</td><td>28.5</td><td>27.5</td><td>33.7</td><td>32.0</td><td>26.7</td></tr>
<tr><td>sand in the quiet, 6–16 kHz, dB (lower is better)</td><td>-15.7</td><td>-14.8</td><td>-17.6</td><td><b>-18.1</b></td><td>-17.3</td><td>-17.3</td><td>-17.9</td><td>-17.5</td><td>-15.1</td><td>-15.6</td></tr>
<tr><td>stray standing tones (lower is better)</td><td>2.20</td><td>1.90</td><td>4.33</td><td>2.00</td><td>2.27</td><td>2.23</td><td>2.15</td><td>1.60</td><td>0.90</td><td><b>0.82</b></td></tr>
<tr><td>the decoder's 25 Hz buzz in the highs, dB over the music's own lines; plain music reads −2 to +2 (lower is better)</td><td>0.1</td><td><b>0.0</b></td><td>2.1</td><td>1.6</td><td>1.6</td><td>1.6</td><td>1.4</td><td>1.8</td><td>1.3</td><td>0.9</td></tr>
<tr><td>sub 20–60 Hz share, dB</td><td><b>-8.6</b></td><td>-10.2</td><td>-10.0</td><td>-9.6</td><td>-9.9</td><td>-10.4</td><td>-10.0</td><td>-9.8</td><td>-10.0</td><td>-15.0</td></tr>
<tr><td>loudness as delivered, LUFS</td><td>-15.5</td><td>-14.2</td><td>-14.5</td><td>-14.7</td><td>-14.7</td><td>-14.4</td><td>-14.6</td><td>-14.8</td><td><b>-13.9</b></td><td>-13.5</td></tr>
<tr><td>true peak as delivered, dBTP</td><td><b>-3.4</b></td><td>-0.5</td><td>-0.2</td><td>-0.2</td><td>-0.1</td><td>-0.2</td><td>-0.3</td><td>-0.1</td><td>-0.2</td><td>-0.2</td></tr>
<tr><td>takes measured</td><td>20</td><td>20</td><td>40</td><td>40</td><td>40</td><td>40</td><td>40</td><td>40</td><td>40</td><td>39</td></tr>
</tbody>
</table>

In bold, each row's best of the ten: the lowest where lower is better; for loudness the closest to −14 LUFS, for the true peak the closest to −1.0 dBTP from below, for the sub 20–60 Hz share the highest (denser lows).

All 359 takes were measured again in December with one yardstick for every side: the meters of the 2.2.0 lab and Whisper on the same card, so the eight November columns read a little differently than in the November table.

Every side is heard by Whisper large-v3 on an RTX 3090, the mix and the voice alike: the first Whisper row on the mix, the second on the separated voice, where BS-Roformer splits all of a take's voices from the music, the lead, the backing voices and the choir together, never the lead alone. Without the music Whisper sometimes loses whole lines and writes words nobody sang into the pauses, on every side, so the two rows are best read together.

Theirs come mastered, ours raw at the decoder's own level with every peak whole: loudness is left to the master, which is the Refiner's to do. Other seeds and other prompts sound different on every side; the Ring shows the quality and the spread, not a final ranking. The November table and how it was measured are on the [model card](https://huggingface.co/goldhub/YuE2-RS-Finetunes).

### What the Spectrum Says

Measured in November on the eight first sides: 300 takes, 40 for each of our six, 20 of SUNO v6 and 40 of Musicful V3. Every take was first brought to −14 LUFS, so loudness wins nothing, and every curve is its take's own level, band by band, against that take's whole power: only the shape is compared. Ours are the engine's raw output and theirs come mastered, so some of the gaps below are the master's. The four graphs are on [the visiting card](https://ruachstudio.art/#spectrum).

- **One curve, until the last octave.** From 100 Hz to 10 kHz the mean curves of all eight sides stay within 5.2 dB of one another; above 16 kHz they part. Musicful V3 holds nothing past 16 kHz in 38 of its 40 takes, SUNO v6 keeps the most up there (−31.0 dB in 16–20 kHz), and ours sit at −39.3 to −42.3 dB.
- **The air: theirs brighter by 2.3 to 4.6 dB.** In the air band, 8–16 kHz, SUNO v6 and Musicful V3 sit at −19.4 and −19.6 dB of their takes' power, our six sides at −21.8 to −24.0 dB. A master usually lifts the air, and ours have had none: in the Studio that is the Refiner's to do.
- **Peaks and range: ours breathe wider.** Crest factor, the peak over the average: SUNO v6 14.4 dB, Musicful V3 15.7 dB, ours 16.2 to 16.6 dB; loudness range: theirs 5.9 and 6.0 LU, ours 6.4 to 7.0 LU. Measured in December on the raw takes, the 4.6B's crest and range: v1 15.9 dB and 5.9 LU, v2 16.2 dB and 6.3 LU; and v2 sits lighter in the lows than every other side, sub 20–60 Hz -15.0 dB and bass 60–150 Hz -7.6 dB of its takes' power, against -8.6 to -10.4 and -4.3 to -6.0 dB on the other nine. RS-TW 2.0 ×0.9 is the widest of our fine-tunes, 16.6 dB and 7.0 LU, as wide as the stock YuE2-3B; ×0.75 is the tighter, 16.2 dB and 6.6 LU.
- **Four strengths, one psalm.** The blind set: twelve cards sung at four strengths of RS-TW 2.0 over RS-FW 2.4, the same seed at every strength. On Psalm 22 in Greek the step from ×0.75/0.75 to ×0.8/0.8 took 36 dB out of the sub-bass, 20–60 Hz; across the twelve cards ×0.75/0.75 comes closest to the ring's own median curve on 6 cards of 12, a mean distance of 4.1 dB against 4.8 to 5.2 dB. That is why ×0.75 is the Studio's default in 2.0.6, and ×0.9 the one that promises no stability.

Measured with our own code on the CPU: 1/3-octave bands from a Welch spectrum, loudness and its range by ITU-R BS.1770-4 and EBU Tech 3342.

<a id="into-your-daw-experimental"></a>

## Into Your DAW (Beta)

**Beta: it works and was checked, but it still needs crash tests on other machines and projects. If you opened a project of ours, tell us how it went in the [Discussions](https://github.com/igrbible/Ruach_Studio/discussions).** Two ways out of the Studio, and only two: the mixed track as it is (WAV, FLAC, MP3), or the whole take into your own DAW, where the rest happens. Export to DAW is in a take's menu and in the Refiner. No audio and no project comes back in; what REAPER can give the Studio is what a song is made from: its words, and a melody from its MIDI items.

**Stems back and the DAW's mix** (2.2.0, experimental; Engine → Defaults → *DAW: next features*, beside Expert sampling, off until you turn it on): a stem worked on in your DAW, of its lane's length and sample rate, comes back as a new version of that lane (the lane's menu in the Studio's DAW, *Bring a stem back…*, or REAPER's action *Send stem to the Studio*, in [`extras/reaper/`](extras/reaper/README.md)); with the take open in the Studio's DAW, the projects carry the DAW's mix as it plays: each lane's version, level, pan, mute, solo and automation (rendered by REAPER 7.81, it matches the Studio's own mix to −109 dBFS and below; checked against the format's schema and the reader of Bitwig 6.1.4's own DAWproject library); the Studio's EQ, compressor, sends and buses are named in the project's notes.

| DAW | what the Studio gives it | download | trial | licence |
|---|---|---|---|---|
| **REAPER** (Cockos) | a project: the mix and every stem, the score as MIDI, tempo and meter, the sections as regions, the lyrics on the timeline; and three actions inside REAPER ([`extras/reaper/`](extras/reaper/README.md)): a song made from the time selection and its MIDI, a take brought in | [reaper.fm/download.php](https://www.reaper.fm/download.php): Linux x86_64, i686, aarch64, armv7l (`.tar.xz`) | 60 days, every function, no registration | $60 (yourself, a business under $20,000 a year, education, non-profit) or $225 commercial; upgrades free through 8.99 ([purchase](https://www.reaper.fm/purchase.php)) |
| **Bitwig Studio** | a DAWproject: the mix and every stem, the score as note tracks, the sections as markers, the style and the lyrics in its notes | [bitwig.com/download](https://www.bitwig.com/download/): Ubuntu `.deb` or Flatpak | 30 days without limits, after signing up | Essentials $99, Producer $199, Studio $399 ([buy](https://www.bitwig.com/buy/)) |

Checked so far: REAPER 7.81 opens the project and runs the actions (under Xvfb, by the Studio's own harness); the DAWproject passes the format's schema (`Project.xsd`) and is read by the DAWproject library of Bitwig 6.1.4, but we have not opened it in Bitwig itself. Studio One and Cubase read DAWproject too, on Windows and macOS; nobody has told us yet how they took ours. Waveform is not offered for now: Waveform 14 opened our project empty. Prices and versions from the makers' pages on 3 October 2026; they change.

## Requirements

Made and tested on Viktor's setup:

- **Forge**, the Studio's machine: `Description: Ubuntu 24.04.4 LTS`, kernel 7.0, NVIDIA driver 595.71, CUDA 12.8; three RTX 3090 (24 GB each) and an Intel Arc Pro B50 (16 GB); Xeon E5-2697A v4 (64 threads), 251 GB RAM; Python 3.12.3, gcc 13.3, cmake 3.28, ffmpeg 6.1.
- **The laptop** the Studio is used from, over a VPN (the browser, REAPER, Waveform 14, Bitwig): `Description: Ubuntu 24.04.5 LTS`, a Quadro RTX 5000.

What it needs:

- Linux, or Windows 11 as a beta, and an NVIDIA GPU with CUDA. 24 GB runs everything (synthesis in BF16, training in bf16); smaller cards use smaller model copies (Q8_0 3.8 GB, Q6_K, Q5_K_M). LoRA training takes 16 GB for YuE2 3B at rank 16 and 24 GB for the 4.6B.
- An Intel Arc card runs the engine as a beta (our own Studio sings on an Arc Pro B50 every day, but nobody else has told us about theirs; oneAPI, `./build.sh --sycl`), chosen as the Studio's card in Engine → GPUs: songs in every mode, adapters, Extend; training, the Artist and the Refiner's GPU steps stay on NVIDIA ([INSTALL.md › Intel Arc (beta)](INSTALL.md#intel-arc-beta)).
- **AMD (beta, Vulkan)**: an AMD Radeon card, or any other Vulkan GPU, runs the engine through ggml's Vulkan backend, with no ROCm: `./build.sh --vulkan` on Linux, `engine\vulkan` in the Windows zip since 2.1.0. It is a beta, and it sings on an AMD card: [SoniC](https://github.com/PrEzi3) ran 2.1.0 and 2.1.1 on a Radeon RX 7900 XTX under Windows and had a song of 5:26 in 5:43 and one of 4:29 in about 4:10, both with YuE2-3B ([#19](https://github.com/igrbible/Ruach_Studio/issues/19)). In 2.2.2 the sound decoder stays on the card, and there it takes 7 s for a song of 4:29 where it took 105 s. 2.2.3's «AMD: new paths», an experimental switch that is off until you turn it on, made a song of about 4:08 with YuE2-RS-FTW-4.6B at BF16 take 296 s in place of 545 there; on other AMD cards nobody has tried it yet. engival measured our x3 decoder on the same model of card with an engine of their own, not this one: 5.0 s for a song of 155 s ([STATUS_X3.md](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_X3.md)). Auto takes it only where no NVIDIA card answers and a Vulkan GPU does, and Engine → Hardware → GPUs → Compute engine chooses it by hand ([INSTALL.md › AMD (beta, Vulkan)](INSTALL.md#amd-beta-vulkan), [INSTALL_WINDOWS.md › AMD (beta, Vulkan)](INSTALL_WINDOWS.md#amd-beta-vulkan); reports to [#19](https://github.com/igrbible/Ruach_Studio/issues/19)). The Studio's monitors read such a card without NVIDIA's tools: on Linux from amdgpu's own files (load, memory, temperature, power, who holds it), on Windows from its GPU counters (load and memory; Windows gives no temperature or power), and a number nobody could read is a dash with its reason, never 0 %.
- About 30.4 GB of disk for the install on a card of 16 GB or less and 33.7 GB on a 24 GB card, measured file by file: the program 0.9 GB, its two Pythons 16.5 GB, the models 13.0 or 16.3 GB, YuE2-RS-FTW-4.6B v2, m-a-p's YuE2-3B, two decoders and the transcriber; every other room only when you take it, 131 to 249 GB with all of them: [What It Downloads](#what-it-downloads) says each part. More for your takes.
- The CUDA toolkit 12.8, `git`, `cmake`, `gcc`/`g++`, `python3.12`, `ffmpeg`, `curl`. FLAC needs nothing more: the engine encodes it itself, the Refiner and the exports through ffmpeg.
- Only for the tests: `flac` and `metaflac` (`sudo apt install flac`) for the FLAC test, which checks the engine's encoder against the reference; Node.js 22+ and Chrome or Chromium for the page tests.

**The Studio answers on port 7777**: http://127.0.0.1:7777 on its machine, http://ITS-ADDRESS:7777 from your network. Over https or on its own machine, Chrome and Edge install it as an app from the address bar: a web app (PWA) with its own window and icon, the same Studio, nothing of it kept offline. [INSTALL.md](INSTALL.md) installs it step by step (on Windows 11 and on a Mac with Apple Silicon their own packages: [Windows and macOS](#windows-and-macos-native-beta)); [INSTALL_by_LLM_Agent.md](INSTALL_by_LLM_Agent.md) is the same for an AI agent.

**Pinokio (Linux only, unsupported)**: a minimal menu that installs and starts the Studio as [INSTALL.md › In one script](INSTALL.md#in-one-script) does; on Windows and macOS, the Studio's own packages.

**Moving from a Pinokio install**: Pinokio is not supported since 2.1.0-rc3. Its folder keeps your models (`models/`), your LoRAs and settings (`user/`) and your songs (`outputs/`); [INSTALL.md › Moving from a Pinokio install](INSTALL.md#moving-from-a-pinokio-install) installs the Studio over them.

## Linux: AppImage

One file and nothing to build: the Studio with its engine, its Python, ffmpeg and its own C library inside, for Linux on x86-64. Since 2.0.7 it runs whatever glibc the system has: it carries its own (measured on Debian 10 and CentOS 7, offline, as well as on Ubuntu 22.04 and 24.04, Debian 12 and Fedora 41). Since 2.0.9 it takes no library from the system but the NVIDIA driver, so a system whose libraries are built for a newer glibc (Arch, CachyOS, Fedora's newest) no longer stops it ([#10](https://github.com/igrbible/Ruach_Studio/issues/10)).

Download `RuachStudio-2.2.4-core-x86_64.AppImage` (1.3 GB) and its `.sha256` from the [v2.2.4 release](https://github.com/igrbible/Ruach_Studio/releases/tag/v2.2.4), then:

```bash
sha256sum -c RuachStudio-2.2.4-core-x86_64.AppImage.sha256
chmod +x RuachStudio-2.2.4-core-x86_64.AppImage
./RuachStudio-2.2.4-core-x86_64.AppImage
```

**A window of its own comes up first**, offline too: it says what the Studio is doing, what is missing and whether there is a network, opens the page when the Studio answers (*Open the Studio*), and stops the Studio when you close it. Without a desktop, or with `RUACH_NO_WINDOW=1`, the AppImage speaks in the terminal as before.

**The first start** names each model it needs with its size, the total and the free disk, and downloads nothing until you say so: two buttons in the window (they wake only when there is a network), the same two in a terminal. *Sing now* is 6.2 GB, 5.1 GB on a card under 7 GB and 4.0 GB under 4.5 GB: the default backbone and the two decoders, every song from words; what it leaves out says so in its room, with a button that fetches it. *Everything* brings the Studio's default backbone, YuE2-RS-FTW-4.6B, at Q8_0 (Q6_K on a card under 7 GB), m-a-p's decoder (0.53 GB, which also encodes covers and uploads) and ours, YuE2-VAE-RS x3 v2 (0.8 GB), and, since 2.1.0-rc2, the rest of YuE2: m-a-p's own backbone at the card's quant and the transcriber for covers with its Refined mode (2.9 GB). That is 16.3 GB on a 24 GB card, 13.0 GB on a card of 7 GB or more, 10.9 GB below (Q6_K), and 6.9 GB on the processor or a card under 4.5 GB (m-a-p's YuE2-3B Q5_K_M alone). Everything else comes from **Engine → Models** when you want it: Whisper for the lyrics check, our other decoders, upscale, the LoRAs. The stems and the 256 chain need the full Python with PyTorch (`lab/install-venv.sh`), which the AppImage does not carry: there RS x3 decodes the songs. The page opens at http://127.0.0.1:7777; the Studio keeps its things in `~/.local/share/ruach-studio` (`RUACH_HOME=/another/disk` puts them elsewhere).

**The GPU** is NVIDIA's, with the driver 570 or newer: the RTX 20xx, 30xx, 40xx and 50xx, the GTX 16xx, Quadro RTX and the RTX A and Ada cards, the A100 and the other Ampere cards, the H100 and H200, the B200 and B300. Pascal and Volta run as an experiment (the GTX 10xx, Quadro P, Tesla P4 and P40, Titan V, V100). On any other card, or with none, the Studio computes on the processor, slowly; `CUDA_VISIBLE_DEVICES= ./RuachStudio-2.2.4-core-x86_64.AppImage` makes it do so on any card.

**An update** is the next AppImage started in place of this one: your models, songs and settings stay where they are, and its first start asks only for what changed among the models you have. `--fetch-models --only whisper,transcriber` (or `--help` after `--fetch-models`) fetches the packs from a terminal.

<a id="windows-and-macos-native-beta"></a>

## Windows (Beta) and macOS (Experimental), Native

Since 2.0.9 the Studio comes as one zip for **Windows 11** (x64) and one for a **Mac with Apple Silicon** (macOS 13.3 and later): both from the [v2.2.4 release](https://github.com/igrbible/Ruach_Studio/releases/tag/v2.2.4): no WSL2, no Docker, nothing to build. Neither is signed. **Windows is a beta.** People sing on it on NVIDIA cards, the Musician, the Librarian and the Refiner are used there, and before each release we run it for hours in a Windows 11 virtual machine; for 2.2.4 it had an RTX 3090 of ours, until then no graphics card at all; the Trainer runs on Linux alone ([room by room](INSTALL_WINDOWS.md#room-by-room)). **The Mac package is an experiment**: GitHub's builder makes it, opens it on a Mac, sees the engine and the Studio's services start and sings a few seconds on its processor, but we have no Mac here, nobody has told us of a whole song from it yet, and one report of noise in place of sound is open ([#41](https://github.com/igrbible/Ruach_Studio/issues/41)). On both, a word on how it went helps more than anything. A newer zip unpacked over the old folder updates it in place: the songs, the settings and the models stay, the new version's packages come at its first start, and a model its install set gained since (2.1.0-rc2: the transcriber) from Engine → Models.

- **Windows 11**: unpack into a short folder (for example `C:\RuachStudio`: Windows' 260-character paths reach into the Studio's Python) and double-click `RuachStudio.exe` (since 2.1.0-rc1: the lab and the engine in the background, their logs in `logs\` for a tester's report; `launcher\RuachStudio-console.cmd` still starts them the old way, each in a console window, and keeps no logs). The first start brings Python 3.12, the lab's packages and the models a song needs into that folder only, then opens the Studio in your browser. The zip carries two engines, CUDA 12.8 for NVIDIA cards from Pascal (compute 6.1) to Blackwell and one for the processor (AVX2), and the start picks by what `nvidia-smi` sees; after 2.1.0-rc3 a third, `engine\vulkan`, is a beta for AMD and other Vulkan GPUs ([INSTALL_WINDOWS.md › AMD (beta, Vulkan)](INSTALL_WINDOWS.md#amd-beta-vulkan)). On a Pascal or Volta card the songs sing on the card while the lab's own work runs on the processor, as PyTorch's CUDA wheels start at compute 7.5. Unblock the zip before you unpack it (right-click it, *Properties*, *Unblock*): *Extract All…* passes Windows' download mark to every file, and then Windows asks «Open File – Security Warning» at every start; should SmartScreen ask, *More info → Run anyway*.
- **A Mac with Apple Silicon**: unpack it and open `RuachStudio.command`; the engine runs on Metal, its quant chosen by the Mac's memory. Gatekeeper stops the first start: right-click → *Open*, or System Settings → Privacy & Security → *Open Anyway*.

## Dependencies

Everything the Studio uses, and what for. The engine comes with the repository; the rest is fetched, pinned and checked by the scripts named.

**The engine** (`build/`, compiled by `build.sh`):

| | what for | licence |
|---|---|---|
| [yue2.cpp](https://github.com/ServeurpersoCom/yue2.cpp), with our changes | the music engine and the Studio's server | yue2.cpp MIT; our changes AGPL-3.0-or-later, two of them given under MIT too ([build/LICENSE-RUACH.md](build/LICENSE-RUACH.md)) |
| [ggml](https://github.com/ggml-org/ggml) | the model on the GPU (CUDA) | MIT |
| [cpp-httplib](https://github.com/yhirose/cpp-httplib) · [yyjson](https://github.com/ibireme/yyjson) · [minimp3](https://github.com/lieff/minimp3) | HTTP · JSON · MP3 decoding | MIT · MIT · CC0 |
| our FLAC encoder (`build/src/flac-enc.h`) | FLAC downloads and the player | AGPL-3.0-or-later |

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
| YuE2-RS-FTW-4.6B v2, Ruach Studio's own model and the Studio's default from 2.2.0 (v1 from 2.1.0; m-a-p's YuE2-3B grown from 28 to 38 layers), at Q8_0 (Q6_K on a smaller card); its BF16 · extra ([goldhub/YuE2-RS-FTW-4.6B_v2](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2)) | the songs | CC BY-NC-SA 4.0 |
| YuE2-RS-TW 2.0 ×0.75, Ruach Studio's own fine-tune and the Studio's default from 2.0.6 until 2.1.0; RS-TW 2.0 ×0.9 and the seven RS-FW merges · extra ([goldhub/YuE2-RS-Finetunes](https://huggingface.co/goldhub/YuE2-RS-Finetunes)) | the songs | CC BY-NC-SA 4.0 |
| the IRA merge and the five IRAE (YuE2-3B with Mothersuperior's Instrumental and Real Audio folded in, the IRAE with monsterovich's Epic Trailer on top) · extra ([goldhub/YuE2-3B-Ruach_Studio-IRA-Merge](https://huggingface.co/goldhub/YuE2-3B-Ruach_Studio-IRA-Merge)) | other sound engines | CC BY-NC 4.0 |
| YuE2-VAE-RS x3 v2, Ruach Studio's own decoder and its default (m-a-p's Standard grown three times and trained on music, float32); x3 v1, v3.1, v3.2, and the 256 chain (U1 and D256, for an NVIDIA card) · extra ([goldhub/YuE2-RS-Finetunes, VAE-RS/](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS)) | the sound decoder | CC BY-NC 4.0 |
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

- **2.3.0: learning the Studio by using it.** The Guided Tour for everyone; more than two takes a shot in the Videographer.

Issues and pull requests are read and answered; the roadmap moves with them.

## What Comes Next

### Done

Every release, from 2.0.0-rc2 in October to 2.2.4 on 1 January 2027, is told whole in [CHANGELOG.md](CHANGELOG.md): what it brought, what it fixed, and the HERESY numbers of each change. One line each, the latest first:

- **2.2.4** (January 2027): new installs on Windows and on a Mac work again; a first start in two buttons and one recommendation for your card; *Instrumental*, one card with three ways; your own stems; the Broadcaster's listeners' page grown up, and a host for it; many small faults mended.
- **2.2.3** (December 2026): The Broadcaster, a radio of your own songs; the Videographer's Reel of the chorus and *Film it for me*; stems at the rate their models learned at; and, as experiments, the Analog Gateway, the Guided Tour with its voice and new paths for AMD cards.
- **2.2.2** (December 2026): Songs brought back from an old Studio's folder, bars of a score changed by your words, a whole song in the Trainer on far less of the card, and, as an experiment, a new arrangement of your song.
- **2.2.1** (December 2026): Auto-EQ's version B of every take, five designed looks of the words on the film, and a full card that fails a song, not the Studio.
- **2.2.0** (December 2026): YuE2-RS-FTW-4.6B v2 the default model, and the 256 chain the decoder on an NVIDIA card.
- **2.1.2** (December 2026): Your own LoRA on YuE2-RS-FTW-4.6B.
- **2.1.1** (December 2026): The score right again on RTX 50 cards.
- **2.1.0** (December 2026): YuE2-RS-FTW-4.6B, our own model, the default.
- **2.1.0-rc3** (November 2026): Windows natively, WSL2 gone.
- **2.1.0-rc2** (November 2026): The whole of YuE2 in the install.
- **2.1.0-rc1** (November 2026): The Section editor.
- **2.0.10** (November 2026): Songs follow your sections.
- **2.0.9** (November 2026): The Studio on Windows 11 and on a Mac with Apple Silicon, natively (beta).
- **2.0.8** (November 2026): The Writer in two worlds and in order.
- **2.0.7** (November 2026): Our own decoders, the Studio's sound.
- **2.0.6** (November 2026): RS-TW 2.0 ×0.75, the Studio's default.
- **2.0.5** (November 2026): Every peak left whole.
- **2.0.4** (October 2026): The DAW as an audio editor.
- **2.0.3** (October 2026): Sound to MIDI.
- **2.0.2** (October 2026): The writer gives its card back.
- **2.0.1** (October 2026): The Studio's own Writer.
- **2.0.0** (October 2026): Ruach Studio's own fine-tune.
- **2.0.0-pre** (October 2026): The Refiner as a canvas.
- **2.0.0-rc8** (October 2026): Every weight from one repo.
- **2.0.0-rc7** (October 2026): Songs edited as the model writes them.
- **2.0.0-rc6** (October 2026): The Artist room, nearly closed.
- **2.0.0-rc5** (October 2026): The Artist room, nearly whole.
- **2.0.0-rc4** (October 2026): The models converted once.
- **2.0.0-rc3** (October 2026): The Writer's models with their prices.
- **2.0.0-rc2** (October 2026): The engine on ggml 0.26.0.

### To Do › After 2.0.0

2.0.0 is the Studio we make our own songs in every day. These are the larger pieces on their way, planned or put off until their time:

- **Right-to-left languages beyond Hebrew** (Arabic, Urdu): the page runs right to left since 2.0.7.
- **The Videographer** (2.3.0): more than two takes a shot with the best kept, and a shot's last frame carried into the next.
- **The DAW, further**: what stands behind *DAW: next features* since 2.2.0 (a stretch of a take sung again inside the DAW, a stem back from your DAW, note lanes played on a MIDI keyboard, plugins on a lane's chain) out of its experiment, and the crash tests its projects still need in REAPER and Bitwig.
- **The Narrator, further**: a book downloaded as one file with its chapters, a part edited and the whole book sent into the Refiner; Hebrew read with its vowels from the context.
- **Windows out of beta, and the Mac out of its experiment**: the native packages grown room by room until every room, the Trainer too, runs on Windows 11 and on a Mac with Apple Silicon as it does on Linux, with an installer of their own and an update in place (asked for in [#1](https://github.com/igrbible/Ruach_Studio/issues/1)).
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
- **yue2.cpp, ggml and the other MIT projects** inside keep their MIT notices; MIT code may stand inside an AGPL work. So does the **Basic Pitch plugin** by Steven Altsman, given to the Studio under the MIT licence, its `LICENSE` in `extras/plugins/basic-pitch/`. What we changed and added in yue2.cpp is under the AGPL as the rest of ours; two of those changes, dual guidance and the cache sized to the song, are also given to everybody under MIT, as patches for yue2.cpp ([build/LICENSE-RUACH.md](build/LICENSE-RUACH.md)).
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

**Support.** The Studio and its models stay free, whether one gives or not; [a gift](https://buy.stripe.com/cNi4gz39t2R77bT6ey67S02) becomes GPU hours and new models, and it is no payment for the weights and no licence to them. [The same in thirteen languages](DONATE.md).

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
