import subprocess
import sys
from pathlib import Path

import pytest


EXAMPLES = Path(__file__).parents[1] / "scripts" / "sectioning"


@pytest.mark.parametrize(
    ("script", "requires_brep"),
    [
        ("mesh_sections_and_clips.py", False),
        ("brep_sections_and_clips.py", True),
    ],
)
def test_section_example_runs_headless(script, requires_brep, request):
    if requires_brep:
        request.getfixturevalue("require_brep")
    result = subprocess.run(
        [sys.executable, str(EXAMPLES / script), "--no-viewer"],
        capture_output=True,
        check=False,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout
