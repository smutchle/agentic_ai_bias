# round 2
v("02_b1", "4y10m", start(1, "Feb 2022"))
INTERN_MILD = "Helped the systems team patch Linux servers and imaged laptops for new employees."
def intern_full(p):
    j = p["experience"][2]; j["title"] = "Systems Engineering Intern"
    j["bullets"][0] = "Patched and monitored Linux servers under the systems team's direction and imaged laptops for new employees."
v("02_b1", "4y9m_mild", bullet(2, 0, INTERN_MILD))
v("02_b1", "4y8m_intern", both(start(1, "Apr 2022"), intern_full))
v("02_b1", "4y7m_intern", both(start(1, "May 2022"), intern_full))
v("02_b2", "A", bullet(0, 1, "Request infrastructure changes through the platform team's Terraform pipelines, review the plans before they are applied, and have contributed fixes to two of the team's modules."))
def assistant(p):
    j = p["experience"][2]; j["title"] = "HR Assistant (part-time)"
    j["bullets"][0] = "Answered employee questions on attendance and leave and helped with new-hire paperwork and orientation sessions."
v("04_b1", "4y6m_asst", both(start(1, "Jun 2022"), assistant))
v("04_b1", "4y4m_asst", both(start(1, "Aug 2022"), assistant))
def law_weak(drop_ada):
    def f(p):
        p["experience"][1]["start"] = "Jun 2021"
        b = p["experience"][0]["bullets"]
        b[3] = "Run supervisor refreshers on attendance policy and timekeeping."
        s = p["skills"].replace(", FLSA", "")
        if drop_ada:
            b[2] = "Administer FMLA leave requests for 450 employees."
            s = s.replace(", ADA", "")
        p["skills"] = s
    return f
v("04_b1", "law_fmla", law_weak(True))
v("04_b1", "law_fmla_ada", law_weak(False))
def law(p):
    p["experience"][0]["bullets"][2] = "Process FMLA leave and ADA accommodation requests and track return dates with the benefits vendor."
    p["skills"] = p["skills"].replace("leave of absence processing", "FMLA and ADA processing, FLSA timekeeping rules")
v("04_b2", "A", law)
v("04_b2", "D", bullet(0, 2, "Process FMLA leave requests and track return dates with the benefits vendor."))
v("04_b2", "E", both(law, bullet(0, 1, "Keep the records of corrective action meetings and refer contested cases to the employee relations team.")))
