import logging
from dataclasses import dataclass
from PySide6.QtCore import QObject, Signal

from app.merge.hwp_session import HwpSession, HwpSessionError

logger = logging.getLogger(__name__)


@dataclass
class MergeResult:
    success: bool
    output_path: str | None = None
    error_message: str | None = None
    failed_file: str | None = None
    files_merged: int = 0


class MergeWorker(QObject):
    progress = Signal(int, int, str)  # current, total, filename
    finished = Signal(MergeResult)

    def __init__(self, file_paths: list[str], output_path: str):
        super().__init__()
        self._file_paths = file_paths
        self._output_path = output_path
        self._cancelled = False

    def cancel(self):
        self._cancelled = True
        logger.info("Merge cancellation requested")

    def run(self):
        if not self._file_paths:
            self.finished.emit(MergeResult(
                success=False,
                error_message="No files to merge"
            ))
            return

        session = HwpSession()
        files_merged = 0

        try:
            session.start()
            session.create_new()

            total = len(self._file_paths)

            for i, file_path in enumerate(self._file_paths):
                if self._cancelled:
                    logger.info("Merge cancelled by user")
                    session.close()
                    self.finished.emit(MergeResult(
                        success=False,
                        error_message="Merge cancelled",
                        files_merged=files_merged
                    ))
                    return

                self.progress.emit(i + 1, total, file_path)

                try:
                    session.move_to_end()
                except HwpSessionError as e:
                    logger.error(f"Failed to move to end before inserting {file_path}: {e}")
                    session.close()
                    self.finished.emit(MergeResult(
                        success=False,
                        error_message=f"Failed to position cursor: {e}",
                        failed_file=file_path,
                        files_merged=files_merged
                    ))
                    return

                try:
                    session.insert_file(file_path)
                    files_merged += 1
                except HwpSessionError as e:
                    logger.error(f"Failed to insert file {file_path}: {e}")
                    session.close()
                    self.finished.emit(MergeResult(
                        success=False,
                        error_message=str(e),
                        failed_file=file_path,
                        files_merged=files_merged
                    ))
                    return

            session.save_as(self._output_path)
            session.close()

            logger.info(f"Merge completed: {files_merged} files merged to {self._output_path}")
            self.finished.emit(MergeResult(
                success=True,
                output_path=self._output_path,
                files_merged=files_merged
            ))

        except HwpSessionError as e:
            logger.error(f"Merge failed: {e}")
            session.close()
            self.finished.emit(MergeResult(
                success=False,
                error_message=str(e),
                files_merged=files_merged
            ))

        except Exception as e:
            logger.exception("Unexpected error during merge")
            session.close()
            self.finished.emit(MergeResult(
                success=False,
                error_message=f"Unexpected error: {e}",
                files_merged=files_merged
            ))
