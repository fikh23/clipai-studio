import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VIDEO = Path("../storage/exports/clip_highlight_001_ai_dynamic.mp4")
SRT = Path("../storage/exports/clip_highlight_001_sentence.srt")
TEMP = Path("../storage/exports/_karaoke_temp.mp4")
OUTPUT = Path("../storage/exports/clip_highlight_001_ai_karaoke.mp4")

if not VIDEO.is_file() or not SRT.is_file():
    raise FileNotFoundError("Video atau subtitle tidak ditemukan.")

if OUTPUT.exists() or TEMP.exists():
    raise FileExistsError("File output sudah ada. Tidak akan ditimpa.")

def seconds(value):
    h, m, rest = value.split(":")
    s, ms = rest.split(",")
    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000

content = SRT.read_text(encoding="utf-8-sig")
pattern = re.compile(
    r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*"
    r"(\d{2}:\d{2}:\d{2},\d{3})\s*\n(.*?)(?=\n\s*\n|\Z)",
    re.S
)

subtitles = []
for start, end, text in pattern.findall(content):
    text = " ".join(text.split())
    if text:
        subtitles.append((seconds(start), seconds(end), text.split()))

font_paths = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]

font_path = next((p for p in font_paths if Path(p).is_file()), None)
font = ImageFont.truetype(font_path, 38) if font_path else ImageFont.load_default()

capture = cv2.VideoCapture(str(VIDEO))
if not capture.isOpened():
    raise RuntimeError("Video gagal dibuka.")

fps = capture.get(cv2.CAP_PROP_FPS)
width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

writer = cv2.VideoWriter(
    str(TEMP),
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, height)
)

if not writer.isOpened():
    capture.release()
    raise RuntimeError("VideoWriter gagal dibuat.")

def layout_words(draw, words, max_width):
    lines = []
    current = []
    current_width = 0

    for word in words:
        word_width = draw.textbbox((0, 0), word, font=font, stroke_width=2)[2]
        space_width = draw.textbbox((0, 0), " ", font=font)[2]
        needed = word_width + (space_width if current else 0)

        if current and current_width + needed > max_width:
            lines.append(current)
            current = [word]
            current_width = word_width
        else:
            current.append(word)
            current_width += needed

    if current:
        lines.append(current)

    return lines[-2:]

def draw_karaoke(frame, words, active_index):
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(image)

    lines = layout_words(draw, words, width - 70)
    if not lines:
        return frame

    space_width = draw.textbbox((0, 0), " ", font=font)[2]
    line_heights = [
        draw.textbbox((0, 0), "Ag", font=font, stroke_width=2)[3]
        for _ in lines
    ]

    line_widths = [
        sum(draw.textbbox((0, 0), word, font=font, stroke_width=2)[2]
            for word in line) + space_width * (len(line)-1)
        for line in lines
    ]

    box_width = min(width - 30, max(line_widths) + 36)
    box_height = sum(line_heights) + (len(lines)-1)*8 + 26
    left = (width-box_width)//2
    top = height-115-box_height

    draw = ImageDraw.Draw(image)

    word_index = 0
    y = top+13

    for line, line_width, line_height in zip(lines, line_widths, line_heights):
        x = (width-line_width)//2

        for word in line:
            color = "#FACC15" if word_index == active_index else "#FFFFFF"
            draw.text(
                (x, y),
                word,
                font=font,
                fill=color,
                stroke_width=2,
                stroke_fill="#000000"
            )
            word_width = draw.textbbox(
                (0, 0), word, font=font, stroke_width=2
            )[2]
            x += word_width + space_width
            word_index += 1

        y += line_height+8

    return cv2.cvtColor(
        np.array(image.convert("RGB")),
        cv2.COLOR_RGB2BGR
    )

frame_index = 0
subtitle_index = 0

try:
    while True:
        success, frame = capture.read()
        if not success:
            break

        current_time = frame_index/fps

        while (
            subtitle_index < len(subtitles)
            and current_time >= subtitles[subtitle_index][1]
        ):
            subtitle_index += 1

        if subtitle_index < len(subtitles):
            start, end, words = subtitles[subtitle_index]

            if start <= current_time < end and words:
                word_duration = (end-start)/len(words)
                active_index = min(
                    len(words)-1,
                    int((current_time-start)/word_duration)
                )
                frame = draw_karaoke(frame, words, active_index)

        writer.write(frame)
        frame_index += 1

finally:
    capture.release()
    writer.release()

if frame_index != total_frames:
    TEMP.unlink(missing_ok=True)
    raise RuntimeError(f"Frame tidak lengkap: {frame_index}/{total_frames}")

try:
    result = subprocess.run([
        "ffmpeg", "-v", "error",
        "-i", str(TEMP),
        "-i", str(VIDEO),
        "-map", "0:v:0",
        "-map", "1:a?",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(OUTPUT)
    ], capture_output=True, text=True)

    if result.returncode != 0:
        raise RuntimeError(result.stderr[-2000:])

finally:
    TEMP.unlink(missing_ok=True)

print("RENDER KARAOKE SELESAI")
print("File:", OUTPUT)
print("Frame:", frame_index)
print("Subtitle:", len(subtitles))
print("Ukuran MB:", round(OUTPUT.stat().st_size/1024/1024, 2))
