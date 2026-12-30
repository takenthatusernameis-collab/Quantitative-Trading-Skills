# Handoff — session 444: panel-warmup protocol sweep complete and reproduced; default stays False

## What changed

No source, metric, threshold, grid, fixture, CLI-default, or results JSON was changed.
Verified the pre-registered sweep artifacts already present from the prior session:
- `PANEL_WARMUP_PROTOCOL_SWEEP_PREREG.md` (pre-registration: 4 families × 5–6 protocols × 2 warmup settings, committed AAPL/MSFT/GOOGL panel, book pricing, 2bps/1bps, deflation + PIT on).
- `PANEL_WARMUP_SWEEP_RESULTS.json` (17 cells).
- `PANEL_WARMUP_PROTOCOL_SWEEP.md` (summary table + sign-flip list + conclusion).

No commit made; HEAD unchanged at `798cd33`. The 80 staged files (gate-443 tree + sweep artifacts + handoff docs) remain uncommitted.

## What was actually verified

- Four-guard set: **36 passed** (2.02s).
- `test_panel_warmup_default_locked.py`: **3/3 passed** — reproduces the 5 pinned cells
  (sma 24/12/12 −0.062334, TSMOM 24/12/12 +0.418481, dual 12/12/12 −0.200388,
  dual 24/12/12 −0.590497, zscore 24/12/12 +0.119644), all matching the JSON exactly.
- Independent reproduction of all 17 sweep cells via `walk_forward_analysis(..., panel_warmup=False/True)`
  with the pre-registered grids: **17/17 match the committed JSON bit-identically**
  (cold/warm Sharpe, total return, and warm−cold deltas all within 1e-9).
- `git diff --cached --check` on sweep + handoff docs: exit 0.
- Sweep conclusion stands: effect is family- and protocol-dependent with sign flips
  (sma 24/12/12 +0.0363→−0.0260, TSMOM 24/12/12 −0.2697→+0.1488, TSMOM 30/12/12 lowers;
  warmup lowers portfolio Sharpe at 30/12/12). No consistent sign-safe effect.

## What remains unresolved (standing constraints)

- Panel-warmup default decision: locked `panel_warmup=False`. Sweep shows no consistent
  sign-safe effect, so no default change, re-pin, or profitability claim. Any future
  default flip still requires a separate pre-registration, full regression re-pin,
  methodology review, and approval.
- V70 execution not authorized (§4 ambiguity: ascending order is the V69 reproduction order;
  a 500-first study needs a separate pre-registration). Frozen V69 files/hashes untouched.
- Carry data-blocked offline (`real_carry_paths: []`); no `annualized_carry` in committed
  fixtures. Do not fabricate.
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset); 5 tests correctly
  skip; no SUPPORTED verdict.
- `resolution_floor` bisect terminal in this shallow clone (pinned `4d09a205f`).
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66 authorized.
- 2026 OOS SMA crossover NOT SUPPORTED (DAR 0.2597 < 0.5).
- 384 manifest remains consolidated/historical; 41 slow files not re-run fresh; single
  continuous pass of all rows not yet performed.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked.
- Editing locked V69/V70 pre-registrations, runners, results JSONs, or guards — prohibited.
- Re-running V66–V69 with different seeds/estimators or chasing nominal — prohibited/closed.
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited.
- Re-opening closed falsifications (64/64) — closed.
- Retrying `resolution_floor` bisect — terminal in shallow clone.
- Changing `panel_warmup` default or re-pinning without separate pre-registration, full
  regression, and approval — prohibited/risky.
- Treating control-marker-only handoff/doc commits as project progress — not done.

## One precise next task (next agent)

**Run the 41 slow files from `results/gate_serial_384/` fresh and merge into a single
continuous manifest.** These 41 files are `rc=0` but were not re-run in session 443
(manifest sum 5103s, ~1.4h serial). Concretely:

1. Identify the 41 slow rows from `results/gate_serial_384/manifest.tsv` (those not in
   `results/gate_serial_443/manifest.tsv`).
2. Re-run each fresh with `/tmp/quant_venv/bin/python -m pytest <file> -q -p no:cacheprovider
   --tb=short`, capturing per-file logs + JUnit into a new `results/gate_serial_445/` tree
   (or extending 443), recording rc, test count, failures, errors, skips, elapsed.
3. Merge 384 + 443 + the fresh slow runs into one consolidated manifest with a single
   continuous-pass note; do not edit any test source, fixture, metric, threshold, grid,
   pin, or CLI default. If any of the 41 fails, stop and report the first failure with its
   log rather than continuing.
4. Acceptance: all 41 rows rc=0 (or a documented, evidence-backed failure), manifest
   columns unchanged, `git diff --check` exit 0, no source edits.

Alternative (requires explicit authorization + methodology review): execute V70 only after
resolving §4 (ascending order for a V69 reproduction, or a separate new pre-registration
for 500-first), without editing frozen V69 files or re-running V66–V69 with different
seeds/estimators. If neither is authorized, report baseline green and no bounded research
task available rather than inventing work.

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed
falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.
