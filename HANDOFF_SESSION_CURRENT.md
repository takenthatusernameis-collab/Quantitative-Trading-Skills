# Handoff — full quant test baseline green; n_trials diagnostic already complete (2026-12-20)

## What changed

Nothing in the repository. The assigned task from `HANDOFF_SESSION_317.md` (run the full quant test suite under `/tmp/quantenv` to establish a complete green baseline) was executed and verified. All session-modified files (test-run `generated_at` timestamp noise + 3 `results/n_trials_diag/` regenerations) were restored to HEAD; working tree is clean at `f66cb458`. No commit was made.

## What was actually verified (evidence)

**Full quant test suite** — `/tmp/quantenv/bin/python -m pytest -q -p no:cacheprovider -n auto` from `skills/quantitative-backtesting/`:
- **2573 passed, 2 skipped, 0 failed** (2575 collected), `1:17:15` (4635.52s).
- Environment: `/tmp/quantenv` Python 3.14.4 venv — numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2, pytest 9.2.0 (pytest-xdist 3.8.0 available). Ephemeral; reprovision with the same pip pins if needed.
- `QUANT_ALLOW_HELDOUT` unset; committed fixtures only; offline; no live network.

**n_trials diagnostic** (`NEXT_DIRECTION_PREREGISTRATION_N_TRIALS_DIAGNOSTIC.md`) — already fully executed in a prior session; `results/n_trials_diag/diag_summary.md` is committed and authoritative. I re-ran variant 2.1 (HEAD baseline `n_parameter_trials=78`, matches) and variant 2.3 windows (train 3:2 → 122, train 12:2 → 138) to confirm the infrastructure reproduces, then restored the files.

**Diagnostic conclusion (committed):** the ~3× `n_parameter_trials` reduction (HEAD 78 vs committed Oct ~233) is a framework-logic difference vs Oct-era code, **unrecoverable in this shallow clone** (Oct commits `6415fba1`/`42e7ebda` absent). All in-repo hypotheses rejected by evidence: grid (TSMOM 57 < SMA 78), walk-forward window (122–142, all < 233), panel_warmup (no change). Dependency drift cannot change discrete integer trial counts 3×.

## What remains unresolved

- **Resolution-floor provenance gap** (accepted, not fixable in-repo): Oct-era `walk_forward.py`/`measure_resolution_vs_sample_size.py` commits are absent from the shallow clone, so the exact first metric-moving commit cannot be bisected here. HEAD captures = current measurement; Oct captures = historical reference; DIVERGED gate stands. Do NOT re-run the full cost sweep until the cause is isolated (per pre-registration §7).
- **Uncashed pre-registered direction:** `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_TSMOM_REGIME.md` (authored 2026-12-18, before any measurement) — no measurements have been run for it.
- Falsification tally stays 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset; crypto funding-rate limitation chronology-locked (do not re-open); `data_provenance.json`/`benchmark_provenance.json` dead-vintage files untouched.

## Approaches already failed / avoided (do not repeat)

- Host `apt-get`/`pyenv`/`conda` for Python 3.12 — impossible (no root, no such binaries); use Docker `python:3.12.3` only if exact Oct-capture reproduction is ever needed.
- Bisect under host Python 3.14 — invalid (version drift confounds code vs environment).
- Re-running the full multi-hour cost sweep — prohibited until cause isolated; not done.
- Speculative restore of the old `PARAM_GRID` (4×4) — not a regression; would undo intentional example work and move committed captures; not done.
- Re-opening the 64/64 falsification tally, authoring V65, or re-opening §8.5 crypto funding — classification is intentional; chronology-locked; not done.
- No commits unless explicitly asked.

## One precise next task for the next agent

**Execute `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_TSMOM_REGIME.md`** — the one unexecuted pre-registered direction: a regime-conditioned time-series momentum falsification test on the committed commodity futures panel.

Write a falsifiable hypothesis test script following the `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py` pattern, using committed `commodity_real/` fixtures (DBA, DBC, GLD, SLV, UNG, USO):

- Strategy: time-series momentum, `lookback ∈ {63, 126, 252}`, `allow_short ∈ {True, False}` (6 combos), `N_TRIALS = 6`.
- Regime conditioning: HMM `n_states=3`, `min_regime_length=21`, `train_frac=0.7`; TSMOM signal active only in the HMM "bull"/trending regime, zeroed (flat) otherwise.
- Walk-forward: train 12 / test 12 / step 12 months on committed commodity real data only (no network).
- Costs (locked): commission 2 bps, slippage 1 bps, impact 0.1, borrow 3%/yr on shorts, funding 3%/yr on gross > 1x, `panel_pricing="book"`.
- Report all 6 pre-registered falsification criteria (OOS Sharpe > 0; OOS total return > 0; DSR p < 0.10; regime beats unconditional on Sharpe; regime beats unconditional on return; regime robustness != fragile), walk-forward OOS metrics, HMM regime analysis, CPCV diagnostic, plus cost/borrow sensitivity sweeps as regression guards. Emit a `SUPPORTED` / `NOT SUPPORTED` verdict (no profitability claim).

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed real fixtures only; no V65 / no chain extension; do not weaken validation, flip `panel_warmup=True`, or move thresholds/pins/fixtures/CLI defaults; no profitability claim; do not commit unless explicitly asked. Deliverable: the test script, its structured JSON result with verdict, and a one-paragraph honest assessment (hypothesis / implementation / verified result / unresolved assumptions). Reprovision `/tmp/quantenv` identically (same pip pins) if needed.
