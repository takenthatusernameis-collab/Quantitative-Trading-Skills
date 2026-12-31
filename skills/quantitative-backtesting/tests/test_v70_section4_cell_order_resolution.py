import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULTS = (
    ROOT
    / "skills"
    / "quantitative-backtesting"
    / "results"
    / "v69_dsr_expected_max_diagnostic.json"
)
RESOLUTION_NOTE = ROOT / "V70_SECTION4_RESOLUTION.md"
PINNED_SHA256 = "6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4"
EXPECTED_CELLS = [
    (0, 250, 5, 2000),
    (1, 250, 20, 2000),
    (2, 250, 100, 2000),
    (3, 250, 1000, 500),
    (4, 500, 5, 2000),
    (5, 500, 20, 2000),
    (6, 500, 100, 2000),
    (7, 500, 1000, 500),
    (8, 1000, 5, 2000),
    (9, 1000, 20, 2000),
    (10, 1000, 100, 2000),
    (11, 1000, 1000, 500),
    (12, 2500, 5, 2000),
    (13, 2500, 20, 2000),
    (14, 2500, 100, 2000),
    (15, 2500, 1000, 500),
]


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_v69_results_json_pinned_hash():
    assert _sha256(RESULTS) == PINNED_SHA256


def test_v69_cell_order_is_ascending():
    record = json.loads(RESULTS.read_text())
    assert record["design"]["cell_order"] == (
        "T outer ascending (250, 500, 1000, 2500), "
        "N inner ascending (5, 20, 100, 1000)"
    )
    actual = [
        (
            c["cell_index"],
            c["t_observations"],
            c["n_trials"],
            c["m_replications"],
        )
        for c in record["cells"]
    ]
    assert actual == EXPECTED_CELLS


def test_v70_section4_resolution_notes_frozen_evidence():
    text = RESOLUTION_NOTE.read_text()
    assert "RESOLVED for a V69 reproduction" in text
    assert PINNED_SHA256 in text
    assert "(0, 250, 5, 2000)" in text
    assert "(15, 2500, 1000, 500)" in text