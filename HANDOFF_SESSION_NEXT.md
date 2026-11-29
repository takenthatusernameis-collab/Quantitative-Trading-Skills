# Handoff — Session Next — Cross-sectional momentum hypothesis test on real triple executed; pair vs triple comparison complete

## Prior assignment executed
Ran the cross-sectional momentum falsifiable hypothesis test on the committed three-asset panel (AAPL / MSFT / GOOGL), offline, committed fixtures only. Executed full test suite including baseline, benchmark-aware, cost sensitivity, elevated cost, parameter sensitivity, and borrow/funding sweeps. Also ran the MSFT/GOOGL pair for direct comparison.

## Results (evidence)

### Baseline Test (2 criteria, advertised 3bps round-trip)

| Panel | Verdict | Sharpe | Total Return | Sharpe Criterion | Return Criterion |
|-------|---------|--------|--------------|------------------|------------------|
| MSFT/GOOGL (pair) | **SUPPORTED** | 0.7699 | +16.04% | PASS | PASS |
| AAPL/MSFT/GOOGL (triple) | **NOT SUPPORTED** | -0.0609 | +1.03% | **FAIL** | PASS |

**Key finding**: Adding AAPL flips the baseline verdict from SUPPORTED to NOT SUPPORTED. The triple's Sharpe collapses from +0.77 to -0.06.

### Benchmark-Aware Test (4 criteria, MSFT buy-and-hold, 6 parameter trials)

| Panel | Verdict | Sharpe | Return vs Bench | Deflated Sharpe p | Alpha p | All 4 Criteria |
|-------|---------|--------|-----------------|-------------------|---------|----------------|
| MSFT/GOOGL (pair) | NOT SUPPORTED | 0.7699 | +16.04% vs +17.11% | 0.8521 | 0.3076 | PASS, FAIL, FAIL, FAIL |
| AAPL/MSFT/GOOGL (triple) | NOT SUPPORTED | -0.0609 | +1.03% vs +17.11% | 0.9748 | 0.8213 | FAIL, FAIL, FAIL, FAIL |

Both panels fail benchmark-aware criteria. The pair passes Sharpe but fails benchmark alpha (14.09%, p=0.31) and multiple-testing correction. The triple fails all four.

### Cost Sensitivity Sweep (ascending costs, 2 baseline criteria)

| Panel | Frictionless | 1bp comm | Advertised (3bps) | 10bps round-trip | Verdict Pattern |
|-------|--------------|----------|-------------------|------------------|-----------------|
| MSFT/GOOGL (pair) | SUPPORTED (0.84, 17.5%) | SUPPORTED (0.82, 17.0%) | **SUPPORTED** (0.77, 16.0%) | SUPPORTED (0.48, 10.2%) | **STABLE SUPPORTED** |
| AAPL/MSFT/GOOGL (triple) | SUPPORTED (0.04, 2.3%) | SUPPORTED (0.01, 1.9%) | **NOT SUPPORTED** (-0.06, 1.0%) | NOT SUPPORTED (-0.47, -3.9%) | **CHANGES: S→NS at 3bps** |

**Key finding**: Pair verdict stable across all cost levels. Triple flips from SUPPORTED to NOT SUPPORTED exactly at the advertised 3bps level.

### Elevated Cost Sweep (ascending above advertised)

| Panel | 3bps | 10bps | 30bps | 60bps | Verdict Pattern |
|-------|------|-------|-------|-------|-----------------|
| MSFT/GOOGL (pair) | SUPPORTED | SUPPORTED | SUPPORTED | SUPPORTED | **STABLE SUPPORTED** |
| AAPL/MSFT/GOOGL (triple) | NOT SUPPORTED | NOT SUPPORTED | NOT SUPPORTED | NOT SUPPORTED | **STABLE NOT SUPPORTED** |

### Parameter Sensitivity Sweep (6 pre-registered settings)

| Panel | Advertised (20,0.5,0.5) | Lookback=10 | Lookback=30 | Tighter q (0.4) | Asym q (0.6/0.4) | Lookback=15 | Verdict Pattern |
|-------|-------------------------|-------------|-------------|-----------------|------------------|-------------|-----------------|
| MSFT/GOOGL (pair) | SUPPORTED (0.77, 16%) | SUPPORTED (0.25, 5.8%) | SUPPORTED (2.23, 49%) | SUPPORTED (0.77, 16%) | SUPPORTED (1.47, 30%) | SUPPORTED (0.46, 9.7%) | **STABLE SUPPORTED** |
| AAPL/MSFT/GOOGL (triple) | NOT SUPPORTED (-0.06, 1%) | SUPPORTED (0.11, 3.1%) | SUPPORTED (1.15, 16%) | NOT SUPPORTED (-0.06, 1%) | NOT SUPPORTED (-0.06, 1%) | NOT SUPPORTED (-0.18, -0.5%) | **CHANGES: not robust** |

**Key finding**: Pair verdict stable across entire grid. Triple verdict flips: advertised setting fails, but lookback=10 and lookback=30 pass — sensitivity demonstrated, not robust.

### Borrow/Funding Cost Sweep (ascending annualized rates)

| Panel | 0%/0% | 1%/1% | 3%/3% | 5%/5% | Verdict Pattern |
|-------|-------|-------|-------|-------|-----------------|
| MSFT/GOOGL (pair) | SUPPORTED (0.77, 16%) | SUPPORTED (0.74, 15%) | SUPPORTED (0.68, 14%) | SUPPORTED (0.61, 13%) | **STABLE SUPPORTED** |
| AAPL/MSFT/GOOGL (triple) | NOT SUPPORTED (-0.06, 1%) | NOT SUPPORTED (-0.09, 0.7%) | NOT SUPPORTED (-0.15, -0.1%) | NOT SUPPORTED (-0.21, -0.8%) | **STABLE NOT SUPPORTED** |

**Key finding**: Pair stable SUPPORTED even at 5%/yr borrow+funding. Triple stable NOT SUPPORTED, degrades further with costs.

## What was actually verified (evidence)
- Test file: `skills/quantitative-backtesting/tests/test_cross_sectional_momentum_hypothesis_real_triple_aapl_msft_googl.py` → exit 0
- All sweeps executed without error; monotonic degradation assertions passed for both panels
- Offline only: committed fixtures under `skills/quantitative-backtesting/assets/example_data/real_market_data/`
- No live network; no fabricated data; verdicts are falsification outcomes only

## Summary: Does the third asset (AAPL) change the falsification outcome?
**Yes, decisively.** The MSFT/GOOGL pair passes the baseline falsification criteria (Sharpe > 0, Return > 0) at advertised costs and across all sensitivity sweeps. The AAPL/MSFT/GOOGL triple fails the baseline Sharpe criterion at advertised costs, and the verdict is NOT SUPPORTED across all elevated cost, borrow/funding, and benchmark-aware sweeps. Parameter sensitivity shows the triple's advertised setting is not robust (lookback=10/30 pass but were not pre-registered as primary). The pair's results are robust; the triple's are not.

This is a methodological finding about the committed fixtures, not a claim about any live market.

## What remains unresolved
- The hypothesis is NOT SUPPORTED on the committed triple panel under advertised costs and benchmark-aware criteria
- Parameter sensitivity shows advertised setting is not robust; some alternatives pass but were not pre-registered as primary
- Data provenance for real_market_data CSVs still blocked offline (methodologically correct: no SUPPORTED verdicts on committed fixtures)

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 tests/<file>.py` directly
- `background_process` hides the repo; run tests in foreground
- Do not fabricate or edit pinned data hashes

## One precise next task
Document the cross-sectional momentum pair vs triple comparison as a worked example in the quantitative-backtesting skill's references or examples, showing how adding a third asset can change falsification outcomes. This demonstrates the methodology's sensitivity to panel composition — a core research question. Anchor: `skills/quantitative-backtesting/examples/cross_sectional_momentum_hypothesis.py` FIXTURES list and test outputs above.