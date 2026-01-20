from PySide6.QtGui import QUndoCommand

from app.model.file_list_model import FileListModel


class SortCommand(QUndoCommand):
    def __init__(self, model: FileListModel, key: str, reverse: bool = False):
        super().__init__(f"Sort by {key}")
        self._model = model
        self._key = key
        self._reverse = reverse
        self._old_order: list[str] = []

    def redo(self):
        self._old_order = self._model.get_item_ids()
        self._model.sort_items(self._key, self._reverse)

    def undo(self):
        self._model.reorder_by_ids(self._old_order)
