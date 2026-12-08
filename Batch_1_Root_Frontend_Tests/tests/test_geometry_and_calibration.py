"""
Unit and Integration Tests for Forensic Crack Geometry & Scale Calibration
"""

import sys
from pathlib import Path
import cv2
import numpy as np

backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.ai.geometry import extract_crack_geometry


def test_geometry_empty_mask():
    # Empty mask (no defect)
    empty_mask = np.zeros((400, 400), dtype=np.uint8)
    res = extract_crack_geometry(empty_mask, pixel_scale_mm=None)
    assert res["has_defect"] is False
    assert res["crack_type"] == "None"
    assert res["is_calibrated"] is False
    assert res["length_px"] == 0.0
    assert res["length_mm"] is None
    assert res["severity"] == "Normal"
    print("[PASS] Empty Mask Geometry Test: Defect=False, Severity=Normal")


def test_geometry_uncalibrated_pixel_mode():
    # Vertical synthetic crack: 200px long, 10px wide
    mask = np.zeros((500, 500), dtype=np.uint8)
    mask[150:350, 245:255] = 255

    res = extract_crack_geometry(mask, pixel_scale_mm=None)
    assert res["has_defect"] is True
    assert res["is_calibrated"] is False
    assert res["length_px"] > 150.0
    assert res["length_mm"] is None, "Physical mm must be None when uncalibrated"
    assert res["mean_width_px"] > 5.0
    assert res["mean_width_mm"] is None
    assert res["area_px"] == 200 * 10
    assert res["crack_density_pct"] > 0.0
    assert res["crack_type"] == "Vertical Crack"
    print(f"[PASS] Uncalibrated Mode: Length={res['length_px']}px, MeanWidth={res['mean_width_px']:.1f}px, Pattern='{res['crack_type']}' (mm fields are None)")


def test_geometry_calibrated_millimeter_mode():
    # Vertical synthetic crack: 200px long, 10px wide with scale 0.5 mm/px
    mask = np.zeros((500, 500), dtype=np.uint8)
    mask[150:350, 245:255] = 255
    scale_mm = 0.5

    res = extract_crack_geometry(mask, pixel_scale_mm=scale_mm)
    assert res["has_defect"] is True
    assert res["is_calibrated"] is True
    assert res["length_mm"] is not None and res["length_mm"] > 80.0
    assert res["mean_width_mm"] is not None and res["mean_width_mm"] > 2.5
    assert res["max_width_mm"] is not None and res["max_width_mm"] > 3.0
    assert res["area_mm2"] is not None and res["area_mm2"] > 0.0
    print(f"[PASS] Calibrated Mode: Length={res['length_mm']}mm, MeanWidth={res['mean_width_mm']}mm, MaxWidth={res['max_width_mm']}mm, Severity={res['severity']}")


def test_crack_pattern_classification():
    # Horizontal crack
    h_mask = np.zeros((300, 300), dtype=np.uint8)
    h_mask[145:155, 50:250] = 255
    h_res = extract_crack_geometry(h_mask)
    assert "Horizontal" in h_res["crack_type"] or "Longitudinal" in h_res["crack_type"]
    print(f"[PASS] Horizontal Pattern Detection: Identified '{h_res['crack_type']}'")

    # Multi-component alligator cracking pattern (multiple disconnected crack fragments across surface)
    m_mask = np.zeros((300, 300), dtype=np.uint8)
    for (x, y) in [(30, 40), (120, 50), (220, 45), (40, 150), (130, 160), (210, 170)]:
        m_mask[y:y+25, x:x+25] = 255
    m_res = extract_crack_geometry(m_mask)
    assert "Alligator" in m_res["crack_type"] or len(m_res["bounding_boxes"]) > 4
    print(f"[PASS] Alligator/Network Pattern Detection: Identified '{m_res['crack_type']}' with {len(m_res['bounding_boxes'])} bounding regions")


if __name__ == "__main__":
    test_geometry_empty_mask()
    test_geometry_uncalibrated_pixel_mode()
    test_geometry_calibrated_millimeter_mode()
    test_crack_pattern_classification()
    print("\nALL 4 GEOMETRY & CALIBRATION TESTS PASSED (100% SUCCESS)")
