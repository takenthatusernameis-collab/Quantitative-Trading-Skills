# Handoff — next agent task: finish reproducibility re-verification sweep across the benchmark-aware_real batch

## This session (verification only; no code modified, tree clean, no commit)

### 1. Focused regression slice — GREEN
`python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_walk_forward.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short`
-> **352 passed, 11 skipped** in ~5:13 (system python3, numpy 2.5.5 / pandas 3.1.2). Baseline locked.

### 2. Reproducibility re-verification sweep (pinned EXPECTED dicts via live `__main__`)
Re-ran `__main__` (prints `OK`, asserts pinned `EXPECTED` at `REL_TOL=1e-3`, verdict NOT SUPPORTED) for:
- `test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py` -> OK
- `test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py` -> OK
- `test_walk_forward_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py` -> OK
- `test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py` -> OK

No drift detected; all verdicts remain NOT SUPPORTED (honesty pins hold). Each run ~2-8 s.

## Benchmark-aware_real batch state
All 50 `*benchmark_aware_real_*.py` files carry the full session-325 template (`_falsification_criteria`, signed `_benchmark_alpha_criterion_passes`, unit guard `test_benchmark_alpha_criterion_requires_positive_alpha`, `__main__` printing OK, pinned `EXPECTED` enforced). Grep confirmed zero files missing any marker. Falsification tally 64/64 NOT SUPPORTED unchanged; no V65; `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.

## What remains unresolved
- Reproducibility sweep is only partially done this session (4 of 50 files re-confirmed here; others confirmed in sessions 326/331/332 in this same environment). Completing the sweep across the remaining `*benchmark_aware_real_*.py` files is the natural bounded robustness/reproducibility continuation.
- `test_heldout_evaluation_top2_families.py` remains gated (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict in training window) — out of scope unless re-scoped.
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage — labelled, do not regenerate in place.
- No new pre-registration / no V65 / no held-out per existing constraints.

## Approaches already failed / avoided (do not repeat)
- Re-doing already-green regression-slice files.
- Adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Re-opening held-out / §8.5 / REGENERATION_PLAN §18.

## One precise next task
Complete the reproducibility re-verification sweep: for every remaining `skills/quantitative-backtesting/tests/*benchmark_aware_real_*.py` file not yet re-confirmed this session, run `python3 <file>.py` and confirm it prints `OK` (verdict NOT SUPPORTED, pinned `EXPECTED` matches at `REL_TOL=1e-3`). Document any file that does NOT print `OK` or shows a pinned-number drift (evidence only; do not change pins without a separate pre-registered decision). Expected runtime: each file ~2-8 s, so the full remainder is a few minutes.

Suggested command (run from repo root, tail each `OK`):
```
for f in skills/quantitative-backtesting/tests/*benchmark_aware_real_*.py; do echo "===== $f ====="; timeout 200 python3 "$f" 2>&1 | tail -3; done
```

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no `panel_warmup` flip; no threshold/pin/fixture/CLI-default changes; no commits unless explicitly asked; all regression guards remain green.

(End of file)
