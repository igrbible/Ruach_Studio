"""HERESY 3456 (the audit of 16.12.2026): a take deleted twice the same day lies in the trash as n and n~2 (3433). Emptying the first copy must
keep the marks the second still holds (gone_for_good / forget_takes), and the trash list shows n~2 with n's marks.   python3 lab/test_trash_copies_3456.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collection as C  # noqa: E402


def _take(out):
    d = out / "n"
    d.mkdir()
    (d / "meta.json").write_text('{"title": "N", "seconds": 10}', encoding="utf-8")


def main(tmp_path):
    kit, out, cfg = tmp_path, tmp_path / "outputs", tmp_path / "user"
    out.mkdir()
    cfg.mkdir()
    d = C.load(cfg)
    d["ratings"]["n"], d["notes"]["n"], d["workspaces"]["W"] = 1, "keep", ["n"]
    C.save(cfg, d)
    _take(out); C.trash_move(kit, out, ["n"], cfg)
    _take(out); C.trash_move(kit, out, ["n"], cfg)
    items = C.trash_list(kit, cfg)["items"]
    assert sorted(i["name"] for i in items) == ["n", "n~2"]
    assert all(i["rating"] == 1 and i["note"] == "keep" for i in items)
    assert C.trashed(out) == {"n"} and C.trash_names(kit) == {"n"}
    C.trash_empty(kit, items=[i for i in items if i["name"] == "n"], config_dir=cfg)
    m = C.load(cfg)
    assert m["ratings"].get("n") == 1 and m["notes"].get("n") == "keep"
    C.trash_empty(kit, config_dir=cfg)                 # the last copy gone: now its marks go
    m = C.load(cfg)
    assert "n" not in m["ratings"] and "n" not in m["notes"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        main(Path(t))
    print("test_trash_copies_3456: ok")
