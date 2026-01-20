from PySide6.QtWidgets import QListView, QAbstractItemView
from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QPainter, QPen, QDragEnterEvent, QDragMoveEvent, QDropEvent, QUndoStack

from pathlib import Path

from app.model.file_list_model import FileListModel
from app.commands import InsertFilesCommand, MoveItemsCommand
from app.utils.file_utils import collect_files_from_paths


class FileListView(QListView):
    files_dropped = Signal(list)

    def __init__(self, undo_stack: QUndoStack, parent=None):
        super().__init__(parent)
        self._undo_stack = undo_stack

        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setDropIndicatorShown(False)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)

        self._drop_row: int | None = None
        self._is_internal_drag = False
        self._recursive_folder_scan = False

    def set_recursive_folder_scan(self, enabled: bool):
        """Set whether to scan subfolders when adding folders."""
        self._recursive_folder_scan = enabled

    def model(self) -> FileListModel:
        return super().model()

    def dragEnterEvent(self, event: QDragEnterEvent):
        mime = event.mimeData()

        if mime.hasFormat(FileListModel.MIME_TYPE):
            self._is_internal_drag = True
            event.acceptProposedAction()
        elif mime.hasUrls():
            urls = mime.urls()
            paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
            # Accept if any path is a folder or valid HWP file
            has_valid = any(
                Path(p).is_dir() or Path(p).suffix.lower() in (".hwp", ".hwpx")
                for p in paths
            )
            if has_valid:
                self._is_internal_drag = False
                event.acceptProposedAction()
            else:
                event.ignore()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent):
        self._drop_row = self._compute_drop_row(event.position().toPoint())
        self.viewport().update()
        event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._drop_row = None
        self.viewport().update()
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent):
        if self._drop_row is None:
            event.ignore()
            return

        mime = event.mimeData()
        target_row = self._drop_row

        # Reset state first to prevent double processing
        self._drop_row = None
        drop_handled = False

        if self._is_internal_drag and mime.hasFormat(FileListModel.MIME_TYPE):
            data = bytes(mime.data(FileListModel.MIME_TYPE)).decode()
            item_ids = data.split(",") if data else []

            if item_ids:
                cmd = MoveItemsCommand(self.model(), item_ids, target_row)
                self._undo_stack.push(cmd)

            drop_handled = True

        elif mime.hasUrls():
            urls = mime.urls()
            paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
            valid_paths = collect_files_from_paths(paths, self._recursive_folder_scan)

            if valid_paths:
                cmd = InsertFilesCommand(self.model(), target_row, valid_paths)
                self._undo_stack.push(cmd)
                self.files_dropped.emit(valid_paths)

            drop_handled = True

        if drop_handled:
            event.accept()
        else:
            event.ignore()

        self._is_internal_drag = False
        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)

        if self._drop_row is None:
            return

        painter = QPainter(self.viewport())
        pen = QPen(Qt.blue, 2)
        painter.setPen(pen)

        row_count = self.model().rowCount() if self.model() else 0

        if row_count == 0:
            y = 2
            rect = self.viewport().rect()
        elif self._drop_row < row_count:
            index = self.model().index(self._drop_row)
            rect = self.visualRect(index)
            y = rect.top()
        else:
            last_index = self.model().index(row_count - 1)
            rect = self.visualRect(last_index)
            y = rect.bottom() + 1

        painter.drawLine(0, y, self.viewport().width(), y)

    def _compute_drop_row(self, pos: QPoint) -> int:
        index = self.indexAt(pos)

        if not index.isValid():
            return self.model().rowCount() if self.model() else 0

        rect = self.visualRect(index)
        if pos.y() < rect.center().y():
            return index.row()
        else:
            return index.row() + 1

    def get_selected_item_ids(self) -> list[str]:
        ids = []
        for index in self.selectedIndexes():
            item = self.model().data(index, Qt.UserRole)
            if item:
                ids.append(item.id)
        return ids
