#!/usr/bin/env python3
"""Genuine-flat prefix sensitivity for the SMA-crossover panel-warmup measurement.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default,
does NOT repin any published number, and does NOT change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

For each protocol it re-runs the committed cold and warm walk-forward analyses,
identifies warm periods whose signal path starts with genuine flatness
(``zero_composition.genuine_flat_bars > 0``), drops the leading zero returns
that correspond to those flat signal bars, and recomputes the protocol-level
early/tail/full decomposition with a date-preserving split (cold leading-zero
count ``W`` minus the dropped prefix ``k``). The cold path and the original warm
path are left untouched.

The pre-registered decision rule is documented in
``PREREGISTRATION_SMA_WARMUP_GENUINE_FLAT_SENSITIVITY.md``. This script only
measures; it does not classify the result as a verdict.

Offline, committed fixtures only. Output is written to
``WARMUP_SMA_WARMUP_FLAT_PREFIX_SENSITIVITY.json`` next to this script's parent
skill directory.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
BASE_SCRIPT = Path(__file__).resolve().parent / "measure_sma_crossover_warmup_periods.py"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_WARMUP_FLAT_PREFIX_SENSITIVITY.json"

MATERIAL_IMPROVE = 0.25
SIGN_FLIP_MIN_IMPROVE = 0.10


def _load_base():
    spec = importlib.util.spec_from_file_location("measure_sma_warmup_base", BASE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_base()


def _nonempty_periods(result):
    return [
        period
        for period in result["periods"]
        if period.get("test_returns") is not None and len(period["test_returns"]) > 0
    ]


def _prefix_length(period) -> int:
    return BASE._leading_zeros(period["test_returns"])


def _decompose_modified(
    cold_result, warm_result, k_by_period, include_series: bool = False
) -> dict:
    """Decompose with each warm period's leading zero returns removed.

    The split for period ``i`` is at ``W_i - k_i``, where ``W_i`` is the cold
    period's leading-zero count. This keeps the early/tail boundary on the same
    dates as the original decomposition: the modified tail equals the original
    tail, and the modified early equals the original early minus the dropped
    prefix.
    """
    cold_periods = _nonempty_periods(cold_result)
    warm_periods = _nonempty_periods(warm_result)
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm period counts differ")

    early_parts, tail_parts, full_parts, cold_tail_parts, alignment_parts = [], [], [], [], []
    leading_zero_bars, dropped_bars = [], []
    for index, (cold_period, warm_period) in enumerate(zip(cold_periods, warm_periods)):
        cold_returns = cold_period["test_returns"]
        warm_returns = warm_period["test_returns"]
        k = int(k_by_period.get(index, 0))
        W = BASE._leading_zeros(cold_returns)
        if k and W < k:
            raise ValueError(f"Period {index}: cold leading zeros W={W} < prefix k={k}")
        warm_modified = warm_returns.iloc[k:] if k else warm_returns
        split = W - k
        early_parts.append(warm_modified.iloc[:split])
        tail_parts.append(warm_modified.iloc[split:])
        full_parts.append(warm_modified)
        cold_tail_parts.append(cold_returns.iloc[W:])
        if W < len(cold_returns):
            alignment_parts.append(
                (cold_returns.iloc[W:] - warm_returns.iloc[W:]).dropna()
            )
        leading_zero_bars.append(int(W))
        dropped_bars.append(int(k))

    early = pd.concat(early_parts).sort_index() if early_parts else pd.Series(dtype=float)
    tail = pd.concat(tail_parts).sort_index() if tail_parts else pd.Series(dtype=float)
    full = pd.concat(full_parts).sort_index() if full_parts else pd.Series(dtype=float)
    cold_tail = (
        pd.concat(cold_tail_parts).sort_index() if cold_tail_parts else pd.Series(dtype=float)
    )
    alignment = pd.concat(alignment_parts) if alignment_parts else pd.Series(dtype=float)
    result = {
        "early": BASE._metrics(early),
        "tail": BASE._metrics(tail),
        "full": BASE._metrics(full),
        "cold_full": BASE._metrics(BASE._pooled_returns(cold_result)),
        "cold_tail": BASE._metrics(cold_tail),
        "early_bars": int(len(early)),
        "early_boundary_bars": int(sum(leading_zero_bars)),
        "tail_bars": int(len(tail)),
        "full_bars": int(len(full)),
        "cold_full_bars": int(len(BASE._pooled_returns(cold_result))),
        "cold_tail_bars": int(len(cold_tail)),
        "leading_zero_bars_per_period": leading_zero_bars,
        "dropped_prefix_bars_per_period": dropped_bars,
        "alignment_max_abs_diff": float(alignment.abs().max()) if len(alignment) else 0.0,
        "alignment_later_diff_sum": float(alignment.sum()) if len(alignment) else 0.0,
        "alignment_later_abs_diff_sum": float(alignment.abs().sum()) if len(alignment) else 0.0,
    }
    if include_series:
        result.update(
            {
                "early_returns": early,
                "tail_returns": tail,
                "full_returns": full,
                "cold_full_returns": BASE._pooled_returns(cold_result),
                "cold_tail_returns": cold_tail,
            }
        )
    return result


def _classify(orig_early_sharpe, mod_early_sharpe, orig_full_sharpe, mod_full_sharpe):
    improvement = mod_early_sharpe - orig_early_sharpe
    if improvement >= MATERIAL_IMPROVE:
        return "FLAT_PREFIX_MATERIAL", (
            f"early-window Sharpe improves by {improvement:.4f} >= 0.25"
        )
    if (
        orig_early_sharpe < 0
        and mod_early_sharpe >= 0
        and improvement >= SIGN_FLIP_MIN_IMPROVE
    ):
        return "FLAT_PREFIX_MATERIAL", (
            f"early-window Sharpe moves from negative to non-negative with "
            f"improvement {improvement:.4f} >= 0.10"
        )
    return "FLAT_PREFIX_NOT_MATERIAL", (
        f"early-window Sharpe improvement {improvement:.4f} is below the "
        f"0.25 material threshold and below the 0.10 sign-flip threshold"
    )


def _sensitivity_for_protocol(cold_result, warm_result, include_series: bool = False) -> dict:
    cold_periods = _nonempty_periods(cold_result)
    warm_periods = _nonempty_periods(warm_result)
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm period counts differ")

    k_by_period = {}
    affected_periods = []
    for index, (cold_period, warm_period) in enumerate(zip(cold_periods, warm_periods)):
        k = _prefix_length(warm_period)
        zc = BASE._zero_composition(warm_period, True)
        is_affected = k > 0 and int(zc.get("genuine_flat_bars") or 0) > 0
        k_by_period[index] = k if is_affected else 0
        if is_affected:
            affected_periods.append(
                {
                    "period_index": index,
                    "test_start": str(warm_period["test_start"].date()),
                    "test_end": str(warm_period["test_end"].date()),
                    "leading_zero_returns": int(k),
                    "signal_leading_zeros": int(zc.get("signal_leading_zeros") or 0),
                    "forced_sma_warmup_bars": int(
                        zc.get("forced_sma_warmup_bars") or 0
                    ),
                    "genuine_flat_bars": int(zc.get("genuine_flat_bars") or 0),
                    "cold_leading_zero_bars": int(BASE._leading_zeros(cold_period["test_returns"])),
                    "original_warm_metrics": BASE._metrics(warm_period["test_returns"]),
                    "modified_warm_metrics": BASE._metrics(
                        warm_period["test_returns"].iloc[k:]
                    ),
                }
            )

    original_decomp = BASE._decomposition(
        cold_result, warm_result, include_series=include_series
    )
    modified_decomp = _decompose_modified(
        cold_result, warm_result, k_by_period, include_series=include_series
    )

    if affected_periods:
        classification, reason = _classify(
            original_decomp["early"]["sharpe"],
            modified_decomp["early"]["sharpe"],
            original_decomp["full"]["sharpe"],
            modified_decomp["full"]["sharpe"],
        )
    else:
        classification, reason = "INSUFFICIENT_DATA", "no warm period with genuine flatness"

    result = {
        "n_periods": len(cold_periods),
        "affected_periods": affected_periods,
        "original_decomposition": {
            "early": original_decomp["early"],
            "tail": original_decomp["tail"],
            "full": original_decomp["full"],
            "cold_full": original_decomp["cold_full"],
            "cold_tail": original_decomp["cold_tail"],
            "early_bars": original_decomp["early_bars"],
            "tail_bars": original_decomp["tail_bars"],
            "full_bars": original_decomp["full"]["n_bars"],
            "cold_full_bars": original_decomp["cold_full"]["n_bars"],
            "cold_tail_bars": original_decomp["cold_tail"]["n_bars"],
            "alignment_max_abs_diff": original_decomp["alignment_max_abs_diff"],
            "alignment_later_diff_sum": original_decomp["alignment_later_diff_sum"],
            "alignment_later_abs_diff_sum": original_decomp["alignment_later_abs_diff_sum"],
            "drop_only": original_decomp["cold_tail"],
            "drop_only_vs_warm_sharpe": (
                original_decomp["full"]["sharpe"] - original_decomp["cold_tail"]["sharpe"]
            ),
            "full_minus_tail_sharpe": (
                original_decomp["full"]["sharpe"] - original_decomp["tail"]["sharpe"]
            ),
        },
        "modified_decomposition": {
            "early": modified_decomp["early"],
            "tail": modified_decomp["tail"],
            "full": modified_decomp["full"],
            "cold_full": modified_decomp["cold_full"],
            "cold_tail": modified_decomp["cold_tail"],
            "early_bars": modified_decomp["early_bars"],
            "early_boundary_bars": modified_decomp["early_boundary_bars"],
            "tail_bars": modified_decomp["tail_bars"],
            "full_bars": modified_decomp["full_bars"],
            "cold_full_bars": modified_decomp["cold_full_bars"],
            "cold_tail_bars": modified_decomp["cold_tail_bars"],
            "leading_zero_bars_per_period": modified_decomp["leading_zero_bars_per_period"],
            "dropped_prefix_bars_per_period": modified_decomp["dropped_prefix_bars_per_period"],
            "alignment_max_abs_diff": modified_decomp["alignment_max_abs_diff"],
            "alignment_later_diff_sum": modified_decomp["alignment_later_diff_sum"],
            "alignment_later_abs_diff_sum": modified_decomp["alignment_later_abs_diff_sum"],
            "drop_only": modified_decomp["cold_tail"],
            "drop_only_vs_warm_sharpe": (
                modified_decomp["full"]["sharpe"] - modified_decomp["cold_tail"]["sharpe"]
            ),
            "full_minus_tail_sharpe": (
                modified_decomp["full"]["sharpe"] - modified_decomp["tail"]["sharpe"]
            ),
        },
        "deltas": {
            "early_total_return": (
                modified_decomp["early"]["total_return"]
                - original_decomp["early"]["total_return"]
            ),
            "early_sharpe": (
                modified_decomp["early"]["sharpe"] - original_decomp["early"]["sharpe"]
            ),
            "full_total_return": (
                modified_decomp["full"]["total_return"]
                - original_decomp["full"]["total_return"]
            ),
            "full_sharpe": (
                modified_decomp["full"]["sharpe"] - original_decomp["full"]["sharpe"]
            ),
            "tail_total_return": (
                modified_decomp["tail"]["total_return"]
                - original_decomp["tail"]["total_return"]
            ),
            "tail_sharpe": (
                modified_decomp["tail"]["sharpe"] - original_decomp["tail"]["sharpe"]
            ),
            "drop_only_vs_warm_sharpe": (
                modified_decomp["full"]["sharpe"] - modified_decomp["cold_tail"]["sharpe"]
            )
            - (
                original_decomp["full"]["sharpe"] - original_decomp["cold_tail"]["sharpe"]
            ),
        },
        "classification": classification,
        "decision_reason": reason,
    }
    if include_series:
        result["series"] = {
            "original": {
                "early": original_decomp["early_returns"],
                "tail": original_decomp["tail_returns"],
                "full": original_decomp["full_returns"],
                "cold_full": original_decomp["cold_full_returns"],
                "cold_tail": original_decomp["cold_tail_returns"],
            },
            "modified": {
                "early": modified_decomp["early_returns"],
                "tail": modified_decomp["tail_returns"],
                "full": modified_decomp["full_returns"],
                "cold_full": modified_decomp["cold_full_returns"],
                "cold_tail": modified_decomp["cold_tail_returns"],
            },
        }
    return result


def build_output(include_series: bool = False) -> dict:
    panel = BASE._build_panel()
    out = {
        "metadata": {
            "description": (
                "Sensitivity of the SMA-crossover warmup early-window Sharpe to "
                "excluding genuine-flat warm signal prefixes."
            ),
            "measurement_only": True,
            "preregistration": "PREREGISTRATION_SMA_WARMUP_GENUINE_FLAT_SENSITIVITY.md",
            "source_measurement": "WARMUP_SMA_CROSSOVER_PERIODS.json",
            "affected_rule": (
                "warm period with zero_composition.genuine_flat_bars > 0 and "
                "signal_leading_zeros > 0; prefix k = leading zero returns; "
                "modified warm series = warm[k:], split at W - k where W is the "
                "cold period's leading-zero count"
            ),
            "decision_rule": {
                "primary_metric": "protocol-level pooled early-window Sharpe (warm)",
                "material_threshold": MATERIAL_IMPROVE,
                "sign_flip_min_improvement": SIGN_FLIP_MIN_IMPROVE,
                "classification": {
                    "FLAT_PREFIX_MATERIAL": (
                        "early-window Sharpe improves by >= 0.25, or moves from "
                        "negative to non-negative with improvement >= 0.10"
                    ),
                    "FLAT_PREFIX_NOT_MATERIAL": "otherwise",
                    "INSUFFICIENT_DATA": "no affected period or invalid split",
                },
            },
            "non_goals": [
                "does not flip panel_warmup or change any default, threshold, pin, fixture, grid, or verdict",
                "does not edit WARMUP_SMA_CROSSOVER_PERIODS.json values",
                "does not establish profitability, robustness, or production readiness",
            ],
        },
        "protocols": {},
    }
    for name, train_months, test_months, step_months in BASE.PROTOCOLS:
        cold, cold_result = BASE._cell(
            panel, train_months, test_months, step_months, False
        )
        warm, warm_result = BASE._cell(
            panel, train_months, test_months, step_months, True
        )
        out["protocols"][name] = _sensitivity_for_protocol(
            cold_result, warm_result, include_series=include_series
        )
        out["protocols"][name].update(
            {
                "train_months": train_months,
                "test_months": test_months,
                "step_months": step_months,
            }
        )
    return out


def main() -> None:
    out = build_output()
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps(out, indent=2, default=str))
    print(f"\nWrote {OUTPUT_JSON}")


if __name__ == "__main__":
    main()