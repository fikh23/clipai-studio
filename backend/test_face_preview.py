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
output = Path("../storage/exports")
capture = cv2.VideoCapture(str(video))

for seconds in [1, 40]:
    capture.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000)
    success, frame = capture.read()

    if not success:
        print(f"Gagal membaca detik {seconds}")
        continue

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = detector.detect(image)

    for i, detection in enumerate(result.detections, 1):
        box = detection.bounding_box
        score = detection.categories[0].score

        x1, y1 = box.origin_x, box.origin_y
        x2, y2 = x1 + box.width, y1 + box.height

        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
        cv2.putText(
            frame,
            f"Face {i}: {score:.2f}",
            (x1, max(25, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

    path = output / f"face_preview_{seconds}s.jpg"
    if cv2.imwrite(str(path), frame):
        print(f"Berhasil: {path} | Total wajah: {len(result.detections)}")
    else:
        print(f"Gagal menyimpan: {path}")

capture.release()
detector.close()
