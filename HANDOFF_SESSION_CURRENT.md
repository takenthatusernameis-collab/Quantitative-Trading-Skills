# Handoff — Session 326: benchmark-aware batch complete (sector_etf + index_etf + real_pair + positive_control; 27/27 green); next task: resolution_floor HEAD recapture pre-registration

## What changed
Completed the signed benchmark-alpha guard across the full benchmark-aware walk-forward family batch. The prior sector_etf 3 files were patched earlier; this session patched the remaining 3 files (all under `skills/quantitative-backtesting/tests/`). Per file: added `_benchmark_alpha_criterion_passes(summary)` (signed: alpha>0 AND p<0.05) and `_falsification_criteria(summary, dsr)` (each file's original `oos_sharpe_gt_*` key preserved), replaced the inline p-value-only `benchmark_alpha_pvalue_lt_0.05` criterion with the helper call, routed the `metrics_pinned` verdict through `_benchmark_alpha_criterion_passes(summary)`, added the synthetic unit guard (`test_benchmark_alpha_criterion_requires_positive_alpha`) and wired it into `__main__`.

Files patched this session:
- `test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` (V12, alpha -0.00894/p 0.60646 → non-significant → SYNTHETIC guard)
- `test_walk_forward_rsi_mean_reversion_benchmark_aware_real_pair_aapl_googl.py` (real_pair RSI MR, alpha +0.00443/p 0.95967 → non-significant → SYNTHETIC guard)
- `test_walk_forward_positive_control_synthetic_trending_panel.py` (positive_control, alpha +0.16093/p 1.77e-14 → significant-positive → SYNTHETIC guard; verdict stays SUPPORTED on this synthetic control)

None of the 3 runs was significant-negative (alpha<0 AND p<0.05), so none qualified for an integration guard; all received the synthetic unit guard per the batch rule. No threshold/pin/JSON/CLI-default changes; no `scripts/walk_forward.py` edits; no verdict changes; no commits (per constraint).

## What was actually verified
- All 3 files: `pytest ... -v -p no:cacheprovider --tb=short` under `/tmp/quantenv` → **12 passed** (4 per file) in 189.00s.
- `py_compile` clean on all 3; `git status`: only the 3 test files modified; `git diff --check` clean; no `results/` drift (tests assert in-memory pinned metrics only).
- Grep: 0 remaining p-value-only alpha *criteria* in the 3 patched files.
- Pinned values re-confirmed by the metrics_pinned regression guards (match pre-existing pins), so no result was retuned.

## What remains unresolved
- The benchmark-aware p-value-only criterion audit is now COMPLETE across the batch (sector_etf done earlier; index_etf/real_pair/positive_control done this session). 4 already-patched files intentionally match the grep via integration guards (`cslv_benchmark_aware_fx_real`, `csmr_benchmark_aware_commodity_real`, `csmr_benchmark_aware_futures_real`, largecap V50/V14) — do not "fix" these.
- `test_heldout_evaluation_top2_families.py` (~lines 330, 406) is a held-out harness, out of scope unless re-scoped.
- Resolution-floor provenance gap: the `results/resolution_floor/` artifacts (Oct capture) do not reproduce at current HEAD (187 differing leaves, documented in `REGENERATION_PLAN.md` §18). A `capture_resolution_floor.py` HEAD recapture is a separate task, not an overwrite.
- §18 documented gaps: `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled, do not regenerate in place).

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral or significant-positive files — would FAIL; use synthetic unit guard.
- Full multi-hour suite for a batch — unnecessary (focused file ≈ 3 minutes batched).
- Re-opening 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked (this batch uncommitted; prior batches committed as `2b1bb96` crypto, `a82be9b` fx_real, `5307250` index_etf_real, `3650cbc` sector_etf/largecap volmom).

## One precise next task
**Produce a methodological pre-registration (grid + criteria locked BEFORE any measurement) for the `resolution_floor/` HEAD recapture.** See `HANDOFF_SESSION_NEXT.md` for the full spec and `REGENERATION_PLAN.md` §18 for the divergence evidence.

- Target: Re-capture the resolution floor measurements at current HEAD using `skills/quantitative-backtesting/scripts/capture_resolution_floor.py` with the same parameters as the committed captures (`cost_sweep_2500_5000_10000.json` and `wf_window_sweep_real_504.json`).
- Pre-registration must specify: exact command(s) to run, sample sizes, seeds, cost regimes, series, walk-forward windows, plausibility bounds, and pass/fail criteria for reproduction (e.g., max allowable divergence in `min_detectable_sharpe`, `expected_max_sharpe`, `min_detectable_alpha`, `expected_max_alpha` per rung).
- Frame as a pre-registration, **not** an overwrite of the existing skill copies. The existing Oct captures remain as historical reference; the new capture goes to a new path (e.g., `results/resolution_floor_HEAD_<date>/`).
- Do not modify `data_provenance.json`/`benchmark_provenance.json` (dead vintage, labelled per §18).

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline, committed fixtures only; no V65; falsification chain 64/64 unchanged; no validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged; all regression guards remain green; real data only; no profitability claims; no commits unless explicitly asked.

(End of file)
