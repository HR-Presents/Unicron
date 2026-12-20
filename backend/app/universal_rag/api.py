import os
import hmac
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock

from fastapi import (
    FastAPI, UploadFile, File,
    HTTPException, Depends, Header
)
from pydantic import BaseModel, Field, ConfigDict
from qdrant_client import models

from .engine import (
    UniversalRAG, COLLECTION, DATA, SUPPORTED
)
from .intelligence import answer
from .external_intelligence import (
    EXTERNAL_MODES,
    execute_external,
    external_status,
)
from .request_router import (
    classify_request, route_request,
    general_history_pairs, knowledge_history_pairs,
)
from typing import Literal, Annotated
from fastapi.responses import JSONResponse


def authorize(authorization: str = Header(default="")):
    key = os.getenv("UNICRON_RAG_API_KEY", "")

    if not key:
        raise HTTPException(503, "API key not configured")

    if not hmac.compare_digest(
        authorization.encode("utf-8"), f"Bearer {key}".encode("utf-8")
    ):
        raise HTTPException(401, "Unauthorized")


app = FastAPI(
    title="UNICRON Universal Intelligence",
    version="0.1.0",
    dependencies=[Depends(authorize)],
)

@app.middleware("http")
async def authenticate_before_parsing(request, call_next):
    try:
        authorize(request.headers.get("authorization", ""))
    except HTTPException as exc:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return await call_next(request)


lock = RLock()
engine = None


def get_engine():
    global engine

    with lock:
        if engine is None:
            engine = UniversalRAG()

        return engine


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=3, max_length=2000)
    mode: Literal[
        "auto",
        "general",
        "local",
        "knowledge",
        "cloud",
        "research",
        "deep_research",
    ] = "auto"

    research_provider: Literal[
        "local", "gemini"
    ] = "local"

    external_consent: bool = False
    conversation_id: str | None = Field(
        default=None, max_length=36
    )
    document_ids: list[Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]] | None = Field(
        default=None, max_length=100
    )


def validate_external_request(request):
    if request.mode not in EXTERNAL_MODES:
        return

    if not request.external_consent:
        raise HTTPException(
            403,
            "Explicit external processing consent required",
        )

    if request.document_ids is not None:
        raise HTTPException(
            422,
            "Private document selection is not allowed "
            "in external intelligence modes",
        )

    if request.conversation_id:
        if not get_conversation(request.conversation_id):
            raise HTTPException(
                404, "Conversation not found"
            )


def run_external_request(request):
    result = execute_external(
        request.question,
        request.mode,
        provider=request.research_provider,
        consent=request.external_consent,
    )

    if request.conversation_id:
        save_exchange(
            request.conversation_id,
            request.question,
            result,
        )

    return result


@app.get("/api/rag/intelligence/status")
def intelligence_status():
    return external_status()


@app.get("/api/rag/status")
def status():
    with lock:
        return get_engine().status()


@app.post("/api/rag/upload")
def upload(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name

    if not filename:
        raise HTTPException(400, "Filename required")

    if Path(filename).suffix.lower() not in SUPPORTED:
        raise HTTPException(400, "Unsupported file format")

    with TemporaryDirectory() as directory:
        target = Path(directory) / filename
        total = 0

        with target.open("wb") as output:
            while block := file.file.read(1024 * 1024):
                total += len(block)

                if total > 50 * 1024 * 1024:
                    raise HTTPException(413, "File too large")

                output.write(block)

        try:
            with lock:
                return get_engine().ingest(target)
        except ValueError as exc:
            raise HTTPException(422, str(exc))


@app.get("/api/rag/documents")
def documents():
    with lock:
        rag = get_engine()
        records = {}
        offset = None

        while True:
            points, offset = rag.client.scroll(
                collection_name=COLLECTION,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            for point in points:
                payload = point.payload
                digest = payload["sha256"]

                if digest not in records:
                    records[digest] = {
                        "sha256": digest,
                        "document": payload["document"],
                        "chunks": 0,
                    }

                records[digest]["chunks"] += 1

            if offset is None:
                break

        return {
            "documents": list(records.values()),
            "total": len(records),
        }


@app.delete("/api/rag/documents/{digest}")
def delete_document(digest: str):
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise HTTPException(400, "Invalid document ID")

    with lock:
        rag = get_engine()

        rag.client.delete(
            collection_name=COLLECTION,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="sha256",
                            match=models.MatchValue(
                                value=digest
                            ),
                        )
                    ]
                )
            ),
            wait=True,
        )

        for path in (DATA / "originals").glob(
            f"{digest}.*"
        ):
            if path.is_file():
                path.unlink()

        return {"status": "deleted", "sha256": digest}


@app.post("/api/rag/search")
def search(request: Question):
    with lock:
        return {
            "results": get_engine().search(
                request.question,
                document_ids=request.document_ids,
            )
        }


@app.post("/api/rag/ask")
def ask(request: Question):
    if request.mode in EXTERNAL_MODES:
        validate_external_request(request)

        try:
            return run_external_request(request)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                503, "External intelligence failed"
            ) from exc

    with lock:
        try:
            if request.conversation_id:
                if not get_conversation(request.conversation_id):
                    raise HTTPException(404, "Conversation not found")

            resolved_question = request.question

            intent = classify_request(request.question, request.mode, request.document_ids)

            if intent != "knowledge":
                history = (
                    get_messages(request.conversation_id)
                    if request.conversation_id else []
                )

                general_history = general_history_pairs(history)

                result = route_request(
                    get_engine(),
                    request.question,
                    general_history,
                    mode=request.mode,
                    document_ids=request.document_ids,
                )

                result["resolved_question"] = request.question
                result["document_ids"] = request.document_ids
                result["intent"] = intent

                if request.conversation_id:
                    save_exchange(
                        request.conversation_id,
                        request.question,
                        result,
                    )

                return result

            if request.conversation_id:
                history = get_messages(request.conversation_id)

                compatible_history = knowledge_history_pairs(history, request.document_ids)

                resolved_question = resolve_question(
                    request.question,
                    compatible_history,
                )

            result = answer(
                get_engine(),
                resolved_question,
                document_ids=request.document_ids,
            )

            result["resolved_question"] = resolved_question
            result["document_ids"] = request.document_ids

            if request.conversation_id:
                save_exchange(
                    request.conversation_id,
                    request.question,
                    result,
                )

            return result
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                503, "Intelligence generation failed"
            ) from exc


from .voice_api import router as voice_router

app.include_router(voice_router)

from .analytics_api import router as analytics_router

app.include_router(analytics_router)


from .memory import get_conversation, save_exchange
from .memory_api import router as memory_router

app.include_router(memory_router)

from .context import resolve_question
from .memory import get_messages


from fastapi.responses import StreamingResponse
from .streaming import stream_answer
import json as stream_json


@app.post("/api/rag/ask/stream")
def ask_stream(request: Question):
    validate_external_request(request)

    if request.conversation_id:
        if not get_conversation(request.conversation_id):
            raise HTTPException(404, "Conversation not found")

    def encode(event):
        return stream_json.dumps(
            event,
            ensure_ascii=False,
        ) + "\n"

    def produce_events(cancelled):
        try:
            yield encode({
                "type": "status",
                "stage": "retrieving",
            })

            if request.mode in EXTERNAL_MODES:
                yield encode({
                    "type": "status",
                    "stage": (
                        "generating"
                        if request.mode == "cloud"
                        else "researching"
                    ),
                })

                result = run_external_request(request)

                yield encode({
                    "type": "final",
                    "result": result,
                })

                return

            with lock:
                if cancelled.is_set():
                    return
                resolved = request.question

                intent = classify_request(request.question, request.mode, request.document_ids)

                if intent != "knowledge":
                    history = (
                        get_messages(request.conversation_id)
                        if request.conversation_id else []
                    )

                    general_history = general_history_pairs(history)

                    yield encode({
                        "type": "status",
                        "stage": "generating",
                    })

                    result = route_request(
                        get_engine(),
                        request.question,
                        general_history,
                        mode=request.mode,
                        document_ids=request.document_ids,
                    )

                    result["resolved_question"] = request.question
                    result["document_ids"] = request.document_ids
                    result["intent"] = intent

                    if request.conversation_id:
                        save_exchange(
                            request.conversation_id,
                            request.question,
                            result,
                        )

                    yield encode({
                        "type": "final",
                        "result": result,
                    })

                    return

                if request.conversation_id:
                    history = get_messages(
                        request.conversation_id
                    )

                    compatible = knowledge_history_pairs(history, request.document_ids)

                    resolved = resolve_question(
                        request.question,
                        compatible,
                    )

                yield encode({
                    "type": "status",
                    "stage": "generating",
                })

                for event in stream_answer(
                    get_engine(),
                    resolved,
                    request.document_ids,
                ):
                    if cancelled.is_set():
                        return
                    if event["type"] == "final":
                        result = event["result"]

                        result["resolved_question"] = resolved
                        result["document_ids"] = (
                            request.document_ids
                        )

                        if request.conversation_id:
                            save_exchange(
                                request.conversation_id,
                                request.question,
                                result,
                            )

                    yield encode(event)

        except Exception:
            yield encode({
                "type": "error",
                "message": "Intelligence streaming failed.",
            })


    def generate():
        from queue import Queue, Full, Empty
        from threading import Thread, Event

        events = Queue(maxsize=32)
        cancelled = Event()
        finished = Event()

        def publish(event):
            while not cancelled.is_set():
                try:
                    events.put(event, timeout=0.1)
                    return True
                except Full:
                    continue
            return False

        def worker():
            producer = produce_events(cancelled)

            try:
                for event in producer:
                    if not publish(event):
                        break
            finally:
                try:
                    producer.close()
                finally:
                    finished.set()

        thread = Thread(
            target=worker,
            name="unicron-stream-producer",
            daemon=True,
        )

        thread.start()

        try:
            while True:
                try:
                    yield events.get(timeout=0.2)
                except Empty:
                    if finished.is_set():
                        break
        finally:
            cancelled.set()

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )
