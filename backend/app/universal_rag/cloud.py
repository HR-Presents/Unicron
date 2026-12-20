import json
import os
import re
import time
import urllib.request
import urllib.error

from pathlib import Path

BASE = "https://generativelanguage.googleapis.com/v1beta"

KEY_PATH = Path.home() / ".config/unicron/gemini.key"

DEFAULT_MODEL = "gemini-flash-lite-latest"


def configured_model():
    model = os.environ.get(
        "UNICRON_GEMINI_MODEL", DEFAULT_MODEL
    ).strip()

    if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
        raise ValueError("Invalid Gemini model identifier")

    return model


def cloud_status():
    return {
        "provider": "google_gemini",
        "configured": (
            KEY_PATH.is_file()
            and KEY_PATH.stat().st_size > 0
        ),
        "model": configured_model(),
        "private_documents_sent": False,
        "connection_verified": False,
    }


def generate_cloud(question, search=False):
    started = time.perf_counter()

    result = {
        "provider": "google_gemini",
        "method": (
            "google_grounded_research"
            if search else "cloud_intelligence"
        ),
        "grounding": (
            "web" if search else "model_knowledge"
        ),
        "verified": False,
        "sources": [],
        "private_documents_sent": False,
    }

    def failure(status, message, **extra):
        return {
            **result,
            "status": status,
            "answer": message,
            **extra,
            "elapsed_seconds": round(
                time.perf_counter() - started, 3
            ),
        }

    try:
        key = KEY_PATH.read_text().strip()

        if not key:
            raise ValueError("Empty API key")

        model = configured_model()

    except (OSError, ValueError):
        return failure(
            "provider_not_configured",
            "Gemini is not configured correctly.",
        )

    result["model"] = model

    system = (
        "You are UNICRON, a hybrid intelligence assistant. "
        "Provide accurate, clear and useful responses. "
        "Distinguish facts from assumptions. "
        "Never invent sources, actions or research results. "
        "State uncertainty when appropriate. "
        "Do not claim access to private files or local systems."
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": system}]
        },
        "contents": [{
            "role": "user",
            "parts": [{"text": question}],
        }],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 2048,
        },
    }

    if search:
        payload["tools"] = [{"google_search": {}}]

    request = urllib.request.Request(
        f"{BASE}/models/{model}:generateContent",
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": key,
        },
    )

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    try:
        opener = urllib.request.build_opener(NoRedirect())
        with opener.open(request, timeout=90) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
            if len(raw) > 4 * 1024 * 1024:
                raise ValueError("Provider response too large")
            data = json.loads(raw)

    except urllib.error.HTTPError as error:
        statuses = {
            400: "invalid_request",
            401: "authentication_failed",
            403: "permission_denied",
            404: "model_unavailable",
            429: "quota_exhausted",
        }

        return failure(
            statuses.get(error.code, "provider_error"),
            "Gemini could not complete this request.",
            http_status=error.code,
        )

    except (OSError, ValueError):
        return failure(
            "provider_unavailable",
            "Gemini is currently unreachable.",
        )

    candidates = data.get("candidates") or []

    if not candidates:
        return failure(
            "generation_failed",
            "Gemini returned no response.",
        )

    candidate = candidates[0]

    text = "\n".join(
        part.get("text", "")
        for part in candidate.get(
            "content", {}
        ).get("parts", [])
        if not part.get("thought")
    ).strip()

    if (
        not text
        or candidate.get("finishReason") != "STOP"
    ):
        return failure(
            "incomplete_generation",
            "Gemini returned an incomplete response.",
        )

    grounding = candidate.get("groundingMetadata", {})

    sources = []

    for index, chunk in enumerate(
        grounding.get("groundingChunks", [])
    ):
        web = chunk.get("web", {})
        url = web.get("uri", "")

        if url.startswith("https://"):
            sources.append({
                "id": f"W{index + 1}",
                "title": web.get("title", url),
                "url": url,
                "type": "web",
            })

    supports = grounding.get("groundingSupports", [])

    if search and not (sources and supports):
        return failure(
            "grounding_unavailable",
            "Google did not return sufficient grounding metadata.",
        )

    usage = data.get("usageMetadata", {})

    return {
        **result,
        "answer": text,
        "status": (
            "web_grounded" if search else "generated"
        ),
        "model_version": data.get("modelVersion", model),
        "sources": sources,
        "grounding_supports": supports,
        "search_queries": grounding.get(
            "webSearchQueries", []
        ),
        "usage": {
            "input_tokens": usage.get(
                "promptTokenCount", 0
            ),
            "output_tokens": usage.get(
                "candidatesTokenCount", 0
            ),
            "total_tokens": usage.get(
                "totalTokenCount", 0
            ),
        },
        "elapsed_seconds": round(
            time.perf_counter() - started, 3
        ),
    }
