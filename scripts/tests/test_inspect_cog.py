import json
import subprocess
import sys
from pathlib import Path


def test_inspect_cog_without_raster_returns_not_configured():
    repo = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, str(repo / "scripts" / "inspect_cog.py")],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["status"] == "not_configured"
    assert payload["count"] == 0
