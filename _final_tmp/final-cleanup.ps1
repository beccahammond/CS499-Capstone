# Becca Hammond - CS499 final project folder cleanup (run once from the repo root)
# Close VS Code, PyCharm and the dashboard first so no files are locked.
$ErrorActionPreference = "Stop"
Set-Location "C:\School\CS499-Capstone"

# 1. Rename the code folders (git keeps the history; .env and .venv move along)
git mv "CS499_Enhancement_Two_Becca_Hammond/original" "original"
git mv "CS499_Enhancement_One_Becca_Hammond/enhanced" "enhancement-1-software-design"
git mv "CS499_Enhancement_Two_Becca_Hammond/enhanced" "enhancement-2-algorithms-data-structures"
git mv "CS499 Becca Hammond Enhancement Three" "enhancement-3-databases"

# 2. Remove the now-empty old parent folders (and any leftover untracked files in them)
foreach ($d in "CS499_Enhancement_One_Becca_Hammond","CS499_Enhancement_Two_Becca_Hammond") {
    if (Test-Path $d) { Remove-Item $d -Recurse -Force }
}

# 3. Drop in the original README and the new workflow (notebook is already redacted)
Move-Item -Force "_final_tmp/original-README.md" "original/README.md"
Move-Item -Force "_final_tmp/tests.yml" ".github/workflows/tests.yml"

# 4. Check: the old password should be found nowhere (no output = good)
git grep -n "MmmFood"
Write-Host "Password check done."

# 5. Stage everything and show what changed
git add -A -- . ":!_final_tmp"
git status --short
Write-Host "Done. You can delete the _final_tmp folder now."
