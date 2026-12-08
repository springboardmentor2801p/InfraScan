import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "07_rdd_india_verified_yolo_training.ipynb"


def src(text: str):
    text = text.strip("\n") + "\n"
    return text.splitlines(keepends=True)


def md(text: str):
    return {"cell_type": "markdown", "metadata": {}, "source": src(text)}


def code(text: str):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": src(text),
    }


cells = []

cells.append(md("""
# InfraScan RDD2022 India — verified XML to YOLO training

This notebook prepares an India-only YOLO11 training run from the original RDD2022 Pascal VOC archive. It does not read `RDD_SPLIT`, does not reuse the unverified local IDs 0–4, and does not treat source `label_map.pbtxt` IDs as YOLO IDs.

Google Drive archive, exact path:

`/content/drive/MyDrive/rdd/RDD2022/India.zip`

Drive folder: https://drive.google.com/drive/folders/1LkadzHRRzWu-8vaI1rRvJ10Jv2F53ega

Norway and the other country archives are not required. Official India `test` images are inventoried and then left unused, because the RDD2022 test package has no annotations. The evaluation test split is a seeded held-out portion of the annotated India training images. That split is absent from the training YAML and is passed to the model once, after the extended stage.

The contiguous map `0 D00`, `1 D10`, `2 D20`, `3 D40` is written only when every XML object name is one of those four codes and each code occurs at least once. Any missing or extra category stops the notebook before conversion and training. This file was authored without running Colab. Do not describe training as complete until this notebook has actually finished on a GPU runtime.

Run every cell from top to bottom on a GPU runtime. Leave `CONTINUE_SESSION` empty for a new run. To resume, paste the existing session directory. Successful stages in that session are skipped. An interrupted stage resumes from its Drive `weights/last.pt`.
"""))

cells.append(md("""
## Phase 1 — Environment and GPU detection

Install the Colab training stack, then record the GPU name and total VRAM. Dataset phases may finish without a GPU. Training phases stop if no GPU is visible. CPU training is not started.
"""))

cells.append(code(r"""
%pip -q install -U ultralytics pyyaml psutil matplotlib "pandas==2.2.3" "pillow>=8,<13"
"""))

cells.append(code(r"""
import csv
import hashlib
import json
import math
import os
import platform
import random
import re
import shutil
import time
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas
import PIL
import psutil
import torch
import ultralytics
import yaml
from PIL import Image

print("Python:", platform.python_version())
print("Ultralytics:", ultralytics.__version__)
print("pandas:", pandas.__version__)
print("Pillow:", PIL.__version__)
print("torch:", torch.__version__)
assert pandas.__version__ == "2.2.3"
assert int(PIL.__version__.split(".")[0]) < 13
ultralytics_parts = tuple(int(part) for part in ultralytics.__version__.split(".")[:2])
if ultralytics_parts < (8, 3):
    raise RuntimeError(
        f"YOLO11 requires Ultralytics 8.3 or newer. Found {ultralytics.__version__}."
    )

GPU_AVAILABLE = bool(torch.cuda.is_available())
GPU_NAME = torch.cuda.get_device_name(0) if GPU_AVAILABLE else "NONE"
GPU_TOTAL_GIB = (
    round(torch.cuda.get_device_properties(0).total_memory / 2**30, 2) if GPU_AVAILABLE else 0.0
)
print("GPU available:", GPU_AVAILABLE)
print("GPU name:", GPU_NAME)
print("GPU total GiB:", GPU_TOTAL_GIB)
print("RAM available GiB:", round(psutil.virtual_memory().available / 2**30, 2))
print("/content free GiB:", round(shutil.disk_usage("/content").free / 2**30, 2))
if not GPU_AVAILABLE:
    print("No GPU detected. Verification can continue. Training cells will stop before any CPU run.")
"""))

cells.append(md("""
## Phase 2 — Google Drive mounting and archive verification

Mount Drive and require `India.zip` at the exact path above. No other ZIP is selected. The archive is hashed and recorded in a new timestamped session, or reused when `CONTINUE_SESSION` points at an existing session under the output root.
"""))

cells.append(code(r"""
from google.colab import drive

drive.mount("/content/drive")

CONTINUE_SESSION = ""  # Paste a previous session directory to resume. Leave empty for a new run.
INDIA_ZIP = Path("/content/drive/MyDrive/rdd/RDD2022/India.zip")
DRIVE_OUT = Path("/content/drive/MyDrive/infrascan/rdd_india_yolo_training")
DRIVE_FOLDER_URL = "https://drive.google.com/drive/folders/1LkadzHRRzWu-8vaI1rRvJ10Jv2F53ega"
WORK = Path("/content/rdd_india_verified")
SEED = 42
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15
OFFICIAL_CATEGORY_DESCRIPTIONS = {
    "D00": "Longitudinal Crack",
    "D10": "Transverse Crack",
    "D20": "Alligator Crack",
    "D40": "Pothole",
}
EXPECTED_CATEGORY_NAMES = ("D00", "D10", "D20", "D40")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

GATES = {
    "archive_verified": False,
    "zip_extracted": False,
    "dirs_discovered": False,
    "inventory_complete": False,
    "mapping_verified": False,
    "conversion_complete": False,
    "split_complete": False,
    "leakage_clear": False,
    "labels_valid": False,
    "yaml_ready": False,
    "smoke_ok": False,
    "baseline30_ok": False,
    "extended50_ok": False,
    "test_evaluated": False,
}


def require(*keys):
    missing = [key for key in keys if not GATES.get(key)]
    if missing:
        raise RuntimeError(
            "Blocked by verification gates: "
            + ", ".join(missing)
            + ". Run the earlier phases. Do not flip these flags by hand."
        )


def save_json(name, payload):
    path = SESSION_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return path


def save_text(name, text):
    path = SESSION_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_float(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


if abs((TRAIN_RATIO + VAL_RATIO + TEST_RATIO) - 1.0) > 1e-9:
    raise RuntimeError("Train, validation, and test ratios must sum to 1.")
if not INDIA_ZIP.is_file():
    parent = INDIA_ZIP.parent
    listing = sorted(item.name for item in parent.iterdir()) if parent.is_dir() else []
    raise FileNotFoundError(
        f"India archive missing at {INDIA_ZIP}. Parent listing: {listing}. "
        "Do not substitute Norway or another country archive."
    )

ZIP_BYTES = INDIA_ZIP.stat().st_size
if ZIP_BYTES < 1024 * 1024:
    raise RuntimeError(f"India.zip is unexpectedly small: {ZIP_BYTES} bytes.")
print("Hashing India.zip ...")
ZIP_SHA256 = sha256_file(INDIA_ZIP)
print("India.zip bytes:", ZIP_BYTES)
print("India.zip sha256:", ZIP_SHA256)

DRIVE_OUT.mkdir(parents=True, exist_ok=True)
if CONTINUE_SESSION.strip():
    SESSION_DIR = Path(CONTINUE_SESSION).expanduser().resolve()
    if DRIVE_OUT.resolve() not in SESSION_DIR.parents and SESSION_DIR != DRIVE_OUT.resolve():
        raise RuntimeError("CONTINUE_SESSION must be inside the India training output directory.")
    session_meta_path = SESSION_DIR / "session.json"
    if not session_meta_path.is_file():
        raise RuntimeError(f"CONTINUE_SESSION has no session.json: {SESSION_DIR}")
    session_meta = json.loads(session_meta_path.read_text(encoding="utf-8"))
    if session_meta.get("india_zip_sha256") != ZIP_SHA256:
        raise RuntimeError("CONTINUE_SESSION was created from a different India.zip hash.")
    print("Continuing session:", SESSION_DIR)
else:
    SESSION_STAMP = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    SESSION_DIR = DRIVE_OUT / f"session_{SESSION_STAMP}"
    SESSION_DIR.mkdir(parents=True, exist_ok=False)
    session_meta = {
        "created_utc": SESSION_STAMP,
        "india_zip": str(INDIA_ZIP),
        "india_zip_bytes": ZIP_BYTES,
        "india_zip_sha256": ZIP_SHA256,
        "drive_folder_url": DRIVE_FOLDER_URL,
        "output_root": str(DRIVE_OUT),
        "training_executed_by_notebook_authoring": False,
    }
    save_json("session.json", session_meta)
    print("New session:", SESSION_DIR)

GATES["archive_verified"] = True
print("Archive gate passed. Output root:", DRIVE_OUT)
"""))

cells.append(md("""
## Phase 3 — ZIP integrity check, local staging, and safe extraction

Copy the archive to Colab local disk, rerun the hash, reject unsafe members, run `testzip()`, and extract only under `/content/rdd_india_verified/extracted`. Drive files are not modified.
"""))

cells.append(code(r"""
require("archive_verified")
if WORK.exists():
    shutil.rmtree(WORK)
EXTRACT_ROOT = WORK / "extracted"
LOCAL_ZIP = WORK / "India.zip"
EXTRACT_ROOT.mkdir(parents=True, exist_ok=True)
print("Copying India.zip to local disk ...")
shutil.copy2(INDIA_ZIP, LOCAL_ZIP)
local_sha = sha256_file(LOCAL_ZIP)
if local_sha != ZIP_SHA256:
    raise RuntimeError("Local India.zip hash does not match the Drive archive.")

with zipfile.ZipFile(LOCAL_ZIP) as archive:
    bad_member = archive.testzip()
    if bad_member:
        raise RuntimeError(f"ZIP integrity check failed on member: {bad_member}")
    members = [info for info in archive.infolist() if not info.is_dir()]
    if not members:
        raise RuntimeError("India.zip contains no files.")
    uncompressed = sum(info.file_size for info in members)
    needed = uncompressed + LOCAL_ZIP.stat().st_size + 2 * 2**30
    free = shutil.disk_usage("/content").free
    print(f"Members: {len(members):,} | uncompressed GiB: {uncompressed / 2**30:.2f} | free GiB: {free / 2**30:.2f}")
    if free < needed:
        raise OSError(f"Need about {needed / 2**30:.1f} GiB free under /content before extraction.")
    extract_root_resolved = EXTRACT_ROOT.resolve()
    for info in members:
        raw_name = info.filename.replace("\\", "/")
        parts = [part for part in raw_name.split("/") if part not in ("", ".")]
        if raw_name.startswith("/") or ".." in parts or any(part == "__MACOSX" for part in parts):
            raise ValueError(f"Unsafe ZIP member: {info.filename}")
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ValueError(f"ZIP member is a symlink and was rejected: {info.filename}")
        target = extract_root_resolved.joinpath(*parts).resolve()
        if target != extract_root_resolved and extract_root_resolved not in target.parents:
            raise ValueError(f"ZIP member escapes the extract directory: {info.filename}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as source, target.open("wb") as destination:
            shutil.copyfileobj(source, destination, length=8 * 1024 * 1024)

extraction_report = {
    "status": "EXTRACTED",
    "local_zip": str(LOCAL_ZIP),
    "extract_root": str(EXTRACT_ROOT),
    "member_count": len(members),
    "uncompressed_bytes": uncompressed,
    "sha256": local_sha,
    "zip_test": "passed",
}
save_json("zip_extraction_report.json", extraction_report)
GATES["zip_extracted"] = True
print("Extraction gate passed:", EXTRACT_ROOT)
"""))

cells.append(md("""
## Phase 4 — Automatic discovery of image and XML annotation directories

Search the extracted tree for image directories and XML directories. Prefer the India `train` pair (`images` beside `annotations/xmls`). Test directories are recorded and are not used as the labeled training source. Ambiguous matches stop the notebook.
"""))

cells.append(code(r"""
require("zip_extracted")


def is_test_path(path):
    return "test" in {part.lower() for part in Path(path).parts}


def list_direct_files(directory, suffixes):
    return [
        item
        for item in directory.iterdir()
        if item.is_file() and item.suffix.lower() in suffixes and item.name != ".DS_Store"
    ]


image_dirs = []
xml_dirs = []
for directory in EXTRACT_ROOT.rglob("*"):
    if not directory.is_dir() or "__MACOSX" in directory.parts:
        continue
    if list_direct_files(directory, IMAGE_EXTS):
        image_dirs.append(directory)
    if list_direct_files(directory, {".xml"}):
        xml_dirs.append(directory)

print("Image directories:")
for directory in image_dirs:
    print(" -", directory)
print("XML directories:")
for directory in xml_dirs:
    print(" -", directory)

OFFICIAL_TEST_IMAGE_DIRS = [directory for directory in image_dirs if is_test_path(directory)]
candidates = []
for image_dir in image_dirs:
    for xml_dir in xml_dirs:
        if is_test_path(image_dir) or is_test_path(xml_dir):
            continue
        score = 0
        if image_dir.parent == xml_dir.parent:
            score += 50
        if image_dir.parent == xml_dir.parent.parent and xml_dir.parent.name.lower() == "annotations":
            score += 40
        if "train" in {part.lower() for part in image_dir.parts}:
            score += 20
        if image_dir.name.lower() == "images":
            score += 10
        if xml_dir.name.lower() in {"xmls", "xml", "annotations"}:
            score += 10
        if "india" in {part.lower() for part in image_dir.parts}:
            score += 5
        candidates.append((score, image_dir, xml_dir))

test_xml_dirs = [directory for directory in xml_dirs if is_test_path(directory)]
if test_xml_dirs:
    raise RuntimeError(
        "XML files were found under a test directory. This notebook does not invent labels or a test policy for them: "
        + ", ".join(str(path) for path in test_xml_dirs)
    )
if not candidates:
    raise RuntimeError(
        "No non-test image/XML directory pair was found. "
        f"Image dirs={ [str(p) for p in image_dirs] }, XML dirs={ [str(p) for p in xml_dirs] }."
    )
candidates.sort(key=lambda item: (-item[0], str(item[1]), str(item[2])))
best_score = candidates[0][0]
best_pairs = [item for item in candidates if item[0] == best_score]
if len({(image_dir, xml_dir) for _, image_dir, xml_dir in best_pairs}) > 1:
    raise RuntimeError(
        "Image/XML discovery is ambiguous: "
        + "; ".join(f"score={score} images={image_dir} xml={xml_dir}" for score, image_dir, xml_dir in best_pairs)
    )
if len(candidates) > 1 and best_score < 40:
    raise RuntimeError(f"Discovered pair score {best_score} is too weak for automatic selection: {candidates[:5]}")

TRAIN_IMAGE_DIR = candidates[0][1]
TRAIN_XML_DIR = candidates[0][2]
discovery = {
    "image_directories": [str(path) for path in image_dirs],
    "xml_directories": [str(path) for path in xml_dirs],
    "official_test_image_directories": [str(path) for path in OFFICIAL_TEST_IMAGE_DIRS],
    "selected_train_image_dir": str(TRAIN_IMAGE_DIR),
    "selected_train_xml_dir": str(TRAIN_XML_DIR),
    "selection_score": best_score,
    "official_test_policy": "Inventoried only. Official test images are not labeled and are not used for training or evaluation.",
}
save_json("directory_discovery.json", discovery)
GATES["dirs_discovered"] = True
print("Selected images:", TRAIN_IMAGE_DIR)
print("Selected XML:", TRAIN_XML_DIR)
print("Official test image dirs left unused:", len(OFFICIAL_TEST_IMAGE_DIRS))
"""))

cells.append(md("""
## Phase 5 — Original dataset inventory and category analysis

Parse every selected training XML and decode every paired image. Category names are counted exactly as written. Images without XML are unknown and are listed, not treated as background. This phase does not assign YOLO IDs.
"""))

cells.append(code(r"""
require("dirs_discovered")

image_files = sorted(list_direct_files(TRAIN_IMAGE_DIR, IMAGE_EXTS), key=lambda path: path.name.lower())
xml_files = sorted(list_direct_files(TRAIN_XML_DIR, {".xml"}), key=lambda path: path.name.lower())
if len({path.name.casefold() for path in image_files}) != len(image_files):
    raise RuntimeError("Selected image directory contains duplicate filenames.")
if len({path.stem.casefold() for path in xml_files}) != len(xml_files):
    raise RuntimeError("Selected XML directory contains duplicate stems.")
images_by_name = {path.name.casefold(): path for path in image_files}
images_by_stem = defaultdict(list)
for path in image_files:
    images_by_stem[path.stem.casefold()].append(path)

CATEGORY_COUNTS = Counter()
dimension_counts = Counter()
empty_xml = []
images_without_xml = []
inventory_errors = []
parsed_records = []
xml_stems = {path.stem.casefold() for path in xml_files}

for image_path in image_files:
    if image_path.stem.casefold() not in xml_stems:
        images_without_xml.append(image_path.name)

for xml_path in xml_files:
    try:
        root = ET.parse(xml_path).getroot()
        filename = (root.findtext("filename") or "").strip()
        image_path = images_by_name.get(filename.casefold()) if filename else None
        if image_path is None:
            stem_matches = images_by_stem.get(xml_path.stem.casefold(), [])
            image_path = stem_matches[0] if len(stem_matches) == 1 else None
        if image_path is None:
            raise ValueError("XML has no unique image match")
        size = root.find("size")
        if size is None:
            raise ValueError("XML missing size")
        xml_width = int(size.findtext("width", "0"))
        xml_height = int(size.findtext("height", "0"))
        with Image.open(image_path) as image:
            actual_size = image.size
        with Image.open(image_path) as image:
            image.verify()
        if xml_width <= 0 or xml_height <= 0 or actual_size != (xml_width, xml_height):
            raise ValueError(f"dimension mismatch xml={(xml_width, xml_height)} image={actual_size}")
        objects = []
        for obj in root.findall("object"):
            name = (obj.findtext("name") or "").strip()
            if not name:
                raise ValueError("object name is empty")
            CATEGORY_COUNTS[name] += 1
            box = obj.find("bndbox")
            if box is None:
                raise ValueError(f"object {name} has no bndbox")
            coords = [float(box.findtext(key, "nan")) for key in ("xmin", "ymin", "xmax", "ymax")]
            if not np.isfinite(coords).all():
                raise ValueError(f"non-finite box for {name}")
            xmin, ymin, xmax, ymax = coords
            if not (0 <= xmin < xmax <= xml_width and 0 <= ymin < ymax <= xml_height):
                raise ValueError(f"box out of bounds for {name}: {coords}")
            objects.append({"name": name, "bbox": [xmin, ymin, xmax, ymax]})
        if not objects:
            empty_xml.append(xml_path.name)
        dimension_counts[f"{xml_width}x{xml_height}"] += 1
        parsed_records.append(
            {
                "xml_path": xml_path,
                "image_path": image_path,
                "width": xml_width,
                "height": xml_height,
                "objects": objects,
            }
        )
    except Exception as exc:
        inventory_errors.append(f"{xml_path.name}: {type(exc).__name__}: {exc}")

metadata_files = [
    str(path.relative_to(EXTRACT_ROOT))
    for path in EXTRACT_ROOT.rglob("*")
    if path.is_file() and path.name.lower() in {"label_map.pbtxt", "classes.txt", "readme.md", "readme.txt"}
]
inventory = {
    "train_image_dir": str(TRAIN_IMAGE_DIR),
    "train_xml_dir": str(TRAIN_XML_DIR),
    "image_count": len(image_files),
    "xml_count": len(xml_files),
    "parsed_xml_count": len(parsed_records),
    "images_without_xml_count": len(images_without_xml),
    "images_without_xml_examples": images_without_xml[:50],
    "images_without_xml_policy": "Excluded as unknown. They are not background.",
    "empty_xml_count": len(empty_xml),
    "empty_xml_policy": "Explicit background when the rest of the file is valid.",
    "category_counts": dict(sorted(CATEGORY_COUNTS.items())),
    "dimension_counts": dict(dimension_counts),
    "error_count": len(inventory_errors),
    "errors": inventory_errors[:50],
    "official_test_image_directories": [str(path) for path in OFFICIAL_TEST_IMAGE_DIRS],
    "metadata_files_found": metadata_files,
    "yolo_ids_assigned": False,
}
save_json("dataset_inventory.json", inventory)
print(json.dumps({key: value for key, value in inventory.items() if key != "errors"}, indent=2))
if inventory_errors:
    raise RuntimeError(
        f"Inventory found {len(inventory_errors)} XML/image errors. "
        "Fix the report before mapping or training. No categories were dropped."
    )
if not parsed_records:
    raise RuntimeError("No parsed XML records are available.")
PARSED_RECORDS = parsed_records
GATES["inventory_complete"] = True
"""))

cells.append(md("""
## Phase 6 — Authoritative class-mapping verification

YOLO IDs are created only when the observed XML names are exactly `D00`, `D10`, `D20`, and `D40`. A missing code, an extra code, or a conflicting `label_map.pbtxt` writes `rdd_india_verified_class_mapping.json` with status `BLOCKED` and stops before conversion. Source label-map IDs are not copied into YOLO IDs. Local RDD_SPLIT ID 4 is not used.
"""))

cells.append(code(r"""
require("inventory_complete")

observed = set(CATEGORY_COUNTS)
expected = set(EXPECTED_CATEGORY_NAMES)
missing = sorted(expected - observed)
unexpected = sorted(observed - expected)
label_maps = [path for path in EXTRACT_ROOT.rglob("label_map.pbtxt") if path.is_file()]
parsed_label_maps = []
label_map_conflict = None
for label_path in label_maps:
    text = label_path.read_text(encoding="utf-8", errors="replace")
    items = []
    for block in re.findall(r"item\s*\{([^}]*)\}", text, flags=re.S):
        id_match = re.search(r"\bid\s*:\s*(\d+)", block)
        name_match = re.search(r"\bname\s*:\s*['\"]([^'\"]+)['\"]", block)
        if id_match and name_match:
            items.append({"source_id": int(id_match.group(1)), "name": name_match.group(1)})
    parsed_label_maps.append({"path": str(label_path), "items": items})
    names = [item["name"] for item in items]
    if set(names) != expected or len(names) != len(set(names)):
        label_map_conflict = f"{label_path} names {names} do not match the four XML challenge codes."

evidence_blob = json.dumps(
    {
        "zip_sha256": ZIP_SHA256,
        "image_dir": str(TRAIN_IMAGE_DIR),
        "xml_dir": str(TRAIN_XML_DIR),
        "category_counts": dict(sorted(CATEGORY_COUNTS.items())),
        "parsed_xml_count": len(PARSED_RECORDS),
    },
    sort_keys=True,
)
MAPPING_SHA256 = hashlib.sha256(evidence_blob.encode("utf-8")).hexdigest()
mapping_report = {
    "mapping_status": "BLOCKED",
    "dataset_ready_for_training": False,
    "training_completed": False,
    "evidence": "Pascal VOC object names parsed from the extracted India training XML.",
    "evidence_sha256": MAPPING_SHA256,
    "observed_category_counts": dict(sorted(CATEGORY_COUNTS.items())),
    "expected_categories": list(EXPECTED_CATEGORY_NAMES),
    "missing_categories": missing,
    "unexpected_categories": unexpected,
    "descriptions_if_codes_match": OFFICIAL_CATEGORY_DESCRIPTIONS,
    "label_maps": parsed_label_maps,
    "label_map_conflict": label_map_conflict,
    "yolo_names": None,
    "not_used": [
        "RDD_SPLIT local IDs 0-4",
        "Any guessed ID 4 or Repair/Other class",
        "Source label_map.pbtxt numeric IDs as YOLO IDs",
    ],
    "india_zip_sha256": ZIP_SHA256,
}

if missing or unexpected or label_map_conflict:
    reasons = []
    if missing:
        reasons.append("missing XML categories: " + ", ".join(missing))
    if unexpected:
        reasons.append("unexpected XML categories: " + ", ".join(unexpected))
    if label_map_conflict:
        reasons.append(label_map_conflict)
    mapping_report["reason"] = " ".join(reasons)
    save_json("rdd_india_verified_class_mapping.json", mapping_report)
    save_json("blocker_report.json", mapping_report)
    raise RuntimeError("Mapping gate blocked. " + mapping_report["reason"])

YOLO_ID_BY_NAME = {name: index for index, name in enumerate(EXPECTED_CATEGORY_NAMES)}
CLASS_NAMES = {index: name for name, index in YOLO_ID_BY_NAME.items()}
mapping_report.update(
    {
        "mapping_status": "VERIFIED",
        "reason": "Observed XML object names are exactly D00, D10, D20, and D40, and each occurs at least once.",
        "yolo_names": {str(index): name for index, name in CLASS_NAMES.items()},
        "yolo_id_by_name": YOLO_ID_BY_NAME,
        "source_label_map_ids_are_yolo_ids": False,
    }
)
save_json("rdd_india_verified_class_mapping.json", mapping_report)
GATES["mapping_verified"] = True
print("Mapping gate passed:", mapping_report["yolo_names"])
print("Evidence sha256:", MAPPING_SHA256)
"""))

cells.append(md("""
## Phase 7 — Pascal VOC XML to YOLO conversion

Convert verified boxes to normalized `class_id cx cy w h` lines in memory and in a local pool. Invalid boxes, unknown names, and label conflicts on identical image bytes stop the phase. Nothing is written into `RDD_SPLIT` or Drive source folders.
"""))

cells.append(code(r"""
require("mapping_verified")
POOL = WORK / "pool"
if POOL.exists():
    shutil.rmtree(POOL)
(POOL / "images").mkdir(parents=True)
(POOL / "labels").mkdir(parents=True)

converted = []
duplicate_hash_conflicts = []
for record in PARSED_RECORDS:
    lines = []
    for obj in record["objects"]:
        if obj["name"] not in YOLO_ID_BY_NAME:
            raise RuntimeError(f"Refusing to drop unexpected category {obj['name']}.")
        xmin, ymin, xmax, ymax = obj["bbox"]
        width = record["width"]
        height = record["height"]
        cx = ((xmin + xmax) / 2) / width
        cy = ((ymin + ymax) / 2) / height
        box_w = (xmax - xmin) / width
        box_h = (ymax - ymin) / height
        values = (cx, cy, box_w, box_h)
        cx_ok = math.isfinite(cx) and 0 <= cx <= 1
        cy_ok = math.isfinite(cy) and 0 <= cy <= 1
        width_ok = math.isfinite(box_w) and 0 < box_w <= 1
        height_ok = math.isfinite(box_h) and 0 < box_h <= 1
        if not (cx_ok and cy_ok and width_ok and height_ok):
            raise RuntimeError(f"Normalized box is invalid for {record['image_path'].name}: {values}")
        if cx - box_w / 2 < -1e-6 or cy - box_h / 2 < -1e-6 or cx + box_w / 2 > 1 + 1e-6 or cy + box_h / 2 > 1 + 1e-6:
            raise RuntimeError(f"Normalized box exceeds the image for {record['image_path'].name}: {values}")
        lines.append(f"{YOLO_ID_BY_NAME[obj['name']]} {cx:.8f} {cy:.8f} {box_w:.8f} {box_h:.8f}")
    digest = sha256_file(record["image_path"])
    converted.append(
        {
            "image_path": record["image_path"],
            "xml_name": record["xml_path"].name,
            "width": record["width"],
            "height": record["height"],
            "sha256": digest,
            "yolo_lines": lines,
            "class_ids": sorted({int(line.split()[0]) for line in lines}),
        }
    )

by_hash = defaultdict(list)
for record in converted:
    by_hash[record["sha256"]].append(record)
unique_records = []
dropped_duplicates = []
for digest, group in by_hash.items():
    signatures = {tuple(item["yolo_lines"]) for item in group}
    if len(signatures) != 1:
        duplicate_hash_conflicts.append({"sha256": digest, "images": [item["image_path"].name for item in group]})
        continue
    group = sorted(group, key=lambda item: item["image_path"].name.lower())
    unique_records.append(group[0])
    dropped_duplicates.extend(item["image_path"].name for item in group[1:])

if duplicate_hash_conflicts:
    save_json("conversion_report.json", {"status": "BLOCKED", "hash_label_conflicts": duplicate_hash_conflicts})
    raise RuntimeError("Identical image bytes have conflicting XML boxes. Conversion stopped.")

stems = [record["image_path"].stem for record in unique_records]
if len(stems) != len(set(stem.casefold() for stem in stems)):
    raise RuntimeError("Unique images still have colliding filenames. Conversion stopped.")

for record in unique_records:
    target_image = POOL / "images" / record["image_path"].name
    target_label = POOL / "labels" / f"{record['image_path'].stem}.txt"
    shutil.copy2(record["image_path"], target_image)
    label_text = ("\n".join(record["yolo_lines"]) + "\n") if record["yolo_lines"] else ""
    target_label.write_text(label_text, encoding="utf-8")
    record["pool_image"] = target_image
    record["pool_label"] = target_label

conversion_report = {
    "status": "CONVERTED",
    "parsed_records": len(PARSED_RECORDS),
    "unique_images_after_hash_dedupe": len(unique_records),
    "exact_duplicate_images_removed": len(dropped_duplicates),
    "duplicate_examples": dropped_duplicates[:50],
    "empty_label_count": sum(not record["yolo_lines"] for record in unique_records),
    "class_box_counts": dict(Counter(line.split()[0] for record in unique_records for line in record["yolo_lines"])),
    "yolo_names": {str(index): name for index, name in CLASS_NAMES.items()},
    "images_without_xml_excluded": json.loads((SESSION_DIR / "dataset_inventory.json").read_text(encoding="utf-8"))["images_without_xml_count"],
}
save_json("conversion_report.json", conversion_report)
CONVERTED_RECORDS = unique_records
GATES["conversion_complete"] = True
print("Conversion gate passed. Unique images:", len(CONVERTED_RECORDS))
"""))

cells.append(md("""
## Phase 8 — Reproducible train, validation, and test splitting

Split unique images 70/15/15 with seed 42, stratified by the set of category codes in each image. Identical hashes were already collapsed, so one image cannot enter two splits. The official unlabeled India test folders stay outside this split.
"""))

cells.append(code(r"""
require("conversion_complete")
LOCAL_DATASET = WORK / "dataset"
if LOCAL_DATASET.exists():
    shutil.rmtree(LOCAL_DATASET)
for split_name in ("train", "val", "test"):
    (LOCAL_DATASET / "images" / split_name).mkdir(parents=True)
    (LOCAL_DATASET / "labels" / split_name).mkdir(parents=True)

groups = defaultdict(list)
for record in sorted(CONVERTED_RECORDS, key=lambda item: item["image_path"].name.lower()):
    key = tuple(sorted(CLASS_NAMES[class_id] for class_id in record["class_ids"])) or ("__background__",)
    groups[key].append(record)

rng = random.Random(SEED)
train_records, val_records, test_records = [], [], []
for key in sorted(groups):
    items = list(groups[key])
    rng.shuffle(items)
    count = len(items)
    n_test = int(round(count * TEST_RATIO))
    n_val = int(round(count * VAL_RATIO))
    if count >= 3:
        n_test = max(1, n_test)
        n_val = max(1, n_val)
        if n_test + n_val >= count:
            n_test, n_val = 1, 1
    elif count == 2:
        n_test, n_val = 0, 1
    else:
        n_test, n_val = 0, 0
    test_records.extend(items[:n_test])
    val_records.extend(items[n_test:n_test + n_val])
    train_records.extend(items[n_test + n_val:])

split_rows = []
for split_name, records in (("train", train_records), ("val", val_records), ("test", test_records)):
    if not records:
        raise RuntimeError(f"Split {split_name} is empty.")
    for record in records:
        image_target = LOCAL_DATASET / "images" / split_name / record["image_path"].name
        label_target = LOCAL_DATASET / "labels" / split_name / f"{record['image_path'].stem}.txt"
        shutil.copy2(record["pool_image"], image_target)
        shutil.copy2(record["pool_label"], label_target)
        split_rows.append(
            {
                "split": split_name,
                "image": record["image_path"].name,
                "xml": record["xml_name"],
                "sha256": record["sha256"],
                "width": record["width"],
                "height": record["height"],
                "box_count": len(record["yolo_lines"]),
                "class_ids": record["class_ids"],
            }
        )

train_classes = {class_id for record in train_records for class_id in record["class_ids"]}
if train_classes != set(CLASS_NAMES):
    raise RuntimeError(f"Train split is missing class IDs: {sorted(set(CLASS_NAMES) - train_classes)}")

manifest = {
    "seed": SEED,
    "ratios": {"train": TRAIN_RATIO, "val": VAL_RATIO, "test": TEST_RATIO},
    "stratification": "category-code set, with __background__ for empty XML",
    "counts": {"train": len(train_records), "val": len(val_records), "test": len(test_records)},
    "official_test_used": False,
    "held_out_test_policy": "The test split below is held out from training and from model selection. It is evaluated once in Phase 17.",
    "rows": split_rows,
}
save_json("split_manifest.json", manifest)
TRAIN_RECORDS = train_records
VAL_RECORDS = val_records
TEST_RECORDS = test_records
GATES["split_complete"] = True
print("Split gate passed:", manifest["counts"])
"""))

cells.append(md("""
## Phase 9 — SHA-256 leakage and duplicate checks

Rehash the split files on disk. Any hash that appears in more than one split, any within-split duplicate, or any hash that disagrees with the manifest stops the notebook before label acceptance and training.
"""))

cells.append(code(r"""
require("split_complete")
manifest = json.loads((SESSION_DIR / "split_manifest.json").read_text(encoding="utf-8"))
manifest_by_name = defaultdict(list)
for row in manifest["rows"]:
    manifest_by_name[row["image"].casefold()].append(row)

observed = defaultdict(list)
mismatches = []
for split_name in ("train", "val", "test"):
    for image_path in sorted((LOCAL_DATASET / "images" / split_name).iterdir()):
        digest = sha256_file(image_path)
        observed[digest].append({"split": split_name, "image": image_path.name})
        expected_rows = [row for row in manifest_by_name[image_path.name.casefold()] if row["split"] == split_name]
        if len(expected_rows) != 1 or expected_rows[0]["sha256"] != digest:
            mismatches.append({"split": split_name, "image": image_path.name, "sha256": digest})

cross_split = {
    digest: entries
    for digest, entries in observed.items()
    if len({entry["split"] for entry in entries}) > 1
}
within_split = {digest: entries for digest, entries in observed.items() if len(entries) > 1}
names = {split_name: {path.name.casefold() for path in (LOCAL_DATASET / "images" / split_name).iterdir()} for split_name in ("train", "val", "test")}
name_overlap = {
    "train_val": sorted(names["train"] & names["val"]),
    "train_test": sorted(names["train"] & names["test"]),
    "val_test": sorted(names["val"] & names["test"]),
}
leakage_report = {
    "status": "BLOCKED",
    "cross_split_hash_count": len(cross_split),
    "within_split_duplicate_hash_count": len(within_split),
    "manifest_hash_mismatch_count": len(mismatches),
    "filename_overlap": {key: value[:20] for key, value in name_overlap.items()},
    "cross_split_examples": list(cross_split.items())[:10],
}
clean = not cross_split and not within_split and not mismatches and not any(name_overlap.values())
leakage_report["status"] = "CLEAR" if clean else "BLOCKED"
save_json("leakage_report.json", leakage_report)
if not clean:
    raise RuntimeError("SHA-256 leakage check failed. Training is blocked. See leakage_report.json.")
GATES["leakage_clear"] = True
print("Leakage gate passed. Unique hashes:", len(observed))
"""))

cells.append(md("""
## Phase 10 — YOLO label and bounding-box validation

Reload every label from disk. Each image must have one label file, every row must be a verified class ID with an in-range box, and the box count must match the conversion record. The test labels are checked here and are still not sent to a model.
"""))

cells.append(code(r"""
require("leakage_clear")
records_by_split_name = {
    "train": {record["image_path"].name.casefold(): record for record in TRAIN_RECORDS},
    "val": {record["image_path"].name.casefold(): record for record in VAL_RECORDS},
    "test": {record["image_path"].name.casefold(): record for record in TEST_RECORDS},
}
label_errors = []
validated_counts = Counter()
for split_name in ("train", "val", "test"):
    image_dir = LOCAL_DATASET / "images" / split_name
    label_dir = LOCAL_DATASET / "labels" / split_name
    images = [path for path in image_dir.iterdir() if path.is_file()]
    labels = [path for path in label_dir.iterdir() if path.is_file()]
    image_stems = {path.stem.casefold() for path in images}
    label_stems = {path.stem.casefold() for path in labels}
    if image_stems != label_stems:
        label_errors.append(f"{split_name}: image/label stem mismatch")
    for image_path in images:
        label_path = label_dir / f"{image_path.stem}.txt"
        record = records_by_split_name[split_name].get(image_path.name.casefold())
        if record is None:
            label_errors.append(f"{split_name}: unexpected image {image_path.name}")
            continue
        text = label_path.read_text(encoding="utf-8")
        rows = [line.strip() for line in text.splitlines() if line.strip()]
        if rows != record["yolo_lines"]:
            label_errors.append(f"{split_name}: label text changed for {image_path.name}")
        for line_number, line in enumerate(rows, start=1):
            parts = line.split()
            if len(parts) != 5:
                label_errors.append(f"{image_path.name}:{line_number}: expected 5 fields")
                continue
            try:
                class_id = int(parts[0])
                coords = [float(part) for part in parts[1:]]
            except ValueError:
                label_errors.append(f"{image_path.name}:{line_number}: parse error")
                continue
            if class_id not in CLASS_NAMES:
                label_errors.append(f"{image_path.name}:{line_number}: class id {class_id} is outside the verified map")
                continue
            cx, cy, box_w, box_h = coords
            if min(coords) < 0 or max(coords) > 1 or box_w <= 0 or box_h <= 0:
                label_errors.append(f"{image_path.name}:{line_number}: box out of range")
                continue
            if cx - box_w / 2 < -1e-6 or cy - box_h / 2 < -1e-6 or cx + box_w / 2 > 1 + 1e-6 or cy + box_h / 2 > 1 + 1e-6:
                label_errors.append(f"{image_path.name}:{line_number}: box crosses the border")
                continue
            validated_counts[CLASS_NAMES[class_id]] += 1

validation_report = {
    "status": "VALID" if not label_errors else "BLOCKED",
    "error_count": len(label_errors),
    "errors": label_errors[:50],
    "validated_box_counts": dict(validated_counts),
    "allowed_class_ids": {str(index): name for index, name in CLASS_NAMES.items()},
    "test_labels_checked_without_model_inference": True,
}
save_json("dataset_validation_report.json", validation_report)
if label_errors:
    raise RuntimeError(f"Label validation failed with {len(label_errors)} errors.")
GATES["labels_valid"] = True
print("Label gate passed:", dict(validated_counts))
"""))

cells.append(md("""
## Phase 11 — Class distribution and annotation visualization

Save class counts for every split and draw ground-truth boxes for a few training images. Preview images are taken from the train split so the held-out test images are not displayed for model tuning.
"""))

cells.append(code(r"""
require("labels_valid")
distribution = {split_name: Counter() for split_name in ("train", "val", "test")}
for split_name, records in (("train", TRAIN_RECORDS), ("val", VAL_RECORDS), ("test", TEST_RECORDS)):
    for record in records:
        if not record["yolo_lines"]:
            distribution[split_name]["background_images"] += 1
        for line in record["yolo_lines"]:
            distribution[split_name][CLASS_NAMES[int(line.split()[0])]] += 1

figure, axis = plt.subplots(figsize=(8, 4))
names = list(EXPECTED_CATEGORY_NAMES)
x = np.arange(len(names))
width = 0.25
for offset, split_name in enumerate(("train", "val", "test")):
    axis.bar(x + (offset - 1) * width, [distribution[split_name][name] for name in names], width=width, label=split_name)
axis.set_xticks(x, names)
axis.set_ylabel("Boxes")
axis.set_title("RDD India verified class distribution")
axis.legend()
figure.tight_layout()
distribution_path = SESSION_DIR / "class_distribution.png"
figure.savefig(distribution_path, dpi=120)
plt.close(figure)

chosen = []
for name in EXPECTED_CATEGORY_NAMES:
    match = next((record for record in TRAIN_RECORDS if any(line.startswith(str(YOLO_ID_BY_NAME[name]) + " ") for line in record["yolo_lines"])), None)
    if match and match["image_path"].name not in {record["image_path"].name for record in chosen}:
        chosen.append(match)
chosen = chosen[:4]
if not chosen:
    chosen = TRAIN_RECORDS[:1]
figure, axes = plt.subplots(1, len(chosen), figsize=(4 * len(chosen), 4), squeeze=False)
for axis, record in zip(axes[0], chosen):
    image_path = LOCAL_DATASET / "images" / "train" / record["image_path"].name
    with Image.open(image_path) as image:
        axis.imshow(image.convert("RGB"))
    for line in record["yolo_lines"]:
        class_id, cx, cy, box_w, box_h = [float(part) for part in line.split()]
        class_id = int(class_id)
        left = (cx - box_w / 2) * record["width"]
        top = (cy - box_h / 2) * record["height"]
        rect = plt.Rectangle((left, top), box_w * record["width"], box_h * record["height"], fill=False, edgecolor="lime", linewidth=2)
        axis.add_patch(rect)
        axis.text(left, max(0, top - 2), CLASS_NAMES[class_id], color="black", backgroundcolor="lime", fontsize=8)
    axis.set_title(record["image_path"].name, fontsize=8)
    axis.axis("off")
figure.tight_layout()
preview_path = SESSION_DIR / "annotation_preview.png"
figure.savefig(preview_path, dpi=120)
plt.close(figure)
save_json(
    "class_distribution.json",
    {"counts": {split_name: dict(counter) for split_name, counter in distribution.items()}, "preview_split": "train"},
)
print("Saved:", distribution_path)
print("Saved:", preview_path)
"""))

cells.append(md("""
## Phase 12 — Dataset YAML creation

Write the training YAML with train and validation paths only. The test directory exists on disk and is intentionally omitted here. `dataset_ready_for_training` becomes true only after the mapping, conversion, leakage, and label gates have passed.
"""))

cells.append(code(r"""
require("mapping_verified", "conversion_complete", "split_complete", "leakage_clear", "labels_valid")
DATA_YAML = WORK / "dataset.yaml"
yaml_payload = {
    "path": str(LOCAL_DATASET),
    "train": "images/train",
    "val": "images/val",
    "names": {index: CLASS_NAMES[index] for index in range(4)},
}
DATA_YAML.write_text(yaml.safe_dump(yaml_payload, sort_keys=False), encoding="utf-8")
loaded = yaml.safe_load(DATA_YAML.read_text(encoding="utf-8"))
if "test" in loaded:
    raise RuntimeError("Training YAML must not reference the held-out test split.")
if [loaded["names"][index] for index in range(4)] != list(EXPECTED_CATEGORY_NAMES):
    raise RuntimeError(f"YAML names are not the verified order: {loaded['names']}")
for split_name in ("train", "val"):
    if not (LOCAL_DATASET / loaded[split_name]).is_dir():
        raise RuntimeError(f"YAML split path is missing: {split_name}")

mapping_path = SESSION_DIR / "rdd_india_verified_class_mapping.json"
mapping_payload = json.loads(mapping_path.read_text(encoding="utf-8"))
if mapping_payload.get("mapping_status") != "VERIFIED" or mapping_payload.get("evidence_sha256") != MAPPING_SHA256:
    raise RuntimeError("Refusing to authorize training because the mapping file does not match this XML evidence.")
mapping_payload["dataset_ready_for_training"] = True
mapping_payload["training_yaml"] = str(DATA_YAML)
mapping_payload["training_yaml_contains_test"] = False
mapping_path.write_text(json.dumps(mapping_payload, indent=2), encoding="utf-8")
save_json("training_dataset.yaml.json", {"yaml": loaded, "dataset_ready_for_training": True})
GATES["yaml_ready"] = True
print(DATA_YAML.read_text())
print("YAML gate passed. Test images remain unwired.")
"""))

cells.append(md("""
## Phase 13 — YOLO11n smoke test (5 epochs, 416)

Training starts only when the dataset gate is open and a GPU is present. The smoke test must succeed before the 30-epoch run. Checkpoints are copied to the session directory during training. A completed smoke stage in a continued session is not trained again.
"""))

cells.append(code(r"""
require("yaml_ready")
from ultralytics import YOLO

STAGE_SPECS = {
    "smoke": {"model": "yolo11n.pt", "epochs": 5, "imgsz": 416, "patience": 3, "gate": "smoke_ok", "requires": ["yaml_ready"]},
    "baseline_30": {"model": "yolo11n.pt", "epochs": 30, "imgsz": 512, "patience": 10, "gate": "baseline30_ok", "requires": ["yaml_ready", "smoke_ok"]},
    "extended_50": {"model": "yolo11n.pt", "epochs": 50, "imgsz": 640, "patience": 15, "gate": "extended50_ok", "requires": ["yaml_ready", "smoke_ok", "baseline30_ok"]},
}
STAGE_RESULTS = {}


def assert_training_authorized():
    payload = json.loads((SESSION_DIR / "rdd_india_verified_class_mapping.json").read_text(encoding="utf-8"))
    if payload.get("mapping_status") != "VERIFIED" or payload.get("dataset_ready_for_training") is not True:
        raise RuntimeError("Training authorization file is not verified for this dataset.")
    if payload.get("evidence_sha256") != MAPPING_SHA256:
        raise RuntimeError("Training authorization does not match the XML evidence hash.")
    if payload.get("yolo_names") != {str(index): name for index, name in CLASS_NAMES.items()}:
        raise RuntimeError("Training authorization class order changed.")
    loaded = yaml.safe_load(DATA_YAML.read_text(encoding="utf-8"))
    if "test" in loaded or [loaded["names"][index] for index in range(4)] != list(EXPECTED_CATEGORY_NAMES):
        raise RuntimeError("Training YAML failed the held-out test and class-order checks.")


def select_batch(model_name, imgsz, gpu_gib):
    nano = model_name.startswith("yolo11n")
    if nano and gpu_gib < 8:
        return 8 if imgsz <= 416 else 4
    if nano and gpu_gib < 12:
        return 16 if imgsz <= 416 else 8
    if nano and gpu_gib < 16:
        return 32 if imgsz <= 416 else 16
    if nano:
        return 32
    if gpu_gib < 16:
        return 8
    return 8 if imgsz >= 640 else 16


def marker_path(stage):
    return SESSION_DIR / "stages" / f"{stage}.json"


def read_marker(stage):
    path = marker_path(stage)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_marker(stage, payload):
    path = marker_path(stage)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(payload)
    payload["stage"] = stage
    payload["mapping_sha256"] = MAPPING_SHA256
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def marker_is_success(marker):
    if not marker or marker.get("status") != "success" or marker.get("mapping_sha256") != MAPPING_SHA256:
        return False
    best = Path(marker.get("best_pt") or "")
    last = Path(marker.get("last_pt") or "")
    return best.is_file() and last.is_file() and best.stat().st_size > 0 and last.stat().st_size > 0


def stage_gate_open(gate_name):
    if GATES.get(gate_name):
        return True
    for stage, spec in STAGE_SPECS.items():
        if spec["gate"] == gate_name and marker_is_success(read_marker(stage)):
            GATES[gate_name] = True
            return True
    return False


def sync_weights(source_dir, drive_run):
    weights = Path(source_dir) / "weights"
    target = drive_run / "weights"
    target.mkdir(parents=True, exist_ok=True)
    copied = {}
    for name in ("best.pt", "last.pt"):
        source = weights / name
        if source.is_file():
            destination = target / name
            shutil.copy2(source, destination)
            copied[name] = str(destination)
    for artifact in Path(source_dir).glob("*"):
        if artifact.is_file() and artifact.suffix.lower() in {".png", ".jpg", ".csv", ".yaml"}:
            shutil.copy2(artifact, drive_run / artifact.name)
    return copied


def run_stage(stage):
    spec = STAGE_SPECS[stage]
    if spec["epochs"] <= 0 or spec["imgsz"] <= 0:
        raise RuntimeError("Invalid stage configuration.")
    assert_training_authorized()
    for gate_name in spec["requires"]:
        if gate_name.endswith("_ok"):
            if not stage_gate_open(gate_name):
                raise RuntimeError(f"{stage} is blocked because {gate_name} has not succeeded.")
        elif not GATES.get(gate_name):
            raise RuntimeError(f"{stage} is blocked because {gate_name} is closed.")
    if not torch.cuda.is_available():
        raise RuntimeError("GPU required. Use Runtime → Change runtime type → GPU. CPU training was not started.")
    existing = read_marker(stage)
    if marker_is_success(existing):
        print(f"{stage} already succeeded in this session. Keeping checkpoints and not starting another run.")
        GATES[spec["gate"]] = True
        STAGE_RESULTS[stage] = existing
        return existing
    gpu_gib = torch.cuda.get_device_properties(0).total_memory / 2**30
    batch = select_batch(spec["model"], spec["imgsz"], gpu_gib)
    resume_from = None
    if existing and existing.get("status") == "interrupted" and existing.get("mapping_sha256") == MAPPING_SHA256:
        candidate = Path(existing.get("last_pt") or "")
        if candidate.is_file():
            resume_from = candidate
    if resume_from:
        drive_run = resume_from.parent.parent
        if SESSION_DIR.resolve() not in drive_run.resolve().parents:
            raise RuntimeError("Interrupted checkpoint is outside this session.")
        model = YOLO(str(resume_from))
        train_args = {"resume": True}
        print("Resuming", stage, "from", resume_from)
    else:
        run_name = f"{stage}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        drive_run = SESSION_DIR / "experiments" / run_name
        drive_run.mkdir(parents=True, exist_ok=False)
        model = YOLO(spec["model"])
        train_args = {
            "data": str(DATA_YAML),
            "epochs": spec["epochs"],
            "imgsz": spec["imgsz"],
            "batch": batch,
            "device": 0,
            "workers": 2,
            "cache": False,
            "amp": True,
            "patience": spec["patience"],
            "seed": SEED,
            "deterministic": True,
            "project": "/content/runs/rdd_india_verified",
            "name": run_name,
            "exist_ok": False,
            "save": True,
            "save_period": 1,
            "plots": True,
            "val": True,
            "resume": False,
            "pretrained": True,
        }
    config = {
        "stage": stage,
        "model": spec["model"],
        "epochs": spec["epochs"],
        "imgsz": spec["imgsz"],
        "patience": spec["patience"],
        "batch": batch,
        "gpu_name": torch.cuda.get_device_name(0),
        "gpu_total_gib": round(gpu_gib, 2),
        "resume_from": str(resume_from) if resume_from else None,
        "drive_run": str(drive_run),
        "test_split_in_training_yaml": False,
    }
    save_json(f"training_config_{stage}.json", config)
    write_marker(stage, {"status": "interrupted", "drive_run": str(drive_run), "best_pt": str(drive_run / "weights" / "best.pt"), "last_pt": str(drive_run / "weights" / "last.pt"), "config": config})
    started = time.perf_counter()

    def persist_checkpoint(trainer):
        save_dir = Path(getattr(trainer, "save_dir", "") or "")
        if save_dir.is_dir():
            copied = sync_weights(save_dir, drive_run)
        else:
            copied = {}
        epoch = int(getattr(trainer, "epoch", -1)) + 1
        print(f"{stage} epoch {epoch}/{spec['epochs']} checkpoint sync: {copied}")
        write_marker(
            stage,
            {
                "status": "interrupted",
                "epoch": epoch,
                "drive_run": str(drive_run),
                "best_pt": str(drive_run / "weights" / "best.pt"),
                "last_pt": str(drive_run / "weights" / "last.pt"),
                "config": config,
            },
        )

    model.add_callback("on_fit_epoch_end", persist_checkpoint)
    train_result = model.train(**train_args)
    save_dir = Path(train_result.save_dir)
    copied = sync_weights(save_dir, drive_run)
    best = drive_run / "weights" / "best.pt"
    last = drive_run / "weights" / "last.pt"
    if not best.is_file() or not last.is_file():
        raise FileNotFoundError(f"{stage} finished without both Drive best.pt and last.pt.")
    metrics_row = {}
    results_csv = save_dir / "results.csv"
    if results_csv.is_file():
        with results_csv.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        if rows:
            metrics_row = rows[-1]
    val_metrics = model.val(data=str(DATA_YAML), split="val", imgsz=spec["imgsz"], batch=batch, device=0, plots=True)
    val_dir = Path(val_metrics.save_dir)
    for artifact in val_dir.glob("*"):
        if artifact.is_file() and artifact.suffix.lower() in {".png", ".jpg", ".csv"}:
            shutil.copy2(artifact, drive_run / f"val_{artifact.name}")
    sample_dir = drive_run / "prediction_visualizations"
    sample_images = [str(LOCAL_DATASET / "images" / "val" / record["image_path"].name) for record in VAL_RECORDS[:6]]
    model.predict(source=sample_images, imgsz=spec["imgsz"], device=0, save=True, project=str(sample_dir), name="val", exist_ok=True, verbose=False)
    elapsed = round((time.perf_counter() - started) / 60, 2)
    result = {
        "status": "success",
        "stage": stage,
        "epochs_requested": spec["epochs"],
        "imgsz": spec["imgsz"],
        "batch": batch,
        "elapsed_minutes": elapsed,
        "results_csv_last_row": metrics_row,
        "val_map50": safe_float(val_metrics.box.map50),
        "val_map50_95": safe_float(val_metrics.box.map),
        "val_precision": safe_float(val_metrics.box.mp),
        "val_recall": safe_float(val_metrics.box.mr),
        "best_pt": str(best),
        "last_pt": str(last),
        "drive_run": str(drive_run),
        "copied": copied,
        "test_evaluated": False,
    }
    save_json(f"experiment_metrics_{stage}.json", result)
    write_marker(stage, result)
    GATES[spec["gate"]] = True
    STAGE_RESULTS[stage] = result
    del model
    torch.cuda.empty_cache()
    print(stage, "succeeded. Drive best:", best)
    return result


run_stage("smoke")
"""))

cells.append(md("""
## Phase 14 — YOLO11n baseline (30 epochs, 512)

This cell runs only after the smoke-test marker exists and its Drive checkpoints are present.
"""))

cells.append(code(r"""
run_stage("baseline_30")
"""))

cells.append(md("""
## Phase 15 — YOLO11n extended (50 epochs, 640)

This cell runs only after the 30-epoch baseline marker exists and its Drive checkpoints are present.
"""))

cells.append(code(r"""
run_stage("extended_50")
"""))

cells.append(md("""
## Phase 16 — Optional YOLO11s comparison with a GPU-memory gate

The comparison is off unless `RUN_OPTIONAL_YOLO11S` is set to `True` in this cell. It also requires the extended stage and at least 12 GiB of GPU memory. Low memory does not start a smaller unplanned run.
"""))

cells.append(code(r"""
RUN_OPTIONAL_YOLO11S = False
MIN_YOLO11S_GIB = 12.0
yolo11s_report = {"status": "SKIPPED", "reason": "RUN_OPTIONAL_YOLO11S is False."}
if RUN_OPTIONAL_YOLO11S:
    if not stage_gate_open("extended50_ok"):
        raise RuntimeError("YOLO11s comparison is blocked until the extended YOLO11n stage succeeds.")
    if not torch.cuda.is_available():
        raise RuntimeError("YOLO11s comparison requires a GPU.")
    gpu_gib = torch.cuda.get_device_properties(0).total_memory / 2**30
    if gpu_gib < MIN_YOLO11S_GIB:
        yolo11s_report = {
            "status": "BLOCKED_BY_GPU_MEMORY_GATE",
            "gpu_total_gib": round(gpu_gib, 2),
            "minimum_gib": MIN_YOLO11S_GIB,
            "reason": "YOLO11s was not started because the GPU has less than 12 GiB.",
        }
        save_json("experiment_metrics_yolo11s.json", yolo11s_report)
        raise RuntimeError(yolo11s_report["reason"])
    STAGE_SPECS["yolo11s"] = {
        "model": "yolo11s.pt",
        "epochs": 30,
        "imgsz": 512,
        "patience": 10,
        "gate": "yolo11s_ok",
        "requires": ["yaml_ready", "smoke_ok", "baseline30_ok", "extended50_ok"],
    }
    GATES.setdefault("yolo11s_ok", False)
    yolo11s_report = run_stage("yolo11s")
save_json("experiment_metrics_yolo11s.json", yolo11s_report)
print(yolo11s_report["status"])
"""))

cells.append(md("""
## Phase 17 — Final evaluation using the test split exactly once

Choose the completed extended checkpoint, or the optional YOLO11s checkpoint when its validation mAP50-95 is higher. Build a separate evaluation YAML that includes the test split, run validation once, and write a lock file. Training YAML stays unchanged. A second run of this cell refuses the completed lock.
"""))

cells.append(code(r"""
if not stage_gate_open("extended50_ok"):
    raise RuntimeError("Final test evaluation is blocked until the extended stage succeeds.")
assert_training_authorized()
lock_path = SESSION_DIR / "test_evaluation_completed.json"
if lock_path.is_file():
    raise RuntimeError(
        "The held-out test split already has an evaluation lock. A second evaluation is refused. "
        "The lock file is test_evaluation_completed.json."
    )

candidates = []
extended_marker = read_marker("extended_50")
if not marker_is_success(extended_marker):
    raise RuntimeError("Extended checkpoint is missing from Drive.")
candidates.append(extended_marker)
yolo11s_marker = read_marker("yolo11s")
if marker_is_success(yolo11s_marker):
    candidates.append(yolo11s_marker)
selected = max(candidates, key=lambda item: item.get("val_map50_95") if item.get("val_map50_95") is not None else -1)
selected_best = Path(selected["best_pt"])
eval_yaml_path = WORK / "dataset_test_eval.yaml"
training_loaded = yaml.safe_load(DATA_YAML.read_text(encoding="utf-8"))
if "test" in training_loaded:
    raise RuntimeError("Training YAML unexpectedly contains the test split.")
eval_payload = dict(training_loaded)
eval_payload["test"] = "images/test"
eval_yaml_path.write_text(yaml.safe_dump(eval_payload, sort_keys=False), encoding="utf-8")
lock_path.write_text(
    json.dumps({"status": "started", "selected_checkpoint": str(selected_best), "started_utc": datetime.now(timezone.utc).isoformat()}, indent=2),
    encoding="utf-8",
)
model = YOLO(str(selected_best))
metrics = model.val(data=str(eval_yaml_path), split="test", imgsz=int(selected["imgsz"]), device=0, plots=True)
box = metrics.box
per_class = []
for index, name in CLASS_NAMES.items():
    per_class.append(
        {
            "id": index,
            "name": name,
            "precision": safe_float(box.p[index]) if box.p is not None and len(box.p) > index else None,
            "recall": safe_float(box.r[index]) if box.r is not None and len(box.r) > index else None,
            "map50": safe_float(box.ap50[index]) if box.ap50 is not None and len(box.ap50) > index else None,
            "map50_95": safe_float(box.ap[index]) if box.ap is not None and len(box.ap) > index else None,
        }
    )
eval_dir = SESSION_DIR / "final_test_evaluation"
eval_dir.mkdir(parents=True, exist_ok=True)
source_dir = Path(metrics.save_dir)
for artifact in source_dir.glob("*"):
    if artifact.is_file() and artifact.suffix.lower() in {".png", ".jpg", ".csv"}:
        shutil.copy2(artifact, eval_dir / artifact.name)
preview_images = [str(LOCAL_DATASET / "images" / "test" / record["image_path"].name) for record in TEST_RECORDS[:8]]
model.predict(source=preview_images, imgsz=int(selected["imgsz"]), device=0, save=True, project=str(eval_dir), name="prediction_visualizations", exist_ok=False, verbose=False)
report = {
    "status": "completed",
    "evaluated_once": True,
    "selected_stage": selected["stage"],
    "selection_rule": "Highest validation mAP50-95 among the extended stage and a successful optional YOLO11s run.",
    "checkpoint": str(selected_best),
    "checkpoint_sha256": sha256_file(selected_best),
    "imgsz": selected["imgsz"],
    "test_images": len(TEST_RECORDS),
    "precision": safe_float(box.mp),
    "recall": safe_float(box.mr),
    "map50": safe_float(box.map50),
    "map50_95": safe_float(box.map),
    "per_class": per_class,
    "plots_dir": str(eval_dir),
    "training_yaml_unchanged_and_without_test": "test" not in yaml.safe_load(DATA_YAML.read_text(encoding="utf-8")),
    "official_unlabeled_india_test_used": False,
}
lock_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
save_json("final_test_metrics.json", report)
GATES["test_evaluated"] = True
del model
torch.cuda.empty_cache()
print("Single test evaluation saved:", lock_path)
"""))

cells.append(md("""
## Phase 18 — Save checkpoints, metrics, plots, and reports to Drive

Assemble the session report from the Drive markers. This cell does not start another training run and does not delete earlier run directories.
"""))

cells.append(code(r"""
if not GATES.get("test_evaluated"):
    raise RuntimeError("Final report is blocked until the single test evaluation completes.")
stages = []
for stage in ("smoke", "baseline_30", "extended_50", "yolo11s"):
    marker = read_marker(stage)
    if marker:
        stages.append(marker)
final_report = {
    "status": "TRAINING_AND_SINGLE_TEST_EVALUATION_RECORDED",
    "training_completed_in_this_colab_runtime": True,
    "session_dir": str(SESSION_DIR),
    "india_zip": str(INDIA_ZIP),
    "india_zip_sha256": ZIP_SHA256,
    "class_mapping_file": str(SESSION_DIR / "rdd_india_verified_class_mapping.json"),
    "stages": stages,
    "test_evaluation": json.loads((SESSION_DIR / "test_evaluation_completed.json").read_text(encoding="utf-8")),
    "artifacts": {
        "dataset_inventory": str(SESSION_DIR / "dataset_inventory.json"),
        "conversion_report": str(SESSION_DIR / "conversion_report.json"),
        "dataset_validation_report": str(SESSION_DIR / "dataset_validation_report.json"),
        "split_manifest": str(SESSION_DIR / "split_manifest.json"),
        "leakage_report": str(SESSION_DIR / "leakage_report.json"),
        "class_distribution": str(SESSION_DIR / "class_distribution.png"),
        "annotation_preview": str(SESSION_DIR / "annotation_preview.png"),
        "final_test_plots": str(SESSION_DIR / "final_test_evaluation"),
    },
    "preserved_checkpoint_policy": "Each attempt has its own experiment directory. Success markers point at Drive weights/best.pt and weights/last.pt.",
}
save_json("final_training_report.json", final_report)
lines = [
    "# RDD India verified YOLO training report",
    "",
    f"Session: `{SESSION_DIR}`",
    "",
    f"India archive SHA-256: `{ZIP_SHA256}`",
    "",
    "Class map used for this run: `0 D00`, `1 D10`, `2 D20`, `3 D40`.",
    "",
    "| Stage | Status | Validation mAP50-95 | Best checkpoint |",
    "|---|---|---:|---|",
]
for stage in stages:
    lines.append(
        f"| {stage.get('stage')} | {stage.get('status')} | {stage.get('val_map50_95')} | `{stage.get('best_pt')}` |"
    )
test_report = final_report["test_evaluation"]
lines.extend(
    [
        "",
        f"Single test evaluation stage: `{test_report['selected_stage']}`.",
        "",
        f"Test mAP50-95: `{test_report['map50_95']}`.",
        "",
        "The training YAML did not include the test split. Official unlabeled India test images were not scored.",
        "",
    ]
)
save_text("final_training_report.md", "\n".join(lines))
print("Final report written under", SESSION_DIR)
"""))

cells.append(md("""
## Phase 19 — InfraScan FastAPI integration documentation

The trained checkpoint stays in the Drive session. This phase writes integration instructions beside it and does not copy weights into `ml/models`, does not edit the API, and does not change score thresholds.

Current backend state to preserve:

- `ml/detection.py` still loads `ml/models/damage_detector.pt` and still contains the unverified five-name `RDD_CLASS_NAMES` dictionary.
- `backend/main.py` suppresses detector output while that old mapping is unverified.
- A four-class India checkpoint is a different label space from IDs 0–4. Do not point the current loader at it until a reviewed change replaces that dictionary with `0 D00`, `1 D10`, `2 D20`, `3 D40` and the deployment is approved separately.
- Keep `class_mapping_verified_by_user` false for the old local dataset. This new mapping file is evidence only for the India XML conversion created here.
"""))

cells.append(code(r"""
if not GATES.get("test_evaluated"):
    raise RuntimeError("Integration notes are written after the single test evaluation so they can name the selected checkpoint.")
test_report = json.loads((SESSION_DIR / "test_evaluation_completed.json").read_text(encoding="utf-8"))
instructions = f'''# InfraScan FastAPI integration notes for the verified India YOLO run

This file was produced by `07_rdd_india_verified_yolo_training.ipynb`. It does not deploy a model.

## Selected artifact

- Session: `{SESSION_DIR}`
- Checkpoint: `{test_report['checkpoint']}`
- SHA-256: `{test_report['checkpoint_sha256']}`
- Mapping: `{SESSION_DIR / 'rdd_india_verified_class_mapping.json'}`
- Class order: 0 D00, 1 D10, 2 D20, 3 D40
- Test evaluation: one run, recorded in `test_evaluation_completed.json`

## Do not change in this handoff

- Do not overwrite `application/ml/models/damage_detector.pt` or any backup.
- Do not edit `.env`, database rows, score thresholds, or the production API in this notebook.
- Do not treat RDD_SPLIT IDs 0–4 as the same IDs as this model.
- Do not use source `label_map.pbtxt` IDs 1–4 as YOLO IDs.

## Reviewed integration sequence

1. Compare the checkpoint SHA-256 with this file and with `final_training_report.json`.
2. Confirm `rdd_india_verified_class_mapping.json` has `mapping_status` VERIFIED and the same evidence hash recorded in the stage markers.
3. Copy the checkpoint to a new review folder outside `ml/models`. Leave the existing detector file in place.
4. After a separate deployment approval, update the detector loader to this checkpoint and to the four verified names, in this order. Install a compatible Ultralytics runtime in the API environment.
5. Re-enable detector responses only after an isolated inference check. The current API suppression stays in place until that review.
6. Update the evaluation report from the Colab `final_test_metrics.json` and the split manifest. Do not mix these metrics with the old five-class pilot report.
'''
save_text("infrascan_fastapi_integration.md", instructions)
print("Integration notes:", SESSION_DIR / "infrascan_fastapi_integration.md")
print("No application weights or API files were changed by this notebook.")
"""))

notebook = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "colab": {"name": "07_rdd_india_verified_yolo_training.ipynb"},
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "pygments_lexer": "ipython3"},
    },
    "cells": cells,
}
OUT.write_text(json.dumps(notebook, indent=1, ensure_ascii=False), encoding="utf-8")
print(OUT, "cells", len(cells))
