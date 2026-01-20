from pathlib import Path

VALID_EXTENSIONS = {".hwp", ".hwpx"}


def is_valid_hwp_file(path: str) -> bool:
    """Check if a file path has a valid HWP/HWPX extension."""
    ext = Path(path).suffix.lower()
    return ext in VALID_EXTENSIONS


def filter_valid_files(paths: list[str]) -> list[str]:
    """Filter a list of paths to only include valid HWP/HWPX files."""
    return [p for p in paths if is_valid_hwp_file(p)]


def scan_folder_for_hwp_files(folder_path: str, recursive: bool = False) -> list[str]:
    """Scan a folder for HWP/HWPX files, sorted by filename."""
    folder = Path(folder_path)
    if not folder.is_dir():
        return []

    files: list[Path] = []
    glob_func = folder.rglob if recursive else folder.glob
    for entry in glob_func("*"):
        if entry.is_file() and entry.suffix.lower() in VALID_EXTENSIONS:
            files.append(entry)

    files.sort(key=lambda f: f.name.lower())
    return [str(f) for f in files]


def collect_files_from_paths(paths: list[str], recursive: bool = False) -> list[str]:
    """Collect HWP/HWPX files from a list of file and folder paths."""
    result = []
    for path in paths:
        p = Path(path)
        if p.is_dir():
            result.extend(scan_folder_for_hwp_files(path, recursive))
        elif is_valid_hwp_file(path):
            result.append(path)
    return result
