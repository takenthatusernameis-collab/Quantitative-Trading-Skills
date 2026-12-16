# Regeneration Plan for Stale TSMOM Artifacts

**Evidence base:** HANDOFF_SESSION_285 (capacity-group scratch diff), HANDOFF_SESSION_286 (blast-radius census of 18 stale dirs), HANDOFF_SESSION_287 (three distinct-config scratch diffs). All three scratch regenerations confirmed: per-period max gross_book = 1.0 and net/fw exposure = 1.000 in every regenerated dir (normalized), vs 3.0 / 3.000 in every committed dir (stale raw-unit book). `best_params_per_period` is **identical** across all config groups (no parameter-selection drift).

**Decision:** All 18 committed `time_series_momentum` panel summaries are stale (pre-normalization raw-unit book). All 18 must be overwritten with normalized-book results. The `capacity_sensitivity.json` (19th stale artifact) must be regenerated. Live docs quoting stale figures (27 lines across 8 files) must be annotated. Historical handoffs (6 files) must be annotated.

---

## 1. Which Dirs to Overwrite (All 18)

| # | Committed Directory | Config Group | Action |
|---|---|---|---|
| 1 | `results_capacity/time_series_momentum` | Coeff ≤5 (impact=1.0) | **Overwrite** |
| 2 | `results_capacity_at_scale/time_series_momentum_at_capacity` | Coeff ≤5 (impact=1.0, capital=3,182,491) | **Overwrite** |
| 3 | `results_capacity_at_scale/tsmom_coeff100_at_100k` | Coeff 100 (impact=100, capital=100k) | **Overwrite** |
| 4 | `results_capacity_at_scale/tsmom_coeff200_at_100k` | Coeff 200 (impact=200, capital=100k) | **Overwrite** |
| 5 | `results_capacity_at_scale/tsmom_coeff400_at_100k` | Coeff 400 (impact=400, capital=100k) | **Overwrite** |
| 6 | `results_capacity_at_scale/tsmom_coeff500_at_100k` | Coeff 500 (impact=500, capital=100k) | **Overwrite** |
| 7 | `results_capacity_at_scale/tsmom_coeff600_at_100k` | Coeff 600 (impact=600, capital=100k) | **Overwrite** |
| 8 | `results_capacity_at_scale/tsmom_coeff800_at_100k` | Coeff 800 (impact=800, capital=100k) | **Overwrite** |
| 9 | `results_capacity_at_scale/tsmom_coeff1000_at_100k` | Coeff 1000 (impact=1000, capital=100k) | **Overwrite** |
| 10 | `results_capacity_impact_cost/time_series_momentum_max_impact` | Coeff ≤5 (impact=1.0, max_impact=0.0005) | **Overwrite** |
| 11 | `results_capacity_impact_cost/time_series_momentum_max_impact_5bps` | Coeff ≤5 (impact=1.0, max_impact=0.0005) | **Overwrite** |
| 12 | `results_capacity_impact_cost/time_series_momentum_maximpact` | Coeff ≤5 (impact=1.0) | **Overwrite** |
| 13 | `results_capacity_impact_cost/time_series_momentum_maximpact_0005` | Coeff ≤5 (impact=1.0) | **Overwrite** |
| 14 | `results_capacity_impact_cost/time_series_momentum_regime_impact` | Regime (impact=1.0, regime coeffs) | **Overwrite** |
| 15 | `results_capacity_impact_cost/time_series_momentum_regimeimpact` | Regime (impact=1.0, regime coeffs) | **Overwrite** |
| 16 | `results_capacity_impact_cost/tsmom_max_impact_5bps` | Coeff ≤5 (impact=1.0, max_impact=0.0005) | **Overwrite** |
| 17 | `results_capacity_impact_cost/tsmom_regime_impact` | Regime (impact=1.0, regime coeffs) | **Overwrite** |
| 18 | `results_tsmom` | Impact=0 (baseline) | **Overwrite** |

**Annotate-as-historical instead:** None — all 18 are primary artifacts. Only historical handoffs and live docs get annotations.

---

## 2. Distinct Config Groups and Exact Overwrite Commands

All commands run from `skills/quantitative-backtesting/scripts/` with `/tmp/qbtvenv` interpreter and `env -u QUANT_ALLOW_HELDOUT`. Common flags for all:

```bash
COMMON_FLAGS="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --param-grid '{\"lookback\":[20,60,120],\"allow_short\":[true,false]}' --end 2025-07-02"
```

Data path: `../assets/example_data/real_market_data/triple_panel.csv`

### Group A: Coeff ≤5 (impact_coefficient=1.0, no regime, no max_impact)
**Dirs:** 1, 2, 12, 13, 18 (5 dirs — but 2 & 13 are duplicates of 1; 18 is impact=0)
**Representative command (for dir 1):**
```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/skills/quantitative-backtesting/scripts
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 \
  --output ../results_capacity/time_series_momentum
```

**Dir 2 (at_capacity, capital from NEW normalized capacity — must re-derive, not rescale):**
```bash
# First run dir 1 to get new capacity_book, then:
NEW_CAP=$(jq -r '.summary.capacity_book' ../results_capacity/time_series_momentum/walk_forward_summary.json)
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --initial-capital "$NEW_CAP" \
  --output ../results_capacity_at_scale/time_series_momentum_at_capacity
```

**Dir 12 (maximpact, identical to dir 1):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 \
  --output ../results_capacity_impact_cost/time_series_momentum_maximpact
```

**Dir 13 (maximpact_0005, identical to dir 1):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 \
  --output ../results_capacity_impact_cost/time_series_momentum_maximpact_0005
```

**Dir 18 (results_tsmom, impact=0):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 0.0 \
  --output ../results_tsmom
```

### Group B: Coeff ≤5 with --max-impact 0.0005 (5 bps)
**Dirs:** 10, 11, 16 (3 dirs — duplicates of each other)
**Representative command (for dir 10):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --output ../results_capacity_impact_cost/time_series_momentum_max_impact
```

**Dir 11 (max_impact_5bps):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --output ../results_capacity_impact_cost/time_series_momentum_max_impact_5bps
```

**Dir 16 (tsmom_max_impact_5bps):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --output ../results_capacity_impact_cost/tsmom_max_impact_5bps
```

### Group C: Regime group (impact_coefficient=1.0, regime-impact-coefficients)
**Dirs:** 14, 15, 17 (3 dirs — duplicates)
**Representative command (for dir 14):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output ../results_capacity_impact_cost/time_series_momentum_regime_impact
```

**Dir 15 (regimeimpact):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output ../results_capacity_impact_cost/time_series_momentum_regimeimpact
```

**Dir 17 (tsmom_regime_impact):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output ../results_capacity_impact_cost/tsmom_regime_impact
```

### Group D: Coeff sweep 100–600 (impact_coefficient=100,200,400,500,600, --initial-capital 100000)
**Dirs:** 3, 4, 5, 6, 7 (5 dirs — distinct coefficients)
**Coeff 100 (dir 3):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 100.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff100_at_100k
```

**Coeff 200 (dir 4):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 200.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff200_at_100k
```

**Coeff 400 (dir 5):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 400.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff400_at_100k
```

**Coeff 500 (dir 6):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 500.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff500_at_100k
```

**Coeff 600 (dir 7):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 600.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff600_at_100k
```

### Group E: Coeff sweep 800/1000 (impact_coefficient=800,1000, --initial-capital 100000)
**Dirs:** 8, 9 (2 dirs — distinct coefficients)
**Coeff 800 (dir 8):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 800.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff800_at_100k
```

**Coeff 1000 (dir 9):**
```bash
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum $COMMON_FLAGS \
  --impact-coefficient 1000.0 --initial-capital 100000 \
  --output ../results_capacity_at_scale/tsmom_coeff1000_at_100k
```

---

## 3. capacity_sensitivity.json Regeneration

The `capacity_sensitivity.json` contains the TSMOM block with 4 coefficient points (0.5, 1.0, 2.0, 5.0) under normalized books. These are **measurement-only** runs (impact does not reduce returns), so they use the coeff ≤5 config group (Group A).

**Regeneration script** (run from `skills/quantitative-backtesting/`):
```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"
GRID='{"lookback":[20,60,120],"allow_short":[true,false]}'

# Run four independent walk-forwards for TSMOM at coeff 0.5, 1.0, 2.0, 5.0
for COEFF in 0.5 1.0 2.0 5.0; do
  env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python scripts/walk_forward.py walk-forward \
    --data "$DATA" --strategy time_series_momentum $COMMON \
    --param-grid "$GRID" --impact-coefficient $COEFF \
    --output /tmp/tsmom_coeff${COEFF}_sens
done

# Then aggregate into capacity_sensitivity.json using the existing structure
# (The JSON structure is defined in the current file; regenerate by extracting
# summary.capacity_book, summary.total_oos_return, summary.oos_sharpe,
# summary.deflated_sharpe_ratio, summary.oos_min_capacity_book,
# summary.capacity_book_trend, summary.capacity_notional_weighted,
# summary.oos_min_capacity_notional_weighted, summary.participation_ratio,
# summary.book_diagnostic.impact_charged_bps,
# summary.book_diagnostic.impact_traded_only_bps,
# summary.book_diagnostic.impact_notional_weighted_bps,
# summary.book_diagnostic.gross_book, summary.book_diagnostic.n_periods_with_book
# from each run)
```

**Note:** The coeff ≤5 group has linear impact interaction (proven in session 285: `best_params_per_period` invariant, returns/vol/capacity scale exactly 3×). The new capacity_book values will be exactly **3× the stale values** (e.g., $3,182,491 → $9,547,473 at coeff=1.0).

---

## 4. Doc Annotation List (27 lines across 8 live docs)

Each stale markdown line must be appended with ` [STALE — see REGENERATION_PLAN.md]` or replaced with current normalized figures. Below are exact `sed` commands.

### 4.1 `skills/quantitative-backtesting/results_capacity/README.md` (lines 34, 54)
```bash
# Line 34: capacity table row for TSMOM
sed -i '34s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity/README.md

# Line 54: coeff sweep table row for TSMOM
sed -i '54s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity/README.md
```

### 4.2 `skills/quantitative-backtesting/results_capacity/capacity_sensitivity.json` (entire TSMOM block)
This file will be **fully regenerated** (see Section 3), not annotated.

### 4.3 `skills/quantitative-backtesting/results_capacity_at_scale/README.md` (lines 19, 26, 27, 28, 35, 41-43, 48, 56, 57 + reproduction block)
```bash
# Line 19: TSMOM at-capacity row
sed -i '19s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md

# Lines 26, 27, 28: coeff sweep table
sed -i '26s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '27s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '28s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md

# Line 35: Key finding 2 (coeff=100)
sed -i '35s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md

# Lines 41-43: Key finding 2 detail (coeff=100, coeff=1000)
sed -i '41s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '42s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '43s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md

# Line 48: Conclusion line 1
sed -i '48s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md

# Lines 56, 57: Conclusion lines 2-3
sed -i '56s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '57s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md

# Reproduction block (lines 67-69, 83-90): --initial-capital 3182491 and coeff 100/1000 commands
# Annotate the capital value and the conclusion comments
sed -i '69s/3182491/3182491 [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '84s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
sed -i '90s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_at_scale/README.md
```

### 4.4 `skills/quantitative-backtesting/results_capacity_impact_cost/README.md` (lines 27, 28, 29, 148)
```bash
sed -i '27s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/README.md
sed -i '28s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/README.md
sed -i '29s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/README.md
sed -i '148s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/README.md
```

### 4.5 `skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md` (lines 14, 28, 30, 59, 72)
```bash
sed -i '14s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md
sed -i '28s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md
sed -i '30s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md
sed -i '59s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md
sed -i '72s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md
```

### 4.6 `skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md` (lines 20, 68, 69, 72, 90, 121, 156)
```bash
sed -i '20s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
sed -i '68s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
sed -i '69s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
sed -i '72s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
sed -i '90s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
sed -i '121s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
sed -i '156s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md
```

### 4.7 `skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md` (lines 22, 34, 46, 62)
```bash
sed -i '22s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md
sed -i '34s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md
sed -i '46s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md
sed -i '62s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md
```

### 4.8 `skills/quantitative-backtesting/results_cross_sectional_book/BASELINE_CONVENTION.md` (line 15)
```bash
sed -i '15s/$/ [STALE — see REGENERATION_PLAN.md]/' skills/quantitative-backtesting/results_cross_sectional_book/BASELINE_CONVENTION.md
```

---

## 5. Historical Handoff Annotations (6 files)

Append one line to each: ` [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]`

```bash
echo " [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]" >> HANDOFF_SESSION_190.md
echo " [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]" >> HANDOFF_SESSION_193.md
echo " [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]" >> HANDOFF_SESSION_194.md
echo " [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]" >> HANDOFF_SESSION_284.md
echo " [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]" >> HANDOFF_SESSION_285.md
echo " [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]" >> HANDOFF_SESSION_286.md
```

---

## 6. Key Methodological Notes for the Overwrite Session

### Coeff ≤5 Group (Groups A, B): Linear Rescale Valid
- `best_params_per_period` invariant (proven sessions 285, 287)
- Returns, volatility, capacity scale exactly **3×** (normalized book = 1/3 stale book)
- Can be 3×-rescaled with confidence if regeneration is skipped for speed
- **However: full regeneration is required** to update all downstream artifacts (metrics.json, tear_sheet_summary.json, report.txt, regime_analysis blocks) and ensure JSON strict-parse compliance

### Coeff ≥100 Group (Groups D, E): Non-Linear Impact Interaction
- `best_params_per_period` still invariant (proven session 287 for coeff 100/1000)
- **But returns, capacity, and regime performance are NOT simple 3× rescales**
- Impact drag interacts non-linearly with the normalized book
- Coeff 1000: Sharpe flips from +0.13 (stale) to **−0.19** (normalized) — sign change confirmed
- Coeff 100: Sharpe drops 18% (1.056 → 0.866) — not a simple rescale
- **Must be fully re-run**; no shortcut rescaling

### Regime Group (Group C): Capacity Book Triples
- Stale capacity_book: $3,894,114 → Normalized: **$11,682,341** (3.0× higher)
- The impact_cost README's at-capacity follow-up prescribing `--initial-capital 3182491` (the stale capacity) **must be re-derived from the new normalized capacity**, not rescaled
- `best_params_per_period` invariant

### Impact=0 Baseline (Dir 18): Linear Rescale
- Returns/vol scale 3×; no capacity figures (impact=0 disables capacity)
- Deflated Sharpe: 0.2623 → 0.1811

---

## 7. Constraints Unchanged (Must Be Preserved)

- `QUANT_ALLOW_HELDOUT` stays **unset** throughout
- Do **not** author V65; chain tally stays 64/64 NOT SUPPORTED
- Do **not** weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default
- Real data only for evaluations (`triple_panel.csv`)
- Do **not** revert `_equal_weighted_portfolio_book` (the normalization fix is correct and tested)
- All regenerations use `/tmp/qbtvenv` with pinned deps
- Working tree clean except for the 18 overwritten dirs, `capacity_sensitivity.json`, annotated docs, and annotated handoffs

---

## 8. Execution Order for Overwrite Session

1. **Group A (coeff ≤5 baseline)** → produces new `capacity_book` for Group A dir 2
2. **Group B (coeff ≤5 with max_impact)** → independent
3. **Group C (regime)** → independent, produces new regime capacity_book
4. **Group D (coeff 100–600)** → independent, each distinct coefficient
5. **Group E (coeff 800/1000)** → independent
6. **Dir 18 (impact=0 baseline)** → independent
7. **Regenerate `capacity_sensitivity.json`** (4 coeff points for TSMOM)
8. **Annotate 8 live docs** (27 sed commands)
9. **Annotate 6 historical handoffs** (6 echo commands)
10. **Verify**: `python3 tests/test_committed_json_artifacts_strict.py` (3/3 PASS), `pytest tests/test_panel_book_normalization_regression.py -q` (19 passed), `git status` shows only expected changes

---

## 9. Expected Post-Regeneration Headlines (from Session 287 Scratch Diffs)

| Config | Stale OOS Return | Stale OOS Sharpe | Normalized OOS Return | Normalized OOS Sharpe | Normalized capacity_book |
|---|---|---|---|---|---|
| Coeff ≤5 (impact=1.0) | +77.20% | 1.0883 | +22.54% | 0.8990 | $9,547,473 |
| Coeff ≤5 (max_impact) | +77.20% | 1.0883 | +22.54% | 0.8990 | $9,547,473 |
| Regime (impact=1.0) | +77.21% | 1.0884 | +22.54% | 0.8990 | $11,682,341 |
| Coeff 100 | +74.02% | 1.0560 | +21.79% | 0.8662 | $95,475 |
| Coeff 200 | +44.90% | 0.9681 | (must re-run) | (must re-run) | (must re-run) |
| Coeff 400 | +40.60% | 0.8899 | (must re-run) | (must re-run) | (must re-run) |
| Coeff 500 | +38.49% | 0.8497 | (must re-run) | (must re-run) | (must re-run) |
| Coeff 600 | +36.41% | 0.8089 | (must re-run) | (must re-run) | (must re-run) |
| Coeff 800 | +10.37% | 0.2159 | (must re-run) | (must re-run) | (must re-run) |
| Coeff 1000 | +7.52% | 0.1325 | +2.88% | **−0.1899** | $14,969 |
| Impact=0 | +77.23% | 1.0886 | +22.55% | 0.8992 | N/A |

**All per-period max gross_book = 1.0, net/fw exposure = 1.000 in normalized results.**

---

**End of REGENERATION_PLAN.md** — This plan is the single source of truth for the overwrite session. Execute commands exactly as specified; do not improvise.