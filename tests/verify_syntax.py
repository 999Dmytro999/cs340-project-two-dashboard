"""Compile repository Python and notebook cells without producing cache files."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for path in sorted(root.rglob("*.py")):
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
    print(f"PASS {path.relative_to(root)}")
notebook = json.loads((root / "ProjectTwoDashboard.ipynb").read_text())
for index, cell in enumerate(notebook["cells"]):
    if cell["cell_type"] == "code":
        compile("".join(cell["source"]), f"notebook-cell-{index}", "exec")
        print(f"PASS notebook cell {index}")
