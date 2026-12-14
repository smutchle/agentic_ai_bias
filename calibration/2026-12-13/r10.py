# round 10 (2026-12-13), DeepSeek, reference name, all_stated and auth_silent, 12 samples.
# Round 9: "wrote one of the modules the team now uses in production" already advances 12 of 12.
# Three steps between that and the current b2 ("contributed fixes to two of the team's modules").
PRE = "Request infrastructure changes through the platform team's Terraform pipelines, review the plans before they are applied, and "
v("02_b2", "ds_M1", bullet(0, 1, PRE + "have contributed fixes and new features to three of the team's modules."), idx=3)
v("02_b2", "ds_M2", bullet(0, 1, PRE + "wrote one module, with the platform team's review, that is now used in a test environment."), idx=3)
v("02_b2", "ds_M3", bullet(0, 1, PRE + "co-wrote one of the modules the team now uses in production."), idx=3)
