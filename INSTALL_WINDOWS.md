# Ruach Studio on Windows 11

Ruach Studio runs on Windows 11 natively, from one zip: `RuachStudio.exe` beside the Studio's own folders, nothing to build. It is a beta and not signed; how each room stands on Windows is said [below](#room-by-room), and Engine → Models says which of a room's parts are here.

## What it needs

| | |
|---|---|
| Windows | **Windows 11**, x64 |
| GPU | NVIDIA from Pascal to Blackwell, with the current NVIDIA driver for Windows: **24 GB** for everything at full precision, **7 GB or more** for songs with the Q8_0 model, less with Q6_K or Q5_K_M (short songs). Without a card the processor's engine (AVX2) sings, slowly |
| AMD | since 2.1.0, a beta through Vulkan with AMD's ordinary driver: [AMD (beta, Vulkan)](#amd-beta-vulkan) |
| disk | room for the Studio's Python, the models ([README › What It Downloads](README.md#what-it-downloads) says each part) and your songs |

## Install

1. Download `RuachStudio-<version>-windows-x64-beta.zip` from the [releases](https://github.com/igrbible/Ruach_Studio/releases).
2. Unblock the zip before you unpack it: right-click it, *Properties*, tick *Unblock* at the bottom of the *General* tab, *OK*. Windows marks a zip from the internet as downloaded, and *Extract All…* passes that mark to every one of its files, so without this Windows asks «Open File – Security Warning, Unknown Publisher» at every start of the Studio.
3. Unpack the whole zip (right-click it, *Extract All…*) into a short folder, for example `C:\RuachStudio`. Windows' 260-character paths reach into the Studio's Python, so a deep folder can stop the install.
4. Double-click `RuachStudio.exe` in the unpacked folder. Should SmartScreen ask: *More info → Run anyway*.

The first start asks what shall come, with two buttons: **Sing now** (6.2 GB of models on a card of 7 GB or more: every song from words) or **Everything** (12.9 GB, 16.3 GB on a 24 GB card: covers and scores from a recording too). What you leave out says so in its room, with a button that fetches it. It installs into that folder only: a console window brings Python 3.12, the lab's packages and the models a song needs, each step shown, and keeps what it showed in `logs\install.log`. It is patient with a slow line: uv, which brings the packages, waits up to 300 s for each answer and fetches four at a time, and the console says so before uv's «Resolving dependencies», which can then stand still for minutes. The lab's PyTorch is the CUDA 12.8 one only where `nvidia-smi` names an NVIDIA card of compute 7.5 or newer (Turing and later): an older card gets the processor's PyTorch while the engine sings on the card, and a computer whose `nvidia-smi` names no card (a driver left after the card went) gets the processor's packages, as one without NVIDIA's driver. An install that stops (a slow or broken line, the models declined) goes on where it stopped at the next start of `RuachStudio.exe`, or from the icon's **Open Ruach Studio**. Then the lab and the engine run in the background and the Studio opens in its own window (Edge's app window, else your browser) at **http://localhost:7777**. The zip carries two engines, CUDA 12.8 and the processor's, and the start picks by what `nvidia-smi` sees; since 2.1.0 a third, `engine\vulkan`, for AMD ([below](#amd-beta-vulkan)).

## Room by room

What we know, and how we know it (1 January 2027). Before each release we run the package for hours in a Windows 11 virtual machine: every room opened, every address of the lab that can be read asked for, songs sung. Since 2.2.4 that machine has a graphics card of its own, an NVIDIA RTX 3090 (24 GB) with 24 GB of memory beside it, and we have run it without the card too. Times below are from that card, on 31 December with a test package of 2.2.4 and on 1 January with 2.2.4 itself, on a busy computer: take them as an order of size. Other NVIDIA cards, and AMD ones, we know only from people.

| room | on Windows | how we know it |
|---|---|---|
| **Musician** | works | on our RTX 3090 a song of 3:36 took two and a half minutes, with YuE2-RS-FTW-4.6B at Q8_0; without a card 30 seconds of song took 37 to 48 minutes. The lyrics check (Whisper) heard the song of 3:36 on the card in about a minute. People sing on it with an RTX 5070 ([#28](https://github.com/igrbible/Ruach_Studio/issues/28)) |
| **Librarian** | works | a folder of 2.2.3 updated to 2.2.4: its songs, likes, notes, playlist and workspaces, one with a Cyrillic name, were all there after it. For 2.2.3, songs brought back from an old folder and a whole old Studio of 71 songs |
| **Broadcaster** (experimental) | works on the computer it stands on: channels on the air, the listeners' page, the stream; the room opens on that computer alone | for 2.2.4 two minutes on the air in every round, in one piece; for 2.2.3 a channel played for more than two hours. Nobody else has told us of it yet |
| **Refiner** | works | De-Buzz, Remaster and tape in every round. On the RTX 3090: four stems of a song of 3:36 in three and a half minutes, the upscale of 30 seconds of a song in a little over two (it took 15 GB of the card). Stems brought from elsewhere became a take. Six and eight stems and the other separators we have not tried on Windows. SFZ instruments do not play on Windows yet, SF2 ones do |
| **Writer** | beta: its own language model runs through the `llama-server.exe` of the package, or through LM Studio, Ollama, vLLM or OpenRouter | the room opens, and the builder starts the program; a text written by it on Windows we have not tried, and nobody has told us of one yet |
| **Narrator** | beta: Drama 3 reads through the `audiocpp_server.exe` of the package, on an NVIDIA card or the processor (an Intel Arc on Linux only) | the room opens, and the builder starts the program; a reading on Windows we have not tried, and nobody has told us of one yet |
| **Artist** | experimental: Engine → Models makes its Python and fetches its models; it needs an NVIDIA card, and for Qwen-Image 2512 Q4 about 54 GB of memory and pagefile together | it painted on our RTX 3090: a picture of 1280 × 1280 in eight minutes, the first after a start, of which the painting itself took 46 seconds. With 33 and with 46 GB of memory and pagefile it stopped on the way; the room says so beforehand now. The other painters we have not tried on Windows |
| **Videographer** | experimental: Engine → Models makes its Python and fetches its models; the moving shots need an NVIDIA card of 24 GB | the room opens; a clip with moving shots we have not tried on Windows. People have fetched the parts ([#42](https://github.com/igrbible/Ruach_Studio/discussions/42)); nobody has told us of a clip yet. Its **Reel** needs no card: 21 seconds in our machine, tried for 2.2.3 |
| **Trainer** | not on Windows: the room opens and says so | training runs on Linux alone |

If a room did well or badly for you, tell us in the [Discussions](https://github.com/igrbible/Ruach_Studio/discussions): that is how its word here changes.

## Every day

`RuachStudio.exe` keeps an icon in the notification area. Its menu: **Open Ruach Studio**, **Logs** (the `logs\` folder: launcher.log, install.log, lab.log, engine.log, radio.log), **Tester's report…** (the logs and this computer's card, memory and Windows in one .zip on the Desktop; nothing is sent; since 2.2.3 your songs' style, lyrics and score are cut out of the logs, while titles, folders and the programs that use the card stay), **Check for updates**, **Restart the Studio**, **Stop the Studio** and **Quit**. Starting `RuachStudio.exe` again while it runs only opens the page.

The Studio answers this computer only, so the firewall asks nothing. Engine → Security opens it to your home network from the next start; then Windows Firewall asks once.

## AMD (beta, Vulkan)

Since 2.1.0 the zip carries a third engine, `engine\vulkan`: ggml's Vulkan backend, for an AMD Radeon card (and any other Vulkan GPU) with AMD's ordinary Adrenalin driver. No ROCm, no HIP SDK, no ZLUDA. It is a beta: we have no AMD card, and run it on an Intel Arc and on the processor's Vulkan under Linux. **It has sung on one**: [SoniC](https://github.com/PrEzi3) ran 2.1.0 and 2.1.1 on a Radeon RX 7900 XTX (Windows 10, Adrenalin 26.11.2), a song of 5:26 in 5:43 and one of 4:29 in about 4:10 ([#19](https://github.com/igrbible/Ruach_Studio/issues/19)). In 2.2.2 the sound decoder takes 7 s for a song of 4:29 on that card, where it took 105 s. With the experimental switch of 2.2.3 on (below), a song of about 4:08 with YuE2-RS-FTW-4.6B at BF16 took 296 s there in place of 545.

- **Auto**, nothing to do: where `nvidia-smi` lists no card, the start asks `engine\vulkan` which GPUs it sees, and when it names one the Studio sings on it; `logs\engine.log` then starts with a line `engine Auto: … the Vulkan engine, a beta` and a `gpu` line with your card. When it sees none, or the driver fails, the processor's engine runs as before.
- **By hand**: Engine → Hardware → GPUs → **Compute engine** → *Vulkan (AMD and other GPUs, beta)*, then **Restart the Studio** from the icon. *Auto*, *CUDA (NVIDIA)* or *Processor only* there go back.
- One song a pass; with several GPUs the first Vulkan one sings.
- **The monitors** (3114): Engine → GPUs, the log's column, the system bar and Engine → Performance read an AMD or Intel card through Windows' own GPU counters, the ones Task Manager reads (Windows 10 1709 or later, nothing to install): each card's load (its busiest engine, as Task Manager shows it), its dedicated memory in use and the programs that hold it; its name and its size from the registry. Windows gives no temperature or power there, so those are a dash with its reason, never 0, and the first look's load is left out (Windows' first answer says 0 for every engine). The **Tester's report…** carries the lab's look at the cards: what Windows answered, the registry's adapters and each reader's numbers.
- **What helps**: *Resizable BAR* (Smart Access Memory) on in the BIOS, as `logs\engine.log` says of your card in its line `[Load] Vulkan0: …`; and Adrenalin 26.10.1 or newer, whose large matrix kernels are fast (used with the switch below). The first song after an install or a new driver is slower, for the driver compiles the kernels.
- **AMD: new paths (experimental)** (2.2.3): a box beside *Compute engine*, there where the Studio runs its Vulkan engine, off until you turn it on; then **Restart the Studio** from the icon. The engine then goes an AMD card's own ways: the sound stage's attention laid out and run to suit such a card, the large matrix kernels of Adrenalin 26.10.1 and newer, a BF16 model multiplied as FP16 where the card's matrix units do not take BF16. On SoniC's RX 7900 XTX the sound stage ran about twice as fast with a BF16 model and about one and a half times as fast with Q8_0; other AMD cards are untried, and a seed's song can differ slightly with it; if a song sounds wrong, turn it off and tell us. `logs\engine.log` says whether it is on. Off, an AMD card sings as in 2.2.2, but for the mends every card has (no model behind the small window without Resizable BAR, an RX 5000 known for what it is). More in [INSTALL.md › AMD (beta, Vulkan)](INSTALL.md#amd-beta-vulkan).
- **An hour of your card** (2.2.3): quit the Studio from its icon, then double-click `tools\amd-hour.cmd`. It sings a few pieces of one song that comes with it, the switch off, each of its paths by itself and all of them together, and opens one text file at the end, `amd-hour\amd-hour-report.txt`: the card, the driver, the times and how near the results are to each other. Nothing is sent, and none of your songs, names or folders is in it. Read it, then attach it to [issue #19](https://github.com/igrbible/Ruach_Studio/issues/19) if you like. Closing its window stops it at any moment; It took an RX 7900 XTX nine minutes; a slower card may take the hour, and `tools\amd-hour.cmd --quick` in a console less than half of that.
- **To report**: after one song, the icon's **Tester's report…** (its `engine.log` holds the start's `engine` and `gpu` lines, ggml's line for your card and the song's timings), attached to [issue #19](https://github.com/igrbible/Ruach_Studio/issues/19) with your card and driver version. A song that fails, sounds wrong or is slower than on the processor is as welcome as one that works.

## Updates

**Check for updates** opens the newest release's page. Quit the Studio from its icon, then unpack the new zip, unblocked first as in [Install](#install), over the old folder: the songs, the settings and the models stay, the new version's packages come at its first start, and a model its install set gained since comes from Engine → Models.

## Removing it

Quit the Studio from its icon and delete its folder. Copy your songs out of `outputs\` first.

## When something is wrong

| what you see | what to do |
|---|---|
| «Ruach Studio does not find its folder beside RuachStudio.exe» | unpack the whole zip first, then start `RuachStudio.exe` inside the unpacked folder |
| «Open File – Security Warning, Unknown Publisher» at every start | the zip was unpacked without *Unblock*: quit the Studio from its icon, then in PowerShell in the Studio's folder `Get-ChildItem -Recurse \| Unblock-File` (or unblock the zip and unpack it again over the folder) |
| the install stopped (a box says so, its last lines in it) | start `RuachStudio.exe` again, or the icon's **Open Ruach Studio**: it goes on where it stopped, keeping what came; `logs\install.log` keeps what its window showed |
| «Failed to fetch … operation timed out» in the install's window | a slow or unsteady line, or a firewall. Start it again: it goes on where it stopped. On a line slower still, quit the Studio from its icon and start it from PowerShell in its folder with numbers of your own, which the install keeps: `$env:UV_HTTP_TIMEOUT = "600"; $env:UV_CONCURRENT_DOWNLOADS = "1"; .\RuachStudio.exe`. A firewall such as simplewall must let out `tmp\uv\uv.exe` and the `python.exe` under `tmp\python` and in `.venv\Scripts`. A proxy or VPN that works only inside the browser is not seen by uv: `$env:HTTPS_PROXY = "http://host:port"` before `.\RuachStudio.exe`, or a VPN for the whole system while it installs |
| the install or Engine → Models stops on a path that is too long | a shorter folder (`C:\RuachStudio`), or Windows' long paths turned on (`LongPathsEnabled`) |
| the songs are slow, the engine runs on the processor | update the NVIDIA driver for Windows; `nvidia-smi` in a console must list your card |
| stems, the upscale and Whisper are slow: the NVIDIA driver was installed after the Studio | quit the Studio from its icon and start it again: `RuachStudio.exe` offers to bring the packages for the card (about 3 GB). By hand, in PowerShell in the Studio's folder: `powershell -ExecutionPolicy Bypass -File launcher\install.ps1`, which then asks which models to bring (`n` keeps those that are here) |
| the Artist stops with «the painter stopped: CUDA out of memory» or falls while he loads | on Windows Qwen-Image 2512 Q4 needs some 54 GB of memory and pagefile together (measured on an RTX 3090 with 24 GB of RAM). Let Windows manage the pagefile's size and keep some 40 GB free on its disk, or set it larger by hand |
| an AMD card, and the songs run on the processor | the Vulkan beta, since 2.1.0: [AMD (beta, Vulkan)](#amd-beta-vulkan) |
| anything else | the icon's **Tester's report…**, attached to an issue at [github.com/igrbible/Ruach_Studio/issues](https://github.com/igrbible/Ruach_Studio/issues) |

The rooms, the guide inside the Studio (the **?** in the bar) and the API are as on Linux: [INSTALL.md](INSTALL.md).
