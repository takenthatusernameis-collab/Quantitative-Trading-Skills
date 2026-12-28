"""Regression guard for V68 mechanism decomposition result."""
import json
from pathlib import Path

RESULT = Path("skills/quantitative-backtesting/results/v68_dsr_mechanism_decomposition.json")


def test_v68_result_claim():
    d = json.loads(RESULT.read_text())
    assert d["overall"]["claim"] == "PARTIAL_MECHANISM"
    assert d["overall"]["H1a_sr_bias_at_least_0_25"] is True
    assert d["overall"]["H1b_z_mean_within_0_10"] is True
    assert d["overall"]["H2a_sd_max_below_1"] is True
    assert d["overall"]["H2b_z_sd_within_0_05"] is True
    assert d["overall"]["H4a_n5_theoretical_t_spread_below_0_0001"] is True
    assert d["overall"]["H4b_n5_full_grid_within_4se"] is True
    assert d["overall"]["H4c_n5_validation_within_4se"] is True
    # H3 fails only on degenerate zero-count N=1000 cells.
    false_rows = [r for r in d["overall"]["h3_rows"] if not r["within_4se"]]
    assert len(false_rows) == 4
    assert all(r["n_trials"] == 1000 for r in false_rows)
    assert all(r["simulated_size"] == 0.0 for r in false_rows)
