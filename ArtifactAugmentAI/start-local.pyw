"""Start ArtifactAugment AI on this Windows desktop without a terminal window."""
from __future__ import annotations

import os
import sys
import threading
import traceback
import webbrowser
import json
from pathlib import Path
from urllib.request import urlopen


PROJECT_ROOT = Path(__file__).resolve().parent
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "server.log"
PORT = 5001
URL = f"http://127.0.0.1:{PORT}/"
HEALTH_URL = f"http://127.0.0.1:{PORT}/api/health"

os.chdir(PROJECT_ROOT)
os.environ["PORT"] = str(PORT)
sys.path.insert(0, str(PROJECT_ROOT))

log_stream = LOG_FILE.open("a", encoding="utf-8", buffering=1)
sys.stdout = log_stream
sys.stderr = log_stream

try:
    try:
        with urlopen(HEALTH_URL, timeout=2) as response:
            health = json.load(response)
        if health.get("application") == "ArtifactAugment AI" and health.get("status") == "ok":
            print(f"ArtifactAugment AI is already running at {URL}")
            webbrowser.open(URL)
            raise SystemExit(0)
    except Exception:
        pass

    from app import app

    print(f"Starting ArtifactAugment AI at {URL}")
    threading.Timer(1.5, lambda: webbrowser.open(URL)).start()
    app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True, use_reloader=False)
except Exception:
    traceback.print_exc()
finally:
    log_stream.flush()
    log_stream.close()
