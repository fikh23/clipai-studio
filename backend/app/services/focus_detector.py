from pathlib import Path

import cv2
import mediapipe as mp
from ultralytics import YOLO

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


BASE_DIR = Path(__file__).resolve().parents[2]

YOLO_PATH = BASE_DIR / "yolo11n.pt"
FACE_PATH = (
    BASE_DIR
    / "models"
    / "mediapipe"
    / "blaze_face_short_range.tflite"
)

_yolo = None
_face_detector = None


def load_models():
    global _yolo, _face_detector

    if _yolo is None:
        _yolo = YOLO(str(YOLO_PATH))

    if _face_detector is None:
        options = vision.FaceDetectorOptions(
            base_options=python.BaseOptions(
                model_asset_path=str(FACE_PATH)
            ),
            min_detection_confidence=0.2
        )

        _face_detector = (
            vision.FaceDetector.create_from_options(options)
        )


def detect_focus_candidates(frame):
    load_models()

    height, width = frame.shape[:2]

    people = []
    objects = []
    faces = []

    # Deteksi manusia dan objek dengan YOLO
    results = _yolo.predict(
        frame,
        device="mps",
        conf=0.35,
        verbose=False
    )

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            label = _yolo.names[class_id]
            confidence = float(box.conf[0])

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            area_ratio = (
                max(0, x2 - x1) * max(0, y2 - y1)
            ) / (width * height)

            candidate = {
                "bbox": [x1, y1, x2, y2],
                "area_ratio": area_ratio,
                "confidence": confidence,
                "label": label
            }

            if label == "person":
                people.append(candidate)
            else:
                objects.append(candidate)

    # Deteksi wajah dengan MediaPipe
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    face_result = _face_detector.detect(image)

    for detection in face_result.detections:
        bbox = detection.bounding_box
        confidence = detection.categories[0].score

        x1 = max(0, bbox.origin_x)
        y1 = max(0, bbox.origin_y)
        x2 = min(width, x1 + bbox.width)
        y2 = min(height, y1 + bbox.height)

        if x2 <= x1 or y2 <= y1:
            continue

        faces.append({
            "bbox": [x1, y1, x2, y2],
            "confidence": float(confidence)
        })

    return {
        "people": people,
        "faces": faces,
        "objects": objects
    }
