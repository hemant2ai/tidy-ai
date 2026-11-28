"""Command-line interface for tidy-ai."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from tidy_ai import __version__
from tidy_ai.ai_classifier import DEFAULT_MODEL
from tidy_ai.organizer import MoveAction, organize_directory, undo_last_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidy-ai",
        description=(
            "Organize messy folders into clean categories using fast offline rules "
            "or optional Gemini AI classification."
        ),
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Folder to organize (defaults to current directory).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without moving any files.",
    )
    parser.add_argument(
        "--ai",
        action="store_true",
        help="Use Gemini AI (requires GEMINI_API_KEY and google-genai).",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Gemini model to use with --ai (default: {DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Include files inside subfolders.",
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Undo the most recent tidy-ai run in this folder.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Print machine-readable JSON output.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def _print_actions(actions: list[MoveAction], *, dry_run: bool, target_dir: Path) -> None:
    if not actions:
        print(f"Nothing to organize in {target_dir} — already tidy!")
        return

    mode_label = "DRY RUN (no files moved)" if dry_run else "ORGANIZED"
    print(f"\n[{mode_label}] {len(actions)} file(s) in {target_dir}\n")

    counts = Counter(action.category for action in actions)
    for category, count in sorted(counts.items()):
        print(f"  {category:<22} {count} file(s)")

    print("\nDetails:")
    for action in actions:
        rel_src = action.source.relative_to(target_dir)
        rel_dst = action.destination.relative_to(target_dir)
        print(f"  {rel_src}  ->  {rel_dst}")
    print()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target_dir = Path(args.path)

    try:
        if args.undo:
            restored = undo_last_run(target_dir)
            if args.json_output:
                print(
                    json.dumps(
                        {
                            "undone": len(restored),
                            "moves": [
                                {"from": str(a.source), "to": str(a.destination)}
                                for a in restored
                            ],
                        },
                        indent=2,
                    )
                )
            elif not restored:
                print("Nothing to undo — no previous tidy-ai history found.")
            else:
                print(f"Restored {len(restored)} file(s) back to their original locations.")
            return 0

        result = organize_directory(
            target_dir,
            dry_run=args.dry_run,
            use_ai=args.ai,
            model=args.model,
            recursive=args.recursive,
        )
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if result.warning and not args.json_output:
        print(f"Note: {result.warning}", file=sys.stderr)

    if args.json_output:
        print(
            json.dumps(
                {
                    "target_dir": str(result.target_dir),
                    "dry_run": result.dry_run,
                    "warning": result.warning,
                    "actions": [
                        {
                            "source": str(a.source),
                            "destination": str(a.destination),
                            "category": a.category,
                        }
                        for a in result.actions
                    ],
                },
                indent=2,
            )
        )
    else:
        _print_actions(result.actions, dry_run=result.dry_run, target_dir=result.target_dir)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
