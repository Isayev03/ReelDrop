import logging
import threading

from PySide6.QtCore import QThread, Signal

from reeldrop.config import LOG_DIR
from reeldrop.services.engine import (
    Cancelled,
    MediaError,
)


logger = logging.getLogger("ReelDrop")

if not logger.handlers:
    from logging.handlers import RotatingFileHandler

    handler = RotatingFileHandler(
        LOG_DIR / "reeldrop.log",
        maxBytes=1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(message)s"
        )
    )

    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class Worker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)
    cancelled = Signal()
    progress_changed = Signal(object)

    def __init__(self, operation, parent=None):
        super().__init__(parent)

        self.operation = operation
        self.stop_event = threading.Event()

    def cancel(self):
        self.stop_event.set()

    def is_cancelled(self):
        return self.stop_event.is_set()

    def emit_progress(
        self,
        received,
        total,
        speed,
        eta,
        label,
    ):
        self.progress_changed.emit({
            "received": received,
            "total": total,
            "speed": speed,
            "eta": eta,
            "label": label,
        })

    def run(self):
        try:
            result = self.operation(
                self.is_cancelled,
                self.emit_progress,
            )

            self.succeeded.emit(result)

        except Cancelled:
            self.cancelled.emit()

        except MediaError as exc:
            logger.warning("Media əməliyyatı uğursuz oldu.")
            self.failed.emit(str(exc))

        except Exception as exc:
            logger.error(
                "Operation failed: %s",
                type(exc).__name__
            )

            if self.is_cancelled():
                self.cancelled.emit()
            else:
                self.failed.emit(
                    "Əməliyyat tamamlanmadı. "
                    "İnternet, qovluq icazələri və "
                    "mühərrik quraşdırmasını yoxlayın."
                )