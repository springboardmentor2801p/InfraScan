from pathlib import Path

INDIA_DIR = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\Rda200_EDA_work\India")
if not INDIA_DIR.exists():
    INDIA_DIR = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\Rda200\India")

print(f"Targeting: {INDIA_DIR}")
subdirs = [p.name for p in INDIA_DIR.iterdir() if p.is_dir()]
print(f"Subdirectories: {subdirs}")
files = list(INDIA_DIR.glob("*.*"))[:5]
print(f"Direct files: {[f.name for f in files]}")

# Check for images and annotations folders
for sub in ["images", "annotations", "Annotations", "JPEGImages"]:
    p = INDIA_DIR / sub
    if p.exists():
        print(f"Found subfolder '{sub}': {len(list(p.glob('*.*')))} items")