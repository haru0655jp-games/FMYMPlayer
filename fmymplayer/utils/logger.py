import logging
import os
from datetime import datetime
from typing import Optional, Callable


class AppLogger:
    _instance: Optional["AppLogger"] = None

    def __init__(self):
        self._log_entries: list[dict] = []
        self._ui_callback: Optional[Callable[[str, str], None]] = None
        self._logger = logging.getLogger("FMYMPlayer")
        self._logger.setLevel(logging.DEBUG)

        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        self._logger.addHandler(console_handler)

    @classmethod
    def get_instance(cls) -> "AppLogger":
        if cls._instance is None:
            cls._instance = AppLogger()
        return cls._instance

    def set_ui_callback(self, callback: Callable[[str, str], None]):
        self._ui_callback = callback

    def _log(self, level: str, message: str):
        entry = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "level": level,
            "message": message,
        }
        self._log_entries.append(entry)
        if len(self._log_entries) > 1000:
            self._log_entries = self._log_entries[-1000:]

        if self._ui_callback:
            try:
                self._ui_callback(level, f"[{entry['timestamp']}] {message}")
            except Exception:
                pass

    def debug(self, message: str):
        self._logger.debug(message)
        self._log("DEBUG", message)

    def info(self, message: str):
        self._logger.info(message)
        self._log("INFO", message)

    def warning(self, message: str):
        self._logger.warning(message)
        self._log("WARNING", message)

    def error(self, message: str):
        self._logger.error(message)
        self._log("ERROR", message)

    def get_entries(self) -> list[dict]:
        return list(self._log_entries)

    def save_to_file(self, filepath: str):
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                for entry in self._log_entries:
                    f.write(
                        f"[{entry['timestamp']}] [{entry['level']}] {entry['message']}\n"
                    )
        except Exception as e:
            self._logger.error(f"ログ保存エラー: {e}")


logger = AppLogger.get_instance()
