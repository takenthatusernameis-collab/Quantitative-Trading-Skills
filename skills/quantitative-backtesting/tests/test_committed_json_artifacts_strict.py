#!/usr/bin/env python3
"""Every committed JSON artifact under the skill must be strict JSON.

Historical result artifacts once carried the non-standard ``Infinity`` and
``NaN`` tokens emitted by ``json.dump``'s default ``allow_nan=True``:
``tail_ratio: Infinity`` in ``metrics.json`` / ``tear_sheet_summary.json``
and ``"skewness": NaN`` / ``"kurtosis": NaN`` in regime blocks of
``walk_forward_summary.json``. Strict parsers (``parse_constant`` rejection,
most non-Python JSON consumers) cannot read those files at all.

The current producers never emit them: ``performance.generate_report`` and
``reporting`` map non-finite floats to ``null`` on disk
(``performance._json_safe``), and ``regime_detection.compute_regime_performance``
defines degenerate (constant / too-few-observation) skewness and kurtosis as
``0.0``. The committed artifacts were repaired to exactly those conventions
-- token-only changes, no finite value touched, no walk re-run -- and this
guard keeps the whole committed corpus strict so a regression cannot sneak
back in via a newly committed artifact.

Run with:
    python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py
"""

import json
import math
import sys
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent


def _reject_constant(constant):
    raise AssertionError(f"non-strict JSON constant emitted: {constant}")


def _committed_json_files():
    return sorted(SKILLS_DIR.rglob("*.json"))


def _walk(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key, value
            yield from _walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk(value)


def test_all_committed_json_strict_parse():
    files = _committed_json_files()
    assert len(files) > 100, f"expected a substantial committed corpus, found {len(files)}"
    for path in files:
        raw = path.read_text()
        assert "Infinity" not in raw, f"{path}: contains the Infinity token"
        assert "NaN" not in raw, f"{path}: contains the NaN token"
        json.loads(raw, parse_constant=_reject_constant)


def test_all_committed_json_values_finite():
    for path in _committed_json_files():
        data = json.loads(path.read_text(), parse_constant=_reject_constant)
        for key, value in _walk(data):
            if isinstance(value, float):
                assert math.isfinite(value), f"{path}: {key}={value!r} is not finite"


def test_repaired_field_conventions_hold():
    saw_null_tail_ratio = False
    saw_degenerate_regime_moment = False
    for path in _committed_json_files():
        data = json.loads(path.read_text(), parse_constant=_reject_constant)
        for key, value in _walk(data):
            if key == "tail_ratio":
                if value is None:
                    saw_null_tail_ratio = True
                else:
                    assert isinstance(value, (int, float)) and math.isfinite(value), (
                        f"{path}: tail_ratio={value!r}, expected finite or null"
                    )
            if key in ("skewness", "kurtosis") and isinstance(value, float):
                assert math.isfinite(value), f"{path}: {key}={value!r} is not finite"
                if value == 0.0:
                    saw_degenerate_regime_moment = True
    assert saw_null_tail_ratio, "corpus no longer exercises the null tail_ratio repair"
    assert saw_degenerate_regime_moment, "corpus no longer exercises the 0.0 regime-moment repair"


TEST_REGISTRY = [
    ("all_committed_json_strict_parse", test_all_committed_json_strict_parse),
    ("all_committed_json_values_finite", test_all_committed_json_values_finite),
    ("repaired_field_conventions_hold", test_repaired_field_conventions_hold),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
