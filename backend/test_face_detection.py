from pathlib import Path

import cv2
import mediapipe as mp

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


MODEL_PATH = Path("models/mediapipe/blaze_face_short_range.tflite")
VIDEO_PATH = Path("../storage/exports/clip_highlight_001.mp4")

options = vision.FaceDetectorOptions(
    base_options=python.BaseOptions(
        model_asset_path=str(MODEL_PATH.resolve())
    ),
    min_detection_confidence=0.5
)

detector = vision.FaceDetector.create_from_options(options)

capture = cv2.VideoCapture(str(VIDEO_PATH))
capture.set(cv2.CAP_PROP_POS_MSEC, 1000)

success, frame = capture.read()
capture.release()

if not success:
    raise RuntimeError("Frame video gagal dibaca.")

rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

mp_image = mp.Image(
    image_format=mp.ImageFormat.SRGB,
    data=rgb
)

result = detector.detect(mp_image)

for index, detection in enumerate(result.detections, start=1):
    bbox = detection.bounding_box
    score = detection.categories[0].score

    print(f"Wajah {index}:")
    print("  Confidence:", round(score, 4))
    print(
        "  Posisi:",
        bbox.origin_x,
        bbox.origin_y,
        bbox.width,
        bbox.height
    )

    x1 = bbox.origin_x
    y1 = bbox.origin_y
    x2 = x1 + bbox.width
    y2 = y1 + bbox.height

    cv2.rectangle(
        frame,
        (x1, y1),
        (x2, y2),
        (0, 255, 0),
        3
    )

output_path = Path("../storage/exports/face_detection_preview.jpg").resolve()
output_path.parent.mkdir(parents=True, exist_ok=True)

saved = cv2.imwrite(str(output_path), frame)

if not saved:
    raise RuntimeError(f"Gagal menyimpan gambar: {output_path}")

print("File berhasil disimpan:", output_path)
print("Ukuran gambar:", frame.shape)

detector.close()

print("\nTotal wajah terdeteksi:", len(result.detections))
print("Preview: storage/exports/face_detection_preview.jpg")
