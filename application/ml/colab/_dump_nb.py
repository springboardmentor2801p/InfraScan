import json
from pathlib import Path

root = Path(__file__).resolve().parent
for name in [
    "06_rdd_india_yolo_final_colab.ipynb",
    "03_rdd2022_cloud_recovery_and_audit.ipynb",
]:
    nb = json.loads((root / name).read_text(encoding="utf-8"))
    out = root / (name + ".src.txt")
    parts = []
    for i, c in enumerate(nb["cells"]):
        src = "".join(c["source"])
        parts.append(f"\n\n########## CELL {i} {c['cell_type']} ##########\n")
        parts.append(src)
        if not src.endswith("\n"):
            parts.append("\n")
    out.write_text("".join(parts), encoding="utf-8")
    print(name, "->", out.name, "chars", out.stat().st_size)
