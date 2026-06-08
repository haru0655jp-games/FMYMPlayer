import os
from typing import Optional
from .logger import logger


class Settings:
    _instance: Optional["Settings"] = None

    def __init__(self):
        self._api_keys: dict[str, str] = {}
        self._config: dict = {
            "volume": 80,
            "shuffle": False,
            "repeat": False,
            "download_dir": os.path.join(os.path.expanduser("~"), "FMYMPlayer", "downloads"),
            "playlist_file": "playlist.json",
            "history_file": "history.json",
        }

    @classmethod
    def get_instance(cls) -> "Settings":
        if cls._instance is None:
            cls._instance = Settings()
        return cls._instance

    def load_api_keys(self, filepath: str = "api_key.txt"):
        if not os.path.exists(filepath):
            logger.warning(f"api_key.txt が見つかりません: {filepath}")
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, _, value = line.partition("=")
                        key = key.strip()
                        value = value.strip()
                        if value and not value.startswith("your_"):
                            self._api_keys[key] = value
                            logger.info(f"APIキー読み込み: {key}")
                        else:
                            logger.warning(f"APIキー未設定: {key}")
        except Exception as e:
            logger.error(f"api_key.txt 読み込みエラー: {e}")

    def get_api_key(self, key_name: str) -> Optional[str]:
        return self._api_keys.get(key_name)

    def get(self, key: str, default=None):
        return self._config.get(key, default)

    def set(self, key: str, value):
        self._config[key] = value

    def get_download_dir(self) -> str:
        d = self._config["download_dir"]
        os.makedirs(d, exist_ok=True)
        return d


settings = Settings.get_instance()
