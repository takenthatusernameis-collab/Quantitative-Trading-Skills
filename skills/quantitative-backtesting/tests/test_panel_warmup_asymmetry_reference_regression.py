#!/usr/bin/env python3
"""Guard: panel-warmup asymmetry reference vs its three source measurements.

``references/panel_warmup_asymmetry.md`` formalizes three *different*
warmup measurements that must not be merged into one headline:

- A: ``WARMUP_ASYMMETRY_ANALYSIS.md`` (12/6/6, regime-impact grid) --
  per-family cold/warm return and Sharpe, parsed from that doc and
  re-delted here.
- B: ``PANEL_WARMUP_FAMILY_IMPACT.json`` (24/12/12 and 12/6/6 sweeps) --
  per-window-family ``delta.oos_sharpe_delta``; the sign flips between
  windows are recomputed from the JSON, not transcribed.
- C: ``PANEL_WARMUP_VERIFICATION.md`` -- single CSMOM protocol, Δ Sharpe
  +0.171 with both modes still NOT SUPPORTED.

This test recomputes every headline delta in the reference from those
committed sources and fails if the reference, a source, or the SKILL.md
link drifts. It is a text/JSON pin only: it runs no backtest (the
re-derivation of measurement A lives in
``test_warmup_asymmetry_documented_numbers.py``).
"""
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = REPO_ROOT / "skills" / "quantitative-backtesting"
REFERENCE = SKILL_DIR / "references" / "panel_warmup_asymmetry.md"
SKILL_MD = SKILL_DIR / "SKILL.md"
SOURCE_A = REPO_ROOT / "WARMUP_ASYMMETRY_ANALYSIS.md"
SOURCE_B_JSON = SKILL_DIR / "PANEL_WARMUP_FAMILY_IMPACT.json"
SOURCE_C = SKILL_DIR / "PANEL_WARMUP_VERIFICATION.md"
WALK_FORWARD = SKILL_DIR / "scripts" / "walk_forward.py"

FAMILY_LABELS = {
    "cross_sectional_momentum": "Cross-Sectional Momentum (CSMOM)",
    "dual_momentum": "Dual Momentum (DMOM)",
    "time_series_momentum": "Time-Series Momentum (TSMOM)",
}


def _signed_pct(text):
    return float(text.replace("%", "").replace("+", "").replace(",", ""))


def _source_a_deltas():
    """Parse measurement A cold/warm cells per strategy section, re-delta."""
    text = SOURCE_A.read_text()
    out = {}
    for technical, heading in FAMILY_LABELS.items():
        section = text.split(heading, 1)[1]
        # Stop at the next strategy heading or the first-bar section.
        stop = min(
            (section.find(h) for h in FAMILY_LABELS.values() if h != heading and section.find(h) != -1),
            default=len(section),
        )
        section = section[:stop]
        ret = re.search(
            r"\*\*Total OOS Return\*\* \| \*\*([+-][\d.]+%)\*\* \| \*\*([+-][\d.]+%)\*\*",
            section,
        )
        sr = re.search(
            r"\*\*OOS Sharpe\*\* \| \*\*([+-][\d.]+)\*\* \| \*\*([+-][\d.]+)\*\*",
            section,
        )
        assert ret and sr, f"measurement A cells not found for {technical}"
        cold_ret, warm_ret = _signed_pct(ret.group(1)), _signed_pct(ret.group(2))
        cold_sr, warm_sr = float(sr.group(1)), float(sr.group(2))
        out[technical] = {
            "cold_ret": cold_ret,
            "warm_ret": warm_ret,
            "delta_ret_pp": warm_ret - cold_ret,
            "cold_sr": cold_sr,
            "warm_sr": warm_sr,
            "delta_sr": warm_sr - cold_sr,
        }
    return out


def _fmt_pct(value):
    return f"{value:+.2f}%"


def _fmt_pp(value):
    return f"{value:+.2f} pp"


def test_reference_measurement_a_deltas_match_source_doc():
    reference = REFERENCE.read_text()
    for technical, d in _source_a_deltas().items():
        expected_row = (
            f"| {technical} | {_fmt_pct(d['cold_ret'])} → {_fmt_pct(d['warm_ret'])} "
            f"| {_fmt_pp(d['delta_ret_pp'])} | {d['cold_sr']:+.3f} → {d['warm_sr']:+.3f} "
            f"| {d['delta_sr']:+.3f} |"
        )
        assert expected_row in reference, (
            f"measurement A row for {technical} must match WARMUP_ASYMMETRY_ANALYSIS.md "
            f"(recomputed): {expected_row}"
        )
        # Materiality: every |Δ return| exceeds 10 pp in the source doc.
        assert abs(d["delta_ret_pp"]) > 10.0, (technical, d)


def test_reference_measurement_b_deltas_match_json_and_sign_flips():
    payload = json.loads(SOURCE_B_JSON.read_text())
    reference = REFERENCE.read_text()
    windows = ["train24_test12_step12", "train12_test6_step6"]
    window_labels = {
        "train24_test12_step12": "train24_test12_step12",
        "train12_test6_step6": "train12_test6_step6",
    }
    # Sign of Δ Sharpe per family across windows, computed from the JSON.
    signs = {}
    for window in windows:
        cells = []
        for family in FAMILY_LABELS:
            delta = payload["windows"][window][family]["delta"]["oos_sharpe_delta"]
            if delta is None:
                cells.append("n/a")
                signs.setdefault(family, []).append(None)
            else:
                cells.append(f"{delta:+.4f}")
                signs.setdefault(family, []).append(delta > 0)
        expected_row = f"| {window_labels[window]} | " + " | ".join(cells) + " |"
        assert expected_row in reference, (
            f"measurement B row for {window} must match PANEL_WARMUP_FAMILY_IMPACT.json "
            f"(recomputed): {expected_row}"
        )
    # The documented non-uniformity: CSMOM and TSMOM flip sign between windows.
    for family in ("cross_sectional_momentum", "time_series_momentum"):
        assert signs[family][0] is not None and signs[family][1] is not None
        assert signs[family][0] != signs[family][1], (
            f"{family} Δ Sharpe must flip sign between windows: {signs[family]}"
        )
    # DMOM cold-start is n/a in the 12/6/6 window of measurement B.
    assert payload["windows"]["train12_test6_step6"]["dual_momentum"][
        "cold_start_default"
    ]["oos_sharpe"] is None
    assert "| n/a |" in reference


def test_reference_measurement_c_delta_matches_verification_doc():
    source = SOURCE_C.read_text()
    match = re.search(r"OOS Sharpe Ratio \| \*\*([+-][\d.]+)\*\* \| \*\*([+-][\d.]+)\*\*", source)
    assert match, "measurement C Sharpe cells not found"
    # Source C's table lists warmup first, cold second; Δ is warm - cold.
    delta = float(match.group(1)) - float(match.group(2))
    assert f"(Δ {delta:+.3f})" in REFERENCE.read_text(), (
        f"measurement C Δ Sharpe {delta:+.3f} must appear in the reference"
    )


def test_reference_states_default_unchanged_and_report_both_modes():
    reference = REFERENCE.read_text()
    assert "panel_warmup=False" in reference
    assert "Report both modes" in reference
    assert "NOT SUPPORTED" in reference
    # The shipped default itself must not flip as a side effect of the docs.
    assert "panel_warmup: bool = False" in WALK_FORWARD.read_text()


def test_skill_md_links_reference():
    skill = SKILL_MD.read_text()
    assert "`panel_warmup_asymmetry.md`" in skill
    assert "references/panel_warmup_asymmetry.md" in skill
    assert "test_panel_warmup_asymmetry_reference_regression.py" in skill
