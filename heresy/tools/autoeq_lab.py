"""HERESY 3476: a lab of the tree on a free port over the mock's outputs, for check-autoeq.mjs: autoeq_lab.py OUTPUTS USERDIR ENGINE_URL, prints its port"""
import importlib.util, sys
from http.server import ThreadingHTTPServer
from pathlib import Path
HERE = Path(__file__).resolve().parents[2] / "lab"
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec); spec.loader.exec_module(lab)
out, user = Path(sys.argv[1]), Path(sys.argv[2]); user.mkdir(parents=True, exist_ok=True)
lab.OUTPUTS, lab.CACHE, lab.KIT = out, user / "cache", user
lab.config_dir = lambda: user
lab.ENGINE_URL = sys.argv[3].rstrip("/")
srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
print("PORT", srv.server_address[1], flush=True)
srv.serve_forever()
