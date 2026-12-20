"""Fail if a key-like string is committed, or if secret files are not git-ignored."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Built from patterns (not from real keys), so this file does not match itself.
KEY_PATTERNS = {
    "Groq key": re.compile(r"gsk_[A-Za-z0-9]{20,}"),
    "OpenAI-style key": re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
}
TEXT_EXTENSIONS = {".py", ".md", ".txt", ".toml", ".yml", ".yaml", ".json", ".cfg", ".ini", ".csv", ".html", ".sh"}
TEXT_NAMES = {".gitignore", ".env", ".env.example"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache"}


def _tracked_files():
    """Relative paths tracked by git, or None if git is not available."""
    try:
        result = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.splitlines()


def _text_files():
    tracked = _tracked_files()
    if tracked is not None:
        paths = [ROOT / p for p in tracked]
    else:  # fallback: walk the folder, skipping local secret files
        paths = [
            p for p in ROOT.rglob("*")
            if p.is_file()
            and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS)
            and p.name != ".env"
            and p.name != "secrets.toml"
        ]
    return [
        p for p in paths
        if p.is_file()
        and (p.suffix.lower() in TEXT_EXTENSIONS or p.name in TEXT_NAMES)
        and p.stat().st_size < 1_000_000
    ]


def test_scanner_detects_a_fake_key():
    fake = "gsk_" + "x" * 40
    assert KEY_PATTERNS["Groq key"].search(f"key = {fake}")


def test_no_key_like_strings_in_repository():
    found = []
    for path in _text_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for name, pattern in KEY_PATTERNS.items():
            if pattern.search(text):
                # report only file and type, never the key itself
                found.append(f"{path.relative_to(ROOT).as_posix()}: {name}")
    assert not found, "Key-like strings found (remove them and rotate the key): " + "; ".join(found)


@pytest.mark.parametrize("path", [".env", ".streamlit/secrets.toml"])
def test_secret_files_are_gitignored(path):
    try:
        result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT)
    except OSError:
        pytest.skip("git is not available")
    if result.returncode == 128:
        pytest.skip("not a git repository")
    assert result.returncode == 0, f"{path} is not covered by .gitignore"


def test_secret_files_are_not_tracked():
    tracked = _tracked_files()
    if tracked is None:
        pytest.skip("git is not available")
    bad = [p for p in tracked if Path(p).name == ".env" or p.endswith("secrets.toml")]
    assert not bad, f"Secret files are committed: {bad}"
