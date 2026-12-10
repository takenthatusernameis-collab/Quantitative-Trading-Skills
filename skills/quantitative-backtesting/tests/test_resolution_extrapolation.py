#!/usr/bin/env python3
"""Regression tests for the §8.1 resolution-floor extrapolation.

Session 226 shipped ``--extrapolate`` in
``scripts/measure_resolution_vs_sample_size.py`` and the dated artifact
``results/resolution_floor/extrapolation_20261210.json`` under the locked
pre-registration ``METHODOLOGICAL_PREREGISTRATION_RESOLUTION_FLOOR_EXTRAPOLATION.md``,
but with no tests of its own. These tests pin the locked behaviour so the
published crossing numbers cannot drift silently:

  * the locked form ``mde(T) = a + c / sqrt(T)``, the 30% accuracy
    tolerance, the accuracy-check sub-ranges, and the framework's own
    plausibility bounds (2.0 Sharpe / 0.10 alpha) are unchanged;
  * the least-squares fit recovers a known (a, c) exactly, and degenerate
    inputs report no fit rather than inventing one;
  * the crossing rule: no crossing when the fitted asymptote is at or
    beyond the bound, none when the decay coefficient is non-positive,
    otherwise ``ceil((c / (bound - a))**2)``;
  * draws whose criterion could not be priced (``sharpe_status`` /
    ``alpha_status`` not "resolvable") carry placeholder floors and are
    excluded per criterion, as the pre-registration locks — a rung with no
    priced draw is reported excluded, never fitted;
  * the accuracy check predicts held-out rungs on data that follows the
    locked form, and reports failure honestly on data that does not;
  * the committed ladder + code reproduce the committed artifact exactly,
    and the artifact's headline crossings stay where they were published;
  * artifact provenance names the ladder by its repository-relative path,
    not an absolute runner path.

The synthetic rows here are arithmetic fixtures for the fit, nothing more.
"""

import contextlib
import io
import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from measure_resolution_vs_sample_size import (  # noqa: E402
    CRITERION_2,
    CRITERION_5,
    DEFAULT_LADDER_PATH,
    EXTRAPOLATION_ACCURACY_CHECKS,
    EXTRAPOLATION_FORM,
    EXTRAPOLATION_TOLERANCE_REL,
    _crossing_bars,
    _extrapolation_fit,
    extrapolate_ladder,
    extrapolation_artifact,
    print_extrapolation,
)
from walk_forward import (  # noqa: E402
    PLAUSIBLE_MAX_ANNUALIZED_ALPHA,
    PLAUSIBLE_MAX_ANNUALIZED_SHARPE,
)

RUNGS = (2500, 5000, 10000, 25000, 50000)
PATH = "out_of_sample"
LADDER_JSON = REPO_ROOT / "results" / "resolution_floor" / "ladder_2500_to_50000_recapture.json"
ARTIFACT_JSON = REPO_ROOT / "results" / "resolution_floor" / "extrapolation_20261210.json"


def _row(bars, sharpe, alpha, sharpe_status="resolvable", alpha_status="resolvable"):
    return {
        "bars": bars,
        "paths": {
            PATH: {
                "min_detectable_sharpe": sharpe,
                "min_detectable_alpha": alpha,
                "sharpe_status": sharpe_status,
                "alpha_status": alpha_status,
            }
        },
    }


def _perfect_rows(a_sharpe=0.5, c_sharpe=60.0, a_alpha=0.02, c_alpha=4.0):
    """Rows whose medians follow the locked form exactly at every rung."""
    return [
        _row(
            bars,
            a_sharpe + c_sharpe / math.sqrt(bars),
            a_alpha + c_alpha / math.sqrt(bars),
        )
        for bars in RUNGS
    ]


def test_locked_constants_and_framework_bounds_are_unchanged():
    assert EXTRAPOLATION_FORM == "mde(T) = a + c / sqrt(T)"
    assert EXTRAPOLATION_TOLERANCE_REL == 0.30
    assert EXTRAPOLATION_ACCURACY_CHECKS == (
        {"fit_rungs": (2500, 5000, 10000), "predict_rungs": (25000, 50000)},
        {"fit_rungs": (2500, 5000, 10000, 25000), "predict_rungs": (50000,)},
    )
    assert PLAUSIBLE_MAX_ANNUALIZED_SHARPE == 2.0
    assert PLAUSIBLE_MAX_ANNUALIZED_ALPHA == 0.10

    block = extrapolate_ladder(_perfect_rows())[PATH]
    assert block[CRITERION_2]["bound"] == PLAUSIBLE_MAX_ANNUALIZED_SHARPE
    assert block[CRITERION_5]["bound"] == PLAUSIBLE_MAX_ANNUALIZED_ALPHA
    assert block[CRITERION_2]["form"] == EXTRAPOLATION_FORM


def test_fit_recovers_a_known_asymptote_and_decay_exactly():
    rungs = list(RUNGS)
    values = [0.5 + 60.0 / math.sqrt(t) for t in rungs]
    a, c = _extrapolation_fit(rungs, values)
    assert abs(a - 0.5) < 1e-9
    assert abs(c - 60.0) < 1e-9

    # Degenerate inputs report no fit instead of inventing one.
    assert _extrapolation_fit([2500], [1.7]) == (None, None)
    assert _extrapolation_fit([2500, 2500], [1.7, 1.8]) == (None, None)
    assert _extrapolation_fit([], []) == (None, None)


def test_crossing_rule_blocks_at_the_bound_and_without_decay():
    bars, reason = _crossing_bars(2.0, 60.0, 2.0)
    assert bars is None and "at or beyond the bound" in reason

    bars, reason = _crossing_bars(0.5, -1.0, 2.0)
    assert bars is None and "non-positive decay" in reason

    bars, reason = _crossing_bars(0.5, 0.0, 2.0)
    assert bars is None and "non-positive decay" in reason

    bars, reason = _crossing_bars(None, None, 2.0)
    assert bars is None and reason == "no fit"

    # ceil((60 / (2.0 - 0.5)) ** 2) == ceil(1600.0)
    bars, reason = _crossing_bars(0.5, 60.0, 2.0)
    assert bars == 1600 and reason is None

    bars, _ = _crossing_bars(0.5, 61.0, 2.0)
    assert bars == math.ceil((61.0 / 1.5) ** 2)


def test_unpriceable_draws_are_excluded_per_criterion():
    """Placeholder floors never enter a fit (locked exclusion rule)."""
    rows = _perfect_rows()
    # One draw at 2500 bars whose Sharpe could not be priced carries an
    # extreme placeholder; it must not move the median or the fit. Its
    # alpha IS priced, under the same form, and stays in criterion 5.
    rows.append(_row(2500, 999.0, 0.02 + 4.0 / math.sqrt(2500),
                       sharpe_status="not_resolvable"))
    out = extrapolate_ladder(rows)[PATH]

    sharpe = out[CRITERION_2]
    assert sharpe["per_rung"]["2500"]["draws"] == 1
    assert abs(sharpe["fit"]["a"] - 0.5) < 1e-9
    assert abs(sharpe["fit"]["c"] - 60.0) < 1e-9

    alpha = out[CRITERION_5]
    assert alpha["per_rung"]["2500"]["draws"] == 2

    # A rung where no alpha draw is priced is excluded from criterion 5
    # only; criterion 2 still fits it.
    rows = [
        _row(bars, 0.5 + 60.0 / math.sqrt(bars), 0.02 + 4.0 / math.sqrt(bars),
             alpha_status="not_resolvable" if bars == 50000 else "resolvable")
        for bars in RUNGS
    ]
    out = extrapolate_ladder(rows)[PATH]
    assert out[CRITERION_5]["excluded_rungs"] == [50000]
    assert out[CRITERION_5]["fitted_rungs"] == [2500, 5000, 10000, 25000]
    assert out[CRITERION_2]["excluded_rungs"] == []
    assert out[CRITERION_2]["fitted_rungs"] == list(RUNGS)

    # Legacy blocks carrying no status at all still count as measured.
    legacy = _perfect_rows()
    for row in legacy:
        row["paths"][PATH].pop("sharpe_status")
        row["paths"][PATH].pop("alpha_status")
    out = extrapolate_ladder(legacy)[PATH]
    assert out[CRITERION_2]["fitted_rungs"] == list(RUNGS)


def test_accuracy_check_passes_on_the_form_and_fails_honestly_off_it():
    out = extrapolate_ladder(_perfect_rows())[PATH]
    for criterion in (CRITERION_2, CRITERION_5):
        block = out[criterion]
        assert block["accurate_within_tolerance"] is True
        assert len(block["accuracy"]) == 3
        for check in block["accuracy"]:
            assert check["relative_error"] < 1e-9
            assert check["tolerance"] == EXTRAPOLATION_TOLERANCE_REL

    # Off-form data: the 50,000-bar rung jumps far above the locked form.
    # The check must report the failure, not absorb it.
    rows = _perfect_rows()
    rows[-1] = _row(50000, 5.0, 0.9)
    out = extrapolate_ladder(rows)[PATH]
    assert out[CRITERION_2]["accurate_within_tolerance"] is False
    assert out[CRITERION_5]["accurate_within_tolerance"] is False


def test_committed_ladder_reproduces_the_committed_artifact():
    """The published numbers are what the shipped code computes today."""
    ladder = json.loads(LADDER_JSON.read_text(encoding="utf-8"))
    artifact = json.loads(ARTIFACT_JSON.read_text(encoding="utf-8"))

    assert extrapolate_ladder(ladder["rows"]) == artifact["extrapolation"]

    # Headline crossings as published by the session-226 artifact. Pinned
    # so a silent change to the fit, the ladder reading, or the bounds
    # fails here instead of rewriting history in the JSON.
    expected_crossings = {
        ("out_of_sample", CRITERION_2): 4897,
        ("out_of_sample", CRITERION_5): 3396,
        ("walk_forward", CRITERION_2): 2431,
        ("walk_forward", CRITERION_5): None,
        ("cpcv", CRITERION_2): 1311,
        ("cpcv", CRITERION_5): 9609,
    }
    for (path, criterion), crossing in expected_crossings.items():
        block = artifact["extrapolation"][path][criterion]
        assert block["crossing_bars"] == crossing, (path, criterion)
        assert block["fitted_rungs"] == list(RUNGS)
        assert block["excluded_rungs"] == []
        assert block["largest_measured_rung"] == 50000
        lo, hi = block["crossing_band_lower_bars"], block["crossing_band_upper_bars"]
        assert lo is None or hi is None or lo <= hi

    # The one point fit with no crossing: report the reason, keep the bands.
    wf_alpha = artifact["extrapolation"]["walk_forward"][CRITERION_5]
    assert "non-positive decay" in wf_alpha["crossing_reason"]

    # Accuracy failures are part of the published record, not hidden:
    # criterion 5 on out-of-sample and CPCV missed its held-out rungs.
    assert artifact["extrapolation"]["out_of_sample"][CRITERION_5][
        "accurate_within_tolerance"] is False
    assert artifact["extrapolation"]["cpcv"][CRITERION_5][
        "accurate_within_tolerance"] is False
    assert artifact["extrapolation"]["cpcv"][CRITERION_2][
        "accurate_within_tolerance"] is True


def test_provenance_names_the_ladder_repo_relatively():
    artifact = extrapolation_artifact([], ladder_path=DEFAULT_LADDER_PATH)
    assert artifact["provenance"]["ladder"] == (
        "results/resolution_floor/ladder_2500_to_50000_recapture.json"
    )
    assert not Path(artifact["provenance"]["ladder"]).is_absolute()


def test_print_extrapolation_renders_the_required_sample_size_table():
    artifact = {
        "provenance": {"ladder": "results/resolution_floor/ladder_2500_to_50000_recapture.json"},
        "extrapolation": extrapolate_ladder(_perfect_rows()),
    }
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        print_extrapolation(artifact)
    text = buffer.getvalue()
    assert "Required-sample-size table" in text
    assert "1600 bars (crossing estimate)" in text


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(
        (n, f) for n, f in globals().items()
        if n.startswith("test_") and callable(f)
    ):
        try:
            fn()
        except AssertionError as exc:
            failures += 1
            print(f"FAIL {name}: {exc}")
        else:
            print(f"PASS {name}")
    sys.exit(1 if failures else 0)
