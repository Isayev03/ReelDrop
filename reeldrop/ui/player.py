from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap, QShortcut, QKeySequence

from PySide6.QtMultimedia import (
    QMediaPlayer,
    QAudioOutput,
)

from PySide6.QtMultimediaWidgets import QVideoWidget

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
)

from reeldrop.core.files import format_time


class VideoSurface(QVideoWidget):
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.setFullScreen(False)
            return

        super().keyPressEvent(event)


class MediaPlayer(QWidget):
    def __init__(self):
        super().__init__()

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)

        self.audio.setVolume(0.7)

        self.player.setAudioOutput(self.audio)

        self.video = VideoSurface()

        self.player.setVideoOutput(self.video)

        self.image = QLabel("Media seçilməyib")

        self.image.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.image.setWordWrap(True)

        self.original_pixmap = QPixmap()

        self.stack = QStackedWidget()
        self.stack.addWidget(self.image)
        self.stack.addWidget(self.video)

        self.stack.setMinimumHeight(280)

        self.title = QLabel("Media pleyer")
        self.title.setObjectName("section")

        self.title.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.error = QLabel("")
        self.error.setWordWrap(True)

        self.timeline = QSlider(
            Qt.Orientation.Horizontal
        )

        self.timeline.setRange(0, 0)

        self.timeline.sliderMoved.connect(
            self.player.setPosition
        )

        self.time_label = QLabel("00:00 / 00:00")

        self.play_button = QPushButton("Oynat")

        self.play_button.clicked.connect(
            self.toggle_play
        )

        self.stop_button = QPushButton("Dayandır")

        self.stop_button.clicked.connect(
            self.player.stop
        )

        start_button = QPushButton("Başa qayıt")

        start_button.clicked.connect(
            lambda: self.player.setPosition(0)
        )

        back_button = QPushButton("−10 s")

        back_button.clicked.connect(
            lambda: self.seek(-10000)
        )

        forward_button = QPushButton("+10 s")

        forward_button.clicked.connect(
            lambda: self.seek(10000)
        )

        self.mute_button = QPushButton("Səssiz")

        self.mute_button.setCheckable(True)

        self.mute_button.toggled.connect(
            self.audio.setMuted
        )

        self.fullscreen = QPushButton("Tam ekran")

        self.fullscreen.clicked.connect(
            self.toggle_fullscreen
        )

        self.volume = QSlider(
            Qt.Orientation.Horizontal
        )

        self.volume.setRange(0, 100)
        self.volume.setValue(70)
        self.volume.setMaximumWidth(130)

        self.volume.valueChanged.connect(
            lambda value: self.audio.setVolume(
                value / 100
            )
        )

        controls = QHBoxLayout()

        for widget in (
            back_button,
            self.play_button,
            self.stop_button,
            start_button,
            forward_button,
            self.mute_button,
            self.volume,
            self.fullscreen,
        ):
            controls.addWidget(widget)

        layout = QVBoxLayout(self)

        layout.addWidget(self.title)
        layout.addWidget(self.stack, 1)
        layout.addWidget(self.timeline)
        layout.addWidget(self.time_label)
        layout.addLayout(controls)
        layout.addWidget(self.error)

        self.player.positionChanged.connect(
            self.position_changed
        )

        self.player.durationChanged.connect(
            self.timeline.setMaximum
        )

        self.player.playbackStateChanged.connect(
            self.state_changed
        )

        self.player.errorOccurred.connect(
            lambda *_: self.error.setText(
                "Media oynadıla bilmədi. "
                "Faylı və kodek dəstəyini yoxlayın."
            )
        )

        for key, callback in (
            ("Space", self.toggle_play),
            ("Left", lambda: self.seek(-10000)),
            ("Right", lambda: self.seek(10000)),
            ("Escape", self.exit_fullscreen),
        ):
            shortcut = QShortcut(
                QKeySequence(key),
                self
            )

            shortcut.setContext(
                Qt.ShortcutContext.WidgetWithChildrenShortcut
            )

            shortcut.activated.connect(callback)

    def open_file(self, filename):
        path = Path(filename)

        if not path.is_file():
            self.error.setText("Fayl mövcud deyil.")
            return

        self.player.stop()
        self.player.setSource(QUrl())
        self.error.clear()

        self.title.setText(path.name)
        self.original_pixmap = QPixmap()

        extension = path.suffix.lower()

        if extension in {
            ".jpg", ".jpeg", ".png", ".webp"
        }:
            self.original_pixmap = QPixmap(
                str(path)
            )

            self.stack.setCurrentWidget(self.image)
            self.show_image()

            self.play_button.setEnabled(False)
            self.fullscreen.setEnabled(False)

        elif extension in {".mp4", ".mp3"}:
            is_video = extension == ".mp4"

            self.stack.setCurrentWidget(
                self.video if is_video else self.image
            )

            if not is_video:
                self.image.clear()
                self.image.setText("♫  Audio faylı")

            self.play_button.setEnabled(True)
            self.fullscreen.setEnabled(is_video)

            self.player.setSource(
                QUrl.fromLocalFile(str(path))
            )

            self.player.play()

        else:
            self.error.setText(
                "Media formatı dəstəklənmir."
            )

    def show_image(self):
        if self.original_pixmap.isNull():
            self.image.setText(
                "Şəkil göstərilə bilmədi."
            )
            return

        scaled = self.original_pixmap.scaled(
            self.stack.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.image.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if not self.original_pixmap.isNull():
            self.show_image()

    def toggle_play(self):
        if self.player.source().isEmpty():
            return

        if (
            self.player.playbackState()
            == QMediaPlayer.PlaybackState.PlayingState
        ):
            self.player.pause()
        else:
            self.player.play()

    def state_changed(self, state):
        self.play_button.setText(
            "Fasilə ver"
            if state == QMediaPlayer.PlaybackState.PlayingState
            else "Oynat"
        )

    def seek(self, milliseconds):
        target = (
            self.player.position() + milliseconds
        )

        self.player.setPosition(
            max(
                0,
                min(
                    self.player.duration(),
                    target
                )
            )
        )

    def position_changed(self, milliseconds):
        if not self.timeline.isSliderDown():
            self.timeline.setValue(milliseconds)

        current = format_time(milliseconds / 1000)

        total = format_time(
            self.player.duration() / 1000
        )

        self.time_label.setText(
            f"{current} / {total}"
        )

    def toggle_fullscreen(self):
        if self.stack.currentWidget() is self.video:
            self.video.setFullScreen(
                not self.video.isFullScreen()
            )

    def exit_fullscreen(self):
        self.video.setFullScreen(False)

    def close_media(self):
        self.exit_fullscreen()
        self.player.stop()
        self.player.setSource(QUrl())