#!/usr/bin/env python3
"""Ad-hoc wrapper for n_trials diagnostic variants (scratch, not committed).

Usage:
    python3 _diag_wrapper.py <variant> -- <measure_resolution_vs_sample_size.py args>

Variants:
    tsmom   - monkeypatch PARAM_GRID/strategy factory to time_series_momentum
              lookback x allow_short grid (pre-registration 2.2)
    warmup  - monkeypatch _run_validation to pass panel_warmup=True (pre-registration 2.4)
"""
import sys

sys.path.insert(0, "skills/quantitative-backtesting/scripts")
sys.path.insert(0, "skills/quantitative-backtesting/examples")

import measure_resolution_vs_sample_size as m  # noqa: E402

variant = sys.argv[1]
measure_args = sys.argv[2:]

if variant == "tsmom":
    m.PARAM_GRID = {"lookback": [20, 60, 120], "allow_short": [True, False]}
    m._STRATEGY_FACTORY = m._make_strategy_factory("time_series_momentum")
elif variant == "warmup":
    _orig = m._run_validation

    def _patched(data, benchmarks, **kwargs):
        kwargs["panel_warmup"] = True
        return _orig(data, benchmarks, **kwargs)

    m._run_validation = _patched
else:
    raise SystemExit(f"unknown variant: {variant}")

raise SystemExit(m.main(measure_args))
