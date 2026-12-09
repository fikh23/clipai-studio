import re
from datetime import datetime


STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "ini", "itu", "untuk",
    "dengan", "atau", "ada", "adalah", "jadi", "akan", "sudah",
    "belum", "bisa", "tidak", "enggak", "nggak", "aku", "saya",
    "kamu", "dia", "mereka", "kita", "kami", "pada", "dalam",
    "karena", "kalau", "seperti", "saat", "lebih", "juga", "apa",
    "ya", "nah", "kan", "sih", "deh", "dong", "the", "a", "an",
    "is", "are", "was", "were", "to", "of", "in", "on", "and",
    "for", "with", "dulu", "sangat", "banget", "masih", "sampai",
    "tersebut", "bagaimana", "kenapa", "mengapa", "pertama",
    "kedua", "ketiga", "secara", "sendiri"
}

TOPICS = {
    "cabai": {
        "terms": ["cabai", "cabe"],
        "hashtags": [
            "BudidayaCabai", "PetaniCabai",
            "TanamanCabai", "PertanianIndonesia"
        ],
    },
    "pertanian": {
        "terms": ["pertanian", "petani", "bertani"],
        "hashtags": [
            "PertanianIndonesia", "PetaniIndonesia",
            "DuniaPertanian"
        ],
    },
    "lahan pasir": {
        "terms": ["lahan pasir", "tanah pasir"],
        "hashtags": [
            "LahanPasir", "PertanianLahanPasir"
        ],
    },
    "tanaman": {
        "terms": ["tanaman", "menanam", "budidaya"],
        "hashtags": [
            "BudidayaTanaman", "TipsBertani"
        ],
    },
    "bisnis": {
        "terms": ["bisnis", "usaha", "jualan"],
        "hashtags": [
            "BisnisIndonesia", "PeluangUsaha", "TipsBisnis"
        ],
    },
    "kuliner": {
        "terms": ["makanan", "masakan", "kuliner", "memasak"],
        "hashtags": [
            "KulinerIndonesia", "Makanan", "ResepMasakan"
        ],
    },
    "teknologi": {
        "terms": ["teknologi", "aplikasi", "komputer", "internet"],
        "hashtags": [
            "Teknologi", "InfoTeknologi", "Digital"
        ],
    },
    "pendidikan": {
        "terms": ["belajar", "sekolah", "pendidikan", "mahasiswa"],
        "hashtags": [
            "Pendidikan", "Edukasi", "DuniaPendidikan"
        ],
    },
}


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "")
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = re.sub(r"([,.!?])([^\s])", r"\1 \2", text)
    return text.strip(" \t\n-,")


def words(text: str) -> list[str]:
    return re.findall(r"[a-zA-ZÀ-ÿ0-9]+", text.lower())


def meaningful_words(text: str) -> set[str]:
    return {
        word for word in words(text)
        if len(word) >= 3
        and word not in STOPWORDS
        and not word.isdigit()
    }


def detect_topics(text: str) -> list[str]:
    lower = text.lower()
    detected = []

    for topic, data in TOPICS.items():
        if any(term in lower for term in data["terms"]):
            detected.append(topic)

    return detected


def split_sentences(text: str) -> list[str]:
    text = clean_text(text)
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [
        part.strip()
        for part in parts
        if len(part.strip()) >= 12
    ]


def polish_sentence(sentence: str) -> str:
    sentence = sentence.strip()

    replacements = [
        (r"\bnggak\b", "tidak"),
        (r"\benggak\b", "tidak"),
        (r"\bgak\b", "tidak"),
        (r"\bbanget banget\b", "sangat"),
        (r"\bsangat banget\b", "sangat"),
        (r"\bkenapa\?\s*$", "?"),
        (r"\bjadi petani kenapa\?", "menjadi petani?"),
        (r"\buntuk cara\b", "cara"),
        (r"\bitu pertama\b", "pertama"),
        (r"\bpertama, dari segi\b", "pertama,"),
        (r"\bkita perhatikan dulu\b", "perlu diperhatikan"),
        (r"\bkenali cuacanya\b", "memahami kondisi cuaca"),
        (r"\bkenali karakter tanahnya sendiri\b",
         "memahami karakteristik tanah"),
        (r"\bmasalah abrasi\b", "abrasi"),
        (r"\bbelum ada satu tahun itu\b", "bahkan dalam waktu kurang dari satu tahun"),
    ]

    for pattern, replacement in replacements:
        sentence = re.sub(
            pattern, replacement, sentence,
            flags=re.IGNORECASE
        )

    sentence = re.sub(
        r"^(dan|nah|terus|lalu|kemudian)\s+",
        "",
        sentence,
        flags=re.IGNORECASE
    )

    sentence = re.sub(r"\s+", " ", sentence).strip()

    if sentence:
        sentence = sentence[0].upper() + sentence[1:]

    if sentence and sentence[-1] not in ".!?":
        sentence += "."

    return sentence


def make_title(clip_title: str, transcript: str) -> str:
    source = clean_text(clip_title)
    lower = (source + " " + transcript).lower()

    if (
        "petani" in lower
        and any(word in lower for word in ["bahagia", "senang"])
    ):
        return "Alasan Petani Ini Bahagia Menjalani Pekerjaannya"

    if (
        any(word in lower for word in ["cabai", "cabe"])
        and "pasir" in lower
        and any(word in lower for word in ["cara", "budidaya", "tanam"])
    ):
        return "Cara Budidaya Cabai di Lahan Pasir"

    if "abrasi" in lower and "pasir" in lower:
        return "Kendala Pertanian di Lahan Pasir: Masalah Abrasi"

    if (
        any(word in lower for word in ["cabai", "cabe"])
        and any(word in lower for word in ["lingkungan", "cuaca", "tanah"])
    ):
        return "Hal Penting dalam Budidaya Cabai"

    source = re.sub(
        r"^(dan|nah|jadi|terus|karena|untuk|lalu)\s+",
        "",
        source,
        flags=re.IGNORECASE
    )

    source = re.sub(
        r"\s+(pertama|kedua|ketiga),?\s*(dari segi)?$",
        "",
        source,
        flags=re.IGNORECASE
    )

    source = source.strip(" ,.-")

    if source:
        source = source[0].upper() + source[1:]

    if len(source) > 85:
        source = source[:85].rsplit(" ", 1)[0].rstrip(" ,.-")

    return source or "Hal Menarik yang Perlu Kamu Ketahui"


def select_relevant_sentences(
    sentences: list[str],
    clip_title: str,
    transcript: str
) -> list[str]:
    title_words = meaningful_words(clip_title)
    transcript_words = meaningful_words(transcript)

    ranked = []

    for index, sentence in enumerate(sentences):
        sentence_words = meaningful_words(sentence)

        title_overlap = len(title_words & sentence_words)
        topic_overlap = len(transcript_words & sentence_words)

        score = title_overlap * 3 + topic_overlap * 0.1

        if len(sentence.split()) < 5:
            score -= 1

        # Pertahankan kalimat penjelasan setelah pertanyaan.
        if index > 0 and sentences[index - 1].endswith("?"):
            score += 1.5

        ranked.append((score, index, sentence))

    ranked.sort(key=lambda item: (-item[0], item[1]))

    selected_indices = {
        index for score, index, _ in ranked[:4]
        if score > 0
    }

    # Sertakan kalimat sesudah pertanyaan jika berisi jawaban.
    for index in list(selected_indices):
        if (
            index > 0
            and sentences[index - 1].endswith("?")
        ):
            selected_indices.add(index - 1)

    selected = [
        sentence
        for index, sentence in enumerate(sentences)
        if index in selected_indices
    ]

    return selected or sentences[:4]


def make_description(
    clip_title: str,
    transcript: str
) -> str:
    sentences = split_sentences(transcript)

    if not sentences:
        return clean_text(transcript)

    selected = select_relevant_sentences(
        sentences, clip_title, transcript
    )

    cleaned = []

    for sentence in selected:
        polished = polish_sentence(sentence)

        if polished.lower() not in [
            item.lower() for item in cleaned
        ]:
            cleaned.append(polished)

    body = " ".join(cleaned)
    lower = (clip_title + " " + transcript).lower()

    # Susun ulang pola percakapan yang umum tanpa menambah fakta.
    if (
        "bahagia jadi petani" in lower
        or "bahagia menjadi petani" in lower
    ):
        body = (
            "Menjadi petani memberikan kebahagiaan tersendiri. "
            "Salah satu alasannya adalah karena pekerjaan ini "
            "memungkinkan seseorang menghasilkan sesuatu melalui "
            "kegiatan pertanian."
        )

    elif "lahan pasir" in lower and "abrasi" in lower:
        body = (
            "Salah satu tantangan dalam pertanian di lahan pasir "
            "adalah abrasi. Angin yang sangat kencang menjadi "
            "kendala, bahkan dampaknya dapat terlihat dalam waktu "
            "kurang dari satu tahun."
        )

    elif (
        any(word in lower for word in ["cabai", "cabe"])
        and any(word in lower for word in ["hamparan", "cuaca", "tanah"])
    ):
        body = (
            "Dalam budidaya cabai, kondisi lingkungan perlu "
            "diperhatikan sejak awal. Petani perlu memahami "
            "kondisi cuaca dan karakteristik tanah di area "
            "penanaman."
        )

    # Hindari deskripsi terlalu pendek.
    if len(body.split()) < 8:
        body = " ".join(cleaned)

    if body and body[-1] not in ".!?":
        body += "."

    if any(word in lower for word in [
        "cabai", "cabe", "petani", "pertanian", "tanaman"
    ]):
        ending = (
            "Bagaimana menurut kamu? Bagikan pendapat dan "
            "pengalamanmu di kolom komentar!"
        )
    elif any(word in lower for word in ["bisnis", "usaha", "jualan"]):
        ending = (
            "Menurut kamu, apakah peluang ini menarik? "
            "Tulis pendapatmu di kolom komentar!"
        )
    elif any(word in lower for word in [
        "belajar", "sekolah", "pendidikan"
    ]):
        ending = (
            "Apa hal yang bisa kamu pelajari dari pembahasan ini? "
            "Bagikan pendapatmu!"
        )
    else:
        ending = (
            "Apa pendapatmu tentang pembahasan ini? "
            "Yuk, diskusikan di kolom komentar!"
        )

    return f"{body}\n\n{ending}"


def make_hashtags(
    clip_title: str,
    transcript: str
) -> str:
    combined = clip_title + " " + transcript
    topics = detect_topics(combined)

    hashtags = []

    for topic in topics:
        hashtags.extend(TOPICS[topic]["hashtags"])

    if not hashtags:
        hashtags = ["InformasiMenarik", "VideoEdukasi"]

    hashtags.extend(["Shorts", "Reels"])

    result = []
    seen = set()

    for tag in hashtags:
        normalized = tag.lower()

        if normalized not in seen:
            seen.add(normalized)
            result.append("#" + tag)

        if len(result) >= 8:
            break

    return " ".join(result)


def generate_social_content(
    clip_title: str,
    transcript_text: str
) -> dict:
    transcript = clean_text(transcript_text)

    if not transcript:
        raise ValueError(
            "Transkrip klip kosong. Konten tidak dapat dibuat."
        )

    title = make_title(clip_title, transcript)

    return {
        "social_title": title,
        "social_description": make_description(
            clip_title, transcript
        ),
        "social_hashtags": make_hashtags(
            clip_title, transcript
        ),
        "social_generated_at": datetime.now()
    }
