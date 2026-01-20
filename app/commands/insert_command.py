from PySide6.QtGui import QUndoCommand

from app.model.file_list_model import FileListModel, FileItem


class InsertFilesCommand(QUndoCommand):
    def __init__(self, model: FileListModel, row: int, paths: list[str]):
        super().__init__("Insert Files")
        self._model = model
        self._row = row
        self._paths = paths
        self._inserted_items: list[FileItem] = []

    def redo(self):
        self._inserted_items = self._model.insert_items(self._row, self._paths)

    def undo(self):
        if self._inserted_items:
            item_ids = [item.id for item in self._inserted_items]
            self._model.remove_items_by_ids(item_ids)
