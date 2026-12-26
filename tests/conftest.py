import os
import sys
from pathlib import Path

import pytest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "winter_runner"))


@pytest.fixture(autouse=True)
def isolated_record(monkeypatch, tmp_path):
    import storage

    monkeypatch.setattr(storage, "RECORD_FILE", tmp_path / "record.json")
