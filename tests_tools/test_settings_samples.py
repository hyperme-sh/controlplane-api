from pathlib import Path
import re
import subprocess


def test_settings_samples_contain_no_cache_or_broker_configuration():
    root = Path(__file__).resolve().parents[1]
    tracked_files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    forbidden = re.compile(r"\b(?:redis|celery)(?:\b|_)", re.IGNORECASE)
    for filename in tracked_files.decode().split("\0"):
        path = root / filename
        parts = [part.lower() for part in Path(filename).parts]
        if filename and any(
            part.startswith(".env") or re.search(r"(?:^|[._-])(?:sample|example)(?:$|[._-])", part)
            for part in parts
        ):
            assert not forbidden.search(path.read_text(encoding="utf-8")), filename
