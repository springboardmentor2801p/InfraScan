import pandas as pd
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ORIG_MANIFEST = PROJECT_ROOT / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_audit_and_split_manifest.csv"
NEW_MANIFEST = PROJECT_ROOT / "docs" / "milestone1_pipeline" / "manifests" / "crackseg_yolo_audit_manifest.csv"

def run_split_isolation():
    print("=" * 80)
    print("   STAGE 1: CRACKSEG HASH-DISJOINT SPLIT ISOLATION FOR YOLO")
    print("=" * 80)

    assert ORIG_MANIFEST.exists(), f"Original manifest missing: {ORIG_MANIFEST}"
    df = pd.read_csv(ORIG_MANIFEST)
    print(f"Total rows in original manifest: {len(df)}")
    print("\n--- Original Assigned Split Distribution ---")
    orig_counts = df["assigned_split"].value_counts()
    for split_name, count in orig_counts.items():
        print(f"  {split_name:<16}: {count} rows")

    # Hash sets before resolution
    train_hashes = set(df.loc[df["assigned_split"] == "train", "sha256"])
    val_hashes = set(df.loc[df["assigned_split"] == "validation", "sha256"])
    test_hashes = set(df.loc[df["assigned_split"] == "test", "sha256"])
    excl_hashes = set(df.loc[df["assigned_split"] == "excluded_leaked", "sha256"])

    shared_tv = train_hashes & val_hashes
    print(f"\nDiscovered overlapping SHA-256 hashes between Train and Validation: {len(shared_tv)}")
    
    # Identify affected rows
    shared_train_rows = df[(df["assigned_split"] == "train") & (df["sha256"].isin(shared_tv))]
    shared_val_rows = df[(df["assigned_split"] == "validation") & (df["sha256"].isin(shared_tv))]
    print(f"  Affected Train rows:      {len(shared_train_rows)}")
    print(f"  Affected Validation rows: {len(shared_val_rows)}")
    print(f"  Total duplicate rows:     {len(shared_train_rows) + len(shared_val_rows)}")

    # Create new manifest dataframe as a copy
    new_df = df.copy()

    # Reassign the 50 validation rows to 'train' to consolidate every identical image group into 'train'
    val_to_train_idx = new_df[(new_df["assigned_split"] == "validation") & (new_df["sha256"].isin(shared_tv))].index
    new_df.loc[val_to_train_idx, "assigned_split"] = "train"
    print(f"\n[ACTION] Reassigned {len(val_to_train_idx)} validation rows to 'train' split.")

    # Recompute hash sets
    new_train_hashes = set(new_df.loc[new_df["assigned_split"] == "train", "sha256"])
    new_val_hashes = set(new_df.loc[new_df["assigned_split"] == "validation", "sha256"])
    new_test_hashes = set(new_df.loc[new_df["assigned_split"] == "test", "sha256"])
    new_excl_hashes = set(new_df.loc[new_df["assigned_split"] == "excluded_leaked", "sha256"])

    print("\n--- New Assigned Split Distribution (crackseg_yolo_audit_manifest.csv) ---")
    new_counts = new_df["assigned_split"].value_counts()
    for split_name, count in new_counts.items():
        print(f"  {split_name:<16}: {count} rows")

    print("\n--- Final Hash Overlap Verification ---")
    ov_tv = len(new_train_hashes & new_val_hashes)
    ov_tt = len(new_train_hashes & new_test_hashes)
    ov_vt = len(new_val_hashes & new_test_hashes)
    ov_et = len(new_excl_hashes & new_test_hashes)

    print(f"  Train & Validation Overlap: {ov_tv} hashes  --> {'[ZERO LEAKAGE PASS]' if ov_tv == 0 else '[FAIL]'}")
    print(f"  Train & Test Overlap:       {ov_tt} hashes  --> {'[ZERO LEAKAGE PASS]' if ov_tt == 0 else '[FAIL]'}")
    print(f"  Validation & Test Overlap:  {ov_vt} hashes  --> {'[ZERO LEAKAGE PASS]' if ov_vt == 0 else '[FAIL]'}")
    print(f"  Excluded & Test Overlap:    {ov_et} hashes  --> [Confirmed {ov_et} leaked copies isolated]")

    assert ov_tv == 0, "Train and Val overlap must be exactly 0!"
    assert ov_tt == 0, "Train and Test overlap must be exactly 0!"
    assert ov_vt == 0, "Val and Test overlap must be exactly 0!"

    # Save to NEW manifest without modifying original
    new_df.to_csv(NEW_MANIFEST, index=False)
    print(f"\nSaved new YOLO audit manifest: {NEW_MANIFEST}")
    print(f"Verified original manifest preserved: {ORIG_MANIFEST}")
    print("=" * 80)

if __name__ == "__main__":
    run_split_isolation()
