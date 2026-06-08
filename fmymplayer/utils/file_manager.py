import os
import json
from typing import Any, Optional
from .logger import logger


class FileManager:
    @staticmethod
    def read_json(filepath: str) -> Optional[Any]:
        if not os.path.exists(filepath):
            return None
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"JSON読み込みエラー ({filepath}): {e}")
            return None

    @staticmethod
    def write_json(filepath: str, data: Any) -> bool:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"JSON書き込みエラー ({filepath}): {e}")
            return False

    @staticmethod
    def ensure_dir(dirpath: str) -> bool:
        try:
            os.makedirs(dirpath, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"ディレクトリ作成エラー ({dirpath}): {e}")
            return False

    @staticmethod
    def file_exists(filepath: str) -> bool:
        return os.path.isfile(filepath)

    @staticmethod
    def get_file_size_mb(filepath: str) -> float:
        try:
            return os.path.getsize(filepath) / (1024 * 1024)
        except Exception:
            return 0.0
