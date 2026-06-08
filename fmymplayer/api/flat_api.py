import requests
import threading
from typing import Callable, Optional
from ..models.score import Score
from ..utils.logger import logger
from ..utils.settings import settings


class FlatAPI:
    BASE_URL = "https://api.flat.io/v2"

    def __init__(self):
        self._api_key: Optional[str] = None

    def _get_headers(self) -> dict:
        self._api_key = settings.get_api_key("FLAT_API_KEY")
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def search_scores(
        self,
        query: str,
        limit: int = 20,
        on_success: Optional[Callable[[list[Score]], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ):
        def _run():
            try:
                logger.info(f"Flat スコア検索: {query}")
                params = {
                    "q": query,
                    "limit": limit,
                    "source": "public",
                }
                resp = requests.get(
                    f"{self.BASE_URL}/scores",
                    headers=self._get_headers(),
                    params=params,
                    timeout=10,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    scores = [Score.from_flat_response(item) for item in data]
                    logger.info(f"スコア取得: {len(scores)} 件")
                    if on_success:
                        on_success(scores)
                elif resp.status_code == 401:
                    msg = "Flat APIキーが無効または未設定です"
                    logger.error(msg)
                    if on_error:
                        on_error(msg)
                else:
                    msg = f"Flat API エラー: HTTP {resp.status_code}"
                    logger.error(msg)
                    if on_error:
                        on_error(msg)
            except requests.ConnectionError:
                msg = "ネットワークエラー: Flat APIに接続できません"
                logger.error(msg)
                if on_error:
                    on_error(msg)
            except Exception as e:
                msg = f"スコア検索エラー: {e}"
                logger.error(msg)
                if on_error:
                    on_error(msg)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def get_score_detail(
        self,
        score_id: str,
        on_success: Optional[Callable[[Score], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ):
        def _run():
            try:
                resp = requests.get(
                    f"{self.BASE_URL}/scores/{score_id}",
                    headers=self._get_headers(),
                    timeout=10,
                )
                if resp.status_code == 200:
                    score = Score.from_flat_response(resp.json())
                    if on_success:
                        on_success(score)
                else:
                    msg = f"スコア詳細取得エラー: HTTP {resp.status_code}"
                    logger.error(msg)
                    if on_error:
                        on_error(msg)
            except Exception as e:
                msg = f"スコア詳細エラー: {e}"
                logger.error(msg)
                if on_error:
                    on_error(msg)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
