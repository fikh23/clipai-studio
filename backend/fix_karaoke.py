from pathlib import Path

path = Path("app/services/karaoke_renderer.py")
source = path.read_text()

start_marker = "    def draw_karaoke(frame, group, current_time):"
end_marker = "    temp_path = destination.with_name("

start = source.find(start_marker)
end = source.find(end_marker, start)

if start == -1 or end == -1:
    raise RuntimeError("Batas fungsi tidak ditemukan. File tidak diubah.")

new_function = '''    def draw_karaoke(frame, group, current_time):
        image = Image.fromarray(
            cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        )
        draw = ImageDraw.Draw(image)

        visible_words = [
            word for word in group["words"]
            if word["start"] <= current_time
        ]

        if not visible_words:
            return frame

        visible_lines = []
        current_line = []
        current_width = 0

        for word in visible_words:
            word_width = draw.textbbox(
                (0, 0), word["text"],
                font=font, stroke_width=2
            )[2]

            needed = word_width + (
                space_width if current_line else 0
            )

            if current_line and current_width + needed > width - 70:
                visible_lines.append(current_line)
                current_line = []
                current_width = 0
                needed = word_width

            current_line.append(word)
            current_width += needed

        if current_line:
            visible_lines.append(current_line)

        lines = visible_lines[-2:]

        y = height - 115 - (
            len(lines) * line_height + (len(lines) - 1) * 8
        )

        active_word = None
        for word in visible_words:
            if word["start"] <= current_time < word["end"]:
                active_word = word
                break

        if active_word is None:
            active_word = visible_words[-1]

        for line in lines:
            widths = [
                draw.textbbox(
                    (0, 0), word["text"],
                    font=font, stroke_width=2
                )[2]
                for word in line
            ]

            total_width = sum(widths) + space_width * (len(line) - 1)
            x = (width - total_width) // 2

            for word, word_width in zip(line, widths):
                color = (
                    "#FACC15"
                    if word is active_word
                    else "#FFFFFF"
                )

                draw.text(
                    (x, y),
                    word["text"],
                    font=font,
                    fill=color,
                    stroke_width=2,
                    stroke_fill="#000000"
                )

                x += word_width + space_width

            y += line_height + 8

        return cv2.cvtColor(
            np.array(image),
            cv2.COLOR_RGB2BGR
        )

'''

updated = source[:start] + new_function + source[end:]

compile(updated, str(path), "exec")

backup = path.with_name("karaoke_renderer_backup_before_progressive.py")
backup.write_text(source)
path.write_text(updated)

print("Berhasil mengganti draw_karaoke.")
print(f"Backup: {backup}")
print("Sintaks Python: LULUS")
