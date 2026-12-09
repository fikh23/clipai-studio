from pathlib import Path

import cv2
import mediapipe as mp
from ultralytics import YOLO

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# Lokasi model dan video
YOLO_MODEL = Path("yolo11n.pt")
FACE_MODEL = Path("models/mediapipe/blaze_face_short_range.tflite")
VIDEO_PATH = Path("../storage/exports/clip_highlight_001.mp4")
OUTPUT_DIR = Path("../storage/exports")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Muat kedua model
print("Memuat YOLO...")
yolo = YOLO(str(YOLO_MODEL))

print("Memuat MediaPipe...")
options = vision.FaceDetectorOptions(
    base_options=python.BaseOptions(
        model_asset_path=str(FACE_MODEL.resolve())
    ),
    min_detection_confidence=0.2
)
face_detector = vision.FaceDetector.create_from_options(options)

# Baca video pada detik 1 dan 40
capture = cv2.VideoCapture(str(VIDEO_PATH))

for seconds in [1, 40]:
    capture.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000)
    success, frame = capture.read()

    if not success:
        print(f"Gagal membaca frame {seconds}s")
        continue

    # Deteksi objek YOLO
    yolo_result = yolo(frame, verbose=False)[0]

    for box in yolo_result.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        confidence = float(box.conf[0])
        class_id = int(box.cls[0])
        label = yolo.names[class_id]

        cv2.rectangle(
            frame, (x1, y1), (x2, y2),
            (255, 120, 0), 2
        )
        cv2.putText(
            frame, f"{label} {confidence:.2f}",
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55,
            (255, 120, 0), 2
        )

    # Deteksi wajah MediaPipe
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )
    face_result = face_detector.detect(image)

    for index, detection in enumerate(face_result.detections, 1):
        bbox = detection.bounding_box
        score = detection.categories[0].score

        x1 = bbox.origin_x
        y1 = bbox.origin_y
        x2 = x1 + bbox.width
        y2 = y1 + bbox.height

        cv2.rectangle(
            frame, (x1, y1), (x2, y2),
            (0, 255, 0), 3
        )
        cv2.putText(
            frame, f"Face {index} {score:.2f}",
            (x1, max(20, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65,
            (0, 255, 0), 2
        )

    output_path = OUTPUT_DIR / f"face_object_preview_{seconds}s.jpg"

    if cv2.imwrite(str(output_path), frame):
        print(
            f"{seconds}s: "
            f"{len(yolo_result.boxes)} objek YOLO, "
            f"{len(face_result.detections)} wajah"
        )
        print("Preview:", output_path.resolve())
    else:
        print("Gagal menyimpan:", output_path)

capture.release()
face_detector.close()

print("\nPengujian selesai.")
