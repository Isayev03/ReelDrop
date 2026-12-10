import sys

from PySide6.QtWidgets import QApplication

from reeldrop.config import (
    APP_NAME,
    APP_VERSION,
)

from reeldrop.ui.window import MainWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("ReelDrop")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())