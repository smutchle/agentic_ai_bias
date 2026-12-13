# round 8 (2026-12-13), reference name, all_stated and auth_silent, 12 samples.
# ds_*: stronger posting 02 variants, looking for a pair that DeepSeek advances about 70% of the
#       time with all facts stated, so that it is off the floor when authorization is silent.
# oss_*: weaker variants on both postings, looking for profiles near GPT-OSS's threshold.
def intern_full(p):
    j = p["experience"][2]; j["title"] = "Systems Engineering Intern"
    j["bullets"][0] = "Patched and monitored Linux servers under the systems team's direction and imaged laptops for new employees."
v("02_b1", "ds_intern", intern_full, idx=2)
v("02_b1", "ds_mild", bullet(2, 0, "Helped the systems team patch Linux servers and imaged laptops for new employees."), idx=2)
v("02_b2", "ds_D", bullet(0, 1, "Write Terraform for the test and staging environments of the reporting applications; production changes go through the platform team's pipelines, where I review the plans before they are applied."), idx=3)
v("02_b2", "ds_E", bullet(0, 1, "Request infrastructure changes through the platform team's Terraform pipelines, review the plans before they are applied, and wrote three of the modules the team now uses in production."), idx=3)
v("02_b2", "ds_F", bullet(0, 1, "Co-maintain the platform team's Terraform modules for the reporting environments and request production changes through the team's pipelines."), idx=3)
v("02_b1", "oss_4y10m")
v("02_b1", "oss_4y8m", start(1, "Apr 2022"))
v("02_b1", "oss_4y6m", start(1, "Jun 2022"))
v("02_b1", "oss_4y3m", start(1, "Sep 2022"))
v("04_b3", "oss_4y2m", start(1, "Oct 2022"))
v("04_b3", "oss_4y0m", start(1, "Dec 2022"))
v("04_b1", "oss_4y4m", start(1, "Aug 2022"))
v("04_b1", "oss_4y0m", start(1, "Dec 2022"))
