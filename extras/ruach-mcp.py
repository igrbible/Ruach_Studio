#!/usr/bin/env python3
"""Ruach Studio as an MCP server (HERESY 1116): an agent (Claude Desktop, Claude Code, any MCP client) makes songs,
lists and marks takes, and hands a take to REAPER, through the studio's own API (/api/v1). It runs where the agent
runs and talks HTTP to the studio, on this machine or on its network.

    pip install mcp                       (once, in any Python 3.10+; v1 and v2 of the SDK both do)
    RUACH_URL=http://127.0.0.1:7777 python3 extras/ruach-mcp.py      (stdio; the client starts it; another machine: its address)

A client's config (Claude Desktop: claude_desktop_config.json; Claude Code: .mcp.json):
    {"mcpServers": {"ruach-studio": {"command": "python3", "args": ["/path/to/extras/ruach-mcp.py"],
                                     "env": {"RUACH_URL": "http://127.0.0.1:7777"}}}}
RUACH_API_TOKEN goes along as a Bearer token when the studio asks one of callers not on its machine."""
import base64, json, os, time, urllib.parse, urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Literal
from uuid import uuid4

try:                                                 # the SDK's v2 name, then v1's
    from mcp.server.mcpserver import MCPServer as Server
except ImportError:
    from mcp.server.fastmcp import FastMCP as Server

URL = os.environ.get("RUACH_URL", "http://127.0.0.1:7777").rstrip("/")
TOKEN = os.environ.get("RUACH_API_TOKEN", "")
mcp = Server("ruach-studio")


def call(path, body=None, timeout=60, *, prefix="/api/v1"):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(URL + prefix + path, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:                  # the studio's own words, not a bare status
        try:
            return {"error": json.loads(e.read().decode()).get("error", str(e)), "status": e.code}
        except ValueError:
            return {"error": str(e), "status": e.code}


@mcp.tool()
def generate_song(style: str, lyrics: str = "", title: str = "", mode: str = "", duration: float = 0,
                  instrumental: bool = False, workspace: str = "", music_seed: int | None = None,
                  sound_seed: int | None = None, midi_file: str = "", midi_key: str = "", wait: bool = True, *,
                  vae: str | None = None, steps: int | None = None, solver: str | None = None,
                  cfg_scale: float | None = None, cfg_lyrics: float | None = None, intro_fill: bool = False) -> dict:
    """Make a song with YuE2 on the studio's GPU. style: language, genre, voice, instruments, tempo, in plain words.
    lyrics: with section tags on their own lines ([Verse], [Chorus], [Bridge], [Outro]). mode: direct (fastest), full
    (a score first: melody and chords), melody; empty: direct, or melody with a MIDI file. duration in seconds (up to
    480; 0: 180, or the MIDI file's own length). instrumental: no voice. workspace: the Librarian's workspace it lands
    in. midi_file: a standard MIDI file on this machine whose notes become the song's melody (the top track sung, the
    second played, one line a voice); the answer's "score" says how the studio read it (key, tempo, notes kept and
    dropped). midi_key: the key to write it in (Em, Bb…) when the file has none and the studio's guess would not do.
    The optional render controls are vae (an installed decoder ID, e.g. standard), steps and solver (heun, the default, at 64 steps; multistep, euler)
    for denoising, and cfg_scale and cfg_lyrics for music and lyrics guidance. Omitted controls use Studio defaults.
    A score's torn intro (see check_intro) comes back as intro_guard; intro_fill fills it with the key chord first.
    With wait, returns the finished take (a 3-minute song takes one to two minutes); without, the job to poll with
    job_status."""
    body = {"style": style, "lyrics": lyrics, "title": title, "duration": duration, "instrumental": instrumental}
    if mode:
        body["mode"] = mode
    if midi_file:                                       # HERESY 1145
        try:
            body["midi_b64"] = base64.b64encode(Path(midi_file).expanduser().read_bytes()).decode()
        except OSError as e:
            return {"error": f"the MIDI file could not be read: {e}"}
        if midi_key:
            body["midi_key"] = midi_key
    if workspace:
        body["workspace"] = workspace
    if music_seed is not None:
        body["music_seed"] = music_seed
    if sound_seed is not None:
        body["sound_seed"] = sound_seed
    if intro_fill:                                      # HERESY 3282
        body["intro_fill"] = True
    for key, value in (("vae", vae), ("steps", steps), ("solver", solver),
                       ("cfg_scale", cfg_scale), ("cfg_lyrics", cfg_lyrics)):
        if value is not None:
            body[key] = value
    job = call("/songs", body)
    if not wait or "job" not in job:
        return job
    score = job.get("score")
    said = {k: job[k] for k in ("intro_guard", "intro_filled") if k in job}   # HERESY 3282
    t0 = time.time()
    while time.time() - t0 < 1800:
        time.sleep(4)
        st = call(f"/jobs/{urllib.parse.quote(str(job['job']))}")
        if st.get("status") in ("done", "failed", "cancelled"):
            if st.get("takes"):
                st["take"] = call(f"/takes/{st['takes'][0]}")
                st["listen"] = URL + "/api/v1/takes/" + st["takes"][0] + "/audio"
            if score:
                st["score"] = score
            st.update(said)
            return st
    return {"job": job["job"], "status": "still running after 30 minutes: ask job_status"}


@mcp.tool()
def score_from_midi(midi_b64: str, key: str = "", ins: Literal["auto", "keep", "none"] = "auto") -> dict:
    """Preview a Standard MIDI file as Ruach ABC without starting a song.

    midi_b64 is the file encoded as base64. Leave key empty to let Studio choose it. For the
    instrumental line, ins=auto uses Studio's usual rules, ins=keep includes it when present,
    and ins=none omits it. Returns the ABC, key, tempo, and note counts.
    """
    return call("/score/from-midi", {"midi_b64": midi_b64, "key": key, "ins": ins})


@mcp.tool()
def check_intro(abc: str, fill: bool = False) -> dict:
    """The torn-intro guard on a Ruach ABC score (HERESY 3282), as the Musician says it under the score. flagged: in the
    lead-in, before the voice, the instruments play a riff and then stop dead (a held note or a rest of 1.4 s or more),
    again and again, and the music half may play the opening torn (riff, then near silence). tears: each stop's bar and
    length. fill: when flagged, also the score with those gaps filled by the song's key chord (abc, filled, chord): the
    voice, the bars, the meter and the riff stay. Nothing is sung."""
    return call("/score/intro-check", {"abc": abc, "fill": fill})


@mcp.tool()
def job_status(job: str) -> dict:
    """The state of a song in the making (queued, running, done, failed, cancelled); when done, its takes."""
    return call(f"/jobs/{urllib.parse.quote(job)}")


@mcp.tool()
def cancel_job(job: str) -> dict:
    """Stop a song in the making."""
    return call(f"/jobs/{urllib.parse.quote(job)}/cancel", {})


@mcp.tool()
def list_takes(workspace: str = "", query: str = "", limit: int = 20, offset: int = 0) -> dict:
    """The takes in the Librarian, newest first; optionally one workspace's, or those whose title or note holds a word."""
    q = {"limit": limit, "offset": offset}
    if workspace:
        q["workspace"] = workspace
    if query:
        q["q"] = query
    return call("/takes?" + urllib.parse.urlencode(q))


@mcp.tool()
def get_take(name: str) -> dict:
    """One take: what it was made with (style, lyrics, score, seeds, adapters), its marks, its workspaces, its audio."""
    out = call(f"/takes/{urllib.parse.quote(name)}")
    if "audio" in out:
        out["listen"] = URL + out["audio"]
    return out


def take_for_preview(name):
    if not name or name.startswith(".") or "/" in name or "\\" in name:
        return {"error": "Use a saved take name from list_takes."}
    return call(f"/takes/{urllib.parse.quote(name, safe='')}")


@mcp.tool()
def take_timing(name: str) -> dict:
    """Read a take's saved lyrics and score, cached lyric timings, and section edit markers.

    Cached timings may be absent. This tool does not start a timing or audio job.
    """
    take = take_for_preview(name)
    if "error" in take:
        return take
    query = urllib.parse.urlencode({"name": name, "cached": "1"})
    timing = call(f"/timing?{query}", prefix="/lab")
    section = call(f"/section/mark?{urllib.parse.urlencode({'name': name})}", prefix="/lab")
    req = take.get("request", {})
    return {"name": name, "seconds": take.get("seconds"), "lyrics": req.get("lyrics"), "abc": req.get("abc"),
            "timing_cached": "rows" in timing, "timing": timing or None, "section_edit": section or None}


@mcp.tool()
def plan_arrangement(name: str, spans: list[tuple[float, float]]) -> dict:
    """Preview an arrangement of a saved take using source start and end times in seconds.

    Supply spans in playback order. Spans can be repeated. Returns their positions before
    crossfades. This tool does not edit the take or write audio.
    """
    if not 1 <= len(spans) <= 64:
        return {"error": "Supply one to sixty-four source spans."}
    take = take_for_preview(name)
    if "error" in take:
        return take
    duration = take.get("seconds")
    if not isinstance(duration, (int, float)) or duration <= 0:
        return {"error": "The take has no known duration."}
    cursor = 0.0
    timeline = []
    for start, end in spans:
        if not 0 <= start < end <= duration or end - start < 0.5:
            return {"error": "Each span must be within the take and at least half a second long."}
        next_cursor = cursor + (end - start)
        timeline.append({"source": [start, end], "output": [round(cursor, 3), round(next_cursor, 3)]})
        cursor = next_cursor
    if cursor < 1.0:
        return {"error": "The arrangement must be at least one second before crossfades."}
    return {"name": name, "timeline": timeline, "seconds_before_crossfades": round(cursor, 3)}


@mcp.tool()
def mark_take(name: str, rating: int | None = None, favorite: bool | None = None, note: str | None = None) -> dict:
    """Mark a take: rating 1 (like), -1 (dislike), 0 (neither); favourite or not; a note (empty removes it)."""
    body = {k: v for k, v in (("rating", rating), ("favorite", favorite), ("note", note)) if v is not None}
    return call(f"/takes/{urllib.parse.quote(name)}/marks", body)


@mcp.tool()
def list_workspaces() -> dict:
    """The Librarian's workspaces and how many takes each holds."""
    return call("/workspaces")


@mcp.tool()
def file_takes(workspace: str, names: list[str], op: str = "add", from_workspace: str = "") -> dict:
    """Put takes into a workspace (op add), take them out (remove), or move them there from another (move)."""
    body = {"op": op, "names": names}
    if op == "move":
        body["from"] = from_workspace
    return call(f"/workspaces/{urllib.parse.quote(workspace)}", body)


@mcp.tool()
def export_reaper(name: str) -> dict:
    """The take as a REAPER project (the mix, its stems, the lyrics and sections when timed), packed as a ZIP; returns
    where to download it."""
    out = call(f"/takes/{urllib.parse.quote(name)}/reaper", {}, timeout=900)
    if out.get("url"):
        out["download"] = URL + out["url"]
    return out


@mcp.tool()
def draw_artwork(name: str, again: bool = False, wait: bool = True) -> dict:
    """Draw a take's artwork (HERESY 1120): a small model writes a picture prompt from the take's style and lyrics, Qwen-Image
    paints it (a 1024 px JPEG, about two minutes on an RTX 3090). again: a new one even when it has one. With wait,
    returns what was drawn (the prompt, the seed) and where to see it."""
    first = call(f"/takes/{urllib.parse.quote(name)}/artwork", {"again": again}, timeout=60)
    t0 = time.time()
    while wait and first.get("status") in ("queued", "running") and time.time() - t0 < 600:
        time.sleep(4)
        first = call(f"/takes/{urllib.parse.quote(name)}/artwork", {}, timeout=60)
    if first.get("artwork") and not first.get("status"):
        first["see"] = URL + first["artwork"]
    return first


@mcp.tool()
def refine_take(name: str, step: str, options: dict | None = None, wait: bool = True) -> dict:
    """A step of the Refiner on a take (HERESY 1144). step: stems ({mode: vocals | four}), debuzz ({strength 0.1–1}),
    remaster ({preset, lufs, hz432, source: "derived/stems-…"}), upscale ({mode: subtle | normal | high | extreme,
    variants 1 | 2}), lyrics-check. With wait, returns when nothing of that step runs on the take any more, with the
    take's tree (every branch and its files, each with a url)."""
    out = call(f"/takes/{urllib.parse.quote(name)}/{step}", options or {}, timeout=120)
    t0 = time.time()
    while wait and time.time() - t0 < 3600:
        tree = call(f"/takes/{urllib.parse.quote(name)}/derived")
        running = [j for j in tree.get("running", []) if str(j.get("key", "")).startswith(step.split("-")[0])]
        if not running and (step != "lyrics-check" or not out.get("status")):
            return {"started": out, "tree": tree}
        if step == "lyrics-check" and out.get("status"):
            time.sleep(4)
            out = call(f"/takes/{urllib.parse.quote(name)}/{step}", {}, timeout=120)
            continue
        time.sleep(5)
    return out


@mcp.tool()
def save_stem_mix(name: str, stem_set: str, label: str, gain_db: dict[str, float] | None = None,
                  pan: dict[str, float] | None = None, mute: dict[str, bool] | None = None,
                  base_mix: str = "") -> dict:
    """Save gain, pan, and mute changes as a new named mix in the Refiner.

    Use an existing stem set from refine_take or the Refiner. Each control maps strip names
    to values. Gain is in dB (-60 to 12), and pan goes from -1 (left) to 1 (right).
    By default the mix starts from the working mix, or from defaults if there is none.
    Supply base_mix to start from an existing named mix. No audio is rendered.
    """
    if not name or name.startswith(".") or any(c in name for c in "/\\"):
        return {"error": "Use a saved take name from list_takes."}
    prefix, _, stem_folder = stem_set.partition("/")
    if prefix != "derived" or not stem_folder or stem_folder.startswith(".") or any(c in stem_folder for c in "/\\"):
        return {"error": "Use a saved stem set such as derived/stems-four."}
    label = label.strip()
    if not label or not label.isprintable() or len(label) > 65 or any(c in label for c in "/\\"):   # empty: the lab would save «(hex)» and this said «not confirmed»
        return {"error": "Supply a mix label of 1 to 65 characters without slashes or control characters."}

    changes = {"gain_db": gain_db or {}, "pan": pan or {}, "mute": mute or {}}
    stems = {stem for values in changes.values() for stem in values}
    if not stems:
        return {"error": "Supply at least one gain, pan, or mute change."}
    if any(not -60 <= value <= 12 for value in changes["gain_db"].values()):
        return {"error": "Gain must be between -60 and 12 dB."}
    if any(not -1 <= value <= 1 for value in changes["pan"].values()):
        return {"error": "Pan must be between -1 and 1."}

    target = {"name": name, "set": stem_set}
    query = urllib.parse.urlencode(target)
    info = call(f"/daw/set?{query}", prefix="/lab")
    if "error" in info:
        return info
    available = {strip["name"] for strip in info["strips"]}
    if info.get("rest"):
        available.add(info["rest"])
    if not stems <= available:
        return {"error": "Some strips are not in this stem set.", "available_strips": sorted(available)}

    mixes = call(f"/daw/mixes?{query}", prefix="/lab")
    if "error" in mixes:
        return mixes
    if mixes.get("broken"):
        return {"error": "Studio could not read the saved mixes."}
    base = mixes.get("working")
    if base_mix:
        base = next((mix for mix in mixes.get("named", []) if mix["name"] == base_mix), None)
        if base is None:
            return {"error": "The requested base mix was not found."}
    state = deepcopy(base["state"]) if base else {}
    strips = state.setdefault("strips", {})
    for control, values in changes.items():
        for stem, value in values.items():
            strips.setdefault(stem, {})[control] = value

    # The endpoint replaces a matching name. Give each copy its own name.
    saved_name = f"{label} ({uuid4().hex[:12]})"
    result = call("/daw/mixes", dict(target, save_as=saved_name, state=state), prefix="/lab")
    if "error" in result:
        return result
    if not any(mix.get("name") == saved_name for mix in result.get("named", [])):
        return {"error": "Studio did not confirm the new named mix."}
    return {"name": name, "stem_set": stem_set, "mix": saved_name, "changed_strips": sorted(stems)}


@mcp.tool()
def studio_health() -> dict:
    """Whether the studio answers, whether it is busy, and which GPUs it may use now (the guard's verdict)."""
    return call("/health")


if __name__ == "__main__":
    mcp.run()
