"""The timing table is what the script derives from the released inputs."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_unit_timing_regenerates_byte_for_byte(tmp_path):
    result = subprocess.run(
        [sys.executable, "analysis/timing/unit_timing.py", "--out-dir", str(tmp_path)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.splitlines()[0] == (
        "Section 5.1 (end of effective day) — 1,143 on time, 578 late, "
        "55 undetermined, 86 retroactive exclusions"
    )
    released = (ROOT / "results" / "timing" / "unit_timing.csv").read_bytes()
    assert (tmp_path / "unit_timing.csv").read_bytes() == released
