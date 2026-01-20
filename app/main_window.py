import time
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QToolBar, QPushButton, QFileDialog, QProgressBar,
    QLabel, QMessageBox, QMenu, QStatusBar, QCheckBox,
    QGroupBox
)
from PySide6.QtGui import QUndoStack, QAction, QKeySequence, QDesktopServices
from PySide6.QtCore import Qt, QTimer, QUrl

from app.model.file_list_model import FileListModel
from app.view.file_list_view import FileListView
from app.view.file_item_delegate import FileItemDelegate
from app.commands import InsertFilesCommand, RemoveFilesCommand, SortCommand
from app.merge.merge_controller import MergeController
from app.merge.merge_worker import MergeResult, MergeOptions
from app.utils.file_utils import filter_valid_files, scan_folder_for_hwp_files


class MainWindow(QMainWindow):
    SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def __init__(self):
        super().__init__()
        self.setWindowTitle("HWP Merge Tool")
        self.setMinimumSize(600, 400)
        self.resize(800, 600)

        self._undo_stack = QUndoStack(self)
        self._model = FileListModel()
        self._merge_controller = MergeController(self)

        # Timer for spinner and elapsed time
        self._spinner_index = 0
        self._merge_start_time = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_spinner)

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
        progress_layout = QVBoxLayout()

        # Progress bar row
        progress_bar_layout = QHBoxLayout()

        # Spinner label
        self._spinner_label = QLabel("")
        self._spinner_label.setFixedWidth(20)
        self._spinner_label.setVisible(False)
        progress_bar_layout.addWidget(self._spinner_label)

        # Progress bar
        self._progress_bar = QProgressBar()
        self._progress_bar.setVisible(False)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat("%v / %m")
        progress_bar_layout.addWidget(self._progress_bar)

        # Elapsed time label
        self._time_label = QLabel("")
        self._time_label.setVisible(False)
        self._time_label.setMinimumWidth(80)
        progress_bar_layout.addWidget(self._time_label)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setVisible(False)
        self._cancel_btn.clicked.connect(self._on_cancel_merge)
        progress_bar_layout.addWidget(self._cancel_btn)

        progress_layout.addLayout(progress_bar_layout)

        # Progress info (current file name)
        self._progress_label = QLabel("")
        self._progress_label.setVisible(False)
        progress_layout.addWidget(self._progress_label)

        layout.addLayout(progress_layout)

        # Merge options
        options_group = QGroupBox("Merge Options")
        options_layout = QHBoxLayout(options_group)

        self._chk_charshape = QCheckBox("글자 모양 유지")
        self._chk_charshape.setChecked(False)
        self._chk_charshape.setToolTip("Preserve character formatting (font, size, color, etc.)")
        options_layout.addWidget(self._chk_charshape)

        self._chk_parashape = QCheckBox("문단 모양 유지")
        self._chk_parashape.setChecked(False)
        self._chk_parashape.setToolTip("Preserve paragraph formatting (alignment, spacing, etc.)")
        options_layout.addWidget(self._chk_parashape)

        self._chk_section = QCheckBox("쪽 모양 유지")
        self._chk_section.setChecked(False)
        self._chk_section.setToolTip("Preserve section structure (page layout, columns, etc.)")
        options_layout.addWidget(self._chk_section)

        self._chk_style = QCheckBox("스타일 유지")
        self._chk_style.setChecked(False)
        self._chk_style.setToolTip("Preserve document styles")
        options_layout.addWidget(self._chk_style)

        options_layout.addStretch()
        layout.addWidget(options_group)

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

        # Add folder
        self._add_folder_action = QAction("Add Folder", self)
        self._add_folder_action.setShortcut(QKeySequence("Ctrl+Shift+O"))
        self._add_folder_action.triggered.connect(self._on_add_folder)
        toolbar.addAction(self._add_folder_action)

        # Include subfolders checkbox
        self._chk_subfolders = QCheckBox("하위 폴더 포함")
        self._chk_subfolders.setChecked(False)
        self._chk_subfolders.setToolTip("Include files from subfolders when adding a folder")
        self._chk_subfolders.toggled.connect(self._on_subfolder_option_changed)
        toolbar.addWidget(self._chk_subfolders)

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
        self._add_folder_action.setEnabled(not is_merging)
        self._view.setEnabled(not is_merging)

        self._update_status_message()

    def _update_status_message(self):
        count = self._model.rowCount()
        if count == 0:
            self._statusbar.showMessage("Drag and drop HWP/HWPX files here")
        else:
            self._statusbar.showMessage(f"{count} file(s)")

    def _format_elapsed_time(self, seconds: float) -> str:
        """Format elapsed time as MM:SS or HH:MM:SS."""
        seconds = int(seconds)
        if seconds < 3600:
            return f"{seconds // 60:02d}:{seconds % 60:02d}"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def _update_spinner(self):
        """Update spinner animation and elapsed time."""
        self._spinner_index = (self._spinner_index + 1) % len(self.SPINNER_FRAMES)
        self._spinner_label.setText(self.SPINNER_FRAMES[self._spinner_index])

        elapsed = time.time() - self._merge_start_time
        self._time_label.setText(f"Elapsed: {self._format_elapsed_time(elapsed)}")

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

    def _on_add_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder",
            "",
            QFileDialog.ShowDirsOnly
        )

        if folder:
            recursive = self._chk_subfolders.isChecked()
            file_paths = scan_folder_for_hwp_files(folder, recursive)

            if file_paths:
                row = self._model.rowCount()
                cmd = InsertFilesCommand(self._model, row, file_paths)
                self._undo_stack.push(cmd)

                self._statusbar.showMessage(f"Added {len(file_paths)} file(s) from folder")
            else:
                QMessageBox.information(
                    self,
                    "No Files Found",
                    "No HWP/HWPX files found in the selected folder."
                )

    def _on_subfolder_option_changed(self):
        """Update the view's recursive folder scan setting."""
        self._view.set_recursive_folder_scan(self._chk_subfolders.isChecked())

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
            "병합본",
            "HWPX Files (*.hwpx);;HWP Files (*.hwp);;All Files (*)"
        )

        if not output_path:
            return

        # Ensure proper extension
        path = Path(output_path)
        if path.suffix.lower() not in (".hwp", ".hwpx"):
            output_path = str(path.with_suffix(".hwpx"))

        # Get merge options from checkboxes
        options = MergeOptions(
            keep_charshape=self._chk_charshape.isChecked(),
            keep_parashape=self._chk_parashape.isChecked(),
            keep_section=self._chk_section.isChecked(),
            keep_style=self._chk_style.isChecked(),
        )

        file_paths = self._model.get_paths()
        self._merge_controller.start_merge(file_paths, output_path, options)

    def _on_cancel_merge(self):
        self._merge_controller.cancel()

    def _on_merge_started(self):
        self._spinner_label.setVisible(True)
        self._progress_bar.setVisible(True)
        self._progress_bar.setValue(0)
        self._time_label.setVisible(True)
        self._cancel_btn.setVisible(True)
        self._progress_label.setVisible(True)
        self._progress_label.setText("Starting merge...")

        # Start timer for spinner and elapsed time
        self._merge_start_time = time.time()
        self._spinner_index = 0
        self._timer.start(100)  # Update every 100ms

        self._update_ui_state()

    def _on_merge_progress(self, current: int, total: int, filename: str):
        self._progress_bar.setMaximum(total)
        self._progress_bar.setValue(current)
        name = Path(filename).name
        self._progress_label.setText(f"Merging: {name}")

    def _on_merge_finished(self, result: MergeResult):
        # Stop timer
        self._timer.stop()

        # Calculate total elapsed time
        elapsed = time.time() - self._merge_start_time
        elapsed_str = self._format_elapsed_time(elapsed)

        self._spinner_label.setVisible(False)
        self._progress_bar.setVisible(False)
        self._time_label.setVisible(False)
        self._cancel_btn.setVisible(False)
        self._progress_label.setVisible(False)
        self._progress_label.setText("")
        self._update_ui_state()

        if result.success:
            self._show_success_dialog(result, elapsed_str)
        else:
            error_msg = result.error_message or "Unknown error"
            if result.failed_file:
                error_msg += f"\n\nFailed file: {result.failed_file}"
            if result.files_merged > 0:
                error_msg += f"\n\n{result.files_merged} file(s) were merged before the error."
            error_msg += f"\n\nTime: {elapsed_str}"

            QMessageBox.critical(
                self,
                "Merge Failed",
                error_msg
            )

    def _show_success_dialog(self, result: MergeResult, elapsed_str: str):
        """Show success dialog with options to open folder and clear list."""
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Merge Complete")
        msg_box.setIcon(QMessageBox.Information)
        msg_box.setText(
            f"Successfully merged {result.files_merged} files.\n\n"
            f"Time: {elapsed_str}\n\n"
            f"Saved to:\n{result.output_path}"
        )

        # Add custom buttons
        open_folder_btn = msg_box.addButton("Open Folder", QMessageBox.ActionRole)
        clear_list_btn = msg_box.addButton("Clear List", QMessageBox.ActionRole)
        close_btn = msg_box.addButton("Close", QMessageBox.RejectRole)

        msg_box.exec()

        clicked = msg_box.clickedButton()

        if clicked == open_folder_btn:
            # Open the folder containing the output file
            folder_path = Path(result.output_path).parent
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder_path)))
            # Ask if user wants to clear the list
            self._ask_clear_list()

        elif clicked == clear_list_btn:
            # Clear the file list
            self._clear_list_without_confirm()

    def _ask_clear_list(self):
        """Ask user if they want to clear the list for next merge."""
        reply = QMessageBox.question(
            self,
            "Clear List",
            "Clear the file list for next merge?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if reply == QMessageBox.Yes:
            self._clear_list_without_confirm()

    def _clear_list_without_confirm(self):
        """Clear the file list without confirmation."""
        self._model.clear()
        self._undo_stack.clear()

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
