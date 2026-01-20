import logging
from dataclasses import dataclass
from PySide6.QtCore import QObject, Signal

from app.merge.hwp_session import HwpSession, HwpSessionError

logger = logging.getLogger(__name__)


@dataclass
class MergeOptions:
    keep_charshape: bool = False
    keep_parashape: bool = False
    keep_section: bool = False
    keep_style: bool = False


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

    def __init__(self, file_paths: list[str], output_path: str, options: MergeOptions | None = None):
        super().__init__()
        self._file_paths = file_paths
        self._output_path = output_path
        self._options = options or MergeOptions()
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

            total = len(self._file_paths)

            # Open first file as base document
            first_file = self._file_paths[0]
            self.progress.emit(1, total, first_file)

            if self._cancelled:
                logger.info("Merge cancelled by user")
                session.close()
                self.finished.emit(MergeResult(
                    success=False,
                    error_message="Merge cancelled",
                    files_merged=files_merged
                ))
                return

            try:
                session.open_file(first_file)
                files_merged = 1
                logger.info(f"Opened first file as base: {first_file}")
            except HwpSessionError as e:
                logger.error(f"Failed to open first file {first_file}: {e}")
                session.close()
                self.finished.emit(MergeResult(
                    success=False,
                    error_message=str(e),
                    failed_file=first_file,
                    files_merged=0
                ))
                return

            # Insert remaining files
            for i, file_path in enumerate(self._file_paths[1:], start=2):
                if self._cancelled:
                    logger.info("Merge cancelled by user")
                    session.close()
                    self.finished.emit(MergeResult(
                        success=False,
                        error_message="Merge cancelled",
                        files_merged=files_merged
                    ))
                    return

                self.progress.emit(i, total, file_path)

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
                    session.insert_file(
                        file_path,
                        keep_charshape=self._options.keep_charshape,
                        keep_parashape=self._options.keep_parashape,
                        keep_section=self._options.keep_section,
                        keep_style=self._options.keep_style,
                    )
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
