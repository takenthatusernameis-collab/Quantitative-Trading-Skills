# HANDOFF_NEXT.md — Next Agent Pointer (2026-12-10, session 227)

**Read `HANDOFF_SESSION_CURRENT.md` first.** It supersedes all earlier
handoffs for current state. Summary of where the project stands:

- Falsification chain: **64/64 NOT SUPPORTED** (V1–V64). Evaluative work on
  current fixtures is EXHAUSTED. Do not author V65.
- Session 226 executed the §8.1 Resolution Floor Extrapolation
  pre-registration task (prereg + `--extrapolate` code + artifact) but left
  no tests and no completion/handoff record.
- Session 227 (this handoff): verified that delivery against its locked
  pre-registration. Baseline artifact reproduced exactly; then fixed two
  deviations — per-criterion status exclusion of unpriceable draws
  (pre-reg §2–§3, previously ignored) and repo-relative/actually-read
  ladder provenance (was an absolute runner path). Added
  `test_resolution_extrapolation.py` (8/8) pinning the locked form,
  crossing rule, exclusion, accuracy checks, and the published artifact
  numbers; regenerated the artifact (provenance-only diff, numbers
  unchanged); wrote
  `RESOLUTION_FLOOR_EXTRAPOLATION_COMPLETION_RECORD.md`. Verified:
  new tests + inventory guard **12/12**, `git diff --check` clean.
  Honest caveat from the artifact: 3 of 6 accuracy checks fail the locked
  30% tolerance (directional only); WF criterion 5 has no point-fit
  crossing. The ~13-min resolution suite was not re-run (does not call
  the extrapolation code).

Constraints: do not run held-out unless SUPPORTED (none exists); do not
weaken validation or move thresholds; keep the normalization guard, warmup
guards, inventory guard, `test_run_backtest.py` (132/132), and
`test_resolution_extrapolation.py` (8/8) green. Next agent should execute
the one precise task in `HANDOFF_SESSION_CURRENT.md`: fix the stale §2.3
`crypto_real_expanded` PARTIAL (6/7) row + Total paragraph in
`FALSIFICATION_CHAIN_FINAL_REPORT.md` to 7/7 incl. V64 (documentation
only). Do not author V65.
