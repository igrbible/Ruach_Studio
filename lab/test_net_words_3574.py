"""HERESY 3574 (the audit of 28.12.2026, A-128): what goes wrong on the way is said in a person's words, not a program's: no «<urlopen error…>», no «url is not
one of its fields». No network is asked.
    .venv/bin/python lab/test_net_words_3574.py"""
import socket
import sys
import tempfile
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm_hosts  # noqa: E402
import updates  # noqa: E402
import winx  # noqa: E402

OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"))


NO_NET = urllib.error.URLError(socket.gaierror(-3, "Temporary failure in name resolution"))
for e, want in ((NO_NET, "on the internet"), (urllib.error.URLError(ConnectionRefusedError(111, "Connection refused")), "Connection refused"), (urllib.error.URLError("unknown url type: x"), "unknown url type"),
                (urllib.error.URLError(TimeoutError("timed out")), "timed out"), (urllib.error.HTTPError("https://x", 503, "Service Unavailable", {}, None), "503"), (ValueError("plain"), "plain")):
    said = winx.said(e)
    check(f"{type(getattr(e, 'reason', e)).__name__}: {said}", want in said and "urlopen" not in said and "Errno" not in said and "<" not in said, said)

with tempfile.TemporaryDirectory() as d:
    real = updates.urllib.request.urlopen

    def gone(*a, **k):
        raise NO_NET
    updates.urllib.request.urlopen = gone
    try:
        (Path(d) / "VERSION").write_text("2.2.3\n")
        st = updates.check(d, Path(d))
    finally:
        updates.urllib.request.urlopen = real
    check("the Updates card without a network", "on the internet" in st["error"] and "urlopen" not in st["error"], st["error"])

for i, x, want in (("vllm", {"url": "ку ку"}, "this is not an address"), ("ollama", {"url": "x" * 400}, "this is not an address"), ("openrouter", {"model": "два слова"}, "this is not a model's name"), ("vllm", {"port": 1}, "is not one of its fields")):
    try:
        llm_hosts._clean(i, x)
        said = "(taken)"
    except ValueError as e:
        said = str(e)
    check(f"{i} {list(x)[0]}: {said[:60]}", want in said, said)

print(f"\ntest_net_words_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
