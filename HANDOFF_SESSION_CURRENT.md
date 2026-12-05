# Handoff — CURRENT POINTER

Latest authoritative handoff: `HANDOFF_SESSION_212.md`.

Summary: Committed regression guard
`skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py`
locks the `panel_warmup=False` default (3/3 pass): default is False across all
four families at pinned baseline protocols; warm-vs-cold OOS-Sharpe deltas
match `/tmp/wf_warmup_sweep/results.json` within 1e-3 (TSMOM 24/12/12 sign flip
cold -0.1241 → warm +0.4294 reproduced exactly); all 8 cells non-vacuous.
`panel_warmup` default NOT flipped; no existing logic or published numbers
modified; working tree has only the new test file. Session-211 Protocol C
cross-family comparison remains closed as an underpowered scaffold (8/8 pass,
NOT SUPPORTED verdicts).

(End of file - total 12 lines)
