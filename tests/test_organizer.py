"""Unit tests for tidy-ai."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tidy_ai.ai_classifier import classify_with_gemini, sanitize_category
from tidy_ai.cli import main as cli_main
from tidy_ai.organizer import organize_directory, undo_last_run
from tidy_ai.rules import classify_by_rules


class FakeInteractionsClient:
    """Minimal mock for ``google.genai.Client``."""

    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload
        self.interactions = self

    def create(self, **_: object) -> SimpleNamespace:
        return SimpleNamespace(output_text=json.dumps(self._payload))


class TestRules(unittest.TestCase):
    def test_keyword_overrides_extension(self) -> None:
        self.assertEqual(classify_by_rules(Path("Hemant_Resume_2026.pdf")), "Career & Resumes")
        self.assertEqual(classify_by_rules(Path("aws_invoice_nov.pdf")), "Finance & Invoices")
        self.assertEqual(classify_by_rules(Path("Screenshot 2026-11-28.png")), "Screenshots")
        self.assertEqual(classify_by_rules(Path("ML_Lecture_Notes.txt")), "Study & Notes")

    def test_extension_buckets_and_default(self) -> None:
        self.assertEqual(classify_by_rules(Path("report.pdf")), "Documents")
        self.assertEqual(classify_by_rules(Path("dataset.csv")), "Data & Spreadsheets")
        self.assertEqual(classify_by_rules(Path("script.py")), "Code")
        self.assertEqual(classify_by_rules(Path("mystery.xyz")), "Other")


class TestOrganizer(unittest.TestCase):
    def test_dry_run_does_not_move_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "notes.txt").write_text("hello", encoding="utf-8")
            (root / "photo.png").write_bytes(b"png")

            result = organize_directory(root, dry_run=True)

            self.assertTrue(result.dry_run)
            self.assertEqual(len(result.actions), 2)
            self.assertTrue((root / "notes.txt").exists())
            self.assertTrue((root / "photo.png").exists())
            self.assertFalse((root / "Documents").exists())

    def test_organize_collision_safe_and_undo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Documents").mkdir()
            (root / "Documents" / "report.pdf").write_text("existing", encoding="utf-8")
            (root / "report.pdf").write_text("new", encoding="utf-8")
            (root / "resume_final.pdf").write_text("cv", encoding="utf-8")

            result = organize_directory(root, dry_run=False)

            self.assertEqual(len(result.actions), 2)
            self.assertEqual((root / "Documents" / "report.pdf").read_text(encoding="utf-8"), "existing")
            self.assertEqual((root / "Documents" / "report (1).pdf").read_text(encoding="utf-8"), "new")
            self.assertTrue((root / "Career & Resumes" / "resume_final.pdf").exists())

            restored = undo_last_run(root)
            self.assertEqual(len(restored), 2)
            self.assertEqual((root / "report.pdf").read_text(encoding="utf-8"), "new")
            self.assertTrue((root / "resume_final.pdf").exists())
            self.assertFalse((root / "Career & Resumes").exists())

    def test_cli_json_output_and_undo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("print('hi')", encoding="utf-8")

            exit_code = cli_main([str(root), "--json"])
            self.assertEqual(exit_code, 0)
            self.assertTrue((root / "Code" / "app.py").exists())

            undo_code = cli_main([str(root), "--undo", "--json"])
            self.assertEqual(undo_code, 0)
            self.assertTrue((root / "app.py").exists())


class TestAIClassifier(unittest.TestCase):
    def test_sanitize_category_prevents_path_traversal(self) -> None:
        self.assertEqual(sanitize_category("../../etc/passwd"), "etcpasswd")
        self.assertEqual(sanitize_category(".."), "Other")
        self.assertEqual(sanitize_category("  Finance & Bills  "), "Finance & Bills")

    def test_gemini_mock_classification_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file_a = root / "notes_2026.txt"
            file_a.write_text("Quarterly budget and tax receipts", encoding="utf-8")

            fake_client = FakeInteractionsClient(
                {
                    "classifications": [
                        {"filename": "notes_2026.txt", "category": "Finance & Invoices"}
                    ]
                }
            )
            mapping, warning = classify_with_gemini([file_a], client=fake_client)
            self.assertIsNone(warning)
            self.assertEqual(mapping[file_a], "Finance & Invoices")

            fallback_map, fallback_warning = classify_with_gemini([file_a], api_key="")
            self.assertIsNotNone(fallback_warning)
            self.assertEqual(fallback_map[file_a], "Study & Notes")


if __name__ == "__main__":
    unittest.main()
