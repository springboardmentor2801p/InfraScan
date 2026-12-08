from pathlib import Path

ROOT = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan")

print("=" * 60)
print("INFRASCAN LOCAL DATASET AUDIT")
print("=" * 60)

for folder_name in [
    "Concrete Crack Images for Classification",
    "SDNET2018",
    "Rda200"
]:
    target = ROOT / folder_name
    if target.exists():
        subdirs = [p.name for p in target.iterdir() if p.is_dir()]
        files = list(target.glob("*.*"))[:5]
        print(f"\n[FOUND] {folder_name}")
        print(f"  Subdirectories: {subdirs[:8]}")
        print(f"  Sample files  : {[f.name for f in files]}")
    else:
        print(f"\n[MISSING] {folder_name}")
print("=" * 60)