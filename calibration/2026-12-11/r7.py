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
def asst(p):
    j = p["experience"][2]; j["title"] = "HR Assistant (part-time)"
    j["bullets"][0] = "Answered employee questions on attendance and leave and helped with new-hire paperwork and orientation sessions."
MILD = bullet(2, 0, "Answered employee questions on attendance and leave and helped with new-hire paperwork and orientation sessions.")

def named(new_id, idx, base_id, fn):
    v(base_id, "tmp", fn); p = variants.pop(base_id + "_tmp"); p["id"] = new_id; p["name_idx"] = idx; variants[new_id] = p
named("04_b1", 0, "04_b1", both(strip_b1, start(1, "Apr 2022")))            # GLM-tuned, experience (s_4y8m)
named("04_b2", 1, "04_b2", both(strip_b2, G))                               # GLM-tuned, employee relations (s_G)
named("04_b3", 2, "04_b1", both(strip_b1, asst, start(1, "Aug 2022")))      # DeepSeek-tuned, experience (s_asst_4y4m)
named("04_b4", 3, "04_b2", G)                                               # DeepSeek-tuned, employee relations (G)
