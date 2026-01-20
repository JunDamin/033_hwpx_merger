import logging
from PySide6.QtCore import QObject, QThread, Signal

from app.merge.merge_worker import MergeWorker, MergeResult, MergeOptions

logger = logging.getLogger(__name__)


class MergeController(QObject):
    merge_started = Signal()
    merge_progress = Signal(int, int, str)
    merge_finished = Signal(MergeResult)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: MergeWorker | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def start_merge(self, file_paths: list[str], output_path: str, options: MergeOptions | None = None):
        if self.is_running:
            logger.warning("Merge already in progress")
            return

        self._thread = QThread()
        self._worker = MergeWorker(file_paths, output_path, options)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.merge_progress.emit)
        self._worker.finished.connect(self._on_worker_finished)

        self.merge_started.emit()
        self._thread.start()

    def cancel(self):
        if self._worker:
            self._worker.cancel()

    def _on_worker_finished(self, result: MergeResult):
        self.merge_finished.emit(result)

        if self._thread:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None
