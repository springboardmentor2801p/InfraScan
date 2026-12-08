import os
import sys
import hashlib
import random
from pathlib import Path
from collections import defaultdict
import pandas as pd
import numpy as np

MANIFEST_DIR = Path(r"c:\Users\kande\Downloads\infrascan\docs\milestone1_pipeline\manifests")
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def generate_sdnet_manifest():
    print("=== [1/3] Generating SDNET2018 Audit Manifest ===")
    root1 = Path(r"C:\Users\kande\Downloads\archive (3)")
    
    # 1. Size candidate grouping for fast hash computation
    size_groups = defaultdict(list)
    for area in ['Decks', 'Pavements', 'Walls']:
        for cls in ['Cracked', 'Non-cracked']:
            p = root1 / area / cls
            for img in p.glob('*.jpg'):
                size_groups[img.stat().st_size].append((img, area, cls))

    file_hashes = {}
    hash_groups = defaultdict(list)
    for s, flist in size_groups.items():
        if len(flist) > 1:
            for f, area, cls in flist:
                h = sha256_file(f)
                file_hashes[str(f)] = h
                hash_groups[h].append((f.name, area, cls, str(f)))

    conflicting_files = {
        '7039-112.jpg', '7039-112_2.jpg',
        '7074-105.jpg', '7074-105_2.jpg'
    }

    records = []
    for area in ['Decks', 'Pavements', 'Walls']:
        for cls in ['Cracked', 'Non-cracked']:
            p = root1 / area / cls
            for img in sorted(list(p.glob('*.jpg'))):
                fpath = str(img)
                h = file_hashes.get(fpath, "")
                
                is_conflicting = img.name in conflicting_files
                is_redundant = False
                excl_reason = ""
                
                if is_conflicting:
                    excl_reason = "Contradictory duplicate label (Cracked vs Non-cracked)"
                elif h and len(hash_groups[h]) > 1:
                    if "_2.jpg" in img.name:
                        is_redundant = True
                        excl_reason = "Redundant duplicate copy in same class"

                training_eligible = not is_conflicting and not is_redundant
                records.append({
                    "filename": img.name,
                    "area": area,
                    "label": cls,
                    "label_id": 1 if cls == "Cracked" else 0,
                    "rel_path": f"{area}/{cls}/{img.name}",
                    "file_size_bytes": img.stat().st_size,
                    "sha256": h if h else "NOT_DUPLICATE_CANDIDATE",
                    "training_eligible": training_eligible,
                    "exclusion_reason": excl_reason
                })

    df = pd.DataFrame(records)
    
    # Deterministic stratified split (70% train, 15% validation, 15% test) across (area, label)
    random.seed(42)
    np.random.seed(42)
    df["assigned_split"] = "excluded"
    
    for (area, label), group in df[df["training_eligible"] == True].groupby(["area", "label"]):
        indices = group.index.tolist()
        random.shuffle(indices)
        n = len(indices)
        n_train = int(n * 0.70)
        n_val = int(n * 0.15)
        
        train_idx = indices[:n_train]
        val_idx = indices[n_train:n_train + n_val]
        test_idx = indices[n_train + n_val:]
        
        df.loc[train_idx, "assigned_split"] = "train"
        df.loc[val_idx, "assigned_split"] = "validation"
        df.loc[test_idx, "assigned_split"] = "test"

    out_path = MANIFEST_DIR / "sdnet_audit_manifest.csv"
    df.to_csv(out_path, index=False)
    print(f"SDNET manifest generated: {len(df)} records -> {out_path}")
    print(f"  Training eligible: {df['training_eligible'].sum()}")
    print(f"  Splits: Train={len(df[df['assigned_split'] == 'train'])}, Val={len(df[df['assigned_split'] == 'validation'])}, Test={len(df[df['assigned_split'] == 'test'])}")
    print(f"  Excluded (Conflicting): {(df['exclusion_reason'] == 'Contradictory duplicate label (Cracked vs Non-cracked)').sum()}")
    print(f"  Excluded (Redundant): {(df['exclusion_reason'] == 'Redundant duplicate copy in same class').sum()}")


def generate_crackseg_manifest():
    print("\n=== [2/3] Generating CrackSeg Audit & Split Manifest ===")
    root2 = Path(r"C:\Users\kande\Downloads\archive (2)\crack_segmentation_dataset")
    
    # Compute SHA-256 for all train and test images
    train_imgs = sorted(list((root2 / 'train' / 'images').glob('*.*')))
    test_imgs = sorted(list((root2 / 'test' / 'images').glob('*.*')))
    
    print(f"Hashing {len(test_imgs)} test images and {len(train_imgs)} train images...")
    test_hashes = {p.name: sha256_file(p) for p in test_imgs}
    train_hashes = {p.name: sha256_file(p) for p in train_imgs}

    train_hash_to_names = defaultdict(list)
    for name, h in train_hashes.items():
        train_hash_to_names[h].append(name)

    # Identify leaked training copies
    leaked_train_names = set()
    for test_name, h in test_hashes.items():
        if h in train_hash_to_names:
            for t_name in train_hash_to_names[h]:
                leaked_train_names.add(t_name)

    print(f"Verified leaked training images matching test set: {len(leaked_train_names)}")

    # Load mask analysis results for empty mask tracking if available
    eda_csv = root2 / "mask_analysis_results.csv"
    empty_mask_map = {}
    if eda_csv.exists():
        df_eda = pd.read_csv(eda_csv)
        for _, r in df_eda.iterrows():
            mask_fname = Path(str(r['mask'])).name
            empty_mask_map[mask_fname] = bool(r['empty_mask'])

    records = []
    
    # Process test records
    for p in test_imgs:
        is_empty = empty_mask_map.get(p.name, p.name.startswith("noncrack"))
        records.append({
            "filename": p.name,
            "original_split": "test",
            "assigned_split": "test",
            "img_rel_path": f"test/images/{p.name}",
            "mask_rel_path": f"test/masks/{p.name}",
            "sha256": test_hashes[p.name],
            "dataset_prefix": p.name.split('_')[0],
            "is_empty_mask": is_empty,
            "training_eligible": False,
            "exclusion_reason": "Held-out test set"
        })

    # Filter training-eligible vs leaked
    train_eligible_list = []
    for p in train_imgs:
        is_leaked = p.name in leaked_train_names
        is_empty = empty_mask_map.get(p.name, p.name.startswith("noncrack"))
        prefix = p.name.split('_')[0]
        
        if is_leaked:
            records.append({
                "filename": p.name,
                "original_split": "train",
                "assigned_split": "excluded_leaked",
                "img_rel_path": f"train/images/{p.name}",
                "mask_rel_path": f"train/masks/{p.name}",
                "sha256": train_hashes[p.name],
                "dataset_prefix": prefix,
                "is_empty_mask": is_empty,
                "training_eligible": False,
                "exclusion_reason": "Leaked copy of test image (hash match)"
            })
        else:
            train_eligible_list.append({
                "filename": p.name,
                "original_split": "train",
                "img_rel_path": f"train/images/{p.name}",
                "mask_rel_path": f"train/masks/{p.name}",
                "sha256": train_hashes[p.name],
                "dataset_prefix": prefix,
                "is_empty_mask": is_empty,
                "training_eligible": True,
                "exclusion_reason": ""
            })

    # Reproducible stratified split on train_eligible_list (seed=42)
    # Stratify by (dataset_prefix, is_empty_mask)
    random.seed(42)
    np.random.seed(42)

    strata = defaultdict(list)
    for item in train_eligible_list:
        key = (item["dataset_prefix"], item["is_empty_mask"])
        strata[key].append(item)

    val_ratio = 0.15
    for key, items in strata.items():
        random.shuffle(items)
        n_val = int(round(len(items) * val_ratio))
        # Ensure at least 1 in val if group is large enough
        if len(items) >= 5 and n_val == 0:
            n_val = 1
        for idx, item in enumerate(items):
            if idx < n_val:
                item["assigned_split"] = "validation"
            else:
                item["assigned_split"] = "train"
            records.append(item)

    df = pd.DataFrame(records)
    out_path = MANIFEST_DIR / "crackseg_audit_and_split_manifest.csv"
    df.to_csv(out_path, index=False)
    print(f"CrackSeg manifest generated: {len(df)} records -> {out_path}")
    print("Split breakdown:")
    print(df['assigned_split'].value_counts())


def generate_ccss_manifest():
    print("\n=== [3/3] Generating CCSS Audit Manifest ===")
    root3 = Path(r"C:\Users\kande\Downloads\archive (4)\CCSS-DATA-V4-withVal\benchmarkingDatasets")
    
    splits = {
        'train': (root3 / 'train' / 'noAugmentation-noPatch' / 'img', root3 / 'train' / 'noAugmentation-noPatch' / 'lbl'),
        'validation': (root3 / 'validation' / 'img', root3 / 'validation' / 'lbl'),
        'test': (root3 / 'test' / 'img', root3 / 'test' / 'lbl')
    }

    # Load quality csv if available
    eda_csv = root3 / "complete_eda_results" / "file_level_quality.csv"
    eda_data = {}
    if eda_csv.exists():
        df_eda = pd.read_csv(eda_csv)
        for _, r in df_eda.iterrows():
            eda_data[(str(r['split']), str(r['filename']))] = r

    records = []
    for split_name, (img_d, lbl_d) in splits.items():
        for img_f in sorted(list(img_d.glob('*.*'))):
            lbl_f = lbl_d / img_f.name
            h = sha256_file(img_f)
            
            # Check if negative sample
            eda_row = eda_data.get((split_name, img_f.name))
            is_defect_free = False
            if eda_row is not None:
                is_defect_free = bool(eda_row['mask_max'] == 0)

            records.append({
                "filename": img_f.name,
                "original_split": split_name,
                "assigned_split": split_name,
                "img_rel_path": f"{split_name}/img/{img_f.name}" if split_name != 'train' else f"train/noAugmentation-noPatch/img/{img_f.name}",
                "lbl_rel_path": f"{split_name}/lbl/{lbl_f.name}" if split_name != 'train' else f"train/noAugmentation-noPatch/lbl/{lbl_f.name}",
                "sha256": h,
                "is_defect_free": is_defect_free,
                "dimensions": "512x512",
                "training_eligible": True,
                "exclusion_reason": ""
            })

    df = pd.DataFrame(records)
    out_path = MANIFEST_DIR / "ccss_audit_manifest.csv"
    df.to_csv(out_path, index=False)
    print(f"CCSS manifest generated: {len(df)} records -> {out_path}")
    print("Split breakdown:")
    print(df['assigned_split'].value_counts())
    print(f"Defect-free negative samples: {df['is_defect_free'].sum()}")


if __name__ == "__main__":
    generate_sdnet_manifest()
    generate_crackseg_manifest()
    generate_ccss_manifest()
    print("\n[SUCCESS] All 3 dataset audit manifests generated successfully!")
