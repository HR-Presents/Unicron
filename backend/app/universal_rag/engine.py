from pathlib import Path
import csv
import hashlib
import json
import os
import re
import uuid

import pymupdf
from docx import Document
from openpyxl import load_workbook
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "universal_rag"
COLLECTION = "unicron_knowledge"
MODEL = "BAAI/bge-m3"

DATA.mkdir(parents=True, exist_ok=True)

SUPPORTED = {
    ".pdf", ".docx", ".xlsx", ".csv",
    ".json", ".txt", ".md", ".log",
}


def tokenize(text):
    return re.findall(r"\w+", text.lower())


def extract(path):
    suffix = path.suffix.lower()

    if suffix not in SUPPORTED:
        raise ValueError(f"Unsupported format: {suffix}")

    if suffix == ".pdf":
        with pymupdf.open(path) as doc:
            for i, page in enumerate(doc, 1):
                yield f"Page {i}", page.get_text()

    elif suffix == ".docx":
        doc = Document(path)

        for i, paragraph in enumerate(doc.paragraphs, 1):
            if paragraph.text.strip():
                yield f"Paragraph {i}", paragraph.text

        for i, table in enumerate(doc.tables, 1):
            rows = [
                " | ".join(cell.text for cell in row.cells)
                for row in table.rows
            ]
            yield f"Table {i}", "\n".join(rows)

    elif suffix == ".xlsx":
        workbook = load_workbook(
            path, read_only=True, data_only=True
        )

        try:
            for sheet in workbook:
                for i, row in enumerate(
                    sheet.iter_rows(values_only=True), 1
                ):
                    text = " | ".join(
                        str(v) if v is not None else ""
                        for v in row
                    )
                    if text.strip(" |"):
                        yield f"{sheet.title}, row {i}", text
        finally:
            workbook.close()

    elif suffix == ".csv":
        with path.open(
            encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file)

            for i, row in enumerate(reader, 2):
                yield f"Row {i}", json.dumps(
                    row, ensure_ascii=False
                )

    elif suffix == ".json":
        obj = json.loads(
            path.read_text(encoding="utf-8")
        )
        yield "JSON document", json.dumps(
            obj, ensure_ascii=False, indent=2
        )

    else:
        yield "Document", path.read_text(
            encoding="utf-8", errors="replace"
        )


def chunk(text, size=1400, overlap=200):
    text = text.strip()

    for start in range(0, len(text), size-overlap):
        part = text[start:start+size].strip()

        if part:
            yield part

        if start + size >= len(text):
            break


class UniversalRAG:

    def __init__(self):
        print("Loading embedding engine...")

        self.encoder = SentenceTransformer(
            MODEL,
            device="cpu",
        )

        self.client = QdrantClient(
            path=str(DATA / "vectors")
        )

        if not self.client.collection_exists(COLLECTION):
            self.client.create_collection(
                collection_name=COLLECTION,
                vectors_config=models.VectorParams(
                    size=self.encoder.get_sentence_embedding_dimension(),
                    distance=models.Distance.COSINE,
                ),
            )

    def close(self):
        self.client.close()

    def ingest(self, filename):
        from .document_security import (
            validate_document,
            MAX_EXTRACTED_CHARACTERS,
            MAX_DOCUMENT_CHUNKS,
        )

        path = Path(filename).expanduser().resolve()

        if not path.is_file():
            raise FileNotFoundError(path)

        if path.stat().st_size > 50 * 1024 * 1024:
            raise ValueError("File exceeds 50 MB limit")

        validate_document(path)

        digest = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        existing = self.client.count(
            collection_name=COLLECTION,
            count_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="sha256",
                        match=models.MatchValue(value=digest),
                    )
                ]
            ),
            exact=True,
        ).count

        if existing:
            return {
                "status": "already_indexed",
                "document": path.name,
                "chunks": existing,
            }

        records = []
        extracted_characters = 0

        for location, text in extract(path):
            extracted_characters += len(text)

            if extracted_characters > MAX_EXTRACTED_CHARACTERS:
                raise ValueError(
                    "Extracted document exceeds resource limit"
                )

            for part in chunk(text):
                if len(records) >= MAX_DOCUMENT_CHUNKS:
                    raise ValueError(
                        "Document exceeds indexing chunk limit"
                    )
                records.append({
                    "document": path.name,
                    "sha256": digest,
                    "location": location,
                    "text": part,
                })

        if not records:
            raise ValueError(
                "No extractable text. OCR may be required."
            )

        originals = DATA / "originals"
        originals.mkdir(exist_ok=True)

        stored = originals / f"{digest}{path.suffix.lower()}"
        stored.write_bytes(path.read_bytes())

        points = []

        for start in range(0, len(records), 32):
            batch = records[start:start+32]

            vectors = self.encoder.encode(
                [r["text"] for r in batch],
                normalize_embeddings=True,
                show_progress_bar=False,
            )

            for offset, (record, vector) in enumerate(
                zip(batch, vectors)
            ):
                point_id = str(uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"{digest}:{start+offset}",
                ))

                points.append(models.PointStruct(
                    id=point_id,
                    vector=vector.tolist(),
                    payload=record,
                ))

        self.client.upsert(
            collection_name=COLLECTION,
            points=points,
            wait=True,
        )

        return {
            "status": "indexed",
            "document": path.name,
            "sha256": digest,
            "chunks": len(records),
        }

    def search(self, question, limit=5, document_ids=None):
        limit = max(1, min(limit, 64))
        candidate_limit = max(limit * 4, 20)

        # None means unrestricted retrieval.
        # An explicit empty selection must fail closed.
        if document_ids is not None and not document_ids:
            return []

        if not isinstance(question, str) or not question.strip():
            return []

        scope = (
            set(document_ids)
            if document_ids is not None
            else None
        )

        query_filter = None

        if scope is not None:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="sha256",
                        match=models.MatchAny(
                            any=sorted(scope)
                        ),
                    )
                ]
            )

        def permitted(point):
            return (
                scope is None
                or point.payload.get("sha256") in scope
            )

        vector = self.encoder.encode(
            question,
            normalize_embeddings=True,
        ).tolist()

        dense = self.client.query_points(
            collection_name=COLLECTION,
            query=vector,
            query_filter=query_filter,
            limit=candidate_limit,
            score_threshold=0.40,
            with_payload=True,
        ).points

        dense = [
            point for point in dense
            if permitted(point)
        ]

        records = []
        offset = None

        while True:
            page, offset = self.client.scroll(
                collection_name=COLLECTION,
                scroll_filter=query_filter,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            records.extend(
                point for point in page
                if permitted(point)
            )

            if offset is None:
                break

        query_tokens = tokenize(question)
        query_terms = set(query_tokens)

        lexical = []

        if records and query_terms:
            corpus = [
                tokenize(record.payload["text"])
                for record in records
            ]

            if any(corpus):
                bm25 = BM25Okapi(corpus)
                scores = bm25.get_scores(query_tokens)

                for point, tokens, score in zip(
                    records, corpus, scores
                ):
                    overlap = query_terms.intersection(tokens)

                    if not overlap:
                        continue

                    coverage = len(overlap) / len(query_terms)

                    lexical.append((
                        point,
                        float(score),
                        coverage,
                    ))

                lexical.sort(
                    key=lambda item: (
                        item[1] > 0,
                        item[1] if item[1] > 0 else 0,
                        item[2],
                    ),
                    reverse=True,
                )

        fused = {}
        payloads = {}
        similarities = {}
        lexical_scores = {}
        channels = {}

        for rank, point in enumerate(dense, 1):
            key = str(point.id)

            if key in fused:
                continue

            fused[key] = 1 / (60 + rank)
            payloads[key] = point.payload
            similarities[key] = float(point.score)
            channels[key] = ["dense"]

        for rank, (point, score, coverage) in enumerate(
            lexical[:candidate_limit], 1
        ):
            key = str(point.id)

            if "lexical" in channels.get(key, []):
                continue

            fused[key] = (
                fused.get(key, 0.0)
                + 1 / (60 + rank)
            )

            payloads[key] = point.payload
            similarities.setdefault(key, None)
            lexical_scores[key] = score
            channels.setdefault(key, []).append("lexical")

        ranked = sorted(
            fused,
            key=lambda key: (
                fused[key],
                similarities[key]
                if similarities[key] is not None
                else -1.0,
                lexical_scores.get(key, 0.0),
            ),
            reverse=True,
        )

        return [
            {
                **payloads[key],
                "id": key,
                "score": fused[key],
                "semantic_similarity": similarities[key],
                "lexical_score": lexical_scores.get(key),
                "retrieval_channels": channels[key],
            }
            for key in ranked[:limit]
        ]

    def status(self):
        return {
            "embedding_model": MODEL,
            "device": "cpu",
            "storage": str(DATA),
            "indexed_chunks": self.client.count(
                collection_name=COLLECTION,
                exact=True,
            ).count,
            "supported_formats": sorted(SUPPORTED),
        }
