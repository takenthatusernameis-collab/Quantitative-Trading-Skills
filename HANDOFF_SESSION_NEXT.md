# Handoff — Session Next — Guard near-zero-std Sharpe-difference blowup

## Prior assignment executed (this session)
Ran the 4 multiplicity-control walk-forward tests directly with `python3` (offline, committed
fixtures only, AAPL/MSFT/GOOGL triple panel). All 4 passed (2/2 each), EXIT=0, every verdict
NOT SUPPORTED, no cell flips to SUPPORTED:

1. test_walk_forward_sma_crossover_multiplicity_control_real_triple_aapl_msft_googl.py — 2/2, EXIT=0 (BH 0/18, Bonf 0/18, RW 0/3 folds)
2. test_walk_forward_cross_sectional_momentum_multiplicity_control_real_triple_aapl_msft_googl.py — 2/2, EXIT=0 (BH 0/12, Bonf 0/12, RW 0/4 folds)
3. test_walk_forward_time_series_momentum_multiplicity_control_real_triple_aapl_msft_googl.py — 2/2, EXIT=0 (BH 0/12, Bonf 0/12, RW 0/4 folds)
4. test_walk_forward_dual_momentum_multiplicity_control_real_triple_aapl_msft_googl.py — 2/2, EXIT=0 (BH 0/8, Bonf 0/8, RW 0/4 folds)

Walk-forward regression coverage now spans protocol-sensitivity + broader family + multiplicity
control. Working tree clean; no code modified.

## New finding (methodological, not a regression)
Time-series and dual-momentum multiplicity tests report absurd `sharpe_diff` ~ -9.3e16 in
degenerate folds (e.g. fold 1 lookback 189/252). Divide-by-near-zero-std blowup. Verdicts
unaffected (p=1.0, no rejections, NOT SUPPORTED) but the reported metric magnitude is
meaningless. Latent numerical-robustness defect.

## Constraints / evidence
- Offline only; committed fixtures only; no fabricated data.
- `pytest` absent — run test files directly with `python3 tests/<file>.py`.
- `background_process` hides the repo — run tests in foreground.
- Do not edit pinned data hashes or pinned verdict/p-value expectations.

## One precise next task (bounded, evidence-based, this tree)
Fix the near-zero-std Sharpe-difference blowup in the multiplicity-control metric path so a
degenerate fold reports a finite, defensible number (guard denominator with a small epsilon,
or return 0.0/NaN diff) WITHOUT changing any pinned verdict or p-value. Then re-run the 4
multiplicity-control tests above; confirm all still exit 0 / NOT SUPPORTED and the ~1e16
magnitudes are gone. Evidence: this session's run output (fold 1 lookback 189/252 in
time-series and dual-momentum). Smallest reversible change; keep verdicts NOT SUPPORTED.

(End of file)