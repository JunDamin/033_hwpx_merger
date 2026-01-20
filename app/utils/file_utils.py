from pathlib import Path

VALID_EXTENSIONS = {".hwp", ".hwpx"}


def is_valid_hwp_file(path: str) -> bool:
    """Check if a file path has a valid HWP/HWPX extension."""
    ext = Path(path).suffix.lower()
    return ext in VALID_EXTENSIONS


def filter_valid_files(paths: list[str]) -> list[str]:
    """Filter a list of paths to only include valid HWP/HWPX files."""
    return [p for p in paths if is_valid_hwp_file(p)]
