from PySide6.QtWidgets import QListView
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QPainter, QPen

class FileListView(QListView):
    def __init__(self, undo_stack, parent=None):
        super().__init__(parent)
        self.undo_stack = undo_stack

        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDropIndicatorShown(False)

        self._drop_row = None

    def dragMoveEvent(self, event):
        self._drop_row = self.compute_drop_row(event.position().toPoint())
        self.viewport().update()
        event.accept()

    def dropEvent(self, event):
        # 실제 insert / move command는 여기서 실행
        self._drop_row = None
        self.viewport().update()
        event.accept()

    def paintEvent(self, event):
        super().paintEvent(event)

        if self._drop_row is None:
            return

        painter = QPainter(self.viewport())
        pen = QPen(Qt.blue, 2)
        painter.setPen(pen)

        if self._drop_row < self.model().rowCount():
            index = self.model().index(self._drop_row)
            rect = self.visualRect(index)
            y = rect.top()
        else:
            rect = self.viewport().rect()
            y = rect.bottom() - 2

        painter.drawLine(rect.left(), y, rect.right(), y)

    def compute_drop_row(self, pos: QPoint) -> int:
        index = self.indexAt(pos)

        if not index.isValid():
            return self.model().rowCount()

        rect = self.visualRect(index)
        if pos.y() < rect.center().y():
            return index.row()
        else:
            return index.row() + 1
