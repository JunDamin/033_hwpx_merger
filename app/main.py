import sys
from pathlib import Path

# Add project root to path for direct execution
sys.path.insert(0, str(Path(__file__).parent.parent))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from app.main_window import MainWindow
from app.utils.resource_utils import get_resource_path


def main():
    app = QApplication(sys.argv)
    icon_path = get_resource_path("assets/hwp_merger.png")
    if Path(icon_path).is_file():
        app.setWindowIcon(QIcon(icon_path))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
