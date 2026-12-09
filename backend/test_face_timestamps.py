from pathlib import Path
import cv2
import mediapipe as mp

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

model = Path("models/mediapipe/blaze_face_short_range.tflite")

options = vision.FaceDetectorOptions(
    base_options=python.BaseOptions(
        model_asset_path=str(model.resolve())
    ),
    min_detection_confidence=0.2
)

detector = vision.FaceDetector.create_from_options(options)

video = Path("../storage/exports/clip_highlight_001.mp4")
capture = cv2.VideoCapture(str(video))

print("TES DETEKSI WAJAH")
print("=================")

for seconds in [1, 3, 5, 10, 15, 20, 25, 30, 40, 50, 55]:
    capture.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000)
    success, frame = capture.read()

    if not success:
        print(f"{seconds}s: frame gagal dibaca")
        continue

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    result = detector.detect(image)

    print(f"{seconds}s: {len(result.detections)} wajah")

capture.release()
detector.close()
