import json
import sys
from pathlib import Path

KEY = "save-santa-best-v1"
RECORD_FILE = Path(__file__).with_name("record.json")


def load_record():
    try:
        if sys.platform == "emscripten":
            import platform

            value = platform.window.localStorage.getItem(KEY)
        else:
            value = json.loads(RECORD_FILE.read_text(encoding="utf-8")).get("best", 0)
        return max(0, min(999999, int(value or 0)))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0


def save_record(score):
    score = max(0, min(999999, int(score)))
    try:
        if sys.platform == "emscripten":
            import platform

            platform.window.localStorage.setItem(KEY, str(score))
        else:
            temporary = RECORD_FILE.with_suffix(".tmp")
            temporary.write_text(json.dumps({"best": score}), encoding="utf-8")
            temporary.replace(RECORD_FILE)
    except (OSError, ValueError, TypeError, AttributeError):
        pass
