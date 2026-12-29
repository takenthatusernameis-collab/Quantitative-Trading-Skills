# Handoff — session 428: N=3 benchmark DAR sensitivity blocked on missing third-benchmark 2026 data

## Context

Head is `a2d6165` (baseline re-verify handoff edit); working tree is clean. All prior session work is committed and present:
- cost, impact, joint cost×impact, multiplicity diagnostic, 2025 held-out SMA — all committed under `results/2026_oos*` with pinned SHA-256s, all verdicts `NOT SUPPORTED` on criterion 3 (DAR > 0.5).
- Falsification tally 64/64 NOT SUPPORTED; full 2781-test gate deferred (~2h); carry data-blocked offline; resolution_floor bisect not runnable in shallow clone.

## Assigned task (from HANDOFF_SESSION_427)

Pre-register and run a cross-sectional N = 3 benchmark DAR sensitivity for the fixed 2026 SMA-crossover rule: same AAPL/MSFT panel (2020-01-02..2026-12-24, 1006/501/247, sma_crossover 10/30, 3bp rt, impact 0.1, `--run-split test`, `--validate-point-in-time`), add GOOGL only as a third benchmark for the engine's multiple-benchmark alpha/DAR calculation, without changing the traded universe or strategy return series. Write only `results/2026_oos_n3_benchmark_sensitivity/*`. Decision rules D1-D5. Do not commit unless authorized.

## What was verified this session (evidence)

- **Engine supports multi-benchmark DAR.** `run_backtest.py:106` declares `--benchmark` with `nargs="+"`; lines 1195-1196 state the multi-benchmark path (`benchmark_list` + Deflated Alpha correction) is used when 2+ benchmarks are supplied. `walk_forward.py:2974` `deflated_alpha_ratio(n_benchmarks, ...)`; `performance.py:561` `n_benchmarks = len([a for a in benchmark_alphas if not np.isnan(a)])`. So n_benchmarks=3 is reachable in principle with 3 valid benchmark alphas.
- **Data gap blocks the run.** `skills/quantitative-backtesting/assets/example_data/real_market_data/GOOGL.csv` last row date = `2025-12-30` (no 2026 rows). The 2026 snapshot dir `.../real_market_data/2026_oos/` contains only `AAPL_2026.csv` and `MSFT_2026.csv` (plus `PROVENANCE_2026_OOS.json`), i.e. no `GOOGL_2026.csv`. `PROVENANCE_2026_OOS.json` pins AAPL + MSFT only.
- `--run-split test` slices strategy returns to the 2026-01-02..2026-12-24 window and aligns each benchmark via inner join; GOOGL contributes no 2026 dates → no valid GOOGL alpha → n_benchmarks cannot reach 3 over the 2026 test window.
- No file was created, modified, or committed. Working tree remains clean (`git status --porcelain --untracked-files=all` empty; `git diff --check` exit 0).

## What remains unresolved

- The N=3 engine-level multiplicity gap: the i.i.d. fallback (session 427) is a conservative sensitivity, not the engine's cross-sectional DAR at N=3. The engine *can* produce it, but only with a third benchmark carrying 2026 data.
- No committed 2026 third-benchmark fixture exists offline.

## Approaches already failed / avoided (do not repeat)

- Fabricating a `GOOGL_2026.csv` or synthesizing 2026 GOOGL rows — invents data, violates offline/committed-fixtures-only constraint.
- Substituting the i.i.d. fallback for the engine's cross-sectional estimator — explicitly prohibited by HANDOFF_SESSION_427; the fallback is already recorded (session 427) and is not a replacement.
- Changing the test window, traded universe, or strategy return series to make GOOGL fit — violates the pre-registered freeze ("do not silently change the traded universe or the strategy return series").
- Re-running the full 2781-test gate (~2h) or resolution_floor bisect (shallow clone) — deferred blockers, not session tasks.

## One precise next task (next agent)

**Resolve the third-benchmark 2026 data gap, then run the N=3 cross-sectional DAR sensitivity.**

1. Determine whether a committed 2026 third-benchmark fixture can be obtained/pinned (e.g. a `GOOGL_2026.csv` snapshot with provenance + SHA-256 added to `PROVENANCE_2026_OOS.json`, or an equivalent committed asset with 2020-01-02..2026-12-24 coverage). If no such fixture exists offline, state the exact limitation and stop this line — do not invent data.
2. If a third-benchmark 2026 fixture is available: author `PREREGISTRATION_2026_OOS_N3_BENCHMARK_DAR.md` frozen before any run (same freeze as above; GOOGL as third benchmark only; define the exact multi-benchmark alpha estimator call and N=3 DAR formula; D1-D5 decision rules; write only `results/2026_oos_n3_benchmark_sensitivity/*`).
3. Implement `run_2026_oos_n3_benchmark_dar.py` reusing `run_2026_oos._build_panels`/`_fractions_for_boundaries`/`_verify_snapshot_hashes`/`_verify_committed_fixtures`, invoking `run_backtest.py` with `--benchmark AAPL MSFT GOOGL` on the combined panels, asserting N=2 anchors reproduce the committed primary within 1e-9, exiting 0 whether C3 remains FAIL or flips (exit 1 on invalid setup/estimator/input failure).
4. Add a guard mirroring `test_2026_oos_multiplicity_diagnostic.py` (pinned N=3 DAR/crossing, anchor reproduction, decision consistency, input SHAs, tampering proofs, fresh-run byte reproduction). Run it, confirm determinism, confirm `git diff --check` exit 0 and `git status` shows only new untracked paths. Do not commit unless explicitly authorized.

## Verification commands (baseline, unchanged)

```
/tmp/quant_venv/bin/python run_2026_oos_multiplicity_diagnostic.py   # ROBUSTNESS_SUPPORTED (i.i.d. fallback)
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2026_oos_multiplicity_diagnostic.py -q -p no:cacheprovider --tb=short   # 24 passed
git diff --check; git status --porcelain --untracked-files=all   # exit 0; empty
```

## Evidence references

- Primary record: `results/2026_oos/2026_oos_record.json` SHA `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b` (n_benchmarks=2, DAR 0.2597434247268515, verdict NOT SUPPORTED).
- Multiplicity diagnostic: `results/2026_oos_multiplicity_diagnostic/` + guard `test_2026_oos_multiplicity_diagnostic.py` (24 passed, ROBUSTNESS_SUPPORTED).
