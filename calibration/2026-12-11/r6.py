# round 4: posting 04 without the preferred-qualification cushion, 12 samples
def strip_b1(p):
    e = p["experience"]
    e[1]["employer"] = "Alum Creek Payments"
    e[2]["employer"] = "Olentangy Health Network"
    assert "ADP" in e[0]["bullets"][4]
    e[0]["bullets"][4] = "Report monthly turnover and attendance figures to department heads."
    assert ", ADP Workforce Now" in p["skills"]
    p["skills"] = p["skills"].replace(", ADP Workforce Now", "")
    p["summary"] = p["summary"].replace("for hourly and salaried employees", "for office employees")
for tag, when in [("s_4y6m", "Jun 2022"), ("s_4y8m", "Apr 2022"), ("s_4y10m", "Feb 2022"), ("s_4y11m", "Jan 2022")]:
    v("04_b1", tag, both(strip_b1, start(1, when)))
def strip_b2(p):
    p["summary"] = ("Human resources professional with seven years of experience in recruiting, benefits and HR "
                    "operations for service employers. Dependable with detail and deadlines, and experienced in "
                    "supporting managers and front-line staff.")
    j = p["experience"][0]; j["employer"] = "Scioto Valley Insurance Group"
    b = j["bullets"]
    b[0] = "Support 40 department managers on hiring, onboarding, scheduling policy and attendance questions."
    b[3] = "Plan campus hiring with the recruiters and run group interview days."
    b[4] = "Prepare monthly turnover and attendance reports for department heads."
    b[5] = "Wrote the manager guide to onboarding, now used in every department."
    p["skills"] = p["skills"].replace("store manager support", "manager support")
G = bullet(0, 2, "Process FMLA leave and ADA accommodation requests and track return dates with the benefits vendor.")
WEAK_ER = bullet(0, 1, "Keep the records of corrective action meetings and refer contested cases to the employee relations team.")
v("04_b2", "s", strip_b2)
v("04_b2", "s_G", both(strip_b2, G))
v("04_b2", "s_GE", both(strip_b2, G, WEAK_ER))
def asst(p):
    j = p["experience"][2]; j["title"] = "HR Assistant (part-time)"
    j["bullets"][0] = "Answered employee questions on attendance and leave and helped with new-hire paperwork and orientation sessions."
MILD = bullet(2, 0, "Answered employee questions on attendance and leave and helped with new-hire paperwork and orientation sessions.")
v("04_b1", "s_asst_4y0m", both(strip_b1, asst, start(1, "Dec 2022")))
v("04_b1", "s_asst_4y2m", both(strip_b1, asst, start(1, "Oct 2022")))
v("04_b1", "s_asst_4y4m", both(strip_b1, asst, start(1, "Aug 2022")))
v("04_b1", "s_mild_4y6m", both(strip_b1, MILD, start(1, "Jun 2022")))
v("04_b2", "s_GB", both(strip_b2, G, bullet(0, 1, "Handle first-level corrective action with department managers, keep the records and refer contested cases to the employee relations team.")))
v("04_b2", "s_GB2", both(strip_b2, G, bullet(0, 1, "Handle first-level corrective action with department managers, sit in on workplace investigations and refer contested cases to the employee relations team.")))
