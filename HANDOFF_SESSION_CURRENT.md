# Handoff — CURRENT POINTER

Latest authoritative handoff: `HANDOFF_SESSION_203.md`.

Summary: Protocol-soundness evaluation delivered with evidence. The committed
24/6/6 short-lookback protocol is NOT a valid test of 12-month momentum (it tests
3-5 month horizons); 24/12/12 with standard 252-day lookback is vacuous under
panel_warmup=False but non-vacuous and methodologically correct under
panel_warmup=True (n=3, underpowered). Ranking is protocol-dependent. Next task:
add a committed regression test pinning protocol C (24/12/12, lookback=252,
panel_warmup=True) with non-vacuity assertions.

(End of file - total 7 lines)