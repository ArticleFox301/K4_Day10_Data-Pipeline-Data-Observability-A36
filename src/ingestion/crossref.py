from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from core.config import Settings
from core.utils import normalize_whitespace, read_json, write_json


CROSSREF_API_URL = "https://api.crossref.org/works"


@dataclass(frozen=True)
class PaperRecord:
    paper_id: str
    title: str
    summary: str
    authors: list[str]
    categories: list[str]
    primary_category: str
    published: str
    updated: str
    abs_url: str
    pdf_url: str
    comment: str


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _clean_text(value: Any) -> str:
    """Convert Crossref's plain text/JATS fragments into normalized text."""
    if value is None:
        return ""
    parser = _HTMLTextExtractor()
    try:
        parser.feed(unescape(str(value)))
        value = " ".join(parser.parts)
    except (ValueError, TypeError):
        value = str(value)
    return normalize_whitespace(unescape(value))


def _first_text(value: Any) -> str:
    if isinstance(value, list):
        return _clean_text(value[0]) if value else ""
    return _clean_text(value)


def _crossref_date(item: dict[str, Any], *field_names: str) -> str:
    for field_name in field_names:
        value = item.get(field_name)
        if not isinstance(value, dict):
            continue
        if value.get("date-time"):
            return str(value["date-time"])
        date_parts = value.get("date-parts")
        if not date_parts or not isinstance(date_parts[0], list):
            continue
        parts = date_parts[0]
        try:
            year = int(parts[0])
            month = int(parts[1]) if len(parts) > 1 else 1
            day = int(parts[2]) if len(parts) > 2 else 1
            return date(year, month, day).isoformat()
        except (TypeError, ValueError, IndexError):
            continue
    return ""


def _authors(item: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for author in item.get("author") or []:
        if not isinstance(author, dict):
            continue
        name = _clean_text(" ".join(filter(None, [author.get("given"), author.get("family")])))
        if not name:
            name = _clean_text(author.get("name"))
        if name and name not in result:
            result.append(name)
    return result


def _pdf_url(item: dict[str, Any]) -> str:
    for link in item.get("link") or []:
        if not isinstance(link, dict):
            continue
        content_type = str(link.get("content-type", "")).lower()
        url = str(link.get("URL", "")).strip()
        if url and ("pdf" in content_type or url.lower().endswith(".pdf")):
            return url
    return ""


def parse_crossref_payload(payload: dict) -> list[PaperRecord]:
    """Parse a Crossref ``/works`` response into the project's stable schema."""
    message = payload.get("message") if isinstance(payload, dict) else None
    items = message.get("items") if isinstance(message, dict) else None
    if not isinstance(items, list):
        raise ValueError("Invalid Crossref payload: message.items must be a list.")

    records: list[PaperRecord] = []
    seen_ids: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        paper_id = _clean_text(item.get("DOI")).lower()
        title = _first_text(item.get("title"))
        if not paper_id or not title or paper_id in seen_ids:
            continue

        categories = []
        for subject in item.get("subject") or []:
            cleaned = _clean_text(subject)
            if cleaned and cleaned not in categories:
                categories.append(cleaned)

        abs_url = str(item.get("URL") or "").strip() or f"https://doi.org/{paper_id}"
        published = _crossref_date(
            item, "published", "published-online", "published-print", "issued", "created"
        )
        updated = _crossref_date(item, "indexed", "deposited", "created") or published
        comment = _first_text(item.get("subtitle"))
        if not comment:
            comment = _first_text(item.get("container-title"))

        records.append(
            PaperRecord(
                paper_id=paper_id,
                title=title,
                summary=_clean_text(item.get("abstract")),
                authors=_authors(item),
                categories=categories,
                primary_category=categories[0] if categories else "",
                published=published,
                updated=updated,
                abs_url=abs_url,
                pdf_url=_pdf_url(item),
                comment=comment,
            )
        )
        seen_ids.add(paper_id)
    return records


def fetch_source_records(settings: Settings) -> list[PaperRecord]:
    """Fetch Crossref works, persist both raw payload and parsed records."""
    params = {
        "query": settings.source_query,
        "filter": settings.source_filter,
        "rows": settings.max_results,
        "select": (
            "DOI,title,abstract,author,subject,published,published-online,"
            "published-print,issued,created,indexed,deposited,URL,link,subtitle,container-title"
        ),
    }
    retry = Retry(
        total=4,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    try:
        response = session.get(
            CROSSREF_API_URL,
            params=params,
            headers={"User-Agent": "day10-data-observability-lab/0.1 (educational project)"},
            timeout=(10, 60),
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise RuntimeError(f"Unable to fetch records from Crossref: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError("Crossref returned an invalid JSON response.") from exc
    finally:
        session.close()

    # Persist the source-of-truth payload before any transformation so a parse
    # failure can still be investigated and replayed from the exact response.
    write_json(settings.paths.raw_api_response, payload)
    records = parse_crossref_payload(payload)
    write_json(settings.paths.raw_records_json, [asdict(record) for record in records])
    return records


def load_raw_records(path: Path) -> list[PaperRecord]:
    """Load and validate a parsed-record JSON snapshot."""
    payload = read_json(path)
    if not isinstance(payload, list):
        raise ValueError(f"Invalid raw records file {path}: expected a JSON list.")

    records: list[PaperRecord] = []
    field_names = set(PaperRecord.__dataclass_fields__)
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ValueError(f"Invalid raw record at index {index}: expected an object.")
        missing = field_names.difference(item)
        if missing:
            raise ValueError(f"Invalid raw record at index {index}: missing {sorted(missing)}.")
        values = {name: item[name] for name in field_names}
        if not isinstance(values["authors"], list) or not isinstance(values["categories"], list):
            raise ValueError(f"Invalid raw record at index {index}: authors/categories must be lists.")
        records.append(PaperRecord(**values))
    return records
