from PySide6.QtGui import QUndoCommand

from app.model.file_list_model import FileListModel, FileItem


class RemoveFilesCommand(QUndoCommand):
    def __init__(self, model: FileListModel, item_ids: list[str]):
        super().__init__("Remove Files")
        self._model = model
        self._item_ids = item_ids
        self._removed_items: list[tuple[int, FileItem]] = []

    def redo(self):
        self._removed_items = self._model.remove_items_by_ids(self._item_ids)

    def undo(self):
        if self._removed_items:
            self._model.restore_items(self._removed_items)


class ReorderCommand(QUndoCommand):
    def __init__(self, model: FileListModel, old_order: list[str], new_order: list[str]):
        super().__init__("Reorder Files")
        self._model = model
        self._old_order = old_order
        self._new_order = new_order

    def redo(self):
        self._model.reorder_by_ids(self._new_order)

    def undo(self):
        self._model.reorder_by_ids(self._old_order)


class MoveItemsCommand(QUndoCommand):
    def __init__(self, model: FileListModel, item_ids: list[str], target_row: int):
        super().__init__("Move Files")
        self._model = model
        self._item_ids = item_ids
        self._target_row = target_row
        self._old_order: list[str] = []

    def redo(self):
        self._old_order = self._model.get_item_ids()
        self._model.move_items(self._item_ids, self._target_row)

    def undo(self):
        self._model.reorder_by_ids(self._old_order)
