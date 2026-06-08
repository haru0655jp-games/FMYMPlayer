import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from fmymplayer.utils.settings import settings
from fmymplayer.utils.logger import logger
from fmymplayer.ui.main_window import MainWindow


def main():
    api_key_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api_key.txt")
    settings.load_api_keys(api_key_path)

    app = QApplication(sys.argv)
    app.setApplicationName("FMYMPlayer")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("FMYMPlayer")

    app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)

    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    logger.info("FMYMPlayer 1.0.0 起動")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
