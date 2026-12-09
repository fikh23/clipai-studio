from pathlib import Path

import cv2

from app.services.focus_detector import detect_focus_candidates
from app.services.focus_selector import select_focus_target
from app.services.object_tracker import ObjectTracker
from app.services.focus_smoother import FocusSmoother


SAMPLE_INTERVAL = 0.5


def analyze_dynamic_camera(
    video_path: str,
    start_time: float = 0.0,
    end_time: float = None
) -> dict:

    source = Path(video_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("Video sumber tidak ditemukan.")

    capture = cv2.VideoCapture(str(source))

    if not capture.isOpened():
        raise RuntimeError("Video gagal dibuka.")

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)

    if fps <= 0 or width <= 0 or height <= 0:
        capture.release()
        raise RuntimeError("Informasi video tidak valid.")

    source_duration = frame_count / fps

    if end_time is None:
        end_time = source_duration

    if start_time < 0 or end_time <= start_time:
        capture.release()
        raise ValueError("Rentang waktu video tidak valid.")

    if start_time >= source_duration or end_time > source_duration:
        capture.release()
        raise ValueError("Rentang waktu melebihi durasi video.")

    tracker = ObjectTracker(
        max_distance=0.20,
        max_missing=10,
        switch_confirmations=5
    )

    smoother = FocusSmoother(alpha=0.12)

    focus_data = []
    current_time = start_time

    face_count = 0
    person_count = 0
    object_count = 0
    no_target_count = 0

    try:
        while current_time < end_time:

            capture.set(
                cv2.CAP_PROP_POS_MSEC,
                current_time * 1000
            )

            success, frame = capture.read()

            if not success:
                current_time += SAMPLE_INTERVAL
                continue

            candidates = detect_focus_candidates(frame)

            people = candidates["people"]
            faces = candidates["faces"]
            objects = candidates["objects"]

            person_count += len(people)
            face_count += len(faces)
            object_count += len(objects)

            target = select_focus_target(
                people,
                faces,
                objects,
                width,
                height
            )

            tracked_target = tracker.update(target)

            if tracked_target is None:
                # Tidak ada manusia: pertahankan komposisi tengah.
                stable_target = {
                    "focus_x": 0.5,
                    "focus_y": 0.5,
                    "zoom": 1.0,
                    "target_type": "static",
                    "label": "Komposisi stabil"
                }
                no_target_count += 1
            else:
                stable_target = tracked_target

            smoothed_target = smoother.update(stable_target)
            focus = smoothed_target

            focus_data.append({
                "time": round(current_time - start_time, 3),
                "source_time": round(current_time, 3),
                "focus_x": round(focus["focus_x"], 5),
                "focus_y": round(focus["focus_y"], 5),
                "zoom": round(focus["zoom"], 4),
                "target_type": focus.get("target_type", "none"),
                "label": focus.get("label", ""),
                "status": (
                    "target_detected"
                    if target is not None
                    else "target_missing"
                ),
                "person_count": len(people),
                "face_count": len(faces),
                "object_count": len(objects)
            })

            current_time += SAMPLE_INTERVAL

    finally:
        capture.release()

    if not focus_data:
        raise RuntimeError("Tidak ada data analisis yang dihasilkan.")

    return {
        "video_width": width,
        "video_height": height,
        "source_duration_seconds": round(source_duration, 3),
        "source_start_time": start_time,
        "source_end_time": end_time,
        "duration_seconds": round(end_time - start_time, 3),
        "sample_interval": SAMPLE_INTERVAL,
        "total_samples": len(focus_data),
        "statistics": {
            "person_detections": person_count,
            "face_detections": face_count,
            "object_detections": object_count,
            "samples_without_target": no_target_count
        },
        "focus_data": focus_data
    }
