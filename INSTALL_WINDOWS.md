# Ruach Studio on Windows 11

Ruach Studio runs on Windows 11 natively, from one zip: `RuachStudio.exe` beside the Studio's own folders, nothing to build. It is a beta and not signed; the rooms come to Windows one by one, and Engine → Models says plainly which of them are not here yet.

## What it needs

| | |
|---|---|
| Windows | **Windows 11**, x64 |
| GPU | NVIDIA from Pascal to Blackwell, with the current NVIDIA driver for Windows: **24 GB** for everything at full precision, **16 GB** with the Q8_0 model, **12 GB** with Q6_K or Q5_K_M. Without a card the processor's engine (AVX2) sings, slowly |
| AMD | since 2.1.0, a beta through Vulkan with AMD's ordinary driver: [AMD (beta, Vulkan)](#amd-beta-vulkan) |
| disk | room for the Studio's Python, the models ([README › What It Downloads](README.md#what-it-downloads) says each part) and your songs |

## Install

1. Download `RuachStudio-<version>-windows-x64-<commit>.zip` from the [releases](https://github.com/igrbible/Ruach_Studio/releases).
2. Unblock the zip before you unpack it: right-click it, *Properties*, tick *Unblock* at the bottom of the *General* tab, *OK*. Windows marks a zip from the internet as downloaded, and *Extract All…* passes that mark to every one of its files, so without this Windows asks «Open File – Security Warning, Unknown Publisher» at every start of the Studio.
3. Unpack the whole zip (right-click it, *Extract All…*) into a short folder, for example `C:\RuachStudio`. Windows' 260-character paths reach into the Studio's Python, so a deep folder can stop the install.
4. Double-click `RuachStudio.exe` in the unpacked folder. Should SmartScreen ask: *More info → Run anyway*.

The first start installs into that folder only: a console window brings Python 3.12, the lab's packages and the models a song needs, each step shown, and keeps what it showed in `logs\install.log`. It is patient with a slow line: uv, which brings the packages, waits up to 300 s for each answer and fetches four at a time, and the console says so before uv's «Resolving dependencies», which can then stand still for minutes. The lab's PyTorch is the CUDA 12.8 one only where `nvidia-smi` names an NVIDIA card of compute 7.5 or newer (Turing and later): an older card gets the processor's PyTorch while the engine sings on the card, and a computer whose `nvidia-smi` names no card (a driver left after the card went) gets the processor's packages, as one without NVIDIA's driver. An install that stops (a slow or broken line, the models declined) goes on where it stopped at the next start of `RuachStudio.exe`, or from the icon's **Open Ruach Studio**. Then the lab and the engine run in the background and the Studio opens in its own window (Edge's app window, else your browser) at **http://localhost:7777**. The zip carries two engines, CUDA 12.8 and the processor's, and the start picks by what `nvidia-smi` sees; since 2.1.0 a third, `engine\vulkan`, for AMD ([below](#amd-beta-vulkan)).

## Every day

`RuachStudio.exe` keeps an icon in the notification area. Its menu: **Open Ruach Studio**, **Logs** (the `logs\` folder: launcher.log, install.log, lab.log, engine.log), **Tester's report…** (the logs and this computer's card, memory and Windows in one .zip on the Desktop; nothing is sent), **Check for updates**, **Restart the Studio**, **Stop the Studio** and **Quit**. Starting `RuachStudio.exe` again while it runs only opens the page.

The Studio answers this computer only, so the firewall asks nothing. Engine → Security opens it to your home network from the next start; then Windows Firewall asks once.

## AMD (beta, Vulkan)

Since 2.1.0 the zip carries a third engine, `engine\vulkan`: ggml's Vulkan backend, for an AMD Radeon card (and any other Vulkan GPU) with AMD's ordinary Adrenalin driver. No ROCm, no HIP SDK, no ZLUDA. It is a beta: built by GitHub's builder and run on Linux on an Intel Arc and on the processor's Vulkan, **not yet on an AMD card**.

- **Auto**, nothing to do: where `nvidia-smi` lists no card, the start asks `engine\vulkan` which GPUs it sees, and when it names one the Studio sings on it; `logs\engine.log` then starts with a line `engine Auto: … the Vulkan engine, a beta` and a `gpu` line with your card. When it sees none, or the driver fails, the processor's engine runs as before.
- **By hand**: Engine → Hardware → GPUs → **Compute engine** → *Vulkan (AMD and other GPUs, beta)*, then **Restart the Studio** from the icon. *Auto*, *CUDA (NVIDIA)* or *Processor only* there go back.
- One song a pass; with several GPUs the first Vulkan one sings.
- **The monitors** (3114): Engine → GPUs, the log's column, the system bar and Engine → Performance read an AMD or Intel card through Windows' own GPU counters, the ones Task Manager reads (Windows 10 1709 or later, nothing to install): each card's load (its busiest engine, as Task Manager shows it), its dedicated memory in use and the programs that hold it; its name and its size from the registry. Windows gives no temperature or power there, so those are a dash with its reason, never 0, and the first look's load is left out (Windows' first answer says 0 for every engine). The **Tester's report…** carries the lab's look at the cards: what Windows answered, the registry's adapters and each reader's numbers.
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
| an AMD card, and the songs run on the processor | the Vulkan beta, since 2.1.0: [AMD (beta, Vulkan)](#amd-beta-vulkan) |
| anything else | the icon's **Tester's report…**, attached to an issue at [github.com/igrbible/Ruach_Studio/issues](https://github.com/igrbible/Ruach_Studio/issues) |

The rooms, the guide inside the Studio (the **?** in the bar) and the API are as on Linux: [INSTALL.md](INSTALL.md).
