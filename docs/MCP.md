# Ruach Studio · MCP: the Studio for agents

An agent (Claude Code, Claude Desktop, any client of the Model Context Protocol) can work the Studio as a tool: make a song, read the score a MIDI file becomes, look through the Librarian, mark and file takes, draw a take's artwork, run a step of the Refiner on it, pack it as a REAPER project. The door is `extras/ruach-mcp.py`, the Studio's MCP server: one file of Python that the agent's client starts on its own machine and that talks to the Studio's own API (`/api/v1`, [docs/API.md](API.md)) over HTTP, on this machine or across your network. It has twelve tools, listed below with their arguments and an example each.

The Studio is yours alone and has no login on purpose: read [Safety](#safety) before you connect an agent to it.

## What you need

- **A running Studio**, and its address: `http://127.0.0.1:7777` on its own machine, `http://<its address on your network>:7777` from another (`start.sh` prints it; on Windows, `ipconfig`). Try it first: `http://<address>:7777/api/v1/health` in a browser answers with the engine, the lab and the cards.
- **The bridge**, `extras/ruach-mcp.py` in the Studio's folder. On another machine, copy that one file: it needs nothing else of the Studio.
- **Python 3.10 or newer with the MCP SDK** (the package `mcp`; its v1 and v2 both do), or **uv**, which brings both by itself. A Mac's own `python3` is 3.9, too old: take uv, or a Python from python.org or Homebrew.
- **An MCP client** that starts a server over stdio: Claude Code, Claude Desktop, and most others.

## The SDK: two ways

**With uv** (the simplest, on Linux, macOS and Windows alike): install uv once ([docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/)), and let the client start the bridge as `uv run --no-project --with mcp python <path to ruach-mcp.py>`. The first start fetches the SDK into uv's own cache (some seconds to half a minute); every later one is instant. Nothing is installed into any Python of yours.

**With pip in a Python of its own**:

```bash
python3 -m venv ~/.venvs/ruach-mcp
~/.venvs/ruach-mcp/bin/pip install mcp
```

On Windows (PowerShell):

```powershell
py -3 -m venv "$env:USERPROFILE\.venvs\ruach-mcp"
& "$env:USERPROFILE\.venvs\ruach-mcp\Scripts\pip.exe" install mcp
```

The client then starts `~/.venvs/ruach-mcp/bin/python` (on Windows `C:\Users\<you>\.venvs\ruach-mcp\Scripts\python.exe`) with the bridge's path. Do not install `mcp` into the Studio's own `.venv`: the Studio keeps that one to its own pinned versions at every start, and the SDK's packages would fight them.

## Connect a client

The bridge reads two settings from its environment:

| variable | what it is |
|---|---|
| `RUACH_URL` | the Studio's address, `http://127.0.0.1:7777` when it is not set |
| `RUACH_API_TOKEN` | only when the Studio asks a token (`RUACH_API_TOKEN` set in the Studio's own environment) and the agent runs on another machine: the same token, sent as `Authorization: Bearer` |

In the examples below, put your own paths and the Studio's address in place of `you`, `/home/<you>/Ruach_Studio`, `C:\RuachStudio` and `192.0.2.20`.

### Claude Code

One command adds the server; `-s user` gives it to every project of yours, `-s project` writes it into the project's `.mcp.json` to share with the repository, and without `-s` it is this project's alone, for you.

Linux and macOS:

```bash
claude mcp add ruach-studio -s user -e RUACH_URL=http://127.0.0.1:7777 -- uv run --no-project --with mcp python ~/Ruach_Studio/extras/ruach-mcp.py
```

Windows (PowerShell):

```powershell
claude mcp add ruach-studio -s user -e RUACH_URL=http://127.0.0.1:7777 -- uv run --no-project --with mcp python C:\RuachStudio\extras\ruach-mcp.py
```

With the Python of its own instead of uv, the part after `--` is that Python and the bridge: `-- ~/.venvs/ruach-mcp/bin/python ~/Ruach_Studio/extras/ruach-mcp.py`. `claude mcp list` shows whether it connects, `/mcp` inside a session shows its tools, `claude mcp remove ruach-studio -s user` takes it away. The same server in a project's `.mcp.json`:

```json
{
  "mcpServers": {
    "ruach-studio": {
      "command": "uv",
      "args": ["run", "--no-project", "--with", "mcp", "python", "/home/<you>/Ruach_Studio/extras/ruach-mcp.py"],
      "env": { "RUACH_URL": "http://127.0.0.1:7777" }
    }
  }
}
```

### Claude Desktop

**Settings → Developer → Edit Config** opens the file `claude_desktop_config.json`:

| system | where it is |
|---|---|
| Linux | `~/.config/Claude/claude_desktop_config.json` |
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |

Add the server under `mcpServers` (keep whatever else the file holds), save, and quit Claude Desktop wholly and start it again: it reads the file only at its start. A desktop app does not see your shell's PATH, so name `uv` by its full path: `which uv` says it on Linux and macOS, `where uv` on Windows.

Linux:

```json
{
  "mcpServers": {
    "ruach-studio": {
      "command": "/home/<you>/.local/bin/uv",
      "args": ["run", "--no-project", "--with", "mcp", "python", "/home/<you>/Ruach_Studio/extras/ruach-mcp.py"],
      "env": { "RUACH_URL": "http://127.0.0.1:7777" }
    }
  }
}
```

macOS (here the Studio on another machine of the network):

```json
{
  "mcpServers": {
    "ruach-studio": {
      "command": "/Users/you/.local/bin/uv",
      "args": ["run", "--no-project", "--with", "mcp", "python", "/Users/you/Ruach_Studio/extras/ruach-mcp.py"],
      "env": { "RUACH_URL": "http://192.0.2.20:7777" }
    }
  }
}
```

Windows (every backslash doubled in JSON):

```json
{
  "mcpServers": {
    "ruach-studio": {
      "command": "C:\\Users\\you\\.local\\bin\\uv.exe",
      "args": ["run", "--no-project", "--with", "mcp", "python", "C:\\RuachStudio\\extras\\ruach-mcp.py"],
      "env": { "RUACH_URL": "http://127.0.0.1:7777" }
    }
  }
}
```

With the Python of its own, `command` is that Python (`/home/<you>/.venvs/ruach-mcp/bin/python`, `C:\\Users\\you\\.venvs\\ruach-mcp\\Scripts\\python.exe`) and `args` the bridge's path alone.

### Other clients

Any client that starts a server over stdio takes the same three things in its own file: the command (`uv`, or the Python of its own), its arguments (as above) and the environment (`RUACH_URL`, and the token when one is asked). The bridge speaks over stdio only; it opens no port of its own.

### Check it

Ask the agent *Is the Studio there?*: it calls `studio_health`. When the client says the server failed: the path to the bridge or to `uv` is wrong, the Python is older than 3.10, or (a Studio on another machine) its address does not answer from here, which `http://<address>:7777/api/v1/health` in a browser on the agent's machine settles.

## The tools

Every tool answers JSON. A refusal is an object with `error` (the Studio's own words) and, when the Studio answered it, `status` (its HTTP code). Nothing is ever played aloud: where there is sound, the answer carries its address (`listen`, `download`, a file's `url`), for you to open.

| tool | what it does |
|---|---|
| `studio_health` | whether the Studio answers, whether it is busy, and which cards it may use now |
| `generate_song` | makes a song; waits for it, or answers the job at once |
| `job_status` | where a song in the making stands; when done, its takes |
| `cancel_job` | stops a song in the making |
| `list_takes` | the Librarian's takes, newest first, of a workspace or by a word |
| `get_take` | one take: what it was made with, its marks, its audio |
| `mark_take` | like or dislike, favourite, a note |
| `list_workspaces` | the workspaces and how many takes each holds |
| `file_takes` | puts takes into a workspace, takes them out, moves them |
| `export_reaper` | packs a take as a REAPER project (ZIP) |
| `draw_artwork` | draws a take's artwork |
| `refine_take` | runs a step of the Refiner on a take: stems, debuzz, remaster, upscale, lyrics check |

### `studio_health`

No arguments. Answers `lab` (true), `engine` (`busy`, the bytes of the model it holds, its cards) and `cards`, the GPU guard's verdict on each card (`index`, `free_mb`, `ok`, and `why` when not).

```json
{"engine": {"busy": false, "loaded_bytes": 9174831360, "gpus": ["NVIDIA GeForce RTX 3090"]}, "cards": [{"index": 0, "free_mb": 23810, "ok": true, "why": ""}], "lab": true}
```

### `generate_song`

Makes a song on the Studio's engine, in its queue after whatever is already being sung.

| argument | | what it is |
|---|---|---|
| `style` | required | the song in plain words: language, genre, voice, instruments, tempo |
| `lyrics` | `""` | with each section tag on its own line: `[Verse]`, `[Chorus]`, `[Bridge]`, `[Outro]`… |
| `title` | `""` | the take's title (120 characters at most) |
| `mode` | `""` | `direct` (the fastest), `full` (a score first, its melody and chords, then the song) or `melody`; empty: `direct`, or with a MIDI file `melody` |
| `duration` | `0` | seconds, up to 480; 0: 180, or the MIDI file's own length |
| `instrumental` | `false` | no voice (the lyrics are left out) |
| `workspace` | `""` | the Librarian's workspace the take goes into when it is done |
| `music_seed`, `sound_seed` | none | the two seeds, to make a take again; left out, both random |
| `midi_file` | `""` | a standard MIDI file **on the agent's machine** whose notes become the song's melody (the first track sung, the second played); the bridge reads it and sends it to the Studio |
| `midi_key` | `""` | the key to write the MIDI in (`Em`, `Bb`, `F#m`…) when the file has none and the Studio's guess would not do |
| `wait` | `true` | wait for the take (a three-minute song takes one to a few minutes on a fast card); `false` answers the job at once, for `job_status` |

With `wait`, the answer is the finished job: `status` (`done`, `failed` or `cancelled`), the seeds, `takes` (the new take's name), `take` (as `get_take` gives it) and `listen`, the address of its audio; after 30 minutes it stops waiting and says so, and the song goes on. With a MIDI file, `score` says how the Studio read it: the key and where it came from, the tempo, the bars, the notes kept and dropped. A song made this way takes the engine's own settings for what it is not told: the model and decoder the Studio has chosen (YuE2-RS-FTW-4.6B and RS x3 v1 from 2.1.0), 48 steps, the guidance 1.6 for the style and the lyrics alike (the page sends its own 2.4 and 1.6), WAV 24-bit.

```json
{"style": "Russian folk ballad, warm female alto, acoustic guitar and cello, 72 bpm", "lyrics": "[Verse]\nТихо ветер над рекой\nСпит вода, и спит покой\n\n[Chorus]\nПой, река, пой со мной", "title": "Morning", "duration": 120, "workspace": "Sketches"}
```

*Make a two-minute instrumental for solo duduk, slow and wide, and put it in the workspace «Sketches».*

### `job_status`

| argument | | |
|---|---|---|
| `job` | required | the job's id, as `generate_song` answered it |

Answers `status` (`queued`, `running`, `done`, `failed`, `cancelled`) and the seeds; when done, `takes` and their `urls`.

```json
{"job": "f0e056fa3df25b38"}
```

### `cancel_job`

| argument | | |
|---|---|---|
| `job` | required | the job's id |

Stops the song; `job_status` then says `cancelled`.

### `list_takes`

| argument | | |
|---|---|---|
| `workspace` | `""` | only this workspace's takes (its full name, sections joined by ` / `) |
| `query` | `""` | only takes whose title or note holds this word |
| `limit` | `20` | how many (500 at most) |
| `offset` | `0` | from which, for the next page |

Answers `total` and `takes`, newest first, each with its `name` (what the other tools take), `title`, `created`, `seconds`, `kind`, `rating`, `favorite`, `note` and `workspaces`. Takes you hid in the Librarian are left out.

```json
{"workspace": "Demos", "limit": 10}
```

*List my liked takes in Demos.*

### `get_take`

| argument | | |
|---|---|---|
| `name` | required | the take's name, as `list_takes` gives it |

Answers what `list_takes` says of it and `request`, what it was made with (style, lyrics, score, mode, duration, the two seeds, adapters, decoder, steps, solver), `artwork` when it has one, and `listen`, the address of its audio.

```json
{"name": "20261202-143400-morning"}
```

### `mark_take`

| argument | | |
|---|---|---|
| `name` | required | the take |
| `rating` | none | `1` like, `-1` dislike, `0` neither |
| `favorite` | none | `true` or `false` |
| `note` | none | the take's note; `""` removes it |

Only what is given changes. Answers the take as `list_takes` shows it.

```json
{"name": "20261202-143400-morning", "rating": 1, "note": "the cello's second entry"}
```

### `list_workspaces`

No arguments. Answers `workspaces`, each with its `name` and how many `takes` it holds.

### `file_takes`

| argument | | |
|---|---|---|
| `workspace` | required | the workspace (made if it is not there) |
| `names` | required | the takes |
| `op` | `"add"` | `add` puts them in, `remove` takes them out (the takes stay in the Librarian), `move` moves them from `from_workspace` |
| `from_workspace` | `""` | for `move`: where from |

```json
{"workspace": "Album · final", "names": ["20261202-143400-morning"], "op": "move", "from_workspace": "Sketches"}
```

### `export_reaper`

| argument | | |
|---|---|---|
| `name` | required | the take |

Packs the take as a REAPER project: the mix, its stems when it has them, the score as MIDI, the tempo, the sections and markers as regions, the lyrics on the timeline when the take is timed (the guide's DAW tab tells what is inside). Answers what went in (`tracks`, `bpm`, `meter`, `said`, the counts) and `download`, the ZIP's address. A take with stems and a score gives the fullest project.

### `draw_artwork`

| argument | | |
|---|---|---|
| `name` | required | the take |
| `again` | `false` | a new picture even when it has one |
| `wait` | `true` | wait for it (up to ten minutes) |

A small model writes a picture prompt from the take's style and lyrics, and Qwen-Image paints it (about two minutes on an RTX 3090). It needs a painter installed (Engine → Models and LoRAs → Qwen painters); without one, the answer says so. Answers the prompt and the seed, and `see`, the picture's address.

### `refine_take`

| argument | | |
|---|---|---|
| `name` | required | the take |
| `step` | required | `stems`, `debuzz`, `remaster`, `upscale` or `lyrics-check` |
| `options` | none | the step's own settings, below |
| `wait` | `true` | wait until nothing of that step runs on the take any more (up to an hour) |

| step | options |
|---|---|
| `stems` | `mode`: `four` (left out, four), `vocals`, `six` or `eight` (these two need the Stemmer engines from Engine → Models and LoRAs); `source`: a file of the take's tree (`derived/…`), empty for the take |
| `debuzz` | `strength` from 0.1 to 1 (0.8 left out); `source` |
| `remaster` | `preset` (`balanced`, `flat`, `vocal_forward`, `instrumental_focus`, `shamanic`), `lufs` (−14), `tp` (−1), `hz432` (**on unless you say `false`**: the remaster tunes to 432 Hz), `deess`, `cleanup`, `fade`, `formats`, `source` (a set of stems, `derived/stems-four`, or a file of the tree) |
| `upscale` | `mode`: `subtle`, `normal`, `high`, `extreme`; `variants`: 1 or 2; `keep`; `source` |
| `lyrics-check` | `again`; `source` |

With `wait`, answers `started` (what the step said when asked) and `tree`, the take's tree of everything made from it: each branch and its files, each file with its `url`. The steps run on the cards the GPU guard gives, queued as in the page.

```json
{"name": "20261202-143400-morning", "step": "remaster", "options": {"preset": "vocal_forward", "lufs": -14, "hz432": false}}
```

*Split the last take into four stems, then remaster it from them with the voice forward, at 440 Hz.*

## Safety

**The bridge drives your Studio as you would.** Through it an agent can start work on your cards (songs up to eight minutes, artwork, the Refiner's steps), add takes, notes, marks and workspaces, and write files into a take's folder (a REAPER ZIP, a step's results). It cannot delete a take, empty the trash, change a setting, train, or read anything on the Studio's machine but the takes and what is made from them. `generate_song`'s `midi_file` is read on the agent's machine and sent to the Studio, so point it only at a MIDI file.

**The Studio has no login, on purpose.** It has no accounts and asks no password, so that it stays one musician's own studio and never becomes a service run for others. Whoever reaches its port can use it as you do, and so can every agent you connect. What guards it:

- It answers this machine and the private networks only (10.x, 172.16–31.x, 192.168.x, 100.64–127.x where Tailscale lives, link-local), and refuses pages of other websites; [docs/API.md](API.md) has the details and the settings that change them.
- `RUACH_API_TOKEN` in the Studio's environment makes its API ask a Bearer token of every caller not on its machine. The bridge sends the token from its own `RUACH_API_TOKEN`.
- From outside your network, reach it only through a door of your own: a VPN (Tailscale, WireGuard; a Tailscale address is answered once `RUACH_HOSTS` names it) or a reverse proxy you guard yourself. Never put the Studio on the internet as it is. The bridge sends only the Bearer token, so a proxy that asks a password or a cookie of its own will not let it through: give the agent a VPN instead.

**Agents act on what they read.** A web page, a file or a message can carry words that ask your agent to make songs, mark takes or move them. Keep your client's approval on for the tools that make or change something (`generate_song`, `cancel_job`, `mark_take`, `file_takes`, `export_reaper`, `draw_artwork`, `refine_take`); the ones that only read (`studio_health`, `job_status`, `list_takes`, `get_take`, `list_workspaces`) can be allowed freely.

**The cards are shared.** A song waits its turn in the engine's queue, a Refiner step its card from the GPU guard, as in the page. The bridge waits for a song 30 minutes, for an artwork 10 and for a Refiner step an hour, then says it stopped waiting; the work itself goes on, and `cancel_job` stops a song.

**Nothing leaves for anywhere else.** The bridge talks to the address in `RUACH_URL` and nowhere else; your songs stay on the Studio's machine.
