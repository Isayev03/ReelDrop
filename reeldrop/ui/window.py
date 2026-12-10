import shutil
import sys
import uuid
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    QUrl,
    QTimer,
    QPropertyAnimation,
    QEasingCurve,
)

from PySide6.QtGui import (
    QPixmap,
    QIcon,
    QDesktopServices,
)

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QComboBox,
    QCheckBox,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QStackedWidget,
    QScrollArea,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QGraphicsOpacityEffect,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QSystemTrayIcon,
)

from reeldrop.config import (
    APP_NAME,
    APP_VERSION,
    APP_SLOGAN,
    RESOURCE_ROOT,
    DEFAULTS,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
)

from reeldrop.core.urls import (
    normalize_instagram_url,
    is_valid_instagram_url,
)

from reeldrop.core.files import (
    safe_filename,
    human_size,
    format_time,
)

from reeldrop.storage.database import Database

from reeldrop.services.worker import Worker

from reeldrop.services.engine import (
    analyze_media,
    download_media,
    run_command,
    tool_path,
)

from reeldrop.services.updater import (
    install_engine,
    restore_engine,
    engine_path,
)

from reeldrop.ui.player import MediaPlayer
from reeldrop.ui.theme import stylesheet


def label(text, name=""):
    widget = QLabel(text)

    widget.setTextFormat(
        Qt.TextFormat.PlainText
    )

    if name:
        widget.setObjectName(name)

    widget.setWordWrap(True)

    return widget


def button(text, callback, name=""):
    widget = QPushButton(text)

    if name:
        widget.setObjectName(name)

    widget.setCursor(
        Qt.CursorShape.PointingHandCursor
    )

    widget.clicked.connect(callback)

    return widget


def panel():
    widget = QFrame()
    widget.setObjectName("panel")

    layout = QVBoxLayout(widget)

    layout.setContentsMargins(
        18, 18, 18, 18
    )

    layout.setSpacing(12)

    return widget, layout


def combo(items):
    widget = QComboBox()

    for item in items:
        widget.addItem(str(item))

    return widget


def table(headers):
    widget = QTableWidget(
        0,
        len(headers)
    )

    widget.setHorizontalHeaderLabels(headers)

    widget.setEditTriggers(
        QAbstractItemView.EditTrigger.NoEditTriggers
    )

    widget.setSelectionBehavior(
        QAbstractItemView.SelectionBehavior.SelectRows
    )

    widget.setSelectionMode(
        QAbstractItemView.SelectionMode.SingleSelection
    )

    widget.setAlternatingRowColors(True)

    widget.verticalHeader().hide()

    widget.verticalHeader().setDefaultSectionSize(42)

    widget.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )

    return widget


class MainWindow(QMainWindow):
    def __init__(self, database=None):
        super().__init__()

        self.db = database or Database()
        self.settings = self.db.get_settings()

        self.worker = None
        self.task_success = None
        self.task_failure = None
        self.task_cancelled = None

        self.analysis = None
        self.jobs = []
        self.current_job = None
        self.queue_active = False

        self.cancel_reason = "Ləğv edildi"
        self.pending_close = False

        self.last_clipboard = ""
        self.last_path = ""

        self.records_views = []
        self.nav_buttons = []

        self.logo_path = (
            RESOURCE_ROOT
            / "assets"
            / "logo"
            / "reeldrop.svg"
        )

        self.app_icon = QIcon(
            str(self.logo_path)
        )

        self.setWindowTitle(
            f"{APP_NAME} — {APP_VERSION}"
        )

        self.setWindowIcon(self.app_icon)

        self.resize(
            WINDOW_WIDTH,
            WINDOW_HEIGHT
        )

        self.setMinimumSize(960, 680)

        self.build_ui()
        self.apply_theme()

        self.refresh_records()
        self.render_queue()
        self.refresh_actions()

        self.tray = QSystemTrayIcon(
            self.app_icon,
            self
        )

        self.tray.setToolTip(APP_NAME)

        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

        self.clipboard = QApplication.clipboard()

        self.clipboard.dataChanged.connect(
            self.clipboard_changed
        )

    def build_ui(self):
        root = QWidget()

        self.setCentralWidget(root)

        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)

        navigation = QVBoxLayout(sidebar)

        navigation.setContentsMargins(
            16, 24, 16, 20
        )

        navigation.setSpacing(8)

        logo_row = QHBoxLayout()

        logo = QLabel()

        logo.setPixmap(
            self.app_icon.pixmap(38, 38)
        )

        logo_row.addWidget(logo)
        logo_row.addWidget(label(APP_NAME, "brand"))

        navigation.addLayout(logo_row)

        navigation.addWidget(
            label(APP_SLOGAN, "muted")
        )

        navigation.addSpacing(22)

        navigation.addWidget(
            label("ƏSAS MENYU", "muted")
        )

        names = [
            "⌂   Ana səhifə",
            "☷   Endirmə növbəsi",
            "◷   Tarixçə",
            "▷   Media kitabxanası",
            "⚙   Parametrlər",
            "↻   Yeniləmələr",
            "ⓘ   Proqram haqqında",
        ]

        for index, name in enumerate(names):
            item = button(
                name,
                lambda checked=False, i=index:
                    self.show_page(i),
                "nav",
            )

            item.setCheckable(True)

            self.nav_buttons.append(item)

            navigation.addWidget(item)

        navigation.addStretch()

        navigation.addWidget(
            label(
                f"●  {APP_VERSION}",
                "muted"
            )
        )

        layout.addWidget(sidebar)

        content = QWidget()

        area = QVBoxLayout(content)

        area.setContentsMargins(
            24, 20, 24, 18
        )

        area.setSpacing(12)

        self.pages = QStackedWidget()

        for page in (
            self.build_home(),
            self.build_queue(),
            self.build_records(False),
            self.build_records(True),
            self.build_settings(),
            self.build_updates(),
            self.build_about(),
        ):
            self.pages.addWidget(page)

        area.addWidget(self.pages, 1)

        self.toast = label("", "toast")
        self.toast.hide()

        area.addWidget(self.toast)

        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)

        self.toast_timer.timeout.connect(
            self.toast.hide
        )

        status_panel, status_layout = panel()

        self.status_label = label("Hazırdır")

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)

        self.progress_text = label(
            "Endirmə: —     Sürət: —     ETA: —",
            "muted"
        )

        status_layout.addWidget(self.status_label)
        status_layout.addWidget(self.progress)
        status_layout.addWidget(self.progress_text)

        area.addWidget(status_panel)

        layout.addWidget(content, 1)

        self.progress_animation = QPropertyAnimation(
            self.progress,
            b"value",
            self
        )

        self.progress_animation.setDuration(160)

        self.show_page(0)

    def page(self, heading, description):
        widget = QWidget()

        layout = QVBoxLayout(widget)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        layout.addWidget(
            label(heading, "heading")
        )

        layout.addWidget(
            label(description, "muted")
        )

        return widget, layout

    def show_page(self, index):
        self.pages.setCurrentIndex(index)

        for number, item in enumerate(
            self.nav_buttons
        ):
            item.setChecked(number == index)

        widget = self.pages.currentWidget()

        if index != 3:
            self.fade(widget)

    def fade(self, widget):
        effect = QGraphicsOpacityEffect(widget)

        widget.setGraphicsEffect(effect)

        animation = QPropertyAnimation(
            effect,
            b"opacity",
            effect
        )

        animation.setDuration(180)
        animation.setStartValue(0.45)
        animation.setEndValue(1.0)

        animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        animation.start()

    def apply_theme(self):
        self.setStyleSheet(
            stylesheet(
                self.settings["theme"]
            )
        )

    # -------------------------------
    # Ana səhifə
    # -------------------------------

    def build_home(self):
        page, layout = self.page(
            "Media mərkəzi",
            "Instagram mediasını analiz edin "
            "və istədiyiniz formatda saxlayın."
        )

        search_panel, search_layout = panel()

        search_layout.addWidget(
            label("Instagram linki", "section")
        )

        search_row = QHBoxLayout()

        self.url_input = QLineEdit()

        self.url_input.setPlaceholderText(
            "https://www.instagram.com/reel/..."
        )

        self.url_input.setMaxLength(2048)

        self.url_input.returnPressed.connect(
            self.start_analysis
        )

        self.url_input.textChanged.connect(
            self.url_changed
        )

        search_row.addWidget(self.url_input, 1)

        self.paste_button = button(
            "Yapışdır",
            self.paste_url
        )

        search_row.addWidget(self.paste_button)

        self.analyze_button = button(
            "Medianı tap",
            self.start_analysis,
            "primary",
        )

        search_row.addWidget(self.analyze_button)

        search_layout.addLayout(search_row)

        layout.addWidget(search_panel)

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )

        inner = QWidget()

        columns = QHBoxLayout(inner)

        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(14)

        media_panel, media_layout = panel()

        media_layout.addWidget(
            label("Media önizləməsi", "section")
        )

        self.preview = label(
            "Media seçilməyib",
            "preview"
        )

        self.preview.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.preview.setMinimumHeight(185)

        media_layout.addWidget(self.preview)

        self.metadata = QPlainTextEdit()

        self.metadata.setReadOnly(True)

        self.metadata.setPlaceholderText(
            "Media məlumatları burada göstəriləcək."
        )

        media_layout.addWidget(self.metadata, 1)

        columns.addWidget(media_panel, 1)

        options_panel, options = panel()

        options.addWidget(
            label("Endirmə seçimləri", "section")
        )

        form = QFormLayout()

        form.setSpacing(13)

        self.format_box = QComboBox()

        self.format_box.addItem(
            "MP4 / orijinal şəkil",
            "MP4"
        )

        self.format_box.addItem("MP3", "MP3")

        self.format_box.setCurrentIndex(
            max(
                0,
                self.format_box.findData(
                    self.settings["format"]
                )
            )
        )

        self.format_box.currentIndexChanged.connect(
            self.refresh_format_controls
        )

        self.quality_box = QComboBox()

        self.quality_box.addItem(
            "Avtomatik maksimum",
            None
        )

        self.bitrate_box = combo(
            [128, 192, 256, 320]
        )

        self.bitrate_box.setCurrentText(
            str(self.settings["bitrate"])
        )

        self.filename_input = QLineEdit()

        self.filename_input.setPlaceholderText(
            "Avtomatik fayl adı"
        )

        self.filename_input.setMaxLength(100)

        self.folder_input = QLineEdit(
            self.settings["folder"]
        )

        self.folder_input.setReadOnly(True)

        folder_row = QHBoxLayout()

        folder_row.addWidget(
            self.folder_input, 1
        )

        folder_row.addWidget(
            button(
                "Seç",
                lambda: self.select_folder(
                    self.folder_input
                )
            )
        )

        form.addRow("Format", self.format_box)
        form.addRow("Keyfiyyət", self.quality_box)
        form.addRow("MP3 bitrate", self.bitrate_box)
        form.addRow("Fayl adı", self.filename_input)
        form.addRow("Qovluq", folder_row)

        options.addLayout(form)

        self.permission = QCheckBox(
            "Bu medianı endirmək hüququm var."
        )

        self.permission.toggled.connect(
            self.refresh_actions
        )

        options.addWidget(self.permission)

        self.download_button = button(
            "↓  Endir",
            self.add_current,
            "download",
        )

        options.addWidget(self.download_button)

        self.bulk_button = button(
            "Bir neçə link əlavə et",
            self.add_bulk
        )

        options.addWidget(self.bulk_button)

        options.addStretch()

        open_row = QHBoxLayout()

        self.open_last_button = button(
            "Medianı aç",
            self.open_last
        )

        self.open_folder_button = button(
            "Qovluğu aç",
            lambda: self.open_file_folder(
                self.last_path
            )
        )

        open_row.addWidget(self.open_last_button)
        open_row.addWidget(self.open_folder_button)

        options.addLayout(open_row)

        options.addWidget(
            label(
                "MP3 bitrate seçimi orijinal səs "
                "keyfiyyətini artırmır.",
                "muted"
            )
        )

        columns.addWidget(options_panel, 1)

        scroll.setWidget(inner)

        layout.addWidget(scroll, 1)

        return page

    def paste_url(self):
        self.url_input.setText(
            QApplication.clipboard().text().strip()
        )

    def url_changed(self):
        if self.analysis:
            try:
                normalized = normalize_instagram_url(
                    self.url_input.text()
                )
            except ValueError:
                normalized = ""

            if normalized != self.analysis["url"]:
                self.analysis = None
                self.metadata.clear()
                self.preview.clear()
                self.preview.setText(
                    "Media seçilməyib"
                )

                self.quality_box.clear()

                self.quality_box.addItem(
                    "Avtomatik maksimum",
                    None
                )

        self.refresh_actions()

    def start_analysis(self):
        if self.worker is not None:
            return

        try:
            url = normalize_instagram_url(
                self.url_input.text()
            )
        except ValueError as exc:
            self.set_status(str(exc))
            return

        self.analysis = None
        self.metadata.clear()
        self.preview.clear()
        self.preview.setText("Analiz edilir...")

        self.url_input.setText(url)

        self.start_task(
            lambda cancel, progress:
                analyze_media(url, cancel),
            self.analysis_completed,
            self.analysis_failed,
            title="Media analiz edilir..."
        )

    def analysis_completed(self, info):
        self.analysis = info

        def value(key):
            result = info.get(key)

            if result is None or result == "":
                return "Naməlum"

            return str(result)

        width = info.get("width")
        height = info.get("height")

        resolution = (
            f"{width} × {height}"
            if width and height
            else "Naməlum"
        )

        size = info.get("filesize")

        if size:
            size_text = human_size(size)

        elif info.get("filesize_approx"):
            size_text = human_size(
                info["filesize_approx"]
            ) + " (təxmini)"

        else:
            size_text = "Naməlum"

        self.metadata.setPlainText(
            "\n".join([
                f"Başlıq: {value('title')}",
                f"Müəllif: {value('uploader')}",
                f"İstifadəçi ID: {value('uploader_id')}",
                f"Paylaşım tarixi: {value('upload_date')}",
                f"Müddət: {format_time(info.get('duration'))}",
                f"Ölçü: {resolution}",
                f"FPS: {value('fps')}",
                f"Format: {value('ext')}",
                f"Fayl ölçüsü: {size_text}",
                f"Element sayı: {len(info.get('items', [1]))}",
            ])
        )

        self.quality_box.clear()

        self.quality_box.addItem(
            "Avtomatik maksimum",
            None
        )

        default_quality = self.settings["quality"]

        for width, height in info["qualities"]:
            text = (
                f"{min(width, height)}p"
                f" · {width} × {height}"
            )

            self.quality_box.addItem(
                text,
                (width, height)
            )

            if text.startswith(
                default_quality + " "
            ):
                self.quality_box.setCurrentIndex(
                    self.quality_box.count() - 1
                )

        self.filename_input.setText(
            safe_filename(
                info.get("title")
                or info.get("id")
                or APP_NAME
            )
        )

        pixmap = QPixmap()

        if (
            info.get("preview")
            and pixmap.loadFromData(
                info["preview"]
            )
        ):
            self.preview.setPixmap(
                pixmap.scaled(
                    380,
                    205,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )

            self.fade(self.preview)

        else:
            self.preview.setText(
                "Önizləmə mövcud deyil"
            )

        if not info["has_video"]:
            self.format_box.setCurrentIndex(0)

        self.set_status(
            "Media uğurla analiz edildi."
        )

        self.refresh_format_controls()

    def analysis_failed(self, message):
        self.analysis = None

        self.preview.clear()
        self.preview.setText(
            "Media əldə edilə bilmədi"
        )

        self.set_status(message)
        self.notify(message, error=True)

    def refresh_format_controls(self):
        if not hasattr(self, "bitrate_box"):
            return

        mp3 = (
            self.format_box.currentData() == "MP3"
        )

        self.bitrate_box.setEnabled(mp3)

        self.quality_box.setEnabled(
            not mp3
            and bool(self.analysis)
            and self.quality_box.count() > 1
        )

        self.refresh_actions()

    def select_folder(self, target):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Endirmə qovluğunu seçin",
            target.text()
        )

        if folder:
            target.setText(folder)

    def new_job(
        self,
        url,
        filename="",
        quality=None,
        media_format=None,
        folder=None,
        bitrate=None,
    ):
        return {
            "id": uuid.uuid4().hex,
            "url": normalize_instagram_url(url),
            "filename": (
                safe_filename(filename)
                if filename else ""
            ),
            "format": (
                media_format
                or self.settings["format"]
            ),
            "quality": quality,
            "bitrate": int(
                bitrate or self.settings["bitrate"]
            ),
            "folder": folder or self.settings["folder"],
            "status": "Gözləyir",
            "progress": "—",
            "paths": [],
        }

    def add_current(self):
        if not self.analysis or not self.permission.isChecked():
            return

        media_format = self.format_box.currentData()

        if (
            media_format == "MP3"
            and not self.analysis["has_video"]
        ):
            self.notify(
                "Şəkil MP3 formatına çevrilə bilməz.",
                error=True
            )
            return

        quality = (
            self.quality_box.currentData()
            if media_format == "MP4"
            else None
        )

        job = self.new_job(
            self.analysis["url"],
            filename=self.filename_input.text(),
            quality=quality,
            media_format=media_format,
            folder=self.folder_input.text(),
            bitrate=int(
                self.bitrate_box.currentText()
            ),
        )

        self.jobs.append(job)

        self.render_queue()

        self.notify("Media növbəyə əlavə edildi.")

        if self.settings["auto_queue"]:
            self.queue_active = True
            self.start_next()

    def add_bulk(self):
        if not self.permission.isChecked():
            return

        text, accepted = QInputDialog.getMultiLineText(
            self,
            "Birdən çox link",
            "Hər sətirdə bir Instagram linki yazın:"
        )

        if not accepted:
            return

        added = 0
        rejected = 0
        seen = set()

        for line in text.splitlines()[:200]:
            if not line.strip():
                continue

            try:
                url = normalize_instagram_url(line)

                if url in seen:
                    continue

                seen.add(url)

                quality = self.settings["quality"]

                if (
                    quality == "Avtomatik"
                    or "/p/" in url
                    or self.settings["format"] == "MP3"
                ):
                    quality = None

                self.jobs.append(
                    self.new_job(
                        url,
                        quality=quality
                    )
                )

                added += 1

            except ValueError:
                rejected += 1

        self.render_queue()

        self.notify(
            f"{added} link əlavə edildi. "
            f"{rejected} link etibarsızdır."
        )

        if added and self.settings["auto_queue"]:
            self.queue_active = True
            self.start_next()

    # -------------------------------
    # Endirmə növbəsi
    # -------------------------------

    def build_queue(self):
        page, layout = self.page(
            "Endirmə növbəsi",
            "Endirmələri idarə edin və izləyin."
        )

        self.queue_table = table([
            "Media",
            "Format",
            "Status",
            "İrəliləyiş",
        ])

        layout.addWidget(self.queue_table, 1)

        actions = QHBoxLayout()

        for text, callback, name in (
            ("Başlat", self.start_queue, "primary"),
            ("Növbəni saxla", self.stop_queue, ""),
            ("Fasilə", self.pause_selected, ""),
            ("Davam et / Təkrar", self.retry_selected, ""),
            ("Ləğv et", self.cancel_selected, "danger"),
        ):
            actions.addWidget(
                button(text, callback, name)
            )

        layout.addLayout(actions)

        extra = QHBoxLayout()

        extra.addWidget(
            button(
                "↑ Yuxarı",
                lambda: self.move_job(-1)
            )
        )

        extra.addWidget(
            button(
                "↓ Aşağı",
                lambda: self.move_job(1)
            )
        )

        extra.addWidget(
            button(
                "Növbədən sil",
                self.remove_job,
                "danger"
            )
        )

        extra.addStretch()

        layout.addLayout(extra)

        layout.addWidget(
            label(
                "Endirmələr ardıcıl aparılır. "
                "Davam etdirmə mənbə serverindən "
                "və mühərrikdən asılıdır. Foto və "
                "karusel elementi yenidən başlaya bilər.",
                "muted"
            )
        )

        return page

    def selected_job(self):
        row = self.queue_table.currentRow()

        if row < 0:
            return None

        item = self.queue_table.item(row, 0)

        if item is None:
            return None

        job_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        return next(
            (
                job for job in self.jobs
                if job["id"] == job_id
            ),
            None
        )

    def render_queue(self):
        selected = self.selected_job()

        selected_id = (
            selected["id"] if selected else None
        )

        self.queue_table.setRowCount(
            len(self.jobs)
        )

        for row, job in enumerate(self.jobs):
            values = [
                job["filename"] or job["url"],
                job["format"],
                job["status"],
                job["progress"],
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))

                if column == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        job["id"]
                    )

                self.queue_table.setItem(
                    row,
                    column,
                    item
                )

            if job["id"] == selected_id:
                self.queue_table.selectRow(row)

    def start_queue(self):
        self.queue_active = True
        self.start_next()

    def start_next(self):
        if (
            self.worker is not None
            or not self.queue_active
            or self.pending_close
        ):
            return

        job = next(
            (
                item for item in self.jobs
                if item["status"] == "Gözləyir"
            ),
            None
        )

        if job is None:
            self.queue_active = False
            self.notify("Endirmə növbəsi başa çatdı.")
            return

        self.current_job = job
        self.cancel_reason = "Ləğv edildi"

        job["status"] = "İşləyir"
        job["progress"] = "Hazırlanır"

        self.render_queue()

        self.start_task(
            lambda cancel, progress:
                download_media(
                    job,
                    cancel,
                    progress
                ),
            self.download_completed,
            self.download_failed,
            self.download_cancelled,
            title="Endirmə başladıldı."
        )

    def download_completed(self, files):
        job = self.current_job

        if job is None:
            return

        job["status"] = "Tamamlandı"
        job["progress"] = "100%"

        job["paths"] = [
            item["path"]
            for item in files
        ]

        history_error = False

        for item in files:
            try:
                self.db.add_history(
                    job["url"],
                    item["title"],
                    item["path"],
                    metadata=item["metadata"]
                )
            except Exception:
                history_error = True

        if files:
            self.last_path = files[-1]["path"]

        self.current_job = None

        self.progress.setRange(0, 100)
        self.progress.setValue(100)

        self.render_queue()
        self.refresh_records()

        message = (
            f"{len(files)} media faylı endirildi."
        )

        if history_error:
            message += (
                " Tarixçənin saxlanılmasında xəta oldu."
            )

        self.set_status(message)
        self.notify(message)

    def download_failed(self, message):
        job = self.current_job

        if job:
            job["status"] = "Uğursuz"
            job["progress"] = "Xəta"

            try:
                self.db.add_history(
                    job["url"],
                    job["filename"] or job["url"],
                    status="Uğursuz",
                    media_format=job["format"],
                )
            except Exception:
                message += " Tarixçə saxlanılmadı."

        self.current_job = None

        self.render_queue()
        self.refresh_records()

        self.set_status(message)
        self.notify(message, error=True)

    def download_cancelled(self):
        job = self.current_job

        if job:
            job["status"] = self.cancel_reason
            job["progress"] = "Dayandırıldı"

            if self.cancel_reason == "Ləğv edildi":
                self.cleanup_job(job)

        self.current_job = None

        self.render_queue()

        self.set_status("Endirmə dayandırıldı.")

    def cleanup_job(self, job):
        stage = (
            Path(job["folder"]).resolve()
            / (".reeldrop-" + job["id"])
        )

        shutil.rmtree(
            stage,
            ignore_errors=True
        )

    def stop_queue(self):
        self.queue_active = False

        if self.current_job and self.worker:
            self.cancel_reason = "Fasilədə"
            self.worker.cancel()

    def pause_selected(self):
        job = self.selected_job()

        if not job:
            return

        if job is self.current_job and self.worker:
            self.cancel_reason = "Fasilədə"
            self.worker.cancel()

        elif job["status"] == "Gözləyir":
            job["status"] = "Fasilədə"
            self.render_queue()

    def retry_selected(self):
        job = self.selected_job()

        if not job:
            return

        if job["status"] in {
            "Fasilədə",
            "Uğursuz",
            "Ləğv edildi",
        }:
            job["status"] = "Gözləyir"
            job["progress"] = "—"

            self.render_queue()

            self.queue_active = True
            self.start_next()

    def cancel_selected(self):
        job = self.selected_job()

        if not job:
            return

        if job is self.current_job and self.worker:
            self.cancel_reason = "Ləğv edildi"
            self.worker.cancel()

        elif job["status"] != "Tamamlandı":
            job["status"] = "Ləğv edildi"

            self.cleanup_job(job)
            self.render_queue()

    def move_job(self, offset):
        job = self.selected_job()

        if not job or job is self.current_job:
            return

        index = self.jobs.index(job)
        target = index + offset

        if not 0 <= target < len(self.jobs):
            return

        if self.jobs[target] is self.current_job:
            return

        self.jobs[index], self.jobs[target] = (
            self.jobs[target],
            self.jobs[index]
        )

        self.render_queue()

    def remove_job(self):
        job = self.selected_job()

        if not job or job is self.current_job:
            return

        if not self.confirm(
            "Element növbədən silinsin? "
            "Hazır media faylları silinməyəcək."
        ):
            return

        self.cleanup_job(job)
        self.jobs.remove(job)
        self.render_queue()

    # -------------------------------
    # Tarixçə və media kitabxanası
    # -------------------------------

    def build_records(self, library):
        page, layout = self.page(
            "Media kitabxanası"
            if library else "Endirmə tarixçəsi",
            "Saxlanılan media fayllarınızı idarə edin."
        )

        filters = QHBoxLayout()

        search = QLineEdit()

        search.setPlaceholderText(
            "Fayl və ya link üzrə axtar..."
        )

        formats = combo([
            "Hamısı", "MP4", "MP3",
            "JPG", "JPEG", "PNG", "WEBP"
        ])

        filters.addWidget(search, 1)
        filters.addWidget(formats)

        layout.addLayout(filters)

        records = table([
            "Fayl / Başlıq",
            "Format",
            "Ölçü",
            "Tarix",
            "Status",
        ])

        self.records_views.append({
            "table": records,
            "search": search,
            "format": formats,
            "library": library,
        })

        search.textChanged.connect(
            self.refresh_records
        )

        formats.currentTextChanged.connect(
            self.refresh_records
        )

        layout.addWidget(records, 1)

        actions = QHBoxLayout()

        actions.addWidget(
            button(
                "Aç",
                lambda: self.open_record(records)
            )
        )

        actions.addWidget(
            button(
                "Qovluğu aç",
                lambda: self.record_folder(records)
            )
        )

        actions.addWidget(
            button(
                "Yenidən endir",
                lambda: self.redownload_record(records)
            )
        )

        if library:
            actions.addWidget(
                button(
                    "Faylı sil",
                    lambda: self.delete_record_file(
                        records
                    ),
                    "danger"
                )
            )
        else:
            actions.addWidget(
                button(
                    "Qeydi sil",
                    lambda: self.delete_record(
                        records
                    ),
                    "danger"
                )
            )

            actions.addWidget(
                button(
                    "Tarixçəni təmizlə",
                    self.clear_history,
                    "danger"
                )
            )

        layout.addLayout(actions)

        records.cellDoubleClicked.connect(
            lambda *_: self.open_record(records)
        )

        if library:
            self.media_player = MediaPlayer()

            layout.addWidget(
                self.media_player, 2
            )

        return page

    def refresh_records(self, *_):
        rows = self.db.history()

        for view in self.records_views:
            widget = view["table"]

            query = (
                view["search"].text().strip().lower()
            )

            selected_format = (
                view["format"].currentText()
            )

            filtered = []

            for record in rows:
                path = record["path"]

                exists = bool(
                    path and Path(path).is_file()
                )

                if view["library"] and not exists:
                    continue

                if (
                    selected_format != "Hamısı"
                    and record["format"] != selected_format
                ):
                    continue

                haystack = " ".join([
                    record["filename"],
                    record["title"],
                    record["url"],
                ]).lower()

                if query and query not in haystack:
                    continue

                filtered.append((record, exists))

            widget.setSortingEnabled(False)

            widget.setRowCount(len(filtered))

            for row, (record, exists) in enumerate(
                filtered
            ):
                status = record["status"]

                if record["path"] and not exists:
                    status = "Fayl mövcud deyil"

                values = [
                    record["filename"]
                    or record["title"],
                    record["format"],
                    human_size(record["size"]),
                    record["created_at"],
                    status,
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(
                        str(value)
                    )

                    if column == 0:
                        item.setData(
                            Qt.ItemDataRole.UserRole,
                            record
                        )

                    widget.setItem(
                        row,
                        column,
                        item
                    )

            widget.setSortingEnabled(True)

    def selected_record(self, widget):
        row = widget.currentRow()

        if row < 0:
            return None

        item = widget.item(row, 0)

        if item is None:
            return None

        return item.data(
            Qt.ItemDataRole.UserRole
        )

    def open_record(self, widget):
        record = self.selected_record(widget)

        if record:
            self.open_media(record["path"])

    def open_media(self, path):
        if not path or not Path(path).is_file():
            self.notify(
                "Media faylı mövcud deyil.",
                error=True
            )
            return

        self.show_page(3)
        self.media_player.open_file(path)

    def open_last(self):
        self.open_media(self.last_path)

    def open_file_folder(self, path):
        if not path:
            return

        folder = Path(path).parent

        if not folder.is_dir():
            self.notify(
                "Qovluq mövcud deyil.",
                error=True
            )
            return

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(folder))
        )

    def record_folder(self, widget):
        record = self.selected_record(widget)

        if record:
            self.open_file_folder(record["path"])

    def redownload_record(self, widget):
        record = self.selected_record(widget)

        if not record:
            return

        if not self.confirm(
            "Endirməyə icazəniz olan medianı "
            "yenidən endirmək istəyirsiniz?"
        ):
            return

        try:
            job = self.new_job(
                record["url"]
            )

            if record["format"] in {"MP3", "MP4"}:
                job["format"] = record["format"]

            self.jobs.append(job)
            self.render_queue()

            if self.settings["auto_queue"]:
                self.queue_active = True
                self.start_next()

        except ValueError as exc:
            self.notify(str(exc), error=True)

    def delete_record(self, widget):
        record = self.selected_record(widget)

        if record and self.confirm(
            "Yalnız tarixçə qeydi silinsin?"
        ):
            self.db.remove_history(record["id"])
            self.refresh_records()

    def delete_record_file(self, widget):
        record = self.selected_record(widget)

        if not record or not record["path"]:
            return

        path = Path(record["path"])

        if not path.is_file():
            self.refresh_records()
            return

        if not self.confirm(
            f"Bu fayl kompüterdən silinsin?\n\n{path}"
        ):
            return

        try:
            self.media_player.close_media()

            path.unlink()

            self.refresh_records()

            self.notify("Fayl silindi.")

        except OSError:
            self.notify(
                "Fayl silinə bilmədi.",
                error=True
            )

    def clear_history(self):
        if self.confirm(
            "Bütün tarixçə qeydləri silinsin? "
            "Endirilmiş fayllar saxlanılacaq."
        ):
            self.db.clear_history()
            self.refresh_records()

    # -------------------------------
    # Parametrlər
    # -------------------------------

    def build_settings(self):
        page, layout = self.page(
            "Parametrlər",
            "ReelDrop-u öz istifadənizə uyğunlaşdırın."
        )

        container, content = panel()

        form = QFormLayout()

        form.setSpacing(16)

        self.settings_theme = combo([
            "Dark", "Light", "OLED"
        ])

        self.settings_format = combo([
            "MP4", "MP3"
        ])

        self.settings_quality = combo([
            "Avtomatik",
            "2160p",
            "1440p",
            "1080p",
            "720p",
            "480p",
            "360p",
        ])

        self.settings_bitrate = combo([
            128, 192, 256, 320
        ])

        self.settings_folder = QLineEdit()

        self.settings_folder.setReadOnly(True)

        folder_row = QHBoxLayout()

        folder_row.addWidget(
            self.settings_folder, 1
        )

        folder_row.addWidget(
            button(
                "Qovluğu seç",
                lambda: self.select_folder(
                    self.settings_folder
                )
            )
        )

        self.settings_clipboard = QCheckBox(
            "Instagram linkini avtomatik müəyyən et"
        )

        self.settings_auto_analyze = QCheckBox(
            "Kopyalanan linki avtomatik analiz et"
        )

        self.settings_notifications = QCheckBox(
            "Windows və proqramdaxili bildirişlər"
        )

        self.settings_auto_queue = QCheckBox(
            "Növbəni avtomatik başlat"
        )

        form.addRow(
            "Tema",
            self.settings_theme
        )

        form.addRow(
            "Standart format",
            self.settings_format
        )

        form.addRow(
            "Standart keyfiyyət",
            self.settings_quality
        )

        form.addRow(
            "MP3 bitrate",
            self.settings_bitrate
        )

        form.addRow(
            "Endirmə qovluğu",
            folder_row
        )

        form.addRow(self.settings_clipboard)
        form.addRow(self.settings_auto_analyze)
        form.addRow(self.settings_notifications)
        form.addRow(self.settings_auto_queue)

        content.addLayout(form)

        actions = QHBoxLayout()

        actions.addWidget(
            button(
                "Yadda saxla",
                self.save_settings,
                "primary"
            )
        )

        actions.addWidget(
            button(
                "Standart parametrlər",
                self.reset_settings
            )
        )

        content.addLayout(actions)

        layout.addWidget(container)
        layout.addStretch()

        self.fill_settings()

        return page

    def fill_settings(self):
        settings = self.settings

        self.settings_theme.setCurrentText(
            settings["theme"]
        )

        self.settings_format.setCurrentText(
            settings["format"]
        )

        self.settings_quality.setCurrentText(
            settings["quality"]
        )

        self.settings_bitrate.setCurrentText(
            str(settings["bitrate"])
        )

        self.settings_folder.setText(
            settings["folder"]
        )

        self.settings_clipboard.setChecked(
            settings["clipboard"]
        )

        self.settings_auto_analyze.setChecked(
            settings["auto_analyze"]
        )

        self.settings_notifications.setChecked(
            settings["notifications"]
        )

        self.settings_auto_queue.setChecked(
            settings["auto_queue"]
        )

    def save_settings(self):
        self.settings = {
            "theme": self.settings_theme.currentText(),
            "format": self.settings_format.currentText(),
            "quality": self.settings_quality.currentText(),
            "bitrate": int(
                self.settings_bitrate.currentText()
            ),
            "folder": self.settings_folder.text(),
            "clipboard": self.settings_clipboard.isChecked(),
            "auto_analyze": (
                self.settings_auto_analyze.isChecked()
            ),
            "notifications": (
                self.settings_notifications.isChecked()
            ),
            "auto_queue": (
                self.settings_auto_queue.isChecked()
            ),
        }

        self.db.save_settings(self.settings)

        self.apply_settings()

        self.notify("Parametrlər yadda saxlanıldı.")

    def reset_settings(self):
        if not self.confirm(
            "Standart parametrlərə qayıdılsın?"
        ):
            return

        self.db.reset_settings()

        self.settings = DEFAULTS.copy()

        self.fill_settings()
        self.apply_settings()

        self.notify("Parametrlər sıfırlandı.")

    def apply_settings(self):
        self.apply_theme()

        self.folder_input.setText(
            self.settings["folder"]
        )

        self.format_box.setCurrentIndex(
            max(
                0,
                self.format_box.findData(
                    self.settings["format"]
                )
            )
        )

        self.bitrate_box.setCurrentText(
            str(self.settings["bitrate"])
        )

        self.quality_box.setCurrentIndex(0)

        for index in range(
            self.quality_box.count()
        ):
            if self.quality_box.itemText(index).startswith(
                self.settings["quality"] + " "
            ):
                self.quality_box.setCurrentIndex(index)
                break

        self.refresh_format_controls()

    def clipboard_changed(self):
        if (
            not self.settings["clipboard"]
            or self.worker is not None
            or self.pending_close
        ):
            return

        text = self.clipboard.text().strip()

        if not is_valid_instagram_url(text):
            return

        url = normalize_instagram_url(text)

        if url == self.last_clipboard:
            return

        self.last_clipboard = url

        self.url_input.setText(url)

        self.notify("Instagram linki aşkar edildi.")

        if self.settings["auto_analyze"]:
            self.show_page(0)
            self.start_analysis()

    # -------------------------------
    # Yeniləmələr
    # -------------------------------

    def build_updates(self):
        page, layout = self.page(
            "Yeniləmələr",
            "Media mühərrikinin versiyasını idarə edin."
        )

        box, content = panel()

        content.addWidget(
            label(
                f"ReelDrop {APP_VERSION}",
                "section"
            )
        )

        self.version_info = QPlainTextEdit()

        self.version_info.setReadOnly(True)

        self.version_info.setPlainText(
            "Versiyaları yoxlamaq üçün "
            "aşağıdakı düymədən istifadə edin."
        )

        content.addWidget(self.version_info, 1)

        self.check_versions_button = button(
            "Versiyaları yoxla",
            self.check_versions
        )

        self.update_button = button(
            "yt-dlp mühərrikini yenilə",
            self.update_engine,
            "primary",
        )

        self.restore_button = button(
            "Əvvəlki mühərrikə qayıt",
            self.restore_previous_engine
        )

        for widget in (
            self.check_versions_button,
            self.update_button,
            self.restore_button,
        ):
            content.addWidget(widget)

        content.addWidget(
            label(
                "Yeniləmə rəsmi GitHub buraxılışından "
                "endirilir və SHA256 ilə yoxlanılır. "
                "Proqramın öz yenilənməsi ayrıca "
                "installer vasitəsilə aparılır.",
                "muted"
            )
        )

        layout.addWidget(box, 1)

        return page

    def check_versions(self):
        def operation(cancel, progress):
            results = [
                f"ReelDrop: {APP_VERSION}",
                f"Python: {sys.version.split()[0]}",
            ]

            commands = [
                ("yt-dlp", lambda: engine_path(), "--version"),
                ("FFmpeg", lambda: tool_path("ffmpeg"), "-version"),
                ("FFprobe", lambda: tool_path("ffprobe"), "-version"),
            ]

            for name, executable, flag in commands:
                if cancel():
                    break

                try:
                    result = run_command(
                        [executable(), flag],
                        cancel,
                        timeout=20
                    )

                    results.append(
                        f"{name}: {result.splitlines()[0]}"
                    )

                except Exception:
                    results.append(
                        f"{name}: Əldə edilmədi"
                    )

            return "\n".join(results)

        self.start_task(
            operation,
            self.version_info.setPlainText,
            lambda message: self.notify(
                message,
                error=True
            ),
            title="Versiyalar yoxlanılır..."
        )

    def update_engine(self):
        if not self.confirm(
            "yt-dlp-nin yeni stabil versiyası "
            "rəsmi mənbədən quraşdırılsın?"
        ):
            return

        self.start_task(
            lambda cancel, progress:
                install_engine(
                    progress=progress,
                    cancelled=cancel
                ),
            lambda version: self.notify(
                f"Mühərrik yeniləndi: {version}"
            ),
            lambda message: self.notify(
                "Yeniləmə uğursuz oldu. " + message,
                error=True
            ),
            title="Mühərrik yenilənir..."
        )

    def restore_previous_engine(self):
        if not self.confirm(
            "Əvvəlki yt-dlp versiyasına qayıdılsın?"
        ):
            return

        self.start_task(
            lambda *_: restore_engine(),
            lambda version: self.notify(
                f"Bərpa edildi: {version}"
            ),
            lambda message: self.notify(
                message,
                error=True
            ),
            title="Mühərrik bərpa edilir..."
        )

    # -------------------------------
    # Proqram haqqında
    # -------------------------------

    def build_about(self):
        page, layout = self.page(
            "Proqram haqqında",
            "ReelDrop Windows Desktop Application"
        )

        box, content = panel()

        logo = QLabel()

        logo.setPixmap(
            self.app_icon.pixmap(100, 100)
        )

        logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        content.addWidget(logo)

        heading = label(APP_NAME, "brand")

        heading.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        content.addWidget(heading)

        slogan = label(APP_SLOGAN)

        slogan.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        content.addWidget(slogan)

        content.addWidget(
            label(f"Versiya: {APP_VERSION}")
        )

        content.addWidget(
            label(
                "Python · PySide6 · Qt Multimedia\n"
                "yt-dlp · Instaloader · FFmpeg · SQLite"
            )
        )

        content.addWidget(
            label(
                "ReelDrop ödənişli API, server və "
                "məcburi qeydiyyat tələb etmir."
            )
        )

        content.addWidget(
            label(
                "Yalnız sizə məxsus və ya endirilməsinə "
                "icazə verilən açıq media ilə işləyin. "
                "Instagram ilə rəsmi əlaqəsi yoxdur."
            )
        )

        content.addStretch()

        layout.addWidget(box, 1)

        return page

    # -------------------------------
    # Ümumi thread idarəetməsi
    # -------------------------------

    def start_task(
        self,
        operation,
        success,
        failure,
        cancelled=None,
        title="Əməliyyat aparılır...",
    ):
        if self.worker is not None:
            self.notify(
                "Başqa əməliyyat davam edir."
            )
            return False

        self.task_success = success
        self.task_failure = failure

        self.task_cancelled = (
            cancelled
            or (
                lambda: self.set_status(
                    "Əməliyyat dayandırıldı."
                )
            )
        )

        self.worker = Worker(
            operation,
            self
        )

        queued = Qt.ConnectionType.QueuedConnection

        self.worker.succeeded.connect(
            self.on_task_success,
            queued
        )

        self.worker.failed.connect(
            self.on_task_failure,
            queued
        )

        self.worker.cancelled.connect(
            self.on_task_cancelled,
            queued
        )

        self.worker.progress_changed.connect(
            self.on_progress,
            queued
        )

        self.worker.finished.connect(
            self.on_task_finished,
            queued
        )

        self.progress_animation.stop()
        self.progress.setRange(0, 0)

        self.set_status(title)

        self.refresh_actions()

        self.worker.start()

        return True

    def on_task_success(self, result):
        self.progress.setRange(0, 100)
        self.progress.setValue(100)

        self.set_status("Əməliyyat tamamlandı.")

        if self.task_success:
            self.task_success(result)

    def on_task_failure(self, message):
        self.progress_animation.stop()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.set_status(message)

        if self.task_failure:
            self.task_failure(message)

    def on_task_cancelled(self):
        self.progress_animation.stop()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        if self.task_cancelled:
            self.task_cancelled()

    def on_task_finished(self):
        old = self.worker

        self.worker = None

        if old:
            old.deleteLater()

        self.task_success = None
        self.task_failure = None
        self.task_cancelled = None

        self.refresh_actions()

        if self.pending_close:
            self.close()

        elif self.queue_active:
            QTimer.singleShot(
                0,
                self.start_next
            )

    def on_progress(self, data):
        received = data["received"]
        total = data["total"]
        speed = data["speed"]
        eta = data["eta"]

        percentage = None

        if received is not None and total:
            try:
                percentage = max(
                    0,
                    min(
                        100,
                        int(received / total * 100)
                    )
                )
            except (ValueError, OverflowError):
                pass

        if percentage is not None:
            self.progress.setRange(0, 100)

            self.progress_animation.stop()

            self.progress_animation.setStartValue(
                self.progress.value()
            )

            self.progress_animation.setEndValue(
                percentage
            )

            self.progress_animation.start()

        else:
            self.progress_animation.stop()
            self.progress.setRange(0, 0)

        progress_text = (
            f"{percentage}%"
            if percentage is not None else "—"
        )

        self.progress_text.setText(
            f"{progress_text}   ·   "
            f"{human_size(received)} / "
            f"{human_size(total)}   ·   "
            f"{human_size(speed)}/s   ·   "
            f"ETA: {format_time(eta)}"
        )

        self.set_status(data["label"])

        if self.current_job:
            self.current_job["progress"] = (
                progress_text
            )

            row = self.jobs.index(
                self.current_job
            )

            item = self.queue_table.item(row, 3)

            if item:
                item.setText(progress_text)

    def refresh_actions(self, *_):
        if not hasattr(
            self,
            "download_button"
        ):
            return

        busy = self.worker is not None

        self.analyze_button.setEnabled(not busy)
        self.paste_button.setEnabled(not busy)
        self.url_input.setEnabled(not busy)

        authorized = self.permission.isChecked()

        self.download_button.setEnabled(
            authorized
            and self.analysis is not None
        )

        self.bulk_button.setEnabled(authorized)

        exists = bool(
            self.last_path
            and Path(self.last_path).is_file()
        )

        if hasattr(self, "open_last_button"):
            self.open_last_button.setEnabled(exists)
            self.open_folder_button.setEnabled(exists)

        if hasattr(self, "update_button"):
            self.update_button.setEnabled(not busy)
            self.restore_button.setEnabled(not busy)
            self.check_versions_button.setEnabled(not busy)

    def set_status(self, message):
        self.status_label.setText(message)

    def notify(self, message, error=False):
        self.set_status(message)

        if not self.settings["notifications"]:
            return

        self.toast.setText(message)
        self.toast.show()

        self.fade(self.toast)

        self.toast_timer.start(4500)

        if (
            hasattr(self, "tray")
            and QSystemTrayIcon.supportsMessages()
            and self.tray.isVisible()
        ):
            icon = (
                QSystemTrayIcon.MessageIcon.Warning
                if error
                else QSystemTrayIcon.MessageIcon.Information
            )

            self.tray.showMessage(
                APP_NAME,
                message,
                icon,
                3500
            )

    def confirm(self, text):
        result = QMessageBox.question(
            self,
            APP_NAME,
            text,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        return (
            result == QMessageBox.StandardButton.Yes
        )

    def closeEvent(self, event):
        if self.worker is not None:
            if not self.pending_close:
                if not self.confirm(
                    "Aktiv əməliyyat dayandırılıb "
                    "proqram bağlansın?"
                ):
                    event.ignore()
                    return

                self.pending_close = True
                self.queue_active = False

                self.cancel_reason = "Fasilədə"

                self.worker.cancel()

                self.set_status(
                    "Əməliyyat təhlükəsiz dayandırılır..."
                )

            event.ignore()
            return

        self.media_player.close_media()

        self.tray.hide()

        self.db.close()

        event.accept()