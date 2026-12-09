from math import sqrt


def box_area(box):
    x1, y1, x2, y2 = box
    return max(0, x2 - x1) * max(0, y2 - y1)


def face_inside_person(face, person):
    fx1, fy1, fx2, fy2 = face["bbox"]
    px1, py1, px2, py2 = person["bbox"]

    center_x = (fx1 + fx2) / 2
    center_y = (fy1 + fy2) / 2

    person_width = px2 - px1
    person_height = py2 - py1

    person_area = box_area(person["bbox"])
    face_area = box_area(face["bbox"])

    if person_area <= 0 or person_width <= 0 or person_height <= 0:
        return False

    # Titik tengah wajah harus berada di dalam tubuh.
    inside = (
        px1 <= center_x <= px2
        and py1 <= center_y <= py2
    )

    # Wajah harus berada di bagian atas tubuh.
    relative_face_y = (center_y - py1) / person_height
    upper_body = 0.0 <= relative_face_y <= 0.55

    # Ukuran wajah tidak boleh terlalu besar dibanding tubuh.
    reasonable_size = face_area / person_area <= 0.25

    # Rasio lebar dan tinggi wajah harus masuk akal.
    face_width = fx2 - fx1
    face_height = fy2 - fy1

    if face_height <= 0:
        return False

    face_ratio = face_width / face_height
    reasonable_shape = 0.5 <= face_ratio <= 1.8

    return (
        inside
        and upper_body
        and reasonable_size
        and reasonable_shape
    )


def make_target(candidate, target_type, label, width, height):
    x1, y1, x2, y2 = candidate["bbox"]

    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2

    area_ratio = box_area(candidate["bbox"]) / (width * height)

    # Objek non-manusia tidak memicu zoom otomatis.
    # Zoom manusia dibatasi agar framing tetap natural.
    if target_type == "object":
        zoom = 1.0
    else:
        zoom = max(
            1.0,
            min(1.15, 0.75 / max(sqrt(area_ratio), 0.01))
        )

    return {
        "target_type": target_type,
        "label": label,
        "focus_x": round(center_x / width, 5),
        "focus_y": round(center_y / height, 5),
        "zoom": round(zoom, 4),
        "confidence": round(candidate["confidence"], 4),
        "bbox": candidate["bbox"]
    }


def select_focus_target(people, faces, objects, width, height):
    valid_pairs = []

    for person in people:
        for face in faces:
            if face_inside_person(face, person):
                valid_pairs.append((face, person))

    # Prioritaskan wajah manusia yang telah divalidasi.
    if valid_pairs:
        face, person = max(
            valid_pairs,
            key=lambda pair: pair[0]["confidence"]
        )

        return make_target(
            face,
            "face",
            "Wajah manusia",
            width,
            height
        )

    # Jika wajah tidak valid, pilih tubuh manusia terbesar.
    valid_people = [
        person for person in people
        if person["area_ratio"] >= 0.30
    ]

    if valid_people:
        selected = max(
            valid_people,
            key=lambda item: (
                item["area_ratio"] * item["confidence"]
            )
        )

        return make_target(
            selected,
            "person",
            "Manusia",
            width,
            height
        )

    # Tanpa manusia, gunakan komposisi kamera yang stabil.
    return None
