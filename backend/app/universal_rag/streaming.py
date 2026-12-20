import json
import os
import re
import urllib.request

from .context_budget import ContextBudgetError
from .rag_context import (
    prepare_rag_context,
    context_failure,
    OUTPUT_TOKENS,
    RETRIEVAL_CANDIDATES,
)

from .intelligence import (
    SYSTEM, answer, normalize_response, currency_supported
)
from .dataset_router import route_dataset
from .document_intelligence import route_document
from .grounding import cited_claims_supported, extractive_fallback, budget_calculation


def stream_answer(engine, question, document_ids=None):
    # Buffer the constrained selection until its exact citations are validated.
    # Never expose unchecked model output as a provisional private answer.
    yield {"type": "status", "stage": "generating"}
    yield {"type": "final", "result": answer(engine, question, document_ids=document_ids)}
