"""HERESY 3515 (Viktor 26.12.2026, after Google Flow Music's and Suno's clips: «looks as cards with a picture»): the Videographer's ready looks. A look is
a place, its colours and how the clip moves through the song: the three fields of «The look of the clip» the Writer and the Artist read, never who is
in it. Each is ONE place (video.js settingLine drops a setting that lists several under «One place per frame»), said plainly, without the word for
what it is not: a picture model draws what it reads. Under 75 words a look: MiniMax H3 reads 512 tokens of a shot's prompt.

Until the Artist has painted a look (lab/worlds_paint.py, on a card) its picture is a plain drawing of the place in its own colours, worlds/ID.svg; a
painted one is worlds/ID.jpg, with the day it was kept in worlds/tried.json."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent / "worlds"
KEYS = ("setting", "palette", "notes")                   # the fields a look fills; «characters» is never its own

WORLDS = {
    "stage": ("Stage", "an empty old theatre stage with worn boards, a dark red curtain and dust in the beam of one warm spotlight",
              "deep red, black and brass, one warm key light from above, soft falloff",
              "slow and close, the camera stays near the singer, the dark hall is only felt"),
    "roof": ("Roof", "a flat city rooftop at dawn with a brick parapet, old chimneys and low houses to the horizon",
             "pale peach sky, cool blue shadows, soft low sun from one side",
             "wide and airy, wind in hair and cloth, the light grows from shot to shot"),
    "shore": ("Shore", "a wide empty sandy shore at low tide, wet sand that mirrors the sky, long grey waves",
              "silver, sand and slate blue, soft overcast light",
              "steady horizon, long walking shots, footprints, hands, the sea behind"),
    "rain": ("Rain", "a narrow cobbled street of an old town in steady daytime rain, plaster walls, wooden doors, water running along the stones",
             "wet grey stone, ochre and muted green, plain soft daylight",
             "drops, hems and faces up close, sky in the puddles, a slow follow behind the walker"),
    "field": ("Field", "a ripe wheat field on low hills with a dirt track and one lone tree",
              "gold, straw and faded blue, late sun from behind, light haze",
              "hands over the ears of wheat, backlit faces, a slow drift with the wind"),
    "desert": ("Desert", "a stone desert with a dry riverbed, pale cliffs and one acacia",
               "sand, bone white and rust, hard morning sun, long clean shadows",
               "a small figure in a large land, still wide frames against close cloth, dust and eyes"),
    "court": ("Courtyard", "an old stone courtyard with an olive tree, a well, worn steps and a blue wooden door",
              "limestone cream, olive green and faded blue, dappled sun through leaves",
              "quiet and human, light moving on the wall, hands, bread, a chair, a glance"),
    "train": ("By train", "a window seat in an old railway carriage with wooden benches, fields and villages passing outside",
              "honey wood and dusty green, soft side light that flickers with passing trees",
              "the camera sits with the traveller, reflections in the glass, the land moves and the face is still"),
    "kitchen": ("Kitchen", "a small lived-in kitchen at first light with a wooden table, an enamel kettle and a thin curtain at the window",
                "warm white, butter yellow and pale blue, soft window light",
                "small true gestures, close and patient, steam, hands, a cup, an empty chair"),
    "bench": ("Workshop", "a carpenter's workshop with a long bench, hand tools on the wall, shavings on the floor and a dusty window",
              "amber wood and iron grey, one shaft of daylight, dust in the air",
              "hands and tools, the thing being made grows from shot to shot, the face in half light"),
    "snow": ("Snow", "a still pine forest under fresh snow with a narrow path and a wooden footbridge",
             "white and pine green, one warm red in the clothes, soft even winter light",
             "breath in the cold air, slow steps, wide silence against close faces"),
    "plain": ("Plain backdrop", "a photographer's studio with one plain warm grey backdrop and a bare floor",
              "warm grey, skin tones and one dark garment, large soft light from the left",
              "the singer alone, portrait close-ups and a few full figures, pose and framing carry the rhythm"),
}


def words(wid):
    return dict(zip(KEYS, WORLDS[wid][1:]))


def holds(wid, look):
    """Whether the look's three fields are still this ready look's own words."""
    say = lambda t: " ".join(str(t or "").split())   # noqa: E731
    return wid in WORLDS and all(say((look or {}).get(k)) == v for k, v in words(wid).items())


def tried():
    try:
        return json.loads((HERE / "tried.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def picture(wid):
    """The look's picture: the Artist's when there is one, else the drawing."""
    if wid not in WORLDS:
        raise ValueError("no such ready look")
    jpg = HERE / (wid + ".jpg")
    return jpg if jpg.is_file() else HERE / (wid + ".svg")


def listing():
    done = tried()
    out = []
    for wid, w in WORLDS.items():
        p = picture(wid)
        st = p.stat() if p.is_file() else None
        out.append(dict({"id": wid, "name": w[0], "picture": p.suffix.lstrip(".") if st else "", "key": int(st.st_mtime) if st else 0, "tried": done.get(wid) or ""}, **words(wid)))
    return {"worlds": out}
