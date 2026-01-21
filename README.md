# HWP/HWPX Document Merge Tool

A Windows application for merging multiple HWP/HWPX documents into a single document.

## Features

### File Management
- Merge multiple `.hwp` and `.hwpx` files into one document
- Drag & drop files from Windows Explorer
- Drag & drop folders to add all HWP/HWPX files within
- Reorder files via drag & drop within the list
- Visual drop indicator when dragging between items
- Sort files by name, path, modified time, created time, or file size
- Visual duplicate file indicators (orange badge for duplicate paths)

### Merge Options
Control how formatting is preserved when merging:
- **Keep character formatting** (font, size, color, etc.)
- **Keep paragraph formatting** (alignment, spacing, indentation)
- **Keep section/page formatting** (page layout, margins, columns)
- **Keep styles** (preserve document styles)

### Folder Scanning
- Add entire folders via "Add Folder" toolbar button
- Toggle "Include subfolders" to scan recursively
- Files sorted alphabetically when added from folder

### Undo/Redo
- Full undo/redo support for all operations
- Insert, remove, move, and sort actions are all undoable
- Multi-item operations undo in one step

### Merge Execution
- Background merge processing with progress updates
- Animated spinner and elapsed time display
- Cancel merge at any time (cooperative cancellation)
- Success dialog with options to open output folder or clear list

## Requirements

- Windows OS
- Python 3.12+
- Hancom Office (HWP) installed
- [uv](https://docs.astral.sh/uv/) package manager

## Installation

### 1. Install uv

```powershell
# Using PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Or download from [uv releases](https://github.com/astral-sh/uv/releases).

### 2. Clone the repository

```bash
git clone <repository-url>
cd 033_hwpx_merger
```

### 3. Install dependencies

```bash
uv sync
```

## Usage

### Run the application

```bash
uv run python -m app.main
```

### How to use

1. Drag and drop `.hwp` or `.hwpx` files into the application window
   - Or use "Add Files" / "Add Folder" from the toolbar
2. Reorder files by dragging them within the list (top to bottom = merge order)
3. Configure merge options (character/paragraph/section/style preservation)
4. Click the "Merge" button to combine all files
5. Choose output location and save the merged document

### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Add files |
| `Ctrl+Shift+O` | Add folder |
| `Delete` | Remove selected files |
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |

## Building with PyInstaller

### 1. Install PyInstaller

```bash
uv add pyinstaller --dev
```

### 2. Build the executable

```bash
uv run pyinstaller --onefile --windowed --name "HWP_Merger" app/main.py
```

### Build options

| Option | Description |
|--------|-------------|
| `--onefile` | Create a single executable file |
| `--windowed` | Hide console window (GUI app) |
| `--icon=icon.ico` | Add custom icon (optional) |
| `--add-data "templates/empty.hwp;templates"` | Include template file |

### Example with all options

```bash
uv run pyinstaller --onefile --windowed --name "HWP_Merger" --icon=assets/icon.ico --add-data "templates/empty.hwp;templates" app/main.py
```

The built executable will be in the `dist/` folder.

## Project Structure

```
033_hwpx_merger/
├── app/
│   ├── main.py                     # Application entry point
│   ├── main_window.py              # Main window UI
│   │
│   ├── model/
│   │   └── file_list_model.py      # FileItem, FileListModel
│   │
│   ├── view/
│   │   ├── file_list_view.py       # Custom list view with drag & drop
│   │   └── file_item_delegate.py   # Custom item rendering
│   │
│   ├── commands/
│   │   ├── insert_command.py       # InsertFilesCommand
│   │   ├── move_command.py         # RemoveFilesCommand, MoveItemsCommand, ReorderCommand
│   │   └── sort_command.py         # SortCommand
│   │
│   ├── merge/
│   │   ├── merge_controller.py     # Merge lifecycle management
│   │   ├── merge_worker.py         # Background merge worker
│   │   └── hwp_session.py          # hwpapi wrapper
│   │
│   └── utils/
│       ├── file_utils.py           # File validation and folder scanning
│       └── resource_utils.py       # PyInstaller resource path handling
│
├── templates/
│   └── empty.hwp                   # Empty template (optional)
│
├── pyproject.toml                  # Project configuration
├── CLAUDE.md                       # Development guidelines
├── PRD.md                          # Product requirements
└── README.md
```

## Development

### Add dependencies

```bash
uv add pyside6 hwpapi
```

### Add development dependencies

```bash
uv add --dev pytest pyinstaller
```

### Run tests

```bash
uv run pytest
```

## Technical Notes

- The first file in the list becomes the base document
- Remaining files are inserted sequentially at the document end
- Merge operations run in a background thread to keep UI responsive
- Original files are never modified; only the output file is created
- Cancellation is cooperative (checked between file insertions)

## License

[Add your license here]
