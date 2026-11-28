"""Optional Gemini AI classification via the google-genai Interactions API."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from tidy_ai.rules import classify_by_rules

DEFAULT_MODEL = "gemini-4-hydrogen"
TEXT_PREVIEW_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".py", ".js", ".ts", ".html", ".log"}
MAX_PREVIEW_CHARS = 400
MAX_FILES_PER_BATCH = 40

ALLOWED_CATEGORIES = (
    "Career & Resumes",
    "Finance & Invoices",
    "Study & Notes",
    "Documents",
    "Data & Spreadsheets",
    "Presentations",
    "Images",
    "Screenshots",
    "Videos",
    "Audio",
    "Archives",
    "Code",
    "Installers",
    "Other",
)


def sanitize_category(name: str) -> str:
    """Sanitize a category string so it is safe as a single folder name."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip().strip(".")
    if not cleaned or cleaned in {".", ".."}:
        return "Other"
    return cleaned[:48]


def read_safe_preview(file_path: Path) -> str:
    """Read a short UTF-8 snippet for small text files without failing on binary data."""
    if file_path.suffix.lower() not in TEXT_PREVIEW_EXTENSIONS:
        return ""
    try:
        with file_path.open("r", encoding="utf-8", errors="ignore") as fh:
            snippet = fh.read(MAX_PREVIEW_CHARS)
        return " ".join(snippet.split())
    except OSError:
        return ""


def _build_prompt(items: list[dict[str, str]]) -> str:
    categories_str = ", ".join(ALLOWED_CATEGORIES)
    files_json = json.dumps(items, ensure_ascii=False, indent=2)
    return (
        "Classify each file into the single best folder name from this list:\n"
        f"[{categories_str}]\n\n"
        "Use the filename, extension, and optional content preview. "
        "Return a JSON object mapping each exact 'filename' to its 'category'.\n\n"
        f"Files:\n{files_json}"
    )


def _response_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "classifications": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string"},
                        "category": {"type": "string"},
                    },
                    "required": ["filename", "category"],
                },
            }
        },
        "required": ["classifications"],
    }


def classify_with_gemini(
    files: list[Path],
    *,
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
    client: Any | None = None,
) -> tuple[dict[Path, str], str | None]:
    """Classify files using Gemini structured output, falling back to rules on error.

    Returns ``(mapping, warning_message)``. When AI classification succeeds,
    ``warning_message`` is ``None``.
    """
    fallback = {path: classify_by_rules(path) for path in files}
    if not files:
        return fallback, None

    resolved_key = api_key or os.environ.get("GEMINI_API_KEY")
    if client is None:
        if not resolved_key:
            return fallback, "GEMINI_API_KEY not set; using offline rule-based classification."
        try:
            from google import genai  # type: ignore[import-not-found]
        except ImportError:
            return (
                fallback,
                "google-genai is not installed (run `pip install google-genai`); "
                "using offline rule-based classification.",
            )
        client = genai.Client(api_key=resolved_key)

    results = dict(fallback)
    for start in range(0, len(files), MAX_FILES_PER_BATCH):
        batch = files[start : start + MAX_FILES_PER_BATCH]
        payload = [
            {
                "filename": path.name,
                "extension": path.suffix.lower(),
                "preview": read_safe_preview(path),
            }
            for path in batch
        ]
        try:
            interaction = client.interactions.create(
                model=model,
                input=_build_prompt(payload),
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": _response_schema(),
                },
            )
            parsed = json.loads(interaction.output_text or "{}")
            by_name = {
                entry["filename"]: sanitize_category(str(entry["category"]))
                for entry in parsed.get("classifications", [])
                if isinstance(entry, dict) and "filename" in entry and "category" in entry
            }
            for path in batch:
                if path.name in by_name:
                    results[path] = by_name[path.name]
        except Exception as exc:  # noqa: BLE001 — graceful fallback for CLI reliability
            return (
                fallback,
                f"Gemini classification failed ({exc}); fell back to offline rules.",
            )

    return results, None
