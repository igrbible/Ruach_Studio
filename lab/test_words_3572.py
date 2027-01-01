"""HERESY 3572 (the audit of 28.12.2026, A-41, A-83, A-84, A-89): the page's words, read out of its sources by heresy/tools/check-words.mjs: every sentence
the page says has its line in the twelve catalogs, and a number agrees with the word after it in every language. Skipped where there is no Node or no kitchen
(a release has no heresy/tools).    .venv/bin/python lab/test_words_3572.py"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
tool, page = KIT / "heresy" / "tools" / "check-words.mjs", KIT / "build" / "tools" / "console"
node = shutil.which("node") or next(iter(sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")), reverse=True)), None)
if not node or not tool.is_file() or not (page / "heresy-count.js").is_file():
    print("skipped: " + ("no Node here" if not node else "no heresy/tools/check-words.mjs here" if not tool.is_file() else "no page sources here"))
    sys.exit(0)
r = subprocess.run([node, str(tool), str(page)], timeout=300)
sys.exit(r.returncode)
