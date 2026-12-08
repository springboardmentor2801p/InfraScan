import json
from pathlib import Path

names = [
    "06_rdd_india_yolo_final_colab.ipynb",
    "02_yolo_detection_training.ipynb",
    "03_rdd2022_cloud_recovery_and_audit.ipynb",
    "06_rdd_yolo_final_staged_gpu.ipynb",
]
root = Path(__file__).resolve().parent
for name in names:
    p = root / name
    nb = json.loads(p.read_text(encoding="utf-8"))
    print("====", name, "cells", len(nb["cells"]))
    for i, c in enumerate(nb["cells"]):
        src = "".join(c["source"])
        first = src.strip().splitlines()[0][:180] if src.strip() else "(empty)"
        print(f"{i:02d} {c['cell_type'][:4]} L{len(src.splitlines()):4d} {first}")
    print()
