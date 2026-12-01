# Audit — regime-aware impact/capacity is INERT at the published 6-month test window

> **Status (Session 193): RESOLVED.** The precise fix below is implemented in
> `walk_forward.py`: `walk_forward_analysis` computes the causal combined-regime
> labels once on the full point-in-time history and threads them into
> `_calculate_strategy_returns` / `_window_book_capacity` /
> `_effective_impact_coefficient` via a new optional `regime_series` arg. A
> non-`_vol` dict now binds `capacity_book` and returns at 6-month windows
> (capacity_book $5,601,223 → $6,454; return -0.0637 → -0.5983). The default
> (`None`) path is byte-identical. See `comparison.md` Finding 2 and
> `tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`.
>
> **Session 194:** the three `results_capacity_impact_cost/*_regimeimpact/`
> artifacts are now **regenerated** with the correct non-`_vol` dict
> `{"bull_low":0.5,"bear_high":1.0}`. `capacity_book` moves off the baseline
> (+22.4% for all three) and `total_oos_return` changes in the 4th–5th decimal;
> the default (dict omitted) path is byte-identical to `git HEAD`.

Session 192. Evidence-based correction of the "capacity_book is now regime-aware
(fixed; verified)" claim in `comparison.md` (Finding 2) and
`HANDOFF_SESSION_191.md`. **No defaults, no pinned numbers, and no committed
artifact values were changed by this audit.** The only code change is a new
regression test that pins the true behaviour.

## TL;DR

`detect_combined_regime` needs **more than 200 trading days** of history to emit
anything other than `unknown` (200-day trend MA + 63-day vol window). The
published `results_capacity_impact_cost/*_regimeimpact/` artifacts were produced
with `--train-months 12 --test-months 6`, i.e. **~125-trading-day test windows**.
On those windows the detector returns `unknown` for every bar, which is not a key
in any realistic `--regime-impact-coefficients` dict, so the `fillna(base)`
fallback leaves the effective coefficient at the flat base. The regime dict
therefore changes **nothing** for `capacity_book` or returns. Only the **basket**
capacity (computed on the full series) responds.

## Evidence (all reproducible offline on the committed triple panel)

### 1. Short windows are all-`unknown` (root cause)
`detect_combined_regime(AAPL.close.iloc[:n])` unique labels:

| window rows | unique labels |
|---|---|
| 120 / 125 / 127 | `['unknown']` |
| 200 | `['bull_low', 'unknown']` |
| 1507 (full) | `['bear_high','bear_low','bull_high','bull_low','sideways_high','sideways_low','unknown']` |

### 2. Effective coefficient ignores the dict on a short window
`_effective_impact_coefficient(short_close_125, short_vol_125, 20, 1.0, {"bull_low":1000,"bear_high":1000})` → **1.0** (base).
Same call on the full series → **708.86** (binds).

### 3. End-to-end walk-forward at the artifact config (6-month windows)
`walk_forward_analysis` (book pricing, `impact_coefficient=1.0`,
`regime_impact_coefficients={"bull_low":1000,"bear_high":1000}` vs `None`):

| quantity | flat (`None`) | regime dict | binds? |
|---|---:|---:|---|
| `capacity_book` | $5,601,223 | $5,601,223 | **no** |
| `total_oos_return` | -0.0637060221 | -0.0637060221 | **no** |
| `capacity.impact_capacity` (basket) | $14,609,278 | $20,610 | **yes** |

(The $5.6M book capacity uses the test's narrow `lookback=[20]` grid; the
committed artifacts use `lookback=[20,60,120]` → $11.2M. The *flatness* is the
point, not the absolute level.)

Pinned by `tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`
(4 passed, ~36 s).

## Why the existing test did not catch this
`tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py` uses
`TEST_MONTHS=12` (~250 trading days > 200-day MA). At 12 months the detector
emits real labels, the dict binds, and `capacity_book` falls — so the test
passes. It does **not** exercise the 6-month configuration the published
artifacts actually use. The "fix" is real but only for windows longer than the
200-day trend MA.

## Label scheme (correcting the record)
`detect_combined_regime` emits **non-`_vol`** labels (`bull_low`, `bear_high`,
…) because `VolatilityRegime` values are `"low"`/`"high"` and the trend value is
`"bull"`/`"bear"`/`"sideways"` (regime_detection.py:24-36, 219). Its docstring
(line 202) misleadingly shows `_vol` names. Consequences:

* `comparison.md` Finding 1 ("detector only ever emits `*_vol` names; `bull_low`
  is invalid") is **backwards** — the opposite is true.
* The `_vol` dict used for the committed Part (b) artifacts
  (`{"bull_low_vol":0.5,"bear_high_vol":1.0}`) matches **no** label on any path
  and is a complete no-op (verified: an all-`1000` `_vol` dict leaves both
  `capacity_book` and returns byte-identical to baseline).
* Both the returns path (`book_market_impact_cost`, utils.py:863) and the book
  capacity path (`_effective_impact_coefficient`, walk_forward.py:4388) key off
  the same `detect_combined_regime` output; there is **one** label scheme, not
  two. `HANDOFF_SESSION_191.md`'s "non-`_vol` for capacity / `_vol` for returns"
  split is incorrect.

## What this means for the published artifacts
The committed `*_regimeimpact/` artifacts are **baseline duplicates**: the `_vol`
dict never bound, so their `capacity_book` ($11.2M etc.) and returns equal the
measurement-only baseline exactly. They are not "regime-aware" in any observable
way. Regenerating them with the current code and the same `_vol` dict would
produce byte-identical files; regenerating with non-`_vol` names would still
leave `capacity_book` flat (short-window bug) and move only the basket capacity.

## Precise fix for the next session (not done here)
Make regime detection for the **book capacity** and **returns** paths use the
full point-in-time history instead of the truncated fold window, mirroring the
basket path (`estimate_capacity` detects on the full `data` and reindexes):

1. In `walk_forward_analysis` (walk_forward.py:617) compute the full-series
   regime once from `data` (first asset's close) when
   `regime_impact_coefficients` is non-empty.
2. Thread it into `_window_book_capacity` → `_effective_impact_coefficient`
   (new optional `regime_series` arg; when provided, `reindex(close.index)`
   instead of re-detecting on the short window).
3. Do the same for `_calculate_strategy_returns` (walk_forward.py:3387, the
   `regimes = detect_combined_regime(regime_close)` at ~3580): pass the
   full-series regime slice so the returns path binds at 6-month windows.
4. Flip `test_capacity_book_flat_at_6m_while_basket_capacity_binds` to assert
   `capacity_book` now **drops** (and returns move) at 6 months, and update
   `comparison.md` Finding 2 accordingly.

Default path (`regime_impact_coefficients=None`) must stay byte-identical — the
change only activates when a non-empty dict is supplied, so every published
non-regime number is unaffected.

## Reproduction
```bash
cd skills/quantitative-backtesting
python3 -m pytest tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py -v
# root-cause one-liners:
python3 - <<'PY'
import pandas as pd, sys; sys.path.insert(0,'scripts')
from regime_detection import detect_combined_regime
c=pd.read_csv('assets/example_data/real_market_data/AAPL.csv',parse_dates=['date']).set_index('date')['close']
print(sorted(detect_combined_regime(c.iloc[:125]).unique()))   # ['unknown']
print(sorted(detect_combined_regime(c).unique()))               # real labels
PY
```