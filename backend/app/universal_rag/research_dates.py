"""Conservative publication metadata extraction."""

import json
import re

from datetime import date, datetime, timezone
from html.parser import HTMLParser

PUBLISHED_KEYS = {
    "article:published_time",
    "datepublished",
    "date_published",
    "publication_date",
    "citation_publication_date",
    "dc.date.issued",
}

MODIFIED_KEYS = {
    "article:modified_time",
    "datemodified",
    "date_modified",
    "last-modified",
}

MAX_METADATA_BYTES = 200000


def parse_date(value):
    if not isinstance(value, str):
        return None

    value = value.strip()

    if not re.match(
        r"^\d{4}-\d{2}-\d{2}(?:$|T|\s)",
        value,
    ):
        return None

    try:
        parsed = date.fromisoformat(value[:10])

        if parsed > datetime.now(timezone.utc).date():
            return None

        return parsed.isoformat()

    except ValueError:
        return None


class MetadataParser(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)

        self.published = []
        self.modified = []
        self.in_json = False
        self.json_parts = []
        self.json_size = 0

    def add_date(self, key, value):
        parsed = parse_date(value)

        if not parsed:
            return

        key = key.casefold()

        if key in PUBLISHED_KEYS:
            self.published.append(parsed)

        elif key in MODIFIED_KEYS:
            self.modified.append(parsed)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "meta":
            key = (
                attrs.get("property")
                or attrs.get("name")
                or attrs.get("itemprop")
                or ""
            )

            self.add_date(
                key,
                attrs.get("content"),
            )

        elif tag == "time":
            self.add_date(
                attrs.get("itemprop") or "",
                attrs.get("datetime"),
            )

        elif tag == "script":
            self.in_json = (
                attrs.get("type", "").lower()
                == "application/ld+json"
            )

            self.json_parts = []
            self.json_size = 0

    def handle_data(self, data):
        if self.in_json:
            self.json_size += len(data)

            if self.json_size <= MAX_METADATA_BYTES:
                self.json_parts.append(data)

    def handle_endtag(self, tag):
        if tag != "script" or not self.in_json:
            return

        self.in_json = False

        if self.json_size > MAX_METADATA_BYTES:
            return

        try:
            value = json.loads(
                "".join(self.json_parts)
            )

            self.read_structured(value)

        except (ValueError, TypeError, RecursionError):
            pass

    def read_structured(self, value, depth=0):
        if depth > 12:
            return

        if isinstance(value, list):
            for item in value:
                self.read_structured(item, depth + 1)

        elif isinstance(value, dict):
            types = value.get("@type", [])

            if isinstance(types, str):
                types = [types]

            article_types = {
                "Article",
                "NewsArticle",
                "BlogPosting",
                "ScholarlyArticle",
                "TechArticle",
                "Report",
            }

            if isinstance(types, list) and any(
                isinstance(item, str)
                and item in article_types
                for item in types
            ):
                for key in (
                    "datePublished",
                    "dateModified",
                ):
                    self.add_date(
                        key,
                        value.get(key),
                    )

            if "@graph" in value:
                self.read_structured(
                    value["@graph"],
                    depth + 1,
                )


def extract_publication_metadata(html):
    parser = MetadataParser()
    parser.feed(html)
    parser.close()

    published = sorted(set(parser.published))
    modified = sorted(set(parser.modified))

    publication_date = (
        published[0]
        if len(published) == 1
        else None
    )

    modified_date = (
        modified[0]
        if len(modified) == 1
        else None
    )

    inconsistent = bool(
        publication_date
        and modified_date
        and modified_date < publication_date
    )

    return {
        "publication_date": publication_date,
        "modified_date": (
            None if inconsistent else modified_date
        ),
        "publication_date_candidates": published,
        "modified_date_candidates": modified,
        "publication_date_conflict": len(published) > 1,
        "modified_date_conflict": len(modified) > 1,
        "chronology_conflict": inconsistent,
        "metadata_origin": "publisher_declared",
        "publication_date_verified": False,
    }


def freshness_requested(question):
    return bool(re.search(
        r"\b(latest|current|recent|today|"
        r"newest|up.to.date|this year|"
        r"this month|as of now)\b",
        question,
        re.I,
    ))


def freshness_signal(question, publication_date):
    if not freshness_requested(question):
        return 0.0

    parsed = parse_date(publication_date)

    if not parsed:
        return 0.0

    age = (
        datetime.now(timezone.utc).date()
        - date.fromisoformat(parsed)
    ).days

    # Bounded ranking heuristic, not a truth score.
    return round(
        0.08 / (1 + age / 365),
        5,
    )
