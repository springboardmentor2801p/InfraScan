from pathlib import Path
from PIL import Image
from classifier_service import screening_engine

SDNET_DIR = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\SDNET2018")

print("=" * 60)
print("EVALUATING TIER-1 CLASSIFIER ON SDNET2018 STRUCTURAL BENCHMARK")
print("=" * 60)

categories = {"Bridge Decks": "D", "Pavements": "P", "Walls": "W"}

for cat_name, code in categories.items():
    cat_path = SDNET_DIR / code
    if not cat_path.exists():
        continue
    
    # Grab 25 non-cracked and 25 cracked samples if present
    subfolders = [f for f in cat_path.iterdir() if f.is_dir()]
    print(f"\n--- Sub-Structure: {cat_name} ({code}) ---")
    for sub in subfolders[:4]:
        images = list(sub.glob("*.jpg"))[:20]
        if not images:
            continue
        
        cracked_count = 0
        sound_count = 0
        for img_path in images:
            res = screening_engine.predict(str(img_path))
            if res["is_defective"]:
                cracked_count += 1
            else:
                sound_count += 1
        
        print(f"  Folder: {sub.name:<18} | Samples: {len(images):<3} | Sound: {sound_count:<3} | Cracked: {cracked_count:<3}")

print("\n" + "=" * 60)
print("SDNET2018 BENCHMARK AUDIT COMPLETE")
print("=" * 60)