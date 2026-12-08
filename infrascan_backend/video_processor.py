"""
InfraScan Drone & Dashcam Video Triage Engine
Extracts sharpest keyframes at fixed intervals, filters motion-blurred frames,
and runs the unified multi-tier AI orchestrator on each keyframe.
"""

from pathlib import Path
import uuid
import cv2
import numpy as np


def process_inspection_video(
    video_path: str,
    raw_dir: Path,
    processed_dir: Path,
    asset_type: str,
    orchestrator,
    sample_interval_sec: float = 1.0,
    max_keyframes: int = 12
) -> dict:
    """
    Processes a drone or dashcam video stream end-to-end through the unified AI orchestrator.
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError("Unable to open uploaded video stream. Ensure format is MP4, AVI, or MOV.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0 or np.isnan(fps):
        fps = 30.0

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration_sec = round(total_frames / fps, 1) if total_frames > 0 else 0.0
    frame_step = max(1, int(round(fps * sample_interval_sec)))

    frame_idx = 0
    blurry_skipped = 0
    keyframe_results = []
    all_video_detections = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % frame_step != 0:
            frame_idx += 1
            continue

        if len(keyframe_results) >= max_keyframes:
            break

        timestamp_sec = round(frame_idx / fps, 2)

        h_orig, w_orig = frame.shape[:2]
        max_dim = 1280
        if max(h_orig, w_orig) > max_dim:
            scale = max_dim / float(max(h_orig, w_orig))
            frame = cv2.resize(
                frame,
                (int(w_orig * scale), int(h_orig * scale)),
                interpolation=cv2.INTER_AREA
            )

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if blur_score < 35.0:
            blurry_skipped += 1
            frame_idx += 1
            continue

        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_norm = clahe.apply(l_ch)
        proc_frame = cv2.cvtColor(cv2.merge((l_norm, a_ch, b_ch)), cv2.COLOR_LAB2BGR)

        frame_uuid = str(uuid.uuid4())
        raw_filename = f"vidframe_{frame_uuid}.jpg"
        proc_filename = f"vidproc_{frame_uuid}.jpg"
        mask_filename = f"mask_vidproc_{frame_uuid}.png"
        overlay_filename = f"overlay_vidproc_{frame_uuid}.jpg"

        raw_frame_path = raw_dir / raw_filename
        proc_frame_path = processed_dir / proc_filename
        mask_disk_path = processed_dir / mask_filename
        overlay_disk_path = processed_dir / overlay_filename

        cv2.imwrite(str(raw_frame_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        cv2.imwrite(str(proc_frame_path), proc_frame, [cv2.IMWRITE_JPEG_QUALITY, 92])

        pipeline_out = orchestrator.run_full_frame_pipeline(
            raw_path=str(raw_frame_path),
            processed_path=str(proc_frame_path),
            mask_path=str(mask_disk_path),
            overlay_path=str(overlay_disk_path),
            asset_type=asset_type,
            gradcam_path=None
        )

        detections = pipeline_out["detections"]
        geometry = pipeline_out["geometry"]
        cond_eval = pipeline_out["condition_assessment"]
        seg_info = pipeline_out["segmentation"]

        h_norm, w_norm = proc_frame.shape[:2]
        frame_entry = {
            "frame_index": frame_idx,
            "timestamp_sec": timestamp_sec,
            "blur_score": round(blur_score, 1),
            "dimensions": {"width": w_norm, "height": h_norm},
            "detections_count": len(detections),
            "detections": detections,
            "crack_geometry": geometry,
            "condition_assessment": cond_eval,
            "pipeline_telemetry": pipeline_out["pipeline_telemetry"],
            "segmentation": {
                "crack_pixels": seg_info["crack_pixels"],
                "crack_pixel_ratio": seg_info["crack_pixel_ratio"]
            },
            "urls": {
                "raw_image": f"/uploads/raw/{raw_filename}",
                "processed_image": f"/uploads/processed/{proc_filename}",
                "overlay_image": f"/uploads/processed/{overlay_filename}",
                "mask_image": f"/uploads/processed/{mask_filename}"
            }
        }

        keyframe_results.append(frame_entry)
        all_video_detections.extend(detections)
        frame_idx += 1

    cap.release()

    if not keyframe_results:
        raise ValueError("No sharp keyframes could be extracted from the uploaded video.")

    worst_frame = min(
        keyframe_results,
        key=lambda f: f["condition_assessment"].get("condition_index", 100.0)
    )

    defective_frames_count = sum(
        1 for f in keyframe_results
        if f["detections_count"] > 0 or f["crack_geometry"].get("crack_detected", False)
    )

    total_crack_length_mm = round(
        sum(f["crack_geometry"].get("length_mm", 0.0) for f in keyframe_results), 1
    )
    max_aperture_mm = round(
        max((f["crack_geometry"].get("max_width_mm", 0.0) for f in keyframe_results), default=0.0), 2
    )

    return {
        "video_telemetry": {
            "fps": round(fps, 1),
            "total_frames": total_frames,
            "duration_sec": duration_sec,
            "keyframes_analyzed": len(keyframe_results),
            "blurry_frames_skipped": blurry_skipped,
            "defective_keyframes": defective_frames_count,
            "cumulative_crack_length_mm": total_crack_length_mm,
            "peak_aperture_width_mm": max_aperture_mm
        },
        "worst_keyframe": worst_frame,
        "keyframes": keyframe_results,
        "all_detections": all_video_detections
    }