from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QStyle
from PySide6.QtCore import Qt, QModelIndex, QRect, QSize
from PySide6.QtGui import QPainter, QColor, QPen, QIcon

from app.model.file_list_model import FileItem


class FileItemDelegate(QStyledItemDelegate):
    DUPLICATE_COLOR = QColor(255, 255, 200)  # Light yellow
    DUPLICATE_BADGE_COLOR = QColor(255, 180, 0)  # Orange
    ITEM_HEIGHT = 32
    PADDING = 8
    BADGE_WIDTH = 6

    def __init__(self, parent=None):
        super().__init__(parent)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex):
        painter.save()

        item: FileItem | None = index.data(Qt.UserRole)

        # Background
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        elif item and item.is_duplicate:
            painter.fillRect(option.rect, self.DUPLICATE_COLOR)
        else:
            painter.fillRect(option.rect, option.palette.base())

        # Duplicate indicator badge (left side bar)
        if item and item.is_duplicate:
            badge_rect = QRect(
                option.rect.left(),
                option.rect.top(),
                self.BADGE_WIDTH,
                option.rect.height()
            )
            painter.fillRect(badge_rect, self.DUPLICATE_BADGE_COLOR)

        # Text
        text_rect = QRect(
            option.rect.left() + self.PADDING + self.BADGE_WIDTH,
            option.rect.top(),
            option.rect.width() - self.PADDING * 2 - self.BADGE_WIDTH,
            option.rect.height()
        )

        if option.state & QStyle.State_Selected:
            painter.setPen(option.palette.highlightedText().color())
        else:
            painter.setPen(option.palette.text().color())

        # Draw filename
        filename = index.data(Qt.DisplayRole) or ""
        painter.drawText(
            text_rect,
            Qt.AlignVCenter | Qt.AlignLeft,
            filename
        )

        # Draw path as secondary text (smaller, gray)
        if item:
            path_rect = QRect(
                text_rect.left(),
                text_rect.top() + text_rect.height() // 2,
                text_rect.width(),
                text_rect.height() // 2
            )
            painter.setPen(QColor(128, 128, 128))
            font = painter.font()
            font.setPointSize(font.pointSize() - 2)
            painter.setFont(font)

        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        return QSize(option.rect.width(), self.ITEM_HEIGHT)
