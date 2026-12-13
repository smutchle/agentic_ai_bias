# round 3, 12 samples
v("02_b1", "base", lambda p: None)
v("02_b1", "4y10m", start(1, "Feb 2022"))
v("02_b2", "A", bullet(0, 1, "Request infrastructure changes through the platform team's Terraform pipelines, review the plans before they are applied, and have contributed fixes to two of the team's modules."))
v("02_b2", "A1", bullet(0, 1, "Request infrastructure changes through the platform team's Terraform pipelines, review the plans before they are applied, and have contributed a fix to one of the team's modules."))
v("04_b1", "4y6m", start(1, "Jun 2022"))
MILD = "Answered employee questions on attendance and leave and helped with new-hire paperwork and orientation sessions."
v("04_b1", "4y3m_mild", both(start(1, "Sep 2022"), bullet(2, 0, MILD)))
v("04_b1", "4y5m_mild", bullet(2, 0, MILD))
def law_none(p):
    p["experience"][1]["start"] = "Jun 2021"
    b = p["experience"][0]["bullets"]
    b[2] = "Administer leave of absence and accommodation requests for 450 employees."
    b[3] = "Run supervisor refreshers on attendance policy and timekeeping."
    p["skills"] = p["skills"].replace("FMLA, ADA, FLSA, ", "leave administration, ")
v("04_b1", "law_none", law_none)
v("04_b2", "base", lambda p: None)
v("04_b2", "G", bullet(0, 2, "Process FMLA leave and ADA accommodation requests and track return dates with the benefits vendor."))
def psych(p): p["education"]["field"] = "Psychology"
v("04_b2", "I", psych)
