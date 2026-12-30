"""HERESY 3577 · how a song was made (decoder, sampler, steps) goes beside its model from the take to the listeners' page, by closed lists only: .venv/bin/python lab/test_radio_craft_3577.py"""
import json
import time

import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, check
from test_radio_kit import mp3  # noqa: F401

M = {"model": "RS-FTW-4.6B-v2-BF16"}
made = lambda q, m=None: tuple(rp.craft(dict(M, **(m or {})), q).values())                    # noqa: E731
for q, m, want in [
    ({"vae": "rs-x3-v3.2", "solver": "heun", "steps": 64}, None, ("RS x3 v3.2", "Heun", 64)),
    ({"vae": "rs-x3-v4_70K", "solver": "multistep", "steps": 48}, None, ("RS x3 v4 · 70K", "Multistep", 48)),
    ({"vae": "standard", "solver": "midpoint", "steps": 32}, None, ("Standard", "Midpoint", 32)),
    ({"vae": "rs-256", "solver": "multistep", "steps": 64}, {"decoded_by": {"chain": "RS 256 · U1 165K · D256 60K"}}, ("RS 256 · U1 165K · D256 60K", "Multistep", 64)),
    ({"vae": "rs-256", "solver": "multistep", "steps": 64}, {"decoded_by": {"chain": "somebody/secret/decoder"}}, ("RS 256", "Multistep", 64)),
    ({"vae": "my-own-secret", "solver": "mine", "steps": 64}, None, ("", "", 64)),
    ({"vae": "", "steps": True}, None, ("", "", 0)), ({"vae": None, "steps": "64", "solver": None}, None, ("", "", 0)), ({"steps": 10 ** 9, "solver": ["x"][0]}, None, ("", "", 0)),
    ({"vae": "standard", "solver": "heun", "steps": 64}, {"model": "import"}, ("", "", 0)),
]:
    check(made(q, m) == want, f"{q.get('vae')!r}, {q.get('solver')!r}: {made(q, m)}")
check(tuple(rp.craft(None, None).values()) == ("", "", 0), "a take whose files are broken says nothing")

n = tw.clean_now({"kind": "song", "title": "A", "model": "YuE2-RS-FTW-4.6B-v2", "craft": {"decoder": "RS x3 v3.2" + "x" * 90, "solver": "Heun", "steps": "64", "more": "no"}})
check(set(n["craft"]) == {"decoder", "solver", "steps"} and len(n["craft"]["decoder"]) <= 40 and n["craft"]["steps"] == 64, f"the tower keeps three things and their size ({n['craft']})")
for bad in (None, [], "x", {"steps": "nan"}, {"steps": -5, "decoder": 7}):
    c = tw.clean_now({"kind": "song", "craft": bad})["craft"]
    check(c["steps"] == 0 and isinstance(c["decoder"], str), f"an older Studio's word, or a broken one, breaks nothing ({bad!r})")
print("radio_craft_3577: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED"))
raise SystemExit(bool(FAILED))
