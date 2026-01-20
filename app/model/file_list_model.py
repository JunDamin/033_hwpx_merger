from PySide6.QtCore import QAbstractListModel, Qt, QModelIndex
from uuid import uuid4

class FileItem:
    def __init__(self, path: str):
        self.id = str(uuid4())
        self.path = path
        self.name = path.split("\\")[-1]
        self.is_duplicate = False

class FileListModel(QAbstractListModel):
    def __init__(self):
        super().__init__()
        self.items: list[FileItem] = []

    def rowCount(self, parent=QModelIndex()):
        return len(self.items)

    def data(self, index, role):
        if not index.isValid():
            return None

        item = self.items[index.row()]

        if role == Qt.DisplayRole:
            return item.name

        if role == Qt.UserRole:
            return item

        return None

    def insert_items(self, row: int, new_items: list[FileItem]):
        self.beginInsertRows(QModelIndex(), row, row + len(new_items) - 1)
        self.items[row:row] = new_items
        self.endInsertRows()
