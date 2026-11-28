"""Deterministic rule-based file classification (fast, offline, zero dependencies)."""

from __future__ import annotations

from pathlib import Path

EXTENSION_CATEGORIES: dict[str, str] = {
    # Documents & Notes
    ".pdf": "Documents",
    ".doc": "Documents",
    ".docx": "Documents",
    ".txt": "Documents",
    ".md": "Documents",
    ".rtf": "Documents",
    ".odt": "Documents",
    # Spreadsheets & Data
    ".csv": "Data & Spreadsheets",
    ".xlsx": "Data & Spreadsheets",
    ".xls": "Data & Spreadsheets",
    ".ods": "Data & Spreadsheets",
    ".parquet": "Data & Spreadsheets",
    ".json": "Data & Spreadsheets",
    # Presentations
    ".ppt": "Presentations",
    ".pptx": "Presentations",
    ".key": "Presentations",
    ".odp": "Presentations",
    # Images
    ".png": "Images",
    ".jpg": "Images",
    ".jpeg": "Images",
    ".gif": "Images",
    ".webp": "Images",
    ".svg": "Images",
    ".bmp": "Images",
    ".ico": "Images",
    ".heic": "Images",
    # Video
    ".mp4": "Videos",
    ".mov": "Videos",
    ".mkv": "Videos",
    ".avi": "Videos",
    ".webm": "Videos",
    # Audio
    ".mp3": "Audio",
    ".wav": "Audio",
    ".flac": "Audio",
    ".m4a": "Audio",
    ".ogg": "Audio",
    # Archives
    ".zip": "Archives",
    ".tar": "Archives",
    ".gz": "Archives",
    ".rar": "Archives",
    ".7z": "Archives",
    # Code & Scripts
    ".py": "Code",
    ".js": "Code",
    ".ts": "Code",
    ".jsx": "Code",
    ".tsx": "Code",
    ".html": "Code",
    ".css": "Code",
    ".sql": "Code",
    ".sh": "Code",
    ".ps1": "Code",
    ".yml": "Code",
    ".yaml": "Code",
    ".toml": "Code",
    # Installers & Executables
    ".exe": "Installers",
    ".msi": "Installers",
    ".dmg": "Installers",
    ".pkg": "Installers",
    ".deb": "Installers",
    ".appimage": "Installers",
}

# Keyword rules override generic document/image buckets when filenames are descriptive.
KEYWORD_CATEGORIES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("resume", "cv", "cover_letter", "cover-letter", "portfolio"), "Career & Resumes"),
    (("invoice", "receipt", "tax", "statement", "bill", "payslip"), "Finance & Invoices"),
    (("screenshot", "screen shot", "screen_shot", "snip"), "Screenshots"),
    (("lecture", "notes", "syllabus", "assignment", "homework", "exam"), "Study & Notes"),
)

DEFAULT_CATEGORY = "Other"


def classify_by_rules(file_path: Path) -> str:
    """Return a clean destination folder name for ``file_path`` using offline rules."""
    stem_lower = file_path.stem.lower()
    for keywords, category in KEYWORD_CATEGORIES:
        if any(keyword in stem_lower for keyword in keywords):
            return category

    ext = file_path.suffix.lower()
    return EXTENSION_CATEGORIES.get(ext, DEFAULT_CATEGORY)
