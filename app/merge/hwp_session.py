import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class HwpSessionError(Exception):
    pass


class HwpSession:
    def __init__(self):
        self._hwp = None

    def start(self) -> None:
        try:
            from hwpapi.core import App
            self._hwp = App(is_visible=False)
            logger.info("HWP session started")
        except ImportError as e:
            raise HwpSessionError("hwpapi is not installed") from e
        except Exception as e:
            raise HwpSessionError(f"Failed to start HWP: {e}") from e

    def create_new(self) -> None:
        if self._hwp is None:
            raise HwpSessionError("HWP session not started")

        try:
            self._hwp.actions.FileNew()
            logger.info("Created new document")
        except Exception as e:
            raise HwpSessionError(f"Failed to create new document: {e}") from e

    def open_file(self, path: str) -> None:
        if self._hwp is None:
            raise HwpSessionError("HWP session not started")

        file_path = Path(path)
        if not file_path.exists():
            raise HwpSessionError(f"File not found: {path}")

        try:
            self._hwp.open(str(file_path))
            logger.info(f"Opened file: {path}")
        except Exception as e:
            raise HwpSessionError(f"Failed to open file '{path}': {e}") from e

    def move_to_end(self) -> None:
        if self._hwp is None:
            raise HwpSessionError("HWP session not started")

        try:
            self._hwp.actions.MoveDocEnd()
            logger.info("Moved cursor to document end")
        except Exception as e:
            raise HwpSessionError(f"Failed to move to end: {e}") from e

    def insert_file(
        self,
        path: str,
        keep_charshape: bool = True,
        keep_parashape: bool = True,
        keep_section: bool = True,
        keep_style: bool = True,
    ) -> None:
        if self._hwp is None:
            raise HwpSessionError("HWP session not started")

        file_path = Path(path)
        if not file_path.exists():
            raise HwpSessionError(f"File not found: {path}")

        try:
            self._hwp.insert_file(
                fpath=str(file_path),
                keep_charshape=keep_charshape,
                keep_parashape=keep_parashape,
                keep_section=keep_section,
                keep_style=keep_style,
            )
            logger.info(f"Inserted file: {path}")
        except Exception as e:
            raise HwpSessionError(f"Failed to insert file '{path}': {e}") from e

    def save_as(self, out_path: str) -> None:
        if self._hwp is None:
            raise HwpSessionError("HWP session not started")

        try:
            output = Path(out_path)
            output.parent.mkdir(parents=True, exist_ok=True)
            self._hwp.save(str(output))
            logger.info(f"Saved document: {out_path}")
        except Exception as e:
            raise HwpSessionError(f"Failed to save file: {e}") from e

    def close(self) -> None:
        if self._hwp is not None:
            try:
                self._hwp.quit()
                logger.info("HWP session closed")
            except Exception as e:
                logger.warning(f"Error closing HWP session: {e}")
            finally:
                self._hwp = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False
