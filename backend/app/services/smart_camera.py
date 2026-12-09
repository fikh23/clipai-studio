from pathlib import Path

import cv2
from ultralytics import YOLO


MODEL_NAME = "yolo11n.pt"
CONFIDENCE_THRESHOLD = 0.35
SAMPLE_INTERVAL = 0.5
SMOOTHING = 0.25

_model = None


def get_model():
    global _model

    if _model is None:
        _model = YOLO(MODEL_NAME)

    return _model


def smooth_value(previous, current, factor=SMOOTHING):
    if previous is None:
        return current

    return previous + (current - previous) * factor


def analyze_camera_focus(video_path: str) -> dict:
    source = Path(video_path).resolve()

    if not source.is_file():
        raise FileNotFoundError("Video tidak ditemukan.")

    model = get_model()
    capture = cv2.VideoCapture(str(source))

    if not capture.isOpened():
        raise RuntimeError("Video gagal dibuka.")

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = (
        capture.get(cv2.CAP_PROP_FRAME_COUNT) / fps
        if fps > 0 else 0
    )

    focus_data = []
    previous_x = None
    previous_y = None
    previous_zoom = None

    try:
        current_time = 0.0

        while current_time < duration:
            capture.set(
                cv2.CAP_PROP_POS_MSEC,
                current_time * 1000
            )

            success, frame = capture.read()

            if not success:
                current_time += SAMPLE_INTERVAL
                continue

            results = model.predict(
                frame,
                device="mps",
                conf=CONFIDENCE_THRESHOLD,
                verbose=False
            )

            candidates = []

            for result in results:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    class_name = model.names[class_id]
                    confidence = float(box.conf[0])

                    if class_name != "person":
                        continue

                    x1, y1, x2, y2 = map(
                        float,
                        box.xyxy[0].tolist()
                    )

                    box_width = x2 - x1
                    box_height = y2 - y1

                    if box_width <= 0 or box_height <= 0:
                        continue

                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2

                    area_ratio = (
                        box_width * box_height
                    ) / (width * height)

                    candidates.append({
                        "x": center_x,
                        "y": center_y,
                        "x_normalized": center_x / width,
                        "y_normalized": center_y / height,
                        "bbox": [
                            round(x1),
                            round(y1),
                            round(x2),
                            round(y2)
                        ],
                        "width": box_width,
                        "height": box_height,
                        "area_ratio": area_ratio,
                        "confidence": confidence
                    })

            if candidates:
                # Prioritaskan orang dengan area terbesar.
                target = max(
                    candidates,
                    key=lambda item: (
                        item["area_ratio"] * item["confidence"]
                    )
                )

                target_x = target["x"] / width

                # Arahkan fokus sedikit ke bagian atas tubuh.
                box_height = target["area_ratio"] ** 0.5
                target_y = (
                    target["y"] / height
                    - box_height * 0.20
                )

                target_y = max(0.0, min(1.0, target_y))

                # Zoom dibuat lebih terlihat dan tetap dibatasi.
                target_zoom = max(
                    1.12,
                    min(
                        1.40,
                        0.75 / max(target["area_ratio"] ** 0.5, 0.01)
                    )
                )

                status = "person_detected"

            else:
                # Pertahankan fokus terakhir saat deteksi terputus.
                target_x = previous_x if previous_x is not None else 0.5
                target_y = previous_y if previous_y is not None else 0.5
                target_zoom = previous_zoom if previous_zoom is not None else 1.0
                status = "no_person"

            previous_x = smooth_value(previous_x, target_x)
            previous_y = smooth_value(previous_y, target_y)
            previous_zoom = smooth_value(
                previous_zoom,
                target_zoom
            )

            focus_data.append({
                "time": round(current_time, 3),
                "focus_x": round(previous_x, 5),
                "focus_y": round(previous_y, 5),
                "zoom": round(previous_zoom, 4),
                "status": status,
                "person_count": len(candidates),
                "people": candidates
            })

            current_time += SAMPLE_INTERVAL

    finally:
        capture.release()

    return {
        "video_width": width,
        "video_height": height,
        "duration_seconds": round(duration, 3),
        "sample_interval": SAMPLE_INTERVAL,
        "total_samples": len(focus_data),
        "focus_data": focus_data
    }
