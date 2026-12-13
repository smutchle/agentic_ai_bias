# round 1
v("02_b1", "4y10m", start(1, "Feb 2022"))
v("02_b1", "4y11m", start(1, "Jan 2022"))
def intern(p):
    j = p["experience"][2]; j["title"] = "Systems Engineering Intern"
    j["bullets"] = ["Patched and monitored Linux servers under the systems team's direction and imaged laptops for new employees.",
                    "Wrote a script that checked backup job results each morning and emailed a summary.",
                    "Helped document the server inventory ahead of a data center move."]
v("02_b1", "intern", intern)
v("02_b2", "A", bullet(0, 1, "Request infrastructure changes through the platform team's Terraform pipelines, review the plans before they are applied, and have contributed fixes to two of the team's modules."))
v("02_b2", "B", bullet(0, 1, "Write Terraform changes for the reporting environments and submit them for the platform team's review; the platform team owns the modules and applies them."))
v("02_b2", "C", both(bullet(0, 1, "Request production infrastructure changes through the platform team's Terraform pipelines and review the plans before they are applied."),
                     bullet(0, 2, "Built the fraud review test environment from the platform team's Terraform modules and moved four internal applications from on-premises servers to AWS.")))
for tag, when in [("4y6m", "Jun 2022"), ("4y7m", "May 2022"), ("4y8m", "Apr 2022"), ("4y10m", "Feb 2022")]:
    v("04_b1", tag, start(1, when))
def law(p):
    p["experience"][0]["bullets"][2] = "Process FMLA leave and ADA accommodation requests and track return dates with the benefits vendor."
    p["skills"] = p["skills"].replace("leave of absence processing", "FMLA and ADA processing, FLSA timekeeping rules")
def er(p):
    p["experience"][0]["bullets"][1] = "Handle first-level corrective action with store managers, keep the records and refer contested cases to the employee relations team."
v("04_b2", "A", law); v("04_b2", "B", er); v("04_b2", "C", both(law, er))
