"""The Bencao gangmu (本草綱目) test pre-registration is frozen: its bytes must match data/bencao/prereg_freeze.json."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_bencao_prereg_unchanged():
    rec = json.loads((ROOT / "data" / "bencao" / "prereg_freeze.json").read_text(encoding="utf-8"))
    got = hashlib.sha256((ROOT / rec["file"]).read_bytes()).hexdigest()
    assert got == rec["sha256"], f"{rec['file']} changed after its freeze; put deviations in DEVIATIONS.md"
