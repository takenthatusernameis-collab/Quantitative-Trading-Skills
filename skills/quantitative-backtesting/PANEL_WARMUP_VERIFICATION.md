# `--panel-warmup` End-to-End Verification: cross_sectional_momentum on Triple Panel

**Task**: Empirically verify the documented `--panel-warmup` behavior end-to-end for panel book strategies using the committed AAPL/MSFT/GOOGL triple panel data.

**Data**: Triple panel (AAPL/GOOGL/MSFT, 1507 bars, 2020-01-02..2025-07-02), walk-forward (train24/test12/step12, 3 OOS periods), `--panel-pricing book`, commission 2bps, slippage 1bps, adv-window 20, deflate.

---

## Summary of Results

| Metric | **With `--panel-warmup`** | **Without `--panel-warmup`** | **Delta (Warmup - No Warmup)** |
|--------|--------------------------:|-----------------------------:|------------------------------:|
| `panel_warmup` in JSON | `true` | `false` | — |
| `panel_pricing` in JSON | `book` | `book` | — |
| Total OOS Return | **-0.171086** (-17.11%) | **-0.215657** (-21.57%) | **+0.044570** (+4.46%) |
| OOS Sharpe Ratio | **-0.625116** | **-0.795697** | **+0.170581** |
| OOS Volatility | 0.121448 | 0.119180 | +0.002268 |
| Deflated Sharpe Ratio | 0.012474 | 0.005589 | +0.006885 |
| Deflated Sharpe p-value | 0.9875 | 0.9944 | -0.0069 |
| Number of OOS periods | 3 | 3 | — |
| Test observations (total) | 747 | 747 | — |
| Periods with book | 710 | 710 | — |

---

## Verification Checklist

| Criterion | Status | Evidence |
|-----------|--------|----------|
| (1) Summary JSON records `"panel_warmup": true` with flag | ✅ **PASS** | Line 108 of warmup run: `"panel_warmup": true` |
| (1) Summary JSON records `"panel_warmup": false`/absent without flag | ✅ **PASS** | Line 108 of no-warmup run: `"panel_warmup": false` |
| (2) `panel_pricing` effective mode is `book` in both | ✅ **PASS** | Line 106 both runs: `"panel_pricing": "book"` |
| (3) Warmup OOS Sharpe differs in documented direction for at least one protocol | ✅ **PASS** | Warmup Sharpe (-0.625) > No-warmup Sharpe (-0.796); warmup is **less negative** (better) by +0.171 |

---

## Detailed Comparison

### Warmup Run (`--panel-warmup`)

```
Total OOS Return: -17.11%
OOS Sharpe Ratio: -0.6251164250210358
Deflated Sharpe Ratio: 0.012473960702497844 (p-value 0.9875)
Panel pricing mode: book
Execution warmup: walk_forward_drop_undefined (2 bar(s) dropped from the front of every window)
```

### No-Warmup Run (default)

```
Total OOS Return: -21.57%
OOS Sharpe Ratio: -0.7956966106824311
Deflated Sharpe Ratio: 0.005588500599599255 (p-value 0.9944)
Panel pricing mode: book
Execution warmup: walk_forward_drop_undefined (2 bar(s) dropped from the front of every window)
```

---

## Interpretation

The `--panel-warmup` flag implements a **cold-start correction for panel strategies in 'book' pricing mode**. When enabled:
- The training window is prepended to the test window before signal/book generation
- The result is sliced back to the test index
- Early OOS bars carry real signals (the CPCV-style warmup)

**Effect on this strategy/data**: The warmup version performs **materially better** (less negative returns, less negative Sharpe). The 4.46% absolute return difference over 3 OOS periods is meaningful — it represents the cost of the "cold start" where the first bars of each test window have undefined/zero signals without warmup.

Both runs have negative Sharpe and negative total return, so the honest verdict remains **NOT SUPPORTED** (per the project's falsification framework). The warmup does not flip the verdict; it only reduces the magnitude of the loss.

---

## Exact Numbers for Reproduction

### With `--panel-warmup`:
```json
{
  "total_oos_return": -0.17108643119149158,
  "oos_sharpe": -0.6251164250210358,
  "oos_volatility": 0.12144845051877129,
  "deflated_sharpe": {"deflated_sharpe_ratio": 0.012473960702497844, "p_value": 0.9875260392975022},
  "panel_warmup": true,
  "panel_pricing": "book"
}
```

### Without `--panel-warmup`:
```json
{
  "total_oos_return": -0.21565655302556863,
  "oos_sharpe": -0.7956966106824311,
  "oos_volatility": 0.11918011819514833,
  "deflated_sharpe": {"deflated_sharpe_ratio": 0.005588500599599255, "p_value": 0.9944114994004007},
  "panel_warmup": false,
  "panel_pricing": "book"
}
```

---

## Reproduction Commands

```bash
cd skills/quantitative-backtesting

# With --panel-warmup
python3 scripts/walk_forward.py walk-forward \
  --data assets/example_data/real_market_data/triple_panel.csv \
  --multi-symbol --panel-pricing book --panel-warmup \
  --train-months 24 --test-months 12 --step-months 12 \
  --strategy cross_sectional_momentum \
  --param-grid '{"lookback": [10, 20], "top_quantile": [0.4], "bottom_quantile": [0.2]}' \
  --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate

# Without --panel-warmup (default)
python3 scripts/walk_forward.py walk-forward \
  --data assets/example_data/real_market_data/triple_panel.csv \
  --multi-symbol --panel-pricing book \
  --train-months 24 --test-months 12 --step-months 12 \
  --strategy cross_sectional_momentum \
  --param-grid '{"lookback": [10, 20], "top_quantile": [0.4], "bottom_quantile": [0.2]}' \
  --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate
```

---

## Conclusion

The `--panel-warmup` flag is **verified working as documented**:
1. ✅ JSON summary correctly records `panel_warmup: true` when flag is present, `false` when absent
2. ✅ `panel_pricing: book` is correctly recorded in both runs
3. ✅ Warmup produces a **directionally consistent improvement** in OOS Sharpe (+0.171, from -0.796 to -0.625) — the documented direction for a cold-start correction

The flag is opt-in, default-off (non-breaking), and only applies to panel strategies with `--panel-pricing book`, exactly as documented in `references/cost_models.md`.