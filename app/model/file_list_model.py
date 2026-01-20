from PySide6.QtCore import QAbstractListModel, Qt, QModelIndex, QMimeData, Signal
from PySide6.QtGui import QColor
from uuid import uuid4
from pathlib import Path
import os


class FileItem:
    def __init__(self, path: str):
        self.id = str(uuid4())
        self.path = os.path.normpath(os.path.abspath(path))
        self.name = Path(path).name
        self.is_duplicate = False


class FileListModel(QAbstractListModel):
    MIME_TYPE = "application/x-hwpmerger-items"

    duplicates_changed = Signal()

    def __init__(self):
        super().__init__()
        self._items: list[FileItem] = []

    @property
    def items(self) -> list[FileItem]:
        return self._items

    def rowCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._items)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or index.row() >= len(self._items):
            return None

        item = self._items[index.row()]

        if role == Qt.DisplayRole:
            return item.name

        if role == Qt.ToolTipRole:
            return item.path

        if role == Qt.UserRole:
            return item

        if role == Qt.BackgroundRole:
            if item.is_duplicate:
                return QColor(255, 255, 200)  # Light yellow for duplicates

        return None

    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        default_flags = super().flags(index)
        if index.isValid():
            return default_flags | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled
        return default_flags | Qt.ItemIsDropEnabled

    def supportedDropActions(self) -> Qt.DropActions:
        return Qt.MoveAction | Qt.CopyAction

    def mimeTypes(self) -> list[str]:
        return [self.MIME_TYPE, "text/uri-list"]

    def mimeData(self, indexes: list[QModelIndex]) -> QMimeData:
        mime_data = QMimeData()
        item_ids = [self._items[idx.row()].id for idx in indexes if idx.isValid()]
        mime_data.setData(self.MIME_TYPE, ",".join(item_ids).encode())
        return mime_data

    def get_item_ids(self) -> list[str]:
        return [item.id for item in self._items]

    def get_paths(self) -> list[str]:
        return [item.path for item in self._items]

    def insert_items(self, row: int, paths: list[str]) -> list[FileItem]:
        if not paths:
            return []

        new_items = [FileItem(p) for p in paths]
        row = max(0, min(row, len(self._items)))

        self.beginInsertRows(QModelIndex(), row, row + len(new_items) - 1)
        self._items[row:row] = new_items
        self.endInsertRows()

        self._update_duplicates()
        return new_items

    def remove_items_by_ids(self, item_ids: list[str]) -> list[tuple[int, FileItem]]:
        removed = []
        id_set = set(item_ids)

        rows_to_remove = []
        for row, item in enumerate(self._items):
            if item.id in id_set:
                rows_to_remove.append((row, item))

        for row, item in reversed(rows_to_remove):
            self.beginRemoveRows(QModelIndex(), row, row)
            self._items.pop(row)
            self.endRemoveRows()
            removed.append((row, item))

        removed.reverse()
        self._update_duplicates()
        return removed

    def restore_items(self, items_with_rows: list[tuple[int, FileItem]]):
        for row, item in items_with_rows:
            row = max(0, min(row, len(self._items)))
            self.beginInsertRows(QModelIndex(), row, row)
            self._items.insert(row, item)
            self.endInsertRows()

        self._update_duplicates()

    def reorder_by_ids(self, new_order: list[str]):
        id_to_item = {item.id: item for item in self._items}
        new_items = []
        for item_id in new_order:
            if item_id in id_to_item:
                new_items.append(id_to_item[item_id])

        self.beginResetModel()
        self._items = new_items
        self.endResetModel()

    def move_items(self, item_ids: list[str], target_row: int) -> bool:
        if not item_ids:
            return False

        id_set = set(item_ids)
        moving_items = []
        remaining_items = []

        for item in self._items:
            if item.id in id_set:
                moving_items.append(item)
            else:
                remaining_items.append(item)

        if not moving_items:
            return False

        insert_pos = 0
        count = 0
        for i, item in enumerate(self._items):
            if item.id not in id_set:
                count += 1
            if count >= target_row or i >= target_row:
                insert_pos = count
                break
        else:
            insert_pos = len(remaining_items)

        new_items = remaining_items[:insert_pos] + moving_items + remaining_items[insert_pos:]

        self.beginResetModel()
        self._items = new_items
        self.endResetModel()

        return True

    def sort_items(self, key: str, reverse: bool = False):
        if key == "name":
            self._items.sort(key=lambda x: x.name.lower(), reverse=reverse)
        elif key == "path":
            self._items.sort(key=lambda x: x.path.lower(), reverse=reverse)
        elif key == "modified":
            self._items.sort(
                key=lambda x: os.path.getmtime(x.path) if os.path.exists(x.path) else 0,
                reverse=reverse
            )
        elif key == "created":
            self._items.sort(
                key=lambda x: os.path.getctime(x.path) if os.path.exists(x.path) else 0,
                reverse=reverse
            )
        elif key == "size":
            self._items.sort(
                key=lambda x: os.path.getsize(x.path) if os.path.exists(x.path) else 0,
                reverse=reverse
            )

        self.beginResetModel()
        self.endResetModel()

    def _update_duplicates(self):
        path_counts: dict[str, int] = {}
        for item in self._items:
            path_counts[item.path] = path_counts.get(item.path, 0) + 1

        changed = False
        for item in self._items:
            is_dup = path_counts[item.path] > 1
            if item.is_duplicate != is_dup:
                item.is_duplicate = is_dup
                changed = True

        if changed:
            self.duplicates_changed.emit()
            top_left = self.index(0)
            bottom_right = self.index(len(self._items) - 1)
            self.dataChanged.emit(top_left, bottom_right, [Qt.BackgroundRole])

    def clear(self):
        if not self._items:
            return
        self.beginResetModel()
        self._items.clear()
        self.endResetModel()
