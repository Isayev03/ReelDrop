import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import pytest

from PySide6.QtWidgets import QApplication

from reeldrop.storage.database import Database
from reeldrop.ui.window import MainWindow


@pytest.fixture(scope="module")
def app():
    return (
        QApplication.instance()
        or QApplication([])
    )


@pytest.fixture
def window(app, tmp_path):
    db = Database(
        tmp_path / "test.db"
    )

    instance = MainWindow(database=db)

    yield instance

    instance.close()
    app.processEvents()


def test_window_opens(window):
    assert "ReelDrop" in window.windowTitle()
    assert window.pages.count() == 7


def test_invalid_link(window):
    window.url_input.setText(
        "https://example.com/"
    )

    window.start_analysis()

    assert "Instagram" in (
        window.status_label.text()
    )

    assert window.worker is None


def test_download_permission(window):
    assert not window.download_button.isEnabled()

    window.permission.setChecked(True)

    assert window.bulk_button.isEnabled()


def test_navigation(window):
    for index in range(7):
        window.show_page(index)

        assert window.pages.currentIndex() == index

        assert window.nav_buttons[index].isChecked()


def test_theme(window):
    window.settings["theme"] = "OLED"

    window.apply_theme()

    assert "#000000" in window.styleSheet()

    window.settings["theme"] = "Light"

    window.apply_theme()

    assert "#F4F5F9" in window.styleSheet()


def test_queue(window, tmp_path):
    window.settings["auto_queue"] = False

    job = window.new_job(
        "https://www.instagram.com/reel/abc/",
        folder=str(tmp_path)
    )

    window.jobs.append(job)

    window.render_queue()

    assert window.queue_table.rowCount() == 1

    window.queue_table.selectRow(0)

    window.pause_selected()

    assert job["status"] == "Fasilədə"

    window.cancel_selected()

    assert job["status"] == "Ləğv edildi"