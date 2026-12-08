
import json
import math
import os
from pathlib import Path
from datetime import datetime
from uuid import uuid4

from PIL import Image, ExifTags


# This file is stored in the backend folder by default.
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = Path(
    os.environ.get("INFRASCAN_DAMAGE_LOCATIONS_FILE", str(BASE_DIR / "damage_locations.json"))
)


def _to_degrees(value):
    """Convert EXIF GPS degrees/minutes/seconds to decimal degrees."""

    degrees, minutes, seconds = [float(x) for x in value]

    return degrees + (minutes / 60) + (seconds / 3600)


def extract_gps_coordinates(image_path):
    """
    Extract GPS coordinates from image EXIF metadata.

    Returns:
        Dictionary containing latitude and longitude,
        or None if GPS metadata is unavailable.
    """

    try:
        with Image.open(image_path) as image:

            exif = image.getexif()

            if not exif:
                return None

            gps_tag = next(
                (
                    tag
                    for tag, name in ExifTags.TAGS.items()
                    if name == "GPSInfo"
                ),
                None
            )

            if gps_tag is None:
                return None

            gps_info = exif.get_ifd(gps_tag)

            if not gps_info:
                return None

            gps_tags = {
                ExifTags.GPSTAGS.get(key, key): value
                for key, value in gps_info.items()
            }

            required_tags = (
                "GPSLatitude",
                "GPSLatitudeRef",
                "GPSLongitude",
                "GPSLongitudeRef"
            )

            if not all(tag in gps_tags for tag in required_tags):
                return None

            latitude = _to_degrees(
                gps_tags["GPSLatitude"]
            )

            longitude = _to_degrees(
                gps_tags["GPSLongitude"]
            )

            latitude_ref = gps_tags["GPSLatitudeRef"]
            longitude_ref = gps_tags["GPSLongitudeRef"]

            if isinstance(latitude_ref, bytes):
                latitude_ref = latitude_ref.decode("ascii")

            if isinstance(longitude_ref, bytes):
                longitude_ref = longitude_ref.decode("ascii")

            if latitude_ref == "S":
                latitude = -latitude

            if longitude_ref == "W":
                longitude = -longitude

            if not math.isfinite(latitude):
                return None

            if not math.isfinite(longitude):
                return None

            if not -90 <= latitude <= 90:
                return None

            if not -180 <= longitude <= 180:
                return None

            return {
                "latitude": latitude,
                "longitude": longitude
            }

    except Exception as error:
        print("GPS extraction error:", error)
        return None


def resolve_coordinates(
    image_path,
    manual_latitude=None,
    manual_longitude=None
):
    """
    Resolve image coordinates.

    Priority:
    1. EXIF GPS coordinates.
    2. Manually entered coordinates.

    Returns None if neither source is available.
    """

    # First try automatic GPS extraction.
    gps = extract_gps_coordinates(image_path)

    if gps:
        return {
            "latitude": gps["latitude"],
            "longitude": gps["longitude"],
            "source": "EXIF GPS"
        }

    # If EXIF GPS is unavailable, use manual coordinates.
    latitude_text = str(
        manual_latitude or ""
    ).strip()

    longitude_text = str(
        manual_longitude or ""
    ).strip()

    # Both fields empty means no location was supplied.
    if not latitude_text and not longitude_text:
        return None

    # Do not accept only one coordinate.
    if not latitude_text or not longitude_text:
        raise ValueError(
            "Please enter both latitude and longitude."
        )

    try:
        latitude = float(latitude_text)
        longitude = float(longitude_text)

    except (TypeError, ValueError):
        raise ValueError(
            "Latitude and longitude must be valid numbers."
        )

    if not math.isfinite(latitude):
        raise ValueError(
            "Latitude must be a finite number."
        )

    if not math.isfinite(longitude):
        raise ValueError(
            "Longitude must be a finite number."
        )

    if not -90 <= latitude <= 90:
        raise ValueError(
            "Latitude must be between -90 and 90."
        )

    if not -180 <= longitude <= 180:
        raise ValueError(
            "Longitude must be between -180 and 180."
        )

    return {
        "latitude": latitude,
        "longitude": longitude,
        "source": "Manual Entry"
    }


def save_damage_location(
    filename,
    coordinates,
    damage_type="Road damage detected",
    severity="Not available",
    user_id=None
):
    """
    Save a damage location in damage_locations.json.
    """

    DATA_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    records = load_damage_locations()

    record = {
        "id": str(uuid4()),
        "user_id": user_id,
        "filename": filename,
        "latitude": float(coordinates["latitude"]),
        "longitude": float(coordinates["longitude"]),
        "source": coordinates["source"],
        "damage_type": damage_type,
        "severity": severity,
        "timestamp": datetime.now().isoformat(
            timespec="seconds"
        )
    }

    records.append(record)

    with open(
        DATA_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            records,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Damage location saved:", record)

    return record


def load_damage_locations():
    """
    Load all saved damage locations.

    Returns an empty list if the file does not exist.
    """

    if not DATA_FILE.exists():
        return []

    try:
        with open(
            DATA_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            records = json.load(file)

        if not isinstance(records, list):
            print("Invalid damage locations JSON format.")
            return []

        return records

    except (json.JSONDecodeError, OSError) as error:
        print("Damage locations loading error:", error)
        return []
