# PRD: HWP / HWPX Document Merge Tool

## 1. Overview

This application merges multiple HWP / HWPX documents into a single document
using **hwpapi** with a **Python + PySide6** desktop GUI.

The tool focuses on:
- Precise merge ordering
- Drag & Drop-based reordering
- Section-preserving insertion
- Safe, non-destructive processing

---

## 2. Goals

- Merge multiple HWP/HWPX files into one document
- Preserve original section structure
- Allow intuitive drag & drop ordering
- Support undo/redo for ordering operations
- Handle 100+ documents reliably

---

## 3. Non-Goals

- Editing document content
- Supporting non-HWP formats
- Cloud or collaboration features

---

## 4. Input Files

- Accepted extensions:
  - `.hwp`
  - `.hwpx`
- Duplicate files are allowed
  - Duplicates are visually highlighted

---

## 5. Merge Policy (FINAL)

### Base Document
- Merge always starts from a **new empty document**
- Implemented via an empty template file (`empty.hwp`)

### Insertion Strategy
For each file:
1. Move cursor to document end
2. Call `insert_file(path)`

Reverse insertion is NOT used.

### Section Handling
- Original sections must be preserved
- No forced page breaks or restructuring

---

## 6. GUI Requirements

### File List
- List order = merge order
- Drag & drop from file explorer
- Internal drag & drop reordering
- Multi-selection moves as a block

### Drag & Drop UX
- Files can be inserted **between items**
- Hovering between items shows a visual insertion indicator

### Undo / Redo
- All ordering changes are undoable
- Block operations undo in one step

---

## 7. Merge Execution

- Merge runs in a background thread
- UI remains responsive
- File list locked during merge

---

## 8. Error Handling

- Default: stop on error
- Optional: skip failed files
- Errors are logged and reported

---

## 9. Performance

- Normal use: ≤100 files
- Larger batches supported
- Page count extraction not required in v1

---

## 10. Architecture Summary

- PySide6 Model/View
- QUndoStack for undo/redo
- Worker thread for merge
- hwpapi session wrapper

---

## 11. Design Principles

- Predictability over cleverness
- Order clarity over compact UI
- Preserve originals at all cost


### project structure


```
hwp-merge-tool/
│
├─ PRD.md
├─ claude.md
├─ README.md
├─ requirements.txt
│
├─ templates/
│   └─ empty.hwp
│
├─ app/
│   ├─ main.py
│   ├─ main_window.py
│   │
│   ├─ model/
│   │   ├─ __init__.py
│   │   └─ file_list_model.py
│   │
│   ├─ view/
│   │   ├─ __init__.py
│   │   ├─ file_list_view.py
│   │   └─ file_item_delegate.py
│   │
│   ├─ commands/
│   │   ├─ __init__.py
│   │   ├─ insert_command.py
│   │   ├─ move_command.py
│   │   └─ sort_command.py
│   │
│   ├─ merge/
│   │   ├─ __init__.py
│   │   ├─ merge_controller.py
│   │   ├─ merge_worker.py
│   │   └─ hwp_session.py
│   │
│   └─ utils/
│       ├─ __init__.py
│       └─ file_utils.py
│
└─ tests/
```
