from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout
from PySide6.QtGui import QUndoStack

from app.model.file_list_model import FileListModel
from app.view.file_list_view import FileListView

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HWP Merge Tool")

        self.undo_stack = QUndoStack(self)
        self.model = FileListModel()
        self.view = FileListView(self.undo_stack)
        self.view.setModel(self.model)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.view)
        self.setCentralWidget(central)
