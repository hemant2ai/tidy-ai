# tidy-ai

[![CI](https://github.com/hemant2ai/tidy-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/hemant2ai/tidy-ai/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Clean up messy `Downloads` and project folders in seconds — safely, reversibly, and optionally powered by Gemini AI.**

Everyone has a `Downloads` folder full of random PDFs, screenshots, invoices, resumes, and ZIP files. `tidy-ai` turns that chaos into clean folders in one command, lets you preview every change with `--dry-run`, never overwrites existing files, and reverses everything with `--undo`.

---

## Key Features

- **Zero-friction offline mode**: Works immediately with Python's standard library — no API key or heavy dependencies required.
- **Optional Gemini AI mode (`--ai`)**: Uses `google-genai` (`gemini-4-hydrogen`) with structured JSON output to classify ambiguous files from their names and safe text previews.
- **Dry-run safety preview (`--dry-run`)**: See every planned move before a single file is touched.
- **One-command undo (`--undo`)**: Every run records a `.tidy_ai_history.json` manifest so you can revert your last cleanup instantly.
- **Collision-safe**: Automatically renames duplicates (`report (1).pdf`) instead of overwriting files.
- **Path-traversal protection**: Sanitizes AI-suggested folder names before creating directories.
- **Automation friendly (`--json`)**: Outputs structured JSON for scripts and pipelines.

---

## Example Output

```text
$ tidy-ai ~/Downloads --dry-run

[DRY RUN (no files moved)] 5 file(s) in C:\Users\you\Downloads

  Career & Resumes       1 file(s)
  Code                   1 file(s)
  Finance & Invoices     1 file(s)
  Images                 1 file(s)
  Screenshots            1 file(s)

Details:
  aws_invoice_nov.pdf    ->  Finance & Invoices\aws_invoice_nov.pdf
  Hemant_Resume.pdf      ->  Career & Resumes\Hemant_Resume.pdf
  photo.jpg              ->  Images\photo.jpg
  Screenshot 2026.png    ->  Screenshots\Screenshot 2026.png
  setup_script.py        ->  Code\setup_script.py
```

---

## How It Works

```mermaid
flowchart LR
    A[Scan Folder] --> B{--ai enabled?}
    B -- No --> C[Offline Rules Classifier]
    B -- Yes --> D[Gemini 4 Hydrogen JSON Classifier]
    D -- Fallback on error --> C
    C --> E[Sanitize Category + Resolve Collisions]
    D --> E
    E --> F{--dry-run?}
    F -- Yes --> G[Print Preview Only]
    F -- No --> H[Move Files + Save .tidy_ai_history.json]
```

---

## Quickstart

### 1. Clone and run directly from source (no install needed)

```bash
git clone https://github.com/hemant2ai/tidy-ai.git
cd tidy-ai

# Preview what will move (safe, makes zero changes)
PYTHONPATH=src python -m tidy_ai.cli path/to/messy-folder --dry-run

# Organize the folder
PYTHONPATH=src python -m tidy_ai.cli path/to/messy-folder

# Undo the last run
PYTHONPATH=src python -m tidy_ai.cli path/to/messy-folder --undo
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m tidy_ai.cli C:\path\to\messy-folder --dry-run
```

### 2. Optional: Install as a CLI command + enable Gemini AI

```bash
pip install -e ".[ai]"
```

Set your API key (get one from [Google AI Studio](https://aistudio.google.com/)):

```powershell
$env:GEMINI_API_KEY = "your_api_key_here"
tidy-ai C:\path\to\messy-folder --ai --dry-run
```

---

## CLI Options

| Flag | Description |
| --- | --- |
| `path` | Target folder to organize (default: current directory `.`) |
| `--dry-run` | Preview planned moves without modifying any files |
| `--ai` | Enable Gemini AI classification (falls back cleanly to rules if unavailable) |
| `--model` | Override Gemini model (default: `gemini-4-hydrogen`) |
| `--recursive` | Also scan files inside non-hidden subfolders |
| `--undo` | Restore files moved during the most recent `tidy-ai` run |
| `--json` | Emit machine-readable JSON output |
| `--version` | Show installed version |

---

## Project Structure

```text
tidy-ai/
├── .github/workflows/ci.yml   # Automated test suite on GitHub Actions
├── src/tidy_ai/
│   ├── __init__.py
│   ├── rules.py               # Fast offline extension & keyword rules
│   ├── ai_classifier.py       # Optional Gemini Interactions API classifier
│   ├── organizer.py           # Planning, collision resolution, undo history
│   └── cli.py                 # Argument parser & terminal output
├── tests/
│   └── test_organizer.py      # Unit tests (stdlib unittest)
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## Running Tests

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

---

## Roadmap

- [ ] Custom category rules via `.tidyai.toml`
- [ ] Watch mode (`--watch`) for automatic background sorting
- [ ] Optional duplicate-file detector using SHA-256 hashes

---

## License

MIT — see [LICENSE](LICENSE).
---

## Mandatory Disclaimers & Open-Source Limitations

- **Open-Source Public Aggregation Only:** Entries, scores, and resource links are compiled automatically from public documentation, open-source repositories, and third-party vendor pages at sync time.
- **No Warranty & Subject to Change:** Free-tier limits, API credits, pricing models, benchmarks, and software licenses change frequently without notice. This project is provided **"as-is"** without guarantees of uptime, accuracy, or fitness for a particular purpose.
- **Verify Terms & Licensing Independently:** Always review each provider's official Terms of Service, privacy policy, and open-source license before production or commercial adoption. Trademarks belong to their respective owners.
