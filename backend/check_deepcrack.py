from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path(r"D:\infrascan\datasets\DeepCrack\dataset\extracted")

folders = ["train_img", "train_lab", "test_img", "test_lab"]

for folder in folders:
    files = sorted((ROOT / folder).glob("*"))

    print(f"\n{folder}")
    print("Total files:", len(files))

    if files:
        image = Image.open(files[0])
        print("Sample filename:", files[0].name)
        print("Dimensions:", image.size)
        print("Image mode:", image.mode)

        if "lab" in folder:
            mask = np.array(image.convert("L"))
            print("Unique mask values:", np.unique(mask)[:20])
            print("Minimum pixel:", mask.min())
            print("Maximum pixel:", mask.max())