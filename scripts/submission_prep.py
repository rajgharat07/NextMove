"""Pre-push checks for the public tree."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# required in the public tree (_private/ is local-only)
REQUIRED = (
    "README.md",
    "main.py",
    "requirements.txt",
    ".env.example",
    ".gitignore",
    "eval/golden.yaml",
)


def main() -> int:
    print("=== NextMove submission prep (public tree) ===\n")
    failures = 0

    gitignore = ROOT / ".gitignore"
    gi = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    if ".env" not in gi:
        print("FAIL: .gitignore must ignore .env")
        failures += 1
    else:
        print("OK: .gitignore ignores .env")
    if "_private/" not in gi and "_private" not in gi:
        print("FAIL: .gitignore must ignore _private/")
        failures += 1
    else:
        print("OK: .gitignore ignores _private/")

    env = ROOT / ".env"
    if env.exists():
        print("OK: .env exists locally (must NOT be committed)")
    else:
        print("WARN: no .env yet — copy from .env.example")

    pdf = ROOT / "data" / "fixtures" / "docs" / "globex_incident_postmortem.pdf"
    if pdf.exists():
        mb = pdf.stat().st_size / (1024 * 1024)
        print(f"OK: huge PDF present ({mb:.2f} MB)")
    else:
        print("FAIL: generate PDF with: python main.py gen-pdf")
        failures += 1

    for name in REQUIRED:
        if (ROOT / name).exists():
            print(f"OK: {name}")
        else:
            print(f"FAIL: missing {name}")
            failures += 1

    # look for leaked keys in text files (.env / this file skipped)
    secret_re = re.compile(
        r"(sk_live_[A-Za-z0-9._\-]{10,}|sk-[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._\-]{20,}|ATTIO_ACCESS_TOKEN\s*=\s*[A-Za-z0-9]{20,})",
        re.I,
    )
    scanned = 0
    for path in ROOT.rglob("*"):
        if path.is_dir():
            continue
        if any(p in path.parts for p in (".venv", "results", "__pycache__", ".git", "_private")):
            continue
        if path.name in {".env", "submission_prep.py"}:
            continue
        if path.suffix.lower() not in {".py", ".md", ".yaml", ".yml", ".json", ".toml", ".txt", ".example"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        scanned += 1
        if secret_re.search(text):
            print(f"FAIL: possible secret in {path.relative_to(ROOT)}")
            failures += 1
    print(f"Scanned {scanned} text files for obvious secrets")

    print("\nBefore git push:")
    print("  [ ] git status — no .env, no _private/")
    print("  [ ] git ls-files | findstr /i env strategy VIDEO NEXT")
    print("  [ ] README claims match current code")

    if failures:
        print(f"\n{failures} issue(s) — fix before public push")
        return 1
    print("\nPublic-tree prep clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
