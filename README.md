# HWP/HWPX Document Merge Tool

A Windows application for merging multiple HWP/HWPX documents into a single document.

## Features

- Merge multiple `.hwp` and `.hwpx` files into one document
- Drag & drop files from Windows Explorer
- Reorder files via drag & drop within the list
- Undo/Redo support for all operations
- Sort files by name, path, modified time, etc.
- Visual duplicate file indicators
- Background merge processing with progress updates
- Preserves original document section structure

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
2. Reorder files by dragging them within the list (top to bottom = merge order)
3. Click the merge button to combine all files
4. Save the merged document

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
| `--add-data "empty.hwp;."` | Include template file |

### Example with all options

```bash
uv run pyinstaller --onefile --windowed --name "HWP_Merger" --icon=assets/icon.ico --add-data "templates/empty.hwp;templates" app/main.py
```

The built executable will be in the `dist/` folder.

## Project Structure

```
033_hwpx_merger/
├── app/
│   ├── main.py              # Application entry point
│   ├── main_window.py       # Main window UI
│   ├── model/
│   │   └── file_list_model.py   # File list data model
│   └── view/
│       └── file_list_view.py    # Custom list view with drag & drop
├── templates/
│   └── empty.hwp            # Empty template for merge base
├── pyproject.toml           # Project configuration
├── CLAUDE.md                # Development guidelines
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

- Merging starts from an empty template document to ensure original files are never modified
- Files are inserted sequentially using the `APPEND_TO_END` strategy
- Section structure from original documents is preserved
- Merge operations run in a background thread to keep UI responsive

## License

[Add your license here]
