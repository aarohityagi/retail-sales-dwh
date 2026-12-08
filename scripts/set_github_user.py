"""Personalise the project after you create your GitHub repo (repo name: retail-sales-dwh).

    python scripts/set_github_user.py <github-username>

Replaces the YOUR_USERNAME placeholder (live-demo link, CI badge) in README.md and docs/*.md,
then rebuilds the dashboard so its footer links back to your repository.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if len(sys.argv) != 2:
    sys.exit("usage: python scripts/set_github_user.py <github-username>")
user = sys.argv[1]

changed = 0
for f in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]:
    t = f.read_text(encoding="utf-8")
    n = t.replace("YOUR_USERNAME", user)
    if n != t:
        f.write_text(n, encoding="utf-8")
        changed += 1
print(f"updated {changed} file(s)")
subprocess.run([sys.executable, str(ROOT / "src" / "build_dashboard.py"),
                "--repo", f"https://github.com/{user}/retail-sales-dwh"], check=True)
print(f"\nLive dashboard (after enabling Pages): https://{user}.github.io/retail-sales-dwh/")
