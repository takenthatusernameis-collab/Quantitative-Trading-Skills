# Pre-registration: Family-wise max-t minimum-effect / power

Measurement-only. Uses committed family-wise max-t SEs and c=2.7022011904205048.
mde_sim_95_50pct_power = c * se_12
mde_sim_95_80pct_power = (c + z_80) * se_12
power_sim_0_005 = Phi((0.005 - c*se_12)/se_12) + Phi((-0.005 - c*se_12)/se_12)
Descriptive approximations, not bootstrap power simulation, not family-wise significance claim.
No bootstrap rerun.
EOF