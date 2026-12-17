import os
import subprocess
import sys
from pathlib import Path

import pytest


EXAMPLES = Path(__file__).parents[1] / "examples" / "basics"


@pytest.mark.parametrize(
    ("script", "backend"),
    [
        ("building.py", None),
        ("wall_openings.py", "compas_occ"),
    ],
)
def test_basic_example_runs_headless(script, backend):
    if backend:
        pytest.importorskip(backend)
    result = subprocess.run(
        [sys.executable, str(EXAMPLES / script), "--no-viewer"],
        capture_output=True,
        check=False,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout
