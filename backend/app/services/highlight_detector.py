import re
from bisect import bisect_right
from typing import Any


MIN_DURATION = 30.0
MAX_DURATION = 60.0

HOOK_KEYWORDS = [
    "ternyata", "rahasia", "fakta", "bayangkan", "jangan",
    "wajib", "penting", "mengejutkan", "tidak menyangka",
    "tidak pernah", "akhirnya", "berhasil", "gagal",
    "kesalahan", "bahaya", "masalah", "solusi",
    "kenapa", "mengapa", "bagaimana", "caranya",
    "pertama", "terbesar", "terbaik", "terburuk",
    "luar biasa", "percaya atau tidak"
]

EMOTION_KEYWORDS = [
    "sedih", "senang", "marah", "takut", "menyesal",
    "bahagia", "kecewa", "terharu", "kaget", "hebat",
    "luar biasa", "menakjubkan", "menyakitkan",
    "mengejutkan", "bangga", "khawatir"
]

VALUE_KEYWORDS = [
    "caranya", "tips", "solusi", "belajar", "pelajaran",
    "pengalaman", "manfaat", "penting", "contoh",
    "langkah", "strategi", "alasan", "penyebab",
    "hasilnya", "kesimpulan"
]

QUESTION_KEYWORDS = [
    "kenapa", "mengapa", "bagaimana", "gimana",
    "apa itu", "berapa", "apakah", "benarkah"
]

WEAK_OPENINGS = [
    "dan ", "tapi ", "tetapi ", "karena ",
    "sehingga ", "kemudian ", "lalu ",
    "yang ", "ini ", "itu "
]

WEAK_ENDINGS = [
    "dan", "atau", "karena", "tetapi",
    "tapi", "sehingga", "yang", "untuk",
    "dengan", "kalau", "jika"
]


def count_matches(text: str, keywords: list[str]) -> int:
    return sum(
        1 for keyword in keywords
        if re.search(
            r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
            text
        )
    )


def score_segment_text(text: str) -> float:
    normalized = text.lower().strip()

    if not normalized:
        return 0.0

    score = 0.0
    numbers = re.findall(r"\d+(?:[.,]\d+)?", normalized)

    score += min(len(numbers) * 1.5, 4)
    score += min(count_matches(normalized, HOOK_KEYWORDS) * 1.5, 6)
    score += min(count_matches(normalized, EMOTION_KEYWORDS) * 1.2, 4)
    score += min(count_matches(normalized, VALUE_KEYWORDS) * 1.2, 4)
    score += min(count_matches(normalized, QUESTION_KEYWORDS) * 1.2, 3)

    if "?" in text:
        score += 1.5
    if "!" in text:
        score += 1.0
    if len(normalized.split()) >= 12:
        score += 0.5

    return score


def score_hook(text: str) -> float:
    normalized = text.lower().strip()

    if not normalized:
        return 0.0

    score = 0.0
    score += min(count_matches(normalized, HOOK_KEYWORDS) * 2, 6)
    score += min(count_matches(normalized, QUESTION_KEYWORDS) * 1.5, 3)

    if "?" in text:
        score += 1.5
    if "!" in text:
        score += 1.0
    if re.search(r"\d+(?:[.,]\d+)?", normalized):
        score += 1.0
    if any(normalized.startswith(item) for item in WEAK_OPENINGS):
        score -= 2.0

    return max(score, 0.0)


def score_context(text: str) -> float:
    words = text.lower().strip().split()

    if not words:
        return 0.0

    score = 5.0

    if any(text.lower().strip().startswith(item) for item in WEAK_OPENINGS):
        score -= 2.0

    if words[-1].strip(".,!?;:") in WEAK_ENDINGS:
        score -= 2.5

    if len(words) < 35:
        score -= 1.0

    if text.rstrip().endswith((",", ":", "-")):
        score -= 1.0

    return max(score, 0.0)


def build_candidates(
    segments: list[dict],
    start_index: int,
    min_duration: float,
    max_duration: float
) -> list[dict[str, Any]]:
    start_time = float(segments[start_index]["start"])
    selected = []
    candidates = []

    for segment in segments[start_index:]:
        segment_start = float(segment["start"])
        segment_end = float(segment["end"])

        if segment_end <= segment_start:
            continue

        if segment_end - start_time > max_duration:
            break

        selected.append(segment)
        duration = segment_end - start_time

        if duration < min_duration:
            continue

        text = " ".join(
            item.get("text", "").strip()
            for item in selected
            if item.get("text", "").strip()
        ).strip()

        if not text:
            continue

        words = text.split()
        density = len(words) / max(duration, 1.0)

        hook_text = " ".join(
            item.get("text", "").strip()
            for item in selected
            if float(item["start"]) < start_time + 5
        )

        content_score = sum(
            score_segment_text(item.get("text", ""))
            for item in selected
        )

        average_content = content_score / max(len(selected), 1)
        hook_score = score_hook(hook_text)
        context_score = score_context(text)
        density_score = min(density * 2, 5)
        duration_preference = max(
            0.0, 5.0 - abs(duration - 45.0) / 3.0
        )

        total_score = (
            average_content * 2.0
            + hook_score * 2.5
            + context_score * 1.5
            + density_score
            + duration_preference
        )

        candidates.append({
            "title": " ".join(words[:10])[:190],
            "start_time": round(start_time, 2),
            "end_time": round(segment_end, 2),
            "duration": round(duration, 2),
            "score": round(total_score, 2),
            "hook_score": round(hook_score, 2),
            "context_score": round(context_score, 2),
            "text": text
        })

    return candidates



STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "ini", "itu",
    "untuk", "dengan", "atau", "karena", "adalah",
    "saya", "kamu", "dia", "mereka", "kita", "kami",
    "ada", "akan", "bisa", "jadi", "sudah", "belum",
    "tidak", "ya", "apa", "bagaimana", "kalau",
    "dalam", "pada", "juga", "lebih", "sangat",
    "sebuah", "satu", "dua", "tiga", "saat", "oleh"
}


def content_similarity(text_a: str, text_b: str) -> float:
    words_a = {
        word for word in re.findall(r"\b[a-zA-Z0-9]+\b", text_a.lower())
        if len(word) > 2 and word not in STOPWORDS
    }
    words_b = {
        word for word in re.findall(r"\b[a-zA-Z0-9]+\b", text_b.lower())
        if len(word) > 2 and word not in STOPWORDS
    }

    if not words_a or not words_b:
        return 0.0

    intersection = len(words_a & words_b)
    union = len(words_a | words_b)

    return intersection / union if union else 0.0


def select_best_combination(
    candidates: list[dict],
    limit: int,
    similarity_threshold: float = 0.55
) -> list[dict]:
    if not candidates or limit <= 0:
        return []

    ranked = sorted(
        candidates,
        key=lambda item: item["score"],
        reverse=True
    )

    selected = []

    for candidate in ranked:
        overlaps = any(
            candidate["start_time"] < existing["end_time"]
            and candidate["end_time"] > existing["start_time"]
            for existing in selected
        )

        if overlaps:
            continue

        too_similar = any(
            content_similarity(
                candidate.get("text", ""),
                existing.get("text", "")
            ) >= similarity_threshold
            for existing in selected
        )

        if too_similar:
            continue

        selected.append(candidate)

        if len(selected) >= limit:
            break

    return sorted(
        selected,
        key=lambda item: item["start_time"]
    )


def detect_highlights(
    segments: list[dict],
    min_duration: float = MIN_DURATION,
    max_duration: float = MAX_DURATION,
    limit: int = 5
) -> list[dict]:
    if not segments or limit <= 0:
        return []

    if min_duration <= 0 or max_duration < min_duration:
        raise ValueError("Rentang durasi kandidat tidak valid.")

    normalized_segments = sorted(
        segments,
        key=lambda item: float(item["start"])
    )

    candidates = []

    for index in range(len(normalized_segments)):
        candidates.extend(
            build_candidates(
                normalized_segments,
                index,
                min_duration,
                max_duration
            )
        )

    return select_best_combination(candidates, limit)
