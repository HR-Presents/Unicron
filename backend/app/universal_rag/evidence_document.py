import json
import logging
import re
from .structured_evidence import (
    select_evidence,
    selection_messages,
    SELECTION_OUTPUT_TOKENS,
    MAX_SELECTION_PASSAGES,
)
from .context_budget import (
    create_budget,
    ContextBudgetError,
)
logger = logging.getLogger(__name__)
MAX_BATCHES = 80

def prepare_passages(sources):
    passages = []
    for source in sources:
        text = source['text'].strip()
        blocks = re.split('\\n\\s*\\n', text)
        for block in blocks:
            block = block.strip()
            if not block:
                continue
            while block:
                end = min(600, len(block))
                while len(block[:end].encode('utf-8')) > 1000:
                    end -= 1
                if end < len(block):
                    boundary = block.rfind(' ', 0, end)
                    if boundary > end // 2:
                        end = boundary
                part = block[:end].strip()
                block = block[end:].lstrip()
                if not part:
                    continue
                passages.append({'id': f'E{len(passages) + 1}', 'document': source['document'], 'sha256': source['sha256'], 'location': source['location'], 'citation': source['citation'], 'text': part})
    return passages

def selection_question(question):
    return (
        question
        + "\nCover the important information in this section. "
        "Preserve context, qualification status, numbers, "
        "limitations and document identity."
    )


def build_batches(passages, question="Summarize the document"):
    budget = create_budget(
        output_tokens=SELECTION_OUTPUT_TOKENS
    )

    instruction = selection_question(question)
    batches = []
    current = []

    def fits(items):
        return budget.inspect(
            selection_messages(instruction, items)
        )["fits"]

    for passage in passages:
        boundary = current and (
            passage["sha256"] != current[-1]["sha256"]
            or len(current) >= MAX_SELECTION_PASSAGES
        )

        if boundary:
            batches.append(current)
            current = []

        candidate = current + [passage]

        if not fits(candidate):
            if current:
                batches.append(current)

            current = [passage]

            if not fits(current):
                raise ContextBudgetError(
                    "Individual passage exceeds context capacity"
                )
        else:
            current = candidate

    if current:
        batches.append(current)

    if len(batches) > MAX_BATCHES:
        raise ValueError(
            "Document analysis exceeds processing limit"
        )

    return batches


def safe_text(text):
    text = re.sub('\\[S\\d+\\]', '[document reference]', text)
    text = ' '.join(text.split())
    for char in '\\`*_{}[]<>':
        text = text.replace(char, '\\' + char)
    return text

def build_response(selected, original, coverage):
    documents = {}
    source_map = {}
    for passage in selected:
        digest = passage['sha256']
        documents.setdefault(digest, {'name': passage['document'], 'passages': []})
        documents[digest]['passages'].append(passage)
    lines = ['## Document overview', '', 'Key passages selected from the original documents:']
    for document in documents.values():
        lines.extend(['', '### ' + safe_text(document['name']), ''])
        for passage in document['passages']:
            identifier = passage['citation']
            lines.append('- ' + safe_text(passage['text']) + f' [{identifier}]')
            source_map[identifier] = original[identifier]
    lines.extend(['', "This overview preserves selected original wording. It is not an independent verification of the document's claims."])
    if coverage.get('empty_locations'):
        lines.extend(['', '**Extraction limitation:** Some sections contained no extractable text.'])
    return {'answer': '\n'.join(lines), 'sources': list(source_map.values()), 'status': 'citations_resolved', 'method': 'whole_document', 'generation_mode': 'extractive_evidence', 'coverage': coverage, 'evidence': {'original_wording_preserved': True, 'semantic_verification': False, 'passages_selected': len(selected)}}

def analyze_evidence(question, sources, characters, empty_locations):
    passages = prepare_passages(sources)
    if not passages:
        raise ValueError('No extractable evidence')
    batches = build_batches(passages, question)
    selected_ids = set()
    fallback_batches = 0
    for batch in batches:
        try:
            selected = select_evidence(
                selection_question(question), batch
            )
            selected_ids.update((item['id'] for item in selected))
        except (ValueError, RuntimeError, OSError, KeyError, TypeError) as error:
            logger.warning('Evidence selection fallback: %s', type(error).__name__)
            selected_ids.update((item['id'] for item in batch))
            fallback_batches += 1
    expanded = set(selected_ids)
    for index, passage in enumerate(passages):
        if passage['id'] not in selected_ids:
            continue
        for neighbor in (index - 1, index + 1):
            if 0 <= neighbor < len(passages):
                candidate = passages[neighbor]
                if candidate['citation'] == passage['citation']:
                    expanded.add(candidate['id'])
    selected = [passage for passage in passages if passage['id'] in expanded]
    coverage = {'documents_processed': len({source['sha256'] for source in sources}), 'sections_processed': len(sources), 'characters_processed': characters, 'passages_processed': len(passages), 'passages_selected': len(selected), 'batches_processed': len(batches), 'fallback_batches': fallback_batches, 'empty_locations': empty_locations, 'hierarchical': len(batches) > 1}
    from .synthesis import synthesize
    original = {source['citation']: source for source in sources}
    fallback = build_response(selected, original, coverage)
    return synthesize(question, selected, original, fallback)
