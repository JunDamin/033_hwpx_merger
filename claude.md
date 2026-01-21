# Claude Context: HWP/HWPX Document Merge Tool

This document defines the **authoritative design, constraints, and implementation guidelines**
for a **Python-based HWP/HWPX document merge application** using **hwpapi** and **PySide6**.

Claude should treat this file as **source of truth** when generating code or making design decisions.

---

## 1. Project Overview

- Purpose: Merge multiple **HWP / HWPX** documents into a single document
- Platform: Windows
- Language: Python 3
- GUI: PySide6 (Qt for Python)
- HWP Automation: hwpapi (Win32-based)

The application is **not a document editor**.
It only manages **ordering, inserting, and merging files**.

---

## 2. Core Merge Strategy (CRITICAL)

### 2.1 Base Document

- Merging starts by **opening the first file** in the list as the base document
- Remaining files are inserted sequentially
- **Original input files must never be modified**

### 2.2 Insertion Policy (FINAL DECISION)

**Policy name**: `APPEND_TO_END`

For every file insertion (after the first):

1. Move cursor to the **end of the document**
2. Call `insert_file(path, ...)` with formatting options
3. The inserted document will appear after the previous content

This is the ONLY supported strategy.
Reverse-order insertion is NOT used.

### 2.3 Section Handling (MANDATORY)

- Original **section structure MUST be preserved**
- No artificial page breaks or section manipulation is allowed
- The tool relies on HWP engine's native `insert_file` behavior
- If section integrity is partially affected due to HWP limitations:
  - Log it
  - Do NOT attempt destructive fixes

---

## 3. Supported Input Files

- Accepted extensions:
  - `.hwp`
  - `.hwpx`
- Other formats MUST be rejected at drop time
- Missing or invalid files should be marked with status and handled gracefully

---

## 4. GUI Behavior Requirements

### 4.1 File List

- Files are displayed in a list (QListView)
- List order = merge order (top → bottom)
- Files can be added by:
  - Drag & Drop from file explorer
  - File dialog ("Add Files")
  - Folder dialog ("Add Folder") with optional subfolder scanning

### 4.2 Drag & Drop (CRITICAL UX)

#### External Drag (Explorer → List)

- Files can be dropped:
  - At the end
  - **Between existing items**
- When hovering between two items:
  - A **visual insertion indicator** (blue line) MUST be shown
- Drop inserts files at that exact position

#### Internal Drag (Reordering)

- Items can be reordered via drag
- Multi-selection drag MUST move as a **block**
- Relative order of selected items MUST be preserved
- Not limited to simple up/down swaps

### 4.3 Duplicate Files

- Duplicate files are ALLOWED
- Definition (v1):
  - Same normalized absolute path
- Duplicate items MUST be visually distinguished:
  - Light yellow background + orange left badge
- No automatic deduplication

---

## 5. Undo / Redo (MANDATORY)

Undo/Redo MUST be supported using `QUndoStack`.

Undoable actions include:
- File insertion (`InsertFilesCommand`)
- File removal (`RemoveFilesCommand`)
- Reordering via drag & drop (`MoveItemsCommand`)
- Explicit reordering (`ReorderCommand`)
- Sorting (`SortCommand`)

### Rule:
- Multi-item operations are undone in **one step**
- Reorder undo SHOULD restore the **exact previous order**
- Recommended implementation:
  - Store snapshot of item ID order (`list[str]`)

---

## 6. Sorting

- Sorting is optional but recommended
- Possible keys:
  - File name
  - Path
  - Modified time
  - Created time
  - File size
- Sorting is just another reordering operation:
  - It MUST be undoable
- Manual drag after sorting is always allowed

---

## 7. Merge Execution

### 7.1 Execution Model

- Merge runs in a **worker thread**
- UI MUST remain responsive
- File list MUST be locked during merge

### 7.2 Merge Steps

1. Snapshot current file list (order is frozen)
2. Start HWP session
3. Open first file as base document
4. For each remaining file in order:
   - Move cursor to document end
   - Insert file with formatting options
   - Emit progress update
5. Save output file
6. Close HWP session

### 7.3 Cancellation

- Cancellation is cooperative:
  - Stop before next insertion
- On cancel:
  - Do NOT save partial output
  - Close HWP session cleanly

---

## 8. Error Handling

- If `insert_file` fails:
  - Default behavior: STOP merge and report error
- Common error cases:
  - File locked
  - Invalid format
  - HWP not installed
  - hwpapi connection failure
- MergeResult includes:
  - `files_merged` count for partial progress reporting
  - `failed_file` path for error diagnosis

---

## 9. Performance Expectations

- Normal use: up to ~100 files
- Larger batches (200+ files) may occur
- Page count extraction is NOT required in v1
  - Avoid opening each file just to count pages

---

## 10. Architecture Overview

Application components:

- `MainWindow` – UI & orchestration
- `FileListModel` – QAbstractListModel (stores `FileItem` list)
- `FileListView` – custom drag & drop + insertion indicator
- `FileItemDelegate` – custom item rendering with duplicate badge
- `QUndoStack` – undo/redo
- `MergeController` – manages merge lifecycle
- `MergeWorker` – background merge execution
- `HwpSession` – thin wrapper around hwpapi

Utility modules:
- `file_utils` – file validation and folder scanning
- `resource_utils` – PyInstaller-compatible resource paths

---

## 11. Data Classes

### FileItem
```python
class FileItem:
    id: str           # UUID, unique identifier
    path: str         # Normalized absolute path
    name: str         # Filename (basename)
    is_duplicate: bool  # True if path appears multiple times
```

### MergeOptions
```python
@dataclass
class MergeOptions:
    keep_charshape: bool = False   # Preserve character formatting
    keep_parashape: bool = False   # Preserve paragraph formatting
    keep_section: bool = False     # Preserve section/page formatting
    keep_style: bool = False       # Preserve document styles
```

### MergeResult
```python
@dataclass
class MergeResult:
    success: bool
    output_path: str | None = None
    error_message: str | None = None
    failed_file: str | None = None
    files_merged: int = 0
```

---

## 12. Command Pattern (QUndoCommand)

All list modifications use the command pattern for undo/redo:

| Command | File | Description |
|---------|------|-------------|
| `InsertFilesCommand` | `insert_command.py` | Insert files at a row |
| `RemoveFilesCommand` | `move_command.py` | Remove files by ID |
| `ReorderCommand` | `move_command.py` | Reorder by explicit ID lists |
| `MoveItemsCommand` | `move_command.py` | Move items to target row (drag/drop) |
| `SortCommand` | `sort_command.py` | Sort by key (name/path/modified/etc.) |

Each command stores previous state and restores it on undo.

---

## 13. HwpSession Contract (IMPORTANT)

```python
class HwpSessionError(Exception):
    """Custom exception for HWP session errors."""
    pass


class HwpSession:
    def start(self) -> None:
        """Start hwpapi App instance."""

    def create_new(self) -> None:
        """Create a new empty document."""

    def open_file(self, path: str) -> None:
        """Open an existing file as the active document."""

    def move_to_end(self) -> None:
        """Move cursor to end of document. Must succeed before every insert_file call."""

    def insert_file(
        self,
        path: str,
        keep_charshape: bool = True,
        keep_parashape: bool = True,
        keep_section: bool = True,
        keep_style: bool = True,
    ) -> None:
        """Insert file at cursor position with formatting options."""

    def save_as(self, out_path: str) -> None:
        """Save document to the specified path."""

    def close(self) -> None:
        """Close session and quit HWP application."""

    # Context manager support
    def __enter__(self): ...
    def __exit__(self, exc_type, exc_val, exc_tb): ...
```

Failure of `move_to_end()` MUST abort the merge.

---

## 14. Utility Functions

### file_utils.py
```python
VALID_EXTENSIONS = {".hwp", ".hwpx"}

def is_valid_hwp_file(path: str) -> bool: ...
def filter_valid_files(paths: list[str]) -> list[str]: ...
def scan_folder_for_hwp_files(folder_path: str, recursive: bool = False) -> list[str]: ...
def collect_files_from_paths(paths: list[str], recursive: bool = False) -> list[str]: ...
```

### resource_utils.py
```python
def get_resource_path(relative_path: str) -> str:
    """Get path to bundled or local resource (PyInstaller compatible)."""
```

---

## 15. Explicit Non-Goals

* Editing document content
* Mixing other formats (PDF, DOCX, etc.)
* Cloud sync
* Automatic section normalization

---

## 16. Design Philosophy

* Predictability > clever tricks
* Visual clarity for ordering > compact UI
* Preserve original documents at all cost
* Favor explicit state over implicit behavior

---

**Claude must not invent alternative merge strategies,
reverse insertion logic, or automatic section modifications.**
