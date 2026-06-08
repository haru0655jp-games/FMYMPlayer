import requests
import threading
import re
from typing import Callable, Optional
from ..models.lyrics import LyricsData
from ..utils.logger import logger
from ..utils.settings import settings


class LyricsAPI:
    GENIUS_BASE = "https://api.genius.com"

    def search_lyrics(
        self,
        title: str,
        artist: str = "",
        on_success: Optional[Callable[[LyricsData], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ):
        def _run():
            api_key = settings.get_api_key("GENIUS_API_KEY")
            if api_key:
                self._search_genius(title, artist, api_key, on_success, on_error)
            else:
                self._search_lyrics_ovh(title, artist, on_success, on_error)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def _search_genius(
        self,
        title: str,
        artist: str,
        api_key: str,
        on_success,
        on_error,
    ):
        try:
            query = f"{title} {artist}".strip()
            logger.info(f"Genius 歌詞検索: {query}")
            headers = {"Authorization": f"Bearer {api_key}"}
            resp = requests.get(
                f"{self.GENIUS_BASE}/search",
                headers=headers,
                params={"q": query},
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json()
                hits = data.get("response", {}).get("hits", [])
                if hits:
                    result = hits[0].get("result", {})
                    lyrics_data = LyricsData(
                        track_id=result.get("id", ""),
                        title=result.get("title", title),
                        artist=result.get("primary_artist", {}).get("name", artist),
                        raw_text=f"「{result.get('title', title)}」の歌詞はGenius.comで確認できます:\n{result.get('url', '')}",
                    )
                    logger.info(f"歌詞情報取得: {lyrics_data.title}")
                    if on_success:
                        on_success(lyrics_data)
                else:
                    self._search_lyrics_ovh(title, artist, on_success, on_error)
            else:
                self._search_lyrics_ovh(title, artist, on_success, on_error)
        except Exception as e:
            logger.error(f"Genius APIエラー: {e}")
            self._search_lyrics_ovh(title, artist, on_success, on_error)

    def _search_lyrics_ovh(
        self,
        title: str,
        artist: str,
        on_success,
        on_error,
    ):
        try:
            if not artist:
                msg = "アーティスト名が必要です（lyrics.ovh）"
                logger.warning(msg)
                lyrics = LyricsData(
                    track_id="",
                    title=title,
                    artist=artist,
                    raw_text="歌詞を取得するにはアーティスト名を入力してください。\n\nAPIキー（GENIUS_API_KEY）を api_key.txt に設定すると\nより多くの楽曲の歌詞を検索できます。",
                )
                if on_success:
                    on_success(lyrics)
                return

            logger.info(f"lyrics.ovh 検索: {artist} - {title}")
            resp = requests.get(
                f"https://api.lyrics.ovh/v1/{artist}/{title}",
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json()
                raw = data.get("lyrics", "")
                raw = re.sub(r'\n{3,}', '\n\n', raw)
                lyrics = LyricsData(
                    track_id="",
                    title=title,
                    artist=artist,
                    raw_text=raw,
                )
                logger.info(f"歌詞取得成功: {title}")
                if on_success:
                    on_success(lyrics)
            else:
                msg = f"歌詞が見つかりませんでした: {title}"
                logger.warning(msg)
                lyrics = LyricsData(
                    track_id="",
                    title=title,
                    artist=artist,
                    raw_text=f"「{title}」の歌詞は見つかりませんでした。\n\n曲名とアーティスト名を確認してください。",
                )
                if on_success:
                    on_success(lyrics)
        except Exception as e:
            msg = f"歌詞取得エラー: {e}"
            logger.error(msg)
            if on_error:
                on_error(msg)
