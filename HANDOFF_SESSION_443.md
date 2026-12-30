# Handoff — session 443: fresh gate evidence for 38 files omitted from 384; baseline green; next task is the panel-warmup protocol sweep

## What changed

No source, metric, threshold, grid, fixture, CLI-default, or existing results JSON was
changed. Added a new verification artifact set and handoff documents:

- `results/gate_serial_443/manifest.tsv` — fresh per-file results for the 35
  `test_*.py` files absent from `results/gate_serial_384/manifest.tsv`, plus the 3
  direct-execution common-window parity verifiers also absent from 384.
- `results/gate_serial_443/SUMMARY.md` — totals, coverage, skips, reproduction commands,
  and limitations.
- `results/gate_serial_443/logs/` and `results/gate_serial_443/junit/` — per-file logs
  and JUnit XML used to build the manifest.
- `HANDOFF_SESSION_443.md` (this file) and an updated `HANDOFF_SESSION_CURRENT.md`.

No commit was made. The new `results/gate_serial_443/` tree and the handoff documents
are untracked/uncommitted. HEAD is unchanged at `798cd33`. Working tree contains only
the new gate-443 tree and the two handoff document updates.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python`, Python 3.14.4)

Focused sets:

| Set | Result | Time |
|---|---|---|
| Four-guard set + V70 contract (4 files) | **40 passed** (36 guards + 4 V70) | 2.16s |
| Regression guards + `test_2026_oos_sma_crossover` (5 files) | **24 passed** | 20.82s |
| V66–V70 focused set (6 files, including V69 provenance + V70) | **26 passed** | 53.82s |
| 2026 OOS + data-loader set (6 files) | **116 passed** | 38.93s |
| `test_panel_warmup_dilution_probe_doc_freshness.py` | **48 passed** | 83.22s |
| `test_warmup_asymmetry_documented_numbers.py` | **4 passed** | 90.05s |
| `results/carry_data_gap_356/probe.py` | `gap_confirmed: true`, `real_carry_paths: []` (78 real-market, 0 with carry; 52 synthetic, 27 with carry) | — |
| `git diff --check` | exit 0 | — |
| `git status --short` | only new untracked gate-443 tree and handoff docs | — |

Fresh gate-443 manifest (per-file runs, 38 rows):

| Mode | Rows | Tests | Failed | Errors | Skipped | Nonzero rc |
|---|---:|---:|---:|---:|---:|---:|
| pytest | 35 | 370 | 0 | 0 | 5 | 0 |
| script (direct execution) | 3 | — | — | — | — | 0 |
| **total** | **38** | **370** | **0** | **0** | **5** | **0** |

The 5 skips are the intended held-out precondition gate in
`test_2025_heldout_sma_reproduction.py` (`QUANT_ALLOW_HELDOUT` unset; each skip message
says to set it to 1). The 3 script rows are the ETF (78s), crypto (13s), and futures
(181s) common-window parity verifiers; all exit 0 with parity within 1e-12 and every
implemented class NOT SUPPORTED. Coverage: every pytest-collected `test_*.py` and
`verify_*.py` gate is now in 384 or 443. The 12 remaining skill `.py` files are 4
helper modules and 8 `run_benchmark_aware_*` runner harnesses, not test gates.

Known panel-warmup evidence carried forward (read-only, not new measurements):
`test_panel_warmup_default_locked.py` pins warm-minus-cold OOS Sharpe deltas of
sma_crossover -0.0623 (sign flip +0.0363 → -0.0260), TSMOM +0.4185 (sign flip
-0.2697 → +0.1488), dual_momentum 12/12/12 -0.2004, dual_momentum 24/12/12 -0.5905
(both positive), and multi_pair_zscore +0.1196. The probe reports portfolio keep→warm
Sharpe of -0.5761→+0.2819 (24/12/12), +0.0440→+1.4213 (36/12/12),
-0.0795→+0.3307 (18/12/12), and +0.6451→+0.5403 (30/12/12, where warmup lowers the
portfolio). Directions are mixed by family and protocol.

## What remains unresolved (standing constraints)

- **Panel warmup default decision is still open.** The locked default remains
  `panel_warmup=False` (cold-start). The opt-in `panel_warmup=True` works and is tested,
  but a default change would alter every published panel number, break pinned tests, and
  requires a separate pre-registration, full regression re-pin, and approval. Do not
  change the default or pinned results in this task.
- V70 execution is not authorized. §4 ambiguity remains: a deliberate 500-first study is
  a separate new pre-registration, not a V69 correction; ascending order is the V69
  reproduction order (master seed `20261228`).
- Carry data-blocked offline: no `annualized_carry` in committed fixtures;
  `real_carry_paths: []`. Do not fabricate.
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset; the 5 held-out
  reproduction tests correctly skip; no SUPPORTED verdict.
- `resolution_floor` bisect not runnable in this shallow clone (terminal; completed
  earlier in a full clone, pinned to `4d09a205f`).
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66 authorized.
- 2026 OOS SMA crossover NOT SUPPORTED on criterion 3 (DAR 0.2597434247268515 < 0.5).
- The 384 rows remain a consolidated historical manifest; a single continuous pass of
  all 568 rows plus the 38 fresh rows was not run. The 41 slow files in 384 are
  `rc=0` but were not re-run fresh here.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing locked V69/V70 pre-registrations, runners, results JSONs, or guards — prohibited.
- Re-running V66–V69 with different seeds/estimators or chasing nominal — prohibited/closed.
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Retrying `resolution_floor` bisect — terminal in this shallow clone.
- Re-running the full ~2781-test gate or the 41 slow files as a session task — ~1.4–2h
  blocker, not a session task.
- Changing `panel_warmup` default or re-pinning results without a separate pre-registration,
  full regression, and approval — prohibited/risky.
- Treating a control-marker-only handoff/doc commit as project progress — not done.

## One precise next task (next agent)

**Pre-register and run a bounded, read-only panel-warmup protocol sweep; do not change the
default or any pinned result.**

1. Write a short pre-registration (e.g. `PANEL_WARMUP_PROTOCOL_SWEEP_PREREG.md`) before
   running. Fix, a priori:
   - families: `sma_crossover`, `time_series_momentum`, `dual_momentum`,
     `multi_pair_zscore_mean_reversion`;
   - protocols: the four probe protocols (24/12/12, 36/12/12, 18/12/12, 30/12/12) plus the
     two dual-momentum baseline protocols already pinned in
     `test_panel_warmup_default_locked.py` (12/12/12 and 24/12/12), using each family's
     pinned baseline grids from that test and the probe's `STRATEGY_GRIDS`;
   - data: committed triple panel AAPL/MSFT/GOOGL, `panel_pricing="book"`, commission
     2bps, slippage 1bps, deflation on, PIT validation on, `panel_warmup` OFF vs ON;
   - metrics: OOS Sharpe, total OOS return, DSR p (if reported), verdict, and pooled
     portfolio Sharpe across the three/four strategies;
   - decision rule: report every cell; flag any sign flip, any protocol where warmup lowers
     portfolio Sharpe, and any family/protocol combination that is not sign-safe. No
     post-hoc grid or pin changes; no dropping cells.
2. Run the sweep with the existing `walk_forward_analysis(..., panel_warmup=False/True)`
   path and the committed fixtures. Record exact commands, fixtures, seeds, and the full
   cold/warm table. The probe takes ~110s for 3 families × 4 protocols × 3 variants; the
   4-family version should be a few minutes, not hours.
3. Write `PANEL_WARMUP_PROTOCOL_SWEEP.md` (and a reproducible JSON/expected fixture if
   committed) with every cell, mixed directions, and the known 30/12/12 portfolio
   caveat. Make no profitability claim; this is a methodological sensitivity report.
4. Acceptance: all planned cells present; no cherry-picking; no default/pin/JSON edits;
   the report's numbers reproduce from the recorded commands. Only if the sweep shows a
   consistent, sign-safe effect should a separate pre-registration and full regression
   re-pin be scheduled; otherwise the locked default stays `False`.

Verification for the baseline before the sweep (expect): four-guard+V70 40 passed;
regression+SMA 24 passed; V66–V70 26 passed; 2026 OOS 116 passed; probe-freshness 48
passed; carry probe `gap_confirmed: true`; `git diff --check` exit 0. Full commands are
in `results/gate_serial_443/SUMMARY.md`.

Alternative tasks, not the primary: (a) if explicit authorization plus methodology review
are granted, execute V70 only after resolving §4 (ascending order for a V69 reproduction,
or a separate new pre-registration for 500-first), without editing frozen V69 files or
re-running V66–V69 with different seeds/estimators; (b) if verification priority outranks
the sweep, run the 41 slow files fresh (~1.4h serial) and merge into a new consolidated
manifest, noting that 384 remains historical otherwise.

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed
falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.