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
- Merge always starts from the **first file in the list** as the base document
- Remaining files are inserted sequentially

### Insertion Strategy
For each file after the first:
1. Move cursor to document end
2. Call `insert_file(path)` with formatting options

### Merge Options
Four checkboxes control formatting preservation:
- **Keep character formatting** (font, size, color, etc.)
- **Keep paragraph formatting** (alignment, spacing, etc.)
- **Keep section/page formatting** (page layout, columns, etc.)
- **Keep styles**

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

### Folder Support
- Add entire folders via "Add Folder" action
- Optional subfolder scanning toggle

### Undo / Redo
- All ordering changes are undoable
- Block operations undo in one step

---

## 7. Merge Execution

- Merge runs in a background thread
- UI remains responsive
- File list locked during merge
- Cancellation supported (cooperative)
- Progress indicator with spinner and elapsed time

---

## 8. Error Handling

- Default: stop on error
- Errors are logged and reported
- Partial merge count shown on failure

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

---

## 12. Architecture & Class Structure

### 12.1 Class Hierarchy Diagram

```
QMainWindow
    └── MainWindow

QAbstractListModel
    └── FileListModel

QListView
    └── FileListView

QStyledItemDelegate
    └── FileItemDelegate

QUndoCommand
    ├── InsertFilesCommand
    ├── RemoveFilesCommand
    ├── ReorderCommand
    ├── MoveItemsCommand
    └── SortCommand

QObject
    ├── MergeController
    └── MergeWorker

Exception
    └── HwpSessionError

@dataclass
    ├── MergeOptions
    └── MergeResult

class
    ├── FileItem
    └── HwpSession
```

### 12.2 Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            MainWindow                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                   │
│  │   Toolbar    │  │   Options    │  │   Buttons    │                   │
│  │ Add/Remove/  │  │  Checkboxes  │  │   Merge/     │                   │
│  │ Sort/Undo    │  │              │  │   Cancel     │                   │
│  └──────────────┘  └──────────────┘  └──────────────┘                   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                        FileListView                              │    │
│  │  ┌───────────────────────────────────────────────────────────┐  │    │
│  │  │                    FileItemDelegate                        │  │    │
│  │  │  (renders each item with duplicate indicator)              │  │    │
│  │  └───────────────────────────────────────────────────────────┘  │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│         │                                                                │
│         ▼                                                                │
│  ┌──────────────────┐                                                   │
│  │  FileListModel   │◄──────────────────┐                               │
│  │  (stores items)  │                   │                               │
│  └──────────────────┘                   │                               │
│         │                               │                               │
│         ▼                               │                               │
│  ┌──────────────────┐           ┌───────────────────┐                   │
│  │   QUndoStack     │◄──────────│  Command Classes  │                   │
│  │                  │           │  Insert/Remove/   │                   │
│  │                  │           │  Move/Sort        │                   │
│  └──────────────────┘           └───────────────────┘                   │
│                                                                          │
└────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼ (on Merge click)
┌─────────────────────────────────────────────────────────────────────────┐
│                         MergeController                                  │
│  ┌──────────────────┐                                                   │
│  │   QThread        │                                                   │
│  │  ┌────────────┐  │                                                   │
│  │  │MergeWorker │  │──────────▶ progress / finished signals            │
│  │  └────────────┘  │                                                   │
│  └──────────────────┘                                                   │
│         │                                                                │
│         ▼                                                                │
│  ┌──────────────────┐                                                   │
│  │   HwpSession     │──────────▶ hwpapi (Win32 COM)                     │
│  └──────────────────┘                                                   │
└─────────────────────────────────────────────────────────────────────────┘
```

### 12.3 Detailed Class Descriptions

---

#### **FileItem** (Data Class)
**File:** `app/model/file_list_model.py`
**Inheritance:** None (plain class)

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `id` | `str` | Unique identifier (UUID) |
| `path` | `str` | Normalized absolute file path |
| `name` | `str` | Filename (basename) |
| `is_duplicate` | `bool` | Whether this path appears multiple times |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(path: str)` | Initialize with path, generates UUID |

**Responsibility:** Represents a single file entry in the merge list.

---

#### **FileListModel**
**File:** `app/model/file_list_model.py`
**Inheritance:** `QAbstractListModel`

**Class Constants:**
| Constant | Value | Description |
|----------|-------|-------------|
| `MIME_TYPE` | `"application/x-hwpmerger-items"` | Internal drag/drop MIME type |

**Signals:**
| Signal | Parameters | Description |
|--------|------------|-------------|
| `duplicates_changed` | None | Emitted when duplicate status changes |

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_items` | `list[FileItem]` | Internal list of file items |

**Properties:**
| Property | Type | Description |
|----------|------|-------------|
| `items` | `list[FileItem]` | Read-only access to items |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `rowCount` | `(parent=QModelIndex()) -> int` | Return number of items |
| `data` | `(index: QModelIndex, role: int) -> Any` | Return data for role |
| `flags` | `(index: QModelIndex) -> Qt.ItemFlags` | Return item flags (drag/drop enabled) |
| `supportedDropActions` | `() -> Qt.DropActions` | Return Move and Copy actions |
| `mimeTypes` | `() -> list[str]` | Return supported MIME types |
| `mimeData` | `(indexes: list[QModelIndex]) -> QMimeData` | Create MIME data for drag |
| `get_item_ids` | `() -> list[str]` | Get all item IDs in order |
| `get_paths` | `() -> list[str]` | Get all file paths in order |
| `insert_items` | `(row: int, paths: list[str]) -> list[FileItem]` | Insert files at row |
| `remove_items_by_ids` | `(item_ids: list[str]) -> list[tuple[int, FileItem]]` | Remove items by ID |
| `restore_items` | `(items_with_rows: list[tuple[int, FileItem]])` | Restore removed items |
| `reorder_by_ids` | `(new_order: list[str])` | Reorder items by ID list |
| `move_items` | `(item_ids: list[str], target_row: int) -> bool` | Move items to target row |
| `sort_items` | `(key: str, reverse: bool = False)` | Sort by key (name/path/modified/created/size) |
| `clear` | `()` | Remove all items |

**Responsibility:** Data model managing the ordered list of files for merging.

---

#### **FileListView**
**File:** `app/view/file_list_view.py`
**Inheritance:** `QListView`

**Signals:**
| Signal | Parameters | Description |
|--------|------------|-------------|
| `files_dropped` | `list` | Emitted when external files are dropped |

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_undo_stack` | `QUndoStack` | Reference to undo stack |
| `_drop_row` | `int \| None` | Current drop indicator row |
| `_is_internal_drag` | `bool` | Whether drag is internal reorder |
| `_recursive_folder_scan` | `bool` | Scan subfolders when adding folders |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(undo_stack: QUndoStack, parent=None)` | Initialize view |
| `set_recursive_folder_scan` | `(enabled: bool)` | Set subfolder scanning option |
| `model` | `() -> FileListModel` | Return typed model |
| `dragEnterEvent` | `(event: QDragEnterEvent)` | Handle drag enter |
| `dragMoveEvent` | `(event: QDragMoveEvent)` | Handle drag move, update indicator |
| `dragLeaveEvent` | `(event)` | Handle drag leave |
| `dropEvent` | `(event: QDropEvent)` | Handle drop (insert/move via command) |
| `paintEvent` | `(event)` | Paint view + drop indicator line |
| `get_selected_item_ids` | `() -> list[str]` | Get IDs of selected items |

**Responsibility:** Custom list view with drag/drop support and visual drop indicator.

---

#### **FileItemDelegate**
**File:** `app/view/file_item_delegate.py`
**Inheritance:** `QStyledItemDelegate`

**Class Constants:**
| Constant | Value | Description |
|----------|-------|-------------|
| `DUPLICATE_COLOR` | `QColor(255, 255, 200)` | Light yellow background |
| `DUPLICATE_BADGE_COLOR` | `QColor(255, 180, 0)` | Orange badge color |
| `ITEM_HEIGHT` | `32` | Fixed item height |
| `PADDING` | `8` | Horizontal padding |
| `BADGE_WIDTH` | `6` | Width of duplicate indicator bar |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(parent=None)` | Initialize delegate |
| `paint` | `(painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex)` | Custom paint with duplicate badge |
| `sizeHint` | `(option: QStyleOptionViewItem, index: QModelIndex) -> QSize` | Return fixed item size |

**Responsibility:** Custom rendering for file items with duplicate highlighting.

---

#### **InsertFilesCommand**
**File:** `app/commands/insert_command.py`
**Inheritance:** `QUndoCommand`

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_model` | `FileListModel` | Reference to model |
| `_row` | `int` | Insertion row |
| `_paths` | `list[str]` | File paths to insert |
| `_inserted_items` | `list[FileItem]` | Inserted items (for undo) |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(model: FileListModel, row: int, paths: list[str])` | Initialize command |
| `redo` | `()` | Insert files at row |
| `undo` | `()` | Remove inserted files |

**Responsibility:** Undoable command for inserting files into the list.

---

#### **RemoveFilesCommand**
**File:** `app/commands/move_command.py`
**Inheritance:** `QUndoCommand`

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_model` | `FileListModel` | Reference to model |
| `_item_ids` | `list[str]` | IDs of items to remove |
| `_removed_items` | `list[tuple[int, FileItem]]` | Removed items with positions |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(model: FileListModel, item_ids: list[str])` | Initialize command |
| `redo` | `()` | Remove items by ID |
| `undo` | `()` | Restore removed items |

**Responsibility:** Undoable command for removing files from the list.

---

#### **ReorderCommand**
**File:** `app/commands/move_command.py`
**Inheritance:** `QUndoCommand`

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_model` | `FileListModel` | Reference to model |
| `_old_order` | `list[str]` | Previous item ID order |
| `_new_order` | `list[str]` | New item ID order |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(model: FileListModel, old_order: list[str], new_order: list[str])` | Initialize command |
| `redo` | `()` | Apply new order |
| `undo` | `()` | Restore old order |

**Responsibility:** Undoable command for reordering by explicit ID lists.

---

#### **MoveItemsCommand**
**File:** `app/commands/move_command.py`
**Inheritance:** `QUndoCommand`

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_model` | `FileListModel` | Reference to model |
| `_item_ids` | `list[str]` | IDs of items to move |
| `_target_row` | `int` | Target row position |
| `_old_order` | `list[str]` | Order before move (for undo) |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(model: FileListModel, item_ids: list[str], target_row: int)` | Initialize command |
| `redo` | `()` | Move items to target row |
| `undo` | `()` | Restore previous order |

**Responsibility:** Undoable command for moving items via drag/drop.

---

#### **SortCommand**
**File:** `app/commands/sort_command.py`
**Inheritance:** `QUndoCommand`

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_model` | `FileListModel` | Reference to model |
| `_key` | `str` | Sort key (name/path/modified/created/size) |
| `_reverse` | `bool` | Descending order flag |
| `_old_order` | `list[str]` | Order before sort (for undo) |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(model: FileListModel, key: str, reverse: bool = False)` | Initialize command |
| `redo` | `()` | Sort items by key |
| `undo` | `()` | Restore previous order |

**Responsibility:** Undoable command for sorting the file list.

---

#### **MergeOptions** (Dataclass)
**File:** `app/merge/merge_worker.py`
**Inheritance:** `@dataclass`

**Fields:**
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `keep_charshape` | `bool` | `False` | Preserve character formatting |
| `keep_parashape` | `bool` | `False` | Preserve paragraph formatting |
| `keep_section` | `bool` | `False` | Preserve section/page formatting |
| `keep_style` | `bool` | `False` | Preserve document styles |

**Responsibility:** Configuration options for the merge operation.

---

#### **MergeResult** (Dataclass)
**File:** `app/merge/merge_worker.py`
**Inheritance:** `@dataclass`

**Fields:**
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `success` | `bool` | Required | Whether merge succeeded |
| `output_path` | `str \| None` | `None` | Path to output file |
| `error_message` | `str \| None` | `None` | Error message if failed |
| `failed_file` | `str \| None` | `None` | File that caused failure |
| `files_merged` | `int` | `0` | Number of files successfully merged |

**Responsibility:** Result object returned after merge completes.

---

#### **MergeWorker**
**File:** `app/merge/merge_worker.py`
**Inheritance:** `QObject`

**Signals:**
| Signal | Parameters | Description |
|--------|------------|-------------|
| `progress` | `int, int, str` | Current index, total count, filename |
| `finished` | `MergeResult` | Merge result object |

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_file_paths` | `list[str]` | Files to merge |
| `_output_path` | `str` | Output file path |
| `_options` | `MergeOptions` | Merge configuration |
| `_cancelled` | `bool` | Cancellation flag |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(file_paths: list[str], output_path: str, options: MergeOptions \| None = None)` | Initialize worker |
| `cancel` | `()` | Request cancellation |
| `run` | `()` | Execute merge (runs in thread) |

**Responsibility:** Background worker that performs the actual merge operation.

---

#### **MergeController**
**File:** `app/merge/merge_controller.py`
**Inheritance:** `QObject`

**Signals:**
| Signal | Parameters | Description |
|--------|------------|-------------|
| `merge_started` | None | Emitted when merge begins |
| `merge_progress` | `int, int, str` | Progress update (proxied from worker) |
| `merge_finished` | `MergeResult` | Merge completed (success or failure) |

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_thread` | `QThread \| None` | Worker thread |
| `_worker` | `MergeWorker \| None` | Worker instance |

**Properties:**
| Property | Type | Description |
|----------|------|-------------|
| `is_running` | `bool` | Whether merge is in progress |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `(parent=None)` | Initialize controller |
| `start_merge` | `(file_paths: list[str], output_path: str, options: MergeOptions \| None = None)` | Start merge in background |
| `cancel` | `()` | Request merge cancellation |

**Responsibility:** Manages merge lifecycle, thread creation, and signal routing.

---

#### **HwpSessionError**
**File:** `app/merge/hwp_session.py`
**Inheritance:** `Exception`

**Responsibility:** Custom exception for HWP session errors.

---

#### **HwpSession**
**File:** `app/merge/hwp_session.py`
**Inheritance:** None

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_hwp` | `App \| None` | hwpapi App instance |

**Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `()` | Initialize session (hwp is None) |
| `start` | `() -> None` | Start hwpapi App |
| `create_new` | `() -> None` | Create new empty document |
| `open_file` | `(path: str) -> None` | Open existing file |
| `move_to_end` | `() -> None` | Move cursor to document end |
| `insert_file` | `(path: str, keep_charshape: bool, keep_parashape: bool, keep_section: bool, keep_style: bool) -> None` | Insert file at cursor |
| `save_as` | `(out_path: str) -> None` | Save document |
| `close` | `() -> None` | Close session and quit HWP |
| `__enter__` | `()` | Context manager entry (calls start) |
| `__exit__` | `(exc_type, exc_val, exc_tb)` | Context manager exit (calls close) |

**Responsibility:** Thin wrapper around hwpapi for HWP file operations.

---

#### **MainWindow**
**File:** `app/main_window.py`
**Inheritance:** `QMainWindow`

**Class Constants:**
| Constant | Value | Description |
|----------|-------|-------------|
| `SPINNER_FRAMES` | `["⠋", "⠙", ...]` | Braille spinner characters |

**Attributes:**
| Attribute | Type | Description |
|-----------|------|-------------|
| `_undo_stack` | `QUndoStack` | Undo/redo stack |
| `_model` | `FileListModel` | File list data model |
| `_merge_controller` | `MergeController` | Merge lifecycle manager |
| `_view` | `FileListView` | File list view |
| `_delegate` | `FileItemDelegate` | Custom item delegate |
| `_timer` | `QTimer` | Spinner/elapsed time timer |
| `_spinner_index` | `int` | Current spinner frame |
| `_merge_start_time` | `float` | Merge start timestamp |
| `_progress_bar` | `QProgressBar` | Progress indicator |
| `_chk_charshape` | `QCheckBox` | Keep char formatting option |
| `_chk_parashape` | `QCheckBox` | Keep para formatting option |
| `_chk_section` | `QCheckBox` | Keep section formatting option |
| `_chk_style` | `QCheckBox` | Keep styles option |
| `_chk_subfolders` | `QCheckBox` | Include subfolders option |

**Key Methods:**
| Method | Signature | Description |
|--------|-----------|-------------|
| `__init__` | `()` | Initialize window and components |
| `_on_add_files` | `()` | Handle add files action |
| `_on_add_folder` | `()` | Handle add folder action |
| `_on_remove_selected` | `()` | Handle remove action |
| `_on_clear_all` | `()` | Handle clear all action |
| `_sort_files` | `(key: str, reverse: bool)` | Handle sort action |
| `_on_merge_clicked` | `()` | Start merge process |
| `_on_cancel_merge` | `()` | Cancel merge |
| `_on_merge_started` | `()` | Handle merge started signal |
| `_on_merge_progress` | `(current: int, total: int, filename: str)` | Handle progress update |
| `_on_merge_finished` | `(result: MergeResult)` | Handle merge completion |
| `closeEvent` | `(event)` | Handle window close |

**Responsibility:** Main application window, orchestrates all UI components.

---

### 12.4 Utility Modules

#### **file_utils.py**
**File:** `app/utils/file_utils.py`

**Constants:**
| Constant | Value | Description |
|----------|-------|-------------|
| `VALID_EXTENSIONS` | `{".hwp", ".hwpx"}` | Accepted file extensions |

**Functions:**
| Function | Signature | Description |
|----------|-----------|-------------|
| `is_valid_hwp_file` | `(path: str) -> bool` | Check if path has valid extension |
| `filter_valid_files` | `(paths: list[str]) -> list[str]` | Filter to valid HWP/HWPX files |
| `scan_folder_for_hwp_files` | `(folder_path: str, recursive: bool = False) -> list[str]` | Find HWP files in folder |
| `collect_files_from_paths` | `(paths: list[str], recursive: bool = False) -> list[str]` | Collect files from mixed file/folder paths |

---

#### **resource_utils.py**
**File:** `app/utils/resource_utils.py`

**Functions:**
| Function | Signature | Description |
|----------|-----------|-------------|
| `get_resource_path` | `(relative_path: str) -> str` | Get path to bundled or local resource (PyInstaller compatible) |

---

## 13. Project Structure

```
033_hwpx_merger/
├── PRD.md
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── requirements.txt
│
├── templates/
│   └── empty.hwp
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── main_window.py
│   │
│   ├── model/
│   │   ├── __init__.py
│   │   └── file_list_model.py      # FileItem, FileListModel
│   │
│   ├── view/
│   │   ├── __init__.py
│   │   ├── file_list_view.py       # FileListView
│   │   └── file_item_delegate.py   # FileItemDelegate
│   │
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── insert_command.py       # InsertFilesCommand
│   │   ├── move_command.py         # RemoveFilesCommand, ReorderCommand, MoveItemsCommand
│   │   └── sort_command.py         # SortCommand
│   │
│   ├── merge/
│   │   ├── __init__.py
│   │   ├── merge_controller.py     # MergeController
│   │   ├── merge_worker.py         # MergeOptions, MergeResult, MergeWorker
│   │   └── hwp_session.py          # HwpSessionError, HwpSession
│   │
│   └── utils/
│       ├── __init__.py
│       ├── file_utils.py           # File validation and scanning
│       └── resource_utils.py       # PyInstaller resource paths
│
└── tests/
```
