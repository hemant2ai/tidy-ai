"""Planning, collision-safe file moves, and one-command undo."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from tidy_ai.ai_classifier import DEFAULT_MODEL, classify_with_gemini, sanitize_category
from tidy_ai.rules import classify_by_rules

HISTORY_FILENAME = ".tidy_ai_history.json"


@dataclass(frozen=True)
class MoveAction:
    """Represents a single planned or executed file move."""

    source: Path
    destination: Path
    category: str


@dataclass(frozen=True)
class OrganizeResult:
    """Summary returned by :func:`organize_directory`."""

    target_dir: Path
    actions: list[MoveAction]
    dry_run: bool
    warning: str | None = None


def _is_hidden_or_internal(path: Path) -> bool:
    return path.name.startswith(".") or path.name == HISTORY_FILENAME


def discover_files(target_dir: Path, *, recursive: bool = False) -> list[Path]:
    """Return non-hidden files inside ``target_dir`` ready to be organized."""
    if not target_dir.exists() or not target_dir.is_dir():
        raise FileNotFoundError(f"Directory does not exist: {target_dir}")

    if not recursive:
        return sorted(
            [p for p in target_dir.iterdir() if p.is_file() and not _is_hidden_or_internal(p)],
            key=lambda p: p.name.lower(),
        )

    files: list[Path] = []
    for path in target_dir.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(target_dir).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        files.append(path)
    return sorted(files, key=lambda p: str(p).lower())


def resolve_collision(destination: Path, reserved: set[Path]) -> Path:
    """Return a non-colliding path by appending ``(1)``, ``(2)``, etc. if needed."""
    candidate = destination
    counter = 1
    while candidate in reserved or candidate.exists():
        candidate = destination.with_name(f"{destination.stem} ({counter}){destination.suffix}")
        counter += 1
    reserved.add(candidate)
    return candidate


def build_plan(
    target_dir: Path,
    *,
    use_ai: bool = False,
    model: str = DEFAULT_MODEL,
    recursive: bool = False,
    api_key: str | None = None,
) -> tuple[list[MoveAction], str | None]:
    """Build a collision-safe list of :class:`MoveAction` items without touching disk."""
    files = discover_files(target_dir, recursive=recursive)
    warning: str | None = None

    if use_ai:
        categories, warning = classify_with_gemini(files, model=model, api_key=api_key)
    else:
        categories = {path: classify_by_rules(path) for path in files}

    reserved: set[Path] = set()
    actions: list[MoveAction] = []
    for src in files:
        category = sanitize_category(categories.get(src, "Other"))
        dest_dir = target_dir / category
        raw_dest = dest_dir / src.name
        if src.parent == dest_dir:
            continue
        safe_dest = resolve_collision(raw_dest, reserved)
        actions.append(MoveAction(source=src, destination=safe_dest, category=category))

    return actions, warning


def _save_history(target_dir: Path, actions: list[MoveAction]) -> None:
    if not actions:
        return
    history_path = target_dir / HISTORY_FILENAME
    runs: list[dict[str, object]] = []
    if history_path.exists():
        try:
            loaded = json.loads(history_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                runs = loaded
        except (OSError, json.JSONDecodeError):
            runs = []

    runs.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "moves": [
                {"source": str(a.source), "destination": str(a.destination)}
                for a in actions
            ],
        }
    )
    history_path.write_text(json.dumps(runs, indent=2), encoding="utf-8")


def organize_directory(
    target_dir: Path,
    *,
    dry_run: bool = False,
    use_ai: bool = False,
    model: str = DEFAULT_MODEL,
    recursive: bool = False,
    api_key: str | None = None,
) -> OrganizeResult:
    """Plan and optionally execute file organization in ``target_dir``."""
    resolved_dir = target_dir.expanduser().resolve()
    actions, warning = build_plan(
        resolved_dir,
        use_ai=use_ai,
        model=model,
        recursive=recursive,
        api_key=api_key,
    )

    if not dry_run and actions:
        executed: list[MoveAction] = []
        for action in actions:
            action.destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(action.source), str(action.destination))
            executed.append(action)
        _save_history(resolved_dir, executed)

    return OrganizeResult(
        target_dir=resolved_dir,
        actions=actions,
        dry_run=dry_run,
        warning=warning,
    )


def undo_last_run(target_dir: Path) -> list[MoveAction]:
    """Restore files moved in the most recent ``tidy-ai`` run for ``target_dir``."""
    resolved_dir = target_dir.expanduser().resolve()
    history_path = resolved_dir / HISTORY_FILENAME
    if not history_path.exists():
        return []

    runs = json.loads(history_path.read_text(encoding="utf-8"))
    if not isinstance(runs, list) or not runs:
        return []

    last_run = runs.pop()
    restored: list[MoveAction] = []
    created_dirs: set[Path] = set()

    for move in reversed(last_run.get("moves", [])):
        original_src = Path(move["source"])
        current_dst = Path(move["destination"])
        if not current_dst.exists():
            continue
        original_src.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(current_dst), str(original_src))
        created_dirs.add(current_dst.parent)
        restored.append(
            MoveAction(
                source=current_dst,
                destination=original_src,
                category=current_dst.parent.name,
            )
        )

    for folder in sorted(created_dirs, key=lambda p: len(p.parts), reverse=True):
        if folder != resolved_dir and folder.exists():
            try:
                folder.rmdir()
            except OSError:
                pass

    if runs:
        history_path.write_text(json.dumps(runs, indent=2), encoding="utf-8")
    else:
        history_path.unlink(missing_ok=True)

    return restored
