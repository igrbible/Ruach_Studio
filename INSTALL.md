# Installing Ruach Studio

One Linux machine with an NVIDIA card. The Studio runs there; you use it from a browser on that machine or on any other machine of your home network. Nothing goes to a cloud unless you ask (OpenRouter for the Writer, if you choose it). On Windows 11 the Studio runs natively from its own zip and `RuachStudio.exe` ([INSTALL_WINDOWS.md](INSTALL_WINDOWS.md)); on a Mac with Apple Silicon there is a zip too, as an experiment ([README › Windows and macOS](README.md#windows-and-macos-native-beta)).

## What it needs

| | |
|---|---|
| system | Linux x86_64. Made and tested on **Ubuntu 24.04** (kernel 7.0, driver 595). |
| GPU | NVIDIA, **24 GB** runs everything at full precision; **7 to 16 GB** run songs with the Q8_0 model (measured: 5.1 GB with a context of 12 288 rows, 7.7 GB with the whole); **6 GB** Q8_0 with shorter songs, less Q6_K. LoRA training: 16 GB for YuE2 3B at rank 16, 24 GB for the 4.6B; the int8 weights halve the download, not the memory. |
| CUDA | the **CUDA toolkit 12.8** (`nvcc`), in `/usr/local/cuda-12.8` or on the `PATH`; a driver that supports it |
| tools | `git`, `cmake` 3.24 or newer, `ninja` (optional, faster), `gcc`/`g++` 13, `python3.12` with `python3.12-venv`, `ffmpeg`, `curl` |
| disk | **30.4 GB** for the install on a 12–16 GB or 8 GB card, **33.7 GB** on a 24 GB card, measured file by file (the models by the pinned lists, the program and its Pythons on a fresh install 01.11.2026): the program 0.9 GB, its two Pythons 16.5 GB (8.7 GB downloaded), the models 13.0 or 16.3 GB (YuE2-RS-FTW-4.6B v2, the Studio's default, m-a-p's backbone at the card's quant, two decoders, the transcriber with its Refined mode); the Musician's other parts (10.3 GB, our other decoders among them) and each other room only when you take it (the Writer's 6 to 7 GB, the Refiner's 6 GB, the Narrator's 26 to 42 GB, the Artist's 39 to 43 GB, the Videographer's 86 GB, the Trainer's 13 to 20 GB): [README › What It Downloads](README.md#what-it-downloads); and room for your songs |
| tests only | `flac` and `metaflac` (`sudo apt install flac`) for the FLAC test; Node.js 22+ and Chrome or Chromium for the page tests. The Studio itself needs none of them: FLAC is made by the engine and by ffmpeg |

On Ubuntu 24.04, everything but CUDA in one line:

```bash
sudo apt install git cmake ninja-build build-essential python3.12-venv ffmpeg curl
```

CUDA 12.8: NVIDIA's own repository for Ubuntu 24.04 (developer.nvidia.com → CUDA Toolkit 12.8 → Linux → x86_64 → Ubuntu → 24.04), the `cuda-toolkit-12-8` package.

## Install

```bash
git clone https://github.com/igrbible/Ruach_Studio.git Ruach_Studio && cd Ruach_Studio

./lab/install-venv.sh      # Python: torch for CUDA 12.8 and the Studio's packages, in .venv and the Artist's .venv-art (16.5 GB together, 8.7 GB of it downloaded), a few minutes
./fetch-models.sh          # the models the Musician needs, pinned and checked, each said with its size and asked first (the other rooms' come from Engine → Models)
./build.sh --server        # the page and the engine (the first build of the engine: a few minutes)
./systemd/install-units.sh # the three services
systemctl --user enable --now heresy-lab ruach-studio ruach-radio
```

**The Studio's port is 7777.** Open **http://127.0.0.1:7777** (on the same machine), or **http://THE-MACHINE'S-ADDRESS:7777** from another one on your network: `start.sh` prints it. The Studio answers this machine and private networks only (10.x, 172.16–31.x, 192.168.x, Tailscale's 100.64.x), never the internet (opened by a Tailscale address, it wants that address named: `RUACH_HOSTS=100.101.102.103`); its first start asks who may open it (this computer only, private networks, or the networks you list), and Engine → Security changes it.

To have it running after a reboot without logging in: `sudo loginctl enable-linger $USER` (once).

Without systemd: `./lab/start-lab.sh` and then `./start.sh` (it stays in the terminal).

The third service, `ruach-radio`, is the Radio's: it stays idle until a channel is switched on in the Radio's room, then it keeps each channel's air, the page for listeners and the line to a server of yours. It needs neither the lab nor the engine, so restarting or stopping them, or updating the Studio, is not heard on the air. Without systemd the lab starts it by itself, as a process that outlives the lab. Off, with no lab at all: `.venv/bin/python lab/radio_keeper.py --stop` (`--now`: at once). After a reboot a station comes back by itself only with *Start with the Studio* on.

### More, when you want it

```bash
heresy/fetch-heresy.sh --listener Q8_0   # the style listener (Qwen2.5-Omni) for training sets, 9.6 GB
heresy/fetch-heresy.sh --artwork         # the covers' helpers: the prompt writer and the content filter, 8.4 GB (the painters come with --qwen)
heresy/fetch-heresy.sh --qwen 2512-q4    # the Artist's Qwen-Image 2512 at Q4 with Lightning (Apache-2.0), 31 GB, a 16 GB card (2512-q6: 34.5 GB, 24 GB; 2.1: 33 GB, research licence)
heresy/fetch-heresy.sh --trainer bf16    # the base the LoRA trainer trains on, with MERT-v2-FullSong and the tokenizer head, 10.5 GB (int8: 6.7 GB; ftw-bf16: YuE2-RS-FTW-4.6B's own, 12.5 GB)
heresy/fetch-heresy.sh --backbone BF16   # the full backbone beside a Q8_0 one, 7.2 GB
heresy/fetch-heresy.sh --ftw BF16       # the Studio's default model, YuE2-RS-FTW-4.6B, whole (9.2 GB), beside the Q8_0 the install brings (Q6_K: 3.8 GB)
heresy/fetch-heresy.sh --fw 3.4x0.75-Q8_0   # another merge of Ruach Studio's own fine-tune (seven, each at BF16, Q8_0 and Q6_K); --tw 2.0x0.75-Q8_0 the default from 2.0.6 until 2.1.0
./fetch-models.sh --check                # what is here, what is missing; downloads nothing
```

## In one script

`bash launcher/install.sh` does the steps above in one go, in the Studio's folder: it checks the machine, makes the Python environments, builds the engine and fetches the models with the backbone your card takes (BF16 from 24 GB, Q8_0 from 7, Q6_K below). Each step says what it does, and a step that fails ends the install with its reason on the last line; run it again and it goes on from there. The models come last, in one of two sets it asks about, each with its size: *Sing now* (6.2 GB: what a song needs) or *Everything* (13.0 or 16.3 GB); `--sing-now` or `--everything` answers beforehand. Beside it, `bash launcher/extras.sh` brings the Artist's painter, the style listener, the trainer's base and, where the install took Q8_0, the BF16 backbone, each asked first with its size; `bash launcher/update.sh` takes the newest release (the code, the Pythons, the page, the engine when its code changed, the models it pins); `bash launcher/reset.sh` takes away the Python environments and the engine's build, never your songs, models or settings. Then start the Studio as above: the three services, or `./lab/start-lab.sh` and `./start.sh`.

Pinokio (Linux only, unsupported): its menu runs `bash launcher/install.sh --yes` (`--yes`: the models without their question), then the lab and `./start.sh`; on Windows and macOS it points to the Studio's own packages.

### Moving from a Pinokio install

Pinokio is not supported since 2.1.0-rc3 (25.11.2026). Its install is a clone of this repository in Pinokio's home (`~/pinokio/api/Ruach_Studio.git`, or under the home Pinokio's settings name), and what is yours is in that folder: the models in `models/`, your LoRAs and settings in `user/`, your songs in `outputs/`. Pinokio's bundle brought CUDA 12.8, git and ffmpeg: give the machine its own first ([What it needs](#what-it-needs)). Then, with Pinokio closed, take the folder out of it and install over it; the models already there are checked and kept, not downloaded again:

```bash
mv ~/pinokio/api/Ruach_Studio.git ~/Ruach_Studio && cd ~/Ruach_Studio
bash launcher/reset.sh                              # the Pythons and the engine Pinokio's toolchain built; songs, models and settings stay
RUACH_UPDATE_CODE_ONLY=1 bash launcher/update.sh    # the newest code
bash launcher/install.sh                            # the Pythons, the engine and the models, with the machine's own toolchain
```

## Intel Arc (beta)

An Intel Arc card runs the engine too, as a beta with no guarantees: songs in every mode, adapters, Extend and going on from kept music. Our own Studio sings on an Arc Pro B50 (16 GB) every day; nobody else has told us yet how theirs does, so a word in the [Discussions](https://github.com/igrbible/Ruach_Studio/discussions) is welcome. Measured there in December 2026 with YuE2-RS-FTW-4.6B v2 (BF16, Full plan, Multistep · AB2 at 64 steps): about 2.2 s for a second of song, a 4:00 song in about 9 minutes, where an RTX 3090 takes two and a half; Heun, the default, takes two network calls a step and so longer. On Arc, BF16 is the fastest copy; Q8_0 and Q5_K_M save memory, not time. Training, the Artist and the Refiner's GPU steps still want an NVIDIA card, and `launcher/install.sh` installs the NVIDIA way only.

It needs Intel's GPU driver with Level Zero (the compute runtime) and Intel's **oneAPI Base Toolkit** in `/opt/intel/oneapi` (icpx and the SYCL runtime). Then, in the steps above, instead of `./build.sh --server`:

```bash
./build.sh --sycl             # the engine for Intel Arc, in build/build-sycl (a CUDA engine beside it stays as it is)
YUE2_ENGINE=sycl ./start.sh   # or plain ./start.sh, where there is no CUDA engine
# or, with both engines built: Engine → GPUs, the Arc's radio in the «studio» column, Save, Restart (HERESY 2029)
```

`./fetch-models.sh` cannot ask an Intel card for its memory and takes the smallest models. On a card of 8 GB or more: `./fetch-models.sh --quant Q8_0`.

With systemd and both kinds of engine on one machine: `systemctl --user edit ruach-studio`, and under `[Service]` the line `Environment=YUE2_ENGINE=sycl`. Several Intel GPUs: `ONEAPI_DEVICE_SELECTOR=level_zero:0` picks one. The kernels are compiled at each start (a few seconds before the first song): oneAPI's kernel cache stays off, because with it libsycl 2026.1 fails at the first kernel.

## AMD (beta, Vulkan)

An AMD Radeon card runs the engine through ggml's Vulkan backend, as a beta with no guarantees: no ROCm, only the card's Vulkan driver (Mesa's RADV, or AMD's own) and the Vulkan loader. We have no AMD card: here it is built and run on an Intel Arc and on Mesa's lavapipe (Vulkan on the processor). **It has sung on one**: [SoniC](https://github.com/PrEzi3) ran 2.1.0 and 2.1.1 on a Radeon RX 7900 XTX under Windows 10 (Adrenalin 26.11.2), a song of 5:26 in 5:43 and one of 4:29 in about 4:10, the sound fine ([#19](https://github.com/igrbible/Ruach_Studio/issues/19)). Since 2.2.2 the sound decoder stays on the card: on the same one it takes 7 s for a song of 4:29 where it took 105 s. In 2.2.3 the sound stage learned AMD's own ways, behind an experimental switch (below): on that card about twice as fast with a BF16 model, about one and a half times with Q8_0. Nobody has told us yet of another AMD card, nor of one under Linux. What such a card can do was measured by [engival](https://github.com/engival) on an engine of their own, [yue2.cpp](https://github.com/engival/yue2.cpp) (ggml and Vulkan too, but not the engine shipped here): our x3 decoder on a Radeon RX 7900 XTX decodes a song of 155 s in 5.0 s ([STATUS_X3.md](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_X3.md)). The Studio's Vulkan engine runs on an Intel or NVIDIA card too, slower there than their own engines. Training, the Artist and the Refiner's GPU steps still want an NVIDIA card.

It needs the Vulkan headers and loader, the shader compiler and the SPIR-V headers: on Ubuntu and Debian `sudo apt install libvulkan-dev glslc spirv-headers mesa-vulkan-drivers vulkan-tools`, then `vulkaninfo --summary` lists your card. The shader compiler of Ubuntu 24.04 is too old to know BF16 in a card's matrix units or the integer path of quantised models, so where the system's is, `./build.sh --vulkan` fetches LunarG's Vulkan SDK 1.4.313.0 once (326 MB, checked by its SHA-256) and keeps its compiler and headers, 36 MB, in `build/vulkan-sdk/`: no sudo, nothing outside the Studio's folder. `RUACH_VULKAN_SDK=system` forbids it, and without it the engine sings all the same, slower with a BF16 model. Then, in the steps above, instead of `./build.sh --server`:

```bash
./build.sh --vulkan             # the Vulkan engine, in build/build-vulkan (a CUDA or SYCL engine beside it stays as it is)
./start.sh                      # where no NVIDIA card answers, Auto asks the Vulkan engine which GPUs it sees and starts on one, and says so
YUE2_ENGINE=vulkan ./start.sh   # or chosen by hand; Engine → Hardware → GPUs → Compute engine keeps the choice in user/gpus.json
```

`./fetch-models.sh` takes the models by the card's memory, as `amdgpu` says it (not tried on such a card yet): Q8_0 from 7 GB, Q6_K from 4.5, Q5_K_M below that; `--quant` names another.

What is known so far: one song a pass by default (`YUE2CPP_BATCH=2` for two on a card with room); with several Vulkan GPUs the first one sings, and `GGML_BACKEND=Vulkan1` names another; a GPU that fails the engine's self-test at start leaves the song to the processor, said in the log. On the Intel Arc the sound stage was faster through Vulkan with its flash attention off: `./start.sh --no-fa-nar` tries that; since 2.2.2 its memory no longer grows with the length of the song.

What helps an AMD card, from others' measurements and AMD's and Mesa's own notes:

- **Resizable BAR (Smart Access Memory) on in the BIOS.** The engine's log says whether it is (`[Load] Vulkan0: … Resizable BAR: yes`). Without it others saw their tokens come two to six times slower in llama.cpp; since 2.2.3 the engine keeps the model out of that small window, as llama.cpp does now, which mended most of it there.
- **A new driver.** Windows: Adrenalin 26.10.1 or newer, whose large matrix kernels are fast (used with the switch below). Linux: Mesa 26.1 or newer has BF16 in the matrix units of an RX 7000, 25.2 of an RX 9000.
- **The matrix units came with the RX 7000.** An RX 6000 or 5000 sings without them, slower in the sound stage; how much nobody has measured.
- **The first song after an install or a driver's update is slower**: the driver compiles the kernels. On Linux engival saw this take about 16 minutes once.
- A seed gives another song on another card, driver or version of the engine: keep the take, not the seed.

**AMD: new paths (experimental)**, since 2.2.3 (HERESY 3540): a box beside Engine → Hardware → GPUs → Compute engine, there where the Studio runs its Vulkan engine, off until you turn it on. On, from the Studio's next start, an AMD card gets what others measured to be faster on such cards: the sound stage's keys padded to 64 and its attention in wave32 on an RX 7000, the large matrix kernels on Adrenalin 26.10.1 and newer, and a BF16 model multiplied as FP16 where the card's matrix units do not take BF16. We have no AMD card ourselves; SoniC measured it on theirs (the table below). A seed's song can differ slightly with it. Off, an AMD card sings as in 2.2.2, but for the mends every card has: no model behind the small window without Resizable BAR, an RX 5000 known for what it is on Windows, the newer shader compiler on Linux, the card's line in the log. Other makers' cards are not touched either way. The choice stands in `user/gpus.json` (`"amd_new": true`), so `./start.sh`, the service and the Windows package take it alike; `YUE2_AMD_NEW=1 ./start.sh` or `YUE2_AMD_NEW=0 ./start.sh` says it for one start. The log says it too: `AMD's new paths (experimental): on`.

**What it gave on a Radeon RX 7900 XTX** (24 GB, Windows 10, Adrenalin 26.12.1; Studio 2.2.3 against 2.2.2 for the song, `amd-hour` for the rest; SoniC, 28 December 2026, [#19](https://github.com/igrbible/Ruach_Studio/issues/19)):

| | off | on | |
|---|---|---|---|
| a song of about 4:08, YuE2-RS-FTW-4.6B at BF16, RS x3 v2, Heun with 64 steps, the same seeds: the whole run | 545 s | 296 s | 1.8 times as fast |
| · its score | 21.0 s | 21.2 s | |
| · its sound tokens | 67.0 s | 65.3 s | |
| · its sound stage | 437 s | 215 s | 2.0 times |
| · its decoder | 6.2 s | 6.2 s | |
| 160 s of music at BF16, one call of the sound stage's network | 1.73 s | 1.05 s | 1.6 times |
| the same at Q8_0 | 0.93 s (1.01 s when measured again at the end) | 0.67 s | 1.4 to 1.5 times |

The paths one by one at Q8_0: the keys padded to 64 gave the most, a quarter more speed, and the sound stayed the same to the bit; wave32 by itself was a fifth slower and the large kernels by themselves no faster, though all of them together were the fastest. On the whole song at BF16 wave32 earns its place: all paths but it took 275 s for the sound stage (4.29 s a step), all of them 215 and 216 s in two runs (3.36 and 3.38 s; SoniC, 29 December 2026). In `amd-hour` the same measurement repeated differed by 9 %, so smaller differences say nothing. One card is one card: yours may answer otherwise.

Each path by itself, for one start and whatever the box says: `YUE2_NAR_KV_PAD=64` (0: not padded), `GGML_VK_AMD_WAVE32=1` (0: the driver's own wave size), `GGML_VK_AMD_LARGE_TILE=1` (0: the medium kernels, on Mesa too), `YUE2CPP_FP16_MATMUL=1` with `YUE2_FP16_SUM16=0` (FP16 products added up in FP32). And `GGML_VK_PREC_F32_ON_CPU=1` puts the decoder's products back on the processor, as before 2.2.2.

**An hour of your card.** `python3 tools/amd-hour.py` (the Studio stopped first) sings a few pieces of one song that comes with it, the switch off, each of its paths by itself and all of them together, whatever the page's box says, and writes one text file, `amd-hour/amd-hour-report.txt`: the card, the driver, the times and how near the results are to each other. Nothing is sent and none of your songs, names or folders is in it; read it, then attach it to [#19](https://github.com/igrbible/Ruach_Studio/issues/19) if you like. It took an RX 7900 XTX nine minutes; a slower card may take the hour, and `--quick` less than half of that. With several Vulkan GPUs it takes an AMD card first; `--device Vulkan1` names another.

**What the monitors show** (3114). Engine → GPUs, the server log's column, the system bar, Engine → Performance, the first start's scan and Topology read an AMD card from amdgpu's own files under `/sys`, with nothing to install (no amd-smi, no rocm-smi): its load (`gpu_busy_percent`), its memory in use and its size (`mem_info_vram_used`, `mem_info_vram_total`), its temperature (hwmon's edge sensor) and its power (`power1_average`, or `power1_input` on newer kernels), and the programs that hold it (the kernel's DRM fdinfo); its name from the board, else from the engine's own Vulkan device on it, else from pci.ids. A file that a kernel or a card does not have (no hwmon on an APU, no `gpu_busy_percent` on an old kernel) shows as a dash with its reason in the tip, never 0 %. A Vulkan GPU that amdgpu does not drive shows the engine's own report of its memory (from the driver's VK_EXT_memory_budget: a driver without it says that all of its memory is free, and that is shown as not told), with no load, temperature or power. These readers run only where no NVIDIA card answers or the Studio runs its Vulkan engine: a machine with a working `nvidia-smi` keeps its monitors as they were. `curl -s localhost:41870/gpus/read` shows what each reader read and saw.

To report: the start's `engine` and `gpu` lines and the engine's log of one song, with your card, its driver and your system, and what `curl -s localhost:41870/gpus/read` says, to [issue #19](https://github.com/igrbible/Ruach_Studio/issues/19). A song that fails, sounds wrong or is slower than on the processor is as welcome as one that works.

## After an update

```bash
git pull
./build.sh                 # the page (and the engine, when its code changed; then the restart, when the Studio is idle)
```

From a version before 2.2.3, once, for the Radio as a service of its own: `./systemd/install-units.sh`, then `systemctl --user enable --now ruach-radio`. Without it the lab starts the Radio when a station needs it.

The page is read from disk at every load: `./build.sh` and a reload of the browser tab are enough.

## Tests, if you want to see it work on your machine

```bash
tools/test-real.sh                         # the engine on the CPU, its page and a 1-second song, in a library of its own (1–4 minutes)
node tools/cdp-console.mjs                 # the page against a stand-in server (more than an hour)
node heresy/tools/check-player.mjs         # the player: a click plays, play-on goes to the next take
tools/test_downloaders.sh                  # the model downloaders, offline
.venv/bin/python tools/test_flac.py        # the engine's FLAC against the reference flac (needs flac and metaflac)
```

On the machine it was made on each ends with `0 failed`: 6 passed, about 2,880 passed and 7 skipped (December 2026, 67 minutes), 3, 14 and 18 passed. None of them touches your songs, your settings or your services; the real-server test proves it at its end. The page tests take Chrome from `YUE2_CHROME` when it is not on the `PATH`; on Ubuntu 24.04, Playwright's *Chrome for Testing* needs `--no-sandbox` there (AppArmor), Google Chrome's own package does not.

## When something is wrong

| what you see | why | what to do |
|---|---|---|
| `build.sh` stops at cmake | no CUDA toolkit, or `nvcc` not found | install CUDA 12.8; `export PATH=/usr/local/cuda-12.8/bin:$PATH` |
| the page: *Forge is not answering* or a red lamp | the engine is not running | `systemctl --user status ruach-studio`; `journalctl --user -u ruach-studio -n 50` |
| *no card can take this now* | another program holds the card, or the job does not fit | the message names the program and the card; Engine → GPUs says which card does what |
| 403 «does not answer this name» | the Studio was opened by a name, not by an address: whoever answers for a name on a network (a site on the internet, the router's own names) can point it at any machine; or by a Tailscale address (100.64–127.x), the carrier-grade NAT's shared space | open it by its address on your network (or http://localhost:7777 on the Studio's own machine), or name it in the Studio's environment: `RUACH_HOSTS=studio.example.org` (a Tailscale address the same way: `RUACH_HOSTS=100.101.102.103`) |
| the Studio blank inside another page (a page of your own) | the Studio lets only its own pages (and `http://localhost:42000`) put it in a frame | name that page in the Studio's environment: `RUACH_FRAME_ANCESTORS=http://host:port` (commas or spaces between several) |
| 403 from another machine | it is not on a private network, or Engine → Security keeps the Studio to its own computer or to the networks listed | open it from your home network, or change Engine → Security on the Studio's computer (deleting `user/access.json` goes back to private networks); or put your own proxy and guard in front (`RUACH_ALLOW_PUBLIC=1`) |
| the Writer says *no chat server* | none is set | Engine → Chat server (vLLM, LM Studio, Ollama on your machine), or OpenRouter with your key in the Writer |
| upscale, stems or the lyrics check refuse | their models are missing | `./fetch-models.sh` (or `--check` to see which) |

The guide inside the Studio (the **?** in the bar) explains every room. `docs/API.md` is the API; `CHANGELOG.md` what is in this version; `heresy/docs/HERESY.md` every change with what was measured.
