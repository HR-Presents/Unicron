import re
import threading

import numpy as np

from sentence_transformers import SentenceTransformer


MODEL = "BAAI/bge-m3"

_encoder = None
_lock = threading.RLock()

STOP_WORDS = {
    "the", "and", "for", "with", "what",
    "which", "this", "that", "from", "are",
    "was", "were", "about", "please",
    "research", "find", "tell", "give",
    "using", "their", "explain",
}


def get_encoder():
    global _encoder

    with _lock:
        if _encoder is None:
            _encoder = SentenceTransformer(
                MODEL,
                device="cpu",
                local_files_only=True,
            )

        return _encoder


def tokenize(text):
    return {
        word for word in re.findall(
            r"\b[\w-]{3,}\b",
            text.casefold(),
        )
        if word not in STOP_WORDS
    }


def lexical_score(question, passage):
    query = tokenize(question)

    if not query:
        return 0.0

    return len(
        query & tokenize(passage)
    ) / len(query)


def rank_passages(question, passages):
    if not passages:
        return []

    texts = [
        item["text"]
        for item in passages
    ]

    encoder = get_encoder()

    with _lock:
        vectors = encoder.encode(
            [question] + texts,
            batch_size=8,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )

    similarities = vectors[1:] @ vectors[0]

    ranked = []

    for item, similarity in zip(
        passages, similarities
    ):
        semantic = float(
            np.clip(similarity, 0, 1)
        )

        lexical = lexical_score(
            question, item["text"]
        )

        score = (
            0.80 * semantic
            + 0.20 * lexical
        )

        ranked.append({
            **item,
            "score": round(score, 5),
            "semantic_score": round(semantic, 5),
            "lexical_score": round(lexical, 5),
        })

    return sorted(
        ranked,
        key=lambda item: item["score"],
        reverse=True,
    )
