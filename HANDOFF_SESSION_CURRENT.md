Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 279 — §28 non-uniform detected mapping cross-entry parity on n=300 panel)

Executed session 278's recorded next task (§28). **No production-code change this session.** Two files changed:

- **Pre-registration §28** in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`, written before the pin (probe first, decision rule locked): the n=300 fixture decision, mapping construction, probe requirements, parity assertions, and falsification criteria. Verification-completion paragraph appended after the runs below.
- **One sibling pin** `test_cross_entry_point_book_parity_nonuniform_detected_mapping` in `skills/quantitative-backtesting/tests/test_regime_participation_caps.py` (+ session-279 module-docstring paragraph): same `_panel_dict(n=300)` panel in dict and `wf_module._dict_to_multiindex(panel)` forms, same cross-sectional-momentum target book (`strategy_target_weights`), aligned nonzero economics (commission 2e-4, slippage 1e-4, borrow 0.03, funding 0.03, `impact_coefficient=0.1`, `adv_window=20`, capital 100000, `impact_aggregation="panel"`, latency 0, fill 1.0, leverage 1.0) through both `_run_backtest_direct_args(panel_pricing="book", ...)` and `_calculator_book_run(..., book_weights=...)`. Cases: (a) unset, (b) non-uniform detected mapping (`bear_low: 1.5e-4`, `bull_high: 5e-5`, `sideways_high: 8e-5`, `bear_high: 2e-4`), (c) flat-low `5e-5` (min of mapped), (d) flat-high `2e-4` (max of mapped). Per form × case: aligned `.equals` + `sum|Δ| == 0`, raw index relation pinned (exactly one extra leading `run_backtest` bar, 0.0); non-uniform mapped differs from both flat controls within each entry point; every capped case differs from unset.

**Preconditions verified:** on `_panel_dict(n=300)` the detector emits `unknown` 199 + `bear_low` 52 + `bull_high` 27 + `sideways_high` 16 + `bear_high` 6 on aligned calculator bars in both forms (first-asset detection agrees). Four non-unknown labels → ≥2 distinct mapped rates satisfied. The mapping rates vary across labels; flat-low=5e-5, flat-high=2e-4; mapped series differs from both on aligned bars. On trading bars (held-book weight changes), the bear_low regime (rate 1.5e-4) differs from both flat controls.

## Verified (actually run this session)

- **Probes (re-probed — §28 numbers not trusted blindly):** labels as above (dict and MultiIndex first-asset emission agree). All four cases parity-exact on the aligned intersection in both forms (`sum|Δ| = 0.0`; cross-entry equality holds). Raw index relation unchanged in both forms (`run_backtest` 119 = calculator 118 + one leading 0.0 bar). Discrimination non-vacuous in both forms/entry points: non-uniform mapped vs flat-low and flat-high differ; mapped vs unset `sum|Δ| ≈ 0.7395`.
- **New pin:** passed first run (6.81s). **Caps file: 92 passed** (91 → 92). Combined `test_run_backtest.py` + both liquidity files + adjustment/PIT guards + both run_backtest opt-in guards = **164 passed**. Walk-forward subsets on `test_walk_forward.py`, each in its own call with a raised timeout: `estimate_capacity or participation` **42**, `monte_carlo` **16**, `optimize` **15**, `-k book` **21** (all unchanged). `git diff --check` clean. Venv: repo `./venv` (Python 3.14.4). `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–278, carried forward) Build benchmark series on the panel index explicitly; do not hardcode split bars; do not combine CPCV-heavy suites in one 120s call; probe actual artifacts before asserting; do not let a falsification rest on a proxy asserted only for positivity; recreate/verify the venv before comparing numbers; grep/probe the actual gap before trusting handoff wording; engage the causal full-history `regime_series` for the mapping alone or short windows silently no-op; anchor every multi-site edit on the assignment line + first positional args, then check `git diff` hunk headers before running tests; do not reassociate the sqrt `max_impact` formula; do not probe sqrt vs a linear control (sqrt changes the market-impact *cost model* itself — cross-entry sqrt-vs-sqrt equality is the discriminating assertion, as pinned in §25 at zero costs and §27 under nonzero costs); flat-cap gates cannot use `impact_coefficient=0` in the calculator (validation raises); do not ship a slice whose new pins were never run (§§19, §21); presence of a capacity bind is not a returns bind; in-process side-by-side loading of two module versions is unreliable — use separate processes; do not re-implement a slice HEAD already shipped (`git show --stat HEAD` + grep first); the two book caps' bounds have constant ratio, so combined probes cannot make both bite independently; raw `.equals` across entry points is wrong (1-bar warmup lead by design — align on intersection, pin the index relation); aligning economics is mandatory for a cross-entry probe (harness defaults differ), otherwise divergence measures harness defaults, not cap mirroring; chaining several walk-forward subsets in one default 120s bash call times out (session 277).
- (Session 278) Do not attempt a non-uniform detected mapping on the 120-bar `_panel_dict()`: the detector emits only `unknown` there (`trend_ma_long=200` > fixture length), so any such pin is vacuous by construction. Also: appending to the §26/§27 preregistration tails needs unique-anchor context (verification-plan tails are near-identical), and a trailing blank line at EOF fails `git diff --check` — trim to exactly one final newline.
- (Session 279) The cross-sectional momentum book on the n=300 panel only trades on 4 bars after warmup (1 in unknown, 3 in bear_low). The non-uniform mapping's discrimination comes from the bear_low rate (1.5e-4) differing from both flat controls (5e-5 and 2e-4). Do not assume the book trades across all emitted regimes — verify trading bars explicitly. The flat-low/flat-high controls must be set to the min/max of the mapped rates to ensure the mapped series differs from both on trading bars.

## What remains unresolved

- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains open; borrow-cost audit detail is RESOLVED & VERIFIED for the short-capable TSMOM triple. Do not re-open chronology-locked final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.
- The regime-dependent participation caps framework is complete across all threading slices (§5–§23) and cross-entry parity pins (§25–§28). No further regime-cap work is planned unless a new methodological gap is identified.

## One precise next task

**No further regime-cap cross-entry parity tasks remain.** The falsification chain (64/64 NOT SUPPORTED) is complete. The next session should either:
1. Address the remaining open item (§8.5 crypto funding-rate limitation) if a data source becomes available, or
2. Begin a new methodological preregistration for a different quantitative research question (e.g., signal definition, portfolio construction, risk management, or validation methodology improvement).

If continuing regime-cap work is desired, a candidate would be: validate the regime-dependent participation cap against a known liquidity event (the §8.3 first bullet deferred since the initial slice), which requires committing a real liquidity-event dataset and defining the validation criteria.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
