from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QToolBar, QPushButton, QFileDialog, QProgressBar,
    QLabel, QMessageBox, QMenu, QStatusBar
)
from PySide6.QtGui import QUndoStack, QAction, QKeySequence
from PySide6.QtCore import Qt

from app.model.file_list_model import FileListModel
from app.view.file_list_view import FileListView
from app.view.file_item_delegate import FileItemDelegate
from app.commands import InsertFilesCommand, RemoveFilesCommand, SortCommand
from app.merge.merge_controller import MergeController
from app.merge.merge_worker import MergeResult
from app.utils.file_utils import filter_valid_files


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HWP Merge Tool")
        self.setMinimumSize(600, 400)
        self.resize(800, 600)

        self._undo_stack = QUndoStack(self)
        self._model = FileListModel()
        self._merge_controller = MergeController(self)

        self._setup_ui()
        self._setup_toolbar()
        self._setup_statusbar()
        self._connect_signals()
        self._update_ui_state()

    def _setup_ui(self):
        central = QWidget()
        layout = QVBoxLayout(central)

        # File list
        self._view = FileListView(self._undo_stack)
        self._view.setModel(self._model)

        # Set custom delegate for file items
        self._delegate = FileItemDelegate(self._view)
        self._view.setItemDelegate(self._delegate)

        layout.addWidget(self._view)

        # Progress area
        progress_layout = QHBoxLayout()

        self._progress_label = QLabel("")
        progress_layout.addWidget(self._progress_label)

        self._progress_bar = QProgressBar()
        self._progress_bar.setVisible(False)
        progress_layout.addWidget(self._progress_bar)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setVisible(False)
        self._cancel_btn.clicked.connect(self._on_cancel_merge)
        progress_layout.addWidget(self._cancel_btn)

        layout.addLayout(progress_layout)

        # Bottom buttons
        btn_layout = QHBoxLayout()

        self._merge_btn = QPushButton("Merge")
        self._merge_btn.setMinimumHeight(40)
        self._merge_btn.clicked.connect(self._on_merge_clicked)
        btn_layout.addWidget(self._merge_btn)

        layout.addLayout(btn_layout)

        self.setCentralWidget(central)

    def _setup_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Add files
        self._add_action = QAction("Add Files", self)
        self._add_action.setShortcut(QKeySequence("Ctrl+O"))
        self._add_action.triggered.connect(self._on_add_files)
        toolbar.addAction(self._add_action)

        # Remove selected
        self._remove_action = QAction("Remove", self)
        self._remove_action.setShortcut(QKeySequence.Delete)
        self._remove_action.triggered.connect(self._on_remove_selected)
        toolbar.addAction(self._remove_action)

        toolbar.addSeparator()

        # Undo
        self._undo_action = self._undo_stack.createUndoAction(self, "Undo")
        self._undo_action.setShortcut(QKeySequence.Undo)
        toolbar.addAction(self._undo_action)

        # Redo
        self._redo_action = self._undo_stack.createRedoAction(self, "Redo")
        self._redo_action.setShortcut(QKeySequence.Redo)
        toolbar.addAction(self._redo_action)

        toolbar.addSeparator()

        # Sort menu
        sort_btn = QPushButton("Sort")
        sort_menu = QMenu(self)

        sort_name_asc = sort_menu.addAction("Name (A-Z)")
        sort_name_asc.triggered.connect(lambda: self._sort_files("name", False))

        sort_name_desc = sort_menu.addAction("Name (Z-A)")
        sort_name_desc.triggered.connect(lambda: self._sort_files("name", True))

        sort_menu.addSeparator()

        sort_modified_asc = sort_menu.addAction("Modified (Oldest)")
        sort_modified_asc.triggered.connect(lambda: self._sort_files("modified", False))

        sort_modified_desc = sort_menu.addAction("Modified (Newest)")
        sort_modified_desc.triggered.connect(lambda: self._sort_files("modified", True))

        sort_menu.addSeparator()

        sort_size_asc = sort_menu.addAction("Size (Smallest)")
        sort_size_asc.triggered.connect(lambda: self._sort_files("size", False))

        sort_size_desc = sort_menu.addAction("Size (Largest)")
        sort_size_desc.triggered.connect(lambda: self._sort_files("size", True))

        sort_btn.setMenu(sort_menu)
        toolbar.addWidget(sort_btn)

        toolbar.addSeparator()

        # Clear all
        self._clear_action = QAction("Clear All", self)
        self._clear_action.triggered.connect(self._on_clear_all)
        toolbar.addAction(self._clear_action)

    def _setup_statusbar(self):
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._update_status_message()

    def _connect_signals(self):
        self._model.rowsInserted.connect(self._update_ui_state)
        self._model.rowsRemoved.connect(self._update_ui_state)
        self._model.modelReset.connect(self._update_ui_state)
        self._view.selectionModel().selectionChanged.connect(self._update_ui_state)

        self._merge_controller.merge_started.connect(self._on_merge_started)
        self._merge_controller.merge_progress.connect(self._on_merge_progress)
        self._merge_controller.merge_finished.connect(self._on_merge_finished)

    def _update_ui_state(self):
        has_files = self._model.rowCount() > 0
        has_selection = len(self._view.selectedIndexes()) > 0
        is_merging = self._merge_controller.is_running

        self._remove_action.setEnabled(has_selection and not is_merging)
        self._clear_action.setEnabled(has_files and not is_merging)
        self._merge_btn.setEnabled(has_files and not is_merging)
        self._add_action.setEnabled(not is_merging)
        self._view.setEnabled(not is_merging)

        self._update_status_message()

    def _update_status_message(self):
        count = self._model.rowCount()
        if count == 0:
            self._statusbar.showMessage("Drag and drop HWP/HWPX files here")
        else:
            self._statusbar.showMessage(f"{count} file(s)")

    def _on_add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select HWP/HWPX Files",
            "",
            "HWP Files (*.hwp *.hwpx);;All Files (*)"
        )

        if files:
            valid_files = filter_valid_files(files)
            if valid_files:
                row = self._model.rowCount()
                cmd = InsertFilesCommand(self._model, row, valid_files)
                self._undo_stack.push(cmd)

    def _on_remove_selected(self):
        item_ids = self._view.get_selected_item_ids()
        if item_ids:
            cmd = RemoveFilesCommand(self._model, item_ids)
            self._undo_stack.push(cmd)

    def _on_clear_all(self):
        reply = QMessageBox.question(
            self,
            "Clear All",
            "Remove all files from the list?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            item_ids = self._model.get_item_ids()
            if item_ids:
                cmd = RemoveFilesCommand(self._model, item_ids)
                self._undo_stack.push(cmd)

    def _sort_files(self, key: str, reverse: bool):
        if self._model.rowCount() < 2:
            return

        cmd = SortCommand(self._model, key, reverse)
        self._undo_stack.push(cmd)

    def _on_merge_clicked(self):
        if self._model.rowCount() == 0:
            return

        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Merged Document",
            "",
            "HWP Files (*.hwp);;HWPX Files (*.hwpx);;All Files (*)"
        )

        if not output_path:
            return

        # Ensure proper extension
        path = Path(output_path)
        if path.suffix.lower() not in (".hwp", ".hwpx"):
            output_path = str(path.with_suffix(".hwp"))

        file_paths = self._model.get_paths()
        self._merge_controller.start_merge(file_paths, output_path)

    def _on_cancel_merge(self):
        self._merge_controller.cancel()

    def _on_merge_started(self):
        self._progress_bar.setVisible(True)
        self._progress_bar.setValue(0)
        self._cancel_btn.setVisible(True)
        self._progress_label.setText("Starting merge...")
        self._update_ui_state()

    def _on_merge_progress(self, current: int, total: int, filename: str):
        self._progress_bar.setMaximum(total)
        self._progress_bar.setValue(current)
        name = Path(filename).name
        self._progress_label.setText(f"Merging {current}/{total}: {name}")

    def _on_merge_finished(self, result: MergeResult):
        self._progress_bar.setVisible(False)
        self._cancel_btn.setVisible(False)
        self._progress_label.setText("")
        self._update_ui_state()

        if result.success:
            QMessageBox.information(
                self,
                "Merge Complete",
                f"Successfully merged {result.files_merged} files.\n\nSaved to:\n{result.output_path}"
            )
        else:
            error_msg = result.error_message or "Unknown error"
            if result.failed_file:
                error_msg += f"\n\nFailed file: {result.failed_file}"
            if result.files_merged > 0:
                error_msg += f"\n\n{result.files_merged} file(s) were merged before the error."

            QMessageBox.critical(
                self,
                "Merge Failed",
                error_msg
            )

    def closeEvent(self, event):
        if self._merge_controller.is_running:
            reply = QMessageBox.question(
                self,
                "Merge in Progress",
                "A merge is currently in progress. Cancel and exit?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                self._merge_controller.cancel()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
