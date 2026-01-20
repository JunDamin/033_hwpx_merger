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

- Merging MUST start from a **completely new document**
- Implementation MUST use a **truly empty template file**:
  - e.g. `empty.hwp` or `empty.hwpx`
- The template must be copied/opened as the merge base
- **Original input files must never be modified**

### 2.2 Insertion Policy (FINAL DECISION)

**Policy name**: `APPEND_TO_END`

For every file insertion:

1. Move cursor to the **end of the document**
2. Call `insert_file(path)`
3. The inserted document will appear on a **new page after the previous content**

This is the ONLY supported strategy.
Reverse-order insertion is NOT used.

### 2.3 Section Handling (MANDATORY)

- Original **section structure MUST be preserved**
- No artificial page breaks or section manipulation is allowed
- The tool relies on HWP engine’s native `insert_file` behavior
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

- Files are displayed in a list (QListView recommended)
- List order = merge order (top → bottom)
- Files can be added by:
  - Drag & Drop from file explorer
  - File dialog (optional)

### 4.2 Drag & Drop (CRITICAL UX)

#### External Drag (Explorer → List)

- Files can be dropped:
  - At the end
  - **Between existing items**
- When hovering between two items:
  - A **visual insertion indicator** (line or highlight) MUST be shown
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
  - Different background color, bar, badge, or icon
- No automatic deduplication

---

## 5. Undo / Redo (MANDATORY)

Undo/Redo MUST be supported using `QUndoStack`.

Undoable actions include:
- File insertion
- File removal
- Reordering (drag & drop)
- Sorting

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
3. Open empty template as base document
4. For each file in order:
   - Move cursor to document end
   - Insert file
   - Emit progress update
5. Save output file
6. Close HWP session

### 7.3 Cancellation

- Cancellation is cooperative:
  - Stop before next insertion
- On cancel:
  - Do NOT save partial output
  - Clean up temporary files

---

## 8. Error Handling

- If `insert_file` fails:
  - Default behavior: STOP merge and report error
  - Optional mode: Skip failed file and continue (with log)
- Common error cases:
  - File locked
  - Invalid format
  - HWP not installed
  - hwpapi connection failure

---

## 9. Performance Expectations

- Normal use: up to ~100 files
- Larger batches (200+ files) may occur
- Page count extraction is NOT required in v1
  - Avoid opening each file just to count pages

---

## 10. Architecture Overview

Recommended components:

- `MainWindow` – UI & orchestration
- `FileListModel` – QAbstractListModel
- `FileListView` – custom drag & drop + insertion indicator
- `QUndoStack` – undo/redo
- `MergeController` – manages merge lifecycle
- `MergeWorker` – background merge execution
- `HwpSession` – thin wrapper around hwpapi

---

## 11. HwpSession Contract (IMPORTANT)

```python
class HwpSession:
    def start(self) -> None:
        pass

    def open_base(self, template_path: str) -> None:
        pass

    def move_to_end(self) -> None:
        """Must succeed before every insert_file call"""

    def insert_file(self, path: str) -> None:
        pass

    def save_as(self, out_path: str) -> None:
        pass

    def close(self) -> None:
        pass
````

Failure of `move_to_end()` MUST abort the merge.

---

## 12. Explicit Non-Goals

* Editing document content
* Mixing other formats (PDF, DOCX, etc.)
* Cloud sync
* Automatic section normalization

---

## 13. Design Philosophy

* Predictability > clever tricks
* Visual clarity for ordering > compact UI
* Preserve original documents at all cost
* Favor explicit state over implicit behavior

---

**Claude must not invent alternative merge strategies,
reverse insertion logic, or automatic section modifications.**

